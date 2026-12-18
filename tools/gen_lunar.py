#!/usr/bin/env python3
"""lunar-table.js + lunar-convert.js 생성 스크립트.

한국천문연구원(KASI) 음양력 자료를 담은 korean-lunar-calendar(1900~2050)에서
음력 월 크기를 뽑아 **두 파일의 표를 한 번에** 만든다. 두 파일은 같은 표를
써야 하므로(첫 화면 lunar-convert.js, 만세력 lunar-table.js) 이 스크립트가
단일 진실 공급원이다.

    pip install korean-lunar-calendar
    python3 tools/gen_lunar.py

Each entry packs one lunar year:
  value = leapMonth | (bigMask << 4) | (leapMonthIsBig ? 1 << 16 : 0)
  bigMask bit (12 - m) is set when lunar month m has 30 days.
"""
import os

from korean_lunar_calendar import KoreanLunarCalendar

START, END = 1900, 2050
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TABLE_OUT = os.path.join(ROOT, "lunar-table.js")
CONVERT_OUT = os.path.join(ROOT, "lunar-convert.js")

COMMON_NOTE = (
    " * 값의 출처: 한국천문연구원(KASI) 음양력 자료(korean-lunar-calendar 0.4.0, 1900~2050).\n"
    " * 중국 음력(lunar_python·sxtwl)과는 윤달 위치와 초하루가 다른 달이 있습니다\n"
    " * (2012년 윤3월·중국 윤4월, 2017년 윤5월·중국 윤6월).\n"
)


def safe_set_lunar(year, month, day, leap):
    cal = KoreanLunarCalendar()
    return cal.setLunarDate(year, month, day, leap)


def year_info(year):
    """(윤달번호, 큰달 비트마스크, 윤달이 큰달인지)"""
    leap = 0
    for month in range(1, 13):
        if safe_set_lunar(year, month, 1, True):
            leap = month
            break
    big_mask = 0
    for month in range(1, 13):
        if safe_set_lunar(year, month, 30, False):
            big_mask |= 1 << (12 - month)
    leap_big = 0
    if leap and safe_set_lunar(year, leap, 30, True):
        leap_big = 1
    return leap, big_mask, leap_big


def build_rows():
    rows = []
    for year in range(START, END + 1):
        leap, big_mask, leap_big = year_info(year)
        # 2050년 음력 12월만 KASI 자료 범위(양력 2050-12-31) 밖이다.
        # 양력 2051-01-13 삭 ~ 2051-02-10 (다음 삭 2051-02-11) → 29일
        if year == END:
            leap_2050 = leap
            if leap_2050 != 12:
                big_mask &= ~(1 << (12 - 12))
        rows.append(leap | (big_mask << 4) | (leap_big << 16))
    return rows


def hex_lines(rows):
    lines = []
    for i in range(0, len(rows), 10):
        chunk = ", ".join(f"0x{v:05x}" for v in rows[i:i + 10])
        lines.append("  " + chunk + ",")
    return "\n".join(lines)


def write_table(rows):
    head = (
        "/* 한국 음력 월 크기 테이블 (1900~2050)\n"
        " *\n"
        + COMMON_NOTE +
        " * 2050년 음력 12월만 KASI 자료 범위(양력 2050-12-31) 밖이라\n"
        " * 삭(2051-01-13 ~ 2051-02-10)을 계산해 29일로 채웠습니다.\n"
        " *\n"
        " * value = 윤달번호(0이면 윤달 없음) | (큰달 비트마스크 << 4) | (윤달이 큰달이면 1 << 16)\n"
        " * 큰달 비트마스크의 (12 - m)번 비트가 1이면 음력 m월이 30일까지 있음.\n"
        " * ※ lunar-convert.js(첫 화면용)의 표와 반드시 같아야 합니다 — tools/gen_lunar.py가 둘을 함께 씁니다.\n"
        " */\n"
        f"export const LUNAR_TABLE_START = {START};\n"
        f"export const LUNAR_TABLE_END = {END};\n"
        "export const LUNAR_INFO = [\n"
    )
    tail = (
        "];\n\n"
        "// 1900-01-31 = 음력 1900년 1월 1일 (양력 기준 시작일)\n"
        "export const LUNAR_EPOCH_SOLAR = { year: 1900, month: 1, day: 31 };\n"
    )
    with open(TABLE_OUT, "w", encoding="utf-8") as f:
        f.write(head + hex_lines(rows) + "\n" + tail)


def write_convert(rows):
    head = (
        "/* 음력 ↔ 양력 변환 — 첫 화면(2단계 · 사주 연결)의 양력/음력 입력용.\n"
        " *\n"
        " * 값은 lunar-table.js(모듈)와 같은 표를 그대로 옮겨 적은 것이다. 만세력(manseryeok.js)은\n"
        " * 모듈이라 문서를 다 읽은 뒤에야 실행되므로, 문서를 읽는 도중에 그려지는 2단계 폼에서도\n"
        " * 곧바로 쓸 수 있게 같은 표를 여기에 한 벌 둔다. 표를 고칠 때는 두 파일을 함께 고친다\n"
        " * (tools/gen_lunar.py가 두 파일의 표를 같은 KASI 자료로 다시 만든다).\n"
        " *\n"
        + COMMON_NOTE +
        " *\n"
        " * value = 윤달번호(0이면 윤달 없음) | (큰달 비트마스크 << 4) | (윤달이 큰달이면 1 << 16)\n"
        " */\n"
        "var LunarConvert = (function(){\n"
        '  "use strict";\n'
        f"  var START = {START};\n"
        f"  var END = {END};\n"
        "  var INFO = [\n"
    )
    body = r"""
  ];
  /* 1900-01-31 = 음력 1900년 1월 1일 */
  var EPOCH = { year: 1900, month: 1, day: 31 };

  function infoOf(year){
    var i = year - START;
    if (i < 0 || i > END - START || !INFO[i]) return 0;
    return INFO[i];
  }
  function leapMonthOf(year){ return infoOf(year) & 0xf; }
  function monthDays(year, month, leap){
    var v = infoOf(year);
    if (!v) return 0;
    if (leap) return (v & 0x10000) ? 30 : 29;
    return (v & (0x10000 >> month)) ? 30 : 29;
  }
  function yearDays(year){
    var v = infoOf(year);
    if (!v) return 0;
    var sum = 348, mask = 0x8000, i;   /* 29일 × 12달 */
    for (i = 0; i < 12; i++){ if (v & mask) sum += 1; mask >>= 1; }
    if (leapMonthOf(year)) sum += (v & 0x10000) ? 30 : 29;
    return sum;
  }
  function julianDay(y, m, d){
    var a = Math.floor((14 - m) / 12);
    var yy = y + 4800 - a;
    var mm = m + 12 * a - 3;
    return d + Math.floor((153 * mm + 2) / 5) + 365 * yy
      + Math.floor(yy / 4) - Math.floor(yy / 100) + Math.floor(yy / 400) - 32045;
  }
  function fromJulian(jd){
    var a = jd + 32044, b = Math.floor((4 * a + 3) / 146097), c = a - Math.floor(146097 * b / 4);
    var d = Math.floor((4 * c + 3) / 1461), e = c - Math.floor(1461 * d / 4);
    var m = Math.floor((5 * e + 2) / 153);
    return {
      day: e - Math.floor((153 * m + 2) / 5) + 1,
      month: m + 3 - 12 * Math.floor(m / 10),
      year: 100 * b + d - 4800 + Math.floor(m / 10)
    };
  }

  /* 음력 → 양력. 없는 날짜(그 해에 윤달이 없거나 29일까지인 달의 30일)면 null. */
  function toSolar(y, m, d, leap){
    if (!infoOf(y) || m < 1 || m > 12 || d < 1) return null;
    if (leap && leapMonthOf(y) !== m) return null;
    if (d > monthDays(y, m, !!leap)) return null;
    var offset = 0, yy, mm;
    for (yy = START; yy < y; yy++) offset += yearDays(yy);
    for (mm = 1; mm < m; mm++){
      offset += monthDays(y, mm, false);
      if (leapMonthOf(y) === mm) offset += monthDays(y, mm, true);
    }
    if (leap) offset += monthDays(y, m, false);
    offset += d - 1;
    return fromJulian(julianDay(EPOCH.year, EPOCH.month, EPOCH.day) + offset);
  }

  /* 양력 → 음력. 범위(1900-01-31 ~ 2050-12-31)를 벗어나면 null. */
  function toLunar(y, m, d){
    var offset = Math.round(julianDay(y, m, d) - julianDay(EPOCH.year, EPOCH.month, EPOCH.day));
    if (offset < 0) return null;
    var year = START, days;
    while (year <= END){
      days = yearDays(year);
      if (offset < days) break;
      offset -= days;
      year++;
    }
    if (year > END) return null;
    var month = 1, leap = false, len;
    while (true){
      len = monthDays(year, month, leap);
      if (!len) return null;
      if (offset < len) break;
      offset -= len;
      if (!leap && leapMonthOf(year) === month) leap = true;
      else { leap = false; month++; }
      if (month > 12) return null;
    }
    return { year: year, month: month, day: offset + 1, isLeapMonth: leap };
  }

  return { toSolar: toSolar, toLunar: toLunar, monthDays: monthDays, leapMonth: leapMonthOf,
           START: START, END: END };
})();
"""
    with open(CONVERT_OUT, "w", encoding="utf-8") as f:
        f.write(head + hex_lines(rows) + body)


def main():
    rows = build_rows()
    write_table(rows)
    write_convert(rows)
    print("wrote", TABLE_OUT, "and", CONVERT_OUT, "years", len(rows))


if __name__ == "__main__":
    main()
