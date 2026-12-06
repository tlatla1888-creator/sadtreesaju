/* app.js의 buildPayload와 같은 모양의 요청 본문을 파일로 만든다(프롬프트 점검용).
 * 실행: node test/make_payload.mjs "1967-3-8" 12 male /tmp/payload.json
 */
import { writeFileSync } from 'node:fs';
import {
  computeSaju, analyzeChart, computeSewun, computeMonthly,
  analyzeLove, analyzeCareer, analyzeCompanion,
} from '../manseryeok.js';

const [y, m, d] = (process.argv[2] || '1967-3-8').split('-').map(Number);
const hour = process.argv[3] === 'none' ? null : Number(process.argv[3] ?? 12);
const gender = process.argv[4] || 'male';
const out = process.argv[5] || 'payload.json';
const readingYear = 2027;
const thisYear = 2026;

const result = computeSaju({ year: y, month: m, day: d, hour, minute: 0, calendar: 'solar' });
const analysis = analyzeChart(result, { gender, currentYear: thisYear });
const seun = computeSewun(result, readingYear);
const months = computeMonthly(result, readingYear);
const love = analyzeLove(result, analysis, { gender, currentYear: thisYear });
const career = analyzeCareer(result, analysis, { currentYear: thisYear });
const companion = analyzeCompanion(result, analysis);

const keys = ['year', 'month', 'day', 'time'];
const payload = {
  name: '최성민',
  gender,
  calendar: 'solar',
  readingYear,
  birth: { solar: result.solar, lunar: result.lunar, hour: result.birthHour, hasTime: result.hasTime },
  saju: {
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
    yongsin: {
      ...analysis.yongsin,
      places: {
        direction: analysis.yongsin.yongsin.map((e) => ({ 목: '동쪽', 화: '남쪽', 토: '집 안·중앙', 금: '서쪽', 수: '북쪽' }[e])).join(', '),
        color: analysis.yongsin.yongsin.map((e) => ({ 목: '푸른색·초록', 화: '붉은색·주황', 토: '노란색·갈색', 금: '흰색·은색', 수: '검정·짙은 남색' }[e])).join(', '),
      },
    },
    shensha: analysis.shensha.map((s) => ({
      name: s.name,
      at: s.bases
        ? s.bases.map((b) => `${b.label} ${b.chars}`).join(' / ')
        : s.at.join('·'),
      text: s.text,
    })),
    agePhases: analysis.agePhases.phases.map((p) => ({
      key: p.key, name: p.name, hanja: p.hanja, period: p.period, ages: p.ages, scope: p.scope,
      pillarText: p.pillarText, stemTenGod: p.stemTenGod, branchTenGod: p.branchTenGod,
      group: p.group, animal: p.animal, plain: p.plain, empty: p.empty,
    })),
    jobType: {
      patterns: analysis.jobType.patterns.map((p) => ({ key: p.key, name: p.name, hanja: p.hanja, share: p.share, summary: p.summary, jobs: p.jobs })),
      primary: {
        key: analysis.jobType.primary.key, name: analysis.jobType.primary.name,
        share: analysis.jobType.primary.share, summary: analysis.jobType.primary.summary,
        jobs: analysis.jobType.primary.jobs, reasons: analysis.jobType.primary.reasons,
        watch: analysis.jobType.primary.watch,
      },
      secondary: {
        key: analysis.jobType.secondary.key, name: analysis.jobType.secondary.name,
        share: analysis.jobType.secondary.share, summary: analysis.jobType.secondary.summary,
        jobs: analysis.jobType.secondary.jobs,
      },
      mixed: analysis.jobType.mixed,
      note: analysis.jobType.note,
    },
    seasonState: {
      monthBranchChar: analysis.seasonState.monthBranchChar,
      monthBranchKo: analysis.seasonState.monthBranchKo,
      seasonName: analysis.seasonState.seasonName,
      seasonElement: analysis.seasonState.seasonElement,
      items: analysis.seasonState.items,
      excess: analysis.seasonState.excess.map((i) => ({ element: i.element, count: i.count })),
      weak: analysis.seasonState.weak.map((i) => ({ element: i.element, state: i.state, count: i.count })),
    },
    familyPalaces: analysis.familyPalaces.palaces.map((p) => ({
      key: p.key, name: p.name, hanja: p.hanja, members: p.members, scope: p.scope,
      char: p.char, ko: p.ko, animal: p.animal, tenGod: p.tenGod, group: p.group,
      plain: p.plain, empty: p.empty,
      relations: p.relations.map((r) => ({ where: r.where, type: r.type, text: r.text })),
    })),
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
      list: analysis.daewun.list.map((x) => ({
        pillar: x.pillar.text,
        ages: `만 ${x.ageFrom}~${x.ageTo}세`,
        gods: `${x.stemTenGod}·${x.branchTenGod}`,
      })),
    },
  },
  love: {
    gender: love.gender,
    spouseGroup: love.spouseGroup,
    spouseLabel: love.spouseLabel,
    spouseGodsText: love.spouseGodsText,
    palace: love.palace,
    palaceRelations: love.palaceRelations.map((r) => ({ where: r.where, other: r.other, type: r.type, note: r.note })),
    stars: love.stars,
    inPalace: love.inPalace,
    charm: love.charm,
    daewun: love.daewun,
    years: love.years,
  },
  career: {
    fits: career.fits,
    missing: career.missing,
    dayElement: career.dayElement,
    industries: career.industries,
    favorableDaewun: career.favorableDaewun,
    years: career.years,
    counts: career.counts,
  },
  companion: {
    cheoneul: companion.cheoneul,
    hap: companion.hap,
    avoid: companion.avoid,
    people: companion.people,
  },
  seun: {
    year: seun.year,
    pillar: seun.pillar.text,
    stemTenGod: seun.stemTenGod,
    branchTenGod: seun.branchTenGod,
    relations: seun.relations.map((r) => r.text),
    isBenmyeong: seun.isBenmyeong,
    isBogeum: seun.isBogeum,
    age: seun.age,
    grade: seun.grade,
  },
  months: months.map((mo) => ({
    month: mo.month,
    pillar: mo.pillar.text,
    stemTenGod: mo.stemTenGod,
    branchTenGod: mo.branchTenGod,
    relations: mo.relations.map((r) => r.text),
    grade: mo.grade,
    period: `${mo.period.from.month}/${mo.period.from.day}~${mo.period.to.month}/${mo.period.to.day}`,
  })),
};

writeFileSync(out, JSON.stringify(payload, null, 1));
console.log('wrote', out, JSON.stringify(payload).length, 'bytes');
