#!/usr/bin/env python3
"""v95.2 검증 — 「2027년 운세」 화면 맨 아래 1:1 맞춤 심화 리포트 오픈 특가 배너.

최성민 님 승인(2026-12-31 17:40 `둘 다 진행`)으로, `2027년 운세` 화면 하단(#nyBottomCta 아래)에
리틀리 직링크 2종(2027 1:1 맞춤 신년 리포트 14,900원 · 재회·인연·궁합 1:1 심화 리포트 29,000원) 배너 카드를
프리뷰 브랜치로 더했다. 이 테스트는 그 배너가 기존 무료 2027 화면을 해치지 않는지 확인한다.

  1) 정적 — sw.js `saju-web-v95-2` · `assets/premium-2027-cover.webp` 프리캐시 · 푸터 v95.2 · README v95.2 절.
     배너 마크업(`#nyPremBanner` · 표지 견본 webp · 제목 · 정가 29,000원 취소선 → 14,900원 49% ·
     메인 #nyPremBuy → litt.ly/sadtree/sale/uM1gion · 보조 #nyPremGunghap → litt.ly/sadtree/sale/1dNVWdD ·
     target=_blank · rel=noopener noreferrer · 안내 문구)과 기존 무료 기능(복채 DwG7WiV · ?preset= · 3열 · '~때예요').
  2) 이미지 — assets/premium-2027-cover.webp 는 RIFF/WEBP 360×509 · 작은 용량.
  3) Playwright — 390×844 · 360×740 · 768×1024 · 1024×768 · 840×900 · 다크 모드 · 생년월일 없는 첫 방문:
     · 배너는 #viewNewyear 안 맨 마지막(#nyBottomCta 다음)에 보임 · 가로 넘침 0 · 콘솔 오류 0
     · 표지 이미지 실제 로드(naturalWidth 360) · 제목/가격/링크 문구 그대로
     · 메인 버튼 클릭 → 새 탭(litt.ly/sadtree/sale/uM1gion · window.opener 없음) · 보조 링크 → 1dNVWdD
     · 기존 2027 무료 풀이(#nyOut · 통합 풀이 · AI 버튼 · 길일 달력 CTA · 복채 버튼) 그대로
  4) 회귀 아님 — 구버전 테스트는 캐시 이름·푸터 기대치만 v95.2 로 올려 함께 돌린다.

실행:
    python3 test/verify_v95_2.py [--shots /workspace/downloads/saju-v95-2-preview]
                                 [--mobile-shot /workspace/downloads/sadtreesaju_v95_2_preview_mobile.png]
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


sw = (ROOT / "sw.js").read_text(encoding="utf-8")
idx = (ROOT / "index.html").read_text(encoding="utf-8")
saju_html = (ROOT / "saju.html").read_text(encoding="utf-8")
readme = (ROOT / "README.md").read_text(encoding="utf-8")
ny_js = (ROOT / "newyear2027.js").read_text(encoding="utf-8")

MAIN_URL = "https://litt.ly/sadtree/sale/uM1gion"
SUB_URL = "https://litt.ly/sadtree/sale/1dNVWdD"
DONATE_URL = "https://litt.ly/sadtree/sale/DwG7WiV"
TITLE = "이 흐름, 내 이름 박힌 A4 12쪽 정밀 소책자 PDF로 소장하기"
COVER = ROOT / "assets" / "premium-2027-cover.webp"

# ---------------------------------------------------------------------------
# 0. 정적 — 버전 · 서비스 워커 · README
# ---------------------------------------------------------------------------
print("--- 0. 정적 — sw v95.2 · 프리캐시 · 푸터 · README ---")
check("sw.js CACHE_NAME = 'saju-web-v95-2'", "const CACHE_NAME = 'saju-web-v95-2';" in sw, sw[:240])
pre = sw[sw.find("PRECACHE_URLS"): sw.find("];", sw.find("PRECACHE_URLS"))]
check("sw.js 프리캐시에 './assets/premium-2027-cover.webp'", "'./assets/premium-2027-cover.webp'" in pre, pre[-200:])
for f in ["./style.css", "./newyear2027.js", "./newyear2027-raw.js", "./img/hero-card.jpg", "./manifest.webmanifest"]:
    check(f"sw.js 프리캐시 유지: {f}", f"'{f}'" in pre, "")
check("sw.js 머리말에 v95.2 설명", "v95.2 —" in sw, "")
check("index.html 푸터 v95.2", '<span class="site-ver">v95.2</span>' in idx, "")
check("saju.html 푸터 v95.2", re.search(r'<footer class="footer">.*?v95\.2', saju_html, re.S) is not None, "")
check("README v95.2 절 · saju-web-v95-2", "**v95.2 — 1:1 맞춤 심화 리포트 오픈 특가 배너" in readme
      and "saju-web-v95-2" in readme, "")

# ---------------------------------------------------------------------------
# 1. 배너 마크업 — 2027년 운세 화면 맨 아래 · 리틀리 직링크 2종 · 가격 · 표지
# ---------------------------------------------------------------------------
print("--- 1. 정적 — 배너 마크업 · 링크 · 가격 · 표지 ---")
m_view = re.search(r'<section class="view" id="viewNewyear"[^>]*>(.*?)<!-- v88 — 이달의 길일 달력', idx, re.S)
view_html = m_view.group(1) if m_view else ""
check("#viewNewyear 안에 #nyPremBanner", bool(view_html) and 'id="nyPremBanner"' in view_html, "")
check("배너는 #nyBottomCta(길일 달력 CTA) 다음 · #viewNewyear 의 마지막 section",
      bool(view_html) and view_html.find('id="nyBottomCta"') < view_html.find('id="nyPremBanner"')
      and view_html.rstrip().endswith('</section>')
      and '<section' not in view_html[view_html.find('id="nyPremBanner"'):].split('</section>', 1)[-1]
      and view_html.count('<section') == 3,
      view_html[-300:])

m_banner = re.search(r'<section class="nyprem" id="nyPremBanner".*?</section>', idx, re.S)
banner = m_banner.group(0) if m_banner else ""
check("배너 카드 한 덩어리로 파싱", bool(banner), "")
check("aria-labelledby=nyPremTitle · h3#nyPremTitle 문구 그대로",
      'aria-labelledby="nyPremTitle"' in banner and f'id="nyPremTitle">{TITLE}</h3>' in banner, "")
check("표지 견본 img — assets/premium-2027-cover.webp 상대경로 · width/height · lazy · alt",
      'src="assets/premium-2027-cover.webp"' in banner and 'width="360" height="509"' in banner
      and 'loading="lazy"' in banner and 'alt="2027 1:1 맞춤 신년 리포트 소책자 표지 견본"' in banner, "")
check("표지 캡션 ‘표지 견본’", '<figcaption class="nyprem__cap">표지 견본</figcaption>' in banner, "")
check("오픈 특가 배지 49% · kicker 1:1 맞춤 심화 리포트 · 소책자 PDF",
      '<span class="nyprem__badge">오픈 특가 49%</span>' in banner
      and "1:1 맞춤 심화 리포트 · 소책자 PDF" in banner, "")
check("정가 29,000원 취소선(.nyprem__was) → 오픈 특가 14,900원(.nyprem__sale) · 49%(.nyprem__off)",
      '<span class="nyprem__was">정가 29,000원</span>' in banner
      and '<span class="nyprem__sale">14,900원</span>' in banner
      and '<span class="nyprem__off">49%</span>' in banner, "")
check("CSS .nyprem__was 에 취소선(text-decoration:line-through)",
      re.search(r"\.nyprem__was\{[^}]*text-decoration:line-through", idx) is not None, "")

m_buy = re.search(r'<a class="nyprem__cta" id="nyPremBuy"[^>]*>.*?</a>', banner, re.S)
buy_tag = m_buy.group(0) if m_buy else ""
check("메인 버튼 #nyPremBuy → httpl://…uM1gion · target=_blank · rel=noopener noreferrer",
      f'href="{MAIN_URL}"' in buy_tag and 'target="_blank"' in buy_tag
      and 'rel="noopener noreferrer"' in buy_tag and "2027 1:1 맞춤 신년 리포트 받기" in buy_tag, buy_tag[:260])

m_sub = re.search(r'<a class="nyprem__more" id="nyPremGunghap"[^>]*>.*?</a>', banner, re.S)
sub_tag = m_sub.group(0) if m_sub else ""
check("보조 링크 #nyPremGunghap → 재회·인연·궁합 1:1 심화 리포트 · 29,000원 · 1dNVWdD · target/rel",
      f'href="{SUB_URL}"' in sub_tag and 'target="_blank"' in sub_tag
      and 'rel="noopener noreferrer"' in sub_tag
      and "재회·인연·궁합 1:1 심화 리포트" in sub_tag
      and "29,000원" in sub_tag and "<b>29,000원 →</b>" in sub_tag, sub_tag[:300])
check("보조 링크에 ‘인기’ 태그", '<span class="nyprem__more-tag">인기</span>' in sub_tag, "")
check("안내 줄 — 3시간 이내 이메일 발송(심야 22~08시 다음 날 오전 11시까지) · 제작 착수 전 100% 환불",
      "결제·주문 정보 입력 후 3시간 이내 이메일 발송(심야 22~08시는 다음 날 오전 11시까지)" in idx
      and "제작 착수 전 100% 환불" in idx, "")
check("배너 안 링크는 정확히 2개(메인·보조) · 둘 다 새 탭",
      banner.count("<a ") == 2 and banner.count('target="_blank"') == 2
      and banner.count('rel="noopener noreferrer"') == 2, banner.count("<a "))
check("배너 안에 다른 외부 링크·스크립트 없음", "http://" not in banner and "<script" not in banner, "")

# 기존 무료 기능·기존 링크는 그대로
check("복채 링크 그대로(nySupport → DwG7WiV, 새 탭)", f"var NY_DONATE_URL = '{DONATE_URL}';" in ny_js
      and 'id="nySupport" href="' in ny_js and 'NY_DONATE_URL' in ny_js
      and 'target="_blank" rel="noopener noreferrer">복채 1,000원 보내기' in ny_js, "")
check("?preset= 랜딩 코드·CSS 유지", "preset-landing" in idx and "preset" in idx, "")
check("'~때예요' 말투 함수(askGistText) 그대로", "function askGistText(" in idx, "")
check("2027 타로 3열 규칙(cards-grid--n3) 그대로", "cards-grid--n3" in idx, "")
check("2027 무료 풀이 섹션 id 그대로(#ny88Hero · #ny95Integrated · #nyAiDeep · #nyBottomCta)",
      all(x in idx or x in ny_js for x in ['ny88Hero', 'ny95Integrated', 'nyAiDeep', 'nyBottomCta']), "")
check("배너 클릭 지표는 premium_click(기존 지표에 덧붙임)",
      'nyTrack("premium_click")' in idx and '["nyPremBuy", "nyPremGunghap"].forEach' in idx, "")
check("배너는 2027 화면 밖(다른 view)에 중복 없음", idx.count('id="nyPremBanner"') == 1, idx.count('id="nyPremBanner"'))

# ---------------------------------------------------------------------------
# 2. 표지 견본 이미지
# ---------------------------------------------------------------------------
print("--- 2. 표지 견본 webp ---")
check("assets/premium-2027-cover.webp 있음", COVER.exists(), str(COVER))
if COVER.exists():
    raw = COVER.read_bytes()
    check("webp 헤더 RIFF….WEBP", raw[:4] == b"RIFF" and raw[8:12] == b"WEBP", raw[:16])
    size_kb = len(raw) / 1024
    check(f"작은 용량 {size_kb:.1f}KB (≤ 40KB)", size_kb <= 40, size_kb)
    if raw[:4] == b"RIFF" and raw[12:16] == b"VP8":
        # VP8 / VP8L / VP8X 헤더에서 가로·세로(360×509 기대)
        w = h = None
        if raw[12:16] == b"VP8X":
            w = 1 + int.from_bytes(raw[24:27], "little")
            h = 1 + int.from_bytes(raw[27:30], "little")
        elif raw[12:16] == b"VP8 ":
            w, h = struct.unpack("<HH", raw[26:30])
            w &= 0x3FFF
            h &= 0x3FFF
        check("표지 썸네일 크기 360×509(1:1.414 표지 비율)", (w, h) == (360, 509), (w, h))

# ===========================================================================
# 3. Playwright — 실제 화면
# ===========================================================================
try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover
    print("playwright 가 필요합니다:  pip install playwright")
    sys.exit(1)

FIXED_DEC_MS = 1798425600000   # 2026-12-28 12:00 KST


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


SEED_1967 = {
    "tarot_birth_profile": json.dumps({"y": 1967, "m": 3, "d": 8, "h": 11, "cal": "solar", "g": "male"}),
    "saju_profile_v1": json.dumps({"v": 1, "y": 1967, "m": 3, "d": 8, "hh": 11, "mm": None, "g": "male",
                                   "cal": "solar", "leap": False, "jasi": "josi", "name": "성민"}, ensure_ascii=False),
    "saju-install-banner-hidden": "1",
}

PAGE_INFO = r"""() => {
  const view = document.getElementById('viewNewyear');
  const out = document.getElementById('nyOut');
  const b = document.getElementById('nyPremBanner');
  const cta = document.getElementById('nyBottomCta');
  const cv = (e) => !!(e && (e.checkVisibility ? e.checkVisibility() : (e.offsetParent !== null && e.getBoundingClientRect().height > 0)));
  const link = (id) => { const a = document.getElementById(id); if (!a) return null; const r = a.getBoundingClientRect();
    return { href: a.getAttribute('href'), target: a.getAttribute('target'), rel: a.getAttribute('rel'),
             text: a.innerText.replace(/\s+/g, ' ').trim(), vis: cv(a), h: Math.round(r.height), w: Math.round(r.width),
             top: Math.round(r.top), bottom: Math.round(r.bottom) }; };
  const img = b ? b.querySelector('img') : null;
  const q = (s) => b ? b.querySelector(s) : null;
  const title = document.getElementById('nyPremTitle');
  const rb = b ? b.getBoundingClientRect() : null;
  const rc = cta ? cta.getBoundingClientRect() : null;
  const sections = view ? [...view.querySelectorAll(':scope > section')] : [];
  const cs = b ? getComputedStyle(b) : null;
  const buy = link('nyPremBuy'), sub = link('nyPremGunghap');
  const bt = title ? title.getBoundingClientRect() : null;
  return {
    sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth,
    viewVis: !!(view && !view.hidden), outVis: !!(out && !out.hidden),
    inView: !!(b && view && view.contains(b)),
    afterCta: !!(b && cta && (cta.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING) !== 0),
    lastSection: sections.length > 0 && sections[sections.length - 1] === b,
    bVis: cv(b),
    bRect: rb ? { x: Math.round(rb.left), w: Math.round(rb.width), h: Math.round(rb.height), right: Math.round(rb.right) } : null,
    gapAfterCta: (rb && rc) ? Math.round(rb.top - rc.bottom) : null,
    title: title ? title.innerText.trim() : '', titleVis: cv(title),
    titleClipped: !!(title && title.scrollWidth > title.clientWidth + 1),
    titleRect: bt ? { w: Math.round(bt.width), h: Math.round(bt.height) } : null,
    img: img ? { src: img.getAttribute('src'), complete: img.complete, nw: img.naturalWidth, nh: img.naturalHeight,
                 w: Math.round(img.getBoundingClientRect().width), h: Math.round(img.getBoundingClientRect().height) } : null,
    was: q('.nyprem__was') ? q('.nyprem__was').innerText.trim() : '',
    wasDeco: q('.nyprem__was') ? getComputedStyle(q('.nyprem__was')).textDecorationLine : '',
    sale: q('.nyprem__sale') ? q('.nyprem__sale').innerText.trim() : '',
    off: q('.nyprem__off') ? q('.nyprem__off').innerText.trim() : '',
    badge: q('.nyprem__badge') ? q('.nyprem__badge').innerText.trim() : '',
    kicker: q('.nyprem__kicker') ? q('.nyprem__kicker').innerText.trim() : '',
    note: q('.nyprem__note') ? q('.nyprem__note').innerText.replace(/\s+/g, ' ').trim() : '',
    chips: b ? [...b.querySelectorAll('.nyprem__chip')].map(c => c.innerText.trim()) : [],
    buy, sub,
    order: (buy && sub) ? Math.round(buy.top) < Math.round(sub.top) : null,
    bg: cs ? (cs.backgroundImage || cs.backgroundColor) : '',
    bColor: cs ? cs.color : '',
    overflow: view ? [...view.querySelectorAll('*')].filter(e => {
      const s = getComputedStyle(e); if (s.display === 'none' || s.visibility === 'hidden') return false;
      if (e.closest('details:not([open])') && !e.closest('summary')) return false;
      const r = e.getBoundingClientRect(); return r.width > 0 && (r.right > innerWidth + 1 || r.left < -1);
    }).map(e => (e.id || e.className || e.tagName).toString().slice(0, 40)).slice(0, 6) : [],
    hasIntg: !!document.getElementById('ny95Integrated'), hasAi: !!document.getElementById('nyAiDeep'),
    hasMonths: !!document.getElementById('ny88Months'), foldOpen: !!(document.getElementById('nyMore') && document.getElementById('nyMore').open),
    calBtn: (document.getElementById('nyCalendarOpen') || {}).innerText || '',
    support: (() => { const a = document.getElementById('nySupport'); return a ? { href: a.getAttribute('href'), text: a.innerText.trim() } : null; })(),
    formVis: cv(document.getElementById('nyForm')),
    previews: [...document.querySelectorAll('#ny95Integrated .ny95-sec')].length,
  };
}"""


def init_script(seed=None, fixed_ms=None):
    date_js = ""
    if fixed_ms:
        date_js = ("""const RealDate = Date, fixedMs = %d;
        class MockDate extends RealDate { constructor(...a){ if(a.length===0) super(fixedMs); else super(...a); }
          static now(){ return fixedMs; } }
        window.Date = MockDate;""" % fixed_ms)
    seed_js = ""
    if seed:
        seed_js = "const seed = %s; for (const [k, v] of Object.entries(seed)) { try { localStorage.setItem(k, v); } catch (e) {} }" % json.dumps(seed, ensure_ascii=False)
    return "(() => { try { %s %s } catch (e) {} })();" % (date_js, seed_js)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", default=os.environ.get("V95_2_SHOTS", ""))
    ap.add_argument("--mobile-shot", default=os.environ.get("V95_2_MOBILE_SHOT", ""))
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

    def attach(page):
        page.on("console", lambda m: console_errors.append(m.text[:300]) if m.type == "error" else None)
        page.on("pageerror", lambda e: page_errors.append(str(e)[:300]))

    LITTLY_STUB = "<!doctype html><meta charset='utf-8'><title>littly stub</title><p>littly stub</p>"

    def new_ctx(browser, w, h, seed=None, dark=False):
        mob = w < 600
        ctx = browser.new_context(viewport={"width": w, "height": h}, locale="ko-KR", timezone_id="Asia/Seoul",
                                  device_scale_factor=2 if mob else 1, is_mobile=mob, has_touch=mob,
                                  color_scheme="dark" if dark else "light")
        ctx.add_init_script(init_script(seed, FIXED_DEC_MS))
        # 바깥 리틀리 페이지는 실제로 열지 않고 가짜 응답(새 탭·주소만 확인)
        ctx.route("https://litt.ly/**", lambda route: route.fulfill(status=200, content_type="text/html; charset=utf-8", body=LITTLY_STUB))
        return ctx

    with sync_playwright() as pw:
        launch_kw = {"args": ["--no-sandbox", "--disable-gpu", "--hide-scrollbars"]}
        if chrome:
            launch_kw["executable_path"] = chrome
        browser = pw.chromium.launch(**launch_kw)

        # ==================================================================
        print("--- 3-A. 390×844(모바일) — 배너 위치 · 표지 · 가격 · 링크 ---")
        # ==================================================================
        ctx = new_ctx(browser, 390, 844, seed=SEED_1967)
        page = ctx.new_page(); attach(page)
        page.goto(base + "/?mode=2027", wait_until="load"); page.wait_for_timeout(1400)
        d = page.evaluate(PAGE_INFO)
        check_b("390: 2027 화면 열림 · 기존 무료 풀이 그대로(#nyOut · 통합 풀이 6갈래 · AI 버튼 · 12달 · 접힘 펼침 · 길일 달력 CTA)",
                d["viewVis"] and d["outVis"] and d["hasIntg"] and d["hasAi"] and d["hasMonths"] and d["previews"] == 6
                and d["foldOpen"] and "2027 길일 달력 보기" in d["calBtn"]
                and d["support"] and d["support"]["href"] == DONATE_URL and "복채 1,000원" in d["support"]["text"],
                (d["outVis"], d["previews"], d["calBtn"], d["support"]))
        check_b("390: 배너가 #viewNewyear 안 맨 마지막(#nyBottomCta 다음) · 보임",
                d["inView"] and d["afterCta"] and d["lastSection"] and d["bVis"], (d["inView"], d["afterCta"], d["lastSection"], d["bVis"]))
        check_b("390: 배너 카드 354px(화면 − 좌우 18px) · 가로 넘침 0 · 콘솔 오류 0",
                d["bRect"] and d["bRect"]["x"] == 18 and d["bRect"]["w"] == 354 and d["bRect"]["right"] <= d["cw"]
                and d["sw"] <= d["cw"] and not d["overflow"], (d["bRect"], d["sw"], d["cw"], d["overflow"]))
        check_b("390: 표지 견본 이미지 실제 로드(webp 360×509 · 화면 96px 안팎)",
                d["img"] and d["img"]["src"] == "assets/premium-2027-cover.webp" and d["img"]["complete"]
                and d["img"]["nw"] == 360 and d["img"]["nh"] == 509 and 88 <= d["img"]["w"] <= 104
                and 120 <= d["img"]["h"] <= 142, d["img"])
        check_b("390: 제목 문구 그대로 · 잘림 없음", d["title"] == TITLE and d["titleVis"] and not d["titleClipped"], (d["title"], d["titleRect"]))
        check_b("390: 정가 29,000원 취소선(line-through) · 14,900원 · 49% · 배지 오픈 특가 49%",
                d["was"] == "정가 29,000원" and "line-through" in d["wasDeco"] and d["sale"] == "14,900원"
                and d["off"] == "49%" and d["badge"] == "오픈 특가 49%", (d["was"], d["wasDeco"], d["sale"], d["off"], d["badge"]))
        check_b("390: 메인 버튼 uM1gion · 새 탭 · noopener noreferrer · 높이 ≥ 48px",
                d["buy"] and d["buy"]["href"] == MAIN_URL and d["buy"]["target"] == "_blank"
                and d["buy"]["rel"] == "noopener noreferrer" and d["buy"]["vis"] and d["buy"]["h"] >= 48
                and "2027 1:1 맞춤 신년 리포트 받기" in d["buy"]["text"]
                and 300 <= d["buy"]["w"] <= 330, d["buy"])
        check_b("390: 보조 링크 1dNVWdD · 재회·인연·궁합 1:1 심화 리포트 29,000원 · 새 탭 · 메인 버튼 아래",
                d["sub"] and d["sub"]["href"] == SUB_URL and d["sub"]["target"] == "_blank"
                and d["sub"]["rel"] == "noopener noreferrer" and d["sub"]["vis"]
                and "재회·인연·궁합 1:1 심화 리포트" in d["sub"]["text"] and "29,000원" in d["sub"]["text"]
                and d["order"] is True, d["sub"])
        check_b("390: 안내 줄(3시간 이내 이메일 · 심야 22~08시 다음 날 오전 11시 · 제작 착수 전 100% 환불) · 칩 3개",
                "3시간 이내 이메일 발송" in d["note"] and "심야 22~08시는 다음 날 오전 11시까지" in d["note"]
                and "제작 착수 전 100% 환불" in d["note"] and len(d["chips"]) == 3, (d["note"], d["chips"]))

        if shots:
            page.locator("#nyPremBanner").scroll_into_view_if_needed(); page.wait_for_timeout(300)
            # 길일 달력 CTA 아래쪽 + 배너 + 푸터가 함께 보이는 뷰포트
            page.evaluate("() => { const b = document.getElementById('nyPremBanner'); window.scrollTo(0, window.pageYOffset + b.getBoundingClientRect().top - 140); }")
            page.wait_for_timeout(300)
            page.screenshot(path=os.path.join(shots, "mobile_390_banner_viewport.png"))
            page.locator("#nyPremBanner").screenshot(path=os.path.join(shots, "mobile_390_banner_card.png"))
        if args.mobile_shot:
            page.locator("#nyPremBanner").scroll_into_view_if_needed(); page.wait_for_timeout(300)
            os.makedirs(os.path.dirname(args.mobile_shot), exist_ok=True)
            page.locator("#nyPremBanner").screenshot(path=args.mobile_shot)
            check_b(f"모바일 배너 캡처 저장: {args.mobile_shot}", os.path.exists(args.mobile_shot), "")

        # 클릭 → 새 탭(메인) · 새 탭(보조) · 클릭 수
        page.locator("#nyPremBanner").scroll_into_view_if_needed(); page.wait_for_timeout(200)
        with ctx.expect_page(timeout=6000) as pi:
            page.locator("#nyPremBuy").click()
        pop = pi.value
        try:
            pop.wait_for_load_state("load", timeout=6000)
        except Exception:  # noqa: BLE001
            pass
        pop_url = pop.url
        pop_opener = pop.evaluate("() => window.opener === null")
        pop.close()
        check_b("메인 버튼 클릭 → 새 탭 litt.ly/sadtree/sale/uM1gion · window.opener 없음(noopener)",
                pop_url == MAIN_URL and pop_opener, (pop_url, pop_opener))
        with ctx.expect_page(timeout=6000) as pi2:
            page.locator("#nyPremGunghap").click()
        pop2 = pi2.value
        try:
            pop2.wait_for_load_state("load", timeout=6000)
        except Exception:  # noqa: BLE001
            pass
        sub_url2 = pop2.url
        pop2.close()
        check_b("보조 링크 클릭 → 새 탭 litt.ly/sadtree/sale/1dNVWdD", sub_url2 == SUB_URL, sub_url2)
        m = page.evaluate("() => { try { return JSON.parse(localStorage.getItem('sadtree_ny2027_metrics') || '{}'); } catch (e) { return {}; } }")
        check_b("클릭 지표 premium_click 2회 · 2027 화면 유지(새 탭으로 열려 페이지 안 바뀜)",
                m.get("premium_click") == 2 and page.evaluate("() => !document.getElementById('viewNewyear').hidden") is True, m)
        ctx.close()

        # ==================================================================
        print("--- 3-B. 작은 폰 360×740 · 태블릿 768×1024 · 와이드 1024×768 · 폴드 840×900 ---")
        # ==================================================================
        for (w, h, tag) in ((360, 740, "360x740"), (768, 1024, "768x1024"), (1024, 768, "1024x768"), (840, 900, "840x900")):
            ctx = new_ctx(browser, w, h, seed=SEED_1967)
            page = ctx.new_page(); attach(page)
            page.goto(base + "/?mode=2027", wait_until="load"); page.wait_for_timeout(1300)
            d = page.evaluate(PAGE_INFO)
            wide = w >= 620
            exp_img_w = 128 if wide else 96
            exp_card_w = min(880, w - (64 if wide else 36))
            check_b(f"{tag}: 배너 보임 · 맨 아래 · 가로 넘침 0 · 카드가 화면 안(좌우 여백)",
                    d["inView"] and d["afterCta"] and d["lastSection"] and d["bVis"]
                    and d["sw"] <= d["cw"] and not d["overflow"]
                    and d["bRect"]["x"] >= 0 and d["bRect"]["right"] <= d["cw"]
                    and abs(d["bRect"]["w"] - exp_card_w) <= 1,
                    (d["bRect"], d["sw"], d["cw"], d["overflow"], exp_card_w))
            check_b(f"{tag}: 표지 {exp_img_w}px · 제목 한/두 줄 안 잘림 · 가격·링크 그대로",
                    d["img"] and d["img"]["nw"] == 360 and abs(d["img"]["w"] - exp_img_w) <= 1
                    and d["title"] == TITLE and not d["titleClipped"]
                    and d["sale"] == "14,900원" and d["off"] == "49%"
                    and d["buy"]["href"] == MAIN_URL and d["sub"]["href"] == SUB_URL
                    and d["buy"]["vis"] and d["sub"]["vis"], (d["img"], d["titleRect"], d["titleClipped"]))
            if shots and w in (768, 1024, 840):
                page.locator("#nyPremBanner").scroll_into_view_if_needed(); page.wait_for_timeout(300)
                page.evaluate("() => { const b = document.getElementById('nyPremBanner'); window.scrollTo(0, window.pageYOffset + b.getBoundingClientRect().top - 90); }")
                page.wait_for_timeout(300)
                page.screenshot(path=os.path.join(shots, f"wide_{tag}_banner_viewport.png"))
                page.locator("#nyPremBanner").screenshot(path=os.path.join(shots, f"wide_{tag}_banner_card.png"))
            ctx.close()

        # ==================================================================
        print("--- 3-C. 다크 모드 · 생년월일 없는 첫 방문 ---")
        # ==================================================================
        ctx = new_ctx(browser, 390, 844, seed=SEED_1967, dark=True)
        page = ctx.new_page(); attach(page)
        page.goto(base + "/?mode=2027", wait_until="load"); page.wait_for_timeout(1300)
        dd = page.evaluate(PAGE_INFO)
        check_b("다크 모드 390: 배너 보임 · 넘침 0 · 글자색 밝음(먹빛 카드 그대로)",
                dd["bVis"] and dd["sw"] <= dd["cw"] and not dd["overflow"] and dd["sale"] == "14,900원"
                and dd["bColor"] not in ("rgb(37, 31, 24)",), (dd["bColor"], dd["overflow"]))
        if shots:
            page.locator("#nyPremBanner").scroll_into_view_if_needed(); page.wait_for_timeout(300)
            page.locator("#nyPremBanner").screenshot(path=os.path.join(shots, "mobile_390_banner_dark.png"))
        ctx.close()

        ctx = new_ctx(browser, 390, 844, seed=None)
        page = ctx.new_page(); attach(page)
        page.goto(base + "/?mode=2027", wait_until="load"); page.wait_for_timeout(1300)
        dn = page.evaluate(PAGE_INFO)
        check_b("생년월일 없는 첫 방문: 2027 입력 폼 + 배너 그대로 보임 · 넘침 0 · 링크 그대로",
                dn["formVis"] and dn["bVis"] and dn["inView"] and dn["lastSection"] and dn["sw"] <= dn["cw"]
                and not dn["overflow"] and dn["buy"]["href"] == MAIN_URL and dn["sub"]["href"] == SUB_URL,
                (dn["formVis"], dn["bVis"], dn["overflow"]))
        if shots:
            page.locator("#nyPremBanner").scroll_into_view_if_needed(); page.wait_for_timeout(300)
            page.screenshot(path=os.path.join(shots, "mobile_390_first_visit_banner_viewport.png"))
        ctx.close()

        real_console = [e for e in console_errors if "favicon" not in e and "503" not in e and "litt.ly" not in e]
        check_b("콘솔 오류(console.error) 0건", len(real_console) == 0, real_console[:3])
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
