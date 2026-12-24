#!/usr/bin/env python3
"""v73 검증 — '기간 ○월 ○일~○월 ○일' 어색한 문구 제거 + 2027 신년운세 보강 시안.

실행:
    python3 test/verify_v73_period.py
    python3 test/verify_v73_period.py --shots /workspace/downloads/v73-newyear
환경변수 CHROME 에 크로미움 실행 파일 경로를 줄 수 있다.

확인 범위
  1. sw.js CACHE_NAME = 'saju-web-v77' (v75에서 갱신 · v73 기능은 아래 6~7에서 계속 검증)
  2. 월운 프롬프트 표기 — _months_pick_text · _monthly_block 이 날짜 범위 앞에 '기간 '을 붙이지 않는다
     (예: '2027년 3월(癸卯) (3/6~4/4) 등급 상', '1월(辛丑) (1월 5일~2월 3일)')
     + 프롬프트 안내 문구(V70_DATE_SEMANTICS · 날짜 읽기 등)에 '기간 ' 접두어를 따라 적지 말라는 안내
  3. 보수적 후처리 _strip_awkward_period —
     · 22707 캡처의 네 문장('8월은 기간 8월 8일~9월 7일 사이에' 등) → '기간 '만 제거
     · 문장 첫머리 '기간 8월 8일~9월 7일' · 줄표 변형(~, –, —, -) · '8월의 기간 …'
     · 일반 명사 '그 기간'·'이 기간에는'·'기간을'·'기간이'와 날짜 범위가 아닌 '기간'은 보존
     · 멱등(두 번 적용해도 동일)
  4. normalize 통합 — 본문·summary·months.summary/advice 에서 어색한 '기간 ' 제거, 일반 명사 보존
  5. 프롬프트 4종 + 시스템 프롬프트 4종에 '기간 1월 5일~2월 3일'·'기간 M월 D일' 같은 표기 예시가 없다
  6. (v73 보강 정적 확인) newyear2027.js · index.html — '2027 한 장 요약 성적표'·승부 걸 2달/몸 사릴 2달·
     귀인일·5060 현실 4대 체크·피할 함정·개운 팁·📸 저장 버튼·nyDeep 유지·저장 실패 안전 안내
  7. (브라우저 390×844, Playwright) 2027 신년운세 보강 화면 —
     · 맨 위 성적표(키워드 1~2 + 신호등 4칸 재물·건강·가족·일(문서) 🟢/🟡/🔴 + 정미년 궁합 한 줄)
     · 중간 승부 걸 2달 / 몸 사릴 2달(날짜 범위가 만세력 월운 기간과 같은지 · '기간 ' 0건) · 귀인일 2~4개
     · 아래 5060 현실 4대 체크 4항목 · 피할 함정 1개 · 개운 팁(색·방향·습관) · 12달 표는 접힘 유지
     · 📸 2027 한 장 요약 저장(1080×1620 PNG 생성 · 실패 시 안전 안내) · 🔮 12장 직접 뽑기 유지
     · 세 프로필(1967·1980·1995) 계산값 검증(신호등·날짜·귀인일 날조 없음)
     · 390px 가로 넘침 0 · 콘솔/페이지 오류 0 · 스크린샷 2장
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


# ---------------------------------------------------------------------------
# 1. sw.js 캐시 버전
# ---------------------------------------------------------------------------
sw = (ROOT / "sw.js").read_text(encoding="utf-8")
check("sw.js CACHE_NAME = 'saju-web-v77'", "const CACHE_NAME = 'saju-web-v77';" in sw, sw[:200])
check("sw.js 예전 캐시 이름(saju-web-v72·v74) 없음", "saju-web-v72" not in sw and "saju-web-v74" not in sw, "")

# ---------------------------------------------------------------------------
# 2. 월운 프롬프트 표기
# ---------------------------------------------------------------------------
TODAY = date(2026, 12, 20)
monthly = {
    "current": {
        "year": 2026, "ganzhi": "丙午", "grade": "중",
        "best": [{"month": 12, "pillar": "庚子", "periodText": "12월 7일~1월 4일", "fitLabel": "좋아요"}],
        "caution": [{"month": 12, "pillar": "庚子", "periodText": "12월 7일~1월 4일", "fitLabel": "조심하세요"}],
        "months": [{"month": 12, "pillar": "庚子", "fitLabel": "조심하세요", "periodText": "12월 7일~1월 4일"}],
    },
    "next": {
        "year": 2027, "ganzhi": "丁未", "grade": "중",
        "best": [
            {"month": 8, "pillar": "戊申", "periodText": "8월 8일~9월 7일", "fitLabel": "아주 좋아요"},
            {"month": 11, "pillar": "辛亥", "periodText": "11월 8일~12월 6일", "fitLabel": "아주 좋아요"},
        ],
        "caution": [
            {"month": 1, "pillar": "辛丑", "periodText": "1월 5일~2월 3일", "fitLabel": "조심하세요"},
            {"month": 12, "pillar": "壬子", "periodText": "12월 7일~1월 5일", "fitLabel": "조심하세요"},
        ],
        "months": [
            {"month": 1, "pillar": "辛丑", "fitLabel": "조심하세요", "periodText": "1월 5일~2월 3일"},
            {"month": 8, "pillar": "戊申", "fitLabel": "아주 좋아요", "periodText": "8월 8일~9월 7일"},
            {"month": 11, "pillar": "辛亥", "fitLabel": "아주 좋아요", "periodText": "11월 8일~12월 6일"},
            {"month": 12, "pillar": "壬子", "fitLabel": "조심하세요", "periodText": "12월 7일~1월 5일"},
        ],
    },
}

AWKWARD_IN_PROMPT_RE = re.compile(r"기간\s*\d{1,2}월\s*\d{1,2}일\s*[~–—-]")


def prompt_has_awkward_period(text: str) -> bool:
    return bool(AWKWARD_IN_PROMPT_RE.search(text))


mb = api._monthly_block(monthly, TODAY)
check("_monthly_block: 날짜 앞 '기간 ' 없음", not prompt_has_awkward_period(mb), AWKWARD_IN_PROMPT_RE.findall(mb))
check("_monthly_block: 괄호 표기로 정리", "(1월 5일~2월 3일)" in mb and "(8월 8일~9월 7일)" in mb, mb[:400])
check("_monthly_block: 안내 문구에 '날짜 범위 앞에 기간이라는 말을 붙이지 말고' 포함",
      "날짜 범위 앞에 '기간'이라는 말을 붙이지 말고" in mb, "")
check("_monthly_block: 예시 '기간 M월 D일~M월 D일' 제거", "'기간 M월 D일~M월 D일'" not in mb, "")

pick = api._months_pick_text([
    {"year": 2027, "month": 3, "pillar": "癸卯", "grade": "상", "period": "3/6~4/4"},
    {"year": 2027, "month": 1, "pillar": "壬寅", "grade": "주의", "period": "1/5~2/3"},
    {"year": 2026, "month": 12, "pillar": "庚子", "grade": "중", "period": "12/7~1/4"},
], TODAY)
check("_months_pick_text: '기간 3/6~4/4' 표기 없음", "기간 3/6" not in pick and "기간 1/5" not in pick and "기간 12/7" not in pick, pick)
check("_months_pick_text: '(3/6~4/4)' 괄호 표기", "2027년 3월(癸卯) (3/6~4/4) 등급 상" in pick
      and "2027년 1월(壬寅) (1/5~2/3) 등급 주의" in pick, pick)
check("_months_pick_text: '날짜 읽기' 안내 + '기간' 접두어 금지 문구",
      "날짜 읽기" in pick and "위 '(1/5~2/3)' 표기는 시작일~끝일입니다" in pick
      and "날짜 앞에 '기간'이라는 말을 붙이지 말고" in pick, pick[:300])

# ---------------------------------------------------------------------------
# 3. 프롬프트 4종 — 표기 예시·출력 지침
# ---------------------------------------------------------------------------
check("V70_DATE_SEMANTICS: '기간 1월 5일~2월 3일' 예시 제거",
      "'기간 1월 5일~2월 3일'" not in api.V70_DATE_SEMANTICS and "'1월 5일~2월 3일'·'1/5~2/3'" in api.V70_DATE_SEMANTICS,
      api.V70_DATE_SEMANTICS)
check("V70_DATE_SEMANTICS: 날짜 앞 '기간' 금지 안내",
      "앞에 '기간'이라는 말을 붙이지 말고" in api.V70_DATE_SEMANTICS, api.V70_DATE_SEMANTICS)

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
tarot_payload = {
    "mode": "tarot", "question": "전세 만기가 다가오는데 지금 옮기는 게 나을까요?",
    "topic": "contract", "topicKey": "contract", "topicLabel": "계약·문서·이사", "modeLabel": "물음",
    "readingYear": 2026, "birth": birth, "saju": saju, "today": today, "cards": cards, "monthly": monthly,
}
saju_payload = {
    "mode": "saju", "name": "나무", "gender": "male", "calendar": "solar", "readingYear": 2026,
    "birth": birth, "saju": saju, "today": today,
    "seun": {"year": 2026, "pillar": "丙午", "stemTenGod": "편관", "branchTenGod": "편인", "age": 59, "grade": "중", "relations": []},
    "months": [
        {"year": 2026, "month": 12, "pillar": "庚子", "stemTenGod": "겁재", "branchTenGod": "식신", "relations": [], "grade": "주의", "period": "12/7~1/4"},
        {"year": 2027, "month": 3, "pillar": "癸卯", "stemTenGod": "식신", "branchTenGod": "편재", "relations": [], "grade": "상", "period": "3/6~4/4"},
    ],
}
today_payload = {"mode": "today", "name": "나무", "gender": "male", "birth": birth, "saju": saju, "today": today}
gunghap_payload = {
    "mode": "gunghap", "relation": "love", "relationLabel": "연인·부부", "thisYear": 2026, "readingYear": 2027, "today": today,
    "people": [
        {"role": "A", "name": "나무", "gender": "male", "zodiac": "양", "birth": birth, "saju": saju,
         "seun": {"year": 2026, "pillar": "丙午", "stemTenGod": "편재", "branchTenGod": "정재", "relations": []}},
        {"role": "B", "name": "겨울님", "gender": "female", "zodiac": "개",
         "birth": {"solar": {"year": 1970, "month": 12, "day": 15}, "lunar": {"year": 1970, "month": 11, "day": 17}, "hour": 10, "hasTime": True},
         "saju": {**saju, "strength": {**saju["strength"], "season": "겨울"}},
         "seun": {"year": 2026, "pillar": "丙午", "stemTenGod": "정인", "branchTenGod": "편인", "relations": []}},
    ],
    "gunghap": {
        "score": 68, "band": "fair",
        "stem": {"pairs": [], "hapElement": None, "viewOfB": "식신", "viewOfA": "정재", "flowAB": "give", "flowBA": "receive", "spouseA": True, "spouseB": False},
        "branches": {"day": ["巳申 반합(수)"], "sameDay": False, "rhythm": [], "year": [], "time": []},
        "triad": [], "fill": {"aToB": {"items": [], "sum": 0}, "bToA": {"items": [], "sum": 0}},
        "gisin": {"bForA": [], "aForB": []}, "cheoneul": {}, "charm": {},
        "year": {"year": 2026, "aToB": [], "bToA": []},
    },
}

prompts = {
    "build_tarot_prompt": api.build_tarot_prompt(tarot_payload),
    "build_prompt": api.build_prompt(saju_payload),
    "build_today_prompt": api.build_today_prompt(today_payload),
    "build_gunghap_prompt": api.build_gunghap_prompt(gunghap_payload),
    "SYSTEM_PROMPT": api.SYSTEM_PROMPT,
    "TAROT_SYSTEM_PROMPT": api.TAROT_SYSTEM_PROMPT,
    "TODAY_SYSTEM_PROMPT": api.TODAY_SYSTEM_PROMPT,
    "GUNGHAP_SYSTEM_PROMPT": api.GUNGHAP_SYSTEM_PROMPT,
}
for label, text in prompts.items():
    check(f"{label}: '기간 ○월 ○일~' 표기 예시 없음", not prompt_has_awkward_period(text), AWKWARD_IN_PROMPT_RE.findall(text))
    check(f"{label}: '기간 1/5~2/3'·'기간 3/6~4/4' 표기 없음",
          "기간 1/5" not in text and "기간 3/6" not in text and "기간 12/7" not in text, "")
check("build_tarot_prompt: '(1월 5일~2월 3일)' 괄호 표기", "(1월 5일~2월 3일)" in prompts["build_tarot_prompt"], "")
check("build_prompt: '(3/6~4/4)' 괄호 표기", "2027년 3월(癸卯) (3/6~4/4) 등급 상" in prompts["build_prompt"], "")

# ---------------------------------------------------------------------------
# 4. 보수적 후처리 _strip_awkward_period — 22707 캡처 네 문장 포함
# ---------------------------------------------------------------------------
S = api._strip_awkward_period
capture_cases = [
    ("8월은 기간 8월 8일~9월 7일 사이에 배움과 도움을 받는 자리라 부탁과 알아보기 좋은 때이고",
     "8월은 8월 8일~9월 7일 사이에 배움과 도움을 받는 자리라 부탁과 알아보기 좋은 때이고"),
    ("11월은 기간 11월 8일~12월 6일 사이에 내 힘이 살아나는 자리라", "11월은 11월 8일~12월 6일 사이에 내 힘이 살아나는 자리라"),
    ("1월은 기간 1월 5일~2월 3일 사이에 기운이 무거운 자리라", "1월은 1월 5일~2월 3일 사이에 기운이 무거운 자리라"),
    ("12월은 기간 12월 7일~1월 5일 사이에 말이 앞서기 쉬운 자리라", "12월은 12월 7일~1월 5일 사이에 말이 앞서기 쉬운 자리라"),
]
for src, want in capture_cases:
    got = S(src)
    check(f"_strip_awkward_period: 캡처 문장「{src[:18]}…」", got == want, got)

extra_cases = [
    ("기간 8월 8일~9월 7일 사이에 쉬세요.", "8월 8일~9월 7일 사이에 쉬세요."),
    ("다만 기간 11월 8일~12월 6일은 지나세요.", "다만 11월 8일~12월 6일은 지나세요."),
    ("8월은 기간 8월 8일–9월 7일 사이에", "8월은 8월 8일–9월 7일 사이에"),
    ("8월은 기간 8월 8일—9월 7일 사이에", "8월은 8월 8일—9월 7일 사이에"),
    ("8월은 기간 8월 8일-9월 7일 사이에", "8월은 8월 8일-9월 7일 사이에"),
    ("8월의 기간 8월 8일~9월 7일은", "8월의 8월 8일~9월 7일은"),
    ("2027년 1월(辛丑) 기간 1월 5일~2월 3일에는 큰 지출을 피하세요.",
     "2027년 1월(辛丑) 1월 5일~2월 3일에는 큰 지출을 피하세요."),
]
for src, want in extra_cases:
    got = S(src)
    check(f"_strip_awkward_period: 변형「{src[:22]}…」", got == want, got)

untouched = [
    "그 기간 동안에는 큰 결정을 미루세요.",
    "이 기간에는 큰 지출을 피하세요.",
    "기간을 정해 두고 다시 보세요.",
    "2027-01-05는 이 기간이 시작되는 날이며 그 기간은 2027-01-05부터 시작합니다.",
    "이 기간이 지나간 뒤는 2027-02-03 다음 날부터입니다.",
    "8월은 8월 8일~9월 7일 사이에 좋아요.",
    "그 기간 8월 8일~9월 7일 사이에는 쉬세요.",
    "이 기간 8월 8일~9월 7일에는 쉬세요.",
    "2027년 1월(辛丑) 기간은 1월 5일~2월 3일입니다.",
]
for src in untouched:
    got = S(src)
    check(f"_strip_awkward_period: 일반 문장 비훼손「{src[:24]}…」", got == src, got)

check("_strip_awkward_period: 멱등(두 번 적용해도 동일)",
      S(S("8월은 기간 8월 8일~9월 7일 사이에 쉬세요.")) == S("8월은 기간 8월 8일~9월 7일 사이에 쉬세요."), "")
check("_strip_awkward_period: 빈 문자열·None 안전", S("") == "" and S(None) == "", "")

# ---------------------------------------------------------------------------
# 5. normalize 통합 — 본문·summary·months.summary/advice
# ---------------------------------------------------------------------------
data = {
    "sections": [
        {"key": "mirror", "title": "타로 풀이",
         "body": "8월은 기간 8월 8일~9월 7일 사이에 배움과 도움을 받는 자리입니다. 그 기간 동안에는 서류를 챙기세요.",
         "summary": "11월은 기간 11월 8일~12월 6일 사이에 힘이 살아납니다."},
        {"key": "weather", "title": "사주 풀이",
         "body": "1월은 기간 1월 5일~2월 3일 사이에 기운이 무거워 큰 결정은 하루 두고 보세요. 이 기간에는 무리하지 마세요."},
        {"key": "step", "title": "타로·사주 통합 풀이",
         "body": "12월은 기간 12월 7일~1월 5일 사이에 말이 앞서기 쉬우니 천천히 말하세요."},
    ],
    "months": [
        {"month": 8, "grade": "상", "summary": "8월은 기간 8월 8일~9월 7일 사이에 도움을 받아요.",
         "advice": "기간 8월 8일~9월 7일 사이에는 부탁과 상담을 잡아 보세요."},
    ],
}
secs, months = api.normalize(data, api.TAROT_SECTION_KEYS, {"today": {"dateText": "2026년 12월 20일"}})
by_key = {s["key"]: s for s in secs}
body_mirror = by_key["mirror"]["body"]
check("normalize: 본문 '8월은 기간 8월 8일~9월 7일' → '8월은 8월 8일~9월 7일'",
      "8월은 8월 8일~9월 7일 사이에" in body_mirror and "기간 8월" not in body_mirror, body_mirror)
check("normalize: 본문 일반 명사 '그 기간 동안'은 유지",
      "그 기간 동안에는 서류를 챙기세요." in body_mirror, body_mirror)
check("normalize: summary '기간 11월 8일~12월 6일' 제거",
      by_key["mirror"].get("summary") == "11월은 11월 8일~12월 6일 사이에 힘이 살아납니다.",
      by_key["mirror"].get("summary"))
check("normalize: weather 본문 '1월은 1월 5일~2월 3일 사이에' + '이 기간에는' 보존",
      "1월은 1월 5일~2월 3일 사이에 기운이 무거워" in by_key["weather"]["body"]
      and "이 기간에는 무리하지 마세요." in by_key["weather"]["body"], by_key["weather"]["body"])
check("normalize: step 본문 '12월은 12월 7일~1월 5일 사이에'",
      "12월은 12월 7일~1월 5일 사이에 말이 앞서기 쉬우니" in by_key["step"]["body"], by_key["step"]["body"])
check("normalize: months.summary '8월은 8월 8일~9월 7일 사이에'",
      months and months[0]["summary"] == "8월은 8월 8일~9월 7일 사이에 도움을 받아요.", months[:1])
check("normalize: months.advice '8월 8일~9월 7일 사이에는'",
      months and months[0]["advice"] == "8월 8일~9월 7일 사이에는 부탁과 상담을 잡아 보세요.", months[:1])
for sec in secs:
    check(f"normalize: {sec['key']} 본문에 '기간 ○월 ○일~' 패턴 없음",
          not prompt_has_awkward_period(sec["body"]), AWKWARD_IN_PROMPT_RE.findall(sec["body"]))

# ---------------------------------------------------------------------------
# 6. v73 보강 정적 확인 — newyear2027.js · index.html · sw.js
# ---------------------------------------------------------------------------
ny_js = (ROOT / "newyear2027.js").read_text(encoding="utf-8")
idx_html = (ROOT / "index.html").read_text(encoding="utf-8")
check("sw.js CACHE_NAME = 'saju-web-v77' 유지(보강 후에도)", "const CACHE_NAME = 'saju-web-v77';" in sw, "")
for needle in [
    "2027 한 장 요약 성적표", "승부 걸 2달", "몸 사릴 2달", "2027 귀인일", "5060 현실 4대 체크",
    "2027 피할 함정 1개", "개운 팁", "📸 초대장형 2027 한 장 카드 저장", "🔮 타로로 2027년 심층 풀이 보기",
    "내 사주 × 2027 정미년(丁未) 궁합", "일(문서)", "가족·관계", "새 일·이사",
]:
    check(f"newyear2027.js: 「{needle}」 문구 있음", needle in ny_js, "")
check("newyear2027.js: 신호등 4칸(재물·건강·가족·일(문서)) 계산 함수 scorecardOf 있음",
      "function scorecardOf" in ny_js and "key: '재물'" in ny_js and "key: '건강'" in ny_js
      and "key: '가족'" in ny_js and "key: '일(문서)'" in ny_js, "")
check("newyear2027.js: 귀인일·2달·4대 체크 계산 함수 있음",
      "function guiinOf" in ny_js and "function twoMonthsOf" in ny_js
      and "function checksOf" in ny_js and "function trapTipOf" in ny_js, "")
check("newyear2027.js: 신호등 아이콘 🟢🟡🔴", all(x in ny_js for x in ["🟢", "🟡", "🔴"]), "")
check("newyear2027.js: 초대장 저장 버튼 id nyInviteSave · 심층 버튼 id nyDeep",
      'id="nyInviteSave"' in ny_js and 'id="nyDeep"' in ny_js, "")
check("newyear2027.js: 12달 표는 접힘(details ny-fold) 유지", 'class="ny-fold"' in ny_js and "monthsGridHTML(model.months)" in ny_js, "")
check("index.html: 초대장 카드 캔버스 저장 헬퍼(makeNyInviteImage · nySaveInviteImage) 있음",
      "function makeNyInviteImage" in idx_html and "function nySaveInviteImage" in idx_html, "")
check("index.html: nyInviteSave 클릭 연결", 'el("nyInviteSave")' in idx_html and "nySaveInviteImage" in idx_html, "")
check("index.html: 저장 캔버스 1080×1620 · 실패 안전 안내",
      "var W = 1080, H = 1620;" in idx_html and "지금 화면에서는 이미지를 만들지 못했어요" in idx_html, "")
check("index.html: 저장 실패 catch 안전 안내", idx_html.count("지금 화면에서는 이미지를 만들지 못했어요") >= 2, "")

# ---------------------------------------------------------------------------
# 7. 브라우저 UI (390×844) — 2027 신년운세 보강 화면 · 저장 버튼 · 12장 뽑기 유지
# ---------------------------------------------------------------------------
try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover
    print("playwright 가 필요합니다:  pip install playwright")
    sys.exit(1)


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
        self.send_error(404)

    def log_message(self, *args):
        pass


def _run_ui(shots: str) -> None:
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
                 "/workspace/work/chrome/chrome-linux64/chrome"):
        if cand and os.path.exists(cand):
            chrome = cand
            break

    console_errors: list = []
    page_errors: list = []

    def check_b(name, ok, detail=""):
        check(name, ok, detail)
        print(f"  {'✓' if ok else '✗'} {name}" + ("" if ok else f" — {detail}"))

    def clip_of(page, sel_start, sel_end, pad=12):
        return page.evaluate("""([s, e, pad]) => {
            const a = document.querySelector(s), b = document.querySelector(e);
            if (!a || !b) return null;
            const ra = a.getBoundingClientRect(), rb = b.getBoundingClientRect();
            const sy = window.pageYOffset || document.documentElement.scrollTop;
            const sx = window.pageXOffset || document.documentElement.scrollLeft;
            const left = Math.min(ra.left, rb.left), right = Math.max(ra.right, rb.right);
            const top = Math.min(ra.top, rb.top), bottom = Math.max(ra.bottom, rb.bottom);
            return { x: Math.max(0, sx + left - pad), y: Math.max(0, sy + top - pad),
                     width: Math.min(390, right - left + pad * 2), height: bottom - top + pad * 2 };
        }""", [sel_start, sel_end, pad])

    with sync_playwright() as pw:
        launch_kw = {"args": ["--no-sandbox", "--disable-gpu", "--hide-scrollbars"]}
        if chrome:
            launch_kw["executable_path"] = chrome
        browser = pw.chromium.launch(**launch_kw)
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, locale="ko-KR")
        ctx.add_init_script("""(() => {
            try {
                localStorage.setItem('tarot_birth_profile', JSON.stringify({y:1967,m:3,d:8,h:-1,cal:'solar',g:'male'}));
            } catch (e) {}
        })();""")
        page = ctx.new_page()
        page.on("console", lambda m: console_errors.append(m.text[:300]) if m.type == "error" else None)
        page.on("pageerror", lambda e: page_errors.append(str(e)[:300]))

        page.goto(base + "/index.html", wait_until="load")
        page.wait_for_timeout(400)
        page.locator("#nyHomeBanner").click()
        page.wait_for_selector("#nyInviteSave", timeout=8000)
        page.wait_for_timeout(300)

        # --- 1) 맨 위: 2027 한 장 요약 성적표 ---
        top = page.evaluate("""() => {
            const out = document.getElementById('nyOut');
            const rep = document.getElementById('nyReport');
            if (!out || !rep) return null;
            const sigs = [...rep.querySelectorAll('.ny-sig')].map(e => ({
                domain: e.dataset.domain, signal: e.dataset.signal, text: e.innerText.replace(/\\s+/g, ' ').trim(),
                ico: (e.querySelector('.ny-sig__ico') || {}).textContent || '',
            }));
            const chips = [...rep.querySelectorAll('.ny-fit__chip')].map(e => e.textContent.trim());
            const sigRects = [...rep.querySelectorAll('.ny-sig')].map(e => { const r = e.getBoundingClientRect(); return {w: Math.round(r.width), h: Math.round(r.height), right: Math.round(r.right)}; });
            return {
                reportVisible: rep.offsetParent !== null && rep.getBoundingClientRect().height > 150,
                title: (rep.querySelector('.ny-report__t') || {}).textContent || '',
                kws: [...rep.querySelectorAll('.ny-report__kw .ny-kw')].map(e => e.textContent.trim()),
                sigs: sigs, chips: chips,
                fitTitle: (rep.querySelector('.ny-fit__t') || {}).textContent || '',
                line1: (rep.querySelector('.ny-fit__line') || {}).textContent || '',
                line2: (rep.querySelector('.ny-fit__why') || {}).textContent || '',
                sigRects: sigRects,
                sw: Math.max(document.documentElement.scrollWidth, document.body.scrollWidth),
            };
        }""")
        check_b("맨 위 '2027 한 장 요약 성적표' 보임", top and top["reportVisible"] and "2027 한 장 요약 성적표" in top["title"], str(top)[:120])
        check_b("성적표 키워드 1~2개", top and 1 <= len(top["kws"]) <= 2, str(top and top["kws"]))
        check_b("신호등 4칸 = 재물·건강·가족·일(문서)",
                top and [s["domain"] for s in top["sigs"]] == ["money", "health", "family", "work"]
                and "재물" in top["sigs"][0]["text"] and "건강" in top["sigs"][1]["text"]
                and "가족" in top["sigs"][2]["text"] and "일(문서)" in top["sigs"][3]["text"],
                str(top and [s["text"][:20] for s in top["sigs"]]))
        check_b("신호등 아이콘 🟢/🟡/🔴 + 색 신호 일치",
                top and all(s["ico"].strip() in ("🟢", "🟡", "🔴") and s["signal"] in ("green", "yellow", "red")
                           and {"🟢": "green", "🟡": "yellow", "🔴": "red"}[s["ico"].strip()] == s["signal"] for s in top["sigs"]),
                str(top and [(s["ico"], s["signal"]) for s in top["sigs"]]))
        check_b("신호등 각 칸에 1줄 행동 코멘트", top and all(len(s["text"].split(" ", 2)[-1]) >= 10 for s in top["sigs"])
                and any("확인" in s["text"] or "챙기" in s["text"] or "보세요" in s["text"] or "미루" in s["text"] for s in top["sigs"]),
                str(top and [s["text"] for s in top["sigs"]]))
        check_b("내 사주 × 2027 정미년(丁未) 궁합 한 줄 — 칩에 일간·십성·관계 계산값",
                top and top["fitTitle"] == "내 사주 × 2027 정미년(丁未) 궁합"
                and any("일간 辛(금)" in c for c in top["chips"]) and any("丁 편관" in c for c in top["chips"])
                and any("未 편인" in c for c in top["chips"]) and any("본명년" in c for c in top["chips"]),
                str(top and top["chips"]))
        check_b("궁합 이유 1~2줄 — 용신/기신 쉬운 설명 + 실제 합 관계",
                top and "편관" in top["line1"] and "편인" in top["line1"]
                and ("흙(토)" in top["line2"] or "불(화)" in top["line2"]) and ("반합" in top["line2"] or "본명년" in top["line2"]),
                str(top and (top["line1"], top["line2"]))[:200])
        check_b("390px 가로 넘침 0 (성적표 구간)", top and top["sw"] <= 390 and all(r["right"] <= 390 for r in top["sigRects"]),
                str(top and (top["sw"], top["sigRects"])))

        # v74 — 승부 걸 2달·몸 사릴 2달·귀인일·4대 체크는 접힘(#nyMore) 안으로 내려갔다: 펼쳐서 확인한다
        page.evaluate("() => { const f = document.getElementById('nyMore'); if (f) f.open = true; }")
        page.wait_for_timeout(150)

        # --- 2) 중간: 승부 걸 2달 / 몸 사릴 2달 + 귀인일 ---
        moves = page.evaluate("""() => {
            const sec = document.getElementById('nyMoves'), gu = document.getElementById('nyGuiin');
            if (!sec || !gu) return null;
            const win = [...sec.querySelectorAll('.ny-move--win .ny-mo')].map(e => e.innerText.replace(/\\s+/g, ' ').trim());
            const rest = [...sec.querySelectorAll('.ny-move--rest .ny-mo')].map(e => e.innerText.replace(/\\s+/g, ' ').trim());
            const ranges = [...sec.querySelectorAll('.ny-mo__range')].map(e => e.textContent.trim());
            const heads = [...sec.querySelectorAll('.ny-move__h')].map(e => e.textContent.replace(/\\s+/g, ' ').trim());
            const gd = [...gu.querySelectorAll('.ny-guiin li')].map(e => e.innerText.replace(/\\s+/g, ' ').trim());
            const raw = NewYear2027Raw({y:1967, m:3, d:8, h:-1, cal:'solar', g:'male'});
            const m = NY2027.build(raw);
            const by = {}; m.months.forEach(r => { by[r.month] = r; });
            const fmt = (r) => r && r.period ? (r.period.from.month + '월 ' + r.period.from.day + '일~' + r.period.to.month + '월 ' + r.period.to.day + '일') : '';
            return {
                winVisible: sec.checkVisibility ? sec.checkVisibility() : sec.offsetParent !== null,
                guVisible: gu.checkVisibility ? gu.checkVisibility() : gu.offsetParent !== null,
                win: win, rest: rest, ranges: ranges, heads: heads, gd: gd,
                expectWin: m.twoMonths.win.map(x => fmt(by[x.month])),
                expectRest: m.twoMonths.rest.map(x => fmt(by[x.month])),
                goodTexts: m.goodDays.map(d => d.text),
                winMonths: m.best.map(b => b.month), restMonths: m.caution.map(c => c.month),
                guCount: (m.guiinDays || []).length,
                text: sec.innerText + '\\n' + gu.innerText,
                sw: Math.max(document.documentElement.scrollWidth, document.body.scrollWidth),
            };
        }""")
        check_b("'승부 걸 2달' · '몸 사릴 2달' 보임 · 각 2달씩",
                moves and moves["winVisible"] and moves["guVisible"] and len(moves["win"]) == 2 and len(moves["rest"]) == 2
                and any("승부 걸 2달" in h for h in moves["heads"]) and any("몸 사릴 2달" in h for h in moves["heads"]),
                str(moves and (moves["heads"], len(moves["win"]), len(moves["rest"]))))
        check_b("2달 날짜 범위 = 만세력 월운 기간(8월 8일~9월 7일 등) — 날조 0",
                moves and moves["ranges"] == moves["expectWin"] + moves["expectRest"]
                and all(re.fullmatch(r"\d{1,2}월 \d{1,2}일~\d{1,2}월 \d{1,2}일", r) for r in moves["ranges"]),
                str(moves and (moves["ranges"], moves["expectWin"], moves["expectRest"])))
        check_b("2달 카드에 쉬운 이유·행동 1줄씩", moves and all("→" in x and len(x) >= 20 for x in moves["win"] + moves["rest"]),
                str(moves and (moves["win"] + moves["rest"])[:2]))
        check_b("귀인일 2~4개 노출 · 계산된 goodDays 날짜만",
                moves and 2 <= len(moves["gd"]) <= 4 and len(moves["gd"]) == moves["guCount"]
                and all(any(day in g for day in moves["goodTexts"]) for g in moves["gd"])
                and all("귀인일" in g or "문창일" in g for g in moves["gd"]),
                str(moves and (moves["gd"], moves["guCount"])))
        check_b("'기간 ' 이중 표기 0건 (2달·귀인일 구간)", moves is not None and "기간 " not in moves["text"]
                and not re.search(r"기간\s*\d{1,2}월", moves["text"]), str(moves and moves["text"][:120]))
        check_b("390px 가로 넘침 0 (2달·귀인일 구간)", moves and moves["sw"] <= 390, str(moves and moves["sw"]))

        # --- 3) 아래: 5060 현실 4대 체크 + 피할 함정·개운 팁 ---
        checks = page.evaluate("""() => {
            const sec = document.getElementById('nyChecks');
            const trapEl = document.getElementById('nyTrap');
            if (!sec) return null;
            const lis = [...sec.querySelectorAll('.ny-checks li')].map(e => e.innerText.replace(/\\s+/g, ' ').trim());
            return {
                visible: sec.checkVisibility ? sec.checkVisibility() : sec.offsetParent !== null,
                head: (sec.querySelector('.ny-sec__t') || {}).textContent || '',
                lis: lis,
                trapFrontK: trapEl ? [...trapEl.querySelectorAll('.ny-trap__k')].map(e => e.textContent.trim()) : [],
                trapFrontT: trapEl ? [...trapEl.querySelectorAll('.ny-trap__t')].map(e => e.textContent.trim()) : [],
                trapK: [...sec.querySelectorAll('.ny-trap__k')].map(e => e.textContent.trim()),
                trapT: [...sec.querySelectorAll('.ny-trap__t')].map(e => e.textContent.trim()),
            };
        }""")
        check_b("'5060 현실 4대 체크' 보임 · 4항목(돈·문서/건강/가족·관계/새 일·이사)",
                bool(checks) and checks["visible"] and "5060 현실 4대 체크" in checks["head"] and len(checks["lis"]) == 4
                and all(k in checks["lis"][i] for i, k in enumerate(["돈·문서", "건강", "가족·관계", "새 일·이사"])),
                str(checks and checks["lis"])[:200])
        check_b("4대 체크 각 항목 1~2줄 행동 중심", checks and all(len(x) >= 30 for x in checks["lis"]),
                str(checks and [len(x) for x in checks["lis"]]))
        check_b("2027 피할 함정 1개(무료 전면 #nyTrap) + 개운 팁(용신 기반 색·방향·습관)",
                checks and any("2027 피할 함정 1개" in k for k in checks["trapFrontK"]) and len(checks["trapFrontT"]) == 1
                and any("개운 팁" in k and "용신" in k for k in checks["trapK"])
                and len(checks["trapT"]) == 1
                and all(x in checks["trapT"][0] for x in ["색은", "방향은", "습관은"])
                and ("금" in checks["trapT"][0] or "흰색" in checks["trapT"][0]),
                str(checks and (checks["trapFrontK"], checks["trapK"], checks["trapT"]))[:260])

        # --- 4) 저장 · 심층 버튼 + 12달 접힘 ---
        page.evaluate("() => { const f = document.getElementById('nyMore'); if (f) f.open = false; }")
        page.wait_for_timeout(100)
        btns = page.evaluate("""() => {
            const save = document.getElementById('nyInviteSave'), deep = document.getElementById('nyDeep');
            const fold = document.getElementById('nyMore');
            const out = document.getElementById('nyOut');
            const vis = (e) => !!(e && (e.checkVisibility ? e.checkVisibility() : e.offsetParent !== null) && e.getBoundingClientRect().width > 60);
            return {
                saveText: save ? save.textContent.trim() : '', saveVisible: vis(save),
                deepText: deep ? deep.textContent.trim() : '', deepVisible: vis(deep),
                foldExists: !!fold, foldOpen: !!(fold && fold.open),
                foldSummary: fold ? fold.querySelector('summary').textContent.trim() : '',
                monthCells: fold ? fold.querySelectorAll('.ny-m').length : 0,
                outText: out ? out.innerText : '',
                outHtml: out ? out.innerHTML : '',
            };
        }""")
        check_b("저장 버튼 「📸 초대장형 2027 한 장 카드 저장」 보임", btns["saveVisible"] and btns["saveText"] == "📸 초대장형 2027 한 장 카드 저장", btns["saveText"])
        check_b("심층 버튼 「🔮 타로로 2027년 심층 풀이 보기」 보임", btns["deepVisible"] and btns["deepText"] == "🔮 타로로 2027년 심층 풀이 보기", btns["deepText"])
        check_b("12달 전체 표는 접힘(details 닫힘)으로 유지 · 12칸", btns["foldExists"] and not btns["foldOpen"] and btns["monthCells"] == 12,
                f"fold={btns['foldExists']} open={btns['foldOpen']} cells={btns['monthCells']}")
        check_b("nyOut 전체에 '기간 ○월 ○일' 이중 표기 0건", "기간 " not in btns["outText"] and not re.search(r"기간\s*\d{1,2}월", btns["outText"]),
                str(re.findall(r".{0,8}기간.{0,12}", btns["outText"]))[:160])

        # --- 5) 스크린샷 2장 (390px) ---
        if shots:
            page.evaluate("window.scrollTo(0, 0)")
            page.wait_for_timeout(120)
            top_clip = clip_of(page, "#nyOut .ny-hero", "#nyReport")
            page.screenshot(path=os.path.join(shots, "v73_newyear_top_390.png"), full_page=True, clip=top_clip)
            page.wait_for_timeout(80)
            mid_clip = clip_of(page, "#nyPick", "#nyCut")
            page.screenshot(path=os.path.join(shots, "v73_newyear_mid_390.png"), full_page=True, clip=mid_clip)
            print(f"  (스크린샷 저장: {shots}/v73_newyear_top_390.png · v73_newyear_mid_390.png)")

        # --- 6) 📸 저장 버튼 — 1080×1620 PNG 생성 + 실패 시 안전 안내 ---
        page.locator("#nyInviteSave").scroll_into_view_if_needed()
        page.locator("#nyInviteSave").click()
        page.wait_for_function("() => { const m = document.getElementById('nyInviteMsg'); return m && !m.hidden && (m.querySelector('img') || m.querySelector('.am-warn')); }", timeout=8000)
        page.wait_for_timeout(300)
        save_ok = page.evaluate("""() => {
            const m = document.getElementById('nyInviteMsg');
            const img = m.querySelector('img');
            const a = m.querySelector('a.vmsg__link');
            const box = m.getBoundingClientRect();
            return {
                hasImg: !!img, nw: img ? img.naturalWidth : 0, nh: img ? img.naturalHeight : 0,
                complete: img ? img.complete : false, hasLink: !!a,
                download: a ? a.getAttribute('download') : '',
                text: m.innerText.slice(0, 120),
                right: Math.round(box.right), sw: Math.max(document.documentElement.scrollWidth, document.body.scrollWidth),
            };
        }""")
        check_b("「📸 초대장형 2027 한 장 카드 저장」 누르면 1080×1620 이미지 생성",
                save_ok["hasImg"] and save_ok["nw"] == 1080 and save_ok["nh"] == 1620 and save_ok["complete"] and save_ok["hasLink"],
                str(save_ok))
        check_b("저장 결과 안내 + 다운로드 링크(.png) · 390px 넘침 0",
                "저장" in save_ok["text"] and save_ok["download"].endswith(".png") and save_ok["sw"] <= 390 and save_ok["right"] <= 390,
                str(save_ok))

        # 실패 안전 안내 — toDataURL/toBlob 이 막힌 상황을 흉내 낸다
        page.evaluate("""() => {
            window.__origToDataURL = HTMLCanvasElement.prototype.toDataURL;
            window.__origToBlob = HTMLCanvasElement.prototype.toBlob;
            HTMLCanvasElement.prototype.toDataURL = function(){ throw new Error('blocked'); };
            HTMLCanvasElement.prototype.toBlob = null;
        }""")
        page.locator("#nyInviteSave").click()
        page.wait_for_function("() => { const m = document.getElementById('nyInviteMsg'); return m && !!m.querySelector('.am-warn'); }", timeout=8000)
        fail_msg = page.locator("#nyInviteMsg").inner_text()
        check_b("저장 실패 시 안전 안내(멈추지 않고 안내 문구)", "이미지를 만들지 못했어요" in fail_msg and "다시 시도" in fail_msg, fail_msg[:120])
        page.evaluate("""() => {
            HTMLCanvasElement.prototype.toDataURL = window.__origToDataURL;
            HTMLCanvasElement.prototype.toBlob = window.__origToBlob;
        }""")

        # --- 7) 세 프로필 계산값 검증 (신호등·2달·귀인일 — 날조 0) ---
        multi = page.evaluate("""() => {
            const profs = [
                {y:1967, m:3, d:8, h:-1, cal:'solar', g:'male'},
                {y:1980, m:7, d:20, h:9, cal:'solar', g:'female'},
                {y:1995, m:11, d:2, h:-1, cal:'solar', g:''},
            ];
            const out = [];
            for (const p of profs) {
                const raw = NewYear2027Raw(p);
                const m = NY2027.build(raw);
                const html = NY2027.panelHTML(m);
                const r = m.report;
                const by = {}; m.months.forEach(x => { by[x.month] = x; });
                const fmt = (row) => row.period ? (row.period.from.month + '월 ' + row.period.from.day + '일~' + row.period.to.month + '월 ' + row.period.to.day + '일') : '';
                out.push({
                    p: p.y,
                    nSig: r.items.length,
                    iconsOk: r.items.every(it => ({green:'🟢', yellow:'🟡', red:'🔴'}[it.signal] === it.icon)),
                    keys: r.items.map(it => it.key),
                    commentOk: r.items.every(it => it.comment && it.comment.length >= 10),
                    winOk: m.twoMonths.win.length === 2 && m.twoMonths.win.every(x => x.range === fmt(by[x.month]) && x.range && x.range.indexOf('기간') < 0),
                    restOk: m.twoMonths.rest.length === 2 && m.twoMonths.rest.every(x => x.range === fmt(by[x.month]) && x.range.indexOf('기간') < 0),
                    guiinCount: m.guiinDays.length,
                    guiinOk: m.guiinDays.length <= 4 && m.guiinDays.every(d => m.goodDays.some(g => g.text === d.text)),
                    noGigan: html.indexOf('기간 ') < 0 && !/기간\\s*\\d{1,2}월/.test(html),
                    checks4: m.checks4.length === 4,
                    checksKeys: m.checks4.map(x => x.k).join(','),
                    trap: !!(m.trapTip && m.trapTip.trap && m.trapTip.tip && m.trapTip.tip.color && m.trapTip.tip.dir && m.trapTip.tip.habit),
                    fitOk: !!(r.fit.line1 && r.fit.line2 && r.fit.chips.length >= 3),
                });
            }
            return out;
        }""")
        for row in multi:
            tag = f"프로필 {row['p']}"
            check_b(f"{tag}: 신호등 4칸 · 아이콘/신호 일치 · 코멘트 있음",
                    row["nSig"] == 4 and row["iconsOk"] and row["commentOk"]
                    and row["keys"] == ["재물", "건강", "가족", "일(문서)"], str(row)[:160])
            check_b(f"{tag}: 2달 날짜 = 월운 기간 · 기간 접두어 0", row["winOk"] and row["restOk"] and row["noGigan"], str(row)[:160])
            check_b(f"{tag}: 귀인일 0~4개 · goodDays 밖 날짜 없음", row["guiinOk"], str(row["guiinCount"]))
            check_b(f"{tag}: 4대 체크 4항목 · 함정/팁 · 궁합 한 줄", row["checks4"] and row["checksKeys"] == "돈·문서,건강,가족·관계,새 일·이사"
                    and row["trap"] and row["fitOk"], str(row)[:200])

        # --- 8) 🔮 12장 직접 뽑기 유지 (nyDeep → 카드판 12장에서 멈춤) ---
        page.evaluate("window.scrollTo(0, 0)")
        page.locator("#nyDeep").scroll_into_view_if_needed()
        page.locator("#nyDeep").click()
        page.wait_for_selector("#fan .fan-card", timeout=8000)
        page.wait_for_timeout(600)
        draw_state = page.evaluate("""() => {
            const cards = [...document.querySelectorAll('#fan .fan-card')];
            const rows = {};
            cards.forEach(c => { const r = c.getBoundingClientRect(); rows[Math.round(r.y)] = (rows[Math.round(r.y)] || 0) + 1; });
            return {
                viewVisible: !document.getElementById('viewRead').hidden,
                spreadVisible: !document.getElementById('spreadArea').hidden,
                resultHidden: document.getElementById('result').hidden,
                n: cards.length, perRow: Object.values(rows),
                guide: document.getElementById('pickGuide').innerText,
                auto: !!document.getElementById('autoDrawBtn') && document.getElementById('autoDrawBtn').offsetParent !== null,
                sw: Math.max(document.documentElement.scrollWidth, document.body.scrollWidth),
            };
        }""")
        check_b("「🔮 타로로 2027년 심층 풀이 보기」 → 12장 직접 뽑기 유지(결과로 건너뛰지 않음)",
                draw_state["viewVisible"] and draw_state["spreadVisible"] and draw_state["resultHidden"]
                and draw_state["n"] == 12 and draw_state["perRow"] == [4, 4, 4] and "3장" in draw_state["guide"]
                and draw_state["auto"] and draw_state["sw"] <= 390, str(draw_state))

        # --- 9) 콘솔·페이지 오류 0 ---
        check_b("콘솔 오류(console.error) 0건", len(console_errors) == 0, " / ".join(console_errors[:5]))
        check_b("페이지 오류(pageerror) 0건", len(page_errors) == 0, " / ".join(page_errors[:5]))

        browser.close()

    server.shutdown()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", default=os.environ.get("V73_SHOTS", ""), help="스크린샷 저장 폴더(선택)")
    args = ap.parse_args()
    if args.shots:
        os.makedirs(args.shots, exist_ok=True)
    _run_ui(args.shots)


if __name__ == "__main__":
    main()

print()
if failures:
    print(f"FAIL — {len(failures)}건 실패 (통과 {passed}건)")
    for f in failures:
        print("  ✗", f)
    sys.exit(1)
print(f"PASS — {passed}건 모두 통과")
