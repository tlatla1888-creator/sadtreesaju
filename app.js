/* app.js — 화면 조작과 결과 그리기
 * 계산은 manseryeok.js, 해설 문장은 contents.js가 맡습니다.
 */
import {
  computeSaju, analyzeChart, computeSewun, computeMonthly, computeAuspiciousDays,
  analyzeLove, analyzeCareer, analyzeCompanion, analyzeGunghap, analyzeDay, dayPillarOf,
  branchPairs, stemPairs, branchScoreAgainst,
  STEMS, STEM_KO, BRANCH_KO, ELEMENTS, elementPercentages, elementDistribution,
} from './manseryeok.js';
import {
  STEM_PROFILES, ELEMENT_PROFILES, describeElements,
  buildWealthFacts, buildHealthFacts, buildLoveFacts, buildCareerFacts, buildCompanionFacts,
  buildShenshaList, buildDaewunRows, monthActions, yongsinPlaces,
  buildSampleReading, buildGunghapFacts, buildGunghapSample, gunghapVerdict, RELATION_LABEL,
  buildTodaySample,
} from './contents.js';
/* v91 — 2027 신년운세(newyear2027.js)와 같은 계산 raw 를 만들고 같은 문장 모델을 쓴다.
   요약 카드 데이터(summary2027CardOf)도 newyear2027-raw.js 의 같은 함수를 그대로 쓴다. */
import { buildNewYear2027Raw, summary2027CardOf } from './newyear2027-raw.js';

const $ = (id) => document.getElementById(id);
const JIJIN = ['자시', '축시', '인시', '묘시', '진시', '사시', '오시', '미시', '신시', '유시', '술시', '해시'];
const WEEKDAYS = ['일', '월', '화', '수', '목', '금', '토'];
const NOW = new Date();
/* v76 — 해 넘김: 12월에는 다음 해를 신년 미리보기로, 1~11월에는 당해 연도를 본다.
   (예전에는 늘 +1이라 2027-01-01부터 세운 2028 + 월운 2027 + readingYear 2028이 섞였다) */
const READING_YEAR = (NOW.getMonth() === 11) ? NOW.getFullYear() + 1 : NOW.getFullYear();
/* v94.2 — 화면의 ‘올해’는 달력연도(KST) 기준이다. 12월에는 READING_YEAR 가 다음 해라
   그 해(2027 정미년)를 ‘올해’라고 쓰면 안 되므로 ‘2027년 새해’로 부른다
   (서버 api/saju.py 의 ‘{해}년 새해의 결’과 같은 말). 1월 1일(KST)부터는 자동으로 ‘올해’가 된다. */
function kstYearNow() { return new Date(Date.now() + 9 * 3600000).getUTCFullYear(); }
function yearWordOf(y) {
  const cy = kstYearNow();
  if (y === cy) return '올해';
  if (y > cy) return `${y}년 새해`;
  return `${y}년`;
}
function yearTopicOf(y) {
  const w = yearWordOf(y);
  if (w === '올해') return '올해는';
  return `${y}년에는`;
}
/* 성별 ‘모름’일 때 쓰는 한 문장 — 폼 안내와 결과·궁합·오늘의 참고용 줄이 모두 같은 문장을 쓴다. */
const GENDER_UNKNOWN_NOTE = '성별을 ‘모름’으로 두시면 대운의 방향과 시작 나이(대운수)가 남성 기준으로 계산되니 참고만 해 주세요.';
const PARTNER_KEY = 'saju_partner_v1';

/* ---------------- 입력 컨트롤 준비 ---------------- */

function fillSelect(select, items, placeholder) {
  select.innerHTML = '';
  if (placeholder) {
    const opt = document.createElement('option');
    opt.value = '';
    opt.textContent = placeholder;
    select.appendChild(opt);
  }
  items.forEach(({ value, label }) => {
    const opt = document.createElement('option');
    opt.value = String(value);
    opt.textContent = label;
    select.appendChild(opt);
  });
}

const thisYear = NOW.getFullYear();

fillSelect($('birth-year'),
  Array.from({ length: thisYear - 1900 + 1 }, (_, i) => {
    const y = 1901 + i;
    return { value: y, label: `${y}년` };
  }), '년도');

fillSelect($('birth-month'),
  Array.from({ length: 12 }, (_, i) => ({ value: i + 1, label: `${i + 1}월` })), '월');

fillSelect($('birth-hour'),
  [{ value: '', label: '모름' }].concat(
    Array.from({ length: 24 }, (_, h) => ({
      value: h,
      label: `${String(h).padStart(2, '0')}시 (${JIJIN[Math.floor(((h + 1) % 24) / 2)]})`,
    })),
  ), null);

fillSelect($('birth-minute'),
  [{ value: '', label: '분 모름' }].concat(
    Array.from({ length: 12 }, (_, i) => ({ value: i * 5, label: `${String(i * 5).padStart(2, '0')}분` })),
  ), null);

function daysInMonth(year, month, isLunar) {
  if (!year || !month) return 31;
  if (!isLunar) return new Date(year, month, 0).getDate();
  return 30; // 음력은 윤달·월 크기에 따라 29·30일. 실제 검증은 계산 단계에서 한다.
}

function refreshDays() {
  const year = Number($('birth-year').value);
  const month = Number($('birth-month').value);
  const isLunar = document.querySelector('input[name="calendar"]:checked').value === 'lunar';
  const total = daysInMonth(year, month, isLunar);
  const current = Number($('birth-day').value);
  fillSelect($('birth-day'),
    Array.from({ length: total }, (_, i) => ({ value: i + 1, label: `${i + 1}일` })), '일');
  if (current && current <= total) $('birth-day').value = String(current);
}

['birth-year', 'birth-month'].forEach((id) => $(id).addEventListener('change', refreshDays));

document.querySelectorAll('input[name="calendar"]').forEach((el) => {
  el.addEventListener('change', () => {
    const isLunar = document.querySelector('input[name="calendar"]:checked').value === 'lunar';
    $('leap-wrap').hidden = !isLunar;
    $('lunar-note').hidden = !isLunar;
    $('lunar-note').textContent = isLunar
      ? '음력 날짜를 고르시면 만세력으로 양력 날짜를 함께 계산해 드립니다.'
      : '';
    refreshDays();
  });
});

refreshDays();

/* ---------------- 예시 채우기 ---------------- */

$('example-btn').addEventListener('click', () => {
  $('name').value = '최성민';
  document.querySelector('input[name="gender"][value="male"]').checked = true;
  document.querySelector('input[name="calendar"][value="solar"]').checked = true;
  $('leap-wrap').hidden = true;
  $('lunar-note').hidden = true;
  $('birth-year').value = '1967';
  $('birth-month').value = '3';
  refreshDays();
  $('birth-day').value = '8';
  $('birth-hour').value = '12';
  $('birth-minute').value = '0';
  window.scrollTo({ top: 0, behavior: 'smooth' });
  $('submit-btn').focus();
  exampleMode.solo = true;
});

/* ---------------- 계산과 그리기 ---------------- */

const form = $('saju-form');
const errorBox = $('form-error');
let lastResult = null;
/* 자동 불러오기로 풀이를 시작할 때는 화면을 결과로 끌어내리지 않는다. */
let suppressResultScroll = false;

form.addEventListener('submit', (event) => {
  event.preventDefault();
  errorBox.hidden = true;

  const year = Number($('birth-year').value);
  const month = Number($('birth-month').value);
  const day = Number($('birth-day').value);
  const hourRaw = $('birth-hour').value;
  const minuteRaw = $('birth-minute').value;

  if (!year || !month || !day) {
    showError('태어난 연도·달·날을 모두 골라 주세요.');
    return;
  }
  if (year < 1901 || year > NOW.getFullYear()) {
    showError(`출생 연도는 1901~${NOW.getFullYear()}년 사이에서 골라 주세요.`);
    return;
  }

  const calendar = document.querySelector('input[name="calendar"]:checked').value;
  const hasTime = hourRaw !== '';
  const jasiMode = document.querySelector('input[name="jasi"]:checked').value;
  /* 성별 '모름'은 고른 칸이 없다 — 남성으로 바꿔 저장하지 않고 빈 값 그대로 둔다. */
  const genderEl = document.querySelector('input[name="gender"]:checked');
  const gender = genderEl ? genderEl.value : '';

  let result;
  try {
    result = computeSaju({
      year,
      month,
      day,
      hour: hasTime ? Number(hourRaw) : null,
      minute: hasTime ? (minuteRaw === '' ? 0 : Number(minuteRaw)) : 0,
      calendar,
      isLeapMonth: $('is-leap').checked,
      jasiMode,
    });
  } catch (error) {
    showError(error.message || '사주를 계산하지 못했습니다. 날짜를 다시 확인해 주세요.');
    return;
  }

  /* v89 — 해 넘김: 12월에는 다음 해(2027 정미년)를 읽는 해로 본다. 예전에는 여기만 NOW.getFullYear()라
     용신·기신 '올해의 결'이 2026년(丙午年)으로 남았다 (세운·readingYear·첫 화면 chartOf 는 이미 READING_YEAR). */
  const analysis = analyzeChart(result, { gender, currentYear: READING_YEAR });
  const seun = computeSewun(result, READING_YEAR);
  const months = rollingMonths(result);
  const love = analyzeLove(result, analysis, { gender, currentYear: NOW.getFullYear() });
  const career = analyzeCareer(result, analysis, { currentYear: NOW.getFullYear() });
  const companion = analyzeCompanion(result, analysis);
  const from = { year: NOW.getFullYear(), month: NOW.getMonth() + 1, day: NOW.getDate() };
  const endOfNext = new Date(NOW.getFullYear(), NOW.getMonth() + 2, 0);
  const spanDays = Math.round((Date.UTC(endOfNext.getFullYear(), endOfNext.getMonth(), endOfNext.getDate())
    - Date.UTC(from.year, from.month - 1, from.day)) / 86400000) + 1;
  const days = computeAuspiciousDays(result, from, spanDays);

  lastResult = {
    name: $('name').value.trim(),
    gender,
    calendar,
    jasiMode,
    result,
    analysis,
    seun,
    months,
    days,
    love,
    career,
    companion,
  };
  saveProfileFromFields('solo');
  render(lastResult);
  requestReading(lastResult);
});

function showError(message) {
  errorBox.textContent = message;
  errorBox.hidden = false;
}

function formatDate({ year, month, day }) {
  return `${year}년 ${month}월 ${day}일`;
}

function formatTerm(term) {
  const k = term.kst || term;
  return `${k.month}월 ${k.day}일 ${String(k.hour).padStart(2, '0')}:${String(k.minute).padStart(2, '0')}`;
}

const REL_MEANING = {
  육합: '사이 좋게 묶여 서로 도움이 되는 자리',
  반합: '기운이 모여 힘을 만드는 자리 — 재물과 사람이 붙습니다',
  삼합: '세 글자가 모여 하나의 기운(국)을 이루는 자리 — 힘이 한 방향으로 모입니다',
  방합: '같은 계절의 세 글자가 모여 그 계절 기운으로 뭉치는 자리',
  충: '서로 부딪혀 흔들리는 자리 — 바꾸려 들면 탈이 납니다',
  형: '안에서 긁히는 자리 — 말과 일이 꼬이기 쉽습니다',
  파: '중간에 어긋나는 자리 — 약속이 깨지기 쉽습니다',
  해: '겉은 좋은데 속으로 상하는 자리',
  천간합: '두 천간이 짝을 이뤄 한 기운으로 화하는 자리',
  천간충: '겉의 뜻과 속의 뜻이 부딪히는 자리',
};

function render(ctx) {
  const { result, analysis } = ctx;
  const resultEl = $('result');
  resultEl.hidden = false;
  /* v87 — 결과가 나오면 맨 위 대문 머리글은 접어, 저장 정보 한 줄·이름·탭부터 바로 보이게 한다. */
  document.body.classList.add('has-result');

  $('result-owner').textContent = ctx.name ? `${ctx.name} 님의 사주` : '사주의 여덟 글자';
  if ($('result-example')) $('result-example').hidden = !exampleMode.solo;

  const lunar = result.lunar;
  const lunarText = `${lunar.year}년 ${lunar.isLeapMonth ? '윤' : ''}${lunar.month}월 ${lunar.day}일`;
  $('result-dates').innerHTML = ''
    + `양력 ${formatDate(result.solar)} · 음력 ${lunarText}<br>`
    + `입춘 ${formatTerm(result.yearTerm)} · ${result.monthTerm.name} ${formatTerm(result.monthTerm)} 기준`;

  $('solo-summary').textContent = soloSummaryLine(result, analysis);
  renderSoloHero(result);

  // 여덟 글자 (+ 십성)
  const pillarDefs = [
    { key: 'year', label: '년주', hanja: '年柱' },
    { key: 'month', label: '월주', hanja: '月柱' },
    { key: 'day', label: '일주', hanja: '日柱 · 나' },
    { key: 'time', label: '시주', hanja: '時柱' },
  ];
  const pillarsEl = $('pillars');
  pillarsEl.innerHTML = '';
  pillarDefs.forEach(({ key, label, hanja }) => {
    const p = result.pillars[key];
    const ten = analysis.tenGods[key];
    const div = document.createElement('div');
    div.className = `pillar${key === 'day' ? ' pillar--day' : ''}${p ? '' : ' pillar--empty'}`;
    if (!p) {
      div.innerHTML = `<span class="pillar__label">${label}<em>${hanja}</em></span>
        <span class="pillar__hanja">?</span><span class="pillar__hanja">?</span>
        <span class="pillar__ko">시각 모름</span>`;
    } else {
      div.innerHTML = `
        <span class="pillar__label">${label}<em>${hanja}</em></span>
        <span class="pillar__ten">${ten.stem}</span>
        <span class="pillar__hanja">${p.stemChar}</span>
        <span class="pillar__ten">${ten.branch}</span>
        <span class="pillar__hanja">${p.branchChar}</span>
        <span class="pillar__ko">${p.stemKo}${p.branchKo}</span>
        <span class="pillar__els">
          <span class="pillar__el el--${p.stemElement}">${p.stemElement}</span>
          <span class="pillar__el el--${p.branchElement}">${p.branchElement}</span>
        </span>`;
    }
    pillarsEl.appendChild(div);
  });
  $('pillars-caption').textContent = '큰 글자 위의 작은 글씨가 다섯 기운의 이름(십성)이에요. '
    + '나를 나타내는 중심 글자(일간, 일주 위 칸)를 기준으로, 각 글자가 나에게 어떤 역할을 해 주는지 보여 줍니다.';
  /* 서머타임 전환 경계(없어진 시각·겹친 시각)에 태어난 경우 — 계산은 그대로 두고 부드럽게 알려만 준다. */
  const dstNote = $('pillars-dst-note');
  if (dstNote) {
    const dst = result.dstBoundary;
    const showDst = Boolean(dst && dst.kind !== 'none' && dst.message);
    dstNote.textContent = showDst ? `참고 · ${dst.message}` : '';
    dstNote.hidden = !showDst;
  }

  // 오행 — 100% 색깔 막대 그래프 + 개수·비율(%)
  const counts = result.elements;
  const dist = elementDistribution(result);
  const graphEl = $('element-graph');
  if (graphEl) {
    const segs = dist.list.map((item) => (item.percent > 0
      ? `<span class="elgraph__seg fill--${item.element}" style="width:${item.percent}%" title="${item.element} ${item.count}개 · ${item.percent}%"></span>`
      : '')).join('');
    const legend = dist.list.map((item) => `
      <li class="elgraph__item"${item.count === 0 ? ' data-zero="1"' : ''}>
        <span class="eg-name"><i class="elgraph__dot fill--${item.element}" aria-hidden="true"></i>${item.element}</span>
        <span class="eg-val"><b class="eg-count">${item.count}개</b><small> · ${item.percent}%</small></span>
      </li>`).join('');
    const hiddenText = [...dist.hiddenList].sort((a, b) => b.count - a.count)
      .map((i) => `${i.element} ${i.count}`).join(' · ');
    graphEl.innerHTML = `<div class="elgraph__bar" role="img" aria-label="오행 비율 — ${dist.list.map((i) => `${i.element} ${i.count}개 ${i.percent}%`).join(', ')}">${segs}</div>
      <ul class="elgraph__legend">${legend}</ul>
      <p class="elgraph__note">개수가 기준이에요. 비율(%)은 천간 4·지지 4, 여덟 글자 수를 100에 맞춘 반올림 값이라 개수가 같은 기운도 1%씩 다르게 보일 수 있어요. 지장간(지지 속에 숨은 천간)까지 펴면 ${hiddenText} 순으로 많아요.</p>`;
  }
  const elementsEl = $('elements');
  elementsEl.innerHTML = '';
  dist.list.forEach(({ element: el, count: elCount, percent: pct }) => {
    const row = document.createElement('div');
    row.className = 'el-row';
    row.innerHTML = `
      <span class="el-row__name el--${el}">${el}<em>(${ELEMENT_PROFILES[el].name.slice(2, 3)})</em></span>
      <span class="el-row__bar"><span class="el-row__fill fill--${el}" style="width:${pct}%"></span></span>
      <span class="el-row__count"><b>${elCount}개</b> · ${pct}%</span>`;
    elementsEl.appendChild(row);
  });
  $('elements-summary').textContent = describeElements(counts, dist);

  // 용신·조후를 쉬운 말로 — 왜 이 기운이 필요한지 / 올해의 결
  const yongBox = $('elements-yongsin');
  if (yongBox) {
    const y = analysis.yongsin || {};
    const guide = y.yearGuide || null;
    yongBox.className = `elements__yongsin${guide && guide.tone ? ` elements__yongsin--${guide.tone}` : ''}`;
    yongBox.innerHTML = ''
      + `<p><b>힘이 되는 기운(용신)은 ${(y.yongsin || []).join('·')}</b>`
      + `${y.huisin && y.huisin.length ? ` · 곁들이면 좋은 기운(희신) ${y.huisin.join('·')}` : ''}`
      + `${y.gisin && y.gisin.length ? ` · 조심할 기운(기신) ${y.gisin.join('·')}` : ''}</p>`
      + (y.why ? `<p>${escapeHtml(y.why)}</p>` : '')
      + (guide && guide.text ? `<p>${escapeHtml(guide.text)}</p>` : '');
  }

  // 일간
  const dayStem = result.pillars.day.stem;
  const profile = STEM_PROFILES[dayStem];
  $('master').textContent = `${STEMS[dayStem]}${result.pillars.day.branchChar}일 · ${STEM_KO[dayStem]}${BRANCH_KO[result.pillars.day.branch]}일`;
  $('master-sub').textContent = `${profile.title} — ${profile.subtitle}`;
  $('master-text').textContent = profile.text;

  renderFacts($('wealth-facts'), buildWealthFacts({
    result, analysis, seun: ctx.seun, daewun: analysis.daewun,
  }));
  renderFacts($('health-facts'), buildHealthFacts({ result, analysis }));
  renderFacts($('love-facts'), buildLoveFacts({ result, analysis, love: ctx.love }));
  renderFacts($('career-facts'), buildCareerFacts({ result, analysis, career: ctx.career }));
  renderFacts($('companion-facts'), buildCompanionFacts({ result, analysis, companion: ctx.companion }));
  renderCompanionChips(ctx.companion);

  renderStructure(ctx);
  renderAgePhases(analysis.agePhases);
  renderJobType(analysis.jobType);
  renderSeasonState(analysis.seasonState);
  renderFamilyPalaces(analysis.familyPalaces);
  renderMonths(ctx);
  renderDays(ctx);
  renderSoloGlance(ctx);
  renderSoloTotal(ctx);
  renderManseryeok(ctx);

  if (!suppressResultScroll) resultEl.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

/* ---------------- v87 — 요약 탭: 일주·일간 머리 + 한 해 한눈에 + 전문 만세력 표 ---------------- */
/** 요약 맨 위 — 일주(두 글자)를 오행 색으로 크게, 옆에 일간과 성향 한 줄 */
function renderSoloHero(result) {
  const day = result.pillars.day;
  const hanjaEl = $('solo-hero-hanja');
  const titleEl = $('solo-hero-ilju');
  const subEl = $('solo-hero-sub');
  const profile = STEM_PROFILES[day.stem];
  if (hanjaEl) {
    hanjaEl.innerHTML = `<span class="el--${day.stemElement}">${day.stemChar}</span>`
      + `<span class="el--${day.branchElement}">${day.branchChar}</span>`;
  }
  if (titleEl) titleEl.textContent = `${STEMS[day.stem]}${day.branchChar}일 · ${STEM_KO[day.stem]}${BRANCH_KO[day.branch]}일`;
  if (subEl) subEl.textContent = `${profile.title} — ${profile.subtitle}`;
}

/** 해 넘김 한눈에 — v91: newyear2027.js(2027 신년운세)의 같은 문장 모델을 그대로 보여 준다.
   한 줄 총평 · 4대 영역(재물·일·자리·인연·컨디션) · 올해의 결(만 나이) · 좋은 달/조심할 달(이유) · CTA */

/** /saju 의 2027 모델 — ?mode=2027 전체 운세와 같은 raw · 같은 build(window.NY2027) */
function ny2027ModelOf(ctx) {
  if (ctx && ctx._ny2027 !== undefined) return ctx._ny2027;
  let model = null;
  try {
    if (window.NY2027 && typeof window.NY2027.build === 'function') {
      const raw = buildNewYear2027Raw({ result: ctx.result, analysis: ctx.analysis });
      model = raw ? window.NY2027.build(raw) : null;
    }
  } catch (error) {
    model = null;
  }
  if (ctx) ctx._ny2027 = model;
  return model;
}

function renderSoloGlance(ctx) {
  const box = $('solo-glance');
  if (!box) return;
  const { seun } = ctx;
  const eyebrow = $('glance-eyebrow');
  const title = $('glance-title');
  if (eyebrow) eyebrow.textContent = `${seun.year}년 세운`;
  if (title) title.textContent = `${seun.year} ${seun.pillar.text}년 한눈에`;

  const model = ny2027ModelOf(ctx);
  const plainGod = (g) => TEN_GOD_PLAIN[g] || g;
  const tags = [];
  if (seun.isBenmyeong) tags.push('<em class="glance__tag">본명년</em>');
  if (seun.isBogeum) tags.push('<em class="glance__tag">복음</em>');

  /* 2027 모델을 못 읽으면(이론상 없음) 예전의 최소 카드로 떨어진다. */
  const yw = yearWordOf(seun.year);
  if (!model) {
    box.innerHTML = `<div class="glance__row"><span class="glance__label">${yw}의 세운</span><span class="glance__value"><b>${seun.pillar.text}년</b> — ${plainGod(seun.stemTenGod)} · ${plainGod(seun.branchTenGod)}<span class="glance__term">(${seun.stemTenGod}·${seun.branchTenGod})</span>${tags.join('')}</span></div>`
      + `<div class="glance__row"><span class="glance__label">${yw}의 결</span><span class="glance__value"><span class="grade grade--${seun.grade}">${seun.grade}</span> 만 ${seun.age}세의 해${seun.age === 60 ? ' · 환갑' : ''}${seun.isBenmyeong ? ' · 본명년' : ''}</span></div>`;
    return;
  }

  const card = summary2027CardOf(model);
  const rows = [];
  /* ① 한 줄 총평 — newyear2027.js 의 model.oneLine 그대로 + 핵심 키워드 4개 */
  rows.push(`<p class="glance__verdict" data-ny="oneLine">${escapeHtml(card.oneLine)}</p>`);
  const kws = (card.keywords || []).map((k) => `<span class="glance__kw">${escapeHtml(k)}</span>`).join('');
  if (kws) rows.push(`<div class="glance__kws" data-ny="keywords">${kws}</div>`);

  /* ② 4대 영역 2×2 — newyear2027.js 의 4대 흐름 문장에서 첫 문장만 그대로 뽑는다 */
  rows.push('<div class="glance__grid" data-ny="domains">' + card.domains.map((d) => `<article class="glance__dom glance__dom--${d.key}" data-domain="${d.key}"`
    + `${d.sig ? ` data-signal="${d.sig.signal}"` : ''}>`
    + `<p class="glance__dom-head"><span class="glance__dom-k"><i aria-hidden="true">${d.icon}</i>${d.label}</span>`
    + `${d.sig ? `<span class="glance__sig glance__sig--${d.sig.signal}">${escapeHtml(`${d.sig.icon} ${d.sig.label}`)}</span>` : ''}</p>`
    + `<p class="glance__dom-t">${escapeHtml(d.text)}</p></article>`).join('') + '</div>');

  /* ③ 그 해의 세운 · 그 해의 결 — 만 나이 기준 · 60세 환갑 · 본명년 (v94.2: 12월엔 ‘2027년 새해의 …’) */
  rows.push(`<div class="glance__row glance__row--first"><span class="glance__label">${yw}의 세운</span><span class="glance__value"><b>${seun.pillar.text}년</b> — ${plainGod(seun.stemTenGod)} · ${plainGod(seun.branchTenGod)}<span class="glance__term">(${seun.stemTenGod}·${seun.branchTenGod})</span></span></div>`);
  const ageTags = [];
  if (seun.age === 60) ageTags.push('<em class="glance__tag glance__tag--age">환갑</em>');
  if (seun.isBenmyeong) ageTags.push('<em class="glance__tag">본명년</em>');
  if (seun.isBogeum) ageTags.push('<em class="glance__tag">복음</em>');
  rows.push(`<div class="glance__row"><span class="glance__label">${yw}의 결</span><span class="glance__value"><span class="grade grade--${seun.grade}">${seun.grade}</span> 만 ${seun.age}세의 해${ageTags.join('')}</span></div>`);

  /* ④ 좋은 달 · 조심할 달 — newyear2027.js 의 best/caution 그대로, 이유는 그 달 월운 행에서 */
  const monthChip = (m, kind) => `<span class="glance__month glance__month--${kind === 'good' ? 'good' : 'bad'}" data-month="${m.month}" data-pillar="${escapeHtml(m.pillar)}" data-reason="${escapeHtml(m.reason)}">`
    + `${m.month}월 <em>${escapeHtml(m.pillar)}</em>${m.reason ? `<b>· ${escapeHtml(m.reason)}</b>` : ''}</span>`;
  rows.push(`<div class="glance__row"><span class="glance__label">좋은 달</span><span class="glance__value glance__months">${(card.best || []).map((m) => monthChip(m, 'good')).join('') || `<em class="glance__none">${yearTopicOf(seun.year)} 크게 기울지 않아요</em>`}</span></div>`);
  rows.push(`<div class="glance__row"><span class="glance__label">조심할 달</span><span class="glance__value glance__months">${(card.caution || []).map((m) => monthChip(m, 'bad')).join('') || '<em class="glance__none">크게 조심할 달은 없어요</em>'}</span></div>`);

  /* ⑤ 본명년 등 특별 안내 — newyear2027.js 의 special 문장 그대로 */
  if (card.special) rows.push(`<p class="glance__foot">${escapeHtml(card.special)}</p>`);

  /* ⑥ 아래 CTA — 2027 전체 운세(?mode=2027)로 */
  rows.push('<a class="glance__cta" id="glance-cta" href="./?mode=2027">🐑 2027년 1년 전체 운세 보기 →</a>');

  box.innerHTML = rows.join('');
}

/** 대운·상세 — 자세한 만세력 표 (계산에 쓴 값 그대로: 절기·시주·자시 기준·신강약·대운·용신) */
function renderManseryeok(ctx) {
  const box = $('solo-manseryeok');
  if (!box) return;
  const { result, analysis, seun } = ctx;
  const day = result.pillars.day;
  const lunar = result.lunar;
  const timeText = result.hasTime
    ? `${String(result.birthHour).padStart(2, '0')}시 ${String(result.birthMinute || 0).padStart(2, '0')}분`
    : '시각 모름';
  const y = analysis.yongsin || {};
  const dw = analysis.daewun || {};
  const now = dw.current;
  const rows = [
    ['양력 생일', `${result.solar.year}년 ${result.solar.month}월 ${result.solar.day}일 · ${timeText}`],
    ['음력 생일', `${lunar.year}년 ${lunar.isLeapMonth ? '윤' : ''}${lunar.month}월 ${lunar.day}일`],
    ['절기 기준', `입춘 ${formatTerm(result.yearTerm)} · ${result.monthTerm.name} ${formatTerm(result.monthTerm)}`],
    ['자시 기준', ctx.jasiMode === 'yaja' ? '야자시(자정이 지나야 일진이 바뀜)' : '조자시(밤 11시부터 다음 날 일진)'],
    ['일간', `${STEMS[day.stem]}${STEM_KO[day.stem]} · ${ELEMENT_NAME[result.dayMasterElement] || result.dayMasterElement}`],
    ['월령', `${analysis.seasonState.monthBranchChar}월 · ${analysis.strength.season} · 계절의 주인 ${analysis.strength.monthElement}`],
    ['신강 · 신약', `${STRENGTH_PLAIN[analysis.strength.verdict] || analysis.strength.verdict} · 내 힘 ${analysis.strength.supportPct}% (${analysis.strength.summary})`],
    ['대운', `${dw.forward ? '순행' : '역행'} · ${dw.startAge}세 시작`
      + (now ? ` · 지금 ${now.pillar.text} (만 ${now.ageFrom}~${now.ageTo}세, ${now.yearFrom}~${now.yearTo}년)` : '')],
    ['용신 · 희신 · 기신', `용신 ${(y.yongsin || []).join('·') || '—'} · 희신 ${(y.huisin || []).join('·') || '없음'} · 기신 ${(y.gisin || []).join('·') || '없음'}`],
    ['세운', `${seun.year} ${seun.pillar.text}년 · ${seun.stemTenGod}·${seun.branchTenGod}`],
  ];
  renderFacts(box, rows.map(([label, value]) => ({ label, value })));
}

/* ===================================================================== */
/* v88 — 십성 열 가지를 일반인 말로 · 대운 3단 생애 풀이 · 전체 사주 총평   */
/*  · 대운 목록과 2027 한눈에 요약은 항상 쉬운 말을 앞에 두고,             */
/*    전통 십성 이름은 작은 괄호로만 곁들인다.                            */
/* ===================================================================== */

const TEN_GOD_PLAIN = {
  비견: '자립심', 겁재: '경쟁·지출', 식신: '재주·표현', 상관: '말·표현력', 편재: '큰돈 기회',
  정재: '알뜰한 수입', 편관: '책임·압박', 정관: '공식 자리·안정', 편인: '남다른 생각', 정인: '배움·도움',
};
/* 대운 문장 조각 — 앞에 올 때(…고/…지만)과 뒤에 올 때(…는/…으로) */
const TEN_GOD_WORD = {
  비견: { noun: '자립심', rise: '서되', stem: '내 힘으로 서고', end: '내 힘으로 서는', inst: '내 힘으로' },
  겁재: { noun: '경쟁·지출', but: '경쟁과 지출이 따르지만' },
  식신: { noun: '재주·표현', rise: '살아나되', stem: '재주를 펼치고', end: '재주를 펼치는', inst: '재주로' },
  상관: { noun: '말·표현력', but: '말과 표현이 앞서지만' },
  편재: { noun: '큰돈 기회', rise: '열리되', stem: '큰돈 기회가 열리고', end: '큰돈 기회가 열리는', inst: '큰돈 기회로' },
  정재: { noun: '알뜰한 수입', rise: '쌓이되', stem: '알뜰한 수입이 쌓이고', end: '알뜰한 수입이 쌓이는', inst: '알뜰한 수입으로' },
  편관: { noun: '책임·압박', but: '밖의 압박이 세지만' },
  정관: { noun: '공식 자리와 안정', rise: '서되', stem: '공식 자리와 안정이 서고', end: '공식 자리와 안정이 서는', inst: '공식 자리와 안정으로' },
  편인: { noun: '남다른 생각', but: '남다른 생각이 겹치지만' },
  정인: { noun: '배움과 도움', rise: '붙되', stem: '배움과 도움이 붙고', end: '배움과 도움이 붙는', inst: '배움과 도움으로' },
};
const TEN_GOD_TONE = {
  비견: 'good', 겁재: 'watch', 식신: 'good', 상관: 'watch', 편재: 'good', 정재: 'good',
  편관: 'watch', 정관: 'good', 편인: 'watch', 정인: 'good',
};
const TEN_GOD_CHAPTER = {
  비견: '내 힘으로 판을 새로 짜는 10년',
  겁재: '경쟁과 지출을 조심하며 힘을 합치는 10년',
  식신: '재주를 펼쳐 먹거리를 넓히는 10년',
  상관: '말과 표현으로 판을 여는 10년',
  편재: '큰돈 기회를 넓히되 지출을 다스리는 10년',
  정재: '알뜰한 수입을 꾸준히 쌓는 10년',
  편관: '책임과 압박을 견디며 단단해지는 10년',
  정관: '공식 자리와 안정을 세우는 10년',
  편인: '남다른 생각으로 길을 찾는 10년',
  정인: '배움과 도움을 받아 채우는 10년',
};
const TEN_GOD_TIP = {
  비견: '내 뜻을 세우되, 고집인지 소신인지 한 번 되묻고 움직이세요.',
  겁재: '보증·동업·큰 지출은 조건을 서면으로 남기고 결정하세요.',
  식신: '재주를 하나 골라 꾸준히 내보이면 먹거리가 따라와요.',
  상관: '말을 아끼고 말보다 글로 남기면 다툼을 막아요.',
  편재: '들어오는 돈은 장부에 남기고, 큰 지출은 하루 두고 보세요.',
  정재: '수입과 지출을 꾸준히 적으면 알뜰한 재물이 쌓여요.',
  편관: '책임은 나누고, 큰 결정과 계약은 하루 두고 서면으로 확인하세요.',
  정관: '서류와 공식 절차를 깔끔히 챙기면 자리가 단단해져요.',
  편인: '생각만 쌓지 말고 배운 것을 하나씩 손으로 옮겨 보세요.',
  정인: '도움을 주는 사람의 조언을 적어 두고 하나씩 실천하세요.',
};

/** 받침에 맞춰 조사 붙이기 — '이/가', '은/는', '을/를', '과/와', '으로/로' */
function josaOf(word, pair) {
  const [a, b] = pair.split('/');
  const s = String(word || '');
  if (!s) return s + b;
  const code = s.charCodeAt(s.length - 1) - 0xac00;
  if (code < 0 || code > 11171) return s + b;
  const jong = code % 28;
  if (pair === '으로/로') return s + (jong && jong !== 8 ? a : b);
  return s + (jong ? a : b);
}

/** 대운 두 십성 → 쉬운 한 줄 (예: 편관·비견 → 밖의 압박이 세지만 내 힘으로 버티며 다지는 10년) */
function daewunPlain(g1, g2) {
  if (!g1 && !g2) return '';
  if (g1 && g1 === g2) return TEN_GOD_CHAPTER[g1] || '한 기운이 두 겹으로 오는 10년';
  const A = TEN_GOD_WORD[g1], B = TEN_GOD_WORD[g2];
  if (!A || !B) return '새 계절을 여는 10년';
  const t1 = TEN_GOD_TONE[g1] || 'good', t2 = TEN_GOD_TONE[g2] || 'good';
  if (t1 === 'good' && t2 === 'good') return `${A.stem}, ${B.end} 10년`;
  if (t1 === 'good' && t2 === 'watch') return `${josaOf(A.noun, '이/가')} ${A.rise}, ${josaOf(B.noun, '은/는')} 조심할 10년`;
  if (t1 === 'watch' && t2 === 'good') return `${A.but} ${B.inst} 버티며 다지는 10년`;
  return `${josaOf(A.noun, '과/와')} ${josaOf(B.noun, '이/가')} 겹치니, 한 박자 늦추고 다지는 10년`;
}

/** 대운 기둥과 원국(년·월·일·시) 사이의 합·충을 찾아 쉬운 한 줄로 */
function daewunRelationNote(dwRow, result) {
  const POS_B = { year: '년지', month: '월지', day: '일지', time: '시지' };
  const POS_S = { year: '년간', month: '월간', day: '일간', time: '시간' };
  const goodTypes = ['육합', '반합', '천간합'];
  const badTypes = ['충', '형', '파', '해', '천간충'];
  const good = [], bad = [];
  ['day', 'month', 'year', 'time'].forEach((k) => {
    const p = result.pillars[k];
    if (!p) return;
    (branchPairs(dwRow.pillar.branch, p.branch) || []).forEach((x) => {
      (badTypes.includes(x.type) ? bad : good).push(`${x.text}(${POS_B[k]})`);
    });
    (stemPairs(dwRow.pillar.stem, p.stem) || []).forEach((x) => {
      (badTypes.includes(x.type) ? bad : good).push(`${x.text}(${POS_S[k]})`);
    });
  });
  const g = [...new Set(good)], b = [...new Set(bad)];
  if (b.length && g.length) return `원국과 ${b.slice(0, 1).join(' · ')} — 부딪히는 자리, ${g.slice(0, 1).join(' · ')} — 이어지는 자리가 함께 있어요. 흔들리는 만큼 기회를 가려 받는 때예요.`;
  if (b.length) return `원국과 ${b.slice(0, 2).join(' · ')} — 부딪히는 자리가 있어 자리·관계가 흔들리기 쉬워요. 크게 벌이기보다 다지는 쪽이 편해요.`;
  if (g.length) return `원국과 ${g.slice(0, 2).join(' · ')} — 이어지는 자리가 있어 사람과 일이 부드럽게 풀려요.`;
  return '원국과 크게 부딪히는 자리가 없어 잔잔하게 흘러가는 때예요.';
}

/** 대운 위 3단 생애 card — 지나온 때 · 지금(강조) · 앞으로 오는 때 */
function renderDaewunLife(analysis, result) {
  const box = $('daewun-life');
  if (!box) return;
  const list = (analysis.daewun && analysis.daewun.list) || [];
  const idx = list.findIndex((d) => d.current);
  if (idx < 0) { box.innerHTML = ''; box.hidden = true; return; }
  box.hidden = false;
  const cur = list[idx];
  const prev = idx > 0 ? list[idx - 1] : null;
  const next = idx < list.length - 1 ? list[idx + 1] : null;
  const span = (r) => `${r.pillar.text} · 만 ${r.ageFrom}~${r.ageTo}세`;
  const plain = (r) => daewunPlain(r.stemTenGod, r.branchTenGod);
  const rel = (r) => daewunRelationNote(r, result);
  const watchGod = (r) => (TEN_GOD_TONE[r.stemTenGod] === 'watch' ? r.stemTenGod
    : (TEN_GOD_TONE[r.branchTenGod] === 'watch' ? r.branchTenGod : r.stemTenGod));
  let html = '';
  if (prev) {
    html += `<article class="lifechap lifechap--past" data-kind="past">
      <p class="lifechap__tag"><span>지나온 때</span><b>${escapeHtml(span(prev))}</b><em>${prev.yearFrom}~${prev.yearTo}년</em></p>
      <p class="lifechap__head">${escapeHtml(plain(prev))}</p>
      <p class="lifechap__body">${escapeHtml(rel(prev))}</p>
    </article>`;
  } else {
    html += `<article class="lifechap lifechap--past lifechap--edge" data-kind="past">
      <p class="lifechap__tag"><span>지나온 때</span><b>첫 번째 큰 계절</b></p>
      <p class="lifechap__body">이 대운이 태어나서 처음 지나는 큰 계절이라 그 앞의 대운은 없어요. 지금 이 첫 계절을 지나고 있어요.</p>
    </article>`;
  }
  html += `<article class="lifechap lifechap--now" data-kind="now">
    <p class="lifechap__tag"><span>지금</span><b>${escapeHtml(span(cur))}</b><em>${cur.yearFrom}~${cur.yearTo}년</em></p>
    <p class="lifechap__head">${escapeHtml(plain(cur))}</p>
    <p class="lifechap__body">${escapeHtml(rel(cur))}</p>
    <p class="lifechap__tip"><b>지금 당장 챙길 한 줄</b> ${escapeHtml(TEN_GOD_TIP[watchGod(cur)] || TEN_GOD_TIP[cur.stemTenGod] || '')}</p>
  </article>`;
  if (next) {
    html += `<article class="lifechap lifechap--next" data-kind="next">
      <p class="lifechap__tag"><span>앞으로 오는 때</span><b>${escapeHtml(span(next))}</b><em>${next.yearFrom}년부터</em></p>
      <p class="lifechap__head">${escapeHtml(plain(next))}</p>
      <p class="lifechap__body">${escapeHtml(rel(next))}</p>
    </article>`;
  } else {
    html += `<article class="lifechap lifechap--next lifechap--edge" data-kind="next">
      <p class="lifechap__tag"><span>앞으로 오는 때</span><b>표의 마지막 큰 계절</b></p>
      <p class="lifechap__body">지금 계절이 이 표의 마지막 대운이라, 다음 계절은 여기서 더 보여 드리지 않아요. 지금의 흐름을 차분히 이어 가세요.</p>
    </article>`;
  }
  box.innerHTML = html;
}

/** v88 — 대운·상세 맨 위 '전체 사주 총평' 카드: 일주·기질 → 신강약·용신 → 지금 대운 → 2027 → 평생 한 줄 */
function renderSoloTotal(ctx) {
  const headEl = $('solo-total-head');
  const listEl = $('solo-total-list');
  const finalEl = $('solo-total-final');
  if (!headEl || !listEl) return;
  const { result, analysis, seun, months } = ctx;
  const day = result.pillars.day;
  const profile = STEM_PROFILES[day.stem];
  const st = analysis.strength || {};
  const y = analysis.yongsin || {};
  const dw = analysis.daewun || {};
  const now = dw.current;
  /* v94.2 — 용신·기신 표기를 다른 영역과 같은 오행 글자(금·토 / 화·목)로 통일 */
  const yongTxt = (y.yongsin || []).join('·') || '—';
  const giTxt = (y.gisin || []).join('·') || '없음';
  const ilju = `${STEMS[day.stem]}${day.branchChar}일 · ${STEM_KO[day.stem]}${BRANCH_KO[day.branch]}일`;
  headEl.innerHTML = `<span class="total__ilju">${escapeHtml(ilju)}</span>`
    + `<span class="total__title">${escapeHtml(profile.title)} — ${escapeHtml(profile.subtitle)}</span>`;
  const items = [];
  /* v94 — 첫 문장만 잘라 보여 주던 '내 일주·기질'(약 60자)을 일간 해설 전체(네 문장, 약 230자)로 넓혔다. */
  items.push({ k: '내 일주·기질', t: `${profile.text}` });
  items.push({ k: '신강·신약·용신',
    t: `${STRENGTH_PLAIN[st.verdict] || st.verdict || ''} ${st.supportPct}% — 힘이 되는 기운은 ${yongTxt}, 조심할 기운은 ${giTxt}이에요. ${y.why || ''}`.trim() });
  if (now) {
    items.push({ k: '지금 대운',
      t: `${now.pillar.text} 대운(만 ${now.ageFrom}~${now.ageTo}세, ${now.yearFrom}~${now.yearTo}년) — ${daewunPlain(now.stemTenGod, now.branchTenGod)}. (${now.stemTenGod}·${now.branchTenGod})` });
  }
  const ym = (months || []).filter((m) => m.year === seun.year);
  const ranked = ym.slice().sort((a, b) => (b.score - a.score) || (a.month - b.month));
  const best = ranked.filter((m) => m.grade === '상');
  const good = (best.length ? best : ranked.slice(0, 2)).slice(0, 3);
  const caution = ym.filter((m) => m.grade === '주의');
  let y2027 = `${seun.year} ${seun.pillar.text}년 — ${TEN_GOD_PLAIN[seun.stemTenGod] || seun.stemTenGod} · ${TEN_GOD_PLAIN[seun.branchTenGod] || seun.branchTenGod} (${seun.stemTenGod}·${seun.branchTenGod})의 해`;
  if (seun.isBenmyeong) y2027 += ' · 태어난 해와 같은 간지가 돌아오는 본명년';
  if (good.length) y2027 += `. 좋은 달은 ${good.map((m) => `${m.month}월`).join('·')}`;
  if (caution.length) y2027 += `, 조심할 달은 ${caution.map((m) => `${m.month}월`).join('·')}`;
  y2027 += '.';
  items.push({ k: '2027 정미년', t: y2027 });
  listEl.innerHTML = items.map((it) => `<li><b>${escapeHtml(it.k)}</b><p>${escapeHtml(it.t)}</p></li>`).join('');
  if (finalEl) {
    const dir = dw.forward ? '순행' : '역행';
    const verdictPhrase = st.verdict === '신약' ? '섬세하지만 끝맺음이 야무진'
      : (st.verdict === '신강' ? '힘이 넘쳐 밖으로 펼칠수록 빛나는' : '기운이 고르게 잡혀 균형을 지키는');
    finalEl.textContent = `${STEM_KO[day.stem]}${BRANCH_KO[day.branch]}일은 ${verdictPhrase} 사람이에요. ${yongTxt} 기운을 평생의 버팀목으로 두고, ${dw.startAge}세부터 ${dir}으로 흐르는 큰 계절을 따라가면 돼요.`;
  }
}

/* ---------------- 재물운 · 건강운 · 연애 · 직업 · 귀인 카드 ---------------- */

function renderFacts(el, facts) {
  el.innerHTML = '';
  facts.forEach((fact) => {
    const row = document.createElement('div');
    row.className = 'facts__row';
    row.innerHTML = `<dt class="facts__label">${escapeHtml(fact.label)}</dt>
      <dd class="facts__value">${escapeHtml(fact.value)}</dd>`;
    el.appendChild(row);
  });
}

/** 곁에 두면 좋은 띠를 한눈에 보이는 칩으로 */
function renderCompanionChips(companion) {
  const el = $('companion-chips');
  if (!el) return;
  el.innerHTML = '';
  const seen = new Set();
  const add = (animal, kind) => {
    if (!animal || seen.has(animal)) return;
    seen.add(animal);
    const span = document.createElement('span');
    const cls = kind === 'avoid' ? ' chip--avoid' : (kind === 'mixed' ? ' chip--mixed' : '');
    span.className = `chip chip--zodiac${cls}`;
    span.textContent = `${animal}띠`;
    if (kind === 'mixed') span.title = '용신·합이면서 충·형도 걸린 양면의 띠';
    el.appendChild(span);
  };
  /* v90 — 띠 3단 분류: 잘 맞는 띠(good) · 도움과 부딪힘이 함께 오는 띠(mixed) · 거리를 둘 띠(avoid).
     충·형이 걸린 띠는 편한 띠 칩에서 빼고 '양면'(mixed) 칩으로 따로 표시한다. */
  const tiers = companion.tiers || { good: companion.good || [], mixed: companion.mixed || [], caution: companion.caution || [] };
  (tiers.good || []).forEach((g) => add(g.animal, 'good'));
  (tiers.mixed || []).forEach((m) => add(m.animal, 'mixed'));
  (tiers.caution || []).forEach((c) => add(c.animal, 'avoid'));
}

/* ---------------- 사주의 뼈대 ---------------- */

const GROUP_ORDER = ['비겁', '식상', '재성', '관성', '인성'];
const GROUP_NOTE = {
  비겁: '내 힘',
  식상: '재주',
  재성: '돈',
  관성: '책임',
  인성: '도움',
};
const STRENGTH_PLAIN = {
  신강: '든든한 편(신강)',
  중화: '고른 편(중화)',
  신약: '섬세한 편(신약)',
};
const GROUP_PLAIN = {
  비겁: '내 힘으로 서는',
  식상: '표현하고 만들어 내는',
  재성: '돈과 사람을 움직이는',
  관성: '자리와 책임을 지키는',
  인성: '배우고 채우는',
};

function renderStructure(ctx) {
  const { analysis, result } = ctx;
  const tg = analysis.tenGodCounts;
  const maxCount = Math.max(...Object.values(tg));

  const chipsEl = $('ten-god-chips');
  chipsEl.innerHTML = '';
  GROUP_ORDER.forEach((group) => {
    const count = tg[group];
    const span = document.createElement('span');
    span.className = `chip${count === maxCount && count > 0 ? ' chip--strong' : ''}${count === 0 ? ' chip--weak' : ''}`;
    span.innerHTML = `${GROUP_NOTE[group]} <b>${count}</b> <em>${group}</em>`;
    chipsEl.appendChild(span);
  });

  const many = GROUP_ORDER.filter((g) => tg[g] === maxCount && maxCount > 0);
  const few = GROUP_ORDER.filter((g) => tg[g] === Math.min(...Object.values(tg)));
  $('ten-god-note').textContent =
    `${GROUP_PLAIN[many[0]]} 기운이 가장 넉넉하고 ${GROUP_PLAIN[few[0]]} 기운이 가장 적어요. `
    + `내 중심 기운(일간)의 힘은 ${STRENGTH_PLAIN[analysis.strength.verdict] || analysis.strength.verdict} ${analysis.strength.supportPct}%이고, `
    + `나를 살려 주는 균형 기운(용신)은 ${analysis.yongsin.yongsin.join('·')}, 조금 덜 쓰면 좋은 기운(기신)은 ${analysis.yongsin.gisin.join('·') || '없음'}이에요. `
    + analysis.yongsin.note;

  // 신살
  const shenshaEl = $('shensha');
  shenshaEl.innerHTML = '';
  const shensha = buildShenshaList(analysis);
  if (!shensha.length) {
    shenshaEl.innerHTML = '<li>기준이 되는 신살은 없습니다. 신살이 없으면 사주가 단순하고 곧게 간다는 뜻입니다.</li>';
  } else {
    shensha.forEach((s) => {
      const li = document.createElement('li');
      li.innerHTML = (s.plain
          ? `<span class="shensha__plain">${escapeHtml(s.plain)}</span><span class="shensha__at">${escapeHtml(s.name)} · ${escapeHtml(s.at)}</span>`
          : `<span class="shensha__name">${escapeHtml(s.name)}</span><span class="shensha__at">${escapeHtml(s.at)}</span>`)
        + `<br>`
        + `<span class="shensha__text">${escapeHtml(s.text)}</span>`;
      shenshaEl.appendChild(li);
    });
  }

  // 대운
  const rows = buildDaewunRows(analysis.daewun);
  const now = analysis.daewun.current;
  const dir = analysis.daewun.forward ? '순행' : '역행';
  const genderNote = (ctx.gender === 'male' || ctx.gender === 'female')
    ? '' : ` 참고용 — ${GENDER_UNKNOWN_NOTE}`;
  $('daewun-note').textContent = (now
    ? `인생의 큰 계절(대운)은 ${dir}이라 ${analysis.daewun.startAge}세에 첫 계절이 들어와 10년마다 바뀝니다. `
      + `지금은 ${now.pillar.text} 대운(만 ${now.ageFrom}~${now.ageTo}세, ${now.yearFrom}~${now.yearTo}년) — `
      + `${TEN_GOD_PLAIN[now.stemTenGod] || now.stemTenGod} · ${TEN_GOD_PLAIN[now.branchTenGod] || now.branchTenGod}의 때입니다`
      + ` (${now.stemTenGod}·${now.branchTenGod}).`
    : `인생의 큰 계절(대운)은 ${dir}으로 흐릅니다.`) + genderNote;
  renderDaewunLife(analysis, result);
  const daewunEl = $('daewun');
  daewunEl.innerHTML = '';
  const dwList = (analysis.daewun && analysis.daewun.list) || [];
  const curIdx = dwList.findIndex((d) => d.current);
  rows.forEach((r, idx) => {
    const isNow = !!r.current;
    const isNext = curIdx >= 0 && idx === curIdx + 1;
    const src = dwList[idx];
    const plain = src ? daewunPlain(src.stemTenGod, src.branchTenGod) : '';
    const div = document.createElement('div');
    div.className = `daewun__row${isNow ? ' daewun__row--now' : ''}${isNext ? ' daewun__row--next' : ''}`;
    if (src) { div.dataset.stemGod = src.stemTenGod; div.dataset.branchGod = src.branchTenGod; }
    div.innerHTML = `<div class="daewun__top">
        <span class="daewun__pillar">${escapeHtml(r.pillar)}</span>
        <span class="daewun__ages">· ${escapeHtml(r.ages)}</span>
        ${isNow ? '<span class="daewun__pill daewun__pill--now">지금</span>' : (isNext ? '<span class="daewun__pill">다음</span>' : '')}
        <span class="daewun__gods">(${escapeHtml(src ? `${src.stemTenGod}·${src.branchTenGod}` : r.gods)})</span>
      </div>
      <p class="daewun__plain">${escapeHtml(plain)}</p>`;
    daewunEl.appendChild(div);
  });

  // 합과 충 — 삼합·방합·천간합(화)·육합·충을 먼저, 형·파·해까지 한 목록으로
  const relEl = $('relations');
  relEl.innerHTML = '';
  const combos = (analysis.combinations && analysis.combinations.summary) || [];
  const relList = combos.length ? combos : analysis.relations;
  if (!relList.length) {
    relEl.innerHTML = '<li>여덟 글자 사이에 특별한 합이나 충이 없습니다. 곧고 단순한 구조입니다.</li>';
  } else {
    relList.forEach((r) => {
      const li = document.createElement('li');
      const elNote = (r.element && ['천간합', '삼합', '방합', '반합'].includes(r.type)) ? ` → ${r.element} 기운` : '';
      li.innerHTML = `<b>${escapeHtml(r.text)}</b>${escapeHtml(elNote)} (${escapeHtml(r.where)}) — `
        + `<span>${escapeHtml(REL_MEANING[r.type] || '')}</span>`;
      relEl.appendChild(li);
    });
  }
}

/* ---------------- 근묘화실 · 직업 적성 · 왕상휴수 · 육친궁 ---------------- */

const PHASE_POS_KO = { year: '년주', month: '월주', day: '일주', time: '시주' };

function renderAgePhases(agePhases) {
  const el = $('age-phases');
  if (!el || !agePhases) return;
  el.innerHTML = '';
  /* v90 — 네 기둥(년주·월주·일주·시주)을 어린 시절(집안 분위기) · 부모님과 청년기 ·
     나와 배우자(중년) · 자식과 말년으로 직접 유추한다. 십성 이름은 머리줄 괄호 (편관·편인)에만
     작게 두고, 본문은 일상어만 쓴다. 시각을 모를 때는 말년기(시주) 칸 안 한 문장으로 끝낸다. */
  agePhases.phases.forEach((p) => {
    const div = document.createElement('div');
    div.className = `phase${p.empty ? ' phase--empty' : ''}`;
    const label = `${p.name}(${p.ages})`;
    const head = p.empty
      ? `${PHASE_POS_KO[p.key]} · 시각 모름`
      : `${p.pillarText} <em>(${p.stemTenGod}·${p.branchTenGod})</em> · ${PHASE_POS_KO[p.key]}${p.theme ? ` · ${p.theme}` : ''}`;
    const emptyText = p.plain || '태어난 시각을 몰라 이 시절은 비워 두고, 말년의 결실은 지금 지나는 대운(큰 계절)으로 대신 봐요.';
    const text = p.empty
      ? `${label}: ${emptyText}`
      : `${label}: ${p.plain}${p.rel ? ` ${p.rel}` : ''}`;
    div.innerHTML = `
      <span class="phase__badge">${escapeHtml(p.name)}<em>${escapeHtml(p.ages)}</em></span>
      <div class="phase__body">
        <p class="phase__head">${head}</p>
        <p class="phase__text">${escapeHtml(text)}</p>
      </div>`;
    el.appendChild(div);
  });
}

function renderJobType(jobType) {
  const el = $('job-type');
  const factsEl = $('job-type-facts');
  if (!el || !jobType) return;
  el.innerHTML = '';
  jobType.patterns.forEach((p) => {
    const row = document.createElement('div');
    row.className = `jt${p.key === jobType.primary.key ? ' jt--primary' : ''}`;
    row.innerHTML = `
      <span class="jt__name">${escapeHtml(p.name)}<em>${escapeHtml(p.hanja)}</em></span>
      <span class="jt__bar"><span class="jt__fill" style="width:${p.share}%"></span></span>
      <span class="jt__pct">${p.share}%</span>`;
    el.appendChild(row);
  });
  const p = jobType.primary;
  const s = jobType.secondary;
  const facts = [
    { label: '일의 그릇', value: `${jobType.patterns.map((x) => `${x.name} ${x.share}%`).join(' · ')} — ${p.summary}입니다.` },
  ];
  if (p.reasons.length) facts.push({ label: `${p.name}으로 힘이 실리는 까닭`, value: `${p.reasons.map((r) => `${r}.`).join(' ')}` });
  facts.push({
    label: '어울리는 일의 방향',
    value: `${p.jobs}${jobType.mixed ? ` / ${s.jobs}` : ''} 쪽이 결에 맞습니다. 지금 하는 일이 다르더라도, 일하는 방식을 이 결로 바꾸면 훨씬 덜 지칩니다.`,
  });
  if (jobType.mixed) {
    facts.push({ label: '겸하는 형', value: `${s.name}(${s.share}%)도 거의 같은 무게입니다. ${p.name}의 틀 안에서 ${s.name}의 일을 맡는 자리가 가장 잘 맞습니다.` });
  }
  facts.push({ label: '일에서 조심할 자리', value: p.watch });
  renderFacts(factsEl, facts);
}

function renderSeasonState(seasonState) {
  const el = $('season-states');
  const factsEl = $('season-facts');
  if (!el || !seasonState) return;
  el.innerHTML = '';
  seasonState.items.forEach((i) => {
    const row = document.createElement('div');
    row.className = `season-row season-row--${i.tone}`;
    row.innerHTML = `
      <span class="season-row__el el--${i.element}">${i.element}</span>
      <span class="season-row__state">${i.state} <em>${i.hanja}</em> · ${escapeHtml(i.plain)}</span>
      <span class="season-row__count">${i.count}개</span>`;
    el.appendChild(row);
  });
  $('season-note').textContent = seasonState.note;

  const facts = [];
  facts.push({
    label: '태어난 달의 계절',
    value: `${seasonState.monthBranchChar}(${seasonState.monthBranchKo})월 — ${seasonState.seasonName}에 태어나 ${seasonState.seasonElement} 기운이 계절의 주인이 되는 때입니다.`,
  });
  if (seasonState.excess.length) {
    facts.push({
      label: '넘치는 기운',
      value: `${seasonState.excess.map((i) => `${i.element} ${i.state} ${i.count}개`).join('·')} — 계절을 만나 힘이 넘치는 때예요. 이 기운을 밖으로 써 내는 일(땀 흘리기·말하기·만들기)로 풀어 주세요. 쌓아 두면 기운이 무겁게 가라앉아요.`,
    });
  }
  if (seasonState.weak.length) {
    facts.push({
      label: '기운이 약한 곳',
      value: `${seasonState.weak.map((i) => `${i.element} ${i.state} ${i.count}개`).join('·')} — 계절에 눌리거나 갇힌 기운입니다. 이 기운은 생활 습관과 주변 사람, 충분한 휴식과 수분으로 채워 주시면 좋아요.`,
    });
  }
  if (!seasonState.excess.length && !seasonState.weak.length) {
    facts.push({
      label: '오행의 균형',
      value: '크게 넘치거나 눌린 기운이 없어 계절의 흔들림을 무난히 넘기는 편입니다. 계절의 주인인 기운을 밖으로 써 내는 일을 꾸준히 두시면 좋아요.',
    });
  }
  renderFacts(factsEl, facts);
}

function renderFamilyPalaces(familyPalaces) {
  const el = $('family-palaces');
  if (!el || !familyPalaces) return;
  el.innerHTML = '';
  familyPalaces.palaces.forEach((p) => {
    const div = document.createElement('div');
    div.className = `phase${p.empty ? ' phase--empty' : ''}`;
    const head = p.empty
      ? `${p.hanja} · ${p.members} — 시각 모름`
      : `${p.char}(${p.ko}·${p.animal}띠) <em>${p.tenGod}·${p.group}</em> — ${p.members}`;
    const rel = p.empty || !p.relations.length
      ? ''
      : `<span class="phase__rel">${p.relations.map((r) => `${escapeHtml(r.text)}`).join(' · ')}</span>`;
    div.innerHTML = `
      <span class="phase__badge">${escapeHtml(p.name.replace(' 자리', ''))}<em>${escapeHtml(p.hanja)}</em></span>
      <div class="phase__body">
        <p class="phase__head">${head}</p>
        <p class="phase__text">${escapeHtml(p.empty ? '태어난 시각을 몰라 자녀 자리는 비어 있습니다. 시주를 넣으면 채워집니다.' : p.plain)}</p>
        ${rel}
      </div>`;
    el.appendChild(div);
  });
  $('family-note').textContent = familyPalaces.note;
}

/* ---------------- 월별 운세 ---------------- */

/* 이번 달부터 열두 달 — 해가 바뀌어도 이번 달이 빠지지 않게 두 해의 월운을 이어 붙인다.
   (예전에는 다음 해 1월부터 12월만 보여 12월의 이번 달이 빠졌다) */
function rollingMonths(result) {
  const y = NOW.getFullYear();
  const m = NOW.getMonth() + 1;
  const all = computeMonthly(result, y).concat(computeMonthly(result, y + 1));
  const start = all.findIndex((item) => item.year === y && item.month === m);
  return all.slice(start < 0 ? 0 : start, (start < 0 ? 0 : start) + 12);
}

function renderMonths(ctx) {
  const { months, seun } = ctx;
  const eyebrow = $('months-eyebrow');
  if (eyebrow) {
    const from = months[0];
    eyebrow.textContent = (from && months.length
      ? `${from.year}년 ${from.month}월부터 ${months[months.length - 1].year}년 ${months[months.length - 1].month}월 · ` : '')
      + `${seun.year}년 세운 ${seun.pillar.text}年`;
  }
  const lead = $('seun-summary');
  const benmyeong = seun.isBenmyeong
    ? ` 태어난 해와 같은 간지가 다시 돌아오는 본명년(本命年)이라, 이제껏 쌓아 온 것이 그대로 드러나는 해입니다.`
    : '';
  lead.textContent = `${seun.year}년은 ${seun.pillar.text}년 — ${seun.stemTenGod}이 하늘에, ${seun.branchTenGod}이 땅에 걸린 해입니다.${benmyeong}`
    + ` (${ctx.name || '선생님'} 만 ${seun.age}세)`;

  const wrap = $('months');
  wrap.innerHTML = '';
  months.forEach((m) => {
    const actions = monthActions(m);
    const relLine = m.relations.length ? m.relations.map((r) => r.text).join('·') : '특별한 합충 없음';
    const details = document.createElement('details');
    details.className = 'month';
    details.dataset.month = String(m.month);
    details.innerHTML = `
      <summary>
        <span class="month__head">
          <span class="month__no">${m.year}년 ${m.month}월</span>
          <span class="month__ganji">${m.pillar.text}</span>
          <span class="month__line">${escapeHtml(`${m.stemTenGod}·${m.branchTenGod} · ${relLine}`)}</span>
        </span>
        <span class="grade grade--${m.grade}">${m.grade}</span>
      </summary>
      <div class="month__body">
        <p class="month__period">${m.period.from.month}월 ${m.period.from.day}일 ~ ${m.period.to.month}월 ${m.period.to.day}일</p>
        <p class="month__advice" data-advice>${escapeHtml(defaultMonthText(m))}</p>
        <div class="month__actions">
          ${actions.goodFor.length ? `<p class="month__act month__act--good"><b>하기 좋은 일</b>${escapeHtml(actions.goodFor.join(' · '))}</p>` : ''}
          ${actions.avoid.length ? `<p class="month__act month__act--bad"><b>하루쯤 미뤄 두면 좋은 일</b>${escapeHtml(actions.avoid.join(' · '))}</p>` : ''}
        </div>
      </div>`;
    wrap.appendChild(details);
  });
  // 이번 달 카드를 펼쳐 둔다.
  const firstOpen = months[0];
  const first = wrap.querySelector(`.month[data-month="${firstOpen.month}"]`);
  if (first) first.open = true;
}

function koreanWaGwa(word) {
  /* 받침에 따라 와/과 — '겁재과' 같은 조사 오류를 막는다. */
  const last = String(word || '').trim().slice(-1);
  const code = last.charCodeAt(0);
  if (code < 0xac00 || code > 0xd7a3) return '와';
  return (code - 0xac00) % 28 === 0 ? '와' : '과';
}

function defaultMonthText(m) {
  const rel = m.relations.filter((r) => ['충', '형', '파', '해'].includes(r.type));
  const relText = rel.length ? rel.map((r) => r.text).join(', ') + '이 걸려 있습니다.' : '사주와 부딪히는 자리는 없습니다.';
  return `${m.pillar.text}月은 ${m.stemTenGod}${koreanWaGwa(m.stemTenGod)} ${m.branchTenGod}이 함께 오는 달입니다. ${relText}`;
}

/* ---------------- 좋은 날 · 조심할 날 ---------------- */

function gradeClass(grade) {
  if (grade === '길') return 'good';
  if (grade === '조금 좋음') return 'soft';
  if (grade === '조심') return 'bad';
  if (grade === '약간 주의') return 'softbad';
  return '';
}

function gradeBadge(grade) {
  if (grade === '길' || grade === '조금 좋음') return 'good';
  if (grade === '조심') return 'bad';
  return 'neutral';
}

function renderDays(ctx) {
  const { days } = ctx;
  const first = days.days[0].date;
  const last = days.days[days.days.length - 1].date;
  $('days-range').textContent = `${first.year}년 ${first.month}월 ${first.day}일 ~ ${last.year}년 ${last.month}월 ${last.day}일, `
    + '내 일진(日辰)과 사주의 지지가 어떻게 만나는지로 봅니다.';

  // 달력 두 장
  const wrap = $('calendar-wrap');
  wrap.innerHTML = '';
  const monthKeys = [];
  days.days.forEach((d) => {
    const key = `${d.date.year}-${d.date.month}`;
    if (!monthKeys.includes(key)) monthKeys.push(key);
  });
  monthKeys.forEach((key) => {
    const [year, month] = key.split('-').map(Number);
    wrap.appendChild(buildCalendar(year, month, days.days));
  });

  const fill = (el, list, emptyText) => {
    el.innerHTML = '';
    if (!list.length) {
      el.innerHTML = `<p class="day__reason">${emptyText}</p>`;
      return;
    }
    list.forEach((d) => {
      const details = document.createElement('details');
      details.className = 'day';
      const wd = WEEKDAYS[new Date(Date.UTC(d.date.year, d.date.month - 1, d.date.day)).getUTCDay()];
      details.innerHTML = `
        <summary>
          <span class="day__date">${d.date.month}월 ${d.date.day}일 <em>(${wd}) ${d.ganji}</em></span>
          <span class="grade grade--${gradeBadge(d.grade)}">${escapeHtml(d.level)}</span>
          <span class="day__reason">${escapeHtml(d.reasons[0] || '')}</span>
        </summary>
        <div class="day__body">
          <ul class="day__reasons">${d.reasons.map((r) => `<li>${escapeHtml(r)}</li>`).join('')}</ul>
          <div class="month__actions">
            ${d.good.length ? `<p class="month__act month__act--good"><b>하기 좋은 일</b>${escapeHtml(d.good.join(' · '))}</p>` : ''}
            ${d.avoid.length ? `<p class="month__act month__act--bad"><b>하루쯤 미뤄 두면 좋은 일</b>${escapeHtml(d.avoid.join(' · '))}</p>` : ''}
          </div>
        </div>`;
      el.appendChild(details);
    });
  };

  const goodList = [
    ...days.good,
    ...days.softGood.sort((a, b) => b.score - a.score).slice(0, 4),
  ].sort((a, b) => (a.date.year - b.date.year) || (a.date.month - b.date.month) || (a.date.day - b.date.day));
  const badList = [
    ...days.caution,
    ...days.softBad.sort((a, b) => a.score - b.score).slice(0, 3),
  ].sort((a, b) => (a.date.year - b.date.year) || (a.date.month - b.date.month) || (a.date.day - b.date.day));

  fill($('days-good'), goodList, '이 기간에는 크게 길한 날이 없어요. 평범한 날 중에서 마음이 편한 날을 골라 보세요.');
  fill($('days-bad'), badList, '이 기간에는 크게 조심할 날이 없어요. 마음 편히 지내셔도 괜찮습니다.');

  // 달력에서 날짜를 누르면 그날의 이유를 펼쳐 보여 준다.
  wrap.onclick = (event) => {
    const btn = event.target.closest('[data-day]');
    if (!btn) return;
    const [y, mo, da] = btn.dataset.day.split('-').map(Number);
    const found = days.days.find((d) => d.date.year === y && d.date.month === mo && d.date.day === da);
    if (!found) return;
    wrap.querySelectorAll('.cal__cell--picked').forEach((el) => el.classList.remove('cal__cell--picked'));
    btn.classList.add('cal__cell--picked');
    showDayDetail(found);
  };
}

function showDayDetail(d) {
  const box = $('day-detail');
  const wd = WEEKDAYS[new Date(Date.UTC(d.date.year, d.date.month - 1, d.date.day)).getUTCDay()];
  box.hidden = false;
  box.innerHTML = `
    <p class="day-detail__date">${d.date.month}월 ${d.date.day}일 (${wd}) · ${d.ganji} — ${escapeHtml(d.level)}</p>
    <p class="day-detail__meta">천간 ${d.stemTenGod} · 지지 ${d.branchTenGod}</p>
    <ul class="day__reasons">${d.reasons.map((r) => `<li>${escapeHtml(r)}</li>`).join('')}</ul>
    <div class="month__actions">
      ${d.good.length ? `<p class="month__act month__act--good"><b>하기 좋은 일</b>${escapeHtml(d.good.join(' · '))}</p>` : ''}
      ${d.avoid.length ? `<p class="month__act month__act--bad"><b>하루쯤 미뤄 두면 좋은 일</b>${escapeHtml(d.avoid.join(' · '))}</p>` : ''}
    </div>`;
  if (box.scrollIntoView) box.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
}

function buildCalendar(year, month, allDays) {
  const box = document.createElement('div');
  box.className = 'cal';
  const byDate = new Map();
  allDays.forEach((d) => {
    if (d.date.year === year && d.date.month === month) byDate.set(d.date.day, d);
  });
  const firstDow = new Date(Date.UTC(year, month - 1, 1)).getUTCDay();
  const lastDay = new Date(Date.UTC(year, month, 0)).getUTCDate();
  const todayKey = `${NOW.getFullYear()}-${NOW.getMonth() + 1}-${NOW.getDate()}`;

  let cells = '';
  for (let i = 0; i < 7; i += 1) {
    cells += `<div class="cal__dow${i === 0 ? ' cal__dow--sun' : ''}">${WEEKDAYS[i]}</div>`;
  }
  for (let i = 0; i < firstDow; i += 1) cells += '<div class="cal__cell cal__cell--empty"></div>';
  for (let d = 1; d <= lastDay; d += 1) {
    const info = byDate.get(d);
    const dow = new Date(Date.UTC(year, month - 1, d)).getUTCDay();
    const cls = ['cal__cell'];
    if (dow === 0) cls.push('cal__cell--sun');
    if (dow === 6) cls.push('cal__cell--sat');
    if (info) {
      const g = gradeClass(info.grade);
      if (g === 'good') cls.push('cal__cell--good');
      else if (g === 'bad') cls.push('cal__cell--bad');
      else if (g === 'soft') cls.push('cal__cell--soft');
      else if (g === 'softbad') cls.push('cal__cell--soft');
    }
    if (`${year}-${month}-${d}` === todayKey) cls.push('cal__cell--today');
    const key = `${year}-${month}-${d}`;
    if (info) {
      cells += `<button type="button" class="${cls.join(' ')}" data-day="${key}" aria-label="${month}월 ${d}일 ${info.ganji} ${info.level}">${d}</button>`;
    } else {
      cells += `<div class="${cls.join(' ')}">${d}</div>`;
    }
  }
  box.innerHTML = `<p class="cal__title">${year}년 ${month}월</p><div class="cal__grid">${cells}</div>`;
  return box;
}

/* ---------------- AI 풀이 ---------------- */

function setLoading(el, text) {
  el.innerHTML = `<div class="ai-loading"><span class="spinner"></span><span>${escapeHtml(text)}</span></div>`;
}

function fillSections(reading, sample, live = true) {
  const byKey = {};
  (reading.sections || []).forEach((s) => { byKey[s.key] = s; });
  const sampleByKey = {};
  ((sample && sample.sections) || []).forEach((s) => { sampleByKey[s.key] = s; });

  const put = (el, section) => {
    if (!el) return;
    el.innerHTML = '';
    el.classList.toggle('fortune__ai--sample', !live && Boolean(section));
    if (!section || !section.body) return;
    const p = document.createElement('p');
    p.textContent = section.body;
    el.appendChild(p);
  };

  // 평생의 큰 흐름은 따로 감싸 문단 제목 없이 보여 준다.
  const lifetimeEl = $('lifetime-body');
  const lifetime = byKey.lifetime || sampleByKey.lifetime;
  if (lifetimeEl) {
    lifetimeEl.innerHTML = '';
    if (lifetime && lifetime.body) {
      const block = document.createElement('div');
      block.className = 'ai-block';
      const p = document.createElement('p');
      p.className = 'ai-block__body';
      p.textContent = lifetime.body;
      block.appendChild(p);
      lifetimeEl.appendChild(block);
    }
  }

  put($('wealth-ai'), byKey.wealth || sampleByKey.wealth);
  put($('health-ai'), byKey.health || sampleByKey.health);
  put($('love-ai'), byKey.love || sampleByKey.love);
  put($('career-ai'), byKey.career || sampleByKey.career);
  put($('companion-ai'), byKey.companion || sampleByKey.companion);
}

function applyMonths(reading) {
  const list = reading.months || [];
  if (!list.length) return;
  list.forEach((item) => {
    const box = document.querySelector(`.month[data-month="${item.month}"] [data-advice]`);
    if (!box) return;
    const text = [item.advice, item.summary && !item.advice ? item.summary : ''].filter(Boolean).join(' ');
    if (text) box.textContent = text;
  });
}

async function requestReading(ctx) {
  const badge = $('ai-badge');
  const note = $('ai-note');

  badge.textContent = 'AI가 쓰는 중';
  badge.classList.remove('badge--live', 'badge--sample');
  note.textContent = '여덟 글자와 십성, 대운과 세운을 함께 놓고 재물·건강·연애·직업·귀인까지 풀고 있습니다. 40초쯤 걸립니다.';
  setLoading($('lifetime-body'), '평생의 큰 흐름을 쓰고 있습니다…');
  setLoading($('wealth-ai'), '재물운을 쓰고 있습니다…');
  setLoading($('health-ai'), '건강운을 쓰고 있습니다…');
  setLoading($('love-ai'), '연애·배우자운을 쓰고 있습니다…');
  setLoading($('career-ai'), '맞는 직업과 진급운을 쓰고 있습니다…');
  setLoading($('companion-ai'), '곁에 두면 좋은 사람을 쓰고 있습니다…');

  const payload = buildPayload(ctx);
  const sample = buildSampleReading({
    result: ctx.result,
    analysis: ctx.analysis,
    seun: ctx.seun,
    months: ctx.months,
    love: ctx.love,
    career: ctx.career,
    companion: ctx.companion,
  });

  let reading = null;
  try {
    const res = await fetch('api/saju', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    if (res.ok) {
      const data = await res.json();
      if (data && Array.isArray(data.sections) && data.sections.length) reading = data;
    }
  } catch (error) {
    reading = null; // 미리보기(정적 호스팅)에서는 서버가 없다. 아래 샘플로 넘어간다.
  }

  if (reading && reading.sections) {
    badge.textContent = 'AI가 쓴 실시간 풀이';
    badge.classList.remove('badge--sample');
    badge.classList.add('badge--live');
    note.textContent = '방금 AI가 새로 쓴 풀이입니다. 여덟 글자·십성·합충·대운·세운이 근거이고, 사람마다 사주가 달라 풀이도 달라집니다.';
    fillSections(reading, sample);
    applyMonths(reading);
    return;
  }

  // 샘플 풀이
  badge.textContent = '예시 문장으로 보는 중';
  badge.classList.remove('badge--live');
  badge.classList.add('badge--sample');
  note.textContent = '지금은 AI가 새로 쓴 글이 아니라, 미리 준비해 둔 예시 문장입니다. 사주 계산은 정확하지만 글은 예시예요. 잠시 뒤 다시 보시면 AI가 쓴 풀이로 바뀝니다.';
  fillSections(sample, sample, false);
  applyMonths(sample);
}

function sajuPayload(result, analysis) {
  const keys = ['year', 'month', 'day', 'time'];
  const posKo = { year: '년', month: '월', day: '일', time: '시' };
  const comb = analysis.combinations || {};
  return {
    pillarsText: keys.filter((k) => result.pillars[k])
      .map((k) => `${posKo[k]} ${result.pillars[k].text}`).join(' / '),
    pillars: keys.filter((k) => result.pillars[k]).map((k) => ({
      position: k,
      text: result.pillars[k].text,
      stem: result.pillars[k].stemChar,
      branch: result.pillars[k].branchChar,
      stemElement: result.pillars[k].stemElement,
      branchElement: result.pillars[k].branchElement,
      stemTenGod: analysis.tenGods[k].stem,
      branchTenGod: analysis.tenGods[k].branch,
    })),
    elements: result.elements,
    elementsPct: elementPercentages(result.elements).percents,
    dayMaster: result.dayMaster,
    dayMasterElement: result.dayMasterElement,
    tenGodCounts: analysis.tenGodCounts,
    strength: {
      verdict: analysis.strength.verdict,
      supportPct: analysis.strength.supportPct,
      supportElements: analysis.strength.supportElements,
      drainElements: analysis.strength.drainElements,
      season: analysis.strength.season,
      monthElement: analysis.strength.monthElement,
      monthBranch: analysis.strength.monthBranch,
      factors: analysis.strength.factors || null,
      summary: analysis.strength.summary || '',
    },
    yongsin: { ...analysis.yongsin, places: yongsinPlaces(analysis.yongsin) },
    combinations: {
      summary: (comb.summary || []).map((c) => ({
        type: c.type, text: c.text, where: c.where, element: c.element || '', tone: c.tone || '',
      })),
      samhap: (comb.samhap || []).map((c) => ({ text: c.text, element: c.element, where: c.where })),
      banghap: (comb.banghap || []).map((c) => ({ text: c.text, element: c.element, where: c.where })),
      stemHaps: (comb.stemHaps || []).map((c) => ({ text: c.text, element: c.element, where: c.where })),
      yukhap: (comb.yukhap || []).map((c) => ({ text: c.text, where: c.where })),
      chung: (comb.chung || []).map((c) => ({ text: c.text, where: c.where })),
    },
    shensha: analysis.shensha.map((s) => ({
      name: s.name,
      at: s.bases
        ? s.bases.map((b) => `${b.label} ${b.chars}${b.hits.length ? `(${b.hits.join('·')})` : ''}`).join(' / ')
        : s.at.join('·'),
      text: s.text,
    })),
    agePhases: analysis.agePhases.phases.map((p) => ({
      key: p.key, name: p.name, hanja: p.hanja, period: p.period, ages: p.ages, scope: p.scope,
      pillarText: p.pillarText, stemTenGod: p.stemTenGod, branchTenGod: p.branchTenGod,
      group: p.group, animal: p.animal, plain: p.plain, rel: p.rel || '', empty: p.empty,
    })),
    jobType: {
      patterns: analysis.jobType.patterns.map((p) => ({
        key: p.key, name: p.name, hanja: p.hanja, share: p.share, summary: p.summary, jobs: p.jobs,
      })),
      primary: {
        key: analysis.jobType.primary.key, name: analysis.jobType.primary.name,
        share: analysis.jobType.primary.share, summary: analysis.jobType.primary.summary,
        jobs: analysis.jobType.primary.jobs, reasons: analysis.jobType.primary.reasons,
        watch: analysis.jobType.primary.watch,
      },
      secondary: {
        key: analysis.jobType.secondary.key, name: analysis.jobType.secondary.name,
        share: analysis.jobType.secondary.share, summary: analysis.jobType.secondary.summary,
        jobs: analysis.jobType.secondary.jobs,
      },
      mixed: analysis.jobType.mixed,
      note: analysis.jobType.note,
    },
    seasonState: {
      monthBranchChar: analysis.seasonState.monthBranchChar,
      monthBranchKo: analysis.seasonState.monthBranchKo,
      seasonName: analysis.seasonState.seasonName,
      seasonElement: analysis.seasonState.seasonElement,
      items: analysis.seasonState.items.map((i) => ({
        element: i.element, state: i.state, hanja: i.hanja, plain: i.plain, count: i.count, tone: i.tone,
      })),
      excess: analysis.seasonState.excess.map((i) => ({ element: i.element, count: i.count })),
      weak: analysis.seasonState.weak.map((i) => ({ element: i.element, state: i.state, count: i.count })),
    },
    familyPalaces: analysis.familyPalaces.palaces.map((p) => ({
      key: p.key, name: p.name, hanja: p.hanja, members: p.members, scope: p.scope,
      char: p.char, ko: p.ko, animal: p.animal, tenGod: p.tenGod, group: p.group,
      plain: p.plain, empty: p.empty,
      relations: p.relations.map((r) => ({ where: r.where, type: r.type, text: r.text })),
    })),
    relations: analysis.relations.map((r) => ({ type: r.type, where: r.where, text: r.text })),
    daewun: {
      forward: analysis.daewun.forward,
      startAge: analysis.daewun.startAge,
      current: analysis.daewun.current && {
        pillar: analysis.daewun.current.pillar.text,
        ages: `만 ${analysis.daewun.current.ageFrom}~${analysis.daewun.current.ageTo}세`,
        years: `${analysis.daewun.current.yearFrom}~${analysis.daewun.current.yearTo}`,
        gods: `${analysis.daewun.current.stemTenGod}·${analysis.daewun.current.branchTenGod}`,
      },
      list: analysis.daewun.list.map((d) => ({
        pillar: d.pillar.text,
        ages: `만 ${d.ageFrom}~${d.ageTo}세`,
        gods: `${d.stemTenGod}·${d.branchTenGod}`,
      })),
    },
  };
}

function buildPayload(ctx) {
  const { result, analysis, seun, months, love, career, companion } = ctx;
  return {
    name: ctx.name || null,
    gender: ctx.gender,
    calendar: ctx.calendar,
    readingYear: READING_YEAR,
    birth: {
      solar: result.solar,
      lunar: result.lunar,
      hour: result.birthHour,
      hasTime: result.hasTime,
    },
    saju: sajuPayload(result, analysis),
    love: love && {
      gender: love.gender,
      spouseGroup: love.spouseGroup,
      spouseLabel: love.spouseLabel,
      spouseGodsText: love.spouseGodsText,
      palace: love.palace,
      palaceRelations: love.palaceRelations.map((r) => ({
        where: r.where, other: r.other, type: r.type, note: r.note,
      })),
      stars: love.stars,
      inPalace: love.inPalace,
      charm: love.charm.map((c) => ({ name: c.name, at: c.at })),
      daewun: love.daewun,
      years: love.years.map((y) => ({
        year: y.year, pillar: y.pillar, stemTenGod: y.stemTenGod, branchTenGod: y.branchTenGod,
        grade: y.grade, hasSpouseStar: y.hasSpouseStar, note: y.note,
      })),
    },
    career: career && {
      fits: career.fits.map((f) => ({
        group: f.group, count: f.count, share: f.share, title: f.title, jobs: f.jobs, reason: f.reason,
      })),
      missing: career.missing,
      dayElement: career.dayElement,
      industries: career.industries,
      favorableDaewun: career.favorableDaewun,
      years: career.years.map((y) => ({
        year: y.year, pillar: y.pillar, stemTenGod: y.stemTenGod, branchTenGod: y.branchTenGod,
        official: y.official, study: y.study, tone: y.tone, note: y.note,
      })),
      counts: career.counts,
    },
    companion: companion && {
      cheoneul: companion.cheoneul.map((c) => ({ char: c.char, animal: c.animal })),
      cheoneulPure: (companion.cheoneulPure || []).map((c) => ({ char: c.char, animal: c.animal })),
      cheoneulMixed: (companion.cheoneulMixed || []).map((c) => ({ char: c.char, animal: c.animal })),
      hap: companion.hap.map((h) => ({
        char: h.char, animal: h.animal, types: h.types, bases: h.bases, pairs: h.pairs || [], already: h.already,
      })),
      hapPure: (companion.hapPure || []).map((h) => ({
        char: h.char, animal: h.animal, types: h.types, bases: h.bases, pairs: h.pairs || [], already: h.already,
      })),
      hapMixed: (companion.hapMixed || []).map((h) => ({
        char: h.char, animal: h.animal, types: h.types, bases: h.bases, pairs: h.pairs || [], already: h.already,
      })),
      avoid: companion.avoid.map((a) => ({
        char: a.char, animal: a.animal, types: a.types, notes: a.notes, pairs: a.pairs || [],
      })),
      /* v90 — 띠 3단 분류(잘 맞는 띠·도움과 부딪힘이 함께 오는 띠·거리를 둘 띠)를 AI 프롬프트에 그대로 넘긴다 */
      tiers: {
        good: (companion.tiers && companion.tiers.good || []).map((g) => ({ char: g.char, animal: g.animal, factors: g.factors, already: g.already })),
        mixed: (companion.tiers && companion.tiers.mixed || []).map((m) => ({
          char: m.char, animal: m.animal, factors: m.factors, conflicts: m.conflicts, types: m.types,
        })),
        caution: (companion.tiers && companion.tiers.caution || []).map((c) => ({
          char: c.char, animal: c.animal, conflicts: c.conflicts, types: c.types, notes: c.notes,
        })),
      },
      people: companion.people,
    },
    seun: {
      year: seun.year,
      pillar: seun.pillar.text,
      stemTenGod: seun.stemTenGod,
      branchTenGod: seun.branchTenGod,
      relations: seun.relations.map((r) => r.text),
      isBenmyeong: seun.isBenmyeong,
      isBogeum: seun.isBogeum,
      age: seun.age,
      grade: seun.grade,
    },
    months: months.map((m) => ({
      year: m.year,
      month: m.month,
      pillar: m.pillar.text,
      stemTenGod: m.stemTenGod,
      branchTenGod: m.branchTenGod,
      relations: m.relations.map((r) => r.text),
      grade: m.grade,
      period: `${m.period.from.month}/${m.period.from.day}~${m.period.to.month}/${m.period.to.day}`,
    })),
  };
}

$('again-btn')?.addEventListener('click', () => {
  expandSoloForm();
  $('saju-form').scrollIntoView({ behavior: 'smooth', block: 'start' });
  window.setTimeout(() => $('name').focus({ preventScroll: true }), 400);
});

function escapeHtml(text) {
  return String(text)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

/* ---------------- 결과 상단: 한 줄 요약 + 목차 ----------------
 * 결과 카드 맨 위에서 "전체를 한 줄로" 먼저 보여 주고,
 * 보고 싶은 섹션으로 바로 건너갈 수 있게 한다.
 * 링크는 href(#id)를 그대로 두어 JS가 없어도 동작하고,
 * 지난 기록처럼 같은 화면에 결과가 둘 이상 그려져도
 * 자기 결과 상자 안에서만 찾아가도록 스크립트로 한 번 더 받쳐 준다. */

const ELEMENT_NAME = { 목: '나무(木)', 화: '불(火)', 토: '흙(土)', 금: '쇠(金)', 수: '물(水)' };

/** 긴 문장에서 첫 문장만 (문장 부호가 없으면 max자에서 끊는다) */
function firstSentence(text, max = 70) {
  const s = String(text || '').replace(/\s+/g, ' ').trim();
  const cut = s.search(/[.!?](\s|$)/);
  const one = cut > 0 ? s.slice(0, cut + 1) : s;
  return one.length > max ? `${one.slice(0, max).trim()}…` : one;
}

/** 사주: 중심 기운과 그 힘, 나를 채우는 기운을 한 줄로 */
function soloSummaryLine(result, analysis) {
  const day = result.pillars.day;
  const head = `${day.stemKo}${day.branchKo}일 · 중심 기운 ${ELEMENT_NAME[result.dayMasterElement]}`;
  const strength = (analysis && analysis.strength)
    ? (STRENGTH_PLAIN[analysis.strength.verdict] || '') : '';
  const yongsin = (analysis && analysis.yongsin && analysis.yongsin.yongsin) ? analysis.yongsin.yongsin : [];
  /* v94.2 — 용신 표기를 다른 영역(힘이 되는 기운(용신) 금·토)과 같은 오행 글자로 통일 */
  const yong = yongsin.join('·');
  if (strength && yong) return `${head} · ${strength} · 나를 채우는 기운 ${yong}`;

  // 해석값이 없을 때를 대비한 예비 문장 — 있는 기운만으로
  const counts = result.elements;
  const order = ELEMENTS.slice().sort((a, b) => counts[b] - counts[a]);
  return `${head} · ${ELEMENT_NAME[order[0]]} ${counts[order[0]]}개로 가장 많아요`;
}

/** 궁합: 점수·제목과 총평 첫 문장 */
function gunghapSummaryLine(g, verdict) {
  return `${verdict.title} · ${g.score}점 — ${firstSentence(verdict.summary, 60)}`;
}

/** 오늘: 일진과 오늘의 흐름, 머리글 첫 문장 */
function todaySummaryLine(d, headline) {
  return `${d.ganjiKo}일 · 오늘의 흐름 ${d.level}(${d.score}점) — ${firstSentence(headline, 60)}`;
}

/* 목차 링크 — 자기 결과 상자(#result 계열) 안에서만 찾아 스크롤한다 */
document.addEventListener('click', (event) => {
  const link = event.target.closest ? event.target.closest('.rtoc__link') : null;
  if (!link) return;
  const selector = link.getAttribute('data-target');
  if (!selector) return;
  const root = link.closest('.result') || document;
  const target = root.querySelector(selector);
  if (!target) return;
  event.preventDefault();
  const smooth = !window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  target.scrollIntoView({ behavior: smooth ? 'smooth' : 'auto', block: 'start' });
});

/* ---------------- PWA: 홈 화면에 앱으로 추가 ---------------- */

const INSTALL_HIDE_KEY = 'saju-install-banner-hidden';
const installBanner = $('install-banner');
const installBtn = $('install-btn');
const installDesc = $('install-desc');
let deferredInstall = null;

// 이미 앱으로 열려 있는가 (홈 화면 아이콘으로 연 경우)
function isStandalone() {
  return window.matchMedia('(display-mode: standalone)').matches
    || window.navigator.standalone === true;
}

function isIOS() {
  return /iPad|iPhone|iPod/.test(navigator.userAgent)
    || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
}

function isPhone() {
  return window.matchMedia('(pointer: coarse)').matches || /Android|iPhone|iPad|iPod|Mobile/i.test(navigator.userAgent);
}

function bannerHidden() {
  try { return localStorage.getItem(INSTALL_HIDE_KEY) === '1'; } catch (error) { return false; }
}

function hideInstallBanner(remember) {
  if (!installBanner) return;
  installBanner.hidden = true;
  document.body.classList.remove('has-install');
  if (remember) {
    try { localStorage.setItem(INSTALL_HIDE_KEY, '1'); } catch (error) { /* 저장 못 해도 괜찮다 */ }
  }
}

function showInstallBanner(mode) {
  if (!installBanner || bannerHidden() || isStandalone()) return;

  if (mode === 'android' && deferredInstall) {
    installBtn.hidden = false;
    installBtn.textContent = '추가하기';
    installDesc.textContent = '아래 버튼을 누르면 홈 화면에 앱처럼 추가됩니다.';
  } else if (mode === 'ios') {
    installBtn.hidden = true;
    installDesc.textContent = 'Safari 아래쪽의 공유 버튼을 누르고 ‘홈 화면에 추가’를 골라 주세요.';
  } else {
    installBtn.hidden = true;
    installDesc.textContent = '브라우저 오른쪽 위 메뉴(⋮)에서 ‘홈 화면에 추가’를 골라 주세요.';
  }

  installBanner.hidden = false;
  document.body.classList.add('has-install');
}

// 안드로이드 크롬: 설치 창을 바로 띄울 수 있는 순간이 온다.
window.addEventListener('beforeinstallprompt', (event) => {
  event.preventDefault();
  deferredInstall = event;
  showInstallBanner('android');
});

window.addEventListener('appinstalled', () => {
  deferredInstall = null;
  hideInstallBanner(true);
});

installBtn?.addEventListener('click', async () => {
  if (!deferredInstall) {
    hideInstallBanner(false);
    return;
  }
  deferredInstall.prompt();
  try { await deferredInstall.userChoice; } catch (error) { /* 무시 */ }
  deferredInstall = null;
  hideInstallBanner(true);
});

$('install-close')?.addEventListener('click', () => hideInstallBanner(true));

// 안내 띠를 띄울지 결정한다.
let reloadedForUpdate = false;
if ('serviceWorker' in navigator) {
  // 새 버전의 서비스 워커가 이전 것을 밀어내면 화면을 한 번 새로 고쳐 최신 파일을 받는다.
  navigator.serviceWorker.addEventListener('controllerchange', () => {
    if (reloadedForUpdate || !navigator.serviceWorker.controller) return;
    reloadedForUpdate = true;
    window.location.reload();
  });
  window.addEventListener('load', () => {
    navigator.serviceWorker.register('sw.js').catch(() => { /* 오프라인 저장이 안 돼도 사이트는 그대로 동작한다 */ });
  });
}

if (!isStandalone() && !bannerHidden() && isPhone()) {
  if (isIOS()) {
    showInstallBanner('ios');
  } else {
    // beforeinstallprompt 가 오면 그때 버튼 있는 띠로 바뀐다.
    window.setTimeout(() => {
      if (!deferredInstall) showInstallBanner('menu');
    }, 1200);
  }
}

/* ===================================================================== */
/* 화면 패널 — 내 사주 풀이 / 2인 궁합 / 오늘의 운세                        */
/*  상단 탭은 없앴다. 주소의 ?mode= 로만 패널을 고른다.                     */
/* ===================================================================== */

const PANELS = [
  { key: 'solo', panel: 'panel-solo' },
  { key: 'gunghap', panel: 'panel-gunghap' },
  { key: 'today', panel: 'panel-today' },
];

function selectPanel(key, { scroll = false } = {}) {
  const target = PANELS.find((p) => p.key === key) || PANELS[0];
  PANELS.forEach((p) => {
    const panelEl = $(p.panel);
    if (panelEl) panelEl.hidden = p.key !== target.key;
  });
  // 주소에도 지금 보는 화면을 남겨, 새로 고침하거나 주소를 공유해도 같은 화면이 열리게 한다.
  try {
    const url = new URL(window.location.href);
    url.hash = '';
    if (target.key === 'solo') url.searchParams.delete('mode');
    else url.searchParams.set('mode', target.key);
    window.history.replaceState(null, '', url.pathname + url.search);
  } catch (error) { /* 주소를 못 바꿔도 화면은 그대로 동작한다 */ }
  if (scroll) window.scrollTo({ top: 0, behavior: 'smooth' });
}

// 주소에 #gunghap·#today 나 ?mode=gunghap·?mode=today 가 붙어 있으면 그 화면으로 연다.
const initialPanel = (() => {
  const params = new URLSearchParams(window.location.search);
  const want = (window.location.hash || '').replace('#', '') || params.get('mode');
  return PANELS.some((p) => p.key === want) ? want : 'solo';
})();
selectPanel(initialPanel);

/* ===================================================================== */
/* v87 — 정통사주(/saju) 결과 5탭: 요약 · 성향·재능 · 돈·일·건강 · 월별·길일 · 대운·상세 */
/*  · 주소 ?tab=summary|talent|money|months|deep 로 바로 열 수 있다            */
/*  · 탭 바는 상단 고정, 상단 topbar 높이를 --topbar-h에 담아 겹치지 않게 한다 */
/* ===================================================================== */

const SOLO_TABS = ['summary', 'talent', 'money', 'months', 'deep'];
let soloTab = 'summary';

function syncTopbarHeight() {
  const bar = document.querySelector('.topbar');
  if (!bar) return;
  const h = Math.round(bar.getBoundingClientRect().height);
  if (h > 0) document.documentElement.style.setProperty('--topbar-h', `${h}px`);
}

function selectSoloTab(key, { scroll = false, keepUrl = false } = {}) {
  const want = SOLO_TABS.includes(key) ? key : 'summary';
  soloTab = want;
  document.querySelectorAll('#solo-tabs [data-rtab]').forEach((btn) => {
    const on = btn.dataset.rtab === want;
    btn.classList.toggle('is-active', on);
    btn.setAttribute('aria-selected', on ? 'true' : 'false');
    btn.tabIndex = on ? 0 : -1;
  });
  document.querySelectorAll('#result [data-rtab-panel]').forEach((panel) => {
    panel.hidden = panel.dataset.rtabPanel !== want;
  });
  if (!keepUrl) {
    try {
      const url = new URL(window.location.href);
      if (want === 'summary') url.searchParams.delete('tab');
      else url.searchParams.set('tab', want);
      window.history.replaceState(null, '', url.pathname + url.search + url.hash);
    } catch (error) { /* 주소를 못 바꿔도 화면은 그대로 동작한다 */ }
  }
  if (scroll) {
    const panel = document.querySelector(`#result [data-rtab-panel="${want}"]`);
    if (panel) panel.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }
}

(function initSoloTabs() {
  const bar = $('solo-tabs');
  if (!bar) return;
  syncTopbarHeight();
  window.addEventListener('resize', syncTopbarHeight);
  window.addEventListener('load', syncTopbarHeight);

  bar.querySelectorAll('[data-rtab]').forEach((btn) => {
    btn.addEventListener('click', () => selectSoloTab(btn.dataset.rtab, { scroll: true }));
    btn.addEventListener('keydown', (event) => {
      const keys = ['ArrowRight', 'ArrowLeft', 'Home', 'End'];
      if (!keys.includes(event.key)) return;
      event.preventDefault();
      const at = SOLO_TABS.indexOf(soloTab);
      let next = at;
      if (event.key === 'ArrowRight') next = (at + 1) % SOLO_TABS.length;
      else if (event.key === 'ArrowLeft') next = (at + SOLO_TABS.length - 1) % SOLO_TABS.length;
      else if (event.key === 'Home') next = 0;
      else next = SOLO_TABS.length - 1;
      selectSoloTab(SOLO_TABS[next], { scroll: true });
      const nextBtn = bar.querySelector(`[data-rtab="${SOLO_TABS[next]}"]`);
      if (nextBtn) nextBtn.focus();
    });
  });

  const fromUrl = new URLSearchParams(window.location.search).get('tab');
  selectSoloTab(SOLO_TABS.includes(fromUrl) ? fromUrl : 'summary', { keepUrl: true });
})();

/* ===================================================================== */
/* 2인 궁합 — 두 사람 입력과 결과                                          */
/* ===================================================================== */

const PILLAR_LABEL = { year: '년주', month: '월주', day: '일주', time: '시주' };

function personBlockHtml({ prefix, role, title, hint }) {
  return `
    <div class="person__head">
      <span class="person__badge">${role}</span>
      <h3 class="person__title">${title}</h3>
      <span class="person__hint">${hint}</span>
    </div>

    <div class="field">
      <label class="field__label" for="${prefix}-name">이름 <span class="field__hint">(안 적으셔도 됩니다)</span></label>
      <input class="input" id="${prefix}-name" type="text" inputmode="text" maxlength="20"
             placeholder="예) 홍길동" autocomplete="off">
    </div>

    <div class="field">
      <span class="field__label">성별</span>
      <div class="segment segment--3" role="radiogroup" aria-label="${title} 성별">
        <label class="segment__item"><input type="radio" name="${prefix}-gender" value="male" checked><span>남성</span></label>
        <label class="segment__item"><input type="radio" name="${prefix}-gender" value="female"><span>여성</span></label>
        <label class="segment__item"><input type="radio" name="${prefix}-gender" value=""><span>모름</span></label>
      </div>
    </div>

    <div class="field">
      <span class="field__label">달력</span>
      <div class="segment" role="radiogroup" aria-label="${title} 달력">
        <label class="segment__item"><input type="radio" name="${prefix}-calendar" value="solar" checked><span>양력</span></label>
        <label class="segment__item"><input type="radio" name="${prefix}-calendar" value="lunar"><span>음력</span></label>
      </div>
      <label class="check" id="${prefix}-leap-wrap" hidden>
        <input type="checkbox" id="${prefix}-leap">
        <span>음력 윤달입니다</span>
      </label>
    </div>

    <div class="field">
      <span class="field__label">생년월일</span>
      <div class="selects selects--birth">
        <select class="select" id="${prefix}-year" aria-label="${title} 태어난 해"></select>
        <select class="select" id="${prefix}-month" aria-label="${title} 태어난 달"></select>
        <select class="select" id="${prefix}-day" aria-label="${title} 태어난 날"></select>
      </div>
    </div>

    <div class="field">
      <span class="field__label">태어난 시각</span>
      <div class="selects selects--time">
        <select class="select" id="${prefix}-hour" aria-label="${title} 태어난 시"></select>
        <select class="select" id="${prefix}-minute" aria-label="${title} 태어난 분"></select>
      </div>
      <p class="field__note">모르시면 ‘모름’을 골라 주세요. 시주만 빠지고 나머지로 봅니다.</p>
    </div>`;
}

function refreshPersonDays(prefix) {
  const year = Number($(`${prefix}-year`).value);
  const month = Number($(`${prefix}-month`).value);
  const isLunar = document.querySelector(`input[name="${prefix}-calendar"]:checked`).value === 'lunar';
  const total = daysInMonth(year, month, isLunar);
  const current = Number($(`${prefix}-day`).value);
  fillSelect($(`${prefix}-day`),
    Array.from({ length: total }, (_, i) => ({ value: i + 1, label: `${i + 1}일` })), '일');
  if (current && current <= total) $(`${prefix}-day`).value = String(current);
}

function initPerson(prefix) {
  fillSelect($(`${prefix}-year`),
    Array.from({ length: thisYear - 1900 + 1 }, (_, i) => {
      const y = 1901 + i;
      return { value: y, label: `${y}년` };
    }), '년도');
  fillSelect($(`${prefix}-month`),
    Array.from({ length: 12 }, (_, i) => ({ value: i + 1, label: `${i + 1}월` })), '월');
  fillSelect($(`${prefix}-hour`),
    [{ value: '', label: '모름' }].concat(
      Array.from({ length: 24 }, (_, h) => ({
        value: h,
        label: `${String(h).padStart(2, '0')}시 (${JIJIN[Math.floor(((h + 1) % 24) / 2)]})`,
      })),
    ), null);
  fillSelect($(`${prefix}-minute`),
    [{ value: '', label: '분 모름' }].concat(
      Array.from({ length: 12 }, (_, i) => ({ value: i * 5, label: `${String(i * 5).padStart(2, '0')}분` })),
    ), null);

  refreshPersonDays(prefix);
  [`${prefix}-year`, `${prefix}-month`].forEach((id) => {
    $(id).addEventListener('change', () => refreshPersonDays(prefix));
  });
  document.querySelectorAll(`input[name="${prefix}-calendar"]`).forEach((el) => {
    el.addEventListener('change', () => {
      const isLunar = document.querySelector(`input[name="${prefix}-calendar"]:checked`).value === 'lunar';
      $(`${prefix}-leap-wrap`).hidden = !isLunar;
      refreshPersonDays(prefix);
    });
  });
}

[
  { prefix: 'a', role: 'A', title: '나', hint: '(내 사주)' },
  { prefix: 'b', role: 'B', title: '상대방', hint: '(궁합 볼 분)' },
].forEach((def) => {
  const host = $(`person-${def.prefix}`);
  if (!host) return;
  host.innerHTML = personBlockHtml(def);
  initPerson(def.prefix);
});

/* 첫 화면의 2인 궁합 칸에 넣어 둔 상대방 정보를 B 칸에 미리 채운다.
   카드로 보던 궁합을 ‘정식 화면’에서 이어 볼 때 다시 넣지 않게. */
(function prefillPartner() {
  let saved = null;
  try { saved = JSON.parse(localStorage.getItem('saju_partner_v1') || 'null'); } catch (error) { saved = null; }
  if (!saved || !saved.birth) return;
  const b = saved.birth;
  if (!Number(b.y) || !Number(b.m) || !Number(b.d) || !$('b-year')) return;
  $('b-name').value = saved.name || '';
  const setG = (g) => {
    document.querySelectorAll('input[name="b-gender"]').forEach((r) => { r.checked = !!g && r.value === g; });
  };
  setG(b.g === 'male' || b.g === 'female' ? b.g : '');
  const cal = b.cal === 'lunar' ? 'lunar' : 'solar';
  document.querySelector(`input[name="b-calendar"][value="${cal}"]`).checked = true;
  $('b-leap-wrap').hidden = cal !== 'lunar';
  $('b-leap').checked = cal === 'lunar' && !!b.leap;
  $('b-year').value = String(b.y);
  $('b-month').value = String(b.m);
  refreshPersonDays('b');
  $('b-day').value = String(b.d);
  $('b-hour').value = (typeof b.h === 'number' && b.h >= 0) ? String(b.h) : '';
  $('b-minute').value = '';
  if (saved.relation) {
    const rel = document.querySelector(`input[name="relation"][value="${saved.relation}"]`);
    if (rel) rel.checked = true;
  }
})();

renderPartnerSavedBar();

function fillExamplePerson(prefix, ex) {
  $(`${prefix}-name`).value = ex.name;
  document.querySelector(`input[name="${prefix}-gender"][value="${ex.gender}"]`).checked = true;
  document.querySelector(`input[name="${prefix}-calendar"][value="solar"]`).checked = true;
  $(`${prefix}-leap-wrap`).hidden = true;
  $(`${prefix}-year`).value = String(ex.year);
  $(`${prefix}-month`).value = String(ex.month);
  refreshPersonDays(prefix);
  $(`${prefix}-day`).value = String(ex.day);
  $(`${prefix}-hour`).value = String(ex.hour);
  $(`${prefix}-minute`).value = String(ex.minute);
}

$('gunghap-example')?.addEventListener('click', () => {
  fillExamplePerson('a', { name: '최성민', gender: 'male', year: 1967, month: 3, day: 8, hour: 12, minute: 0 });
  fillExamplePerson('b', { name: '김영희', gender: 'female', year: 1970, month: 5, day: 14, hour: 8, minute: 0 });
  document.querySelector('input[name="relation"][value="love"]').checked = true;
  window.scrollTo({ top: 0, behavior: 'smooth' });
  $('gunghap-submit')?.focus();
  exampleMode.gunghap = true;
});

function readGunghapPerson(prefix, label) {
  const year = Number($(`${prefix}-year`).value);
  const month = Number($(`${prefix}-month`).value);
  const day = Number($(`${prefix}-day`).value);
  if (!year || !month || !day) {
    throw new Error(`${label}의 태어난 연도·달·날을 모두 골라 주세요.`);
  }
  if (year < 1901 || year > NOW.getFullYear()) {
    throw new Error(`${label}의 출생 연도는 1901~${NOW.getFullYear()}년 사이에서 골라 주세요.`);
  }
  const genderEl = document.querySelector(`input[name="${prefix}-gender"]:checked`);
  const gender = genderEl ? genderEl.value : '';
  const calendar = document.querySelector(`input[name="${prefix}-calendar"]:checked`).value;
  const hourRaw = $(`${prefix}-hour`).value;
  const minuteRaw = $(`${prefix}-minute`).value;
  const hasTime = hourRaw !== '';

  let result;
  try {
    result = computeSaju({
      year,
      month,
      day,
      hour: hasTime ? Number(hourRaw) : null,
      minute: hasTime ? (minuteRaw === '' ? 0 : Number(minuteRaw)) : 0,
      calendar,
      isLeapMonth: $(`${prefix}-leap`).checked,
      jasiMode: 'josi',
    });
  } catch (error) {
    throw new Error(`${label}: ${error.message}`);
  }
  const analysis = analyzeChart(result, { gender: gender || 'male', currentYear: READING_YEAR });
  return { result, analysis, name: $(`${prefix}-name`).value.trim(), gender };
}

let lastGunghap = null;

$('gunghap-form')?.addEventListener('submit', (event) => {
  event.preventDefault();
  const errorBox = $('gunghap-error');
  errorBox.hidden = true;

  let a;
  let b;
  try {
    a = readGunghapPerson('a', 'A(나)');
    b = readGunghapPerson('b', 'B(상대방)');
  } catch (error) {
    errorBox.textContent = error.message || '두 사람의 사주를 계산하지 못했습니다. 날짜를 다시 확인해 주세요.';
    errorBox.hidden = false;
    return;
  }

  const relation = document.querySelector('input[name="relation"]:checked').value;
  const g = analyzeGunghap({ a, b, relation, currentYear: NOW.getFullYear() });
  lastGunghap = { a, b, g, relation };
  saveProfileFromFields('gunghap');
  renderGunghap(lastGunghap);
  requestGunghapReading(lastGunghap);
});

/* ---------------- 궁합 결과 그리기 ---------------- */

function personDateText(person, name) {
  const r = person.result;
  const lunar = r.lunar;
  const lunarText = lunar ? `${lunar.year}년 ${lunar.isLeapMonth ? '윤' : ''}${lunar.month}월 ${lunar.day}일` : '-';
  const timeText = r.hasTime ? `${String(r.birthHour).padStart(2, '0')}시 무렵` : '태어난 시각 모름';
  return `${name} — 양력 ${r.solar.year}년 ${r.solar.month}월 ${r.solar.day}일 · 음력 ${lunarText} · ${timeText}`;
}

function ghPillarsHtml(person) {
  const cells = ['year', 'month', 'day', 'time'].map((key) => {
    const p = person.pillars.find((x) => x.key === key);
    if (!p) {
      return `<div class="pillar pillar--empty">
        <span class="pillar__label">${PILLAR_LABEL[key]}</span>
        <span class="pillar__hanja">?</span><span class="pillar__hanja">?</span>
        <span class="pillar__ko">시각 모름</span>
      </div>`;
    }
    return `<div class="pillar${key === 'day' ? ' pillar--day' : ''}">
      <span class="pillar__label">${PILLAR_LABEL[key]}</span>
      <span class="pillar__ten">${escapeHtml(p.stemTenGod)}</span>
      <span class="pillar__hanja">${escapeHtml(p.stemChar)}</span>
      <span class="pillar__ten">${escapeHtml(p.branchTenGod)}</span>
      <span class="pillar__hanja">${escapeHtml(p.branchChar)}</span>
      <span class="pillar__ko">${escapeHtml(p.stemKo + p.branchKo)}</span>
    </div>`;
  }).join('');
  return `<div class="pillars pillars--duo">${cells}</div>`;
}

function ghPersonCard(person, role) {
  const meta = `${person.gender === 'female' ? '여성' : '남성'} · ${person.strength.verdict}(${person.strength.supportPct}%) · 용신 ${person.yongsin.join('·') || '-'}`;
  const fallbackName = role === 'A' ? '나' : '상대방';
  const summary = `일간 ${person.dayStemChar}(${person.dayElement}) · 일지 ${person.dayBranchChar}(${person.dayZodiac}띠) · ${person.zodiac}띠 · ${person.strength.season}생`;
  return `<div class="gh-person">
    <div class="gh-person__head">
      <p class="gh-person__name">${role} · ${escapeHtml(person.name || fallbackName)}</p>
      <span class="gh-person__meta">${escapeHtml(meta)}</span>
    </div>
    ${ghPillarsHtml(person)}
    <p class="gh-person__summary">${escapeHtml(summary)}</p>
  </div>`;
}

function renderGunghap(ctx) {
  const { a, b, g, relation } = ctx;
  const resultEl = $('gunghap-result');
  resultEl.hidden = false;

  const nameA = a.name || 'A';
  const nameB = b.name || 'B';
  $('gh-owner').textContent = `${nameA} · ${nameB}의 궁합`;
  if ($('gh-example-flag')) $('gh-example-flag').hidden = !exampleMode.gunghap;
  $('gh-dates').innerHTML = `${escapeHtml(personDateText(a, nameA))}<br>${escapeHtml(personDateText(b, nameB))}`;
  const ghGenderNote = $('gh-gender-note');
  if (ghGenderNote) ghGenderNote.hidden = Boolean(a.gender && b.gender);

  $('gh-persons').innerHTML = ghPersonCard(g.A, 'A') + ghPersonCard(g.B, 'B');

  const verdict = gunghapVerdict(g);
  $('gh-score').textContent = String(g.score);
  $('gh-band').textContent = verdict.title;
  $('gh-verdict').textContent = verdict.summary;
  $('gh-score-bar').style.width = `${Math.max(6, Math.min(100, g.score))}%`;

  $('gh-summary').textContent = gunghapSummaryLine(g, verdict);

  renderGunghapChips($('gh-reasons'), g.reasons);

  renderFacts($('gh-facts'), buildGunghapFacts(g));

  $('gh-advice-title').textContent = `${RELATION_LABEL[relation]}로 본 맞춤 조언`;

  resultEl.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

/**
 * 점수에 작용한 계산값을 '잘 맞는 점'과 '서로 맞출 점' 두 묶음으로 부드럽게 보여 준다.
 * 숫자(+/-)를 앞세우지 않아 한쪽으로 치우친 느낌을 주지 않는다.
 */
function renderGunghapChips(box, reasons) {
  if (!box) return;
  box.innerHTML = '';
  const list = [...(reasons || [])];
  const plus = list.filter((r) => r.delta > 0).sort((x, y) => y.delta - x.delta).slice(0, 5);
  const minus = list.filter((r) => r.delta < 0).sort((x, y) => x.delta - y.delta).slice(0, 4);

  const group = (label, items, cls) => {
    if (!items.length) return null;
    const wrap = document.createElement('div');
    wrap.className = 'chip-group';
    const head = document.createElement('span');
    head.className = 'chip-group__label';
    head.textContent = label;
    wrap.appendChild(head);
    items.forEach((r) => {
      const span = document.createElement('span');
      span.className = `chip ${cls}`;
      span.textContent = r.label;
      wrap.appendChild(span);
    });
    box.appendChild(wrap);
    return wrap;
  };

  group('잘 맞는 점', plus, 'chip--plus');
  const soft = group('서로 맞출 점', minus, 'chip--soft');
  if (soft) {
    const note = document.createElement('span');
    note.className = 'chip-group__note';
    note.textContent = '맞지 않는다는 뜻이 아니라, 말과 시간을 조금 맞춰 두면 편해지는 자리예요.';
    soft.appendChild(note);
  }
}

/* ---------------- 궁합 AI 풀이 ---------------- */

function fillGhSection(el, section, mine) {
  if (!el) return;
  el.innerHTML = '';
  el.classList.toggle('gh-ai-sample', !mine && Boolean(section));
  if (!section || !section.body) return;
  if (section.summary) {
    const s = document.createElement('p');
    s.className = 'gh-ai-summary';
    s.textContent = section.summary;
    el.appendChild(s);
  }
  el.insertAdjacentHTML('beforeend', paragraphHtml(section.body, 'gh-ai-body'));
}

/** 문단이 나뉜 긴 글을 <p> 여러 개로 그린다 — 모바일에서 숨통이 트이게. */
function paragraphHtml(text, className) {
  const parts = String(text || '')
    .split(/\n+/)
    .map((s) => s.trim())
    .filter(Boolean);
  return parts.map((p) => `<p class="${className}">${escapeHtml(p)}</p>`).join('');
}

/** 올해 세운이 상대의 사주(년·월·일·시)에 닿는 자리를 글자로 엮는다. */
function crossYearNotes(pillar, otherResult) {
  const labels = { year: '년지', month: '월지', day: '일지', time: '시지' };
  const out = [];
  ['year', 'month', 'day', 'time'].forEach((k) => {
    const p = otherResult.pillars[k];
    if (!p) return;
    branchPairs(pillar.branch, p.branch).forEach((r) => out.push(`${labels[k]} ${r.text}`));
    stemPairs(pillar.stem, p.stem).forEach((r) => out.push(`${labels[k]} ${r.text}`));
  });
  return out;
}

function gunghapPayload(ctx) {
  const { a, b, g } = ctx;
  const thisYear = NOW.getFullYear();
  const seunA = computeSewun(a.result, thisYear);
  const seunB = computeSewun(b.result, thisYear);
  const person = (p, role, zodiac, seun) => ({
    role,
    name: p.name || null,
    gender: p.gender,
    zodiac,
    birth: {
      solar: p.result.solar,
      lunar: p.result.lunar,
      hour: p.result.birthHour,
      hasTime: p.result.hasTime,
    },
    saju: sajuPayload(p.result, p.analysis),
    seun: {
      year: seun.year,
      pillar: seun.pillar.text,
      stemTenGod: seun.stemTenGod,
      branchTenGod: seun.branchTenGod,
      relations: seun.relations.map((r) => r.text),
      age: seun.age,
      grade: seun.grade,
    },
  });
  return {
    mode: 'gunghap',
    relation: g.relation,
    relationLabel: RELATION_LABEL[g.relation],
    thisYear,
    readingYear: thisYear,
    people: [person(a, 'A', g.A.zodiac, seunA), person(b, 'B', g.B.zodiac, seunB)],
    gunghap: {
      score: g.score,
      band: g.band,
      stem: {
        pairs: g.stem.pairs.map((r) => r.text),
        hapElement: g.stem.hapElement,
        sameStem: g.stem.sameStem,
        viewOfB: g.stem.viewOfB,
        viewOfA: g.stem.viewOfA,
        flowAB: g.stem.flowAB,
        flowBA: g.stem.flowBA,
        spouseA: g.stem.spouseA,
        spouseB: g.stem.spouseB,
      },
      branches: {
        day: g.branches.day.map((r) => r.text),
        sameDay: g.branches.sameDay,
        rhythm: g.branches.rhythm.map((r) => `${r.side} ${r.text}`),
        year: g.branches.year.map((r) => r.text),
        time: g.branches.time.map((r) => r.text),
      },
      triad: g.triad.map((t) => ({
        label: t.label,
        members: t.members.map((m) => `${m.branch}(${m.animal}띠, ${m.who})`),
      })),
      fill: g.fill,
      gisin: g.gisin,
      cheoneul: g.cheoneul,
      charm: g.charm,
      reasons: g.reasons,
      year: {
        year: thisYear,
        aToB: crossYearNotes(seunA.pillar, b.result),
        bToA: crossYearNotes(seunB.pillar, a.result),
      },
    },
  };
}

async function requestGunghapReading(ctx) {
  const badge = $('gh-ai-badge');
  const note = $('gh-ai-note');
  const targets = {
    total: $('gh-ai-total'),
    synergy: $('gh-ai-synergy'),
    conflict: $('gh-ai-conflict'),
    advice: $('gh-ai-advice'),
  };
  const sample = buildGunghapSample(ctx.g);

  badge.textContent = 'AI가 쓰는 중';
  badge.classList.remove('badge--live', 'badge--sample');
  note.textContent = '두 사람의 여덟 글자와 합충·오행 보완을 겹쳐 놓고 궁합을 풀고 있습니다. 30초쯤 걸립니다.';
  setLoading(targets.total, '두 사람의 궁합 총평을 쓰고 있습니다…');
  setLoading(targets.synergy, '오행·용신 시너지를 쓰고 있습니다…');
  setLoading(targets.conflict, '갈등 패턴과 대처법을 쓰고 있습니다…');
  setLoading(targets.advice, '관계에 맞는 조언을 쓰고 있습니다…');

  let reading = null;
  try {
    const res = await fetch('api/saju', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(gunghapPayload(ctx)),
    });
    if (res.ok) {
      const data = await res.json();
      if (data && Array.isArray(data.sections) && data.sections.length) reading = data;
    }
  } catch (error) {
    reading = null; // 정적 호스팅에서는 서버가 없다. 아래 샘플로 넘어간다.
  }

  const mine = Boolean(reading && reading.sections && reading.sections.length);
  const byKey = {};
  ((mine ? reading.sections : sample.sections) || []).forEach((s) => { byKey[s.key] = s; });

  if (mine) {
    badge.textContent = 'AI가 쓴 실시간 풀이';
    badge.classList.remove('badge--sample');
    badge.classList.add('badge--live');
    note.textContent = '방금 AI가 새로 쓴 궁합 풀이입니다. 두 사주의 간지·십성·합충과 오행 보완이 근거입니다.';
  } else {
    badge.textContent = '예시 문장으로 보는 중';
    badge.classList.remove('badge--live');
    badge.classList.add('badge--sample');
    note.textContent = '지금은 AI가 새로 쓴 글이 아니라 미리 준비해 둔 예시 문장입니다. 두 사주 계산은 정확하지만, 글은 예시예요. 잠시 뒤 다시 보시면 AI가 쓴 풀이로 바뀝니다.';
  }

  fillGhSection(targets.total, byKey.total, mine);
  fillGhSection(targets.synergy, byKey.synergy, mine);
  fillGhSection(targets.conflict, byKey.conflict, mine);
  fillGhSection(targets.advice, byKey.advice, mine);
}

$('gh-again-btn')?.addEventListener('click', () => {
  $('gunghap-form').scrollIntoView({ behavior: 'smooth', block: 'start' });
  window.setTimeout(() => $('a-name')?.focus({ preventScroll: true }), 400);
});

/* ===================================================================== */
/* 오늘의 운세 — 날짜·일진 계산·입력·결과                                */
/* ===================================================================== */

/** 한국(Asia/Seoul) 기준 오늘 날짜. 기기 시각대와 상관없이 서울 날짜로 센다. */
function seoulDateParts(date = new Date()) {
  const parts = new Intl.DateTimeFormat('en-CA', {
    timeZone: 'Asia/Seoul', year: 'numeric', month: '2-digit', day: '2-digit',
  }).formatToParts(date).reduce((acc, part) => {
    if (part.type !== 'literal') acc[part.type] = part.value;
    return acc;
  }, {});
  const weekday = new Intl.DateTimeFormat('ko-KR', { timeZone: 'Asia/Seoul', weekday: 'short' }).format(date);
  return { year: Number(parts.year), month: Number(parts.month), day: Number(parts.day), weekday };
}

let lastToday = null;

// 오늘 탭 입력칸은 궁합 A칸과 같은 구조를 쓴다(이름·달력·생년월일·시각).
const todayPersonHost = $('today-person');
if (todayPersonHost) {
  todayPersonHost.innerHTML = personBlockHtml({
    prefix: 't', role: '📅', title: '나', hint: '(내 사주 기준)',
  });
  initPerson('t');
}

function refreshTodayHead() {
  const { year, month, day, weekday } = seoulDateParts();
  const p = dayPillarOf(year, month, day);
  const dateEl = $('today-date');
  if (dateEl) dateEl.textContent = `${year}년 ${month}월 ${day}일 (${weekday})`;
  const box = $('today-ganji');
  if (box) {
    box.innerHTML = `
      <div class="today-ganji__chars" aria-hidden="true"><span>${p.stemChar}</span><span>${p.branchChar}</span></div>
      <p class="today-ganji__ko">${p.ganjiKo}일</p>
      <p class="today-ganji__meta">천간 ${p.stemChar} · ${p.stemElement} / 지지 ${p.branchChar} · ${p.branchElement} · ${p.animal}띠</p>`;
  }
}

$('today-example')?.addEventListener('click', () => {
  fillExamplePerson('t', { name: '최성민', gender: 'male', year: 1967, month: 3, day: 8, hour: 12, minute: 0 });
  window.scrollTo({ top: 0, behavior: 'smooth' });
  $('today-submit')?.focus();
  exampleMode.today = true;
});

$('today-form')?.addEventListener('submit', (event) => {
  event.preventDefault();
  const errorBox = $('today-error');
  errorBox.hidden = true;

  let person;
  try {
    person = readGunghapPerson('t', '나');
  } catch (error) {
    errorBox.textContent = error.message || '생년월일을 다시 확인해 주세요.';
    errorBox.hidden = false;
    return;
  }

  const { year, month, day, weekday } = seoulDateParts();
  const dp = dayPillarOf(year, month, day);
  const d = analyzeDay(person.result, year, month, day);
  const places = yongsinPlaces(person.analysis.yongsin);
  lastToday = { person, date: { year, month, day, weekday }, dp, day: d, places };
  saveProfileFromFields('today');
  renderToday(lastToday);
  requestTodayReading(lastToday);
});

function renderToday(ctx) {
  const { person, date, day: d, places } = ctx;
  const resultEl = $('today-result');
  resultEl.hidden = false;

  const name = person.name || '';
  $('today-owner').textContent = name ? `${name} 님의 오늘` : '오늘의 운세';
  if ($('today-example-flag')) $('today-example-flag').hidden = !exampleMode.today;
  $('today-dates').textContent = `${date.year}년 ${date.month}월 ${date.day}일 (${date.weekday}) · ${d.ganji}(${d.ganjiKo})일`;
  const todayGenderNote = $('today-gender-note');
  if (todayGenderNote) todayGenderNote.hidden = Boolean(person.gender);

  $('today-pillar').innerHTML = `
    <div class="today-pillar__pair">
      <div class="today-pillar__cell">
        <span class="pillar__hanja">${d.stemChar}</span>
        <span class="pillar__ten">${escapeHtml(d.stemTenGod)}</span>
      </div>
      <div class="today-pillar__cell">
        <span class="pillar__hanja">${d.branchChar}</span>
        <span class="pillar__ten">${escapeHtml(d.branchTenGod)}</span>
      </div>
    </div>
    <span class="pillar__ko">${d.ganjiKo}</span>`;

  const dayStemChar = person.result.pillars.day.stemChar;
  const dayElement = person.result.dayMasterElement;
  const relations = d.reasons.filter((r) => /(육합|반합|충|형|파|해|천간)/.test(r));
  const facts = [
    { label: '오늘 일진', value: `${d.ganji}(${d.ganjiKo}) — 천간 ${d.stemChar}(${d.stemElement}) · 지지 ${d.branchChar}(${d.branchElement}) · ${d.animal}띠` },
    { label: '내 일간과의 관계', value: `일간 ${dayStemChar}(${dayElement})에게 오늘 천간 ${d.stemChar}은 ${d.stemTenGod}, 지지 ${d.branchChar}은 ${d.branchTenGod}입니다.` },
    { label: '사주와의 합·충', value: relations.length ? relations.join(' / ') : '여덟 글자와 크게 부딪히는 합충은 없습니다.' },
    { label: '오늘의 흐름', value: `${d.level} (${d.score}점)` },
    { label: '하면 좋은 일', value: d.good.length ? d.good.join(' · ') : '새 일을 벌이기보다 하던 일을 매듭짓는 쪽이 좋습니다.' },
    { label: '하루쯤 미뤄 두면 좋은 일', value: d.avoid.length ? d.avoid.join(' · ') : '크게 미뤄 둘 일은 없어요.' },
    { label: '행운의 색·방위', value: `${places.color || '-'} / ${places.direction || '-'} (내 용신 ${person.analysis.yongsin.yongsin.join('·') || '-'} 기준)` },
  ];
  renderFacts($('today-facts'), facts);

  const sample = buildTodaySample({
    day: d, result: person.result, analysis: person.analysis, name: person.name, places,
  });
  $('today-headline').textContent = sample.headline;
  $('today-summary').textContent = todaySummaryLine(d, sample.headline);
  const mindEl = $('today-mindline');
  if (mindEl) {
    mindEl.textContent = sample.mindline || '';
    mindEl.hidden = !sample.mindline;
  }
  ctx.sample = sample;

  resultEl.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

async function requestTodayReading(ctx) {
  const { person, date, day: d, places } = ctx;
  const badge = $('today-ai-badge');
  const note = $('today-ai-note');
  const sample = ctx.sample;
  const targets = {
    total: $('today-ai-total'),
    money: $('today-ai-money'),
    people: $('today-ai-people'),
    luck: $('today-ai-luck'),
    caution: $('today-ai-caution'),
  };

  badge.textContent = 'AI가 쓰는 중';
  badge.classList.remove('badge--live', 'badge--sample');
  note.textContent = '오늘의 일진과 내 사주를 겹쳐 놓고 오늘 하루를 풀고 있습니다. 20초쯤 걸립니다.';
  setLoading(targets.total, '오늘의 총운을 쓰고 있습니다…');
  setLoading(targets.money, '재물·일을 쓰고 있습니다…');
  setLoading(targets.people, '사람·소통을 쓰고 있습니다…');
  setLoading(targets.luck, '오늘의 행운을 쓰고 있습니다…');
  setLoading(targets.caution, '주의할 점을 쓰고 있습니다…');

  const payload = {
    mode: 'today',
    name: person.name || null,
    gender: person.gender,
    readingYear: NOW.getFullYear(),
    birth: {
      solar: person.result.solar,
      lunar: person.result.lunar,
      hour: person.result.birthHour,
      hasTime: person.result.hasTime,
    },
    saju: sajuPayload(person.result, person.analysis),
    today: {
      dateText: `${date.year}년 ${date.month}월 ${date.day}일`,
      weekday: date.weekday,
      ganji: d.ganji,
      ganjiKo: d.ganjiKo,
      stemChar: d.stemChar,
      branchChar: d.branchChar,
      stemElement: d.stemElement,
      branchElement: d.branchElement,
      animal: d.animal,
      stemTenGod: d.stemTenGod,
      branchTenGod: d.branchTenGod,
      grade: d.grade,
      level: d.level,
      score: d.score,
      reasons: d.reasons,
      // 합충이 건드리는 자리(궁) — 일지=나와 배우자·집안, 월지=일·직장 같은 해설에 쓴다
      palaces: branchScoreAgainst(person.result, dayPillarOf(date.year, date.month, date.day).branch).notes.map((n) => ({
        target: n.target, type: n.type, text: n.text,
      })),
      good: d.good,
      avoid: d.avoid,
      lucky: { color: places.color, direction: places.direction },
    },
  };

  let reading = null;
  try {
    const res = await fetch('api/saju', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    if (res.ok) {
      const data = await res.json();
      if (data && Array.isArray(data.sections) && data.sections.length) reading = data;
    }
  } catch (error) {
    reading = null; // 정적 호스팅에서는 서버가 없다. 아래 샘플로 넘어간다.
  }

  const mine = Boolean(reading && reading.sections && reading.sections.length);
  if (mine) {
    badge.textContent = 'AI가 쓴 실시간 풀이';
    badge.classList.remove('badge--sample');
    badge.classList.add('badge--live');
    note.textContent = '방금 AI가 새로 쓴 오늘의 풀이입니다. 오늘 일진의 간지·오행·십성과 내 사주의 합충, 지금 대운이 근거입니다.';
    if (reading.headline) $('today-headline').textContent = reading.headline;
    $('today-summary').textContent = todaySummaryLine(d, reading.headline || sample.headline);
    const mindEl = $('today-mindline');
    if (mindEl) {
      const line = reading.mindline || sample.mindline || '';
      mindEl.textContent = line;
      mindEl.hidden = !line;
    }
  } else {
    badge.textContent = '예시 문장으로 보는 중';
    badge.classList.remove('badge--live');
    badge.classList.add('badge--sample');
    note.textContent = '지금은 AI가 새로 쓴 글이 아니라 미리 준비해 둔 예시 문장입니다. 오늘 일진 계산은 정확하지만, 글은 예시예요. 잠시 뒤 다시 보시면 AI가 쓴 풀이로 바뀝니다.';
  }

  const byKey = {};
  ((mine ? reading.sections : sample.sections) || []).forEach((sec) => { byKey[sec.key] = sec; });
  Object.entries(targets).forEach(([key, el]) => {
    if (!el) return;
    el.innerHTML = '';
    el.classList.toggle('fortune__ai--sample', !mine);
    const sec = byKey[key];
    if (!sec || !sec.body) return;
    el.insertAdjacentHTML('beforeend', paragraphHtml(sec.body, 'fortune__p'));
  });
}

$('today-again-btn')?.addEventListener('click', () => {
  $('today-form').scrollIntoView({ behavior: 'smooth', block: 'start' });
  window.setTimeout(() => $('t-name')?.focus({ preventScroll: true }), 400);
});

// 화면을 열 때마다 오늘 날짜·일진을 새로 계산한다(자정을 넘겨 앱을 켜 둔 경우).
refreshTodayHead();
if (initialPanel === 'today') refreshTodayHead();

/* ---------------- 공유하기 (URL 복사 · 웹 공유) ---------------- */

const SHARE_TEXT = '마음을 읽는 사주타로 — 내 사주 풀이 · 2인 궁합 · 오늘의 운세';

function shareUrlFor(mode) {
  const base = `${window.location.origin}${window.location.pathname}`;
  return mode && mode !== 'solo' ? `${base}?mode=${mode}` : base;
}

async function copyText(text) {
  try {
    if (navigator.clipboard && window.isSecureContext) {
      await navigator.clipboard.writeText(text);
      return true;
    }
  } catch (error) { /* 아래 예비 방식으로 */ }
  try {
    const ta = document.createElement('textarea');
    ta.value = text;
    ta.setAttribute('readonly', '');
    ta.style.position = 'fixed';
    ta.style.top = '-1000px';
    document.body.appendChild(ta);
    ta.select();
    const ok = document.execCommand('copy');
    document.body.removeChild(ta);
    return ok;
  } catch (error) {
    return false;
  }
}

document.querySelectorAll('[data-share]').forEach((box) => {
  const mode = box.dataset.mode || 'solo';
  const note = box.querySelector('.share__note');
  const say = (text) => {
    if (!note) return;
    note.textContent = text;
    note.hidden = false;
  };

  box.querySelector('[data-share-native]')?.addEventListener('click', async () => {
    const url = shareUrlFor(mode);
    if (navigator.share) {
      try {
        await navigator.share({ title: SHARE_TEXT, text: '만세력으로 본 내 사주와 오늘의 운세', url });
        say('공유 창을 닫으셨어도 링크는 그대로 쓸 수 있습니다.');
        return;
      } catch (error) {
        if (error && error.name === 'AbortError') return; // 직접 닫으신 경우
      }
    }
    const ok = await copyText(url);
    say(ok ? '이 브라우저는 공유 창을 지원하지 않아 링크를 복사했습니다. 카카오톡에 붙여 넣어 주세요.'
      : `아래 주소를 복사해 보내 주세요: ${url}`);
  });

  box.querySelector('[data-share-copy]')?.addEventListener('click', async () => {
    const url = shareUrlFor(mode);
    const ok = await copyText(url);
    say(ok ? '링크를 복사했습니다. 카카오톡·문자에 붙여 넣어 주세요.' : `아래 주소를 복사해 보내 주세요: ${url}`);
  });
});

/* ===================================================================== */
/* 생년월일시 저장·불러오기 (5번)                                          */
/*  - 이 기기에 저장해, 탭을 옮기거나 타로 화면에 가도 다시 넣지 않게 한다   */
/*  - 예시 버튼으로 채운 값은 저장하지 않는다. (‘예시’ 표시로 구분)          */
/* ===================================================================== */

const PROFILE_KEY = 'saju_profile_v1';
const TAROT_BIRTH_KEY = 'tarot_birth_profile';   // 첫 화면(사주·타로)과 맞춘 키

/* 예시 버튼으로 채운 값인지 (예시 값은 저장하지 않고, 결과에도 표시한다) */
const exampleMode = { solo: false, gunghap: false, today: false };

const PROFILE_FORMS = [
  { kind: 'solo', value: 'saved-solo-value', load: 'saved-solo-load', clear: 'saved-solo-clear', note: 'saved-solo-note' },
  { kind: 'gunghap', value: 'saved-gunghap-value', load: 'saved-gunghap-load', clear: 'saved-gunghap-clear', note: 'saved-gunghap-note' },
  { kind: 'today', value: 'saved-today-value', load: 'saved-today-load', clear: 'saved-today-clear', note: 'saved-today-note' },
];

function readProfile() {
  try {
    const raw = localStorage.getItem(PROFILE_KEY);
    if (raw) {
      const p = JSON.parse(raw);
      if (p && Number(p.y) && Number(p.m) && Number(p.d)) return p;
    }
  } catch (error) { /* 저장소를 못 쓰는 브라우저(사생활 보호 모드 등) */ }

  // 타로 화면에서 먼저 저장해 둔 값이 있으면 그것도 쓴다(양력으로만 저장되어 있다).
  try {
    const raw = localStorage.getItem(TAROT_BIRTH_KEY);
    if (!raw) return null;
    const t = JSON.parse(raw);
    if (!t || !Number(t.y) || !Number(t.m) || !Number(t.d)) return null;
    return {
      v: 1, y: Number(t.y), m: Number(t.m), d: Number(t.d),
      hh: (typeof t.h === 'number' && t.h >= 0) ? t.h : null,
      mm: null,
      g: (t.g === 'male' || t.g === 'female') ? t.g : '',
      cal: t.cal === 'lunar' ? 'lunar' : 'solar', leap: t.cal === 'lunar' ? Boolean(t.leap) : false,
      jasi: 'josi', name: '',
    };
  } catch (error) { return null; }
}

function writeProfile(p) {
  try {
    localStorage.setItem(PROFILE_KEY, JSON.stringify({ ...p, v: 1, savedAt: new Date().toISOString() }));
  } catch (error) { /* 저장 못 해도 화면은 그대로 동작한다 */ }

  // tarot ‘내 사주 연결’도 같은 값을 쓰게, 타로 키도 늘 맞춰 둔다(음력이면 음력·윤달까지 그대로 옮긴다).
  // 예전에는 양력일 때만 옮겨서, /saju에서 음력으로 바꾸면 첫 화면이 옛 날짜를 계속 보여 주었다.
  try {
    localStorage.setItem(TAROT_BIRTH_KEY, JSON.stringify({
      y: p.y, m: p.m, d: p.d,
      h: (p.hh === null || p.hh === undefined) ? -1 : p.hh,
      cal: p.cal === 'lunar' ? 'lunar' : 'solar',
      leap: p.cal === 'lunar' ? Boolean(p.leap) : false,
      ...(p.g ? { g: p.g } : {}),
    }));
  } catch (error) { /* 무시 */ }
}

function clearProfile() {
  try { localStorage.removeItem(PROFILE_KEY); } catch (error) { /* 무시 */ }
  try { localStorage.removeItem(TAROT_BIRTH_KEY); } catch (error) { /* 무시 */ }
}

/* v76 — 상대방 정보(saju_partner_v1)는 첫 화면 궁합 칸이 자동 저장한다.
   /saju 궁합 폼에서도 저장돼 있다는 걸 알리고, 한 번에 지울 수 있게 한다. */
function readPartnerSaved() {
  try {
    const saved = JSON.parse(localStorage.getItem(PARTNER_KEY) || 'null');
    return saved && saved.birth ? saved : null;
  } catch (error) { return null; }
}

function renderPartnerSavedBar(noteText) {
  const box = $('saved-partner');
  if (!box) return;
  const saved = readPartnerSaved();
  if (!saved) { box.hidden = true; return; }
  const b = saved.birth;
  const g = b.g === 'female' ? '여성' : (b.g === 'male' ? '남성' : '성별 모름');
  const time = (typeof b.h === 'number' && b.h >= 0) ? ` ${String(b.h).padStart(2, '0')}시` : ' 시각 모름';
  const cal = b.cal === 'lunar' ? `음력${b.leap ? ' 윤달' : ''}` : '양력';
  const valueEl = $('saved-partner-value');
  if (valueEl) valueEl.textContent = `${saved.name ? saved.name + ' · ' : ''}${b.y}년 ${b.m}월 ${b.d}일${time} · ${g} · ${cal}`;
  box.hidden = false;
  if (noteText) {
    const note = $('saved-partner-note');
    if (note) {
      note.textContent = noteText;
      note.hidden = false;
      window.setTimeout(() => { note.hidden = true; }, 6000);
    }
  }
}

$('saved-partner-clear')?.addEventListener('click', () => {
  try { localStorage.removeItem(PARTNER_KEY); } catch (error) { /* 무시 */ }
  if ($('b-name')) $('b-name').value = '';
  const g = document.querySelector('input[name="b-gender"][value="male"]');
  if (g) g.checked = true;
  const cal = document.querySelector('input[name="b-calendar"][value="solar"]');
  if (cal) cal.checked = true;
  if ($('b-leap-wrap')) $('b-leap-wrap').hidden = true;
  if ($('b-leap')) $('b-leap').checked = false;
  ['b-year', 'b-month', 'b-day', 'b-hour', 'b-minute'].forEach((id) => { if ($(id)) $(id).value = ''; });
  if ($('b-month') && $('b-day')) refreshPersonDays('b');
  renderPartnerSavedBar('저장한 상대방 정보를 지웠어요. 이 기기에서 다시 불러오지 않아요.');
});

function formatProfile(p) {
  const g = p.g === 'female' ? '여성' : (p.g === 'male' ? '남성' : '');
  const cal = p.cal === 'lunar' ? `음력${p.leap ? ' 윤달' : ''}` : '양력';
  const time = (p.hh === null || p.hh === undefined)
    ? '태어난 시각 모름'
    : `${String(p.hh).padStart(2, '0')}:${String(p.mm === null || p.mm === undefined ? 0 : p.mm).padStart(2, '0')}`;
  return `${p.y}년 ${p.m}월 ${p.d}일 ${time}` + (g ? ` · ${g}` : '') + ` · ${cal}`;
}

/* 한 줄 요약 칸에 쓰는 짧은 표기 — 폰 폭에서도 한 줄에 들어가게 */
function formatProfileShort(p) {
  const g = p.g === 'female' ? '여성' : (p.g === 'male' ? '남성' : '');
  const time = (p.hh === null || p.hh === undefined)
    ? ' 시각 모름'
    : ` ${String(p.hh).padStart(2, '0')}:${String(p.mm === null || p.mm === undefined ? 0 : p.mm).padStart(2, '0')}`;
  const cal = p.cal === 'lunar' ? ' · 음력' : '';
  return `${p.y}.${p.m}.${p.d}${time}` + (g ? ` · ${g}` : '') + cal;
}

/* 폼에 지금 적혀 있는 값을 저장한다. (예시 값이면 건너뛴다) */
function saveProfileFromFields(kind) {
  if (exampleMode[kind]) return;

  const val = (id) => { const el = $(id); return el ? el.value : ''; };
  const checked = (sel) => { const el = document.querySelector(sel); return el ? el.value : ''; };
  let p;

  if (kind === 'solo') {
    p = {
      y: Number(val('birth-year')), m: Number(val('birth-month')), d: Number(val('birth-day')),
      hh: val('birth-hour') === '' ? null : Number(val('birth-hour')),
      mm: val('birth-minute') === '' ? null : Number(val('birth-minute')),
      g: checked('input[name="gender"]:checked'),
      cal: checked('input[name="calendar"]:checked') || 'solar',
      leap: Boolean($('is-leap') && $('is-leap').checked),
      jasi: checked('input[name="jasi"]:checked') || 'josi',
      name: ($('name') && $('name').value.trim()) || '',
    };
  } else {
    const prefix = kind === 'today' ? 't' : 'a';   // 궁합은 ‘나’(A) 칸만 저장
    p = {
      y: Number(val(`${prefix}-year`)), m: Number(val(`${prefix}-month`)), d: Number(val(`${prefix}-day`)),
      hh: val(`${prefix}-hour`) === '' ? null : Number(val(`${prefix}-hour`)),
      mm: val(`${prefix}-minute`) === '' ? null : Number(val(`${prefix}-minute`)),
      g: checked(`input[name="${prefix}-gender"]:checked`),
      cal: checked(`input[name="${prefix}-calendar"]:checked`) || 'solar',
      leap: Boolean($(`${prefix}-leap`) && $(`${prefix}-leap`).checked),
      jasi: 'josi',
      name: ($(`${prefix}-name`) && $(`${prefix}-name`).value.trim()) || '',
    };
  }

  if (!p.y || !p.m || !p.d) return;
  writeProfile(p);
  renderSavedBars();
}

/* 저장된 값을 각 폼에 채운다 */
function applyProfile(kind, p) {
  const pick = (sel, v) => { const el = document.querySelector(sel); if (el) el.checked = v; };
  /* 성별은 '남성'·'여성'만 골라 채운다. '모름'(빈 값)을 남성으로 덮어쓰면 여성·모름으로
     저장한 분의 대운 방향이 반대로 계산되고, 다시 저장될 때 값이 굳어 버린다. */
  const pickGender = (name) => {
    const radios = document.querySelectorAll(`input[name="${name}"]`);
    const want = (p.g === 'male' || p.g === 'female') ? p.g : '';
    radios.forEach((r) => { r.checked = want ? r.value === want : false; });
  };

  if (kind === 'solo') {
    $('name').value = p.name || '';
    pickGender('gender');
    const cal = p.cal === 'lunar' ? 'lunar' : 'solar';
    pick(`input[name="calendar"][value="${cal}"]`, true);
    $('leap-wrap').hidden = cal !== 'lunar';
    $('is-leap').checked = cal === 'lunar' && Boolean(p.leap);
    $('lunar-note').hidden = cal !== 'lunar';
    $('lunar-note').textContent = cal === 'lunar'
      ? '음력 날짜를 고르시면 만세력으로 양력 날짜를 함께 계산해 드립니다.' : '';
    $('birth-year').value = String(p.y);
    $('birth-month').value = String(p.m);
    refreshDays();
    $('birth-day').value = String(p.d);
    $('birth-hour').value = (p.hh === null || p.hh === undefined) ? '' : String(p.hh);
    $('birth-minute').value = (p.mm === null || p.mm === undefined) ? '' : String(p.mm);
    pick(`input[name="jasi"][value="${p.jasi === 'yaja' ? 'yaja' : 'josi'}"]`, true);
    return;
  }

  const prefix = kind === 'today' ? 't' : 'a';
  $(`${prefix}-name`).value = p.name || '';
  pickGender(`${prefix}-gender`);
  const cal = p.cal === 'lunar' ? 'lunar' : 'solar';
  pick(`input[name="${prefix}-calendar"][value="${cal}"]`, true);
  $(`${prefix}-leap-wrap`).hidden = cal !== 'lunar';
  $(`${prefix}-leap`).checked = cal === 'lunar' && Boolean(p.leap);
  $(`${prefix}-year`).value = String(p.y);
  $(`${prefix}-month`).value = String(p.m);
  refreshPersonDays(prefix);
  $(`${prefix}-day`).value = String(p.d);
  $(`${prefix}-hour`).value = (p.hh === null || p.hh === undefined) ? '' : String(p.hh);
  $(`${prefix}-minute`).value = (p.mm === null || p.mm === undefined) ? '' : String(p.mm);
}

function renderSavedBars() {
  const p = readProfile();
  PROFILE_FORMS.forEach((f) => {
    const box = $(f.value);
    if (!box) return;
    const host = box.closest('.saved');
    if (!p) { if (host) host.hidden = true; return; }
    box.textContent = formatProfile(p);
    if (host) host.hidden = false;
  });
}

function sayProfileNote(id, text) {
  const el = $(id);
  if (!el) return;
  el.textContent = text;
  el.hidden = false;
  window.setTimeout(() => { el.hidden = true; }, 6000);
}

PROFILE_FORMS.forEach((f) => {
  $(f.load)?.addEventListener('click', () => {
    const p = readProfile();
    if (!p) { renderSavedBars(); return; }
    applyProfile(f.kind, p);
    exampleMode[f.kind] = false;   // 저장해 둔 내 값이므로 ‘예시’ 표시를 끈다
    sayProfileNote(f.note, '생년월일시를 채웠어요. 아래 버튼을 눌러 결과를 보세요.');
    const form = document.querySelector(f.kind === 'solo' ? '#saju-form'
      : f.kind === 'gunghap' ? '#gunghap-form' : '#today-form');
    if (form && form.scrollIntoView) form.scrollIntoView({ behavior: 'smooth', block: 'start' });
  });

  $(f.clear)?.addEventListener('click', () => {
    clearProfile();
    renderSavedBars();
    sayProfileNote(f.note, '저장한 생년월일시를 지웠어요. 지난 타로 기록은 그대로 남습니다.');
  });
});

/* 사용자가 직접 값을 건드리면 ‘예시’ 표시를 끈다 */
[['saju-form', 'solo'], ['gunghap-form', 'gunghap'], ['today-form', 'today']].forEach(([id, kind]) => {
  const form = $(id);
  if (!form) return;
  form.addEventListener('input', () => { exampleMode[kind] = false; });
  form.addEventListener('change', () => { exampleMode[kind] = false; });
});

renderSavedBars();

/* ===================================================================== */
/* 저장된 정보가 있으면 /saju 에 들어오자마자 불러와 풀이를 시작한다       */
/*  - 한 번 저장해 둔 분이 ‘이 정보 불러오기’를 또 누르지 않게             */
/*  - 폼은 한 줄 요약(저장된 내 정보 · 수정)으로 접어 두어 스크롤을 줄인다  */
/* ===================================================================== */

function soloFormCard() {
  const el = $('saju-form');
  return el ? el.closest('.form-card') : null;
}

function expandSoloForm() {
  const card = soloFormCard();
  const line = $('saved-line');
  if (card) card.classList.remove('is-collapsed');
  if (line) line.hidden = true;
}

function collapseSoloForm(p) {
  const card = soloFormCard();
  const line = $('saved-line');
  const text = $('saved-line-text');
  if (!card || !line || !text) return;
  text.textContent = `저장된 내 정보 · ${formatProfileShort(p)}`;
  line.hidden = false;
  card.classList.add('is-collapsed');
}

$('saved-line-edit')?.addEventListener('click', () => {
  expandSoloForm();
  window.setTimeout(() => $('name')?.focus({ preventScroll: true }), 120);
});

(function autoLoadSavedProfile() {
  const p = readProfile();
  if (!p) return;

  /* v76 — 화면에서 고를 수 있는 연도(1901~올해) 밖의 저장값은 조용히 ‘날짜를 모두 골라 주세요’로
     뭉개지 말고, 무엇이 문제인지 정확히 알려 준다. (예: 예전에 저장된 2030년생 → 만 -3세 방지) */
  const minYear = 1901, maxYear = NOW.getFullYear();
  if (p.y < minYear || p.y > maxYear) {
    const msg = `저장된 생년월일의 연도(${p.y}년)는 화면에서 고를 수 있는 범위(${minYear}~${maxYear}년)를 벗어났어요. 생년월일을 다시 골라 주세요.`;
    if (initialPanel === 'solo') {
      expandSoloForm();
      showError(msg);
    } else {
      const box = $(initialPanel === 'gunghap' ? 'gunghap-error' : 'today-error');
      if (box) { box.textContent = msg; box.hidden = false; }
    }
    return;
  }

  // 지금 보고 있는 화면의 칸에 저장된 값을 채운다.
  if (initialPanel === 'solo') {
    applyProfile('solo', p);
    exampleMode.solo = false;
    collapseSoloForm(p);
    // 저장된 값으로 바로 풀이를 시작한다(결과로 화면을 끌어내리지 않는다).
    suppressResultScroll = true;
    if (typeof form.requestSubmit === 'function') form.requestSubmit();
    else form.dispatchEvent(new Event('submit', { cancelable: true }));
    window.setTimeout(() => { suppressResultScroll = false; }, 600);
    return;
  }

  if (initialPanel === 'gunghap') {
    applyProfile('gunghap', p);
    exampleMode.gunghap = false;
    return;
  }

  if (initialPanel === 'today') {
    applyProfile('today', p);
    exampleMode.today = false;
    const todayForm = $('today-form');
    suppressResultScroll = true;
    if (todayForm) {
      if (typeof todayForm.requestSubmit === 'function') todayForm.requestSubmit();
      else todayForm.dispatchEvent(new Event('submit', { cancelable: true }));
    }
    window.setTimeout(() => { suppressResultScroll = false; }, 600);
  }
})();
