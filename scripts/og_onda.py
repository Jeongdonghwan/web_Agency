"""ONDA 메인 썸네일(og:image, 1200×630) — 사이트 히어로와 같은 코발트·라임 톤.

  python -I -X utf8 scripts/og_onda.py
"""
from PIL import Image, ImageDraw, ImageFont

W, H = 1200, 630
B = r'C:\Windows\Fonts\malgunbd.ttf'
F = lambda s: ImageFont.truetype(B, s)
TOP, BOT, LIME, NAVY = (35, 71, 245), (8, 14, 51), '#d6ff3f', '#080e33'

im = Image.new('RGB', (W, H))
d = ImageDraw.Draw(im)
for y in range(H):  # 위 코발트 → 아래 남색
    t = (y / H) ** 1.4
    d.line([(0, y), (W, y)], fill=tuple(round(a + (b - a) * t) for a, b in zip(TOP, BOT)))
for x in range(0, W, 60):  # 히어로의 격자 무늬
    d.line([(x, 0), (x, H)], fill=(60, 92, 246))
for y in range(0, H, 60):
    d.line([(0, y), (W, y)], fill=(60, 92, 246) if y < 330 else (28, 44, 130))

def center(t, f, y, fill):
    w = d.textlength(t, font=f)
    d.text(((W - w) / 2, y), t, font=f, fill=fill)
    return w

center('ONDA', F(40), 58, '#ffffff')
center('내 업체 페이지', F(70), 138, '#ffffff')
f = F(112); t = '수천·수만 개'; w = d.textlength(t, font=f); x = (W - w) / 2
d.rounded_rectangle((x - 34, 240, x + w + 34, 392), radius=22, fill=LIME)
d.text((x, 245), t, font=f, fill=NAVY)
center('검색에 깔아 드립니다', F(70), 418, '#ffffff')
center('검색어 하나에 페이지 한 장 · 클릭당 광고비 0원', F(30), 540, '#c8d3ff')
im.save('public/og/onda.jpg', quality=90, optimize=True)
print('public/og/onda.jpg')
