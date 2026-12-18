#!/usr/bin/env python3
"""만세력 계산 엔진(manseryeok.js) 검증 스크립트.

기준값
  · 사주(년·월·일·시주) — lunar_python(lunar-javascript의 파이썬 포팅)의 만세력.
    중국 표준시(UTC+8)로 계산된 구현이라 **한국 표준시가 UTC+9인 시기의 값만** 대조합니다.
    1954~61년(UTC+8:30)·서머타임 기간은 이 엔진이 한국 시계를 보정하므로 기준이 맞지 않아
    빼고, 그 구간은 test/verify_phase1.mjs가 IANA tz/국가기록원 규칙과 대조합니다.
  · 음력 — 한국천문연구원(KASI) 음양력 자료(korean_lunar_calendar). 중국 음력과 다릅니다.

준비물
    pip install lunar_python korean-lunar-calendar
    node (18 이상)

실행
    python3 test/verify_manseryeok.py

하는 일
  1) lunar_python으로 정답 11,000여 건을 만든다 (무작위 + 절기 경계 + 대표 사례)
  2) run_cases.mjs 로 JS 엔진에 먹여 년·월·일·시주와 음력 변환 일치율을 본다
  3) 24절기 시각을 lunar_python 표(UT로 환산)와 직접 대조해 최대 오차를 출력한다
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

try:
    from korean_lunar_calendar import KoreanLunarCalendar
except ImportError:
    sys.exit("korean_lunar_calendar가 필요합니다:  pip install korean-lunar-calendar")


def kst_lunar(kst: dt.datetime) -> dict:
    """한국(KASI) 음력 — 양력 날짜만 쓰므로 시각은 관계없다."""
    cal = KoreanLunarCalendar()
    cal.setSolarDate(kst.year, kst.month, kst.day)
    return {
        "year": cal.lunarYear,
        "month": cal.lunarMonth,
        "day": cal.lunarDay,
        "leap": bool(cal.isIntercalation),
    }


DST_WINDOWS = [
    (dt.date(1948, 6, 1), dt.date(1948, 9, 13)),
    (dt.date(1949, 4, 3), dt.date(1949, 9, 11)),
    (dt.date(1950, 4, 1), dt.date(1950, 9, 10)),
    (dt.date(1951, 5, 6), dt.date(1951, 9, 9)),
    (dt.date(1955, 5, 5), dt.date(1955, 9, 9)),
    (dt.date(1956, 5, 20), dt.date(1956, 9, 30)),
    (dt.date(1957, 5, 5), dt.date(1957, 9, 22)),
    (dt.date(1958, 5, 4), dt.date(1958, 9, 21)),
    (dt.date(1959, 5, 3), dt.date(1959, 9, 20)),
    (dt.date(1960, 5, 1), dt.date(1960, 9, 18)),
    (dt.date(1987, 5, 10), dt.date(1987, 10, 11)),
    (dt.date(1988, 5, 8), dt.date(1988, 10, 9)),
]


def korean_offset(d: dt.date) -> float:
    """그 날 시행 중이던 한국 표준시 오프셋(시간). 서머타임은 날짜 단위로만 본다."""
    if d < dt.date(1908, 4, 1):
        return 8 + 27 / 60 + 52 / 3600
    if d <= dt.date(1911, 12, 31):
        return 8.5
    if dt.date(1954, 3, 21) <= d <= dt.date(1961, 8, 9):
        return 8.5
    for start, end in DST_WINDOWS:
        if start <= d < end:
            return 9 + 1
    return 9


def is_reference_safe(kst: dt.datetime) -> bool:
    """중국 표준시 기준값(lunar_python)과 그대로 비교할 수 있는 순간인가."""
    # 1908~1911·1954~1961년(+8:30), 서머타임 기간은 한국 시계가 UTC+9가 아니다.
    return abs(korean_offset(kst.date()) - 9) < 1e-9


def build_cases(seed: int = 20261201) -> tuple[list[dict], int]:
    rng = random.Random(seed)
    dates: list[tuple[int, int, int, int, int]] = []

    start, end = dt.date(1900, 2, 5), dt.date(2050, 12, 20)
    span = (end - start).days
    for _ in range(1200):
        d = start + dt.timedelta(days=rng.randint(0, span))
        dates.append((d.year, d.month, d.day, rng.randint(0, 22), rng.randint(0, 59)))

    # 절기 경계 근처 — 년·월주가 바뀌는 지점을 촘촘히 확인한다
    for year in range(1901, 2050, 7):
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
    skipped = 0
    for (y, m, d, hh, mm) in dates:
        kst = dt.datetime(y, m, d, hh, mm)
        if not is_reference_safe(kst):
            skipped += 1
            continue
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
    return out, skipped


def compare_solar_terms(sample_years=(1901, 1930, 1950, 1967, 1984, 2000, 2026, 2050, 2099)) -> float:
    """JS 엔진의 절기 시각(UT)을 lunar_python 표와 대조한다."""
    node = find_node()
    script = (
        "import { getSolarTerms } from './manseryeok.js';\n"
        "const years = JSON.parse(process.argv[1]);\n"
        "const out = {};\n"
        "for (const y of years) out[y] = getSolarTerms(y).map((t, i) => [i, t.jdUt]);\n"
        "console.log(JSON.stringify(out));\n"
    )
    res = subprocess.run(
        [node, "--input-type=module", "-e", script, json.dumps(list(sample_years))],
        cwd=ROOT, capture_output=True, text=True, check=True,
    )
    got = json.loads(res.stdout)

    # lunar_python의 절기 표는 '전년 동지 ~ 그해 대설' 구간이라, 앞뒤 해 표를 함께 모아
    # 같은 절기(순서) 중 가장 가까운 시각을 기준으로 삼는다. (표 이름은 중국식 간체자)
    simp_order = ["小寒", "大寒", "立春", "雨水", "惊蛰", "春分", "清明", "谷雨", "立夏", "小满",
                  "芒种", "夏至", "小暑", "大暑", "立秋", "处暑", "白露", "秋分", "寒露", "霜降",
                  "立冬", "小雪", "大雪", "冬至"]
    index_of = {name: i for i, name in enumerate(simp_order)}
    epoch = dt.datetime(2000, 1, 1, 12)

    def jd_of(d: dt.datetime) -> float:
        return 2451545.0 + (d - epoch).total_seconds() / 86400.0

    worst = 0.0
    worst_desc = ""
    checked = 0
    for year in sample_years:
        refs: dict[int, list[float]] = {}
        for y2 in (year - 1, year, year + 1):
            table = Solar.fromYmdHms(y2, 6, 1, 12, 0, 0).getLunar().getJieQiTable()
            for name, ref in table.items():
                if not ref or name not in index_of:
                    continue
                # lunar_python 표는 중국 표준시(UTC+8) 벽시계 → UT로
                refs.setdefault(index_of[name], []).append(jd_of(dt.datetime(
                    ref.getYear(), ref.getMonth(), ref.getDay(),
                    ref.getHour(), ref.getMinute(), ref.getSecond(),
                ) - dt.timedelta(hours=8)))
        for row in got[str(year)]:
            idx, jd_ut = row
            if idx not in refs:
                continue
            diff = min((jd_ut - r for r in refs[idx]), key=abs) * 86400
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
    cases, skipped = build_cases()
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f:
        json.dump(cases, f, ensure_ascii=False)
        path = f.name
    print(f"정답 {len(cases)}건 생성 → {path}")
    print(f"한국 표준시가 UTC+9가 아닌 시기(1954~61년·서머타임)라 기준값 대조에서 뺀 날짜: {skipped}건")
    print("   ↑ 그 구간은 test/verify_phase1.mjs가 IANA tz/국가기록원 규칙과 대조합니다.")

    node = find_node()
    res = subprocess.run([node, os.path.join(HERE, "run_cases.mjs"), path], cwd=ROOT)
    compare_solar_terms()
    os.unlink(path)
    sys.exit(res.returncode)


if __name__ == "__main__":
    main()
