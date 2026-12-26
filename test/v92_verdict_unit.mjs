#!/usr/bin/env node
/* v92 단위 검증 — 한 줄 결론 추출·다듬기(프론트 index.html 의 compactVerdictLine · aiVerdictLine · firstSentence 도우미).
 *
 * index.html 안의 IIFE 안에 있는 순수 함수 구간을 그대로 떼어내 실행한다(같은 코드를 시험).
 *  - '(금 12%, 토 50%)' 괄호 안 쉼표에서 꼬리가 끊겨 '토 50%)과 …' 로 시작하던 버그
 *  - '12.5%' 같은 소수점, 괄호 안 마침표에서 첫 문장이 끊기는 문제
 *  - %) · )과 · comma · 닫는 괄호로 시작하는 조각 금지 · 괄호 짝 유지 · 완결 문장(마침표 끝)
 *  - 58자 이하 문장은 한 글자도 바꾸지 않는다
 *
 * 실행: node test/v92_verdict_unit.mjs   (verify_v92.py 가 이 출력 JSON 을 서버 결과와도 대조한다)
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
  'return { compactVerdictLine, aiVerdictLine, firstSentence, v92FirstSentenceCut, v84Boundaries };',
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
    if (ch === '(' || ch === '（') d++;
    else if (ch === ')' || ch === '）') { d--; if (d < 0) return false; }
  }
  return d === 0;
}
const FINAL = /[.!?…]["'”’」』)）]?\s*$/;
const BAD_START = /^[)）%％,，·.…!?]|^[가-힣A-Za-z0-9]+[%％]?[)）]/;
// 받침 없는 '토' 뒤에 ')과' — 조각 시작의 대표 예
function badFragment(s) { return BAD_START.test(String(s || '').trim()); }

const SCREENSHOT = '지금 하는 일을 계속할지 이직이나 사업으로 나아갈지는 현재 내 사주가 가진 신약한 기운(금 12%, 토 50%)과 뽑힌 타로 카드의 흐름을 함께 짚어보면 분명해져요.';
const DECIMAL = '지금 하는 일을 계속할지 이직이나 사업으로 나아갈지는 현재 내 사주가 가진 기운(금 12.5%, 토 50.5%)과 뽑힌 카드의 흐름을 함께 보면(올해 12.5% 상승) 분명해져요.';
const LIVE145 = '일간 辛(금)이 신약(30%)하고 재성이 2개 들어온 사주(일간 辛·신약 30%·재성 2개)에서 바보 카드 정방향(바보 정방향·태양 역방향)이 나온 흐름은, 요즘 돈과 재물의 흐름에서 새로운 투자나 지출을 벌리기보다 가진 것을 지키는 쪽이 유리하다는 뜻이에요.';
const SHORT_PAREN = '오늘은 재물운(토 60%, 금 20%)이 들어오는 날이지만 결정은 천천히 하세요.';
const SHORT_SENT = '일간 辛에 丁癸 충이 걸려 1월엔 말과 계약이 먼저 흔들려요. (丁癸 충·용신 金)';
const PAREN_DOT_BODY = '현재 사주 기운(금 12.5%, 토 50.5%)이 신약해서 지금 하는 일을 계속하기보다 새 방향을 잡는 편이 좋아요. 둘째 문장은 근거입니다.';
const V83_BODY = SCREENSHOT + '\n\n둘째 문단입니다.\n\n한눈에 보기\n시기 · 1월\n피할 것 · 계약\n잡을 것 · 확인';
const V83_BODY_DECIMAL = '현재 사주 기운(금 12.5%, 토 50.5%)이 신약해서 지금 하는 일을 계속하기보다 새 방향을 잡는 편이 좋아요.\n\n둘째 문단입니다.\n\n한눈에 보기\n시기 · 1월\n피할 것 · 계약\n잡을 것 · 확인';

const C = api.compactVerdictLine(SCREENSHOT);
check('screenshot 문장: 조각 시작 아님(토 50%)과 … / %) / )과 금지)', !badFragment(C) && !C.startsWith('토 ') && !C.startsWith('50%)'), C);
check('screenshot 문장: 괄호 짝 유지', balanced(C), C);
check('screenshot 문장: 완결 문장(마침표 끝)', FINAL.test(C) && !C.includes('…'), C);
check('screenshot 문장: 원문 어절을 그대로 이어 붙인 부분', SCREENSHOT.includes(C), C);
check('screenshot 문장: 58자 안팎', C.length <= 58, [C.length, C]);
// v92 — 수식어 조각('가진 ')으로 시작하지 않고 깨끗한 명사구('신약한 기운…')부터
const ORPHAN_START = /^(?:가진|있는|없는|된|한|만든|뽑힌)\s/;
check('screenshot 문장: 수식어 조각 "가진 "으로 시작하지 않는다 — 명사구로 시작', !C.startsWith('가진 ') && !ORPHAN_START.test(C)
  && C === '신약한 기운(금 12%, 토 50%)과 뽑힌 타로 카드의 흐름을 함께 짚어보면 분명해져요.', C);

// v92 — 수식어(관형사형)가 주어를 잃고 꼬리 맨 앞에 홀로 남는 7가지 — 모두 명사구부터 시작해야 한다
const ORPHAN_NP = '신약한 기운(금 12%, 토 50%)과 뽑힌 타로 카드 세 장의 흐름을 함께 짚어보면 분명해져요.';
const ORPHAN_PRE = '지금 이 일을 계속할지 이직이나 사업으로 나아갈지는 ';
const ORPHAN_CASES = [
  { w: '가진', s: ORPHAN_PRE + '현재 내 사주가 가진 ' + ORPHAN_NP },
  { w: '있는', s: ORPHAN_PRE + '현재 내 사주에 있는 ' + ORPHAN_NP },
  { w: '없는', s: ORPHAN_PRE + '현재 내 사주에 없는 ' + ORPHAN_NP },
  { w: '된', s: ORPHAN_PRE + '현재 내 사주가 힘으로 된 ' + ORPHAN_NP },
  { w: '한', s: ORPHAN_PRE + '현재 내 사주가 크게 한 ' + ORPHAN_NP },
  { w: '만든', s: ORPHAN_PRE + '현재 내가 만든 ' + ORPHAN_NP },
  { w: '뽑힌', s: ORPHAN_PRE + '현재 내 사주에 뽑힌 ' + ORPHAN_NP },
];
const ORPHAN_OUT = {};
for (const { w, s } of ORPHAN_CASES) {
  const r = api.compactVerdictLine(s);
  ORPHAN_OUT[w] = r;
  check(`수식어 조각("${w} ")으로 시작하지 않음 — 명사구부터 시작 · 완결 문장`, !r.startsWith(w + ' ') && !ORPHAN_START.test(r)
    && r === ORPHAN_NP && FINAL.test(r) && balanced(r), r);
}

const D = api.compactVerdictLine(DECIMAL);
check('소수점(12.5%) 케이스: 괄호 안 소수점에서 끊지 않음 · 괄호 짝 유지 · 조각 시작 아님', balanced(D) && !badFragment(D) && !/(^|\s)5%\)/.test(D) && FINAL.test(D), D);
check('소수점 케이스: 58자 이하 또는 완결 문장 유지', D.length <= 58 || FINAL.test(D), [D.length, D]);

const L = api.compactVerdictLine(LIVE145);
check('145자 문장 → 30~55자 완결 문장 · 판단 유지', L.length >= 30 && L.length <= 55 && FINAL.test(L) && L.includes('가진 것을 지키는 쪽') && LIVE145.includes(L), [L.length, L]);

check('58자 이하 문장은 그대로(괄호 포함)', api.compactVerdictLine(SHORT_SENT) === SHORT_SENT, api.compactVerdictLine(SHORT_SENT));
check('58자 이하 괄호 퍼센트 문장 그대로', api.compactVerdictLine(SHORT_PAREN) === SHORT_PAREN, api.compactVerdictLine(SHORT_PAREN));

const cut = api.v92FirstSentenceCut(PAREN_DOT_BODY);
check('첫 문장 자르기: 괄호 안 12.5% 가 아니라 "좋아요." 뒤에서 끝난다', cut > 0 && PAREN_DOT_BODY.slice(0, cut).endsWith('좋아요.'), cut > 0 ? PAREN_DOT_BODY.slice(0, cut) : cut);
const FS = api.firstSentence(PAREN_DOT_BODY);
check('firstSentence: 괄호 안 소수점에서 끊지 않고 완결 문장 반환(52자 이하)', FS === '지금 하는 일을 계속하기보다 새 방향을 잡는 편이 좋아요.' && FINAL.test(FS) && !FS.includes('5%'), FS);

const AV = api.aiVerdictLine(V83_BODY);
check('aiVerdictLine(v83 본문): 조각 시작 아님 · 괄호 짝 · 완결 문장', !badFragment(AV) && balanced(AV) && FINAL.test(AV) && SCREENSHOT.includes(AV), AV);
check('aiVerdictLine: 수식어 조각 "가진 "으로 시작하지 않는다', !AV.startsWith('가진 ') && !ORPHAN_START.test(AV) && AV === C, AV);
const AVD = api.aiVerdictLine(V83_BODY_DECIMAL);
check('aiVerdictLine: 소수점 괄호 문장을 완결 문장으로 꺼낸다(괄호 안 12.5% 에서 끊지 않음)', AVD === '지금 하는 일을 계속하기보다 새 방향을 잡는 편이 좋아요.' && !AVD.includes('5%') && FINAL.test(AVD), AVD);

const out = {
  ok: failed === 0,
  passed, failed, failures: results,
  cases: {
    screenshot: SCREENSHOT, decimal: DECIMAL, live145: LIVE145, short_paren: SHORT_PAREN,
    short_sent: SHORT_SENT, paren_dot_body: PAREN_DOT_BODY, orphan_np: ORPHAN_NP, orphan_pre: ORPHAN_PRE,
  },
  js: {
    screenshot: C, decimal: D, live145: L, short_paren: api.compactVerdictLine(SHORT_PAREN),
    short_sent: api.compactVerdictLine(SHORT_SENT), ai_screenshot: AV, ai_decimal: AVD,
    first_sentence_paren_dot: api.firstSentence(PAREN_DOT_BODY), orphan: ORPHAN_OUT,
  },
};
console.log(JSON.stringify(out, null, 2));
process.exit(failed === 0 ? 0 : 1);
