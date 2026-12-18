#!/usr/bin/env python3
"""v66 서머타임 전환 경계(gap/fold) 화면 표시 — 브라우저 UI 회귀 테스트.

저장소를 로컬 HTTP 로 띄우고 헤드리스 Chromium(Playwright)으로 확인한다.
  · saju.html  — 1988-05-08 02:30(gap) / 1988-10-09 02:30(fold) 입력 뒤
                 #pillars-dst-note 가 실제로 보이고(!hidden, 한국어 안내) 문구가 맞는지
  · index.html — saju.html 이 저장한 같은 프로필(saju_profile_v1 / tarot_birth_profile)로
                 .sb-dst 가 실제로 보이고 문구가 맞는지
  · 경계가 아닌 시각(1988-05-08 01:59 · 1988-07-01 12:00)에는 안내가 숨는지
  · 콘솔 오류(console.error) · 페이지 오류(pageerror) 0건인지

실행:
    python3 test/verify_v66_ui.py
    python3 test/verify_v66_ui.py --shots /workspace/downloads/v66-review

환경변수 CHROME 에 크로미움 실행 파일 경로를 줄 수 있다.
로컬 정적 서버에는 프로덕션 전용인 /_vercel/insights/script.js 와 POST /api/saju
(미리보기 샘플 문장으로 넘어가는 경로)만 빈 200 으로 응답한다 — 그 밖의 404 는 그대로 드러난다.
"""
from __future__ import annotations

import argparse
import functools
import http.server
import os
import re
import sys
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover
    sys.exit("playwright 가 필요합니다:  pip install playwright")

HANGUL = re.compile(r"[\uac00-\ud7a3]")

GAP_TEXT = "1988-05-08 02:00~02:59"
FOLD_TEXT = "1988-10-09 02:00~02:59"
GAP_MUST = ["서머타임", "실제로 없던 시각", GAP_TEXT]
FOLD_MUST = ["서머타임", "두 번 반복된 시각", FOLD_TEXT]


class LocalHandler(http.server.SimpleHTTPRequestHandler):
    """정적 파일 서버 + 프로덕션 전용 경로 두 개만 빈 200 으로 응답."""

    def do_GET(self):  # noqa: N802 (http.server 규약)
        path = self.path.split("?")[0]
        if path.startswith("/_vercel/insights/"):
            body = b"/* local test stub */"
            self.send_response(200)
            self.send_header("Content-Type", "application/javascript; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        super().do_GET()

    def do_POST(self):  # noqa: N802
        path = self.path.split("?")[0]
        length = int(self.headers.get("Content-Length") or 0)
        if length:
            self.rfile.read(length)
        if path == "/api/saju":
            # 미리보기(정적 호스팅)처럼 서버가 없는 상황 — 빈 sections → 샘플 문장으로 넘어간다.
            body = b'{"sections":[]}'
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        self.send_error(404)

    def log_message(self, *args):  # 조용히
        pass


class Report:
    def __init__(self):
        self.passed = 0
        self.failed = []

    def check(self, name, ok, detail=""):
        if ok:
            self.passed += 1
            print(f"  ✓ {name}")
            return
        self.failed.append(f"{name}{(' — ' + detail) if detail else ''}")
        print(f"  ✗ {name}{(' — ' + detail) if detail else ''}")

    def section(self, title):
        print(f"\n[{title}]")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", default=os.environ.get("V66_UI_SHOTS", ""), help="스크린샷 저장 폴더(선택)")
    args = ap.parse_args()
    shots = args.shots
    if shots:
        os.makedirs(shots, exist_ok=True)

    libs = "/workspace/tmpwork/libs/usr/lib/x86_64-linux-gnu"
    if os.path.isdir(libs):
        cur = os.environ.get("LD_LIBRARY_PATH", "")
        os.environ["LD_LIBRARY_PATH"] = libs + ((":" + cur) if cur else "")

    handler = functools.partial(LocalHandler, directory=ROOT)
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = server.server_address[1]
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{port}"
    print(f"로컬 서버: {base}  (docroot {ROOT})")

    chrome = None
    for cand in (os.environ.get("CHROME"), "/workspace/tmpwork/chrome/chrome-linux64/chrome"):
        if cand and os.path.exists(cand):
            chrome = cand
            break

    rep = Report()
    console_errors = []   # (url, text)
    page_errors = []      # (url, text)

    def attach(page):
        page.on("console", lambda m: console_errors.append((page.url, m.text[:300])) if m.type == "error" else None)
        page.on("pageerror", lambda e: page_errors.append((page.url, str(e)[:300])))

    def shoot(page, selector, name):
        if not shots:
            return
        try:
            page.locator(selector).first.screenshot(path=os.path.join(shots, name), timeout=5000)
        except Exception as exc:  # 스크린샷은 증거용 — 실패해도 판정은 그대로
            print(f"  (스크린샷 실패 {name}: {exc})")

    with sync_playwright() as pw:
        launch_kw = {"args": ["--no-sandbox", "--disable-gpu", "--hide-scrollbars"]}
        if chrome:
            launch_kw["executable_path"] = chrome
        browser = pw.chromium.launch(**launch_kw)
        ctx = browser.new_context(viewport={"width": 430, "height": 932}, locale="ko-KR")
        ctx.on("page", attach)
        page = ctx.new_page()
        attach(page)

        def submit_saju(year, month, day, hour, minute):
            page.goto(f"{base}/saju.html", wait_until="load")
            page.wait_for_timeout(200)
            # 저장된 프로필이 있으면 폼이 한 줄로 접혀 있다 → '수정'으로 펼친다.
            if page.locator("#saved-line").is_visible():
                page.click("#saved-line-edit")
                page.wait_for_timeout(150)
            page.select_option("#birth-year", str(year))
            page.select_option("#birth-month", str(month))
            page.select_option("#birth-day", str(day))
            page.select_option("#birth-hour", str(hour))
            page.select_option("#birth-minute", str(minute))
            page.click("#submit-btn")
            page.wait_for_selector("#result:not([hidden])")
            page.wait_for_timeout(250)

        def saju_note_state():
            return page.evaluate(
                """() => {
                    const el = document.getElementById('pillars-dst-note');
                    if (!el) return null;
                    const cs = getComputedStyle(el);
                    const rect = el.getBoundingClientRect();
                    return {
                        hidden: el.hidden,
                        text: (el.textContent || '').trim(),
                        display: cs.display,
                        visibility: cs.visibility,
                        box: { w: Math.round(rect.width), h: Math.round(rect.height) },
                        visible: !el.hidden && cs.display !== 'none' && cs.visibility !== 'hidden' && rect.width > 0 && rect.height > 0,
                    };
                }"""
            )

        def open_index_badge():
            page.goto(f"{base}/index.html", wait_until="load")
            page.wait_for_function("() => typeof window.SajuPillarsOf === 'function'", timeout=15000)
            page.wait_for_timeout(400)  # 모듈 준비 뒤 refreshSajuYongsin() 재렌더 여유
            if page.evaluate("() => document.getElementById('sajuBody').hidden"):
                page.click("#connectBtn")
            page.wait_for_selector("#sajuBody:not([hidden])")
            page.wait_for_timeout(150)
            return page.evaluate(
                """() => {
                    const badge = document.getElementById('sajuBadge');
                    const els = Array.from(document.querySelectorAll('.sb-dst'));
                    const el = els[0] || null;
                    const cs = el ? getComputedStyle(el) : null;
                    const rect = el ? el.getBoundingClientRect() : null;
                    return {
                        badgeHidden: badge ? badge.hidden : null,
                        badgeHasNote: !!(badge && badge.querySelector('.sb-dst')),
                        count: els.length,
                        text: el ? (el.textContent || '').trim() : '',
                        visible: el ? (cs.display !== 'none' && cs.visibility !== 'hidden' && rect.width > 0 && rect.height > 0) : false,
                        pillars: badge && badge.querySelector('.sb-pillars') ? badge.querySelector('.sb-pillars').textContent.trim() : '',
                    };
                }"""
            )

        def has_all(text, needles):
            return all(n in text for n in needles) and bool(HANGUL.search(text))

        # ----------------------------------------------------------------
        rep.section("1) saju.html — 1988-05-08 02:30 (gap, 실제로 없던 시각)")
        submit_saju(1988, 5, 8, 2, 30)
        st = saju_note_state()
        rep.check("saju.html gap: #pillars-dst-note 존재", st is not None, "")
        if st:
            rep.check("saju.html gap: hidden=false & 실제 표시(박스>0, display/visibility 정상)", st["visible"], str(st["box"]) + " " + str(st["display"]))
            rep.check("saju.html gap: 한국어 안내 문구에 '서머타임·실제로 없던 시각·1988-05-08 02:00~02:59'", has_all(st["text"], GAP_MUST), st["text"][:120])
            print(f"    note: {st['text']}")
        prof = page.evaluate("() => JSON.parse(localStorage.getItem('saju_profile_v1') || 'null')")
        rep.check("saju.html gap: 저장 프로필 hh=2·mm=30 (입력값 그대로 저장)",
                  bool(prof) and prof.get("hh") == 2 and prof.get("mm") == 30, str(prof))
        tb = page.evaluate("() => JSON.parse(localStorage.getItem('tarot_birth_profile') || 'null')")
        rep.check("saju.html gap: 첫 화면용 tarot_birth_profile h=2 저장", bool(tb) and tb.get("h") == 2 and tb.get("y") == 1988 and tb.get("m") == 5 and tb.get("d") == 8, str(tb))
        shoot(page, "#card-pillars", "v66-ui-saju-gap.png")

        rep.section("2) index.html — saju.html 저장 프로필로 1988-05-08 02:30 (gap)")
        idx = open_index_badge()
        rep.check("index.html gap: #sajuBadge 표시(hidden=false)", idx["badgeHidden"] is False, str(idx["badgeHidden"]))
        rep.check("index.html gap: .sb-dst 표시 & #sajuBadge 안에 위치", idx["count"] == 1 and idx["badgeHasNote"] and idx["visible"], f"count={idx['count']} visible={idx['visible']}")
        rep.check("index.html gap: .sb-dst 한국어 안내 문구에 '서머타임·실제로 없던 시각·1988-05-08 02:00~02:59'", has_all(idx["text"], GAP_MUST), idx["text"][:120])
        print(f"    .sb-dst: {idx['text']}")
        print(f"    기둥: {idx['pillars']}")
        shoot(page, "#connectCard", "v66-ui-index-gap.png")

        # ----------------------------------------------------------------
        rep.section("3) saju.html — 1988-10-09 02:30 (fold, 두 번 겹친 시각)")
        submit_saju(1988, 10, 9, 2, 30)
        st = saju_note_state()
        rep.check("saju.html fold: hidden=false & 실제 표시", bool(st) and st["visible"], str(st and st["box"]))
        rep.check("saju.html fold: 한국어 안내 문구에 '서머타임·두 번 반복된 시각·1988-10-09 02:00~02:59'",
                  bool(st) and has_all(st["text"], FOLD_MUST), (st or {}).get("text", "")[:120])
        if st:
            print(f"    note: {st['text']}")
        shoot(page, "#card-pillars", "v66-ui-saju-fold.png")

        rep.section("4) index.html — saju.html 저장 프로필로 1988-10-09 02:30 (fold)")
        idx = open_index_badge()
        rep.check("index.html fold: #sajuBadge 표시(hidden=false)", idx["badgeHidden"] is False, str(idx["badgeHidden"]))
        rep.check("index.html fold: .sb-dst 표시(1개, 보임)", idx["count"] == 1 and idx["badgeHasNote"] and idx["visible"], f"count={idx['count']} visible={idx['visible']}")
        rep.check("index.html fold: .sb-dst 한국어 안내 문구에 '서머타임·두 번 반복된 시각·1988-10-09 02:00~02:59'",
                  has_all(idx["text"], FOLD_MUST), idx["text"][:120])
        print(f"    .sb-dst: {idx['text']}")
        shoot(page, "#connectCard", "v66-ui-index-fold.png")

        # ----------------------------------------------------------------
        rep.section("5) 경계 아님 — saju.html 1988-05-08 01:55 (gap 직전, 분 선택지는 5분 간격)")
        submit_saju(1988, 5, 8, 1, 55)
        st = saju_note_state()
        rep.check("saju.html 01:55: #pillars-dst-note 숨김(hidden=true) & 문구 비움",
                  bool(st) and st["hidden"] is True and st["text"] == "" and st["visible"] is False, str(st))

        rep.section("6) index.html — 경계 아님(1988-05-08 01:55)")
        idx = open_index_badge()
        rep.check("index.html 01:55: .sb-dst 없음 & #sajuBadge 는 표시", idx["count"] == 0 and idx["badgeHidden"] is False, f"count={idx['count']} badgeHidden={idx['badgeHidden']}")

        rep.section("7) 경계 아님 — saju.html 1988-07-01 12:00 (서머타임 기간 안이지만 평범한 시각)")
        submit_saju(1988, 7, 1, 12, 0)
        st = saju_note_state()
        rep.check("saju.html 1988-07-01 12:00: #pillars-dst-note 숨김 & 문구 비움",
                  bool(st) and st["hidden"] is True and st["text"] == "" and st["visible"] is False, str(st))
        idx = open_index_badge()
        rep.check("index.html 1988-07-01 12:00: .sb-dst 없음 & #sajuBadge 표시", idx["count"] == 0 and idx["badgeHidden"] is False, f"count={idx['count']}")

        rep.section("7b) 경계 아님 — saju.html 1988-10-09 03:00 (fold 종료 뒤)")
        submit_saju(1988, 10, 9, 3, 0)
        st = saju_note_state()
        rep.check("saju.html 03:00: #pillars-dst-note 숨김 & 문구 비움",
                  bool(st) and st["hidden"] is True and st["text"] == "" and st["visible"] is False, str(st))

        # ----------------------------------------------------------------
        rep.section("8) 콘솔 오류 · 페이지 오류")
        rep.check("콘솔 오류(console.error) 0건", len(console_errors) == 0, " / ".join(f"[{u}] {t}" for u, t in console_errors[:5]))
        rep.check("페이지 오류(pageerror) 0건", len(page_errors) == 0, " / ".join(f"[{u}] {t}" for u, t in page_errors[:5]))
        if console_errors:
            for u, t in console_errors[:10]:
                print(f"    console.error [{u}] {t}")
        if page_errors:
            for u, t in page_errors[:10]:
                print(f"    pageerror [{u}] {t}")
        browser.close()

    server.shutdown()
    print(f"\n===== verify_v66_ui 결과: 통과 {rep.passed} · 실패 {len(rep.failed)} =====")
    for f in rep.failed:
        print(f"  ✗ {f}")
    sys.exit(1 if rep.failed else 0)


if __name__ == "__main__":
    main()
