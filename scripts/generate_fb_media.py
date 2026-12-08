#!/usr/bin/env python3
"""
Generate 17 Facebook Feed (4:5 = 1080x1350) and 17 Facebook Story (9:16 = 1080x1920)
graphics matching the DDWFLY Tools dark blueprint brand identity.
"""

import json
import math
import textwrap
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
CAMPAIGNS_FILE = ROOT / "data" / "tools_campaigns.json"
FEED_DIR = ROOT / "assets" / "feed"
STORY_DIR = ROOT / "assets" / "story"

CAT_THEMES = {
    "PDF & Dokumen": ((239, 68, 68), (245, 158, 11)),
    "Media & AI": ((139, 92, 246), (56, 189, 248)),
    "Teknik & Konstruksi": ((245, 158, 11), (14, 165, 233)),
    "Finansial & Pajak": ((16, 185, 129), (56, 189, 248)),
    "Gambar & PDF": ((236, 72, 153), (99, 102, 241)),
    "SEO & Blogger": ((14, 165, 233), (99, 102, 241)),
}


def load_font(size: int, bold: bool = False):
    candidates = (
        ["segoeuib.ttf", "arialbd.ttf", "C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf"]
        if bold
        else ["segoeui.ttf", "arial.ttf", "C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf"]
    )
    for c in candidates:
        try:
            return ImageFont.truetype(c, size)
        except Exception:
            pass
    return ImageFont.load_default()


def add_glow(base: Image.Image, cx: int, cy: int, r: int, color, blur: int = 120) -> Image.Image:
    ov = Image.new("RGBA", base.size, (0, 0, 0, 0))
    ImageDraw.Draw(ov).ellipse([cx - r, cy - r, cx + r, cy + r], fill=color)
    return Image.alpha_composite(base, ov.filter(ImageFilter.GaussianBlur(blur)))


def draw_mini_emblem(size: int) -> Image.Image:
    S = size * 2
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    pad, rad = int(S * 0.06), int(S * 0.24)
    d.rounded_rectangle([pad, pad, S - pad, S - pad], radius=rad, fill=(13, 21, 38, 245), outline=(56, 189, 248, 210), width=4)
    gcx, gcy = int(S * 0.44), int(S * 0.55)
    r_o, r_i, r_h = int(S * 0.24), int(S * 0.18), int(S * 0.09)
    for i in range(8):
        ang = (i * 2 * math.pi) / 8
        a0, a1, a2, a3 = ang - 0.22, ang - 0.15, ang + 0.15, ang + 0.22
        d.polygon([
            (gcx + r_i * math.cos(a0), gcy + r_i * math.sin(a0)),
            (gcx + r_o * math.cos(a1), gcy + r_o * math.sin(a1)),
            (gcx + r_o * math.cos(a2), gcy + r_o * math.sin(a2)),
            (gcx + r_i * math.cos(a3), gcy + r_i * math.sin(a3)),
        ], fill=(99, 102, 241, 255))
    d.ellipse([gcx - r_i, gcy - r_i, gcx + r_i, gcy + r_i], fill=(99, 102, 241, 255))
    d.ellipse([gcx - r_h, gcy - r_h, gcx + r_h, gcy + r_h], fill=(13, 21, 38, 255))
    d.polygon([(S*0.28, S*0.44), (S*0.56, S*0.30), (S*0.84, S*0.21), (S*0.68, S*0.40), (S*0.45, S*0.48)], fill=(245, 158, 11, 255))
    d.polygon([(S*0.42, S*0.55), (S*0.66, S*0.46), (S*0.82, S*0.38), (S*0.67, S*0.56), (S*0.49, S*0.61)], fill=(251, 191, 36, 255))
    return im.resize((size, size), Image.LANCZOS)


def extract_highlights(caption: str) -> list:
    bullets = []
    for line in caption.splitlines():
        s = line.strip()
        if s.startswith("•") or s.startswith("-"):
            bullets.append(s.lstrip("•- ").strip())
    if bullets:
        return bullets[:3]
    # Fallback: split first 2 sentences
    first_para = caption.split("\n\n")[0].replace("\n", " ").strip()
    return [first_para]


def render_poster(item: dict, W: int, H: int, is_story: bool, emblem: Image.Image) -> Image.Image:
    c1, c2 = CAT_THEMES.get(item.get("category", ""), ((56, 189, 248), (245, 158, 11)))
    img = Image.new("RGBA", (W, H), (7, 12, 24, 255))
    img = add_glow(img, int(W * 0.18), int(H * 0.18), 360, (*c1, 115), blur=140)
    img = add_glow(img, int(W * 0.85), int(H * 0.82), 380, (*c2, 105), blur=140)
    img = add_glow(img, int(W * 0.50), int(H * 0.48), 280, (79, 70, 229, 55), blur=130)

    # Subtle CAD blueprint grid
    grid = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grid)
    for gx in range(0, W, 54):
        gd.line([(gx, 0), (gx, H)], fill=(56, 189, 248, 16), width=1)
    for gy in range(0, H, 54):
        gd.line([(0, gy), (W, gy)], fill=(56, 189, 248, 16), width=1)
    img = Image.alpha_composite(img, grid)

    # UI overlay with true alpha
    ui = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ui)

    # Safe vertical margins (Story keeps top 240px & bottom 290px clear of FB Story chrome)
    top_y = 240 if is_story else 76
    bot_y = H - (290 if is_story else 88)
    pad_x = 84

    # 1. Brand Header Row (Emblem + DDWFLY TOOLS + Category Pill)
    img.paste(emblem, (pad_x, top_y), emblem)
    f_br = load_font(34, bold=True)
    w_ddw = d.textbbox((0, 0), "DDW", font=f_br)[2]
    w_fly = d.textbbox((0, 0), "FLY", font=f_br)[2]
    d.text((pad_x + 76, top_y + 12), "DDW", font=f_br, fill=(125, 211, 252, 255))
    d.text((pad_x + 76 + w_ddw, top_y + 12), "FLY", font=f_br, fill=(245, 158, 11, 255))
    d.text((pad_x + 76 + w_ddw + w_fly, top_y + 12), " TOOLS", font=f_br, fill=(248, 250, 252, 255))

    cat_txt = item.get("category", "Online Tools").upper()
    f_cat = load_font(22, bold=True)
    cb = d.textbbox((0, 0), cat_txt, font=f_cat)
    cw, ch = cb[2] - cb[0], cb[3] - cb[1]
    cx1 = W - pad_x
    cx0 = cx1 - cw - 44
    d.rounded_rectangle([cx0, top_y + 8, cx1, top_y + 56], radius=24, fill=(*c1, 42), outline=(*c1, 210), width=2)
    d.text((cx0 + 22, top_y + 8 + (48 - ch) // 2 - cb[1]), cat_txt, font=f_cat, fill=(248, 250, 252, 255))

    # 2. Main Glass Showcase Card
    card_top = top_y + (125 if is_story else 108)
    card_bot = bot_y - (155 if is_story else 128)
    d.rounded_rectangle([pad_x, card_top, W - pad_x, card_bot], radius=34, fill=(15, 23, 42, 185), outline=(148, 163, 184, 65), width=2)
    # Top colored accent strip inside card
    d.rounded_rectangle([pad_x + 36, card_top + 32, pad_x + 156, card_top + 42], radius=5, fill=(*c1, 255))

    # Tool Title (wrapped cleanly, large & high-contrast)
    f_title = load_font(62 if is_story else 58, bold=True)
    title_lines = textwrap.wrap(item["name"], width=19)[:3]
    ty = card_top + 68
    for ln in title_lines:
        d.text((pad_x + 40, ty), ln, font=f_title, fill=(248, 250, 252, 255))
        ty += 76 if is_story else 70

    # Short Hook / Highlights
    highlights = extract_highlights(item["caption"])
    hy = ty + 28
    f_hl = load_font(32 if is_story else 29, bold=False)
    for htxt in highlights:
        wrapped = textwrap.wrap(htxt, width=33)[:2]
        # Accent bullet dot
        d.ellipse([pad_x + 42, hy + 12, pad_x + 58, hy + 28], fill=(*c2, 255))
        for wln in wrapped:
            d.text((pad_x + 76, hy), wln, font=f_hl, fill=(203, 213, 225, 255))
            hy += 44 if is_story else 40
        hy += 16

    # 3. Trust Pills Row inside Card Bottom
    pill_y = card_bot - 96
    f_tp = load_font(22, bold=True)
    trust_pills = ["100% GRATIS", "TANPA UPLOAD", "LANGSUNG DI HP"]
    px = pad_x + 40
    for tp in trust_pills:
        tb = d.textbbox((0, 0), tp, font=f_tp)
        tw, th = tb[2] - tb[0], tb[3] - tb[1]
        pw = tw + 34
        d.rounded_rectangle([px, pill_y, px + pw, pill_y + 48], radius=12, fill=(16, 185, 129, 36), outline=(52, 211, 153, 175), width=2)
        d.text((px + 17, pill_y + (48 - th) // 2 - tb[1]), tp, font=f_tp, fill=(167, 243, 208, 255))
        px += pw + 14

    # 4. Bottom CTA Button
    cta_y0 = bot_y - 96
    cta_y1 = bot_y - 12
    cta_txt = ("Coba Gratis di  tools.ddwfly.com" if is_story else "Link Gratis di Komentar Pertama  ·  tools.ddwfly.com")
    f_cta = load_font(31 if is_story else 27, bold=True)
    cb2 = d.textbbox((0, 0), cta_txt, font=f_cta)
    ctw, cth = cb2[2] - cb2[0], cb2[3] - cb2[1]
    d.rounded_rectangle([pad_x, cta_y0, W - pad_x, cta_y1], radius=42, fill=(37, 99, 235, 238), outline=(125, 211, 252, 220), width=2)
    d.text(((W - ctw) // 2, cta_y0 + (cta_y1 - cta_y0 - cth) // 2 - cb2[1]), cta_txt, font=f_cta, fill=(255, 255, 255, 255))

    return Image.alpha_composite(img, ui).convert("RGB")


def main():
    FEED_DIR.mkdir(parents=True, exist_ok=True)
    STORY_DIR.mkdir(parents=True, exist_ok=True)
    campaigns = json.loads(CAMPAIGNS_FILE.read_text(encoding="utf-8"))
    emblem = draw_mini_emblem(62)

    for item in campaigns:
        slug = item["slug"]
        feed_img = render_poster(item, 1080, 1350, False, emblem)
        feed_img.save(FEED_DIR / f"{slug}.png", "PNG", optimize=True)

        story_img = render_poster(item, 1080, 1920, True, emblem)
        story_img.save(STORY_DIR / f"{slug}.png", "PNG", optimize=True)

    print(f"[media] Generated {len(campaigns)} Feed (4:5 1080x1350) + {len(campaigns)} Story (9:16 1080x1920) PNGs.")


if __name__ == "__main__":
    main()
