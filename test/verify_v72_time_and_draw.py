#!/usr/bin/env python3
"""v72 검증 — 시점 오류 원천 차단 · 직접 12장 뽑기(4장×3줄) · 버튼 문구 · 풀이 순서 유지.

실행:
    python3 test/verify_v72_time_and_draw.py
    python3 test/verify_v72_time_and_draw.py --shots /workspace/downloads/v72-review
환경변수 CHROME 에 크로미움 실행 파일 경로를 줄 수 있다.

확인 범위
  1. 시점 규칙 상수 — 시스템 프롬프트 4종 + 프롬프트 4종(사주·타로·오늘·궁합)에
     오늘 날짜 기준 시제 규칙(지난 날짜·달을 앞일처럼 권하지 않음, 과거는 최대 1줄, 현재→미래) 포함
  2. 월운 필터링(단위) — 2026-12-20 기준 `2026년 9월 丁酉` 같은 지난 달이
     유리한 달·조심할 달 후보와 달 목록에서 빠지고, 진행 중(12월)·앞으로 올 달만 남는지
     (기간 파싱 · 경계일 · _months_pick_text · _monthly_block · build_prompt · build_tarot_prompt)
  3. 화면(390×844, Playwright) —
     · '이 고민으로 보기' 제출 뒤 바로 결과로 가지 않고 카드판(phase="spread")에서 멈춤
     · 카드 12장이 4장×3줄 그리드(가로 넘침 0, 카드 폭·행/열 배치 확인)
     · 카드판 아래 '바로 자동 뽑기' 보조 버튼(visible) → 누르면 자동 3장으로 결과
     · 3장 직접 고르기 → 결과 · 풀이 순서(한 줄 결론 → ① 타로 → ② 사주 → ③ 통합) 유지
     · 피드백 버튼 `도움이 됐어요 👍` / `내 상황에 맞춰 다시 보기`(v71 문구 원복 · 390px 한 줄·넘침 0, 바꿨던 문구 없음)
     · 클라이언트 MonthlyFortuneForTarot 필터(지난 달 제외, 남은 달 3개 미만이면 추천 비움)
     · api/saju payload.monthly에 지난 달 없음 · 콘솔/페이지 오류 0
     · 스크린샷 2장(v72_spread_12cards_390.png · v72_feedback_390.png)
"""
from __future__ import annotations

import argparse
import functools
import http.server
import json
import os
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
# 1. 시점 규칙 상수 · 시스템 프롬프트 4종
# ---------------------------------------------------------------------------
check("V72_TENSE_SYSTEM: 지난 날짜·달을 앞일처럼 권하지 않음",
      "이미 지난 날짜·달은 '좋다/조심하라/피하라/유리하다'처럼 앞일처럼 권하지 않습니다" in api.V72_TENSE_SYSTEM,
      api.V72_TENSE_SYSTEM[:80])
check("V72_TENSE_SYSTEM: 과거는 최대 1줄 · 현재→미래 시제 구분",
      "과거 원인으로 최대 1줄만 짚고" in api.V72_TENSE_SYSTEM
      and "현재(지금 상황·오늘) → 미래(앞으로의 선택·행동)로 시제를 분명히 나눕니다" in api.V72_TENSE_SYSTEM,
      api.V72_TENSE_SYSTEM)
check("V72_TENSE_SYSTEM: 지난 달을 유리한 달·조심할 달·다시 보기로 다시 끌어오지 않음",
      "지난 달을 '유리한 달'·'조심할 달'·'다시 보기' 날짜로 새로 만들거나 다시 끌어오지 않습니다" in api.V72_TENSE_SYSTEM, "")

for label, sys_text in (
    ("SYSTEM_PROMPT", api.SYSTEM_PROMPT),
    ("GUNGHAP_SYSTEM_PROMPT", api.GUNGHAP_SYSTEM_PROMPT),
    ("TODAY_SYSTEM_PROMPT", api.TODAY_SYSTEM_PROMPT),
    ("TAROT_SYSTEM_PROMPT", api.TAROT_SYSTEM_PROMPT),
):
    check(f"{label}: v72 시제 규칙 포함", api.V72_TENSE_SYSTEM in sys_text, "")
    check(f"{label}: v71 간지 경계 가드 유지", "v71 연·월 간지 경계 가드" in sys_text, "")
    check(f"{label}: v71 이유 자연어 규칙 유지", "v71 이유 붙이는 법" in sys_text, "")

# ---------------------------------------------------------------------------
# 2. 월운 필터링 단위 테스트 — 2026-12-20 기준
# ---------------------------------------------------------------------------
TODAY = date(2026, 12, 20)

check("_month_period_bounds: '12월 7일~1월 4일' 해 넘김",
      api._month_period_bounds({"periodText": "12월 7일~1월 4일"}, 2026) == (date(2026, 12, 7), date(2027, 1, 4)),
      api._month_period_bounds({"periodText": "12월 7일~1월 4일"}, 2026))
check("_month_period_bounds: '1/5~2/3'",
      api._month_period_bounds({"period": "1/5~2/3"}, 2027) == (date(2027, 1, 5), date(2027, 2, 3)), "")
check("_month_period_bounds: ISO '2026.12.7~2027.1.4'",
      api._month_period_bounds({"period": "2026.12.7~2027.1.4"}) == (date(2026, 12, 7), date(2027, 1, 4)), "")

check("_month_row_ended: 2026년 9월 丁酉는 2026-12-20에 이미 끝남",
      api._month_row_ended({"year": 2026, "month": 9, "pillar": "丁酉", "period": "9/7~10/8"}, 2026, TODAY) is True, "")
check("_month_row_ended: 2026년 12월(12/7~1/4)은 진행 중",
      api._month_row_ended({"year": 2026, "month": 12, "pillar": "庚子", "period": "12/7~1/4"}, 2026, TODAY) is False, "")
check("_month_row_ended: 끝일이 오늘과 같으면 진행 중",
      api._month_row_ended({"month": 12, "periodText": "12월 7일~12월 20일"}, 2026, TODAY) is False, "")
check("_month_row_ended: 끝일 다음 날이면 끝남",
      api._month_row_ended({"month": 12, "periodText": "12월 7일~12월 20일"}, 2026, date(2026, 12, 21)) is True, "")
check("_month_row_ended: 기간 없이 11월 → 11월 말일 지남",
      api._month_row_ended({"year": 2026, "month": 11}, 2026, TODAY) is True, "")
check("_month_row_ended: 기간 없이 12월 → 아직 그 달 안",
      api._month_row_ended({"year": 2026, "month": 12}, 2026, TODAY) is False, "")

monthly = {
    "current": {
        "year": 2026, "ganzhi": "丙午", "grade": "중",
        "best": [
            {"month": 9, "pillar": "丁酉", "periodText": "9월 7일~10월 8일", "fitLabel": "아주 좋아요"},
            {"month": 12, "pillar": "庚子", "periodText": "12월 7일~1월 4일", "fitLabel": "좋아요"},
        ],
        "caution": [
            {"month": 9, "pillar": "丁酉", "periodText": "9월 7일~10월 8일", "fitLabel": "조심하세요"},
            {"month": 12, "pillar": "庚子", "periodText": "12월 7일~1월 4일", "fitLabel": "조심하세요"},
        ],
        "months": [
            {"month": 9, "pillar": "丁酉", "fitLabel": "조심하세요", "periodText": "9월 7일~10월 8일"},
            {"month": 12, "pillar": "庚子", "fitLabel": "조심하세요", "periodText": "12월 7일~1월 4일"},
        ],
    },
    "next": {
        "year": 2027, "ganzhi": "丁未", "grade": "중",
        "best": [{"month": 3, "pillar": "癸卯", "periodText": "3월 6일~4월 4일", "fitLabel": "아주 좋아요"}],
        "caution": [{"month": 1, "pillar": "辛丑", "periodText": "1월 5일~2월 3일", "fitLabel": "조심하세요"}],
        "months": [{"month": 1, "pillar": "辛丑", "fitLabel": "조심하세요", "periodText": "1월 5일~2월 3일"}],
    },
}

filt = api._filter_monthly_for_today(monthly, TODAY)
cur_f = filt["current"]
check("_filter_monthly_for_today: 2026 유리한 달에서 9월 제외·12월 유지",
      [r["month"] for r in cur_f["best"]] == [12], cur_f["best"])
check("_filter_monthly_for_today: 2026 조심할 달에서 9월 제외·12월 유지",
      [r["month"] for r in cur_f["caution"]] == [12], cur_f["caution"])
check("_filter_monthly_for_today: 2026 달마다의 결에서 9월 제외·12월 유지",
      [r["month"] for r in cur_f["months"]] == [12], cur_f["months"])
check("_filter_monthly_for_today: 2027(앞으로 올 해)은 그대로",
      [r["month"] for r in filt["next"]["best"]] == [3]
      and [r["month"] for r in filt["next"]["caution"]] == [1]
      and [r["month"] for r in filt["next"]["months"]] == [1], filt["next"])

mb = api._monthly_block(monthly, TODAY)
caution_lines = [ln for ln in mb.splitlines() if "조심할 달 두 곳" in ln]
best_lines = [ln for ln in mb.splitlines() if "유리한 달 두 곳" in ln]
check("_monthly_block(2026-12-20): 기준일·지난 달 제외 안내",
      "기준일: 2026년 12월 20일(한국 시간)" in mb and "이미 끝난 달은 유리한 달·조심할 달 후보와 달 목록에서 뺐습니다" in mb, mb[:200])
check("_monthly_block: 조심할 달 추천 줄에 2026년 9월 丁酉가 없다",
      all("丁酉" not in ln and "9월" not in ln for ln in caution_lines) and len(caution_lines) == 2, caution_lines)
check("_monthly_block: 유리한 달 추천 줄에 2026년 9월 丁酉가 없다",
      all("丁酉" not in ln and "9월" not in ln for ln in best_lines) and len(best_lines) == 2, best_lines)
check("_monthly_block: 2026년 9월 丁酉 문구 자체가 블록에 없다",
      "丁酉" not in mb and "9월 7일" not in mb and "2026년 9월" not in mb, "")
check("_monthly_block: 진행 중인 2026년 12월(庚子)·2027년 1월(辛丑)은 남음",
      "12월(庚子)" in mb and "2027년 1월(辛丑)" in mb, "")
check("_monthly_block: 2026년 달마다의 결에는 12월만",
      "달마다의 결: 12월 조심하세요" in mb and "9월" not in mb.split("달마다의 결:")[1].splitlines()[0], "")

pick = api._months_pick_text([
    {"year": 2026, "month": 9, "pillar": "丁酉", "grade": "상", "period": "9/7~10/8"},
    {"year": 2026, "month": 12, "pillar": "庚子", "grade": "주의", "period": "12/7~1/4"},
    {"year": 2027, "month": 3, "pillar": "癸卯", "grade": "상", "period": "3/6~4/4"},
], TODAY)
check("_months_pick_text: 2026년 9월 丁酉 제외 · 12월/2027 3월 유지",
      "丁酉" not in pick and "2026년 12월(庚子)" in pick and "2027년 3월(癸卯)" in pick, pick)

# 프롬프트 커버리지용 픽스처 (v71 픽스처와 같은 1967-03-08 辛일간)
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
    "mode": "tarot",
    "question": "전세 만기가 다가오는데 지금 옮기는 게 나을까요?",
    "topic": "contract", "topicKey": "contract", "topicLabel": "계약·문서·이사", "modeLabel": "물음",
    "readingYear": 2026, "birth": birth, "saju": saju, "today": today, "cards": cards, "monthly": monthly,
}
saju_payload = {
    "mode": "saju", "name": "나무", "gender": "male", "calendar": "solar", "readingYear": 2026,
    "birth": birth, "saju": saju, "today": today,
    "seun": {"year": 2026, "pillar": "丙午", "stemTenGod": "편관", "branchTenGod": "편인", "age": 59, "grade": "중", "relations": []},
    "months": [
        {"year": 2026, "month": 9, "pillar": "丁酉", "stemTenGod": "정관", "branchTenGod": "겁재", "relations": [], "grade": "상", "period": "9/7~10/8"},
        {"year": 2026, "month": 12, "pillar": "庚子", "stemTenGod": "겁재", "branchTenGod": "식신", "relations": [], "grade": "주의", "period": "12/7~1/4"},
        {"year": 2027, "month": 3, "pillar": "癸卯", "stemTenGod": "식신", "branchTenGod": "편재", "relations": [], "grade": "상", "period": "3/6~4/4"},
    ],
}
today_payload = {"mode": "today", "name": "나무", "gender": "male", "birth": birth, "saju": saju, "today": today}
gunghap_payload = {
    "mode": "gunghap", "relation": "love", "relationLabel": "연인·부부", "thisYear": 2026, "readingYear": 2027,
    "today": today,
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

tense_needles = (
    "v72 시제 규칙(오늘 날짜 기준) — 오늘은 2026년 12월 20일(한국 시간)입니다",
    "이미 지난 날짜·달은 '좋다/조심하라/피하라/유리하다'처럼 앞일처럼 권하지 말고",
    "과거 원인으로 최대 1줄만 짚거나 아예 다루지 않습니다",
    "현재(지금 상황·오늘) → 미래(앞으로의 선택·행동·앞으로 올 달과 날짜)로 시제를 분명히 나눠 쓰고",
)
p_tarot = api.build_tarot_prompt(tarot_payload)
p_saju = api.build_prompt(saju_payload)
p_today = api.build_today_prompt(today_payload)
p_gunghap = api.build_gunghap_prompt(gunghap_payload)
for label, p in (("build_tarot_prompt", p_tarot), ("build_prompt", p_saju), ("build_today_prompt", p_today), ("build_gunghap_prompt", p_gunghap)):
    for needle in tense_needles:
        check(f"{label}: 시제 규칙 「{needle[:26]}…」", needle in p, p[:0])
    check(f"{label}: 지난 달을 앞일처럼 권하지 말 것 — 지난 달 제외 안내",
          "이미 지난 달은" in p and "시제를 분명히 나눠" in p, "")

# 丁酉는 대운 간지(丁酉 대운)에도 나오므로, 월운 블록 안에서만 지난 달 제거를 확인한다.
tarot_mon = p_tarot[p_tarot.index("[월운 — "): p_tarot.index("[써 주실 것]")]
check("build_tarot_prompt: 월운 블록에 2026년 9월 丁酉가 없다",
      "丁酉" not in tarot_mon and "9월 7일" not in tarot_mon and "2026년 9월" not in tarot_mon and "10월 8일" not in tarot_mon,
      tarot_mon[:200])
check("build_tarot_prompt: 기준일 2026-12-20 · 12월(庚子) 유지",
      "기준일: 2026년 12월 20일(한국 시간)" in p_tarot and "12월(庚子)" in tarot_mon, "")
saju_mon = p_saju[p_saju.index("[2026년 월별 월건]"): p_saju.index("[배우자궁·인연]")]
check("build_prompt: [월별 월건]·유리한 달·조심할 달 블록에 2026년 9월 丁酉가 제외",
      "丁酉" not in saju_mon and "2026년 9월" not in saju_mon and "9월 | " not in saju_mon, saju_mon[:260])
check("build_prompt: 2026년 12월(庚子)은 표와 유리한 달·조심할 달에 남음",
      "12월 | 庚子" in saju_mon and "2026년 12월(庚子)" in saju_mon, saju_mon[:260])
check("build_prompt: 표에 있는 달만 쓰라는 지시(없는 지난 달 되살리기 금지)",
      "위 [월별 월건] 표에 있는 달만 씁니다(오늘보다 이미 지난 달은 표에서 빠져 있습니다" in p_saju, "")

# 풀이 순서(3단) — 기존 v71 순서 유지: 타로 풀이 → 사주 풀이 → 타로·사주 통합 풀이
check("TAROT_SECTION_KEYS 순서 유지(타로 풀이 → 사주 풀이 → 타로·사주 통합 풀이)",
      list(api.TAROT_SECTION_KEYS) == [("mirror", "타로 풀이"), ("weather", "사주 풀이"), ("step", "타로·사주 통합 풀이")],
      api.TAROT_SECTION_KEYS)

# ---------------------------------------------------------------------------
# 2-b. v72 후속 — 본문 '다시 보기 —' 고정 라벨 제거 · 자연어 안내 · 후처리(보수적)
#     피드백 버튼 '내 상황에 맞춰 다시 보기'와 followup 프롬프트(20번 규칙)는 그대로 둔다.
# ---------------------------------------------------------------------------
_txts = {
    "TAROT_SYSTEM_PROMPT": api.TAROT_SYSTEM_PROMPT,
    "SYSTEM_PROMPT": api.SYSTEM_PROMPT,
    "TODAY_SYSTEM_PROMPT": api.TODAY_SYSTEM_PROMPT,
    "GUNGHAP_SYSTEM_PROMPT": api.GUNGHAP_SYSTEM_PROMPT,
    "build_tarot_prompt": p_tarot,
    "build_prompt": p_saju,
    "build_today_prompt": p_today,
    "build_gunghap_prompt": p_gunghap,
}
for _label, _txt in _txts.items():
    check(f"{_label}: 본문 고정 라벨 '다시 보기 —' 없음", "다시 보기 —" not in _txt, "")
check("TAROT_SYSTEM_PROMPT: 재방문 안내 규칙 — 라벨 없이 자연어 문장",
      "19. 재방문 안내" in api.TAROT_SYSTEM_PROMPT
      and "앞에 딱딱한 라벨 없이 '2027년 ○월 ○일부터, ~ 조건이 맞을 때 다시 생각해 보세요.'처럼 씁니다" in api.TAROT_SYSTEM_PROMPT, "")
check("TAROT_SYSTEM_PROMPT: 피드백 버튼 이름 '내 상황에 맞춰 다시 보기' 유지 (20번 규칙)",
      "20. 사용자가 '내 상황에 맞춰 다시 보기' 피드백 뒤" in api.TAROT_SYSTEM_PROMPT, "")
check("build_tarot_prompt: v83 — 보험성 재방문 문장('다시 생각해 보세요') 금지 지시 + 한 줄 직언으로 끝냄",
      "보험 문장은 첫 문장과 본문 어디에도 쓰지 않습니다" in p_tarot and "한눈에 보기" in p_tarot, "")
check("build_tarot_prompt: v83 — 통합 풀이 시기·확인 사항은 '한눈에 보기' 세 줄(시기·피할 것·잡을 것)로 유지",
      "시기 · ..." in p_tarot and "피할 것 · ..." in p_tarot and "잡을 것 · ..." in p_tarot, "")
check("build_prompt: companion 재방문 안내 — '2027년 ○월 ○일부터, ○○ 조건일 때 다시 생각해 보세요.'",
      "2027년 ○월 ○일부터, ○○ 조건일 때 다시 생각해 보세요." in p_saju
      and "딱딱한 라벨 없이" in p_saju, "")
check("build_tarot_prompt: followup(보탠 상황) 블록·버튼 이름 유지",
      "'내 상황에 맞춰 다시 보기' 피드백 뒤 다시 풀어 달라는 요청" in api.build_tarot_prompt(
          {**tarot_payload, "followup": {"extra": "보증금이 2억이에요", "count": 1}}), "")

R = api._strip_revisit_label
check("_strip_revisit_label: 문장 앞 '다시 보기 —' 라벨만 걷고 날짜·조건 보존",
      R("다시 보기 — 2027년 2월 3일 이후에, ① 서면 약속 ② 조건이 맞을 때 다시 생각해 보세요.")
      == "2027년 2월 3일 이후에, ① 서면 약속 ② 조건이 맞을 때 다시 생각해 보세요.", "")
check("_strip_revisit_label: 문장 앞 '다시 보기는' 라벨만 걷는다",
      R("다시 보기는 2027년 2월 3일 이후에, 조건이 맞을 때 다시 보세요.")
      == "2027년 2월 3일 이후에, 조건이 맞을 때 다시 보세요.", "")
_got = R("오늘은 무난해요. 다시 보기 — 2027년 2월 3일 이후에, 조건이 맞을 때 다시 보세요. 그 전에는 쉬어요.")
check("_strip_revisit_label: 문단 중간 문장 앞 라벨도 걷는다",
      _got == "오늘은 무난해요. 2027년 2월 3일 이후에, 조건이 맞을 때 다시 보세요. 그 전에는 쉬어요.", _got)
check("_strip_revisit_label: '내 상황에 맞춰 다시 보기' 버튼 문구는 건드리지 않는다",
      R("내 상황에 맞춰 다시 보기 버튼은 그대로예요.") == "내 상황에 맞춰 다시 보기 버튼은 그대로예요.", "")
check("_strip_revisit_label: 문장 중간의 '다시 보기'는 건드리지 않는다",
      R("다시 보기 날짜는 2027년 2월 3일 이후입니다.") == "다시 보기 날짜는 2027년 2월 3일 이후입니다.", "")
check("_strip_revisit_label: 멱등(두 번 적용해도 동일)",
      R(R("다시 보기 — 2027년 2월 3일 이후에, 조건이 맞을 때 다시 보세요."))
      == R("다시 보기 — 2027년 2월 3일 이후에, 조건이 맞을 때 다시 보세요."), "")
_norm_in = {"sections": [{"key": "step", "title": "무시", "body": "지금은 기다리세요. 다시 보기는 2027년 1월 5일 이후에, 조건이 맞을 때 다시 보세요."}]}
_norm_out, _ = api.normalize(_norm_in, api.TAROT_SECTION_KEYS, {"today": {"dateText": "2026년 12월 20일"}})
_nb = _norm_out[0]["body"] if _norm_out else ""
check("normalize: '다시 보기는' 라벨 제거 + 날짜 경계 보정 유지(2027년 2월 3일 이후에)",
      "다시 보기" not in _nb and "2027년 2월 3일 이후에, 조건이 맞을 때 다시 보세요." in _nb, _nb)

# ---------------------------------------------------------------------------
# 3. 브라우저 UI (390×844)
# ---------------------------------------------------------------------------
try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover
    print("playwright 가 필요합니다:  pip install playwright")
    sys.exit(1)


def fake_sections():
    body = ("지금 흐름에선 계약을 서두르지 않는 쪽이 유리해요. 다만 갱신 조건이 시세보다 높으면 그때 다시 보세요. "
            "사주에서는 일간 신금이 기운이 여린 편이라 큰 지출 결정에 부담이 큰 해예요. 타로에서는 펜타클 4의 붙잡음이 겹쳤어요. ")
    return [
        {"key": "mirror", "title": "타로 풀이", "body": body * 3},
        {"key": "weather", "title": "사주 풀이", "body": body * 3},
        {"key": "step", "title": "타로·사주 통합 풀이", "body": body * 3},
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
            body = json.dumps({"source": "gemini", "model": "stub", "mode": "tarot",
                               "headline": "계약은 서두르지 말고 조건부터 확인하세요",
                               "sections": secs, "months": [], "stages": stages}, ensure_ascii=False).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        self.send_error(404)

    def log_message(self, *args):
        pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", default=os.environ.get("V72_UI_SHOTS", ""), help="스크린샷 저장 폴더(선택)")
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

    console_errors, page_errors = [], []

    def check_b(name, ok, detail=""):
        check(name, ok, detail)
        print(f"  {'✓' if ok else '✗'} {name}" + ("" if ok else f" — {detail}"))

    def shot(page, name, selector=None):
        if not shots:
            return
        try:
            if selector:
                page.locator(selector).first.screenshot(path=os.path.join(shots, name), timeout=5000)
            else:
                page.screenshot(path=os.path.join(shots, name), full_page=False)
        except Exception as exc:  # noqa: BLE001
            print(f"  (스크린샷 실패 {name}: {exc})")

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

        page.goto(base + "/index.html?tab=tarot", wait_until="load")
        page.wait_for_timeout(500)

        # 1) 질문 제출 → 카드판(phase="spread")에서 멈춘다
        q = "전세 만기가 다가오는데 지금 옮기는 게 나을까요, 아니면 1년만 더 연장하는 게 나을까요?"
        page.locator("#qInput").fill(q)
        page.locator("#qSubmit").click()
        page.wait_for_selector("#fan .fan-card", timeout=8000)
        page.wait_for_timeout(650)
        check_b("제출 뒤 결과로 건너뛰지 않고 카드판에서 멈춘다",
                page.locator("#spreadArea").is_visible() and page.locator("#result").is_hidden()
                and page.locator("#stage").is_hidden() and len(LocalHandler.api_calls) == 0,
                f"spread={page.locator('#spreadArea').is_visible()} result_hidden={page.locator('#result').is_hidden()} calls={len(LocalHandler.api_calls)}")
        guide = page.locator("#pickGuide").inner_text()
        check_b("안내 문구: 마음이 가는 카드 3장을 골라 주세요", "3장" in guide and "골라" in guide, guide)

        layout = page.evaluate("""() => {
            const cards = [...document.querySelectorAll('#fan .fan-card')];
            const rects = cards.map(c => { const r = c.getBoundingClientRect(); return {x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height)}; });
            const rows = {};
            rects.forEach(r => { (rows[r.y] = rows[r.y] || []).push(r); });
            const rowKeys = Object.keys(rows).map(Number).sort((a,b)=>a-b);
            const colXs = [...new Set(rects.map(r => r.x))].sort((a,b)=>a-b);
            const auto = document.getElementById('autoDrawBtn');
            const ar = auto ? auto.getBoundingClientRect() : null;
            const lastBottom = Math.max(...rects.map(r => r.y + r.h));
            return {
              n: cards.length, rowCount: rowKeys.length, perRow: rowKeys.map(k => rows[k].length),
              colCount: colXs.length, minW: Math.min(...rects.map(r => r.w)), maxX: Math.max(...rects.map(r => r.x + r.w)),
              fanW: Math.round(document.getElementById('fan').getBoundingClientRect().width),
              sw: Math.max(document.documentElement.scrollWidth, document.body.scrollWidth),
              autoVisible: !!(auto && ar && ar.width > 0 && ar.height > 0 && auto.offsetParent !== null),
              autoText: auto ? auto.textContent.trim() : '',
              autoBelow: !!(ar && ar.top >= lastBottom - 1),
              autoSmall: !!(ar && ar.width < 220 && ar.height <= 48),
              guideTop: Math.round(document.getElementById('pickGuide').getBoundingClientRect().top),
              cardTop: Math.min(...rects.map(r => r.y)),
            };
        }""")
        check_b("카드판 12장", layout["n"] == 12, layout["n"])
        check_b("4장×3줄 그리드(행 3 · 줄마다 4장 · 열 4)", layout["rowCount"] == 3 and layout["perRow"] == [4, 4, 4] and layout["colCount"] == 4,
                f"rows={layout['rowCount']} perRow={layout['perRow']} cols={layout['colCount']}")
        check_b("390px 가로 넘침 0 · 카드가 화면 안에 들어옴", layout["sw"] <= 390 and layout["maxX"] <= 390 and layout["fanW"] <= 354,
                f"sw={layout['sw']} maxX={layout['maxX']} fanW={layout['fanW']}")
        check_b("오터치 방지 카드 폭(한 장 72px 이상)", layout["minW"] >= 72, layout["minW"])
        check_b("카드판 아래 「바로 자동 뽑기」 보조 버튼(작게)", layout["autoVisible"] and layout["autoText"] == "바로 자동 뽑기"
                and layout["autoBelow"] and layout["autoSmall"],
                f"visible={layout['autoVisible']} text={layout['autoText']} below={layout['autoBelow']} small={layout['autoSmall']}")
        check_b("카드판 상단이 화면 안(펼침 화면으로 스크롤 · v79 고정 상단바 아래)", layout["cardTop"] >= 0 and layout["cardTop"] < 300, layout["cardTop"])
        shot(page, "v72_spread_12cards_390.png")

        # 2) 3장 직접 골라 결과까지
        for i in range(3):
            page.locator(f"#fan .fan-card[data-i='{i}']").click()
            page.wait_for_timeout(130)
        page.wait_for_selector("#result:not([hidden])", timeout=8000)
        page.wait_for_timeout(350)
        page.wait_for_function("() => document.querySelectorAll('#result .tr-ai__body p').length >= 1", timeout=8000)
        check_b("직접 고른 3장으로 결과가 나온다", q[:12] in page.locator("#result").inner_text()
                and page.locator("#result .card").count() == 3, str(page.locator("#result .card").count()))

        order = page.evaluate("""() => {
            const r = document.getElementById('result');
            const v = r.querySelector('#verdictCard'), s1 = r.querySelector('#taro-s1'),
                  s2 = r.querySelector('#taro-s2'), s3 = r.querySelector('#taro-s3');
            const before = (a, b) => !!(a && b && (a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING));
            return {
              v_s1: before(v, s1), s1_s2: before(s1, s2), s2_s3: before(s2, s3),
              stages: [...r.querySelectorAll('.rstage')].map(x => x.id),
              toc: [...r.querySelectorAll('.rtoc__link')].map(a => a.textContent.trim()),
            };
        }""")
        # v79 — 타로 보기 결과는 타로 풀이(①)만 보여 준다(사주·통합은 종합 탭 · 세 단 전부는 지난 기록 상세에서).
        check_b("풀이 순서 유지(v79): 한 줄 결론 → 타로 풀이 한 단만(②·③ 없음)",
                order["v_s1"] and (not order["s1_s2"]) and (not order["s2_s3"]) and order["stages"] == ["taro-s1"], order)
        check_b("v79 목차 없음(한 단 전용 결과)", len(order["toc"]) == 0, order["toc"])

        # 3) 피드백 버튼 — 도움이 됐어요 👍 / 내 상황에 맞춰 다시 보기(v72에서 문구 원복)
        page.locator("#resultFeedback").scroll_into_view_if_needed()
        page.wait_for_timeout(200)
        fb = page.evaluate("""() => {
            const box = document.getElementById('resultFeedback');
            const g = document.getElementById('fbGood'), v = document.getElementById('fbVague');
            const gr = g.getBoundingClientRect(), vr = v.getBoundingClientRect();
            const lh = parseFloat(getComputedStyle(v).lineHeight) || 18;
            return {
              text: box.innerText,
              good: g.textContent.trim(), vague: v.textContent.trim(),
              goodVisible: !!(gr.width > 0 && gr.height > 0), vagueVisible: !!(vr.width > 0 && vr.height > 0),
              goodH: Math.round(gr.height), vagueH: Math.round(vr.height),
              vagueLines: Math.round((v.scrollHeight - 22) / lh),
              vagueOverflow: v.scrollWidth > v.clientWidth + 1,
              sw: Math.max(document.documentElement.scrollWidth, document.body.scrollWidth),
            };
        }""")
        check_b("피드백 버튼 「도움이 됐어요 👍」 그대로", fb["goodVisible"] and fb["good"] == "도움이 됐어요 👍", fb["good"])
        check_b("피드백 버튼 「내 상황에 맞춰 다시 보기」", fb["vagueVisible"] and fb["vague"] == "내 상황에 맞춰 다시 보기", fb["vague"])
        check_b("바꿨던 문구 「상황 한 줄 보태 다시 풀이」 없음", "상황 한 줄 보태 다시 풀이" not in fb["text"], "")
        check_b("390px에서 버튼 글자 한 줄·넘침 0", fb["vagueLines"] <= 1 and fb["vagueH"] <= 52 and not fb["vagueOverflow"] and fb["sw"] <= 390,
                f"lines={fb['vagueLines']} h={fb['vagueH']} overflow={fb['vagueOverflow']} sw={fb['sw']}")
        shot(page, "v72_feedback_390.png", "#resultFeedback")

        # 4) api/saju payload — monthly에서 지난 달 제외
        calls = list(LocalHandler.api_calls)
        check_b("api/saju 호출 기록 있음", len(calls) >= 1, len(calls))
        with_month = [c for c in calls if isinstance(c.get("monthly"), dict)]
        check_b("모든 요청에 monthly payload 실림", len(with_month) == len(calls) and len(calls) > 0, f"{len(with_month)}/{len(calls)}")
        today_ym = page.evaluate("() => { const k = new Date(Date.now() + 9 * 3600000); return [k.getUTCFullYear(), k.getUTCMonth() + 1]; }")
        if with_month:
            m = with_month[0]["monthly"]
            cur, nxt = m.get("current") or {}, m.get("next") or {}
            past = [r.get("month") for r in (cur.get("best") or []) + (cur.get("caution") or []) + (cur.get("months") or [])
                    if cur.get("year") == today_ym[0] and (r.get("month") or 0) < today_ym[1]]
            check_b("payload.monthly.current에 이미 지난 달 없음", not past, str(past))
            check_b("payload.monthly.next = 2027년 · 달마다의 결 12개월",
                    nxt.get("year") == 2027 and len(nxt.get("months") or []) == 12, f"{nxt.get('year')} / {len(nxt.get('months') or [])}")
            check_b("payload.monthly.next 유리한 달·조심할 달에 기간·등급",
                    bool(nxt.get("best")) and bool(nxt.get("caution"))
                    and all(r.get("periodText") and r.get("fitLabel") for r in nxt.get("best", []) + nxt.get("caution", [])),
                    json.dumps(nxt, ensure_ascii=False)[:160])

        # 5) 클라이언트 월운 필터 — 기준일별로 지난 달 제외
        client_filter = page.evaluate("""() => {
            const p = {y:1967, m:3, d:8, h:-1, cal:'solar', g:'male'};
            const pack = (m) => m ? {best: m.best.map(x => x.month), caution: m.caution.map(x => x.month), months: m.months.map(x => x.month)} : null;
            return {
              dec20: pack(window.MonthlyFortuneForTarot(p, 2026, Date.UTC(2026, 11, 20, 0, 0))),
              jun15: pack(window.MonthlyFortuneForTarot(p, 2026, Date.UTC(2026, 5, 15, 0, 0))),
              next: pack(window.MonthlyFortuneForTarot(p, 2027, Date.UTC(2026, 11, 20, 0, 0))),
            };
        }""")
        d20 = client_filter["dec20"]
        check_b("클라이언트: 2026-12-20 기준 2026년은 12월만 남고(지난 달 0) 남은 달 1개라 추천 비움",
                d20["months"] == [12] and d20["best"] == [] and d20["caution"] == [], d20)
        j15 = client_filter["jun15"]
        check_b("클라이언트: 2026-06-15 기준 2026년은 6~12월만 남고 유리한 달·조심할 달 재계산",
                j15["months"] == [6, 7, 8, 9, 10, 11, 12] and len(j15["best"]) == 2 and len(j15["caution"]) == 2,
                j15)
        check_b("클라이언트: 2027년은 12개월 전부 · 유리한 달·조심할 달 유지",
                client_filter["next"]["months"] == list(range(1, 13)) and len(client_filter["next"]["best"]) == 2
                and len(client_filter["next"]["caution"]) == 2, client_filter["next"])

        # 6) '바로 자동 뽑기' 보조 버튼 — 새 고민 제출 → 카드판 → 자동 3장 → 결과
        before_auto = len(LocalHandler.api_calls)
        newq = "올해 사업을 넓혀도 될까요?"
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(150)
        page.locator("#qInput").fill(newq)
        page.locator("#qSubmit").click()
        page.wait_for_selector("#fan .fan-card", timeout=8000)
        page.wait_for_timeout(600)
        check_b("새 고민 제출도 카드판 12장에서 멈춘다",
                page.locator("#spreadArea").is_visible() and page.locator("#result").is_hidden()
                and page.locator("#fan .fan-card").count() == 12, str(page.locator("#fan .fan-card").count()))
        page.locator("#autoDrawBtn").click()
        page.wait_for_function("() => { var r = document.getElementById('result'); return r && !r.hidden && r.innerText.indexOf('올해 사업을 넓혀도 될까요?') !== -1; }", timeout=8000)
        page.wait_for_timeout(350)
        check_b("「바로 자동 뽑기」 누르면 자동으로 3장을 골라 결과로 간다",
                page.locator("#result").is_visible() and page.locator("#result .card").count() == 3
                and page.locator("#spreadArea").is_hidden(), str(page.locator("#result .card").count()))
        for _ in range(20):
            if len(LocalHandler.api_calls) > before_auto:
                break
            page.wait_for_timeout(150)
        new_calls = LocalHandler.api_calls[before_auto:]
        check_b("자동 뽑기 결과도 새 물음으로 api/saju 호출", any(c.get("question") == newq for c in new_calls),
                f"{before_auto}→{len(LocalHandler.api_calls)}")

        # 6-b) 2027 정미년 신년운세 → 「🔮 타로로 2027년 심층 풀이 보기」도 12장 카드판에서 멈춘다
        before_ny = len(LocalHandler.api_calls)
        page.goto(base + "/index.html?mode=2027", wait_until="load")
        page.wait_for_timeout(700)
        page.wait_for_selector("#nyDeep", timeout=8000)
        page.locator("#nyDeep").scroll_into_view_if_needed()
        page.locator("#nyDeep").click()
        page.wait_for_selector("#fan .fan-card", timeout=8000)
        page.wait_for_timeout(650)
        ny_layout = page.evaluate("""() => {
            const cards = [...document.querySelectorAll('#fan .fan-card')];
            const rects = cards.map(c => { const r = c.getBoundingClientRect(); return {x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height)}; });
            const rows = {};
            rects.forEach(r => { (rows[r.y] = rows[r.y] || []).push(r); });
            const rowKeys = Object.keys(rows).map(Number).sort((a,b)=>a-b);
            const colXs = [...new Set(rects.map(r => r.x))].sort((a,b)=>a-b);
            return {
              viewVisible: !document.getElementById('viewRead').hidden,
              calendarHidden: document.getElementById('viewCalendar').hidden,
              spreadVisible: !document.getElementById('spreadArea').hidden,
              resultHidden: document.getElementById('result').hidden,
              stageHidden: document.getElementById('stage').hidden,
              n: cards.length, rowCount: rowKeys.length, perRow: rowKeys.map(k => rows[k].length), colCount: colXs.length,
              guide: document.getElementById('pickGuide').innerText,
              autoVisible: !!document.getElementById('autoDrawBtn') && document.getElementById('autoDrawBtn').offsetParent !== null,
              sw: Math.max(document.documentElement.scrollWidth, document.body.scrollWidth),
              calls: 0,
            };
        }""")
        check_b("2027 신년운세 → 타로 보기: 결과로 건너뛰지 않고 12장 카드판에서 멈춘다",
                ny_layout["viewVisible"] and ny_layout["calendarHidden"] and ny_layout["spreadVisible"]
                and ny_layout["resultHidden"] and ny_layout["stageHidden"] and ny_layout["n"] == 12
                and len(LocalHandler.api_calls) == before_ny,
                f"view={ny_layout['viewVisible']} calHidden={ny_layout['calendarHidden']} spread={ny_layout['spreadVisible']} resultHidden={ny_layout['resultHidden']} n={ny_layout['n']} calls={before_ny}→{len(LocalHandler.api_calls)}")
        check_b("2027 신년운세 카드판: 4장×3줄 그리드 · 390px 넘침 0 · 「바로 자동 뽑기」 유지",
                ny_layout["rowCount"] == 3 and ny_layout["perRow"] == [4, 4, 4] and ny_layout["colCount"] == 4
                and ny_layout["autoVisible"] and ny_layout["sw"] <= 390 and "3장" in ny_layout["guide"],
                f"rows={ny_layout['rowCount']} perRow={ny_layout['perRow']} cols={ny_layout['colCount']} auto={ny_layout['autoVisible']} sw={ny_layout['sw']} guide={ny_layout['guide']}")
        shot(page, "v72_newyear_spread_390.png")
        page.locator("#autoDrawBtn").click()
        page.wait_for_function("() => { var r = document.getElementById('result'); return r && !r.hidden && r.innerText.indexOf('2027 정미년 신년운세') !== -1; }", timeout=8000)
        page.wait_for_timeout(400)
        ny_res = page.evaluate("""() => {
            const r = document.getElementById('result');
            return {
              text: r.innerText.slice(0, 900),
              cards: r.querySelectorAll('.card').length,
              hasNewyearTitle: r.innerText.indexOf('2027 정미년 신년운세') !== -1,
              hasTarotStage: r.innerText.indexOf('타로가 보는 2027년') !== -1,
              spreadHidden: document.getElementById('spreadArea').hidden,
            };
        }""")
        check_b("2027 신년운세 카드판에서 3장 고르면 2027 신년운세 결과가 나온다",
                ny_res["hasNewyearTitle"] and ny_res["hasTarotStage"] and ny_res["cards"] == 3 and ny_res["spreadHidden"],
                f"title={ny_res['hasNewyearTitle']} stage={ny_res['hasTarotStage']} cards={ny_res['cards']} spreadHidden={ny_res['spreadHidden']}")
        for _ in range(20):
            if len(LocalHandler.api_calls) > before_ny:
                break
            page.wait_for_timeout(150)
        ny_calls = LocalHandler.api_calls[before_ny:]
        check_b("2027 신년운세 AI 요청: topicKey=newyear · readingYear=2027 · newyear payload 실림",
                bool(ny_calls) and all(c.get("topicKey") == "newyear" and c.get("readingYear") == 2027 and isinstance(c.get("newyear"), dict) for c in ny_calls),
                f"{len(ny_calls)} calls: " + (str({k: ny_calls[-1].get(k) for k in ('topicKey','readingYear','question')}) if ny_calls else "none"))

        # 7) 콘솔·페이지 오류 0
        check_b("콘솔 오류(console.error) 0건", len(console_errors) == 0, " / ".join(console_errors[:5]))
        check_b("페이지 오류(pageerror) 0건", len(page_errors) == 0, " / ".join(page_errors[:5]))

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
