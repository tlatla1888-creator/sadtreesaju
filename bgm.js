/* bgm.js — 사주·타로 화면 공통 배경음악 「빗방울 연습곡」
 * - index.html(첫 화면 사주·타로)와 saju.html(내 사주 풀이·궁합·오늘의 운세)에서 같이 쓴다.
 * - 처음에는 꺼진 채로 두고, 머리말 오른쪽의 작은 알약 버튼을 누르면 은은한 볼륨으로 반복 재생한다.
 * - 켜 둔 상태는 localStorage 에 남겨 페이지를 옮겨도(/ ↔ /saju) 이어서 들을 수 있게 한다.
 *   (브라우저가 새 화면에서 자동 재생을 막으면, 첫 터치에 이어서 재생한다.)
 */
(function () {
  'use strict';

  if (window.__sadtreeBgm) return; // 두 번 불러도 한 번만
  window.__sadtreeBgm = true;

  var AUDIO_SRC = 'audio/raindrop-etude.mp3';
  var STORE_KEY = 'sadtree.bgm';
  var VOLUME = 0.4;

  var audio = null;
  var btn = null;
  var ico = null;
  var label = null;
  var intent = false;      // 사용자가 켜 두기로 한 상태
  var gestureArmed = false;
  var failed = false;

  function readIntent() {
    try { return localStorage.getItem(STORE_KEY) === 'on'; } catch (e) { return false; }
  }

  function writeIntent(on) {
    try { localStorage.setItem(STORE_KEY, on ? 'on' : 'off'); } catch (e) {}
  }

  function ensureAudio() {
    if (audio) return audio;
    audio = new Audio();
    audio.src = AUDIO_SRC;
    audio.loop = true;
    audio.preload = 'auto';
    audio.volume = VOLUME;        // 은은하게
    audio.setAttribute('playsinline', '');
    audio.setAttribute('aria-hidden', 'true');
    audio.hidden = true;          // 화면에는 보이지 않게 (컨트롤 없이 소리만)
    audio.style.display = 'none';
    audio.addEventListener('playing', function () {
      failed = false;
      disarmGestureResume();   // 소리가 나면 첫 터치 감시는 끝
      render();
    });
    audio.addEventListener('pause', render);
    audio.addEventListener('error', function () {
      failed = true;
      render();
    });
    if (document.body) document.body.appendChild(audio);
    return audio;
  }

  /* 브라우저가 자동 재생을 막았을 때: 첫 터치·키 입력에 이어서 재생 */
  function armGestureResume() {
    if (gestureArmed || !intent) return;
    gestureArmed = true;
    var events = ['pointerdown', 'touchstart', 'keydown', 'click'];
    var onGesture = function (event) {
      // 음악 버튼을 직접 누른 것은 버튼이 알아서 처리한다 (두 번 처리되지 않게)
      if (btn && event.target && btn.contains(event.target)) return;
      disarmGestureResume();
      if (!intent || !audio || !audio.paused) return;
      var p = audio.play();
      if (p && p.catch) p.catch(function () {});
    };
    events.forEach(function (name) {
      document.addEventListener(name, onGesture, true);
    });
    window.__sadtreeBgmDisarm = function () {
      events.forEach(function (name) {
        document.removeEventListener(name, onGesture, true);
      });
    };
  }

  function disarmGestureResume() {
    if (!gestureArmed) return;
    gestureArmed = false;
    if (window.__sadtreeBgmDisarm) window.__sadtreeBgmDisarm();
  }

  function play() {
    var a = ensureAudio();
    if (!a.paused) return Promise.resolve();
    var p = a.play();
    if (p && p.catch) {
      return p.catch(function () {
        armGestureResume();   // 정책에 막히면 첫 터치에 이어서
        render();
      });
    }
    return Promise.resolve();
  }

  function enable() {
    intent = true;
    writeIntent(true);
    play().then(render, render);
    render();
  }

  function disable() {
    intent = false;
    writeIntent(false);
    disarmGestureResume();
    if (audio && !audio.paused) audio.pause();
    render();
  }

  function toggle() {
    // 실제로 소리가 나고 있으면 끄고, 아니면 (첫 터치를 기다리던 중이어도) 켠다
    if (audio && !audio.paused) disable();
    else enable();
  }

  function render() {
    if (!btn) return;
    var playing = !!(audio && !audio.paused);
    var waiting = intent && !playing && !failed;   // 켜 두었지만 아직 첫 터치를 기다리는 중
    btn.dataset.state = playing ? 'playing' : (waiting ? 'waiting' : (failed ? 'error' : 'off'));
    btn.setAttribute('aria-pressed', playing || waiting ? 'true' : 'false');
    ico.textContent = playing || waiting ? '🎵' : '🔇';
    if (playing) {
      label.textContent = '빗방울 연습곡';
      btn.setAttribute('aria-label', '배경음악 끄기 — 빗방울 연습곡 재생 중');
      btn.title = '배경음악 끄기';
    } else if (waiting) {
      label.textContent = '빗방울 연습곡';
      btn.setAttribute('aria-label', '배경음악 준비됨 — 화면을 한 번 누르면 이어서 재생됩니다');
      btn.title = '화면을 한 번 누르면 음악이 이어집니다';
    } else if (failed) {
      label.textContent = '음악';
      btn.setAttribute('aria-label', '배경음악을 불러오지 못했습니다 — 다시 눌러 보기');
      btn.title = '음악을 불러오지 못했습니다';
    } else {
      label.textContent = '음악';
      btn.setAttribute('aria-label', '배경음악 켜기 — 빗방울 연습곡');
      btn.title = '빗방울 연습곡 듣기';
    }
  }

  /* 화면 맨 위(머리말)에 자리가 있으면 거기에, 없으면 오른쪽 아래에 띄운다 */
  function syncBannerOffset() {
    if (!btn || !btn.classList.contains('bgm-btn--float')) return;
    var banner = document.getElementById('install-banner');
    var h = banner && !banner.hidden ? banner.offsetHeight : 0;
    btn.style.setProperty('--bgm-lift', h ? (h + 8) + 'px' : '0px');
  }

  function injectStyles() {
    if (document.getElementById('bgm-style')) return;
    var style = document.createElement('style');
    style.id = 'bgm-style';
    style.textContent = [
      '.bgm-slot{display:flex;justify-content:flex-end;align-items:center;margin:0 0 .35rem;min-height:0;text-align:right}',
      '.bgm-btn{',
      '  display:inline-flex;align-items:center;gap:6px;',
      '  max-width:100%;min-height:44px;padding:7px 14px;',
      '  font-family:inherit;font-size:14px;font-weight:700;letter-spacing:-.01em;line-height:1.2;',
      '  color:#4a3520;background:rgba(253,248,236,.94);',
      '  border:1px solid rgba(116,94,56,.32);border-radius:999px;',
      '  box-shadow:0 2px 8px rgba(58,43,24,.12);',
      '  -webkit-backdrop-filter:blur(6px);backdrop-filter:blur(6px);',
      '  cursor:pointer;white-space:nowrap;-webkit-tap-highlight-color:transparent;',
      '  transition:background .2s ease,box-shadow .2s ease;',
      '}',
      '.bgm-btn--float{',
      '  position:fixed;right:max(12px,env(safe-area-inset-right,0px));',
      '  bottom:calc(14px + env(safe-area-inset-bottom,0px) + var(--bgm-lift,0px));',
      '  z-index:55;box-shadow:0 4px 14px rgba(58,43,24,.16);',
      '  transition:bottom .2s ease,background .2s ease,box-shadow .2s ease;',
      '}',
      '.bgm-btn:hover{background:#fffdf8;box-shadow:0 4px 12px rgba(58,43,24,.16)}',
      '.bgm-btn:active{transform:scale(.97)}',
      '.bgm-btn:focus-visible{outline:2px solid #96702a;outline-offset:2px}',
      '.bgm-btn__ico{font-size:15px;line-height:1}',
      '.bgm-btn[data-state="playing"]{background:rgba(240,224,182,.95);border-color:rgba(150,112,42,.45);color:#5a3f12}',
      '.bgm-btn[data-state="playing"] .bgm-btn__ico{animation:bgmBreath 2.6s ease-in-out infinite}',
      '.bgm-btn[data-state="waiting"]{opacity:.9}',
      '.bgm-btn[data-state="error"]{color:#96413a}',
      '@keyframes bgmBreath{0%,100%{opacity:.55}50%{opacity:1}}',
      '@media (prefers-reduced-motion:reduce){.bgm-btn__ico{animation:none!important}.bgm-btn{transition:none}}',
      '@media (max-width:360px){.bgm-btn{font-size:13px;padding:6px 11px}}',
    ].join('\n');
    document.head.appendChild(style);
  }

  function buildButton() {
    btn = document.createElement('button');
    btn.type = 'button';
    btn.id = 'bgm-btn';
    btn.className = 'bgm-btn';
    btn.dataset.state = 'off';
    btn.setAttribute('aria-pressed', 'false');
    btn.setAttribute('aria-label', '배경음악 켜기 — 빗방울 연습곡');
    btn.title = '빗방울 연습곡 듣기';

    ico = document.createElement('span');
    ico.className = 'bgm-btn__ico';
    ico.setAttribute('aria-hidden', 'true');
    ico.textContent = '🔇';

    label = document.createElement('span');
    label.className = 'bgm-btn__label';
    label.textContent = '음악';

    btn.appendChild(ico);
    btn.appendChild(label);

    btn.addEventListener('click', function (event) {
      event.preventDefault();
      toggle();
    });

    var slot = document.querySelector('[data-bgm-slot]');
    if (slot) {
      slot.appendChild(btn);
      return;
    }

    /* 자리가 없는 화면은 오른쪽 아래에 띄운다 */
    btn.classList.add('bgm-btn--float');
    document.body.appendChild(btn);

    var banner = document.getElementById('install-banner');
    if (banner && window.MutationObserver) {
      new MutationObserver(syncBannerOffset).observe(banner, {
        attributes: true, attributeFilter: ['hidden', 'class', 'style'],
      });
    }
    window.addEventListener('resize', syncBannerOffset);
    syncBannerOffset();
  }

  function init() {
    if (document.getElementById('bgm-btn')) return;
    injectStyles();
    buildButton();
    intent = readIntent();
    render();
    if (intent) {
      /* 앞 화면에서 켜 두었으면 이어서 들려준다. 막히면 첫 터치에 이어서. */
      play().then(render, render);
    }
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
