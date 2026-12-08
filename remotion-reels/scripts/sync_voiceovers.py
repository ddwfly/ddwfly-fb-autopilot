import asyncio
import json
import os
import edge_tts

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUB = os.path.join(ROOT, "public", "audio")
OUT_TS = os.path.join(ROOT, "src", "voiceTimings.ts")
os.makedirs(PUB, exist_ok=True)

FPS = 30
VO_DELAY_FRAMES = 6

# 6 aligned spoken segments per preset: [hook, bullet1, bullet2, bullet3, trust, cta]
PRESET_SCRIPTS = {
    "Reel-PdfTools": {
        "file": "vo-pdf.mp3",
        "segments": [
            "Jangan bayar fotocopy! Sekarang edit dan tanda tangan PDF bisa langsung di HP.",
            "Gabung KTP depan belakang jadi satu lembar PDF.",
            "Geser tanda tangan digital pas di atas garis.",
            "Kompres berkas CPNS dan OCR scan teks otomatis.",
            "Seratus persen privasi aman, tanpa login, dan gratis selamanya.",
            "Coba sekarang di tools dot ddwfly dot com. Link ada di komentar pertama!",
        ],
    },
    "Reel-YouTubeSRT": {
        "file": "vo-yt.mp3",
        "segments": [
            "Malas ngetik ulang video YouTube? Ubah jadi teks bersih hanya tiga detik!",
            "Salin teks bersih dan terjemahkan ke Indonesia atau Arab.",
            "Rekam suara bicara langsung jadi subtitle SRT buat CapCut.",
            "Edit, konversi, dan geser timing subtitle dengan mudah.",
            "Seratus persen privasi aman, tanpa aplikasi, dan gratis selamanya.",
            "Coba sekarang di tools dot ddwfly dot com. Link ada di komentar pertama!",
        ],
    },
    "Reel-StructCalc": {
        "file": "vo-slab.mp3",
        "segments": [
            "Anak Teknik Sipil wajib simpan! Hitung plat lantai dan balok beton satu klik.",
            "Hitung plat lantai dua arah lengkap kontrol lendutan SNI.",
            "Lihat grafik rasio keamanan ala ETABS dan denah CAD dua dimensi.",
            "Otomatis hitung volume beton dan kebutuhan besi lonjor dua belas meter.",
            "Diproses lokal di browser, tanpa login, dan gratis selamanya.",
            "Coba sekarang di tools dot ddwfly dot com. Link ada di komentar pertama!",
        ],
    },
    "Reel-KPR": {
        "file": "vo-kpr.mp3",
        "segments": [
            "Mau ambil KPR rumah? Cek dulu total bunganya biar tidak kaget!",
            "Simulasikan bunga fixed dan floating secara akurat.",
            "Hitung uang muka, cicilan bulanan, sampai total bunga lunas.",
            "Cek estimasi gaji minimum sebelum ajukan ke bank.",
            "Seratus persen privasi aman, tanpa daftar, dan gratis selamanya.",
            "Coba sekarang di tools dot ddwfly dot com. Link ada di komentar pertama!",
        ],
    },
    "Reel-Putaran2-Top3": {
        "file": "vo-round2-top3.mp3",
        "segments": [
            "Tiga tool gratis wajib buat anak kantoran dan pelamar kerja!",
            "Pertama, PDF Tools untuk gabung KTP dan tanda tangan di HP.",
            "Kedua, Kompres Gambar untuk perkecil foto tanpa pecah.",
            "Ketiga, Kalkulator PPh dua satu untuk cek gaji bersih otomatis.",
            "Semua diproses lokal di browser, tanpa login, dan gratis selamanya.",
            "Buka tools dot ddwfly dot com sekarang. Link ada di komentar pertama!",
        ],
    },
}


async def gen_preset(pid: str, cfg: dict):
    segments = cfg["segments"]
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

    out_mp3 = os.path.join(PUB, cfg["file"])
    with open(out_mp3, "wb") as f:
        f.write(audio_chunks)

    total_audio_s = (len(audio_chunks) * 8) / 48000.0

    # Align each of the 6 segments to exact spoken word timestamps
    seg_starts_s = []
    if len(words) >= 6:
        w_cursor = 0
        for s_idx, s in enumerate(segments):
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
        total_chars = sum(len(s) for s in segments)
        acc = 0
        for s in segments:
            seg_starts_s.append(total_audio_s * (acc / total_chars))
            acc += len(s)

    # Build punchy 3-4 word live karaoke caption phrases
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

    timing = {
        "durationInFrames": total_frames,
        "s2Start": s2,
        "b1Start": b1,
        "b2Start": b2,
        "b3Start": b3,
        "s3Start": s3,
        "s4Start": s4,
        "captions": captions,
    }
    print(f"{pid:20s} | {total_audio_s:.1f}s ({total_frames}f) | words={len(words):2d} | s2={s2} b1={b1} b2={b2} b3={b3} s3={s3} s4={s4}")
    return pid, timing


async def main():
    pairs = await asyncio.gather(*(gen_preset(pid, cfg) for pid, cfg in PRESET_SCRIPTS.items()))
    results = dict(pairs)

    ts = (
        "export interface CaptionCue {\n"
        "  startFrame: number;\n"
        "  endFrame: number;\n"
        "  text: string;\n"
        "}\n\n"
        "export interface VoiceTiming {\n"
        "  durationInFrames: number;\n"
        "  s2Start: number;\n"
        "  b1Start: number;\n"
        "  b2Start: number;\n"
        "  b3Start: number;\n"
        "  s3Start: number;\n"
        "  s4Start: number;\n"
        "  captions: CaptionCue[];\n"
        "}\n\n"
        "export const VOICE_TIMINGS: Record<string, VoiceTiming> = "
        + json.dumps(results, indent=2, ensure_ascii=False)
        + ";\n"
    )
    with open(OUT_TS, "w", encoding="utf-8") as f:
        f.write(ts)
    print("Wrote", OUT_TS)


if __name__ == "__main__":
    asyncio.run(main())
