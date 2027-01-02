#!/usr/bin/env python3
"""v93 검증 — 한 줄 결론(한 줄 직언) 문장 중간 절단 근본 제거 (로컬 브랜치 feat/v93-verdict-no-midcut).

정적:
  sw.js CACHE_NAME = 'saju-web-v96.4' · index.html/saju.html 푸터 v93 · README v93 절
  index.html — compactVerdictLine 이 괄호 밖 첫 문장(v92FirstSentenceCut)을 통째로 유지 ·
               괄호 짝 도우미(v93ParensBalanced) · aiVerdictLine 글자 수 상한 slice(0, 300) 없음
               · v92ClauseCut · v92BadTailStart · V92_ORPHAN_MODS · v84Boundaries · v84ShaveLead 제거
  api/saju.py — _v84_compact_verdict 가 _v92_first_sentence_cut · _v93_parens_balanced 만 사용 ·
                _v92_clause_cut · _v92_bad_tail_start · _V92_ORPHAN_MODS · _v84_boundaries · _v84_shave_lead 제거 ·
                _v83_headline_from_body 글자 수 상한 [:240] 없음 · generate_tarot headline [:140] 없음

단위:
  test/v93_verdict_unit.mjs (node) — brief §3 다섯 문장(a~e) + 회귀 표본
  api._v84_compact_verdict · _v83_headline_from_body — 같은 케이스에서 JS 와 100% 동일
  generate_tarot(stub) — 82자 완드 2 첫 문장 → headline == verdict == 온전한 첫 문장

브라우저(Playwright, stub API, 고정 시계 2026-12-27):
  390×844 · 태블릿 가로 1024×640 에서 종합 탭 한 줄 결론이
  '완드 2(Two of Wands) 정방향이 나와 지금 계약과 이사 같은 … 자리예요.' 첫 문장을 자르지 않고 표시 ·
  여러 줄로 자연스럽게 줄바꿈(줄 상자 ≥ 2 · 넘침 0 · 카드 안) · AI 풀이 본문 첫 문단도 같은 문장 ·
  서버 verdict 경로 · '(금 12%, 토 50%)' 문장 경로 확인 · 콘솔/페이지 오류 0
  캡처 2장 → downloads/saju-v93-preview-20261227/

실행:
    python3 test/verify_v93.py [--shots /workspace/downloads/saju-v93-preview-20261227]
환경변수 CHROME 에 크로미움 실행 파일 경로, NODE 에 node 경로를 줄 수 있다.
"""
from __future__ import annotations

import argparse
import functools
import http.server
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "api"))
os.environ.pop("GEMINI_API_KEY", None)
os.environ.pop("OPENAI_API_KEY", None)
import saju as api  # noqa: E402

failures: list[str] = []
passed = 0


def check(name, ok, detail=""):
    global passed
    if ok:
        passed += 1
    else:
        failures.append(f"{name}{' — ' + str(detail) if detail else ''}")
        print(f"  ✗ {name}" + (f" — {detail}" if detail else ""))


def find_node():
    for cand in (os.environ.get("NODE"), "/workspace/tmpwork/node/bin/node", shutil.which("node")):
        if cand and os.path.exists(cand):
            return cand
    return None


# brief §3 의 다섯 문장
A = "완드 2(Two of Wands) 정방향이 나와 지금 계약과 이사 같은 중대한 일을 앞두고 먼 미래의 계획을 세우며 서서히 방향을 정하는 자리예요."
B = "완드 2 정방향이 나와 지금 계약과 이사 같은 중대한 일을 앞두고 먼 미래의 계획을 세우며 서서히 방향을 정하는 자리예요."
C = "지금 하는 일을 계속할지 이직이나 사업으로 나아갈지는 현재 내 사주가 가진 신약한 기운(금 12%, 토 50%)과 뽑힌 타로 카드의 흐름을 함께 짚어보면 분명해져요."
D = "다만 컵 4(Four of Cups) 정방향이 있어 눈앞에 놓인 제안이나 세부 조건에 마음이 무심해지고 권태를 느끼며..."
E = "완드 4(Four of Wands) 정방향이 나아갈 길로 떠 있어 화관을 쓴 사람들이 기쁘게 모여 있는 그림처럼 튼튼한 건물과 안정된 공간에서 마음 편히 머물 수 있는 결실이 기다리고 있어요."

# ---------------------------------------------------------------------------
# 0. 정적 확인 — 버전 표기 · v93 수정 표시
# ---------------------------------------------------------------------------
sw = (ROOT / "sw.js").read_text(encoding="utf-8")
idx = (ROOT / "index.html").read_text(encoding="utf-8")
saju_html = (ROOT / "saju.html").read_text(encoding="utf-8")
readme = (ROOT / "README.md").read_text(encoding="utf-8")
api_src = (ROOT / "api" / "saju.py").read_text(encoding="utf-8")

print("--- 0. 버전 표기 (v93) · 정적 확인 ---")
check("sw.js CACHE_NAME = 'saju-web-v96.4'", "const CACHE_NAME = 'saju-web-v96.4';" in sw, sw[:120])
check("index.html 푸터에 v96.3 표기", re.search(r"site-foot.*?v96\.4", idx) is not None, "")
check("saju.html 푸터에 v96.3 표기", re.search(r'<footer class="footer">.*?v96\.4', saju_html, re.S) is not None, "")
check("README v93 절 추가", "v93 — 한 줄 결론 문장 중간 절단 근본 제거" in readme and "saju-web-v94" in readme, "")

check("index.html: compactVerdictLine — 괄호 밖 첫 문장(v92FirstSentenceCut) 통째 유지 · v93ParensBalanced",
      "cut = v92FirstSentenceCut(t);" in idx and "function v92FirstSentenceCut(s){" in idx
      and "function v93ParensBalanced(s){" in idx and "v93ParensBalanced(base2)" in idx, "")
check("index.html: 문장 중간 절단 도우미 제거 — v92ClauseCut · v92BadTailStart · V92_ORPHAN_MODS · v84Boundaries · v84ShaveLead · V84_CONNECTIVES · V84_PARTICLES",
      not any(x in idx for x in ("function v92ClauseCut(", "function v92BadTailStart(", "var V92_ORPHAN_MODS",
                                 "function v92OrphanLeadStart(", "function v84Boundaries(", "function v84ShaveLead(",
                                 "var V84_CONNECTIVES", "var V84_PARTICLES", "var V84_LEAD_ADVERBS", "v92ParenDepth(")), "")
check("index.html: aiVerdictLine 글자 수 상한으로 문장을 자르던 slice(0, 300) 제거",
      "slice(0, 300)" not in idx and ".slice(0, 140)" not in idx, "")
check("api/saju.py: _v84_compact_verdict — _v92_first_sentence_cut 통째 유지 · _v93_parens_balanced",
      "cut = _v92_first_sentence_cut(t)" in api_src and "def _v92_first_sentence_cut(" in api_src
      and "def _v93_parens_balanced(" in api_src and "_v93_parens_balanced(base2)" in api_src, "")
check("api/saju.py: 문장 중간 절단 도우미 제거 — _v92_clause_cut · _v92_bad_tail_start · _V92_ORPHAN_MODS · _v84_boundaries · _v84_shave_lead",
      not any(x in api_src for x in ("def _v92_clause_cut(", "def _v92_bad_tail_start(", "_V92_ORPHAN_MODS =",
                                      "def _v92_orphan_lead_start(", "def _v84_boundaries(", "def _v84_shave_lead(",
                                      "_V84_CONNECTIVES =", "_V84_PARTICLES =", "_V84_LEAD_ADVERBS =", "def _v92_paren_depth(")), "")
check("api/saju.py: 글자 수 상한 잘림 제거 — _v83_headline_from_body [:240] · generate_tarot headline [:140]",
      "[:240]" not in api_src and 'state["headline"][:140]' not in api_src, "")

# ---------------------------------------------------------------------------
# 1. 단위 — 프론트(node) · 서버(python) 같은 규칙 100% 일치
# ---------------------------------------------------------------------------
print("--- 1. 한 줄 결론 단위 테스트 (node + python · JS/Python 100% 일치) ---")
node = find_node()
unit = None
if node:
    proc = subprocess.run([node, str(ROOT / "test" / "v93_verdict_unit.mjs")], cwd=str(ROOT),
                          capture_output=True, text=True, timeout=120)
    try:
        unit = json.loads(proc.stdout)
    except Exception:  # noqa: BLE001
        unit = None
    check("node test/v93_verdict_unit.mjs 실행", proc.returncode == 0 and unit is not None, (proc.stderr or proc.stdout)[-400:])
else:
    check("node 실행 파일 찾기", False, "node 없음")

if unit:
    check(f"프론트 단위 테스트 {unit['passed']}건 모두 통과", unit["ok"] and unit["failed"] == 0, unit["failures"])
    cases, js = unit["cases"], unit["js"]

    # brief §3 a~e — JS 결과 직접 확인
    check("a) '완드 2(Two of Wands) 정방향이 나와 …' → '나와 ' 시작 금지 · 완결된 첫 문장 통째 유지",
          js["a"] == A and not js["a"].startswith("나와 ") and js["a"].startswith("완드 2(Two of Wands) 정방향이 나와")
          and js["a"].endswith("자리예요.") and js["a"].count("(") == js["a"].count(")"), js["a"])
    check("b) '완드 2 정방향이 나와 …' → '나와 ' 시작 금지 · 완결된 첫 문장 통째 유지",
          js["b"] == B and not js["b"].startswith("나와 "), js["b"])
    check("c) '(금 12%, 토 50%)과 …' → '토 50%)과'·'가진 ' 시작 금지 · 괄호 짝 완전 · 첫 문장 통째",
          js["c"] == C and not js["c"].startswith("토 ") and not js["c"].startswith("가진 ")
          and js["c"].count("(") == js["c"].count(")") and "(금 12%, 토 50%)" in js["c"], js["c"])
    check("d) '다만 컵 4(Four of Cups) 정방향이 있어 …' → '있어 ' 시작 금지 · 첫 문장 통째",
          js["d"] == D and not js["d"].startswith("있어 ") and js["d"].startswith("다만 컵 4(Four of Cups) 정방향이 있어"), js["d"])
    check("e) '완드 4(Four of Wands) 정방향이 나아갈 길로 떠 있어 …' → '떠 있어 '·'있어 ' 시작 금지 · 첫 문장 통째",
          js["e"] == E and not js["e"].startswith("떠 있어 ") and not js["e"].startswith("있어 "), js["e"])

    # 서버 같은 규칙 + JS 와 100% 동일
    keys = ("a", "b", "c", "d", "e", "short", "decimal", "paren_dot", "live145", "with_ev", "dup", "dup2", "two_sent_long")
    py = {k: api._v84_compact_verdict(cases[k]) for k in keys}
    diff = [(k, py[k], js[k]) for k in keys if py[k] != js[k]]
    check(f"서버 _v84_compact_verdict == 프론트 compactVerdictLine — {len(keys)}건 전부 100% 동일", not diff, diff)
    check("서버: a) '나와 ' 시작 금지 · 첫 문장 통째 유지(82자)", py["a"] == A and len(py["a"]) == 82, py["a"])
    check("서버: b) '나와 ' 시작 금지 · 첫 문장 통째 유지(68자)", py["b"] == B and len(py["b"]) == 68, py["b"])
    check("서버: c) '토 50%)과'·'가진 ' 시작 금지 · 괄호 짝 완전 · 첫 문장 통째(92자)", py["c"] == C and len(py["c"]) == 92, py["c"])
    check("서버: d) '있어 ' 시작 금지 · 첫 문장 통째(68자)", py["d"] == D and len(py["d"]) == 68, py["d"])
    check("서버: e) '떠 있어 '·'있어 ' 시작 금지 · 첫 문장 통째(107자)", py["e"] == E and len(py["e"]) == 107, py["e"])

    # v83 본문 첫 문장 추출 경로
    py_ai_a = api._v84_compact_verdict(api._v83_headline_from_body(cases["v83_body_a"]))
    check("서버 _v83_headline_from_body → _v84_compact_verdict == 프론트 aiVerdictLine (a 문장)",
          py_ai_a == js["ai_a"] == A, (py_ai_a, js["ai_a"]))
    check("서버 _v83_headline_from_body: 긴 첫 문장(82자)을 240자 상한·중간 절단 없이 그대로",
          api._v83_headline_from_body(cases["v83_body_a"]) == A, api._v83_headline_from_body(cases["v83_body_a"]))
    check("서버: 58자 이하 문장은 한 글자도 바꾸지 않음",
          api._v84_compact_verdict(cases["short"]) == cases["short"], api._v84_compact_verdict(cases["short"]))

# ---------------------------------------------------------------------------
# 1b. generate_tarot 경로 (stub) — 완드 2 82자 첫 문장 → headline == verdict == 온전한 문장
# ---------------------------------------------------------------------------
print("--- 1b. generate_tarot(stub) — headline · verdict 온전한 첫 문장 ---")
p_all = json.loads((ROOT / "test" / "fixtures" / "v81_s1_all_payload.json").read_text(encoding="utf-8"))
LONG_BODY = (A + "\n\n" + "둘째 문단입니다. 뽑힌 카드 세 장의 그림과 사주 합충을 겹쳐 풀어 씁니다. " * 12 + "\n\n"
             "한눈에 보기\n시기 · 2027년 1월\n피할 것 · 충동적인 계약\n잡을 것 · 숫자 세 개 확인")
_orig_call = api.call_gemini
_orig_keys = api.gemini_keys


def _fake_v93(prompt, deadline, system=api.SYSTEM_PROMPT, keys=None, temperature=0.68):
    stage = "step" if "3) step — 타로·사주 통합 풀이." in prompt else "weather"
    return json.dumps({"sections": [{"key": stage, "title": "x", "paras": LONG_BODY.split("\n\n")}]},
                      ensure_ascii=False), "stub", 1


api.call_gemini = _fake_v93
api.gemini_keys = lambda: ["stub-key"]
try:
    out_a = api.generate_tarot(json.loads(json.dumps(p_all)), api.TAROT_SYSTEM_PROMPT, time.monotonic() + 30)
finally:
    api.call_gemini = _orig_call
    api.gemini_keys = _orig_keys
check("generate_tarot(stub): headline == verdict == 완드 2 첫 문장 그대로(82자 · '나와 ' 시작 아님)",
      out_a.get("headline") == A and out_a.get("verdict") == A, (out_a.get("headline"), out_a.get("verdict")))
check("generate_tarot(stub): headline 140자 상한 잘림 없음 · AI 본문 첫 문단은 원문 그대로",
      (out_a.get("headline") or "").endswith("자리예요.") and A in ((out_a.get("sections") or [{}])[0].get("body") or ""), "")

# ---------------------------------------------------------------------------
# 2. 브라우저(Playwright, stub API) — 390×844 · 1024×640
# ---------------------------------------------------------------------------
try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover
    print("playwright 가 필요합니다:  pip install playwright")
    sys.exit(1)

FIXED_MS = 1798312200000   # 2026-12-27 04:10 KST
GLANCE_TAIL = "\n\n한눈에 보기\n시기 · 2027년 1월\n피할 것 · 충동적인 계약\n잡을 것 · 숫자 세 개 확인"
FILLER = " 둘째 문단은 카드 그림과 사주 합충을 풀어 씁니다. 근거를 더해 분량을 채웁니다." * 8


class LocalHandler(http.server.SimpleHTTPRequestHandler):
    mode = "front_a"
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
        mode = LocalHandler.mode
        sent = C if mode == "front_c" else A

        def sec(key, text):
            return {"key": key, "title": {"mirror": "타로 풀이", "weather": "사주 풀이", "step": "타로·사주 통합 풀이"}.get(key, key),
                    "body": text}

        secs = [sec(k, sent + "\n\n" + FILLER + GLANCE_TAIL) for k in stages]
        out = {"source": "stub", "mode": "tarot", "sections": secs}
        if mode in ("server_a", "server_c"):
            v = api._v84_compact_verdict(sent)
            out["headline"] = v
            out["verdict"] = v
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


def seed_for(y, m, d, hh, g="male"):
    return {
        "tarot_birth_profile": json.dumps({"y": y, "m": m, "d": d, "h": hh, "cal": "solar", "g": g}),
        "saju_profile_v1": json.dumps({"v": 1, "y": y, "m": m, "d": d, "hh": hh, "mm": None, "g": g,
                                       "cal": "solar", "leap": False, "jasi": "josi", "name": "성민"}, ensure_ascii=False),
        "saju-install-banner-hidden": "1",
    }


READING = {"id": "v93c", "ts": 1798300000000, "mode": "ask", "q": "지금 계약하고 이사해도 될까요?",
           "topic": "move", "topicKey": "move", "topicLabel": "계약·이사",
           "items": [{"n": 22, "rev": False}, {"n": 10, "rev": False}, {"n": 19, "rev": True}]}
SEED = dict(seed_for(1967, 3, 8, 11))
SEED["tarot_reading_v93c"] = json.dumps(READING, ensure_ascii=False)

ZONE_INFO = r"""() => {
  const nrm = (s) => String(s || '').replace(/\s+/g, ' ').trim();
  const de = document.documentElement;
  const r = document.getElementById('result');
  const vl = r.querySelector('[data-verdict-line]');
  const card = document.getElementById('verdictCard');
  const ai = r.querySelector('.tr-ai[data-ai="step"]');
  const aiP = ai ? [...ai.querySelectorAll('.tr-ai__body p')].filter(p => p.getBoundingClientRect().height > 0) : [];
  let lineRects = 0, cs = null;
  if (vl) {
    const rg = document.createRange(); rg.selectNodeContents(vl);
    lineRects = [...rg.getClientRects()].filter(x => x.width > 1 && x.height > 1).length;
    cs = getComputedStyle(vl);
  }
  const vr = vl ? vl.getBoundingClientRect() : null, cr = card ? card.getBoundingClientRect() : null;
  const over = [...document.querySelectorAll('body *')].filter((e) => {
    const b = e.getBoundingClientRect(); const st = getComputedStyle(e);
    if (b.width <= 0 || b.height <= 0 || st.visibility === 'hidden' || st.display === 'none' || st.position === 'fixed') return false;
    return b.right > de.clientWidth + 0.5;
  }).slice(0, 6).map((e) => ({ tag: e.tagName, id: e.id, cls: String(e.className || '').slice(0, 30), right: Math.round(e.getBoundingClientRect().right) }));
  return {
    verdict: nrm(vl ? vl.textContent : ''),
    vlScroll: vl ? vl.scrollWidth : 0, vlClient: vl ? vl.clientWidth : 0,
    vlW: vr ? Math.round(vr.width) : 0, vlH: vr ? Math.round(vr.height) : 0,
    cardL: cr ? Math.round(cr.left) : 0, cardR: cr ? Math.round(cr.right) : 0,
    lineRects,
    ws: cs ? cs.whiteSpace : '', clamp: cs ? (cs.webkitLineClamp || cs.lineClamp || 'none') : '',
    aiText: ai ? nrm(ai.innerText).slice(0, 400) : '', aiVisible: !!(ai && !ai.hidden && aiP.length),
    aiP0: aiP[0] ? nrm(aiP[0].textContent) : '',
    iw: de.clientWidth, sw: de.scrollWidth, over,
    pend: r.classList.contains('is-fresh-pending'), hidden: r.hidden,
  };
}"""


def scroll_to(page, sel, offset=140):
    page.evaluate("""(a) => { const e = document.querySelector(a.sel); if (!e) return;
      const y = e.getBoundingClientRect().top + (window.pageYOffset || 0) - a.offset;
      window.scrollTo({ top: Math.max(0, y), behavior: 'instant' }); }""", {"sel": sel, "offset": offset})
    page.wait_for_timeout(350)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", default=os.environ.get("V93_SHOTS", ""))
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

    def make_ctx(browser, w, h):
        mob = w < 600
        ctx = browser.new_context(viewport={"width": w, "height": h}, locale="ko-KR", timezone_id="Asia/Seoul",
                                  device_scale_factor=2 if mob else 1, is_mobile=True, has_touch=True)
        ctx.add_init_script("""(() => {
          try {
            const RealDate = Date, fixedMs = %d;
            class MockDate extends RealDate {
              constructor(...a) { if (a.length === 0) super(fixedMs); else super(...a); }
              static now() { return fixedMs; }
            }
            window.Date = MockDate;
            const seed = %s;
            for (const [k, v] of Object.entries(seed)) localStorage.setItem(k, v); const __rk = Object.keys(seed).find(k => k.indexOf('tarot_reading_') === 0); if (__rk) sessionStorage.setItem('saju_session_reading_v1', __rk.slice(14));
          } catch (e) {}
        })();""" % (FIXED_MS, json.dumps(SEED, ensure_ascii=False)))
        return ctx

    def attach(page):
        page.on("console", lambda m: console_errors.append(m.text[:300]) if m.type == "error" else None)
        page.on("pageerror", lambda e: page_errors.append(str(e)[:300]))

    def open_all(browser, w, h, mode):
        LocalHandler.mode = mode
        LocalHandler.calls = []
        c = make_ctx(browser, w, h)
        p = c.new_page()
        attach(p)
        p.goto(base + "/?tab=all", wait_until="load")
        p.wait_for_function("""() => { const r = document.getElementById('result'); const vl = r.querySelector('[data-verdict-line]');
          const ai = r.querySelector('.tr-ai[data-ai="step"]');
          const ps = ai ? [...ai.querySelectorAll('.tr-ai__body p')].filter(p => p.getBoundingClientRect().height > 0) : [];
          return !!(!r.hidden && vl && !r.classList.contains('is-fresh-pending') && !vl.classList.contains('is-loading')
            && vl.textContent.trim() && vl.textContent.indexOf('불러오는 중') === -1 && ai && !ai.hidden && !ai.classList.contains('is-loading') && ps.length > 0); }""",
                             timeout=15000)
        p.wait_for_timeout(350)
        return c, p, p.evaluate(ZONE_INFO)

    with sync_playwright() as pw:
        launch_kw = {"args": ["--no-sandbox", "--disable-gpu", "--hide-scrollbars"]}
        if chrome:
            launch_kw["executable_path"] = chrome
        browser = pw.chromium.launch(**launch_kw)

        # ==================================================================
        print("--- 2. 브라우저 — 한 줄 결론 완드 2 문장(82자) 자연 줄바꿈 (390×844 · 1024×640) ---")
        # ==================================================================
        for (w, h, fname, label) in ((390, 844, "v93_verdict_mobile_390x844.png", "390×844"),
                                      (1024, 640, "v93_verdict_tablet_1024x640.png", "1024×640 태블릿 가로")):
            ctx, page, info = open_all(browser, w, h, "front_a")
            v = info["verdict"]
            check_b(f"{label}: 한 줄 결론 == 완드 2 첫 문장 그대로(82자) · '나와 ' 시작 아님 · 잘림 0",
                    v == A and not v.startswith("나와 ") and v.startswith("완드 2(Two of Wands) 정방향이 나와")
                    and v.endswith("서서히 방향을 정하는 자리예요.") and info["vlScroll"] <= info["vlClient"] + 1,
                    (len(v), v[:90], info["vlScroll"], info["vlClient"]))
            check_b(f"{label}: 한 줄 결론이 여러 줄로 자연 줄바꿈(줄 상자 ≥ 2 · 높이 > 60px) · nowrap/clamp 아님",
                    info["lineRects"] >= 2 and info["vlH"] > 60 and info["ws"] != "nowrap" and info["clamp"] in ("none", "", None),
                    (info["lineRects"], info["vlH"], info["ws"], info["clamp"]))
            check_b(f"{label}: 카드·화면 가로 넘침 0 (card {info['cardL']}~{info['cardR']} ≤ {info['iw']} · scrollWidth {info['sw']})",
                    info["sw"] <= info["iw"] and info["cardL"] >= 0 and info["cardR"] <= info["iw"] and info["over"] == [],
                    (info["sw"], info["iw"], info["cardL"], info["cardR"], info["over"]))
            check_b(f"{label}: AI 풀이 본문 첫 문단도 같은 첫 문장으로 시작(중간 절단 0)",
                    info["aiVisible"] and info["aiP0"].startswith(A), (info["aiVisible"], info["aiP0"][:60]))
            scroll_to(page, "#verdictCard", 130)
            shot(page, fname)
            ctx.close()

        # ==================================================================
        print("--- 3. 서버 verdict 경로 · 괄호 문장(c) 경로 ---")
        # ==================================================================
        ctx, page, info = open_all(browser, 390, 844, "server_a")
        check_b("390×844 서버 verdict 경로: 표시 문장 == 서버 _v84_compact_verdict(완드 2 문장) == A",
                info["verdict"] == api._v84_compact_verdict(A) == A, info["verdict"])
        ctx.close()

        ctx, page, info = open_all(browser, 390, 844, "front_c")
        vc = info["verdict"]
        check_b("390×844 '(금 12%, 토 50%)' 문장: '토 50%)과'·'가진 ' 시작 아님 · 괄호 온전 · 첫 문장 통째",
                vc == C and "(금 12%, 토 50%)" in vc and not vc.startswith("토 ") and not vc.startswith("가진 ")
                and info["vlScroll"] <= info["vlClient"] + 1 and info["sw"] <= info["iw"], (len(vc), vc[:90]))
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
