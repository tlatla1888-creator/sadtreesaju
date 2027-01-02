#!/usr/bin/env python3
"""v93 통합 보완 프리뷰 검증 — 사라·나나 검증 + 추가 코드 점검 보완 사항 (로컬 브랜치 feat/v93-verdict-no-midcut).

정적:
  근거 괄호(ev) 보존 — v93VerdictParts / _v93_verdict_parts · verdictEvidenceOf / _v93_verdict_evidence ·
                        verdictEvidence 필드 · data-verdict-ev · setVerdictEvidence
  문장 절단 안전장치 — 미닫힌 괄호(짝 있는 괄호만 깊이) · Mr. vs. No. v1.0 12.27 · 120자 폴백(V93_FALLBACK_MAX) ·
                        200자 하드 상한(V93_HARD_MAX) · _v84_drop_dup_parens 낱말 경계 검사
  프롬프트 — 한 줄 직언·headline 45~65자 이내 한 문장(8~10줄 블록 금지)
  모바일 압축 CSS · text-wrap:balance · 캡션 '핵심 한마디예요' · AI 풀이 안내 중복 정리 · (역) 기호 · 성별 모름 option/안내 1회

단위:
  test/v93_verdict_unit.mjs (node) — 30건
  JS ↔ Python 100% 일치 (원 13건 + 보완 12건 = 25건)
  generate_tarot(stub) — 82자 첫 문장 + (丁癸 충·용신 金) → headline==verdict==82자, verdictEvidence=='丁癸 충·용신 金'

브라우저(Playwright, stub API, 고정 시계 2026-12-27):
  · 390×844: 결론 카드 압축(첫 화면 65% 미만) · 82자 문장 + '근거 · 丁癸 충·용신 金' 보조 줄 · AI 본문이 첫 화면에 보임
  · 1024×640 태블릿 가로: 82자 문장 2~3줄 정렬 유지 · 넘침 0
  · 서버 verdict + verdictEvidence 경로 동일 표시 · 미닫힌 괄호 300자 문단 → 120자 안팎 폴백 · 넘침 0
  · 성별: #nyGender / #selGender option '모름'(L3504 버그 수정) · 각 화면 성별 모름 안내 1회만 보임
  · AI 풀이 안내 박스와 카드 배지 중복 정리 · 역방향 '(역)' 칩 · ↺ 없음
  · 공유 카드 1080×1620 (82자 + 근거 보조 줄) — 잘림 0 · 겹침 0 · 글자 잃음 0 → share_card_1080x1620.png
  캡처 → downloads/saju-v93-polished-20261227/

실행:
    python3 test/verify_v93_polish.py [--shots /workspace/downloads/saju-v93-polished-20261227]
"""
from __future__ import annotations

import argparse
import base64
import functools
import http.server
import json
import os
import re
import shutil
import struct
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


def png_size(data: bytes):
    if not data or data[:8] != b"\x89PNG\r\n\x1a\n":
        return (0, 0)
    w, h = struct.unpack(">II", data[16:24])
    return (w, h)


GENDER_NOTE = "성별을 ‘모름’으로 두시면 대운의 방향과 시작 나이(대운수)가 남성 기준으로 계산되니 참고만 해 주세요."

A = "완드 2(Two of Wands) 정방향이 나와 지금 계약과 이사 같은 중대한 일을 앞두고 먼 미래의 계획을 세우며 서서히 방향을 정하는 자리예요."
A_EV = A + " (丁癸 충·용신 金)"
EV_SMALL = "일간 辛이 신약해서 지금은 머물러요. (용신 金)"
UNCLOSED = "사주에 (금 12%가 부족한데 " + "아주 긴 문장이 계속 이어지고 " * 15 + "끝이 없어요."
V_FOLD = "일진 乙亥의 재성 때문에 지금 돈줄은 단단히 묶여요(일간 辛·신약 33%·재성 3개·용신 金土) — 들어오는 돈의 길은 서두르지 말고 열어야 해요."

# ---------------------------------------------------------------------------
# 0. 정적 확인
# ---------------------------------------------------------------------------
sw = (ROOT / "sw.js").read_text(encoding="utf-8")
idx = (ROOT / "index.html").read_text(encoding="utf-8")
api_src = (ROOT / "api" / "saju.py").read_text(encoding="utf-8")
readme = (ROOT / "README.md").read_text(encoding="utf-8")

print("--- 0. 정적 확인 — v93 통합 보완 항목 ---")
check("sw.js 버전 유지(v96)", "const CACHE_NAME = 'saju-web-v96.4';" in sw, "")

# 1) 근거 괄호(ev) 보존
check("index.html: v93VerdictParts · compactVerdictLine 은 line, verdictEvidenceOf 는 ev",
      "function v93VerdictParts(text){" in idx and "function compactVerdictLine(text){" in idx
      and "function verdictEvidenceOf(text){" in idx and "return v93VerdictParts(text).ev;" in idx, "")
check("index.html: verdict 카드에 data-verdict-ev 보조 줄 · setVerdictEvidence · fillAiBlocks 에서 evidence 설정",
      'data-verdict-ev hidden' in idx and "function setVerdictEvidence(scope, ev){" in idx
      and "setVerdictEvidence(scope, hev);" in idx and "data.verdictEvidence" in idx, "")
check("index.html: 보조 줄 문구 '근거 · ' 와 CSS .verdict__ev",
      '"근거 · " + txt' in idx and ".verdict__ev{" in idx and ".verdict__ev[hidden]{display:none}" in idx, "")
check("api/saju.py: _v93_verdict_parts · _v93_verdict_evidence · _v84_compact_verdict 래퍼",
      "def _v93_verdict_parts(" in api_src and "def _v93_verdict_evidence(" in api_src
      and "return _v93_verdict_parts(text)[0]" in api_src, "")
check("api/saju.py: generate_tarot 가 verdictEvidence 를 내려보낸다 · 원문(verdicts_raw) 보존",
      '"verdictEvidence": state.get("verdict_evidence") or ""' in api_src
      and 'state.setdefault("verdicts_raw", {})[sec["key"]]' in api_src, "")

# 2) 문장 절단 안전장치
check("index.html: 짝 있는 괄호만 깊이에 센다(v93MatchedBrackets) · 영문 약어(v93AbbrevDot) · 120/200 폴백 상한",
      "function v93MatchedBrackets(str){" in idx and "function v93AbbrevDot(str, i){" in idx
      and "V93_FALLBACK_MAX = 120" in idx and "V93_HARD_MAX = 200" in idx
      and "function v93FallbackLine(t){" in idx, "")
check("api/saju.py: _v93_matched_brackets · _v93_abbrev_dot · V93_FALLBACK_MAX=120 · V93_HARD_MAX=200 · _v93_fallback_line",
      "def _v93_matched_brackets(" in api_src and "def _v93_abbrev_dot(" in api_src
      and "V93_FALLBACK_MAX = 120" in api_src and "V93_HARD_MAX = 200" in api_src
      and "def _v93_fallback_line(" in api_src, "")
check("영문 약어 목록에 mr·vs·no·prof·e.g·i.e·a.m·p.m 포함 · 날짜/버전(숫자.숫자) 보호 유지",
      all(x in api_src for x in ['"mr"', '"vs"', '"no"', '"e.g"', '"i.e"', '"a.m"', '"p.m"'])
      and all(x in idx for x in ['"mr":1', '"vs":1', '"no":1', '"e.g":1', '"i.e":1', '"a.m":1', '"p.m":1']), "")
check("_v84_drop_dup_parens: 부분 문자열 검사 제거 → 낱말 경계 검사(v93TokenInOutside / _v93_token_in_outside)",
      "function v93TokenInOutside(tok, outside){" in idx and "def _v93_token_in_outside(" in api_src
      and "v93TokenInOutside(toks[i].trim(), outside)" in idx
      and "if not _v93_token_in_outside(tok, outside):" in api_src, "")

# 3) 프롬프트 45~65자
check("프롬프트: 한 줄 직언·headline 45~65자 이내 한 문장 · 65자 초과 금지 · 8~10줄 블록 금지",
      api_src.count("45~65자 이내") >= 5 and "65자 초과 금지" in api_src and "8~10줄짜리 긴 블록" in api_src
      and "30~55자" not in api_src, "")

# 4) 모바일 CSS · 캡션 · AI 풀이 배지 중복
check("CSS: .verdict__line text-wrap:balance · 모바일(max-width:520px) 압축 규칙(18px·1.45·버튼 40px)",
      re.search(r"\.verdict__line\{[^}]*text-wrap:balance", idx) is not None
      and re.search(r"@media \(max-width:520px\)\{[^@]*?\.verdict\{[^}]*padding:12px 12px 11px", idx, re.S) is not None
      and re.search(r"@media \(max-width:520px\)\{[^@]*?\.verdict__line\{font-size:18px;line-height:1\.45", idx, re.S) is not None
      and re.search(r"@media \(max-width:520px\)\{[^@]*?\.verdict__btn\{min-height:40px", idx, re.S) is not None, "")
check("캡션: 'AI가 뽑은 카드로 짚은 핵심 한마디예요' / 'AI가 카드와 사주를 함께 엮은 핵심 한마디예요'",
      "AI가 뽑은 카드로 짚은 핵심 한마디예요" in idx and "AI가 카드와 사주를 함께 엮은 핵심 한마디예요" in idx
      and "짚은 한 줄이에요" not in idx and "함께 엮은 한 줄이에요" not in idx, "")
check("AI 풀이 안내 박스: '<b>✦ AI 풀이</b> —' 중복 배지 제거 → '<b>풀이 안내</b>'",
      idx.count('<p class="ai-howto"><b>✦ AI 풀이</b>') == 0 and idx.count('<p class="ai-howto"><b>풀이 안내</b>') == 3, "")

# 5) 역방향 기호 한글화
check("역방향 ' ↺' 0건 · '(역)' 칩/공유 카드 · 다시 뽑기 버튼 '↻' 유지",
      "↺" not in idx and idx.count('items[i].rev ? "(역)" : ""') >= 1
      and 'items[i].rev ? "(역)" : ""' in idx and 'cd.rev ? "(역)" : ""' in idx
      and 'cards[i].rev ? "(역)" : ""' in idx and '"↻ 같은 물음으로 다시 뽑기"' in idx, "")

# 6) 성별 모름 option 버그 · 안내 1회
check("L3504 수정: 2027 성별 <option value=\"\">모름</option> (긴 안내 문구 없음)",
      '<select id="nyGender" aria-label="성별">\n              <option value="">모름</option>' in idx
      and "모름 — 성별을 ‘모름’으로" not in idx, "")
check("성별 모름 안내 문구는 index.html 에 3곳(사주 connect·궁합·2027)만 — 한 섹션 1회",
      idx.count(GENDER_NOTE) == 3, idx.count(GENDER_NOTE))
check("sajuPanel .connect__gender display:none 제거 → 성별 모름일 때 사주 화면에서 한 줄 보임",
      "#sajuPanel .connect__gender{display:none}" not in idx and 'id="connectGenderNote"' in idx, "")
check("2027 성별 field-note 중복 제거(성별 모름은 #nyGenderNote 한 곳만)",
      idx.count('id="nyGenderNote"') == 1 and idx.count('<span class="field-note">성별을 ‘모름’으로') == 0, "")

# 6b) v93 보완(긴급) — 접이식/태블릿 가로 잘림 가드 · 물음 헤더 압축
check("가로 잘림 가드: text-size-adjust:none · .verdict__btn white-space:normal/flex-wrap · .result-q max-width:100% · em 고정폭 제거",
      "text-size-adjust:none" in idx and "-webkit-text-size-adjust:none" in idx
      and ".verdict__actions{display:flex;flex-wrap:wrap;gap:8px;margin:14px 0 0;max-width:100%}" in idx
      and "white-space:normal;word-break:keep-all;overflow-wrap:anywhere;gap:4px;" in idx
      and "max-width:34em" not in idx
      and "#viewRead,#resultZone,#result,.result,.result-head,.result-head--slim,.verdict,.rstage,.tr-ai{width:100%;max-width:100%;min-width:0}" in idx, "")
check("물음 헤더 압축: '물음' 라벨·큰 제목·중복 질문 박스 hidden · result-head--slim · 결론 카드가 먼저",
      '<p class="result-mode" hidden>' in idx and '<p class="result-subject" hidden>' in idx
      and "qBlock.replace('<p class=\"result-q\">', '<p class=\"result-q\" hidden>')" in idx
      and 'class="result-head result-head--slim"' in idx
      # v96 — 한 줄 결론 아래 '한눈에 핵심 요약'을 더하면서 식이 바뀌었다(기존 순서는 그대로: 결론 → 요약 → 기준 한 줄)
      and "var html = verdictHTML(reading, tabView) + quickSumHTML(reading) + readingHeadHTML(reading, mode, opts);" in idx
      and "카드 세 장이 물음에 답하는 자리" in idx, "")
check("기준 한 줄: 결과 날짜·일진 + 조자시·지역시 미보정 기준만 작게 · '사주 계산 · ' 접두 제거",
      "v93 보완 — 큰 '물음' 헤더" in idx and ".result-head--slim .result-calnote::before" in idx
      and "사주 계산 · ' + (reading.birth.jasi" not in idx, "")

# 7) 공유 카드 근거 보조 줄
check("makeResultImage: data-verdict-ev 를 읽어 '근거 · …' 보조 줄을 캔버스에 그리고 높이 계산(evH)에 포함",
      'scope.querySelector("[data-verdict-ev]")' in idx and 'var evLabel = evText ? "근거 · " + evText : "";' in idx
      and "evH = 34 + (evLines.length - 1) * evLh + 6;" in idx and "evBottom: _evBottom" in idx, "")

# ---------------------------------------------------------------------------
# 1. 단위 — node + python 100% 일치
# ---------------------------------------------------------------------------
print("--- 1. 단위 테스트 (node 30건 · JS/Python 100% 일치) ---")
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
    cases, js, ex = unit["cases"], unit["js"], unit["extra_cases"]

    # 원 13건 JS ↔ Python
    keys = ("a", "b", "c", "d", "e", "short", "decimal", "paren_dot", "live145", "with_ev", "dup", "dup2", "two_sent_long")
    diff = [(k, api._v84_compact_verdict(cases[k]), js[k]) for k in keys if api._v84_compact_verdict(cases[k]) != js[k]]
    check(f"JS ↔ Python compactVerdictLine — 원 {len(keys)}건 100% 동일", not diff, diff)

    # 보완 12건 JS ↔ Python
    pairs = [
        ("ev_line", api._v93_verdict_parts(ex["a_ev"])[0], js["parts_aev_line"]),
        ("ev_value", api._v93_verdict_parts(ex["a_ev"])[1], js["parts_aev_ev"]),
        ("with_line", api._v93_verdict_parts(cases["with_ev"])[0], js["parts_with_line"]),
        ("with_ev", api._v93_verdict_parts(cases["with_ev"])[1], js["parts_with_ev"]),
        ("small_line", api._v93_verdict_parts(ex["ev_small"])[0], js["parts_small_line"]),
        ("small_ev", api._v93_verdict_parts(ex["ev_small"])[1], js["parts_small_ev"]),
        ("abbr", api._v84_compact_verdict(ex["abbr_long"]), js["abbr"]),
        ("unclosed", api._v84_compact_verdict(ex["unclosed"]), js["unclosed"]),
        ("unclosed_sent", api._v84_compact_verdict(ex["unclosed_sent"]), js["unclosed_sent"]),
        ("noperiod", api._v84_compact_verdict(ex["noperiod"]), js["noperiod"]),
        ("falsepos", api._v84_compact_verdict(ex["falsepos"]), js["falsepos"]),
        ("token_keep", api._v84_compact_verdict(ex["token_keep"]), js["token_keep"]),
    ]
    diff2 = [(k, a, b) for k, a, b in pairs if a != b]
    check(f"JS ↔ Python 보완 규칙 — {len(pairs)}건 100% 동일", not diff2, diff2)

    # 서버 → 프론트 근거 괄호 경로
    py_ai_line = api._v84_compact_verdict(api._v83_headline_from_body(ex["a_ev_body"]))
    py_ai_ev = api._v93_verdict_evidence(api._v83_headline_from_body(ex["a_ev_body"]))
    check("서버 _v83_headline_from_body → _v84_compact_verdict(82자) · _v93_verdict_evidence(丁癸 충·용신 金) == JS",
          py_ai_line == js["ai_line_aev"] == A and py_ai_ev == js["ev_from_raw"] == "丁癸 충·용신 金", (py_ai_line, py_ai_ev))

    # 핵심 단정
    check("ev 보존: 82자 문장 + 근거 괄호 → 문장은 자르지 않고(82자) 근거는 보조 값으로 보존",
          api._v93_verdict_parts(A_EV) == (A, "丁癸 충·용신 金"), api._v93_verdict_parts(A_EV))
    check("ev 보존: 58자 안(32자)이면 원문 그대로(괄호 포함 한 줄) · 보조 값 없음",
          api._v93_verdict_parts(EV_SMALL) == (EV_SMALL, ""), api._v93_verdict_parts(EV_SMALL))
    check("영문 약어: Mr. · vs. · No. · v1.0 · 12.27 뒤에서 끊지 않음(첫 문장 75자 통째)",
          js["abbr"].startswith("이번 생일은 Mr. Kim과 vs. 비교했을 때 No. 1이고 v1.0 기준 12.27")
          and js["abbr"].endswith("이어지고 있어요."), js["abbr"])
    check("미닫힌 '(' 300자: 문단 전체가 아니라 120자 안팎(≤121) 폴백 + '…'",
          len(js["unclosed"]) <= 121 and js["unclosed"].endswith("…"), (len(js["unclosed"]), js["unclosed"][-20:]))
    check("cut = -1(문장 끝 없는 140자): 120자 폴백 + '…'", len(js["noperiod"]) == 121 and js["noperiod"].endswith("…"),
          len(js["noperiod"]))
    check("'금'·'토'·'수' 오탐 방지: '지금'·'토요일'·'수요일'이 있어도 '(금·토·수 기운)'·'(금 12%·토 50%·수 20%)' 유지",
          "(금·토·수 기운)" in js["falsepos"] and "(금 12%·토 50%·수 20%)" in js["token_keep"],
          (js["falsepos"][-30:], js["token_keep"][-40:]))

# ---------------------------------------------------------------------------
# 1b. generate_tarot(stub) — headline / verdict / verdictEvidence
# ---------------------------------------------------------------------------
print("--- 1b. generate_tarot(stub) — headline·verdict·verdictEvidence ---")
p_all = json.loads((ROOT / "test" / "fixtures" / "v81_s1_all_payload.json").read_text(encoding="utf-8"))
FILLER = " 둘째 문단은 카드 그림과 사주 합충을 풀어 씁니다. 근거를 더해 분량을 채웁니다." * 8
GLANCE_TAIL = "\n\n한눈에 보기\n시기 · 2027년 1월\n피할 것 · 충동적인 계약\n잡을 것 · 숫자 세 개 확인"
_orig_call = api.call_gemini
_orig_keys = api.gemini_keys


def _stub_run(first_text):
    body = first_text + "\n\n" + FILLER + GLANCE_TAIL

    def fake(prompt, deadline, system=api.SYSTEM_PROMPT, keys=None, temperature=0.68):
        stage = "step" if "3) step — 타로·사주 통합 풀이." in prompt else "weather"
        return json.dumps({"sections": [{"key": stage, "title": "x", "paras": body.split("\n\n")}]},
                          ensure_ascii=False), "stub", 1

    api.call_gemini = fake
    api.gemini_keys = lambda: ["stub-key"]
    try:
        return api.generate_tarot(json.loads(json.dumps(p_all)), api.TAROT_SYSTEM_PROMPT, time.monotonic() + 30)
    finally:
        api.call_gemini = _orig_call
        api.gemini_keys = _orig_keys


out_a = _stub_run(A_EV)
check("generate_tarot: 82자 첫 문장 + (丁癸 충·용신 金) → headline == verdict == 82자 문장(근거 괄호는 본문 줄에서 분리)",
      out_a.get("headline") == A and out_a.get("verdict") == A, (out_a.get("headline"), out_a.get("verdict")))
check("generate_tarot: verdictEvidence == '丁癸 충·용신 金' (근거 괄호 보존)",
      out_a.get("verdictEvidence") == "丁癸 충·용신 金", out_a.get("verdictEvidence"))
check("generate_tarot: AI 본문 첫 문장에는 근거 괄호 그대로 남아 있음",
      A_EV in ((out_a.get("sections") or [{}])[0].get("body") or ""), ((out_a.get("sections") or [{}])[0].get("body") or "")[:120])

out_s = _stub_run(EV_SMALL)
check("generate_tarot: 58자 이하(괄호 포함)는 원문 그대로 · verdictEvidence 빈 문자열",
      out_s.get("headline") == EV_SMALL and out_s.get("verdictEvidence") == "", (out_s.get("headline"), out_s.get("verdictEvidence")))

# ---------------------------------------------------------------------------
# 2. 브라우저(Playwright)
# ---------------------------------------------------------------------------
try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover
    print("playwright 가 필요합니다:  pip install playwright")
    sys.exit(1)

FIXED_MS = 1798312200000  # 2026-12-27 04:10 KST


class LocalHandler(http.server.SimpleHTTPRequestHandler):
    mode = "front_a_ev"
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
        if mode == "front_a":
            first = A
        elif mode == "unclosed":
            first = UNCLOSED
        elif mode == "front_fold":
            first = V_FOLD
        else:
            first = A_EV
        sent_body = first + "\n\n" + FILLER + GLANCE_TAIL

        def sec(key, text):
            return {"key": key, "title": {"mirror": "타로 풀이", "weather": "사주 풀이", "step": "타로·사주 통합 풀이"}.get(key, key),
                    "body": text}

        secs = [sec(k, sent_body) for k in stages]
        out = {"source": "stub", "mode": "tarot", "sections": secs}
        if mode == "server_a_ev":
            v = api._v84_compact_verdict(A_EV)
            out["headline"] = v
            out["verdict"] = v
            out["verdictEvidence"] = api._v93_verdict_evidence(A_EV)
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


READING = {"id": "v93p", "ts": 1798300000000, "mode": "ask", "q": "지금 계약하고 이사해도 될까요?",
           "topic": "move", "topicKey": "move", "topicLabel": "계약·이사",
           "items": [{"n": 22, "rev": False}, {"n": 10, "rev": False}, {"n": 19, "rev": True}]}
SEED = dict(seed_for(1967, 3, 8, 11))
SEED["tarot_reading_v93p"] = json.dumps(READING, ensure_ascii=False)
SEED_UNKNOWN = dict(seed_for(1967, 3, 8, 11, g=""))
SEED_UNKNOWN["tarot_reading_v93p"] = json.dumps(READING, ensure_ascii=False)
SEED_NONE = {"saju-install-banner-hidden": "1"}

ZONE_INFO = r"""() => {
  const nrm = (s) => String(s || '').replace(/\s+/g, ' ').trim();
  const de = document.documentElement;
  const r = document.getElementById('result');
  const vl = r.querySelector('[data-verdict-line]');
  const eve = r.querySelector('[data-verdict-ev]');
  const card = document.getElementById('verdictCard');
  const ai = r.querySelector('.tr-ai[data-ai="step"]');
  const aiP = ai ? [...ai.querySelectorAll('.tr-ai__body p')].filter(p => p.getBoundingClientRect().height > 0) : [];
  const howto = r.querySelector('.ai-howto');
  const badge = r.querySelector('.tr-ai__label');
  const keys = [...r.querySelectorAll('.verdict__key')].map(e => nrm(e.textContent));
  const vis = (e) => { if (!e) return false; const st = getComputedStyle(e); const b = e.getBoundingClientRect();
    return st.display !== 'none' && st.visibility !== 'hidden' && !e.hidden && b.width > 0 && b.height > 0; };
  let lineRects = 0, cs = null;
  if (vl) {
    const rg = document.createRange(); rg.selectNodeContents(vl);
    lineRects = [...rg.getClientRects()].filter(x => x.width > 1 && x.height > 1).length;
    cs = getComputedStyle(vl);
  }
  const vr = vl ? vl.getBoundingClientRect() : null, cr = card ? card.getBoundingClientRect() : null;
  const ai0 = aiP[0] ? aiP[0].getBoundingClientRect() : null;
  const over = [...document.querySelectorAll('body *')].filter((e) => {
    const b = e.getBoundingClientRect(); const st = getComputedStyle(e);
    if (b.width <= 0 || b.height <= 0 || st.visibility === 'hidden' || st.display === 'none' || st.position === 'fixed') return false;
    return b.right > de.clientWidth + 0.5;
  }).slice(0, 6).map((e) => ({ tag: e.tagName, id: e.id, cls: String(e.className || '').slice(0, 30), right: Math.round(e.getBoundingClientRect().right) }));
  return {
    verdict: nrm(vl ? vl.textContent : ''),
    ev: nrm(eve ? eve.textContent : ''), evVisible: vis(eve),
    vlScroll: vl ? vl.scrollWidth : 0, vlClient: vl ? vl.clientWidth : 0,
    vlW: vr ? Math.round(vr.width) : 0, vlH: vr ? Math.round(vr.height) : 0,
    cardL: cr ? Math.round(cr.left) : 0, cardR: cr ? Math.round(cr.right) : 0,
    cardTop: cr ? Math.round(cr.top) : 0, cardBottom: cr ? Math.round(cr.bottom) : 0,
    cardH: cr ? Math.round(cr.height) : 0,
    lineRects, ws: cs ? cs.whiteSpace : '', clamp: cs ? (cs.webkitLineClamp || cs.lineClamp || 'none') : '',
    aiVisible: !!(ai && !ai.hidden && aiP.length), aiP0: aiP[0] ? nrm(aiP[0].textContent) : '',
    ai0Top: ai0 ? Math.round(ai0.top) : null,
    qsText: nrm((r.querySelector('[data-qsum-p]') || {}).textContent || ''),
    qsTop: (r.querySelector('#quickSum') ? Math.round(r.querySelector('#quickSum').getBoundingClientRect().top) : null),
    qsBottom: (r.querySelector('#quickSum') ? Math.round(r.querySelector('#quickSum').getBoundingClientRect().bottom) : null),
    qsVisible: vis(r.querySelector('#quickSum')),
    howtoText: nrm(howto ? howto.textContent : ''), howtoVisible: vis(howto),
    badgeText: nrm(badge ? badge.textContent : ''), badgeVisible: vis(badge),
    headText: nrm((r.querySelector('.result-head') || {}).innerText || ''),
    headVisible: vis(r.querySelector('.result-head')),
    headH: (() => { const h = r.querySelector('.result-head'); return h ? Math.round(h.getBoundingClientRect().height) : 0; })(),
    modeVis: vis(r.querySelector('.result-mode')), subjectVis: vis(r.querySelector('.result-subject')),
    qVis: vis(r.querySelector('.result-q')), dateText: nrm((r.querySelector('.result-date') || {}).textContent || ''),
    calText: nrm((r.querySelector('.result-calnote') || {}).textContent || ''),
    verdictBeforeHead: (() => { const v = r.querySelector('.verdict'); const h = r.querySelector('.result-head');
      return !!(v && h && (v.compareDocumentPosition(h) & Node.DOCUMENT_POSITION_FOLLOWING)); })(),
    btnRights: [...r.querySelectorAll('.verdict__btn')].map(e => Math.round(e.getBoundingClientRect().right)),
    btnVisible: [...r.querySelectorAll('.verdict__btn')].every(vis),
    keys, hasRevGlyph: r.innerText.indexOf('↺') !== -1,
    iw: de.clientWidth, sw: de.scrollWidth, over,
  };
}"""

GENDER_INFO = r"""() => {
  const note = "성별을 ‘모름’으로 두시면 대운의 방향과 시작 나이(대운수)가 남성 기준으로 계산되니 참고만 해 주세요.";
  const vis = (e) => { if (!e) return false; const st = getComputedStyle(e); const b = e.getBoundingClientRect();
    return st.display !== 'none' && st.visibility !== 'hidden' && !e.hidden && b.width > 0 && b.height > 0; };
  const root = document.querySelector(argRoot) || document.body;
  const hits = [...root.querySelectorAll('p,span,div,small')].filter(e => {
    if (e.tagName === 'OPTION' || e.tagName === 'SELECT') return false;
    return e.textContent.indexOf(note) !== -1 && vis(e) && [...e.children].every(c => c.textContent.indexOf(note) === -1 || !vis(c));
  }).map(e => e.id || e.className);
  const ny = document.getElementById('nyGender'), sg = document.getElementById('selGender');
  return {
    hits,
    nyOptions: ny ? [...ny.options].map(o => o.textContent) : null,
    nySel: ny ? ny.options[ny.selectedIndex].textContent : null,
    sgOptions: sg ? [...sg.options].map(o => o.textContent) : null,
    sgSel: sg ? sg.options[sg.selectedIndex].textContent : null,
    nyHidden: (document.getElementById('nyGenderNote') || {}).hidden,
    connectHidden: (document.getElementById('connectGenderNote') || {}).hidden,
    connectVisible: vis(document.getElementById('connectGenderNote')),
  };
}"""


def scroll_to(page, sel, offset=140):
    page.evaluate("""(a) => { const e = document.querySelector(a.sel); if (!e) return;
      const y = e.getBoundingClientRect().top + (window.pageYOffset || 0) - a.offset;
      window.scrollTo({ top: Math.max(0, y), behavior: 'instant' }); }""", {"sel": sel, "offset": offset})
    page.wait_for_timeout(350)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", default=os.environ.get("V93_POLISH_SHOTS", ""))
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

    def make_ctx(browser, w, h, seed=None, dsf=None):
        mob = w < 600
        ctx = browser.new_context(viewport={"width": w, "height": h}, locale="ko-KR", timezone_id="Asia/Seoul",
                                  device_scale_factor=dsf or (2 if mob else 1), is_mobile=True, has_touch=True)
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
        })();""" % (FIXED_MS, json.dumps(seed if seed is not None else SEED, ensure_ascii=False)))
        return ctx

    def attach(page):
        page.on("console", lambda m: console_errors.append(m.text[:300]) if m.type == "error" else None)
        page.on("pageerror", lambda e: page_errors.append(str(e)[:300]))

    WAIT_ALL = """() => { const r = document.getElementById('result'); const vl = r.querySelector('[data-verdict-line]');
      const ai = r.querySelector('.tr-ai[data-ai="step"]');
      const ps = ai ? [...ai.querySelectorAll('.tr-ai__body p')].filter(p => p.getBoundingClientRect().height > 0) : [];
      return !!(!r.hidden && vl && !r.classList.contains('is-fresh-pending')
        && vl.textContent.trim() && vl.textContent.indexOf('불러오는 중') === -1
        && ai && !ai.hidden && !ai.classList.contains('is-loading') && ps.length > 0); }"""

    def open_all(browser, w, h, mode, seed=None):
        LocalHandler.mode = mode
        LocalHandler.calls = []
        c = make_ctx(browser, w, h, seed)
        p = c.new_page()
        attach(p)
        p.goto(base + "/?tab=all", wait_until="load")
        p.wait_for_function(WAIT_ALL, timeout=15000)
        p.wait_for_timeout(350)
        return c, p, p.evaluate(ZONE_INFO)

    with sync_playwright() as pw:
        launch_kw = {"args": ["--no-sandbox", "--disable-gpu", "--hide-scrollbars"]}
        if chrome:
            launch_kw["executable_path"] = chrome
        browser = pw.chromium.launch(**launch_kw)

        # ==================================================================
        print("--- 2. 모바일 390×844 — 압축 결론 카드 + 근거 보조 줄 + (역) 칩 + AI 안내 중복 정리 ---")
        # ==================================================================
        ctx, page, info = open_all(browser, 390, 844, "front_a_ev")
        scroll_to(page, "#verdictCard", 130)   # 결과 진입처럼 결론 카드를 화면 맨 위(고정 바 아래)에 앉힌 뒤 측정
        info = page.evaluate(ZONE_INFO)
        v = info["verdict"]
        check_b("390×844: 한 줄 결론 == 완드 2 첫 문장 그대로(82자) · 잘림 0",
                v == A and info["vlScroll"] <= info["vlClient"] + 1, (len(v), v[:60]))
        check_b("390×844: 근거 보조 줄 '근거 · 丁癸 충·용신 金' 표시(본문 문장과 분리)",
                info["evVisible"] and info["ev"] == "근거 · 丁癸 충·용신 金", (info["evVisible"], info["ev"]))
        # v96 — 한 줄 결론 아래에 '한눈에 핵심 요약' 한 문단이 먼저 들어와, AI 본문 첫 문단은 첫 화면 아래로 내려간다.
        #        압축 기준(카드 높이·아래 끝)은 그대로 두고, 첫 화면에 보이는 '카드 아래 첫 글'을 핵심 요약으로 바꿔 잰다.
        check_b("390×844: 결론 카드 높이 압축 — 첫 화면(844px)의 65% 미만 · 카드 아래 핵심 요약 문단이 첫 화면에 보임",
                info["cardH"] < 844 * 0.55 and info["cardBottom"] < 844 * 0.62
                and info["qsVisible"] and len(info["qsText"]) >= 30
                and info["qsTop"] is not None and info["qsTop"] < 844 and info["qsBottom"] < 844
                and info["aiVisible"],
                (info["cardH"], info["cardBottom"], info["qsTop"], info["qsBottom"], len(info["qsText"])))
        check_b("390×844: text-wrap balance 적용 · nowrap/clamp 아님 · 여러 줄 자연 줄바꿈",
                info["lineRects"] >= 3 and info["ws"] != "nowrap" and info["clamp"] in ("none", "", None),
                (info["lineRects"], info["ws"], info["clamp"]))
        check_b("390×844: 카드·화면 가로 넘침 0", info["sw"] <= info["iw"] and info["cardL"] >= 0
                and info["cardR"] <= info["iw"] and info["over"] == [], (info["sw"], info["iw"], info["over"]))
        check_b("390×844: 결과 맨 위에 한 줄 결론 카드가 먼저(물음 라벨·큰 제목·중복 질문 박스는 화면에서 감춤)",
                info["verdictBeforeHead"] and not info["modeVis"] and not info["subjectVis"] and not info["qVis"]
                and info["headVisible"] and len(info["headText"]) <= 110 and info["headH"] <= 48,
                (info["verdictBeforeHead"], info["modeVis"], info["subjectVis"], info["qVis"], info["headText"], info["headH"]))
        check_b("390×844: 결론 아래 작은 기준 한 줄에 날짜·일진·조자시·서울 지역시(-32분) 미보정 기준 포함",
                "오늘 오전" in info["dateText"] and "일진" in info["dateText"] and "乙亥" in info["dateText"]
                and "조자시 기본 · 서울 지역시(-32분) 미보정 기준" in info["calText"],
                (info["dateText"], info["calText"]))
        check_b("390×844: 저장·공유 버튼 우측 끝 ≤ 화면 폭 · 두 버튼 모두 보임",
                info["btnVisible"] and len(info["btnRights"]) == 2 and max(info["btnRights"]) <= info["iw"] + 0.5,
                (info["btnRights"], info["iw"]))
        check_b("역방향 칩 한글화: '태양(역)' · 화면에 '↺' 없음", "태양(역)" in info["keys"] and not info["hasRevGlyph"], info["keys"])
        check_b("AI 풀이 안내 박스 중복 정리: 안내 박스는 '풀이 안내 …'(✦ AI 풀이 배지 아님) · 카드 배지 '✦ AI 풀이'는 유지",
                info["howtoVisible"] and info["howtoText"].startswith("풀이 안내") and "✦ AI 풀이" not in info["howtoText"]
                and info["badgeVisible"] and "AI 풀이" in info["badgeText"], (info["howtoText"][:40], info["badgeText"]))
        shot(page, "mobile_390x844_verdict.png")
        ctx.close()

        # ==================================================================
        print("--- 3. 태블릿 가로 1024×640 — 82자 문장 2~3줄 정렬 유지 ---")
        # ==================================================================
        ctx, page, info = open_all(browser, 1024, 640, "front_a")
        check_b("1024×640: 한 줄 결론 == 완드 2 첫 문장 그대로(82자) · 압축 규칙은 모바일 전용(태블릿 21px 유지)",
                info["verdict"] == A and info["lineRects"] in (2, 3) and info["cardL"] >= 0 and info["cardR"] <= info["iw"]
                and info["sw"] <= info["iw"] and info["over"] == [], (info["lineRects"], info["cardL"], info["cardR"]))
        check_b("1024×640: 근거 보조 줄 없음(근거 괄호 없는 문장) · AI 본문 시작 보임",
                not info["evVisible"] and info["aiVisible"], (info["evVisible"], info["ev"]))
        scroll_to(page, "#verdictCard", 130)
        shot(page, "tablet_1024x640_verdict.png")
        ctx.close()

        # ==================================================================
        print("--- 3b. 접이식·태블릿 가로 비율(840×960 · 900×700) — 우측 1px도 잘리지 않음 + 물음 헤더 압축 ---")
        # ==================================================================
        LocalHandler.mode = "front_fold"
        for (w, h, fname) in ((840, 960, "foldable_840x960_verdict.png"), (900, 700, "tablet_900x700_verdict.png")):
            ctx, page, info = open_all(browser, w, h, "front_fold")
            v = info["verdict"]
            check_b(f"{w}×{h}: 한 줄 결론 = 긴 82자+ 문장 그대로 · 여러 줄 줄바꿈(≥2줄) · 가로 넘침 0",
                    v == V_FOLD and info["lineRects"] >= 2 and info["sw"] <= info["iw"] and info["over"] == []
                    and info["vlScroll"] <= info["vlClient"] + 1 and info["cardL"] >= 0 and info["cardR"] <= info["iw"],
                    (len(v), info["lineRects"], info["sw"], info["iw"], info["cardL"], info["cardR"], info["over"]))
            check_b(f"{w}×{h}: 저장·공유 버튼 우측 끝 ≤ 화면 폭(우측 잘림 0) · 두 버튼 보임",
                    info["btnVisible"] and len(info["btnRights"]) == 2 and max(info["btnRights"]) <= info["iw"] + 0.5
                    and min(info["btnRights"]) > info["cardL"],
                    (info["btnRights"], info["iw"], info["cardL"]))
            check_b(f"{w}×{h}: 물음 라벨·큰 제목·중복 질문 박스 제거(화면에서 안 보임) · 작은 기준 한 줄만 · 결론 카드가 먼저",
                    info["verdictBeforeHead"] and not info["modeVis"] and not info["subjectVis"] and not info["qVis"]
                    and info["headVisible"] and info["headH"] <= 48 and "일진" in info["dateText"]
                    and "조자시 기본 · 서울 지역시(-32분) 미보정 기준" in info["calText"],
                    (info["headText"], info["headH"]))
            check_b(f"{w}×{h}: AI 풀이 안내·배지 중복 정리 · (역) 기호 없음",
                    info["howtoVisible"] and info["howtoText"].startswith("풀이 안내") and not info["hasRevGlyph"], info["howtoText"][:30])
            scroll_to(page, "#verdictCard", 90)
            shot(page, fname)
            ctx.close()

        # ==================================================================
        print("--- 4. 서버 verdict + verdictEvidence 경로 · 미닫힌 괄호 폴백 ---")
        # ==================================================================
        ctx, page, info = open_all(browser, 390, 844, "server_a_ev")
        check_b("서버 verdict + verdictEvidence: 표시 문장 82자 + '근거 · 丁癸 충·용신 金' == 서버 값",
                info["verdict"] == api._v84_compact_verdict(A_EV) == A
                and info["ev"] == "근거 · " + api._v93_verdict_evidence(A_EV)
                and info["evVisible"], (info["verdict"][:40], info["ev"]))
        ctx.close()

        ctx, page, info = open_all(browser, 390, 844, "unclosed")
        check_b("미닫힌 '(' 300자 문단: 결론 줄은 120자 안팎(≤121)으로 멈추고 화면 넘침 0",
                len(info["verdict"]) <= 121 and info["verdict"].endswith("…") and info["sw"] <= info["iw"]
                and info["over"] == [] and info["vlScroll"] <= info["vlClient"] + 1,
                (len(info["verdict"]), info["verdict"][-20:], info["over"]))
        ctx.close()

        # ==================================================================
        print("--- 5. 성별 모름 option(L3504) · 안내 문구 1회 노출 ---")
        # ==================================================================
        ctx = make_ctx(browser, 390, 844, SEED_NONE)
        page = ctx.new_page(); attach(page)
        page.goto(base + "/?mode=2027", wait_until="load")
        page.wait_for_timeout(900)
        g = page.evaluate(GENDER_INFO.replace("argRoot", "'#viewNewyear'"))
        check_b("2027 입력 폼: 성별 option 이 정확히 ['모름','남성','여성'] (L3504 긴 문구 제거)",
                g["nyOptions"] == ["모름", "남성", "여성"], g["nyOptions"])
        check_b("2027 입력 폼: 기본 선택 = '모름' · 긴 안내가 option 글자에 섞이지 않음",
                g["nySel"] == "모름" and all("성별을 ‘모름’" not in x for x in (g["nyOptions"] or [])), g["nySel"])
        page.locator("#nyGender").scroll_into_view_if_needed()
        page.wait_for_timeout(250)
        try:
            page.locator("#nyForm, #nyGender").first.screenshot(path=os.path.join(shots, "_tmp_form.png")) if shots else None
        except Exception:  # noqa: BLE001
            pass
        if shots:
            try:
                if os.path.exists(os.path.join(shots, "_tmp_form.png")):
                    os.remove(os.path.join(shots, "_tmp_form.png"))
            except OSError:
                pass
        scroll_to(page, "#nyGender", 320)
        shot(page, "mobile_390x844_gender_select.png")
        ctx.close()

        ctx = make_ctx(browser, 390, 844, SEED_UNKNOWN)
        page = ctx.new_page(); attach(page)
        page.goto(base + "/?mode=2027", wait_until="load")
        page.wait_for_timeout(900)
        g = page.evaluate(GENDER_INFO.replace("argRoot", "'#viewNewyear'"))
        check_b("2027 결과(성별 모름 저장값): 성별 모름 안내가 화면에 1회만 보임 · 선택 = '모름'",
                g["hits"] == ["nyGenderNote"] and g["nySel"] == "모름" and g["nyHidden"] is False, g)
        page.goto(base + "/?tab=saju", wait_until="load")
        page.wait_for_timeout(900)
        g2 = page.evaluate(GENDER_INFO.replace("argRoot", "'#sajuPanel'"))
        check_b("사주 보기(성별 모름): 성별 모름 안내가 화면에 1회만 보임(connectGenderNote) · #selGender 옵션 '모름'",
                g2["hits"] == ["connectGenderNote"] and g2["connectVisible"] is True
                and g2["sgOptions"] == ["모름", "남성", "여성"] and g2["sgSel"] == "모름", g2)
        ctx.close()

        # ==================================================================
        print("--- 6. 공유 카드 1080×1620 — 82자 + 근거 보조 줄 잘림 0 · 겹침 0 ---")
        # ==================================================================
        LocalHandler.mode = "front_a_ev"
        ctx = make_ctx(browser, 390, 844, SEED)
        page = ctx.new_page(); attach(page)
        page.goto(base + "/?tab=all", wait_until="load")
        page.wait_for_function(WAIT_ALL, timeout=15000)
        page.wait_for_timeout(350)
        page.locator("[data-verdict-save]").first.scroll_into_view_if_needed()
        page.locator("[data-verdict-save]").first.click()
        page.wait_for_function("""() => { const im = document.querySelector('#result [data-verdict-msg] img');
          return !!(window.__v84ShareCard && im && im.getAttribute('src')); }""", timeout=15000)
        card = page.evaluate("() => window.__v84ShareCard")
        src = page.evaluate("""async () => { const im = document.querySelector('#result [data-verdict-msg] img');
          const s = im.getAttribute('src');
          if (s.indexOf('data:image/png') === 0) return s;
          const blob = await (await fetch(s)).blob();
          return await new Promise((res) => { const fr = new FileReader(); fr.onload = () => res(fr.result); fr.readAsDataURL(blob); }); }""")
        raw = base64.b64decode(src.split(",", 1)[1])
        wpx, hpx = png_size(raw)
        if shots:
            with open(os.path.join(shots, "share_card_1080x1620.png"), "wb") as fh:
                fh.write(raw)
        check_b("공유 카드 PNG 1080×1620 생성", (wpx, hpx) == (1080, 1620), (wpx, hpx))
        check_b("공유 카드: 한 줄 직언 == 82자 문장 통째 · 어절 줄바꿈으로 글자 잃음 0 · '…' 추가 없음",
                card.get("text") == A and " ".join(card.get("lines") or []) == A and not card.get("ellipsis")
                and not card.get("cut"), (card.get("textLen"), card.get("lineCount")))
        check_b("공유 카드: 4줄 안 · 줄 폭 890 이내 · 글씨 자동 축소(≥26)",
                (card.get("lineCount") or 0) <= 4 and (card.get("widest") or 0) <= (card.get("maxW") or 0)
                and (card.get("fs") or 0) >= 26, (card.get("lineCount"), card.get("widest"), card.get("fs")))
        check_b("공유 카드: 근거 보조 줄 '근거 · 丁癸 충·용신 金' 렌더링(1~2줄) · 본문 아래 · 아래 블록과 겹침 0",
                card.get("evText") == "丁癸 충·용신 金" and 1 <= len(card.get("evLines") or []) <= 2
                and card.get("evTop", 0) > card.get("headBottom", 0) + 8
                and card.get("evBottom", 9999) <= card.get("headLimitY", 0) + 1,
                (card.get("evText"), card.get("evLines"), card.get("evTop"), card.get("evBottom"), card.get("headLimitY")))
        check_b("공유 카드: 한 줄 직언 아래끝 ≤ headLimitY (좋은 달·카드·바닥 글과 안 겹침)",
                card.get("headBottom", 9999) <= card.get("headLimitY", 0) + 1, (card.get("headBottom"), card.get("headLimitY")))
        ctx.close()

        # 근거 보조 줄이 없는 경우(기존 82자) 공유 카드도 그대로
        LocalHandler.mode = "front_a"
        ctx = make_ctx(browser, 390, 844, SEED)
        page = ctx.new_page(); attach(page)
        page.goto(base + "/?tab=all", wait_until="load")
        page.wait_for_function(WAIT_ALL, timeout=15000)
        page.wait_for_timeout(350)
        page.locator("[data-verdict-save]").first.scroll_into_view_if_needed()
        page.locator("[data-verdict-save]").first.click()
        page.wait_for_function("""() => !!(window.__v84ShareCard && document.querySelector('#result [data-verdict-msg] img'))""", timeout=15000)
        card2 = page.evaluate("() => window.__v84ShareCard")
        check_b("공유 카드(근거 보조 줄 없는 82자 문장): ev 줄 없음(evLines 0) · 잘림 0 · headBottom ≤ headLimitY",
                card2.get("evText") == "" and len(card2.get("evLines") or []) == 0
                and card2.get("headBottom", 9999) <= card2.get("headLimitY", 0) + 1, (card2.get("evText"), card2.get("headLimitY")))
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
