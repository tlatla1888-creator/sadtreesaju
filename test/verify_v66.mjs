/* v66 정밀도 검증 — 지지 형(刑) 대칭 · 표준시 보정 전수 · 서머타임 경계 · 2024 24절기 표.
 *
 *   node test/verify_v66.mjs
 *   실패가 있으면 exit code 1.
 *
 * 외부 라이브러리 없이 저장소의 엔진(manseryeok.js)만 쓴다.
 */
import {
  branchPairs, BRANCHES, SOLAR_TERMS, getSolarTerms,
  inDst, clockOffsetHours, standardOffsetHours, toStandardClock, checkDstBoundary,
  computeSaju, analyzeChart, analyzeCompanion,
} from '../manseryeok.js';

let pass = 0;
const failures = [];
function check(name, ok, detail) {
  if (ok) { pass += 1; return; }
  failures.push(`${name}${detail ? ` — ${detail}` : ''}`);
}
const pad2 = (n) => String(n).padStart(2, '0');
const iso = (c) => `${c.year}-${pad2(c.month)}-${pad2(c.day)}`;

/* ------------------------------------------------------------------ */
console.log('[a] 지지 형(刑) — branchPairs 12×12 = 144방향 대칭 검사');
{
  const sig = (list) => list.map((p) => `${p.type}:${p.element ?? '-'}`).sort().join('|');
  let asym = 0;
  const asymEx = [];
  let symmetricHyung = 0;
  for (let a = 0; a < 12; a += 1) {
    for (let b = 0; b < 12; b += 1) {
      const ab = branchPairs(a, b);
      const ba = branchPairs(b, a);
      if (sig(ab) !== sig(ba)) {
        asym += 1;
        if (asymEx.length < 8) asymEx.push(`${BRANCHES[a]}${BRANCHES[b]} [${sig(ab)}] ↔ ${BRANCHES[b]}${BRANCHES[a]} [${sig(ba)}]`);
      }
      if (ab.some((p) => p.type === '형') && ba.some((p) => p.type === '형')) symmetricHyung += 1;
    }
  }
  check('144방향 branchPairs(a,b) ↔ branchPairs(b,a) 타입·오행 완전 대칭 (불일치 0)', asym === 0, asymEx.join(' / '));
  console.log(`    144방향 대칭 불일치: ${asym}건`);

  /* 丑未·丑戌·寅巳·寅申·巳申·未戌 — 6짝(12방향) 모두 형 */
  const sixPairs = [['丑', '未'], ['丑', '戌'], ['寅', '巳'], ['寅', '申'], ['巳', '申'], ['未', '戌']];
  let sixBad = 0;
  for (const [x, y] of sixPairs) {
    const a = BRANCHES.indexOf(x);
    const b = BRANCHES.indexOf(y);
    const fwd = branchPairs(a, b).filter((p) => p.type === '형').length;
    const rev = branchPairs(b, a).filter((p) => p.type === '형').length;
    if (fwd !== 1 || rev !== 1) { sixBad += 1; console.log(`    실패: ${x}${y} 정방향 ${fwd} / 역방향 ${rev}`); }
  }
  check('丑未·丑戌·寅巳·寅申·巳申·未戌 6짝(12방향) 모두 형 1개씩', sixBad === 0, `불일치 ${sixBad}방향`);
  console.log(`    지정 6짝(12방향) 형 성립 여부: ${sixBad === 0 ? '모두 성립' : `실패 ${sixBad}`}`);

  /* 辰午酉亥 자형(a===b) — 형 정확히 1개 */
  const selfs = [[4, '辰'], [6, '午'], [9, '酉'], [11, '亥']];
  const selfCounts = selfs.map(([i, ch]) => {
    const n = branchPairs(i, i).filter((p) => p.type === '형').length;
    return `${ch}${ch}=${n}`;
  });
  check('辰午酉亥 자형(a===b) 각각 형 정확히 1개', selfs.every(([i]) => branchPairs(i, i).filter((p) => p.type === '형').length === 1), selfCounts.join(' '));
  console.log(`    자형: ${selfCounts.join(' · ')}`);

  /* 자형이 아닌 같은 글자 辰午酉亥 외에는 a===b 형이 없어야 한다 */
  const selfNonHyung = [];
  for (let i = 0; i < 12; i += 1) {
    if ([4, 6, 9, 11].includes(i)) continue;
    if (branchPairs(i, i).some((p) => p.type === '형')) selfNonHyung.push(BRANCHES[i]);
  }
  check('辰午酉亥 외 같은 글자에는 형이 없다', selfNonHyung.length === 0, selfNonHyung.join(','));

  /* 유형별 등장 횟수 */
  const typeCount = {};
  for (let a = 0; a < 12; a += 1) for (let b = 0; b < 12; b += 1) {
    for (const p of branchPairs(a, b)) typeCount[p.type] = (typeCount[p.type] || 0) + 1;
  }
  console.log(`    유형별 등장(144방향 합): ${Object.entries(typeCount).map(([k, v]) => `${k} ${v}`).join(' · ')}`);
  check('형 등장 방향 수 = 12(삼형 6짝×2) + 2(子卯 상형) + 4(자형) = 18', typeCount['형'] === 18, `got ${typeCount['형']}`);
}

/* ------------------------------------------------------------------ */
console.log('\n[b] toStandardClock 4,320분 전수 검사 (1957-07-01 · 1988-07-01 · 1900-01-01)');
{
  const days = [
    { y: 1957, m: 7, d: 1, shift: -30, label: '1957-07-01 UTC+8:30 + 서머타임 = UTC+9:30 → −30분' },
    { y: 1988, m: 7, d: 1, shift: -60, label: '1988-07-01 UTC+9 + 서머타임 = UTC+10 → −60분' },
    /* 1900-01-01은 서울 지방평균시 UTC+8:27:52 → 9:00 − 8:27:52 = 32분 8초 → 반올림 +32분.
       (요청서에는 +30으로 적혀 있었으나 엔진의 LMT 반올림 값은 +32분이다.) */
    { y: 1900, m: 1, d: 1, shift: 32, label: '1900-01-01 지방평균시 UTC+8:27:52 → +32분(반올림)' },
  ];
  let total = 0;
  let fail = 0;
  const ex = [];
  for (const { y, m, d, shift, label } of days) {
    let dayFail = 0;
    let dayEx = null;
    for (let mins = 0; mins < 1440; mins += 1) {
      const h = Math.floor(mins / 60);
      const mi = mins % 60;
      const got = toStandardClock(y, m, d, h, mi);
      const wantDate = new Date(Date.UTC(y, m - 1, d, h, mi + shift));
      const want = {
        year: wantDate.getUTCFullYear(), month: wantDate.getUTCMonth() + 1, day: wantDate.getUTCDate(),
        hour: wantDate.getUTCHours(), minute: wantDate.getUTCMinutes(), shiftMinutes: shift,
      };
      total += 1;
      const ok = got.year === want.year && got.month === want.month && got.day === want.day
        && got.hour === want.hour && got.minute === want.minute && got.shiftMinutes === want.shiftMinutes;
      if (!ok) {
        fail += 1;
        dayFail += 1;
        if (!dayEx) dayEx = `${pad2(h)}:${pad2(mi)} → ${JSON.stringify(got)} (want ${JSON.stringify(want)})`;
      }
    }
    if (dayEx && ex.length < 5) ex.push(`${label}: ${dayEx}`);
    console.log(`    ${label} — 1,440분 중 실패 ${dayFail}`);
  }
  check('toStandardClock 4,320분 전수 검사 실패 0', fail === 0, ex.join(' / '));
  console.log(`    합계 ${total}분 · 실패 ${fail}`);

  /* 대표 회귀: 1957-07-01 01:30 → 01:00 (시주 乙丑) */
  const s = toStandardClock(1957, 7, 1, 1, 30);
  check('1957-07-01 01:30 → 표준시 01:00 (shiftMinutes −30)',
    s.year === 1957 && s.month === 7 && s.day === 1 && s.hour === 1 && s.minute === 0 && s.shiftMinutes === -30,
    JSON.stringify(s));
  const r = computeSaju({ calendar: 'solar', year: 1957, month: 7, day: 1, hour: 1, minute: 30 });
  const t = r.pillars.time ? r.pillars.time.text : null;
  check('1957-07-01 01:30 시주 = 乙丑', t === '乙丑', `got ${t}`);
  console.log(`    1957-07-01 01:30 → 표준시 ${s.hour}:${pad2(s.minute)} · 시주 ${t}`);

  /* 자정·월 경계 넘김 확인 (1957-07-01 00:00 → 1957-06-30 23:30, 1900-01-01 23:59 → 1900-01-02 00:31) */
  const rollBack = toStandardClock(1957, 7, 1, 0, 0);
  check('1957-07-01 00:00 → 전날 23:30 (날짜 넘김)', rollBack.year === 1957 && rollBack.month === 6 && rollBack.day === 30 && rollBack.hour === 23 && rollBack.minute === 30, JSON.stringify(rollBack));
  const rollFwd = toStandardClock(1900, 1, 1, 23, 59);
  check('1900-01-01 23:59 → 1900-01-02 00:31 (날짜 넘김)', rollFwd.year === 1900 && rollFwd.month === 1 && rollFwd.day === 2 && rollFwd.hour === 0 && rollFwd.minute === 31, JSON.stringify(rollFwd));
}

/* ------------------------------------------------------------------ */
console.log('\n[c] 서머타임 전환 경계 회귀 — 1988-05-08(시작) · 1988-10-09(종료)');
{
  const fmtStd = (c) => `${c.year}-${pad2(c.month)}-${pad2(c.day)} ${pad2(c.hour)}:${pad2(c.minute)} (shift ${c.shiftMinutes >= 0 ? '+' : ''}${c.shiftMinutes})`;
  for (const [y, m, d] of [[1988, 5, 8], [1988, 10, 9]]) {
    console.log(`  ${y}-${pad2(m)}-${pad2(d)}`);
    console.log('    시각    | inDst | clockOffset | toStandardClock                         | checkDstBoundary');
    for (const [h, mi] of [[1, 59], [2, 0], [2, 30], [2, 59], [3, 0]]) {
      const dst = inDst(y, m, d, h, mi);
      const off = clockOffsetHours(y, m, d, h, mi);
      const std = toStandardClock(y, m, d, h, mi);
      const bd = checkDstBoundary(y, m, d, h, mi);
      console.log(`    ${pad2(h)}:${pad2(mi)} | ${String(dst).padEnd(5)} | UTC+${String(off).padEnd(9)} | ${fmtStd(std).padEnd(40)} | ${bd.kind}`);
    }
  }
  /* 단언 */
  const kindAt = (y, m, d, h, mi) => checkDstBoundary(y, m, d, h, mi).kind;
  const gapOk = kindAt(1988, 5, 8, 1, 59) === 'none' && kindAt(1988, 5, 8, 2, 0) === 'gap'
    && kindAt(1988, 5, 8, 2, 30) === 'gap' && kindAt(1988, 5, 8, 2, 59) === 'gap' && kindAt(1988, 5, 8, 3, 0) === 'none';
  const foldOk = kindAt(1988, 10, 9, 1, 59) === 'none' && kindAt(1988, 10, 9, 2, 0) === 'fold'
    && kindAt(1988, 10, 9, 2, 30) === 'fold' && kindAt(1988, 10, 9, 2, 59) === 'fold' && kindAt(1988, 10, 9, 3, 0) === 'none';
  check('1988-05-08 02:00~02:59 = gap(없는 시각), 01:59·03:00 = none', gapOk, [1, 59, 2, 0, 2, 30, 2, 59, 3, 0].map((_, i, arr) => (i % 2 ? '' : `${arr[i]}:${pad2(arr[i + 1])}=${kindAt(1988, 5, 8, arr[i], arr[i + 1])}`)).join(' '));
  check('1988-10-09 02:00~02:59 = fold(겹친 시각), 01:59·03:00 = none', foldOk, [1, 59, 2, 0, 2, 30, 2, 59, 3, 0].map((_, i, arr) => (i % 2 ? '' : `${arr[i]}:${pad2(arr[i + 1])}=${kindAt(1988, 10, 9, arr[i], arr[i + 1])}`)).join(' '));

  const gapMsg = checkDstBoundary(1988, 5, 8, 2, 30);
  const foldMsg = checkDstBoundary(1988, 10, 9, 2, 30);
  check('gap 메시지에 1988-05-08 02:00~02:59 포함', gapMsg.kind === 'gap' && typeof gapMsg.message === 'string' && gapMsg.message.includes('1988-05-08 02:00~02:59'), gapMsg.message);
  check('fold 메시지에 1988-10-09 02:00~02:59 포함', foldMsg.kind === 'fold' && typeof foldMsg.message === 'string' && foldMsg.message.includes('1988-10-09 02:00~02:59'), foldMsg.message);
  check('경계 아닌 시각은 message null', checkDstBoundary(1988, 5, 8, 3, 0).message === null && checkDstBoundary(2026, 12, 19, 12, 0).kind === 'none', '');

  console.log(`    gap 메시지 : ${gapMsg.message}`);
  console.log(`    fold 메시지: ${foldMsg.message}`);

  /* computeSaju에 dstBoundary가 실리는지 (기존 필드 유지) */
  const cg = computeSaju({ calendar: 'solar', year: 1988, month: 5, day: 8, hour: 2, minute: 30 });
  const cf = computeSaju({ calendar: 'solar', year: 1988, month: 10, day: 9, hour: 2, minute: 30 });
  const cn = computeSaju({ calendar: 'solar', year: 1988, month: 7, day: 1, hour: 12, minute: 0 });
  const cnotime = computeSaju({ calendar: 'solar', year: 1988, month: 5, day: 8, hour: null, minute: 0 });
  check('computeSaju 1988-05-08 02:30 dstBoundary.kind = gap', cg.dstBoundary && cg.dstBoundary.kind === 'gap', JSON.stringify(cg.dstBoundary));
  check('computeSaju 1988-10-09 02:30 dstBoundary.kind = fold', cf.dstBoundary && cf.dstBoundary.kind === 'fold', JSON.stringify(cf.dstBoundary));
  check('computeSaju 1988-07-01 12:00 dstBoundary.kind = none', cn.dstBoundary && cn.dstBoundary.kind === 'none', JSON.stringify(cn.dstBoundary));
  check('computeSaju 시각 모름 → dstBoundary.kind = none', cnotime.dstBoundary && cnotime.dstBoundary.kind === 'none', JSON.stringify(cnotime.dstBoundary));
  check('standardTime에 dstBoundary 동봉 + 기존 필드(year·month·day·hour·minute·shiftMinutes·offsetHours) 유지',
    cg.standardTime && cg.standardTime.dstBoundary && cg.standardTime.dstBoundary.kind === 'gap'
      && ['year', 'month', 'day', 'hour', 'minute', 'shiftMinutes', 'offsetHours'].every((k) => k in cg.standardTime),
    JSON.stringify(cg.standardTime));
  check('toStandardClock 반환에 dstBoundary 동봉', toStandardClock(1988, 5, 8, 2, 30).dstBoundary.kind === 'gap' && toStandardClock(2026, 1, 1, 0, 0).dstBoundary.kind === 'none', '');

  /* 다른 해 전환 경계도 같은 규칙인지 — 1987-05-10 02:xx gap, 1987-10-11 02:xx fold, 1948-06-01 00:xx gap */
  check('1987-05-10 02:30 = gap / 1987-10-11 02:30 = fold',
    kindAt(1987, 5, 10, 2, 30) === 'gap' && kindAt(1987, 10, 11, 2, 30) === 'fold',
    `${kindAt(1987, 5, 10, 2, 30)} / ${kindAt(1987, 10, 11, 2, 30)}`);
  check('1948-06-01 00:30 = gap(자정 시작) / 1948-09-12 23:30 = fold(자정 종료)',
    kindAt(1948, 6, 1, 0, 30) === 'gap' && kindAt(1948, 9, 12, 23, 30) === 'fold',
    `${kindAt(1948, 6, 1, 0, 30)} / ${kindAt(1948, 9, 12, 23, 30)}`);
  console.log(`    1988-05-08 02:30 표준시 ${fmtStd(toStandardClock(1988, 5, 8, 2, 30))} · offset UTC+${clockOffsetHours(1988, 5, 8, 2, 30)}`);
  console.log(`    1988-10-09 02:30 표준시 ${fmtStd(toStandardClock(1988, 10, 9, 2, 30))} · offset UTC+${clockOffsetHours(1988, 10, 9, 2, 30)}`);
}

/* ------------------------------------------------------------------ */
console.log('\n[d] 2024년 24절기 (한국 표준시 KST) — KASI 2024 역서 대조용 표');
{
  const terms = getSolarTerms(2024);
  check('2024년 절기 24개 반환', terms.length === 24 && SOLAR_TERMS.length === 24, `${terms.length}`);
  console.log('    번호 | 절기 | 한자 | 황경 | KST(YYYY-MM-DD HH:MM:SS)  | 분 반올림');
  terms.forEach((t, i) => {
    const k = t.kst;
    const sec = `${k.year}-${pad2(k.month)}-${pad2(k.day)} ${pad2(k.hour)}:${pad2(k.minute)}:${pad2(k.second)}`;
    /* 분 반올림 — 초 30 이상이면 다음 분 */
    const rd = new Date(Date.UTC(k.year, k.month - 1, k.day, k.hour, k.minute, k.second) + (k.second >= 30 ? 30000 : 0));
    const rmin = `${rd.getUTCFullYear()}-${pad2(rd.getUTCMonth() + 1)}-${pad2(rd.getUTCDate())} ${pad2(rd.getUTCHours())}:${pad2(rd.getUTCMinutes())}`;
    console.log(`    ${String(i + 1).padStart(2, ' ')} | ${t.name} | ${t.hanja} | ${String(t.lon).padStart(3, ' ')}° | ${sec} | ${rmin}`);
  });
  /* 2024 절기 순서·연도 확인: 2024년 소한은 1월, 동지는 12월 */
  check('2024 절기 1번=소한(1월) · 24번=동지(12월)',
    terms[0].name === '소한' && terms[0].kst.month === 1 && terms[23].name === '동지' && terms[23].kst.month === 12,
    `${terms[0].name} ${iso(terms[0].kst)} / ${terms[23].name} ${iso(terms[23].kst)}`);
  check('2024 절기 24개 모두 2024년',
    terms.every((t) => t.kst.year === 2024), terms.filter((t) => t.kst.year !== 2024).map((t) => t.name).join(','));
  /* 절기 시각이 모두 초 단위로 채워져 있는지 */
  check('모든 절기 시각에 시·분·초가 있다', terms.every((t) => Number.isInteger(t.kst.hour) && Number.isInteger(t.kst.minute) && Number.isInteger(t.kst.second)), '');
}

/* ------------------------------------------------------------------ */
console.log('\n[e] 추천/회피 띠(analyzeCompanion) — computeSaju() 일지×월지 12×12 = 144조합 전수 + 역방향 형 회귀');
{
  /* 2024년을 하루씩(정오) 돌려 (월지 12 × 일지 12) 조합마다 실제 날짜 표본을 하나씩 모은다. */
  const sample = new Map();   // `${monthBranch}:${dayBranch}` → { year, month, day }
  for (let ts = Date.UTC(2024, 0, 1); ts < Date.UTC(2025, 0, 1); ts += 86400000) {
    const d = new Date(ts);
    const y = d.getUTCFullYear();
    const m = d.getUTCMonth() + 1;
    const day = d.getUTCDate();
    const r = computeSaju({ calendar: 'solar', year: y, month: m, day, hour: 12, minute: 0 });
    const key = `${r.pillars.month.branch}:${r.pillars.day.branch}`;
    if (!sample.has(key)) sample.set(key, { year: y, month: m, day });
  }
  check('일지×월지 12×12 = 144조합 표본 날짜 확보(2024년)', sample.size === 144, `확보 ${sample.size}/144`);

  const DAY_NOTE = '일지와 형이 되어';
  const MONTH_NOTE = '월지와 형이 되어';
  const aid = (year, month, day) => {
    const result = computeSaju({ calendar: 'solar', year, month, day, hour: 12, minute: 0 });
    const analysis = analyzeChart(result, { gender: '', currentYear: 2026 });
    const companion = analyzeCompanion(result, analysis);
    return { result, companion };
  };

  let combos = 0;
  let mismatchHyung = 0;
  let mismatchHap = 0;
  let checkedCandidates = 0;
  let hyungHits = 0;
  const ex = [];

  for (let mb = 0; mb < 12; mb += 1) {
    for (let db = 0; db < 12; db += 1) {
      const s = sample.get(`${mb}:${db}`);
      if (!s) { mismatchHyung += 1; if (ex.length < 8) ex.push(`표본 없음 ${BRANCHES[mb]}월 ${BRANCHES[db]}일`); continue; }
      const { result, companion } = aid(s.year, s.month, s.day);
      if (result.pillars.month.branch !== mb || result.pillars.day.branch !== db) {
        mismatchHyung += 1;
        if (ex.length < 8) ex.push(`표본 ${s.year}-${s.month}-${s.day} 월지·일지 불일치`);
        continue;
      }
      combos += 1;

      /* 기대값: branchPairs()를 후보 지지 0..11에 대해 양방향으로 평가한다.
         형이면 일지>월지 순서로 안내 문구가 붙고, 육합·반합이면 추천(hap) 띠가 된다. */
      const wantHyung = new Map();   // 후보 지지 → '일지' | '월지'
      const wantHap = new Set();
      for (let b = 0; b < 12; b += 1) {
        checkedCandidates += 1;
        const dayPairs = branchPairs(b, db);
        const monthPairs = branchPairs(b, mb);
        const dayH = dayPairs.some((p) => p.type === '형');
        const monthH = b !== db && monthPairs.some((p) => p.type === '형');
        if (dayH) wantHyung.set(b, '일지');
        else if (monthH) wantHyung.set(b, '월지');
        if ([...dayPairs, ...monthPairs].some((p) => p.type === '육합' || p.type === '반합')) wantHap.add(b);
      }

      /* 실제 회피 띠에서 '형'이 붙은 후보와 안내 문구 */
      const gotHyung = new Map();
      for (const a of companion.avoid) {
        if (a.types.includes('형')) gotHyung.set(a.branch, a.notes.join(' '));
      }
      let ok = gotHyung.size === wantHyung.size;
      for (const [b, kind] of wantHyung) {
        const note = gotHyung.get(b);
        if (note === undefined) { ok = false; break; }
        const noteOk = kind === '일지' ? note.includes(DAY_NOTE) : note.includes(MONTH_NOTE);
        if (!noteOk) { ok = false; break; }
        hyungHits += 1;
      }
      if (!ok) {
        mismatchHyung += 1;
        if (ex.length < 8) {
          ex.push(`월지 ${BRANCHES[mb]}·일지 ${BRANCHES[db]}: 기대 [${[...wantHyung.keys()].map((b) => BRANCHES[b]).join(',')}] / 실제 [${[...gotHyung.keys()].map((b) => BRANCHES[b]).join(',')}]`);
        }
      }

      /* 추천 띠(hap) — branchPairs()의 육합·반합과 같은 집합인지 */
      const gotHap = new Set(companion.hap.map((h) => h.branch));
      const hapSame = gotHap.size === wantHap.size && [...wantHap].every((b) => gotHap.has(b));
      if (!hapSame) {
        mismatchHap += 1;
        if (ex.length < 8) {
          ex.push(`추천 불일치 월지 ${BRANCHES[mb]}·일지 ${BRANCHES[db]}: 기대 [${[...wantHap].map((b) => BRANCHES[b]).join(',')}] / 실제 [${[...gotHap].map((b) => BRANCHES[b]).join(',')}]`);
        }
      }
    }
  }

  check('144조합 모두 computeSaju() 일지·월지 회피 띠의 형 집합 = branchPairs() 양방향 평가와 일치', mismatchHyung === 0, ex.join(' / '));
  check('144조합 모두 추천 띠(hap) = branchPairs() 육합·반합 집합과 일치', mismatchHap === 0, ex.join(' / '));
  console.log(`    조합 ${combos}/144 · 후보 판정 ${checkedCandidates}건(144×12) · 형 회피 적중 ${hyungHits}건 · 형 불일치 ${mismatchHyung} · 추천 불일치 ${mismatchHap}`);

  /* 역방향 형 회귀 — HYUNG[일지]만 한 방향으로 훑던 예전 코드가 놓치던 6방향.
     월지=일지 표본으로 두어 일지 쪽 관계만 깨끗하게 본다(예: 寅 일지 → 申 회피 띠에 '형'). */
  const reverseCases = [
    ['寅', '申'], ['巳', '寅'], ['申', '巳'],   // 寅巳申 삼형의 역방향
    ['丑', '未'], ['戌', '丑'], ['未', '戌'],   // 丑戌未 삼형의 역방향
  ];
  const revLog = [];
  let revBad = 0;
  for (const [dch, bch] of reverseCases) {
    const db = BRANCHES.indexOf(dch);
    const b = BRANCHES.indexOf(bch);
    const s = sample.get(`${db}:${db}`);
    if (!s) { revBad += 1; continue; }
    const { result, companion } = aid(s.year, s.month, s.day);
    if (result.pillars.day.branch !== db) { revBad += 1; continue; }
    const hit = companion.avoid.find((a) => a.branch === b);
    const hitHyung = Boolean(hit && hit.types.includes('형'));
    const bpHyung = branchPairs(b, db).some((p) => p.type === '형');
    if (!(hitHyung && bpHyung)) revBad += 1;
    revLog.push(`${dch}→${bch} ${hitHyung ? '형✓' : '형✗'}`);
  }
  check('역방향 형 6방향(寅→申·巳→寅·申→巳·丑→未·戌→丑·未→戌) 모두 회피 띠에 형 포함', revBad === 0, revLog.join(' · '));
  console.log(`    역방향 6방향: ${revLog.join(' · ')}`);

  /* 자형(辰午酉亥)도 일지=자기 자신이면 회피 띠에 형으로 남는지(기존 동작 유지) */
  const selfLog = [];
  let selfBad = 0;
  for (const ch of ['辰', '午', '酉', '亥']) {
    const db = BRANCHES.indexOf(ch);
    const s = sample.get(`${db}:${db}`);
    const { companion } = aid(s.year, s.month, s.day);
    const hit = companion.avoid.find((a) => a.branch === db && a.types.includes('형'));
    if (!hit) selfBad += 1;
    selfLog.push(`${ch}${ch}=${hit ? '형' : '없음'}`);
  }
  check('자형 辰·午·酉·亥가 일지 일 때 회피 띠에 자형 유지', selfBad === 0, selfLog.join(' '));
  console.log(`    자형 유지: ${selfLog.join(' · ')}`);
}

/* ------------------------------------------------------------------ */
console.log(`\n===== verify_v66 결과: 통과 ${pass} · 실패 ${failures.length} =====`);
for (const f of failures) console.log(`  ✗ ${f}`);
process.exit(failures.length ? 1 : 0);
