/* v95 — AI 통합 2027 신년사주(detail: nyint) 프롬프트 시험용 payload 만들기.
 * 화면(index.html nyAiPayloadOf)이 보내는 것과 같은 모양: mode tarot + detail nyint + topicKey newyear + newyear(model.payload).
 * 실행: node test/make_nyint_payload.mjs 1967 3 8 11 male
 */
import { computeSaju, analyzeChart } from '../manseryeok.js';
import { buildNewYear2027Raw } from '../newyear2027-raw.js';

globalThis.window = globalThis;
await import('../newyear2027.js');
const NY = globalThis.window.NY2027;

const [y, m, d, h, g] = process.argv.slice(2).map((v, i) => (i === 4 ? v : Number(v)));
const hour = (typeof h === 'number' && h >= 0) ? h : null;
const gender = (g === 'female') ? 'female' : 'male';
const result = computeSaju({
  year: y, month: m, day: d, hour, minute: 0, calendar: 'solar', isLeapMonth: false, jasiMode: 'josi',
});
const analysis = analyzeChart(result, { gender, currentYear: 2027 });
const raw = buildNewYear2027Raw({ result, analysis });
const model = NY.build(raw);
const payload = {
  mode: 'tarot',
  detail: 'nyint',
  question: '2027년 한 해를 총운·재물운·인연운·일·직장·건강운으로 깊이 풀어 주세요.',
  topicKey: 'newyear',
  topic: 'newyear',
  topicLabel: '2027 정미년 신년운세',
  modeLabel: 'AI 통합 2027 신년사주',
  readingYear: 2027,
  cards: [],
  newyear: model.payload,
};
process.stdout.write(JSON.stringify(payload));
