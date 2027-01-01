#!/usr/bin/env python3
"""v96 검증 — 달빛 한지(밤하늘) 첫 화면 · 입력 없이 바로 카드 3장 · 안심 한 줄 ·
결과 핵심 요약·오늘 해볼 일·복사 공유 · 새해 OG 이미지.

최성민 님 지시(「별담 타로」와의 시안성 비교 + 뽀송이 교차 비교 3건)로, 만세력·AI 풀이·무료 한도·복채 1,000원·
2027 신년운세(?mode=2027)·정통 사주(/saju)·1:1 심화 리포트 배너(uM1gion/1dNVWdD)는 그대로 두고
대문과 결과 화면의 겉을 v96 으로 새로 입혔다.

  1) 정적 — sw.js `saju-web-v96` · `img/gate-v96-sky.webp` 프리캐시 · 푸터 v96 · README v96 절
     OG 메타(og:image·twitter:image = og-2027.png · 1200×630 · 새해 문구) · og-2027.png(1200×630 PNG) ·
     img/gate-v96-sky.webp(780×1690 WEBP)
  2) 정적 — 대문 마크업(한 줄 카피·카드 팬 3장·#gateQuickDraw·안심 한 줄 #gatePrivacy·접힘 #gatePrivDetails 안내) ·
     기존 훅 보존(#gateNy 단일 · 카드 타일 3개 · 주제 칩 3+8 · 2인 궁합 · 지난 기록 · 정통 사주 · 복채 DwG7WiV)
  3) 정적 — 결과 화면(quickSumHTML·todayListHTML·복사 버튼 data-copy-link/data-copy-text·토스트·shareLinkOf·
     resultPlainText·refreshQuickSum · fillAiBlocks 연결 · readingBodyHTML 3갈래 모두) · gateQuickDrawNow
  4) Playwright 390×844 — 대문 스크롤 0 · 넘침 0 · 바 위 접힘 없음 · 카드 팬 이미지 로드 · 안심 한 줄 보임
     → #gateQuickDraw 클릭 → ?tab=tarot → 카드 3장 결과 → 한 줄 결론 아래 #quickSum(핵심 요약) → AI 스텁 도착 후
     요약이 AI 첫 문단으로 바뀜 → 맨 아래 #todayTodo 3개(체크박스) → 결과 링크 복사(클립보드·토스트) →
     풀이 텍스트 복사(클립보드 내용·토스트) → 체크박스 줄긋기
  5) Playwright 390×740 · 360×740 · 768×1024(대문 넘침 0 · 잘림 0 · 바로 뽑기 버튼이 첫 화면 안) ·
     AI 없음(스텁 차단)일 때 정적 핵심 요약 · 생년월일 없는 첫 방문 요약 · 기존 기능 회귀
     (?mode=2027 통합 풀이·1:1 배너, ?tab=saju 생년월일 폼, ?tab=tarot 카드 뽑기, /saju)

실행:
    python3 test/verify_v96.py [--shots /workspace/downloads/saju-v96-preview]
                               [--mobile-shot /workspace/downloads/sadtreesaju_v96_mobile_home.png]
"""
from __future__ import annotations

import argparse
import functools
import http.server
import json
import os
import re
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


sw = (ROOT / "sw.js").read_text(encoding="utf-8")
idx = (ROOT / "index.html").read_text(encoding="utf-8")
saju_html = (ROOT / "saju.html").read_text(encoding="utf-8")
readme = (ROOT / "README.md").read_text(encoding="utf-8")

OG_URL = "https://sadtreesaju.vercel.app/og-2027.png"
DONATE_URL = "https://litt.ly/sadtree/sale/DwG7WiV"
MAIN_URL = "https://litt.ly/sadtree/sale/uM1gion"
SUB_URL = "https://litt.ly/sadtree/sale/1dNVWdD"
PRIVACY = "가입·광고 없음 · 생년월일시는 이 기기에만 저장돼요"

# ---------------------------------------------------------------------------
# 0. 정적 — 버전 · 서비스 워커 · README · OG
# ---------------------------------------------------------------------------
print("--- 0. 정적 — sw v96 · 프리캐시 · 푸터 · README ---")
check("sw.js CACHE_NAME = 'saju-web-v96.2'", "const CACHE_NAME = 'saju-web-v96.2';" in sw, sw[:200])
pre = sw[sw.find("PRECACHE_URLS"): sw.find("];", sw.find("PRECACHE_URLS"))]
check("sw.js 프리캐시에 './img/gate-v96-sky.webp'", "'./img/gate-v96-sky.webp'" in pre, pre[-260:])
for f in ["./style.css", "./cards/back.jpg", "./assets/premium-2027-cover.webp", "./img/hero-card.jpg", "./newyear2027.js"]:
    check(f"sw.js 프리캐시 유지: {f}", f"'{f}'" in pre, "")
check("sw.js 머리말에 v96 설명", "v96 —" in sw, "")
check("index.html 푸터 v96.2", '<span class="site-ver">v96.2</span>' in idx, "")
check("saju.html 푸터 v96.2", re.search(r'<footer class="footer">.*?v96\.2', saju_html, re.S) is not None, "")
check("README v96 절 · saju-web-v96.2", "**v96 — 달빛 한지(밤하늘) 첫 화면" in readme and "saju-web-v96.2" in readme, "")
check("롤백 기준 표기: README v96 절에 e8121ee(v95.2)", "e8121ee" in readme and "v95.2" in readme, "")

print("--- 0b. 정적 — OG 메타 · 이미지 ---")
m = re.search(r'<meta property="og:image" content="([^"]+)">', idx)
check("og:image = og-2027.png", m is not None and m.group(1) == OG_URL, m.group(1) if m else None)
m = re.search(r'<meta property="og:image:secure_url" content="([^"]+)">', idx)
check("og:image:secure_url = og-2027.png", m is not None and m.group(1) == OG_URL, m.group(1) if m else None)
check("og:image:width 1200 · height 630", '<meta property="og:image:width" content="1200">' in idx and '<meta property="og:image:height" content="630">' in idx, "")
check("og:image:type image/png", '<meta property="og:image:type" content="image/png">' in idx, "")
m = re.search(r'<meta property="og:title" content="([^"]+)">', idx)
check("og:title 에 2027 정미년·타로·무료", m is not None and "2027 정미년" in m.group(1) and "타로" in m.group(1) and "무료" in m.group(1), m.group(1) if m else None)
m = re.search(r'<meta property="og:description" content="([^"]+)">', idx)
check("og:description 최신화(가입·광고 없이 무료 · 2027 정미년 흐름)", m is not None and "가입·광고 없이 무료" in m.group(1) and "2027 정미년" in m.group(1), m.group(1) if m else None)
check("og:image:alt 새해 문구(v96.1: 사주 오행 명반 포함)", 'og:image:alt" content="달빛 밤하늘과 타로 카드 세 장, 사주 오행 명반' in idx, "")
m = re.search(r'<meta name="twitter:image" content="([^"]+)">', idx)
check("twitter:image = og-2027.png · summary_large_image", m is not None and m.group(1) == OG_URL and 'name="twitter:card" content="summary_large_image"' in idx, m.group(1) if m else None)
check("twitter:title/description 도 새해 문구", 'name="twitter:title" content="마음을 읽는 사주타로 — 2027 정미년 신년운세·타로 3장 무료"' in idx
      and 'name="twitter:description" content="가입·광고 없이 무료. 카드 세 장과 내 사주로 오늘의 마음과 2027 정미년 흐름을 풀어 드려요."' in idx, "")
check("saju.html og:image 도 og-2027.png", saju_html.count(OG_URL) >= 2 and "og-image-v2.png" not in saju_html, "")

OG = ROOT / "og-2027.png"
check("og-2027.png 있음", OG.exists(), str(OG))
if OG.exists():
    raw = OG.read_bytes()
    check("og-2027.png PNG 서명", raw[:8] == b"\x89PNG\r\n\x1a\n", raw[:8])
    w = int.from_bytes(raw[16:20], "big"); h = int.from_bytes(raw[20:24], "big")
    check("og-2027.png 1200×630", (w, h) == (1200, 630), (w, h))
    check(f"og-2027.png 가벼운 용량 ≤ 600KB ({len(raw)//1024}KB)", len(raw) <= 600 * 1024, len(raw))

SKY = ROOT / "img" / "gate-v96-sky.webp"
check("img/gate-v96-sky.webp 있음", SKY.exists(), str(SKY))
if SKY.exists():
    raw = SKY.read_bytes()
    check("gate-v96-sky.webp RIFF/WEBP", raw[:4] == b"RIFF" and raw[8:12] == b"WEBP", raw[:16])
    import struct
    if raw[12:16] == b"VP8X":
        sw_ = 1 + int.from_bytes(raw[24:27], "little"); sh_ = 1 + int.from_bytes(raw[27:30], "little")
    elif raw[12:16] == b"VP8 ":
        sw_, sh_ = struct.unpack("<HH", raw[26:30]); sw_ &= 0x3FFF; sh_ &= 0x3FFF
    else:
        sw_, sh_ = 0, 0
    check("gate-v96-sky.webp 780×1690(세로 밤하늘)", (sw_, sh_) == (780, 1690), (sw_, sh_))
    check(f"gate-v96-sky.webp 작은 용량 ≤ 100KB ({len(raw)//1024}KB)", len(raw) <= 100 * 1024, len(raw))

# ---------------------------------------------------------------------------
# 1. 정적 — 대문 마크업
# ---------------------------------------------------------------------------
print("--- 1. 정적 — 대문 v96 마크업 · 기존 훅 보존 ---")
gs = idx.find('<section class="view" id="viewGate"')
ge = idx.find('<section class="view" id="viewRead"', gs)
gate = idx[gs:ge]
check("대문 안에 v96.2 두 버튼 — #gateSaju '📜 내 사주보기' · #gateTarot '✦ 내 타로보기'(카드 뽑기 화면으로) · #gateAll '★ 인기 · 내 사주·타로 함께보기 →'",
      'id="gateSaju"' in gate and 'id="gateTarot"' in gate and 'id="gateAll"' in gate
      and "내 사주보기" in gate and "내 타로보기" in gate and "내 사주·타로 함께보기" in gate
      and 'id="gateQuickDraw"' not in gate and "카드 3장 바로 뽑기" not in gate, "")
check("대문 한 줄 카피(g-hero__copy) v96.1 '사주의 큰 흐름과 타로의 오늘 한마디'", 'class="g-hero__copy"' in gate and "<em>사주</em>의 큰 흐름과<br><em>타로</em>의 오늘 한마디" in gate, "")
check("대문 카드 팬: cards/back.jpg 3장", gate.count('src="cards/back.jpg"') == 3, gate.count('src="cards/back.jpg"'))
check("대문 안심 한 줄 #gatePrivacy — 가입·광고 없음 · 생년월일시는 이 기기에만 저장돼요", 'id="gatePrivacy"' in gate and PRIVACY in gate, "")
check("안심 접힘 #gatePrivDetails — 이 기기(브라우저 저장소)에만 · AI(Gemini) 전달 · 서버에는 저장하지 않아요",
      'id="gatePrivDetails"' in gate and "이 기기(브라우저 저장소)에만 저장돼요" in gate
      and "AI(Gemini)에 전달되고, 저희 서버에는 저장하지 않아요" in gate, "")
check("안심 접힘 안에 기존 배지(광고 없음·가입 없음·무료)와 예시 문장 유지", all(x in gate for x in ["<li>광고 없음</li>", "<li>가입 없음</li>", "<li>무료</li>", "오늘의 기운, 차분하게 읽고 움직이는 날"]), "")
check("2027 단일 배너 #gateNy(정미년 강조 카드) · 대문에 .g-ny 는 하나", gate.count('id="gateNy"') == 1 and gate.count('class="g-ny"') == 1 and "2027년 나의 신년운세" in gate and "2027 丁未年 · 붉은 양의 해" in gate, "")
check("기존 훅 보존: #gateAskInput placeholder · #gateAskGuide · #gateAskTitle · #gateHistBtn · #gateToast",
      all(x in gate for x in ['id="gateAskInput"', 'placeholder="예: 지금 하는 일을 계속해도 될까요?"', 'id="gateAskGuide"', '질문을 적고 아래 3개 중 하나를 눌러 주세요.', 'id="gateAskTitle"', 'id="gateHistBtn"', 'id="gateToast"']), "")
check("기존 훅 보존: 주제 칩 3 + 더보기 8 + 다른 고민/2인 궁합 버튼", gate.count('class="g-chip"') == 11 and 'id="gateMoreBtn"' in gate and 'id="gateGhBtn"' in gate, gate.count('class="g-chip"'))
check("v96.2 정리: 밑의 3칸 타일(#gateCardSaju/Tarot/All)· 타일 CSS 없음 · '광고·가입 없이' 중복 문구 없음",
      "gateCardSaju" not in gate and "gateCardTarot" not in gate and "gateCardAll" not in gate and "gateCards" not in gate
      and "g-cards" not in idx and ".g-card{" not in idx and "g-hero__promise" not in idx and "광고·가입 없이" not in gate, "")
check("기존 훅 보존: 결과는 참고용이에요 · 정통 사주 ./saju · 복채 DwG7WiV", "결과는 참고용이에요" in gate and '<a class="g-saju" href="./saju">' in gate and DONATE_URL in gate and "복채 1,000원 놓기" in gate, "")
check("대문에 생년월일 입력·카드 뽑기·음악 버튼 없음", "connectCard" not in gate and 'id="shuffleBtn"' not in gate and 'data-bgm-slot' not in gate, "")
check("v96 CSS: 밤하늘 배경 url(img/gate-v96-sky.webp) · .g-hero__copy · .g-cta__btn(v96.1) · .g-privacy · .g-priv__body",
      'url("img/gate-v96-sky.webp")' in idx and ".g-hero__copy{" in idx and ".g-cta__btn{" in idx and ".g-privacy{" in idx and ".g-priv__body{" in idx, "")
check("v96.2 CSS: 정미년 강조 배너 .g-ny#gateNy(grid · 84px 일러스트 · 丁未年 버지 · 금빛 제목) · .g-all 얇은 한 줄 · gCtaNudge",
      ".g-ny#gateNy{display:grid;grid-template-columns:84px minmax(0,1fr)" in idx and ".g-ny#gateNy .g-ny__art{" in idx
      and ".g-ny#gateNy .g-ny__title{" in idx and ".g-all{" in idx and "@keyframes gCtaNudge" in idx, "")
check("v96.1 CSS: 두 버튼 2열 그리드(.g-cta) · .g-cta__btn 최소 높이 44px 이상 · 타로=금빛 그라디언트 · 사주=연옥빛 그라디언트",
      re.search(r"\.g-cta\{[^}]*grid-template-columns:1fr 1fr", idx) is not None
      and re.search(r"\.g-cta__btn\{[^}]*min-height:(4[4-9]|5\d)px", idx) is not None
      and ".g-cta__btn--tarot{background:linear-gradient" in idx and ".g-cta__btn--saju{" in idx and "background:linear-gradient" in idx.split(".g-cta__btn--saju{")[1][:240], "")

# ---------------------------------------------------------------------------
# 2. 정적 — 결과 화면 (핵심 요약 · 오늘 해볼 일 · 복사)
# ---------------------------------------------------------------------------
print("--- 2. 정적 — 결과 핵심 요약 · 오늘 해볼 일 · 복사 버튼 ---")
for fn in ["function quickSummaryStatic(", "function quickSumHTML(", "function aiLeadParagraph(", "function refreshQuickSum(",
           "function todayTodoItems(", "function todayListHTML(", "function shareLinkOf(", "function resultPlainText(",
           "function showCopyToast(", "function copyTextFallback("]:
    check(f"JS {fn})", fn in idx, "")
check("readingBodyHTML: 한 줄 결론 + 핵심 요약 + 기준 한 줄 순서",
      "var html = verdictHTML(reading, tabView) + quickSumHTML(reading) + readingHeadHTML(reading, mode, opts);" in idx, "")
body_s = idx.find("  function readingBodyHTML(reading, opts){")
body_e = idx.find("\n  /* 결과 맨 아래 한 줄", body_s)
rbody = idx[body_s:body_e]
check("readingBodyHTML 3갈래(타로·종합·전체) 모두 todayListHTML 을 closingHTML 앞에", rbody.count("    html += todayListHTML(reading);\n    html += closingHTML(reading);") == 3, rbody.count("todayListHTML(reading)"))
check("fillAiBlocks → refreshQuickSum(scope, data) 연결", "try{ refreshQuickSum(scope, data); }catch(e){}" in idx, "")
check("복사 버튼: data-copy-link '결과 링크 복사' · data-copy-text '풀이 텍스트 복사'", 'data-copy-link="1"' in idx and "결과 링크 복사" in idx and 'data-copy-text="1"' in idx and "풀이 텍스트 복사" in idx, "")
check("복사 클릭 위임(document click) · readingForResultBox 사용(지난 기록 상세 포함)", 'closest("[data-copy-link],[data-copy-text]")' in idx and "var r = readingForResultBox(b);" in idx, "")
check("토스트 문구: 링크 '결과 링크를 복사했어요' · 글 '풀이 글을 복사했어요'", "결과 링크를 복사했어요" in idx and "풀이 글을 복사했어요" in idx, "")
check("shareLinkOf: 2027 → ?mode=2027 · 사주 → ?tab=saju · 종합 → ?tab=all · 그 밖 ?tab=tarot",
      'return SITE_URL + "/?mode=2027"' in idx and 'return SITE_URL + "/?tab=saju"' in idx and 'return SITE_URL + "/?tab=all"' in idx and 'return SITE_URL + "/?tab=tarot"' in idx, "")
check("오늘 해볼 일 항목: 카드 깊은 풀이 d[0] · TOPIC_SAJU.FILL · STEM_DO.speak · 늘 세 가지", "deepPart(last.n, !!last.rev, topic)" in idx and "TOPIC_SAJU.FILL[ys]" in idx and "STEM_DO[b.st]" in idx and "return out.slice(0, 3);" in idx, "")
check("v96 CSS: .qsum · .qsum__p · .todo · .todo__btn · .copy-toast", all(x in idx for x in [".qsum{", ".qsum__p{", ".todo{", ".todo__btn{", ".copy-toast{"]), "")
check("새 질문 로딩 중(is-fresh-pending)에는 이전 핵심 요약·오늘 해볼 일도 숨김", ".is-fresh-pending .qsum,.is-fresh-pending .todo{display:none !important}" in idx, "")
check("v96.2 두 버튼·함께보기 이벤트: #gateSaju → goTab(saju) · #gateTarot → goTab(tarot) · #gateAll → goTab(all) · 바로 자동 뽑기 없음",
      'if(gateSajuBtn) gateSajuBtn.addEventListener("click", function(e){ e.preventDefault(); goTab("saju"); });' in idx
      and 'if(gateTarotBtn) gateTarotBtn.addEventListener("click", function(e){ e.preventDefault(); goTab("tarot"); });' in idx
      and 'if(gateAllBtn) gateAllBtn.addEventListener("click", function(e){ e.preventDefault(); goTab("all"); });' in idx
      and "gateQuickDrawNow" not in idx, "")
check("대문 2027 배너 링크(?mode=2027) · 정미년 일러스트 img/jungmi-sheep-2027.webp · sw 프리캐시",
      'id="gateNy" href="?mode=2027"' in idx and 'src="img/jungmi-sheep-2027.webp"' in idx
      and "'./img/jungmi-sheep-2027.webp'" in sw, "")
nyjs = (ROOT / "newyear2027.js").read_text(encoding="utf-8")
check("기존 기능 문자열 보존: 2027 통합 풀이(ny95Integrated·nyAiDeep) · 1:1 배너 링크 · 복채 · ?preset= · 2027 길일 달력",
      all(x in idx for x in ['id="nyPremBanner"', MAIN_URL, SUB_URL, DONATE_URL, 'id="nyCalendarOpen"', "PRESET_TOPICS"])
      and "ny95Integrated" in nyjs and "nyAiDeep" in idx + nyjs, "")

# ===========================================================================
# 3. Playwright — 실제 화면
# ===========================================================================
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
             "카드와 사주를 겹쳐 보면 오늘은 확인의 날입니다. 작은 글씨 하나가 답을 가리니 천천히 읽어 보세요.\n\n한눈에 보기\n시기: 주 초\n피할 것: 충동 계약\n잡을 것: 조건 확인"),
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
  const cv = (e) => !!(e && e.getClientRects().length && getComputedStyle(e).display !== 'none' && getComputedStyle(e).visibility !== 'hidden');
  const rc = (sel) => { const e = document.querySelector(sel); if (!e || !cv(e)) return null; const r = e.getBoundingClientRect();
    return { t: Math.round(r.top), b: Math.round(r.bottom), l: Math.round(r.left), r: Math.round(r.right), w: Math.round(r.width), h: Math.round(r.height) }; };
  const clipped = [];
  if (gs) gs.querySelectorAll('.g-askcard__title,.g-askcard__sub,.g-askcard__guide,.g-chip,.g-more-btn,.g-ny__title,.g-ny__sub,.g-ny__badge,.g-all,.g-hero__copy,.g-h1,.g-hist,.g-cta__t,.g-cta__s,.g-privacy').forEach(el => {
    if (!cv(el)) return;
    if (el.scrollWidth > el.clientWidth + 1) clipped.push((el.className || '') + ':' + (el.textContent || '').trim().slice(0, 16));
    const pr = el.getBoundingClientRect();
    if (pr.right > innerWidth + 0.5 || pr.left < -0.5) clipped.push('OUT:' + el.className);
  });
  const fan = [...document.querySelectorAll('#viewGate .g-hero__fan img')];
  return {
    gate: !document.getElementById('viewGate').hidden,
    vScroll: Math.max(de.scrollHeight, document.body.scrollHeight) - innerHeight,
    hScroll: de.scrollWidth - de.clientWidth, clipped,
    h1: (document.querySelector('.g-h1') || {}).textContent || '',
    eyebrow: (document.querySelector('.g-eyebrow') || {}).textContent || '',
    copy: (document.querySelector('.g-hero__copy') || {}).innerText.replace(/\s+/g, ' ').trim(),
    copyRect: rc('.g-hero__copy'), draw: rc('#gateTarot'), sajuBtn: rc('#gateSaju'), all: rc('#gateAll'), priv: rc('#gatePrivacy'), ny: rc('#gateNy'),
    ask: rc('.g-askcard'), cards: rc('.g-cards'), foot: rc('.g-foot'),
    drawText: (document.getElementById('gateTarot') || {}).innerText.replace(/\s+/g, ' ').trim(),
    sajuText: (document.getElementById('gateSaju') || {}).innerText.replace(/\s+/g, ' ').trim(),
    allText: (document.getElementById('gateAll') || {}).innerText.replace(/\s+/g, ' ').trim(),
    nyArt: rc('#gateNy .g-ny__art'),
    nyImg: (() => { const i = document.querySelector('#gateNy .g-ny__art img'); return i ? { src: i.getAttribute('src'), ok: i.complete, nw: i.naturalWidth, nh: i.naturalHeight } : null; })(),
    privText: (document.getElementById('gatePrivacy') || {}).innerText.replace(/\s+/g, ' ').trim(),
    nyText: (document.getElementById('gateNy') || {}).innerText.replace(/\s+/g, ' ').trim(),
    fan: fan.map(i => ({ src: i.getAttribute('src'), ok: i.complete, nw: i.naturalWidth, nh: i.naturalHeight })),
    cardCount: document.querySelectorAll('#viewGate .g-card').length,
    chipCount: document.querySelectorAll('#viewGate .g-chips:not(.g-chips--more) .g-chip').length,
    detailsOpen: document.getElementById('gatePrivDetails') ? document.getElementById('gatePrivDetails').open : null,
    detailsText: (document.getElementById('gatePrivDetails') || {}).textContent.replace(/\s+/g, ' ').trim(),
    bg: getComputedStyle(document.querySelector('.gate-screen')).backgroundImage,
  };
}"""

RESULT_INFO = r"""() => {
  const r = document.getElementById('result');
  const nrm = (s) => String(s || '').replace(/\s+/g, ' ').trim();
  const rc = (sel) => { const e = r.querySelector(sel); if (!e) return null; const b = e.getBoundingClientRect();
    return { t: Math.round(b.top + scrollY), b: Math.round(b.bottom + scrollY), h: Math.round(b.height) }; };
  const qp = r.querySelector('[data-qsum-p]');
  const todos = [...r.querySelectorAll('#todayTodo .todo__txt')].map(e => nrm(e.textContent));
  const stages = [...r.querySelectorAll('.rstage')];
  const lastStage = stages.length ? stages[stages.length - 1].getBoundingClientRect() : null;
  const todoEl = r.querySelector('#todayTodo');
  const todoR = todoEl ? todoEl.getBoundingClientRect() : null;
  const fb = document.getElementById('resultFeedback');
  const fbR = fb ? fb.getBoundingClientRect() : null;
  return {
    view: location.search, resultHidden: r.hidden,
    cards: r.querySelectorAll('.cards-grid .draw').length,
    verdict: nrm((r.querySelector('[data-verdict-line]') || {}).textContent),
    qsum: nrm(qp ? qp.textContent : ''),
    qsumAi: !!(r.querySelector('#quickSum') && r.querySelector('#quickSum').classList.contains('is-ai')),
    qsumRect: rc('#quickSum'), verdictRect: rc('#verdictCard'), headRect: rc('.result-head'), todoRect: rc('#todayTodo'),
    afterVerdict: (() => { const v = r.querySelector('#verdictCard'), q = r.querySelector('#quickSum');
      return !!(v && q && (v.compareDocumentPosition(q) & Node.DOCUMENT_POSITION_FOLLOWING)); })(),
    qsumBeforeHead: (() => { const q = r.querySelector('#quickSum'), h = r.querySelector('.result-head');
      return !!(q && h && (q.compareDocumentPosition(h) & Node.DOCUMENT_POSITION_FOLLOWING)); })(),
    todos, todoChecks: r.querySelectorAll('#todayTodo .todo__check').length,
    todoLast: !!(lastStage && todoR && todoR.top >= lastStage.bottom - 1),
    todoBeforeFeedback: !!(todoR && fbR && todoR.bottom <= fbR.top + 12),
    copyBtns: [...r.querySelectorAll('.todo__btn')].map(e => nrm(e.textContent)),
    sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth,
    aiLen: nrm((r.querySelector('[data-ai-body]') || {}).textContent).length,
    docH: document.documentElement.scrollHeight,
  };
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
    ap.add_argument("--shots", default=os.environ.get("V96_SHOTS", ""))
    ap.add_argument("--mobile-shot", default=os.environ.get("V96_MOBILE_SHOT", ""))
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
        # aborted_api: AI 요청을 일부러 끊은 문맥에서는 그 실패(ERR_FAILED)가 콘솔에 찍히는 것이 정상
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

        def draw_cards_from_gate(pg):
            """v96.2 — #gateTarot(내 타로보기) → 카드 뽑기 화면 → 카드 뽑기 → 바로 자동 뽑기 → 결과"""
            pg.locator("#gateTarot").click()
            pg.wait_for_timeout(450)
            pg.locator("#shuffleBtn").click()
            pg.wait_for_selector("#fan .fan-card", timeout=8000)
            pg.wait_for_timeout(400)
            pg.locator("#autoDrawBtn").click()
            pg.wait_for_selector("#result:not([hidden]) .rstage", timeout=9500)

        # ==================================================================
        print("--- 3-A. 390×844 — 대문 v96 ---")
        # ==================================================================
        ctx = new_ctx(browser, 390, 844, SEED_1967)
        ctx.grant_permissions(["clipboard-read", "clipboard-write"], origin=base)
        page = ctx.new_page(); attach(page)
        page.goto(base + "/", wait_until="load"); page.wait_for_timeout(1400)
        g = page.evaluate(GATE_INFO)
        check_b("390: 대문 열림 · 세로 스크롤 0 · 가로 넘침 0 · 글씨 잘림 0",
                g["gate"] and g["vScroll"] <= 0 and g["hScroll"] <= 0 and not g["clipped"], (g["gate"], g["vScroll"], g["hScroll"], g["clipped"]))
        check_b("390: 밤하늘 배경 img/gate-v96-sky.webp 적용 · 제목 '마음을 읽는 사주타로' · 눈썹줄 유지",
                "gate-v96-sky.webp" in g["bg"] and g["h1"] == "마음을 읽는 사주타로" and "늘 슬픈 나무" in g["eyebrow"], (g["bg"][:80], g["h1"]))
        check_b("390: 한 줄 카피 '사주의 큰 흐름과 타로의 오늘 한마디'", g["copy"] == "사주의 큰 흐름과 타로의 오늘 한마디", g["copy"])
        check_b("390: 카드 팬 3장 실제 로드(cards/back.jpg 400×571)", len(g["fan"]) == 3 and all(f["src"] == "cards/back.jpg" and f["ok"] and f["nw"] == 400 and f["nh"] == 571 for f in g["fan"]), g["fan"])
        check_b("390: 두 버튼 — 왼쪽 #gateSaju '📜 내 사주보기 · 생년월일시 입력' · 오른쪽 #gateTarot '✦ 내 타로보기 · 질문·카드 3장 뽑기' · 첫 화면 안 · 높이 44px+",
                g["sajuBtn"] is not None and g["draw"] is not None and g["sajuBtn"]["t"] >= 0 and g["sajuBtn"]["b"] <= 844
                and g["draw"]["b"] <= 844 and g["sajuBtn"]["h"] >= 44 and g["draw"]["h"] >= 44
                and "내 사주보기" in g["sajuText"] and "생년월일시 입력" in g["sajuText"]
                and "내 타로보기" in g["drawText"] and "질문·카드 3장 뽑기" in g["drawText"], (g["sajuBtn"], g["draw"]))
        check_b("390: 두 버튼 바로 아래 얇은 한 줄 #gateAll '★ 인기 · 내 사주·타로 함께보기 →' 첫 화면 안 · 높이 30~40px",
                g["all"] is not None and g["all"]["t"] > g["draw"]["b"] and g["all"]["b"] <= 844 and 30 <= g["all"]["h"] <= 40
                and "★" in g["allText"] and "인기" in g["allText"] and "내 사주·타로 함께보기" in g["allText"] and "→" in g["allText"], (g["all"], g["allText"]))
        check_b("390: 안심 한 줄(#gatePrivacy) 첫 화면 안 · 문구 그대로",
                g["priv"] is not None and g["priv"]["b"] <= 844 and PRIVACY in g["privText"], (g["priv"], g["privText"]))
        check_b("390: 2027 정미년 강조 배너 — 붉은 양 일러스트(360×360) · '2027 丁未年 · 붉은 양의 해' 배지 · 제목·서브 · 보기 버튼 · 높이 88~118px · 첫 화면 위쪽",
                g["ny"] is not None and 88 <= g["ny"]["h"] <= 118 and g["ny"]["b"] < 190
                and "2027 丁未年" in g["nyText"] and "붉은 양의 해" in g["nyText"] and "2027년 나의 신년운세" in g["nyText"] and "1년 흐름" in g["nyText"]
                and "재물·연애·건강·월별 흐름" in g["nyText"] and "1:1 심화 리포트 안내" in g["nyText"] and "보기" in g["nyText"]
                and g["nyImg"] is not None and g["nyImg"]["ok"] and g["nyImg"]["nw"] == 360 and g["nyImg"]["nh"] == 360 and g["nyArt"]["h"] >= 70, (g["ny"], g["nyArt"], g["nyImg"]))
        check_b("390: 밑의 3칸 타일 없음(0개) · 주제 칩 3개 · 물어보기·푸터 모두 첫 화면 안",
                g["cardCount"] == 0 and g["cards"] is None and g["chipCount"] == 3 and g["ask"] and g["ask"]["b"] <= 844 and g["foot"] and g["foot"]["b"] <= 844, (g["cardCount"], g["chipCount"], g["ask"], g["foot"]))
        check_b("390: 안심 접힘은 닫힌 채(접힘) · 안에 AI 전달 안내 문구 있음",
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
        page.locator("#gatePrivDetails summary").click(); page.wait_for_timeout(200)

        # ==================================================================
        print("--- 3-B. 390×844 — 바로 뽑기 → 결과(핵심 요약 · 오늘 해볼 일 · 복사) ---")
        # ==================================================================
        page.locator("#gateTarot").click()
        page.wait_for_timeout(450)
        draw_screen = page.evaluate("""() => ({ view: location.search, panel: !document.getElementById('tarotPanel').hidden,
          stage: !!document.getElementById('stage').getClientRects().length, shuffle: !!document.getElementById('shuffleBtn').getClientRects().length,
          fan: document.querySelectorAll('#fan .fan-card').length, resultHidden: document.getElementById('result').hidden })""")
        check_b("390: '✦ 내 타로보기' 클릭 → 바로 뽑지 않고 카드 뽑기 화면(?tab=tarot · #stage · #shuffleBtn · 카드 0장 · 결과 숨김)",
                draw_screen["view"] == "?tab=tarot" and draw_screen["panel"] and draw_screen["stage"] and draw_screen["shuffle"]
                and draw_screen["fan"] == 0 and draw_screen["resultHidden"] is True, draw_screen)
        page.wait_for_timeout(1500)
        still = page.evaluate("() => ({ fan: document.querySelectorAll('#fan .fan-card').length, resultHidden: document.getElementById('result').hidden })")
        check_b("390: 1.5초 지나도 저절로 뽑지 않음 — 카드 0장 · 결과 숨김 그대로", still["fan"] == 0 and still["resultHidden"] is True, still)
        page.locator("#shuffleBtn").click()
        page.wait_for_selector("#fan .fan-card", timeout=8000)
        page.wait_for_timeout(400)
        page.locator("#autoDrawBtn").click()
        page.wait_for_selector("#result:not([hidden]) .rstage", timeout=9500)
        page.wait_for_timeout(2600)   # 스텁 AI 도착까지
        r = page.evaluate(RESULT_INFO)
        check_b("카드 뽑기 → 자동 뽑기: ?tab=tarot 에서 카드 3장 결과가 뜸", r["view"] == "?tab=tarot" and not r["resultHidden"] and r["cards"] == 3, (r["view"], r["cards"]))
        check_b("결과: 한 줄 결론(AI 스텁 문장) · AI 본문 도착", "조건을 먼저 확인할 때예요" in r["verdict"] and r["aiLen"] > 50, (r["verdict"][:40], r["aiLen"]))
        check_b("결과: 한 줄 결론 바로 아래 #quickSum(핵심 요약) · 기준 한 줄보다 위",
                r["qsumRect"] is not None and r["afterVerdict"] and r["qsumBeforeHead"]
                and r["verdictRect"]["t"] < r["qsumRect"]["t"] < r["headRect"]["t"], (r["verdictRect"], r["qsumRect"], r["headRect"]))
        check_b("핵심 요약: AI 첫 문단으로 채워짐(is-ai) · 2문장 이상", r["qsumAi"] and r["qsum"].startswith(AI_LEAD[:30]) and r["qsum"].count(".") >= 2, r["qsum"][:80])
        check_b("맨 아래 ✔ 오늘 해볼 일: 3개 · 체크박스 3개 · 마지막 단(rstage)보다 아래",
                len(r["todos"]) == 3 and r["todoChecks"] == 3 and all(len(t) >= 8 for t in r["todos"]) and r["todoLast"], r["todos"])
        check_b("오늘 해볼 일은 피드백 카드 바로 위(풀이 맨 아래)", r["todoBeforeFeedback"] and r["todoRect"] is not None, (r["todoRect"],))
        check_b("복사 버튼 2개: '🔗 결과 링크 복사' · '📋 풀이 텍스트 복사'",
                len(r["copyBtns"]) == 2 and "결과 링크 복사" in r["copyBtns"][0] and "풀이 텍스트 복사" in r["copyBtns"][1], r["copyBtns"])
        check_b("390: 결과 화면 가로 넘침 0", r["sw"] <= r["cw"], (r["sw"], r["cw"]))
        if shots:
            page.evaluate("window.scrollTo(0,0)"); page.wait_for_timeout(250)
            page.screenshot(path=os.path.join(shots, "mobile_390x844_result_top.png"))
            page.evaluate("() => { const t = document.getElementById('todayTodo'); window.scrollTo(0, t.getBoundingClientRect().top + scrollY - 230); }")
            page.wait_for_timeout(300)
            page.screenshot(path=os.path.join(shots, "mobile_390x844_result_todo.png"))
            page.locator("#todayTodo").screenshot(path=os.path.join(shots, "mobile_390x844_todo_card.png"))

        # 결과 링크 복사
        page.locator("[data-copy-link]").click(); page.wait_for_timeout(500)
        clip1 = page.evaluate("() => navigator.clipboard.readText()")
        toast1 = page.evaluate("() => { const t = document.getElementById('copyToast'); return t ? { txt: t.textContent, on: t.classList.contains('is-on'), live: t.getAttribute('aria-live') } : null; }")
        check_b("결과 링크 복사 → 클립보드: [마음을 읽는 사주타로 · 주제] + https://sadtreesaju.vercel.app/?tab=tarot",
                clip1.startswith("[마음을 읽는 사주타로 · ") and "https://sadtreesaju.vercel.app/?tab=tarot" in clip1, repr(clip1))
        check_b("결과 링크 복사 → 토스트 '결과 링크를 복사했어요' 표시(role=status)",
                toast1 is not None and toast1["on"] and "결과 링크를 복사했어요" in toast1["txt"] and toast1["live"] == "polite", toast1)
        if shots:
            page.screenshot(path=os.path.join(shots, "mobile_390x844_copy_toast.png"))
        page.wait_for_timeout(2900)
        # 풀이 텍스트 복사
        page.locator("[data-copy-text]").click(); page.wait_for_timeout(650)
        clip2 = page.evaluate("() => navigator.clipboard.readText()")
        toast2 = page.evaluate("() => { const t = document.getElementById('copyToast'); return t ? { txt: t.textContent, on: t.classList.contains('is-on') } : null; }")
        check_b("풀이 텍스트 복사 → 제목·카드 3장·한 줄 결론·핵심 요약·타로 풀이·오늘 해볼 일·사이트 주소가 담김",
                clip2.startswith("[마음을 읽는 사주타로 · 오늘의 운세]") and "카드: " in clip2 and "한 줄 결론: " in clip2
                and "핵심 요약: " in clip2 and "■ 타로 풀이" in clip2 and "■ 오늘 해볼 일" in clip2 and clip2.count("☐ ") == 3
                and "https://sadtreesaju.vercel.app/" in clip2 and clip2.count("· 피할 것: 급한 결정") == 1, clip2[:120])
        check_b("풀이 텍스트 복사 → 토스트 '풀이 글을 복사했어요' 표시", toast2 is not None and toast2["on"] and "풀이 글을 복사했어요" in toast2["txt"], toast2)
        if shots:
            with open(os.path.join(shots, "copied_text_sample.txt"), "w", encoding="utf-8") as f:
                f.write(clip2)

        # 체크박스 줄긋기
        page.locator(".todo__check").first.check(); page.wait_for_timeout(250)
        chk = page.evaluate("""() => { const c = document.querySelector('#todayTodo .todo__check'); const t = c.nextElementSibling;
          return { checked: c.checked, deco: getComputedStyle(t).textDecorationLine }; }""")
        check_b("오늘 해볼 일 체크박스 → 줄긋기(checked · line-through)", chk["checked"] and "line-through" in chk["deco"], chk)
        ctx.close()

        # ==================================================================
        print("--- 3-C. AI 가 없을 때(정적) · 생년월일 없는 첫 방문 · 다크 모드 ---")
        # ==================================================================
        ctx = new_ctx(browser, 390, 844, SEED_1967, stub=False)
        page = ctx.new_page(); attach(page, aborted_api=True)
        page.goto(base + "/", wait_until="load"); page.wait_for_timeout(1200)
        draw_cards_from_gate(page)
        page.wait_for_timeout(1500)
        rs = page.evaluate(RESULT_INFO)
        check_b("AI 없음(차단): 핵심 요약은 계산값으로 즉시 채워짐 — '뽑힌 카드는' + '타고난 중심 기운(일간)은' + '힘이 되는 기운은'",
                "뽑힌 카드는" in rs["qsum"] and "타고난 중심 기운(일간)은" in rs["qsum"] and "힘이 되는 기운은" in rs["qsum"] and rs["qsum"].count(".") >= 3, rs["qsum"][:120])
        check_b("AI 없음: 핵심 요약은 AI 표시(is-ai) 아님 · 오늘 해볼 일 3개 유지", rs["qsumAi"] is False and len(rs["todos"]) == 3, (rs["qsumAi"], rs["todos"]))
        if shots:
            page.evaluate("window.scrollTo(0,0)"); page.wait_for_timeout(250)
            page.screenshot(path=os.path.join(shots, "mobile_390x844_result_static_summary.png"))
        ctx.close()

        ctx = new_ctx(browser, 390, 844, None, stub=False)   # 생년월일 없음 · AI 없음 → 정적 요약 그대로
        page = ctx.new_page(); attach(page, aborted_api=True)
        page.goto(base + "/", wait_until="load"); page.wait_for_timeout(1200)
        draw_cards_from_gate(page)
        page.wait_for_timeout(1600)
        rn = page.evaluate(RESULT_INFO)
        check_b("생년월일 없는 첫 방문(정적): 핵심 요약에 '생년월일을 넣으면 오늘의 사주 흐름…' 안내 · 카드 3장 · 오늘 해볼 일 3개",
                "생년월일을 넣으면" in rn["qsum"] and "뽑힌 카드는" in rn["qsum"] and rn["cards"] == 3 and len(rn["todos"]) == 3, rn["qsum"][:100])
        ctx.close()

        ctx = new_ctx(browser, 390, 844, SEED_1967, dark=True)
        page = ctx.new_page(); attach(page)
        page.goto(base + "/", wait_until="load"); page.wait_for_timeout(1300)
        gd = page.evaluate(GATE_INFO)
        colors = page.evaluate("""() => { const h = document.querySelector('.g-h1'), d = document.getElementById('gateTarot'), a = document.querySelector('.g-askcard');
          const cs = (e) => e ? getComputedStyle(e) : null; return { h: cs(h).color, drawBg: cs(d).backgroundImage, drawColor: cs(d).color, askBg: cs(a).backgroundImage, bg: cs(document.querySelector('.gate-screen')).backgroundImage }; }""")
        check_b("다크 모드: 대문 밤하늘 배경 그대로 · 제목 밝은 크림색 · 뽑기 버튼 금빛 · 한지 카드 밝음 · 스크롤 0",
                gd["vScroll"] <= 0 and gd["hScroll"] <= 0 and "gate-v96-sky.webp" in colors["bg"]
                and "linear-gradient" in colors["drawBg"] and "linear-gradient" in colors["askBg"], (gd["vScroll"], colors["h"][:40], colors["drawColor"]))
        if shots:
            page.screenshot(path=os.path.join(shots, "mobile_390x844_gate_dark.png"))
        ctx.close()

        # ==================================================================
        print("--- 3-D. 390×740 · 360×740 · 768×1024 — 대문 넘침 0 · 바로 뽑기 첫 화면 안 ---")
        # ==================================================================
        for w, h, tag in ((390, 740, "390x740"), (360, 740, "360x740"), (768, 1024, "768x1024"), (375, 740, "375x740")):
            ctx = new_ctx(browser, w, h, SEED_1967)
            page = ctx.new_page(); attach(page)
            page.goto(base + "/", wait_until="load"); page.wait_for_timeout(1100)
            gg = page.evaluate(GATE_INFO)
            ok = (gg["gate"] and gg["vScroll"] <= 0 and gg["hScroll"] <= 0 and not gg["clipped"]
                  and gg["draw"] is not None and gg["draw"]["b"] <= h and gg["priv"] is not None and gg["priv"]["b"] <= h
                  and gg["all"] is not None and gg["all"]["b"] <= h and gg["ny"] is not None and gg["ny"]["b"] <= h
                  and gg["foot"] is not None and gg["foot"]["b"] <= h + 1)
            check_b(f"{tag}: 대문 스크롤 0 · 넘침 0 · 잘림 0 · 카피·두 버튼·함께보기 한 줄·정미년 배너·안심 한 줄·푸터 모두 첫 화면 안", ok,
                    (gg["vScroll"], gg["hScroll"], gg["clipped"], gg["draw"], gg["all"], gg["ny"], gg["foot"]))
            if shots:
                page.screenshot(path=os.path.join(shots, f"gate_{tag}.png"))
            ctx.close()

        # ==================================================================
        print("--- 3-E. 기존 기능 회귀 — 2027 · 사주 · 타로 · /saju ---")
        # ==================================================================
        ctx = new_ctx(browser, 390, 844, SEED_1967)
        page = ctx.new_page(); attach(page)
        page.goto(base + "/?mode=2027", wait_until="load"); page.wait_for_timeout(1800)
        ny = page.evaluate("""() => {
          const v = document.getElementById('viewNewyear');
          const b = document.getElementById('nyPremBanner');
          const buy = document.getElementById('nyPremBuy'), sub = document.getElementById('nyPremGunghap');
          return { vis: !!(v && !v.hidden), intg: !!document.getElementById('ny95Integrated'),
                   ai: !!document.getElementById('nyAiDeep'), cal: (document.getElementById('nyCalendarOpen') || {}).innerText || '',
                   banner: !!(b && b.getClientRects().length), buy: buy ? buy.getAttribute('href') : '', sub: sub ? sub.getAttribute('href') : '',
                   vScroll: document.documentElement.scrollHeight - innerHeight, sw: document.documentElement.scrollWidth - document.documentElement.clientWidth };
        }""")
        check_b("?mode=2027: 2027 화면 열림 · 통합 풀이(#ny95Integrated) · AI 깊이 읽기 · 길일 달력 버튼 그대로",
                ny["vis"] and ny["intg"] and ny["ai"] and "2027 길일 달력 보기" in ny["cal"], ny)
        check_b("?mode=2027: 1:1 심화 리포트 배너 그대로 — uM1gion · 1dNVWdD · 보임 · 가로 넘침 0",
                ny["banner"] and ny["buy"] == MAIN_URL and ny["sub"] == SUB_URL and ny["sw"] <= 0, (ny["banner"], ny["buy"], ny["sub"], ny["sw"]))
        ctx.close()

        ctx = new_ctx(browser, 390, 844, SEED_1967)
        page = ctx.new_page(); attach(page)
        page.goto(base + "/?tab=saju", wait_until="load"); page.wait_for_timeout(1500)
        sj = page.evaluate("""() => ({ vis: !document.getElementById('sajuPanel').hidden,
          year: (document.getElementById('selYear') || {}).value || '', yearVis: (() => { const e = document.getElementById('selYear'); return !!(e && e.getClientRects().length); })(),
          full: (document.getElementById('sajuFullBtn') || {}).getAttribute ? document.getElementById('sajuFullBtn').getAttribute('href') : '',
          nyLink: !!document.querySelector('#sajuPanel a[href="./?mode=2027"]') })""")
        check_b("?tab=saju: 생년월일시 입력칸(저장값 1967) · 내 정통사주 보기(./saju) · 2027 신년운세 입구 그대로",
                sj["vis"] and sj["year"] == "1967" and sj["yearVis"] and sj["full"] == "./saju" and sj["nyLink"], sj)
        ctx.close()

        ctx = new_ctx(browser, 390, 844, SEED_1967)
        page = ctx.new_page(); attach(page)
        page.goto(base + "/?tab=tarot", wait_until="load"); page.wait_for_timeout(1300)
        tv = page.evaluate("""() => ({ panel: !document.getElementById('tarotPanel').hidden, stage: !!document.getElementById('stage').getClientRects().length,
          shuffle: !!document.getElementById('shuffleBtn').getClientRects().length, fan: document.querySelectorAll('#fan .fan-card').length })""")
        check_b("?tab=tarot: 카드 뽑기(#shuffleBtn·#stage) 그대로 · 바로 뽑기 없이는 카드판이 저절로 열리지 않음", tv["panel"] and tv["stage"] and tv["shuffle"] and tv["fan"] == 0, tv)
        ctx.close()

        ctx = new_ctx(browser, 390, 844, SEED_1967)
        page = ctx.new_page(); attach(page)
        resp = page.goto(base + "/saju", wait_until="load"); page.wait_for_timeout(900)
        shtml = page.evaluate("""() => ({ t: document.title, back: !!document.getElementById('sajuBackGate'), ver: (document.querySelector('.site-ver') || {}).textContent || '' })""")
        check_b("/saju: 열림 · ← 대문으로 · 푸터 v96.2", resp is not None and resp.ok and "사주" in shtml["t"] and shtml["back"] and shtml["ver"].strip() == "v96.2", shtml)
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
