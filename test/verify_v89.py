#!/usr/bin/env python3
"""v90 검증 — 상단 3탭바 폐지 → 2027 정미년 단일 배너 · 해 넘김·기신 모순 수정 ·
근묘화실 '내 인생 네 시절' · 카드 뒷면 가득 채우기.

정적:
  sw.js CACHE_NAME = 'saju-web-v96.2' · index.html/saju.html 푸터 v90 · README v90 절
  index.html — `.mtabs`/`.mtab` 3버튼 탭바 없음(오늘 사주·타로 | 2027년 운세 | 정통 사주)
               제목 <h1> 안 #headerHomeLink(마음을 읽는 사주타로) → 대문(#viewGate)
               제목 바로 아래 #topNyBanner ('🐑 2027 정미년 신년운세 · 1년 전체 흐름 보기')
               대문 #gateNy 는 g-masthead 안(g-hero 위) 하나뿐 · 아래쪽 중복 배너 없음
               대문 📜 정통 사주 링크(a.g-saju href=./saju) · 안쪽 상단 hist-link--saju
               showView: 2027 영역(운세·달력)에서는 #topNyBanner 감춤 · 첫 페인트 CSS
  카드 뒷면 — .stack-card/.fan-back/.card-back img object-fit: cover · ::after ✦ 없음
  app.js — analyzeChart currentYear = READING_YEAR (2026년 丙午年 잔존 수정)
  manseryeok.js — johuAdviceText (기신 오행을 권하는 조후 문장 금지)
  contents.js — 안 쓰던 SAMPLE.year2026(2026년 병오년) 삭제
  saju.html — 근묘화실 카드 제목 '사주로 읽어 보는 내 인생의 네 시절' · 교과서 설명/중복 안내 없음
브라우저(390×844 · 390×740 · 1280×800):
  대문: 2027 단일 배너가 제목 바로 아래 · 🔮 3탭바 없음 · 정통 사주 버튼 보임 · 가로 넘침 0
  배너 클릭 → #viewNewyear(1년 전체 운세 먼저) · 상단 배너 숨김 · 🏠 대문으로 복귀
  안쪽(/?tab=tarot): 2027 배너 보임(46~50px · 전체 폭) · 제목 클릭 → 대문 · 배너 클릭 → 2027
  /saju 링크(대문) → /saju 이동 · ← 대문으로 보임
  카드 뒷면(더미·카드판)이 크림 띠 없이 카드 테두리 안을 가득 채움
  /saju 대운·상세: 용신·기신 상자가 2027년(丁未년) · 기신(화·목)을 권하지 않음 · 2026년/丙午 없음
  /saju 성향·재능: 근묘화실 카드 — 네 시절(어린 시절·청년기·중년기·말년기) 직접 이야기 · 중복 안내 0
           시각 모름: 말년기 칸 안 한 줄 · 아래 중복 문단 없음
  가로 넘침 0 · 콘솔 오류 0 · 페이지 오류 0

실행:
    python3 test/verify_v90.py [--shots /workspace/downloads/saju-v90-verify]
환경변수 CHROME 에 크로미움 실행 파일 경로를 줄 수 있다.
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


# ---------------------------------------------------------------------------
# 0. 정적 확인 — 버전 표기
# ---------------------------------------------------------------------------
sw = (ROOT / "sw.js").read_text(encoding="utf-8")
idx = (ROOT / "index.html").read_text(encoding="utf-8")
saju_html = (ROOT / "saju.html").read_text(encoding="utf-8")
style = (ROOT / "style.css").read_text(encoding="utf-8")
app_js = (ROOT / "app.js").read_text(encoding="utf-8")
man = (ROOT / "manseryeok.js").read_text(encoding="utf-8")
contents_js = (ROOT / "contents.js").read_text(encoding="utf-8")
readme = (ROOT / "README.md").read_text(encoding="utf-8")
head_html = idx[:idx.find("</head>")]

print("--- 0. 버전 표기 (v90) ---")
check("sw.js CACHE_NAME = 'saju-web-v96.2'", "const CACHE_NAME = 'saju-web-v96.2';" in sw, sw[:120])
check("sw.js 예전 이름(saju-web-v88) 없음", "saju-web-v88" not in sw, "")
check("index.html 푸터에 v96.2 표기", re.search(r"site-foot.*?v96\.2", idx) is not None, "")
check("saju.html 푸터에 v96.2 표기", re.search(r'<footer class="footer">.*?v96\.2', saju_html, re.S) is not None, "")
check("README v90 절 추가", "v90 — 네 기둥 직언 유추" in readme and "saju-web-v94" in readme and "v89 — 상단 3탭바 폐지 → 2027 정미년 단일 배너" in readme, "")

# ---------------------------------------------------------------------------
# A. 정적 — index.html: 3탭바 폐지 · 2027 단일 배너 · 대문/제목 동선 · /saju 링크
# ---------------------------------------------------------------------------
print("--- A. index.html · 3탭바 폐지 · 2027 단일 배너 · 대문 동선 ---")
check("상단 3버튼 탭바(.mtabs/.mtab) 완전히 없음 — '오늘 사주·타로' 탭 라벨도 없음",
      'class="mtabs"' not in idx and 'class="mtab' not in idx and ".mtabs{" not in idx
      and ".mtab{" not in idx and "오늘 사주·타로</span>" not in idx, "")
mh_s = idx.find('<header class="masthead">')
mh_e = idx.find("</header>", mh_s)
mh = idx[mh_s:mh_e]
check("제목이 대문 링크: <h1> 안 #headerHomeLink(href=./) · 마음을 읽는 사주타로",
      '<h1><a class="masthead__home" id="headerHomeLink" href="./"' in mh
      and "aria-label=\"마음을 읽는 사주타로 — 첫 화면(대문)으로\">마음을 읽는 사주타로</a></h1>" in mh, mh[:320])
topny_m = re.search(r'<a class="g-ny top-ny" id="topNyBanner" href="\?mode=2027">.*?</a>', mh, re.S)
check("제목 바로 아래 #topNyBanner ('🐑 2027 정미년 신년운세 · 1년 전체 흐름 보기')",
      topny_m is not None and "🐑" in topny_m.group(0) and "<b>2027 정미년 신년운세</b> · 1년 전체 흐름 보기" in topny_m.group(0), "")
check("마스트헤드 순서: h1(제목) → #topNyBanner → masthead__util",
      0 < mh.find("</h1>") < mh.find('id="topNyBanner"') < mh.find('class="masthead__util"'), "")
check("안쪽 상단 📜 정통 사주 링크: masthead__util 안 hist-link--saju href=./saju",
      re.search(r'<div class="masthead__util">.*?<a class="hist-link hist-link--saju" href="\./saju">📜 정통 사주</a>', mh, re.S) is not None, "")
gate_s = idx.find('<section class="view" id="viewGate"')
gate_e = idx.find('<section class="view" id="viewRead"')
gate_html = idx[gate_s:gate_e]
gm_s = gate_html.find('<header class="g-masthead">')
gm_e = gate_html.find("</header>", gm_s)
check("대문 #gateNy 는 g-masthead 안(제목 아래) · g-hero 보다 위 · v96.2 밑의 3칸 타일(#gateCards) 없음",
      gm_s < gate_html.find('id="gateNy"') < gm_e < gate_html.find('class="g-hero"')
      and gate_html.count('id="gateNy"') == 1 and gate_html.count('class="g-ny"') == 1
      and 'id="gateCards"' not in gate_html and 'gateCard' not in gate_html, "")
check("대문 배너 문구(v96.2) = '2027 丁未年 · 붉은 양의 해' · '2027년 나의 신년운세 · 1년 흐름'",
      "2027 丁未年 · 붉은 양의 해" in gate_html and "2027년 나의 신년운세 · 1년 흐름" in gate_html
      and "재물·연애·건강·월별 흐름 · 1:1 심화 리포트 안내" in gate_html, "")
check("대문 📜 정통 사주 버튼(a.g-saju href=./saju) · 복채 버튼과 같은 줄(g-foot__row)",
      '<div class="g-foot__row">' in gate_html
      and re.search(r'<a class="g-saju" href="\./saju">.*?정통 사주</a>', gate_html, re.S) is not None
      and gate_html.find('class="g-foot__row"') < gate_html.find('class="g-saju"'), "")
check("showView: 2027 영역(운세·달력)에서는 #topNyBanner 숨김 · 첫 페인트 CSS도 숨김",
      'if(topNyBanner) topNyBanner.hidden = (v === "newyear" || v === "calendar");' in idx
      and 'html[data-init-view="newyear"] #topNyBanner' in idx and 'html[data-init-view="calendar"] #topNyBanner' in idx, "")
check("initGate: #topNyBanner 클릭 → showView(\"newyear\") · #headerHomeLink 클릭 → goTab(\"gate\")",
      re.search(r'if\(topNyBanner\) topNyBanner\.addEventListener\("click", function\(e\)\{.*?showView\("newyear"\);', idx, re.S) is not None
      and re.search(r'if\(headerHomeLink\) headerHomeLink\.addEventListener\("click", function\(e\)\{ e\.preventDefault\(\); goTab\("gate"\); \}\);', idx) is not None, "")
check("showView 의 .mtab 활성 코드 제거 · 남은 것은 .hist-link[data-view] 뿐",
      'querySelectorAll(".mtab[data-view]' not in idx and 'querySelectorAll(".hist-link[data-view]")' in idx, "")
check("v88 유지: viewNewyear · viewCalendar · nyCalendarOpen · nyCalImageBtn · gcalBackNy",
      all(x in idx for x in ['id="viewNewyear"', 'id="viewCalendar"', 'id="nyCalendarOpen"', 'id="nyCalImageBtn"',
                             'id="gcalBackNy"', 'id="nyBottomCta"', 'href="?mode=2027"']), "")

# ---------------------------------------------------------------------------
# B. 정적 — 카드 뒷면 가득 채우기 (크림 띠·✦ 제거)
# ---------------------------------------------------------------------------
print("--- B. 카드 뒷면 — 크림 띠 없이 테두리 안 가득 채우기 ---")
check("뒷면 셋(더미·카드판·결과 카드) 모두 padding 4.4% · object-fit: cover · ::after ✦ 없음",
      ".stack-card,.fan-card .fan-back,.card-face.card-back{padding:4.4%}" in idx
      and ".stack-card img,.fan-card .fan-back img,.card-face.card-back > img{" in idx
      and "aspect-ratio:auto;object-fit:cover" in idx
      and ".stack-card::after,.fan-card .fan-back::after,.card-face.card-back::after{content:none}" in idx, "")
check("앞면 그림(.card-face > img · .fan-card .card-shell img) 규칙은 그대로",
      ".card-face > img{" in idx and ".fan-card .card-shell img{" in idx, "")

# ---------------------------------------------------------------------------
# C. 정적 — app.js / manseryeok.js / contents.js: 해 넘김 · 기신 모순
# ---------------------------------------------------------------------------
print("--- C. 해 넘김(2027 丁未年) · 조후 기신 모순 가드 ---")
check("app.js: analyzeChart currentYear = READING_YEAR (NOW.getFullYear() 호출 없음)",
      "const analysis = analyzeChart(result, { gender, currentYear: READING_YEAR });" in app_js
      and "analyzeChart(result, { gender: gender || 'male', currentYear: READING_YEAR })" in app_js
      and "analyzeChart(result, { gender, currentYear: NOW.getFullYear() })" not in app_js, "")
check("manseryeok.js: johuAdviceText 가드 · why·johu.text 둘 다 다듬은 문장(johuOut) 사용",
      "function johuAdviceText(johu, yongsin, gisin, huisin)" in man
      and "const johuText = johuAdviceText(johu, yongsin, gisin, huisinOut);" in man
      and "const johuOut = { ...johu, text: johuText };" in man and "johu: johuOut," in man
      and "기운이 힘이 돼요. ${johuText}`" in man, "")
check("manseryeok.js: 조후 표는 intro/head/tail 로 나뉘고 text 는 그대로 붙여 만든다",
      ".map((x) => ({ ...x, text: `${x.intro} ${x.head} ${x.tail}` }));" in man
      and "JOHU_TAIL_BY_EL" in man and "JOHU_HEAD_BY_EL" in man, "")
check("contents.js: 안 쓰던 SAMPLE.year2026(2026년 병오년) 삭제 · '병오년' 없음",
      "year2026" not in contents_js and "병오년" not in contents_js and "丙午年" not in contents_js, "")
check("활성 연간 문구에 2026년 하드코딩 없음 (index.html 은 달력 기본 제목만 · 주석 제외)",
      all("2026년" not in ln for ln in idx.splitlines() if "gcalTitle" not in ln and "/*" not in ln and "사주 요약의" not in ln), "")

# ---------------------------------------------------------------------------
# D. 정적 — 근묘화실 '내 인생 네 시절'
# ---------------------------------------------------------------------------
print("--- D. 근묘화실 — 사주로 읽어 보는 내 인생의 네 시절 ---")
ap_s = saju_html.find('<div class="card" id="card-agephase">')
ap_e = saju_html.find('<div class="card" id="card-jobtype">')
ap_html = saju_html[ap_s:ap_e]
check("카드 제목 '사주로 읽어 보는 내 인생의 네 시절' · eyebrow '어린 시절에서 말년까지'",
      '<p class="card__eyebrow">근묘화실(根苗花實) · 어린 시절에서 말년까지</p>' in ap_html
      and '<h2 class="card__title">사주로 읽어 보는 내 인생의 네 시절</h2>' in ap_html, ap_html[:200])
check("교과서 설명(section__lead · '네 기둥을 나무에 비유') 삭제 · 중복 안내(#age-phases-note) 삭제",
      'section__lead' not in ap_html and "나무에 비유" not in saju_html and 'id="age-phases-note"' not in saju_html
      and "age-phases-note" not in app_js, "")
check("manseryeok.js 네 시절 이름 = 어린 시절 · 청년기 · 중년기 · 말년기",
      all(x in man for x in ["name: '어린 시절'", "name: '청년기'", "name: '중년기'", "name: '말년기'",
                             "ages: '1~15세'", "ages: '16~32세'", "ages: '33~48세'", "ages: '49세 이후'"]), "")
check("직접 이야기 문장 — '성실함으로 인정받으며 지냈을 거예요' · 년주 편관 문장 · 관계 한 줄(AGE_PHASE_REL) — v90 문구 갱신",
      "일과 돈이 일찍 붙어 성실함으로 인정받으며 지냈을 거예요." in man
      and "어른의 기대와 규율이 또래보다 일찍 어깨에 얹혀" in man
      and "const AGE_PHASE_REL" in man and "rel," in man, "")
check("app.js renderAgePhases: '시절(나이): 문장' 형식 · 말년기 시각 모름 한 줄 · 빈 칸 중복 문단 없음",
      "`${label}: ${p.plain}${p.rel ? ` ${p.rel}` : ''}`" in app_js
      and "`${label}: ${emptyText}`" in app_js
      and "함께 읽는 자리예요" not in app_js, "")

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


GATE_INFO = r"""() => {
  const q = s => document.querySelector(s);
  const t = e => e ? e.textContent.replace(/\s+/g, ' ').trim() : '';
  const vis = e => !!e && !e.hidden && e.offsetParent !== null;
  const rc = e => { const r = e.getBoundingClientRect(); return { t: Math.round(r.top), b: Math.round(r.bottom), h: Math.round(r.height), w: Math.round(r.width) }; };
  const gate = q('#viewGate'), h1 = q('.g-h1'), ny = q('#gateNy'), hero = q('.g-hero'), cards = q('#gateAll'), foot = q('.g-foot');
  const banners = [...gate.querySelectorAll('.g-ny, a[href*="mode=2027"], a[href*="tab=newyear"]')].filter(vis);
  const sajuLink = gate.querySelector('a.g-saju');
  const clipEl = ny ? (ny.querySelector('.g-ny__t') || ny.querySelector('.g-ny__body')) : null;
  let clip = '';
  if (clipEl) { const rg = document.createRange(); rg.selectNodeContents(clipEl); clip = Math.round(rg.getBoundingClientRect().width) + '/' + Math.round(clipEl.getBoundingClientRect().width); }
  return {
    gateVis: vis(gate), nyViewVis: vis(q('#viewNewyear')), readVis: vis(q('#viewRead')),
    mtabs: document.querySelectorAll('.mtabs, .mtab').length,
    nyVis: vis(ny), nyText: ny ? ny.innerText.replace(/\s+/g, ' ').trim() : '',
    nyRect: ny ? rc(ny) : null, h1Rect: h1 ? rc(h1) : null,
    nyAboveHero: !!(ny && hero && ny.getBoundingClientRect().bottom <= hero.getBoundingClientRect().top),
    nyBeforeCards: !!(ny && cards && ny.getBoundingClientRect().bottom <= cards.getBoundingClientRect().top),
    nyInHeader: !!(ny && ny.closest('.g-masthead')),
    bannerCount: banners.length,
    topNyVis: vis(q('#topNyBanner')),
    sajuVis: vis(sajuLink), sajuHref: sajuLink ? sajuLink.getAttribute('href') : '', sajuText: t(sajuLink),
    sajuH: sajuLink ? Math.round(sajuLink.getBoundingClientRect().height) : 0,
    footLinks: [...gate.querySelectorAll('.g-foot a')].map(a => (a.getAttribute('href') || '') + '|' + t(a)),
    clip,
    overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth,
    footBottom: foot ? Math.round(foot.getBoundingClientRect().bottom) : 0, vh: innerHeight,
  };
}"""

INNER_INFO = r"""() => {
  const q = s => document.querySelector(s);
  const vis = e => !!e && !e.hidden && e.offsetParent !== null;
  const rc = e => { const r = e.getBoundingClientRect(); return { t: Math.round(r.top), b: Math.round(r.bottom), h: Math.round(r.height), w: Math.round(r.width) }; };
  const ny = q('#topNyBanner'), h1a = q('.masthead h1 a'), app = q('.app');
  const clipEl = ny ? ny.querySelector('.g-ny__t') : null;
  let clip = '';
  if (clipEl) { const rg = document.createRange(); rg.selectNodeContents(clipEl); clip = Math.round(rg.getBoundingClientRect().width) + '/' + Math.round(clipEl.getBoundingClientRect().width); }
  const saju = q('.masthead .hist-link--saju');
  return {
    readVis: vis(q('#viewRead')), gateVis: vis(q('#viewGate')),
    topNyVis: vis(ny), topNyText: ny ? ny.innerText.replace(/\s+/g, ' ').trim() : '', topNyRect: ny ? rc(ny) : null,
    appW: app ? Math.round(app.getBoundingClientRect().width) : 0,
    homeHref: h1a ? h1a.getAttribute('href') : '', homeText: h1a ? h1a.textContent.trim() : '',
    gateBtnVis: vis(q('#headerGateBtn')),
    sajuVis: vis(saju), sajuHref: saju ? saju.getAttribute('href') : '',
    mtabs: document.querySelectorAll('.mtabs, .mtab').length,
    itabs: [...document.querySelectorAll('.itab')].filter(vis).map(b => b.textContent.trim()),
    clip,
    overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth,
    url: location.pathname + location.search,
  };
}"""

NY_VIEW = r"""() => {
  const q = s => document.querySelector(s);
  const vis = e => !!e && !e.hidden && e.offsetParent !== null;
  const hero = q('#ny88Hero'), out = q('#nyOut');
  return {
    nyVis: vis(q('#viewNewyear')), calVis: vis(q('#viewCalendar')), gateVis: vis(q('#viewGate')),
    panelVis: vis(q('#nyPanel')), outVis: vis(q('#nyOut')),
    heroFirst: !!(hero && out && hero.parentElement && hero.parentElement.classList.contains('ny-out') && hero.parentElement.firstElementChild === hero),
    who: (q('.ny88-hero__who') || {}).textContent || '',
    topNyVis: vis(q('#topNyBanner')),
    gateBtnVis: vis(q('#headerGateBtn')), gateBtnText: (q('#headerGateBtn') || {}).textContent.trim(),
    cta: [q('#nyCalendarOpen'), q('#nyCalImageBtn')].map(e => e ? e.textContent.trim() : ''),
    calBackVis: vis(q('#gcalBackNy')),
    overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth,
    url: location.pathname + location.search,
  };
}"""

CARD_BACK = r"""() => {
  const q = s => document.querySelector(s);
  const shell = q('.stack-card');
  const img = shell ? shell.querySelector('img') : null;
  const sr = shell ? shell.getBoundingClientRect() : null, ir = img ? img.getBoundingClientRect() : null;
  const fb = q('#fan .fan-card .fan-back');
  const fimg = fb ? fb.querySelector('img') : null;
  const fr = fb ? fb.getBoundingClientRect() : null, fir = fimg ? fimg.getBoundingClientRect() : null;
  return {
    stackH: sr ? Math.round(sr.height) : 0, stackImgH: ir ? Math.round(ir.height) : 0,
    stackGap: (sr && ir) ? Math.round(sr.bottom - ir.bottom) : -1,
    stackAfter: shell ? getComputedStyle(shell, '::after').content : '',
    stackFit: img ? getComputedStyle(img).objectFit : '',
    fanH: fr ? Math.round(fr.height) : 0, fanImgH: fir ? Math.round(fir.height) : 0,
    fanGap: (fr && fir) ? Math.round(fr.bottom - fir.bottom) : -1,
    fanAfter: fb ? getComputedStyle(fb, '::after').content : '',
    fanFit: fimg ? getComputedStyle(fimg).objectFit : '',
    fanCount: document.querySelectorAll('#fan .fan-card').length,
  };
}"""

YONGSHIN = r"""() => {
  const el = document.getElementById('elements-yongsin');
  const c = document.getElementById('card-yongsin');
  return { text: el ? el.innerText.replace(/\s+/g, ' ').trim() : '', vis: !!(el && el.offsetParent !== null),
    title: c ? c.querySelector('.card__title').textContent.trim() : '' };
}"""

AGEPHASE = r"""() => {
  const c = document.getElementById('card-agephase');
  if (!c) return null;
  const phases = [...c.querySelectorAll('.phase')].map(p => ({
    badge: p.querySelector('.phase__badge').innerText.replace(/\s+/g, ' ').trim(),
    head: p.querySelector('.phase__head').innerText.replace(/\s+/g, ' ').trim(),
    text: p.querySelector('.phase__text').innerText.replace(/\s+/g, ' ').trim(),
    empty: p.classList.contains('phase--empty'),
  }));
  return {
    vis: c.offsetParent !== null,
    title: (c.querySelector('.card__title') || {}).textContent || '',
    eyebrow: (c.querySelector('.card__eyebrow') || {}).textContent || '',
    lead: !!c.querySelector('.section__lead'),
    note: !!document.getElementById('age-phases-note'),
    phases,
    text: c.innerText.replace(/\s+/g, ' ').trim(),
    overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth,
  };
}"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", default=os.environ.get("V89_SHOTS", ""))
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

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else p.chromium.launch()

        # ------------------------------------------------------------------
        print("--- E. 대문 · 2027 단일 배너 · 제목/← 대문 동선 (390×844 · 390×740 · 1280×800) ---")
        # ------------------------------------------------------------------
        for w, h in ((390, 844), (390, 740), (1280, 800)):
            tag = f"{w}×{h}"
            ctx = make_ctx(browser, w, h, SEED_1967)
            page = ctx.new_page()
            attach(page)
            page.goto(base + "/", wait_until="load")
            page.wait_for_timeout(1000)
            g = page.evaluate(GATE_INFO)
            check_b(f"{tag} 대문: 3탭바(.mtabs/.mtab) 0개 · 2027 배너는 g-masthead 안 제목 바로 아래 한 개뿐",
                    g["gateVis"] and g["mtabs"] == 0 and g["nyVis"] and g["nyInHeader"] and g["nyAboveHero"]
                    and g["nyBeforeCards"] and g["bannerCount"] == 1, (g["mtabs"], g["bannerCount"], g["nyRect"], g["h1Rect"]))
            check_b(f"{tag} 대문 배너 문구 '2027 丁未年 · 붉은 양의 해' · '2027년 나의 신년운세 · 1년 흐름' · 글자 잘림 0 · 높이 88~118px",
                    "2027 丁未年" in g["nyText"] and "붉은 양의 해" in g["nyText"] and "2027년 나의 신년운세" in g["nyText"]
                    and "1년 흐름" in g["nyText"] and "심화 리포트" in g["nyText"]
                    and g["nyRect"]["h"] <= 118 and g["nyRect"]["h"] >= 88
                    and g["nyRect"]["t"] - g["h1Rect"]["b"] <= 30 and g["nyRect"]["w"] >= 300
                    and (lambda a: int(a.split("/")[0]) <= int(a.split("/")[1]))(g["clip"]),
                    (g["nyText"], g["nyRect"], g["clip"]))
            check_b(f"{tag} 대문: 안쪽 상단 배너 숨김 · 📜 정통 사주 버튼 보임(href=./saju · 높이 28px+) · 복채와 같은 줄",
                    (not g["topNyVis"]) and g["sajuVis"] and g["sajuHref"] == "./saju" and "정통 사주" in g["sajuText"]
                    and g["sajuH"] >= 28 and any(x.startswith("./saju|") for x in g["footLinks"])
                    and any("DwG7WiV" in x for x in g["footLinks"]), (g["topNyVis"], g["sajuVis"], g["sajuHref"], g["footLinks"]))
            check_b(f"{tag} 대문 가로 넘침 0", g["overflow"] <= 0, g["overflow"])
            if shots:
                shot(page, f"v90_gate_{tag.replace('×', 'x')}.png")

            # 대문 배너 클릭 → 2027년 운세 (1년 전체 운세 먼저)
            page.locator("#gateNy").click()
            page.wait_for_timeout(900)
            nv = page.evaluate(NY_VIEW)
            check_b(f"{tag} 대문 배너 클릭 → #viewNewyear(1년 전체 운세 먼저 · 달력 아님) · ?mode=2027 · 상단 배너 숨김",
                    nv["nyVis"] and not nv["calVis"] and nv["panelVis"] and nv["outVis"] and nv["heroFirst"]
                    and "mode=2027" in nv["url"] and not nv["topNyVis"] and nv["overflow"] <= 0,
                    (nv["nyVis"], nv["calVis"], nv["heroFirst"], nv["url"], nv["topNyVis"]))
            check_b(f"{tag} 2027년 운세: 🏠 대문 버튼 보임 · 맨 아래 달력 버튼 2개 유지",
                    nv["gateBtnVis"] and "대문" in nv["gateBtnText"]
                    and nv["cta"] == ["📅 2027 길일 달력 보기", "🖼️ 2027년 1월 달력 이미지 내려받기"], (nv["gateBtnText"], nv["cta"]))
            if w == 390 and h == 844 and shots:
                shot(page, "v90_2027_view_390x844.png")
            # 🏠 대문 으로 돌아오기
            page.locator("#headerGateBtn").click()
            page.wait_for_timeout(700)
            back = page.evaluate(GATE_INFO)
            check_b(f"{tag} 2027년 운세에서 🏠 대문 클릭 → 대문(#viewGate) · 주소 /",
                    back["gateVis"] and not back["nyViewVis"] and page.evaluate("location.pathname") == "/",
                    (back["gateVis"], page.url))
            ctx.close()

        # ------------------------------------------------------------------
        print("--- F. 안쪽 화면: 상단 2027 배너 · 제목 클릭 → 대문 · 배너 → 2027 · /saju 링크 ---")
        # ------------------------------------------------------------------
        for w, h in ((390, 844), (390, 740), (1280, 800)):
            tag = f"{w}×{h}"
            ctx = make_ctx(browser, w, h, SEED_1967)
            page = ctx.new_page()
            attach(page)
            page.goto(base + "/?tab=tarot", wait_until="load")
            page.wait_for_timeout(1000)
            d = page.evaluate(INNER_INFO)
            check_b(f"{tag} 안쪽: 3탭바 없음 · 상단 2027 배너 보임(높이 44~52 · 전체 폭 · 글자 잘림 0)",
                    d["readVis"] and d["mtabs"] == 0 and d["topNyVis"]
                    and "2027 정미년 신년운세" in d["topNyText"] and "1년 전체 흐름 보기" in d["topNyText"]
                    and 44 <= d["topNyRect"]["h"] <= 52
                    and abs(d["topNyRect"]["w"] - d["appW"]) <= 2
                    and (lambda a: int(a.split("/")[0]) <= int(a.split("/")[1]))(d["clip"]),
                    (d["topNyVis"], d["topNyRect"], d["appW"], d["clip"]))
            check_b(f"{tag} 안쪽: 제목은 대문 링크(href=./) · 📜 정통 사주 링크(./saju) 보임 · 가로 넘침 0",
                    d["homeHref"] == "./" and d["homeText"] == "마음을 읽는 사주타로"
                    and d["sajuVis"] and d["sajuHref"] == "./saju" and d["overflow"] <= 0,
                    (d["homeHref"], d["homeText"], d["sajuVis"], d["overflow"]))
            if w == 390 and h == 844 and shots:
                shot(page, "v90_inner_tarot_390x844.png")
            # 제목 클릭 → 대문
            page.locator("#headerHomeLink").click()
            page.wait_for_timeout(700)
            g2 = page.evaluate(GATE_INFO)
            check_b(f"{tag} 안쪽에서 제목(마음을 읽는 사주타로) 클릭 → 대문(#viewGate)",
                    g2["gateVis"] and not g2["readVis"] and page.evaluate("location.pathname") == "/", (g2["gateVis"], page.url))
            # 다시 안쪽으로 → 상단 배너 클릭 → 2027
            page.goto(base + "/?tab=saju", wait_until="load")
            page.wait_for_timeout(900)
            page.locator("#topNyBanner").click()
            page.wait_for_timeout(900)
            nv = page.evaluate(NY_VIEW)
            check_b(f"{tag} 안쪽 상단 2027 배너 클릭 → #viewNewyear(히어로 먼저) · 2027 영역에서 배너 숨김",
                    nv["nyVis"] and not nv["calVis"] and nv["heroFirst"] and not nv["topNyVis"] and nv["outVis"],
                    (nv["nyVis"], nv["heroFirst"], nv["topNyVis"]))
            # 2027 → 맨 아래 달력 버튼 → 달력(← 2027년 운세로)
            page.locator("#nyCalendarOpen").scroll_into_view_if_needed()
            page.locator("#nyCalendarOpen").click()
            page.wait_for_timeout(700)
            cal = page.evaluate("""() => { const vis = e => !!e && !e.hidden && e.offsetParent !== null; const q = s => document.querySelector(s);
              return { calVis: vis(q('#viewCalendar')), nyVis: vis(q('#viewNewyear')), title: (q('#gcalTitle')||{}).textContent.trim(),
                back: (q('#gcalBackNy')||{}).textContent.trim(), topNyVis: vis(q('#topNyBanner')),
                overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth }; }""")
            check_b(f"{tag} 2027 맨 아래 '2027 길일 달력 보기' → 달력 화면(2027년 1월 · ← 2027년 운세로 · 상단 배너 숨김)",
                    cal["calVis"] and not cal["nyVis"] and cal["title"] == "2027년 1월" and cal["back"] == "← 2027년 운세로"
                    and not cal["topNyVis"] and cal["overflow"] <= 0, cal)
            ctx.close()

        # ------------------------------------------------------------------
        print("--- G. 카드 뒷면(더미·카드판) 가득 채우기 · 카드 뽑기 12장 ---")
        # ------------------------------------------------------------------
        ctx = make_ctx(browser, 390, 844, SEED_1967)
        page = ctx.new_page()
        attach(page)
        page.goto(base + "/?tab=tarot", wait_until="load")
        page.wait_for_timeout(1000)
        cb = page.evaluate("""() => { const sh = document.querySelector('.stack-card'); const im = sh.querySelector('img');
          const sr = sh.getBoundingClientRect(), ir = im.getBoundingClientRect();
          return { h: Math.round(sr.height), ih: Math.round(ir.height), gap: Math.round(sr.bottom - ir.bottom),
            after: getComputedStyle(sh, '::after').content, fit: getComputedStyle(im).objectFit }; }""")
        check_b("더미 카드 뒷면: 그림이 카드 높이를 거의 다 채움(테두리 여백만 남음) · ✦ 없음 · object-fit cover",
                cb["ih"] >= cb["h"] - 12 and cb["gap"] <= 8 and cb["after"] in ("none", "normal", "\"\"")
                and cb["fit"] == "cover", cb)
        if shots:
            shot(page, "v90_tarot_deck_390x844.png")
        page.get_by_role("button", name="카드 뽑기").first.click()
        page.wait_for_timeout(1600)
        cb2 = page.evaluate(CARD_BACK)
        check_b("카드판 12장: 뒷면 그림이 카드 칸을 가득 채움(테두리 여백만 남음) · ✦ 없음 · object-fit cover",
                cb2["fanCount"] == 12 and cb2["fanImgH"] >= cb2["fanH"] - 10 and cb2["fanGap"] <= 6
                and cb2["fanAfter"] in ("none", "normal", "\"\"") and cb2["fanFit"] == "cover", cb2)
        if shots:
            shot(page, "v90_spread_390x844.png")
        ctx.close()

        # ------------------------------------------------------------------
        print("--- H. /saju 대운·상세: 용신·기신 — 2027년(丁未년) · 기신(화·목)을 권하지 않음 ---")
        # ------------------------------------------------------------------
        for w, h in ((390, 844), (1280, 800)):
            tag = f"{w}×{h}"
            ctx = make_ctx(browser, w, h, SEED_1967)
            page = ctx.new_page()
            attach(page)
            page.goto(base + "/saju?tab=deep", wait_until="load")
            page.wait_for_timeout(1400)
            ys = page.evaluate(YONGSHIN)
            t = ys["text"]
            check_b(f"{tag} 용신·기신 상자: '2027년(丁未년)' · 기신 화·목 · 토(용신)과 화(기신)이 함께 들어오는 해",
                    ys["vis"] and "힘이 되는 기운(용신)은 금·토" in t and "조심할 기운(기신) 화·목" in t
                    and "2027년(丁未년)은 힘이 되는 토 기운과 조심할 화 기운이 함께 들어와요" in t, t[:220])
            check_b(f"{tag} 기신 모순 0: 2026년/丙午 없음 · '불기운으로 따뜻함을 보태면' 없음 · '흙기운으로 중심을 잡아 주면 좋아요'",
                    "2026년" not in t and "丙午" not in t and "불기운으로 따뜻함을 보태면" not in t
                    and "금기운으로 넘치는 가지를 쳐 주고 흙기운으로 중심을 잡아 주면 좋아요" in t, t[:260])
            if w == 390 and shots:
                shot(page, "v90_saju_yongshin_390x844.png")
            # 성향·재능 탭 — 근묘화실
            page.evaluate("() => document.querySelector('#solo-tabs [data-rtab=\"talent\"]').click()")
            page.wait_for_timeout(500)
            ap = page.evaluate(AGEPHASE)
            ph = ap["phases"]
            check_b(f"{tag} 근묘화실 카드: 제목 '사주로 읽어 보는 내 인생의 네 시절' · 교과서 설명/중복 안내 없음",
                    ap["vis"] and ap["title"] == "사주로 읽어 보는 내 인생의 네 시절" and "어린 시절에서 말년까지" in ap["eyebrow"]
                    and not ap["lead"] and not ap["note"], (ap["title"], ap["lead"], ap["note"]))
            check_b(f"{tag} 네 시절 뱃지: 어린 시절 1~15세 · 청년기 16~32세 · 중년기 33~48세 · 말년기 49세 이후 · 기둥 글자·십성",
                    [x["badge"] for x in ph] == ["어린 시절 1~15세", "청년기 16~32세", "중년기 33~48세", "말년기 49세 이후"]
                    and "丁未" in ph[0]["head"] and "편관·편인" in ph[0]["head"]
                    and "癸卯" in ph[1]["head"] and "식신·편재" in ph[1]["head"]
                    and "辛未" in ph[2]["head"] and "甲午" in ph[3]["head"], [x["badge"] for x in ph])
            check_b(f"{tag} 직접 이야기(v90 갱신): '어린 시절(1~15세): 어른의 기대와 규율…' · '청년기(16~32세): 부모님이 … 청년기에는 일과 돈이' · 관계 한 줄",
                    ph[0]["text"].startswith("어린 시절(1~15세): ") and "어른의 기대와 규율이 또래보다 일찍" in ph[0]["text"]
                    and ph[1]["text"].startswith("청년기(16~32세): 부모님이 ")
                    and "청년기에는 일과 돈이 일찍 붙어 성실함으로 인정받으며 지냈을 거예요." in ph[1]["text"]
                    and "卯未 반합(목)으로 부모·청년의 자리가 일지와" in ph[1]["text"]
                    and ph[2]["text"].startswith("중년기(33~48세): ") and ph[3]["text"].startswith("말년기(49세 이후): ")
                    and "午未 육합으로 자녀 자리가 일지와" in ph[3]["text"], ph)
            check_b(f"{tag} 교과서 말투 0: '뿌리'·'줄기'·'꽃'·'함께 읽는 자리' 없음 · 가로 넘침 0",
                    all(x not in ap["text"] for x in ["뿌리", "줄기", "함께 읽는 자리", "나무에 비유", "네 기둥"])
                    and ap["overflow"] <= 0, ap["text"][:200])
            if w == 390 and shots:
                shot(page, "v90_saju_agephase_390x844.png")
            ctx.close()

        # 시각 모름 — 말년기 칸 안 한 줄 · 아래 중복 문단 없음
        ctx = make_ctx(browser, 390, 844, SEED_NO_BANNER)
        page = ctx.new_page()
        attach(page)
        page.goto(base + "/saju", wait_until="load")
        page.wait_for_timeout(900)
        page.select_option("#birth-year", "1967")
        page.select_option("#birth-month", "3")
        page.wait_for_timeout(120)
        page.select_option("#birth-day", "8")
        page.select_option("#birth-hour", "")
        page.select_option("#birth-minute", "0")
        page.locator("#submit-btn").click()
        page.wait_for_timeout(1300)
        page.evaluate("() => document.querySelector('#solo-tabs [data-rtab=\"talent\"]').click()")
        page.wait_for_timeout(500)
        ap = page.evaluate(AGEPHASE)
        ph = ap["phases"]
        check_b("시각 모름: 말년기 칸 — '시주 · 시각 모름' + 한 문장만 · 중복 안내 문단 없음(#age-phases-note 없음 · '시각을 몰라' 1번) — v90 문구 갱신",
                len(ph) == 4 and ph[3]["empty"] and "시각 모름" in ph[3]["head"]
                and ph[3]["text"].startswith("말년기(49세 이후): 태어난 시각을 몰라 이 시절은 비워 두고, 말년의 결실은 지금 지나는 대운")
                and ap["text"].count("시각을 몰라") == 1 and ap["text"].count("비워 두") == 1 and not ap["note"]
                and "뿌리" not in ap["text"] and "줄기" not in ap["text"], (ph[3] if len(ph) == 4 else ph, ap["text"].count("시각을 몰라")))
        check_b("시각 모름: 앞 세 시절(어린 시절·청년기·중년기)은 그대로 직접 이야기 · 가로 넘침 0",
                [x["badge"] for x in ph[:3]] == ["어린 시절 1~15세", "청년기 16~32세", "중년기 33~48세"]
                and all(x["text"].startswith(lbl) for x, lbl in zip(ph[:3], ["어린 시절(1~15세): ", "청년기(16~32세): ", "중년기(33~48세): "]))
                and ap["overflow"] <= 0, ap["overflow"])
        if shots:
            shot(page, "v90_saju_agephase_nohour_390x844.png")
        ctx.close()

        # ------------------------------------------------------------------
        print("--- I. 대문 📜 정통 사주 → /saju · 안쪽 상단 📜 정통 사주 → /saju ---")
        # ------------------------------------------------------------------
        ctx = make_ctx(browser, 390, 844, SEED_1967)
        page = ctx.new_page()
        attach(page)
        page.goto(base + "/", wait_until="load")
        page.wait_for_timeout(900)
        page.locator("#viewGate a.g-saju").click()
        page.wait_for_timeout(1200)
        s = page.evaluate("""() => { const b = document.getElementById('sajuBackGate');
          return { url: location.pathname + location.search, back: b ? b.innerText.replace(/\\s+/g,' ').trim() : '', backVis: !!(b && b.offsetParent !== null),
            tabs: [...document.querySelectorAll('#solo-tabs [data-rtab]')].map(x => x.textContent.trim()) }; }""")
        check_b("대문 📜 정통 사주 클릭 → /saju · ← 대문으로 보임 · 5탭 유지(요약·성향·재능·돈·일·건강·월별·길일·대운·상세)",
                s["url"].startswith("/saju") and s["backVis"] and "대문으로" in s["back"]
                and s["tabs"] == ["요약", "성향·재능", "돈·일·건강", "월별·길일", "대운·상세"], s)
        page.goto(base + "/?tab=saju", wait_until="load")
        page.wait_for_timeout(900)
        page.locator(".masthead .hist-link--saju").click()
        page.wait_for_timeout(1100)
        check_b("안쪽 상단 📜 정통 사주 링크 클릭 → /saju",
                page.evaluate("location.pathname").startswith("/saju")
                and page.evaluate("!!document.getElementById('sajuBackGate')") is True, page.url)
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
