#!/usr/bin/env python3
"""v96.1 검증 — 사주·타로 50:50 균형 개편 (첫 화면 대문 + 새해 OG 미세 보완).

최성민 님 피드백: "화면이 타로만 너무 부각되는거 아닌가??"
선택 카드 확정: 사주+타로 나란히 두 버튼 (추천) · 달빛 한지 분위기 유지, 상단 카피·중앙 그림·버튼을 사주와 타로 반반으로.

  1) 정적 — sw.js `saju-web-v96.4` · 푸터 v96.3(index/saju) · README v96.1 절 · 롤백 기준(8230dd7·e8121ee) ·
     OG(og-2027.png 1200×630 · ≤600KB · alt 에 사주 오행 명반)
  2) 정적 — 대문 마크업: 한 줄 카피 '사주의 큰 흐름과 타로의 오늘 한마디' · 왼쪽 사주 오행 명반(.g-saju-mark 인라인 SVG:
     목·화·토·금·수 + 사주) + 오른쪽 타로 카드 팬(cards/back.jpg 3장) · 두 버튼(.g-cta 2열: #gateSaju → ?tab=saju /
     #gateQuickDraw) · 안심 한 줄 #gatePrivacy · 2027 배너 #gateNy · 질문 카드 · 타일 3장 · 정통 사주 · 복채
  3) 정적 — CSS: 밤하늘 배경 유지 · .g-hero__duo 2열 · .g-cta 2열 · 두 버튼 같은 최소 높이 · 사주=연옥빛/타로=금빛 그라디언트
  4) Playwright 390×844·390×740·375×740·360×740·768×1024 — 세로 스크롤 0 · 가로 넘침 0 · 글씨 잘림 0 ·
     명반·카드 팬이 좌우 대칭(반반)이고 크기가 비슷함 · 두 버튼 폭·높이·위치가 같고 첫 화면 안 · 안심 한 줄·타일·푸터 모두 첫 화면 안
  5) Playwright 390×844 — #gateSaju 클릭 → ?tab=saju 사주 화면(저장값 있으면 '저장된 내 정보 · 양력 1967년 3월 8일 11시 · 남성',
     없으면 입력 폼) · #gateQuickDraw 클릭 → ?tab=tarot 카드 3장 결과 → 핵심 요약(#quickSum)·오늘 해볼 일 3개·복사 버튼(기존 v96 회귀)
  6) 회귀 — ?mode=2027 통합 풀이·1:1 배너(uM1gion/1dNVWdD) · /saju(← 대문으로 · 푸터 v96.3) · ?tab=tarot 카드판 · 콘솔/페이지 오류 0

실행:
    python3 test/verify_v96_1.py [--shots /workspace/tmpwork/v96_1/shots]
                                [--mobile-shot /workspace/downloads/sadtreesaju_v96_1_mobile_home.png]
                                [--og-preview /workspace/downloads/sadtreesaju_v96_1_og_preview.png]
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
COPY = "사주의 큰 흐름과 타로의 오늘 한마디"
OLD_COPY = "마음이 가는 카드 세 장"

# ---------------------------------------------------------------------------
# 0. 정적 — 버전 · 서비스 워커 · 푸터 · README · 롤백 기준
# ---------------------------------------------------------------------------
print("--- 0. 정적 — sw v96.1 · 프리캐시 · 푸터 · README · 롤백 ---")
check("sw.js CACHE_NAME = 'saju-web-v96.4'", "const CACHE_NAME = 'saju-web-v96.4';" in sw, sw[:260])
check("sw.js 머리말에 v96.1 설명", "v96.1 —" in sw, "")
pre = sw[sw.find("PRECACHE_URLS"): sw.find("];", sw.find("PRECACHE_URLS"))]
for f in ["./img/gate-v96-sky.webp", "./style.css", "./cards/back.jpg", "./assets/premium-2027-cover.webp", "./newyear2027.js"]:
    check(f"sw.js 프리캐시 유지: {f}", f"'{f}'" in pre, "")
check("index.html 푸터 v96.3", '<span class="site-ver">v96.4</span>' in idx, "")
check("saju.html 푸터 v96.3", re.search(r'<footer class="footer">.*?v96\.4', saju_html, re.S) is not None, "")
check("README v96.1 절 · saju-web-v96.4", "**v96.1 — 사주·타로 50:50 균형 개편" in readme and "saju-web-v96.4" in readme, "")
check("롤백 기준 표기: v96 = 8230dd7 · v95.2 = e8121ee", "8230dd7" in readme and "e8121ee" in readme and "v96.1" in readme, "")
check("README 에 v96 절도 그대로", "**v96 — 달빛 한지(밤하늘) 첫 화면" in readme, "")

print("--- 0b. 정적 — OG 메타 · 이미지 ---")
m = re.search(r'<meta property="og:image" content="([^"]+)">', idx)
check("og:image = og-2027.png", m is not None and m.group(1) == OG_URL, m.group(1) if m else None)
m = re.search(r'<meta name="twitter:image" content="([^"]+)">', idx)
check("twitter:image = og-2027.png · summary_large_image", m is not None and m.group(1) == OG_URL and 'name="twitter:card" content="summary_large_image"' in idx, "")
check("og:image:alt · twitter:image:alt 에 사주 오행 명반 포함", idx.count('content="달빛 밤하늘과 타로 카드 세 장, 사주 오행 명반 — 2027 정미년 내 마음의 새해 흐름, 마음을 읽는 사주타로"') == 2, "")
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
check("img/gate-v96-sky.webp 그대로(밤하늘 분위기 유지)", SKY.exists() and SKY.read_bytes()[:4] == b"RIFF", str(SKY))

# ---------------------------------------------------------------------------
# 1. 정적 — 대문 v96.1 마크업
# ---------------------------------------------------------------------------
print("--- 1. 정적 — 대문 사주·타로 50:50 마크업 · 기존 훅 보존 ---")
gs = idx.find('<section class="view" id="viewGate"')
ge = idx.find('<section class="view" id="viewRead"', gs)
gate = idx[gs:ge]

check("한 줄 카피: '사주의 큰 흐름과 타로의 오늘 한마디' (사주·타로 둘 다 강조)",
      '<h2 class="g-hero__copy"><em>사주</em>의 큰 흐름과<br><em>타로</em>의 오늘 한마디</h2>' in gate, "")
check("타로 편중 옛 카피('마음이 가는 카드 세 장…')는 대문에서 사라짐",
      "마음이 가는 카드" not in gate and "오늘의 답</em>이 보여요" not in gate, "")
check("중앙 비주얼 2열(.g-hero__duo) 안에 왼쪽 사주 명반(.g-saju-mark) + 오른쪽 타로 팬(.g-hero__fan)",
      'class="g-hero__duo"' in gate and gate.find('class="g-saju-mark"') < gate.find('class="g-hero__fan"') > 0, "")
duo_s = gate.find('<div class="g-hero__duo">')
duo_e = gate.find('<div class="g-cta"', duo_s)
duo = gate[duo_s:duo_e]
check("사주 명반: 인라인 SVG · 한지빛 원판 그라디언트(#gmDisc) · 오행 다섯 글자 목·화·토·금·수 · 가운데 '사주'",
      '<svg viewBox="0 0 100 100"' in duo and 'id="gmDisc"' in duo
      and all(x in duo for x in [">목</text>", ">화</text>", ">토</text>", ">금</text>", ">수</text>", ">사주</text>"]), "")
check("타로 카드 팬: cards/back.jpg 3장 (그대로)", duo.count('src="cards/back.jpg"') == 3, duo.count('src="cards/back.jpg"'))
check("두 메인 버튼(.g-cta) 나란히(v96.3) — 왼쪽 #gateSaju '📜 내 사주보기' → ?tab=saju · 아랫줄 '생년월일시 입력'",
      'class="g-cta"' in gate and 'id="gateSaju" href="?tab=saju"' in gate and "📜</span>내 사주보기" in gate and "생년월일시 입력" in gate, "")
check("오른쪽 #gateTarot '✦ 내 타로보기' · '질문·카드 3장 뽑기' → ?tab=tarot (카드 뽑기 화면으로)",
      'id="gateTarot" href="?tab=tarot"' in gate and "✦</span>내 타로보기" in gate and "질문·카드 3장 뽑기" in gate, "")
cta_s = gate.find('<div class="g-cta"')
cta = gate[cta_s:gate.find('</div>', gate.find('id="gateTarot"'))]
check("두 버튼 모두 같은 클래스 .g-cta__btn (한쪽만 다른 모양이 아님)", cta.count('class="g-cta__btn g-cta__btn--') == 2, cta[:200])
check("#gateSaju · #gateTarot 둘 다 링크(a) · 바로 아래 함께보기 버튼 #gateAll '★ 인기 내 사주·타로 함께보기 →' (?tab=all · v96.3)",
      '<a class="g-cta__btn g-cta__btn--saju" id="gateSaju" href="?tab=saju">' in gate
      and '<a class="g-cta__btn g-cta__btn--tarot" id="gateTarot" href="?tab=tarot">' in gate
      and 'id="gateAll" href="?tab=all"' in gate and 'class="g-all__badge"' in gate and "인기" in gate and "내 사주·타로 함께보기" in gate and "→" in gate, "")
check("안심 한 줄 #gatePrivacy 문구 그대로 · 접힘 #gatePrivDetails AI 전달 안내 그대로",
      'id="gatePrivacy"' in gate and PRIVACY in gate and 'id="gatePrivDetails"' in gate
      and "이 기기(브라우저 저장소)에만 저장돼요" in gate and "AI(Gemini)에 전달되고, 저희 서버에는 저장하지 않아요" in gate, "")
check("안심 접힘 안 배지(광고 없음·가입 없음·무료)와 예시 문장 유지",
      all(x in gate for x in ["<li>광고 없음</li>", "<li>가입 없음</li>", "<li>무료</li>", "오늘의 기운, 차분하게 읽고 움직이는 날"]), "")
check("2027 정미년 강조 배너 #gateNy(v96.3) · 대문에 .g-ny 는 하나 · 붉은 양 일러스트 + 丁未年 배지 + 보기 버튼",
      gate.count('id="gateNy"') == 1 and gate.count('class="g-ny"') == 1
      and "2027 丁未年 · 붉은 양의 해" in gate and "2027년 나의 신년운세 · 1년 흐름" in gate
      and "재물·연애·건강·월별 흐름 · 1:1 심화 리포트 안내" in gate
      and "img/jungmi-sheep-2027.webp" in gate and ">보기</span>" in gate, "")
check("질문 카드 훅 보존: #gateAskTitle · #gateAskInput · #gateAskGuide · #gateHistBtn · #gateToast",
      all(x in gate for x in ['id="gateAskTitle"', "무엇이든 물어보기", 'id="gateAskInput"', 'placeholder="예: 지금 하는 일을 계속해도 될까요?"',
                             'id="gateAskGuide"', '질문을 적고 아래 3개 중 하나를 눌러 주세요.', 'id="gateHistBtn"', 'id="gateToast"']), "")
check("주제 칩 3 + 더보기 8 + 다른 고민/2인 궁합 버튼 그대로", gate.count('class="g-chip"') == 11 and 'id="gateMoreBtn"' in gate and 'id="gateGhBtn"' in gate, gate.count('class="g-chip"'))
check("v96.3: 하단 3타일(#gateCardSaju/Tarot/All) 없음 · 중복 '광고·가입 없이' 없음",
      all(x not in gate for x in ['id="gateCardSaju"', 'id="gateCardTarot"', 'id="gateCardAll"', 'id="gateCards"', "광고·가입 없이", "g-hero__promise"]) and "g-cards" not in idx and ".g-card{" not in idx, "")
check("맨 아래: 결과는 참고용이에요 · 📜 정통 사주(./saju) · 💛 복채 1,000원 놓기(DwG7WiV)",
      "결과는 참고용이에요" in gate and '<a class="g-saju" href="./saju">' in gate and DONATE_URL in gate and "복채 1,000원 놓기" in gate, "")
check("대문에 생년월일 입력·카드 뽑기(#shuffleBtn)·음악 버튼 없음", "connectCard" not in gate and 'id="shuffleBtn"' not in gate and 'data-bgm-slot' not in gate, "")
check("JS(v96.3): #gateSaju → goTab(saju) · #gateTarot → goTab(tarot) · #gateAll → goTab(all) · 바로 자동 뽑기 없음",
      'if(gateSajuBtn) gateSajuBtn.addEventListener("click", function(e){ e.preventDefault(); goTab("saju"); });' in idx
      and 'if(gateTarotBtn) gateTarotBtn.addEventListener("click", function(e){ e.preventDefault(); goTab("tarot"); });' in idx
      and 'if(gateAllBtn) gateAllBtn.addEventListener("click", function(e){ e.preventDefault(); goTab("all"); });' in idx
      and "gateQuickDrawNow" not in idx, "")

print("--- 1b. 정적 — v96.1 CSS ---")
check("CSS: 밤하늘 배경 url(img/gate-v96-sky.webp) 유지 · .g-hero__duo 2열 grid",
      'url("img/gate-v96-sky.webp")' in idx and re.search(r"\.g-hero__duo\{[^}]*display:grid;grid-template-columns:1fr 1fr", idx) is not None, "")
check("CSS: .g-saju-mark 크기 · .g-hero__fan 카드 위치(왼쪽 카드·가운데 카드·오른쪽 카드)",
      ".g-saju-mark{" in idx and ".g-hero__fan{" in idx and ".g-hero__fan img:nth-child(1)" in idx and ".g-hero__fan img:nth-child(3)" in idx, "")
check("CSS: .g-cta 2열 grid(같은 폭) · .g-cta__btn 최소 높이 44px 이상 · 같은 글자 크기·테두리",
      re.search(r"\.g-cta\{[^}]*display:grid;grid-template-columns:1fr 1fr", idx) is not None
      and re.search(r"\.g-cta__btn\{[^}]*min-height:(4[4-9]|5\d)px", idx) is not None, "")
check("CSS: 사주 버튼=연옥빛 한지 그라디언트 / 타로 버튼=금빛 그라디언트 (둘 다 linear-gradient)",
      ".g-cta__btn--saju{" in idx and "background:linear-gradient" in idx.split(".g-cta__btn--saju{")[1][:260]
      and ".g-cta__btn--tarot{background:linear-gradient" in idx, "")
check("CSS(v96.3): 안심 한 줄 .g-privacy · 펼침 .g-priv__body · 정미년 강조 배너 #gateNy · 얇은 한 줄 .g-all (타일 .g-cards 없음)",
      ".g-privacy{" in idx and ".g-priv__body{" in idx and ".g-ny#gateNy{display:grid;" in idx
      and ".g-all{" in idx and ".g-ny#gateNy .g-ny__art{" in idx and ".g-cards" not in idx, "")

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
             w: Math.round(r.width), h: Math.round(r.height), cx: Math.round((r.left + r.right) / 2), cy: Math.round((r.top + r.bottom) / 2) }; };
  const clipped = [];
  if (gs) gs.querySelectorAll('.g-askcard__title,.g-askcard__sub,.g-askcard__guide,.g-chip,.g-more-btn,.g-card__t,.g-card__d,.g-ny__t,.g-hero__promise,.g-hero__copy,.g-h1,.g-hist,.g-cta__t,.g-cta__s,.g-privacy').forEach(el => {
    if (!vis(el)) return;
    if (el.scrollWidth > el.clientWidth + 1) clipped.push((el.className || '') + ':' + (el.textContent || '').trim().slice(0, 16));
    const pr = el.getBoundingClientRect();
    if (pr.right > innerWidth + 0.5 || pr.left < -0.5) clipped.push('OUT:' + el.className);
  });
  const fanImgs = [...document.querySelectorAll('#viewGate .g-hero__fan img')];
  const sb = document.getElementById('gateSaju'), qb = document.getElementById('gateTarot');
  const ab = document.getElementById('gateAll');
  const cs = (e) => e ? getComputedStyle(e) : null;
  const gsr = gs ? gs.getBoundingClientRect() : null;
  const nrm = (s) => String(s || '').replace(/\s+/g, ' ').trim();
  return {
    gate: !document.getElementById('viewGate').hidden,
    vScroll: Math.max(de.scrollHeight, document.body.scrollHeight) - innerHeight,
    hScroll: de.scrollWidth - de.clientWidth, clipped,
    h1: (document.querySelector('.g-h1') || {}).textContent || '',
    eyebrow: (document.querySelector('.g-eyebrow') || {}).textContent || '',
    copy: nrm((document.querySelector('.g-hero__copy') || {}).innerText),
    copyRect: rc('.g-hero__copy'),
    prom: rc('.g-hero__promise'),
    promText: nrm((document.querySelector('.g-hero__promise') || {}).textContent),
    screen: gsr ? { l: Math.round(gsr.left), r: Math.round(gsr.right), cx: Math.round((gsr.left + gsr.right) / 2) } : null,
    mark: rc('.g-saju-mark'), fanBox: rc('.g-hero__fan'),
    markSvg: (() => { const s = document.querySelector('.g-saju-mark svg'); if (!s) return null; const b = s.getBoundingClientRect();
      return { w: Math.round(b.width), h: Math.round(b.height) }; })(),
    fan: fanImgs.map(i => ({ src: i.getAttribute('src'), ok: i.complete, nw: i.naturalWidth, nh: i.naturalHeight })),
    saju: rc('#gateSaju'), draw: rc('#gateTarot'), all: rc('#gateAll'),
    allText: ab ? nrm(ab.innerText) : '',
    sajuTag: sb ? sb.tagName : '', sajuHref: sb ? sb.getAttribute('href') : '',
    sajuText: sb ? nrm(sb.innerText) : '', drawTag: qb ? qb.tagName : '', drawHref: qb ? qb.getAttribute('href') : '', drawText: qb ? nrm(qb.innerText) : '',
    sajuBg: cs(sb) ? cs(sb).backgroundImage : '', drawBg: cs(qb) ? cs(qb).backgroundImage : '',
    sajuColor: cs(sb) ? cs(sb).color : '', drawColor: cs(qb) ? cs(qb).color : '',
    sajuFont: cs(sb) ? cs(sb).fontSize : '', drawFont: cs(qb) ? cs(qb).fontSize : '',
    sajuRadius: cs(sb) ? cs(sb).borderRadius : '', drawRadius: cs(qb) ? cs(qb).borderRadius : '',
    priv: rc('#gatePrivacy'), privText: nrm((document.getElementById('gatePrivacy') || {}).innerText),
    ny: rc('#gateNy'), nyText: nrm((document.getElementById('gateNy') || {}).innerText),
    ask: rc('.g-askcard'), cards: rc('.g-cards'), foot: rc('.g-foot'),
    cardCount: document.querySelectorAll('#viewGate .g-card').length,
    chipCount: document.querySelectorAll('#viewGate .g-chips:not(.g-chips--more) .g-chip').length,
    detailsOpen: document.getElementById('gatePrivDetails') ? document.getElementById('gatePrivDetails').open : null,
    detailsText: nrm((document.getElementById('gatePrivDetails') || {}).textContent),
    bg: getComputedStyle(document.querySelector('.gate-screen')).backgroundImage,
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
  gender: (document.getElementById('selGender') || {}).value || '',
  yearVis: (() => { const e = document.getElementById('selYear'); return !!(e && e.getClientRects().length); })(),
  hasResult: !!document.querySelector('#sajuResult .saju-badge:not([hidden]), #sajuResult .sj-basis, #sajuResult .saju-one-line, #sajuAskZone:not([hidden])'),
  resVis: (() => { const e = document.getElementById('sajuResult'); return !!(e && e.getClientRects().length); })(),
  resText: (document.getElementById('sajuResult').innerText || '').slice(0, 300),
})"""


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
    ap.add_argument("--shots", default=os.environ.get("V961_SHOTS", ""))
    ap.add_argument("--mobile-shot", default=os.environ.get("V961_MOBILE_SHOT", ""))
    ap.add_argument("--og-preview", default=os.environ.get("V961_OG_PREVIEW", ""))
    args = ap.parse_args()
    shots = args.shots
    if shots:
        os.makedirs(shots, exist_ok=True)
    if args.og_preview:
        os.makedirs(os.path.dirname(args.og_preview), exist_ok=True)
        try:
            from PIL import Image
            Image.open(str(OG)).resize((600, 315)).save(args.og_preview)
        except Exception:
            import shutil
            shutil.copyfile(str(OG), args.og_preview)
        check(f"OG 미리보기 저장: {args.og_preview}", os.path.exists(args.og_preview), "")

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
        print("--- 3-A. 390×844 — 대문 v96.1 (사주·타로 50:50) ---")
        # ==================================================================
        ctx = new_ctx(browser, 390, 844, SEED_1967)
        ctx.grant_permissions(["clipboard-read", "clipboard-write"], origin=base)
        page = ctx.new_page(); attach(page)
        page.goto(base + "/", wait_until="load"); page.wait_for_timeout(1400)
        g = page.evaluate(GATE_INFO)
        check_b("390: 대문 열림 · 세로 스크롤 0 · 가로 넘침 0 · 글씨 잘림 0",
                g["gate"] and g["vScroll"] <= 0 and g["hScroll"] <= 0 and not g["clipped"], (g["gate"], g["vScroll"], g["hScroll"], g["clipped"]))
        check_b("390: 밤하늘 배경 img/gate-v96-sky.webp 유지 · 제목 '마음을 읽는 사주타로'", "gate-v96-sky.webp" in g["bg"] and g["h1"] == "마음을 읽는 사주타로", g["bg"][:80])
        check_b("390: 한 줄 카피 '사주의 큰 흐름과 타로의 오늘 한마디'", g["copy"] == COPY, g["copy"])
        check_b("390: 왼쪽 사주 명반 원형 배지 보임(78px 안팎) · 가운데 '사주'",
                g["mark"] is not None and 60 <= g["mark"]["h"] <= 110 and g["mark"]["w"] == g["mark"]["h"] and g["markSvg"] is not None, (g["mark"], g["markSvg"]))
        check_b("390: 오른쪽 타로 카드 팬 3장 실제 로드(cards/back.jpg 400×571)",
                len(g["fan"]) == 3 and all(f["src"] == "cards/back.jpg" and f["ok"] and f["nw"] == 400 and f["nh"] == 571 for f in g["fan"]), g["fan"])
        mid = (g["mark"]["cx"] + g["fanBox"]["cx"]) / 2
        check_b("390: 명반(왼쪽)과 카드 팬(오른쪽)이 좌우 반반 대칭(가운데서 5px 안) · 카드 팬이 명반보다 오른쪽",
                abs(mid - g["screen"]["cx"]) <= 5 and g["mark"]["r"] < g["fanBox"]["l"] + 4 and g["mark"]["r"] <= g["screen"]["cx"] < g["fanBox"]["cx"], (mid, g["screen"], g["mark"], g["fanBox"]))
        check_b("390: 명반과 카드 팬 크기가 비슷함(명반 높이 ≥ 카드 팬 높이의 80%) — 한쪽만 커 보이지 않음",
                g["mark"]["h"] >= 0.8 * g["fanBox"]["h"], (g["mark"]["h"], g["fanBox"]["h"]))
        s, d = g["saju"], g["draw"]
        check_b("390: 두 메인 버튼 나란히(같은 줄) · 폭 2px 안 · 높이 2px 안 · 같은 모서리·글자 크기",
                s is not None and d is not None and abs(s["w"] - d["w"]) <= 2 and abs(s["h"] - d["h"]) <= 2 and abs(s["t"] - d["t"]) <= 1
                and s["r"] < d["l"] and g["sajuRadius"] == g["drawRadius"] and g["sajuFont"] == g["drawFont"], (s, d, g["sajuFont"], g["drawFont"]))
        check_b("390: 왼쪽 버튼(a#gateSaju) '📜 내 사주보기 · 생년월일시 입력' → href ?tab=saju",
                g["sajuTag"] == "A" and g["sajuHref"] == "?tab=saju" and "내 사주보기" in g["sajuText"] and "생년월일시 입력" in g["sajuText"], (g["sajuTag"], g["sajuHref"], g["sajuText"]))
        check_b("390: 오른쪽 버튼(a#gateTarot) '✦ 내 타로보기 · 질문·카드 3장 뽑기' → href ?tab=tarot",
                g["drawTag"] == "A" and g["drawHref"] == "?tab=tarot" and "내 타로보기" in g["drawText"] and "질문·카드 3장 뽑기" in g["drawText"], (g["drawTag"], g["drawHref"], g["drawText"]))
        check_b("390: 두 버튼 바로 아래 함께보기 버튼 #gateAll '★ 인기 내 사주·타로 함께보기 →' · 두 버튼보다 아래 · 높이 44~54px",
                g["all"] is not None and g["all"]["t"] > d["b"] and 44 <= g["all"]["h"] <= 54
                and "★" in g["allText"] and "인기" in g["allText"] and "내 사주·타로 함께보기" in g["allText"] and "→" in g["allText"], (g["all"], g["allText"]))
        check_b("390: 두 버튼 모두 그라디언트로 채워진 같은 무게(사주=연옥빛 · 타로=금빛) · 높이 44px+",
                "linear-gradient" in g["sajuBg"] and "linear-gradient" in g["drawBg"] and s["h"] >= 44 and d["h"] >= 44 and g["sajuBg"] != g["drawBg"], (g["sajuBg"][:60], g["drawBg"][:60]))
        check_b("390: 두 버튼 모두 첫 화면 안(위 0 이상 · 아래 ≤ 844)",
                s["t"] >= 0 and s["b"] <= 844 and d["t"] >= 0 and d["b"] <= 844, (s, d))
        check_b("390: 안심 한 줄(#gatePrivacy) 첫 화면 안 · 문구 그대로",
                g["priv"] is not None and g["priv"]["b"] <= 844 and PRIVACY in g["privText"], (g["priv"], g["privText"]))
        check_b("390: 2027 정미년 강조 배너 — '2027 丁未年 · 붉은 양의 해' · '2027년 나의 신년운세 · 1년 흐름' · 높이 88~118px · 첫 화면 위쪽",
                g["ny"] is not None and 88 <= g["ny"]["h"] <= 118 and g["ny"]["b"] < 190
                and "2027 丁未年" in g["nyText"] and "붉은 양의 해" in g["nyText"] and "2027년 나의 신년운세" in g["nyText"]
                and "1년 흐름" in g["nyText"] and "심화 리포트 안내" in g["nyText"] and "보기" in g["nyText"], (g["ny"], g["nyText"]))
        check_b("390: 질문 카드·밑의 3칸 타일 없음(0개)·주제 칩 3개·푸터 모두 첫 화면 안",
                g["cardCount"] == 0 and g["cards"] is None and g["chipCount"] == 3 and g["ask"] and g["foot"] and g["foot"]["b"] <= 844,
                (g["cardCount"], g["chipCount"], g["cards"], g["foot"]))
        check_b("390: 두 버튼·함께보기 한 줄·안심 한 줄 모두 첫 화면 안",
                s["t"] >= 0 and s["b"] <= 844 and d["b"] <= 844 and g["all"] is not None and g["all"]["b"] <= 844 and g["priv"] is not None and g["priv"]["b"] <= 844, (s, d, g["all"], g["priv"]))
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
        page.locator("#gatePrivDetails summary").click(); page.wait_for_timeout(200)
        ctx.close()

        # ==================================================================
        print("--- 3-B. 390×844 — 왼쪽 '내 사주 바로 보기' → ?tab=saju (저장값) ---")
        # ==================================================================
        ctx = new_ctx(browser, 390, 844, SEED_1967)
        page = ctx.new_page(); attach(page)
        page.goto(base + "/", wait_until="load"); page.wait_for_timeout(1200)
        page.locator("#gateSaju").click()
        page.wait_for_url("**/?tab=saju", timeout=9000); page.wait_for_timeout(1500)
        sj = page.evaluate(SAJU_PANEL_INFO)
        check_b("#gateSaju 클릭 → ?tab=saju 사주 화면 열림(대문 닫힘)", "?tab=saju" in sj["url"] and sj["sajuHidden"] is False and sj["gateHidden"] is True, (sj["url"], sj["sajuHidden"]))
        check_b("저장된 생년월일시가 있으면 '저장된 내 정보 · 양력 1967년 3월 8일 11시 · 남성' + 입력칸에 1967·3·8·11 그대로",
                "저장된 내 정보" in sj["title"] and "1967년 3월 8일 11시" in sj["title"] and (sj["year"], sj["month"], sj["day"], sj["hour"]) == ("1967", "3", "8", "11"), (sj["title"], sj["year"], sj["month"], sj["day"], sj["hour"]))
        check_b("사주 화면 아래에 사주 결과(일간·오행 등)가 바로 보여 탭 한 번으로 사주를 읽을 수 있음",
                sj["hasResult"] and sj["resVis"] and (sj["resText"].find("일간") >= 0 or sj["resText"].find("기운") >= 0), sj["resText"][:120])
        if shots:
            page.screenshot(path=os.path.join(shots, "mobile_390x844_gate_saju.png"), full_page=False)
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
        print("--- 3-C. 390×844 — '내 타로보기' → 카드 뽑기 화면 → 카드 뽑기 → 결과(핵심 요약·오늘 해볼 일·복사) ---")
        # ==================================================================
        ctx = new_ctx(browser, 390, 844, SEED_1967)
        ctx.grant_permissions(["clipboard-read", "clipboard-write"], origin=base)
        page = ctx.new_page(); attach(page)
        page.goto(base + "/", wait_until="load"); page.wait_for_timeout(1200)
        page.locator("#gateTarot").click()
        page.wait_for_timeout(500)
        dr = page.evaluate("""() => ({ view: location.search, panel: !document.getElementById('tarotPanel').hidden,
          stage: !!document.getElementById('stage').getClientRects().length, shuffle: !!document.getElementById('shuffleBtn').getClientRects().length,
          fan: document.querySelectorAll('#fan .fan-card').length, resultHidden: document.getElementById('result').hidden,
          qVis: !!document.getElementById('qInput').getClientRects().length })""")
        check_b("#gateTarot 클릭 → ?tab=tarot 카드 뽑기 화면(질문칸·카드 뽑기 버튼) · 바로 뽑지 않음(카드 0장·결과 숨김)",
                dr["view"] == "?tab=tarot" and dr["panel"] and dr["stage"] and dr["shuffle"] and dr["qVis"]
                and dr["fan"] == 0 and dr["resultHidden"] is True, dr)
        page.wait_for_timeout(1500)
        dr2 = page.evaluate("() => ({ fan: document.querySelectorAll('#fan .fan-card').length, resultHidden: document.getElementById('result').hidden })")
        check_b("1.5초 지나도 저절로 뽑지 않음 — 카드 0장 · 결과 숨김 그대로", dr2["fan"] == 0 and dr2["resultHidden"] is True, dr2)
        page.locator("#shuffleBtn").click()
        page.wait_for_selector("#fan .fan-card", timeout=8000)
        page.wait_for_timeout(400)
        page.locator("#autoDrawBtn").click()
        page.wait_for_selector("#result:not([hidden]) .rstage", timeout=9500)
        page.wait_for_timeout(2600)
        r = page.evaluate(RESULT_INFO)
        check_b("카드 뽑기 → 자동 뽑기: ?tab=tarot · 카드 3장 결과", r["view"] == "?tab=tarot" and not r["resultHidden"] and r["cards"] == 3, (r["view"], r["cards"]))
        check_b("결과: 한 줄 결론 · 핵심 요약(#quickSum)이 AI 첫 문단으로 채워짐(is-ai)",
                "조건을 먼저 확인할 때예요" in r["verdict"] and r["qsumAi"] and r["qsum"].startswith(AI_LEAD[:30]), (r["verdict"][:40], r["qsum"][:60]))
        check_b("결과: ✔ 오늘 해볼 일 3개(체크박스 3개) · 복사 버튼 2개('결과 링크 복사'·'풀이 텍스트 복사') 그대로",
                len(r["todos"]) == 3 and r["todoChecks"] == 3 and len(r["copyBtns"]) == 2 and "결과 링크 복사" in r["copyBtns"][0] and "풀이 텍스트 복사" in r["copyBtns"][1], (r["todos"], r["copyBtns"]))
        check_b("결과 화면 가로 넘침 0", r["sw"] <= r["cw"], (r["sw"], r["cw"]))
        page.locator("[data-copy-link]").click(); page.wait_for_timeout(450)
        clip = page.evaluate("() => navigator.clipboard.readText()")
        check_b("결과 링크 복사 → 클립보드에 https://sadtreesaju.vercel.app/?tab=tarot", "https://sadtreesaju.vercel.app/?tab=tarot" in clip, repr(clip[:80]))
        if shots:
            page.screenshot(path=os.path.join(shots, "mobile_390x844_result.png"))
        ctx.close()

        # 다크 모드 — 대문 밤하늘 유지 + 두 버튼 그라디언트
        ctx = new_ctx(browser, 390, 844, SEED_1967, dark=True)
        page = ctx.new_page(); attach(page)
        page.goto(base + "/", wait_until="load"); page.wait_for_timeout(1300)
        gd = page.evaluate(GATE_INFO)
        check_b("다크 모드: 대문 밤하늘 배경 그대로 · 두 버튼 모두 그라디언트 · 스크롤 0",
                gd["vScroll"] <= 0 and gd["hScroll"] <= 0 and "gate-v96-sky.webp" in gd["bg"] and "linear-gradient" in gd["sajuBg"] and "linear-gradient" in gd["drawBg"], (gd["vScroll"], gd["bg"][:50]))
        ctx.close()

        # ==================================================================
        print("--- 3-D. 390×740 · 375×740 · 360×740 · 768×1024 — 스크롤 0 · 넘침 0 · 두 버튼 동일 · 반반 대칭 ---")
        # ==================================================================
        for w, h, tag in ((390, 740, "390x740"), (375, 740, "375x740"), (360, 740, "360x740"), (768, 1024, "768x1024")):
            ctx = new_ctx(browser, w, h, SEED_1967)
            page = ctx.new_page(); attach(page)
            page.goto(base + "/", wait_until="load"); page.wait_for_timeout(1100)
            gg = page.evaluate(GATE_INFO)
            s, d = gg["saju"], gg["draw"]
            same = (s is not None and d is not None and abs(s["w"] - d["w"]) <= 2 and abs(s["h"] - d["h"]) <= 2 and abs(s["t"] - d["t"]) <= 1)
            mid = (gg["mark"]["cx"] + gg["fanBox"]["cx"]) / 2 if (gg["mark"] and gg["fanBox"]) else -99
            ok = (gg["gate"] and gg["vScroll"] <= 0 and gg["hScroll"] <= 0 and not gg["clipped"] and gg["copy"] == COPY
                  and gg["mark"] is not None and gg["fanBox"] is not None and abs(mid - gg["screen"]["cx"]) <= 5
                  and gg["mark"]["h"] >= 0.8 * gg["fanBox"]["h"] and len(gg["fan"]) == 3 and all(f["ok"] and f["nw"] == 400 for f in gg["fan"])
                  and same and s["b"] <= h and d["b"] <= h and s["h"] >= 44
                  and gg["priv"] is not None and gg["priv"]["b"] <= h and gg["all"] is not None and gg["all"]["b"] <= h
                  and gg["ny"] is not None and 88 <= gg["ny"]["h"] <= 118 and gg["foot"] is not None and gg["foot"]["b"] <= h + 1)
            check_b(f"{tag}: 스크롤 0 · 넘침 0 · 잘림 0 · 명반↔카드팬 반반 대칭 · 두 버튼 같은 폭/높이 · 첫 화면 안",
                    ok, (gg["vScroll"], gg["hScroll"], gg["clipped"], gg["mark"], gg["fanBox"], s, d, gg["foot"]))
            if shots:
                page.screenshot(path=os.path.join(shots, f"gate_{tag}.png"))
            ctx.close()

        # ==================================================================
        print("--- 3-E. 기존 기능 회귀 — 2027 · /saju · ?tab=tarot ---")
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
                   sw: document.documentElement.scrollWidth - document.documentElement.clientWidth };
        }""")
        check_b("?mode=2027: 2027 화면 · 통합 풀이(#ny95Integrated) · AI 깊이 읽기 · 길일 달력 그대로", ny["vis"] and ny["intg"] and ny["ai"] and "2027 길일 달력 보기" in ny["cal"], ny)
        check_b("?mode=2027: 1:1 심화 리포트 배너 그대로 — uM1gion · 1dNVWdD · 가로 넘침 0", ny["banner"] and ny["buy"] == MAIN_URL and ny["sub"] == SUB_URL and ny["sw"] <= 0, (ny["buy"], ny["sub"]))
        ctx.close()

        ctx = new_ctx(browser, 390, 844, SEED_1967)
        page = ctx.new_page(); attach(page)
        resp = page.goto(base + "/saju", wait_until="load"); page.wait_for_timeout(900)
        shtml = page.evaluate("""() => ({ t: document.title, back: !!document.getElementById('sajuBackGate'), ver: (document.querySelector('.site-ver') || {}).textContent || '' })""")
        check_b("/saju: 열림 · ← 대문으로 · 푸터 v96.3", resp is not None and resp.ok and "사주" in shtml["t"] and shtml["back"] and shtml["ver"].strip() == "v96.4", shtml)
        ctx.close()

        ctx = new_ctx(browser, 390, 844, SEED_1967)
        page = ctx.new_page(); attach(page)
        page.goto(base + "/?tab=tarot", wait_until="load"); page.wait_for_timeout(1300)
        tv = page.evaluate("""() => ({ panel: !document.getElementById('tarotPanel').hidden, stage: !!document.getElementById('stage').getClientRects().length,
          shuffle: !!document.getElementById('shuffleBtn').getClientRects().length, fan: document.querySelectorAll('#fan .fan-card').length })""")
        check_b("?tab=tarot: 카드 뽑기(#shuffleBtn·#stage) 그대로 · 바로 뽑기 없이는 카드판이 저절로 열리지 않음", tv["panel"] and tv["stage"] and tv["shuffle"] and tv["fan"] == 0, tv)
        ctx.close()

        # 결과 화면 보존 확인(정적)
        for needle in ["function quickSumHTML(", "function todayListHTML(", "data-copy-link=\"1\"", "data-copy-text=\"1\"", "결과 링크 복사", "풀이 텍스트 복사",
                       "id=\"todayTodo\"", "한눈에 핵심 요약"]:
            check(f"v96 결과 화면 보존: {needle}", needle in idx, "")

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
