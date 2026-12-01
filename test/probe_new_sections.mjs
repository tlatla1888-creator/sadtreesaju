/* 새 섹션(연애·직업·귀인) 계산을 눈으로 확인하는 임시 스크립트.
 * 실행: node test/probe_new_sections.mjs "1967-3-8" 12 male
 */
import {
  computeSaju, analyzeChart, computeSewun, computeMonthly,
  analyzeLove, analyzeCareer, analyzeCompanion,
} from '../manseryeok.js';
import {
  buildLoveFacts, buildCareerFacts, buildCompanionFacts, buildSampleReading,
} from '../contents.js';

const [y, m, d] = (process.argv[2] || '1967-3-8').split('-').map(Number);
const hour = process.argv[3] === 'none' ? null : Number(process.argv[3] ?? 12);
const gender = process.argv[4] || 'male';

const result = computeSaju({ year: y, month: m, day: d, hour, minute: 0, calendar: 'solar' });
const analysis = analyzeChart(result, { gender, currentYear: 2026 });
const love = analyzeLove(result, analysis, { gender, currentYear: 2026 });
const career = analyzeCareer(result, analysis, { currentYear: 2026 });
const companion = analyzeCompanion(result, analysis);
const seun = computeSewun(result, 2027);
const months = computeMonthly(result, 2027);

console.log('=== 사주 ===');
console.log(['year', 'month', 'day', 'time'].map((k) => result.pillars[k] && result.pillars[k].text).join(' '));
console.log('일간', result.dayMaster, '| 신강약', analysis.strength.verdict, analysis.strength.supportPct, '| 용신', analysis.yongsin.yongsin.join('·'));
console.log('십성', JSON.stringify(analysis.tenGodCounts));

console.log('\n=== 연애·배우자운 ===');
buildLoveFacts({ result, analysis, love }).forEach((f) => console.log(`· ${f.label}: ${f.value}`));

console.log('\n=== 직업·진급운 ===');
buildCareerFacts({ result, analysis, career }).forEach((f) => console.log(`· ${f.label}: ${f.value}`));

console.log('\n=== 귀인 ===');
buildCompanionFacts({ result, analysis, companion }).forEach((f) => console.log(`· ${f.label}: ${f.value}`));

console.log('\n=== 샘플 풀이 (AI 없을 때) ===');
const sample = buildSampleReading({ result, analysis, seun, months, love, career, companion });
sample.sections.forEach((s) => console.log(`[${s.key}] ${s.title}\n${s.body}\n`));
console.log('months', sample.months.length);

console.log('\n=== API 페이로드 ===');
const payload = {
  name: '최성민', gender, readingYear: 2027,
  love: {
    spouseGroup: love.spouseGroup, spouseLabel: love.spouseLabel, palace: love.palace,
    palaceRelations: love.palaceRelations, stars: love.stars, charm: love.charm,
    daewun: love.daewun, years: love.years,
  },
  career: {
    fits: career.fits, missing: career.missing, dayElement: career.dayElement,
    industries: career.industries, favorableDaewun: career.favorableDaewun, years: career.years,
  },
  companion: { cheoneul: companion.cheoneul, hap: companion.hap, avoid: companion.avoid, people: companion.people },
};
console.log(JSON.stringify(payload, null, 1).slice(0, 3000));
