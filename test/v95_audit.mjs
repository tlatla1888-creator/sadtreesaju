/* v95 감사 — 2027년 전반 통합 풀이(여섯 갈래 장문) · 결정론 · 글자 수 · 날짜 정확성 · 모순 없음.
 *
 *  여러 사주(표본 4 + 격자 120 명식)에서 newyear2027.js 의 model.integrated 를 검사한다.
 *  - 갈래 여섯 개(total·money·love·work·health·plan) · 갈래마다 3문단 이상 · 글자 수 하한
 *  - 난수·시각 없이 같은 사주면 같은 문장(결정론)
 *  - 인용한 달·날짜가 모두 계산값(model.months.range / goodDays / cautionDays / guiinDays)에 있을 것
 *  - 신호등·좋은 달·조심할 달·한 줄 총평·키워드와 모순 없음
 *  - 'undefined'·'NaN'·'(을)를'·'%으로'·'세요이에요' 같은 조사·빈칸 오류 0 · 2026/丙午 잔존 0 · 금지 의료 표현 0
 *
 * 실행: node test/v95_audit.mjs
 */
import { computeSaju, analyzeChart } from '../manseryeok.js';
import { buildNewYear2027Raw } from '../newyear2027-raw.js';

globalThis.window = globalThis;
await import('../newyear2027.js');
const NY = globalThis.window.NY2027;

const SECTION_KEYS = ['total', 'money', 'love', 'work', 'health', 'plan'];
const BANNED_MED = ['얼굴이 달아오르', '두근거리', '얕은 잠', '신맛', '쓴맛', '단맛', '매운맛', '짠맛',
  '간·담', '심장·혈압', '폐·기관지', '신장·방광', '위·비장', '병원에서', '큰 병은 없습니다', '기관지', '혈압',
  '디스크', '당뇨', '고혈압'];
const BAD_PATTERNS = [
  [/undefined/, 'undefined'], [/NaN/, 'NaN'], [/\(을\)를|을\(를\)/, '(을)를'],
  [/%으로/, '%으로'], [/세요이에요/, '세요이에요'], [/예요예요|이에요이에요/, '이중 서술어'],
  [/\.\./, '마침표 중복'], [/ {2,}/, '공백 중복'], [/[가-힣]\s\./, '마침표 앞 공백'],
];

const failures = [];
let stat = { charts: 0, sections: 0, dateChecks: 0, monthChecks: 0, totalChars: 0 };
const named = [];

function noSpace(s) { return String(s || '').replace(/\s/g, ''); }

function checkChart(name, birth, keepNamed) {
  const r = computeSaju({
    year: birth.y, month: birth.m, day: birth.d, hour: birth.h, minute: 0,
    calendar: 'solar', isLeapMonth: false, jasiMode: 'josi',
  });
  const a = analyzeChart(r, { gender: birth.g || 'male', currentYear: 2027 });
  const raw = buildNewYear2027Raw({ result: r, analysis: a });
  const m = NY.build(raw);
  const m2 = NY.build(buildNewYear2027Raw({ result: r, analysis: a }));
  stat.charts += 1;
  const it = m.integrated;
  if (!it || !Array.isArray(it.sections)) { failures.push({ type: 'no_integrated', chart: name }); return; }
  const keys = it.sections.map((s) => s.key);
  if (keys.join(',') !== SECTION_KEYS.join(',')) failures.push({ type: 'keys', chart: name, detail: keys.join(',') });
  if (JSON.stringify(it.sections) !== JSON.stringify(m2.integrated.sections)) failures.push({ type: 'not_deterministic', chart: name });

  const allText = it.sections.map((s) => s.paras.join(' ') + (s.actions && s.actions.length ? ' ' + s.actions.join(' ') : '')).join(' ');
  const total = it.totalChars;
  if (total < 4200) failures.push({ type: 'total_chars', chart: name, detail: total });

  for (const sec of it.sections) {
    stat.sections += 1;
    stat.totalChars += sec.chars;
    const text = sec.paras.join(' ');
    if (!sec.title || !sec.id || !sec.icon) failures.push({ type: 'sec_meta', chart: name, key: sec.key });
    if (sec.paras.length < 3) failures.push({ type: 'sec_paras', chart: name, key: sec.key, detail: sec.paras.length });
    const minBy = { total: 800, money: 750, love: 850, work: 750, health: 480, plan: 650 };
    if (sec.chars < minBy[sec.key]) failures.push({ type: 'sec_chars', chart: name, key: sec.key, detail: sec.chars });
    if (sec.chars !== noSpace(text).length) failures.push({ type: 'chars_mismatch', chart: name, key: sec.key });
    for (const [re, tag] of BAD_PATTERNS) if (re.test(text)) failures.push({ type: 'bad_pattern', chart: name, key: sec.key, detail: tag });
    for (const w of BANNED_MED) if (text.includes(w)) failures.push({ type: 'banned_med', chart: name, key: sec.key, detail: w });
    if (/2026\s*년|2026[-./]|丙午\s*년/.test(text)) failures.push({ type: 'year_2026', chart: name, key: sec.key });
    if (!sec.chips || !sec.chips.length) failures.push({ type: 'no_chips', chart: name, key: sec.key });
  }
  for (const [re, tag] of BAD_PATTERNS) if (re.test(allText)) failures.push({ type: 'bad_pattern_all', chart: name, detail: tag });
  for (const w of BANNED_MED) if (allText.includes(w)) failures.push({ type: 'banned_med_all', chart: name, detail: w });

  const byKey = {};
  it.sections.forEach((s) => { byKey[s.key] = s; });
  const titleOf = (k) => (byKey[k] ? byKey[k].title : '');

  /* 제목이 홍보 훅과 맞물리는지 */
  if (!/돈 들어오는 달과 돈 새는 달/.test(titleOf('money'))) failures.push({ type: 'title_money', chart: name, detail: titleOf('money') });
  if (!/좋은 사람 올까요\?/.test(titleOf('love'))) failures.push({ type: 'title_love', chart: name, detail: titleOf('love') });
  if (!/밀어붙일 때와 버틸 때/.test(titleOf('work'))) failures.push({ type: 'title_work', chart: name, detail: titleOf('work') });
  if (!/몸과 마음 관리 포인트/.test(titleOf('health'))) failures.push({ type: 'title_health', chart: name, detail: titleOf('health') });
  if (!/상반기·하반기·계절별 흐름 & 핵심 실천 3가지/.test(titleOf('plan'))) failures.push({ type: 'title_plan', chart: name, detail: titleOf('plan') });

  /* 신호등·한 줄·키워드 일치 */
  const items = (m.report && m.report.items) || [];
  const sigOf = (d) => items.find((x) => x.domain === d) || null;
  const map = { money: 'money', love: 'family', work: 'work', health: 'health' };
  for (const [k, d] of Object.entries(map)) {
    const sg = sigOf(d);
    if (sg && !byKey[k].paras[0].includes(sg.label)) failures.push({ type: 'signal_label', chart: name, key: k, detail: sg.label });
  }
  /* v95 — 한 줄 총평(oneLine)은 히어로 카드가 이미 보여 주므로 통합 풀이는 그 문장을 통째로 옮기지 않는다(같은 문장 두 번 보이지 않게).
     대신 핵심 키워드·좋은 달·조심할 달이 총운 끝과 계획 끝에 다시 한 번 정리되어 있는지 본다. */
  const kw0 = (m.keywords || [])[0] || '';
  if (kw0 && !byKey.total.paras.join(' ').includes(kw0)) failures.push({ type: 'total_keyword_closing', chart: name, detail: kw0 });
  if (kw0 && !byKey.plan.paras.join(' ').includes(kw0)) failures.push({ type: 'plan_keyword_closing', chart: name, detail: kw0 });
  for (const b of (m.best || [])) {
    if (!byKey.plan.paras.join(' ').includes(b.month + '월')) failures.push({ type: 'best_in_plan', chart: name, detail: b.month });
  }
  for (const c of (m.caution || [])) {
    if (!byKey.plan.paras.join(' ').includes(c.month + '월')) failures.push({ type: 'caution_in_plan', chart: name, detail: c.month });
  }
  /* 통합 풀이가 히어로의 한 줄 총평을 그대로 반복하지 않는지(화면 문장 되풀이 0) */
  if (byKey.total.paras.join(' ').includes(m.oneLine) || byKey.plan.paras.join(' ').includes(m.oneLine)) {
    failures.push({ type: 'oneline_copied', chart: name });
  }
  /* 여섯 갈래 안에서 같은 문장이 두 번 나오지 않는지 */
  const seenSent = new Map();
  for (const sec of it.sections) {
    const text = sec.paras.join(' ');
    for (const s of text.split(/(?<=[.!?])\s+/).map((x) => x.trim()).filter((x) => x.length >= 20)) {
      if (seenSent.has(s) && seenSent.get(s) !== sec.key) failures.push({ type: 'sent_repeat', chart: name, detail: sec.key + ' / ' + s.slice(0, 40) });
      seenSent.set(s, sec.key);
    }
  }
  for (const kw of (m.keywords || [])) {
    if (!byKey.total.paras.join(' ').includes(kw)) failures.push({ type: 'total_keyword', chart: name, detail: kw });
  }
  /* 좋은 달·조심할 달 */
  for (const b of (m.best || [])) {
    stat.monthChecks += 1;
    if (!byKey.total.paras.join(' ').includes(b.month + '월')) failures.push({ type: 'best_in_total', chart: name, detail: b.month });
    if (!byKey.money.paras.join(' ').includes(b.month + '월')) failures.push({ type: 'best_in_money', chart: name, detail: b.month });
  }
  for (const c of (m.caution || [])) {
    stat.monthChecks += 1;
    if (!byKey.total.paras.join(' ').includes(c.month + '월')) failures.push({ type: 'caution_in_total', chart: name, detail: c.month });
  }
  /* 돈이 새는 달(재물)이 가장 좋은 달과 겹치지 않는지 — 모순 */
  const bestSet = new Set((m.best || []).map((b) => b.month));
  const leakTxt = byKey.money.paras[2] || '';
  const leakMatch = /돈이 새기 쉬운 달은 (.*?)이에요/.exec(leakTxt);
  if (leakMatch) {
    const months = [...leakMatch[1].matchAll(/(\d{1,2})월\(/g)].map((x) => +x[1]);
    for (const mm of months) if (bestSet.has(mm)) failures.push({ type: 'leak_is_best', chart: name, detail: mm });
  }
  const jaeMatch = /돈이 직접 움직이는 달은 (.*?)이에요/.exec(byKey.money.paras[1] || '');
  if (jaeMatch) {
    const months = [...jaeMatch[1].matchAll(/(\d{1,2})월\(/g)].map((x) => +x[1]);
    for (const mm of months) {
      const row = m.months.find((r) => r.month === mm);
      if (row && row.fit <= -2.0) failures.push({ type: 'jae_month_very_bad', chart: name, detail: mm + ' ' + row.fitLabel });
    }
  }

  /* 날짜 정확성 — 인용한 모든 '○월 ○일'이 계산값에 있는지 */
  const goodSet = new Set((m.goodDays || []).map((d) => d.text));
  const badSet = new Set((m.cautionDays || []).map((d) => d.text));
  const guiSet = new Set((m.guiinDays || []).map((d) => d.text));
  const ranges = (m.months || []).map((x) => x.range).filter(Boolean);
  const rangeParts = new Set();
  ranges.forEach((rg) => rg.split('~').forEach((p) => rangeParts.add(p.trim())));
  const dayRe = /(\d{1,2}월 \d{1,2}일(?:\([일월화수목금토]\))?)(?:\s*~\s*(\d{1,2}월 \d{1,2}일(?:\([일월화수목금토]\))?))?/g;
  let mt;
  while ((mt = dayRe.exec(allText)) !== null) {
    stat.dateChecks += 1;
    const d1 = mt[1];
    if (mt[2]) {
      if (!ranges.includes(d1 + '~' + mt[2])) failures.push({ type: 'date_range_fab', chart: name, detail: mt[0] });
      continue;
    }
    if (/\([일월화수목금토]\)/.test(d1)) {
      if (!goodSet.has(d1) && !badSet.has(d1) && !guiSet.has(d1)) failures.push({ type: 'date_day_fab', chart: name, detail: d1 });
    } else if (!rangeParts.has(d1)) {
      failures.push({ type: 'date_part_fab', chart: name, detail: d1 });
    }
  }

  /* panelHTML — 여섯 갈래·AI 버튼·펼쳐진 접힘 */
  const html = NY.panelHTML(m);
  for (const id of ['ny95Integrated', 'ny95Total', 'ny95Money', 'ny95Love', 'ny95Work', 'ny95Health', 'ny95Plan', 'nyAiDeepSec', 'nyAiDeep', 'nyAiOut', 'nyAiNote']) {
    if (!html.includes('id="' + id + '"')) failures.push({ type: 'html_id', chart: name, detail: id });
  }
  if (!html.includes('id="nyMore" open')) failures.push({ type: 'fold_not_open', chart: name });
  if (html.includes('id="nyMore"') && html.includes('data-key="total"') && !(html.indexOf('id="ny95Integrated"') < html.indexOf('id="nyReport"'))) {
    failures.push({ type: 'order_integrated_before_report', chart: name });
  }

  if (keepNamed) {
    named.push({
      chart: name, total: it.totalChars, paras: it.totalParagraphs,
      sections: it.sections.map((s) => ({ key: s.key, chars: s.chars, paras: s.paras.length })),
    });
  }
}

/* 표본 4명식 (1967·1985·1998·1972) */
checkChart('1967-03-08 11시 남', { y: 1967, m: 3, d: 8, h: 11, g: 'male' }, true);
checkChart('1985-07-20 08시 여', { y: 1985, m: 7, d: 20, h: 8, g: 'female' }, true);
checkChart('1998-11-03 19시 여', { y: 1998, m: 11, d: 3, h: 19, g: 'female' }, true);
checkChart('1972-01-15 06시 남', { y: 1972, m: 1, d: 15, h: 6, g: 'male' }, true);

/* 격자 120 명식 (10 일간 × 12 월지) — 랜덤 없이 고정 날짜 */
const GAN_DAY = [10, 21, 32]; // 아무 달의 일자(일주 회전용)
const MONTHS = [2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 1];
for (let i = 0; i < 120; i += 1) {
  const y = 1955 + (i % 50);
  const mo = MONTHS[i % 12];
  const d = ((i * 7) % 26) + 2;
  const h = (i * 5) % 24;
  checkChart(`grid-${i}-${y}-${mo}-${d}-${h}`, { y, m: mo, d, h, g: i % 2 ? 'female' : 'male' }, false);
}

const out = {
  charts: stat.charts, sections: stat.sections, totalChars: stat.totalChars,
  dateChecks: stat.dateChecks, monthChecks: stat.monthChecks,
  failureCount: failures.length, failures: failures.slice(0, 20), named,
};
console.log(JSON.stringify(out, null, 1));
if (failures.length) process.exit(1);
