"""api/saju.py — Vercel 서버리스 함수 (Python 3.12)

브라우저가 계산한 사주(사주팔자·십성·합충·신살·대운·세운·월운)를 받아,
명리 상담가의 어조로 '평생의 큰 흐름 · 재물운 · 건강운 · 월별 운세'를 씁니다.

환경변수
  GEMINI_API_KEY   Google Gemini를 쓸 때 (GEMINI_MODEL로 모델 변경 가능, 기본 gemini-3.5-flash-lite)
  OPENAI_API_KEY   OpenAI를 쓸 때 (OPENAI_MODEL로 모델 변경 가능, 기본 gpt-4o-mini)

키가 하나도 없으면 {"source": "none"}을 200으로 돌려주고, 화면단은 준비된 샘플 풀이를 보여 줍니다.
이 파일은 외부 패키지가 필요 없습니다(표준 라이브러리만 사용) → requirements.txt 비움.
"""

from __future__ import annotations

import json
import os
import re
import sys
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler

GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")
GEMINI_FALLBACK_MODELS = ("gemini-3.5-flash-lite", "gemini-3.8-flash", "gemini-4-hydrogen", "gemini-2.5-flash")
OPENAI_MODEL = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")

# 모델 한 번 시도에 허용할 시간(초). 느린 모델은 건너뛰고 다음 후보로 넘어간다.
GEMINI_TIMEOUT = int(os.environ.get("GEMINI_TIMEOUT", "22"))
MAX_OUTPUT_TOKENS = 4096

SECTION_KEYS = [
    ("lifetime", "평생의 큰 흐름"),
    ("wealth", "재물운"),
    ("health", "건강운"),
]

POSITION_KO = {"year": "년주", "month": "월주", "day": "일주", "time": "시주"}

SYSTEM_PROMPT = (
    "당신은 30년 넘게 사람을 봐 온 한국 사주명리 상담가입니다. 지금부터 한 분의 사주를 마주 앉아 풀어 드립니다.\n"
    "원칙:\n"
    "1. 반드시 주어진 계산 결과(간지·십성·오행 분포·합충·신살·대운·세운)를 근거로 말합니다. "
    "'기운이 좋습니다' 같은 근거 없는 덕담은 쓰지 않습니다. "
    "근거는 '일간 신금에 월지 묘목 정재가 자리해' 처럼 실제 글자를 들어 밝힙니다.\n"
    "2. 각 항목마다 (가) 사주의 어떤 구조 때문에 그런지 (나) 그래서 실제로 어떻게 하는 것이 좋은지를 반드시 함께 씁니다. "
    "실생활 행동(계약·큰 지출·병원 검진·여행·사람 만나기·투자 방식·생활 습관·방위)까지 구체적으로 적습니다.\n"
    "3. 단정하거나 겁을 주지 않습니다. 병을 진단하지 않고, 돈을 쓰게 만들거나 결제를 유도하지 않습니다. "
    "불리한 흐름은 '조심하면 넘어간다'는 방식으로 알려 줍니다.\n"
    "4. 상대는 50~70대 한국인입니다. 존댓말로, 한자는 꼭 필요한 곳에만 괄호로 병기하고, "
    "문단은 4~6문장으로 끊어 읽기 쉽게 씁니다. 어려운 명리 용어는 한 번 풀어서 설명합니다.\n"
    "5. 주어진 표의 값(대운·세운·월별 간지와 등급)을 바꾸지 않습니다. 없는 글자를 지어내지 않습니다.\n"
    "6. 각 글자의 십성 이름과 용신의 방위·색도 주어진 표기를 그대로 씁니다. "
    "예를 들어 월지 卯를 '편재'라고 적어 주었다면 '정재'로 바꾸지 않고, 방위도 적힌 것만 씁니다."
)


def build_prompt(payload: dict) -> str:
    saju = payload.get("saju") or {}
    birth = payload.get("birth") or {}
    seun = payload.get("seun") or {}
    months = payload.get("months") or []
    name = payload.get("name") or "상담자"
    gender = "남성" if payload.get("gender") == "male" else "여성"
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
    element_text = ", ".join(f"{k} {v}" for k, v in elements.items())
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

    relation_text = "\n".join(
        f"- {r.get('text')} ({r.get('where')}): {r.get('type')}" for r in relations
    ) or "- 여덟 글자 사이에 특별한 합이나 충이 없습니다."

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
    seun_flags = []
    if seun.get("isBenmyeong"):
        seun_flags.append("태어난 해와 같은 간지가 돌아오는 본명년(本命年)")
    if seun.get("isBogeum"):
        seun_flags.append("일주와 같은 간지가 오는 복음(伏吟)")
    seun_flag_text = f" ({', '.join(seun_flags)})" if seun_flags else ""

    return f"""아래는 만세력으로 계산한 정확한 값입니다. 이 값을 근거로 풀어 주세요. 계산을 다시 하지 말고, 주어진 값만 인용하십시오.

[상담자]
- 이름: {name} ({gender})
- 양력: {solar.get('year')}년 {solar.get('month')}월 {solar.get('day')}일 / 음력: {lunar.get('year')}년 {lunar.get('month')}월 {lunar.get('day')}일
- {time_note}

[사주팔자]
{pillar_text}
- 일간(나): {saju.get('dayMaster')} ({saju.get('dayMasterElement')}) — 이 글자를 기준으로 모든 십성을 봅니다.
- 오행 분포(여덟 글자): {element_text}
- 십성 분포: {ten_text}
- 신강·신약: {strength.get('verdict')} (일간을 돕는 기운 {strength.get('supportPct')}%), 태어난 달의 계절: {strength.get('season')}(월지 오행 {strength.get('monthElement')})
- 용신(쓰는 기운): {', '.join(yong.get('yongsin') or []) or '-'} / 기신(피하는 기운): {', '.join(yong.get('gisin') or []) or '없음'}
- 용신에 맞는 방위·색(화면에 표시되는 값): {places.get('direction', '-')} / {places.get('color', '-')}
- 용신 설명: {yong.get('note', '')}

[여덟 글자의 합과 충]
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

[써 주실 것]
1) lifetime — 평생의 큰 흐름. 이 사주가 어떤 구조인지(일간의 결, 십성의 균형, 신강·신약과 용신, 대운이 어디로 흐르는지)를 먼저 짚고, 젊은 때·중년·지금 이후를 대운의 간지를 들어가며 씁니다. 지금 대운에서 무엇이 들어오고 있는지 반드시 언급합니다. 8~12문장.
2) wealth — 재물운. 반드시 (가) 이 사주에서 돈이 붙는 방식과 붙지 않는 방식을 근거와 함께 (재성·식상·비겁·관성의 개수, 신강·신약, 용신) (나) 어떤 형태의 수입·투자가 맞는지 — 예: 직접 발로 뛰는 영업과 계약 / 고정급과 자산 / 중개와 소개 / 동업과 보증 중 무엇이 맞고 무엇이 사주에 어긋나는지 (다) 돈이 새기 쉬운 구멍과 막는 습관 (라) 돈이 모이는 방위와 색, 지금 대운과 {year_label}년 세운에서의 재물 흐름. 8~12문장.
3) health — 건강운. 오행의 태과·불급을 근거로 어떤 장기·부위를 살펴야 하는지(예: 금·수 부족이면 폐·기관지·신장·혈액순환), 과다한 오행이 눌러서 약해지는 곳, 태어난 계절과 환절기에 조심할 때, 일상에서 바로 할 수 있는 예방법(생활 습관·음식·운동·수면)까지. 병을 진단하지 말고 '살피실 곳'으로 씁니다. 7~10문장.
4) months — {year_label}년 1월부터 12월까지 12개월. 표에 적힌 간지·십성·합충·등급을 그대로 쓰고, 등급도 표의 값을 그대로 씁니다. 각 달마다
   - summary: 한 줄 평(30자 안팎). 그 달의 간지와 십성을 언급합니다.
   - advice: 2~3문장. 그 달에 '계약·큰 지출·병원 검진·여행·사람 만나기·새로 시작하기' 중 무엇을 하면 좋고 무엇을 피해야 하는지 실제 행동으로 적시합니다. 합충이 있는 달은 그 이유를 밝힙니다.
   등급이 '주의'인 달은 겁을 주지 말고, 무엇을 미루면 되는지 알려 줍니다.

분량: lifetime·wealth·health는 각각 600자 이상으로 충실하게 쓰되, 같은 말을 되풀이하지 않습니다. 방위와 색은 위에 적힌 값만 쓰고 다른 방향을 덧붙이지 않습니다.

형식은 반드시 아래 JSON 하나만 출력하세요. 다른 말, 인사말, 코드블록 표시를 붙이지 마세요.
{{"sections":[{{"key":"lifetime","title":"평생의 큰 흐름","body":"..."}},
{{"key":"wealth","title":"재물운","body":"..."}},
{{"key":"health","title":"건강운","body":"..."}}],
"months":[{{"month":1,"grade":"표의 등급","summary":"한 줄 평","advice":"..."}}, ... 12월까지]}}
"""


def http_json(url: str, body: dict, headers: dict, timeout: int = GEMINI_TIMEOUT) -> dict:
    data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as res:
        return json.loads(res.read().decode("utf-8"))


def _gemini_body(prompt: str, thinking: bool) -> dict:
    config = {
        "temperature": 0.8,
        "maxOutputTokens": MAX_OUTPUT_TOKENS,
        "responseMimeType": "application/json",
    }
    if thinking:
        # Gemini 3 계열: 생각은 짧게, 답은 길게.
        config["thinkingConfig"] = {"thinkingLevel": "low"}
    return {
        "systemInstruction": {"parts": [{"text": SYSTEM_PROMPT}]},
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": config,
    }


def call_gemini(prompt: str) -> tuple[str, str]:
    key = os.environ["GEMINI_API_KEY"]
    models = [GEMINI_MODEL] + [m for m in GEMINI_FALLBACK_MODELS if m != GEMINI_MODEL]
    last_error: Exception | None = None
    for model in models:
        url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"{model}:generateContent"
        )
        # thinkingConfig는 Gemini 3 계열에서만 받는다. 400이 오면 빼고 한 번 더 시도한다.
        for thinking in (True, False):
            try:
                data = http_json(
                    url,
                    _gemini_body(prompt, thinking),
                    {"Content-Type": "application/json", "x-goog-api-key": key},
                    timeout=GEMINI_TIMEOUT,
                )
                text = data["candidates"][0]["content"]["parts"][0]["text"]
                return text, model
            except urllib.error.HTTPError as exc:  # 모델 이름·파라미터가 바뀌었을 때
                last_error = exc
                if exc.code == 400 and thinking:
                    continue
                if exc.code in (400, 404, 429, 500, 503):
                    break
                raise
            except Exception as exc:  # noqa: BLE001 - 타임아웃 등은 다음 모델로 넘어간다
                last_error = exc
                break
    raise RuntimeError(f"Gemini 호출 실패: {last_error}")


def call_openai(prompt: str) -> tuple[str, str]:
    key = os.environ["OPENAI_API_KEY"]
    url = "https://api.openai.com/v1/chat/completions"
    body = {
        "model": OPENAI_MODEL,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.8,
        "max_tokens": MAX_OUTPUT_TOKENS,
        "response_format": {"type": "json_object"},
    }
    data = http_json(url, body, {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {key}",
    }, timeout=45)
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
        return json.loads(_repair_json(text))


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


def normalize(data: dict) -> tuple[list[dict], list[dict]]:
    sections = data.get("sections") or []
    if isinstance(sections, dict):
        sections = [sections]
    by_key = {s.get("key"): s for s in sections if isinstance(s, dict)}
    ordered = []
    for key, title in SECTION_KEYS:
        item = by_key.get(key)
        body = (item or {}).get("body") if item else None
        if not body:
            continue
        ordered.append({"key": key, "title": item.get("title") or title, "body": str(body).strip()})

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


def generate(payload: dict) -> dict:
    if not (os.environ.get("GEMINI_API_KEY") or os.environ.get("OPENAI_API_KEY")):
        return {"source": "none", "sections": [], "months": []}

    prompt = build_prompt(payload)
    errors = []

    if os.environ.get("GEMINI_API_KEY"):
        try:
            text, model = call_gemini(prompt)
            sections, months = normalize(extract_json(text))
            if sections:
                return {"source": "gemini", "model": model, "sections": sections, "months": months}
            errors.append("gemini: sections empty")
        except Exception as exc:  # noqa: BLE001 - 어떤 실패든 다음 공급자로 넘어간다
            errors.append(f"gemini: {exc}")

    if os.environ.get("OPENAI_API_KEY"):
        try:
            text, model = call_openai(prompt)
            sections, months = normalize(extract_json(text))
            if sections:
                return {"source": "openai", "model": model, "sections": sections, "months": months}
            errors.append("openai: sections empty")
        except Exception as exc:  # noqa: BLE001
            errors.append(f"openai: {exc}")

    return {"source": "error", "errors": errors, "sections": [], "months": []}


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
