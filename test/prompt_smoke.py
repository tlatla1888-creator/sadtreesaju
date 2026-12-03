"""프롬프트 조립 스모크 테스트 — 키 없이 build_*_prompt 만 확인한다.
실행: python3 test/prompt_smoke.py
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "api"))
import saju as api  # noqa: E402


def person(name, day_master, element, yong, dae, seun_pillar, gender="male"):
    return {
        "name": name,
        "gender": gender,
        "birth": {
            "solar": {"year": 1967, "month": 3, "day": 8},
            "lunar": {"year": 1967, "month": 1, "day": 29},
            "hour": 12,
            "hasTime": True,
        },
        "saju": {
            "pillars": [
                {"position": "year", "text": "丁未", "stenTenGod": "편관", "stemTenGod": "편관", "branchTenGod": "편인", "stemElement": "화", "branchElement": "토"},
                {"position": "month", "text": "癸卯", "stemTenGod": "식신", "branchTenGod": "편재", "stemElement": "수", "branchElement": "목"},
                {"position": "day", "text": f"辛{day_master}", "stemTenGod": "일간", "branchTenGod": "정재", "stemElement": element, "branchElement": "목"},
                {"position": "time", "text": "甲午", "stemTenGod": "정재", "branchTenGod": "정관", "stemElement": "목", "branchElement": "화"},
            ],
            "elements": {"목": 2, "화": 2, "토": 2, "금": 1, "수": 1},
            "dayMaster": "辛",
            "dayMasterElement": element,
            "tenGodCounts": {"비견": 0, "겁재": 1, "식신": 1, "상관": 0, "편재": 1, "정재": 2, "편관": 1, "정관": 1, "편인": 1, "정인": 0},
            "strength": {"verdict": "신약", "supportPct": 38, "season": "봄", "monthElement": "목"},
            "yongsin": {"yongsin": yong, "gisin": ["목"], "places": {"direction": "서쪽", "color": "흰색·은색"}, "note": "금·토가 균형을 잡아 줍니다"},
            "shensha": [{"name": "천을귀인", "at": "일지", "text": "막힐 때 도움을 받습니다"}],
            "relations": [{"type": "육합", "where": "월지·일지", "text": "卯未 육합"}],
            "daewun": {
                "forward": True,
                "startAge": 8,
                "current": {"pillar": dae, "ages": "만 58~67세", "years": "2024~2033", "gods": "정관·편재"},
                "list": [{"pillar": dae, "ages": "만 58~67세", "gods": "정관·편재"}],
            },
        },
        "seun": {
            "year": 2026,
            "pillar": seun_pillar,
            "stemTenGod": "정관",
            "branchTenGod": "편관",
            "age": 59,
            "grade": "중",
            "relations": ["일지 未와 午 육합"],
        },
    }


gunghap = {
    "mode": "gunghap",
    "relation": "love",
    "relationLabel": "연인·부부",
    "thisYear": 2026,
    "readingYear": 2027,
    "people": [person("최성민", "未", "금", ["금", "토"], "己亥", "丙午"), person("김영희", "午", "화", ["수", "금"], "甲辰", "丙午", "female")],
    "gunghap": {
        "score": 72,
        "band": "good",
        "stem": {"pairs": ["丙辛 합"], "hapElement": "수", "viewOfB": "정관", "viewOfA": "정재", "flowAB": "give", "flowBA": "receive", "spouseA": True, "spouseB": False},
        "branches": {"day": ["午未 육합"], "sameDay": False, "rhythm": ["A 일지 未 · B 월지 午 형"], "year": ["未午 육합"], "time": []},
        "triad": [{"label": "화국", "members": ["午(말띠, A)", "寅(범띠, B)", "戌(개띠, B)"]}],
        "fill": {
            "aToB": {"items": [{"element": "금", "count": 2, "level": "넉넉"}], "sum": 2},
            "bToA": {"items": [{"element": "수", "count": 1, "level": "조금"}], "sum": 1},
        },
        "gisin": {"bForA": [{"element": "목", "count": 2}], "aForB": []},
        "cheoneul": {"bIsA": True, "aIsB": False},
        "charm": {"bInA": True, "aInB": False},
        "year": {"year": 2026, "aToB": ["일지 午와 未 육합"], "bToA": ["월지 辰과 午 반합(화)"]},
    },
}

today = {
    "mode": "today",
    "name": "최성민",
    "gender": "male",
    "readingYear": 2026,
    "birth": gunghap["people"][0]["birth"],
    "saju": gunghap["people"][0]["saju"],
    "today": {
        "dateText": "2026년 12월 3일",
        "weekday": "목",
        "ganji": "辛亥",
        "ganjiKo": "신해",
        "stemChar": "辛",
        "branchChar": "亥",
        "stemElement": "금",
        "branchElement": "수",
        "animal": "돼지",
        "stemTenGod": "비견",
        "branchTenGod": "상관",
        "grade": "평범",
        "level": "평온하게 흐르는 날",
        "score": 0.6,
        "reasons": ["일지 未와 亥 반합(목)", "월지 卯와 亥 삼합(목)"],
        "palaces": [
            {"target": "일지", "type": "반합", "text": "일지 未와 亥 반합(목)"},
            {"target": "월지", "type": "삼합", "text": "월지 卯와 亥 삼합(목)"},
        ],
        "good": ["부탁·상담·관청 일"],
        "avoid": ["큰 계약·먼 길 운전"],
        "lucky": {"color": "흰색·은색", "direction": "서쪽"},
    },
}

tarot = {
    "mode": "tarot",
    "question": "지금 하는 일을 계속해도 될까요?",
    "topicLabel": "직업과 일",
    "modeLabel": "물음",
    "name": "최성민",
    "birth": gunghap["people"][0]["birth"],
    "saju": gunghap["people"][0]["saju"],
    "today": today["today"],
    "cards": [
        {"position": "지금의 결", "name": "은둔자", "nameEn": "The Hermit", "direction": "정방향", "meaning": "안으로 들어가 답을 찾는 자리"},
        {"position": "막히는 곳", "name": "펜타클 8", "nameEn": "Eight of Pentacles", "direction": "역방향", "meaning": "익숙한 일에 지쳐 있는 마음"},
        {"position": "나아갈 길", "name": "태양", "nameEn": "The Sun", "direction": "정방향", "meaning": "밝혀 놓으면 풀리는 자리"},
    ],
}

for name, fn, payload in (
    ("gunghap", api.build_gunghap_prompt, gunghap),
    ("today", api.build_today_prompt, today),
    ("tarot", api.build_tarot_prompt, tarot),
    ("tarot(no saju, no question)", api.build_tarot_prompt, {**tarot, "saju": None, "birth": None, "question": ""}),
):
    prompt = fn(payload)
    print(f"=== {name}: {len(prompt)}자")
    for needle in ("500자", "450자", "300자", "빈 줄", "summary", "mindline", "시주"):
        if needle in prompt:
            pass
    print(prompt[:400].replace("\n", " | "))
    print("...")
    print(prompt[-700:].replace("\n", " | "))
    print()
print("ok")
