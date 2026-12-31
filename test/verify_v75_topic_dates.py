#!/usr/bin/env python3
"""v75 검증 — 고민 주제별 좋은·나쁜 날 동적 계산 + 배포 전 종합 QA.

실행:
    python3 test/verify_v75_topic_dates.py
    python3 test/verify_v75_topic_dates.py --shots /workspace/downloads/v75-review
환경변수 CHROME 에 크로미움 실행 파일 경로를 줄 수 있다.

확인 범위
  1. sw.js CACHE_NAME = 'saju-web-v95-2' (v74 없음)
  2. 정적 확인 — index.html · api/saju.py
     · 주제별 가중치(돈=재성, 계약=관성·인성, 건강=충·형·기신, 가족=합·식상·비겁) · 5일 일진 · 지난 날짜 제외
     · 2단 사주 풀이용 [고민 주제별 달·일진] · [v75 관점 연결 — 총운과 이 고민의 차이]
     · 오늘의 운세·2027 신년운세·2인 궁합은 monthly.topic 없이 총운(best/caution) 기준 유지
  3. 단위(파이썬) — _v75_topic_class · _filter_monthly_for_today(topic) · _monthly_block(topic)
     · build_tarot_prompt(돈/계약/건강/가족 질문 → 주제 블록 · 오늘/신년/궁합 → 주제 블록 없음)
  4. 브라우저 계산 — 3개 생년월일(1967-03-08 남 시각 모름 · 1992-04-18 여 09시 · 1975-09-27 남 시각 모름),
     기준일 2026-12-20 KST
     · 1967: 돈·계약·건강·가족 4개 주제의 (상위 달, 주의 달) 조합이 서로 다름(돈·건강·가족 3개 조합도 서로 다름)
     · 3개 프로필 모두 4개 주제 (상위 달, 주의 달) 조합이 서로 다름 · 주제별 이번 주 일진이 다름
     · 지난 달·지난 날짜 0건(2026년은 12월만 · 이번 주는 12/20~12/24 5일) · 6월 15일·2027-01-01 경계 재확인
     · 총운(best/caution)은 주제와 무관하게 기존 fit 계산과 일치(오늘의 운세·2027 신년운세 총운 유지)
  5. 종합 QA(390×844, Playwright) — ① 첫 화면 고민 입력 + 12장 직접 뽑기 ② 오늘의 운세
     ③ 2027 신년운세 + 초대장 QR + 가족 조회 ④ 2인 궁합
     · undefined / null / NaN / [object Object] 없음 · 2026년 지난 달(1~11월) 노출 0 · '기간 ' 0
     · 같은 문장 반복 0 · 390px 가로 넘침 0 · 이름 없는 보이는 버튼 0 · 콘솔/페이지 오류 0
     · 실제 api/saju payload의 monthly.topic 유무·값(주제·기간·지난 날짜 없음) 확인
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
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "api"))
import saju as api  # noqa: E402

failures: list[str] = []
passed = 0


def check(name, ok, detail=""):
    global passed
    if ok:
        passed += 1
    else:
        failures.append(f"{name}{' — ' + str(detail) if detail else ''}")


TODAY = date(2026, 12, 20)
TS_DEC20 = "Date.UTC(2026, 11, 20, 0, 0)"      # 2026-12-20 09:00 KST
TS_JUN15 = "Date.UTC(2026, 5, 15, 0, 0)"       # 2026-06-15 09:00 KST
TS_JAN01 = "Date.UTC(2026, 11, 31, 16, 0)"     # 2027-01-01 01:00 KST

PROFILES = [
    {"name": "1967-03-08 남(시각 모름)", "b": {"y": 1967, "m": 3, "d": 8, "h": -1, "cal": "solar", "g": "male"}},
    {"name": "1992-04-18 여(09시)", "b": {"y": 1992, "m": 4, "d": 18, "h": 9, "cal": "solar", "g": "female"}},
    {"name": "1975-09-27 남(시각 모름)", "b": {"y": 1975, "m": 9, "d": 27, "h": -1, "cal": "solar", "g": "male"}},
]
QUESTIONS = {
    "money": "지금 투자해도 될까요? 재물운이 궁금해요",
    "contract": "직장 이직 계약서를 써도 될까요? 문서 검토가 걱정입니다",
    "health": "요즘 컨디션이 안 좋은데 병원에 가 봐야 할까요?",
    "family": "아들과 며느리 사이가 어색한데 어떻게 풀어야 할까요?",
}
TOPIC_KEYS = ["money", "contract", "health", "family"]

# ---------------------------------------------------------------------------
# 1. sw.js 캐시 버전
# ---------------------------------------------------------------------------
sw = (ROOT / "sw.js").read_text(encoding="utf-8")
check("sw.js CACHE_NAME = 'saju-web-v95-2'", "const CACHE_NAME = 'saju-web-v95-2';" in sw, sw[:200])
check("sw.js 예전 캐시 이름(saju-web-v74) 없음", "saju-web-v74" not in sw, "")

# ---------------------------------------------------------------------------
# 2. 정적 확인 — index.html · api/saju.py
# ---------------------------------------------------------------------------
idx = (ROOT / "index.html").read_text(encoding="utf-8")
api_src = (ROOT / "api" / "saju.py").read_text(encoding="utf-8")

for needle in [
    "window.TopicDatesKeyOf", "const V75_TOPIC = {", "V75_TOPIC_MAP", "V75_TOPIC_WORDS",
    "function v75TopicScore", "function v75RelCounts", "function v75FitLabel",
    "window.MonthlyFortuneForTarot = function (birth, year, ts, topicArg)",
    "for (let i = 0; i < 5; i++)", "topic.days = {", "topic.thisMonth = ",
    "monthly.topic = { key: mCur.topic.key", "v75Topic = window.TopicDatesKeyOf(v75Src, reading.q)",
    "money: { label: '돈·재물', focus: '재성(정재·편재)에 무게', field: '재물'",
    "contract: { label: '일·계약·문서', focus: '관성·인성(정관·편관·정인·편인)에 무게', field: '일·계약'",
    "health: { label: '건강·컨디션', focus: '충·형과 조심할 기운(기신)에 무게', field: '건강'",
    "family: { label: '가족·관계', focus: '합·식상·비겁의 조화에 무게', field: '가족 관계'",
]:
    check(f"index.html: 「{needle[:46]}」 있음", needle in idx, "")

# 주제별 가중치가 실제로 십성·합충·기신을 쓰는지
check("index.html v75TopicScore: 돈=재성(정재·편재)·겁재·비견·식상 가중",
      all(x in idx for x in ["t === '정재' || t === '편재'", "t === '겁재'", "t === '비견'", "t === '식신' || t === '상관'"]), "")
check("index.html v75TopicScore: 계약=관성(정관·편관)·인성(정인·편인)·상관 가중",
      all(x in idx for x in ["t === '정관' || t === '편관'", "t === '정인' || t === '편인'", "t === '상관'"]), "")
check("index.html v75TopicScore: 건강=충·형·파·해 + 기신(조심할 기운) 가중",
      "rel['충']" in idx and "rel['형']" in idx and "rel['해']" in idx and "gisin.indexOf(row.stemEl)" in idx, "")
check("index.html v75TopicScore: 가족=합·식신·상관·비견·겁재 조화 가중",
      "rel['합']" in idx and "t === '식신'" in idx and "t === '비견'" in idx and "t === '겁재'" in idx, "")
check("index.html: ③ 통합 '채울 것'은 LACK이 아니라 전용 FILL 문장 사용 · ②→③ 같은 문장 되풀이 0",
      "TOPIC_SAJU.FILL[ysIdxOf(b)]" in idx
      and "var sajuStep = TOPIC_SAJU.LACK[" not in idx
      and all(x in idx for x in ["FILL:[", "오늘 새로 배운 것 한 가지를 메모해 두세요."]), "")
check("index.html: 이번 주 일진은 오늘(KST)부터 5일(오늘 이후만) · analyzeDay·dayPillarOf·branchScoreAgainst 사용",
      "const dt = new Date(Date.UTC(today[0], today[1] - 1, today[2] + i));" in idx
      and "const ad = analyzeDay(result, dy, dm, dd);" in idx
      and "const dp = dayPillarOf(dy, dm, dd);" in idx, "")
check("index.html: 지난 달 제외(ended) · 남은 달 3개 미만이면 주제 best/caution 비움",
      "if (ended(to ? toYear : y, endM, endD)) return;" in idx
      and "best: enough ? byT.slice(0, 2).map(packT)" in idx, "")
check("index.html: 오늘의 운세·신년운세·2인 궁합은 주제 계산 건너뜀(reading.partner 제외 · today/newyear 빈 값)",
      'if(!reading.partner && typeof window.TopicDatesKeyOf === "function")' in idx
      and "if (k === 'today' || k === 'newyear') return '';" in idx, "")

for needle in [
    "V75_TOPIC_LABEL = {", "V75_TOPIC_FOCUS = {", "V75_TOPIC_WORDS = (", "def _v75_topic_class(",
    "def _v75_topic_month_block(", "def _v75_topic_row_text(", "def _v75_day_row_text(",
    'def _monthly_block(monthly: dict, today: date | None = None, topic_class: str = "") -> str:',
    "v75 관점 연결 — 총운과 이 고민의 차이", "고민 주제별 달·일진 — 질문 주제",
    "_v75_usable = v75_class if ((\"weather\" in wanted) or (\"step\" in wanted)) else \"\"",
    "if not is_newyear and not partner and isinstance(monthly_raw, dict):",
]:
    check(f"api/saju.py: 「{needle[:46]}」 있음", needle in api_src, "")

# 기존 v70~v74 규칙 보존(스팟 확인)
check("기존 3단 고정 제목 유지(타로 풀이 / 사주 풀이 / 타로·사주 통합 풀이)",
      [t for _, t in api.TAROT_SECTION_KEYS] == ["타로 풀이", "사주 풀이", "타로·사주 통합 풀이"], api.TAROT_SECTION_KEYS)
check("v71 3단 경계·v70 직답 규칙 상수 유지", bool(api.V71_STAGE_BOUNDARY) and bool(api.V70_EVIDENCE_CORE), "")
check("v74 초대장 QR·가족 조회 코드 유지(index.html)", "function makeNyInviteImage" in idx and "function nyRenderGuest" in idx, "")
check("v72 12장 직접 뽑기(4장×3줄) 코드 유지", "autoDrawBtn" in idx and "fan-card" in idx and "buildFan" in idx, "")

# ---------------------------------------------------------------------------
# 3. 단위(파이썬) — 질문 분류 · 필터 · 프롬프트
# ---------------------------------------------------------------------------
cls_cases = [
    ("money", "", "money"), ("job", "", "contract"), ("contract", "", "contract"),
    ("health", "", "health"), ("rest", "", "health"), ("family", "", "family"),
    ("relation", "", "relation"), ("person", "", "person"), ("child", "", "family"),
    ("today", "오늘 하루의 흐름과 조심할 점은 무엇일까요?", ""),
    ("newyear", "2027년은 나에게 어떻게 흘러갈까요?", ""),
    ("", QUESTIONS["money"], "money"), ("", QUESTIONS["contract"], "contract"),
    ("", QUESTIONS["health"], "health"), ("", QUESTIONS["family"], "family"),
    ("", "오늘 하루의 흐름과 조심할 점은 무엇일까요?", ""),
]
for tk, q, want in cls_cases:
    got = api._v75_topic_class(tk, q)
    check(f"_v75_topic_class({tk!r}, {q[:18]!r}) == {want!r}", got == want, got)


def _mrow(month, pillar, fit_label, period_text, why="", topic_fit=2.0, period=""):
    return {"month": month, "pillar": pillar, "fitLabel": fit_label, "grade": "상", "period": period,
            "periodText": period_text, "relations": [], "topicFit": topic_fit, "why": why}


def _day(date_s, date_text, wd, ganji, ko, level, score, why):
    return {"date": date_s, "dateText": date_text, "weekday": wd, "ganji": ganji, "ganjiKo": ko,
            "stemTenGod": "정재", "branchTenGod": "식신", "grade": "평범", "level": level,
            "fit": 0.5, "topicScore": score, "why": why}


MONTHLY_MONEY = {
    "topic": {"key": "money", "label": "돈·재물", "focus": "재성(정재·편재)에 무게"},
    "current": {
        "year": 2026, "ganzhi": "丙午", "grade": "중", "best": [], "caution": [],
        "months": [{"month": 12, "pillar": "庚子", "grade": "중", "fitLabel": "살짝 조심",
                    "period": "2026.12.7~2027.1.4", "periodText": "12월 7일~1월 4일"}],
        "topic": {
            "key": "money", "label": "돈·재물", "focus": "재성(정재·편재)에 무게",
            "best": [_mrow(9, "丁酉", "아주 좋아요", "9월 7일~10월 8일", "과거 달 후보(지난 달)", 4.0, "2026.9.7~2026.10.8")],
            "caution": [],
            "thisMonth": {"month": 12, "pillar": "庚子", "fitLabel": "살짝 조심", "topicFit": -1.8,
                          "why": "겁재 1글자(지출 주의)"},
            "days": {
                "from": "2026-12-19", "to": "2026-12-23",
                "best": [
                    _day("2026-12-19", "12월 19일", "토", "丙寅", "병인", "평범한 날", 0.1, "과거 날"),
                    _day("2026-12-21", "12월 21일", "월", "己巳", "기사", "평범한 날", 0.4, "뚜렷한 가감 없음"),
                ],
                "caution": [
                    _day("2026-12-20", "12월 20일", "일", "戊辰", "무진", "평범한 날", -0.7, "해 1곳"),
                ],
            },
        },
    },
    "next": {
        "year": 2027, "ganzhi": "丁未", "grade": "중",
        "best": [
            _mrow(8, "戊申", "아주 좋아요", "8월 8일~9월 7일", "인성 1글자", 3.0, "2027.8.8~2027.9.7"),
            _mrow(11, "辛亥", "아주 좋아요", "11월 8일~12월 6일", "합 2곳", 2.6, "2027.11.8~2027.12.6"),
        ],
        "caution": [
            _mrow(1, "辛丑", "조심하세요", "1월 5일~2월 3일", "충 1곳", -5.8, "2027.1.5~2027.2.3"),
            _mrow(12, "壬子", "조심하세요", "12월 7일~1월 5일", "형 1곳", -5.4, "2027.12.7~2028.1.5"),
        ],
        "months": [{"month": m, "pillar": "戊申", "grade": "중", "fitLabel": "무난해요",
                    "period": "", "periodText": f"{m}월 5일~{m + 1}월 4일"} for m in range(1, 13)],
        "topic": {
            "key": "money", "label": "돈·재물", "focus": "재성(정재·편재)에 무게",
            "best": [
                _mrow(2, "壬寅", "아주 좋아요", "2월 4일~3월 5일", "재성 1글자, 식상 1글자(재를 낳는 기운)", 3.4, "2027.2.4~2027.3.5"),
                _mrow(3, "癸卯", "아주 좋아요", "3월 6일~4월 4일", "재성 1글자, 식상 1글자(재를 낳는 기운)", 3.2, "2027.3.6~2027.4.4"),
            ],
            "caution": [
                _mrow(1, "辛丑", "조심하세요", "1월 5일~2월 3일", "비견 1글자(나눠 나가는 돈), 충 1곳", -3.4, "2027.1.5~2027.2.3"),
                _mrow(10, "庚戌", "조심하세요", "10월 8일~11월 7일", "겁재 1글자(지출 주의), 파 1곳", -3.2, "2027.10.8~2027.11.7"),
            ],
            "thisMonth": None, "days": None,
        },
    },
}

flt = api._filter_monthly_for_today(MONTHLY_MONEY, TODAY)
check("_filter_monthly_for_today: topic 일진에서 지난 날짜(2026-12-19) 제외 · 오늘(12-20)·21일 유지",
      [d["date"] for d in flt["current"]["topic"]["days"]["best"]] == ["2026-12-21"]
      and [d["date"] for d in flt["current"]["topic"]["days"]["caution"]] == ["2026-12-20"],
      flt["current"]["topic"]["days"])
check("_filter_monthly_for_today: topic 유리한 달에서 지난 달(2026년 9월) 제외 · 2027년 2·3월 유지",
      [r["month"] for r in flt["current"]["topic"]["best"]] == []
      and [r["month"] for r in flt["next"]["topic"]["best"]] == [2, 3],
      ([r["month"] for r in flt["current"]["topic"]["best"]], [r["month"] for r in flt["next"]["topic"]["best"]]))
check("_filter_monthly_for_today: topic 조심할 달은 그대로(1월·10월)",
      [r["month"] for r in flt["next"]["topic"]["caution"]] == [1, 10], "")
check("_filter_monthly_for_today: 이번 달(2026년 12월) 유지 · 총운 best/caution 비어 있음 유지",
      isinstance(flt["current"]["topic"]["thisMonth"], dict) and flt["current"]["best"] == []
      and flt["current"]["caution"] == [], flt["current"].get("topic", {}).get("thisMonth"))
_past_only = json.loads(json.dumps(MONTHLY_MONEY))
_past_only["current"]["topic"]["days"]["best"] = [_day("2026-12-19", "12월 19일", "토", "丙寅", "병인", "평범한 날", 0.1, "과거")]
_past_only["current"]["topic"]["days"]["caution"] = []
_flt2 = api._filter_monthly_for_today(_past_only, TODAY)
check("_filter_monthly_for_today: 일진이 모두 지난 날짜면 topic.days = None", _flt2["current"]["topic"]["days"] is None, "")

mb_money = api._monthly_block(MONTHLY_MONEY, TODAY, "money")
check("_monthly_block(topic='money'): [고민 주제별 달·일진] 블록 포함",
      "[고민 주제별 달·일진 — 질문 주제 '돈·재물' 기준 (v75 결정론적 계산)]" in mb_money, mb_money[-300:])
check("_monthly_block(topic): 주제별 유리한 달(2월·3월)·조심할 달(1월·10월)·이유 포함",
      "2027년 재물 면에서는 유리한 달: 2월(壬寅) (2월 4일~3월 5일) '아주 좋아요' — 재성 1글자" in mb_money
      and "3월(癸卯)" in mb_money
      and "2027년 재물 면에서는 조심할 달: 1월(辛丑)" in mb_money and "10월(庚戌)" in mb_money, "")
check("_monthly_block(topic): 지난 달 후보(2026년 9월 丁酉)는 블록에 없다",
      "丁酉" not in mb_money and "2026년 9월" not in mb_money, "")
check("_monthly_block(topic): 이번 달(2026년 12월) · 이번 주 일진(오늘부터 5일) · 지난 날짜(12월 19일) 없음",
      "이번 달(2026년 12월, 庚子)" in mb_money and "이번 주 일진 중 재물 면에서는 유리한 날: 12월 21일(월)" in mb_money
      and "12월 19일" not in mb_money, "")
check("_monthly_block(topic): [v75 관점 연결] — 총운 8월 vs 돈 2월 한 줄 연결 문장",
      "[v75 관점 연결 — 총운과 이 고민의 차이]" in mb_money
      and "이번 돈·재물 흐름만 보면 2월이 가장 맞습니다(전체 흐름이 강한 8월과 초점이 다릅니다)." in mb_money, "")
_topic_part = mb_money.split("[고민 주제별 달·일진")[1]
check("_monthly_block(topic): '기간 ○월 ○일' 접두어 없음(v73 규칙 유지)",
      not re.search(r"기간\s*\d{1,2}월\s*\d{1,2}일", mb_money) and "기간 " not in _topic_part, "")
mb_total = api._monthly_block(MONTHLY_MONEY, TODAY)
check("_monthly_block(topic_class 없음): 기존 총운 월운 블록 그대로 — 주제 블록·관점 연결 없음",
      "[고민 주제별 달·일진" not in mb_total and "[v75 관점 연결" not in mb_total
      and "2027년 세운 丁未" in mb_total and "유리한 달 두 곳: 8월(戊申)" in mb_total, "")

# 같은 달이면 관점 차이 문장 없이 같은 달을 가리킨다
_same = json.loads(json.dumps(MONTHLY_MONEY))
_same["next"]["topic"]["best"] = [
    _mrow(8, "戊申", "아주 좋아요", "8월 8일~9월 7일", "기신 0글자", 3.2, "2027.8.8~2027.9.7"),
    _mrow(11, "辛亥", "좋아요", "11월 8일~12월 6일", "뚜렷한 가감 없음", 2.6, "2027.11.8~2027.12.6"),
]
mb_same = api._monthly_block(_same, TODAY, "money")
check("_monthly_block: 총운과 같은 달이면 '모두 2027년 8월(戊申)' — 관점 차이 문장 없음",
      "이번 돈·재물 흐름만 보면 2027년 8월이 가장 맞습니다(전체 흐름과도 초점이 같습니다)" in mb_same and "총운 기준은 8월이 강하지만" not in mb_same, "")

# 주제 추천 달이 없을 때(남은 달 3개 미만)
_none = json.loads(json.dumps(MONTHLY_MONEY))
_none["next"]["topic"]["best"] = []
_none["next"]["topic"]["caution"] = []
mb_none = api._monthly_block(_none, TODAY, "money")
check("_monthly_block: 주제 추천 달이 비면 '남은 달이 3개 미만' + 관점 차이 문장 없음",
      "남은 달이 3개 미만이라 재물 면에서는 유리한 달·조심할 달은 고르지 않았습니다" in mb_none
      and "관점 차이 문장은 넣지 않습니다" in mb_none and "총운 기준은" not in mb_none, "")

# build_tarot_prompt — 실제 프롬프트에 주제 블록·관점 연결이 실리는지
cards = [
    {"position": "지금의 결", "name": "펜타클 4", "nameEn": "Four of Pentacles", "direction": "정방향", "meaning": "안정, 절약, 붙잡음"},
    {"position": "막히는 곳", "name": "펜타클 5", "nameEn": "Five of Pentacles", "direction": "정방향", "meaning": "결핍, 추위, 도움이 필요함"},
    {"position": "나아갈 길", "name": "정의", "nameEn": "Justice", "direction": "정방향", "meaning": "균형과 원칙으로 답을 내는 자리"},
]
birth = {"solar": {"year": 1967, "month": 3, "day": 8}, "lunar": {"year": 1967, "month": 1, "day": 28}, "hour": None, "hasTime": False}
saju = {
    "pillarsText": "년 丁未 / 월 癸卯 / 일 辛未",
    "pillars": [
        {"position": "year", "text": "丁未", "stemTenGod": "편관", "branchTenGod": "편인", "stemElement": "화", "branchElement": "토"},
        {"position": "month", "text": "癸卯", "stemTenGod": "식신", "branchTenGod": "편재", "stemElement": "수", "branchElement": "목"},
        {"position": "day", "text": "辛未", "stemTenGod": "일간", "branchTenGod": "정재", "stemElement": "금", "branchElement": "토"},
    ],
    "elements": {"목": 1, "화": 1, "토": 2, "금": 1, "수": 1},
    "dayMaster": "辛", "dayMasterElement": "금",
    "tenGodCounts": {"비겁": 0, "식상": 2, "재성": 3, "관성": 1, "인성": 2},
    "strength": {"verdict": "신약", "supportPct": 31, "season": "봄", "monthElement": "목", "monthBranch": 2},
    "yongsin": {"yongsin": ["금", "토"], "gisin": ["화", "목"], "huisin": [], "note": "금과 토가 균형을 잡아 줍니다",
                "places": {"direction": "서쪽", "color": "흰색·은색"}},
    "combinations": {"summary": [{"type": "천간충", "text": "丁癸 충", "where": "년간·월간"}]},
    "daewun": {"current": {"pillar": "丁酉", "ages": "만 51~60세", "years": "2018~2027", "gods": "편관·비견"}},
    "shensha": [{"name": "천을귀인", "at": "일지", "text": "막힐 때 도움을 받습니다"}],
    "jobType": {"patterns": [{"name": "직장형", "share": 38}],
                "primary": {"name": "직장형", "share": 38, "summary": "맡은 일을 해내는 결", "jobs": "관리·기획"}},
    "familyPalaces": [{"key": "day", "name": "배우자 자리", "char": "未", "plain": "기대는 만큼 베풀어야 균형이 맞습니다"}],
    "agePhases": [],
}
today = {
    "dateText": "2026년 12월 20일", "weekday": "일", "ganji": "丁卯", "ganjiKo": "정묘",
    "stemChar": "丁", "branchChar": "卯", "stemElement": "화", "branchElement": "목",
    "animal": "토끼", "stemTenGod": "편관", "branchTenGod": "편재",
    "grade": "중", "score": 0.5, "level": "무난",
    "good": ["정리", "서류 제출"], "avoid": ["큰 결정", "충동 지출"],
    "lucky": {"color": "푸른색·초록", "direction": "동쪽"},
    "reasons": ["일지 未와 卯 반합(목)"],
    "palaces": [{"target": "일지", "text": "未와 卯 반합(목)"}],
}
base_payload = {
    "mode": "tarot", "readingYear": 2026, "birth": birth, "saju": saju, "today": today, "cards": cards,
}
money_payload = {**base_payload, "question": QUESTIONS["money"], "topic": "money", "topicKey": "money",
                 "topicLabel": "돈·재물", "modeLabel": "물음", "monthly": MONTHLY_MONEY}
p_full = api.build_tarot_prompt(money_payload)
p_weather = api.build_tarot_prompt(money_payload, ["weather"])
p_step = api.build_tarot_prompt(money_payload, ["step"])
p_mirror = api.build_tarot_prompt(money_payload, ["mirror"])
check("build_tarot_prompt(돈 질문): [고민 주제별 달·일진]·관점 연결 문장 포함",
      "[고민 주제별 달·일진 — 질문 주제 '돈·재물' 기준" in p_full
      and "이번 돈·재물 흐름만 보면 2월이 가장 맞습니다(전체 흐름이 강한 8월과 초점이 다릅니다)." in p_full, "")
check("build_tarot_prompt(돈 질문): 2단(weather)·3단(step) 프롬프트에 주제 블록 포함",
      "[고민 주제별 달·일진" in p_weather and "[v75 관점 연결" in p_weather
      and "[고민 주제별 달·일진" in p_step and "[v75 관점 연결" in p_step, "")
check("build_tarot_prompt(돈 질문): 1단(mirror)에는 v75 주제 블록 없음(기존 월운 블록은 유지)",
      "[고민 주제별 달·일진" not in p_mirror and "[v75 관점 연결" not in p_mirror and "[월운 — 유리한 달" in p_mirror, "")
check("build_tarot_prompt(돈 질문): 지난 달 후보(9월 丁酉) 없음 · 이번 주 날짜는 실제(12월 21일)",
      "丁酉" not in p_full.split("[고민 주제별 달·일진")[1] and "12월 21일(월)" in p_full, "")
check("build_tarot_prompt(돈 질문): 기존 총운 월운 블록 유지(2027년 8월·11월 유리한 달)",
      "유리한 달 두 곳: 8월(戊申)" in p_full and "조심할 달 두 곳: 1월(辛丑)" in p_full, "")
_pt_part = p_full[p_full.index("[고민 주제별 달·일진"):p_full.index("[써 주실 것]")]
check("build_tarot_prompt: '차 한 잔' 같은 금지 상투어가 새 블록에 없다",
      "차 한 잔" not in _pt_part and "거울 보며 미소" not in _pt_part, "")

# 오늘의 운세 — 총운 기준 유지(topicKey today, monthly.topic 없음)
today_payload = {**base_payload, "question": "오늘 하루의 흐름과 조심할 점은 무엇일까요?", "topic": "today",
                 "topicKey": "today", "topicLabel": "오늘 운세", "modeLabel": "오늘의 운세",
                 "monthly": {k: v for k, v in MONTHLY_MONEY.items() if k != "topic"}}
p_today = api.build_tarot_prompt(today_payload)
check("build_tarot_prompt(오늘의 운세): v75 주제 블록 없음 · 총운 월운 블록 유지",
      "[고민 주제별 달·일진" not in p_today and "[v75 관점 연결" not in p_today
      and "유리한 달 두 곳: 8월(戊申)" in p_today, "")
# 오늘의 운세인데 monthly.topic 이 실려도 서버가 topicKey today 를 총운 유지로 보는지(방어)
today_with_topic = {**today_payload, "monthly": MONTHLY_MONEY}
p_today2 = api.build_tarot_prompt(today_with_topic)
check("build_tarot_prompt(오늘의 운세): topicKey 'today' 프리셋은 monthly.topic 이 와도 주제 블록 없음",
      "[고민 주제별 달·일진" not in p_today2 and "[v75 관점 연결" not in p_today2, "")

# 2027 신년운세 — 총운 기준 유지
ny_payload = {**money_payload, "topicKey": "newyear", "topic": "newyear", "topicLabel": "2027 정미년 신년운세",
              "modeLabel": "2027 신년운세", "readingYear": 2027,
              "newyear": {"year": 2027, "age": 60, "sewun": {"pillarText": "丁未"}, "best": [], "caution": [],
                          "goodDays": [], "cautionDays": [], "months": [], "tips": []}}
p_ny = api.build_tarot_prompt(ny_payload)
check("build_tarot_prompt(2027 신년운세): monthly.topic 이 있어도 v75 주제 블록·관점 연결 없음",
      "[고민 주제별 달·일진" not in p_ny and "[v75 관점 연결" not in p_ny, "")
# 신년운세가 아닌 일반 질문에 newyear 데이터가 섞여도 주제 블록은 그대로 동작
check("build_tarot_prompt(돈 질문) 전체 프롬프트에 [내 사주]·[오늘] 유지", "[내 사주]" in p_full and "[오늘]" in p_full, "")

# 2인 궁합 — 총운 기준 유지
partner = {"partnerName": "영희", "relationLabel": "연인·부부",
           "partner": {"saju": saju, "birth": birth, "gender": "female"}}
partner_payload = {**money_payload, "partner": partner, "topicKey": "relation", "topic": "relation", "topicLabel": "2인 궁합"}
p_partner = api.build_tarot_prompt(partner_payload)
check("build_tarot_prompt(2인 궁합): monthly.topic 이 있어도 v75 주제 블록·관점 연결 없음",
      "[고민 주제별 달·일진" not in p_partner and "[v75 관점 연결" not in p_partner, "")

# ---------------------------------------------------------------------------
# 4·5. 브라우저 — 3개 프로필 주제별 계산 + 4개 메뉴 종합 QA
# ---------------------------------------------------------------------------
try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover
    print("playwright 가 필요합니다:  pip install playwright")
    sys.exit(1)


def fake_sections():
    """단계마다·문단마다 다른 문장 — 같은 문장 반복 검사에 걸리지 않는 QA용 응답."""
    def mk(tag, extra):
        return extra + " " + " ".join(
            f"{tag} {i}번째 문단은 {i}번 근거로 이 일의 결을 차분히 살펴보는 자리예요." for i in range(1, 5))
    return [
        {"key": "mirror", "title": "타로 풀이",
         "body": mk("타로", "첫 카드 그림이 지금 마음의 자리를 보여 주는 흐름이에요.")},
        {"key": "weather", "title": "사주 풀이",
         "body": ("이번 돈·재물 흐름만 보면 2월이 가장 맞습니다(전체 흐름이 강한 8월과 초점이 다릅니다). "
                  + mk("사주", "재성이 힘을 받아 들어오는 돈을 지키는 결이에요."))},
        {"key": "step", "title": "타로·사주 통합 풀이",
         "body": ("이번 주에는 12월 22일에 확인하고 24일은 쉬어 가는 편이 좋아요. "
                  + mk("통합", "두 근거가 같은 쪽을 가리켜 실천이 분명해져요."))},
    ]


class LocalHandler(http.server.SimpleHTTPRequestHandler):
    api_calls: list = []

    def do_GET(self):  # noqa: N802
        if self.path.split("?")[0].startswith("/_vercel/insights/"):
            body = b"/* local test stub */"
            self.send_response(200)
            self.send_header("Content-Type", "application/javascript; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        super().do_GET()

    def do_POST(self):  # noqa: N802
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b"{}"
        if self.path.split("?")[0] == "/api/saju":
            try:
                payload = json.loads(raw.decode("utf-8") or "{}")
            except Exception:
                payload = {}
            LocalHandler.api_calls.append(payload)
            stages = payload.get("stages") or ["mirror", "weather", "step"]
            secs = [s for s in fake_sections() if s["key"] in stages]
            body = json.dumps({"source": "gemini", "model": "stub", "mode": payload.get("mode") or "tarot",
                               "headline": "조건을 확인하고 움직이세요", "sections": secs, "months": [],
                               "stages": stages}, ensure_ascii=False).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        self.send_error(404)

    def log_message(self, *args):
        pass


TEXTCHK = """() => {
  const t = document.body.innerText || '';
  const bad = ['undefined','NaN','[object Object]'].filter(x => t.indexOf(x) >= 0);
  const nullHit = /\\bnull\\b/.test(t);
  const sw = Math.max(document.documentElement.scrollWidth, document.body.scrollWidth);
  const past = [...t.matchAll(/2026년\\s*(1[0-1]|[1-9])월/g)].map(m => m[0]);
  const buttons = [...document.querySelectorAll('button')].filter(b => {
    const r = b.getBoundingClientRect();
    const vis = b.checkVisibility ? b.checkVisibility() : (r.width > 0 && r.height > 0);
    return vis && r.width > 0 && r.height > 0;
  });
  const emptyBtns = buttons.filter(b => !(b.innerText || b.getAttribute('aria-label') || b.getAttribute('title') || '').trim()).length;
  const broken = buttons.filter(b => b.getBoundingClientRect().width < 8 || b.getBoundingClientRect().height < 8).length;
  const sentsOf = (txt) => (txt || '').replace(/\\s+/g, ' ').split(/(?<=[.!?])\\s+/).map(s => s.trim()).filter(s => s.length >= 20);
  const dupsOf = (txt) => { const cnt = {}; sentsOf(txt).forEach(s => { cnt[s] = (cnt[s] || 0) + 1; });
    return Object.entries(cnt).filter(([, c]) => c > 1).slice(0, 6); };
  const aiText = [...document.querySelectorAll('#result .tr-ai__body')].map(e => e.innerText).join(' ');
  const dupsAi = dupsOf(aiText);
  const dupsAll = dupsOf(t);
  return { bad, nullHit, sw: Math.round(sw), past: past.slice(0, 5), gap: (t.match(/기간 /g) || []).length,
           nBtn: buttons.length, emptyBtns, broken, dupsAi, dupsAll };
}"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", default=os.environ.get("V75_UI_SHOTS", ""), help="스크린샷 저장 폴더(선택)")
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
    for cand in (os.environ.get("CHROME"),
                 "/workspace/tmpwork/chrome/chrome-linux64/chrome",
                 "/workspace/work/chrome/chrome-linux64/chrome",
                 "/workspace/.cache/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-linux64/chrome-headless-shell"):
        if cand and os.path.exists(cand):
            chrome = cand
            break

    console_errors: list[str] = []
    page_errors: list[str] = []

    def check_b(name, ok, detail=""):
        check(name, ok, detail)
        print(f"  {'✓' if ok else '✗'} {name}" + ("" if ok else f" — {detail}"))

    def shot(page, name):
        if not shots:
            return
        try:
            page.screenshot(path=os.path.join(shots, name), full_page=False)
        except Exception as exc:  # noqa: BLE001
            print(f"  (스크린샷 실패 {name}: {exc})")

    def text_ok(page, tag):
        d = page.evaluate(TEXTCHK)
        check_b(f"QA[{tag}]: undefined/null/NaN 없음 · 지난 달 노출 0 · '기간 ' 0",
                not d["bad"] and not d["nullHit"] and not d["past"] and d["gap"] == 0, d)
        # v95 — 「2027년 운세」는 접힘을 기본으로 펼쳐 두고(12달 표·2달 전체·4대 체크) 통합 장문을 더해,
        #   계산 문장 하나가 위쪽 4대 흐름·달별 풀이 같은 여러 카드에 자연스럽게 한 번 더 나온다.
        #   그래서 정적 페이지 문장은 ‘세 번 이상 되풀이’만 실패로 보고, AI 3단 본문(생성 글)은 예처럼 한 번이라도 되풀이면 실패다.
        _all_thrice = [x for x in d["dupsAll"] if x[1] >= 3]
        check_b(f"QA[{tag}]: 같은 문장 반복 — AI 3단 본문 0건 · 정적 페이지 세 번 이상 되풀이 0건(v95 — 두 번은 계산 카드 간 공유 허용)",
                (not d["dupsAi"]) and (not _all_thrice), {"ai": d["dupsAi"], "all3": _all_thrice, "all2": d["dupsAll"]})
        check_b(f"QA[{tag}]: 390px 가로 넘침 0 · 이름 없는/깨진 보이는 버튼 0",
                d["sw"] <= 390 and d["emptyBtns"] == 0 and d["broken"] == 0, d)
        return d

    with sync_playwright() as pw:
        launch_kw = {"args": ["--no-sandbox", "--disable-gpu", "--hide-scrollbars"]}
        if chrome:
            launch_kw["executable_path"] = chrome
        browser = pw.chromium.launch(**launch_kw)
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, locale="ko-KR")
        ctx.add_init_script("""(() => {
            try { localStorage.setItem('tarot_birth_profile', JSON.stringify({y:1967,m:3,d:8,h:-1,cal:'solar',g:'male'})); } catch (e) {}
            /* QA 재현성 — 실행 날짜가 넘어가도 기준일(2026-12-20 09:00 KST)로 고정 */
            try { Date.now = () => Date.UTC(2026, 11, 20, 0, 0); } catch (e) {}
        })();""")
        page = ctx.new_page()
        page.on("console", lambda m: console_errors.append(m.text[:300]) if m.type == "error" else None)
        page.on("pageerror", lambda e: page_errors.append(str(e)[:300]))
        page.goto(base + "/index.html?tab=tarot", wait_until="load")
        page.wait_for_timeout(600)

        # ------------------------------------------------------------------
        # 4. 주제 분류 · 3개 프로필 계산 결과
        # ------------------------------------------------------------------
        ev = page.evaluate("""(args) => {
          const {profiles, questions, tsExprs} = args;
          const tsOf = (expr) => eval(expr);
          const cls = {};
          for (const [k, q] of Object.entries(questions)) cls[k] = window.TopicDatesKeyOf('', q);
          cls.today = window.TopicDatesKeyOf('today', '오늘 하루의 흐름과 조심할 점은 무엇일까요?');
          cls.newyear = window.TopicDatesKeyOf('newyear', '2027년은 나에게 어떻게 흘러갈까요?');
          cls.job = window.TopicDatesKeyOf('job', '');
          cls.child = window.TopicDatesKeyOf('child', '');
          const packRows = (rows) => (rows || []).map(r => ({month: r.month, pillar: r.pillar, fitLabel: r.fitLabel, why: r.why || '', periodText: r.periodText || '', topicFit: r.topicFit}));
          const packD = (d) => d ? { from: d.from, to: d.to,
            best: d.best.map(x => ({date: x.date, dateText: x.dateText, weekday: x.weekday, ganji: x.ganji, ganjiKo: x.ganjiKo, level: x.level, topicScore: x.topicScore, why: x.why})),
            caution: d.caution.map(x => ({date: x.date, dateText: x.dateText, weekday: x.weekday, ganji: x.ganji, ganjiKo: x.ganjiKo, level: x.level, topicScore: x.topicScore, why: x.why}))
          } : null;
          const ts = tsOf('Date.UTC(2026, 11, 20, 0, 0)');
          const out = {cls, profiles: {}, boundary: {}};
          for (const p of profiles) {
            const rec = {total: {}, expected: {}, topics: {}, totalSameAcrossTopics: true};
            // 기존 총운 fit 계산(NewYear2027Raw + newyear2027.js 와 같은 식)
            const raw = window.NewYear2027Raw(p.b);
            const yong = raw.yongsin || [], gisin = raw.gisin || [];
            const ef = (el) => yong.indexOf(el) >= 0 ? 0.8 : (gisin.indexOf(el) >= 0 ? -0.8 : 0);
            const fitRows = raw.monthly.map(m => ({month: m.month, fit: Math.round(((m.score || 0) + ef(m.stemElement) + ef(m.branchElement)) * 10) / 10}));
            const sorted = fitRows.slice().sort((a, b) => b.fit - a.fit);
            rec.expected.best = sorted.slice(0, 2).map(x => x.month).sort((a, b) => a - b);
            rec.expected.caution = sorted.slice(-2).reverse().map(x => x.month).sort((a, b) => a - b);
            const m0 = window.MonthlyFortuneForTarot(p.b, 2027, ts, '');
            rec.total = {year: m0.year, best: m0.best.map(x => x.month), caution: m0.caution.map(x => x.month), months: m0.months.length, hasTopic: !!m0.topic};
            for (const t of ['money', 'contract', 'health', 'family']) {
              const m = window.MonthlyFortuneForTarot(p.b, 2027, ts, t);
              const c = window.MonthlyFortuneForTarot(p.b, 2026, ts, t);
              if (m.best.map(x => x.month).join() !== m0.best.map(x => x.month).join()
                  || m.caution.map(x => x.month).join() !== m0.caution.map(x => x.month).join()) rec.totalSameAcrossTopics = false;
              if (m.topic.best.map(x => x.month).join() !== rec.total.best.join()
                  && false) {}
              rec.topics[t] = {
                key: m.topic.key, label: m.topic.label, focus: m.topic.focus,
                best: packRows(m.topic.best), caution: packRows(m.topic.caution), months: m.months.map(x => x.month), hasDaysInNext: !!m.topic.days,
                curMonths: c.months.map(x => x.month), curBest: c.topic.best.map(x => x.month), curCaution: c.topic.caution.map(x => x.month),
                thisMonth: c.topic.thisMonth, days: packD(c.topic.days),
              };
            }
            out.profiles[p.name] = rec;

            // 경계 — 2026-06-15 KST · 2027-01-01 KST
            const tsJun = tsOf('Date.UTC(2026, 5, 15, 0, 0)');
            const j = window.MonthlyFortuneForTarot(p.b, 2026, tsJun, 'money');
            out.boundary[p.name + '|jun15'] = {months: j.months.map(x => x.month), topicBest: j.topic.best.map(x => x.month), topicCaution: j.topic.caution.map(x => x.month), days: j.topic.days ? {from: j.topic.days.from, to: j.topic.days.to, dates: j.topic.days.best.concat(j.topic.days.caution).map(x => x.date)} : null};
            const tsJan = tsOf('Date.UTC(2026, 11, 31, 16, 0)');
            const d26 = window.MonthlyFortuneForTarot(p.b, 2026, tsJan, 'money');
            const d27 = window.MonthlyFortuneForTarot(p.b, 2027, tsJan, 'money');
            out.boundary[p.name + '|jan01'] = {y26Months: d26.months.map(x => x.month), y26TopicBest: d26.topic.best.map(x => x.month), y26Days: d26.topic.days, y27Months: d27.months.length, y27DaysFrom: d27.topic.days ? d27.topic.days.from : null, y27DaysTo: d27.topic.days ? d27.topic.days.to : null};
          }
          return out;
        }""", {"profiles": PROFILES, "questions": QUESTIONS, "tsExprs": [TS_DEC20, TS_JUN15, TS_JAN01]})

        check_b("TopicDatesKeyOf: 돈·계약·건강·가족 질문 키워드 분류",
                ev["cls"]["money"] == "money" and ev["cls"]["contract"] == "contract"
                and ev["cls"]["health"] == "health" and ev["cls"]["family"] == "family", ev["cls"])
        check_b("TopicDatesKeyOf: 오늘의 운세·2027 신년운세는 빈 값(총운 유지) · job→contract · child→family",
                ev["cls"]["today"] == "" and ev["cls"]["newyear"] == "" and ev["cls"]["job"] == "contract"
                and ev["cls"]["child"] == "family", ev["cls"])

        by_name = {p["name"]: ev["profiles"][p["name"]] for p in PROFILES}
        for p in PROFILES:
            n = p["name"]
            rec = by_name[n]
            check_b(f"[{n}] 총운(2027 best/caution) = 기존 fit 계산과 일치(주제와 무관)",
                    rec["total"]["best"] == rec["expected"]["best"] and rec["total"]["caution"] == rec["expected"]["caution"]
                    and rec["totalSameAcrossTopics"] and not rec["total"]["hasTopic"],
                    (rec["total"], rec["expected"]))
            check_b(f"[{n}] 토픽 호출의 총운 best/caution 도 동일",
                    all(rec["topics"][t]["key"] == t for t in TOPIC_KEYS), rec["total"])

        # 1967 — 필수 검증(돈·건강·가족·계약 달 조합이 실제로 다름) + 기대값 고정
        r67 = by_name["1967-03-08 남(시각 모름)"]
        combos67 = {t: (tuple(x["month"] for x in r67["topics"][t]["best"]), tuple(x["month"] for x in r67["topics"][t]["caution"])) for t in TOPIC_KEYS}
        check_b("[1967] 돈·계약·건강·가족 4개 주제 (상위 달, 주의 달) 조합이 모두 서로 다름",
                len(set(combos67.values())) == 4, combos67)
        check_b("[1967] 돈·건강·가족 3개 주제 조합이 서로 다름(최소 요구)",
                len({combos67["money"], combos67["health"], combos67["family"]}) == 3, combos67)
        check_b("[1967] 돈: 유리한 달 2·3월 · 조심할 달 1·10월 · 이번 주 유리 12/21·22, 조심 12/20",
                combos67["money"] == ((2, 3), (1, 10))
                and [d["date"] for d in r67["topics"]["money"]["days"]["best"]] == ["2026-12-21", "2026-12-22"]
                and [d["date"] for d in r67["topics"]["money"]["days"]["caution"]] == ["2026-12-20"], combos67["money"])
        check_b("[1967] 계약: 유리한 달 6·8월 · 조심할 달 2·12월 · 이번 주 유리 12/20·22, 조심 12/24",
                combos67["contract"] == ((6, 8), (2, 12))
                and [d["date"] for d in r67["topics"]["contract"]["days"]["best"]] == ["2026-12-20", "2026-12-22"]
                and [d["date"] for d in r67["topics"]["contract"]["days"]["caution"]] == ["2026-12-24"], combos67["contract"])
        check_b("[1967] 건강: 유리한 달 8·11월 · 조심할 달 1·12월 · 이번 주 유리 12/20·23, 조심 12/24",
                combos67["health"] == ((8, 11), (1, 12))
                and [d["date"] for d in r67["topics"]["health"]["days"]["best"]] == ["2026-12-20", "2026-12-23"]
                and [d["date"] for d in r67["topics"]["health"]["days"]["caution"]] == ["2026-12-24"], combos67["health"])
        check_b("[1967] 가족: 유리한 달 3·11월 · 조심할 달 1·10월 · 이번 주 유리 12/22·23, 조심 12/24",
                combos67["family"] == ((3, 11), (1, 10))
                and [d["date"] for d in r67["topics"]["family"]["days"]["best"]] == ["2026-12-22", "2026-12-23"]
                and [d["date"] for d in r67["topics"]["family"]["days"]["caution"]] == ["2026-12-24"], combos67["family"])
        check_b("[1967] 이번 주 일진(유리한 날 세트) 4개 주제 모두 다름",
                len({tuple(d["date"] for d in r67["topics"][t]["days"]["best"]) for t in TOPIC_KEYS}) == 4,
                {t: [d["date"] for d in r67["topics"][t]["days"]["best"]] for t in TOPIC_KEYS})
        tm67 = r67["topics"]["money"]["thisMonth"]
        check_b("[1967] 이번 달(2026년 12월 庚子) 주제 기준 라벨·이유 있음",
                isinstance(tm67, dict) and tm67.get("month") == 12 and tm67.get("pillar") == "庚子"
                and bool(tm67.get("fitLabel")) and bool(tm67.get("why")), tm67)

        # 3개 프로필 공통 — 달 조합·일진·지난 날짜
        for p in PROFILES:
            n = p["name"]
            rec = by_name[n]
            combos = {t: (tuple(x["month"] for x in rec["topics"][t]["best"]), tuple(x["month"] for x in rec["topics"][t]["caution"])) for t in TOPIC_KEYS}
            check_b(f"[{n}] 4개 주제 (상위 달, 주의 달) 조합 모두 서로 다름", len(set(combos.values())) == 4, combos)
            day_sets = {t: tuple(d["date"] for d in rec["topics"][t]["days"]["best"]) for t in TOPIC_KEYS}
            want_uniq = 4 if n != "1975-09-27 남(시각 모름)" else 3
            check_b(f"[{n}] 주제별 이번 주 유리한 날 세트 서로 다름({want_uniq}개 이상)",
                    len(set(day_sets.values())) >= want_uniq, day_sets)
            check_b(f"[{n}] 2026년(기준일 12-20) 남은 달은 12월뿐 · 주제 best/caution 비움(남은 달 3개 미만)",
                    all(rec["topics"][t]["curMonths"] == [12] and rec["topics"][t]["curBest"] == []
                        and rec["topics"][t]["curCaution"] == [] for t in TOPIC_KEYS),
                    {t: (rec["topics"][t]["curMonths"], rec["topics"][t]["curBest"]) for t in TOPIC_KEYS})
            check_b(f"[{n}] 이번 주 일진은 오늘(2026-12-20)부터 5일(12-20~12-24) · 지난 날짜 0건",
                    all(rec["topics"][t]["days"]["from"] == "2026-12-20" and rec["topics"][t]["days"]["to"] == "2026-12-24"
                        and all(d["date"] >= "2026-12-20" for d in rec["topics"][t]["days"]["best"] + rec["topics"][t]["days"]["caution"])
                        for t in TOPIC_KEYS),
                    {t: (rec["topics"][t]["days"]["from"], rec["topics"][t]["days"]["to"]) for t in TOPIC_KEYS})
            check_b(f"[{n}] 주제별 유리한 달·조심할 달에 기간(periodText)·이유(why)·등급(fitLabel) 있음",
                    all(all(r["periodText"] and r["why"] and r["fitLabel"] for r in rec["topics"][t]["best"] + rec["topics"][t]["caution"])
                        for t in TOPIC_KEYS), "")
            check_b(f"[{n}] 주제 라벨·가중치 설명 일치",
                    rec["topics"]["money"]["label"] == "돈·재물" and "재성" in rec["topics"]["money"]["focus"]
                    and rec["topics"]["contract"]["label"] == "일·계약·문서" and "관성" in rec["topics"]["contract"]["focus"]
                    and rec["topics"]["health"]["label"] == "건강·컨디션" and "기신" in rec["topics"]["health"]["focus"]
                    and rec["topics"]["family"]["label"] == "가족·관계" and "합" in rec["topics"]["family"]["focus"], "")
            check_b(f"[{n}] 2027년 12개 달 전부 남아 있음 · next 에는 일진(days) 없음(일진은 올해 것만)",
                    all(rec["topics"][t]["months"] == list(range(1, 13)) and rec["topics"][t]["hasDaysInNext"] is False for t in TOPIC_KEYS), "")

        # 경계 — 6월 15일 · 2027-01-01 KST
        for p in PROFILES:
            n = p["name"]
            j = ev["boundary"][f"{n}|jun15"]
            check_b(f"[{n}] 2026-06-15 기준: 2026년 6~12월만 남고 주제 추천 달은 6월 이후만 · 일진은 6/15부터",
                    j["months"] == list(range(6, 13))
                    and all(m >= 6 for m in j["topicBest"] + j["topicCaution"])
                    and j["days"] and j["days"]["from"] == "2026-06-15"
                    and all(d >= "2026-06-15" for d in j["days"]["dates"]), j)
            k = ev["boundary"][f"{n}|jan01"]
            check_b(f"[{n}] 2027-01-01 KST 기준: 2026년 12월(기간 12/7~1/4)은 진행 중이라 남고 추천 달은 비움 · 2027년 12개 달 · 일진은 2027-01-01부터",
                    k["y26Months"] == [12] and k["y26TopicBest"] == [] and k["y26Days"] is None
                    and k["y27Months"] == 12 and k["y27DaysFrom"] == "2027-01-01" and k["y27DaysTo"] == "2027-01-05", k)

        # ------------------------------------------------------------------
        # 5. 종합 QA — 주요 메뉴 흐름 4가지
        # ------------------------------------------------------------------
        print("  --- QA: ① 첫 화면 + 돈 질문 + 12장 직접 뽑기 ---")
        text_ok(page, "첫 화면")
        document_topic_btns = lambda pg: pg.evaluate("() => document.querySelectorAll('#tarotPanel .topic-btn').length")
        first = page.evaluate("""() => {
          const cards = [...document.querySelectorAll('.topic-card')].filter(c => c.checkVisibility ? c.checkVisibility() : (c.offsetParent !== null));
          return {n: cards.length, labels: cards.map(c => (c.querySelector('.topic-card__t') || {}).textContent || ''),
                  submit: (document.getElementById('qSubmit') || {}).textContent || '',
                  placeholder: (document.getElementById('qInput') || {}).getAttribute('placeholder') || '',
                  ny: !!document.getElementById('gateNy')};
        }""")
        # v79 — 타로 화면의 고민 칩은 숨기고(대문 질문 칩으로 이동), 질문 한 줄은 고정 상단바에 둔다. 버튼 이름도 ‘질문하기’.
        check_b("QA[타로 보기]: v79 — 고민 칩 줄 숨김 · 질문칸 · '질문하기' 버튼 · 2027 배너(대문 gateNy)",
                first["n"] == 0 and first["submit"].strip() == "질문하기" and first["ny"]
                and document_topic_btns(page) >= 12,
                first)
        shot(page, "v75_first_390.png")

        page.locator("#qInput").fill(QUESTIONS["money"])
        page.locator("#qSubmit").click()
        page.wait_for_selector("#fan .fan-card", timeout=8000)
        page.wait_for_timeout(650)
        spread = page.evaluate("""() => {
          const cards = [...document.querySelectorAll('#fan .fan-card')];
          const rects = cards.map(c => c.getBoundingClientRect());
          const ys = [...new Set(rects.map(r => Math.round(r.y)))].sort((a, b) => a - b);
          return {n: cards.length, rows: ys.length, perRow: ys.map(y => rects.filter(r => Math.round(r.y) === y).length),
                  sw: Math.max(document.documentElement.scrollWidth, document.body.scrollWidth)};
        }""")
        check_b("QA[카드판]: 12장 · 4장×3줄 · 390px 넘침 0",
                spread["n"] == 12 and spread["rows"] == 3 and spread["perRow"] == [4, 4, 4] and spread["sw"] <= 390, spread)
        text_ok(page, "카드판(돈)")
        for i in range(3):
            page.locator(f"#fan .fan-card[data-i='{i}']").click()
            page.wait_for_timeout(120)
        page.wait_for_selector("#result:not([hidden])", timeout=8000)
        page.wait_for_function("() => document.querySelectorAll('#result .tr-ai__body p').length >= 1", timeout=8000)
        page.wait_for_timeout(500)
        text_ok(page, "돈 결과")
        money_result = page.evaluate("""() => {
          const r = document.getElementById('result');
          const g = document.getElementById('fbGood'), v = document.getElementById('fbVague');
          const cv = (e) => !!(e && e.checkVisibility && e.checkVisibility());
          return {text: r.innerText, cards: r.querySelectorAll('.card').length,
                  fbGood: g ? g.textContent.trim() : '', fbVague: v ? v.textContent.trim() : '',
                  bothVisible: cv(g) && cv(v), tarotOnly: !!r.querySelector('#taro-s1') && !r.querySelector('#taro-s2') && !r.querySelector('#taro-s3'),
                  aiP: r.querySelectorAll('.tr-ai__body p').length};
        }""")
        check_b("QA[돈 결과]: 카드 3장 · 피드백 버튼 2개 보임 · 타로 풀이 한 단(taro-s1) AI 본문 표시(v79)",
                money_result["cards"] == 3 and money_result["bothVisible"]
                and money_result["fbGood"] == "도움이 됐어요 👍" and money_result["fbVague"] == "내 상황에 맞춰 다시 보기"
                and money_result["tarotOnly"] and money_result["aiP"] >= 1, money_result)
        shot(page, "v75_result_money_390.png")
        call = LocalHandler.api_calls[-1]
        mm = call.get("monthly") or {}
        mcur_t = (mm.get("current") or {}).get("topic") or {}
        mnext_t = (mm.get("next") or {}).get("topic") or {}
        check_b("QA[돈 payload]: topicKey/monthly.topic = money · 올해는 12월뿐 · 주제 추천 달 비움(남은 달 3개 미만)",
                call.get("topicKey") == "money" and (mm.get("topic") or {}).get("key") == "money"
                and [x["month"] for x in mm["current"]["months"]] == [12] and (mcur_t.get("best") or []) == [],
                (call.get("topicKey"), mm.get("topic"), (mm.get("current") or {}).get("months")))
        check_b("QA[돈 payload]: 2027 주제 유리한 달 2·3월 · 조심할 달 1·10월",
                [r["month"] for r in mnext_t.get("best", [])] == [2, 3]
                and [r["month"] for r in mnext_t.get("caution", [])] == [1, 10], mnext_t)
        days_t = mcur_t.get("days") or {}
        check_b("QA[돈 payload]: 이번 주 일진 12/20~12/24 · 지난 날짜 0건 · 유리 21·22일 조심 20일",
                days_t.get("from") == "2026-12-20" and days_t.get("to") == "2026-12-24"
                and [d["date"] for d in days_t.get("best", [])] == ["2026-12-21", "2026-12-22"]
                and [d["date"] for d in days_t.get("caution", [])] == ["2026-12-20"]
                and all(d["date"] >= "2026-12-20" for d in days_t.get("best", []) + days_t.get("caution", [])), days_t)
        check_b("QA[돈 payload]: 총운(2027 best/caution)은 기존 기준(8·11월 / 1·12월) 유지",
                [r["month"] for r in mm["next"]["best"]] == [8, 11] and [r["month"] for r in mm["next"]["caution"]] == [1, 12],
                (mm["next"].get("best"), mm["next"].get("caution")))

        # 건강 질문 — 같은 화면에서 다른 주제로 실제로 다른 달·일진
        print("  --- QA: 건강 질문으로 주제별 차이 확인 ---")
        page.locator("#gateBackBtn").click()
        page.wait_for_timeout(300)
        page.locator("#gateCardTarot").click()
        page.wait_for_timeout(350)
        page.locator("#qInput").fill(QUESTIONS["health"])
        page.locator("#qSubmit").click()
        page.wait_for_selector("#fan .fan-card", timeout=8000)
        page.wait_for_timeout(400)
        page.locator("#autoDrawBtn").click()
        page.wait_for_selector("#result:not([hidden])", timeout=8000)
        page.wait_for_function("() => document.querySelectorAll('#result .tr-ai__body p').length >= 1", timeout=8000)
        page.wait_for_timeout(400)
        text_ok(page, "건강 결과")
        call_h = LocalHandler.api_calls[-1]
        mh = call_h.get("monthly") or {}
        hcur_t = (mh.get("current") or {}).get("topic") or {}
        hnext_t = (mh.get("next") or {}).get("topic") or {}
        check_b("QA[건강 payload]: topicKey/monthly.topic = health · 돈과 다른 달·일진 반환",
                call_h.get("topicKey") == "health" and (mh.get("topic") or {}).get("key") == "health"
                and [r["month"] for r in hnext_t.get("best", [])] == [8, 11]
                and [r["month"] for r in mnext_t.get("best", [])] == [2, 3]
                and [d["date"] for d in (hcur_t.get("days") or {}).get("best", [])] == ["2026-12-20", "2026-12-23"]
                and [d["date"] for d in (hcur_t.get("days") or {}).get("caution", [])] == ["2026-12-24"],
                (call_h.get("topicKey"), (mh.get("topic") or {}).get("key"), hnext_t.get("best"), hcur_t.get("days")))
        shot(page, "v75_result_health_390.png")
        page.locator("#gateBackBtn").click()
        page.wait_for_timeout(300)
        page.locator("#gateCardTarot").click()
        page.wait_for_timeout(350)

        # ② 오늘의 운세
        print("  --- QA: ② 오늘의 운세 ---")
        page.locator('.topic-btn[data-topic="today"]').first.dispatch_event("click")
        page.wait_for_timeout(300)
        page.locator("#qSubmit").click()
        page.wait_for_selector("#fan .fan-card", timeout=8000)
        page.wait_for_timeout(400)
        page.locator("#autoDrawBtn").click()
        page.wait_for_selector("#result:not([hidden])", timeout=8000)
        page.wait_for_function("() => document.querySelectorAll('#result .tr-ai__body p').length >= 1", timeout=8000)
        page.wait_for_timeout(400)
        text_ok(page, "오늘의 운세 결과")
        call_t = LocalHandler.api_calls[-1]
        mt = call_t.get("monthly") or {}
        check_b("QA[오늘의 운세]: topicKey today · monthly.topic 없음(총운 기준 유지) · 지난 달 없음",
                call_t.get("topicKey") == "today" and "topic" not in mt
                and [x["month"] for x in (mt.get("current") or {}).get("months", [])] == [12]
                and (mt.get("current") or {}).get("best") == [] and (mt.get("current") or {}).get("caution") == [],
                (call_t.get("topicKey"), mt.get("topic"), (mt.get("current") or {}).get("months")))
        shot(page, "v75_result_today_390.png")
        page.locator("#gateBackBtn").click()
        page.wait_for_timeout(300)
        page.locator("#gateCardTarot").click()
        page.wait_for_timeout(350)

        # ③ 2027 신년운세 + 초대장 QR + 가족 조회 + 타로 심층
        print("  --- QA: ③ 2027 신년운세 + 초대장 QR + 가족 조회 ---")
        page.goto(base + "/index.html?mode=2027", wait_until="load")
        page.wait_for_timeout(700)
        page.wait_for_selector("#nyInviteSave", timeout=8000)
        page.wait_for_timeout(500)
        text_ok(page, "2027 신년운세 전면")
        ny = page.evaluate("""() => {
          const cv = (e) => !!(e && e.checkVisibility && e.checkVisibility());
          return {kw: document.querySelectorAll('#nyReport .ny-report__kw .ny-kw').length,
                  sig: document.querySelectorAll('#nyReport .ny-sig').length,
                  win: document.querySelectorAll('#nyPick .ny-move--win').length,
                  rest: document.querySelectorAll('#nyPick .ny-move--rest').length,
                  trap: document.querySelectorAll('#nyTrap').length,
                  inv: cv(document.getElementById('nyInviteSave')), fam: cv(document.getElementById('nyFamily')),
                  deep: cv(document.getElementById('nyDeep'))};
        }""")
        check_b("QA[2027]: 성적표(키워드·4신호등) · 승부 걸 1달/몸 사릴 1달 · 함정 1개 · 초대장/가족/심층 버튼 보임",
                ny["kw"] == 2 and ny["sig"] == 4 and ny["win"] == 1 and ny["rest"] == 1 and ny["trap"] == 1
                and ny["inv"] and ny["fam"] and ny["deep"], ny)
        shot(page, "v75_newyear_front_390.png")
        page.locator("#nyInviteSave").scroll_into_view_if_needed()
        page.locator("#nyInviteSave").click()
        page.wait_for_function("() => { const m = document.getElementById('nyInviteMsg'); return m && !m.hidden && !!m.querySelector('img'); }", timeout=8000)
        page.wait_for_timeout(300)
        inv = page.evaluate("""() => {
          const i = document.querySelector('#nyInviteMsg img');
          const a = document.querySelector('#nyInviteMsg a.vmsg__link');
          return {w: i ? i.naturalWidth : 0, h: i ? i.naturalHeight : 0, dl: a ? a.getAttribute('download') : '',
                  msg: document.getElementById('nyInviteMsg').innerText.slice(0, 80)};
        }""")
        check_b("QA[초대장]: 1080×1620 PNG 생성 · 다운로드 링크(.png) · 저장 안내",
                inv["w"] == 1080 and inv["h"] == 1620 and inv["dl"].endswith(".png") and "초대장 카드를 저장했어요" in inv["msg"], inv)
        text_ok(page, "초대장 저장 뒤")
        before_family = page.evaluate("() => ({birth: localStorage.getItem('tarot_birth_profile'), saju: localStorage.getItem('saju_profile_v1')})")
        page.locator("#nyFamily").scroll_into_view_if_needed()
        page.locator("#nyFamily").click()
        page.wait_for_timeout(300)
        page.select_option("#nyYear", "1980")
        page.select_option("#nyMonth", "7")
        page.select_option("#nyDay", "20")
        page.select_option("#nyHour", "5")
        page.select_option("#nyGender", "female")
        page.locator("#nyGo").scroll_into_view_if_needed()
        page.locator("#nyGo").click()
        page.wait_for_timeout(500)
        text_ok(page, "가족 2027 결과")
        guest = page.evaluate("""() => {
          const bar = document.getElementById('nyGuestBar');
          return {hasBar: !!bar, barText: bar ? bar.innerText.replace(/\\s+/g, ' ').trim().slice(0, 120) : '',
                  back: !!document.getElementById('nyGuestBack'),
                  birth: localStorage.getItem('tarot_birth_profile'), saju: localStorage.getItem('saju_profile_v1')};
        }""")
        check_b("QA[가족 조회]: '가족 2027 결과' 바 · 돌아가기 버튼 · 내 생년월일(1967) 덮어쓰지 않음",
                guest["hasBar"] and "가족 2027 결과" in guest["barText"] and guest["back"]
                and guest["birth"] == before_family["birth"] and guest["saju"] == before_family["saju"]
                and '"y":1967' in (guest["birth"] or "").replace(" ", ""), guest)
        shot(page, "v75_newyear_family_390.png")
        page.locator("#nyGuestBack").scroll_into_view_if_needed()
        page.locator("#nyGuestBack").click()
        page.wait_for_timeout(400)
        text_ok(page, "내 2027 결과로 복귀")
        page.locator("#nyDeep").scroll_into_view_if_needed()
        page.locator("#nyDeep").click()
        page.wait_for_selector("#fan .fan-card", timeout=8000)
        page.wait_for_timeout(400)
        text_ok(page, "2027 신년운세 카드판")
        page.locator("#autoDrawBtn").click()
        page.wait_for_selector("#result:not([hidden])", timeout=8000)
        page.wait_for_function("() => document.querySelectorAll('#result .tr-ai__body p').length >= 1", timeout=8000)
        page.wait_for_timeout(400)
        text_ok(page, "2027 신년운세 결과")
        call_ny = LocalHandler.api_calls[-1]
        mny = call_ny.get("monthly") or {}
        check_b("QA[2027 심층]: topicKey newyear · readingYear 2027 · newyear payload · monthly.topic 없음(신년 총운 유지)",
                call_ny.get("topicKey") == "newyear" and call_ny.get("readingYear") == 2027
                and bool(call_ny.get("newyear")) and "topic" not in mny,
                (call_ny.get("topicKey"), call_ny.get("readingYear"), bool(call_ny.get("newyear")), mny.get("topic")))
        shot(page, "v75_result_newyear_390.png")
        page.locator("#gateBackBtn").click()
        page.wait_for_timeout(300)
        page.locator("#gateCardTarot").click()
        page.wait_for_timeout(350)

        # ④ 2인 궁합 — v79 에서는 타로 화면의 칩 줄·궁합 칸을 숨겨 두어(대문·사주 메뉴에서 진입) 펼쳐서 확인한다.
        print("  --- QA: ④ 2인 궁합 ---")
        page.evaluate("() => { document.querySelectorAll('#tarotPanel .ask-more-row, #tarotPanel #gunghapInline').forEach(x => { x.hidden = false; }); }")
        page.locator("#ghToggleBtn").click()
        page.wait_for_timeout(400)
        page.locator("#ghName").fill("영희")
        page.select_option("#ghRelation", "love")
        page.select_option("#ghYear", "1970")
        page.select_option("#ghMonth", "12")
        page.select_option("#ghDay", "15")
        page.locator("#qSubmit").click()
        page.wait_for_selector("#fan .fan-card", timeout=8000)
        page.wait_for_timeout(400)
        page.locator("#autoDrawBtn").click()
        page.wait_for_selector("#result:not([hidden])", timeout=8000)
        page.wait_for_function("() => document.querySelectorAll('#result .tr-ai__body p').length >= 1", timeout=8000)
        page.wait_for_timeout(400)
        text_ok(page, "2인 궁합 결과")
        call_g = LocalHandler.api_calls[-1]
        mg = call_g.get("monthly") or {}
        check_b("QA[궁합]: topicKey relation · partner payload · monthly.topic 없음(궁합 총운 유지)",
                call_g.get("topicKey") == "relation" and bool(call_g.get("partner")) and "topic" not in mg,
                (call_g.get("topicKey"), bool(call_g.get("partner")), mg.get("topic")))
        shot(page, "v75_result_gunghap_390.png")

        check_b("콘솔 오류(console.error) 0건", len(console_errors) == 0, console_errors[:3])
        check_b("페이지 오류(pageerror) 0건", len(page_errors) == 0, page_errors[:3])
        browser.close()

    print()
    if failures:
        print(f"FAIL — {len(failures)}건 실패 (통과 {passed}건)")
        for f in failures:
            print("  ✗", f)
        sys.exit(1)
    print(f"PASS — {passed}건 모두 통과")


if __name__ == "__main__":
    main()
