#!/usr/bin/env python3
"""
DDWFLY Tools — Automated Facebook Page Feed (4:5) & Story (9:16) Publisher
Zero External Dependencies (Pure Python 3.11 stdlib).
"""

import argparse
import datetime as dt
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CAMPAIGNS_FILE = ROOT / "data" / "tools_campaigns.json"
HISTORY_FILE = ROOT / "history.json"
FEED_DIR = ROOT / "assets" / "feed"
STORY_DIR = ROOT / "assets" / "story"
GRAPH_BASE = "https://graph.facebook.com/v19.0"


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


def graph_post_multipart(endpoint: str, fields: dict, file_field: str, file_path: Path) -> dict:
    """Upload a local PNG image directly to Meta Graph API via multipart/form-data."""
    boundary = f"----DDWFLYBoundary{uuid.uuid4().hex}"
    chunks = []
    for k, v in fields.items():
        chunks.append(f"--{boundary}\r\n".encode("utf-8"))
        chunks.append(f'Content-Disposition: form-data; name="{k}"\r\n\r\n'.encode("utf-8"))
        chunks.append(f"{v}\r\n".encode("utf-8"))

    file_bytes = file_path.read_bytes()
    chunks.append(f"--{boundary}\r\n".encode("utf-8"))
    chunks.append(
        f'Content-Disposition: form-data; name="{file_field}"; filename="{file_path.name}"\r\n'.encode("utf-8")
    )
    chunks.append(b"Content-Type: image/png\r\n\r\n")
    chunks.append(file_bytes)
    chunks.append(b"\r\n")
    chunks.append(f"--{boundary}--\r\n".encode("utf-8"))
    body = b"".join(chunks)

    url = f"{GRAPH_BASE}/{endpoint.lstrip('/')}"
    req = urllib.request.Request(
        url,
        data=body,
        method="POST",
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
    )
    try:
        with urllib.request.urlopen(req, timeout=45) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        err_body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Graph API Upload HTTP {exc.code}: {err_body}") from exc


def resolve_page_token(page_id: str, token: str) -> str:
    """If the secret holds a User Token, automatically resolve the Page Access Token via /me/accounts."""
    try:
        data = graph_get("me/accounts", {"fields": "id,name,access_token", "access_token": token})
        for pg in data.get("data") or []:
            if str(pg.get("id")) == str(page_id) and pg.get("access_token"):
                print(f"[autoposter] Auto-resolved Page Access Token untuk '{pg.get('name')}' ({page_id}).")
                return pg["access_token"]
    except Exception:
        pass
    return token


def pick_next_campaign(campaigns: list, history: dict, forced_slug: str = "") -> dict:
    if forced_slug:
        for item in campaigns:
            if item["slug"] == forced_slug:
                return item
        raise SystemExit(f"[error] Slug '{forced_slug}' tidak ditemukan di tools_campaigns.json")

    posted_cycle = set(history.get("cycle_slugs") or [])
    remaining = [c for c in campaigns if c["slug"] not in posted_cycle]
    if not remaining:
        history["cycle_slugs"] = []
        remaining = campaigns
    return remaining[0]


def publish_feed(page_id: str, token: str, item: dict) -> tuple[str, str]:
    feed_file = FEED_DIR / f"{item['slug']}.png"
    if feed_file.exists():
        print(f"[autoposter] Upload Feed 4:5 (1080x1350): {feed_file.name}")
        res = graph_post_multipart(
            f"{page_id}/photos",
            {"caption": item["caption"], "published": "true", "access_token": token},
            "source",
            feed_file,
        )
    else:
        res = graph_post(
            f"{page_id}/photos",
            {"url": item["image_url"], "caption": item["caption"], "published": "true", "access_token": token},
        )
    post_id = res.get("post_id") or res.get("id") or ""
    print(f"[autoposter] Feed berhasil tayang! post_id={post_id}")

    comment_id = ""
    if post_id and item.get("first_comment"):
        time.sleep(5)  # Allow Meta to index post_id & keep human-like pacing
        try:
            c_res = graph_post(f"{post_id}/comments", {"message": item["first_comment"], "access_token": token})
            comment_id = c_res.get("id", "")
            print(f"[autoposter] Komentar pertama (link) terkirim! comment_id={comment_id}")
        except Exception as exc:
            print(f"[warn] Feed sukses tapi komentar pertama gagal: {exc}")
    return post_id, comment_id


def publish_story(page_id: str, token: str, item: dict) -> str:
    story_file = STORY_DIR / f"{item['slug']}.png"
    if not story_file.exists():
        print(f"[warn] File Story 9:16 tidak ditemukan: {story_file}")
        return ""
    print(f"[autoposter] Upload Story 9:16 (1080x1920): {story_file.name}")
    up_res = graph_post_multipart(
        f"{page_id}/photos",
        {"published": "false", "access_token": token},
        "source",
        story_file,
    )
    photo_id = up_res.get("id")
    if not photo_id:
        raise RuntimeError(f"Gagal mendapatkan photo_id untuk Story: {up_res}")
    st_res = graph_post(
        f"{page_id}/photo_stories",
        {"photo_id": photo_id, "access_token": token},
    )
    story_id = st_res.get("post_id") or st_res.get("id") or photo_id
    print(f"[autoposter] Story 9:16 berhasil tayang! story_id={story_id}")
    return str(story_id)


def main():
    parser = argparse.ArgumentParser(description="DDWFLY Tools Facebook Page Feed (4:5) & Story (9:16) Autoposter")
    parser.add_argument("--dry-run", action="store_true", help="Simulasi tanpa mengirim ke Facebook")
    parser.add_argument("--slug", default="", help="Paksa posting slug tool tertentu (opsional)")
    parser.add_argument("--mode", choices=["feed", "story", "both"], default="both", help="Format: feed (4:5), story (9:16), atau both")
    args = parser.parse_args()

    campaigns = load_json(CAMPAIGNS_FILE, [])
    if not campaigns:
        sys.exit("[error] data/tools_campaigns.json kosong.")

    history = load_json(HISTORY_FILE, {"cycle_slugs": [], "posts": []})

    # Safety Guardrail: 6-hour anti-duplicate cooldown (prevents accidental double-posting)
    if not args.dry_run and not args.slug.strip():
        recent = history.get("posts") or []
        if recent:
            last_ts = recent[0].get("at") or recent[0].get("timestamp_utc") or ""
            try:
                elapsed_h = (dt.datetime.now(dt.timezone.utc) - dt.datetime.fromisoformat(last_ts)).total_seconds() / 3600.0
                if elapsed_h < 6.0:
                    print(f"[safety] Cooldown aktif: Feed/Story baru tayang {elapsed_h:.1f} jam lalu (< 6 jam). Skip agar aman dari spam Meta.")
                    return
            except Exception:
                pass

    item = pick_next_campaign(campaigns, history, args.slug.strip())

    feed_path = FEED_DIR / f"{item['slug']}.png"
    story_path = STORY_DIR / f"{item['slug']}.png"
    print(f"[autoposter] Dipilih : {item['name']} ({item['slug']}) | Mode: {args.mode}")
    print(f"[autoposter] Feed 4:5: {feed_path.name} (exists={feed_path.exists()})")
    print(f"[autoposter] Story   : {story_path.name} (exists={story_path.exists()})")

    if args.dry_run:
        print("\n--- DRY-RUN CAPTION ---")
        print(item["caption"])
        print("--- END DRY-RUN ---")
        return

    page_id = str(os.environ.get("FB_PAGE_ID") or "").strip().strip("\"'")
    token = str(os.environ.get("FB_PAGE_ACCESS_TOKEN") or "").strip().strip("\"'")
    if not page_id or not token:
        sys.exit("[error] Secret FB_PAGE_ID atau FB_PAGE_ACCESS_TOKEN belum diisi di GitHub Secrets.")

    prefix = token[:10] if len(token) >= 10 else token
    suffix = token[-4:] if len(token) >= 4 else ""
    print(f"[*] Validasi Token (Paduka Style): Panjang={len(token)}, Format='{prefix}...{suffix}', Spasi={token.count(' ')}")

    token = resolve_page_token(page_id, token)

    post_id, comment_id, story_id = "", "", ""
    if args.mode in ("feed", "both"):
        post_id, comment_id = publish_feed(page_id, token, item)
    if args.mode in ("story", "both"):
        if args.mode == "both":
            time.sleep(6)  # Smooth pacing between Feed and Story upload
        try:
            story_id = publish_story(page_id, token, item)
        except Exception as exc:
            print(f"[warn] Story 9:16 gagal tayang: {exc}")
            if args.mode == "story":
                raise

    cycle = history.get("cycle_slugs") or []
    if item["slug"] not in cycle:
        cycle.append(item["slug"])
    history["cycle_slugs"] = cycle

    posts = history.get("posts") or []
    posts.insert(
        0,
        {
            "at": dt.datetime.now(dt.timezone.utc).isoformat(),
            "slug": item["slug"],
            "name": item["name"],
            "mode": args.mode,
            "post_id": post_id,
            "comment_id": comment_id,
            "story_id": story_id,
        },
    )
    history["posts"] = posts[:200]
    save_json(HISTORY_FILE, history)
    print(f"[autoposter] history.json diperbarui ({len(cycle)}/{len(campaigns)} siklus).")


if __name__ == "__main__":
    main()
