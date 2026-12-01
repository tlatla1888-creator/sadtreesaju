/* app.js — 화면 조작과 결과 그리기
 * 계산은 manseryeok.js, 해설 문장은 contents.js가 맡습니다.
 */
import { computeSaju, STEMS, STEM_KO, BRANCH_KO, ELEMENTS } from './manseryeok.js';
import { STEM_PROFILES, ELEMENT_PROFILES, describeElements, buildSampleReading } from './contents.js';

const $ = (id) => document.getElementById(id);
const JIJIN = ['자시', '축시', '인시', '묘시', '진시', '사시', '오시', '미시', '신시', '유시', '술시', '해시'];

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

const now = new Date();
const thisYear = now.getFullYear();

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

function daysInMonth(year, month, isLunar, isLeap) {
  if (!year || !month) return 31;
  if (!isLunar) return new Date(year, month, 0).getDate();
  return 30; // 음력은 윤달·월 크기에 따라 29·30일. 실제 검증은 계산 단계에서 한다.
}

function refreshDays() {
  const year = Number($('birth-year').value);
  const month = Number($('birth-month').value);
  const isLunar = document.querySelector('input[name="calendar"]:checked').value === 'lunar';
  const isLeap = $('is-leap').checked;
  const total = daysInMonth(year, month, isLunar, isLeap);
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

  lastResult = {
    name: $('name').value.trim(),
    gender: document.querySelector('input[name="gender"]:checked').value,
    calendar,
    jasiMode,
    result,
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

function render(ctx) {
  const { result, name } = ctx;
  const resultEl = $('result');
  resultEl.hidden = false;

  $('result-owner').textContent = name ? `${name} 님의 사주` : '사주의 여덟 글자';

  const lunar = result.lunar;
  const lunarText = `${lunar.year}년 ${lunar.isLeapMonth ? '윤' : ''}${lunar.month}월 ${lunar.day}일`;
  $('result-dates').innerHTML = ''
    + `양력 ${formatDate(result.solar)} · 음력 ${lunarText}<br>`
    + `입춘 ${formatTerm(result.yearTerm)} · ${result.monthTerm.name} ${formatTerm(result.monthTerm)} 기준`;

  // 여덟 글자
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
    const div = document.createElement('div');
    div.className = `pillar${key === 'day' ? ' pillar--day' : ''}${p ? '' : ' pillar--empty'}`;
    if (!p) {
      div.innerHTML = `<span class="pillar__label">${label}<em>${hanja}</em></span>
        <span class="pillar__hanja">?</span><span class="pillar__hanja">?</span>
        <span class="pillar__ko">시각 모름</span>`;
    } else {
      div.innerHTML = `
        <span class="pillar__label">${label}<em>${hanja}</em></span>
        <span class="pillar__hanja">${p.stemChar}</span>
        <span class="pillar__hanja">${p.branchChar}</span>
        <span class="pillar__ko">${p.stemKo}${p.branchKo}</span>
        <span class="pillar__els">
          <span class="pillar__el el--${p.stemElement}">${p.stemElement}</span>
          <span class="pillar__el el--${p.branchElement}">${p.branchElement}</span>
        </span>`;
    }
    pillarsEl.appendChild(div);
  });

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

  resultEl.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

/* ---------------- AI 풀이 ---------------- */

async function requestReading(ctx) {
  const sectionsEl = $('ai-sections');
  const badge = $('ai-badge');
  const note = $('ai-note');

  badge.textContent = '풀이 중';
  badge.classList.remove('badge--live');
  note.textContent = '사주를 따뜻한 말로 풀어 드리고 있습니다.';
  sectionsEl.innerHTML = '<div class="ai-loading"><span class="spinner"></span><span>잠시만 기다려 주세요…</span></div>';

  const payload = {
    name: ctx.name || null,
    gender: ctx.gender,
    calendar: ctx.calendar,
    birth: {
      solar: ctx.result.solar,
      lunar: ctx.result.lunar,
      hour: ctx.result.birthHour,
      hasTime: ctx.result.hasTime,
    },
    saju: {
      pillars: ['year', 'month', 'day', 'time'].map((k) => ctx.result.pillars[k] && {
        position: k,
        text: ctx.result.pillars[k].text,
        stem: ctx.result.pillars[k].stemChar,
        branch: ctx.result.pillars[k].branchChar,
      }).filter(Boolean),
      elements: ctx.result.elements,
      dayMaster: ctx.result.dayMaster,
      dayMasterElement: ctx.result.dayMasterElement,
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
    reading = null; // 미리보기(정적 호스팅)에서는 서버가 없다. 아래 샘플로 넘어간다.
  }

  if (reading && reading.sections) {
    badge.textContent = 'AI 실시간 풀이';
    badge.classList.add('badge--live');
    note.textContent = '타고난 여덟 글자와 지금의 때를 함께 읽어 드린 풀이입니다.';
    sectionsEl.innerHTML = '';
    reading.sections.forEach((section) => {
      const block = document.createElement('div');
      block.className = 'ai-block';
      block.innerHTML = `<h3 class="ai-block__title">${escapeHtml(section.title)}</h3>
        <p class="ai-block__body">${escapeHtml(section.body)}</p>`;
      sectionsEl.appendChild(block);
    });
    return;
  }

  // 샘플 풀이
  const sample = buildSampleReading(ctx.result);
  badge.textContent = '미리보기 샘플';
  badge.classList.remove('badge--live');
  note.textContent = '지금은 AI 키 없이 보는 미리보기라, 계산된 사주에 맞춰 준비해 둔 예시 문장을 보여 드립니다. '
    + '서버에 AI 키를 넣으면 이 자리에 실시간으로 쓴 풀이가 들어갑니다.';
  sectionsEl.innerHTML = '';
  sample.forEach((section) => {
    const block = document.createElement('div');
    block.className = 'ai-block';
    block.innerHTML = `<h3 class="ai-block__title">${escapeHtml(section.title)}</h3>
      <p class="ai-block__body">${escapeHtml(section.body)}</p>`;
    sectionsEl.appendChild(block);
  });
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
if ('serviceWorker' in navigator) {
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

