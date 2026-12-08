#!/usr/bin/env python3
"""
DDWFLY Tools — Automated Facebook Page Publisher (Zero External Dependencies)
Posts 1 rotating tool showcase (OG Image + Caption + Auto First Comment with Link)
to a Facebook Page via Meta Graph API v21.0.
"""

import argparse
import datetime as dt
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CAMPAIGNS_FILE = ROOT / "data" / "tools_campaigns.json"
HISTORY_FILE = ROOT / "history.json"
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


def resolve_page_token(page_id: str, token: str) -> str:
    """If the secret holds a User Token, automatically resolve the Page Access Token via /me/accounts."""
    try:
        data = graph_get("me/accounts", {"fields": "id,name,access_token", "access_token": token})
        for pg in data.get("data") or []:
            if str(pg.get("id")) == str(page_id) and pg.get("access_token"):
                print(f"[autoposter] Auto-resolved Page Access Token untuk '{pg.get('name')}' ({page_id}).")
                return pg["access_token"]
    except Exception:
        # Already a Page Access Token (calling /me/accounts on a Page token fails) -> use directly
        pass
    return token


def graph_post(endpoint: str, payload: dict) -> dict:
    url = f"{GRAPH_BASE}/{endpoint.lstrip('/')}"
    encoded = urllib.parse.urlencode(payload).encode("utf-8")
    req = urllib.request.Request(url, data=encoded, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Graph API HTTP {exc.code}: {body}") from exc


def pick_next_campaign(campaigns: list, history: dict, forced_slug: str = "") -> dict:
    if forced_slug:
        for item in campaigns:
            if item["slug"] == forced_slug:
                return item
        raise SystemExit(f"[error] Slug '{forced_slug}' tidak ditemukan di tools_campaigns.json")

    posted_cycle = set(history.get("cycle_slugs") or [])
    remaining = [c for c in campaigns if c["slug"] not in posted_cycle]
    if not remaining:
        # All 17 tools have been posted -> start a fresh cycle
        history["cycle_slugs"] = []
        remaining = campaigns
    return remaining[0]


def main():
    parser = argparse.ArgumentParser(description="DDWFLY Tools Facebook Page Autoposter")
    parser.add_argument("--dry-run", action="store_true", help="Simulasi tanpa mengirim ke Facebook")
    parser.add_argument("--slug", default="", help="Paksa posting slug tool tertentu (opsional)")
    args = parser.parse_args()

    campaigns = load_json(CAMPAIGNS_FILE, [])
    if not campaigns:
        sys.exit("[error] data/tools_campaigns.json kosong.")

    history = load_json(HISTORY_FILE, {"cycle_slugs": [], "posts": []})
    item = pick_next_campaign(campaigns, history, args.slug.strip())

    print(f"[autoposter] Dipilih: {item['name']} ({item['slug']})")
    print(f"[autoposter] Gambar : {item['image_url']}")
    print(f"[autoposter] Komentar #1: {item['first_comment']}")

    if args.dry_run:
        print("\n--- DRY-RUN CAPTION ---")
        print(item["caption"])
        print("--- END DRY-RUN (tidak ada perubahan ke Facebook/history.json) ---")
        return

    page_id = (os.environ.get("FB_PAGE_ID") or "").strip()
    token = (os.environ.get("FB_PAGE_ACCESS_TOKEN") or "").strip()
    if not page_id or not token:
        sys.exit(
            "[error] Secret FB_PAGE_ID atau FB_PAGE_ACCESS_TOKEN belum diisi di GitHub Secrets.\n"
            "Jalankan dengan --dry-run untuk tes lokal tanpa token."
        )

    token = resolve_page_token(page_id, token)

    # 1. Publish photo post with caption (no link in caption -> better organic reach)
    post_res = graph_post(
        f"{page_id}/photos",
        {
            "url": item["image_url"],
            "caption": item["caption"],
            "published": "true",
            "access_token": token,
        },
    )
    post_id = post_res.get("post_id") or post_res.get("id")
    print(f"[autoposter] Berhasil tayang! post_id={post_id}")

    # 2. Auto-add first comment containing the direct tool URL
    comment_id = ""
    if post_id and item.get("first_comment"):
        try:
            c_res = graph_post(
                f"{post_id}/comments",
                {
                    "message": item["first_comment"],
                    "access_token": token,
                },
            )
            comment_id = c_res.get("id", "")
            print(f"[autoposter] Komentar pertama (link) terkirim! comment_id={comment_id}")
        except Exception as exc:
            print(f"[warn] Postingan sukses tapi komentar pertama gagal: {exc}")

    # 3. Record history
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
            "post_id": post_id,
            "comment_id": comment_id,
        },
    )
    history["posts"] = posts[:200]
    save_json(HISTORY_FILE, history)
    print(f"[autoposter] history.json diperbarui ({len(cycle)}/{len(campaigns)} siklus).")


if __name__ == "__main__":
    main()
