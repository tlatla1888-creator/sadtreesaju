/* 1단계 수정 검증 — 음력(KASI) · 표준시/서머타임 · 첫 화면 엔진 통일 · 천덕귀인 · 월운.
 *
 *   node test/verify_phase1.mjs          (Node 18.19+ / 20+ 에서 그대로 실행)
 *   실패가 있으면 exit code 1.
 *
 * 각 항목은 외부 라이브러리 없이 이 저장소의 엔진(manseryeok.js)과
 * KASI 음양력 자료로 만든 고정 표본(test/kasi_lunar_month_starts.json)만 쓴다.
 */
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';

import {
  computeSaju, landingPillars, solarToLunar, lunarToSolar, computeMonthly,
  getSolarTerms, findShensha, analyzeChart, analyzeLove,
  standardOffsetHours, clockOffsetHours, toStandardClock, julianToKst, kstToJulian,
  julianDay, jdToCalendar, STEMS, BRANCHES,
} from '../manseryeok.js';

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = join(HERE, '..');

let pass = 0;
const failures = [];
function check(name, ok, detail) {
  if (ok) { pass += 1; return; }
  failures.push(`${name}${detail ? ` — ${detail}` : ''}`);
}
const gz = (p) => (p ? p.text : '-');
const gzAll = (r) => ['year', 'month', 'day', 'time'].map((k) => gz(r.pillars[k])).join(' ');

/* ------------------------------------------------------------------ */
console.log('[1] 음력 ↔ 양력 — KASI(한국천문연구원) 기준 표');
{
  const rows = JSON.parse(readFileSync(join(HERE, 'kasi_lunar_month_starts.json'), 'utf8'));
  let bad = 0;
  const badEx = [];
  for (const [y, m, leap, sy, sm, sd] of rows) {
    const got = lunarToSolar(y, m, 1, Boolean(leap));
    if (!got || got.year !== sy || got.month !== sm || got.day !== sd) {
      bad += 1;
      if (badEx.length < 5) badEx.push([`음 ${y}.${leap ? '윤' : ''}${m}.1`, got, [sy, sm, sd]]);
    }
    const back = solarToLunar(sy, sm, sd);
    if (!back || back.year !== y || back.month !== m || back.day !== 1 || back.isLeapMonth !== Boolean(leap)) {
      bad += 1;
      if (badEx.length < 5) badEx.push([`양 ${sy}-${sm}-${sd}`, back, [y, m, leap]]);
    }
  }
  check(`KASI 음력 월 초하루 ${rows.length}건 양방향 일치`, bad === 0, JSON.stringify(badEx));
  console.log(`    월 초하루 ${rows.length}건 · 불일치 ${bad}`);

  /* 모든 양력 날짜(1900-02-19 ~ 2050-12-31)가 왕복하는지 */
  let rt = 0; let rtBad = 0;
  const start = julianDay(1900, 2, 19, 12);
  const end = julianDay(2050, 12, 31, 12);
  for (let jd = start; jd <= end; jd += 1) {
    const c = jdToCalendar(jd);
    const l = solarToLunar(c.year, c.month, c.day);
    if (!l) { rtBad += 1; continue; }
    const b = lunarToSolar(l.year, l.month, l.day, l.isLeapMonth);
    rt += 1;
    if (!b || b.year !== c.year || b.month !== c.month || b.day !== c.day) rtBad += 1;
  }
  check(`양력 ${rt}일 음↔양 왕복`, rtBad === 0, `실패 ${rtBad}일`);
  console.log(`    양력 ${rt}일 왕복 · 실패 ${rtBad}`);

  /* 대표 사례 — 한국 만세력 기준 */
  const cases = [
    ['1966-01-22', 1966, 1, 1, false, '설날'],
    ['1988-02-18', 1988, 1, 1, false, '설날'],
    ['1997-02-08', 1997, 1, 1, false, '설날'],
    ['2012-04-21', 2012, 3, 1, true, '윤3월 초하루'],
    ['2017-06-24', 2017, 5, 1, true, '윤5월 초하루'],
    ['2026-10-10', 2026, 8, 30, false, '음 8월 그믐'],
  ];
  for (const [iso, y, m, d, leap, label] of cases) {
    const [sy, sm, sd] = iso.split('-').map(Number);
    const l = solarToLunar(sy, sm, sd);
    check(`${label} ${iso} → 음 ${y}.${leap ? '윤' : ''}${m}.${d}`,
      Boolean(l) && l.year === y && l.month === m && l.day === d && l.isLeapMonth === leap,
      JSON.stringify(l));
  }
  for (const [y, m, want, label] of [[2017, 5, '2017-06-24', '윤5'], [2012, 3, '2012-04-21', '윤3'], [2025, 6, '2025-07-25', '윤6']]) {
    const s = lunarToSolar(y, m, 1, true);
    const iso = s ? `${s.year}-${String(s.month).padStart(2, '0')}-${String(s.day).padStart(2, '0')}` : null;
    check(`음력 ${label}월 1일 역변환 ${want}`, iso === want, iso);
  }
  /* 첫 화면용 변환기(lunar-convert.js)도 같은 표로 같은 값을 내는지 */
  {
    const src = readFileSync(join(ROOT, 'lunar-convert.js'), 'utf8');
    const LunarConvert = new Function(`${src}; return LunarConvert;`)();
    let lcBad = 0;
    const lcEx = [];
    for (const [y, m, leap, sy, sm, sd] of rows) {
      const got = LunarConvert.toSolar(y, m, 1, Boolean(leap));
      if (!got || got.year !== sy || got.month !== sm || got.day !== sd) {
        lcBad += 1;
        if (lcEx.length < 4) lcEx.push([y, m, leap, got, [sy, sm, sd]]);
      }
    }
    check(`첫 화면 변환기(lunar-convert.js) 음력→양력 ${rows.length}건 일치`, lcBad === 0, JSON.stringify(lcEx));
    const isoOf = (v) => (v ? `${v.year}-${v.month}-${v.day}` : null);
    check('첫 화면 변환기 2017 윤5월 1일 = 2017-06-24', isoOf(LunarConvert.toSolar(2017, 5, 1, true)) === '2017-6-24',
      isoOf(LunarConvert.toSolar(2017, 5, 1, true)));
    check('첫 화면 변환기 2012 윤3월 1일 = 2012-04-21', isoOf(LunarConvert.toSolar(2012, 3, 1, true)) === '2012-4-21',
      isoOf(LunarConvert.toSolar(2012, 3, 1, true)));
    check('첫 화면 변환기 2017년에 윤5월이 있다', LunarConvert.leapMonth(2017) === 5, String(LunarConvert.leapMonth(2017)));
    check('첫 화면 변환기 2012년에 윤3월이 있다', LunarConvert.leapMonth(2012) === 3, String(LunarConvert.leapMonth(2012)));
    const back = LunarConvert.toLunar(1997, 2, 8);
    check('첫 화면 변환기 양력 1997-02-08 = 음 1.1',
      back && back.year === 1997 && back.month === 1 && back.day === 1 && !back.isLeapMonth, JSON.stringify(back));
    console.log(`    첫 화면 변환기 ${rows.length}건 · 불일치 ${lcBad}`);
  }

  /* 두 파일의 표가 같은지 */
  const tableSrc = readFileSync(join(ROOT, 'lunar-table.js'), 'utf8');
  const convertSrc = readFileSync(join(ROOT, 'lunar-convert.js'), 'utf8');
  const grab = (src) => (src.match(/0x[0-9a-f]{5}/g) || []);
  const t = grab(tableSrc);
  const c = grab(convertSrc).slice(0, t.length);
  check('lunar-table.js ↔ lunar-convert.js 표 100% 일치', t.length > 0 && t.join(',') === c.join(','), `${t.length} / ${c.length}`);
  console.log(`    표 ${t.length}년치 일치 여부: ${t.join(',') === c.join(',') ? '일치' : '불일치'}`);
}

/* ------------------------------------------------------------------ */
console.log('[2] 표준시 이력 · 서머타임 12개 구간 · 시주 보정');
{
  const std = [
    [[1908, 3, 31], 8 + 27 / 60 + 52 / 3600, '1908-03-31 지방평균시'],
    [[1908, 4, 1], 8.5, '1908-04-01 +8:30 시작'],
    [[1911, 12, 31], 8.5, '1911-12-31 +8:30 끝'],
    [[1912, 1, 1], 9, '1912-01-01 +9'],
    [[1954, 3, 20], 9, '1954-03-20 +9'],
    [[1954, 3, 21], 8.5, '1954-03-21 +8:30'],
    [[1961, 8, 9], 8.5, '1961-08-09 +8:30 끝'],
    [[1961, 8, 10], 9, '1961-08-10 +9'],
    [[2026, 12, 18], 9, '현재 +9'],
  ];
  for (const [[y, m, d], want, label] of std) {
    const got = standardOffsetHours(y, m, d);
    check(`표준시 ${label} = UTC+${want}`, Math.abs(got - want) < 1e-9, `got ${got}`);
  }

  const dst = [
    [[1948, 5, 31, 23, 59], 9], [[1948, 6, 1, 0, 0], 10], [[1948, 9, 12, 23, 0], 10], [[1948, 9, 13, 0, 0], 9],
    [[1949, 4, 3, 0, 0], 10], [[1950, 4, 1, 0, 0], 10], [[1951, 5, 6, 0, 0], 10],
    [[1955, 5, 5, 0, 0], 9.5], [[1956, 5, 20, 0, 0], 9.5], [[1957, 5, 5, 0, 0], 9.5],
    [[1958, 5, 4, 0, 0], 9.5], [[1959, 5, 3, 0, 0], 9.5], [[1960, 5, 1, 0, 0], 9.5],
    [[1960, 9, 17, 23, 0], 9.5], [[1960, 9, 18, 0, 0], 8.5],
    [[1987, 5, 10, 1, 59], 9], [[1987, 5, 10, 2, 0], 10], [[1987, 10, 11, 2, 59], 10], [[1987, 10, 11, 3, 0], 9],
    [[1988, 5, 8, 2, 0], 10], [[1988, 10, 9, 3, 0], 9],
  ];
  for (const [[y, m, d, h, mi], want] of dst) {
    const got = clockOffsetHours(y, m, d, h, mi);
    check(`서머타임 ${y}-${m}-${d} ${h}:${String(mi).padStart(2, '0')} → UTC+${want}`, Math.abs(got - want) < 1e-9, `got ${got}`);
  }
  /* 12개 해 모두 서머타임이 있는지 */
  const years = [1948, 1949, 1950, 1951, 1955, 1956, 1957, 1958, 1959, 1960, 1987, 1988];
  for (const y of years) {
    const mid = y < 1980 ? [y, 7, 1] : [y, 7, 1];
    check(`${y}년 서머타임 시행`, clockOffsetHours(mid[0], mid[1], mid[2], 12, 0) > standardOffsetHours(mid[0], mid[1], mid[2]), '');
  }

  /* toStandardClock 분 단위 정확도 — 율리우스일 실수 계산에서 1분이 모자라 00:59처럼
     잘리던 회귀(1957-07-01 01:30 → 00:59 → 甲子)를 막는다. */
  {
    const eqClock = (a, b) => a.year === b.year && a.month === b.month && a.day === b.day
      && a.hour === b.hour && a.minute === b.minute && a.shiftMinutes === b.shiftMinutes;
    const cases = [
      [[1957, 7, 1, 1, 30], { year: 1957, month: 7, day: 1, hour: 1, minute: 0, shiftMinutes: -30 }, '1957-07-01 01:30 → 01:00'],
      [[1957, 7, 1, 12, 0], { year: 1957, month: 7, day: 1, hour: 11, minute: 30, shiftMinutes: -30 }, '1957-07-01 12:00 → 11:30'],
      [[1988, 7, 1, 12, 0], { year: 1988, month: 7, day: 1, hour: 11, minute: 0, shiftMinutes: -60 }, '1988-07-01 12:00 → 11:00'],
    ];
    for (const [args, want, label] of cases) {
      const got = toStandardClock(...args);
      check(`표준시 벽시계 ${label}`, eqClock(got, want), JSON.stringify(got));
    }
    const r = computeSaju({ calendar: 'solar', year: 1957, month: 7, day: 1, hour: 1, minute: 30, gender: 'M' });
    check('시주 1957-07-01 01:30 (표준시 01:00) → 乙丑', gz(r.pillars.time) === '乙丑', gzAll(r));
    console.log(`    1957-07-01 01:30 → ${gzAll(r)} (시주 ${gz(r.pillars.time)})`);
  }

  /* 시주 — 시계 시각이 아니라 보정된 표준시 시각으로 */
  const cases = [
    [1957, 7, 1, 13, 10, '庚午', 'UTC+9:30(8:30+서머타임) → 12:40 午時'],
    [1958, 3, 1, 12, 40, '丁未', 'UTC+8:30 → 13:10 未時'],
    [1988, 6, 1, 13, 10, '丙午', 'UTC+10(서머타임) → 12:10 午時'],
  ];
  for (const [y, m, d, h, mi, want, why] of cases) {
    const r = computeSaju({ year: y, month: m, day: d, hour: h, minute: mi });
    check(`시주 ${y}-${m}-${d} ${h}:${String(mi).padStart(2, '0')} → ${want} (${why})`, gz(r.pillars.time) === want, gzAll(r));
    console.log(`    ${y}-${m}-${d} ${h}:${String(mi).padStart(2, '0')} → ${gzAll(r)} (시주 ${gz(r.pillars.time)})`);
  }
  /* 서머타임이 아닌 같은 시계 시각은 보정 없음(대조) */
  const winter = computeSaju({ year: 1957, month: 2, day: 4, hour: 13, minute: 10 });
  check('1957-02-04 13:10 (서머타임 아님)은 +8:30 보정만', gz(winter.pillars.time) === '丁未', gzAll(winter));

  /* 벽시계 → UT → 벽시계 왕복(기간별 오프셋) */
  let rtBad = 0; const rtEx = [];
  for (const [y, m, d, h, mi] of [
    [1909, 6, 1, 12, 0], [1930, 1, 1, 0, 0], [1955, 7, 1, 12, 30], [1959, 12, 31, 23, 50],
    [1961, 8, 9, 12, 0], [1970, 6, 1, 6, 30], [1988, 5, 9, 3, 0], [2026, 12, 18, 9, 36],
  ]) {
    const back = julianToKst(kstToJulian(y, m, d, h, mi));
    if (back.year !== y || back.month !== m || back.day !== d || back.hour !== h || Math.abs(back.minute - mi) > 1) {
      rtBad += 1;
      if (rtEx.length < 4) rtEx.push([[y, m, d, h, mi], back]);
    }
  }
  check('벽시계 → UT → 벽시계 왕복(기간별 오프셋)', rtBad === 0, JSON.stringify(rtEx));

  /* 절기 시각도 기간별 오프셋을 쓴다: 1957 입춘은 +8:30 시계로 02-04 10:24 */
  const t1957 = getSolarTerms(1957)[2].kst;
  check('1957 입춘 = 1957-02-04 10:24 (+8:30 시계)',
    t1957.year === 1957 && t1957.month === 2 && t1957.day === 4 && t1957.hour === 10 && Math.abs(t1957.minute - 24) <= 1,
    JSON.stringify(t1957));
}

/* ------------------------------------------------------------------ */
console.log('[3] 첫 화면(랜딩) ↔ /saju·2027 엔진 통일');
{
  /* 대표 사례: 자시(23시)·입춘 당일 */
  const a = landingPillars({ year: 1967, month: 3, day: 8, hour: 23 });
  const b = computeSaju({ year: 1967, month: 3, day: 8, hour: 23, minute: 0 });
  check('1967-03-08 자시(23시) 랜딩 = 엔진', `${a.year.text} ${a.month.text} ${a.day.text} ${a.hour.text}` === gzAll(b),
    `${a.year.text} ${a.month.text} ${a.day.text} ${a.hour.text} vs ${gzAll(b)}`);
  console.log(`    1967-03-08 23시 → ${gzAll(b)}`);

  const t = getSolarTerms(2026)[2].kst;   // 2026 입춘 02-04 05:02
  const before = landingPillars({ year: 2026, month: 2, day: 4, hour: 3 });
  const after = landingPillars({ year: 2026, month: 2, day: 4, hour: 6 });
  check('2026 입춘 전(03시)은 전년 년주(乙巳)',
    before.year.text === gz(computeSaju({ year: 2026, month: 2, day: 4, hour: 3 }).pillars.year) && before.year.text === '乙巳',
    `${before.year.text} (입춘 ${JSON.stringify(t)})`);
  check('2026 입춘 후(06시)는 새해 년주(丙午)', after.year.text === '丙午', after.year.text);

  /* 1920~2050년 모든 날 × 시각 4종(모름·0시·12시·23시) */
  let n = 0; let bad = 0; const badEx = [];
  for (let y = 1920; y <= 2050; y += 1) {
    const daysInYear = julianDay(y + 1, 1, 1, 12) - julianDay(y, 1, 1, 12);
    for (let i = 0; i < daysInYear; i += 1) {
      const cal = jdToCalendar(julianDay(y, 1, 1, 12) + i);
      for (const h of [-1, 0, 12, 23]) {
        n += 1;
        const lp = landingPillars({ year: cal.year, month: cal.month, day: cal.day, hour: h });
        const en = computeSaju({
          year: cal.year, month: cal.month, day: cal.day,
          hour: h >= 0 ? h : null, minute: 0,
        });
        const same = lp.year.text === gz(en.pillars.year)
          && lp.month.text === gz(en.pillars.month)
          && lp.day.text === gz(en.pillars.day)
          && (lp.hour ? lp.hour.text : '-') === gz(en.pillars.time)
          && lp.dayStem === en.pillars.day.stem
          && lp.hasHour === en.hasTime
          && ['목', '화', '토', '금', '수'].every((el, k) => lp.count[k] === en.elements[el]);
        if (!same) {
          bad += 1;
          if (badEx.length < 5) badEx.push([`${cal.year}-${cal.month}-${cal.day} ${h}시`, lp, gzAll(en)]);
        }
      }
    }
  }
  check(`1920~2050년 ${n.toLocaleString()}건 랜딩·엔진 불일치 0`, bad === 0, JSON.stringify(badEx));
  console.log(`    비교 ${n.toLocaleString()}건 · 불일치 ${bad}`);

  /* index.html이 실제로 엔진을 쓰는지(정적 확인) */
  const html = readFileSync(join(ROOT, 'index.html'), 'utf8');
  check('index.html birthOf가 window.SajuPillarsOf(엔진)를 쓴다', html.includes('window.SajuPillarsOf'));
  check('index.html 모듈이 landingPillars를 import한다', /import[\s\S]{0,400}landingPillars/.test(html));
}

/* ------------------------------------------------------------------ */
console.log('[4] 천덕귀인 오탐 0건');
{
  /* 월지별 천덕 — 천간(stem)과 지지(branch)를 구분한 기준표 */
  const REF = {
    2: ['stem', 3], 3: ['branch', 8], 4: ['stem', 8], 5: ['stem', 7], 6: ['branch', 11], 7: ['stem', 0],
    8: ['stem', 9], 9: ['branch', 2], 10: ['stem', 2], 11: ['stem', 1], 0: ['branch', 5], 1: ['stem', 6],
  };
  let n = 0; let bad = 0; const badEx = [];
  for (let y = 1950; y <= 2030; y += 1) {
    for (const [m, d] of [[1, 5], [1, 20], [2, 10], [3, 10], [4, 10], [5, 10], [6, 10], [7, 10], [8, 10], [9, 10], [10, 10], [11, 10], [12, 10]]) {
      const r = computeSaju({ year: y, month: m, day: d, hour: 6 });
      const [type, idx] = REF[r.pillars.month.branch];
      const present = ['year', 'month', 'day', 'time']
        .filter((k) => r.pillars[k])
        .map((k) => (type === 'stem' ? r.pillars[k].stem : r.pillars[k].branch));
      const expect = present.includes(idx);
      const found = findShensha(r.pillars).filter((s) => s.name === '천덕귀인');
      n += 1;
      if ((found.length > 0) !== expect) {
        bad += 1;
        if (badEx.length < 6) badEx.push([`${y}-${m}-${d}`, type, idx, found.length, gzAll(r)]);
      }
    }
  }
  check(`천덕귀인 ${n}건 판정 일치(오탐·미탐 0)`, bad === 0, JSON.stringify(badEx));
  console.log(`    표본 ${n}건 · 불일치 ${bad}`);

  /* 예전에 오탐이던 두 사례 */
  const c1 = computeSaju({ year: 1950, month: 1, day: 5, hour: 6 });
  const c2 = computeSaju({ year: 1950, month: 2, day: 5, hour: 6 });
  check('1950-01-05 己丑 丙子 庚子 己卯 — 천덕귀인 없음',
    findShensha(c1.pillars).every((s) => s.name !== '천덕귀인'), JSON.stringify(findShensha(c1.pillars).map((s) => s.name)));
  check('1950-02-05 庚寅 戊寅 辛未 辛卯 — 천덕귀인 없음(寅月 丁 없음)',
    findShensha(c2.pillars).every((s) => s.name !== '천덕귀인'), JSON.stringify(findShensha(c2.pillars).map((s) => s.name)));
}

/* ------------------------------------------------------------------ */
console.log('[5] 월운 기간 겹침 없음');
{
  let n = 0; let bad = 0; const badEx = [];
  const r = computeSaju({ year: 1967, month: 3, day: 8, hour: 12 });
  /* 월운의 기간은 그 해 1~12월 기준이고 12월의 끝은 다음 해 1월이므로, 1월로 넘어가면 해를 더한다. */
  const jdOf = (y, mm, dd, refMonth) => (mm < refMonth
    ? julianDay(y + 1, mm, dd, 12)
    : julianDay(y, mm, dd, 12));
  for (let y = 1950; y <= 2060; y += 1) {
    const months = computeMonthly(r, y);
    for (let i = 0; i < months.length; i += 1) {
      const cur = months[i];
      const fromJd = jdOf(y, cur.period.from.month, cur.period.from.day, cur.month);
      const toJd = jdOf(y, cur.period.to.month, cur.period.to.day, cur.month);
      n += 1;
      if (toJd < fromJd) { bad += 1; if (badEx.length < 4) badEx.push([y, i + 1, 'to<from']); }
      if (i < months.length - 1) {
        const next = months[i + 1];
        const nextJd = jdOf(y, next.period.from.month, next.period.from.day, cur.month);
        if (nextJd !== toJd + 1) {
          bad += 1;
          if (badEx.length < 6) badEx.push([y, i + 1, `${cur.period.to.month}/${cur.period.to.day}`, `${next.period.from.month}/${next.period.from.day}`]);
        }
      }
    }
  }
  check(`월운 ${n}달 기간 연속·겹침 없음`, bad === 0, JSON.stringify(badEx));
  const m2027 = computeMonthly(r, 2027);
  check('2027년 9월 9/8~10/7, 10월 10/8~11/7',
    m2027[8].period.to.day === 7 && m2027[8].period.to.month === 10 && m2027[9].period.from.day === 8 && m2027[9].period.from.month === 10,
    JSON.stringify(m2027.map((x) => `${x.month}:${x.period.from.month}/${x.period.from.day}~${x.period.to.month}/${x.period.to.day}`)));
}

/* ------------------------------------------------------------------ */
console.log('[6] 성별 "모름" — 배우자성 남성 기준 오용 없음');
{
  const r = computeSaju({ year: 1967, month: 3, day: 8, hour: 12 });
  const an = analyzeChart(r, { gender: 'male' });
  const unknown = analyzeLove(r, an, { gender: '' });
  check('성별 모름이면 genderKnown=false', unknown.genderKnown === false);
  check('성별 모름이면 재성·관성을 함께 본다',
    unknown.spouseGodsText.includes('정재') && unknown.spouseGodsText.includes('정관'),
    unknown.spouseGodsText);
  check('성별 모름 안내 문구에 "성별 모름" 표시', String(unknown.spouseLabel).includes('성별 모름'), unknown.spouseLabel);
  const male = analyzeLove(r, an, { gender: 'male' });
  const female = analyzeLove(r, an, { gender: 'female' });
  check('남성은 재성만', male.spouseGodsText === '정재·편재', male.spouseGodsText);
  check('여성은 관성만', female.spouseGodsText === '정관·편관', female.spouseGodsText);
  check('성별 모름 별 개수 ⊇ 남성·여성 별 개수',
    unknown.stars.length >= Math.max(male.stars.length, female.stars.length),
    `${unknown.stars.length} / ${male.stars.length} / ${female.stars.length}`);
}

/* ------------------------------------------------------------------ */
console.log('');
if (failures.length) {
  console.log(`FAIL — ${failures.length}건 실패 / ${pass}건 통과`);
  failures.forEach((f) => console.log('  ✗', f));
  process.exit(1);
}
console.log(`PASS — ${pass}건 모두 통과`);
