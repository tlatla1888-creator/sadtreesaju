#!/usr/bin/env python3
"""v91 검증 — /saju 요약 '2027 丁未년 한눈에'(newyear2027.js 단일 계산) + 오행 분포 지장간 설명.

정적:
  sw.js CACHE_NAME = 'saju-web-v96.2' · PRECACHE 에 './newyear2027-raw.js' · index.html/saju.html 푸터 v91 · README v91 절
  newyear2027-raw.js — buildNewYear2027Raw · summary2027CardOf · crispSentenceOf · monthReasonOf
  index.html — buildNewYear2027Raw import · window.NewYear2027Raw 가 그 함수 호출(자체 계산 없음)
  saju.html — newyear2027.js 를 app.js 모듈보다 먼저 불러옴
  app.js — renderSoloGlance 가 window.NY2027.build · summary2027CardOf 사용(따로 2027 점수 매기기 없음)
           · 만 {age}세의 해 · 환갑 · 본명년 · CTA './?mode=2027' · '🐑 2027년 1년 전체 운세 보기 →'
  contents.js — describeElements(counts, dist): 겉으로 적은 기운 / 지장간에 숨은 기운 / 가장 얇은 기운 / 비어 있는 기운
  style.css — .glance__verdict · .glance__kws · .glance__grid · .glance__dom · .glance__sig--green/yellow/red · .glance__cta

단위(node):
  test/v90_audit.mjs — 120 명식 교차 일관성 감사 회귀 (0 contradictions)
  test/v91_audit.mjs — 126 명식: 카드 문장·신호등·좋은 달/조심할 달·이유·나이·오행 설명이
                        newyear2027.js 모델과 100% 같은지 · 기신 권유 0 · 의료 문구 0 · 2026/丙午 0

브라우저(Playwright, 390×844 · 고정 시계 2026-12-26):
  ?mode=2027 로 2027 전체 운세를 열어 한 줄 총평·4대 흐름·좋은 달/조심할 달을 읽고,
  /saju 요약 카드와 100% 같은지 6 명식에서 대조 (1967-03-08 11시 · 1967-03-08 19시 · 1967-04-20 11시 ·
  1999-07-09 13시 · 1988-05-15 10시 · 1995-11-22 14시 여)
  — 한 줄 총평 글자 그대로 · 키워드 4개 그대로 · 4대 영역 첫 문장 + 신호등 그대로 · 좋은 달/조심할 달 그대로
  — 1967-03-08 11시: 좋은 달 8월 戊申 · 용신 / 11월 辛亥 · 반합 · 조심할 달 1월 辛丑 · 충 / 12월 壬子 · 충
  — 올해의 결: '만 60세의 해 · 환갑 · 본명년' · 올해의 세운 첫 행 · CTA 클릭 → ?mode=2027
  — 오행 분포: 1967-03-08 19시(겉 목1·화1·토4·금1·수1 / 지장간 목4·화3·토3·금1·수0) —
              토(土) 가장 넉넉 · 목 4개·화 3개 숨어 속이 든든 · 금 숨은 천간에도 1개뿐 가장 얇음 · 수 숨은 천간 0개
  — 가로 넘침 0 · 콘솔 오류 0 · 페이지 오류 0

실행:
    python3 test/verify_v91.py [--shots /workspace/downloads/saju-v91-preview-20261226]
환경변수 CHROME 에 크로미움 실행 파일 경로, NODE 에 node 경로를 줄 수 있다.
"""
from __future__ import annotations

import argparse
import functools
import http.server
import json
import os
import re
import shutil
import subprocess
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


def find_node():
    for cand in (os.environ.get("NODE"), "/workspace/tmpwork/node/bin/node", shutil.which("node")):
        if cand and os.path.exists(cand):
            return cand
    return None


def run_node_script(script: Path, timeout=600):
    node = find_node()
    if not node:
        return None, "node 없음"
    proc = subprocess.run([node, str(script)], cwd=str(ROOT), capture_output=True, text=True, timeout=timeout)
    return proc, proc.stderr


# ---------------------------------------------------------------------------
# 0. 정적 확인 — 버전 표기 · 단일 계산 원천
# ---------------------------------------------------------------------------
sw = (ROOT / "sw.js").read_text(encoding="utf-8")
idx = (ROOT / "index.html").read_text(encoding="utf-8")
saju_html = (ROOT / "saju.html").read_text(encoding="utf-8")
app_js = (ROOT / "app.js").read_text(encoding="utf-8")
contents_js = (ROOT / "contents.js").read_text(encoding="utf-8")
style_css = (ROOT / "style.css").read_text(encoding="utf-8")
readme = (ROOT / "README.md").read_text(encoding="utf-8")
raw_js = (ROOT / "newyear2027-raw.js").read_text(encoding="utf-8") if (ROOT / "newyear2027-raw.js").exists() else ""
ny_js = (ROOT / "newyear2027.js").read_text(encoding="utf-8")

print("--- 0. 버전 표기 (v91) · 단일 계산 원천 ---")
check("sw.js CACHE_NAME = 'saju-web-v96.2'", "const CACHE_NAME = 'saju-web-v96.2';" in sw, sw[:120])
check("sw.js PRECACHE 에 './newyear2027-raw.js'", "'./newyear2027-raw.js'" in sw, "")
check("index.html 푸터에 v96.2 표기", re.search(r"site-foot.*?v96\.2", idx) is not None, "")
check("saju.html 푸터에 v96.2 표기", re.search(r'<footer class="footer">.*?v96\.2', saju_html, re.S) is not None, "")
check("README v91 절 추가", "v91 — /saju 요약 '2027 丁未년 한눈에'" in readme and "saju-web-v94" in readme, "")
check("newyear2027-raw.js 존재 — buildNewYear2027Raw · summary2027CardOf · crispSentenceOf · monthReasonOf export",
      all(x in raw_js for x in ["export function buildNewYear2027Raw", "export function summary2027CardOf",
                                "export function crispSentenceOf", "export function monthReasonOf"]), "")
check("index.html: buildNewYear2027Raw import + window.NewYear2027Raw 가 그 함수를 호출(자체 계산 없음)",
      "import { buildNewYear2027Raw } from './newyear2027-raw.js';" in idx
      and "return buildNewYear2027Raw({ result, analysis });" in idx
      and "window.NewYear2027Raw = function (birth) {" in idx, "")
nyraw_body = idx[idx.find("window.NewYear2027Raw = function (birth) {"):]
nyraw_body = nyraw_body[:nyraw_body.find("};") + 2]
check("index.html: window.NewYear2027Raw 안에 computeSewun/computeMonthly/computeAuspiciousDays 없음(공유 함수로 위임)",
      "buildNewYear2027Raw" in nyraw_body and "computeSewun(" not in nyraw_body and "computeMonthly(" not in nyraw_body
      and "computeAuspiciousDays(" not in nyraw_body, nyraw_body[:160])
check("saju.html: newyear2027.js 를 app.js 모듈보다 먼저 불러옴",
      saju_html.find('<script src="newyear2027.js"></script>') >= 0
      and saju_html.find('<script src="newyear2027.js"></script>') < saju_html.find('<script type="module" src="app.js"></script>'), "")
check("app.js: buildNewYear2027Raw · summary2027CardOf import",
      "import { buildNewYear2027Raw, summary2027CardOf } from './newyear2027-raw.js';" in app_js, "")
check("app.js: ny2027ModelOf 가 window.NY2027.build(raw) 로 같은 문장 모델 생성",
      "window.NY2027.build(raw)" in app_js and "buildNewYear2027Raw({ result: ctx.result, analysis: ctx.analysis })" in app_js, "")

gl_start = app_js.find("function renderSoloGlance(ctx) {")
gl_end = app_js.find("/** 대운·상세 — 자세한 만세력 표", gl_start)
glance_body = app_js[gl_start:gl_end] if gl_start >= 0 and gl_end > gl_start else ""
check("app.js renderSoloGlance: summary2027CardOf(model) 사용 — 한 줄 총평 · 키워드 · 4대 영역 · 좋은 달/조심할 달",
      "summary2027CardOf(model)" in glance_body and "card.oneLine" in glance_body and "card.keywords" in glance_body
      and "card.domains" in glance_body and "card.best" in glance_body and "card.caution" in glance_body
      and "card.special" in glance_body, "")
check("app.js renderSoloGlance: 따로 2027 등급·점수를 다시 매기지 않는다 (grade === '상' · score - a.score 없음)",
      "grade === '상'" not in glance_body and "score - a.score" not in glance_body and "rolling" not in glance_body, "")
check("app.js renderSoloGlance: 4대 영역 라벨 재물 · 일·자리 · 인연 · 컨디션 은 newyear2027-raw.js 에서",
      all(x in raw_js for x in ["label: '재물'", "label: '일·자리'", "label: '인연'", "label: '컨디션'"]), "")
check("app.js: 만 {age}세의 해 · 환갑(60세) · 본명년 · 복음 표기",
      "만 ${seun.age}세의 해" in glance_body and "seun.age === 60" in glance_body and "환갑" in glance_body
      and "본명년" in glance_body and "복음" in glance_body, "")
check("app.js: CTA — '🐑 2027년 1년 전체 운세 보기 →' · href=\"./?mode=2027\" · id glance-cta",
      'id="glance-cta" href="./?mode=2027"' in glance_body and "🐑 2027년 1년 전체 운세 보기 →" in glance_body, "")
check("app.js: glance__verdict · glance__kws · glance__grid · glance__dom · glance__month · glance__cta 클래스",
      all(x in glance_body for x in ["glance__verdict", "glance__kws", "glance__kw", "glance__grid", "glance__dom",
                                     "glance__dom-k", "glance__sig", "glance__dom-t", "glance__month", "glance__cta"]), "")
check("app.js: 기존 호환 — (십성 괄호).glance__term · 연도 라벨(${yw}의 세운·${yw}의 결, v94.2 — 12월엔 2027년 새해) · 좋은 달 · 조심할 달 유지",
      "plainGod(seun.stemTenGod)} · ${plainGod(seun.branchTenGod)}<span class=\"glance__term\">(${seun.stemTenGod}·${seun.branchTenGod})</span>" in app_js
      and "${yw}의 세운" in glance_body and "${yw}의 결" in glance_body and "yearWordOf" in app_js
      and "좋은 달" in glance_body and "조심할 달" in glance_body, "")
check("app.js: 오행 분포 설명에 elementDistribution 결과(dist)를 넘김 — describeElements(counts, dist)",
      "$('elements-summary').textContent = describeElements(counts, dist);" in app_js, "")
check("contents.js describeElements: 지장간(hiddenCounts) 으로 겉/숨은 기운 구분 — '조금 아쉬운 편입니다' 제거",
      "dist && dist.hiddenCounts" in contents_js and "지장간(숨은 천간)까지 펴 보면" in contents_js
      and "가장 얇은 기운" in contents_js and "숨은 천간에는 0개" in contents_js
      and "조금 아쉬운 편입니다" not in contents_js, "")
check("style.css v91 층: .glance__verdict · .glance__kws · .glance__grid · .glance__dom · .glance__sig--green/yellow/red · .glance__cta",
      all(x in style_css for x in [".glance__verdict", ".glance__kws", ".glance__kw {", ".glance__grid", ".glance__dom {",
                                   ".glance__dom-t", ".glance__sig--green", ".glance__sig--yellow", ".glance__sig--red",
                                   ".glance__cta"]), "")
check("newyear2027.js: 이번 버전에서 문장 모델 계산 로직은 그대로 (build · panelHTML · summaryHTML 공개)",
      all(x in ny_js for x in ["function build(raw)", "window.NY2027 = {", "build: build,", "panelHTML: panelHTML,"]), "")

# ---------------------------------------------------------------------------
# 1. 단위(node) — 120 명식 교차 감사 + 126 명식 v91 감사
# ---------------------------------------------------------------------------
print("--- 1. 120 명식 교차 일관성 감사 (v90 회귀) ---")
a90_proc, a90_err = run_node_script(ROOT / "test" / "v90_audit.mjs")
a90 = {}
if a90_proc is None:
    check("v90_audit.mjs 실행 (node)", False, a90_err)
else:
    try:
        a90 = json.loads(a90_proc.stdout.strip().splitlines()[-1])
    except Exception as exc:  # noqa: BLE001
        check("v90_audit.mjs JSON 출력", False, f"{exc} / {a90_err[-300:]}")
check("v90 감사 회귀: 120 명식 · 띠 3단 모순 0 · 기신 권유 0 · 재다신약 오용 0 · 2026 잔존 0",
      a90.get("combos") == 120 and a90.get("contradictionCount") == 0, a90.get("contradictionCount"))

print("--- 2. 126 명식 v91 감사 — /saju 카드 == 2027 신년운세 모델 ---")
a91_proc, a91_err = run_node_script(ROOT / "test" / "v91_audit.mjs")
a91 = {}
if a91_proc is None:
    check("v91_audit.mjs 실행 (node)", False, a91_err)
else:
    try:
        a91 = json.loads(a91_proc.stdout.strip())
    except Exception as exc:  # noqa: BLE001
        check("v91_audit.mjs JSON 출력", False, f"{exc} / {a91_err[-300:]}")
a91_stats = a91.get("stats") or {}
check(f"v91 감사: 120 명식 + 표본 6 = {a91.get('combos')} 명식 · 모순 0건",
      a91.get("combos") == 126 and a91.get("contradictionCount") == 0, (a91.get("contradictions") or [])[:3])
check(f"4대 영역 문장이 2027 모델 원문의 첫 문장 그대로 ({a91_stats.get('domainChecks')}회) · 신호등 같음",
      a91_stats.get("domainChecks") == 126 * 4
      and not any(c.get("type", "").startswith("domain_") for c in (a91.get("contradictions") or [])), "")
check(f"좋은 달/조심할 달 = model.best/caution 과 같은 달·간지 · 이유 검증 ({a91_stats.get('monthChecks')}회)",
      a91_stats.get("monthChecks") == 126 * 4
      and not any(c.get("type", "").startswith(("month_", "reason_")) for c in (a91.get("contradictions") or [])), "")
check(f"오행 분포 설명 126 명식 — 겉/지장간 구분 · 조사 · '조금 아쉬운 편' 0 ({a91_stats.get('elementChecks')}회)",
      a91_stats.get("elementChecks") == 126
      and not any(c.get("type", "").startswith("elements_") for c in (a91.get("contradictions") or [])), "")
check(f"카드 문장 기신 권유 0 ({a91_stats.get('gisinChecks')}회) · 의료 문구 0 · 2026/丙午 0",
      not any(c.get("type") in ("gisin_recommended", "medical_claim", "stale_2026") for c in (a91.get("contradictions") or [])), "")

named = {x["chart"]: x for x in (a91_stats.get("named") or [])}
n11 = named.get("1967-03-08 11시 남") or {}
n19 = named.get("1967-03-08 19시 남") or {}
n99 = named.get("1999-07-09 13시 남") or {}
check("표본 1967-03-08 11시: 만 60세 · 본명년 · 좋은 8월 戊申 · 용신 / 11월 辛亥 · 반합 · 조심 1월 辛丑 · 충 / 12월 壬子 · 충",
      n11.get("age") == 60 and n11.get("isBenmyeong") is True
      and n11.get("best") == ["8월 戊申 · 용신", "11월 辛亥 · 반합"]
      and n11.get("caution") == ["1월 辛丑 · 충", "12월 壬子 · 충"], n11)
check("표본 1967-03-08 19시: 만 60세 · 본명년 · 좋은 8월 戊申 · 용신 / 11월 辛亥 · 반합 · 조심 1월 辛丑 · 충 / 12월 壬子 · 형",
      n19.get("age") == 60 and n19.get("isBenmyeong") is True
      and n19.get("best") == ["8월 戊申 · 용신", "11월 辛亥 · 반합"]
      and n19.get("caution") == ["1월 辛丑 · 충", "12월 壬子 · 형"], n19)
check("표본 1999-07-09 13시: 만 28세 · 본명년 아님 · 좋은 3월 癸卯 · 육합 / 11월 辛亥 · 반합 · 조심 1월 辛丑 · 충 / 4월 甲辰 · 충",
      n99.get("age") == 28 and n99.get("isBenmyeong") is False
      and n99.get("best") == ["3월 癸卯 · 육합", "11월 辛亥 · 반합"]
      and n99.get("caution") == ["1월 辛丑 · 충", "4월 甲辰 · 충"], n99)

# ---------------------------------------------------------------------------
# 2. 브라우저 검증
# ---------------------------------------------------------------------------
try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover
    print("playwright 가 필요합니다:  pip install playwright")
    sys.exit(1)

FIXED_MS = 1798242600000   # 2026-12-26 (12월 → READING_YEAR 2027)
AI_DELAY = 0.0
STEP_BODY = (
    "새로 물은 풀이가 도착했어요. 카드 세 장과 사주 여덟 글자를 함께 놓고 보면 지금은 서두르기보다 "
    "한 걸음 두고 확인하는 쪽이 맞아요.\n\n한눈에 보기\n시기 · 이번 주\n피할 것 · 충동 결정\n잡을 것 · 오늘 확인"
)
STEP_SECTIONS = {"verdict": "오늘은 한 걸음 두고 확인하는 쪽이 맞아요.",
                 "sections": [{"key": "step", "title": "타로·사주 통합 풀이", "body": STEP_BODY}]}


class LocalHandler(http.server.SimpleHTTPRequestHandler):
    delay = 0.0

    def do_POST(self):  # noqa: N802
        n = int(self.headers.get("Content-Length") or 0)
        if n:
            self.rfile.read(n)
        raw = json.dumps(STEP_SECTIONS, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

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


def seed_for(y, m, d, hh, g="male"):
    return {
        "tarot_birth_profile": json.dumps({"y": y, "m": m, "d": d, "h": hh, "cal": "solar", "g": g}),
        "saju_profile_v1": json.dumps({"v": 1, "y": y, "m": m, "d": d, "hh": hh, "mm": None, "g": g,
                                       "cal": "solar", "leap": False, "jasi": "josi", "name": "성민"}, ensure_ascii=False),
        "saju-install-banner-hidden": "1",
    }


NY_INFO = r"""() => {
  const nrm = (s) => String(s || '').replace(/\s+/g, ' ').trim();
  const hero = document.querySelector('#ny88Hero');
  const themes = [...document.querySelectorAll('#ny88Themes .ny88-theme')].map(e => {
    const sig = e.querySelector('.ny88-theme__sig');
    return {
      key: e.dataset.domain,
      signal: sig && sig.dataset ? sig.dataset.signal : '',
      sigTxt: sig ? nrm(sig.innerText) : '',
      k: nrm((e.querySelector('.ny88-theme__k') || {}).innerText),
      t: nrm((e.querySelector('.ny88-theme__t') || {}).innerText),
    };
  });
  return {
    url: location.pathname + location.search,
    heroVisible: !!hero && hero.offsetParent !== null,
    heroOne: hero ? nrm((hero.querySelector('.ny-hero__one') || {}).innerText) : '',
    themes,
    sums: [...document.querySelectorAll('#ny88Months .ny88-msum')].map(e => nrm(e.innerText)),
    months: [...document.querySelectorAll('#ny88Months .ny88-m')].map(e => ({
      m: e.dataset.month, tone: e.dataset.tone, text: nrm(e.innerText),
    })),
    overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth,
  };
}"""

NY_MODEL = r"""(args) => {
  try {
    const raw = window.NewYear2027Raw({ y: args.y, m: args.m, d: args.d, h: args.h, mi: 0, cal: 'solar', leap: false, jasi: 'josi', g: args.g });
    const model = window.NY2027.build(raw);
    const items = (model.report && model.report.items) || [];
    const work = items.find(i => i.domain === 'work') || {};
    const sig = {};
    items.forEach(i => { sig[i.domain] = { signal: i.signal, label: i.label, icon: i.icon }; });
    return {
      oneLine: model.oneLine, keywords: model.keywords,
      domains: { money: model.money, work: work.comment || '', relation: model.relation, health: model.health },
      signals: sig,
      best: model.best.map(b => ({ month: b.month, pillar: b.pillar })),
      caution: model.caution.map(c => ({ month: c.month, pillar: c.pillar })),
      age: model.age, isBenmyeong: !!model.sewun.isBenmyeong, isBogeum: !!model.sewun.isBogeum,
    };
  } catch (e) { return { error: String(e) }; }
}"""

SAJU_CARD = r"""() => {
  const nrm = (s) => String(s || '').replace(/\s+/g, ' ').trim();
  const g = document.getElementById('solo-glance');
  const ifNo = (s) => g ? g.querySelector(s) : null;
  const t = (e) => nrm(e ? e.innerText : '');
  const months = (sel) => [...g.querySelectorAll(sel)].map(e => ({
    month: e.dataset.month, pillar: e.dataset.pillar, reason: e.dataset.reason,
    text: nrm(e.innerText), cls: e.className,
  }));
  const rows = [...g.querySelectorAll('.glance__row')].map(r => ({
    label: nrm(r.querySelector('.glance__label').innerText),
    value: nrm(r.querySelector('.glance__value').innerText),
  }));
  const cta = document.getElementById('glance-cta');
  const eSum = document.getElementById('elements-summary');
  return {
    title: nrm((document.getElementById('glance-title') || {}).textContent),
    eyebrow: nrm((document.getElementById('glance-eyebrow') || {}).textContent),
    verdict: nrm((ifNo('.glance__verdict') || {}).textContent),
    kws: [...g.querySelectorAll('.glance__kw')].map(e => nrm(e.textContent)),
    domains: [...g.querySelectorAll('.glance__dom')].map(e => ({
      key: e.dataset.domain, signal: e.dataset.signal || '',
      icon: nrm((e.querySelector('.glance__dom-k i') || {}).textContent),
      label: nrm((e.querySelector('.glance__dom-k') || {}).textContent).replace(/[^\uAC00-\uD7A3·]/g, ''),
      sigTxt: nrm((e.querySelector('.glance__sig') || {}).innerText),
      text: nrm((e.querySelector('.glance__dom-t') || {}).innerText),
    })),
    rows, term: t(ifNo('.glance__term')),
    good: months('.glance__month--good'), caution: months('.glance__month--bad'),
    allMonths: g ? g.querySelectorAll('.glance__month').length : 0,
    foot: nrm((ifNo('.glance__foot') || {}).textContent),
    cta: cta ? { text: nrm(cta.textContent), href: cta.getAttribute('href') } : null,
    elSummary: nrm(eSum ? eSum.textContent : ''),
    overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth,
    scrollY: window.scrollY,
  };
}"""

EL_CARD = r"""() => {
  const nrm = (s) => String(s || '').replace(/\s+/g, ' ').trim();
  const card = document.getElementById('card-elements');
  const graph = document.getElementById('element-graph');
  const items = [...graph.querySelectorAll('.elgraph__item')].map(e => nrm(e.innerText));
  return {
    vis: !!card && card.offsetParent !== null,
    title: nrm((card.querySelector('.card__title') || {}).textContent),
    items,
    note: nrm((graph.querySelector('.elgraph__note') || {}).textContent),
    summary: nrm((document.getElementById('elements-summary') || {}).textContent),
    segs: graph.querySelectorAll('.elgraph__seg').length,
    overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth,
  };
}"""


def scroll_to_el(page, sel, offset=70):
    page.evaluate("""(args) => { const e = document.querySelector(args.sel); if(!e) return;
      const y = e.getBoundingClientRect().top + (window.pageYOffset || 0) - args.offset;
      window.scrollTo({ top: Math.max(0, y), behavior: 'instant' }); }""", {"sel": sel, "offset": offset})
    page.wait_for_timeout(400)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", default=os.environ.get("V91_SHOTS", ""))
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
    report = {"charts": []}

    def check_b(name, ok, detail=""):
        check(name, ok, detail)
        if ok:
            print(f"  ✓ {name}")

    def shot(page, name):
        if not shots:
            return
        try:
            page.screenshot(path=os.path.join(shots, name))
        except Exception as exc:  # noqa: BLE001
            print(f"  (스크린샷 실패 {name}: {exc})")

    def shot_el(page, sel, name):
        if not shots:
            return
        try:
            page.locator(sel).screenshot(path=os.path.join(shots, name))
        except Exception as exc:  # noqa: BLE001
            print(f"  (요소 스크린샷 실패 {name}: {exc})")

    def make_ctx(browser, w, h, seed):
        mob = w < 600
        ctx = browser.new_context(viewport={"width": w, "height": h}, locale="ko-KR", timezone_id="Asia/Seoul",
                                  device_scale_factor=2 if mob else 1, is_mobile=mob, has_touch=mob)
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
        })();""" % (FIXED_MS, json.dumps(seed, ensure_ascii=False)))
        return ctx

    def attach(page):
        page.on("console", lambda m: console_errors.append(m.text[:300]) if m.type == "error" else None)
        page.on("pageerror", lambda e: page_errors.append(str(e)[:300]))

    def open_ny2027(browser, y, m, d, hh, g):
        """2027 전체 운세(?mode=2027)를 열어 화면 문장과 모델을 읽는다."""
        ctx = make_ctx(browser, 390, 844, seed_for(y, m, d, hh, g))
        page = ctx.new_page()
        attach(page)
        page.goto(base + "/?mode=2027", wait_until="load")
        try:
            page.wait_for_selector("#ny88Hero .ny-hero__one", timeout=8000)
        except Exception:  # noqa: BLE001
            pass
        page.wait_for_timeout(900)
        info = page.evaluate(NY_INFO)
        model = page.evaluate(NY_MODEL, {"y": y, "m": m, "d": d, "h": hh, "g": g})
        ctx.close()
        return info, model

    def open_saju_summary(browser, y, m, d, hh, g):
        ctx = make_ctx(browser, 390, 844, seed_for(y, m, d, hh, g))
        page = ctx.new_page()
        attach(page)
        page.goto(base + "/saju?tab=summary", wait_until="load")
        page.wait_for_timeout(1500)
        return ctx, page

    def parity(tag, card, ny_info, model, y, m, d, hh, g):
        """카드 ↔ 2027 전체 운세 100% 대조."""
        ok = True
        msg = []
        if not ny_info.get("heroVisible"):
            ok = False
            msg.append("2027 hero not visible")
        if card["verdict"] != model.get("oneLine") or card["verdict"] != ny_info.get("heroOne"):
            ok = False
            msg.append(("verdict", card["verdict"][:40], (model.get("oneLine") or "")[:40], (ny_info.get("heroOne") or "")[:40]))
        check_b(f"{tag}: 한 줄 총평이 /?mode=2027 히어로 한 줄과 글자 그대로 같다", ok, msg)
        check_b(f"{tag}: 키워드 4개 === 2027 모델 keywords", card["kws"] == model.get("keywords"), (card["kws"], model.get("keywords")))

        # 4대 영역 — 2027 페이지 4대 흐름 문장이 카드 문장으로 시작 · 신호등 같은가
        themes = {t["key"]: t for t in ny_info.get("themes", [])}
        sig_domain = {"money": "money", "work": "work", "relation": "family", "health": "health"}
        dom_ok = card["domains"] and [d["key"] for d in card["domains"]] == ["money", "work", "relation", "health"]
        dom_detail = []
        for cd in card["domains"]:
            th = themes.get(cd["key"])
            md = model.get("domains", {}).get(cd["key"], "")
            sg = (model.get("signals", {}).get(sig_domain[cd["key"]]) or {})
            if not th or not md.startswith(cd["text"]) or not th["t"].startswith(cd["text"]):
                dom_ok = False
                dom_detail.append((cd["key"], cd["text"][:30], (th or {}).get("t", "")[:30]))
            if cd["signal"] != sg.get("signal") or cd["signal"] != (th or {}).get("signal"):
                dom_ok = False
                dom_detail.append(("sig", cd["key"], cd["signal"], sg.get("signal"), (th or {}).get("signal")))
            if cd["sigTxt"] and sg and cd["sigTxt"] != f"{sg.get('icon')} {sg.get('label')}":
                dom_ok = False
                dom_detail.append(("sigTxt", cd["key"], cd["sigTxt"], sg))
        check_b(f"{tag}: 4대 영역 문장이 2027 4대 흐름 첫 문장 그대로 + 신호등 같다", bool(dom_ok), dom_detail)
        check_b(f"{tag}: 4대 영역 라벨 — 💰 재물 · 💼 일·자리 · 💞 인연 · 🌿 컨디션",
                [d["icon"] for d in card["domains"]] == ["💰", "💼", "💞", "🌿"]
                and [d["label"] for d in card["domains"]] == ["재물", "일·자리", "인연", "컨디션"],
                [(d["icon"], d["label"]) for d in card["domains"]])

        # 좋은 달 · 조심할 달 — 2027 모델/화면과 같은 달·간지
        best = [(x["month"], x["pillar"]) for x in model.get("best", [])]
        caut = [(x["month"], x["pillar"]) for x in model.get("caution", [])]
        card_best = [(int(x["month"]), x["pillar"]) for x in card["good"]]
        card_caut = [(int(x["month"]), x["pillar"]) for x in card["caution"]]
        check_b(f"{tag}: 좋은 달 === 2027 model.best ({' / '.join(f'{a}월 {b}' for a, b in best)})", card_best == best, card_best)
        check_b(f"{tag}: 조심할 달 === 2027 model.caution ({' / '.join(f'{a}월 {b}' for a, b in caut)})", card_caut == caut, card_caut)
        sums = ny_info.get("sums", [])
        want_good = "·".join(f"{a}월" for a, _ in best).replace("·", " · ") if best else ""
        want_caut = "·".join(f"{a}월" for a, _ in caut).replace("·", " · ") if caut else ""
        check_b(f"{tag}: 2027 화면 '좋은 달/조심할 달' 요약과 같은 달 ({want_good} / {want_caut})",
                len(sums) == 2 and want_good in sums[0] and want_caut in sums[1], sums)
        check_b(f"{tag}: 달마다 이유 꼬리표가 있다 — 합·충·형·파·해·육합·반합 또는 용신·기신·십성",
                all(x["reason"] and x["text"].endswith(x["reason"]) for x in card["good"] + card["caution"]),
                [(x["text"], x["reason"]) for x in card["good"] + card["caution"]])

        # 나이 기준 — 만 나이 · 60세 환갑 · 본명년
        age_row = next((r for r in card["rows"] if r["label"] == "2027년 새해의 결"), None)
        age_val = age_row["value"] if age_row else ""
        exp_age = 2027 - y
        age_ok = (f"만 {exp_age}세의 해" in age_val) and (("환갑" in age_val) == (exp_age == 60)) \
            and (("본명년" in age_val) == bool(model.get("isBenmyeong")))
        check_b(f"{tag}: 2027년 새해의 결 — 만 {exp_age}세의 해" +
                (" · 환갑" if exp_age == 60 else "") + (" · 본명년" if model.get("isBenmyeong") else "") + " (기준 일치)",
                age_ok, age_val)
        check_b(f"{tag}: 첫 .glance__row 는 '2027년 새해의 세운' · 丁未년 · (십성) 작은 괄호",
                card["rows"] and card["rows"][0]["label"] == "2027년 새해의 세운" and "丁未년" in card["rows"][0]["value"]
                and card["term"].startswith("(") and card["term"].endswith(")"), (card["rows"][:1], card["term"]))
        check_b(f"{tag}: CTA — '🐑 2027년 1년 전체 운세 보기 →' · href './?mode=2027'",
                bool(card["cta"]) and card["cta"]["href"] == "./?mode=2027"
                and "2027년 1년 전체 운세 보기" in card["cta"]["text"] and "🐑" in card["cta"]["text"]
                and "→" in card["cta"]["text"], card["cta"])
        check_b(f"{tag}: 카드 안 월 칩 4개(좋은 2 · 조심 2) 초과 없음 · 가로 넘침 0",
                card["allMonths"] == len(card["good"]) + len(card["caution"]) and card["overflow"] <= 0,
                (card["allMonths"], card["overflow"]))
        report["charts"].append({
            "tag": tag, "verdict": card["verdict"], "keywords": card["kws"],
            "domains": [{"key": d["key"], "signal": d["signal"], "text": d["text"]} for d in card["domains"]],
            "good": [x["text"] for x in card["good"]], "caution": [x["text"] for x in card["caution"]],
            "ageRow": age_val, "cta": card["cta"],
        })

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else p.chromium.launch()

        # ------------------------------------------------------------------
        print("--- 3. 1967-03-08 11시 남 — /?mode=2027 ↔ /saju '2027 丁未년 한눈에' (390×844) ---")
        # ------------------------------------------------------------------
        ny11, mod11 = open_ny2027(browser, 1967, 3, 8, 11, "male")
        check_b("2027 전체 운세(?mode=2027): 히어로 한 줄 · 4대 흐름 보임 · 가로 넘침 0",
                ny11.get("heroVisible") and ny11.get("heroOne") == mod11.get("oneLine")
                and len(ny11.get("themes", [])) == 4 and ny11.get("overflow", 1) <= 0, (ny11.get("heroOne"), ny11.get("overflow")))

        ctx, page = open_saju_summary(browser, 1967, 3, 8, 11, "male")
        card = page.evaluate(SAJU_CARD)
        check_b("요약 탭: 제목 '2027 丁未년 한눈에' · 한 줄 총평 · 키워드 4개 · 4대 영역 2×2 보임",
                card["title"] == "2027 丁未년 한눈에" and card["verdict"].startswith("2027년은 책임이 실리는 한 해예요.")
                and len(card["kws"]) == 4 and len(card["domains"]) == 4, (card["title"], card["verdict"][:60], card["kws"]))
        parity("1967-03-08 11시", card, ny11, mod11, 1967, 3, 8, 11, "male")
        check_b("1967-03-08 11시: 좋은 달 '8월 戊申 · 용신' · '11월 辛亥 · 반합'",
                [x["text"] for x in card["good"]] == ["8월 戊申 · 용신", "11월 辛亥 · 반합"],
                [x["text"] for x in card["good"]])
        check_b("1967-03-08 11시: 조심할 달 '1월 辛丑 · 충' · '12월 壬子 · 충'",
                [x["text"] for x in card["caution"]] == ["1월 辛丑 · 충", "12월 壬子 · 충"],
                [x["text"] for x in card["caution"]])
        check_b("1967-03-08 11시: 2027년 새해의 결 '중 만 60세의 해환갑본명년' (만 나이 · 환갑 · 본명년)",
                "만 60세의 해" in card["rows"][1]["value"] and "환갑" in card["rows"][1]["value"]
                and "본명년" in card["rows"][1]["value"], card["rows"][1]["value"])
        check_b("1967-03-08 11시: 본명년 안내(newyear2027.js special) — '60년 만에 돌아오는 본명년'",
                "60년 만에 돌아오는 본명년" in card["foot"], card["foot"][:60])

        if shots:
            scroll_to_el(page, "#card-glance", 212)
            shot(page, "preview_v91_summary_2027.png")
            shot_el(page, "#card-glance", "preview_v91_summary_2027_full.png")
            scroll_to_el(page, "#glance-cta", 560)
            shot(page, "preview_v91_summary_2027_cta.png")
        report["primary"] = card

        # CTA 클릭 → ?mode=2027 전체 운세
        page.evaluate("() => document.getElementById('glance-cta').scrollIntoView({block:'center'})")
        page.wait_for_timeout(200)
        page.locator("#glance-cta").click()
        try:
            page.wait_for_selector("#ny88Hero .ny-hero__one", timeout=8000)
        except Exception:  # noqa: BLE001
            pass
        page.wait_for_timeout(700)
        ny_after = page.evaluate(NY_INFO)
        check_b("CTA 클릭 → ./?mode=2027: 2027 전체 운세 화면 · 한 줄 총평이 카드와 같다",
                "mode=2027" in (page.url or "") and ny_after.get("heroVisible")
                and ny_after.get("heroOne") == card["verdict"], (page.url, ny_after.get("heroOne", "")[:50]))
        ctx.close()

        # ------------------------------------------------------------------
        print("--- 4. 여러 명식 — /saju 카드 ↔ /?mode=2027 100% 일치 ---")
        # ------------------------------------------------------------------
        others = [
            (1967, 3, 8, 19, "male", "1967-03-08 19시 남", True),
            (1999, 7, 9, 13, "male", "1999-07-09 13시 남", False),
            (1988, 5, 15, 10, "male", "1988-05-15 10시 남", False),
            (1995, 11, 22, 14, "female", "1995-11-22 14시 여", False),
            (1967, 4, 20, 11, "male", "1967-04-20 11시 남", False),
        ]
        for (y, m, d, hh, g, tag, want_shot) in others:
            ny, mod = open_ny2027(browser, y, m, d, hh, g)
            ctx, page = open_saju_summary(browser, y, m, d, hh, g)
            c = page.evaluate(SAJU_CARD)
            parity(tag, c, ny, mod, y, m, d, hh, g)
            if tag == "1967-03-08 19시 남":
                check_b("1967-03-08 19시: 조심할 달 '1월 辛丑 · 충' · '12월 壬子 · 형' (간지마다 이유가 다르다)",
                        [x["text"] for x in c["caution"]] == ["1월 辛丑 · 충", "12월 壬子 · 형"],
                        [x["text"] for x in c["caution"]])
            if tag == "1999-07-09 13시 남":
                check_b("1999-07-09 13시: 만 28세의 해 — 환갑·본명년 배지 없음",
                        "만 28세의 해" in c["rows"][1]["value"] and "환갑" not in c["rows"][1]["value"]
                        and "본명년" not in c["rows"][1]["value"], c["rows"][1]["value"])
                check_b("1999-07-09 13시: 좋은 달 '3월 癸卯 · 육합' · '11월 辛亥 · 반합' · 조심할 달 '1월 辛丑 · 충' · '4월 甲辰 · 충'",
                        [x["text"] for x in c["good"]] == ["3월 癸卯 · 육합", "11월 辛亥 · 반합"]
                        and [x["text"] for x in c["caution"]] == ["1월 辛丑 · 충", "4월 甲辰 · 충"],
                        ([x["text"] for x in c["good"]], [x["text"] for x in c["caution"]]))
            if shots and want_shot:
                scroll_to_el(page, "#card-glance", 212)
                shot(page, "preview_v91_summary_2027_1967_other.png")
                shot_el(page, "#card-glance", "preview_v91_summary_2027_1967_other_full.png")
            ctx.close()

        # ------------------------------------------------------------------
        print("--- 5. 오행의 분포 — 겉으로 적은 기운 vs 지장간까지 비어 있는/가장 얇은 기운 ---")
        # ------------------------------------------------------------------
        # 1967-03-08 19시: 겉 목1·화1·토4·금1·수1 / 지장간 목4·화3·토3·금1·수0 (사용자 캡처 숫자와 같은 명식)
        ctx, page = open_saju_summary(browser, 1967, 3, 8, 19, "male")
        el = page.evaluate(EL_CARD)
        check_b("오행 막대 숫자 그대로 — 목 1개 · 화 1개 · 토 4개 · 금 1개 · 수 1개 (5칸)",
                el["vis"] and el["title"] == "오행의 분포" and el["segs"] == 5
                and any("목" in x and "1개" in x for x in el["items"])
                and any("화" in x and "1개" in x for x in el["items"])
                and any("토" in x and "4개" in x for x in el["items"])
                and any("금" in x and "1개" in x for x in el["items"])
                and any("수" in x and "1개" in x for x in el["items"]), el["items"])
        check_b("지장간 안내 — '지장간(지지 속에 숨은 천간)까지 펴면 목 4 · 화 3 · 토 3 · 금 1 · 수 0'",
                "목 4 · 화 3 · 토 3 · 금 1 · 수 0" in el["note"], el["note"][-70:])
        s19 = el["summary"]
        check_b("설명: 토(土) 가장 넉넉 · 겉으로는 목·화·금·수가 1개씩으로 적어 보임",
                "토(土)의 기운이 가장 넉넉합니다" in s19
                and "목(木)·화(火)·금(金)·수(水)의 기운이 1개씩으로 적어 보입니다" in s19, s19[:120])
        check_b("설명: 지장간까지 펴면 목(木) 4개·화(火) 3개가 숨어 '겉의 1개보다 속이 든든한 기운'",
                "지장간(숨은 천간)까지 펴 보면 목(木) 4개·화(火) 3개가 숨어 있어, 겉의 1개보다 속이 든든한 기운입니다" in s19, s19)
        check_b("설명: 금(金)은 숨은 천간에도 1개뿐이라 '가장 얇은 기운'",
                "금(金)은 숨은 천간에도 1개뿐이라 가장 얇은 기운입니다" in s19, s19)
        check_b("설명: 수(水)는 겉으로는 1개 있지만 숨은 천간에는 0개 — '기댈 뿌리가 얇은 기운'",
                "수(水)는 겉으로는 1개 있지만 숨은 천간에는 0개라 기댈 뿌리가 얇은 기운입니다" in s19, s19)
        check_b("설명: 네 기운을 뭉뚱그린 '조금 아쉬운 편입니다' 없음 · 지장간 숨은 기운 언급 있음",
                "조금 아쉬운 편입니다" not in s19 and "지장간(숨은 천간)" in s19 and "여덟 글자가 모두 채워진 사주예요" in s19, s19[-80:])
        check_b("1967-03-08 19시: 가로 넘침 0", el["overflow"] <= 0, el["overflow"])
        if shots:
            scroll_to_el(page, "#card-elements", 212)
            shot(page, "preview_v91_summary_elements.png")
            shot_el(page, "#card-elements", "preview_v91_summary_elements_full.png")
        report["elements19"] = el
        ctx.close()

        # 1967-03-08 11시: 겉 금1·수1 / 지장간 금0·수0 — '겉으로는 1개 있지만 숨은 천간에는 0개' 표현 확인
        ctx, page = open_saju_summary(browser, 1967, 3, 8, 11, "male")
        el11 = page.evaluate(EL_CARD)
        check_b("1967-03-08 11시: 지장간 금 0 · 수 0 — '금(金)·수(水)는 겉으로는 1개 있지만 숨은 천간에는 0개라 기댈 뿌리가 얇은 기운'",
                "금(金)·수(水)는 겉으로는 1개 있지만 숨은 천간에는 0개라 기댈 뿌리가 얇은 기운입니다" in el11["summary"]
                and "지장간(지지 속에 숨은 천간)까지 펴면 목 4 · 화 4 · 토 3 · 금 0 · 수 0" in el11["note"], el11["summary"])
        ctx.close()

        real_console_errors = [e for e in console_errors if "503" not in e and "501" not in e and "Failed to load resource" not in e]
        check_b("콘솔 오류(console.error) 0건", len(real_console_errors) == 0, real_console_errors[:3])
        check_b("페이지 오류(pageerror) 0건", len(page_errors) == 0, page_errors[:3])
        browser.close()

    server.shutdown()
    if shots:
        try:
            with open(os.path.join(shots, "verify_v91_report.json"), "w", encoding="utf-8") as fh:
                json.dump(report, fh, ensure_ascii=False, indent=1)
        except Exception:  # noqa: BLE001
            pass
    print()
    if failures:
        print(f"FAIL — {len(failures)}건 실패 (통과 {passed}건)")
        for f in failures:
            print("  -", f)
        sys.exit(1)
    print(f"PASS — {passed}건 모두 통과")


if __name__ == "__main__":
    main()
