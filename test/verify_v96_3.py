#!/usr/bin/env python3
"""v96.3 검증 — 함께보기 버튼(#gateAll)을 위 두 버튼(.g-cta__btn)과 한 세트로 통일.

최성민 님 지시(2027-01-02 00:19):
  "그때 인기 사주도 왜 버튼을 잊을 수 있냐. 비슷하게 만들어 주는 게 맞지."

  1) 정적 — sw.js `saju-web-v96.4` · 프리캐시 `img/jungmi-sheep-2027.webp` · 푸터 v96.3(index/saju) ·
     README v96.3 절 · 롤백 기준(v96.2 = 3c99413 · v96.1 = 804e397) · OG(og-2027.png 1200×630, 그대로)
  2) 정적 — 정미년 일러스트 `img/jungmi-sheep-2027.webp` (WebP 360×360 · ≤100KB)
  3) 정적 — 대문 마크업: #gateNy 강조 카드 · 두 버튼(#gateSaju '내 사주보기' / #gateTarot '내 타로보기') ·
     함께보기 버튼 #gateAll(★ 인기 알약 배지 .g-all__badge + '내 사주·타로 함께보기 →', ?tab=all) ·
     밑의 3칸 타일(#gateCards·gateCard*·.g-card*)·중복 문구(.g-hero__promise·'광고·가입 없이')·즉시 뽑기(gateQuickDrawNow) 없음
  4) 정적 — CSS(v96.3 함께보기 버튼: 연옥 한지빛→따뜻한 금빛 가로 그라디언트 · 어두운 굵은 글자 · 같은 둥근 모서리 16px·
     테두리·그림자·active/focus · 버건디 알약 배지 .g-all__badge · 좁은/낮은 화면 규칙 · 글자 대비 ≥ 7:1) · JS(클릭 → goTab)
  5) Playwright 390×844 — 스크롤 0 · 가로 넘침 0 · 글씨 잘림 0 · 붉은 양 일러스트 로드(360×360) · 丁未年 배지 ·
     금빛 제목 · 보기 버튼 · 두 버튼 같은 폭/높이/줄 · 함께보기 버튼 높이 48px · 위 두 버튼과 같은 모서리/굵기/그림자 가족 ·
     버건디 알약 배지 · 질문 카드·푸터 첫 화면 안
  6) Playwright 390×844 — 실제 클릭 이동:
     #gateNy → ?mode=2027 · #gateSaju → ?tab=saju · #gateTarot → ?tab=tarot 카드 뽑기 화면(카드 0장) →
     카드 뽑기 → 자동 뽑기 → 결과(카드 3장 · 핵심 요약 · 오늘 해볼 일 · 복사) · #gateAll → ?tab=all 종합 안내
  7) Playwright 390×740 · 375×740 · 360×740 · 360×800 · 768×1024 · 320×640 — 스크롤 0 · 넘침 0 · 잘림 0 · 첫 화면 안 · 다크 모드
  8) 회귀 — ?mode=2027 통합 풀이·1:1 배너(uM1gion/1dNVWdD) · /saju(← 대문으로 · 푸터 v96.3) · ?tab=tarot 카드판 · 콘솔/페이지 오류 0

실행:
    python3 test/verify_v96_3.py [--shots /workspace/tmpwork/v96_3/shots]
                                [--mobile-shot /workspace/downloads/sadtreesaju_v96_3_mobile_home.png]
"""
from __future__ import annotations

import argparse
import functools
import http.server
import json
import os
import re
import struct
import sys
import threading
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent

failures: list[str] = []
passed = 0


def check(name, ok, detail=""):
    global passed
    if ok:
        passed += 1
    else:
        failures.append(f"{name}{' — ' + str(detail) if detail else ''}")
        print(f"  ✗ {name}" + (f" — {detail}" if detail else ""))


def _lum(hex_: str) -> float:
    h = hex_.lstrip("#")
    ch = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in ch]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def _contrast(fg_hex: str, bg_hex: str) -> float:
    a, b = _lum(fg_hex), _lum(bg_hex)
    hi, lo = max(a, b), min(a, b)
    return (hi + 0.05) / (lo + 0.05)


sw = (ROOT / "sw.js").read_text(encoding="utf-8")
idx = (ROOT / "index.html").read_text(encoding="utf-8")
saju_html = (ROOT / "saju.html").read_text(encoding="utf-8")
readme = (ROOT / "README.md").read_text(encoding="utf-8")

OG_URL = "https://sadtreesaju.vercel.app/og-2027.png"
DONATE_URL = "https://litt.ly/sadtree/sale/DwG7WiV"
MAIN_URL = "https://litt.ly/sadtree/sale/uM1gion"
SUB_URL = "https://litt.ly/sadtree/sale/1dNVWdD"
PRIVACY = "가입·광고 없음 · 생년월일시는 이 기기에만 저장돼요"
COPY = "사주의 큰 흐름과 타로의 오늘 한마디"
SHEEP_SRC = "img/jungmi-sheep-2027.webp"
BADGE = "2027 丁未年 · 붉은 양의 해"
TITLE = "2027년 나의 신년운세 · 1년 흐름"
SUB = "재물·연애·건강·월별 흐름 · 1:1 심화 리포트 안내"
ALL_TXT = "★ 인기 내 사주·타로 함께보기 →"

# ---------------------------------------------------------------------------
# 0. 정적 — 버전 · 서비스 워커 · 푸터 · README · 롤백 기준
# ---------------------------------------------------------------------------
print("--- 0. 정적 — sw v96.3 · 프리캐시 · 푸터 · README · 롤백 ---")
check("sw.js CACHE_NAME = 'saju-web-v96.4'", "const CACHE_NAME = 'saju-web-v96.4';" in sw, sw[:260])
check("sw.js 머리말에 v96.3 설명", "v96.3 —" in sw, "")
pre = sw[sw.find("PRECACHE_URLS"): sw.find("];", sw.find("PRECACHE_URLS"))]
for f in ["./img/gate-v96-sky.webp", "./img/jungmi-sheep-2027.webp", "./style.css", "./cards/back.jpg",
          "./assets/premium-2027-cover.webp", "./newyear2027.js"]:
    check(f"sw.js 프리캐시: {f}", f"'{f}'" in pre, "")
check("sw.js 옛 캐시 이름(saju-web-v96.2) 없음", "saju-web-v96.2" not in sw, "")
check("index.html 푸터 v96.3", '<span class="site-ver">v96.4</span>' in idx, "")
check("saju.html 푸터 v96.3", re.search(r'<footer class="footer">.*?v96\.4', saju_html, re.S) is not None, "")
check("README v96.3 절 · saju-web-v96.4", "**v96.3 — 함께보기 버튼을 위 두 버튼과 한 세트로 통일" in readme and "saju-web-v96.4" in readme, "")
check("README 롤백 기준 표기: v96.2 = 3c99413 · v96.1 = 804e397", "3c99413" in readme and "804e397" in readme and "v96.2" in readme, "")
check("README 에 v96.2 절도 그대로", "**v96.2 — 중복 3칸 타일 제거 · 정미년(붉은 양의 해) 강조 배너" in readme, "")
check("README 에 v96.3 함께보기 버튼 설명(그라디언트·배지·48px)", "linear-gradient(100deg,#f2f1d8" in readme and ".g-all__badge" in readme and "높이 48px" in readme, "")
check("README 에 v96.1·v96 절도 그대로", "**v96.1 — 사주·타로 50:50 균형 개편" in readme and "**v96 — 달빛 한지(밤하늘) 첫 화면" in readme, "")

print("--- 0b. 정적 — OG 메타 · 이미지 (그대로) ---")
m = re.search(r'<meta property="og:image" content="([^"]+)">', idx)
check("og:image = og-2027.png (그대로)", m is not None and m.group(1) == OG_URL, m.group(1) if m else None)
m = re.search(r'<meta name="twitter:image" content="([^"]+)">', idx)
check("twitter:image = og-2027.png · summary_large_image", m is not None and m.group(1) == OG_URL and 'name="twitter:card" content="summary_large_image"' in idx, "")
check("og:image:alt · twitter:image:alt 에 사주 오행 명반 포함 (그대로)",
      idx.count('content="달빛 밤하늘과 타로 카드 세 장, 사주 오행 명반 — 2027 정미년 내 마음의 새해 흐름, 마음을 읽는 사주타로"') == 2, "")
OG = ROOT / "og-2027.png"
check("og-2027.png 있음", OG.exists(), str(OG))
if OG.exists():
    raw = OG.read_bytes()
    w = int.from_bytes(raw[16:20], "big"); h = int.from_bytes(raw[20:24], "big")
    check("og-2027.png 1200×630 · ≤ 600KB · PNG", raw[:8] == b"\x89PNG\r\n\x1a\n" and (w, h) == (1200, 630) and len(raw) <= 600 * 1024, (w, h, len(raw)))
SKY = ROOT / "img" / "gate-v96-sky.webp"
check("img/gate-v96-sky.webp 그대로(밤하늘 분위기 유지)", SKY.exists() and SKY.read_bytes()[:4] == b"RIFF", str(SKY))

print("--- 0c. 정적 — 2027 정미년 붉은 양 일러스트 ---")
SHEEP = ROOT / "img" / "jungmi-sheep-2027.webp"
check("img/jungmi-sheep-2027.webp 있음", SHEEP.exists(), str(SHEEP))
if SHEEP.exists():
    raw = SHEEP.read_bytes()
    check("jungmi-sheep-2027.webp RIFF/WEBP", raw[:4] == b"RIFF" and raw[8:12] == b"WEBP", raw[:16])
    if raw[12:16] == b"VP8X":
        w = 1 + int.from_bytes(raw[24:27], "little"); h = 1 + int.from_bytes(raw[27:30], "little")
    elif raw[12:16] == b"VP8 ":
        w, h = struct.unpack("<HH", raw[26:30]); w &= 0x3FFF; h &= 0x3FFF
    else:
        w, h = 0, 0
    check("jungmi-sheep-2027.webp 360×360 (정사각 액자용)", (w, h) == (360, 360), (w, h))
    check(f"jungmi-sheep-2027.webp 가벼운 용량 ≤ 100KB ({len(raw) // 1024}KB)", len(raw) <= 100 * 1024, len(raw))

# ---------------------------------------------------------------------------
# 1. 정적 — 대문 마크업
# ---------------------------------------------------------------------------
print("--- 1. 정적 — 대문 v96.3 마크업 — 정미년 배너 · 두 버튼 · 함께보기 한 줄 · 3칸 타일 없음 ---")
gs = idx.find('<section class="view" id="viewGate"')
ge = idx.find('<section class="view" id="viewRead"', gs)
gate = idx[gs:ge]

ny_s = gate.find('<a class="g-ny" id="gateNy"')
ny_e = gate.find("</a>", ny_s)
ny = gate[ny_s:ny_e] if ny_s >= 0 else ""
check("2027 배너 #gateNy 는 대문에 하나(.g-ny 하나) · href ?mode=2027 그대로",
      gate.count('id="gateNy"') == 1 and gate.count('class="g-ny"') == 1 and 'id="gateNy" href="?mode=2027"' in gate, "")
check("배너 안에 붉은 양 일러스트 img/jungmi-sheep-2027.webp (360×360 · 장식 alt='') · 둥근 액자 .g-ny__art",
      '<span class="g-ny__art" aria-hidden="true">' in ny and f'src="{SHEEP_SRC}"' in ny
      and 'alt=""' in ny and 'width="360" height="360"' in ny, ny[:300])
check("배지 '2027 丁未年 · 붉은 양의 해'", f'<span class="g-ny__badge">{BADGE}</span>' in ny, "")
check("굵은 제목 '2027년 나의 신년운세 · 1년 흐름'", f'<b class="g-ny__title">{TITLE}</b>' in ny, "")
check("서브문구 '재물·연애·건강·월별 흐름 · 1:1 심화 리포트 안내'", f'<span class="g-ny__sub">{SUB}</span>' in ny, "")
check("오른쪽 알약형 '보기 →' 버튼 (.g-ny__arrow 안 .g-ny__go '보기' + 화살표 svg)",
      '<span class="g-ny__arrow" aria-hidden="true"><span class="g-ny__go">보기</span><svg' in ny, "")
check("배너 안 순서: 일러스트 → 배지 → 보기 버튼 → 제목 → 서브문구",
      0 < ny.find("g-ny__art") < ny.find("g-ny__badge") < ny.find("g-ny__go") < ny.find("g-ny__title") < ny.find("g-ny__sub")
      and ny.find("g-ny__badge") < ny.find("g-ny__title"), "")
check("배너는 g-masthead 안(제목 아래) · g-hero 보다 위", 0 < gate.find('id="gateNy"') < gate.find('class="g-hero"'), "")
check("배너에 기본 이모지 🐑 만 있던 옛 1줄 구성(.g-ny__emoji/.g-ny__t) 없음", "g-ny__emoji" not in ny and 'class="g-ny__t"' not in ny, "")
check("배너 aria-label 에 정미년 붉은 양의 해", 'aria-label="2027 丁未年 붉은 양의 해 — 2027년 나의 신년운세 · 1년 흐름 보기"' in ny, "")

check("두 버튼 묶음 .g-cta#gateCta · 왼쪽 a#gateSaju '📜 내 사주보기' → ?tab=saju · 아랫줄 '생년월일시 입력'",
      '<div class="g-cta" id="gateCta" role="group"' in gate and '<a class="g-cta__btn g-cta__btn--saju" id="gateSaju" href="?tab=saju">' in gate
      and "📜</span>내 사주보기" in gate and '<span class="g-cta__s">생년월일시 입력</span>' in gate, "")
check("오른쪽 a#gateTarot '✦ 내 타로보기' → ?tab=tarot · 아랫줄 '질문·카드 3장 뽑기'",
      '<a class="g-cta__btn g-cta__btn--tarot" id="gateTarot" href="?tab=tarot">' in gate
      and "✦</span>내 타로보기" in gate and '<span class="g-cta__s">질문·카드 3장 뽑기</span>' in gate, "")
cta_s = gate.find('<div class="g-cta"')
cta_e = gate.find("</div>", gate.find('id="gateTarot"'))
cta = gate[cta_s:cta_e]
check("두 버튼 모두 같은 클래스 .g-cta__btn · 둘 다 링크(a) — 한쪽만 다른 모양이 아님",
      cta.count('class="g-cta__btn g-cta__btn--') == 2 and cta.count("<a ") == 2 and "<button" not in cta, cta[:200])
all_s = gate.find('<a class="g-all"')
all_e = gate.find("</a>", all_s)
allb = gate[all_s:all_e] if all_s >= 0 else ""
check("바로 아래 함께보기 버튼 #gateAll '★ 인기 내 사주·타로 함께보기 →' → ?tab=all (v96.3: 알약 배지 .g-all__badge + 문구)",
      '<a class="g-all" id="gateAll" href="?tab=all">' in gate and 'class="g-all__badge"' in allb and "★" in allb
      and "인기" in allb and "내 사주·타로 함께보기" in allb and "→" in allb, allb[:200])
check("함께보기 한 줄은 두 버튼 바로 다음(cta 뒤 · details/privacy 앞)",
      cta_e < all_s < gate.find('<details class="g-priv"'), (cta_e, all_s))
check("중복 문구 '광고·가입 없이 10초 사주·타로'(.g-hero__promise) 삭제 · 안심 한 줄 #gatePrivacy 하나",
      "g-hero__promise" not in gate and "광고·가입 없이" not in gate and "10초" not in gate
      and 'id="gatePrivacy"' in gate and PRIVACY in gate, "")
check("안심 접힘 #gatePrivDetails 안내 그대로 (이 기기 저장소 · AI(Gemini) 전달 · 서버 미저장 · 배지 3 · 예시)",
      all(x in gate for x in ["이 기기(브라우저 저장소)에만 저장돼요", "AI(Gemini)에 전달되고, 저희 서버에는 저장하지 않아요",
                              "<li>광고 없음</li>", "<li>가입 없음</li>", "<li>무료</li>", "오늘의 기운, 차분하게 읽고 움직이는 날"]), "")

for needle in ['id="gateCards"', 'id="gateCardSaju"', 'id="gateCardTarot"', 'id="gateCardAll"', "g-cards", "g-card__",
               "g-card--", "g-hero__promise", "광고·가입 없이", 'id="gateQuickDraw"', "카드 3장 바로 뽑기",
               "입력 없이 탭 한 번", "사주+타로 종합", "타고난 성향과 운의 흐름", "바로 카드 뽑기로 답 찾기"]:
    check(f"대문에서 제거됨: 「{needle}」", needle not in gate, "")
for needle in [".g-cards", ".g-card{", ".g-card__", ".g-card--", ".g-card:", "gCardNudge", ".g-cards.is-nudge", "g-hero__promise",
               "gateQuickDrawNow", "gateCardSaju", "gateCardTarot", "gateCardAll", "gateCards", "gateQuickDraw"]:
    check(f"index.html 전체에서 제거됨: 「{needle}」", needle not in idx, "")

check("질문 카드 훅 보존: #gateAskTitle '무엇이든 물어보기' · #gateAskInput · #gateAskGuide · #gateHistBtn · #gateToast",
      all(x in gate for x in ['id="gateAskTitle"', "무엇이든 물어보기", 'id="gateAskInput"', 'placeholder="예: 지금 하는 일을 계속해도 될까요?"',
                             'id="gateAskGuide"', '질문을 적고 아래 3개 중 하나를 눌러 주세요.', 'id="gateHistBtn"', 'id="gateToast"']), "")
check("주제 칩 3 + 더보기 8 + 다른 고민/2인 궁합 버튼 그대로", gate.count('class="g-chip"') == 11 and 'id="gateMoreBtn"' in gate and 'id="gateGhBtn"' in gate, gate.count('class="g-chip"'))
check("맨 아래 그대로: 결과는 참고용이에요 · 📜 정통 사주(./saju) · 💛 복채 1,000원 놓기(DwG7WiV)",
      "결과는 참고용이에요" in gate and '<a class="g-saju" href="./saju">' in gate and DONATE_URL in gate and "복채 1,000원 놓기" in gate, "")
check("대문에 생년월일 입력·카드 뽑기(#shuffleBtn)·음악 버튼 없음", "connectCard" not in gate and 'id="shuffleBtn"' not in gate and 'data-bgm-slot' not in gate, "")
check("대문 한 줄 카피·사주 명반·타로 팬 3장 그대로 (v96.1)",
      "<em>사주</em>의 큰 흐름과<br><em>타로</em>의 오늘 한마디" in gate and 'id="gmDisc"' in gate and gate.count('src="cards/back.jpg"') == 3, "")

# ---------------------------------------------------------------------------
# 1b. 정적 — CSS · JS
# ---------------------------------------------------------------------------
print("--- 1b. 정적 — CSS · JS ---")
check("CSS: 밤하늘 배경 url(img/gate-v96-sky.webp) 유지", 'url("img/gate-v96-sky.webp")' in idx, "")
check("CSS: .g-ny#gateNy — 버건디/주홍빛 그라디언트 배경 · 금테두리 · grid(84px 일러스트 + 본문)",
      ".g-ny#gateNy{display:grid;grid-template-columns:84px minmax(0,1fr)" in idx
      and "border:1.5px solid rgba(244,205,128,.92)" in idx and "linear-gradient(116deg,#4a121d 0%,#6f1c29 30%,#8e252c 58%,#6a1a24 100%)" in idx, "")
check("CSS: 붉은 양 일러스트 둥근 금테 액자(84×84 · border-radius 15px · overflow hidden) + object-fit:cover",
      ".g-ny#gateNy .g-ny__art{position:relative;display:block;width:84px;height:84px;border-radius:15px;overflow:hidden" in idx
      and ".g-ny#gateNy .g-ny__art img{display:block;width:100%;height:100%;object-fit:cover" in idx, "")
check("CSS: 丁未年 배지(.g-ny__badge) · 금빛 알약 버튼(.g-ny__arrow linear-gradient · border-radius 999px)",
      ".g-ny#gateNy .g-ny__badge{" in idx and ".g-ny#gateNy .g-ny__arrow{" in idx
      and "background:linear-gradient(118deg,#fff0c4 0%,#f6cf80 46%,#dfa652 100%)" in idx and "border-radius:999px" in idx, "")
check("CSS: 금빛 그라디언트 제목(.g-ny__title · Hahmlet 17px 800 · background-clip:text) · 서브(.g-ny__sub 11px)",
      ".g-ny#gateNy .g-ny__title{display:block;font-family:\"Hahmlet\"" in idx and "font-size:17px" in idx
      and "-webkit-background-clip:text;background-clip:text" in idx and ".g-ny#gateNy .g-ny__sub{display:block;" in idx, "")
check("CSS: 함께보기 버튼 .g-all (v96.3 — height 48px · max-width 352px · 둥근 16px · 연옥→금빛 그라디언트 · flex 가운데)",
      ".g-all{display:flex;align-items:center;justify-content:center;gap:6px;width:100%;max-width:352px;height:48px" in idx
      and ".g-all__badge{" in idx, "")
check("CSS(v96.3): 함께보기 버튼 — 연옥 한지빛→따뜻한 금빛 가로 그라디언트(100deg) · 어두운 굵은 글자 #33240d · Hahmlet 15.5px 800",
      "background:linear-gradient(100deg,#f2f1d8 0%,#e7e3be 26%,#f0e0ae 54%,#f2d596 76%,#e4bf7b 100%);color:#33240d" in idx
      and 'font-family:"Hahmlet",Georgia,"Noto Serif CJK KR",serif;font-size:15.5px;font-weight:800;letter-spacing:-.02em;line-height:1.15' in idx, "")
check("CSS(v96.3): 위 두 버튼과 같은 가족 — 모서리 16px · 테두리 rgba(255,240,201,.82) · 같은 그림자(0 9px 22px · 0 0 0 4px rgba(236,200,122,.13) · inset 0 1px 0)",
      "border-radius:16px;border:1px solid rgba(255,240,201,.82)" in idx
      and "box-shadow:0 9px 22px rgba(2,2,10,.5),0 0 0 4px rgba(236,200,122,.13),inset 0 1px 0 rgba(255,255,255,.66)" in idx, "")
check("CSS(v96.3): active translateY(1px)+brightness(.98) · focus-visible outline 3px #fdf8ea (두 버튼과 같은 터치 피드백)",
      ".g-all:active{transform:translateY(1px);filter:brightness(.98)}" in idx
      and ".g-all:focus-visible{outline:3px solid #fdf8ea;outline-offset:2px}" in idx, "")
check("CSS(v96.3): ★ 인기 알약 배지 .g-all__badge — 버건디 그라디언트(#9a2b32→#74202a) · 금빛 글자 #ffe4ad · 금테두리 · border-radius 999px",
      ".g-all__badge{display:inline-flex;align-items:center;flex:0 0 auto;padding:2px 7px 3px;border-radius:999px;white-space:nowrap;" in idx
      and "background:linear-gradient(180deg,#9a2b32 0%,#74202a 100%);color:#ffe4ad;border:1px solid rgba(244,205,128,.72);" in idx, "")
check("CSS(v96.3): 옛 어두운 남색 바(.g-all rgba(38,28,58,.8)) · 옛 노란 글자 #f8e7c2 · .g-all__t b 없음",
      "rgba(38,28,58,.8)" not in idx and "#f8e7c2" not in idx and ".g-all__t b" not in idx, "")
check("CSS(v96.3): 화면별 높이 — 기본 48px · 낮은 화면(≤760) 46px · ≤389 46px · ≤359 42px · 359×700 40px",
      ".g-all{display:flex;align-items:center;justify-content:center;gap:6px;width:100%;max-width:352px;height:48px" in idx
      and ".g-all{height:46px}\n" in idx and ".g-all{height:46px;font-size:14.4px;gap:5px}" in idx
      and ".g-all{height:42px;font-size:12.4px;gap:4px;border-radius:14px}" in idx
      and ".g-all{height:40px;margin-top:3px}" in idx, "")
_min_all = min(_contrast("#33240d", c) for c in ("#f2f1d8", "#e7e3be", "#f0e0ae", "#f2d596", "#e4bf7b"))
check(f"대비(v96.3): 함께보기 글자 #33240d 가 그라디언트 모든 구간에서 ≥ 7:1 (최소 {_min_all:.2f}:1)", _min_all >= 7.0, round(_min_all, 2))
_min_badge = min(_contrast("#ffe4ad", "#9a2b32"), _contrast("#ffe4ad", "#74202a"))
check(f"대비(v96.3): ★ 인기 배지 글자 #ffe4ad 가 버건디 배경 구간에서 ≥ 4.5:1 (최소 {_min_badge:.2f}:1)", _min_badge >= 4.5, round(_min_badge, 2))
print(f"  · 대비: 함께보기 글자 최소 {_min_all:.2f}:1 · 배지 글자 최소 {_min_badge:.2f}:1")
check("CSS: 좁은/낮은 화면 배너·함께보기 축소 규칙 (max-width:389 · max-height:760 and min-width:360 · max-width:359 · 359+700)",
      ".g-ny#gateNy{grid-template-columns:76px minmax(0,1fr)" in idx and "@media (max-height:760px) and (min-width:360px)" in idx
      and ".g-ny#gateNy{grid-template-columns:66px minmax(0,1fr)" in idx and "@media (max-width:359px) and (max-height:700px)" in idx, "")
check("CSS: nudge 애니메이션 gCtaNudge · .g-cta.is-nudge .g-cta__btn · .g-all.is-nudge",
      "@keyframes gCtaNudge{" in idx and ".g-cta.is-nudge .g-cta__btn{animation:gCtaNudge 1.1s ease 1}" in idx
      and ".g-all.is-nudge{animation:gCtaNudge 1.1s ease 1}" in idx, "")
check("JS: #gateSaju → goTab(saju) · #gateTarot → goTab(tarot) · #gateAll → goTab(all) (preventDefault)",
      'if(gateSajuBtn) gateSajuBtn.addEventListener("click", function(e){ e.preventDefault(); goTab("saju"); });' in idx
      and 'if(gateTarotBtn) gateTarotBtn.addEventListener("click", function(e){ e.preventDefault(); goTab("tarot"); });' in idx
      and 'if(gateAllBtn) gateAllBtn.addEventListener("click", function(e){ e.preventDefault(); goTab("all"); });' in idx, "")
check("JS: #gateTarot 는 goTab(tarot) 만 — 바로 뽑기(startShuffle·autoPickCards) 연결 없음",
      "function gateQuickDrawNow" not in idx and 'if(gateTarotBtn) gateTarotBtn.addEventListener("click", function(e){ e.preventDefault(); goTab("tarot"); });' in idx, "")
check("JS: #gateNy 클릭 → ?mode=2027 · showView(\"newyear\") 그대로",
      re.search(r'if\(gateNy\) gateNy\.addEventListener\("click", function\(e\)\{.*?showView\("newyear"\);', idx, re.S) is not None, "")
check("JS: gateNudge — 위 버튼·함께보기를 두드림 · '위의 버튼에서 원하시는 풀이를 골라 주세요.' · 칩 안내도 '위의 버튼에서'",
      "function gateNudge(msg){" in idx and "gateCta.classList.add(\"is-nudge\")" in idx and "gateAllBtn.classList.add(\"is-nudge\")" in idx
      and "위의 버튼에서 원하시는 풀이를 골라 주세요." in idx and "아래에서 원하시는 풀이를 골라 주세요." not in idx, "")
check("JS: 결과 화면·복사·오늘 해볼 일 함수 그대로 (v96)",
      all(x in idx for x in ["function quickSumHTML(", "function todayListHTML(", 'data-copy-link="1"', 'data-copy-text="1"',
                             "결과 링크 복사", "풀이 텍스트 복사", 'id="todayTodo"', "한눈에 핵심 요약"]), "")
nyjs = (ROOT / "newyear2027.js").read_text(encoding="utf-8")
check("정적: 결과 화면 1:1 심화 리포트 배너·만세력·OG 등 그대로 (uM1gion · 1dNVWdD · nyPremBanner · ny95Integrated · newyear2027.js)",
      all(x in idx for x in ['id="nyPremBanner"', MAIN_URL, SUB_URL]) and "ny95Integrated" in nyjs and "nyAiDeep" in (idx + nyjs)
      and (ROOT / "newyear2027.js").exists() and (ROOT / "manseryeok.js").exists() and (ROOT / "api" / "saju.py").exists(), "")
check("style.css(외부)는 대문 스타일을 덮지 않음 · index.html 안 <style> 에 #gateNy 규칙", ".g-ny#gateNy" not in (ROOT / "style.css").read_text(encoding="utf-8") and ".g-ny#gateNy" in idx, "")

# ---------------------------------------------------------------------------
# 2. Playwright — 실제 화면
# ---------------------------------------------------------------------------
try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover
    print("playwright 가 필요합니다:  pip install playwright")
    sys.exit(1)

FIXED_MS = 1798774740000   # 2027-01-01 15:39 KST
SEED_1967 = {
    "tarot_birth_profile": json.dumps({"y": 1967, "m": 3, "d": 8, "h": 11, "cal": "solar", "g": "male"}),
    "saju_profile_v1": json.dumps({"v": 1, "y": 1967, "m": 3, "d": 8, "hh": 11, "mm": None, "g": "male",
                                   "cal": "solar", "leap": False, "jasi": "josi", "name": "성민"}, ensure_ascii=False),
    "saju-install-banner-hidden": "1",
}

BODY = {
    "mirror": ("▸ 지금은 새로 벌이기보다 하던 일을 정리할 때예요.\n\n"
               "오늘 뽑힌 카드 세 장은 지금 마음이 어디에 서 있는지 비춥니다. 서두르지 않아도 길은 보여요. 작은 것 하나를 끝까지 해 보시면 마음이 한결 가벼워집니다.\n\n"
               "두 번째 문단에서는 카드의 결을 풀어 봅니다.\n\n한눈에 보기\n시기: 이번 주 안에\n피할 것: 급한 결정\n잡을 것: 하던 일 정리"),
    "step": ("▸ 조건을 먼저 확인하고, 서명은 내일로 미뤄 두셔도 좋아요.\n\n"
             "카드와 사주를 겹쳐 보면 오늘은 확인의 날입니다.\n\n한눈에 보기\n시기: 주 초\n피할 것: 충동 계약\n잡을 것: 조건 확인"),
    "weather": "▸ 오늘은 몸이 보내는 신호를 먼저 들어 주세요.\n\n사주로 보면 오늘의 기운은 안정 쪽입니다.",
}
AI_LEAD = ("오늘 뽑힌 카드 세 장은 지금 마음이 어디에 서 있는지 비춥니다. 서두르지 않아도 길은 보여요. "
           "작은 것 하나를 끝까지 해 보시면 마음이 한결 가벼워집니다.")


class LocalHandler(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):  # noqa: N802
        path, _, q = self.path.partition("?")
        if path.startswith("/_vercel/insights/"):
            body = b"/* local test stub */"
            self.send_response(200)
            self.send_header("Content-Type", "application/javascript; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if path == "/saju":
            self.send_response(302)
            self.send_header("Location", "/saju.html" + (("?" + q) if q else ""))
            self.end_headers()
            return
        if path == "/":
            self.path = "/index.html" + (("?" + q) if q else "")
        super().do_GET()

    def log_message(self, *args):
        pass


GATE_INFO = r"""() => {
  const gs = document.querySelector('.gate-screen');
  const de = document.documentElement;
  const vis = (e) => !!(e && e.getClientRects().length && getComputedStyle(e).display !== 'none' && getComputedStyle(e).visibility !== 'hidden');
  const rc = (sel) => { const e = document.querySelector(sel); if (!e || !vis(e)) return null; const r = e.getBoundingClientRect();
    return { t: Math.round(r.top), b: Math.round(r.bottom), l: Math.round(r.left), r: Math.round(r.right),
             w: Math.round(r.width), h: Math.round(r.height), cx: Math.round((r.left + r.right) / 2) }; };
  const clipped = [];
  if (gs) gs.querySelectorAll('.g-askcard__title,.g-askcard__sub,.g-askcard__guide,.g-chip,.g-more-btn,.g-all,.g-all__t,.g-all__badge,.g-ny__badge,.g-ny__title,.g-ny__sub,.g-ny__go,.g-hero__copy,.g-h1,.g-hist,.g-cta__t,.g-cta__s,.g-privacy').forEach(el => {
    if (!vis(el)) return;
    if (el.scrollWidth > el.clientWidth + 1) clipped.push((el.className || '') + ':' + (el.textContent || '').trim().slice(0, 16));
    const pr = el.getBoundingClientRect();
    if (pr.right > innerWidth + 0.5 || pr.left < -0.5) clipped.push('OUT:' + el.className);
  });
  const cs = (e) => e ? getComputedStyle(e) : null;
  const nrm = (s) => String(s || '').replace(/\s+/g, ' ').trim();
  const sb = document.getElementById('gateSaju'), qb = document.getElementById('gateTarot'),
        ab = document.getElementById('gateAll'), nb = document.getElementById('gateNy');
  const art = document.querySelector('#gateNy .g-ny__art img');
  const titleEl = document.querySelector('#gateNy .g-ny__title');
  const privEl = document.getElementById('gatePrivacy');
  return {
    gate: !document.getElementById('viewGate').hidden,
    vScroll: Math.max(de.scrollHeight, document.body.scrollHeight) - innerHeight,
    hScroll: de.scrollWidth - de.clientWidth, clipped,
    h1: (document.querySelector('.g-h1') || {}).textContent || '',
    copy: nrm((document.querySelector('.g-hero__copy') || {}).innerText),
    header: rc('.g-masthead'), ny: rc('#gateNy'), nyArt: rc('#gateNy .g-ny__art'), nyBody: rc('#gateNy .g-ny__body'),
    nyBadge: rc('#gateNy .g-ny__badge'), nyTitle: rc('#gateNy .g-ny__title'), nySub: rc('#gateNy .g-ny__sub'),
    nyArrow: rc('#gateNy .g-ny__arrow'), nyText: nrm(nb ? nb.innerText : ''),
    nyHref: nb ? nb.getAttribute('href') : '',
    nyImg: art ? { src: art.getAttribute('src'), ok: art.complete, nw: art.naturalWidth, nh: art.naturalHeight } : null,
    nyBg: nb ? cs(nb).backgroundImage : '', nyBorder: nb ? cs(nb).borderTopColor : '',
    nyObjFit: art ? cs(art).objectFit : '',
    nyTitleFill: titleEl ? cs(titleEl).webkitTextFillColor : '', nyTitleBg: titleEl ? cs(titleEl).backgroundImage : '',
    nyBadgeColor: (() => { const e = document.querySelector('#gateNy .g-ny__badge'); return e ? cs(e).color : ''; })(),
    nyArrowBg: (() => { const e = document.querySelector('#gateNy .g-ny__arrow'); return e ? cs(e).backgroundImage : ''; })(),
    cta: rc('#gateCta'), saju: rc('#gateSaju'), tarot: rc('#gateTarot'), all: rc('#gateAll'), priv: rc('#gatePrivacy'),
    ask: rc('.g-askcard'), foot: rc('.g-foot'),
    sajuText: nrm(sb ? sb.innerText : ''), tarotText: nrm(qb ? qb.innerText : ''), allText: nrm(ab ? ab.innerText : ''),
    sajuTag: sb ? sb.tagName : '', tarotTag: qb ? qb.tagName : '', allTag: ab ? ab.tagName : '',
    sajuHref: sb ? sb.getAttribute('href') : '', tarotHref: qb ? qb.getAttribute('href') : '', allHref: ab ? ab.getAttribute('href') : '',
    sajuBg: cs(sb) ? cs(sb).backgroundImage : '', tarotBg: cs(qb) ? cs(qb).backgroundImage : '',
    sajuFont: cs(sb) ? cs(sb).fontSize : '', tarotFont: cs(qb) ? cs(qb).fontSize : '',
    sajuRadius: cs(sb) ? cs(sb).borderRadius : '', tarotRadius: cs(qb) ? cs(qb).borderRadius : '',
    sajuShadow: cs(sb) ? cs(sb).boxShadow : '', tarotShadow: cs(qb) ? cs(qb).boxShadow : '',
    sajuBorder: cs(sb) ? cs(sb).borderTopColor : '', tarotBorder: cs(qb) ? cs(qb).borderTopColor : '',
    sajuWeight: cs(sb) ? cs(sb).fontWeight : '', tarotWeight: cs(qb) ? cs(qb).fontWeight : '',
    ctaTFont: (() => { const e = document.querySelector('#gateSaju .g-cta__t'); return e ? cs(e).fontSize : ''; })(),
    ctaTWeight: (() => { const e = document.querySelector('#gateSaju .g-cta__t'); return e ? cs(e).fontWeight : ''; })(),
    allCS: ab ? (() => { const c = cs(ab); return { h: c.height, bg: c.backgroundImage, color: c.color, radius: c.borderRadius, border: c.borderTopColor, shadow: c.boxShadow, font: c.fontSize, weight: c.fontWeight, family: c.fontFamily }; })() : null,
    allBadge: (() => { const e = document.querySelector('#gateAll .g-all__badge'); if (!e || !vis(e)) return null; const c = cs(e), r = e.getBoundingClientRect();
      return { text: nrm(e.innerText), bg: c.backgroundImage, color: c.color, radius: c.borderRadius, border: c.borderTopColor, font: c.fontSize, w: Math.round(r.width), h: Math.round(r.height), l: Math.round(r.left), r: Math.round(r.right) }; })(),
    privText: nrm(privEl ? privEl.innerText : ''),
    cardCount: document.querySelectorAll('#viewGate .g-card, #viewGate .g-cards, #viewGate #gateCards').length,
    chipCount: document.querySelectorAll('#viewGate .g-chips:not(.g-chips--more) .g-chip').length,
    detailsOpen: document.getElementById('gatePrivDetails') ? document.getElementById('gatePrivDetails').open : null,
    detailsText: nrm((document.getElementById('gatePrivDetails') || {}).textContent),
    bg: cs(gs).backgroundImage,
    allAfterCta: !!(ab && sb && ab.getBoundingClientRect().top >= qb.getBoundingClientRect().bottom - 1),
  };
}"""

RESULT_INFO = r"""() => {
  const r = document.getElementById('result');
  const nrm = (s) => String(s || '').replace(/\s+/g, ' ').trim();
  const qp = r.querySelector('[data-qsum-p]');
  const todos = [...r.querySelectorAll('#todayTodo .todo__txt')].map(e => nrm(e.textContent));
  const qs = r.querySelector('#quickSum');
  return {
    view: location.search, resultHidden: r.hidden, cards: r.querySelectorAll('.cards-grid .draw').length,
    verdict: nrm((r.querySelector('[data-verdict-line]') || {}).textContent),
    qsum: nrm(qp ? qp.textContent : ''), qsumAi: !!(qs && qs.classList.contains('is-ai')),
    todos, todoChecks: r.querySelectorAll('#todayTodo .todo__check').length,
    copyBtns: [...r.querySelectorAll('.todo__btn')].map(e => nrm(e.textContent)),
    sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth,
  };
}"""

SAJU_PANEL_INFO = r"""() => ({
  url: location.href, sajuHidden: document.getElementById('sajuPanel').hidden, gateHidden: document.getElementById('viewGate').hidden,
  title: (document.getElementById('connectTitle') || {}).textContent || '',
  year: (document.getElementById('selYear') || {}).value || '', month: (document.getElementById('selMonth') || {}).value || '',
  day: (document.getElementById('selDay') || {}).value || '', hour: (document.getElementById('selHour') || {}).value || '',
  yearVis: (() => { const e = document.getElementById('selYear'); return !!(e && e.getClientRects().length); })(),
  hasResult: !!document.querySelector('#sajuResult .saju-badge:not([hidden]), #sajuResult .sj-basis, #sajuResult .saju-one-line, #sajuAskZone:not([hidden])'),
  resVis: (() => { const e = document.getElementById('sajuResult'); return !!(e && e.getClientRects().length); })(),
  resText: (document.getElementById('sajuResult').innerText || '').slice(0, 300),
})"""

TAROT_INFO = r"""() => ({
  view: location.search, panel: !document.getElementById('tarotPanel').hidden, gateHidden: document.getElementById('viewGate').hidden,
  itab: (document.querySelector('.itab.is-active') || {}).textContent || '',
  stage: !!document.getElementById('stage') && !!document.getElementById('stage').getClientRects().length,
  shuffle: !!document.getElementById('shuffleBtn') && !!document.getElementById('shuffleBtn').getClientRects().length,
  shuffleText: (document.getElementById('shuffleBtn') || {}).innerText || '',
  qVis: !!document.getElementById('qInput') && !!document.getElementById('qInput').getClientRects().length,
  fan: document.querySelectorAll('#fan .fan-card').length, resultHidden: document.getElementById('result').hidden,
  hScroll: document.documentElement.scrollWidth - document.documentElement.clientWidth,
})"""

ALL_INFO = r"""() => ({
  view: location.search, itab: (document.querySelector('.itab.is-active') || {}).textContent || '',
  gateHidden: document.getElementById('viewGate').hidden,
  guide: !!document.getElementById('allGuide') && !!document.getElementById('allGuide').getClientRects().length,
  guideText: (document.getElementById('allGuide') || {}).innerText.replace(/\s+/g, ' ').slice(0, 160),
  resultHidden: document.getElementById('result').hidden,
  hScroll: document.documentElement.scrollWidth - document.documentElement.clientWidth,
})"""

NEWYEAR_INFO = r"""() => {
  const v = document.getElementById('viewNewyear');
  const b = document.getElementById('nyPremBanner');
  const buy = document.getElementById('nyPremBuy'), sub = document.getElementById('nyPremGunghap');
  return { url: location.href, vis: !!(v && !v.hidden), gateHidden: document.getElementById('viewGate').hidden,
           intg: !!document.getElementById('ny95Integrated'), ai: !!document.getElementById('nyAiDeep'),
           cal: (document.getElementById('nyCalendarOpen') || {}).innerText || '',
           hero: (document.getElementById('ny88Hero') || {}).innerText.replace(/\s+/g, ' ').slice(0, 80),
           banner: !!(b && b.getClientRects().length), buy: buy ? buy.getAttribute('href') : '', sub: sub ? sub.getAttribute('href') : '',
           sw: document.documentElement.scrollWidth - document.documentElement.clientWidth };
}"""


def init_script(seed=None, fixed_ms=FIXED_MS):
    date_js = ""
    if fixed_ms:
        date_js = ("const RealDate = Date, fixedMs = %d;\n        class MockDate extends RealDate { constructor(...a){ if(a.length===0) super(fixedMs); else super(...a); }\n"
                   "          static now(){ return fixedMs; } }\n        window.Date = MockDate;" % fixed_ms)
    seed_js = ""
    if seed:
        seed_js = "const seed = %s; for (const [k, v] of Object.entries(seed)) { try { localStorage.setItem(k, v); } catch (e) {} }" % json.dumps(seed, ensure_ascii=False)
    return "(() => { try { %s %s } catch (e) {} })();" % (date_js, seed_js)


def api_handler(route):
    req = route.request
    try:
        payload = json.loads(req.post_data or "{}")
    except Exception:
        payload = {}
    stages = payload.get("stages") or ["mirror"]
    secs = [{"key": s, "body": BODY.get(s, BODY["mirror"])} for s in stages]
    data = {"source": "gemini", "mode": payload.get("mode") or "tarot", "sections": secs,
            "verdict": "지금은 조건을 먼저 확인할 때예요.", "verdictEvidence": "완드 2 정방향·용신 金",
            "headline": "지금은 조건을 먼저 확인할 때예요."}
    route.fulfill(status=200, content_type="application/json; charset=utf-8", body=json.dumps(data, ensure_ascii=False))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", default=os.environ.get("V963_SHOTS", ""))
    ap.add_argument("--mobile-shot", default=os.environ.get("V963_MOBILE_SHOT", ""))
    args = ap.parse_args()
    shots = args.shots
    if shots:
        os.makedirs(shots, exist_ok=True)

    libs = "/workspace/tmpwork/libs/usr/lib/x86_64-linux-gnu"
    if os.path.isdir(libs) and libs not in os.environ.get("LD_LIBRARY_PATH", ""):
        cur = os.environ.get("LD_LIBRARY_PATH", "")
        os.environ["LD_LIBRARY_PATH"] = libs + ((":" + cur) if cur else "")

    handler = functools.partial(LocalHandler, directory=str(ROOT))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = server.server_address[1]
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{port}"

    chrome = None
    for cand in (os.environ.get("CHROME"), "/workspace/tmpwork/chrome/chrome-linux64/chrome"):
        if cand and os.path.exists(cand):
            chrome = cand
            break

    console_errors: list[str] = []
    page_errors: list[str] = []

    def check_b(name, ok, detail=""):
        check(name, ok, detail)
        if ok:
            print(f"  ✓ {name}")

    def attach(page, aborted_api=False):
        page.on("console", lambda m: console_errors.append(m.text[:300]) if (m.type == "error" and not (aborted_api and "ERR_FAILED" in m.text)) else None)
        page.on("pageerror", lambda e: page_errors.append(str(e)[:300]))

    def new_ctx(browser, w, h, seed=None, dark=False, stub=True):
        mob = w < 600
        ctx = browser.new_context(viewport={"width": w, "height": h}, locale="ko-KR", timezone_id="Asia/Seoul",
                                  device_scale_factor=2 if mob else 1, is_mobile=mob, has_touch=mob,
                                  color_scheme="dark" if dark else "light")
        ctx.add_init_script(init_script(seed))
        if stub:
            ctx.route("**/api/saju", api_handler)
        else:
            ctx.route("**/api/saju", lambda r: r.abort())
        return ctx

    with sync_playwright() as pw:
        launch_kw = {"args": ["--no-sandbox", "--disable-gpu", "--hide-scrollbars"]}
        if chrome:
            launch_kw["executable_path"] = chrome
        browser = pw.chromium.launch(**launch_kw)

        # ==================================================================
        print("--- 2-A. 390×844 — 대문 v96.3 (정미년 강조 배너 · 두 버튼 · 함께보기 한 줄) ---")
        # ==================================================================
        ctx = new_ctx(browser, 390, 844, SEED_1967)
        ctx.grant_permissions(["clipboard-read", "clipboard-write"], origin=base)
        page = ctx.new_page(); attach(page)
        page.goto(base + "/", wait_until="load"); page.wait_for_timeout(1500)
        g = page.evaluate(GATE_INFO)
        check_b("390: 대문 열림 · 세로 스크롤 0 · 가로 넘침 0 · 글씨 잘림 0",
                g["gate"] and g["vScroll"] <= 0 and g["hScroll"] <= 0 and not g["clipped"], (g["gate"], g["vScroll"], g["hScroll"], g["clipped"]))
        check_b("390: 밤하늘 배경 img/gate-v96-sky.webp 유지 · 제목 '마음을 읽는 사주타로' · 카피 그대로",
                "gate-v96-sky.webp" in g["bg"] and g["h1"] == "마음을 읽는 사주타로" and g["copy"] == COPY, (g["bg"][:80], g["h1"], g["copy"]))
        check_b("390: 밑의 3칸 타일 0개 · 주제 칩 3개",
                g["cardCount"] == 0 and g["chipCount"] == 3, (g["cardCount"], g["chipCount"]))

        # 정미년 강조 배너
        check_b("390: 2027 정미년 강조 배너 — 높이 88~118px · 첫 화면 위쪽 · href ?mode=2027",
                g["ny"] is not None and 88 <= g["ny"]["h"] <= 118 and g["ny"]["b"] < 190 and g["nyHref"] == "?mode=2027", (g["ny"], g["nyHref"]))
        check_b("390: 붉은 양 일러스트 로드(img/jungmi-sheep-2027.webp 360×360) · 왼쪽 둥근 금테 액자 84px 안팎 · object-fit:cover",
                g["nyImg"] is not None and g["nyImg"]["src"] == SHEEP_SRC and g["nyImg"]["ok"] and g["nyImg"]["nw"] == 360 and g["nyImg"]["nh"] == 360
                and g["nyArt"] is not None and 72 <= g["nyArt"]["w"] <= 92 and g["nyArt"]["w"] == g["nyArt"]["h"]
                and g["nyArt"]["l"] < g["nyBody"]["l"] and g["nyObjFit"] == "cover", (g["nyImg"], g["nyArt"], g["nyBody"]))
        check_b("390: 배지 '2027 丁未年 · 붉은 양의 해' 보임 · 글자 잘림 0 · 일러스트 오른쪽 위",
                g["nyBadge"] is not None and g["nyBadgeColor"] != "" and g["nyBadge"]["l"] >= g["nyArt"]["r"]
                and g["nyBadge"]["r"] <= g["ny"]["r"] - 4 and g["nyBadge"]["t"] >= g["ny"]["t"], g["nyBadge"])
        check_b("390: 금빛 제목 '2027년 나의 신년운세 · 1년 흐름' — 한 줄 · 그라디언트 글자 · 잘림 0 · 배지 아래",
                g["nyTitle"] is not None and "2027년 나의 신년운세 · 1년 흐름" in g["nyText"]
                and 18 <= g["nyTitle"]["h"] <= 30 and g["nyTitle"]["t"] > g["nyBadge"]["b"] - 2
                and g["nyTitle"]["r"] <= g["ny"]["r"] - 4 and "linear-gradient" in g["nyTitleBg"], g["nyTitle"])
        check_b("390: 서브 '재물·연애·건강·월별 흐름 · 1:1 심화 리포트 안내' 한 줄 · 제목 아래",
                g["nySub"] is not None and SUB in g["nyText"] and g["nySub"]["t"] >= g["nyTitle"]["b"] - 1
                and g["nySub"]["r"] <= g["ny"]["r"] - 4, g["nySub"])
        check_b("390: 오른쪽 알약형 '보기 →' 버튼 — 금빛 그라디언트 · 카드 안 오른쪽 · 배지와 같은 줄",
                g["nyArrow"] is not None and "linear-gradient" in g["nyArrowBg"] and g["nyArrow"]["r"] <= g["ny"]["r"] - 4
                and g["nyArrow"]["r"] > g["nyTitle"]["r"] and abs(g["nyArrow"]["t"] - g["nyBadge"]["t"]) <= 6, g["nyArrow"])
        check_b("390: 배너 색감 — 버건디/주홍빛 그라디언트 배경 + 금테두리(rgba(244,205,128,.92))",
                "linear-gradient(116deg" in g["nyBg"] and "rgba(244, 205, 128, 0.92)" in g["nyBorder"], (g["nyBg"][:80], g["nyBorder"]))
        check_b("390: 배너 문구 전부 한눈에 — 丁未年 · 붉은 양의 해 · 2027년 나의 신년운세 · 1년 흐름 · 재물·연애·건강·월별 흐름 · 1:1 심화 리포트 안내 · 보기",
                all(x in g["nyText"] for x in ["2027 丁未年", "붉은 양의 해", "2027년 나의 신년운세", "1년 흐름", "재물·연애·건강·월별 흐름", "1:1 심화 리포트 안내", "보기"]), g["nyText"])

        # 두 버튼 + 한 줄
        s, d = g["saju"], g["tarot"]
        check_b("390: 두 버튼 나란히(같은 줄) · 폭 2px 안 · 높이 2px 안 · 같은 모서리·글자 크기 · 높이 44px+",
                s is not None and d is not None and abs(s["w"] - d["w"]) <= 2 and abs(s["h"] - d["h"]) <= 2 and abs(s["t"] - d["t"]) <= 1
                and s["r"] < d["l"] and g["sajuRadius"] == g["tarotRadius"] and g["sajuFont"] == g["tarotFont"] and s["h"] >= 44, (s, d))
        check_b("390: 왼쪽 a#gateSaju '📜 내 사주보기 · 생년월일시 입력' → href ?tab=saju",
                g["sajuTag"] == "A" and g["sajuHref"] == "?tab=saju" and "내 사주보기" in g["sajuText"] and "생년월일시 입력" in g["sajuText"], (g["sajuTag"], g["sajuHref"], g["sajuText"]))
        check_b("390: 오른쪽 a#gateTarot '✦ 내 타로보기 · 질문·카드 3장 뽑기' → href ?tab=tarot",
                g["tarotTag"] == "A" and g["tarotHref"] == "?tab=tarot" and "내 타로보기" in g["tarotText"] and "질문·카드 3장 뽑기" in g["tarotText"], (g["tarotTag"], g["tarotHref"], g["tarotText"]))
        check_b("390: 두 버튼 모두 그라디언트로 채워진 같은 무게(사주=연옥빛 · 타로=금빛)",
                "linear-gradient" in g["sajuBg"] and "linear-gradient" in g["tarotBg"] and g["sajuBg"] != g["tarotBg"], (g["sajuBg"][:60], g["tarotBg"][:60]))
        check_b("390: 함께보기 버튼 #gateAll — 두 버튼 바로 아래(간격 12px 안) · 높이 48px · 폭은 두 버튼 전체와 같음",
                g["all"] is not None and g["allAfterCta"] and g["all"]["t"] - d["b"] <= 12 and 44 <= g["all"]["h"] <= 54
                and abs(g["all"]["w"] - g["cta"]["w"]) <= 2, (g["all"], d, g["cta"]))
        check_b("390: 함께보기 문구 '★ 인기 내 사주·타로 함께보기 →' · href ?tab=all · a 태그",
                g["allTag"] == "A" and g["allHref"] == "?tab=all" and g["allText"] == ALL_TXT, (g["allTag"], g["allHref"], g["allText"]))
        # v96.3 — 위 두 버튼과 한 세트로 통일된 모양
        a = g["allCS"] or {}
        check_b("390(v96.3): 함께보기 버튼 배경 — 연옥 한지빛→따뜻한 금빛 가로 그라디언트(100deg · rgb(242,241,216)→rgb(228,191,123)) · 옛 남색 아님",
                "linear-gradient(100deg" in a.get("bg", "") and "rgb(242, 241, 216)" in a.get("bg", "") and "rgb(228, 191, 123)" in a.get("bg", "")
                and "rgba(38, 28, 58" not in a.get("bg", ""), a.get("bg", "")[:120])
        check_b("390(v96.3): 글자 — 어두운 진갈색 rgb(51,36,13) · 굵기 800(두 버튼과 같음) · 크기 두 버튼 윗줄 글자와 같음(16px) · Hahmlet 계열",
                a.get("color") == "rgb(51, 36, 13)" and a.get("weight") == g["sajuWeight"] == g["tarotWeight"] == "800"
                and a.get("font") == g["ctaTFont"] and "Hahmlet" in a.get("family", ""), (a.get("color"), a.get("weight"), a.get("font"), g["ctaTFont"], a.get("family")))
        check_b("390(v96.3): 모서리·테두리·그림자가 두 버튼과 같은 가족 — radius 16px 같음 · 테두리 밝은 크림 1px · 그림자 0 9px 22px + 4px 금빛 링 + inset 하이라이트",
                a.get("radius") == g["sajuRadius"] == g["tarotRadius"] == "16px"
                and a.get("border") == "rgba(255, 240, 201, 0.82)"
                and all(x in a.get("shadow", "") for x in ["rgba(2, 2, 10, 0.5) 0px 9px 22px", "rgba(236, 200, 122, 0.13) 0px 0px 0px 4px", "rgba(255, 255, 255, 0.66) 0px 1px 0px 0px inset"])
                and "rgba(2, 2, 10, 0.5) 0px 9px 22px" in g["sajuShadow"] and "rgba(2, 2, 10, 0.5) 0px 9px 22px" in g["tarotShadow"], (a.get("radius"), a.get("border"), a.get("shadow")))
        bd = g["allBadge"] or {}
        check_b("390(v96.3): ★ 인기 — 작은 버건디 알약 배지(radius 999px · 그라디언트 rgb(154,43,50)→rgb(116,32,42) · 금빛 글자 rgb(255,228,173) · 금테두리) · 버튼 안 왼쪽",
                bd.get("text") == "★ 인기" and bd.get("radius") == "999px" and "linear-gradient" in bd.get("bg", "")
                and "rgb(154, 43, 50)" in bd.get("bg", "") and "rgb(116, 32, 42)" in bd.get("bg", "")
                and bd.get("color") == "rgb(255, 228, 173)" and bd.get("border") == "rgba(244, 205, 128, 0.72)"
                and bd.get("l", 0) >= g["all"]["l"] and bd.get("r", 999) <= g["all"]["r"] and 14 <= bd.get("h", 0) <= 24,
                bd)
        check_b("390(v96.3): 함께보기 버튼 높이 48px(44~54 안 · 두 버튼 56px 보다 슬림) · 위 두 버튼과 폭·모서리 한 세트",
                46 <= g["all"]["h"] <= 54 and g["all"]["h"] < g["saju"]["h"] and a.get("radius") == g["sajuRadius"], (g["all"], g["saju"]))
        check_b("390: 안심 한 줄(#gatePrivacy) — 함께보기 아래 · 첫 화면 안 · 문구 그대로",
                g["priv"] is not None and g["priv"]["t"] > g["all"]["b"] and g["priv"]["b"] <= 844 and PRIVACY in g["privText"], (g["priv"], g["privText"]))
        check_b("390: 질문 카드·질문 칸·푸터 모두 첫 화면 안",
                g["ask"] is not None and g["ask"]["b"] <= 844 and g["foot"] is not None and g["foot"]["b"] <= 844, (g["ask"], g["foot"]))
        check_b("390: 안심 접힘은 닫힌 채 · 안에 AI 전달 안내 문구 있음",
                g["detailsOpen"] is False and "AI(Gemini)에 전달" in g["detailsText"] and "서버에는 저장하지 않아요" in g["detailsText"], g["detailsOpen"])
        if shots:
            page.screenshot(path=os.path.join(shots, "mobile_390x844_gate.png"))
        if args.mobile_shot:
            os.makedirs(os.path.dirname(args.mobile_shot), exist_ok=True)
            page.screenshot(path=args.mobile_shot)
            check_b(f"모바일 첫 화면 캡처 저장: {args.mobile_shot}", os.path.exists(args.mobile_shot), "")

        # 안심 접힘 펼침
        page.locator("#gatePrivDetails summary").click(); page.wait_for_timeout(250)
        g2 = page.evaluate(GATE_INFO)
        check_b("390: 안심 한 줄 누르면 펼침 — AI(Gemini) 전달·서버 미저장 안내가 보임", g2["detailsOpen"] is True and "AI(Gemini)에 전달" in g2["detailsText"], g2["detailsOpen"])
        ctx.close()

        # ==================================================================
        print("--- 2-B. 390×844 — 실제 클릭: 2027 배너 → ?mode=2027 ---")
        # ==================================================================
        ctx = new_ctx(browser, 390, 844, SEED_1967)
        page = ctx.new_page(); attach(page)
        page.goto(base + "/", wait_until="load"); page.wait_for_timeout(1300)
        page.locator("#gateNy").click()
        page.wait_for_timeout(1500)
        ny = page.evaluate(NEWYEAR_INFO)
        check_b("2027 배너 클릭 → 2027년 운세 화면(?mode=2027 · 대문 닫힘 · 히어로 보임)",
                ny["vis"] and ny["gateHidden"] and "mode=2027" in ny["url"] and "2027 정미년" in ny["hero"], (ny["url"], ny["vis"], ny["hero"]))
        check_b("?mode=2027: 통합 풀이(#ny95Integrated) · AI 깊이 읽기 · 길일 달력 그대로",
                ny["intg"] and ny["ai"] and "2027 길일 달력 보기" in ny["cal"], ny)
        check_b("?mode=2027: 1:1 심화 리포트 배너 그대로 — uM1gion · 1dNVWdD · 보임 · 가로 넘침 0",
                ny["banner"] and ny["buy"] == MAIN_URL and ny["sub"] == SUB_URL and ny["sw"] <= 0, (ny["banner"], ny["buy"], ny["sub"], ny["sw"]))
        if shots:
            page.screenshot(path=os.path.join(shots, "newyear_from_banner.png"))
        ctx.close()

        # ==================================================================
        print("--- 2-C. 390×844 — 실제 클릭: '📜 내 사주보기' → ?tab=saju ---")
        # ==================================================================
        ctx = new_ctx(browser, 390, 844, SEED_1967)
        page = ctx.new_page(); attach(page)
        page.goto(base + "/", wait_until="load"); page.wait_for_timeout(1200)
        page.locator("#gateSaju").click()
        page.wait_for_url("**/?tab=saju", timeout=9000); page.wait_for_timeout(1500)
        sj = page.evaluate(SAJU_PANEL_INFO)
        check_b("#gateSaju 클릭 → ?tab=saju 사주 화면 열림(대문 닫힘)",
                "?tab=saju" in sj["url"] and sj["sajuHidden"] is False and sj["gateHidden"] is True, (sj["url"], sj["sajuHidden"]))
        check_b("저장된 생년월일시가 있으면 '저장된 내 정보 · 양력 1967년 3월 8일 11시 · 남성' + 입력칸 1967·3·8·11 그대로",
                "저장된 내 정보" in sj["title"] and "1967년 3월 8일 11시" in sj["title"] and (sj["year"], sj["month"], sj["day"], sj["hour"]) == ("1967", "3", "8", "11"), (sj["title"], sj["year"], sj["month"], sj["day"], sj["hour"]))
        check_b("사주 화면 아래에 사주 결과(일간·오행 등)가 바로 보임",
                sj["hasResult"] and sj["resVis"] and (sj["resText"].find("일간") >= 0 or sj["resText"].find("기운") >= 0), sj["resText"][:120])
        if shots:
            page.screenshot(path=os.path.join(shots, "saju_from_gate.png"))
        ctx.close()

        # 저장된 생년월일이 없을 때 — 입력 폼
        ctx = new_ctx(browser, 390, 844, None)
        page = ctx.new_page(); attach(page)
        page.goto(base + "/", wait_until="load"); page.wait_for_timeout(1100)
        page.locator("#gateSaju").click()
        page.wait_for_url("**/?tab=saju", timeout=9000); page.wait_for_timeout(1300)
        sj0 = page.evaluate(SAJU_PANEL_INFO)
        check_b("저장값이 없으면 '생년월일시로 사주를 봐요' 입력 화면(연도 선택칸 보임 · 빈 값)",
                sj0["sajuHidden"] is False and "생년월일시로 사주를 봐요" in sj0["title"] and sj0["yearVis"] and sj0["year"] == "", (sj0["title"], sj0["year"]))
        ctx.close()

        # ==================================================================
        print("--- 2-D. 390×844 — 실제 클릭: '✦ 내 타로보기' → 카드 뽑기 화면 → 카드 3장 결과 ---")
        # ==================================================================
        ctx = new_ctx(browser, 390, 844, SEED_1967)
        ctx.grant_permissions(["clipboard-read", "clipboard-write"], origin=base)
        page = ctx.new_page(); attach(page)
        page.goto(base + "/", wait_until="load"); page.wait_for_timeout(1200)
        page.locator("#gateTarot").click()
        page.wait_for_timeout(600)
        tv = page.evaluate(TAROT_INFO)
        check_b("#gateTarot 클릭 → ?tab=tarot 카드 뽑기 화면(탭 '타로' · #stage · #shuffleBtn · 질문칸) · 대문 닫힘",
                tv["view"] == "?tab=tarot" and tv["panel"] and tv["gateHidden"] and tv["itab"].strip() == "타로"
                and tv["stage"] and tv["shuffle"] and tv["qVis"] and "카드 뽑기" in tv["shuffleText"], tv)
        check_b("내 타로보기 직후: 바로 뽑지 않음 — 카드 0장 · 결과 숨김 · 가로 넘침 0",
                tv["fan"] == 0 and tv["resultHidden"] is True and tv["hScroll"] <= 0, (tv["fan"], tv["resultHidden"], tv["hScroll"]))
        page.wait_for_timeout(1600)
        tv2 = page.evaluate(TAROT_INFO)
        check_b("1.6초 지나도 저절로 뽑지 않음(즉시 자동 뽑기 없음) — 카드 0장 · 결과 숨김 그대로",
                tv2["fan"] == 0 and tv2["resultHidden"] is True and tv2["shuffle"], (tv2["fan"], tv2["resultHidden"]))
        if shots:
            page.screenshot(path=os.path.join(shots, "tarot_draw_screen_from_gate.png"))
        page.locator("#shuffleBtn").click()
        page.wait_for_selector("#fan .fan-card", timeout=8000)
        page.wait_for_timeout(400)
        fan = page.evaluate("() => document.querySelectorAll('#fan .fan-card').length")
        check_b("카드 뽑기 클릭 → 카드판 12장 펼침", fan == 12, fan)
        page.locator("#autoDrawBtn").click()
        page.wait_for_selector("#result:not([hidden]) .rstage", timeout=9500)
        page.wait_for_timeout(2600)
        r = page.evaluate(RESULT_INFO)
        check_b("자동 뽑기 → ?tab=tarot 카드 3장 결과(입력 없이)", r["view"] == "?tab=tarot" and not r["resultHidden"] and r["cards"] == 3, (r["view"], r["cards"]))
        check_b("결과: 한 줄 결론 · 핵심 요약(#quickSum)이 AI 첫 문단으로 채워짐(is-ai)",
                "조건을 먼저 확인할 때예요" in r["verdict"] and r["qsumAi"] and r["qsum"].startswith(AI_LEAD[:30]), (r["verdict"][:40], r["qsum"][:60]))
        check_b("결과: ✔ 오늘 해볼 일 3개(체크박스 3개) · 복사 버튼 2개 그대로",
                len(r["todos"]) == 3 and r["todoChecks"] == 3 and len(r["copyBtns"]) == 2 and "결과 링크 복사" in r["copyBtns"][0] and "풀이 텍스트 복사" in r["copyBtns"][1], (r["todos"], r["copyBtns"]))
        check_b("결과 화면 가로 넘침 0", r["sw"] <= r["cw"], (r["sw"], r["cw"]))
        page.locator("[data-copy-link]").click(); page.wait_for_timeout(450)
        clip = page.evaluate("() => navigator.clipboard.readText()")
        check_b("결과 링크 복사 → 클립보드에 https://sadtreesaju.vercel.app/?tab=tarot", "https://sadtreesaju.vercel.app/?tab=tarot" in clip, repr(clip[:80]))
        if shots:
            page.screenshot(path=os.path.join(shots, "result_from_gate_tarot.png"))
        ctx.close()

        # ==================================================================
        print("--- 2-E. 390×844 — 실제 클릭: '★ 인기 내 사주·타로 함께보기 →' → ?tab=all ---")
        # ==================================================================
        ctx = new_ctx(browser, 390, 844, SEED_1967)
        page = ctx.new_page(); attach(page)
        page.goto(base + "/", wait_until="load"); page.wait_for_timeout(1200)
        page.locator("#gateAll").click()
        page.wait_for_timeout(800)
        av = page.evaluate(ALL_INFO)
        check_b("#gateAll 클릭 → ?tab=all '종합' 화면 · 카드 3장 뽑기 화면(#allGuide 안내 + #shuffleBtn) · 결과 숨김 (v96.4)",
                av["view"] == "?tab=all" and av["itab"].strip() == "종합" and av["gateHidden"] and av["guide"]
                and "카드 3장 뽑고 사주·타로 함께 보기" in av["guideText"] and "마음이 가는 카드 3장을 뽑으면" in av["guideText"]
                and av["resultHidden"] is True and av["hScroll"] <= 0, av)
        if shots:
            page.screenshot(path=os.path.join(shots, "all_guide_from_gate.png"))
        ctx.close()

        # ==================================================================
        print("--- 2-F. 다크 모드 · 여러 화면 크기 ---")
        # ==================================================================
        ctx = new_ctx(browser, 390, 844, SEED_1967, dark=True)
        page = ctx.new_page(); attach(page)
        page.goto(base + "/", wait_until="load"); page.wait_for_timeout(1400)
        gd = page.evaluate(GATE_INFO)
        check_b("다크 모드: 대문 밤하늘 배경 그대로 · 배너 버건디 배경 유지 · 두 버튼 그라디언트 · 스크롤 0",
                gd["vScroll"] <= 0 and gd["hScroll"] <= 0 and "gate-v96-sky.webp" in gd["bg"] and "linear-gradient(116deg" in gd["nyBg"]
                and "linear-gradient" in gd["sajuBg"] and "linear-gradient" in gd["tarotBg"], (gd["vScroll"], gd["bg"][:50]))
        ctx.close()

        for w, h, tag, ny_lo, ny_hi, art_lo, art_hi in (
                (390, 740, "390x740", 88, 112, 70, 84),
                (375, 740, "375x740", 88, 112, 70, 84),
                (360, 740, "360x740", 88, 112, 70, 84),
                (360, 800, "360x800", 86, 112, 70, 84),
                (768, 1024, "768x1024", 88, 118, 78, 92),
                (320, 640, "320x640", 64, 78, 52, 62)):
            ctx = new_ctx(browser, w, h, SEED_1967)
            page = ctx.new_page(); attach(page)
            page.goto(base + "/", wait_until="load"); page.wait_for_timeout(1200)
            gg = page.evaluate(GATE_INFO)
            s, d = gg["saju"], gg["tarot"]
            same = (s is not None and d is not None and abs(s["w"] - d["w"]) <= 2 and abs(s["h"] - d["h"]) <= 2 and abs(s["t"] - d["t"]) <= 1)
            ok = (gg["gate"] and gg["vScroll"] <= 0 and gg["hScroll"] <= 0 and not gg["clipped"] and gg["copy"] == COPY
                  and gg["cardCount"] == 0 and same and s["b"] <= h and d["b"] <= h and s["h"] >= 44
                  and gg["ny"] is not None and ny_lo <= gg["ny"]["h"] <= ny_hi
                  and gg["nyArt"] is not None and art_lo <= gg["nyArt"]["w"] <= art_hi
                  and gg["nyTitle"] is not None and gg["nyTitle"]["r"] <= gg["ny"]["r"] - 2
                  and gg["nySub"] is not None and gg["nySub"]["r"] <= gg["ny"]["r"] - 2
                  and gg["nyBadge"] is not None and gg["nyArrow"] is not None
                  and gg["all"] is not None and gg["all"]["t"] > d["b"] and gg["all"]["b"] <= h
                  and gg["allCS"] is not None and 40 <= gg["all"]["h"] <= 54 and "linear-gradient(100deg" in gg["allCS"].get("bg", "")
                  and gg["allCS"].get("color") == "rgb(51, 36, 13)" and gg["allText"] == ALL_TXT
                  and gg["allBadge"] is not None and gg["allBadge"].get("radius") == "999px"
                  and gg["priv"] is not None and gg["priv"]["b"] <= h and gg["foot"] is not None and gg["foot"]["b"] <= h + 1)
            check_b(f"{tag}: 스크롤 0 · 넘침 0 · 잘림 0 · 배너 {ny_lo}~{ny_hi}px(일러스트 {art_lo}~{art_hi}px) · 두 버튼 같은 폭/높이 · 함께보기(그라디언트·밝은 글자·알약 배지)·안심·푸터 첫 화면 안",
                    ok, (gg["vScroll"], gg["hScroll"], gg["clipped"], gg["ny"], gg["nyArt"], gg["nyTitle"], gg["nySub"], gg["all"], gg["foot"]))
            if shots:
                page.screenshot(path=os.path.join(shots, f"gate_{tag}.png"))
            ctx.close()

        # ==================================================================
        print("--- 2-G. 회귀 — /saju 푸터 · ?tab=tarot 카드판 ---")
        # ==================================================================
        ctx = new_ctx(browser, 390, 844, SEED_1967)
        page = ctx.new_page(); attach(page)
        resp = page.goto(base + "/saju", wait_until="load"); page.wait_for_timeout(900)
        shtml = page.evaluate("""() => ({ t: document.title, back: !!document.getElementById('sajuBackGate'), ver: (document.querySelector('.site-ver') || {}).textContent || '' })""")
        check_b("/saju: 열림 · ← 대문으로 · 푸터 v96.3", resp is not None and resp.ok and "사주" in shtml["t"] and shtml["back"] and shtml["ver"].strip() == "v96.4", shtml)
        ctx.close()

        ctx = new_ctx(browser, 390, 844, SEED_1967)
        page = ctx.new_page(); attach(page)
        page.goto(base + "/?tab=tarot", wait_until="load"); page.wait_for_timeout(1300)
        tvv = page.evaluate("""() => ({ panel: !document.getElementById('tarotPanel').hidden, stage: !!document.getElementById('stage').getClientRects().length,
          shuffle: !!document.getElementById('shuffleBtn').getClientRects().length, fan: document.querySelectorAll('#fan .fan-card').length,
          resultHidden: document.getElementById('result').hidden })""")
        check_b("?tab=tarot: 카드 뽑기(#shuffleBtn·#stage) 그대로 · 바로 뽑기 없이는 카드판이 저절로 열리지 않음",
                tvv["panel"] and tvv["stage"] and tvv["shuffle"] and tvv["fan"] == 0 and tvv["resultHidden"] is True, tvv)
        ctx.close()

        check_b("콘솔 오류(console.error) 0건", len(console_errors) == 0, console_errors[:4])
        check_b("페이지 오류(pageerror) 0건", len(page_errors) == 0, page_errors[:4])
        browser.close()

    print()
    if failures:
        print(f"FAIL — {len(failures)}건 실패 (통과 {passed}건)")
        for f in failures:
            print("  -", f)
        sys.exit(1)
    print(f"PASS — {passed}건 모두 통과")


if __name__ == "__main__":
    main()
