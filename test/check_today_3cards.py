#!/usr/bin/env python3
"""‘오늘의 운세’ 3장 통일(v66) 확인 — 실제 브라우저로 저장소를 띄워 3장을 뽑아 확인한다.

저장소를 로컬 HTTP 로 띄우고 헤드리스 Chromium(Playwright)으로 확인한다.
  · index.html 첫 화면에서 카드 뽑기 → 안내 '3장' · 카드 3장(.draw × 3) · 자리 이름 흐름/주의/방향
  · 결과 문구: result-subject '흐름 · 주의 · 방향으로 보는 오늘'
  · 3단 풀이 머리글: 오늘의 흐름 / 오늘 신경 쓸 점 / 오늘 해 볼 한 가지
  · 3장 흐름 섹션(.flow)과 마무리 문장(.fclose) · single-wrap 아님
  · 저장된 기록(items 3장)과 기록에서 다시 열기
  · 예전 한 장짜리 오늘 운세 기록(로컬 저장)도 '오늘의 카드' 자리 이름과 '이 카드가…' 문장으로 열림
  · 콘솔 오류 0 · 페이지 오류 0

실행:
    python3 test/check_today_3cards.py
    python3 test/check_today_3cards.py --shots /workspace/downloads/v66-review

환경변수 CHROME 에 크로미움 실행 파일 경로를 줄 수 있다.
로컬 정적 서버에는 프로덕션 전용인 /_vercel/insights/script.js 와 POST /api/saju
(빈 sections → 화면은 샘플 문장으로 넘어간다)만 빈 200 으로 응답한다.
"""
from __future__ import annotations

import argparse
import functools
import http.server
import json
import os
import sys
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover
    sys.exit("playwright 가 필요합니다:  pip install playwright")


class LocalHandler(http.server.SimpleHTTPRequestHandler):
    """정적 파일 서버 + 프로덕션 전용 경로 두 개만 빈 200 으로 응답."""

    def do_GET(self):  # noqa: N802 (http.server 규약)
        if self.path.split("?")[0].startswith("/_vercel/insights/"):
            body = b"/* local test stub */"
            self.send_response(200)
            self.send_header("Content-Type", "application/javascript; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        super().do_GET()

    def do_POST(self):  # noqa: N802
        length = int(self.headers.get("Content-Length") or 0)
        if length:
            self.rfile.read(length)
        if self.path.split("?")[0] == "/api/saju":
            body = b'{"source":"none","sections":[],"months":[]}'
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        self.send_error(404)

    def log_message(self, *args):  # 조용히
        pass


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

    console_errors, page_errors = [], []
    passed, failed = 0, []

    def check(name, ok, detail=""):
        nonlocal passed
        if ok:
            passed += 1
            print(f"  ✓ {name}")
        else:
            failed.append(f"{name} — {detail}")
            print(f"  ✗ {name} — {detail}")

    with sync_playwright() as pw:
        launch_kw = {"args": ["--no-sandbox", "--disable-gpu", "--hide-scrollbars"]}
        if chrome:
            launch_kw["executable_path"] = chrome
        browser = pw.chromium.launch(**launch_kw)
        ctx = browser.new_context(viewport={"width": 430, "height": 932}, locale="ko-KR")
        # 카드 뽑기는 무작위다. 3단 머리글(.dh)은 깊은 풀이가 있는 메이저 아르카나(0~21)에만
        # 나오므로, 뽑히는 3장이 매번 같은 메이저 카드(19·20·13)가 되도록 Math.random 을
        # 고정 씨앗(11) LCG 로 바꿔 재현성을 확보한다.
        ctx.add_init_script("""(() => {
            let s = 11;
            Math.random = () => {
                s = (Math.imul(s, 1664525) + 1013904223) >>> 0;
                return s / 4294967296;
            };
        })();""")
        page = ctx.new_page()
        page.on("console", lambda m: console_errors.append(m.text[:300]) if m.type == "error" else None)
        page.on("pageerror", lambda e: page_errors.append(str(e)[:300]))

        page.goto(base + "/index.html", wait_until="load")
        page.wait_for_timeout(400)

        page.click("#shuffleBtn")
        page.wait_for_selector("#fan .fan-card", timeout=5000)
        page.wait_for_timeout(200)
        guide = page.locator("#pickGuide").inner_text()
        check("뽑기 안내가 3장을 요청", "3장" in guide, guide)
        check("팬 카드 12장 (v72: 4장×3줄)", page.locator("#fan .fan-card").count() == 12, str(page.locator("#fan .fan-card").count()))

        for i in range(3):
            page.evaluate(f"document.querySelector('#fan .fan-card[data-i=\"{i}\"]').click()")
            page.wait_for_timeout(120)
        page.wait_for_selector("#result:not([hidden]) .draw", timeout=8000)
        page.wait_for_timeout(400)

        info = page.evaluate("""() => {
            const q = s => Array.from(document.querySelectorAll(s)).map(e => (e.textContent || '').trim());
            const res = document.getElementById('result');
            return {
                saves: Object.keys(localStorage).filter(k => k.indexOf('tarot_reading_') === 0).map(k => JSON.parse(localStorage.getItem(k))),
                draws: res.querySelectorAll('.draw').length,
                singleWrap: res.querySelectorAll('.cards-grid.single-wrap').length,
                posLabels: q('#result .pos-label'),
                posNotes: q('#result .pos-note'),
                subject: (res.querySelector('.result-subject') || {}).textContent || '',
                mode: (res.querySelector('.result-mode') || {}).textContent || '',
                headers: q('#result .dh'),
                flowEyebrow: q('#result .flow .flow-eyebrow'),
                flowPos: q('#result .flow .fpos'),
                flowClose: q('#result .flow .fclose')
            };
        }""")
        reading = info["saves"][0] if info["saves"] else {}
        items = reading.get("items", [])
        check("저장된 기록: mode=today · 카드 3장",
              reading.get("mode") == "today" and len(items) == 3,
              json.dumps({k: reading.get(k) for k in ("mode", "id")}, ensure_ascii=False) + " items=" + str(len(items)))
        nums = [it.get("n") for it in items]
        check("저장된 카드 번호 3장이 유효(0~77)하고 서로 다름",
              len(nums) == 3 and all(isinstance(n, int) and 0 <= n < 78 for n in nums) and len(set(nums)) == 3,
              str(nums))
        check("화면 카드 3장 (.draw × 3)", info["draws"] == 3, str(info["draws"]))
        check("single-wrap 아님", info["singleWrap"] == 0, str(info["singleWrap"]))
        check("자리 이름 = 흐름 · 주의 · 방향", info["posLabels"] == ["흐름", "주의", "방향"], str(info["posLabels"]))
        check("자리 설명 있음", all(info["posNotes"]) and len(info["posNotes"]) == 3, str(info["posNotes"]))
        check("결과 부제 = 흐름 · 주의 · 방향으로 보는 오늘",
              "흐름 · 주의 · 방향으로 보는 오늘" in info["subject"], info["subject"])
        check("주제 = 오늘의 운세", "오늘의 운세" in info["mode"], info["mode"])
        hdr = [h.lstrip("✦△✓ ") for h in info["headers"]]
        check("3단 머리글 순서 (오늘의 흐름 / 오늘 신경 쓸 점 / 오늘 해 볼 한 가지)",
              hdr[:3] == ["오늘의 흐름", "오늘 신경 쓸 점", "오늘 해 볼 한 가지"], str(hdr[:3]))
        check("3장 흐름 섹션 있음",
              len(info["flowEyebrow"]) == 1 and info["flowPos"] == ["흐름", "주의", "방향"],
              str(info["flowPos"]))
        check("흐름 마무리 문장에 '한 장' 없음 · 세 장 문장",
              bool(info["flowClose"]) and "한 장" not in info["flowClose"][0] and "세 번째 카드" in info["flowClose"][0],
              str(info["flowClose"]))
        check("본문 어디에도 '한 장으로 보는' 없음",
              "한 장으로 보는" not in page.locator("#result").inner_text())

        if shots:
            try:
                page.locator("#result").screenshot(path=os.path.join(shots, "today3-result.png"), timeout=5000)
                page.locator("#taro-s1").screenshot(path=os.path.join(shots, "today3-stage1.png"), timeout=5000)
            except Exception as exc:  # 스크린샷은 증거용 — 실패해도 판정은 그대로
                print(f"  (스크린샷 실패: {exc})")

        # 방금 저장한 3장 기록을 기록 화면에서 다시 연다
        saved_id = reading.get("id", "")
        page.click('.hist-link[data-view="history"]')
        page.wait_for_selector(f'.hist-item[data-id="{saved_id}"]', timeout=3000)
        page.click(f'.hist-item[data-id="{saved_id}"]')
        page.wait_for_selector("#viewDetail:not([hidden]) .draw", timeout=3000)
        page.wait_for_timeout(200)
        reopen = page.evaluate("""() => {
            const v = document.getElementById('viewDetail');
            const q = s => Array.from(v.querySelectorAll(s)).map(e => (e.textContent || '').trim());
            return { pos: q('.pos-label'), draws: v.querySelectorAll('.draw').length,
                     flowPos: q('.fpos'), close: q('.fclose') };
        }""")
        check("기록에서 다시 연 3장: 자리 이름 흐름 · 주의 · 방향 유지",
              reopen["draws"] == 3 and reopen["pos"] == ["흐름", "주의", "방향"] and reopen["flowPos"] == ["흐름", "주의", "방향"],
              str(reopen["draws"]) + " / " + str(reopen["pos"]) + " / " + str(reopen["flowPos"]))
        check("기록에서 다시 연 3장: 마무리 문장에 '한 장' 없음",
              bool(reopen["close"]) and "한 장" not in reopen["close"][0] and "세 번째 카드" in reopen["close"][0],
              str(reopen["close"]))

        # 예전 한 장짜리 ‘오늘 운세’ 기록 호환
        old = {"id": "legacy1", "ts": 1766000000000, "mode": "today", "items": [{"n": 0, "rev": False}]}
        page.evaluate("(r) => localStorage.setItem('tarot_reading_legacy1', JSON.stringify(r))", old)
        page.reload(wait_until="load")
        page.wait_for_timeout(400)
        page.click('.hist-link[data-view="history"]')
        page.wait_for_selector('.hist-item[data-id="legacy1"]', timeout=3000)
        page.click('.hist-item[data-id="legacy1"]')
        page.wait_for_selector("#viewDetail:not([hidden]) .draw", timeout=3000)
        page.wait_for_timeout(200)
        oldinfo = page.evaluate("""() => {
            const v = document.getElementById('viewDetail');
            const q = s => Array.from(v.querySelectorAll(s)).map(e => (e.textContent || '').trim());
            return {
                pos: q('.pos-label'), flowPos: q('.fpos'),
                close: q('.fclose'), draws: v.querySelectorAll('.draw').length,
                single: v.querySelectorAll('.cards-grid.single-wrap').length,
                text: (v.textContent || '')
            };
        }""")
        check("옛 1장 기록: 카드 1장 · single-wrap",
              oldinfo["draws"] == 1 and oldinfo["single"] == 1,
              str(oldinfo["draws"]) + "/" + str(oldinfo["single"]))
        check("옛 1장 기록: 자리 이름 '오늘의 카드'",
              oldinfo["pos"] == ["오늘의 카드"] and oldinfo["flowPos"] == ["오늘의 카드"],
              str(oldinfo["pos"]) + " / " + str(oldinfo["flowPos"]))
        check("옛 1장 기록: 마무리 문장 '이 카드가…'로 바뀜",
              bool(oldinfo["close"]) and oldinfo["close"][0].startswith("이 카드가") and "한 장" not in oldinfo["close"][0],
              str(oldinfo["close"]))
        check("옛 1장 기록: 본문에 '한 장으로 보는' 없음", "한 장으로 보는" not in oldinfo["text"])

        check("콘솔 오류 0", len(console_errors) == 0, str(console_errors[:3]))
        check("페이지 오류 0", len(page_errors) == 0, str(page_errors[:3]))
        browser.close()

    server.shutdown()
    print(f"\n결과: {passed} PASS / {len(failed)} FAIL")
    if failed:
        for f in failed:
            print("  FAIL:", f)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
