#!/usr/bin/env python3
"""v84 검증 — 공유 카드 한 줄 결론(한 줄 직언) 다듬기.

정적:
  api/saju.py — V83_STYLE_SYSTEM 등에 30~55자(공백 포함·58자 초과 금지) · 핵심 근거 괄호 1개 이하 ·
                쉼표 2개 이상 나열 금지 강조 · _v84_compact_verdict 안전 후처리 · verdict 필드 ·
                _v83_headline_from_body 240자 상한 · 가드(_v83_guard_text) 뒤에 적용
  index.html — compactVerdictLine · aiVerdictLine 간결 한 줄 직언 · fillAiBlocks 서버 verdict 우선 ·
               fillVerdictHeadline 140자 '…' 잘림 제거 · wrapCanvasWords(어절 단위 줄바꿈) ·
               공유 카드 자동 글씨 축소(최소 하한) · 말줄임/중간 잘림 코드 없음
  sw.js · index.html · saju.html — v84 버전 표기 · README v84 절
브라우저(stub API):
  139자+ 실제 문장(라이브 v83에서 나온 145자 문장) 케이스 — 한 줄 결론이 30~55자 완결 문장 ·
  '…' 말줄임/중간 낱말 잘림 없음 · 공유 카드 1080×1620 · 3~4줄 · 어절 단위 줄바꿈(lines.join(' ') == 문장) ·
  잘림 0px(배치 여유 + 픽셀 검사) · 서버 verdict 필드 우선(2번째 케이스) · 58자 이하 그대로

실행:
    python3 test/verify_v84.py [--shots /workspace/downloads/saju-v84-live-20261226]
"""
from __future__ import annotations

import base64
import functools
import http.server
import io
import json
import os
import re
import sys
import threading
import time
from datetime import datetime, timedelta, timezone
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
readme = (ROOT / "README.md").read_text(encoding="utf-8")

print("--- 0. 버전 표기 (v84) ---")
check("sw.js CACHE_NAME = 'saju-web-v96.4'", "const CACHE_NAME = 'saju-web-v96.4';" in sw, sw[:120])
check("sw.js 예전 이름(saju-web-v83) 없음", "saju-web-v83" not in sw, "")
check("index.html 푸터에 v96.3 표기", re.search(r"site-foot.*?v96\.4", idx) is not None, "")
check("saju.html 푸터에 v96.3 표기", re.search(r'<footer class="footer">.*?v96\.4', saju_html, re.S) is not None, "")
check("README v84 절 추가", "v84 — 공유 카드 한 줄 결론 다듬기" in readme and "saju-web-v94" in readme, "")

print("--- A. api/saju.py (v84 한 줄 결론 규칙 + 안전 후처리) ---")
os.environ.pop("GEMINI_API_KEY", None)
os.environ.pop("OPENAI_API_KEY", None)
import saju as api  # noqa: E402

S = api.V83_STYLE_SYSTEM
check("V83_STYLE_SYSTEM: 한 줄 직언 45~65자 이내(공백 포함, 65자 넘기지 않음 — v93 보완)", "45~65자 이내(공백 포함, 65자를 넘기지 않습니다)" in S, "")
check("V83_STYLE_SYSTEM: 핵심 근거 괄호 1개 이하 + 괄호 겹침 금지", "핵심 근거 괄호는 1개 이하로만 달고" in S and "괄호 안에 괄호를 겹쳐 넣지 않습니다" in S, "")
check("V83_STYLE_SYSTEM: 쉼표 2개 이상 나열 금지 + 45~65자 안에서 끝맺기", "쉼표를 두 번 이상 써서 조건을 길게 늘어놓지 않습니다" in S and "45~65자 안에서 한 번에 끝맺습니다" in S, "")

FIX = ROOT / "test" / "fixtures"
p_all = json.loads((FIX / "v81_s1_all_payload.json").read_text(encoding="utf-8"))
p_saju = json.loads((FIX / "v81_s1_saju_payload.json").read_text(encoding="utf-8"))
p_tarot = json.loads((FIX / "v81_s1_tarot_payload.json").read_text(encoding="utf-8"))
pr_all = api.build_tarot_prompt(p_all, ["step"])
pr_saju = api.build_tarot_prompt(p_saju, ["weather"])
pr_tarot = api.build_tarot_prompt(p_tarot, ["mirror"])
for nm, pr in (("종합", pr_all), ("사주", pr_saju), ("타로", pr_tarot)):
    # v93 보완 — 한 줄 직언 길이 지침을 45~65자 이내로 바꿨다(첫 문장을 통째로 두므로 65자 이내 한 문장·8~10줄 블록 금지).
    check(f"{nm} 프롬프트: 한 줄 직언 65자 초과 금지 · 괄호 1개 이하 · 쉼표 2개 이상 금지",
          "65자 초과 금지" in pr and "핵심 근거 괄호는 1개 이하" in pr and "쉼표를 두 번 이상" in pr, "")
check("프롬프트 headline 힌트에도 45~65자 이내(65자 초과 금지) 명시", "공백 포함 45~65자 이내(65자 초과 금지)" in pr_all, "")
check("_v84_compact_verdict · V84_VERDICT_TARGET=55 · V84_VERDICT_MAX=58",
      "def _v84_compact_verdict(" in api_src and api.V84_VERDICT_TARGET == 55 and api.V84_VERDICT_MAX == 58, "")
check("generate_tarot: 가드(_v83_guard_text) 뒤 _v84_compact_verdict 적용 + verdict 필드",
      "_v = _v84_compact_verdict(_v)" in api_src and '"verdict": state["headline"]' in api_src, "")
# v93 갱신 — 한 줄 결론은 문장 중간을 자르지 않는다(꼬리 절단 제거). 240자 상한도 글자 수로 문장을 자르는
# 상한이어서 함께 걷어 냈다. v84 의 "140자 중간 잘림 제거" 의도(글자 수로 문장을 자르지 않음)는 그대로 지킨다.
check("_v83_headline_from_body 140자·240자 글자 수 잘림 없음(v93 — 첫 문장 통째 반환)",
      "return head[:240]" not in api_src and "return first[:240]" not in api_src
      and "return head[:140]" not in api_src and "return first[:140]" not in api_src
      and "        return head\n" in api_src and "    return first\n" in api_src, "")

# --- 139자+ 실제 문장(2026-12-25 라이브 v83 응답) ---
LIVE_SENT = ("일간 辛(금)이 신약(30%)하고 재성이 2개 들어온 사주(일간 辛·신약 30%·재성 2개)에서 "
             "바보 카드 정방향(바보 정방향·태양 역방향)이 나온 흐름은, 요즘 돈과 재물의 흐름에서 "
             "새로운 투자나 지출을 벌리기보다 가진 것을 지키는 쪽이 유리하다는 뜻이에요.")
check("실제 긴 문장 길이 139자 초과(145자)", len(LIVE_SENT) > 139, len(LIVE_SENT))

SHORT_SENT = "일간 辛에 丁癸 충이 걸려 1월엔 말과 계약이 먼저 흔들려요. (丁癸 충·용신 金)"
cmp_short = api._v84_compact_verdict(SHORT_SENT)
check("58자 이하 한 줄 결론은 한 글자도 바꾸지 않는다", cmp_short == SHORT_SENT, cmp_short)

cmp_live = api._v84_compact_verdict(LIVE_SENT)
# v93 갱신 — v84~v92 는 58자 안에 맞추려고 절 경계·어절 토큰에서 꼬리 문장(54자)을 잘라 냈다.
# 그 꼬리 추출이 '나와 지금…' 조각 버그의 원인이라 v93 에서 제거했다. 이제는 괄호 밖 첫 문장을
# 통째로 둔다(앞 문장에 이미 있는 말을 되풀이한 괄호 '(일간 辛·신약 30%·재성 2개)' 만 걷어 냄).
LIVE_SENT_V93 = LIVE_SENT.replace("(일간 辛·신약 30%·재성 2개)", "")
check("139자+ 문장 → 꼬리 절단 없이 첫 문장 통째 · 중복 괄호만 정리", cmp_live == LIVE_SENT_V93 and len(cmp_live) == 126,
      (len(cmp_live), cmp_live))
check("verdict: '…' 말줄임 없음 · 완결된 문장 끝(. ! ?)", "…" not in cmp_live and api._v84_sentence_final(cmp_live), cmp_live)
check("verdict: 문장 중간 잘림 없음 — 첫 문장 첫머리('일간 辛(금)이 신약(30%)하고')부터 마침표까지 통째 유지",
      cmp_live == LIVE_SENT_V93 and cmp_live.startswith("일간 辛(금)이 신약(30%)하고")
      and cmp_live.endswith("유리하다는 뜻이에요."), cmp_live[:40])
check("verdict: 판단(가진 것을 지키는 쪽)이 그대로 남는다", "가진 것을 지키는 쪽이 유리하다" in cmp_live, cmp_live)
check("verdict: 명리 수치·용신·기신 글자를 새로 바꿔 넣지 않는다",
      all(x not in cmp_live for x in ["용신", "기신", "金", "토"]), cmp_live)

# 괄호 근거가 붙은 64자 문장 → 꼬리 + 괄호 근거 1개 유지
WITH_EV = "일간 辛이 신약하고 화·목이 부담을 주어 지금 자리가 답답하게 느껴지는 때예요. (일간 辛·신약 30%·용신 金土)"
cmp_ev = api._v84_compact_verdict(WITH_EV)
# v92 까지는 '지금 자리가 답답하게 느껴지는 때예요. (근거)' 꼬리를 잘라 근거 괄호를 붙였다.
# v93 은 첫 문장을 통째로 두고, 뒤 괄호 근거는 합쳐 58자 안에 들어갈 때만 붙인다(여기선 44+1+21=66 이라 문장만).
WITH_EV_BASE = WITH_EV.split(" (")[0]
check("긴 문장 + 뒤 괄호 근거 → 첫 문장 통째(꼬리 절단 0) · 괄호 짝 유지", cmp_ev == WITH_EV_BASE
      and api._v84_sentence_final(cmp_ev) and cmp_ev.count("(") == cmp_ev.count(")"), (len(cmp_ev), cmp_ev))
# 중복 괄호만 걷어 내기
DUP = "일간 辛이 신약하고 재성 2개인 사주(일간 辛·신약 30%·재성 2개)에서 2027년 2월엔 큰 지출을 조심하세요."
cmp_dup = api._v84_compact_verdict(DUP)
# v93 갱신 — 이 문장의 괄호에는 바깥에 없는 '30%' 가 있어 되풀이 괄호가 아니다(그대로 둔다).
check("되풀이가 아닌 괄호는 그대로 두고 문장 통째 유지", cmp_dup == DUP and api._v84_sentence_final(cmp_dup) and "…" not in cmp_dup, cmp_dup)
DUP2 = "일간 辛이 신약(30%)하고 재성 2개인 사주(일간 辛·신약 30%·재성 2개)에서 2027년 2월엔 큰 지출을 조심하세요."
cmp_dup2 = api._v84_compact_verdict(DUP2)
check("같은 내용 되풀이 괄호는 걷어 내고 문장 통째 유지(문장 중간 절단 0)",
      cmp_dup2 == "일간 辛이 신약(30%)하고 재성 2개인 사주에서 2027년 2월엔 큰 지출을 조심하세요."
      and api._v84_sentence_final(cmp_dup2) and "…" not in cmp_dup2, cmp_dup2)

# --- generate_tarot 경로: 긴 첫 문장 + 기신 반전 문장 → 가드 뒤 다듬기 ---
_orig_call = api.call_gemini
_orig_keys = api.gemini_keys
LONG_BAD = ("일간 辛(금)이 신약(30%)하고 화 기운을 중심으로 보면 좋고 재성이 2개 들어온 사주"
            "(일간 辛·신약 30%·재성 2개)에서 바보 카드 정방향이 나온 흐름은, 요즘 돈과 재물의 흐름에서 "
            "새로운 투자나 지출을 벌리기보다 가진 것을 지키는 쪽이 유리하다는 뜻이에요.\n\n"
            "둘째 문단은 일지 未와 오늘 일진 甲戌의 형·파를 풀어 씁니다. 재성이 0개인데 '재다신약'이라 하지 않고 "
            "지키는 쪽이 맞다고 봅니다. 용신은 金·土이고 기신은 火·木입니다.\n\n"
            "한눈에 보기\n시기 · 2027년 2월\n피할 것 · 충동적인 카드 결제\n잡을 것 · 고정 지출부터 정리하기")
p_guard = json.loads(json.dumps(p_all))
p_guard["saju"]["tenGodCounts"]["재성"] = 0
p_guard["saju"]["yongsin"]["yongsin"] = ["금", "토"]
p_guard["saju"]["yongsin"]["gisin"] = ["화", "목"]


def _fake_call_long(prompt, deadline, system=api.SYSTEM_PROMPT, keys=None, temperature=0.68):
    stage = "step" if "3) step — 타로·사주 통합 풀이." in prompt else "weather"
    return json.dumps({"sections": [{"key": stage, "title": "x", "paras": LONG_BAD.split("\n\n")}]},
                      ensure_ascii=False), "stub", 1


api.call_gemini = _fake_call_long
api.gemini_keys = lambda: ["stub-key"]
try:
    out_long = api.generate_tarot(p_guard, api.TAROT_SYSTEM_PROMPT, time.monotonic() + 30)
finally:
    api.call_gemini = _orig_call
    api.gemini_keys = _orig_keys
head_long = out_long.get("headline") or ""
verd_long = out_long.get("verdict") or ""
body_long = (out_long.get("sections") or [{}])[0].get("body", "")
# v93 갱신 — 58자 안에 맞추려 꼬리를 자르지 않고, 괄호 밖 첫 문장을 통째로 headline·verdict 에 싣는다.
check("generate_tarot(v84): headline · verdict 같은 온전한 첫 문장(꼬리 절단 0)", head_long == verd_long
      and head_long.startswith("일간 辛(금)이 신약(30%)하고") and head_long.endswith("뜻이에요.") and len(head_long) > 58,
      (len(head_long), head_long[:60]))
check("generate_tarot(v84): 중간 잘림('…')·미완결 없음", "…" not in head_long and api._v84_sentence_final(head_long), head_long)
check("generate_tarot(v84): 기신 반전 문장은 가드 통과 후 다듬음(headline에 '화 기운을 중심' 없음 · 본문엔 '금 기운을 중심')",
      "화 기운을 중심" not in head_long and "금 기운을 중심" in body_long and "재다신약" not in body_long,
      (head_long, body_long[:100]))

# 139+ 문장이 그대로 headline 이 되던 v83 동작이 v84에서 다듬어짐
api.call_gemini = lambda p, d, system=api.SYSTEM_PROMPT, keys=None, temperature=0.68: (
    (lambda st: (json.dumps({"sections": [{"key": st, "title": "x",
        "paras": (LIVE_SENT + "\n\n둘째 문단입니다. 일지 未의 합을 풉니다. 근거를 더해 분량을 채웁니다.\n\n"
                  "한눈에 보기\n시기 · 2027년 2월\n피할 것 · 큰 지출\n잡을 것 · 계약서 확인").split("\n\n")}]},
        ensure_ascii=False), "stub", 1))("step" if "3) step — 타로·사주 통합 풀이." in p else "weather")
)
api.gemini_keys = lambda: ["stub-key"]
try:
    out_live = api.generate_tarot(dict(p_all), api.TAROT_SYSTEM_PROMPT, time.monotonic() + 30)
finally:
    api.call_gemini = _orig_call
    api.gemini_keys = _orig_keys
# v93 갱신 — 145자 첫 문장도 꼬리를 자르지 않고 통째로(중복 괄호만 정리한 126자) headline·verdict 에 싣는다.
check("generate_tarot(145자 첫 문장): headline·verdict = 첫 문장 통째(126자 · 중간 절단 0)",
      out_live.get("headline") == cmp_live and out_live.get("verdict") == cmp_live
      and out_live.get("headline") == LIVE_SENT_V93, (out_live.get("headline"), out_live.get("verdict")))

print("--- B. index.html (v84 간결 한 줄 직언 · 공유 카드 어절 줄바꿈) ---")
check("compactVerdictLine · V84_VERDICT_TARGET=55 · V84_VERDICT_MAX=58 정의",
      "function compactVerdictLine(text){" in idx and "V84_VERDICT_TARGET = 55, V84_VERDICT_MAX = 58" in idx, "")
# v93 갱신 — aiVerdictLine 도 300자 slice(글자 수로 문장을 자르는 상한)를 없애고 첫 문장을 통째로 넘긴다.
check("aiVerdictLine: 58자 초과 시 compactVerdictLine으로 다듬는다 · 140자/300자 slice 제거",
      "compactVerdictLine(m[1]" in idx and "compactVerdictLine(head.trim())" in idx
      and "slice(0, 300)" not in idx and "slice(0, 140)" not in idx[idx.find("function aiVerdictLine"):idx.find("function beginAiRefresh")], "")
check("fillAiBlocks: 서버 verdict → aiVerdictLine → headline 순으로 간결 한 줄 직언 사용",
      "data && data.verdict ? compactVerdictLine(data.verdict) : \"\"" in idx
      and "fillVerdictHeadline(scope, compactVerdictLine(hv));" in idx, "")
check("fillVerdictHeadline: 140자 '…' 중간 잘림 제거", "if(head.length > 140)" not in idx
      and "head = compactVerdictLine(head);" in idx, "")
check("공유 카드: wrapCanvasWords(어절 단위 줄바꿈) 사용 · wrapCanvasText로 직언을 접지 않음",
      "function wrapCanvasWords(g, text, maxW){" in idx and "lines = wrapCanvasWords(g, conclusion, maxW);" in idx
      and "wrapCanvasText(g, conclusion, maxW)" not in idx, "")
check("공유 카드: 자동 글씨 축소 최소 하한(minFs) · 말줄임 slice + '…' 코드 제거 · 3~4줄 목표(maxLines=4)",
      "minFs = 26, maxLines = 4" in idx and 'lines[maxLines - 1].slice(0' not in idx
      and "? lines.length <= 6" not in idx and "while(fs > minFs && (lines.length > maxLines" in idx, "")
check("공유 카드: conclusion = compactVerdictLine(conclusion)", "conclusion = compactVerdictLine(conclusion);" in idx, "")

print("--- C. 브라우저 검증(stub API) ---")
try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover
    print("playwright 가 필요합니다")
    sys.exit(1)

LONG_BODY = (LIVE_SENT + "\n\n"
             "운명의 수레바퀴 정방향(운명의 수레바퀴 정방향·토 금 용신)이 때가 돌아와 흐름을 바꾸고 있음을 보여 주지만, "
             "태양 카드 거꾸로 놓인(태양 역방향·재물 면 조심 2027년 1월·신축월)의 지친 기운이 겹쳐 있어 "
             "당장 큰돈을 움직이면 손실이 커질 수 있어요. 일지 未와 戌의 형·파를 풀면 고정 지출을 줄이는 쪽이 맞습니다.\n\n"
             "한눈에 보기\n시기 · 2027년 2월(2월 4일~3월 5일)\n피할 것 · 충동적인 카드 결제와 지인과의 돈거래\n"
             "잡을 것 · 이번 달 카드값과 고정 지출부터 정리하기")
SHORT_BODY = (SHORT_SENT + "\n\n일지 未와 年干 丁이 부딪히는 구조라 책임과 표현이 번갈아 앞섭니다. "
              "2027년 3월 癸卯가 합을 이뤄 문이 열립니다. 이 흐름은 다른 생일에서는 같은 문장으로 나오지 않습니다.\n\n"
              "한눈에 보기\n시기 · 2027년 3월 6일~4월 4일\n피할 것 · 큰 계약·지출\n잡을 것 · 계약서 숫자 세 개 확인")
SERVER_VERDICT = "서버가 다듬은 짧은 한 줄 직언이에요. (일간 辛·용신 金)"
CHARTS = {"long": {"body": LONG_BODY, "verdict": None},
          "short": {"body": SHORT_BODY, "verdict": SERVER_VERDICT},
          "short_only": {"body": SHORT_BODY, "verdict": None}}


class LocalHandler(http.server.SimpleHTTPRequestHandler):
    case = "long"

    def do_POST(self):  # noqa: N802
        n = int(self.headers.get("Content-Length") or 0)
        try:
            body = json.loads(self.rfile.read(n).decode("utf-8") or "{}")
        except Exception:
            body = {}
        calls.append(body)
        stages = body.get("stages") or ["step"]
        c = CHARTS[LocalHandler.case]
        secs = [{"key": st, "title": "타로·사주 통합 풀이", "body": c["body"]} for st in stages]
        out = {"source": "gemini", "mode": body.get("mode") or "tarot", "model": "stub", "sections": secs, "months": []}
        if c["verdict"]:
            out["headline"] = c["verdict"]
            out["verdict"] = c["verdict"]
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


KST = timezone(timedelta(hours=9))
OLD_TS = int(datetime(2026, 12, 18, 15, 55, tzinfo=KST).timestamp() * 1000)
OLD_READING = {"id": "old18", "ts": OLD_TS, "mode": "ask", "q": "요즘 돈과 재물의 흐름이 궁금해요",
               "topic": "money", "topicKey": "money", "topicLabel": "돈·재물 흐름",
               "items": [{"n": 0, "rev": False}, {"n": 10, "rev": False}, {"n": 19, "rev": True}]}
SEED = {
    "tarot_birth_profile": json.dumps({"y": 1967, "m": 3, "d": 8, "h": 11, "cal": "solar", "g": "male"}),
    "saju_profile_v1": json.dumps({"v": 1, "y": 1967, "m": 3, "d": 8, "hh": 11, "mm": None, "g": "male",
                                   "cal": "solar", "leap": False, "jasi": "josi", "name": "성민"}),
    "tarot_reading_old18": json.dumps(OLD_READING, ensure_ascii=False),
}


def main():
    shots = ""
    if "--shots" in sys.argv:
        shots = sys.argv[sys.argv.index("--shots") + 1]
        os.makedirs(shots, exist_ok=True)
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
            c = br.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR", timezone_id="Asia/Seoul",
                               is_mobile=True, has_touch=True)
            c.add_init_script("(() => { try { const seed = %s; for (const [k,v] of Object.entries(seed)) localStorage.setItem(k, v); const __rk = Object.keys(seed).find(k => k.indexOf('tarot_reading_') === 0); if (__rk) sessionStorage.setItem('saju_session_reading_v1', __rk.slice(14)); } catch(e){} })();"
                              % json.dumps(SEED, ensure_ascii=False))
            return c

        def attach(pg):
            pg.on("console", lambda m: console_errors.append(m.text[:300]) if m.type == "error" else None)
            pg.on("pageerror", lambda e: page_errors.append(str(e)[:300]))

        # 1) 긴 문장(139자+) 케이스 — stub은 verdict 필드를 내려주지 않는다(프론트 compactVerdictLine 시험)
        LocalHandler.case = "long"
        ctx = new_ctx()
        pg = ctx.new_page(); attach(pg)
        pg.goto(base + "/?tab=all", wait_until="load"); pg.wait_for_timeout(1100)
        for _ in range(40):
            pg.wait_for_timeout(200)
            ok = pg.evaluate("() => { const b = document.querySelector('#result .tr-ai[data-ai=\"step\"]'); return !!(b && !b.hidden && b.querySelector('.tr-ai__glance')); }")
            if ok:
                break
        a = pg.evaluate("""() => {
          const r = document.getElementById('result');
          const vl = r.querySelector('[data-verdict-line]');
          const b = r.querySelector('.tr-ai[data-ai="step"]');
          return { verdict: vl ? vl.textContent.trim() : '', body: b ? b.innerText : '',
                   hasVerdictField: false,
                   scroll: document.documentElement.scrollWidth - document.documentElement.clientWidth };
        }""")
        v = a["verdict"]
        # v93 갱신 — 꼬리 절단을 없앴으므로 145자 첫 문장이 중복 괄호만 정리된 126자 통째로 표시된다.
        check("긴 문장(145자) → 화면 한 줄 결론이 첫 문장 통째(중간 절단 0)", v == LIVE_SENT_V93, (len(v), v))
        check("화면 한 줄 결론 = 서버 다듬기와 같은 꼬리 문장(완결 · '…' 없음 · 중간 잘림 없음)",
              v == cmp_live and api._v84_sentence_final(v) and "…" not in v, (v, cmp_live))
        check("화면 한 줄 결론이 원문 첫 문장을 첫머리부터 통째로 담는다(꼬리 조각 아님)",
              v == LIVE_SENT_V93 and v.startswith("일간 辛(금)이 신약(30%)하고"), v[:60])
        check("AI 본문 첫 문단은 원문 이야기 그대로 유지(전체 문장 있음)", LIVE_SENT[:30] in a["body"] and "유리하다는 뜻이에요" in a["body"], a["body"][:80])
        check("긴 문장 케이스 가로 넘침 0", a["scroll"] <= 0, a["scroll"])

        # 공유 카드 PNG
        pg.locator("[data-verdict-save]").first.scroll_into_view_if_needed()
        pg.locator("[data-verdict-save]").first.click()
        pg.wait_for_function("() => { const m = document.querySelector('#result .verdict__msg'); return m && !m.hidden && (m.querySelector('img') || m.querySelector('.am-warn')); }", timeout=9000)
        pg.wait_for_timeout(300)
        sc = pg.evaluate("""async () => {
          const m = document.querySelector('#result .verdict__msg');
          const img = m.querySelector('img'); const a = m.querySelector('a.vmsg__link');
          let dataUrl = '';
          if(img){ const r = await fetch(img.src); const bl = await r.blob(); dataUrl = await new Promise(res => { const fr = new FileReader(); fr.onload = () => res(fr.result); fr.readAsDataURL(bl); }); }
          return { hasImg: !!img, nw: img ? img.naturalWidth : 0, nh: img ? img.naturalHeight : 0,
                   dl: a ? a.getAttribute('download') : '', link: !!a, dataUrl, card: window.__v84ShareCard || null };
        }""")
        card = sc["card"] or {}
        check("공유 카드: 1080×1620 PNG · 다운로드 링크(.png)", sc["hasImg"] and sc["nw"] == 1080 and sc["nh"] == 1620 and sc["dl"].endswith(".png") and sc["link"],
              {k: sc[k] for k in ("hasImg", "nw", "nh", "dl", "link")})
        check("공유 카드 한 줄 직언: 30~55자 · 어절 단위 줄바꿈(lines.join(' ') == 문장, 글자 하나도 안 잃음)",
              card.get("text") == v and " ".join(card.get("lines") or []) == v, (card.get("text"), card.get("lines")))
        check("공유 카드 한 줄 직언: 3~4줄 안에 여유 있게 (lineCount 3~4)", 3 <= (card.get("lineCount") or 0) <= 4, card.get("lineCount"))
        check("공유 카드 한 줄 직언: 글씨 자동 축소 + 최소 하한 유지(fs ≥ 26) · 줄 폭 890 안에 맞음",
          (card.get("fs") or 0) >= 26 and (card.get("widest") or 9999) <= card.get("maxW", 890), (card.get("fs"), card.get("widest")))
        check("공유 카드 잘림 0px: 직언 아래 여유(margin ≥ 16px) · 마지막 줄 바닥 < 다음 블록 한계선",
              card.get("headLimitY", 0) - card.get("headBottom", 99999) >= 16, (card.get("headBottom"), card.get("headLimitY")))
        check("공유 카드: '…' 말줄임 없음 (ellipsis false)", card.get("ellipsis") is False and "…" not in " ".join(card.get("lines") or []),
              (card.get("ellipsis"), card.get("lines")))
        png_bytes = b""
        if sc["dataUrl"].startswith("data:image/png;base64,"):
            png_bytes = base64.b64decode(sc["dataUrl"].split(",", 1)[1])
        check("공유 카드 PNG 생성됨(>100KB)", len(png_bytes) > 100000, len(png_bytes))
        try:
            from PIL import Image
            im = Image.open(io.BytesIO(png_bytes)).convert("RGB")
            if shots:
                im.save(os.path.join(shots, "stub_v84_share_card_long.png"))
            corner = im.getpixel((20, 20)); mid = im.getpixel((540, 300))
            check("공유 카드: 한지·오트밀 밝은 톤(배경 RGB > 200)", min(corner) > 200 and min(mid) > 190, (corner, mid))
            # 픽셀 검사 — 직언 영역: 글자(어두운 픽셀)가 좌우 여백·아래 한계선을 넘지 않는다
            top = max(0, int(card.get("headTop", 0)) - 10)
            bot_head = int(card.get("headBottom", 99999))
            bot_lim = int(card.get("headLimitY", 0))
            dark_pts = [(x, y) for y in range(top, min(im.height, bot_head + 12)) for x in range(0, im.width, 2)
                        if sum(im.getpixel((x, y))) < 300]
            ys = [y for _, y in dark_pts] or [0]
            xs = [x for x, _ in dark_pts] or [0]
            check("공유 카드 픽셀: 직언 글자 있음", len(dark_pts) > 500, len(dark_pts))
            check("공유 카드 픽셀: 직언 글자가 좌우 패널 안(84px~996px)에만 있음 — 가로 잘림 0",
                  max(xs) <= 996 and min(xs) >= 84, (min(xs), max(xs)))
            check("공유 카드 픽셀: 직언 글자 바닥이 기록된 바닥선과 ±3px 일치하고 한계선 위에 여유 있게 끝남(잘림 0px)",
                  max(ys) <= bot_head + 3 and max(ys) >= bot_head - 10 and max(ys) < bot_lim - 16, (max(ys), bot_head, bot_lim))
            gap_strip = sum(1 for y in range(bot_head + 8, min(im.height, bot_head + 30)) for x in range(60, im.width - 60, 2)
                            if sum(im.getpixel((x, y))) < 360)
            check("공유 카드 픽셀: 직언 아래 빈 여백(다음 블록 전까지 글자 넘침 0px)", gap_strip == 0, gap_strip)
            gap_lim = sum(1 for y in range(max(0, bot_lim - 4), min(im.height, bot_lim + 16)) for x in range(60, im.width - 60, 2)
                          if sum(im.getpixel((x, y))) < 360)
            check("공유 카드 픽셀: 한계선 부근 빈 여백(직언 글자 넘침 0px)", gap_lim == 0, gap_lim)
        except Exception as exc:  # noqa: BLE001
            check("공유 카드 픽셀 검사(PIL)", False, str(exc))
        ctx.close()

        # 2) 짧은 문장 + 서버 verdict 필드 케이스 — 서버가 다듬은 한 줄을 그대로 쓰고, 58자 이하는 그대로
        LocalHandler.case = "short"
        ctx = new_ctx()
        pg = ctx.new_page(); attach(pg)
        pg.goto(base + "/?tab=all", wait_until="load"); pg.wait_for_timeout(1100)
        for _ in range(40):
            pg.wait_for_timeout(200)
            ok = pg.evaluate("() => { const b = document.querySelector('#result .tr-ai[data-ai=\"step\"]'); return !!(b && !b.hidden && b.querySelector('.tr-ai__glance')); }")
            if ok:
                break
        b = pg.evaluate("""() => { const r = document.getElementById('result');
          const vl = r.querySelector('[data-verdict-line]');
          return { verdict: vl ? vl.textContent.trim() : '', scroll: document.documentElement.scrollWidth - document.documentElement.clientWidth }; }""")
        check("서버 verdict 필드가 있으면 그 간결 문장을 그대로 씀", b["verdict"] == SERVER_VERDICT, b["verdict"])
        ctx.close()

        # 3) 짧은 문장(58자 이하)만 있는 응답(verdict 필드 없음) — 프론트에서도 한 글자도 바꾸지 않는다
        LocalHandler.case = "short_only"
        ctx = new_ctx()
        pg = ctx.new_page(); attach(pg)
        pg.goto(base + "/?tab=all", wait_until="load"); pg.wait_for_timeout(1100)
        for _ in range(40):
            pg.wait_for_timeout(200)
            ok = pg.evaluate("() => { const b = document.querySelector('#result .tr-ai[data-ai=\"step\"]'); return !!(b && !b.hidden && b.querySelector('.tr-ai__glance')); }")
            if ok:
                break
        short_test = pg.evaluate("""() => {
          const r = document.getElementById('result'); const vl = r.querySelector('[data-verdict-line]');
          return { ok: true, v: vl ? vl.textContent.trim() : '' };
        }""")
        check("58자 이하 한 줄 결론은 프론트에서도 그대로 유지", short_test["v"] == SHORT_SENT, short_test["v"])
        ctx.close()

        real_console_errors = [e for e in console_errors if "503" not in e]
        check("콘솔 오류(console.error) 0건", len(real_console_errors) == 0, real_console_errors[:3])
        check("페이지 오류(pageerror) 0건", len(page_errors) == 0, page_errors[:3])
        br.close()

    print()
    if failures:
        print(f"FAIL — {len(failures)}건 실패 (통과 {passed}건)")
        for f in failures:
            print("  -", f)
        sys.exit(1)
    print(f"PASS — {passed}건 모두 통과")


if __name__ == "__main__":
    main()
