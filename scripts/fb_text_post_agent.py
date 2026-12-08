#!/usr/bin/env python3
"""
DDWFLY Tools — Community & Text-Only Post Agent (fb_text_post_agent.py)
Publishes short, human-like Indonesian discussion/tip/poll text posts to the
Facebook Page (no links in post body; optional helpful link in first comment)
to boost organic comments and Page engagement.
Zero external dependencies (Pure Python 3.11 stdlib).
"""

import argparse
import datetime as dt
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEXT_POSTS_FILE = ROOT / "data" / "text_posts.json"
HISTORY_FILE = ROOT / "text_history.json"
GRAPH_BASE = "https://graph.facebook.com/v21.0"


def load_json(path: Path, default):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path: Path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def graph_get(endpoint: str, params: dict) -> dict:
    qs = urllib.parse.urlencode(params)
    url = f"{GRAPH_BASE}/{endpoint.lstrip('/')}?{qs}"
    req = urllib.request.Request(url, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Graph API GET HTTP {exc.code}: {body}") from exc


def graph_post(endpoint: str, payload: dict) -> dict:
    url = f"{GRAPH_BASE}/{endpoint.lstrip('/')}"
    encoded = urllib.parse.urlencode(payload).encode("utf-8")
    req = urllib.request.Request(url, data=encoded, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Graph API POST HTTP {exc.code}: {body}") from exc


def resolve_page_token(page_id: str, token: str) -> str:
    try:
        data = graph_get("me/accounts", {"fields": "id,name,access_token", "access_token": token})
        for pg in data.get("data") or []:
            if str(pg.get("id")) == str(page_id) and pg.get("access_token"):
                print(f"[text-agent] Auto-resolved Page Access Token untuk '{pg.get('name')}' ({page_id}).")
                return pg["access_token"]
    except Exception:
        pass
    return token


def pick_next_post(posts: list, history: dict, forced_slug: str = "") -> dict:
    if forced_slug:
        for p in posts:
            if p["slug"] == forced_slug:
                return p
        raise SystemExit(f"[error] Slug '{forced_slug}' tidak ditemukan di data/text_posts.json")

    done = set(history.get("cycle_slugs") or [])
    remaining = [p for p in posts if p["slug"] not in done]
    if not remaining:
        history["cycle_slugs"] = []
        remaining = posts
    return remaining[0]


def main():
    parser = argparse.ArgumentParser(description="DDWFLY Community & Text Post Agent")
    parser.add_argument("--dry-run", action="store_true", help="Simulasi tanpa posting ke Facebook")
    parser.add_argument("--slug", default="", help="Pilih slug status teks tertentu")
    args = parser.parse_args()

    posts = load_json(TEXT_POSTS_FILE, [])
    if not posts:
        raise SystemExit("[error] data/text_posts.json kosong.")

    history = load_json(HISTORY_FILE, {"cycle_slugs": [], "posts": []})

    # Safety Guardrail: 12-hour anti-duplicate cooldown for Text Status
    if not args.dry_run and not args.slug:
        recent = history.get("posts") or []
        if recent:
            last_ts = recent[-1].get("timestamp_utc") or ""
            try:
                elapsed_h = (dt.datetime.now(dt.timezone.utc) - dt.datetime.fromisoformat(last_ts)).total_seconds() / 3600.0
                if elapsed_h < 12.0:
                    print(f"[safety] Cooldown aktif: Status Teks baru tayang {elapsed_h:.1f} jam lalu (< 12 jam). Skip agar aman dari spam Meta.")
                    return
            except Exception:
                pass

    item = pick_next_post(posts, history, forced_slug=args.slug)

    print(f"[text-agent] Status dipilih: {item['slug']} ({item['type']} · {item['topic']})")
    print(f"[text-agent] Preview:\n{item['message']}\n")

    if args.dry_run:
        print("[text-agent] DRY-RUN selesai (tidak diposting ke Facebook).")
        return

    page_id = os.environ.get("FB_PAGE_ID", "").strip()
    token = os.environ.get("FB_PAGE_ACCESS_TOKEN", "").strip()
    if not page_id or not token:
        raise SystemExit("[error] FB_PAGE_ID dan FB_PAGE_ACCESS_TOKEN wajib diset.")

    page_token = resolve_page_token(page_id, token)
    res = graph_post(
        f"{page_id}/feed",
        {"message": item["message"], "published": "true", "access_token": page_token},
    )
    post_id = str(res.get("id") or "")
    print(f"[text-agent] Status teks berhasil tayang! post_id={post_id}")

    comment_id = ""
    if post_id and item.get("first_comment"):
        time.sleep(3)
        try:
            c_res = graph_post(
                f"{post_id}/comments",
                {"message": item["first_comment"], "access_token": page_token},
            )
            comment_id = str(c_res.get("id") or "")
            print(f"[text-agent] Komentar pertama terkirim! comment_id={comment_id}")
        except Exception as exc:
            print(f"[warn] Status tayang tapi komentar pertama gagal: {exc}")

    cycle = history.get("cycle_slugs") or []
    if item["slug"] not in cycle:
        cycle.append(item["slug"])
    history["cycle_slugs"] = cycle
    rec = history.get("posts") or []
    rec.append({
        "timestamp_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "slug": item["slug"],
        "type": item["type"],
        "topic": item["topic"],
        "post_id": post_id,
        "comment_id": comment_id,
    })
    history["posts"] = rec[-100:]
    save_json(HISTORY_FILE, history)
    print(f"[text-agent] text_history.json diperbarui ({len(cycle)}/{len(posts)} siklus).")


if __name__ == "__main__":
    main()
