#!/usr/bin/env python3
"""v85 검증 — 공유 카드 한글 글꼴 통일 (들녘의 '녘' fallback 제거).

정적:
  sw.js · index.html · saju.html — v85 버전 표기 · README v85 절
  index.html — Google Fonts 가변 굵기 범위(Hahmlet:wght@400..800 · Noto Sans KR:wght@500..800) · subset text= 없음
               CARD_FONT_SERIF(Hahmlet) · CARD_FONT_SANS(Noto Sans KR, 미로딩 Pretendard 제거)
               cardFontsThen: document.fonts.load(font, text) → document.fonts.check → 그린다
               makeResultImage: 카드에 그릴 글자(serifText · sansText) 수집 · 모든 g.font가 CARD_FONT_* 사용
                                tryFinish(그림 + 글꼴 둘 다) · forceFinish 5.2초 · window.__v85FontAudit
  60갑자 일주 별명 — ILJU_STEM_NICK 10 × ILJU_BRANCH_NICK 12 = 60개 · '녘' 포함 · 중복 0
브라우저(stub API, Chromium):
  화면 DOM — Hahmlet · Gowun Dodum · Noto Sans KR 글자 전부 document.fonts.check 통과
  재현 — 카드 그리기 전에는 DOM만으로 '녘'의 Hahmlet 조각이 안 받아져 check=false (옛 버그 조건)
  공유 카드 — window.__v85FontAudit.ready=true · specs check=true · missing="" · forced 없음
              카드 1080×1620 잘림 0px(레이아웃 회귀 없음) · 일주 별명 "辛未일주 · 저녁 들녘의 보석"
              픽셀 — 카드의 '녘' 글자 마스크가 Hahmlet 렌더와 일치(IoU ≥ 0.85) · fallback 렌더와는 불일치(IoU < 0.70)
              '들' 글자도 Hahmlet 렌더와 일치(대조군)
  새 페이지 — 60갑자 일주 별명 60/60 통과(별명을 하나씩 load → check) · 한글 글자별 mismatch 0
              한글 11,172자 전수 — Hahmlet · Noto Sans KR · Gowun Dodum 모두 check 실패 0

실행:
    python3 test/verify_v85.py [--shots /workspace/downloads/saju-v85-live-20261226]
"""
from __future__ import annotations

import base64
import functools
import http.server
import io
import json
import os
import re
import sys
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent

failures: list[str] = []
passed = 0
calls: list[dict] = []
PIX: dict = {}


def check(name, ok, detail=""):
    global passed
    if ok:
        passed += 1
    else:
        failures.append(f"{name}{' — ' + str(detail) if detail else ''}")
        print(f"  ✗ {name}" + (f" — {detail}" if detail else ""))


idx = (ROOT / "index.html").read_text(encoding="utf-8")
sw = (ROOT / "sw.js").read_text(encoding="utf-8")
saju_html = (ROOT / "saju.html").read_text(encoding="utf-8")
readme = (ROOT / "README.md").read_text(encoding="utf-8")

print("--- 0. 버전 표기 (v85) ---")
check("sw.js CACHE_NAME = 'saju-web-v96.4'", "const CACHE_NAME = 'saju-web-v96.4';" in sw, sw[:120])
check("sw.js 예전 이름(saju-web-v84) 없음", "saju-web-v84" not in sw, "")
check("index.html 푸터에 v96.3 표기", re.search(r"site-foot.*?v96\.4", idx) is not None, "")
check("saju.html 푸터에 v96.3 표기", re.search(r'<footer class="footer">.*?v96\.4', saju_html, re.S) is not None, "")
check("README v85 절 추가", "v85 — 공유 카드 한글 글꼴 통일" in readme and "saju-web-v94" in readme, "")

print("--- A. 정적 — 글꼴 링크 · Canvas 글꼴 통일 · 글꼴 조각 미리 받기 ---")
m_link = re.search(r'<link href="(https://fonts\.googleapis\.com/css2\?[^"]+)" rel="stylesheet">', idx)
link = m_link.group(1) if m_link else ""
check("Google Fonts 링크: Hahmlet 가변 굵기 400..800", "family=Hahmlet:wght@400..800" in link, link)
check("Google Fonts 링크: Noto Sans KR 가변 굵기 500..800 (카드 라벨 500~800 전부 실제 굵기)", "Noto+Sans+KR:wght@500..800" in link, link)
check("Google Fonts 링크: Gowun Dodum 유지 · display=swap", "family=Gowun+Dodum" in link and "display=swap" in link, link)
check("Google Fonts 링크: subset text= 없음(전 음절 조각 그대로)", "&text=" not in link and "subset=" not in link, link)
check("예전 링크(Hahmlet 400;500;600;700;800 · Noto Sans KR 500만) 없음",
      "Hahmlet:wght@400;500;600;700;800" not in idx and "Noto+Sans+KR:wght@500&" not in idx and "Noto+Sans+KR:wght@500%" not in idx, "")

check("CARD_FONT_SERIF = \"Hahmlet\", Georgia, serif",
      'var CARD_FONT_SERIF = "\\"Hahmlet\\", Georgia, serif";' in idx, "")
check("CARD_FONT_SANS = \"Noto Sans KR\", ... (실제로 불러오는 글꼴)",
      'var CARD_FONT_SANS = "\\"Noto Sans KR\\",' in idx and "Pretendard" not in idx[idx.find("var CARD_FONT_SANS"):idx.find("var CARD_FONT_SANS") + 200], "")
check("cardFontsThen 정의: document.fonts.load(font, text) → document.fonts.check(font, text)",
      "function cardFontsThen(serifText, sansText, done){" in idx
      and "document.fonts.load(sp.font, sp.text)" in idx and "document.fonts.check(s.font, s.text)" in idx, "")
check("cardFontsThen: 결과를 window.__v85FontAudit에 남긴다 · 4.5초 안전 타임아웃",
      "window.__v85FontAudit = audit;" in idx and "window.setTimeout(finish, 4500)" in idx, "")
check("cardFontsThen: 확인용 font 스펙은 가변 굵기 글꼴(Hahmlet · Noto Sans KR)",
      'font: "800 40px \\"Hahmlet\\""' in idx and 'font: "700 24px \\"Noto Sans KR\\""' in idx, "")

a = idx.index("  function makeResultImage(reading, scope, cb){")
b = idx.index("  function saveResultImage(reading, scope){")
mri = idx[a:b]
check("makeResultImage: 미로딩 'Pretendard' 글꼴 이름 제거됨", "Pretendard" not in mri, "")
fonts_in_mri = re.findall(r"g\.font = ([^;]+);", mri)
bad_fonts = [f for f in fonts_in_mri if "CARD_FONT_SERIF" not in f and "CARD_FONT_SANS" not in f]
# v93 보완 — 근거 보조 줄('근거 · …') 글꼴 지정 3곳이 늘어 19 → 22곳. 전부 CARD_FONT_SERIF / CARD_FONT_SANS 만 사용.
check("makeResultImage: 모든 g.font가 CARD_FONT_SERIF / CARD_FONT_SANS만 사용(22곳 — v93 보완 근거 보조 줄 3곳 포함)",
      len(fonts_in_mri) == 22 and not bad_fonts, (len(fonts_in_mri), bad_fonts[:3]))
check("makeResultImage: 글꼴별로 그릴 글자 모음(serifText · sansText) — 일주 별명·한 줄 직언·질문·날짜·달·카드 이름",
      'var serifText = ["마음을 읽는 사주타로"' in mri and 'var sansText = ["S A J U  ·  T A R O T", dateLine' in mri
      and "iljuLabel, conclusion" in mri and "cards[i].c.ko" in mri and "cards[i].c.numeral" in mri, "")
check("makeResultImage: 그리기 전에 cardFontsThen(serifText, sansText, ...) 호출",
      "cardFontsThen(serifText, sansText, function(){ fontsReady = true; tryFinish(); });" in mri, "")
check("makeResultImage: 그림 + 글꼴 둘 다 와야 그린다(tryFinish) · 5.2초 강제 종료(forceFinish, forced 기록)",
      "function tryFinish(){ if(finished || !fontsReady || loaded < cards.length) return; finish(); }" in mri
      and "function forceFinish(){" in mri and "window.setTimeout(forceFinish, 5200);" in mri
      and "window.__v85FontAudit.forced = true" in mri, "")
check("makeResultImage: v84 검증 기록(__v84ShareCard) 유지 · v85 일주 별명 배치 기록(__v85ShareCard) 추가",
      "window.__v84ShareCard = {" in mri and "window.__v85ShareCard = { ilju:" in mri, "")

# 60갑자 일주 별명
m_stem = re.search(r'var ILJU_STEM_NICK = \[(.*?)\];', idx)
m_branch = re.search(r'var ILJU_BRANCH_NICK = \[(.*?)\];', idx)
STEM = re.findall(r'"([^"]*)"', m_stem.group(1)) if m_stem else []
BRANCH = re.findall(r'"([^"]*)"', m_branch.group(1)) if m_branch else []
check("ILJU_STEM_NICK 10개 · ILJU_BRANCH_NICK 12개", len(STEM) == 10 and len(BRANCH) == 12, (len(STEM), len(BRANCH)))
check("일주 별명 두 낱말 60개 조합 중복 0 · '녘' 포함('저녁 들녘'·'봄 들녘'·'한낮 들녘')",
      len(set(BRANCH)) == 12 and len(set(STEM)) == 10 and sum(1 for x in BRANCH if "녘" in x) == 3 and "보석" in STEM, "")
check("iljuNickOf: 지지 별명 + '의 ' + 천간 별명", 'return ILJU_BRANCH_NICK[br] + "의 " + ILJU_STEM_NICK[st];' in idx, "")

print("--- B. 브라우저 검증 (stub API, Chromium) ---")
try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover
    print("playwright 가 필요합니다")
    sys.exit(1)

LIVE_SENT = ("일간 辛(금)이 신약(30%)하고 재성이 2개 들어온 사주(일간 辛·신약 30%·재성 2개)에서 "
             "바보 카드 정방향(바보 정방향·태양 역방향)이 나온 흐름은, 요즘 돈과 재물의 흐름에서 "
             "새로운 투자나 지출을 벌리기보다 가진 것을 지키는 쪽이 유리하다는 뜻이에요.")
LONG_BODY = (LIVE_SENT + "\n\n"
             "운명의 수레바퀴 정방향(운명의 수레바퀴 정방향·토 금 용신)이 때가 돌아와 흐름을 바꾸고 있음을 보여 주지만, "
             "태양 카드 거꾸로 놓인(태양 역방향·재물 면 조심 2027년 1월·신축월)의 지친 기운이 겹쳐 있어 "
             "당장 큰돈을 움직이면 손실이 커질 수 있어요. 일지 未와 戌의 형·파를 풀면 고정 지출을 줄이는 쪽이 맞습니다.\n\n"
             "한눈에 보기\n시기 · 2027년 2월(2월 4일~3월 5일)\n피할 것 · 충동적인 카드 결제와 지인과의 돈거래\n"
             "잡을 것 · 이번 달 카드값과 고정 지출부터 정리하기")


class LocalHandler(http.server.SimpleHTTPRequestHandler):
    def do_POST(self):  # noqa: N802
        n = int(self.headers.get("Content-Length") or 0)
        body = json.loads(self.rfile.read(n).decode("utf-8") or "{}")
        calls.append({"mode": body.get("mode"), "stages": body.get("stages")})
        stages = body.get("stages") or ["step"]
        secs = [{"key": st, "title": "타로·사주 통합 풀이", "body": LONG_BODY} for st in stages]
        out = {"source": "gemini", "mode": body.get("mode") or "tarot", "model": "stub", "sections": secs, "months": []}
        raw = json.dumps(out, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):  # noqa: N802
        path, _, q = self.path.partition("?")
        if path.startswith("/_vercel/insights/"):
            b = b"/* stub */"
            self.send_response(200)
            self.send_header("Content-Type", "application/javascript")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)
            return
        if path == "/":
            self.path = "/index.html" + (("?" + q) if q else "")
        super().do_GET()

    def log_message(self, *args):
        pass


KST = timezone(timedelta(hours=9))
OLD_TS = int(datetime(2026, 12, 18, 15, 55, tzinfo=KST).timestamp() * 1000)
OLD_READING = {"id": "old18", "ts": OLD_TS, "mode": "ask", "q": "요즘 돈과 재물의 흐름이 궁금해요",
               "topic": "money", "topicKey": "money", "topicLabel": "돈·재물 흐름",
               "items": [{"n": 0, "rev": False}, {"n": 10, "rev": False}, {"n": 19, "rev": True}]}
SEED = {
    "tarot_birth_profile": json.dumps({"y": 1967, "m": 3, "d": 8, "h": 11, "cal": "solar", "g": "male"}),
    "saju_profile_v1": json.dumps({"v": 1, "y": 1967, "m": 3, "d": 8, "hh": 11, "mm": None, "g": "male",
                                   "cal": "solar", "leap": False, "jasi": "josi", "name": "성민"}),
    "tarot_reading_old18": json.dumps(OLD_READING, ensure_ascii=False),
}

DOM_FONT_AUDIT_JS = r"""
() => {
  const fams = ['Hahmlet', 'Gowun Dodum', 'Noto Sans KR'];
  const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  let n, total = 0, fails = 0, sample = [], byFam = {};
  while ((n = w.nextNode())) {
    const t = (n.textContent || '').trim();
    if (!t) continue;
    const el = n.parentElement;
    if (!el) continue;
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden') continue;
    if (!el.getClientRects().length) continue;   /* display:none 조상 안의 글자는 화면에 안 나온다 */
    const first = cs.fontFamily.split(',')[0].replace(/["']/g, '').trim();
    if (!fams.includes(first)) continue;
    total++;
    byFam[first] = (byFam[first] || 0) + 1;
    /* 첫 번째(실제로 그리는) 글꼴만 본다 — font-family 목록 전체로 check()하면 뒤의 대체 글꼴(Noto Sans KR)의
       아직 안 받은 조각까지 "필요"로 세어 false가 된다(그 글자는 대체 글꼴로 그려지지 않음). */
    const spec = cs.fontWeight + ' ' + cs.fontSize + ' "' + first + '"';
    let ok = false;
    try { ok = document.fonts.check(spec, t); } catch (e) { ok = false; }
    if (!ok) { fails++; if (sample.length < 5) sample.push({ fam: first, w: cs.fontWeight, s: cs.fontSize, t: t.slice(0, 24) }); }
  }
  return { total, fails, sample, byFam };
}
"""

ALL_HANGUL_JS = r"""
async () => {
  let ALL = '';
  for (let c = 0xAC00; c <= 0xD7A3; c++) ALL += String.fromCharCode(c);
  const fams = [['800 40px "Hahmlet"', 'Hahmlet'], ['700 24px "Noto Sans KR"', 'Noto Sans KR'], ['400 16px "Gowun Dodum"', 'Gowun Dodum']];
  const out = {};
  for (const [spec, name] of fams) {
    const t0 = performance.now();
    let faces = 0;
    try { faces = (await document.fonts.load(spec, ALL)).length; } catch (e) { faces = -1; }
    let fail = 0, sample = [];
    for (let c = 0xAC00; c <= 0xD7A3; c++) {
      const ch = String.fromCharCode(c);
      let ok = false;
      try { ok = document.fonts.check(spec, ch); } catch (e) { ok = false; }
      if (!ok) { fail++; if (sample.length < 10) sample.push(ch); }
    }
    out[name] = { faces, fail, sample, ms: Math.round(performance.now() - t0) };
  }
  return out;
}
"""


def png_mask(data_url):
    """data URL PNG → (폭, 높이, 잉크 마스크 2D bool 리스트). 잉크 = 밝기 < 140."""
    from PIL import Image
    raw = Image.open(io.BytesIO(base64.b64decode(data_url.split(",", 1)[1])))
    if raw.mode in ("RGBA", "LA", "P"):
        rgba = raw.convert("RGBA")
        bg = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
        im = Image.alpha_composite(bg, rgba).convert("L")
    else:
        im = raw.convert("L")
    w, h = im.size
    px = im.load()
    return w, h, [[px[x, y] < 140 for x in range(w)] for y in range(h)]


def tight_mask(mask):
    have = [(x, y) for y, row in enumerate(mask) for x, v in enumerate(row) if v]
    if not have:
        return None
    x0 = min(x for x, _ in have); x1 = max(x for x, _ in have)
    y0 = min(y for _, y in have); y1 = max(y for _, y in have)
    return [[mask[y][x] for x in range(x0, x1 + 1)] for y in range(y0, y1 + 1)]


def iou(a, b):
    """두 이진 마스크(bbox 로 잘라낸 것)를 왼쪽 위에 맞춰 겹친 IoU."""
    if not a or not b:
        return 0.0
    h = max(len(a), len(b)); w = max(len(a[0]), len(b[0]))
    inter = union = 0
    for y in range(h):
        ra = a[y] if y < len(a) else []
        rb = b[y] if y < len(b) else []
        for x in range(w):
            va = bool(ra[x]) if x < len(ra) else False
            vb = bool(rb[x]) if x < len(rb) else False
            if va and vb:
                inter += 1
            if va or vb:
                union += 1
    return inter / union if union else 0.0


def crop_card_mask(card_mask, x0, x1, y0, y1):
    """카드에서 [x0,x1)×[y0,y1) 안의 잉크 중 가장 넓은 세로 획 묶음(글자 하나)만 잘라 tight 마스크로."""
    w, h = card_mask["w"], card_mask["h"]
    xs = [int(round(v)) for v in (x0, x1)]; ys = [int(round(v)) for v in (y0, y1)]
    xa = max(0, xs[0]); xb = min(w, xs[1]); ya = max(0, ys[0]); yb = min(h, ys[1])
    sub = [[card_mask["m"][y][x] for x in range(xa, xb)] for y in range(ya, yb)]
    if not sub or not sub[0]:
        return None
    cols = [any(row[i] for row in sub) for i in range(len(sub[0]))]
    runs, start = [], None
    for i, v in enumerate(cols + [False]):
        if v and start is None:
            start = i
        if not v and start is not None:
            runs.append((start, i)); start = None
    if not runs:
        return None
    a_, b_ = max(runs, key=lambda r: r[1] - r[0])   # 이웃 글자의 일부가 걸려도 가장 넓은 획 묶음 = 그 글자
    return tight_mask([[row[i] for i in range(a_, b_)] for row in sub])


def main():
    shots = ""
    if "--shots" in sys.argv:
        shots = sys.argv[sys.argv.index("--shots") + 1]
        os.makedirs(shots, exist_ok=True)
    libs = "/workspace/tmpwork/libs/usr/lib/x86_64-linux-gnu"
    if os.path.isdir(libs) and libs not in os.environ.get("LD_LIBRARY_PATH", ""):
        os.environ["LD_LIBRARY_PATH"] = libs + ((":" + os.environ["LD_LIBRARY_PATH"]) if os.environ.get("LD_LIBRARY_PATH") else "")
    handler = functools.partial(LocalHandler, directory=str(ROOT))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = server.server_address[1]
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{port}"
    chrome = os.environ.get("CHROME") or "/workspace/tmpwork/chrome/chrome-linux64/chrome"
    console_errors, page_errors = [], []

    with sync_playwright() as pw:
        br = pw.chromium.launch(executable_path=chrome, args=["--no-sandbox", "--disable-gpu"])

        def new_ctx():
            c = br.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR", timezone_id="Asia/Seoul",
                               is_mobile=True, has_touch=True)
            c.add_init_script("(() => { try { const seed = %s; for (const [k,v] of Object.entries(seed)) localStorage.setItem(k, v); const __rk = Object.keys(seed).find(k => k.indexOf('tarot_reading_') === 0); if (__rk) sessionStorage.setItem('saju_session_reading_v1', __rk.slice(14)); } catch(e){} })();"
                              % json.dumps(SEED, ensure_ascii=False))
            return c

        def attach(pg):
            pg.on("console", lambda m: console_errors.append(m.text[:300]) if m.type == "error" else None)
            pg.on("pageerror", lambda e: page_errors.append(str(e)[:300]))

        # ------------------------------------------------------------------
        # 1) 결과 화면 — DOM 글꼴 · (재현)녘 미로딩 · 공유 카드 · 픽셀
        # ------------------------------------------------------------------
        ctx = new_ctx()
        pg = ctx.new_page(); attach(pg)
        pg.goto(base + "/?tab=all", wait_until="load"); pg.wait_for_timeout(1100)
        for _ in range(40):
            pg.wait_for_timeout(200)
            ok = pg.evaluate("() => { const b = document.querySelector('#result .tr-ai[data-ai=\"step\"]'); return !!(b && !b.hidden && b.querySelector('.tr-ai__glance')); }")
            if ok:
                break

        domf = pg.evaluate(DOM_FONT_AUDIT_JS)
        check("화면 DOM(결과): 웹폰트(Hahmlet·Gowun Dodum·Noto Sans KR) 글자 노드 전부 check 통과(fail 0)",
              domf["total"] >= 5 and domf["fails"] == 0, domf)
        pre = pg.evaluate("""() => ({
            nyeok: document.fonts.check('800 40px "Hahmlet"', '녘'),
            jeonyeok: document.fonts.check('800 40px "Hahmlet"', '저녁'),
            deul: document.fonts.check('800 40px "Hahmlet"', '들'),
            notoNyeok: document.fonts.check('700 24px "Noto Sans KR"', '녘')
        })""")
        check("(재현) 카드 그리기 전 DOM만으로는 '녘' Hahmlet 조각이 안 받아져 check=false — 옛 fallback 조건",
              pre["nyeok"] is False, pre)

        pg.locator("[data-verdict-save]").first.scroll_into_view_if_needed()
        pg.locator("[data-verdict-save]").first.click()
        pg.wait_for_function("() => { const m = document.querySelector('#result .verdict__msg'); return m && !m.hidden && (m.querySelector('img') || m.querySelector('.am-warn')); }", timeout=12000)
        pg.wait_for_timeout(300)
        sc = pg.evaluate(r"""() => {
          const m = document.querySelector('#result .verdict__msg');
          const img = m.querySelector('img'); const a = m.querySelector('a.vmsg__link');
          return { hasImg: !!img, nw: img ? img.naturalWidth : 0, nh: img ? img.naturalHeight : 0,
                   dl: a ? a.getAttribute('download') : '', link: !!a, card: window.__v84ShareCard || null,
                   audit: window.__v85FontAudit || null, layout: window.__v85ShareCard || null,
                   imgSrc: img ? img.src : '' };
        }""")
        card = sc["card"] or {}
        audit = sc["audit"] or {}
        layout = sc["layout"] or {}
        check("공유 카드: 1080×1620 PNG · 다운로드 링크(.png)",
              sc["hasImg"] and sc["nw"] == 1080 and sc["nh"] == 1620 and sc["dl"].endswith(".png") and sc["link"],
              {k: sc[k] for k in ("hasImg", "nw", "nh", "dl", "link")})
        specs = audit.get("specs") or []
        sp_by = {s["key"]: s for s in specs}
        check("글꼴 감사(__v85FontAudit): supported · ready=true · forced 없음",
              audit.get("supported") is True and audit.get("ready") is True and audit.get("forced") is not True and audit.get("done") is True, audit)
        check("글꼴 감사: Hahmlet(제목) · Noto Sans KR(라벨) 두 스펙 모두 check=true · missing=\"\"",
              set(sp_by.keys()) == {"Hahmlet", "Noto Sans KR"}
              and all(s["check"] is True and s["missing"] == "" for s in specs), specs)
        check("글꼴 감사: 카드에 그릴 글자 수(스펙별) 기록됨",
              sp_by.get("Hahmlet", {}).get("chars", 0) > 20 and sp_by.get("Noto Sans KR", {}).get("chars", 0) > 50, specs)

        # 카드 PNG 추출 (blob: URL → fetch)
        data_url = pg.evaluate("""async () => {
          const img = document.querySelector('#result .verdict__msg img');
          if (!img) return '';
          try { const r = await fetch(img.src); const bl = await r.blob(); return await new Promise(res => { const fr = new FileReader(); fr.onload = () => res(fr.result); fr.readAsDataURL(bl); }); }
          catch (e) { return img.src && img.src.startsWith('data:') ? img.src : ''; }
        }""")
        png_bytes = b""
        if isinstance(data_url, str) and data_url.startswith("data:image/png;base64,"):
            png_bytes = base64.b64decode(data_url.split(",", 1)[1])
        check("공유 카드 PNG 생성됨(>100KB)", len(png_bytes) > 100000, len(png_bytes))
        if shots and png_bytes:
            with open(os.path.join(shots, "stub_v85_share_card.png"), "wb") as f:
                f.write(png_bytes)

        # v93 갱신 — 한 줄 결론의 문장 중간 절단(꼬리 문장 추출)을 없애 145자 첫 문장이 중복 괄호만 정리된
        # 126자 통째로 공유 카드에 실린다(자동 축소로 4줄 안에 들어오고 '…' 말줄임 없음). 30~55자 단정은 v93 기준으로 바꿈.
        check("공유 카드 한 줄 직언: 첫 문장 통째(중간 절단 0) · 어절 단위 줄바꿈(글자 하나도 안 잃음) · '…' 없음",
              card.get("text") and card.get("text").startswith("일간 辛(금)이 신약(30%)하고")
              and card.get("text").endswith("유리하다는 뜻이에요.") and " ".join(card.get("lines") or []) == card.get("text")
              and card.get("ellipsis") is False, (card.get("text"), card.get("lines")))
        check("공유 카드 잘림 0px: 직언 아래 여유(margin ≥ 16px)",
              (card.get("headLimitY", 0) - card.get("headBottom", 99999)) >= 16, (card.get("headBottom"), card.get("headLimitY")))
        check("공유 카드 일주 별명 배치 기록: '辛未일주 · 저녁 들녘의 보석'",
              (layout.get("ilju") or {}).get("text") == "辛未일주 · 저녁 들녘의 보석", layout)

        # 픽셀 대조 — 카드의 '녘' 글자가 Hahmlet 렌더와 같은지, fallback 렌더와 다른지
        refs = pg.evaluate(r"""() => {
          const sc = window.__v85ShareCard; if (!sc || !sc.ilju) return null;
          const t = sc.ilju.text, i = t.indexOf('녘');
          const c = document.createElement('canvas'); c.width = 10; c.height = 10;
          const g = c.getContext('2d');
          g.font = sc.ilju.font;
          const pre = g.measureText(t.slice(0, i)).width, wch = g.measureText('녘').width;
          function render(ch, font) {
            const cc = document.createElement('canvas'); cc.width = 160; cc.height = 90;
            const x = cc.getContext('2d'); x.font = font; x.fillStyle = '#000'; x.textBaseline = 'alphabetic';
            x.fillText(ch, 20, 64);
            return cc.toDataURL('image/png');
          }
          return { text: t, i, pre, wch, font: sc.ilju.font, x: sc.ilju.x, y: sc.ilju.y, w: sc.ilju.w,
                   refHahm: render('녘', '800 40px "Hahmlet"'), refFallback: render('녘', '800 40px "NoSuchFontZZZ", serif'),
                   refDeul: render('들', '800 40px "Hahmlet"'), refDeulFallback: render('들', '800 40px "NoSuchFontZZZ", serif') };
        }""")
        check("픽셀 대조용 기준 렌더 준비(녘·들 Hahmlet 렌더 · fallback 렌더)", bool(refs), refs and refs.get("i"))
        if png_bytes and refs and refs.get("i", -1) >= 0:
            try:
                from PIL import Image
                im = Image.open(io.BytesIO(png_bytes)).convert("L")
                px = im.load()
                card_mask = {"w": im.width, "h": im.height, "m": [[px[x, y] < 140 for x in range(im.width)] for y in range(im.height)]}
                x0 = refs["x"] + refs["pre"]; x1 = x0 + refs["wch"]; yb = refs["y"]
                card_nyeok = crop_card_mask(card_mask, x0 - 3, x1 + 3, yb - 46, yb + 10)
                w_, h_, m_ = png_mask(refs["refHahm"]); hahm_nyeok = tight_mask(m_)
                w_, h_, m_ = png_mask(refs["refFallback"]); fb_nyeok = tight_mask(m_)
                iou_h = iou(card_nyeok, hahm_nyeok); iou_f = iou(card_nyeok, fb_nyeok)
                PIX["nyeok_hahmlet"] = round(iou_h, 3); PIX["nyeok_fallback"] = round(iou_f, 3)
                PIX["nyeok_bbox"] = (len(card_nyeok[0]), len(card_nyeok)); PIX["nyeok_ref_bbox"] = (len(hahm_nyeok[0]), len(hahm_nyeok))
                PIX["nyeok_fb_bbox"] = (len(fb_nyeok[0]), len(fb_nyeok)) if fb_nyeok else None
                check("픽셀: 카드 '녘' 글자 = Hahmlet 렌더와 일치 (IoU ≥ 0.85)",
                      iou_h >= 0.85, {"iou_hahmlet": round(iou_h, 3), "bbox_card": (len(card_nyeok[0]), len(card_nyeok)), "bbox_ref": (len(hahm_nyeok[0]), len(hahm_nyeok))})
                check("픽셀: 카드 '녘' 글자 ≠ fallback(serif) 렌더 (IoU < 0.70) — 옛 v84는 fallback과 일치했다",
                      iou_f < 0.70, {"iou_fallback": round(iou_f, 3)})
                # 대조군 '들'
                deul_idx = refs["text"].index("들")
                c2 = pg.evaluate("""(i) => { const sc = window.__v85ShareCard; const c = document.createElement('canvas'); const g = c.getContext('2d'); g.font = sc.ilju.font;
                    const t = sc.ilju.text; return { pre: g.measureText(t.slice(0, i)).width, w: g.measureText('들').width }; }""", deul_idx)
                dx0 = refs["x"] + c2["pre"]; dx1 = dx0 + c2["w"]
                card_deul = crop_card_mask(card_mask, dx0 - 3, dx1 + 3, yb - 46, yb + 10)
                w_, h_, m_ = png_mask(refs["refDeul"]); hahm_deul = tight_mask(m_)
                w_, h_, m_ = png_mask(refs["refDeulFallback"]); fb_deul = tight_mask(m_)
                iou_dh = iou(card_deul, hahm_deul); iou_df = iou(card_deul, fb_deul)
                PIX["deul_hahmlet"] = round(iou_dh, 3); PIX["deul_fallback"] = round(iou_df, 3)
                check("픽셀(대조군): 카드 '들' 글자 = Hahmlet 렌더 (IoU ≥ 0.85)",
                      iou_dh >= 0.85, {"iou_hahmlet": round(iou_dh, 3)})
                # 저장용 크롭 (일주 별명 줄 확대)
                xc = int(refs["x"]) - 10; xc2 = int(refs["x"] + refs["w"]) + 10
                crop = Image.open(io.BytesIO(png_bytes)).convert("RGB").crop((max(0, xc), yb - 50, min(1080, xc2), yb + 16))
                crop = crop.resize((crop.width * 2, crop.height * 2), Image.LANCZOS)
                if shots:
                    crop.save(os.path.join(shots, "stub_v85_crop_deulnyeok.png"))
            except Exception as exc:  # noqa: BLE001
                check("픽셀 대조 검사(PIL)", False, str(exc))
        ctx.close()

        # ------------------------------------------------------------------
        # 2) 새 페이지 — 60갑자 일주 별명 전수 · 한글 11,172자 전수
        # ------------------------------------------------------------------
        ctx2 = new_ctx()
        pg2 = ctx2.new_page(); attach(pg2)
        pg2.goto(base + "/", wait_until="load"); pg2.wait_for_timeout(900)
        domf2 = pg2.evaluate(DOM_FONT_AUDIT_JS)
        check("화면 DOM(첫 화면): 웹폰트 글자 노드 전부 check 통과(fail 0) · Hahmlet·Gowun Dodum·Noto Sans KR",
              domf2["total"] > 20 and domf2["fails"] == 0, domf2)
        ganji = pg2.evaluate("() => ({ gan: SajuCore.GAN, ji: SajuCore.JI })")
        GAN = ganji["gan"]; JI = ganji["ji"]
        check("SajuCore: 천간 10 · 지지 12", len(GAN) == 10 and len(JI) == 12, (GAN, JI))
        labels = []
        for gi in range(60):                     # 60갑자: 천간 10 · 지지 12를 같은 순서로 맞물린 60쌍
            st = gi % 10; bi = gi % 12
            labels.append(GAN[st] + JI[bi] + "일주 · " + BRANCH[bi] + "의 " + STEM[st])
        check("60갑자 일주 별명 60개 생성 · 중복 0 · '녘' 포함 별명 존재",
              len(labels) == 60 and len(set(labels)) == 60 and sum(1 for x in labels if "녘" in x) > 0,
              (len(labels), len(set(labels)), sum(1 for x in labels if "녘" in x)))
        res60 = pg2.evaluate(r"""async (labels) => {
          const out = { total: labels.length, same: 0, unloadedBefore: 0, hangulChars: 0, mismatch: 0, mismatchChars: [], missingLabels: [] };
          for (const label of labels) {
            const before = document.fonts.check('800 40px "Hahmlet"', label);
            if (!before) out.unloadedBefore++;
            try { if (before) out.same++; await document.fonts.load('800 40px "Hahmlet"', label); } catch (e) {}
            const ok = document.fonts.check('800 40px "Hahmlet"', label);
            if (!ok) out.missingLabels.push(label);
            for (const ch of label) {
              const c = ch.codePointAt(0);
              if (c >= 0xAC00 && c <= 0xD7A3) {
                out.hangulChars++;
                if (!document.fonts.check('800 40px "Hahmlet"', ch)) { out.mismatch++; if (out.mismatchChars.length < 10) out.mismatchChars.push(ch); }
              }
            }
          }
          return out;
        }""", labels)
        check("60갑자 일주 별명 전수: 60개 모두 load 뒤 check=true (누락 0)",
              res60["total"] == 60 and len(res60["missingLabels"]) == 0, res60.get("missingLabels", [])[:3])
        check("60갑자 일주 별명 한글 글자 전수: mismatch 0", res60["hangulChars"] > 500 and res60["mismatch"] == 0, res60)
        check("(참고) 60개 중 처음에는 Hahmlet 조각이 안 받아져 있던 별명이 있음 — 미리 받지 않으면 fallback",
              res60["unloadedBefore"] > 0, res60.get("unloadedBefore"))

        allhap = pg2.evaluate(ALL_HANGUL_JS)
        check("한글 11,172자 전수: Hahmlet check 실패 0",
              allhap.get("Hahmlet", {}).get("fail") == 0, allhap.get("Hahmlet"))
        check("한글 11,172자 전수: Noto Sans KR check 실패 0",
              allhap.get("Noto Sans KR", {}).get("fail") == 0, allhap.get("Noto Sans KR"))
        check("한글 11,172자 전수: Gowun Dodum check 실패 0",
              allhap.get("Gowun Dodum", {}).get("fail") == 0, allhap.get("Gowun Dodum"))
        ctx2.close()

        real_console_errors = [e for e in console_errors if "503" not in e]
        check("콘솔 오류(console.error) 0건", len(real_console_errors) == 0, real_console_errors[:3])
        check("페이지 오류(pageerror) 0건", len(page_errors) == 0, page_errors[:3])
        br.close()

    print()
    print("픽셀 IoU:", PIX)
    print("요약: 60갑자 별명", res60, "| 전수:", {k: (v.get("fail"), v.get("faces")) for k, v in allhap.items()},
          "| 글꼴 감사:", audit.get("ready"), [(s["key"], s["check"], s["chars"]) for s in specs], "ms", audit.get("ms"))
    if failures:
        print(f"FAIL — {len(failures)}건 실패 (통과 {passed}건)")
        for f in failures:
            print("  -", f)
        sys.exit(1)
    print(f"PASS — {passed}건 모두 통과")


if __name__ == "__main__":
    main()
