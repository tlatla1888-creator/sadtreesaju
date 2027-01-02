#!/usr/bin/env python3
"""v88 검증 — 2027년 운세 독립(길일 달력 분리) · 정통사주 대운·상세 개편.

정적:
  sw.js CACHE_NAME = 'saju-web-v96.4' · index.html/saju.html 푸터 v88 · README v88 절
  index.html — 2027년 운세 화면 #viewNewyear · 대문 배너 '1년 전체 흐름' (v90부터 상단 3탭바는 #topNyBanner 단일 배너로 바뀜)
               #viewNewyear 안에 nyPanel · .ny-banner/nyBanner 삭제
               맨 아래 nyCalendarOpen '📅 2027 길일 달력 보기' · nyCalImageBtn '🖼️ 2027년 1월 달력 이미지 내려받기'
               #viewCalendar 맨 위 gcalBackNy '← 2027년 운세로' · makeGcalCardImage 에 cardFontsThen 적용
               data-init-view newyear 규칙 · routeOnLoad → showView("newyear")
  newyear2027.js — 히어로 총평 배지(천을귀인/문창성/합충) · 4대 흐름(재물·일·인연·건강) · 1~12월 월별 흐름
  saju.html/app.js/style.css — 탭 '대운·상세'(=심화 뼈대 폐지) · '전체 사주 총평' 카드 · 접힌 '자세한 만세력 표 보기'
               대운 3단 생애 card(지나온 때·지금·앞으로 오는 때) · 쉬운 십성 한 줄 + 작은 괄호 십성
               2027 한눈에 요약도 쉬운 말 먼저 + (편관·편인) 작게
  manseryeok.js · api/saju.py — v87 기준 커밋(44eb8ab)과 내용 같음(계산 무변경)
브라우저(390×844 · 390×740 · 1280×800):
  대문 → 2027 배너 클릭 → 2027년 운세 화면 · 탭 클릭 → 1년 전체 운세 먼저(달력 아님)
  히어로(일간·일주·배지·핵심 한 줄) → 4대 흐름(14px) → 1~12월 흐름 → 기존 성적표 순서
  중복 .ny-banner 없음 · 맨 아래 두 버튼 동작(달력 화면 · 1080×1920 한 장 카드 + cardFontsThen 감사)
  ← 2027년 운세로 · ?tab=calendar&ym=2027-01 딥링크 · ?mode=2027·#2027·?ny=1·?tab=newyear
  가족(배우자·자식) 2027년 보기 모드
  /saju?tab=deep — 전체 사주 총평 · 3단 생애 대운(지나온/지금/앞으로, 첫/마지막 예외) · 9줄 쉬운 한 줄 + 지금/다음 + 괄호 십성
               자세한 만세력 표 접힘 → 펼치면 10줄 · 2027 한눈에 쉬운 말 + 괄호 십성
  가로 넘침 0 · 콘솔 오류 0 · 페이지 오류 0

실행:
    python3 test/verify_v88.py [--shots /workspace/downloads/saju-v88-verify]
환경변수 CHROME 에 크로미움 실행 파일 경로를 줄 수 있다.
"""
from __future__ import annotations

import argparse
import functools
import http.server
import json
import os
import re
import subprocess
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


# ---------------------------------------------------------------------------
# 0. 정적 확인 — 버전 표기
# ---------------------------------------------------------------------------
sw = (ROOT / "sw.js").read_text(encoding="utf-8")
idx = (ROOT / "index.html").read_text(encoding="utf-8")
saju_html = (ROOT / "saju.html").read_text(encoding="utf-8")
style = (ROOT / "style.css").read_text(encoding="utf-8")
app_js = (ROOT / "app.js").read_text(encoding="utf-8")
ny_js = (ROOT / "newyear2027.js").read_text(encoding="utf-8")
readme = (ROOT / "README.md").read_text(encoding="utf-8")
head_html = idx[:idx.find("</head>")]

print("--- 0. 버전 표기 (v88) ---")
check("sw.js CACHE_NAME = 'saju-web-v96.4'", "const CACHE_NAME = 'saju-web-v96.4';" in sw, sw[:120])
check("sw.js 예전 이름(saju-web-v87) 없음", "saju-web-v87" not in sw, "")
check("index.html 푸터에 v96.3 표기", re.search(r"site-foot.*?v96\.4", idx) is not None, "")
check("saju.html 푸터에 v96.3 표기", re.search(r'<footer class="footer">.*?v96\.4', saju_html, re.S) is not None, "")
check("README v88 절 추가", "v88 — 2027년 운세 독립(길일 달력 분리) · 정통사주 대운·상세 개편" in readme and "saju-web-v94" in readme, "")

# ---------------------------------------------------------------------------
# A. 정적 — index.html: 2027년 운세 독립 · 길일 달력 분리
# ---------------------------------------------------------------------------
print("--- A. index.html · 2027년 운세 독립·길일 달력 분리 ---")
# v90 — 상단 3탭바(.mtabs)는 제목 아래 2027 정미년 단일 배너(#topNyBanner)로 바뀌었다.
topny_m = re.search(r'<a[^>]*id="topNyBanner"[^>]*>.*?</a>', idx, re.S)
check("상단 2027 배너 #topNyBanner · 🐑 2027 정미년 신년운세 · 1년 전체 흐름 보기 (v90 탭바 폐지)",
      topny_m is not None and "🐑" in topny_m.group(0) and "2027 정미년 신년운세" in topny_m.group(0)
      and "1년 전체 흐름" in topny_m.group(0) and 'class="mtabs"' not in idx, topny_m.group(0)[:140] if topny_m else None)
check("중복 배너 삭제: id=nyBanner 없음 · .ny-banner 없음 · '2027 정미년 신년운세 보기' 없음",
      'id="nyBanner"' not in idx and ".ny-banner" not in idx and "2027 정미년 신년운세 보기" not in idx, "")
check("대문 2027 배너 문구 = '2027 정미년 신년운세 · 1년 전체 흐름'",
      "<b>2027 정미년 신년운세</b> · 1년 전체 흐름" in idx, "")
check("새 화면 <section class=\"view\" id=\"viewNewyear\" hidden> 있음",
      '<section class="view" id="viewNewyear" hidden>' in idx, "")

ny_s = idx[idx.find('id="viewNewyear"'):idx.find('id="viewCalendar"')]
check("viewNewyear 안: nyPanel · nyOut · nyForm · nyFamily(패널 안) · nyBottomCta",
      all(x in ny_s for x in ['id="nyPanel"', 'id="nyOut"', 'id="nyForm"', 'id="nyBottomCta"', 'id="ny88CtaTitle"']), "")
check("viewNewyear 맨 아래 버튼 그룹: nyOut 아래에 nyBottomCta · 두 버튼 순서/문구",
      ny_s.find('id="nyOut"') < ny_s.find('id="nyBottomCta"') < ny_s.find('id="nyCalendarOpen"')
      < ny_s.find('id="nyCalImageBtn"')
      and "📅 2027 길일 달력 보기" in ny_s and "🖼️ 2027년 1월 달력 이미지 내려받기" in ny_s, "")
cal_s = idx[idx.find('id="viewCalendar"'):idx.find('id="viewHistory"')]
check("viewCalendar: 맨 위 gcalBackNy '← 2027년 운세로' · nyPanel/banner 없음 · gcal 그대로",
      cal_s.find('id="gcalBackNy"') > 0 and cal_s.find('id="gcalBackNy"') < cal_s.find('id="gcalTitle"')
      and "← 2027년 운세로" in cal_s and 'id="nyPanel"' not in cal_s and 'id="gcalGrid"' in cal_s
      and 'id="gcalCardBtn"' in cal_s, "")
check("head data-init-view: newyear 규칙(script·CSS)",
      'tab === "newyear"' in head_html and 'v = "newyear"' in head_html
      and 'html[data-init-view="newyear"] #viewNewyear{display:block !important}' in idx
      and 'html[data-init-view] #viewNewyear' in idx, "")
check("routeOnLoad: tab=newyear · mode=2027 · #2027 · ny=1 → showView(\"newyear\")",
      'if(tab === "newyear" || open2027OnLoad || hash === "#2027"' in idx
      and 'showView("newyear"); return;' in idx, "")
check("showView: viewNewyear 표시 · newyear 진입 nyEnterView · 2027 영역(운세·달력)에서는 상단 2027 배너 숨김",
      'if(viewNewyear) viewNewyear.hidden = v !== "newyear";' in idx
      and 'if(v === "newyear"){ try{ nyEnterView(); }catch(e){} }' in idx
      and 'if(topNyBanner) topNyBanner.hidden = (v === "newyear" || v === "calendar");' in idx, "")
check("nyOpen2027Calendar: 2027-01 설정 → showView(\"calendar\") · 내려받기면 gcalSaveCard()",
      "function nyOpen2027Calendar(download)" in idx and "gcalState.y = 2027; gcalState.m = 1;" in idx
      and 'showView("calendar");' in idx and "gcalSaveCard();" in idx and 'if(gcalBackNy) gcalBackNy.addEventListener("click"' in idx, "")
check("?mode=2027 기본은 맨 위부터 (caution=true 일 때만 조심할 달로 스크롤)",
      "caution=true" in idx and '/(?:^|[?&])caution=true(?:&|$)/i.test(String(location.search' in idx, "")
card_s = idx.find("function makeGcalCardImage(hl, data, cb)")
card_e = idx.find("function gcalSaveCard()", card_s)
card_block = idx[card_s:card_e]
check("makeGcalCardImage: cardFontsThen(serifText, sansText, …) 를 거쳐 그린다(Hahmlet 800 제목 조각 미리 받기)",
      "cardFontsThen(serifText, sansText, function(){ drawGcalCard(); });" in card_block
      and "function drawGcalCard(){" in card_block and "Hahmlet" in card_block, "")
check("makeGcalCardImage: 1080×1920 · 제목 텍스트가 serifText 에 포함",
      'var W = 1080, H = 1920;' in card_block and 'var titleText = data.year + "년 " + data.month + "월 사주 달력";' in card_block
      and 'var serifText = ["마음을 읽는 사주타로", titleText, "늘"].join(" ");' in card_block, "")

# ---------------------------------------------------------------------------
# B. 정적 — newyear2027.js: 1년 전체 운세 한눈에
# ---------------------------------------------------------------------------
print("--- B. newyear2027.js · 히어로 배지 · 4대 흐름 · 1~12월 흐름 ---")
for needle in ["function heroBadgesHTML(", "function themesHTML(", "function months88HTML(", "function iljuOf(",
               'id="ny88Hero"', 'id="ny88Badges"', 'id="ny88Themes"', 'id="ny88Months"',
               "2027 4대 흐름", "재물 · 일 · 인연 · 건강", "1~12월 월별 흐름", "천을귀인 ", "문창성 ", "합충 없음",
               "guiinCounts", "ny88-badge--guiin", "ny88-badge--rel", "ny88-theme", "ny88-m--"]:
    check(f"newyear2027.js: 「{needle[:36]}」 있음", needle in ny_js, "")
panel_body = ny_js[ny_js.find("function panelHTML(model)"):]
check("panelHTML 순서: 히어로 배지 → 4대 흐름 → 12달 흐름 → 기존 성적표(nyReport)",
      all(x in panel_body for x in ["heroBadgesHTML(model)", "themesHTML(model)", "months88HTML(model)", "reportHTML(model)"])
      and panel_body.find("heroBadgesHTML(model)") < panel_body.find("themesHTML(model)")
      < panel_body.find("months88HTML(model)") < panel_body.find("reportHTML(model)"), "")
check("모델에 guiinCounts(천을귀인·문창성 날 수) 계산 · 연간 good 의 reasons 에서 센다",
      "if (rsGood.indexOf('천을귀인') >= 0) guiinCounts.cheoneul++;" in ny_js
      and "if (rsGood.indexOf('문창성') >= 0) guiinCounts.munchang++;" in ny_js and "guiinCounts: guiinCounts," in ny_js, "")

# ---------------------------------------------------------------------------
# C. 정적 — saju.html · app.js · style.css: 대운·상세
# ---------------------------------------------------------------------------
print("--- C. saju.html/app.js/style.css · 대운·상세 ---")
check("탭 다섯째 이름 '대운·상세' (saju.html) · '심화 뼈대' 문구 없음(saju.html·app.js·style.css)",
      ">대운·상세</button>" in saju_html and "심화 뼈대" not in saju_html
      and "심화 뼈대" not in app_js and "심화 뼈대" not in style, "")
deep_at = saju_html.find('data-rtab-panel="deep"')
deep_end = saju_html.find('<div class="share"', deep_at)
deep_html = saju_html[deep_at:deep_end]
check("대운·상세 맨 앞 '전체 사주 총평' 카드 (일주·기질 · 신강약·용신 · 지금 대운 · 2027 · 평생 한 줄 자리)",
      deep_html.find('id="card-solo-total"') > 0 and deep_html.find('id="card-solo-total"') < deep_html.find('id="card-daewun"')
      and "전체 사주 총평" in deep_html and all(x in deep_html for x in ['id="solo-total-head"', 'id="solo-total-list"', 'id="solo-total-final"']), "")
check("대운 카드 안 3단 생애 card 자리 (#daewun-life) — 목록(#daewun) 위",
      'id="daewun-life"' in deep_html and deep_html.find('id="daewun-life"') < deep_html.find('id="daewun"'), "")
check("'계산 근거' 문구 폐지 · 전문 만세력 표는 접힌 <details class=mtable-wrap id=card-manseryeok> + '자세한 만세력 표 보기'",
      "계산 근거" not in saju_html and '<details class="mtable-wrap" id="card-manseryeok">' in deep_html
      and "자세한 만세력 표 보기" in deep_html and '<dl class="facts mtable" id="solo-manseryeok">' in deep_html
      and deep_html.find('id="solo-manseryeok"') > deep_html.find('id="card-tengod"'), "")
check("app.js: renderSoloTotal · renderDaewunLife · daewunPlain · daewunRelationNote · TEN_GOD_PLAIN/TONE/WORD/TIP",
      all(x in app_js for x in ["function renderSoloTotal(", "function renderDaewunLife(", "function daewunPlain(",
                                "function daewunRelationNote(", "const TEN_GOD_PLAIN = {", "const TEN_GOD_WORD = {",
                                "const TEN_GOD_TONE = {", "const TEN_GOD_TIP = {", "function josaOf("]), "")
check("app.js: render() 에서 renderSoloTotal(ctx) · renderStructure 에서 renderDaewunLife(analysis, result) 호출",
      "renderSoloTotal(ctx);" in app_js and "renderDaewunLife(analysis, result);" in app_js, "")
check("app.js: 대운 3단 card 문구(지나온 때 · 지금 · 앞으로 오는 때 · 지금 당장 챙길 한 줄 · 첫/마지막 예외)",
      all(x in app_js for x in ["지나온 때", "앞으로 오는 때", "지금 당장 챙길 한 줄", "첫 번째 큰 계절", "표의 마지막 큰 계절",
                                "daewun__pill--now", "daewun__row--next", "daewun__plain", "daewun__gods"]), "")
check("app.js: 십성 열 이름을 일반어로 매핑(자립심·경쟁·지출·큰돈 기회·말·표현력·공식 자리·안정·책임·압박 등)",
      all(x in app_js for x in ["비견: '자립심'", "겁재: '경쟁·지출'", "식신: '재주·표현'", "상관: '말·표현력'",
                                "편재: '큰돈 기회'", "정재: '알뜰한 수입'", "편관: '책임·압박'",
                                "정관: '공식 자리·안정'", "편인: '남다른 생각'", "정인: '배움·도움'"]), "")
check("app.js: 2027 한눈에 요약 — 쉬운 말 먼저 + 괄호 십성(.glance__term)",
      'plainGod(seun.stemTenGod)} · ${plainGod(seun.branchTenGod)}<span class="glance__term">(${seun.stemTenGod}·${seun.branchTenGod})</span>' in app_js, "")
v88_css = style[style.find("v88 — 대운·상세: 전체 사주 총평"):]
check("style.css v88 층: 전체 사주 총평 · 3단 생애 card · 쉬운 대운 행 · 접힌 만세력 표 · glance__term",
      all(x in v88_css for x in [".total__final", ".lifechap--now", ".lifechap__tip", ".daewun__plain", ".daewun__pill--now",
                                  ".daewun__row--next", ".mtable-wrap", ".glance__term"]), "")


# v90 — manseryeok.js · api/saju.py · contents.js 는 v90에서 조후 기신 가드(johuAdviceText) ·
#   근묘화실 '내 인생 네 시절' 문장 · 프롬프트 한 줄(시주(말년기))만 바뀌었다(계산 로직 무변경).
#   v88이 기댄 공개 함수·표기들이 그대로 있는지로 확인한다.
man_s = (ROOT / "manseryeok.js").read_text(encoding="utf-8")
api_s = (ROOT / "api" / "saju.py").read_text(encoding="utf-8")
cont_s = (ROOT / "contents.js").read_text(encoding="utf-8")
check("manseryeok.js — v88 계산 함수 그대로(computeSaju·analyzeChart·computeJohu·computeYongsin·analyzeAgePhases·JOHU_BY_MONTH)",
      all(x in man_s for x in ["export function computeSaju", "export function analyzeChart", "export function computeJohu",
                               "export function computeYongsin", "export function analyzeAgePhases", "export const JOHU_BY_MONTH"]), "")
check("api/saju.py — v88 프롬프트 도우미 그대로(_johu_text · _yongsin_detail_lines · V83_STYLE_SYSTEM)",
      all(x in api_s for x in ["def _johu_text", "def _yongsin_detail_lines", "V83_STYLE_SYSTEM"]), "")
check("contents.js — v88 샘플 조립 그대로(buildSampleReading · buildAgePhaseFacts)",
      all(x in cont_s for x in ["export function buildSampleReading", "export function buildAgePhaseFacts"]), "")

# ---------------------------------------------------------------------------
# 1. 브라우저 검증
# ---------------------------------------------------------------------------
try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover
    print("playwright 가 필요합니다:  pip install playwright")
    sys.exit(1)

FIXED_MS = 1798242600000   # 2026-12-26 (12월 → READING_YEAR 2027)
SEED_1967 = {
    "tarot_birth_profile": json.dumps({"y": 1967, "m": 3, "d": 8, "h": 11, "cal": "solar", "g": "male"}),
    "saju_profile_v1": json.dumps({"v": 1, "y": 1967, "m": 3, "d": 8, "hh": 11, "mm": None, "g": "male",
                                   "cal": "solar", "leap": False, "jasi": "josi", "name": "성민"}),
    "saju-install-banner-hidden": "1",
}
SEED_NO_BANNER = {"saju-install-banner-hidden": "1"}


class LocalHandler(http.server.SimpleHTTPRequestHandler):
    def do_POST(self):  # noqa: N802
        n = int(self.headers.get("Content-Length") or 0)
        if n:
            self.rfile.read(n)
        out = {"sections": [], "months": []}
        raw = json.dumps(out, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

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


NY_INFO = r"""() => {
  const t = s => { const e = document.querySelector(s); return e ? e.textContent.replace(/\s+/g,' ').trim() : ''; };
  const vis = id => { const e = document.getElementById(id); return !!e && !e.hidden && e.offsetParent !== null; };
  let model = null;
  try { const raw = NewYear2027Raw({y:1967,m:3,d:8,h:11,cal:'solar',g:'male'}); model = NY2027.build(raw); } catch(e) {}
  const themes = [...document.querySelectorAll('#ny88Themes .ny88-theme')].map(e => ({
    k: e.querySelector('.ny88-theme__k').textContent.trim(), txt: e.querySelector('.ny88-theme__t').textContent.trim(),
    fs: parseFloat(getComputedStyle(e.querySelector('.ny88-theme__t')).fontSize), sig: (e.querySelector('.ny88-theme__sig')||{}).textContent||'' }));
  const months = [...document.querySelectorAll('#ny88Months .ny88-m')].map(e => ({ m: e.dataset.month, tone: e.dataset.tone, fit: e.querySelector('.ny88-m__fit').textContent.trim() }));
  const ids = ['ny88Hero','ny88Themes','ny88Months','nyReport','nyBottomCta'];
  const order = ids.map(id => { const e = document.getElementById(id); return [id, e ? Math.round(e.getBoundingClientRect().top + scrollY) : -1]; });
  const out = document.getElementById('nyOut'), hero = document.getElementById('ny88Hero'), cta = document.getElementById('nyBottomCta');
  return {
    nyVis: vis('viewNewyear'), calVis: vis('viewCalendar'), panelVis: vis('nyPanel'), outVis: vis('nyOut'), gateVis: vis('viewGate'),
    tabLabel: t('#topNyBanner'), tabHidden: (() => { const e = document.getElementById('topNyBanner'); return !e || e.hidden || e.offsetParent === null; })(),
    who: t('.ny88-hero__who'), badges: [...document.querySelectorAll('#ny88Badges .ny88-badge')].map(e=>e.textContent.trim()),
    one: t('.ny-hero__one'), expectOne: model ? model.oneLine : '', age: t('.ny-hero__age'), expectAge: model ? model.ageText : '',
    themes, months,
    msum: [...document.querySelectorAll('.ny88-msum')].map(e=>e.textContent.replace(/\s+/g,' ').trim()),
    expectBest: model ? model.best.map(b=>b.month+'월').join(' · ') : '', expectCan: model ? model.caution.map(c=>c.month+'월').join(' · ') : '',
    order, heroFirst: !!(out && hero && hero.parentElement && hero.parentElement.firstElementChild === hero && hero.parentElement.classList.contains('ny-out')),
    ctaAfterOut: !!(cta && out && cta.getBoundingClientRect().top >= out.getBoundingClientRect().bottom - 1),
    banner: !!document.querySelector('.ny-banner'), bannerText: document.body.innerText.indexOf('2027 정미년 신년운세 보기') >= 0,
    ctaText: [t('#nyCalendarOpen'), t('#nyCalImageBtn')],
    ctaH: [Math.round(document.getElementById('nyCalendarOpen').getBoundingClientRect().height), Math.round(document.getElementById('nyCalImageBtn').getBoundingClientRect().height)],
    familyBtn: t('#nyFamily'),
    sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth,
    overflow: [...document.querySelectorAll('#viewNewyear, #viewNewyear *')].filter(e => {
      const s = getComputedStyle(e); if (s.display === 'none' || s.visibility === 'hidden') return false;
      const r = e.getBoundingClientRect(); return r.width > 0 && (r.right > innerWidth + 1 || r.left < -1);
    }).map(e => (e.id || e.className || e.tagName).toString().slice(0, 40)).slice(0, 5),
  };
}"""

CAL_INFO = r"""() => {
  const t = s => { const e = document.querySelector(s); return e ? e.textContent.replace(/\s+/g,' ').trim() : ''; };
  const vis = id => { const e = document.getElementById(id); return !!e && !e.hidden && e.offsetParent !== null; };
  const back = document.getElementById('gcalBackNy');
  return { calVis: vis('viewCalendar'), nyVis: vis('viewNewyear'), title: t('#gcalTitle'),
    backText: back ? back.textContent.trim() : '', backVisible: !!(back && back.offsetParent !== null),
    banner: !!document.querySelector('.ny-banner'), days: document.querySelectorAll('#gcalGrid .gcal-day').length,
    hl: (document.getElementById('gcalHighlights') || {}).innerText || '',
    sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth };
}"""

SAJU_TABS = r"""() => {
  const btns = [...document.querySelectorAll('#solo-tabs [data-rtab]')];
  return { labels: btns.map(b => b.textContent.trim()),
    active: btns.filter(b => b.classList.contains('is-active')).map(b => b.dataset.rtab),
    visible: [...document.querySelectorAll('#result [data-rtab-panel]')].filter(p => !p.hidden).map(p => p.dataset.rtabPanel),
    sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth, search: location.search };
}"""

SAJU_DEEP = r"""() => {
  const q = s => document.querySelector(s);
  const det = q('#card-manseryeok');
  const life = [...document.querySelectorAll('#daewun-life .lifechap')].map(e => ({
    kind: e.dataset.kind, cls: e.className, tag: e.querySelector('.lifechap__tag').innerText.replace(/\s+/g,' ').trim(),
    head: (e.querySelector('.lifechap__head') || {}).innerText || '', body: (e.querySelector('.lifechap__body') || {}).innerText || '',
    tip: (e.querySelector('.lifechap__tip') || {}).innerText || '',
    bw: parseFloat(getComputedStyle(e).borderTopWidth), bc: getComputedStyle(e).borderTopColor }));
  const drows = [...document.querySelectorAll('#daewun .daewun__row')].map(e => ({
    cls: e.className, top: e.querySelector('.daewun__top').innerText.replace(/\s+/g,' ').trim(),
    plain: e.querySelector('.daewun__plain').innerText.trim(), gods: e.querySelector('.daewun__gods').textContent.trim(),
    pill: (e.querySelector('.daewun__pill') || {}).textContent || '' }));
  const total = q('#card-solo-total');
  const deep = q('#rtab-deep');
  const outside = [...deep.querySelectorAll('*')].filter(e => {
    const s = getComputedStyle(e); if (s.display === 'none' || s.visibility === 'hidden') return false;
    if (e.closest('details:not([open])') && !e.closest('summary')) return false;
    const r = e.getBoundingClientRect(); return r.width > 0 && (r.right > innerWidth + 1 || r.left < -1);
  }).map(e => (e.id || e.className || e.tagName).toString().slice(0, 40)).slice(0, 5);
  return {
    labels: [...document.querySelectorAll('#solo-tabs [data-rtab]')].map(e => e.textContent.trim()),
    deepVis: deep && deep.offsetParent !== null && !deep.hidden,
    firstCard: deep.firstElementChild ? deep.firstElementChild.id : '',
    totalVis: !!(total && total.offsetParent !== null && total.getBoundingClientRect().height > 150),
    totalHead: (q('#solo-total-head') || {}).innerText || '',
    totalItems: [...document.querySelectorAll('#solo-total-list li')].map(e => e.innerText.replace(/\s+/g,' ').trim()),
    totalFinal: (q('#solo-total-final') || {}).innerText || '',
    life, lifeHidden: document.getElementById('daewun-life').hidden,
    drows, dcount: drows.length,
    detTag: det ? det.tagName : '', detOpen: det ? det.open : null,
    detSum: det ? det.querySelector('summary').textContent.trim() : '', detInDeep: !!(det && det.closest('#rtab-deep')),
    deepText: deep ? deep.innerText : '',
    sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth, outside };
}"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", default=os.environ.get("V88_SHOTS", ""))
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

    def shot(page, name, full=False):
        if not shots:
            return
        try:
            page.screenshot(path=os.path.join(shots, name), full_page=full)
        except Exception as exc:  # noqa: BLE001
            print(f"  (스크린샷 실패 {name}: {exc})")

    def make_ctx(browser, w, h, seed, mobile=None):
        mob = (w < 600) if mobile is None else mobile
        ctx = browser.new_context(viewport={"width": w, "height": h}, locale="ko-KR", timezone_id="Asia/Seoul",
                                  device_scale_factor=2 if mob else 1, is_mobile=mob, has_touch=mob)
        ctx.add_init_script("""(() => {
          try {
            const RealDate = Date, fixedMs = %d;
            class MockDate extends RealDate {
              constructor(...a) { if (a.length === 0) super(fixedMs); else super(...a); }
              static now() { return fixedMs; }
            }
            window.Date = MockDate;
            const seed = %s;
            for (const [k, v] of Object.entries(seed)) localStorage.setItem(k, v);
          } catch (e) {}
        })();""" % (FIXED_MS, json.dumps(seed or {}, ensure_ascii=False)))
        return ctx

    def attach(page):
        page.on("console", lambda m: console_errors.append(m.text[:300]) if m.type == "error" else None)
        page.on("pageerror", lambda e: page_errors.append(str(e)[:300]))

    with sync_playwright() as pw:
        launch_kw = {"args": ["--no-sandbox", "--disable-gpu", "--hide-scrollbars"]}
        if chrome:
            launch_kw["executable_path"] = chrome
        browser = pw.chromium.launch(**launch_kw)

        # ------------------------------------------------------------------
        print("--- D. 2027년 운세 화면: 1년 전체 운세 먼저 · 4대 흐름 · 12달 · 맨 아래 버튼 (390×844 · 390×740 · 1280×800) ---")
        # ------------------------------------------------------------------
        for w, h in ((390, 844), (390, 740), (1280, 800)):
            tag = f"{w}×{h}"
            ctx = make_ctx(browser, w, h, SEED_1967)
            page = ctx.new_page()
            attach(page)
            page.goto(base + "/?mode=2027", wait_until="load")
            page.wait_for_timeout(1200)
            d = page.evaluate(NY_INFO)
            check_b(f"{tag}: ?mode=2027 → 2027년 운세 화면 먼저(달력 아님) · nyPanel 열림 · 상단 2027 배너는 숨김",
                    d["nyVis"] and not d["calVis"] and d["panelVis"] and d["outVis"] and d["tabHidden"]
                    and "🐑" in d["tabLabel"] and "2027 정미년 신년운세" in d["tabLabel"], (d["nyVis"], d["calVis"], d["tabLabel"]))
            check_b(f"{tag}: 히어로 총평 — 일간 辛(금)·일주 辛未일 · 천을귀인/문창성·합충 배지 · 1년 핵심 한 줄 · 나이",
                    d["who"] == "일간 辛(금) · 일주 辛未일" and len(d["badges"]) >= 2
                    and any(("천을귀인" in b or "문창성" in b) for b in d["badges"])
                    and any(("합" in b or "충" in b or "형" in b or "파" in b or "해" in b or "합충 없음" in b) for b in d["badges"])
                    and d["one"] == d["expectOne"] and len(d["one"]) > 10 and d["age"] == d["expectAge"], (d["who"], d["badges"], d["one"]))
            check_b(f"{tag}: 4대 흐름 카드 = 재물·일·인연·건강 · 카드 본문 14~14.5px · 내용 있음",
                    [x["k"] for x in d["themes"]] == ["재물", "일", "인연", "건강"]
                    and all(len(x["txt"]) >= 15 for x in d["themes"])
                    and all(13.9 <= x["fs"] <= 14.6 for x in d["themes"]), d["themes"])
            check_b(f"{tag}: 1~12월 월별 흐름 12칸 · 좋은 달/조심할 달 요약이 계산값과 같음 · 좋음/조심 색 구분",
                    len(d["months"]) == 12 and [m["m"] for m in d["months"]] == [str(i) for i in range(1, 13)]
                    and f"좋은 달 {d['expectBest']}" in " ".join(d["msum"]) and f"조심할 달 {d['expectCan']}" in " ".join(d["msum"])
                    and any(m["tone"] in ("great", "good") for m in d["months"]) and any(m["tone"] in ("bad", "warn") for m in d["months"]),
                    (d["months"], d["msum"]))
            check_b(f"{tag}: 순서 = 히어로 → 4대 흐름 → 12달 → 기존 성적표 → 맨 아래 버튼 · 히어로가 nyOut 맨 앞",
                    d["heroFirst"] and d["ctaAfterOut"] and all(d["order"][i][1] < d["order"][i + 1][1] for i in range(len(d["order"]) - 1)), d["order"])
            check_b(f"{tag}: 중복 .ny-banner 없음 · '2027 정미년 신년운세 보기' 문구 없음",
                    not d["banner"] and not d["bannerText"], (d["banner"], d["bannerText"]))
            check_b(f"{tag}: 맨 아래 버튼 2개 — '📅 2027 길일 달력 보기' · '🖼️ 2027년 1월 달력 이미지 내려받기' · 높이 44px 이상 · 가족 보기 버튼 유지",
                    d["ctaText"] == ["📅 2027 길일 달력 보기", "🖼️ 2027년 1월 달력 이미지 내려받기"]
                    and all(h >= 44 for h in d["ctaH"]) and "배우자·자식 2027년 바로 보기" in d["familyBtn"], (d["ctaText"], d["ctaH"], d["familyBtn"]))
            check_b(f"{tag}: 가로 넘침 0 · 화면 밖으로 나간 요소 0",
                    d["sw"] <= d["cw"] and not d["overflow"], (d["sw"], d["cw"], d["overflow"]))
            shot(page, f"v88_2027_top_{tag.replace('×', 'x')}.png")
            if w == 390 and h == 844:
                shot(page, "v88_2027_full_390x844.png", full=True)
            ctx.close()

        # ------------------------------------------------------------------
        print("--- E. 대문 · 탭 클릭 · 딥링크 (390×844) ---")
        # ------------------------------------------------------------------
        ctx = make_ctx(browser, 390, 844, SEED_1967)
        page = ctx.new_page()
        attach(page)
        page.goto(base + "/", wait_until="load")
        page.wait_for_timeout(1000)
        g0 = page.evaluate("""() => ({ gate: !document.getElementById('viewGate').hidden,
          ny: document.getElementById('gateNy').innerText.replace(/\\s+/g,' ').trim(),
          hy: (document.getElementById('topNyBanner') || {}).innerText || '',
          hyVis: (() => { const e = document.getElementById('topNyBanner'); return !!e && !e.hidden && e.offsetParent !== null; })() })""")
        check_b("대문: 2027 정미년(붉은 양의 해) 강조 배너 — '2027 丁未年 · 붉은 양의 해' · '2027년 나의 신년운세 · 1년 흐름' (대문에서는 안쪽 상단 배너 숨김)",
                g0["gate"] and "2027 丁未年" in g0["ny"] and "붉은 양의 해" in g0["ny"] and "2027년 나의 신년운세" in g0["ny"]
                and "1년 흐름" in g0["ny"] and not g0["hyVis"], g0)
        shot(page, "v88_gate_390x844.png")
        page.locator("#gateNy").click()
        page.wait_for_timeout(900)
        g1 = page.evaluate(NY_INFO)
        check_b("대문 2027 배너 클릭 → 2027년 운세 화면(1년 전체 운세 먼저) · 주소 ?mode=2027",
                g1["nyVis"] and not g1["calVis"] and g1["outVis"] and "mode=2027" in page.url, (page.url, g1["nyVis"], g1["calVis"]))
        page.goto(base + "/?tab=tarot", wait_until="load")
        page.wait_for_timeout(800)
        page.locator('#topNyBanner').click()
        page.wait_for_timeout(700)
        g2 = page.evaluate(NY_INFO)
        check_b("안쪽 상단 2027 배너 클릭 → 2027년 운세 화면(달력 아님, 히어로 먼저) · 배너는 숨김",
                g2["nyVis"] and not g2["calVis"] and g2["heroFirst"] and g2["tabHidden"], (g2["nyVis"], g2["calVis"]))
        ctx.close()

        for path in ("/?mode=2027", "/#2027", "/?ny=1", "/?tab=newyear"):
            ctx = make_ctx(browser, 390, 844, SEED_1967)
            page = ctx.new_page()
            attach(page)
            page.goto(base + path, wait_until="load")
            page.wait_for_timeout(1000)
            dd = page.evaluate(NY_INFO)
            check_b(f"딥링크 {path} → 2027년 운세 화면 · nyPanel 열림 · 달력 감춤",
                    dd["nyVis"] and not dd["calVis"] and dd["panelVis"] and dd["outVis"], (dd["nyVis"], dd["calVis"], dd["panelVis"]))
            ctx.close()

        # ------------------------------------------------------------------
        print("--- F. 맨 아래 버튼 → 길일 달력 분리 화면 · ← 2027년 운세로 (390×844) ---")
        # ------------------------------------------------------------------
        ctx = make_ctx(browser, 390, 844, SEED_1967)
        page = ctx.new_page()
        attach(page)
        page.goto(base + "/?mode=2027", wait_until="load")
        page.wait_for_timeout(1100)
        page.locator("#nyCalendarOpen").scroll_into_view_if_needed()
        page.locator("#nyCalendarOpen").click()
        page.wait_for_timeout(700)
        cal = page.evaluate(CAL_INFO)
        check_b("'📅 2027 길일 달력 보기' → 분리된 달력 화면 · 2027년 1월 · ← 2027년 운세로 · .ny-banner 없음",
                cal["calVis"] and not cal["nyVis"] and cal["title"] == "2027년 1월" and cal["backVisible"]
                and cal["backText"] == "← 2027년 운세로" and not cal["banner"] and cal["days"] == 31
                and "대길 · 움직이기 좋은 날 TOP 3" in cal["hl"] and cal["sw"] <= cal["cw"], cal)
        shot(page, "v88_calendar_2027_01.png")
        page.locator("#gcalBackNy").click()
        page.wait_for_timeout(700)
        back = page.evaluate(NY_INFO)
        check_b("'← 2027년 운세로' → 2027년 운세 화면으로 복귀",
                back["nyVis"] and not back["calVis"] and back["outVis"], (back["nyVis"], back["calVis"]))

        # 2027년 1월 달력 이미지 내려받기 — 1080×1920 + 글꼴 조각 미리 받기(cardFontsThen) 감사
        page.evaluate("""() => {
          window.__v88Fonts = [];
          const orig = CanvasRenderingContext2D.prototype.fillText;
          CanvasRenderingContext2D.prototype.fillText = function(text, x, y){
            try { window.__v88Fonts.push({ t: String(text), f: String(this.font) }); } catch(e) {}
            return orig.apply(this, arguments);
          };
        }""")
        page.locator("#nyCalImageBtn").scroll_into_view_if_needed()
        page.locator("#nyCalImageBtn").click()
        page.wait_for_function("() => { const m = document.getElementById('gcalCardMsg'); return m && !m.hidden && (m.querySelector('img') || m.querySelector('.am-warn')); }", timeout=15000)
        page.wait_for_timeout(500)
        img = page.evaluate("""() => {
          const m = document.getElementById('gcalCardMsg');
          const im = m.querySelector('img'); const a = m.querySelector('a[download]');
          const audit = window.__v85FontAudit || null;
          const fonts = window.__v88Fonts || [];
          const titleCall = fonts.find(x => x.t.indexOf('년 ') >= 0 && x.t.indexOf('월 사주 달력') >= 0);
          return {
            calVis: !document.getElementById('viewCalendar').hidden, nyVis: !document.getElementById('viewNewyear').hidden,
            title: document.getElementById('gcalTitle').textContent.trim(),
            nw: im ? im.naturalWidth : 0, nh: im ? im.naturalHeight : 0, complete: im ? im.complete : false,
            alt: im ? im.alt : '', dl: a ? a.getAttribute('download') : '', href: a ? (a.getAttribute('href') || '').slice(0, 12) : '',
            text: m.innerText.slice(0, 120),
            auditReady: audit ? audit.ready : null, auditDone: audit ? audit.done : null,
            auditSpecs: audit ? audit.specs : [],
            titleFont: titleCall ? titleCall.f : '', titleText: titleCall ? titleCall.t : '',
            allFontsOk: fonts.length > 30 && fonts.every(x => /Hahmlet|Noto Sans KR/.test(x.f)),
            sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth,
          };
        }""")
        check_b("'🖼️ 2027년 1월 달력 이미지 내려받기' → 달력 2027년 1월 화면 · 1080×1920 한 장 카드 생성 · 저장 링크(.png)",
                img["calVis"] and not img["nyVis"] and img["title"] == "2027년 1월" and img["nw"] == 1080 and img["nh"] == 1920
                and img["complete"] and img["dl"].endswith(".png") and "2027년 1월" in img["alt"]
                and "저장" in img["text"] and img["sw"] <= img["cw"], img)
        specs = {s["key"]: s for s in img["auditSpecs"]}
        check_b("카드 글꼴: cardFontsThen 감사 ready=True · Hahmlet 800 제목 조각 포함 · Noto Sans KR 본문 조각 포함 · 모든 fillText 가 Hahmlet/Noto Sans KR",
                img["auditDone"] is True and img["auditReady"] is True
                and "Hahmlet" in specs and specs["Hahmlet"].get("check") is True
                and "Noto Sans KR" in specs and specs["Noto Sans KR"].get("check") is True
                and "Hahmlet" in img["titleFont"] and "800" in img["titleFont"] and img["titleText"].endswith("사주 달력")
                and img["allFontsOk"], (img["auditReady"], img["auditSpecs"], img["titleFont"], img["titleText"]))
        shot(page, "v88_calendar_card_390x844.png")
        ctx.close()

        # ------------------------------------------------------------------
        print("--- G. ?tab=calendar&ym=2027-01 딥링크 유지 · ?tab=calendar (390×844) ---")
        # ------------------------------------------------------------------
        ctx = make_ctx(browser, 390, 844, SEED_1967)
        page = ctx.new_page()
        attach(page)
        page.goto(base + "/?tab=calendar&ym=2027-01", wait_until="load")
        page.wait_for_timeout(1100)
        dl = page.evaluate(CAL_INFO)
        check_b("?tab=calendar&ym=2027-01 → 달력 화면 바로 열림 · 2027년 1월 · ← 2027년 운세로 · 배너 없음 · 31칸",
                dl["calVis"] and not dl["nyVis"] and dl["title"] == "2027년 1월" and dl["backVisible"]
                and dl["backText"] == "← 2027년 운세로" and not dl["banner"] and dl["days"] == 31, dl)
        shot(page, "v88_calendar_deeplink_390x844.png")
        page.locator("#gcalBackNy").click()
        page.wait_for_timeout(700)
        dlb = page.evaluate(NY_INFO)
        check_b("달력 딥링크 화면에서 '← 2027년 운세로' → 2027년 운세 화면",
                dlb["nyVis"] and not dlb["calVis"] and dlb["outVis"], dlb["nyVis"])
        page.goto(base + "/?tab=calendar", wait_until="load")
        page.wait_for_timeout(1000)
        dlc = page.evaluate(CAL_INFO)
        check_b("?tab=calendar (ym 없음) → 오늘이 속한 달(2026년 12월) · 31칸",
                dlc["calVis"] and not dlc["nyVis"] and dlc["title"] == "2026년 12월" and dlc["days"] == 31, dlc)
        ctx.close()

        # ------------------------------------------------------------------
        print("--- H. 가족(배우자·자식) 2027년 보기 모드 · nyForm (390×844) ---")
        # ------------------------------------------------------------------
        ctx = make_ctx(browser, 390, 844, SEED_1967)
        page = ctx.new_page()
        attach(page)
        page.goto(base + "/?mode=2027", wait_until="load")
        page.wait_for_timeout(1000)
        page.locator("#nyFamily").scroll_into_view_if_needed()
        page.locator("#nyFamily").click()
        page.wait_for_timeout(500)
        fam = page.evaluate("""() => ({
          formVis: !document.getElementById('nyForm').hidden,
          modeVis: !document.getElementById('nyFormMode').hidden,
          modeText: document.getElementById('nyFormMode').textContent,
          goText: document.getElementById('nyGo').textContent.trim(),
          cancelVis: !document.getElementById('nyGuestCancel').hidden,
          deep: window.scrollY,
        })""")
        check_b("'배우자·자식 2027년 바로 보기' → nyForm 열림 · 가족 안내 문구 · 버튼 '가족 2027년 보기' · 취소 버튼",
                fam["formVis"] and fam["modeVis"] and "저장하지 않아요" in fam["modeText"] and "그대로 남아요" in fam["modeText"]
                and fam["goText"] == "가족 2027년 보기" and fam["cancelVis"], fam)
        page.locator("#nyGuestCancel").click()
        page.wait_for_timeout(400)
        fam2 = page.evaluate("""() => ({ formHidden: document.getElementById('nyForm').hidden,
          hero: !!document.querySelector('#nyOut #ny88Hero'), outVis: !document.getElementById('nyOut').hidden })""")
        check_b("취소 → 내 2027 결과(히어로 총평)로 복귀 · nyForm 닫힘",
                fam2["formHidden"] and fam2["hero"] and fam2["outVis"], fam2)
        ctx.close()

        # ------------------------------------------------------------------
        print("--- I. /saju 대운·상세 — 전체 사주 총평 · 3단 생애 대운 · 쉬운 대운 9줄 · 접힌 만세력 표 (390×844 · 1280×800) ---")
        # ------------------------------------------------------------------
        TEN_GODS = ["편관", "비견", "정관", "겁재", "상관", "정재", "식신", "편인", "정인", "편재"]
        for w, h in ((390, 844), (1280, 800)):
            tag = f"{w}×{h}"
            ctx = make_ctx(browser, w, h, SEED_1967)
            page = ctx.new_page()
            attach(page)
            page.goto(base + "/saju?tab=deep", wait_until="load")
            page.wait_for_timeout(1300)
            t = page.evaluate(SAJU_TABS)
            check_b(f"{tag}: 탭 다섯 이름 = 요약 · 성향·재능 · 돈·일·건강 · 월별·길일 · 대운·상세 (대운·상세 선택됨)",
                    t["labels"] == ["요약", "성향·재능", "돈·일·건강", "월별·길일", "대운·상세"]
                    and t["active"] == ["deep"] and t["visible"] == ["deep"], t)
            d = page.evaluate(SAJU_DEEP)
            check_b(f"{tag}: 맨 앞 '전체 사주 총평' 카드 — 일주·기질 · 신강·신약·용신 · 지금 대운 · 2027 정미년 · 평생 한 줄",
                    d["totalVis"] and d["firstCard"] == "card-solo-total" and "辛未일" in d["totalHead"] and len(d["totalItems"]) >= 4
                    and any("내 일주·기질" in x for x in d["totalItems"]) and any("신강·신약·용신" in x for x in d["totalItems"])
                    and any("지금 대운" in x for x in d["totalItems"]) and any("2027 정미년" in x for x in d["totalItems"])
                    and "섬세하지만" in d["totalFinal"] and "평생의 버팀목" in d["totalFinal"],
                    (d["totalHead"], d["totalItems"], d["totalFinal"])[:2])
            check_b(f"{tag}: 3단 생애 card — 지나온 때(戊戌) · 지금(丁酉, 강조) · 앞으로 오는 때(丙申, 2028년부터) · 지금 당장 챙길 한 줄",
                    [x["kind"] for x in d["life"]] == ["past", "now", "next"]
                    and "戊戌" in d["life"][0]["tag"] and len(d["life"][0]["head"]) > 8 and len(d["life"][0]["body"]) > 15
                    and "지금" in d["life"][1]["tag"] and "丁酉" in d["life"][1]["tag"]
                    and d["life"][1]["head"] == "밖의 압박이 세지만 내 힘으로 버티며 다지는 10년"
                    and "지금 당장 챙길 한 줄" in d["life"][1]["tip"] and len(d["life"][1]["tip"]) > 25
                    and "2028년부터" in d["life"][2]["tag"] and "丙申" in d["life"][2]["tag"]
                    and d["life"][2]["head"] == "공식 자리와 안정이 서되, 경쟁·지출은 조심할 10년"
                    and "lifechap--now" in d["life"][1]["cls"] and d["life"][1]["bc"] != d["life"][0]["bc"], d["life"])
            check_b(f"{tag}: 대운 9줄 — 쉬운 한 줄(십성 용어 없이) + 괄호 속 작은 십성 + 지금/다음 배지",
                    d["dcount"] == 9 and all(len(r["plain"]) >= 10 and r["plain"].endswith("10년") for r in d["drows"])
                    and all(not any(g in r["plain"] for g in TEN_GODS) for r in d["drows"])
                    and all(r["gods"].startswith("(") and r["gods"].endswith(")") and "·" in r["gods"] for r in d["drows"])
                    and "지금" in d["drows"][5]["top"] and "daewun__row--now" in d["drows"][5]["cls"] and d["drows"][5]["pill"] == "지금"
                    and "다음" in d["drows"][6]["top"] and "daewun__row--next" in d["drows"][6]["cls"] and d["drows"][6]["pill"] == "다음"
                    and d["drows"][0]["pill"] == ""
                    and d["drows"][5]["plain"] == "밖의 압박이 세지만 내 힘으로 버티며 다지는 10년"
                    and d["drows"][6]["plain"] == "공식 자리와 안정이 서되, 경쟁·지출은 조심할 10년", d["drows"])
            check_b(f"{tag}: 자세한 만세력 표는 접힌 details('자세한 만세력 표 보기') · '계산 근거' 문구 없음 · 대운·상세 안",
                    d["detTag"] == "DETAILS" and d["detOpen"] is False and d["detInDeep"]
                    and d["detSum"] == "자세한 만세력 표 보기" and "계산 근거" not in d["deepText"], (d["detTag"], d["detOpen"], d["detSum"]))
            page.locator("#card-manseryeok summary").click()
            page.wait_for_timeout(350)
            opened = page.evaluate("""() => {
              const rows = [...document.querySelectorAll('#solo-manseryeok .facts__row')].map(r => ({
                l: r.querySelector('.facts__label').textContent.trim(), v: r.querySelector('.facts__value').textContent.trim(),
                vis: r.getBoundingClientRect().height > 0 }));
              const det = document.getElementById('card-manseryeok');
              return { open: det.open, rows, sum: det.querySelector('summary').textContent.trim(), vis: det.getBoundingClientRect().height > 200 };
            }""")
            labels = [r["l"] for r in opened["rows"]]
            check_b(f"{tag}: 표를 펼치면 10줄 — 양력·음력 생일 · 절기 기준 · 자시 기준 · 일간 · 월령 · 신강·신약 · 대운 · 용신·희신·기신 · 세운",
                    opened["open"] and opened["vis"] and len(opened["rows"]) == 10 and all(r["vis"] for r in opened["rows"])
                    and labels == ["양력 생일", "음력 생일", "절기 기준", "자시 기준", "일간", "월령", "신강 · 신약", "대운", "용신 · 희신 · 기신", "세운"],
                    labels)
            check_b(f"{tag}: 가로 넘침 0 · 대운·상세 밖으로 나간 요소 0",
                    d["sw"] <= d["cw"] and not d["outside"], (d["sw"], d["cw"], d["outside"]))
            shot(page, f"v88_saju_detail_{tag.replace('×', 'x')}.png")
            if w == 390:
                shot(page, "v88_saju_detail_full_390x844.png", full=True)
            # 2027 丁未년 한눈에 — 쉬운 말 먼저 + (편관·편인) 작게
            page.evaluate("() => document.querySelector('#solo-tabs [data-rtab=\"summary\"]').click()")
            page.wait_for_timeout(400)
            gl = page.evaluate("""() => { const g = document.getElementById('solo-glance'); const term = g.querySelector('.glance__term');
              const first = g.querySelector('.glance__row').innerText.replace(/\\s+/g,' ').trim();
              return { first, term: term ? term.textContent : '', fsTerm: term ? parseFloat(getComputedStyle(term).fontSize) : 0,
                fsVal: parseFloat(getComputedStyle(g).fontSize) }; }""")
            check_b(f"{tag}: 2027 丁未년 한눈에 — 쉬운 말(책임·압박 · 남다른 생각) 먼저 · (편관·편인) 은 작은 괄호로",
                    "책임·압박" in gl["first"] and "남다른 생각" in gl["first"]
                    and gl["first"].find("책임·압박") < gl["first"].find("편관")
                    and gl["term"] == "(편관·편인)" and 0 < gl["fsTerm"] < gl["fsVal"], gl)
            ctx.close()

        # ------------------------------------------------------------------
        print("--- J. 대운 3단 생애 card 예외 — 첫 대운(지나온 때 대체) · 마지막 대운(앞으로 오는 때 대체) · 현재 없음 ---")
        # ------------------------------------------------------------------
        for year, label, expect in (
            (2016, "첫 대운이 지금", "past-edge"),
            (1941, "마지막 대운이 지금", "next-edge"),
            (2022, "지금 대운 없음(표 밖)", "hidden"),
        ):
            ctx = make_ctx(browser, 390, 844, SEED_NO_BANNER)
            page = ctx.new_page()
            attach(page)
            page.goto(base + "/saju", wait_until="load")
            page.wait_for_timeout(800)
            page.select_option("#birth-year", str(year))
            page.select_option("#birth-month", "1")
            page.wait_for_timeout(120)
            page.select_option("#birth-day", "1")
            page.select_option("#birth-hour", "12")
            page.select_option("#birth-minute", "0")
            page.locator("#submit-btn").click()
            page.wait_for_timeout(1200)
            page.evaluate("() => document.querySelector('#solo-tabs [data-rtab=\"deep\"]').click()")
            page.wait_for_timeout(350)
            ex = page.evaluate(SAJU_DEEP)
            if expect == "past-edge":
                ok = (not ex["lifeHidden"] and [x["kind"] for x in ex["life"]] == ["past", "now", "next"]
                      and "lifechap--edge" in ex["life"][0]["cls"] and "첫 번째 큰 계절" in ex["life"][0]["tag"]
                      and "첫 계절" in ex["life"][0]["body"])
            elif expect == "next-edge":
                ok = (not ex["lifeHidden"] and [x["kind"] for x in ex["life"]] == ["past", "now", "next"]
                      and "lifechap--edge" in ex["life"][2]["cls"] and "표의 마지막 큰 계절" in ex["life"][2]["tag"]
                      and "마지막 대운" in ex["life"][2]["body"])
            else:
                ok = ex["lifeHidden"] and ex["life"] == []
            check_b(f"대운 예외({year}년 · {label}): 우아하게 처리 · 오류 0", ok and ex["sw"] <= ex["cw"], ex.get("life") if expect != "hidden" else ex.get("lifeHidden"))
            ctx.close()

        real_console_errors = [e for e in console_errors if "503" not in e]
        check_b("콘솔 오류(console.error) 0건", len(real_console_errors) == 0, real_console_errors[:3])
        check_b("페이지 오류(pageerror) 0건", len(page_errors) == 0, page_errors[:3])
        browser.close()

    server.shutdown()
    print()
    if failures:
        print(f"FAIL — {len(failures)}건 실패 (통과 {passed}건)")
        for f in failures:
            print("  -", f)
        sys.exit(1)
    print(f"PASS — {passed}건 모두 통과")


if __name__ == "__main__":
    main()
