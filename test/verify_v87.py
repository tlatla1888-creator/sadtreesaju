#!/usr/bin/env python3
"""v87 검증 — 정통사주(/saju) 5탭 · 차분한 한지 톤 개편.

정적:
  sw.js · index.html · saju.html — v87 버전 표기 · README v87 절
  saju.html — 5개 칩 탭(요약 | 성향·재능 | 돈·일·건강 | 월별·길일 | 대운·상세) · rtab-* 패널 5개
              카드가 제 탭 안에 있는지(성향·재능 / 돈·일·건강 / 월별·길일 / 대운·상세 / 요약)
              원국·오행·2027 한눈에·전체 사주 총평·접힌 자세한 만세력 표 · ← 대문으로 · 타로 보기/달력 링크 그대로
              면책 3개 · 개인정보 안내 3개 · 성별 모름 안내 3개 그대로
  style.css — v87 한지·오트밀 토큰 · 본문 14.5px · 카드 제목 15.5px · 고정 탭 바 · 그림자 제거
  app.js — SOLO_TABS · selectSoloTab · renderSoloHero · renderSoloGlance · renderManseryeok · --topbar-h
브라우저(390×844 · 390×740 · 1280×800):
  탭 5개 이름 · 기본은 요약 · 탭 클릭 → 그 패널만 보임 · aria-selected · 주소 ?tab=
  가로 넘침 0 · 카드끼리 겹침 0 · 카드가 패널 밖으로 안 나감 · 위에 붙은 상단바·탭 바·본문 겹침 0
  글자 크기(본문 14.5px · 카드 제목 15.5px · 탭 12.5px · 원국 한자 26px 안팎)
  결과가 나오면 대문 머리글 숨김 · 2027 한눈에(좋은 달·조심할 달·본명년) · 자세한 만세력 표 10줄(접힌 details)
  ?tab=deep · ?tab=money 딥링크 · 좌우 화살표 키 이동 · 첫 방문(저장값 없음)은 머리글+입력 폼 보임
  콘솔 오류 0 · 페이지 오류 0

실행:
    python3 test/verify_v87.py [--shots /workspace/downloads/saju-v87-verify]
환경변수 CHROME 에 크로미움 실행 파일 경로를 줄 수 있다.
"""
from __future__ import annotations

import argparse
import http.server
import json
import os
import re
import sys
import threading
import functools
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
readme = (ROOT / "README.md").read_text(encoding="utf-8")

print("--- 0. 버전 표기 (v88) ---")
check("sw.js CACHE_NAME = 'saju-web-v96.4'", "const CACHE_NAME = 'saju-web-v96.4';" in sw, sw[:120])
check("sw.js 예전 이름(saju-web-v87) 없음", "saju-web-v87" not in sw, "")
check("index.html 푸터에 v96.3 표기", re.search(r"site-foot.*?v96\.4", idx) is not None, "")
check("saju.html 푸터에 v96.3 표기", re.search(r'<footer class="footer">.*?v96\.4', saju_html, re.S) is not None, "")
check("README v87 절·v88 절 추가", "v87 — 정통사주(/saju) 5탭 · 차분한 한지 톤 개편" in readme and "saju-web-v94" in readme, "")

# ---------------------------------------------------------------------------
# A. 정적 — saju.html 5탭 구조
# ---------------------------------------------------------------------------
print("--- A. saju.html · 5탭 구조 ---")
solo_start = saju_html.find('<section class="result" id="result"')
solo_end = saju_html.find('<div class="panel" id="panel-gunghap"')
solo = saju_html[solo_start:solo_end]
check("saju.html 에 #result · #panel-gunghap 경계 찾음", solo_start > 0 and solo_end > solo_start, (solo_start, solo_end))

TABS = [("summary", "요약"), ("talent", "성향·재능"), ("money", "돈·일·건강"), ("months", "월별·길일"), ("deep", "대운·상세")]
for key, label in TABS:
    check(f"탭 버튼 data-rtab={key} · 글자 '{label}'",
          f'data-rtab="{key}"' in solo and f'aria-controls="rtab-{key}"' in solo and f"{label}</button>" in solo, "")
    check(f"탭 패널 id=rtab-{key} · data-rtab-panel={key}",
          f'id="rtab-{key}" data-rtab-panel="{key}"' in solo, "")
check("탭 바 #solo-tabs · role=tablist · role=tab 5개",
      'id="solo-tabs"' in solo and 'role="tablist"' in solo and solo.count('role="tab"') == 5, solo.count('role="tab"'))
check("옛 목차(.rtoc__link 13개)는 solo 결과에서 제거", 'rtoc__link' not in solo and 'class="rtoc"' not in solo, "")


def panel_of(key):
    """패널 하나의 HTML 조각을 돌려준다 (다음 패널/공유 블록 전까지)."""
    start = solo.find(f'data-rtab-panel="{key}"')
    if start < 0:
        return ""
    nxt = solo.find('data-rtab-panel="', start + 10)
    tail = solo.find('<div class="share"', start)
    ends = [x for x in (nxt, tail) if x > 0]
    return solo[start:min(ends) if ends else len(solo)]


P = {k: panel_of(k) for k, _ in TABS}
check("요약 패널: 일주·일간 머리(#solo-hero-hanja · #solo-hero-ilju · #solo-hero-sub) · 한 줄 정수(#solo-summary)",
      all(x in P["summary"] for x in ['id="solo-hero-hanja"', 'id="solo-hero-ilju"', 'id="solo-hero-sub"', 'id="solo-summary"']))
check("요약 패널: 원국(#card-pillars · #pillars) · 오행(#card-elements · #element-graph) · 2027 한눈에(#card-glance · #solo-glance)",
      all(x in P["summary"] for x in ['id="card-pillars"', 'id="pillars"', 'id="card-elements"', 'id="element-graph"', 'id="card-glance"', 'id="solo-glance"']))
check("요약 패널: 겹치는 개수 막대 #elements 는 hidden · 용신 박스는 심화로 이동",
      'id="elements" hidden' in P["summary"] and 'elements-yongsin' not in P["summary"] and 'elements-yongsin' in P["deep"])
check("성향·재능 패널: 일간·근묘화실·직업 적성·왕상휴수·육친궁·평생 흐름",
      all(x in P["talent"] for x in ['id="card-master"', 'id="card-agephase"', 'id="card-jobtype"', 'id="card-season"', 'id="card-family"', 'id="card-lifetime"']))
check("돈·일·건강 패널: 재물 → 직업 → 연애 → 귀인 → 건강 차례",
      all(x in P["money"] for x in ['id="card-wealth"', 'id="card-career"', 'id="card-love"', 'id="card-companion"', 'id="card-health"'])
      and P["money"].find('id="card-wealth"') < P["money"].find('id="card-career"') < P["money"].find('id="card-love"')
      < P["money"].find('id="card-companion"') < P["money"].find('id="card-health"'))
check("월별·길일 패널: 월별 운세(#card-months) · 날마다의 길흉(#card-days)",
      'id="card-months"' in P["months"] and 'id="card-days"' in P["months"] and 'id="months"' in P["months"] and 'id="calendar-wrap"' in P["months"])
check("대운·상세 패널: 전체 사주 총평 · 대운(3단 생애) · 신살 · 용신/기신 · 합충 · 십성 · 접힌 자세한 만세력 표",
      all(x in P["deep"] for x in ['id="card-solo-total"', 'id="solo-total-head"', 'id="solo-total-list"', 'id="solo-total-final"',
                                   'id="card-daewun"', 'id="daewun-life"', 'id="daewun"', 'id="card-shensha"', 'id="shensha"', 'id="card-yongsin"',
                                   'id="elements-yongsin"', 'id="card-relations"', 'id="relations"', 'id="card-tengod"',
                                   'id="ten-god-chips"', 'id="card-manseryeok"', 'id="solo-manseryeok"']))
check("전체 사주 총평 카드가 대운·상세 맨 앞 · 전문 만세력 표는 접힌 details(자세한 만세력 표 보기) · 계산 근거 문구 없음",
      P["deep"].find('id="card-solo-total"') < P["deep"].find('id="card-daewun"')
      and '<details class="mtable-wrap" id="card-manseryeok">' in P["deep"] and '자세한 만세력 표 보기' in P["deep"]
      and '계산 근거' not in saju_html, "")
check("십성 용어 풀이는 접힘(details.glossary-wrap)", 'class="glossary-wrap"' in P["deep"] and "<details" in P["deep"])
check("카드가 제 탭 밖으로 새지 않음 (성향 카드가 돈 패널에 없음)",
      'id="card-master"' not in P["money"] and 'id="card-wealth"' not in P["talent"] and 'id="card-months"' not in P["deep"])
check("공유·다시 보기·안내·면책은 탭 밖(결과 아래) 그대로",
      all(x in solo[solo.find('<div class="share"'):] for x in ['data-mode="solo"', 'id="again-btn"', 'class="cta"', 'class="disclaimer"']))

# 보존해야 할 것
print("--- B. 정적 — 그대로 두어야 할 것 ---")
check("saju.html: topbar ← 대문으로(./) · 타로 보기(./?tab=tarot) · 달력(./?tab=calendar)",
      'id="sajuBackGate" href="./"' in saju_html and 'href="./?tab=tarot">타로 보기<' in saju_html and 'href="./?tab=calendar">달력<' in saju_html, "")
check("saju.html: 면책 문구 3개(본인·궁합·오늘) 모두 유지",
      saju_html.count("건강·재물 풀이는 참고용이며, 의료·투자·법률 판단을 대신하지 않습니다.") == 3, "")
check("saju.html: 개인정보 안내 3개 · 성별 모름 안내 3개 유지",
      saju_html.count("생년월일시는 이 기기에만 저장되며, 풀이를 요청할 때 계산값이 AI 요청으로 전달됩니다.") == 3
      and saju_html.count("성별을 ‘모름’으로 두시면 대운의 방향과 시작 나이(대운수)가 남성 기준으로 계산되니 참고만 해 주세요.") >= 3, "")
check("saju.html: 시각 모름 안내 · 자시(조자시/야자시) · 분 선택 · 저장값 불러오기 그대로",
      all(x in saju_html for x in ['id="birth-minute"', 'id="birth-hour"', 'name="jasi"', 'id="saved-line"', 'id="saved-line-edit"',
                                   'id="saved-solo-load"', 'id="example-btn"']), "")
check("saju.html: bgm.js · app.js 모듈 · viewport-fit=cover 그대로",
      '<script src="bgm.js" defer></script>' in saju_html and '<script type="module" src="app.js"></script>' in saju_html
      and 'viewport-fit=cover' in saju_html, "")
check("saju.html: manseryeok.js 직접 연결 없음(app.js 가 불러옴) · 계산 파일 무변경 확인용 존재",
      "manseryeok.js" not in saju_html and (ROOT / "manseryeok.js").exists() and (ROOT / "api" / "saju.py").exists(), "")

# ---------------------------------------------------------------------------
# C. 정적 — style.css v87 층
# ---------------------------------------------------------------------------
print("--- C. style.css — 차분한 한지 톤 · 글자 크기 ---")
v87_at = style.find("v87 — 정통사주(/saju) 차분한 5탭 개편")
blk = style[v87_at:] if v87_at > 0 else ""
check("style.css v87 절 있음", v87_at > 0, "")
check("v87 토큰: 한지·오트밀 팔레트(--paper:#f5f0e5 · --paper-light:#fffdf8 · --gold:#96702a)",
      all(x in blk for x in ["--paper: #f5f0e5", "--paper-light: #fffdf8", "--gold: #96702a", "--ink: #251f18"]), "")
check("v87: 본문 14.5px / 줄간격 1.68 · html 16px",
      "font-size: 14.5px" in blk and "line-height: 1.68" in blk and "html { font-size: 16px; }" in blk, "")
check("v87: 카드 제목 15.5px · 소제목 10.5px · 탭 12.5px · 탭 바 고정(sticky)",
      "font-size: 15.5px" in blk and "font-size: 12.5px" in blk and "position: sticky;" in blk, "")
check("v87: 그림자 최소(--shadow: none · --shadow-lg: none) · 카드 헤어라인 1px",
      "--shadow: none" in blk and "--shadow-lg: none" in blk and "border: 1px solid var(--line)" in blk, "")
check("v87: 결과 나오면 대문 머리글 숨김(body.has-result .hero)", "body.has-result .hero { display: none; }" in blk, "")
check("v87: 탭 패널 scroll-margin-top = 상단바 + 탭 바", ".rtab-panel { scroll-margin-top: calc(var(--topbar-h, 52px) + 58px); }" in blk, "")
check("기존 검사용 규칙 유지: .topbar sticky · .topbar__link · .eg-count",
      ".topbar {\n  display: flex;" in style and "position: sticky;" in style and ".topbar__link {" in style and ".eg-count" in style, "")

# ---------------------------------------------------------------------------
# D. 정적 — app.js
# ---------------------------------------------------------------------------
print("--- D. app.js — 탭 동작 · 요약 머리 · 한눈에 · 만세력 표 ---")
check("app.js: SOLO_TABS 5개 · selectSoloTab · initSoloTabs",
      "const SOLO_TABS = ['summary', 'talent', 'money', 'months', 'deep'];" in app_js
      and "function selectSoloTab(" in app_js and "function initSoloTabs(" in app_js, "")
check("app.js: ?tab= 딥링크 읽기 · 탭 클릭 시 주소 갱신",
      "new URLSearchParams(window.location.search).get('tab')" in app_js and "url.searchParams.set('tab', want)" in app_js, "")
check("app.js: renderSoloHero · renderSoloGlance · renderSoloTotal · renderManseryeok 정의 + render()에서 호출",
      all(x in app_js for x in ["function renderSoloHero(", "function renderSoloGlance(", "function renderSoloTotal(", "function renderManseryeok(",
                                "renderSoloHero(result);", "renderSoloGlance(ctx);", "renderSoloTotal(ctx);", "renderManseryeok(ctx);"]), "")
check("app.js: 결과 그릴 때 body.has-result · 상단바 높이 --topbar-h 측정",
      "document.body.classList.add('has-result');" in app_js and "setProperty('--topbar-h'" in app_js, "")
check("app.js: 성향 한 줄·한눈에·표 문구 — 좋은 달/조심할 달/본명년 · 전문 만세력 행 이름",
      all(x in app_js for x in ["좋은 달", "조심할 달", "본명년", "양력 생일", "음력 생일", "절기 기준", "자시 기준", "신강 · 신약", "용신 · 희신 · 기신", "세운"]), "")
check("app.js: 계산 함수(manseryeok.js·contents.js) 수정 없음 — import 그대로",
      "computeSaju, analyzeChart, computeSewun, computeMonthly, computeAuspiciousDays" in app_js, "")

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
        super().do_GET()

    def log_message(self, *args):
        pass


TAB_INFO = r"""() => {
  const bar = document.getElementById('solo-tabs');
  const rb = bar.querySelector('.rtabs');
  const btns = [...bar.querySelectorAll('[data-rtab]')];
  return {
    labels: btns.map(b => b.textContent.trim()),
    active: btns.filter(b => b.classList.contains('is-active')).map(b => b.dataset.rtab),
    selected: btns.filter(b => b.getAttribute('aria-selected') === 'true').map(b => b.dataset.rtab),
    roles: btns.map(b => b.getAttribute('role')),
    overflow: rb.scrollWidth - rb.clientWidth,
    clipped: btns.filter(b => b.scrollWidth > b.clientWidth + 1).map(b => b.textContent.trim()),
    visible: [...document.querySelectorAll('#result [data-rtab-panel]')].filter(p => !p.hidden).map(p => p.dataset.rtabPanel),
    search: location.search,
    sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth,
    scrollH: document.documentElement.scrollHeight,
  };
}"""

PANEL_GEOM = r"""(key) => {
  const R = el => { const r = el.getBoundingClientRect(); return {t:r.top,b:r.bottom,l:r.left,r:r.right,w:r.width,h:r.height}; };
  const hides = el => { const s = getComputedStyle(el); return s.display === 'none' || s.visibility === 'hidden'; };
  /* 닫힌 details(월별 카드·날짜 카드) 안쪽은 화면에 그려지지 않는다 — geometry 검사에서 뺀다 */
  const closed = el => { const d = el.closest('details'); if (!d || d.open) return false; const sm = el.closest('summary'); return !(sm && sm.parentElement === d); };
  const skip = el => hides(el) || closed(el);
  const panel = document.querySelector(`#result [data-rtab-panel="${key}"]`);
  const cards = [...panel.children].filter(el => el.classList.contains('card') && !skip(el));
  const rects = cards.map(el => ({ id: el.id || el.className, ...R(el) }));
  let cardOverlap = 0;
  for (let i = 0; i < rects.length; i++) for (let j = i + 1; j < rects.length; j++) {
    const a = rects[i], b = rects[j];
    if (Math.min(a.b, b.b) - Math.max(a.t, b.t) > 0.5 && Math.min(a.r, b.r) - Math.max(a.l, b.l) > 0.5) cardOverlap++;
  }
  const pr = R(panel);
  const outside = [];
  for (const el of panel.querySelectorAll('*')) {
    if (skip(el)) continue;
    const r = el.getBoundingClientRect();
    if (r.width === 0 && r.height === 0) continue;
    if (r.right > pr.r + 1.5 || r.left < pr.l - 1.5) outside.push((el.id || el.className || el.tagName).toString().slice(0, 40));
    if (r.right > innerWidth + 1 || r.left < -1) outside.push('viewport:' + (el.id || el.className || el.tagName).toString().slice(0, 30));
  }
  let insideOverflow = 0;
  for (const el of [panel, ...panel.querySelectorAll('*')]) {
    if (hides(el)) continue;
    if (el.scrollWidth > el.clientWidth + 2 && getComputedStyle(el).overflowX === 'visible') insideOverflow++;
  }
  const contentBottom = Math.max(...[...panel.querySelectorAll('*')].filter(e => !skip(e)).map(e => e.getBoundingClientRect().bottom), pr.t);
  return { n: cards.length, ids: rects.map(r => r.id), cardOverlap, outside: outside.slice(0, 6),
           insideOverflow, panelH: Math.round(pr.h), contentBottom: Math.round(contentBottom), panelBottom: Math.round(pr.b),
           panelLeft: Math.round(pr.l), panelRight: Math.round(pr.r) };
}"""

STICKY_GEOM = r"""() => {
  const tb = document.querySelector('.topbar').getBoundingClientRect();
  const bar = document.getElementById('solo-tabs').getBoundingClientRect();
  const key = document.querySelector('#solo-tabs [aria-selected="true"]').dataset.rtab;
  const panel = document.querySelector(`#result [data-rtab-panel="${key}"]`);
  const firstCard = panel.querySelector('.card').getBoundingClientRect();
  const inner = panel.querySelector('.card__title, .hero-ilju__hanja, .master, .hero-ilju__title').getBoundingClientRect();
  return { tbT: tb.top, tbB: tb.bottom, barT: bar.top, barB: bar.bottom,
           cardT: firstCard.top, innerT: inner.top, y: Math.round(scrollY),
           barPos: getComputedStyle(document.getElementById('solo-tabs')).position };
}"""

FONT_INFO = r"""() => {
  const cs = sel => { const el = document.querySelector(sel); if (!el) return null; const s = getComputedStyle(el); return { fs: parseFloat(s.fontSize), lh: s.lineHeight, color: s.color }; };
  return {
    body: cs('body'), cardTitle: cs('.card__title'), eyebrow: cs('.card__eyebrow'), factsValue: cs('.facts__value'),
    essence: cs('.essence'), heroTitle: cs('.hero-ilju__title'), pillarHanja: cs('.pillar__hanja'), rtab: cs('.rtab'),
    owner: cs('.result__owner'), lead: cs('.section__lead'), disclaimer: cs('.disclaimer'),
    html: parseFloat(getComputedStyle(document.documentElement).fontSize),
    heroDisplay: getComputedStyle(document.querySelector('.hero')).display,
  };
}"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", default=os.environ.get("V87_SHOTS", ""))
    args = ap.parse_args()
    if args.shots:
        os.makedirs(args.shots, exist_ok=True)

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

    shots = args.shots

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
        print("--- E. 5탭 전환 · 겹침 0 · 가로 넘침 0 (390×844 · 390×740 · 1280×800) ---")
        # ------------------------------------------------------------------
        for w, h in ((390, 844), (390, 740), (1280, 800)):
            tag = f"{w}×{h}"
            ctx = make_ctx(browser, w, h, SEED_1967)
            page = ctx.new_page()
            attach(page)
            page.goto(base + "/saju", wait_until="load")
            page.wait_for_timeout(1200)

            t0 = page.evaluate(TAB_INFO)
            check_b(f"{tag}: 탭 5개 이름 = 요약·성향·재능·돈·일·건강·월별·길일·대운·상세",
                    t0["labels"] == ["요약", "성향·재능", "돈·일·건강", "월별·길일", "대운·상세"], t0["labels"])
            check_b(f"{tag}: role=tab 5개 · 기본은 요약 하나만 보임",
                    t0["roles"] == ["tab"] * 5 and t0["visible"] == ["summary"] and t0["active"] == ["summary"] and t0["selected"] == ["summary"], t0)
            check_b(f"{tag}: 탭 글자 잘림 없음 · 탭 줄 가로 넘침 0 · 페이지 가로 넘침 0",
                    not t0["clipped"] and t0["overflow"] <= 0 and t0["sw"] <= t0["cw"], (t0["clipped"], t0["overflow"], t0["sw"], t0["cw"]))
            check_b(f"{tag}: 세로 스크롤 12,000px 미만(기존 32,000px 벽 → 5탭)", t0["scrollH"] < 12000, t0["scrollH"])

            f0 = page.evaluate(FONT_INFO)
            check_b(f"{tag}: 본문 14.5px · 줄간격 1.6~1.75 · html 16px",
                    abs(f0["body"]["fs"] - 14.5) < 0.01 and 1.6 <= float(f0["body"]["lh"].replace("px", "")) / f0["body"]["fs"] <= 1.75 and abs(f0["html"] - 16) < 0.01, f0["body"])
            check_b(f"{tag}: 카드 제목 15.5px · 일주 제목 15.5px · 소제목 10.5px(9.5~12) · 탭 12.5px(11.5~13)",
                    abs(f0["cardTitle"]["fs"] - 15.5) < 0.01 and abs(f0["heroTitle"]["fs"] - 15.5) < 0.01
                    and 9.5 <= f0["eyebrow"]["fs"] <= 12 and 11.5 <= f0["rtab"]["fs"] <= 13.5, f0)
            check_b(f"{tag}: 본문 14.5px 안팎(13.5~15) — 항목 값·정수 · 원국 한자 26~28px",
                    13.5 <= f0["factsValue"]["fs"] <= 15 and 13.5 <= f0["essence"]["fs"] <= 15 and 26 <= f0["pillarHanja"]["fs"] <= 28, f0)
            check_b(f"{tag}: 결과가 나오면 대문 머리글(.hero) 숨김", f0["heroDisplay"] == "none", f0["heroDisplay"])

            for key, label in TABS:
                page.evaluate("(k) => document.querySelector(`#solo-tabs [data-rtab=\"${k}\"]`).click()", key)
                page.wait_for_timeout(350)
                ti = page.evaluate(TAB_INFO)
                ok_nav = ti["visible"] == [key] and ti["active"] == [key] and ti["selected"] == [key]
                ok_url = ("tab=" not in ti["search"]) if key == "summary" else (f"tab={key}" in ti["search"])
                check_b(f"{tag}: '{label}' 클릭 → 그 패널만 보임 · aria-selected · 주소 ?tab={key if key != 'summary' else '(없음)'}",
                        ok_nav and ok_url, (ti["visible"], ti["active"], ti["search"]))
                g = page.evaluate(PANEL_GEOM, key)
                check_b(f"{tag}: '{label}' 가로 넘침 0 · 카드 {g['n']}장 겹침 0 · 패널 밖 요소 0",
                        ti["sw"] <= ti["cw"] and g["cardOverlap"] == 0 and g["n"] >= 1 and not g["outside"] and g["insideOverflow"] == 0
                        and g["contentBottom"] <= g["panelBottom"] + 2, g)

                # 위에 붙은 상단바 + 탭 바가 본문을 덮지 않는지 (패널 맨 위로 스크롤해 확인)
                page.evaluate("(k) => document.querySelector(`#result [data-rtab-panel=\"${k}\"]`).scrollIntoView({block:'start'})", key)
                page.wait_for_timeout(420)
                s = page.evaluate(STICKY_GEOM)
                check_b(f"{tag}: '{label}' 스크롤해도 상단바({round(s['tbB'])}px)·탭 바({round(s['barT'])}~{round(s['barB'])}px)가 본문(첫 글자 {round(s['innerT'])}px)과 겹침 0",
                        s["barPos"] == "sticky" and s["tbB"] <= s["barT"] + 0.6 and s["barB"] <= s["cardT"] + 0.6 and s["barB"] <= s["innerT"] + 0.6,
                        s)
                page.evaluate("() => window.scrollTo(0, 0)")
                page.wait_for_timeout(120)
                shot(page, f"v87_{tag.replace('×', 'x')}_{key}.png")

            ctx.close()

        # ------------------------------------------------------------------
        print("--- F. 요약 탭 내용 · 딥링크 · 키보드 (390×844) ---")
        # ------------------------------------------------------------------
        ctx = make_ctx(browser, 390, 844, SEED_1967)
        page = ctx.new_page()
        attach(page)
        page.goto(base + "/saju", wait_until="load")
        page.wait_for_timeout(1200)
        d = page.evaluate("""() => {
          const t = id => (document.getElementById(id) || {}).textContent || '';
          const q = s => document.querySelector(s);
          return {
            hanja: t('solo-hero-hanja').trim(), title: t('solo-hero-ilju'), sub: t('solo-hero-sub'), summary: t('solo-summary'),
            hanjaSpans: [...document.querySelectorAll('#solo-hero-hanja span')].map(s => s.textContent + '|' + s.className),
            glance: t('solo-glance'), glanceTitle: t('glance-title'),
            glanceMonths: [...document.querySelectorAll('#solo-glance .glance__month')].map(e => e.textContent.trim()),
            pillars: document.querySelectorAll('#pillars .pillar').length,
            elBars: q('#element-graph .elgraph__bar') ? q('#element-graph .elgraph__bar').children.length : 0,
            elRowsShown: q('#elements') ? !q('#elements').hidden && getComputedStyle(q('#elements')).display !== 'none' : true,
            elSummary: t('elements-summary').slice(0, 30),
          };
        }""")
        check_b("요약: 일주 두 글자(辛·未) 오행 색(el--금 · el--토) + '辛未일 · 신미일' + 성향 한 줄",
                d["hanja"] == "辛未" and "el--금" in " ".join(d["hanjaSpans"]) and "el--토" in " ".join(d["hanjaSpans"])
                and d["title"].startswith("辛未일 · 신미일") and len(d["sub"]) > 6, (d["hanja"], d["hanjaSpans"], d["title"], d["sub"]))
        check_b("요약: 한 줄 정수(#solo-summary)에 일주·중심 기운·신강약·채우는 기운",
                "신미일" in d["summary"] and "중심 기운" in d["summary"] and "나를 채우는 기운" in d["summary"], d["summary"])
        check_b("요약: 원국 4기둥 · 오행 막대 5칸 · 중복 개수 막대는 숨김 · 설명 한 줄",
                d["pillars"] == 4 and d["elBars"] == 5 and d["elRowsShown"] is False and len(d["elSummary"]) > 10, d)
        check_b("요약: '2027 丁未년 한눈에' — 세운 간지·십성 · 2027년 새해의 결(v94.2) · 좋은 달 · 조심할 달 · 본명년 안내",
                "2027 丁未년 한눈에" in d["glanceTitle"] and "丁未년" in d["glance"] and "편관" in d["glance"]
                and "2027년 새해의 결" in d["glance"] and "좋은 달" in d["glance"] and "조심할 달" in d["glance"]
                and "본명년" in d["glance"] and len(d["glanceMonths"]) >= 4, (d["glanceTitle"], d["glance"][:200], d["glanceMonths"]))
        shot(page, "v87_summary_top_390x844.png")
        shot(page, "v87_summary_full_390x844.png", full=True)

        # 대운·상세 — 전체 사주 총평 · 3단 생애 대운 · 쉬운 대운 9줄 · 접힌 자세한 만세력 표 · 용신 · 신살
        page.evaluate("() => document.querySelector('#solo-tabs [data-rtab=\"deep\"]').click()")
        page.wait_for_timeout(350)
        dd = page.evaluate("""() => {
          const q = s => document.querySelector(s);
          const det = q('#card-manseryeok');
          const life = [...document.querySelectorAll('#daewun-life .lifechap')].map(e => ({
            kind: e.dataset.kind, tag: e.querySelector('.lifechap__tag').innerText.replace(/\\s+/g, ' ').trim(),
            head: (e.querySelector('.lifechap__head') || {}).innerText || '', body: (e.querySelector('.lifechap__body') || {}).innerText || '',
            tip: (e.querySelector('.lifechap__tip') || {}).innerText || '' }));
          const drows = [...document.querySelectorAll('#daewun .daewun__row')].map(e => ({
            cls: e.className, top: e.querySelector('.daewun__top').innerText.replace(/\\s+/g, ' ').trim(),
            plain: e.querySelector('.daewun__plain').innerText.trim(), gods: e.querySelector('.daewun__gods').textContent.trim() }));
          return { yong: (q('#elements-yongsin') || {}).textContent || '', shensha: document.querySelectorAll('#shensha li').length,
                   daewun: drows.length, rel: document.querySelectorAll('#relations li').length,
                   chips: document.querySelectorAll('#ten-god-chips .chip').length,
                   glossaryOpen: (q('.glossary-wrap') || {}).open === true,
                   gloss: q('.glossary-wrap summary') ? q('.glossary-wrap summary').textContent.trim() : '',
                   detOpen: det ? det.open : null, detTag: det ? det.tagName : '', detSum: det ? det.querySelector('summary').textContent.trim() : '',
                   detInDeep: !!(det && det.closest('#rtab-deep')),
                   totalVisible: !!q('#card-solo-total') && q('#card-solo-total').offsetParent !== null && q('#card-solo-total').getBoundingClientRect().height > 150,
                   totalHead: (q('#solo-total-head') || {}).innerText || '',
                   totalItems: [...document.querySelectorAll('#solo-total-list li')].map(e => e.innerText.replace(/\\s+/g, ' ').trim()),
                   totalFinal: (q('#solo-total-final') || {}).innerText || '',
                   firstCard: q('#rtab-deep').firstElementChild ? q('#rtab-deep').firstElementChild.id : '',
                   life, drows };
        }""")
        check_b("대운·상세: 맨 위 '전체 사주 총평' 카드 — 일주·기질 · 신강·신약·용신 · 지금 대운 · 2027 정미년 · 평생 한 줄",
                dd["totalVisible"] and dd["firstCard"] == "card-solo-total" and "辛未일" in dd["totalHead"] and len(dd["totalItems"]) >= 4
                and any("내 일주·기질" in x for x in dd["totalItems"]) and any("신강·신약·용신" in x for x in dd["totalItems"])
                and any("지금 대운" in x for x in dd["totalItems"]) and any("2027 정미년" in x for x in dd["totalItems"])
                and "섬세하지만" in dd["totalFinal"] and "평생의 버팀목" in dd["totalFinal"],
                (dd["totalHead"], dd["totalItems"], dd["totalFinal"]))
        check_b("대운·상세: 3단 생애 card — 지나온 때 · 지금 · 앞으로 오는 때 · 지금 당장 챙길 한 줄",
                [x["kind"] for x in dd["life"]] == ["past", "now", "next"]
                and "戊戌" in dd["life"][0]["tag"] and dd["life"][0]["head"] and dd["life"][0]["body"]
                and "지금" in dd["life"][1]["tag"] and "丁酉" in dd["life"][1]["tag"]
                and dd["life"][1]["head"] == "밖의 압박이 세지만 내 힘으로 버티며 다지는 10년"
                and "지금 당장 챙길 한 줄" in dd["life"][1]["tip"] and len(dd["life"][1]["body"]) > 10
                and "2028년부터" in dd["life"][2]["tag"] and "丙申" in dd["life"][2]["tag"]
                and dd["life"][2]["head"] == "공식 자리와 안정이 서되, 경쟁·지출은 조심할 10년", dd["life"])
        check_b("대운 9줄: 쉬운 한 줄(십성 용어 없이) + 작은 괄호 십성 + 지금·다음 배지",
                dd["daewun"] == 9 and all(len(r["plain"]) >= 10 for r in dd["drows"])
                and all(("(" in r["gods"] and ")" in r["gods"]) for r in dd["drows"])
                and "지금" in dd["drows"][5]["top"] and "daewun__row--now" in dd["drows"][5]["cls"]
                and "다음" in dd["drows"][6]["top"] and dd["drows"][5]["plain"] == "밖의 압박이 세지만 내 힘으로 버티며 다지는 10년"
                and "편관" not in dd["drows"][5]["plain"] and "비견" not in dd["drows"][5]["plain"], dd["drows"])
        check_b("자세한 만세력 표: 접힌 details(자세한 만세력 표 보기) — 열기 전에는 닫힘 · 계산 근거 문구 없음",
                dd["detTag"] == "DETAILS" and dd["detOpen"] is False and dd["detInDeep"] and dd["detSum"] == "자세한 만세력 표 보기"
                and "계산 근거" not in saju_html, (dd["detTag"], dd["detOpen"], dd["detSum"]))
        page.evaluate("() => { const d = document.getElementById('card-manseryeok'); if (d) d.open = true; }")
        page.wait_for_timeout(250)
        dd2 = page.evaluate("""() => [...document.querySelectorAll('#solo-manseryeok .facts__row')].map(r => ({
            l: r.querySelector('.facts__label').textContent.trim(), v: r.querySelector('.facts__value').textContent.trim(),
            lh: Math.round(r.querySelector('.facts__label').getBoundingClientRect().height),
            vw: Math.round(r.querySelector('.facts__value').getBoundingClientRect().width) }))""")
        labels = [r["l"] for r in dd2]
        check_b("대운·상세: 자세한 만세력 표를 펼치면 10줄 — 양력·음력 생일 · 절기 기준 · 자시 기준 · 일간 · 월령 · 신강·신약 · 대운 · 용신·희신·기신 · 세운",
                labels == ["양력 생일", "음력 생일", "절기 기준", "자시 기준", "일간", "월령", "신강 · 신약", "대운", "용신 · 희신 · 기신", "세운"], labels)
        vals = {r["l"]: r["v"] for r in dd2}
        check_b("대운·상세: 만세력 값 — 1967년 3월 8일 11시 00분 · 음력 1967년 1월 28일 · 조자시 · 입춘 2월 4일 · 경칩 3월 6일",
                vals.get("양력 생일") == "1967년 3월 8일 · 11시 00분" and vals.get("음력 생일") == "1967년 1월 28일"
                and vals.get("자시 기준", "").startswith("조자시") and "입춘 2월 4일" in vals.get("절기 기준", "")
                and "경칩 3월 6일" in vals.get("절기 기준", ""), vals)
        check_b("대운·상세: 만세력 값 — 일간 辛·금 · 신약 30% · 역행 1세 시작 · 용신 금·토 · 세운 2027 丁未",
                vals.get("일간", "").startswith("辛신") and "쇠(金)" in vals.get("일간", "")
                and "신약" in vals.get("신강 · 신약", "") and "30%" in vals.get("신강 · 신약", "")
                and "역행" in vals.get("대운", "") and "1세 시작" in vals.get("대운", "")
                and "용신 금·토" in vals.get("용신 · 희신 · 기신", "") and "2027 丁未년" in vals.get("세운", ""), vals)
        check_b("대운·상세: 만세력 표 — 라벨·값 두 칸이 나란히(라벨 한 줄, 값 폭 150px 이상) · 표가 패널 밖으로 안 넘침",
                all(r["vw"] >= 150 and r["lh"] <= 44 for r in dd2), dd2)
        check_b("대운·상세: 용신·기신 박스 내용(용신·희신·기신 + 까닭) · 신살 · 대운 행 · 합충 · 십성 5칸",
                "용신" in dd["yong"] and "기신" in dd["yong"] and dd["shensha"] >= 1 and dd["daewun"] >= 6
                and dd["rel"] >= 1 and dd["chips"] == 5, (dd["yong"][:80], dd["shensha"], dd["daewun"], dd["rel"], dd["chips"]))
        check_b("대운·상세: 십성 용어 풀이는 접힌 채(details) — 눌러야 펼쳐짐", dd["glossaryOpen"] is False and "십성" in dd["gloss"], (dd["glossaryOpen"], dd["gloss"]))
        page.locator(".glossary-wrap summary").click()
        page.wait_for_timeout(200)
        check_b("대운·상세: '십성 다섯 이름 풀어 보기' 누르면 5줄 펼쳐짐", page.evaluate("() => document.querySelector('.glossary-wrap').open && document.querySelectorAll('.glossary li').length === 5"), "")
        page.locator(".glossary-wrap summary").click()
        page.wait_for_timeout(150)
        shot(page, "v87_deep_top_390x844.png")
        shot(page, "v87_deep_full_390x844.png", full=True)

        # 딥링크 ?tab=deep / ?tab=money
        page.goto(base + "/saju?tab=deep", wait_until="load")
        page.wait_for_timeout(1100)
        tdeep = page.evaluate(TAB_INFO)
        check_b("딥링크 /saju?tab=deep → 대운·상세 패널 하나만 보임 · aria-selected · 주소 유지",
                tdeep["visible"] == ["deep"] and tdeep["selected"] == ["deep"] and "tab=deep" in tdeep["search"], tdeep)
        page.goto(base + "/saju?tab=money", wait_until="load")
        page.wait_for_timeout(1100)
        tmoney = page.evaluate(TAB_INFO)
        check_b("딥링크 /saju?tab=money → 돈·일·건강 패널 하나만 보임", tmoney["visible"] == ["money"] and tmoney["selected"] == ["money"], tmoney)
        shot(page, "v87_money_top_390x844.png")
        shot(page, "v87_money_full_390x844.png", full=True)

        # 좌우 화살표 키
        page.goto(base + "/saju", wait_until="load")
        page.wait_for_timeout(1100)
        page.locator("#rtabbtn-summary").focus()
        page.keyboard.press("ArrowRight")
        page.wait_for_timeout(250)
        kb = page.evaluate(TAB_INFO)
        focused = page.evaluate("() => document.activeElement && document.activeElement.dataset.rtab")
        check_b("키보드 →(ArrowRight): 요약 → 성향·재능 으로 이동 · 그 버튼에 초점",
                kb["active"] == ["talent"] and kb["visible"] == ["talent"] and focused == "talent", (kb["active"], focused))
        page.keyboard.press("End")
        page.wait_for_timeout(250)
        ke = page.evaluate(TAB_INFO)
        check_b("키보드 End: 대운·상세로 이동", ke["active"] == ["deep"] and ke["visible"] == ["deep"], ke["active"])
        page.keyboard.press("Home")
        page.wait_for_timeout(250)
        kh = page.evaluate(TAB_INFO)
        check_b("키보드 Home: 요약으로 돌아옴 · 주소에서 tab 제거", kh["active"] == ["summary"] and "tab=" not in kh["search"], (kh["active"], kh["search"]))
        ctx.close()

        # ------------------------------------------------------------------
        print("--- G. 첫 방문(저장값 없음) — 머리글 + 입력 폼 · 탭 감춤 ---")
        # ------------------------------------------------------------------
        ctx = make_ctx(browser, 390, 844, SEED_NO_BANNER)
        page = ctx.new_page()
        attach(page)
        page.goto(base + "/saju", wait_until="load")
        page.wait_for_timeout(900)
        e = page.evaluate("""() => ({
          hero: getComputedStyle(document.querySelector('.hero')).display,
          resultHidden: document.getElementById('result').hidden,
          tabsHidden: !!(document.getElementById('solo-tabs').closest('[hidden]')),
          formVisible: !!document.getElementById('saju-form').offsetParent,
          sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth,
          inputFs: parseFloat(getComputedStyle(document.getElementById('name')).fontSize),
          selectFs: parseFloat(getComputedStyle(document.getElementById('birth-year')).fontSize),
          topbarH: Math.round(document.querySelector('.topbar').getBoundingClientRect().height),
          btn: document.getElementById('submit-btn').getBoundingClientRect().height,
        })""")
        check_b("첫 방문: 머리글 보임 · 결과 감춤 · 입력 폼 열림 · 탭은 결과 안이라 안 보임",
                e["hero"] != "none" and e["resultHidden"] is True and e["tabsHidden"] is True and e["formVisible"] is True, e)
        check_b("첫 방문: 가로 넘침 0 · 입력칸 글자 16px(iOS 확대 방지) · 버튼 높이 44px 이상",
                e["sw"] <= e["cw"] and e["inputFs"] >= 16 and e["selectFs"] >= 16 and e["btn"] >= 44, e)
        shot(page, "v87_empty_top_390x844.png")

        # 예시로 채워 제출 → 결과(요약) 나옴 · '예시' 배지
        page.locator("#example-btn").click()
        page.wait_for_timeout(300)
        page.locator("#submit-btn").click()
        page.wait_for_timeout(1100)
        ex = page.evaluate("""() => ({
          hidden: document.getElementById('result').hidden, flag: !document.getElementById('result-example').hidden,
          hero: getComputedStyle(document.querySelector('.hero')).display,
          visible: [...document.querySelectorAll('#result [data-rtab-panel]')].filter(p => !p.hidden).map(p => p.dataset.rtabPanel),
          title: document.getElementById('solo-hero-ilju').textContent,
        })""")
        check_b("예시 제출: 결과 보임 · '예시' 배지 · 요약 탭 · 머리글 접힘 · 일주 제목 채워짐",
                ex["hidden"] is False and ex["flag"] is True and ex["hero"] == "none" and ex["visible"] == ["summary"] and "일" in ex["title"], ex)
        shot(page, "v87_example_result_390x844.png")
        ctx.close()

        # ------------------------------------------------------------------
        print("--- H. 궁합·오늘의 운세 패널도 같은 결(축소)로 그대로 동작 ---")
        # ------------------------------------------------------------------
        ctx = make_ctx(browser, 390, 844, SEED_1967)
        page = ctx.new_page()
        attach(page)
        page.goto(base + "/saju?mode=gunghap", wait_until="load")
        page.wait_for_timeout(900)
        g = page.evaluate("""() => ({
          visible: !document.getElementById('panel-gunghap').hidden,
          sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth,
          btn: document.getElementById('gunghap-submit').getBoundingClientRect().height,
          fs: parseFloat(getComputedStyle(document.querySelector('#gunghap-form .field__label')).fontSize),
        })""")
        check_b("/saju?mode=gunghap: 궁합 패널 열림 · 가로 넘침 0 · 버튼 44px 이상", g["visible"] and g["sw"] <= g["cw"] and g["btn"] >= 44, g)
        page.locator("#gunghap-example").click()
        page.wait_for_timeout(300)
        page.locator("#gunghap-submit").click()
        page.wait_for_timeout(1100)
        gr = page.evaluate("""() => ({
          result: !document.getElementById('gunghap-result').hidden,
          sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth,
          score: (document.getElementById('gh-score') || {}).textContent,
        })""")
        check_b("궁합 예시 제출: 점수 결과 보임 · 가로 넘침 0", gr["result"] and gr["sw"] <= gr["cw"] and len(gr["score"]) > 0, gr)

        page.goto(base + "/saju?mode=today", wait_until="load")
        page.wait_for_timeout(1000)
        tday = page.evaluate("""() => ({
          visible: !document.getElementById('panel-today').hidden,
          sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth,
          ganji: (document.querySelector('#today-ganji .today-ganji__ko') || {}).textContent || '',
        })""")
        check_b("/saju?mode=today: 오늘의 운세 패널 열림 · 오늘 간지 보임 · 가로 넘침 0",
                tday["visible"] and tday["sw"] <= tday["cw"] and len(tday["ganji"]) > 0, tday)
        shot(page, "v87_today_390x844.png")
        ctx.close()

        # ------------------------------------------------------------------
        print("--- I. 1280×800 큰 화면 ---")
        # ------------------------------------------------------------------
        ctx = make_ctx(browser, 1280, 800, SEED_1967)
        page = ctx.new_page()
        attach(page)
        page.goto(base + "/saju", wait_until="load")
        page.wait_for_timeout(1100)
        desk = page.evaluate("""() => ({
          pageW: Math.round(document.querySelector('.page').getBoundingClientRect().width),
          sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth,
          barW: Math.round(document.getElementById('solo-tabs').getBoundingClientRect().width),
        })""")
        check_b("1280×800: 한 단(max-width 34rem=544px) · 가로 넘침 0 · 탭 바가 단 폭과 같음",
                abs(desk["pageW"] - 544) <= 2 and desk["sw"] <= desk["cw"] and abs(desk["barW"] - desk["pageW"]) <= 2, desk)
        shot(page, "v87_summary_1280x800.png")
        shot(page, "v87_summary_full_1280x800.png", full=True)
        ctx.close()

        real_console_errors = [e for e in console_errors if "503" not in e]
        check_b("콘솔 오류(console.error) 0건", len(real_console_errors) == 0, real_console_errors[:3])
        check_b("페이지 오류(pageerror) 0건", len(page_errors) == 0, page_errors[:3])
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
