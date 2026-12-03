"""페이지별 OG 카드(1200×630) — 처음 요청될 때 그려 디스크에 두고 이후엔 파일을 준다 (cpa_prj og.py 방식).
8만 장을 미리 만들지 않는다. 네이버는 가운데 정사각형만 보여 주므로 글자는 가운데 630×630 안에 둔다."""
import hashlib
import os
from pathlib import Path

DESIGN = "t1"  # 디자인을 바꾸면 올린다 → 주소(?v=)가 바뀐다
DIR = Path(__file__).parent / "static" / "og"
FONTS = Path(__file__).parent / "fonts"
W, H, SQ, PAD = 1200, 630, 630, 64
INK, ACCENT, PAPER = (15, 27, 45), (229, 72, 45), (255, 255, 255)


def ver(text):
    return hashlib.md5((DESIGN + text).encode()).hexdigest()[:8]


def card_path(slug, kw):
    return f"/og/{slug}.webp?v={ver(kw)}"


def card_file(slug, kw, tag):
    f = DIR / f"{hashlib.md5(slug.encode()).hexdigest()[:16]}-{ver(kw)}.webp"
    if f.exists():
        return f
    from PIL import Image, ImageDraw, ImageFont
    DIR.mkdir(parents=True, exist_ok=True)
    black, bold = str(FONTS / "Pretendard-Black.otf"), str(FONTS / "Pretendard-Bold.otf")
    img = Image.new("RGB", (W, H), INK)
    dr = ImageDraw.Draw(img)
    x0, tw = (W - SQ) // 2, SQ - PAD * 2
    dr.rectangle([x0, 0, x0 + SQ, H], fill=PAPER)
    dr.rectangle([x0, 0, x0 + SQ, 14], fill=ACCENT)
    small = ImageFont.truetype(bold, 30)
    dr.text((x0 + PAD, 96), tag, font=small, fill=ACCENT, anchor="lm")
    for size in (96, 88, 80, 72, 64, 56, 50):  # 3줄 안에 들어가는 가장 큰 글자
        big = ImageFont.truetype(black, size)
        lines, line = [], ""
        for word in kw.split():
            if line and dr.textlength(f"{line} {word}", font=big) > tw:
                lines.append(line)
                line = word
            else:
                line = f"{line} {word}".strip()
        lines.append(line)
        if len(lines) <= 3 and all(dr.textlength(ln, font=big) <= tw for ln in lines):
            break
    y = 150 + (340 - int(size * 1.2) * len(lines[:3])) // 2
    for ln in lines[:3]:
        dr.text((x0 + PAD, y), ln, font=big, fill=INK)
        y += int(size * 1.2)
    dr.text((x0 + PAD, 542), "JD8 · 1566-3046", font=small, fill=(90, 100, 115), anchor="lm")
    tmp = f.with_suffix(".tmp")
    img.save(tmp, "WEBP", quality=82)
    os.replace(tmp, f)
    return f
