/* v91 감사 — /saju 요약 '2027 丁未년 한눈에'가 2027 신년운세(newyear2027.js)와 같은 계산인지
 * 120 명식(10 일간 × 12 월지) + 표본 6명식으로 확인한다.
 *
 *  - card.oneLine / keywords  ===  model.oneLine / keywords (글자 그대로)
 *  - 4대 영역(재물·일·자리·인연·컨디션) 문장 === 2027 모델 4대 흐름 문장의 첫 문장(원문 그대로)
 *  - 신호등(🟢/🟡/🔴) === model.report.items 의 같은 영역 신호
 *  - 좋은 달/조심할 달 === model.best / model.caution 과 같은 달·간지, 이유는 그 달 월운 행(합·충→용신/기신→십성)에서
 *  - 나이 = 2027 - 출생 연도, 본명년이면 키워드에 '본명년'
 *  - 요약 카드 문장에 기신 오행 권유 0 · 의료 진단 문구 0 · 2026/丙午 잔존 0
 *
 * 실행: node test/v91_audit.mjs
 */
import { computeSaju, analyzeChart, elementDistribution } from '../manseryeok.js';
import { describeElements } from '../contents.js';
import { buildNewYear2027Raw, summary2027CardOf } from '../newyear2027-raw.js';

globalThis.window = globalThis;
const NY = (await import('../newyear2027.js'))?.default || globalThis.window.NY2027;
if (!globalThis.window.NY2027) globalThis.window.NY2027 = NY;

const EL = ['목', '화', '토', '금', '수'];
const TEN_GODS = ['비견', '겁재', '식신', '상관', '편재', '정재', '편관', '정관', '편인', '정인'];
const REL_TYPES = ['육합', '삼합', '반합', '방합', '충', '형', '파', '해'];
const BANNED_MED = ['얼굴이 달아오르', '두근거리', '얕은 잠', '신맛', '쓴맛', '단맛', '매운맛', '짠맛',
  '간·담', '심장·혈압', '폐·기관지', '신장·방광', '위·비장', '병원에서', '큰 병은 없습니다', '기관지', '혈압'];

const contradictions = [];
const stats = { charts: 0, domainChecks: 0, monthChecks: 0, gisinChecks: 0, elementChecks: 0, named: [] };

/* v91 — 오행 분포 설명(describeElements)이 겉/지장간을 정확히 가르고 조사가 맞는지 120+ 명식에서 확인 */
function auditElements(r, name) {
  const dist = elementDistribution(r);
  const text = describeElements(dist.counts, dist);
  stats.elementChecks += 1;
  if (!text || text.includes('undefined') || text.includes('NaN')) contradictions.push({ type: 'elements_text_broken', chart: name, detail: text.slice(0, 80) });
  if (text.includes('조금 아쉬운 편입니다')) contradictions.push({ type: 'elements_old_lumping', chart: name, detail: text.slice(0, 120) });
  /* 지장간까지 펴서 더 설명할 것이 있는데 숨은 천간 이야기가 없으면 모자람 */
  const hidden = dist.hiddenCounts;
  const minC = Math.min(...EL.map((e) => dist.counts[e]));
  const needed = EL.some((e) => (dist.counts[e] <= minC && (hidden[e] || 0) !== dist.counts[e]) || ((hidden[e] || 0) === 0 && dist.counts[e] > 0));
  if (needed && !text.includes('숨은 천간')) contradictions.push({ type: 'elements_hidden_missing', chart: name, detail: text.slice(0, 120) });
  /* 조사 — 목·금은 은/이, 화·토·수는 는/가 */
  const wrongJosa = /(?:(목\(木\)|금\(金\))(?:는|가)|(화\(火\)|토\(土\)|수\(水\))(?:은|이)(?=[^가-힣]|$))/.exec(text);
  if (wrongJosa) contradictions.push({ type: 'elements_josa', chart: name, detail: wrongJosa[0] });
  return text;
}

function relTypesOf(row) {
  const out = [];
  (row.relations || []).forEach((r) => {
    const list = (r && r.types && r.types.length) ? r.types : [r && r.type];
    list.forEach((t) => { if (t && !out.includes(t)) out.push(t); });
  });
  return out;
}

function gisinRecommended(text, gisin) {
  const hits = [];
  const front = '(?<![가-힣])';
  for (const g of gisin) {
    const pats = [
      new RegExp(`${front}${g}\\s*(?:기운|오행)?\\s*[을를]\\s*(?:중심|보태|채워|살려|더하|챙기|권하|곁들|중히|다스리)`),
      new RegExp(`${front}${g}\\s*(?:기운|오행)?\\s*(?:으로|로)\\s*(?:중심|채워|보태|살려|다스리|돌봐|챙기|좋아)`),
      new RegExp(`${front}${g}\\s*기운(?:을|를)\\s*(?:보태|채워|살려|더해|중심|권)`),
    ];
    for (const p of pats) { const m = text.match(p); if (m) hits.push(m[0]); }
  }
  return hits;
}

function auditChart(dt, name) {
  const r = computeSaju({ year: dt.y, month: dt.m, day: dt.d, hour: dt.h, minute: 0, gender: dt.g, calendar: 'solar' });
  const a = analyzeChart(r, { gender: dt.g, currentYear: 2027 });
  const raw = buildNewYear2027Raw({ result: r, analysis: a });
  const model = globalThis.window.NY2027.build(raw);
  const card = summary2027CardOf(model);
  stats.charts += 1;
  auditElements(r, name);

  /* 1) 한 줄 총평 · 키워드 */
  if (card.oneLine !== model.oneLine) contradictions.push({ type: 'oneLine', chart: name, detail: card.oneLine });
  if (JSON.stringify(card.keywords) !== JSON.stringify(model.keywords)) contradictions.push({ type: 'keywords', chart: name, detail: card.keywords });
  if (card.keywords.length !== 4) contradictions.push({ type: 'keyword_count', chart: name, detail: card.keywords.length });
  if (model.sewun.isBenmyeong && !card.keywords.some((k) => k.includes('본명년'))) {
    contradictions.push({ type: 'benmyeong_keyword', chart: name, detail: card.keywords });
  }

  /* 2) 4대 영역 — 모델 문장 그대로의 첫 문장 + 같은 신호등 */
  const items = (model.report && model.report.items) || [];
  const sigOf = (d) => items.find((it) => it.domain === d);
  const fullOf = {
    money: model.money,
    work: (sigOf('work') || {}).comment || '',
    relation: model.relation,
    health: model.health,
  };
  const sigDomain = { money: 'money', work: 'work', relation: 'family', health: 'health' };
  if (card.domains.length !== 4 || card.domains.map((d) => d.key).join(',') !== 'money,work,relation,health') {
    contradictions.push({ type: 'domain_keys', chart: name, detail: card.domains.map((d) => d.key) });
  }
  for (const d of card.domains) {
    stats.domainChecks += 1;
    const full = String(fullOf[d.key] || '');
    if (!d.text) contradictions.push({ type: 'domain_empty', chart: name, detail: d.key });
    else if (!full.startsWith(d.text)) contradictions.push({ type: 'domain_not_from_model', chart: name, detail: `${d.key}: ${d.text}` });
    const sig = sigOf(sigDomain[d.key]);
    if (!sig) contradictions.push({ type: 'domain_sig_missing', chart: name, detail: d.key });
    else if (!d.sig || d.sig.signal !== sig.signal || d.sig.label !== sig.label) {
      contradictions.push({ type: 'domain_sig_mismatch', chart: name, detail: `${d.key}: ${d.sig && d.sig.label} vs ${sig.label}` });
    }
  }

  /* 3) 좋은 달 · 조심할 달 — model.best / model.caution 그대로 + 이유는 그 달 월운 행에서 */
  const rowBy = {};
  model.months.forEach((m) => { rowBy[m.month] = m; });
  if (card.best.length !== model.best.length || card.caution.length !== model.caution.length) {
    contradictions.push({ type: 'month_count', chart: name, detail: `${card.best.length}/${card.caution.length}` });
  }
  const bm = card.best.map((m) => m.month);
  const cm = card.caution.map((m) => m.month);
  if (bm.some((m) => cm.includes(m))) contradictions.push({ type: 'month_overlap', chart: name, detail: `${bm} ∩ ${cm}` });
  for (const [list, kind, ref] of [[card.best, 'good', model.best], [card.caution, 'bad', model.caution]]) {
    list.forEach((m, i) => {
      stats.monthChecks += 1;
      const r0 = ref[i];
      const row = rowBy[m.month];
      if (!r0 || r0.month !== m.month || String(r0.pillar) !== String(m.pillar)) {
        contradictions.push({ type: 'month_mismatch', chart: name, detail: `${kind} ${m.month}월 ${m.pillar} vs ${r0 && r0.month}월 ${r0 && r0.pillar}` });
      }
      if (!row) { contradictions.push({ type: 'month_row_missing', chart: name, detail: m.month }); return; }
      const rts = relTypesOf(row);
      const els = [row.stemElement, row.branchElement].filter(Boolean);
      const reason = m.reason || '';
      if (!reason) { contradictions.push({ type: 'reason_empty', chart: name, detail: m.month }); return; }
      if (REL_TYPES.includes(reason)) {
        if (!rts.includes(reason)) contradictions.push({ type: 'reason_not_relation', chart: name, detail: `${m.month}월 ${reason} ∉ ${rts}` });
      } else if (reason === '용신' || reason === '기신') {
        if (rts.length) contradictions.push({ type: 'reason_element_but_has_relation', chart: name, detail: `${m.month}월 ${reason} / ${rts}` });
        const pool = reason === '용신' ? model.yongsin : model.gisin;
        if (!els.some((e) => pool.includes(e))) contradictions.push({ type: 'reason_element_mismatch', chart: name, detail: `${m.month}월 ${reason} / ${els}` });
      } else if (TEN_GODS.includes(reason)) {
        if (reason !== row.stemTenGod) contradictions.push({ type: 'reason_god_mismatch', chart: name, detail: `${m.month}월 ${reason} vs ${row.stemTenGod}` });
      } else {
        contradictions.push({ type: 'reason_unknown', chart: name, detail: `${m.month}월 ${reason}` });
      }
    });
  }

  /* 4) 나이 기준 */
  if (card.age !== 2027 - dt.y) contradictions.push({ type: 'age', chart: name, detail: `${card.age} vs ${2027 - dt.y}` });

  /* 5) 카드 문장 검문 — 기신 권유 0 · 의료 진단 0 · 2026/丙午 0 */
  const cardText = [
    card.oneLine, ...card.keywords, ...card.domains.map((d) => d.text), card.special,
  ].join(' ');
  const hits = gisinRecommended(cardText, model.gisin || []);
  stats.gisinChecks += (model.gisin || []).length;
  if (hits.length) contradictions.push({ type: 'gisin_recommended', chart: name, detail: hits.join(', ') });
  const med = BANNED_MED.filter((w) => cardText.includes(w));
  if (med.length) contradictions.push({ type: 'medical_claim', chart: name, detail: med });
  if (cardText.includes('2026') || cardText.includes('丙午')) contradictions.push({ type: 'stale_2026', chart: name, detail: cardText.slice(0, 80) });

  return { model, card };
}

/* 120 명식(10 일간 × 12 월지) — v90_audit 과 같은 표본 */
const charts = new Map();
for (let y = 2024; y <= 2026; y += 1) {
  for (let m = 1; m <= 12; m += 1) {
    for (let d = 1; d <= 28; d += 1) {
      let r;
      try { r = computeSaju({ year: y, month: m, day: d, hour: 12, minute: 0, gender: 'male', calendar: 'solar' }); } catch (e) { continue; }
      const key = `${r.pillars.day.stem}-${r.pillars.month.branch}`;
      if (!charts.has(key)) charts.set(key, { y, m, d, h: 12, g: 'male' });
    }
  }
}
for (const [, dt] of charts) {
  auditChart(dt, `${dt.y}-${dt.m}-${dt.d} 12시`);
}

/* 표본 — 60세 환갑·본명년(1967 丁未) 두 시각, 같은 오행 분포의 다른 해, 그 밖의 명식 */
for (const [y, m, d, h, g, tag] of [
  [1967, 3, 8, 11, 'male', '1967-03-08 11시 남'],
  [1967, 3, 8, 19, 'male', '1967-03-08 19시 남'],
  [1967, 4, 20, 11, 'male', '1967-04-20 11시 남'],
  [1999, 7, 9, 13, 'male', '1999-07-09 13시 남'],
  [1988, 5, 15, 10, 'male', '1988-05-15 10시 남'],
  [1995, 11, 22, 14, 'female', '1995-11-22 14시 여'],
]) {
  const { model, card } = auditChart({ y, m, d, h, g }, tag);
  stats.named.push({
    chart: tag, age: card.age, isBenmyeong: model.sewun.isBenmyeong, isBogeum: model.sewun.isBogeum,
    oneLine: card.oneLine, keywords: card.keywords,
    domains: card.domains.map((x) => ({ key: x.key, signal: x.sig && x.sig.signal, label: x.sig && x.sig.label, text: x.text })),
    best: card.best.map((x) => `${x.month}월 ${x.pillar} · ${x.reason}`),
    caution: card.caution.map((x) => `${x.month}월 ${x.pillar} · ${x.reason}`),
  });
}

console.log(JSON.stringify({
  combos: stats.charts,
  contradictionCount: contradictions.length,
  contradictions: contradictions.slice(0, 30),
  stats,
}, null, 1));
if (contradictions.length) process.exit(1);
