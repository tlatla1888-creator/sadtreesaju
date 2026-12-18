"""api/kakao_weekly.py — 카카오톡 챗봇(챗봇 관리자센터 · 구 오픈빌더) 스킬 서버

「마음을 읽는 사주타로」의 주간 좋은 날/조심할 날을 자동으로 계산해
카카오 스킬 응답(version 2.0)으로 돌려줍니다.

  입력  : 카카오 스킬 요청 JSON — userRequest.utterance, action.params
          (예: "양띠", "1967", "67년생", "1988년생", "다음주 쥐띠", "양띠 자세히")
  계산  : Asia/Seoul 기준 오늘부터 7일(다음 주를 물으면 그다음 7일)의 일진
          (율리우스일 → 60갑자, manseryeok.js의 dayCycleIndex와 같은 기준)
          내 띠(지지)와 삼합·육합이 되는 날 / 충이 되는 날을 가려냅니다.
  출력  : {"version": "2.0", "template": {"outputs": [...], "quickReplies": [...]}}

외부 패키지 없이 표준 라이브러리만 씁니다(requirements.txt 비움).
"""

from __future__ import annotations

import json
import re
import sys
from datetime import date, datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler

KST = timezone(timedelta(hours=9))
APP_URL = "https://sadtreesaju.vercel.app"
OG_IMAGE = APP_URL + "/og-image-v2.png"

STEMS = ["갑", "을", "병", "정", "무", "기", "경", "신", "임", "계"]
BRANCHES = ["자", "축", "인", "묘", "진", "사", "오", "미", "신", "유", "술", "해"]
ZODIAC = ["쥐", "소", "호랑이", "토끼", "용", "뱀", "말", "양", "원숭이", "닭", "개", "돼지"]
EMOJI = ["🐭", "🐮", "🐯", "🐰", "🐲", "🐍", "🐴", "🐑", "🐵", "🐔", "🐶", "🐷"]
WEEKDAYS = ["월", "화", "수", "목", "금", "토", "일"]

# 지지 관계 — 인덱스: 자0 축1 인2 묘3 진4 사5 오6 미7 신8 유9 술10 해11
YUKHAP = {0: 1, 1: 0, 2: 11, 11: 2, 3: 10, 10: 3, 4: 9, 9: 4, 5: 8, 8: 5, 6: 7, 7: 6}
CHUNG = {0: 6, 6: 0, 1: 7, 7: 1, 2: 8, 8: 2, 3: 9, 9: 3, 4: 10, 10: 4, 5: 11, 11: 5}
SAMHAP = [
    (8, 0, 4, "물"),
    (11, 3, 7, "나무"),
    (2, 6, 10, "불"),
    (5, 9, 1, "쇠"),
]

ZODIAC_ALIASES = {
    "쥐": 0, "소": 1, "호랑이": 2, "범": 2, "토끼": 3, "용": 4, "뱀": 5,
    "말": 6, "양": 7, "원숭이": 8, "잔나비": 8, "닭": 9, "개": 10, "돼지": 11,
}

ADVICE = {
    "samhap": "기운이 모이는 날 — 미뤄 둔 연락·신청·계약·부탁을 이날 꺼내 보세요.",
    "yukhap": "사람과 인연이 붙는 날 — 만남·소개·상담처럼 사람을 만나는 일이 잘 풀려요.",
    "chung": "부딪히는 날 — 큰 결정·계약·이사·다툼은 하루 미루고, 운전과 말조심하세요.",
    "same": "같은 띠가 겹치는 날 — 일이 크게 벌어지기 쉬우니 지출과 말을 조금 아끼세요.",
    "plain": "평범한 날 — 하던 일을 이어 가기 좋아요.",
}
SHORT = {"samhap": "삼합", "yukhap": "육합", "chung": "충", "same": "같은 띠", "plain": "평범"}


# ---------------------------------------------------------------- 일진 계산
def julian_day(year: int, month: int, day: int, hour: int = 12) -> float:
    """manseryeok.js의 julianDay()와 같은 식(그레고리력)."""
    d = day + hour / 24
    y, m = (year - 1, month + 12) if month <= 2 else (year, month)
    a = y // 100
    b = 2 - a + a // 4
    return int(365.25 * (y + 4716)) + int(30.6001 * (m + 1)) + d + b - 1524.5


def day_cycle(d: date) -> int:
    """60갑자 인덱스(0 = 甲子). 1949-10-01(율리우스일 2433191)이 甲子日."""
    jdn = int(julian_day(d.year, d.month, d.day, 12) + 0.5)
    return (jdn - 2433191) % 60


def day_pillar(d: date) -> dict:
    idx = day_cycle(d)
    stem, branch = idx % 10, idx % 12
    return {"index": idx, "stem": stem, "branch": branch, "ganji": STEMS[stem] + BRANCHES[branch]}


def relation_of(my_branch: int, day_branch: int) -> str:
    if day_branch == my_branch:
        return "same"
    if CHUNG[my_branch] == day_branch:
        return "chung"
    if YUKHAP[my_branch] == day_branch:
        return "yukhap"
    for g in SAMHAP:
        if my_branch in g[:3] and day_branch in g[:3]:
            return "samhap"
    return "plain"


def samhap_element(branch: int) -> str:
    for g in SAMHAP:
        if branch in g[:3]:
            return g[3]
    return ""


def fmt_day(d: date) -> str:
    return f"{d.month}/{d.day}({WEEKDAYS[d.weekday()]})"


def weekday_long(d: date) -> str:
    return WEEKDAYS[d.weekday()] + "요일"


# ---------------------------------------------------------------- 입력 해석
# 입춘일(양력 2월 며칠) — 한국천문연구원 절기 시각을 한국 표준시 날짜로 옮긴 값(1900~2050).
# 띠는 입춘을 경계로 바뀌므로, 1월 1일~입춘 전 출생자는 전년도 띠다.
IPCHUN_DAY = (
    "445554555455545554455445544554455445544554455445544554445444544454445444"
    "5444544454445444444444444444444444444444444444344434443444344434443444344434"
)
IPCHUN_START = 1900


def ipchun_day(year: int) -> int:
    """그 해 입춘의 양력 2월 일자(3·4·5일). 표 범위를 벗어나면 2월 4일로 본다."""
    i = year - IPCHUN_START
    if 0 <= i < len(IPCHUN_DAY):
        return int(IPCHUN_DAY[i])
    return 4


def branch_from_year(year: int) -> int:
    """입춘(양력 2/4 전후) 기준 연도의 띠. 1984년 = 甲子(쥐)."""
    return (year - 1984) % 12


def branch_from_date(year: int, month: int | None = None, day: int | None = None) -> int:
    """생년월일 기준 띠 — 1월 1일~입춘 전이면 전년도 띠."""
    if month and day and (month, day) < (2, ipchun_day(year)):
        year -= 1
    return branch_from_year(year)


def extract_text(payload: dict) -> str:
    user_request = payload.get("userRequest") or {}
    parts = [str(user_request.get("utterance") or "")]
    action = payload.get("action") or {}
    for value in (action.get("params") or {}).values():
        if isinstance(value, (str, int)):
            parts.append(str(value))
    return " ".join(p for p in parts if p).strip()


def parse_input(text: str):
    """→ (지지 인덱스 또는 None, 생년, 생월, 생일, 상세 여부, 다음 주 여부)"""
    compact = re.sub(r"\s+", " ", text)

    branch = None
    for name, idx in ZODIAC_ALIASES.items():
        if re.search(name + r"\s*띠", compact):
            branch = idx
            break
    if branch is None:
        core = compact.strip(" !?.~")
        if core in ZODIAC_ALIASES:
            branch = ZODIAC_ALIASES[core]

    year = None
    month = None
    day = None
    # 생일까지 적어 보낸 경우(예: "1967년 1월 15일", "1967-01-15", "67.1.15")
    md = re.search(r"(19\d{2}|20\d{2}|\d{2})\s*[년./-]\s*(\d{1,2})\s*[월./-]\s*(\d{1,2})\s*일?", compact)
    if md:
        yv = int(md.group(1))
        year = yv if yv >= 100 else (2000 + yv if yv <= 26 else 1900 + yv)
        month = int(md.group(2))
        day = int(md.group(3))
        if not (1 <= month <= 12 and 1 <= day <= 31):
            year = month = day = None
    if year is None:
        m4 = re.search(r"(19\d{2}|20\d{2})\s*(?:년)?\s*생?", compact)
        if m4:
            year = int(m4.group(1))
        else:
            m2 = re.search(r"(\d{2})\s*(?:년생|년|생)", compact)
            if m2:
                yy = int(m2.group(1))
                year = 2000 + yy if yy <= 26 else 1900 + yy
            else:
                bare = compact.strip(" !?.~")
                if re.fullmatch(r"\d{2}", bare):
                    yy = int(bare)
                    year = 2000 + yy if yy <= 26 else 1900 + yy

    detail = bool(re.search(r"자세|하나씩|전체|모두|자세히", compact))
    next_week = bool(re.search(r"다음\s*주|담주", compact))
    return branch, year, month, day, detail, next_week


# ---------------------------------------------------------------- 응답 조립
def build_week(my_branch: int, start: date, days: int = 7):
    rows = []
    for i in range(days):
        d = start + timedelta(days=i)
        pillar = day_pillar(d)
        rel = relation_of(my_branch, pillar["branch"])
        rows.append({"date": d, "pillar": pillar, "rel": rel})
    return rows


def head_line(zodiac_idx: int, year, start: date, end: date, next_week: bool = False, month=None, day=None) -> str:
    name = EMOJI[zodiac_idx] + " " + ZODIAC[zodiac_idx] + "띠"
    if year and month and day:
        name += f" ({year}년 {month}월 {day}일생)"
    elif year:
        name += f" ({year}년생)"
    prefix = "다음 주 " if next_week else ""
    return f"{name}\n📅 {prefix}{fmt_day(start)}~{fmt_day(end)}"


def body_text(branch: int, rows, next_week: bool, month=None, day=None, year=None) -> str:
    good = [r for r in rows if r["rel"] in ("samhap", "yukhap")]
    bad = [r for r in rows if r["rel"] == "chung"]
    same = [r for r in rows if r["rel"] == "same"]

    lines = [head_line(branch, year, rows[0]["date"], rows[-1]["date"], next_week, month, day)]
    if year and not (month and day):
        lines.append("· 1월~입춘 전 출생이면 한 해 앞 띠예요. 생일(월·일)을 함께 보내 주시면 정확히 맞춰 드려요.")

    if good:
        lines.append("\n☀️ 좋은 날")
        for r in good[:3]:
            p = r["pillar"]
            lines.append(f"· {fmt_day(r['date'])} {p['ganji']}일 · {SHORT[r['rel']]}")
            lines.append(f"  {ADVICE[r['rel']]}")
    else:
        lines.append("\n☀️ 좋은 날")
        lines.append("· 이번 주는 크게 힘이 실리는 날이 없어요. 무리하지 말고 하던 일을 마무리하는 쪽이 좋아요.")

    if bad:
        lines.append("\n⚠️ 조심할 날")
        for r in bad[:3]:
            p = r["pillar"]
            lines.append(f"· {fmt_day(r['date'])} {p['ganji']}일 · 충")
            lines.append(f"  {ADVICE['chung']}")
    else:
        lines.append("\n⚠️ 조심할 날")
        lines.append("· 부딪히는 날은 없어요. 마음 편히 보내셔도 좋아요.")

    if same:
        r = same[0]
        lines.append(f"\n🍀 {fmt_day(r['date'])}은 같은 띠가 겹치는 날 — 지출과 말을 조금만 아끼세요.")

    return "\n".join(lines)


def detail_text(branch: int, rows, next_week: bool) -> str:
    lines = [f"{EMOJI[branch]} {ZODIAC[branch]}띠 자세히 · {fmt_day(rows[0]['date'])}~{fmt_day(rows[-1]['date'])}"]
    if next_week:
        lines[0] = lines[0].replace("자세히", "다음 주 자세히")
    for r in rows:
        p = r["pillar"]
        tag = {"samhap": "☀️ 삼합", "yukhap": "☀️ 육합", "chung": "⚠️ 충", "same": "🍀 같은 띠", "plain": "평범"}[r["rel"]]
        extra = f" ({samhap_element(branch)} 기운)" if r["rel"] == "samhap" else ""
        lines.append(f"{fmt_day(r['date'])} {p['ganji']}일 — {tag}{extra}")
    lines.append("")
    lines.append("· 삼합·육합은 그날 일진의 띠가 내 띠와 손을 잡는 날, 충은 정면으로 부딪히는 날이에요.")
    lines.append("· 띠는 입춘(양력 2월 3~5일)을 기준으로 바뀌어요. 1월~입춘 전 출생이면 한 해 앞 띠예요.")
    return "\n".join(lines)


def card(title: str, description: str, buttons) -> dict:
    return {
        "basicCard": {
            "title": title[:50],
            "description": description[:230],
            "thumbnail": {"imageUrl": OG_IMAGE},
            "buttons": buttons,
        }
    }


def app_button() -> dict:
    return {"action": "webLink", "label": "사주타로 앱", "webLinkUrl": APP_URL}


def reply(text: str, card_obj=None, quick=None) -> dict:
    outputs = [{"simpleText": {"text": text[:1000]}}]
    if card_obj:
        outputs.append(card_obj)
    template = {"outputs": outputs}
    if quick:
        template["quickReplies"] = quick[:10]
    return {"version": "2.0", "template": template}


def main_reply(branch: int, year, detail: bool, next_week: bool, month=None, day=None) -> dict:
    today = datetime.now(KST).date()
    start = today + timedelta(days=7 if next_week else 0)
    rows = build_week(branch, start)
    end = rows[-1]["date"]

    if detail:
        text = detail_text(branch, rows, next_week)
    else:
        text = body_text(branch, rows, next_week, month, day, year)

    good = sum(1 for r in rows if r["rel"] in ("samhap", "yukhap"))
    bad = sum(1 for r in rows if r["rel"] == "chung")
    label = "다음 주" if next_week else "이번 주"
    desc = f"{label} 좋은 날 {good}일 · 조심할 날 {bad}일\n내 사주 전체 흐름이 궁금하면 앱에서 무료로 봐요."

    ask = f"{ZODIAC[branch]}띠 자세히"
    if next_week:
        ask = "다음주 " + ask
    quick = [
        {"label": "🔍 자세히 보기", "action": "message", "messageText": ask},
        {"label": "📅 다음 주", "action": "message", "messageText": ("이번주 " if next_week else "다음주 ") + f"{ZODIAC[branch]}띠"},
        {"label": "🐾 다른 띠 보기", "action": "message", "messageText": "다른 띠 보기"},
    ]
    for idx in (0, 4, 7, 11):
        if idx == branch:
            continue
        quick.append({
            "label": f"{EMOJI[idx]} {ZODIAC[idx]}띠",
            "action": "message",
            "messageText": f"{ZODIAC[idx]}띠",
        })

    buttons = [
        {"action": "message", "label": "자세히 보기", "messageText": ask},
        app_button(),
    ]
    return reply(text, card(f"{EMOJI[branch]} {ZODIAC[branch]}띠 {label} 운세", desc, buttons), quick)


def need_input_reply() -> dict:
    text = (
        "이번 주 당신 띠에 맞는 좋은 날과 조심할 날을 짚어 드릴게요.\n\n"
        "아래 카드에서 내 띠를 누르거나 태어난 해(예: 1967, 67년생)를 보내 주세요!\n"
        "💡 띠는 입춘(양력 2월 3~5일)을 기준으로 바뀌어요. 1월~입춘 전에 태어나셨다면 한 해 앞 띠예요.\n"
        "생일(예: 1967년 1월 15일생)까지 보내 주시면 정확히 맞춰 드릴게요!"
    )
    groups = [
        ("1️⃣ 쥐 · 소 · 호랑이", "자(鼠) · 축(牛) · 인(虎) — 아래 띠를 눌러 주세요", (0, 1, 2)),
        ("2️⃣ 토끼 · 용 · 뱀", "묘(兔) · 진(龍) · 사(蛇) — 아래 띠를 눌러 주세요", (3, 4, 5)),
        ("3️⃣ 말 · 양 · 원숭이", "오(馬) · 미(羊) · 신(猴) — 아래 띠를 눌러 주세요", (6, 7, 8)),
        ("4️⃣ 닭 · 개 · 돼지", "유(雞) · 술(犬) · 해(猪) — 아래 띠를 눌러 주세요", (9, 10, 11)),
    ]
    items = []
    for title, desc, indices in groups:
        buttons = [
            {
                "action": "message",
                "label": f"{EMOJI[idx]} {ZODIAC[idx]}띠",
                "messageText": f"{ZODIAC[idx]}띠",
            }
            for idx in indices
        ]
        items.append({
            "title": title,
            "description": desc,
            "thumbnail": {"imageUrl": OG_IMAGE},
            "buttons": buttons,
        })

    carousel = {
        "carousel": {
            "type": "basicCard",
            "items": items,
        }
    }
    return reply(text, carousel, None)


def build_response(payload: dict) -> dict:
    text = extract_text(payload)
    branch, year, month, day, detail, next_week = parse_input(text)
    if branch is None and year is not None:
        # 생일까지 알려 주면 입춘 전 출생(1/1~2/3·4·5)을 전년 띠로 계산한다
        branch = branch_from_date(year, month, day)
    if branch is None:
        return need_input_reply()
    return main_reply(branch, year, detail, next_week, month, day)


# ---------------------------------------------------------------- Vercel 진입점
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

    def do_GET(self) -> None:  # noqa: N802
        self._send(200, {
            "ok": True,
            "service": "sadtreesaju kakao weekly skill",
            "usage": "POST 카카오 스킬 요청 JSON (userRequest.utterance)",
            "example": "{\"userRequest\":{\"utterance\":\"양띠\"}}",
        })

    def do_POST(self) -> None:  # noqa: N802
        try:
            length = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(length) if length else b"{}"
            payload = json.loads(raw.decode("utf-8") or "{}")
        except Exception:  # noqa: BLE001
            self._send(400, {"version": "2.0", "template": {"outputs": [{"simpleText": {"text": "요청 형식을 읽지 못했어요. 다시 한 번 보내 주세요."}}]}})
            return

        try:
            self._send(200, build_response(payload))
        except Exception as exc:  # noqa: BLE001
            print(f"kakao_weekly api error: {exc}", file=sys.stderr)
            self._send(200, {
                "version": "2.0",
                "template": {"outputs": [{"simpleText": {"text": "잠시 계산이 꼬였어요. 다시 한 번 보내 주시면 바로 볼게요."}}]},
            })
