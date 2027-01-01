#!/usr/bin/env python3
"""v74 검증 — 2027 미끼형(초대장·가족조회·가벼운 절단선) 브랜치.

실행:
    python3 test/verify_v74_newyear_funnel.py
    python3 test/verify_v74_newyear_funnel.py --shots /workspace/downloads/v74-newyear
환경변수 CHROME 에 크로미움 실행 파일 경로를 줄 수 있다.

확인 범위
  1. sw.js CACHE_NAME = 'saju-web-v96.2' (v74 없음 · v74 기능은 이 테스트 전체에서 계속 검증)
  2. 정적 확인 — newyear2027.js · index.html · sw.js
     · 무료 전면: 2027 한 장 요약 성적표(키워드 + 재물·건강·가족·일(문서) 신호등 4칸)
       + 내 사주 × 2027 정미년(丁未) 궁합 한 줄 + 승부 걸 1달(최고 1개) · 몸 사릴 1달(최저 1개) · 피할 함정 1개
     · 공유·연쇄 유입: 📸 초대장형 2027 한 장 카드 저장 · 👨‍👩‍👧 배우자·자식 2027년 바로 보기
     · 가벼운 절단선: 12개월 전체 날짜 체크리스트 · 귀인일 · 피할 날짜 + 복채 1,000원 · 2027 상세 PDF(기존 리틀리 주소 그대로)
       + 🔮 타로로 2027년 심층 풀이 보기(12장 직접 뽑기 유지)
     · 전환 숫자 4개 훅 nyTrack · sadtree_ny2027_metrics · sadtree:metric · dataLayer
     · 오프라인 QR 생성기(외부 CDN 없음) · 1080×1620 초대장 캔버스 헬퍼
  3. 브라우저(390×844, Playwright) —
     · 무료 전면에 1달/1달/함정 1개만 보이고, 2번째 달·귀인일·4대 체크·개운 팁·12달 표는 접힘(#nyMore) 안(checkVisibility 바깥)
     · 계산값 검증(1달 = 월운 fit 최고/최저 달 · 날짜 범위 = 만세력 월운 기간 · 문구 날조 0)
     · 초대장 PNG(1080×1620) 실제 생성 · 문구/주소/QR 그려짐 · QR을 실제로 읽어 https://sadtreesaju.vercel.app 확인
     · QR 생성 실패 시에도 멈추지 않고 안내(우아한 처리)
     · 배우자·자식 바로 보기 → 입력 폼 열림 → 조회 → 내 정보(tarot_birth_profile·saju_profile_v1) 덮어쓰지 않음 → 내 결과로 복귀
     · 절단선 아래 복채/PDF 링크가 기존 리틀리 주소와 일치 · 12장 직접 뽑기 유지
     · 전환 숫자 4개(result_view · share_save · family_recheck · support_click) 기록
     · 390px 가로 넘침 0 · 콘솔/페이지 오류 0 · '기간 ' 0건 · 스크린샷 + 초대장 PNG 파일 저장
"""
from __future__ import annotations

import argparse
import base64
import functools
import http.server
import io
import json
import os
import re
import sys
import threading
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


# ---------------------------------------------------------------------------
# 1. sw.js 캐시 버전
# ---------------------------------------------------------------------------
sw = (ROOT / "sw.js").read_text(encoding="utf-8")
check("sw.js CACHE_NAME = 'saju-web-v96.2'", "const CACHE_NAME = 'saju-web-v96.2';" in sw, sw[:200])
check("sw.js 예전 캐시 이름(saju-web-v73·v74) 없음", "saju-web-v73" not in sw and "saju-web-v74" not in sw, "")

# ---------------------------------------------------------------------------
# 2. 정적 확인
# ---------------------------------------------------------------------------
ny_js = (ROOT / "newyear2027.js").read_text(encoding="utf-8")
idx_html = (ROOT / "index.html").read_text(encoding="utf-8")
saju_html = (ROOT / "saju.html").read_text(encoding="utf-8")

for needle in [
    "2027 한 장 요약 성적표", "내 사주 × 2027 정미년(丁未) 궁합",
    "재물", "건강", "가족", "일(문서)",
    "승부 걸 1달", "몸 사릴 1달", "2027 피할 함정 1개",
    "📸 초대장형 2027 한 장 카드 저장", "👨‍👩‍👧 배우자·자식 2027년 바로 보기",
    "12개월 전체 날짜 체크리스트 · 귀인일 · 피할 날짜",
    "복채 1,000원 보내기", "2027 상세 체크리스트 PDF 보기",
    "🔮 타로로 2027년 심층 풀이 보기",
    "승부 걸 2달", "몸 사릴 2달", "2027 귀인일", "5060 현실 4대 체크", "개운 팁",
    "https://sadtreesaju.vercel.app",
]:
    check(f"newyear2027.js: 「{needle}」 문구 있음", needle in ny_js, "")

check("newyear2027.js: 승부 걸 1달 · 몸 사릴 1달 전면 함수 pickHTML · 1달 선택 pickOne",
      "function pickHTML" in ny_js and "function pickOne" in ny_js, "")
check("newyear2027.js: 초대장 문구 함수 inviteOf · '나는 2027년' · '당신의 2027 키워드는?'",
      "function inviteOf" in ny_js and "'나는 2027년 ['" in ny_js and "'당신의 2027 키워드는?'" in ny_js, "")
check("newyear2027.js: 초대장·절단선 주소 상수 NY_SITE_URL · NY_DONATE_URL · NY_LITTLY_URL",
      "NY_SITE_URL" in ny_js and "NY_DONATE_URL" in ny_js and "NY_LITTLY_URL" in ny_js, "")
check("newyear2027.js: 전면 1달 카드 id nyPick · 함정 id nyTrap · 공유 id nyShare · 절단선 id nyCut",
      'id="nyPick"' in ny_js and 'id="nyTrap"' in ny_js and 'id="nyShare"' in ny_js and 'id="nyCut"' in ny_js, "")
check("newyear2027.js: 접힘 details id nyMore 안에 2달 전체·귀인일·4대 체크",
      'id=\"nyMore\"' in ny_js and "movesHTML(model)" in ny_js and "guiinHTML(model)" in ny_js and "checksHTML(model)" in ny_js, "")
check("newyear2027.js: 초대장 저장 버튼 id nyInviteSave · 가족 버튼 id nyFamily · 심층 id nyDeep",
      'id=\"nyInviteSave\"' in ny_js and 'id=\"nyFamily\"' in ny_js and 'id=\"nyDeep\"' in ny_js, "")
check("newyear2027.js: 복채 버튼 id nySupport · PDF 버튼 id nyPdf",
      'id=\"nySupport\"' in ny_js and 'id=\"nyPdf\"' in ny_js, "")
check("newyear2027.js: 오프라인 QR 생성기(QRCode.encode · window.NY2027.qr)",
      "var QRCode = (function ()" in ny_js and "qr: function (text)" in ny_js and "function encode(text)" in ny_js, "")
check("newyear2027.js: QR 생성에 외부 CDN·외부 주소 없음",
      not re.search(r"qrserver|chart\.googleapis|api\.qrserver|cdn\.jsdelivr|unpkg\.com|cdnjs", ny_js, re.I), "")
check("newyear2027.js: QR은 byte 모드(0100) · 오류정정 M(0x5412 포맷) · 버전 1~10",
      "push(4, 4);" in ny_js and "0x5412" in ny_js and "for (var v = 1; v <= 10; v++)" in ny_js, "")

# 기존 상수와 일치하는지 — 지어낸 주소가 아니다
donate_href_existing = re.search(r'id="donateBtn"\s+href="([^"]+)"', idx_html)
check("index.html: 기존 후원하기(#donateBtn) 주소 확인", bool(donate_href_existing), "")
existing_donate = donate_href_existing.group(1) if donate_href_existing else ""
check("newyear2027.js: NY_DONATE_URL = 기존 #donateBtn 주소 그대로",
      f"https://litt.ly/sadtree/sale/DwG7WiV" == existing_donate and "NY_DONATE_URL = 'https://litt.ly/sadtree/sale/DwG7WiV'" in ny_js,
      existing_donate)
check("saju.html: 기존 리틀리 주소 https://litt.ly/sadtree 확인", 'href="https://litt.ly/sadtree"' in saju_html, "")
check("newyear2027.js: NY_LITTLY_URL = 기존 리틀리 주소 https://litt.ly/sadtree 그대로",
      "NY_LITTLY_URL = 'https://litt.ly/sadtree'" in ny_js, "")
check("newyear2027.js: NY_SITE_URL = 기존 SITE_URL https://sadtreesaju.vercel.app 그대로",
      "NY_SITE_URL = 'https://sadtreesaju.vercel.app'" in ny_js and 'var SITE_URL = "https://sadtreesaju.vercel.app";' in idx_html, "")

for needle in [
    "function nyTrack", "sadtree_ny2027_metrics", "sadtree:metric", "window.dataLayer",
    "\"result_view\"", "\"share_save\"", "\"family_recheck\"", "\"support_click\"",
    "function makeNyInviteImage", "function nySaveInviteImage", "function nyRenderGuest",
    "function nyOpenGuestForm", "function nyExitGuest", "nyGuestActive",
    "var W = 1080, H = 1620;",
    "https://sadtreesaju.vercel.app",
    "지금 화면에서는 이미지를 만들지 못했어요",
]:
    check(f"index.html: 「{needle[:34]}」 있음", needle in idx_html, "")
check("index.html: nyTrack 네 이벤트가 각각 불림 (result_view 2 · share_save 1 · family_recheck 1 · support_click 2)",
      idx_html.count('nyTrack("result_view")') >= 2 and idx_html.count('nyTrack("share_save")') == 1
      and idx_html.count('nyTrack("family_recheck")') == 1 and idx_html.count('nyTrack("support_click")') == 2, "")
check("index.html: metrics는 localStorage 카운터 — 외부 전송(fetch/XHR/sendBeacon) 없음",
      "NY_METRICS_KEY" in idx_html and "localStorage.setItem(NY_METRICS_KEY" in idx_html
      and "sendBeacon" not in idx_html.split("NY_METRICS_KEY")[1].split("window.nyTrack = nyTrack")[0], "")
check("index.html: 가족 입력 안내 #nyFormMode · 취소 #nyGuestCancel · 가족 결과 바 #nyGuestBar",
      'id="nyFormMode"' in idx_html and 'id="nyGuestCancel"' in idx_html and 'id="nyGuestBar"' in idx_html, "")
check("index.html: 저장 실패 catch 안전 안내 2곳 이상", idx_html.count("지금 화면에서는 이미지를 만들지 못했어요") >= 2, "")
check("index.html: QR 실패 시 우아한 안내 문구('QR을 만들지 못했어요')",
      "QR을 만들지 못했어요" in idx_html and "아래 주소를 직접 입력해 주세요" in idx_html, "")
check("index.html: 가족 조회는 saveBirth 를 부르지 않고 nyRenderGuest 로 그린다",
      "nyRenderGuest(p, gm)" in idx_html and "nyGuestBirth" in idx_html, "")

# ---------------------------------------------------------------------------
# 3. 브라우저 UI (390×844)
# ---------------------------------------------------------------------------
try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover
    print("playwright 가 필요합니다:  pip install playwright")
    sys.exit(1)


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

    def do_POST(self):  # noqa: N802
        self.send_error(404)

    def log_message(self, *args):
        pass


SITE = "https://sadtreesaju.vercel.app"


def _decode_png(data: bytes):
    """PIL이 있으면 크기를, 있으면 cv2로 QR을 읽는다. (선택적)"""
    w = h = 0
    qr_val = None
    try:
        from PIL import Image
        im = Image.open(io.BytesIO(data))
        w, h = im.size
    except Exception:
        pass
    try:
        import cv2
        import numpy as np
        arr = np.frombuffer(data, np.uint8)
        img = cv2.imdecode(arr, cv2.IMREAD_GRAYSCALE)
        det = cv2.QRCodeDetector()
        val, pts, _ = det.detectAndDecode(img)
        qr_val = val if pts is not None else None
    except Exception:
        pass
    return w, h, qr_val


def _run_ui(shots: str) -> None:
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

    console_errors: list = []
    page_errors: list = []
    external_requests: list = []

    def check_b(name, ok, detail=""):
        check(name, ok, detail)
        print(f"  {'✓' if ok else '✗'} {name}" + ("" if ok else f" — {detail}"))

    def clip_of(page, sel_start, sel_end, pad=12):
        return page.evaluate("""([s, e, pad]) => {
            const a = document.querySelector(s), b = document.querySelector(e);
            if (!a || !b) return null;
            const ra = a.getBoundingClientRect(), rb = b.getBoundingClientRect();
            const sy = window.pageYOffset || document.documentElement.scrollTop;
            const left = Math.min(ra.left, rb.left), right = Math.max(ra.right, rb.right);
            const top = Math.min(ra.top, rb.top), bottom = Math.max(ra.bottom, rb.bottom);
            return { x: Math.max(0, left - pad), y: Math.max(0, sy + top - pad),
                     width: Math.min(390, right - left + pad * 2), height: bottom - top + pad * 2 };
        }""", [sel_start, sel_end, pad])

    with sync_playwright() as pw:
        launch_kw = {"args": ["--no-sandbox", "--disable-gpu", "--hide-scrollbars"]}
        if chrome:
            launch_kw["executable_path"] = chrome
        browser = pw.chromium.launch(**launch_kw)
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, locale="ko-KR")
        ctx.add_init_script("""(() => {
            try {
                localStorage.setItem('tarot_birth_profile', JSON.stringify({y:1967,m:3,d:8,h:-1,cal:'solar',g:'male'}));
                localStorage.setItem('saju_profile_v1', JSON.stringify({v:1,y:1967,m:3,d:8,hh:null,mm:null,g:'male',cal:'solar',leap:false,jasi:'josi',name:'성민'}));
                window.__nyMetricsEvents = [];
                window.addEventListener('sadtree:metric', (e) => { try { window.__nyMetricsEvents.push(e.detail); } catch (err) {} });
            } catch (e) {}
        })();""")
        page = ctx.new_page()
        page.on("console", lambda m: console_errors.append(m.text[:300]) if m.type == "error" else None)
        page.on("pageerror", lambda e: page_errors.append(str(e)[:300]))
        page.on("request", lambda r: external_requests.append(r.url) if not r.url.startswith(base) and not r.url.startswith("data:") and not r.url.startswith("blob:") else None)

        def close_popups(pg):
            pass

        page.goto(base + "/index.html?mode=2027", wait_until="load")
        page.wait_for_timeout(700)
        page.wait_for_selector("#nyInviteSave", timeout=8000)
        page.wait_for_timeout(300)

        # --- 1) 무료 전면 다이어트: 성적표 + 1달/1달 + 함정 1개만 보인다 ---
        front = page.evaluate("""() => {
            const out = document.getElementById('nyOut');
            const fold = document.getElementById('nyMore');
            const cv = (e) => !!(e && (e.checkVisibility ? e.checkVisibility() : (e.offsetParent !== null && e.getBoundingClientRect().height > 0)));
            const rep = document.getElementById('nyReport'), pick = document.getElementById('nyPick'), trap = document.getElementById('nyTrap');
            const share = document.getElementById('nyShare'), cut = document.getElementById('nyCut');
            const winCards = [...document.querySelectorAll('#nyPick .ny-move--win')];
            const restCards = [...document.querySelectorAll('#nyPick .ny-move--rest')];
            const winM = winCards[0] ? winCards[0].querySelector('.ny-mo__m') : null;
            const restM = restCards[0] ? restCards[0].querySelector('.ny-mo__m') : null;
            const raw = NewYear2027Raw({y:1967, m:3, d:8, h:-1, cal:'solar', g:'male'});
            const m = NY2027.build(raw);
            const by = {}; m.months.forEach(r => { by[r.month] = r; });
            const fmt = (r) => r && r.period ? (r.period.from.month + '월 ' + r.period.from.day + '일~' + r.period.to.month + '월 ' + r.period.to.day + '일') : '';
            const maxRow = m.months.slice().sort((a,b) => b.fit - a.fit || a.month - b.month)[0];
            const minRow = m.months.slice().sort((a,b) => a.fit - b.fit || a.month - b.month)[0];
            const foldIds = ['nyMoves', 'nyGuiin', 'nyChecks'];
            const inFold = {};
            foldIds.forEach(id => {
                const e = document.getElementById(id);
                inFold[id] = e ? { inFold: !!fold.contains(e), visible: cv(e) } : null;
            });
            const months = fold ? fold.querySelectorAll('.ny-m').length : 0;
            return {
                reportVisible: cv(rep), pickVisible: cv(pick), trapVisible: cv(trap), shareVisible: cv(share), cutVisible: cv(cut),
                foldOpen: !!(fold && fold.open),
                foldSummary: fold ? fold.querySelector('summary').textContent.trim() : '',
                inFold: inFold, months: months, monthsVisible: fold ? cv(fold.querySelector('.ny-m')) : false,
                winCount: winCards.length, restCount: restCards.length,
                winHead: winCards[0] ? winCards[0].querySelector('.ny-move__h').textContent.replace(/\\s+/g, ' ').trim() : '',
                restHead: restCards[0] ? restCards[0].querySelector('.ny-move__h').textContent.replace(/\\s+/g, ' ').trim() : '',
                winMonth: winM ? winM.textContent.trim() : '', restMonth: restM ? restM.textContent.trim() : '',
                winRange: winCards[0] && winCards[0].querySelector('.ny-mo__range') ? winCards[0].querySelector('.ny-mo__range').textContent.trim() : '',
                restRange: restCards[0] && restCards[0].querySelector('.ny-mo__range') ? restCards[0].querySelector('.ny-mo__range').textContent.trim() : '',
                expectWinMonth: maxRow.month + '월', expectRestMonth: minRow.month + '월',
                expectWinRange: fmt(maxRow), expectRestRange: fmt(minRow),
                trapText: trap ? trap.innerText.replace(/\\s+/g, ' ').trim() : '',
                expectTrap: m.trapTip.trap,
                trapAction: m.trapTip.trapAction,
                reportKw: [...rep.querySelectorAll('.ny-report__kw .ny-kw')].map(e => e.textContent.trim()),
                sigs: [...rep.querySelectorAll('.ny-sig')].map(e => ({domain: e.dataset.domain, signal: e.dataset.signal, ico: (e.querySelector('.ny-sig__ico')||{}).textContent || ''})),
                fitTitle: (rep.querySelector('.ny-fit__t')||{}).textContent || '',
                frontTextBeforeShare: (() => {
                    const r = rep.getBoundingClientRect();
                    const cs = window.getComputedStyle(share);
                    const sp = share.getBoundingClientRect();
                    const between = [];
                    const all = [...out.querySelectorAll('section, .ny-share')];
                    for (const el of all) {
                        const rect = el.getBoundingClientRect();
                        if (rect.top > r.top && rect.bottom < sp.top + 2) between.push(el.id || el.className);
                    }
                    return between;
                })(),
                sw: Math.max(document.documentElement.scrollWidth, document.body.scrollWidth),
            };
        }""")
        check_b("무료 전면: 성적표 · 승부 걸 1달/몸 사릴 1달 · 피할 함정 · 초대장 · 절단선이 보임",
                front["reportVisible"] and front["pickVisible"] and front["trapVisible"]
                and front["shareVisible"] and front["cutVisible"] and front["sw"] <= 390, str(front)[:200])
        check_b("성적표: 키워드 + 재물·건강·가족·일(문서) 신호등 4칸 + 정미년 궁합 한 줄",
                len(front["reportKw"]) == 2 and [s["domain"] for s in front["sigs"]] == ["money", "health", "family", "work"]
                and all(s["ico"].strip() in ("🟢", "🟡", "🔴") for s in front["sigs"])
                and front["fitTitle"] == "내 사주 × 2027 정미년(丁未) 궁합", str(front["sigs"]))
        check_b("전면에 승부 걸 1달(최고) 1개 · 몸 사릴 1달(최저) 1개만 (2개씩 아님)",
                front["winCount"] == 1 and front["restCount"] == 1
                and "승부 걸 1달" in front["winHead"] and "몸 사릴 1달" in front["restHead"], str((front["winCount"], front["restCount"], front["winHead"], front["restHead"])))
        check_b("승부 걸 1달 = 월운 fit 최고 달(11월) · 날짜 범위 = 만세력 월운 기간 — 날조 0",
                front["winMonth"] == front["expectWinMonth"] == "11월" and front["winRange"] == front["expectWinRange"]
                and re.fullmatch(r"\d{1,2}월 \d{1,2}일~\d{1,2}월 \d{1,2}일", front["winRange"] or ""), str((front["winMonth"], front["winRange"], front["expectWinRange"])))
        check_b("몸 사릴 1달 = 월운 fit 최저 달(1월) · 날짜 범위 = 만세력 월운 기간 — 날조 0",
                front["restMonth"] == front["expectRestMonth"] == "1월" and front["restRange"] == front["expectRestRange"]
                and re.fullmatch(r"\d{1,2}월 \d{1,2}일~\d{1,2}월 \d{1,2}일", front["restRange"] or ""), str((front["restMonth"], front["restRange"], front["expectRestRange"])))
        check_b("전면 피할 함정 1개 = 계산된 trapTip 그대로",
                "2027 피할 함정 1개" in front["trapText"] and front["expectTrap"] in front["trapText"] and front["trapAction"] in front["trapText"], front["trapText"][:120])
        check_b("전면에서 성적표와 초대장 사이에는 1달/1달·함정만 (귀인일·4대 체크·2달 전체 없음)",
                all("nyMoves" not in x and "nyGuiin" not in x and "nyChecks" not in x for x in front["frontTextBeforeShare"])
                and len(front["frontTextBeforeShare"]) == 2
                and "nyPick" in front["frontTextBeforeShare"] and "nyTrap" in front["frontTextBeforeShare"], str(front["frontTextBeforeShare"]))
        # v95 — 성님이 "읽을 거리가 없어 보인다"고 하셔서 접힘(#nyMore)을 기본 펼침으로 바꿈(12달 표·2달 전체·귀인일·4대 체크가 바로 보임).
        #      (v95 이전에는 접힘이 닫힌 채였다 — 이 검사문만 v95 의도로 바꿨다.)
        check_b("v95 기본 펼침(#nyMore open): 12달 전체 표·2달 전체·귀인일·4대 체크가 스크롤로 바로 보임",
                front["foldOpen"] is True and front["months"] == 12 and front["monthsVisible"] is True
                and front["inFold"]["nyMoves"]["inFold"] and front["inFold"]["nyMoves"]["visible"]
                and front["inFold"]["nyGuiin"]["inFold"] and front["inFold"]["nyGuiin"]["visible"]
                and front["inFold"]["nyChecks"]["inFold"] and front["inFold"]["nyChecks"]["visible"],
                str((front["foldOpen"], front["months"], front["inFold"])))
        check_b("접힘 안내에 12달 표 · 귀인일 · 4대 체크 · 개운 팁 포함", "12달" in front["foldSummary"] and "귀인일" in front["foldSummary"]
                and "5060 현실 4대 체크" in front["foldSummary"] and "개운 팁" in front["foldSummary"], front["foldSummary"])

        # --- 2) 공유·연쇄 유입 장치 + 절단선 ---
        share = page.evaluate("""() => {
            const inv = document.getElementById('nyInviteSave'), fam = document.getElementById('nyFamily');
            const cut = document.getElementById('nyCut');
            const sup = document.getElementById('nySupport'), pdf = document.getElementById('nyPdf'), deep = document.getElementById('nyDeep');
            const cv = (e) => !!(e && (e.checkVisibility ? e.checkVisibility() : (e.offsetParent !== null && e.getBoundingClientRect().height > 0)));
            const donate = document.getElementById('donateBtn');
            const before = (a, b) => !!(a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING);
            return {
                invText: inv ? inv.textContent.trim() : '', invVisible: cv(inv),
                famText: fam ? fam.textContent.trim() : '', famVisible: cv(fam),
                cutText: cut ? cut.innerText.replace(/\\s+/g, ' ').trim() : '',
                cutVisible: cv(cut),
                supText: sup ? sup.textContent.trim() : '', supHref: sup ? sup.getAttribute('href') : '',
                pdfText: pdf ? pdf.textContent.trim() : '', pdfHref: pdf ? pdf.getAttribute('href') : '',
                supTarget: sup ? sup.getAttribute('target') : '', pdfTarget: pdf ? pdf.getAttribute('target') : '',
                donateHrefAttr: donate ? donate.getAttribute('href') : '',
                deepText: deep ? deep.textContent.trim() : '', deepVisible: cv(deep),
                orderOk: !!(fam && sup && pdf && deep && before(fam, cut) && cut.contains(sup) && cut.contains(pdf) && cut.contains(deep)),
                urls: NY2027.urls,
                sw: Math.max(document.documentElement.scrollWidth, document.body.scrollWidth),
                cutRect: cut ? (() => { const r = cut.getBoundingClientRect(); return {right: Math.round(r.right), left: Math.round(r.left)}; })() : null,
            };
        }""")
        check_b("「📸 초대장형 2027 한 장 카드 저장」 버튼 보임", share["invVisible"] and share["invText"] == "📸 초대장형 2027 한 장 카드 저장", share["invText"])
        check_b("「👨‍👩‍👧 배우자·자식 2027년 바로 보기」 버튼 보임", share["famVisible"] and share["famText"] == "👨‍👩‍👧 배우자·자식 2027년 바로 보기", share["famText"])
        check_b("절단선 안내 문구 「12개월 전체 날짜 체크리스트 · 귀인일 · 피할 날짜」 보임",
                share["cutVisible"] and "12개월 전체 날짜 체크리스트 · 귀인일 · 피할 날짜" in share["cutText"], share["cutText"][:120])
        check_b("절단선 보조 버튼 2개 — 복채 1,000원 보내기 / 2027 상세 체크리스트 PDF 보기",
                share["supText"] == "복채 1,000원 보내기" and share["pdfText"] == "2027 상세 체크리스트 PDF 보기", str((share["supText"], share["pdfText"])))
        check_b("복채 링크 = 기존 후원하기(#donateBtn · 복채 1,000원 단독 상품) 주소 그대로",
                share["supHref"] == share["donateHrefAttr"] == "https://litt.ly/sadtree/sale/DwG7WiV" and share["urls"]["donate"] == share["supHref"], str((share["supHref"], share["donateHrefAttr"])))
        check_b("PDF 링크 = 기존 리틀리 주소 https://litt.ly/sadtree 그대로",
                share["pdfHref"] == "https://litt.ly/sadtree" and share["urls"]["littly"] == share["pdfHref"], share["pdfHref"])
        check_b("보조 링크 새 창(target=_blank · noopener)", share["supTarget"] == "_blank" and share["pdfTarget"] == "_blank", str((share["supTarget"], share["pdfTarget"])))
        check_b("「🔮 타로로 2027년 심층 풀이 보기」 절단선에 자연스럽게 배치", share["deepVisible"] and share["deepText"] == "🔮 타로로 2027년 심층 풀이 보기" and share["orderOk"], share["deepText"])
        check_b("절단선은 초대장/가족 버튼 아래에 배치 · 390px 가로 넘침 0",
                share["orderOk"] and share["sw"] <= 390 and share["cutRect"]["right"] <= 390, str((share["sw"], share["cutRect"])))

        # --- 3) 초대장 PNG 실제 생성 + 그려진 문구/주소/QR 검증 ---
        # canvas fillText 를 기록해 이미지에 무엇이 그려졌는지 본다
        page.evaluate("""() => {
            window.__nyFillTexts = [];
            const orig = CanvasRenderingContext2D.prototype.fillText;
            CanvasRenderingContext2D.prototype.fillText = function(text, x, y) {
                try { window.__nyFillTexts.push(String(text)); } catch (e) {}
                return orig.apply(this, arguments);
            };
            window.__nyFillRects = 0;
            const origRect = CanvasRenderingContext2D.prototype.fillRect;
            CanvasRenderingContext2D.prototype.fillRect = function(x, y, w, h) {
                try { window.__nyFillRects++; } catch (e) {}
                return origRect.apply(this, arguments);
            };
        }""")
        page.locator("#nyInviteSave").scroll_into_view_if_needed()
        page.locator("#nyInviteSave").click()
        page.wait_for_function("() => { const m = document.getElementById('nyInviteMsg'); return m && !m.hidden && (m.querySelector('img') || m.querySelector('.am-warn')); }", timeout=8000)
        page.wait_for_timeout(300)
        invite = page.evaluate("""async () => {
            const msg = document.getElementById('nyInviteMsg');
            const img = msg.querySelector('img');
            const a = msg.querySelector('a.vmsg__link');
            const raw = NewYear2027Raw({y:1967, m:3, d:8, h:-1, cal:'solar', g:'male'});
            const m = NY2027.build(raw);
            let b64 = '';
            if (img) {
                if (img.src.startsWith('data:')) b64 = img.src.split(',')[1];
                else {
                    const r = await fetch(img.src); const blob = await r.blob();
                    const buf = await blob.arrayBuffer(); const u8 = new Uint8Array(buf);
                    let bin = ''; for (let i = 0; i < u8.length; i++) bin += String.fromCharCode(u8[i]);
                    b64 = btoa(bin);
                }
            }
            return {
                hasImg: !!img, nw: img ? img.naturalWidth : 0, nh: img ? img.naturalHeight : 0, complete: img ? img.complete : false,
                hasLink: !!a, download: a ? a.getAttribute('download') : '',
                text: msg.innerText.slice(0, 140),
                b64: b64,
                fillTexts: window.__nyFillTexts.slice(),
                fillRects: window.__nyFillRects,
                invite: m.invite, reportKw: m.report.keywords, sigs: m.report.items.map(i => ({k: i.key, s: i.signal, sc: i.score})),
                qr: (() => { const q = NY2027.qr('https://sadtreesaju.vercel.app'); return q ? {version: q.version, size: q.size, mask: q.mask, dark: q.modules.flat().filter(Boolean).length} : null; })(),
                sw: Math.max(document.documentElement.scrollWidth, document.body.scrollWidth),
                right: Math.round(msg.getBoundingClientRect().right),
            };
        }""")
        check_b("「📸 초대장형 2027 한 장 카드 저장」 → 1080×1620 PNG 생성", invite["hasImg"] and invite["nw"] == 1080 and invite["nh"] == 1620 and invite["complete"] and invite["hasLink"], str({k: invite[k] for k in ("hasImg", "nw", "nh", "complete", "hasLink")}))
        check_b("저장 안내 문구 + 다운로드 링크(.png) · 390px 넘침 0",
                "초대장 카드를 저장했어요" in invite["text"] and invite["download"].endswith(".png") and invite["sw"] <= 390 and invite["right"] <= 390, str((invite["text"][:60], invite["download"], invite["sw"], invite["right"])))
        check_b("초대장 문구 = 계산값 그대로 「나는 2027년 [책임이 실리는 해 · 건강 조심] 나왔어요!」",
                invite["invite"]["tag"] == "책임이 실리는 해 · 건강 조심"
                and invite["invite"]["line1"] == "나는 2027년 [책임이 실리는 해 · 건강 조심] 나왔어요!"
                and invite["invite"]["line2"] == "당신의 2027 키워드는?", str(invite["invite"]))
        check_b("초대장 문구가 이미지에 실제로 그려짐(나는 2027년 / [태그] / 나왔어요! / 당신의 2027 키워드는?)",
                "나는 2027년" in invite["fillTexts"]
                and "[책임이 실리는 해 · 건강 조심]" in invite["fillTexts"]
                and "나왔어요!" in invite["fillTexts"]
                and "당신의 2027 키워드는?" in invite["fillTexts"], str(invite["fillTexts"][:12]))
        check_b("초대장에 4대 신호등 미니 요약(재물·건강·가족·일(문서) + 좋음/무난/조심) 그려짐",
                all(any(k == t for t in invite["fillTexts"]) for k in ["재물", "건강", "가족", "일(문서)"])
                and all(any(t == s for t in invite["fillTexts"]) for s in ["좋음", "무난", "조심"])
                and [s["k"] for s in invite["sigs"]] == ["재물", "건강", "가족", "일(문서)"], str(invite["fillTexts"][:20]))
        check_b("초대장에 주소 https://sadtreesaju.vercel.app 크게 그려짐",
                "https://sadtreesaju.vercel.app" in invite["fillTexts"] and invite["invite"]["url"] == SITE, str([t for t in invite["fillTexts"] if "sadtree" in t]))
        check_b("오프라인 QR 생성 — 29×29(버전 3) 모듈 · 외부 CDN 요청 없음",
                invite["qr"] and invite["qr"]["version"] == 3 and invite["qr"]["size"] == 29 and invite["qr"]["dark"] > 200
                and not any(re.search(r"qr|chart\.googleapis|zxing|segno", u, re.I) for u in external_requests), str((invite["qr"], [u for u in external_requests if "qr" in u.lower()][:3])))
        check_b("초대장 QR이 실제로 스캔됨 — 읽은 값 = https://sadtreesaju.vercel.app",
                bool(invite["b64"]) and _decode_png(base64.b64decode(invite["b64"]))[2] == SITE, "QR decode 실패")
        if shots and invite["b64"]:
            card_path = os.path.join(shots, "v74_newyear_invite_card.png")
            with open(card_path, "wb") as f:
                f.write(base64.b64decode(invite["b64"]))
            w, h, qv = _decode_png(base64.b64decode(invite["b64"]))
            check_b(f"초대장 PNG 파일 저장: {card_path} (1080×1620 · QR={qv})", w == 1080 and h == 1620 and qv == SITE, f"{w}x{h} qr={qv}")

        # QR 생성 실패 시 우아한 처리 — QR이 null 을 돌려주는 상황
        page.evaluate("""() => {
            window.__origNYQR = NY2027.qr;
            NY2027.qr = function(){ return null; };
            window.__nyFillTexts = [];
        }""")
        page.locator("#nyInviteSave").click()
        page.wait_for_function("() => { const m = document.getElementById('nyInviteMsg'); return m && m.querySelector('img'); }", timeout=8000)
        page.wait_for_timeout(250)
        qfail = page.evaluate("""() => {
            const img = document.querySelector('#nyInviteMsg img');
            return { nw: img ? img.naturalWidth : 0, nh: img ? img.naturalHeight : 0,
                     fillTexts: window.__nyFillTexts.slice(),
                     warn: !!document.querySelector('#nyInviteMsg .am-warn') };
        }""")
        check_b("QR 생성 실패 시에도 멈추지 않고 1080×1620 카드 + 'QR을 만들지 못했어요' 안내",
                qfail["nw"] == 1080 and qfail["nh"] == 1620 and not qfail["warn"]
                and any("QR을 만들지 못했어요" in t for t in qfail["fillTexts"]), str(qfail)[:200])
        page.evaluate("() => { NY2027.qr = window.__origNYQR; }")

        # 실패 안전 안내 — toDataURL/toBlob 이 막힌 상황
        page.evaluate("""() => {
            window.__origToDataURL = HTMLCanvasElement.prototype.toDataURL;
            window.__origToBlob = HTMLCanvasElement.prototype.toBlob;
            HTMLCanvasElement.prototype.toDataURL = function(){ throw new Error('blocked'); };
            HTMLCanvasElement.prototype.toBlob = null;
        }""")
        page.locator("#nyInviteSave").click()
        page.wait_for_function("() => { const m = document.getElementById('nyInviteMsg'); return m && !!m.querySelector('.am-warn'); }", timeout=8000)
        fail_msg = page.locator("#nyInviteMsg").inner_text()
        check_b("저장 실패 시 안전 안내(멈추지 않고 안내 문구)", "이미지를 만들지 못했어요" in fail_msg and "다시 시도" in fail_msg, fail_msg[:120])
        page.evaluate("""() => {
            HTMLCanvasElement.prototype.toDataURL = window.__origToDataURL;
            HTMLCanvasElement.prototype.toBlob = window.__origToBlob;
        }""")

        # --- 4) 배우자·자식 2027년 바로 보기 ---
        page.evaluate("""() => {
            try { localStorage.removeItem('sadtree_ny2027_metrics'); } catch (e) {}
        }""")
        before_family = page.evaluate("""() => ({ birth: localStorage.getItem('tarot_birth_profile'), saju: localStorage.getItem('saju_profile_v1') })""")
        page.locator("#nyFamily").scroll_into_view_if_needed()
        page.locator("#nyFamily").click()
        page.wait_for_timeout(300)
        fam_form = page.evaluate("""() => {
            const f = document.getElementById('nyForm'), mode = document.getElementById('nyFormMode'), go = document.getElementById('nyGo'), cancel = document.getElementById('nyGuestCancel');
            return {
                formHidden: f.hidden, modeHidden: mode.hidden, modeText: mode.textContent.trim(),
                goText: go.textContent.trim(), cancelHidden: cancel.hidden,
                year: document.getElementById('nyYear').value, month: document.getElementById('nyMonth').value, day: document.getElementById('nyDay').value,
                savedHidden: document.getElementById('nySaved').hidden, editHidden: document.getElementById('nyEdit').hidden,
                sw: Math.max(document.documentElement.scrollWidth, document.body.scrollWidth),
            };
        }""")
        check_b("「배우자·자식 바로 보기」 → 새 사주 입력 폼(#nyForm)이 열림 · 빈 칸으로 시작",
                (not fam_form["formHidden"]) and (not fam_form["modeHidden"]) and fam_form["goText"] == "가족 2027년 보기"
                and (not fam_form["cancelHidden"]) and fam_form["year"] == "" and fam_form["month"] == "" and fam_form["day"] == ""
                and fam_form["savedHidden"] and fam_form["sw"] <= 390, str(fam_form))
        check_b("가족 입력 안내 — '넣은 생년월일시는 저장하지 않아요. 내 생년월일은 그대로 남아요.'",
                "저장하지 않아요" in fam_form["modeText"] and "그대로 남아요" in fam_form["modeText"], fam_form["modeText"])
        page.select_option("#nyYear", "1980")
        page.select_option("#nyMonth", "7")
        page.select_option("#nyDay", "20")
        page.select_option("#nyHour", "5")
        page.select_option("#nyGender", "female")
        page.locator("#nyGo").scroll_into_view_if_needed()
        page.locator("#nyGo").click()
        page.wait_for_timeout(500)
        guest = page.evaluate("""() => {
            const out = document.getElementById('nyOut');
            const bar = document.getElementById('nyGuestBar');
            const raw = NewYear2027Raw({y:1980, m:7, d:20, h:5, cal:'solar', g:'female'});
            const gm = NY2027.build(raw);
            return {
                formHidden: document.getElementById('nyForm').hidden,
                hasBar: !!bar, barText: bar ? bar.innerText.replace(/\\s+/g, ' ').trim() : '',
                kws: [...out.querySelectorAll('#nyReport .ny-report__kw .ny-kw')].map(e => e.textContent.trim()),
                expectKws: gm.report.keywords,
                age: (out.querySelector('.ny-hero__age') || {}).textContent || '',
                expectAge: gm.ageText,
                savedHidden: document.getElementById('nySaved').hidden,
                editHidden: document.getElementById('nyEdit').hidden,
                birth: localStorage.getItem('tarot_birth_profile'),
                saju: localStorage.getItem('saju_profile_v1'),
                hasBack: !!document.getElementById('nyGuestBack'),
                sw: Math.max(document.documentElement.scrollWidth, document.body.scrollWidth),
            };
        }""")
        check_b("가족 1980-07-20 조회 → 같은 칸에 '가족 2027 결과' 바 + 1980 계산값(키워드·나이)",
                guest["hasBar"] and "가족 2027 결과" in guest["barText"] and "1980년 7월 20일" in guest["barText"]
                and guest["kws"] == guest["expectKws"] and guest["kws"] == ["말과 재주가 트이는 해", "살림이 단단해지는 자리"]
                and guest["age"] == guest["expectAge"] and guest["formHidden"] and guest["hasBack"] and guest["sw"] <= 390, str(guest)[:300])
        check_b("가족 조회가 내 생년월일을 덮어쓰지 않음 (tarot_birth_profile · saju_profile_v1 그대로 1967)",
                guest["birth"] == before_family["birth"] and guest["saju"] == before_family["saju"]
                and json.loads(guest["birth"])["y"] == 1967 and "1967" in guest["saju"], str((guest["birth"], before_family["birth"])))
        check_b("가족 조회 중에는 내 저장 안내(#nySaved·#nyEdit) 숨김", guest["savedHidden"] and guest["editHidden"], str((guest["savedHidden"], guest["editHidden"])))
        page.locator("#nyGuestBack").scroll_into_view_if_needed()
        page.locator("#nyGuestBack").click()
        page.wait_for_timeout(350)
        back = page.evaluate("""() => {
            const out = document.getElementById('nyOut');
            return {
                hasBar: !!document.getElementById('nyGuestBar'),
                kws: [...out.querySelectorAll('#nyReport .ny-report__kw .ny-kw')].map(e => e.textContent.trim()),
                savedHidden: document.getElementById('nySaved').hidden,
                savedText: document.getElementById('nySaved').innerText.trim(),
                editHidden: document.getElementById('nyEdit').hidden,
                birth: localStorage.getItem('tarot_birth_profile'),
                sw: Math.max(document.documentElement.scrollWidth, document.body.scrollWidth),
            };
        }""")
        check_b("「← 내 2027 결과로 돌아오기」 → 내 1967 결과(책임이 실리는 해)로 복귀 · 저장 안내 다시 보임",
                (not back["hasBar"]) and back["kws"][0] == "책임이 실리는 해" and (not back["savedHidden"])
                and "1967년 3월 8일" in back["savedText"] and (not back["editHidden"]) and back["sw"] <= 390, str(back)[:220])
        check_b("복귀 후에도 내 생년월일 그대로 (1967)", json.loads(back["birth"])["y"] == 1967, back["birth"])

        # --- 5) 전환 숫자 4개 측정 훅 ---
        page.evaluate("""() => {
            try { localStorage.removeItem('sadtree_ny2027_metrics'); window.__nyMetricsEvents = []; } catch (e) {}
        }""")
        # support/pdf 는 새 창 링크 → 기본 이동을 막고 클릭(nyTrack 은 click 리스너에서 기록)
        page.evaluate("""() => {
            const stop = (e) => e.preventDefault();
            document.getElementById('nySupport').addEventListener('click', stop);
            document.getElementById('nyPdf').addEventListener('click', stop);
        }""")
        page.locator("#nyInviteSave").scroll_into_view_if_needed()
        page.locator("#nyInviteSave").click()
        page.wait_for_timeout(200)
        page.locator("#nyFamily").scroll_into_view_if_needed()
        page.locator("#nyFamily").click()
        page.wait_for_timeout(200)
        page.locator("#nyGuestCancel").scroll_into_view_if_needed()
        page.locator("#nyGuestCancel").click()
        page.wait_for_timeout(300)
        page.evaluate("""() => {
            const stop = (e) => e.preventDefault();
            document.getElementById('nySupport').addEventListener('click', stop);
            document.getElementById('nyPdf').addEventListener('click', stop);
            document.getElementById('nySupport').click();
            document.getElementById('nyPdf').click();
        }""")
        page.wait_for_timeout(200)
        metrics = page.evaluate("""() => {
            let m = null; try { m = JSON.parse(localStorage.getItem('sadtree_ny2027_metrics') || 'null'); } catch (e) {}
            const dl = (window.dataLayer || []).filter(x => x && x.event === 'sadtree_metric').map(x => x.metric);
            const ev = (window.__nyMetricsEvents || []).map(x => x.metric);
            return {m, dl, ev};
        }""")
        m = metrics["m"] or {}
        check_b("metrics localStorage 카운터(sadtree_ny2027_metrics): result_view ≥ 1 · share_save ≥ 1 · family_recheck ≥ 1 · support_click ≥ 2",
                (m.get("result_view", 0) >= 1) and (m.get("share_save", 0) >= 1) and (m.get("family_recheck", 0) >= 1) and (m.get("support_click", 0) >= 2),
                str(m))
        check_b("window.dataLayer 에 네 이벤트 모두 기록",
                all(k in metrics["dl"] for k in ("result_view", "share_save", "family_recheck", "support_click")), str(metrics["dl"]))
        check_b("커스텀 이벤트 sadtree:metric 네 이벤트 모두 발생",
                all(k in metrics["ev"] for k in ("result_view", "share_save", "family_recheck", "support_click")), str(metrics["ev"]))
        check_b("nyTrack 공개 함수 · 이벤트 넷만 사용", page.evaluate("() => typeof window.nyTrack") == "function", "")

        # --- 6) 프로필 3종 계산값 · 값 날조 없음 ---
        multi = page.evaluate("""() => {
            const profs = [
                {y:1967, m:3, d:8, h:-1, cal:'solar', g:'male'},
                {y:1980, m:7, d:20, h:9, cal:'solar', g:'female'},
                {y:1995, m:11, d:2, h:-1, cal:'solar', g:''},
            ];
            const out = [];
            for (const p of profs) {
                const m = NY2027.build(NewYear2027Raw(p));
                const by = {}; m.months.forEach(x => { by[x.month] = x; });
                const fmt = (row) => row.period ? (row.period.from.month + '월 ' + row.period.from.day + '일~' + row.period.to.month + '월 ' + row.period.to.day + '일') : '';
                const maxRow = m.months.slice().sort((a,b) => b.fit - a.fit || a.month - b.month)[0];
                const minRow = m.months.slice().sort((a,b) => a.fit - b.fit || a.month - b.month)[0];
                const html = NY2027.panelHTML(m);
                const afterShare = html.indexOf('id="nyShare"');
                const beforeShare = afterShare >= 0 ? html.slice(0, afterShare) : html;
                const worst = m.report.items.slice().sort((a,b) => a.score - b.score)[0];
                out.push({
                    p: p.y,
                    winOk: m.pick.win.month === maxRow.month && m.pick.win.range === fmt(maxRow) && m.pick.win.range.indexOf('기간') < 0,
                    restOk: m.pick.rest.month === minRow.month && m.pick.rest.range === fmt(minRow) && m.pick.rest.range.indexOf('기간') < 0,
                    winMonth: m.pick.win.month, restMonth: m.pick.rest.month,
                    inviteLine1: m.invite.line1, inviteLine2: m.invite.line2, inviteUrl: m.invite.url,
                    tagOk: m.invite.tag.indexOf(m.report.keywords[0]) === 0
                        && ((worst.signal === 'red' && m.invite.tag.indexOf('조심') >= 0) || (worst.signal === 'yellow' && m.invite.tag.indexOf('무난') >= 0) || (worst.signal === 'green' && m.invite.tag.indexOf('흐름 좋은 해') >= 0)),
                    lineOk: /^나는 2027년 \\[.+\\] 나왔어요!$/.test(m.invite.line1) && m.invite.line2 === '당신의 2027 키워드는?' && m.invite.url === 'https://sadtreesaju.vercel.app',
                    noGigan: html.indexOf('기간 ') < 0 && !/기간\\s*\\d{1,2}월/.test(html),
                    frontOnlyPick: (beforeShare.match(/ny-pickcard/g) || []).length === 2
                        && beforeShare.indexOf('nyMoves') < 0 && beforeShare.indexOf('nyGuiin') < 0 && beforeShare.indexOf('nyChecks') < 0,
                    deepOk: html.indexOf('id="nyDeep"') > afterShare,
                    linksOk: html.indexOf('id="nySupport" href="https://litt.ly/sadtree/sale/DwG7WiV"') >= 0 && html.indexOf('id="nyPdf" href="https://litt.ly/sadtree"') >= 0,
                });
            }
            return out;
        }""")
        for row in multi:
            tag = f"프로필 {row['p']}"
            check_b(f"{tag}: 전면 1달 = fit 최고 달 · fit 최저 달 · 날짜=월운 기간",
                    row["winOk"] and row["restOk"], str(row)[:160])
            check_b(f"{tag}: 초대장 문구 = 키워드 + 가장 무거운 신호등(계산값) · 주소",
                    row["tagOk"] and row["lineOk"], str((row["inviteLine1"], row["inviteLine2"])))
            check_b(f"{tag}: 전면엔 1달 카드 2개만 · 나머지 접힘 · 절단선 링크·심층 버튼 순서 · '기간 ' 0",
                    row["frontOnlyPick"] and row["deepOk"] and row["linksOk"] and row["noGigan"], str(row)[:200])

        # --- 7) 🔮 12장 직접 뽑기 유지 ---
        page.evaluate("window.scrollTo(0, 0)")
        page.locator("#nyDeep").scroll_into_view_if_needed()
        page.locator("#nyDeep").click()
        page.wait_for_selector("#fan .fan-card", timeout=8000)
        page.wait_for_timeout(600)
        draw_state = page.evaluate("""() => {
            const cards = [...document.querySelectorAll('#fan .fan-card')];
            const rows = {};
            cards.forEach(c => { const r = c.getBoundingClientRect(); rows[Math.round(r.y)] = (rows[Math.round(r.y)] || 0) + 1; });
            return {
                viewVisible: !document.getElementById('viewRead').hidden,
                spreadVisible: !document.getElementById('spreadArea').hidden,
                resultHidden: document.getElementById('result').hidden,
                n: cards.length, perRow: Object.values(rows),
                guide: document.getElementById('pickGuide').innerText,
                auto: !!document.getElementById('autoDrawBtn') && document.getElementById('autoDrawBtn').offsetParent !== null,
                sw: Math.max(document.documentElement.scrollWidth, document.body.scrollWidth),
            };
        }""")
        check_b("「🔮 타로로 2027년 심층 풀이 보기」 → 12장 직접 뽑기 유지(4장×3줄 · 결과로 건너뛰지 않음)",
                draw_state["viewVisible"] and draw_state["spreadVisible"] and draw_state["resultHidden"]
                and draw_state["n"] == 12 and draw_state["perRow"] == [4, 4, 4] and "3장" in draw_state["guide"]
                and draw_state["auto"] and draw_state["sw"] <= 390, str(draw_state)[:220])

        # --- 8) 390px 스크린샷 (무료 전면 + 초대장 저장 + 가족 바로 보기 + 절단선) ---
        if shots:
            page.goto(base + "/index.html?mode=2027", wait_until="load")
            page.wait_for_timeout(700)
            page.wait_for_selector("#nyInviteSave", timeout=8000)
            page.wait_for_timeout(300)
            page.evaluate("window.scrollTo(0, 0)")
            front_clip = page.evaluate("""() => {
                const a = document.querySelector('#nyOut .ny-hero'), b = document.querySelector('#nyCut');
                const ra = a.getBoundingClientRect(), rb = b.getBoundingClientRect();
                const sy = window.pageYOffset || document.documentElement.scrollTop;
                return { x: 0, y: sy + ra.top - 12, width: 390, height: (rb.bottom - ra.top) + 24 };
            }""")
            page.screenshot(path=os.path.join(shots, "v74_newyear_front_390.png"), full_page=True, clip=front_clip)
            # 가족 입력 폼이 열린 모습도 한 장 더 (보조)
            page.locator("#nyFamily").scroll_into_view_if_needed()
            page.locator("#nyFamily").click()
            page.wait_for_timeout(300)
            form_clip = page.evaluate("""() => {
                const a = document.querySelector('#nyPanel .ny-panel__title'), b = document.querySelector('#nyForm');
                const ra = a.getBoundingClientRect(), rb = b.getBoundingClientRect();
                const sy = window.pageYOffset || document.documentElement.scrollTop;
                return { x: 0, y: sy + ra.top - 12, width: 390, height: (rb.bottom - ra.top) + 24 };
            }""")
            page.screenshot(path=os.path.join(shots, "v74_newyear_family_form_390.png"), full_page=True, clip=form_clip)
            print(f"  (스크린샷 저장: {shots}/v74_newyear_front_390.png · v74_newyear_family_form_390.png)")

        # --- 9) 오류 0 ---
        check_b("콘솔 오류(console.error) 0건", len(console_errors) == 0, " / ".join(console_errors[:5]))
        check_b("페이지 오류(pageerror) 0건", len(page_errors) == 0, " / ".join(page_errors[:5]))

        browser.close()

    server.shutdown()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", default=os.environ.get("V74_SHOTS", ""), help="스크린샷·초대장 PNG 저장 폴더(선택)")
    args = ap.parse_args()
    if args.shots:
        os.makedirs(args.shots, exist_ok=True)
    _run_ui(args.shots)


if __name__ == "__main__":
    main()

print()
if failures:
    print(f"FAIL — {len(failures)}건 실패 (통과 {passed}건)")
    for f in failures:
        print("  ✗", f)
    sys.exit(1)
print(f"PASS — {passed}건 모두 통과")
