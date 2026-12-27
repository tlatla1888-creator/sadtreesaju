#!/usr/bin/env node
/* v93 단위 검증 — 한 줄 결론(한 줄 직언) 문장 중간 절단 근본 제거.
 *
 * index.html 안의 순수 함수 구간(V84~v93 한 줄 결론 도우미 · aiVerdictLine · firstSentence)을
 * 그대로 떼어내 실행한다(같은 코드를 시험).
 *
 * v92 에서 살아남은 두 절단 경로 —
 *   (1) 절 경계(쉼표·연결어) 꼬리 추출(v84Boundaries)
 *   (2) 조사·어미·어절 토큰 slicing(v92ClauseCut · V92_ORPHAN_MODS)
 * 이 '나와 지금…' · '있어 눈앞에…' · '가진 신약한…' · '토 50%)과…' 처럼 문장 중간을 잘라
 * 조각으로 시작하던 버그를 v93 에서는 아예 없앴다. 58자를 넘어도 괄호 밖 첫 문장을 통째로 둔다.
 *
 * 실행: node test/v93_verdict_unit.mjs   (verify_v93.py 가 이 출력 JSON 을 서버 결과와 100% 대조한다)
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.join(HERE, '..');
const html = fs.readFileSync(path.join(ROOT, 'index.html'), 'utf8');

function slice(from, to, label) {
  const a = html.indexOf(from);
  if (a < 0) throw new Error('시작 표시를 찾지 못했습니다: ' + label);
  const b = html.indexOf(to, a);
  if (b < 0) throw new Error('끝 표시를 찾지 못했습니다: ' + label);
  return html.slice(a, b);
}

const partCore = slice('  var V84_VERDICT_TARGET = 55, V84_VERDICT_MAX = 58;',
  '  /* v81/v83 — AI 본문의 첫 문장', 'V84 core');
const partIsV83 = slice('  function isV83Body(body){', '  function fillAiBlocks(', 'isV83Body');
const partAiVerdict = slice('  function aiVerdictLine(body){', '  /* v81 — 새 AI 호출 시작', 'aiVerdictLine');
const partFirstSentence = slice('  function firstSentence(text){', '  /* 통합 해석(③)이 쓰는 상태', 'firstSentence');

const src = [
  '"use strict";',
  partCore, partIsV83, partAiVerdict, partFirstSentence,
  'return { compactVerdictLine, aiVerdictLine, aiVerdictRaw, firstSentence, v92FirstSentenceCut, v93ParensBalanced, v84DropDupParens, v93VerdictParts, verdictEvidenceOf };',
].join('\n');
const api = new Function(src)();

const results = [];
let passed = 0, failed = 0;
function check(name, ok, detail) {
  if (ok) { passed++; } else { failed++; results.push({ name, ok: false, detail: String(detail ?? '') }); }
}
function balanced(s) {
  let d = 0;
  for (const ch of String(s || '')) {
    if (ch === '(' || ch === '（' || ch === '[' || ch === '【') d++;
    else if (ch === ')' || ch === '）' || ch === ']' || ch === '】') { d--; if (d < 0) return false; }
  }
  return d === 0;
}
const FINAL = /[.!?…]["'”’」』)）]?\s*$/;
const BAD_START = /^[)）%％,，·.…!?]|^[가-힣A-Za-z0-9]+[%％]?[)）]/;
const ORPHAN_START = /^(?:가진|있는|없는|된|한|만든|뽑힌|나와|있어|떠 있어)\s/;
function badFragment(s) { return BAD_START.test(String(s || '').trim()); }

/* ---- brief §3 의 다섯 문장 + 회귀 표본 ---- */
const A = '완드 2(Two of Wands) 정방향이 나와 지금 계약과 이사 같은 중대한 일을 앞두고 먼 미래의 계획을 세우며 서서히 방향을 정하는 자리예요.';
const B = '완드 2 정방향이 나와 지금 계약과 이사 같은 중대한 일을 앞두고 먼 미래의 계획을 세우며 서서히 방향을 정하는 자리예요.';
const C = '지금 하는 일을 계속할지 이직이나 사업으로 나아갈지는 현재 내 사주가 가진 신약한 기운(금 12%, 토 50%)과 뽑힌 타로 카드의 흐름을 함께 짚어보면 분명해져요.';
const D = '다만 컵 4(Four of Cups) 정방향이 있어 눈앞에 놓인 제안이나 세부 조건에 마음이 무심해지고 권태를 느끼며...';
const E = '완드 4(Four of Wands) 정방향이 나아갈 길로 떠 있어 화관을 쓴 사람들이 기쁘게 모여 있는 그림처럼 튼튼한 건물과 안정된 공간에서 마음 편히 머물 수 있는 결실이 기다리고 있어요.';
const SHORT = '일간 辛에 丁癸 충이 걸려 1월엔 말과 계약이 먼저 흔들려요. (丁癸 충·용신 金)';
const DECIMAL = '지금 하는 일을 계속할지 이직이나 사업으로 나아갈지는 현재 내 사주가 가진 기운(금 12.5%, 토 50.5%)과 뽑힌 카드의 흐름을 함께 보면(올해 12.5% 상승) 분명해져요.';
const PAREN_DOT = '현재 사주 기운(금 12.5%, 토 50.5%)이 신약해서 지금 하는 일을 계속하기보다 새 방향을 잡는 편이 좋아요. 둘째 문장은 근거입니다.';
const LIVE145 = '일간 辛(금)이 신약(30%)하고 재성이 2개 들어온 사주(일간 辛·신약 30%·재성 2개)에서 바보 카드 정방향(바보 정방향·태양 역방향)이 나온 흐름은, 요즘 돈과 재물의 흐름에서 새로운 투자나 지출을 벌리기보다 가진 것을 지키는 쪽이 유리하다는 뜻이에요.';
const WITH_EV = '일간 辛이 신약하고 화·목이 부담을 주어 지금 자리가 답답하게 느껴지는 때예요. (일간 辛·신약 30%·용신 金土)';
const DUP = '일간 辛이 신약하고 재성 2개인 사주(일간 辛·신약 30%·재성 2개)에서 2027년 2월엔 큰 지출을 조심하세요.';
const DUP2 = '일간 辛이 신약(30%)하고 재성 2개인 사주(일간 辛·신약 30%·재성 2개)에서 2027년 2월엔 큰 지출을 조심하세요.';
const TWO_SENT_LONG = '지금 하는 일을 계속할지 이직이나 사업으로 나아갈지는 현재 내 사주가 가진 신약한 기운(금 12%, 토 50%)과 뽑힌 타로 카드의 흐름을 함께 보면 분명해져요. 둘째 문장은 근거입니다. (丁未 세운)';
const V83_BODY_A = A + '\n\n둘째 문단입니다. 카드 그림과 합충을 풀어 씁니다.\n\n한눈에 보기\n시기 · 2027년 1월\n피할 것 · 충동적인 계약\n잡을 것 · 숫자 세 개 확인';
const TWO_SENT_FIRST = TWO_SENT_LONG.slice(0, TWO_SENT_LONG.indexOf('. ') + 1);
const LIVE145_DUP = LIVE145.replace('(일간 辛·신약 30%·재성 2개)', '');
const DUP2_OUT = '일간 辛이 신약(30%)하고 재성 2개인 사주에서 2027년 2월엔 큰 지출을 조심하세요.';
const PAREN_DOT_FIRST = '현재 사주 기운(금 12.5%, 토 50.5%)이 신약해서 지금 하는 일을 계속하기보다 새 방향을 잡는 편이 좋아요.';

/* ---- v93 보완(통합 프리뷰) 표본: 근거 괄호 보존 · 영문 약어 · 미닫힌 괄호 · 금/토 오탐 · 120자 폴백 ---- */
const A_EV = A + ' (丁癸 충·용신 金)';
const EV_SMALL = '일간 辛이 신약해서 지금은 머물러요. (용신 金)';
const ABBR_LONG = '이번 생일은 Mr. Kim과 vs. 비교했을 때 No. 1이고 v1.0 기준 12.27 날짜로 보는 사주가 아주 길게 이어지고 있어요. 둘째 문장입니다.';
const UNCLOSED = '사주에 (금 12%가 부족한데 ' + '아주 긴 문장이 계속 이어지고 '.repeat(15) + '끝이 없어요.';
const UNCLOSED_SENT = '사주에 (금 12%가 부족한데 ' + '아주 긴 문장이 계속 이어지고 '.repeat(15) + '여기서 끝. 둘째 문장입니다.';
const NOPERIOD = '가'.repeat(140);
const FALSEPOS = '지금 하는 일은 토요일과 수요일에도 바쁜데, 사주 기운(금·토·수 기운)이 크게 들어와서 일정을 정리하고 마음을 가다듬는 편이 좋아요.';
const TOKEN_KEEP = '지금 하는 일은 토요일과 수요일에도 바쁘고, 사주 기운(금 12%·토 50%·수 20%)이 크게 들어와서 일정을 아주 길게 정리하고 마음을 가다듬는 편이 좋아요.';
const A_EV_BODY = A_EV + '\n\n둘째 문단입니다. 카드 그림과 합충을 풀어 씁니다.\n\n한눈에 보기\n시기 · 2027년 1월\n피할 것 · 충동적인 계약\n잡을 것 · 숫자 세 개 확인';
const partsAEV = api.v93VerdictParts(A_EV);
const partsWITH = api.v93VerdictParts(WITH_EV);
const partsSmall = api.v93VerdictParts(EV_SMALL);
const outABBR = api.compactVerdictLine(ABBR_LONG);
const outUNCLOSED = api.compactVerdictLine(UNCLOSED);
const outUNCLOSED2 = api.compactVerdictLine(UNCLOSED_SENT);
const outNOPERIOD = api.compactVerdictLine(NOPERIOD);
const outFALSEPOS = api.compactVerdictLine(FALSEPOS);
const outTOKENKEEP = api.compactVerdictLine(TOKEN_KEEP);
const rawAEV = api.aiVerdictRaw(A_EV_BODY);
const aiLineAEV = api.aiVerdictLine(A_EV_BODY);
const evFromRaw = api.verdictEvidenceOf(rawAEV);

const out = {};
for (const [k, v] of Object.entries({ a: A, b: B, c: C, d: D, e: E, short: SHORT, decimal: DECIMAL,
  paren_dot: PAREN_DOT, live145: LIVE145, with_ev: WITH_EV, dup: DUP, dup2: DUP2, two_sent_long: TWO_SENT_LONG })) {
  out[k] = api.compactVerdictLine(v);
}

/* a) 완드 2(Two of Wands) 정방향이 나와 … — '나와 ' 로 시작 금지 · 첫 문장 통째 유지 */
check('a) "나와 " 조각으로 시작하지 않는다(문장 중간 절단 0)', !out.a.startsWith('나와 ') && out.a === A, out.a);
check('a) 첫 번째 완전한 문장을 통째로 유지(82자 · 마침표 끝 · 괄호 짝 · 영문 카드명 괄호 온전)', out.a === A
  && out.a.includes('완드 2(Two of Wands) 정방향이 나와') && FINAL.test(out.a) && balanced(out.a) && out.a.length === 82, [out.a.length, out.a]);

/* b) 영문 괄호가 없는 완드 2 문장 — 역시 '나와 ' 로 시작 금지 */
check('b) "나와 " 조각으로 시작하지 않는다 · 첫 문장 통째 유지(68자)', out.b === B && !out.b.startsWith('나와 ') && FINAL.test(out.b) && out.b.length === 68, [out.b.length, out.b]);

/* c) 신약한 기운(금 12%, 토 50%)과 … — '토 50%)과' / '가진 ' 시작 금지 · 괄호 짝 완전 */
check('c) "토 50%)과"·"가진 " 조각으로 시작하지 않는다', !out.c.startsWith('토 ') && !out.c.startsWith('50%)') && !badFragment(out.c)
  && !out.c.startsWith('가진 ') && !ORPHAN_START.test(out.c), out.c);
check('c) 첫 문장 통째 유지 · 괄호 "(금 12%, 토 50%)" 온전 · 괄호 짝', out.c === C
  && out.c.includes('(금 12%, 토 50%)') && balanced(out.c) && FINAL.test(out.c) && out.c.length === 92, [out.c.length, out.c]);

/* d) 다만 컵 4(Four of Cups) 정방향이 있어 … — '있어 ' 로 시작 금지 */
check('d) "있어 " 조각으로 시작하지 않는다 · 첫 문장 통째 유지', out.d === D && !out.d.startsWith('있어 ')
  && out.d.startsWith('다만 컵 4(Four of Cups) 정방향이 있어') && FINAL.test(out.d) && out.d.length === 68, [out.d.length, out.d]);

/* e) 완드 4(Four of Wands) 정방향이 나아갈 길로 떠 있어 … — '떠 있어 ' / '있어 ' 시작 금지 */
check('e) "떠 있어 "·"있어 " 조각으로 시작하지 않는다', !out.e.startsWith('떠 있어 ') && !out.e.startsWith('있어 ') && !ORPHAN_START.test(out.e), out.e);
check('e) 첫 문장 통째 유지(107자) · 괄호 온전 · 마침표 끝', out.e === E && out.e.includes('(Four of Wands)')
  && out.e.includes('떠 있어 화관을 쓴 사람들이') && FINAL.test(out.e) && out.e.length === 107, [out.e.length, out.e]);

/* ---- 회귀: 58자 이하 불변 · 소수점 · 첫 문장 + 근거 괄호 · 중복 괄호 · 다문장 ---- */
check('58자 이하 문장은 한 글자도 바꾸지 않는다', out.short === SHORT, out.short);
check('소수점(12.5%) 문장: 괄호 안에서 끊지 않고 첫 문장 통째 유지 · 괄호 짝', out.decimal === DECIMAL
  && out.decimal.includes('(금 12.5%, 토 50.5%)') && out.decimal.includes('(올해 12.5% 상승)') && balanced(out.decimal), out.decimal);
check('첫 문장 뒤 둘째 문장이 있으면 괄호 밖 첫 문장만 통째로(90자) 꺼낸다', out.two_sent_long === TWO_SENT_FIRST, [out.two_sent_long, TWO_SENT_FIRST]);
const cut = api.v92FirstSentenceCut(PAREN_DOT);
check('v92FirstSentenceCut: 소수점 12.5% 가 아니라 "좋아요." 뒤에서 첫 문장이 끝난다',
  cut > 0 && PAREN_DOT.slice(0, cut).endsWith('좋아요.'), cut > 0 ? PAREN_DOT.slice(0, cut) : cut);
const FS = api.firstSentence(PAREN_DOT);
check('firstSentence: 괄호 안 소수점에서 끊지 않고 첫 문장 통째 반환(괄호 안 12.5%·50.5% 온전)', FS === PAREN_DOT_FIRST && FINAL.test(FS) && FS.includes('(금 12.5%, 토 50.5%)'), FS);

/* 145자 문장 — 이제 꼬리(54자)를 만들지 않고 첫 문장 전체를 그대로 둔다 */
check('145자 문장 → 문장 중간 절단 0 · 원문 첫 문장 통째 유지(중복 괄호만 정리) · 판단 유지', out.live145 === LIVE145_DUP
  && out.live145.startsWith('일간 辛(금)이 신약(30%)하고 재성이 2개 들어온 사주에서 바보 카드 정방향') && out.live145.includes('가진 것을 지키는 쪽이 유리하다는 뜻이에요.')
  && FINAL.test(out.live145) && balanced(out.live145), [out.live145.length, out.live145]);

/* 근거 괄호가 문장 뒤에 붙은 경우 — 문장은 그대로, 괄호는 58자 안에 함께 들어갈 때만 붙인다 */
const baseEv = WITH_EV.slice(0, WITH_EV.indexOf(' ('));
check('문장 + 뒤 괄호 근거: 문장은 통째 유지(절단 0) · 괄호 짝 유지', out.with_ev === baseEv || out.with_ev === WITH_EV, out.with_ev);
check('문장 + 뒤 괄호 근거: 꼬리로 시작하지 않는다(문장 첫머리 그대로)', out.with_ev.startsWith('일간 辛이 신약하고') && balanced(out.with_ev), out.with_ev);

/* 앞 문장에 이미 있는 말을 되풀이한 괄호만 걷어 낸다(문장은 자르지 않는다 · 카드명·근거 괄호는 그대로) */
check('중복 아닌 괄호는 그대로 둔다: 문장 첫머리 그대로 · 괄호 짝 · 마침표 끝', out.dup === DUP && balanced(out.dup) && FINAL.test(out.dup), out.dup);
check('중복 괄호만 걷어 냄: 문장 첫머리 그대로(56자) · 괄호 짝 · 마침표 끝', out.dup2 === DUP2_OUT
  && out.dup2.startsWith('일간 辛이 신약(30%)하고') && out.dup2.includes('큰 지출을 조심하세요.') && balanced(out.dup2) && FINAL.test(out.dup2), out.dup2);

/* aiVerdictLine(v83 본문) — 첫 문단 첫 문장 경로에서도 문장 중간 절단 0 */
const aiA = api.aiVerdictLine(V83_BODY_A);
check('aiVerdictLine(v83 본문): 첫 문장 통째 유지 · "나와 " 조각 시작 아님 · 완결 문장', aiA === A && FINAL.test(aiA) && balanced(aiA), [aiA.length, aiA]);

/* 꼬리 추출 도우미 자체가 사라졌는지(정적) — index.html 안에 남아 있으면 실패 */
check('제거 확인: index.html 에 v92ClauseCut·v92BadTailStart·V92_ORPHAN_MODS·v84Boundaries·v84ShaveLead 정의가 없다',
  !/function\s+v92ClauseCut\b/.test(html) && !/function\s+v92BadTailStart\b/.test(html)
  && !/var\s+V92_ORPHAN_MODS\b/.test(html) && !/function\s+v84Boundaries\b/.test(html)
  && !/function\s+v84ShaveLead\b/.test(html) && !/slice\(0, 300\)/.test(html), 'residual helper');

/* ---- v93 보완 — 근거 괄호(ev) 보존 · 문장 절단 안전장치 ---- */
check('ev 보존: 82자 첫 문장 + 근거 괄호 → 본문은 82자 문장 그대로, 근거는 보조 줄(丁癸 충·용신 金)로 분리', partsAEV.line === A && partsAEV.ev === '丁癸 충·용신 金', partsAEV);
check('ev 보존: compactVerdictLine 은 본문 한 줄만(근거 괄호를 버리지 않고 verdictEvidenceOf 가 돌려줌)', out.a === A && api.verdictEvidenceOf(A_EV) === '丁癸 충·용신 金', api.verdictEvidenceOf(A_EV));
check('ev 보존: 58자 안에 함께 들어가면 한 줄에 붙이고 보조 줄 없음', partsSmall.line === EV_SMALL && partsSmall.ev === '', partsSmall);
check('ev 보존: WITH_EV(44자 + 근거 21자 = 68자) → 문장 그대로 + 근거 보조 줄', partsWITH.line === WITH_EV.split(' (')[0] && partsWITH.ev === '일간 辛·신약 30%·용신 金土', partsWITH);
check('영문 약어: Mr. · vs. · No. · v1.0 · 12.27 뒤 마침표에서 끊지 않고 첫 문장 통째 유지', outABBR === ABBR_LONG.slice(0, ABBR_LONG.indexOf('. ')) || (outABBR.startsWith('이번 생일은 Mr. Kim과 vs. 비교했을 때 No. 1이고 v1.0 기준 12.27 날짜로 보는 사주가') && outABBR.endsWith('이어지고 있어요.')), outABBR);
check('미닫힌 여는 괄호: 문단 전체(250자+)가 흘러나오지 않고 120자 안팎 안전 상한(문장/쉼표 경계 + …)', outUNCLOSED.length <= 121 && outUNCLOSED.endsWith('…') && outUNCLOSED.startsWith('사주에 (금 12%가 부족한데'), [outUNCLOSED.length, outUNCLOSED.slice(-20)]);
check('미닫힌 괄호라도 뒤 문장 끝(200자 초과)이면 폴백 상한으로 멈춘다', outUNCLOSED2.length <= 121 && outUNCLOSED2.endsWith('…'), [outUNCLOSED2.length, outUNCLOSED2.slice(-20)]);
check('문장 끝이 전혀 없는 140자(cut = -1): 120자 폴백 상한 + …', outNOPERIOD.length === 121 && outNOPERIOD.endsWith('…'), [outNOPERIOD.length, outNOPERIOD.slice(-5)]);
check('"금"·"토"·"수" 오탐 방지: "지금"·"토요일"·"수요일"이 있어도 근거 괄호를 지우지 않는다', outFALSEPOS.includes('(금·토·수 기운)') && outTOKENKEEP.includes('(금 12%·토 50%·수 20%)'), [outFALSEPOS, outTOKENKEEP]);
check('aiVerdictRaw · aiVerdictLine(v83 본문 + 뒤 근거 괄호): 줄은 82자 문장, 근거는 丁癸 충·용신 金', rawAEV.endsWith('(丁癸 충·용신 金)') && aiLineAEV === A && evFromRaw === '丁癸 충·용신 金', [rawAEV.slice(-20), aiLineAEV.length, evFromRaw]);

const payload = {
  ok: failed === 0,
  passed, failed, failures: results,
  cases: {
    a: A, b: B, c: C, d: D, e: E, short: SHORT, decimal: DECIMAL, paren_dot: PAREN_DOT,
    live145: LIVE145, with_ev: WITH_EV, dup: DUP, dup2: DUP2, two_sent_long: TWO_SENT_LONG, v83_body_a: V83_BODY_A,
  },
  js: {
    a: out.a, b: out.b, c: out.c, d: out.d, e: out.e, short: out.short, decimal: out.decimal,
    paren_dot: out.paren_dot, live145: out.live145, with_ev: out.with_ev, dup: out.dup, dup2: out.dup2,
    two_sent_long: out.two_sent_long, ai_a: aiA, first_sentence_paren_dot: FS,
    parts_aev_line: partsAEV.line, parts_aev_ev: partsAEV.ev, parts_with_line: partsWITH.line, parts_with_ev: partsWITH.ev,
    parts_small_line: partsSmall.line, parts_small_ev: partsSmall.ev,
    abbr: outABBR, unclosed: outUNCLOSED, unclosed_sent: outUNCLOSED2, noperiod: outNOPERIOD,
    falsepos: outFALSEPOS, token_keep: outTOKENKEEP, ai_raw_aev: rawAEV, ai_line_aev: aiLineAEV, ev_from_raw: evFromRaw,
  },
  extra_cases: {
    a_ev: A_EV, ev_small: EV_SMALL, abbr_long: ABBR_LONG, unclosed: UNCLOSED, unclosed_sent: UNCLOSED_SENT,
    noperiod: NOPERIOD, falsepos: FALSEPOS, token_keep: TOKEN_KEEP, a_ev_body: A_EV_BODY,
  },
};
console.log(JSON.stringify(payload, null, 2));
process.exit(failed === 0 ? 0 : 1);
