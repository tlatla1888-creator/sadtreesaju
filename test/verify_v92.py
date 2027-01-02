#!/usr/bin/env python3
"""v92 검증 — 셋톡 버그 4건 수정 (로컬 프리뷰 브랜치 feat/v92-settok-bugs-and-polish).

정적:
  sw.js CACHE_NAME = 'saju-web-v96.4' · index.html/saju.html 푸터 v93 · README v92 절
  index.html — v93 갱신: 한 줄 결론 도우미는 절 경계·어절 토큰 꼬리 추출(v84Boundaries·v92ClauseCut·V92_ORPHAN_MODS)
               을 걷어 내고 v92FirstSentenceCut·v93ParensBalanced 로 괄호 밖 첫 문장을 통째로 둔다 ·
               2027 심층 풀이 탭별 활성 단(nyStageActiveKeys) · 펼쳐 보기 버튼(nyTeaserHTML/nyStageBlockHTML) ·
               loadNyStage(weather/step/mirror) · showAiLoading/markFreshPending only 인자 ·
               가로 넘침 가드(text-size-adjust:100% · .app width:100% · .qbar .q-input flex 1 1 0% ·
               .inner-top__row flex-wrap · overflow-wrap:anywhere) · .ny-more 스타일 ·
               생년월일 변경 무효화(birthSnapKey·purgeAiStoreByBase·adoptBirthForReading·
               invalidateBirthDependentResults · saveBirth/onSajuClear/enterAllView/enterTarotView 연결)
  api/saju.py — v93 갱신: _v92_first_sentence_cut · _v93_parens_balanced · _v84_compact_verdict · _v83_headline_from_body
                (v92 의 _v92_paren_depth·_v92_clause_cut·_v92_bad_tail_start·_V92_ORPHAN_MODS·_v84_boundaries 는 v93 에서 제거)
  test/v93_verdict_unit.mjs — 프론트 한 줄 결론 단위 테스트(v93 · v92_verdict_unit.mjs 를 대체)

단위(v93 갱신 — 꼬리 절단 제거로 기대 문장이 '첫 문장 통째'로 바뀜):
  test/v93_verdict_unit.mjs (node) 20건 — brief 다섯 문장 a~e · '(금 12.5%, 토 50.5%)' 괄호 안 소수점 ·
    조각 시작(%) )과 · 나와 / 있어 / 떠 있어 / 가진) 금지 · 괄호 짝 · 완결 문장 · 58자 이하 그대로 ·
    수식어(가진·있는·없는·된·한·만든·뽑힌)가 앞에 있어도 절단 없이 첫 문장 통째
  api._v84_compact_verdict · _v83_headline_from_body — 같은 케이스 + JS 출력과 100% 일치(서버·프론트 같은 규칙)

브라우저(Playwright, stub API, 고정 시계 2026-12-27):
  A. 2027 심층 풀이 — 타로 탭: ① AI(카드 3장) 채워짐 · ②③ 빈 카드 아님(미리보기 문장 + 펼쳐 보기 버튼)
     버튼 클릭 → weather / step 만 추가 요청 → 그 자리에 AI 글 채워짐 · 종합 탭에서도 ③ 활성 · ①② 펼쳐 보기 · 캐시 공유
  B. 가로 넘침 — 800×500 · 1024×640 · 1280×800 · 768×1024 · 390×844 (타로 결과 · 종합 탭)
     scrollWidth <= clientWidth · 넘친 요소 0 · 질문하기 버튼·AI 풀이 문단 오른쪽 끝이 화면 안 · 글자 1.5배에서도 0
  C. 종합 탭 한 줄 결론 — '(금 12%, 토 50%)' 문장이 괄호 안 쉼표에서 끊기지 않고 완결 문장으로 표시
     (프론트 aiVerdictLine 경로 · 서버 verdict 경로 · 소수점 케이스)
  D. 생년월일 변경 — 1967 → 1988: 종합 탭에 옛 1967 문장 0 · 로딩 중 옛 문장 숨김 · 새 1988 문장만 표시 ·
     예전 생년월일 AI 캐시 삭제 · 저장된 카드 결과의 생년월일도 1988
  콘솔 오류 0 · 페이지 오류 0

실행:
    python3 test/verify_v92.py [--shots /workspace/downloads/saju-v92-preview-20261227]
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


# ---------------------------------------------------------------------------
# 0. 정적 확인 — 버전 표기 · v92 수정 표시
# ---------------------------------------------------------------------------
sw = (ROOT / "sw.js").read_text(encoding="utf-8")
idx = (ROOT / "index.html").read_text(encoding="utf-8")
saju_html = (ROOT / "saju.html").read_text(encoding="utf-8")
readme = (ROOT / "README.md").read_text(encoding="utf-8")
api_src = (ROOT / "api" / "saju.py").read_text(encoding="utf-8")

print("--- 0. 버전 표기 (v92) · 정적 확인 ---")
check("sw.js CACHE_NAME = 'saju-web-v96.4'", "const CACHE_NAME = 'saju-web-v96.4';" in sw, sw[:120])
check("index.html 푸터에 v96.3 표기", re.search(r"site-foot.*?v96\.4", idx) is not None, "")
check("saju.html 푸터에 v96.3 표기", re.search(r'<footer class="footer">.*?v96\.4', saju_html, re.S) is not None, "")
check("README v92 절 추가", "v92 — 셋톡 버그 4건 수정" in readme and "saju-web-v94" in readme, "")

# 1) 2027 심층 풀이 빈 카드
check("index.html: 2027 단별 활성 키 nyStageActiveKeys (tarot=mirror · all=step · full=셋 다)",
      "function nyStageActiveKeys(tabView){" in idx and 'if(tabView === "tarot") return ["mirror"];' in idx
      and 'if(tabView === "all") return ["step"];' in idx and 'return ["mirror", "weather", "step"];' in idx, "")
check("index.html: 빈 카드 대신 미리보기 + 펼쳐 보기 버튼(nyTeaserHTML · data-ny-stage · ny-more)",
      "function nyTeaserHTML(stage, reading){" in idx and 'data-ny-stage="' in idx and "ny-more__btn" in idx
      and "function nyStageBlockHTML(stage, reading, active){" in idx, "")
check("index.html: 탭별 한 단만 펼치고 나머지는 펼쳐 보기 — nyReadingBodyHTML(reading, opts) · tab 전달",
      "function nyReadingBodyHTML(reading, opts){" in idx and "return nyReadingBodyHTML(reading, opts);" in idx
      and 'nyStageBlockHTML("weather", reading, isOn("weather"))' in idx
      and 'nyStageBlockHTML("step", reading, isOn("step"))' in idx
      and 'nyStageBlockHTML("mirror", reading, isOn("mirror"))' in idx, "")
check("index.html: loadNyStage — weather/step/mirror 한 단만 요청(stages:[stage]) · 탭 캐시 열쇠 공유(deep tarot/all)",
      "async function loadNyStage(stage, section){" in idx and 'stage !== "mirror" && stage !== "weather" && stage !== "step"' in idx
      and 'deep: "all", noCards: false' in idx and 'deep: "tarot", noCards: false' in idx
      and 'payload.stages = plan.stages;' in idx, "")
check("index.html: 펼쳐 보기 클릭 연결(bindNyStageClick → result.addEventListener)",
      "function bindNyStageClick(e){" in idx and 'result.addEventListener("click", bindNyStageClick);' in idx, "")
check("index.html: 로딩은 부르는 단만 — showAiLoading·markFreshPending 선택 인자(arguments[2]) · requestTarotAI 가 plan.stages 전달",
      "function showAiLoading(scope, text){" in idx and "function markFreshPending(scope, text){" in idx
      and idx.count("var only = arguments.length > 2 ? arguments[2] : null;") >= 2
      and "showAiLoading(scope, opts.freshText || \"\", plan.stages);" in idx
      and "markFreshPending(scope, opts.freshText || VERDICT_LOADING_TEXT, plan.stages);" in idx, "")
check("index.html: 프롬프트 3단 제목·문구 유지(빈 카드 0 회귀 방지)",
      'stageHead("②", "사주 풀이 — 사주로 보는 2027 정미년"' in idx
      and 'stageHead("③", "타로·사주 통합 풀이 — 2027년을 여는 세 가지"' in idx
      and 'stageHead("①", "타로 풀이 — 타로가 보는 2027년"' in idx, "")

# 2) 가로 넘침
# v93 보완 — Samsung Internet 등 글자 자동 확대(font inflation)를 확실히 끄도록 100% → none 으로 강화.
check("index.html CSS: html/body -webkit-text-size-adjust:none · text-size-adjust:none (v93 보완)",
      "html{-webkit-text-size-adjust:none;text-size-adjust:none}" in idx and "text-size-adjust:none" in idx, "")
check("index.html CSS: .app{max-width:880px;width:100%;min-width:0;margin:0 auto}",
      ".app{max-width:880px;width:100%;min-width:0;margin:0 auto}" in idx, "")
check("index.html CSS: .inner-top__row{flex-wrap:wrap;min-width:0} · .qbar .q-input{flex:1 1 0%;width:0;min-width:0}",
      ".inner-top__row{flex-wrap:wrap;min-width:0}" in idx and ".qbar .q-input{flex:1 1 0%;width:0;min-width:0}" in idx
      and ".inner-top{max-width:100%}" in idx and ".qbar{max-width:100%;min-width:0}" in idx, "")
check("index.html CSS: AI 풀이·한 줄 결론 overflow-wrap:anywhere 가드",
      "overflow-wrap:anywhere;word-break:keep-all;min-width:0" in idx and ".tr-ai,.tr-ai__body{overflow-wrap:anywhere}" in idx, "")

# 3) 한 줄 결론 괄호 — v93 갱신: 절 경계·어절 토큰 꼬리 추출(v84Boundaries·v92ClauseCut·V92_ORPHAN_MODS)은
#    '나와 지금…'·'있어 눈앞에…' 처럼 문장 중간을 잘라 조각을 만들던 원인이라 v93 에서 모두 걷어 냈다.
#    지금은 괄호 밖에서 끝나는 첫 문장(v92FirstSentenceCut)을 통째로 두고, 괄호 짝은 v93ParensBalanced 로 확인한다.
check("index.html: v92FirstSentenceCut · v93ParensBalanced 정의(괄호 밖 첫 문장 · 괄호 짝)",
      "function v92FirstSentenceCut(s){" in idx and "function v93ParensBalanced(s){" in idx, "")
check("index.html: 문장 중간 절단 도우미 제거 — v92ParenDepth · v92BadTailStart · v92ClauseCut · V92_ORPHAN_MODS · v84Boundaries · v84ShaveLead",
      not any(x in idx for x in ("function v92ParenDepth(", "function v92BadTailStart(", "function v92ClauseCut(",
                                 "var V92_ORPHAN_MODS", "function v92OrphanLeadStart(", "function v84Boundaries(",
                                 "function v84ShaveLead(", "v92ParenDepth(")), "")
check("index.html: compactVerdictLine — 괄호 밖 첫 문장(v92FirstSentenceCut) 통째 유지 · 괄호 짝(v93ParensBalanced) · 절단 도우미 없음",
      "cut = v92FirstSentenceCut(t);" in idx and "v93ParensBalanced(base2)" in idx
      and "toks.slice(i)" not in idx[idx.find("function compactVerdictLine(text){"):idx.find("function aiVerdictLine(body){")], "")
check("index.html: aiVerdictLine·firstSentence 도 괄호 밖 첫 문장 사용(소수점·괄호 안 마침표 무시 · 300자 slice 없음)",
      "var fc = v92FirstSentenceCut(first);" in idx
      and "var cut = v92FirstSentenceCut(s);" in idx
      and "slice(0, 300)" not in idx
      and "return s.length > 56 ? compactVerdictLine(s) : s;" in idx, "")
check("api/saju.py: _v92_first_sentence_cut · _v93_parens_balanced 정의",
      "def _v92_first_sentence_cut(" in api_src and "def _v93_parens_balanced(" in api_src, "")
check("api/saju.py: 문장 중간 절단 도우미 제거 — _v92_paren_depth · _v92_bad_tail_start · _v92_clause_cut · _V92_ORPHAN_MODS · _v84_boundaries · _v84_shave_lead",
      not any(x in api_src for x in ("def _v92_paren_depth(", "def _v92_bad_tail_start(", "def _v92_clause_cut(",
                                      "_V92_ORPHAN_MODS =", "def _v92_orphan_lead_start(", "def _v84_boundaries(",
                                      "def _v84_shave_lead(", "_V84_CONNECTIVES =")), "")
check("api/saju.py: _v84_compact_verdict — 괄호 밖 첫 문장 통째 · 괄호 짝 · _v83_headline_from_body — 괄호 밖 첫 문장",
      "cut = _v92_first_sentence_cut(t)" in api_src and "_v93_parens_balanced(base2)" in api_src
      and "cut = _v92_first_sentence_cut(first)" in api_src, "")

# 4) 생년월일 변경 무효화
for fn in ("function birthSnapKey(b){", "function purgeAiStoreByBase(base){", "function adoptBirthForReading(reading, nextBirth, nextProfile){",
           "function invalidateBirthDependentResults(profileP){", "function syncReadingBirthWithProfile(reading){"):
    check(f"index.html: {fn}", fn in idx, "")
check("index.html: saveBirth → invalidateBirthDependentResults(p) · onSajuClear → invalidateBirthDependentResults(null)",
      "try{ invalidateBirthDependentResults(p); }catch(e){}" in idx
      and "try{ invalidateBirthDependentResults(null); }catch(e){}" in idx, "")
check("index.html: enterAllView·enterTarotView 에서 지금 저장된 생년월일과 대조(syncReadingBirthWithProfile)",
      idx.count("syncReadingBirthWithProfile(reading)") >= 3, idx.count("syncReadingBirthWithProfile(reading)"))

# ---------------------------------------------------------------------------
# 1. 단위 — 프론트(node) · 서버(python) 한 줄 결론
#    v93 갱신: 한 줄 결론 규칙이 v93(문장 중간 절단 근본 제거 · 괄호 밖 첫 문장 통째 유지)으로 바뀌어
#    단위 테스트를 test/v93_verdict_unit.mjs 로 옮겼다(v92_verdict_unit.mjs 삭제).
#    v92 의 꼬리 문장 단정('신약한 기운…' 50자 · 수식어 건너뛰기 7종)은 v93 기준(첫 문장 통째)으로 바꿨다.
# ---------------------------------------------------------------------------
print("--- 1. 한 줄 결론 단위 테스트 (node + python · 서버/프론트 같은 규칙 · v93) ---")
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
    check(f"프론트 한 줄 결론 단위 테스트 {unit['passed']}건 통과", unit["ok"] and unit["failed"] == 0, unit["failures"])
    cases = unit["cases"]
    js = unit["js"]
    check("프론트: '(금 12%, 토 50%)' 문장 — '토 50%)과' 조각 시작 아님 · 괄호 그대로 · 첫 문장 통째(92자)",
          "(금 12%, 토 50%)" in js["c"] and not js["c"].startswith("토 ") and not js["c"].startswith("50%)")
          and js["c"] == cases["c"] and js["c"].endswith("분명해져요."), js["c"])
    check("프론트: 한 줄 결론이 수식어 조각 '가진 '으로 시작하지 않는다 — 첫 문장 첫머리부터 통째 유지",
          not js["c"].startswith("가진 ") and js["c"].startswith("지금 하는 일을 계속할지"), js["c"])
    check("프론트: '(금 12.5%, 토 50.5%)' 소수점 케이스 — 괄호 안에서 끊지 않음 · 괄호 짝 유지 · 첫 문장 통째",
          js["decimal"].count("(") == js["decimal"].count(")") and "(올해 12.5% 상승)" in js["decimal"]
          and js["decimal"] == cases["decimal"] and js["decimal"].endswith("분명해져요."), js["decimal"])
    check("프론트 aiVerdictLine(v83 본문) — 완드 2 첫 문장 통째 · '나와 ' 조각 시작 아님",
          js["ai_a"] == cases["a"] and js["ai_a"].startswith("완드 2(Two of Wands) 정방향이 나와"),
          js["ai_a"])
    orphan_np = "신약한 기운(금 12%, 토 50%)과 뽑힌 타로 카드의 흐름을 함께 짚어보면 분명해져요."
    orphan_pre = "지금 이 일을 계속할지 이직이나 사업으로 나아갈지는 "
    orphan_defs = [("가진", "현재 내 사주가 가진 "), ("있는", "현재 내 사주에 있는 "), ("없는", "현재 내 사주에 없는 "),
                   ("된", "현재 내 사주가 힘으로 된 "), ("한", "현재 내 사주가 크게 한 "),
                   ("만든", "현재 내가 만든 "), ("뽑힌", "현재 내 사주에 뽑힌 ")]
    orphan_bad = []
    for w, mid in orphan_defs:
        full = orphan_pre + mid + orphan_np
        pr = api._v84_compact_verdict(full)
        if pr != full or pr.startswith(w + " ") or not pr.endswith("."):
            orphan_bad.append((w, pr))
    check("프론트·서버 같은 규칙: 수식어(가진·있는·없는·된·한·만든·뽑힌)가 문장 앞에 있어도 절단 없이 첫 문장 통째 — 7종 모두 '가진 '·'뽑힌 ' 조각 시작 0",
          not orphan_bad, orphan_bad)
    check("프론트: 58자 이하 문장(괄호 퍼센트 포함)은 한 글자도 바꾸지 않음",
          js["short"] == cases["short"], js["short"])
    # 서버 같은 규칙 + JS 와 100% 동등
    keys = ("a", "b", "c", "d", "e", "short", "decimal", "paren_dot", "live145", "with_ev", "dup", "dup2", "two_sent_long")
    py = {k: api._v84_compact_verdict(cases[k]) for k in keys}
    for k, name in (("a", "완드 2 괄호 문장"), ("b", "완드 2 문장"), ("c", "스크린샷 괄호 문장"), ("d", "컵 4 문장"),
                    ("e", "완드 4 문장"), ("decimal", "소수점 문장"), ("live145", "145자 문장"),
                    ("short", "짧은 문장"), ("two_sent_long", "두 문장")):
        check(f"서버 _v84_compact_verdict == 프론트 ({name})", py[k] == js[k], (py[k], js[k]))
    check("서버: '(금 12%, 토 50%)' 문장 — 괄호 통째 유지 · 조각 시작 아님 · 첫 문장 통째",
          "(금 12%, 토 50%)" in py["c"] and py["c"] == cases["c"] and not py["c"].startswith("토 "), py["c"])
    check("서버: 145자 문장 → 문장 중간 절단 0 · 첫 문장 통째 유지 · 판단 유지",
          py["live145"] == js["live145"] and py["live145"].startswith("일간 辛(금)이 신약(30%)하고")
          and py["live145"].endswith("뜻이에요.") and "가진 것을 지키는 쪽" in py["live145"], py["live145"])
    check("서버: 58자 이하 문장은 그대로", api._v84_compact_verdict(cases["short"]) == cases["short"], "")
    # 첫 문장 추출(서버) — 괄호 안 소수점·문장부호에서 끊지 않는다
    body = cases["paren_dot"] + "\n\n둘째 문단입니다."
    h = api._v83_headline_from_body(body)
    check("서버 _v83_headline_from_body: 괄호 안 소수점(12.5%)에서 첫 문장을 끊지 않고 첫 문장 통째",
          h == "현재 사주 기운(금 12.5%, 토 50.5%)이 신약해서 지금 하는 일을 계속하기보다 새 방향을 잡는 편이 좋아요."
          and "12.5%" in h and "50.5%" in h and h.endswith("좋아요."), h)
    check("서버: 소수점 문장 다듬기 == 프론트 firstSentence",
          api._v84_compact_verdict(h) == js["first_sentence_paren_dot"] == js["paren_dot"],
          (api._v84_compact_verdict(h), js["first_sentence_paren_dot"]))
    # 그 밖의 괄호 퍼센트·소수 조합
    extra = [
        "오늘은 재물운(토 60%, 금 20%)이 들어오는 날이지만 결정은 천천히 하세요.",
        "일간 신약(금 12.5%, 토 50.5%)이라 지금은 기운을 채우는 일(물 마시기, 산책)이 먼저예요.",
        "지금 하는 일을 계속할지 이직이나 사업으로 나아갈지는 현재 사주가 가진 신약한 기운(금 12%, 토 50%)과 뽑힌 타로 카드의 흐름을 함께 보면 분명해져요.",
        "일간 목 30%, 화 20%, 토 25%, 금 15%, 수 10%의 분포(토 25%, 금 15%)에서 2027년 3월에 큰 계약이 열려요. (丁未 세운)",
    ]
    all_ok = True
    bad = []
    for t in extra:
        r = api._v84_compact_verdict(t)
        m = re.match(r"^[)）%％,，·.…!?]|^[가-힣A-Za-z0-9]+[%％]?[)）]", r)
        if not r or m or r.count("(") != r.count(")") or not re.search(r"[.!?…]\s*$", r) or "…" in r:
            all_ok = False
            bad.append((t, r))
    check("서버: 괄호 퍼센트·소수 조합 4건 — 조각 시작 0 · 괄호 짝 · 마침표 끝 · 말줄임 0", all_ok, bad)

# ---------------------------------------------------------------------------
# 2. 브라우저(Playwright, stub API)
# ---------------------------------------------------------------------------
try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover
    print("playwright 가 필요합니다:  pip install playwright")
    sys.exit(1)

FIXED_MS = 1798312200000   # 2026-12-27 04:10 KST
SCREENSHOT_SENT = ("지금 하는 일을 계속할지 이직이나 사업으로 나아갈지는 현재 내 사주가 가진 신약한 기운(금 12%, 토 50%)과 "
                   "뽑힌 타로 카드의 흐름을 함께 짚어보면 분명해져요.")
DECIMAL_SENT = ("지금 하는 일을 계속할지 이직이나 사업으로 나아갈지는 현재 내 사주가 가진 기운(금 12.5%, 토 50.5%)과 "
                "뽑힌 카드의 흐름을 함께 보면(올해 12.5% 상승) 분명해져요.")
LONG_PROSE = ("완드 2(Two of Wands) 정방향이 나와 지금 계약과 이사 같은 중대한 일을 앞두고 먼 미래의 계획을 세우며 "
              "서서히 방향을 정하는 자리예요. " + SCREENSHOT_SENT + " ")
GLANCE_TAIL = "\n\n한눈에 보기\n시기 · 2027년 1월\n피할 것 · 충동적인 계약\n잡을 것 · 숫자 세 개 확인"


class LocalHandler(http.server.SimpleHTTPRequestHandler):
    mode = "default"
    delay = 0.0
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
        if LocalHandler.delay:
            import time as _t
            _t.sleep(LocalHandler.delay)
        stages = body.get("stages") or ["mirror", "weather", "step"]
        mode = LocalHandler.mode

        def sec(key, text):
            return {"key": key, "title": {"mirror": "타로 풀이", "weather": "사주 풀이", "step": "타로·사주 통합 풀이"}.get(key, key),
                    "body": text}

        if mode == "birthtag":
            solar = ((body.get("birth") or {}).get("solar") or {}) if isinstance(body.get("birth"), dict) else {}
            yr = solar.get("year")
            tag = "BIRTH-%s" % (yr if yr else "NONE")
            secs = [sec(k, f"{k} {tag} 단 본문입니다. 새 생년월일로 다시 계산한 결과예요. 카드와 사주를 겹쳐 이렇게 풀어 드립니다. "
                           f"두 번째 문장도 {tag} 내용입니다. 세 번째 문장으로 분량을 채웁니다. {tag} 다시 한 번 확인해요. "
                           f"네 번째 문장도 {tag} 로 계산한 새 풀이입니다. 다섯 번째 문장을 더해 넉넉한 분량을 만듭니다.") for k in stages]
            self._send({"source": "stub", "mode": "tarot", "sections": secs,
                        "headline": f"한 줄 결론 {tag} — 지금 자리를 먼저 살피세요.",
                        "verdict": f"한 줄 결론 {tag} — 지금 자리를 먼저 살피세요."})
            return
        if mode in ("front_headline", "server_headline", "front_decimal"):
            sent = DECIMAL_SENT if mode == "front_decimal" else SCREENSHOT_SENT
            secs = [sec(k, sent + "\n\n둘째 문단은 사주 근거를 풀어 씁니다. " + ("근거 문장입니다. " * 10) + GLANCE_TAIL) for k in stages]
            out = {"source": "stub", "mode": "tarot", "sections": secs}
            if mode == "server_headline":
                v = api._v84_compact_verdict(sent)
                out["headline"] = v
                out["verdict"] = v
            self._send(out)
            return
        # default / long: 긴 AI 본문(긴 괄호 문장 포함)
        secs = [sec(k, "\n\n".join([LONG_PROSE * 2] * 3) + (GLANCE_TAIL if k == "step" else "")) for k in stages]
        self._send({"source": "stub", "mode": "tarot", "sections": secs,
                    "headline": "지금은 조건을 확인하는 쪽이 맞아요.",
                    "verdict": "지금은 조건을 확인하는 쪽이 맞아요."})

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


NY_TAROT_INFO = r"""() => {
  const nrm = (s) => String(s || '').replace(/\s+/g, ' ').trim();
  const out = { secs: {} };
  for (const id of ['taro-s1', 'taro-s2', 'taro-s3']) {
    const s = document.getElementById(id);
    if (!s) { out.secs[id] = null; continue; }
    const ai = s.querySelector('.tr-ai');
    const teaser = s.querySelector('[data-ny-teaser]');
    const btn = teaser ? teaser.querySelector('[data-ny-stage]') : null;
    const r = s.getBoundingClientRect();
    out.secs[id] = {
      visible: r.height > 0 && s.offsetParent !== null,
      h: Math.round(r.height),
      text: nrm(s.innerText).slice(0, 400),
      textLen: nrm(s.innerText).length,
      aiHidden: ai ? ai.hidden : null,
      aiText: ai ? nrm(ai.innerText).slice(0, 260) : '',
      teaserShown: teaser ? (teaser.offsetParent !== null && !teaser.hidden) : false,
      btnText: btn ? nrm(btn.innerText) : '',
      btnBox: btn ? (() => { const b = btn.getBoundingClientRect(); return { w: Math.round(b.width), h: Math.round(b.height) }; })() : null,
      cards: s.querySelectorAll('.card').length,
    };
  }
  const r = document.getElementById('result');
  out.pend = r.classList.contains('is-fresh-pending');
  out.verdict = nrm((r.querySelector('[data-verdict-line]') || {}).textContent);
  out.url = location.search;
  return out;
}"""

OV_INFO = r"""() => {
  const de = document.documentElement, b = document.body;
  const R = (e) => { if (!e) return null; const r = e.getBoundingClientRect(); return { l: Math.round(r.left), r: Math.round(r.right), w: Math.round(r.width), h: Math.round(r.height) }; };
  const vis = (e) => { const r = e.getBoundingClientRect(); const cs = getComputedStyle(e); return r.width > 0 && r.height > 0 && cs.visibility !== 'hidden' && cs.display !== 'none'; };
  const over = [...document.querySelectorAll('body *')].filter((e) => {
    if (!vis(e)) return false; const cs = getComputedStyle(e); if (cs.position === 'fixed') return false;
    return e.getBoundingClientRect().right > de.clientWidth + 0.5;
  }).slice(0, 10).map((e) => ({ tag: e.tagName, id: e.id, cls: String(e.className || '').slice(0, 30), right: Math.round(e.getBoundingClientRect().right) }));
  const ps = [...document.querySelectorAll('#result .tr-ai__body p')].filter((p) => p.offsetParent !== null && p.getBoundingClientRect().height > 0);
  const maxP = ps.length ? Math.max(...ps.map((p) => p.getBoundingClientRect().right)) : null;
  const qs = document.getElementById('qSubmit'), qbar = document.getElementById('askCard');
  return { iw: de.clientWidth, sw: de.scrollWidth, bsw: b.scrollWidth, qs: R(qs), qbar: R(qbar),
           maxPRight: maxP == null ? null : Math.round(maxP), aiParas: ps.length, over };
}"""

ZONE_INFO = r"""() => {
  const nrm = (s) => String(s || '').replace(/\s+/g, ' ').trim();
  const r = document.getElementById('result');
  const vl = r.querySelector('[data-verdict-line]');
  return {
    text: nrm(r.innerText),
    verdict: nrm(vl ? vl.textContent : ''),
    pend: r.classList.contains('is-fresh-pending'),
    hidden: r.hidden,
    iw: document.documentElement.clientWidth, sw: document.documentElement.scrollWidth,
  };
}"""


def balanced(s):
    d = 0
    for ch in s:
        if ch in "(（":
            d += 1
        elif ch in ")）":
            d -= 1
            if d < 0:
                return False
    return d == 0


def bad_fragment(s):
    return re.match(r"^[)）%％,，·.…!?]|^[가-힣A-Za-z0-9]+[%％]?[)）]", s.strip()) is not None


def scroll_to(page, sel, offset=140):
    page.evaluate("""(a) => { const e = document.querySelector(a.sel); if (!e) return;
      const y = e.getBoundingClientRect().top + (window.pageYOffset || 0) - a.offset;
      window.scrollTo({ top: Math.max(0, y), behavior: 'instant' }); }""", {"sel": sel, "offset": offset})
    page.wait_for_timeout(350)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", default=os.environ.get("V92_SHOTS", ""))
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

    def make_ctx(browser, w, h, seed):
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
        })();""" % (FIXED_MS, json.dumps(seed, ensure_ascii=False)))
        return ctx

    def attach(page):
        page.on("console", lambda m: console_errors.append(m.text[:300]) if m.type == "error" else None)
        page.on("pageerror", lambda e: page_errors.append(str(e)[:300]))

    def draw_tarot(page, q=None):
        """타로 탭에서 카드 3장 뽑아 결과가 나올 때까지."""
        page.goto(base + "/?tab=tarot", wait_until="load")
        page.wait_for_timeout(450)
        if q:
            page.fill("#qInput", q)
            page.click("#qSubmit")
        else:
            page.click("#shuffleBtn")
        page.wait_for_selector("#fan .fan-card", timeout=8000)
        page.wait_for_timeout(300)
        page.locator("#autoDrawBtn").click()
        page.wait_for_selector("#result:not([hidden])", timeout=8000)

    with sync_playwright() as pw:
        launch_kw = {"args": ["--no-sandbox", "--disable-gpu", "--hide-scrollbars"]}
        if chrome:
            launch_kw["executable_path"] = chrome
        browser = pw.chromium.launch(**launch_kw)

        # ==================================================================
        print("--- A. 2027 심층 풀이 — ②③ 빈 카드 수정 (390×844) ---")
        # ==================================================================
        LocalHandler.mode = "default"
        LocalHandler.delay = 0.0
        LocalHandler.calls = []
        ctx = make_ctx(browser, 390, 844, seed_for(1967, 3, 8, 11))
        page = ctx.new_page()
        attach(page)
        page.goto(base + "/?mode=2027", wait_until="load")
        page.wait_for_timeout(700)
        page.locator("#nyDeep").scroll_into_view_if_needed()
        page.locator("#nyDeep").click()
        page.wait_for_selector("#fan .fan-card", timeout=8000)
        page.wait_for_timeout(450)
        page.locator("#autoDrawBtn").click()
        page.wait_for_selector("#result:not([hidden])", timeout=8000)
        page.wait_for_function("""() => { const s = document.getElementById('taro-s1'); const ai = s && s.querySelector('.tr-ai');
          return !!(ai && !ai.hidden && ai.innerText.length > 80); }""", timeout=12000)
        page.wait_for_timeout(300)
        info = page.evaluate(NY_TAROT_INFO)
        s1, s2, s3 = info["secs"]["taro-s1"], info["secs"]["taro-s2"], info["secs"]["taro-s3"]
        check_b("타로 탭 2027 심층: ① 타로 풀이 AI 채워짐 · 카드 3장",
                s1 and s1["aiHidden"] is False and "AI 풀이" in s1["aiText"] and s1["cards"] == 3,
                (s1 and s1["aiHidden"], s1 and s1["cards"], s1 and s1["aiText"][:80]))
        check_b("타로 탭: ② 사주 풀이 — 빈 카드 아님(높이 >100 · 문구 >30자) · 미리보기 + 펼쳐 보기 버튼 보임",
                s2 and s2["visible"] and s2["h"] > 100 and s2["textLen"] > 40 and s2["teaserShown"]
                and "펼쳐" in s2["btnText"] and "사주 풀이" in s2["btnText"] and s2["btnBox"] and s2["btnBox"]["h"] >= 40
                and "좋은 달" in s2["text"] and s2["teaserShown"] is True,
                (s2 and s2["h"], s2 and s2["textLen"], s2 and s2["btnText"], s2 and s2["btnBox"]))
        check_b("타로 탭: ③ 통합 풀이 — 빈 카드 아님(높이 >100 · 문구 >30자) · 미리보기 + 펼쳐 보기 버튼 보임",
                s3 and s3["visible"] and s3["h"] > 100 and s3["textLen"] > 40 and s3["teaserShown"]
                and "펼쳐" in s3["btnText"] and "통합 풀이" in s3["btnText"] and s3["btnBox"] and s3["btnBox"]["h"] >= 40,
                (s3 and s3["h"], s3 and s3["textLen"], s3 and s3["btnText"], s3 and s3["btnBox"]))
        calls = [c.get("stages") for c in LocalHandler.calls]
        check_b("2027 심층 첫 요청은 ①(mirror) 한 단만 — 빈 카드 스피너 없음 · AI 호출 낭비 0",
                calls == [["mirror"]], calls)
        check_b("타로 탭 2027 심층: 가로 넘침 0", page.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth") <= 0, "")
        # 스크린샷 — ②③ 미리보기+버튼이 한 화면에
        scroll_to(page, "#taro-s2", 150)
        shot(page, "preview_v92_tarot_cards.png")

        # ② 펼쳐 보기 클릭 → weather 한 단만 요청 → 그 자리에 채워짐
        page.locator("#taro-s2 [data-ny-stage]").click()
        page.wait_for_function("""() => { const s = document.getElementById('taro-s2'); const ai = s.querySelector('.tr-ai');
          return !!(ai && !ai.hidden && !ai.classList.contains('is-loading') && ai.innerText.length > 80); }""", timeout=12000)
        page.wait_for_timeout(250)
        i2 = page.evaluate(NY_TAROT_INFO)
        s2b = i2["secs"]["taro-s2"]
        check_b("② 펼쳐 보기 클릭 → weather 한 단만 요청",
                [c.get("stages") for c in LocalHandler.calls] == [["mirror"], ["weather"]],
                [c.get("stages") for c in LocalHandler.calls])
        check_b("② 펼쳐 보기 클릭 → 사주 풀이 AI 글이 그 자리에 채워짐 · 미리보기 버튼 접힘",
                s2b["aiHidden"] is False and "AI 풀이" in s2b["aiText"] and s2b["teaserShown"] is False
                and "완드 2" in s2b["aiText"], (s2b["aiHidden"], s2b["teaserShown"], s2b["aiText"][:80]))
        check_b("② 펼친 뒤에도 ③·① 그대로 (① AI 유지 · ③ 미리보기 유지)",
                i2["secs"]["taro-s1"]["aiHidden"] is False and i2["secs"]["taro-s3"]["teaserShown"] is True, "")

        # ③ 펼쳐 보기 클릭 → step 한 단만 요청
        page.locator("#taro-s3 [data-ny-stage]").click()
        page.wait_for_function("""() => { const s = document.getElementById('taro-s3'); const ai = s.querySelector('.tr-ai');
          return !!(ai && !ai.hidden && !ai.classList.contains('is-loading') && ai.innerText.length > 80); }""", timeout=12000)
        page.wait_for_timeout(250)
        i3 = page.evaluate(NY_TAROT_INFO)
        s3b = i3["secs"]["taro-s3"]
        check_b("③ 펼쳐 보기 클릭 → step 한 단만 요청",
                [c.get("stages") for c in LocalHandler.calls] == [["mirror"], ["weather"], ["step"]],
                [c.get("stages") for c in LocalHandler.calls])
        check_b("③ 펼쳐 보기 클릭 → 통합 풀이 AI 글이 그 자리에 채워짐 · 미리보기 버튼 접힘",
                s3b["aiHidden"] is False and "AI 풀이" in s3b["aiText"] and s3b["teaserShown"] is False,
                (s3b["aiHidden"], s3b["teaserShown"], s3b["aiText"][:80]))
        scroll_to(page, "#taro-s2", 150)
        shot(page, "preview_v92_tarot_cards_expanded.png")

        # 종합 탭 — ③ 활성(캐시 재사용) · ①② 펼쳐 보기 · ① 카드 3장 그대로
        before_calls = len(LocalHandler.calls)
        page.locator("#itabAll").click()
        page.wait_for_function("""() => { const r = document.getElementById('result');
          return !r.classList.contains('is-fresh-pending') && r.innerText.indexOf('2027년을 여는 세 가지') !== -1; }""", timeout=12000)
        page.wait_for_function("""() => { const s = document.getElementById('taro-s3'); const ai = s && s.querySelector('.tr-ai');
          return !!(ai && !ai.hidden && ai.innerText.length > 80); }""", timeout=12000)
        page.wait_for_timeout(300)
        ia = page.evaluate(NY_TAROT_INFO)
        a1, a2, a3 = ia["secs"]["taro-s1"], ia["secs"]["taro-s2"], ia["secs"]["taro-s3"]
        check_b("종합 탭 2027 심층: ③ 통합 풀이 AI 채워짐(타로 탭에서 펼친 step 캐시 재사용 · 새 호출 0)",
                a3["aiHidden"] is False and "AI 풀이" in a3["aiText"] and len(LocalHandler.calls) == before_calls,
                (len(LocalHandler.calls), before_calls, a3["aiText"][:60]))
        check_b("종합 탭: ① 타로 풀이 — 카드 3장 + 미리보기 + 펼쳐 보기 버튼 · ② 사주 풀이 — 미리보기 + 버튼(빈 카드 0)",
                a1["cards"] == 3 and a1["teaserShown"] and "펼쳐" in a1["btnText"]
                and a2["teaserShown"] and "펼쳐" in a2["btnText"] and a2["textLen"] > 40,
                (a1["cards"], a1["btnText"], a2["btnText"]))
        page.locator("#taro-s1 [data-ny-stage]").click()
        page.wait_for_function("""() => { const s = document.getElementById('taro-s1'); const ai = s && s.querySelector('.tr-ai');
          return !!(ai && !ai.hidden && !ai.classList.contains('is-loading') && ai.innerText.length > 80); }""", timeout=12000)
        page.wait_for_timeout(200)
        ia2 = page.evaluate(NY_TAROT_INFO)
        check_b("종합 탭에서 ① 펼쳐 보기 → 타로 풀이 AI 채워짐(캐시 재사용 · 새 호출 0)",
                ia2["secs"]["taro-s1"]["aiHidden"] is False and "AI 풀이" in ia2["secs"]["taro-s1"]["aiText"]
                and len(LocalHandler.calls) == before_calls, (len(LocalHandler.calls), before_calls))
        ctx.close()

        # ==================================================================
        print("--- B. 태블릿 가로 가로 넘침·오른쪽 잘림 0 (5 뷰포트) ---")
        # ==================================================================
        LocalHandler.mode = "default"
        LocalHandler.delay = 0.0
        LocalHandler.calls = []
        for (w, h) in ((800, 500), (1024, 640), (1280, 800), (768, 1024), (390, 844)):
            tag = f"{w}×{h}"
            ctx = make_ctx(browser, w, h, seed_for(1967, 3, 8, 11))
            page = ctx.new_page()
            attach(page)
            draw_tarot(page)
            page.wait_for_function("""() => { const b = document.querySelector('#result .tr-ai[data-ai="mirror"]');
              return !!(b && !b.hidden && !b.classList.contains('is-loading') && b.querySelectorAll('.tr-ai__body p').length > 0); }""", timeout=12000)
            page.wait_for_timeout(300)
            o1 = page.evaluate(OV_INFO)
            check_b(f"{tag} 타로 결과: scrollWidth <= clientWidth ({o1['sw']} <= {o1['iw']}) · 넘친 요소 0",
                    o1["sw"] <= o1["iw"] and o1["bsw"] <= o1["iw"] and o1["over"] == [], (o1["sw"], o1["iw"], o1["over"]))
            check_b(f"{tag} 타로 결과: 질문하기 버튼 오른쪽 끝 화면 안 · 질문 바 화면 안",
                    o1["qs"] and o1["qbar"] and o1["qs"]["r"] <= o1["iw"] and o1["qbar"]["r"] <= o1["iw"]
                    and o1["qs"]["l"] >= 0 and o1["qbar"]["l"] >= 0, (o1["qs"], o1["qbar"], o1["iw"]))
            check_b(f"{tag} 타로 결과: AI 풀이 문단 오른쪽 끝 화면 안 ({o1['maxPRight']} <= {o1['iw']}) · 문단 {o1['aiParas']}개",
                    o1["aiParas"] >= 1 and o1["maxPRight"] is not None and o1["maxPRight"] <= o1["iw"], (o1["maxPRight"], o1["iw"], o1["aiParas"]))
            if (w, h) == (1024, 640):
                # 고정 질문 바 + AI 풀이 본문이 함께 보이도록 스크롤해 스크린샷
                scroll_to(page, '#result .tr-ai[data-ai="mirror"]', 150)
                fs = page.evaluate("""() => {
                  const qs = document.getElementById('qSubmit').getBoundingClientRect();
                  const ps = [...document.querySelectorAll('#result .tr-ai__body p')].filter(p => p.getBoundingClientRect().height > 0);
                  const last = ps[ps.length - 1].getBoundingClientRect();
                  return { qsIn: qs.top >= 0 && qs.right <= innerWidth && qs.bottom <= innerHeight, qsBottom: Math.round(qs.bottom),
                           pTop: Math.round(ps[0].getBoundingClientRect().top), pBottom: Math.round(last.bottom), iw: innerWidth };
                }""")
                check_b("1024×640 스크린샷 상태: 질문하기 버튼 화면 안 · AI 풀이 본문 보임",
                        fs["qsIn"] and fs["pTop"] >= 0 and fs["pTop"] < h and fs["pBottom"] > fs["pTop"], fs)
                shot(page, "preview_v92_tablet_landscape.png")
            # 종합 탭 결과에서도 같은 확인
            page.locator("#itabAll").click()
            page.wait_for_function("""() => { const r = document.getElementById('result');
              const b = r.querySelector('.tr-ai[data-ai="step"]');
              return !r.classList.contains('is-fresh-pending') && !!(b && !b.hidden && b.querySelectorAll('.tr-ai__body p').length > 0); }""", timeout=12000)
            page.wait_for_timeout(300)
            o2 = page.evaluate(OV_INFO)
            check_b(f"{tag} 종합 탭: scrollWidth <= clientWidth · 넘친 요소 0 · 질문하기·AI 본문 화면 안",
                    o2["sw"] <= o2["iw"] and o2["bsw"] <= o2["iw"] and o2["over"] == []
                    and o2["qs"]["r"] <= o2["iw"] and o2["qbar"]["r"] <= o2["iw"]
                    and o2["aiParas"] >= 1 and o2["maxPRight"] is not None and o2["maxPRight"] <= o2["iw"],
                    (o2["sw"], o2["iw"], o2["over"], o2["qs"], o2["maxPRight"]))
            # 안드로이드 글자 자동 확대(font boosting) 모사 — 글자를 1.5배로 키워도 넘침 0
            page.evaluate("""() => { const els = [...document.querySelectorAll('body, body *')];
              els.forEach((e) => { const fs = parseFloat(getComputedStyle(e).fontSize); if (fs > 0) e.style.fontSize = (fs * 1.5) + 'px'; }); }""")
            page.wait_for_timeout(250)
            o3 = page.evaluate(OV_INFO)
            check_b(f"{tag} 글자 1.5배 확대 후: scrollWidth <= clientWidth · 넘친 요소 0 · 질문하기·탭 화면 안",
                    o3["sw"] <= o3["iw"] and o3["bsw"] <= o3["iw"] and o3["over"] == []
                    and o3["qs"]["r"] <= o3["iw"] and o3["qbar"]["r"] <= o3["iw"], (o3["sw"], o3["iw"], o3["over"], o3["qs"]))
            ctx.close()

        # ==================================================================
        print("--- C. 종합 탭 한 줄 결론 — '(금 12%, 토 50%)' 괄호 조각 버그 수정 ---")
        # ==================================================================
        OLD_READING = {"id": "v92c", "ts": 1798300000000, "mode": "ask", "q": "지금 하는 일을 계속해도 될까요?",
                       "topic": "job", "topicKey": "job", "topicLabel": "일·사업·이직",
                       "items": [{"n": 0, "rev": False}, {"n": 10, "rev": False}, {"n": 19, "rev": True}]}
        SEED_C = dict(seed_for(1967, 3, 8, 11))
        SEED_C["tarot_reading_v92c"] = json.dumps(OLD_READING, ensure_ascii=False)

        def open_all_headline(mode):
            LocalHandler.mode = mode
            LocalHandler.delay = 0.0
            LocalHandler.calls = []
            c = make_ctx(browser, 390, 844, SEED_C)
            p = c.new_page()
            attach(p)
            p.goto(base + "/?tab=all", wait_until="load")
            p.wait_for_function("""() => { const r = document.getElementById('result'); const vl = r.querySelector('[data-verdict-line]');
              return !!(!r.hidden && vl && !r.classList.contains('is-fresh-pending') && !vl.classList.contains('is-loading')
                && vl.textContent.trim() && vl.textContent.indexOf('불러오는 중') === -1); }""", timeout=12000)
            p.wait_for_timeout(300)
            info_ = p.evaluate(ZONE_INFO)
            return c, p, info_

        # v93 갱신 — 꼬리 절단을 없앴으므로 한 줄 결론은 '신약한 기운…'(50자) 꼬리가 아니라 첫 문장 통째(92자)다.
        expect_front = SCREENSHOT_SENT
        ctx, page, ci = open_all_headline("front_headline")
        v = ci["verdict"]
        check_b("종합 탭(프론트 aiVerdictLine): '(금 12%, 토 50%)' 괄호 안 쉼표에서 끊기지 않음 — '토 50%)과' 조각으로 시작 0",
                "(금 12%, 토 50%)" in v and not v.startswith("토 ") and not bad_fragment(v),
                v)
        check_b("종합 탭(프론트): 한 줄 결론이 수식어 조각 '가진 '으로 시작하지 않는다 — 첫 문장 첫머리부터 통째 유지",
                not v.startswith("가진 ") and v == expect_front and v.startswith("지금 하는 일을 계속할지"), v)
        check_b("종합 탭(프론트): 한 줄 결론이 완결된 한국어 문장(마침표 끝 · 괄호 짝 · 말줄임 0 · 같은 문장 통째)",
                v.endswith("분명해져요.") and balanced(v) and "…" not in v and v == expect_front, (len(v), v))
        check_b("종합 탭(프론트): 단위 테스트·js 기대 문장과 일치", unit is not None and v == unit["js"]["c"],
                (v, unit["js"]["c"] if unit else None))
        scroll_to(page, "#verdictCard", 150)
        shot(page, "preview_v92_combined_headline.png")
        ctx.close()

        ctx, page, ci2 = open_all_headline("server_headline")
        v2 = ci2["verdict"]
        py_v = api._v84_compact_verdict(SCREENSHOT_SENT)
        check_b("종합 탭(서버 verdict): 표시 문장 == 서버 _v84_compact_verdict — 조각 시작 0 · 괄호 통째 · 완결 문장",
                v2 == py_v and "(금 12%, 토 50%)" in v2 and not v2.startswith("토 ") and v2.endswith(".") and balanced(v2), (v2, py_v))
        check_b("종합 탭(서버 verdict): 수식어 조각 '가진 '으로 시작하지 않는다 — 첫 문장 통째 유지",
                not v2.startswith("가진 ") and v2 == expect_front and v2.startswith("지금 하는 일을 계속할지"), v2)
        ctx.close()

        ctx, page, ci3 = open_all_headline("front_decimal")
        v3 = ci3["verdict"]
        exp_dec = unit["js"]["decimal"] if unit else DECIMAL_SENT
        check_b("종합 탭(소수점 케이스): 괄호 안 12.5% 에서 끊지 않고 완결 문장 · 괄호 통째 유지 · js 기대와 일치",
                v3 == exp_dec and "12.5%" in v3 and "(올해 12.5% 상승)" in v3 and v3.endswith("분명해져요.") and balanced(v3), (v3, exp_dec))
        check_b("종합 탭(소수점 케이스): 수식어 조각 '뽑힌 '으로 시작하지 않는다",
                not v3.startswith("뽑힌 ") and not bad_fragment(v3), v3)
        ctx.close()

        # ==================================================================
        print("--- D. 생년월일 변경 → 옛 종합 결과·AI 글 잔존 0 (390×844) ---")
        # ==================================================================
        LocalHandler.mode = "birthtag"
        LocalHandler.delay = 0.0
        LocalHandler.calls = []
        ctx = make_ctx(browser, 390, 844, seed_for(1967, 3, 8, 11))
        page = ctx.new_page()
        attach(page)
        draw_tarot(page, q="지금 하는 일을 계속해도 될까요?")
        page.wait_for_function("""() => { const r = document.getElementById('result'); const b = r.querySelector('.tr-ai[data-ai="mirror"]');
          return !!(b && !b.hidden && !b.classList.contains('is-loading') && r.innerText.indexOf('BIRTH-1967') !== -1); }""", timeout=12000)
        page.wait_for_timeout(200)
        # 종합 탭에서 1967 결과를 먼저 만들어 둔다(캐시 포함)
        page.locator("#itabAll").click()
        page.wait_for_function("""() => { const r = document.getElementById('result'); const b = r.querySelector('.tr-ai[data-ai="step"]');
          return !!(!r.classList.contains('is-fresh-pending') && b && !b.hidden && !b.classList.contains('is-loading')
            && r.innerText.indexOf('BIRTH-1967') !== -1); }""", timeout=12000)
        page.wait_for_timeout(250)
        d1 = page.evaluate(ZONE_INFO)
        pillar_line = lambda yy: page.evaluate("""(yy) => { try { const p = window.SajuPillarsOf({ y: yy, m: 3, d: 8, h: 11, mi: 0 });
          return p.year.text + '년 ' + p.month.text + '월 ' + p.day.text + '일'; } catch (e) { return ''; } }""", yy)
        p1967 = pillar_line(1967)
        p1988 = pillar_line(1988)
        check_b("준비: 종합 탭에 1967 생년월일 결과·한 줄 결론·사주 계산 근거(1967 기둥) 표시",
                "BIRTH-1967" in d1["verdict"] and "BIRTH-1967" in d1["text"] and p1967 != "" and p1967 in d1["text"]
                and (p1988 not in d1["text"]),
                (d1["verdict"], p1967, p1988, p1967 in d1["text"]))

        # 사주 탭에서 태어난 해를 1988 로 변경 (300ms 자동 저장)
        page.locator("#itabSaju").click()
        page.wait_for_timeout(450)
        page.select_option("#selYear", "1988")
        page.wait_for_function("() => { try { return JSON.parse(localStorage.getItem('tarot_birth_profile') || '{}').y === 1988; } catch(e) { return false; } }", timeout=8000)
        page.wait_for_timeout(900)
        st_after = page.evaluate("""() => {
          const out = { birthY: null, readingY: null, storeKeys: [] };
          try { out.birthY = JSON.parse(localStorage.getItem('tarot_birth_profile') || '{}').y; } catch (e) {}
          for (const k of Object.keys(localStorage)) {
            if (k.indexOf('tarot_reading_') === 0) { try { const r = JSON.parse(localStorage.getItem(k)); if (r && r.items && r.items.length) out.readingY = r.birth ? r.birth.y : null; } catch (e) {} }
          }
          try { out.storeKeys = Object.keys(JSON.parse(localStorage.getItem('tarot_ai_store_v2') || '{}')); } catch (e) {}
          return out;
        }""")
        check_b("태어난 해 1988 변경 → 저장된 생년월일 1988 · 들고 있는 카드 결과의 생년월일 스냅샷도 1988",
                st_after["birthY"] == 1988 and st_after["readingY"] == 1988, st_after)
        stale_keys = [k for k in st_after["storeKeys"] if "1967.3.8.11" in k and ("|step|all" in k or "|mirror|tarot" in k)]
        check_b("1988 로 바꾸는 즉시 예전 1967 생년월일로 받은 종합·타로 AI 캐시 삭제(잔존 0)",
                len(stale_keys) == 0, stale_keys)

        # 종합 탭으로 돌아가면 — 바로 로딩(옛 문장 숨김) → 새 1988 결과만
        page.locator("#itabAll").click()
        page.wait_for_timeout(320)
        mid = page.evaluate(ZONE_INFO)
        check_b("종합 탭 재진입 직후: 로딩 상태(is-fresh-pending) · 옛 1967 문장 화면에 안 보임",
                mid["pend"] is True and "BIRTH-1967" not in mid["text"] and p1967 not in mid["text"]
                and ("불러오는 중" in mid["verdict"] or "부르는 중" in mid["verdict"]),
                (mid["pend"], mid["verdict"], mid["text"][:120]))
        if shots:
            shot(page, "preview_v92_profile_change_pending.png")
        page.wait_for_function("""() => { const r = document.getElementById('result'); const vl = r.querySelector('[data-verdict-line]');
          const b = r.querySelector('.tr-ai[data-ai="step"]');
          return !!(!r.classList.contains('is-fresh-pending') && b && !b.hidden && !b.classList.contains('is-loading')
            && vl && vl.textContent.indexOf('BIRTH-1988') !== -1 && r.innerText.indexOf('BIRTH-1988') !== -1); }""", timeout=12000)
        page.wait_for_timeout(300)
        d2 = page.evaluate(ZONE_INFO)
        check_b("종합 탭 최종: 새 1988 생년월일 결과·한 줄 결론·본문만 표시 · 옛 1967 문장 0",
                "BIRTH-1988" in d2["verdict"] and "BIRTH-1988" in d2["text"]
                and "BIRTH-1967" not in d2["text"] and "BIRTH-1967" not in d2["verdict"],
                (d2["verdict"], d2["text"][:160]))
        check_b("종합 탭 최종: 사주 계산 근거도 1988 기둥으로 바뀜 · 1967 기둥 문장 0",
                p1988 != "" and p1988 in d2["text"] and p1967 not in d2["text"],
                (p1967, p1988, p1967 in d2["text"], p1988 in d2["text"]))
        check_b("종합 탭 최종: 가로 넘침 0", d2["sw"] <= d2["iw"], (d2["sw"], d2["iw"]))
        last_calls = [(c.get("stages"), (c.get("birth") or {}).get("solar", {}).get("year") if isinstance(c.get("birth"), dict) else None) for c in LocalHandler.calls]
        step_after = [y for st, y in last_calls if st == ["step"]]
        check_b("1988 변경 뒤 종합 요청의 생년월일이 1988 (1967 요청이 새로 나가지 않음)",
                step_after and 1988 in step_after and step_after[-1] == 1988, last_calls[-4:])
        scroll_to(page, "#verdictCard", 150)
        shot(page, "preview_v92_profile_change.png")
        ctx.close()

        # ==================================================================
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
