#!/usr/bin/env python3
"""gen_icons.py — 홈 화면(앱) 아이콘을 만든다.

한지 바탕에 먹색 '四'(사주 네 기둥)와 금색 테두리.
사용법:  python3 tools/gen_icons.py
결과:    icons/icon-192.png, icons/icon-512.png,
         icons/icon-512-maskable.png (안드로이드 적응형 아이콘용, 여백 있음)
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

# style.css 의 색을 그대로 쓴다
PAPER_LIGHT = (253, 248, 236)
PAPER = (246, 237, 219)
PAPER_DEEP = (239, 226, 201)
INK = (43, 33, 25)
GOLD = (156, 111, 24)
GOLD_SOFT = (240, 224, 182)

FONT_CANDIDATES = [
    "/usr/share/fonts/pickle-hwp/NotoSerifCJKkr-Regular.otf",
    "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.otf",
    "/usr/share/fonts/truetype/noto/NotoSerifCJK-Regular.ttc",
]
ROOT = Path(__file__).resolve().parent.parent
SS = 4  # 슈퍼샘플링 배율


def load_font(size: int) -> ImageFont.FreeTypeFont:
    for candidate in FONT_CANDIDATES:
        if Path(candidate).exists():
            return ImageFont.truetype(candidate, size)
    raise SystemExit("한글/CJK 폰트를 찾지 못했습니다: " + ", ".join(FONT_CANDIDATES))


def paper_background(size: int) -> Image.Image:
    """위에서 아래로 살짝 짙어지는 한지 바탕."""
    img = Image.new("RGB", (size, size), PAPER)
    draw = ImageDraw.Draw(img)
    for y in range(size):
        t = y / max(size - 1, 1)
        # 위(밝은 한지) → 아래(조금 짙은 한지)
        color = tuple(
            round(PAPER_LIGHT[i] * (1 - t) + PAPER_DEEP[i] * t) for i in range(3)
        )
        draw.line([(0, y), (size, y)], fill=color)
    # 아주 옅은 결(한지 섬유 느낌)
    tex = Image.new("L", (size, size), 0)
    tdraw = ImageDraw.Draw(tex)
    step = max(size // 40, 4)
    for i in range(0, size, step):
        tdraw.line([(i, 0), (i + step // 2, size)], fill=10)
    tex = tex.rotate(-8, resample=Image.BICUBIC)
    overlay = Image.new("RGB", (size, size), (170, 145, 105))
    img = Image.composite(overlay, img, tex.point(lambda v: v // 3))
    return img


def rounded_mask(size: int, radius_ratio: float = 0.22) -> Image.Image:
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        [0, 0, size - 1, size - 1], radius=int(size * radius_ratio), fill=255
    )
    return mask


def make_icon(size: int, maskable: bool = False) -> Image.Image:
    s = size * SS
    canvas = paper_background(s)

    draw = ImageDraw.Draw(canvas, "RGBA")

    # 금색 테두리 두 겹
    inset = int(s * 0.075)
    width = max(int(s * 0.018), 2 * SS)
    radius = int(s * 0.16)
    draw.rounded_rectangle(
        [inset, inset, s - inset, s - inset], radius=radius,
        outline=GOLD + (235,), width=width,
    )
    inset2 = inset + width + int(s * 0.018)
    draw.rounded_rectangle(
        [inset2, inset2, s - inset2, s - inset2], radius=int(radius * 0.82),
        outline=GOLD_SOFT + (255,), width=max(int(s * 0.007), SS),
    )

    # 먹색 '四' — 사주 네 기둥
    # maskable 은 잘려 나가는 가장자리를 피해 가운데 80% 안에만 그린다.
    font = load_font(int(s * (0.40 if maskable else 0.50)))
    text = "四"
    box = draw.textbbox((0, 0), text, font=font)
    tw, th = box[2] - box[0], box[3] - box[1]
    x = (s - tw) / 2 - box[0]
    y = (s - th) / 2 - box[1] - int(s * 0.015)
    draw.text((x, y), text, font=font, fill=INK)

    # 아래쪽 금색 짧은 선 하나
    line_w = int(s * 0.14)
    line_y = int(s * 0.795)
    draw.rounded_rectangle(
        [(s - line_w) // 2, line_y, (s + line_w) // 2, line_y + max(int(s * 0.012), 2 * SS)],
        radius=max(int(s * 0.006), SS), fill=GOLD + (200,),
    )

    icon = canvas.resize((size, size), Image.LANCZOS).convert("RGBA")
    if not maskable:
        icon.putalpha(rounded_mask(size))
    return icon


def main() -> None:
    out = ROOT / "icons"
    out.mkdir(exist_ok=True)
    for size in (192, 512):
        path = out / f"icon-{size}.png"
        make_icon(size).save(path, "PNG", optimize=True)
        print(f"saved {path} ({path.stat().st_size:,} bytes)")

    maskable = out / "icon-512-maskable.png"
    make_icon(512, maskable=True).save(maskable, "PNG", optimize=True)
    print(f"saved {maskable} ({maskable.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
