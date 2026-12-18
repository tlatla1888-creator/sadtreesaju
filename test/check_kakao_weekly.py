"""test/check_kakao_weekly.py — api/kakao_weekly.py 자체 점검

    python3 test/check_kakao_weekly.py

1) 일진 계산 앵커 (manseryeok.js와 같은 율리우스일 기준)
2) 카카오 스킬 요청 4가지의 응답 규격(version 2.0 · outputs 1~3 · quickReplies ≤10 · 글자 수)
"""

import importlib.util
import json
import os
import sys
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("kakao_weekly", os.path.join(ROOT, "api", "kakao_weekly.py"))
kw = importlib.util.module_from_spec(spec)
spec.loader.exec_module(kw)

failures = []


def check(label, got, want):
    if got != want:
        failures.append(f"{label}: got {got!r}, want {want!r}")


# 1) 일진 앵커
check("1949-10-01", kw.day_pillar(date(1949, 10, 1))["ganji"], "갑자")
check("1967-03-08", kw.day_pillar(date(1967, 3, 8))["ganji"], "신미")
check("2000-01-01", kw.day_pillar(date(2000, 1, 1))["ganji"], "무오")

# 앵커 날짜의 띠 관계 — 2026-12-03은 해(亥)일 → 양띠(未)와 삼합, 12-05는 축(丑)일 → 충
check("12/3 양띠", kw.relation_of(7, kw.day_pillar(date(2026, 12, 3))["branch"]), "samhap")
check("12/5 양띠", kw.relation_of(7, kw.day_pillar(date(2026, 12, 5))["branch"]), "chung")
check("12/10 양띠", kw.relation_of(7, kw.day_pillar(date(2026, 12, 10))["branch"]), "yukhap")

# 1-2) 입춘 기준 띠 — 1/1~입춘 전 출생자는 전년 띠 (1967 입춘 = 2/4)
check("1967-01-15 말띠", kw.branch_from_date(1967, 1, 15), 6)
check("1967-02-03 말띠", kw.branch_from_date(1967, 2, 3), 6)
check("1967-02-04 양띠", kw.branch_from_date(1967, 2, 4), 7)
check("1967-03-08 양띠", kw.branch_from_date(1967, 3, 8), 7)
check("연도만 주면 연도 띠", kw.branch_from_date(1967), 7)
check("1966-01-22 뱀띠(입춘 전)", kw.branch_from_date(1966, 1, 22), 5)
check("연도만", kw.branch_from_year(1967), 7)

res = kw.build_response({"userRequest": {"utterance": "1967년 1월 15일 생일이에요"}})
text = res["template"]["outputs"][0]["simpleText"]["text"]
if "말띠" not in text:
    failures.append(f"1967-01-15 응답이 말띠가 아님: {text.splitlines()[0]}")
res = kw.build_response({"userRequest": {"utterance": "1967년 3월 8일"}})
text = res["template"]["outputs"][0]["simpleText"]["text"]
if "양띠" not in text:
    failures.append(f"1967-03-08 응답이 양띠가 아님: {text.splitlines()[0]}")

# 2) 응답 규격
for utterance in ("1967", "양띠", "1988년생", "그냥 안녕하세요", "양띠 자세히", "다음주 쥐띠"):
    res = kw.build_response({"userRequest": {"utterance": utterance}})
    tag = f"[{utterance}]"
    check(tag + " version", res.get("version"), "2.0")
    outputs = res["template"].get("outputs", [])
    if not 1 <= len(outputs) <= 3:
        failures.append(f"{tag} outputs {len(outputs)}")
    quick = res["template"].get("quickReplies", [])
    if len(quick) > 10:
        failures.append(f"{tag} quickReplies {len(quick)}")
    for q in quick:
        if len(q.get("label", "")) > 14:
            failures.append(f"{tag} quickReply label too long: {q['label']}")
        if q.get("action") not in ("message", "block"):
            failures.append(f"{tag} quickReply action {q.get('action')}")
    for out in outputs:
        if "simpleText" in out:
            text = out["simpleText"]["text"]
            if not text or len(text) > 1000:
                failures.append(f"{tag} simpleText len {len(text)}")
        if "basicCard" in out:
            card = out["basicCard"]
            if len(card.get("description", "")) > 230:
                failures.append(f"{tag} basicCard description len {len(card.get('description', ''))}")
            if len(card.get("title", "")) > 50:
                failures.append(f"{tag} basicCard title too long")
            if "thumbnail" not in card:
                failures.append(f"{tag} basicCard thumbnail missing")
            for b in card.get("buttons", []):
                if len(b.get("label", "")) > 14:
                    failures.append(f"{tag} button label too long: {b['label']}")
    size = len(json.dumps(res, ensure_ascii=False).encode("utf-8"))
    if size > 30720:
        failures.append(f"{tag} response size {size}")
    print(f"{tag} ok — {size} bytes")
    print(outputs[0]["simpleText"]["text"])
    print("-" * 50)

if failures:
    print("실패:")
    for f in failures:
        print(" -", f)
    sys.exit(1)
print("모두 통과")
