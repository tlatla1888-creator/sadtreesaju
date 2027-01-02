#!/usr/bin/env python3
"""v83 검증 — 명리 한방(이야기체·한눈에 보기) · 버그 5건 · 공유카드 · 라이브 준비.

정적:
  api/saju.py — V83_STYLE_SYSTEM(TAROT_SYSTEM_PROMPT 37번) · ▸ 다섯 칸 소제목 폐지 · 한눈에 보기(시기·피할 것·잡을 것) ·
                보험 문장 금지 · _v83_headline_from_body / _v83_has_glance / _v83_strip_arrows ·
                v70~v72 가드레일 유지 · v82 질문 직결 유지
  index.html — 버그 5건(면책 띄어쓰기·사주 문구 / 조사 ~예요 / 만능 문구 제거 / 대문 별 점 제거·질문 안내 /
                오행 개수 강조·반올림 표시) · 한눈에 보기 박스 파싱/렌더 · 공유카드(일주 별명·합충·좋은 달/조심할 달)
  sw.js · index.html · saju.html — v83 버전 표기
브라우저(stub API):
  대문 안내·먼지 점 제거·스크롤 0 / 사주 탭 금·토예요·면책 문구·▸ 0·한눈에 보기 / ?tab=all 오늘 날짜·일진 /
  공유 카드 PNG 1080×1620 한지 톤

실행:
    python3 test/verify_v83.py [--shots /workspace/downloads/saju-v83-live-20261225]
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
app_js = (ROOT / "app.js").read_text(encoding="utf-8")
style_css = (ROOT / "style.css").read_text(encoding="utf-8")
readme = (ROOT / "README.md").read_text(encoding="utf-8")

print("--- 0. 버전 표기 (v83) ---")
check("sw.js CACHE_NAME = 'saju-web-v96.4'", "const CACHE_NAME = 'saju-web-v96.4';" in sw, sw[:120])
check("sw.js 예전 이름(saju-web-v82) 없음", "saju-web-v82" not in sw, "")
check("index.html 푸터에 v96.3 표기", re.search(r"site-foot.*?v96\.4", idx) is not None, "")
check("saju.html 푸터에 v96.3 표기", re.search(r'<footer class="footer">.*?v96\.4', saju_html, re.S) is not None, "")
check("README v83 절 추가", "v83" in readme and "saju-web-v94" in readme, "")

print("--- A. api/saju.py (v83 명리 직언 서사) ---")
os.environ.pop("GEMINI_API_KEY", None)
os.environ.pop("OPENAI_API_KEY", None)
import saju as api  # noqa: E402

sys_p = api.TAROT_SYSTEM_PROMPT
check("V83_STYLE_SYSTEM 정의 + TAROT_SYSTEM_PROMPT 37번으로 추가",
      "V83_STYLE_SYSTEM = (" in api_src and '"37. " + V83_STYLE_SYSTEM' in api_src
      and "37. v83 명리·타로 직언 서사 원칙" in sys_p, "")
check("V83: 뻔한 심리학·일상 위로 금지 + 사주 글자·합충·십성·용신·월운·카드 근거만",
      "뻔한 심리학·일상 위로 말투" in api.V83_STYLE_SYSTEM and "합충·십성·용신" in api.V83_STYLE_SYSTEM
      and "뽑힌 타로 카드" in api.V83_STYLE_SYSTEM, "")
check("V83: ▸ 다섯 칸 소제목 폐지 명시", "소제목 방식은 전면 폐지" in api.V83_STYLE_SYSTEM and "'▸' 글자를 한 번도 쓰지 않습니다" in api.V83_STYLE_SYSTEM, "")
check("V83: 보험 문장 전면 금지 ('다만 ~ 조건이면 그때 다시 보세요')",
      "보험 문장 전면 금지" in api.V83_STYLE_SYSTEM and "다시 생각해 보세요" in api.V83_STYLE_SYSTEM, "")
check("V83: 맨 아래 '한눈에 보기' 네 줄(시기·피할 것·잡을 것) 지시",
      all(x in api.V83_STYLE_SYSTEM for x in ["한눈에 보기", "시기 · ...", "피할 것 · ...", "잡을 것 · ..."]), "")
check("V83: 기존 가드레일 비약화 금지 + v82 질문 직결 유지 명시",
      "한 글자도 약화하지 않습니다" in api.V83_STYLE_SYSTEM and "v82 질문 직결" in api.V83_STYLE_SYSTEM, "")

FIX = ROOT / "test" / "fixtures"
p_saju = json.loads((FIX / "v81_s1_saju_payload.json").read_text(encoding="utf-8"))
p_all = json.loads((FIX / "v81_s1_all_payload.json").read_text(encoding="utf-8"))
p_tarot = json.loads((FIX / "v81_s1_tarot_payload.json").read_text(encoding="utf-8"))
OLD_HEADINGS = ["▸ 한 줄 판정", "▸ 겉과 속 (가려운 곳 콕)", "▸ 시기 · 절대 피할 함정", "▸ 딱 1가지 행동 & 따뜻한 한마디", "▸ 근거 ("]
pr_all = api.build_tarot_prompt(p_all, ["step"])
pr_saju = api.build_tarot_prompt(p_saju, ["weather"])
pr_tarot = api.build_tarot_prompt(p_tarot, ["mirror"])
for nm, pr in (("종합", pr_all), ("사주", pr_saju), ("타로", pr_tarot)):
    check(f"{nm} 프롬프트: v83 직언 서사 + 한눈에 보기 · ▸ 다섯 칸 소제목 없음",
          "v83 직언 서사" in pr and "[v83 직언 서사" in pr and all(h in pr for h in ["한눈에 보기", "시기 · ...", "피할 것 · ...", "잡을 것 · ..."])
          and all(x not in pr for x in OLD_HEADINGS), [x for x in OLD_HEADINGS if x in pr])
    check(f"{nm} 프롬프트: 보험 문장 금지 · ▸ 소제목 금지 지시", "보험 문장" in pr and "소제목을 쓰지 않습니다" in pr, "")
check("사주(weather) 프롬프트: 카드 이야기 금지 유지", "카드 이야기는 한 마디도 하지 않습니다" in pr_saju, "")
check("타로(mirror) 프롬프트: 사주·오행·일간 언급 금지 유지", "사주·오행·일간" in pr_tarot, "")
check("가드레일 상수·시스템 프롬프트 유지",
      all(x in api_src for x in ["V70_NO_FABRICATION = (", "V70_REALITY_CHECK = (", "V70_NO_CONTRADICTION = (",
                                 "V71_GANZHI_GUARD = (", "V72_TENSE_SYSTEM = (", "V82_FOCUS_SYSTEM = ("])
      and all(x in sys_p for x in ["근거 꾸며내기 금지", "모순 금지", "v71 연·월 간지 경계 가드", "v72", "v81 풀이 품질 원칙", "v82 질문 직결 원칙"]), "")
check("v82 질문 집중 블록은 v83에서도 유지(질문 원문 + 금지 목록)",
      "[v82 질문 집중 — 이 질문에만 100% 답한다]" in api.build_tarot_prompt({**p_saju, "question": "직업을 바꾸고 싶어요", "topicKey": "job"}, ["weather"])
      and "현재 업무 서류와 일정을 정리/점검하세요" in api.build_tarot_prompt({**p_saju, "question": "직업을 바꾸고 싶어요", "topicKey": "job"}, ["weather"]), "")

check("_v83_headline_from_body / _v83_has_glance / _v83_strip_arrows 정의",
      all(x in api_src for x in ["def _v83_headline_from_body(", "def _v83_has_glance(", "def _v83_strip_arrows("]), "")
SAMPLE_V83 = ("일간 辛에 丁癸 충이 걸려 1월엔 말과 계약이 먼저 흔들려요. (丁癸 충·용신 金)\n\n"
              "일지 未와 월지 卯가 반합을 이뤄 안정을 받칩니다. (일간 辛·신약 30%)\n\n"
              "한눈에 보기\n시기 · 2027년 1월 5일~2월 3일\n피할 것 · 큰 지출\n잡을 것 · 계약서 숫자 세 개 확인")
check("_v83_headline_from_body: 첫 문단 첫 문장 + 바로 뒤 괄호 근거",
      api._v83_headline_from_body(SAMPLE_V83) == "일간 辛에 丁癸 충이 걸려 1월엔 말과 계약이 먼저 흔들려요. (丁癸 충·용신 金)", api._v83_headline_from_body(SAMPLE_V83))
check("_v83_has_glance: 한눈에 보기 3줄 있음 / 없으면 False",
      api._v83_has_glance(SAMPLE_V83) and not api._v83_has_glance("이야기만 있습니다."), "")
stripped = api._v83_strip_arrows("▸ 한 줄 판정\n지금은 옮기지 마세요.\n\n▸ 근거 (사주 명식)\n일지 未가 힘을 줍니다.")
check("_v83_strip_arrows: ▸ 소제목 표시 제거 · 내용은 유지", "▸" not in stripped and "지금은 옮기지 마세요." in stripped and "일지 未가 힘을 줍니다." in stripped, stripped)
check("build_expand_prompt: v83 전용 분량 보정 분기", "v83 직언 서사" in api_src and "분량 보정 (v83)" in api_src, "")

# --- generate_tarot 모의 호출: v83 본문 → headline = 첫 문장 ---
_orig_call = api.call_gemini
_orig_keys = api.gemini_keys


def _fake_call_v83(prompt, deadline, system=api.SYSTEM_PROMPT, keys=None, temperature=0.68):
    stage = "step" if "3) step — 타로·사주 통합 풀이." in prompt else "weather"
    data = {"sections": [{"key": stage, "title": "x", "paras": SAMPLE_V83.split("\n\n")}]}
    return json.dumps(data, ensure_ascii=False), "stub", 1


api.call_gemini = _fake_call_v83
api.gemini_keys = lambda: ["stub-key"]
try:
    out_v83 = api.generate_tarot(dict(p_saju), api.TAROT_SYSTEM_PROMPT, time.monotonic() + 30)
finally:
    api.call_gemini = _orig_call
    api.gemini_keys = _orig_keys
check("generate_tarot(v83): headline = 첫 문단 첫 문장 그대로",
      out_v83.get("headline") == "일간 辛에 丁癸 충이 걸려 1월엔 말과 계약이 먼저 흔들려요. (丁癸 충·용신 金)", out_v83.get("headline"))
_vb = (out_v83.get("sections") or [{}])[0].get("body", "")
check("generate_tarot(v83): 본문에 ▸ 없음 · 한눈에 보기 유지",
      "▸" not in _vb and "한눈에 보기" in _vb and "시기 ·" in _vb, _vb[:120])

print("--- A2. v83 가드레일 (용신·기신 반전 · 재다신약 오용 · 건강 단정) ---")
check("V83_GUARD_SYSTEM 정의 + TAROT_SYSTEM_PROMPT 38번으로 추가",
      "V83_GUARD_SYSTEM = (" in api_src and '"38. " + V83_GUARD_SYSTEM' in api_src
      and "38. v83 정확도 가드" in sys_p and "v83 정확도 가드" in api.V83_GUARD_SYSTEM, "")
check("프롬프트: 용신(도움)·기신(부담) 절대 뒤바꿈 금지 + 예('화 기운을 중심으로' 금지)",
      "용신(도움)과 기신(부담)을 절대 뒤바꾸지 않습니다" in api.V83_GUARD_SYSTEM
      and "화 기운을 중심으로" in api.V83_GUARD_SYSTEM and "틀린 문장입니다" in api.V83_GUARD_SYSTEM, "")
check("프롬프트: '재다신약'은 재성 3개 이상일 때만",
      "재성(편재+정재)이 3개 이상일 때만" in api.V83_GUARD_SYSTEM and "재성이 0~2개인데 '재다신약'" in api.V83_GUARD_SYSTEM, "")
check("프롬프트: 건강 단정·보약·특정 맛 권고 금지",
      "병명·증상을 단정하지 않습니다" in api.V83_GUARD_SYSTEM and "보약·특정 맛" in api.V83_GUARD_SYSTEM, "")
check("모든 v83 요청 프롬프트에 [v83 가드] 포함", "- [v83 가드] " + api.V83_GUARD_SYSTEM in pr_all
      and "- [v83 가드] " + api.V83_GUARD_SYSTEM in pr_saju, "")

G_PAY = {"saju": {"tenGodCounts": {"재성": 0, "관성": 3}, "yongsin": {"yongsin": ["수", "토"], "gisin": ["화", "목"]}}}
g0 = api._v83_guard_text("재성 0개·관성 3개로 일간이 신약한 '재다신약' 구조입니다.", G_PAY)
check("후처리: 재성 0개면 '재다신약'을 걷어 낸다", "재다신약" not in g0 and "신약한" in g0, g0)
g0b = api._v83_guard_text("신약한 '재다신약' 구조입니다.",
                          {"saju": {"tenGodCounts": {"재성": 3}, "yongsin": {"yongsin": ["수", "토"], "gisin": ["화", "목"]}}})
check("후처리: 재성이 3개면 '재다신약' 유지", "재다신약" in g0b, g0b)
g1 = api._v83_guard_text("화 기운을 중심으로 살펴보면 좋고, 목을 보태 보세요.", G_PAY)
check("후처리: 용신 수·토인데 '화 기운을 중심으로' → '수 기운을 중심으로'로 바로잡음",
      "화 기운을 중심" not in g1 and "수 기운을 중심" in g1, g1)
check("후처리: 기신 '목을 보태' → '수를 보태'(조사까지 맞춤)", "목을 보태" not in g1 and "수를 보태" in g1, g1)
g2 = api._v83_guard_text("화 기운을 중심으로 보세요.",
                         {"saju": {"tenGodCounts": {"재성": 1}, "yongsin": {"yongsin": ["화", "토"], "gisin": ["목"]}}})
check("후처리: 용신에 든 '화'는 그대로 둔다", "화 기운을 중심" in g2, g2)
g3 = api._v83_guard_text("기신인 화 기운을 조심하세요.", G_PAY)
check("후처리: '화 기운을 조심하세요' 같은 올바른 기신 문장은 건드리지 않는다", g3 == "기신인 화 기운을 조심하세요.", g3)

# generate_tarot 경로에서도 가드가 적용되는지 (재성 0 + 기신 '화 기운을 중심으로')
BAD_BODY = ("일간 辛이 약해 화 기운을 중심으로 보면 좋아요. (용신 金·토)\n\n"
            "재성 0개·관성 3개로 신약한 '재다신약' 구조입니다. 돈보다 맡은 자리에서 실력을 쌓는 편이 맞습니다. "
            "그 결을 월운으로 풀면 2027년 3월 문이 열리고, 계약서 숫자를 세 번 확인하는 습관이 받쳐 줍니다.\n\n"
            "한눈에 보기\n시기 · 2027년 3월\n피할 것 · 큰 지출\n잡을 것 · 계약서 확인")
p_guard = json.loads(json.dumps(p_saju))
p_guard["saju"]["tenGodCounts"]["재성"] = 0
p_guard["saju"]["tenGodCounts"]["관성"] = 3


def _fake_call_bad(prompt, deadline, system=api.SYSTEM_PROMPT, keys=None, temperature=0.68):
    stage = "step" if "3) step — 타로·사주 통합 풀이." in prompt else "weather"
    return json.dumps({"sections": [{"key": stage, "title": "x", "paras": BAD_BODY.split("\n\n")}]}, ensure_ascii=False), "stub", 1


api.call_gemini = _fake_call_bad
api.gemini_keys = lambda: ["stub-key"]
try:
    out_bad = api.generate_tarot(p_guard, api.TAROT_SYSTEM_PROMPT, time.monotonic() + 30)
finally:
    api.call_gemini = _orig_call
    api.gemini_keys = _orig_keys
_bad_body = (out_bad.get("sections") or [{}])[0].get("body", "")
check("generate_tarot 후처리: 기신 반전 문장·재다신약이 결과 본문에 남지 않음",
      "화 기운을 중심" not in _bad_body and "재다신약" not in _bad_body and "금 기운을 중심" in _bad_body, _bad_body[:120])
check("generate_tarot 후처리: 한 줄 결론(headline)에도 가드 적용",
      "화 기운을 중심" not in (out_bad.get("headline") or "") and "재다신약" not in (out_bad.get("headline") or ""), out_bad.get("headline"))
check("_yongsin_detail_lines: 2027년 yearGuide → '2027년 새해의 결'로 라벨 분리(연말 12월)",
      "2027년 새해의 결" in pr_saju and "- 올해의 결" not in pr_saju, [ln for ln in pr_saju.splitlines() if "의 결" in ln][:2])

print("--- A3. contents.js (/saju) — 재다신약 조건 · 건강 단정 완화 ---")
check("contents.js: 재다신약은 신약 + 재성 3개 이상일 때만", "tg.재성 >= 3" in (ROOT / "contents.js").read_text(encoding="utf-8")
      and "(tg.재성 + tg.관성) >= 3" not in (ROOT / "contents.js").read_text(encoding="utf-8"), "")
_c = (ROOT / "contents.js").read_text(encoding="utf-8")
check("contents.js 건강 문구: 단정·보약 표현 완화('보약입니다'·'과열되기 쉽습니다'·'먼저 지칩니다' 없음)",
      "보약입니다" not in _c and "과열되기 쉽습니다" not in _c and "먼저 지칩니다" not in _c, "")

print("--- B. index.html (버그 5건 · v83 렌더 · 공유카드) ---")
# 1) ?tab=all 오늘 날짜 — enterAllView에서 isToday 아니면 ts를 오늘로
check("enterAllView: 지난 기록이면 오늘(KST) ts로 다시 잡는다",
      "if(reading && !isToday(reading.ts)){" in idx and "todayCopy.ts = Date.now();" in idx, "")
# 2) 면책 문구 띄어쓰기 · 사주 전용 문구
check("면책 문구: '읽어 주세요.건강·재물' 붙음 없음", "읽어 주세요.건강·재물" not in idx, "")
check("면책 문구: '결이에요.건강·재물' 붙음 없음", "결이에요.건강·재물" not in idx, "")
check("면책 문구: 마침표 뒤 공백 ('<br> 건강·재물')", "읽어 주세요.</span><br> 건강·재물" in idx and "결이에요.<br> 건강·재물" in idx, "")
check("면책 문구: 사주 탭 단독 보기 전용 문구(footNoteMain · showView)",
      'id="footNoteMain"' in idx and 'v === "saju"' in idx and "사주 풀이는 태어난 사주팔자와 만세력으로 계산한 참고용이에요" in idx, "")
# 3) 조사 오타
check("조사: ysNameOf + josaTail(이에요/예요) 적용", 'ysNameOf(b) + \'</b>\' + josaTail(ysNameOf(b), "이에요", "예요")' in idx, "")
# 4) 잔존 만능 복붙 문구 제거
check("'서랍 하나, 지갑 하나를 정리하고…' 고정 용신 문구 제거", "서랍 하나, 지갑 하나" not in idx, "")
check("'오늘은 일정을 하나 비우고 식사 시간을 지켜 보세요' 제거", "일정을 하나 비우고 식사 시간을 지켜" not in idx, "")
check("'가장 작은 것 하나를 골라 두시면 좋겠어요' 제거", "가장 작은 것 하나를 골라 두시면" not in idx, "")
check("ELEM_TIP: 간단한 명리 설명으로 교체(금: 맺고 끊어 틀을 세우는 기운)",
      "금(金) 기운은 맺고 끊어 틀을 세우는 기운이에요" in idx, "")
check("종합 '오늘의 판단' DECISION: '다만 ~ 마음이 편해요' 보험 문구 제거",
      "다만 확인된 것 하나에만" not in idx, "")
# 5) 대문 · 오행 UI
check("대문 배너 별 점(radial-gradient 점) 장식 제거",
      "radial-gradient(circle 1.3px at 90% 20%" not in idx and "radial-gradient(circle 1px at 82% 68%" not in idx, "")
check("대문 질문창 아래 안내 1줄 추가", 'id="gateAskGuide"' in idx and "질문을 적고 아래 3개 중 하나를 눌러 주세요" in idx, "")
check("오행 개수 강조(eg-count) + 반올림 안내 문구",
      'class="eg-count"' in idx and "100에 맞춘 반올림 값이라" in idx and ".eg-val .eg-count{" in idx, "")
check("/saju 오행: 개수 강조 + 반올림 안내 (app.js · style.css)",
      'eg-count' in app_js and "반올림 값이라" in app_js and ".eg-count" in style_css, "")

# v83 렌더 · 공유 카드 정적 확인
check("paragraphsHTML: 한눈에 보기 박스 렌더(glanceRowsHTML · tr-ai__glance)",
      "function glanceRowsHTML(" in idx and "tr-ai__glance" in idx and ".tr-ai__glance{" in idx, "")
check("aiVerdictLine: v83 첫 문장(괄호 근거 포함) 추출 분기", "한눈에보기" in idx and "v83 — ▸ 소제목이 없으면" in idx, "")
check("공유 카드: 한지·오트밀 톤 · 일주 별명 · 합충 · 좋은 달/조심할 달 · 작은 주소",
      all(x in idx for x in ["ILJU_BRANCH_NICK", "function iljuNickOf(", "function coreCombosText(", "function shareMonthPicks(",
                             "한 줄 직언", "좋은 달", "조심할 달", "마음을 읽는 사주타로 · sadtreesaju.vercel.app",
                             "#fbf6ea", "#f3ecdc", "#eae0c9"]), "")

# ---------------------------------------------------------------------------
# v83 추가(추가 지시 4건 + P1 2건) — 정적
check("verdictHTML(reading, tab): 타로 단독 보기 캡션 'AI가 뽑은 카드로 짚은 핵심 한마디예요' (v93 보완 — 여러 줄에도 어색하지 않게)",
      "AI가 뽑은 카드로 짚은 핵심 한마디예요" in idx and 'verdictHTML(reading, tabView)' in idx
      and 'AI가 카드와 사주를 함께 엮은 핵심 한마디예요' in idx, "")
check("통합(종합 탭) 정적 템플릿: 행동 단정·'오늘의 판단' 박스 빼고 계산 근거만 (opts.tab === \"all\" 분기)",
      'opts && opts.tab === "all"' in idx and 'aiBlockHTML("step") +\n        \'<div class="tr-ai-note" data-ai-note hidden></div>\'' in idx
      and '<p class="fuse-cap">계산 근거</p>' in idx, "")
check("AI 실패 시 한 줄 결론을 오류 문구로 바꾸는 setVerdictFailed", "function setVerdictFailed(" in idx
      and "setVerdictFailed(scope, quota)" in idx, "")
check("자시·지역시 기준 문구: '조자시 기본 · 서울 지역시(-32분) 미보정 기준' (사주 요약 카드 + 결과 상단)",
      "조자시 기본 · 서울 지역시(-32분) 미보정 기준" in idx and 'class="sb-cal"' in idx and 'class="result-calnote"' in idx, "")
check("연말 12월 readingYear 라벨 분리: '다가오는 ○○○○년 새해 운세'", "다가오는 ' + Number(b.yearGuide.year) + '년 새해 운세" in idx, "")
check("첫 화면 분(minute) 입력 UI: selMinute + minuteOfSel + chartOf minute 전달",
      'id="selMinute"' in idx and "function minuteOfSel(" in idx and "const minute = (typeof birth.mi === 'number'" in idx
      and "hour, minute," in idx and "mi:miRaw" in idx, "")
check("저장값 minute 연동: tarot_birth_profile.mi ↔ saju_profile_v1.mm",
      "mm:(typeof p.mi === \"number\" && p.mi >= 0 && p.mi <= 59) ? p.mi : null" in idx
      and "mi:(typeof sajuQ.mm === \"number\"" in idx, "")
check("시진/분 입력 정밀도 안내(sajuPrecNote)", 'id="sajuPrecNote"' in idx and "시진(두 시간 묶음)" in idx and "정통 사주(/saju)" in idx, "")

print("--- C. 브라우저 검증(stub API) ---")
try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover
    print("playwright 가 필요합니다")
    sys.exit(1)

SEC_TITLE = {"mirror": "타로 풀이", "weather": "사주 풀이", "step": "타로·사주 통합 풀이"}
BODY_STEP = ("일간 辛에 丁癸 충이 걸려 1월엔 말과 계약이 먼저 흔들려요. (丁癸 충·용신 金)\n\n"
             "일지 未와 年干 丁이 부딪히는 구조라 책임과 표현이 번갈아 앞섭니다. (일간 辛·신약 30%). "
             "월운으로는 2027년 3월 癸卯가 합을 이뤄 문이 열립니다. 이 흐름은 다른 생일에서는 같은 문장으로 나오지 않습니다.\n\n"
             "한눈에 보기\n시기 · 2027년 3월 6일~4월 4일\n피할 것 · 큰 계약·지출\n잡을 것 · 계약서 숫자 세 개 확인")
BODY_WEATHER = ("일간 辛이 신약 30%라 금·토가 받쳐 줄 때 결단이 서는 사주예요. (일간 辛·용신 金)\n\n"
                "년간 丁과 월간 癸가 충하니 말과 서류가 먼저 흔들립니다. (丁癸 충) 일지 未는 午와 합을 이뤄 안정을 받칩니다.\n\n"
                "한눈에 보기\n시기 · 2027년 3월\n피할 것 · 서두른 서명\n잡을 것 · 지갑 지킬 기준 정하기")


class LocalHandler(http.server.SimpleHTTPRequestHandler):
    fail_next = False

    def do_POST(self):  # noqa: N802
        n = int(self.headers.get("Content-Length") or 0)
        if LocalHandler.fail_next:
            try:
                self.rfile.read(n)
            except Exception:
                pass
            self.send_response(503)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            b = b'{"error":"stub fail"}'
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)
            return
        try:
            body = json.loads(self.rfile.read(n).decode("utf-8") or "{}")
        except Exception:
            body = {}
        calls.append(body)
        stages = body.get("stages") or ["mirror", "weather", "step"]
        secs = [{"key": st, "title": SEC_TITLE.get(st, st),
                 "body": BODY_WEATHER if st == "weather" else BODY_STEP} for st in stages]
        out = {"source": "gemini", "mode": body.get("mode") or "tarot", "model": "stub", "sections": secs, "months": []}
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

        def new_ctx(w=390, h=844, seed=None):
            c = br.new_context(viewport={"width": w, "height": h}, locale="ko-KR", timezone_id="Asia/Seoul",
                               is_mobile=True, has_touch=True)
            sd = SEED if seed is None else seed
            c.add_init_script("(() => { try { const seed = %s; for (const [k,v] of Object.entries(seed)) localStorage.setItem(k, v); const __rk = Object.keys(seed).find(k => k.indexOf('tarot_reading_') === 0); if (__rk) sessionStorage.setItem('saju_session_reading_v1', __rk.slice(14)); } catch(e){} })();"
                              % json.dumps(sd, ensure_ascii=False))
            return c

        def attach(pg):
            pg.on("console", lambda m: console_errors.append(m.text[:300]) if m.type == "error" else None)
            pg.on("pageerror", lambda e: page_errors.append(str(e)[:300]))

        # 1) 대문 — 안내 1줄 · 별 점 제거 · 스크롤 0
        ctx = new_ctx()
        pg = ctx.new_page(); attach(pg)
        pg.goto(base + "/", wait_until="load"); pg.wait_for_timeout(700)
        g = pg.evaluate("""() => {
          const guide = document.getElementById('gateAskGuide');
          const hero = document.querySelector('.g-hero');
          const gs = document.querySelector('.gate-screen');
          return { guide: guide ? guide.textContent.trim() : null,
                   guideVisible: !!(guide && guide.offsetHeight > 0),
                   heroBg: hero ? getComputedStyle(hero).backgroundImage : '',
                   sh: document.documentElement.scrollHeight, ih: window.innerHeight,
                   sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth,
                   foot: (gs.querySelector('.g-foot') || {}).getBoundingClientRect ? Math.round(gs.querySelector('.g-foot').getBoundingClientRect().bottom) : -1 };
        }""")
        check("대문: 질문 안내 1줄 보임('질문을 적고 아래 3개 중 하나를 눌러 주세요.')",
              g["guide"] == "질문을 적고 아래 3개 중 하나를 눌러 주세요." and g["guideVisible"], g)
        check("대문: 상단 배너에 별 점(radial-gradient) 없음", "radial-gradient" not in g["heroBg"], g["heroBg"][:120])
        check("대문: 390×844 스크롤 0 · 가로 넘침 0", g["sh"] <= g["ih"] and g["sw"] <= g["cw"], g)
        if shots:
            pg.screenshot(path=os.path.join(shots, "live_v83_gate.png"), full_page=False)
        ctx.close()

        # 1b) 360×740 대문도 넘침 없음
        ctx = new_ctx(360, 740)
        pg2 = ctx.new_page(); pg2.goto(base + "/", wait_until="load"); pg2.wait_for_timeout(500)
        g2 = pg2.evaluate("() => ({sh: document.documentElement.scrollHeight, ih: window.innerHeight, sw: document.documentElement.scrollWidth})")
        check("대문: 360×740 스크롤 0 · 가로 넘침 0", g2["sh"] <= g2["ih"] and g2["sw"] <= 360, g2)
        ctx.close()

        # 2) 사주 탭 — 금·토예요 · 사주 면책 · ▸ 0 · 한눈에 보기 · 오행 반올림 표시
        ctx = new_ctx()
        pg = ctx.new_page(); attach(pg)
        pg.goto(base + "/?tab=saju", wait_until="load"); pg.wait_for_timeout(800)
        saju0 = pg.evaluate("""() => {
          const lack = document.querySelector('.sb-lack');
          const note = document.querySelector('.sb .elgraph__note');
          const eg = [...document.querySelectorAll('.sb .eg-count')].map(e => e.textContent.trim());
          const foot = document.querySelector('.foot-note');
          return { lack: lack ? lack.textContent : '', note: note ? note.textContent : '', eg,
                   footText: foot ? foot.textContent.replace(/\\s+/g, ' ').trim() : '',
                   footHasSpace: foot ? foot.textContent.includes(' 건강·재물') && !foot.textContent.includes('.건강·재물') : false,
                   scroll: document.documentElement.scrollWidth - document.documentElement.clientWidth };
        }""")
        check("사주 탭: '힘이 되는 기운(용신)은 금·토예요.' (이에요 아님)", "용신)은 금·토예요." in saju0["lack"] and "금·토이에요" not in saju0["lack"], saju0["lack"][:80])
        check("사주 탭: 고정 '서랍·지갑 정리' 문구 없음", "서랍" not in saju0["lack"] and "지갑" not in saju0["lack"], saju0["lack"])
        check("사주 탭: 면책 문구가 사주 전용('사주 풀이는…') · '타로는 앞일을…' 아님",
              "사주 풀이는" in saju0["footText"] and "타로는 앞일을" not in saju0["footText"], saju0["footText"][:80])
        check("면책 문구: 마침표 뒤 공백 렌더(' 건강·재물')", saju0["footHasSpace"], saju0["footText"][-60:])
        check("오행: 개수 강조(eg-count) + 반올림 안내", len(saju0["eg"]) >= 3 and "반올림" in saju0["note"] and "개수가 기준" in saju0["note"], saju0["note"][:80])
        check("사주 탭: 가로 넘침 0", saju0["scroll"] <= 0, saju0["scroll"])
        sb_cal = pg.evaluate("() => { const e = document.querySelector('#sajuBadge .sb-cal'); return e ? e.textContent : ''; }")
        check("사주 요약 카드 하단: '조자시 기본 · 서울 지역시(-32분) 미보정 기준'", "조자시 기본 · 서울 지역시(-32분) 미보정 기준" in sb_cal, sb_cal)
        prec = pg.evaluate("""() => { const e = document.getElementById('sajuPrecNote'); return e ? { t: e.textContent, v: e.offsetHeight > 0 } : null; }""")
        check("입력 정밀도 안내 1줄 보임(시진/분 단위 vs /saju)", bool(prec) and prec["v"] and "시진" in prec["t"] and "정통 사주(/saju)" in prec["t"], prec)
        minf = pg.evaluate("""() => { const m = document.getElementById('selMinute'); if(!m) return null;
          return { n: m.options.length, first: m.options[0].textContent, vals: [...m.options].slice(1,4).map(o=>o.value), visible: m.offsetHeight > 0,
                   h: document.getElementById('selHour').value, w: Math.round(m.getBoundingClientRect().width) }; }""")
        check("첫 화면 분(minute) 선택 상자: '모름' + 00~55(5분 단위) 13개 · 보임",
              bool(minf) and minf["n"] == 13 and minf["first"] == "모름" and minf["vals"] == ["0", "5", "10"] and minf["visible"], minf)
        ilju = pg.evaluate("""() => { const a = window.SajuPillarsOf({y:2024,m:2,d:4,h:17,mi:0,jasi:'josi'});
          const c = window.SajuPillarsOf({y:2024,m:2,d:4,h:17,mi:40,jasi:'josi'});
          return { a: a ? a.year.text + '/' + a.month.text : null, c: c ? c.year.text + '/' + c.month.text : null }; }""")
        check("입춘 절입 경계 분 단위: 2024-02-04 17:00 → 癸卯/乙丑 · 17:40 → 甲辰/丙寅",
              ilju["a"] == "癸卯/乙丑" and ilju["c"] == "甲辰/丙寅", ilju)
        pg.locator("#qInput").fill("직업을 바꾸고 싶어요"); pg.wait_for_timeout(1500)
        for _ in range(40):
            pg.wait_for_timeout(200)
            ok = pg.evaluate("() => { const z = document.getElementById('sajuAskZone'); const b = z && z.querySelector('.tr-ai[data-ai=\"weather\"]'); return !!(b && !b.hidden && b.querySelector('.tr-ai__glance')); }")
            if ok:
                break
        s = pg.evaluate("""() => {
          const z = document.getElementById('sajuAskZone');
          const b = z ? z.querySelector('.tr-ai[data-ai="weather"]') : null;
          const g = b ? b.querySelector('.tr-ai__glance') : null;
          return { h: b ? b.querySelectorAll('.tr-ai__h').length : -1,
                   arrowInText: z ? z.innerText.includes('▸') : null,
                   glance: g ? g.querySelectorAll('li').length : 0,
                   labels: g ? [...g.querySelectorAll('.g-k')].map(e => e.textContent.trim()) : [],
                   val: g ? g.querySelector('.g-v').textContent.trim() : '',
                   hasGlanceTitle: g ? g.textContent.includes('한눈에 보기') : false,
                   bodyText: b ? b.innerText : '',
                   scroll: document.documentElement.scrollWidth - document.documentElement.clientWidth };
        }""")
        check("사주 탭 AI: ▸ 소제목 0개 · 본문에 '▸' 없음", s["h"] == 0 and s["arrowInText"] is False, s["h"])
        check("사주 탭 AI: '한눈에 보기' 박스 3줄(시기·피할 것·잡을 것)",
              s["glance"] == 3 and s["labels"] == ["시기", "피할 것", "잡을 것"] and s["hasGlanceTitle"], s["labels"])
        check("사주 탭 AI: 보험 문장('다시 보세요') 없음", "다시 보세요" not in s["bodyText"] and "다시 생각해" not in s["bodyText"], s["bodyText"][:100])
        check("사주 탭 AI: 본문에 사주 근거(일간 辛·용신·丁癸 충) 포함", all(x in s["bodyText"] for x in ["일간 辛", "용신", "丁癸 충"]), s["bodyText"][:80])
        sjk = pg.evaluate("() => [...document.querySelectorAll('#sajuAskZone .sj-k')].map(e => e.textContent.trim())")
        check("연말 12월 사주 탭 라벨: '올해의 결' 대신 '다가오는 2027년 새해 운세'",
              any("2027년 새해 운세" in k and "다가오는 2027년" in k for k in sjk) and "올해의 결" not in sjk, sjk)
        if shots:
            pg.screenshot(path=os.path.join(shots, "live_v83_saju_story.png"), full_page=True)
        ctx.close()

        # 3) ?tab=all — 지난 기록(12/18 丙寅)이 아니라 오늘(12/25 癸酉) 날짜·일진 · 공유 카드
        ctx = new_ctx()
        pg = ctx.new_page(); attach(pg)
        pg.goto(base + "/?tab=all", wait_until="load"); pg.wait_for_timeout(1100)
        all0 = pg.evaluate("""() => {
          const dl = document.querySelector('#result .result-date');
          const ij = window.Iljin.of(Date.now());
          return { date: dl ? dl.textContent : '', todayGz: ij.gz, todayKo: ij.ko,
                   w: window.innerWidth };
        }""")
        check("?tab=all 새 진입: 오늘 날짜·일진(오늘 · " + all0["todayGz"] + ") 표시",
              "오늘" in all0["date"] and all0["todayGz"] in all0["date"] and "오늘" not in "" , all0["date"])
        check("?tab=all: 지난 기록의 옛 날짜·일진(12월 18일 · 丙寅) 아님",
              "12월 18일" not in all0["date"] and "丙寅" not in all0["date"] and "12월18일" not in all0["date"], all0["date"])
        for _ in range(40):
            pg.wait_for_timeout(200)
            ok = pg.evaluate("() => { const b = document.querySelector('#result .tr-ai[data-ai=\"step\"]'); return !!(b && !b.hidden && b.querySelector('.tr-ai__glance')); }")
            if ok:
                break
        a = pg.evaluate("""() => {
          const r = document.getElementById('result');
          const b = r.querySelector('.tr-ai[data-ai="step"]');
          const g = b ? b.querySelector('.tr-ai__glance') : null;
          const vl = r.querySelector('[data-verdict-line]');
          const fg = r.querySelector('.rstage--fuse');
          const cal = r.querySelector('.result-calnote');
          return { h: b ? b.querySelectorAll('.tr-ai__h').length : -1,
                   arrow: r.innerText.includes('▸'),
                   glance: g ? g.querySelectorAll('li').length : 0,
                   verdict: vl ? vl.textContent.trim() : '',
                   fuse: fg ? fg.innerText : '',
                   cal: cal ? cal.textContent : '',
                   body: b ? b.innerText : '',
                   foot: (document.querySelector('.foot-note') || {}).textContent || '',
                   scroll: document.documentElement.scrollWidth - document.documentElement.clientWidth };
        }""")
        check("?tab=all AI: ▸ 소제목 0 · 한눈에 보기 3줄", a["h"] == 0 and a["arrow"] is False and a["glance"] == 3, (a["h"], a["glance"]))
        check("?tab=all 한 줄 결론 = AI 첫 문장(명리 근거)", a["verdict"] == "일간 辛에 丁癸 충이 걸려 1월엔 말과 계약이 먼저 흔들려요. (丁癸 충·용신 金)", a["verdict"])
        check("?tab=all 정적 템플릿: 행동 단정·'오늘의 판단'·'먼저 할 일' 없이 계산 근거만 (AI와 모순 제거)",
              "계산 근거" in a["fuse"] and "오늘의 판단" not in a["fuse"] and "먼저 할 일" not in a["fuse"]
              and "일정을 하나 비우고" not in a["fuse"] and "가장 작은 것 하나를" not in a["fuse"], a["fuse"][:160])
        check("?tab=all 결과 상단에 자시·지역시 기준 한 줄", "조자시 기본 · 서울 지역시(-32분) 미보정 기준" in a["cal"], a["cal"])
        check("?tab=all 타로+사주 캡션은 '함께 엮은 핵심 한마디' (v93 보완)",
              "AI가 카드와 사주를 함께 엮은 핵심 한마디예요" in pg.evaluate("() => (document.querySelector('#result [data-verdict-from]') || {}).textContent || ''"), "")
        check("?tab=all 면책 문구는 기본(타로) 문구 유지", "타로는 앞일을" in a["foot"], a["foot"][:60])
        check("?tab=all 가로 넘침 0", a["scroll"] <= 0, a["scroll"])
        if shots:
            pg.screenshot(path=os.path.join(shots, "live_v83_all_today.png"), full_page=False)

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
                   dl: a ? a.getAttribute('download') : '', link: !!a, dataUrl,
                   text: m.innerText.slice(0, 80) };
        }""")
        check("결과 이미지 저장: 1080×1620 PNG · 다운로드 링크(.png)",
              sc["hasImg"] and sc["nw"] == 1080 and sc["nh"] == 1620 and sc["dl"].endswith(".png") and sc["link"], {k: sc[k] for k in ("hasImg", "nw", "nh", "dl", "link")})
        png_bytes = b""
        if sc["dataUrl"].startswith("data:image/png;base64,"):
            png_bytes = base64.b64decode(sc["dataUrl"].split(",", 1)[1])
        check("공유 카드 PNG 생성됨(>100KB)", len(png_bytes) > 100000, len(png_bytes))
        try:
            from PIL import Image
            im = Image.open(io.BytesIO(png_bytes)).convert("RGB")
            corner = im.getpixel((20, 20)); mid = im.getpixel((540, 300))
            dark = sum(1 for x in range(0, im.width, 6) for y in range(0, im.height, 6) if sum(im.getpixel((x, y))) < 300)
            check("공유 카드: 한지·오트밀 밝은 톤(배경 RGB > 200) · 글자(어두운 픽셀) 있음",
                  min(corner) > 200 and min(mid) > 190 and dark > 800, (corner, mid, dark))
            if shots:
                im.save(os.path.join(shots, "live_v83_share_card.png"))
        except Exception as exc:  # noqa: BLE001
            check("공유 카드 픽셀 검사(PIL)", False, str(exc))
        if shots and not png_bytes:
            pass

        # 4) 타로 단독 보기 — '?tab=all' 에서 '타로만 보기'로 이동해 같은 카드·질문의 타로 단독 결과 확인
        ctx = new_ctx()
        pg = ctx.new_page(); attach(pg)
        pg.goto(base + "/?tab=all", wait_until="load"); pg.wait_for_timeout(1400)
        pg.locator('#result [data-gotab="tarot"], .tab-more [data-gotab="tarot"]').first.click()
        pg.wait_for_timeout(800)
        for _ in range(50):
            pg.wait_for_timeout(200)
            if pg.evaluate("() => { const b = document.querySelector('#result .tr-ai[data-ai=\"mirror\"]'); return !!(b && !b.hidden && b.querySelector('.tr-ai__glance')); }"):
                break
        tar0 = pg.evaluate("""() => { const f = document.querySelector('#result [data-verdict-from]');
          const r = document.getElementById('result');
          const cal = r.querySelector('.result-calnote');
          return { from: f ? f.textContent : '', hidden: f ? f.hidden : null,
                   rstage: r.querySelector('.rstage--tarot') ? r.querySelector('.rstage--tarot .rstage-no').textContent : null,
                   verdict: (r.querySelector('[data-verdict-line]') || {}).textContent || '',
                   cal: cal ? cal.textContent : '',
                   hasSajuStage: !!r.querySelector('.rstage--saju, .rstage--fuse') }; }""")
        check("타로 단독 보기 캡션: 'AI가 뽑은 카드로 짚은 핵심 한마디예요' (사주 함께 엮은 아님)",
              tar0["from"] == "AI가 뽑은 카드로 짚은 핵심 한마디예요" and not tar0["hidden"] and "함께 엮은" not in tar0["from"]
              and tar0["hasSajuStage"] is False, tar0)
        check("타로 단독 보기 한 줄 결론도 AI 첫 문장", tar0["verdict"].startswith("일간 辛에 丁癸 충이"), tar0["verdict"])
        check("타로 단독 보기 결과 상단에도 자시·지역시 한 줄", "조자시 기본 · 서울 지역시(-32분) 미보정 기준" in tar0["cal"], tar0["cal"])
        ctx.close()

        # 5) /saju contents.js — 재성 0개면 재다신약 미출력 · 건강 문단 단정 없음
        ctx = new_ctx()
        pg = ctx.new_page(); attach(pg)
        pg.goto(base + "/?tab=saju", wait_until="load"); pg.wait_for_timeout(600)
        cont = pg.evaluate("""async () => {
          const m = await import('./manseryeok.js');
          const c = await import('./contents.js');
          const result = m.computeSaju({ year:1967, month:6, day:15, hour:10, minute:30, calendar:'solar' });
          const analysis = m.analyzeChart(result, { gender:'male', currentYear:2027 });
          const seun = m.computeSewun(result, 2027);
          const wealth = c.buildWealthFacts({ result, analysis, seun, daewun: analysis.daewun }).map(f => f.value).join(' | ');
          const health = c.buildHealthFacts({ result, analysis }).map(f => f.value).join(' | ');
          const fakeA = { tenGodCounts:{ 재성:3, 관성:1, 식상:1, 비겁:1, 인성:2 }, strength:{ verdict:'신약', supportPct:30 },
                          yongsin:{ yongsin:['수','토'], gisin:['화','목'] }, daewun:null };
          const fakeR = { elements:{ 목:1, 화:1, 토:2, 금:2, 수:2 } };
          let w2 = '';
          try { w2 = c.buildWealthFacts({ result:fakeR, analysis:fakeA, seun:null, daewun:null }).map(f => f.value).join(' | '); } catch(e) { w2 = 'ERR:' + e.message; }
          return { jae: analysis.tenGodCounts.재성, verdict: analysis.strength.verdict, wealth, health, w2 };
        }""")
        check("/saju: 1967-06-15 10:30 남성은 재성 0개 → '재다신약' 미출력",
              cont["jae"] == 0 and "재다신약" not in cont["wealth"] and "재성이 하나도 없는 구조" in cont["wealth"],
              (cont["jae"], cont["wealth"][:120]))
        check("contents.js: 재성 3개 + 신약일 때만 '재다신약' 출력",
              "재다신약" in cont["w2"], cont["w2"][:100])
        check("contents.js 건강 문단: 단정·보약·과열 표현 없음 (완화됨)",
              "보약" not in cont["health"] and "과열되기" not in cont["health"] and "먼저 지칩니다" not in cont["health"]
              and ("수 있어요" in cont["health"] or "쉬워요" in cont["health"]), cont["health"][:140])
        # 분 선택 → 저장값 연동 확인
        pg.locator("#selMinute").scroll_into_view_if_needed()
        pg.select_option("#selMinute", "40"); pg.wait_for_timeout(1000)
        sv = pg.evaluate("""() => ({ prof: JSON.parse(localStorage.getItem('tarot_birth_profile') || 'null'),
          sj: JSON.parse(localStorage.getItem('saju_profile_v1') || 'null'), sel: document.getElementById('selMinute').value })""")
        check("첫 화면 분 선택(40분) → tarot_birth_profile.mi=40 · saju_profile_v1.mm=40 저장",
              sv["prof"] and sv["prof"].get("mi") == 40 and sv["sj"] and sv["sj"].get("mm") == 40 and sv["sel"] == "40",
              (sv["prof"], sv["sj"].get("mm") if sv["sj"] else None, sv["sel"]))
        ctx.close()

        # 6) AI 실패 경로 — 한 줄 결론 로딩 문구 잔존 0 · 이전 AI 본문 비움 · 오류 안내 노출
        LocalHandler.fail_next = True
        ctx = new_ctx()
        pg = ctx.new_page(); attach(pg)
        pg.goto(base + "/?tab=all", wait_until="load"); pg.wait_for_timeout(1200)
        for _ in range(60):
            pg.wait_for_timeout(200)
            done = pg.evaluate("() => document.querySelectorAll('#result .tr-ai.is-loading').length === 0 && !!document.querySelector('#result [data-ai-note]') && !document.querySelector('#result [data-ai-note]').hidden")
            if done:
                break
        LocalHandler.fail_next = False
        fail0 = pg.evaluate("""() => { const r = document.getElementById('result');
          const vl = r.querySelector('[data-verdict-line]'); const note = r.querySelector('[data-ai-note]');
          return { verdict: vl ? vl.textContent : '', visibleAi: [...r.querySelectorAll('.tr-ai')].filter(b => !b.hidden).length,
                   note: note ? note.innerText.slice(0, 120) : '', noteHidden: note ? note.hidden : null,
                   scroll: document.documentElement.scrollWidth - document.documentElement.clientWidth }; }""")
        check("AI 실패: 한 줄 결론에 로딩 문구('불러오는 중')가 남지 않음",
              "불러오는 중" not in fail0["verdict"] and ("받지 못했" in fail0["verdict"] or "쉬어 가요" in fail0["verdict"]), fail0["verdict"])
        check("AI 실패: AI 블록 숨김(이전 결과 비움) · 오류·다시 불러오기 안내 노출",
              fail0["visibleAi"] == 0 and fail0["noteHidden"] is False and "다시 불러오기" in fail0["note"], (fail0["visibleAi"], fail0["note"]))
        check("AI 실패 시에도 가로 넘침 0", fail0["scroll"] <= 0, fail0["scroll"])
        ctx.close()

        real_console_errors = [e for e in console_errors if "503" not in e]
        check("콘솔 오류(console.error) 0건 (AI 실패 시험의 503 응답 로그 제외)", len(real_console_errors) == 0, real_console_errors[:3])
        check("페이지 오류(pageerror) 0건", len(page_errors) == 0, page_errors[:3])
        ctx.close()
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
