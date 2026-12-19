#!/usr/bin/env python3
"""v69 직답 개선 UI 확인 — 390px 모바일 뷰포트에서 첫 화면 힌트·질문 칩·결과 피드백 버튼·재질문 왕복.

저장소를 로컬 HTTP로 띄우고 헤드리스 Chromium(Playwright)으로 확인한다.
  · 첫 화면: 질문 1줄 힌트(.q-hint) + 1터치 꼬리 칩 4개(.q-tail-chip)
  · 칩을 누르면 빈 질문은 채워지고, 적어 둔 질문 뒤에는 자연스럽게 붙는다
  · 질문을 보내면 v72: 12장 카드판에서 멈춰 3장을 직접 고르고, 결과가 나오면 하단 피드백 버튼(도움이 됐어요 👍 / 상황 한 줄 보태 다시 풀이)이 보인다
  · '상황 한 줄 보태 다시 풀이' → 1줄 입력창이 열리고, 상황 1줄을 넣으면 followup·monthly payload로 재요청
  · api/saju payload에 monthly(올해·2027 유리한 달/조심할 달, 기간)·followup.extra가 실린다
  · 390px에서 가로 넘침 0 · 콘솔 오류 0 · 페이지 오류 0
  · v71: 질문 입력칸 옆 「이 고민으로 보기」 버튼 — 빈 입력 안내/포커스, 결과(state.phase === 'done')
    상태에서도 새 고민을 누르면 새 질문으로 카드 뽑기(runAsk) 전환
  · 스크린샷 촬영(--shots 폴더)

실행:
    python3 test/verify_v69_ui.py
    python3 test/verify_v69_ui.py --shots /workspace/audit/v69-screenshots
환경변수 CHROME 에 크로미움 실행 파일 경로를 줄 수 있다.
"""
from __future__ import annotations

import argparse
import functools
import http.server
import json
import os
import sys
import threading
import urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover
    sys.exit("playwright 가 필요합니다:  pip install playwright")


def fake_sections():
    body = ("지금 흐름에선 계약을 서두르지 않는 쪽이 유리해요. 다만 갱신 조건이 시세보다 높으면 그때 다시 보세요. "
            "사주에서는 일간 신금이 기운이 여린 편이라 큰 지출 결정에 부담이 큰 해예요. 타로에서는 펜타클 4의 붙잡음이 겹쳤어요. ")
    return [
        {"key": "mirror", "title": "타로 풀이", "body": body * 3},
        {"key": "weather", "title": "사주 풀이", "body": body * 3},
        {"key": "step", "title": "타로·사주 통합 풀이", "body": body * 3},
    ]


class LocalHandler(http.server.SimpleHTTPRequestHandler):
    """정적 파일 서버 + /api/saju 가짜 응답(요청 payload 기록)."""

    api_calls: list = []

    def do_GET(self):  # noqa: N802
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
        raw = self.rfile.read(length) if length else b"{}"
        if self.path.split("?")[0] == "/api/saju":
            try:
                payload = json.loads(raw.decode("utf-8") or "{}")
            except Exception:
                payload = {}
            LocalHandler.api_calls.append(payload)
            stages = payload.get("stages") or ["mirror", "weather", "step"]
            secs = [s for s in fake_sections() if s["key"] in stages]
            body = json.dumps({"source": "gemini", "model": "stub", "mode": "tarot",
                               "headline": "계약은 서두르지 말고 조건부터 확인하세요",
                               "sections": secs, "months": [], "stages": stages}, ensure_ascii=False).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        self.send_error(404)

    def log_message(self, *args):
        pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", default=os.environ.get("V69_UI_SHOTS", ""), help="스크린샷 저장 폴더(선택)")
    args = ap.parse_args()
    shots = args.shots
    if shots:
        os.makedirs(shots, exist_ok=True)

    libs = "/workspace/scratch/libs/usr/lib/x86_64-linux-gnu"
    if os.path.isdir(libs) and libs not in os.environ.get("LD_LIBRARY_PATH", ""):
        cur = os.environ.get("LD_LIBRARY_PATH", "")
        os.environ["LD_LIBRARY_PATH"] = libs + ((":" + cur) if cur else "")

    handler = functools.partial(LocalHandler, directory=ROOT)
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = server.server_address[1]
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{port}"

    chrome = None
    for cand in (os.environ.get("CHROME"),
                 "/workspace/work/chrome/chrome-headless-shell-linux64/chrome-headless-shell",
                 "/workspace/tmpwork/chrome/chrome-linux64/chrome"):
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

    def shot(page, name, selector=None):
        if not shots:
            return
        try:
            if selector:
                page.locator(selector).first.screenshot(path=os.path.join(shots, name), timeout=5000)
            else:
                page.screenshot(path=os.path.join(shots, name), full_page=False)
        except Exception as exc:  # noqa: BLE001
            print(f"  (스크린샷 실패 {name}: {exc})")

    with sync_playwright() as pw:
        launch_kw = {"args": ["--no-sandbox", "--disable-gpu", "--hide-scrollbars"]}
        if chrome:
            launch_kw["executable_path"] = chrome
        browser = pw.chromium.launch(**launch_kw)
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, locale="ko-KR")
        # 저장된 생년월일시(1967-03-08 남성, 시각 모름) — monthly payload가 계산되도록 미리 넣어 둔다.
        ctx.add_init_script("""(() => {
            try {
                localStorage.setItem('tarot_birth_profile', JSON.stringify({y:1967,m:3,d:8,h:-1,cal:'solar',g:'male'}));
            } catch (e) {}
        })();""")
        page = ctx.new_page()
        page.on("console", lambda m: console_errors.append(m.text[:300]) if m.type == "error" else None)
        page.on("pageerror", lambda e: page_errors.append(str(e)[:300]))

        page.goto(base + "/index.html", wait_until="load")
        page.wait_for_timeout(500)

        # 1) 첫 화면 — 1줄 힌트 + 1터치 칩
        hint = page.locator("#qHint")
        chips = page.locator(".q-tail-chip")
        check("첫 화면: 질문 1줄 힌트 표시", hint.is_visible() and "누가·무엇을·언제까지" in hint.inner_text(), hint.inner_text()[:60] if hint.count() else "")
        check("첫 화면: 1터치 칩 4개", chips.count() == 4, str(chips.count()))
        chip_texts = [chips.nth(i).inner_text().strip() for i in range(chips.count())]
        for want in ("해도 될까요?", "언제 움직일까요?", "먼저 연락할까요?", "거절할까요?"):
            check(f"칩 「{want}」 있음", want in chip_texts, str(chip_texts))
        sw = page.evaluate("() => Math.max(document.documentElement.scrollWidth, document.body.scrollWidth)")
        check("첫 화면 390px 가로 넘침 0", sw <= 390, f"scrollWidth={sw}")
        shot(page, "v69_first_390.png")
        shot(page, "v69_first_chips_390.png", "#qTailChips")

        # 2) 칩 동작 — 빈 질문 채우기 / 적은 질문 뒤에 붙이기
        page.locator("#qInput").fill("")
        page.locator(".q-tail-chip", has_text="해도 될까요?").click()
        v1 = page.locator("#qInput").input_value()
        check("빈 질문에서 칩 누르면 질문이 채워진다", v1 == "지금 하는 일을 계속해도 될까요?", v1)
        page.locator("#qInput").fill("지금 하는 일 계속해도 될까요")
        page.locator(".q-tail-chip", has_text="해도 될까요?").click()
        v2 = page.locator("#qInput").input_value()
        check("적어 둔 질문 뒤에 자연스럽게 붙는다", v2 == "지금 하는 일 계속해도 될까요 해도 될까요?", v2)
        page.locator(".q-tail-chip", has_text="해도 될까요?").click()
        v3 = page.locator("#qInput").input_value()
        check("이미 붙은 칩은 두 번 붙지 않는다", v3 == v2, v3)

        # 3) 질문을 보내면 v72: 바로 결과로 가지 않고 12장 카드판에서 멈춘다 → 3장 직접 고르기
        q = "전세 만기가 다가오는데 지금 옮기는 게 나을까요, 아니면 1년만 더 연장하는 게 나을까요?"
        page.locator("#qInput").fill(q)
        page.locator("#qInput").press("Enter")
        page.wait_for_selector("#fan .fan-card", timeout=8000)
        page.wait_for_timeout(250)
        check("질문 제출 뒤 카드판에서 멈춘다(결과는 아직 숨김)", page.locator("#spreadArea").is_visible() and page.locator("#result").is_hidden(), "")
        check("카드판 12장 (v72)", page.locator("#fan .fan-card").count() == 12, str(page.locator("#fan .fan-card").count()))
        for i in range(3):
            page.locator(f"#fan .fan-card[data-i='{i}']").click()
            page.wait_for_timeout(120)
        page.wait_for_selector("#result:not([hidden])", timeout=8000)
        page.wait_for_timeout(300)
        page.wait_for_function("() => document.querySelectorAll('.tr-ai__body p').length >= 3", timeout=8000)
        page.wait_for_timeout(200)
        check("결과가 나오고 AI 풀이가 채워진다", page.locator(".tr-ai__body p").count() >= 3, str(page.locator(".tr-ai__body p").count()))

        # 4) 결과 하단 피드백 버튼
        fb = page.locator("#resultFeedback")
        good = page.locator("#fbGood")
        vague = page.locator("#fbVague")
        check("결과 하단 피드백 블록 표시", fb.is_visible(), "")
        check("피드백 버튼 「도움이 됐어요 👍」 표시", good.is_visible() and "도움이 됐어요" in good.inner_text(), good.inner_text() if good.count() else "")
        check("피드백 버튼 「상황 한 줄 보태 다시 풀이」 표시(v72)", vague.is_visible() and "상황 한 줄 보태 다시 풀이" in vague.inner_text(), vague.inner_text() if vague.count() else "")
        check("옛 버튼 문구 「속 시원했어요」·「아직 두루뭉실해요」 제거", "속 시원했어요" not in fb.inner_text() and "아직 두루뭉실해요" not in fb.inner_text(), fb.inner_text())
        page.locator("#resultFeedback").scroll_into_view_if_needed()
        page.wait_for_timeout(200)
        sw2 = page.evaluate("() => Math.max(document.documentElement.scrollWidth, document.body.scrollWidth)")
        check("결과 화면 390px 가로 넘침 0", sw2 <= 390, f"scrollWidth={sw2}")
        shot(page, "v69_feedback_390.png", "#resultFeedback")

        # 5) api/saju payload — monthly(올해·2027 월운) 실림
        calls = list(LocalHandler.api_calls)
        check("api/saju 호출 기록 있음", len(calls) >= 2, str(len(calls)))
        with_month = [c for c in calls if isinstance(c.get("monthly"), dict)]
        check("모든 요청에 monthly payload 실림", len(with_month) == len(calls) and len(calls) > 0, f"{len(with_month)}/{len(calls)}")
        if with_month:
            m = with_month[0]["monthly"]
            cur, nxt = m.get("current") or {}, m.get("next") or {}
            today_ym = page.evaluate("() => { const k = new Date(Date.now() + 9 * 3600000); return [k.getUTCFullYear(), k.getUTCMonth() + 1]; }")
            check("monthly.current = 2026년", cur.get("year") == 2026, str(cur.get("year")))
            check("monthly.next = 2027년", nxt.get("year") == 2027, str(nxt.get("year")))
            cur_past = [r.get("month") for r in (cur.get("best") or []) + (cur.get("caution") or []) + (cur.get("months") or [])
                        if cur.get("year") == today_ym[0] and (r.get("month") or 0) < today_ym[1]]
            check("monthly.current에 이미 지난 달이 유리한 달·조심할 달·달 목록에 없다(v72)", not cur_past, str(cur_past))
            check("monthly.current 항목에 기간 날짜", all(r.get("periodText") for r in (cur.get("best") or []) + (cur.get("caution") or [])),
                  json.dumps(cur, ensure_ascii=False)[:200])
            check("monthly.next 유리한 달·조심할 달에 등급·기간",
                  bool(nxt.get("best")) and bool(nxt.get("caution"))
                  and all(r.get("periodText") and r.get("fitLabel") for r in nxt.get("best", []) + nxt.get("caution", [])),
                  json.dumps(nxt, ensure_ascii=False)[:200])
            check("monthly에 달마다의 결(12개월)", len(nxt.get("months") or []) == 12, str(len(nxt.get("months") or [])))
        check("요청 question이 보낸 물음과 같다", calls and calls[0].get("question") == q, str(calls[0].get("question"))[:60] if calls else "")

        # 6) '상황 한 줄 보태 다시 풀이' → 1줄 입력창 → 상황 1줄 보태 재요청
        vague.click()
        page.wait_for_timeout(200)
        check("상황 한 줄 보태 다시 풀이 클릭 시 1줄 입력창 열림", page.locator("#fbMore").is_visible() and page.locator("#fbExtra").is_visible(), "")
        label = page.locator(".rf-label").inner_text()
        check("입력창 안내 「상황을 한 줄 더 알려 주시면 그에 맞춰 다시 풀이해 드려요」", "상황을 한 줄 더 알려 주시면" in label and "그에 맞춰 다시 풀이해 드려요" in label, label)
        check("입력 버튼 문구 「다시 풀이받기」", "다시 풀이받기" in page.locator("#fbSubmit").inner_text(), page.locator("#fbSubmit").inner_text())
        shot(page, "v69_feedback_open_390.png", "#resultFeedback")
        before_calls = len(LocalHandler.api_calls)
        extra = "보증금이 2억이고 내일 계약금 500만 원을 걸어야 해요"
        page.locator("#fbExtra").fill(extra)
        page.locator("#fbSubmit").click()
        page.wait_for_timeout(1200)
        after_calls = LocalHandler.api_calls[before_calls:]
        check("재질문으로 api/saju를 다시 부른다", len(after_calls) > 0, str(len(after_calls)))
        fu = [c for c in after_calls if (c.get("followup") or {}).get("extra") == extra]
        check("재요청 payload.followup.extra에 보탠 조건이 실린다", len(fu) > 0, json.dumps(after_calls[0].get("followup") if after_calls else None, ensure_ascii=False))
        check("재요청에도 monthly payload가 실린다", all(isinstance(c.get("monthly"), dict) for c in after_calls) and len(after_calls) > 0)
        page.wait_for_function("() => !document.getElementById('fbSubmit').disabled", timeout=8000)
        msg = page.locator("#fbMsg").inner_text()
        check("재요청 뒤 안내 문구(상황 반영해 다시 풂)", "다시 풀었어요" in msg and extra[:6] in msg, msg)
        check("재요청 뒤 입력창 접힘", not page.locator("#fbMore").is_visible(), "")
        page.wait_for_function("() => document.querySelectorAll('.tr-ai__body p').length >= 3", timeout=8000)
        check("재요청 뒤 AI 풀이가 다시 그려진다", page.locator(".tr-ai__body p").count() >= 3, str(page.locator(".tr-ai__body p").count()))

        # 7) '도움이 됐어요' → 감사 안내
        good.click()
        page.wait_for_timeout(150)
        msg2 = page.locator("#fbMsg").inner_text()
        check("도움이 됐어요 클릭 시 감사 안내", "다행이에요" in msg2, msg2)
        shot(page, "v69_feedback_good_390.png", "#resultFeedback")

        # 8) v71 — '이 고민으로 보기' 버튼: 결과가 떠 있는 상태에서도 새 고민 → 카드 뽑기로 전환
        qbtn = page.locator("#qSubmit")
        check("질문 입력칸 옆 「이 고민으로 보기」 버튼 표시",
              qbtn.is_visible() and "이 고민으로 보기" in qbtn.inner_text(), qbtn.inner_text() if qbtn.count() else "")
        qbtn.scroll_into_view_if_needed()
        page.wait_for_timeout(150)
        swq = page.evaluate("() => Math.max(document.documentElement.scrollWidth, document.body.scrollWidth)")
        check("질문 입력줄 390px 가로 넘침 0", swq <= 390, f"scrollWidth={swq}")
        shot(page, "v71_qsubmit_390.png", ".q-ask-row")
        # 빈 입력이면 카드를 뽑지 않고 입력칸에 포커스 + 안내
        page.locator("#qInput").fill("")
        qbtn.click()
        page.wait_for_timeout(200)
        check("빈 입력으로 버튼 클릭 시 안내 문구 + 입력칸 포커스",
              page.locator("#askHint").is_visible() and "궁금한 것을 한 줄 먼저 적어 주세요" in page.locator("#askHint").inner_text()
              and page.evaluate("() => document.activeElement && document.activeElement.id") == "qInput",
              page.locator("#askHint").inner_text())
        # 결과(state.phase === 'done')가 떠 있는 상태에서 새 고민을 적고 버튼 클릭 → 새 질문으로 카드 뽑기
        before_q_calls = len(LocalHandler.api_calls)
        newq = "올해 사업을 넓혀도 될까요?"
        page.locator("#qInput").fill(newq)
        qbtn.click()
        # v72 — 새 고민 제출 뒤에도 12장 카드판에서 멈춘다 → 3장 직접 고르기
        page.wait_for_selector("#fan .fan-card", timeout=8000)
        page.wait_for_timeout(250)
        check("새 고민 제출 뒤 카드판에서 멈춘다(v72)", page.locator("#spreadArea").is_visible() and page.locator("#fan .fan-card").count() == 12,
              str(page.locator("#fan .fan-card").count()))
        for i in range(3):
            page.locator(f"#fan .fan-card[data-i='{i}']").click()
            page.wait_for_timeout(120)
        page.wait_for_function("() => { var r = document.getElementById('result'); return r && !r.hidden && r.innerText.indexOf('올해 사업을 넓혀도 될까요?') !== -1; }", timeout=8000)
        page.wait_for_timeout(300)
        res_txt = page.locator("#result").inner_text()
        check("결과 상태에서도 새 고민 버튼 → 새 질문으로 결과 전환", newq in res_txt and page.locator("#result").is_visible(), res_txt[:80])
        check("새 질문 결과에 카드 3장이 그려진다", page.locator("#result .card").count() >= 3, str(page.locator("#result .card").count()))
        for _ in range(20):
            if len(LocalHandler.api_calls) > before_q_calls:
                break
            page.wait_for_timeout(150)
        new_calls = LocalHandler.api_calls[before_q_calls:]
        check("새 질문으로 api/saju를 다시 부른다", len(new_calls) > 0 and any(c.get("question") == newq for c in new_calls),
              f"{before_q_calls} → {len(LocalHandler.api_calls)} / {[c.get('question') for c in new_calls][:3]}")
        swq2 = page.evaluate("() => Math.max(document.documentElement.scrollWidth, document.body.scrollWidth)")
        check("새 질문 결과에서도 390px 가로 넘침 0", swq2 <= 390, f"scrollWidth={swq2}")
        shot(page, "v71_qsubmit_after_390.png", "#result")

        # 9) 콘솔 오류 0
        check("콘솔 오류(console.error) 0건", len(console_errors) == 0, " / ".join(console_errors[:5]))
        check("페이지 오류(pageerror) 0건", len(page_errors) == 0, " / ".join(page_errors[:5]))

        browser.close()

    server.shutdown()
    print()
    print(f"===== verify_v69_ui 결과: 통과 {passed} · 실패 {len(failed)} =====")
    if failed:
        for f in failed:
            print("  ✗", f)
        sys.exit(1)


if __name__ == "__main__":
    main()
