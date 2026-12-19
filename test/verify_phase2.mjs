/* 2단계 검증 — 오행 비율 · 억부/조후 용신 · 합화(천간합·삼합·방합·육합)·충.
 *
 *   node test/verify_phase2.mjs          (Node 18.19+ / 20+ 에서 그대로 실행)
 *   실패가 있으면 exit code 1.
 *
 * 외부 라이브러리 없이 이 저장소의 엔진(manseryeok.js)만 쓴다.
 */
import {
  computeSaju, analyzeChart, measureStrength, computeJohu, computeYongsin,
  findCombinations, elementPercentages, elementDistribution, landingPillars,
  JOHU_BY_MONTH, ELEMENTS, STEMS, BRANCHES, STEM_HAP_ELEM,
} from '../manseryeok.js';

let pass = 0;
const failures = [];
function check(name, ok, detail) {
  if (ok) { pass += 1; return; }
  failures.push(`${name}${detail ? ` — ${detail}` : ''}`);
}
const near = (a, b) => Math.abs(a - b) < 1e-9;
const sumObj = (o) => Object.values(o).reduce((a, b) => a + b, 0);

function mkPillar(stem, branch) {
  return {
    stem, branch,
    stemChar: STEMS[stem], branchChar: BRANCHES[branch],
    stemElement: ['목', '목', '화', '화', '토', '토', '금', '금', '수', '수'][stem],
    branchElement: ['수', '토', '목', '목', '토', '화', '화', '토', '금', '금', '토', '수'][branch],
  };
}

/* ------------------------------------------------------------------ */
console.log('[1] 오행 개수·비율(%) — 합은 언제나 100');
{
  const eq = elementPercentages({ 목: 1, 화: 1, 토: 1, 금: 1, 수: 1 });
  check('다섯 오행이 같으면 각 20%', ELEMENTS.every((el) => eq.percents[el] === 20), JSON.stringify(eq.percents));

  const two = elementPercentages({ 목: 1, 화: 1 });
  check('1:1 이면 50/50', two.percents['목'] === 50 && two.percents['화'] === 50, JSON.stringify(two.percents));

  const zero = elementPercentages({ 목: 0, 화: 0, 토: 0, 금: 0, 수: 0 });
  check('개수가 0이어도 오류 없음', zero.total === 0 && zero.percents['목'] === 0);

  let checked = 0; let bad = 0; const badEx = [];
  for (let y = 1920; y <= 2030; y += 3) {
    for (let m = 1; m <= 12; m += 2) {
      for (let d = 4; d <= 26; d += 11) {
        for (const hour of [null, 0, 10, 23]) {
          const r = computeSaju({ year: y, month: m, day: d, hour, minute: 0 });
          const pct = elementPercentages(r.elements);
          const total = sumObj(r.elements);
          const okTotal = total === (hour === null ? 6 : 8);
          const okSum = sumObj(pct.percents) === 100;
          const okInt = ELEMENTS.every((el) => Number.isInteger(pct.percents[el])
            && pct.percents[el] >= 0 && pct.percents[el] <= 100);
          const okList = pct.list.length === 5
            && pct.list.every((x) => x.count === r.elements[x.element] && x.percent === pct.percents[x.element]);
          checked += 1;
          if (!(okTotal && okSum && okInt && okList)) {
            bad += 1;
            if (badEx.length < 4) badEx.push([`${y}-${m}-${d} h${hour}`, r.elements, pct.percents]);
          }
        }
      }
    }
  }
  check(`무작위 표본 ${checked}건 비율 합=100·정수·목록 일치`, bad === 0, JSON.stringify(badEx));
  console.log(`    표본 ${checked}건 · 불일치 ${bad}`);

  const c1 = computeSaju({ year: 1967, month: 3, day: 8, hour: 23, minute: 0 });
  const d1 = elementDistribution(c1);
  check('1967-03-08 23시 오행 개수', JSON.stringify(c1.elements) === JSON.stringify({ 목: 1, 화: 1, 토: 1, 금: 2, 수: 3 }), JSON.stringify(c1.elements));
  check('1967-03-08 23시 비율', JSON.stringify(d1.percents) === JSON.stringify({ 목: 13, 화: 13, 토: 12, 금: 25, 수: 37 }), JSON.stringify(d1.percents));
  check('1967-03-08 23시 비율 합 100', sumObj(d1.percents) === 100);
  const lp = landingPillars({ year: 1967, month: 3, day: 8, hour: 23, minute: 0 });
  check('첫 화면 landingPillars에 같은 비율[pct]', JSON.stringify(lp.pct) === JSON.stringify([13, 13, 12, 25, 37]), JSON.stringify(lp.pct));
  check('landingPillars pctMap 합 100', sumObj(lp.pctMap) === 100);
  check('지장간 보조 분포 합 = 지장간 개수', sumObj(d1.hiddenCounts) === 10, JSON.stringify(d1.hiddenCounts));

  const winter = computeSaju({ year: 1970, month: 12, day: 15, hour: 10, minute: 0 });
  const dw = elementDistribution(winter);
  check('1970-12-15 10시(겨울) 비율 합 100', sumObj(dw.percents) === 100 && dw.percents['토'] === 50, JSON.stringify(dw.percents));
  const summer = computeSaju({ year: 1975, month: 7, day: 10, hour: 14, minute: 0 });
  const ds = elementDistribution(summer);
  check('1975-07-10 14시(여름) 금 0%·비율 합 100', ds.percents['금'] === 0 && sumObj(ds.percents) === 100, JSON.stringify(ds.percents));
  const noTime = computeSaju({ year: 1967, month: 3, day: 8, hour: null, minute: 0 });
  const dnt = elementDistribution(noTime);
  check('시각 모름(6글자) 비율 합 100', sumObj(dnt.percents) === 100 && sumObj(dnt.counts) === 6, JSON.stringify(dnt.percents));
}

/* ------------------------------------------------------------------ */
console.log('[2] 억부(자평진전) 신강·신약·중화');
{
  const cases = [
    [1967, 3, 8, 23], [1970, 12, 15, 10], [1975, 7, 10, 14], [1955, 1, 24, 10],
    [1955, 1, 10, 10], [1955, 1, 3, 10], [1984, 2, 15, 0], [2000, 8, 20, 6],
  ];
  const verdicts = new Set();
  let bad = 0;
  for (const [y, m, d, h] of cases) {
    const r = computeSaju({ year: y, month: m, day: d, hour: h, minute: 0 });
    const s = measureStrength(r);
    const expected = s.supportPct >= 60 ? '신강' : s.supportPct >= 42 ? '중화' : '신약';
    const f = s.factors || {};
    const ok = s.verdict === expected
      && ['deukryeong', 'deukji', 'deukse'].every((k) => f[k] && Number.isFinite(f[k].score)
        && f[k].score >= 0 && f[k].score <= 100 && typeof f[k].label === 'string')
      && typeof s.monthBranch === 'number' && typeof s.summary === 'string' && s.summary.includes(String(s.supportPct));
    if (!ok) bad += 1;
    verdicts.add(s.verdict);
  }
  check(`표본 ${cases.length}건 억부 점수·근거(득령·득지·득세) 완비`, bad === 0);
  check('신강·중화·신약 판정이 표본에 모두 나옴', verdicts.size === 3, [...verdicts].join(','));

  const s1967 = measureStrength(computeSaju({ year: 1967, month: 3, day: 8, hour: 23, minute: 0 }));
  check('1967-03-08 23시 = 중화 49 (실령·득지·득세)',
    s1967.verdict === '중화' && s1967.supportPct === 49
    && s1967.factors.deukryeong.score === 30 && s1967.factors.deukji.score === 81
    && s1967.factors.deukse.score === 50,
    JSON.stringify({ v: s1967.verdict, p: s1967.supportPct, f: s1967.factors }));

  const sWinter = measureStrength(computeSaju({ year: 1970, month: 12, day: 15, hour: 10, minute: 0 }));
  check('1970-12-15 10시 = 중화 52', sWinter.verdict === '중화' && sWinter.supportPct === 52, JSON.stringify({ v: sWinter.verdict, p: sWinter.supportPct }));
  const sSummer = measureStrength(computeSaju({ year: 1975, month: 7, day: 10, hour: 14, minute: 0 }));
  check('1975-07-10 14시 = 중화 59', sSummer.verdict === '중화' && sSummer.supportPct === 59, JSON.stringify({ v: sSummer.verdict, p: sSummer.supportPct }));
}

/* ------------------------------------------------------------------ */
console.log('[3] 조후(궁통보감) — 겨울은 火, 여름은 水');
{
  const winter = [11, 0, 1];   // 亥 子 丑
  const summer = [5, 6, 7];    // 巳 午 未
  check('겨울 세 달(亥子丑) 조후 1순위 = 화', winter.every((b) => JOHU_BY_MONTH[b].primary === '화'));
  check('여름 세 달(巳午未) 조후 1순위 = 수', summer.every((b) => JOHU_BY_MONTH[b].primary === '수'));
  check('열두 달 모두 조후 표가 있다', JOHU_BY_MONTH.length === 12 && JOHU_BY_MONTH.every((x) => x && x.primary && x.secondary && x.climate && x.text));
  check('조후 문구 열두 달 모두 출생 달 표현("태어난") — 현재 시점("때예요") 없음',
    JOHU_BY_MONTH.every((x) => x.text.includes('태어난') && !x.text.includes('때예요')),
    JSON.stringify(JOHU_BY_MONTH.map((x) => x.text.slice(0, 12))));
  check('묘월 조후 문구 = 출생 달(묘월)에 태어난 사주',
    JOHU_BY_MONTH[3].text.startsWith('봄기운이 한창 부푸는 달(묘월)에 태어난 사주예요.'), JOHU_BY_MONTH[3].text);

  const r1970 = computeSaju({ year: 1970, month: 12, day: 15, hour: 10, minute: 0 });
  const a1970 = analyzeChart(r1970, { currentYear: 2026 });
  check('1970-12-15(자월 겨울) 조후 = 화 먼저·토 보조', a1970.yongsin.johu.primary === '화' && a1970.yongsin.johu.secondary === '토');
  check('1970 겨울생 용신 첫 자리에 화', a1970.yongsin.yongsin[0] === '화', JSON.stringify(a1970.yongsin.yongsin));
  check('1970 겨울생 희신에 토 포함(조후 보조)', a1970.yongsin.huisin.includes('토'), JSON.stringify(a1970.yongsin.huisin));
  check('1970 올해(2026 丙午) 힘이 되는 해', a1970.yongsin.yearGuide && a1970.yongsin.yearGuide.tone === 'good' && a1970.yongsin.yearGuide.ganji === '丙午');

  const r1975 = computeSaju({ year: 1975, month: 7, day: 10, hour: 14, minute: 0 });
  const a1975 = analyzeChart(r1975, { currentYear: 2026 });
  check('1975-07-10(미월 여름) 조후 = 수 먼저·목 보조', a1975.yongsin.johu.primary === '수' && a1975.yongsin.johu.secondary === '목');
  check('1975 여름생 용신에 수 포함', a1975.yongsin.yongsin.includes('수'), JSON.stringify(a1975.yongsin.yongsin));
  check('1975 여름생 용신 [수, 금]', JSON.stringify(a1975.yongsin.yongsin) === JSON.stringify(['수', '금']), JSON.stringify(a1975.yongsin.yongsin));
  check('1975 용신·희신·기신 겹침 없음', a1975.yongsin.huisin.every((e) => !a1975.yongsin.yongsin.includes(e)));

  let bad = 0; const badEx = [];
  for (let y = 1950; y <= 2000; y += 5) {
    for (let m = 1; m <= 12; m += 2) {
      const r = computeSaju({ year: y, month: m, day: 15, hour: 10, minute: 0 });
      const a = analyzeChart(r, { currentYear: 2026 });
      const y_ = a.yongsin;
      const valid = y_.yongsin.length >= 1 && y_.yongsin.length <= 2
        && y_.yongsin.every((e) => ELEMENTS.includes(e))
        && y_.gisin.every((e) => ELEMENTS.includes(e) && !y_.yongsin.includes(e))
        && (y_.huisin || []).every((e) => ELEMENTS.includes(e) && !y_.yongsin.includes(e) && !y_.gisin.includes(e))
        && typeof y_.why === 'string' && y_.why.length > 10
        && y_.yearGuide && ['good', 'caution', 'mixed', 'neutral'].includes(y_.yearGuide.tone);
      if (!valid) { bad += 1; if (badEx.length < 4) badEx.push([`${y}-${m}`, y_]); }
    }
  }
  check('표본 전체 용신·희신·기신 유효·서로소·쉬운 설명·올해 안내', bad === 0, JSON.stringify(badEx));

  /* 올해의 결 — 1975 사주는 용신 [수, 금]이라 2020 庚子(금·수)도 힘이 되는 해,
     1986 사주(기신 화·목)는 2026 丙午(화)가 조심할 해로 안내된다 */
  const a1975_2020 = analyzeChart(r1975, { currentYear: 2020 });
  check('1975 사주 2020년(庚子)은 힘이 되는 해로 안내', a1975_2020.yongsin.yearGuide.tone === 'good', JSON.stringify(a1975_2020.yongsin.yearGuide));
  check('1975 사주 2026년(丙午)은 치우치지 않는 해로 안내', a1975.yongsin.yearGuide.tone === 'neutral', JSON.stringify(a1975.yongsin.yearGuide));
  const r1986 = computeSaju({ year: 1986, month: 2, day: 15, hour: 12, minute: 0 });
  const a1986 = analyzeChart(r1986, { currentYear: 2026 });
  check('1986 여름 아닌 신약 사주 — 2026 丙午(화)가 기신이면 조심할 해로 안내',
    a1986.yongsin.gisin.includes('화') && a1986.yongsin.yearGuide.tone === 'caution',
    JSON.stringify(a1986.yongsin.yearGuide));

  /* 예전 모양의 strength(monthBranch 없음)도 computeJohu·computeYongsin이 동작해야 한다.
     신약 금 사주 + 겨울(조후 화=관성 기신)은 억부 [토,금]을 먼저 하고 화는 희신으로 곁들인다. */
  const legacy = {
    dayElement: '금', supportElements: ['토', '금'], drainElements: ['수', '목', '화'],
    counts: { 목: 2, 화: 2, 토: 2, 금: 1, 수: 1 }, supportPct: 38, verdict: '신약',
    season: '겨울', monthElement: '수',
  };
  const legacyJohu = computeJohu(legacy);
  const legacyYong = computeYongsin(legacy, 2026);
  check('monthBranch 없는 예전 strength도 조후=화(겨울)·억부 우선·조후는 희신으로 동작',
    legacyJohu.primary === '화' && legacyYong.yongsin.join('') === '토금'
    && legacyYong.huisin.includes('화') && !legacyYong.gisin.includes('화'),
    JSON.stringify({ y: legacyYong.yongsin, h: legacyYong.huisin, g: legacyYong.gisin }));

  /* 사주가 약한데 조후 기운이 기신이면 억부를 먼저 하고 조후는 희신으로 곁들인다.
     화 일간 신약 사주(억부 용신 목·화, 기신 수·금)가 午월(조후 수)에 태어난 경우 */
  const conflictStrength = {
    dayElement: '화', supportElements: ['목', '화'], drainElements: ['토', '금', '수'],
    counts: { 목: 1, 화: 2, 토: 2, 금: 1, 수: 2 }, supportPct: 35, verdict: '신약',
    season: '여름', monthElement: '화', monthBranch: 6, // 午월 — 조후 수
  };
  const cy = computeYongsin(conflictStrength, 2026);
  check('신약 여름생(조후 수=기신 충돌) — 억부 용신 우선, 조후 수는 희신으로',
    cy.yongsin.join('') === '목화' && !cy.gisin.includes('수') && cy.huisin.includes('수'),
    JSON.stringify({ y: cy.yongsin, g: cy.gisin, h: cy.huisin }));
}

/* ------------------------------------------------------------------ */
console.log('[4] 합화(천간합·삼합·방합)·육합·충 판별');
{
  const rTriad = computeSaju({ year: 1955, month: 1, day: 24, hour: 10, minute: 0 });
  const aTriad = analyzeChart(rTriad, { currentYear: 2026 });
  check('1955-01-24 사주 = 甲午 丁丑 乙酉 辛巳',
    ['year', 'month', 'day', 'time'].map((k) => rTriad.pillars[k].text).join(' ') === '甲午 丁丑 乙酉 辛巳');
  const sh = aTriad.combinations.samhap;
  check('巳酉丑 삼합(금국) 판별', sh.length === 1 && sh[0].text === '巳酉丑 삼합(금국)' && sh[0].element === '금', JSON.stringify(sh));
  check('삼합 자리 표시 = 월·일·시지', sh[0].where === '월·일·시지', sh[0].where);
  check('삼합이 summary·AI payload에 실림', aTriad.combinations.summary.some((x) => x.type === '삼합' && x.text.includes('삼합')));

  const rBang = computeSaju({ year: 1955, month: 1, day: 10, hour: 10, minute: 0 });
  const aBang = analyzeChart(rBang, { currentYear: 2026 });
  const bh = aBang.combinations.banghap;
  check('1955-01-10 사주 = 甲午 丁丑 辛未 癸巳',
    ['year', 'month', 'day', 'time'].map((k) => rBang.pillars[k].text).join(' ') === '甲午 丁丑 辛未 癸巳');
  check('巳午未 방합(화방) 판별', bh.length === 1 && bh[0].text === '巳午未 방합(화방)' && bh[0].element === '화', JSON.stringify(bh));
  check('방합 자리 표시 = 년·일·시지', bh[0].where === '년·일·시지', bh[0].where);
  check('午未 육합·丑未 충 판별',
    aBang.combinations.yukhap.some((x) => x.text === '午未 육합')
    && aBang.combinations.chung.some((x) => x.text === '丑未 충'));

  const rStem = computeSaju({ year: 1955, month: 1, day: 3, hour: 10, minute: 0 });
  const aStem = analyzeChart(rStem, { currentYear: 2026 });
  check('1955-01-03 甲己 천간합 = 토', aStem.combinations.stemHaps.length >= 1
    && aStem.combinations.stemHaps[0].text === '甲己 합(토)' && aStem.combinations.stemHaps[0].element === '토',
    JSON.stringify(aStem.combinations.stemHaps));
  check('1955-01-03 子午 충 판별', aStem.combinations.chung.some((x) => x.text === '子午 충'));

  /* 천간합 다섯 쌍과 화하는 오행 */
  const pairs = [[0, 5, '토'], [1, 6, '금'], [2, 7, '수'], [3, 8, '목'], [4, 9, '화']];
  const expectedElements = ['토', '금', '수', '목', '화'];
  check('STEM_HAP_ELEM 표 = 토·금·수·목·화', JSON.stringify(STEM_HAP_ELEM) === JSON.stringify(expectedElements));
  let stemBad = 0;
  for (const [a, b, el] of pairs) {
    const pil = {
      year: mkPillar(a, 3), month: mkPillar(b, 8),
      day: mkPillar(0, 11), time: mkPillar(6, 6),
    };
    const c = findCombinations(pil);
    const hit = c.stemHaps.find((x) => x.element === el);
    if (!hit) stemBad += 1;
  }
  check('천간합 다섯 쌍(갑기·을경·병신·정임·무계) 모두 올바른 화 오행', stemBad === 0);

  /* 네 삼합·네 방합 전부 */
  const triadSets = [[8, 0, 4, '수'], [11, 3, 7, '목'], [2, 6, 10, '화'], [5, 9, 1, '금']];
  const bangSets = [[2, 3, 4, '목'], [5, 6, 7, '화'], [8, 9, 10, '금'], [11, 0, 1, '수']];
  let tBad = 0; let bBad = 0;
  for (const [m1, m2, m3, el] of triadSets) {
    const c = findCombinations({
      year: mkPillar(0, m1), month: mkPillar(0, m2), day: mkPillar(0, m3), time: mkPillar(0, 3),
    });
    if (!c.samhap.some((x) => x.element === el)) tBad += 1;
  }
  for (const [m1, m2, m3, el] of bangSets) {
    const c = findCombinations({
      year: mkPillar(0, m1), month: mkPillar(0, m2), day: mkPillar(0, m3), time: mkPillar(0, 7),
    });
    if (!c.banghap.some((x) => x.element === el)) bBad += 1;
  }
  check('삼합 네 묶음(신자진수·인오술화·해묘미목·사유축금) 모두 판별', tBad === 0);
  check('방합 네 묶음(인묘진목·사오미화·신유술금·해자축수) 모두 판별', bBad === 0);

  /* 오탐 방지 — 세 글자가 다 모이지 않으면 삼합이 아니다 */
  const partial = findCombinations({
    year: mkPillar(0, 8), month: mkPillar(0, 0), day: mkPillar(0, 0), time: mkPillar(0, 6),
  });
  check('申子子午 — 申子 반합만 있고 삼합 아님', partial.samhap.length === 0 && partial.banhap.some((x) => x.element === '수'), JSON.stringify(partial.samhap));
  const partial2 = findCombinations({
    year: mkPillar(0, 8), month: mkPillar(0, 0), day: mkPillar(0, 6), time: mkPillar(0, 2),
  });
  check('申子午寅 — 申子 반합(수)·寅午 반합(화), 삼합·방합 없음',
    partial2.samhap.length === 0 && partial2.banghap.length === 0 && partial2.banhap.length === 2,
    JSON.stringify(partial2.banhap));

  /* 같은 짝 중복 합치기 — 午卯 波가 여러 번 나와도 한 줄 */
  const r1990 = computeSaju({ year: 1990, month: 3, day: 15, hour: 12, minute: 0 });
  const a1990 = analyzeChart(r1990, { currentYear: 2026 });
  const paTexts = a1990.combinations.summary.filter((x) => x.type === '파').map((x) => x.text);
  check('같은 합·충 항목은 한 줄로 합쳐진다', new Set(paTexts).size === paTexts.length, JSON.stringify(paTexts));

  /* 기존 pairwise relations는 그대로 유지 */
  check('기존 relations에 천간합·육합·충이 그대로 있음',
    aStem.relations.some((r) => r.type === '천간합') && aBang.relations.some((r) => r.type === '육합')
    && aBang.relations.some((r) => r.type === '충'));
}

/* ------------------------------------------------------------------ */
console.log('[5] AI 페이로드용 요약 필드');
{
  const r = computeSaju({ year: 1967, month: 3, day: 8, hour: 23, minute: 0 });
  const a = analyzeChart(r, { currentYear: 2026 });
  const pct = elementPercentages(r.elements).percents;
  check('elementsPct 합 100', sumObj(pct) === 100);
  check('strength에 factors·monthBranch·summary 포함',
    a.strength.factors && typeof a.strength.monthBranch === 'number' && typeof a.strength.summary === 'string');
  check('yongsin에 why·johu·eokbu·yearGuide·huisin 포함',
    typeof a.yongsin.why === 'string' && a.yongsin.why.length > 10
    && a.yongsin.johu && typeof a.yongsin.johu.primary === 'string'
    && a.yongsin.eokbu && Array.isArray(a.yongsin.eokbu.yongsin)
    && a.yongsin.yearGuide && typeof a.yongsin.yearGuide.text === 'string'
    && Array.isArray(a.yongsin.huisin));
  check('combinations.summary에 type·text·where·element·tone',
    a.combinations.summary.length > 0 && a.combinations.summary.every((x) =>
      x.type && x.text && x.where && (x.element === null || typeof x.element === 'string') && x.tone));
  check('1967-03-08 23시 조후·용신·합화 값',
    a.yongsin.johu.primary === '금' && a.yongsin.johu.secondary === '화'
    && JSON.stringify(a.yongsin.yongsin) === JSON.stringify(['목', '화'])
    && JSON.stringify(a.yongsin.huisin) === JSON.stringify(['금'])
    && a.combinations.stemHaps[0].text === '丁壬 합(목)'
    && a.combinations.summary.some((x) => x.text === '未卯 반합(목)'),
    JSON.stringify({ y: a.yongsin.yongsin, h: a.yongsin.huisin, c: a.combinations.summary.map((x) => x.text) }));
}

console.log(failures.length ? `\nFAIL — ${failures.length}건 실패 (통과 ${pass}건)` : `\nPASS — ${pass}건 모두 통과`);
if (failures.length) {
  failures.slice(0, 30).forEach((f) => console.log('  ✗', f));
  process.exit(1);
}
