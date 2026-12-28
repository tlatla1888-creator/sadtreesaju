"""AI 호출 횟수 점검 — 3단 타로가 1회 호출로 끝나는지, 짧을 때만 보정하는지 확인한다.

실행: python3 test/sim_tarot_stages.py
"""
import io
import json
import os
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


def sections_json(lengths: dict) -> str:
    secs = [
        {"key": k, "title": TITLE.get(k, k), "body": "가" * n}
        for k, n in lengths.items()
    ]
    return json.dumps(
        {"headline": "오늘의 카드와 사주를 한 줄로", "sections": secs},
        ensure_ascii=False,
    )


def paras_json(paras=3, per=200):
    secs = [
        {"key": k, "title": TITLE.get(k, k),
         "paras": ["가" * per for _ in range(paras)]}
        for k in STAGES
    ]
    return json.dumps({"headline": "문단 배열", "sections": secs}, ensure_ascii=False)


def ok_response(lengths=None):
    return {"candidates": [{"content": {"parts": [
        {"text": sections_json(lengths or {k: 600 for k in STAGES})}
    ]}}]}


def http_429(url, body, headers, timeout=None):
    raw = json.dumps({"error": {"code": 429, "status": "RESOURCE_EXHAUSTED",
                                "message": "quota", "details": [{"retryDelay": "30s"}]}})
    raise urllib.error.HTTPError(url, 429, "Too Many Requests", {}, io.BytesIO(raw.encode()))


class Fake:
    """호출마다 무엇을 돌려줄지 정하고, 받은 프롬프트를 기록한다."""

    def __init__(self, answers):
        self.answers = list(answers)
        self.prompts: list[str] = []

    def __call__(self, url, body, headers, timeout=None):
        prompt = body["contents"][0]["parts"][0]["text"]
        self.prompts.append(prompt)
        answer = self.answers[min(len(self.prompts) - 1, len(self.answers) - 1)]
        if answer == "429":
            return http_429(url, body, headers, timeout)
        if callable(answer):
            return answer(prompt)
        return {"candidates": [{"content": {"parts": [{"text": answer}]}}]}


def tarot_payload():
    return {
        "mode": "tarot", "question": "부부 사이 일이 마음에 걸려요", "topicKey": "family",
        "topicLabel": "가족·부부", "modeLabel": "가족·부부",
        "cards": [{"position": "마음", "name": "별", "direction": "정방향"}],
    }


def run(label, fake, expect):
    saju.http_json = fake
    out = saju.generate_tarot(tarot_payload(), saju.TAROT_SYSTEM_PROMPT, time.monotonic() + 50)
    got = [s["key"] for s in out["sections"]]
    lens = out["lengths"]
    checks = [
        got == expect["keys"],
        out["complete"] is expect["complete"],
        bool(out.get("quota")) is expect["quota"],
        out["source"] == expect["source"],
        out["calls"] == expect["calls"],
    ]
    # 429는 키·모델을 바꿔 여러 번 시도하지만, 프롬프트(논리 호출)는 한 번이다.
    if not expect["quota"]:
        checks.append(len(fake.prompts) == expect["calls"])
    if "min_len" in expect:
        checks.append(all(lens.get(k, 0) >= expect["min_len"] for k in got))
    if expect.get("repair"):
        # v83 부터 보정 머리말이 "[다시 쓰기 — 분량 보정 (v83)]" 로 바뀌어 "(v83)" 변형도 인정한다.
        checks.append("[다시 쓰기 — 분량 보정" in fake.prompts[1])
    ok = all(checks)
    print(f"[{'OK ' if ok else 'NG '}] {label}: keys={got} lengths={lens} "
          f"complete={out['complete']} quota={bool(out.get('quota'))} "
          f"calls={out['calls']} actual={len(fake.prompts)} source={out['source']}")
    if not ok and out.get("errors"):
        print("     errors:", out["errors"])
    return ok


def test_modes_once():
    """사주·궁합·오늘 운세도 한 요청에 Gemini를 한 번만 부르는지."""
    modes = [
        ("saju", {"mode": "saju"}, [k for k, _ in saju.SECTION_KEYS]),
        ("gunghap", {"mode": "gunghap", "people": [{}, {}], "gunghap": {}},
         [k for k, _ in saju.GUNGHAP_SECTION_KEYS]),
        ("today", {"mode": "today"}, [k for k, _ in saju.TODAY_SECTION_KEYS]),
    ]
    results = []
    for label, payload, keys in modes:
        fake = Fake([sections_json({k: 300 for k in keys})])
        saju.http_json = fake
        out = saju.generate(dict(payload))
        ok = len(fake.prompts) == 1 and out.get("source") == "gemini" and len(out["sections"]) == len(keys)
        print(f"[{'OK ' if ok else 'NG '}] {label}: gemini calls={len(fake.prompts)} "
              f"sections={len(out['sections'])} source={out.get('source')}")
        results.append(ok)
    return all(results)


def main():
    results = [
        # v94 — 최소 기준 TAROT_MIN_CHARS 500(목표 620~800)에 맞춰 600자·min_len 500 으로 올림
        run("세 단 모두 600자 · 1회 호출",
            Fake([sections_json({k: 600 for k in STAGES})]),
            {"keys": list(STAGES), "complete": True, "quota": False, "source": "gemini",
             "calls": 1, "min_len": 500}),
        run("paras(문단 배열) 3개×200자 → body로 이어 붙임",
            Fake([paras_json()]),
            {"keys": list(STAGES), "complete": True, "quota": False, "source": "gemini",
             "calls": 1, "min_len": 600}),
        run("첫 답이 300자로 짧음 → 보정 1회",
            Fake([sections_json({k: 300 for k in STAGES}),
                  sections_json({k: 600 for k in STAGES})]),
            {"keys": list(STAGES), "complete": True, "quota": False, "source": "gemini",
             "calls": 2, "min_len": 500, "repair": True}),
        run("첫 답에 step이 빠짐 → 보정 1회",
            Fake([sections_json({"mirror": 600, "weather": 600}),
                  sections_json({k: 600 for k in STAGES})]),
            {"keys": list(STAGES), "complete": True, "quota": False, "source": "gemini",
             "calls": 2, "min_len": 500, "repair": True}),
        run("전부 한도(429) → 빈 답 + quota",
            Fake(["429"]),
            {"keys": [], "complete": False, "quota": True, "source": "error", "calls": 1}),
        run("한도 뒤에는 보정하지 않음", Fake(["429", "429"]),
            {"keys": [], "complete": False, "quota": True, "source": "error", "calls": 1}),
    ]
    results.append(test_modes_once())
    print("ALL OK" if all(results) else "SOME FAILED")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
