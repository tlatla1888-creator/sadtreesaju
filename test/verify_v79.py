#!/usr/bin/env python3
"""v79 검증 — 고정 상단바(← 대문 · 사주|타로|종합 탭 · 질문 한 줄 자동확장) · 대문 개편 ·
사주 보기(사주 전용 답 sajuask · 자동 갱신 · 2027년 기준) · 타로만/종합만 결과 분리 · 덱 잔상 수정 ·
bgm 탭 이탈 정지 · saju.html ‘← 대문으로’.

실행:
    python3 test/verify_v79.py
    python3 test/verify_v79.py --shots /workspace/downloads/saju-v79-verify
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
style = (ROOT / "style.css").read_text(encoding="utf-8")
bgm = (ROOT / "bgm.js").read_text(encoding="utf-8")
api = (ROOT / "api" / "saju.py").read_text(encoding="utf-8")

check("sw.js CACHE_NAME = 'saju-web-v96.4'", "const CACHE_NAME = 'saju-web-v96.4';" in sw, sw[:120])
check("sw.js 예전 이름(saju-web-v78·v79·v80·v81) 없음", "saju-web-v78" not in sw and "saju-web-v79" not in sw and "saju-web-v80" not in sw and "saju-web-v81" not in sw, "")
check("index.html 푸터에 v96.3 표기", re.search(r"site-foot.*?v96\.4", idx) is not None, "")
check("saju.html 푸터에 v96.3 표기", re.search(r'<footer class="footer">.*?v96\.4', saju_html, re.S) is not None, "")

# 대문 — 물어보기 버튼 삭제 · 입력칸 전체 폭 · 엔터 안내
gate_s = idx.find('<section class="view" id="viewGate"')
gate_e = idx.find('<section class="view" id="viewRead" hidden>', gate_s)
gate_html = idx[gate_s:gate_e]
check("대문 질문 칸에 물어보기 버튼 없음(g-ask__btn 없음)", 'g-ask__btn' not in idx and "<button" not in gate_html[gate_html.find('id="gateAskForm"'):gate_html.find("</form>", gate_html.find('id="gateAskForm"'))], "")
check("대문 질문 칸 placeholder 유지", 'placeholder="예: 지금 하는 일을 계속해도 될까요?"' in gate_html, "")
check("대문: 두 버튼 묶음 #gateCta · 함께보기 #gateAll · nudge 애니메이션 CSS", 'id="gateCta"' in idx and 'id="gateAll"' in idx and "gCtaNudge" in idx and ".g-cta.is-nudge .g-cta__btn" in idx, "")
check("대문 엔터 → 이동 없이 안내 문구", "위의 버튼에서 원하시는 풀이를 골라 주세요." in idx and "function gateNudge(" in idx and "function gateProceed(" not in idx, "")
check("대문 질문 이어가기 함수 gateCarryQuestion + sessionStorage 보관", "function gateCarryQuestion(" in idx and "saju_pending_q_v1" in idx and "function restorePendingQ(" in idx, "")

# 안쪽 고정 상단바
for needle in ['id="innerBar"', 'class="inner-top"', 'id="itabSaju"', 'id="itabTarot"', 'id="itabAll"',
               'data-itab="saju"', 'data-itab="tarot"', 'data-itab="all"', 'data-itab', 'id="qInput"',
               'id="qSubmit"']:
    check(f"고정 상단바: {needle}", needle in idx, "")
inner_block = idx[idx.find('id="innerBar"'):idx.find("<!-- ① 사주 보기", idx.find('id="innerBar"'))]
check("고정 상단바: ← 대문 버튼", 'id="gateBackBtn"' in inner_block and "← 대문" in inner_block, "")
check("고정 상단바: 사주|타로|종합 3탭", all(x in inner_block for x in [">사주<", ">타로<", ">종합<"]), "")
# v94 갱신 — 카드를 뽑은 뒤에도 남아 있던 잔여 안내 '카드 뽑기를 눌러 주세요'(#qHint)를 걷어 냈다.
check("고정 상단바: 잔여 안내 '카드 뽑기를 눌러 주세요'(#qHint) 제거 · '누가·무엇을…' 없음",
      'id="qHint"' not in inner_block and "카드 뽑기를 눌러 주세요" not in idx and "누가·무엇을·언제까지" not in inner_block, "")
check("고정 상단바 CSS: sticky top 0", ".inner-top{position:sticky;top:0" in idx, "")
check("질문 입력칸 auto-grow 3줄 + 스크롤(fitQInputHeight)", "function fitQInputHeight(toEnd)" in idx and "maxH = Math.ceil(lh * 3" in idx and 'qInput.style.overflowY = over ? "auto" : "hidden"' in idx, "")
check("질문 placeholder 자동 크기(clamp) — 한 줄에 들어가게", ".qbar .q-input::placeholder{font-size:clamp(" in idx, "")
check("질문 바꾸면 현재 탭 자동 재풀이(디바운스·조합 가드)", "function scheduleQAutoRun(" in idx and "function runForCurrentQuestion(" in idx and "compositionstart" in idx and "qComposing" in idx, "")

# 타로 보기 — 중복 고민 칩 삭제 + 덱 잔상 수정
tp_s = idx.find('<section class="inner-panel" id="tarotPanel"')
tp_e = idx.find('<section class="inner-panel" id="allPanel"', tp_s)
tp_html = idx[tp_s:tp_e]
check("타로 보기: 고민 칩 메뉴·더보기·2인궁합 인라인 모두 hidden",
      all(x in tp_html for x in ['id="topicMenuLabel" hidden', 'class="ask-topics ask-topics--main" role="group" aria-labelledby="topicMenuLabel" hidden',
                                 'class="ask-more-row" hidden', 'id="gunghapInline" aria-hidden="true" hidden']), "")
check("타로 보기: h2 아래 곧바로 카드 뽑기(stage) — 중복 고민 칩 없음", 'inner-title--slim">마음이 가는 카드 3장</h2>' in tp_html, "")
check("덱 잔상 수정: setStageVisible — 카드판 열면 #stage·#stack 숨김", "function setStageVisible(show)" in idx
      and 'stack.style.display = show ? "" : "none"' in idx and "setStageVisible(false);" in idx, "")
check("카드 덱 잔상: showSpread 에서 stage.hidden 대신 setStageVisible(false)", re.search(r"state\.phase = \"spread\";\s*\n\s*setStageVisible\(false\);", idx) is not None, "")

# 사주 보기 — 폼 위 · 요약/풀이 아래 · 자동 갱신 · 2027년 기준
sp_s = idx.find('<section class="inner-panel" id="sajuPanel"')
sp_e = idx.find('<!-- ② 타로 보기', sp_s)
sp_html = idx[sp_s:sp_e]
check("사주 보기: 🔄 초기화 버튼 (상단 폼)", 'id="sajuResetBtn"' in sp_html and "🔄 초기화" in sp_html, "")
check("사주 보기: v80 — ‘사주 보기’ 버튼(#sajuSave) 삭제(자동 갱신과 중복) · 긴 ‘사주 저장하고 함께 보기’ 없음", 'id="sajuSave"' not in sp_html and "사주 저장하고 함께 보기" not in idx, "")
check("사주 보기: 위 = 생년월일시 폼, 아래 = 요약 카드 + 사주 풀이",
      sp_html.find('id="connectCard"') < sp_html.find('id="sajuResult"') < sp_html.find('id="sajuFullBtn"'), "")
check("사주 보기: #sajuBadge 가 폼(sajuBody) 밖 결과 영역에 있음",
      sp_html.find('id="sajuBadge"') > sp_html.find('id="sajuResult"') and sp_html.find('id="sajuBadge"') > sp_html.find("</section>", sp_html.find('id="connectCard"')), "")
check("사주 보기: 필드 변경 즉시 자동 갱신(onBirthFieldChange · 300ms)", "function onBirthFieldChange(" in idx and "}, 300);" in idx and "selDay.addEventListener(\"change\", onBirthFieldChange)" in idx, "")
check("사주 보기: 📜 내 정통사주 보기 유지", 'id="sajuFullBtn" href="./saju"' in sp_html, "")
check("사주 보기: 사주 전용 AI 답(sajuask·weather·detail saju)", 'payload.mode = "sajuask"' in idx and 'if(state.view === "saju") return { stages: ["weather"]' in idx, "")
check("사주 보기: 타로·통합 블록 없음(sajuStageHTML solo)", "{ solo:true }" in idx and "function sajuStageHTML(b, reading, opts)" in idx, "")
check("2027년(丁未年) 기준: readingYearNow — 12월이면 다음 해", "function readingYearNow()" in idx and "currentYear: readingYearNow()" in idx and idx.count("currentYear: readingYearNow()") >= 2, "")
check("aiCacheKey: 카드 없어도 질문·사주로 열쇠 구성", 'if(!reading) return "";' in idx and "v79 — 사주 보기(카드 없음)" in idx, "")

# 결과 화면 3방 분리
check("결과 분리: readingBodyHTML tab 옵션 (tarot/all/full)", "var tabView = opts.tab || \"full\";" in idx and 'if(tabView === "tarot"){' in idx and 'if(tabView === "all"){' in idx, "")
check("결과 분리: 타로 보기는 tarotStageHTML만 · 종합은 fusionStageHTML만",
      re.search(r'if\(tabView === "tarot"\)\{[^}]*tarotStageHTML\(reading, mode, opts\);\s*html \+= tabMoreHTML\("tarot"\);', idx, re.S) is not None
      and re.search(r'if\(tabView === "all"\)\{[^}]*fusionStageHTML\(reading\.birth \|\| null, reading(?:, opts)?\);\s*html \+= tabMoreHTML\("all"\);', idx, re.S) is not None, "")
check("결과 분리: 하단 다른 탭 버튼 tabMoreHTML (사주만/타로만/종합/← 대문으로)", "function tabMoreHTML(view)" in idx and "사주만 보기" in idx and "타로만 보기" in idx and "사주+타로 종합 보기" in idx and 'data-gotab="gate"' in idx, "")
check("결과 분리: 결과 탭 글씨 한 단계 크게(.result--tab)", "#result.result--tab .tr-ai__body p{font-size:15.5px" in idx and 'result.classList.toggle("result--tab"' in idx, "")
check("결과 화면 탭 전환 시 다시 그리기(renderedView · enterTarotView)", "state.renderedView" in idx and "function enterTarotView()" in idx, "")
check("결과 탭에서는 중복 주제 칩(resultSwitch)·resultTopNav 숨김", 'resultSwitch.hidden = !show || state.view === "tarot" || state.view === "all";' in idx, "")

# API (saju.py) — sajuask & detail deep
check("api: mode sajuask → weather 단 + detail saju 로 기존 타로 2단 프롬프트 재사용",
      'is_sajuask = mode == "sajuask"' in api and 'payload["stages"] = ["weather"]' in api and 'payload["detail"] = "saju"' in api, "")
# v94 갱신 — 분량 1.5~2배 보강: 한 장 전용 tarot 920~1120 · saju 860~1060 · all 1000~1200 · 문단 4~5개
check("api: 한 장 전용 더 자세히(detail tarot/saju/all · v94 분량 상향 · 문단 4~5개) 추가 지시",
      "한 장 전용 · 더 자세히 (v79)" in api and '"tarot": ("타로 풀이", "920~1120")' in api
      and '"saju": ("사주 풀이", "860~1060")' in api and '"all": ("타로·사주 종합 풀이", "1000~1200")' in api, "")
check("api: 사주 전용은 카드 이야기 금지 문구 포함", "카드 이야기는 한 마디도 하지 않습니다" in api, "")

# saju.html — ← 대문으로 + 타로 보기 / 달력
check("saju.html: topbar ← 대문으로 → ./", 'id="sajuBackGate" href="./"' in saju_html and "대문으로" in saju_html, "")
check("saju.html: topbar 링크 타로 보기(./?tab=tarot) · 달력(./?tab=calendar)",
      'href="./?tab=tarot">타로 보기<' in saju_html and 'href="./?tab=calendar">달력<' in saju_html, "")
check("style.css: topbar sticky · topbar__link 스타일", ".topbar {" in style and "position: sticky;" in style and ".topbar__link {" in style, "")

# bgm.js — 이탈 즉시 정지 · 더 낮은 볼륨 · 3.2초 페이드
m = re.search(r"TARGET_VOLUME\s*=\s*([0-9.]+)", bgm)
tv = float(m.group(1)) if m else 0
check("bgm.js: 목표 볼륨 0.055~0.065", 0.055 <= tv <= 0.065, tv)
check("bgm.js: 페이드인 3200ms", re.search(r"FADE_MS\s*=\s*3200", bgm) is not None, "")
check("bgm.js: visibilitychange(pagehide·beforeunload) 즉시 pause · 돌아오면 재개",
      "visibilitychange" in bgm and "document.hidden" in bgm and "audio.pause()" in bgm and "'pagehide'" in bgm and "beforeunload" in bgm and "resumeIfWasPlaying" in bgm, "")
check("bgm.js: 콘솔 출력 없음 · 오류 조용히 처리", "console." not in bgm and ".catch" not in bgm, "")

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
            out["headline"] = "방향은 지키되 조건을 확인하세요."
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
        if path == "/tarot":
            self.send_response(307)
            self.send_header("Location", "/?tab=tarot")
            self.end_headers()
            return
        if path == "/tarot.html":
            self.send_response(308)
            self.send_header("Location", "/tarot")
            self.end_headers()
            return
        if path == "/saju":
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            body = ('<script>location.replace("/saju.html' + ("?" + q if q else "") + '")</script>').encode()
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
FIXED_MS = 1798242600000   # 2026-12-26 (12월 → READING_YEAR 2027)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", default=os.environ.get("V79_SHOTS", ""))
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

    def attach(page):
        page.on("console", lambda m: console_errors.append(m.text[:300]) if m.type == "error" else None)
        page.on("pageerror", lambda e: page_errors.append(str(e)[:300]))

    def make_ctx(browser, w=390, h=844, seed=None):
        ctx = browser.new_context(viewport={"width": w, "height": h}, locale="ko-KR", timezone_id="Asia/Seoul",
                                  device_scale_factor=2, is_mobile=True, has_touch=True)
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

    PH_JS = r"""() => {
      const q = document.getElementById('qInput'); const cs = getComputedStyle(q);
      const c = document.createElement('canvas').getContext('2d');
      c.font = cs.fontWeight + ' ' + cs.fontSize + ' ' + cs.fontFamily;
      const phFont = getComputedStyle(q, '::placeholder').fontSize;
      c.font = cs.fontWeight + ' ' + phFont + ' ' + cs.fontFamily;
      const phW = c.measureText(q.placeholder).width;
      const contentW = q.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight);
      const r = q.getBoundingClientRect();
      return { h: Math.round(r.height), scrollH: q.scrollHeight, clientH: q.clientHeight, overflowY: cs.overflowY,
        scrollTop: q.scrollTop, phW: Math.round(phW), contentW: Math.round(contentW), phFont: phFont };
    }"""

    with sync_playwright() as pw:
        launch_kw = {"args": ["--no-sandbox", "--disable-gpu", "--hide-scrollbars",
                              "--autoplay-policy=document-user-activation-required"]}
        if chrome:
            launch_kw["executable_path"] = chrome
        browser = pw.chromium.launch(**launch_kw)

        # ------------------------------------------------------------------
        # A. 대문 — 버튼 없음 · 전체 폭 · 4개 뷰포트 스크롤 0
        # ------------------------------------------------------------------
        print("--- A. 대문 390×740 · 390×844 · 375×740 · 360×740 ---")
        for w, h in ((390, 740), (390, 844), (375, 740), (360, 740)):
            ctx = make_ctx(browser, w, h, SEED_1967)
            page = ctx.new_page()
            attach(page)
            page.goto(base + "/", wait_until="load")
            page.wait_for_timeout(700)
            g = page.evaluate("""() => {
              const de = document.documentElement, f = document.getElementById('gateAskForm');
              const inp = document.getElementById('gateAskInput'), r = inp.getBoundingClientRect();
              const card = document.querySelector('.g-askcard').getBoundingClientRect();
              const cs = getComputedStyle(inp);
              const c = document.createElement('canvas').getContext('2d');
              c.font = cs.fontWeight + ' ' + cs.fontSize + ' ' + cs.fontFamily;
              return { vScroll: Math.max(de.scrollHeight, document.body.scrollHeight) - innerHeight,
                hScroll: de.scrollWidth - de.clientWidth, btns: f.querySelectorAll('button').length,
                inpW: Math.round(r.width), cardW: Math.round(card.width),
                phW: Math.round(c.measureText(inp.placeholder).width), iw: inp.clientWidth,
                gap: Math.round(card.right - r.right) };
            }""")
            check_b(f"대문 {w}×{h}: 세로 스크롤 0 · 가로 넘침 0", g["vScroll"] <= 0 and g["hScroll"] <= 0, g)
            check_b(f"대문 {w}×{h}: 물어보기 버튼 0 · 입력칸 카드 폭 전체 사용(여백 ≤ 40px)", g["btns"] == 0 and 0 <= g["gap"] <= 40, g)
            check_b(f"대문 {w}×{h}: placeholder 한 줄(폭 {g['phW']} ≤ {g['iw']})", g["phW"] <= g["iw"], g)
            shot(page, f"v79_gate_{w}x{h}.png")
            ctx.close()

        # ------------------------------------------------------------------
        # B. 대문 엔터 → 이동 없음 + 안내 토스트 · 사주 보기로 질문 이어가기 E2E
        # ------------------------------------------------------------------
        print("--- B. 대문 질문 → 사주 보기 E2E ---")
        calls.clear()
        ctx = make_ctx(browser, 390, 844, SEED_1967)
        page = ctx.new_page()
        attach(page)
        page.goto(base + "/", wait_until="load")
        page.wait_for_timeout(700)
        page.locator("#gateAskInput").fill("직업을 바꾸고 싶어요")
        page.locator("#gateAskInput").press("Enter")
        page.wait_for_timeout(300)
        e = page.evaluate("""() => ({ gate: !document.getElementById('viewGate').hidden, search: location.search,
          toast: document.getElementById('gateToast').textContent, nudge: document.getElementById('gateCta').classList.contains('is-nudge') })""")
        check_b("대문 엔터: 이동 없이 머무름 + ‘위의 버튼에서 원하시는 풀이를 골라 주세요.’ + 버튼 금빛 강조",
                e["gate"] and e["search"] == "" and e["toast"] == "위의 버튼에서 원하시는 풀이를 골라 주세요." and e["nudge"], e)
        shot(page, "v79_gate_enter_390x844.png")
        page.locator("#gateSaju").click()
        page.wait_for_timeout(1300)
        s = page.evaluate("""() => {
          const g = id => document.getElementById(id);
          const zone = g('sajuAskZone'), badge = g('sajuBadge');
          const qbar = g('askCard');
          const ai = zone.querySelector('.tr-ai[data-ai="weather"]');
          const p = zone.querySelector('.tr-ai__body p');
          const top = el => Math.round(el.getBoundingClientRect().top + scrollY);
          return { search: location.search, q: g('qInput').value, askBoxHidden: g('askCard').hidden,
            qCount: document.querySelectorAll('textarea.q-input').length,
            askBtn: (qbar.querySelector('.q-submit') || {}).textContent || '',
            innerTop: !g('innerBar').hidden, sticky: getComputedStyle(g('innerBar')).position,
            zoneHidden: zone.hidden, hasSaju: !!zone.querySelector('.rstage--saju'), hasTarot: !!zone.querySelector('.rstage--tarot'),
            hasFuse: !!zone.querySelector('.rstage--fuse'), aiOk: !!(ai && !ai.hidden), pCount: zone.querySelectorAll('.tr-ai__body p').length,
            pFont: p ? getComputedStyle(p).fontSize : '',
            badgeHidden: badge.hidden, badgeText: badge.innerText || '',
            order: top(g('connectCard')) < top(badge) && top(badge) < top(zone),
            goHref: g('sajuFullBtn').getAttribute('href'), goVisible: g('sajuFullBtn').offsetParent !== null,
            tabMore: [...zone.querySelectorAll('.tab-more__btn')].map(x => x.textContent.trim()),
            hScroll: document.documentElement.scrollWidth - document.documentElement.clientWidth };
        }""")
        check_b("사주 보기: 질문이 고정 상단 질문 한 줄에 그대로 · 질문 칸 1개(중복 박스 없음) · 사주 탭엔 물어보기 버튼 대신 질문하기",
                s["search"] == "?tab=saju" and s["q"] == "직업을 바꾸고 싶어요" and (not s["askBoxHidden"]) and s["qCount"] == 1 and s["askBtn"] == "질문하기", s)
        check_b("사주 보기: 고정 상단바(sticky) 표시", s["innerTop"] and s["sticky"] == "sticky", s)
        check_b("사주 보기: 이 질문에 대한 사주 풀이만(AI weather 채움 · 타로/통합 블록 없음)",
                not s["zoneHidden"] and s["hasSaju"] and not s["hasTarot"] and not s["hasFuse"] and s["aiOk"] and s["pCount"] >= 3, s)
        check_b("사주 보기: 결과 글씨 한 단계 크게(15.5px)", s["pFont"] == "15.5px", s["pFont"])
        check_b("사주 보기: 위(폼) → 요약 카드 → 사주 풀이 순서", s["order"], "")
        check_b("사주 보기: 요약 카드 2027년(丁未年) 기준 · 2026년(丙午年) 없음",
                not s["badgeHidden"] and "2027년" in s["badgeText"] and "2026년" not in s["badgeText"], s["badgeText"][:120])
        check_b("사주 보기: 📜 내 정통사주 보기(./saju) + 하단 다른 탭 버튼(타로만·종합·대문)",
                s["goHref"] == "./saju" and s["goVisible"] and len(s["tabMore"]) == 3 and "타로만 보기" in s["tabMore"] and "← 대문으로" in s["tabMore"], s["tabMore"])
        check_b("사주 보기: 가로 넘침 0", s["hScroll"] <= 0, s["hScroll"])
        call = calls[-1] if calls else {}
        check_b("사주 API 호출: mode sajuask · stages [weather] · detail saju · question 일치",
                call.get("mode") == "sajuask" and call.get("stages") == ["weather"] and call.get("detail") == "saju"
                and call.get("question") == "직업을 바꾸고 싶어요" and (call.get("saju") or {}).get("pillarsText"), {k: call.get(k) for k in ("mode", "stages", "detail", "question")})
        shot(page, "v79_saju_answer_390x844.png", full=True)

        # 질문을 고치면 → 같은 탭이 새 질문으로 자동 재풀이
        n0 = len(calls)
        page.locator("#qInput").fill("요즘 돈을 모으는 방법이 궁금해요")
        page.wait_for_timeout(1500)
        newc = calls[n0:]
        check_b("질문 변경 → 사주 보기 자동 재풀이(새 질문으로 1회)",
                len(newc) == 1 and newc[0].get("question") == "요즘 돈을 모으는 방법이 궁금해요" and newc[0].get("mode") == "sajuask", [c.get("question") for c in newc])

        # 생년월일 필드 자동 갱신(버튼 없이)
        n1 = len(calls)
        page.locator("#selYear").select_option("1968")
        page.wait_for_timeout(60)
        page.locator("#selMonth").select_option("4")
        page.wait_for_timeout(60)
        page.locator("#selDay").select_option("10")
        page.wait_for_timeout(1300)
        auto = calls[n1:]
        check_b("생년월일 변경(년·월·일 고르면) → 자동 저장 + 질문 사주 풀이 자동 갱신",
                len(auto) >= 1 and (auto[-1].get("birth") or {}).get("solar", {}).get("year") == 1968, [(c.get("birth") or {}).get("solar") for c in auto])
        check_b("생년월일 자동 저장(localStorage 1968)", page.evaluate("() => JSON.parse(localStorage.getItem('tarot_birth_profile')).y") == 1968, "")

        # 탭 전환 — 타로
        page.locator("#itabTarot").click()
        page.wait_for_timeout(500)
        tv = page.evaluate("""() => ({ search: location.search, tarotP: !document.getElementById('tarotPanel').hidden,
          menuShown: [...document.querySelectorAll('#tarotPanel .ask-topics, #tarotPanel .ask-more-row')].some(x => x.offsetParent !== null),
          hint: (() => { const h = document.getElementById('qHint'); return (!h || h.hidden) ? '' : h.textContent; })(),
          stageShown: document.getElementById('stage').offsetParent !== null,
          qh: getComputedStyle(document.getElementById('qInput')).height })""")
        # v94 갱신 — 상단 잔여 안내(#qHint) 없음. 타로 탭은 중복 고민 칩 숨김 · 카드 뽑기 보임 그대로.
        check_b("타로 탭: ?tab=tarot · 중복 고민 칩 전부 숨김 · 카드 뽑기 보임 · 상단 잔여 안내 없음",
                tv["search"] == "?tab=tarot" and tv["tarotP"] and not tv["menuShown"] and tv["stageShown"] and tv["hint"] == "", tv)
        shot(page, "v79_tarot_empty_390x844.png")

        # 카드 뽑기 → 덱 잔상 0
        page.locator("#shuffleBtn").click()
        page.wait_for_timeout(1700)
        sp = page.evaluate("""() => { const st = document.getElementById('stage'), sk = document.getElementById('stack');
          return { stageHidden: st.hidden, stageDisplay: getComputedStyle(st).display,
            stageH: Math.round(st.getBoundingClientRect().height), stackDisplay: getComputedStyle(sk).display,
            stackH: Math.round(sk.getBoundingClientRect().height), fan: document.querySelectorAll('#fan .fan-card').length,
            spread: !document.getElementById('spreadArea').hidden }; }""")
        check_b("카드 뽑기 → 카드 선택판 12장, 기존 카드 덱(#stage·#stack) 완전히 숨김(잔상 0)",
                sp["stageHidden"] and sp["stageDisplay"] == "none" and sp["stageH"] == 0 and sp["stackDisplay"] == "none"
                and sp["stackH"] == 0 and sp["fan"] == 12 and sp["spread"], sp)
        shot(page, "v79_tarot_spread_390x844.png", full=True)

        page.locator("#autoDrawBtn").click()
        page.wait_for_timeout(2600)
        tr = page.evaluate("""() => { const r = document.getElementById('result');
          const ai = r.querySelector('.tr-ai[data-ai="mirror"]');
          return { visible: !r.hidden, stages: [...r.querySelectorAll('.rstage')].map(x => x.id),
            aiHidden: ai ? ai.hidden : null, aiP: r.querySelectorAll('.tr-ai__body p').length,
            pFont: (() => { const p = r.querySelector('.tr-ai__body p'); return p ? getComputedStyle(p).fontSize : ''; })(),
            switchHidden: document.getElementById('resultSwitch').hidden,
            topNavHidden: document.getElementById('resultTopNav').hidden,
            tabMore: [...r.querySelectorAll('.tab-more__btn')].map(x => x.textContent.trim()),
            headline: (r.querySelector('[data-verdict-line]') || {}).textContent || '' }; }""")
        check_b("타로 결과: 타로 풀이(taro-s1)만 — 사주 풀이·통합 풀이 블록 없음",
                tr["visible"] and tr["stages"] == ["taro-s1"], tr["stages"])
        check_b("타로 결과: AI 타로 풀이 채움 · 글씨 15.5px · 한 줄 결론 반영",
                tr["aiHidden"] is False and tr["aiP"] >= 3 and tr["pFont"] == "15.5px" and "방향은 지키되" in tr["headline"], tr)
        check_b("타로 결과: 중복 주제 칩(resultSwitch) 숨김 · 하단 사주만 보기/종합 보기/← 대문으로",
                tr["switchHidden"] and tr["topNavHidden"] and "사주만 보기" in tr["tabMore"] and "사주+타로 종합 보기" in tr["tabMore"] and "← 대문으로" in tr["tabMore"], tr["tabMore"])
        shot(page, "v79_tarot_result_390x844.png", full=True)

        # 타로 결과에서 질문을 바꾸면 — 같은 카드로 새 질문 자동 재풀이
        n2 = len(calls)
        rid = page.evaluate("() => document.getElementById('result').querySelector('.draw-title') ? 1 : 0")
        page.locator("#qInput").fill("이직을 해도 될까요")
        page.wait_for_timeout(1700)
        aft = calls[n2:]
        tr2 = page.evaluate("""() => ({ stages: [...document.querySelectorAll('#result .rstage')].map(x => x.id),
          qline: (document.querySelector('#result .result-q') || {}).textContent || '',
          spreadHidden: document.getElementById('spreadArea').hidden,
          cards: document.querySelectorAll('#result .draw').length })""")
        check_b("타로: 질문 바꾸면 같은 카드로 자동 재풀이(새 뽑기 없음 · 새 질문으로 mirror 호출)",
                len(aft) == 1 and aft[0].get("question") == "이직을 해도 될까요" and aft[0].get("stages") == ["mirror"]
                and tr2["stages"] == ["taro-s1"] and "이직을 해도 될까요" in tr2["qline"] and tr2["spreadHidden"] and tr2["cards"] == 3, (aft, tr2))

        # 종합 탭 — 종합 풀이만
        n3 = len(calls)
        page.locator("#itabAll").click()
        page.wait_for_timeout(2600)
        al = page.evaluate("""() => { const r = document.getElementById('result');
          const ai = r.querySelector('.tr-ai[data-ai="step"]');
          return { search: location.search, visible: !r.hidden, stages: [...r.querySelectorAll('.rstage')].map(x => x.id),
            aiHidden: ai ? ai.hidden : null, aiP: r.querySelectorAll('.tr-ai__body p').length,
            tabMore: [...r.querySelectorAll('.tab-more__btn')].map(x => x.textContent.trim()),
            switchHidden: document.getElementById('resultSwitch').hidden }; }""")
        dc = calls[n3:]
        check_b("종합 결과: 종합 풀이(taro-s3)만 — 사주·타로 블록 없음 · 타로·사주 종합 보기 버튼 제외",
                al["visible"] and al["stages"] == ["taro-s3"] and "타로만 보기" in al["tabMore"] and "사주만 보기" in al["tabMore"]
                and "사주+타로 종합 보기" not in al["tabMore"] and al["switchHidden"], al)
        check_b("종합 결과: AI 통합 풀이(자세히 detail=all·문단 4개) 채움",
                al["aiHidden"] is False and al["aiP"] == 4 and any(c.get("stages") == ["step"] and c.get("detail") == "all" for c in dc),
                [(c.get("stages"), c.get("detail")) for c in dc])
        shot(page, "v79_all_result_390x844.png", full=True)

        # ← 대문으로 — 저장 유지 + 질문 대문 칸에 남음
        page.locator("#gateBackBtn").click()
        page.wait_for_timeout(400)
        bk = page.evaluate("""() => ({ gate: !document.getElementById('viewGate').hidden, gq: document.getElementById('gateAskInput').value,
          birth: (() => { try { return JSON.parse(localStorage.getItem('tarot_birth_profile')).y; } catch (e) { return null; } })(),
          hist: (() => { try { return JSON.parse(localStorage.getItem('tarot_readings_v1') || '[]').length; } catch (e) { return -1; } })() })""")
        check_b("← 대문으로: 대문 열림 · 질문은 대문 칸에 유지 · 생년월일 저장 유지(자동 삭제 없음)",
                bk["gate"] and bk["gq"] == "이직을 해도 될까요" and bk["birth"] == 1968, bk)
        ctx.close()

        # ------------------------------------------------------------------
        # C. 생년월일 없음 — 질문 사주 답 대신 입력 안내 → 폼 입력 시 즉시 풀이
        # ------------------------------------------------------------------
        print("--- C. 생년월일 없이 사주 보기 → 입력 즉시 풀이 ---")
        calls.clear()
        ctx = make_ctx(browser, 390, 844, None)
        page = ctx.new_page()
        attach(page)
        page.goto(base + "/?tab=saju", wait_until="load")
        page.wait_for_timeout(600)
        page.locator("#qInput").fill("직업을 바꾸고 싶어요")
        page.wait_for_timeout(1200)
        no = page.evaluate("""() => ({ zone: !document.getElementById('sajuAskZone').hidden,
          hint: (document.querySelector('#sajuAskZone .saju-empty') || {}).textContent || '',
          badgeHidden: document.getElementById('sajuBadge').hidden })""")
        check_b("생년월일 없음: 결과 영역은 입력 안내만 · API 호출 0 · 요약 카드 숨김",
                no["zone"] and "생년월일시를 넣고" in no["hint"] and no["badgeHidden"] and len(calls) == 0, no)
        shot(page, "v79_saju_nobirth_390x844.png", full=True)
        page.locator("#selYear").select_option("1967")
        page.wait_for_timeout(80)
        page.locator("#selMonth").select_option("3")
        page.wait_for_timeout(80)
        page.locator("#selDay").select_option("8")
        page.wait_for_timeout(1500)
        ans = page.evaluate("""() => ({ badge: !document.getElementById('sajuBadge').hidden,
          text: document.getElementById('sajuBadge').innerText || '',
          aiOk: !!document.querySelector('#sajuAskZone .tr-ai[data-ai="weather"]:not([hidden])'),
          p: document.querySelectorAll('#sajuAskZone .tr-ai__body p').length })""")
        check_b("생년월일 고르면(버튼 없이) → 저장 + 요약 카드(2027년) + 질문 사주 풀이 즉시 표시",
                ans["badge"] and "2027년" in ans["text"] and ans["aiOk"] and ans["p"] >= 3 and len(calls) >= 1, ans)
        # 초기화 버튼
        page.locator("#sajuResetBtn").click()
        page.wait_for_timeout(400)
        rs = page.evaluate("""() => ({ y: document.getElementById('selYear').value, saved: localStorage.getItem('tarot_birth_profile'),
          badge: document.getElementById('sajuBadge').hidden, zoneHint: (document.querySelector('#sajuAskZone .saju-empty') || {}).textContent || '' })""")
        check_b("🔄 초기화: 입력칸·저장값 지움 · 요약 카드 숨김 · 질문 안내만", rs["y"] == "" and rs["saved"] is None and rs["badge"] and "생년월일시를 넣고" in rs["zoneHint"], rs)
        ctx.close()

        # ------------------------------------------------------------------
        # D. 질문 한 줄 auto-grow 1→3줄 + 스크롤 · placeholder 한 줄(360/375/390)
        # ------------------------------------------------------------------
        print("--- D. 질문 한 줄 자동 확장·placeholder 한 줄 ---")
        for w in (360, 375, 390):
            ctx = make_ctx(browser, w, 844, SEED_1967)
            page = ctx.new_page()
            attach(page)
            page.goto(base + "/?tab=tarot", wait_until="load")
            page.wait_for_timeout(600)
            empty = page.evaluate(PH_JS)
            check_b(f"질문 칸 {w}px 빈 상태: 한 줄(높이 {empty['h']}px ≤ 48) · placeholder 한 줄로 들어감({empty['phW']} ≤ {empty['contentW']}) · 넘침 없음",
                    empty["h"] <= 48 and empty["phW"] <= empty["contentW"] and empty["scrollH"] <= empty["clientH"] + 1, empty)
            page.locator("#qInput").fill("지금 하는 일을 계속해도 될까요? 이직을 고민하고 있어서요")
            page.wait_for_timeout(200)
            two = page.evaluate(PH_JS)
            page.locator("#qInput").fill("지금 하는 일을 계속해도 될까요? 이직을 고민하고 있어서요. 회사 분위기도 예전 같지 않고요. 가족과도 의논 중입니다")
            page.wait_for_timeout(200)
            four = page.evaluate(PH_JS)
            page.screenshot(path=os.path.join(shots, f"v79_q_long_{w}.png")) if shots else None
            page.locator("#qInput").fill("짧은 질문")
            page.wait_for_timeout(200)
            back = page.evaluate(PH_JS)
            check_b(f"질문 칸 {w}px: 긴 질문은 최대 3줄({four['h']}px) 안에서 세로 스크롤 · 커서 끝 따라감",
                    two["h"] > empty["h"] and two["h"] <= 95 and four["h"] <= 95 and four["scrollH"] > four["clientH"]
                    and four["overflowY"] == "auto" and four["scrollTop"] > 0, (empty, two, four))
            check_b(f"질문 칸 {w}px: 다시 짧게 지우면 한 줄로 돌아오고 스크롤 숨김",
                    back["h"] <= 48 and back["overflowY"] == "hidden", back)
            hs = page.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
            check_b(f"질문 칸 {w}px: 가로 넘침 0", hs <= 0, hs)
            ctx.close()

        # ------------------------------------------------------------------
        # E. 종합 탭 — 뽑은 카드 없음 → 안내만
        # ------------------------------------------------------------------
        print("--- E. 종합 탭(카드 없음) ---")
        ctx = make_ctx(browser, 390, 844, SEED_1967)
        page = ctx.new_page()
        attach(page)
        page.goto(base + "/?tab=all", wait_until="load")
        page.wait_for_timeout(600)
        ag = page.evaluate("""() => ({ guide: !document.getElementById('allGuide').hidden,
          guideText: document.getElementById('allGuide').innerText.replace(/\\s+/g, ' '),
          resultHidden: document.getElementById('result').hidden,
          qVisible: document.getElementById('qInput').offsetParent !== null,
          innerTop: !document.getElementById('innerBar').hidden })""")
        check_b("종합(카드 없음, v96.4): ‘카드 3장 뽑고 사주·타로 함께 보기’ 안내 + 카드 3장 뽑기 화면 · 결과 없음 · 고정 질문 칸 유지",
                ag["guide"] and "카드 3장 뽑고 사주·타로 함께 보기" in ag["guideText"] and ag["resultHidden"] and ag["qVisible"] and ag["innerTop"], ag)
        shot(page, "v79_all_guide_390x844.png", full=True)
        ctx.close()

        # ------------------------------------------------------------------
        # F. saju.html (/saju) — ← 대문으로 + 타로 보기 · 달력
        # ------------------------------------------------------------------
        print("--- F. /saju 정통 사주 페이지 ---")
        ctx = make_ctx(browser, 390, 844, SEED_1967)
        page = ctx.new_page()
        attach(page)
        page.goto(base + "/saju", wait_until="load")
        page.wait_for_timeout(900)
        sj = page.evaluate("""() => ({ url: location.pathname, back: (document.querySelector('.topbar__back') || {}).textContent.trim(),
          backHref: (document.querySelector('.topbar__back') || {}).getAttribute && document.querySelector('.topbar__back').getAttribute('href'),
          links: [...document.querySelectorAll('.topbar__link')].map(x => x.textContent.trim() + '|' + x.getAttribute('href')),
          sticky: getComputedStyle(document.querySelector('.topbar')).position,
          hScroll: document.documentElement.scrollWidth - document.documentElement.clientWidth })""")
        check_b("/saju: 상단 sticky ‘← 대문으로’(./) + 타로 보기(./?tab=tarot) · 달력(./?tab=calendar)",
                sj["back"] == "← 대문으로" and sj["backHref"] == "./" and sj["sticky"] == "sticky"
                and "타로 보기|./?tab=tarot" in sj["links"] and "달력|./?tab=calendar" in sj["links"] and sj["hScroll"] <= 0, sj)
        shot(page, "v79_saju_page_390x844.png")
        page.locator(".topbar__back").click()
        page.wait_for_timeout(800)
        check_b("/saju ‘← 대문으로’ 클릭 → 대문 열림", page.evaluate("() => !!document.getElementById('viewGate') && !document.getElementById('viewGate').hidden && location.pathname === '/'"), "")
        ctx.close()

        # ------------------------------------------------------------------
        # G. BGM — 첫 터치 0.06 · 3.2초 페이드 · 탭 이탈 즉시 정지 · 복귀 시 재개
        # ------------------------------------------------------------------
        print("--- G. BGM 탭 이탈 정지 · 낮은 볼륨 ---")
        ctx = make_ctx(browser, 390, 844, SEED_1967)
        page = ctx.new_page()
        attach(page)
        page.goto(base + "/", wait_until="load")
        page.wait_for_timeout(500)
        page.touchscreen.tap(200, 500)
        page.wait_for_timeout(3800)
        b1 = page.evaluate("""() => { const a = document.querySelector('audio[aria-hidden="true"]');
          return { paused: a ? a.paused : null, vol: a ? Math.round(a.volume * 1000) / 1000 : null, loop: a ? a.loop : null }; }""")
        check_b("BGM: 첫 터치 뒤 재생 · 볼륨≈0.06(0.055~0.065) · 반복",
                b1["paused"] is False and 0.055 <= (b1["vol"] or 0) <= 0.065 and b1["loop"] is True, b1)
        b2 = page.evaluate("""() => { const a = document.querySelector('audio[aria-hidden="true"]');
          Object.defineProperty(document, 'hidden', { configurable: true, get: () => true });
          document.dispatchEvent(new Event('visibilitychange'));
          const hiddenPaused = a.paused;
          Object.defineProperty(document, 'hidden', { configurable: true, get: () => false });
          document.dispatchEvent(new Event('visibilitychange'));
          return { hiddenPaused: hiddenPaused }; }""")
        page.wait_for_timeout(500)
        b3 = page.evaluate("""() => { const a = document.querySelector('audio[aria-hidden="true"]'); return { paused: a.paused }; }""")
        check_b("BGM: 탭 이탈(visibilitychange hidden) 즉시 정지 · 복귀하면 다시 재생",
                b2["hiddenPaused"] is True and b3["paused"] is False, (b2, b3))
        b4 = page.evaluate("""() => { window.dispatchEvent(new Event('pagehide')); const a = document.querySelector('audio[aria-hidden="true"]'); return { paused: a.paused }; }""")
        check_b("BGM: pagehide 에서도 즉시 정지", b4["paused"] is True, b4)
        ctx.close()

        # ------------------------------------------------------------------
        # H. 콘솔·페이지 오류 0
        # ------------------------------------------------------------------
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
