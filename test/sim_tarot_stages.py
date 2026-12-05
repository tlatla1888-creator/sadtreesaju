"""generate_tarot 점검 — Gemini 응답을 흉내 내어 세 단 채움/부분/한도 상황을 확인한다.

실행: python3 test/sim_tarot_stages.py
"""
import io
import json
import os
import re
import sys
import time
import urllib.error

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "api"))
import saju  # noqa: E402

os.environ["GEMINI_API_KEY"] = "fake-key-1"
os.environ["GEMINI_API_KEY_2"] = "fake-key-2"
os.environ["GEMINI_API_KEY_3"] = "fake-key-3"
os.environ.pop("OPENAI_API_KEY", None)

STAGES = ("mirror", "weather", "step")
TITLE = {k: t for k, t in saju.TAROT_SECTION_KEYS}
BODY = "가" * 620


def stage_of(prompt: str) -> str:
    for stage in STAGES:
        if f"[이번 답 — {stage} 단 하나만]" in prompt:
            return stage
    return ""


def fake_ok(url, body, headers, timeout=None):
    prompt = body["contents"][0]["parts"][0]["text"]
    stage = stage_of(prompt)
    payload = {
        "headline": "오늘의 카드와 사주를 한 줄로",
        "sections": [{"key": stage, "title": TITLE.get(stage, stage), "body": BODY}],
    }
    return {"candidates": [{"content": {"parts": [{"text": json.dumps(payload, ensure_ascii=False)}]}}]}


def fake_429(url, body, headers, timeout=None):
    raw = json.dumps({"error": {"code": 429, "status": "RESOURCE_EXHAUSTED",
                                "message": "quota", "details": [{"retryDelay": "30s"}]}})
    raise urllib.error.HTTPError(url, 429, "Too Many Requests", {}, io.BytesIO(raw.encode()))


def run(label, handler, expect):
    saju.http_json = handler
    payload = {"mode": "tarot", "question": "부부 사이 일이 마음에 걸려요", "topicKey": "family",
               "topicLabel": "가족·부부", "modeLabel": "가족·부부",
               "cards": [{"position": "마음", "name": "별", "direction": "정방향"}]}
    out = saju.generate_tarot(payload, saju.TAROT_SYSTEM_PROMPT, time.monotonic() + 50)
    got = [s["key"] for s in out["sections"]]
    ok = (got == expect["keys"] and out["complete"] is expect["complete"]
          and bool(out.get("quota")) is expect["quota"] and out["source"] == expect["source"])
    print(f"[{'OK ' if ok else 'NG '}] {label}: keys={got} complete={out['complete']} "
          f"quota={bool(out.get('quota'))} calls={out['calls']} source={out['source']}")
    return ok


def partial_handler(fail_stage, code=429):
    def handler(url, body, headers, timeout=None):
        prompt = body["contents"][0]["parts"][0]["text"]
        if stage_of(prompt) == fail_stage:
            if code == 429:
                return fake_429(url, body, headers, timeout)
            return fake_ok(url, body, headers, timeout)
        return fake_ok(url, body, headers, timeout)
    return handler


def main():
    results = [
        run("세 단 모두 옴", fake_ok, {"keys": list(STAGES), "complete": True,
                                     "quota": False, "source": "gemini"}),
        run("②가 한도로 막힘 → ①③만", partial_handler("weather"),
            {"keys": ["mirror", "step"], "complete": False, "quota": True, "source": "gemini"}),
        run("전부 한도 → 빈 답 + quota", fake_429,
            {"keys": [], "complete": False, "quota": True, "source": "error"}),
    ]
    print("ALL OK" if all(results) else "SOME FAILED")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
