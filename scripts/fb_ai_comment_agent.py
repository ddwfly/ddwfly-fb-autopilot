#!/usr/bin/env python3
"""
DDWFLY Tools — Contextual AI Comment Reply Agent (fb_ai_comment_agent.py)
Uses Meta Graph API v21.0 + Gemini API (Free Tier) to reply naturally and
relevantly to Facebook Page commenters with 5 strict anti-spam guardrails
for young Pages:
  1. Never replies to the Page's own comments or already-replied comments.
  2. Max 3 replies per run (runs every 3 hours) with 15-35s random human delay.
  3. Zero template copy-paste: Gemini reads both post context + commenter's exact words.
  4. Never spams links: only includes a tools.ddwfly.com URL if commenter asks for link/access.
  5. Automatically SKIPs spam, gibberish, hate/SARA, or bot promos.
Pure Python 3.11 stdlib (zero external dependencies).
"""

import argparse
import datetime as dt
import json
import os
import random
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HISTORY_FILE = ROOT / "comment_replies_history.json"
GRAPH_BASE = "https://graph.facebook.com/v21.0"
GEMINI_FALLBACK_MODELS = ["gemini-3.8-flash", "gemini-2.5-flash", "gemini-flash-latest"]
MAX_REPLIES_PER_RUN = 3

TOOLS_DIRECTORY = (
    "Daftar alat gratis 100% di browser (tanpa aplikasi/login) di DDWFLY Tools:\n"
    "- PDF Tools (gabung KTP/PDF, TTD digital, kompres CPNS <=500KB, OCR)\n"
    "- YouTube Transkrip & Subtitle .SRT CapCut + Rekam Suara\n"
    "- StructCalc Pro (Plat Lantai & Balok Beton SNI)\n"
    "- Kalkulator KPR Rumah (fixed + floating)\n"
    "- Kalkulator PPh 21 TER & Gaji Bersih\n"
    "- Kalkulator KUR UMKM\n"
    "- Kalkulator Margin & Harga Jual\n"
    "- Kalkulator Pesangon PP 35/2021\n"
    "- Kalkulator Investasi Bunga Majemuk\n"
    "- Kompres Foto & Resize Gambar\n"
    "- Portal Utama (17+ Tool Gratis DDWFLY Tools)\n"
)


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
        with urllib.request.urlopen(req, timeout=25) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Graph API GET HTTP {exc.code}: {body[:240]}") from exc


def graph_post(endpoint: str, payload: dict) -> dict:
    url = f"{GRAPH_BASE}/{endpoint.lstrip('/')}"
    encoded = urllib.parse.urlencode(payload).encode("utf-8")
    req = urllib.request.Request(url, data=encoded, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Graph API POST HTTP {exc.code}: {body[:240]}") from exc


def resolve_page_token(page_id: str, token: str) -> str:
    try:
        data = graph_get("me/accounts", {"fields": "id,name,access_token", "access_token": token})
        for pg in data.get("data") or []:
            if str(pg.get("id")) == str(page_id) and pg.get("access_token"):
                return pg["access_token"]
    except Exception:
        pass
    return token


def discover_gemini_models(api_key: str) -> list[str]:
    """Auto-discover available Gemini Flash models supporting generateContent so model deprecations never break the agent."""
    try:
        url = f"https://generativelanguage.googleapis.com/v1beta/models?key={urllib.parse.quote(api_key)}"
        req = urllib.request.Request(url, method="GET")
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        flash_models = []
        for m in data.get("models") or []:
            methods = m.get("supportedGenerationMethods") or []
            name = (m.get("name") or "").replace("models/", "")
            if "generateContent" in methods and "flash" in name and "image" not in name and "tts" not in name and "audio" not in name:
                flash_models.append(name)
        if flash_models:
            # Prefer newest non-lite flash models first
            flash_models.sort(key=lambda x: ("lite" in x, "preview" in x, x), reverse=False)
            # Put higher version numbers first while keeping stable before preview
            flash_models.sort(key=lambda x: ("lite" in x, "exp" in x))
            return flash_models[:5]
    except Exception:
        pass
    return GEMINI_FALLBACK_MODELS


def generate_ai_reply(api_key: str, post_text: str, commenter_name: str, comment_text: str) -> str:
    """Call Gemini REST API (free tier) to craft a concise, human, contextual Indonesian reply."""
    prompt = (
        "Kamu adalah admin ramah dari Halaman Facebook 'DWFLY Tools' (portal 17+ alat online gratis "
        "yang diproses 100% lokal di browser HP/PC tanpa install aplikasi dan tanpa login).\n\n"
        f"{TOOLS_DIRECTORY}\n"
        "ATURAN WAJIB (KEAMANAN PAGE MUDA):\n"
        "1. Jawab dalam Bahasa Indonesia yang santai, sopan, hangat seperti admin manusia asli (MAKSIMAL 2 kalimat singkat, <= 240 karakter).\n"
        "2. Jawaban HARUS relevan dan langsung menjawab pertanyaan/komentar pengguna berdasarkan konteks postingan.\n"
        "3. ZERO-LINK RULE (MUTLAK): DILARANG KERAS menulis link URL, http, https, www, atau nama domain berakhiran .com/.html! "
        "Jika pengguna meminta link atau cara membuka alat yang dibahas di postingan, arahkan ramah ke 'komentar paling atas'. "
        "Jika pengguna bertanya alat lain yang berbeda dari postingan, sebutkan nama menunya lalu arahkan ke 'tombol Kunjungi Situs di profil Page kami'.\n"
        "4. Jika komentar berupa spam, promosi judi/pinjol/jualan tak terkait, kata kasar, SARA, politik, atau teks acak tidak jelas, "
        "balas HANYA dengan satu kata persis: SKIP\n"
        "5. Jangan gunakan tanda kutip di awal/akhir balasan, jangan terlalu formal seperti robot.\n\n"
        f"Konteks Postingan Page:\n{post_text[:500]}\n\n"
        f"Nama Pengomentar: {commenter_name or 'Kak'}\n"
        f"Komentar Pengguna:\n{comment_text[:400]}\n\n"
        "Balasan Admin (atau SKIP):"
    )

    body = json.dumps({
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.65,
            "maxOutputTokens": 512,
            "thinkingConfig": {"thinkingBudget": 0},
        },
    }).encode("utf-8")

    models_to_try = discover_gemini_models(api_key)
    print(f"[ai-comment] Gemini models detected: {models_to_try}")
    last_err = None
    for model in models_to_try:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={urllib.parse.quote(api_key)}"
        req = urllib.request.Request(
            url,
            data=body,
            method="POST",
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                candidates = data.get("candidates") or []
                if not candidates:
                    return "SKIP"
                parts = (candidates[0].get("content") or {}).get("parts") or []
                text = "".join(p.get("text", "") for p in parts).strip()
                text = text.strip('"').strip("'").strip()
                # Hard Zero-Link Guardrail: strip any accidental URL or domain
                text = re.sub(r"https?://\S+|www\.\S+|\b[\w.-]+\.(?:com|html|id|org|net)\S*", "", text, flags=re.I)
                text = re.sub(r"\s{2,}", " ", text).strip()
                return text or "SKIP"
        except urllib.error.HTTPError as exc:
            err_body = exc.read().decode("utf-8", errors="replace")
            last_err = f"{model} HTTP {exc.code}: {err_body[:200]}"
            continue
        except Exception as exc:
            last_err = f"{model}: {exc}"
            continue

    raise RuntimeError(f"Gemini API gagal di semua model: {last_err}")


def main():
    parser = argparse.ArgumentParser(description="DDWFLY AI Contextual Comment Reply Agent")
    parser.add_argument("--dry-run", action="store_true", help="Simulasi balasan AI tanpa mengirim ke Facebook")
    parser.add_argument("--test-comment", default="", help="Uji respon Gemini dengan contoh komentar simulasi")
    args = parser.parse_args()

    gemini_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not gemini_key:
        raise SystemExit("[error] GEMINI_API_KEY belum diset di GitHub Secrets / environment.")

    # Optional self-test mode to verify Gemini API quality immediately
    if args.test_comment:
        sample_post = (
            "PDF Tools All-in-One: Gabung KTP depan-belakang, tanda tangan digital, "
            "kompres PDF CPNS <= 500 KB, & OCR scan teks langsung di browser HP 100% lokal."
        )
        reply = generate_ai_reply(gemini_key, sample_post, "Budi", args.test_comment)
        print(f"[ai-comment] TEST COMMENT: {args.test_comment}")
        print(f"[ai-comment] AI REPLY    : {reply}")
        if args.dry_run:
            return

    page_id = str(os.environ.get("FB_PAGE_ID", "")).strip().strip("\"'")
    token = str(os.environ.get("FB_PAGE_ACCESS_TOKEN", "")).strip().strip("\"'")
    if not page_id or not token:
        print("[warn] FB_PAGE_ID atau FB_PAGE_ACCESS_TOKEN belum diset. Skip aman.")
        return

    prefix = token[:10] if len(token) >= 10 else token
    suffix = token[-4:] if len(token) >= 4 else ""
    print(f"[*] Validasi Token (Paduka Style): Panjang={len(token)}, Format='{prefix}...{suffix}', Spasi={token.count(' ')}")

    page_token = resolve_page_token(page_id, token)
    history = load_json(HISTORY_FILE, {"replied_ids": [], "replies": []})
    replied_set = set(history.get("replied_ids") or [])

    try:
        posts_res = graph_get(
            f"{page_id}/published_posts",
            {
                "fields": "id,message,created_time,comments.limit(20){id,message,from,created_time,comment_count}",
                "limit": "10",
                "access_token": page_token,
            },
        )
    except Exception as exc:
        print(f"[warn] Gagal membaca published_posts Facebook (cek FB_PAGE_ACCESS_TOKEN / izin Page): {exc}")
        return
    posts = posts_res.get("data") or []
    print(f"[ai-comment] Memeriksa komentar di {len(posts)} postingan terbaru...")

    sent_count = 0
    state_changed = False
    abort_due_to_api_error = False
    for post in posts:
        if sent_count >= MAX_REPLIES_PER_RUN or abort_due_to_api_error:
            break
        post_msg = post.get("message") or "Postingan DDWFLY Tools"
        comments = (post.get("comments") or {}).get("data") or []

        for c in comments:
            if sent_count >= MAX_REPLIES_PER_RUN or abort_due_to_api_error:
                break
            cid = str(c.get("id") or "")
            c_msg = (c.get("message") or "").strip()
            author = c.get("from") or {}
            author_id = str(author.get("id") or "")
            author_name = (author.get("name") or "").split()[0] if author.get("name") else ""

            # Guardrail 1: Skip empty, own Page comments, already-replied comments, or comments with existing replies
            if not cid or not c_msg:
                continue
            if author_id == str(page_id):
                continue
            if cid in replied_set or int(c.get("comment_count") or 0) > 0:
                continue

            reply_text = generate_ai_reply(gemini_key, post_msg, author_name, c_msg)
            if not reply_text or reply_text.upper() == "SKIP":
                print(f"[ai-comment] SKIP komentar {cid}: '{c_msg[:60]}'")
                replied_set.add(cid)
                state_changed = True
                continue

            print(f"[ai-comment] Komentar ({cid}): '{c_msg[:70]}'")
            print(f"[ai-comment] Balasan AI      : '{reply_text}'")

            if args.dry_run:
                sent_count += 1
                continue

            # Guardrail 2: Human-like random delay between replies
            if sent_count > 0:
                delay = random.randint(15, 32)
                print(f"[ai-comment] Jeda aman {delay} detik sebelum balasan berikutnya...")
                time.sleep(delay)

            # Guardrail 3: Meta API circuit breaker — stop immediately on any Graph API error/rate-limit
            try:
                res = graph_post(
                    f"{cid}/comments",
                    {"message": reply_text, "access_token": page_token},
                )
            except Exception as exc:
                print(f"[safety-breaker] Meta API menolak balasan ({exc}). Hentikan run segera demi keamanan Page.")
                abort_due_to_api_error = True
                break

            reply_id = str(res.get("id") or "")
            print(f"[ai-comment] Terkirim! reply_id={reply_id}")

            replied_set.add(cid)
            state_changed = True
            recs = history.get("replies") or []
            recs.append({
                "timestamp_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
                "post_id": post.get("id", ""),
                "comment_id": cid,
                "reply_id": reply_id,
                "comment_snippet": c_msg[:80],
                "reply_snippet": reply_text[:120],
            })
            history["replies"] = recs[-100:]
            sent_count += 1

    if not args.dry_run and state_changed:
        history["replied_ids"] = list(replied_set)[-500:]
        save_json(HISTORY_FILE, history)
        print(f"[ai-comment] Selesai: {sent_count} balasan terkirim & state dicatat.")
    else:
        print(f"[ai-comment] Selesai: {sent_count} komentar diproses (dry_run={args.dry_run}).")


if __name__ == "__main__":
    main()
