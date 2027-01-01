#!/usr/bin/env python3
"""v81 검증 — 풀이 품질 개편(다섯 칸·괄호 근거·한 줄 결론 동기화·이전 풀이 즉시 비움·단일 아이콘).

정적:
  api/saju.py — V81_STYLE_SYSTEM · 다섯 칸 소제목 · _v81_ask_block · _v81_verdict_from_body ·
                괄호 근거 보호(_plain_words_keep_evidence) · V75 주제어 '직업' · 기존 가드레일 유지
  index.html — 한 줄 결론 = AI '▸ 한 줄 판정'(고정 템플릿 제거·로딩 문구) · ✦ 배지 · is-fresh-pending
브라우저(stub API):
  한 줄 결론 동기화 · 로딩 문구 · ✦ 배지(타로/종합 단독) · 질문 변경 즉시 이전 풀이 비움 · 주제어 '직업' 감지

실행:
    python3 test/verify_v81.py
"""
from __future__ import annotations

import functools
import http.server
import json
import os
import re
import sys
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "api"))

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


idx = (ROOT / "index.html").read_text(encoding="utf-8")
api_src = (ROOT / "api" / "saju.py").read_text(encoding="utf-8")
sw = (ROOT / "sw.js").read_text(encoding="utf-8")
saju_html = (ROOT / "saju.html").read_text(encoding="utf-8")

print("--- 0. 버전 표기 (v81) ---")
check("sw.js CACHE_NAME = 'saju-web-v96.2'", "const CACHE_NAME = 'saju-web-v96.2';" in sw, sw[:120])
check("sw.js 예전 이름(saju-web-v79·v80·v81) 없음", "saju-web-v79" not in sw and "saju-web-v80" not in sw and "saju-web-v81" not in sw, "")
check("index.html 푸터에 v96.2 표기", re.search(r"site-foot.*?v96\.2", idx) is not None, "")
check("saju.html 푸터에 v96.2 표기", re.search(r'<footer class="footer">.*?v96\.2', saju_html, re.S) is not None, "")

print("--- A. api/saju.py (v81 프롬프트·검증) ---")
check("V81_STYLE_SYSTEM 정의 + TAROT_SYSTEM_PROMPT 35번으로 추가",
      "V81_STYLE_SYSTEM = (" in api_src and '"35. " + V81_STYLE_SYSTEM' in api_src)
check("다섯 칸 소제목 상수",
      all(x in api_src for x in ['V81_H1 = "▸ 한 줄 판정"', 'V81_H2 = "▸ 겉과 속 (가려운 곳 콕)"',
                                 'V81_H3_BOTH = "▸ 근거 (사주 명식 · 타로 카드)"', 'V81_H4 = "▸ 시기 · 절대 피할 함정"',
                                 'V81_H5 = "▸ 딱 1가지 행동 & 따뜻한 한마디"']))
check("흐린 표현 금지 목록(할 수 있습니다 등) V81_STYLE_SYSTEM 에 있음",
      "~할 수 있습니다" in api_src and "잘 살펴보시면 좋을 것 같아요" in api_src and "딱 잘라" in api_src)
check("기존 정확도 가드레일 유지(V70_NO_FABRICATION·REALITY_CHECK·NO_CONTRADICTION·GANZHI_GUARD·TENSE)",
      all(x in api_src for x in ["V70_NO_FABRICATION = (", "V70_REALITY_CHECK = (", "V70_NO_CONTRADICTION = (",
                                 "V71_GANZHI_GUARD = (", "V72_TENSE_SYSTEM = ("])
      and all(x in api_src for x in ['"- " + V70_NO_FABRICATION', '"- " + V70_REALITY_CHECK',
                                     '"- " + V70_NO_CONTRADICTION', '"- [v71] " + V71_GANZHI_GUARD']))
check("_v81_ask_block / _v81_verdict_from_body / _plain_words_keep_evidence 정의",
      all(x in api_src for x in ["def _v81_ask_block(", "def _v81_verdict_from_body(", "def _plain_words_keep_evidence("]))
check("generate_tarot: verdict → headline 동기화 · 괄호 근거 보호 호출",
      '_v81_verdict_from_body(sec["body"])' in api_src and "_plain_words_keep_evidence(_body)" in api_src
      and '_verdicts.get("step") or _verdicts.get("mirror")' in api_src)
check("V75 주제어에 직업·일자리·전직 추가(서버)",
      '"직장", "직업", "일자리", "전직", "해고", "권고사직"' in api_src)

# ---- 실제 payload fixture 로 프롬프트 구성 ----
os.environ.pop("GEMINI_API_KEY", None)
os.environ.pop("OPENAI_API_KEY", None)
import saju as api  # noqa: E402

FIX = ROOT / "test" / "fixtures"
p_all = json.loads((FIX / "v81_s1_all_payload.json").read_text(encoding="utf-8"))
p_saju = json.loads((FIX / "v81_s1_saju_payload.json").read_text(encoding="utf-8"))
p_tarot = json.loads((FIX / "v81_s1_tarot_payload.json").read_text(encoding="utf-8"))
pr_all = api.build_tarot_prompt(p_all, ["step"])
pr_saju = api.build_tarot_prompt(p_saju, ["weather"])
pr_tarot = api.build_tarot_prompt(p_tarot, ["mirror"])
H = ["한눈에 보기", "시기 · ...", "피할 것 · ...", "잡을 것 · ..."]
V81_OLD_HEADINGS = ["▸ 한 줄 판정", "▸ 겉과 속 (가려운 곳 콕)", "▸ 시기 · 절대 피할 함정", "▸ 딱 1가지 행동 & 따뜻한 한마디"]
# v83 — 다섯 칸 소제목을 페지하고 이야기체 + '한눈에 보기' 로 바뀌었지만, 단 경계·금지 원칙은 그대로다.
check("종합(step) 프롬프트: v83 이야기체 + 한눈에 보기 (▸ 다섯 칸 소제목 폐지)",
      all(h in pr_all for h in H) and "v83 직언 서사" in pr_all and all(x not in pr_all for x in V81_OLD_HEADINGS))
check("사주(weather) 프롬프트: 사주 단 경계 · 카드 이야기 금지 유지 (v83)",
      "카드 이야기는 한 마디도 하지 않습니다" in pr_saju and "v83 직언 서사" in pr_saju and all(h in pr_saju for h in H))
check("타로(mirror) 프롬프트: 타로 단 경계 · 사주 언급 금지 유지 (v83)",
      "사주·오행·일간" in pr_tarot and "v83 직언 서사" in pr_tarot and all(h in pr_tarot for h in H))
check("옛 '350~450자' 문단 지시가 v81 프롬프트에 남지 않음",
      "350~450자 내외입니다" not in pr_all and "350~450자 내외입니다" not in pr_saju)
check("좋은 달 두 곳·조심할 달 두 곳 모두 + 시작일 '부터' + 오늘 날짜 규칙",
      ("좋은 달 두 곳과 조심할 달 두 곳" in pr_all or "좋은 달 두 곳·조심할 달 두 곳" in pr_all)
      and "시작일을 '이후'로 쓰지 않고" in pr_all and "오늘'은 위 [오늘]에 적힌 날짜 하나뿐" in pr_all or "오늘'은 [오늘]에 적힌 날짜 하나뿐" in pr_all)
check("V81_STYLE_SYSTEM 이 실제 요청 시스템 프롬프트에 포함", "v81 풀이 품질 원칙" in api.TAROT_SYSTEM_PROMPT)
check("today 주제·신년·궁합은 v81 분기 밖(기존 유지)",
      'v81_on = (not is_newyear) and (not partner) and (topic_key != "today")' in api_src
      and 'v81_drop_today = False' in api_src)

# ---- _v81_verdict_from_body / 괄호 보호 단위 확인 ----
SAMPLE_BODY = ("▸ 한 줄 판정\n지금은 옮기기보다 자리를 다지는 쪽이에요. (일간 辛·정재)\n\n"
               "▸ 겉과 속 (가려운 곳 콕)\n겉과 속.\n\n▸ 근거 (사주 명식)\n일지 未와 용신 金이 힘이 돼요 (일지 未·용신 金).\n\n"
               "▸ 시기 · 절대 피할 함정\n함정.\n\n▸ 딱 1가지 행동 & 따뜻한 한마디\n행동.")
check("_v81_verdict_from_body: '▸ 한 줄 판정' 첫 문장 추출",
      api._v81_verdict_from_body(SAMPLE_BODY) == "지금은 옮기기보다 자리를 다지는 쪽이에요. (일간 辛·정재)")
prot = api._plain_words_keep_evidence(SAMPLE_BODY)
check("괄호 안 근거는 일상어 치환에서 보호(일지 未·용신 金 유지)",
      "(일지 未·용신 金)" in prot and "(일간 辛·정재)" in prot)
check("괄호 밖 명리 용어는 기존처럼 일상어로 치환(일지 → 태어난 날의 자리)",
      "태어난 날의 자리 未" in prot)
check("_v81_heading_count 다섯 칸 = 5", api._v81_heading_count(SAMPLE_BODY) == 5, api._v81_heading_count(SAMPLE_BODY))

# ---- generate_tarot 모의 호출: headline 동기화 ----
_orig_call = api.call_gemini
_orig_keys = api.gemini_keys


def _fake_call(prompt, deadline, system=api.SYSTEM_PROMPT, keys=None, temperature=0.68):
    stage = "step" if "3) step — 타로·사주 통합 풀이." in prompt else "weather"
    body = SAMPLE_BODY.replace("▸ 근거 (사주 명식)", "▸ 근거 (사주 명식)") if stage == "weather" else \
        SAMPLE_BODY.replace("▸ 근거 (사주 명식)", "▸ 근거 (사주 명식 · 타로 카드)")
    data = {"sections": [{"key": stage, "title": "x", "paras": body.split("\n\n")}]}
    return json.dumps(data, ensure_ascii=False), "stub", 1


api.call_gemini = _fake_call
api.gemini_keys = lambda: ["stub-key"]
try:
    out_s = api.generate_tarot(dict(p_saju), api.TAROT_SYSTEM_PROMPT, time.monotonic() + 30)
    out_a = api.generate_tarot(dict(p_all), api.TAROT_SYSTEM_PROMPT, time.monotonic() + 30)
finally:
    api.call_gemini = _orig_call
    api.gemini_keys = _orig_keys
check("generate_tarot(사주): headline = '▸ 한 줄 판정' 첫 문장 그대로",
      out_s.get("headline") == "지금은 옮기기보다 자리를 다지는 쪽이에요. (일간 辛·정재)", out_s.get("headline"))
check("generate_tarot(종합): headline = '▸ 한 줄 판정' 첫 문장 그대로",
      out_a.get("headline") == "지금은 옮기기보다 자리를 다지는 쪽이에요. (일간 辛·정재)", out_a.get("headline"))
check("generate_tarot: 다섯 칸 소제목이 본문에 그대로 남음(▸ 줄 보존)",
      "▸ 한 줄 판정" in (out_a.get("sections") or [{}])[0].get("body", ""))

print("--- B. index.html (한 줄 결론 동기화·즉시 비움·배지) ---")
check("한 줄 결론 로딩 문구 상수",
      'var VERDICT_LOADING_TEXT = "풀이 판정을 불러오는 중이에요…";' in idx
      and 'var FRESH_QUESTION_TEXT = "새 질문으로 짚어 보는 중이에요…";' in idx)
vh = idx[idx.find("function verdictHTML(reading"):idx.find("/* AI 답의 headline이 오면")]
check("verdictHTML: 신년운세 외에는 고정 템플릿 대신 로딩 문구",
      "var line = (reading && reading.newyear) ? verdictStaticLine(reading) : VERDICT_LOADING_TEXT;" in vh
      and "verdictStaticLine(reading);" not in vh.split("\n")[3])
check("fillAiBlocks: AI '▸ 한 줄 판정'을 우선 사용(종합 → 타로 → 사주 순, 없으면 headline)",
      "aiVerdictLine(byKey.step.body)" in idx and "aiVerdictLine(byKey.mirror.body)" in idx
      and "|| ((data && data.headline) || \"\");" in idx)
check("aiVerdictLine · beginAiRefresh · markFreshPending 정의",
      all(x in idx for x in ["function aiVerdictLine(body){", "function beginAiRefresh(scope, text){", "function markFreshPending(scope, text){"]))
check("requestTarotAI 시작 시 이전 AI 본문·한 줄 결론 즉시 비움",
      "beginAiRefresh(scope, opts.freshText || VERDICT_LOADING_TEXT);" in idx)
check("질문 변경 즉시 이전 풀이 숨김(is-fresh-pending) · 생년월일 변경도",
      "markFreshPending(scope, FRESH_QUESTION_TEXT);" in idx
      and 'markFreshPending(sajuAskZone, "새 생년월일로 짚어 보는 중이에요…");' in idx
      and ".is-fresh-pending .rstage > *:not(.tr-ai):not(.tr-ai-note){display:none !important}" in idx)
check("다섯 칸 소제목(▸) 줄은 소제목 모양(.tr-ai__h)으로 그린다",
      "s.charAt(0) === \"▸\" ? '<p class=\"tr-ai__h\">' : '<p>'" in idx and ".tr-ai__body p.tr-ai__h{" in idx)
check("타로 한 장 전용 배지 ✦ (① 대신) · 종합 한 장 전용 배지 ✦ (③ 대신)",
      'var tarotNo = (opts && opts.tab === "tarot") ? "✦" : "①";' in idx
      and 'var fuseNo = (opts && opts.tab === "all") ? "✦" : "③";' in idx
      and 'fusionStageHTML(reading.birth || null, reading, opts);' in idx)
check("질문 주제어에 '직업·일자리·전직·해고' 추가(프론트 detectTopic)",
      "직장|직업|일자리|전직|해고|권고사직|회사" in idx)
check("V75 주제어(프론트)에도 직업 추가", "'직장', '직업', '일자리', '전직'" in idx)

# ---------------------------------------------------------------------------
print("--- C. 브라우저 검증(stub API) ---")
try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover
    print("playwright 가 필요합니다")
    sys.exit(1)

DELAY = {"sec": 0.9}
H3 = {"mirror": "▸ 근거 (타로 카드)", "weather": "▸ 근거 (사주 명식)", "step": "▸ 근거 (사주 명식 · 타로 카드)"}
SEC_TITLE = {"mirror": "타로 풀이", "weather": "사주 풀이", "step": "타로·사주 통합 풀이"}


def stub_body(stage):
    return (f"▸ 한 줄 판정\n{stage} 지금은 옮기기보다 자리를 다지는 쪽이에요. (일간 辛·용신 金)\n\n"
            f"▸ 겉과 속 (가려운 곳 콕)\n겉과 속 문장 {stage}.\n\n"
            f"{H3[stage]}\n근거 문장 {stage}. (정재·일지 未)\n\n"
            "▸ 시기 · 절대 피할 함정\n함정 문장.\n\n"
            "▸ 딱 1가지 행동 & 따뜻한 한마디\n행동 문장.")


class LocalHandler(http.server.SimpleHTTPRequestHandler):
    def do_POST(self):  # noqa: N802
        n = int(self.headers.get("Content-Length") or 0)
        try:
            body = json.loads(self.rfile.read(n).decode("utf-8") or "{}")
        except Exception:
            body = {}
        calls.append(body)
        if DELAY["sec"]:
            time.sleep(DELAY["sec"])
        stages = body.get("stages") or ["mirror", "weather", "step"]
        secs = [{"key": st, "title": SEC_TITLE.get(st, st), "body": stub_body(st)} for st in stages]
        out = {"source": "gemini", "mode": body.get("mode") or "tarot", "model": "stub", "sections": secs, "months": []}
        if "mirror" in stages:
            out["headline"] = "구형 헤드라인(쓰면 안 됨)"
        raw = json.dumps(out, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):  # noqa: N802
        path, _, q = self.path.partition("?")
        if path.startswith("/_vercel/insights/"):
            b = b"/* stub */"
            self.send_response(200)
            self.send_header("Content-Type", "application/javascript")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)
            return
        if path == "/":
            self.path = "/index.html" + (("?" + q) if q else "")
        super().do_GET()

    def log_message(self, *a):
        pass


SEED = {
    "tarot_birth_profile": json.dumps({"y": 1967, "m": 3, "d": 8, "h": 11, "cal": "solar", "g": "male"}),
    "saju_profile_v1": json.dumps({"v": 1, "y": 1967, "m": 3, "d": 8, "hh": 11, "mm": None, "g": "male",
                                   "cal": "solar", "leap": False, "jasi": "josi", "name": "성민"}),
}

VERDICT_JS = "() => { const e = document.querySelector('#result [data-verdict-line]'); return e ? e.textContent.trim() : null; }"
AI_STATE_JS = """(stage) => { const b = document.querySelector('#result .tr-ai[data-ai="' + stage + '"]');
  if(!b) return null; const body = b.querySelector('[data-ai-body]');
  return { hidden: b.hidden, text: (body ? body.innerText : '').slice(0, 120), h: b.querySelectorAll('.tr-ai__h').length }; }"""


def main():
    libs = "/workspace/tmpwork/libs/usr/lib/x86_64-linux-gnu"
    if os.path.isdir(libs) and libs not in os.environ.get("LD_LIBRARY_PATH", ""):
        os.environ["LD_LIBRARY_PATH"] = libs + ((":" + os.environ.get("LD_LIBRARY_PATH", "")) if os.environ.get("LD_LIBRARY_PATH") else "")
    handler = functools.partial(LocalHandler, directory=str(ROOT))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = server.server_address[1]
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{port}"
    chrome = os.environ.get("CHROME") or "/workspace/tmpwork/chrome/chrome-linux64/chrome"
    console_errors, page_errors = [], []

    with sync_playwright() as pw:
        br = pw.chromium.launch(executable_path=chrome, args=["--no-sandbox", "--disable-gpu"])

        def new_ctx():
            ctx = br.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR", timezone_id="Asia/Seoul",
                                 is_mobile=True, has_touch=True)
            ctx.add_init_script("(() => { try { const seed = %s; for (const [k,v] of Object.entries(seed)) localStorage.setItem(k, v); } catch(e){} })();"
                                % json.dumps(SEED, ensure_ascii=False))
            return ctx

        def attach(pg):
            pg.on("console", lambda m: console_errors.append(m.text[:300]) if m.type == "error" else None)
            pg.on("pageerror", lambda e: page_errors.append(str(e)[:300]))

        # --- 1) 타로 탭: 로딩 문구 → AI 판정 동기화 → ✦ 배지 → 종합 튿 壇 ---
        ctx = new_ctx(); pg = ctx.new_page(); attach(pg)
        pg.goto(base + "/?tab=tarot", wait_until="load"); pg.wait_for_timeout(900)
        pg.locator("#qInput").fill("그 사람 속마음이 궁금해요"); pg.wait_for_timeout(700)
        n0 = len(calls)
        pg.locator("#shuffleBtn").click(); pg.wait_for_timeout(1100)
        pg.locator("#autoDrawBtn").click()
        for _ in range(40):
            pg.wait_for_timeout(100)
            if pg.evaluate("() => !!document.querySelector('#result [data-verdict-line]')"): break
        v_load = pg.evaluate(VERDICT_JS)
        check("타로 결과 직후 한 줄 결론 = 로딩 문구(고정 템플릿 아님)", v_load == "풀이 판정을 불러오는 중이에요…", v_load)
        for _ in range(30):
            pg.wait_for_timeout(200)
            st = pg.evaluate(AI_STATE_JS, "mirror")
            if st and not st["hidden"] and st["h"] >= 5: break
        st = pg.evaluate(AI_STATE_JS, "mirror")
        check("타로 AI 풀이: 다섯 칸 소제목(.tr-ai__h) 5개 렌더링", st and st["h"] == 5, st)
        v_ai = pg.evaluate(VERDICT_JS)
        check("한 줄 결론 = AI '▸ 한 줄 판정' 문장 그대로(구형 headline 무시)",
              v_ai == "mirror 지금은 옮기기보다 자리를 다지는 쪽이에요. (일간 辛·용신 金)", v_ai)
        badge_t = pg.evaluate("() => { const e = document.querySelector('#result .rstage--tarot .rstage-no'); return e ? e.textContent.trim() : null; }")
        check("타로 단독 카드 배지 = ✦ (① 아님)", badge_t == "✦", badge_t)
        check("결과 화면에 옛 고정 템플릿 문구 없음('앞을 향하고 있어요')",
              "앞을 향하고 있어요" not in pg.evaluate("() => document.getElementById('result').innerText"))

        # 종합 탭
        n1 = len(calls)
        pg.locator("#itabAll").click(); pg.wait_for_timeout(120)
        v_all_load = pg.evaluate(VERDICT_JS)
        check("종합 탭 첫 상태: 한 줄 결론 = 로딩 문구", v_all_load == "풀이 판정을 불러오는 중이에요…", v_all_load)
        for _ in range(30):
            pg.wait_for_timeout(200)
            st2 = pg.evaluate(AI_STATE_JS, "step")
            if st2 and not st2["hidden"] and st2["h"] >= 5: break
        v_all = pg.evaluate(VERDICT_JS)
        check("종합 한 줄 결론 = AI '▸ 한 줄 판정' 문장 그대로(모순 0)",
              v_all == "step 지금은 옮기기보다 자리를 다지는 쪽이에요. (일간 辛·용신 金)", v_all)
        badge_a = pg.evaluate("() => { const e = document.querySelector('#result .rstage--fuse .rstage-no'); return e ? e.textContent.trim() : null; }")
        check("종합 단독 카드 배지 = ✦ (③ 아님)", badge_a == "✦", badge_a)

        # 질문 변경 → 즉시 이전 풀이 비움
        pg.locator("#qInput").fill("직업을 바꾸고 싶어요")
        pg.wait_for_timeout(60)
        fx = pg.evaluate("""() => { const r = document.getElementById('result'); const e = document.querySelector('#result [data-verdict-line]');
          return { cls: r.classList.contains('is-fresh-pending'), line: e ? e.textContent.trim() : null,
            visibleOld: document.getElementById('result').innerText.indexOf('step 지금은') >= 0 }; }""")
        check("질문 변경 즉시: 이전 한 줄 결론 → '새 질문으로 짚어 보는 중이에요…'",
              fx["line"] == "새 질문으로 짚어 보는 중이에요…", fx)
        check("질문 변경 즉시: 이전 정적·AI 풀이 숨김(is-fresh-pending · 옛 문장 미표시)",
              fx["cls"] and not fx["visibleOld"], fx)
        for _ in range(40):
            pg.wait_for_timeout(200)
            st3 = pg.evaluate(AI_STATE_JS, "step")
            if st3 and not st3["hidden"] and st3["h"] >= 5 and not pg.evaluate("() => document.getElementById('result').classList.contains('is-fresh-pending')"):
                break
        fx2 = pg.evaluate("""() => { const r = document.getElementById('result'); const e = document.querySelector('#result [data-verdict-line]');
          return { cls: r.classList.contains('is-fresh-pending'), line: e ? e.textContent.trim() : null }; }""")
        check("새 질문 풀이 도착 후: 로딩 해제 · 한 줄 결론 다시 AI 판정",
              (not fx2["cls"]) and fx2["line"] == "step 지금은 옮기기보다 자리를 다지는 쪽이에요. (일간 辛·용신 金)", fx2)
        ctx.close()

        # --- 2) 사주 탭: 직업 주제 감지 · 5칸 · 질문 변경 즉시 비움 ---
        calls.clear()
        ctx = new_ctx(); pg = ctx.new_page(); attach(pg)
        pg.goto(base + "/?tab=saju", wait_until="load"); pg.wait_for_timeout(900)
        pg.locator("#qInput").fill("직업을 바꾸고 싶어요"); pg.wait_for_timeout(1300)
        pj = next((c for c in calls if c.get("mode") == "sajuask"), None)
        check("사주 탭: '직업을 바꾸고 싶어요' → topicKey job(오늘의 흐름으로 떨어지지 않음)",
              pj is not None and pj.get("topicKey") == "job", pj and pj.get("topicKey"))
        mth = ((pj or {}).get("monthly") or {}).get("next") or {}
        check("사주 탭 payload: monthly.topic 존재(일·계약·문서 기준 달 계산)",
              ((mth.get("topic") or {}).get("label") == "일·계약·문서") and bool((mth.get("topic") or {}).get("best")))
        for _ in range(30):
            pg.wait_for_timeout(200)
            sz = pg.evaluate("() => { const z = document.getElementById('sajuAskZone'); const b = z ? z.querySelector('.tr-ai[data-ai=\"weather\"]') : null; return b && !b.hidden ? b.querySelectorAll('.tr-ai__h').length : 0; }")
            if sz >= 5: break
        check("사주 탭 AI 풀이: 다섯 칸 소제목 5개", sz == 5, sz)
        pg.locator("#qInput").fill("그 사람 속마음이 궁금해요"); pg.wait_for_timeout(60)
        fz = pg.evaluate("""() => { const z = document.getElementById('sajuAskZone');
          return { cls: z ? z.classList.contains('is-fresh-pending') : false, h: z ? z.querySelectorAll('.tr-ai__h').length : -1,
            txt: z ? z.innerText : '' }; }""")
        check("사주 탭 질문 변경 즉시: 이전 풀이 비움(is-fresh-pending · 옛 소제목 0)",
              fz["cls"] and fz["h"] == 0, fz)
        ctx.close()
        br.close()

        check("콘솔 오류(console.error) 0건", len(console_errors) == 0, console_errors[:3])
        check("페이지 오류(pageerror) 0건", len(page_errors) == 0, page_errors[:3])

    print()
    if failures:
        print(f"FAIL — {len(failures)}건 실패 (통과 {passed}건)")
        for f in failures:
            print("  -", f)
        sys.exit(1)
    print(f"PASS — {passed}건 모두 통과")


if __name__ == "__main__":
    main()
