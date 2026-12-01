/* app.js — 화면 조작과 결과 그리기
 * 계산은 manseryeok.js, 해설 문장은 contents.js가 맡습니다.
 */
import {
  computeSaju, analyzeChart, computeSewun, computeMonthly, computeAuspiciousDays,
  analyzeLove, analyzeCareer, analyzeCompanion,
  STEMS, STEM_KO, BRANCH_KO, ELEMENTS,
} from './manseryeok.js';
import {
  STEM_PROFILES, ELEMENT_PROFILES, describeElements,
  buildWealthFacts, buildHealthFacts, buildLoveFacts, buildCareerFacts, buildCompanionFacts,
  buildShenshaList, buildDaewunRows, monthActions, yongsinPlaces,
  buildSampleReading,
} from './contents.js';

const $ = (id) => document.getElementById(id);
const JIJIN = ['자시', '축시', '인시', '묘시', '진시', '오시', '미시', '신시', '유시', '술시', '해시'];
const WEEKDAYS = ['일', '월', '화', '수', '목', '금', '토'];
const NOW = new Date();
const READING_YEAR = NOW.getFullYear() + 1;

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
});

/* ---------------- 계산과 그리기 ---------------- */

const form = $('saju-form');
const errorBox = $('form-error');
let lastResult = null;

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

  const calendar = document.querySelector('input[name="calendar"]:checked').value;
  const hasTime = hourRaw !== '';
  const jasiMode = document.querySelector('input[name="jasi"]:checked').value;
  const gender = document.querySelector('input[name="gender"]:checked').value;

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

  const analysis = analyzeChart(result, { gender, currentYear: NOW.getFullYear() });
  const seun = computeSewun(result, READING_YEAR);
  const months = computeMonthly(result, READING_YEAR);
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
  충: '서로 부딪혀 흔들리는 자리 — 바꾸려 들면 탈이 납니다',
  형: '안에서 긁히는 자리 — 말과 일이 꼬이기 쉽습니다',
  파: '중간에 어긋나는 자리 — 약속이 깨지기 쉽습니다',
  해: '겉은 좋은데 속으로 상하는 자리',
  천간합: '마음이 묶여 한 방향으로 가는 자리',
  천간충: '겉의 뜻과 속의 뜻이 부딪히는 자리',
};

function render(ctx) {
  const { result, analysis } = ctx;
  const resultEl = $('result');
  resultEl.hidden = false;

  $('result-owner').textContent = ctx.name ? `${ctx.name} 님의 사주` : '사주의 여덟 글자';

  const lunar = result.lunar;
  const lunarText = `${lunar.year}년 ${lunar.isLeapMonth ? '윤' : ''}${lunar.month}월 ${lunar.day}일`;
  $('result-dates').innerHTML = ''
    + `양력 ${formatDate(result.solar)} · 음력 ${lunarText}<br>`
    + `입춘 ${formatTerm(result.yearTerm)} · ${result.monthTerm.name} ${formatTerm(result.monthTerm)} 기준`;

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
  $('pillars-caption').textContent = '큰 글자 위의 작은 글씨가 십성(十星)입니다. '
    + '나를 뜻하는 일간(일주 위 칸)을 기준으로, 각 글자가 나에게 어떤 역할을 하는지 보여 줍니다.';

  // 오행
  const counts = result.elements;
  const total = Object.values(counts).reduce((a, b) => a + b, 0) || 1;
  const elementsEl = $('elements');
  elementsEl.innerHTML = '';
  ELEMENTS.forEach((el) => {
    const count = counts[el];
    const pct = Math.round((count / total) * 100);
    const row = document.createElement('div');
    row.className = 'el-row';
    row.innerHTML = `
      <span class="el-row__name el--${el}">${el}<em>(${ELEMENT_PROFILES[el].name.slice(2, 3)})</em></span>
      <span class="el-row__bar"><span class="el-row__fill fill--${el}" style="width:${pct}%"></span></span>
      <span class="el-row__count">${count}개</span>`;
    elementsEl.appendChild(row);
  });
  $('elements-summary').textContent = describeElements(counts);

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
  renderMonths(ctx);
  renderDays(ctx);

  resultEl.scrollIntoView({ behavior: 'smooth', block: 'start' });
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
    if (seen.has(animal)) return;
    seen.add(animal);
    const span = document.createElement('span');
    span.className = `chip chip--zodiac${kind === 'avoid' ? ' chip--avoid' : ''}`;
    span.textContent = `${animal}띠`;
    el.appendChild(span);
  };
  companion.cheoneul.forEach((c) => add(c.animal, 'good'));
  companion.hap.forEach((h) => add(h.animal, 'good'));
  companion.avoid.forEach((a) => add(a.animal, 'avoid'));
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
    span.innerHTML = `${group} <b>${count}</b> <em>${GROUP_NOTE[group]}</em>`;
    chipsEl.appendChild(span);
  });

  const many = GROUP_ORDER.filter((g) => tg[g] === maxCount && maxCount > 0);
  const few = GROUP_ORDER.filter((g) => tg[g] === Math.min(...Object.values(tg)));
  $('ten-god-note').textContent =
    `${many.join('·')}이 가장 많고 ${few.join('·')}이 가장 적습니다. `
    + `일간의 힘은 ${analysis.strength.verdict}(${analysis.strength.supportPct}%)이고, `
    + `용신은 ${analysis.yongsin.yongsin.join('·')}, 기신은 ${analysis.yongsin.gisin.join('·') || '없음'}입니다. `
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
      li.innerHTML = `<span class="shensha__name">${escapeHtml(s.name)}</span>`
        + `<span class="shensha__at">${escapeHtml(s.at)}</span><br>`
        + `<span class="shensha__text">${escapeHtml(s.text)}</span>`;
      shenshaEl.appendChild(li);
    });
  }

  // 대운
  const rows = buildDaewunRows(analysis.daewun);
  const now = analysis.daewun.current;
  const dir = analysis.daewun.forward ? '순행' : '역행';
  $('daewun-note').textContent = now
    ? `대운은 ${dir}이라 ${analysis.daewun.startAge}세에 첫 대운이 들어와 10년마다 바뀝니다. `
      + `지금은 ${now.pillar.text} 대운(만 ${now.ageFrom}~${now.ageTo}세, ${now.yearFrom}~${now.yearTo}년) — `
      + `${now.stemTenGod}·${now.branchTenGod}의 때입니다.`
    : `대운은 ${dir}으로 흐릅니다.`;
  const daewunEl = $('daewun');
  daewunEl.innerHTML = '';
  rows.forEach((r) => {
    const div = document.createElement('div');
    div.className = `daewun__row${r.current ? ' daewun__row--now' : ''}`;
    div.innerHTML = `<span class="daewun__pillar">${escapeHtml(r.pillar)}</span>
      <span class="daewun__ages">${escapeHtml(r.ages)}</span>
      <span class="daewun__gods">${escapeHtml(r.gods)}</span>`;
    daewunEl.appendChild(div);
  });

  // 합과 충
  const relEl = $('relations');
  relEl.innerHTML = '';
  if (!analysis.relations.length) {
    relEl.innerHTML = '<li>여덟 글자 사이에 특별한 합이나 충이 없습니다. 곧고 단순한 구조입니다.</li>';
  } else {
    analysis.relations.forEach((r) => {
      const li = document.createElement('li');
      li.innerHTML = `<b>${escapeHtml(r.text)}</b> (${escapeHtml(r.where)}) — `
        + `<span>${escapeHtml(REL_MEANING[r.type] || '')}</span>`;
      relEl.appendChild(li);
    });
  }
}

/* ---------------- 월별 운세 ---------------- */

function renderMonths(ctx) {
  const { months, seun } = ctx;
  const eyebrow = $('months-eyebrow');
  if (eyebrow) {
    eyebrow.textContent = `${seun.year}년 · ${STEM_KO[seun.pillar.stem]}${BRANCH_KO[seun.pillar.branch]}년(`
      + `${seun.pillar.text}年)`;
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
          <span class="month__no">${m.month}월</span>
          <span class="month__ganji">${m.pillar.text}</span>
          <span class="month__line">${escapeHtml(`${m.stemTenGod}·${m.branchTenGod} · ${relLine}`)}</span>
        </span>
        <span class="grade grade--${m.grade}">${m.grade}</span>
      </summary>
      <div class="month__body">
        <p class="month__period">${m.period.from.month}월 ${m.period.from.day}일 ~ ${m.period.to.month}월 ${m.period.to.day}일</p>
        <p class="month__advice" data-advice>${escapeHtml(defaultMonthText(m))}</p>
        <div class="month__actions">
          ${actions.goodFor.length ? `<p class="month__act month__act--good"><b>하면 좋은 일</b>${escapeHtml(actions.goodFor.join(' · '))}</p>` : ''}
          ${actions.avoid.length ? `<p class="month__act month__act--bad"><b>피할 일</b>${escapeHtml(actions.avoid.join(' · '))}</p>` : ''}
        </div>
      </div>`;
    wrap.appendChild(details);
  });
  // 내년 운세를 보는 중이면 1월을, 올해 운세면 이번 달을 펼쳐 둔다.
  const firstOpen = READING_YEAR > NOW.getFullYear()
    ? months[0]
    : (months.find((m) => m.month >= NOW.getMonth() + 1) || months[0]);
  const first = wrap.querySelector(`.month[data-month="${firstOpen.month}"]`);
  if (first) first.open = true;
}

function defaultMonthText(m) {
  const rel = m.relations.filter((r) => ['충', '형', '파', '해'].includes(r.type));
  const relText = rel.length ? rel.map((r) => r.text).join(', ') + '이 걸려 있습니다.' : '사주와 부딪히는 자리는 없습니다.';
  return `${m.pillar.text}月은 ${m.stemTenGod}과 ${m.branchTenGod}이 함께 오는 달입니다. ${relText}`;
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
            ${d.good.length ? `<p class="month__act month__act--good"><b>하면 좋은 일</b>${escapeHtml(d.good.join(' · '))}</p>` : ''}
            ${d.avoid.length ? `<p class="month__act month__act--bad"><b>피할 일</b>${escapeHtml(d.avoid.join(' · '))}</p>` : ''}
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

  fill($('days-good'), goodList, '이 기간에는 크게 길한 날이 없습니다. 평범한 날 중에서 고르세요.');
  fill($('days-bad'), badList, '이 기간에는 크게 조심할 날이 없습니다. 마음 편히 지내셔도 됩니다.');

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
      ${d.good.length ? `<p class="month__act month__act--good"><b>하면 좋은 일</b>${escapeHtml(d.good.join(' · '))}</p>` : ''}
      ${d.avoid.length ? `<p class="month__act month__act--bad"><b>피할 일</b>${escapeHtml(d.avoid.join(' · '))}</p>` : ''}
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

function fillSections(reading, sample) {
  const byKey = {};
  (reading.sections || []).forEach((s) => { byKey[s.key] = s; });
  const sampleByKey = {};
  ((sample && sample.sections) || []).forEach((s) => { sampleByKey[s.key] = s; });

  const put = (el, section, mine) => {
    if (!el) return;
    el.innerHTML = '';
    el.classList.toggle('fortune__ai--sample', !mine && Boolean(section));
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

  put($('wealth-ai'), byKey.wealth || sampleByKey.wealth, Boolean(byKey.wealth));
  put($('health-ai'), byKey.health || sampleByKey.health, Boolean(byKey.health));
  put($('love-ai'), byKey.love || sampleByKey.love, Boolean(byKey.love));
  put($('career-ai'), byKey.career || sampleByKey.career, Boolean(byKey.career));
  put($('companion-ai'), byKey.companion || sampleByKey.companion, Boolean(byKey.companion));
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

  badge.textContent = '풀이 중';
  badge.classList.remove('badge--live');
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
    badge.textContent = 'AI 실시간 풀이';
    badge.classList.add('badge--live');
    note.textContent = '여덟 글자·십성·합충·대운·세운을 근거로 쓴 풀이입니다. 사람마다 사주가 달라 근거도 달라집니다.';
    fillSections(reading, sample);
    applyMonths(reading);
    return;
  }

  // 샘플 풀이
  badge.textContent = '미리보기 샘플';
  badge.classList.remove('badge--live');
  note.textContent = 'AI 풀이가 지금은 닿지 않아(잠시 한도·응답 지연), 계산된 사주에 맞춰 준비해 둔 예시 문장을 보여 드립니다. 잠시 뒤 다시 보시면 실시간 풀이로 바뀝니다.';
  fillSections(sample, sample);
  applyMonths(sample);
}

function buildPayload(ctx) {
  const { result, analysis, seun, months, love, career, companion } = ctx;
  const keys = ['year', 'month', 'day', 'time'];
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
    saju: {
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
      },
      yongsin: { ...analysis.yongsin, places: yongsinPlaces(analysis.yongsin) },
      shensha: analysis.shensha.map((s) => ({ name: s.name, at: s.at.join('·'), text: s.text })),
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
    },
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
      hap: companion.hap.map((h) => ({
        char: h.char, animal: h.animal, types: h.types, bases: h.bases, already: h.already,
      })),
      avoid: companion.avoid.map((a) => ({
        char: a.char, animal: a.animal, types: a.types, notes: a.notes,
      })),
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
