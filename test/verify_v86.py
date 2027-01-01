#!/usr/bin/env python3
"""v86 검증 — 태블릿 가로 타로 카드판(4장×3줄)이 카톡 배너·면책 문구 위로 겹치던 문제 수정.

정적:
  sw.js · index.html · saju.html — v86 버전 표기 · README v86 절
  index.html — @media (min-width:760px) 의 `.fan` 에 height:244px 없음 · max-width:520px 유지
               기본 `.fan` 은 4장×3줄 그리드 그대로 · `.fan-card` aspect-ratio:1050 / 1807 그대로
               v85 글꼴(cardFontsThen · CARD_FONT_SERIF · CARD_FONT_SANS) · 탭 구조(itab*) 그대로
브라우저(stub API, Chromium):
  겹침(before→after의 after) — 1024×600 · 1180×700 · 1280×800 · 1440×900 · 768×1024 · 390×740 · 390×844 · 375×740
    카드 12장 · 그리드 상자 안에 카드 전부 · 카드끼리 겹침 0 · 카드↔카톡 배너/면책/푸터 겹침 0px
    `.fan` 내용 높이 = 상자 높이 · 가로 넘침 0 · 배너·면책은 카드 아래에서 시작
  뽑기·결과 — 1024×600 · 1280×800 · 390×844
    카드 1·2·3장 뽑기(뒤집힘) 동안 카드끼리/안내문/배너 겹침 0 · 뽑힌 카드가 그리드 위로 조금 솟는 것 외 이탈 0
    결과 화면 — 뽑기 판 숨김 · 결과 카드 3장 · 결과 안 가로 넘침 0 · 카드끼리 겹침 0 · 고정 상단바 겹침 0

실행:
    python3 test/verify_v86.py [--shots /workspace/downloads/saju-v86-verify]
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
# 0. 정적 확인
# ---------------------------------------------------------------------------
sw = (ROOT / "sw.js").read_text(encoding="utf-8")
idx = (ROOT / "index.html").read_text(encoding="utf-8")
saju_html = (ROOT / "saju.html").read_text(encoding="utf-8")
readme = (ROOT / "README.md").read_text(encoding="utf-8")

print("--- 0. 버전 표기 (v86) ---")
check("sw.js CACHE_NAME = 'saju-web-v96.1'", "const CACHE_NAME = 'saju-web-v96.1';" in sw, sw[:120])
check("sw.js 예전 이름(saju-web-v85) 없음", "saju-web-v85" not in sw, "")
check("index.html 푸터에 v96.1 표기", re.search(r"site-foot.*?v96\.1", idx) is not None, "")
check("saju.html 푸터에 v96.1 표기", re.search(r'<footer class="footer">.*?v96\.1', saju_html, re.S) is not None, "")
check("README v86 절 추가", "v86 — 태블릿 가로 타로 카드판 겹침 수정" in readme and "saju-web-v94" in readme, "")

print("--- A. 정적 — .fan 고정 높이 제거와 그리드 유지 ---")
check("index.html: 문제였던 `.fan{max-width:520px;height:244px}` 없음", ".fan{max-width:520px;height:244px}" not in idx, "")
m_wide = re.search(r"@media \(min-width:760px\)\{(.*?)\n  \}\n  @media", idx, re.S)
wide_block = m_wide.group(1) if m_wide else ""
check("index.html: @media (min-width:760px) 블록 찾음", bool(wide_block), "")
m_fan_wide = re.search(r"\.fan\{([^}]*)\}", wide_block)
fan_wide_body = m_fan_wide.group(1) if m_fan_wide else ""
check("760px 이상 `.fan` 에 height 없음", bool(m_fan_wide) and "height" not in fan_wide_body, fan_wide_body)
check("760px 이상 `.fan` max-width:520px 유지", "max-width:520px" in fan_wide_body, fan_wide_body)

m_fan_base = re.search(r"\n  \.fan\{\n(.*?)\n  \}", idx, re.S)
fan_base = m_fan_base.group(1) if m_fan_base else ""
check("기본 `.fan`: 4장×3줄 그리드 유지",
      "display:grid" in fan_base and "grid-template-columns:repeat(4,minmax(0,1fr))" in fan_base
      and "max-width:420px" in fan_base and "height" not in fan_base, fan_base.replace("\n", " ")[:160])
check(".fan-card aspect-ratio:1050 / 1807 유지", "aspect-ratio:1050 / 1807" in idx, "")
check("카드판 마크업 유지(#fan · #pickGuide · #autoDrawBtn)", all(s in idx for s in ['id="fan"', 'id="pickGuide"', 'id="autoDrawBtn"']), "")

print("--- B. 정적 — 건드리면 안 되는 것 그대로 ---")
check("v85 cardFontsThen 유지", "function cardFontsThen(" in idx and "window.__v85FontAudit = audit;" in idx, "")
check("v85 Canvas 글꼴 상수 유지",
      'var CARD_FONT_SERIF = "\\"Hahmlet\\", Georgia, serif";' in idx and "CARD_FONT_SANS" in idx
      and "Noto Sans KR" in idx, "")
check("탭 구조 유지(itabSaju · itabTarot · itabAll · tarotPanel · allPanel)",
      all(s in idx for s in ['id="itabSaju"', 'id="itabTarot"', 'id="itabAll"', 'id="tarotPanel"', 'id="allPanel"']), "")
check("saju.html 은 버전 표기 외 그대로(geometry.js·manseryeok 연결 없음)", "site-ver" in saju_html and "manseryeok.js" not in saju_html, "")

# ---------------------------------------------------------------------------
# 1. 브라우저 검증
# ---------------------------------------------------------------------------
try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover
    print("playwright 가 필요합니다:  pip install playwright")
    sys.exit(1)

LONG = "지금 하는 일을 사주로 짚어 달라는 물음이에요. " * 7


class LocalHandler(http.server.SimpleHTTPRequestHandler):
    def do_POST(self):  # noqa: N802
        n = int(self.headers.get("Content-Length") or 0)
        if n:
            self.rfile.read(n)
        secs = [{"key": "mirror", "title": "타로 풀이", "paras": [LONG] * 3, "body": "\n\n".join([LONG] * 3)}]
        out = {"source": "gemini", "mode": "tarot", "model": "stub", "sections": secs, "months": [],
               "headline": "방향은 지키되 조건을 확인하세요."}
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
        if path == "/":
            self.path = "/index.html" + (("?" + q) if q else "")
        super().do_GET()

    def log_message(self, *args):
        pass


GEOM = r"""() => {
  const R = el => { if(!el) return null; const r = el.getBoundingClientRect(); return {t:r.top,b:r.bottom,l:r.left,r:r.right,w:r.width,h:r.height}; };
  const ov = (a,b) => a&&b ? Math.max(0, Math.min(a.b,b.b) - Math.max(a.t,b.t)) : 0;
  const ovx = (a,b) => a&&b ? Math.max(0, Math.min(a.r,b.r) - Math.max(a.l,b.l)) : 0;
  const hits = (a,b) => (ov(a,b) > 0.5 && ovx(a,b) > 0.5);
  const fan = document.getElementById('fan');
  const cards = [...document.querySelectorAll('#fan .fan-card')];
  const cs = cards.map(R);
  const pg = R(document.getElementById('pickGuide'));
  const bannerEl = document.querySelector('.kakao-banner');
  const footEl = document.querySelector('.foot-note');
  const siteEl = document.querySelector('.site-foot');
  const banner = R(bannerEl), foot = R(footEl), site = R(siteEl);
  const fr = R(fan);
  let pairOv = 0, cardBanner = 0, cardFoot = 0, cardSite = 0, cardGuide = 0, outOfFan = 0, lifted = 0;
  for (let i=0;i<cs.length;i++){
    const c = cs[i];
    if (hits(c, banner)) cardBanner++;
    if (hits(c, foot)) cardFoot++;
    if (hits(c, site)) cardSite++;
    if (hits(c, pg)) cardGuide++;
    const isPicked = cards[i].classList.contains('picked');
    if (c.b > fr.b + 0.5) outOfFan++;
    if (c.t < fr.t - 0.5) { if (isPicked && fr.t - c.t <= 12) lifted++; else outOfFan++; }
    for (let j=i+1;j<cs.length;j++) if (hits(c, cs[j])) pairOv++;
  }
  return {
    n: cards.length,
    fan: fr, fanScrollH: fan.scrollHeight, fanClientH: fan.clientHeight,
    fanClientW: fan.clientWidth, fanScrollW: fan.scrollWidth,
    picked: cards.filter(c=>c.classList.contains('picked')).length,
    flipped: cards.filter(c=>c.classList.contains('is-flipped')).length,
    dim: cards.filter(c=>c.classList.contains('dim')).length,
    frontLoaded: cards.filter(c=>c.classList.contains('picked')).every(c => { const im = c.querySelector('.fan-art'); return im && im.complete && im.naturalWidth > 0; }),
    banner, foot, site, pickGuide: pg,
    cardMaxBottom: Math.max(...cs.map(c=>c.b)), cardMinTop: Math.min(...cs.map(c=>c.t)),
    cardMinLeft: Math.min(...cs.map(c=>c.l)), cardMaxRight: Math.max(...cs.map(c=>c.r)),
    rowTops: [...new Set(cs.map(c => Math.round(c.t / 10)))].length,
    pairOv, cardBanner, cardFoot, cardSite, cardGuide, outOfFan, lifted,
    sw: document.documentElement.scrollWidth, iw: innerWidth,
    spreadHidden: document.getElementById('spreadArea').hidden,
    resultHidden: document.getElementById('result').hidden,
  };
}"""

RESULT = r"""() => {
  const R = el => { if(!el) return null; const r = el.getBoundingClientRect(); return {t:r.top,b:r.bottom,l:r.left,r:r.right,w:r.width,h:r.height}; };
  const ov = (a,b) => a&&b ? Math.max(0, Math.min(a.b,b.b) - Math.max(a.t,b.t)) : 0;
  const ovx = (a,b) => a&&b ? Math.max(0, Math.min(a.r,b.r) - Math.max(a.l,b.l)) : 0;
  const res = document.getElementById('result');
  const top = R(document.querySelector('.inner-top'));
  const grids = [...res.querySelectorAll('.cards-grid')].map(R);
  const cards = [...res.querySelectorAll('.cards-grid .card')].map(R);
  let pairOv = 0;
  for (let i=0;i<cards.length;i++) for (let j=i+1;j<cards.length;j++) if (ov(cards[i],cards[j]) > 0.5 && ovx(cards[i],cards[j]) > 0.5) pairOv++;
  const barHits = cards.filter(c => ov(c, top) > 0.5 && ovx(c, top) > 0.5).length;
  const offscreen = [];
  for (const e of res.querySelectorAll('*')) {
    const r = e.getBoundingClientRect();
    if (r.width > 0 && (r.right > innerWidth + 1 || r.left < -1)) offscreen.push((e.className || e.tagName) + ' ' + Math.round(r.left) + '..' + Math.round(r.right));
  }
  const blocks = [...res.querySelectorAll('.flow, .combined, .tr-ai, .draw, .letter')].map(R).filter(Boolean);
  let blockOv = 0;
  for (let i=0;i<blocks.length;i++) for (let j=i+1;j<blocks.length;j++) if (ov(blocks[i],blocks[j]) > 0.5 && ovx(blocks[i],blocks[j]) > 0.5) blockOv++;
  return { spreadHidden: document.getElementById('spreadArea').hidden, resultHidden: res.hidden,
    cardCount: cards.length, grids: grids.length, pairOv, barHits, offscreen: offscreen.slice(0, 6), blockOv,
    cardMinLeft: cards.length ? Math.min(...cards.map(c=>c.l)) : null,
    cardMaxRight: cards.length ? Math.max(...cards.map(c=>c.r)) : null,
    sw: document.documentElement.scrollWidth, iw: innerWidth };
}"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", default=os.environ.get("V86_SHOTS", ""))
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

    def attach(page):
        page.on("console", lambda m: console_errors.append(m.text[:300]) if m.type == "error" else None)
        page.on("pageerror", lambda e: page_errors.append(str(e)[:300]))

    WIDE = [(1024, 600), (1180, 700), (1280, 800), (1440, 900), (768, 1024)]
    MOBILE = [(390, 740), (390, 844), (375, 740)]

    with sync_playwright() as pw:
        launch_kw = {"args": ["--no-sandbox", "--disable-gpu", "--hide-scrollbars"]}
        if chrome:
            launch_kw["executable_path"] = chrome
        browser = pw.chromium.launch(**launch_kw)

        # ------------------------------------------------------------------
        print("--- C. 카드판 ↔ 배너·면책 겹침 0px (전체 뷰포트) ---")
        for w, h in WIDE + MOBILE:
            ctx = browser.new_context(viewport={"width": w, "height": h}, locale="ko-KR", timezone_id="Asia/Seoul")
            page = ctx.new_page()
            attach(page)
            page.goto(base + "/?tab=tarot", wait_until="load")
            page.wait_for_timeout(400)
            page.click("#shuffleBtn")
            page.wait_for_selector("#fan .fan-card", timeout=8000)
            page.wait_for_timeout(250)
            g = page.evaluate(GEOM)
            tag = f"{w}×{h}"
            check_b(f"{tag}: 카드 12장", g["n"] == 12, g["n"])
            check_b(f"{tag}: .fan 내용 높이 = 상자 높이(넘침 0)", g["fanScrollH"] - g["fanClientH"] == 0,
                    f"scrollH={g['fanScrollH']} clientH={g['fanClientH']}")
            check_b(f"{tag}: 카드 전부 그리드 상자 안(outOfFan=0)", g["outOfFan"] == 0, g["outOfFan"])
            check_b(f"{tag}: 카드끼리 겹침 0", g["pairOv"] == 0, g["pairOv"])
            check_b(f"{tag}: 카드↔카톡 배너 겹침 0px", g["cardBanner"] == 0, g["cardBanner"])
            check_b(f"{tag}: 카드↔면책 문구 겹침 0px", g["cardFoot"] == 0, g["cardFoot"])
            check_b(f"{tag}: 카드↔푸터 겹침 0px", g["cardSite"] == 0, g["cardSite"])
            check_b(f"{tag}: 배너·면책은 카드 아래에서 시작",
                    g["banner"]["t"] >= g["cardMaxBottom"] and g["foot"]["t"] >= g["cardMaxBottom"] and g["banner"]["h"] > 0 and g["foot"]["h"] > 0,
                    f"cardBottom={g['cardMaxBottom']:.0f} bannerTop={g['banner']['t']:.0f} footTop={g['foot']['t']:.0f}")
            check_b(f"{tag}: 가로 넘침 0", g["sw"] <= g["iw"], f"sw={g['sw']} iw={g['iw']}")
            check_b(f"{tag}: 4장씩 한 줄(3줄)", g["rowTops"] == 3, g["rowTops"])
            if w >= 760:
                check_b(f"{tag}: 넓은 화면 .fan 자연 높이(662±2px · 고정 244px 아님)", abs(g["fan"]["h"] - 662) <= 2, round(g["fan"]["h"]))
            else:
                expect_h = 448 if w >= 390 else 428   # 390px 448 · 375px 428 (v85 그대로)
                check_b(f"{tag}: 모바일 .fan 높이 그대로({expect_h}±2px)", abs(g["fan"]["h"] - expect_h) <= 2, round(g["fan"]["h"]))
            shot(page, f"v86_pick_{w}x{h}.png")
            ctx.close()

        # ------------------------------------------------------------------
        print("--- D. 카드 1·2·3장 뽑기 → 결과 화면 겹침·잘림 0 ---")
        for w, h in ((1024, 600), (1280, 800), (390, 844)):
            tag = f"{w}×{h}"
            ctx = browser.new_context(viewport={"width": w, "height": h}, locale="ko-KR", timezone_id="Asia/Seoul")
            page = ctx.new_page()
            attach(page)
            page.goto(base + "/?tab=tarot", wait_until="load")
            page.wait_for_timeout(400)
            page.click("#shuffleBtn")
            page.wait_for_selector("#fan .fan-card", timeout=8000)
            page.wait_for_timeout(250)
            for i in range(3):
                page.evaluate(f"document.querySelector('#fan .fan-card[data-i=\"{i}\"]').click()")
                page.wait_for_timeout(950)
                g = page.evaluate(GEOM)
                expect_dim = 0 if i < 2 else 12 - i - 1   # dim 은 3장을 다 뽑은 뒤 나머지 카드에만 칠해진다
                check_b(f"{tag}: 카드 {i + 1}장 뽑음(picked={i + 1} · is-flipped={i + 1} · dim={expect_dim})",
                        g["picked"] == i + 1 and g["flipped"] == i + 1 and g["dim"] == expect_dim,
                        f"picked={g['picked']} flipped={g['flipped']} dim={g['dim']}")
                check_b(f"{tag}: {i + 1}장 뽑은 뒤 카드끼리 겹침 0", g["pairOv"] == 0, g["pairOv"])
                check_b(f"{tag}: {i + 1}장 뽑은 뒤 카드↔안내문·배너·면책 겹침 0",
                        g["cardGuide"] == 0 and g["cardBanner"] == 0 and g["cardFoot"] == 0,
                        f"guide={g['cardGuide']} banner={g['cardBanner']} foot={g['cardFoot']}")
                check_b(f"{tag}: {i + 1}장 뽑은 뒤 뽑힌 카드만 위로 솟음(나머지 상자 이탈 0)",
                        g["outOfFan"] == 0 and g["lifted"] == i + 1, f"out={g['outOfFan']} lifted={g['lifted']}")
                check_b(f"{tag}: {i + 1}장 뒤집힌 앞면 그림 로드", g["frontLoaded"], "")
                check_b(f"{tag}: {i + 1}장 뽑은 뒤 가로 넘침 0", g["sw"] <= g["iw"], f"sw={g['sw']}")
                if i == 0:
                    shot(page, f"v86_picked1_{w}x{h}.png")
                if i == 2:
                    shot(page, f"v86_picked3_{w}x{h}.png")
            page.wait_for_selector("#result:not([hidden])", timeout=8000)
            page.wait_for_timeout(1500)
            rs = page.evaluate(RESULT)
            check_b(f"{tag}: 결과 화면에서 카드판 숨김", rs["spreadHidden"] is True, rs["spreadHidden"])
            check_b(f"{tag}: 결과 카드 3장 렌더", rs["resultHidden"] is False and rs["cardCount"] == 3, rs["cardCount"])
            check_b(f"{tag}: 결과 카드끼리 겹침 0", rs["pairOv"] == 0, rs["pairOv"])
            check_b(f"{tag}: 결과 카드↔고정 상단바 겹침 0", rs["barHits"] == 0, rs["barHits"])
            check_b(f"{tag}: 결과 블록끼리 겹침 0", rs["blockOv"] == 0, rs["blockOv"])
            check_b(f"{tag}: 결과 안 가로 넘침·잘림 0", len(rs["offscreen"]) == 0 and rs["sw"] <= rs["iw"],
                    f"offscreen={rs['offscreen']} sw={rs['sw']}")
            check_b(f"{tag}: 결과 카드가 화면 안", rs["cardMinLeft"] is not None and rs["cardMinLeft"] >= 0 and rs["cardMaxRight"] <= rs["iw"],
                    f"{rs['cardMinLeft']}..{rs['cardMaxRight']}")
            shot(page, f"v86_result_{w}x{h}.png")
            ctx.close()

        check_b("콘솔 오류 0", not console_errors, console_errors[:3])
        check_b("페이지 오류 0", not page_errors, page_errors[:3])
        browser.close()

    print()
    print(f"통과 {passed} · 실패 {len(failures)}")
    if failures:
        print("실패 목록:")
        for f in failures:
            print("  -", f)
        sys.exit(1)
    print("v86 검증 전부 통과")


if __name__ == "__main__":
    main()
