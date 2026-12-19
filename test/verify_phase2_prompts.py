"""2단계 AI 프롬프트 연동 검증 — 오행 비율·신강약 근거·조후·용신·합화가 프롬프트에 실리는지.

실행: python3 test/verify_phase2_prompts.py
키 없이 build_*_prompt 만 확인한다.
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


def pct_sum(p):
    return sum(p.values())


def birthday(y, m, d, hour=12):
    return {
        "solar": {"year": y, "month": m, "day": d},
        "lunar": {"year": y - 1, "month": 12, "day": 1},
        "hour": hour,
        "hasTime": hour is not None,
    }


def cards():
    return [
        {"position": "지금의 결", "name": "은둔자", "nameEn": "The Hermit", "direction": "정방향", "meaning": "안으로 들어가 답을 찾는 자리"},
        {"position": "막히는 곳", "name": "펜타클 8", "nameEn": "Eight of Pentacles", "direction": "역방향", "meaning": "익숙한 일에 지쳐 있는 마음"},
        {"position": "나아갈 길", "name": "태양", "nameEn": "The Sun", "direction": "정방향", "meaning": "밝혀 놓으면 풀리는 자리"},
    ]


today = {
    "dateText": "2026년 12월 18일", "weekday": "금", "ganji": "丙寅", "ganjiKo": "병인",
    "stemChar": "丙", "branchChar": "寅", "stemElement": "화", "branchElement": "목",
    "animal": "호랑이", "stemTenGod": "편재", "branchTenGod": "식신",
    "reasons": ["일지 申와 寅 충"], "palaces": [{"target": "일지", "text": "申와 寅 충"}],
    "grade": "중", "score": 0.5, "level": "무난", "good": ["정리"], "avoid": ["큰 결정"],
    "lucky": {"color": "푸른색·초록", "direction": "동쪽"},
}

saju_1967 = {
    "pillarsText": "년 丁未 / 월 癸卯 / 일 壬申 / 시 庚子",
    "pillars": [
        {"position": "year", "text": "丁未", "stemTenGod": "정재", "branchTenGod": "정관", "stemElement": "화", "branchElement": "토"},
        {"position": "month", "text": "癸卯", "stemTenGod": "겁재", "branchTenGod": "상관", "stemElement": "수", "branchElement": "목"},
        {"position": "day", "text": "壬申", "stemTenGod": "비견", "branchTenGod": "편인", "stemElement": "수", "branchElement": "금"},
        {"position": "time", "text": "庚子", "stemTenGod": "편인", "branchTenGod": "겁재", "stemElement": "금", "branchElement": "수"},
    ],
    "elements": {"목": 1, "화": 1, "토": 1, "금": 2, "수": 3},
    "elementsPct": {"목": 13, "화": 13, "토": 12, "금": 25, "수": 37},
    "dayMaster": "壬", "dayMasterElement": "수",
    "tenGodCounts": {"비겁": 2, "식상": 1, "재성": 1, "관성": 1, "인성": 3},
    "strength": {
        "verdict": "중화", "supportPct": 49, "season": "봄", "monthElement": "목", "monthBranch": 3,
        "factors": {
            "deukryeong": {"score": 30, "label": "실령"},
            "deukji": {"score": 81, "label": "득지"},
            "deukse": {"score": 50, "label": "득세"},
        },
        "summary": "실령(30)·득지(81)·득세(50) → 중화 49%",
    },
    "yongsin": {
        "yongsin": ["목", "화"], "gisin": [], "huisin": ["금"],
        "note": "기운이 고르게 잡혀 있어 큰 약도 큰 병도 없습니다. 곁들이면 좋은 기운(희신)은 금입니다.",
        "why": "묘월 봄생으로 고르게 온화한 사주예요. 목(성장·시작) 기운이 힘이 돼요.",
        "priority": "eokbu",
        "eokbu": {"yongsin": ["목", "화"], "gisin": [], "verdict": "중화"},
        "johu": {
            "monthBranch": 3, "monthBranchKo": "묘", "monthElement": "목", "season": "봄",
            "climate": "온화", "primary": "금", "secondary": "화",
            "text": "봄기운이 한창 부푸는 달(묘월)에 태어난 사주예요. 금기운으로 넘치는 가지를 쳐 주고 불기운으로 따뜻함을 보태면 균형이 잡혀요.",
        },
        "yearGuide": {
            "year": 2026, "ganji": "丙午", "stemElement": "화", "branchElement": "화", "tone": "good",
            "text": "2026년(丙午년)은 내게 힘이 되는 화 기운이 들어오는 해예요.",
        },
    },
    "combinations": {
        "summary": [
            {"type": "천간합", "text": "丁壬 합(목)", "where": "년간·일간", "element": "목", "tone": "plus"},
            {"type": "천간충", "text": "丁癸 충", "where": "년간·월간", "element": "", "tone": "minus"},
            {"type": "반합", "text": "未卯 반합(목)", "where": "년지·월지", "element": "목", "tone": "plus"},
            {"type": "형", "text": "子卯 형", "where": "월지·시지", "element": "", "tone": "minus"},
        ],
    },
    "relations": [
        {"type": "천간합", "where": "년간-일간", "text": "丁壬 합"},
        {"type": "반합", "where": "년지-월지", "text": "未卯 반합(목)"},
    ],
    "shensha": [{"name": "천을귀인", "at": "일지", "text": "막힐 때 도움을 받습니다"}],
    "daewun": {
        "forward": True, "startAge": 8,
        "current": {"pillar": "己亥", "ages": "만 58~67세", "years": "2024~2033", "gods": "정관·편인"},
        "list": [{"pillar": "己亥", "ages": "만 58~67세", "gods": "정관·편인"}],
    },
}

saju_triad = {
    "pillarsText": "년 甲午 / 월 丁丑 / 일 乙酉 / 시 辛巳",
    "pillars": [
        {"position": "year", "text": "甲午", "stemTenGod": "겁재", "branchTenGod": "식신", "stemElement": "목", "branchElement": "화"},
        {"position": "month", "text": "丁丑", "stemTenGod": "식신", "branchTenGod": "편재", "stemElement": "화", "branchElement": "토"},
        {"position": "day", "text": "乙酉", "stemTenGod": "일간", "branchTenGod": "편관", "stemElement": "목", "branchElement": "금"},
        {"position": "time", "text": "辛巳", "stemTenGod": "편관", "branchTenGod": "상관", "stemElement": "금", "branchElement": "화"},
    ],
    "elements": {"목": 2, "화": 3, "토": 1, "금": 2, "수": 0},
    # elementsPct를 일부러 빼고 보낸다 — 서버가 개수에서 비율을 계산해야 한다
    "dayMaster": "乙", "dayMasterElement": "목",
    "tenGodCounts": {"비겁": 2, "식상": 2, "재성": 2, "관성": 2, "인성": 0},
    "strength": {"verdict": "신약", "supportPct": 19, "season": "겨울", "monthElement": "토", "monthBranch": 1},
    "yongsin": {
        "yongsin": ["화", "수"], "gisin": ["금", "토"], "huisin": ["목"],
        "note": "몸이 약한 사주라 따뜻한 화 기운이 약이 됩니다.",
        "why": "축월 겨울생으로 몸이 차가워지기 쉬운 사주예요. 화(온기·표현) 기운이 힘이 돼요.",
        "johu": {"monthBranch": 1, "monthBranchKo": "축", "season": "겨울", "climate": "한랭", "primary": "화", "secondary": "목", "text": "불기운으로 얼음을 풀어 주면 좋아요."},
        "yearGuide": {"year": 2026, "ganji": "丙午", "tone": "good", "text": "2026년(丙午년)은 내게 힘이 되는 화 기운이 들어오는 해예요."},
    },
    "combinations": {
        "summary": [
            {"type": "삼합", "text": "巳酉丑 삼합(금국)", "where": "월·일·시지", "element": "금", "tone": "plus"},
            {"type": "천간충", "text": "乙辛 충", "where": "일간·시간", "element": "", "tone": "minus"},
        ],
    },
    "relations": [],
    "shensha": [],
    "daewun": {"forward": False, "startAge": 5, "current": None, "list": []},
}

birth = birthday(1967, 3, 8, 23)
saju_payload = {
    "mode": "saju", "name": "나무", "gender": "male", "calendar": "solar", "readingYear": 2027,
    "birth": birth, "saju": saju_1967,
    "seun": {"year": 2027, "pillar": "丁未", "stemTenGod": "정재", "branchTenGod": "정관", "age": 60, "grade": "중", "relations": []},
    "months": [],
}
tarot_payload = {
    "mode": "tarot", "question": "지금 하는 일을 계속해도 될까요?", "topic": "job", "topicKey": "job",
    "topicLabel": "일·사업·이직", "modeLabel": "물음", "name": "나무", "readingYear": 2026,
    "birth": birth, "saju": saju_1967, "today": today, "cards": cards(),
}
today_payload = {
    "mode": "today", "name": "나무", "gender": "male", "birth": birth, "saju": saju_1967, "today": today,
}
gunghap_payload = {
    "mode": "gunghap", "relation": "love", "relationLabel": "연인·부부", "thisYear": 2026, "readingYear": 2027,
    "people": [
        {"role": "A", "name": "나무", "gender": "male", "zodiac": "양", "birth": birth, "saju": saju_1967,
         "seun": {"year": 2026, "pillar": "丙午", "stemTenGod": "편재", "branchTenGod": "정재", "relations": []}},
        {"role": "B", "name": "겨울님", "gender": "female", "zodiac": "개",
         "birth": birthday(1970, 12, 15, 10), "saju": {**saju_1967, "strength": {**saju_1967["strength"], "season": "겨울"}},
         "seun": {"year": 2026, "pillar": "丙午", "stemTenGod": "정인", "branchTenGod": "편인", "relations": []}},
    ],
    "gunghap": {
        "score": 68, "band": "fair",
        "stem": {"pairs": [], "hapElement": None, "viewOfB": "식신", "viewOfA": "정재", "flowAB": "give", "flowBA": "receive", "spouseA": True, "spouseB": False},
        "branches": {"day": ["巳申 반합(수)"], "sameDay": False, "rhythm": [], "year": [], "time": []},
        "triad": [], "fill": {"aToB": {"items": [], "sum": 0}, "bToA": {"items": [], "sum": 0}},
        "gisin": {"bForA": [], "aForB": []}, "cheoneul": {}, "charm": {}, "year": {"year": 2026, "aToB": [], "bToA": []},
    },
}

# --- 오행 비율 계산 ---------------------------------------------------------
for elements, expected in [
    ({"목": 1, "화": 1, "토": 1, "금": 2, "수": 3}, {"목": 13, "화": 13, "토": 12, "금": 25, "수": 37}),
    ({"목": 2, "화": 3, "토": 2, "금": 0, "수": 1}, {"목": 25, "화": 38, "토": 25, "금": 0, "수": 12}),
    ({"목": 0, "화": 2, "토": 4, "금": 1, "수": 1}, {"목": 0, "화": 25, "토": 50, "금": 13, "수": 12}),
    ({"목": 1, "화": 1, "토": 1, "금": 1, "수": 1}, {"목": 20, "화": 20, "토": 20, "금": 20, "수": 20}),
]:
    got = api._element_percentages(elements)
    check(f"_element_percentages {elements} → 합 100·기대값", pct_sum(got) == 100 and got == expected, got)

# --- build_prompt (사주 상세) ------------------------------------------------
prompt = api.build_prompt(saju_payload)
for needle in [
    "목 1개(13%)", "수 3개(37%)",
    "월지 실령(30)", "일지 득지(81)", "천간지지 득세(50)",
    "조후(계절 균형, 궁통보감): 묘월 봄 온화 → 금 먼저, 화 보조",
    "출생 계절 주의",
    "봄기운이 한창 부푸는 달(묘월)에 태어난 사주예요.",
    "희신(곁들이면 좋은 기운): 금",
    "왜 이 기운이 필요한가(쉬운 말): 묘월 봄생",
    "올해의 결: 2026년(丙午년)",
    "丁壬 합(목) — 목 기운으로 화 [년간·일간]",
    "未卯 반합(목) — 목 기운으로 화 [년지·월지]",
    "子卯 형 [월지·시지]",
]:
    check(f"saju 프롬프트에 「{needle}」 포함", needle in prompt, prompt[:0])
check("saju 프롬프트에 예전 형식의 합충 문구가 중복되지 않음", "丁壬 합 [년간-일간]" not in prompt)

# --- build_tarot_prompt (첫 화면 AI 통합 풀이) ------------------------------
tprompt = api.build_tarot_prompt(tarot_payload)
for needle in [
    "다섯 기운 분포(개수·비율 %): 목 1개(13%)",
    "기운이 센 편인지: 중화 (일간을 돕는 기운 49%) [월지 실령(30) · 일지 득지(81) · 천간지지 득세(50)]",
    "조후(계절 균형, 궁통보감): 묘월 봄 온화 → 금 먼저, 화 보조",
    "출생 계절 주의",
    "'지금은 봄철/여름/한겨울이라'처럼 현재 계절로 표현하지 말고",
    "왜 이 기운이 필요한가(쉬운 말): 묘월 봄생",
    "올해의 결: 2026년(丙午년)",
    "여덟 글자의 합화(천간합·삼합·방합·육합)와 충: 丁壬 합(목) — 목 기운으로 화 [년간·일간]",
]:
    check(f"tarot 프롬프트에 「{needle}」 포함", needle in tprompt, tprompt[:0])

# --- 삼합 + elementsPct 없이 보낸 경우(서버가 비율 계산) ---------------------
triad_prompt = api.build_tarot_prompt({**tarot_payload, "saju": saju_triad})
for needle in [
    "목 2개(25%)", "화 3개(38%)", "수 0개(0%)",
    "조후(계절 균형, 궁통보감): 축월 겨울 한랭 → 화 먼저, 목 보조",
    "여덟 글자의 합화(천간합·삼합·방합·육합)와 충: 巳酉丑 삼합(금국) — 금 기운으로 화 [월·일·시지]",
]:
    check(f"삼합 케이스 프롬프트에 「{needle}」 포함", needle in triad_prompt, triad_prompt[:0])

# --- build_today_prompt -----------------------------------------------------
today_prompt = api.build_today_prompt(today_payload)
for needle in ["오행 분포(개수·비율 %): 목 1개(13%)", "월지 실령(30)", "조후(계절 균형", "출생 계절 주의", "여덟 글자의 합화·충: 丁壬 합(목)", "왜 이 기운이 필요한가"]:
    check(f"today 프롬프트에 「{needle}」 포함", needle in today_prompt, today_prompt[:0])

# --- build_gunghap_prompt ---------------------------------------------------
gh_prompt = api.build_gunghap_prompt(gunghap_payload)
for needle in ["오행 분포(개수·비율 %): 목 1개(13%)", "월지 실령(30)", "조후(계절 균형", "출생 계절 주의", "여덟 글자의 합화(천간합·삼합·방합·육합)와 충: 丁壬 합(목) — 목 기운으로 화", "왜 이 기운이 필요한가"]:
    check(f"gunghap 프롬프트에 「{needle}」 포함", needle in gh_prompt, gh_prompt[:0])

# --- 2인 궁합 tarot(partner) ------------------------------------------------
partner_payload = {
    **tarot_payload,
    "partner": {
        "partner": {"saju": saju_triad, "birth": birthday(1955, 1, 24, 10), "gender": "male"},
        "partnerName": "삼합님", "relationLabel": "연인·부부",
        "compare": {"score": 68, "dayStem": ["甲己 합"], "dayBranch": [], "yearBranch": [], "timeBranch": [], "rhythm": [], "triad": [], "reasons": []},
    },
}
partner_prompt = api.build_tarot_prompt(partner_payload)
for needle in ["함께 보는 사람", "다섯 기운 분포(개수·비율 %): 목 2개(25%)", "조후(계절 균형", "출생 계절 주의", "巳酉丑 삼합(금국) — 금 기운으로 화"]:
    check(f"partner 프롬프트에 「{needle}」 포함", needle in partner_prompt, partner_prompt[:0])

# --- 예전 페이로드(새 필드 없음) 호환 ---------------------------------------
old_saju = {
    "pillars": saju_1967["pillars"], "elements": {"목": 2, "화": 2, "토": 2, "금": 1, "수": 1},
    "dayMaster": "辛", "dayMasterElement": "금", "tenGodCounts": {"비겁": 1, "식상": 1, "재성": 3, "관성": 2, "인성": 1},
    "strength": {"verdict": "신약", "supportPct": 38, "season": "봄", "monthElement": "목"},
    "yongsin": {"yongsin": ["금", "토"], "gisin": ["목"], "places": {"direction": "서쪽", "color": "흰색·은색"}, "note": "금·토가 균형을 잡아 줍니다"},
    "relations": [{"type": "육합", "where": "월지-일지", "text": "卯未 육합"}],
    "daewun": {"forward": True, "startAge": 8, "current": None, "list": []},
}
old_payload = {**saju_payload, "saju": old_saju}
old_prompt = api.build_prompt(old_payload)
check("예전 페이로드도 오류 없이 비율을 계산해 넣는다", "목 2개(25%)" in old_prompt and "卯未 육합" in old_prompt, old_prompt[:0])
check("예전 페이로드에는 없는 조후·희신 줄이 생기지 않는다", "조후(계절 균형" not in old_prompt)
check("예전 페이로드에는 출생 계절 주의 줄도 생기지 않는다", "출생 계절 주의" not in old_prompt)

# --- 신년운세(2027) 타로 프롬프트에도 출생 계절 주의 줄이 들어간다 ---------------
newyear_prompt = api.build_tarot_prompt({
    **tarot_payload, "topicKey": "newyear", "topicLabel": "2027 신년운세",
    "newyear": {"year": 2027, "age": 60, "sewun": {"pillarText": "丁未"}, "best": [], "caution": [],
                "goodDays": [], "cautionDays": [], "months": [], "tips": []},
})
for needle in ["출생 계절 주의", "2027 정미년 신년운세"]:
    check(f"신년운세 프롬프트에 「{needle}」 포함", needle in newyear_prompt, newyear_prompt[:0])

# --- 시스템 프롬프트에도 같은 규칙이 들어간다 ------------------------------------
for label, system in (
    ("SYSTEM_PROMPT", api.SYSTEM_PROMPT),
    ("GUNGHAP_SYSTEM_PROMPT", api.GUNGHAP_SYSTEM_PROMPT),
    ("TODAY_SYSTEM_PROMPT", api.TODAY_SYSTEM_PROMPT),
    ("TAROT_SYSTEM_PROMPT", api.TAROT_SYSTEM_PROMPT),
):
    check(f"{label}에 출생 계절·현재 계절 구분 규칙 포함",
          "조후·월지의 계절" in system and "지금의 실제 계절이나 날짜가 아닙니다" in system
          and "태어난 사주라" in system, system[-120:])

if failures:
    print(f"FAIL — {len(failures)}건 실패 (통과 {passed}건)")
    for f in failures:
        print("  ✗", f)
    sys.exit(1)
print(f"PASS — {passed}건 모두 통과")
