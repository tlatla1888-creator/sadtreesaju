/* newyear2027-raw.js — 2027 정미년 계산값(만세력 결과)을 newyear2027.js(build)에 넘길 raw로 묶는다.
 *
 * v91 — 단일 계산 원천(single source of truth):
 *   index.html(?mode=2027 전체 운세)과 saju.html(/saju 요약 '2027 丁未년 한눈에')이
 *   모두 이 함수 하나로 raw를 만들고, window.NY2027.build(raw) 한 곳에서 문장 모델을 만든다.
 *   그래서 두 화면의 한 줄 총평 · 4대 영역 · 좋은 달/조심할 달이 같은 계산에서 나온다.
 *
 * 사용:
 *   import { buildNewYear2027Raw } from './newyear2027-raw.js';
 *   const raw = buildNewYear2027Raw({ result, analysis });   // computeSaju · analyzeChart 결과
 *   const model = window.NY2027.build(raw);
 */
import {
  computeSewun, computeMonthly, computeAuspiciousDays, STEM_ELEMENT, BRANCH_ELEMENT,
  elementPercentages, analyzeCompanion,
} from './manseryeok.js';

export const NY2027_YEAR = 2027;

const POS_KO = { year: '년', month: '월', day: '일', time: '시' };
const KEYS = ['year', 'month', 'day', 'time'];

/**
 * @param {object} args
 * @param {object} args.result   computeSaju 결과
 * @param {object} args.analysis analyzeChart 결과 (currentYear: 2027 기준)
 * @param {number} [args.year]   세운 연도(기본 2027)
 * @param {boolean} [args.withDays] 2027년 365일 좋은 날·조심할 날까지 계산할지(기본 true)
 */
export function buildNewYear2027Raw({ result, analysis, year = NY2027_YEAR, withDays = true }) {
  if (!result || !analysis) return null;
  const seun = computeSewun(result, year);
  const months = computeMonthly(result, year);
  const cur = analysis.daewun && analysis.daewun.current;
  /* v95 — 2027년 전반 통합 풀이(결정론 장문)의 근거: 신강약·오행 비율·십성 개수·여덟 글자·
     가족 자리(육친궁)·귀인 띠 3단·일의 그릇·지금 큰 계절(대운). 모두 이 엔진의 계산값 그대로다. */
  let companion = null;
  try { companion = analyzeCompanion(result, analysis); } catch (e) { companion = null; }
  const ep = elementPercentages(result.elements);
  const tg = analysis.tenGods || {};
  let good = [];
  let caution = [];
  if (withDays) {
    const days = computeAuspiciousDays(result, { year, month: 1, day: 1 }, 365);
    const dayRow = (d) => ({
      date: { year: d.date.year, month: d.date.month, day: d.date.day },
      ganji: d.ganji, ganjiKo: d.ganjiKo, score: d.score, grade: d.grade,
      good: (d.good || []).slice(0, 3), avoid: (d.avoid || []).slice(0, 3),
      reasons: (d.reasons || []).slice(0, 4),
    });
    good = days.good.map(dayRow);
    caution = days.caution.map(dayRow);
  }
  return {
    year,
    age: seun.age,
    pillarsText: KEYS.filter((k) => result.pillars[k])
      .map((k) => `${POS_KO[k]} ${result.pillars[k].text}`).join(' / '),
    dayMaster: result.dayMaster,
    dayMasterElement: result.dayMasterElement,
    yongsin: (analysis.yongsin && analysis.yongsin.yongsin) || [],
    gisin: (analysis.yongsin && analysis.yongsin.gisin) || [],
    daewun: cur ? `${cur.pillar.text} 대운 (${cur.yearFrom}~${cur.yearTo})` : '',
    strength: {
      verdict: analysis.strength && analysis.strength.verdict,
      supportPct: analysis.strength && analysis.strength.supportPct,
      season: analysis.strength && analysis.strength.season,
      monthElement: analysis.strength && analysis.strength.monthElement,
    },
    /* v95 — 통합 풀이·AI 심층 풀이가 함께 쓰는 계산 근거 */
    elementsPct: ep.percents,
    tenGodCounts: analysis.tenGodCounts || null,
    pillars: KEYS.filter((k) => result.pillars[k]).map((k) => ({
      position: k,
      text: result.pillars[k].text,
      stemChar: result.pillars[k].stemChar,
      branchChar: result.pillars[k].branchChar,
      stemElement: result.pillars[k].stemElement,
      branchElement: result.pillars[k].branchElement,
      stemTenGod: (tg[k] && tg[k].stem) || '',
      branchTenGod: (tg[k] && tg[k].branch) || '',
    })),
    daewunInfo: cur ? {
      pillar: cur.pillar.text, yearFrom: cur.yearFrom, yearTo: cur.yearTo,
      ageFrom: cur.ageFrom, ageTo: cur.ageTo,
      stemTenGod: cur.stemTenGod, branchTenGod: cur.branchTenGod,
    } : null,
    familyPalaces: (analysis.familyPalaces && analysis.familyPalaces.palaces ? analysis.familyPalaces.palaces : []).map((p) => ({
      key: p.key, name: p.name, char: p.char, ko: p.ko, animal: p.animal,
      tenGod: p.tenGod, group: p.group, plain: p.plain, empty: !!p.empty,
      relations: (p.relations || []).map((r) => ({ type: r.type, text: r.text })),
    })),
    zodiac: companion ? {
      good: (companion.good || []).map((x) => ({ animal: x.animal, char: x.char, factors: x.factors || [] })),
      mixed: (companion.mixed || []).map((x) => ({ animal: x.animal, char: x.char, factors: x.factors || [], conflicts: x.conflicts || [] })),
      caution: (companion.caution || []).map((x) => ({ animal: x.animal, char: x.char, conflicts: x.conflicts || [] })),
    } : null,
    jobType: analysis.jobType && analysis.jobType.primary ? {
      primary: {
        name: analysis.jobType.primary.name, share: analysis.jobType.primary.share,
        summary: analysis.jobType.primary.summary, jobs: analysis.jobType.primary.jobs,
        watch: analysis.jobType.primary.watch || '',
      },
      patterns: (analysis.jobType.patterns || []).map((p) => ({ key: p.key, name: p.name, share: p.share })),
    } : null,
    sewun: {
      pillarText: seun.pillar.text,
      stemChar: seun.pillar.stemChar,
      branchChar: seun.pillar.branchChar,
      stemElement: STEM_ELEMENT[seun.pillar.stem],
      branchElement: BRANCH_ELEMENT[seun.pillar.branch],
      stemTenGod: seun.stemTenGod,
      branchTenGod: seun.branchTenGod,
      grade: seun.grade,
      score: seun.score,
      isBenmyeong: seun.isBenmyeong,
      isBogeum: seun.isBogeum,
      relations: seun.relations || [],
    },
    monthly: months.map((m) => ({
      month: m.month,
      pillarText: m.pillar.text,
      stemElement: STEM_ELEMENT[m.pillar.stem],
      branchElement: BRANCH_ELEMENT[m.pillar.branch],
      stemTenGod: m.stemTenGod,
      branchTenGod: m.branchTenGod,
      score: m.score,
      grade: m.grade,
      period: m.period,
      relations: m.relations || [],
    })),
    good,
    caution,
  };
}

export default buildNewYear2027Raw;

/* --------------------------------------------------------------------- */
/* v91 — /saju 요약 카드용 도우미: 새 계산을 만들지 않고 newyear2027.js 모델 문장만 자릅니다. */
/* --------------------------------------------------------------------- */

/** 길게 이어진 문장에서 첫 문장만 — 너무 짧으면(20자 미만) 다음 문장까지. 원문 그대로 잘라 쓴다. */
export function crispSentenceOf(text) {
  const s = String(text || '').replace(/\s+/g, ' ').trim();
  if (!s) return '';
  const m = s.match(/^.*?[.!?](?=\s|$)/);
  const first = (m ? m[0] : s).trim();
  if (first.length >= 20) return first;
  const rest = s.slice(first.length).trim();
  if (!rest) return first;
  const m2 = rest.match(/^.*?[.!?](?=\s|$)/);
  return m2 ? `${first} ${m2[0].trim()}` : `${first} ${rest}`;
}

export const MONTH_GOOD_REL = ['육합', '삼합', '반합', '방합'];
export const MONTH_BAD_REL = ['충', '형', '파', '해'];

/** 달의 짧은 이유 — newyear2027.js 월운 행의 합·충(관계) → 없으면 용신/기신 → 없으면 십성(2글자) */
export function monthReasonOf(row, kind, yongsin, gisin) {
  if (!row) return '';
  const types = [];
  (row.relations || []).forEach((r) => {
    const list = (r && r.types && r.types.length) ? r.types : [r && r.type];
    list.forEach((t) => { if (t && !types.includes(t)) types.push(t); });
  });
  const order = kind === 'good' ? MONTH_GOOD_REL.concat(MONTH_BAD_REL) : MONTH_BAD_REL.concat(MONTH_GOOD_REL);
  for (const t of order) if (types.includes(t)) return t;
  const els = [row.stemElement, row.branchElement].filter(Boolean);
  const yong = yongsin || [];
  const gi = gisin || [];
  if (kind === 'good' && els.some((e) => yong.includes(e))) return '용신';
  if (kind === 'bad' && els.some((e) => gi.includes(e))) return '기신';
  if (els.some((e) => yong.includes(e))) return '용신';
  if (els.some((e) => gi.includes(e))) return '기신';
  return row.stemTenGod || '';
}

/** /saju 요약 카드의 데이터(문장·신호등·달 이유) — 화면 HTML 없이 값만 만든다.
 *  모든 값은 newyear2027.js 의 model 에서 그대로 뽑는다(새 계산 없음).
 *  app.js 의 renderSoloGlance 와 test/v91_audit.mjs 가 이 함수 하나를 같이 쓴다. */
export function summary2027CardOf(model) {
  if (!model) return null;
  const items = (model.report && model.report.items) || [];
  const sigOf = (domain) => items.find((it) => it.domain === domain) || null;
  const pick = (sig) => (sig ? { signal: sig.signal, icon: sig.icon, label: sig.label } : null);
  const workSig = sigOf('work');
  const domains = [
    { key: 'money', label: '재물', icon: '💰', sig: pick(sigOf('money')), text: crispSentenceOf(model.money) },
    { key: 'work', label: '일·자리', icon: '💼', sig: pick(workSig), text: crispSentenceOf(workSig && workSig.comment) },
    { key: 'relation', label: '인연', icon: '💞', sig: pick(sigOf('family')), text: crispSentenceOf(model.relation) },
    { key: 'health', label: '컨디션', icon: '🌿', sig: pick(sigOf('health')), text: crispSentenceOf(model.health) },
  ];
  const monthByNo = {};
  (model.months || []).forEach((m) => { monthByNo[m.month] = m; });
  const pickMonths = (list, kind) => (list || []).map((m) => {
    const row = monthByNo[m.month] || null;
    return {
      month: m.month, pillar: m.pillar,
      reason: monthReasonOf(row, kind, model.yongsin, model.gisin),
      fit: row ? row.fit : null, fitLabel: row ? row.fitLabel : '',
    };
  });
  return {
    oneLine: model.oneLine || '',
    keywords: model.keywords || [],
    domains,
    best: pickMonths(model.best, 'good'),
    caution: pickMonths(model.caution, 'bad'),
    special: model.special || '',
    age: model.age,
    isBenmyeong: !!(model.sewun && model.sewun.isBenmyeong),
    isBogeum: !!(model.sewun && model.sewun.isBogeum),
  };
}
