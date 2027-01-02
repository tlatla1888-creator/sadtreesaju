#!/usr/bin/env python3
"""v94.1 검증 — 폴드 펼친 화면 가로 3열 핫픽스 · 2줄 질문 바 잘림 · 질문 말투 · 서비스워커 즉시 갱신.

정적:
  · sw.js CACHE_NAME = 'saju-web-v96.4' · install skipWaiting · activate 이전 캐시 삭제 + clients.claim ·
    HTML 네비게이션 network-first(cache:'no-store') · 정적 자산 network-first
  · index.html 서비스워커 등록 — updateViaCache:'none' · controllerchange 1회 새로 고침(첫 방문 제외)
  · index.html CSS — @media (min-width:600px) 3열 기본(카드 122px) · @media (min-width:700px) 중형(134px) ·
    @media (min-width:840px) v94 확정(148px) · .inner-top sticky padding 에 env(safe-area-inset-top)
  · askGistText · isTodayQuestion · drawHTML 질문 맥락 보정 조건 · 원본 카드 데이터(today 문장)는 그대로
  · TOPIC_WORDS health 에 컨디션·체력·스트레스·멘탈·기력·숙면·면역
  · index.html/saju.html 푸터 v94.1 · README v94.1 절

브라우저(Playwright, stub API):
  · 640×900 · 700×900 · 768×1000 · 840×1000 — 타로 3장이 가로 3열(같은 줄) · 카드 폭 122/134/148 ·
    겹침 0 · 타일 안 가로 넘침 0 · 키워드 칩 한 줄(2~3글자씩 깨짐 0) · 배지·이름·요약 보임 · 화면 밖 0
  · 600×900 — 600px 경계에서도 3열(컴팩트 122px) · 넘침 0
  · 390×844 — 기존 세로 1열 · 카드 104px 그대로
  · 390×844 질문 2줄 — 입력칸이 2줄 높이로 자라고 스크롤을 내려도 고정 바·윗줄·질문칸 글자 윗부분 잘림 0
  · 390×844 edge-to-edge 재현 — Emulation.setSafeAreaInsetsOverride(top:42px) 에서 .inner-top 위 여백 48px,
    스크롤 상태에서 윗줄(← 대문·탭)과 질문칸이 safe area(42px) 아래로 내려와 온전히 보임 · 잘림 0
  · 질문 말투 — 자유 질문(주제 없음 → today 로 떨어짐)이면 카드 요약이 "~때예요"·"지금은" (오늘·날이에요 없음) ·
    오늘을 묻는 질문 · 주제 버튼으로 고른 경우 · 오늘의 운세 뽑기는 기존 "~날이에요" 그대로
  · 서비스워커 — 옛 캐시 saju-web-v94 를 심어 둔 채 새 sw 설치 → saju-web-v96.4 만 남고 옛 캐시 삭제 ·
    clients.claim 으로 컨트롤러 확보 · 첫 방문엔 새로 고침 0 · 다음 네비게이션은 네트워크로 나감
  · 콘솔 오류 0건 · 페이지 오류 0건

실행:
    python3 test/verify_v94_1.py [--shots /workspace/downloads/saju-v94-1-20261228]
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
sys.path.insert(0, str(ROOT / "api"))
os.environ.pop("GEMINI_API_KEY", None)
os.environ.pop("OPENAI_API_KEY", None)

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

# ---------------------------------------------------------------------------
# 0. 버전 표기
# ---------------------------------------------------------------------------
print("--- 0. 버전 표기 (v94.1) ---")
check("sw.js CACHE_NAME = 'saju-web-v96.4'", "const CACHE_NAME = 'saju-web-v96.4';" in sw, sw[:200])
check("sw.js 에 옛 캐시 이름(saju-web-v93 / saju-web-v94;) 없음", "saju-web-v93" not in sw and "saju-web-v94';" not in sw, "")
check("index.html 푸터에 v96.3 표기", re.search(r"site-foot.*?v96\.4", idx) is not None, "")
check("saju.html 푸터에 v96.3 표기", re.search(r'<footer class="footer">.*?v96\.4', saju_html, re.S) is not None, "")
check("README v94.1 절 · saju-web-v96.4", "v94.1 — 폴드 펼친 화면 가로 3열 핫픽스" in readme and "saju-web-v96.4" in readme, "")

# ---------------------------------------------------------------------------
# 1. 서비스워커 — 즉시 갱신
# ---------------------------------------------------------------------------
print("--- 1. 서비스워커 캐시 즉시 갱신 (saju-web-v96.4) ---")
m_install = re.search(r"addEventListener\('install'.*?\n\}\);", sw, re.S)
m_activate = re.search(r"addEventListener\('activate'.*?\n\}\);", sw, re.S)
m_fetch = re.search(r"addEventListener\('fetch'.*?\n\}\);", sw, re.S)
install_src = m_install.group(0) if m_install else ""
activate_src = m_activate.group(0) if m_activate else ""
fetch_src = m_fetch.group(0) if m_fetch else ""
check("install: 프리캐시 + self.skipWaiting()", bool(install_src) and "caches.open(CACHE_NAME)" in install_src and "await self.skipWaiting();" in install_src, "")
check("activate: CACHE_NAME 이 아닌 이전 캐시 전부 삭제 + self.clients.claim()",
      bool(activate_src) and "caches.keys()" in activate_src and "name !== CACHE_NAME" in activate_src
      and "caches.delete(name)" in activate_src and "await self.clients.claim();" in activate_src, "")
m_nav = re.search(r"if \(request\.mode === 'navigate'\) \{(.*?)return;\n  \}", fetch_src, re.S)
nav_src = m_nav.group(1) if m_nav else ""
check("HTML 네비게이션: network-first(cache:'no-store') → 성공 시 캐시에 덮어쓰기 → 실패 시 캐시 → Response.error()",
      "await fetch(request, { cache: 'no-store' })" in nav_src and "cache.put(request, response.clone())" in nav_src
      and "await caches.match(request)" in nav_src and "Response.error()" in nav_src, "")
check("정적 자산: 네트워크 먼저 → 실패 시 캐시 (캐시 우선 아님) · /api/ 는 서비스워커가 손대지 않음",
      "const response = await fetch(request);" in fetch_src and "const cached = await caches.match(request);" in fetch_src
      and "url.pathname.startsWith('/api/')" in fetch_src, "")
check("index.html 등록부: updateViaCache:'none' · controllerchange 에 1회 새로 고침(첫 방문 swHadController 가드)",
      'navigator.serviceWorker.register("sw.js", { updateViaCache: "none" })' in idx
      and "var swHadController = !!navigator.serviceWorker.controller;" in idx
      and "swHadController) return;" in idx and "window.location.reload();" in idx
      and "if (swReloadedForUpdate" in idx, "")

# ---------------------------------------------------------------------------
# 2. CSS — 600/700/840 브레이크포인트 · sticky 바 safe-area
# ---------------------------------------------------------------------------
print("--- 2. CSS — 가로 3열 600px 기준(700·840 덮어쓰기) · 상단 바 safe-area ---")


def _media_block(width):
    m = re.search(r"@media \(min-width:%dpx\)\{(.*?)\n  \}\n" % width, idx, re.S)
    return m.group(1) if m else ""


blk600 = _media_block(600)
blk700 = _media_block(700)
blk840 = _media_block(840)
check("@media (min-width:600px) 3열 기본 블록 · (min-width:700px) · (min-width:840px) 세 블록 모두 있음",
      bool(blk600) and bool(blk700) and bool(blk840), (len(blk600), len(blk700), len(blk840)))
check("600px 블록: .cards-grid--n3 3열 repeat(3,minmax(0,1fr)) · n2 2열 · gap 8px · align-items stretch",
      ".rstage--tarot .cards-grid.cards-grid--n3{grid-template-columns:repeat(3,minmax(0,1fr))}" in blk600
      and ".rstage--tarot .cards-grid.cards-grid--n2{grid-template-columns:repeat(2,minmax(0,1fr))" in blk600
      and "display:grid;gap:8px;align-items:stretch" in blk600, "")
check("600px 컴팩트: 카드 --w:122px · 타일 여백 11px 8px 13px · 요약 12.5px/1.72 · 이름 16.5px · 키워드 10.5px + flex-wrap",
      "> .draw .card{--w:122px}" in blk600 and "padding:11px 8px 13px" in blk600
      and "font-size:12.5px;line-height:1.72" in blk600 and "font-size:16.5px;line-height:1.32" in blk600
      and "> .draw .keys{order:4;justify-content:center;flex-wrap:wrap;gap:4px;margin:3px 0 0}" in blk600
      and "> .draw .keys li{font-size:10.5px;padding:2px 7px;white-space:nowrap}" in blk600, "")
check("700px 중형: 카드 134px · 요약 13px/1.75 · 이름 18px · dsteps 12.5px",
      "> .draw .card{--w:134px}" in blk700 and ".dp{font-size:13px;line-height:1.75" in blk700
      and "font-size:18px}" in blk700 and "dsteps li{font-size:12.5px" in blk700, "")
check("840px 확정 시안 유지: 카드 148px · 요약 13.5px/1.78 · 이름 20px · dsteps 13px · 타일 여백 14px 13px 16px",
      "> .draw .card{--w:148px}" in blk840 and ".dp{font-size:13.5px;line-height:1.78" in blk840
      and "font-size:20px;line-height:1.35" in blk840 and "dsteps li{font-size:13px" in blk840
      and "padding:14px 13px 16px" in blk840, "")
check("3열 규칙은 600px 이상 미디어 안에만 · 기본 .cards-grid 는 세로 flex · 390px 카드 104px 그대로",
      idx.count(".rstage--tarot .cards-grid.cards-grid--n3{grid-template-columns:repeat(3,minmax(0,1fr))}") == 1
      and ".cards-grid{display:flex;flex-direction:column}" in idx and ".draw .card{--w:104px}" in idx, "")
check(".inner-top sticky padding: calc(6px + env(safe-area-inset-top,0px)) 2px 8px (edge-to-edge 상단 잘림 수정)",
      "padding:calc(6px + env(safe-area-inset-top,0px)) 2px 8px" in idx
      and ".inner-top{position:sticky;top:0;z-index:45;margin:0 -2px 10px;" in idx, "")

# ---------------------------------------------------------------------------
# 3. 질문 말투 (askGistText) — 원본 데이터는 그대로
# ---------------------------------------------------------------------------
print("--- 3. 질문 맥락 카드 요약 말투 (askGistText) ---")
check("askGistText · isTodayQuestion 정의", "function askGistText(t){" in idx and "function isTodayQuestion(q){" in idx, "")
check("askGistText 변환 규칙: 오늘처럼→지금처럼 · 오늘은→지금은 · 날이에요→때예요 · 하루예요→때예요 · 날일 수 있어요→때일 수 있어요 · 좋은 날은→좋은 때는",
      '.replace(/오늘처럼/g, "지금처럼")' in idx and '.replace(/오늘은 /g, "지금은 ")' in idx
      and '.replace(/날이에요/g, "때예요")' in idx and '.replace(/하루예요/g, "때예요")' in idx
      and '.replace(/날일 수 있어요/g, "때일 수 있어요")' in idx and '.replace(/좋은 날은/g, "좋은 때는")' in idx, "")
check("drawHTML: pb 없음 · mode==='ask' · topicKey 없음 · 오늘 질문 아님 · today 로 떨어짐 일 때만 변환",
      'if(!pb && reading && reading.mode === "ask" && !reading.topicKey && !isTodayQuestion(reading.q)' in idx
      and '(tk === "today" || (CARD_TOPIC_ALT[tk] === "today" && !texts[tk]))) gistText = askGistText(gistText);' in idx, "")
check("원본 카드 데이터는 그대로 — 소드 5 역방향 today · 완드 5 정방향 today · 펜타클 7 today 문장 보존",
      "지난 갈등을 풀고 화해하기 좋은 날이에요. 먼저 손을 내밀면 얼어붙었던 사이가 풀기 시작합니다." not in idx
      and "지난 갈등을 풀고 화해하기 좋은 날이에요. 먼저 손을 내밀면 얼어붙었던 사이가 풀리기 시작합니다." in idx
      and "여러 생각과 사람이 부딪히는 날이에요. 피하기보다 기분 좋게 겨뤄 보시면 뜻밖의 배움이 남습니다." in idx
      and "애써 뿌린 씨앗이 자라는 시간이 필요한 때예요." in idx, "")
check("TOPIC_WORDS health: 컨디션·체력·스트레스·멘탈·기력·숙면·면역 추가(서버 V75_TOPIC_WORDS 와 같은 결)",
      re.search(r'\["health", /\(건강\|컨디션\|체력\|스트레스\|멘탈\|기력\|숙면\|면역\|', idx) is not None, "")

# ---------------------------------------------------------------------------
# 4. 브라우저(Playwright)
# ---------------------------------------------------------------------------
try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover
    print("playwright 가 필요합니다:  pip install playwright")
    sys.exit(1)

FIXED_MS = 1798425600000  # 2026-12-28 12:00 KST
QUESTION = "요즘 인생과 컨디션이 걱정이에요. 어디를 조심하면 좋을까요?"


class LocalHandler(http.server.SimpleHTTPRequestHandler):
    calls: list[dict] = []
    nav_hits: list[str] = []

    def _send(self, obj):
        raw = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_POST(self):  # noqa: N802
        n = int(self.headers.get("Content-Length") or 0)
        body = {}
        if n:
            try:
                body = json.loads(self.rfile.read(n).decode("utf-8") or "{}")
            except Exception:  # noqa: BLE001
                body = {}
        LocalHandler.calls.append(body)
        stages = body.get("stages") or ["mirror", "weather", "step"]
        titles = {"mirror": "타로 풀이", "weather": "사주 풀이", "step": "타로·사주 통합 풀이"}
        paras = ["가" * 180, "나" * 180, "다" * 180, "라" * 180]
        secs = [{"key": k, "title": titles.get(k, k), "paras": paras, "body": "\n\n".join(paras)} for k in stages]
        head_v = "한 줄 결론입니다. " + "가" * 20
        out = {"source": "stub", "mode": "tarot", "sections": secs,
               "headline": head_v, "verdict": "한 줄 결론입니다.", "verdictEvidence": "근거"}
        self._send(out)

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
            LocalHandler.nav_hits.append(q)
            self.path = "/index.html" + (("?" + q) if q else "")
        super().do_GET()

    def log_message(self, *args):
        pass


SEED = {
    "tarot_birth_profile": json.dumps({"y": 1967, "m": 3, "d": 8, "h": 11, "cal": "solar", "g": "male"}),
    "saju_profile_v1": json.dumps({"v": 1, "y": 1967, "m": 3, "d": 8, "hh": 11, "mm": None, "g": "male",
                                   "cal": "solar", "leap": False, "jasi": "josi", "name": "성민"}, ensure_ascii=False),
    "saju-install-banner-hidden": "1",
}

COLLECT = r"""() => {
  const R = document.getElementById('result');
  const nrm = (s) => String(s || '').replace(/\s+/g, ' ').trim();
  const box = (e) => { if (!e) return null; const r = e.getBoundingClientRect();
    return {l: r.left, t: r.top, r: r.right, b: r.bottom, w: r.width, h: r.height}; };
  const vis = (e) => { if (!e) return false; const st = getComputedStyle(e); const b = e.getBoundingClientRect();
    return st.display !== 'none' && st.visibility !== 'hidden' && !e.hidden && b.width > 0 && b.height > 0; };
  const g = R.querySelector('.cards-grid');
  const tiles = [...R.querySelectorAll('.cards-grid > .draw')];
  const info = tiles.map((d) => {
    const card = d.querySelector('.card');
    const img = d.querySelector('.card .art-img') || d.querySelector('.card img');
    const badge = d.querySelector('.badge');
    const title = d.querySelector('.draw-title');
    const num = d.querySelector('.draw-title .num');
    const keys = [...d.querySelectorAll('.keys li')];
    const reading = d.querySelector('.reading');
    const deep = d.querySelector('.deep');
    const firstPart = deep ? deep.querySelector('.dpart:first-child') : null;
    const firstDp = firstPart ? firstPart.querySelector('.dp') : null;
    const summ = reading || firstDp;
    const cs = summ ? getComputedStyle(summ) : null;
    const lh = cs ? (parseFloat(cs.lineHeight) || parseFloat(cs.fontSize) * 1.7) : 0;
    const posEl = d.querySelector('.pos-label');
    const tb = box(d), cb = box(card), sb = box(summ);
    return {
      tick: tb, scrollW: d.scrollWidth, clientW: d.clientWidth,
      hasCard: !!card, imgLoaded: !!(img && img.complete && img.naturalWidth > 0), cardBox: cb,
      badgeText: nrm(badge ? badge.textContent : ''), badgeVis: vis(badge),
      titleText: nrm(title ? title.textContent : ''), titleVis: vis(title),
      numDisplay: num ? getComputedStyle(num).display : '',
      keys: keys.map((k) => ({t: nrm(k.textContent), w: Math.round(k.getBoundingClientRect().width),
                              h: Math.round(k.getBoundingClientRect().height), vis: vis(k)})),
      hasReading: !!reading, summText: nrm(summ ? summ.textContent : ''), summVis: vis(summ),
      summFont: cs ? parseFloat(cs.fontSize) : 0, summW: sb ? Math.round(sb.w) : 0,
      summLines: (summ && lh) ? Math.round((sb ? sb.h : 0) / lh) : 0,
      posBefore: posEl ? getComputedStyle(posEl, '::before').content : '',
      posLabelH: posEl ? Math.round(posEl.getBoundingClientRect().height) : 0,
      badgeTop: badge ? Math.round(badge.getBoundingClientRect().top) : 0,
      cardBottom: cb ? Math.round(cb.b) : 0,
      titleTop: title ? Math.round(title.getBoundingClientRect().top) : 0,
      keysTop: keys.length ? Math.round(keys[0].getBoundingClientRect().top) : 0,
      summTop: sb ? Math.round(sb.t) : 0,
      keyRows: (() => { const tops = new Set(keys.map(k => Math.round(k.getBoundingClientRect().top))); return tops.size; })(),
    };
  });
  const gcs = g ? getComputedStyle(g) : null;
  const de = document.documentElement;
  const ai = R.querySelector('.tr-ai[data-ai="mirror"]');
  const aiPs = ai ? [...ai.querySelectorAll('.tr-ai__body p')].filter((p) => p.getBoundingClientRect().height > 0) : [];
  const over = [...R.querySelectorAll('#result *')].filter((e) => {
    const b = e.getBoundingClientRect(); const st = getComputedStyle(e);
    if (b.width <= 0 || b.height <= 0 || st.display === 'none' || st.visibility === 'hidden' || st.position === 'fixed') return false;
    return b.right > de.clientWidth + 0.5 || b.left < -0.5;
  }).slice(0, 6).map((e) => e.tagName + '.' + String(e.className || '').slice(0, 24));
  return {
    gridClasses: g ? String(g.className || '') : '', gridDisplay: gcs ? gcs.display : '',
    gridCols: gcs ? gcs.gridTemplateColumns : '', gridBox: box(g),
    gridScrollW: g ? g.scrollWidth : 0, gridClientW: g ? g.clientWidth : 0,
    tiles: info,
    aiVis: !!(ai && !ai.hidden && aiPs.length > 0 && !ai.classList.contains('is-loading')),
    iw: de.clientWidth, sw: de.scrollWidth, over,
  };
}"""

BAR_COLLECT = r"""() => {
  const q = (s) => document.querySelector(s);
  const box = (e) => { if (!e) return null; const r = e.getBoundingClientRect();
    return {t: Math.round(r.top), b: Math.round(r.bottom), l: Math.round(r.left), r: Math.round(r.right), h: Math.round(r.height), w: Math.round(r.width)}; };
  const bar = q('#innerBar'), qbar = q('#askCard'), qin = q('#qInput'), row = q('.inner-top__row');
  const cs = qin ? getComputedStyle(qin) : null;
  const csb = bar ? getComputedStyle(bar) : null;
  return {
    iw: document.documentElement.clientWidth, scrollY: Math.round(window.scrollY),
    bar: box(bar), qbar: box(qbar), qin: box(qin), row: box(row),
    barPos: csb ? csb.position : '', barTop: csb ? csb.top : '', barPadTop: csb ? parseFloat(csb.paddingTop) : 0,
    barH: bar ? Math.round(bar.getBoundingClientRect().height) : 0,
    qinStyle: cs ? {h: qin.style.height, overflowY: cs.overflowY, lineH: parseFloat(cs.lineHeight), fs: parseFloat(cs.fontSize),
                    padT: parseFloat(cs.paddingTop), padB: parseFloat(cs.paddingBottom), scrollH: qin.scrollHeight,
                    scrollTop: qin.scrollTop, clientH: qin.clientHeight} : null,
    qval: qin ? qin.value : '',
  };
}"""

WAIT_READY = """() => { const r = document.getElementById('result');
  const vl = r.querySelector('[data-verdict-line]');
  const ai = r.querySelector('.tr-ai[data-ai="mirror"]');
  const ps = ai ? [...ai.querySelectorAll('.tr-ai__body p')].filter(p => p.getBoundingClientRect().height > 0) : [];
  return !!(!r.hidden && vl && vl.classList.contains('is-ai') && vl.textContent.trim()
    && ai && !ai.hidden && !ai.classList.contains('is-loading') && ps.length >= 4
    && r.querySelectorAll('.cards-grid > .draw').length === 3); }"""


def scroll_to(page, sel, offset=120):
    page.evaluate("""(a) => { const e = document.querySelector(a.sel); if (!e) return;
      const y = e.getBoundingClientRect().top + (window.pageYOffset || 0) - a.offset;
      window.scrollTo({ top: Math.max(0, y), behavior: 'instant' }); }""", {"sel": sel, "offset": offset})
    page.wait_for_timeout(300)


def overlap_x(a, b):
    return min(a["r"], b["r"]) - max(a["l"], b["l"])


def overlap_y(a, b):
    return min(a["b"], b["b"]) - max(a["t"], b["t"])


def init_script(seed, fixed_ms=True):
    return """(() => {
      try {
        %s
        const seed = %s;
        for (const [k, v] of Object.entries(seed)) localStorage.setItem(k, v); const __rk = Object.keys(seed).find(k => k.indexOf('tarot_reading_') === 0); if (__rk) sessionStorage.setItem('saju_session_reading_v1', __rk.slice(14));
      } catch (e) {}
    })();""" % (("""const RealDate = Date, fixedMs = %d;
        class MockDate extends RealDate { constructor(...a){ if(a.length===0) super(fixedMs); else super(...a); } static now(){ return fixedMs; } }
        window.Date = MockDate;""" % FIXED_MS if fixed_ms else ""), json.dumps(seed, ensure_ascii=False))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", default=os.environ.get("V941_SHOTS", ""))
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

    def shot(page, name):
        if not shots:
            return
        try:
            page.screenshot(path=os.path.join(shots, name))
        except Exception as exc:  # noqa: BLE001
            print(f"  (스크린샷 실패 {name}: {exc})")

    def make_ctx(browser, w, h, dsf=None, seed=None):
        mob = w < 600
        ctx = browser.new_context(viewport={"width": w, "height": h}, locale="ko-KR", timezone_id="Asia/Seoul",
                                  device_scale_factor=dsf or (2 if mob else 1), is_mobile=mob, has_touch=True)
        ctx.add_init_script(init_script(seed or SEED))
        return ctx

    def attach(page):
        page.on("console", lambda m: console_errors.append(m.text[:300]) if m.type == "error" else None)
        page.on("pageerror", lambda e: page_errors.append(str(e)[:300]))

    def ask_draw3(browser, w, h, question=QUESTION, shot_prefix=None):
        """질문을 적고 카드 3장을 자동으로 뽑는다 — 실제 손님이 쓰는 길(질문 모드)."""
        LocalHandler.calls = []
        ctx = make_ctx(browser, w, h)
        page = ctx.new_page()
        attach(page)
        page.goto(base + "/?tab=tarot", wait_until="load")
        page.wait_for_timeout(700)
        page.locator("#qInput").fill(question)
        page.wait_for_timeout(250)
        page.locator("#qSubmit").click()
        page.wait_for_function("() => document.querySelectorAll('#fan .fan-card').length === 12", timeout=8000)
        page.wait_for_timeout(300)
        page.locator("#autoDrawBtn").click()
        page.wait_for_function(WAIT_READY, timeout=15000)
        page.wait_for_function("""() => { const d = [...document.querySelectorAll('#result .cards-grid > .draw')];
          return d.length === 3 && d.every(x => x.classList.contains('is-in')); }""", timeout=9000)
        page.wait_for_timeout(800)
        return ctx, page

    with sync_playwright() as pw:
        launch_kw = {"args": ["--no-sandbox", "--disable-gpu", "--hide-scrollbars"]}
        if chrome:
            launch_kw["executable_path"] = chrome
        browser = pw.chromium.launch(**launch_kw)

        # ==================================================================
        print("--- 4. 폴드 펼친 화면 640·700·768·840 (+600 경계) — 가로 3열 · 컴팩트 스타일 ---")
        # ==================================================================
        EXPECT = {
            600: {"card": 122, "font": 12.5, "min_tile": 170},
            640: {"card": 122, "font": 12.5, "min_tile": 180},
            700: {"card": 134, "font": 13.0, "min_tile": 200},
            768: {"card": 134, "font": 13.0, "min_tile": 210},
            840: {"card": 148, "font": 13.5, "min_tile": 230},
        }
        for (w, h) in [(600, 900), (640, 900), (700, 900), (768, 1000), (840, 1000)]:
            exp = EXPECT[w]
            ctx, page = ask_draw3(browser, w, h)
            info = page.evaluate(COLLECT)
            g = info["gridBox"]
            tiles = info["tiles"]
            check_b(f"{w}: cards-grid--n3 · display:grid · 3열 트랙 · 카드 3장 같은 줄 · 왼→오 순서",
                    "cards-grid--n3" in info["gridClasses"] and info["gridDisplay"] == "grid"
                    and len(info["gridCols"].split(" ")) == 3 and len(tiles) == 3
                    and max(t["tick"]["t"] for t in tiles) - min(t["tick"]["t"] for t in tiles) <= 1
                    and tiles[0]["tick"]["l"] < tiles[1]["tick"]["l"] < tiles[2]["tick"]["l"],
                    (info["gridClasses"], info["gridDisplay"], info["gridCols"], [round(t["tick"]["l"]) for t in tiles]))
            check_b(f"{w}: 타일 폭 {exp['min_tile']}px 이상 · 타일끼리 겹침 0 · 타일이 그리드 안 · 높이 같음(stretch)",
                    all(t["tick"]["w"] >= exp["min_tile"] for t in tiles)
                    and all(overlap_x(tiles[i]["tick"], tiles[j]["tick"]) <= 0.5 or overlap_y(tiles[i]["tick"], tiles[j]["tick"]) <= 0.5
                            for i in range(3) for j in range(i + 1, 3))
                    and all(t["tick"]["l"] >= g["l"] - 0.5 and t["tick"]["r"] <= g["r"] + 0.5 for t in tiles)
                    and max(t["tick"]["h"] for t in tiles) - min(t["tick"]["h"] for t in tiles) <= 1,
                    ([round(t["tick"]["w"]) for t in tiles], [round(t["tick"]["h"]) for t in tiles]))
            check_b(f"{w}: 타일 안 가로 넘침 0 · 문서 가로 넘침 0 · 화면 밖 요소 0",
                    all(t["scrollW"] <= t["clientW"] + 1 for t in tiles)
                    and info["sw"] <= info["iw"] and info["over"] == [] and info["gridScrollW"] <= info["gridClientW"] + 1,
                    ([t["scrollW"] - t["clientW"] for t in tiles], info["sw"], info["iw"], info["over"]))
            check_b(f"{w}: 카드 그림 로드 · 카드 폭 {exp['card']}px(±2) · 카드가 타일 안에 들어옴(잘림 0)",
                    all(t["hasCard"] and t["imgLoaded"] and t["cardBox"] is not None
                        and abs(t["cardBox"]["w"] - exp["card"]) <= 2
                        and t["cardBox"]["l"] >= t["tick"]["l"] - 0.5 and t["cardBox"]["r"] <= t["tick"]["r"] + 0.5
                        and t["cardBox"]["t"] >= t["tick"]["t"] - 0.5 and t["cardBox"]["b"] <= t["tick"]["b"] + 0.5 for t in tiles),
                    [(t["imgLoaded"], t["cardBox"] and round(t["cardBox"]["w"])) for t in tiles])
            check_b(f"{w}: 방향 배지('정방향/역방향 · 기운') 보임 · 이름 보임(.num 숨김) · 자리 제목 ①②③ 한 줄",
                    all(t["badgeVis"] and re.match(r"^(정방향|역방향) · (불|물|바람|흙)$", t["badgeText"]) for t in tiles)
                    and all(t["titleVis"] and t["titleText"] and t["numDisplay"] == "none" for t in tiles)
                    and all(t["posLabelH"] <= 28 and "①" in tiles[0]["posBefore"] and "②" in tiles[1]["posBefore"]
                            and "③" in tiles[2]["posBefore"] for t in tiles),
                    ([t["badgeText"] for t in tiles], [t["posLabelH"] for t in tiles]))
            check_b(f"{w}: 키워드 칩 3개씩 · 칩 안에서 줄바꿈 없음(높이 ≤ 30px · 폭 ≥ 30px) · 타일 안에서 1~3줄",
                    all(len(t["keys"]) == 3 and all(k["vis"] and k["h"] <= 30 and k["w"] >= 30 for k in t["keys"])
                        and 1 <= t["keyRows"] <= 3 for t in tiles),
                    [[(k["t"], k["w"], k["h"]) for k in t["keys"]] for t in tiles][:1] + [t["keyRows"] for t in tiles])
            check_b(f"{w}: 요약(2~3줄 풀이) 보임 · 글씨 {exp['font']}px · 1~14줄 · 타일 안 순서(제목→카드→배지→이름→키워드→요약)",
                    all(t["summVis"] and len(t["summText"]) >= 20 and t["summFont"] >= exp["font"] - 0.01
                        and 1 <= t["summLines"] <= 14 for t in tiles)
                    and all(t["cardBottom"] <= t["badgeTop"] + 1 and t["badgeTop"] <= t["titleTop"]
                            and t["titleTop"] <= t["keysTop"] and t["keysTop"] <= t["summTop"] + 1 for t in tiles),
                    ([(round(t["summFont"], 1), t["summLines"], len(t["summText"])) for t in tiles],
                     [(t["cardBottom"], t["badgeTop"], t["titleTop"], t["keysTop"], t["summTop"]) for t in tiles][:1]))
            check_b(f"{w}: AI 타로 풀이 표시 · 콘솔/페이지 오류 없음",
                    info["aiVis"] and len([e for e in console_errors if "503" not in e and "favicon" not in e]) == 0
                    and len(page_errors) == 0,
                    (info["aiVis"], console_errors[:2], page_errors[:2]))
            scroll_to(page, "#result .cards-grid", 150)
            shot(page, f"v94_1_{w}x{h}_cards_3col.png")
            scroll_to(page, "#verdictCard", 110)
            shot(page, f"v94_1_{w}x{h}_top.png")
            ctx.close()

        # ==================================================================
        print("--- 5. 390×844 (접은 폰) — 세로 1열 유지 · 질문 2줄 + 스크롤 · edge-to-edge safe area ---")
        # ==================================================================
        ctx, page = ask_draw3(browser, 390, 844)
        info = page.evaluate(COLLECT)
        tiles = info["tiles"]
        check_b("390: 세로 1열(flex column · grid 트랙 없음) · 카드 3장 위→아래 · 카드 폭 104px 그대로 · 겹침 0",
                info["gridDisplay"] == "flex" and info["gridCols"] in ("none", "")
                and len(tiles) == 3 and tiles[0]["tick"]["t"] < tiles[1]["tick"]["t"] < tiles[2]["tick"]["t"]
                and all(abs(t["cardBox"]["w"] - 104) <= 2 for t in tiles)
                and info["sw"] <= info["iw"] and info["over"] == [],
                (info["gridDisplay"], [round(t["cardBox"]["w"]) for t in tiles]))
        check_b("390: 키워드 한 줄(높이 ≤ 30px · 폭 ≥ 42px — 2~3글자씩 깨짐 0) · 가로 넘침 0",
                all(k["vis"] and k["h"] <= 30 and k["w"] >= 42 for t in tiles for k in t["keys"]),
                [[(k["t"], k["w"], k["h"]) for k in t["keys"]] for t in tiles][:1])
        check_b("390: 타로 3장이 카드 요약을 보여 줌(질문 모드 · AI 풀이 표시)",
                all(t["summVis"] for t in tiles) and info["aiVis"], ([t["summVis"] for t in tiles], info["aiVis"]))

        scroll_to(page, "#result .cards-grid", 150)
        bar = page.evaluate(BAR_COLLECT)
        qs = bar["qinStyle"]
        check_b("390 질문 2줄: 입력칸이 2줄 높이로 자람(높이 ≥ 2줄+여백) · 칸 안 스크롤 없음(scrollHeight ≤ clientHeight+1 · scrollTop 0)",
                bar["qval"] == QUESTION and qs is not None
                and qs["h"] != "" and float(str(qs["h"]).replace("px", "")) >= 2 * qs["lineH"] + qs["padT"] + qs["padB"] - 1
                and qs["scrollH"] <= qs["clientH"] + 1 and qs["scrollTop"] == 0 and qs["overflowY"] == "hidden",
                (bar["qval"][:20], qs))
        check_b("390 스크롤 상태: 고정 바가 화면 맨 위(top 0)에 붙고 · 윗줄·질문칸 모두 화면 안(잘림 0 · 바 밖으로 넘침 0)",
                bar["barPos"] == "sticky" and bar["bar"]["t"] == 0 and bar["row"]["t"] >= 0
                and bar["qbar"]["t"] >= bar["row"]["b"] and bar["qin"]["t"] >= 0
                and bar["qbar"]["b"] <= bar["bar"]["b"] + 1 and bar["row"]["b"] <= bar["qbar"]["t"] + 1
                and bar["barPadTop"] == 6,
                (bar["bar"], bar["row"], bar["qbar"], bar["qin"], bar["barPadTop"]))
        shot(page, "v94_1_390x844_question2_scrolled.png")

        # edge-to-edge 재현 — 상단 safe area 42px(상태 표시줄 + 크롬 주소줄이 화면을 덮는 기기)
        cdp = ctx.new_cdp_session(page)
        cdp.send("Emulation.setSafeAreaInsetsOverride", {"insets": {"top": 42, "bottom": 0, "left": 0, "right": 0}})
        page.wait_for_timeout(400)
        bar2 = page.evaluate(BAR_COLLECT)
        qs2 = bar2["qinStyle"]
        check_b("390 edge-to-edge(top 42px): .inner-top 위 여백 48px(6+42) · 윗줄은 safe area(42) 아래에서 시작(row.top ≥ 42)",
                bar2["barPadTop"] == 48 and bar2["row"]["t"] >= 42 and bar2["bar"]["t"] == 0,
                (bar2["barPadTop"], bar2["row"], bar2["bar"]))
        check_b("390 edge-to-edge(top 42px): 질문칸 2줄 전체가 safe area 아래 화면 안(윗글자 잘림 0 · 칸 안 스크롤 0 · 바 바깥으로 넘침 0)",
                bar2["qbar"]["t"] >= 42 and bar2["qin"]["t"] >= 42
                and bar2["qin"]["b"] <= bar2["bar"]["b"] + 1 and bar2["qbar"]["b"] <= bar2["bar"]["b"] + 1
                and qs2["scrollH"] <= qs2["clientH"] + 1 and qs2["scrollTop"] == 0
                and float(str(qs2["h"]).replace("px", "")) >= 2 * qs2["lineH"] + qs2["padT"] + qs2["padB"] - 1
                and bar2["bar"]["b"] <= 844,
                (bar2["qbar"], bar2["qin"], bar2["bar"], qs2))
        scroll_to(page, "#result .cards-grid", 200)
        shot(page, "v94_1_390x844_safearea42_scrolled.png")
        # 3줄 질문도 칸 최대 높이(3줄)까지 자라며 윗부분이 잘리지 않는지
        page.locator("#qInput").fill(QUESTION + " 잠도 안 와요.")
        page.wait_for_timeout(350)
        bar3 = page.evaluate(BAR_COLLECT)
        qs3 = bar3["qinStyle"]
        check_b("390 edge-to-edge: 3줄 질문 — 칸이 3줄 높이까지 자람 · 칸 안 스크롤 없음 · 바 윗줄·질문칸 잘림 0",
                bar3["row"]["t"] >= 42 and bar3["qbar"]["t"] >= 42 and qs3["scrollH"] <= qs3["clientH"] + 1
                and qs3["overflowY"] == "hidden"
                and float(str(qs3["h"]).replace("px", "")) >= 3 * qs3["lineH"] + qs3["padT"] + qs3["padB"] - 1,
                (bar3["row"], bar3["qbar"], qs3))
        ctx.close()

        # ==================================================================
        print("--- 6. 질문 말투 — 자유 질문이면 '~때예요' · 오늘 질문/주제 고르기/오늘의 운세는 그대로 ---")
        # ==================================================================
        ITEMS = [{"n": 54, "rev": True}, {"n": 26, "rev": False}, {"n": 55, "rev": False}]

        def seed_reading(rid, **kw):
            r = {"id": rid, "ts": FIXED_MS, "mode": "ask", "items": ITEMS}
            r.update(kw)
            return {**SEED, f"tarot_reading_{rid}": json.dumps(r, ensure_ascii=False)}

        def load_seeded(seed):
            c = browser.new_context(viewport={"width": 700, "height": 900}, locale="ko-KR", timezone_id="Asia/Seoul",
                                    device_scale_factor=1, is_mobile=False, has_touch=True)
            c.add_init_script(init_script(seed))
            p = c.new_page()
            attach(p)
            p.goto(base + "/?tab=all", wait_until="load")
            p.wait_for_timeout(1100)
            p.locator("#itabTarot").click()
            p.wait_for_function("() => document.querySelectorAll('#result .cards-grid > .draw').length === 3", timeout=8000)
            p.wait_for_timeout(600)
            info_ = p.evaluate(COLLECT)
            return c, p, [t["summText"] for t in info_["tiles"]]

        # 6a. 자유 질문 — 어느 갈래에도 안 걸려 today 로 떨어지는 질문
        c, p, texts = load_seeded(seed_reading("v941a", q="요즘 인생이 걱정이에요. 어떻게 해야 할까요?", topic="today"))
        check_b("6a 자유 질문(주제 없음): 원본 today 문장이 오늘 운세 말투 없이 '~때예요'로 다듬어짐(3장 모두)",
                len(texts) == 3 and all(t for t in texts)
                and all("날이에요" not in t and "오늘" not in t for t in texts)
                and texts[0].startswith("지난 갈등을 풀고 화해하기 좋은 때예요.")
                and texts[1].startswith("여러 생각과 사람이 부딪히는 때예요.")
                and "때예요" in texts[2],
                texts)
        # 6b. 오늘을 묻는 질문 — 오늘의 운세 말투 유지
        c.close()
        c, p, texts_today = load_seeded(seed_reading("v941b", q="오늘 하루 조심할 점이 궁금해요.", topic="today"))
        check_b("6b 오늘을 묻는 질문('오늘'): 기존 오늘의 운세 문장 그대로('지난 갈등을 풀고 화해하기 좋은 날이에요.')",
                len(texts_today) == 3 and texts_today[0].startswith("지난 갈등을 풀고 화해하기 좋은 날이에요.")
                and texts_today[1].startswith("여러 생각과 사람이 부딪히는 날이에요."),
                texts_today)
        c.close()
        # 6c. 주제 버튼으로 '오늘 운세'를 고른 뽑기 — topicKey 가 있으니 그대로
        c, p, texts_pick = load_seeded(seed_reading("v941c", q="요즘 인생이 걱정이에요. 어떻게 해야 할까요?",
                                                   topic="today", topicKey="today", topicLabel="오늘 운세"))
        check_b("6c 주제 버튼(오늘 운세)으로 고른 경우: 바꾸지 않고 원래 문장 그대로",
                len(texts_pick) == 3 and texts_pick[0].startswith("지난 갈등을 풀고 화해하기 좋은 날이에요."),
                texts_pick)
        c.close()
        # 6d. 건강 주제로 걸린 질문 — health 문장(이미 상황 말투) 사용
        c, p, texts_h = load_seeded(seed_reading("v941d", q="요즘 컨디션이 걱정이에요. 어떻게 해야 할까요?", topic="health"))
        check_b("6d 건강 질문('컨디션') → health 문장: 소드 5 역방향 '지쳤던 기운이 서서히 돌아와요…'",
                len(texts_h) == 3 and texts_h[0].startswith("지쳤던 기운이 서서히 돌아와요.")
                and all("날이에요" not in t for t in texts_h),
                texts_h)
        c.close()

        # 6e. 함수 단위 — detectTopic · askGistText · isTodayQuestion
        c = browser.new_context(viewport={"width": 700, "height": 900}, locale="ko-KR", timezone_id="Asia/Seoul")
        c.add_init_script(init_script(SEED))
        p = c.new_page()
        attach(p)
        p.goto(base + "/?tab=tarot", wait_until="load")
        p.wait_for_timeout(700)
        unit = p.evaluate("""() => ({
          t1: detectTopic('요즘 인생이 걱정이에요. 어떻게 해야 할까요?'),
          t2: detectTopic('요즘 컨디션이 걱정이에요. 어떻게 해야 할까요?'),
          t3: detectTopic('요즘 인생과 컨디션이 걱정이에요. 어디를 조심하면 좋을까요?'),
          t4: detectTopic('체력이 자꾸 떨어져요'), t5: detectTopic('오늘 운세 알려 주세요'),
          g1: askGistText('지난 갈등을 풀고 화해하기 좋은 날이에요. 먼저 손을 내밀면 풀립니다.'),
          g2: askGistText('오늘은 당신 손에 이미 필요한 것이 다 있는 날이에요. 오늘처럼 좋은 날은 없습니다.'),
          g3: askGistText('오늘은 아직 아무것도 정해지지 않은 하루예요. 오늘은 쉬어 가도 좋습니다.'),
          g4: askGistText('여럿이 어울려도 마음이 겉도는 날일 수 있어요.'),
          d1: isTodayQuestion('오늘 하루 조심할 점이 궁금해요'), d2: isTodayQuestion('요즘 인생이 걱정이에요'),
          d3: isTodayQuestion('이번 주 운세가 궁금해요'), d4: isTodayQuestion(''),
        })""")
        check_b("detectTopic: '인생이 걱정' → today · '컨디션' → health · '조심' 포함 → caution(→today 대체) · '체력' → health",
                unit["t1"] == "today" and unit["t2"] == "health" and unit["t3"] == "caution"
                and unit["t4"] == "health" and unit["t5"] == "today", unit)
        check_b("askGistText: 날이에요→때예요 · 오늘은→지금은 · 하루예요→때예요 · 날일 수 있어요→때일 수 있어요 · 좋은 날은→좋은 때는 · 남은 '오늘/날이에요' 0",
                unit["g1"] == "지난 갈등을 풀고 화해하기 좋은 때예요. 먼저 손을 내밀면 풀립니다."
                and unit["g2"] == "지금은 당신 손에 이미 필요한 것이 다 있는 때예요. 지금처럼 좋은 때는 없습니다."
                and unit["g3"] == "지금은 아직 아무것도 정해지지 않은 때예요. 지금은 쉬어 가도 좋습니다."
                and unit["g4"] == "여럿이 어울려도 마음이 겉도는 때일 수 있어요.",
                [unit["g1"], unit["g2"], unit["g3"], unit["g4"]])
        check_b("isTodayQuestion: '오늘'·'운세' 포함 질문만 True",
                unit["d1"] is True and unit["d2"] is False and unit["d3"] is True and unit["d4"] is False, unit)
        c.close()

        # ==================================================================
        print("--- 7. 서비스워커 — 옛 캐시 삭제 · saju-web-v96.4 활성 · 클레임 · 첫 방문 새로 고침 0 ---")
        # ==================================================================
        c = browser.new_context(viewport={"width": 1000, "height": 800}, locale="ko-KR", timezone_id="Asia/Seoul")
        c.add_init_script(init_script(SEED))
        p = c.new_page()
        attach(p)
        # 서비스워커를 등록하지 않는 같은 주소의 정적 파일에서 옛 캐시(saju-web-v94)를 먼저 심어 둔다.
        p.goto(base + "/README.md", wait_until="load")
        p.wait_for_timeout(200)
        seeded = p.evaluate("""async () => {
          const cache = await caches.open('saju-web-v94');
          await cache.put(new Request('./old-v94'), new Response('old v94'));
          let ctrl = !!navigator.serviceWorker.controller;
          let keys = await caches.keys();
          return { ctrl, keys };
        }""")
        check_b("준비: 서비스워커가 없는 페이지에서 옛 캐시('saju-web-v94')를 심어 둠 · 컨트롤러 없음",
                "saju-web-v94" in seeded["keys"] and seeded["ctrl"] is False, seeded)
        console_errors.clear()   # 정적 파일(README.md) 방문 때 브라우저가 찾는 favicon.ico 404 는 앱과 무관 — 여기서부터 센다

        nav_count = {"n": 0}
        p.on("framenavigated", lambda f: nav_count.__setitem__("n", nav_count["n"] + 1) if f == p.main_frame else None)
        p.goto(base + "/?tab=tarot", wait_until="load")
        p.wait_for_function("() => navigator.serviceWorker && navigator.serviceWorker.controller != null", timeout=10000)
        p.wait_for_timeout(300)
        nav_count["n"] = 0   # 첫 진입(1회)을 뺀 뒤 — controllerchange 로 추가 새로 고침이 없는지 센다
        p.wait_for_timeout(1800)
        after = p.evaluate("""async () => {
          const keys = await caches.keys();
          const names = [];
          for (const k of keys) { const c = await caches.open(k); names.push([k, (await c.keys()).length]); }
          const reg = await navigator.serviceWorker.getRegistration();
          return { keys, names, ctrl: !!navigator.serviceWorker.controller,
                   script: navigator.serviceWorker.controller ? navigator.serviceWorker.controller.scriptURL : '',
                   active: reg && reg.active ? reg.active.state : '' };
        }""")
        check_b("새 sw 활성: 캐시는 saju-web-v96.4 하나만 · 옛 캐시(saju-web-v94) 삭제됨 · 프리캐시 채워짐(10개 이상)",
                "saju-web-v96.4" in after["keys"] and "saju-web-v94" not in after["keys"]
                and len(after["keys"]) == 1
                and any(k == "saju-web-v96.4" and n >= 10 for k, n in after["names"]),
                after)
        check_b("clients.claim: 컨트롤러가 saju-web-v96.4 sw.js · active 상태 · 첫 방문엔 controllerchange 새로 고침 0(추가 로드 0회)",
                after["ctrl"] is True and after["script"].endswith("/sw.js") and after["active"] == "activated"
                and nav_count["n"] == 0,
                (after["ctrl"], after["script"], after["active"], nav_count["n"]))

        # 다음 네비게이션은 캐시가 아니라 네트워크로 나가는지 (network-first)
        LocalHandler.nav_hits.clear()
        p.goto(base + "/?tab=tarot", wait_until="load")
        p.wait_for_timeout(600)
        check_b("HTML 네비게이션 network-first: 서비스워커가 컨트롤하는 상태에서 다음 이동도 서버로 요청이 감(query 'tab=tarot')",
                any("tab=tarot" in x for x in LocalHandler.nav_hits), LocalHandler.nav_hits[-3:])
        # 서버가 HTML 을 바꿔 내려보내면 새 내용이 그대로 보이는지
        marker_seen = {"v": None}
        orig_do_get = LocalHandler.do_GET

        def patched_get(handler_self):
            path, _, q = handler_self.path.partition("?")
            if path == "/" and LocalHandler.nav_hits:
                m_ver = re.search(r'<span class="site-ver">v[0-9.]+</span>', idx)
                old_span = m_ver.group(0) if m_ver else '</body>'
                ins = old_span + '<!-- nav-marker-941 -->' if m_ver else '<!-- nav-marker-941 --></body>'
                body = (ROOT / "index.html").read_text(encoding="utf-8").replace(old_span, ins, 1)
                raw = body.encode("utf-8")
                handler_self.send_response(200)
                handler_self.send_header("Content-Type", "text/html; charset=utf-8")
                handler_self.send_header("Content-Length", str(len(raw)))
                handler_self.end_headers()
                handler_self.wfile.write(raw)
                return
            orig_do_get(handler_self)

        LocalHandler.do_GET = patched_get
        try:
            p.goto(base + "/?tab=tarot", wait_until="load")
            p.wait_for_timeout(500)
            marker_seen["v"] = p.evaluate("() => document.documentElement.outerHTML.indexOf('nav-marker-941') !== -1 || document.documentElement.innerHTML.indexOf('nav-marker-941') !== -1")
        finally:
            LocalHandler.do_GET = orig_do_get
        check_b("HTML network-first 확인: 서버가 새로 내려준 응답(마커 주석)이 캐시 대신 그대로 화면에 반영됨",
                marker_seen["v"] is True, marker_seen)
        c.close()

        real_console_errors = [e for e in console_errors if "503" not in e and "favicon" not in e]
        check_b("콘솔 오류(console.error) 0건", len(real_console_errors) == 0, real_console_errors[:3])
        check_b("페이지 오류(pageerror) 0건", len(page_errors) == 0, page_errors[:3])
        browser.close()

    server.shutdown()
    print()
    if failures:
        print(f"FAIL — {len(failures)}건 실패 (통과 {passed}건)")
        for f in failures:
            print("  ✗", f)
        sys.exit(1)
    print(f"PASS — {passed}건 모두 통과")


if __name__ == "__main__":
    main()
