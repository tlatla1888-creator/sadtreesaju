#!/usr/bin/env python3
"""v71 다듬기 패치 검증 — 피드백 버튼 문구 · '[왜 그런지:]' 자연어화 · 간지/날짜 경계 보정 · 궁합 방향.

실행: python3 test/verify_v71_polish.py
키 없이 프롬프트 조립·후처리·화면 문구만 확인한다(정적/단위 검사이며 실제 Gemini 실측은 별도).

확인 범위
  1. index.html 피드백 버튼 문구 교체
     (도움이 됐어요 👍 / 내 상황에 맞춰 다시 보기[v72 원복] / 상황을 한 줄 더 알려 주시면 그에 맞춰 다시 풀이해 드려요)
     및 옛 문구(속 시원했어요·아직 두루뭉실해요·어떤 조건이 빠졌나요·더 뾰족하게) 제거
  2. sw.js CACHE_NAME = 'saju-web-v71'
  3. _strip_reason_tags(): 다양한 '[왜 그런지: …]'/라벨 패턴 자연어화, 일반 대괄호·본문 비훼손
  4. _fix_v71_glitches(): 2027-01-05 경계 문구(이후 → 끝일 2027-02-03 이후)·명백한 간지 오기 보정,
     정상 문장 비훼손, payload 문맥(2026년 오늘) 丁未년→丙午년
  5. 프롬프트 4종(사주·오늘·궁합·타로 + 시스템 프롬프트 4종)에서 리터럴 '[왜 그런지:' 제거·자연어 지시 포함·
     간지 경계 가드·궁합 viewOfA/viewOfB 주체 명시·total 첫 문장 판정 우선 확인
  6. normalize()가 후처리를 적용하고 일반 대괄호([오늘] 등)는 유지하는지
  7. 3단 역할 분리 — 타로 풀이 / 사주 풀이 / 타로·사주 통합 풀이 제목·단계별 경계·금지 경계·
     stages 분할 호출별 프롬프트(1단에 사주 지시 없음, 2단에 카드 언급 없음, 3단 최종 판정)·normalize 제목 덮어쓰기
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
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
# 1. index.html 피드백 버튼 문구
# ---------------------------------------------------------------------------
idx = (ROOT / "index.html").read_text(encoding="utf-8")
for needle in (
    'id="fbGood">도움이 됐어요 👍</button>',
    'id="fbVague">내 상황에 맞춰 다시 보기</button>',
    '<label class="rf-label" for="fbExtra">상황을 한 줄 더 알려 주시면 그에 맞춰 다시 풀이해 드려요</label>',
    'id="fbSubmit">다시 풀이받기</button>',
    "도움이 되셨다니 다행이에요",
    "다시 풀었어요",
    "상황을 한 줄로 적어 주세요",
):
    check(f"index.html: 「{needle[:40]}」 포함", needle in idx, "")

for old in ("속 시원했어요", "속 시원하셨다니", "아직 두루뭉실해요", "어떤 조건이 빠졌나요", "더 뾰족하게", "빠진 조건을 한 줄로"):
    check(f"index.html: 옛 문구 「{old}」 제거", old not in idx, "")

# 버튼·입력칸·안내가 같은 블록 안에서 새 문구로 바뀌었는지
fb_block = idx[idx.find('id="resultFeedback"'): idx.find('id="resultFeedback"') + 900]
check("피드백 블록 안에 새 버튼 두 개", "도움이 됐어요 👍" in fb_block and "내 상황에 맞춰 다시 보기" in fb_block, fb_block[:120])
check("피드백 블록 안에 새 입력 안내", "상황을 한 줄 더 알려 주시면 그에 맞춰 다시 풀이해 드려요" in fb_block, fb_block[:200])

sw = (ROOT / "sw.js").read_text(encoding="utf-8")
check("sw.js CACHE_NAME = 'saju-web-v96.2'", "const CACHE_NAME = 'saju-web-v96.2';" in sw, sw.splitlines()[:10])
check("sw.js에 옛 CACHE_NAME(saju-web-v71) 없음", "saju-web-v71" not in sw, "")

# ---------------------------------------------------------------------------
# 2. _strip_reason_tags() 단위 테스트
# ---------------------------------------------------------------------------
S = api._strip_reason_tags

cases = [
    # (이름, 입력, 결과에 반드시 있어야 할 것들, 결과에 없어야 할 것들)
    (
        "문장 끝 대괄호 태그 — 괄호·라벨만 걷고 이유 문장은 남긴다",
        "지금 흐름에선 거절하는 쪽이 유리해요. [왜 그런지: 丁卯일진의 나를 누르는 기운이 실린 날이라서 그래요.] 오늘 문자를 보내세요.",
        ["거절하는 쪽이 유리해요. 丁卯일진의 나를 누르는 기운이 실린 날이라서 그래요. 오늘 문자를 보내세요."],
        ["왜 그런지", "[", "]"],
    ),
    (
        "문단 맨 앞 대괄호 태그",
        "[왜 그런지: A의 일간 辛과 B의 일간 壬이 만나 금수의 흐름을 이룹니다.] 두 사람은 대화가 통합니다.",
        ["A의 일간 辛과 B의 일간 壬이 만나 금수의 흐름을 이룹니다. 두 사람은 대화가 통합니다."],
        ["왜 그런지", "[", "]"],
    ),
    (
        "대괄호 안에 마침표가 없고 문장이 끝난 경우 — 마침표를 보완",
        "신약한 사주라 균형이 맞기 때문입니다 [왜 그런지: 나를 받쳐 주어야 균형이 맞기 때문입니다] 오늘의 기운은 …",
        ["나를 받쳐 주어야 균형이 맞기 때문입니다. 오늘의 기운은"],
        ["왜 그런지", "때문입니다 오늘의"],
    ),
    (
        "대괄호 없이 라벨만 붙은 경우",
        "지출은 미루는 게 낫습니다. 왜 그런지: 오늘은 丁卯일진의 편재 기운이 들어와 돈이 새기 쉬워요.",
        ["오늘은 丁卯일진의 편재 기운이 들어와 돈이 새기 쉬워요."],
        ["왜 그런지"],
    ),
    (
        "전각 괄호 ［왜 그런지: …］",
        "［왜 그런지: 카드가 거꾸로 놓여서 잠시 멈추라는 신호예요.］ 천천히 가세요.",
        ["카드가 거꾸로 놓여서 잠시 멈추라는 신호예요. 천천히 가세요."],
        ["왜 그런지", "［", "］"],
    ),
    (
        "바로 앞 문장에 같은 조각이 있으면 중복해서 붙이지 않는다",
        "A의 일간 辛과 B의 일간 乙이 서로 부딪히는 辛乙 충 구조라서 [왜 그런지: 辛乙 충], 겉으로 의견을 맞출 때 조율이 필요합니다.",
        ["辛乙 충 구조라서, 겉으로 의견을 맞출 때"],
        ["왜 그런지", "구조라서 辛乙 충,"],
    ),
    (
        "앞 문장이 이미 끝난 자리에 짧은 이유 조각이 온 경우 — 앞 문장에 마침표",
        "속의 리듬은 서로의 영역을 존중하는 형태로 흐릅니다 [왜 그런지: A일지 未와 B월지 丑의 丑未 충·형]. 말로는 빠르게 결정을 내립니다.",
        ["흐릅니다. A일지 未와 B월지 丑의 丑未 충·형. 말로는"],
        ["왜 그런지", "흐릅니다 A일지"],
    ),
    (
        "여러 태그가 한 문단에 있어도 모두 걷어 낸다",
        "첫 문장이에요. [왜 그런지: 첫째 이유 때문입니다.] 둘째 문장이에요. [왜 그런지: 둘째 이유 때문이에요.] 셋째 문장이에요.",
        ["첫 문장이에요. 첫째 이유 때문입니다. 둘째 문장이에요. 둘째 이유 때문이에요. 셋째 문장이에요."],
        ["왜 그런지", "["],
    ),
]
for name, src, wants, avoids in cases:
    got = S(src)
    ok = all(w in got for w in wants) and all(a not in got for a in avoids)
    check(f"_strip_reason_tags: {name}", ok, got[:160])

# 일반 대괄호·본문은 건드리지 않는다
general = "[오늘]의 한 줄 판정과 [월운]의 유리한 달·조심할 달, [월별 월건] 표를 그대로 인용합니다. [1] 번 문항도 그대로예요."
check("_strip_reason_tags: 일반 대괄호([오늘] 등) 비훼손", S(general) == general, S(general))
plain = "오늘은 무난한 날이에요. 다만 큰 지출은 미루는 게 낫습니다. 2027년 1월 5일부터 2월 3일까지는 조심할 달이에요."
check("_strip_reason_tags: 태그 없는 본문 그대로", S(plain) == plain, S(plain))
check("_strip_reason_tags: 빈 문자열·None 안전", S("") == "" and S(None) == "", "")
# 실제 v70 실측 D1 문단 발췌
d1_sample = ("오늘의 일진인 丁卯년 丁卯월의 丁화 나를 누르는 기운과 卯목 돌아다니는 돈의 기운은 내게 책임과 압박을 동시에 실어주며 재물을 흔들고 있어요. "
             "[왜 그런지: 사주 안의 丁癸 충과 未卯 반합이 겹쳐 돈 문제에서 뜻밖의 손실이나 오해가 생기기 쉬운 흐름이기 때문이에요.]")
d1_got = S(d1_sample)
check("_strip_reason_tags: 실측 D1 문단 — 태그 제거되고 이유 문장 남음",
      "왜 그런지" not in d1_got and d1_got.endswith("흐름이기 때문이에요.") and "사주 안의 丁癸 충과" in d1_got, d1_got[-60:])

# ---------------------------------------------------------------------------
# 3. _fix_v71_glitches() 단위 테스트
# ---------------------------------------------------------------------------
G = api._fix_v71_glitches

fix_cases = [
    ("2027년 1월 5일 이후(시작일 오독) → 기간 끝일 2027년 2월 3일 이후",
     "다시 보기는 2027년 1월 5일 이후에, 상대가 서면 약속을 가져올 때 다시 보세요.",
     "다시 보기는 2027년 2월 3일 이후에, 상대가 서면 약속을 가져올 때 다시 보세요."),
    ("ISO 2027-01-05 이후 → 2027-02-03 이후",
     "다시 보기 날짜는 2027-01-05 이후입니다.",
     "다시 보기 날짜는 2027-02-03 이후입니다."),
    ("2027.1.5 뒤에 → 2027-02-03 이후에",
     "다시 보기는 2027.1.5 뒤에 하세요.",
     "다시 보기는 2027-02-03 이후에 하세요."),
    ("2027년 1월 기간의 己丑 오기 → 辛丑 (실측 D3 문장)",
     "다가오는 2027년 1월 5일부터 2월 3일까지의 기간은 己丑의 영향으로 조심해야 하는 달이기 때문입니다.",
     "다가오는 2027년 1월 5일부터 2월 3일까지의 기간은 辛丑의 영향으로 조심해야 하는 달이기 때문입니다."),
    ("2027년 1월(己丑) → 2027년 1월(辛丑)",
     "2027년 1월(己丑) 조심할 달에는 큰 지출을 미루세요.",
     "2027년 1월(辛丑) 조심할 달에는 큰 지출을 미루세요."),
    ("2026년 丁未년 → 2026년 丙午년",
     "2026년 丁未년의 화 기운이 강하게 들어옵니다.",
     "2026년 丙午년의 화 기운이 강하게 들어옵니다."),
    ("2026년은 丁未년 → 2026년은 丙午년",
     "2026년은 丁未년입니다.",
     "2026년은 丙午년입니다."),
    ("2027년 丙午년 → 2027년 丁未년",
     "2027년 丙午년에는 큰 결정을 미루는 게 좋습니다.",
     "2027년 丁未년에는 큰 결정을 미루는 게 좋습니다."),
    ("일진 丁卯를 '丁卯년 丁卯월'로 쓴 실측 D1 문장 → 丁卯",
     "오늘의 일진인 丁卯년 丁卯월의 丁화 나를 누르는 기운이 있어요.",
     "오늘의 일진인 丁卯의 丁화 나를 누르는 기운이 있어요."),
    ("'일진인 丁卯월' → '일진인 丁卯'",
     "일진인 丁卯월에 큰 지출은 피하세요.",
     "일진인 丁卯에 큰 지출은 피하세요."),
]
for name, src, want in fix_cases:
    got = G(src)
    check(f"_fix_v71_glitches: {name}", got == want, got)

# 정상 문장은 절대 바꾸지 않는다
untouched = [
    "2027년 丁未년에는 큰 결정을 미루는 게 좋습니다.",
    "2026년은 丙午년이고, 2027년은 丁未년입니다.",
    "2027년 1월 5일부터 2월 3일까지는 辛丑월 조심할 달입니다.",
    "2027년 1월(辛丑) 기간 1월 5일~2월 3일에는 큰 지출을 피하세요.",
    "2026년 12월(庚子) 기간 12월 7일~1월 4일입니다.",
    "2027년 3월(癸卯) 기간 3월 6일~4월 4일 '아주 좋아요'입니다.",
    "2027-01-05는 이 기간이 시작되는 날이며 그 기간은 2027-01-05부터 시작합니다.",
    "2027년 1월 5일부터 조심할 달이 시작됩니다.",
    "년주 丁未는 태어난 해의 기둥이고, 일간은 辛입니다.",
    "오늘은 일진 丁卯의 卯가 내 일간 辛에게 편재가 되어, 큰 지출은 미루는 게 낫습니다.",
    "내년 1월(辛丑)에는 계약을 서두르지 마세요.",
]
for s in untouched:
    got = G(s)
    check(f"_fix_v71_glitches: 정상 문장 비훼손「{s[:24]}…」", got == s, got)

# 2027년이 같은 문장에 있으면 해를 줄인 '1월 5일 이후'도 고친다
got = G("2027년을 보면 1월 5일 이후에 다시 보라고 되어 있어요.")
check("_fix_v71_glitches: 같은 문장의 2027 + '1월 5일 이후' → 2월 3일 이후",
      got == "2027년을 보면 2월 3일 이후에 다시 보라고 되어 있어요.", got)

# payload 문맥: 오늘 해가 2026년이면 오늘을 말하는 문장의 '丁未년' → 丙午년 (실측 D2 재시도)
p2026 = {"today": {"dateText": "2026년 12월 19일"}}
d2_src = "타고난 辛금 일간이 봄철 묘월의 목 기운과 丁未년의 화 기운을 마주해 마음의 짐이 무거운 때예요."
check("_fix_v71_glitches(payload 2026): 오늘 문장의 丁未년 → 丙午년",
      G(d2_src, p2026) == "타고난 辛금 일간이 봄철 묘월의 목 기운과 丙午년의 화 기운을 마주해 마음의 짐이 무거운 때예요.",
      G(d2_src, p2026))
check("_fix_v71_glitches(payload 없음): 丁未년 그대로", G(d2_src) == d2_src, G(d2_src))
check("_fix_v71_glitches(payload 2026): 내년·2027·다가오는 문장은 그대로",
      G("다가오는 2027년에는 丁未년의 화 기운이 들어와요.", p2026) == "다가오는 2027년에는 丁未년의 화 기운이 들어와요.", "")
check("_fix_v71_glitches(payload 2026): 태어난 해(丁未년생)는 그대로",
      G("丁未년생 부모님은 올해 丙午년을 맞습니다.", p2026) == "丁未년생 부모님은 올해 丙午년을 맞습니다.", "")
check("_fix_v71_glitches(payload readingYear 2027): 丁未년 그대로",
      G(d2_src, {"readingYear": 2027}) == d2_src, "")

# 멱등성 — 두 번 적용해도 같은 결과
sample = "다시 보기는 2027년 1월 5일 이후에, 2027년 1월(己丑) 기간은 辛丑월이고 오늘 일진인 丁卯년 丁卯월입니다."
check("_fix_v71_glitches: 두 번 적용해도 동일(멱등)", G(G(sample)) == G(sample), G(sample))
check("_strip_reason_tags: 두 번 적용해도 동일(멱등)", S(S(d1_sample)) == S(d1_sample), "")

# ---------------------------------------------------------------------------
# 4. 프롬프트 픽스처 (v70 실측 픽스처와 같은 1967-03-08 辛未일간)
# ---------------------------------------------------------------------------
cards = [
    {"position": "지금의 결", "name": "펜타클 4", "nameEn": "Four of Pentacles", "direction": "정방향", "meaning": "안정, 절약, 붙잡음"},
    {"position": "막히는 곳", "name": "펜타클 5", "nameEn": "Five of Pentacles", "direction": "정방향", "meaning": "결핍, 추위, 도움이 필요함"},
    {"position": "나아갈 길", "name": "정의", "nameEn": "Justice", "direction": "정방향", "meaning": "균형과 원칙으로 답을 내는 자리"},
]
birth = {
    "solar": {"year": 1967, "month": 3, "day": 8},
    "lunar": {"year": 1967, "month": 1, "day": 28},
    "hour": None, "hasTime": False,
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
        "places": {"direction": "서쪽", "color": "흰색·은색"},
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
monthly = {
    "current": {"year": 2026, "ganzhi": "丙午", "grade": "중",
                "best": [{"month": 11, "pillar": "己亥", "periodText": "11월 7일~12월 6일", "fitLabel": "아주 좋아요"}],
                "caution": [{"month": 12, "pillar": "庚子", "periodText": "12월 7일~1월 4일", "fitLabel": "조심하세요"}],
                "months": [{"month": 12, "fitLabel": "조심하세요"}]},
    "next": {"year": 2027, "ganzhi": "丁未", "grade": "중",
             "best": [{"month": 8, "pillar": "戊申", "periodText": "8월 8일~9월 7일", "fitLabel": "아주 좋아요"}],
             "caution": [{"month": 1, "pillar": "辛丑", "periodText": "1월 5일~2월 3일", "fitLabel": "조심하세요"}],
             "months": [{"month": 1, "fitLabel": "조심하세요"}]},
}
tarot_payload = {
    "mode": "tarot",
    "question": "전세 만기가 다가오는데 지금 옮기는 게 나을까요, 아니면 1년만 더 연장하는 게 나을까요?",
    "topic": "contract", "topicKey": "contract", "topicLabel": "계약·문서·이사", "modeLabel": "물음",
    "readingYear": 2026, "birth": birth, "saju": saju, "today": today, "cards": cards, "monthly": monthly,
}
tarot_topic_today = {**tarot_payload, "question": "", "topic": "today", "topicKey": "today",
                     "topicLabel": "오늘 운세", "modeLabel": "오늘 운세"}
tarot_topic_money = {**tarot_payload, "question": "", "topic": "money", "topicKey": "money",
                     "topicLabel": "돈·재물", "modeLabel": "돈·재물"}
saju_payload = {
    "mode": "saju", "name": "나무", "gender": "male", "calendar": "solar", "readingYear": 2027,
    "birth": birth, "saju": saju,
    "seun": {"year": 2027, "pillar": "丁未", "stemTenGod": "편관", "branchTenGod": "편인", "age": 60, "grade": "중", "relations": []},
    "months": [
        {"year": 2027, "month": 1, "pillar": "辛丑", "stemTenGod": "정인", "branchTenGod": "정재", "relations": [], "grade": "주의", "period": "1/5~2/3"},
        {"year": 2027, "month": 3, "pillar": "癸卯", "stemTenGod": "편재", "branchTenGod": "상관", "relations": [], "grade": "상", "period": "3/6~4/4"},
    ],
}
today_payload = {"mode": "today", "name": "나무", "gender": "male", "birth": birth, "saju": saju, "today": today}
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
    "build_tarot_prompt(돈·재물/질문 없음)": api.build_tarot_prompt(tarot_topic_money),
    "build_tarot_prompt(2인 궁합)": api.build_tarot_prompt(partner_payload),
    "build_tarot_prompt(단별 호출 mirror)": api.build_tarot_prompt(tarot_payload, ["mirror"]),
}
systems = {
    "SYSTEM_PROMPT": api.SYSTEM_PROMPT,
    "GUNGHAP_SYSTEM_PROMPT": api.GUNGHAP_SYSTEM_PROMPT,
    "TODAY_SYSTEM_PROMPT": api.TODAY_SYSTEM_PROMPT,
    "TAROT_SYSTEM_PROMPT": api.TAROT_SYSTEM_PROMPT,
}

# ---------------------------------------------------------------------------
# 5. 프롬프트 — 리터럴 '[왜 그런지:' 제거 · 자연어 지시 · 간지 경계 · 궁합 방향 · total 판정
# ---------------------------------------------------------------------------
NATURAL = "대괄호 태그나 '왜 그런지' 같은 라벨을 붙이지 말고"
for label, p in prompts.items():
    check(f"{label}: 리터럴 '[왜 그런지:' 없음", "[왜 그런지" not in p, "")
    check(f"{label}: '왜 그런지:' 라벨 표기 없음(지시문 제외)", "왜 그런지:" not in p, "")
    check(f"{label}: 자연어 이유 지시(대괄호·라벨 금지)", NATURAL in p, "")
    check(f"{label}: '오늘은 ~라서 ~하는 게 낫습니다' 자연스러운 한 문장", "'오늘은 ~라서 ~하는 게 낫습니다'처럼" in p, "")
    check(f"{label}: 자연스러운 한 문장 안에 이유를 녹여 쓰기", "자연스러운 한 문장 안에 이유를 녹여 쓰세요" in p, "")
    check(f"{label}: 간지 경계 가드 — 2026=丙午·2027=丁未", "2026년 = 丙午년, 2027년 = 丁未년" in p, "")
    check(f"{label}: 간지 경계 가드 — 2026년 12월=庚子월·2027년 1월=辛丑월(2027-01-05~2027-02-03)",
          "2026년 12월 = 庚子월" in p and "2027년 1월 = 辛丑월(2027-01-05~2027-02-03)" in p, "")
    check(f"{label}: 간지 경계 가드 — 2027년 1월 己丑 오독 금지", "2027년 1월을 己丑월로 쓰지 않습니다" in p, "")
    check(f"{label}: 간지 경계 가드 — 일진을 年·月 자리에 쓰지 않기",
          "'丁卯년'·'丁卯월'처럼 해·달 자리에 쓰지 말고 '丁卯일진'으로 씁니다" in p, "")
    check(f"{label}: 시작일 2027-01-05 '이후/지나간 뒤' 금지", "시작일(예: 2027-01-05)은 조심할 달이 '끝난 뒤'가 아니라" in p, "")

for label, sys_text in systems.items():
    check(f"{label}: 리터럴 '[왜 그런지:' 없음", "[왜 그런지" not in sys_text, "")
    check(f"{label}: 자연어 이유 지시", NATURAL in sys_text and "자연스러운 한 문장 안에 이유를 녹여 쓰세요" in sys_text, "")
    check(f"{label}: 간지 경계 가드", "v71 연·월 간지 경계 가드" in sys_text, "")
    check(f"{label}: v68 출생 계절 규칙 유지", "조후·월지의 계절" in sys_text and "태어난 사주라" in sys_text, "")
    check(f"{label}: 기존 [우선순위] 규칙 유지", "[우선순위] 판정은 분명하게, 말투는 따뜻하게" in sys_text, "")

# 궁합 방향 — viewOfB= A가 B를 보는 시선, viewOfA= B가 A를 보는 시선
gh = prompts["build_gunghap_prompt"]
check("궁합: 'A가 B를 보는 시선' = viewOfB(식신) 표기", '"A가 B를 보는 시선" = 식신' in gh, "")
check("궁합: 'B가 A를 보는 시선' = viewOfA(정재) 표기", '"B가 A를 보는 시선" = 정재' in gh, "")
check("궁합: 시선 주체 혼동 금지 안내", "앞의 주체(A 또는 B)가 보는 쪽이고" in gh and "A가 본 B와 B가 본 A를 바꿔 쓰지 않습니다" in gh, "")
check("궁합: v71 시선 방향 규칙 포함", api.V71_GUNGHAP_DIRECTION in gh, "")
check("궁합: viewOf 방향 규칙 — 두 방향 바꿔 쓰지 않음", "두 방향을 바꿔 쓰지 않습니다" in api.V71_GUNGHAP_DIRECTION, "")
check("궁합: 배우자성 방향 뒤집지 않음 안내", "배우자성도 'A가 B를 배우자성으로 봄'과 'B가 A를 배우자성으로 봄'을 뒤집지 않습니다" in api.V71_GUNGHAP_DIRECTION, "")
check("궁합: 인연의 별에 A→B 배우자성 방향 표기", "A가 B를 배우자성(식신)으로 봄" in gh, "")

# 궁합 total 첫 문장은 관계 한 줄 판정으로 시작(이유로 시작 금지)
check("궁합: v71 total 첫 문장 규칙 포함", api.V71_GUNGHAP_TOTAL_FIRST in gh, "")
check("궁합: total 첫 문장은 관계 한 줄 판정으로 시작", "total 본문의 첫 문장은 반드시 두 사람의 관계 한 줄 판정입니다" in gh, "")
check("궁합: 첫 문장을 이유 설명으로 시작 금지", "이유·근거·배경 설명을 첫 문장 앞에 두지 않고" in gh, "")
check("궁합: 1) total 지시문에 첫 문장 판정 우선", "본문의 첫 문장은 반드시 관계 한 줄 판정" in gh and "첫 문장을 이유·근거·배경 설명으로 시작하지 않습니다" in gh, "")
check("궁합: V70_GUNGHAP_FIRST3에도 첫 문장 판정 우선 명시",
      "total 본문의 첫 문장은 반드시 이 관계 한 줄 판정으로 시작합니다(이유·근거로 시작 금지)" in api.V70_GUNGHAP_FIRST3, "")
check("궁합: total 첫 문장 규칙의 옛 '먼저 짚고' 표현이 첫 문장 우선과 충돌하지 않음",
      "궁합 총평과 조화 포인트. 본문의 첫 문장은 반드시 관계 한 줄 판정" in gh, "")
check("GUNGHAP_SYSTEM_PROMPT: v71 total 첫 문장 규칙", api.V71_GUNGHAP_TOTAL_FIRST in api.GUNGHAP_SYSTEM_PROMPT, "")
check("GUNGHAP_SYSTEM_PROMPT: v71 시선 방향 규칙", api.V71_GUNGHAP_DIRECTION in api.GUNGHAP_SYSTEM_PROMPT, "")

# 오늘의 운세 — 첫 문단·둘째 문단 지시문에 대괄호 태그가 남지 않고 자연어로 붙음
tp = prompts["build_today_prompt"]
check("오늘의 운세: 핵심 근거 1개를 자연스러운 문장으로", "이유를 녹인 자연스러운 한 문장" in tp, "")
check("오늘의 운세: 둘째 문단 이유 병기 — 대괄호 태그 금지", "각각 이유를 자연스러운 한 문장 안에 병기 — 대괄호 태그·라벨 금지" in tp, "")
check("V70_TODAY_FIRST3: 자연어 이유 문장", "이유가 담긴 자연스러운 한 문장 안에 붙입니다" in api.V70_TODAY_FIRST3
      and "[왜 그런지" not in api.V70_TODAY_FIRST3, "")

# 타로 — 오늘 주제·궁합(payload.partner) 규칙에도 대괄호 태그 없음
tt = prompts["build_tarot_prompt(오늘 운세/질문 없음)"]
check("타로 오늘 주제: 이유를 자연스러운 문장으로 붙이기", "이유를 자연스러운 문장 안에 붙입니다(대괄호 태그·라벨 금지)" in tt, "")
check("타로 궁합(partner): 이유를 자연스러운 문장으로", "이유를 자연스러운 문장 안에 녹여 붙입니다(대괄호 태그·라벨 금지)" in prompts["build_tarot_prompt(2인 궁합)"], "")

# ---------------------------------------------------------------------------
# 6. normalize() — 후처리 적용 · 일반 대괄호 유지 · payload 문맥 전달
# ---------------------------------------------------------------------------
body = ("오늘의 일진인 丁卯년 丁卯월의 丁화가 들어와요. [왜 그런지: 丁癸 충이 겹치기 때문이에요.] "
        "다시 보기는 2027년 1월 5일 이후에, 2027년 1월(己丑) 기간은 조심하세요. [오늘]의 방위는 서쪽입니다.")
data = {"sections": [{"key": "mirror", "title": "무시되는 제목", "summary": "[왜 그런지: 요약 이유입니다.] 한 줄 요약",
                      "body": body}]}
secs, _ = api.normalize(data, api.TAROT_SECTION_KEYS, {"today": {"dateText": "2026년 12월 19일"}})
check("normalize: sections 반환", len(secs) == 1, secs[:1])
out = secs[0]["body"] if secs else ""
check("normalize: body에서 '[왜 그런지' 제거", "왜 그런지" not in out, out[:120])
check("normalize: 이유 문장은 남음", "丁癸 충이 겹치기 때문이에요." in out, out[:120])
check("normalize: 丁卯년 丁卯월 → 丁卯", "일진인 丁卯의 丁화" in out, out[:120])
check("normalize: 2027년 1월 5일 이후 → 2월 3일 이후", "2027년 2월 3일 이후에" in out, out[:200])
check("normalize: 2027년 1월(己丑) → 辛丑", "2027년 1월(辛丑)" in out, out[:200])
check("normalize: 일반 대괄호 [오늘] 유지", "[오늘]의 방위는 서쪽입니다." in out, out[-40:])
check("normalize: summary에서도 태그 제거", "왜 그런지" not in secs[0].get("summary", "") and "요약 이유입니다." in secs[0].get("summary", ""),
      secs[0].get("summary"))

# payload 문맥 — 오늘 2026년 문장의 丁未년 보정
d2_body = "타고난 辛금 일간이 봄철 묘월의 목 기운과 丁未년의 화 기운을 마주해요."
s1, _ = api.normalize({"sections": [{"key": "total", "body": d2_body}]}, api.GUNGHAP_SECTION_KEYS,
                      {"today": {"dateText": "2026년 12월 19일"}})
check("normalize(payload 2026): 丁未년 → 丙午년", "丙午년의 화 기운" in s1[0]["body"], s1[0]["body"])
s2, _ = api.normalize({"sections": [{"key": "total", "body": d2_body}]}, api.GUNGHAP_SECTION_KEYS)
check("normalize(payload 없음): 丁未년 그대로(보수적)", "丁未년의 화 기운" in s2[0]["body"], s2[0]["body"])

# 기존 v70 동작 유지 — 고정 제목·가타카나 오타 보정
garbled = {"sections": [{"key": "step", "title": "두 거울이 건ネ는 한 걸음", "body": "본문입니다."}]}
g, _ = api.normalize(garbled, api.TAROT_SECTION_KEYS)
check("normalize: v71 3단 제목 — 모델이 옛 제목을 보내도 서버 상수 '타로·사주 통합 풀이'로 덮어씀",
      g and g[0]["title"] == "타로·사주 통합 풀이", g[:1])

# 타로 _plain_words와 함께 써도 태그·경계 보정이 유지된다
plain_out = api._plain_words(out)
check("_plain_words 이후에도 '[왜 그런지' 없음", "왜 그런지" not in plain_out, plain_out[:120])

# ---------------------------------------------------------------------------
# 7. v71 3단 역할 분리 — 타로 풀이 / 사주 풀이 / 타로·사주 통합 풀이
# ---------------------------------------------------------------------------
NEW_TITLES = {"mirror": "타로 풀이", "weather": "사주 풀이", "step": "타로·사주 통합 풀이"}
check("TAROT_SECTION_KEYS 제목 = 타로 풀이·사주 풀이·타로·사주 통합 풀이",
      list(api.TAROT_SECTION_KEYS) == list(NEW_TITLES.items()), api.TAROT_SECTION_KEYS)

api_src = (ROOT / "api" / "saju.py").read_text(encoding="utf-8")
for old_title in ("마음의 거울", "현실의 날씨", "두 거울이 건네는 한 걸음", "거울이 비추는 지금", "사주가 보여 주는 배경"):
    check(f"api/saju.py에 옛 제목 「{old_title}」 없음", old_title not in api_src, "")
    check(f"index.html에 옛 제목 「{old_title}」 없음", old_title not in idx, "")
check("NEWYEAR_SECTION_TITLES도 새 역할 이름을 앞에 둠",
      all(api.NEWYEAR_SECTION_TITLES[k].startswith(NEW_TITLES[k]) for k in NEW_TITLES), api.NEWYEAR_SECTION_TITLES)

# index.html 화면 표기 — 3단 머리글·목차·단 이름
for needle in (
    'var AI_STAGE_NAME = { mirror:"① 타로 풀이", weather:"② 사주 풀이", step:"③ 타로·사주 통합 풀이" };',
    'var headTitle = "타로 풀이";',
    'stageHead(opts.solo ? "✦" : "②", "사주 풀이", opts.solo ? "질문에 대한 사주 풀이" : ("만세력으로 보는 " + mode.label), b ? "내 사주" : "생년월일 필요")',
    'var fuseNo = (opts && opts.tab === "all") ? "✦" : "③";',
    'stageHead(fuseNo, "타로·사주 통합 풀이", mode.label',
    '#taro-s1" data-target="#taro-s1">① 타로 풀이</a>',
    '#taro-s2" data-target="#taro-s2">② 사주 풀이',
    '#taro-s3" data-target="#taro-s3">③ 타로·사주 통합 풀이</a>',
    'stageHead("①", "타로 풀이 — 타로가 보는 2027년"',
    'stageHead("②", "사주 풀이 — 사주로 보는 2027 정미년"',
    'stageHead("③", "타로·사주 통합 풀이 — 2027년을 여는 세 가지"',
):
    check(f"index.html 3단 표기: 「{needle[:46]}」", needle in idx, "")

# 병렬 호출(stages)별 프롬프트 — 그 단의 제목·경계만 들어간다
p_mirror = api.build_tarot_prompt(tarot_payload, ["mirror"])
p_weather = api.build_tarot_prompt(tarot_payload, ["weather"])
p_step = api.build_tarot_prompt(tarot_payload, ["step"])
p_ws = api.build_tarot_prompt(tarot_payload, ["weather", "step"])
p_both = api.build_tarot_prompt(tarot_payload, ["mirror", "weather", "step"])
p_full = api.build_tarot_prompt(tarot_payload)

# 1단 — 타로 풀이 (타로만)
check("stages=[mirror]: '타로 풀이' 제목 포함(지시문)", "1) mirror — 타로 풀이." in p_mirror, "")
check("stages=[mirror]: JSON 행 제목 '타로 풀이'", '{"key":"mirror","title":"타로 풀이"' in p_mirror, "")
check("stages=[mirror]: 타로 전용 규칙(사주 용어 금지) 포함", api.V71_STAGE_BOUNDARY["mirror"] in p_mirror, "")
check("stages=[mirror]: 사주 용어 금지 문구",
      "사주·오행·일간·용신·기신·합충·대운·세운·월운·일진·간지·십성·신강약은 어떤 형태로도 언급하지 않습니다" in p_mirror, "")
check("stages=[mirror]: 타로 근거만(카드 이름·방향·그림 장면)",
      api.V70_EVIDENCE_CORE_TAROT in p_mirror and api.V71_REASON_STYLE_TAROT in p_mirror, "")
check("stages=[mirror]: 사주 전용 근거 규칙 미포함",
      api.V70_EVIDENCE_CORE_SAJU not in p_mirror and api.V71_REASON_STYLE_SAJU not in p_mirror, "")
check("stages=[mirror]: 사주 전용 지시 미포함(제목·경계·지시문)",
      all(x not in p_mirror for x in (
          "사주 풀이", "2) weather —", "3) step —", api.V71_STAGE_BOUNDARY["weather"],
          api.V71_STAGE_BOUNDARY["step"], "시기를 콕 집습니다", "'유리한 달'과 '조심할 달'을 기간 날짜까지 그대로 인용합니다")), "")
check("stages=[mirror]: 첫 카드를 '진짜 원인'으로 번역 지시", "첫 카드를 '진짜 원인'으로 번역합니다" in p_mirror, "")
check("stages=[mirror]: 분량 늘릴 재료도 카드만", "모자란 body는 카드 그림의 장면과 카드 뜻을 더해" in p_mirror, "")

# 2단 — 사주 풀이 (사주만)
check("stages=[weather]: '사주 풀이' 제목 포함", "2) weather — 사주 풀이." in p_weather, "")
check("stages=[weather]: JSON 행 제목 '사주 풀이'", '{"key":"weather","title":"사주 풀이"' in p_weather, "")
check("stages=[weather]: 사주 전용 규칙(타로 카드 언급 금지) 포함",
      api.V71_STAGE_BOUNDARY["weather"] in p_weather
      and "타로 카드 이름·정/역방향·그림 상징·카드 뜻은 어떤 형태로도 언급하지 않습니다" in p_weather, "")
check("stages=[weather]: 사주 근거만",
      api.V70_EVIDENCE_CORE_SAJU in p_weather and api.V71_REASON_STYLE_SAJU in p_weather
      and api.V70_EVIDENCE_CORE_TAROT not in p_weather and api.V71_REASON_STYLE_TAROT not in p_weather, "")
check("stages=[weather]: 타로 풀이 지시 미포함(제목·경계·지시문)",
      all(x not in p_weather for x in (
          "타로 풀이", "1) mirror —", "3) step —", api.V71_STAGE_BOUNDARY["mirror"],
          api.V71_STAGE_BOUNDARY["step"], "첫 카드를 '진짜 원인'으로 번역합니다")), "")
check("stages=[weather]: 유리한 달·조심할 날짜 지시 포함", "유리한 달·조심할 날짜" in p_weather and "시기를 콕 집습니다" in p_weather, "")
check("stages=[weather]: 분량 늘릴 재료도 계산값", "모자란 body는 계산값 근거와 생활 장면을 더해" in p_weather, "")

# 3단 — 타로·사주 통합 풀이 (둘을 엮은 최종 판정)
check("stages=[step]: '타로·사주 통합 풀이' 제목 포함", "3) step — 타로·사주 통합 풀이." in p_step, "")
check("stages=[step]: JSON 행 제목 '타로·사주 통합 풀이'", '{"key":"step","title":"타로·사주 통합 풀이"' in p_step, "")
check("stages=[step]: 통합 경계 규칙 포함", api.V71_STAGE_BOUNDARY["step"] in p_step, "")
for needle in ("서로 받쳐 주는지 부딪히는지", "그래서 할지/말지", "언제 움직일지",
               "오늘 할 행동 1개", "피할 행동 1개", "타로 근거 1줄", "사주 근거 1줄"):
    check(f"stages=[step]: 「{needle}」 포함", needle in p_step, "")
check("stages=[step]: 1·2단 지시 미포함",
      all(x not in p_step for x in ("1) mirror —", "2) weather —", api.V71_STAGE_BOUNDARY["mirror"], api.V71_STAGE_BOUNDARY["weather"])), "")

# 실제 병렬 조합 ["weather","step"] / 전체
check("stages=[weather,step]: 두 단 제목 포함, mirror 없음",
      "2) weather — 사주 풀이." in p_ws and "3) step — 타로·사주 통합 풀이." in p_ws and "1) mirror —" not in p_ws, "")
check("stages=[weather,step]: 사주·통합 경계만 포함",
      api.V71_STAGE_BOUNDARY["weather"] in p_ws and api.V71_STAGE_BOUNDARY["step"] in p_ws
      and api.V71_STAGE_BOUNDARY["mirror"] not in p_ws, "")
check("stages=[weather,step]: JSON 행은 weather·step 2개만",
      '"key":"mirror"' not in p_ws and '"key":"weather"' in p_ws and '"key":"step"' in p_ws, "")
for label, p in (("stages 없음(전체)", p_full), ("stages=[mirror,weather,step]", p_both)):
    check(f"{label}: 세 단 제목 모두 포함", all(t in p for t in NEW_TITLES.values()), "")
    check(f"{label}: 세 단 경계 규칙 모두 포함", all(api.V71_STAGE_BOUNDARY[s] in p for s in NEW_TITLES), "")

# 오늘의 운세 — 오늘 주제도 단별 규칙이 섞이지 않는다
for s, others in (("mirror", ("weather", "step")), ("weather", ("mirror", "step")), ("step", ("mirror", "weather"))):
    pt = api.build_tarot_prompt(tarot_topic_today, [s])
    check(f"오늘의 운세 stages=[{s}]: 그 단의 오늘 규칙 포함", api.V71_TODAY_RULE[s] in pt, "")
    check(f"오늘의 운세 stages=[{s}]: 다른 단의 오늘 규칙 미포함", all(api.V71_TODAY_RULE[o] not in pt for o in others), "")
pt_all = api.build_tarot_prompt(tarot_topic_today)
check("오늘의 운세 전체: 세 단 오늘 규칙 모두 포함", all(api.V71_TODAY_RULE[s] in pt_all for s in ("mirror", "weather", "step")), "")
check("오늘의 운세 stages=[mirror]: '좋은 날 / 무난한 날 / 조심할 날' 계산값 규칙은 2·3단에만",
      "좋은 날 / 무난한 날 / 조심할 날" not in api.build_tarot_prompt(tarot_topic_today, ["mirror"]), "")

# 2인 궁합 — 세 단 경계가 같은 방식으로 적용된다
pp = api.build_tarot_prompt(partner_payload, ["mirror"])
check("궁합 stages=[mirror]: 타로만", api.V71_STAGE_BOUNDARY["mirror"] in pp and "두 사주의 결(사주)" not in pp, "")
pp = api.build_tarot_prompt(partner_payload, ["weather"])
check("궁합 stages=[weather]: 사주만", api.V71_STAGE_BOUNDARY["weather"] in pp and "두 사람 사이의 지금 마음(카드)" not in pp, "")
pp = api.build_tarot_prompt(partner_payload, ["step"])
check("궁합 stages=[step]: 통합", api.V71_STAGE_BOUNDARY["step"] in pp and "최종 판정" in pp, "")

# 신년운세(별도 전용 모드) — 새 역할 이름 + 전용 3단 경계
ny_payload = {**tarot_payload, "topicKey": "newyear", "topicLabel": "2027 신년운세",
              "newyear": {"year": 2027, "age": 60, "sewun": {"pillarText": "丁未"}, "best": [], "caution": [],
                          "goodDays": [], "cautionDays": [], "months": [], "tips": []}}
ny_full = api.build_tarot_prompt(ny_payload)
check("신년운세 제목 3단도 새 역할 이름 포함",
      all(api.NEWYEAR_SECTION_TITLES[s] in ny_full for s in NEW_TITLES), "")
check("신년운세 3단 경계는 전용(2027년을 여는 세 가지)",
      api.V71_STAGE_BOUNDARY_NEWYEAR_STEP in ny_full and api.V71_STAGE_BOUNDARY["step"] not in ny_full, "")
ny_weather = api.build_tarot_prompt(ny_payload, ["weather"])
check("신년운세 stages=[weather]: 사주만", api.V71_STAGE_BOUNDARY["weather"] in ny_weather
      and api.V71_STAGE_BOUNDARY_NEWYEAR_STEP not in ny_weather, "")

# normalize() — 모델의 임의·옛 제목 대신 새 서버 상수 제목으로 덮어쓴다
arbitrary = {"sections": [
    {"key": "mirror", "title": "거울이 비춘 지금", "body": "본문입니다."},
    {"key": "weather", "title": "현실의 날씨 — 사주가 보여 주는 배경", "body": "본문입니다."},
    {"key": "step", "title": "두 거울이 건네는 한 걸음", "body": "본문입니다."},
]}
secs2, _ = api.normalize(arbitrary, api.TAROT_SECTION_KEYS)
got_titles = [s["title"] for s in secs2]
check("normalize: 세 단 제목을 서버 상수(타로 풀이·사주 풀이·타로·사주 통합 풀이)로 덮어씀",
      got_titles == ["타로 풀이", "사주 풀이", "타로·사주 통합 풀이"], got_titles)
check("_tarot_section_titles(일반) → 새 상수 제목",
      api._tarot_section_titles({"topicKey": "today"}) == dict(api.TAROT_SECTION_KEYS), api._tarot_section_titles({"topicKey": "today"}))
check("_tarot_section_titles(신년운세) → NEWYEAR_SECTION_TITLES",
      api._tarot_section_titles({"topicKey": "newyear"}) == api.NEWYEAR_SECTION_TITLES, "")
sec_m, _ = api.normalize({"sections": [{"key": "mirror", "title": "마음의 거울", "body": "본문"}]}, [("mirror", "타로 풀이")])
check("normalize: 1단만 보내도 제목 '타로 풀이'", sec_m and sec_m[0]["title"] == "타로 풀이", sec_m[:1])
sec_w, _ = api.normalize({"sections": [{"key": "weather", "title": "날씨", "body": "본문"}]}, [("weather", "사주 풀이")])
check("normalize: 2단만 보내도 제목 '사주 풀이'", sec_w and sec_w[0]["title"] == "사주 풀이", sec_w[:1])

# TAROT_SYSTEM_PROMPT도 3단 역할 분리를 명시한다
sys_t = api.TAROT_SYSTEM_PROMPT
for needle in (
    "1단(타로 풀이)은 카드 이름·방향·그림 장면으로만",
    "2단(사주 풀이)은 주어진 사주 계산값의 실제 글자·수치로만",
    "3단(타로·사주 통합 풀이)은 두 근거를 함께 씁니다",
    "2단(사주 풀이)에서는 카드 이름·정/역방향·그림 상징을 언급하지 않고",
    "1단은 카드 근거만, 2단은 사주 근거만, 3단은 둘 다 씁니다",
):
    check(f"TAROT_SYSTEM_PROMPT 3단 분리: 「{needle[:34]}」", needle in sys_t, "")

if failures:
    print(f"FAIL — {len(failures)}건 실패 (통과 {passed}건)")
    for f in failures:
        print("  ✗", f)
    sys.exit(1)
print(f"PASS — {passed}건 모두 통과")
