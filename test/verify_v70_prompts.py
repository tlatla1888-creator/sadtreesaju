"""v70 전 메뉴 직답·근거 필수 프롬프트 검증.

실행: python3 test/verify_v70_prompts.py
키 없이 프롬프트 조립·정규화만 확인한다.

확인 범위
  · 4개 빌더(build_prompt·build_today_prompt·build_gunghap_prompt·build_tarot_prompt)에
    모든 설명 [왜 그런지: …] 근거 필수 · 근거 꾸며내기 금지 · 현실 확인 기준 · 모순 금지 ·
    금지어 확대 · 답의 순서 고정 · 근거 말투(쉬운 말 세트·일상 번역) 규칙이 모두 들어가는지
  · 오늘의 운세 첫 3줄 직답(점수/좋은 날·무난한 날·조심할 날, 돈, 방향, 피할 행동, 오늘 할 행동)
  · 궁합 첫 3줄 직답(관계 판정, 부딪히는 포인트, 현실 행동, 조심할 말/타이밍)
  · 서버 고정 제목 덮어쓰기(모델이 '건ネ는'을 보내도 '건네는')
  · 월운 2027-01-05 시작일·끝일 경계 문구(조심할 달의 시작일을 '지나간 뒤'로 오독 방지)
  · v68 출생 계절 규칙·v69 상투어/직답 규칙·모델/thinking 설정 유지, sw.js v70
  · 보완(루카 코드리뷰): _today_verdict() 우선순위 분리(level → grade → score)와 충돌 조합·경계값,
    [우선순위] 판정은 분명하게, 말투는 따뜻하게 규칙, 오늘의 운세 첫 문단(판정+핵심 근거)과
    바로 다음 문단(돈·방향·피할 행동·오늘 할 행동) 가독성 분리
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "api"))
import saju as api  # noqa: E402

failures = []
passed = 0


def check(name, ok, detail=""):
    global passed
    if ok:
        passed += 1
    else:
        failures.append(f"{name}{' — ' + str(detail) if detail else ''}")


def check_forbidden(target, label, phrase, rule="쓰지 않습니다"):
    """금지어가 '…쓰지 않습니다/금지' 문맥의 줄에 들어 있는지."""
    lines = [ln for ln in target.splitlines() if phrase in ln]
    ok = bool(lines) and any((rule in ln or "금지" in ln) for ln in lines)
    check(f"{label}: 금지어 '{phrase}' 규제 문구", ok, (lines[:1] or "해당 줄 없음"))


# ---------------------------------------------------------------------------
# 공통 픽스처 (1967-03-08 辛未일간, 시각 모름)
# ---------------------------------------------------------------------------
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
        "why": "묘월 봄생으로 온화한 사주예요. 금(단단함) 기운이 힘이 돼요.",
        "places": {"direction": "서쪽", "color": "흰색·은색"},
        "johu": {
            "monthBranch": 2, "monthBranchKo": "묘", "monthElement": "목", "season": "봄",
            "climate": "온화", "primary": "금", "secondary": "화",
            "text": "봄기운이 한창 부푸는 달(묘월)에 태어난 사주예요. 금기운으로 넘치는 가지를 쳐 주면 균형이 잡혀요.",
        },
        "yearGuide": {"year": 2026, "ganji": "丙午", "tone": "caution", "text": "2026년(丙午년)은 조심할 화 기운이 들어오는 해예요."},
    },
    "combinations": {"summary": [{"type": "천간충", "text": "丁癸 충", "where": "년간·월간"}]},
    "daewun": {"current": {"pillar": "丁酉", "ages": "만 51~60세", "years": "2018~2027", "gods": "편관·비견"}},
    "shensha": [{"name": "천을귀인", "at": "일지", "text": "막힐 때 도움을 받습니다"}],
    "jobType": {"patterns": [{"name": "직장형", "share": 38}], "primary": {"name": "직장형", "share": 38, "summary": "맡은 일을 해내는 결", "jobs": "관리·기획"}},
    "familyPalaces": [{"key": "day", "name": "배우자 자리", "char": "未", "plain": "기대는 만큼 베풀어야 균형이 맞습니다"}],
    "agePhases": [],
}

today = {
    "dateText": "2026년 12월 19일", "weekday": "토", "ganji": "丁卯", "ganjiKo": "정묘",
    "stemChar": "丁", "branchChar": "卯", "stemElement": "화", "branchElement": "목",
    "animal": "토끼", "stemTenGod": "편관", "branchTenGod": "편재",
    "grade": "중", "score": 0.5, "level": "무난",
    "good": ["정리", "서류 제출"], "avoid": ["큰 결정", "충동 지출"],
    "lucky": {"color": "푸른색·초록", "direction": "동쪽"},
    "reasons": ["일지 未와 卯 반합(목)"],
    "palaces": [{"target": "일지", "text": "未와 卯 반합(목)"}],
}

# 2027년 1월(辛丑) 조심할 달 — 시작일 2027-01-05, 끝일 2027-02-03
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
            {"month": 11, "pillar": "辛亥", "periodText": "11월 8일~12월 6일", "fitLabel": "아주 좋아요"},
        ],
        "caution": [
            {"month": 1, "pillar": "辛丑", "periodText": "1월 5일~2월 3일", "fitLabel": "조심하세요"},
            {"month": 12, "pillar": "壬子", "periodText": "12월 7일~1월 5일", "fitLabel": "조심하세요"},
        ],
        "months": [{"month": 1, "fitLabel": "조심하세요"}, {"month": 3, "fitLabel": "아주 좋아요"}],
    },
}

tarot_payload = {
    "mode": "tarot",
    "question": "전세 만기가 다가오는데 지금 옮기는 게 나을까요, 아니면 1년만 더 연장하는 게 나을까요?",
    "topic": "contract", "topicKey": "contract", "topicLabel": "계약·문서·이사", "modeLabel": "물음",
    "readingYear": 2026, "birth": birth, "saju": saju, "today": today, "cards": cards,
    "monthly": monthly,
}
tarot_topic_today = {
    **tarot_payload, "question": "", "topic": "today", "topicKey": "today",
    "topicLabel": "오늘 운세", "modeLabel": "오늘 운세",
}
tarot_topic_today_preset = {
    **tarot_topic_today, "question": "오늘 하루의 흐름과 조심할 점은 무엇일까요?", "modeLabel": "물음",
}
tarot_topic_money = {
    **tarot_payload, "question": "", "topic": "money", "topicKey": "money",
    "topicLabel": "돈·재물", "modeLabel": "돈·재물",
}

saju_payload = {
    "mode": "saju", "name": "나무", "gender": "male", "calendar": "solar", "readingYear": 2027,
    "birth": birth, "saju": saju,
    "seun": {"year": 2027, "pillar": "丁未", "stemTenGod": "편관", "branchTenGod": "편인", "age": 60, "grade": "중", "relations": []},
    "months": [
        {"year": 2027, "month": 1, "pillar": "壬寅", "stemTenGod": "정인", "branchTenGod": "정재", "relations": [], "grade": "주의", "period": "1/5~2/3"},
        {"year": 2027, "month": 3, "pillar": "癸卯", "stemTenGod": "편재", "branchTenGod": "상관", "relations": [], "grade": "상", "period": "3/6~4/4"},
    ],
}

today_payload = {
    "mode": "today", "name": "나무", "gender": "male", "birth": birth, "saju": saju, "today": today,
}

gunghap_payload = {
    "mode": "gunghap", "relation": "love", "relationLabel": "연인·부부", "thisYear": 2026, "readingYear": 2027,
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

partner_payload = {
    **tarot_payload,
    "partner": {
        "partner": {"saju": saju, "birth": birth, "gender": "male"},
        "partnerName": "별님", "relationLabel": "연인·부부",
        "compare": {"score": 68, "dayStem": ["甲己 합"], "dayBranch": [], "yearBranch": [], "timeBranch": [], "rhythm": [], "triad": [], "reasons": []},
    },
}

prompts = {
    "build_prompt": api.build_prompt(saju_payload),
    "build_today_prompt": api.build_today_prompt(today_payload),
    "build_gunghap_prompt": api.build_gunghap_prompt(gunghap_payload),
    "build_tarot_prompt(자유 질문)": api.build_tarot_prompt(tarot_payload),
    "build_tarot_prompt(오늘 운세/질문 없음)": api.build_tarot_prompt(tarot_topic_today),
    "build_tarot_prompt(오늘 운세/프리셋 질문)": api.build_tarot_prompt(tarot_topic_today_preset),
    "build_tarot_prompt(돈·재물/질문 없음)": api.build_tarot_prompt(tarot_topic_money),
    "build_tarot_prompt(2인 궁합)": api.build_tarot_prompt(partner_payload),
}

# ---------------------------------------------------------------------------
# 1. 4개 빌더 공통 v70 규칙
# ---------------------------------------------------------------------------
COMMON_RULES = [
    ("모든 설명 이유·근거", "모든 설명마다 이유를 반드시 세트로 붙입니다"),
    ("v71 자연어 이유 규칙", "대괄호 태그나 '왜 그런지' 같은 라벨을 붙이지 말고"),
    ("v71 이유를 한 문장 안에", "자연스러운 한 문장 안에 이유를 녹여 쓰세요"),
    ("이유·근거 필수", "이유·근거 필수"),
    ("근거 꾸며내기 금지", "근거 꾸며내기 금지"),
    ("모르면 모른다고", "이 정보만으로는 판단하기 어렵다"),
    ("월운만 있을 때 길일·흉일 금지", "'길일'·'흉일'"),
    ("일진 없는 날 지어내기 금지", "일진(오늘의 간지)이 없는 날의 십성·합충을 만들어 쓰지 않습니다"),
    ("현실 확인 기준", "현실 확인 기준"),
    ("원금 보장 문구 단정 금지", "원금 보장 문구가 있으면 안전하다"),
    ("서면 약속 비보장", "서면 약속"),
    ("손실 부담 확인", "손실 부담"),
    ("원금 회수 조건", "원금 회수"),
    ("상대 신원 확인", "신원"),
    ("모순 금지", "모순 금지"),
    ("모순 예시(연락)", "먼저 연락하지 말라"),
    ("모순 예시(안부 문자)", "안부 문자를 보내세요"),
    ("답의 순서 고정", "답의 순서 고정"),
    ("순서 ① 한 줄 판정", "① 한 줄 판정 → ② 근거 1~2개"),
    ("순서 ③ 현실 해석+If-Then", "현실 해석 + 방향 전환 조건"),
    ("순서 ④ 오늘 할 일&피할 행동", "오늘 할 일 1개 & 피할 행동 1개(각각 근거 이유 병기)"),
    ("순서 ⑤ 따뜻한 마무리", "결론을 흐리지 않는 따뜻한 마무리"),
    ("근거 말투 한 문장 세트", "한 문장 세트"),
    ("근거 말투 일상 번역", "일상 번역"),
    ("근거 말투 쉬운 말", "쉬운 말"),
]

for label, prompt in prompts.items():
    for rule_name, needle in COMMON_RULES:
        check(f"{label}: {rule_name} 「{needle[:26]}」", needle in prompt, prompt[:0])
    for phrase in ("차 한 잔", "마음을 다독여", "서 계시네요", "흐름을 보세요", "신중히 판단하세요", "좋은 기운이 들어옵니다"):
        check_forbidden(prompt, label, phrase)
    no_fab_lines = [ln for ln in prompt.splitlines() if "지어내지" in ln and "방위" in ln and "날짜" in ln and "수치" in ln]
    check(f"{label}: 계산값 밖 방위·날짜·수치 지어내기 금지", bool(no_fab_lines), prompt[:0])

# 시스템 프롬프트 4종에도 같은 규칙
for label, system in (
    ("SYSTEM_PROMPT", api.SYSTEM_PROMPT),
    ("GUNGHAP_SYSTEM_PROMPT", api.GUNGHAP_SYSTEM_PROMPT),
    ("TODAY_SYSTEM_PROMPT", api.TODAY_SYSTEM_PROMPT),
    ("TAROT_SYSTEM_PROMPT", api.TAROT_SYSTEM_PROMPT),
):
    for rule_name, needle in (
        ("v71 자연어 이유 규칙", "대괄호 태그나 '왜 그런지' 같은 라벨을 붙이지 말고"),
        ("v71 간지 경계 가드", "v71 연·월 간지 경계 가드"),
        ("근거 꾸며내기 금지", "근거 꾸며내기 금지"),
        ("이 정보만으로는 판단하기 어렵다", "이 정보만으로는 판단하기 어렵다"),
        ("원금 보장 단정 금지", "원금 보장 문구가 있으면 안전하다"),
        ("모순 금지", "모순 금지"),
        ("답의 순서 고정", "답의 순서 고정"),
        ("근거 말투 한 문장 세트", "한 문장 세트"),
        ("일상 번역", "일상 번역"),
    ):
        check(f"{label}: {rule_name}", needle in system, system[:0])
    for phrase in ("차 한 잔", "마음을 다독여", "서 계시네요", "흐름을 보세요", "신중히 판단하세요", "좋은 기운이 들어옵니다"):
        check_forbidden(system, label, phrase)
    # v68 출생 계절 규칙 유지
    check(f"{label}: v68 출생 계절 구분 규칙 유지",
          "조후·월지의 계절" in system and "지금의 실제 계절이나 날짜가 아닙니다" in system and "태어난 사주라" in system,
          system[-160:])

# ---------------------------------------------------------------------------
# 2. 오늘의 운세 — 첫 3줄 직답
# ---------------------------------------------------------------------------
tp = prompts["build_today_prompt"]
for needle in (
    "한 줄 판정(계산값): 무난한 날",
    "첫 3줄 직답(오늘의 운세)",
    "좋은 날 / 무난한 날 / 조심할 날",
    "돈을 써도 되는 날인지 아껴야 하는 날인지",
    "유리한 방향",
    "피할 행동 1개",
    "오늘 바로 할 행동 1개",
    "오늘의 행운 — 색: 푸른색·초록 / 방위: 동쪽",
    "하면 좋은 일(계산값): 정리 · 서류 제출",
    "피할 일(계산값): 큰 결정 · 충동 지출",
):
    check(f"오늘의 운세 프롬프트에 「{needle[:30]}」 포함", needle in tp, tp[:0])
check("오늘의 운세: 계산된 방위(동쪽) 말고 다른 방위를 덧붙이지 않겠다고 명시",
      "적힌 것만" in tp or "값만" in tp, tp[:0])

# 화면 표기 → 한 줄 판정 매핑
for sample, expected in (
    ({"level": "좋은 날", "grade": "길", "score": 3.5}, "좋은 날"),
    ({"level": "무난히 좋은 날", "grade": "조금 좋음", "score": 1.8}, "좋은 날"),
    ({"level": "평범한 날", "grade": "평범", "score": 0.2}, "무난한 날"),
    ({"level": "무난"}, "무난한 날"),
    ({"level": "살짝 조심할 날", "grade": "약간 주의", "score": -1.2}, "조심할 날"),
    ({"level": "조심할 날", "grade": "조심", "score": -2.8}, "조심할 날"),
    ({"score": 2.0}, "좋은 날"),
    ({"score": -1.5}, "조심할 날"),
    ({}, ""),
):
    got = api._today_verdict(sample)
    check(f"_today_verdict({sample}) → {expected!r}", got == expected, got)

# ---------------------------------------------------------------------------
# 2-b. v70 보완 — _today_verdict() 우선순위 분리 (level → grade → score)
#   기존에는 level과 grade를 한 문자열로 합쳐 키워드를 찾아, 화면 표기('평범한 날')와
#   등급('길')이 다르면 다른 쪽 단어가 판정을 덮어썼다. 이제 level만 먼저 독립 판정한다.
# ---------------------------------------------------------------------------
for sample, expected in (
    # ① 화면 표기 level이 먼저 — grade·score와 충돌해도 level이 이긴다
    ({"level": "평범한 날", "grade": "길", "score": 3.0}, "무난한 날"),
    ({"level": "조심할 날", "grade": "길", "score": 3.0}, "조심할 날"),
    ({"level": "좋은 날", "grade": "주의", "score": -2.0}, "좋은 날"),
    ({"level": "무난히 좋은 날", "grade": "조심"}, "좋은 날"),
    ({"level": "살짝 조심할 날", "grade": "길"}, "조심할 날"),
    ({"level": "천간이 지지를 돕는 좋은 날이에요", "grade": "주의"}, "좋은 날"),
    ({"level": "조심이 필요한 날이에요", "grade": "길"}, "조심할 날"),
    ({"level": "평범하고 무난한 날이에요", "grade": "길"}, "무난한 날"),
    # ② level이 비어 있을 때만 grade
    ({"level": "", "grade": "길"}, "좋은 날"),
    ({"level": "", "grade": "조금 좋음"}, "좋은 날"),
    ({"level": "", "grade": "평범"}, "무난한 날"),
    ({"level": "", "grade": "약간 주의"}, "조심할 날"),
    ({"level": "", "grade": "조심"}, "조심할 날"),
    ({"level": "", "grade": "상"}, "좋은 날"),
    ({"level": "", "grade": "중"}, "무난한 날"),
    ({"level": "", "grade": "주의"}, "조심할 날"),
    ({"level": None, "grade": "길"}, "좋은 날"),
    ({"level": "   ", "grade": "길"}, "좋은 날"),
    # ③ 둘 다 없거나 해석 불가일 때만 숫자형 score (기존 기준 유지: >=1.4 좋은 날, <=-1.0 조심할 날)
    ({"level": "", "grade": "", "score": 80}, "좋은 날"),
    ({"level": "", "grade": "", "score": 55}, "좋은 날"),
    ({"level": "", "grade": "", "score": 30}, "좋은 날"),
    ({"level": "", "grade": "", "score": 1.4}, "좋은 날"),
    ({"level": "", "grade": "", "score": 1.39}, "무난한 날"),
    ({"level": "", "grade": "", "score": 0.2}, "무난한 날"),
    ({"level": "", "grade": "", "score": -0.99}, "무난한 날"),
    ({"level": "", "grade": "", "score": -1.0}, "조심할 날"),
    ({"level": "", "grade": "", "score": -2.5}, "조심할 날"),
    # 경계값 — 예상 밖 문자열·None·숫자형 문자열
    ({"level": "알 수 없는 표기", "grade": "길"}, "좋은 날"),
    ({"level": "알 수 없는 표기", "grade": ""}, ""),
    ({"level": "알 수 없는 표기", "grade": "", "score": 0.2}, "무난한 날"),
    ({"level": "80", "grade": "길"}, "좋은 날"),
    ({"level": 80, "grade": "", "score": 0.2}, "무난한 날"),
    ({"level": None, "grade": None, "score": None}, ""),
    ({"level": "", "grade": "???"}, ""),
    ({"level": "", "grade": "", "score": "2.0"}, "좋은 날"),
    ({"level": "", "grade": "", "score": "-1.5"}, "조심할 날"),
    ({"level": "", "grade": "", "score": "0.2"}, "무난한 날"),
    ({"level": "", "grade": "", "score": "점수없음"}, ""),
    ({"level": "", "grade": "", "score": True}, ""),
    ({"score": float("nan")}, ""),
):
    got = api._today_verdict(sample)
    check(f"_today_verdict 우선순위/경계 {sample} → {expected!r}", got == expected, got)
check("_today_verdict(None) → ''", api._today_verdict(None) == "", api._today_verdict(None))
# 5월 초 기존 합산 방식의 대표적 오염 사례: level='평범한 날' + grade='길'은 이제 무난한 날
check("충돌 조합(평범한 날+길)은 더 이상 '좋은 날'로 덮이지 않는다",
      api._today_verdict({"level": "평범한 날", "grade": "길", "score": 3.0}) == "무난한 날", "")

# ---------------------------------------------------------------------------
# 2-c. v70 보완 — [우선순위] 판정은 분명하게, 말투는 따뜻하게 + 오늘의 운세 가독성 분리
# ---------------------------------------------------------------------------
for label, system in (
    ("SYSTEM_PROMPT", api.SYSTEM_PROMPT),
    ("GUNGHAP_SYSTEM_PROMPT", api.GUNGHAP_SYSTEM_PROMPT),
    ("TODAY_SYSTEM_PROMPT", api.TODAY_SYSTEM_PROMPT),
    ("TAROT_SYSTEM_PROMPT", api.TAROT_SYSTEM_PROMPT),
):
    check(f"{label}: [우선순위] 판정은 분명하게, 말투는 따뜻하게 규칙",
          "[우선순위] 판정은 분명하게, 말투는 따뜻하게" in system, system[-240:])
    check(f"{label}: 우선순위 예시('지금은 지출을 미루는 쪽이 유리해요')",
          "지금은 지출을 미루는 쪽이 유리해요" in system, system[-240:])
    check(f"{label}: 공격적인 명령조만 회피 명시",
          "공격적인 명령조" in system, system[-240:])
check("TODAY_SYSTEM_PROMPT: 기존 다정한 권유형 규칙을 지우지 않고 우선순위를 명시",
      "다정한 권유형으로 씁니다" in api.TODAY_SYSTEM_PROMPT and "이 말투 규칙보다 [우선순위]" in api.TODAY_SYSTEM_PROMPT,
      api.TODAY_SYSTEM_PROMPT[:0])
check("GUNGHAP_SYSTEM_PROMPT: 기존 다정한 권유형 규칙 유지 + 우선순위 명시",
      "다정한 권유형으로 씁니다" in api.GUNGHAP_SYSTEM_PROMPT and "이 말투 규칙보다 [우선순위]" in api.GUNGHAP_SYSTEM_PROMPT,
      api.GUNGHAP_SYSTEM_PROMPT[:0])

for needle in (
    "첫 문단은 첫 두세 문장만으로 ① 핵심 판정 ② 핵심 근거 1개까지만 담고",
    "바로 다음 문단에서 오늘 챙길 것을 한 줄씩 나누어 담습니다",
):
    check(f"V70_TODAY_FIRST3 가독성 분리: 「{needle[:30]}」", needle in api.V70_TODAY_FIRST3, api.V70_TODAY_FIRST3[:0])
check("오늘의 운세 프롬프트: 첫 문단은 판정+핵심 근거 1개, 바로 다음 문단에 돈·방향·행동 분리",
      "첫 문단(2~3문장)은 핵심 판정과 핵심 근거 1개까지만" in tp and "둘째 문단은 오늘 챙길 것을 한 줄씩" in tp, tp[:0])
check("오늘의 운세 프롬프트: 예전처럼 첫 세 문장에 다섯 가지를 몰아넣지 않는다",
      "첫 세 문장 안에 다음 다섯 가지를 모두 담습니다" not in tp
      and "첫 세 문장 안에 다음 다섯 가지를 모두 담습니다" not in api.V70_TODAY_FIRST3, tp[:0])
check("오늘의 운세 프롬프트: 판정 단어를 첫 문단 첫 문장에 인용",
      "그 단어를 첫 문단 첫 문장에 그대로 인용합니다" in tp, tp[:0])
check("TODAY_SYSTEM_PROMPT: 첫 두세 문장 판정+근거, 다음 문단 행동 규칙 포함",
      "첫 두세 문장만으로 ① 핵심 판정 ② 핵심 근거 1개" in api.TODAY_SYSTEM_PROMPT
      and "바로 다음 문단에서 오늘 챙길 것을 한 줄씩" in api.TODAY_SYSTEM_PROMPT, api.TODAY_SYSTEM_PROMPT[:0])
for label in ("build_tarot_prompt(오늘 운세/질문 없음)", "build_tarot_prompt(오늘 운세/프리셋 질문)"):
    p = prompts[label]
    check(f"{label}: 첫 문단 첫 두세 문장 = 판정+핵심 근거 1개 분리",
          "첫 문단 첫 두세 문장은" in p and "핵심 근거 1개" in p, p[:0])
    check(f"{label}: 바로 다음 문단에 돈·방향·피할 행동·오늘 할 행동 한 줄씩",
          "바로 다음 문단에서" in p and "한 줄씩 나누어" in p, p[:0])
check("TAROT_SYSTEM_PROMPT: 오늘의 운세 첫 두세 문장·다음 문단 분리 규칙",
      "'오늘의 운세'(today) 주제면 첫 문단 첫 두세 문장은" in api.TAROT_SYSTEM_PROMPT
      and "바로 다음 문단에서 돈을 써도 되는지/아껴야 하는지" in api.TAROT_SYSTEM_PROMPT, api.TAROT_SYSTEM_PROMPT[:0])
check("TOPIC_GUIDE['today']: 첫 두세 문장 판정+근거, 다음 문단 돈·방향·행동 분리",
      "첫 문단 첫 두세 문장은" in api.TOPIC_GUIDE["today"]
      and "바로 다음 문단에서" in api.TOPIC_GUIDE["today"] and "한 줄씩 나누어" in api.TOPIC_GUIDE["today"],
      api.TOPIC_GUIDE["today"][:0])

# 타로 모드 '오늘의 운세' 버튼(질문 없음·프리셋 질문 모두)
for label in ("build_tarot_prompt(오늘 운세/질문 없음)", "build_tarot_prompt(오늘 운세/프리셋 질문)"):
    p = prompts[label]
    for needle in (
        "이번 주제는 '오늘의 운세'(today)",
        "한 줄 판정(계산값): 무난한 날",
        "좋은 날 / 무난한 날 / 조심할 날",
        "돈을 써도 되는 날인지 아껴야 하는 날인지",
        "오늘의 행운 — 색: 푸른색·초록 / 방위: 동쪽",
        "피할 행동 1개와 오늘 바로 할 행동 1개",
        "오늘 하루의 운세입니다",
    ):
        check(f"{label}: 「{needle[:30]}」", needle in p, p[:0])

# 질문 없는 돈·재물 버튼 — 질문이 없어도 첫 3줄 직답·주제 지침
pm = prompts["build_tarot_prompt(돈·재물/질문 없음)"]
check("질문 없는 주제 버튼: 첫 3줄 직답 규칙 유지", "질문이 없어도 첫 문단 첫 세 문장" in pm and "첫 3줄 직답" in pm, pm[:0])
check("질문 없는 주제 버튼: 주제 지침(돈) 포함", "'지금 흐름에선 거절" in pm or "거절(또는 진행)" in pm, pm[:0])

# ---------------------------------------------------------------------------
# 3. 궁합 — 첫 3줄 직답
# ---------------------------------------------------------------------------
gh = prompts["build_gunghap_prompt"]
for needle in (
    "첫 3줄 직답(궁합)",
    "둘의 관계 한 줄 판정",
    "가장 부딪히는 포인트 1개",
    "맞춰 가는 현실 행동 1개",
    "조심할 말/타이밍 1개",
    "계산된 점수·밴드",
    "계산값의 실제 글자를 이유가 담긴 자연스러운 문장 안에 붙입니다",
):
    check(f"궁합 프롬프트에 「{needle[:30]}」 포함", needle in gh, gh[:0])

pt = prompts["build_tarot_prompt(2인 궁합)"]
for needle in (
    "이번 풀이는 두 사람의 궁합입니다",
    "둘의 관계 한 줄 판정",
    "가장 부딪히는 포인트 1개",
    "맞춰 가는 현실 행동 1개",
    "조심할 말/타이밍 1개",
):
    check(f"타로 2인 궁합 프롬프트에 「{needle[:30]}」 포함", needle in pt, pt[:0])

# ---------------------------------------------------------------------------
# 4. 서버 고정 제목 덮어쓰기 — 모델 title 오타('건ネ는') 차단
# ---------------------------------------------------------------------------
garbled = {
    "sections": [
        {"key": "mirror", "title": "마음의 거울ネ", "body": "본문"},
        {"key": "weather", "title": "현실의 날씨 — 잘못된 제목", "body": "본문"},
        {"key": "step", "title": "두 거울이 건ネ는 한 걸음", "body": "본문"},
    ]
}
secs, _ = api.normalize(garbled, api.TAROT_SECTION_KEYS)
titles = {s["key"]: s["title"] for s in secs}
check("normalize: step 모델 제목 '건ネ는' → 서버 상수 '건네는'", titles.get("step") == "두 거울이 건네는 한 걸음", titles)
check("normalize: mirror 모델 제목 오타 → 서버 상수", titles.get("mirror") == "마음의 거울 — 카드가 비추는 지금", titles)
check("normalize: weather 모델 제목 무시 → 서버 상수", titles.get("weather") == "현실의 날씨 — 사주가 보여 주는 배경", titles)
check("_fix_typos('건ネ는') → '건네는'", api._fix_typos("두 거울이 건ネ는 한 걸음") == "두 거울이 건네는 한 걸음", api._fix_typos("건ネ는"))

# 오늘·궁합·사주 고정 제목도 모델 title로 바뀌지 않는다
today_secs, _ = api.normalize({"sections": [{"key": "total", "title": "오늘의 총운 네", "body": "본문"}]}, api.TODAY_SECTION_KEYS)
check("normalize: 오늘의 운세 제목 서버 고정", today_secs and today_secs[0]["title"] == "오늘의 총운", today_secs[:1])
gh_secs, _ = api.normalize({"sections": [{"key": "total", "title": "궁합 총평 건ネ", "body": "본문"}]}, api.GUNGHAP_SECTION_KEYS)
check("normalize: 궁합 제목 서버 고정", gh_secs and gh_secs[0]["title"] == "궁합 총평과 조화 포인트", gh_secs[:1])
saju_secs, _ = api.normalize({"sections": [{"key": "wealth", "title": "재물운 ネ", "body": "본문"}]}, api.SECTION_KEYS)
check("normalize: 사주 제목 서버 고정", saju_secs and saju_secs[0]["title"] == "재물운", saju_secs[:1])

for const_name, const in (
    ("TAROT_SECTION_KEYS", api.TAROT_SECTION_KEYS),
    ("TODAY_SECTION_KEYS", api.TODAY_SECTION_KEYS),
    ("GUNGHAP_SECTION_KEYS", api.GUNGHAP_SECTION_KEYS),
    ("SECTION_KEYS", api.SECTION_KEYS),
):
    kana = [t for _, t in const if re.search(r"[\u30a0-\u30ff]", t)]
    check(f"{const_name} 서버 제목에 가타카나 없음", not kana, kana)
check("_tarot_section_titles(신년운세) → NEWYEAR_SECTION_TITLES",
      api._tarot_section_titles({"topicKey": "newyear"}) == api.NEWYEAR_SECTION_TITLES, "")
check("_tarot_section_titles(일반) → TAROT_SECTION_KEYS",
      api._tarot_section_titles({"topicKey": "today"})["step"] == "두 거울이 건네는 한 걸음", "")

# ---------------------------------------------------------------------------
# 5. 월운 2027-01-05 경계 문구
# ---------------------------------------------------------------------------
mb = api._monthly_block(monthly)
for needle in (
    "앞 날짜=기간 시작일, 뒤 날짜=기간 끝일",
    "2027년 1월(辛丑) 조심할 달 '조심하세요' 기간: 시작일 2027-01-05 ~ 끝일 2027-02-03",
    "2027-01-05는 이 기간이 시작되는 날이며 '지나간 뒤'가 아닙니다",
    "이 기간이 지나간 뒤는 2027-02-03 다음 날부터입니다",
    "'기간 M월 D일~M월 D일'은 시작일~끝일입니다",
    "앞 날짜(시작일)를 '조심할 달이 지나간 뒤'로 읽지 말고",
    "시작일과 끝일을 뒤집지 않습니다",
    "특정 날짜를 '길일'·'흉일'로 찍거나 없는 합충·일진·용신을 지어내지 않습니다",
    "없는 달·날짜를 새로 만들지 않습니다",
):
    check(f"_monthly_block에 「{needle[:34]}」 포함", needle in mb, mb[:200])

tq = prompts["build_tarot_prompt(자유 질문)"]
for needle in (
    "시작일 2027-01-05 ~ 끝일 2027-02-03",
    "2027-01-05는 이 기간이 시작되는 날이며 '지나간 뒤'가 아닙니다",
    "월운에 있는 것은 달(기간)·등급·기간 날짜뿐이므로 특정 날짜를 '길일'·'흉일'로 찍거나",
    "앞 날짜=기간 시작일, 뒤 날짜=기간 끝일",
):
    check(f"타로 프롬프트에 월운 경계 문구 「{needle[:30]}」", needle in tq, tq[:0])

mp_text = api._months_pick_text(saju_payload["months"])
for needle in ("기간 읽기", "시작일~끝일", "특정 날짜를 길일·흉일로 찍지 않습니다"):
    check(f"_months_pick_text에 「{needle}」", needle in mp_text, mp_text[:200])
check("사주 프롬프트에 기간 읽는 법 포함", "기간 읽는 법" in prompts["build_prompt"] and "시작일~끝일" in prompts["build_prompt"], "")

# ---------------------------------------------------------------------------
# 6. v68·v69 기존 규칙 보존 + 런타임 설정
# ---------------------------------------------------------------------------
check("SYSTEM_PROMPT: v69 직답 규칙 유지", "v69 직답 규칙" in prompts["build_prompt"] and "첫 문장은 결론·방향부터" in prompts["build_prompt"], "")
check("SYSTEM_PROMPT: 상투어 금지 유지", "'따뜻한 차 한 잔'" in api.SYSTEM_PROMPT and "거울 보며 미소" in api.SYSTEM_PROMPT and "산책하며 바라보기" in api.SYSTEM_PROMPT, "")
check("TAROT_SYSTEM_PROMPT: 1장=진짜 원인 / 2장=놓치는 함정 / 3장=이번 주 할 일 1가지 유지",
      "1장=진짜 원인" in api.TAROT_SYSTEM_PROMPT and "2장=놓치는 함정" in api.TAROT_SYSTEM_PROMPT and "3장=이번 주 할 일 1가지" in api.TAROT_SYSTEM_PROMPT, "")
check("타로 프롬프트: 출생 계절 주의(조후) 유지", "출생 계절 주의" in tq and "지금의 실제 계절이나 날짜가 아닙니다" in tq, "")
check("타로 프롬프트: 단짠 유지", "단짠 구조" in api.TAROT_SYSTEM_PROMPT and "발목 잡는 습관 1개" in tq, "")

check("기본 모델 gemini-2.5-flash 유지", api.GEMINI_MODEL == "gemini-2.5-flash", api.GEMINI_MODEL)
body = api._gemini_body("p", True, api.SYSTEM_PROMPT, 0.68, "gemini-2.5-flash")
check("thinkingBudget: 0 유지(2.5 계열)", (body.get("generationConfig") or {}).get("thinkingConfig") == {"thinkingBudget": 0},
      (body.get("generationConfig") or {}).get("thinkingConfig"))

sw = (ROOT / "sw.js").read_text(encoding="utf-8")
check("sw.js CACHE_NAME = 'saju-web-v71'", "const CACHE_NAME = 'saju-web-v71';" in sw, sw.splitlines()[0:10])

# 프론트(index.html)가 타로 '오늘의 운세'에도 점수·방위·하면 좋은 일을 싣는다
idx = (ROOT / "index.html").read_text(encoding="utf-8")
for needle in (
    "grade: day.grade, score: day.score, level: day.level",
    "good: (day.good || []).slice(0, 3), avoid: (day.avoid || []).slice(0, 3)",
    "lucky: todayLucky",
    "const ELEM_DIRECTION = { 목: '동쪽'",
):
    check(f"index.html: 「{needle[:34]}」", needle in idx, "")

if failures:
    print(f"FAIL — {len(failures)}건 실패 (통과 {passed}건)")
    for f in failures:
        print("  ✗", f)
    sys.exit(1)
print(f"PASS — {passed}건 모두 통과")
