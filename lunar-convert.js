/* 음력 ↔ 양력 변환 — 첫 화면(2단계 · 사주 연결)의 양력/음력 입력용.
 *
 * 값은 lunar-table.js(모듈)와 같은 표를 그대로 옮겨 적은 것이다. 만세력(manseryeok.js)은
 * 모듈이라 문서를 다 읽은 뒤에야 실행되므로, 문서를 읽는 도중에 그려지는 2단계 폼에서도
 * 곧바로 쓸 수 있게 같은 표를 여기에 한 벌 둔다. 표를 고칠 때는 두 파일을 함께 고친다
 * (tools/gen_lunar.py가 두 파일의 표를 같은 KASI 자료로 다시 만든다).
 *
 * 값의 출처: 한국천문연구원(KASI) 음양력 자료(korean-lunar-calendar 0.4.0, 1900~2050).
 * 중국 음력(lunar_python·sxtwl)과는 윤달 위치와 초하루가 다른 달이 있습니다
 * (2012년 윤3월·중국 윤4월, 2017년 윤5월·중국 윤6월).
 *
 * value = 윤달번호(0이면 윤달 없음) | (큰달 비트마스크 << 4) | (윤달이 큰달이면 1 << 16)
 */
var LunarConvert = (function(){
  "use strict";
  var START = 1900;
  var END = 2050;
  var INFO = [
  0x04bd8, 0x04ae0, 0x0a570, 0x054d5, 0x0d260, 0x0d950, 0x16554, 0x056a0, 0x09ad0, 0x055d2,
  0x04ae0, 0x0a5b6, 0x0a4d0, 0x0d250, 0x0da95, 0x0b550, 0x056a0, 0x0ada2, 0x095d0, 0x04bb7,
  0x049b0, 0x0a4b0, 0x0b4b5, 0x06a90, 0x0ad40, 0x0bb54, 0x02b60, 0x095b0, 0x05372, 0x04970,
  0x06566, 0x0e4a0, 0x0ea50, 0x16a95, 0x05b50, 0x02b60, 0x18ae3, 0x092e0, 0x1c8d7, 0x0c950,
  0x0d4a0, 0x1d8a6, 0x0b690, 0x056d0, 0x125b4, 0x025d0, 0x092d0, 0x0d2b2, 0x0a950, 0x0d557,
  0x0b4a0, 0x0b550, 0x15555, 0x04db0, 0x025b0, 0x18573, 0x052b0, 0x0a9b8, 0x06950, 0x06aa0,
  0x0aea6, 0x0ab50, 0x04b60, 0x0aae4, 0x0a570, 0x05270, 0x07263, 0x0d950, 0x06b57, 0x056a0,
  0x09ad0, 0x04dd5, 0x04ae0, 0x0a4e0, 0x0d4d4, 0x0d250, 0x0d598, 0x0b540, 0x0d6a0, 0x195a6,
  0x095b0, 0x049b0, 0x0a9b4, 0x0a4b0, 0x0b27a, 0x06a50, 0x06d40, 0x0b756, 0x02b60, 0x095b0,
  0x04b75, 0x04970, 0x064b0, 0x074a3, 0x0ea50, 0x06d98, 0x05ad0, 0x02b60, 0x096e5, 0x092e0,
  0x0c960, 0x0e954, 0x0d4a0, 0x0da50, 0x07552, 0x056c0, 0x0abb7, 0x025d0, 0x092d0, 0x0cab5,
  0x0a950, 0x0b4a0, 0x1b4a3, 0x0b550, 0x055d9, 0x04ba0, 0x0a5b0, 0x05575, 0x052b0, 0x0a950,
  0x0b954, 0x06aa0, 0x0ad50, 0x06b52, 0x04b60, 0x0a6e6, 0x0a570, 0x05270, 0x06a65, 0x0d930,
  0x05aa0, 0x0b6a3, 0x096d0, 0x04afb, 0x04ae0, 0x0a4d0, 0x1d0d6, 0x0d250, 0x0d520, 0x0dd45,
  0x0b6a0, 0x096d0, 0x055b2, 0x049b0, 0x0a577, 0x0a4b0, 0x0b250, 0x1b255, 0x06d40, 0x0ada0,
  0x18b43,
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
