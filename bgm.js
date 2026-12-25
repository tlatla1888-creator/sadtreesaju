/* bgm.js — 사주·타로 화면 공통 배경음악 「빗방울 연습곡」 (v79)
 * - 화면에 ‘음악’ 버튼을 두지 않는다.
 * - 브라우저 자동 재생 정책에 맞춰: 허용되면 바로, 막히면 첫 사용자 터치/클릭·키 입력 때
 *   아주 낮은 볼륨(0.06)으로 3.2초에 걸쳐 잔잔하게 페이드인하며 반복 재생한다.
 * - v79 — 앱/탭을 벗어나면(visibilitychange·pagehide·beforeunload) 즉시 정지하고,
 *   돌아오면 원래 재생 중이었을 때만 조용히 페이드인으로 재개한다.
 * - index.html(대문·타로/사주 보기)와 saju.html(정통 사주)에서 같이 쓴다.
 * - 오류는 조용히 삼키고 콘솔에 아무것도 남기지 않는다.
 */
(function () {
  'use strict';

  if (window.__sadtreeBgm) return; // 두 번 불러도 한 번만
  window.__sadtreeBgm = true;

  var AUDIO_SRC = 'audio/raindrop-etude.mp3';
  var TARGET_VOLUME = 0.06;    // v79 — 아주 작고 잔잔하게(0.055~0.065)
  var FADE_MS = 3200;          // v79 — 첫 소리부터 목표 볼륨까지 3.2초에 걸쳐 천천히
  var FADE_STEP_MS = 65;
  var GESTURES = ['pointerdown', 'touchstart', 'keydown', 'click'];

  var audio = null;
  var started = false;         // 재생을 시작했는지(재생 중이거나 시작 중)
  var faded = false;
  var fadeTimer = null;
  var armed = false;
  var failed = false;
  var wasPlaying = false;      // 자리를 비울 때 재생 중이었는지

  /* v79 — 탭·앱을 벗어나면 즉시 정지 */
  function pauseNow() {
    if (!audio) return;
    try { wasPlaying = !audio.paused && !audio.ended; } catch (e) { wasPlaying = false; }
    if (fadeTimer) { window.clearInterval(fadeTimer); fadeTimer = null; }
    faded = false;
    try { audio.pause(); } catch (e) {}
  }

  /* 다시 화면으로 돌아오면 — 원래 재생 중이었을 때만 조용히 페이드인으로 재개 */
  function resumeIfWasPlaying() {
    if (!audio || !started || failed || document.hidden || !wasPlaying) return;
    var p = null;
    try { p = audio.play(); } catch (e) { return; }
    if (p && typeof p.then === 'function') {
      p.then(function () { faded = false; fadeIn(); }, function () {});
    } else {
      faded = false;
      fadeIn();
    }
  }

  function ensureAudio() {
    if (audio) return audio;
    try {
      audio = new Audio();
      audio.src = AUDIO_SRC;
      audio.loop = true;
      audio.preload = 'auto';
      audio.volume = 0;
      audio.setAttribute('playsinline', '');
      audio.setAttribute('aria-hidden', 'true');
      audio.hidden = true;
      audio.style.display = 'none';
      audio.addEventListener('error', function () { failed = true; disarm(); });
      if (document.body) document.body.appendChild(audio);
    } catch (e) { audio = null; }
    return audio;
  }

  function fadeIn() {
    if (faded || fadeTimer || !audio) return;
    faded = true;
    var steps = Math.max(1, Math.round(FADE_MS / FADE_STEP_MS));
    var n = 0;
    try { audio.volume = 0; } catch (e) {}
    fadeTimer = window.setInterval(function () {
      n++;
      try {
        var v = TARGET_VOLUME * (n / steps);
        audio.volume = v > TARGET_VOLUME ? TARGET_VOLUME : v;
      } catch (e) {}
      if (n >= steps) {
        window.clearInterval(fadeTimer);
        fadeTimer = null;
      }
    }, FADE_STEP_MS);
  }

  function onGesture() {
    if (started || failed) return;
    disarm();
    start();
  }

  function arm() {
    if (armed || failed) return;
    armed = true;
    for (var i = 0; i < GESTURES.length; i++) {
      document.addEventListener(GESTURES[i], onGesture, true);
    }
  }

  function disarm() {
    if (!armed) return;
    armed = false;
    for (var i = 0; i < GESTURES.length; i++) {
      document.removeEventListener(GESTURES[i], onGesture, true);
    }
  }

  function start() {
    if (started || failed) return;
    var a = ensureAudio();
    if (!a) return;
    started = true;
    var p = null;
    try { p = a.play(); } catch (e) { started = false; return; }
    if (p && typeof p.then === 'function') {
      p.then(function () {
        disarm();
        fadeIn();
      }, function () {
        /* 자동 재생이 막혔을 때 — 첫 터치·클릭에 이어서 (오류는 조용히) */
        started = false;
        try { a.pause(); } catch (e) {}
        arm();
      });
    } else {
      disarm();
      fadeIn();
    }
  }

  function init() {
    if (failed) return;
    /* v79 — 앱/탭을 벗어나면 즉시 정지, 돌아오면 원래 재생 중이었을 때만 재개 */
    document.addEventListener('visibilitychange', function () {
      if (document.hidden) pauseNow();
      else resumeIfWasPlaying();
    });
    window.addEventListener('pagehide', pauseNow);
    window.addEventListener('beforeunload', pauseNow);
    arm();      /* 혹시 자동 재생이 막히더라도 첫 터치에 바로 이어지도록 미리 대기 */
    start();    /* 정책이 허용하면 화면을 열자마자 아주 작게 깔린다 */
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
