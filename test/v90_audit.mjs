/* v90 교차 일관성 감사 — 10 일간 × 12 월지 = 120 명식
 *  1) 띠 3단 분류(잘 맞는 띠 · 도움과 부딪힘이 함께 오는 띠 · 거리를 둘 띠)가 서로 겹치지 않는다
 *     (화면에 그려지는 '잘 맞는 띠 / 기운이 통하는 사람(용신) / 도움과 부딪힘이 함께 오는 띠 / 거리를 둘 띠' 문장을
 *      실제로 파싱해 띠가 두 단에 동시에 나오지 않는지 확인한다).
 *  2) 조후·용신·건강 문장이 기신(조심할 기운) 오행을 권하지 않는다.
 *  3) 재성 0~2개 명식에 '재다신약'이 나오지 않는다(재성 3개 이상·신약일 때만 나온다).
 *  4) 활성 연간 문구에 2026년·丙午가 남지 않는다.
 * 실행:  node test/v90_audit.mjs
 */
import {
  computeSaju, analyzeChart, analyzeCompanion, analyzeCareer,
} from '../manseryeok.js';
import {
  buildHealthFacts, buildSeasonFacts, buildWealthFacts, buildCareerFacts, buildAgePhaseFacts, buildCompanionFacts,
} from '../contents.js';

const HANJA = ['子', '丑', '寅', '卯', '辰', '巳', '午', '未', '申', '酉', '戌', '亥'];
const HANJA_RE = /([子丑寅卯辰巳午未申酉戌亥])\(/g;

/* 2024~2026 매일에서 (일간 10 × 월지 12) 120 조합을 처음 한 번씩 모은다. */
const charts = new Map();
for (let y = 2024; y <= 2026; y += 1) {
  for (let m = 1; m <= 12; m += 1) {
    for (let d = 1; d <= 28; d += 1) {
      let r;
      try {
        r = computeSaju({ year: y, month: m, day: d, hour: 12, minute: 0, gender: 'male', calendar: 'solar' });
      } catch (e) { continue; }
      const key = `${r.pillars.day.stem}-${r.pillars.month.branch}`;
      if (!charts.has(key)) charts.set(key, { y, m, d });
    }
  }
}

const contradictions = [];
const stats = { charts: 0, tierChecks: 0, gisinChecks: 0, jaeCheck: 120, staleCheck: 0 };

function hanjasIn(value) {
  const out = [];
  let mm;
  HANJA_RE.lastIndex = 0;
  while ((mm = HANJA_RE.exec(String(value || '')))) out.push(mm[1]);
  return [...new Set(out)];
}

for (const [, dt] of charts) {
  const r = computeSaju({ year: dt.y, month: dt.m, day: dt.d, hour: 12, minute: 0, gender: 'male', calendar: 'solar' });
  const a = analyzeChart(r, { gender: 'male', currentYear: 2027 });
  const c = analyzeCompanion(r, a);
  const name = `${dt.y}-${dt.m}-${dt.d} ${r.pillars.day.text}일간 ${r.pillars.month.text}월지`;
  stats.charts += 1;

  /* 1) 띠 3단 분류 — 구조 + 화면 문장 파싱 둘 다 확인 */
  const good = c.tiers.good.map((x) => x.branch);
  const mixed = c.tiers.mixed.map((x) => x.branch);
  const caution = c.tiers.caution.map((x) => x.branch);
  const avoid = c.avoid.map((x) => x.branch);
  const sets = [['good', good], ['mixed', mixed], ['caution', caution]];
  for (let i = 0; i < sets.length; i += 1) {
    for (let j = i + 1; j < sets.length; j += 1) {
      const hit = sets[i][1].filter((b) => sets[j][1].includes(b));
      if (hit.length) contradictions.push({ type: 'tier_overlap', chart: name, detail: `${sets[i][0]}∩${sets[j][0]}=${hit.map((b) => HANJA[b]).join(',')}` });
    }
  }
  for (const b of avoid) {
    if (!mixed.includes(b) && !caution.includes(b)) contradictions.push({ type: 'avoid_not_tiered', chart: name, detail: HANJA[b] });
  }
  for (const m of c.tiers.mixed) {
    if (!(m.conflicts && m.conflicts.length)) contradictions.push({ type: 'mixed_no_conflict', chart: name, detail: m.char });
    if (!(m.factors && m.factors.length)) contradictions.push({ type: 'mixed_no_factor', chart: name, detail: m.char });
  }
  for (const g of c.tiers.good) {
    if (!(g.factors && g.factors.length)) contradictions.push({ type: 'good_no_factor', chart: name, detail: g.char });
    if (avoid.includes(g.branch)) contradictions.push({ type: 'good_hits_avoid', chart: name, detail: g.char });
  }
  for (const x of c.tiers.caution) {
    if (x.factors && x.factors.length) contradictions.push({ type: 'caution_with_factor', chart: name, detail: x.char });
  }

  const facts = buildCompanionFacts({ result: r, analysis: a, companion: c });
  const byLabel = Object.fromEntries(facts.map((f) => [f.label, f.value]));
  const goodLine = Object.entries(byLabel).find(([k]) => k.startsWith('잘 맞는 띠'))?.[1] || '';
  const yongLine = byLabel['기운이 통하는 사람 (용신)'] || '';
  const mixedLine = byLabel['도움과 부딪힘이 함께 오는 띠'] || '';
  const cautionLine = byLabel['거리를 둘 띠'] || '';
  const goodSet = hanjasIn(goodLine);
  const yongSet = hanjasIn(yongLine.split('— 내게 약이 되는')[0] || yongLine);
  const mixedSet = hanjasIn(mixedLine);
  const cautionSet = hanjasIn(cautionLine);
  if (goodSet.some((x) => cautionSet.includes(x))) contradictions.push({ type: 'text_good∩caution', chart: name, detail: goodSet.filter((x) => cautionSet.includes(x)).join(',') });
  if (yongSet.some((x) => cautionSet.includes(x))) contradictions.push({ type: 'text_yongsin∩caution', chart: name, detail: yongSet.filter((x) => cautionSet.includes(x)).join(',') });
  if (goodSet.some((x) => mixedSet.includes(x))) contradictions.push({ type: 'text_good∩mixed', chart: name, detail: goodSet.filter((x) => mixedSet.includes(x)).join(',') });
  if (mixedSet.some((x) => cautionSet.includes(x))) contradictions.push({ type: 'text_mixed∩caution', chart: name, detail: mixedSet.filter((x) => cautionSet.includes(x)).join(',') });
  /* 거리를 둘 띠 문장에 '충·형만 걸리고 … 없는 띠는 없습니다' 안내면 띠가 없는 것이 정상 */
  stats.tierChecks += 1;

  /* 2) 기신 오행 권유 — 조후·용신·건강·계절 문장 */
  const health = buildHealthFacts({ result: r, analysis: a }).map((f) => `${f.label}: ${f.value}`).join(' ');
  const season = buildSeasonFacts({ seasonState: a.seasonState }).map((f) => `${f.label}: ${f.value}`).join(' ');
  const y = a.yongsin || {};
  const yongText = [y.why, y.note, (y.johu && y.johu.text) || '', (y.yearGuide && y.yearGuide.text) || ''].filter(Boolean).join(' ');
  for (const g of (y.gisin || [])) {
    const front = '(?<![가-힣])';
    const pats = [
      new RegExp(`${front}${g}\\s*(?:기운|오행)?\\s*[을를]\\s*(?:중심|보태|채워|살려|더하|챙기|권하|곁들|중히|다스리)`),
      new RegExp(`${front}${g}\\s*(?:기운|오행)?\\s*(?:으로|로)\\s*(?:중심|채워|보태|살려|다스리|돌봐|챙기|좋아)`),
      new RegExp(`${front}${g}\\s*기운(?:을|를)\\s*(?:보태|채워|살려|더해|중심|권)`),
    ];
    for (const [where, t] of [['용신·조후', yongText], ['건강', health], ['계절', season]]) {
      for (const p of pats) {
        const mm = t.match(p);
        if (mm) contradictions.push({ type: 'gisin_recommended', chart: name, detail: `${where} ${g}: ${mm[0]}` });
      }
    }
    stats.gisinChecks += 1;
  }

  /* 3) 재다신약 오용 */
  const reCount = a.tenGodCounts.재성;
  const wealth = buildWealthFacts({ result: r, analysis: a, seun: null, daewun: a.daewun }).map((f) => `${f.label}: ${f.value}`).join(' ');
  const allText = [wealth, health, season, yongText].join(' ');
  const hasJae = allText.includes('재다신약');
  if (hasJae && reCount < 3) contradictions.push({ type: 'jaedasinyak_misuse', chart: name, detail: `재성 ${reCount}개` });
  if (reCount >= 3 && a.strength.verdict === '신약' && !hasJae) contradictions.push({ type: 'jaedasinyak_missing', chart: name, detail: `재성 ${reCount}개 신약` });

  /* 4) 2026년 / 丙午 잔존 */
  if (/2026년|丙午/.test(allText)) {
    const mm = allText.match(/.{0,10}(?:2026년|丙午).{0,10}/);
    contradictions.push({ type: 'stale_2026', chart: name, detail: mm ? mm[0] : '' });
  }
  stats.staleCheck += 1;
}

const out = {
  combos: charts.size,
  stats,
  contradictionCount: contradictions.length,
  contradictions: contradictions.slice(0, 30),
};
console.log(JSON.stringify(out));
process.exit(contradictions.length ? 1 : 0);
