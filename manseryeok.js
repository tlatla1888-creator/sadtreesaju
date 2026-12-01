/* manseryeok.js — 사주팔자(四柱八字) 계산 엔진
 * =============================================================================
 * 순수 자바스크립트. 빌드 도구·외부 라이브러리 없이 브라우저와 Node 양쪽에서 동작합니다.
 *
 * 계산 방식
 *  1) 24절기는 VSOP87 지구 궤도 이론으로 태양의 겉보기 황경을 구해 그 값이
 *     15°의 배수가 되는 순간을 수치해석으로 찾습니다(오차 1분 이내).
 *     절기 시각은 UT로 구한 뒤 한국 표준시(UTC+9)로 바꿔 씁니다.
 *  2) 년주는 입춘, 월주는 12절(節)을 경계로 정합니다(한국 만세력의 표준).
 *  3) 일주는 율리우스일(JDN)로부터 60갑자 순환을 계산합니다.
 *  4) 시주는 12시진과 오서둔(五鼠遁)으로 일간에서 유도합니다.
 *  5) 음력→양력 변환은 1900~2100년 음력 월 크기 테이블을 사용합니다.
 *
 * 검증: test/verify_manseryeok.py 이 lunar_python(lunar-javascript 포팅)과
 *       Skyfield(DE421)를 기준값으로 수천 건 대조합니다.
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

/** 서머타임(1987·1988년) 구간. 한국은 이 두 해에만 서머타임을 시행했습니다. */
const DST_PERIODS = [
  { start: [1987, 5, 10, 2], end: [1987, 10, 11, 3] },
  { start: [1988, 5, 8, 2], end: [1988, 10, 9, 3] },
];

function inDst(year, month, day, hour) {
  const stamp = year * 1e6 + month * 1e4 + day * 100 + hour;
  return DST_PERIODS.some((p) => {
    const s = p.start[0] * 1e6 + p.start[1] * 1e4 + p.start[2] * 100 + p.start[3];
    const e = p.end[0] * 1e6 + p.end[1] * 1e4 + p.end[2] * 100 + p.end[3];
    return stamp >= s && stamp < e;
  });
}

/**
 * 한국 표준시 벽시계 시각을 UT 율리우스일로 바꾼다.
 * - 1908-04-01 ~ 1911-12-31: UTC+8:30
 * - 1912-01-01 이후: UTC+9 (서머타임 기간에는 1시간 당겨 보정)
 */
export function kstToJulian(year, month, day, hour = 0, minute = 0) {
  let offsetHours = 9;
  const stamp = year * 10000 + month * 100 + day;
  if (stamp >= 19080401 && stamp <= 19111231) offsetHours = 8.5;
  let h = hour;
  if (inDst(year, month, day, hour)) h -= 1; // 서머타임 중에는 표준시보다 1시간 앞선 시계
  return julianDay(year, month, day, h, minute) - offsetHours / 24;
}

/** UT 율리우스일 → 한국 표준시 벽시계 */
export function julianToKst(jdUt) {
  const cal = jdToCalendar(jdUt + 9 / 24);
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
 *   jasiMode          : 'josi' (조자시, 23시부터 다음날 일주) | 'yaja' (야자시, 자정에 일주 변경) | 'none' (일주를 바꾸지 않음)
 */
export function computeSaju(input) {
  const { calendar = 'solar', isLeapMonth = false, jasiMode = 'josi' } = input;
  let solar = { year: input.year, month: input.month, day: input.day };
  let lunar = null;

  if (calendar === 'lunar') {
    const info = lunarYearInfo(input.year);
    if (!info) throw new Error('음력 계산은 1900년부터 2100년까지 할 수 있습니다.');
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
    if (!lunar) throw new Error('음력 변환 범위(1900~2100년)를 벗어났습니다.');
  }

  const hasTime = input.hour !== null && input.hour !== undefined;
  const hour = hasTime ? input.hour : 0;
  const minute = hasTime ? input.minute || 0 : 0;

  // 태어난 순간의 UT 율리우스일 (절기 경계 비교용)
  const jd = kstToJulian(solar.year, solar.month, solar.day, hour, minute);
  // 일진(日辰)은 한국 표준시의 날짜를 기준으로 센다
  let dayJd = julianDay(solar.year, solar.month, solar.day, 12);
  if (hasTime && jasiMode === 'josi' && hour >= 23) {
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
    // 자시는 23:00~00:59. 30분 단위가 아니라 시진 경계로 나눈다.
    const branch = Math.floor(((hour + 1) % 24) / 2);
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
