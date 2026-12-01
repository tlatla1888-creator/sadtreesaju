/* manseryeok 검증 하네스 — lunar_python(lunar-javascript)이 만든 정답과 대조한다.
 * 실행: node --experimental-default-type=module test/run_cases.mjs <ground_truth.json>
 */
import { readFileSync } from 'node:fs';
import { computeSaju, getSolarTerms, solarToLunar, lunarToSolar, STEMS, BRANCHES } from '../manseryeok.js';

const path = process.argv[2] || 'test/ground_truth.json';
const cases = JSON.parse(readFileSync(path, 'utf8'));

const gz = (p) => (p ? STEMS[p.stem] + BRANCHES[p.branch] : '-');

let totals = { year: 0, month: 0, day: 0, time: 0, lunar: 0 };
let fails = { year: [], month: [], day: [], time: [], lunar: [] };
let errors = 0;

for (const c of cases) {
  let r;
  try {
    r = computeSaju({
      year: c.year, month: c.month, day: c.day,
      hour: c.hour, minute: c.minute, calendar: 'solar',
    });
  } catch (e) {
    errors += 1;
    if (errors < 5) console.log('ERROR', c.kst, e.message);
    continue;
  }
  totals.year += 1; totals.month += 1; totals.day += 1; totals.time += 1;
  if (gz(r.pillars.year) !== c.gzYear) fails.year.push([c.kst, gz(r.pillars.year), c.gzYear]);
  if (gz(r.pillars.month) !== c.gzMonth) fails.month.push([c.kst, gz(r.pillars.month), c.gzMonth]);
  if (gz(r.pillars.day) !== c.gzDay) fails.day.push([c.kst, gz(r.pillars.day), c.gzDay]);
  if (gz(r.pillars.time) !== c.gzTimeKst) fails.time.push([c.kst, gz(r.pillars.time), c.gzTimeKst]);

  totals.lunar += 1;
  const L = c.lunar;
  const got = r.lunar;
  if (!got || got.year !== L.year || got.month !== L.month || got.day !== L.day) {
    fails.lunar.push([c.kst, JSON.stringify(got), JSON.stringify(L)]);
  }
}

const pct = (bad, all) => `${((1 - bad / all) * 100).toFixed(3)}% (${all - bad}/${all})`;
console.log(`cases: ${cases.length}, errors: ${errors}`);
for (const k of ['year', 'month', 'day', 'time']) {
  console.log(`${k.padEnd(6)}: 일치 ${pct(fails[k].length, totals[k])}`);
  fails[k].slice(0, 8).forEach((f) => console.log('   ', f.join('  |  ')));
}
console.log(`lunar : 일치 ${pct(fails.lunar.length, totals.lunar)}`);
fails.lunar.slice(0, 8).forEach((f) => console.log('   ', f.join('  |  ')));

// 1967-03-08 12:00 (요구사항 예시)
const ex = computeSaju({ year: 1967, month: 3, day: 8, hour: 12, minute: 0 });
console.log('\n1967-03-08 12:00 →', ['year', 'month', 'day', 'time'].map((k) => gz(ex.pillars[k])).join(' '),
  '| 오행', JSON.stringify(ex.elements));
console.log('입춘', JSON.stringify(getSolarTerms(1967)[2].kst));

// 음력 → 양력 왕복 검증 (표본)
let rt = 0; let rtBad = 0;
for (let i = 0; i < 400; i += 1) {
  const y = 1902 + Math.floor(Math.random() * 195);
  const s = { year: y, month: 1 + Math.floor(Math.random() * 12), day: 1 + Math.floor(Math.random() * 28) };
  const l = solarToLunar(s.year, s.month, s.day);
  if (!l) continue;
  const back = lunarToSolar(l.year, l.month, l.day, l.isLeapMonth);
  rt += 1;
  if (!back || back.year !== s.year || back.month !== s.month || back.day !== s.day) {
    rtBad += 1;
    if (rtBad < 5) console.log('roundtrip fail', s, l, back);
  }
}
console.log(`음↔양 왕복: ${rt - rtBad}/${rt} 일치`);
