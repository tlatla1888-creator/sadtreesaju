/* contents.js — 사주 화면에 쓰는 해설 문장
 * 계산 결과(manseryeok.js)만으로 만들 수 있는 기본 해설과,
 * AI 키가 없는 미리보기 상태에서 보여 줄 '샘플 풀이'를 담고 있습니다.
 */

export const STEM_PROFILES = [
  {
    title: '갑목(甲木) · 곧게 자라는 큰 나무',
    subtitle: '하늘을 향해 뻗는 기상',
    text: '갑목은 숲속의 큰 나무와 같습니다. 위로 곧게 자라며 아래로는 뿌리를 깊이 내리지요. '
      + '옳다고 믿는 일에는 물러서지 않고 앞장서는 힘이 있고, 사람들이 자연스레 기대어 쉬어 갈 만큼 든든한 자리를 만들어 냅니다. '
      + '다만 답답하게 막히는 것을 견디기 어려워하고, 때로는 자기 길만 고집스레 밀어붙이는 면이 있습니다. '
      + '한 번 세운 뜻을 오래 지고 가는 사람이기에, 그 뜻을 어디에 쓸지가 이 사주의 복이 됩니다.',
  },
  {
    title: '을목(乙木) · 바람에 흔들리며 더 강해지는 덩굴',
    subtitle: '부드러움으로 이어 가는 힘',
    text: '을목은 바위를 감아 오르는 덩굴과 같습니다. 세게 부딪히기보다 상황에 맞춰 몸을 눕히고, '
      + '어떤 자리에서도 살아남는 유연함이 있습니다. 사람과 사람 사이를 이어 주는 감각이 좋아 '
      + '주변에 늘 도움을 주고받는 인연이 따릅니다. 남의 눈치를 오래 보는 편이라 속으로 참는 일이 많으니, '
      + '가끔은 자기 마음을 먼저 살펴 주는 시간이 필요합니다.',
  },
  {
    title: '병화(丙火) · 세상을 환하게 비추는 태양',
    subtitle: '숨기지 않는 열정과 표현',
    text: '병화는 하늘 높이 뜬 해와 같습니다. 기쁨도 서운함도 얼굴에 그대로 드러나고, '
      + '어디를 가든 사람들이 그 밝은 기운에 모여듭니다. 말과 행동이 시원시원해 믿음직하다는 말을 자주 듣지만, '
      + '속을 깊이 감추지는 못해 서운한 일을 오래 곱씹는 일은 드뭅니다. '
      + '그 열기가 어디로 향하는지가 이 사주를 빛나게 하는 열쇠입니다.',
  },
  {
    title: '정화(丁火) · 어둠 속을 밝히는 등불',
    subtitle: '조용하고 깊은 정성',
    text: '정화는 어두운 방을 밝히는 등불이나 별빛과 같습니다. 크게 떠들지 않아도 곁에 있는 사람을 '
      + '따뜻하게 데우는 힘이 있고, 맡은 일을 끝까지 정성껏 해내는 손길이 있습니다. '
      + '마음이 섬세해서 남의 작은 서운함까지 알아차리지만, 그만큼 자기 안의 상처도 조용히 오래 안고 갑니다. '
      + '자기를 알아봐 주는 사람 곁에서 가장 큰 힘을 냅니다.',
  },
  {
    title: '무토(戊土) · 만물을 품는 큰 산',
    subtitle: '흔들리지 않는 신뢰',
    text: '무토는 우뚝 선 큰 산과 같습니다. 쉽게 흥분하지 않고 묵묵히 제자리를 지키며, '
      + '가족과 동료가 기대어 쉬어 갈 중심이 되어 줍니다. 한 번 맺은 약속은 오래 지키고, '
      + '말보다 행동으로 신뢰를 쌓는 사람입니다. 다만 속마음을 잘 드러내지 않아 답답하다는 소리를 듣기도 하니, '
      + '가끔은 마음을 말로 꺼내 놓는 연습이 관계를 부드럽게 합니다.',
  },
  {
    title: '기토(己土) · 씨앗을 키우는 기름진 밭',
    subtitle: '알뜰하고 포근한 살림의 힘',
    text: '기토는 곡식을 키워 내는 밭과 같습니다. 화려하게 드러나지 않지만 사람과 일을 실하게 키워 내는 재주가 있습니다. '
      + '돈과 살림을 야무지게 챙기고, 주변 사람을 위해 조용히 뒤에서 애쓰는 자리가 잘 어울립니다. '
      + '남의 부탁을 잘 거절하지 못해 혼자 짐을 지는 일이 많으니, '
      + '내 몫을 지키는 것도 애정의 한 가지임을 기억해 주시면 좋아요.',
  },
  {
    title: '경금(庚金) · 단단하게 벼려진 바위와 쇠',
    subtitle: '막힘을 뚫는 결단',
    text: '경금은 벼려지지 않은 무쇠나 바위와 같습니다. 옳고 그름이 분명하고, 결심하면 곧바로 행동으로 옮기는 '
      + '힘이 있습니다. 어려운 자리에서 오히려 기개가 살아나 주변을 이끄는 장면이 많습니다. '
      + '다만 직선적인 말투가 상대에게는 날카롭게 닿을 수 있으니, 결론 앞에 마음을 한 겹 얹어 두면 '
      + '훨씬 큰 신뢰를 얻습니다.',
  },
  {
    title: '신금(辛金) · 잘 다듬어진 보석과 예리한 칼',
    subtitle: '섬세한 안목과 곧은 자존심',
    text: '신금은 정성껏 갈고 다듬은 보석이나 잘 벼린 칼과 같습니다. 겉으로는 담담해 보여도 안으로는 '
      + '무엇이 옳고 아름다운지 또렷하게 보는 눈이 있고, 흐트러진 것을 바로 세우는 결단이 있습니다. '
      + '손끝이 야무지고 맡은 일의 마무리가 깔끔해 믿고 맡길 수 있는 사람이라는 말을 듣습니다. '
      + '다만 자존심이 있어 서운함을 표현하기보다 참아 두는 편이니, '
      + '가까운 사람에게 마음을 먼저 꺼내 놓으면 관계가 한결 편안해집니다.',
  },
  {
    title: '임수(壬水) · 흐르며 모든 것을 품는 큰물',
    subtitle: '큰 그릇과 흐름을 읽는 지혜',
    text: '임수는 큰 바다와 긴 강물과 같습니다. 작은 일에 얽매이지 않고 크게 보고 넓게 품는 그릇이 있어, '
      + '사람을 모으고 자리를 만들어 내는 재주가 있습니다. 흐름을 읽는 감각이 좋아 때를 기다릴 줄도 알지요. '
      + '다만 마음이 넓은 만큼 이리저리 흘러가다 자기 것을 놓치기 쉬우니, '
      + '한두 가지에 뜻을 모아 두는 것이 이 사주의 복을 지킵니다.',
  },
  {
    title: '계수(癸水) · 스며들어 만물을 적시는 이슬비',
    subtitle: '조용한 직관과 끈기',
    text: '계수는 이슬비와 졸졸 흐르는 시냇물과 같습니다. 목소리는 작아도 사람의 마음을 읽는 직관이 밝고, '
      + '한 번 마음먹으면 조용히 오래 이어 가는 끈기가 있습니다. 겉으로 드러나지 않는 자리에서 '
      + '실제로 일을 완성하는 사람이 많습니다. 생각이 많아 밤에 잠을 설치기 쉬우니, '
      + '머리로 도는 생각을 종이에 적어 내려놓는 습관이 마음의 물길을 맑게 해 줍니다.',
  },
];

export const ELEMENT_PROFILES = {
  목: { name: '목(木)', keyword: '성장 · 시작 · 인정', color: 'mok' },
  화: { name: '화(火)', keyword: '열정 · 표현 · 관계', color: 'hwa' },
  토: { name: '토(土)', keyword: '안정 · 신뢰 · 중재', color: 'to' },
  금: { name: '금(金)', keyword: '결단 · 질서 · 정리', color: 'geum' },
  수: { name: '수(水)', keyword: '지혜 · 유연 · 흐름', color: 'su' },
};

const ELEMENT_EFFECT = {
  목: '새로운 일을 열고 사람을 길러 내는 기운',
  화: '마음을 드러내고 사람 사이에 온기를 만드는 기운',
  토: '중심을 잡고 신뢰를 쌓아 자리를 지키는 기운',
  금: '맺고 끊고 흐트러진 것을 정리하는 기운',
  수: '흐름을 읽고 유연하게 빠져나가는 지혜의 기운',
};

const ELEMENT_ORDER = ['목', '화', '토', '금', '수'];

/** 오행 분포를 쉬운 말로 요약.
 *  v91 — 겉(여덟 글자)에서 적어 보이는 기운과, 지장간(숨은 천간)까지 펴서 정말 비어 있거나
 *  가장 얇은 기운을 갈라 쓴다. 예) 겉 목1·화1·토4·금1·수1 / 지장간 목4·화3·토3·금1·수0
 *  → 목·화는 속에 숨은 기운, 금은 얇은 기운, 수는 아예 비어 있는 기운.
 *  @param {object} counts 여덟 글자 오행 개수
 *  @param {object} [dist] elementDistribution(result) 결과 — hiddenCounts(지장간 분포)를 쓴다 */
export function describeElements(counts, dist) {
  const entries = ELEMENT_ORDER.filter((el) => el in counts).map((el) => [el, counts[el]]);
  const total = entries.reduce((s, [, v]) => s + v, 0) || 1;
  const max = Math.max(...entries.map(([, v]) => v));
  const min = Math.min(...entries.map(([, v]) => v));
  const strong = entries.filter(([, v]) => v === max).map(([k]) => k);
  const weak = entries.filter(([, v]) => v === min).map(([k]) => k);

  const strongText = strong.map((k) => `${ELEMENT_PROFILES[k].name}`).join('·');
  const weakText = weak.map((k) => `${ELEMENT_PROFILES[k].name}`).join('·');
  const label = (el) => ELEMENT_PROFILES[el].name;
  /* 받침이 있는 '목·금'만 은/이, 나머지 '화·토·수'는 는/가 */
  const josaEl = (el, withB, noB) => ((el === '목' || el === '금') ? withB : noB);
  const hidden = dist && dist.hiddenCounts ? dist.hiddenCounts : null;

  let body = `여덟 글자 가운데 ${strongText}의 기운이 가장 넉넉합니다. `
    + `그래서 ${ELEMENT_EFFECT[strong[0]]}이 삶의 바탕에 깔려 있습니다. `;

  if (weak.length && weak[0] !== strong[0]) {
    if (counts[weak[0]] === 0) {
      const emptyBoth = hidden ? weak.every((el) => (hidden[el] || 0) === 0) : false;
      body += `${weakText}의 기운은 ${emptyBoth ? '여덟 글자에도, 지장간에도' : '여덟 글자에'} 아예 없습니다. `
        + '타고난 기운이 비어 있다는 뜻이 아니라, 그 부분을 스스로 채워 가며 살아가는 사주라는 뜻입니다. ';
    } else {
      body += `겉으로 드러난 여덟 글자에서는 ${weakText}의 기운이 ${min}개씩으로 적어 보입니다. `;
    }
  }

  /* v91 — 지장간(숨은 천간)까지 펴서 '겉에 적은 기운'과 '정말 비어 있거나 가장 얇은 기운'을 가른다. */
  if (hidden) {
    const rich = [];   /* 겉엔 적어 보이지만 숨은 천간에 2개 이상 숨은 기운 */
    const thin = [];   /* 겉도 적고 숨은 천간에도 1개뿐인 기운 */
    const zeroG = [];  /* 겉엔 있는데 숨은 천간엔 0개인 기운 */
    ELEMENT_ORDER.forEach((el) => {
      if (!(el in counts)) return;
      const c = counts[el] || 0;
      const h = hidden[el] || 0;
      if (c <= min && h >= 2) rich.push(el);
      else if (c <= min && h === 1) thin.push(el);
      else if (h === 0 && c > 0) zeroG.push(el);
    });
    if (rich.length) {
      const detail = rich.map((el) => `${label(el)} ${hidden[el]}개`).join('·');
      body += `지장간(숨은 천간)까지 펴 보면 ${detail}가 숨어 있어, 겉의 ${min}개보다 속이 든든한 기운입니다. `;
    }
    if (thin.length) {
      const thinPos = thin.filter((el) => counts[el] > 0);
      const thinZero = thin.filter((el) => counts[el] === 0);
      if (thinPos.length) {
        const names = thinPos.map(label).join('·');
        body += `${names}${josaEl(thinPos[thinPos.length - 1], '은', '는')} 숨은 천간에도 1개뿐이라 가장 얇은 기운입니다. `;
      }
      if (thinZero.length) {
        const names = thinZero.map(label).join('·');
        body += `${names}${josaEl(thinZero[thinZero.length - 1], '은', '는')} 겉에는 없고 숨은 천간에 1개만 있어 가장 얇은 기운입니다. `;
      }
    }
    if (zeroG.length) {
      const names = zeroG.map(label).join('·');
      body += `${names}${josaEl(zeroG[zeroG.length - 1], '은', '는')} 겉으로는 ${counts[zeroG[0]]}개 있지만 숨은 천간에는 0개라 기댈 뿌리가 얇은 기운입니다. `;
    }
  }

  if (total === 8) body += '여덟 글자가 모두 채워진 사주예요.';
  else body += '태어난 시각을 몰라 시주(時柱) 두 글자가 비어 있어, 여섯 글자로 본 분포입니다.';

  return body;
}

const SAMPLE = {
  lifetime: ({ stem, counts }) => {
    const main = STEM_PROFILES[stem];
    const strongEl = strongest(counts);
    return `${main.title.split(' · ')[1]}의 기운을 타고나셨습니다. `
      + `한평생을 놓고 보면 ${ELEMENT_EFFECT[strongEl]}이 삶의 저울추 역할을 합니다. `
      + '젊은 시절에는 남의 기대에 부응하느라 애쓰셨겠지만, 마흔을 넘기면서부터는 자기 기준이 또렷해지고 '
      + '그 기준으로 사람을 가려내는 지혜가 생깁니다. '
      + '60대에 들어서는 오히려 베풀수록 더 채워지는 흐름이니, 가진 것을 나누는 자리를 하나쯤 만들어 두시면 좋습니다. '
      + '크게 치솟는 운보다는 한 걸음씩 쌓여 가는 운이기에, 서두르지 않는 편이 결국 빠릅니다.';
  },
  wealthHealth: ({ stem, counts }) => {
    const strongEl = strongest(counts);
    const money = {
      목: '새로운 일을 벌여 소득을 만드는 재물운',
      화: '사람과 이름을 통해 재물이 따라오는 운',
      토: '부동산과 살림처럼 자리를 잡는 재물운',
      금: '정리하고 결단할 때 재물이 모이는 운',
      수: '흐름을 타고 들어오는 재물운',
    }[strongEl];
    return `재물은 ${money}입니다. 한 번에 크게 들어오기보다 쌓여 가는 쪽이라, `
      + '믿을 만한 곳에 꾸준히 두는 방식이 선생님께는 잘 맞습니다. '
      + '다만 사람을 믿고 돈을 맡기는 일만은 서두르지 않으셔도 괜찮아요. '
      + '건강은 생활 리듬과 잠, 그리고 쉼을 살피시면 좋습니다. '
      + '마음에 담아 둔 걱정이 먼저 몸을 무겁게 하는 사주이니, 저녁 산책처럼 가볍게 걷는 시간을 하루에 한 번쯤 가지시면 '
      + '마음이 한결 가벼워집니다.';
  },
};

/* ===================================================================== */
/* 심화 해석 문장 — 계산된 명리 근거를 그대로 문장으로 옮긴다               */
/* ===================================================================== */

export const ELEM_DIRECTION = { 목: '동쪽', 화: '남쪽', 토: '집 안·중앙', 금: '서쪽', 수: '북쪽' };
export const ELEM_COLOR = { 목: '푸른색·초록', 화: '붉은색·주황', 토: '노란색·갈색', 금: '흰색·은색', 수: '검정·짙은 남색' };
const PLACE = { 목: '동쪽 창가', 화: '남쪽 창가', 토: '집 안 마당이나 베란다', 금: '서쪽 창가', 수: '북쪽 창가' };

const TEN_LABEL = {
  비견: '비견', 겁재: '겁재', 식신: '식신', 상관: '상관',
  편재: '편재', 정재: '정재', 편관: '편관', 정관: '정관',
  편인: '편인', 정인: '정인',
};

const GOD_SUMMARY = {
  비겁: '내 힘으로 밀고 나가는 힘',
  식상: '내 재주를 밖으로 내보내는 힘',
  재성: '돈과 결과를 거두는 힘',
  관성: '책임과 이름을 지는 힘',
  인성: '배우고 도움받는 힘',
};

function maxElements(counts) {
  const max = Math.max(...Object.values(counts));
  return Object.entries(counts).filter(([, v]) => v === max).map(([k]) => k);
}
function minElements(counts) {
  const min = Math.min(...Object.values(counts));
  return Object.entries(counts).filter(([, v]) => v === min).map(([k]) => k);
}
function strongest(counts) {
  let best = '목';
  let max = -1;
  Object.entries(counts).forEach(([k, v]) => {
    if (v > max) { max = v; best = k; }
  });
  return best;
}
const elemText = (list) => list.map((e) => `${e}(${ELEMENT_PROFILES[e].name.split('(')[1].replace(')', '')})`).join('·');
const elemKo = (e) => e;

function godCountText(tg) {
  return Object.entries(tg)
    .filter(([, v]) => v > 0)
    .map(([k, v]) => `${k} ${v}`)
    .join(' · ');
}

/** 용신에 맞는 방위와 색 — 화면과 AI가 같은 값을 쓰도록 한 곳에서 만든다 */
export function yongsinPlaces(yongsin) {
  const list = yongsin && yongsin.yongsin ? yongsin.yongsin : [];
  return {
    direction: list.map((e) => ELEM_DIRECTION[e]).join(', '),
    color: list.map((e) => ELEM_COLOR[e]).join(', '),
  };
}

/* ---------------- 재물운 ---------------- */

export function buildWealthFacts({ result, analysis, seun, daewun }) {
  const counts = result.elements;
  const tg = analysis.tenGodCounts;
  const strength = analysis.strength;
  const facts = [];

  const jaeDaSinYak = strength.verdict === '신약' && tg.재성 >= 3;

  const earning = () => {
    if (jaeDaSinYak) {
      return `재성 ${tg.재성}개·관성 ${tg.관성}개로 돈과 책임이 눈앞에 많은데 일간이 신약(${strength.supportPct}%)한 '재다신약' 구조입니다. `
        + '혼자 다 벌고 혼자 다 지려 들면 몸이 먼저 상합니다. 남의 손을 빌리는 일 — 소개·중개·영업·관리, 여러 사람을 묶어 돌리는 방식이 이 사주에 맞습니다.';
    }
    if (tg.재성 === 0) {
      return `재성이 하나도 없는 구조입니다. 돈을 좇기보다 맡은 자리에서 실력을 쌓을 때 값이 붙는 사주라, `
        + `한 우물을 오래 파는 쪽이 맞습니다. 버는 것보다 지키는 훈련(고정 지출 정리·자동 저축)이 먼저입니다.`;
    }
    if (tg.식상 === 0) {
      return `재성 ${tg.재성}개로 돈을 보는 눈은 있으나, 재주를 밖으로 내보내는 식상이 없어 번 것을 상품으로 바꾸는 통로가 좁습니다. `
        + '배운 것과 경험을 말·글·기술로 꺼내 놓는 연습(강의·기록·상담·콘텐츠)이 돈의 길을 열어 줍니다.';
    }
    return `재성 ${tg.재성}개로 돈을 보는 눈이 ${tg.재성 >= 2 ? '밝은' : '담백한'} 편이고, 식상 ${tg.식상}개가 버는 통로입니다. `
      + '손으로 만든 것(기술·말·콘텐츠)을 상품으로 바꾸는 쪽이 돈이 붙습니다.';
  };

  facts.push({ label: '버는 방식', value: earning() });

  facts.push({
    label: '지키는 힘',
    value: tg.비겁 <= 1
      ? `비겁 ${tg.비겁}개 — 번 돈을 붙잡아 두는 힘이 얇습니다. 통장을 나누고(생활비·세금·비상금), 들어오는 즉시 떼어 놓는 자동이체가 이 사주에는 약보다 낫습니다.`
      : `비겁 ${tg.비겁}개 — 지키는 힘은 있으나 그만큼 새는 곳도 있습니다. 동업·보증·지인 대여에 나가는 돈을 먼저 막으시는 게 좋아요.`,
  });

  facts.push({
    label: '새는 곳',
    value: tg.관성 >= 2
      ? `관성 ${tg.관성}개 — 세금·보증·대출 이자처럼 '의무로 나가는 돈'이 많습니다. 보증과 동업은 이 사주에 특히 맞지 않습니다. 돈이 나가는 길을 줄이는 것만으로 재물운이 달라집니다.`
      : `관성 ${tg.관성}개 — 큰 의무는 적은 대신, 사람을 믿고 맡기는 쪽에서 새기 쉽습니다.`,
  });

  facts.push({
    label: '돈이 모이는 자리',
    value: `나를 살려 주는 균형 기운(용신)은 ${analysis.yongsin.yongsin.map((e) => `${e}(${ELEMENT_PROFILES[e].keyword.split(' · ')[0]})`).join('·')}이에요. `
      + `내 사주에서 부족한 틈을 메워 주고 숨통을 틔워 주는 고마운 기운이지요. 방위는 ${analysis.yongsin.yongsin.map((e) => ELEM_DIRECTION[e]).join('·')}, 색은 ${analysis.yongsin.yongsin.map((e) => ELEM_COLOR[e]).join('·')} `
      + '쪽이 편합니다. 큰 지출·계약은 이 방위와 색을 곁에 두고 정하시면 마음이 덜 흔들립니다.',
  });

  if (daewun && daewun.current) {
    const d = daewun.current;
    facts.push({
      label: '지금 대운',
      value: `${d.pillar.text} 대운(만 ${d.ageFrom}~${d.ageTo}세) — ${d.stemTenGod}·${d.branchTenGod}. `
        + daewunNote(d.stemTenGod, d.branchTenGod, '대운'),
    });
  }

  if (seun) {
    facts.push({
      label: '2027년 세운',
      value: `${seun.pillar.text}(${seun.stemTenGod}·${seun.branchTenGod}) — `
        + seunNote(seun),
    });
  }

  return facts;
}

function daewunNote(stem, branch, kind) {
  const notes = [];
  const stemNote = {
    편관: '책임과 압박이 실리는 때라 일이 많아지고 몸이 먼저 지치기 쉬워요',
    정관: '이름과 질서가 잡히는 때라 공적인 일·자격·직함에 좋습니다',
    편재: '큰돈이 오가는 때라 벌이는 재주가 살아납니다',
    정재: '성실히 모으는 때라 살림이 단단해집니다',
    식신: '베풀고 즐기는 때라 사람과 음식, 콘텐츠로 풀립니다',
    상관: '재주와 말이 앞서는 때라 홍보·영업에 강합니다',
    정인: '배움과 도움을 받는 때라 공부·자격·문서에 좋습니다',
    편인: '혼자 깊어지는 때라 생각이 많아지고 마음이 안으로 가라앉아요',
    비견: '내 힘으로 버티는 때라 독립·자립에 좋습니다',
    겁재: '경쟁과 지출이 붙는 때라 보증·동업을 피해야 합니다',
  }[stem];
  const branchNote = {
    편관: '지지에도 편관이 깔려 긴장이 오래가기 쉬워요',
    정관: '지지가 정관이라 조직·제도 안에서 안정됩니다',
    편재: '지지가 편재라 돈의 흐름이 빨라집니다',
    정재: '지지가 정재라 모으는 힘이 붙습니다',
    식신: '지지가 식신이라 먹고 나누는 복이 있습니다',
    상관: '지지가 상관이라 말과 재주가 밖으로 터집니다',
    정인: '지지가 정인이라 배움과 문서의 복이 있습니다',
    편인: '지지가 편인이라 혼자 있는 시간이 필요합니다',
    비견: '지지가 비견이라 내 자리를 지키는 힘이 붙습니다',
    겁재: '지지가 겁재라 경쟁과 지출이 따라붙습니다',
  }[branch];
  if (stemNote) notes.push(stemNote);
  if (branchNote) notes.push(branchNote);
  return `${notes.join('. ')}.`;
}

function seunNote(seun) {
  const parts = [];
  parts.push(`${seun.stemTenGod}이 하늘에 걸리고 ${seun.branchTenGod}이 땅에 깔린 해입니다`);
  const rel = seun.relations.filter((r) => r.type !== '반합' || true);
  if (rel.length) {
    parts.push(rel.map((r) => `${r.text}`).join(', ') + '이 함께 걸립니다');
  }
  if (seun.grade === '상') parts.push('흐름이 순한 해라 미뤄 둔 일을 꺼내기에 좋습니다');
  else if (seun.grade === '주의') parts.push('흐름이 거친 해라 새로 벌이기보다 지키는 쪽이 이깁니다');
  else parts.push('무난한 해라 하던 일을 두 배로 키우는 데 맞습니다');
  return `${parts.join('. ')}.`;
}

/* ---------------- 건강운 (v90 — 병·증상 단정 대신 오행 컨디션·생활 리듬) ---------------- */

const BODY = {
  목: {
    tone: '성장·시작의 기운',
    over: '새 일을 벌이고 뻗어 나가느라 기운을 앞서 쓰기 쉬워요. 눈과 목, 어깨를 자주 쉬게 해 주세요.',
    under: '의욕이 앞서다 지치기 쉬워요. 아침에 잠깐 걷고, 한 번에 하나씩 천천히 해 보세요.',
  },
  화: {
    tone: '열정·표현의 기운',
    over: '기운이 밖으로 타오르는 쪽이라 바쁘거나 흥분하면 쉽게 과열돼요. 저녁엔 화면을 일찍 끄고 수면 리듬을 챙겨 주세요.',
    under: '기운이 잘 안 올라와 무기력해지기 쉬워요. 햇볕을 쐬고 좋아하는 사람과 이야기를 나눠 보세요.',
  },
  토: {
    tone: '안정·중심의 기운',
    over: '생각과 일이 가운데에 쌓여 무겁게 가라앉기 쉬워요. 틈틈이 일어나 몸을 풀고, 걱정은 글로 꺼내 두세요.',
    under: '중심이 흔들려 쉽게 지치고 매사에 확신이 안 서기 쉬워요. 식사와 잠자는 시간을 일정하게 두세요.',
  },
  금: {
    tone: '결단·정리의 기운',
    over: '긴장이 오래가면 몸이 굳고 숨이 얕아지기 쉬워요. 환기하고 어깨와 가슴을 펴 주세요.',
    under: '결정을 미루고 망설이기 쉬워요. 작은 일부터 하나씩 정리해 결을 잡아 보세요.',
  },
  수: {
    tone: '지혜·휴식의 기운',
    over: '생각이 많아지고 밤에 잠자리에 누워도 머리가 도는 쪽이에요. 밤엔 생각을 종이에 내려놓고 잠자리에 들어 보세요.',
    under: '기운이 차게 가라앉아 몸이 굳고 의욕이 줄기 쉬워요. 물을 자주 마시고 몸을 따뜻하게 해 주세요.',
  },
};

export function buildHealthFacts({ result, analysis }) {
  const counts = result.elements;
  const dayEl = result.pillars.day.stemElement;
  const total = Object.values(counts).reduce((a, b) => a + b, 0) || 1;
  const facts = [];
  const strong = Object.entries(counts).filter(([, v]) => v >= 3).map(([k]) => k);
  const thin = Object.entries(counts).filter(([, v]) => v <= 1).map(([k]) => k);
  const ctrl = { 목: '토', 화: '금', 토: '수', 금: '목', 수: '화' };

  facts.push({
    label: '타고난 컨디션의 결',
    value: `일간이 ${result.dayMaster}(${dayEl}) — 기운의 바탕은 ${BODY[dayEl].tone}이에요. `
      + `${SEASON_TEXT[analysis.strength.season]}에 태어나 ${dayEl} 기운을 받았으니, ${weakSeasonNote(dayEl, analysis.strength.season)} `
      + '이 풀이는 병을 진단하지 않고, 오행의 기운을 생활 리듬으로만 풀어 드려요.',
  });

  if (strong.length) {
    facts.push({
      label: '넘치는 기운',
      value: `${strong.map((e) => `${e} ${counts[e]}개`).join('·')}(전체 ${total}글자) — ${strong.map((e) => BODY[e].tone).join(' · ')}이 유난히 넘치는 때예요. `
        + `${strong.map((e) => BODY[e].over).join(' ')} `
        + '넘치는 기운은 걷기·말하기·만들기처럼 밖으로 써 내는 일로 덜어 주세요.',
    });
  } else {
    facts.push({
      label: '오행의 균형',
      value: `한 기운이 치우치지 않고 ${Object.entries(counts).map(([k, v]) => `${k} ${v}`).join('·')}로 고르게 퍼져 있습니다. `
        + '어느 한쪽이 크게 치우치기보다 컨디션이 고르게 오르내리는 편이라, 지칠 때는 쉬는 시간을 먼저 확보해 주세요.',
    });
  }

  if (thin.length) {
    facts.push({
      label: '얇은 기운',
      value: `${thin.map((e) => `${e} ${counts[e]}개`).join('·')}로 가장 얇습니다 — ${thin.map((e) => BODY[e].tone).join(' · ')}이 조금 얇아요. `
        + `${thin.map((e) => BODY[e].under).join(' ')} `
        + '기운이 없는 것이 아니라 스스로 채워 가며 사는 자리이니, 아래 생활 리듬으로 천천히 돌봐 주세요.',
    });
  }

  /* 얇은 오행을 누르고 있는 기운 */
  const pressed = thin
    .map((e) => ({ target: e, presser: Object.keys(ctrl).find((k) => ctrl[k] === e) }))
    .filter((x) => x.presser && counts[x.presser] >= 2);
  if (pressed.length) {
    const list = [...new Set(pressed.map((x) => `${x.presser} 기운 ${counts[x.presser]}개가 ${x.target} 기운 ${counts[x.target]}개를 누름`))];
    facts.push({
      label: '기운이 눌리는 자리',
      value: `${list.join(', ')}. `
        + `${[...new Set(pressed.map((x) => BODY[x.target].tone))].join('·')} 쪽이 먼저 지치기 쉬워요. `
        + '잠과 식사, 휴식 리듬을 먼저 챙기고, 불편함이 이어지면 의료진·전문가와 상담해 보세요.',
    });
  }

  facts.push({
    label: '생활 리듬',
    value: thin.length
      ? thin.map((e) => `${ELEMENT_PROFILES[e].name} 기운이 얇을 때는 ${CARE[e]} ${PLACE[e]}에서 바람을 쐬며 가볍게 쉬어 가 보세요.`).join(' ')
      : '오행이 고르게 채워져 한쪽으로 크게 쏠린 기운은 적어요. 다만 넘치는 기운을 쓰지 않고 쌓아 두면 부담이 될 수 있으니, 몸을 움직이는 시간을 꾸준히 두시면 좋아요.',
  });

  facts.push({ label: '계절 주의', value: SEASON_CARE[analysis.strength.season] });

  /* 왕상휴수 — 태어난 달의 계절 속에서 다섯 기운이 어느 세기인지 */
  const seasonState = analysis.seasonState;
  if (seasonState) {
    const weakInSeason = seasonState.items.filter((i) => i.tone === 'weak' || i.tone === 'blocked');
    const strongInSeason = seasonState.items.filter((i) => i.tone === 'excess');
    const parts = [];
    if (strongInSeason.length) {
      parts.push(`${strongInSeason.map((i) => i.element).join('·')}은 계절을 만나 힘이 넘치는 때(旺)라 ${strongInSeason.map((i) => BODY[i.element].tone).join('·')}이 한쪽으로 쏠리기 쉬워요`);
    }
    if (weakInSeason.length) {
      parts.push(`${weakInSeason.map((i) => `${i.element}(${i.state})`).join('·')}은 계절에 눌리거나 갇힌 기운이라 ${weakInSeason.map((i) => BODY[i.element].tone).join('·')}이 먼저 지치기 쉬워요`);
    }
    facts.push({
      label: '계절 속 기운의 세기(왕상휴수)',
      value: `${seasonState.seasonName}에 태어나 ${seasonState.items.map((i) => `${i.element} ${i.state}`).join(' · ')}의 상태에 있습니다. `
        + (parts.length ? `${parts.join('. ')}. ` : '한 기운이 크게 넘치거나 눌리지 않아 계절의 흔들림을 무난히 넘기는 편입니다. ')
        + '넘치는 기운은 밖으로 풀어 주고(땀 흘리기·말하기·만들기), 약한 기운은 충분한 휴식과 수분, 일정한 생활 리듬으로 채워 주세요.',
    });
  }

  facts.push({
    label: '꼭 기억해 주세요',
    value: '오행으로 본 기운은 병을 진단하는 의학적 소견이 아니에요. 충분한 휴식과 수분을 챙기고, 불편한 곳이 이어지면 병원·전문가와 상담해 주세요.',
  });

  return facts;
}

/* ---------------- 근묘화실 · 직업 적성 · 왕상휴수 · 육친궁 ---------------- */

const POS_KO = { year: '년주', month: '월주', day: '일주', time: '시주' };

/** 근묘화실 — 어린 시절부터 말년까지 네 기둥을 직접 유추한다 (v90) */
export function buildAgePhaseFacts({ agePhases }) {
  const facts = [];
  if (!agePhases) return facts;
  agePhases.phases.forEach((p) => {
    if (p.empty) {
      facts.push({
        label: `${p.name} · ${p.period} · ${POS_KO[p.key]}${p.theme ? ` · ${p.theme}` : ''}`,
        value: `${p.ages} — ${p.plain}`,
      });
      return;
    }
    facts.push({
      label: `${p.name} · ${p.period} · ${POS_KO[p.key]}${p.theme ? ` · ${p.theme}` : ''}`,
      value: `${p.ages} — ${p.pillarText}(${p.stemTenGod}·${p.branchTenGod}). ${p.plain}${p.rel ? ` ${p.rel}` : ''}`,
    });
  });
  return facts;
}

/** 직업 적성 패턴 — 직장형·사업형·전문가형의 무게와 어울리는 일의 방향 */
export function buildJobTypeFacts({ jobType }) {
  const facts = [];
  if (!jobType) return facts;
  const p = jobType.primary;
  const s = jobType.secondary;
  facts.push({
    label: '일의 그릇',
    value: `${jobType.patterns.map((x) => `${x.name} ${x.share}%`).join(' · ')} — ${p.summary}입니다.`,
  });
  if (p.reasons.length) {
    facts.push({
      label: `${p.name}으로 힘이 실리는 까닭`,
      value: `${p.reasons.map((r) => `${r}.`).join(' ')}`,
    });
  }
  facts.push({
    label: '어울리는 일의 방향',
    value: `${p.jobs}${jobType.mixed ? ` / ${s.jobs}` : ''} 쪽이 결에 맞습니다. 지금 하는 일이 다르더라도, 일하는 방식을 이 결로 바꾸면 훨씬 덜 지칩니다.`,
  });
  if (jobType.mixed) {
    facts.push({
      label: '겸하는 형',
      value: `${s.name}(${s.share}%)도 거의 같은 무게입니다. ${s.summary}이라, ${p.name}의 틀 안에서 ${s.name}의 일을 맡는 자리가 가장 잘 맞습니다.`,
    });
  }
  facts.push({ label: '일에서 조심할 자리', value: p.watch });
  return facts;
}

const SEASON_STATE_LINE = {
  왕: '넘치는 때라 밖으로 풀어 줘야 기운이 쌓이지 않습니다',
  상: '도움을 받아 오르는 때라 새로 배우고 시작하기에 좋습니다',
  휴: '일을 마치고 쉬어 가는 때라 쉬는 것이 곧 채우는 일입니다',
  수: '갈혀 힘을 못 쓰는 때라 억지로 꺼내기보다 때를 기다리는 쪽이 낫습니다',
  사: '기운이 가장 약한 때라 생활 습관과 주변 사람으로 채워 주시면 좋습니다',
};

/** 왕상휴수 — 계절 속 다섯 기운의 세기와 오행 컨디션·생활 리듬 (v90) */
export function buildSeasonFacts({ seasonState }) {
  const facts = [];
  if (!seasonState) return facts;
  facts.push({
    label: '태어난 달의 계절',
    value: `${seasonState.monthBranchChar}(${seasonState.monthBranchKo})월 — ${seasonState.seasonName}에 태어나 ${seasonState.seasonElement} 기운이 계절의 주인이 되는 때입니다.`,
  });
  facts.push({
    label: '다섯 기운의 세기',
    value: seasonState.items.map((i) => `${i.element} ${i.state}(${i.hanja}·${i.plain}) ${i.count}개`).join(' · ')
      + ' — 같은 기운이 계절을 만나면 넘치고(旺), 계절이 낳아 주면 오르고(相), 일을 마치면 쉬고(休), 계절을 누르면 갇히고(囚), 계절에 눌리면 약해집니다(死).',
  });
  if (seasonState.excess.length) {
    facts.push({
      label: '넘치는 기운',
      value: `${seasonState.excess.map((i) => `${i.element} ${i.state} ${i.count}개`).join('·')} — ${seasonState.excess.map((i) => `${BODY[i.element].tone}이 한쪽으로 쏠리기 쉬워요. ${BODY[i.element].over}`).join(' ')} `
        + '이 기운을 밖으로 써 내는 일(땀 흘리기·말하기·만들기)로 풀어 주세요.',
    });
  }
  if (seasonState.weak.length) {
    facts.push({
      label: '기운이 약한 곳',
      value: `${seasonState.weak.map((i) => `${i.element} ${i.state} ${i.count}개`).join('·')} — ${seasonState.weak.map((i) => `${BODY[i.element].tone}이 먼저 지치기 쉬워요. ${BODY[i.element].under}`).join(' ')} `
        + seasonState.weak.map((i) => `${ELEMENT_PROFILES[i.element].name} 기운은 ${PLACE[i.element]}에서 가볍게 산책하며 쉬어 가 보세요. ${CARE[i.element]}`).join(' '),
    });
  }
  if (!seasonState.excess.length && !seasonState.weak.length) {
    facts.push({
      label: '오행의 균형',
      value: '크게 넘치거나 눌린 기운이 없어 계절의 흔들림을 무난히 넘기는 편입니다. 다만 계절의 주인인 기운이 힘을 쓰는 때라, 그 기운을 밖으로 써 내는 일을 꾸준히 두시면 좋아요.',
    });
  }
  const tone = seasonState.items.map((i) => `${i.element} — ${SEASON_STATE_LINE[i.state]}`).join(' / ');
  facts.push({ label: '생활 리듬', value: tone });
  return facts;
}

/** 육친궁 — 집안·부모·배우자·자녀가 앉은 자리 */
export function buildFamilyPalaceFacts({ familyPalaces }) {
  const facts = [];
  if (!familyPalaces) return facts;
  familyPalaces.palaces.forEach((p) => {
    if (p.empty) {
      facts.push({
        label: `${p.name}(${p.hanja})`,
        value: `태어난 시각을 몰라 비어 있습니다. ${p.members}의 자리는 시주를 넣으면 채워집니다.`,
      });
      return;
    }
    const rel = p.relations.length
      ? p.relations.map((r) => `${r.text}(${r.type})`).join('·')
      : '이웃 자리와 합도 총도 없이 담백함';
    facts.push({
      label: `${p.name}(${p.hanja}) · ${p.members}`,
      value: `${p.char}(${p.ko}·${p.animal}띠)에 ${p.tenGod}(${p.group}) — ${p.plain}. ${rel}.`,
    });
  });
  if (familyPalaces.note) facts.push({ label: '육친궁을 읽는 법', value: familyPalaces.note });
  return facts;
}

function weakSeasonNote(dayEl, season) {
  const notes = {
    봄: `${dayEl} 기운이 아직 여물기 전의 계절이라 초봄의 들뜬 기운에 먼저 흔들리기 쉬워요.`,
    여름: `${dayEl} 기운이 더위에 눌려 지치기 쉬워요. 수분과 휴식을 먼저 챙기면 좋아요.`,
    가을: `${dayEl} 기운이 제 철을 만나 힘을 쓰지만 건조함에는 약해지기 쉬워요.`,
    겨울: `${dayEl} 기운이 찬 기운에 굳기 쉬워요. 몸을 따뜻이 하는 것이 먼저예요.`,
  };
  return notes[season];
}

const SEASON_TEXT = { 봄: '봄', 여름: '여름', 가을: '가을', 겨울: '겨울' };
const CARE = {
  목: '눈을 자주 쉬게 하고, 아침에 가볍게 걸어 주세요.',
  화: '저녁엔 화면을 일찍 끄고, 잠들기 전 조명을 낮춰 수면 리듬을 챙겨 주세요.',
  토: '식사 시간을 일정하게 두고, 틈틈이 일어나 몸을 풀어 주세요.',
  금: '환기와 물 마시기, 가슴을 펴는 스트레칭을 곁들여 주세요.',
  수: '물을 자주 마시고 몸을 따뜻하게 하며, 잠들기 전 생각을 종이에 내려놓아 보세요.',
};
const SEASON_CARE = {
  봄: '봄에 태어난 사주는 환절기(3~4월)에 컨디션이 먼저 흔들리기 쉬워요. 잠과 식사 리듬을 일정하게 두고, 황사·미세먼지 심한 날은 실내 활동으로 바꿔 주세요.',
  여름: '여름에 태어난 사주는 더위에 기운이 쉽게 소진될 수 있어요. 한낮 야외 일을 피하고 물을 나눠 마시며, 시원한 곳에서 짧게라도 쉬어 주세요.',
  가을: '가을에 태어난 사주는 건조함에 기운이 메마르기 쉬워요. 물 마시기와 가습·보습을 챙기고, 목이 불편하면 전문가와 상담해 보세요.',
  겨울: '겨울에 태어난 사주는 찬 기운에 몸이 굳기 쉬워요. 몸을 따뜻하게 하고 아침에 천천히 몸을 풀어 주세요. 불편한 곳이 이어지면 전문가와 상담해 주세요.',
};

/* ---------------- 연애·배우자운 ---------------- */

/** 받침에 따라 조사를 고른다 (편재+가 / 편인+이) */
function josa(word, withBatchim, withoutBatchim) {
  const last = String(word || '').trim().slice(-1);
  const code = last.charCodeAt(0);
  if (code < 0xac00 || code > 0xd7a3) return withBatchim;
  return (code - 0xac00) % 28 === 0 ? withoutBatchim : withBatchim;
}

const STAR_PLACE_NOTE = {
  년간: '어린 시절이나 먼 곳에서 맺는 인연',
  년지: '어린 시절이나 먼 곳에서 맺는 인연',
  월간: '사회생활·모임에서 만나는 인연',
  월지: '사회생활·모임에서 만나는 인연',
  일간: '가까이에서 곁을 지키는 인연',
  일지: '가까이에서 곁을 지키는 인연',
  시간: '늦게 맺거나 아랫사람으로 만나는 인연',
  시지: '늦게 맺거나 아랫사람으로 만나는 인연',
};

export function buildLoveFacts({ result, analysis, love }) {
  const facts = [];
  const p = love.palace;

  facts.push({
    label: '배우자 자리',
    value: `일지 ${p.char}(${p.ko}·${p.animal}띠)에 ${p.tenGod}${josa(p.tenGod, '이', '가')} 앉아 있습니다. ${p.note}`,
  });

  if (love.palaceRelations.length) {
    const lines = love.palaceRelations.map((r) => `${r.where} ${r.other}(${r.otherAnimal}띠)와 ${r.type} — ${r.note}`);
    facts.push({ label: '배우자 자리의 합과 충', value: lines.join(' / ') + '.' });
  } else {
    facts.push({
      label: '배우자 자리의 합과 충',
      value: '일지가 다른 글자와 합도 충도 없이 담백하게 놓여 있습니다. 관계에 큰 파도가 적은 대신, 마음을 먼저 꺼내는 쪽이 되어야 정이 깊어집니다.',
    });
  }

  const stars = love.stars;
  const starLabel = `인연의 별 · ${love.spouseLabel}(${love.spouseGodsText})`;
  if (!stars.length) {
    facts.push({
      label: starLabel,
      value: `배우자성 ${love.spouseLabel}(${love.spouseGodsText})이 여덟 글자에 드러나 있지 않습니다. 인연이 저절로 굴러오기보다 소개·모임처럼 자리를 만들어 만나는 쪽이 맞고, 한 번 맺으면 오래 가는 편입니다.`,
    });
  } else {
    const words = stars.map((s) => `${s.where} ${s.char}(${s.god})`).join('·');
    const places = [...new Set(stars.map((s) => STAR_PLACE_NOTE[s.where] || ''))].filter(Boolean);
    let body = `배우자성 ${love.spouseLabel}(${love.spouseGodsText})이 ${stars.length}개 — ${words}에 자리합니다. `;
    body += `${places.join(', ')}이 됩니다. `;
    if (love.inPalace) body += '배우자 자리 곁에 인연의 별이 있어, 곧 가까운 자리에서 인연이 붙습니다. ';
    if (stars.length >= 3) body += '다만 인연의 별이 여럿이라 선택에 흔들리기 쉬우니, 한 사람을 정하는 것이 먼저입니다. ';
    facts.push({ label: starLabel, value: body.trim() });
  }

  const missingCharm = ['도화살', '홍염살'].filter((n) => !love.charm.some((c) => c.name === n));
  facts.push({
    label: '사람을 끄는 기운',
    value: love.charm.length
      ? love.charm.map((s) => `${s.name}(${s.at}): ${s.text}`).join(' / ')
        + (missingCharm.length
          ? ` (${missingCharm.join('·')}은 걸리지 않아 사람을 끄는 힘이 드러나기보다 은은하게 배는 편입니다.)`
          : '')
      : '도화·홍염·천을귀인 같은 인연의 별이 걸리지 않았습니다. 첫인상보다 오래 곁에 두는 정으로 사람을 얻는 사주입니다.',
  });

  if (love.daewun) {
    const d = love.daewun;
    facts.push({
      label: '지금 대운의 인연',
      value: `${d.pillar} 대운(${d.ages}, ${d.years}, ${d.gods}) — `
        + (d.hasSpouseStar
          ? `배우자성(${love.spouseGroup})이 함께 들어와 인연이 붙는 10년입니다. 마음이 가는 사람이 있으면 관계를 앞으로 진전시키기 좋습니다.`
          : '배우자성은 들어 있지 않아, 정은 일과 생활 속에서 쌓이는 쪽입니다. 소개·모임 자리를 스스로 만들어야 인연이 붙습니다.'),
    });
  }

  if (love.years.length) {
    facts.push({
      label: `${love.years[0].year}~${love.years[love.years.length - 1].year}년 인연 흐름`,
      value: love.years.map((y) => `${y.year}년 ${y.pillar} — ${y.note}`).join(' '),
    });
  }

  /* 육친궁 — 부모 자리와 자녀 자리에서 본 가족의 결 */
  const family = analysis.familyPalaces;
  if (family && family.palaces) {
    const byKey = Object.fromEntries(family.palaces.map((pl) => [pl.key, pl]));
    const parent = byKey.month;
    const child = byKey.time;
    const lines = [];
    if (parent && !parent.empty) {
      lines.push(`부모 자리(월지)에 ${parent.tenGod}(${parent.group})이 앉아 — ${parent.plain}`);
    }
    if (child && child.empty) {
      lines.push('자녀 자리(시지)는 태어난 시각을 몰라 비워 두었습니다');
    } else if (child) {
      lines.push(`자녀 자리(시지)에 ${child.tenGod}(${child.group})이 앉아 — ${child.plain}`);
    }
    if (lines.length) {
      facts.push({
        label: '가족 자리(육친궁)에서 본 인연',
        value: `${lines.join('. ')}. 배우자를 고를 때는 두 사람 사이만 아니라, 이 부모·자녀 자리의 결까지 함께 보시면 오래 갑니다.`,
      });
    }
  }

  return facts;
}

/* ---------------- 직업·진급운 ---------------- */

const DAY_WORK = {
  목: '새로 시작하고 사람을 키우는 일에서 앞장섭니다. 계획을 세워 길게 밀고 나가는 방식이 맞습니다.',
  화: '드러나서 알리는 일에 강합니다. 사람 앞에서 말하고 관계를 여는 자리에서 힘이 납니다.',
  토: '중심을 잡고 오래 버티는 일에 맞습니다. 급하게 판을 키우기보다 하나를 단단히 굳히는 쪽입니다.',
  금: '맺고 끊는 일에 강합니다. 기준을 세워 정리하고 마무리하는 자리에서 신뢰를 얻습니다.',
  수: '흐름을 읽고 유연하게 빠져나가는 일에 맞습니다. 정보와 사람 사이를 잇는 자리에서 살아납니다.',
};

export function buildCareerFacts({ result, analysis, career }) {
  const facts = [];
  const fits = career.fits;
  const top = fits[0];
  const second = fits[1];

  /* 직업 적성 패턴 — 직장형·사업형·전문가형 */
  const jobType = analysis.jobType;
  if (jobType) {
    const jp = jobType.primary;
    facts.push({
      label: '일의 그릇(직업 적성 패턴)',
      value: `${jobType.patterns.map((x) => `${x.name} ${x.share}%`).join(' · ')} — ${jp.summary}입니다. `
        + `${jp.jobs} 쪽이 결에 맞${jp.key === 'expert' ? '아요' : '습니다'}${jobType.mixed ? ` (${jobType.secondary.name}의 일도 거의 같은 무게입니다)` : ''}.`,
    });
  }

  if (top) {
    const counts = fits.map((f) => `${f.group} ${f.count}`).join('·');
    facts.push({
      label: '일의 결',
      value: `${counts}의 분포에서 ${top.group}(${top.count}개, ${top.share}%)이 가장 많습니다. ${top.reason}.`
        + (second ? ` ${second.group} ${second.count}개가 뒤를 받쳐 ${second.title} 쪽 일도 함께 맞습니다.` : ''),
    });
    facts.push({
      label: '어울리는 직종',
      value: [top, second].filter(Boolean).map((f) => f.jobs).join(' / '),
    });
  }

  facts.push({
    label: '일하는 방식',
    value: `일간 ${result.dayMaster}(${career.dayElement}) — ${DAY_WORK[career.dayElement]}`,
  });

  if (career.industries.length) {
    facts.push({
      label: '업종의 기운',
      value: career.industries
        .map((i) => `${i.element} 기운의 업종 — ${i.list} (${i.role})`)
        .join(' / ') + '. 나를 살려 주는 균형 기운(용신)을 업종으로 옮긴 자리라, 같은 일을 해도 이쪽에서 덜 지칩니다.',
    });
  }

  const daewunGood = career.favorableDaewun;
  const ageNow = career.ageNow || 0;
  const daewunAhead = daewunGood.filter((d) => d.current
    || ((d.ageTo || 0) >= ageNow && (d.ageFrom || 0) <= ageNow + 20));
  if (daewunAhead.length) {
    const now = daewunAhead.find((d) => d.current);
    facts.push({
      label: '진급·시험에 힘이 붙는 대운',
      value: daewunAhead.map((d) => `${d.pillar}(${d.ages}, ${d.years})`).join(' · ')
        + (now ? ' — 지금이 그 안에 들어 있습니다.' : ' — 앞으로 이때가 옵니다.')
        + ' 관성·인성이 드는 10년이라 승진·직책·자격·시험에 힘이 붙습니다.',
    });
  }

  const TONE_LABEL = {
    길: '승진·시험에 유리',
    조건부: '승진수는 있으나 변동 주의',
    '조금 좋음': '공부·자격에 좋음',
    주의: '자리 이동은 신중',
    평범: '하던 일 이어 가기 좋음',
  };
  const goodYears = career.years.filter((y) => y.tone === '길' || y.tone === '조금 좋음');
  facts.push({
    label: '앞으로 6년의 자리 운',
    value: career.years.map((y) => `${y.year}년 ${y.pillar}${y.official ? '·관성' : ''}${y.study ? '·인성' : ''}(${TONE_LABEL[y.tone] || y.tone})`).join(' · ')
      + (goodYears.length
        ? ` — 그중 ${goodYears.map((y) => `${y.year}년`).join('·')}이 승진·시험·이직에 가장 유리합니다.`
        : ' — 큰 승진수는 없지만 하던 일을 이어 가며 실력을 쌓기에 좋은 흐름입니다.'),
  });

  const cautions = [];
  if (career.missing.includes('관성')) {
    cautions.push('관성(직장의 규율·직함)이 없어, 정해진 서열에 오래 매이기보다 실력으로 인정받는 자리가 맞습니다');
  }
  if (career.missing.includes('인성')) {
    cautions.push('인성이 없어 배움이 저절로 붙기 어려우니, 기한이 있는 자격·연수로 익히는 편이 낫습니다');
  }
  if ((career.counts.겁재 || 0) >= 2 || (career.counts.비겁 || 0) >= 3) {
    cautions.push('비겁이 많아 동업·보증은 맞지 않습니다 — 사람과 힘을 합치되 돈은 섞지 않으시면 좋겠어요');
  }
  if ((career.counts.상관 || 0) >= 3) {
    cautions.push('상관이 강해 윗사람과 부딪히기 쉬우니, 말을 한 박자 늦추는 것이 진급의 열쇠입니다');
  }
  facts.push({
    label: '일에서 조심할 자리',
    value: cautions.length ? cautions.map((c) => `${c}.`).join(' ') : '큰 걸림돌은 없습니다. 다만 한 자리에 오래 머물기보다 새 일을 배워 더하는 쪽이 이 사주에 맞습니다.',
  });

  return facts;
}

/* ---------------- 같이 있으면 좋은 사주 ---------------- */

export function buildCompanionFacts({ result, analysis, companion }) {
  const facts = [];
  const tiers = companion.tiers || { good: companion.good || [], mixed: companion.mixed || [], caution: companion.caution || [] };
  const good = tiers.good || [];
  const mixed = tiers.mixed || [];
  const caution = tiers.caution || [];
  const zh = (b) => `${b.char}(${b.animal}띠)`;

  /* v90 — 띠 3단 분류(100% 명리 근거): ① 잘 맞는 띠(순수 길) ② 도움과 부딪힘이 함께 오는 띠(양면)
     ③ 거리를 둘 띠(주의). 한 띠는 반드시 한 단에만 나오고, 충·형이 걸린 띠는 '잘 맞는 띠'에서 빠진다. */
  facts.push({
    label: '잘 맞는 띠 (천을귀인·용신·합 · 충·형 없음)',
    value: good.length
      ? `${good.map((g) => `${zh(g)} — ${g.factors.join('·')}${g.already ? ' (이미 내 사주 안에 있는 띠)' : ''}`).join(' / ')} — 내게 힘이 되면서 일지·월지와 충·형이 하나도 없는, 마음 놓고 곁에 둘 띠입니다.`
      : '천을귀인·용신·합 가운데 충·형이 없는 띠가 따로 드러나지 않습니다. 아래 양면 띠·거리를 둘 띠를 보고 사람을 가리지 않고 두루 어울리는 편이 이 사주에는 낫습니다.',
  });

  facts.push({
    label: '기운이 통하는 사람 (용신)',
    value: companion.people.map((p) => {
      const pure = p.pureBranches || [];
      return `${p.element} 기운 — ${p.dayMasters.join('·')} 일간, ${p.season}${pure.length ? `, 띠로는 ${pure.join('·')}` : ''}`;
    }).join(' / ')
      + ` — 내게 약이 되는 ${companion.yongsin.join('·')} 기운을 넉넉히 가진 분이라, 곁에 있으면 마음이 편해집니다.`
      + (mixed.length ? ' 이 기운을 가진 띠 가운데 충·형도 함께 걸린 띠는 아래 ‘도움과 부딪힘이 함께 오는 띠’로 따로 적었습니다.' : ''),
  });

  if (mixed.length) {
    facts.push({
      label: '도움과 부딪힘이 함께 오는 띠',
      value: mixed.map((m) => `${zh(m)} — ${m.factors.join('·')}인데 ${m.conflicts.join('·')}이 함께 걸려요`).join(' / ')
        + ' — 힘이 되는 기운·귀인·합이 있으면서도 충·형도 함께 오는 양면의 띠입니다. 역할과 거리를 분명히 나누면 귀인이 되고, 일·돈을 섞거나 붙어 지내면 서운해지기 쉬워요.',
    });
  }

  if (caution.length) {
    facts.push({
      label: '거리를 둘 띠',
      value: caution.map((c) => `${zh(c)} — ${c.conflicts.join('·')}: ${c.notes.join(' ')}`).join(' / ')
        + ' (충·형이 걸렸으나 힘이 되는 기운(용신)·귀인·합은 없는 띠입니다. 이 띠라도 함께 지내는 자리가 많다면 마음이 아니라 생활 리듬을 조절하면 됩니다.)',
    });
  } else {
    facts.push({
      label: '거리를 둘 띠',
      value: '충·형만 걸리고 힘이 되는 기운(용신)·귀인·합이 없는 띠는 없습니다. 충·형이 걸려도 도움이 함께 있는 띠는 모두 위 ‘도움과 부딪힘이 함께 오는 띠’에 적어 두었습니다.',
    });
  }

  return facts;
}

/* ---------------- 신살 ---------------- */

/* 신살을 일상어로 먼저 풀어 준다 — 어려운 이름은 괄호 안에 */
export const SHENSHA_PLAIN = {
  도화살: '사람의 시선을 끄는 매력(도화)',
  역마살: '움직일수록 빛나는 활동력(역마)',
  화개살: '혼자 깊이 파고드는 예술·사색의 힘(화개)',
  천을귀인: '어려울 때 손 내밀어 주는 귀인의 복(천을귀인)',
  천덕귀인: '덕으로 어려움을 무사히 넘기는 힘(천덕)',
  월덕귀인: '베푼 것이 사람을 통해 돌아오는 복(월덕)',
  문창성: '말과 글로 재주를 펼치는 힘(문창)',
  홍염살: '사람을 끄는 다정한 매력(홍염)',
  양인살: '밀고 나가는 칼날 같은 추진력(양인)',
  장성살: '판을 키우고 사람을 이끄는 힘(장성)',
  /* 2026-12 추가 — 정통 명리 확장 신살 */
  공망살: '비워 두면 때가 되어 채워지는 자리(공망)',
  원진살: '서운함이 쌓이기 쉬운 어긋난 짝(원진)',
  귀문관살: '감각이 예민해지는 직관의 짝(귀문관)',
  겁살: '내 것을 지키는 힘(겁살)',
  재살: '작은 일이 번지지 않게 다스리는 자리(재살)',
  천살: '혼자 감당하지 않고 손을 내미는 자리(천살)',
  지살: '옮겨 다니며 일이 풀리는 자리(지살)',
  년살: '사람을 끄는 매력(년살·도화)',
  월살: '때를 기다리면 풀리는 자리(월살)',
  망신살: '말과 행동을 살피면 이름이 나는 자리(망신)',
  반안살: '옮겨 가면 더 나아지는 자리(반안)',
  육해살: '몸과 돈을 나누어 두면 무사한 자리(육해)',
};

export function buildShenshaList(analysis) {
  return analysis.shensha.map((s) => {
    /* 공망은 어느 기준(일주·년주)의 어느 글자가 비었는지까지 보여 준다. */
    const at = s.bases
      ? s.bases.map((b) => `${b.label} ${b.chars}${b.hits.length ? ` — 내 사주에서 ${b.hits.join('·')}가 비어 있음` : ' — 내 사주에는 없는 글자'}`).join(' / ')
      : s.at.join('·');
    return {
      name: s.name,
      plain: SHENSHA_PLAIN[s.name] || '',
      at,
      text: s.text,
    };
  });
}

/* ---------------- 대운 표 ---------------- */

export function buildDaewunRows(daewun) {
  return daewun.list.map((d) => ({
    pillar: d.pillar.text,
    ages: `만 ${d.ageFrom}~${d.ageTo}세`,
    years: `${d.yearFrom}~${d.yearTo}`,
    gods: `${d.stemTenGod}·${d.branchTenGod}`,
    current: d.current,
  }));
}

/* ---------------- 월운: 이 달에 할 일 / 피할 일 ---------------- */

export function monthActions(month) {
  const goodFor = [];
  const avoid = [];
  const relTypes = month.relations.map((r) => r.type);

  if (relTypes.includes('육합')) goodFor.push('계약·약속·사람 만나기');
  if (relTypes.includes('반합')) goodFor.push('소개받기·거래·견적');
  if (relTypes.includes('충')) avoid.push('큰 계약·이사·먼 길 운전');
  if (relTypes.includes('형')) avoid.push('말다툼·소송·서두른 서명');
  if (relTypes.includes('파')) avoid.push('보증·약속 시간 변경');
  if (relTypes.includes('해')) avoid.push('뒷말·구설에 오르는 자리');

  const stem = month.stemTenGod;
  const branch = month.branchTenGod;
  const groups = [stem, branch].map((g) => {
    if (['비견', '겁재'].includes(g)) return '비겁';
    if (['식신', '상관'].includes(g)) return '식상';
    if (['편재', '정재'].includes(g)) return '재성';
    if (['편관', '정관'].includes(g)) return '관성';
    return '인성';
  });

  if (groups.includes('재성')) goodFor.push('수금·영업·견적·장보기');
  if (groups.includes('관성')) goodFor.push('관청·직장·공식 서류');
  if (groups.includes('인성')) goodFor.push('병원 검진·공부·서류 제출');
  if (groups.includes('식상')) goodFor.push('영업·홍보·새 아이디어');
  if (groups.includes('비겁')) goodFor.push('동료와 힘 합치기');

  if (groups.includes('관성')) avoid.push('무리한 추진·과로');
  if (groups.includes('겁재') || stem === '겁재') avoid.push('돈 빌려주기·보증·동업');
  if (groups.includes('상관') || stem === '상관') avoid.push('윗사람과의 언쟁');
  if (groups.includes('식상') && month.grade === '주의') avoid.push('새로 벌이기');

  return { goodFor: [...new Set(goodFor)], avoid: [...new Set(avoid)] };
}

/* ---------------- AI가 없을 때 쓰는 샘플 ---------------- */

function fallbackMonthText(month) {
  const REL_PHRASE = {
    충: '이 걸려 마음이 흔들리는 달',
    형: '이 걸려 말과 일이 꼬이기 쉬운 달',
    파: '이 걸려 약속이 어긋나기 쉬운 달',
    해: '이 걸려 구설이 붙기 쉬운 달',
    육합: '이 들어 사람과 일이 부드럽게 풀리는 달',
    반합: '이 들어 거래와 소개가 붙는 달',
  };
  const seen = new Set();
  const phrases = [];
  month.relations.forEach((r) => {
    if (!REL_PHRASE[r.type] || seen.has(r.text)) return;
    seen.add(r.text);
    phrases.push(`${r.text}${REL_PHRASE[r.type]}`);
  });
  const relText = phrases.length ? phrases.join(', ') : '사주와 크게 부딪히는 자리는 없는 달';
  const grade = month.grade === '상' ? '흐름이 순합니다. 미뤄 둔 일을 꺼내기에 좋습니다.'
    : month.grade === '주의' ? '흐름이 거칩니다. 새로 벌이기보다 지키는 쪽이 이깁니다.'
      : '무난합니다. 하던 일을 한 걸음 더 밀어붙이기 좋습니다.';
  const actions = monthActions(month);
  return `${month.pillar.text}月은 ${month.stemTenGod}과 ${month.branchTenGod}이 함께 오는 달입니다. ${relText}. ${grade}`
    + (actions.goodFor.length ? ` 하면 좋은 일: ${actions.goodFor.join('·')}.` : '')
    + (actions.avoid.length ? ` 하루쯤 미뤄 두면 좋은 일: ${actions.avoid.join('·')}.` : '');
}

export function buildSampleReading({ result, analysis, seun, months, love, career, companion }) {
  const ctx = { stem: result.pillars.day.stem, counts: result.elements };
  const factsParagraph = (facts, count = 3) => (facts || []).slice(0, count)
    .map((f) => {
      const body = String(f.value).trim();
      return /[.!?)]$/.test(body) ? body : `${body}.`;
    })
    .join(' ')
    .trim();
  const loveFacts = love ? buildLoveFacts({ result, analysis, love }) : [];
  const careerFacts = career ? buildCareerFacts({ result, analysis, career }) : [];
  const companionFacts = companion ? buildCompanionFacts({ result, analysis, companion }) : [];
  const sections = [
    { key: 'lifetime', title: '평생의 큰 흐름', body: SAMPLE.lifetime(ctx) },
    { key: 'wealth', title: '재물운', body: SAMPLE.wealthHealth(ctx) },
    { key: 'health', title: '건강운', body: factsParagraph(buildHealthFacts({ result, analysis }), 2) },
    { key: 'love', title: '연애·배우자운', body: factsParagraph(loveFacts, 4) },
    { key: 'career', title: '맞는 직업·진급운', body: factsParagraph(careerFacts, 4) },
    { key: 'companion', title: '같이 있으면 좋은 사주', body: factsParagraph(companionFacts, 3) },
  ].filter((s) => s.body);
  const monthText = (months || []).map((m) => ({
    month: m.month,
    grade: m.grade,
    summary: `${m.pillar.text}月 · ${m.stemTenGod}·${m.branchTenGod}`,
    advice: fallbackMonthText(m),
  }));
  return { sections, months: monthText };
}

/* ===================================================================== */
/* 2인 궁합 — 계산된 두 사주를 말로 옮긴다                                 */
/* ===================================================================== */

const TEN_VIEW = {
  비견: '형제·동료처럼 나란히 서는 자리',
  겁재: '힘을 겨루며 서로를 시험하는 자리',
  식신: '내가 아끼고 챙겨 키우는 자리',
  상관: '내가 애정을 쏟되 말이 앞서기 쉬운 자리',
  편재: '바깥일과 돈으로 얽혀 넓게 이어지는 인연의 자리',
  정재: '살림과 생활을 함께 꾸리는 배우자의 자리',
  편관: '나를 이끌고 책임을 지우는 자리',
  정관: '나를 존중하며 질서를 함께 지키는 배우자의 자리',
  편인: '마음을 알아주는 벗의 자리',
  정인: '감싸 주고 도움을 주는 자리',
};

const FLOW_VIEW = {
  give: '상대를 낳아 주고 베푸는 쪽',
  receive: '상대에게 받고 기대는 쪽',
  lead: '상대를 이끄는 쪽',
  press: '상대에게 눌리는 쪽',
  same: '같은 결로 나란히 가는 쪽',
};

const DAY_REL_NOTE = {
  육합: '정이 잘 붙고 서로를 챙기는 자리입니다',
  반합: '기운이 모여 살림과 일의 힘으로 바뀌는 자리입니다',
  충: '생활 리듬이 달라 부딪히기 쉬운 자리입니다. 시간과 공간을 나누어 두면 오히려 서로를 자극하는 힘이 됩니다',
  형: '말과 일이 꼬이기 쉬운 자리입니다. 서두른 결정을 피하면 풀립니다',
  파: '약속이 어긋나기 쉬운 자리입니다. 기대는 말로 확인해 두는 것이 좋습니다',
  해: '겉은 좋은데 속이 상하기 쉬운 자리입니다. 서운함을 미루지 않으시는 게 좋아요',
};

const STRENGTH_PAIR = {
  '신강-신강': '두 분 모두 기운이 센 사주입니다. 서로 물러서지 않으니 주도권을 다투기보다 맡을 자리를 또렷이 나누는 쪽이 오래 갑니다',
  '신약-신약': '두 분 모두 기운이 여린 사주입니다. 서로에게 기대는 힘이 큰 대신, 한 사람이 지칠 때 다른 한 사람도 함께 가라앉기 쉬우니 각자의 회복 시간을 꼭 남겨 두시는 게 좋아요',
  '신강-신약': '한 사람이 이끌고 다른 한 사람이 받치는 결입니다. 이끄는 쪽이 무게를 혼자 지지 않도록, 받치는 쪽이 자기 몫을 말로 꺼내는 것이 오래 가는 비결입니다',
  '신약-신강': '한 사람이 이끌고 다른 한 사람이 받치는 결입니다. 이끄는 쪽이 무게를 혼자 지지 않도록, 받치는 쪽이 자기 몫을 말로 꺼내는 것이 오래 가는 비결입니다',
};

const RELATION_LABEL = { love: '연인·부부', work: '동업·일', family: '가족·친구' };

function josaRo(word) {
  const last = String(word || '').trim().slice(-1);
  const code = last.charCodeAt(0);
  if (code < 0xac00 || code > 0xd7a3) return '로';
  return (code - 0xac00) % 28 === 0 ? '로' : '으로';
}

function josaGa(word) {
  const last = String(word || '').trim().slice(-1);
  const code = last.charCodeAt(0);
  if (code < 0xac00 || code > 0xd7a3) return '가'; // A·B 같은 영문 이름
  return (code - 0xac00) % 28 === 0 ? '가' : '이';
}

function nameOf(person) {
  return person.name || person.role;
}

function fillSentence(fill, subject, other) {
  const parts = fill.items.map((i) => `${i.element} ${i.count}글자(${i.level})`);
  if (!parts.length) return `${subject}의 용신이 사주에 잡히지 않아 오행 보완은 크게 보지 않습니다.`;
  if (fill.sum === 0) {
    return `${subject}의 용신인 ${fill.yongsin.join('·')} 기운이 ${fill.yongsin.length > 1 ? '모두 ' : ''}${other}의 여덟 글자에 없습니다. `
      + '부족한 기운을 서로 채워 주지는 못하니, 그 부분은 함께 만드는 생활 습관으로 메우는 편이 좋습니다.';
  }
  const enough = fill.items.filter((i) => i.count >= 2).map((i) => i.element);
  return `${subject}의 용신은 ${fill.yongsin.join('·')}인데, ${other}의 여덟 글자에 ${parts.join('·')} 있습니다. `
    + (enough.length
      ? `${enough.join('·')} 기운이 넉넉해 ${subject}가 지칠 때 ${other} 곁에서 숨을 고를 수 있는 사이입니다.`
      : '한 글자씩은 있으나 넉넉하지는 않아, 서로에게 기대는 만큼 스스로 채우는 노력도 필요합니다.');
}

/** 궁합 점수를 사람의 말로 */
export function gunghapVerdict(gunghap) {
  const s = gunghap.score;
  if (gunghap.band === 'great') {
    return {
      title: '아주 잘 맞는 결',
      summary: '서로의 빈자리를 정확히 채워 주는 사주입니다. 곁에 있으면 마음이 놓이고, 함께 결정할수록 일이 풀립니다.',
    };
  }
  if (gunghap.band === 'good') {
    return {
      title: '잘 맞는 결',
      summary: '타고난 결이 서로를 밀어 주는 사주입니다. 다만 잘 맞는 만큼 서운함을 말하지 않고 넘기기 쉬우니, 그 한 가지만 살피면 됩니다.',
    };
  }
  if (gunghap.band === 'fair') {
    return {
      title: '무난히 맞는 결',
      summary: '크게 부딪히지도, 저절로 얽히지도 않는 사주입니다. 정은 스스로 쌓아야 붙는 대신, 한 번 쌓이면 오래 갑니다.',
    };
  }
  if (gunghap.band === 'work') {
    return {
      title: '노력으로 맞추는 결',
      summary: '결이 다른 부분이 또렷한 사주입니다. 미워할 사주가 아니라 규칙과 거리를 정해 두면 오래 가는 사이입니다.',
    };
  }
  return {
    title: '서로 다른 결',
    summary: '타고난 리듬이 크게 다른 사주입니다. 가까울수록 서로 지치기 쉬우니, 만나는 시간과 역할을 미리 정해 두는 것이 좋습니다.',
  };
}

/** 궁합 화면의 요약 카드 (계산 근거) */
export function buildGunghapFacts(gunghap) {
  const { A, B, stem, branches, triad, fill, gisin, cheoneul, charm } = gunghap;
  const facts = [];

  /* 일간의 만남 */
  let stemText;
  if (stem.hapElement) {
    stemText = `일간 ${A.dayStemChar}와 ${B.dayStemChar}가 천간합을 이루어 ${stem.hapElement} 기운을 함께 만듭니다. `
      + '마음이 한 방향으로 묶이는 인연이라, 말하지 않아도 뜻이 통하는 자리입니다.';
  } else if (stem.pairs.some((p) => p.type === '천간충')) {
    stemText = `일간 ${A.dayStemChar}와 ${B.dayStemChar}가 천간충입니다. 겉으로 드러내는 뜻이 자주 부딪히지만, `
      + '충은 서로를 자극해 성장시키는 자리이기도 합니다. 결론을 서두르지 않으면 오히려 힘이 됩니다.';
  } else if (stem.sameStem) {
    stemText = `일간이 같은 ${A.dayStemChar}(${A.dayElement})입니다. 결이 닮아 통하는 것이 빠른 대신, 같은 약점이 함께 드러납니다.`;
  } else {
    stemText = `일간은 A가 ${A.dayStemChar}(${A.dayElement}), B가 ${B.dayStemChar}(${B.dayElement})입니다. `
      + `A의 ${A.dayElement} 기운이 ${FLOW_VIEW[stem.flowAB]}, B의 ${B.dayElement} 기운은 ${FLOW_VIEW[stem.flowBA]}이 됩니다.`;
  }
  stemText += ` A의 일간에서 보면 B는 ${stem.viewOfB} — ${TEN_VIEW[stem.viewOfB]}. `
    + `B의 일간에서 보면 A는 ${stem.viewOfA} — ${TEN_VIEW[stem.viewOfA]}.`;
  facts.push({ label: '일간의 만남', value: stemText });

  /* 일지의 만남 */
  const dayParts = [];
  if (branches.day.length) {
    branches.day.forEach((r) => {
      dayParts.push(`일지 ${A.dayBranchChar}와 ${B.dayBranchChar}가 ${r.type}(${r.text}) — ${DAY_REL_NOTE[r.type] || ''}.`);
    });
  }
  if (branches.sameDay) {
    dayParts.push(`일지가 같은 ${A.dayBranchChar}(${A.zodiac === B.zodiac ? '같은 띠' : '같은 자리'})라 생활 습관이 닮았습니다.`);
  }
  if (!dayParts.length) {
    dayParts.push('일지가 서로 묶이지도 부딪히지도 않는 담백한 자리입니다. 정이 저절로 붙기보다 함께한 시간만큼 쌓이는 사이입니다.');
  }
  const badRhythm = branches.rhythm.filter((r) => ['충', '형', '파', '해'].includes(r.type));
  if (badRhythm.length) {
    dayParts.push(badRhythm.map((r) => `${r.side}에 ${r.type}(${r.text})${josaGa(r.type)} 걸려 생활 시간대가 어긋나기 쉽습니다`).join(', ')
      + '. 자는 시간·식사 시간처럼 매일 반복되는 것부터 맞춰 두면 훨씬 편해집니다.');
  }
  facts.push({ label: '일지의 만남 — 생활과 배우자 자리', value: dayParts.join(' ') });

  /* 띠 */
  let yearText = `A는 ${A.zodiac}띠, B는 ${B.zodiac}띠입니다. `;
  if (branches.year.length) {
    yearText += branches.year.map((r) => `${r.type}(${r.text})`).join('·')
      + ' — 띠 자리에서 오는 결입니다. '
      + (branches.year.some((r) => ['육합', '반합'].includes(r.type))
        ? '처음 만나는 자리에서 말이 잘 통하는 쪽입니다.'
        : '처음에는 어색해도 시간이 지나며 서로의 다름을 익히게 됩니다.');
  } else if (A.zodiac === B.zodiac) {
    yearText += '같은 띠라 나이 차가 12의 배수입니다. 보는 세대가 같아 이야기가 잘 통합니다.';
  } else {
    yearText += '띠 자리에서 특별히 묶이거나 부딪히는 자리는 없습니다.';
  }
  facts.push({ label: '띠의 만남', value: yearText });

  /* 오행 보완 */
  const fillTexts = [fillSentence(fill.aToB, 'A', 'B'), fillSentence(fill.bToA, 'B', 'A')];
  if (triad.length) {
    fillTexts.push(triad.map((t) => `두 사주를 합치면 ${t.label}이 완성됩니다(${t.members.map((m) => `${m.branch}=${m.who}`).join(', ')}) — 한 사람에게 없던 기운을 다른 사람이 마저 채워 주는 자리입니다.`).join(' '));
  }
  facts.push({ label: '서로 채워 주는 기운 (용신)', value: fillTexts.join(' ') });

  /* 부딪히는 자리 */
  const conflictParts = [];
  if (gisin.bForA.filter((x) => x.count >= 2).length) {
    conflictParts.push(`B의 사주에 A가 피하는 ${gisin.bForA.filter((x) => x.count >= 2).map((x) => `${x.element} ${x.count}글자`).join('·')}가 깔려 있습니다. A는 그 기운이 강한 자리에서 이유 없이 지치기 쉬우니, 오래 붙어 있는 시간을 줄이고 각자의 공간을 두시면 어떨까요.`);
  }
  if (gisin.aForB.filter((x) => x.count >= 2).length) {
    conflictParts.push(`A의 사주에 B가 피하는 ${gisin.aForB.filter((x) => x.count >= 2).map((x) => `${x.element} ${x.count}글자`).join('·')}가 깔려 있습니다. B가 같은 자리에서 답답함을 느끼면 그것은 마음의 문제가 아니라 기운의 문제이니, 환경을 바꿔 주는 것으로 풀립니다.`);
  }
  branches.day.filter((r) => ['충', '형', '파', '해'].includes(r.type))
    .forEach((r) => conflictParts.push(`일지 ${r.type}(${r.text}) — ${DAY_REL_NOTE[r.type]}.`));
  if (stem.pairs.some((p) => p.type === '천간충')) {
    conflictParts.push('일간 천간충 — 겉으로 내는 말과 속의 뜻이 자주 어긋나니, 중요한 이야기는 얼굴을 보고 천천히 하는 편이 좋습니다.');
  }
  facts.push({
    label: '서로 부딪히는 자리',
    value: conflictParts.length
      ? conflictParts.join(' ')
      : '기신이 무겁게 깔린 곳도, 일지가 부딪히는 곳도 없습니다. 큰 마찰 없이 지나가는 사주이니, 오히려 서운함을 말하지 않아 쌓이는 쪽을 살피시면 좋아요.',
  });

  /* 두 사람의 힘 */
  const key = `${A.strength.verdict}-${B.strength.verdict}`;
  facts.push({
    label: '두 사람의 힘',
    value: `A는 ${A.strength.verdict}(${A.strength.supportPct}%, ${A.strength.season}생), B는 ${B.strength.verdict}(${B.strength.supportPct}%, ${B.strength.season}생)입니다. `
      + (STRENGTH_PAIR[key] || '한쪽이 이끌고 한쪽이 받치는 결입니다. 역할을 말로 정해 두면 편합니다.') + '.',
  });

  /* 가족 자리(육친궁) — 부모·자녀 자리에서 본 두 사람의 결 */
  const familyLines = [];
  [[A, nameOf(A)], [B, nameOf(B)]].forEach(([P, pname]) => {
    const palaces = P.familyPalaces || [];
    const parent = palaces.find((x) => x.key === 'month');
    const child = palaces.find((x) => x.key === 'time');
    if (parent && !parent.empty) familyLines.push(`${pname}의 부모 자리에 ${parent.tenGod}(${parent.group}) — ${parent.plain}`);
    if (child && !child.empty) familyLines.push(`${pname}의 자녀 자리에 ${child.tenGod}(${child.group}) — ${child.plain}`);
    if (child && child.empty) familyLines.push(`${pname}의 자녀 자리는 태어난 시각을 몰라 비워 두었습니다`);
  });
  if (familyLines.length) {
    facts.push({
      label: '가족 자리에서 본 결',
      value: `${familyLines.map((l) => `${l}.`).join(' ')} 두 사람이 가족 안에서 어떤 자리를 맡게 되는지 함께 보시면 오래 갑니다.`,
    });
  }

  /* 인연의 별 */
  const stars = [];
  if (cheoneul.bIsA) stars.push(`B의 사주가 A의 천을귀인 자리에 있습니다 — A가 막힐 때 B가 손을 잡아 주는 자리`);
  if (cheoneul.aIsB) stars.push(`A의 사주가 B의 천을귀인 자리에 있습니다 — B에게 A가 귀인 노릇을 하는 자리`);
  if (charm.bInA) stars.push('B의 띠·일지가 A의 도화 자리에 와 있습니다 — A가 B에게 끌리는 것이 자연스러운 자리');
  if (charm.aInB) stars.push('A의 띠·일지가 B의 도화 자리에 와 있습니다 — B가 A를 매력적으로 보는 자리');
  if (stem.spouseA) stars.push(`A가 B를 ${stem.viewOfB}(배우자성)${josaRo(stem.viewOfB)} 봅니다 — A에게 B는 배우자 자리로 들어오는 인연`);
  if (stem.spouseB) stars.push(`B가 A를 ${stem.viewOfA}(배우자성)${josaRo(stem.viewOfA)} 봅니다 — B에게 A는 배우자 자리로 들어오는 인연`);
  if (stars.length) facts.push({ label: '인연의 별', value: stars.map((s) => `${s}.`).join(' ') });

  return facts;
}

/** AI가 닿지 않을 때 보여 줄 궁합 풀이 (계산 근거만으로 쓴 글) */
export function buildGunghapSample(gunghap) {
  const { A, B, stem, branches, fill, gisin, triad } = gunghap;
  const verdict = gunghapVerdict(gunghap);
  const an = nameOf(A);
  const bn = nameOf(B);
  const relation = RELATION_LABEL[gunghap.relation] || '두 사람';

  /* 살아 있는 대화 예시 — 그대로 써 볼 수 있는 문장 */
  const talkLine = '“오늘은 내 말이 좀 짧았어. 네가 어떻게 들었는지 먼저 듣고 싶어.”';
  const timeLine = '“저녁 아홉 시가 넘으면 큰 이야기는 내일 아침으로 미루자.”';
  const moneyLine = '“이번 달 큰 지출은 같이 보고 정하자. 내가 정리해서 보여 줄게.”';

  const totalP1 = [
    `두 분의 사주를 나란히 놓고 보면 이렇습니다.`,
    stem.hapElement
      ? `일간 ${A.dayStemChar}와 ${B.dayStemChar}가 천간합을 이루어 ${stem.hapElement} 기운을 함께 만드니, 말하지 않아도 뜻이 통하는 인연입니다. 겉으로 드러나는 호흡부터가 서로를 향해 있습니다.`
      : stem.sameStem
        ? `일간이 같은 ${A.dayStemChar}라 말하지 않아도 통하는 것이 빠르고, 대신 같은 약점이 함께 드러납니다.`
        : `일간은 ${an} ${A.dayStemChar}(${A.dayElement}), ${bn} ${B.dayStemChar}(${B.dayElement})입니다. ${an}의 ${A.dayElement} 기운이 ${FLOW_VIEW[stem.flowAB]}, ${bn}의 ${B.dayElement} 기운은 ${FLOW_VIEW[stem.flowBA]}이 됩니다.`,
    branches.day.length
      ? `속의 리듬을 보는 일지로는 ${branches.day.map((r) => `${A.dayBranchChar}${B.dayBranchChar} ${r.type}`).join('·')}이라 ${DAY_REL_NOTE[branches.day[0].type]}`
      : '일지는 서로 묶이지도 부딪히지도 않아, 정이 쌓이는 만큼 깊어지는 담백한 사이입니다.',
    `그래서 두 사람의 결은 ${gunghap.score}점, ${verdict.title}으로 나옵니다.`,
  ].join(' ');

  const totalP2 = [
    `${A.strength.verdict === B.strength.verdict ? '두 사람의 힘이 비슷한 편이라' : '두 사람의 힘이 한쪽으로 기우는 편이라'}, 함께 결정할 때 누가 먼저 나서고 누가 받쳐 주면 편한지가 늘 같은 자리에서 드러납니다.`,
    `${an}은 ${A.strength.verdict}(${A.strength.supportPct}%), ${bn}은 ${B.strength.verdict}(${B.strength.supportPct}%)이니, 힘든 일이 생기면 ${A.strength.supportPct >= B.strength.supportPct ? an : bn}가 먼저 자리를 잡고 ${A.strength.supportPct >= B.strength.supportPct ? bn : an}가 옆에서 숨을 고르게 해 주는 쪽이 오래 갑니다.`,
    `올해는 두 사람 모두 지금의 큰 계절(대운) 위에 서 있고, 그 위로 해마다 새 기운(세운)이 얹힙니다. 서운함이 쌓이는 때는 대개 일이 몰리는 시기와 겹치니, 그 무렵에는 큰 이야기를 미루고 작은 다정함을 먼저 챙기시면 좋아요.`,
  ].join(' ');

  const synergyP1 = [];
  fill.aToB.items.forEach((i) => {
    if (i.count >= 2) synergyP1.push(`${bn}의 사주에 ${an}의 용신인 ${i.element} 기운이 ${i.count}글자 있어, ${an}${josaGa(an)} 지칠 때 숨을 고를 자리를 만들어 줍니다.`);
  });
  fill.bToA.items.forEach((i) => {
    if (i.count >= 2) synergyP1.push(`${an}의 사주에 ${bn}의 용신인 ${i.element} 기운이 ${i.count}글자 있어, ${bn}에게 ${an}${josaGa(an)} 약이 되는 자리입니다.`);
  });
  if (triad.length) {
    synergyP1.push(`두 사주를 합치면 ${triad[0].label}이 완성됩니다 — 한 사람에게 없던 기운을 다른 사람이 마저 채워 주는 자리입니다.`);
  }
  if (!synergyP1.length) {
    synergyP1.push('서로의 균형 기운(용신)을 넉넉히 채워 주는 자리는 아니에요. 대신 각자 부족한 기운을 생활 습관으로 메우면 됩니다 — 산책·음식·방위처럼 작은 것부터.');
  }

  const synergyP2 = [
    `이 기운은 실제로는 아주 작은 장면으로 나타납니다. ${bn}가 말없이 차를 한 잔 건넬 때, ${an}가 이유 없이 마음이 풀리는 식이에요.`,
    `오행으로 보면 ${an}은 ${A.yongsin.join('·')} 기운이, ${bn}은 ${B.yongsin.join('·')} 기운이 약합니다. 서로의 부족한 쪽을 알면 왜 그 사람의 어떤 점이 편안한지도 이해가 됩니다.`,
  ].join(' ');

  const conflictP1 = [];
  if (gisin.bForA.some((x) => x.count >= 2)) {
    conflictP1.push(`${bn}의 사주에 ${an}${josaGa(an)} 피하는 ${gisin.bForA.filter((x) => x.count >= 2).map((x) => x.element).join('·')} 기운이 강해, ${an}${josaGa(an)} 이유 없이 지치는 순간이 옵니다. 그때는 마음을 탓하지 말고 잠깐 거리를 두시면 좋겠어요.`);
  }
  if (branches.day.some((r) => ['충', '형', '파', '해'].includes(r.type))) {
    conflictP1.push(`일지에 ${branches.day.filter((r) => ['충', '형', '파', '해'].includes(r.type)).map((r) => r.type).join('·')}이 걸려 있어, 말이 앞서거나 약속이 어긋나는 일이 생깁니다. 화가 나면 한 박자 쉬고 말하는 것만으로 절반은 풀립니다.`);
  }
  if (stem.pairs.some((p) => p.type === '천간충')) {
    conflictP1.push('일간 천간충이라 겉으로 내는 말과 속의 뜻이 다를 때가 있습니다. 중요한 이야기는 문자보다 얼굴을 보고 하는 편이 낫습니다.');
  }
  if (!conflictP1.length) {
    conflictP1.push('크게 부딪히는 자리가 없습니다. 다만 잘 맞는 사주일수록 서운함을 말하지 않고 넘기기 쉬우니, 한 달에 한 번은 속을 꺼내 놓는 자리를 만드셔도 좋아요.');
  }

  const conflictP2 = [
    '그래서 이렇게 미리 정해 두시면 좋아요. 말이 날카로워질 것 같으면 한 박자 쉬고 ' + talkLine + '처럼 내 마음을 먼저 말합니다.',
    '시간은 ' + timeLine + '처럼 선을 그어 두고, 돈은 ' + moneyLine + '처럼 큰 지출만이라도 함께 보는 규칙을 두시면 서운함이 쌓이지 않습니다.',
    '이건 서로를 바꾸자는 것이 아니라, 부딪히는 자리를 미리 비켜 두자는 약속입니다.',
  ].join(' ');

  const adviceP1 = [];
  if (gunghap.relation === 'love') {
    adviceP1.push('연인·부부로 보면, 함께하는 시간의 리듬을 먼저 맞추는 것이 좋습니다. 아침형과 저녁형이 다르면 그것만으로도 서운함이 쌓입니다.');
    adviceP1.push('서운함은 그날 안에, 잠들기 전이 아니라 저녁 식사 뒤처럼 마음이 느슨한 때 꺼내 놓으시면 좋아요. “오늘 네가 그렇게 말했을 때 나는 조금 외로웠어”처럼 사실과 마음을 나누어 말하면 다툼으로 번지지 않습니다.');
  } else if (gunghap.relation === 'work') {
    adviceP1.push('동업·일로 보면, 맡을 자리를 문서로 나누는 것이 먼저입니다. 결정권자는 한 사람으로 정해 두되, 돈은 매달 함께 열어 보시면 오해가 줄어듭니다.');
    adviceP1.push(`앞에 서는 일은 ${A.strength.supportPct >= B.strength.supportPct ? an : bn}가, 뒤를 받치는 일은 ${A.strength.supportPct >= B.strength.supportPct ? bn : an}가 맡는 쪽이 사주에 맞습니다.`);
  } else {
    adviceP1.push('가족·친구로 보면, 오래된 습관이 관계를 편하게도 하고 답답하게도 합니다. 서운한 일은 그날 말하는 쪽이 오래 갑니다.');
    adviceP1.push('다가갈 거리는 서로의 생활 리듬이 다르다는 것을 인정하는 데서 정해집니다. 만나는 시간과 장소를 미리 정해 두면, 자주 못 봐도 만날 때 충분히 나눌 수 있습니다.');
  }

  const adviceP2 = [
    `생활비와 큰 지출은 ${A.tenGodCounts.재성 + B.tenGodCounts.재성 >= 4 ? '두 사람 모두 돈을 보는 눈이 밝은 편이라, 통장을 나누고 규칙을 정해 두어야 다투지 않습니다' : '한 사람이 맡되 내역을 함께 보는 방식이 오래 갑니다'}.`,
    '서로를 바꾸려 들기보다, 각자의 회복 시간을 인정해 주는 것이 이 사주의 정을 오래 지키는 길입니다.',
  ].join(' ');

  const pairText = STRENGTH_PAIR[`${A.strength.verdict}-${B.strength.verdict}`];
  const adviceP3 = `두 사람의 힘은 ${an}${josaGa(an)} ${A.strength.verdict}(${A.strength.supportPct}%), ${bn}${josaGa(bn)} ${B.strength.verdict}(${B.strength.supportPct}%)입니다.`
    + (pairText ? ` ${pairText}.` : '');

  return {
    sections: [
      {
        key: 'total', title: '궁합 총평과 조화 포인트',
        summary: `${an}의 겉과 속, ${bn}의 겉과 속이 만나는 자리`,
        body: [totalP1, totalP2].join('\n\n'),
      },
      {
        key: 'synergy', title: '서로 채워 주는 오행·용신 시너지',
        summary: '서로의 빈 기운을 채워 주는 사이',
        body: [synergyP1.join(' '), synergyP2].join('\n\n'),
      },
      {
        key: 'conflict', title: '주의할 갈등 패턴과 대처법',
        summary: '말과 시간, 이 두 가지만 미리 정해 두면 편해요',
        body: [conflictP1.join(' '), conflictP2].join('\n\n'),
      },
      {
        key: 'advice', title: `${relation}로 보는 맞춤 조언`,
        summary: `${relation}로 오래 가는 세 가지 약속`,
        body: [adviceP1.join(' '), adviceP2, adviceP3].join('\n\n'),
      },
    ],
  };
}

/* ---------------- 오늘의 운세 (일진) ---------------- */

const TODAY_GOD_GROUP = {
  비견: '비겁', 겁재: '비겁', 식신: '식상', 상관: '식상', 편재: '재성', 정재: '재성',
  편관: '관성', 정관: '관성', 편인: '인성', 정인: '인성',
};

const TODAY_GOD_LINE = {
  비견: '내 힘으로 밀고 나가는 날',
  겁재: '경쟁과 지출이 따라붙는 날',
  식신: '먹이고 베풀며 편안해지는 날',
  상관: '말과 재주가 앞서 나가는 날',
  편재: '크게 벌고 크게 쓰는 날',
  정재: '성실하게 모으는 날',
  편관: '책임과 압박이 실리는 날',
  정관: '질서와 이름을 얻는 날',
  편인: '혼자 깊어지고 생각이 많은 날',
  정인: '배움과 도움을 받는 날',
};

const TODAY_GRADE_LINE = {
  길: '흐름이 열린 날',
  '조금 좋음': '기운이 무난히 붙는 날',
  평범: '평온하게 흐르는 날',
  '약간 주의': '매듭을 살짝 살펴보면 좋은 날',
  조심: '한 박자 늦춰 가는 날',
};

/**
 * 오늘의 운세 — AI가 닿지 않을 때 보여 줄 예시 문장.
 * 계산된 일진·십성·합충·등급을 그대로 근거로 씁니다.
 */
export function buildTodaySample({ day, result, analysis, name, places }) {
  const who = name ? `${name} 님` : '내 사주';
  const dayStemChar = result ? result.pillars.day.stemChar : '';
  const dayElement = result ? result.dayMasterElement : '';
  const yer = analysis ? analysis.yongsin.yongsin : [];
  const group = TODAY_GOD_GROUP[day.stemTenGod] || '';
  const branchGroup = TODAY_GOD_GROUP[day.branchTenGod] || '';
  const gradeLine = TODAY_GRADE_LINE[day.grade] || '평범한 날';
  const relation = day.reasons.find((r) => /(육합|반합|충|형|파|해)/.test(r)) || '';
  const palaceHit = day.reasons.find((r) => /(일지|월지|년지|시지)/.test(r)) || '';
  const palaceName = (() => {
    if (/일지/.test(palaceHit)) return '나와 배우자, 집안';
    if (/월지/.test(palaceHit)) return '일과 직장, 사회';
    if (/년지/.test(palaceHit)) return '집안 어른과 뿌리';
    if (/시지/.test(palaceHit)) return '자녀와 아랫사람, 앞날';
    return '';
  })();

  const totalP1 = [
    `오늘은 ${day.ganji}(${day.ganjiKo})일입니다. ${day.stemElement} 기운이 천간에, ${day.branchElement} 기운이 지지에 앉아 있습니다.`,
    dayStemChar
      ? `${dayStemChar}(${dayElement}) 일간을 가진 ${who}에게 오늘 천간 ${day.stemChar}은 ${day.stemTenGod}${josa(day.stemTenGod, '이', '가')} 되고, 지지 ${day.branchChar}은 ${day.branchTenGod}${josa(day.branchTenGod, '이', '가')} 됩니다 — ${TODAY_GOD_LINE[day.stemTenGod] || '오늘의 결'}, ${TODAY_GOD_LINE[day.branchTenGod] || '오늘의 결'}.`
      : `오늘의 간지는 ${day.ganji}(${day.ganjiKo})입니다.`,
    relation ? `${relation}.` : '여덟 글자와 크게 부딪히는 합충은 없습니다.',
  ].join(' ');

  const totalP2 = [
    `계산된 흐름은 ${day.grade}(${day.score}점), ${gradeLine}입니다.`,
    palaceHit
      ? `오늘 기운이 특히 ${palaceName} 자리를 건드립니다(${palaceHit}). 그 자리에서 오늘 챙길 일을 하나만 골라 보시면 좋아요.`
      : '오늘은 특정 자리를 집어 흔들기보다 하루 전체가 담담하게 흐릅니다.',
    `지금 지나는 큰 계절(대운)은 ${(analysis && analysis.daewun && analysis.daewun.current) ? `${analysis.daewun.current.pillar.text} 대운` : '표에 없음'}이에요. 그 위에 오늘 기운이 얹히니, 평소보다 조금 더 서두르고 싶은 마음이 들면 한 박자 늦춰 보셔도 좋아요.`,
  ].join(' ');

  const totalP3 = `아침에는 ${day.grade === '조심' || day.grade === '약간 주의' ? '서두르지 말고 하루의 순서를 먼저 적어 두세요' : '가장 중요한 한 가지를 먼저 꺼내 두시면 좋아요'}. 낮에는 사람을 만나고 일을 매듭짓는 쪽에 힘을 주고, 저녁에는 오늘 들어온 말과 돈을 한 번 정리하며 일찍 마음을 내려놓으시면 하루가 가볍게 끝납니다.`;

  const money = [
    group === '재성' || branchGroup === '재성'
      ? '오늘은 재성이 드는 날이라 돈이 오가는 일이 눈에 띕니다. 수금·거래·견적처럼 이미 정해 둔 일을 매듭짓기 좋고, 새로 큰돈을 걸기보다 들어오는 것을 챙기는 쪽이 맞습니다.'
      : group === '식상' || branchGroup === '식상'
        ? '오늘은 식상이 드는 날이라 말과 재주가 밖으로 나갑니다. 장사·영업·소개·글쓰기처럼 내 것을 꺼내 보이는 일이 값을 만듭니다. 대신 말이 앞서 나가지 않도록 한 번 더 살피시면 좋아요.'
        : group === '관성' || branchGroup === '관성'
          ? '오늘은 관성이 드는 날이라 맡은 자리와 책임이 앞에 섭니다. 관청·회사 일, 서류, 약속을 정리하기에 좋고, 윗사람과의 자리에서는 예를 갖추는 편이 이롭습니다.'
          : group === '비겁' || branchGroup === '비겁'
            ? '오늘은 비겁이 드는 날이라 나와 비슷한 사람들이 많이 부딪힙니다. 함께 일은 잘 풀리지만 돈을 빌리거나 보증을 서는 일, 지출이 겹치는 일은 피하시면 좋겠어요.'
            : '오늘은 인성이 드는 날이라 배우고 정리하는 쪽에 힘이 붙습니다. 큰 지출보다 공부·서류·상담처럼 머리를 쓰는 일에 시간을 두면 남는 하루가 됩니다.',
    day.grade === '조심' || day.grade === '약간 주의'
      ? '돈이 나가는 일은 하루 미루고, 카드·계좌의 자동 결제를 한 번만 확인해 두면 새는 돈을 막을 수 있습니다.'
      : '들어오는 돈은 그날 정리하고, 쓸 돈은 내일 다시 보는 습관이면 충분합니다.',
  ].join(' ');

  const people = [
    group === '관성' || branchGroup === '관성'
      ? '오늘은 사람을 대하는 자리에서 이름과 순서가 중요해집니다. 웃어른·거래처·직장 동료에게 먼저 인사하고, 약속 시간을 지키는 것만으로 신뢰가 쌓입니다.'
      : group === '비겁' || branchGroup === '비겁'
        ? '오늘은 동료·친구와 어울리기 좋은 날입니다. 다만 말이 세게 나가면 다툼이 되니, 맞장구를 먼저 치고 내 뜻은 뒤에 꺼내셔도 좋아요.'
        : '오늘은 소통이 부드러운 날입니다. 미뤄 둔 연락, 안부, 감사 인사를 오늘 건네면 상대가 오래 기억합니다.',
    relation.includes('충') || relation.includes('형') || relation.includes('파')
      ? '합충이 걸린 날이라 말실수가 나기 쉽습니다. 중요한 이야기는 문자보다 얼굴을 보고, 서두른 대답은 하루 묵혔다 하시면 마음이 한결 편해요.'
      : '서두르지 않고 듣는 쪽이 오늘의 복입니다.',
  ].join(' ');

  const color = places && places.color ? places.color : '';
  const direction = places && places.direction ? places.direction : '';
  const luckP1 = color || direction
    ? `오늘 기운을 보태는 색은 ${color || '-'}, 방위는 ${direction || '-'}입니다${yer.length ? ` — 내 용신인 ${yer.join('·')} 기운을 부르는 쪽입니다` : ''}.`
    : '내 용신이 뚜렷하지 않아 오늘은 무난한 색과 방위로 가셔도 됩니다.';
  const luckP2 = '옷이나 소지품에 그 색을 하나만 얹어 보세요. 지갑·손수건·머그컵·가방처럼 하루에 여러 번 만지는 물건이면 더 좋습니다. 방위는 책상에 앉는 자리, 산책 방향, 점심에 들를 곳으로 잡아 보시면 됩니다.';
  const luck = [luckP1, luckP2, day.good.length ? `오늘 하면 좋은 일은 ${day.good.join(' · ')}입니다.` : '오늘은 새 일을 벌이기보다 하던 일을 매듭짓는 쪽이 좋습니다.'].join(' ');

  const caution = [
    day.avoid.length ? `오늘은 ${day.avoid.join(' · ')}만 하루쯤 미뤄 두시면 좋아요.` : '크게 피할 일은 없지만 서두른 결정은 한 번 더 보시면 어떨까요.',
    day.grade === '조심'
      ? '계산된 흐름이 조심인 날입니다. 큰 계약·먼 길·수술 같은 일은 가능하면 다음 길한 날로 미루고, 오늘은 정리와 준비에 쓰시면 좋아요.'
      : day.grade === '약간 주의'
        ? '살짝 어긋나기 쉬운 날입니다. 약속 시간을 10분 일찍 잡고, 서명 전에 한 번 더 읽으면 넘어갑니다.'
        : '기운이 무난하니 평소 하던 대로 하시면 됩니다. 다만 과음을 피하고 잠을 조금 일찍 자 두면 내일이 가볍습니다.',
    '사주는 태어난 때의 기운을 읽는 것입니다. 오늘의 판단은 늘 그대의 몫으로 남겨 두시면 좋겠어요.',
  ].join(' ');

  const headline = `${day.ganji}일 · ${day.grade} — ${gradeLine}`;
  const mindline = day.grade === '조심' || day.grade === '약간 주의'
    ? '오늘은 한 걸음 늦추는 것이 곧 지혜입니다. 미루어도 흐려지지 않는 일부터 하세요.'
    : '서두르지 않는 하루가 오히려 더 멀리 갑니다. 오늘 손에 잡히는 한 가지에 마음을 모아 보세요.';

  return {
    headline,
    mindline,
    sections: [
      { key: 'total', title: '오늘의 총운', body: [totalP1, totalP2, totalP3].join('\n\n') },
      { key: 'money', title: '재물·일', body: money },
      { key: 'people', title: '사람·소통', body: people },
      { key: 'luck', title: '오늘의 행운 — 색·방위', body: luck },
      { key: 'caution', title: '주의할 점', body: caution },
    ],
  };
}

export { RELATION_LABEL };
