#!/usr/bin/env python3
"""
DDWFLY Tools — Autonomous Operations & Editorial Agent (ddwfly_ops_agent.py)
1. Audits Facebook Page token health, followers count, and recent post engagement.
2. Smart Anti-Clash Queue Manager: prevents Feed/Story and Reels from posting the
   exact same tool on the same day by rotating the next Reel slug cleanly.
3. Generates early warnings (token expiry/errors, cycle completion, queue health)
   and editorial recommendations.
4. Builds docs/data.json to power the live DDWFLY Control Center Dashboard
   (GitHub Pages + Local).
"""

import datetime as dt
import json
import os
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FEED_CAMPAIGNS_FILE = ROOT / "data" / "tools_campaigns.json"
REELS_CAMPAIGNS_FILE = ROOT / "data" / "reels_campaigns.json"
TEXT_POSTS_FILE = ROOT / "data" / "text_posts.json"
FEED_HISTORY_FILE = ROOT / "history.json"
REELS_HISTORY_FILE = ROOT / "reels_history.json"
TEXT_HISTORY_FILE = ROOT / "text_history.json"
COMMENT_REPLIES_FILE = ROOT / "comment_replies_history.json"
DOCS_DIR = ROOT / "docs"
DASHBOARD_DATA_FILE = DOCS_DIR / "data.json"
GRAPH_BASE = "https://graph.facebook.com/v21.0"
WIB = dt.timezone(dt.timedelta(hours=7))


def load_json(path: Path, default):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path: Path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def graph_get(endpoint: str, params: dict) -> dict:
    qs = urllib.parse.urlencode(params)
    url = f"{GRAPH_BASE}/{endpoint.lstrip('/')}?{qs}"
    req = urllib.request.Request(url, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"HTTP {exc.code}: {body[:240]}") from exc


def resolve_page_token(page_id: str, token: str) -> str:
    try:
        data = graph_get("me/accounts", {"fields": "id,name,access_token", "access_token": token})
        for pg in data.get("data") or []:
            if str(pg.get("id")) == str(page_id) and pg.get("access_token"):
                return pg["access_token"]
    except Exception:
        pass
    return token


def audit_facebook_page(page_id: str, token: str) -> dict:
    """Check Facebook Page token health, followers, and recent engagement."""
    result = {
        "checked": False,
        "token_status": "not_configured",
        "page_name": "DWFLY Tools",
        "page_id": page_id or "1399672843240169",
        "page_link": f"https://www.facebook.com/{page_id or '1399672843240169'}",
        "followers_count": None,
        "fan_count": None,
        "recent_engagement": [],
        "error": "",
    }
    if not page_id or not token:
        result["token_status"] = "local_mode"
        return result

    result["checked"] = True
    try:
        page_token = resolve_page_token(page_id, token)
        info = graph_get(
            page_id,
            {
                "fields": "id,name,fan_count,followers_count,link",
                "access_token": page_token,
            },
        )
        result["token_status"] = "healthy"
        result["page_name"] = info.get("name") or result["page_name"]
        result["page_link"] = info.get("link") or result["page_link"]
        result["followers_count"] = info.get("followers_count")
        result["fan_count"] = info.get("fan_count")

        # Fetch lightweight recent posts metrics (safe if permission exists)
        try:
            posts_res = graph_get(
                f"{page_id}/posts",
                {
                    "fields": "id,created_time,message,permalink_url,likes.summary(true),comments.summary(true)",
                    "limit": "5",
                    "access_token": page_token,
                },
            )
            for p in posts_res.get("data") or []:
                result["recent_engagement"].append({
                    "id": p.get("id", ""),
                    "created_time": p.get("created_time", ""),
                    "snippet": (p.get("message") or "").splitlines()[0][:90],
                    "permalink_url": p.get("permalink_url", ""),
                    "likes": ((p.get("likes") or {}).get("summary") or {}).get("total_count", 0),
                    "comments": ((p.get("comments") or {}).get("summary") or {}).get("total_count", 0),
                })
        except Exception:
            pass
    except Exception as exc:
        result["token_status"] = "error"
        # Security: log raw error only in private GitHub Actions logs; never expose raw API details in public docs/data.json
        print(f"[ops-agent][security-redacted-error] {exc}")
        result["error"] = "Koneksi Meta Graph API gagal — cek detail aman di log GitHub Actions."

    return result


def get_next_item(campaigns: list, cycle_slugs: list, override_slug: str = "") -> dict | None:
    if not campaigns:
        return None
    if override_slug:
        for c in campaigns:
            if c["slug"] == override_slug:
                return c
    done = set(cycle_slugs or [])
    remaining = [c for c in campaigns if c["slug"] not in done]
    return remaining[0] if remaining else campaigns[0]


def run_anti_clash_guard(
    feed_campaigns: list,
    reels_campaigns: list,
    feed_history: dict,
    reels_history: dict,
) -> tuple[dict | None, dict | None, dict]:
    """Ensure next Feed/Story and next Reel do NOT promote the exact same tool."""
    next_feed = get_next_item(feed_campaigns, feed_history.get("cycle_slugs") or [])
    current_override = reels_history.get("agent_next_slug") or ""
    next_reel = get_next_item(
        reels_campaigns,
        reels_history.get("cycle_slugs") or [],
        override_slug=current_override,
    )

    guard = {
        "status": "ok",
        "action_taken": False,
        "message": "Antrean aman — Feed/Story dan Reels menjadwalkan tool berbeda.",
    }

    if next_feed and next_reel and next_feed["slug"] == next_reel["slug"]:
        done_reels = set(reels_history.get("cycle_slugs") or [])
        alt_candidates = [
            r for r in reels_campaigns if r["slug"] not in done_reels and r["slug"] != next_feed["slug"]
        ]
        if not alt_candidates:
            alt_candidates = [r for r in reels_campaigns if r["slug"] != next_feed["slug"]]
        if alt_candidates:
            chosen = alt_candidates[0]
            reels_history["agent_next_slug"] = chosen["slug"]
            save_json(REELS_HISTORY_FILE, reels_history)
            next_reel = chosen
            guard = {
                "status": "adjusted",
                "action_taken": True,
                "message": (
                    f"Bentrok dicegah otomatis: Feed dijadwalkan '{next_feed['slug']}', "
                    f"sehingga Agen menggeser Reels berikutnya ke '{chosen['slug']}'."
                ),
            }

    return next_feed, next_reel, guard


def build_agent_insights(
    fb_audit: dict,
    feed_campaigns: list,
    reels_campaigns: list,
    feed_history: dict,
    reels_history: dict,
    guard: dict,
) -> tuple[list[dict], list[str]]:
    alerts = []
    recommendations = []

    if fb_audit["token_status"] == "error":
        alerts.append({
            "level": "danger",
            "title": "Token Facebook Bermasalah",
            "detail": f"Cek secret FB_PAGE_ACCESS_TOKEN di GitHub Actions: {fb_audit['error']}",
        })
    elif fb_audit["token_status"] == "healthy":
        alerts.append({
            "level": "success",
            "title": "Koneksi Facebook Page Sehat",
            "detail": f"Token permanen aktif untuk Page '{fb_audit['page_name']}'.",
        })
    else:
        alerts.append({
            "level": "info",
            "title": "Mode Snapshot Lokal",
            "detail": "Token FB tidak diset di lokal — cek live otomatis berjalan di GitHub Actions setiap 08:00 WIB.",
        })

    if guard["action_taken"]:
        alerts.append({
            "level": "warning",
            "title": "Anti-Bentrok Aktif",
            "detail": guard["message"],
        })

    feed_done = len(feed_history.get("cycle_slugs") or [])
    feed_total = len(feed_campaigns)
    reels_done = len(reels_history.get("cycle_slugs") or [])
    reels_total = len(reels_campaigns)

    if feed_total and feed_done >= feed_total - 2:
        alerts.append({
            "level": "info",
            "title": "Siklus Feed 17 Tool Hampir Selesai",
            "detail": f"Progress {feed_done}/{feed_total}. Siklus akan otomatis berputar ulang dengan aman.",
        })
    if reels_total and reels_done >= 17 and reels_done < reels_total:
        recommendations.append(
            "Putaran 1 (17 tool) Reels sudah selesai — sekarang masuk Putaran 2 Kompilasi Top 3!"
        )
    else:
        recommendations.append(
            f"Pertahankan ritme aman warming-up: 1x Feed+Story (19:00 WIB) & 1x Reels tiap 2 hari (11:30 WIB)."
        )

    recommendations.append(
        "Balas komentar pertama dari penonton dalam 1 jam pertama setelah tayang untuk dorong jangkauan organik Meta."
    )
    if (fb_audit.get("followers_count") or 0) < 100:
        recommendations.append(
            "Fokus fase awal (0–100 followers): bagikan 1–2 Reels terbaik ke grup relevan (CPNS / Teknik Sipil / UMKM) secara natural."
        )

    return alerts, recommendations


def main():
    now_utc = dt.datetime.now(dt.timezone.utc)
    now_wib = now_utc.astimezone(WIB)

    feed_campaigns = load_json(FEED_CAMPAIGNS_FILE, [])
    reels_campaigns = load_json(REELS_CAMPAIGNS_FILE, [])
    text_posts = load_json(TEXT_POSTS_FILE, [])
    feed_history = load_json(FEED_HISTORY_FILE, {"cycle_slugs": [], "posts": []})
    reels_history = load_json(REELS_HISTORY_FILE, {"cycle_slugs": [], "last_intro": "", "posts": []})
    text_history = load_json(TEXT_HISTORY_FILE, {"cycle_slugs": [], "posts": []})
    comment_replies = load_json(COMMENT_REPLIES_FILE, {"replied_ids": [], "replies": []})

    page_id = os.environ.get("FB_PAGE_ID", "").strip()
    token = os.environ.get("FB_PAGE_ACCESS_TOKEN", "").strip()

    fb_audit = audit_facebook_page(page_id, token)
    next_feed, next_reel, guard = run_anti_clash_guard(
        feed_campaigns, reels_campaigns, feed_history, reels_history
    )
    alerts, recommendations = build_agent_insights(
        fb_audit, feed_campaigns, reels_campaigns, feed_history, reels_history, guard
    )

    # Build unified recent timeline (Feed/Story + Reels)
    timeline = []
    for p in feed_history.get("posts") or []:
        timeline.append({
            "timestamp_utc": p.get("at") or p.get("timestamp_utc") or "",
            "format": p.get("mode", "both").upper(),
            "channel": "feed_story",
            "slug": p.get("slug", ""),
            "post_id": p.get("post_id") or p.get("feed_post_id") or p.get("story_id") or "",
            "comment_ok": bool(p.get("comment_id") or p.get("first_comment_id")),
            "intro": "-",
        })
    for r in reels_history.get("posts") or []:
        timeline.append({
            "timestamp_utc": r.get("timestamp_utc", ""),
            "format": "REELS 9:16",
            "channel": "reels",
            "slug": r.get("slug", ""),
            "post_id": r.get("video_id", ""),
            "comment_ok": bool(r.get("comment_id")),
            "intro": r.get("intro", "-"),
        })
    for t in text_history.get("posts") or []:
        timeline.append({
            "timestamp_utc": t.get("timestamp_utc", ""),
            "format": f"TEKS · {t.get('type', 'DISKUSI')}",
            "channel": "text",
            "slug": t.get("slug", ""),
            "post_id": t.get("post_id", ""),
            "comment_ok": bool(t.get("comment_id")),
            "intro": "-",
        })
    timeline.sort(key=lambda x: x.get("timestamp_utc", ""), reverse=True)

    feed_done_set = set(feed_history.get("cycle_slugs") or [])
    reels_done_set = set(reels_history.get("cycle_slugs") or [])
    text_done_set = set(text_history.get("cycle_slugs") or [])
    next_text = get_next_item(text_posts, text_history.get("cycle_slugs") or [])

    catalog = []
    for item in reels_campaigns:
        slug = item["slug"]
        is_round2 = slug.startswith("round2-")
        catalog.append({
            "slug": slug,
            "title": item["title"],
            "category": item["category"],
            "url": item["url"],
            "hook": item["hook"],
            "round": 2 if is_round2 else 1,
            "feed_posted": slug in feed_done_set,
            "reels_posted": slug in reels_done_set,
            "has_feed_image": (ROOT / "assets" / "feed" / f"{slug}.png").exists(),
        })

    dashboard_payload = {
        "generated_at_utc": now_utc.isoformat(),
        "generated_at_wib": now_wib.strftime("%d %b %Y, %H:%M WIB"),
        "repo": "ddwfly/ddwfly-fb-autopilot",
        "schedules": {
            "feed_story": "Setiap hari · 19:00 WIB (Feed 4:5 + Story 9:16)",
            "reels": "Setiap 2 hari · 11:30 WIB (Remotion Reels 9:16 + VO)",
            "text_post": "Senin, Rabu, Jumat · 14:30 WIB (Status Teks Diskusi)",
            "ops_agent": "Setiap hari · 08:00 WIB + otomatis setelah publish",
        },
        "facebook": fb_audit,
        "stats": {
            "feed_cycle_done": len(feed_done_set),
            "feed_cycle_total": len(feed_campaigns),
            "reels_cycle_done": len(reels_done_set),
            "reels_cycle_total": len(reels_campaigns),
            "text_cycle_done": len(text_done_set),
            "text_cycle_total": len(text_posts),
            "total_feed_story_published": len(feed_history.get("posts") or []),
            "total_reels_published": len(reels_history.get("posts") or []),
            "total_text_published": len(text_history.get("posts") or []),
            "total_ai_replies": len(comment_replies.get("replies") or []),
            "last_ai_reply": (comment_replies.get("replies") or [{}])[-1] if comment_replies.get("replies") else None,
            "last_reel_intro": reels_history.get("last_intro") or "-",
        },
        "agent": {
            "name": "DDWFLY Editorial & Ops Agent",
            "status": "warning" if fb_audit["token_status"] == "error" else "active",
            "anti_clash": guard,
            "alerts": alerts,
            "recommendations": recommendations,
        },
        "next_up": {
            "feed_story": {
                "slug": next_feed["slug"],
                "title": next_feed["name"],
                "category": next_feed["category"],
                "image_url": next_feed["image_url"],
                "first_comment": next_feed["first_comment"],
            }
            if next_feed
            else None,
            "reels": {
                "slug": next_reel["slug"],
                "title": next_reel["title"],
                "category": next_reel["category"],
                "hook": next_reel["hook"],
                "url": next_reel["url"],
                "first_comment": next_reel["first_comment"],
            }
            if next_reel
            else None,
            "text_post": {
                "slug": next_text["slug"],
                "type": next_text["type"],
                "topic": next_text["topic"],
                "snippet": next_text["message"].splitlines()[0][:120],
            }
            if next_text
            else None,
        },
        "timeline": timeline[:40],
        "catalog": catalog,
    }

    save_json(DASHBOARD_DATA_FILE, dashboard_payload)
    print(f"[ops-agent] Dashboard data updated: {DASHBOARD_DATA_FILE}")
    print(f"[ops-agent] Token status: {fb_audit['token_status']} | Anti-clash: {guard['status']}")
    print(
        f"[ops-agent] Next Feed: {next_feed['slug'] if next_feed else '-'} | "
        f"Next Reel: {next_reel['slug'] if next_reel else '-'}"
    )

    # Write GitHub Actions Job Summary if running in CI
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY", "")
    if summary_path:
        lines = [
            "## 🤖 DDWFLY Editorial & Ops Agent Report",
            f"- **Waktu:** {dashboard_payload['generated_at_wib']}",
            f"- **Status Token FB:** `{fb_audit['token_status']}` ({fb_audit['page_name']})",
            f"- **Followers Page:** `{fb_audit['followers_count']}`",
            f"- **Siklus Feed/Story:** `{len(feed_done_set)}/{len(feed_campaigns)}` | **Next:** `{next_feed['slug'] if next_feed else '-'}`",
            f"- **Siklus Reels:** `{len(reels_done_set)}/{len(reels_campaigns)}` | **Next:** `{next_reel['slug'] if next_reel else '-'}`",
            f"- **Anti-Bentrok:** {guard['message']}",
            "",
            "### Rekomendasi Agen",
        ] + [f"- {r}" for r in recommendations]
        with open(summary_path, "a", encoding="utf-8") as sf:
            sf.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
