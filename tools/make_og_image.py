"""tools/make_og_image.py — 카카오톡·SNS 공유 썸네일(og-image.png)을 그린다.

1200×630, 한지 바탕 · 먹글씨 · 금빛 테두리.
실행:  python3 tools/make_og_image.py      (저장소 뿌리에 og-image.png 생성)
"""

from __future__ import annotations

import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1200, 630
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "og-image.png")

SERIF = "/usr/share/fonts/pickle-hwp/NotoSerifCJKkr-Regular.otf"
SANS = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.otf"

INK = (36, 28, 21)
INK_SOFT = (89, 72, 58)
INK_FAINT = (125, 106, 88)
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


def main() -> None:
    img = paper()
    draw = ImageDraw.Draw(img, "RGBA")

    # --- 테두리: 바깥 굵은 금선 + 안쪽 가는 선 ---
    draw.rectangle([26, 26, W - 26, H - 26], outline=GOLD_LIGHT + (170,), width=3)
    draw.rectangle([40, 40, W - 40, H - 40], outline=GOLD + (90,), width=1)

    left = 96
    max_left = 790  # 오른쪽 문양과 겹치지 않는 폭

    # --- 머리글 ---
    eyebrow = font(29)
    tracked(draw, (left, 82), "늘 슬픈 나무", eyebrow, GOLD_DEEP, tracking=5)
    dot_x = left + eyebrow.getlength("늘 슬픈 나무") + 5 * 5
    draw.text((dot_x + 16, 84), "·", font=eyebrow, fill=GOLD)
    tracked(draw, (dot_x + 44, 82), "사주타로", eyebrow, GOLD_DEEP, tracking=5)

    draw.line([left, 138, left + 72, 138], fill=GOLD + (210,), width=3)

    # --- 제목 ---
    title = "마음을 읽는 사주타로"
    tf = fit(title, 88, max_left - left)
    draw.text((left, 168), title, font=tf, fill=INK, stroke_width=1, stroke_fill=INK)

    sub = "내 사주 풀이 · 2인 궁합 · 오늘의 운세"
    sf = fit(sub, 58, max_left - left)
    draw.text((left, 286), sub, font=sf, fill=GOLD)

    # --- 설명 ---
    lines = [
        "고민을 한 줄 적으면 카드 세 장으로 타로와 사주를",
        "함께 겹쳐 읽어, 오늘 무엇을 하면 좋을지 풀어 드립니다",
    ]
    y = 392
    for line in lines:
        bf = fit(line, 30, max_left - left)
        draw.text((left, y), line, font=bf, fill=INK_SOFT)
        y += 46

    # --- 아래 안내 ---
    draw.line([left, 522, left + 560, 522], fill=GOLD_LIGHT + (120,), width=1)
    foot = "sadtreesaju.vercel.app   ·   무료로 보기"
    ff = font(26, SANS)
    draw.text((left, 546), foot, font=ff, fill=INK_FAINT)

    # --- 오른쪽 문양: 四柱八字 세로쓰기 + 금빛 원 ---
    cx, cy, r = 1000, 298, 172
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=GOLD_LIGHT + (190,), width=3)
    draw.ellipse([cx - r + 11, cy - r + 11, cx + r - 11, cy + r - 11], outline=GOLD + (110,), width=1)

    chars = "四柱八字"
    cf = font(70)
    step = 86
    for i, ch in enumerate(chars):
        y = cy + (i - 1.5) * step
        draw.text((cx, y), ch, font=cf, anchor="mm",
                  fill=INK if i % 2 == 0 else GOLD_DEEP, stroke_width=1,
                  stroke_fill=INK if i % 2 == 0 else GOLD_DEEP)

    # --- 도장 (붉은 인영) — '늘' 한 글자 ---
    seal = 78
    sx, sy = W - 46 - seal, H - 46 - seal
    draw.rounded_rectangle([sx, sy, sx + seal, sy + seal], radius=9, fill=(152, 56, 44, 234))
    draw.text((sx + seal / 2, sy + seal / 2), "늘", font=font(44), anchor="mm",
              fill=(250, 244, 229, 242))

    # 카카오톡 미리보기를 위해 256색 PNG로 줄여 저장한다(용량 1/4).
    out = img.quantize(colors=256, method=Image.MEDIANCUT, dither=Image.FLOYDSTEINBERG)
    out.save(OUT, "PNG", optimize=True)
    print(f"saved {OUT} {img.size}")


if __name__ == "__main__":
    main()
