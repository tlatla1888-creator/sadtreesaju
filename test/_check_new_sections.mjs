/* 정통 명리 실전 통변 4가지 + 확장 신살 검증
 * 실행: node --experimental-default-type=module test/_check_new_sections.mjs
 *      (Node 18.19 미만이면 package.json type:module 환경이나 .mjs 사본으로 돌린다)
 *
 * 기준 사례: 1967-03-08 12:00 양력 → 丁未 癸卯 辛未 甲午 (README의 검증값)
 *   - 일주 辛未 → 순중공망 戌·亥, 년주 丁未 → 공망 寅·卯(월지 卯가 비어 있음)
 *   - 卯월(봄) → 목 旺 · 화 相 · 토 死 · 금 囚 · 수 休
 *   - 십성 분포 관성2·인성2·재성2·식상1·비겁0 → 직장형 우세
 */
import {
  computeSaju, analyzeChart, analyzeAgePhases, analyzeJobType,
  analyzeSeasonState, analyzeFamilyPalaces, findExtendedShensha, gongmangOf,
} from '../manseryeok.js';

const STEMS = '甲乙丙丁戊己庚辛壬癸';
const BRANCHES = '子丑寅卯辰巳午未申酉戌亥';
let pass = 0;
const fails = [];

const ok = (cond, label, got) => {
  if (cond) pass += 1;
  else fails.push(`${label}${got === undefined ? '' : ` (got: ${JSON.stringify(got)})`}`);
};
const eq = (a, b, label) => ok(JSON.stringify(a) === JSON.stringify(b), label, a);

/* ---------- 1) 기준 사례 ---------- */
const r = computeSaju({ year: 1967, month: 3, day: 8, hour: 12, minute: 0, calendar: 'solar' });
const a = analyzeChart(r, { gender: 'male', currentYear: 2026 });

eq(['year', 'month', 'day', 'time'].map((k) => r.pillars[k].text), ['丁未', '癸卯', '辛未', '甲午'], '사주팔자');

/* 공망 — 일주 辛未(甲子旬) 戌·亥, 년주 丁未(甲辰旬) 寅·卯 */
eq(gongmangOf(r.pillars.day).map((b) => BRANCHES[b]), ['戌', '亥'], '일주 공망');
eq(gongmangOf(r.pillars.year).map((b) => BRANCHES[b]), ['寅', '卯'], '년주 공망');
const gm = a.shensha.find((s) => s.name === '공망살');
ok(!!gm, '공망살이 신살 목록에 있음');
ok(gm && gm.at.includes('월지'), '년주 공망이 월지(卯)를 비움', gm && gm.at);

/* 근묘화실 */
eq(a.agePhases.phases.map((p) => p.name), ['어린 시절', '청년기', '중년기', '말년기'], '근묘화실 네 시절');
eq(a.agePhases.phases.map((p) => p.pillarText), ['丁未', '癸卯', '辛未', '甲午'], '근묘화실 글자');
eq(a.agePhases.phases[0].branchTenGod, '편인', '년지 未의 십성');
eq(a.agePhases.phases[1].branchTenGod, '편재', '월지 卯의 십성');
ok(a.agePhases.phases.every((p) => p.plain && p.plain.length > 8), '기둥마다 일상어 해설이 있음');

/* 직업 적성 패턴 */
eq(a.tenGodCounts, { 비겁: 1, 식상: 1, 재성: 2, 관성: 2, 인성: 2 }, '십성 분포');
eq(a.jobType.patterns[0].key, 'job', '직장형이 첫째');
eq(a.jobType.patterns.map((p) => p.name), ['직장형', '사업형', '전문가형'], '세 형의 순서');
ok(a.jobType.patterns.reduce((s, p) => s + p.share, 0) === 100, '세 형의 몫 합이 100%', a.jobType.patterns.map((p) => p.share));
ok(a.jobType.primary.reasons.length >= 2, '직장형 근거가 둘 이상');

/* 왕상휴수 — 卯월 봄 */
eq(a.seasonState.seasonElement, '목', '계절 오행');
eq(a.seasonState.items.map((i) => `${i.element}${i.state}`), ['목왕', '화상', '토사', '금수', '수휴'], '왕상휴수 배치');
eq(a.seasonState.weak.map((i) => i.element), ['금'], '갇힌 기운은 금');

/* 육친궁 */
eq(a.familyPalaces.palaces.map((p) => p.name), ['집안 자리', '부모 자리', '배우자 자리', '자녀 자리'], '육친궁 네 자리');
eq(a.familyPalaces.palaces.map((p) => p.tenGod), ['편인', '편재', '편인', '편관'], '육친궁 십성');
ok(a.familyPalaces.palaces[0].relations.length > 0, '육친궁에 합충 관계가 실림');

/* 12신살 — 년지 未(亥卯未) 기준: 未=화개, 卯=장성, 午=육해, 未=화개(년·일) */
const names = a.shensha.map((s) => s.name);
ok(names.includes('육해살'), '12신살 육해살(시지 午)');
ok(names.includes('화개살') && names.includes('장성살'), '12신살 화개·장성');
eq(names.filter((n) => n === '화개살').length, 1, '같은 신살은 한 줄로 합쳐짐');

/* ---------- 2) 원진·귀문 — 1970-05-14 08:00 (戌·巳 짝) ---------- */
const r2 = computeSaju({ year: 1970, month: 5, day: 14, hour: 8, minute: 0, calendar: 'solar' });
const ext2 = findExtendedShensha(r2);
ok(ext2.some((s) => s.name === '원진살'), '원진살(巳戌)');
ok(ext2.some((s) => s.name === '귀문관살'), '귀문관살(巳戌)');

/* ---------- 3) 시각 모름 — 시주가 비어도 계산이 끝까지 간다 ---------- */
const r3 = computeSaju({ year: 1955, month: 12, day: 25, hour: null, minute: 0, calendar: 'solar' });
const a3 = analyzeChart(r3, { gender: 'female', currentYear: 2026 });
ok(a3.agePhases.phases[3].empty === true, '시주 없으면 열매가 비어 있음');
ok(a3.familyPalaces.palaces[3].empty === true, '시주 없으면 자녀 자리가 비어 있음');
ok(a3.agePhases.note.includes('시각을 몰라'), '시각 모름 안내 문구');
ok(a3.jobType.patterns.length === 3, '시각 없어도 세 형 계산');

/* ---------- 4) 열두 달·아무 날짜나 돌려도 예외 없이 계산 ---------- */
let stress = 0;
for (let y = 1940; y <= 2010; y += 7) {
  for (let m = 1; m <= 12; m += 3) {
    const rr = computeSaju({ year: y, month: m, day: 15, hour: (m * 2) % 24, minute: 0, calendar: 'solar' });
    const aa = analyzeChart(rr, { gender: m % 2 ? 'male' : 'female', currentYear: 2026 });
    if (aa.seasonState.items.length !== 5 || aa.agePhases.phases.length !== 4) {
      fails.push(`스트레스 ${y}-${m}`);
    }
    if (aa.jobType.patterns.reduce((s, p) => s + p.share, 0) !== 100) {
      fails.push(`몫 합 100 아님 ${y}-${m}: ${aa.jobType.patterns.map((p) => p.share)}`);
    }
    stress += 1;
  }
}
ok(stress === 44, `스트레스 케이스 ${stress}건 통과`);

console.log(`통과 ${pass} · 실패 ${fails.length}`);
fails.forEach((f) => console.log('  ✗', f));
process.exit(fails.length ? 1 : 0);
