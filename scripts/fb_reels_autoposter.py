#!/usr/bin/env python3
"""
DDWFLY Tools — Automated Remotion Facebook Reels Generator & Publisher
Generates word-synced Indonesian Neural VO (edge-tts), renders 1080x1920 H.264 MP4
via Remotion (with randomized Netflix-style DDWFLY intros), and publishes directly
to Facebook Page Reels via Meta Graph API v21.0 + auto first comment.
"""

import argparse
import asyncio
import datetime as dt
import json
import os
import random
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import edge_tts

ROOT = Path(__file__).resolve().parent.parent
CAMPAIGNS_FILE = ROOT / "data" / "reels_campaigns.json"
HISTORY_FILE = ROOT / "reels_history.json"
REMOTION_DIR = ROOT / "remotion-reels"
AUDIO_DIR = REMOTION_DIR / "public" / "audio"
OUT_DIR = REMOTION_DIR / "out"
GRAPH_BASE = "https://graph.facebook.com/v21.0"

FPS = 30
VO_DELAY_FRAMES = 6
INTRO_POOL = ["D", "DDWFLY", "DDWFLY.COM"]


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


def graph_post(endpoint: str, payload: dict, timeout: int = 60) -> dict:
    url = f"{GRAPH_BASE}/{endpoint.lstrip('/')}"
    encoded = urllib.parse.urlencode(payload).encode("utf-8")
    req = urllib.request.Request(url, data=encoded, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Graph API POST HTTP {exc.code}: {body}") from exc


def resolve_page_token(page_id: str, token: str) -> str:
    """Auto-resolve Page Access Token via /me/accounts if a User Token was provided."""
    try:
        data = graph_get("me/accounts", {"fields": "id,name,access_token", "access_token": token})
        for pg in data.get("data") or []:
            if str(pg.get("id")) == str(page_id) and pg.get("access_token"):
                print(f"[reels] Auto-resolved Page Access Token untuk '{pg.get('name')}' ({page_id}).")
                return pg["access_token"]
    except Exception:
        pass
    return token


def pick_next_episode(campaigns: list, history: dict, forced_slug: str = "") -> dict:
    target_slug = forced_slug or (history.get("agent_next_slug") or "")
    if target_slug:
        for item in campaigns:
            if item["slug"] == target_slug:
                if not forced_slug:
                    print(f"[reels] Mengikuti antrean anti-bentrok dari Ops Agent: {target_slug}")
                return item
        if forced_slug:
            raise SystemExit(f"[error] Slug '{forced_slug}' tidak ditemukan di data/reels_campaigns.json")

    posted_cycle = set(history.get("cycle_slugs") or [])
    remaining = [c for c in campaigns if c["slug"] not in posted_cycle]
    if not remaining:
        history["cycle_slugs"] = []
        remaining = campaigns
    return remaining[0]


def pick_intro_variant(history: dict, forced_intro: str = "") -> str:
    if forced_intro in INTRO_POOL:
        return forced_intro
    last_intro = history.get("last_intro", "")
    candidates = [v for v in INTRO_POOL if v != last_intro] or INTRO_POOL
    return random.choice(candidates)


async def generate_synced_voiceover(segments: list[str], out_mp3: Path) -> dict:
    """Generate Indonesian Neural VO and compute exact WordBoundary frame timings."""
    full_text = " ".join(segments)
    comm = edge_tts.Communicate(
        full_text,
        voice="id-ID-GadisNeural",
        rate="+15%",
        boundary="WordBoundary",
    )
    audio_chunks = bytearray()
    words = []
    async for chunk in comm.stream():
        if chunk["type"] == "audio":
            audio_chunks.extend(chunk["data"])
        elif chunk["type"] in ("WordBoundary", "SentenceBoundary"):
            start_s = chunk["offset"] / 1e7
            dur_s = chunk["duration"] / 1e7
            words.append({
                "text": chunk["text"],
                "start": start_s,
                "end": start_s + dur_s,
            })

    out_mp3.parent.mkdir(parents=True, exist_ok=True)
    out_mp3.write_bytes(audio_chunks)
    total_audio_s = (len(audio_chunks) * 8) / 48000.0

    # Align the 6 spoken segments to exact word timestamps
    seg_starts_s = []
    if len(words) >= 6:
        w_cursor = 0
        for s in segments:
            tokens = [t.strip(".,!?").lower() for t in s.split() if t.strip(".,!?")]
            first_tok = tokens[0] if tokens else ""
            found = None
            for k in range(w_cursor, min(len(words), w_cursor + 10)):
                wt = words[k]["text"].strip(".,!?").lower()
                if wt == first_tok or (first_tok and (first_tok.startswith(wt) or wt.startswith(first_tok))):
                    found = k
                    break
            if found is not None:
                seg_starts_s.append(words[found]["start"])
                w_cursor = found + max(1, len(tokens) - 1)
            else:
                seg_starts_s.append(words[min(w_cursor, len(words) - 1)]["start"])
                w_cursor = min(len(words) - 1, w_cursor + len(tokens))
    else:
        total_chars = max(1, sum(len(s) for s in segments))
        acc = 0
        for s in segments:
            seg_starts_s.append(total_audio_s * (acc / total_chars))
            acc += len(s)

    # Build live 3-4 word karaoke caption phrases
    captions = []
    if words:
        buf = []
        for w in words:
            buf.append(w)
            if len(buf) >= 4 or w["text"].endswith((".", "!", "?", ",")):
                captions.append({
                    "startFrame": VO_DELAY_FRAMES + int(round(buf[0]["start"] * FPS)),
                    "endFrame": VO_DELAY_FRAMES + int(round((buf[-1]["end"] + 0.14) * FPS)),
                    "text": " ".join(x["text"] for x in buf),
                })
                buf = []
        if buf:
            captions.append({
                "startFrame": VO_DELAY_FRAMES + int(round(buf[0]["start"] * FPS)),
                "endFrame": VO_DELAY_FRAMES + int(round((buf[-1]["end"] + 0.16) * FPS)),
                "text": " ".join(x["text"] for x in buf),
            })

    to_f = lambda s: VO_DELAY_FRAMES + int(round(s * FPS))
    total_frames = VO_DELAY_FRAMES + int(round((total_audio_s + 1.3) * FPS))
    s2 = max(36, to_f(seg_starts_s[1]) - 5)
    b1 = to_f(seg_starts_s[1])
    b2 = max(b1 + 20, to_f(seg_starts_s[2]))
    b3 = max(b2 + 20, to_f(seg_starts_s[3]))
    s3 = max(b3 + 28, to_f(seg_starts_s[4]) - 5)
    s4 = max(s3 + 36, to_f(seg_starts_s[5]) - 5)

    print(
        f"[reels] VO generated ({total_audio_s:.1f}s, {len(words)} words) -> "
        f"s2={s2} b1={b1} b2={b2} b3={b3} s3={s3} s4={s4} total={total_frames}f"
    )
    return {
        "durationInFrames": total_frames,
        "s2Start": s2,
        "b1Start": b1,
        "b2Start": b2,
        "b3Start": b3,
        "s3Start": s3,
        "s4Start": s4,
        "captions": captions,
    }


def render_reel_mp4(item: dict, timing: dict, intro_variant: str, vo_filename: str) -> Path:
    """Invoke Remotion CLI to render DynamicReel to a Facebook-ready H.264 MP4."""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    props_file = OUT_DIR / f"props-{item['slug']}.json"
    out_mp4 = OUT_DIR / f"reel-{item['slug']}.mp4"

    props = {
        "category": item["category"],
        "hook": item["hook"],
        "title": item["title"],
        "bullets": item["bullets"],
        "url": item["url"],
        "accentA": item["accentA"],
        "accentB": item["accentB"],
        "voiceoverFile": vo_filename,
        "timing": timing,
        "introVariant": intro_variant,
    }
    save_json(props_file, props)

    cmd = [
        "npx",
        "remotion",
        "render",
        "src/index.ts",
        "DynamicReel",
        str(out_mp4),
        f"--props={props_file}",
        "--codec=h264",
        "--pixel-format=yuv420p",
        "--audio-codec=aac",
    ]
    if os.name == "nt":
        cmd = ["cmd", "/c"] + cmd

    print(f"[reels] Rendering Remotion MP4 (intro={intro_variant}): {out_mp4.name}")
    subprocess.run(cmd, cwd=str(REMOTION_DIR), check=True)
    if not out_mp4.exists() or out_mp4.stat().st_size == 0:
        raise RuntimeError(f"Rendered MP4 missing or empty: {out_mp4}")
    print(f"[reels] MP4 ready: {out_mp4.name} ({out_mp4.stat().st_size / (1024 * 1024):.2f} MB)")
    return out_mp4


def publish_facebook_reel(page_id: str, token: str, mp4_path: Path, item: dict) -> tuple[str, str]:
    """Publish local MP4 to Facebook Page Reels using Meta Graph API v21.0 3-step upload."""
    # Step 1: Initialize Reels upload session
    print(f"[reels] Step 1/3: Initialize Facebook Reels upload session...")
    init_res = graph_post(
        f"{page_id}/video_reels",
        {"upload_phase": "start", "access_token": token},
    )
    video_id = str(init_res.get("video_id") or "")
    upload_url = init_res.get("upload_url") or f"https://rupload.facebook.com/video-upload/v21.0/{video_id}"
    if not video_id:
        raise RuntimeError(f"Failed to initialize Reels upload session: {init_res}")
    print(f"[reels] Session initialized: video_id={video_id}")

    # Step 2: Upload MP4 binary bytes to rupload.facebook.com
    mp4_bytes = mp4_path.read_bytes()
    print(f"[reels] Step 2/3: Uploading {len(mp4_bytes)} bytes to rupload.facebook.com...")
    up_req = urllib.request.Request(
        upload_url,
        data=mp4_bytes,
        method="POST",
        headers={
            "Authorization": f"OAuth {token}",
            "offset": "0",
            "file_size": str(len(mp4_bytes)),
            "Content-Type": "application/octet-stream",
        },
    )
    try:
        with urllib.request.urlopen(up_req, timeout=180) as resp:
            up_body = json.loads(resp.read().decode("utf-8"))
            if not up_body.get("success", True):
                raise RuntimeError(f"Reels binary upload returned failure: {up_body}")
            print(f"[reels] Binary upload success: {up_body}")
    except urllib.error.HTTPError as exc:
        err = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Reels binary upload HTTP {exc.code}: {err}") from exc

    # Step 3: Finalize & publish Reel
    print(f"[reels] Step 3/3: Publishing Reel to Facebook Page...")
    fin_res = graph_post(
        f"{page_id}/video_reels",
        {
            "upload_phase": "finish",
            "video_id": video_id,
            "video_state": "PUBLISHED",
            "description": item["caption"],
            "access_token": token,
        },
        timeout=90,
    )
    print(f"[reels] Facebook Reel published! response={fin_res}")

    # Auto first comment with direct tool link (wait briefly for Reel object propagation)
    comment_id = ""
    if video_id and item.get("first_comment"):
        time.sleep(5)
        try:
            c_res = graph_post(
                f"{video_id}/comments",
                {"message": item["first_comment"], "access_token": token},
            )
            comment_id = str(c_res.get("id") or "")
            print(f"[reels] Komentar pertama (link) terkirim! comment_id={comment_id}")
        except Exception as exc:
            print(f"[warn] Reel tayang tapi komentar pertama gagal: {exc}")

    return video_id, comment_id


def main():
    parser = argparse.ArgumentParser(description="DDWFLY Tools Facebook Reels Autoposter")
    parser.add_argument("--dry-run", action="store_true", help="Generate VO & render MP4 without publishing to FB")
    parser.add_argument("--slug", default="", help="Force a specific episode slug from reels_campaigns.json")
    parser.add_argument("--intro", default="", help="Force intro variant: D, DDWFLY, or DDWFLY.COM")
    args = parser.parse_args()

    campaigns = load_json(CAMPAIGNS_FILE, [])
    if not campaigns:
        raise SystemExit("[error] data/reels_campaigns.json kosong atau tidak ditemukan.")

    history = load_json(HISTORY_FILE, {"cycle_slugs": [], "last_intro": "", "posts": []})

    # Safety Guardrail: 12-hour anti-duplicate cooldown for Reels
    if not args.dry_run and not args.slug:
        recent = history.get("posts") or []
        if recent:
            last_ts = recent[-1].get("timestamp_utc") or ""
            try:
                elapsed_h = (dt.datetime.now(dt.timezone.utc) - dt.datetime.fromisoformat(last_ts)).total_seconds() / 3600.0
                if elapsed_h < 12.0:
                    print(f"[safety] Cooldown aktif: Reels baru tayang {elapsed_h:.1f} jam lalu (< 12 jam). Skip agar aman dari spam Meta.")
                    return
            except Exception:
                pass

    item = pick_next_episode(campaigns, history, forced_slug=args.slug)
    intro_variant = pick_intro_variant(history, forced_intro=args.intro)

    print(f"[reels] Episode dipilih: {item['slug']} ({item['title']}) | Intro: {intro_variant}")

    vo_filename = "vo-dynamic.mp3"
    timing = asyncio.run(generate_synced_voiceover(item["segments"], AUDIO_DIR / vo_filename))
    mp4_path = render_reel_mp4(item, timing, intro_variant, vo_filename)

    if args.dry_run:
        print(f"[reels] DRY-RUN selesai. File MP4 lokal: {mp4_path}")
        return

    page_id = os.environ.get("FB_PAGE_ID", "").strip()
    token = os.environ.get("FB_PAGE_ACCESS_TOKEN", "").strip()
    if not page_id or not token:
        raise SystemExit("[error] FB_PAGE_ID dan FB_PAGE_ACCESS_TOKEN wajib diset di environment/secrets.")

    page_token = resolve_page_token(page_id, token)
    video_id, comment_id = publish_facebook_reel(page_id, page_token, mp4_path, item)

    # Record history
    cycle = history.get("cycle_slugs") or []
    if item["slug"] not in cycle:
        cycle.append(item["slug"])
    history["cycle_slugs"] = cycle
    history["last_intro"] = intro_variant
    history["agent_next_slug"] = ""
    posts = history.get("posts") or []
    posts.append({
        "timestamp_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "slug": item["slug"],
        "intro": intro_variant,
        "video_id": video_id,
        "comment_id": comment_id,
    })
    history["posts"] = posts[-100:]
    save_json(HISTORY_FILE, history)
    print(f"[reels] reels_history.json diperbarui ({len(cycle)}/{len(campaigns)} siklus saat ini).")


if __name__ == "__main__":
    main()
