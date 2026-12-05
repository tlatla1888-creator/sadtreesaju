"""tools/make_og_image.py — 카카오톡·SNS 공유 썸네일(og-image-v2.png)을 그린다.

1200×630, 한지 바탕 · 먹글씨 · 금빛 테두리 · 타로 카드 세 장(달·해·광대) · 붉은 도장.
실행:  python3 tools/make_og_image.py      (저장소 뿌리에 og-image-v2.png 생성)
"""

from __future__ import annotations

import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1200, 630
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "og-image-v2.png")

SERIF = "/usr/share/fonts/pickle-hwp/NotoSerifCJKkr-Regular.otf"
SANS = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.otf"

INK = (36, 28, 21)
INK_SOFT = (86, 70, 56)
INK_FAINT = (124, 105, 87)
GOLD = (156, 111, 24)
GOLD_LIGHT = (201, 167, 90)
GOLD_DEEP = (125, 88, 16)


def font(size: int, path: str = SERIF) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, size)


def paper() -> Image.Image:
    """한지 느낌 바탕 — 위에서 아래로 따뜻한 크림색 그라데이션 + 결 + 얼룩."""
    yy = np.linspace(0.0, 1.0, H).reshape(H, 1)
    top = np.array([251, 245, 231], dtype=float)
    bottom = np.array([238, 225, 199], dtype=float)
    grad = top.reshape(1, 1, 3) + (bottom - top).reshape(1, 1, 3) * yy.reshape(H, 1, 1)
    base = np.repeat(grad, W, axis=1)

    # 왼쪽 위에서 비치는 빛
    xx, yyy = np.meshgrid(np.linspace(0, 1, W), np.linspace(0, 1, H))
    glow = np.clip(1.0 - np.sqrt((xx - 0.18) ** 2 * 1.4 + (yyy - 0.1) ** 2 * 2.2), 0.0, 1.0) ** 1.7
    base = base + glow.reshape(H, W, 1) * np.array([16, 15, 12]).reshape(1, 1, 3)

    # 한지 결 — 가로로 길게 번지는 미세한 섬유
    rng = np.random.default_rng(7)
    fibers = rng.normal(0.0, 1.0, (H // 6, W // 40))
    fibers = np.kron(fibers, np.ones((6, 40)))
    fibers = fibers[:H, :W]
    fibers = np.array(Image.fromarray(((fibers - fibers.min()) / np.ptp(fibers) * 255).astype(np.uint8))
                      .filter(ImageFilter.GaussianBlur(9)), dtype=float)
    base = base + (fibers - 128).reshape(H, W, 1) * 0.04

    # 촘촘한 지섬유 알갱이 (파일 크기를 위해 아주 약하게)
    grain = rng.normal(0.0, 1.4, (H, W, 1))
    base = base + grain

    return Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGB")


def tracked(draw: ImageDraw.ImageDraw, xy, text, fnt, fill, tracking=0, stroke=0):
    """자간을 넣어 한 글자씩 그린다. 그린 폭을 돌려준다."""
    x, y = xy
    for ch in text:
        draw.text((x, y), ch, font=fnt, fill=fill, stroke_width=stroke, stroke_fill=fill)
        x += fnt.getlength(ch) + tracking
    return x - xy[0]


def fit(text: str, size: int, max_w: int, path: str = SERIF) -> ImageFont.FreeTypeFont:
    """주어진 폭에 들어가도록 글자 크기를 줄여 고른다."""
    while size > 12:
        f = font(size, path)
        if f.getlength(text) <= max_w:
            return f
        size -= 1
    return font(12, path)


def tarot_card(path: str, height: int, radius: int = 10) -> Image.Image:
    """카드 그림을 둥근 모서리 + 금빛 실선 테두리의 RGBA 카드로 만든다."""
    src = Image.open(path).convert("RGB")
    width = int(round(height * src.width / src.height))
    art = src.resize((width, height), Image.LANCZOS)

    mask = Image.new("L", (width, height), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, width - 1, height - 1], radius=radius, fill=255)

    card = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    card.paste(art, (0, 0), mask)

    d = ImageDraw.Draw(card)
    d.rounded_rectangle([0, 0, width - 1, height - 1], radius=radius,
                        outline=GOLD_LIGHT + (240,), width=3)
    d.rounded_rectangle([5, 5, width - 6, height - 6], radius=max(radius - 4, 2),
                        outline=GOLD_DEEP + (110,), width=1)
    return card


def place_card(base: Image.Image, shadow: Image.Image, card: Image.Image,
               center: tuple[int, int], angle: float) -> None:
    """카드를 회전해 그 자리에 놓는다. 그림자도 같은 각도로 함께 돌린다."""
    rot = card.rotate(angle, resample=Image.BICUBIC, expand=True)
    sh = shadow.rotate(angle, resample=Image.BICUBIC, expand=True)
    cx, cy = center
    base.alpha_composite(sh, (int(cx - sh.width / 2) + 7, int(cy - sh.height / 2) + 12))
    base.alpha_composite(rot, (int(cx - rot.width / 2), int(cy - rot.height / 2)))


def main() -> None:
    img = paper().convert("RGBA")
    draw = ImageDraw.Draw(img, "RGBA")

    # --- 테두리: 바깥 굵은 금선 + 안쪽 가는 선 ---
    draw.rectangle([26, 26, W - 26, H - 26], outline=GOLD_LIGHT + (170,), width=3)
    draw.rectangle([40, 40, W - 40, H - 40], outline=GOLD + (90,), width=1)

    left = 92
    text_w = 672

    # --- 머리글 ---
    eyebrow = font(25)
    tracked(draw, (left, 92), "늘 슬픈 나무", eyebrow, GOLD_DEEP, tracking=4)
    dot_x = left + eyebrow.getlength("늘 슬픈 나무") + 4 * 5
    draw.text((dot_x + 14, 90), "·", font=eyebrow, fill=GOLD)
    tracked(draw, (dot_x + 40, 92), "AI 사주·타로", eyebrow, GOLD_DEEP, tracking=4)

    draw.line([left, 140, left + 68, 140], fill=GOLD + (215,), width=3)

    # --- 큰 제목 ---
    title = "마음을 읽는 사주타로"
    tf = fit(title, 76, text_w)
    draw.text((left, 168), title, font=tf, fill=INK, stroke_width=1, stroke_fill=INK)

    # --- 부제 ---
    sub = "타로 3장 · 내 사주 · 통합 해석까지"
    sf = fit(sub, 44, text_w)
    draw.text((left, 272), sub, font=sf, fill=GOLD)

    # --- 설명 ---
    lines = [
        "결정·돈·가족·궁합·오늘 운세까지,",
        "한 번에 풀어 드립니다",
    ]
    y = 356
    for line in lines:
        bf = fit(line, 30, text_w)
        draw.text((left, y), line, font=bf, fill=INK_SOFT)
        y += 46

    # --- 아래 안내 ---
    draw.line([left, 490, left + 470, 490], fill=GOLD_LIGHT + (130,), width=1)
    foot = "sadtreesaju.vercel.app  ·  무료로 보기"
    ff = font(25, SANS)
    draw.text((left, 512), foot, font=ff, fill=INK_FAINT)

    # --- 오른쪽: 금빛 후광 + 타로 카드 세 장 ---
    cx, cy, r = 996, 300, 232
    glow = Image.new("L", (W, H), 0)
    ImageDraw.Draw(glow).ellipse([cx - r, cy - r, cx + r, cy + r], fill=46)
    glow = glow.filter(ImageFilter.GaussianBlur(44))
    haloTone = Image.new("RGBA", (W, H), (206, 170, 92, 255))
    haloTone.putalpha(glow)
    img.alpha_composite(haloTone)

    card_h = 296
    cards = [
        ("cards/18.jpg", (886, 330), -14.0),   # 달
        ("cards/00.jpg", (1106, 330), 14.0),   # 광대 — 새 시작
        ("cards/19.jpg", (996, 298), 0.0),     # 해
    ]
    first = tarot_card(os.path.join(ROOT, cards[0][0]), card_h)
    shadow = Image.new("RGBA", first.size, (58, 40, 20, 88))
    rounded = Image.new("L", first.size, 0)
    ImageDraw.Draw(rounded).rounded_rectangle([0, 0, first.width - 1, first.height - 1], radius=10, fill=255)
    shadow.putalpha(rounded.filter(ImageFilter.GaussianBlur(9)).point(lambda v: int(v * 0.55)))

    for path, center, angle in cards:
        place_card(img, shadow, tarot_card(os.path.join(ROOT, path), card_h), center, angle)

    # --- 도장 (붉은 인영) — '늘' 한 글자 ---
    seal = 66
    sx, sy = W - 58 - seal, H - 58 - seal
    draw.rounded_rectangle([sx, sy, sx + seal, sy + seal], radius=8, fill=(152, 56, 44, 232))
    draw.rounded_rectangle([sx + 5, sy + 5, sx + seal - 5, sy + seal - 5], radius=5,
                           outline=(250, 244, 229, 120), width=1)
    draw.text((sx + seal / 2, sy + seal / 2 + 1), "늘", font=font(36), anchor="mm",
              fill=(250, 244, 229, 240))

    # 카카오톡 미리보기를 위해 256색 PNG로 줄여 저장한다(용량 1/4).
    flat = img.convert("RGB")
    out = flat.quantize(colors=256, method=Image.MEDIANCUT, dither=Image.FLOYDSTEINBERG)
    out.save(OUT, "PNG", optimize=True)
    print(f"saved {OUT} {flat.size} {os.path.getsize(OUT) / 1024:.0f}KB")


if __name__ == "__main__":
    main()
