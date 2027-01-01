#!/usr/bin/env python3
"""v80 검증 — 최소·정밀 패치 2건 + 1줄 추가.

1. 초기 진입 깜빡임(FOUC) 0ms — <head> 동기 스크립트가 html[data-init-view] 를 먼저 박고,
   CSS 가 첫 페인트부터 맞는 화면(gate|saju|tarot|all|calendar)만 보여 준다.
   showView() 가 화면을 다 맞춘 뒤 이 속성을 지운다.
2. 타로 보기 결과 화면 ‘한 줄 결론’ 박스가 고정 상단바(.inner-top)에 가리는 겹침 수정 —
   scrollToResult() 가 바 높이 + 10px 만큼 비켜서 스크롤.
3. (추가) 사주 보기 버튼(#sajuSave) 삭제 — 자동 갱신과 중복 · .saju-actions 숨김 · null-safe.

실행:
    python3 test/verify_v80.py
    python3 test/verify_v80.py --shots /workspace/tmpwork/v80/shots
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
calls: list[dict] = []


def check(name, ok, detail=""):
    global passed
    if ok:
        passed += 1
    else:
        failures.append(f"{name}{' — ' + str(detail) if detail else ''}")
        print(f"  ✗ {name}" + (f" — {detail}" if detail else ""))


# ---------------------------------------------------------------------------
# 1. 정적 확인
# ---------------------------------------------------------------------------
sw = (ROOT / "sw.js").read_text(encoding="utf-8")
idx = (ROOT / "index.html").read_text(encoding="utf-8")
saju_html = (ROOT / "saju.html").read_text(encoding="utf-8")

check("sw.js CACHE_NAME = 'saju-web-v96.1'", "const CACHE_NAME = 'saju-web-v96.1';" in sw, sw[:120])
check("sw.js 예전 이름(saju-web-v79·v80·v81) 없음", "saju-web-v79" not in sw and "saju-web-v80" not in sw and "saju-web-v81" not in sw, "")
check("index.html 푸터에 v96.1 표기", re.search(r"site-foot.*?v96\.1", idx) is not None, "")
check("saju.html 푸터에 v96.1 표기", re.search(r'<footer class="footer">.*?v96\.1', saju_html, re.S) is not None, "")

# 1) FOUC — 첫 페인트 상태
check("기본 hidden: viewGate · viewRead · tarotPanel · resultZone",
      '<section class="view" id="viewGate" hidden>' in idx
      and '<section class="view" id="viewRead" hidden>' in idx
      and '<section class="inner-panel" id="tarotPanel" hidden>' in idx
      and '<div id="resultZone" hidden>' in idx, "")
head_end = idx.find("</head>")
head_html = idx[:head_end]
m = re.search(r"<script>(?:(?!</script>).)*data-init-view(?:(?!</script>).)*</script>", head_html, re.S)
check("<head> 동기 스크립트가 data-init-view 를 박는다", m is not None and "setAttribute(\"data-init-view\"" in m.group(0), "")
check("data-init-view 규칙: routeOnLoad 와 같은 갈래(gate|saju|tarot|all|newyear|calendar)",
      all(x in head_html for x in ['v = "calendar"', 'v = "newyear"', 'v = "saju"', 'v = "all"', 'v = "tarot"', 'v = "gate"',
                                   'tab === "calendar"', 'tab === "newyear"', 'mode === "2027"', 'h === "#2027"', 'get("ny") === "1"',
                                   'get("preset") || sp.get("year")']), "")
check("data-init-view CSS 6화면 규칙", all(x in idx for x in [
    'html[data-init-view] #viewGate',
    'html[data-init-view] #viewNewyear',
    'html[data-init-view="gate"] #viewGate{display:block !important}',
    'html[data-init-view="newyear"] #viewNewyear{display:block !important}',
    'html[data-init-view="calendar"] #viewCalendar{display:block !important}',
    'html[data-init-view="saju"] #viewRead',
    'html[data-init-view="saju"] #innerBar',
    'html[data-init-view="saju"] #sajuPanel{display:block !important}',
    'html[data-init-view="tarot"] #tarotPanel{display:block !important}',
    'html[data-init-view="all"] #allPanel{display:block !important}']), "")
check("대문 첫 페인트 body.is-gate 조기 부착", 'data-init-view") === "gate") document.body.className += " is-gate"' in idx, "")
sv_s = idx.find("function showView(v){")
sv_e = idx.find("/* v78 — 첫 주소에 따라 화면 결정", sv_s)
sv_body = idx[sv_s:sv_e]
check("showView 끝에서 data-init-view 제거(removeAttribute)", 'removeAttribute("data-init-view")' in sv_body, "")

# 2) 겹침 — scrollToResult 오프셋
sr_s = idx.find("function scrollToResult(){")
sr_e = idx.find("function stickyTopOffset(", sr_s)
sr_body = idx[sr_s:sr_e]
check("scrollToResult: 탭별 결과에서 stickyTopOffset(바 높이+10) 만큼 비켜 스크롤",
      "stickyTopOffset()" in sr_body and "result.getBoundingClientRect().top" in sr_body, "")
check("scrollToResult: resultTopNav 보일 때는 예전처럼 그 줄 맨 위로", "nav.getBoundingClientRect().top" in sr_body, "")
sto_s = idx.find("function stickyTopOffset(extra){")
sto_e = idx.find("/* ---------- 부적 카드", sto_s)
check("stickyTopOffset: 결과 탭에서는 innerBar 높이 + 10",
      "innerBar && !innerBar.hidden" in idx[sto_s:sto_e] and "return h + 10 + (extra || 0);" in idx[sto_s:sto_e], "")

# 3) 사주 보기 버튼 삭제
check("#sajuSave 버튼 삭제", 'id="sajuSave"' not in idx, "")
check(".saju-actions 숨김(빈 줄 없음) · #sajuClear 는 남아 있음",
      '<div class="saju-actions" hidden>' in idx and 'id="sajuClear"' in idx, "")
check("sajuSave JS 참조 null-safe (if(sajuSave) … addEventListener)", "if(sajuSave) sajuSave.addEventListener(\"click\", onSajuSave);" in idx, "")
check("자동 갱신 onBirthFieldChange 는 그대로", "function onBirthFieldChange()" in idx and "try{ onSajuSave(); }catch(e){}" in idx, "")

# ---------------------------------------------------------------------------
# 2. 브라우저 검증
# ---------------------------------------------------------------------------
try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover
    print("playwright 가 필요합니다:  pip install playwright")
    sys.exit(1)

LONG = "지금 하는 일을 사주로 짚어 달라는 물음이에요. " * 7
SEC_TITLE = {"mirror": "타로 풀이", "weather": "사주 풀이", "step": "타로·사주 통합 풀이"}
HEADLINE = "방향은 지키되 조건을 확인하고 천천히 움직이셔야 합니다. 지금 흐름은 나쁘지 않으니 서두르지 마세요."


class LocalHandler(http.server.SimpleHTTPRequestHandler):
    def do_POST(self):  # noqa: N802
        n = int(self.headers.get("Content-Length") or 0)
        try:
            body = json.loads(self.rfile.read(n).decode("utf-8") or "{}")
        except Exception:
            body = {}
        calls.append(body)
        stages = body.get("stages") or ["mirror", "weather", "step"]
        detail = body.get("detail") or ""
        paras = [LONG] * (4 if detail else 3)
        secs = [{"key": st, "title": SEC_TITLE.get(st, st), "paras": paras, "body": "\n\n".join(paras)} for st in stages]
        out = {"source": "gemini", "mode": body.get("mode") or "tarot", "model": "stub", "sections": secs, "months": []}
        if "mirror" in stages:
            out["headline"] = HEADLINE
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


SEED_1967 = {
    "tarot_birth_profile": json.dumps({"y": 1967, "m": 3, "d": 8, "h": 11, "cal": "solar", "g": "male"}),
    "saju_profile_v1": json.dumps({"v": 1, "y": 1967, "m": 3, "d": 8, "hh": 11, "mm": None, "g": "male",
                                   "cal": "solar", "leap": False, "jasi": "josi", "name": "성민"}),
}

STATE_JS = """() => {
  const vis = id => { const e = document.getElementById(id); if(!e) return null;
    return !!(e.offsetParent !== null || (getComputedStyle(e).position === 'fixed' && e.getClientRects().length)); };
  const disp = id => { const e = document.getElementById(id); return e ? getComputedStyle(e).display : null; };
  return { attr: document.documentElement.getAttribute('data-init-view'),
    gate: vis('viewGate'), read: vis('viewRead'), cal: vis('viewCalendar'), ny: vis('viewNewyear'),
    sajuP: vis('sajuPanel'), tarotP: vis('tarotPanel'), allP: vis('allPanel'),
    bar: vis('innerBar'), mast: (() => { const m = document.querySelector('.masthead'); return m ? getComputedStyle(m).display : null; })(), isGate: document.body.classList.contains('is-gate'),
    hScroll: document.documentElement.scrollWidth - document.documentElement.clientWidth };
}"""

OVERLAP_JS = """() => {
  const bar = document.getElementById('innerBar'), v = document.getElementById('verdictCard'), r = document.getElementById('result');
  if(!v) return { none: true };
  const br = bar.getBoundingClientRect(), vr = v.getBoundingClientRect(), rr = r.getBoundingClientRect();
  return { scrollY: Math.round(scrollY), barTop: Math.round(br.top), barBottom: Math.round(br.bottom), barH: Math.round(br.height),
    verdictTop: Math.round(vr.top), verdictBottom: Math.round(vr.bottom), vh: innerHeight,
    resultTop: Math.round(rr.top), gap: Math.round(vr.top - br.bottom),
    overlap: Math.max(0, Math.round(br.bottom - vr.top)), off: Math.round(scrollY - (rr.top + scrollY - (br.height + 10))) };
}"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", default=os.environ.get("V80_SHOTS", ""))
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

    def make_ctx(browser, w=390, h=844, seed=None):
        ctx = browser.new_context(viewport={"width": w, "height": h}, locale="ko-KR", timezone_id="Asia/Seoul",
                                  device_scale_factor=2, is_mobile=True, has_touch=True)
        ctx.add_init_script("""(() => { try { const seed = %s;
          for (const [k, v] of Object.entries(seed)) localStorage.setItem(k, v); } catch (e) {} })();"""
                            % json.dumps(seed or {}, ensure_ascii=False))
        return ctx

    with sync_playwright() as pw:
        launch_kw = {"args": ["--no-sandbox", "--disable-gpu", "--hide-scrollbars"]}
        if chrome:
            launch_kw["executable_path"] = chrome
        browser = pw.chromium.launch(**launch_kw)

        # ------------------------------------------------------------------
        # A. 첫 페인트(FOUC 0ms) — DOMContentLoaded 직후, app init 이 돌기 전 상태를 잡는다
        #    (add_init_script 리스너가 init 등록보다 먼저 걸려 먼저 실행된다 · 모듈은 차단)
        # ------------------------------------------------------------------
        print("--- A. 첫 페인트 상태(app init 전) — 5개 딥링크 ---")
        expect_init = {
            "/": dict(attr="gate", gate=True, read=False, cal=False, sajuP=False, tarotP=False, allP=False, bar=False, mast="none", isGate=True),
            "/?tab=saju": dict(attr="saju", gate=False, read=True, cal=False, sajuP=True, tarotP=False, allP=False, bar=True, mast="block", isGate=False),
            "/?tab=tarot": dict(attr="tarot", gate=False, read=True, cal=False, sajuP=False, tarotP=True, allP=False, bar=True, mast="block", isGate=False),
            "/?tab=all": dict(attr="all", gate=False, read=True, cal=False, sajuP=False, tarotP=False, allP=True, bar=True, mast="block", isGate=False),
            "/?tab=calendar": dict(attr="calendar", gate=False, read=False, cal=True, sajuP=False, tarotP=False, allP=False, bar=False, mast="block", isGate=False),
            "/?mode=2027": dict(attr="newyear", gate=False, read=False, cal=False, ny=True, sajuP=False, tarotP=False, allP=False, bar=False, mast="block", isGate=False),
        }
        FP_INIT = """(() => { document.addEventListener('DOMContentLoaded', () => {
          try {
            const vis = id => { const e = document.getElementById(id); if(!e) return null;
              return !!(e.offsetParent !== null || (getComputedStyle(e).position === 'fixed' && e.getClientRects().length)); };
            const disp = id => { const e = document.getElementById(id); return e ? getComputedStyle(e).display : null; };
            window.__firstPaint = { attr: document.documentElement.getAttribute('data-init-view'),
              gate: vis('viewGate'), read: vis('viewRead'), cal: vis('viewCalendar'), ny: vis('viewNewyear'),
              sajuP: vis('sajuPanel'), tarotP: vis('tarotPanel'), allP: vis('allPanel'), bar: vis('innerBar'),
              mast: (() => { const m = document.querySelector('.masthead'); return m ? getComputedStyle(m).display : null; })(), isGate: document.body.classList.contains('is-gate'),
              hScroll: document.documentElement.scrollWidth - document.documentElement.clientWidth };
          } catch (e) { window.__firstPaint = { err: String(e) }; }
        }, { once: true }); })();"""
        for url, exp in expect_init.items():
            ctx = make_ctx(browser, 390, 844, SEED_1967)
            ctx.add_init_script(FP_INIT)
            page = ctx.new_page()
            page.route("**/manseryeok.js", lambda route: route.abort())
            page.goto(base + url, wait_until="load")
            page.wait_for_timeout(300)
            st = page.evaluate("() => window.__firstPaint || null") or {}
            ok = all(st.get(k) == v for k, v in exp.items())
            check_b(f"첫 페인트 {url}: {exp['attr']} 화면만 보임(결정적 이전 상태 없음)", ok, st)
            check_b(f"첫 페인트 {url}: 가로 넘침 0", st.get("hScroll", 1) <= 0, st.get("hScroll"))
            if shots:
                page.screenshot(path=os.path.join(shots, "fouc_" + (re.sub(r"[^a-z]", "", url) or "gate") + ".png"))
            ctx.close()

        # ------------------------------------------------------------------
        # B. 정상 로드 — data-init-view 제거 · 맞는 화면 · 콘솔 오류 0
        # ------------------------------------------------------------------
        print("--- B. 정상 로드 5개 딥링크 ---")
        expect_load = {
            "/": dict(attr=None, gate=True, read=False, cal=False, bar=False, isGate=True),
            "/?tab=saju": dict(attr=None, gate=False, read=True, cal=False, bar=True, isGate=False),
            "/?tab=tarot": dict(attr=None, gate=False, read=True, cal=False, bar=True, isGate=False),
            "/?tab=all": dict(attr=None, gate=False, read=True, cal=False, bar=True, isGate=False),
            "/?tab=calendar": dict(attr=None, gate=False, read=False, cal=True, bar=False, isGate=False),
            "/?mode=2027": dict(attr=None, gate=False, read=False, cal=False, ny=True, bar=False, isGate=False),
        }
        for url, exp in expect_load.items():
            ctx = make_ctx(browser, 390, 844, SEED_1967)
            page = ctx.new_page()
            attach(page)
            page.goto(base + url, wait_until="load")
            page.wait_for_timeout(700)
            st = page.evaluate(STATE_JS)
            ok = all(st[k] == v for k, v in exp.items())
            check_b(f"정상 로드 {url}: 맞는 화면 + data-init-view 제거", ok, st)
            ctx.close()

        # ------------------------------------------------------------------
        # C. 타로 보기 결과 — 한 줄 결론 겹침 0 (전환 직후 · AI 후 · 질문 변경 · 맨 위 · 종합 탭)
        # ------------------------------------------------------------------
        print("--- C. 타로 보기 결과 ‘한 줄 결론’ 겹침 0 ---")
        calls.clear()
        ctx = make_ctx(browser, 390, 844, SEED_1967)
        page = ctx.new_page()
        attach(page)
        page.goto(base + "/?tab=tarot", wait_until="load")
        page.wait_for_timeout(700)
        page.locator("#shuffleBtn").click()
        page.wait_for_timeout(1800)
        page.locator("#autoDrawBtn").click()
        page.wait_for_timeout(350)
        early = page.evaluate(OVERLAP_JS)
        check_b("전환 직후(스크롤 진행 중): 한 줄 결론이 바 아래(겹침 0)", early.get("none") or early["overlap"] == 0, early)
        page.wait_for_timeout(1600)
        mid = page.evaluate(OVERLAP_JS)
        check_b("전환 완료: 결과 맨 위 = 바 아래 10px · 한 줄 결론 겹침 0 · 통째로 화면 안",
                mid["overlap"] == 0 and mid["gap"] >= 10 and mid["verdictTop"] >= mid["barBottom"]
                and mid["verdictTop"] < mid["vh"], mid)
        page.wait_for_timeout(1400)
        after = page.evaluate(OVERLAP_JS)
        line = page.evaluate("() => (document.querySelector('#verdictCard [data-verdict-line]') || {}).textContent || ''")
        check_b("AI 한 줄 결론 도착 후에도 겹침 0 (바 높이·결론 길이 변해도)",
                after["overlap"] == 0 and after["verdictTop"] >= after["barBottom"] and "방향은 지키되" in line, (after, line[:30]))
        if shots:
            page.screenshot(path=os.path.join(shots, "v80_tarot_result_viewport.png"))
        # 질문을 바꾸면 — 같은 카드로 다시 풀고 scrollToResult(80ms) 다시 탐
        page.locator("#qInput").fill("이직을 해도 될까요")
        page.wait_for_timeout(1200)
        sw2 = page.evaluate(OVERLAP_JS)
        check_b("질문 변경 후 자동 재풀이: 한 줄 결론 겹침 0", sw2["overlap"] == 0 and sw2["verdictTop"] >= sw2["barBottom"], sw2)
        # 스크롤 맨 위
        page.evaluate("() => window.scrollTo(0, 0)")
        page.wait_for_timeout(400)
        top = page.evaluate(OVERLAP_JS)
        check_b("스크롤 맨 위: 고정 바가 흐름 위치에 있고 한 줄 결론 겹침 0",
                top["overlap"] == 0 and top["verdictTop"] > top["barBottom"] and top["scrollY"] == 0, top)
        # 종합 탭
        page.locator("#itabAll").click()
        page.wait_for_timeout(1500)
        al = page.evaluate(OVERLAP_JS)
        check_b("종합 탭 전환: 한 줄 결론 겹침 0", al["overlap"] == 0 and al["verdictTop"] > al["barBottom"], al)

        # D. 사주 보기 — #sajuSave 없음 · 자동 갱신 그대로
        page.locator("#itabSaju").click()
        page.wait_for_timeout(500)
        sj = page.evaluate("""() => ({ save: !!document.getElementById('sajuSave'),
          actionsShown: (() => { const a = document.querySelector('#sajuPanel .saju-actions'); return !!(a && a.offsetParent !== null); })(),
          badge: !document.getElementById('sajuBadge').hidden,
          bodyH: Math.round(document.getElementById('sajuBody').getBoundingClientRect().height) })""")
        check_b("사주 보기: #sajuSave 버튼 없음 · .saju-actions 숨김(빈 줄 0) · 요약 카드 그대로",
                (not sj["save"]) and (not sj["actionsShown"]) and sj["badge"], sj)
        page.locator("#sajuResetBtn").click()
        page.wait_for_timeout(300)
        rz = page.evaluate("() => ({ y: document.getElementById('selYear').value, saved: localStorage.getItem('tarot_birth_profile') })")
        check_b("🔄 초기화는 그대로 동작", rz["y"] == "" and rz["saved"] is None, rz)
        ctx.close()

        check_b("콘솔 오류(console.error) 0건", len(console_errors) == 0, console_errors[:3])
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
