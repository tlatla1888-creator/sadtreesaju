/* v90 네 기둥 직언 유추 · 건강운 · 귀인 띠 3단 — 표본 4개 명식의 실제 문장을 JSON으로 뽑는다.
 * 실행: node test/v90_samples.mjs
 */
import { computeSaju, analyzeChart, analyzeCompanion } from '../manseryeok.js';
import { buildHealthFacts, buildSeasonFacts, buildCompanionFacts, buildAgePhaseFacts } from '../contents.js';

const SAMPLES = [
  ['1967_1100_m', { year: 1967, month: 3, day: 8, hour: 11, minute: 0, gender: 'male' }],
  ['1967_nohour_m', { year: 1967, month: 3, day: 8, hour: null, minute: null, gender: 'male' }],
  ['1988_1000_m', { year: 1988, month: 5, day: 15, hour: 10, minute: 0, gender: 'male' }],
  ['1995_1400_f', { year: 1995, month: 11, day: 22, hour: 14, minute: 0, gender: 'female' }],
];

const out = {};
for (const [name, inp] of SAMPLES) {
  const r = computeSaju({ ...inp, calendar: 'solar' });
  const a = analyzeChart(r, { gender: inp.gender, currentYear: 2027 });
  const c = analyzeCompanion(r, a);
  out[name] = {
    pillars: ['year', 'month', 'day', 'time'].map((k) => (r.pillars[k] ? r.pillars[k].text : null)),
    dayMaster: r.dayMaster,
    phases: a.agePhases.phases.map((p) => ({
      key: p.key, name: p.name, ages: p.ages, theme: p.theme, pillarText: p.pillarText,
      stemTenGod: p.stemTenGod, branchTenGod: p.branchTenGod, plain: p.plain, rel: p.rel, empty: p.empty,
    })),
    ageFacts: buildAgePhaseFacts({ agePhases: a.agePhases }),
    health: buildHealthFacts({ result: r, analysis: a }),
    season: buildSeasonFacts({ seasonState: a.seasonState }),
    companion: buildCompanionFacts({ result: r, analysis: a, companion: c }),
    companionTiers: {
      good: c.tiers.good.map((g) => ({ char: g.char, animal: g.animal, factors: g.factors })),
      mixed: c.tiers.mixed.map((m) => ({ char: m.char, animal: m.animal, factors: m.factors, conflicts: m.conflicts })),
      caution: c.tiers.caution.map((x) => ({ char: x.char, animal: x.animal, conflicts: x.conflicts })),
    },
    yongsin: a.yongsin.yongsin,
    gisin: a.yongsin.gisin || [],
    johu: (a.yongsin.johu && a.yongsin.johu.text) || '',
    why: a.yongsin.why || '',
    yearGuide: (a.yongsin.yearGuide && a.yongsin.yearGuide.text) || '',
  };
}
console.log(JSON.stringify(out));
