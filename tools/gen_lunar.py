#!/usr/bin/env python3
"""lunar-table.js 생성 스크립트 — lunar_python의 LunarYear 데이터에서 음력 월 크기를 뽑는다.

    pip install lunar_python
    python3 tools/gen_lunar.py


Each entry packs one lunar year:
  value = leapMonth | (bigMask << 4) | (leapMonthIsBig ? 1 << 16 : 0)
  bigMask bit (12 - m) is set when lunar month m has 30 days.
"""
import os

from lunar_python import LunarYear

START, END = 1900, 2100
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lunar-table.js")


def year_info(year):
    y = LunarYear.fromYear(year)
    months = [m for m in y.getMonths() if m.getYear() == year]
    leap = y.getLeapMonth()
    big_mask = 0
    leap_big = 0
    for m in months:
        num = m.getMonth()
        cnt = m.getDayCount()
        if num < 0:  # leap month is stored with a negative number
            if cnt == 30:
                leap_big = 1
        else:
            if cnt == 30:
                big_mask |= 1 << (12 - num)
    return leap, big_mask, leap_big


def main():
    rows = []
    for year in range(START, END + 1):
        leap, big_mask, leap_big = year_info(year)
        value = leap | (big_mask << 4) | (leap_big << 16)
        rows.append(value)

    lines = []
    lines.append("/* 음력 월 크기 테이블 (1900~2100)")
    lines.append(" * lunar_python(lunar_javascript 포팅)의 LunarYear 데이터에서 기계적으로 생성.")
    lines.append(" * value = 윤달번호(0이면 윤달 없음) | (큰달 비트마스크 << 4) | (윤달이 큰달이면 1 << 16)")
    lines.append(" * 큰달 비트마스크의 (12 - m)번 비트가 1이면 음력 m월이 30일까지 있음.")
    lines.append(" */")
    lines.append(f"export const LUNAR_TABLE_START = {START};")
    lines.append("export const LUNAR_INFO = [")
    for i in range(0, len(rows), 10):
        chunk = ", ".join(f"0x{v:05x}" for v in rows[i:i + 10])
        lines.append("  " + chunk + ",")
    lines.append("];")
    lines.append("")
    lines.append("// 1900-01-31 = 음력 1900년 1월 1일 (양력 기준 시작일)")
    lines.append("export const LUNAR_EPOCH_SOLAR = { year: 1900, month: 1, day: 31 };")
    lines.append("")

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print("wrote", OUT, os.path.getsize(OUT), "bytes", "years", len(rows))


if __name__ == "__main__":
    main()
