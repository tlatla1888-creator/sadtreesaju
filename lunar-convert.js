/* 음력 ↔ 양력 변환 — 첫 화면(2단계 · 사주 연결)의 양력/음력 입력용.
 *
 * 값은 lunar-table.js(모듈)와 같은 표를 그대로 옮겨 적은 것이다. 만세력(manseryeok.js)은
 * 모듈이라 문서를 다 읽은 뒤에야 실행되므로, 문서를 읽는 도중에 그려지는 2단계 폼에서도
 * 곧바로 쓸 수 있게 같은 표를 여기에 한 벌 둔다. 표를 고칠 때는 두 파일을 함께 고친다.
 *
 * value = 윤달번호(0이면 윤달 없음) | (큰달 비트마스크 << 4) | (윤달이 큰달이면 1 << 16)
 */
var LunarConvert = (function(){
  "use strict";
  var START = 1900;
  var INFO = [
    0x04bd8, 0x04ae0, 0x0a570, 0x054d5, 0x0d260, 0x0d950, 0x16554, 0x056a0, 0x09ad0, 0x055d2,
    0x04ae0, 0x0a5b6, 0x0a4d0, 0x0d250, 0x1d255, 0x0b540, 0x0d6a0, 0x0ada2, 0x095b0, 0x14977,
    0x04970, 0x0a4b0, 0x0b4b5, 0x06a50, 0x06d40, 0x1ab54, 0x02b60, 0x09570, 0x052f2, 0x04970,
    0x06566, 0x0d4a0, 0x0ea50, 0x16a95, 0x05ad0, 0x02b60, 0x186e3, 0x092e0, 0x1c8d7, 0x0c950,
    0x0d4a0, 0x1d8a6, 0x0b550, 0x056a0, 0x1a5b4, 0x025d0, 0x092d0, 0x0d2b2, 0x0a950, 0x0b557,
    0x06ca0, 0x0b550, 0x15355, 0x04da0, 0x0a5b0, 0x14573, 0x052b0, 0x0a9a8, 0x0e950, 0x06aa0,
    0x0aea6, 0x0ab50, 0x04b60, 0x0aae4, 0x0a570, 0x05260, 0x0f263, 0x0d950, 0x05b57, 0x056a0,
    0x096d0, 0x04dd5, 0x04ad0, 0x0a4d0, 0x0d4d4, 0x0d250, 0x0d558, 0x0b540, 0x0b6a0, 0x195a6,
    0x095b0, 0x049b0, 0x0a974, 0x0a4b0, 0x0b27a, 0x06a50, 0x06d40, 0x0af46, 0x0ab60, 0x09570,
    0x04af5, 0x04970, 0x064b0, 0x074a3, 0x0ea50, 0x06b58, 0x05ac0, 0x0ab60, 0x096d5, 0x092e0,
    0x0c960, 0x0d954, 0x0d4a0, 0x0da50, 0x07552, 0x056a0, 0x0abb7, 0x025d0, 0x092d0, 0x0cab5,
    0x0a950, 0x0b4a0, 0x0baa4, 0x0ad50, 0x055d9, 0x04ba0, 0x0a5b0, 0x15176, 0x052b0, 0x0a930,
    0x07954, 0x06aa0, 0x0ad50, 0x05b52, 0x04b60, 0x0a6e6, 0x0a4e0, 0x0d260, 0x0ea65, 0x0d530,
    0x05aa0, 0x076a3, 0x096d0, 0x04afb, 0x04ad0, 0x0a4d0, 0x1d0b6, 0x0d250, 0x0d520, 0x0dd45,
    0x0b5a0, 0x056d0, 0x055b2, 0x049b0, 0x0a577, 0x0a4b0, 0x0aa50, 0x1b255, 0x06d20, 0x0ada0,
    0x14b63, 0x09370, 0x049f8, 0x04970, 0x064b0, 0x168a6, 0x0ea50, 0x06b20, 0x1a6c4, 0x0aae0,
    0x092e0, 0x0d2e3, 0x0c960, 0x0d557, 0x0d4a0, 0x0da50, 0x05d55, 0x056a0, 0x0a6d0, 0x055d4,
    0x052d0, 0x0a9b8, 0x0a950, 0x0b4a0, 0x0b6a6, 0x0ad50, 0x055a0, 0x0aba4, 0x0a5b0, 0x052b0,
    0x0b273, 0x06930, 0x07337, 0x06aa0, 0x0ad50, 0x14b55, 0x04b60, 0x0a570, 0x054e4, 0x0d160,
    0x0e968, 0x0d520, 0x0daa0, 0x16aa6, 0x056d0, 0x04ae0, 0x0a9d4, 0x0a2d0, 0x0d150, 0x0f252,
    0x0d520,
  ];
  /* 1900-01-31 = 음력 1900년 1월 1일 */
  var EPOCH = { year: 1900, month: 1, day: 31 };

  function infoOf(year){
    var i = year - START;
    return (i < 0 || i >= INFO.length) ? 0 : INFO[i];
  }
  function leapMonthOf(year){ return infoOf(year) & 0xf; }
  function monthDays(year, month, leap){
    var v = infoOf(year);
    if (!v) return 30;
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

  /* 양력 → 음력. 범위를 벗어나면 null. */
  function toLunar(y, m, d){
    var offset = Math.round(julianDay(y, m, d) - julianDay(EPOCH.year, EPOCH.month, EPOCH.day));
    if (offset < 0) return null;
    var year = START, days;
    while (year <= START + INFO.length - 1){
      days = yearDays(year);
      if (offset < days) break;
      offset -= days;
      year++;
    }
    if (year > START + INFO.length - 1) return null;
    var month = 1, leap = false, len;
    while (true){
      len = monthDays(year, month, leap);
      if (offset < len) break;
      offset -= len;
      if (!leap && leapMonthOf(year) === month) leap = true;
      else { leap = false; month++; }
      if (month > 12) return null;
    }
    return { year: year, month: month, day: offset + 1, isLeapMonth: leap };
  }

  return { toSolar: toSolar, toLunar: toLunar, monthDays: monthDays, leapMonth: leapMonthOf };
})();
