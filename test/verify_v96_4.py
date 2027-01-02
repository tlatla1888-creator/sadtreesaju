#!/usr/bin/env python3
"""v96.4 검증 — 함께보기 동선(카드 3장 뽑기 → 사주+타로 종합 직행) · 무입력 기본 주제 ‘오늘의 운세’ 통일.

최성민 님 지적(2027-01-02):
  "머에 대한 해석이냐고" — 아무것도 입력하지 않고 ‘★ 인기 · 내 사주·타로 함께보기’를 눌렀더니
  카드 뽑기 없이 옛 타로 기록이 튀어나와 오늘 날짜·생년월일시와 섞여 보였다.
확정 기준:
  1) "그렇지." — 타로에서 방금 카드를 뽑고 온 경우와 첫 화면에서 바로 함께보기로 들어온 경우를 명확히 가른다.
  2) "그리고 아무것도 물어보지 않고 클릭만 하면 사주타로 통합 모두다 오늘의 운세로 통일 하면 어떨까?"
     — 질문 없이 진입하면 사주·타로·함께보기 세 갈래 모두 기본 주제를 ‘오늘의 운세’(today)로 통일.

  1) 정적 — sw.js `saju-web-v96.4` · 머리말 v96.4 · 프리캐시 유지 · 푸터 v96.4(index/saju) ·
     README v96.4 절 · 롤백 기준(v96.3 = 75da392 · v96.2 = 3c99413)
  2) 정적 — index.html:
     · enterAllView 에서 예전 기록(loadReadings()[0]) 자동 추출 제거 · sessionDrawnReading(같은 id)만 ·
       카드 없으면 enterAllDraw()
     · 종합 탭 안 카드 뽑기 판(#allDrawSlot) · 안내 ‘카드 3장 뽑고 사주·타로 함께 보기’ ·
       옛 안내 버튼(#allGoTarot) 없음
     · 기본 주제 ‘오늘의 운세’(DEFAULT_TODAY_TOPIC · applyDefaultTodayTopic · gateCarryQuestion)
     · 결과·사주 화면 위 ‘주제 · …’ 배지(topicBadgeHTML · .result-topic CSS) · readingHeadHTML·enterSajuView 에 배치
     · finishPicks: rememberSessionReading · allGuide 숨김 · 뽑기는 언제나 종합 탭(state.view==='all')에서 tab 'all'
     · 2027 배너·1:1 리포트 배너(uM1gion/1dNVWdD)·복채(DwG7WiV)·만세력 그대로
  3) Playwright 390×844 — ① 옛 ‘돈·재물’ 기록이 localStorage 에 있는 상태(세션 표시 없음)에서
     첫 화면 → 입력 없이 #gateAll 클릭 → 옛 재물 해석이 튀어나오지 않고 카드 3장 뽑기 화면(기본 주제 오늘의 운세) →
     카드 3장 직접 뽑기 → 사주+타로 종합 해석(주제 · 오늘의 운세)으로 직행 · ?tab=all · 종합 탭 유지
  4) Playwright 390×844 — ② 타로에서 방금 카드 3장을 뽑은 뒤 종합 탭으로 이동 → 방금 뽑은 그 카드 3장 그대로 종합 해석
  5) Playwright 390×844 — ③ 무입력 #gateSaju / #gateTarot / #gateAll 모두 기본 주제 ‘오늘의 운세’ ·
     결과·사주 화면 위 ‘주제 · 오늘의 운세’ 배지
  6) Playwright 390×844 — ④ 지난 기록 목록에서 옛 기록이 그대로 열림 · ⑤ ?tab=all 직접 열어도 옛 기록이 아니라 카드 뽑기
  7) Playwright 390×844 — 새로고침해도 이번 세션에서 뽑은 카드 그대로(세션 표시) · 다크 모드 · 가로 넘침 0 · 콘솔/페이지 오류 0
  8) 회귀 — ?mode=2027 통합 풀이·1:1 배너 · /saju 푸터 v96.4 · ?tab=tarot 카드판

실행:
    python3 test/verify_v96_4.py [--shots /workspace/tmpwork/v96_4/shots]
                                 [--all-draw-shot /workspace/downloads/sadtreesaju_v96_4_all_draw.png]
                                 [--all-result-shot /workspace/downloads/sadtreesaju_v96_4_all_result.png]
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


sw = (ROOT / "sw.js").read_text(encoding="utf-8")
idx = (ROOT / "index.html").read_text(encoding="utf-8")
saju_html = (ROOT / "saju.html").read_text(encoding="utf-8")
readme = (ROOT / "README.md").read_text(encoding="utf-8")

OG_URL = "https://sadtreesaju.vercel.app/og-2027.png"
DONATE_URL = "https://litt.ly/sadtree/sale/DwG7WiV"
MAIN_URL = "https://litt.ly/sadtree/sale/uM1gion"
SUB_URL = "https://litt.ly/sadtree/sale/1dNVWdD"
DEFAULT_Q = "오늘 하루의 흐름과 조심할 점은 무엇일까요?"
ALL_GUIDE_T = "카드 3장 뽑고 사주·타로 함께 보기"
TOPIC_WORD = "오늘의 운세"

# ---------------------------------------------------------------------------
# 0. 정적 — 버전 · 서비스 워커 · 푸터 · README · 롤백 기준
# ---------------------------------------------------------------------------
print("--- 0. 정적 — sw v96.4 · 프리캐시 · 푸터 · README · 롤백 ---")
check("sw.js CACHE_NAME = 'saju-web-v96.4'", "const CACHE_NAME = 'saju-web-v96.4';" in sw, sw[:260])
check("sw.js 머리말에 v96.4 설명", "v96.4 —" in sw, "")
check("sw.js 에 옛 캐시 이름(saju-web-v96.3) 없음", "saju-web-v96.3" not in sw, "")
pre = sw[sw.find("PRECACHE_URLS"): sw.find("];", sw.find("PRECACHE_URLS"))]
for f in ["./img/gate-v96-sky.webp", "./img/jungmi-sheep-2027.webp", "./style.css", "./cards/back.jpg",
          "./assets/premium-2027-cover.webp", "./newyear2027.js", "./manseryeok.js"]:
    check(f"sw.js 프리캐시 유지: {f}", f"'{f}'" in pre, "")
check("index.html 푸터 v96.4", '<span class="site-ver">v96.4</span>' in idx, "")
check("saju.html 푸터 v96.4", re.search(r'<footer class="footer">.*?v96\.4', saju_html, re.S) is not None, "")
check("README v96.4 절 · saju-web-v96.4", "**v96.4 — 함께보기 동선" in readme and "saju-web-v96.4" in readme, "")
check("README 롤백 기준 표기: v96.3 = 75da392 · v96.2 = 3c99413",
      "75da392" in readme and "3c99413" in readme and "v96.3" in readme, "")
check("README 에 v96.3·v96.2 절도 그대로",
      "**v96.3 — 함께보기 버튼을 위 두 버튼과 한 세트로 통일" in readme
      and "**v96.2 — 중복 3칸 타일 제거 · 정미년(붉은 양의 해) 강조 배너" in readme, "")
check("README v96.4 절에 기본 주제 오늘의 운세·allDrawSlot·주제 배지 설명",
      "오늘의 운세" in readme and "allDrawSlot" in readme and "result-topic" in readme, "")

# ---------------------------------------------------------------------------
# 0b. 정적 — 그대로 유지되는 것 (2027 배너 · 1:1 리포트 · 복채 · OG · 만세력)
# ---------------------------------------------------------------------------
print("--- 0b. 정적 — 유지되는 것 (OG · 2027 · 1:1 배너 · 복채 · 만세력) ---")
m = re.search(r'<meta property="og:image" content="([^"]+)">', idx)
check("og:image = og-2027.png (그대로)", m is not None and m.group(1) == OG_URL, m.group(1) if m else None)
check("1:1 심화 리포트 배너 링크 그대로 (uM1gion · 1dNVWdD · nyPremBanner)",
      all(x in idx for x in ['id="nyPremBanner"', MAIN_URL, SUB_URL]), "")
check("복채 링크 그대로 (리틀리 DwG7WiV)", DONATE_URL in idx and "복채 1,000원 놓기" in idx, "")
check("2027 정미년 배너 #gateNy 그대로 (붉은 양 일러스트 · 丁未年 배지)",
      'id="gateNy" href="?mode=2027"' in idx and "2027 丁未年 · 붉은 양의 해" in idx and "img/jungmi-sheep-2027.webp" in idx, "")
check("대문 두 버튼(#gateSaju · #gateTarot) · 함께보기 버튼(#gateAll → ?tab=all) 그대로",
      'id="gateSaju" href="?tab=saju"' in idx and 'id="gateTarot" href="?tab=tarot"' in idx and 'id="gateAll" href="?tab=all"' in idx, "")
check("만세력·API·2027 스크립트 파일 그대로",
      (ROOT / "manseryeok.js").exists() and (ROOT / "api" / "saju.py").exists() and (ROOT / "newyear2027.js").exists(), "")

# ---------------------------------------------------------------------------
# 1. 정적 — 종합(?tab=all) 동선 · 기본 주제 · 주제 배지
# ---------------------------------------------------------------------------
print("--- 1. 정적 — 함께보기 동선(경로 A/B) · 기본 주제 · 주제 배지 ---")
ai = idx.find("function enterAllView(")
aj = idx.find("function showView(v){", ai)
enter_all = idx[ai:aj] if ai > 0 and aj > ai else ""
check("enterAllView 존재", ai > 0 and aj > ai, (ai, aj))
check("enterAllView: 예전 기록 loadReadings()[0] 자동 추출 제거 (list[0] 없음)",
      "list[0]" not in enter_all and "loadReadings()" not in enter_all and "fromHistory" not in enter_all, enter_all[:200])
check("enterAllView: 이번 세션에서 뽑은 카드만 sessionDrawnReading() 으로 이어 본다",
      "sessionDrawnReading()" in enter_all and "fromSession" in enter_all, "")
check("enterAllView: 카드가 없으면 enterAllDraw() — 카드 3장 뽑기 흐름으로", "enterAllDraw()" in enter_all, "")
check("state.lastReading 이 있으면 그 카드·질문·주제 그대로 종합 해석 (경로 A)",
      "state.lastReading && state.lastReading.items" in enter_all and "renderAllFromHistory(reading)" in enter_all
      and "renderResult(reading, { flipped: true, animate: false })" in enter_all, "")

check("sessionDrawnReading: 세션 표시(saju_session_reading_v1)의 같은 id 기록만 찾는다 (loadReadings()[0] 아님)",
      'var SESSION_READING_KEY = "saju_session_reading_v1";' in idx
      and "if(list[i].id === id) return list[i];" in idx and "function sessionDrawnReading(){" in idx, "")
check("rememberSessionReading: 카드를 뽑으면(finishPicks) 세션 표시를 남긴다",
      "rememberSessionReading(reading);" in idx.split("function finishPicks()")[1][:4000], "")
check("forgetSessionReading: 새로 뽑기 시작(startShuffle·runAsk·submitQuestion)·돌아가기(backToStart)·기록 지우기에서 비운다",
      idx.count("forgetSessionReading();") >= 5, idx.count("forgetSessionReading();"))

check("기본 주제 상수 DEFAULT_TODAY_TOPIC = { key: today, label: 오늘의 운세, staticKey: today, q }",
      'var DEFAULT_TODAY_TOPIC = { key: "today", label: "오늘의 운세", staticKey: "today", q: "오늘 하루의 흐름과 조심할 점은 무엇일까요?" };' in idx, "")
check("applyDefaultTodayTopic(): 질문 칸·state.question·topicKey/topicLabel/topicStatic·mode=ask 를 오늘의 운세로",
      "function applyDefaultTodayTopic(){" in idx and "qInput.value = DEFAULT_TODAY_TOPIC.q;" in idx
      and "state.topicKey = DEFAULT_TODAY_TOPIC.key;" in idx and "state.topicLabel = DEFAULT_TODAY_TOPIC.label;" in idx
      and 'state.mode = "ask";' in idx.split("function applyDefaultTodayTopic(){")[1][:900], "")
gq = idx[idx.find("function gateCarryQuestion(){"):idx.find("function initGate(){")]
check("gateCarryQuestion(): 질문 없이 대문 버튼(내 사주보기·내 타로보기·함께보기)을 누르면 applyDefaultTodayTopic()",
      "applyDefaultTodayTopic();" in gq and 'var q = (gateAskInput.value || "").replace' in gq, gq[:200])
check("세 갈래 모두 같은 gateCarryQuestion 을 탄다 (#gateSaju·#gateTarot·#gateAll → goTab)",
      'if(gateSajuBtn) gateSajuBtn.addEventListener("click", function(e){ e.preventDefault(); goTab("saju"); });' in idx
      and 'if(gateTarotBtn) gateTarotBtn.addEventListener("click", function(e){ e.preventDefault(); goTab("tarot"); });' in idx
      and 'if(gateAllBtn) gateAllBtn.addEventListener("click", function(e){ e.preventDefault(); goTab("all"); });' in idx
      and 'if(state.view === "gate") gateCarryQuestion();' in idx, "")

check("주제 배지 topicBadgeHTML(): ‘주제 · <주제 이름>’ (data-topic-badge)",
      "function topicBadgeHTML(reading){" in idx and 'data-topic-badge="1"' in idx
      and '<span class="result-topic__k">주제</span> · <b class="result-topic__v">' in idx, "")
rh = idx[idx.find("function readingHeadHTML("):idx.find("function stageHead(")]
check("결과 화면 상단(readingHeadHTML)에 주제 배지 — 타로·종합·상세 결과 모두", "topicBadgeHTML(reading)" in rh and 'class="result-head result-head--slim"' in rh, "")
sj = idx[idx.find("function enterSajuView("):idx.find("function askSameCardsNewQuestion(")]
check("사주 화면(results 들어가는 자리)에도 주제 배지 — enterSajuView 가 topicBadgeHTML(pr.reading) 를 먼저 그린다",
      sj.count("topicBadgeHTML(pr.reading)") >= 2, sj.count("topicBadgeHTML(pr.reading)"))
check("CSS .result-topic — 금빛 알약 배지 (금테두리·gold-soft 배경·11px 굵게)",
      ".result-topic{display:inline-block;" in idx and ".result-topic__k{color:var(--gold);font-weight:800}" in idx
      and "border:1px solid var(--gold-2);" in idx, "")

# 종합 탭 안 카드 뽑기 판
a0 = idx.find('<section class="inner-panel" id="allPanel"')
a1 = idx.find("</section>", a0) + len("</section>")
all_html = idx[a0:a1]
check("종합 패널(v96.4): 카드 3장 뽑기 판 자리 #allDrawSlot",
      'id="allDrawSlot"' in all_html, all_html[:260])
check("종합 패널(v96.4): 안내 ‘카드 3장 뽑고 사주·타로 함께 보기’ · ‘마음이 가는 카드 3장을 뽑으면, 저장된 사주와 함께 종합 해석’",
      '<p class="all-guide__t">' + ALL_GUIDE_T + "</p>" in all_html
      and "마음이 가는 카드 3장을 뽑으면, 저장된 사주와 함께 종합 해석을 바로 보여 드려요." in all_html, "")
check("종합 패널(v96.4): 옛 안내 버튼 #allGoTarot 없음 · 사주 보기 버튼 #allGoSaju 유지 · #allGuide 유지",
      'id="allGoTarot"' not in all_html and 'id="allGoSaju"' in all_html and 'id="allGuide"' in all_html, "")
check("종합 패널 HTML 에 #stage·#shuffleBtn 복제 없음 (타로 패널의 판을 옮겨 쓴다 — id 중복 0)",
      'id="shuffleBtn"' not in all_html and 'id="stage"' not in all_html
      and idx.count('id="shuffleBtn"') == 1 and idx.count('id="stage"') == 1, "")

check("dockDrawDeck(): 카드 뽑기 판(#stage·#spreadArea)을 allDrawSlot ↔ tarotPanel 사이에서 옮긴다",
      "function dockDrawDeck(toAll){" in idx and "var host = toAll ? allDrawSlot : tarotPanel;" in idx
      and "host.appendChild(stage)" in idx and "host.appendChild(spreadArea)" in idx, "")
check("showView: 타로 탭이면 dockDrawDeck(false) · 종합 탭이면 enterAllView()",
      'if(v === "tarot") dockDrawDeck(false);' in idx and 'if(v === "all") enterAllView();' in idx, "")
check("enterAllDraw(): 카드 없이 종합 탭에 들어오면 안내·뽑기 단계를 처음 상태로(ALL_DRAW_HINT)",
      "function enterAllDraw(){" in idx and "showAllGuide();" in idx and 'resetDrawStageFor("all");' in idx
      and 'var ALL_DRAW_HINT = "카드 3장을 뽑으면 사주와 함께 종합 해석을 보여 드려요. 아래 ‘카드 뽑기’를 눌러 주세요.";' in idx, "")
check("finishPicks: 종합 탭에서 뽑으면 tab 'all' (renderResult 기본값 state.view==='all' → 'all') · allGuide 숨김",
      "if(allGuide) allGuide.hidden = true;" in idx.split("function finishPicks()")[1][:4000]
      and 'if(!opts.tab) opts.tab = (state.view === "all") ? "all" : (state.view === "tarot" ? "tarot" : "full");' in idx, "")
check("allGuide 는 v96.4 종합 안내 문구 유지 — showAllGuide: 카드 없음 안내 숨김 처리 제거(카드 있으면 enterAllView 가 숨김)",
      "if(allGuide) allGuide.hidden = true;" in enter_all, "")
check("종합 탭에서 질문하기를 누르면 ‘아래 카드 뽑기’로 안내",
      "아래 ‘카드 뽑기’로 카드 3장을 뽑으면 이 질문으로 사주·타로 종합 해석을 보여 드려요." in idx, "")

# ---------------------------------------------------------------------------
# 2. Playwright — 실제 화면
# ---------------------------------------------------------------------------
try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover
    print("playwright 가 필요합니다:  pip install playwright")
    sys.exit(1)

FIXED_MS = 1798774740000   # 2027-01-01 15:39 KST
SEED_1967 = {
    "tarot_birth_profile": json.dumps({"y": 1967, "m": 3, "d": 8, "h": 11, "cal": "solar", "g": "male"}),
    "saju_profile_v1": json.dumps({"v": 1, "y": 1967, "m": 3, "d": 8, "hh": 11, "mm": None, "g": "male",
                                   "cal": "solar", "leap": False, "jasi": "josi", "name": "성민"}, ensure_ascii=False),
    "saju-install-banner-hidden": "1",
}
OLD_TS = 1797569400000   # 2026-12-18 15:30 KST
OLD_MONEY = {"id": "oldmoney", "ts": OLD_TS, "mode": "ask",
             "q": "요즘 돈과 재물의 흐름이 궁금해요. 들어오는 돈과 나가는 돈이 어떨까요?",
             "topic": "money", "topicKey": "money", "topicLabel": "돈·재물",
             "items": [{"n": 0, "rev": False}, {"n": 10, "rev": False}, {"n": 19, "rev": True}]}
SEED_OLD = dict(SEED_1967)
SEED_OLD["tarot_reading_oldmoney"] = json.dumps(OLD_MONEY, ensure_ascii=False)

BODY = {
    "mirror": ("▸ 지금은 새로 벌이기보다 하던 일을 정리할 때예요.\n\n"
               "오늘 뽑힌 카드 세 장은 지금 마음이 어디에 서 있는지 비춥니다. 서두르지 않아도 길은 보여요. 작은 것 하나를 끝까지 해 보시면 마음이 한결 가벼워집니다.\n\n"
               "두 번째 문단에서는 카드의 결을 풀어 봅니다.\n\n한눈에 보기\n시기: 이번 주 안에\n피할 것: 급한 결정\n잡을 것: 하던 일 정리"),
    "step": ("▸ 조건을 먼저 확인하고, 서명은 내일로 미뤄 두셔도 좋아요.\n\n"
             "카드와 사주를 겹쳐 보면 오늘은 확인의 날입니다.\n\n한눈에 보기\n시기: 주 초\n피할 것: 충동 계약\n잡을 것: 조건 확인"),
    "weather": "▸ 오늘은 몸이 보내는 신호를 먼저 들어 주세요.\n\n사주로 보면 오늘의 기운은 안정 쪽입니다.",
}


class LocalHandler(http.server.SimpleHTTPRequestHandler):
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
        if path == "/saju":
            self.send_response(302)
            self.send_header("Location", "/saju.html" + (("?" + q) if q else ""))
            self.end_headers()
            return
        if path == "/":
            self.path = "/index.html" + (("?" + q) if q else "")
        super().do_GET()

    def log_message(self, *args):
        pass


def api_handler(route):
    req = route.request
    try:
        payload = json.loads(req.post_data or "{}")
    except Exception:
        payload = {}
    stages = payload.get("stages") or ["mirror"]
    secs = [{"key": s, "body": BODY.get(s, BODY["mirror"])} for s in stages]
    data = {"source": "gemini", "mode": payload.get("mode") or "tarot", "sections": secs,
            "verdict": "지금은 조건을 먼저 확인할 때예요.", "verdictEvidence": "완드 2 정방향·용신 金",
            "headline": "지금은 조건을 먼저 확인할 때예요."}
    route.fulfill(status=200, content_type="application/json; charset=utf-8", body=json.dumps(data, ensure_ascii=False))


def init_script(seed=None, fixed_ms=FIXED_MS, session_reading=None):
    date_js = ""
    if fixed_ms:
        date_js = ("const RealDate = Date, fixedMs = %d;\n        class MockDate extends RealDate { constructor(...a){ if(a.length===0) super(fixedMs); else super(...a); }\n"
                   "          static now(){ return fixedMs; } }\n        window.Date = MockDate;" % fixed_ms)
    seed_js = ""
    if seed:
        seed_js = "const seed = %s; for (const [k, v] of Object.entries(seed)) { try { localStorage.setItem(k, v); } catch (e) {} }" % json.dumps(seed, ensure_ascii=False)
    ses_js = ""
    if session_reading:
        ses_js = "try { sessionStorage.setItem('saju_session_reading_v1', %s); } catch (e) {}" % json.dumps(session_reading)
    return "(() => { try { %s %s %s } catch (e) {} })();" % (date_js, seed_js, ses_js)


STATE_INFO = r"""() => {
  const nrm = (s) => String(s || '').replace(/\s+/g, ' ').trim();
  const vis = (e) => !!(e && e.getClientRects().length && getComputedStyle(e).display !== 'none' && getComputedStyle(e).visibility !== 'hidden');
  const r = document.getElementById('result');
  const stage = document.getElementById('stage');
  const topic = r ? r.querySelector('[data-topic-badge]') : null;
  const keys = r ? [...r.querySelectorAll('.verdict__keys li')].map(e => nrm(e.textContent)) : [];
  const hadnums = r ? [...r.querySelectorAll('.cards-grid .draw')].length : 0;
  return {
    url: location.search, itab: nrm((document.querySelector('.itab.is-active') || {}).textContent),
    gateHidden: document.getElementById('viewGate').hidden,
    readHidden: document.getElementById('viewRead').hidden,
    allHidden: document.getElementById('allPanel').hidden,
    tarotHidden: document.getElementById('tarotPanel').hidden,
    guide: vis(document.getElementById('allGuide')),
    guideText: nrm((document.getElementById('allGuide') || {}).innerText),
    stageVis: vis(stage), stageHost: stage && stage.parentNode ? (stage.parentNode.id || stage.parentNode.className || '') : '',
    shuffleVis: vis(document.getElementById('shuffleBtn')), shuffleText: nrm((document.getElementById('shuffleBtn') || {}).innerText),
    stageHint: nrm((document.getElementById('stageHint') || {}).textContent),
    fan: document.querySelectorAll('#fan .fan-card').length,
    spreadVis: vis(document.getElementById('spreadArea')),
    resultHidden: r ? r.hidden : true, resultVis: vis(r),
    cards: hadnums, keys,
    topicBadge: topic ? nrm(topic.innerText) : '', topicBadgeVis: vis(topic),
    stages: r ? [...r.querySelectorAll('.rstage')].map(e => e.id) : [],
    aiHowto: nrm((r || document.querySelector('#sajuAskZone') || {}).querySelector ? ((r || document.getElementById('sajuAskZone')).querySelector('.ai-howto') || {}).innerText : ''),
    verdict: nrm((document.querySelector('#result [data-verdict-line]') || {}).textContent),
    q: (document.getElementById('qInput') || {}).value || '',
    qVis: vis(document.getElementById('qInput')),
    hScroll: document.documentElement.scrollWidth - document.documentElement.clientWidth,
    bodyHasMoney: document.body.innerText.indexOf('돈·재물') >= 0,
    bodyHasOldQ: document.body.innerText.indexOf('요즘 돈과 재물의 흐름') >= 0,
    allDrawHost: !!document.querySelector('#allDrawSlot #stage'),
  };
}"""

SAJU_INFO = r"""() => {
  const nrm = (s) => String(s || '').replace(/\s+/g, ' ').trim();
  const vis = (e) => !!(e && e.getClientRects().length && getComputedStyle(e).display !== 'none' && getComputedStyle(e).visibility !== 'hidden');
  const z = document.getElementById('sajuAskZone');
  const tb = z ? z.querySelector('[data-topic-badge]') : null;
  return {
    url: location.search, sajuHidden: document.getElementById('sajuPanel').hidden, gateHidden: document.getElementById('viewGate').hidden,
    q: (document.getElementById('qInput') || {}).value || '', zoneVis: vis(z),
    badge: tb ? nrm(tb.innerText) : '', badgeVis: vis(tb),
    zoneText: nrm(z ? z.innerText : '').slice(0, 200),
    hasStage: !!(z && z.querySelector('.rstage--saju')),
    hScroll: document.documentElement.scrollWidth - document.documentElement.clientWidth,
  };
}"""

HIST_INFO = r"""() => {
  const nrm = (s) => String(s || '').replace(/\s+/g, ' ').trim();
  const vis = (e) => !!(e && e.getClientRects().length && getComputedStyle(e).display !== 'none' && getComputedStyle(e).visibility !== 'hidden');
  return {
    url: location.search, histHidden: document.getElementById('viewHistory').hidden,
    detailHidden: document.getElementById('viewDetail').hidden,
    items: [...document.querySelectorAll('#histList .hist-item')].map(e => nrm(e.innerText)),
    detailText: nrm((document.getElementById('detailBody') || {}).innerText).slice(0, 2000),
    detailVis: vis(document.getElementById('viewDetail')),
  };
}"""

NEWYEAR_INFO = r"""() => {
  const v = document.getElementById('viewNewyear');
  const b = document.getElementById('nyPremBanner');
  const buy = document.getElementById('nyPremBuy'), sub = document.getElementById('nyPremGunghap');
  return { url: location.href, vis: !!(v && !v.hidden), gateHidden: document.getElementById('viewGate').hidden,
           intg: !!document.getElementById('ny95Integrated'), ai: !!document.getElementById('nyAiDeep'),
           banner: !!(b && b.getClientRects().length), buy: buy ? buy.getAttribute('href') : '', sub: sub ? sub.getAttribute('href') : '',
           sw: document.documentElement.scrollWidth - document.documentElement.clientWidth };
}"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", default=os.environ.get("V964_SHOTS", ""))
    ap.add_argument("--all-draw-shot", default=os.environ.get("V964_ALL_DRAW_SHOT", ""))
    ap.add_argument("--all-result-shot", default=os.environ.get("V964_ALL_RESULT_SHOT", ""))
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
    for cand in (os.environ.get("CHROME"), "/workspace/tmpwork/chrome/chrome-linux64/chrome"):
        if cand and os.path.exists(cand):
            chrome = cand
            break

    console_errors: list[str] = []
    page_errors: list[str] = []

    def check_b(name, ok, detail=""):
        check(name, ok, detail)
        if ok:
            print(f"  ✓ {name}")

    def attach(page):
        page.on("console", lambda m: console_errors.append(m.text[:300]) if m.type == "error" else None)
        page.on("pageerror", lambda e: page_errors.append(str(e)[:300]))

    def new_ctx(browser, w, h, seed=None, dark=False, session_reading=None):
        mob = w < 600
        ctx = browser.new_context(viewport={"width": w, "height": h}, locale="ko-KR", timezone_id="Asia/Seoul",
                                  device_scale_factor=2 if mob else 1, is_mobile=mob, has_touch=mob,
                                  color_scheme="dark" if dark else "light")
        ctx.add_init_script(init_script(seed, session_reading=session_reading))
        ctx.route("**/api/saju", api_handler)
        return ctx

    def pick_three(page):
        page.wait_for_selector("#fan .fan-card", timeout=8000)
        page.wait_for_timeout(350)
        cards = page.locator("#fan .fan-card")
        for i in range(3):
            cards.nth(i).click()
            page.wait_for_timeout(120)
        page.wait_for_selector("#result:not([hidden]) .rstage", timeout=9500)
        page.wait_for_timeout(1500)

    with sync_playwright() as pw:
        launch_kw = {"args": ["--no-sandbox", "--disable-gpu", "--hide-scrollbars"]}
        if chrome:
            launch_kw["executable_path"] = chrome
        browser = pw.chromium.launch(**launch_kw)

        # ==================================================================
        print("--- 3. 390×844 — ① 옛 ‘돈·재물’ 기록이 있어도 #gateAll → 카드 3장 뽑기 → 종합 직행 ---")
        # ==================================================================
        ctx = new_ctx(browser, 390, 844, SEED_OLD)          # localStorage 에 옛 기록 · 세션 표시 없음(새 탭 세션)
        ctx.grant_permissions(["clipboard-read", "clipboard-write"], origin=base)
        page = ctx.new_page(); attach(page)
        page.goto(base + "/", wait_until="load"); page.wait_for_timeout(1300)
        check_b("첫 화면: 대문 열림 · 옛 기록 1건은 localStorage 에 그대로(지난 기록 1)",
                page.evaluate("() => !document.getElementById('viewGate').hidden && !!localStorage.getItem('tarot_reading_oldmoney')")
                and "1" in page.evaluate("() => (document.getElementById('gateHistoryCount') || {}).textContent || ''"), "")
        page.locator("#gateAll").click()
        page.wait_for_timeout(800)
        a = page.evaluate(STATE_INFO)
        check_b("#gateAll → ?tab=all '종합' 화면 · 대문 닫힘 · 결과 숨김",
                a["url"] == "?tab=all" and a["itab"] == "종합" and a["gateHidden"] and a["resultHidden"] is True, a)
        check_b("옛 ‘돈·재물’ 해석이 튀어나오지 않는다 — 결과 없음 · 본문에 ‘돈·재물’/옛 질문 없음",
                a["bodyHasMoney"] is False and a["bodyHasOldQ"] is False and a["resultVis"] is False and a["keys"] == [], a.get("keys"))
        check_b("카드 3장 뽑기 화면 — 종합 탭 안(#allDrawSlot #stage)에 판 · #shuffleBtn 보임 · 결과 없음",
                a["allHidden"] is False and a["tarotHidden"] is True and a["allDrawHost"] is True and a["stageVis"] is True
                and a["shuffleVis"] is True and "카드 뽑기" in a["shuffleText"] and a["fan"] == 0, a)
        check_b("안내 ‘카드 3장 뽑고 사주·타로 함께 보기’ · ‘마음이 가는 카드 3장을 뽑으면, 저장된 사주와 함께 종합 해석’",
                a["guide"] and ALL_GUIDE_T in a["guideText"] and "마음이 가는 카드 3장을 뽑으면" in a["guideText"]
                and "저장된 사주 · 양력 1967년 3월 8일 11시" in a["guideText"], a["guideText"][:120])
        check_b("기본 주제 ‘오늘의 운세’ — 질문 칸이 오늘의 운세 질문으로 채워짐 · 아래 ‘카드 뽑기’ 안내",
                a["q"] == DEFAULT_Q and a["qVis"] and "카드 3장을 뽑으면 사주와 함께 종합 해석" in a["stageHint"], (a["q"], a["stageHint"]))
        check_b("가로 넘침 0", a["hScroll"] <= 0, a["hScroll"])
        if shots:
            page.screenshot(path=os.path.join(shots, "all_draw_from_gate.png"))
        if args.all_draw_shot:
            os.makedirs(os.path.dirname(args.all_draw_shot), exist_ok=True)
            page.screenshot(path=args.all_draw_shot)
            check_b(f"함께보기 뽑기 화면 캡처 저장: {args.all_draw_shot}", os.path.exists(args.all_draw_shot), "")

        page.locator("#shuffleBtn").click()
        page.wait_for_selector("#fan .fan-card", timeout=8000)
        page.wait_for_timeout(400)
        f = page.evaluate(STATE_INFO)
        check_b("카드 뽑기 → 카드판 12장 펼침(종합 탭 · url ?tab=all 유지) · 판은 그대로 #allDrawSlot 안",
                f["fan"] == 12 and f["spreadVis"] and f["url"] == "?tab=all" and f["itab"] == "종합" and f["allDrawHost"], f)
        pick_three(page)
        r1 = page.evaluate(STATE_INFO)
        check_b("3장 뽑기 → ?tab=all ‘종합’ 유지 · 타로 단독이 아니라 사주+타로 종합 해석으로 직행(통합 풀이 단 · 자동 사주 연결)",
                r1["url"] == "?tab=all" and r1["itab"] == "종합" and r1["resultVis"] is True and r1["resultHidden"] is False
                and r1["stages"] == ["taro-s3"] and r1["allHidden"] is False and r1["tarotHidden"] is True, r1)
        check_b("종합 풀이 안내 ‘사주 계산값과 뽑은 카드 세 장을 함께 엮어’ · 카드 3장(칩 3 + 주제 칩) · 뽑기 안내 접힘",
                "사주 계산값과 뽑은 카드 세 장을 함께 엮어" in r1["aiHowto"] and len(r1["keys"]) == 4 and r1["guide"] is False, (r1["aiHowto"][:60], r1["keys"]))
        check_b("결과 상단 ‘주제 · 오늘의 운세’ 배지 보임",
                r1["topicBadge"] == "주제 · 오늘의 운세" and r1["topicBadgeVis"], r1["topicBadge"])
        check_b("옛 ‘돈·재물’ 기록은 이 결과에 섞이지 않는다", r1["bodyHasMoney"] is False and r1["bodyHasOldQ"] is False, "")
        saved = page.evaluate("""() => { const k = Object.keys(localStorage).filter(k => k.indexOf('tarot_reading_') === 0).map(k => JSON.parse(localStorage.getItem(k)));
          k.sort((a,b) => (b.ts||0)-(a.ts||0)); const n = k[0] || {}; return { n: String(n.id).indexOf('oldmoney') === 0 ? n.id : n.id, topicKey: n.topicKey, topicLabel: n.topicLabel, q: n.q, mode: n.mode, cards: (n.items||[]).length }; }""")
        check_b("새 기록: mode ask · topicKey today · topicLabel ‘오늘의 운세’ · 오늘의 운세 질문 · 카드 3장",
                saved["topicKey"] == "today" and saved["topicLabel"] == TOPIC_WORD and saved["q"] == DEFAULT_Q
                and saved["mode"] == "ask" and saved["cards"] == 3 and saved["n"] != "oldmoney", saved)
        check_b("결과 화면 가로 넘침 0", r1["hScroll"] <= 0, r1["hScroll"])
        if shots:
            page.screenshot(path=os.path.join(shots, "all_result_from_gate.png"))
        if args.all_result_shot:
            os.makedirs(os.path.dirname(args.all_result_shot), exist_ok=True)
            page.screenshot(path=args.all_result_shot)
            check_b(f"함께보기 종합 결과 캡처 저장: {args.all_result_shot}", os.path.exists(args.all_result_shot), "")

        # 새로고침해도 이번 세션에서 뽑은 그 카드 그대로(세션 표시)
        cards_before = list(r1["keys"])
        page.reload(wait_until="load"); page.wait_for_timeout(1600)
        rl = page.evaluate(STATE_INFO)
        check_b("새로고침해도 이번 세션에서 뽑은 그 카드 3장 그대로(세션 표시) — 뽑기 화면으로 되돌아가지 않음",
                rl["url"] == "?tab=all" and rl["resultVis"] is True and rl["keys"] == cards_before and rl["guide"] is False, (rl["keys"], cards_before))
        ctx.close()

        # ==================================================================
        print("--- 4. 390×844 — ② 타로에서 방금 뽑은 카드 3장 → 종합 탭으로 이동 ---")
        # ==================================================================
        ctx = new_ctx(browser, 390, 844, SEED_OLD)
        page = ctx.new_page(); attach(page)
        page.goto(base + "/", wait_until="load"); page.wait_for_timeout(1200)
        page.locator("#gateTarot").click(); page.wait_for_timeout(700)
        t = page.evaluate(STATE_INFO)
        check_b("#gateTarot → ?tab=tarot 카드 뽑기 화면 · 기본 주제 ‘오늘의 운세’ 질문이 채워짐",
                t["url"] == "?tab=tarot" and t["itab"] == "타로" and t["tarotHidden"] is False and t["shuffleVis"] is True
                and t["q"] == DEFAULT_Q and t["resultHidden"] is True, (t["url"], t["q"]))
        page.locator("#shuffleBtn").click()
        pick_three(page)
        tr = page.evaluate(STATE_INFO)
        check_b("타로 3장 뽑기 → ?tab=tarot 타로 단독 결과(타로 풀이 단 · 통합 풀이 아님) · 결과 상단 ‘주제 · 오늘의 운세’",
                tr["url"] == "?tab=tarot" and tr["resultVis"] and tr["topicBadge"] == "주제 · 오늘의 운세" and tr["topicBadgeVis"]
                and len(tr["stages"]) >= 1 and "taro-s3" not in tr["stages"]
                and "뽑은 카드 세 장의 그림과 뜻" in tr["aiHowto"], (tr["stages"], tr["topicBadge"], tr["aiHowto"][:60]))
        tarot_keys = [k for k in tr["keys"] if k != "오늘의 운세"]
        page.locator("#itabAll").click(); page.wait_for_timeout(1100)
        al = page.evaluate(STATE_INFO)
        all_keys = [k for k in al["keys"] if k != "오늘의 운세"]
        check_b("종합 탭으로 이동 → 방금 뽑은 그 카드 3장 그대로 종합 해석(?tab=all · 통합 풀이 · 사주+타로 안내) · 뽑기 안내 없음",
                al["url"] == "?tab=all" and al["itab"] == "종합" and al["resultVis"] and al["stages"] == ["taro-s3"]
                and "사주 계산값과 뽑은 카드 세 장을 함께 엮어" in al["aiHowto"] and al["guide"] is False, al)
        check_b("카드 3장이 타로 결과와 종합 결과에서 똑같다 — " + " · ".join(tarot_keys),
                len(tarot_keys) == 3 and tarot_keys == all_keys, (tarot_keys, all_keys))
        check_b("종합 결과에도 ‘주제 · 오늘의 운세’ 배지 · 옛 ‘돈·재물’ 없음",
                al["topicBadge"] == "주제 · 오늘의 운세" and al["topicBadgeVis"] and al["bodyHasMoney"] is False, al["topicBadge"])
        ctx.close()

        # ==================================================================
        print("--- 5. 390×844 — ③ 무입력 #gateSaju / #gateTarot / #gateAll 기본 주제 ‘오늘의 운세’ ---")
        # ==================================================================
        # 내 사주보기
        ctx = new_ctx(browser, 390, 844, SEED_1967)
        page = ctx.new_page(); attach(page)
        page.goto(base + "/", wait_until="load"); page.wait_for_timeout(1200)
        page.locator("#gateSaju").click(); page.wait_for_timeout(1700)
        s = page.evaluate(SAJU_INFO)
        check_b("무입력 #gateSaju → ?tab=saju · 질문 칸 ‘오늘의 운세’ 질문 · 사주 화면 위 ‘주제 · 오늘의 운세’ 배지",
                s["url"] == "?tab=saju" and s["sajuHidden"] is False and s["q"] == DEFAULT_Q and s["zoneVis"]
                and s["badge"] == "주제 · 오늘의 운세" and s["badgeVis"] and s["hasStage"], s)
        check_b("사주 풀이가 오늘의 운세 질문으로 그려진다(사주 단 · 가로 넘침 0)", s["hasStage"] and s["hScroll"] <= 0, s["hScroll"])
        if shots:
            page.screenshot(path=os.path.join(shots, "saju_default_today.png"))
        ctx.close()

        # 내 타로보기
        ctx = new_ctx(browser, 390, 844, SEED_1967)
        page = ctx.new_page(); attach(page)
        page.goto(base + "/", wait_until="load"); page.wait_for_timeout(1200)
        page.locator("#gateTarot").click(); page.wait_for_timeout(700)
        t2 = page.evaluate("""() => { const q = (document.getElementById('qInput')||{}).value||'';
          const on = [...document.querySelectorAll('.topic-btn.is-on')].map(e => e.getAttribute('data-topic') + '|' + (e.getAttribute('data-topic-label')||''));
          return { url: location.search, q, on, isOnToday: !!document.querySelector('.topic-btn.is-on[data-topic="today"]') }; }""")
        check_b("무입력 #gateTarot → ?tab=tarot · 질문 칸 ‘오늘의 운세’ 질문 · ‘오늘 운세’ 주제 칩 선택 표시",
                t2["url"] == "?tab=tarot" and t2["q"] == DEFAULT_Q and t2["isOnToday"], t2)
        page.locator("#shuffleBtn").click()
        pick_three(page)
        tr2 = page.evaluate(STATE_INFO)
        check_b("무입력 #gateTarot 뽑기 → 타로 결과 상단 ‘주제 · 오늘의 운세’ 배지",
                tr2["topicBadge"] == "주제 · 오늘의 운세" and tr2["topicBadgeVis"], tr2["topicBadge"])
        ctx.close()

        # 함께보기 (③)
        ctx = new_ctx(browser, 390, 844, SEED_1967)
        page = ctx.new_page(); attach(page)
        page.goto(base + "/", wait_until="load"); page.wait_for_timeout(1200)
        page.locator("#gateAll").click(); page.wait_for_timeout(700)
        a3 = page.evaluate(STATE_INFO)
        check_b("무입력 #gateAll → ?tab=all · 질문 칸 ‘오늘의 운세’ 질문 · 카드 3장 뽑기 화면",
                a3["url"] == "?tab=all" and a3["q"] == DEFAULT_Q and a3["allDrawHost"] and a3["shuffleVis"] and a3["resultHidden"], (a3["url"], a3["q"]))
        ctx.close()

        # ==================================================================
        print("--- 6. 390×844 — ④ 지난 기록 · ⑤ ?tab=all 직접 열기 ---")
        # ==================================================================
        ctx = new_ctx(browser, 390, 844, SEED_OLD)
        page = ctx.new_page(); attach(page)
        page.goto(base + "/", wait_until="load"); page.wait_for_timeout(1200)
        page.locator("#gateHistBtn").click(); page.wait_for_timeout(700)
        h0 = page.evaluate(HIST_INFO)
        check_b("대문 ‘지난 기록’ → 목록에 옛 ‘돈·재물’ 기록이 그대로 보임", h0["histHidden"] is False and len(h0["items"]) == 1
                and "돈·재물" in h0["items"][0] and "돈과 재물의 흐름" in h0["items"][0], h0["items"])
        page.locator("#histList .hist-item").first.click(); page.wait_for_timeout(900)
        h1 = page.evaluate(HIST_INFO)
        check_b("지난 기록 목록에서 그 기록을 누르면 → 상세 화면에 옛 ‘돈·재물’ 해석이 그대로 열림(주제 배지 포함)",
                h1["detailHidden"] is False and h1["detailVis"] and "요즘 돈과 재물의 흐름" in h1["detailText"]
                and "주제 · 돈·재물" in h1["detailText"] and "돈·재물" in h1["detailText"], h1["detailText"][:160])
        ctx.close()

        # ?tab=all 직접 열기 (세션 표시 없음) → 옛 기록이 아니라 카드 뽑기 화면
        ctx = new_ctx(browser, 390, 844, SEED_OLD)
        page = ctx.new_page(); attach(page)
        page.goto(base + "/?tab=all", wait_until="load"); page.wait_for_timeout(1000)
        d = page.evaluate(STATE_INFO)
        check_b("?tab=all 직접 열기(세션 표시 없음) → 옛 ‘돈·재물’ 해석이 아니라 카드 3장 뽑기 화면",
                d["url"] == "?tab=all" and d["itab"] == "종합" and d["resultHidden"] is True and d["allDrawHost"] is True
                and d["shuffleVis"] is True and d["bodyHasMoney"] is False and d["bodyHasOldQ"] is False, d)
        ctx.close()

        # ==================================================================
        print("--- 7. 390×844 — 다크 모드 · 세션 표시된 기록은 ?tab=all 에서 이어 보기 ---")
        # ==================================================================
        ctx = new_ctx(browser, 390, 844, SEED_OLD, dark=True, session_reading="oldmoney")
        page = ctx.new_page(); attach(page)
        page.goto(base + "/?tab=all", wait_until="load"); page.wait_for_timeout(1500)
        sd = page.evaluate(STATE_INFO)
        check_b("이번 세션에서 뽑은 카드(세션 표시 oldmoney)는 ?tab=all 에서 그대로 이어 보임(종합 해석 · 주제 배지 ‘돈·재물’)",
                sd["url"] == "?tab=all" and sd["resultVis"] is True and sd["guide"] is False and "돈·재물" in sd["topicBadge"]
                and sd["stages"] == ["taro-s3"] and sd["hScroll"] <= 0, (sd["topicBadge"], sd["stages"], sd["hScroll"]))
        ctx.close()

        # ==================================================================
        print("--- 8. 회귀 — ?mode=2027 · /saju · ?tab=tarot 카드판 ---")
        # ==================================================================
        ctx = new_ctx(browser, 390, 844, SEED_1967)
        page = ctx.new_page(); attach(page)
        page.goto(base + "/?mode=2027", wait_until="load"); page.wait_for_timeout(1500)
        ny = page.evaluate(NEWYEAR_INFO)
        check_b("?mode=2027: 2027년 운세 화면 · 통합 풀이 · AI 깊이 읽기 · 1:1 리포트 배너 그대로",
                ny["vis"] and ny["gateHidden"] and ny["intg"] and ny["ai"] and ny["banner"]
                and ny["buy"] == MAIN_URL and ny["sub"] == SUB_URL and ny["sw"] <= 0, ny)
        ctx.close()

        ctx = new_ctx(browser, 390, 844, SEED_1967)
        page = ctx.new_page(); attach(page)
        page.goto(base + "/saju", wait_until="load"); page.wait_for_timeout(900)
        shtml = page.evaluate("""() => ({ t: document.title, back: !!document.getElementById('sajuBackGate'), ver: (document.querySelector('.site-ver') || {}).textContent || '' })""")
        check_b("/saju: 열림 · ← 대문으로 · 푸터 v96.4", resp_ok(page) and "사주" in shtml["t"] and shtml["back"] and shtml["ver"].strip() == "v96.4", shtml)
        ctx.close()

        ctx = new_ctx(browser, 390, 844, SEED_1967)
        page = ctx.new_page(); attach(page)
        page.goto(base + "/?tab=tarot", wait_until="load"); page.wait_for_timeout(1200)
        tt = page.evaluate(STATE_INFO)
        check_b("?tab=tarot: 카드 뽑기 화면(#shuffleBtn·#stage 는 tarotPanel 안) · 바로 뽑지 않음 · 결과 숨김",
                tt["url"] == "?tab=tarot" and tt["itab"] == "타로" and tt["shuffleVis"] and tt["stageHost"] == "tarotPanel"
                and tt["fan"] == 0 and tt["resultHidden"] is True, (tt["stageHost"], tt["fan"]))
        ctx.close()

        check_b("콘솔 오류(console.error) 0건", len(console_errors) == 0, console_errors[:3])
        check_b("페이지 오류(pageerror) 0건", len(page_errors) == 0, page_errors[:3])

        browser.close()

    print()
    if failures:
        print(f"FAIL — {len(failures)}건 실패 (통과 {passed}건)")
        sys.exit(1)
    print(f"PASS — {passed}건 모두 통과")


def resp_ok(page):
    try:
        return page.evaluate("() => document.readyState === 'complete'")
    except Exception:
        return False


if __name__ == "__main__":
    main()
