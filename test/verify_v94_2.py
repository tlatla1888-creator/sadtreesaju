#!/usr/bin/env python3
"""v94.2 검증 — 뽀송이 검증 5건 수정.

  1) 대문(?tab=saju) 생년월일시 폼 숫자 잘림 — 390·360·700·840px 에서 연·월·일·시·분·성별 글자가
     선택칸 안에 온전히 들어온다(브라우저 기본 화살표를 직접 그린 화살표로 바꿔 글자 자리 확보).
  2) 10시 입력이 9시로 보이던 문제 — 시진(두 시간 묶음) 12개 → 1시간(00~23시) 24개로 바꿔
     '10시 (사시)'는 h=10 으로 저장·표시하고, /saju 10:00 → 대문 다른 칸 수정 시에도 10:00 유지.
  3) 12월에 2027년을 '올해'라고 쓰던 표기 — /saju 요약 '한눈에' 라벨을
     12월에는 '2027년 새해의 세운·결', 1월(KST)부터는 '올해의 세운·결' 로 동적 전환.
  4) 조자시·야자시 안내 불일치 — 안내 문구를 엔진 기준(자시 시주 23:00~00:59, 01시=축시,
     조자시는 23시부터·야자시는 자정부터 일진 변경, 00시대는 두 기준 결과 같음)과 일치시키고,
     대문 입력 안내의 자시 기준을 저장값(조자시/야자시)에 따라 동적으로, 2027 가족 폼도 저장된 자시 기준 승계.
  5) 용신 표기 불일치 — 용신이 두 기운(예: 금·토)일 때 대문 사주 풀이의 '힘이 되는 기운(용신)' 줄·
     통합 근거 줄·채우는 법이 첫 기운만 보여 주던 것을 전체 목록으로 통일.
     /saju 총평·요약의 기운 이름도 '금·토 / 화·목'으로 통일.

실행:
    python3 test/verify_v94_2.py [--shots /workspace/downloads/saju-v94-2-20261229]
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
app_js = (ROOT / "app.js").read_text(encoding="utf-8")
readme = (ROOT / "README.md").read_text(encoding="utf-8")
api_src = (ROOT / "api" / "saju.py").read_text(encoding="utf-8")
mans = (ROOT / "manseryeok.js").read_text(encoding="utf-8")

# ---------------------------------------------------------------------------
# 0. 버전 표기
# ---------------------------------------------------------------------------
print("--- 0. 버전 표기 (v94.2) ---")
check("sw.js CACHE_NAME = 'saju-web-v96.1'", "const CACHE_NAME = 'saju-web-v96.1';" in sw, sw[:200])
check("index.html 푸터에 v96.1 표기", re.search(r"site-foot.*?v96\.1", idx) is not None, "")
check("saju.html 푸터에 v96.1 표기", re.search(r'<footer class="footer">.*?v96\.1', saju_html, re.S) is not None, "")
check("README v94.2 절 · saju-web-v96.1", "v94.2 — 뽀송이 검증 5건" in readme and "saju-web-v96.1" in readme, "")

# ---------------------------------------------------------------------------
# 1. 대문 폼 숫자 잘림 — 정적
# ---------------------------------------------------------------------------
print("--- 1. 대문 폼 숫자 잘림 (CSS) ---")
css_panel = idx[idx.find("/* 생년월일시 입력칸 — 아담하게 */"): idx.find("/* 결과 화면 한 장 전용")]
check("분 칸: flex 22% + min-width 64px (예전 17% → '모름'·'55'가 잘렸다)",
      ".bform-row .field--min{flex:0 0 22%;min-width:64px}" in css_panel, "")
check("시각 칸 flex 1.3 · 달력 21% · 연도 1.35 · 연도 칸 클래스 field--year",
      ".bform-row .field--hour{flex:1.3 1 0}" in css_panel and ".bform-row .field--cal{flex:0 0 21%}" in css_panel
      and ".bform-row .field--year{flex:1.35 1 0}" in css_panel
      and '<label class="field field--year">' in idx, "")
m_sels = re.search(r"#sajuPanel select,#sajuPanel \.bform-row select\{([^}]*)\}", css_panel)
sel_css = m_sels.group(1) if m_sels else ""
check("#sajuPanel select: appearance:none + 직접 그린 화살표(background-image svg) + padding 4px 20px 4px 7px",
      "-webkit-appearance:none" in sel_css and "appearance:none" in sel_css
      and "background-image:url(\"data:image/svg+xml" in sel_css
      and "padding:4px 20px 4px 7px" in sel_css, sel_css[:200])

# ---------------------------------------------------------------------------
# 2. 10시 → 9시 — 정적
# ---------------------------------------------------------------------------
print("--- 2. 10시 입력 표시 (24시간 선택) ---")
check("index.html: 시진 12개 HOUR_LABELS 제거 · HOUR_JIJIN + hourLabelOf(24시간 라벨) 정의",
      "var HOUR_LABELS = [" not in idx and 'var HOUR_JIJIN = ["자시"' in idx
      and 'function hourLabelOf(h){' in idx and 'pad2(h) + "시 ("' in idx, "")
check("selHour · nyHour · ghHour 모두 24개(0~23) 옵션 + 시진 이름(hourLabelOf)으로 채움",
      idx.count("for(i = 0; i < 24; i++) hh += '<option value=\"' + i + '\">' + hourLabelOf(i) + '</option>';") == 3, "")
check("시각 저장·복원이 시간값 그대로(시진→시작시각 변환 hourValueOf/hourBranchOf 제거)",
      "function hourValueOf(" not in idx and "function hourBranchOf(" not in idx
      and 'selHour.value = p.h >= 0 ? String(p.h) : "";' in idx
      and 'if(nyHour) nyHour.value = p.h >= 0 ? String(p.h) : "";' in idx
      and 'var h = hb;   /* v94.2' in idx, "")
check("hourLabelOf(10) 은 '10시 (사시)' (엔진 시진 branch = floor(((h+1)%24)/2))",
      "Math.floor(((h + 1) % 24) / 2)" in idx, "")
check("대문 입력 안내: 1시간 단위 · 시진 이름 병기 · 정통 사주(/saju)와 같은 기준(v83 문구 유지)",
      'id="sajuPrecNote"' in idx and "시각은 1시간 단위" in idx and "시진(두 시간 묶음)" in idx
      and "정통 사주(/saju)" in idx and "밤 11시 이후는 조자시 기준이에요" not in idx, "")

# ---------------------------------------------------------------------------
# 3. 12월 '올해'=2027 표기 — 정적
# ---------------------------------------------------------------------------
print("--- 3. 올해/2027년 표기 (동적 연도 라벨) ---")
check("app.js: kstYearNow · yearWordOf — 12월(READING_YEAR=다음 해)에는 '2027년 새해', 1월부터 '올해'",
      "function kstYearNow()" in app_js and "function yearWordOf(y)" in app_js
      and "if (y > cy) return `${y}년 새해`;" in app_js and "if (y === cy) return '올해';" in app_js, "")
gl_start = app_js.find("function renderSoloGlance(")
gl_end = app_js.find("function renderManseryeok(", gl_start)
glance_body = app_js[gl_start:gl_end]
check("renderSoloGlance: 라벨이 `${yw}의 세운` · `${yw}의 결` (하드코딩 '올해의 세운/결' 없음)",
      "${yw}의 세운" in glance_body and "${yw}의 결" in glance_body
      and "올해의 세운" not in glance_body and "올해의 결" not in glance_body
      and "yearTopicOf(seun.year)" in glance_body, "")
check("서버 api/saju.py 도 같은 말('{해}년 새해의 결')을 쓴다", 'f"{gy}년 새해의 결"' in api_src, "")
check("index.html 2027년 새해 운세 행 라벨은 이미 동적(다가오는 2027년 새해 운세)", "다가오는 ' + Number(b.yearGuide.year) + '년 새해 운세" in idx, "")

# ---------------------------------------------------------------------------
# 4. 조자시·야자시 안내 — 정적
# ---------------------------------------------------------------------------
print("--- 4. 조자시·야자시 안내 (엔진 기준과 일치) ---")
check("saju.html: '밤 11시대(23시~23시 59분)' 질문 · 조자시=밤 11시부터 / 야자시=자정(0시)부터",
      "밤 11시대(23시~23시 59분)에 태어나셨나요?" in saju_html
      and "조자시는 밤 11시부터, 야자시는 자정(0시)부터 다음 날 일진으로 봅니다." in saju_html
      and "새벽 0시~0시 59분은 어느 기준이든 결과가 같고" in saju_html
      and "자시 시주는 밤 11시~새벽 0시 59분(새벽 1시부터는 축시)" in saju_html, "")
check("saju.html: '밤 11시~새벽 1시' 잘못된 경계 문구 제거 · 라디오 문구 갱신",
      "밤 11시~새벽 1시" not in saju_html
      and "조자시 — 밤 11시부터 다음 날 일진으로 봄 (일반적)" in saju_html
      and "야자시 — 자정부터 다음 날 일진으로 봄 (밤 11시대는 당일 일진)" in saju_html, "")
check("saju.html 궁합·오늘 폼의 '밤 11시 이후 출생은 조자시' 안내 2곳 유지(v76 회귀)",
      saju_html.count("밤 11시 이후 출생은 조자시") >= 2, saju_html.count("밤 11시 이후 출생은 조자시"))
check("index.html: renderSajuPrecNote — 저장된 자시 기준(조자시/야자시)에 따라 안내 문장이 바뀐다",
      "function renderSajuPrecNote(jasi)" in idx and "지금은 야자시(자정부터 다음 날 일진) 기준이에요." in idx
      and "지금은 조자시(밤 11시부터 다음 날 일진) 기준이에요." in idx
      and 'renderSajuPrecNote(p && p.jasi === "yaja" ? "yaja" : "josi");' in idx, "")
check("index.html: 2027 가족 폼(nyCollectBirth)도 저장된 내 사주가 야자시면 야자시 기준을 승계",
      "if(savedP && savedP.jasi === \"yaja\"" in idx and 'p.jasi = "yaja";' in idx, "")
check("app.js 만세력 표 자시 기준 문구 그대로(조자시: 밤 11시부터 ~ / 야자시: 자정이 지나야 ~)",
      "ctx.jasiMode === 'yaja' ? '야자시(자정이 지나야 일진이 바뀜)' : '조자시(밤 11시부터 다음 날 일진)'" in app_js, "")

# ---------------------------------------------------------------------------
# 5. 용신 표기 — 정적
# ---------------------------------------------------------------------------
print("--- 5. 용신 표기 통일 ---")
check("index.html birthOf: ysIdxList(용신 전체 목록) + ysListOf 헬퍼",
      "ysIdxList: yo ? yo.yongsin.slice() : [pil.lack]," in idx and "function ysListOf(b){" in idx, "")
check("index.html 사주 풀이 '힘이 되는 기운(용신)' 줄: 첫 기운(ELEM_PLAIN[ysIdxOf]) 대신 전체 ysNameOf",
      "'<li class=\"sj-row\"><span class=\"sj-k\">힘이 되는 기운(용신)</span><span class=\"sj-t\"><b>' + ysNameOf(b) + '</b>' + josaTail(ysNameOf(b), \"이\", \"가\")" in idx
      and "ELEM_PLAIN[ysIdxOf(b)]" not in idx, "")
check("index.html 통합 풀이 근거 '힘 되는 X 기운' 도 ysNameOf (2곳)",
      idx.count("힘 되는 <b>' + ysNameOf(b) + '</b> 기운</p>'") == 2, idx.count("힘 되는 <b>' + ysNameOf(b) + '</b> 기운</p>'"))
check("index.html 채우는 법·부족 보탬: 용신 전체 목록 기준(FILL_TIP join · lackAdd 는 용신에 없을 때만)",
      "var fillTip = ysList.map(function(i){ return FILL_TIP[i] || \"\"; }).filter(Boolean).join(\" \");" in idx
      and "ysList.indexOf(b.lack) === -1" in idx, "")
check("app.js soloSummaryLine: '나를 채우는 기운' 도 오행 글자 '금·토' 표기(쇠(金)·흙(土) 아님)",
      "const yong = yongsin.join('·');" in app_js and "나를 채우는 기운 ${yong}" in app_js, "")
check("app.js renderSoloTotal: '힘이 되는 기운은 금·토, 조심할 기운은 화·목' 표기",
      "const yongTxt = (y.yongsin || []).join('·') || '—';" in app_js
      and "const giTxt = (y.gisin || []).join('·') || '없음';" in app_js, "")

# ---------------------------------------------------------------------------
# 6. 브라우저
# ---------------------------------------------------------------------------
try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover
    print("playwright 가 필요합니다:  pip install playwright")
    sys.exit(1)

FIXED_DEC_MS = 1798425600000   # 2026-12-28 12:00 KST (12월 → READING_YEAR 2027)
FIXED_JAN_MS = 1799107200000   # 2027-01-05 09:00 KST (1월 → READING_YEAR 2027 = 올해)


class LocalHandler(http.server.SimpleHTTPRequestHandler):
    calls: list[dict] = []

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
        out = {"source": "stub", "mode": "tarot", "sections": secs,
               "headline": "한 줄 결론입니다. " + "가" * 20, "verdict": "한 줄 결론입니다.", "verdictEvidence": "근거"}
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

MEASURE_JS = r"""() => {
  const cv = document.createElement('canvas'); const c = cv.getContext('2d');
  const out = [];
  for (const id of ['selCalendar','selYear','selMonth','selDay','selHour','selMinute','selGender']) {
    const e = document.getElementById(id); if (!e) continue;
    const r = e.getBoundingClientRect(); if (r.width === 0) continue;
    const cs = getComputedStyle(e);
    c.font = cs.fontWeight + ' ' + cs.fontSize + ' ' + cs.fontFamily;
    const pl = parseFloat(cs.paddingLeft), pr = parseFloat(cs.paddingRight);
    const inner = r.width - pl - pr - parseFloat(cs.borderLeftWidth) - parseFloat(cs.borderRightWidth);
    let worst = null, worstW = 0;
    for (const o of e.options) { const w = c.measureText(o.textContent).width; if (w > worstW) { worstW = w; worst = o.textContent; } }
    const cur = e.options[e.selectedIndex] ? e.options[e.selectedIndex].textContent : '';
    const curW = c.measureText(cur).width;
    out.push({ id, w: Math.round(r.width * 10) / 10, inner: Math.round(inner * 10) / 10,
      appearance: cs.appearance || cs.webkitAppearance, bgImg: cs.backgroundImage.slice(0, 30),
      cur, curW: Math.round(curW * 10) / 10, curFit: curW <= inner + 0.01,
      worst, worstW: Math.round(worstW * 10) / 10, worstFit: worstW <= inner + 0.01 });
  }
  return out;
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
    ap.add_argument("--shots", default=os.environ.get("V942_SHOTS", ""))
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

    def new_ctx(browser, w, h, seed=None, fixed_ms=FIXED_DEC_MS):
        mob = w < 600
        ctx = browser.new_context(viewport={"width": w, "height": h}, locale="ko-KR", timezone_id="Asia/Seoul",
                                  device_scale_factor=2 if mob else 1, is_mobile=mob, has_touch=True)
        ctx.add_init_script(init_script(seed, fixed_ms))
        return ctx

    def submit_saju(page, y, m, d, h, mi=0, gender=None):
        if page.locator("#saved-line-edit").count() and page.locator("#saved-line-edit").is_visible():
            page.locator("#saved-line-edit").click()
            page.wait_for_timeout(150)
        page.fill("#name", "성민")
        page.select_option("#birth-year", str(y))
        page.select_option("#birth-month", str(m))
        page.fill("#birth-day", str(d)) if page.locator("#birth-day option").count() == 0 else page.select_option("#birth-day", str(d))
        page.select_option("#birth-hour", str(h))
        page.select_option("#birth-minute", str(mi))
        if gender:
            page.evaluate("""(g) => { const r = document.querySelector(`input[name="gender"][value="${g}"]`);
              if (r) { r.checked = true; r.dispatchEvent(new Event('change', { bubbles: true })); } }""", gender)
        page.click("#submit-btn")
        page.wait_for_timeout(1800)

    with sync_playwright() as pw:
        launch_kw = {"args": ["--no-sandbox", "--disable-gpu", "--hide-scrollbars"]}
        if chrome:
            launch_kw["executable_path"] = chrome
        browser = pw.chromium.launch(**launch_kw)

        # ==================================================================
        print("--- 6-B. 대문(?tab=saju) 폼 숫자 잘림 — 390·360·700·840 ---")
        # ==================================================================
        for (w, h) in [(390, 844), (360, 740), (700, 900), (840, 1000)]:
            ctx = new_ctx(browser, w, h, seed=None)
            page = ctx.new_page(); attach(page)
            page.goto(base + "/?tab=saju", wait_until="load"); page.wait_for_timeout(900)
            shot(page, f"v94_2_form_{w}_empty.png")
            m0 = page.evaluate(MEASURE_JS)
            ids = [x["id"] for x in m0]
            check_b(f"{w}: 대문 폼 선택칸 7개 측정 · 모두 appearance:none + 직접 그린 화살표(svg)",
                    ids == ["selCalendar", "selYear", "selMonth", "selDay", "selHour", "selMinute", "selGender"]
                    and all(x["appearance"] == "none" and "svg+xml" in x["bgImg"] for x in m0),
                    [(x["id"], x["appearance"], x["bgImg"]) for x in m0])
            bad = [x for x in m0 if not x["curFit"] or not x["worstFit"] or x["inner"] < x["worstW"] + 1]
            check_b(f"{w}: 빈 상태에서 모든 선택칸의 가장 긴 글자(연 '1967년'·'모름'·'00시 (자시)' 등)가 칸 안에 들어온다",
                    bad == [], [(x["id"], x["worst"], x["worstW"], x["inner"]) for x in bad])
            # 값 선택 후(1967-3-8 · 10시 · 55분 · 남성)
            page.select_option("#selYear", "1967"); page.select_option("#selMonth", "3"); page.select_option("#selDay", "8")
            page.select_option("#selHour", "10"); page.select_option("#selMinute", "55"); page.select_option("#selGender", "male")
            page.wait_for_timeout(800)
            m1 = page.evaluate(MEASURE_JS)
            bad1 = [x for x in m1 if not x["curFit"]]
            check_b(f"{w}: 1967년·3월·8일·10시 (사시)·55·남성 선택 시 글자 잘림 0 (칸 안에 다 들어옴)",
                    bad1 == [] and any(x["id"] == "selHour" and x["cur"] == "10시 (사시)" for x in m1)
                    and any(x["id"] == "selMinute" and x["cur"] == "55" for x in m1),
                    [(x["id"], x["cur"], x["curW"], x["inner"]) for x in bad1])
            if w in (390, 700):
                page.locator("#connectCard").screenshot(path=os.path.join(shots, f"v94_2_form_{w}_filled.png")) if shots else None
                shot(page, f"v94_2_form_{w}_filled_full.png")
            ctx.close()

        # ==================================================================
        print("--- 6-C. 10시 입력 → 10시 표시 (대문 직접 · /saju → 대문) ---")
        # ==================================================================
        ctx = new_ctx(browser, 390, 844, seed=None)
        page = ctx.new_page(); attach(page)
        page.goto(base + "/?tab=saju", wait_until="load"); page.wait_for_timeout(800)
        page.select_option("#selYear", "1967"); page.select_option("#selMonth", "3"); page.select_option("#selDay", "8")
        page.select_option("#selHour", "10"); page.select_option("#selMinute", "0"); page.select_option("#selGender", "male")
        page.wait_for_timeout(1000)
        d = page.evaluate("""() => ({
          title: document.getElementById('connectTitle').textContent,
          tarot: JSON.parse(localStorage.getItem('tarot_birth_profile') || 'null'),
          saju: JSON.parse(localStorage.getItem('saju_profile_v1') || 'null'),
          pills: (document.querySelector('#sajuBadge .sb-pillars') || {}).textContent || '',
          hourOpt: document.querySelector('#selHour option[value="10"]').textContent,
          hourN: document.getElementById('selHour').options.length,
        })""")
        check_b("대문: '10시 (사시)' 선택 → 저장 안내 '10시 00분' · localStorage h=10 · 시주 癸巳시(10시 사시)",
                "10시 00분" in d["title"] and "09시" not in d["title"]
                and d["tarot"]["h"] == 10 and d["saju"]["hh"] == 10 and "癸巳시" in d["pills"],
                d)
        check_b("selHour 옵션: 모름 + 00~23시 24개 · value 10 = '10시 (사시)'",
                d["hourN"] == 25 and d["hourOpt"] == "10시 (사시)", (d["hourN"], d["hourOpt"]))
        shot(page, "v94_2_index_10h_saved_390.png")
        ctx.close()

        # /saju 10:00 → 대문 ?tab=saju 에서 다른 칸(성별)을 바꿔도 10:00 유지
        ctx = new_ctx(browser, 390, 844, seed=None)
        page = ctx.new_page(); attach(page)
        page.goto(base + "/saju", wait_until="load"); page.wait_for_timeout(800)
        submit_saju(page, 1967, 3, 8, 10, 0, "male")
        page.evaluate("() => document.getElementById('rtabbtn-deep').click()"); page.wait_for_timeout(350)
        page.evaluate("() => { const d = document.getElementById('card-manseryeok'); if (d) d.open = true; }"); page.wait_for_timeout(250)
        man = page.evaluate("() => (document.getElementById('solo-manseryeok') || {}).innerText || ''")
        check_b("/saju 10:00 → 만세력 표 '양력 생일 1967년 3월 8일 · 10시 00분' (9시 아님)",
                "1967년 3월 8일 · 10시 00분" in man and "9시 00분" not in man, man[:120])
        page.goto(base + "/?tab=saju", wait_until="load"); page.wait_for_timeout(1000)
        t1 = page.evaluate("() => document.getElementById('connectTitle').textContent")
        page.select_option("#selGender", "female"); page.wait_for_timeout(900)
        d2 = page.evaluate("""() => ({ title: document.getElementById('connectTitle').textContent,
          saju: JSON.parse(localStorage.getItem('saju_profile_v1') || 'null'),
          tarot: JSON.parse(localStorage.getItem('tarot_birth_profile') || 'null') })""")
        check_b("대문으로 이어받기: /saju 10:00 → '10시 00분' → 성별만 바꿔도 '10시 00분' (예전엔 09시로 덮였다)",
                "10시 00분" in t1 and "10시 00분" in d2["title"] and "09시" not in d2["title"]
                and d2["saju"]["hh"] == 10 and d2["tarot"]["h"] == 10, (t1, d2))
        ctx.close()

        # ==================================================================
        print("--- 6-D. 12월 '올해'=2027 표기 → '2027년 새해' / 1월엔 '올해' ---")
        # ==================================================================
        ctx = new_ctx(browser, 390, 844, seed=None, fixed_ms=FIXED_DEC_MS)
        page = ctx.new_page(); attach(page)
        page.goto(base + "/saju", wait_until="load"); page.wait_for_timeout(800)
        submit_saju(page, 1967, 3, 8, 11, 0, "male")
        dec = page.evaluate("""() => {
          const g = document.getElementById('glance-card') || document.getElementById('card-glance');
          const card = document.getElementById('card-glance');
          const rows = [...card.querySelectorAll('.glance__row')].map(r => ({
            label: (r.querySelector('.glance__label') || {}).textContent || '',
            value: (r.querySelector('.glance__value') || {}).textContent || '' }));
          return { eyebrow: document.getElementById('glance-eyebrow').textContent,
                   title: document.getElementById('glance-title').textContent,
                   text: card.innerText, rows };
        }""")
        labels = [r["label"] for r in dec["rows"]]
        check_b("2026-12-28: 라벨 '2027년 새해의 세운' · '2027년 새해의 결' (제목·eyebrow 는 2027년 세운)",
                "2027년 새해의 세운" in labels and "2027년 새해의 결" in labels
                and "2027년 세운" in dec["eyebrow"] and "2027 丁未년 한눈에" in dec["title"], labels)
        check_b("2026-12-28: 요약 카드 안에 '올해의 세운'·'올해의 결'·'올해는' 없음",
                "올해의 세운" not in dec["text"] and "올해의 결" not in dec["text"] and "올해는" not in dec["text"],
                dec["text"][:200])
        shot(page, "v94_2_saju_glance_dec2026_390.png")
        if shots:
            page.locator("#card-glance").screenshot(path=os.path.join(shots, "v94_2_glance_dec2026_card.png"))
        ctx.close()

        ctx = new_ctx(browser, 390, 844, seed=None, fixed_ms=FIXED_JAN_MS)
        page = ctx.new_page(); attach(page)
        page.goto(base + "/saju", wait_until="load"); page.wait_for_timeout(800)
        submit_saju(page, 1967, 3, 8, 11, 0, "male")
        jan = page.evaluate("""() => {
          const card = document.getElementById('card-glance');
          return { rows: [...card.querySelectorAll('.glance__row')].map(r => (r.querySelector('.glance__label') || {}).textContent || ''),
                   text: card.innerText };
        }""")
        check_b("2027-01-05: 같은 화면이 자동으로 '올해의 세운' · '올해의 결' 로 바뀐다(동적 연도 처리)",
                "올해의 세운" in jan["rows"] and "올해의 결" in jan["rows"]
                and "2027년 새해의" not in jan["text"], jan["rows"])
        ctx.close()

        # ==================================================================
        print("--- 6-E. 조자시·야자시 — 엔진 계산 vs 안내 ---")
        # ==================================================================
        ctx = new_ctx(browser, 700, 900, seed=None)
        page = ctx.new_page(); attach(page)
        page.goto(base + "/saju", wait_until="load"); page.wait_for_timeout(800)
        eng = page.evaluate("""async () => {
          const m = await import('./manseryeok.js');
          const mk = (h, mi, j) => m.computeSaju({ year: 1967, month: 3, day: 8, hour: h, minute: mi, calendar: 'solar', jasiMode: j });
          const a = mk(23, 30, 'josi'), b = mk(23, 30, 'yaja');
          const c = mk(0, 30, 'josi'), d = mk(0, 30, 'yaja');
          const e = mk(1, 0, 'josi'), f = mk(23, 0, 'josi'), g = mk(0, 59, 'josi');
          return { josi2330: a.pillars.day.text, yaja2330: b.pillars.day.text,
                   josi0030: c.pillars.day.text, yaja0030: d.pillars.day.text,
                   b1: e.pillars.time.branchKo, b23: f.pillars.time.branchKo, b0059: g.pillars.time.branchKo };
        }""")
        check_b("엔진: 23:30 조자시=다음 날 일진 · 야자시=당일 일진 (두 값이 다르다)",
                eng["josi2330"] != eng["yaja2330"], eng)
        check_b("엔진: 00:30 은 조자시·야자시 결과가 같다(안내 '새벽 0시~0시 59분은 어느 기준이든 같아요'와 일치)",
                eng["josi0030"] == eng["yaja0030"], eng)
        check_b("엔진: 23시·00시 59분은 자시, 01시는 축시(안내 '시주 자시는 밤 11시~새벽 0시 59분, 새벽 1시부터 축시'와 일치)",
                eng["b23"] == "자" and eng["b0059"] == "자" and eng["b1"] == "축", eng)

        # /saju 폼 안내(펼친 상태)
        page.evaluate("() => { const d = document.querySelector('details.advanced'); if (d) d.open = true; }")
        page.wait_for_timeout(200)
        adv = page.evaluate("() => (document.querySelector('details.advanced') || {}).innerText || ''")
        check_b("/saju 자시 기준 펼침: '밤 11시대(23시~23시 59분)' 질문 · 조자시/야자시 문구 · '새벽 1시부터는 축시' 안내",
                "밤 11시대(23시~23시 59분)에 태어나셨나요?" in adv
                and "조자시는 밤 11시부터, 야자시는 자정(0시)부터 다음 날 일진으로 봅니다." in adv
                and "새벽 1시부터는 축시" in adv, adv[:200])
        ctx.close()

        # 대문: 저장된 자시 기준에 따라 안내 문장이 달라진다
        for jasi, want_badge, want_note, not_note in [
            ("josi", "조자시 기본 · 서울 지역시(-32분) 미보정 기준", "지금은 조자시(밤 11시부터 다음 날 일진) 기준이에요.", "지금은 야자시"),
            ("yaja", "야자시 기준 · 서울 지역시(-32분) 미보정 기준", "지금은 야자시(자정부터 다음 날 일진) 기준이에요.", "지금은 조자시"),
        ]:
            seed = {
                "tarot_birth_profile": json.dumps({"y": 1990, "m": 5, "d": 15, "h": 23, "mi": 30, "cal": "solar", "g": "male"}),
                "saju_profile_v1": json.dumps({"v": 1, "y": 1990, "m": 5, "d": 15, "hh": 23, "mm": 30, "g": "male",
                                               "cal": "solar", "leap": False, "jasi": jasi, "name": "테스트"}, ensure_ascii=False),
                "saju-install-banner-hidden": "1",
            }
            ctx = new_ctx(browser, 390, 844, seed=seed)
            page = ctx.new_page(); attach(page)
            page.goto(base + "/?tab=saju", wait_until="load"); page.wait_for_timeout(900)
            d = page.evaluate("""() => ({ note: document.getElementById('sajuPrecNote').textContent,
              cal: (document.querySelector('#sajuBadge .sb-cal') || {}).textContent || '',
              pills: (document.querySelector('#sajuBadge .sb-pillars') || {}).textContent || '',
              hour: document.getElementById('selHour').options[document.getElementById('selHour').selectedIndex].textContent })""")
            check_b(f"대문(jasi={jasi}): 입력 안내 '여기는 조자시' 고정 문구가 실제 기준과 일치({want_note[:12]}…)",
                    want_note in d["note"] and not_note not in d["note"] and "시진(두 시간 묶음)" in d["note"], d["note"])
            check_b(f"대문(jasi={jasi}): 배지 기준 줄 '{want_badge[:10]}…' · 시각 24시간 선택칸 '23시 (자시)'",
                    want_badge in d["cal"] and d["hour"] == "23시 (자시)", (d["cal"], d["hour"]))
            ctx.close()

        # 2027 가족 폼: 저장된 내 사주가 야자시면 같은 자시 기준으로 계산
        seed_y = {
            "tarot_birth_profile": json.dumps({"y": 1990, "m": 5, "d": 15, "h": 23, "mi": 30, "cal": "solar", "g": "male"}),
            "saju_profile_v1": json.dumps({"v": 1, "y": 1990, "m": 5, "d": 15, "hh": 23, "mm": 30, "g": "male",
                                           "cal": "solar", "leap": False, "jasi": "yaja", "name": "테스트"}, ensure_ascii=False),
            "saju-install-banner-hidden": "1",
        }
        ctx = new_ctx(browser, 390, 844, seed=seed_y)
        page = ctx.new_page(); attach(page)
        page.goto(base + "/?mode=2027", wait_until="load"); page.wait_for_timeout(1200)
        exp = page.evaluate("""() => {
          const a = window.NewYear2027Raw({ y: 1990, m: 5, d: 15, h: 23, mi: 0, cal: 'solar', g: 'male', jasi: 'yaja' });
          const b = window.NewYear2027Raw({ y: 1990, m: 5, d: 15, h: 23, mi: 0, cal: 'solar', g: 'male', jasi: 'josi' });
          return { yaja: a.pillarsText, josi: b.pillarsText };
        }""")
        page.locator("#nyFamily").scroll_into_view_if_needed(); page.locator("#nyFamily").click(); page.wait_for_timeout(350)
        opts = page.evaluate("""() => ({ n: document.getElementById('nyHour').options.length,
          ten: (document.querySelector('#nyHour option[value="10"]') || {}).textContent || '',
          twentyThree: (document.querySelector('#nyHour option[value="23"]') || {}).textContent || '' })""")
        check_b("2027 가족 폼 시각도 24시간(모름+24=25개) · value 10='10시 (사시)' · value 23='23시 (자시)'",
                opts["n"] == 25 and opts["ten"] == "10시 (사시)" and opts["twentyThree"] == "23시 (자시)", opts)
        page.select_option("#nyYear", "1990"); page.select_option("#nyMonth", "5"); page.select_option("#nyDay", "15")
        page.select_option("#nyHour", "23"); page.select_option("#nyGender", "male")
        page.locator("#nyGo").scroll_into_view_if_needed(); page.locator("#nyGo").click(); page.wait_for_timeout(800)
        guest = page.evaluate("() => document.getElementById('nyOut').innerText")
        yaja_day = re.search(r"일 (..)", exp["yaja"]).group(1) if re.search(r"일 (..)", exp["yaja"]) else ""
        josi_day = re.search(r"일 (..)", exp["josi"]).group(1) if re.search(r"일 (..)", exp["josi"]) else ""
        check_b("2027 가족 폼(같은 생일·23시): 저장된 야자시 기준(일진 승계)으로 계산 — 조자시 일진이 아니다",
                yaja_day != josi_day and "일주 " + yaja_day + "일" in guest and "일주 " + josi_day + "일" not in guest,
                (yaja_day, josi_day, guest[:120]))
        ctx.close()

        # ==================================================================
        print("--- 6-F. 용신 표기 일치 (대문 사주 풀이 · /saju · AI 근거) ---")
        # ==================================================================
        # /saju: 용신이 가리키는 기운이 모든 영역에서 같다(단일 출처)
        ctx = new_ctx(browser, 390, 844, seed=None)
        page = ctx.new_page(); attach(page)
        page.goto(base + "/saju", wait_until="load"); page.wait_for_timeout(800)
        submit_saju(page, 1967, 3, 8, 11, 0, "male")
        page.evaluate("() => document.getElementById('rtabbtn-deep').click()"); page.wait_for_timeout(350)
        page.evaluate("() => { const d = document.getElementById('card-manseryeok'); if (d) d.open = true; }")
        page.evaluate("() => document.querySelectorAll('details').forEach(d => d.open = true)"); page.wait_for_timeout(250)
        sj = page.evaluate("""async () => {
          const m = await import('./manseryeok.js');
          const r = m.computeSaju({ year: 1967, month: 3, day: 8, hour: 11, minute: 0, calendar: 'solar', jasiMode: 'josi' });
          const a = m.analyzeChart(r, { gender: 'male', currentYear: 2027 });
          const summary = document.getElementById('solo-summary').textContent;
          const total = document.getElementById('solo-total-list').innerText;
          const deep = document.getElementById('rtab-deep').innerText;
          const man = document.getElementById('solo-manseryeok').innerText;
          const card = document.getElementById('card-yongsin') ? document.getElementById('card-yongsin').innerText : '';
          return { ys: a.yongsin.yongsin, gs: a.yongsin.gisin, summary, total, deep, man, card };
        }""")
        ys_txt = "·".join(sj["ys"]); gs_txt = "·".join(sj["gs"])
        check_b("/saju 단일 출처: analyzeChart 용신 = 금·토 · 기신 = 화·목",
                ys_txt == "금·토" and gs_txt == "화·목", (ys_txt, gs_txt))
        check_b("/saju 요약 한 줄: '나를 채우는 기운 금·토' (쇠(金)·흙(土) 표기 아님)",
                f"나를 채우는 기운 {ys_txt}" in sj["summary"] and "쇠(金)·흙(土)" not in sj["summary"], sj["summary"])
        check_b("/saju 총평: '힘이 되는 기운은 금·토, 조심할 기운은 화·목이에요.'",
                f"힘이 되는 기운은 {ys_txt}, 조심할 기운은 {gs_txt}이에요." in sj["total"], sj["total"][:200])
        check_b("/saju 심화: '힘이 되는 기운(용신)은 금·토' · '조심할 기운(기신) 화·목' · 만세력 표 '용신 금·토 · 희신 없음 · 기신 화·목'",
                f"힘이 되는 기운(용신)은 {ys_txt}" in sj["deep"]
                and f"힘이 되는 기운(용신)은 {ys_txt} · 조심할 기운(기신) {gs_txt}" in sj["deep"].replace("\n", " ")
                and f"용신 {ys_txt} · 희신 없음 · 기신 {gs_txt}" in sj["man"], "")
        check_b("/saju: 화면 어디에도 '용신'을 첫 기운만으로 적은 곳 없다 ('용신은 금이'·'용신 금 ·' 없음)",
                "용신)은 금이" not in sj["deep"] and "용신 금 ·" not in sj["deep"] and "용신 금," not in sj["deep"], "")
        shot(page, "v94_2_saju_deep_yongsin_390.png")
        ctx.close()

        # 대문 사주 탭(질문·카드 3장 결과): 배지 = 풀이 줄 = 통합 근거
        ctx = browser.new_context(viewport={"width": 700, "height": 900}, locale="ko-KR", timezone_id="Asia/Seoul")
        ctx.add_init_script(init_script(SEED_1967, FIXED_DEC_MS))
        page = ctx.new_page(); attach(page)
        page.goto(base + "/?tab=tarot", wait_until="load"); page.wait_for_timeout(1200)
        page.locator("#qInput").fill("요즘 하는 일을 계속 이어가도 될까요?")
        page.locator("#qSubmit").click()
        page.wait_for_function("() => document.querySelectorAll('#fan .fan-card').length === 12", timeout=8000)
        page.wait_for_timeout(300)
        page.locator("#autoDrawBtn").click()
        page.wait_for_selector("#result:not([hidden])", timeout=8000)
        page.wait_for_timeout(3500)
        page.locator("#itabSaju").click(); page.wait_for_timeout(1200)
        sj_tab = page.evaluate("""() => {
          const badge = (document.querySelector('#sajuBadge .sb-lack') || {}).textContent || '';
          /* 사주 탭의 질문 풀이는 #sajuAskZone 안에 그려진다(종합·타로 탭은 #result) */
          const zone = document.getElementById('sajuAskZone');
          const stage = (zone && (zone.querySelector('.rstage--saju') || (zone.innerText.trim() ? zone : null)))
            || [...document.querySelectorAll('#result .rstage')].find(s => s.classList.contains('rstage--saju')) || null;
          const lead = stage ? ((stage.querySelector('.rstage-lead') || {}).textContent || '') : '';
          const rows = stage ? [...stage.querySelectorAll('.sj-row')].map(r => ({
            k: ((r.querySelector('.sj-k') || {}).textContent || '').trim(),
            t: ((r.querySelector('.sj-t') || {}).innerText || '').trim() })) : [];
          const row = rows.find(r => r.k.includes('용신')) || null;
          const fill = rows.find(r => r.k.includes('채우는 법')) || null;
          return { badge, lead, row, fill, text: stage ? stage.innerText : '', zoneHidden: zone ? zone.hidden : null };
        }""")
        check_b("대문 사주 탭 배지: '힘이 되는 기운(용신)은 금·토예요.'",
                "힘이 되는 기운(용신)은 금·토예요." in sj_tab["badge"], sj_tab["badge"][:80])
        check_b("같은 화면 풀이 머리: '힘이 되는 금·토 기운이 …' (배지와 같은 두 기운)",
                "힘이 되는 금·토 기운이" in sj_tab["lead"], sj_tab["lead"][:160])
        check_b("'힘이 되는 기운(용신)' 줄: '금·토가 내 사주에서 나를 받쳐 주는…' — 첫 기운 '금'만 적지 않는다",
                sj_tab["row"] is not None and sj_tab["row"]["t"].startswith("금·토가 내 사주에서 나를 받쳐 주는 기운이에요.")
                and not sj_tab["row"]["t"].startswith("금이"), sj_tab["row"])
        check_b("'채우는 법' 줄: 용신 두 기운(금·토)의 채우는 법을 모두 보여 준다",
                sj_tab["fill"] is not None and "흰색·은색·회색" in sj_tab["fill"]["t"]
                and "노란색·베이지 소품" in sj_tab["fill"]["t"], (sj_tab["fill"] or {}).get("t", "")[:120])
        if shots:
            zl = page.locator("#sajuAskZone .rstage").first
            if zl.count():
                zl.screenshot(path=os.path.join(shots, "v94_2_index_saju_stage_700.png"))
            page.locator("#sajuPanel").screenshot(path=os.path.join(shots, "v94_2_index_saju_panel_700.png"))
        shot(page, "v94_2_index_saju_tab_700.png")
        page.locator("#itabAll").click(); page.wait_for_timeout(1200)
        fuse = page.evaluate("() => (document.querySelector('#result .rstage--fuse') || {}).innerText || ''")
        check_b("통합 풀이 근거 '힘 되는 금·토 기운' (첫 기운만 '금' 아님)",
                "힘 되는 금·토 기운" in fuse and "힘 되는 금 기운" not in fuse, fuse[:200])
        shot(page, "v94_2_index_fuse_700.png")
        ctx.close()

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
