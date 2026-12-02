/* app.js의 gunghapPayload와 같은 모양의 요청 본문을 파일로 만든다(프롬프트 점검용).
 * 실행: node test/make_gunghap_payload.mjs 1967-3-8 12 male 1970-5-14 8 female love /tmp/gh.json
 * (인자를 비우면 예시 두 사람·연인·부부로 만든다)
 */
import { writeFileSync } from 'node:fs';
import { computeSaju, analyzeChart, analyzeGunghap } from '../manseryeok.js';
import { RELATION_LABEL, yongsinPlaces } from '../contents.js';

const args = process.argv.slice(2);
const [aDate = '1967-3-8', aHour = '12', aGender = 'male',
  bDate = '1970-5-14', bHour = '8', bGender = 'female', relation = 'love'] = args;
const out = args[7] || 'gh-payload.json';
const thisYear = 2026;
const readingYear = 2027;

function person(date, hourArg, gender, name) {
  const [y, m, d] = date.split('-').map(Number);
  const hour = hourArg === 'none' ? null : Number(hourArg);
  const result = computeSaju({ year: y, month: m, day: d, hour, minute: 0, calendar: 'solar' });
  const analysis = analyzeChart(result, { gender, currentYear: thisYear });
  return { result, analysis, name, gender };
}

const keys = ['year', 'month', 'day', 'time'];

function sajuPayload(result, analysis) {
  return {
    pillars: keys.filter((k) => result.pillars[k]).map((k) => ({
      position: k,
      text: result.pillars[k].text,
      stem: result.pillars[k].stemChar,
      branch: result.pillars[k].branchChar,
      stemElement: result.pillars[k].stemElement,
      branchElement: result.pillars[k].branchElement,
      stemTenGod: analysis.tenGods[k].stem,
      branchTenGod: analysis.tenGods[k].branch,
    })),
    elements: result.elements,
    dayMaster: result.dayMaster,
    dayMasterElement: result.dayMasterElement,
    tenGodCounts: analysis.tenGodCounts,
    strength: {
      verdict: analysis.strength.verdict,
      supportPct: analysis.strength.supportPct,
      supportElements: analysis.strength.supportElements,
      drainElements: analysis.strength.drainElements,
      season: analysis.strength.season,
      monthElement: analysis.strength.monthElement,
    },
    yongsin: { ...analysis.yongsin, places: yongsinPlaces(analysis.yongsin) },
    shensha: analysis.shensha.map((s) => ({ name: s.name, at: s.at.join('·'), text: s.text })),
    relations: analysis.relations.map((r) => ({ type: r.type, where: r.where, text: r.text })),
    daewun: {
      forward: analysis.daewun.forward,
      startAge: analysis.daewun.startAge,
      current: analysis.daewun.current && {
        pillar: analysis.daewun.current.pillar.text,
        ages: `만 ${analysis.daewun.current.ageFrom}~${analysis.daewun.current.ageTo}세`,
        years: `${analysis.daewun.current.yearFrom}~${analysis.daewun.current.yearTo}`,
        gods: `${analysis.daewun.current.stemTenGod}·${analysis.daewun.current.branchTenGod}`,
      },
      list: analysis.daewun.list.map((d) => ({
        pillar: d.pillar.text,
        ages: `만 ${d.ageFrom}~${d.ageTo}세`,
        gods: `${d.stemTenGod}·${d.branchTenGod}`,
      })),
    },
  };
}

const a = person(aDate, aHour, aGender, args[8] || '최성민');
const b = person(bDate, bHour, bGender, args[9] || '김영희');
const g = analyzeGunghap({ a, b, relation, currentYear: thisYear });

const personPayload = (p, role, zodiac) => ({
  role,
  name: p.name || null,
  gender: p.gender,
  zodiac,
  birth: { solar: p.result.solar, lunar: p.result.lunar, hour: p.result.birthHour, hasTime: p.result.hasTime },
  saju: sajuPayload(p.result, p.analysis),
});

const payload = {
  mode: 'gunghap',
  relation: g.relation,
  relationLabel: RELATION_LABEL[g.relation],
  readingYear,
  people: [personPayload(a, 'A', g.A.zodiac), personPayload(b, 'B', g.B.zodiac)],
  gunghap: {
    score: g.score,
    band: g.band,
    stem: {
      pairs: g.stem.pairs.map((r) => r.text),
      hapElement: g.stem.hapElement,
      sameStem: g.stem.sameStem,
      viewOfB: g.stem.viewOfB,
      viewOfA: g.stem.viewOfA,
      flowAB: g.stem.flowAB,
      flowBA: g.stem.flowBA,
      spouseA: g.stem.spouseA,
      spouseB: g.stem.spouseB,
    },
    branches: {
      day: g.branches.day.map((r) => r.text),
      sameDay: g.branches.sameDay,
      rhythm: g.branches.rhythm.map((r) => `${r.side} ${r.text}`),
      year: g.branches.year.map((r) => r.text),
      time: g.branches.time.map((r) => r.text),
    },
    triad: g.triad.map((t) => ({
      label: t.label,
      members: t.members.map((m) => `${m.branch}(${m.animal}띠, ${m.who})`),
    })),
    fill: g.fill,
    gisin: g.gisin,
    cheoneul: g.cheoneul,
    charm: g.charm,
    reasons: g.reasons,
  },
};

writeFileSync(out, JSON.stringify(payload, null, 1));
console.log('wrote', out, JSON.stringify(payload).length, 'bytes', '| score', g.score, g.band);
