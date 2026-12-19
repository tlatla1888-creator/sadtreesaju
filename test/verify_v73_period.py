#!/usr/bin/env python3
"""v73 검증 — '기간 ○월 ○일~○월 ○일' 어색한 문구 제거(프롬프트 표기 정리 + 보수적 후처리).

실행:
    python3 test/verify_v73_period.py

확인 범위
  1. sw.js CACHE_NAME = 'saju-web-v73'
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
"""
from __future__ import annotations

import re
import sys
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
check("sw.js CACHE_NAME = 'saju-web-v73'", "const CACHE_NAME = 'saju-web-v73';" in sw, sw[:200])
check("sw.js 예전 캐시 이름(saju-web-v72) 없음", "saju-web-v72" not in sw, "")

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

print()
if failures:
    print(f"FAIL — {len(failures)}건 실패 (통과 {passed}건)")
    for f in failures:
        print("  ✗", f)
    sys.exit(1)
print(f"PASS — {passed}건 모두 통과")
