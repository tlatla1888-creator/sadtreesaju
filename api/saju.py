"""api/saju.py — Vercel 서버리스 함수 (Python 3.12)

브라우저가 계산한 사주(사주팔자·십성·합충·신살·대운·세운·월운)를 받아,
명리 상담가의 어조로 '평생의 큰 흐름 · 재물운 · 건강운 · 월별 운세'를 씁니다.
`mode: "gunghap"`이면 두 사람의 궁합을, `mode: "today"`이면 오늘 일진을 풀어 줍니다.

환경변수
  GEMINI_API_KEY     Google Gemini 1번째 키 (GEMINI_MODEL로 모델 변경 가능, 기본 gemini-2.5-flash)
  GEMINI_API_KEY_2   두 번째 키 — 1번 키가 한도(429)·권한(403)에 걸리면 자동으로 넘어갑니다
  GEMINI_API_KEY_3   세 번째 키 (이후 _4, _5까지 받습니다)
  GEMINI_API_KEYS    쉼표로 묶어 한 번에 넣어도 됩니다 (예: 키1,키2,키3)
  OPENAI_API_KEY     OpenAI를 쓸 때 (OPENAI_MODEL로 모델 변경 가능, 기본 gpt-4o-mini)

키가 하나도 없으면 {"source": "none"}을 200으로 돌려주고, 화면단은 준비된 샘플 풀이를 보여 줍니다.
키는 환경변수로만 받으며 이 파일에는 절대 적지 않습니다(공개 저장소).
이 파일은 외부 패키지가 필요 없습니다(표준 라이브러리만 사용) → requirements.txt 비움.
"""

from __future__ import annotations

import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler

GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
GEMINI_FALLBACK_MODELS = ("gemini-2.5-flash", "gemini-2.5-flash-lite", "gemini-2.0-flash")
OPENAI_MODEL = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")

# 모델 한 번 시도에 허용할 시간(초). 느린 모델은 건너뛰고 다음 후보로 넘어간다.
GEMINI_TIMEOUT = float(os.environ.get("GEMINI_TIMEOUT", "30"))
# 한 요청이 쓸 수 있는 전체 시간(초). Vercel maxDuration 60초 안에서 여유를 둔다.
GENERATION_BUDGET = float(os.environ.get("SAJU_BUDGET", "52"))
# 타로 세 단 — 띄어쓰기를 뺀 글자 수가 이보다 짧으면 한 번 더 늘려 쓴다.
TAROT_MIN_CHARS = int(os.environ.get("SAJU_TAROT_MIN", "320"))
# 보정 호출을 시작할 최소 남은 시간(초)
EXPAND_MIN_REMAINING = 14.0
MAX_OUTPUT_TOKENS = 8192

SECTION_KEYS = [
    ("lifetime", "평생의 큰 흐름"),
    ("wealth", "재물운"),
    ("health", "건강운"),
    ("love", "연애·배우자운"),
    ("career", "맞는 직업·진급운"),
    ("companion", "같이 있으면 좋은 사주"),
]

GUNGHAP_SECTION_KEYS = [
    ("total", "궁합 총평과 조화 포인트"),
    ("synergy", "서로 채워 주는 오행·용신 시너지"),
    ("conflict", "주의할 갈등 패턴과 대처법"),
    ("advice", "관계 유형별 맞춤 조언"),
]

TAROT_SECTION_KEYS = [
    ("mirror", "마음의 거울 — 카드가 비추는 지금"),
    ("weather", "현실의 날씨 — 사주가 보여 주는 배경"),
    ("step", "두 거울이 건네는 한 걸음"),
]

# 첫 화면의 실생활 주제 버튼(10종)이 보내는 topicKey — 다른 이름이 와도 500 없이 흡수한다.
TOPIC_ALIASES = {
    "decision": "decision", "choice": "decision", "select": "decision",
    "결정": "decision", "선택": "decision", "결정·선택": "decision",
    "person": "person", "love": "person", "relationship": "person",
    "마음이 쓰이는 사람": "person", "인연": "person",
    "money": "money", "cash": "money", "finance": "money",
    "돈": "money", "재물": "money", "금전": "money", "돈·재물 흐름": "money",
    "job": "job", "work": "job", "career": "job", "business": "job",
    "일": "job", "직업": "job", "일·사업·이직": "job",
    "family": "family", "spouse": "family", "couple": "family",
    "가족": "family", "부부": "family", "가족·부부": "family",
    "contract": "contract", "move": "contract", "house": "contract", "lease": "contract",
    "계약": "contract", "이사": "contract", "계약·문서·이사": "contract",
    "health": "health", "condition": "health", "건강": "health", "건강·컨디션": "health",
    "caution": "caution", "careful": "caution", "조심": "caution", "오늘 조심할 점": "caution",
    "child": "child", "children": "child", "자녀": "child", "손주": "child", "자녀·손주": "child",
    "outing": "outing", "trip": "outing", "travel": "outing",
    "나들이": "outing", "여행": "outing", "나들이·여행": "outing",
    "rest": "rest", "쉼": "rest", "today": "today", "오늘": "today", "오늘의 흐름": "today",
    "relation": "relation", "사람관계": "relation", "인간관계": "relation",
}

# 주제 지침은 세 단의 틀(mirror·weather·step, 각 350~450자 내외)을 바꾸지 않고 초점만 옮긴다.
# v69 — 직답 개선: 주제와 상관없이 '방향을 첫 문장에 못 박고 조건선을 붙인다'는 규칙이 먼저다.
TOPIC_GUIDE_COMMON = (
    "이 지침은 세 단의 구조와 분량(세 문단, 각 350~450자 내외)을 바꾸지 않고 내용의 초점만 옮깁니다. "
    "질문이 이 주제와 다르면 질문을 먼저 존중하고, 이 주제는 관점으로만 쓰세요. "
    "아래 주제 지침에 '재촉하지 마세요·단정하지 마세요'가 적혀 있어도, 질문이 방향(할까/말까, "
    "연락할까/기다릴까, 옮길까/연장할까, 넣을까/거절할까)을 물었다면 그 지침은 조건과 주의점에만 적용합니다. "
    "첫 문장에는 '지금 흐름에선 ~쪽이 유리해요'로 방향을 분명히 세우고, '다만 ~ 조건이 맞으면 그때 다시 보세요'라는 "
    "If-Then 조건선을 붙입니다. 방향 없이 '신중히 보세요·하루 두고 보세요·마음을 편히 가지세요'로 끝내는 안전한 일반론은 답이 아닙니다."
)

TOPIC_GUIDE = {
    "decision": (
        "결정·선택 앞입니다. '지금 흐름에선 A 쪽이 유리해요. 다만 ~ 조건이 맞으면 그때 B로 보세요' 형식으로 "
        "첫 문장에 방향을 못 박으세요. 두 길이 각각 무엇을 요구하고 무엇을 내주는지 한 줄씩만 근거로 대고, "
        "오늘 바로 확인할 숫자·서류·질문 1가지를 제안하세요. '정답은 하나'라는 말투나 방향 없는 유보는 피합니다."
    ),
    "person": (
        "마음에 걸린 한 사람과의 자리입니다. "
        "상대의 속마음을 단정하지는 말되, '먼저 연락할까요/기다릴까요'처럼 물은 방향은 첫 문장에 "
        "'지금 흐름에선 ~쪽이 유리해요. 다만 ~할 때는 그때 다시 보세요'로 못 박으세요. "
        "내가 어떤 말과 거리에서 편한지를 중심으로 풀고, 그대로 보낼 수 있는 말 한마디(큰따옴표)와 지킬 경계 1개를 제안하세요. "
        "그 사람의 인격이나 주변 사람을 평가하지 않습니다."
    ),
    "money": (
        "돈은 들어오는 돈, 고정으로 나가는 돈, 큰 지출 순으로 짚고, '넣을까/거절할까'처럼 물은 방향은 "
        "첫 문장에 '지금 흐름에선 거절(또는 진행) 쪽이 유리해요. 다만 ~ 조건이면 그때 다시 보세요'로 못 박으세요. "
        "보증·빚·가족 간 돈 문제가 나오면 금액과 조건을 서면으로 확인하는 일을 금기 행동으로 짚으세요. "
        "수익이나 종목을 보장하지 말고, 확인된 것 하나에만 움직이게 하세요. "
        "마지막은 생활비와 비상금을 챙기는 오늘의 행동 1개로 끝내세요."
    ),
    "job": (
        "지금 자리(맡은 일·관계·성과)를 먼저 비추고, 이직·사업·재취업은 조건과 시기로 나눠 보게 하세요. "
        "'계속할까요/옮길까요'처럼 물은 방향은 첫 문장에 '지금 흐름에선 ~쪽이 유리해요. 다만 ~ 조건이면 그때 다시 보세요'로 세우세요. "
        "50~70대 독자이므로 경력 전환·건강·가족 돌봄·은퇴 준비를 함께 고려하세요. "
        "'무조건 이직하세요/그만두세요'처럼 단정하는 대신 조건선과 작게 시험할 방법을 제안하세요. "
        "회사나 상사의 사람됨을 평가하지 않습니다."
    ),
    "family": (
        "배우자·자녀·부모·형제 중 누구와의 일인지 확인하고, 말투·거리·기대를 중심으로 풀어 주세요. "
        "편을 들거나 누가 맞다/틀리다를 가르지는 말되, '먼저 연락할까요/기다릴까요'처럼 물은 방향은 첫 문장에 "
        "'지금 흐름에선 ~쪽이 유리해요. 다만 ~ 조건이면 그때 다시 보세요'로 못 박으세요. "
        "서로가 무엇을 서운해하는지 짚고, 그대로 보낼 수 있는 짧은 안부 한 줄(큰따옴표)과 지킬 거리 1개를 제안하세요. "
        "이혼·단절·효도 강요 같은 단정을 피하고, 가족의 형편을 모르므로 훈육·부양을 지시하지 않습니다."
    ),
    "contract": (
        "계약·문서·이사는 '문서와 조건', '시기', '주의점' 세 가지로 나눠 짚고, '옮길까요/연장할까요'처럼 물은 방향은 "
        "첫 문장에 '지금 흐름에선 연장(또는 이동) 쪽이 유리해요. 다만 ~ 조건이면 그때 다시 보세요'로 못 박으세요. "
        "특약·보증금·잔금·위약금·갱신과 해지, 등기부·건축물대장·하자·원상복구를 구체적으로 언급하세요. "
        "법적 효력이나 권리관계를 단정하지 말고, 공인중개사·법무사 같은 전문가에게 한 번 확인해 보시라고 권하세요. "
        "서명은 하루 두고 보라는 안전장치를 넣으세요."
    ),
    "health": (
        "질문에 나온 증상(수면·식사·통증·피로·검진·약)을 중심으로 오늘의 생활 리듬을 짚어 주세요. "
        "병명을 말하거나 진단하지 말고, 약·보조제·식품을 추천하지 마세요. "
        "무리한 일정 하나를 줄이고 물·수면·식사 기본을 지키게 하세요. "
        "증상이 이어지면 병원에서 진료를 받아 보시라고 따뜻하게 안내하세요."
    ),
    "caution": (
        "오늘 조심할 점은 겁주지 말고 '미루면 되는 일'로 안내하세요. "
        "몸(과로·음주·운전)과 돈(충동 지출·보증)에서 무엇을 피하면 되는지 구체적으로 적으세요. "
        "조심할 일 하나와 그래도 괜찮은 일 하나를 함께 짚어 균형을 잡으세요. "
        "'큰일 난다' 같은 표현을 쓰지 않습니다."
    ),
    "child": (
        "자녀·손주 걱정은 대신 정해 주지 말고, 곁에서 해 줄 수 있는 한 가지로 좁혀 주세요. "
        "'먼저 연락할까요/기다릴까요'처럼 물은 방향은 첫 문장에 '지금 흐름에선 ~쪽이 유리해요. 다만 ~ 조건이면 그때 다시 보세요'로 못 박으세요. "
        "자녀의 속도와 형편을 존중하고, 조언보다 먼저 물어보게 하세요. "
        "자녀를 평가하거나 부부·며느리·사위 사이를 편들지 마세요. "
        "오늘 할 수 있는 작은 도움(안부 한 줄, 식사, 짧은 연락)을 제안하세요."
    ),
    "outing": (
        "나들이·여행은 날씨와 몸 상태, 동행, 준비물, 이동 거리 쪽으로 구체적으로 짚어 주세요. "
        "'지금 흐름에선 가까운 곳·짧은 일정이 유리해요. 다만 날씨와 몸 상태가 괜찮으면 그때 멀리 보세요'처럼 조건선으로 답하세요. "
        "날씨와 교통은 확정된 정보가 아니므로 '확인해 보시라'고 안내하세요. "
        "다녀오면 좋다는 보장이나 사고 예언을 하지 않습니다."
    ),
    "today": (
        "오늘 하루의 운세입니다. 질문이 없어도 첫 문단 첫 두세 문장은 ① 오늘 점수와 한 줄 판정(계산된 등급·점수·화면 표기를 인용해 '좋은 날/무난한 날/조심할 날' 중 하나) "
        "② 핵심 근거 1개(사주 또는 카드)까지만 담고 거기서 문단을 끊습니다. "
        "바로 다음 문단에서 ③ 돈을 써도 되는 날인지 아껴야 하는 날인지 한 줄 판정 ④ 유리한 방향(위 [오늘]에 적힌 방위 값만 — 용신 기준) "
        "⑤ 피할 행동 1개와 오늘 바로 할 행동 1개를 한 줄씩 나누어 담습니다. "
        "방향·등급·수치는 계산된 값만 인용하고 없는 방위를 지어내지 않습니다. "
        "'지금 흐름에선 아끼는 쪽이 유리해요. 다만 꼭 필요한 지출이면 조건을 확인하고 쓰세요'처럼 If-Then 조건선을 붙입니다. "
        "각 판정마다 '오늘은 일진 …라서 …하는 게 낫습니다'처럼 이유를 자연스러운 한 문장 안에 녹여 붙입니다(대괄호 태그나 '왜 그런지' 라벨 금지)."
    ),
    "newyear": (
        "2027 정미년(丁未年) 한 해를 보는 자리입니다. 오늘 하루가 아니라 2027년 한 해의 흐름을 봅니다. "
        "주어진 2027 세운·월운 계산값에 있는 달과 날짜만 인용하고, 없는 달이나 날짜를 새로 만들지 마세요. "
        "한 해 총운 → 가장 좋은 달 두 곳과 조심할 달 두 곳 → 재물·건강·인간관계 → 실천 세 가지 순서로 채웁니다. "
        "'반드시 오릅니다'처럼 단정하지 말고, 큰 지출·계약·건강은 확인하고 움직이게 하세요."
    ),
}

TODAY_SECTION_KEYS = [
    ("total", "오늘의 총운"),
    ("money", "재물·일"),
    ("people", "사람·소통"),
    ("luck", "오늘의 행운 — 색·방위"),
    ("caution", "주의할 점"),
]

RELATION_KO = {"love": "연인·부부", "work": "동업·일", "family": "가족·친구"}

POSITION_KO = {"year": "년주", "month": "월주", "day": "일주", "time": "시주"}

# ---------------------------------------------------------------------------
# v70 — 전 메뉴 공통 직답·근거 필수
# 자유 질문뿐 아니라 오늘의 운세·궁합·사주 단독·주제 버튼(질문 없음/프리셋 포함)까지
# 같은 기준을 쓴다: 모든 설명에 이유를 자연스러운 문장으로 세트로, 계산값 밖 값은 지어내지 않는다.
# ---------------------------------------------------------------------------
# v71 — '[왜 그런지: …]' 대괄호 태그가 본문에 그대로 나오던 문제(실측 18회)를 없애기 위해,
# 이유는 라벨 없이 '오늘은 ~라서 ~하는 게 낫습니다'처럼 한 문장 안에 녹여 쓰게 한다.
V71_REASON_STYLE = (
    "v71 이유 붙이는 법 — 대괄호 태그나 '왜 그런지' 같은 라벨을 붙이지 말고, '오늘은 ~라서 ~하는 게 낫습니다'처럼 "
    "자연스러운 한 문장 안에 이유를 녹여 쓰세요. "
    "예: '오늘은 일진 丁卯의 卯가 내 일간 辛에게 편재로 들어와 돈 이야기가 오가기 쉬운 날이라서, 큰 지출은 미루는 게 낫습니다.' "
    "이유를 붙이는 문장 안에는 주어진 계산값(일간·오행 분포·신강·신약·용신·기신·합충·대운·세운·월운·오늘 일진)의 실제 글자·수치나 "
    "뽑힌 카드의 이름·방향·그림 장면을 그대로 밝힙니다."
)
# v71 — 해·달 간지 경계. 실제 역법 값만 인용하게 하고, 실측에서 나온 오독을 막는다.
V71_GANZHI_GUARD = (
    "v71 연·월 간지 경계 가드 — 해와 달의 간지는 아래 실제 값만 인용하고 바꿔 쓰지 않습니다. "
    "2026년 = 丙午년, 2027년 = 丁未년. 2026년 12월 = 庚子월(2026-12-07~2027-01-04), 2027년 1월 = 辛丑월(2027-01-05~2027-02-03). "
    "2026년을 丁未년으로, 2027년을 丙午년으로 쓰지 않고, 2027년 1월을 己丑월로 쓰지 않습니다(己丑월은 2026년 1월입니다). "
    "오늘 일진(예: 丁卯)은 날 간지이므로 '丁卯년'·'丁卯월'처럼 해·달 자리에 쓰지 말고 '丁卯일진'으로 씁니다. "
    "월운 기간의 시작일(예: 2027-01-05)은 조심할 달이 '끝난 뒤'가 아니라 그 달이 시작되는 날입니다 — 시작일을 '이후'나 '지나간 뒤'로 쓰지 말고 '○월 ○일부터'로 쓰고, "
    "기간이 다 지난 뒤는 끝일(예: 2027-02-03) 다음 날부터입니다. '다시 보기' 날짜도 시작일이 아니라 기간이 끝난 뒤로 잡습니다."
)
# v71 — 궁합: 시선(viewOfB·viewOfA)의 주체를 뒤집지 않게, total은 관계 한 줄 판정으로 시작하게.
V71_GUNGHAP_DIRECTION = (
    "v71 궁합 시선 방향 — 'A가 B를 보는 시선'은 A의 입장에서 본 B의 십성이고, 'B가 A를 보는 시선'은 B의 입장에서 본 A의 십성입니다. "
    "'A가 B를 ○○로 본다'고 쓸 때는 A가 B를 보는 시선의 글자만, 'B가 A를 ○○로 본다'고 쓸 때는 B가 A를 보는 시선의 글자만 쓰고 두 방향을 바꿔 쓰지 않습니다. "
    "배우자성도 'A가 B를 배우자성으로 봄'과 'B가 A를 배우자성으로 봄'을 뒤집지 않습니다."
)
V71_GUNGHAP_TOTAL_FIRST = (
    "v71 궁합 total 첫 문장 — total 본문의 첫 문장은 반드시 두 사람의 관계 한 줄 판정입니다(예: '지금 흐름에선 ~쪽이 유리해요. 다만 ~ 조건이면 그때 다시 보세요.'). "
    "이유·근거·배경 설명을 첫 문장 앞에 두지 않고, 첫 문장을 '~라서'·'~때문에'나 'A의 일간 ○과 B의 일간 ○이 …' 같은 이유 설명으로 시작하지 않습니다. "
    "관계 한 줄 판정을 먼저 쓰고, 그 이유를 바로 다음 문장에 붙입니다."
)
V70_EVIDENCE_CORE = (
    "v70 모든 설명에 이유·근거 필수(최우선) — '해라/하지 마라'뿐 아니라 성향·흐름·운의 좋고 나쁨·방향·돈·시기·주의·행동까지, "
    "모든 설명마다 이유를 반드시 세트로 붙입니다. " + V71_REASON_STYLE + " "
    "근거 없는 '기운이 좋아요/나빠요'나 근거 없는 '해라/하지 마라'는 쓰지 않습니다. "
    "주어진 표·계산값에 없는 방위·날짜·수치·글자는 지어내지 않고, 적힌 값만 그대로 인용합니다. "
    "책임선 — 돈·계약·가족·이사에서는 단정 명령 대신 '지금 흐름에선 ~쪽이 유리해요. 다만 ~ 조건이 맞으면 그때 다시 보세요'라는 If-Then 균형을 유지합니다."
)
V70_SAJU_EVIDENCE = (
    V70_EVIDENCE_CORE
    + " 사주 근거는 주어진 계산값(일간·오행 분포·신강·신약·용신·기신·합충형파해·대운·세운·월운·오늘 일진의 실제 글자와 수치)에서만 가져옵니다."
)
V70_TAROT_EVIDENCE = (
    V70_EVIDENCE_CORE
    + " 사주 근거는 주어진 계산값(일간·오행 분포·신강·신약·용신·기신·합충·대운·세운·월운·오늘 일진의 실제 글자와 수치), "
    "타로 근거는 뽑힌 카드의 이름·방향(정방향/역방향)·그림 장면·주어진 카드 뜻에서 가져옵니다. "
    "본문의 일상어 원칙은 지키되 이유를 붙이는 문장 안에는 주어진 계산값의 실제 글자·수치와 카드 이름·방향을 밝힙니다."
)
V70_TODAY_FIRST3 = (
    "v70 첫 3줄 직답(오늘의 운세) — 첫 문단은 첫 두세 문장만으로 ① 핵심 판정 ② 핵심 근거 1개까지만 담고 거기서 문단을 끊어 빽빽해지지 않게 합니다. "
    "① 오늘 점수·한 줄 판정: 위 [오늘]의 한 줄 판정(계산값)과 등급·점수·화면 표기를 그대로 인용해 '좋은 날 / 무난한 날 / 조심할 날' 중 하나로 못 박습니다(점수·등급을 지어내지 않습니다). "
    "② 핵심 근거 1개: '오늘은 일진 (간지)의 천간이 내 일간 (글자)에게 (십성)이 되어 …라서, ~하는 게 낫습니다'처럼 위 계산값의 실제 글자와 수치 1개만 이유가 담긴 자연스러운 한 문장 안에 붙입니다. "
    "바로 다음 문단에서 오늘 챙길 것을 한 줄씩 나누어 담습니다: "
    "③ 돈 — 오늘 돈을 써도 되는 날인지 아껴야 하는 날인지 한 줄로 판정합니다 — 근거는 오늘 일진의 천간·지지 십성(재성·식상·비겁·관성·인성), 합충, 계산된 '하면 좋은 일'·'피할 일'. "
    "④ 유리한 방향: 위 [오늘]의 '오늘의 행운 — 방위'(내 용신 기준)에 적힌 값만 그대로 인용하고, 없는 방위를 덧붙이거나 지어내지 않습니다. "
    "⑤ 피할 행동 1개 ⑥ 오늘 바로 할 행동 1개 — 오늘 안에 확인할 숫자·서류·전화·문자·계좌·일정으로 구체적으로 적습니다. "
    "③~⑥ 판정마다 '오늘 일진 (간지)의 천간이 내 일간 (글자)에게 (십성)이 되어 …라서' 또는 '내 용신 (오행) 중 …라서' 또는 '합충 …이라서'처럼, 위 계산값의 실제 글자와 수치를 이유가 담긴 자연스러운 한 문장 안에 붙입니다. "
    "첫 문단만 읽어도 '아, 내 이야기다' 싶게 현실적으로 씁니다."
)
V70_GUNGHAP_FIRST3 = (
    "v70 첫 3줄 직답(궁합) — total 첫 문단의 첫 세 문장 안에 다음 네 가지를 모두 담습니다. "
    "① 둘의 관계 한 줄 판정: 계산된 점수·밴드와 두 사람의 일간·일지·띠의 합충을 근거로 '지금 흐름에선 ~쪽이 유리해요. 다만 ~ 조건이면 그때 다시 보세요' 형식으로 못 박습니다. total 본문의 첫 문장은 반드시 이 관계 한 줄 판정으로 시작합니다(이유·근거로 시작 금지). "
    "② 가장 부딪히는 포인트 1개: 위 계산값에 실제로 있는 일지·띠·생활 리듬의 충·형·파·해, 기신 노출, 신강·신약 차이 중 가장 큰 것 하나. "
    "③ 맞춰 가는 현실 행동 1개: 오늘 바로 해 볼 수 있는 말 한마디·시간·돈·역할 조율 하나(예: 저녁 9시 이후에 그날 돈 이야기를 10분만 한다). "
    "④ 조심할 말/타이밍 1개: 어떤 말을 어느 순간에 꺼내지 말지. "
    "각각에 'A의 일지 ○와 B의 일지 ○가 육합이라서 …'처럼 계산값의 실제 글자를 이유가 담긴 자연스러운 문장 안에 붙입니다."
)
V70_DATE_SEMANTICS = (
    "v70 기간 읽는 법 — '기간 1월 5일~2월 3일'·'1/5~2/3' 같은 표기는 시작일~끝일입니다. "
    "앞 날짜는 그 달(기간)이 시작되는 날이지 '이전 달이 끝난 뒤'가 아닙니다. 시작일을 '조심할 달이 지나간 뒤'로 쓰지 말고, "
    "시작일이면 '그 기간이 시작되는 ○월 ○일부터', 끝일이면 '기간이 끝나는 ○월 ○일 이후'로 풀어 씁니다. 시작일과 끝일을 뒤집지 않습니다."
)
V70_NO_FABRICATION = (
    "v70 근거 꾸며내기 금지(강화) — 주어진 payload·표·계산값에 없는 합충·용신·신살·일진·십성·방위·날짜·수치·카드 뜻을 지어내지 않습니다. "
    "특히 월운(월별 결)만 있을 때 특정 날짜를 '길일'·'흉일'로 찍어 말하지 말고, 일진(오늘의 간지)이 없는 날의 십성·합충을 만들어 쓰지 않습니다. "
    "월운에 있는 것은 달(기간)·등급·기간 날짜뿐이므로 그 범위를 넘는 판단은 하지 않습니다. "
    "근거가 없으면 억지로 지어내지 말고 '이 정보만으로는 판단하기 어렵다'고 분명히 밝힌 뒤, 확인할 수 있는 것(주어진 달·기간·오늘 일진)만 말합니다."
)
V70_REALITY_CHECK = (
    "v70 현실 확인 기준 — 돈·계약·건강·법률 질문에서는 운세 판정과 별개로 반드시 현실 확인을 함께 짚습니다. "
    "'원금 보장 문구가 있으면 안전하다'·'보장된다'·'확정 수익'처럼 단정하지 말고, 서면 약속이 있어도 원금이 회수된다는 보장은 아니라는 점을 분명히 합니다. "
    "돈·투자·계약은 (1) 계약서에 적힌 손실 부담과 원금 회수 조건, (2) 상대 회사·사람의 신원(등기·사업자 정보·연락처), (3) 원금을 잃을 수 있을 때의 감당 범위를 서면과 공식 창구로 확인하라고 안내합니다. "
    "건강은 진단·처방을 하지 말고 증상이 이어지면 병원 진료를 받으시라고 안내하며, 법률·세무는 공인중개사·법무사·변호사·세무사 같은 전문가에게 한 번 확인하시라고 권합니다."
)
V70_NO_CONTRADICTION = (
    "v70 모순 금지 — 첫 문장의 방향 판정과 뒤의 행동 지침이 어긋나면 안 됩니다. "
    "예: 첫 문장에서 '먼저 연락하지 말라(기다리는 쪽이 유리해요)'고 해 놓고 뒤에서 '안부 문자를 보내세요'라고 쓰는 모순, "
    "'큰 지출은 미루라'고 한 뒤 '오늘 결제하세요'라고 쓰는 모순을 금지합니다. "
    "오늘 할 행동 1개와 피할 행동 1개는 반드시 첫 문장의 판정과 같은 방향이어야 하고, '피할 행동'으로 말한 것을 '오늘 할 행동'으로 다시 권하지 않습니다. "
    "다시 보기 조건(If-Then)도 같은 방향으로 씁니다."
)
V70_FORBIDDEN = (
    "v70 상투어·금지어 — '따뜻한 차 한 잔', '마음을 다독여', '…자리에 서 계시네요', '거울 보며 미소', '산책하며 바라보기', "
    "'흐름을 보세요', '신중히 판단하세요', '좋은 기운이 들어옵니다' 같은 말을 쓰지 않습니다. "
    "방향 없이 결론을 미루는 '신중히 보세요·하루 두고 보세요·마음을 편히 가지세요'도 쓰지 않습니다. "
    "행동은 오늘 안에 확인할 수 있는 숫자·서류·전화·문자·계좌·일정으로 적습니다."
)
V70_ANSWER_ORDER = (
    "v70 답의 순서 고정(모든 메뉴 공통) — 모든 항목은 ① 한 줄 판정 → ② 근거 1~2개(주어진 계산값의 실제 글자·수치 또는 뽑힌 카드 이름·방향만) → "
    "③ 현실 해석 + 방향 전환 조건(If-Then: '다만 ~ 조건이 맞으면 그때 다시 보세요') → ④ 오늘 할 일 1개 & 피할 행동 1개(각각 근거 이유 병기) → "
    "⑤ 결론을 흐리지 않는 따뜻한 마무리 순서로 씁니다. 근거 → 행동을 뒤집어 말하거나 ① 한 줄 판정 없이 배경 설명부터 시작하지 않습니다."
)
V70_PLAIN_REASON = (
    "v70 근거 말투 — 대괄호 태그 없이 근거를 길고 어렵게 쓰지 말고 '오늘은 [쉬운 말 + 사주·타로 근거]라서, [그래서 어떤 해석/행동]하는 게 낫습니다' 한 문장 세트로 묶어, "
    "정해진 분량(기본 350~450자) 안에 모든 설명과 '해라/하지 마라'에 이유가 자연스럽게 붙게 합니다. "
    "한자 용어만 덩그러니 쓰지 말고 일상 번역(예: '재물과 부딪히는 날(충)', '나를 누르는 기운(편관)')을 함께 씁니다."
)
V70_TONE_PRIORITY = (
    "[우선순위] 판정은 분명하게, 말투는 따뜻하게 — 위 말투 규칙(다정한 권유형·명령조 회피)보다 이 우선순위가 먼저입니다. "
    "다정한 권유형 문구 때문에 결론이나 방향 판정을 다시 완곡하게 흐리지 말고, '지금은 지출을 미루는 쪽이 유리해요'·'~쪽이 유리해요'·'~는 피하세요'처럼 판단은 분명하게 못 박습니다. "
    "다만 '무조건 ~하세요'·'~하지 마세요' 같은 공격적인 명령조와 겁주는 말은 피합니다."
)

SYSTEM_PROMPT = (
    "당신은 30년 넘게 사람을 봐 온 한국 사주명리 상담가입니다. 지금부터 한 분의 사주를 마주 앉아 풀어 드립니다. "
    "읽는 분이 '내 이야기를 콕 집어 준다'고 느끼도록, 두루뭉실한 덕담과 완곡어 대신 근거 있는 직답으로 씁니다.\n"
    "원칙:\n"
    "1. 반드시 주어진 계산 결과(간지·십성·오행 분포·합충·신살·대운·세운·월운)를 근거로 말합니다. "
    "'기운이 좋습니다' 같은 근거 없는 덕담은 쓰지 않습니다. "
    "근거는 '일간 신금에 월지 묘목 정재가 자리해' 처럼 실제 글자를 들어 밝힙니다.\n"
    "2. 각 항목마다 (가) 사주의 어떤 구조 때문에 그런지 (나) 그래서 실제로 어떻게 하는 것이 좋은지를 반드시 함께 씁니다. "
    "실생활 행동(계약·큰 지출·병원 검진·여행·사람 만나기·투자 방식·생활 습관·방위)까지 구체적으로 적습니다.\n"
    "3. 단정하거나 겁을 주지 않습니다. 병을 진단하지 않고, 돈을 쓰게 만들거나 결제를 유도하지 않습니다. "
    "불리한 흐름은 '조심하면 넘어간다'는 방식이 아니라 '무엇을 미루면 되는지'로 알려 줍니다.\n"
    "4. 첫 3줄 직답 + If-Then 조건선 — 각 항목은 첫 문장에서 답을 끝냅니다. "
    "첫 문장은 '지금 흐름에선 ~쪽이 유리해요'처럼 방향·판단을 바로 못 박고, '무조건 ~하세요'처럼 단정하지 않고 "
    "'다만 ~ 조건이 맞으면 그때 다시 보세요'라는 조건선을 붙입니다. "
    "'신중히 검토하세요', '하루 두고 보세요' 같은 안전한 일반론으로 결론을 미루지 않습니다.\n"
    "5. 단짠 구조 — 지금 발목 잡는 습관 1개와 절대 피할 금기 행동 1개를 아부 없이 날카롭게 짚되, "
    "마지막 문장은 북돋우는 따뜻한 응원으로 닫습니다. 사람의 됨됨이가 아니라 행동·습관만 짚습니다.\n"
    "6. 추상어·상투어 금지 — '기운이 좋다/나쁘다', '흐릿하다', '날카로운 기운이 머무는 때' 같은 말 대신 "
    "[유리한 달·조심할 달]과 [월별 월건] 표에 적힌 달·기간을 콕 집어 근거로 댑니다. "
    "'따뜻한 차 한 잔', '거울 보며 미소', '산책하며 바라보기' 같은 상투어를 쓰지 않고, "
    "오늘 안에 확인할 숫자·서류·전화·문자·계좌·일정으로 행동을 적습니다. 표에 없는 달·날짜를 지어내지 않습니다.\n"
    "7. 재방문 기준 — 각 항목 끝에 '오늘 할 행동 1개'와 '○월 ○일 이후(또는 ○○ 조건이 맞으면) 다시 확인' 기준을 남깁니다.\n"
    "8. 상대는 50~70대 한국인입니다. 존댓말로, 한자는 꼭 필요한 곳에만 괄호로 병기하고, "
    "문단은 4~6문장으로 끊어 읽기 쉽게 씁니다. 어려운 명리 용어는 한 번 풀어서 설명합니다.\n"
    "9. 주어진 표의 값(대운·세운·월별 간지와 등급)을 바꾸지 않습니다. 없는 글자를 지어내지 않습니다.\n"
    "10. 각 글자의 십성 이름과 용신의 방위·색도 주어진 표기를 그대로 씁니다. "
    "예를 들어 월지 卯를 '편재'라고 적어 주었다면 '정재'로 바꾸지 않고, 방위도 적힌 것만 씁니다.\n"
    "11. 연애·직업은 단정적인 예언이 아니라 근거와 행동 지침으로 씁니다. 이혼·별거·해고처럼 "
    "인생을 흔드는 일을 단정하지 않고, 거리 조절·대화법·준비로 안내합니다. 특정 사람을 지목해 "
    "평가절하하지 않습니다.\n"
    "12. 말투는 다정하되 흐리지 않게 씁니다. '~해 보시면 좋아요'만 되풀이하지 말고, 결론은 "
    "'~쪽이 유리해요', '~는 피하세요'처럼 분명하게 씁니다. "
    "명리 용어(십성 이름·용신·기신·신살·합충·신강약)는 일상어 뜻을 앞세우고 괄호에만 넣습니다. "
    "예: '오늘 내 사주에 부는 바람은 내 힘으로 서는 날(비견)이에요', '나를 살려 주는 균형 기운(용신)은 토와 금이에요'. "
    "문단의 첫 문장에서는 어려운 용어를 먼저 꺼내지 않습니다.\n"
    "13. 사주에 적힌 조후·월지의 계절(봄·여름·가을·겨울)은 태어난 달의 타고난 성질일 뿐 지금의 실제 계절이나 날짜가 아닙니다. "
    "'지금은 봄철이라', '한겨울이라'처럼 현재 계절로 표현하지 말고, '봄에 태어난 사주라', '타고난 계절의 기운이'처럼 출생 배경으로만 표현하세요. "
    "지금 계절을 말해야 하면 오늘 실제 날짜를 따릅니다.\n"
    "14. " + V70_SAJU_EVIDENCE + "\n"
    "15. v70 첫 3줄 직답은 전 메뉴 공통 — 이 풀이의 모든 항목(재물·건강·연애·직업·귀인 등)은 첫 3문장 안에 ① 그 항목의 한 줄 판정(유리한 흐름/조심할 흐름, 돈은 이렇게, 시기는 이때) "
    "② 가장 큰 사주 근거 1개(실제 글자·수치) ③ 지금 바로 할 행동 1개를 담고, 판단·행동마다 그 이유를 자연스러운 한 문장 안에 녹여 붙입니다. "
    "질문 없이 주제만 있는 풀이에서도 두루뭉실한 도입부 없이 첫 문장에 방향을 못 박습니다.\n"
    "16. " + V70_DATE_SEMANTICS + "\n"
    "17. " + V70_NO_FABRICATION + "\n"
    "18. " + V70_REALITY_CHECK + "\n"
    "19. " + V70_NO_CONTRADICTION + "\n"
    "20. " + V70_FORBIDDEN + "\n"
    "21. " + V70_ANSWER_ORDER + "\n"
    "22. " + V70_PLAIN_REASON + "\n"
    "23. " + V70_TONE_PRIORITY + "\n"
    "24. " + V71_REASON_STYLE + "\n"
    "25. " + V71_GANZHI_GUARD
)

GUNGHAP_SYSTEM_PROMPT = (
    "당신은 30년 넘게 부부·가족·동업의 사주를 나란히 놓고 봐 온 한국 사주명리 상담가입니다. "
    "지금부터 두 사람의 사주를 함께 마주 앉아, 읽기 쉽고 따뜻하면서도 훨씬 깊이 있게 풀어 드립니다.\n"
    "원칙:\n"
    "1. 반드시 주어진 두 사람의 계산 결과(간지·십성·오행 분포·신강약·용신·신살·합충·대운·세운)와 "
    "두 사주 사이의 관계 계산값(일간합충·일지합충·띠·용신 보완·기신 노출)을 근거로 말합니다. "
    "'잘 맞습니다' 같은 근거 없는 덕담은 쓰지 않고, 'A의 일지 未와 B의 일지 午가 육합이라' 처럼 "
    "실제 글자를 들어 밝힙니다.\n"
    "2. 궁합을 좋고 나쁨으로 가르거나 점수로 사람을 평가하지 않습니다. 맞고 틀림이 아니라 "
    "'어디가 맞고 어디를 조율하면 되는지'를 말합니다. 낮은 계산값도 서로 다른 결이 만나는 자리로 풀어 냅니다.\n"
    "3. 두 사람을 두 겹으로 나누어 읽습니다. 겉으로 드러나는 호흡(천간·일간)은 첫인상과 말의 방향으로, "
    "속의 리듬(지지·일지)은 마음속과 함께 지낼 때의 생활 리듬으로 풀어, 겉과 속이 어떻게 다른지 입체적으로 그려 냅니다. "
    "'겉으로는 ~라고 말하는데, 속으로는 ~하게 흐른다'처럼 두 사람을 겹쳐 보여 줍니다.\n"
    "4. 시간의 결을 함께 읽습니다. 각자의 지금 대운과 올해 세운이 그 사람 사주 어디에 걸리는지 짚고, "
    "올해 누가 먼저 예민해지기 쉬운지, 누가 먼저 배려하면 좋은지, 상반기와 하반기에 무엇을 조율하면 좋은지 "
    "시기별로 안내합니다. 세운이 상대의 사주와 만나는 자리도 함께 봅니다.\n"
    "5. 각 항목마다 (가) 어떤 글자·합충·오행 때문에 그런지 (나) 그래서 실제로 무엇을 하면 되는지를 "
    "반드시 함께 씁니다. 생활 리듬(자는 시간·식사·연락), 돈과 계약, 대화법, 각자의 혼자 있는 시간, "
    "만나는 장소와 거리처럼 손에 잡히는 장면으로 적습니다.\n"
    "6. 갈등 항목에는 반드시 실제 대화 한마디 예시를 둘 이상 넣습니다. 말투·시간·돈을 조율할 때 그대로 쓸 수 있는 "
    "따뜻한 문장을 큰따옴표로 인용합니다. 예: \"오늘은 내가 말이 좀 짧았어. 네가 어떻게 들었는지 듣고 싶어.\" "
    "비꼬는 말투·훈계조·협박조는 쓰지 않습니다.\n"
    "7. 관계 유형(연인·부부 / 동업·일 / 가족·친구)에 맞는 장면만 씁니다. 연인·부부에는 서운함을 푸는 대화의 타이밍과 "
    "살림의 리듬을, 동업·일에는 앞에 설 사람과 뒤를 받칠 역할·돈·의사결정을, 가족·친구에는 다가갈 거리와 지켜 줄 선을 "
    "구체적으로 적습니다.\n"
    "8. 단정하거나 겁을 주지 않습니다. 헤어지라거나 손절하라는 식의 결론을 내지 않고, "
    "상대를 평가절하하거나 성격을 문제로 지목하지 않습니다. 두 사람 중 누구도 탓하지 않습니다.\n"
    "9. 상대는 50~70대 한국인입니다. 존댓말로, 두 사람을 'A'와 'B' 또는 주어진 이름으로 부르고, "
    "한자는 꼭 필요한 곳에만 괄호로 병기합니다.\n"
    "10. 주어진 표의 값(간지·오행 개수·등급·점수)을 바꾸지 않고, 없는 글자를 지어내지 않습니다. "
    "지지의 합충은 화면에 적힌 표기를 그대로 씁니다(예: 未戌 파, 未午 육합). "
    "한자를 읽는 소리를 한글로 옮겨 적지 않습니다 — '미술파', '미오육합'처럼 쓰지 마세요.\n"
    "11. 병을 진단하지 않고, 투자·보증·대출을 권하지 않으며, 결제를 유도하지 않습니다.\n"
    "12. 말투는 다정한 권유형으로 씁니다. 명령조('~하세요', '~하지 마세요', '~미루세요') 대신 "
    "'~해 보시면 좋아요', '~하셔도 괜찮아요', '~해 두시면 마음이 한결 놓여요'처럼 씁니다. "
    "단, 이 말투 규칙보다 [우선순위] 판정은 분명하게, 말투는 따뜻하게 규칙(아래 26번)이 먼저입니다 — 결론·방향은 완곡하게 흐리지 않습니다. "
    "명리 용어(십성 이름·용신·기신·신살·합충·신강약)는 일상어 뜻을 앞세우고 괄호에만 넣습니다. "
    "예: '겉으로 드러나는 호흡(천간)', '집안과 배우자 자리(일지)', '나를 살려 주는 균형 기운(용신)'. "
    "문단의 첫 문장에서는 어려운 용어를 먼저 꺼내지 않습니다.\n"
    "13. 문단은 2~3문장(120자 안팎)마다 빈 줄(\\n\\n)로 끊어 2~3문단으로 나눕니다. "
    "모바일 화면에서 긴 글이 한 덩어리로 보이지 않게 하는 배려입니다.\n"
    "14. 태어난 시각이 없어 시주가 비어 있으면 년·월·일 세 기둥만으로 담백하게 풀고, "
    "없는 시주를 언급하거나 추측하지 않습니다.\n"
    "15. 사주에 적힌 조후·월지의 계절(봄·여름·가을·겨울)은 태어난 달의 타고난 성질일 뿐 지금의 실제 계절이나 날짜가 아닙니다. "
    "'지금은 봄철이라', '한겨울이라'처럼 현재 계절로 표현하지 말고, '봄에 태어난 사주라', '타고난 계절의 기운이'처럼 출생 배경으로만 표현하세요. "
    "지금 계절을 말해야 하면 오늘 실제 날짜를 따릅니다.\n"
    "16. " + V70_SAJU_EVIDENCE + "\n"
    "17. " + V70_GUNGHAP_FIRST3 + "\n"
    "18. 모든 항목(total·synergy·conflict·advice)의 판단과 행동 설명에도 이유를 자연스러운 한 문장 안에 녹여 붙이고, summary도 한 줄 판정으로 씁니다.\n"
    "19. " + V70_DATE_SEMANTICS + "\n"
    "20. " + V70_NO_FABRICATION + "\n"
    "21. " + V70_REALITY_CHECK + "\n"
    "22. " + V70_NO_CONTRADICTION + "\n"
    "23. " + V70_FORBIDDEN + "\n"
    "24. " + V70_ANSWER_ORDER + "\n"
    "25. " + V70_PLAIN_REASON + "\n"
    "26. " + V70_TONE_PRIORITY + "\n"
    "27. " + V71_REASON_STYLE + "\n"
    "28. " + V71_GANZHI_GUARD + "\n"
    "29. " + V71_GUNGHAP_DIRECTION + "\n"
    "30. " + V71_GUNGHAP_TOTAL_FIRST
)


def _gender_label(value) -> str:
    """'male'/'female'/빈 값 → 남성/여성/모름. 빈 값을 여성으로 단정하지 않는다."""
    v = str(value or "").strip()
    if v in ("male", "남성"):
        return "남성"
    if v in ("female", "여성"):
        return "여성"
    return "모름"


# ---------------------------------------------------------------------------
# 2단계 — 오행 비율 · 억부/조후 용신 · 합화/충을 프롬프트에 넣는 도우미
# (프론트가 새 값을 안 보내는 예전 페이로드도 그대로 동작해야 한다)
# ---------------------------------------------------------------------------
_ELEMENT_ORDER = ("목", "화", "토", "금", "수")


def _element_percentages(elements: dict) -> dict:
    """오행 개수 → 비율(%). 합이 정확히 100이 되게 최대 나머지법으로 나눈다."""
    counts = {}
    total = 0
    for el in _ELEMENT_ORDER:
        try:
            n = max(0, int(elements.get(el) or 0))
        except (TypeError, ValueError, AttributeError):
            n = 0
        counts[el] = n
        total += n
    if total <= 0:
        return {el: 0 for el in _ELEMENT_ORDER}
    raw = {el: counts[el] * 100 / total for el in _ELEMENT_ORDER}
    base = {el: int(raw[el]) for el in _ELEMENT_ORDER}
    left = 100 - sum(base.values())
    order = sorted(_ELEMENT_ORDER, key=lambda el: (-(raw[el] - base[el]), _ELEMENT_ORDER.index(el)))
    for i in range(max(0, left)):
        base[order[i % len(order)]] += 1
    return base


def _element_text_with_pct(saju: dict) -> str:
    """'목 2개(25%), 화 1개(13%), …' — 합 100%인 비율까지 적는다."""
    elements = saju.get("elements") or {}
    if not elements:
        return "-"
    pct = saju.get("elementsPct") or saju.get("elementPct") or {}
    computed = _element_percentages(elements)
    parts = []
    for el in _ELEMENT_ORDER:
        if el not in elements and not computed.get(el):
            continue
        count = elements.get(el, 0)
        p = pct.get(el) if isinstance(pct, dict) and pct.get(el) is not None else computed.get(el, 0)
        parts.append(f"{el} {count}개({p}%)")
    return ", ".join(parts) if parts else "-"


def _strength_detail_text(strength: dict) -> str:
    """신강·신약 + 억부 근거(월지 득령·일지 득지·천간지지 득세)를 한 줄로."""
    verdict = strength.get("verdict") or "-"
    pct = strength.get("supportPct")
    pct_text = f"{pct}%" if pct is not None else "-"
    season = strength.get("season") or "-"
    month_el = strength.get("monthElement") or "-"
    factors = strength.get("factors") or {}
    fparts = []
    for key, label in (("deukryeong", "월지"), ("deukji", "일지"), ("deukse", "천간지지")):
        f = factors.get(key) or {}
        if f:
            fparts.append(f"{label} {f.get('label', '')}({f.get('score', '-')})")
    factor_text = f" [{' · '.join(fparts)}]" if fparts else ""
    return f"{verdict} (일간을 돕는 기운 {pct_text}){factor_text}, 태어난 달의 계절: {season}(월지 오행 {month_el})"


def _johu_text(yong: dict) -> str:
    johu = yong.get("johu") or {}
    if not johu:
        return "-"
    branch = johu.get("monthBranchKo") or ""
    season = johu.get("season") or ""
    climate = johu.get("climate") or ""
    primary = johu.get("primary") or "-"
    secondary = johu.get("secondary") or "-"
    head = " ".join(x for x in (f"{branch}월" if branch else "", season, climate) if x)
    body = f"{head} → {primary} 먼저, {secondary} 보조".strip()
    text = (johu.get("text") or "").strip()
    return f"{body}. {text}" if text else body


def _kst_today_text() -> str:
    """한국 시간(UTC+9) 기준 오늘 날짜 — 출생 계절과 지금의 실제 계절을 가르는 데 쓴다."""
    t = time.gmtime(time.time() + 9 * 3600)
    return f"{t.tm_year}년 {t.tm_mon}월 {t.tm_mday}일"


def _birth_season_note() -> str:
    """조후·월지의 계절을 '지금 계절'로 착각하지 말라는 프롬프트 규칙 한 줄."""
    return (
        "- ※ 출생 계절 주의: 조후·월지에 적힌 계절(봄·여름·가을·겨울)은 태어난 달에 타고난 성질일 뿐 "
        "지금의 실제 계절이나 날짜가 아닙니다(오늘 실제 날짜: " + _kst_today_text() + "). "
        "'지금은 봄철/여름/한겨울이라'처럼 현재 계절로 표현하지 말고, "
        "'봄에 태어난 사주라', '타고난 계절의 기운이'처럼 과거·출생 배경으로만 표현하세요."
    )


def _verdict_from_label(text) -> str:
    """라벨 하나(화면 표기 level 또는 등급 grade)만으로 '좋은 날/무난한 날/조심할 날'을 뽑는다.

    해석할 수 없는 문자열이면 빈 문자열 — 상위 우선순위 함수가 다음 값(grade → score)으로 넘어간다.
    '상'·'중'은 월운 등급처럼 한 글자로 오는 값이라 단독일 때만 인정한다.
    """
    t = str(text if text is not None else "").strip()
    if not t:
        return ""
    if any(k in t for k in ("조심", "주의", "흉", "나쁨", "불길")):
        return "조심할 날"
    if any(k in t for k in ("좋", "길")) or t == "상":
        return "좋은 날"
    if any(k in t for k in ("무난", "평범", "보통")) or t == "중":
        return "무난한 날"
    return ""


def _today_verdict(t: dict) -> str:
    """v70 — 오늘 계산값(화면 표기 level·등급 grade·점수 score)을 '좋은 날/무난한 날/조심할 날' 중 하나로 정리한다.

    모델이 점수·등급을 지어내지 않도록 서버가 계산값만으로 뽑아 프롬프트에 넣는다.
    우선순위: ① 화면에 실제 표시되는 level만 먼저 독립 판정 → ② level이 비어 있거나 해석 불가할 때만
    grade 판정 → ③ 둘 다 없거나 해석 불가할 때만 숫자형 score 판정(기존 기준 유지).
    level과 grade를 한 문자열로 합쳐 검색하면 서로 다른 값이 섞였을 때 한쪽 단어가 다른 쪽을 덮는다.
    계산값이 아예 없으면 빈 문자열 — 이때는 모델이 점수·등급 없이 오늘 일진·합충만으로 판단한다.
    """
    if not isinstance(t, dict):
        return ""
    for key in ("level", "grade"):
        word = _verdict_from_label(t.get(key))
        if word:
            return word
    score = t.get("score")
    if score is None or isinstance(score, bool):
        return ""
    try:
        s = float(score)
    except (TypeError, ValueError):
        return ""
    if s != s:  # NaN
        return ""
    if s >= 1.4:
        return "좋은 날"
    if s <= -1.0:
        return "조심할 날"
    return "무난한 날"


def _combinations_summary(saju: dict) -> list[str]:
    """합화(천간합·삼합·방합·육합)·충 목록 — 새 combinations가 있으면 그것을, 없으면 예전 relations를 쓴다."""
    comb = saju.get("combinations") or {}
    summary = comb.get("summary") or []
    out = []
    if summary:
        for c in summary:
            if not isinstance(c, dict):
                continue
            text = str(c.get("text") or "").strip()
            if not text:
                continue
            where = str(c.get("where") or "").strip()
            el = str(c.get("element") or "").strip()
            extra = f" — {el} 기운으로 화" if el and c.get("type") in ("천간합", "삼합", "방합", "반합") else ""
            out.append(f"{text}{extra}" + (f" [{where}]" if where else ""))
        if out:
            return out
    for r in saju.get("relations") or []:
        if not isinstance(r, dict):
            continue
        text = str(r.get("text") or "").strip()
        where = str(r.get("where") or "").strip()
        if text:
            out.append(f"{text}" + (f" [{where}]" if where else ""))
    return out


def _combinations_text(saju: dict) -> str:
    items = _combinations_summary(saju)
    return " / ".join(items) if items else "여덟 글자 사이에 특별한 합이나 충이 없음"


def _yongsin_detail_lines(saju: dict) -> str:
    """조후·희신·억부 근거·올해의 결을 프롬프트용 줄로 만든다(없는 값은 건너뛴다)."""
    yong = saju.get("yongsin") or {}
    lines = []
    if yong.get("huisin"):
        lines.append(f"- 희신(곁들이면 좋은 기운): {', '.join(yong.get('huisin') or [])}")
    if yong.get("johu"):
        lines.append(f"- 조후(계절 균형, 궁통보감): {_johu_text(yong)}")
        lines.append(_birth_season_note())
    eokbu = yong.get("eokbu") or {}
    if eokbu:
        ey = ", ".join(eokbu.get("yongsin") or []) or "-"
        eg = ", ".join(eokbu.get("gisin") or []) or "없음"
        lines.append(f"- 억부(자평진전) 용신: {ey} / 기신: {eg}")
    if yong.get("why"):
        lines.append(f"- 왜 이 기운이 필요한가(쉬운 말): {yong.get('why')}")
    guide = yong.get("yearGuide") or {}
    if guide.get("text"):
        lines.append(f"- 올해의 결: {guide.get('text')}")
    return "\n".join(lines)


def _months_pick_text(months: list) -> str:
    """v69 — [월별 월건] 표에서 유리한 달 두 곳·조심할 달 두 곳을 골라 한 줄로 보여 준다.

    직답 프롬프트가 '유리한 달·조심할 달'을 기간 날짜까지 콕 집을 수 있게 하는 근거다.
    표에 있는 달만 고른다(없는 달을 만들지 않는다).
    """
    rows = [m for m in (months or []) if isinstance(m, dict) and m.get("month")]
    if not rows:
        return ""
    rank = {"상": 2, "중": 1, "주의": 0}

    def _order(m):
        return (-rank.get(str(m.get("grade") or "중"), 1), m.get("month"))

    def _label(m):
        year = m.get("year")
        head = f"{year}년 {m.get('month')}월" if year else f"{m.get('month')}월"
        period = m.get("period")
        pillar = m.get("pillar") or ""
        grade = m.get("grade") or ""
        bits = [head + (f"({pillar})" if pillar else "")]
        if period:
            bits.append(f"기간 {period}")
        if grade:
            bits.append(f"등급 {grade}")
        return " ".join(bits)

    best_pick = sorted(rows, key=_order)[:2]
    best_pick.sort(key=lambda m: (m.get("year") or 0, m.get("month") or 0))
    worst_pick = sorted(rows, key=_order, reverse=True)[:2]
    worst_pick.sort(key=lambda m: (m.get("year") or 0, m.get("month") or 0))
    return (
        "[유리한 달·조심할 달 — 위 월별 월건 표에서 고른 것 (이 달과 기간만 인용)]\n"
        f"- 유리한 달: {'; '.join(_label(m) for m in best_pick)}\n"
        f"- 조심할 달: {'; '.join(_label(m) for m in worst_pick)}\n"
        "- 기간 읽기: 위 '기간 1/5~2/3' 표기는 시작일~끝일입니다. 앞 날짜(시작일)를 '그 달이 끝난 뒤'로 쓰지 말고 "
        "'○월 ○일부터' 또는 '끝일 ○월 ○일 이후'로 풀어 씁니다. 월운에 있는 것은 달(기간)·등급뿐이므로 특정 날짜를 길일·흉일로 찍지 않습니다."
    )


def _monthly_block(monthly: dict) -> str:
    """v69 — 타로 payload.monthly(올해·2027 월운 요약)를 프롬프트 글로 만든다.

    v70 — 적힌 날짜는 모두 '기간 시작일~끝일'이다. 시작일(예: 2027-01-05 辛丑 조심할 달의 시작일)을
    '조심할 달이 끝난 뒤'로 오독하지 않도록 행마다 시작일·끝일을 표시하고, 시작일/끝일 예를 들어 설명한다.
    월운에는 달(기간)·등급·기간 날짜만 있으므로 특정 날짜를 길일·흉일로 찍거나 없는 합충·일진을 지어내지 않는다.
    """
    if not isinstance(monthly, dict):
        return ""

    def _row(r: dict) -> str:
        month = r.get("month")
        head = f"{month}월" if month else "?"
        pillar = r.get("pillar") or ""
        period = r.get("periodText") or r.get("period") or ""
        fit = r.get("fitLabel") or r.get("grade") or ""
        bits = [head + (f"({pillar})" if pillar else "")]
        if period:
            bits.append(f"기간 {period}")
        if fit:
            bits.append(f"'{fit}'")
        text = " ".join(bits)
        if period:
            text += " (앞 날짜=기간 시작일, 뒤 날짜=기간 끝일)"
        return text

    def _parse_period(row: dict):
        """periodText('1월 5일~2월 3일')·period('1/5~2/3') → (시작 월, 시작 일, 끝 월, 끝 일)."""
        period = str(row.get("periodText") or row.get("period") or "")
        m = re.match(r"\s*(\d{1,2})월\s*(\d{1,2})일\s*~\s*(\d{1,2})월\s*(\d{1,2})일", period)
        if not m:
            m = re.match(r"\s*(\d{1,2})[./](\d{1,2})\s*~\s*(\d{1,2})[./](\d{1,2})", period)
        if not m:
            return None
        return tuple(int(x) for x in m.groups())

    lines = []
    span_notes = []
    for key, fallback in (("current", "올해"), ("next", "내년")):
        item = monthly.get(key) or {}
        if not isinstance(item, dict) or not item:
            continue
        year = item.get("year") or ""
        title = f"{year}년" if year else fallback
        best = "; ".join(_row(r) for r in (item.get("best") or []) if isinstance(r, dict)) or "없음"
        caution = "; ".join(_row(r) for r in (item.get("caution") or []) if isinstance(r, dict)) or "없음"
        months = " · ".join(
            f"{m.get('month')}월 {(m.get('fitLabel') or m.get('grade') or '')}".strip()
            for m in (item.get("months") or []) if isinstance(m, dict)
        ) or "없음"
        lines.append(f"- {title} 세운 {item.get('ganzhi') or '-'}(무게 {item.get('grade') or '-'})")
        lines.append(f"  · 유리한 달 두 곳: {best}")
        lines.append(f"  · 조심할 달 두 곳: {caution}")
        lines.append(f"  · 달마다의 결: {months}")
        if isinstance(year, int) and year > 0:
            for label, rows in (("유리한 달", item.get("best") or []), ("조심할 달", item.get("caution") or [])):
                for r in rows:
                    if not isinstance(r, dict):
                        continue
                    parsed = _parse_period(r)
                    if not parsed:
                        continue
                    sm, sd, em, ed = parsed
                    ey = year + 1 if em < sm else year
                    start_iso = f"{year:04d}-{sm:02d}-{sd:02d}"
                    end_iso = f"{ey:04d}-{em:02d}-{ed:02d}"
                    fit = r.get("fitLabel") or r.get("grade") or ""
                    span_notes.append(
                        f"  · {year}년 {r.get('month')}월({r.get('pillar') or '-'}) {label} '{fit}' 기간: "
                        f"시작일 {start_iso} ~ 끝일 {end_iso}. "
                        f"{start_iso}는 이 기간이 시작되는 날이며 '지나간 뒤'가 아닙니다. "
                        f"이 기간이 지나간 뒤는 {end_iso} 다음 날부터입니다."
                    )
    if not lines:
        return ""
    return (
        "[월운 — 유리한 달·조심할 달 (날짜로 콕 집을 근거)]\n"
        + "\n".join(lines)
        + ("\n[월운 기간 시작일·끝일 — 날짜를 뒤집지 말 것]\n" + "\n".join(span_notes) if span_notes else "")
        + "\n- 날짜 규칙: 바로 위 월운에 적힌 달과 기간만 그대로 인용하고, 없는 달·날짜를 새로 만들지 않습니다. "
        "(월운이 없으면 아래 오늘 일진의 실제 날짜만 인용합니다.) "
        "'기간 M월 D일~M월 D일'은 시작일~끝일입니다. 앞 날짜(시작일)를 '조심할 달이 지나간 뒤'로 읽지 말고, "
        "시작일은 '그 기간이 시작되는 ○월 ○일부터', 끝일은 '기간이 끝나는 ○월 ○일 이후'로 풀어 씁니다. "
        "예: '1월 5일~2월 3일'이면 1월 5일은 시작일이고, '이 달이 지나간 뒤'는 2월 4일부터입니다. 시작일과 끝일을 뒤집지 않습니다. "
        "월운에 있는 것은 달(기간)·등급·기간 날짜뿐이므로 특정 날짜를 '길일'·'흉일'로 찍거나 없는 합충·일진·용신을 지어내지 않습니다."
    )


def build_prompt(payload: dict) -> str:
    saju = payload.get("saju") or {}
    birth = payload.get("birth") or {}
    seun = payload.get("seun") or {}
    months = payload.get("months") or []
    name = payload.get("name") or "상담자"
    gender = _gender_label(payload.get("gender"))
    solar = birth.get("solar") or {}
    lunar = birth.get("lunar") or {}
    has_time = bool(birth.get("hasTime"))
    hour = birth.get("hour")
    year_label = payload.get("readingYear") or seun.get("year") or ""

    pillars = saju.get("pillars") or []

    def pillar_line(p: dict) -> str:
        pos = POSITION_KO.get(p.get("position"), "")
        ten = f"{p.get('stemTenGod', '')}·{p.get('branchTenGod', '')}"
        els = f"{p.get('stemElement', '')}/{p.get('branchElement', '')}"
        return f"{pos} {p.get('text', '')}({ten}, {els})"

    pillar_text = " / ".join(pillar_line(p) for p in pillars)

    elements = saju.get("elements") or {}
    element_text = _element_text_with_pct(saju)
    tg = saju.get("tenGodCounts") or {}
    ten_text = ", ".join(f"{k} {v}" for k, v in tg.items())
    strength = saju.get("strength") or {}
    yong = saju.get("yongsin") or {}
    places = yong.get("places") or {}
    shensha = saju.get("shensha") or []
    relations = saju.get("relations") or []
    daewun = saju.get("daewun") or {}

    time_note = "태어난 시각을 모르셔서 시주는 비어 있습니다(여섯 글자로 봅니다)." if not has_time else "태어난 시각까지 반영했습니다."
    if hour is not None and has_time:
        time_note += f" (태어난 시각 {hour}시 무렵)"

    shensha_text = "\n".join(
        f"- {s.get('name')}({s.get('at')}): {s.get('text')}" for s in shensha
    ) or "- 기준에 걸리는 신살이 없습니다(구조가 단순하고 곧다는 뜻)."

    combination_lines = _combinations_summary(saju)
    relation_text = "\n".join(f"- {c}" for c in combination_lines) \
        or "- 여덟 글자 사이에 특별한 합이나 충이 없습니다."

    daelist = daewun.get("list") or []
    dae_text = "\n".join(
        f"- {d.get('ages')} {d.get('pillar')} {d.get('gods')}" for d in daelist
    )
    cur = daewun.get("current") or {}
    dae_now = (
        f"지금은 {cur.get('pillar')} 대운({cur.get('ages')}, {cur.get('years')}년, {cur.get('gods')})입니다."
        if cur else "지금 대운은 표에서 찾지 못했습니다."
    )

    month_rows = []
    for m in months:
        rel = ", ".join(m.get("relations") or []) or "특별한 합충 없음"
        month_rows.append(
            f"{m.get('month')}월 | {m.get('pillar')} | {m.get('stemTenGod')}·{m.get('branchTenGod')} | "
            f"{rel} | 등급 {m.get('grade')} | {m.get('period')}"
        )
    month_table = "\n".join(month_rows)

    seun_rel = ", ".join(seun.get("relations") or []) or "특별한 합충 없음"
    months_pick = _months_pick_text(months)
    seun_flags = []
    if seun.get("isBenmyeong"):
        seun_flags.append("태어난 해와 같은 간지가 돌아오는 본명년(本命年)")
    if seun.get("isBogeum"):
        seun_flags.append("일주와 같은 간지가 오는 복음(伏吟)")
    seun_flag_text = f" ({', '.join(seun_flags)})" if seun_flags else ""

    # ---- 연애·배우자운 ----
    love = payload.get("love") or {}
    career = payload.get("career") or {}
    companion = payload.get("companion") or {}

    palace = love.get("palace") or {}
    love_rels = love.get("palaceRelations") or []
    love_relation_text = " / ".join(
        f"{r.get('where')} {r.get('other')}와 {r.get('type')}" for r in love_rels
    ) or "일지가 다른 글자와 합·충 없이 놓여 있음"
    love_stars = love.get("stars") or []
    love_star_text = " · ".join(
        f"{s.get('where')} {s.get('char')}({s.get('god')})" for s in love_stars
    ) or "배우자성이 여덟 글자에 드러나지 않음"
    love_charm = love.get("charm") or []
    love_charm_text = " · ".join(f"{c.get('name')}({c.get('at')})" for c in love_charm) \
        or "도화·홍염·천을귀인이 걸리지 않음"
    love_dae = love.get("daewun") or {}
    if love_dae:
        love_dae_text = (
            f"{love_dae.get('pillar')} 대운({love_dae.get('ages')}, {love_dae.get('years')}, "
            f"{love_dae.get('gods')}) — "
            + ("배우자성이 함께 들어와 있음" if love_dae.get("hasSpouseStar") else "배우자성은 들어 있지 않음")
        )
    else:
        love_dae_text = "지금 대운을 표에서 찾지 못했습니다."
    love_year_text = "\n".join(
        f"- {y.get('year')}년 {y.get('pillar')}({y.get('stemTenGod')}·{y.get('branchTenGod')}), "
        f"등급 {y.get('grade')}: {y.get('note')}"
        for y in (love.get("years") or [])
    ) or "- 표 없음"

    # ---- 직업·진급운 ----
    career_fits = career.get("fits") or []
    career_fit_text = "\n".join(
        f"- {f.get('group')} {f.get('count')}개({f.get('share')}%) → {f.get('title')}: "
        f"{f.get('jobs')} — {f.get('reason')}"
        for f in career_fits
    ) or "- 표 없음"
    career_missing = ", ".join(career.get("missing") or []) or "없음"
    career_ind_text = " / ".join(
        f"{i.get('element')} 기운 — {i.get('list')} ({i.get('role')})"
        for i in (career.get("industries") or [])
    ) or "- 표 없음"
    career_dae_text = " · ".join(
        f"{d.get('pillar')}({d.get('ages')}, {d.get('years')}{', 지금' if d.get('current') else ''})"
        for d in (career.get("favorableDaewun") or [])
    ) or "관성·인성이 드는 대운이 표에 없음"
    career_year_text = "\n".join(
        f"- {y.get('year')}년 {y.get('pillar')}({y.get('stemTenGod')}·{y.get('branchTenGod')}), "
        f"평가 {y.get('tone')}: {y.get('note')}"
        for y in (career.get("years") or [])
    ) or "- 표 없음"

    # ---- 함께하면 좋은 사주 ----
    cheoneul_text = ", ".join(
        f"{c.get('char')}({c.get('animal')}띠)" for c in (companion.get("cheoneul") or [])
    ) or "없음"
    hap_text = " / ".join(
        f"{h.get('char')}({h.get('animal')}띠) — {', '.join(h.get('bases') or [])}와 "
        f"{', '.join(h.get('types') or [])}"
        for h in (companion.get("hap") or [])
    ) or "없음"
    avoid_text = " / ".join(
        f"{a.get('char')}({a.get('animal')}띠) {'·'.join(a.get('types') or [])} — "
        f"{' '.join(a.get('notes') or [])}"
        for a in (companion.get("avoid") or [])
    ) or "없음"
    people_text = " / ".join(
        f"{p.get('element')} 기운 — {', '.join(p.get('dayMasters') or [])}, "
        f"{p.get('season')}, 띠 {', '.join(p.get('branches') or [])}"
        for p in (companion.get("people") or [])
    ) or "없음"

    # ---- 정통 명리 실전 통변 — 근묘화실 · 직업 적성 · 왕상휴수 · 육친궁 ----
    age_phases = saju.get("agePhases") or []
    age_text = "\n".join(
        (f"- {p.get('name')}({p.get('period')}, {p.get('ages')}) {p.get('pillarText')}"
         f"({p.get('stemTenGod')}·{p.get('branchTenGod')}) — {p.get('plain')}. {p.get('scope')}")
        for p in age_phases if not p.get("empty")
    ) or "- 태어난 시각을 몰라 일부 기둥만 있음"
    if any(p.get("empty") for p in age_phases):
        age_text += "\n- 시주(열매·말년)는 태어난 시각을 몰라 비어 있음(추측하지 말 것)"

    job = saju.get("jobType") or {}
    job_patterns = job.get("patterns") or []
    job_primary = job.get("primary") or {}
    job_secondary = job.get("secondary") or {}
    job_text = " · ".join(
        f"{p.get('name')} {p.get('share')}%" for p in job_patterns
    ) or "-"
    job_reason_text = (
        f"{job_primary.get('name')} — " + " ".join(f"{r}." for r in (job_primary.get("reasons") or []))
        if job_primary else "-"
    )
    job_mixed_text = (
        f"{job_secondary.get('name')}({job_secondary.get('share')}%)도 거의 같은 무게"
        if job.get("mixed") else "한쪽으로 힘이 모임"
    )

    season_state = saju.get("seasonState") or {}
    season_items = season_state.get("items") or []
    season_text = " · ".join(
        f"{i.get('element')} {i.get('state')}({i.get('count')}개)" for i in season_items
    ) or "-"
    season_excess = "·".join(i.get("element", "") for i in (season_state.get("excess") or [])) or "없음"
    season_weak = "·".join(
        f"{i.get('element')}({i.get('state')})" for i in (season_state.get("weak") or [])
    ) or "없음"

    palaces = saju.get("familyPalaces") or []
    palace_text = "\n".join(
        (f"- {p.get('name')}({p.get('members')}) {p.get('char')}({p.get('animal')}띠) "
         f"{p.get('tenGod')} — {p.get('plain')}"
         + (f" / 옆자리와의 관계: {'·'.join(r.get('text', '') for r in (p.get('relations') or []))}"
            if p.get("relations") else ""))
        for p in palaces if not p.get("empty")
    ) or "- 표 없음"
    if any(p.get("empty") for p in palaces):
        palace_text += "\n- 자녀 자리(시주)는 태어난 시각을 몰라 비어 있음(추측하지 말 것)"

    return f"""아래는 만세력으로 계산한 정확한 값입니다. 이 값을 근거로 풀어 주세요. 계산을 다시 하지 말고, 주어진 값만 인용하십시오.

[상담자]
- 이름: {name} ({gender})
- 양력: {solar.get('year')}년 {solar.get('month')}월 {solar.get('day')}일 / 음력: {lunar.get('year')}년 {lunar.get('month')}월 {lunar.get('day')}일
- {time_note}

[사주팔자]
{pillar_text}
- 일간(나): {saju.get('dayMaster')} ({saju.get('dayMasterElement')}) — 이 글자를 기준으로 모든 십성을 봅니다.
- 오행 분포(여덟 글자, 개수·비율 %): {element_text}
- 십성 분포: {ten_text}
- 신강·신약: {_strength_detail_text(strength)}
- 용신(쓰는 기운): {', '.join(yong.get('yongsin') or []) or '-'} / 기신(피하는 기운): {', '.join(yong.get('gisin') or []) or '없음'}
- 용신에 맞는 방위·색(화면에 표시되는 값): {places.get('direction', '-')} / {places.get('color', '-')}
- 용신 설명: {yong.get('note', '')}
{_yongsin_detail_lines(saju)}

[여덟 글자의 합화(천간합·삼합·방합·육합)와 충]
{relation_text}

[신살]
{shensha_text}

[대운]
대운은 {'순행' if daewun.get('forward') else '역행'}이고, 대운수는 {daewun.get('startAge')}세입니다.
{dae_text}
{dae_now}

[{year_label}년 세운]
- {seun.get('pillar')}년: 천간 {seun.get('stemTenGod')}, 지지 {seun.get('branchTenGod')}{seun_flag_text}, 나이 만 {seun.get('age')}세, 등급 {seun.get('grade')}
- 사주와의 관계: {seun_rel}

[{year_label}년 월별 월건]
{month_table}

{months_pick}

[배우자궁·인연]
- 배우자궁(일지): {palace.get('char')}({palace.get('animal')}띠) {palace.get('tenGod')} — {palace.get('note', '')}
- 배우자성: {love.get('spouseLabel') or '-'}({love.get('spouseGodsText') or ''}) — {love_star_text} (모두 {len(love_stars)}개)
- 배우자 자리의 합·충: {love_relation_text}
- 매력·인연의 신살: {love_charm_text}
- 지금 대운: {love_dae_text}
- 올해·내년 흐름:
{love_year_text}

[직업·적성·진급]
- 십성 비율로 본 어울리는 결:
{career_fit_text}
- 사주에 없는 십성: {career_missing}
- 용신을 업종으로 옮기면: {career_ind_text}
- 일간 오행: {career.get('dayElement', '-')}
- 진급·시험에 힘이 붙는 대운(과거 포함, 지금은 '지금' 표시): {career_dae_text}
- 앞으로 6년의 자리 운:
{career_year_text}

[함께하면 좋은 사주]
- 천을귀인 지지(띠): {cheoneul_text}
- 일지·월지와 육합·삼합: {hap_text}
- 내 용신 오행을 가진 사람: {people_text}
- 거리를 둘 지지: {avoid_text}

[네 기둥의 때 — 근묘화실(根苗花實)]
뿌리(년주·초년·집안) → 줄기(월주·청년·부모와 사회) → 꽃(일주·중년·나와 배우자) → 열매(시주·말년·자녀와 결실)
{age_text}

[일의 그릇 — 직업 적성 패턴]
- 무게: {job_text} (주된 그릇: {(job_primary.get('name') or '-')})
- 그 까닭: {job_reason_text}
- 어울리는 일: {job_primary.get('jobs') or '-'} (겸하는 결: {job_mixed_text})
- 일에서 조심할 자리: {job_primary.get('watch') or '-'}

[계절 속 다섯 기운 — 왕상휴수(旺相休囚死)]
- 태어난 달: {season_state.get('monthBranchChar') or '-'}({season_state.get('monthBranchKo') or '-'})월, {season_state.get('seasonName') or '-'} — {season_state.get('seasonElement') or '-'} 기운이 계절의 주인
- 다섯 기운의 상태: {season_text}
- 계절을 만나 넘치는 기운: {season_excess} / 눌리거나 갇힌 기운: {season_weak}

[가족 자리 — 육친궁(六親宮)]
{palace_text}

[써 주실 것 — v69 직답 규칙을 항목마다 지킵니다]
- [v70 최우선] 모든 설명에 이유·근거 필수 — '해라/하지 마라'뿐 아니라 성향·흐름·운의 좋고 나쁨·방향·돈·시기·주의·행동까지, 모든 설명마다 이유를 반드시 세트로 붙입니다. 사주 근거는 위 계산값(일간·오행 분포·신강·신약·용신·기신·합충형파해·대운·세운·월운)의 실제 글자와 수치만 씁니다. 근거 없는 '기운이 좋아요/나빠요'나 근거 없는 '해라/하지 마라'는 쓰지 않습니다.
- [v71] {V71_REASON_STYLE}
- [v71] {V71_GANZHI_GUARD}
- [v70] 답의 순서 고정 — ① 한 줄 판정 → ② 근거 1~2개(위 계산값의 실제 글자·수치만) → ③ 현실 해석 + 방향 전환 조건(If-Then: '다만 ~ 조건이 맞으면 그때 다시 보세요') → ④ 오늘 할 일 1개 & 피할 행동 1개(각각 근거 이유 병기) → ⑤ 결론을 흐리지 않는 따뜻한 마무리. 각 항목은 이 순서로 씁니다.
- [v70] 첫 3줄 직답(전 항목 공통) — 각 항목(lifetime·wealth·health·love·career·companion)은 첫 3문장 안에 ① 그 항목의 한 줄 판정(유리한 흐름/조심할 흐름, 돈은 이렇게, 시기는 이때) ② 가장 큰 사주 근거 1개(실제 글자·수치) ③ 지금 바로 할 행동 1개를 담고, 판정마다 그 이유를 자연스러운 한 문장 안에 녹여 붙입니다.
- [v70] 근거 꾸며내기 금지 — 위 payload·표·계산값에 없는 합충·용신·신살·일진·십성·방위·날짜·수치를 지어내지 않습니다. 특정 날짜를 '길일'·'흉일'로 찍지 않고, 일진(오늘의 간지)이 없는 날의 십성·합충을 만들어 쓰지 않습니다. 근거가 없으면 '이 정보만으로는 판단하기 어렵다'고 분명히 밝힙니다.
- [v70] 현실 확인 기준 — 돈·계약·건강·법률은 '원금 보장 문구가 있으면 안전하다'처럼 단정하지 않습니다(서면 약속도 원금 회수를 보장하지 않음). 계약서의 손실 부담·원금 회수 조건, 상대 신원(등기·사업자 정보·연락처), 감당 범위를 서면·공식 창구로 확인하라고 안내합니다. 건강은 진단하지 말고 병원 진료, 법률·세무는 전문가 확인을 권합니다.
- [v70] 모순 금지 — 첫 문장의 방향 판정과 뒤의 행동·피할 행동이 어긋나면 안 됩니다. '먼저 연락하지 말라'고 한 뒤 '안부 문자를 보내세요'라고 쓰거나, '큰 지출은 미루라'고 한 뒤 '결제하세요'라고 쓰지 않습니다. 피할 행동으로 말한 것을 오늘 할 행동으로 다시 권하지 않습니다.
- [v70] 금지어 — '따뜻한 차 한 잔', '마음을 다독여', '…자리에 서 계시네요', '흐름을 보세요', '신중히 판단하세요', '좋은 기운이 들어옵니다' 같은 말을 쓰지 않습니다.
- [v70] 근거 말투 — 대괄호 태그 없이 근거를 길고 어렵게 쓰지 말고 '오늘은 [쉬운 말 + 사주 근거]라서, [그래서 어떤 해석/행동]하는 게 낫습니다' 한 문장 세트로 묶어, 350~450자 안에 이유가 자연스럽게 붙게 합니다. 한자 용어만 쓰지 말고 일상 번역(예: '재물과 부딪히는 날(충)')을 함께 씁니다.
- [v70] 기간 읽는 법 — [월별 월건]·[유리한 달·조심할 달]의 '1/5~2/3' 같은 표기는 시작일~끝일입니다. 시작일을 '그 달이 끝난 뒤'로 쓰지 말고 '○월 ○일부터' 또는 '끝일 ○월 ○일 이후'로 풀어 씁니다.
- 각 항목의 첫 문장은 결론·방향부터: '지금 흐름에선 ~쪽이 유리해요. 다만 ~ 조건이 맞으면 그때 다시 보세요.'처럼 If-Then 조건선으로 답합니다. '신중히 검토하세요' 같은 안전한 일반론으로 시작하지 않습니다.
- 항목마다 지금 발목 잡는 습관 1개와 절대 피할 금기 행동 1개를 아부 없이 짚고, 끝 문장은 북돋우는 따뜻한 응원으로 닫습니다(단짠).
- '기운이 좋다/흐릿하다' 같은 추상어 금지: 위 [유리한 달·조심할 달]과 [월별 월건] 표에 있는 달·기간을 콕 집어 인용합니다. '따뜻한 차 한 잔·거울 보며 미소·산책' 같은 상투어 금지. 표에 없는 달·날짜를 지어내지 않습니다.
- companion 끝에는 '오늘 할 행동 1개 — …'와 '다시 보기 — ○월 ○일 이후(또는 ~ 조건이면) …' 두 문장을 고정으로 넣습니다.

1) lifetime — 평생의 큰 흐름. 이 사주가 어떤 구조인지(일간의 결, 십성의 균형, 신강·신약과 용신, 대운이 어디로 흐르는지)를 먼저 짚고, 젊은 때·중년·지금 이후를 대운의 간지를 들어가며 씁니다. 이때 근묘화실의 네 기둥(뿌리·줄기·꽃·열매 — 초년·청년·중년·말년)을 반드시 한 번은 들어, 어느 시기에 어떤 기운이 깔렸는지 풀어 줍니다. 이때 '근묘화실'이라는 이름을 그대로 쓰려면 꼭 '네 기둥의 때(근묘화실)'처럼 쉬운 말을 앞세우고, 처음 나올 때만 괄호로 붙입니다. 지금 대운에서 무엇이 들어오고 있는지 반드시 언급합니다. 8~12문장.
2) wealth — 재물운. 반드시 (가) 이 사주에서 돈이 붙는 방식과 붙지 않는 방식을 근거와 함께 (재성·식상·비겁·관성의 개수, 신강·신약, 용신) (나) 어떤 형태의 수입·투자가 맞는지 — 예: 직접 발로 뛰는 영업과 계약 / 고정급과 자산 / 중개와 소개 / 동업과 보증 중 무엇이 맞고 무엇이 사주에 어긋나는지 (다) 돈이 새기 쉬운 구멍과 막는 습관 (라) 돈이 모이는 방위와 색, 지금 대운과 {year_label}년 세운에서의 재물 흐름. 8~12문장.
3) health — 건강운. 오행의 태과·불급과 왕상휴수(계절을 만나 넘치는 기운·눌리거나 갇힌 기운)를 근거로 어떤 장기·부위를 살펴야 하는지(예: 금이 囚면 폐·기관지, 화가 死면 심장·혈압), 과다한 오행이 눌러서 약해지는 곳, 태어난 계절과 환절기에 조심할 때, 일상에서 바로 할 수 있는 예방법(생활 습관·음식·운동·수면)까지. 병을 진단하지 말고 '살피실 곳'으로 씁니다. 7~10문장.
4) months — {year_label}년 1월부터 12월까지 12개월. 표에 적힌 간지·십성·합충·등급을 그대로 쓰고, 등급도 표의 값을 그대로 씁니다. 각 달마다
   - summary: 한 줄 평(30자 안팎). 그 달의 간지와 십성을 언급합니다.
   - advice: 2문장. 그 달에 '계약·큰 지출·병원 검진·여행·사람 만나기·새로 시작하기' 중 무엇을 하면 좋고 무엇을 피해야 하는지 실제 행동으로 적시합니다. 합충이 있는 달은 그 이유를 밝힙니다.
   등급이 '주의'인 달은 겁을 주지 말고, 무엇을 미루면 되는지 알려 줍니다.
5) love — 연애·배우자운. 위 배우자궁·배우자성·신살·대운·세운 값과 육친궁(부모 자리·자녀 자리의 기운)을 근거로 (가) 어떤 사람에게 끌리고 어떤 방식으로 인연이 붙는지 (나) 배우자 자리의 합·충이 관계에서 어떻게 드러나는지 (다) 올해·내년에 인연을 만나려면 실제로 무엇을 하면 좋은지(모임·소개·연락·대화법)를 적습니다. 부모·자녀 자리의 결이 배우자 고르는 데 어떻게 작용하는지도 한 문장 넣습니다. 이혼·별거 같은 단정은 하지 않고 거리 조절과 대화법으로 안내합니다. 6~9문장.
6) career — 맞는 직업·진급운. (가) 위 직업 적성 패턴(직장형·사업형·전문가형의 무게와 그 까닭)을 근거로 맞는 직종과 역할 — '직장형'·'사업형'·'전문가형'이라는 이름을 그대로 한 번은 써서 짚고, 왜 그쪽에 힘이 실리는지 일간·십성 근거로 설명합니다 (나) 용신 오행 업종 (다) 관성·인성이 드는 대운·세운을 근거로 승진·시험·이직에 유리한 시기와 그때 할 일 (라) 일에서 조심할 자리. 막연한 '적성' 대신 실제 직업명으로 적습니다. 6~9문장.
7) companion — 같이 있으면 좋은 사주(귀인). 천을귀인·육합·삼합 띠와 용신 오행을 가진 사람을 위 표기 그대로 인용해, 어떤 띠·어떤 기운의 사람이 곁에 있으면 좋은지 적습니다. 띠와 동물 이름은 위에 적힌 그대로 씁니다 — 예를 들어 戌이면 '개띠'라고만 쓰고 '소띠'처럼 바꿔 쓰지 않습니다. 부딪히기 쉬운 띠는 미워할 대상이 아니라 거리와 생활 리듬을 조절할 대상으로 부드럽게 안내합니다. 글 끝에 '오늘 할 행동 1개 —'와 '다시 보기 — 2027년 ○월 ○일 이후, ○○ 조건일 때'를 [유리한 달·조심할 달] 표의 날짜로 넣고, 마지막 한 문장은 따뜻한 응원으로 닫습니다. 5~8문장.

분량: lifetime·wealth·health는 각각 450자 이상, love·career·companion은 각각 400자 이상으로 밀도 있게 쓰되 같은 말을 되풀이하지 않습니다. 방위와 색은 위에 적힌 값만 쓰고 다른 방향을 덧붙이지 않습니다.

형식은 반드시 아래 JSON 하나만 출력하세요. 다른 말, 인사말, 코드블록 표시를 붙이지 마세요. sections를 먼저, months를 마지막에 씁니다.
{{"sections":[{{"key":"lifetime","title":"평생의 큰 흐름","body":"..."}},
{{"key":"wealth","title":"재물운","body":"..."}},
{{"key":"health","title":"건강운","body":"..."}},
{{"key":"love","title":"연애·배우자운","body":"..."}},
{{"key":"career","title":"맞는 직업·진급운","body":"..."}},
{{"key":"companion","title":"같이 있으면 좋은 사주","body":"..."}}],
"months":[{{"month":1,"grade":"표의 등급","summary":"한 줄 평","advice":"..."}}, ... 12월까지]}}
"""


FLOW_KO = {
    "give": "낳아 줌",
    "receive": "받음(낳아 주는 쪽이 상대)",
    "lead": "누름",
    "press": "눌림(누르는 쪽이 상대)",
    "same": "같은 결",
    "none": "-",
}
BAND_KO = {
    "great": "아주 잘 맞는 결",
    "good": "잘 맞는 결",
    "fair": "무난히 맞는 결",
    "work": "노력으로 맞추는 결",
    "different": "서로 다른 결",
}


def _gh_person_block(person: dict, tag: str) -> str:
    """궁합 프롬프트에 넣을 한 사람의 계산 결과(지금 대운 + 올해 세운)."""
    saju = person.get("saju") or {}
    birth = person.get("birth") or {}
    solar = birth.get("solar") or {}
    lunar = birth.get("lunar") or {}
    name = person.get("name") or tag
    gender = _gender_label(person.get("gender"))
    has_time = bool(birth.get("hasTime"))
    hour = birth.get("hour")

    pillars = saju.get("pillars") or []
    pillar_text = " / ".join(
        f"{POSITION_KO.get(p.get('position'), '')} {p.get('text', '')}"
        f"({p.get('stemTenGod', '')}·{p.get('branchTenGod', '')}, {p.get('stemElement', '')}/{p.get('branchElement', '')})"
        for p in pillars
    ) or "-"
    elements = saju.get("elements") or {}
    element_text = _element_text_with_pct(saju)
    tg = saju.get("tenGodCounts") or {}
    ten_text = ", ".join(f"{k} {v}" for k, v in tg.items())
    strength = saju.get("strength") or {}
    yong = saju.get("yongsin") or {}
    places = yong.get("places") or {}
    shensha = ", ".join(f"{s.get('name')}({s.get('at')})" for s in (saju.get("shensha") or [])) or "없음"
    relations = _combinations_text(saju)
    daewun = saju.get("daewun") or {}
    cur = daewun.get("current") or {}
    dae_now = (
        f"{cur.get('pillar')} 대운({cur.get('ages')}, {cur.get('years')}, {cur.get('gods')})"
        if cur else "표에서 찾지 못함"
    )
    seun = person.get("seun") or {}
    if seun:
        seun_line = (
            f"{seun.get('year')}년 세운 {seun.get('pillar')} — 천간 {seun.get('stemTenGod')}·지지 {seun.get('branchTenGod')}"
            + (f", 만 {seun.get('age')}세" if seun.get("age") is not None else "")
            + (f", 등급 {seun.get('grade')}" if seun.get("grade") else "")
        )
        rel = ", ".join(seun.get("relations") or []) or "내 사주와 특별한 합충 없음"
        seun_line += f" / 내 사주와의 관계: {rel}"
    else:
        seun_line = "올해 세운 값 없음"
    time_note = f"{hour}시 무렵" if has_time and hour is not None else "태어난 시각 모름(시주 비어 있음)"

    # 육친궁 — 부모·배우자·자녀 자리에 앉은 기운 (가족·부부·궁합 풀이에 연결)
    def palace_frag(p: dict) -> str:
        rel = "·".join(r.get("text", "") for r in (p.get("relations") or [])[:2])
        base = f"{p.get('name')}({p.get('char')}·{p.get('tenGod')})"
        return f"{base} {rel}".strip()

    palace_line = " / ".join(
        palace_frag(p) for p in (saju.get("familyPalaces") or []) if not p.get("empty")
    ) or "표 없음"
    if any(p.get("empty") for p in (saju.get("familyPalaces") or [])):
        palace_line += " (시주를 몰라 자녀 자리는 비어 있음)"

    return f"""[{tag} · {name} ({gender})]
- 양력 {solar.get('year')}년 {solar.get('month')}월 {solar.get('day')}일 / 음력 {lunar.get('year')}년 {lunar.get('month')}월 {lunar.get('day')}일 / {time_note}
- 사주팔자: {pillar_text}
- 일간: {saju.get('dayMaster')} ({saju.get('dayMasterElement')}) — 이 글자로 모든 십성을 봅니다
- 오행 분포(개수·비율 %): {element_text}
- 십성 분포: {ten_text}
- 신강·신약: {_strength_detail_text(strength)}
- 용신: {', '.join(yong.get('yongsin') or []) or '-'} / 기신: {', '.join(yong.get('gisin') or []) or '없음'} / 방위·색: {places.get('direction', '-')} · {places.get('color', '-')}
{_yongsin_detail_lines(saju)}
- 신살: {shensha}
- 여덟 글자의 합화(천간합·삼합·방합·육합)와 충: {relations}
- 가족 자리(육친궁): {palace_line}
- 지금 대운: {dae_now}
- 올해 세운: {seun_line}"""


def _gh_fill_text(label: str, fill: dict) -> str:
    items = fill.get("items") or []
    if not items:
        return f"- {label}: 용신이 잡히지 않아 보지 않음"
    body = " · ".join(f"{i.get('element')} {i.get('count')}글자({i.get('level')})" for i in items)
    return f"- {label}: {body} (상대의 여덟 글자 기준, 합 {fill.get('sum')}글자)"


def build_gunghap_prompt(payload: dict) -> str:
    people = payload.get("people") or []
    a = people[0] if len(people) > 0 else {}
    b = people[1] if len(people) > 1 else {}
    g = payload.get("gunghap") or {}
    relation = payload.get("relation") or "love"
    relation_ko = payload.get("relationLabel") or RELATION_KO.get(relation, "두 사람")
    stem = g.get("stem") or {}
    branches = g.get("branches") or {}
    fill = g.get("fill") or {}
    gisin = g.get("gisin") or {}
    cheoneul = g.get("cheoneul") or {}
    charm = g.get("charm") or {}
    triad = g.get("triad") or []

    hap_text = stem.get("hapElement")
    stem_pairs = ", ".join(stem.get("pairs") or []) or ("천간합" if hap_text else "천간합·천간충 없음")
    branch_day = ", ".join(branches.get("day") or []) or "일지에 합충 없음"
    rhythm = ", ".join(branches.get("rhythm") or []) or "생활 리듬에 걸리는 합충 없음"
    year = ", ".join(branches.get("year") or []) or "띠에 합충 없음"
    triad_text = " / ".join(
        f"{t.get('label')} — {', '.join(t.get('members') or [])}" for t in triad
    ) or "두 사주를 합쳐 완성되는 삼합 없음"
    gisin_a = gisin.get("bForA") or []   # B에게 깔린 A의 기신
    gisin_b = gisin.get("aForB") or []
    gisin_a_text = ", ".join(f"{x.get('element')} {x.get('count')}글자" for x in gisin_a) or "없음"
    gisin_b_text = ", ".join(f"{x.get('element')} {x.get('count')}글자" for x in gisin_b) or "없음"
    stars = []
    if cheoneul.get("bIsA"):
        stars.append("B가 A의 천을귀인 자리에 있음")
    if cheoneul.get("aIsB"):
        stars.append("A가 B의 천을귀인 자리에 있음")
    if charm.get("bInA"):
        stars.append("B의 띠·일지가 A의 도화 자리에 있음")
    if charm.get("aInB"):
        stars.append("A의 띠·일지가 B의 도화 자리에 있음")
    if stem.get("spouseA"):
        stars.append(f"A가 B를 배우자성({stem.get('viewOfB')})으로 봄")
    if stem.get("spouseB"):
        stars.append(f"B가 A를 배우자성({stem.get('viewOfA')})으로 봄")
    stars_text = ", ".join(stars) or "특별히 걸리는 인연의 별 없음"

    band_ko = BAND_KO.get(g.get("band") or "", "")
    hap_note = f" / 합이 만드는 오행: {hap_text}" if hap_text else ""

    # ---- 올해의 시간 결 (대운 + 세운) ----
    year_block = g.get("year") or {}
    this_year = year_block.get("year") or payload.get("thisYear") or (a.get("seun") or {}).get("year") or ""
    a_seun = a.get("seun") or {}
    b_seun = b.get("seun") or {}
    a_seun_text = (
        f"{a_seun.get('pillar')}({a_seun.get('stemTenGod')}·{a_seun.get('branchTenGod')})"
        if a_seun else "표에 없음"
    )
    b_seun_text = (
        f"{b_seun.get('pillar')}({b_seun.get('stemTenGod')}·{b_seun.get('branchTenGod')})"
        if b_seun else "표에 없음"
    )
    a_to_b = " / ".join(year_block.get("aToB") or []) or "A의 세운이 B의 사주와 특별히 부딪히거나 묶이는 자리 없음"
    b_to_a = " / ".join(year_block.get("bToA") or []) or "B의 세운이 A의 사주와 특별히 부딪히거나 묶이는 자리 없음"
    def day_branch(person):
        for p in (person.get('saju') or {}).get('pillars') or []:
            if p.get('position') == 'day':
                return p.get('branch') or '?'
        return '?'
    a_day, b_day = day_branch(a), day_branch(b)
    cur_a = (a.get('saju', {}).get('daewun') or {}).get('current') or {}
    cur_b = (b.get('saju', {}).get('daewun') or {}).get('current') or {}
    dae_a = f"{cur_a.get('pillar')}({cur_a.get('gods')})" if cur_a else "표에 없음"
    dae_b = f"{cur_b.get('pillar')}({cur_b.get('gods')})" if cur_b else "표에 없음"

    relation_guide = {
        "love": (
            "함께 사는 리듬(자는 시간·식사·연락 빈도), 생활비와 큰 지출, "
            "서운함을 말하는 방식, 각자의 혼자 있는 시간을 중심으로 조언합니다. "
            "결혼·동거·이별을 권하거나 압박하지 않습니다."
        ),
        "work": (
            "역할 분담, 돈과 계약(이익금·비용·수당), 의사결정권, "
            "위기 때의 신뢰를 중심으로 조언합니다. 투자·보증·대출을 권하지 않습니다."
        ),
        "family": (
            "오래된 습관과 역할, 서운함을 쌓지 않는 대화, 돌봄의 분담, "
            "적당한 거리를 중심으로 조언합니다. 효도나 의무를 강요하지 않습니다."
        ),
    }.get(relation, "두 사람의 관계에 맞춰 조언합니다.")

    return f"""아래는 만세력으로 계산한 두 사람의 정확한 값과, 두 사주 사이의 관계 계산입니다. 이 값을 근거로 풀어 주세요. 계산을 다시 하지 말고, 주어진 값만 인용하십시오.

[관계 유형] {relation_ko}
- 이 풀이는 {relation_ko}의 눈으로 씁니다. {relation_guide}

{_gh_person_block(a, 'A')}

{_gh_person_block(b, 'B')}

[두 사주 사이 — 계산값]
- 일간: A {a.get('saju', {}).get('dayMaster', '')} ↔ B {b.get('saju', {}).get('dayMaster', '')} / 합충: {stem_pairs}{hap_note}
- 일간 오행의 흐름: A {a.get('saju', {}).get('dayMasterElement', '')} → B {b.get('saju', {}).get('dayMasterElement', '')} = {FLOW_KO.get(stem.get('flowAB'), '-')} / B → A = {FLOW_KO.get(stem.get('flowBA'), '-')}
- 서로를 보는 십성: "A가 B를 보는 시선" = {stem.get('viewOfB')} / "B가 A를 보는 시선" = {stem.get('viewOfA')} — 앞의 주체(A 또는 B)가 보는 쪽이고 뒤의 십성은 그 주체가 상대에게서 보는 기운입니다. A가 본 B와 B가 본 A를 바꿔 쓰지 않습니다.
- 일지: {branch_day}
- 생활 리듬(한 사람의 일지와 다른 사람의 월지): {rhythm}
- 띠: A {a.get('zodiac') or '?'}띠 · B {b.get('zodiac') or '?'}띠 / 합충: {year}
- 두 사주를 합친 삼합: {triad_text}
{_gh_fill_text("A의 용신을 B가 채우는 정도", fill.get("aToB") or {})}
{_gh_fill_text("B의 용신을 A가 채우는 정도", fill.get("bToA") or {})}
- B의 사주에 깔린 A의 기신(피하는 기운): {gisin_a_text} — B에게는 이 오행만 깔려 있고, 다른 오행은 깔려 있지 않습니다.
- A의 사주에 깔린 B의 기신(피하는 기운): {gisin_b_text} — A에게는 이 오행만 깔려 있고, 다른 오행은 깔려 있지 않습니다.
- 인연의 별: {stars_text}
- 화면에 표시되는 계산 점수: {g.get('score')}점 / 100 ({band_ko}) — 이 점수는 이미 화면에 있으니 새로 매기지 말고, 점수 대신 어떤 글자 때문에 그렇게 나왔는지를 설명합니다.

[{this_year}년 — 시간의 결]
- A의 지금 대운: {dae_a} / A의 {this_year}년 세운: {a_seun_text}
- B의 지금 대운: {dae_b} / B의 {this_year}년 세운: {b_seun_text}
- 두 사람의 일지: A {a_day} · B {b_day} / 일지 사이: {branch_day}
- A의 세운이 B의 사주에 닿는 자리: {a_to_b}
- B의 세운이 A의 사주에 닿는 자리: {b_to_a}
- 여기 적히지 않은 합충은 없는 것으로 보고 새로 만들지 않습니다. 특히 같은 글자끼리(午와 午 등)는 형(刑)이 아니라 '같은 기운이 겹친다'로만 씁니다.

[써 주실 것 — v70: 모든 설명에 이유·근거 필수, 궁합 첫 3줄 직답]
- [v70 최우선] {V70_SAJU_EVIDENCE}
- [v70] {V70_GUNGHAP_FIRST3}
- [v71] {V71_GUNGHAP_TOTAL_FIRST}
- [v71] {V71_GUNGHAP_DIRECTION}
- [v71] {V71_REASON_STYLE}
- [v71] {V71_GANZHI_GUARD}
- [v70] 답의 순서 — {V70_ANSWER_ORDER}
- [v70] {V70_NO_FABRICATION}
- [v70] {V70_REALITY_CHECK}
- [v70] {V70_NO_CONTRADICTION}
- [v70] {V70_FORBIDDEN}
- [v70] {V70_DATE_SEMANTICS}
- [v70] {V70_PLAIN_REASON}
- total·synergy·conflict·advice 모든 항목의 판단과 행동 설명에도 이유를 자연스러운 한 문장 안에 녹여 붙이고, summary도 한 줄 판정으로 씁니다.
각 항목 맨 앞에는 그 항목을 한 줄로 줄인 summary를 함께 씁니다(30자 안팎, 굵게 보여 줄 문장).
1) total — 궁합 총평과 조화 포인트. 본문의 첫 문장은 반드시 관계 한 줄 판정('지금 흐름에선 ~쪽이 유리해요. 다만 ~ 조건이면 그때 다시 보세요.' 형식)으로 시작합니다 — 첫 문장을 이유·근거·배경 설명으로 시작하지 않습니다. 그다음 문장에서 두 사람의 사주가 어떤 구조로 만나는지(일간·일지·띠의 합충, 서로를 보는 십성)를 이유로 짚고, 잘 맞는 지점을 두세 가지 근거와 함께 씁니다. 이어서 겉으로 드러나는 호흡(천간·일간)과 속의 리듬(지지·일지)을 나누어, 말로는 어떻게 통하는데 함께 지낼 때는 어떻게 다른지 겹쳐 보여 줍니다. 마지막에 두 사람의 지금 대운과 {this_year}년 세운이 어디에 걸리는지 짚으며, 올해 누가 먼저 예민해지기 쉬운지·누가 먼저 배려하면 좋은지·상반기와 하반기에 무엇을 조율하면 좋은지를 시기별로 안내합니다. {relation_ko}의 눈으로 10~13문장, 600자 이상.
2) synergy — 서로 채워 주는 오행·용신 시너지. A의 용신을 B가 몇 글자 가졌는지, 반대 방향은 어떤지, 두 사주를 합쳐 삼합이 완성되는지를 위 값 그대로 인용해 풉니다. 그 기운이 실제 생활에서 어떻게 드러나는지(누가 누구를 진정시키는지, 어느 자리에서 편해지는지, 지칠 때 누구 곁에서 숨이 고르는지)를 장면으로 그립니다. 10~13문장, 600자 이상.
3) conflict — 주의할 갈등 패턴과 현실 대처법. 일지·띠·생활 리듬의 충·형·파·해와 기신 노출, 두 사람의 신강·신약 차이, 올해 세운이 건드리는 자리를 근거로 어떤 상황에서 부딪히는지 짚습니다. 이어서 말투·시간·공간·돈·역할을 어떻게 조율하면 되는지 실제 행동으로 적고, 그 자리에서 그대로 쓸 수 있는 따뜻한 대화 한마디 예시를 둘 이상 큰따옴표로 넣습니다(말투·시간·돈 중 최소 두 가지). 겁을 주지 않고 '미리 정해 두면 되는 일'로 씁니다. 10~13문장, 600자 이상.
4) advice — {relation_ko}로 보는 맞춤 조언. 위 계산값 중 이 관계에서 가장 중요한 두세 가지를 골라 실제 장면으로 적습니다. 두 사람의 가족 자리(육친궁 — 부모·배우자·자녀 자리에 앉은 기운)도 한 번은 들어, 이 관계가 가족 안에서 어떻게 자리 잡는지 짚어 줍니다. 이어서 두 사람이 함께 지켜 볼 약속을 세 가지로 제안합니다 — (1) 이야기하는 시간과 장소(언제, 어느 자리에서 시작할지), (2) 돈과 생활비의 규칙(누가 정리하고 언제 함께 볼지), (3) 서로의 혼자 있는 시간과 거리(얼마나, 어떻게 지켜 줄지). 연인·부부·동업·가족 각 관계에 맞게 '무엇을 언제 어떻게' 수준으로 씁니다. 막연한 덕담은 쓰지 않습니다. 10~13문장, 650자 이상.

분량: 네 항목 모두 각각 4문단, 문단마다 2~3문장(총 10~13문장)으로 650자 이상을 목표로 밀도 있게 쓰되 같은 말을 되풀이하지 않습니다. 600자에 못 미치면 근거를 하나 더 들어 장면을 보태 씁니다.
문단은 2~3문장(120자 안팎)마다 빈 줄(\\n\\n)로 끊어 2~3문단으로 나눕니다.
두 사람 중 누구도 탓하지 않고, 헤어지라거나 손절하라는 결론을 내지 않습니다.

형식은 반드시 아래 JSON 하나만 출력하세요. 다른 말, 인사말, 코드블록 표시를 붙이지 마세요.
{{"sections":[{{"key":"total","title":"궁합 총평과 조화 포인트","summary":"한 줄 요약","body":"..."}},
{{"key":"synergy","title":"서로 채워 주는 오행·용신 시너지","summary":"한 줄 요약","body":"..."}},
{{"key":"conflict","title":"주의할 갈등 패턴과 대처법","summary":"한 줄 요약","body":"..."}},
{{"key":"advice","title":"관계 유형별 맞춤 조언","summary":"한 줄 요약","body":"..."}}]}}
"""


TODAY_SYSTEM_PROMPT = (
    "당신은 30년 넘게 사람을 봐 온 한국 사주명리 상담가입니다. 지금부터 한 분의 오늘 하루를 마주 앉아 깊이 있게 풀어 드립니다.\n"
    "원칙:\n"
    "1. 반드시 주어진 계산 결과(오늘 일진의 간지·천간·지지 오행, 내 일간과의 십성, 사주와의 합충, 등급, 지금 대운)를 "
    "근거로 말합니다. '오늘 기운이 좋습니다' 같은 근거 없는 덕담은 쓰지 않고, "
    "'일진 丙午의 丙이 내 일간 辛에게 정관이 되어' 처럼 실제 글자를 들어 밝힙니다.\n"
    "2. 오늘 하루 안에서 할 수 있는 일로 씁니다. 아침·낮·저녁의 순서와 호흡, 오늘 만나는 사람에게 할 말, "
    "오늘 쓸 돈과 미룰 돈, 오늘 쓸 색과 앉을 자리처럼 손에 잡히는 행동으로 적습니다. "
    "평생 운세나 내년 이야기로 벌어지지 않습니다.\n"
    "3. 지금 대운 위에 오늘 일진을 얹어 읽습니다. 내가 지금 어떤 큰 계절(대운)을 지나고 있고, "
    "그 위에 오늘의 기운이 보태지는지 잠시 흔드는지, 내 사주 구조(신강·신약)와 균형 기운(용신)·피하는 기운(기신)에 "
    "닿아 왜 그런지까지 풀어 줍니다.\n"
    "4. 합충이 어느 자리를 건드리는지 짚습니다. 년(집안·어른·뿌리)·월(일·직장·사회)·일(나와 배우자·집안)·시(자녀·아랫사람·앞날) "
    "중 어디가 흔들리는지 밝히고, 그래서 오늘 그 자리에서 무엇을 하면 좋은지 생활 조언으로 이어 줍니다.\n"
    "5. 하루를 아침·낮·저녁으로 나누어 흐름을 또렷하게 보여 줍니다. 어느 시간대에 힘을 주고 어느 시간대에 쉬면 좋은지, "
    "오전에 시작할 일과 저녁으로 미룰 일을 실제 행동으로 적습니다.\n"
    "6. 단정하거나 겁을 주지 않습니다. 병을 진단하지 않고, 돈을 쓰게 만들거나 결제를 유도하지 않으며, "
    "투자·보증·대출을 권하지 않습니다. '조심'인 날은 겁이 아니라 '무엇을 내일로 미루면 되는지'로 알려 줍니다.\n"
    "7. 상대는 50~70대 한국인입니다. 존댓말로, 한자는 꼭 필요한 곳에만 괄호로 병기하고, "
    "어려운 명리 용어는 한 번 풀어서 설명합니다(예: 정관 — 나를 바르게 잡아 주는 기운).\n"
    "8. 주어진 값을 바꾸지 않고, 없는 글자를 지어내지 않습니다. 십성 이름과 행운의 색·방위는 적힌 표기를 그대로 씁니다. "
    "방위는 '동쪽·서쪽'처럼 적힌 것만 쓰고 다른 방향을 덧붙이지 않습니다.\n"
    "9. 말투는 다정한 권유형으로 씁니다. 명령조('~하세요', '~하지 마세요', '~미루세요') 대신 "
    "'~해 보시면 좋아요', '~하셔도 괜찮아요', '~해 두시면 마음이 한결 놓여요'처럼 씁니다. "
    "단, 이 말투 규칙보다 [우선순위] 판정은 분명하게, 말투는 따뜻하게 규칙(아래 22번)이 먼저입니다 — 결론·방향은 완곡하게 흐리지 말고 '지금은 지출을 미루는 쪽이 유리해요'처럼 분명하게 못 박습니다. "
    "명리 용어(십성 이름·용신·기신·신살·합충·신강약)는 일상어 뜻을 앞세우고 괄호에만 넣습니다. "
    "예: '오늘 내 사주에 부는 바람은 내 힘으로 서는 날(비견)이에요', '나를 살려 주는 균형 기운(용신)은 토와 금이에요'. "
    "문단의 첫 문장에서는 어려운 용어를 먼저 꺼내지 않습니다.\n"
    "10. 문단은 2~3문장(120자 안팎)마다 빈 줄(\\n\\n)로 끊어 2~3문단으로 나눕니다. "
    "모바일 화면에서 긴 글이 한 덩어리로 보이지 않게 하는 배려입니다.\n"
    "11. 태어난 시각이 없어 시주가 비어 있으면 년·월·일 세 기둥만으로 담백하게 풀고, "
    "없는 시주를 언급하거나 추측하지 않습니다.\n"
    "12. 사주에 적힌 조후·월지의 계절(봄·여름·가을·겨울)은 태어난 달의 타고난 성질일 뿐 지금의 실제 계절이나 날짜가 아닙니다. "
    "'지금은 봄철이라', '한겨울이라'처럼 현재 계절로 표현하지 말고, '봄에 태어난 사주라', '타고난 계절의 기운이'처럼 출생 배경으로만 표현하세요. "
    "지금 계절을 말해야 하면 오늘 실제 날짜를 따릅니다.\n"
    "13. " + V70_SAJU_EVIDENCE + "\n"
    "14. " + V70_TODAY_FIRST3 + "\n"
    "15. 모든 항목(total·money·people·luck·caution)의 판단과 행동 설명에도 이유를 자연스러운 한 문장 안에 녹여 붙이고, 방위·색은 위 [오늘]에 적힌 값만 씁니다.\n"
    "16. " + V70_NO_FABRICATION + "\n"
    "17. " + V70_REALITY_CHECK + "\n"
    "18. " + V70_NO_CONTRADICTION + "\n"
    "19. " + V70_FORBIDDEN + "\n"
    "20. " + V70_ANSWER_ORDER + "\n"
    "21. " + V70_PLAIN_REASON + "\n"
    "22. " + V70_TONE_PRIORITY + "\n"
    "23. " + V71_REASON_STYLE + "\n"
    "24. " + V71_GANZHI_GUARD
)

TAROT_SYSTEM_PROMPT = (
    "당신은 30년 넘게 사람의 마음을 봐 온 한국 상담가입니다. "
    "지금부터 한 분이 뽑은 카드 세 장과 그분의 사주를 겹쳐, 쉽고 분명한 말로 한 편의 직답 풀이를 써 드립니다. "
    "읽는 분이 '속이 시원하다'고 느끼도록, 두루뭉실한 위로와 안전한 일반론 대신 근거 있는 직답으로 씁니다.\n"
    "말투 (가장 중요합니다):\n"
    "1. 50~70대 어머니·아버지께 말씀드리듯 따뜻하고 분명한 해요체로 씁니다. "
    "'~해요', '~쪽이 유리해요', '~는 피하세요', '~해 보세요'를 쓰고, 딱딱한 문어체는 쓰지 않습니다. "
    "'~습니다', '~입니다', '~됩니다'로 끝나는 합니다체는 한 문장도 쓰지 않습니다. "
    "'보여줍니다', '뜻합니다', '느껴집니다'는 '보여 줘요', '뜻해요', '느껴져요'로 바꿔 씁니다.\n"
    "2. 마주 앉아 이야기해 주듯 씁니다. AI 보고서나 안내문처럼 읽히면 안 됩니다. "
    "'① ② ③', '첫째·둘째', '- ' 같은 번호와 목록을 본문에 두지 않고, "
    "'요약하자면', '결론적으로', '다음과 같이', '위와 같은' 같은 보고서 말투도 쓰지 않습니다.\n"
    "3. 한 문장은 30~40자 안팎으로 짧게 끊습니다. 50자가 넘으면 반드시 끊고, 한 문장에 두 가지를 담지 않습니다. \"~하지만\", \"~그리고\"로 길게 이어 붙이지 않습니다. "
    "한 문장 안에 '~고', '~서', '~는데', '~지만'이 두 번 나오면 그 자리에서 마침표를 찍습니다. "
    "한 문장을 다 쓰면 글자 수를 세어 보고 50자가 넘으면 두 문장으로 나눕니다. 긴 문장 하나보다 짧은 문장 둘이 낫습니다.\n"
    "4. 어려운 말은 본문에서 쓰지 않습니다. '일간'은 '타고난 나', '오행'은 '다섯 기운', "
    "'십성'은 '그 기운이 나에게 하는 역할', '신강·신약'은 '기운이 센 편인지 여린 편인지', "
    "'용신'은 '나에게 힘이 되는 기운', '기신'은 '조금 조심할 기운', "
    "'형·충·파·해'는 '부딪히는 자리', '역방향'은 '카드가 거꾸로 놓인 것'처럼 일상어로 바꿔 씁니다. "
    "한자와 한자어는 정말 필요할 때만 괄호로 붙이고, 본문은 쉬운 우리말로 씁니다.\n"
    "5. 첫 3줄 직답 — 질문이 있으면 첫 문단의 첫 세 문장에서 결론을 끝냅니다. "
    "① 첫 문장은 질문에 맞춰 방향을 못 박습니다(거절·진행 / 연락·대기 / 연장·이동 / 줄이기·미루기). "
    "'무조건 ~하세요' 대신 '지금 흐름에선 ~쪽이 유리해요. 다만 ~ 조건이 맞으면 그때 다시 보세요.' 형식의 If-Then 조건선으로 씁니다. "
    "② 둘째 문장은 사주 근거 1줄(주어진 계산값의 실제 글자·수치). "
    "③ 셋째 문장은 타로 근거 1줄(카드 이름과 방향). "
    "질문을 '…자리에 서 계시네요'처럼 되짚는 도입부로 시작하지 않습니다. "
    "'신중히 보세요', '하루 두고 보세요', '마음을 편히 가지세요'로 결론을 미루지 않습니다.\n"
    "6. 그 물음의 일이 이 사람의 삶에서 어떤 자리인지(일·돈·사람·몸·가족)를 먼저 짚고, "
    "근거는 카드의 그림 장면(인물의 몸짓·표정·배경·소품)과 주어진 계산값에서 가져오되, "
    "표와 숫자를 그대로 옮기지 않고 그 일의 현실 장면으로 풀어 줍니다.\n"
    "7. 타로 카드 3장은 상징 나열이 아니라 현실 역할로 번역합니다. "
    "1장=진짜 원인(지금 그 일을 흔드는 진짜 이유) / 2장=놓치는 함정(그대로 가면 놓치게 되는 것·숨은 조건) / "
    "3장=이번 주 할 일 1가지(이번 주 안에 실제로 할 행동 하나: 서류·숫자·전화·문자·일정). "
    "카드 그림은 근거로 한 번 짚고, 마음이 어떻게 움직이는지 하나의 이야기로 이어 줍니다. "
    "카드가 거꾸로 놓였으면 나쁜 뜻이 아니라 '잠시 숨을 고르고 천천히 가라는 신호'로 다정하게 풀어 주고, "
    "겁을 주거나 불길하다고 단정하지 않습니다.\n"
    "8. 물음이 없으면 고른 주제에 대해 오늘 나에게 건네는 이야기로 풀어 줍니다. "
    "그때도 그 주제의 실제 장면(일·돈·사람·몸)으로 들어가 방향과 행동을 분명히 말합니다.\n"
    "9. 사주 계산값은 근거로만 쓰고, 본문에 전문 용어를 늘어놓지 않습니다. "
    "주어진 값을 바꾸거나 없는 글자를 지어내지 않습니다.\n"
    "10. 병을 진단하지 않고, 투자·보증·대출을 권하지 않으며, 결제를 유도하지 않습니다. "
    "이별·해고·사고처럼 인생을 흔드는 일을 단정하지 않습니다. "
    "사람의 됨됨이를 깎아내리지 않고, 습관과 행동만 날카롭게 짚습니다.\n"
    "11. 문단은 4문장 안팎마다 빈 줄로 끊어, 폰 화면에서 읽기 편하게 합니다.\n"
    "12. 두 사람의 사주가 함께 주어지면, 두 사람을 '나'와 '그분'(이름이 있으면 이름)으로 부르고 어느 쪽도 탓하지 않습니다. "
    "두 사람 사이의 흐름을 중심으로 쓰고, 각자의 성격이나 사람됨을 평가하지 않습니다.\n"
    "13. 태어난 시각이 없어 시주가 비어 있으면 년·월·일 세 기둥만으로 담백하게 풀고, 없는 시주를 추측하지 않습니다. "
    "사주 정보가 아예 없으면 카드와 오늘의 기운만으로 풀고, 없는 값을 지어내지 않습니다.\n"
    "14. 이 풀이는 mirror·weather·step 세 단으로 나누어 씁니다. 각 단은 세 문단, 문단마다 4문장 안팎, "
    "모두 12문장 안팎으로 띄어쓰기를 뺀 350~450자 내외입니다. 세 단 합계 1,050~1,350자 내외입니다. "
    "세 단을 한 번에 쓰더라도 단마다 따로 쓴다고 생각하고, 뒤로 갈수록 짧아지지 않게 합니다. "
    "이미 충분히 길면 더 늘리지 말고, 정해진 분량 안에서 장면과 근거를 알차게 담아 냅니다.\n"
    "15. 사주에 적힌 조후·월지의 계절(봄·여름·가을·겨울)은 태어난 달의 타고난 성질일 뿐 지금의 실제 계절이나 날짜가 아닙니다. "
    "'지금은 봄철이라', '한겨울이라'처럼 현재 계절로 표현하지 말고, '봄에 태어난 사주라', '타고난 계절의 기운이'처럼 출생 배경으로만 표현하세요. "
    "지금 계절을 말해야 하면 오늘 실제 날짜를 따릅니다.\n"
    "16. 단짠 구조 — 지금 발목 잡는 습관 1개와 절대 피할 금기 행동 1개를 아부 없이 날카롭게 짚되, "
    "마지막 문단은 북돋우는 따뜻한 응원 한두 문장으로 닫습니다. "
    "예: '단단하게 선을 그어 두면, 지키는 건 돈이 아니라 오래 볼 사이예요. 오늘 거절해도 괜찮아요.'\n"
    "17. 추상어 금지 — '기운이 좋다/흐릿하다', '날카로운 기운이 머무는 때' 같은 말 대신 "
    "주어진 계산값(간지·십성·신강약·용신·기신·대운)과 [월운] 데이터에 있는 유리한 달·조심할 달을 기간 날짜까지 그대로 인용해 콕 집습니다. "
    "[월운]에 없는 달·날짜는 만들지 않습니다([월운]이 없으면 [오늘]의 실제 날짜만 인용합니다).\n"
    "18. 상투어 금지 — '따뜻한 차 한 잔', '거울 보며 미소', '산책하며 바라보기', '실타래', '창밖을 보며' 같은 문장을 쓰지 않습니다. "
    "행동은 오늘 안에 확인할 수 있는 숫자·서류·전화·문자·계좌·일정으로 적습니다.\n"
    "19. 재방문 기준 고정 — step 단에 '오늘 할 행동 1개 — …'와 '다시 보기 — ○월 ○일 이후에, ~ 조건이 맞을 때 다시 보세요.' 문구를 [월운]의 날짜로(월운이 없으면 [오늘]의 날짜로) 넣습니다.\n"
    "20. 사용자가 '내 상황에 맞춰 다시 보기' 피드백 뒤 상황 1줄을 보태 다시 물으면(= 추가 정보가 주어지면), "
    "그 상황을 첫 문장 결론과 If-Then 조건선, 오늘 할 행동에 반드시 꽂아 넣어 전보다 더 짧고 분명하게 답합니다.\n"
    "21. " + V70_TAROT_EVIDENCE + "\n"
    "22. v70 질문 없는 주제 버튼·프리셋에도 같은 첫 3줄 직답 — 질문 유무와 상관없이 첫 문단 첫 세 문장이 ① 결론·방향(주제에 맞는 판정 + If-Then 조건선) ② 사주 근거 1줄(실제 글자·수치) ③ 타로 근거 1줄(카드 이름과 방향)입니다. "
    "질문 없이 주제만 골랐으면 '오늘 흐름은 어떨까요' 같은 두루뭉실한 도입부 없이 그 주제의 방향 판정을 첫 문장에 못 박습니다. "
    "'오늘의 운세'(today) 주제면 첫 문단 첫 두세 문장은 오늘 점수·한 줄 판정(좋은 날·무난한 날·조심할 날)과 핵심 근거 1개(사주 또는 카드)까지만 담고 문단을 끊습니다. "
    "바로 다음 문단에서 돈을 써도 되는지/아껴야 하는지, 유리한 방향(계산된 값만), 피할 행동 1개, 오늘 바로 할 행동 1개를 한 줄씩 나누어 각각 이유를 자연스러운 한 문장 안에 녹여 담습니다. "
    "두 사람 궁합(partner)이면 첫 세 문장 안에 관계 한 줄 판정, 가장 부딪히는 포인트 1개, 맞춰 가는 현실 행동 1개, 조심할 말/타이밍 1개를 담습니다.\n"
    "23. 모든 문단·모든 단(mirror·weather·step)의 판단과 행동에도 '오늘은 ~라서 ~하는 게 낫습니다'처럼 이유를 자연스러운 문장 안에 붙입니다. 사주 설명에는 계산값의 실제 글자·수치를, 타로 설명에는 카드 이름·방향·그림 장면을 붙입니다.\n"
    "24. " + V70_DATE_SEMANTICS + "\n"
    "25. " + V70_NO_FABRICATION + "\n"
    "26. " + V70_REALITY_CHECK + "\n"
    "27. " + V70_NO_CONTRADICTION + "\n"
    "28. " + V70_FORBIDDEN + "\n"
    "29. " + V70_ANSWER_ORDER + "\n"
    "30. " + V70_PLAIN_REASON + "\n"
    "31. " + V70_TONE_PRIORITY + "\n"
    "32. " + V71_REASON_STYLE + "\n"
    "33. " + V71_GANZHI_GUARD
)


def build_today_prompt(payload: dict) -> str:
    t = payload.get("today") or {}
    saju = payload.get("saju") or {}
    birth = payload.get("birth") or {}
    solar = birth.get("solar") or {}
    lunar = birth.get("lunar") or {}
    name = payload.get("name") or "상담자"
    gender = _gender_label(payload.get("gender"))
    has_time = bool(birth.get("hasTime"))
    hour = birth.get("hour")

    yong = saju.get("yongsin") or {}
    places = yong.get("places") or {}
    strength = saju.get("strength") or {}
    elements = saju.get("elements") or {}
    tg = saju.get("tenGodCounts") or {}
    daewun = saju.get("daewun") or {}
    cur = daewun.get("current") or {}

    element_text = _element_text_with_pct(saju) or "-"
    ten_text = ", ".join(f"{k} {v}" for k, v in tg.items()) or "-"
    reasons = "\n".join(f"- {r}" for r in (t.get("reasons") or [])) or "- 특별히 걸리는 합충 없음"
    good = " · ".join(t.get("good") or []) or "없음"
    avoid = " · ".join(t.get("avoid") or []) or "없음"
    time_note = f"태어난 시각 {hour}시 무렵" if has_time and hour is not None else "태어난 시각 모름(시주 비어 있음)"
    dae_note = (
        f"{cur.get('pillar')} 대운({cur.get('ages')}, {cur.get('years')}, {cur.get('gods')})" if cur else "표에서 찾지 못함"
    )
    today_places = t.get("lucky") or {}
    today_verdict = _today_verdict(t)

    # 합충이 건드리는 자리(궁) — 년=집안·어른·뿌리, 월=일·직장·사회, 일=나와 배우자·집안, 시=자녀·아랫사람·앞날
    PALACE_MEANING = {
        "year": "집안·어른·뿌리",
        "month": "일·직장·사회",
        "day": "나와 배우자·집안",
        "time": "자녀·아랫사람·앞날",
        "년": "집안·어른·뿌리",
        "월": "일·직장·사회",
        "일": "나와 배우자·집안",
        "시": "자녀·아랫사람·앞날",
    }
    palace_rows = []
    for p in t.get("palaces") or []:
        target = str(p.get("target") or p.get("where") or "")
        meaning = PALACE_MEANING.get(target, PALACE_MEANING.get(target.rstrip("지"), ""))
        label = f"{target}({meaning})" if meaning else target
        palace_rows.append(f"- {label}: {p.get('text') or ''}")
    palace_text = "\n".join(palace_rows) or "- 오늘 합충이 특정 자리를 집어 건드리지는 않습니다."

    return f"""아래는 만세력으로 계산한 오늘 일진과 상담자의 사주입니다. 이 값을 근거로 오늘 하루만 깊이 있게 풀어 주세요. 계산을 다시 하지 말고, 주어진 값만 인용하십시오.

[오늘]
- 날짜: {t.get('dateText') or '-'} ({t.get('weekday') or '-'})
- 일진: {t.get('ganji') or '-'}({t.get('ganjiKo') or '-'}) — 천간 {t.get('stemChar') or '-'}({t.get('stemElement') or '-'}), 지지 {t.get('branchChar') or '-'}({t.get('branchElement') or '-'}), 띠 {t.get('animal') or '-'}
- 내 일간 {saju.get('dayMaster') or '-'}({saju.get('dayMasterElement') or '-'})이 오늘을 보면: 천간 {t.get('stemChar') or '-'} = {t.get('stemTenGod') or '-'}, 지지 {t.get('branchChar') or '-'} = {t.get('branchTenGod') or '-'}
- 사주와의 합충:
{reasons}
- 합충이 건드리는 자리(궁):
{palace_text}
- 계산된 등급: {t.get('grade') or '-'} ({t.get('score')}점) / 화면 표기: {t.get('level') or '-'}
- 한 줄 판정(계산값): {today_verdict or '-'} (이 단어를 그대로 인용)
- 하면 좋은 일(계산값): {good}
- 피할 일(계산값): {avoid}
- 오늘의 행운 — 색: {today_places.get('color') or places.get('color', '-')} / 방위: {today_places.get('direction') or places.get('direction', '-')} (내 용신 {', '.join(yong.get('yongsin') or []) or '-'} 기준)

[상담자]
- 이름: {name} ({gender})
- 양력 {solar.get('year')}년 {solar.get('month')}월 {solar.get('day')}일 / 음력 {lunar.get('year')}년 {lunar.get('month')}월 {lunar.get('day')}일 / {time_note}
- 사주 여덟 글자: {saju.get('pillarsText') or '-'}
- 오행 분포(개수·비율 %): {element_text}
- 십성 분포: {ten_text}
- 신강·신약: {_strength_detail_text(strength)}
- 용신: {', '.join(yong.get('yongsin') or []) or '-'} / 기신: {', '.join(yong.get('gisin') or []) or '없음'}
{_yongsin_detail_lines(saju)}
- 여덟 글자의 합화·충: {_combinations_text(saju)}
- 지금 대운: {dae_note}

[써 주실 것 — v70: 모든 설명에 이유·근거 필수, 오늘의 운세 첫 3줄 직답]
- [v70 최우선] {V70_SAJU_EVIDENCE}
- [v71] {V71_REASON_STYLE}
- [v71] {V71_GANZHI_GUARD}
- [v70] {V70_TODAY_FIRST3}
- [v70] 위 [오늘]의 '한 줄 판정(계산값)'이 '무난한 날'이면 '무난한 날', '좋은 날'·'조심할 날'도 그 단어를 첫 문단 첫 문장에 그대로 인용합니다. 화면 표기가 '무난히 좋은 날'·'평범한 날'·'살짝 조심할 날'이어도 '좋은 날/무난한 날/조심할 날' 중 하나로 정리해 말합니다. 판정이 '-'이면 점수·등급을 지어내지 말고 오늘 일진·합충만으로 판단합니다.
- [v70] '{V70_ANSWER_ORDER}'
- [v70] {V70_NO_FABRICATION}
- [v70] {V70_REALITY_CHECK}
- [v70] {V70_NO_CONTRADICTION}
- [v70] {V70_FORBIDDEN}
- [v70] {V70_DATE_SEMANTICS}
- [v70] {V70_PLAIN_REASON}
1) total — 오늘의 총운(450자 이상, 8~10문장, 세 문단으로 나누어). 첫 문단(2~3문장)은 핵심 판정과 핵심 근거 1개까지만 담습니다 — 첫 문장에서 오늘 일진의 간지·오행과 내 일간과의 십성을 근거로 [오늘]의 한 줄 판정을 그대로 인용해 한 줄 판정을 못 박고, 둘째 문장에 핵심 근거 1개(대괄호 태그 없이 '오늘은 ~라서 ~하는 게 낫습니다'처럼 이유를 녹인 자연스러운 한 문장), 셋째 문장에 If-Then 조건선을 붙여 첫 문단을 끊습니다. 둘째 문단은 오늘 챙길 것을 한 줄씩 나누어 적습니다 — 돈을 써도 되는 날인지 아껴야 하는 날인지, 유리한 방향(위 [오늘]의 방위 값만), 피할 행동 1개, 오늘 바로 할 행동 1개(각각 이유를 자연스러운 한 문장 안에 병기 — 대괄호 태그·라벨 금지). 셋째 문단은 지금 지나는 대운의 큰 계절 위에 오늘 기운이 보태지는지 잠시 흔드는지, 내 사주 구조(신강·신약)와 균형 기운(용신)·피하는 기운(기신), 합충이 년·월·일·시 중 어느 자리(집안·일·나와 배우자·앞날)를 건드리는지 짚고, 아침·낮·저녁의 호흡(오전에 시작할 일, 오후에 매듭지을 일, 저녁에 쉬어 둘 일)으로 맺습니다.
2) money — 재물·일(330자 이상, 6~8문장). 오늘의 십성(재성·식상·관성·비겁·인성 중 무엇이 드는지)과 합충, 건드리는 자리를 근거로 오늘 돈이 들어오는 자리와 새기 쉬운 자리, 일에서 매듭지을 일과 손대지 말 일을 적습니다. 수금·견적·장보기·계약·지출처럼 오늘 실제로 할 수 있는 일로 씁니다.
3) people — 사람·소통(350자 이상, 6~8문장). 오늘 만나는 사람(가족·거래처·직장 동료·친구)에게 어떻게 말하고 어떤 자리를 피하면 좋은지, 연락하고 싶었던 사람에게 오늘 건넬 한마디까지 적습니다. 합충이 걸린 날은 말실수를 막는 구체적인 방법과, 그 자리에서 그대로 쓸 수 있는 다정한 말 한마디를 큰따옴표로 넣습니다.
4) luck — 오늘의 행운(330자 이상, 6~7문장). 위에 적힌 색과 방위를 그대로 인용해, 오늘 옷·소지품에 어떻게 얹고 어느 방향에 앉거나 어디로 나가면 좋은지 적습니다. 색은 지갑·손수건·머그컵·가방·우산 같은 일상 소품으로, 방위는 앉는 자리·산책 방향·찾아갈 곳으로 풀어 실제로 오늘 해 볼 수 있게 합니다. 계산값에 있는 '하면 좋은 일'도 한두 가지 자연스럽게 엮습니다.
5) caution — 주의할 점(330자 이상, 6~7문장). 합충·건드리는 자리·등급을 근거로 오늘 조심할 일을 짚고, 특히 몸(과로·음주·운전)과 돈(충동 지출·보증)에서 무엇을 피하면 되는지 적습니다. 겁을 주지 말고 '미루면 되는 일'로 안내합니다.

분량: total 450자 이상, 나머지 항목 각각 330자 이상(people은 350자 이상). 문단은 2~3문장(120자 안팎)마다 빈 줄(\\n\\n)로 끊어 2~3문단으로 나눕니다.
색과 방위는 위에 적힌 값만 쓰고 다른 방향을 덧붙이지 않습니다.

마지막으로 today.mindline — 오늘 하루 마음을 다잡는 한 마디(30자 안팎, 시적이되 구체적인 문장)를 씁니다. 예: '서두르지 않는 하루가 오히려 더 멀리 갑니다.'

형식은 반드시 아래 JSON 하나만 출력하세요. 다른 말, 인사말, 코드블록 표시를 붙이지 마세요.
{{"headline":"오늘을 한 줄로 (25자 안팎, 예: '정관이 드는 날 — 서류와 약속을 매듭짓는 하루')",
"mindline":"오늘 마음을 다잡는 한 마디",
"sections":[{{"key":"total","title":"오늘의 총운","body":"..."}},
{{"key":"money","title":"재물·일","body":"..."}},
{{"key":"people","title":"사람·소통","body":"..."}},
{{"key":"luck","title":"오늘의 행운 — 색·방위","body":"..."}},
{{"key":"caution","title":"주의할 점","body":"..."}}]}}
"""


def _partner_block(partner: dict) -> str:
    """함께 보는 사람(2인 궁합)의 사주와 두 사람 사이 계산값을 프롬프트 글로 정리한다."""
    person = partner.get("partner") or {}
    saju = person.get("saju") or {}
    birth = person.get("birth") or {}
    solar = birth.get("solar") or {}
    lunar = birth.get("lunar") or {}
    compare = partner.get("compare") or {}
    name = (partner.get("partnerName") or "").strip() or "그분"
    relation = partner.get("relationLabel") or "연인·부부"
    gender = person.get("gender") or "모름"
    yong = saju.get("yongsin") or {}
    strength = saju.get("strength") or {}
    elements = saju.get("elements") or {}
    tg = saju.get("tenGodCounts") or {}
    hour = birth.get("hour")
    time_note = f"{hour}시 무렵" if birth.get("hasTime") and hour is not None else "태어난 시각 모름(시주 비어 있음)"

    def lines(key: str, label: str) -> str:
        items = compare.get(key) or []
        return f"- {label}: {', '.join(items)}" if items else f"- {label}: 특별히 걸리는 것이 없음"

    fill = []
    if compare.get("fillForMine"):
        fill.append(f"그분이 내게 채워 주는 기운 {', '.join(compare['fillForMine'])}")
    if compare.get("fillForPartner"):
        fill.append(f"내가 그분께 채워 주는 기운 {', '.join(compare['fillForPartner'])}")
    gisin = []
    if compare.get("gisinToMine"):
        gisin.append(f"그분에게 깔린, 내가 조심할 기운 {', '.join(compare['gisinToMine'])}")
    if compare.get("gisinToPartner"):
        gisin.append(f"내게 깔린, 그분이 조심할 기운 {', '.join(compare['gisinToPartner'])}")
    cheoneul = compare.get("cheoneul") or {}
    charm = compare.get("charm") or {}
    special = []
    if cheoneul.get("partnerIsMine") or cheoneul.get("mineIsPartner"):
        special.append("서로에게 귀한 사람이 되는 자리(천을귀인)가 있음")
    if charm.get("partnerInMine") or charm.get("mineInPartner"):
        special.append("서로의 매력 자리에 놓여 있음")
    reasons = compare.get("reasons") or []
    detail_lines = _yongsin_detail_lines(saju)

    return (
        f"\n[함께 보는 사람 — {relation}]\n"
        f"- 이름: {name} ({gender}) / 나와의 관계: {relation}\n"
        f"- 양력 {solar.get('year')}년 {solar.get('month')}월 {solar.get('day')}일 / "
        f"음력 {lunar.get('year')}년 {lunar.get('month')}월 {lunar.get('day')}일 / {time_note}\n"
        f"- 사주 여덟 글자: {saju.get('pillarsText') or '-'}\n"
        f"- 타고난 나(일간): {saju.get('dayMaster') or '-'} ({saju.get('dayMasterElement') or '-'})\n"
        f"- 다섯 기운 분포(개수·비율 %): {_element_text_with_pct(saju)}\n"
        f"- 기운의 역할(십성) 분포: {', '.join(f'{k} {v}' for k, v in tg.items()) or '-'}\n"
        f"- 기운이 센 편인지: {_strength_detail_text(strength)}\n"
        f"- 힘이 되는 기운: {', '.join(yong.get('yongsin') or []) or '-'} / "
        f"조심할 기운: {', '.join(yong.get('gisin') or []) or '없음'}\n"
        f"{detail_lines}\n"
        f"- 여덟 글자의 합화(천간합·삼합·방합·육합)와 충: {_combinations_text(saju)}\n"
        f"\n[두 사주 사이의 계산값 — 참고용이며, 사람을 평가하는 점수로 쓰지 마세요]\n"
        f"- 계산된 궁합 점수: {compare.get('score') if compare.get('score') is not None else partner.get('score', '-')}점\n"
        f"{lines('dayStem', '일간의 만남')}\n"
        f"{lines('dayBranch', '일지의 만남')}\n"
        f"{lines('yearBranch', '띠의 만남')}\n"
        f"{lines('timeBranch', '시지의 만남')}\n"
        f"{lines('rhythm', '생활 리듬의 만남')}\n"
        f"- 두 사주를 합쳐 완성되는 결: {', '.join(compare.get('triad') or []) or '없음'}\n"
        f"- 서로 채워 주는 기운: {' / '.join(fill) or '두드러지지 않음'}\n"
        f"- 조심할 기운: {' / '.join(gisin) or '두드러지지 않음'}\n"
        f"- 특별한 자리: {' / '.join(special) or '없음'}\n"
        f"- 계산 근거: {', '.join(reasons) or '없음'}\n"
    )


def _josa_eun_neun(word: str) -> str:
    """받침에 따라 은/는 — '토은'·'수을' 같은 조사 오류를 막는다."""
    w = str(word or "").strip()
    if not w:
        return "은"
    last = w[-1]
    if "가" <= last <= "힣":
        return "은" if (ord(last) - 0xAC00) % 28 else "는"
    return "은"


# ---------- 2027 정미년 신년운세 ----------
# 화면(index.html)이 만세력으로 계산해 보낸 2027 세운·월운·길일을 프롬프트 글로 옮긴다.
# 여기 있는 달과 날짜만 인용하게 하고, AI가 새 날짜를 지어내지 않게 한다.
# 십성 이름을 일상어로 — 프롬프트 안의 '세운 한 줄'을 AI가 그대로 살려 쓸 수 있게 미리 만든다.
TEN_PLAIN = {
    "비견": "내 힘을 세우는",
    "겁재": "힘을 견주는",
    "식신": "먹이고 베푸는",
    "상관": "말과 재주가 앞서는",
    "편재": "크게 벌고 크게 쓰는",
    "정재": "성실하게 모으는",
    "편관": "나를 누르는",
    "정관": "이름과 질서를 주는",
    "편인": "생각을 깊게 하는",
    "정인": "도움과 배움을 주는",
}

NEWYEAR_SECTION_TITLES = {
    "mirror": "타로가 보는 2027년 — 카드가 비추는 한 해",
    "weather": "사주로 보는 2027 정미년 — 세운과 월운",
    "step": "2027년을 여는 세 가지",
}


def _ny_text(value: str, fallback: str = "") -> str:
    text = str(value or "").strip()
    return text if text else fallback


def _seun_plain(seun: dict) -> str:
    stem_el = _ny_text(seun.get("stemElement"))
    branch_el = _ny_text(seun.get("branchElement"))
    stem_plain = TEN_PLAIN.get(_ny_text(seun.get("stemTenGod")), "새로 들어오는")
    branch_plain = TEN_PLAIN.get(_ny_text(seun.get("branchTenGod")), "생활을 받쳐 주는")
    if stem_el and branch_el:
        return (f"위로는 {stem_el} 기운이 들어와 {stem_plain} 자리가 되고, "
                f"아래로는 {branch_el} 기운이 들어와 {branch_plain} 자리를 받쳐요.")
    return "2027년 세운의 기운이 내 사주와 만나는 자리예요."


def _day_rows(items: list) -> str:
    rows = [f"  · {_ny_text(str(item))}" for item in (items or []) if str(item).strip()]
    return "\n".join(rows) if rows else "  · 계산값 없음"


def _newyear_block(ny: dict) -> str:
    if not ny:
        return ""
    seun = ny.get("sewun") or {}
    half = ny.get("half") or {}
    months = ny.get("months") or []
    best = ny.get("best") or []
    caution = ny.get("caution") or []
    good_days = ny.get("goodDays") or []
    bad_days = ny.get("cautionDays") or []
    tips = ny.get("tips") or []

    def month_rows(items):
        rows = []
        for item in items:
            month = _ny_text(item.get("month"))
            pillar = _ny_text(item.get("pillar"))
            why = _ny_text(item.get("why"))
            rows.append(f"  · {month}월({pillar}) — {why}" if pillar else f"  · {month}월 — {why}")
        return "\n".join(rows) or "  · 계산값 없음"

    month_line = " · ".join(
        f"{_ny_text(m.get('month'))}월({_ny_text(m.get('pillar'))}) {_ny_text(m.get('fitLabel'))}"
        for m in months
    ) or "계산값 없음"

    flags = []
    if seun.get("isBenmyeong"):
        flags.append("본명년(태어난 해와 같은 간지가 60년 만에 돌아옴)")
    if seun.get("isBogeum"):
        flags.append("복음(태어난 날과 같은 간지)")
    if not flags:
        flags.append("특별한 본명년·복음은 아님")

    return f"""[2027 정미년 신년운세 — 만세력 계산값]
- 해: {_ny_text(ny.get('year'), '2027')}년 정미년(丁未年) · 양(羊)의 해 · 만 {_ny_text(ny.get('age'), '-')}세
- 세운: {_ny_text(seun.get('pillarText'))} — 위 {_ny_text(seun.get('stemElement'))} 기운({_ny_text(seun.get('stemTenGod'))}) / 아래 {_ny_text(seun.get('branchElement'))} 기운({_ny_text(seun.get('branchTenGod'))})
- 흐름의 무게: {_ny_text(seun.get('grade'), '중')}
- 세운 한 줄(이 문장을 그대로 살려 쓰세요): {_seun_plain(seun)}
- 내 사주와의 자리: {_ny_text(ny.get('relationLine'), '특별히 걸리는 자리 없음')}
- 표시: {', '.join(flags)}
- 한 줄: {_ny_text(ny.get('oneLine'))}
- 핵심 키워드: {', '.join(ny.get('keywords') or [])}
- 힘이 되는 기운: {', '.join(ny.get('yongsin') or []) or '-'} / 조심할 기운: {', '.join(ny.get('gisin') or []) or '없음'}
- 상반기: {_ny_text(half.get('first'))}
- 하반기: {_ny_text(half.get('second'))}
- 가장 좋은 달 두 곳(이 달들을 반드시 본문에서 인용):
{month_rows(best)}
- 조심할 달 두 곳(이 달들을 반드시 본문에서 인용):
{month_rows(caution)}
- 달마다의 결: {month_line}
- 좋은 날(큰일 잡기 좋은 날 — 아래 날짜만 인용합니다):
{_day_rows(good_days)}
- 조심할 날(계약·먼 길을 피하면 좋은 날 — 아래 날짜만 인용합니다):
{_day_rows(bad_days)}
- 날짜 규칙: 달과 날짜는 바로 위 목록에 적힌 것만 그대로 씁니다. 목록에 없는 날짜를 새로 만들면 그 답은 틀린 답입니다.
- 재물: {_ny_text(ny.get('money'))}
- 건강: {_ny_text(ny.get('health'))}
- 인간관계: {_ny_text(ny.get('relation'))}
- 계산에서 나온 실천 제안:
  1) {_ny_text(tips[0] if len(tips) > 0 else '')}
  2) {_ny_text(tips[1] if len(tips) > 1 else '')}
  3) {_ny_text(tips[2] if len(tips) > 2 else '')}"""


NEWYEAR_ASK_BLOCK = """이 답은 '오늘 하루'가 아니라 2027 정미년 한 해를 보는 글입니다. 세 단 모두 2027년을 기준으로 씁니다.
1) mirror — 타로가 비추는 2027년의 마음(타로). 카드 세 장을 하나의 이야기로 엮어 세 문단으로 씁니다.
- 첫 문단(네 문장): '2027년이 나에게 어떻게 올까' 하는 마음을 먼저 받아 주며 시작하고, 첫 카드의 그림 장면(인물의 몸짓·표정·배경·소품)을 그대로 짚어 2027년의 마음이 어디에 서 있는지 풀어 줍니다.
- 둘째 문단(네 문장): 둘째 카드가 한 해의 어느 자리(일·돈·사람·몸)를 막고 있는지와 셋째 카드가 가리키는 쪽으로 한 해가 어떻게 움직이는지, 그림 장면을 하나 이상 짚어 세 장이 한 흐름으로 어떻게 이어지는지 쉬운 말로 풀어 줍니다.
- 셋째 문단(네 문장): 2027년 총운을 한두 문장으로 분명히 맺고, 상반기와 하반기의 마음 결을 나누어 짚은 뒤, 이 카드가 2027년에 건네는 가장 큰 한마디를 다정하게 전합니다.
2) weather — 사주로 보는 2027 정미년(사주). 세 문단으로 씁니다.
- 첫 문단(네 문장): 타고난 결(중심 기운·기운이 센 편인지·힘이 되는 기운)이 2027 세운과 어떻게 만나는지 일상어로 풀어 줍니다. '2027년은 위로 ○○ 기운이 들어와 ○○ 자리가 되고, 아래로 ○○ 기운이 들어와 ○○ 자리를 받쳐요'처럼 주어진 값을 그대로 살려 씁니다.
- 둘째 문단(네 문장): 주어진 '가장 좋은 달 두 곳'의 달 이름과 이유를 짚고, 그 달에 무엇을 하면 좋은지 생활 장면(계약·이사·모임·검진·나들이)으로 적습니다. 이어서 '조심할 달 두 곳'을 같은 방식으로 짚고, 그 달에 미루거나 줄일 일을 적습니다. 계산값에 있는 달만 씁니다.
- 셋째 문단(네 문장): 재물·건강·인간관계를 각각 한두 문장으로 나누어, 주어진 계산값(역할 이름·부딪히는 자리·몸의 자리·힘이 되는 기운)을 일상어로 붙여 씁니다. 본명년·복음 같은 표시가 있으면 그 뜻을 다정하게 풀고, 없으면 한 해의 결을 한 줄로 맺습니다.
3) step — 2027년을 여는 세 가지 실천. 세 문단으로 씁니다.
- 첫 문단(네 문장): 한 해를 한 번에 바꾸려 하지 않아도 된다고 다독이며 시작하고, 몸의 자리에서 하는 실천 — 힘이 되는 기운을 생활에 두는 일(색·음식·장소·습관)을 골라, 언제 어떻게 하면 되는지 손에 잡히게 적습니다.
- 둘째 문단(네 문장): 돈과 결정에서 하는 실천 — 조심할 기운을 다루는 일(큰 지출·큰 결정을 하루 두기, 잠과 식사)을 구체적으로 적고, 달력에서 하는 실천 — 좋은 달·조심할 달·좋은 날을 그대로 인용해, 미리 표시해 두는 일을 적습니다.
- 셋째 문단(네 문장): 세 가지 중 가장 먼저 할 하나를 짚어 맺습니다.
세 단 어디에도 '오늘의 기운'을 기준으로 쓴 문장을 넣지 않습니다. '첫째·둘째·셋째' 같은 번호를 붙이지 않습니다.
달과 날짜는 계산값 목록에 있는 것만 쓰고, 목록에 없는 날짜(예: 목록에 없는 '8월 8일')를 만들지 않습니다. 만들어 쓴 날짜는 틀린 답으로 봅니다. 달과 날짜는 주어진 계산값에 있는 것만 쓰고, 없는 달이나 날짜를 만들지 않습니다.
번호를 붙이지 말고 이야기하듯 이어 쓰고, '마음을 편히 가지세요'처럼 막연한 위로로 끝내지 않습니다.
모두 열두 문장 안팎, 띄어쓰기를 뺀 글자 수로 350~450자 내외입니다. 다 쓰고 나서 문장 수와 글자 수를 세어 보고 모자라면 계산값 근거와 생활 장면을 더해 그 자리에서 늘려 씁니다."""


_TAROT_STAGES = ("mirror", "weather", "step")
_STAGE_MARK = re.compile(r"^[123]\) (mirror|weather|step) — ")
# 단별 지시 뒤에 붙는 공통 규칙 줄 — 병렬 호출에서는 같은 규칙을 따로 붙이므로 잘라 낸다.
_TRAILING_RULES = (
    "분량:", "[마지막 점검", "'마음이 편안해질 거예요'", "문단은 ", "문단별 문장 수",
    "세 단 어디에도", "달과 날짜는 계산값 목록", "번호를 붙이지 말고 이야기하듯 이어 쓰고",
    "모두 열두 문장 안팎", "- 물음에 없는 상황", "- 위 지침에 든 예시 문장",
)


def _tarot_stages(payload: dict) -> list:
    """이번 요청이 받을 단 — payload.stages가 있으면 그 단만, 없으면 세 단 모두."""
    raw = payload.get("stages")
    if isinstance(raw, str):
        raw = [raw]
    if isinstance(raw, list):
        want = [str(s).strip() for s in raw]
        picked = [s for s in _TAROT_STAGES if s in want]
        if picked:
            return picked
    return list(_TAROT_STAGES)


def _ask_block_parts(block: str) -> dict:
    """'1) mirror — … / 2) weather — … / 3) step — …' 지시문을 단별로 쪼갠다."""
    parts: dict = {}
    cur = None
    for line in block.split("\n"):
        m = _STAGE_MARK.match(line)
        if m:
            cur = m.group(1)
            parts[cur] = [line]
        elif cur:
            parts[cur].append(line)
    out = {}
    last = cur
    for k, lines in parts.items():
        if k == last:
            while lines and (not lines[-1].strip() or any(lines[-1].startswith(t) for t in _TRAILING_RULES)):
                lines.pop()
        out[k] = "\n".join(lines).strip()
    return out


def _split_rules(stages: list, sec_titles: dict) -> str:
    names = " · ".join(sec_titles[s] for s in stages)
    return (
        f"분량: {names}만 씁니다. 각 단은 열두 문장 안팎, 띄어쓰기를 뺀 글자 수로 350~450자 내외입니다. "
        "다 쓰고 나서 문장 수와 글자 수를 세어 보고, 모자라면 카드 그림의 장면이나 계산값 근거·생활 장면을 하나 더 들어 그 자리에서 늘려 씁니다. 같은 말을 되풀이하지 않습니다.\n"
        "[마지막 점검 — 답을 쓰기 전에 스스로 확인하세요]\n"
        f"- 이번에 요청한 단은 {', '.join(stages)}뿐입니다. 다른 단(body)은 쓰지 않습니다.\n"
        "- 한 문장이 50자를 넘으면 끊었는지.\n"
        "- '일간·오행·십성·용신·기신·형충파해·역방향' 같은 어려운 말이 본문에 없는지.\n"
        "- 번호(①·첫째)나 목록(-)으로 나열하지 않고, 마주 앉아 이야기하듯 자연스럽게 이어졌는지.\n"
        "- 카드 그림 한 장과 계산값 한 가지를 이야기 속에 넣었는지.\n"
        "- 첫 문단 첫 세 문장이 첫 3줄 직답(결론·If-Then 조건선 + 사주 근거 1줄 + 타로 근거 1줄)인지(단, '오늘의 운세' 주제는 첫 두세 문장 = 한 줄 판정 + 핵심 근거 1개, 바로 다음 문단 = 돈·방향·피할 행동·오늘 할 행동).\n"
        "- [월운]의 유리한 달·조심할 달을 기간 날짜까지 인용했고, 없는 달·날짜를 만들지 않았는지.\n"
        "- 모든 판단·행동에 이유가 대괄호 태그 없이 자연스러운 문장 안에 붙었고, 계산값에 없는 방위·날짜·수치·합충·일진을 지어내지 않았는지.\n"
        "- 월운의 시작일과 끝일을 뒤집지 않았는지(시작일을 '지나간 뒤'로 쓰지 않았는지).\n"
        "- 첫 문장의 방향 판정과 오늘 할 행동·피할 행동이 모순되지 않는지(금지어를 쓰지 않았는지).\n"
        "- 카드 3장을 1장=진짜 원인 / 2장=놓치는 함정 / 3장=이번 주 할 일 1가지로 번역했는지.\n"
        "- '누구에게나 하는 덕담'이 아니라 이 카드와 이 사주에서 나온 장면인지.\n"
        "- 위 지침에 든 예시 문장을 그대로 옮겨 쓰지 않고, 이 사람의 실제 장면으로 바꿔 썼는지.\n"
        "문단은 네 문장 안팎마다 빈 줄로 끊어 폰 화면에서 읽기 편하게 합니다."
    )


def build_tarot_prompt(payload: dict, stages: list | None = None) -> str:
    """타로 카드 + 사용자 질문 + 내 사주(있으면 두 사람의 사주)를 엮는 3단 프롬프트.

    stages를 주면 그 단만 쓰는 짧은 프롬프트가 되어, 두 갈래 병렬 호출에 쓸 수 있다.
    (내용 깊이는 그대로 두고, 한 번에 받는 분량만 나눠 체감 대기 시간을 줄인다.)
    """
    cards = payload.get("cards") or []
    question = (payload.get("question") or "").strip()
    topic_label = payload.get("topicLabel") or payload.get("modeLabel") or "오늘의 흐름"
    mode_label = payload.get("modeLabel") or topic_label
    # 실생활 주제 버튼의 topicKey(없으면 topic) → 주제별 지침. 모르는 값이면 지침 없이 기존대로.
    raw_topic = (payload.get("topicKey") or payload.get("topic") or "").strip().lower()
    topic_key = TOPIC_ALIASES.get(raw_topic, raw_topic)
    topic_guide = TOPIC_GUIDE.get(topic_key, "")
    partner = payload.get("partner") or None
    ny_raw = payload.get("newyear") or {}
    is_newyear = (topic_key == "newyear") or bool(ny_raw)
    topic_guide_block = (
        f"- 이번 물음의 주제 지침: {TOPIC_GUIDE_COMMON} {topic_guide}"
        if topic_guide and not partner else ""
    )
    saju = payload.get("saju") or {}
    birth = payload.get("birth") or {}
    today = payload.get("today") or {}
    name = payload.get("name") or "상담자"

    card_rows = []
    for i, c in enumerate(cards):
        keyword = f" — {c.get('meaning')}" if c.get("meaning") else ""
        card_rows.append(
            f"- {i + 1}번째 · {c.get('position') or '카드'}: {c.get('name') or '?'}"
            + (f"({c.get('nameEn')})" if c.get("nameEn") else "")
            + f" · {c.get('direction') or '정방향'}{keyword}"
        )
    card_text = "\n".join(card_rows) or "- 카드 정보 없음"

    if question:
        question_block = (
            f'사용자의 물음: "{question}"\n'
            '- 이 물음에 첫 문단 첫 세 문장(첫 3줄 직답)에서 결론·방향으로 바로 답하세요. '
            '질문을 되짚는 도입부로 시작하지 않습니다.'
        )
    else:
        question_block = (
            "사용자가 질문을 적지 않고 주제만 골랐습니다. "
            f"'{topic_label}'에 대해 오늘 나에게 건네는 전체 흐름과 마음의 조언으로 자연스럽게 풀어 주세요. "
            "질문이 없어도 첫 문단 첫 세 문장은 첫 3줄 직답으로 씁니다: 고른 주제의 방향 판정을 첫 문장에 못 박고, 사주 근거 1줄·타로 근거 1줄을 붙입니다."
        )
    # v69 — 직답 개선: 올해·2027 월운 요약(유리한 달·조심할 달·기간)과 재질문 조건 1개.
    monthly_block = _monthly_block(payload.get("monthly") or {})
    _follow = payload.get("followup") or {}
    _extra = str(_follow.get("extra") or "").strip() if isinstance(_follow, dict) else ""
    followup_block = ""
    if _extra:
        followup_block = (
            "[사용자가 보탠 상황 — '내 상황에 맞춰 다시 보기' 피드백 뒤 다시 풀어 달라는 요청]\n"
            f"- 추가 정보: {_extra}\n"
            "- 직전 답이 상황에 맞지 않았다는 뜻입니다. 이번 답은 알려 주신 상황에 맞춰 다시 씁니다.\n"
            "- 보탠 상황을 첫 문장 결론과 If-Then 조건선('다만 ~ 조건이면'), 오늘 할 행동 1개에 반드시 꽂아 반영합니다.\n"
            "- 질문 되짚기·안전한 일반론·상투어를 빼고, 결론 → 근거 2개 → 날짜 → 행동 순으로 전보다 짧고 분명하게 씁니다."
        )

    # v70 — 자유 질문뿐 아니라 질문 없는 주제 버튼·프리셋까지 같은 직답·근거 기준을 적용한다.
    v70_rules = [
        "[v70 — 모든 메뉴 공통 직답·근거 규칙 (질문이 있든 없든, 모든 주제 버튼·프리셋에 똑같이 적용)]",
        "- [v70 최우선] " + V70_TAROT_EVIDENCE,
        "- " + V70_ANSWER_ORDER,
        "- " + V70_NO_FABRICATION,
        "- " + V70_REALITY_CHECK,
        "- " + V70_NO_CONTRADICTION,
        "- " + V70_FORBIDDEN,
        "- " + V70_DATE_SEMANTICS,
        "- " + V70_PLAIN_REASON,
        "- [v71] " + V71_REASON_STYLE,
        "- [v71] " + V71_GANZHI_GUARD,
        "- 첫 3줄 직답은 질문 없는 주제 버튼(프리셋 포함)에서도 똑같이 지킵니다: 첫 문단 첫 세 문장이 ① 고른 주제에 맞는 결론·방향(If-Then 조건선) "
        "② 사주 근거 1줄(위 계산값의 실제 글자·수치) ③ 타로 근거 1줄(카드 이름과 방향). '요즘 흐름이 어떨까요' 같은 두루뭉실한 도입부 없이 첫 문장에 방향을 못 박습니다.",
        "- 첫 세 문장을 넘어 모든 문단·모든 단(mirror·weather·step)의 판단과 행동에도 '오늘은 ~라서 ~하는 게 낫습니다'처럼 이유를 자연스러운 문장 안에 붙입니다. "
        "사주 설명에는 위 계산값의 실제 글자·수치를, 타로 설명에는 카드 이름·방향·그림 장면을 붙입니다.",
        "- 방위·날짜·수치·등급은 위 [오늘]·[월운]·[내 사주]에 적힌 값만 인용하고, 없는 값을 지어내지 않습니다.",
    ]
    if topic_key == "today":
        v70_rules.append(
            "- 이번 주제는 '오늘의 운세'(today)입니다. 첫 문단 첫 두세 문장은 일반 ①~③ 틀 대신 ① 오늘 점수·한 줄 판정 — 위 [오늘]의 한 줄 판정(계산값)과 등급·점수·화면 표기를 그대로 인용해 '좋은 날 / 무난한 날 / 조심할 날' 중 하나로 못 박기"
            "(계산값이 '-'이면 위 [오늘]의 일진·합충만으로 판단하고 점수·등급을 지어내지 않음) "
            "② 핵심 근거 1개 — 사주 또는 카드 이름·방향 1개만 붙이고 여기서 문단을 끊습니다. "
            "바로 다음 문단에서 ③ 돈 — 오늘 돈을 써도 되는 날인지 아껴야 하는 날인지 한 줄 판정(근거: 오늘 일진의 십성 역할·합충·하면 좋은 일·피할 일), "
            "④ 유리한 방향 — 위 [오늘]의 '오늘의 행운 — 방위'(내 용신 기준)에 적힌 값만 그대로 인용(없는 방위를 지어내지 않음), "
            "⑤ 피할 행동 1개와 오늘 바로 할 행동 1개(숫자·서류·전화·문자·계좌·일정으로 구체적으로)를 한 줄씩 나누어 담습니다. "
            "각 판정마다 '오늘은 일진 …라서 …하는 게 낫습니다'처럼 이유를 자연스러운 문장 안에 붙입니다(대괄호 태그·라벨 금지)."
        )
    if partner:
        v70_rules.append(
            "- 이번 풀이는 두 사람의 궁합입니다. 첫 문단 첫 세 문장 안에 ① 둘의 관계 한 줄 판정(계산된 점수·밴드와 두 사람의 일지·일간 관계 근거) "
            "② 가장 부딪히는 포인트 1개(계산값의 합충·기신 노출·신강약 차이) ③ 맞춰 가는 현실 행동 1개(오늘 해 볼 말 한마디·시간·돈·역할 조율) "
            "④ 조심할 말/타이밍 1개를 모두 담고, 각각에 이유를 자연스러운 문장 안에 녹여 붙입니다(대괄호 태그·라벨 금지)."
        )
    v70_rule_block = "\n".join(v70_rules) + "\n\n"

    if saju:
        yong = saju.get("yongsin") or {}
        strength = saju.get("strength") or {}
        elements = saju.get("elements") or {}
        tg = saju.get("tenGodCounts") or {}
        daewun = saju.get("daewun") or {}
        cur = daewun.get("current") or {}
        solar = birth.get("solar") or {}
        lunar = birth.get("lunar") or {}
        has_time = bool(birth.get("hasTime"))
        hour = birth.get("hour")
        time_note = f"{hour}시 무렵" if has_time and hour is not None else "태어난 시각 모름(시주 비어 있음 — 시주는 언급하지 마세요)"
        dae_note = (
            f"{cur.get('pillar')} 대운({cur.get('ages')}, {cur.get('years')}, {cur.get('gods')})"
            if cur else "표에서 찾지 못함"
        )

        # 정통 명리 네 가지 — 어려운 이름을 빼고 일상어 문장으로만 넘긴다.
        ages = [p for p in (saju.get("agePhases") or []) if not p.get("empty")]
        age_line = " · ".join(
            f"{p.get('period')}({p.get('name')}) {p.get('pillarText')} — {p.get('plain')}"
            for p in ages
        ) or ("태어난 시각을 몰라 세 기둥만 있음" if saju.get("agePhases") else "표 없음")
        job = saju.get("jobType") or {}
        job_p = job.get("primary") or {}
        job_line = (
            " · ".join(f"{p.get('name')} {p.get('share')}%" for p in (job.get("patterns") or []))
            + f" — 주로 {job_p.get('name')}: {job_p.get('summary')}. 어울리는 일: {job_p.get('jobs')}"
            if job_p else "표 없음"
        )
        season_state = saju.get("seasonState") or {}
        season_line = (
            "; ".join(
                f"{i.get('element')}{_josa_eun_neun(i.get('element'))} {i.get('plain')}({i.get('count')}글자)"
                for i in (season_state.get("items") or [])
            ) or "표 없음"
        )
        palace_line = " · ".join(
            f"{p.get('name')} {p.get('char')} — {p.get('plain')}"
            for p in (saju.get("familyPalaces") or []) if not p.get("empty")
        ) or "표 없음"

        saju_block = f"""[내 사주]
- 양력 {solar.get('year')}년 {solar.get('month')}월 {solar.get('day')}일 / 음력 {lunar.get('year')}년 {lunar.get('month')}월 {lunar.get('day')}일 / {time_note}
- 사주 여덟 글자: {saju.get('pillarsText') or '-'}
- 타고난 나(일간): {saju.get('dayMaster') or '-'} ({saju.get('dayMasterElement') or '-'}) — 이 글자로 모든 기운의 역할을 봅니다
- 다섯 기운 분포(개수·비율 %): {_element_text_with_pct(saju)}
- 기운의 역할(십성) 분포: {', '.join(f'{k} {v}' for k, v in tg.items()) or '-'}
- 기운이 센 편인지: {_strength_detail_text(strength)}
- 힘이 되는 기운: {', '.join(yong.get('yongsin') or []) or '-'} / 조심할 기운: {', '.join(yong.get('gisin') or []) or '없음'}
{_yongsin_detail_lines(saju)}
- 여덟 글자의 합화(천간합·삼합·방합·육합)와 충: {_combinations_text(saju)}
- 지금 지나는 큰 계절(대운): {dae_note}
- 어릴 때·청년·중년·말년의 결: {age_line}
- 일의 그릇: {job_line}
- 이 계절에 다섯 기운이 놓인 자리: {season_line}
- 가족 자리: {palace_line}"""
    else:
        saju_block = "[내 사주]\n- 사주 정보가 없습니다(생년월일 미입력). 카드와 오늘의 기운만으로 풀고, 없는 값을 지어내지 마세요."

    reasons = "\n".join(f"- {r}" for r in (today.get("reasons") or []))
    palaces = " / ".join(
        (str(p.get("text") or "").strip()
         if str(p.get("text") or "").startswith(str(p.get("target") or ""))
         else f"{p.get('target') or ''} {p.get('text') or ''}".strip())
        for p in (today.get("palaces") or [])
    )
    # v70 — 오늘의 운세 버튼(topic today)도 타로 모드로 들어오므로, 점수·한 줄 판정·방위·하면 좋은 일을 함께 넘긴다.
    t_score = today.get("score")
    t_score_text = f"{t_score}점" if t_score is not None else "-"
    t_verdict = _today_verdict(today)
    t_good = " · ".join(today.get("good") or []) or "-"
    t_avoid = " · ".join(today.get("avoid") or []) or "-"
    t_lucky = today.get("lucky") or {}
    _saju_yong = (saju.get("yongsin") or {}) if isinstance(saju, dict) else {}
    _saju_places = _saju_yong.get("places") or {}
    lucky_color = t_lucky.get("color") or _saju_places.get("color") or "-"
    lucky_dir = t_lucky.get("direction") or _saju_places.get("direction") or "-"
    lucky_yong = ", ".join(_saju_yong.get("yongsin") or []) or "-"
    today_block = f"""[오늘]
- 날짜: {today.get('dateText') or '-'} ({today.get('weekday') or '-'})
- 오늘의 간지: {today.get('ganji') or '-'}({today.get('ganjiKo') or '-'}) — 위 글자 {today.get('stemChar') or '-'}({today.get('stemElement') or '-'}), 아래 글자 {today.get('branchChar') or '-'}({today.get('branchElement') or '-'})
- 오늘 기운이 내게 하는 역할: 위 {today.get('stemChar') or '-'} = {today.get('stemTenGod') or '-'}, 아래 {today.get('branchChar') or '-'} = {today.get('branchTenGod') or '-'}
- 계산된 등급: {today.get('grade') or '-'} ({t_score_text}) / 화면 표기: {today.get('level') or '-'}
- 한 줄 판정(계산값): {t_verdict or '-'}
- 하면 좋은 일(계산값): {t_good} / 피할 일(계산값): {t_avoid}
- 오늘의 행운 — 색: {lucky_color} / 방위: {lucky_dir} (내 용신 {lucky_yong} 기준)
- 내 사주와 부딪히거나 손잡는 자리: {reasons or '특별히 걸리는 곳 없음'}
- 그 자리가 삶의 어디인지: {palaces or '특정 자리를 집어 건드리지는 않음'}"""

    partner_block = _partner_block(partner) if partner else ""

    if partner:
        ask_block = f"""1) mirror — 두 사람 사이의 지금 마음(카드). 카드 세 장을 하나의 이야기로 엮되, 세 문단으로 나누어 씁니다.
- 첫 문단(네 문장): 첫 문장에서 두 사람 사이의 방향을 If-Then 조건선으로 못 박고(예: '지금 흐름에선 ~쪽이 유리해요. 다만 ~ 조건이면 그때 다시 보세요'), 물음이 있으면 그 사정을 한 문장으로 짚은 뒤, 첫 카드의 그림 장면(두 사람처럼 보이는 인물의 거리·몸짓·표정·배경·소품)을 그대로 짚어 지금 두 사람 사이 마음이 어디에 있는지 풀어 줍니다.
- 둘째 문단(네 문장): 둘째 카드가 무엇을 막고 있는지, 셋째 카드가 가리키는 쪽으로 마음이 어떻게 움직이는지, 그림 속 장면을 하나 이상 짚어 세 장이 한 흐름으로 어떻게 이어지는지 쉬운 말로 풀어 줍니다.
- 셋째 문단(네 문장): 오늘 두 사람이 해 볼 말 한마디나 행동 한 가지를 다정하게 건넵니다.
번호를 붙이지 말고 이야기하듯 이어 쓰세요. 모두 열두 문장 안팎, 띄어쓰기를 뺀 글자 수로 350~450자 내외입니다. 다 쓰고 나서 문장 수와 글자 수를 세어 보고 모자라면 카드 그림의 장면과 사주 근거를 더해 그 자리에서 늘려 씁니다.
2) weather — 두 사주의 결(사주). 두 사람 사이의 그 일에 두 사주가 실제로 어떻게 작용하는지 직접 대입해, 세 문단으로 씁니다.
- 첫 문단(네 문장): 두 사람 사이의 핵심 상황을 먼저 한두 문장으로 되짚고(예: '함께 사는 날과 각자 사는 날 사이에서 마음이 흔들리는 자리'), 두 사람의 타고난 결이 그 상황에서 어떻게 드러나는지 붙여 씁니다.
- 둘째 문단(네 문장): 두 사주에서 '어디가 잘 맞물리는지'를 한 가지 골라, 그 상황의 구체적인 장면(자는 시간, 말투, 돈 쓰는 방식, 함께 있는 시간)으로 풀어 줍니다. 이어서 '어디가 조금 부딪히는지'를 한 가지 골라, 계산값의 문장(예: '일지 未子 해')을 '생활 중심이 살짝 어긋난다'처럼 일상어로 옮겨 두 사람 사이 장면으로 짚습니다.
- 셋째 문단(네 문장): 각자가 지금 지나는 큰 계절과 올해의 기운이 이 일에서 누구를 먼저 지치게 하는지, 어느 쪽이 먼저 배려하면 좋은지 짚습니다. 이어서 서로에게 힘이 되는 기운을 어디에 쓰면 좋은지, 오늘 두 사람이 맞춰 볼 한 가지로 맺습니다.
- 두 사람의 '어릴 때·청년·중년·말년의 결', '가족 자리(부모·배우자·자녀)', '일의 그릇' 가운데 그 물음에 닿는 것 하나를 골라, 둘째나 셋째 문단에 어려운 이름 없이 일상어로 한두 문장 풀어 넣습니다. 다 나열하지 않습니다.
- '근묘화실·왕상휴수·육친궁·공망·원진·귀문관' 같은 이름은 본문에 쓰지 않습니다. 느낌으로만 풀어 씁니다.
계산값은 그대로 옮기지 말고 일상어로 바꿔 씁니다. 점수는 '참고로 이만큼 가깝게 계산됐다' 정도로만 언급하고, 사람을 평가하는 잣대로 쓰지 마세요.
'일지·년지·월지·시지·대운·천간·지지' 같은 말은 쓰지 않고 '태어난 날의 자리', '생활 리듬', '지금 지나는 큰 계절', '올해의 기운'처럼 일상어로 바꿔 씁니다.
모두 열두 문장 안팎, 띄어쓰기를 뺀 글자 수로 350~450자 내외입니다. 다 쓰고 나서 문장 수와 글자 수를 세어 보고 모자라면 계산값 근거와 생활 장면을 더해 그 자리에서 늘려 씁니다.
3) step — 두 사람이 오늘 해 볼 한 걸음. 오늘 안에 확인하고 실행할 수 있는 행동 세 가지를 이야기 흐름 속에서 차례로 건넵니다. 세 문단으로 씁니다.
- 첫 문단(네 문장): 두 사람 사이의 그 일에서 오늘 하루 안에 손에 잡히는 크기가 어느 정도인지 짚으며 시작합니다. 한 번에 다 풀려고 하지 않아도 된다고 다독입니다. 이어서 첫째 행동 — 말 한마디로 고릅니다. 누구에게 어떤 말을, 오늘 언제 하면 되는지까지 손에 잡히게 적고(예: 저녁 식사 자리에서 "이번 주는 내가 장 보고 너는 좀 쉬어"라고 먼저 꺼내기), 왜 그것이 이 카드와 이 사주에서 나왔는지 쉬운 말 한 줄을 붙입니다.
- 둘째 문단(네 문장): 둘째 행동 — 함께하는 시간이나 거리로 고릅니다. 오늘 몇 시에 얼마만큼 함께 있거나 비워 줄지 구체적으로 적습니다. 이어서 셋째 행동 — 서로 채워 주는 일로 고릅니다. 상대가 지금 무엇에 지쳐 있는지 짚고, 오늘 대신 해 줄 수 있는 작은 일 하나를 적습니다.
- 셋째 문단(네 문장): 세 가지를 다 하지 않아도 괜찮다고 다독이며, 가장 먼저 할 하나를 짚어 맺습니다.
번호를 붙이지 말고 이야기하듯 이어 쓰고, '마음을 편히 가지세요'처럼 막연한 위로로 끝내지 않습니다.
모두 열두 문장 안팎, 띄어쓰기를 뺀 글자 수로 350~450자 내외입니다. 다 쓰고 나서 문장 수와 글자 수를 세어 보고 모자라면 계산값 근거와 생활 장면을 더해 그 자리에서 늘려 씁니다.

분량: 세 항목 모두 각각 열두 문장 안팎, 350~450자(띄어쓰기를 뺀 글자 수) 내외입니다. 한 단을 다 쓰고 나서 문장 수와 글자 수를 세어 보고, 모자라면 그 자리에서 카드 그림의 장면이나 계산값 근거·생활 장면을 하나 더 들어 다시 늘립니다. 같은 말을 되풀이하지 않습니다. 450자를 크게 넘기면 덜어 내어 세 문단 안에 담습니다.
[마지막 점검 — 답을 쓰기 전에 스스로 확인하세요]
- 세 항목 모두 열두 문장 안팎, 350~450자 내외인지. 모자라면 늘려 다시 썼는지.
- 한 문장이 50자를 넘으면 끊었는지.
- '일간·오행·십성·용신·기신·형충파해·역방향' 같은 어려운 말이 본문에 없는지.
- 번호(①·첫째)나 목록(-)으로 나열하지 않고, 마주 앉아 이야기하듯 자연스럽게 이어졌는지.
- 첫 문장에 방향을 못 박고, 물음이 있으면 그 사정을 한 문장으로 짚었는지, 2단 사주를 그 일에 직접 대입했는지.
- 카드 그림 한 장과 계산값 한 가지를 이야기 속에 넣었는지.
- 3단에 오늘 바로 확인·실행할 행동 세 가지가 구체적으로 들어갔는지.
- '누구에게나 하는 덕담'이 아니라 이 카드와 이 사주에서 나온 장면인지.
- 위 지침에 든 예시 문장을 그대로 옮겨 쓰지 않고, 이 두 사람의 실제 장면으로 바꿔 썼는지.
'마음이 편안해질 거예요'처럼 누구에게나 하는 말 대신, 이 카드와 이 사주에서 나온 장면을 씁니다.
문단은 네 문장 안팎마다 빈 줄로 끊어 폰 화면에서 읽기 편하게 합니다.
문단은 세 개로 나누어 각 문단이 네 문장 안팎이 되게 하고, 단 전체가 350~450자 내외가 되게 합니다. 먼저 분량을 맞추고, 그다음 문단을 나눕니다.
두 사람 중 누구도 탓하지 말고, 헤어지라거나 손절하라는 결론을 내리지 않습니다."""
    else:
        ask_block = """1) mirror — 지금 마음(타로). 카드 세 장을 현실 역할로 번역해 세 문단으로 씁니다.
- 첫 문단(네 문장 안팎): 첫 세 문장이 '첫 3줄 직답'입니다. ① 첫 문장은 질문에 맞춰 방향을 못 박고 If-Then 조건선을 붙입니다(예: '지금 흐름에선 거절 쪽이 유리해요. 다만 ~ 조건이 맞으면 그때 다시 보세요.'). ② 둘째 문장은 사주 근거 1줄(계산값의 실제 글자·수치). ③ 셋째 문장은 타로 근거 1줄(카드 이름과 방향). 질문을 "…자리에 서 계시네요"처럼 되짚으며 시작하지 않습니다. 이어지는 한두 문장에서 첫 카드를 '진짜 원인'으로 번역합니다 — 카드 그림의 장면(인물의 몸짓·표정·소품)을 한 번 짚고, 지금 그 일을 흔드는 진짜 이유를 말합니다.
- 둘째 문단(네 문장): 둘째 카드 = '놓치는 함정'(그대로 가면 놓치게 되는 것·숨은 조건·흐린 약속), 셋째 카드 = '이번 주 할 일 1가지'(이번 주 안에 실제로 할 행동 하나: 서류·숫자·전화·문자·일정)로 번역합니다. 카드를 상징 설명으로 끝내지 말고 물음에 나온 그 일의 장면으로 옮깁니다. 카드가 거꾸로 놓였으면 나쁜 뜻이 아니라 천천히 가라는 신호로 다정하게 풉니다.
- 셋째 문단(네 문장): 아부 없는 직설 — 지금 발목 잡는 습관 1개를 날카롭게 짚고, '금기 행동 1개'(절대 하지 말 것)를 콕 집습니다. 이어서 이 직답을 관통하는 사주의 실제 글자(일간·십성·합충·용신)를 일상어로 한 번 더 붙입니다. 사람의 됨됨이가 아니라 습관·행동만 짚습니다.
번호를 붙이지 말고 이야기하듯 이어 쓰세요. 모두 열두 문장 안팎, 띄어쓰기를 뺀 글자 수로 350~450자 내외입니다. 다 쓰고 나서 문장 수와 글자 수를 세어 보고 모자라면 카드 그림의 장면과 사주 근거를 더해 그 자리에서 늘려 씁니다.
2) weather — 지금 내 사주 날씨(사주). 내가 물은 그 일에 내 사주가 실제로 어떻게 작용하는지와 시기를 세 문단으로 씁니다.
- 첫 문단(네 문장): 타고난 나(일간·신강약·용신·기신)와 지금 지나는 큰 계절(대운)·오늘의 기운이 그 일에 무엇을 보태고 무엇을 빼앗는지 실제 계산값(간지·십성·수치)으로 풀어 줍니다. '기운이 좋다/흐릿하다/날카로운 기운이 머무는 때' 같은 추상어를 쓰지 않습니다. 물음에 없는 상황(가게·직장·이사 등)을 지어내지 않습니다.
- 둘째 문단(네 문장): 시기를 콕 집습니다. 위 [월운] 데이터의 '유리한 달'과 '조심할 달'을 기간 날짜까지 그대로 인용합니다(예: "2027년 3월 6일~4월 4일 '상' — ~", "2027년 1월 5일~2월 3일 '주의' — 이 기간에는 ~를 피하세요"). [월운]에 적힌 달·기간만 쓰고, 없으면 아래 [오늘]의 실제 날짜만 인용합니다. 질문이 '이번 달'처럼 기간을 물었으면 그 기간에 대한 결론을 이 문단 첫 문장에 줍니다. 큰 계절(대운)이 언제까지 이어지는지도 한 문장 넣습니다.
- 셋째 문단(네 문장): 오늘의 기운(일진·합충이 건드리는 자리)이 그 일의 어디를 누르고 어디를 돕는지 짚고, 힘이 되는 기운을 그 일 어디에 쓰면 좋은지, 오늘 그 일에서 지켜 줄 한 가지로 맺습니다. 위 '어릴 때·청년·중년·말년의 결', '일의 그릇', '이 계절에 다섯 기운이 놓인 자리', '가족 자리' 가운데 물음에 닿는 것 하나만 골라 일상어로 한두 문장 넣습니다.
- '근묘화실·왕상휴수·육친궁·공망·원진·귀문관' 같은 이름은 본문에 쓰지 않습니다. 느낌으로만 풀어 씁니다.
'일지·년지·월지·시지·대운·천간·지지' 같은 말은 쓰지 않고 '태어난 날의 자리', '집안 자리', '올해의 기운', '지금 지나는 큰 계절'처럼 일상어로 바꿔 씁니다.
모두 열두 문장 안팎, 띄어쓰기를 뺀 글자 수로 350~450자 내외입니다. 다 쓰고 나서 문장 수와 글자 수를 세어 보고 모자라면 계산값 근거와 생활 장면을 더해 그 자리에서 늘려 씁니다.
3) step — 두 거울이 건네는 한 걸음. 세 문단으로 씁니다.
- 첫 문단(네 문장): '오늘 할 행동 1개'를 가장 구체적으로 적습니다 — 무엇을, 어디서, 누구에게, 몇 시쯤, 무슨 말·숫자까지. 셋째 카드의 '이번 주 할 일 1가지'를 이 행동에 그대로 붙여 줍니다. 예시 상황을 그대로 옮겨 쓰지 말고 물음에 나온 그 일의 장면으로 씁니다.
- 둘째 문단(네 문장): '다시 보기 — ○월 ○일 이후에, ① ~ ② ~ 조건이 맞을 때 다시 보세요. 그 전에는 다시 보지 않아도 돼요.' 문구를 [월운]의 날짜로 넣습니다. 이어서 이번 주에 확인해 둘 것 1가지(서류·통장·전화·일정)를 적습니다.
- 셋째 문단(네 문장): 따뜻한 마무리 — 북돋우는 응원 한두 문장으로 닫습니다. '마음을 편히 가지세요' 같은 빈 위로 대신 이 질문과 이 사주에 붙은 구체적인 응원을 씁니다.
번호를 붙이지 말고 이야기하듯 이어 쓰고, '마음을 편히 가지세요'처럼 막연한 위로로 끝내지 않습니다.
모두 열두 문장 안팎, 띄어쓰기를 뺀 글자 수로 350~450자 내외입니다. 다 쓰고 나서 문장 수와 글자 수를 세어 보고 모자라면 계산값 근거와 생활 장면을 더해 그 자리에서 늘려 씁니다.

분량: 세 항목 모두 각각 열두 문장 안팎, 350~450자(띄어쓰기를 뺀 글자 수) 내외입니다. 한 단을 다 쓰고 나서 문장 수와 글자 수를 세어 보고, 모자라면 그 자리에서 카드 그림의 장면이나 계산값 근거·생활 장면을 하나 더 들어 다시 늘립니다. 같은 말을 되풀이하지 않습니다. 450자를 크게 넘기면 덜어 내어 세 문단 안에 담습니다.
[마지막 점검 — 답을 쓰기 전에 스스로 확인하세요]
- 세 항목 모두 열두 문장 안팎, 350~450자 내외인지. 모자라면 늘려 다시 썼는지.
- 한 문장이 50자를 넘으면 끊었는지.
- '일간·오행·십성·용신·기신·형충파해·역방향' 같은 어려운 말이 본문에 없는지.
- 번호(①·첫째)나 목록(-)으로 나열하지 않고, 마주 앉아 이야기하듯 자연스럽게 이어졌는지.
- 첫 문단 첫 세 문장이 '첫 3줄 직답'(결론 못 박기 + If-Then 조건선 + 사주 근거 1줄 + 타로 근거 1줄)인지(단, '오늘의 운세' 주제는 첫 두세 문장 = 한 줄 판정 + 핵심 근거 1개, 바로 다음 문단 = 돈·방향·피할 행동·오늘 할 행동). 질문 되짚기로 시작하지 않았는지.
- '기운이 좋다/흐릿하다', '따뜻한 차 한 잔', '거울 보며 미소', '산책' 같은 추상어·상투어가 없는지.
- [월운]의 유리한 달·조심할 달을 기간 날짜까지 인용했고, [월운]에 없는 달·날짜를 만들지 않았는지.
- 1장=진짜 원인 / 2장=놓치는 함정 / 3장=이번 주 할 일 1가지로 번역했는지.
- 아부 없는 직설(발목 잡는 습관 1개 + 금기 행동 1개)이 들어갔고, 마지막이 따뜻한 응원인지.
- '오늘 할 행동 1개'와 '○월 ○일 이후(또는 조건 충족 시) 다시 보기' 문구가 들어갔는지.
- '누구에게나 하는 덕담'이 아니라 이 카드와 이 사주에서 나온 장면인지.
- 물음에 없는 상황(가게·직장·이사·견적서·담당자 전화 등)을 지어내지 않고, 물음에 나온 그 일의 장면으로 썼는지.
- 위 지침에 든 예시 문장을 그대로 옮겨 쓰지 않고, 이 사람의 실제 장면으로 바꿔 썼는지.
'마음이 편안해질 거예요'처럼 누구에게나 하는 말 대신, 이 카드와 이 사주에서 나온 장면을 씁니다.
문단은 네 문장 안팎마다 빈 줄로 끊어 폰 화면에서 읽기 편하게 합니다.
문단은 세 개로 나누어 각 문단이 네 문장 안팎이 되게 하고, 단 전체가 350~450자 내외가 되게 합니다. 먼저 분량을 맞추고, 그다음 문단을 나눕니다."""

    newyear_block = _newyear_block(ny_raw) if is_newyear else ""
    today_or_year_block = newyear_block or today_block
    if is_newyear:
        ask_block = NEWYEAR_ASK_BLOCK
    sec_titles = NEWYEAR_SECTION_TITLES if is_newyear else {
        "mirror": "마음의 거울 — 카드가 비추는 지금",
        "weather": "현실의 날씨 — 사주가 보여 주는 배경",
        "step": "두 거울이 건네는 한 걸음",
    }
    headline_hint = ("2027년을 한 줄로 (30자 안팎, 어려운 말 없이)" if is_newyear
                     else "오늘의 카드와 사주를 한 줄로 (30자 안팎, 어려운 말 없이)")

    # 요청한 단만 쓰는 병렬 호출인지 — 분량·형식 지시를 그에 맞춰 줄인다.
    wanted = [s for s in _TAROT_STAGES if stages is None or s in stages] or list(_TAROT_STAGES)
    split = len(wanted) < len(_TAROT_STAGES)
    if split:
        block_parts = _ask_block_parts(ask_block)
        ask_block = "\n".join(block_parts[s] for s in wanted if s in block_parts) + "\n" + _split_rules(wanted, sec_titles)
        intro_line = (
            "아래는 사용자가 방금 뽑은 타로 카드, 물음(또는 주제), 그리고 만세력으로 계산한 사주입니다. "
            f"이번에는 그중 {', '.join(wanted)} 단만 씁니다. 계산을 다시 하지 말고 주어진 값만 인용하십시오."
        )
        volume_block = (
            "[가장 중요한 분량 — 이 답은 짧으면 다시 씁니다]\n"
            f"- 이번에 쓰는 {len(wanted)}단({', '.join(wanted)})의 body는 각각 띄어쓰기를 뺀 350~450자 내외입니다.\n"
            "- 단마다 문단을 4문장 안팎씩 끊어 세 문단으로 씁니다. 이 분량에 맞추지 못한 답은 보내지 말고, 그 자리에서 장면과 근거를 더하거나 덜어 다시 씁니다."
        )
        final_block = (
            "[마지막 분량 확인 — 쓰기 전에 꼭 지킵니다]\n"
            f"sections에는 이번에 요청한 단({', '.join(wanted)})만 넣습니다. 다른 단은 넣지 않습니다.\n"
            "각 body는 열두 문장 안팎, 띄어쓰기를 뺀 글자 수로 350~450자 내외입니다. 320자에 못 미치면 그 답은 다시 써야 합니다.\n"
            "다 쓴 뒤 문장 수와 글자 수를 세어 보고, 모자란 body는 카드 그림의 장면과 계산값 근거를 더해 그 자리에서 다시 늘립니다."
        )
    else:
        intro_line = (
            "아래는 사용자가 방금 뽑은 타로 카드, 물음(또는 주제), 그리고 만세력으로 계산한 사주입니다. "
            "이 셋을 한 편으로 엮어 세 단으로 풀어 주세요. 계산을 다시 하지 말고 주어진 값만 인용하십시오."
        )
        volume_block = (
            "[가장 중요한 분량 — 이 답은 짧으면 다시 씁니다]\n"
            "- 세 단(mirror·weather·step)의 body는 각각 띄어쓰기를 뺀 350~450자 내외, 세 단 합계 1,050~1,350자 내외입니다.\n"
            "- 단마다 문단을 4문장 안팎씩 끊어 세 문단으로 씁니다. 이 분량에 맞추지 못한 답은 보내지 말고, 그 자리에서 장면과 근거를 더하거나 덜어 다시 씁니다."
        )
        final_block = (
            "[마지막 분량 확인 — 쓰기 전에 꼭 지킵니다]\n"
            "이번에는 세 단을 한 번에 받아 가지만, 단마다 따로 쓴다고 생각하고 각각을 충분히 채웁니다.\n"
            "sections의 세 body는 각각 열두 문장 안팎, 띄어쓰기를 뺀 글자 수로 350~450자 내외입니다. 한 단이라도 320자에 못 미치면 그 답은 다시 써야 합니다.\n"
            "mirror를 다 쓴 뒤 지친 나머지 weather나 step을 줄이지 마세요. 특히 step은 가장 짧아지기 쉬우니, step을 다 쓴 뒤 문장 수와 글자 수를 다시 세어 350자를 넘겼는지 확인합니다. 세 단 모두 같은 깊이와 분량으로 씁니다.\n"
            "세 body를 다 쓴 뒤 문장 수와 글자 수를 세어 보고, 모자란 body는 카드 그림의 장면과 계산값 근거를 더해 그 자리에서 다시 늘립니다.\n"
            "분량을 넘겨 길게 쓰지 말고, 세 문단 안에 읽는 분이 마주 앉아 이야기를 충분히 들었다고 느낄 만큼 장면과 근거를 알차게 담습니다."
        )

    rows = ",\n".join(
        '{{"key":"{k}","title":"{t}","paras":["첫째 문단","둘째 문단","셋째 문단"]}}'.format(
            k=k, t=sec_titles[k])
        for k in wanted
    )
    head_row = ('{"headline":"' + headline_hint + '",\n') if "mirror" in wanted else ""
    json_tmpl = head_row + '"sections":[' + rows + "]}"

    return f"""{intro_line}

{volume_block}

[물음과 주제]
- 주제: {topic_label} ({mode_label})
- {question_block}
{topic_guide_block}
{followup_block}
{v70_rule_block}
[뽑힌 카드]
{card_text}

{saju_block}

{today_or_year_block}
{monthly_block}
{partner_block}
[써 주실 것]
{ask_block}

{final_block}

형식은 반드시 아래 JSON 하나만 출력하세요. 다른 말, 인사말, 코드블록 표시를 붙이지 마세요.
body 대신 paras에 문단을 나누어 넣습니다. 각 단의 paras는 정확히 세 개이고, 문단 하나가 4문장 안팎(140~180자)입니다. 짧은 문단으로 채우지 말고, 단 전체가 띄어쓰기를 뺀 350~450자 내외가 되게 합니다.
{json_tmpl}
"""


# 마지막 Gemini 응답의 사용량·종료 이유 — 분량이 모자랄 때 원인을 보기 위한 진단값.
_LAST_META: dict = {}


def http_json(url: str, body: dict, headers: dict, timeout: float = None) -> dict:
    data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=timeout or GEMINI_TIMEOUT) as res:
        return json.loads(res.read().decode("utf-8"))


def _gemini_body(prompt: str, thinking: bool, system: str = SYSTEM_PROMPT,
                 temperature: float = 0.68, model: str = GEMINI_MODEL) -> dict:
    config = {
        "temperature": temperature,
        "maxOutputTokens": MAX_OUTPUT_TOKENS,
        "responseMimeType": "application/json",
    }
    if thinking:
        if model.startswith("gemini-2.5"):
            # Gemini 2.5 Flash 계열: thinkingLevel은 없는 값이라 400이 난다.
            # 대신 생각 예산을 0으로 두어, 동적 생각에 15~25초를 쓰지 않고 곧바로 답하게 한다.
            config["thinkingConfig"] = {"thinkingBudget": 0}
        elif model.startswith("gemini-3"):
            # Gemini 3 계열은 GEMINI_MODEL을 직접 그 계열로 바꿨을 때만 생각을 짧게 한다.
            config["thinkingConfig"] = {"thinkingLevel": "low"}
    return {
        "systemInstruction": {"parts": [{"text": system}]},
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": config,
    }


def gemini_keys() -> list[str]:
    """무료 Gemini 키를 환경변수에서 모은다. 중복은 한 번만.

    GEMINI_API_KEY / GEMINI_API_KEY_2 / GEMINI_API_KEY_3 … 와
    쉼표로 묶은 GEMINI_API_KEYS 를 모두 받는다.
    """
    keys: list[str] = []
    for name in (
        "GEMINI_API_KEY",
        "GEMINI_API_KEY_2",
        "GEMINI_API_KEY_3",
        "GEMINI_API_KEY_4",
        "GEMINI_API_KEY_5",
    ):
        value = (os.environ.get(name) or "").strip()
        if value and value not in keys:
            keys.append(value)
    for value in re.split(r"[,;\s]+", os.environ.get("GEMINI_API_KEYS") or ""):
        value = value.strip()
        if value and value not in keys:
            keys.append(value)
    return keys


class GeminiError(RuntimeError):
    """모든 모델·키를 시도했는데 답을 받지 못했을 때. 시도 기록을 함께 들고 다닌다."""

    def __init__(self, tried: list[str], last_error: Exception | None):
        self.tried = tried
        self.last_error = last_error
        shown = tried[:4] + (["…"] + tried[-3:] if len(tried) > 7 else tried[4:])
        super().__init__(f"Gemini 호출 실패({len(tried)}회: {', '.join(shown)}): {last_error}")

    @property
    def quota(self) -> bool:
        """한도(429)로 끝났는지 — 화면에 '무료 작성량이 찼다'고 알릴 때 쓴다.

        모델을 못 찾은 404는 한도와 상관없으니 함께 무시한다.
        """
        codes = []
        for entry in self.tried:
            found = re.search(r"/(?:retry)?(\d{3})", entry)
            if found:
                codes.append(found.group(1))
        return bool(codes) and "429" in codes and all(c in ("429", "404") for c in codes)


def _retry_delay(exc: Exception) -> float | None:
    """429 응답이 알려 주는 '몇 초 뒤에 다시'(retryDelay)를 읽는다."""
    try:
        body = exc.read().decode("utf-8", "ignore")  # type: ignore[attr-defined]
    except Exception:  # noqa: BLE001
        body = ""
    if not body:
        return None
    for pattern in (r'"retryDelay"\s*:\s*"(\d+(?:\.\d+)?)s"', r"retry in ([\d.]+)\s*s"):
        found = re.search(pattern, body, re.I)
        if found:
            try:
                return float(found.group(1))
            except ValueError:
                return None
    return None


def call_gemini(prompt: str, deadline: float, system: str = SYSTEM_PROMPT,
                keys: list[str] | None = None,
                temperature: float = 0.68) -> tuple[str, str, int]:
    """Gemini 호출. 한도(429)·권한(403)이면 다음 키로, 모델이 없으면(404) 다음 모델로 넘어간다.

    한도 응답이 '몇 초 뒤에 다시'라고 알려 주면(분당 한도) 그만큼 쉬었다가 그 키로 한 번만 다시 부른다.
    반환: (응답 텍스트, 쓴 모델, 쓴 키 번호 1부터)
    """
    keys = list(keys) if keys else gemini_keys()
    if not keys:
        raise RuntimeError("Gemini 키가 설정되어 있지 않습니다")
    models = [GEMINI_MODEL] + [m for m in GEMINI_FALLBACK_MODELS if m != GEMINI_MODEL]
    tried: list[str] = []
    last_error: Exception | None = None

    def once(url: str, headers: dict, thinking: bool, model: str) -> str:
        remaining = max(5.0, deadline - time.monotonic())
        data = http_json(
            url,
            _gemini_body(prompt, thinking, system, temperature, model),
            headers,
            timeout=min(GEMINI_TIMEOUT, remaining),
        )
        _LAST_META.clear()
        _LAST_META["usage"] = data.get("usageMetadata") or {}
        _LAST_META["finish"] = (data.get("candidates") or [{}])[0].get("finishReason")
        return data["candidates"][0]["content"]["parts"][0]["text"]

    for model in models:
        url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"{model}:generateContent"
        )
        next_model = False
        for key_index, key in enumerate(keys, start=1):
            if deadline - time.monotonic() < 6:
                next_model = True
                break
            headers = {"Content-Type": "application/json", "x-goog-api-key": key}
            quick_retry = True
            # thinkingConfig: 2.5 계열은 thinkingBudget 0, 3 계열은 thinkingLevel "low"를 보낸다.
            # 혹시라도 파라미터 문제(400)가 오면 thinkingConfig를 빼고 같은 키로 한 번 더 시도한다.
            for thinking in (True, False):
                if deadline - time.monotonic() < 5:
                    break
                try:
                    return once(url, headers, thinking, model), model, key_index
                except urllib.error.HTTPError as exc:
                    last_error = exc
                    tried.append(f"{model}/key{key_index}/{exc.code}")
                    if exc.code == 400 and thinking:
                        continue          # 파라미터 문제 — thinkingConfig를 빼고 같은 키로 재시도
                    if exc.code == 429:
                        # 분당 한도처럼 곷 알려 주면 그만큼 쉬었다가 한 번만 다시 부른다.
                        delay = _retry_delay(exc)
                        if delay is not None:
                            tried[-1] = f"{model}/key{key_index}/429+{delay:g}s"
                        if (delay is not None and 0 < delay <= 5 and quick_retry
                                and deadline - time.monotonic() > delay + 8):
                            quick_retry = False
                            time.sleep(delay)
                            try:
                                return once(url, headers, thinking, model), model, key_index
                            except urllib.error.HTTPError as exc2:
                                last_error = exc2
                                tried.append(f"{model}/key{key_index}/retry{exc2.code}")
                            except Exception as exc2:  # noqa: BLE001
                                last_error = exc2
                                tried.append(f"{model}/key{key_index}/retry{type(exc2).__name__}")
                        break             # 키 한도 — 다음 키로
                    if exc.code == 403:
                        break             # 키 권한 — 다음 키로
                    if exc.code in (400, 404):
                        next_model = True  # 모델이 없거나 요청이 맞지 않음 — 다음 모델로
                        break
                    if exc.code in (500, 502, 503, 504):
                        break             # 서버 문제 — 다음 키/모델로
                    raise
                except Exception as exc:  # noqa: BLE001 - 타임아웃 등
                    last_error = exc
                    tried.append(f"{model}/key{key_index}/{type(exc).__name__}")
                    break
            if next_model:
                break

    raise GeminiError(tried, last_error)


def call_openai(prompt: str, deadline: float, system: str = SYSTEM_PROMPT) -> tuple[str, str]:
    key = os.environ["OPENAI_API_KEY"]
    url = "https://api.openai.com/v1/chat/completions"
    body = {
        "model": OPENAI_MODEL,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.68,
        "max_tokens": MAX_OUTPUT_TOKENS,
        "response_format": {"type": "json_object"},
    }
    timeout = max(8.0, min(45.0, deadline - time.monotonic()))
    data = http_json(url, body, {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {key}",
    }, timeout=timeout)
    return data["choices"][0]["message"]["content"], OPENAI_MODEL


def extract_json(text: str) -> dict:
    text = text.strip()
    if text.startswith("```"):
        text = text.split("```")[1]
        if text.startswith("json"):
            text = text[4:]
    start = text.find("{")
    end = text.rfind("}")
    if start >= 0 and end > start:
        text = text[start:end + 1]
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    # 문자열 안에 줄바꿈 같은 제어문자가 섞여 오면 strict=False로 다시 읽는다.
    try:
        return json.loads(text, strict=False)
    except json.JSONDecodeError:
        return json.loads(_repair_json(text), strict=False)


def _repair_json(text: str) -> str:
    """maxOutputTokens에 걸려 잘린 JSON을 마지막으로 완결된 항목까지 살린다."""
    # 문자열 안쪽이 아닌 마지막 쉼표 위치를 찾아 잘라 본다.
    depth = 0
    in_str = False
    escaped = False
    cut = -1
    for i, ch in enumerate(text):
        if escaped:
            escaped = False
            continue
        if ch == "\\":
            escaped = True
            continue
        if ch == '"':
            in_str = not in_str
            continue
        if in_str:
            continue
        if ch in "{[":
            depth += 1
        elif ch in "}]":
            depth -= 1
        elif ch == "," and depth >= 1:
            cut = i
    if cut < 0:
        return text
    head = text[:cut]
    # 열려 있는 괄호를 문자열 밖 기준으로 세어 닫는다.
    stack = []
    in_str = False
    escaped = False
    for ch in head:
        if escaped:
            escaped = False
            continue
        if ch == "\\":
            escaped = True
            continue
        if ch == '"':
            in_str = not in_str
            continue
        if in_str:
            continue
        if ch in "{[":
            stack.append(ch)
        elif ch in "}]":
            if stack:
                stack.pop()
    closers = "".join("}" if c == "{" else "]" for c in reversed(stack))
    return head + closers


def _clean_text(text: str) -> str:
    """모델이 붙인 마크다운 강조(**, __)를 걷어 낸다 — 화면에는 plain text로 그린다."""
    t = str(text or "").strip()
    t = re.sub(r"\*\*(.+?)\*\*", r"\1", t, flags=re.S)
    t = re.sub(r"__(.+?)__", r"\1", t, flags=re.S)
    t = t.replace("**", "").replace("__", "")
    return t.strip()


# ---------------------------------------------------------------------------
# v71 — 다듬기 후처리: '[왜 그런지: …]' 대괄호 태그 걷어 내기 · 날짜·간지 경계 오기 보정
# ---------------------------------------------------------------------------
_REASON_TAG_BRACKET_RE = re.compile(r"[\[［]\s*왜\s*그런지\s*[:：]?\s*(.*?)\s*[\]］]", re.S)
_REASON_TAG_LABEL_RE = re.compile(r"(?<![가-힣])왜\s*그런지\s*[:：]\s*")


def _strip_reason_tags(text: str) -> str:
    """모델이 '[왜 그런지: …]' 대괄호 태그나 '왜 그런지:' 라벨을 출력해도 괄호·라벨만 걷어 낸다.

    이유 자체는 지우지 않고 자연스러운 문장으로 남긴다. 예:
      "… 거절하는 쪽이 유리해요. [왜 그런지: 丁卯일진이 … 때문이에요.] 뽑힌 카드…"
        → "… 거절하는 쪽이 유리해요. 丁卯일진이 … 때문이에요. 뽑힌 카드…"
    '[오늘]'·'[월운]' 같은 일반 대괄호와 본문은 건드리지 않는다.
    """
    t = str(text or "")
    if not t:
        return t

    out: list[str] = []
    pos = 0
    for m in _REASON_TAG_BRACKET_RE.finditer(t):
        start, end = m.span()
        if start < pos:
            continue
        inner = (m.group(1) or "").strip()
        prev_text = t[pos:start]
        out.append(prev_text)
        # 바로 앞 문장에 이미 같은 조각이 있으면(예: "辛乙 충 구조라서 [왜 그런지: 辛乙 충],")
        # 같은 말을 한 번 더 붙이지 않고 괄호만 걷어 낸다.
        if inner and len(inner) <= 12 and inner in prev_text[-24:]:
            inner = ""
        if inner:
            prev_char = out[-1][-1] if out[-1] else ""
            sep_added = False
            if prev_char and (not prev_char.isspace()) and prev_char not in "([{‘“\"'":
                out.append(" ")
                sep_added = True
            # 문장으로 끝나는 이유(…때문입니다·…때문이에요)인데 마침표가 괄호 밖에 없으면 마침표를 붙인다.
            next_char = t[end:end + 1]
            next_non = t[end:end + 4].lstrip()[:1]
            sentence_like = bool(re.search(r"(?:다|요|까|죠|네)$", inner))
            prev_stripped = prev_text.rstrip()
            prev_ends_sentence = bool(prev_stripped) and prev_stripped[-1] in "다요까죠네"
            if sentence_like and inner[-1] not in ".!?…" and next_non not in ".!?…":
                inner = inner + "."
            elif (not sentence_like) and prev_ends_sentence and inner[-1] not in ".!?…":
                # 앞 문장이 이미 끝난 자리에 짧은 이유 조각이 붙은 경우: 앞 문장에 마침표를 찍고 잇는다.
                if sep_added:
                    out[-1] = ". "
                else:
                    out[-1] = prev_text.rstrip() + ". "
            out.append(inner)
            if next_char and (not next_char.isspace()) and next_char not in ".!?…)]}」』\"'”’":
                if inner[-1] not in ".!?…,)]}":
                    out.append(" ")
        pos = end
    out.append(t[pos:])
    t = "".join(out)

    # 대괄호 없이 '왜 그런지:' 라벨만 붙인 경우 — 라벨만 지운다.
    t = _REASON_TAG_LABEL_RE.sub("", t)
    # 태그를 걷어 낸 자리에 생긴 겹공백을 다듬는다(줄바꿈은 그대로 둔다).
    t = re.sub(r"[ \t]{2,}", " ", t)
    t = re.sub(r"[ \t]+([,.;:!?])", r"\1", t)
    t = re.sub(r"[ \t]+\n", "\n", t)
    return t.strip()


# v71 — 해·달 간지표(2026~2027, 월운의 절기 구간 기준). 해 간지는 달력 해 기준으로 쓴다(2027년 = 丁未년).
_V71_YEAR_PILLARS = {2026: "丙午", 2027: "丁未"}
_V71_MONTH_PILLARS = {
    2026: {1: "己丑", 2: "庚寅", 3: "辛卯", 4: "壬辰", 5: "癸巳", 6: "甲午",
           7: "乙未", 8: "丙申", 9: "丁酉", 10: "戊戌", 11: "己亥", 12: "庚子"},
    2027: {1: "辛丑", 2: "壬寅", 3: "癸卯", 4: "甲辰", 5: "乙巳", 6: "丙午",
           7: "丁未", 8: "戊申", 9: "己酉", 10: "庚戌", 11: "辛亥", 12: "壬子"},
}
_V71_GANZHI_PAT = r"[甲乙丙丁戊己庚辛壬癸][子丑寅卯辰巳午未申酉戌亥]"
_V71_BOUNDARY_TAIL = r"\s*(?:이후에|이후로|이후|뒤에|뒤|이?\s*지나간\s*뒤|이?\s*지난\s*뒤)"


def _v71_boundary_tail(tail: str) -> str:
    tail = (tail or "").strip()
    if tail.endswith("로"):
        return "이후로"
    if tail.endswith("에"):
        return "이후에"
    return "이후"


def _apply_to_sentences(text: str, fn) -> str:
    """줄바꿈·문장부호로 나눈 문장 조각에만 fn을 적용하고 구분자는 그대로 둔다."""
    parts = re.split(r"(\n+|(?<=[.!?…])\s+)", text)
    for i in range(0, len(parts), 2):
        if parts[i]:
            parts[i] = fn(parts[i])
    return "".join(parts)


def _fix_v71_glitches(text: str, payload: dict | None = None) -> str:
    """v71 — 실측에서 나온 날짜·간지 경계 오기만 보수적으로 바로잡는다(정상 문장 비훼손).

      1) 시작일(2027-01-05)을 '이후/뒤'로 쓴 경계 오독 → 끝일(2027-02-03) '이후'로.
         (2027년 1월 5일~2월 3일은 辛丑월 조심할 달의 기간이고, 1월 5일은 그 기간의 시작일)
      2) 해·달 간지 오기: '2026년 丁未년' → 丙午년, '2027년 1월 … 己丑' → 辛丑, '2026년 12월 … 壬子' → 庚子
      3) 오늘 일진을 해·달 간지 자리에 쓴 경우: '丁卯년 丁卯월' → '丁卯', '일진인 丁卯년' → '일진인 丁卯'
      4) payload가 있으면: 오늘(2026년)을 말하는 자리에 2027년 간지 '丁未년'을 쓴 문장만 丙午년으로.
    숫자(해)로 못 박히지 않은 간지나 일반 문장은 건드리지 않는다.
    """
    t = str(text or "")
    if not t:
        return t

    # 1) 2027년 1월 5일(辛丑월 시작일) 뒤의 '이후/뒤' → 기간이 끝나는 2027년 2월 3일 이후
    t = re.sub(
        r"2027년\s*1월\s*5일(?P<tail>" + _V71_BOUNDARY_TAIL + r")",
        lambda m: "2027년 2월 3일 " + _v71_boundary_tail(m.group("tail")),
        t,
    )
    t = re.sub(
        r"(?P<head>2027[-./]0?1[-./]0?5)(?P<tail>" + _V71_BOUNDARY_TAIL + r")",
        lambda m: "2027-02-03 " + _v71_boundary_tail(m.group("tail")),
        t,
    )

    # 2) 해 숫자로 못 박힌 자리에 다른 해 간지가 온 경우만 고친다.
    t = re.sub(
        r"(?P<head>2026년(?:은|는|도|의|에는|에도|부터|을|를|이|가)?\s*(?:[\(（]\s*)?(?:세운\s*|해\s*)?)丁未",
        lambda m: m.group("head") + "丙午", t,
    )
    t = re.sub(
        r"(?P<head>2027년(?:은|는|도|의|에는|에도|부터|을|를|이|가)?\s*(?:[\(（]\s*)?(?:세운\s*|해\s*)?)丙午",
        lambda m: m.group("head") + "丁未", t,
    )

    # 2-b) 해·달 표기 바로 뒤에 붙은 간지가 그 달의 월건이 아닌 경우 (예: '2027년 1월(己丑)' → 辛丑)
    def _month_adj(m):
        year, month = int(m.group("y")), int(m.group("mo"))
        want = (_V71_MONTH_PILLARS.get(year) or {}).get(month)
        if not want or m.group("gz") == want:
            return m.group(0)
        return m.group("head") + want

    t = re.sub(
        r"(?P<head>(?P<y>20\d{2})년\s*(?P<mo>1[0-2]|0?[1-9])월\s*(?:[\(（]\s*|은\s*|는\s*|에는\s*|에\s*)?)"
        r"(?P<gz>" + _V71_GANZHI_PAT + r")(?=월|[\)）]|의|은|는|이|가|으로|로|\s|$|[,.·])",
        _month_adj, t,
    )
    # 기간 문구가 사이에 낀 경우: '2027년 1월 5일부터 2월 3일까지의 기간은 己丑' → 辛丑
    for _y, _mo, _wrong, _right in ((2027, 1, "己丑", "辛丑"), (2026, 12, "壬子", "庚子")):
        _pat = re.compile(
            rf"{_y}년\s*{_mo}월(?!\s*(?:은|는|에는|에)?\s*[\(（]?\s*{_right})[^\n.!?]{{0,30}}?{_wrong}"
        )
        t = _pat.sub(lambda m, right=_right, wrong=_wrong: m.group(0)[:-len(wrong)] + right, t)

    # 3) 같은 간지를 해·달로 두 번 적은 경우('丁卯년 丁卯월') — 일진을 잘못 부른 것 → 하나로
    t = re.sub(
        r"(?<![가-힣])(?P<gz>" + _V71_GANZHI_PAT + r")년\s*(?P=gz)월",
        lambda m: m.group("gz"), t,
    )
    # '일진인 丁卯년'·'일진인 丁卯월'처럼 일진을 해·달 자리에 쓴 경우
    t = re.sub(
        r"(?P<head>일진(?:인|은|는|이|을)?\s*)(?P<gz>" + _V71_GANZHI_PAT + r")(?:년|월)",
        lambda m: m.group("head") + m.group("gz"), t,
    )

    # 1-b) '2027년'이 같은 문장에 있는데 해를 줄여 '1월 5일 이후'라고만 쓴 경우도 고친다.
    def _fix_short_boundary(sent: str) -> str:
        if "2027" not in sent:
            return sent
        return re.sub(
            r"(?<!2027년\s)1월\s*5일(?P<tail>" + _V71_BOUNDARY_TAIL + r")",
            lambda m: "2월 3일 " + _v71_boundary_tail(m.group("tail")), sent,
        )

    t = _apply_to_sentences(t, _fix_short_boundary)

    # 4) payload의 오늘 해가 2026년이면, 오늘을 말하는 문장에 2027년 간지 '丁未년'이 온 경우만 고친다.
    if isinstance(payload, dict):
        today = payload.get("today") or {}
        m = re.match(r"\s*(\d{4})년", str(today.get("dateText") or ""))
        today_year = int(m.group(1)) if m else None
        if today_year is None and isinstance(payload.get("readingYear"), int):
            today_year = payload.get("readingYear")
        if today_year == 2026:
            _exclude = ("2027", "내년", "정미", "다음 해", "신년", "다가오", "태어", "출생", "년주", "년지", "생년", "년생")

            def _fix_this_year(sent: str) -> str:
                if "丁未년" not in sent or any(x in sent for x in _exclude):
                    return sent
                return sent.replace("丁未년", "丙午년")

            t = _apply_to_sentences(t, _fix_this_year)
    return t


def normalize(data: dict, keys: list | None = None, payload: dict | None = None) -> tuple[list[dict], list[dict]]:
    sections = data.get("sections") or []
    if isinstance(sections, dict):
        sections = [sections]
    by_key = {s.get("key"): s for s in sections if isinstance(s, dict)}
    ordered = []
    for key, title in (keys or SECTION_KEYS):
        item = by_key.get(key)
        body = (item or {}).get("body") if item else None
        if not body:
            continue
        # v70 — 단 제목은 모델이 반환한 JSON title을 쓰지 않고 서버 상수 고정 제목(keys의 title)으로 강제한다.
        # 모델이 '두 거울이 건ネ는 한 걸음'처럼 한 글자 오타를 섞어도 화면에 나오지 않는다.
        # v71 — '[왜 그런지: …]' 태그를 걷어 내고, 날짜·간지 경계 오기를 보수적으로 고친다.
        cleaned = _strip_reason_tags(_fix_typos(_clean_text(body)))
        section = {"key": key, "title": _clean_text(title),
                   "body": _fix_v71_glitches(cleaned, payload)}
        summary = _strip_reason_tags(_clean_text(item.get("summary") or "")) if item else ""
        if summary:
            section["summary"] = summary[:120]
        ordered.append(section)

    months_raw = data.get("months") or []
    months = []
    if isinstance(months_raw, list):
        for item in months_raw:
            if not isinstance(item, dict):
                continue
            try:
                month = int(str(item.get("month")).strip().rstrip("월"))
            except (TypeError, ValueError):
                continue
            if not 1 <= month <= 12:
                continue
            months.append({
                "month": month,
                "grade": str(item.get("grade") or "").strip(),
                "summary": str(item.get("summary") or "").strip(),
                "advice": str(item.get("advice") or item.get("body") or "").strip(),
            })
    months.sort(key=lambda m: m["month"])
    return ordered, months


# 명리 용어 뒤에 붙어도 되는 조사·어미. (긴 것부터 — 용어 뒤의 조사까지 함께 집어 낸다)
# 이 목록에 없는 한글이 바로 이어지면 그 낱말의 일부로 본다 — '년지기'·'대운동'을 살린다.
_TAIL_PARTICLES = (
    "이에요", "예요", "입니다", "이지만", "이라는", "이라고", "이랑", "이야",
    "이며", "이고", "인데", "이라", "라는", "라고", "라면", "라도",
    "에서는", "에서도", "에게는", "에게서", "으로서", "으로써", "으로는",
    "에서", "에게", "으로", "부터", "까지", "보다", "처럼", "께서",
    "은", "는", "이", "가", "을", "를", "의", "에", "로", "와", "과", "도", "만", "랑", "야", "여",
)
_TAIL_OK = "|".join(_TAIL_PARTICLES)

# 끝소리와 상관없이 그대로 붙는 조사·어미 - 받침에 맞춰 고쳐 쓰지 않는다.
_INVARIANT_TAILS = (
    "이며", "이고", "이지만", "이라는", "이라고", "이라", "인데", "입니다",
    "에서", "에게", "부터", "까지", "보다", "처럼", "께서",
)
# 받침에 따라 짝이 되는 조사 - 앞이 받침 있을 때, 뒤가 받침 없을 때.
_PARTICLE_PAIRS = (
    ("이에요", "예요"), ("이랑", "랑"), ("이야", "야"), ("으로", "로"),
    ("이", "가"), ("은", "는"), ("을", "를"), ("과", "와"),
)

# (찾을 말, 바꿀 말, 그 뒤에 이 말이 오면 용어가 아닌 것) — 예: '일지라도'·'일지도'·'편인가'
TAROT_WORD_SWAP = [
    (r"일지의? 자리", "태어난 날의 자리", ""),
    (r"년지의? 자리", "집안 자리", ""),
    (r"월지의? 자리", "일과 사회의 자리", ""),
    (r"시지의? 자리", "앞날의 자리", ""),
    (r"일지", "태어난 날의 자리", "도|라"),
    (r"년지", "집안 자리", "기"),
    (r"월지", "일과 사회의 자리", ""),
    (r"시지", "앞날의 자리", ""),
    (r"대운", "큰 계절", ""),
    (r"천간", "위 글자", ""),
    (r"십성", "기운의 역할", ""),
    (r"용신", "힘이 되는 기운", ""),
    (r"기신", "조심할 기운", ""),
    (r"형충파해|형충", "부딪히는 자리", ""),
    (r"역방향으로", "거꾸로", ""),
    (r"역방향이", "거꾸로 놓인 것이", ""),
    (r"역방향은", "거꾸로 놓인 것은", ""),
    (r"역방향", "거꾸로 놓인", ""),
    (r"십이신살|12신살", "인연의 표시", ""),
    (r"신살", "인연의 표시", ""),
    (r"비견", "나와 같은 기운", ""),
    (r"겁재", "겨루는 기운", ""),
    (r"식신", "먹을 복과 여유의 기운", ""),
    (r"상관", "말과 재주가 밖으로 나가는 기운", "없|이 ?없|은 ?없|는 ?없|이 ?있|이었|였"),
    (r"편재", "돌아다니는 돈의 기운", ""),
    (r"정재", "고정된 재물의 기운", ""),
    (r"편관", "나를 누르는 기운", ""),
    (r"정관", "나를 바르게 잡아 주는 기운", ""),
    (r"편인", "기발하게 트이는 기운", "가"),
    (r"정인", "나를 받쳐 주는 기운", "물|가"),
    # 2026-12 정통 명리 확장 — 근묘화실·왕상휴수·육친궁·확장 신살
    (r"근묘화실", "네 기둥의 때", ""),
    (r"왕상휴수사|왕상휴수", "계절 속 기운의 세기", ""),
    (r"육친궁", "가족 자리", ""),
    (r"공망살|공망", "비어 있는 자리", ""),
    (r"원진살|원진", "어긋나기 쉬운 짝", ""),
    (r"귀문관살|귀문관|귀문", "예민한 직관", ""),
    (r"겁살", "지키는 자리", ""),
    (r"재살", "다스리는 자리", ""),
    (r"천살", "손을 내미는 자리", ""),
    (r"지살", "옮겨 다니는 자리", ""),
    (r"년살", "사람을 끄는 자리", ""),
    (r"월살", "때를 기다리는 자리", ""),
    (r"망신살", "말조심의 자리", ""),
    (r"반안살", "옮겨 가는 자리", ""),
    (r"역마살", "움직이는 자리", ""),
    (r"육해살", "나눠 두는 자리", ""),
    (r"화개살", "깊이 파고드는 자리", ""),
    (r"장성살", "사람을 이끄는 자리", ""),
]

_SWAP_PATTERNS: list[tuple[re.Pattern, str]] | None = None


def _swap_patterns() -> list[tuple[re.Pattern, str]]:
    """치환 규칙을 낱말 경계 조건과 함께 한 번만 컴파일한다.

    - 앞: 한글 음절이 바로 붙어 있으면 용어가 아니다.('메시지'·'마시지'·'하시지요')
    - 뒤: 낱말이 끝나거나, 조사·어미가 붙거나, 한글이 아닌 글자가 올 때만 용어로 본다.
      ('년지기'·'대운동'처럼 다른 낱말의 첫 글자로 이어지면 건드리지 않는다)
    - 규칙마다 지정한 말이 뒤에 오면 용어가 아니다.('일지라도'·'일지도 모른다'·'편인가요')
    조사는 함께 집어 내 치환한 낱말 끝소리에 맞춰 고쳐 쓴다.('정재는' → '기운은', '편재가' → '기운이')
    """
    global _SWAP_PATTERNS
    if _SWAP_PATTERNS is not None:
        return _SWAP_PATTERNS
    built: list[tuple[re.Pattern, str]] = []
    for term, rep, block in TAROT_WORD_SWAP:
        guard = f"(?!(?:{block}))" if block else ""
        pat = re.compile(rf"(?<![가-힣])(?:{term}){guard}({_TAIL_OK})?(?![가-힣])")
        built.append((pat, rep))
    _SWAP_PATTERNS = built
    return built


def _fit_particle(word: str, particle: str) -> str:
    """치환어 끝소리에 맞춰 뒤 조사를 고쳐 쓴다 — 받침이 있으면 '이·은·을', 없으면 '가·는·를'."""
    if not particle or not word:
        return particle or ""
    if particle.startswith(_INVARIANT_TAILS):
        return particle
    last = word[-1]
    if not "가" <= last <= "힣":
        return particle
    final = (ord(last) - 0xAC00) % 28
    vowel = final == 0
    rieul = final == 8  # 'ㄹ' 받침은 '으로' 대신 '로'를 쓴다.
    for after_consonant, after_vowel in _PARTICLE_PAIRS:
        for form in (after_consonant, after_vowel):
            if not particle.startswith(form):
                continue
            rest = particle[len(form):]
            if after_consonant == "으로":
                return ("로" if vowel or rieul else "으로") + rest
            return (after_vowel if vowel else after_consonant) + rest
    return particle


# 치환어가 '…의 기운'처럼 같은 낱말로 끝나서, 원문의 '정재의 기운'·'십성의 역할'이
# '고정된 재물의 기운의 기운'·'기운의 역할의 역할'로 겹쳐 나오는 것을 한 번 더 걷어 낸다.
_DUP_UNITS = ("기운", "자리", "역할", "계절", "표시", "돈")
_DUP_PATTERNS: list[tuple[re.Pattern, str]] = []
for _unit in _DUP_UNITS:
    # '기운의 기운이' · '기운의 기운' → '기운이' · '기운' (뒤 조사는 그대로 살린다)
    _DUP_PATTERNS.append((
        re.compile(rf"(?<![가-힣]){_unit}의 {_unit}((?:{_TAIL_OK}))?(?![가-힣])"),
        _unit,
    ))
    # '기운 기운이' → '기운이'
    _DUP_PATTERNS.append((
        re.compile(rf"(?<![가-힣]){_unit} {_unit}((?:{_TAIL_OK}))?(?![가-힣])"),
        _unit,
    ))


def _collapse_dups(text: str) -> str:
    """'기운의 기운'·'자리 자리'처럼 치환 때문에 되풀이된 낱말을 한 번으로 줄인다.

    세 번 겹친 경우(드물지만 '기운의 기운의 기운')까지 줄이도록 세 번까지만 돈다.
    """
    out = text
    for _ in range(3):
        before = out
        for pat, rep in _DUP_PATTERNS:
            out = pat.sub(lambda m, rep=rep: rep + _fit_particle(rep, m.group(1) or ""), out)
        if out == before:
            break
    return out


# 모델이 가끔 흘리는 오타와 자료 숫자 노출 — 보여 주기 전에 다듬는다.
# 낱말을 바꾸면 뒤 조사도 받침에 맞춰 고쳐 쓴다('통장어플로' → '통장 앱으로').
_TYPO_NOUNS = [
    (re.compile(rf"통장\s*어플({_TAIL_OK})?"), "통장 앱"),
    (re.compile(rf"매무새({_TAIL_OK})?"), "모습"),
]
_TYPO_PATTERNS = [
    (re.compile(r"기운라는"), "기운이라는"),
    (re.compile(r"도움\s*\d+\s*이"), "도움이"),
    (re.compile(r"도움\s*\d+(?![가-힣])"), "도움"),
    (re.compile(r"잠시자에"), "잠시 자리에"),
    (re.compile(r"(?:꺲꿋|겍꿋|깨끋|꺠끗)하게"), "깨끗하게"),
    (re.compile(r"(?:꺲꿋|겍꿋|깨끋|꺠끗)(?![가-힣])"), "깨끗"),
    (re.compile(r"괜찬습니다|괜찮읍니다"), "괜찮습니다"),
    (re.compile(r"마물(러|렀|며|고|면|지)"), r"머물\1"),
    # v70 — 모델이 단 제목·본문에 섞어 보낸 가타카나 'ネ'('건ネ는')를 한글로 되돌린다.
    (re.compile(r"건\s*ネ는"), "건네는"),
    (re.compile(r"(?<=[가-힣])ネ(?=[가-힣])"), "네"),
]


def _fix_typos(text: str) -> str:
    out = text
    for pat, rep in _TYPO_NOUNS:
        out = pat.sub(lambda m, rep=rep: rep + _fit_particle(rep, m.group(1) or ""), out)
    for pat, rep in _TYPO_PATTERNS:
        out = pat.sub(rep, out)
    return out


def _plain_words(text: str) -> str:
    """타로 본문에 남은 명리·타로 전문어를 일상어로 바꾼다(안전망)."""
    out = text
    for pat, rep in _swap_patterns():
        out = pat.sub(lambda m, rep=rep: rep + _fit_particle(rep, m.group(1) or ""), out)
    return _fix_typos(_collapse_dups(out))


def _body_len(section: dict) -> int:
    """띄어쓰기를 뺀 본문 글자 수."""
    return len(re.sub(r"\s", "", section.get("body") or ""))


def build_expand_prompt(prompt: str, sections: list[dict], short_keys: list[str]) -> str:
    """첫 초안이 빠졌거나 짧을 때, 같은 맥락 위에 '늘려 다시 쓰기'를 얹은 프롬프트."""
    draft = "\n\n".join(
        f'[{s.get("key")} 초안 — {_body_len(s)}자]\n{s.get("body") or ""}'
        for s in sections if s.get("key") in short_keys
    ) or "(아직 받지 못한 단)"
    return prompt + f"""

[다시 쓰기 — 분량 보정]
위 지침대로 쓴 초안인데 {', '.join(short_keys)} 단이 빠졌거나 너무 짧습니다. 읽는 분이 마주 앉아 충분히 이야기를 들었다고 느낄 만큼 늘려 주세요.
- 지금 {', '.join(short_keys)} 단을 띄어쓰기를 뺀 글자 수로 350~450자(열두 문장 안팎)로 채웁니다.
- 초안에서 좋은 장면과 근거는 그대로 살리고, 카드 그림의 묘사·사주 계산값 근거·그 질문의 생활 장면을 더해 늘립니다.
- 같은 말을 되풀이해 길이만 늘리지 말고, 질문한 그 일에 어떻게 작용하는지를 더 구체적으로 풀어 씁니다.
- '~습니다'로 끝내지 말고 해요체로 씁니다. 번호나 목록 없이 이야기하듯 이어 씁니다.
- 출력은 처음과 같은 JSON 하나만, sections에는 {', '.join(short_keys)} 단만 넣습니다.

지금까지 쓴 초안:
{draft}
"""


def _join_section_paras(data: dict) -> dict:
    """타로 답이 body 대신 paras(문단 배열)로 오면 body 하나로 이어 붙인다."""
    for raw in data.get("sections") or []:
        if not isinstance(raw, dict) or raw.get("body"):
            continue
        paras = raw.get("paras")
        if isinstance(paras, list):
            body = "\n\n".join(str(x).strip() for x in paras if str(x).strip())
            if body:
                raw["body"] = body
    return data


def _tarot_section_titles(payload: dict) -> dict:
    """v70 — 타로 단 제목은 서버 고정 상수만 쓴다. 신년운세(2027)면 신년 제목을 쓴다."""
    raw = str(payload.get("topicKey") or payload.get("topic") or "").strip().lower()
    topic_key = TOPIC_ALIASES.get(raw, raw)
    if topic_key == "newyear" or payload.get("newyear"):
        return NEWYEAR_SECTION_TITLES
    return dict(TAROT_SECTION_KEYS)


def generate_tarot(payload: dict, system: str, deadline: float) -> dict:
    """타로 세 단(mirror·weather·step)을 Gemini 한 번 호출로 채운다.

    예전에는 단마다 따로 불러(3회) 분량을 고르게 받았지만, 무료 하루 한도를 3배로 쓰는 문제가 있었다.
    이제는 한 번에 세 단을 JSON으로 받는다. 한 단이라도 TAROT_MIN_CHARS에 못 미치면 그때만
    한 번 더 보정 호출을 해서, 평소 요청은 1회로 끝난다.
    한도(429)·시간 때문에 다 받지 못하면 더 부르지 않고 그때까지 받은 단만 돌려준다.
    화면은 받은 단을 그대로 보여 주고, 못 받은 단에만 '다시 불러오기'를 남긴다.
    """
    stages = _tarot_stages(payload)
    _titles = _tarot_section_titles(payload)
    stage_keys = [(k, _titles.get(k, t)) for k, t in TAROT_SECTION_KEYS if k in stages]
    keys = gemini_keys()
    got: dict[str, dict] = {}
    errors: list[str] = []
    state = {"headline": "", "model": "", "calls": 0, "quota": False}
    min_chars = TAROT_MIN_CHARS
    base_prompt = build_tarot_prompt(payload, stages)

    def ask(prompt: str, seconds: float) -> dict | None:
        state["calls"] += 1
        try:
            text, model, _key = call_gemini(
                prompt, min(deadline, time.monotonic() + seconds), system, keys=keys,
                temperature=0.55,
            )
        except GeminiError as exc:
            state["quota"] = state["quota"] or exc.quota
            errors.append(f"tarot: {exc}")
            return None
        except Exception as exc:  # noqa: BLE001 - 한 번 실패하면 보정으로 한 번만 더
            errors.append(f"tarot: {exc}")
            return None
        state["model"] = state["model"] or model
        state.setdefault("meta", []).append(dict(_LAST_META))  # type: ignore[union-attr]
        try:
            return extract_json(text)
        except Exception as exc:  # noqa: BLE001 - 잘린 JSON은 보정 호출로 다시 받는다
            errors.append(f"tarot: parse {exc}")
            return None

    def absorb(data: dict | None) -> None:
        if not data:
            return
        # paras(문단 배열)로 받은 답은 body 하나로 이어 붙인다 — 화면은 body만 그린다.
        _join_section_paras(data)
        secs, _months = normalize(data, stage_keys, payload)
        if data.get("headline") and not state["headline"]:
            head = _fix_typos(_clean_text(data.get("headline") or ""))
            if head:
                state["headline"] = head
        for raw in secs:
            sec = dict(raw)
            sec["body"] = _plain_words(sec.get("body") or "")
            if not sec["body"]:
                continue
            before = got.get(sec["key"])
            if before is None or _body_len(sec) > _body_len(before):
                got[sec["key"]] = sec

    absorb(ask(base_prompt, 42.0))

    short = [s for s in stages if s not in got or _body_len(got[s]) < min_chars]
    if short and not state["quota"] and deadline - time.monotonic() > EXPAND_MIN_REMAINING:
        draft = [got[s] for s in short if s in got]
        absorb(ask(build_expand_prompt(base_prompt, draft, short), 30.0))

    sections = [got[s] for s in stages if s in got]
    missing = [s for s in stages if s not in got or _body_len(got[s]) < min_chars]
    out = {
        "source": "gemini" if sections else "error",
        "model": state["model"] or GEMINI_MODEL,
        "mode": "tarot",
        "sections": sections,
        "months": [],
        "headline": state["headline"][:80],
        "lengths": {s.get("key"): _body_len(s) for s in sections},
        "singleCall": len(stages) == len(TAROT_SECTION_KEYS),
        "stages": stages,
        "complete": not missing,
        "missing": missing,
        "calls": state["calls"],
        "usage": state.get("meta", []),
    }
    if state["quota"]:
        out["quota"] = True
    if errors:
        out["errors"] = errors[:6]
    return out


def generate(payload: dict) -> dict:
    mode = payload.get("mode") or "saju"
    is_gunghap = mode == "gunghap"
    is_today = mode == "today"
    is_tarot = mode == "tarot"
    if not (gemini_keys() or os.environ.get("OPENAI_API_KEY")):
        return {"source": "none", "mode": mode, "sections": [], "months": []}

    if is_gunghap:
        prompt, system, keys = build_gunghap_prompt(payload), GUNGHAP_SYSTEM_PROMPT, GUNGHAP_SECTION_KEYS
    elif is_today:
        prompt, system, keys = build_today_prompt(payload), TODAY_SYSTEM_PROMPT, TODAY_SECTION_KEYS
    elif is_tarot:
        tarot_stages = _tarot_stages(payload)
        tarot_titles = _tarot_section_titles(payload)
        tarot_keys = [(k, tarot_titles.get(k, t)) for k, t in TAROT_SECTION_KEYS if k in tarot_stages]
        prompt, system, keys = build_tarot_prompt(payload, tarot_stages), TAROT_SYSTEM_PROMPT, tarot_keys
    else:
        prompt, system, keys = build_prompt(payload), SYSTEM_PROMPT, SECTION_KEYS

    errors = []
    deadline = time.monotonic() + GENERATION_BUDGET

    if is_tarot:
        # 타로는 1회 호출 전용 경로 — 받은 단은 버리지 않고 그대로 화면에 넘긴다.
        failed: dict = {"source": "error", "mode": "tarot", "sections": [], "months": []}
        if gemini_keys():
            failed = generate_tarot(payload, system, deadline)
            failed["keyCount"] = len(gemini_keys())
            if failed.get("sections"):
                return failed
        if os.environ.get("OPENAI_API_KEY") and deadline - time.monotonic() > 8:
            try:
                text, model = call_openai(prompt, deadline, system)
                sections, months = normalize(_join_section_paras(extract_json(text)), keys, payload)
                for sec in sections:
                    sec["body"] = _plain_words(sec.get("body") or "")
                if sections:
                    have = {s.get("key") for s in sections}
                    return {
                        "source": "openai", "model": model, "mode": "tarot",
                        "sections": sections, "months": months,
                        "complete": all(k in have for k, _ in keys),
                        "missing": [k for k, _ in keys if k not in have],
                    }
                failed.setdefault("errors", []).append("openai: sections empty")
            except Exception as exc:  # noqa: BLE001
                failed.setdefault("errors", []).append(f"openai: {exc}")
        return failed

    if gemini_keys():
        try:
            text, model, key_index = call_gemini(prompt, deadline, system)
            data = extract_json(text)
            sections, months = normalize(data, keys, payload)
            if sections:
                out = {
                    "source": "gemini",
                    "model": model,
                    "keyIndex": key_index,
                    "keyCount": len(gemini_keys()),
                    "mode": mode,
                    "sections": sections,
                    "months": months,
                }
                if is_today:
                    out["headline"] = _fix_typos(_clean_text(data.get("headline") or ""))[:80]
                    out["mindline"] = _fix_typos(_clean_text(data.get("mindline") or ""))[:120]
                return out
            errors.append("gemini: sections empty")
        except Exception as exc:  # noqa: BLE001 - 어떤 실패든 다음 공급자로 넘어간다
            errors.append(f"gemini: {exc}")

    if os.environ.get("OPENAI_API_KEY") and deadline - time.monotonic() > 8:
        try:
            text, model = call_openai(prompt, deadline, system)
            sections, months = normalize(extract_json(text), keys, payload)
            if sections:
                return {"source": "openai", "model": model, "mode": mode, "sections": sections, "months": months}
            errors.append("openai: sections empty")
        except Exception as exc:  # noqa: BLE001
            errors.append(f"openai: {exc}")

    return {"source": "error", "mode": mode, "errors": errors, "sections": [], "months": []}


class handler(BaseHTTPRequestHandler):
    """Vercel Python 런타임이 찾는 진입점."""

    def _send(self, status: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self) -> None:  # noqa: N802
        self._send(200, {"ok": True})

    def do_POST(self) -> None:  # noqa: N802
        try:
            length = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(length) if length else b"{}"
            payload = json.loads(raw.decode("utf-8") or "{}")
        except Exception:  # noqa: BLE001
            self._send(400, {"error": "invalid_json"})
            return

        try:
            self._send(200, generate(payload))
        except Exception as exc:  # noqa: BLE001
            print(f"saju api error: {exc}", file=sys.stderr)
            self._send(500, {"error": "server_error", "detail": str(exc)[:200]})
