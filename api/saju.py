"""api/saju.py — Vercel 서버리스 함수 (Python 3.12)

브라우저가 계산한 사주(사주팔자·오행·일간)를 받아, Gemini 또는 OpenAI로
'평생 총평 · 2026 신년운세 · 재물/건강운' 세 가지 풀이를 만들어 돌려줍니다.

환경변수
  GEMINI_API_KEY   Google Gemini를 쓸 때 (GEMINI_MODEL로 모델 변경 가능, 기본 gemini-3.5-flash-lite)
  OPENAI_API_KEY   OpenAI를 쓸 때 (OPENAI_MODEL로 모델 변경 가능, 기본 gpt-4o-mini)

키가 하나도 없으면 {"source": "none"}을 200으로 돌려주고, 화면단은 준비된 샘플 풀이를 보여 줍니다.
이 파일은 외부 패키지가 필요 없습니다(표준 라이브러리만 사용) → requirements.txt 비움.
"""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler

GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")
GEMINI_FALLBACK_MODELS = ("gemini-3.5-flash-lite", "gemini-3.8-flash", "gemini-4-hydrogen")
# 모델 한 번 시도에 허용할 시간(초). 오래 걸리는 모델은 건너뛰고 다음 후보로 넘어간다.
GEMINI_TIMEOUT = int(os.environ.get("GEMINI_TIMEOUT", "20"))
OPENAI_MODEL = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")

SECTION_KEYS = [
    ("lifetime", "평생의 큰 흐름"),
    ("year2026", "2026년(병오년) 새해 운세"),
    ("wealthHealth", "재물운과 건강운"),
]

SYSTEM_PROMPT = (
    "당신은 30년 경력의 한국 사주명리 상담가입니다. "
    "상담자는 50~70대 한국인이므로, 한자를 최소한으로만 쓰고 일상의 말로 다정하게 설명합니다. "
    "겁을 주거나 돈을 쓰게 만드는 표현은 쓰지 않고, 희망과 실제로 해 볼 수 있는 조언을 함께 건넵니다. "
    "존댓말을 쓰고, 문단은 4~6문장으로 짧게 끊습니다."
)


def build_prompt(payload: dict) -> str:
    saju = payload.get("saju") or {}
    birth = payload.get("birth") or {}
    name = payload.get("name") or "상담자"
    gender = "남성" if payload.get("gender") == "male" else "여성"
    solar = birth.get("solar") or {}
    lunar = birth.get("lunar") or {}
    has_time = bool(birth.get("hasTime"))
    hours = birth.get("hour")

    pillars = saju.get("pillars") or []
    pillar_text = " ".join(
        f"{ {'year': '년주', 'month': '월주', 'day': '일주', 'time': '시주'}.get(p.get('position'), '') } {p.get('text', '')}"
        for p in pillars
    ).strip()

    elements = saju.get("elements") or {}
    element_text = ", ".join(f"{k} {v}개" for k, v in elements.items() if isinstance(v, int))

    time_note = "태어난 시각은 모르셔서 시주는 비어 있습니다." if not has_time else "태어난 시각까지 반영했습니다."
    if hours is not None and has_time:
        time_note += f" (태어난 시각 {hours}시 무렵)"

    return f"""다음 분의 사주를 풀어 주세요.

- 이름: {name} ({gender})
- 양력 생년월일: {solar.get('year')}년 {solar.get('month')}월 {solar.get('day')}일
- 음력 생년월일: {lunar.get('year')}년 {lunar.get('month')}월 {lunar.get('day')}일
- 사주팔자: {pillar_text}
- 일간(나를 나타내는 글자): {saju.get('dayMaster')} ({saju.get('dayMasterElement')})
- 오행 분포: {element_text}
- 참고: {time_note}

아래 세 가지를 각각 따로 써 주세요.
1. lifetime — 평생의 큰 흐름: 타고난 성정과 인생의 큰 마디(젊은 때·중년·지금 이후)를 따뜻하게.
2. year2026 — 2026년 병오년 신년운세: 사람·일·가정에서 주의할 때와 좋은 때를 달로 짚어서.
3. wealthHealth — 재물운과 건강운: 돈을 다루는 방식과 몸에서 살필 곳, 지금 해 볼 수 있는 작은 실천.

형식은 반드시 아래 JSON 하나만 출력하세요. 다른 말은 붙이지 마세요.
{{"sections":[{{"key":"lifetime","title":"평생의 큰 흐름","body":"..."}},
{{"key":"year2026","title":"2026년(병오년) 새해 운세","body":"..."}},
{{"key":"wealthHealth","title":"재물운과 건강운","body":"..."}}]}}
"""


def http_json(url: str, body: dict, headers: dict, timeout: int = 40) -> dict:
    data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as res:
        return json.loads(res.read().decode("utf-8"))


def call_gemini(prompt: str) -> tuple[str, str]:
    key = os.environ["GEMINI_API_KEY"]
    models = [GEMINI_MODEL] + [m for m in GEMINI_FALLBACK_MODELS if m != GEMINI_MODEL]
    last_error: Exception | None = None
    for model in models:
        url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"{model}:generateContent"
        )
        body = {
            "systemInstruction": {"parts": [{"text": SYSTEM_PROMPT}]},
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": 0.85,
                "maxOutputTokens": 2048,
                "responseMimeType": "application/json",
                "thinkingConfig": {"thinkingLevel": "low"},
            },
        }
        try:
            data = http_json(url, body, {
                "Content-Type": "application/json",
                "x-goog-api-key": key,
            }, timeout=GEMINI_TIMEOUT)
            text = data["candidates"][0]["content"]["parts"][0]["text"]
            return text, model
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError) as exc:  # 모델이 바렸거나 일시적으로 막막힐 때 다음 후보로 넘어간다
            last_error = exc
            code = getattr(exc, "code", None)
            if code is None or code in (400, 404) or code >= 500:
                continue
            raise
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
        "temperature": 0.85,
        "max_tokens": 2048,
        "response_format": {"type": "json_object"},
    }
    data = http_json(url, body, {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {key}",
    })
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
    return json.loads(text)


def normalize(data: dict) -> list[dict]:
    sections = data.get("sections") or []
    by_key = {s.get("key"): s for s in sections if isinstance(s, dict)}
    ordered = []
    for key, title in SECTION_KEYS:
        item = by_key.get(key)
        body = (item or {}).get("body") if item else None
        if not body:
            continue
        ordered.append({"key": key, "title": item.get("title") or title, "body": body.strip()})
    return ordered


def generate(payload: dict) -> dict:
    if not (os.environ.get("GEMINI_API_KEY") or os.environ.get("OPENAI_API_KEY")):
        return {"source": "none", "sections": []}

    prompt = build_prompt(payload)
    errors = []

    if os.environ.get("GEMINI_API_KEY"):
        try:
            text, model = call_gemini(prompt)
            sections = normalize(extract_json(text))
            if sections:
                return {"source": "gemini", "model": model, "sections": sections}
        except Exception as exc:  # noqa: BLE001 - 어떤 실패든 다음 공급자로 넘어간다
            errors.append(f"gemini: {exc}")

    if os.environ.get("OPENAI_API_KEY"):
        try:
            text, model = call_openai(prompt)
            sections = normalize(extract_json(text))
            if sections:
                return {"source": "openai", "model": model, "sections": sections}
        except Exception as exc:  # noqa: BLE001
            errors.append(f"openai: {exc}")

    return {"source": "error", "errors": errors, "sections": []}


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
