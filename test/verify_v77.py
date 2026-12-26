#!/usr/bin/env python3
"""v77 검증 — 2027년 1월 달력 바로 보기 · 대길 TOP 3 / 조심 TOP 2 · 카톡용 한 장 카드(PNG).

실행:
    python3 test/verify_v77.py
    python3 test/verify_v77.py --shots /workspace/downloads/saju-v77-calendar-20261224
환경변수 CHROME 에 크로미움 실행 파일 경로를 줄 수 있다.

확인 범위
  1. 정적 — sw.js CACHE_NAME = 'saju-web-v88'(v76 없음) · index.html/saju.html 푸터 v77
     · 월 이동(‹ 이전 달 · 다음 달 › · 오늘) 유지 + 2027년 1월 바로 보기 버튼 + ?tab=calendar&ym=YYYY-MM
     · 대길 TOP 3 / 조심 TOP 2 요약 렌더 · 무생년월일 안내 문구와 연결 버튼
     · 카톡용 한 장 카드(1080×1920 canvas) · 실명 미사용 · 계산은 기존 엔진(analyzeDay·v75TopicScore·computeMonthly) 재사용
     · 하드코딩 날짜 목록 없음
  2. 브라우저(Playwright, 2026-12-24 19:57 KST 가짜 시계)
     · ?tab=calendar&ym=2027-01 → 달력 탭 열림 · 2027년 1월 · 1967-03-08 양띠 기준
       대길 1/15(+4.9)·1/27(+4.6)·1/24(+2.5) · 조심 1/22(-4.8)·1/10(-4.5) (계산 요약과 방향 일치)
     · 요약의 날짜를 누르면 그 날 상세로 선택 이동
     · 카톡용 한 장 카드 저장 → 1080×1920 PNG 다운로드 · 미리보기/저장 링크
     · ‹ 이전 달 / 다음 달 / 오늘 / 2027년 1월 바로 보기 이동
     · 무생년월일 방문자 안내 + '내 생년월일 넣기' → 입력칸 열림
     · 1992·1975 생년월일은 다른 날짜가 나옴(하드코딩 아님) · 요일 정확
     · 390×844 · 320px 가로 넘침 0 · undefined/null/NaN 0 · 콘솔/페이지 오류 0
  3. v76 회귀 — 첫 화면 구조 · 탭 3개 · ?preset= 랜딩 유지
"""
from __future__ import annotations

import argparse
import functools
import http.server
import json
import os
import re
import sys
import threading
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent

failures: list[str] = []
passed = 0


def check(name, ok, detail=""):
    global passed
    if ok:
        passed += 1
    else:
        failures.append(f"{name}{' — ' + str(detail) if detail else ''}")
        print(f"  ✗ {name}" + (f" — {detail}" if detail else ""))


# ---------------------------------------------------------------------------
# 1. 정적 확인
# ---------------------------------------------------------------------------
sw = (ROOT / "sw.js").read_text(encoding="utf-8")
idx = (ROOT / "index.html").read_text(encoding="utf-8")
saju_html = (ROOT / "saju.html").read_text(encoding="utf-8")

check("sw.js CACHE_NAME = 'saju-web-v88'", "const CACHE_NAME = 'saju-web-v88';" in sw, sw[:120])
check("sw.js 예전 이름(saju-web-v76) 없음", "saju-web-v76" not in sw, "")
check("index.html 푸터에 v88 표기", re.search(r"site-foot.*?v88", idx) is not None, "")
check("saju.html 푸터에 v88 표기", re.search(r'<footer class="footer">.*?v88', saju_html, re.S) is not None, "")

for needle in [
    'id="gcalPrev"', 'id="gcalToday"', 'id="gcalNext"',
    'id="gcalJumpJan"', '2027년 1월 바로 보기', 'id="gcalHighlights"',
    'id="gcalCardBar"', 'id="gcalCardBtn"', 'id="gcalCardMsg"',
    '🖼️ 카톡용 한 장 카드 저장 (PNG)',
    "function calendarOpenFromQuery()", 'sp.get("tab")', 'sp.get("ym")',
    'if(calendarOpenFromQuery()){ showView("calendar"); return; }',
    "function renderGcalHighlights(data)", "function gcalSummaryHTML(hl)",
    "function gcalHLItemHTML(it, kind)", "function gcalSaveCard()",
    "function makeGcalCardImage(hl, data, cb)", "function gcalDrawHLCard(",
    "function gcalOpenProfileForm()", "data-gcal-day",
    "var W = 1080, H = 1920;",
    "window.SajuCalendarHighlights = function (year, month)",
    "v75TopicScore(base, k, gisin)", "computeMonthly(result, year)",
    "analyzeDay(result, year, month, d)", "branchScoreAgainst(result, dp.branch)",
    "대길 · 움직이기 좋은 날 TOP ", "조심 · 속도 늦추는 날 TOP ",
    "이달 한 줄 총평", "sadtreesaju.vercel.app · 마음을 읽는 사주타로",
    "건강·재물 풀이는 참고용",
    "생년월일을 넣으면 내 띠·사주로 ", "대길 3일·조심 2일", "을 5초 만에 계산해 드려요",
    "내 생년월일 넣기", "gcalJumpJan.classList.toggle(\"is-on\", on)",
    "if(typeof window.SajuCalendarHighlights === \"function\")",
]:
    check(f"index.html: 「{needle[:44]}」 있음", needle in idx, "")

# 계산 엔진 재사용 · 하드코딩 방지 · 실명 미사용 (소스 구간 점검)
hl_start = idx.find("window.SajuCalendarHighlights = function")
hl_end = idx.find("/* 2인 궁합", hl_start)
hl_block = idx[hl_start:hl_end]
card_start = idx.find("function makeGcalCardImage(hl, data, cb)")
card_end = idx.find("function gcalSaveCard()", card_start)
card_block = idx[card_start:card_end]
draw_start = idx.find("function gcalDrawHLCard(")
draw_end = card_start
draw_block = idx[draw_start:draw_end]
check("SajuCalendarHighlights 블록 존재", hl_start > 0 and hl_end > hl_start, "")
check("요약 계산: analyzeDay·branchScoreAgainst·v75TopicScore·computeMonthly 사용",
      all(x in hl_block for x in ["analyzeDay(result, year, month, d)", "branchScoreAgainst(result, dp.branch)",
                                  "v75TopicScore(base, k, gisin)", "computeMonthly(result, year)"]), "")
check("요약 계산: 하드코딩 날짜 목록 없음(배열 3개 이상 나열 없음)",
      re.search(r"\[\s*15\s*,\s*27\s*,\s*24\s*\]", hl_block) is None
      and re.search(r"\[\s*22\s*,\s*10\s*\]", hl_block) is None
      and re.search(r"\[\s*1[05]\s*,", hl_block) is None, "")
check("요약·카드 계산: 실명/생년월일 문구(profileText)를 쓰지 않음",
      "profileText" not in hl_block and "profileText" not in card_block and "birthDatesText" not in card_block
      and "prof.name" not in hl_block and "prof.name" not in card_block and ".name" not in draw_block, "")
check("카드: 1080×1920 canvas + PNG 저장(toBlob/toDataURL)",
      "var W = 1080, H = 1920;" in card_block and "toDataURL(\"image/png\")" in card_block
      and 'cvs.toBlob(function(blob)' in card_block, "")
check("카드: 제목 · 대길/조심 헤더 · 하단 주소 · 참고 문구 포함",
      all(x in card_block for x in ['data.year + "년 " + data.month + "월 사주 달력"',
                                    '"대길 · 움직이기 좋은 날 TOP "', '"조심 · 속도 늦추는 날 TOP "',
                                    '"sadtreesaju.vercel.app · 마음을 읽는 사주타로"',
                                    '"건강·재물 풀이는 참고용이며, 의료·투자·법률 판단을 대신하지 않습니다"']), "")
check("카드: 날짜·요일·간지·점수·키워드·추천/피하기를 그린다",
      all(x in draw_block for x in ["it.month + \"/\" + it.day", "it.weekdayKo", "it.ganji",
                                    "it.score", "it.keyTags", "it.good", "it.avoid", "it.tip"]), "")
check("카드: 모바일 Web Share(공유) 버튼 분기",
      "navigator.canShare" in idx and "navigator.share({ files:[file]" in idx, "")
check("요약 카드: 날짜 버튼 누르면 그 날 상세로(이벤트 위임)",
      'gcalHighlights.addEventListener("click"' in idx and 'closest("[data-gcal-day]")' in idx, "")
check("v76 유지: 첫 화면(대문) · ?preset= 랜딩 · READ_YEAR 관련 요소",
      all(x in idx for x in ['id="presetLanding"', "var previewPreset = null;", 'id="gateNy"',
                             'id="gateCardTarot"', 'data-view="tarot"', 'data-view="newyear"', 'id="viewNewyear"',
                             'id="nyCalendarOpen"', 'id="nyCalImageBtn"', 'id="gcalBackNy"', 'href="./saju"']), "")

# ---------------------------------------------------------------------------
# 2. 브라우저 검증
# ---------------------------------------------------------------------------
try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover
    print("playwright 가 필요합니다:  pip install playwright")
    sys.exit(1)

try:
    from PIL import Image
except ImportError:  # pragma: no cover
    Image = None


class LocalHandler(http.server.SimpleHTTPRequestHandler):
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

    def log_message(self, *args):
        pass


TEXTCHK = """() => {
  const t = document.body.innerText || '';
  const bad = ['undefined','NaN','[object Object]'].filter(x => t.indexOf(x) >= 0);
  const nullHit = /\\bnull\\b/.test(t);
  const root = document.documentElement;
  const sw = Math.max(root.scrollWidth, document.body.scrollWidth);
  const cw = Math.max(root.clientWidth, document.body.clientWidth);
  return { bad, nullHit, sw: Math.round(sw), cw: Math.round(cw) };
}"""


def mock_init_script(fixed_ms, seed, share=False):
    extra = ""
    if share:
        extra = """
        try {
          Object.defineProperty(navigator, 'canShare', {configurable: true, value: function(d){ return !!(d && d.files && d.files.length); }});
          Object.defineProperty(navigator, 'share', {configurable: true, value: function(d){ window.__shared = (window.__shared || 0) + 1; window.__sharedFiles = d && d.files ? d.files.length : 0; return Promise.resolve(); }});
        } catch (e) {}
        """
    return """(() => {
      try {
        const RealDate = Date;
        const fixedMs = %d;
        class MockDate extends RealDate {
          constructor(...a) { if (a.length === 0) super(fixedMs); else super(...a); }
          static now() { return fixedMs; }
        }
        window.Date = MockDate;
        const seed = %s;
        for (const [k, v] of Object.entries(seed)) localStorage.setItem(k, v);
        %s
      } catch (e) {}
    })();""" % (fixed_ms, json.dumps(seed or {}, ensure_ascii=False), extra)


def make_context(browser, width, height, fixed_ms, seed=None, share=False):
    ctx = browser.new_context(viewport={"width": width, "height": height}, locale="ko-KR",
                              timezone_id="Asia/Seoul", device_scale_factor=1)
    ctx.add_init_script(mock_init_script(fixed_ms, seed, share=share))
    return ctx


def seed_of(y, m, d, g="male", h=-1, name="성민"):
    return {
        "tarot_birth_profile": json.dumps({"y": y, "m": m, "d": d, "h": h, "cal": "solar", "g": g}),
        "saju_profile_v1": json.dumps({"v": 1, "y": y, "m": m, "d": d, "hh": h if h >= 0 else None,
                                       "mm": None, "g": g, "cal": "solar", "leap": False,
                                       "jasi": "josi", "name": name}),
    }


SEED_1967 = seed_of(1967, 3, 8, "male")
SEED_1992 = seed_of(1992, 4, 18, "female", 9, "기존")
SEED_1975 = seed_of(1975, 9, 27, "male", -1, "기존")
# 2026-12-24 19:57 KST = 2026-12-24 10:57 UTC
FIXED_MS = int(datetime(2026, 12, 24, 10, 57, tzinfo=timezone.utc).timestamp()) * 1000
WD_KO = ["월", "화", "수", "목", "금", "토", "일"]  # datetime.weekday(): 0=월


def weekday_ko(y, m, d):
    return WD_KO[datetime(y, m, d).weekday()]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", default=os.environ.get("V77_UI_SHOTS", ""), help="스크린샷 저장 폴더(선택)")
    args = ap.parse_args()
    shots = args.shots
    if shots:
        os.makedirs(shots, exist_ok=True)

    libs = "/workspace/tmpwork/libs/usr/lib/x86_64-linux-gnu"
    if os.path.isdir(libs) and libs not in os.environ.get("LD_LIBRARY_PATH", ""):
        cur = os.environ.get("LD_LIBRARY_PATH", "")
        os.environ["LD_LIBRARY_PATH"] = libs + ((":" + cur) if cur else "")

    handler = functools.partial(LocalHandler, directory=str(ROOT))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = server.server_address[1]
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{port}"

    chrome = None
    for cand in (os.environ.get("CHROME"),
                 "/workspace/tmpwork/chrome/chrome-linux64/chrome",
                 "/workspace/work/chrome/chrome-linux64/chrome",
                 "/workspace/.cache/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-linux64/chrome-headless-shell"):
        if cand and os.path.exists(cand):
            chrome = cand
            break

    console_errors: list[str] = []
    page_errors: list[str] = []

    def check_b(name, ok, detail=""):
        check(name, ok, detail)
        if ok:
            print(f"  ✓ {name}")

    def shot(page, name):
        if not shots:
            return
        try:
            page.screenshot(path=os.path.join(shots, name), full_page=False)
        except Exception as exc:  # noqa: BLE001
            print(f"  (스크린샷 실패 {name}: {exc})")

    def attach(page):
        page.on("console", lambda m: console_errors.append(m.text[:300]) if m.type == "error" else None)
        page.on("pageerror", lambda e: page_errors.append(str(e)[:300]))

    def text_ok(page, tag, width=390):
        d = page.evaluate(TEXTCHK)
        check_b(f"QA[{tag}]: undefined/null/NaN 없음 · 가로 넘침 0({width}px)",
                not d["bad"] and not d["nullHit"] and d["sw"] <= d["cw"] and d["sw"] <= width, d)
        return d

    with sync_playwright() as pw:
        launch_kw = {"args": ["--no-sandbox", "--disable-gpu", "--hide-scrollbars"]}
        if chrome:
            launch_kw["executable_path"] = chrome
        browser = pw.chromium.launch(**launch_kw)

        # ------------------------------------------------------------------
        # A. 1967-03-08 양띠 · ?tab=calendar&ym=2027-01
        # ------------------------------------------------------------------
        print("--- A. 1967-03-08 · ?tab=calendar&ym=2027-01 (390×844) ---")
        ctx = make_context(browser, 390, 844, FIXED_MS, SEED_1967)
        page = ctx.new_page()
        attach(page)
        page.goto(base + "/index.html?tab=calendar&ym=2027-01", wait_until="load")
        page.wait_for_timeout(1200)
        d = page.evaluate("""() => {
          const sel = document.querySelector('.gcal-day.is-sel');
          return {
            calHidden: document.getElementById('viewCalendar').hidden,
            readHidden: document.getElementById('viewRead').hidden,
            title: (document.getElementById('gcalTitle').textContent || '').trim(),
            jumpPressed: document.getElementById('gcalJumpJan').getAttribute('aria-pressed'),
            jumpText: (document.getElementById('gcalJumpJan').textContent || '').trim(),
            hlText: (document.getElementById('gcalHighlights').innerText || ''),
            personal: (document.getElementById('gcalPersonal').innerText || ''),
            cardbarHidden: document.getElementById('gcalCardBar').hidden,
            cardBtnText: (document.getElementById('gcalCardBtn').textContent || '').trim(),
            sel: sel ? sel.getAttribute('data-day') : '',
            detail: (document.getElementById('gcalDetail').innerText || ''),
          };
        }""")
        check_b("?tab=calendar&ym=2027-01: 달력 탭이 바로 열림", d["calHidden"] is False and d["readHidden"] is True, d)
        check_b("제목 '2027년 1월' · 바로 보기 버튼 눌림 표시", d["title"] == "2027년 1월" and d["jumpPressed"] == "true", d["title"])
        check_b("'2027년 1월 바로 보기' 버튼 표시", "2027년 1월 바로 보기" in d["jumpText"], d["jumpText"])
        hl_text = d["hlText"]
        for needle in ["이달 한 줄 총평", "辛丑월(주의)", "흔들림이 큰 달",
                       "대길 · 움직이기 좋은 날 TOP 3", "조심 · 속도 늦추는 날 TOP 2",
                       "1/15", "甲午 · +4.9", "이달 1위", "천을귀인 · 午未 육합 · 정재",
                       "1/27", "丙午 · +4.6", "이달 2위", "천을귀인 · 午未 육합 · 정관",
                       "1/24", "癸卯 · +2.5", "재물 1위 · 가족 2위", "卯未 반합 · 식신",
                       "1/22", "辛丑 · -4.8", "조심 1위", "丑未 충·형",
                       "1/10", "己丑 · -4.5", "조심 2위"]:
            check_b(f"요약 카드 문구 「{needle}」", needle in hl_text, hl_text[:160].replace("\n", " | "))
        check_b("요약 카드에 실명 없음", "성민" not in hl_text and "성민" not in d["personal"], "")
        check_b("기본 선택 = 대길 1위 1/15 · 상세에 1월 15일", d["sel"] == "15" and "1월 15일" in d["detail"], (d["sel"], d["detail"][:80]))
        check_b("카톡용 한 장 카드 버튼 표시", d["cardbarHidden"] is False and "카톡용 한 장 카드 저장 (PNG)" in d["cardBtnText"], (d["cardbarHidden"], d["cardBtnText"]))
        text_ok(page, "1967 2027-01 390", 390)
        shot(page, "v77_390_calendar_202701.png")
        if shots:
            try:
                page.screenshot(path=os.path.join(shots, "v77_390_calendar_202701_full.png"), full_page=True)
            except Exception as exc:  # noqa: BLE001
                print(f"  (전체 스크린샷 실패: {exc})")
        try:
            page.locator("#gcalHighlights").screenshot(path=os.path.join(shots, "v77_390_highlights.png")) if shots else None
        except Exception as exc:  # noqa: BLE001
            print(f"  (요약 스크린샷 실패: {exc})")

        # 계산값 자체 검증 (엔진 결과)
        hl = page.evaluate("window.SajuCalendarHighlights(2027, 1)")
        check_b("SajuCalendarHighlights(2027,1): hasBirth", bool(hl) and hl.get("hasBirth") is True, str(hl)[:120])
        good = hl.get("good", [])
        caution = hl.get("caution", [])
        check_b("대길 3일 = 1/15 · 1/27 · 1/24 (점수 4.9 · 4.6 · 2.5)",
                [g["day"] for g in good] == [15, 27, 24] and [g["score"] for g in good] == [4.9, 4.6, 2.5], good)
        check_b("대길 간지 = 甲午 · 丙午 · 癸卯",
                [g["ganji"] for g in good] == ["甲午", "丙午", "癸卯"], [g["ganji"] for g in good])
        check_b("대길 순위 = 이달 1·2위 + 재물 1위/가족 2위(1/24)",
                [g["rank"] for g in good] == [1, 2, 4] and "재물 1위" in (good[2].get("topicBadges") or [])
                and "가족 2위" in (good[2].get("topicBadges") or []), good[2].get("topicBadges"))
        check_b("조심 2일 = 1/22 · 1/10 (점수 -4.8 · -4.5)",
                [c["day"] for c in caution] == [22, 10] and [c["score"] for c in caution] == [-4.8, -4.5], caution)
        check_b("조심 간지 = 辛丑 · 己丑 · 팁 있음",
                [c["ganji"] for c in caution] == ["辛丑", "己丑"] and all(c.get("tip") for c in caution), caution)
        check_b("대길·조심 요일이 실제 달력과 일치",
                all(g["weekdayKo"] == weekday_ko(2027, 1, g["day"]) for g in good + caution)
                and [g["weekdayKo"] for g in good] == ["금", "수", "일"]
                and [c["weekdayKo"] for c in caution] == ["금", "일"], (good[0]["weekdayKo"], caution[0]["weekdayKo"]))
        check_b("이달 한 줄 총평 = 辛丑월(주의) · 1/5~2/3",
                hl.get("monthLabel") == "辛丑월(주의) · 1/5~2/3" and "흔들림" in hl.get("monthLine", ""), hl.get("monthLabel"))
        check_b("머리줄 = 1967년 양띠 · 丁未 · 辛金 신약 · 용신 금·토",
                hl.get("profileLine") == "1967년 양띠 · 丁未 · 辛金 신약 · 용신 금·토", hl.get("profileLine"))
        check_b("절기 = 소한 1/5 · 대한 1/20 · 다음 입춘 2/4",
                "소한 1/5" in hl.get("termsLine", "") and "대한 1/20" in hl.get("termsLine", "")
                and "입춘 2/4" in hl.get("termsLine", ""), hl.get("termsLine"))
        check_b("계산 결과에 실명·생년월일 문구 없음",
                "성민" not in json.dumps(hl, ensure_ascii=False) and "1967년 3월 8일" not in json.dumps(hl, ensure_ascii=False), "")

        # 요약 카드 날짜 누르기 → 그 날 상세로
        page.locator('#gcalHighlights [data-gcal-day="24"]').click()
        page.wait_for_timeout(250)
        d24 = page.evaluate("""() => {
          const sel = document.querySelector('.gcal-day.is-sel');
          return { sel: sel ? sel.getAttribute('data-day') : '', detail: (document.getElementById('gcalDetail').innerText || '') };
        }""")
        check_b("요약의 1/24 누르면 달력 선택·상세가 1월 24일로 이동", d24["sel"] == "24" and "1월 24일" in d24["detail"], (d24["sel"], d24["detail"][:80]))

        # 카톡용 한 장 카드 다운로드
        dl_dir = shots if shots else "/workspace/tmpwork/v77"
        os.makedirs(dl_dir, exist_ok=True)
        card_path = os.path.join(dl_dir, "saju-calendar-2027-01.png")
        with page.expect_download(timeout=10000) as dl_info:
            page.locator("#gcalCardBtn").click()
        dl = dl_info.value
        dl.save_as(card_path)
        page.wait_for_timeout(400)
        dmsg = page.evaluate("""() => ({
          hidden: document.getElementById('gcalCardMsg').hidden,
          text: (document.getElementById('gcalCardMsg').innerText || ''),
          img: !!document.querySelector('#gcalCardMsg img'),
          link: !!document.querySelector('#gcalCardMsg a[download]'),
        })""")
        check_b("한 장 카드 파일명 saju-calendar-2027-01.png", dl.suggested_filename == "saju-calendar-2027-01.png", dl.suggested_filename)
        ok_size = os.path.exists(card_path) and os.path.getsize(card_path) > 80000
        check_b("한 장 카드 PNG 저장됨(80KB 이상)", ok_size, os.path.getsize(card_path) if os.path.exists(card_path) else 0)
        if Image is not None and os.path.exists(card_path):
            im = Image.open(card_path)
            check_b("한 장 카드 크기 1080×1920", im.size == (1080, 1920), im.size)
        check_b("카드 저장 안내 · 미리보기 · 저장 링크 표시",
                dmsg["hidden"] is False and "한 장 카드를 저장했어요" in dmsg["text"] and dmsg["img"] and dmsg["link"], dmsg)
        check_b("카드 미리보기에 실명 없음", "성민" not in dmsg["text"], "")
        try:
            page.locator("#gcalCardMsg").screenshot(path=os.path.join(shots, "v77_390_cardmsg.png")) if shots else None
        except Exception as exc:  # noqa: BLE001
            print(f"  (카드 메시지 스크린샷 실패: {exc})")

        # 달 이동
        page.locator("#gcalPrev").click()
        page.wait_for_timeout(350)
        prev_title = page.locator("#gcalTitle").inner_text().strip()
        prev_state = page.evaluate("""() => ({
          pressed: document.getElementById('gcalJumpJan').getAttribute('aria-pressed'),
          hl: (document.getElementById('gcalHighlights').innerText || ''),
        })""")
        check_b("‹ 이전 달 → 2026년 12월 · 바로 보기 표시 해제", prev_title == "2026년 12월" and prev_state["pressed"] == "false", prev_title)
        check_b("2026년 12월 요약도 자동 계산(대길·조심 카드)", "대길 · 움직이기 좋은 날 TOP" in prev_state["hl"] and "조심 · 속도 늦추는 날 TOP" in prev_state["hl"], prev_state["hl"][:120])
        hl_dec = page.evaluate("window.SajuCalendarHighlights(2026, 12)")
        check_b("12월 대길 날짜는 1월과 다름(달마다 동적 계산)", [g["day"] for g in hl_dec.get("good", [])] != [15, 27, 24], hl_dec.get("good"))
        page.locator("#gcalNext").click()
        page.wait_for_timeout(350)
        check_b("다음 달 › → 2027년 1월", page.locator("#gcalTitle").inner_text().strip() == "2027년 1월", "")
        page.locator("#gcalToday").click()
        page.wait_for_timeout(350)
        check_b("오늘 → 2026년 12월", page.locator("#gcalTitle").inner_text().strip() == "2026년 12월", "")
        page.locator("#gcalJumpJan").click()
        page.wait_for_timeout(350)
        check_b("📅 2027년 1월 바로 보기 → 2027년 1월 · 눌림 표시",
                page.locator("#gcalTitle").inner_text().strip() == "2027년 1월"
                and page.locator("#gcalJumpJan").get_attribute("aria-pressed") == "true", "")
        ctx.close()

        # ------------------------------------------------------------------
        # B. 320px
        # ------------------------------------------------------------------
        print("--- B. 320px ---")
        ctx = make_context(browser, 320, 700, FIXED_MS, SEED_1967)
        page = ctx.new_page()
        attach(page)
        page.goto(base + "/index.html?tab=calendar&ym=2027-01", wait_until="load")
        page.wait_for_timeout(1100)
        text_ok(page, "1967 2027-01 320", 320)
        hlt = page.locator("#gcalHighlights").inner_text()
        check_b("320px: 대길·조심 요약 표시", "대길 · 움직이기 좋은 날 TOP 3" in hlt and "조심 · 속도 늦추는 날 TOP 2" in hlt, hlt[:100])
        shot(page, "v77_320_calendar_202701.png")
        ctx.close()

        # ------------------------------------------------------------------
        # C. 무생년월일 방문자
        # ------------------------------------------------------------------
        print("--- C. 무생년월일 방문자 ---")
        ctx = make_context(browser, 390, 844, FIXED_MS, {})
        page = ctx.new_page()
        attach(page)
        page.goto(base + "/index.html?tab=calendar&ym=2027-01", wait_until="load")
        page.wait_for_timeout(1100)
        dn = page.evaluate("""() => ({
          title: (document.getElementById('gcalTitle').textContent || '').trim(),
          hl: (document.getElementById('gcalHighlights').innerText || ''),
          cardbarHidden: document.getElementById('gcalCardBar').hidden,
          btn: !!document.getElementById('gcalSummaryConnect'),
        })""")
        check_b("무생년월일: 2027년 1월 · 안내 문구 정확",
                dn["title"] == "2027년 1월"
                and "생년월일을 넣으면 내 띠·사주로 2027년 1월 대길 3일·조심 2일을 5초 만에 계산해 드려요" in dn["hl"].replace("\n", " "),
                dn["hl"].replace("\n", " | ")[:160])
        check_b("무생년월일: '내 생년월일 넣기' 버튼 · 카드 버튼 숨김",
                dn["btn"] and "내 생년월일 넣기" in dn["hl"] and dn["cardbarHidden"] is True
                and "대길 · 움직이기 좋은 날 TOP" not in dn["hl"], (dn["btn"], dn["cardbarHidden"]))
        text_ok(page, "무생년월일 390", 390)
        shot(page, "v77_390_nobirth_202701.png")
        if shots:
            try:
                page.screenshot(path=os.path.join(shots, "v77_390_nobirth_202701_full.png"), full_page=True)
            except Exception as exc:  # noqa: BLE001
                print(f"  (무생년월일 전체 스크린샷 실패: {exc})")
        page.locator("#gcalSummaryConnect").click()
        page.wait_for_timeout(450)
        after = page.evaluate("""() => ({
          readHidden: document.getElementById('viewRead').hidden,
          calHidden: document.getElementById('viewCalendar').hidden,
          connectHidden: !!(document.getElementById('connectCard') || {hidden:true}).hidden,
        })""")
        check_b("'내 생년월일 넣기' 누르면 첫 화면 입력칸으로 이동",
                after["readHidden"] is False and after["calHidden"] is True and after["connectHidden"] is False, after)
        ctx.close()

        # ------------------------------------------------------------------
        # D. 다른 생년월일 — 날짜가 달라짐(하드코딩 아님)
        # ------------------------------------------------------------------
        print("--- D. 다른 생년월일 2개 ---")
        for label, seed, exp_good, exp_caut in (
            ("1992-04-18 여 09시", SEED_1992, [10, 22, 17], [11, 8]),
            ("1975-09-27 남", SEED_1975, [22, 29, 1], [3, 27]),
        ):
            ctx = make_context(browser, 390, 844, FIXED_MS, seed)
            page = ctx.new_page()
            attach(page)
            page.goto(base + "/index.html?tab=calendar&ym=2027-01", wait_until="load")
            page.wait_for_timeout(1100)
            h = page.evaluate("window.SajuCalendarHighlights(2027, 1)")
            gd = [g["day"] for g in h.get("good", [])]
            cd = [c["day"] for c in h.get("caution", [])]
            check_b(f"{label}: 대길 3일 = {exp_good}", gd == exp_good, gd)
            check_b(f"{label}: 조심 2일 = {exp_caut}", cd == exp_caut, cd)
            check_b(f"{label}: 1967과 다른 날짜 · 요일 정확 · 실명 없음",
                    gd != [15, 27, 24] and cd != [22, 10]
                    and all(x["weekdayKo"] == weekday_ko(2027, 1, x["day"]) for x in h["good"] + h["caution"])
                    and "성민" not in json.dumps(h, ensure_ascii=False), (gd, cd))
            txt = page.locator("#gcalHighlights").inner_text()
            check_b(f"{label}: 화면 요약에 {exp_good[0]}/{exp_good[1]}/{exp_good[2]} 표시",
                    f"1/{exp_good[0]}" in txt and f"1/{exp_good[1]}" in txt and f"1/{exp_good[2]}" in txt, txt[:120])
            text_ok(page, f"{label} 390", 390)
            ctx.close()

        # ------------------------------------------------------------------
        # E. v76 회귀 — 첫 화면 · 탭 이동 · ?preset= 랜딩
        # ------------------------------------------------------------------
        print("--- E. v76 회귀 ---")
        ctx = make_context(browser, 390, 844, FIXED_MS, SEED_1967)
        page = ctx.new_page()
        attach(page)
        page.goto(base + "/index.html", wait_until="load")
        page.wait_for_timeout(1000)
        home = page.evaluate("""() => ({
          gateHidden: document.getElementById('viewGate').hidden,
          readHidden: document.getElementById('viewRead').hidden,
          calHidden: document.getElementById('viewCalendar').hidden,
          tabs: document.querySelectorAll('.mtabs .mtab').length,
          tabCal: (document.querySelector('.mtab[data-view="newyear"]') || {}).textContent || '',
          banner: !!document.getElementById('gateNy'),
          cards: document.querySelectorAll('#viewGate .g-card').length,
          sub: (document.querySelector('#viewGate .g-askcard__sub') || {}).textContent || '',
          presetHidden: document.getElementById('presetLanding').hidden,
        })""")
        check_b("v78 첫 화면: 3카드 대문 열림 · 그림 버튼 3개 · 2027 배너 · 타로와 사주 문구",
                home["gateHidden"] is False and home["readHidden"] is True and home["calHidden"] is True
                and home["tabs"] == 3 and "2027년 운세" in home["tabCal"] and home["banner"]
                and home["cards"] == 3 and "타로와 사주를 함께" in home["sub"] and home["presetHidden"] is True, home)
        shot(page, "v77_390_home.png")
        text_ok(page, "첫 화면 390", 390)
        page.locator('#gateCardTarot').click()
        page.wait_for_timeout(400)
        page.locator('.mtab[data-view="newyear"]').click()
        page.wait_for_timeout(500)
        nyv = page.evaluate("""() => ({
          nyHidden: document.getElementById('viewNewyear').hidden,
          calHidden: document.getElementById('viewCalendar').hidden,
          who: (document.getElementById('ny88Hero') || {}).innerText || '',
          hasBanner: !!document.querySelector('.ny-banner'),
        })""")
        check_b("2027년 운세 탭 클릭 → 2027년 운세 화면(1년 전체 운세 먼저) · 길일 달력은 따로",
                nyv["nyHidden"] is False and nyv["calHidden"] is True and "2027 정미년" in nyv["who"]
                and not nyv["hasBanner"], nyv)
        text_ok(page, "2027년 운세 탭 390", 390)
        page.locator("#nyCalendarOpen").scroll_into_view_if_needed()
        page.locator("#nyCalendarOpen").click()
        page.wait_for_timeout(600)
        cal = page.evaluate("""() => ({
          calHidden: document.getElementById('viewCalendar').hidden,
          title: (document.getElementById('gcalTitle').textContent || '').trim(),
          jump: (document.getElementById('gcalJumpJan').textContent || '').trim(),
          back: (document.getElementById('gcalBackNy') || {}).textContent || '',
        })""")
        check_b("맨 아래 '2027 길일 달력 보기' → 2027년 1월 · 2027년 1월 바로 보기 · ← 2027년 운세로",
                cal["calHidden"] is False and cal["title"] == "2027년 1월" and "2027년 1월 바로 보기" in cal["jump"]
                and "2027년 운세로" in cal["back"], cal)
        text_ok(page, "길일 달력(2027년 1월) 390", 390)
        page.locator("#gcalToday").click()
        page.wait_for_timeout(400)
        check_b("길일 달력에서 오늘 클릭 → 이번 달(2026년 12월)", page.locator("#gcalTitle").inner_text().strip() == "2026년 12월", "")
        page.locator("#gcalJumpJan").click()
        page.wait_for_timeout(400)
        check_b("달력 화면에서 바로 보기 → 2027년 1월 요약 표시",
                page.locator("#gcalTitle").inner_text().strip() == "2027년 1월"
                and "대길 · 움직이기 좋은 날 TOP 3" in page.locator("#gcalHighlights").inner_text(), "")
        page.locator("#gcalBackNy").click()
        page.wait_for_timeout(400)
        check_b("← 2027년 운세로 → 2027년 운세 화면으로 돌아옴",
                page.evaluate("() => !document.getElementById('viewNewyear').hidden && document.getElementById('viewCalendar').hidden"), "")
        ctx.close()

        ctx = make_context(browser, 390, 844, FIXED_MS, SEED_1967)
        page = ctx.new_page()
        attach(page)
        page.goto(base + "/index.html?preset=1967-goat-2027&topic=money", wait_until="load")
        page.wait_for_timeout(900)
        pl = page.evaluate("""() => ({
          hidden: document.getElementById('presetLanding').hidden,
          badge: (document.getElementById('presetBadge').textContent || ''),
          cta: (document.getElementById('presetCta').textContent || ''),
        })""")
        check_b("v76 ?preset= 랜딩 유지", pl["hidden"] is False and "1967년 양띠" in pl["badge"] and "카드 3장 뽑기" in pl["cta"], pl)
        ctx.close()

        # ------------------------------------------------------------------
        # F. 모바일 Web Share(가짜 canShare/share)
        # ------------------------------------------------------------------
        print("--- F. 공유 버튼 분기 ---")
        ctx = make_context(browser, 390, 844, FIXED_MS, SEED_1967, share=True)
        page = ctx.new_page()
        attach(page)
        page.goto(base + "/index.html?tab=calendar&ym=2027-01", wait_until="load")
        page.wait_for_timeout(1000)
        with page.expect_download(timeout=10000) as dl_info:
            page.locator("#gcalCardBtn").click()
        dl_info.value.save_as(os.path.join(dl_dir, "saju-calendar-2027-01-share-test.png"))
        page.wait_for_timeout(400)
        has_share = page.locator("#gcalShareBtn").count() == 1
        check_b("canShare 지원 시 '카톡·문자로 공유하기' 버튼 표시", has_share, "")
        if has_share:
            page.locator("#gcalShareBtn").click()
            page.wait_for_timeout(200)
            sh = page.evaluate("() => ({ n: window.__shared || 0, files: window.__sharedFiles || 0 })")
            check_b("공유 버튼 누르면 PNG 파일 1장으로 navigator.share 호출", sh["n"] == 1 and sh["files"] == 1, sh)
        ctx.close()

        # ------------------------------------------------------------------
        # G. 최종 오류
        # ------------------------------------------------------------------
        print("--- G. 최종 오류 ---")
        check_b("콘솔 오류(console.error) 0건", len(console_errors) == 0, console_errors[:3])
        check_b("페이지 오류(pageerror) 0건", len(page_errors) == 0, page_errors[:3])
        browser.close()

    print()
    if failures:
        print(f"FAIL — {len(failures)}건 실패 (통과 {passed}건)")
        for f in failures:
            print("  ✗", f)
        sys.exit(1)
    print(f"PASS — {passed}건 모두 통과")


if __name__ == "__main__":
    main()
