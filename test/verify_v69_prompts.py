"""v69 직답 개선 프롬프트 검증 — 첫 3줄 직답·If-Then·단짠·추상어 금지·월운 날짜·타로 3장 역할·재방문 기준.

실행: python3 test/verify_v69_prompts.py
키 없이 프롬프트 조립만 확인한다. (기존 verify_phase2_prompts.py 와 함께 돌린다)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "api"))
import saju as api  # noqa: E402

failures = []
passed = 0


def check(name, ok, detail=""):
    global passed
    if ok:
        passed += 1
    else:
        failures.append(f"{name}{' — ' + str(detail) if detail else ''}")


cards = [
    {"position": "지금의 결", "name": "펜타클 4", "nameEn": "Four of Pentacles", "direction": "정방향", "meaning": "안정, 절약, 붙잡음"},
    {"position": "막히는 곳", "name": "펜타클 5", "nameEn": "Five of Pentacles", "direction": "정방향", "meaning": "결핍, 추위, 도움이 필요함"},
    {"position": "나아갈 길", "name": "정의", "nameEn": "Justice", "direction": "정방향", "meaning": "균형과 원칙으로 답을 내는 자리"},
]

birth = {
    "solar": {"year": 1967, "month": 3, "day": 8},
    "lunar": {"year": 1967, "month": 1, "day": 28},
    "hour": None,
    "hasTime": False,
}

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
    "yongsin": {
        "yongsin": ["금", "토"], "gisin": ["화", "목"], "huisin": [],
        "note": "금과 토가 균형을 잡아 줍니다",
        "yearGuide": {"year": 2026, "ganji": "丙午", "tone": "caution", "text": "2026년(丙午년)은 조심할 화 기운이 들어오는 해예요."},
    },
    "combinations": {"summary": [{"type": "천간충", "text": "丁癸 충", "where": "년간·월간"}]},
    "daewun": {"current": {"pillar": "丁酉", "ages": "만 51~60세", "years": "2018~2027", "gods": "편관·비견"}},
    "jobType": {"patterns": [{"name": "직장형", "share": 38}], "primary": {"name": "직장형", "share": 38, "summary": "맡은 일을 해내는 결", "jobs": "관리·기획"}},
    "familyPalaces": [{"key": "day", "name": "배우자 자리", "char": "未", "plain": "기대는 만큼 베풀어야 균형이 맞습니다"}],
    "agePhases": [],
}

today = {
    "dateText": "2026년 12월 19일", "weekday": "토", "ganji": "丁卯", "ganjiKo": "정묘",
    "stemChar": "丁", "branchChar": "卯", "stemElement": "화", "branchElement": "목",
    "stemTenGod": "편관", "branchTenGod": "편재",
    "reasons": ["일지 未와 卯 반합(목)"], "palaces": [{"target": "일지", "text": "未와 卯 반합(목)"}],
}

monthly = {
    "current": {
        "year": 2026, "ganzhi": "丙午", "grade": "중",
        "best": [{"month": 3, "pillar": "庚寅", "periodText": "3월 6일~4월 4일", "fitLabel": "좋아요"}],
        "caution": [{"month": 1, "pillar": "庚子", "periodText": "1월 5일~2월 3일", "fitLabel": "조심하세요"}],
        "months": [{"month": 1, "fitLabel": "조심하세요"}, {"month": 3, "fitLabel": "좋아요"}],
    },
    "next": {
        "year": 2027, "ganzhi": "丁未", "grade": "중",
        "best": [
            {"month": 3, "pillar": "癸卯", "periodText": "3월 6일~4월 4일", "fitLabel": "아주 좋아요"},
            {"month": 6, "pillar": "丙午", "periodText": "6월 6일~7월 6일", "fitLabel": "좋아요"},
        ],
        "caution": [
            {"month": 1, "pillar": "壬寅", "periodText": "1월 5일~2월 3일", "fitLabel": "조심하세요"},
            {"month": 10, "pillar": "庚戌", "periodText": "10월 8일~11월 7일", "fitLabel": "살짝 조심"},
        ],
        "months": [{"month": 1, "fitLabel": "조심하세요"}, {"month": 3, "fitLabel": "아주 좋아요"}],
    },
}

tarot_payload = {
    "mode": "tarot",
    "question": "전세 만기가 다가오는데 지금 옮기는 게 나을까요, 아니면 1년만 더 연장하는 게 나을까요? 언제 움직여야 탈이 없을까요?",
    "topic": "contract", "topicKey": "contract", "topicLabel": "계약·문서·이사", "modeLabel": "물음",
    "readingYear": 2026, "birth": birth, "saju": saju, "today": today, "cards": cards,
    "monthly": monthly,
}

# --- 시스템 프롬프트 ---------------------------------------------------------
for label, system in (("SYSTEM_PROMPT", api.SYSTEM_PROMPT), ("TAROT_SYSTEM_PROMPT", api.TAROT_SYSTEM_PROMPT)):
    for needle in [
        "첫 3줄 직답", "If-Then 조건선", "단짠 구조",
        "지금 흐름에선 ~쪽이 유리해요", "다만 ~ 조건이 맞으면 그때 다시 보세요",
        "발목 잡는 습관 1개", "금기 행동 1개", "따뜻한 응원",
        "'따뜻한 차 한 잔'", "유리한 달·조심할 달",
    ]:
        check(f"{label}에 「{needle}」 포함", needle in system, system[:0])

for needle in ["1장=진짜 원인", "2장=놓치는 함정", "3장=이번 주 할 일 1가지", "오늘 할 행동 1개", "재방문 안내"]:
    check(f"TAROT_SYSTEM_PROMPT에 「{needle}」 포함", needle in api.TAROT_SYSTEM_PROMPT, "")
check("SYSTEM_PROMPT에 재방문 기준 포함", "재방문 기준" in api.SYSTEM_PROMPT and "다시 확인" in api.SYSTEM_PROMPT)
check("SYSTEM_PROMPT에 사주 단독 직답 규칙 포함", "유리한 달" in api.SYSTEM_PROMPT and "월운" in api.SYSTEM_PROMPT)
check("예전 완곡어 규칙(명령조 금지)이 빠졌다", "명령조('~하세요', '~하지 마세요', '~미루세요') 대신" not in api.SYSTEM_PROMPT)
check("TAROT의 '첫 두어 문장 되짚기' 규칙이 빠졌다", "첫 두어 문장에서 그 물음 속 상황을 내 말로 한 번 되짚어" not in api.TAROT_SYSTEM_PROMPT)

# --- 주제 지침 ---------------------------------------------------------------
check("TOPIC_GUIDE_COMMON에 조건선 우선 규칙", "안전한 일반론은 답이 아닙니다" in api.TOPIC_GUIDE_COMMON and "If-Then" in api.TOPIC_GUIDE_COMMON)
for key in ("decision", "person", "money", "job", "family", "contract", "child", "outing"):
    guide = api.TOPIC_GUIDE[key]
    check(f"TOPIC_GUIDE[{key}]에 유리해요 방향 판정", "유리해요" in guide, guide[:40])
check("TOPIC_GUIDE[decision]의 '재촉하지 마세요' 유보 규칙이 빠졌다", "재촉하지 마세요" not in api.TOPIC_GUIDE["decision"])

# --- 타로 프롬프트 -----------------------------------------------------------
p = api.build_tarot_prompt(tarot_payload)
for needle in [
    "첫 3줄 직답", "1장=진짜 원인", "2장=놓치는 함정", "3장=이번 주 할 일 1가지",
    "금기 행동 1개", "오늘 할 행동 1개", "○월 ○일부터, ① ~ ② ~ 조건이 맞을 때 다시 생각해 보세요",
    "[월운 — 유리한 달·조심할 달", "2027년 세운 丁未",
    "3월(癸卯) 기간 3월 6일~4월 4일 '아주 좋아요'",
    "1월(壬寅) 기간 1월 5일~2월 3일 '조심하세요'",
    "2026년 세운 丙午",
    "없는 달·날짜를 새로 만들지 않습니다",
]:
    check(f"타로 프롬프트에 「{needle}」 포함", needle in p, p[:0])

# 월운 없이 보내는 예전 payload — 월운 블록은 생기지 않는다
p_old = api.build_tarot_prompt({k: v for k, v in tarot_payload.items() if k != "monthly"})
check("월운 없는 예전 payload는 월운 블록이 없다", "[월운 — 유리한 달" not in p_old and "[오늘]" in p_old)
check("월운 없는 payload에도 첫 3줄 직답 규칙은 있다", "첫 3줄 직답" in p_old)

# 병렬(단별) 호출에서도 월운·직답 규칙이 들어간다
for stages in (["mirror"], ["weather", "step"]):
    ps = api.build_tarot_prompt(tarot_payload, stages)
    check(f"단별 호출 {stages}에 월운·직답 규칙", "[월운 — 유리한 달" in ps and ("첫 3줄 직답" in ps or "유리한 달" in ps))
    check(f"단별 호출 {stages}에 요청하지 않은 단 없음", all(f"{i + 1}) {s} —" not in ps for i, s in enumerate(("mirror", "weather", "step")) if s not in stages))

# --- 피드백 재질문(followup) --------------------------------------------------
follow_payload = {**tarot_payload, "followup": {"extra": "보증금이 2억이고 내일 계약금 500만 원을 걸어야 해요", "count": 1}}
fp = api.build_tarot_prompt(follow_payload)
for needle in [
    "[사용자가 보탠 상황 — '내 상황에 맞춰 다시 보기' 피드백 뒤 다시 풀어 달라는 요청]",
    "추가 정보: 보증금이 2억이고 내일 계약금 500만 원을 걸어야 해요",
    "알려 주신 상황에 맞춰 다시 씁니다",
]:
    check(f"followup 프롬프트에 「{needle[:30]}」 포함", needle in fp, "")
check("followup 없는 payload에는 재질문 블록이 없다", "사용자가 보탠 상황" not in p)

# --- 사주(Saju) 단독 프롬프트 -----------------------------------------------
saju_payload = {
    "mode": "saju", "name": "나무", "gender": "male", "calendar": "solar", "readingYear": 2027,
    "birth": birth, "saju": saju,
    "seun": {"year": 2027, "pillar": "丁未", "stemTenGod": "편관", "branchTenGod": "편인", "age": 60, "grade": "중", "relations": []},
    "months": [
        {"year": 2027, "month": 1, "pillar": "壬寅", "stemTenGod": "정인", "branchTenGod": "정재", "relations": [], "grade": "주의", "period": "1/5~2/3"},
        {"year": 2027, "month": 3, "pillar": "癸卯", "stemTenGod": "편재", "branchTenGod": "상관", "relations": [], "grade": "상", "period": "3/6~4/4"},
        {"year": 2027, "month": 6, "pillar": "丙午", "stemTenGod": "편관", "branchTenGod": "편관", "relations": ["일지 未와 午 육합"], "grade": "상", "period": "6/6~7/6"},
    ],
}
sp = api.build_prompt(saju_payload)
for needle in [
    "v69 직답 규칙", "첫 문장은 결론·방향부터", "단짠", "금기 행동 1개",
    "따뜻한 차 한 잔·거울 보며 미소·산책", "오늘 할 행동 1개",
    "[유리한 달·조심할 달 — 위 월별 월건 표에서 고른 것",
    "2027년 3월(癸卯) 기간 3/6~4/4 등급 상",
    "2027년 1월(壬寅) 기간 1/5~2/3 등급 주의",
    "2027년 ○월 ○일부터, ○○ 조건일 때 다시 생각해 보세요.",
]:
    check(f"사주 프롬프트에 「{needle[:34]}」 포함", needle in sp, sp[:0])

check("v72: 고정 라벨 '다시 보기 —'가 시스템 프롬프트·프롬프트에서 빠졌다",
      "다시 보기 —" not in api.TAROT_SYSTEM_PROMPT and "다시 보기 —" not in p and "다시 보기 —" not in sp)

if failures:
    print(f"FAIL — {len(failures)}건 실패 (통과 {passed}건)")
    for f in failures:
        print("  ✗", f)
    sys.exit(1)
print(f"PASS — {passed}건 모두 통과")
