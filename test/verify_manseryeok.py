#!/usr/bin/env python3
"""만세력 계산 엔진(manseryeok.js) 검증 스크립트.

기준값은 lunar_python — lunar-javascript의 파이썬 포팅이며, 24절기 표와
음양력 변환을 이미 담고 있는 검증된 구현입니다.

준비물
    pip install lunar_python
    node (18 이상)

실행
    cd saju-web
    python3 test/verify_manseryeok.py

하는 일
  1) lunar_python으로 정답 11,000여 건을 만든다 (무작위 + 절기 경계 + 대표 사례)
  2) run_cases.mjs 로 JS 엔진에 먹여 년·월·일·시주와 음력 변환 일치율을 본다
  3) 24절기 시각을 lunar_python 표와 직접 대조해 최대 오차를 출력한다
"""
from __future__ import annotations

import datetime as dt
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

try:
    from lunar_python import Solar
except ImportError:
    sys.exit("lunar_python이 필요합니다:  pip install lunar_python")


def kst_lunar(kst: dt.datetime) -> dict:
    l2 = Solar.fromYmdHms(kst.year, kst.month, kst.day, 12, 0, 0).getLunar()
    return {
        "year": l2.getYear(),
        "month": abs(l2.getMonth()),
        "day": l2.getDay(),
        "leap": l2.getMonth() < 0,
    }


def build_cases(seed: int = 20261201) -> list[dict]:
    rng = random.Random(seed)
    dates: list[tuple[int, int, int, int, int]] = []

    start, end = dt.date(1900, 2, 5), dt.date(2100, 11, 30)
    span = (end - start).days
    for _ in range(1200):
        d = start + dt.timedelta(days=rng.randint(0, span))
        dates.append((d.year, d.month, d.day, rng.randint(0, 22), rng.randint(0, 59)))

    # 절기 경계 근처 — 년·월주가 바뀌는 지점을 촘촘히 확인한다
    for year in range(1901, 2100, 7):
        for month in range(1, 13):
            for day in (4, 5, 6, 7, 8, 20):
                try:
                    d = dt.date(year, month, day)
                except ValueError:
                    continue
                for hh, mm in ((0, 0), (6, 30), (12, 0), (18, 30), (22, 45)):
                    dates.append((d.year, d.month, d.day, hh, mm))

    # 대표 사례
    dates += [
        (1967, 3, 8, 12, 0), (1967, 3, 8, 0, 30), (1967, 3, 8, 21, 30),
        (1967, 2, 4, 12, 0), (1967, 2, 5, 12, 0), (1984, 2, 4, 12, 0),
        (2000, 1, 1, 0, 0), (1949, 10, 1, 15, 0), (2026, 6, 21, 12, 0),
        (2026, 12, 21, 12, 0), (1950, 6, 25, 12, 0), (2025, 12, 25, 9, 0),
    ]

    out = []
    for (y, m, d, hh, mm) in dates:
        kst = dt.datetime(y, m, d, hh, mm)
        bj = kst - dt.timedelta(hours=1)  # 같은 순간을 중국 표준시로 옮긴다
        l = Solar.fromYmdHms(bj.year, bj.month, bj.day, bj.hour, bj.minute, 0).getLunar()
        ec = l.getEightChar()
        ec.setSect(1)  # 조자시: 밤 11시 이후는 다음 날 일진
        out.append({
            "kst": kst.isoformat(timespec="minutes"),
            "year": y, "month": m, "day": d, "hour": hh, "minute": mm,
            "gzYear": ec.getYear(), "gzMonth": ec.getMonth(),
            "gzDay": ec.getDay(), "gzTime": ec.getTime(),
            # 시주는 그 곳의 벽시계로 정해지므로 KST 시각으로 따로 구한다
            "gzTimeKst": Solar.fromYmdHms(y, m, d, hh, mm, 0).getLunar().getEightChar().getTime(),
            "lunar": kst_lunar(kst),
        })
    return out


def compare_solar_terms(sample_years=(1901, 1930, 1950, 1967, 1984, 2000, 2026, 2050, 2099)) -> float:
    """JS 엔진의 절기 시각을 lunar_python 표(중국 표준시)와 대조한다."""
    node = find_node()
    script = (
        "import { getSolarTerms } from './manseryeok.js';\n"
        "const years = JSON.parse(process.argv[1]);\n"
        "const out = {};\n"
        "for (const y of years) out[y] = getSolarTerms(y).map((t, i) => "
        "{const k=t.kst; return [i, k.year, k.month, k.day, k.hour, k.minute, k.second];});\n"
        "console.log(JSON.stringify(out));\n"
    )
    res = subprocess.run(
        [node, "--input-type=module", "-e", script, json.dumps(list(sample_years))],
        cwd=ROOT, capture_output=True, text=True, check=True,
    )
    got = json.loads(res.stdout)

    # lunar_python의 절기 표는 '전년 동지 ~ 그해 대설' 구간이라, 앞뒤 해 표를 함께 모아
    # 같은 절기(순서) 중 가장 가까운 시각을 기준으로 삼는다.
    # (표의 이름은 중국식 간체자라서 순서로 맞춘다.)
    simp_order = ["小寒", "大寒", "立春", "雨水", "惊蛰", "春分", "清明", "谷雨", "立夏", "小满",
                  "芒种", "夏至", "小暑", "大暑", "立秋", "处暑", "白露", "秋分", "寒露", "霜降",
                  "立冬", "小雪", "大雪", "冬至"]
    index_of = {name: i for i, name in enumerate(simp_order)}

    worst = 0.0
    worst_desc = ""
    checked = 0
    for year in sample_years:
        refs: dict[int, list[dt.datetime]] = {}
        for y2 in (year - 1, year, year + 1):
            table = Solar.fromYmdHms(y2, 6, 1, 12, 0, 0).getLunar().getJieQiTable()
            for name, ref in table.items():
                if not ref or name not in index_of:
                    continue
                refs.setdefault(index_of[name], []).append(dt.datetime(
                    ref.getYear(), ref.getMonth(), ref.getDay(),
                    ref.getHour(), ref.getMinute(), ref.getSecond()))
        for row in got[str(year)]:
            idx, y, mo, d, h, mi, s = row
            if idx not in refs:
                continue
            mine = dt.datetime(y, mo, d, h, mi, s) - dt.timedelta(hours=1)  # 중국 표준시로
            diff = min(((mine - r).total_seconds() for r in refs[idx]), key=abs)
            checked += 1
            if abs(diff) > abs(worst):
                worst, worst_desc = diff, f"{year} {simp_order[idx]}"
    print(f"24절기 {checked}건 대조")
    print(f"24절기 시각 최대 오차: {worst:+.0f}초 ({worst_desc})")
    return worst


def find_node() -> str:
    for candidate in (os.environ.get("NODE"), shutil.which("node")):
        if candidate and os.path.exists(candidate):
            return candidate
    sys.exit("node를 찾지 못했습니다. NODE 환경변수에 node 경로를 넣어 주세요.")


def main() -> None:
    cases = build_cases()
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f:
        json.dump(cases, f, ensure_ascii=False)
        path = f.name
    print(f"정답 {len(cases)}건 생성 → {path}")

    node = find_node()
    res = subprocess.run([node, os.path.join(HERE, "run_cases.mjs"), path], cwd=ROOT)
    compare_solar_terms()
    os.unlink(path)
    sys.exit(res.returncode)


if __name__ == "__main__":
    main()
