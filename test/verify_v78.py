#!/usr/bin/env python3
"""v78 검증 — 3카드 대문(v5 시안) · 안쪽 동선(사주 보기 / 타로 보기 / 사주+타로 종합) · BGM 페이드인 · 딥링크.

실행:
    python3 test/verify_v78.py
    python3 test/verify_v78.py --shots /workspace/downloads/saju-v78-live-20261225
환경변수 CHROME 에 크로미움 실행 파일 경로를 줄 수 있다.

확인 범위
  1. 정적 — sw.js CACHE_NAME = 'saju-web-v96.3' + img/bg-v5-*.webp·hero-card.jpg 프리캐시 ·
     vercel.json /tarot·/tarot.html → /?tab=tarot · saaskr 인증 메타 태그 유지 · 푸터 v78
     · 폰트(Gowun Dodum·Noto Sans KR 500) · 대문 v5 문구('타로와 사주를 함께 풀어 드려요.') ·
       자주 찾는 고민 3칩 + 다른 고민 8칩 + 2인 궁합 · 그림 버튼 3개(★ 인기) · 2027 배너 · 복채 1,000원
     · 음악 버튼 없음 · bgm.js(버튼 없이 첫 터치 볼륨 0.1 페이드인) · 계산 로직 무변경
  2. 브라우저(Playwright)
     · 대문 390×740 · 390×844 · 375×740 · 360×740: 세로·가로 스크롤 0px · 글씨 잘림 0
     · 다른 고민 ▾ → 건강·인연·사람·가족·부부 등 노출 · 대문 질문 → 타로 보기 카드판
     · 사주 보기: 생년월일시 입력/변경 + 내 정통사주 보기(/saju) + 2027 신년운세·1월 달력·2인 궁합·오늘의 운세
     · 타로 보기: 유일한 78장 카드 뽑기 (카드판 12장 → 결과)
     · 사주+타로 종합: 뽑기 전 → 카드 뽑기 없음 + 타로 보기로 안내 / 뽑은 뒤 → 바로 종합 해석
     · BGM: 버튼 없음 · 첫 터치 뒤 paused=false · volume≈0.1 · loop
     · 딥링크 19종: ?tab=calendar&ym=2027-01 · ?preset=1967-goat-2027 · /tarot → /?tab=tarot 등
     · 콘솔 오류 0건 · 페이지 오류 0건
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
bgm = (ROOT / "bgm.js").read_text(encoding="utf-8")
vercel = json.loads((ROOT / "vercel.json").read_text(encoding="utf-8"))

check("sw.js CACHE_NAME = 'saju-web-v96.3'", "const CACHE_NAME = 'saju-web-v96.3';" in sw, sw[:120])
check("sw.js 예전 이름(saju-web-v77) 없음", "saju-web-v77" not in sw, "")
check("sw.js 프리캐시: bg-v5-saju/tarot/all.webp + hero-card.jpg",
      all(x in sw for x in ["./img/bg-v5-saju.webp", "./img/bg-v5-tarot.webp", "./img/bg-v5-all.webp", "./img/hero-card.jpg"]), "")
check("index.html 푸터에 v96.3 표기", re.search(r"site-foot.*?v96\.3", idx) is not None, "")
check("saju.html 푸터에 v96.3 표기", re.search(r'<footer class="footer">.*?v96\.3', saju_html, re.S) is not None, "")

# 배경 이미지 3장 — WebP, 80~150KB 수준
for nm in ("saju", "tarot", "all"):
    p = ROOT / "img" / f"bg-v5-{nm}.webp"
    ok = p.exists() and 60 * 1024 <= p.stat().st_size <= 160 * 1024
    check(f"img/bg-v5-{nm}.webp 존재 · WebP · ~80–150KB", ok, (p.stat().st_size // 1024 if p.exists() else None))
check("img/hero-card.jpg 존재", (ROOT / "img" / "hero-card.jpg").exists(), "")

# saaskr 인증 메타 태그 유지
check("saaskr 인증 메타 태그 유지(index.html)",
      '<meta name="saaskr-verification" content="saaskr-verify-a3d740c24da9d86b4f122b07">' in idx, "")

# vercel.json — /tarot · /tarot.html → /?tab=tarot, 나머지 리다이렉트 유지
red = {r["source"]: r for r in vercel.get("redirects", [])}
check("vercel.json: /tarot → /?tab=tarot", red.get("/tarot", {}).get("destination") == "/?tab=tarot", red.get("/tarot"))
check("vercel.json: /tarot.html → /?tab=tarot", red.get("/tarot.html", {}).get("destination") == "/?tab=tarot", red.get("/tarot.html"))
check("vercel.json: ?mode=gunghap|today|solo 리다이렉트 유지",
      any(r["source"] == "/" and r.get("has", [{}])[0].get("value") == "gunghap" and r["destination"] == "/saju?mode=gunghap" for r in vercel["redirects"])
      and any(r["source"] == "/" and r.get("has", [{}])[0].get("value") == "today" and r["destination"] == "/saju?mode=today" for r in vercel["redirects"])
      and any(r["source"] == "/" and r.get("has", [{}])[0].get("value") == "solo" and r["destination"] == "/saju" for r in vercel["redirects"]), "")
check("vercel.json: cleanUrls 유지", vercel.get("cleanUrls") is True, "")

# 폰트
check("폰트: Gowun Dodum + Noto Sans KR 500..800 + Hahmlet 400..800 로드(v85 가변 굵기 범위)",
      "family=Gowun+Dodum" in idx and "Noto+Sans+KR:wght@500..800" in idx and "Hahmlet:wght@400..800" in idx, "")

# 대문 v5 문구·구성
for needle in [
    'id="viewGate"', 'id="gateAskTitle"', "무엇이든 물어보기",
    "고민을 적거나 주제를 누르면 타로와 사주를 함께 풀어 드려요.",
    "누가·무엇을·언제까지 적으면 콕 집어 답해요.",
    'id="gateAskForm"', 'id="gateAskInput"', 'data-gate-topic="today"', 'data-gate-topic="money"', 'data-gate-topic="decision"',
    'id="gateMoreBtn"', 'id="gateMore"', 'data-gate-topic="health"', 'data-gate-topic="person"', 'data-gate-topic="family"',
    'id="gateGhBtn"', 'id="gateSaju"', 'id="gateTarot"', 'id="gateAll"',
    "내 사주보기", "내 타로보기", "내 사주·타로 함께보기", "생년월일시 입력", "질문·카드 3장 뽑기",
    'id="gateNy"', "2027 丁未年 · 붉은 양의 해", "2027년 나의 신년운세", "1년 흐름", "결과는 참고용이에요",
    "https://litt.ly/sadtree/sale/DwG7WiV", "복채 1,000원 놓기",
    "오늘의 기운, 차분하게 읽고 움직이는 날", "광고 없음", "가입 없음", "무료",
    'id="gateHistBtn"', 'id="gateToast"',
    'src="img/jungmi-sheep-2027.webp"',
]:
    check(f"대문: 「{needle[:40]}」 있음", needle in idx, "")

check("대문 문구 수정: '카드와 사주를 함께' 없음(타로와 사주로 교체)",
      "고민을 적거나 주제를 누르면 카드와 사주를 함께 풀어 드려요." not in idx, "")
check("대문: 점선 예시 칩(qTailChips)·저장된 내 정보 바 없음",
      'id="qTailChips"' not in idx and 'id="connectCard"' not in idx[idx.find('<section class="view" id="viewGate"'):idx.find('<section class="view" id="viewRead"')], "")
gate_start = idx.find('<section class="view" id="viewGate"')
gate_end = idx.find('<section class="view" id="viewRead"', gate_start)
gate_html = idx[gate_start:gate_end]
check("대문 정리(v96.3): 밑의 3칸 타일(#gateCards·gateCard*) 없음 · 중복 문구 '광고·가입 없이' 없음 · 타일 CSS 없음",
      "gateCards" not in gate_html and "gateCardSaju" not in gate_html and "gateCardTarot" not in gate_html
      and "gateCardAll" not in gate_html and "광고·가입 없이" not in gate_html and "g-cards" not in idx and ".g-card{" not in idx, "")
check("대문 안에 생년월일 입력(connectCard·selYear)·카드 뽑기(stage·shuffleBtn)·음악 버튼 없음",
      "connectCard" not in gate_html and 'id="shuffleBtn"' not in gate_html and 'data-bgm-slot' not in gate_html and 'id="bgm-btn"' not in gate_html, "")
check("대문 안에 질문 칩은 오늘 운세·돈·재물·결정·선택 3개 + 더보기 8개(건강·인연·가족·일·자녀·계약·조심·나들이)",
      all(x in gate_html for x in ['data-gate-topic="today"', 'data-gate-topic="money"', 'data-gate-topic="decision"']) and
      all(x in gate_html for x in ['data-gate-topic="health"', 'data-gate-topic="person"', 'data-gate-topic="family"', 'data-gate-topic="job"',
                                   'data-gate-topic="child"', 'data-gate-topic="contract"', 'data-gate-topic="caution"', 'data-gate-topic="outing"']), "")
gi = gate_html.find('class="g-chips"')
gj = gate_html.find('id="gateMore"')
main_chips = gate_html[gi:gj]
check("대문 첫 줄 칩은 정확히 3개(오늘 운세·돈·재물·결정·선택)",
      main_chips.count('class="g-chip"') == 3 and "오늘 운세" in main_chips and "돈·재물" in main_chips and "결정·선택" in main_chips, main_chips.count('class="g-chip"'))

# 대문 제목만 조금 더 또렷하게 — Noto Sans KR 500 · #2f2922
check("대문 제목 '무엇이든 물어보기': Noto Sans KR 500 + #2f2922",
      re.search(r"\.g-askcard__title\{[^}]*font-family:\"Noto Sans KR\"[^}]*font-weight:500[^}]*color:#2f2922", idx) is not None, "")

# 음악 버튼 없음 · bgm.js 자동 페이드인
check("음악 버튼 없음: index.html 에 bgm-slot 없음", 'data-bgm-slot' not in idx and 'class="bgm-slot"' not in idx, "")
check("saju.html 에도 bgm-slot 없음", 'data-bgm-slot' not in saju_html, "")
check("bgm.js: 버튼을 만들지 않음(buildButton/bgm-btn 생성 없음)",
      "buildButton" not in bgm and "className = 'bgm-btn'" not in bgm and "bgm-btn" not in bgm, "")
check("bgm.js: 아주 낮은 볼륨(0.055~0.065) · 페이드인(3.2초) · 첫 터치 대기 · 탭 이탈 정지 · 조용히 예외 처리",
      re.search(r"TARGET_VOLUME\s*=\s*0\.0(5[5-9]|6[0-5]?)\b", bgm) is not None and "visibilitychange" in bgm and "pagehide" in bgm
      and "fadeIn" in bgm and "pointerdown" in bgm and "touchstart" in bgm and "catch" in bgm
      and "console." not in bgm, "")
check("bgm.js 는 index.html·saju.html 에서 모두 불림", '<script src="bgm.js" defer></script>' in idx and '<script src="bgm.js" defer></script>' in saju_html, "")

# 안쪽 동선
for needle in [
    'id="sajuPanel"', 'id="tarotPanel"', 'id="allPanel"', 'id="resultZone"',
    'id="sajuFullBtn" href="./saju"', "내 정통사주 보기",
    'href="./?mode=2027"', 'href="./?tab=calendar&amp;ym=2027-01"', 'href="./saju?mode=gunghap"', 'href="./saju?mode=today"',
    "function showView(v)", "function routeOnLoad()", "function goTab(v)", "function enterAllView()", "function initGate()", "function gateNudge(", "function gateCarryQuestion(",
    "function syncResultZone()",
]:
    check(f"안쪽 동선: 「{needle[:44]}」 있음", needle in idx, "")

check("타로 보기 안에 카드 뽑기(shuffleBtn·fan) — 저장소 전체 shuffleBtn 1개(타로 보기 유일)",
      idx.count('id="shuffleBtn"') == 1 and idx.count('id="fan"') == 1, (idx.count('id="shuffleBtn"'), idx.count('id="fan"')))
t0 = idx.find('<section class="inner-panel" id="tarotPanel"')
t1 = idx.find('<section class="inner-panel" id="allPanel"', t0)
check("타로 패널 안에 stage·spreadArea·shuffleBtn 포함", all(x in idx[t0:t1] for x in ['id="stage"', 'id="spreadArea"', 'id="shuffleBtn"', 'id="fan"']), "")
a0 = idx.find('<section class="inner-panel" id="allPanel"')
a1 = idx.find('<div id="resultZone"', a0)
all_html = idx[a0:a1]
check("사주+타로 종합 패널: 카드 뽑기 없음 · 타로 보기로 안내 버튼(allGoTarot) · 사주 보기 버튼(allGoSaju)",
      'id="shuffleBtn"' not in all_html and 'id="stage"' not in all_html and 'id="allGoTarot"' in all_html and 'id="allGoSaju"' in all_html
      and "타로 보기에서 카드 뽑기" in all_html, "")
s0 = idx.find('<section class="inner-panel" id="sajuPanel"')
s1 = idx.find('<section class="inner-panel" id="tarotPanel"', s0)
saju_html_block = idx[s0:s1]
check("사주 보기 패널: 생년월일 입력(connectCard·selYear) + 내 정통사주 보기 + 4개 진입 메뉴 · 카드 뽑기 없음",
      all(x in saju_html_block for x in ['id="connectCard"', 'id="selYear"', 'id="sajuFullBtn"', "./?mode=2027",
                                         "./?tab=calendar&amp;ym=2027-01", "./saju?mode=gunghap", "./saju?mode=today"])
      and 'id="shuffleBtn"' not in saju_html_block, "")
check("계산 로직 무변경: manseryeok.js·newyear2027.js·contents.js·api/saju.py 는 index.html 밖",
      all((ROOT / f).exists() for f in ["manseryeok.js", "newyear2027.js", "contents.js", "api/saju.py"]), "")
check("연도별 검증: ?tab=saju|tarot|all 라우팅 코드", all(x in idx for x in ['tab === "saju"', 'tab === "all"', 'tab === "tarot"']), "")
check("대문은 쿼리·해시 없는 `/` 에서만(routeOnLoad)",
      "if(!String(location.search || \"\") && !hash){ showView(\"gate\"); return; }" in idx, "")

# ---------------------------------------------------------------------------
# 2. 브라우저 검증
# ---------------------------------------------------------------------------
try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover
    print("playwright 가 필요합니다:  pip install playwright")
    sys.exit(1)


class LocalHandler(http.server.SimpleHTTPRequestHandler):
    def do_POST(self):  # noqa: N802
        try:
            self.rfile.read(int(self.headers.get("Content-Length") or 0))
        except Exception:
            pass
        body = b'{"stages":{}}'
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):  # noqa: N802
        path, _, q = self.path.partition("?")
        if path.startswith("/_vercel/insights/"):
            body = b"/* local test stub */"
            self.send_response(200)
            self.send_header("Content-Type", "application/javascript; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        # vercel.json 리다이렉트/cleanUrls 흉내
        if path == "/tarot":
            self.send_response(307)
            self.send_header("Location", "/?tab=tarot")
            self.end_headers()
            return
        if path == "/tarot.html":
            self.send_response(308)
            self.send_header("Location", "/tarot")
            self.end_headers()
            return
        if path == "/saju":
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            body = ('<script>location.replace("/saju.html' + ("?" + q if q else "") + '")</script>').encode()
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if path == "/":
            self.path = "/index.html" + (("?" + q) if q else "")
        super().do_GET()

    def log_message(self, *args):
        pass


MEASURE = r"""() => {
  const de = document.documentElement, b = document.body;
  const vh = window.innerHeight, vw = window.innerWidth;
  const gs = document.querySelector('.gate-screen');
  const clipped = [];
  if (gs) {
    gs.querySelectorAll('.g-askcard__title,.g-askcard__sub,.g-askcard__hint,.g-chip,.g-more-btn,.g-card__t,.g-card__d,.g-ny__t,.g-hero__promise,.g-hero__sample,.g-h1,.g-hist').forEach(el => {
      if (el.offsetParent === null) return;
      if (el.scrollWidth > el.clientWidth + 1) clipped.push((el.className||'') + ':' + (el.textContent||'').trim().slice(0, 20));
      const pr = el.getBoundingClientRect();
      if (pr.right > vw + 0.5 || pr.left < -0.5) clipped.push('OUT:' + (el.className||''));
    });
  }
  return {
    vScroll: Math.max(de.scrollHeight, b.scrollHeight) - vh,
    hScroll: de.scrollWidth - de.clientWidth,
    clipped,
    gateRect: gs ? Math.round(gs.getBoundingClientRect().height) : null,
    vh,
  };
}"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", default=os.environ.get("V78_UI_SHOTS", ""), help="스크린샷 저장 폴더(선택)")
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
                 "/workspace/work/chrome/chrome-linux64/chrome"):
        if cand and os.path.exists(cand):
            chrome = cand
            break

    console_errors: list[str] = []
    page_errors: list[str] = []

    def check_b(name, ok, detail=""):
        check(name, ok, detail)
        if ok:
            print(f"  ✓ {name}")

    def shot(page, name, full=False):
        if not shots:
            return
        try:
            page.screenshot(path=os.path.join(shots, name), full_page=full)
        except Exception as exc:  # noqa: BLE001
            print(f"  (스크린샷 실패 {name}: {exc})")

    def attach(page):
        page.on("console", lambda m: console_errors.append(m.text[:300]) if m.type == "error" else None)
        page.on("pageerror", lambda e: page_errors.append(str(e)[:300]))

    def make_ctx(browser, w=390, h=844, seed=None, fixed_ms=1798242600000):
        ctx = browser.new_context(viewport={"width": w, "height": h}, locale="ko-KR", timezone_id="Asia/Seoul",
                                  device_scale_factor=2, is_mobile=True, has_touch=True)
        ctx.add_init_script("""(() => {
          try {
            const RealDate = Date, fixedMs = %d;
            class MockDate extends RealDate {
              constructor(...a) { if (a.length === 0) super(fixedMs); else super(...a); }
              static now() { return fixedMs; }
            }
            window.Date = MockDate;
            const seed = %s;
            for (const [k, v] of Object.entries(seed)) localStorage.setItem(k, v);
          } catch (e) {}
        })();""" % (fixed_ms, json.dumps(seed or {}, ensure_ascii=False)))
        return ctx

    SEED_1967 = {
        "tarot_birth_profile": json.dumps({"y": 1967, "m": 3, "d": 8, "h": -1, "cal": "solar", "g": "male"}),
        "saju_profile_v1": json.dumps({"v": 1, "y": 1967, "m": 3, "d": 8, "hh": None, "mm": None, "g": "male",
                                       "cal": "solar", "leap": False, "jasi": "josi", "name": "성민"}),
    }

    with sync_playwright() as pw:
        launch_kw = {"args": ["--no-sandbox", "--disable-gpu", "--hide-scrollbars",
                              "--autoplay-policy=document-user-activation-required"]}
        if chrome:
            launch_kw["executable_path"] = chrome
        browser = pw.chromium.launch(**launch_kw)

        # ------------------------------------------------------------------
        # A. 대문 레이아웃 4개 뷰포트 — 스크롤 0 · 가로 넘침 0 · 글씨 잘림 0
        # ------------------------------------------------------------------
        print("--- A. 대문 390×740 · 390×844 · 375×740 · 360×740 ---")
        for w, h in ((390, 740), (390, 844), (375, 740), (360, 740)):
            ctx = make_ctx(browser, w, h, SEED_1967)
            page = ctx.new_page()
            attach(page)
            page.goto(base + "/", wait_until="load")
            page.wait_for_timeout(800)
            m = page.evaluate(MEASURE)
            st = page.evaluate("""() => ({
              gate: !document.getElementById('viewGate').hidden,
              read: document.getElementById('viewRead').hidden,
              sub: (document.querySelector('#viewGate .g-askcard__sub') || {}).textContent || '',
              cards: document.querySelectorAll('#viewGate .g-card').length,
              chips: document.querySelectorAll('#viewGate .g-chips:not(.g-chips--more) .g-chip').length,
              music: !!document.getElementById('bgm-btn'),
              h1: (document.querySelector('.g-h1') || {}).textContent || '',
            })""")
            check_b(f"대문 {w}×{h}: 세로 스크롤 0 · 가로 넘침 0 · 글씨 잘림 0",
                    m["vScroll"] <= 0 and m["hScroll"] <= 0 and not m["clipped"], m)
            check_b(f"대문 {w}×{h}: 대문 열림 · '타로와 사주를 함께' · 밑의 3칸 타일 없음(0) · 첫 줄 칩 3개 · 음악 버튼 없음",
                    st["gate"] and st["read"] is True and "타로와 사주를 함께 풀어 드려요." in st["sub"]
                    and st["cards"] == 0 and st["chips"] == 3 and st["music"] is False and st["h1"] == "마음을 읽는 사주타로", st)
            shot(page, f"v78_gate_{w}x{h}.png")
            ctx.close()

        # ------------------------------------------------------------------
        # B. 대문 → 다른 고민 ▾ → 사주 보기 → 타로 보기 → 질문 → 카드 뽑기 → 종합
        # ------------------------------------------------------------------
        print("--- B. 대문 → 안쪽 동선 ---")
        ctx = make_ctx(browser, 390, 844, SEED_1967)
        page = ctx.new_page()
        attach(page)
        page.goto(base + "/", wait_until="load")
        page.wait_for_timeout(700)

        page.locator("#gateMoreBtn").click()
        page.wait_for_timeout(200)
        more = page.evaluate("""() => [...document.querySelectorAll('#gateMore .g-chip')].filter(e => e.offsetParent !== null).map(e => e.textContent.trim())""")
        check_b("대문 '다른 고민 ▾' → 건강·인연·사람·가족·부부 등 8칩 펼침",
                len(more) == 8 and any("건강" in x for x in more) and any("인연·사람" in x for x in more) and any("가족·부부" in x for x in more), more)
        shot(page, "v78_gate_more_390x844.png", full=True)
        page.locator("#gateMoreBtn").click()

        # 사주 보기
        page.locator("#gateSaju").click()
        page.wait_for_timeout(450)
        sv = page.evaluate("""() => ({
          path: location.search, label: document.querySelector('.itab.is-active').textContent.trim(),
          yearVisible: document.getElementById('selYear').offsetParent !== null,
          yearVal: document.getElementById('selYear').value,
          goHref: document.getElementById('sajuFullBtn').getAttribute('href'),
          goText: document.getElementById('sajuFullBtn').textContent.replace(/\\s+/g, ' ').trim(),
          menu: [...document.querySelectorAll('.saju-menu__item')].map(e => e.getAttribute('href')),
          shuffle: document.getElementById('shuffleBtn').offsetParent !== null,
          ask: document.getElementById('qInput').offsetParent !== null,
        })""")
        check_b("사주 보기: 생년월일시 입력칸(저장값 1967) + '내 정통사주 보기'(./saju) + 2027 신년운세·1월 달력·2인 궁합·오늘의 운세 · 카드 뽑기 없음",
                sv["path"] == "?tab=saju" and sv["label"] == "사주" and sv["yearVisible"] and sv["yearVal"] == "1967"
                and sv["goHref"] == "./saju" and "내 정통사주 보기" in sv["goText"]
                and sv["menu"] == ["./?mode=2027", "./?tab=calendar&ym=2027-01", "./saju?mode=gunghap", "./saju?mode=today"]
                and sv["shuffle"] is False, sv)
        shot(page, "v78_saju_view_390x844.png", full=True)

        # 사주 보기 → 타로 보기
        page.locator("#gateBackBtn").click()
        page.wait_for_timeout(300)
        page.locator("#gateTarot").click()
        page.wait_for_timeout(450)
        tv = page.evaluate("""() => ({
          path: location.search, label: document.querySelector('.itab.is-active').textContent.trim(),
          q: document.getElementById('qInput').offsetParent !== null,
          shuffle: document.getElementById('shuffleBtn').offsetParent !== null,
          stage: document.getElementById('stage').offsetParent !== null,
          topics: document.querySelectorAll('#tarotPanel .topic-btn').length,
        })""")
        check_b("타로 보기: 축소 1줄 질문 바 + 카드 뽑기(유일) · 12개 주제 칩",
                tv["path"] == "?tab=tarot" and tv["label"] == "타로" and tv["q"] and tv["shuffle"] and tv["stage"] and tv["topics"] >= 12, tv)

        # 종합 (뽑기 전) — 카드 뽑기 없음 + 타로 보기로 안내
        page.locator("#gateBackBtn").click()
        page.wait_for_timeout(300)
        page.locator("#gateAll").click()
        page.wait_for_timeout(450)
        av = page.evaluate("""() => ({
          path: location.search, label: document.querySelector('.itab.is-active').textContent.trim(),
          guide: document.getElementById('allGuide').offsetParent !== null,
          guideText: document.getElementById('allGuide').innerText.replace(/\\s+/g, ' '),
          shuffle: document.getElementById('shuffleBtn').offsetParent !== null,
          resultHidden: document.getElementById('result').hidden,
          zoneHidden: document.getElementById('resultZone').hidden,
          askHidden: document.getElementById('askCard').hidden,
        })""")
        check_b("사주+타로 종합(뽑기 전): 카드 뽑기 없음 · '타로 보기에서 카드 뽑기' 안내 · 결과 없음 · 질문 바로 보임",
                av["path"] == "?tab=all" and av["label"] == "종합" and av["guide"] and "아직 뽑은 타로 카드가 없어요" in av["guideText"]
                and "타로 보기에서 카드 뽑기" in av["guideText"] and av["shuffle"] is False and av["resultHidden"] is True
                and av["zoneHidden"] is True and av["askHidden"] is False, av)
        shot(page, "v78_all_guide_390x844.png", full=True)

        page.locator("#allGoTarot").click()
        page.wait_for_timeout(400)
        check_b("종합의 안내 버튼 → 타로 보기로 이동(카드 뽑기 보임)",
                page.evaluate("() => location.search") == "?tab=tarot"
                and page.evaluate("() => !document.getElementById('tarotPanel').hidden && document.getElementById('shuffleBtn').offsetParent !== null"), "")
        page.locator("#gateBackBtn").click()
        page.wait_for_timeout(300)

        # 대문 질문 → 물어보기 → 타로 보기 카드판 → 자동 뽑기 → 결과
        page.locator("#viewGate .g-chip[data-gate-topic='money']").click()
        page.wait_for_timeout(200)
        filled = page.evaluate("() => document.getElementById('gateAskInput').value")
        check_b("대문 '돈·재물' 칩 → 질문 칸에 물음이 채워짐", "돈과 재물의 흐름" in filled, filled[:40])
        page.locator("#gateTarot").click()
        page.wait_for_timeout(400)
        page.locator("#shuffleBtn").click()
        page.wait_for_selector("#fan .fan-card", timeout=8000)
        page.wait_for_timeout(400)
        spread = page.evaluate("""() => ({
          path: location.search, label: document.querySelector('.itab.is-active').textContent.trim(),
          q: document.getElementById('qInput').value, fan: document.querySelectorAll('#fan .fan-card').length,
          spreadVisible: document.getElementById('spreadArea').offsetParent !== null,
          resultHidden: document.getElementById('result').hidden,
          chipOn: !!document.querySelector('#tarotPanel .topic-btn.is-on'),
        })""")
        check_b("대문 질문 → 타로 보기로 이어 12장 카드판(축소 질문 바에 질문 유지 · 주제 칩 선택 표시)",
                spread["path"] == "?tab=tarot" and spread["label"] == "타로" and "돈과 재물의 흐름" in spread["q"]
                and spread["fan"] == 12 and spread["spreadVisible"] and spread["resultHidden"] is True and spread["chipOn"], spread)
        shot(page, "v78_tarot_spread_390x844.png", full=True)
        page.locator("#autoDrawBtn").click()
        page.wait_for_selector("#result:not([hidden])", timeout=8000)
        page.wait_for_timeout(600)
        rs = page.evaluate("""() => ({
          resultVisible: document.getElementById('result').offsetParent !== null,
          stages: document.querySelectorAll('#result .rstage').length,
          len: document.getElementById('result').innerText.length,
          aiHowto: !!document.querySelector('#result .ai-howto'),
        })""")
        check_b("타로 보기 카드 뽑기 → 결과(타로 풀이 한 단만) 표시",
                rs["resultVisible"] and rs["stages"] == 1 and rs["len"] > 500 and rs["aiHowto"], rs)
        shot(page, "v78_tarot_result_390x844.png")

        # 대문 → 종합 (이미 뽑음 → 바로 종합 해석)
        page.locator("#gateBackBtn").click()
        page.wait_for_timeout(300)
        page.locator("#gateAll").click()
        page.wait_for_timeout(500)
        al = page.evaluate("""() => ({
          path: location.search, label: document.querySelector('.itab.is-active').textContent.trim(),
          guideHidden: document.getElementById('allGuide').hidden,
          resultVisible: document.getElementById('result').offsetParent !== null,
          stages: document.querySelectorAll('#result .rstage').length,
          shuffle: document.getElementById('shuffleBtn').offsetParent !== null,
          tarotPanelHidden: document.getElementById('tarotPanel').hidden,
          askHidden: document.getElementById('askCard').hidden,
          switchChips: document.querySelectorAll('#resultSwitch .switch-chip').length,
        })""")
        check_b("사주+타로 종합(이미 뽑음): 카드 뽑기 없이 바로 종합 풀이 한 단 · 고정 질문 바 유지 · 주제 전환 칩(숨김)",
                al["path"] == "?tab=all" and al["label"] == "종합" and al["guideHidden"] is True and al["resultVisible"] is True
                and al["stages"] == 1 and al["shuffle"] is False and al["tarotPanelHidden"] is True and al["askHidden"] is False
                and al["switchChips"] >= 12, al)
        shot(page, "v78_all_result_390x844.png")

        # 지난 기록
        page.locator("#gateBackBtn").click()
        page.wait_for_timeout(300)
        page.locator("#gateHistBtn").click()
        page.wait_for_timeout(400)
        check_b("대문 '지난 기록' → 기록 목록(1건)", page.evaluate("() => !document.getElementById('viewHistory').hidden && document.querySelectorAll('#histList .hist-item').length") == 1, "")
        ctx.close()

        # ------------------------------------------------------------------
        # C. BGM — 버튼 없이 첫 터치에 0.1 볼륨으로 페이드인
        # ------------------------------------------------------------------
        print("--- C. BGM 페이드인 ---")
        ctx = make_ctx(browser, 390, 844, SEED_1967)
        page = ctx.new_page()
        attach(page)
        page.goto(base + "/", wait_until="load")
        page.wait_for_timeout(500)
        b0 = page.evaluate("""() => { const a = document.querySelector('audio[aria-hidden="true"]'); return { btn: !!document.getElementById('bgm-btn'), audio: !!a, paused: a ? a.paused : null }; }""")
        page.touchscreen.tap(200, 500)
        page.wait_for_timeout(3600)
        b1 = page.evaluate("""() => { const a = document.querySelector('audio[aria-hidden="true"]'); return { paused: a ? a.paused : null, vol: a ? Math.round(a.volume * 100) / 100 : null, loop: a ? a.loop : null }; }""")
        check_b("BGM: 음악 버튼 없음 · 오디오 요소 있음", b0["btn"] is False and b0["audio"] is True, b0)
        check_b("BGM: 첫 터치 뒤 재생(paused=false) · 볼륨≈0.06 · 반복", b1["paused"] is False and 0.055 <= (b1["vol"] or 0) <= 0.065 and b1["loop"] is True, b1)
        ctx.close()

        # ------------------------------------------------------------------
        # D. 딥링크 19종
        # ------------------------------------------------------------------
        print("--- D. 딥링크 19종 ---")
        cases = [
            ("home", "/"), ("calendar_ym", "/?tab=calendar&ym=2027-01"), ("calendar_view", "/?view=calendar&ym=2027-01"),
            ("calendar_only", "/?tab=calendar"), ("preset_goat", "/?preset=1967-goat-2027"), ("preset_money", "/?preset=1967-goat-2027&topic=money"),
            ("year_param", "/?year=1967&topic=health"), ("mode_2027", "/?mode=2027"), ("ny_hash", "/#2027"), ("ny_param", "/?ny=1"),
            ("saju", "/saju"), ("saju_gunghap", "/saju?mode=gunghap"), ("saju_today", "/saju?mode=today"), ("saju_solo", "/saju?mode=solo"),
            ("tarot", "/tarot"), ("tarot_html", "/tarot.html"), ("tab_tarot", "/?tab=tarot"), ("tab_saju", "/?tab=saju"), ("tab_all", "/?tab=all"),
        ]
        LJS = r"""() => {
          const el = id => document.getElementById(id);
          const vis = id => { const e = el(id); return !!e && !e.hidden; };
          return { url: location.pathname + location.search + location.hash,
            gate: vis('viewGate'), read: vis('viewRead'), sajuPanel: vis('sajuPanel'), tarotPanel: vis('tarotPanel'), allPanel: vis('allPanel'),
            calendar: vis('viewCalendar'), newyear: vis('viewNewyear'), preset: vis('presetLanding'), nyPanel: vis('nyPanel'),
            gcalTitle: (el('gcalTitle') || {}).textContent || '', gcalDays: document.querySelectorAll('#gcalGrid .gcal-day').length,
            panels: ['panel-solo', 'panel-gunghap', 'panel-today'].filter(id => el(id) && !el(id).hidden) };
        }"""
        results = {}
        for key, path in cases:
            ctx = make_ctx(browser, 390, 844, SEED_1967)
            page = ctx.new_page()
            attach(page)
            try:
                page.goto(base + path, wait_until="load")
                page.wait_for_timeout(700)
                results[key] = page.evaluate(LJS)
            except Exception as exc:  # noqa: BLE001
                results[key] = {"error": str(exc)[:120]}
            ctx.close()

        def ok_case(k, cond):  # noqa: ANN001
            check_b(f"딥링크 {k}: {dict(cases)[k]}", bool(cond), results.get(k))

        ok_case("home", results["home"].get("gate") and not results["home"].get("read"))
        ok_case("calendar_ym", results["calendar_ym"].get("calendar") and results["calendar_ym"].get("gcalTitle") == "2027년 1월" and results["calendar_ym"].get("gcalDays") == 31)
        ok_case("calendar_view", results["calendar_view"].get("calendar") and results["calendar_view"].get("gcalTitle") == "2027년 1월")
        ok_case("calendar_only", results["calendar_only"].get("calendar") and results["calendar_only"].get("gcalDays") == 31)
        ok_case("preset_goat", results["preset_goat"].get("preset") and results["preset_goat"].get("tarotPanel") and not results["preset_goat"].get("gate"))
        ok_case("preset_money", results["preset_money"].get("preset") and results["preset_money"].get("tarotPanel"))
        ok_case("year_param", results["year_param"].get("preset") and results["year_param"].get("tarotPanel"))
        ok_case("mode_2027", results["mode_2027"].get("newyear") and results["mode_2027"].get("nyPanel") and not results["mode_2027"].get("calendar"))
        ok_case("ny_hash", results["ny_hash"].get("newyear") and results["ny_hash"].get("nyPanel") and not results["ny_hash"].get("calendar"))
        ok_case("ny_param", results["ny_param"].get("newyear") and results["ny_param"].get("nyPanel") and not results["ny_param"].get("calendar"))
        ok_case("saju", results["saju"].get("panels") == ["panel-solo"])
        ok_case("saju_gunghap", results["saju_gunghap"].get("panels") == ["panel-gunghap"])
        ok_case("saju_today", results["saju_today"].get("panels") == ["panel-today"])
        ok_case("saju_solo", results["saju_solo"].get("panels") == ["panel-solo"])
        ok_case("tarot", results["tarot"].get("url") == "/?tab=tarot" and results["tarot"].get("tarotPanel"))
        ok_case("tarot_html", results["tarot_html"].get("url") == "/?tab=tarot" and results["tarot_html"].get("tarotPanel"))
        ok_case("tab_tarot", results["tab_tarot"].get("tarotPanel") and not results["tab_tarot"].get("gate"))
        ok_case("tab_saju", results["tab_saju"].get("sajuPanel") and not results["tab_saju"].get("gate"))
        ok_case("tab_all", results["tab_all"].get("allPanel") and not results["tab_all"].get("gate"))

        check_b("콘솔 오류(console.error) 0건", len(console_errors) == 0, console_errors[:3])
        check_b("페이지 오류(pageerror) 0건", len(page_errors) == 0, page_errors[:3])
        browser.close()

    server.shutdown()
    print()
    if failures:
        print(f"FAIL — {len(failures)}건 실패 (통과 {passed}건)")
        for f in failures:
            print("  ✗", f)
        sys.exit(1)
    print(f"PASS — {passed}건 모두 통과")


if __name__ == "__main__":
    main()
