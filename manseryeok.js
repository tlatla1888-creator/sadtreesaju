/* manseryeok.js — 사주팔자(四柱八字) 계산 엔진
 * =============================================================================
 * 순수 자바스크립트. 빌드 도구·외부 라이브러리 없이 브라우저와 Node 양쪽에서 동작합니다.
 *
 * 계산 방식
 *  1) 24절기는 VSOP87 지구 궤도 이론으로 태양의 겉보기 황경을 구해 그 값이
 *     15°의 배수가 되는 순간을 수치해석으로 찾습니다(오차 1분 이내).
 *     절기 시각은 UT로 구한 뒤, 그때 한국에서 쓰던 표준시로 바꿔 씁니다
 *     (1908~11년·1954~61년 +8:30, 서머타임 12개 해는 +1시간).
 *  2) 년주는 입춘, 월주는 12절(節)을 경계로 정합니다(한국 만세력의 표준).
 *  3) 일주는 율리우스일(JDN)로부터 60갑자 순환을 계산합니다.
 *  4) 시주는 12시진과 오서둔(五鼠遁)으로 일간에서 유도합니다. 시진은 시계 시각을
 *     표준시로 보정한 뒤 판정합니다(1950년대생 시주 보정).
 *  5) 음력→양력 변환은 1900~2050년 한국천문연구원(KASI) 음력 월 크기 테이블을 사용합니다.
 *
 * 검증: test/verify_manseryeok.py — 사주(년·월·일·시주)는 lunar_python,
 *       음력은 KASI 자료와 수천 건 대조하고, test/verify_phase1.mjs 가
 *       표준시·서머타임·첫 화면 엔진 통일·천덕귀인·월운을 검증합니다.
 * =============================================================================
 */
import { VSOP87_L, VSOP87_R, NUTATION_ARG, NUTATION_SINE } from './astro-data.js';
import { LUNAR_INFO, LUNAR_TABLE_START, LUNAR_EPOCH_SOLAR } from './lunar-table.js';

export const STEMS = ['甲', '乙', '丙', '丁', '戊', '己', '庚', '辛', '壬', '癸'];
export const BRANCHES = ['子', '丑', '寅', '卯', '辰', '巳', '午', '未', '申', '酉', '戌', '亥'];
export const STEM_KO = ['갑', '을', '병', '정', '무', '기', '경', '신', '임', '계'];
export const BRANCH_KO = ['자', '축', '인', '묘', '진', '사', '오', '미', '신', '유', '술', '해'];

// 천간 오행 / 음양
export const STEM_ELEMENT = ['목', '목', '화', '화', '토', '토', '금', '금', '수', '수'];
export const STEM_YINYANG = ['양', '음', '양', '음', '양', '음', '양', '음', '양', '음'];
// 지지 오행
export const BRANCH_ELEMENT = ['수', '토', '목', '목', '토', '화', '화', '토', '금', '금', '토', '수'];
export const BRANCH_YINYANG = ['양', '음', '양', '음', '양', '음', '양', '음', '양', '음', '양', '음'];
export const ELEMENTS = ['목', '화', '토', '금', '수'];

/* 오행 색깔 — 화면(첫 화면·/saju)과 보고서가 같은 색을 쓰도록 한 곳에 둔다.
   목=초록 · 화=빨강 · 토=황토/노랑 · 금=은/회색 · 수=파랑/남색 */
export const ELEMENT_META = {
  목: { hanja: '木', color: '초록', hex: '#3d7a4f' },
  화: { hanja: '火', color: '빨강', hex: '#b94a33' },
  토: { hanja: '土', color: '황토·노랑', hex: '#96762f' },
  금: { hanja: '金', color: '은·회색', hex: '#6f7885' },
  수: { hanja: '水', color: '파랑·남색', hex: '#37648f' },
};

/**
 * 오행 개수 → 개수·비율(%). 비율 합은 최대 나머지법으로 나눠 **정확히 100**이 되게 한다.
 * (예: 8글자에서 1개=12.5% → 반올림만 하면 합이 99/101이 되는 문제를 막는다)
 * @param {object} elements {목, 화, 토, 금, 수} 개수
 * @returns {{counts: object, total: number, percents: object, list: Array<{element:string,count:number,percent:number}>}}
 */
export function elementPercentages(elements) {
  const counts = {};
  let total = 0;
  ELEMENTS.forEach((el) => {
    const n = Math.max(0, Math.round(Number(elements && elements[el]) || 0));
    counts[el] = n;
    total += n;
  });
  const percents = {};
  ELEMENTS.forEach((el) => { percents[el] = 0; });
  if (total <= 0) {
    return { counts, total: 0, percents, list: ELEMENTS.map((el) => ({ element: el, count: 0, percent: 0 })) };
  }
  const rows = ELEMENTS.map((el) => {
    const exact = (counts[el] * 100) / total;
    const base = Math.floor(exact);
    return { element: el, exact, base, rem: exact - base };
  });
  let left = 100 - rows.reduce((s, r) => s + r.base, 0);
  const order = [...rows].sort((a, b) => (b.rem - a.rem)
    || (ELEMENTS.indexOf(a.element) - ELEMENTS.indexOf(b.element)));
  const bonus = {};
  let i = 0;
  while (left > 0 && order.length) {
    const el = order[i % order.length].element;
    bonus[el] = (bonus[el] || 0) + 1;
    left -= 1;
    i += 1;
  }
  rows.forEach((r) => { percents[r.element] = r.base + (bonus[r.element] || 0); });
  const list = ELEMENTS.map((el) => ({ element: el, count: counts[el], percent: percents[el] }));
  return { counts, total, percents, list };
}

/**
 * 사주 원국(천간 4 + 지지 4) 기준 오행 분포 + 지장간(숨은 천간) 참고 분포.
 * @param {object} result computeSaju 결과 또는 pillars 객체
 */
export function elementDistribution(result) {
  const hasResultShape = result && result.pillars && result.elements;
  const pillars = hasResultShape ? result.pillars : result;
  const elements = hasResultShape ? result.elements : countElements(pillars);
  const base = elementPercentages(elements);
  const hiddenCounts = { 목: 0, 화: 0, 토: 0, 금: 0, 수: 0 };
  ['year', 'month', 'day', 'time'].forEach((key) => {
    const p = pillars && pillars[key];
    if (!p) return;
    (BRANCH_HIDDEN[p.branch] || []).forEach((stemIdx) => {
      hiddenCounts[STEM_ELEMENT[stemIdx]] += 1;
    });
  });
  return { ...base, hiddenCounts, hiddenList: elementPercentages(hiddenCounts).list };
}

// 24절기: 이름과 태양 황경(도)
export const SOLAR_TERMS = [
  { name: '소한', hanja: '小寒', lon: 285, month: 1 },
  { name: '대한', hanja: '大寒', lon: 300, month: 1 },
  { name: '입춘', hanja: '立春', lon: 315, month: 2 },
  { name: '우수', hanja: '雨水', lon: 330, month: 2 },
  { name: '경칩', hanja: '驚蟄', lon: 345, month: 3 },
  { name: '춘분', hanja: '春分', lon: 0, month: 3 },
  { name: '청명', hanja: '淸明', lon: 15, month: 4 },
  { name: '곡우', hanja: '穀雨', lon: 30, month: 4 },
  { name: '입하', hanja: '立夏', lon: 45, month: 5 },
  { name: '소만', hanja: '小滿', lon: 60, month: 5 },
  { name: '망종', hanja: '芒種', lon: 75, month: 6 },
  { name: '하지', hanja: '夏至', lon: 90, month: 6 },
  { name: '소서', hanja: '小暑', lon: 105, month: 7 },
  { name: '대서', hanja: '大暑', lon: 120, month: 7 },
  { name: '입추', hanja: '立秋', lon: 135, month: 8 },
  { name: '처서', hanja: '處暑', lon: 150, month: 8 },
  { name: '백로', hanja: '白露', lon: 165, month: 9 },
  { name: '추분', hanja: '秋分', lon: 180, month: 9 },
  { name: '한로', hanja: '寒露', lon: 195, month: 10 },
  { name: '상강', hanja: '霜降', lon: 210, month: 10 },
  { name: '입동', hanja: '立冬', lon: 225, month: 11 },
  { name: '소설', hanja: '小雪', lon: 240, month: 11 },
  { name: '대설', hanja: '大雪', lon: 255, month: 12 },
  { name: '동지', hanja: '冬至', lon: 270, month: 12 },
];
const TERM_INDEX_BY_NAME = Object.fromEntries(SOLAR_TERMS.map((t, i) => [t.name, i]));

/* ------------------------------------------------------------------ */
/* 율리우스일                                                          */
/* ------------------------------------------------------------------ */

/** 양력 연월일시(0시 기준의 소수 일 포함) → 율리우스일 */
export function julianDay(year, month, day, hour = 0, minute = 0, second = 0) {
  const d = day + (hour + (minute + second / 60) / 60) / 24;
  let y = year;
  let m = month;
  if (m <= 2) {
    y -= 1;
    m += 12;
  }
  const a = Math.floor(y / 100);
  const b = 2 - a + Math.floor(a / 4);
  return Math.floor(365.25 * (y + 4716)) + Math.floor(30.6001 * (m + 1)) + d + b - 1524.5;
}

/** 율리우스일 → {year, month, day, hour, minute, second} */
export function jdToCalendar(jd) {
  const z = Math.floor(jd + 0.5);
  const f = jd + 0.5 - z;
  let a = z;
  if (z >= 2299161) {
    const alpha = Math.floor((z - 1867216.25) / 36524.25);
    a = z + 1 + alpha - Math.floor(alpha / 4);
  }
  const b = a + 1524;
  const c = Math.floor((b - 122.1) / 365.25);
  const d = Math.floor(365.25 * c);
  const e = Math.floor((b - d) / 30.6001);
  const dayFrac = b - d - Math.floor(30.6001 * e) + f;
  const day = Math.floor(dayFrac);
  const month = e < 14 ? e - 1 : e - 13;
  const year = month > 2 ? c - 4716 : c - 4715;
  let rest = (dayFrac - day) * 24;
  const hour = Math.floor(rest);
  rest = (rest - hour) * 60;
  const minute = Math.floor(rest);
  const second = Math.round((rest - minute) * 60);
  return { year, month, day, hour, minute, second };
}

/* ------------------------------------------------------------------ */
/* 태양의 겉보기 황경                                                   */
/* ------------------------------------------------------------------ */

function seriesValue(series, t) {
  const sums = series.map((terms) => {
    let s = 0;
    for (let i = 0; i < terms.length; i += 1) {
      s += terms[i][0] * Math.cos(terms[i][1] + terms[i][2] * t);
    }
    return s;
  });
  let acc = 0;
  for (let i = sums.length - 1; i > 0; i -= 1) {
    acc = (acc + sums[i]) * t;
  }
  return (acc + sums[0]) / 1e8;
}

const DEG = Math.PI / 180;

/** 장동(Δψ, 도) — Meeus 22장, 63항 */
function nutationLongitude(jde) {
  const t = (jde - 2451545.0) / 36525.0;
  const arg = [
    297.85036 + t * (445267.11148 + t * (-0.0019142 + t / 189474.0)),
    357.52772 + t * (35999.05034 + t * (-0.0001603 - t / 300000.0)),
    134.96298 + t * (477198.867398 + t * (0.0086972 + t / 56250.0)),
    93.27191 + t * (483202.017538 + t * (-0.0036825 + t / 327270.0)),
    125.04452 + t * (-1934.136261 + t * (0.0020708 + t / 450000.0)),
  ];
  let sum = 0;
  for (let i = 0; i < NUTATION_ARG.length; i += 1) {
    const row = NUTATION_ARG[i];
    let angle = 0;
    for (let j = 0; j < 5; j += 1) {
      if (row[j]) angle += row[j] * arg[j];
    }
    const coef = NUTATION_SINE[i][0] + NUTATION_SINE[i][1] * t;
    sum += coef * Math.sin(angle * DEG);
  }
  return sum / 10000 / 3600; // 0.0001″ 단위 합 → 도
}

/** 태양의 겉보기 지심 황경(도, 0~360, 해당 날짜의 춘분점 기준). jde는 역학시(TT). */
export function sunApparentLongitude(jde) {
  const t = (jde - 2451545.0) / 365250.0;
  const lon = seriesValue(VSOP87_L, t);
  const r = seriesValue(VSOP87_R, t);
  let deg = (lon / DEG) + 180 + (-0.09033 / 3600.0) + nutationLongitude(jde) + (-20.4898 / r) / 3600.0;
  deg %= 360;
  if (deg < 0) deg += 360;
  return deg;
}

/** ΔT = TT − UT (초). Espenak & Meeus 다항식. */
export function deltaT(year) {
  const y = year;
  if (y >= 1900 && y < 1920) {
    const t = y - 1900;
    return -2.79 + 1.494119 * t - 0.0598939 * t ** 2 + 0.0061966 * t ** 3 - 0.000197 * t ** 4;
  }
  if (y < 1941) {
    const t = y - 1920;
    return 21.20 + 0.84493 * t - 0.0761 * t ** 2 + 0.0020936 * t ** 3;
  }
  if (y < 1961) {
    const t = y - 1950;
    return 29.07 + 0.407 * t - t ** 2 / 233 + t ** 3 / 2547;
  }
  if (y < 1986) {
    const t = y - 1975;
    return 45.45 + 1.067 * t - t ** 2 / 260 - t ** 3 / 718;
  }
  if (y < 2005) {
    const t = y - 2000;
    return 63.86 + 0.3345 * t - 0.060374 * t ** 2 + 0.0017275 * t ** 3
      + 0.000651814 * t ** 4 + 0.00002373599 * t ** 5;
  }
  if (y < 2050) {
    const t = y - 2000;
    return 62.92 + 0.32217 * t + 0.005589 * t ** 2;
  }
  if (y <= 2150) {
    return -20 + 32 * ((y - 1820) / 100) ** 2 - 0.5628 * (2150 - y);
  }
  const u = (y - 1820) / 100;
  return -20 + 32 * u * u;
}

/** UT 율리우스일에서의 태양 겉보기 황경(도) */
function sunLongitudeAtUt(jdUt) {
  const approxYear = 2000 + (jdUt - 2451545.0) / 365.25;
  const jde = jdUt + deltaT(approxYear) / 86400.0;
  return sunApparentLongitude(jde);
}

/** 태양 황경이 targetDeg가 되는, year년 안의 UT 율리우스일을 찾는다. */
function findSolarLongitude(targetDeg, year) {
  // 1월 1일 태양 황경은 약 280°. 하루에 약 0.9856° 진행.
  const offsetDays = (((targetDeg - 280.0) % 360) + 360) % 360 / 0.98565;
  let jd = julianDay(year, 1, 1) + offsetDays;
  for (let i = 0; i < 50; i += 1) {
    const lon = sunLongitudeAtUt(jd);
    let diff = ((targetDeg - lon + 180) % 360 + 360) % 360 - 180;
    jd += diff / 0.98565;
    if (Math.abs(diff) < 1e-9) break;
  }
  return jd;
}

/* ------------------------------------------------------------------ */
/* 한국 표준시                                                          */
/* ------------------------------------------------------------------ */

/**
 * 한국 표준시(UTC 오프셋) 이력. 출처: IANA tz database Asia/Seoul, 국가기록원 표준시 관련 자료.
 *   · 1908-04-01 이전 : 서울 지방평균시 UTC+8:27:52
 *   · 1908-04-01 ~ 1911-12-31 : UTC+8:30
 *   · 1912-01-01 ~ 1954-03-20 : UTC+9
 *   · 1954-03-21 ~ 1961-08-09 : UTC+8:30 (동경 127.5도 기준)
 *   · 1961-08-10 ~ 현재        : UTC+9
 */
const STD_PERIODS = [
  { from: 19080401, offset: 8.5 },
  { from: 19120101, offset: 9 },
  { from: 19540321, offset: 8.5 },
  { from: 19610810, offset: 9 },
];
const LMT_OFFSET_HOURS = 8 + 27 / 60 + 52 / 3600;
const KST_OFFSET_HOURS = 9;

/**
 * 서머타임(일광절약시간) 12개 구간 — 시계를 앞당기고 되돌린 '벽시계 시각' 기준.
 * 1948~1960년은 자정에 1시간 앞당겨 시작해 자정(24시)에 되돌렸고,
 * 1987·1988년은 새벽 2시 → 3시로 시작해 새벽 3시 → 2시로 끝났습니다.
 * 출처: IANA tz database Asia/Seoul, 국가기록원 「일광절약시간실시에 관한 건」, 한국표준연력.
 */
const DST_PERIODS = [
  { start: [1948, 6, 1, 0, 0], end: [1948, 9, 13, 0, 0] },
  { start: [1949, 4, 3, 0, 0], end: [1949, 9, 11, 0, 0] },
  { start: [1950, 4, 1, 0, 0], end: [1950, 9, 10, 0, 0] },
  { start: [1951, 5, 6, 0, 0], end: [1951, 9, 9, 0, 0] },
  { start: [1955, 5, 5, 0, 0], end: [1955, 9, 9, 0, 0] },
  { start: [1956, 5, 20, 0, 0], end: [1956, 9, 30, 0, 0] },
  { start: [1957, 5, 5, 0, 0], end: [1957, 9, 22, 0, 0] },
  { start: [1958, 5, 4, 0, 0], end: [1958, 9, 21, 0, 0] },
  { start: [1959, 5, 3, 0, 0], end: [1959, 9, 20, 0, 0] },
  { start: [1960, 5, 1, 0, 0], end: [1960, 9, 18, 0, 0] },
  { start: [1987, 5, 10, 2, 0], end: [1987, 10, 11, 3, 0] },
  { start: [1988, 5, 8, 2, 0], end: [1988, 10, 9, 3, 0] },
];

const stampOf = ([y, mo, d, h, mi]) => (((y * 100) + mo) * 100 + d) * 1e4 + h * 100 + mi;
const DST_SPANS = DST_PERIODS.map((p) => ({ s: stampOf(p.start), e: stampOf(p.end) }));

/** 그 벽시계 시각이 서머타임 기간 안인가 */
export function inDst(year, month, day, hour = 0, minute = 0) {
  const stamp = stampOf([year, month, day, hour, minute]);
  return DST_SPANS.some((p) => stamp >= p.s && stamp < p.e);
}

/** 그 날짜에 시행 중이던 표준시 오프셋(시간) — 서머타임 제외 */
export function standardOffsetHours(year, month, day) {
  const stamp = year * 10000 + month * 100 + day;
  if (stamp < 19080401) return LMT_OFFSET_HOURS;
  let offset = KST_OFFSET_HOURS;
  for (let i = 0; i < STD_PERIODS.length; i += 1) {
    if (stamp >= STD_PERIODS[i].from) offset = STD_PERIODS[i].offset;
  }
  return offset;
}

/** 벽시계 시각에 적용되는 실제 오프셋 — 표준시 + 서머타임(1시간) */
export function clockOffsetHours(year, month, day, hour = 0, minute = 0) {
  const base = standardOffsetHours(year, month, day);
  return inDst(year, month, day, hour, minute) ? base + 1 : base;
}

/**
 * 한국 벽시계 시각을 UT 율리우스일로 바꾼다.
 * 서머타임 기간에는 시계가 표준시보다 1시간 앞서 있으므로 그 1시간도 함께 뺍니다.
 */
export function kstToJulian(year, month, day, hour = 0, minute = 0) {
  const offset = clockOffsetHours(year, month, day, hour, minute);
  return julianDay(year, month, day, hour, minute) - offset / 24;
}

const DST_RANGE_FMT = (mins) => {
  const d = new Date(mins * 60000);
  return `${d.getUTCFullYear()}-${String(d.getUTCMonth() + 1).padStart(2, '0')}-${String(d.getUTCDate()).padStart(2, '0')} `
    + `${String(d.getUTCHours()).padStart(2, '0')}:${String(d.getUTCMinutes()).padStart(2, '0')}`;
};
/** 'YYYY-MM-DD HH:MM~HH:MM' — 그 경계 한 시간 구간을 사람 읽기 좋게 */
const dstRangeText = (fromMin, toMin) => `${DST_RANGE_FMT(fromMin)}~${DST_RANGE_FMT(toMin).slice(-5)}`;

/**
 * 그 벽시계 시각이 서머타임 전환 경계에 걸리는지 살펴본다(계산은 그대로 두고 안내만 한다).
 *   · 'gap'  — 봄에 시계를 1시간 앞당긴 때(예: 1988-05-08 02:00~02:59)라 실제로 없던 벽시계 시각
 *   · 'fold' — 가을에 시계를 1시간 되돌린 때(예: 1988-10-09 02:00~02:59)라 두 번 반복된 시각
 *   · 'none' — 해당 없음
 * 규칙은 DST_PERIODS 를 그대로 따른다. start 는 시계가 1시간 건너뛴 뒤의 벽시계(02:00 → 03:00),
 * end 는 시계를 되돌리기 직전의 벽시계(03:00 → 02:00)다.
 */
export function checkDstBoundary(year, month, day, hour = 0, minute = 0) {
  const MIN = 60000;
  const t = Date.UTC(year, month - 1, day, hour, minute) / MIN;
  for (let i = 0; i < DST_PERIODS.length; i += 1) {
    const p = DST_PERIODS[i];
    const s = Date.UTC(p.start[0], p.start[1] - 1, p.start[2], p.start[3], p.start[4]) / MIN;
    const e = Date.UTC(p.end[0], p.end[1] - 1, p.end[2], p.end[3], p.end[4]) / MIN;
    if (t >= s && t < s + 60) {
      const range = dstRangeText(s, s + 59);
      return {
        kind: 'gap',
        message: `${range}는 서머타임이 시작되면서 시계가 1시간 앞으로 당겨진 때라 실제로 없던 시각이에요. `
          + '태어난 시각을 한 번 더 확인해 주세요. 이 시각은 서머타임 시계 기준으로 계산했어요.',
      };
    }
    if (t >= e - 60 && t < e) {
      const range = dstRangeText(e - 60, e - 1);
      return {
        kind: 'fold',
        message: `${range}는 서머타임이 끝나면서 시계가 1시간 뒤로 되돌아가 두 번 반복된 시각이에요. `
          + '지금은 먼저 지나간 서머타임 시계 기준으로 계산했어요. 출생 당시 시각 표기를 한 번 확인해 주세요.',
      };
    }
  }
  return { kind: 'none', message: null };
}

/** 벽시계 시각 → 한국 표준시(UTC+9) 벽시계 시각. 1954~61년은 +30분, 서머타임은 −1시간. */
export function toStandardClock(year, month, day, hour = 0, minute = 0) {
  const shift = Math.round((KST_OFFSET_HOURS - clockOffsetHours(year, month, day, hour, minute)) * 60);
  const dstBoundary = checkDstBoundary(year, month, day, hour, minute);
  if (!shift) return { year, month, day, hour, minute, shiftMinutes: 0, dstBoundary };
  /* 분 단위 정수 연산 — 율리우스일 실수(shift/1440)를 거치면 1분 앞(59초)으로 잘려
     시진 경계가 어긋난다(예: 1957-07-01 01:30 → 01:00이 00:59로). */
  const d = new Date(Date.UTC(year, month - 1, day, hour, minute + shift));
  return {
    year: d.getUTCFullYear(),
    month: d.getUTCMonth() + 1,
    day: d.getUTCDate(),
    hour: d.getUTCHours(),
    minute: d.getUTCMinutes(),
    shiftMinutes: shift,
    dstBoundary,
  };
}

/** UT 율리우스일 → 한국 벽시계 시각 (그 순간에 시행 중이던 표준시·서머타임 반영) */
export function julianToKst(jdUt) {
  let cal = jdToCalendar(jdUt + KST_OFFSET_HOURS / 24);
  for (let i = 0; i < 2; i += 1) {
    const offset = clockOffsetHours(cal.year, cal.month, cal.day, cal.hour, cal.minute);
    cal = jdToCalendar(jdUt + offset / 24);
  }
  return cal;
}

/* ------------------------------------------------------------------ */
/* 24절기                                                              */
/* ------------------------------------------------------------------ */

const termCache = new Map();

/** year년의 24절기 시각(한국 표준시) 배열. index는 SOLAR_TERMS 순서. */
export function getSolarTerms(year) {
  if (termCache.has(year)) return termCache.get(year);
  const list = SOLAR_TERMS.map((term) => {
    const jdUt = findSolarLongitude(term.lon, year);
    return { ...term, jdUt, kst: julianToKst(jdUt) };
  });
  termCache.set(year, list);
  return list;
}

/** 특정 절기의 한국 표준시 시각 */
export function getSolarTerm(year, name) {
  const idx = TERM_INDEX_BY_NAME[name];
  if (idx === undefined) throw new Error(`알 수 없는 절기: ${name}`);
  return getSolarTerms(year)[idx];
}

/* ------------------------------------------------------------------ */
/* 음력 ↔ 양력                                                          */
/* ------------------------------------------------------------------ */

function lunarYearInfo(year) {
  const idx = year - LUNAR_TABLE_START;
  if (idx < 0 || idx >= LUNAR_INFO.length) return null;
  const value = LUNAR_INFO[idx];
  return {
    leapMonth: value & 0xf,
    bigMask: (value >> 4) & 0xfff,
    leapBig: (value >> 16) & 1,
  };
}

function lunarMonthDays(info, month, isLeap) {
  if (isLeap) return info.leapBig ? 30 : 29;
  return (info.bigMask >> (12 - month)) & 1 ? 30 : 29;
}

/** 음력 연도의 총 일수 */
function lunarYearDays(year) {
  const info = lunarYearInfo(year);
  if (!info) return 0;
  let days = 0;
  for (let m = 1; m <= 12; m += 1) days += lunarMonthDays(info, m, false);
  if (info.leapMonth) days += lunarMonthDays(info, info.leapMonth, true);
  return days;
}

/** 양력 → 음력. 실패하면 null. */
export function solarToLunar(year, month, day) {
  const start = julianDay(LUNAR_EPOCH_SOLAR.year, LUNAR_EPOCH_SOLAR.month, LUNAR_EPOCH_SOLAR.day);
  let offset = Math.round(julianDay(year, month, day) - start);
  if (offset < 0) return null;
  let lunarYear = LUNAR_TABLE_START;
  while (lunarYear <= LUNAR_TABLE_START + LUNAR_INFO.length - 1) {
    const days = lunarYearDays(lunarYear);
    if (offset < days) break;
    offset -= days;
    lunarYear += 1;
  }
  if (lunarYear > LUNAR_TABLE_START + LUNAR_INFO.length - 1) return null;
  const info = lunarYearInfo(lunarYear);
  let lunarMonth = 1;
  let isLeap = false;
  while (true) {
    let len = lunarMonthDays(info, lunarMonth, isLeap);
    if (offset < len) break;
    offset -= len;
    if (!isLeap && info.leapMonth === lunarMonth) {
      isLeap = true;
    } else {
      isLeap = false;
      lunarMonth += 1;
    }
    if (lunarMonth > 12) return null;
  }
  return { year: lunarYear, month: lunarMonth, day: offset + 1, isLeapMonth: isLeap };
}

/** 음력 → 양력. 실패하면 null. */
export function lunarToSolar(year, month, day, isLeapMonth = false) {
  const info = lunarYearInfo(year);
  if (!info) return null;
  if (isLeapMonth && info.leapMonth !== month) return null;
  if (month < 1 || month > 12) return null;
  let offset = 0;
  for (let y = LUNAR_TABLE_START; y < year; y += 1) offset += lunarYearDays(y);
  for (let m = 1; m < month; m += 1) {
    offset += lunarMonthDays(info, m, false);
    if (info.leapMonth === m) offset += lunarMonthDays(info, m, true);
  }
  if (isLeapMonth) offset += lunarMonthDays(info, month, false);
  const maxDay = lunarMonthDays(info, month, isLeapMonth);
  if (day < 1 || day > maxDay) return null;
  offset += day - 1;
  const jd = julianDay(LUNAR_EPOCH_SOLAR.year, LUNAR_EPOCH_SOLAR.month, LUNAR_EPOCH_SOLAR.day) + offset;
  const cal = jdToCalendar(jd);
  return { year: cal.year, month: cal.month, day: cal.day };
}

/* ------------------------------------------------------------------ */
/* 사주팔자                                                             */
/* ------------------------------------------------------------------ */

/**
 * 일주 60갑자 인덱스 (0 = 甲子).
 * 1949-10-01(율리우스일 2433191, 정오 기준)이 甲子日임을 기준으로 삼았습니다.
 * 2000-01-01 戊午日, 1967-03-08 辛未日과도 일치하는 것을 확인했습니다.
 */
export function dayCycleIndex(jd) {
  const jdn = Math.floor(jd + 0.5);
  return ((jdn - 2433191) % 60 + 60) % 60;
}

/** 60갑자 인덱스 → {stem, branch} */
export function cycleToPillar(index) {
  const i = ((index % 60) + 60) % 60;
  return { stem: i % 10, branch: i % 12 };
}

/** 특정 연도의 간지(입춘 기준) 인덱스. 1984년 = 甲子年. */
function yearCycleIndex(year) {
  return ((year - 1984) % 60 + 60) % 60;
}

/**
 * 사주를 계산한다.
 * @param {object} input
 *   year, month, day  : 생년월일 (calendar에 따라 양력/음력)
 *   hour, minute      : 태어난 시각 (모르면 null)
 *   calendar          : 'solar' | 'lunar'
 *   isLeapMonth       : 음력 윤달 여부
 *   jasiMode          : 'josi' (조자시, 23시~23시 59분은 다음 날 일주) | 'yaja' (야자시, 자정에 일주 변경 — 23시대는 당일 일주) | 'none' (일주를 바꾸지 않음)
 *                       자시 시주(子時)는 두 기준 모두 23시~00시 59분(01시는 축시). 00시~00시 59분은 두 기준 결과가 같다.
 */
export function computeSaju(input) {
  const { calendar = 'solar', isLeapMonth = false, jasiMode = 'josi' } = input;
  let solar = { year: input.year, month: input.month, day: input.day };
  let lunar = null;

  if (calendar === 'lunar') {
    const info = lunarYearInfo(input.year);
    if (!info) throw new Error('음력 계산은 1900년부터 2050년까지 할 수 있습니다.');
    if (isLeapMonth && info.leapMonth !== input.month) {
      throw new Error(`${input.year}년 음력 ${input.month}월에는 윤달이 없습니다. `
        + '‘음력 윤달입니다’를 풀고 다시 계산해 주세요.');
    }
    const converted = lunarToSolar(input.year, input.month, input.day, isLeapMonth);
    if (!converted) {
      throw new Error(`${input.year}년 음력 ${input.month}월 ${input.day}일은 그 달에 없는 날짜입니다.`);
    }
    solar = converted;
    lunar = { year: input.year, month: input.month, day: input.day, isLeapMonth };
  } else {
    lunar = solarToLunar(solar.year, solar.month, solar.day);
    if (!lunar) throw new Error('음력 변환 범위(1900~2050년)를 벗어났습니다.');
  }

  const hasTime = input.hour !== null && input.hour !== undefined;
  const hour = hasTime ? input.hour : 0;
  const minute = hasTime ? input.minute || 0 : 0;

  /* 표준시 이력·서머타임 보정.
     화면에 적힌 시계 시각을 그대로 시진에 넣으면 1954~61년(UTC+8:30) 출생은 30분,
     서머타임 기간 출생은 1시간만큼 시진 경계가 어긋납니다. 그래서 시계 시각을
     한국 표준시(UTC+9) 벽시계로 먼저 옮긴 뒤 일진·시진을 정합니다. */
  const std = hasTime
    ? toStandardClock(solar.year, solar.month, solar.day, hour, minute)
    : { year: solar.year, month: solar.month, day: solar.day, hour: 0, minute: 0, shiftMinutes: 0, dstBoundary: { kind: 'none', message: null } };

  // 태어난 순간의 UT 율리우스일 (절기 경계 비교용)
  const jd = kstToJulian(solar.year, solar.month, solar.day, hour, minute);
  // 일진(日辰)은 한국 표준시의 날짜를 기준으로 센다
  let dayJd = julianDay(std.year, std.month, std.day, 12);
  if (hasTime && jasiMode === 'josi' && std.hour >= 23) {
    dayJd += 1; // 조자시: 23시부터 다음 날 일진
  }

  // --- 년주: 입춘을 경계로 ---
  const yearTerm = getSolarTerm(solar.year, '입춘');
  let sajuYear = solar.year;
  if (jd < yearTerm.jdUt) sajuYear -= 1;
  const yearCycle = yearCycleIndex(sajuYear);
  const yearPillar = cycleToPillar(yearCycle);

  // --- 월주: 12절(節)을 경계로 ---
  // 각 절의 시작과 그 절이 여는 월지(月支)
  const monthTerms = [
    { name: '소한', branch: 1 }, // 丑月
    { name: '입춘', branch: 2 }, // 寅月
    { name: '경칩', branch: 3 }, // 卯月
    { name: '청명', branch: 4 }, // 辰月
    { name: '입하', branch: 5 }, // 巳月
    { name: '망종', branch: 6 }, // 午月
    { name: '소서', branch: 7 }, // 未月
    { name: '입추', branch: 8 }, // 申月
    { name: '백로', branch: 9 }, // 酉月
    { name: '한로', branch: 10 }, // 戌月
    { name: '입동', branch: 11 }, // 亥月
    { name: '대설', branch: 0 }, // 子月
  ];
  const termsThisYear = getSolarTerms(solar.year);
  // 해당 해의 12절 + 그 해 1월 1일 이전을 덮는 전년 대설까지 시간순으로 늘어놓는다.
  const boundaries = monthTerms.map(({ name, branch }) => {
    const term = termsThisYear[TERM_INDEX_BY_NAME[name]];
    return { name, branch, jdUt: term.jdUt, kst: term.kst };
  });
  const prevDaeSeol = getSolarTerm(solar.year - 1, '대설');
  boundaries.unshift({ name: '대설', branch: 0, jdUt: prevDaeSeol.jdUt, kst: prevDaeSeol.kst });

  let boundaryTerm = boundaries[0];
  for (let i = 0; i < boundaries.length; i += 1) {
    if (jd >= boundaries[i].jdUt) boundaryTerm = boundaries[i];
  }
  const monthBranch = boundaryTerm.branch; // 지지 인덱스 (子=0)

  // 월간: 오호둔(五虎遁) — 년간에 따라 인월의 천간이 정해진다
  const monthOrderFromIn = (monthBranch - 2 + 12) % 12; // 인월=0
  const monthStem = ((2 + 2 * (yearPillar.stem % 5)) % 10 + monthOrderFromIn) % 10;

  // --- 일주 ---
  const dayCycle = dayCycleIndex(dayJd);
  const dayPillar = cycleToPillar(dayCycle);

  // --- 시주 ---
  let timePillar = null;
  if (hasTime) {
    // 자시는 23:00~00:59. 30분 단위가 아니라 시진 경계로 나누며,
    // 시계 시각이 아니라 표준시로 보정된 시각(std.hour)을 쓴다.
    const branch = Math.floor(((std.hour + 1) % 24) / 2);
    // 오서둔(五鼠遁): 일간이 정해지면 子時의 천간이 정해진다.
    // (조자시에서는 dayPillar가 이미 다음 날 일진이므로 그대로 쓴다)
    const timeStem = ((dayPillar.stem % 5) * 2 + branch) % 10;
    timePillar = { stem: timeStem, branch };
  }

  const pillars = {
    year: describePillar(yearPillar),
    month: describePillar({ stem: monthStem, branch: monthBranch }),
    day: describePillar(dayPillar),
    time: timePillar ? describePillar(timePillar) : null,
  };

  return {
    solar,
    lunar,
    hasTime,
    birthHour: hasTime ? hour : null,
    /* 표준시 보정값 — 화면에서 "1957년생은 당시 표준시(+8:30)로 30분 보정"처럼 안내할 때 쓴다. */
    birthMinute: hasTime ? minute : null,
    standardTime: hasTime ? { ...std, offsetHours: clockOffsetHours(solar.year, solar.month, solar.day, hour, minute) } : null,
    /* 서머타임 전환 경계(실제로 없던 시각·두 번 겹친 시각) 안내 — 계산은 그대로 두고 화면에 부드럽게 알려 줄 때 쓴다. */
    dstBoundary: hasTime ? std.dstBoundary : { kind: 'none', message: null },
    pillars,
    dayMaster: STEMS[dayPillar.stem],
    dayMasterKo: STEM_KO[dayPillar.stem],
    dayMasterElement: STEM_ELEMENT[dayPillar.stem],
    elements: countElements(pillars),
    yearTerm,
    monthTerm: boundaryTerm,
    solarTermsThisYear: termsThisYear,
  };
}

function describePillar({ stem, branch }) {
  return {
    stem,
    branch,
    stemChar: STEMS[stem],
    branchChar: BRANCHES[branch],
    text: STEMS[stem] + BRANCHES[branch],
    stemKo: STEM_KO[stem],
    branchKo: BRANCH_KO[branch],
    stemElement: STEM_ELEMENT[stem],
    branchElement: BRANCH_ELEMENT[branch],
    stemYinYang: STEM_YINYANG[stem],
    branchYinYang: BRANCH_YINYANG[branch],
  };
}

/**
 * 첫 화면(랜딩) 사주 요약 — 예전 index.html 인라인 SajuCore.pillars와 같은 모양으로 돌려준다.
 * 값은 모두 computeSaju(만세력 엔진)에서 나오므로 /saju·2027·오늘의 운세와 100% 같은 사주가 된다.
 * @param {object} input year, month, day, hour(-1이면 모름), minute, calendar, isLeapMonth, jasiMode
 */
export function landingPillars(input = {}) {
  const hourIn = (typeof input.hour === 'number' && input.hour >= 0) ? input.hour : null;
  const result = computeSaju({
    year: input.year,
    month: input.month,
    day: input.day,
    hour: hourIn,
    minute: input.minute || 0,
    calendar: input.calendar === 'lunar' ? 'lunar' : 'solar',
    isLeapMonth: Boolean(input.isLeapMonth),
    jasiMode: input.jasiMode || 'josi',
  });
  const EL_INDEX = { 목: 0, 화: 1, 토: 2, 금: 3, 수: 4 };
  const count = [0, 0, 0, 0, 0];
  ELEMENTS.forEach((el, i) => { count[i] = result.elements[el] || 0; });
  const dayStem = result.pillars.day.stem;
  const dayElem = EL_INDEX[result.dayMasterElement];
  let min = Infinity;
  let max = -Infinity;
  let strong = 0;
  for (let i = 0; i < 5; i += 1) {
    if (count[i] < min) min = count[i];
    if (count[i] > max) { max = count[i]; strong = i; }
  }
  const ties = [];
  for (let i = 0; i < 5; i += 1) if (count[i] === min) ties.push(i);
  let lack = ties[0];
  for (let i = 0; i < ties.length; i += 1) if (ties[i] !== dayElem) { lack = ties[i]; break; }

  const shape = (p) => (p ? {
    s: p.stem, b: p.branch, text: p.text, ko: p.stemKo + p.branchKo,
    stemChar: p.stemChar, branchChar: p.branchChar,
  } : null);
  const dist = elementDistribution(result);
  const dayPillar = result.pillars.day;
  let dayIdx = 0;
  for (let i = 0; i < 60; i += 1) if (i % 10 === dayPillar.stem && i % 12 === dayPillar.branch) { dayIdx = i; break; }
  /* 입춘 기준 사주년 — 년주의 간지에 맞는 해를 고른다. */
  const yearPillar = result.pillars.year;
  let sajuYear = result.solar.year;
  for (const yy of [result.solar.year - 1, result.solar.year]) {
    const idx = ((yy - 1984) % 60 + 60) % 60;
    if (idx % 10 === yearPillar.stem && idx % 12 === yearPillar.branch) { sajuYear = yy; break; }
  }

  return {
    sajuYear,
    year: shape(result.pillars.year),
    month: shape(result.pillars.month),
    day: { ...shape(dayPillar), idx: dayIdx },
    hour: shape(result.pillars.time),
    dayStem,
    dayElem,
    count,
    lack,
    strong,
    /* 오행 비율(합=100%) — 첫 화면 막대 그래프가 그대로 쓴다. [목,화,토,금,수] 순서 */
    pct: ELEMENTS.map((el) => dist.percents[el]),
    pctMap: dist.percents,
    elementsList: dist.list,
    hiddenCounts: dist.hiddenCounts,
    hasHour: Boolean(result.pillars.time),
    balanced: (max - min) <= 1,

    // 아래는 참고값(화면에서 음력·보정 시각을 함께 보여 줄 때)
    solar: result.solar,
    lunar: result.lunar,
    standardTime: result.standardTime,
    dstBoundary: result.dstBoundary || { kind: 'none', message: null },
  };
}

/** 오행 분포(글자 수 기준) */
export function countElements(pillars) {
  const counts = { 목: 0, 화: 0, 토: 0, 금: 0, 수: 0 };
  ['year', 'month', 'day', 'time'].forEach((key) => {
    const p = pillars[key];
    if (!p) return;
    counts[p.stemElement] += 1;
    counts[p.branchElement] += 1;
  });
  return counts;
}

/* ===================================================================== */
/* 심화 해석 — 십성 · 지장간 · 신살 · 합충 · 신강약 · 용신 · 대운 · 세운    */
/* ===================================================================== */

const ELEM_GEN = { 목: '화', 화: '토', 토: '금', 금: '수', 수: '목' };   // 내가 낳는 기운
const ELEM_CTRL = { 목: '토', 토: '수', 수: '화', 화: '금', 금: '목' };  // 내가 이기는 기운

export const TEN_GOD_ORDER = ['비견', '겁재', '식신', '상관', '편재', '정재', '편관', '정관', '편인', '정인'];

/** 십성 묶음(비겁·식상·재성·관성·인성) */
export function tenGodGroup(god) {
  if (!god) return '';
  if (god === '비견' || god === '겁재') return '비겁';
  if (god === '식신' || god === '상관') return '식상';
  if (god === '편재' || god === '정재') return '재성';
  if (god === '편관' || god === '정관') return '관성';
  return '인성';
}

/**
 * 일간(dayStem)에서 본 다른 천간(otherStem)의 십성.
 * 같은 오행=비견·겁재, 내가 낳는=식신·상관, 내가 이기는=편재·정재,
 * 나를 이기는=편관·정관, 나를 낳는=편인·정인. 음양이 같으면 앞의 것.
 */
export function tenGod(dayStem, otherStem) {
  const de = STEM_ELEMENT[dayStem];
  const oe = STEM_ELEMENT[otherStem];
  const same = STEM_YINYANG[dayStem] === STEM_YINYANG[otherStem];
  if (oe === de) return same ? '비견' : '겁재';
  if (ELEM_GEN[de] === oe) return same ? '식신' : '상관';
  if (ELEM_CTRL[de] === oe) return same ? '편재' : '정재';
  if (ELEM_CTRL[oe] === de) return same ? '편관' : '정관';
  return same ? '편인' : '정인';
}

/** 지지의 지장간 [여기, 중기, 정기] — 맨 뒤가 정기(그 자리의 주인) */
export const BRANCH_HIDDEN = [
  [8, 9], [9, 7, 5], [4, 2, 0], [0, 1], [1, 9, 4], [4, 6, 2],
  [2, 5, 3], [3, 1, 5], [4, 8, 6], [6, 7], [7, 3, 4], [4, 0, 8],
];

/** 지지의 정기(주인 되는 천간 인덱스) */
export const BRANCH_MAIN_STEM = BRANCH_HIDDEN.map((list) => list[list.length - 1]);

/** 지지의 십성(정기 기준) */
export function branchTenGod(dayStem, branch) {
  return tenGod(dayStem, BRANCH_MAIN_STEM[branch]);
}

/* ---------------- 합 · 충 · 형 · 파 · 해 ---------------- */

const YUKHAP = { 0: 1, 1: 0, 2: 11, 11: 2, 3: 10, 10: 3, 4: 9, 9: 4, 5: 8, 8: 5, 6: 7, 7: 6 };
const CHUNG = { 0: 6, 6: 0, 1: 7, 7: 1, 2: 8, 8: 2, 3: 9, 9: 3, 4: 10, 10: 4, 5: 11, 11: 5 };
const PA = { 0: 9, 9: 0, 6: 3, 3: 6, 2: 11, 11: 2, 8: 5, 5: 8, 4: 1, 1: 4, 10: 7, 7: 10 };
const HAE = { 0: 7, 7: 0, 1: 6, 6: 1, 2: 5, 5: 2, 3: 4, 4: 3, 8: 11, 11: 8, 9: 10, 10: 9 };
const HYUNG = {
  2: [5], 5: [8], 8: [2],          // 寅巳申 삼형
  1: [10], 10: [7], 7: [1],        // 丑戌未 삼형
  0: [3], 3: [0],                  // 子卯 상형
  4: [4], 6: [6], 9: [9], 11: [11], // 辰午酉亥 자형
};
const TRIADS = [
  { members: [8, 0, 4], element: '수', label: '申子辰 수국' },
  { members: [11, 3, 7], element: '목', label: '亥卯未 목국' },
  { members: [2, 6, 10], element: '화', label: '寅午戌 화국' },
  { members: [5, 9, 1], element: '금', label: '巳酉丑 금국' },
];
/* 방합(方合) — 같은 계절의 세 지지가 모여 그 계절 기운을 이룬다 */
const BANGHAPS = [
  { members: [2, 3, 4], element: '목', label: '寅卯辰 목방' },
  { members: [5, 6, 7], element: '화', label: '巳午未 화방' },
  { members: [8, 9, 10], element: '금', label: '申酉戌 금방' },
  { members: [11, 0, 1], element: '수', label: '亥子丑 수방' },
];
const STEM_HAP = { 0: 5, 5: 0, 1: 6, 6: 1, 2: 7, 7: 2, 3: 8, 8: 3, 4: 9, 9: 4 };
const STEM_CHUNG = { 0: 6, 6: 0, 1: 7, 7: 1, 2: 8, 8: 2, 3: 9, 9: 3 };
/** 천간합이 만드는 오행 — 甲己土 · 乙庚金 · 丙辛水 · 丁壬木 · 戊癸火 */
export const STEM_HAP_ELEM = ['토', '금', '수', '목', '화'];

/** 두 지지 사이의 관계 목록 */
export function branchPairs(a, b) {
  const out = [];
  if (YUKHAP[a] === b) out.push({ type: '육합', element: null, text: `${BRANCHES[a]}${BRANCHES[b]} 육합` });
  if (CHUNG[a] === b) out.push({ type: '충', element: null, text: `${BRANCHES[a]}${BRANCHES[b]} 충` });
  if ((HYUNG[a] || []).includes(b) || (HYUNG[b] || []).includes(a)) out.push({ type: '형', element: null, text: `${BRANCHES[a]}${BRANCHES[b]} 형` });
  if (PA[a] === b) out.push({ type: '파', element: null, text: `${BRANCHES[a]}${BRANCHES[b]} 파` });
  if (HAE[a] === b) out.push({ type: '해', element: null, text: `${BRANCHES[a]}${BRANCHES[b]} 해` });
  if (a !== b) {
    const triad = TRIADS.find((t) => t.members.includes(a) && t.members.includes(b));
    if (triad) out.push({ type: '반합', element: triad.element, text: `${BRANCHES[a]}${BRANCHES[b]} 반합(${triad.element})` });
  }
  return out;
}

/** 두 천간 사이의 관계(천간합·천간충) */
export function stemPairs(a, b) {
  const out = [];
  if (STEM_HAP[a] === b) out.push({ type: '천간합', text: `${STEMS[a]}${STEMS[b]} 합` });
  if (STEM_CHUNG[a] === b) out.push({ type: '천간충', text: `${STEMS[a]}${STEMS[b]} 충` });
  return out;
}

const POS_SHORT = { year: '년', month: '월', day: '일', time: '시' };

/**
 * 원국 네 기둥(연·월·일·시) 사이의 합화(合化)·충·형·파·해를 판별한다.
 * - 천간합: 甲己·乙庚·丙辛·丁壬·戊癸 → 합이 만드는 오행(토·금·수·목·화)을 함께 적는다
 * - 지지 삼합(申子辰·寅午戌·亥卯未·巳酉丑)·방합(寅卯辰·巳午未·申酉戌·亥子丑)은 세 글자가 모두 있어야 성립
 * - 육합·충·형·파·해·반합은 두 글자 짝으로 판별
 */
export function findCombinations(pillars) {
  const positions = ['year', 'month', 'day', 'time'].filter((k) => pillars && pillars[k]);
  const stemHaps = [];
  const stemChungs = [];
  const yukhap = [];
  const chung = [];
  const hyung = [];
  const pa = [];
  const hae = [];
  const banhap = [];
  const samhap = [];
  const banghap = [];

  for (let i = 0; i < positions.length; i += 1) {
    for (let j = i + 1; j < positions.length; j += 1) {
      const ka = positions[i];
      const kb = positions[j];
      const a = pillars[ka];
      const b = pillars[kb];
      const whereStem = `${POS_SHORT[ka]}간·${POS_SHORT[kb]}간`;
      const whereBranch = `${POS_SHORT[ka]}지·${POS_SHORT[kb]}지`;
      /* 같은 짝은 자리 순서와 상관없이 같은 이름으로 적는다 — 甲己·己甲 둘 다 '甲己 합(토)' */
      const sa = a.stem <= b.stem ? a : b;
      const sb = a.stem <= b.stem ? b : a;
      const ba = a.branch <= b.branch ? a : b;
      const bb = a.branch <= b.branch ? b : a;

      if (STEM_HAP[a.stem] === b.stem) {
        const el = STEM_HAP_ELEM[Math.min(a.stem, b.stem) % 5];
        stemHaps.push({
          type: '천간합', element: el, where: whereStem, tone: 'plus',
          text: `${sa.stemChar}${sb.stemChar} 합(${el})`,
          note: `${sa.stemChar}와 ${sb.stemChar}가 짝을 이뤄 ${el} 기운으로 화합니다`,
          members: [sa.stemChar, sb.stemChar],
        });
      }
      if (STEM_CHUNG[a.stem] === b.stem) {
        stemChungs.push({
          type: '천간충', element: null, where: whereStem, tone: 'minus',
          text: `${sa.stemChar}${sb.stemChar} 충`,
          note: `${sa.stemChar}와 ${sb.stemChar}가 서로 부딪힙니다`,
          members: [sa.stemChar, sb.stemChar],
        });
      }
      if (YUKHAP[a.branch] === b.branch) {
        yukhap.push({
          type: '육합', element: null, where: whereBranch, tone: 'plus',
          text: `${ba.branchChar}${bb.branchChar} 육합`,
          note: `${ba.branchChar}와 ${bb.branchChar}가 짝을 이뤄 서로 묶입니다`,
          members: [ba.branchChar, bb.branchChar],
        });
      }
      if (CHUNG[a.branch] === b.branch) {
        chung.push({
          type: '충', element: null, where: whereBranch, tone: 'minus',
          text: `${ba.branchChar}${bb.branchChar} 충`,
          note: `${ba.branchChar}와 ${bb.branchChar}가 서로 부딪힙니다`,
          members: [ba.branchChar, bb.branchChar],
        });
      }
      if ((HYUNG[a.branch] || []).includes(b.branch) || (HYUNG[b.branch] || []).includes(a.branch)) {
        hyung.push({
          type: '형', element: null, where: whereBranch, tone: 'minus',
          text: `${ba.branchChar}${bb.branchChar} 형`,
          note: `${ba.branchChar}와 ${bb.branchChar}가 서로 긁습니다`,
          members: [ba.branchChar, bb.branchChar],
        });
      }
      if (PA[a.branch] === b.branch) {
        pa.push({
          type: '파', element: null, where: whereBranch, tone: 'minus',
          text: `${ba.branchChar}${bb.branchChar} 파`,
          note: `${ba.branchChar}와 ${bb.branchChar} 사이가 어긋납니다`,
          members: [ba.branchChar, bb.branchChar],
        });
      }
      if (HAE[a.branch] === b.branch) {
        hae.push({
          type: '해', element: null, where: whereBranch, tone: 'minus',
          text: `${ba.branchChar}${bb.branchChar} 해`,
          note: `${ba.branchChar}와 ${bb.branchChar}가 겉은 좋아도 속으로 상합니다`,
          members: [ba.branchChar, bb.branchChar],
        });
      }
    }
  }

  /* 삼합·방합 — 세 글자가 모두 있을 때만 성립한다 */
  const presentByBranch = {};
  positions.forEach((k) => {
    const br = pillars[k].branch;
    if (!presentByBranch[br]) presentByBranch[br] = [];
    presentByBranch[br].push(k);
  });
  const whereOf = (members) => {
    const keys = new Set();
    members.forEach((m) => (presentByBranch[m] || []).forEach((k) => keys.add(k)));
    return `${['year', 'month', 'day', 'time'].filter((k) => keys.has(k)).map((k) => POS_SHORT[k]).join('·')}지`;
  };
  const doneTriads = new Set();
  TRIADS.forEach((t) => {
    const hits = t.members.map((m) => presentByBranch[m]);
    if (!hits.every((h) => h && h.length)) return;
    doneTriads.add(t.members.join(','));
    const where = whereOf(t.members);
    samhap.push({
      type: '삼합', element: t.element, label: t.label, where, tone: 'plus',
      text: `${t.members.map((m) => BRANCHES[m]).join('')} 삼합(${t.element}국)`,
      members: t.members.map((m) => BRANCHES[m]),
      note: `${t.members.map((m) => BRANCHES[m]).join('')} 세 글자가 모여 ${t.element} 기운의 큰 결을 이룹니다`,
    });
  });
  BANGHAPS.forEach((b) => {
    const hits = b.members.map((m) => presentByBranch[m]);
    if (!hits.every((h) => h && h.length)) return;
    const where = whereOf(b.members);
    banghap.push({
      type: '방합', element: b.element, label: b.label, where, tone: 'plus',
      text: `${b.members.map((m) => BRANCHES[m]).join('')} 방합(${b.element}방)`,
      members: b.members.map((m) => BRANCHES[m]),
      note: `같은 계절의 ${b.members.map((m) => BRANCHES[m]).join('')} 세 글자가 모여 ${b.element} 기운으로 뭉칩니다`,
    });
  });

  /* 반합 — 삼합의 두 글자만 있을 때(이미 삼합이 완성된 묶음은 빼고, 같은 짝은 한 번만) */
  for (let i = 0; i < positions.length; i += 1) {
    for (let j = i + 1; j < positions.length; j += 1) {
      const a = pillars[positions[i]];
      const b = pillars[positions[j]];
      if (a.branch === b.branch) continue;
      const triad = TRIADS.find((t) => t.members.includes(a.branch) && t.members.includes(b.branch));
      if (!triad || doneTriads.has(triad.members.join(','))) continue;
      const key = [a.branch, b.branch].sort((x, y) => x - y).join('-');
      if (banhap.some((x) => x.key === key)) continue;
      banhap.push({
        key, type: '반합', element: triad.element, tone: 'plus',
        where: `${POS_SHORT[positions[i]]}지·${POS_SHORT[positions[j]]}지`,
        text: `${a.branchChar}${b.branchChar} 반합(${triad.element})`,
        members: [a.branchChar, b.branchChar],
        note: `${a.branchChar}와 ${b.branchChar} 두 글자가 모여 ${triad.element} 기운의 씨앗을 이룹니다`,
      });
    }
  }

  /* 같은 종류·같은 글자 짝은 한 줄로 합친다 (예: 午卯 波가 4번 → 한 줄에 자리만 나열) */
  const WHERE_ORDER = ['년간', '월간', '일간', '시간', '년지', '월지', '일지', '시지'];
  const rawSummary = [
    ...samhap, ...banghap, ...stemHaps, ...yukhap, ...chung, ...stemChungs, ...banhap, ...hyung, ...pa, ...hae,
  ];
  const summary = [];
  const byKey = new Map();
  rawSummary.forEach((item) => {
    const key = `${item.type}|${item.text}`;
    if (!byKey.has(key)) {
      const copy = { ...item };
      byKey.set(key, copy);
      summary.push(copy);
      return;
    }
    const prev = byKey.get(key);
    const parts = prev.where.split('·');
    item.where.split('·').forEach((w) => { if (!parts.includes(w)) parts.push(w); });
    parts.sort((a, b) => WHERE_ORDER.indexOf(a) - WHERE_ORDER.indexOf(b));
    prev.where = parts.join('·');
  });
  return {
    stemHaps, stemChungs, samhap, banghap, yukhap, chung, hyung, pa, hae, banhap, summary,
    hasSamhap: samhap.length > 0,
    hasBanghap: banghap.length > 0,
    hasStemHap: stemHaps.length > 0,
  };
}

/* ---------------- 신살(神煞) ---------------- */

// 천을귀인: 일간 기준. 甲戊庚 丑未 / 乙己 子申 / 丙丁 亥酉 / 辛 寅午 / 壬癸 卯巳
const CHEONEUL = { 0: [1, 7], 4: [1, 7], 6: [1, 7], 1: [0, 8], 5: [0, 8], 2: [11, 9], 3: [11, 9], 8: [3, 5], 9: [3, 5], 7: [2, 6] };
// 문창성: 甲巳 乙午 丙申 丁酉 戊申 己酉 庚亥 辛子 壬寅 癸卯
const MUNCHANG = [5, 6, 8, 9, 8, 9, 11, 0, 2, 3];
// 홍염살: 甲午 乙申 丙寅 丁未 戊辰 己辰 庚戌 辛酉 壬子 癸申
const HONGYEOM = [6, 8, 2, 7, 4, 4, 10, 9, 0, 8];
// 양인살: 양간만 — 甲卯 丙午 戊午 庚酉 壬子
const YANGIN = { 0: 3, 2: 6, 4: 6, 6: 9, 8: 0 };
// 천덕귀인: 월지 기준 — 그 달의 천덕이 천간인지 지지인지 함께 적는다.
//   천간: 寅月 丁 · 辰月 壬 · 巳月 辛 · 未月 甲 · 申月 癸 · 戌月 丙 · 亥月 乙 · 丑月 庚
//   지지: 卯月 申 · 午月 亥 · 酉月 寅 · 子月 巳
// (예전에는 두 종류를 같은 숫자 공간에 담아 천간·지지를 함께 검사하는 바람에
//   없는 천덕귀인이 붙었습니다 — 표본 15%가 오탐이었습니다.)
const CHEON_DEOK = {
  2: [{ type: 'stem', idx: 3 }],   // 寅月 丁
  3: [{ type: 'branch', idx: 8 }], // 卯月 申
  4: [{ type: 'stem', idx: 8 }],   // 辰月 壬
  5: [{ type: 'stem', idx: 7 }],   // 巳月 辛
  6: [{ type: 'branch', idx: 11 }], // 午月 亥
  7: [{ type: 'stem', idx: 0 }],   // 未月 甲
  8: [{ type: 'stem', idx: 9 }],   // 申月 癸
  9: [{ type: 'branch', idx: 2 }], // 酉月 寅
  10: [{ type: 'stem', idx: 2 }],  // 戌月 丙
  11: [{ type: 'stem', idx: 1 }],  // 亥月 乙
  0: [{ type: 'branch', idx: 5 }], // 子月 巳
  1: [{ type: 'stem', idx: 6 }],   // 丑月 庚
};
// 월덕귀인: 월지 삼합 기준 천간 — 寅午戌 丙 / 申子辰 壬 / 亥卯未 甲 / 巳酉丑 庚
const WOL_DEOK = { 2: [2], 6: [2], 10: [2], 8: [8], 0: [8], 4: [8], 11: [0], 3: [0], 7: [0], 5: [6], 9: [6], 1: [6] };

const SAMHAP_STARS = [
  { members: [8, 0, 4], yeokma: 2, hwagae: 4, dohwa: 9, jangseong: 0 },
  { members: [11, 3, 7], yeokma: 5, hwagae: 7, dohwa: 0, jangseong: 3 },
  { members: [2, 6, 10], yeokma: 8, hwagae: 10, dohwa: 3, jangseong: 6 },
  { members: [5, 9, 1], yeokma: 11, hwagae: 1, dohwa: 6, jangseong: 9 },
];

/** 신살 목록. 기준은 일간과 월지·일지. */
export function findShensha(pillars) {
  const found = [];
  const positions = ['year', 'month', 'day', 'time'];
  const presentBranches = positions.filter((k) => pillars[k]).map((k) => pillars[k].branch);
  const presentStems = positions.filter((k) => pillars[k]).map((k) => pillars[k].stem);
  const dayStem = pillars.day.stem;
  const monthBranch = pillars.month.branch;
  const dayBranch = pillars.day.branch;

  const where = (branchIdx) => {
    const hits = positions.filter((k) => pillars[k] && pillars[k].branch === branchIdx);
    return hits.map((k) => ({ year: '년지', month: '월지', day: '일지', time: '시지' }[k]));
  };
  const whereStem = (stemIdx) => {
    const hits = positions.filter((k) => pillars[k] && pillars[k].stem === stemIdx);
    return hits.map((k) => ({ year: '년간', month: '월간', day: '일간', time: '시간' }[k]));
  };

  (CHEONEUL[dayStem] || []).forEach((b) => {
    const at = where(b);
    if (at.length) found.push({ name: '천을귀인', hanja: '天乙貴人', at, text: '막힐 때 사람이 와서 손을 잡아 주는 자리' });
  });
  if (presentBranches.includes(MUNCHANG[dayStem])) {
    found.push({ name: '문창성', hanja: '文昌星', at: where(MUNCHANG[dayStem]), text: '배움과 문서, 말과 글재주가 붙는 자리' });
  }
  if (presentBranches.includes(HONGYEOM[dayStem])) {
    found.push({ name: '홍염살', hanja: '紅艶殺', at: where(HONGYEOM[dayStem]), text: '사람을 끄는 매력, 일이 될수록 정이 붙는 자리' });
  }
  if (YANGIN[dayStem] !== undefined && presentBranches.includes(YANGIN[dayStem])) {
    found.push({ name: '양인살', hanja: '羊刃殺', at: where(YANGIN[dayStem]), text: '칼날 같은 추진력, 목숨 걸고 버티는 힘' });
  }
  (CHEON_DEOK[monthBranch] || []).forEach(({ type, idx }) => {
    const at = type === 'stem' ? whereStem(idx) : where(idx);
    if (!at.length) return;
    found.push({ name: '천덕귀인', hanja: '天德貴人', at, text: '덕이 있어 어려운 일도 무사히 넘어가는 자리' });
  });
  (WOL_DEOK[monthBranch] || []).forEach((idx) => {
    if (presentStems.includes(idx)) {
      found.push({ name: '월덕귀인', hanja: '月德貴人', at: whereStem(idx), text: '베푼 것이 사람을 통해 되돌아오는 자리' });
    }
  });

  const baseBranches = [dayBranch, monthBranch].filter((v, i, arr) => arr.indexOf(v) === i);
  baseBranches.forEach((base) => {
    const group = SAMHAP_STARS.find((g) => g.members.includes(base));
    if (!group) return;
    const push = (name, hanja, branchIdx, text) => {
      if (!presentBranches.includes(branchIdx)) return;
      if (found.some((f) => f.name === name)) return;
      found.push({ name, hanja, at: where(branchIdx), text });
    };
    push('역마살', '驛馬殺', group.yeokma, '늘 움직이고 다니는 자리 — 이동·출장·옮김으로 일이 풀림');
    push('화개살', '華蓋殺', group.hwagae, '고요히 혼자 깊어지는 자리 — 종교·예술·학문에 마음이 감');
    push('도화살', '桃花殺', group.dohwa, '사람과 인연이 잘 붙는 자리 — 인기와 구설이 함께 옴');
    push('장성살', '將星殺', group.jangseong, '판을 키우고 사람을 이끄는 자리');
  });

  return found;
}

/* ---------------- 신강·신약, 용신 ---------------- */

const SEASON_OF_BRANCH = (branch) => {
  if ([2, 3, 4].includes(branch)) return '봄';
  if ([5, 6, 7].includes(branch)) return '여름';
  if ([8, 9, 10].includes(branch)) return '가을';
  return '겨울';
};

/* 조후(調候) — 『궁통보감』의 계절 한난조습을 월지로 정리했다.
   겨울(亥·子·丑)은 火, 여름(巳·午·未)은 水를 먼저 쓴다.
   v89 — 문장을 intro(태어난 달) + head(1순위 기운) + tail(보조 기운)로 나눠 두고,
   보조 기운이 기신이면 그 자리를 다른 기운으로 바꿔 말할 수 있게 한다(johuAdviceText). */
export const JOHU_BY_MONTH = [
  /* 子 */ { climate: '한랭', primary: '화', secondary: '토', intro: '한겨울 찬 기운이 깃든 달(자월)에 태어난 사주예요.', head: '몸과 마음이 차가워지기 쉬우니 불기운으로 데워 주고', tail: '흙기운으로 온기를 붙잡아 주면 좋아요.' },
  /* 丑 */ { climate: '한랭', primary: '화', secondary: '목', intro: '겨울 끝 얼어붙은 흙의 달(축월)에 태어난 사주예요.', head: '불기운으로 얼음을 풀고', tail: '나무기운으로 새 기운을 틔워 주면 좋아요.' },
  /* 寅 */ { climate: '온화', primary: '화', secondary: '수', intro: '막 봄이 열리는 달(인월)에 태어난 사주예요.', head: '불기운으로 따뜻하게 데우고', tail: '물기운으로 메마르지 않게 해 주면 좋아요.' },
  /* 卯 */ { climate: '온화', primary: '금', secondary: '화', intro: '봄기운이 한창 부푸는 달(묘월)에 태어난 사주예요.', head: '금기운으로 넘치는 가지를 쳐 주고', tail: '불기운으로 따뜻함을 보태면 균형이 잡혀요.' },
  /* 辰 */ { climate: '습윤', primary: '목', secondary: '금', intro: '봄 끝 습한 흙의 달(진월)에 태어난 사주예요.', head: '나무기운으로 막힌 흙을 풀고', tail: '금기운으로 가지를 다듬으면 좋아요.' },
  /* 巳 */ { climate: '조열', primary: '수', secondary: '금', intro: '여름이 막 시작되는 달(사월)에 태어난 사주예요.', head: '물기운으로 열기를 식히고', tail: '금기운으로 메마름을 눅여 주면 좋아요.' },
  /* 午 */ { climate: '조열', primary: '수', secondary: '금', intro: '한여름 해가 가장 높은 달(오월)에 태어난 사주예요.', head: '물기운으로 뜨거운 열을 식히고', tail: '금기운으로 기운이 흩어지지 않게 해 주면 좋아요.' },
  /* 未 */ { climate: '조열', primary: '수', secondary: '목', intro: '여름 끝 마른 흙의 달(미월)에 태어난 사주예요.', head: '물기운으로 메마른 땅을 적시고', tail: '나무기운으로 막힌 기운을 틔워 주면 좋아요.' },
  /* 申 */ { climate: '건조', primary: '수', secondary: '토', intro: '가을이 시작되는 달(신월)에 태어난 사주예요.', head: '물기운으로 마른 기운을 눅이고', tail: '흙기운으로 흩어지지 않게 붙잡아 주면 좋아요.' },
  /* 酉 */ { climate: '건조', primary: '수', secondary: '화', intro: '가을 한복판 서늘하고 마른 달(유월)에 태어난 사주예요.', head: '물기운으로 마름을 달래고', tail: '불기운으로 온기를 보태면 좋아요.' },
  /* 戌 */ { climate: '건조', primary: '수', secondary: '목', intro: '가을 끝 마른 흙의 달(술월)에 태어난 사주예요.', head: '물기운으로 메마름을 눅이고', tail: '나무기운으로 굳은 흙을 풀어 주면 좋아요.' },
  /* 亥 */ { climate: '한랭', primary: '화', secondary: '토', intro: '초겨울 찬물의 달(해월)에 태어난 사주예요.', head: '불기운으로 얼어붙은 기운을 데우고', tail: '흙기운으로 온기를 지켜 주면 좋아요.' },
].map((x) => ({ ...x, text: `${x.intro} ${x.head} ${x.tail}` }));

/* v89 — 조후 문장에 기신(조심할 기운)을 권하는 말이 섞이지 않게 기운별 맺음말 */
const JOHU_HEAD_BY_EL = {
  목: '나무기운으로 막힌 기운을 틔워 주고',
  화: '불기운으로 몸과 마음을 따뜻하게 데워 주고',
  토: '흙기운으로 중심을 든든히 잡아 주고',
  금: '금기운으로 넘치는 가지를 쳐 주고',
  수: '물기운으로 열기와 마름을 눅여 주고',
};
const JOHU_TAIL_BY_EL = {
  목: '나무기운으로 막힌 기운을 틔워 주면 좋아요.',
  화: '불기운으로 온기를 보태 주면 좋아요.',
  토: '흙기운으로 중심을 잡아 주면 좋아요.',
  금: '금기운으로 가지를 다듬어 주면 좋아요.',
  수: '물기운으로 마른 기운을 눅여 주면 좋아요.',
};

/**
 * 자평진전 억부(扶抑) — 월지 득령 · 일지 득지 · 천간/지지 득세로 신강·신약·중화를 판정한다.
 * 점수는 모두 0~100으로 맞춰, 월지 득령 45% · 일지 득지 25% · 천간지지 득세 30%로 합산한다.
 */
export function measureStrength(result) {
  const dayStem = result.pillars.day.stem;
  const dayEl = STEM_ELEMENT[dayStem];
  const genEl = Object.keys(ELEM_GEN).find((k) => ELEM_GEN[k] === dayEl);      // 인성 — 나를 낳아 주는 기운
  const drainEl = ELEM_GEN[dayEl];                                           // 식상 — 내가 낳아 주는 기운
  const wealthEl = ELEM_CTRL[dayEl];                                         // 재성 — 내가 누르는 기운
  const govEl = Object.keys(ELEM_CTRL).find((k) => ELEM_CTRL[k] === dayEl);  // 관성 — 나를 누르는 기운
  const counts = result.elements;
  const monthBranch = result.pillars.month.branch;
  const monthEl = result.pillars.month.branchElement;
  const dayBranch = result.pillars.day.branch;

  /* ① 득령(得令) — 태어난 달(월지)이 일간을 밀어 주는가 */
  let ling = monthEl === dayEl ? 100
    : monthEl === genEl ? 75
      : monthEl === drainEl ? 30
        : monthEl === wealthEl ? 25 : 10;
  (BRANCH_HIDDEN[monthBranch] || []).forEach((stemIdx) => {
    const el = STEM_ELEMENT[stemIdx];
    if (el === dayEl && monthEl !== dayEl) ling += 10;
    else if (el === genEl && monthEl !== genEl) ling += 6;
  });
  ling = Math.min(100, ling);

  /* ② 득지(得地) — 일지(70점)와 다른 지지(30점)의 지장간에 뿌리가 있는가 */
  const rootScore = (branch) => {
    const list = BRANCH_HIDDEN[branch] || [];
    const weights = list.length >= 3 ? [0.35, 0.65, 1] : list.length === 2 ? [0.5, 1] : [1];
    let score = 0;
    list.forEach((stemIdx, i) => {
      const el = STEM_ELEMENT[stemIdx];
      const w = weights[i] ?? 1;
      if (el === dayEl) score += w;
      else if (el === genEl) score += w * 0.6;
    });
    return Math.min(1, score);
  };
  const dayRoot = rootScore(dayBranch);
  let otherRoot = 0;
  ['year', 'month', 'time'].forEach((k) => {
    if (!result.pillars[k]) return;
    otherRoot += rootScore(result.pillars[k].branch) * (k === 'month' ? 0.5 : 0.35);
  });
  otherRoot = Math.min(1, otherRoot);
  const ji = Math.round(dayRoot * 70 + otherRoot * 30);

  /* ③ 득세(得勢) — 천간·지지에 돕는 기운이 얼마나 깔렸는가 */
  const seItems = [];
  if (result.pillars.year) {
    seItems.push({ el: result.pillars.year.stemElement, weight: 1.0 });
  }
  seItems.push({ el: result.pillars.month.stemElement, weight: 1.2 });
  if (result.pillars.time) seItems.push({ el: result.pillars.time.stemElement, weight: 1.0 });
  if (result.pillars.year) seItems.push({ el: result.pillars.year.branchElement, weight: 0.9 });
  seItems.push({ el: monthEl, weight: 1.3 });
  seItems.push({ el: BRANCH_ELEMENT[dayBranch], weight: 0.8 });
  if (result.pillars.time) seItems.push({ el: result.pillars.time.branchElement, weight: 0.9 });
  let seTotal = 0;
  let seSupport = 0;
  seItems.forEach(({ el, weight }) => {
    seTotal += weight;
    if (el === dayEl) seSupport += weight;
    else if (el === genEl) seSupport += weight * 0.8;
  });
  const se = Math.round((seSupport / (seTotal || 1)) * 100);

  const score = Math.min(100, Math.max(0, Math.round(ling * 0.45 + ji * 0.25 + se * 0.30)));
  const verdict = score >= 60 ? '신강' : score >= 42 ? '중화' : '신약';
  const season = SEASON_OF_BRANCH(monthBranch);
  const factors = {
    deukryeong: { score: ling, label: ling >= 60 ? '득령' : '실령' },
    deukji: { score: ji, label: ji >= 50 ? '득지' : '실지' },
    deukse: { score: se, label: se >= 50 ? '득세' : '실세' },
  };
  return {
    dayElement: dayEl,
    supportElements: [genEl, dayEl],
    drainElements: [drainEl, wealthEl, govEl],
    counts,
    supportPct: score,
    verdict,
    season,
    monthElement: monthEl,
    monthBranch,
    genElement: genEl,
    drainElement: drainEl,
    wealthElement: wealthEl,
    govElement: govEl,
    factors,
    summary: `${factors.deukryeong.label}(${ling})·${factors.deukji.label}(${ji})·${factors.deukse.label}(${se}) → ${verdict} ${score}%`,
  };
}

/** 궁통보감 조후 — 태어난 달의 한난조습으로 필요한 기운을 돌려준다. */
export function computeJohu(strength) {
  const branch = (typeof strength.monthBranch === 'number') ? strength.monthBranch : null;
  let info;
  if (branch !== null && JOHU_BY_MONTH[branch]) {
    info = JOHU_BY_MONTH[branch];
  } else {
    const season = strength.season || '';
    if (season === '겨울') info = JOHU_BY_MONTH[0];
    else if (season === '여름') info = JOHU_BY_MONTH[6];
    else if (season === '봄') info = JOHU_BY_MONTH[2];
    else info = JOHU_BY_MONTH[9];
  }
  return {
    monthBranch: branch,
    monthBranchKo: branch !== null ? BRANCH_KO[branch] : '',
    monthElement: strength.monthElement || '',
    season: branch !== null ? SEASON_OF_BRANCH(branch) : (strength.season || ''),
    climate: info.climate,
    primary: info.primary,
    secondary: info.secondary,
    text: info.text,
    intro: info.intro || '',
    head: info.head || '',
    tail: info.tail || '',
  };
}

/**
 * v89 — 조후 문장에 기신(조심할 기운)을 권하는 말이 섞이지 않게 다듬는다.
 * 예: 辛 일간 卯월은 조후 표가 '금 먼저, 화 보조'라 불기운을 권하지만,
 *     억부 기신이 화·목이면 화는 기신이다 → 용신·희신(금·토) 쪽으로 바꿔 말한다.
 * 어느 기운이든 기신에 들면 그 기운을 권하는 말은 쓰지 않는다.
 */
function johuAdviceText(johu, yongsin, gisin, huisin) {
  const blocked = new Set((gisin || []).filter(Boolean));
  const p = johu.primary;
  const s = johu.secondary;
  const pOk = !!p && !blocked.has(p);
  const sOk = !!s && !blocked.has(s);
  if (pOk && sOk) return johu.text;
  const intro = johu.intro || '';
  if (!intro) return johu.text;
  /* 기신이 아닌, 이 사주에 실제로 힘이 되는 기운 (용신 → 희신 순) */
  const good = [...new Set([...(yongsin || []), ...(huisin || [])])].filter((e) => e && !blocked.has(e));
  if (pOk) {
    const alt = good.find((e) => e !== p) || p;
    return `${intro} ${johu.head || JOHU_HEAD_BY_EL[p] || ''} ${JOHU_TAIL_BY_EL[alt] || ''}`.replace(/\s+/g, ' ').trim();
  }
  if (!good.length) return intro;
  const first = good[0];
  const second = good.find((e) => e !== first) || '';
  const head = JOHU_HEAD_BY_EL[first] || '';
  const tail = second ? JOHU_TAIL_BY_EL[second] : '';
  const sentence = second ? `${intro} ${head} ${tail}` : `${intro} ${JOHU_TAIL_BY_EL[first] || ''}`;
  return sentence.replace(/\s+/g, ' ').trim();
}

const ELEM_WORD = { 목: '성장·시작', 화: '온기·표현', 토: '안정·중심', 금: '정리·결단', 수: '지혜·유연' };
const CLIMATE_WORD = {
  한랭: '몸이 차가워지기 쉬운', 조열: '열이 많아지기 쉬운', 건조: '메마르기 쉬운',
  습윤: '눅눅해지기 쉬운', 온화: '고르게 온화한',
};

/** 그해 세운(입춘 기준 연도 간지)이 내 용신·기신에 닿는지 쉬운 말로 */
function yearGuideOf(yongsin, gisin, currentYear) {
  const year = Number(currentYear) || new Date().getFullYear();
  const idx = yearCycleIndex(year);
  const stem = idx % 10;
  const branch = idx % 12;
  const ganji = `${STEMS[stem]}${BRANCHES[branch]}`;
  const stemElement = STEM_ELEMENT[stem];
  const branchElement = BRANCH_ELEMENT[branch];
  const inYong = [...new Set([stemElement, branchElement].filter((e) => yongsin.includes(e)))];
  const inGisin = [...new Set([stemElement, branchElement].filter((e) => gisin.includes(e)))];
  let tone = 'neutral';
  let text;
  if (inYong.length && inGisin.length) {
    tone = 'mixed';
    text = `${year}년(${ganji}년)은 힘이 되는 ${inYong.join('·')} 기운과 조심할 ${inGisin.join('·')} 기운이 함께 들어와요. 좋은 기회는 잡되 무리한 확장은 피하세요.`;
  } else if (inYong.length) {
    tone = 'good';
    text = `${year}년(${ganji}년)은 내게 힘이 되는 ${inYong.join('·')} 기운이 들어오는 해예요. 새 일을 열거나 몸과 마음을 보태기에 좋은 때예요.`;
  } else if (inGisin.length) {
    tone = 'caution';
    text = `${year}년(${ganji}년)은 조심할 ${inGisin.join('·')} 기운이 들어오는 해예요. 큰 결정은 서두르지 말고, 컨디션과 지출을 한 번 더 살펴보세요.`;
  } else {
    text = `${year}년(${ganji}년)은 크게 치우치지 않는 해예요. 지금 흐름을 지키며 준비하기에 좋아요.`;
  }
  return { year, ganji, stemElement, branchElement, tone, text };
}

/**
 * 용신(쓰는 기운)·희신·기신 — 자평진전 억부와 궁통보감 조후를 함께 본다.
 * @param {object} strength measureStrength 결과
 * @param {number} [currentYear] "올해 어떤 점이 좋은지·조심할지" 문장을 만들 해
 */
export function computeYongsin(strength, currentYear) {
  const dayEl = strength.dayElement;
  const genEl = strength.supportElements[0];
  const drainEl = ELEM_GEN[dayEl];
  const wealthEl = ELEM_CTRL[dayEl];
  const govEl = Object.keys(ELEM_CTRL).find((k) => ELEM_CTRL[k] === dayEl);
  const counts = strength.counts || {};
  const johu = computeJohu(strength);

  /* 1) 억부(扶抑) 용신 */
  let eokbuYong;
  let eokbuGisin;
  let eokbuNote;
  if (strength.verdict === '신약') {
    eokbuYong = [genEl, dayEl];
    eokbuGisin = [govEl, wealthEl];
    eokbuNote = '몸이 약한 사주라 나를 도와주는 기운(인성·비겁)이 약이 되고, 나를 누르거나 빼앗아 가는 기운(관성·재성)이 부담이 됩니다.';
  } else if (strength.verdict === '신강') {
    eokbuYong = [drainEl, wealthEl];
    eokbuGisin = [genEl, dayEl];
    eokbuNote = '기운이 넘치는 사주라 밖으로 써 내는 기운(식상·재성)이 약이 되고, 더 채우는 기운(인성·비겁)은 무거워집니다.';
  } else {
    const order = [drainEl, wealthEl, govEl, genEl, dayEl];
    const sorted = [...order].sort((a, b) => (counts[a] || 0) - (counts[b] || 0));
    eokbuYong = [sorted[0], sorted[1]].filter(Boolean);
    eokbuGisin = [];
    eokbuNote = '기운이 고르게 잡혀 있어 큰 약도 큰 병도 없습니다. 모자란 쪽을 채워 주는 기운이 이롭습니다.';
  }
  eokbuYong = [...new Set(eokbuYong)];
  eokbuGisin = [...new Set(eokbuGisin)].filter((e) => e && !eokbuYong.includes(e));

  /* 2) 조후 우선순위 — 겨울(한랭)·여름(조열)은 조후를 먼저 본다.
        단 사주가 약한데 조후 기운이 기신이면 억부를 먼저 하고 조후는 희신으로 곁들인다. */
  const jp = johu.primary;
  const js = johu.secondary;
  const extreme = johu.climate === '한랭' || johu.climate === '조열';
  const conflict = extreme && eokbuGisin.includes(jp);
  let yongsin;
  let priority;
  if (eokbuYong.includes(jp)) {
    yongsin = [jp, ...eokbuYong.filter((e) => e !== jp)];
    priority = extreme ? 'both' : 'eokbu';
  } else if (extreme && !conflict) {
    yongsin = [jp, ...eokbuYong];
    priority = 'johu';
  } else {
    yongsin = [...eokbuYong];
    priority = 'eokbu';
  }
  yongsin = [...new Set(yongsin)].filter(Boolean).slice(0, 2);

  let gisin = eokbuGisin.filter((e) => !yongsin.includes(e));
  const huisin = [];
  if (conflict) {
    huisin.push(jp);
    gisin = gisin.filter((e) => e !== jp);
  }
  if (jp && !yongsin.includes(jp) && !gisin.includes(jp) && !huisin.includes(jp)) huisin.push(jp);
  if (js && !yongsin.includes(js) && !gisin.includes(js) && !huisin.includes(js)) huisin.push(js);
  eokbuYong.forEach((e) => {
    if (!yongsin.includes(e) && !gisin.includes(e) && !huisin.includes(e)) huisin.push(e);
  });
  const huisinOut = [...new Set(huisin)].filter(Boolean).slice(0, 2);

  const yong0 = yongsin[0];
  /* v89 — 조후 문장은 기신을 권하지 않도록 다듬은 문장(johuText)을 why·johu.text 양쪽에 쓴다 */
  const johuText = johuAdviceText(johu, yongsin, gisin, huisinOut);
  const johuOut = { ...johu, text: johuText };
  const why = `${johu.monthBranchKo ? johu.monthBranchKo + '월 ' : ''}${johu.season}생으로 ${CLIMATE_WORD[johu.climate] || '고른'} 사주예요. `
    + `${strength.verdict === '신약' ? '기운이 약한 편이라 나를 받쳐 주는' : strength.verdict === '신강' ? '기운이 넘치는 편이라 밖으로 써 내는' : '기운이 고른 편이라 모자란 쪽을 채워 주는'} `
    + `${yong0}(${ELEM_WORD[yong0]}) 기운이 힘이 돼요. ${johuText}`;

  let note = eokbuNote;
  if (priority === 'johu') note += ` 태어난 계절(${johu.season})의 기운을 고르는 조후(調候)를 먼저 보아 ${jp} 기운을 첫 용신으로 잡았습니다.`;
  else if (priority === 'both') note += ` 억부와 조후가 같은 ${jp} 기운을 가리켜 더 또렷합니다.`;
  else if (conflict) note += ` 조후로는 ${jp} 기운이 계절을 눅여 주지만, 사주가 약해 과하게 쓰지 말고 ${huisinOut[0] || jp} 기운과 함께 부드럽게 곁들이면 좋습니다.`;
  if (huisinOut.length) note += ` 곁들이면 좋은 기운(희신)은 ${huisinOut.join('·')}입니다.`;

  return {
    yongsin,
    gisin,
    huisin: huisinOut,
    note,
    why,
    verdict: strength.verdict,
    primary: yong0,
    priority,
    eokbu: {
      yongsin: eokbuYong,
      gisin: eokbuGisin,
      note: eokbuNote,
      verdict: strength.verdict,
      factors: strength.factors || null,
    },
    johu: johuOut,
    yearGuide: yearGuideOf(yongsin, gisin, currentYear),
  };
}

/* ---------------- 대운 ---------------- */

/** 입춘~다음 입춘 사이 12절(節) 목록을 시간순으로 */
function jieSequence(year) {
  const names = ['소한', '입춘', '경칩', '청명', '입하', '망종', '소서', '입추', '백로', '한로', '입동', '대설'];
  const list = [];
  [year - 1, year, year + 1].forEach((y) => {
    const terms = getSolarTerms(y);
    names.forEach((name) => {
      const t = terms[TERM_INDEX_BY_NAME[name]];
      list.push({ name, jdUt: t.jdUt });
    });
  });
  return list.sort((a, b) => a.jdUt - b.jdUt);
}

/**
 * 대운. 남자+양년 또는 여자+음년이면 순행, 아니면 역행.
 * 3일을 1년으로 쳐서 대운수를 낸다.
 */
export function computeDaewun(result, gender, currentYear) {
  const yearStem = result.pillars.year.stem;
  const yangYear = STEM_YINYANG[yearStem] === '양';
  const forward = (gender === 'male') === yangYear;
  const birthJd = kstToJulian(result.solar.year, result.solar.month, result.solar.day,
    result.birthHour === null ? 12 : result.birthHour, 0);
  const jie = jieSequence(result.solar.year);
  let next = jie.find((t) => t.jdUt > birthJd);
  let prev = [...jie].reverse().find((t) => t.jdUt <= birthJd);
  if (!next) next = jie[jie.length - 1];
  if (!prev) prev = jie[0];
  const days = forward ? (next.jdUt - birthJd) : (birthJd - prev.jdUt);
  const startAge = Math.max(1, Math.round(days / 3));

  const monthCycle = monthPillarCycle(result);
  const list = [];
  const dayStem = result.pillars.day.stem;
  for (let i = 1; i <= 9; i += 1) {
    const cycle = ((monthCycle + (forward ? i : -i)) % 60 + 60) % 60;
    const p = cycleToPillar(cycle);
    const ageFrom = startAge + (i - 1) * 10;
    const ageTo = ageFrom + 9;
    const yearFrom = result.solar.year + ageFrom;
    const yearTo = result.solar.year + ageTo;
    list.push({
      index: i,
      pillar: { stem: p.stem, branch: p.branch, text: STEMS[p.stem] + BRANCHES[p.branch] },
      ageFrom,
      ageTo,
      yearFrom,
      yearTo,
      stemTenGod: tenGod(dayStem, p.stem),
      branchTenGod: branchTenGod(dayStem, p.branch),
      current: currentYear >= yearFrom && currentYear <= yearTo,
    });
  }
  return { forward, startAge, list, current: list.find((d) => d.current) || null };
}

/** 월주의 60갑자 인덱스 */
function monthPillarCycle(result) {
  for (let i = 0; i < 60; i += 1) {
    const p = cycleToPillar(i);
    if (p.stem === result.pillars.month.stem && p.branch === result.pillars.month.branch) return i;
  }
  return 0;
}

/* ---------------- 세운 · 월운 ---------------- */

const STEM_WEIGHT = { 식신: 1.0, 상관: -1.1, 편재: 0.8, 정재: 1.2, 편관: -0.6, 정관: 0.9, 편인: 0.3, 정인: 1.0, 비견: 0, 겁재: -0.9 };
const BRANCH_WEIGHT = { 육합: 1.5, 반합: 1.0, 충: -2.0, 형: -1.2, 파: -0.9, 해: -0.7 };

/**
 * 지지가 사주 안의 지지들과 맺는 관계를 위치별 무게로 합산한다.
 * 같은 글자가 여러 자리에 있으면 한 줄로 묶어 읽기 쉽게 만든다.
 */
export function branchScoreAgainst(result, branch) {
  const weights = { day: 1.0, month: 0.6, year: 0.5, time: 0.4 };
  const labels = { day: '일지', month: '월지', year: '년지', time: '시지' };
  const byBranch = new Map();
  ['day', 'year', 'month', 'time'].forEach((k) => {
    const p = result.pillars[k];
    if (!p) return;
    const pairs = branchPairs(branch, p.branch);
    if (!pairs.length) return;
    const key = p.branch;
    if (!byBranch.has(key)) byBranch.set(key, { branch: p.branch, pairs: [], weight: 0, labels: [] });
    const entry = byBranch.get(key);
    entry.labels.push(labels[k]);
    pairs.forEach((pair) => {
      if (!entry.pairs.some((x) => x.type === pair.type)) entry.pairs.push(pair);
      entry.weight += (BRANCH_WEIGHT[pair.type] || 0) * weights[k];
    });
  });

  let score = 0;
  const notes = [];
  byBranch.forEach((entry) => {
    score += entry.weight;
    const strongest = entry.pairs.reduce((best, cur) => (
      Math.abs(BRANCH_WEIGHT[cur.type] || 0) > Math.abs(BRANCH_WEIGHT[best.type] || 0) ? cur : best
    ), entry.pairs[0]);
    const chars = entry.pairs[0].text.split(' ')[0];
    const tokens = entry.pairs.map((x) => (x.type === '반합' && x.element ? `반합(${x.element})` : x.type));
    notes.push({
      type: strongest.type,
      types: entry.pairs.map((x) => x.type),
      weight: Math.round(entry.weight * 100) / 100,
      text: `${entry.labels.join('·')} ${BRANCHES[entry.branch]}와 ${chars} ${tokens.join('·')}`,
      target: entry.labels.join('·'),
    });
  });
  return { score, notes };
}

function gradeOf(score, scale = 'month') {
  if (scale === 'month') {
    if (score >= 2.0) return '상';
    if (score <= -2.0) return '주의';
    return '중';
  }
  if (score >= 3.2) return '길';
  if (score >= 1.4) return '조금 좋음';
  if (score <= -2.4) return '조심';
  if (score <= -1.0) return '약간 주의';
  return '평범';
}

/** 2027년 같은 해의 세운(年運) */
export function computeSewun(result, year) {
  const cycle = ((year - 1984) % 60 + 60) % 60;
  const p = cycleToPillar(cycle);
  const dayStem = result.pillars.day.stem;
  const stemTen = tenGod(dayStem, p.stem);
  const branchTen = branchTenGod(dayStem, p.branch);
  const bs = branchScoreAgainst(result, p.branch);
  const score = (STEM_WEIGHT[stemTen] || 0) * 0.8 + bs.score;
  const e = result.pillars.year;
  const d = result.pillars.day;
  return {
    year,
    pillar: { stem: p.stem, branch: p.branch, text: STEMS[p.stem] + BRANCHES[p.branch], stemChar: STEMS[p.stem], branchChar: BRANCHES[p.branch] },
    stemTenGod: stemTen,
    branchTenGod: branchTen,
    relations: bs.notes,
    isBenmyeong: p.stem === e.stem && p.branch === e.branch,      // 태어난 해와 같은 간지(본명년)
    isBogeum: p.stem === d.stem && p.branch === d.branch,         // 일주와 같은 간지(복음)
    age: year - result.solar.year,
    score: Math.round(score * 10) / 10,
    grade: gradeOf(score, 'month'),
  };
}

const BRANCH_START_TERM = ['소한', '입춘', '경칩', '청명', '입하', '망종', '소서', '입추', '백로', '한로', '입동', '대설'];

/**
 * 한 해 1~12월의 월운. 각 달은 그 달에 드는 절(節)부터 다음 달 절 전날까지.
 * 월건은 오호둔(五虎遁)으로 그 해(입춘 기준)의 년간에서 뽑는다.
 */
export function computeMonthly(result, year) {
  const dayStem = result.pillars.day.stem;
  const months = [];
  for (let m = 1; m <= 12; m += 1) {
    const startTerm = getSolarTerm(year, BRANCH_START_TERM[m - 1]);
    const nextTerm = m === 12 ? getSolarTerm(year + 1, '소한') : getSolarTerm(year, BRANCH_START_TERM[m]);
    const branch = m % 12; // 1월=丑(1), 2월=寅(2) … 12월=子(0)
    // 그 달이 속한 사주년(입춘 기준)
    const sajuYear = (m === 1) ? year - 1 : year;
    const yStem = ((sajuYear - 1984) % 10 + 10) % 10;
    const orderFromIn = (branch - 2 + 12) % 12;
    const stem = ((2 + 2 * (yStem % 5)) % 10 + orderFromIn) % 10;
    const stemTen = tenGod(dayStem, stem);
    const branchTen = branchTenGod(dayStem, branch);
    const bs = branchScoreAgainst(result, branch);
    const score = (STEM_WEIGHT[stemTen] || 0) + bs.score;
    const from = startTerm.kst;
    /* 다음 절 전날(한국시각). 절입 시각에서 정확히 하루를 빼야 절입이 12시 이후인 달도
       앞 달과 하루 겹치지 않는다(예: 2027년 9월 9/8~10/7, 10월 10/8~11/6). */
    const to = jdToCalendar(julianDay(nextTerm.kst.year, nextTerm.kst.month, nextTerm.kst.day, 12) - 1);
    months.push({
      year,
      month: m,
      pillar: { stem, branch, text: STEMS[stem] + BRANCHES[branch], stemChar: STEMS[stem], branchChar: BRANCHES[branch] },
      stemTenGod: stemTen,
      branchTenGod: branchTen,
      relations: bs.notes,
      period: { from: { month: from.month, day: from.day }, to: { month: to.month, day: to.day } },
      score: Math.round(score * 10) / 10,
      grade: gradeOf(score, 'month'),
    });
  }
  return months;
}

/* ---------------- 길일 · 주의일 ---------------- */


/** '거래·견적'과 '거래·수금'처럼 앞머리가 같은 항목은 하나만 남긴다 */
function uniqueByHead(list) {
  const seen = new Set();
  return [...new Set(list)].filter((item) => {
    const head = item.split('·')[0];
    if (seen.has(head)) return false;
    seen.add(head);
    return true;
  });
}

const DAY_LEVEL_TEXT = {
  길: '좋은 날',
  '조금 좋음': '무난히 좋은 날',
  평범: '평범한 날',
  '약간 주의': '살짝 조심할 날',
  조심: '조심할 날',
};

/**
 * 그날의 일진(日辰)만 계산한다. 사주를 넣지 않아도 오늘의 간지·오행을 보여 줄 때 쓴다.
 * @param {number} year 양력 연도
 * @param {number} month 양력 월
 * @param {number} day 양력 일
 */
export function dayPillarOf(year, month, day) {
  const jd = julianDay(year, month, day, 12);
  const cycle = dayCycleIndex(jd);
  const p = cycleToPillar(cycle);
  return {
    cycle,
    stem: p.stem,
    branch: p.branch,
    stemChar: STEMS[p.stem],
    branchChar: BRANCHES[p.branch],
    ganji: STEMS[p.stem] + BRANCHES[p.branch],
    ganjiKo: STEM_KO[p.stem] + BRANCH_KO[p.branch],
    stemKo: STEM_KO[p.stem],
    branchKo: BRANCH_KO[p.branch],
    stemElement: STEM_ELEMENT[p.stem],
    branchElement: BRANCH_ELEMENT[p.branch],
    stemYinYang: STEM_YINYANG[p.stem],
    branchYinYang: BRANCH_YINYANG[p.branch],
    animal: ZODIAC[p.branch],
  };
}

/** 하루(일진)를 사주에 비추어 평가 */
export function analyzeDay(result, year, month, day, options = {}) {
  const dayStem = result.pillars.day.stem;
  const jd = julianDay(year, month, day, 12);
  const cycle = dayCycleIndex(jd);
  const p = cycleToPillar(cycle);
  const stemTen = tenGod(dayStem, p.stem);
  const branchTen = branchTenGod(dayStem, p.branch);
  let score = (STEM_WEIGHT[stemTen] || 0);
  const plusReasons = [];
  const minusReasons = [];
  const good = [];
  const avoid = [];

  // 천을귀인
  if ((CHEONEUL[dayStem] || []).includes(p.branch)) {
    score += 2.0;
    plusReasons.push('천을귀인(天乙貴人)이 드는 날 — 막힌 일이 풀리고 도와주는 사람이 나타납니다');
    good.push('부탁·상담·관청 일');
  }
  if (MUNCHANG[dayStem] === p.branch) {
    score += 1.0;
    plusReasons.push('문창성(文昌星)이 드는 날 — 공부·서류·글과 말이 잘 풀립니다');
    good.push('시험·서류·계약서 작성');
  }
  // 일지·사주 지지와의 관계
  const bs = branchScoreAgainst(result, p.branch);
  score += bs.score;
  bs.notes.forEach((n) => {
    if (n.type === '육합') {
      plusReasons.push(`${n.text} — 마음이 맞고 일이 부드럽게 풀립니다`);
      good.push('약속·모임·가족 행사');
    } else if (n.type === '반합') {
      plusReasons.push(`${n.text} — 기운이 모여 뜻밖의 도움이나 거래가 붙습니다`);
      good.push('거래·견적·소개받기');
    } else if (n.type === '충') {
      minusReasons.push(`${n.text} — 흔들리는 날이라 큰 결정과 먼 길은 미루는 편이 좋습니다`);
      avoid.push('큰 계약·먼 길 운전·이사');
    } else if (n.type === '형') {
      minusReasons.push(`${n.text} — 말실수와 다툼이 나기 쉽습니다`);
      avoid.push('말다툼·소송·서두른 서명');
    } else if (n.type === '파') {
      minusReasons.push(`${n.text} — 약속이 어긋나기 쉬운 날입니다`);
      avoid.push('약속 시간 변경·먼 여행 출발');
    } else if (n.type === '해') {
      minusReasons.push(`${n.text} — 뒤에서 말이 돌기 쉬우니 구설을 피하세요`);
      avoid.push('뒷말·소문에 얹혀 가기');
    }
  });

  const stemGood = { 식신: '식사 대접·새로운 시도', 정재: '거래·수금·장보기', 편재: '영업·견적·소개', 정관: '관청·직장·공식 일', 정인: '병원 검진·서류 제출·공부' };
  const stemAvoid = { 상관: '윗사람과의 언쟁·무리한 요구', 겁재: '돈 빌려주기·보증·동업', 편관: '무리한 추진·과로', 편인: '잡생각·혼자 판단해 결론 내리기' };
  if (stemGood[stemTen]) good.push(stemGood[stemTen]);
  if (stemAvoid[stemTen]) avoid.push(stemAvoid[stemTen]);
  if (STEM_WEIGHT[stemTen] > 0) plusReasons.push(`일진 ${STEMS[p.stem]}${BRANCHES[p.branch]}의 ${stemTen} — ${TEN_GOD_MEANING[stemTen]}`);
  else if (STEM_WEIGHT[stemTen] < 0) minusReasons.push(`일진 ${STEMS[p.stem]}${BRANCHES[p.branch]}의 ${stemTen} — ${TEN_GOD_MEANING[stemTen]}`);
  else plusReasons.push(`일진 ${STEMS[p.stem]}${BRANCHES[p.branch]}의 ${stemTen}·${branchTen} — ${TEN_GOD_MEANING[stemTen]}`);

  const grade = gradeOf(score, 'day');
  const reasons = score < 0 ? [...minusReasons, ...plusReasons] : [...plusReasons, ...minusReasons];
  return {
    date: { year, month, day },
    cycle,
    ganji: STEMS[p.stem] + BRANCHES[p.branch],
    ganjiKo: STEM_KO[p.stem] + BRANCH_KO[p.branch],
    stemChar: STEMS[p.stem],
    branchChar: BRANCHES[p.branch],
    stemElement: STEM_ELEMENT[p.stem],
    branchElement: BRANCH_ELEMENT[p.branch],
    animal: ZODIAC[p.branch],
    stemTenGod: stemTen,
    branchTenGod: branchTen,
    score: Math.round(score * 10) / 10,
    grade,
    level: DAY_LEVEL_TEXT[grade],
    reasons,
    good: uniqueByHead(good),
    avoid: uniqueByHead(avoid),
  };
}

export const TEN_GOD_MEANING = {
  비견: '내 힘으로 밀고 나가는 자리',
  겁재: '경쟁과 지출이 따라붙는 자리',
  식신: '먹이고 베풀며 편안해지는 자리',
  상관: '말과 재주가 앞서 나가는 자리',
  편재: '크게 벌고 크게 쓰는 자리',
  정재: '성실하게 모으는 자리',
  편관: '책임과 압박이 실리는 자리',
  정관: '질서와 이름을 얻는 자리',
  편인: '혼자 깊어지고 생각이 많은 자리',
  정인: '배움과 도움을 받는 자리',
};

/**
 * 길일·주의일 목록. from부터 days일.
 */
export function computeAuspiciousDays(result, from, days = 62) {
  const list = [];
  const start = julianDay(from.year, from.month, from.day, 12);
  for (let i = 0; i < days; i += 1) {
    const cal = jdToCalendar(start + i);
    list.push(analyzeDay(result, cal.year, cal.month, cal.day));
  }
  const good = list.filter((d) => d.grade === '길').sort((a, b) => b.score - a.score);
  const caution = list.filter((d) => d.grade === '조심').sort((a, b) => a.score - b.score);
  const softGood = list.filter((d) => d.grade === '조금 좋음');
  const softBad = list.filter((d) => d.grade === '약간 주의');
  return { days: list, good, caution, softGood, softBad };
}

/** 오행 → 몸의 자리 */
/* v90 — 오행을 장기 이름 대신 컨디션 리듬의 결로만 적어 둔다(병·증상 단정 금지). */
export const ELEMENT_BODY = {
  목: { tone: '성장·시작의 기운', note: '뻗어 나가고 새로 시작하는 기운' },
  화: { tone: '열정·표현의 기운', note: '밖으로 타오르며 드러내는 기운' },
  토: { tone: '안정·중심의 기운', note: '가운데를 잡고 품는 기운' },
  금: { tone: '결단·정리의 기운', note: '맺고 끊고 정리하는 기운' },
  수: { tone: '지혜·휴식의 기운', note: '안으로 가라앉으며 쉬는 기운' },
};

/** 사주 전체를 한 번에 분석한다. */
export function analyzeChart(result, options = {}) {
  const gender = options.gender || 'male';
  const currentYear = options.currentYear || new Date().getFullYear();
  const pillars = result.pillars;
  const keys = ['year', 'month', 'day', 'time'];
  const dayStem = pillars.day.stem;

  const tenGods = {};
  keys.forEach((k) => {
    const p = pillars[k];
    if (!p) return;
    tenGods[k] = { stem: tenGod(dayStem, p.stem), branch: branchTenGod(dayStem, p.branch) };
  });

  const tenGodCounts = { 비겁: 0, 식상: 0, 재성: 0, 관성: 0, 인성: 0 };
  Object.values(tenGods).forEach((t) => {
    tenGodCounts[tenGodGroup(t.stem)] += 1;
    tenGodCounts[tenGodGroup(t.branch)] += 1;
  });

  const relations = [];
  for (let i = 0; i < keys.length; i += 1) {
    for (let j = i + 1; j < keys.length; j += 1) {
      const a = pillars[keys[i]];
      const b = pillars[keys[j]];
      if (!a || !b) continue;
      const label = { year: '년', month: '월', day: '일', time: '시' };
      stemPairs(a.stem, b.stem).forEach((r) => {
        relations.push({ ...r, where: `${label[keys[i]]}간-${label[keys[j]]}간`, a: a.stemChar, b: b.stemChar });
      });
      branchPairs(a.branch, b.branch).forEach((r) => {
        relations.push({ ...r, where: `${label[keys[i]]}지-${label[keys[j]]}지`, a: a.branchChar, b: b.branchChar });
      });
    }
  }

  const combinations = findCombinations(pillars);
  const strength = measureStrength(result);
  const yongsin = computeYongsin(strength, currentYear);
  const shensha = mergeShensha(findShensha(pillars), findExtendedShensha(result));
  const daewun = computeDaewun(result, gender, currentYear);

  /* 정통 명리 실전 통변 — 근묘화실 · 직업 적성 패턴 · 왕상휴수 · 육친궁 */
  const base = { tenGods, tenGodCounts, relations, combinations, strength, yongsin, shensha, daewun, dayStem };
  const agePhases = analyzeAgePhases(result, base);
  const jobType = analyzeJobType(result, base);
  const seasonState = analyzeSeasonState(result);
  const familyPalaces = analyzeFamilyPalaces(result);

  return {
    tenGods, tenGodCounts, relations, combinations, strength, yongsin, shensha, daewun, dayStem,
    agePhases, jobType, seasonState, familyPalaces,
  };
}

/* ===================================================================== */
/* 연애·배우자운 · 직업·진급운 · 함께하면 좋은 사주(귀인)                    */
/* ===================================================================== */

/** 12지지의 띠 이름 (子~亥) */
export const ZODIAC = ['쥐', '소', '호랑이', '토끼', '용', '뱀', '말', '양', '원숭이', '닭', '개', '돼지'];

const POS_BRANCH = { year: '년지', month: '월지', day: '일지', time: '시지' };
const POS_STEM = { year: '년간', month: '월간', day: '일간', time: '시간' };
const PILLAR_KEYS = ['year', 'month', 'day', 'time'];

/* ---------------- 연애 · 배우자운 ---------------- */

const SPOUSE_PALACE_NOTE = {
  비견: '배우자와 친구처럼 대등하게 지내는 자리입니다. 서로의 몫을 나누면 편하지만 주도권을 다투면 서먹해집니다.',
  겁재: '배우자와 힘을 겨루기 쉬운 자리입니다. 한 걸음 양보하는 쪽이 결국 오래 갑니다.',
  식신: '배우자에게 먹이고 챙기며 정을 쌓는 자리입니다. 말보다 손길로 마음을 보이는 분입니다.',
  상관: '배우자에게 할 말을 아끼지 않는 자리입니다. 솔직함이 무기가 되지만 말이 앞서면 상처가 됩니다.',
  편재: '배우자와 바깥일·돈 이야기를 함께 하는 자리입니다. 인연이 살림의 한 축을 맡습니다.',
  정재: '배우자가 살림과 재물을 단단히 잡아 주는 자리입니다. 생활을 함께 꾸리는 힘이 있습니다.',
  편관: '배우자에게 책임을 지고 이끌어 주는 자리입니다. 무게를 혼자 지면 관계가 굳습니다.',
  정관: '배우자와 예의와 질서를 지키는 자리입니다. 서로 존중할 때 가장 오래 갑니다.',
  편인: '배우자가 마음을 알아주는 벗이 되는 자리입니다. 서로의 혼자 있는 시간을 이해해 주면 깊어집니다.',
  정인: '배우자가 감싸 주고 챙겨 주는 자리입니다. 기대는 만큼 베풀어야 균형이 맞습니다.',
};

const PALACE_REL_NOTE = {
  육합: '배우자 자리가 육합으로 묶여 정이 잘 붙고 서로 챙기는 사이입니다',
  반합: '배우자 자리에 기운이 모여 인연이 살림의 힘으로 바뀝니다',
  충: '배우자 자리가 부딪혀 생활 리듬이 다르니 시간과 거리를 나누어 두세요',
  형: '배우자 자리에 형이 이어져 말과 일이 꼬이기 쉬우니 서두른 결정을 피하세요',
  파: '배우자 자리에 파가 들어 약속이 어긋나기 쉬우니 기대를 말로 확인하세요',
  해: '배우자 자리에 해가 들어 겉은 좋아도 속이 상하기 쉬우니 서운함을 미루지 마세요',
};

/**
 * 연애·배우자운의 계산 근거.
 *  - 배우자궁 = 일지(日支). 그 십성과 다른 글자와의 합·충·형을 봅니다.
 *  - 배우자성 = 남성은 재성(정재·편재), 여성은 관성(정관·편관). 어느 자리에 몇 개 있는지 셉니다.
 *  - 도화·홍염·천을귀인이 어느 자리에 있는지 함께 봅니다.
 *  - 지금 대운과 올해·내년 세운에 배우자성이 들어오는지 봅니다.
 */
export function analyzeLove(result, analysis, options = {}) {
  const genderKnown = options.gender === 'male' || options.gender === 'female';
  const gender = options.gender === 'female' ? 'female' : 'male';
  const currentYear = options.currentYear || new Date().getFullYear();
  const dayStem = result.pillars.day.stem;
  const dayBranch = result.pillars.day.branch;
  /* 배우자성: 남성은 재성, 여성은 관성. 성별을 모르면 어느 한 쪽으로 단정하지 않고
     두 기준을 함께 보되, 안내 문구에 ‘성별 모름’을 밝힌다(조용히 남성 기준이 되지 않도록). */
  const spouseGroup = genderKnown ? (gender === 'female' ? '관성' : '재성') : '재성·관성';
  const spouseGods = genderKnown
    ? (gender === 'female' ? ['정관', '편관'] : ['정재', '편재'])
    : ['정재', '편재', '정관', '편관'];
  const spouseLabel = genderKnown ? spouseGroup : '성별 모름 — 재성(남)·관성(여) 함께';
  const spouseGodsText = spouseGods.join('·');

  const palaceTen = branchTenGod(dayStem, dayBranch);
  const palace = {
    branch: dayBranch,
    char: BRANCHES[dayBranch],
    ko: BRANCH_KO[dayBranch],
    animal: ZODIAC[dayBranch],
    element: BRANCH_ELEMENT[dayBranch],
    tenGod: palaceTen,
    hiddenStems: BRANCH_HIDDEN[dayBranch].map((s) => STEMS[s]).join('·'),
    note: SPOUSE_PALACE_NOTE[palaceTen],
  };

  const palaceRelations = [];
  ['year', 'month', 'time'].forEach((k) => {
    const p = result.pillars[k];
    if (!p) return;
    branchPairs(dayBranch, p.branch).forEach((r) => {
      palaceRelations.push({
        where: POS_BRANCH[k],
        other: BRANCHES[p.branch],
        otherAnimal: ZODIAC[p.branch],
        type: r.type,
        text: r.text,
        weight: BRANCH_WEIGHT[r.type] || 0,
        note: PALACE_REL_NOTE[r.type] || '',
      });
    });
  });
  const palaceScore = Math.round(palaceRelations.reduce((s, r) => s + r.weight, 0) * 100) / 100;

  // 배우자성이 있는 자리
  const stars = [];
  PILLAR_KEYS.forEach((k) => {
    const p = result.pillars[k];
    if (!p) return;
    const sTen = tenGod(dayStem, p.stem);
    const bTen = branchTenGod(dayStem, p.branch);
    if (spouseGods.includes(sTen)) {
      stars.push({ where: POS_STEM[k], kind: '천간', god: sTen, char: p.stemChar, element: p.stemElement });
    }
    if (spouseGods.includes(bTen)) {
      stars.push({ where: POS_BRANCH[k], kind: '지지', god: bTen, char: p.branchChar, element: p.branchElement });
    }
  });
  const inPalace = stars.some((s) => s.where === '일지' || s.where === '일간');

  // 매력·인연의 신살
  const charm = analysis.shensha
    .filter((s) => ['도화살', '홍염살', '천을귀인'].includes(s.name))
    .map((s) => ({ name: s.name, at: s.at.join('·'), text: s.text }));

  // 지금 대운에 배우자성이 들어와 있는지
  const cur = analysis.daewun.current;
  const daewun = cur ? {
    pillar: cur.pillar.text,
    ages: `만 ${cur.ageFrom}~${cur.ageTo}세`,
    years: `${cur.yearFrom}~${cur.yearTo}년`,
    gods: `${cur.stemTenGod}·${cur.branchTenGod}`,
    hasSpouseStar: spouseGods.includes(cur.stemTenGod) || spouseGods.includes(cur.branchTenGod),
  } : null;

  // 올해·내년의 인연 흐름
  const years = [];
  for (let y = currentYear; y <= currentYear + 1; y += 1) {
    const s = computeSewun(result, y);
    const stemStar = spouseGods.includes(s.stemTenGod);
    const branchStar = spouseGods.includes(s.branchTenGod);
    const relTypes = branchPairs(dayBranch, s.pillar.branch).map((r) => r.type);
    const isCheoneul = (CHEONEUL[dayStem] || []).includes(s.pillar.branch);
    const dohwaBranches = [dayBranch, result.pillars.month.branch]
      .map((b) => (SAMHAP_STARS.find((g) => g.members.includes(b)) || {}).dohwa)
      .filter((v) => v !== undefined);
    const isDohwa = dohwaBranches.includes(s.pillar.branch);
    const notes = [];
    if (stemStar || branchStar) {
      const names = [stemStar ? s.stemTenGod : null, branchStar ? s.branchTenGod : null].filter(Boolean);
      notes.push(`${s.pillar.text}년에 배우자성(${[...new Set(names)].join('·')})이 들어와 인연이 눈앞에 드러납니다`);
    }
    if (isCheoneul) notes.push('천을귀인이 드는 해라 소개나 사람을 통해 좋은 인연이 들어옵니다');
    if (isDohwa) notes.push('도화가 드는 해라 사람을 끄는 매력이 올라갑니다');
    if (relTypes.includes('육합')) notes.push('일지와 육합해 연인·부부 사이가 부드럽게 풀립니다');
    if (relTypes.includes('반합')) notes.push('일지와 반합해 가까운 인연이 살림으로 이어지기 좋습니다');
    if (relTypes.includes('충')) notes.push('일지와 충이 걸려 관계가 흔들리기 쉬우니 큰 결정은 미루세요');
    if (relTypes.includes('형')) notes.push('일지와 형이 걸려 말다툼이 나기 쉽습니다');
    if (relTypes.includes('해')) notes.push('일지와 해가 걸려 서운한 일이 쌓이기 쉬우니 그날 풀어 두세요');
    if (!notes.length) notes.push(`${s.stemTenGod}·${s.branchTenGod}이 오는 해로, 인연보다 일과 생활이 먼저 바빠지는 흐름입니다`);
    years.push({
      year: y,
      pillar: s.pillar.text,
      stemTenGod: s.stemTenGod,
      branchTenGod: s.branchTenGod,
      grade: s.grade,
      hasSpouseStar: stemStar || branchStar,
      isCheoneul,
      isDohwa,
      relations: relTypes,
      note: `${notes.join('. ')}.`,
    });
  }

  return {
    gender,
    genderKnown,
    spouseGroup,
    spouseLabel,
    spouseGodsText,
    palace,
    palaceRelations,
    palaceScore,
    stars,
    inPalace,
    charm,
    daewun,
    years,
  };
}

/* ---------------- 직업 · 적성 · 진급운 ---------------- */

const CAREER_FAMILY = {
  관성: {
    title: '조직·관리·공직',
    jobs: '공직·회사 관리직·총무·인사·감독·법규·공공기관',
    reason: '책임과 질서를 지는 기운이 많아, 규칙이 있는 자리에서 이름을 얻습니다',
  },
  재성: {
    title: '영업·중개·실무 경영',
    jobs: '영업·중개·유통·금융·구매·자영업·장사',
    reason: '돈과 결과를 거두는 눈이 있어, 실적이 눈에 보이는 자리에서 살아납니다',
  },
  식상: {
    title: '교육·콘텐츠·기술',
    jobs: '강의·상담·판매·기술·요식·콘텐츠·미용·서비스',
    reason: '가진 것을 밖으로 꺼내 보여 줄 때 값이 붙는 사주입니다',
  },
  인성: {
    title: '연구·자격·돌봄',
    jobs: '교육·연구·의료·복지·문서·자격직·상담',
    reason: '배우고 익힌 것을 바탕으로 신뢰를 쌓는 자리에 맞습니다',
  },
  비겁: {
    title: '전문 독립·현장',
    jobs: '전문기술·1인 사업·현장직·자유직',
    reason: '내 힘으로 밀고 나가는 기운이 있어, 남 밑에서보다 자기 자리에서 삽니다',
  },
};

const ELEMENT_INDUSTRY = {
  목: '교육·출판·섬유·한방·약초·환경·원예·목재',
  화: '전기·전자·에너지·방송·미디어·요식·미용·조명',
  토: '부동산·건설·토목·농업·중개·보관·저장',
  금: '금속·기계·자동차·금융·법·군경·정밀기기',
  수: '무역·물류·유통·여행·IT·수산·운송',
};

const ELEMENT_ROLE = {
  목: '새로 열고 길러 내는 역할 — 기획·교육·인재 육성',
  화: '드러내고 알리는 역할 — 영업·홍보·발표·대외',
  토: '중심을 잡고 관리하는 역할 — 총무·조정·자산 관리',
  금: '정리하고 결단하는 역할 — 감사·품질·계약·마무리',
  수: '흐름을 읽는 역할 — 정보·분석·상담·중개',
};

/**
 * 직업·적성·진급운의 계산 근거.
 *  - 십성 비율로 어울리는 직종의 결을 뽑고,
 *  - 용신 오행으로 업종을, 일간 오행으로 일하는 방식을 짚고,
 *  - 관성·인성이 드는 대운·세운을 진급·시험·이직에 유리한 때로 모읍니다.
 */
export function analyzeCareer(result, analysis, options = {}) {
  const currentYear = options.currentYear || new Date().getFullYear();
  const tg = analysis.tenGodCounts;
  const total = Object.values(tg).reduce((a, b) => a + b, 0) || 1;

  const fits = Object.entries(tg)
    .filter(([, count]) => count > 0)
    .sort((a, b) => b[1] - a[1])
    .map(([group, count]) => ({
      group,
      count,
      share: Math.round((count / total) * 100),
      ...CAREER_FAMILY[group],
    }));

  const missing = Object.entries(tg).filter(([, count]) => count === 0).map(([g]) => g);

  const yongsin = analysis.yongsin.yongsin.filter(Boolean);
  const industries = yongsin.map((el) => ({
    element: el,
    list: ELEMENT_INDUSTRY[el],
    role: ELEMENT_ROLE[el],
  }));
  const dayEl = result.pillars.day.stemElement;

  // 관성·인성이 드는 대운 = 진급·시험·이직에 힘이 붙는 때
  const favorableDaewun = analysis.daewun.list
    .map((d) => {
      const groups = [tenGodGroup(d.stemTenGod), tenGodGroup(d.branchTenGod)];
      return {
        pillar: d.pillar.text,
        ages: `만 ${d.ageFrom}~${d.ageTo}세`,
        years: `${d.yearFrom}~${d.yearTo}년`,
        yearFrom: d.yearFrom,
        yearTo: d.yearTo,
        ageFrom: d.ageFrom,
        ageTo: d.ageTo,
        gods: `${d.stemTenGod}·${d.branchTenGod}`,
        official: groups.includes('관성'),
        study: groups.includes('인성'),
        current: d.current,
      };
    })
    .filter((d) => d.official || d.study);

  // 앞으로 6년의 세운 — 승진·시험·이직에 유리한 해와 조심할 해
  const years = [];
  for (let y = currentYear; y <= currentYear + 5; y += 1) {
    const s = computeSewun(result, y);
    const stemGroup = tenGodGroup(s.stemTenGod);
    const branchGroup = tenGodGroup(s.branchTenGod);
    const official = stemGroup === '관성' || branchGroup === '관성';
    const study = stemGroup === '인성' || branchGroup === '인성';
    const clash = s.relations.some((r) => ['충', '형'].includes(r.type));
    const notes = [];
    if (official) {
      const gods = [s.stemTenGod, s.branchTenGod].filter((g) => tenGodGroup(g) === '관성');
      notes.push(`관성(${[...new Set(gods)].join('·')})이 들어와 승진·직책·시험에 힘이 붙는 해`);
    }
    if (study) {
      const gods = [s.stemTenGod, s.branchTenGod].filter((g) => tenGodGroup(g) === '인성');
      notes.push(`인성(${[...new Set(gods)].join('·')})이 들어와 자격·공부·문서에 좋은 해`);
    }
    if (clash) notes.push('사주와 충·형이 걸려 자리 이동이나 사람 문제가 생기기 쉬우니 서두르지 마세요');
    if (!notes.length) notes.push(`${s.stemTenGod}·${s.branchTenGod}의 해로, 하던 일을 이어 가며 실력을 쌓기 좋은 흐름입니다`);
    let tone = '평범';
    if (official && !clash) tone = '길';
    else if (official && clash) tone = '조건부';
    else if (study && !clash) tone = '조금 좋음';
    else if (clash) tone = '주의';
    years.push({
      year: y,
      pillar: s.pillar.text,
      stemTenGod: s.stemTenGod,
      branchTenGod: s.branchTenGod,
      official,
      study,
      clash,
      grade: s.grade,
      tone,
      note: `${notes.join('. ')}.`,
    });
  }

  return {
    fits,
    missing,
    dayElement: dayEl,
    ageNow: currentYear - result.solar.year,
    yongsin,
    industries,
    favorableDaewun,
    years,
    counts: tg,
  };
}

/* ---------------- 함께하면 좋은 사주 (귀인) ---------------- */

const ELEM_STEMS = { 목: [0, 1], 화: [2, 3], 토: [4, 5], 금: [6, 7], 수: [8, 9] };
// 각 오행이 왕한 지지 — 토는 계절이 바뀌는 진·술·축·미월
const ELEM_BRANCHES = { 목: [2, 3, 4], 화: [5, 6, 7], 금: [8, 9, 10], 수: [11, 0, 1], 토: [1, 4, 7, 10] };
const ELEM_SEASON = {
  목: '봄(2~4월)에 태어난 분',
  화: '여름(5~7월)에 태어난 분',
  토: '환절기(1·4·7·10월 무렵)에 태어난 분',
  금: '가을(8~10월)에 태어난 분',
  수: '겨울(11~1월)에 태어난 분',
};

/**
 * 같이 있으면 좋은 사주(귀인)의 계산 근거.
 *  - 천을귀인이 되는 지지(띠)
 *  - 일지·월지와 육합·삼합이 되는 지지(띠)
 *  - 내 용신 오행을 넉넉히 가진 일간과 태어난 계절
 *  - 반대로 일지와 충·형이 되어 부딪히기 쉬운 지지
 */
export function analyzeCompanion(result, analysis) {
  const dayStem = result.pillars.day.stem;
  const dayBranch = result.pillars.day.branch;
  const monthBranch = result.pillars.month.branch;
  const myBranches = PILLAR_KEYS.filter((k) => result.pillars[k]).map((k) => result.pillars[k].branch);

  const item = (branch, extra) => ({
    branch,
    char: BRANCHES[branch],
    animal: ZODIAC[branch],
    element: BRANCH_ELEMENT[branch],
    already: myBranches.includes(branch),
    ...extra,
  });

  const cheoneul = [...new Set(CHEONEUL[dayStem] || [])]
    .map((b) => item(b, {
      source: '천을귀인',
      note: `${BRANCHES[b]}(${ZODIAC[b]}띠) — 막힐 때 손을 잡아 주는 귀인의 띠`,
    }));

  const hap = [];
  const pushHap = (branch, type, base, pairText) => {
    const found = hap.find((h) => h.branch === branch);
    if (found) {
      if (!found.types.includes(type)) found.types.push(type);
      if (!found.bases.includes(base)) found.bases.push(base);
      if (pairText && !found.pairs.includes(pairText)) found.pairs.push(pairText);
      return;
    }
    hap.push({ ...item(branch, {}), types: [type], bases: [base], pairs: pairText ? [pairText] : [] });
  };
  [{ branch: dayBranch, label: '일지' }, { branch: monthBranch, label: '월지' }].forEach(({ branch, label }) => {
    const yuk = YUKHAP[branch];
    if (yuk !== undefined) {
      const lo = Math.min(branch, yuk), hi = Math.max(branch, yuk);
      pushHap(yuk, '육합', label, `${BRANCHES[lo]}${BRANCHES[hi]} 육합`);
    }
    TRIADS.forEach((t) => {
      if (!t.members.includes(branch)) return;
      const trio = t.members.map((m) => BRANCHES[m]).join('');
      t.members.filter((m) => m !== branch).forEach((m) => pushHap(m, `삼합(${t.element})`, label, `${trio} 삼합(${t.element})`));
    });
  });

  const avoid = [];
  const pushAvoid = (branch, type, note, pairText) => {
    const found = avoid.find((a) => a.branch === branch);
    if (found) {
      if (!found.types.includes(type)) {
        found.types.push(type);
        found.notes.push(note);
      }
      if (pairText && !found.pairs.includes(pairText)) found.pairs.push(pairText);
      return;
    }
    avoid.push({ ...item(branch, {}), types: [type], notes: [note], pairs: pairText ? [pairText] : [] });
  };
  const chung = CHUNG[dayBranch];
  if (chung !== undefined) {
    pushAvoid(chung, '충', '일지와 부딪혀 생활 리듬이 어긋나기 쉽습니다. 미워할 띠가 아니라 거리와 시간을 나눌 띠입니다.',
      `${BRANCHES[chung]}${BRANCHES[dayBranch]} 충`);
  }
  /* 형(刑) — branchPairs()와 같은 양방향 기준으로 후보 지지 0..11을 하나씩 맞대어 본다.
     예전에는 HYUNG[일지]·HYUNG[월지]만 한 방향으로 훑어, 寅 일지가 申을 놓치는 식의
     비대칭이 생겼다(巳·申은 서로 형인데 HYUNG[寅]에는 巳만 있음).
     이제 후보 지지 b가 일지·월지 어느 쪽과 형을 이루면(어느 방향이든) 회피 띠로 올린다. */
  for (let b = 0; b < 12; b += 1) {
    const dayHy = branchPairs(b, dayBranch).filter((p) => p.type === '형');
    const monthHy = b !== dayBranch ? branchPairs(b, monthBranch).filter((p) => p.type === '형') : [];
    if (dayHy.length) {
      pushAvoid(b, '형', '일지와 형이 되어 말과 일이 꼬이기 쉽습니다. 함께 일할 때는 역할을 또렷이 나누세요.', dayHy[0].text);
    }
    if (monthHy.length) {
      pushAvoid(b, '형', '월지와 형이 되어 일과 사회생활에서 부딪히기 쉽습니다.', monthHy[0].text);
    }
  }

  const yongsin = (analysis.yongsin.yongsin || []).filter(Boolean);
  const avoidByBranch = new Map(avoid.map((a) => [a.branch, a]));
  const zh = (b) => `${BRANCHES[b]}(${ZODIAC[b]}띠)`;

  /* v90 — 띠 3단 분류(100% 명리 근거) — 한 띠는 반드시 한 단에만 나온다.
     ① 잘 맞는 띠(순수 길): 천을귀인·용신(오행)·육합·삼합이면서 충·형이 하나도 없는 띠
     ② 도움과 부딪힘이 함께 오는 띠(양면): 용신·귀인·합이면서 충·형도 걸린 띠 — 두 이유를 모두 밝힌다
     ③ 거리를 둘 띠(주의): 충·형만 있고 용신·귀인·합이 없는 띠
     종전에는 충·형이 걸린 띠가 '기운이 통하는 띠'와 '거리를 둘 띠'에 동시에 올라 모순이 생겼다. */
  const posMap = new Map();   /* branch → { elements: [], cheoneul, hap: [{types, bases}] } */
  const addPos = (b, patch) => {
    if (!posMap.has(b)) posMap.set(b, { elements: [], cheoneul: false, hap: [] });
    const p = posMap.get(b);
    if (patch.element && !p.elements.includes(patch.element)) p.elements.push(patch.element);
    if (patch.cheoneul) p.cheoneul = true;
    if (patch.hap) p.hap.push(patch.hap);
    return p;
  };
  yongsin.forEach((el) => (ELEM_BRANCHES[el] || []).forEach((b) => addPos(b, { element: el })));
  cheoneul.forEach((c) => addPos(c.branch, { cheoneul: true }));
  hap.forEach((h) => addPos(h.branch, { hap: { types: h.types.slice(), bases: h.bases.slice(), pairs: (h.pairs || []).slice() } }));

  const factorsOf = (pos) => (pos ? [
    ...pos.elements.map((el) => `${el}(용신)`),
    ...(pos.cheoneul ? ['천을귀인'] : []),
    ...pos.hap.map((h) => `${h.pairs.join('·')}(${h.bases.join('·')})`),
  ] : []);

  const tiers = { good: [], mixed: [], caution: [] };
  for (let b = 0; b < 12; b += 1) {
    const pos = posMap.get(b);
    const av = avoidByBranch.get(b);
    const base = { branch: b, char: BRANCHES[b], animal: ZODIAC[b], already: myBranches.includes(b) };
    const factors = factorsOf(pos);
    if (pos && av) {
      tiers.mixed.push({ ...base, factors, elements: pos.elements.slice(), conflicts: av.pairs.slice(),
        types: av.types.slice(), notes: av.notes.slice() });
    } else if (pos) {
      tiers.good.push({ ...base, factors });
    } else if (av) {
      tiers.caution.push({ ...base, conflicts: av.pairs.slice(), types: av.types.slice(), notes: av.notes.slice() });
    }
  }

  const goodSet = new Set(tiers.good.map((x) => x.branch));
  const mixedSet = new Set(tiers.mixed.map((x) => x.branch));

  const people = yongsin.map((el) => {
    const all = (ELEM_BRANCHES[el] || []);
    const pure = all.filter((b) => goodSet.has(b));
    const mixed = all.filter((b) => mixedSet.has(b));
    return {
      element: el,
      /* v90 — '庚경 일간'처럼 한자·한글이 뒤섞이던 표기를 '경(庚)'으로 다듬는다 */
      dayMasters: (ELEM_STEMS[el] || []).map((i) => `${STEM_KO[i]}(${STEMS[i]})`),
      branches: all.map(zh),
      pureBranches: pure.map(zh),
      mixedBranches: mixed.map(zh),
      season: ELEM_SEASON[el],
    };
  });

  const cheoneulPure = cheoneul.filter((c) => goodSet.has(c.branch));
  const cheoneulMixed = cheoneul.filter((c) => mixedSet.has(c.branch));
  const hapPure = hap.filter((h) => goodSet.has(h.branch));
  const hapMixed = hap.filter((h) => mixedSet.has(h.branch));

  // 이미 곁에 있는 띠와 새로 만나면 좋은 띠를 구분
  const near = hapPure.filter((h) => h.already);
  const fresh = hapPure.filter((h) => !h.already);

  return {
    cheoneul,
    cheoneulPure,
    cheoneulMixed,
    hap,
    hapPure,
    hapMixed,
    near,
    fresh,
    avoid,
    good: tiers.good,
    mixed: tiers.mixed,
    caution: tiers.caution,
    tiers,
    yongsin,
    people,
    myZodiac: ZODIAC[dayBranch],
    dayBranch: BRANCHES[dayBranch],
    monthBranch: BRANCHES[monthBranch],
  };
}

/* ===================================================================== */
/* 정통 명리 실전 통변 — 근묘화실 · 직업 적성 · 왕상휴수 · 육친궁 · 확장 신살*/
/* ===================================================================== */

/* ---------- 1) 근묘화실(根苗花實) — 사주로 읽어 보는 내 인생의 네 시절 (v90) ----------
   v89 — 교과서 설명을 걷어 내고 "내 사주로 이랬을 거예요"로 직접 이야기.
   v90 — 네 기둥(년주·월주·일주·시주)의 천간·지지 십성과 관계를 그대로 살려
   · 년주 = 어린 시절 · 집안 분위기 · 어릴 적 성격 (1~15세)
   · 월주 = 부모님(기질·지원) · 청년기 사회에 자리 잡은 모습 (16~32세)
   · 일주 = 속마음 기질 · 배우자/동반자의 결 · 중년 삶의 중심 (33~48세)
   · 시주 = 자녀 복 · 자식과의 거리/관계 · 말년에 남는 결실 (49세 이후)
   로 유추한다. 십성 이름은 머리줄 괄호 (편관·편인)에만 작게 두고 본문은 일상어만 쓴다. */

const AGE_PHASE_DEFS = [
  {
    key: 'year', name: '어린 시절', hanja: '', period: '초년', ages: '1~15세',
    theme: '집안 분위기 · 어릴 적 성격',
    scope: '집안 분위기와 어린 시절의 환경',
  },
  {
    key: 'month', name: '청년기', hanja: '', period: '청년', ages: '16~32세',
    theme: '부모님 · 사회 첫걸음',
    scope: '부모님의 기질·지원과 사회에 자리 잡던 때',
  },
  {
    key: 'day', name: '중년기', hanja: '', period: '중년', ages: '33~48세',
    theme: '나 · 배우자',
    scope: '속마음 기질과 배우자, 중년 삶의 중심',
  },
  {
    key: 'time', name: '말년기', hanja: '', period: '말년', ages: '49세 이후',
    theme: '자식 · 말년 결실',
    scope: '자녀 복과 자식과의 거리, 말년의 결실',
  },
];

/* 년주 천간(드러난 어릴 적 성격) · 지지(집안 분위기) — 십성 이름 그대로 찾는다 */
const AGE_YEAR_STEM = {
  비견: '어릴 적부터 제 생각을 또박또박 말하고 또래 사이에서 앞에 서는 아이였어요.',
  겁재: '어릴 적부터 지기 싫어하는 기가 세고, 친구들 사이에서 좀처럼 물러서지 않는 아이였어요.',
  식신: '어릴 적부터 말과 재주가 또래보다 먼저 트여, 어른들 앞에서도 재롱을 잘 떨었어요.',
  상관: '어릴 적부터 말솜씨가 좋고 어른 앞에서도 할 말은 다 하는 아이였어요.',
  편재: '어릴 적부터 바깥 구경과 새것에 눈이 멀어, 집에 가만히 있기 어려운 아이였어요.',
  정재: '어릴 적부터 어른이 시킨 심부름을 야무지게 해내는, 알뜰한 아이였어요.',
  편관: '어른의 기대와 규율이 또래보다 일찍 어깨에 얹혀, 눈치가 빠르고 책임감이 센 아이였어요.',
  정관: '예의와 규칙을 잘 지켜 어른들에게 신임받는, 반듯한 아이였어요.',
  편인: '호기심이 남달라 혼자 파고들며 노는 시간을 좋아하고, 생각이 많은 아이였어요.',
  정인: '배우기를 좋아하고 윗대의 사랑을 넉넉히 받으며 자란 아이였어요.',
};
const AGE_YEAR_BRANCH = {
  비견: '집안에는 형제·친척이 오가며 서로 제 몫을 스스로 챙기는 자립적인 분위기가 있었어요.',
  겁재: '집안에 또래 형제·친척이 많아, 어릴 때부터 나눠 갖고 부대끼며 자라는 분위기였어요.',
  식신: '집안에는 말과 웃음, 먹거리가 도는 푸근한 분위기가 깔려 있었어요.',
  상관: '집안에는 하고 싶은 말을 숨기지 않고 재주를 재촉하는 기색이 있었어요.',
  편재: '집안에는 살림과 바깥일을 부지런히 오가며 돈 이야기가 자연스럽게 오가는 분위기였어요.',
  정재: '집안에는 근검절약하고 살림을 단단히 챙기는 알뜰한 분위기였어요.',
  편관: '집안에는 규율과 기대가 살짝 빡빡하게 얹혀, 어린 마음이 일찍 어른이 되곤 했어요.',
  정관: '집안에는 예의와 격식을 챙기는 반듯한 분위기가 흘렀어요.',
  편인: '집안에는 배움·신앙·전통을 귀하게 여기거나 조용히 자기 안을 들여다보는 기색이 깔려 있었어요.',
  정인: '집안에는 윗대의 돌봄과 배움이 넉넉해 아이를 감싸 주는 분위기였어요.',
};

/* 월주 천간(부모님의 기질·지원) · 지지(청년기에 사회에 자리 잡은 모습) */
const AGE_MONTH_STEM = {
  비견: '부모님이 자식과 친구처럼 대등하게 대해 주는 분이었어요.',
  겁재: '부모님은 매사에 지기 싫어하는 기가 센 기질이라, 자식에게도 제 몫은 스스로 챙기라고 가르쳤어요.',
  식신: '부모님이 먹이고 베풀기를 좋아하며, 자식의 재주를 말로 살려 주는 분이었어요.',
  상관: '부모님은 표현이 분명하고 재주를 앞세우는 분이라, 자식의 말솜씨를 일찍 키워 주었어요.',
  편재: '아버지가 바깥일과 돈을 쥐고 부지런히 뛰어다니는 분이라, 자식에게도 경제 감각을 일찍 심어 주었어요.',
  정재: '부모님이 알뜰하게 살림을 꾸리는 분이라, 자식도 생활의 기틀을 물려받았어요.',
  편관: '부모님의 기대와 규율이 유달리 컸고, 자식이 어른스럽게 자라기를 바라는 분이었어요.',
  정관: '부모님이 예의와 책임을 중요하게 여기는 반듯한 분이라, 자식도 그 규율을 배웠어요.',
  편인: '부모님이 배움과 생각을 귀하게 여기며, 자식이 자기 길을 찾도록 뒤에서 도와주는 분이었어요.',
  정인: '부모님이 자식을 감싸고 배움을 넉넉히 대 주는 따뜻한 지원이었어요.',
};
const AGE_MONTH_BRANCH = {
  비견: '청년기에는 내 힘으로 뚝심 있게 길을 열어, 또래 사이에서 제 자리를 인정받았을 거예요.',
  겁재: '청년기에는 경쟁이 붙는 자리에서 지지 않고 부딪혀 이겨 내며 자리를 잡았을 거예요.',
  식신: '청년기에는 재주와 말솜씨로 사람들 앞에 서고, 꾸준히 베풀어 인정받았을 거예요.',
  상관: '청년기에는 표현과 재주로 두각을 드러내, 윗사람에게도 할 말은 하는 사람이었을 거예요.',
  편재: '청년기에는 일과 돈이 일찍 붙어 성실함으로 인정받으며 지냈을 거예요.',
  정재: '청년기에는 맡은 일을 알뜰히 챙겨 차곡차곡 모으는 성실함으로 신임을 얻었을 거예요.',
  편관: '청년기에는 사회의 기대와 책임이 어깨에 얹혀, 고된 자리도 마다하지 않고 버텨 냈을 거예요.',
  정관: '청년기에는 조직과 규율 안에서 자리를 잡고, 맡은 역할을 반듯하게 해내 신임을 얻었을 거예요.',
  편인: '청년기에는 배움과 자격, 혼자 깊이 파고드는 분야에서 자기 자리를 찾았을 거예요.',
  정인: '청년기에는 윗사람의 도움과 배움을 바탕으로 안정된 자리로 들어갔을 거예요.',
};

/* 일주 천간(일간) — 속마음 기질. 일간 이름 그대로 찾는다 */
const AGE_DAY_STEM = {
  甲: '속마음은 곧게 뻗은 큰 나무처럼 옳다고 믿는 일엔 물러서지 않고 앞장서지만, 답답하게 막히는 건 견디기 어려워해요.',
  乙: '속마음은 바람에 흔들리며 자라는 덩굴처럼 유연하고 사람 사이를 잇는 감각이 좋지만, 눈치를 보느라 속으로 참는 일이 많아요.',
  丙: '속마음은 하늘 높이 뜬 해처럼 기쁨도 서운함도 숨기지 못할 만큼 시원하고, 사람을 끌어모으는 밝음이 있어요.',
  丁: '속마음은 어둠을 밝히는 등불처럼 섬세하고 따뜻해, 남의 작은 서운함까지 알아차리느라 혼자 오래 곱씹어요.',
  戊: '속마음은 우뚝 선 큰 산처럼 쉽게 흔들리지 않고 묵묵히 중심을 지키지만, 속을 잘 드러내지 않아 답답해 보이기도 해요.',
  己: '속마음은 씨앗을 키우는 기름진 밭처럼 알뜰하고 포근해, 남을 위해 조용히 뒤에서 애쓰다 혼자 짐을 지기 쉬워요.',
  庚: '속마음은 벼려지지 않은 무쇠처럼 옳고 그름이 분명하고 결심하면 곧장 행동으로 옮기지만, 직선적인 말이 날카롭게 닿기 쉬워요.',
  辛: '속마음은 잘 다듬어진 보석처럼 섬세하고 자존심이 또렷해, 겉은 담담해도 안으로는 옳고 아름다운 것을 예리하게 가려내요.',
  壬: '속마음은 큰 바다와 긴 강물처럼 작은 일에 얽매이지 않고 크게 보며 품지만, 흐름을 따라가다 자기 것을 놓치기 쉬워요.',
  癸: '속마음은 이슬비와 시냇물처럼 조용하지만 사람의 마음을 읽는 직관이 밝고, 생각이 많아 밤에 잠을 설치기 쉬워요.',
};
/* 일주 지지(배우자 자리) — 동반자의 결 */
const AGE_DAY_BRANCH = {
  비견: '배우자 자리에는 친구처럼 대등한 기운이 앉아, 서로의 몫을 나누면 편하지만 주도권을 다투면 서먹해져요.',
  겁재: '배우자 자리에는 힘을 겨루는 기운이 앉아, 한 걸음 양보하는 쪽이 결국 관계를 오래 가져가요.',
  식신: '배우자 자리에는 먹이고 챙기는 기운이 앉아, 말보다 손길로 정을 보이는 동반자를 만나요.',
  상관: '배우자 자리에는 할 말을 아끼지 않는 기운이 앉아, 솔직함이 무기가 되지만 말이 앞서면 상처가 돼요.',
  편재: '배우자 자리에는 바깥일과 돈을 함께 굴리는 기운이 앉아, 인연이 살림의 한 축을 맡아요.',
  정재: '배우자 자리에는 살림과 재물을 단단히 챙기는 기운이 앉아, 배우자가 생활을 붙들어 주는 자리예요.',
  편관: '배우자 자리에는 책임을 지는 기운이 앉아, 내가 이끌어 주는 만큼 무게를 혼자 지면 관계가 굳어요.',
  정관: '배우자 자리에는 예의와 질서를 지키는 기운이 앉아, 서로 존중할 때 가장 오래 가요.',
  편인: '배우자 자리에는 마음을 알아주는 벗 같은 기운이 앉아, 서로의 혼자 있는 시간을 이해해 주면 깊어져요.',
  정인: '배우자 자리에는 감싸 주고 챙겨 주는 기운이 앉아, 기대는 만큼 베풀어야 균형이 맞아요.',
};
/* 일주 지지 묶음 — 중년 삶의 중심 */
const AGE_DAY_GROUP = {
  비겁: '중년에는 내 뜻대로 판을 열며 동료와 겨루고 손잡는 자리에서 삶의 중심을 잡았을 거예요.',
  식상: '중년에는 표현과 재주로 이름을 얻으며 지낸 시기였을 거예요.',
  재성: '중년에는 살림과 재물이 함께 굵어지는 시기였을 거예요.',
  관성: '중년에는 책임과 자리가 무거워지며 예의로 사람을 대하던 시기였을 거예요.',
  인성: '중년에는 배움과 돌봄이 삶의 중심이 된 시기였을 거예요.',
};

/* 시주 천간(자녀 복·자녀의 결) · 지지(자식과의 거리·말년 결실) */
const AGE_TIME_STEM = {
  비견: '자녀가 친구처럼 곁을 지키는 사이로, 말년에 자녀와 대등하게 지내요.',
  겁재: '자녀가 기가 세고 자기 주장이 또렷해, 일찍 독립하는 사이예요.',
  식신: '자녀가 먹고 베푸는 복이 있고 재주가 닮아, 말년에 자녀 덕을 봐요.',
  상관: '자녀가 말솜씨와 재주가 밖으로 잘 터져, 자기 길을 뚜렷하게 가는 사이예요.',
  편재: '자녀가 바깥일과 돈을 챙기는 활동적인 사람으로 자라, 말년에도 손때가 오가요.',
  정재: '자녀가 알뜰하고 성실해, 제 살림을 단단히 꾸리는 복이 있어요.',
  편관: '자녀가 책임과 자리를 일찍 짊어져, 말년에도 기대와 걱정이 함께 가는 사이예요.',
  정관: '자녀가 예의 바르고 반듯하게 자라, 말년에 자녀의 자리가 또렷해져요.',
  편인: '자녀가 생각이 깊고 자기 세계가 뚜렷해, 거리는 있어도 정이 깊은 사이예요.',
  정인: '자녀가 배움에 밝고 부모를 챙겨, 말년의 든든한 의지가 돼요.',
};
const AGE_TIME_BRANCH = {
  비견: '말년에는 자녀와 친구처럼 지내며 내 힘으로 서는 결이에요.',
  겁재: '말년에는 자녀와 힘을 겨루지 않고 거리를 지키는 쪽이 편해요.',
  식신: '말년에는 재주와 취미가 꽃피고 자녀와 말이 통할 결이에요.',
  상관: '말년에도 재주와 표현이 살아 있어, 자녀와 솔직하게 말이 오가는 결이에요.',
  편재: '말년에는 그동안 굴린 돈과 사람이 결실로 드러나고, 자녀와 바깥 활동이 이어져요.',
  정재: '말년에는 그동안 모아 둔 것이 결실로 드러나 알뜰한 노후가 돼요.',
  편관: '말년에는 자녀의 자리와 책임이 또렷해질 결이에요.',
  정관: '말년에는 자녀가 제자리에 서고, 예의와 질서가 갖춰진 결이에요.',
  편인: '말년에는 배움과 생각이 더 깊어져, 혼자만의 시간에서 충만함을 찾는 결이에요.',
  정인: '말년에는 배움과 돌봄이 이어져, 마음이 더 깊고 넉넉해지는 결이에요.',
};

/* 천간 묶음 + 지지 묶음이 만나 한층 또렷해지는 결 — 있으면 한 줄 덧붙인다 */
const AGE_PHASE_COMBO = {
  year: {
    '관성-인성': '그 기대를 배움과 생각으로 받아내는 힘이 어릴 적부터 붙었어요.',
    '인성-관성': '집안의 기대가 배움의 씨앗이 되어, 생각이 깊고 예의 바른 아이로 자랐어요.',
    '식상-재성': '보여 주고 만드는 재주가 살림과 돈의 감각으로 이어지는 집안이었어요.',
    '재성-식상': '집안의 살림 감각과 아이의 재주가 맞물려, 손끝이 밝은 아이로 자랐어요.',
    '관성-관성': '규율이 두 겹으로 얹혀, 어린 마음이 일찍 어른 자리를 배웠어요.',
    '인성-인성': '배움이 겹겹이 쌓인 집안이라, 어린 시절부터 책을 가까이하고 혼자 생각할 줄 아는 아이로 자랐어요.',
    '비겁-비겁': '또래와 부대끼며 제 몫을 스스로 지키는 아이로 자랐어요.',
    '재성-재성': '살림과 돈 이야기가 늘 오가는 집안에서 생활 감각이 일찍 눈떴어요.',
    '식상-식상': '말과 재주가 집안에서 늘 오가, 표현이 빠른 아이로 자랐어요.',
    '관성-재성': '어른의 기대가 돈·살림과 얽혀, 어릴 적부터 현실 감각이 밝았어요.',
    '재성-관성': '집안의 살림이 규율과 맞물려, 한 번 맡은 일은 끝까지 해내는 아이였어요.',
    '비겁-관성': '또래와 부대끼는 가운데 규율이 얹혀, 자기 주장과 책임감을 함께 배웠어요.',
    '식상-관성': '재주와 표현이 기대와 만나, 어른들이 일찍 알아보는 아이였어요.',
    '인성-식상': '배움이 말과 재주로 풀려나, 어른들 눈에 띄는 아이였어요.',
    '비겁-식상': '또래와 어울리며 재주를 펼쳐, 친구들 사이의 중심이 되는 아이였어요.',
    '식상-비겁': '재주와 말이 여럿 사이에서 빛나, 또래의 부러움을 샀어요.',
  },
  month: {
    '식상-재성': '재주를 펼쳐 곧바로 밥벌이로 이어 붙여, 손끝이 밝다는 말을 들었을 거예요.',
    '재성-식상': '살림 감각과 재주가 맞물려, 사람을 먹이고 챙기는 일로 자리를 잡았을 거예요.',
    '관성-관성': '규율이 두 겹으로 얹혀, 남들보다 일찍 어른 대접을 받으며 지냈을 거예요.',
    '관성-인성': '윗사람의 기대를 배움으로 받아내며, 배운 것으로 자리를 잡았을 거예요.',
    '인성-관성': '배움과 도움 위에 책임이 얹혀, 조직 안에서 차근차근 자리를 넓혔을 거예요.',
    '비겁-관성': '또래와 어깨를 나란히 하며 내 몫을 스스로 세워 나간 청년기였을 거예요.',
    '비겁-비겁': '동료와 힘을 합쳐 판을 열어, 혼자보다 함께 이룬 청년기였을 거예요.',
    '관성-재성': '책임이 돈과 만나, 일찍부터 살림을 맡아 꾸려 나갔을 거예요.',
    '재성-관성': '돈을 만지며 책임도 함께 지어, 일찍부터 믿음을 얻는 자리에 섰을 거예요.',
    '인성-인성': '배움과 돌봄이 겹쳐, 공부·자격처럼 배움이 필요한 자리로 갔을 거예요.',
    '식상-관성': '재주를 기대가 받쳐 주어, 사람들 앞에 서는 자리를 얻었을 거예요.',
    '인성-식상': '배운 것을 말과 재주로 풀어내, 가르치거나 알리는 자리에 섰을 거예요.',
  },
  time: {
    '정재-편관': '자녀가 살림과 책임을 함께 맡는 자리라, 말년의 결실이 든든해요.',
    '편재-정관': '자녀가 바깥일과 자리를 함께 챙기는 자리라, 말년에 기대가 커요.',
    '겁재-편관': '자녀가 기개가 세고 책임을 일찍 짊어지는 자리라, 부모 말에 고분고분하지는 않아도 제 삶은 야무지게 꾸려요.',
    '비견-식신': '자녀와 친구처럼 지내면서도 재주와 말이 통해, 말년이 한결 흐뭇해요.',
    '비견-정관': '자녀가 부모와 친구처럼 지내면서 예의도 지키는 자리라, 말년이 반듯해요.',
    '비견-편관': '자녀가 자기 주장이 또렷하고 책임을 지는 자리라, 서로 기대지만 부딪치기도 해요.',
    '식신-정재': '자녀가 재주를 살려 알뜰히 살림하는 자리라, 말년 결실이 야무져요.',
    '상관-편재': '자녀가 재주와 활동으로 제 길을 여는 자리라, 말년에 소식이 즐거워요.',
    '정관-정인': '자녀가 반듯하게 자라 부모를 챙기는 자리라, 말년의 의지가 돼요.',
    '편인-편관': '자녀가 생각이 깊고 책임을 지는 자리라, 거리는 있어도 정이 깊어요.',
    '정인-정관': '자녀가 배움으로 자리를 잡고 책임을 지는 자리라, 말년에 자녀 덕이 든든해요.',
    '편관-편관': '자녀가 책임과 자리를 일찍 짊어지는 자리라, 말년에 기대와 걱정이 함께 가요.',
    '식신-정관': '자녀가 재주를 펼쳐 반듯한 자리에 서는 자리라, 말년이 흐뭇해요.',
    '정재-정관': '자녀가 살림과 자리를 함께 단단히 잡는 자리라, 말년이 알뜰하고 반듯해요.',
    '비견-비견': '자녀와 친구처럼 지내는 자리라, 말년에도 서로의 몫을 나누며 가까워요.',
    '겁재-정관': '자녀가 기가 세지만 규율도 지키는 자리라, 말년에 기대와 염려가 함께 가요.',
    '인성-식상': '자녀가 배움과 재주를 함께 누리는 자리라, 말년에 자녀 이야기가 흐뭇해요.',
  },
};

/* 일지(배우자 자리·나)와 맺는 지지 관계 — 시기마다 뜻이 다르다 */
const AGE_PHASE_REL = {
  year: {
    육합: (t) => `${t}으로 어린 시절의 집안 기운이 지금의 나와 맞닿아, 초년의 결이 평생의 바탕이 됐어요.`,
    반합: (t) => `${t}으로 집안의 기운이 일지와 모여, 어릴 적 받은 결이 중년의 밑천이 됐어요.`,
    충: (t) => `${t}으로 어린 시절의 환경이 지금의 나와 부딪혀, 집을 일찍 벗어나 다른 길을 걸었을 수 있어요.`,
  },
  month: {
    육합: (t) => `${t}으로 부모·청년의 자리가 일지와 짝을 이뤄, 부모의 도움이 중년까지 이어졌어요.`,
    반합: (t) => `${t}으로 부모·청년의 자리가 일지와 기운을 모아, 그때 받은 도움이 중년의 밑천이 됐어요.`,
    충: (t) => `${t}으로 부모·청년의 자리가 일지와 부딪혀, 청년기에 부모 곁을 벗어나 독립적으로 길을 냈을 거예요.`,
  },
  time: {
    육합: (t) => `${t}으로 자녀 자리가 일지와 짝을 이뤄, 말년에 가족과 기운이 서로 통해요.`,
    반합: (t) => `${t}으로 자녀 자리가 일지와 기운을 모아, 말년의 결실이 빛을 봐요.`,
    충: (t) => `${t}으로 자녀 자리가 일지와 부딪혀, 자녀와는 서로 다른 길을 가지만 각자 제 자리에서 서요.`,
  },
};

const AGE_PHASE_EMPTY_TIME = '태어난 시각을 몰라 이 시절은 비워 두고, 말년의 결실은 지금 지나는 대운(큰 계절)으로 대신 봐요.';

function agePhaseText(def, ten, dayStemChar, result) {
  const stemGroup = tenGodGroup(ten.stem);
  const group = tenGodGroup(ten.branch);
  const join = (parts) => parts.filter(Boolean).join(' ');
  if (def.key === 'year') {
    const combo = (AGE_PHASE_COMBO.year || {})[`${stemGroup}-${group}`] || '';
    return join([AGE_YEAR_STEM[ten.stem], AGE_YEAR_BRANCH[ten.branch], combo]);
  }
  if (def.key === 'month') {
    const combo = (AGE_PHASE_COMBO.month || {})[`${stemGroup}-${group}`] || '';
    return join([AGE_MONTH_STEM[ten.stem], AGE_MONTH_BRANCH[ten.branch], combo]);
  }
  if (def.key === 'day') {
    return join([AGE_DAY_STEM[dayStemChar], AGE_DAY_BRANCH[ten.branch], AGE_DAY_GROUP[group]]);
  }
  /* 시주 — 천간·지지 십성 이름이 그대로 맞을 때만 한 줄 더 얹는다(자녀의 결이 또렷해진다) */
  const timeCombo = (AGE_PHASE_COMBO.time || {})[`${ten.stem}-${ten.branch}`] || '';
  return join([AGE_TIME_STEM[ten.stem], AGE_TIME_BRANCH[ten.branch], timeCombo]);
}

/**
 * 근묘화실(根苗花實) — 년주(어린 시절·집안)·월주(부모님·청년기)·일주(나·배우자·중년)·
 * 시주(자식·말년)를 그 기둥의 천간·지지 십성과 일지 관계로 직접 유추한다.
 */
export function analyzeAgePhases(result, analysis) {
  const tenGods = (analysis && analysis.tenGods) || {};
  const dayStem = result.pillars.day.stem;
  const dayStemChar = STEMS[dayStem];
  const dayBranch = result.pillars.day.branch;
  const phases = AGE_PHASE_DEFS.map((def) => {
    const p = result.pillars[def.key];
    if (!p) {
      return {
        ...def, empty: true, pillarText: '', stemChar: '', branchChar: '',
        stemTenGod: '', branchTenGod: '', group: '', stemGroup: '',
        element: '', branchElement: '', animal: '',
        plain: AGE_PHASE_EMPTY_TIME, rel: '',
      };
    }
    const ten = tenGods[def.key] || {
      stem: tenGod(dayStem, p.stem),
      branch: branchTenGod(dayStem, p.branch),
    };
    const group = tenGodGroup(ten.branch);
    let rel = '';
    if (def.key !== 'day') {
      const rels = AGE_PHASE_REL[def.key] || {};
      const pair = branchPairs(p.branch, dayBranch).find((r) => rels[r.type]);
      if (pair) rel = rels[pair.type](pair.text);
    }
    return {
      ...def,
      empty: false,
      pillarText: p.text,
      stemChar: p.stemChar,
      branchChar: p.branchChar,
      stemKo: p.stemKo,
      branchKo: p.branchKo,
      stemTenGod: ten.stem,
      branchTenGod: ten.branch,
      group,
      stemGroup: tenGodGroup(ten.stem),
      element: p.stemElement,
      branchElement: p.branchElement,
      animal: ZODIAC[p.branch],
      plain: agePhaseText(def, ten, dayStemChar, result),
      rel,
    };
  });
  const hasTime = !phases.some((ph) => ph.empty);
  return {
    phases,
    hasTime,
    note: hasTime
      ? '어린 시절부터 말년까지, 내 기둥 넷을 때에 따라 읽습니다.'
      : '태어난 시각을 몰라 말년기(시주)는 비워 두었습니다. 말년의 결실은 지금 지나는 큰 계절과 앞으로의 흐름으로 대신 봅니다.',
  };
}

/* ---------------- 2) 직업 적성 패턴 — 직장형 · 사업형 · 전문가형 ---------------- */

const JOB_PATTERN_DEFS = {
  job: {
    name: '직장형', hanja: '職場型',
    summary: '역할과 자리가 또렷한 조직 안에서 힘을 내는 그릇',
    jobs: '회사원·공무원·공공기관·영업관리·총무·인사·감독직',
    watch: '내 일이 아닌데도 맡아 버리는 습관이 책임의 무게를 키웁니다. 맡을 일과 맡지 않을 일을 처음에 나누어 두시면 좋아요.',
  },
  business: {
    name: '사업형', hanja: '事業型',
    summary: '내 판을 벌리고 실적으로 말하는 자리에서 살아나는 그릇',
    jobs: '영업·중개·유통·자영업·프랜차이즈·온라인 판매',
    watch: '혼자 다 벌이려다 몸이 먼저 지칩니다. 동업과 보증은 피하고, 손을 빌릴 곳과 돈을 섞지 않을 곳을 미리 나누세요.',
  },
  expert: {
    name: '전문가형', hanja: '專門家型',
    summary: '배우고 익힌 것을 이름값으로 바꾸는 그릇',
    jobs: '자격직·연구·교육·의료·복지·상담·기술·콘텐츠',
    watch: '준비가 끝날 때까지 시작하지 못하기 쉽습니다. 여든에서 시작해 고쳐 가는 쪽이 이 사주에 맞아요.',
  },
};

/**
 * 직업 적성 패턴 — 십성의 세력(관성·인성 / 재성·식상 / 인성·문창·화개)과
 * 신강·신약의 흐름으로 직장형·사업형·전문가형의 무게를 가른다.
 * 점수는 좋고 나쁨이 아니라 ‘어느 쪽으로 힘이 실리는가’를 보는 값이다.
 */
export function analyzeJobType(result, analysis) {
  const tg = analysis.tenGodCounts || { 비겁: 0, 식상: 0, 재성: 0, 관성: 0, 인성: 0 };
  const present = new Set();
  Object.values(analysis.tenGods || {}).forEach((t) => {
    if (t && t.stem) present.add(t.stem);
    if (t && t.branch) present.add(t.branch);
  });
  const stars = new Set((analysis.shensha || []).map((s) => s.name));
  const verdict = (analysis.strength && analysis.strength.verdict) || '중화';

  const raw = {
    job: tg.관성 * 2.2 + tg.인성 * 1.4
      + (present.has('정관') ? 0.8 : 0) + (verdict === '신약' ? 1.2 : 0),
    business: tg.재성 * 2.0 + tg.식상 * 1.2 + tg.비겁 * 0.8
      + (present.has('편재') ? 0.6 : 0) + (verdict === '신강' ? 1.2 : 0),
    expert: tg.인성 * 2.0 + (present.has('식신') ? 0.8 : 0)
      + (stars.has('문창성') ? 1.0 : 0) + (stars.has('화개살') ? 0.8 : 0)
      + (verdict === '중화' ? 0.8 : 0),
  };

  const reasons = {
    job: [
      tg.관성 ? `관성 ${tg.관성}개 — 맡은 자리와 규칙을 지키는 기운이 ${tg.관성 >= 2 ? '두텁습니다' : '있습니다'}` : '',
      present.has('정관') ? '정관(正官)이 있어 이름과 질서가 붙는 자리에서 인정을 받습니다' : '',
      tg.인성 ? `인성 ${tg.인성}개 — 배우고 익혀 신뢰를 쌓는 힘이 뒤를 받칩니다` : '',
      verdict === '신약' ? '기운이 여린 편이라 혼자 판을 벌이기보다 틀이 잡힌 곳에서 실력을 내는 쪽이 편합니다' : '',
    ].filter(Boolean),
    business: [
      tg.재성 ? `재성 ${tg.재성}개 — 돈과 결과를 거두는 눈이 ${tg.재성 >= 2 ? '밝습니다' : '있습니다'}` : '',
      tg.식상 ? `식상 ${tg.식상}개 — 내 것을 밖으로 꺼내 상품으로 바꾸는 통로가 있습니다` : '',
      present.has('편재') ? '편재(偏財)가 있어 사람과 판을 넓혀 버는 쪽에 힘이 실립니다' : '',
      verdict === '신강' ? '기운이 넘치는 편이라 밀고 나가는 힘이 있습니다' : '',
      tg.비겁 ? `비겁 ${tg.비겁}개 — 내 힘으로 버티는 근성이 있습니다` : '',
    ].filter(Boolean),
    expert: [
      tg.인성 ? `인성 ${tg.인성}개 — 배우고 익혀 자기 것으로 만드는 힘이 있습니다` : '',
      present.has('식신') ? '식신(食神)이 있어 오래 파고들어 기쁘게 꺼내는 재주가 있습니다' : '',
      stars.has('문창성') ? '문창성(文昌星)이 말과 글, 배움의 재주를 받쳐 줍니다' : '',
      stars.has('화개살') ? '화개살(華蓋殺)이 혼자 깊이 파고드는 힘을 보탭니다' : '',
      verdict === '중화' ? '기운이 고르게 잡혀 한 우물을 오래 파는 공부에 맞습니다' : '',
    ].filter(Boolean),
  };

  const total = Object.values(raw).reduce((a, b) => a + b, 0) || 1;
  const shares = Object.keys(JOB_PATTERN_DEFS).map((key) => ({ key, share: Math.round((raw[key] / total) * 100) }));
  /* 반올림 때문에 합이 100이 안 되면 가장 큰 몫에서 차이를 맞춘다. */
  const shareSum = shares.reduce((s, x) => s + x.share, 0);
  if (shareSum !== 100) {
    const biggest = shares.reduce((best, cur) => (cur.share > best.share ? cur : best), shares[0]);
    biggest.share += 100 - shareSum;
  }
  const patterns = Object.keys(JOB_PATTERN_DEFS).map((key) => ({
    key,
    ...JOB_PATTERN_DEFS[key],
    score: Math.round(raw[key] * 10) / 10,
    share: shares.find((s) => s.key === key).share,
    reasons: reasons[key],
  })).sort((a, b) => b.score - a.score);

  const primary = patterns[0];
  const secondary = patterns[1];
  const mixed = primary.share - secondary.share <= 8;

  return {
    patterns,
    primary,
    secondary,
    mixed,
    verdict,
    note: mixed
      ? `${primary.name}과 ${secondary.name}이 거의 같은 무게입니다. 한쪽을 고르라기보다, ${primary.name}의 틀 안에서 ${secondary.name}의 일을 맡는 자리가 이 사주에 가장 잘 맞습니다.`
      : `${primary.name} 쪽으로 힘이 실려 있습니다. 지금 하는 일이 다르더라도, 일하는 방식만 ${primary.name}의 결로 바꾸면 훨씬 덜 지칩니다.`,
  };
}

/* ---------------- 3) 왕상휴수(旺相休囚) — 계절 속 다섯 기운의 세기 ---------------- */

const SEASON_STATE_DEFS = {
  왕: { hanja: '旺', plain: '힘이 가장 넘치는 때', tone: 'excess' },
  상: { hanja: '相', plain: '도움을 받아 오르는 때', tone: 'good' },
  휴: { hanja: '休', plain: '일을 마치고 쉬어 가는 때', tone: 'rest' },
  수: { hanja: '囚', plain: '갇혀 힘을 못 쓰는 때', tone: 'blocked' },
  사: { hanja: '死', plain: '기운이 가장 약한 때', tone: 'weak' },
};

/* 계절 기운에서 본 관계 → 상태. (같으면 旺, 내가 낳으면 相, 나를 낳으면 休, 나를 누르면 囚, 내가 누르면 死) */
const STATE_BY_FLOW = { same: '왕', give: '상', receive: '휴', press: '수', lead: '사' };

/**
 * 왕상휴수(旺相休囚死) — 태어난 달(월지)의 계절 기운을 기준으로
 * 목·화·토·금·수가 지금 어느 세기에 놓여 있는지 계산한다.
 */
export function analyzeSeasonState(result) {
  const monthBranch = result.pillars.month.branch;
  const seasonEl = BRANCH_ELEMENT[monthBranch];
  const seasonName = SEASON_OF_BRANCH(monthBranch);
  const counts = result.elements || countElements(result.pillars);
  const items = ELEMENTS.map((el) => {
    const state = STATE_BY_FLOW[elementFlow(seasonEl, el)] || '휴';
    return {
      element: el,
      count: counts[el] || 0,
      state,
      hanja: SEASON_STATE_DEFS[state].hanja,
      plain: SEASON_STATE_DEFS[state].plain,
      tone: SEASON_STATE_DEFS[state].tone,
    };
  });

  const excess = items.filter((i) => (i.state === '왕' || i.state === '상') && i.count >= 3);
  const weak = items.filter((i) => (i.state === '사' || i.state === '수') && i.count <= 1);
  const resting = items.filter((i) => i.state === '휴');
  const seasonLabel = seasonEl === '토'
    ? `${seasonName}의 끝자락(환절기)`
    : seasonName;

  return {
    monthBranch,
    monthBranchChar: BRANCHES[monthBranch],
    monthBranchKo: BRANCH_KO[monthBranch],
    seasonElement: seasonEl,
    seasonName: seasonLabel,
    items,
    excess,
    weak,
    resting,
    note: `${BRANCH_KO[monthBranch]}(${BRANCHES[monthBranch]})월에 태어나 ${seasonEl} 기운이 계절의 주인이 되는 때입니다. `
      + '같은 기운이 계절을 만나면 넘치고(旺), 계절이 낳아 주면 오르고(相), 일을 마치면 쉬고(休), 계절을 누르면 갇히고(囚), 계절에 눌리면 약해집니다(死).',
  };
}

/* ---------------- 4) 육친궁(六親宮) — 가족이 앉은 네 자리 ---------------- */

const FAMILY_PALACE_DEFS = [
  { key: 'year', name: '집안 자리', hanja: '祖上宮', members: '조상·집안 어른', scope: '윗대와 어린 시절의 환경' },
  { key: 'month', name: '부모 자리', hanja: '父母宮', members: '부모·형제', scope: '부모와 사회로 나가는 문' },
  { key: 'day', name: '배우자 자리', hanja: '配偶宮', members: '나와 배우자', scope: '배우자와 함께 사는 집' },
  { key: 'time', name: '자녀 자리', hanja: '子女宮', members: '자녀·손주', scope: '자녀와 노후의 결실' },
];

const FAMILY_PALACE_NOTE = {
  year: {
    비겁: '형제·친척과 부대끼며 자란 집안 — 지금도 가까운 사람에게 먼저 손을 내미는 편입니다',
    식상: '집안에서 재주와 말이 일찍 인정받은 자리 — 그 재주가 지금의 밥벌이가 되었습니다',
    재성: '집안의 살림과 돈이 일찍 눈에 들어온 자리 — 생활을 꾸리는 감각이 밝습니다',
    관성: '집안의 규율과 기대가 어린 시절을 잡은 자리 — 책임감이 남보다 앞섭니다',
    인성: '윗대의 돌봄과 배움이 두터웠던 자리 — 배움에 대한 그리움이 남아 있습니다',
  },
  month: {
    비겁: '부모와 친구처럼 지내거나 형제 사이가 가까운 자리 — 의지할 곳이 있습니다',
    식상: '부모와 말이 잘 통하고 재주를 인정받은 자리 — 표현하는 힘이 집안에서 왔습니다',
    재성: '부모가 생활과 돈을 단단히 챙긴 자리 — 살림 감각을 물려받았습니다',
    관성: '부모의 기대와 규율이 컸던 자리 — 그 기대가 지금의 규율이 되었습니다',
    인성: '부모의 돌봄과 배움이 두터운 자리 — 지금도 힘이 되는 후원입니다',
  },
  day: {
    비겁: '배우자와 대등하게 서는 자리 — 주도권을 나누어야 편안해집니다',
    식상: '배우자에게 정을 쏟고 말로 표현하는 자리 — 말이 앞서지 않게만 하면 깊어집니다',
    재성: '배우자와 살림과 재물을 함께 꾸리는 자리 — 생활의 축이 단단합니다',
    관성: '배우자에게 예의와 책임을 다하는 자리 — 무게를 혼자 지면 관계가 굳습니다',
    인성: '배우자가 감싸 주고 챙겨 주는 자리 — 기대는 만큼 베풀어야 균형이 맞습니다',
  },
  time: {
    비겁: '자녀와 친구처럼 지내는 자리 — 선을 넘지 않는 거리가 오히려 정을 깊게 합니다',
    식상: '자녀와 말이 잘 통하고 재주가 닮은 자리 — 가르치기보다 함께 해 보는 쪽이 좋습니다',
    재성: '자녀가 생활을 단단히 꾸리는 자리 — 사랑을 물질로 표현하기 쉽습니다',
    관성: '자녀가 일찍 자리를 잡고 책임을 지는 자리 — 기대가 큰 만큼 말을 부드럽게 하세요',
    인성: '자녀가 배움에 밝고 부모를 챙기는 자리 — 노후의 의지가 됩니다',
  },
};

/**
 * 육친궁(六親宮) — 년주(집안)·월주(부모)·일지(배우자)·시주(자녀)에 앉은
 * 기운과 이웃 자리와의 합·충을 함께 읽는다.
 */
export function analyzeFamilyPalaces(result) {
  const dayStem = result.pillars.day.stem;
  const palaces = FAMILY_PALACE_DEFS.map((def) => {
    const p = result.pillars[def.key];
    if (!p) {
      return {
        ...def, empty: true, char: '', ko: '', animal: '', element: '',
        tenGod: '', group: '', hidden: '', relations: [], plain: '',
      };
    }
    const god = branchTenGod(dayStem, p.branch);
    const group = tenGodGroup(god);
    const relations = [];
    PILLAR_KEYS.forEach((k) => {
      if (k === def.key) return;
      const other = result.pillars[k];
      if (!other) return;
      branchPairs(p.branch, other.branch).forEach((r) => {
        /* 같은 글자가 두 자리에 있어 같은 관계가 두 번 잡히면 한 번만 남긴다. */
        if (relations.some((x) => x.text === r.text)) return;
        relations.push({
          where: POS_BRANCH[k],
          type: r.type,
          text: r.text,
          otherChar: other.branchChar,
        });
      });
    });
    return {
      ...def,
      empty: false,
      char: BRANCHES[p.branch],
      ko: BRANCH_KO[p.branch],
      animal: ZODIAC[p.branch],
      element: p.branchElement,
      pillarText: p.text,
      tenGod: god,
      group,
      hidden: BRANCH_HIDDEN[p.branch].map((s) => `${STEMS[s]}${STEM_KO[s]}`).join('·'),
      relations,
      plain: (FAMILY_PALACE_NOTE[def.key] || {})[group] || '',
    };
  });
  const hasTime = palaces.every((pl) => !pl.empty);
  return {
    palaces,
    hasTime,
    note: hasTime
      ? '가족마다 앉은 자리의 기운과 옆자리와의 합·충을 함께 봅니다. 좋고 나쁨이 아니라, 어디서 정이 붙고 어디서 서운해지는지를 보는 자리입니다.'
      : '태어난 시각을 몰라 자녀 자리가 비어 있습니다. 집안·부모·배우자 세 자리로 읽습니다.',
  };
}

/* ---------------- 5) 확장 신살 — 공망 · 원진 · 귀문관 · 12신살 ---------------- */

/* 원진(怨嗔): 子未 · 丑午 · 寅酉 · 卯申 · 辰亥 · 巳戌 */
const WONJIN_PAIRS = [[0, 7], [1, 6], [2, 9], [3, 8], [4, 11], [5, 10]];
/* 귀문관(鬼門關): 子酉 · 丑午 · 寅未 · 卯申 · 辰亥 · 巳戌 */
const GWIMUN_PAIRS = [[0, 9], [1, 6], [2, 7], [3, 8], [4, 11], [5, 10]];

const TWELVE_STARS = ['겁살', '재살', '천살', '지살', '년살', '월살', '망신살', '장성살', '반안살', '역마살', '육해살', '화개살'];
const TWELVE_HANJA = {
  겁살: '劫殺', 재살: '災殺', 천살: '天殺', 지살: '地殺', 년살: '年殺', 월살: '月殺',
  망신살: '亡身殺', 장성살: '將星殺', 반안살: '攀鞍殺', 역마살: '驛馬殺', 육해살: '六害殺', 화개살: '華蓋殺',
};
const TWELVE_TEXT = {
  겁살: '내 것을 지키는 데 힘을 쓰는 자리 — 급한 승부보다 지키는 쪽이 이깁니다',
  재살: '작은 일이 크게 번지기 쉬운 자리 — 수습을 미루지 않는 습관이 약이 됩니다',
  천살: '혼자 감당하지 말고 손을 내밀라는 자리 — 도움을 청하면 무사히 넘어갑니다',
  지살: '땅을 밟고 옮겨 다니는 자리 — 이사·출장·현장에서 일이 풀립니다',
  년살: '사람을 끄는 매력이 있는 자리 — 인기만큼 말조심이 약이 됩니다',
  월살: '때가 아직 이르면 어긋나는 자리 — 서두르지 않고 기다리면 풀립니다',
  망신살: '드러나면 부끄러울 수 있는 자리 — 말과 행동을 한 번 더 살피면 오히려 이름이 납니다',
  장성살: '판을 키우고 사람을 이끄는 자리 — 책임을 지면 힘이 붙습니다',
  반안살: '말안장에 오르는 자리 — 옮겨 가면 더 나아집니다. 승진·이직에 좋습니다',
  역마살: '늘 움직이는 자리 — 이동·출장·옮김으로 일이 풀립니다',
  육해살: '여섯 가지 해가 겹치는 자리 — 몸과 돈을 나누어 두면 무사합니다',
  화개살: '혼자 깊이 파고드는 자리 — 종교·예술·학문에 마음이 갑니다',
};

/** 사주 여덟 글자의 60갑자 순번(旬) — 공망을 잡을 때 쓴다 */
function pillarCycleIndex(pillar) {
  for (let i = 0; i < 60; i += 1) {
    const p = cycleToPillar(i);
    if (p.stem === pillar.stem && p.branch === pillar.branch) return i;
  }
  return 0;
}

/** 한 기둥의 공망(空亡) 두 글자 */
export function gongmangOf(pillar) {
  const cycle = pillarCycleIndex(pillar);
  const start = Math.floor(cycle / 10) * 10;
  return [(start + 10) % 12, (start + 11) % 12];
}

/**
 * 확장 신살 — 공망·원진·귀문관과 12신살.
 * 흉살이라도 겁을 주지 않고, 주의점과 피하는 법을 함께 담는다.
 */
export function findExtendedShensha(result) {
  const present = PILLAR_KEYS.filter((k) => result.pillars[k]).map((k) => ({
    key: k,
    branch: result.pillars[k].branch,
    ko: POS_BRANCH[k],
  }));
  const found = [];
  const atOf = (branchIdx) => present.filter((p) => p.branch === branchIdx).map((p) => p.ko);

  /* 공망 — 일주(내 자리)와 년주(집안 자리) 기준 */
  const gongmangBases = [['day', '일주'], ['year', '년주']].map(([key, label]) => {
    const pillar = result.pillars[key];
    if (!pillar) return null;
    const branches = gongmangOf(pillar);
    return {
      label,
      chars: branches.map((b) => BRANCHES[b]).join('·'),
      hits: [...new Set(branches.flatMap((b) => atOf(b)))],
    };
  }).filter(Boolean);
  if (gongmangBases.length) {
    const allHits = gongmangBases.flatMap((b) => b.hits);
    found.push({
      name: '공망살', hanja: '空亡殺', kind: '공망',
      at: allHits.length ? [...new Set(allHits)] : ['사주에 그 글자가 없음'],
      bases: gongmangBases,
      text: `${gongmangBases.map((b) => `${b.label} 기준 ${b.chars}`).join(' · ')} — 이 자리가 내 사주에서는 비어 있는 자리(空亡)입니다. `
        + '그 자리의 일은 애써 붙들기보다 비워 두면 때가 되어 채워집니다. 큰 계절이나 해의 기운에서 이 글자가 오면 채워져 힘이 살아납니다.',
      base: gongmangBases.map((b) => b.chars).join('·'),
    });
  }

  /* 원진·귀문 — 지지 두 글자가 짝을 이룰 때 */
  const pairHits = (pairs, name, hanja, kind, text) => {
    for (let i = 0; i < present.length; i += 1) {
      for (let j = i + 1; j < present.length; j += 1) {
        const a = present[i].branch;
        const b = present[j].branch;
        const hit = pairs.some(([x, y]) => (a === x && b === y) || (a === y && b === x));
        if (!hit) continue;
        found.push({
          name, hanja, kind,
          at: [`${present[i].ko}·${present[j].ko}`],
          text: `${BRANCHES[a]}${BRANCHES[b]} 짝 — ${text}`,
          base: `${BRANCHES[a]}${BRANCHES[b]}`,
        });
      }
    }
  };
  pairHits(
    WONJIN_PAIRS, '원진살', '怨嗔殺', '원진',
    '큰 잘못 없이도 서운함이 쌓이기 쉬운 짝입니다. 말을 미루지 않고 그날그날 풀어 두면 오히려 정이 깊어집니다.',
  );
  pairHits(
    GWIMUN_PAIRS, '귀문관살', '鬼門關殺', '귀문',
    '감각과 직관이 예민해지는 짝입니다. 남이 놓치는 것을 먼저 알아채는 재주이니, 생각이 꼬리를 물 때는 몸을 움직여 끊어 주세요.',
  );

  /* 12신살 — 태어난 해(년지)의 삼합을 기준으로 */
  const baseBranch = result.pillars.year.branch;
  const triad = TRIADS.find((t) => t.members.includes(baseBranch));
  const king = triad ? triad.members[1] : 6;
  const byStar = new Map();
  present.forEach((p) => {
    const idx = (p.branch - king + 7 + 12) % 12;
    const star = TWELVE_STARS[idx];
    if (!byStar.has(star)) byStar.set(star, []);
    byStar.get(star).push(p.ko);
  });
  byStar.forEach((ats, star) => {
    found.push({
      name: star, hanja: TWELVE_HANJA[star] || '', kind: '12신살',
      at: [...new Set(ats)],
      text: TWELVE_TEXT[star] || '',
      base: `${BRANCHES[baseBranch]} 기준`,
    });
  });

  return found;
}

/** 기본 신살과 확장 신살을 이름으로 묶는다 — 같은 이름은 자리만 합친다. */
function mergeShensha(base, extra) {
  const out = base.map((s) => ({ ...s, at: [...s.at] }));
  extra.forEach((s) => {
    const found = out.find((x) => x.name === s.name);
    if (!found) {
      out.push({ ...s, at: [...s.at] });
      return;
    }
    s.at.forEach((a) => {
      if (!found.at.includes(a)) found.at.push(a);
    });
    if (!found.kind) found.kind = s.kind;
  });
  return out;
}

/* ===================================================================== */
/* 2인 궁합 — 두 사람의 사주를 나란히 놓고 합·충과 오행 보완을 계산한다      */
/* ===================================================================== */

/** 두 천간이 합을 이루면 그 합이 만드는 오행 (아니면 null) */

/**
 * 한 오행이 다른 오행에게 하는 일.
 * give = 내가 낳아 주는 쪽 · receive = 나를 낳아 주는 쪽
 * lead = 내가 누르는 쪽 · press = 나를 누르는 쪽 · same = 같은 결
 */
export function elementFlow(from, to) {
  if (!from || !to) return 'none';
  if (from === to) return 'same';
  if (ELEM_GEN[from] === to) return 'give';
  if (ELEM_GEN[to] === from) return 'receive';
  if (ELEM_CTRL[from] === to) return 'lead';
  if (ELEM_CTRL[to] === from) return 'press';
  return 'none';
}

/** 두 천간이 합을 이루면 그 합이 만드는 오행 (아니면 null) */
function stemHapElement(a, b) {
  if (STEM_HAP[a] !== b) return null;
  return STEM_HAP_ELEM[Math.min(a, b) % 5];
}

/** 용신 오행을 상대가 몇 글자 가졌는지 */
function fillLevel(count) {
  if (count >= 3) return '넉넉';
  if (count === 2) return '있음';
  if (count === 1) return '조금';
  return '없음';
}

/** 궁합 계산에 필요한 한 사람의 정보를 추린다. */
function gunghapPerson(result, analysis, { name = '', gender = 'male', role = 'A', currentYear }) {
  const keys = ['year', 'month', 'day', 'time'];
  const present = keys.filter((k) => result.pillars[k]);
  const pillars = present.map((k) => {
    const p = result.pillars[k];
    const ten = analysis.tenGods[k] || {};
    return {
      key: k,
      text: p.text,
      stemChar: p.stemChar,
      branchChar: p.branchChar,
      stemKo: p.stemKo,
      branchKo: p.branchKo,
      stemElement: p.stemElement,
      branchElement: p.branchElement,
      stemTenGod: ten.stem || '',
      branchTenGod: ten.branch || '',
    };
  });
  const day = result.pillars.day;
  return {
    role,
    name,
    gender: gender === 'female' ? 'female' : 'male',
    pillars,
    hasTime: Boolean(result.hasTime),
    solar: result.solar,
    lunar: result.lunar,
    birthHour: result.birthHour,
    dayStem: day.stem,
    dayStemChar: day.stemChar,
    dayStemKo: day.stemKo,
    dayElement: day.stemElement,
    dayBranch: day.branch,
    dayBranchChar: day.branchChar,
    dayBranchKo: day.branchKo,
    dayBranchElement: day.branchElement,
    yearBranch: result.pillars.year.branch,
    monthBranch: result.pillars.month.branch,
    timeBranch: result.pillars.time ? result.pillars.time.branch : null,
    zodiac: ZODIAC[result.pillars.year.branch],        // 띠 = 태어난 해의 지지
    zodiacChar: BRANCHES[result.pillars.year.branch],
    dayZodiac: ZODIAC[day.branch],
    elements: result.elements,
    strength: {
      verdict: analysis.strength.verdict,
      supportPct: analysis.strength.supportPct,
      season: analysis.strength.season,
    },
    yongsin: (analysis.yongsin.yongsin || []).filter(Boolean),
    gisin: (analysis.yongsin.gisin || []).filter(Boolean),
    tenGodCounts: analysis.tenGodCounts,
    familyPalaces: (analysis.familyPalaces ? analysis.familyPalaces.palaces : []).map((p) => ({
      key: p.key, name: p.name, char: p.char, tenGod: p.tenGod, group: p.group,
      plain: p.plain, empty: p.empty,
    })),
    age: currentYear - result.solar.year,
  };
}

/** 상대의 여덟 글자에 내 용신이 얼마나 있는지 */
function fillOfSelf(myPerson, otherPerson) {
  const total = Object.values(otherPerson.elements).reduce((a, b) => a + b, 0) || 1;
  const items = myPerson.yongsin.map((el) => {
    const count = otherPerson.elements[el] || 0;
    return { element: el, count, total, level: fillLevel(count) };
  });
  const sum = items.reduce((s, i) => s + i.count, 0);
  return { yongsin: myPerson.yongsin, items, sum, level: fillLevel(items.length ? Math.round(sum / items.length) : 0) };
}

/** 상대에게 기신 오행이 몇 개나 깔려 있는지 */
function gisinOfSelf(myPerson, otherPerson) {
  return myPerson.gisin
    .map((el) => ({ element: el, count: otherPerson.elements[el] || 0 }))
    .filter((x) => x.count > 0);
}

/**
 * 두 사람의 사주로 궁합을 계산한다.
 * @param {object} input
 *   a, b   : { result, analysis, name, gender }  — computeSaju·analyzeChart 결과
 *   relation : 'love' | 'work' | 'family'
 *   currentYear : 나이 계산에 쓸 해 (기본 이번 해)
 */
export function analyzeGunghap(input) {
  const relation = ['love', 'work', 'family'].includes(input.relation) ? input.relation : 'love';
  const currentYear = input.currentYear || new Date().getFullYear();
  const A = gunghapPerson(input.a.result, input.a.analysis, {
    name: input.a.name || '', gender: input.a.gender, role: 'A', currentYear,
  });
  const B = gunghapPerson(input.b.result, input.b.analysis, {
    name: input.b.name || '', gender: input.b.gender, role: 'B', currentYear,
  });

  /* ---- 1) 일간(日干)의 만남 : 천간합·천간충, 서로를 보는 십성 ---- */
  const stemRelation = stemPairs(A.dayStem, B.dayStem);
  const hapElement = stemHapElement(A.dayStem, B.dayStem);
  const viewOfB = tenGod(A.dayStem, B.dayStem);   // A의 일간에서 본 B
  const viewOfA = tenGod(B.dayStem, A.dayStem);   // B의 일간에서 본 A
  const flowAB = elementFlow(A.dayElement, B.dayElement);
  const flowBA = elementFlow(B.dayElement, A.dayElement);
  const spouseGods = { male: ['정재', '편재'], female: ['정관', '편관'] };
  const spouseA = spouseGods[A.gender].includes(viewOfB);
  const spouseB = spouseGods[B.gender].includes(viewOfA);

  /* ---- 2) 일지·월지·띠의 만남 ---- */
  const dayPairs = branchPairs(A.dayBranch, B.dayBranch);
  const rhythmPairs = [
    ...branchPairs(A.dayBranch, B.monthBranch).map((r) => ({ ...r, side: 'A일지·B월지' })),
    ...branchPairs(B.dayBranch, A.monthBranch).map((r) => ({ ...r, side: 'B일지·A월지' })),
  ];
  const yearPairs = branchPairs(A.yearBranch, B.yearBranch); // 띠 궁합
  const timePairs = (A.timeBranch !== null && B.timeBranch !== null)
    ? branchPairs(A.timeBranch, B.timeBranch)
    : [];

  /* ---- 3) 두 사주를 합쳐 삼합이 완성되는지 ---- */
  const all = [
    ...['year', 'month', 'day', 'time'].filter((k) => input.a.result.pillars[k])
      .map((k) => ({ branch: input.a.result.pillars[k].branch, who: 'A' })),
    ...['year', 'month', 'day', 'time'].filter((k) => input.b.result.pillars[k])
      .map((k) => ({ branch: input.b.result.pillars[k].branch, who: 'B' })),
  ];
  const triad = TRIADS
    .filter((t) => t.members.every((m) => all.some((x) => x.branch === m)))
    .map((t) => ({
      label: t.label,
      element: t.element,
      members: t.members.map((m) => ({
        branch: BRANCHES[m],
        animal: ZODIAC[m],
        who: [...new Set(all.filter((x) => x.branch === m).map((x) => x.who))].join('·'),
      })),
    }))
    .filter((t) => t.members.some((m) => m.who.includes('A')) && t.members.some((m) => m.who.includes('B')));

  /* ---- 4) 오행 보완 : 내 용신을 상대가 얼마나 가졌는가 ---- */
  const fillA = fillOfSelf(A, B);   // A의 용신을 B가 채우는 정도
  const fillB = fillOfSelf(B, A);   // B의 용신을 A가 채우는 정도
  const gisinB = gisinOfSelf(A, B); // B에게 깔린 A의 기신
  const gisinA = gisinOfSelf(B, A);

  /* ---- 5) 귀인·매력의 신살이 상대에게 있는지 ---- */
  const cheoneulB = (CHEONEUL[A.dayStem] || []).includes(B.dayBranch)
    || (CHEONEUL[A.dayStem] || []).includes(B.yearBranch);
  const cheoneulA = (CHEONEUL[B.dayStem] || []).includes(A.dayBranch)
    || (CHEONEUL[B.dayStem] || []).includes(A.yearBranch);

  const dohwaOf = (person) => {
    const groups = [person.dayBranch, person.monthBranch]
      .map((b) => SAMHAP_STARS.find((g) => g.members.includes(b)))
      .filter(Boolean)
      .map((g) => g.dohwa);
    return [...new Set(groups)];
  };
  const dohwaA = dohwaOf(A);
  const dohwaB = dohwaOf(B);
  const charmB = dohwaA.includes(B.dayBranch) || dohwaA.includes(B.yearBranch);
  const charmA = dohwaB.includes(A.dayBranch) || dohwaB.includes(A.yearBranch);

  /* ---- 6) 명리 계산으로 본 결 (점수) ---- */
  const reasons = [];
  const add = (label, delta) => {
    if (!delta) return;
    reasons.push({ label, delta: Math.round(delta), tone: delta > 0 ? 'plus' : 'minus' });
  };

  const HAP_W = { 육합: 14, 반합: 9, 충: -14, 형: -8, 파: -6, 해: -5 };
  dayPairs.forEach((r) => add(`일지 ${r.text}`, HAP_W[r.type] || 0));
  if (!dayPairs.length) add('일지가 부딪히지도 묶이지도 않는 담백한 사이', 2);
  if (A.dayBranch === B.dayBranch) add(`일지가 같은 ${A.dayBranchChar} — 결이 닮은 사이`, 6);

  if (hapElement) add(`일간 ${A.dayStemChar}${B.dayStemChar} 천간합(${hapElement})`, 12);
  stemRelation.filter((r) => r.type === '천간충').forEach((r) => add(`일간 ${r.text}`, -10));
  if (A.dayStem === B.dayStem) add(`일간이 같은 ${A.dayStemChar} — 같은 결`, 6);
  else if (!hapElement && !stemRelation.length) {
    if (flowAB === 'give' || flowAB === 'receive') add('일간 오행이 서로 낳아 주는 사이', 6);
    else if (flowAB === 'same') add('일간 오행이 같은 결', 2);
    else add('일간 오행이 서로 누르는 사이', -3);
  }

  triad.forEach((t) => add(`두 사주를 합쳐 ${t.label} 완성`, 11));
  const YEAR_W = { 육합: 5, 반합: 3, 충: -5, 형: -3, 파: -2, 해: -2 };
  yearPairs.forEach((r) => add(`띠 ${r.text}`, YEAR_W[r.type] || 0));
  if (A.zodiac === B.zodiac) add(`같은 ${A.zodiac}띠 — 나이 차가 12의 배수`, 2);
  rhythmPairs.filter((r) => ['충', '형', '파', '해'].includes(r.type))
    .forEach((r) => add(`${r.side} ${r.text}`, -3));

  [fillA, fillB].forEach((fill, idx) => {
    const who = idx === 0 ? 'B가 A의 용신' : 'A가 B의 용신';
    fill.items.forEach((item) => {
      const delta = item.count >= 2 ? 3 : item.count === 1 ? 1 : 0;
      if (delta) add(`${who} ${item.element} ${item.count}글자`, delta);
    });
  });
  [gisinB, gisinA].forEach((list, idx) => {
    const who = idx === 0 ? 'B에게 깔린 A의 기신' : 'A에게 깔린 B의 기신';
    list.filter((x) => x.count >= 2).forEach((x) => add(`${who} ${x.element} ${x.count}글자`, -4));
  });
  if (cheoneulB || cheoneulA) add('천을귀인 자리에 상대가 있음', 5);
  if (spouseA || spouseB) add('서로를 배우자성으로 보는 자리', 3);

  const score = Math.max(25, Math.min(97, 50 + reasons.reduce((s, r) => s + r.delta, 0)));
  const band = score >= 80 ? 'great' : score >= 68 ? 'good' : score >= 55 ? 'fair' : score >= 42 ? 'work' : 'different';

  return {
    relation,
    A,
    B,
    stem: {
      pairs: stemRelation,
      hapElement,
      sameStem: A.dayStem === B.dayStem,
      viewOfB,
      viewOfA,
      flowAB,
      flowBA,
      spouseA,
      spouseB,
    },
    branches: {
      day: dayPairs,
      sameDay: A.dayBranch === B.dayBranch,
      rhythm: rhythmPairs,
      year: yearPairs,
      time: timePairs,
    },
    triad,
    fill: { aToB: fillA, bToA: fillB },
    gisin: { bForA: gisinB, aForB: gisinA },
    cheoneul: { bIsA: cheoneulB, aIsB: cheoneulA },
    charm: { bInA: charmB, aInB: charmA },
    score,
    band,
    reasons,
  };
}
