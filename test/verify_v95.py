#!/usr/bin/env python3
"""v95 검증 — 2027년 전반 통합 풀이 · AI 통합 2027 신년사주 깊이 읽기 · 접힘 기본 펼침.

  최성민 님 요청: “2027년 운세를 통합 사주처럼 풀어 주는 게 있으면 좋겠어 · 너무 간단해 보여서 ·
  읽을 거리가 없어 보여 · 2027년 전반에 대한 해석이 있으면 좋겠어.”

  1) newyear2027.js — 2027년 전반 통합 풀이(결정론 · AI 없이 0초): 여섯 갈래 장문(총운·재물운·인연·가족운·
     일·직장·사업운·건강·컨디션운·상반기·하반기·계절별 흐름 & 핵심 실천 3가지) · 앵커 목차 · 글자 수.
     v94.2 수정(폼 숫자 잘림·10시→9시·KST 연도·조자시/야자시·용신 표기·가로 3열 600px·safe-area)은 그대로.
  2) 접힘(#nyMore) 기본 펼침 — 12달 전체 표·귀인일·5060 현실 4대 체크·개운 팁이 스크롤로 바로 보임.
  3) AI 통합 2027 신년사주 깊이 읽기 — #nyAiDeep → 기존 /api/saju (mode tarot · detail nyint · topicKey newyear)
     1회 생성 · 다섯 갈래 장문 · 캐시 · 한도/오류 폴백 · 다시 불러오기. api/saju.py 의 기존 newyear 3단 경로와
     일반 질문(v81_on) 경로는 건드리지 않는다.
  4) sw.js saju-web-v95-1 · 주요 정적 파일 프리캐시.

실행:
    python3 test/verify_v95.py [--shots /workspace/downloads/saju-v95-preview]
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
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "api"))
os.environ.pop("GEMINI_API_KEY", None)
os.environ.pop("GEMINI_API_KEY_2", None)
os.environ.pop("OPENAI_API_KEY", None)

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


NODE = find_node()
if NODE:
    os.environ.setdefault("NODE", NODE)

sw = (ROOT / "sw.js").read_text(encoding="utf-8")
idx = (ROOT / "index.html").read_text(encoding="utf-8")
saju_html = (ROOT / "saju.html").read_text(encoding="utf-8")
readme = (ROOT / "README.md").read_text(encoding="utf-8")
api_src = (ROOT / "api" / "saju.py").read_text(encoding="utf-8")
ny_js = (ROOT / "newyear2027.js").read_text(encoding="utf-8")
raw_js = (ROOT / "newyear2027-raw.js").read_text(encoding="utf-8")

# ---------------------------------------------------------------------------
# 0. 정적 — 버전 · 서비스 워커 · 통합 풀이 · AI 버튼 · 서버 분기
# ---------------------------------------------------------------------------
print("--- 0. 정적 — sw v95 · 통합 풀이 · AI 깊이 읽기 · 기존 경로 유지 ---")
check("sw.js CACHE_NAME = 'saju-web-v95-1'", "const CACHE_NAME = 'saju-web-v95-1';" in sw, sw[:200])
pre = sw[sw.find("PRECACHE_URLS"): sw.find("];", sw.find("PRECACHE_URLS"))]
for f in ["./style.css", "./app.js", "./bgm.js", "./manseryeok.js", "./astro-data.js", "./lunar-table.js",
          "./lunar-convert.js", "./newyear2027.js", "./newyear2027-raw.js", "./contents.js", "./manifest.webmanifest"]:
    check(f"sw.js 프리캐시 목록에 {f}", f"'{f}'" in pre, "")
check("index.html/saju.html 푸터 v95.1", '<span class="site-ver">v95.1</span>' in idx
      and re.search(r'<footer class="footer">.*?v95\.1', saju_html, re.S) is not None, "")
check("README v95 절 · saju-web-v95-1", "v95 — 2027년 전반 통합 풀이" in readme and "saju-web-v95-1" in readme, "")

for needle in ["function integratedOf(", "function ny95Total(", "function ny95Money(", "function ny95Love(",
               "function ny95Work(", "function ny95Health(", "function ny95Plan(", "function integratedHTML(",
               "function aiDeepHTML(", "integratedOf: integratedOf,"]:
    check(f"newyear2027.js: {needle} 있음", needle in ny_js, "")
for title in ["2027년 총운 — 올해의 큰 물줄기와 핵심 화두", "재물운 — 돈 들어오는 달과 돈 새는 달",
              "연애·인연·가족운 — 좋은 사람 올까요?", "일·직장·사업운 — 밀어붙일 때와 버틸 때",
              "건강·컨디션운 — 몸과 마음 관리 포인트", "상반기·하반기·계절별 흐름 & 핵심 실천 3가지"]:
    check(f"newyear2027.js: 제목 「{title[:26]}…」", title in ny_js, "")
for hid in ['id="ny95Integrated"', 'id="nyAiDeepSec"', 'id="nyAiDeep"', 'id="nyAiOut"', 'id="nyAiNote"',
            'data-key="', "ny95-toc", "ny95-actions"]:
    check(f"newyear2027.js HTML 조각: {hid}", hid in ny_js, "")
check("newyear2027.js: 접힘 details id=nyMore open (기본 펼침)", 'id=\\"nyMore\\" open' in ny_js or 'id="nyMore" open' in ny_js, "")
body_i = ny_js.find("function integratedOf(")
integ_src = ny_js[ny_js.find("/* ---------------- v95 — 2027년 전반 통합 풀이"): body_i]
check("통합 풀이 코드에 난수·시각 없음(결정론)", "Math.random" not in integ_src and "Date.now" not in integ_src
      and "new Date" not in integ_src, "")
check("newyear2027.js: model.integrated = integratedOf(model) · payload 에 v95 근거",
      "model.integrated = integratedOf(model);" in ny_js and "zodiac: model.zodiac || null," in ny_js
      and "familyPalaces: (model.familyPalaces || [])" in ny_js, "")
check("newyear2027.js: panelHTML 순서 months88HTML → integratedHTML → reportHTML",
      "html += months88HTML(model);" in ny_js
      and ny_js.find("html += months88HTML(model);") < ny_js.find("html += integratedHTML(model);")
      < ny_js.find("html += reportHTML(model);"), "")
check("newyear2027-raw.js: analyzeCompanion·elementPercentages 로 v95 근거 추가",
      "analyzeCompanion" in raw_js and "elementPercentages" in raw_js and "zodiac: companion ?" in raw_js
      and "daewunInfo: cur ?" in raw_js and "jobType: analysis.jobType" in raw_js, "")
check("newyear2027-raw.js: 기존 raw 필드 유지(pillarsText·sewun·monthly·good·caution·strength)",
      all(x in raw_js for x in ["pillarsText", "monthly: months.map", "good = days.good", "sewun: {", "strength: {"]), "")

# v94.2 수정 유지 표지
check("v94.2 유지: KST 연도 함수 kstYearOf · nyIsThisYear · 조자시/야자시 안내 · 용신 전체 목록",
      "function kstYearOf(ms)" in ny_js and "function nyIsThisYear(ms)" in ny_js
      and "조자시" in idx and "야자시" in idx and "ysListOf" in idx, "")
check("v94.2 유지: 대문/2027 폼 시각 24시간 · 가로 3열 기준 600px · safe-area-inset-top",
      "10시 (사시)" in idx or "hourValueOf" in idx and "600px" in idx and "safe-area-inset-top" in idx, "")

# index.html — CSS · JS
for css in [".ny95{", ".ny95-toc{", ".ny95-sec{", ".ny95-p{", ".ny95-actions{", ".ny95-ai{", ".ny95-ai__out{"]:
    check(f"index.html CSS {css}", css in idx, "")
for js in ["var NYINT_KEYS = [\"total\", \"wealth\", \"love\", \"work\", \"health\"];", "function nyAiCacheKey(",
           "function nyAiPayloadOf(", "function nyRenderAi(", "async function nyStartAiDeep(",
           'detail: "nyint"', 'mode: "tarot"', 'topicKey: "newyear"', "window.SajuFullForTarot(b, Date.now())",
           "aiStoreGet(cacheKey, NYINT_KEYS)", "aiStorePut(cacheKey, mine, NYINT_KEYS)",
           "aiCallOnce(payload)", "data-ny-ai-retry", "window.nyStartAiDeep = nyStartAiDeep"]:
    check(f"index.html JS: {js[:46]}", js in idx, "")
check("index.html: nyBindPanel 이 #nyAiDeep·다시 불러오기 연결", 'var aiDeep = el("nyAiDeep");' in idx
      and 'aiDeep.addEventListener("click"' in idx and "nyStartAiDeep(true)" in idx, "")
check("index.html: AI 깊이 읽기는 기존 api/saju 한 곳만 부른다(새 fetch 주소 없음)",
      idx.count('fetch("api/saju"') == 1 and "nyint" in idx and "/api/nyint" not in idx, "")

# api/saju.py
for needle in ["NYINT_SECTION_KEYS = [", "NYINT_MIN_CHARS = {", "NYINT_MIN_TOTAL =", "NYINT_SYSTEM_PROMPT = (",
               "NYINT_ASK_BLOCK = \"\"\"", "NYINT_FINAL_BLOCK = \"\"\"", "def _newyear_v95_block(",
               "def build_newyear_integrated_prompt(", "def generate_newyear_integrated(",
               "is_nyint = is_tarot and str(payload.get(\"detail\") or \"\").strip().lower() == \"nyint\"",
               "if is_nyint:\n        return generate_newyear_integrated("]:
    check(f"api/saju.py: {needle[:48]} 있음", needle in api_src, "")
for k in ["total", "wealth", "love", "work", "health"]:
    check(f"api/saju.py NYINT_SECTION_KEYS 에 '{k}'", f'("{k}",' in api_src[api_src.find("NYINT_SECTION_KEYS"): api_src.find("NYINT_MIN_CHARS")], "")
check("api/saju.py: 기존 newyear 3단 상수·문구 그대로(NEWYEAR_SECTION_TITLES · NEWYEAR_ASK_BLOCK · build_tarot_prompt)",
      all(x in api_src for x in ["NEWYEAR_SECTION_TITLES = {", "NEWYEAR_ASK_BLOCK = \"\"\"", "def build_tarot_prompt(payload: dict, stages: list | None = None) -> str:"]), "")
check("api/saju.py: 일반 질문 경로 v81_on 그대로", "v81_on = (not is_newyear) and (not partner) and (topic_key != \"today\")" in api_src, "")
check("api/saju.py: nyint 는 심사용 새 환경변수·키 없음", "NYINT_KEY" not in api_src and "NYINT_API" not in api_src, "")
check("api/saju.py: _newyear_block 재사용(계산값 그대로 프롬프트에)", "_newyear_block(ny)" in api_src[api_src.find("def build_newyear_integrated_prompt"): api_src.find("_TAROT_STAGES")], "")

# ---------------------------------------------------------------------------
# 1. node 감사 — 표본 4 + 격자 120 = 124 명식
# ---------------------------------------------------------------------------
print("--- 1. node 감사 — 통합 풀이 124 명식 · 결정론 · 날짜 정확성 · 모순 0 ---")
if not NODE:
    check("node 실행 파일 찾음", False, "node 없음")
    audit = {}
else:
    proc = subprocess.run([NODE, str(ROOT / "test" / "v95_audit.mjs")], cwd=str(ROOT), capture_output=True, text=True, timeout=600)
    try:
        audit = json.loads(proc.stdout)
    except Exception as exc:  # noqa: BLE001
        audit = {}
        print("  (audit stdout 오류)", exc, proc.stderr[-400:])
    check("v95_audit: 124 명식(표본 4 + 격자 120) · 744갈래 · 모순 0건",
          audit.get("charts") == 124 and audit.get("sections") == 744 and audit.get("failureCount") == 0,
          (audit.get("charts"), audit.get("sections"), audit.get("failureCount"), (audit.get("failures") or [])[:3]))
    check(f"v95_audit: 날짜 정확성 검사 {audit.get('dateChecks')}건 · 월 일치 {audit.get('monthChecks')}건",
          (audit.get("dateChecks") or 0) >= 4000 and (audit.get("monthChecks") or 0) >= 400, audit.get("dateChecks"))
    named = {n["chart"]: n for n in (audit.get("named") or [])}
    for key, min_total in (("1967-03-08 11시 남", 5500), ("1985-07-20 08시 여", 5000), ("1998-11-03 19시 여", 5000)):
        n = named.get(key)
        secs = {s["key"]: s["chars"] for s in (n or {}).get("sections", [])}
        check(f"표본 {key}: 통합 풀이 {min_total}자 이상 · 갈래마다 480자 이상 · 6갈래",
              bool(n) and n["total"] >= min_total and len(secs) == 6 and all(v >= 480 for v in secs.values()),
              str((n or {}).get("total")) + " " + str(secs))

# ---------------------------------------------------------------------------
# 2. Python 단위 — 프롬프트 · 생성 스텁(정상/보정/한도) · 기존 경로 유지
# ---------------------------------------------------------------------------
print("--- 2. api/saju.py 단위 — nyint 프롬프트 · 생성 스텁 · 기존 경로 유지 ---")
import saju as api  # noqa: E402

payload = {}
if NODE:
    pr = subprocess.run([NODE, str(ROOT / "test" / "make_nyint_payload.mjs"), "1967", "3", "8", "11", "male"],
                        cwd=str(ROOT), capture_output=True, text=True, timeout=120)
    try:
        payload = json.loads(pr.stdout)
    except Exception:  # noqa: BLE001
        payload = {}
check("시험용 payload: mode tarot · detail nyint · topicKey newyear · cards 0 · newyear(v95 근거 포함)",
      payload.get("mode") == "tarot" and payload.get("detail") == "nyint" and payload.get("topicKey") == "newyear"
      and payload.get("cards") == [] and (payload.get("newyear") or {}).get("zodiac")
      and (payload.get("newyear") or {}).get("strength"), list(payload.keys()))

prompt = api.build_newyear_integrated_prompt(payload) if payload else ""
check("프롬프트: 기존 2027 계산값 블록 + v95 통합 계산값 블록 + 다섯 갈래 지시 + JSON 템플릿",
      all(x in prompt for x in ["[2027 정미년 신년운세 — 만세력 계산값]", "[2027년 통합 계산값 — v95",
                                "1) total — 2027년 총운", "2) wealth — 재물운", "3) love — 인연·가족운",
                                "4) work — 일·직장·사업운", "5) health — 건강·컨디션운", '"key":"total"', '"key":"health"',
                                "공통 규칙", "2027 피할 함정 1개"]), len(prompt))
check("프롬프트: 계산된 달·기간·띠·좋은 날이 실제 계산값 그대로 들어 있음",
      all(x in prompt for x in ["8월 8일~9월 7일", "1월 5일~2월 3일", "천을귀인", "곁에 두면 힘이 되는 띠",
                                "거리를 둘 띠", "가족 자리(육친궁)", "일의 그릇"]), "")
check("프롬프트: 없는 날짜 금지·해요체·모순 금지 규칙 포함",
      all(x in prompt for x in ["목록에 없는 날짜를 만들면 틀린 답입니다", "해요체", "모순되지 않게", "참고용이며"]), "")
sup_old = api.build_tarot_prompt({"mode": "tarot", "topicKey": "newyear", "topicLabel": "2027 정미년 신년운세",
                                  "question": "2027년은?", "cards": [], "newyear": payload.get("newyear")}, ["mirror", "weather", "step"])
check("기존 newyear 3단 프롬프트 그대로(1) mirror — 타로 풀이 · 2027년의 마음(카드))",
      "1) mirror — 타로 풀이 · 타로가 비추는 2027년의 마음(카드)" in sup_old and "1) total — 2027년 총운" not in sup_old, "")

FIVE = [("total", "2027년 총운 — 올해의 큰 물줄기와 핵심 화두"), ("wealth", "재물운 — 돈 들어오는 달과 돈 새는 달"),
        ("love", "인연·가족운 — 좋은 사람 올까요?"), ("work", "일·직장·사업운 — 밀어붙일 때와 버틸 때"),
        ("health", "건강·컨디션운 — 몸과 마음 관리 포인트")]


def mk_paras(seed, n=3, size=210):
    out = []
    for i in range(n):
        s = f"{seed} {i + 1}문단이에요. " + ("가나다라마바사 " * (size // 7 + 1))
        out.append(s[:size])
    return out


def fake_json(keys, size=210, n=3):
    return json.dumps({"sections": [{"key": k, "paras": mk_paras(k, n, size)} for k in keys]}, ensure_ascii=False)


_orig_call = api.call_gemini
_orig_keys = api.gemini_keys
_orig_openai = api.call_openai
_seen_prompts = []


def run_gen(responses, payload_obj=None, budget=40):
    """responses: list of (text|None|Exception). call_gemini 를 차례로 응답."""
    it = iter(responses)

    def fake(prompt, deadline, system=api.SYSTEM_PROMPT, keys=None, temperature=0.68):
        _seen_prompts.append(prompt)
        r = next(it)
        if isinstance(r, Exception):
            raise r
        if r is None:
            return "", "stub", 1
        return r, "stub-model", 1

    api.call_gemini = fake
    api.gemini_keys = lambda: ["stub-key"]
    try:
        return api.generate_newyear_integrated(json.loads(json.dumps(payload_obj or payload)), time.monotonic() + budget)
    finally:
        api.call_gemini = _orig_call
        api.gemini_keys = _orig_keys


_seen_prompts.clear()
out_ok = run_gen([fake_json([k for k, _ in FIVE], 240, 3)])
check("generate_newyear_integrated(정상): 5갈래 · complete True · calls 1 · mode tarot/detail nyint",
      out_ok.get("complete") is True and len(out_ok.get("sections") or []) == 5 and out_ok.get("calls") == 1
      and out_ok.get("mode") == "tarot" and out_ok.get("detail") == "nyint", (out_ok.get("calls"), out_ok.get("missing")))
_lens = out_ok.get("lengths") or {}
check("정상: 갈래마다 NYINT_MIN_CHARS 이상 · totalChars >= NYINT_MIN_TOTAL(2600) · 제목은 서버 고정 제목",
      all(_lens.get(k, 0) >= api.NYINT_MIN_CHARS[k] for k, _ in FIVE)
      and (out_ok.get("totalChars") or 0) >= api.NYINT_MIN_TOTAL
      and [s.get("title") for s in out_ok.get("sections") or []] == [t for _, t in FIVE], (_lens, out_ok.get("totalChars")))

_seen_prompts.clear()
short = json.dumps({"sections": [{"key": k, "paras": mk_paras(k, 3, 110)} for k, _ in FIVE]}, ensure_ascii=False)
out_fix = run_gen([short, fake_json([k for k, _ in FIVE], 240, 3)])
check("보정: 첫 답이 짧으면 '다시 쓰기 — 분량 보정 (v95)' 1회 더 부름 · complete True · calls 2",
      out_fix.get("calls") == 2 and out_fix.get("complete") is True and len(_seen_prompts) == 2
      and "[다시 쓰기 — 분량 보정 (v95)]" in _seen_prompts[1], (out_fix.get("calls"), out_fix.get("complete")))

_seen_prompts.clear()
part = json.dumps({"sections": [{"key": "total", "paras": mk_paras("total", 3, 240)},
                                {"key": "wealth", "paras": mk_paras("wealth", 3, 240)}]}, ensure_ascii=False)
out_part = run_gen([part, fake_json(["love", "work", "health"], 240, 3)])
check("부분 보정: 빠진 갈래(love·work·health)만 다시 요청 · 합쳐 5갈래 complete",
      out_part.get("complete") is True and len(out_part.get("sections") or []) == 5 and out_part.get("calls") == 2
      and "love, work, health 갈래만" in _seen_prompts[1], (out_part.get("calls"), out_part.get("missing")))

_seen_prompts.clear()
out_quota = run_gen([api.GeminiError(["/gemini/429"], RuntimeError("quota"))])
check("한도(429): sections 없음 · quota True · 추가 호출 0(calls 1) · errors 기록",
      out_quota.get("quota") is True and out_quota.get("calls") == 1 and out_quota.get("sections") == []
      and bool(out_quota.get("errors")), (out_quota.get("calls"), out_quota.get("quota")))

_seen_prompts.clear()
out_bad = run_gen(["not json at all", fake_json([k for k, _ in FIVE], 240, 3)])
check("깨진 JSON: 한 번 더 받아 복구(calls 2) · complete True", out_bad.get("complete") is True
      and out_bad.get("calls") == 2 and len(out_bad.get("sections") or []) == 5, out_bad.get("calls"))

# generate() 라우팅 — nyint 는 새 길, 기존 tarot(일반·newyear 3단)는 그대로
_orig_gt = api.generate_tarot
called = {"tarot": 0}


def fake_gt(p, system, deadline):
    called["tarot"] += 1
    return {"source": "stub", "mode": "tarot", "sections": [], "months": []}


api.generate_tarot = fake_gt
api.gemini_keys = lambda: ["stub-key"]
api.call_gemini = lambda prompt, deadline, system=api.SYSTEM_PROMPT, keys=None, temperature=0.68: (
    fake_json([k for k, _ in FIVE], 240, 3), "stub-model", 1)
try:
    out_route = api.generate(json.loads(json.dumps(payload)))
    called_after_nyint = called["tarot"]
    old_pay = json.loads(json.dumps(payload))
    old_pay.pop("detail")
    out_old = api.generate(old_pay)
    gen_pay = {"mode": "tarot", "question": "이직할까요?", "topicKey": "job", "cards": [{"position": "1", "name": "완드 1", "direction": "정방향"}], "saju": {}, "today": {}}
    out_gen = api.generate(gen_pay)
finally:
    api.generate_tarot = _orig_gt
    api.call_gemini = _orig_call

check("generate(nyint) → generate_newyear_integrated 로 분기(detail nyint · 5갈래 · 기존 generate_tarot 호출 0)",
      out_route.get("detail") == "nyint" and len(out_route.get("sections") or []) == 5 and called_after_nyint == 0,
      (out_route.get("detail"), called_after_nyint, len(out_route.get("sections") or [])))
check("generate(detail 없는 tarot · newyear) → 기존 generate_tarot 경로 그대로(2회 호출)",
      called["tarot"] == 2 and out_old.get("detail") is None, called)

# ---------------------------------------------------------------------------
# 3. Playwright — 390×844 · 840×900(폴드 펼침) · 768×1024(태블릿)
# ---------------------------------------------------------------------------
try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover
    print("playwright 가 필요합니다:  pip install playwright")
    sys.exit(1)

FIXED_DEC_MS = 1798425600000   # 2026-12-28 12:00 KST
NYINT_KEYS = ["total", "wealth", "love", "work", "health"]
NYINT_TITLES = dict(FIVE)


class LocalHandler(http.server.SimpleHTTPRequestHandler):
    calls: list[dict] = []
    mode: str = "ok"          # ok | quota | error | fail2
    fail_once: int = 0

    def _json(self, obj):
        raw = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_POST(self):  # noqa: N802
        n = int(self.headers.get("Content-Length") or 0)
        body = {}
        if n:
            try:
                body = json.loads(self.rfile.read(n).decode("utf-8") or "{}")
            except Exception:  # noqa: BLE001
                body = {}
        LocalHandler.calls.append(body)
        detail = str(body.get("detail") or "")
        if detail == "nyint":
            if LocalHandler.mode == "quota":
                self._json({"source": "error", "quota": True, "mode": "tarot", "detail": "nyint", "sections": [], "months": []})
                return
            if LocalHandler.mode == "error":
                self._json({"source": "error", "mode": "tarot", "detail": "nyint", "sections": [], "months": []})
                return
            if LocalHandler.mode == "fail2" and LocalHandler.fail_once < 2:
                LocalHandler.fail_once += 1
                self._json({"source": "error", "mode": "tarot", "detail": "nyint", "sections": [], "months": []})
                return
            secs = []
            for k in NYINT_KEYS:
                paras = [f"{NYINT_TITLES[k]}의 {i + 1}번째 문단이에요. " + "가나다라마바사아자차카타 " * 16 for i in range(3)]
                secs.append({"key": k, "title": NYINT_TITLES[k], "body": "\n\n".join(paras)})
            self._json({"source": "stub", "mode": "tarot", "detail": "nyint", "sections": secs, "months": [],
                        "complete": True, "missing": [], "lengths": {k: 600 for k in NYINT_KEYS}, "totalChars": 3000})
            return
        self._json({"source": "stub", "mode": "tarot", "sections": [], "months": []})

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


SEED_1967 = {
    "tarot_birth_profile": json.dumps({"y": 1967, "m": 3, "d": 8, "h": 11, "cal": "solar", "g": "male"}),
    "saju_profile_v1": json.dumps({"v": 1, "y": 1967, "m": 3, "d": 8, "hh": 11, "mm": None, "g": "male",
                                   "cal": "solar", "leap": False, "jasi": "josi", "name": "성민"}, ensure_ascii=False),
    "saju-install-banner-hidden": "1",
}

PAGE_INFO = r"""() => {
  const out = document.getElementById('nyOut');
  const fold = document.getElementById('nyMore');
  const intg = document.getElementById('ny95Integrated');
  const cv = (e) => !!(e && (e.checkVisibility ? e.checkVisibility() : (e.offsetParent !== null && e.getBoundingClientRect().height > 0)));
  const secs = [...document.querySelectorAll('#ny95Integrated .ny95-sec')].map(s => ({
    key: s.dataset.key, chars: +s.dataset.chars, id: s.id,
    head: (s.querySelector('.ny95-sec__t') || {}).textContent || '',
    vis: cv(s), paras: s.querySelectorAll('.ny95-p').length, chips: s.querySelectorAll('.ny95-chip').length }));
  const toc = [...document.querySelectorAll('#ny95Integrated .ny95-toc__a')].map(a => a.getAttribute('href'));
  const txt = intg ? intg.innerText : '';
  return {
    sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth,
    outVis: !!(out && !out.hidden), foldOpen: !!(fold && fold.open), foldVis: cv(fold),
    monthsInFold: fold ? fold.querySelectorAll('.ny-m').length : 0,
    monthsVis: fold ? cv(fold.querySelector('.ny-m')) : false,
    movesVis: cv(document.getElementById('nyMoves')), guiinVis: cv(document.getElementById('nyGuiin')),
    checksVis: cv(document.getElementById('nyChecks')), tipVis: cv(document.getElementById('nyTip')),
    intgVis: cv(intg), secs, toc,
    totalMeta: (document.querySelector('#ny95Integrated .ny95__meta') || {}).textContent || '',
    aiBtn: (() => { const b = document.getElementById('nyAiDeep'); return b ? { text: b.textContent.trim(), vis: cv(b), disabled: b.disabled } : null; })(),
    hasOne: txt.indexOf('2027년은 정미년(丁未), 양(羊)의 해예요.') >= 0,
    hasMoneyTitle: txt.indexOf('돈 들어오는 달과 돈 새는 달') >= 0,
    hasLoveQ: txt.indexOf('좋은 사람 올까요?') >= 0,
    hasMedNote: txt.indexOf('참고용이며, 의료·투자·법률 판단을 대신하지 않습니다') >= 0,
    hasKw: txt.indexOf('올해의 키워드는') >= 0,
    actions: [...document.querySelectorAll('#ny95Plan .ny95-actions li')].map(li => li.textContent.trim().slice(0, 40)),
    overflow: [...document.querySelectorAll('#viewNewyear, #viewNewyear *')].filter(e => {
      const s = getComputedStyle(e); if (s.display === 'none' || s.visibility === 'hidden') return false;
      if (e.closest('details:not([open])') && !e.closest('summary')) return false;
      const r = e.getBoundingClientRect(); return r.width > 0 && (r.right > innerWidth + 1 || r.left < -1);
    }).map(e => (e.id || e.className || e.tagName).toString().slice(0, 40)).slice(0, 6),
    foldTextHasTerm: fold ? fold.innerText.indexOf('사주의 달은 절기 기준입니다') >= 0 : false,
  };
}"""


def init_script(seed=None, fixed_ms=None):
    date_js = ""
    if fixed_ms:
        date_js = ("""const RealDate = Date, fixedMs = %d;
        class MockDate extends RealDate { constructor(...a){ if(a.length===0) super(fixedMs); else super(...a); }
          static now(){ return fixedMs; } }
        window.Date = MockDate;""" % fixed_ms)
    seed_js = ""
    if seed:
        seed_js = "const seed = %s; for (const [k, v] of Object.entries(seed)) { try { localStorage.setItem(k, v); } catch (e) {} }" % json.dumps(seed, ensure_ascii=False)
    return "(() => { try { %s %s } catch (e) {} })();" % (date_js, seed_js)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", default=os.environ.get("V95_SHOTS", ""))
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

    def new_ctx(browser, w, h, seed=None):
        mob = w < 600
        ctx = browser.new_context(viewport={"width": w, "height": h}, locale="ko-KR", timezone_id="Asia/Seoul",
                                  device_scale_factor=2 if mob else 1, is_mobile=mob, has_touch=mob)
        ctx.add_init_script(init_script(seed, FIXED_DEC_MS))
        return ctx

    def clip_of(page, sel_from, sel_to=None, max_h=99999, to_top=True):
        """sel_from 의 위 → sel_to 의 (to_top=True 면 위, False 면 아래)까지만 잘라 캡처용 rect 를 돌려준다."""
        return page.evaluate("""([a, b, maxH, toTop]) => {
          const ea = document.querySelector(a); if (!ea) return null;
          const ra = ea.getBoundingClientRect(); const sy = window.pageYOffset || document.documentElement.scrollTop;
          let bottom = ra.bottom;
          if (b) { const eb = document.querySelector(b); if (eb) { const rb = eb.getBoundingClientRect(); bottom = toTop ? rb.top : rb.bottom; } }
          const y = Math.max(0, Math.round(sy + ra.top) - 10);
          const h = Math.min(maxH, Math.round(bottom - ra.top) + 20);
          if (h <= 20) return null;
          return { x: 0, y, width: window.innerWidth, height: h };
        }""", [sel_from, sel_to, max_h, to_top])

    with sync_playwright() as pw:
        launch_kw = {"args": ["--no-sandbox", "--disable-gpu", "--hide-scrollbars"]}
        if chrome:
            launch_kw["executable_path"] = chrome
        browser = pw.chromium.launch(**launch_kw)

        # ==================================================================
        print("--- 3-A. 2027년 운세 화면 — 접힘 기본 펼침 · 통합 풀이 6갈래 · 390/840/768 ---")
        # ==================================================================
        for (w, h, tag) in ((390, 844, "390x844"), (840, 900, "840x900"), (768, 1024, "768x1024")):
            ctx = new_ctx(browser, w, h, seed=SEED_1967)
            page = ctx.new_page(); attach(page)
            page.goto(base + "/?mode=2027", wait_until="load"); page.wait_for_timeout(1400)
            d = page.evaluate(PAGE_INFO)
            check_b(f"{tag}: 2027 화면 열림 · 가로 넘침 0", d["outVis"] and d["sw"] <= d["cw"] and not d["overflow"],
                    (d["sw"], d["cw"], d["overflow"]))
            check_b(f"{tag}: #nyMore 기본 펼침 — 12달 표·2달 전체·귀인일·4대 체크·개운 팁·절기 안내가 바로 보임",
                    d["foldOpen"] and d["foldVis"] and d["monthsInFold"] == 12 and d["monthsVis"]
                    and d["movesVis"] and d["guiinVis"] and d["checksVis"] and d["tipVis"] and d["foldTextHasTerm"],
                    (d["foldOpen"], d["monthsInFold"], d["movesVis"], d["guiinVis"], d["checksVis"], d["tipVis"]))
            keys = [s["key"] for s in d["secs"]]
            total_chars = sum(s["chars"] for s in d["secs"])
            check_b(f"{tag}: 통합 풀이 6갈래(total·money·love·work·health·plan) 모두 보임 · 총 {total_chars}자(≥5000)",
                    d["intgVis"] and keys == ["total", "money", "love", "work", "health", "plan"]
                    and all(s["vis"] and s["chars"] >= 480 and s["paras"] >= 3 and s["chips"] >= 2 for s in d["secs"])
                    and total_chars >= 5000, (keys, total_chars, [s["chars"] for s in d["secs"]]))
            check_b(f"{tag}: 앵커 목차 6개(#ny95Total…#ny95Plan) · 글자 수 표시 · 실천 3가지 목록",
                    d["toc"] == ["#ny95Total", "#ny95Money", "#ny95Love", "#ny95Work", "#ny95Health", "#ny95Plan"]
                    and "5," in d["totalMeta"] and "자" in d["totalMeta"] and len(d["actions"]) == 3, (d["toc"], d["totalMeta"]))
            check_b(f"{tag}: 통합 풀이 본문 — 총운 첫 문장·재물 제목·좋은 사람 올까요?·참고용 문구·키워드",
                    d["hasOne"] and d["hasMoneyTitle"] and d["hasLoveQ"] and d["hasMedNote"] and d["hasKw"], "")
            check_b(f"{tag}: '📜 AI 통합 2027 신년사주 깊이 읽기' 버튼 보임 · 활성",
                    bool(d["aiBtn"]) and d["aiBtn"]["vis"] and d["aiBtn"]["text"] == "📜 AI 통합 2027 신년사주 깊이 읽기"
                    and d["aiBtn"]["disabled"] is False, d["aiBtn"])
            if shots:
                if w == 390:
                    page.screenshot(path=os.path.join(shots, "mobile_2027_top.png"))
                    c1 = clip_of(page, "#ny95Integrated", "#ny95Total", max_h=5200)
                    # #ny95Total 안쪽 끝까지
                    c1b = page.evaluate("""() => {
                      const a = document.getElementById('ny95Integrated'); const b = document.getElementById('ny95Total');
                      const sy = window.pageYOffset || document.documentElement.scrollTop;
                      const ra = a.getBoundingClientRect(); const rb = b.getBoundingClientRect();
                      return { x: 0, y: Math.round(sy + ra.top) - 10, width: window.innerWidth, height: Math.min(6200, Math.round(rb.bottom - ra.top) + 24) };
                    }""")
                    if c1b:
                        page.screenshot(path=os.path.join(shots, "mobile_2027_integrated.png"), full_page=True, clip=c1b)
                    c2 = clip_of(page, "#ny88Months", "#ny95Integrated", max_h=2400)
                    if c2:
                        page.screenshot(path=os.path.join(shots, "mobile_2027_months.png"), full_page=True, clip=c2)
                    c3 = clip_of(page, "#nyAiDeepSec", None, max_h=3600)
                    if c3:
                        page.screenshot(path=os.path.join(shots, "mobile_2027_ai.png"), full_page=True, clip=c3)
                    c4 = clip_of(page, "#nyMore", "#nyChecks", max_h=2600)
                    if c4:
                        page.screenshot(path=os.path.join(shots, "mobile_2027_fold_open.png"), full_page=True, clip=c4)
                elif w == 840:
                    page.screenshot(path=os.path.join(shots, "tablet_2027.png"))
                    c = clip_of(page, "#ny95Integrated", "#ny95Total", max_h=4200)
                    if c:
                        page.screenshot(path=os.path.join(shots, "tablet_2027_integrated.png"), full_page=True, clip=c)
                else:
                    page.screenshot(path=os.path.join(shots, "tablet_768_2027.png"))
            ctx.close()

        # ==================================================================
        print("--- 3-B. AI 통합 2027 신년사주 깊이 읽기 — 클릭 → 5갈래 → 캐시 ---")
        # ==================================================================
        LocalHandler.mode = "ok"; LocalHandler.fail_once = 0; LocalHandler.calls.clear()
        console_errors.clear(); page_errors.clear()
        ctx = new_ctx(browser, 390, 844, seed=SEED_1967)
        page = ctx.new_page(); attach(page)
        page.goto(base + "/?mode=2027", wait_until="load"); page.wait_for_timeout(1400)
        page.locator("#nyAiDeep").scroll_into_view_if_needed(); page.wait_for_timeout(200)
        page.locator("#nyAiDeep").click()
        page.wait_for_selector("#nyAiOut .ny95-ai__sec", timeout=8000)
        page.wait_for_timeout(400)
        ai = page.evaluate("""() => {
          const out = document.getElementById('nyAiOut'), note = document.getElementById('nyAiNote'), btn = document.getElementById('nyAiDeep');
          const secs = [...out.querySelectorAll('.ny95-ai__sec')].map(s => ({ key: s.dataset.aiKey,
            head: (s.querySelector('.ny95-ai__h') || {}).textContent || '', paras: s.querySelectorAll('.ny95-ai__p').length,
            txt: s.innerText.slice(0, 80) }));
          return { n: secs.length, secs, outHidden: out.hidden, noteHidden: note.hidden, noteTxt: note.innerText,
            btnText: btn.textContent.trim(), btnDisabled: btn.disabled,
            nyVis: !document.getElementById('viewNewyear').hidden, sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth };
        }""")
        check_b("AI 깊이 읽기 클릭 → #nyAiOut 에 다섯 갈래(총운·재물·인연·일·건강) 카드 그려짐 · 각 3문단",
                ai["n"] == 5 and [s["key"] for s in ai["secs"]] == NYINT_KEYS
                and all(s["paras"] == 3 and s["head"].strip() for s in ai["secs"]) and not ai["outHidden"],
                (ai["n"], [s["key"] for s in ai["secs"]]))
        check_b("AI 깊이 읽기: 다섯 갈래 제목에 아이콘·제목 · 버튼 원래 문구로 복귀 · 안내 숨김 · 2027 화면 유지 · 넘침 0",
                all(s["head"].strip() for s in ai["secs"])
                and ai["btnDisabled"] is False and ai["btnText"] == "📜 AI 통합 2027 신년사주 깊이 읽기"
                and ai["noteHidden"] and ai["nyVis"] and ai["sw"] <= ai["cw"], ai["btnText"])
        check_b("AI 요청은 1회(mode tarot · detail nyint · topicKey newyear · readingYear 2027)",
                len(LocalHandler.calls) == 1 and LocalHandler.calls[0].get("mode") == "tarot"
                and LocalHandler.calls[0].get("detail") == "nyint" and LocalHandler.calls[0].get("topicKey") == "newyear"
                and LocalHandler.calls[0].get("readingYear") == 2027 and LocalHandler.calls[0].get("cards") == [],
                [(c.get("mode"), c.get("detail"), c.get("topicKey")) for c in LocalHandler.calls])
        sent = LocalHandler.calls[0] if LocalHandler.calls else {}
        ny = sent.get("newyear") or {}
        check_b("payload.newyear 에 v95 계산 근거가 실려 있다(신강약·오행 비율·십성 개수·가족 자리·귀인 띠 3단·일의 그릇·8글자)",
                (ny.get("strength") or {}).get("verdict") == "신약" and (ny.get("strength") or {}).get("supportPct") == 30
                and isinstance(ny.get("elementsPct"), dict) and (ny.get("tenGodCounts") or {}).get("재성") == 2
                and len(ny.get("familyPalaces") or []) == 4 and (ny.get("zodiac") or {}).get("good")
                and (ny.get("jobType") or {}).get("primary", {}).get("name") == "직장형"
                and "일 辛未" in (ny.get("pillarsText") or "") and (ny.get("daewunInfo") or {}).get("pillar") == "丁酉",
                {k: ny.get(k) for k in ("strength", "tenGodCounts", "pillarsText", "daewunInfo")})
        check_b("payload 에 기존 saju·birth 도 함께(같은 사주 요약 · /api/saju 그대로)",
                bool(sent.get("saju")) and ((sent.get("saju") or {}).get("yongsin") or {}).get("yongsin") == ["금", "토"]
                and bool(sent.get("birth")), (sent.get("saju") or {}).get("yongsin"))
        if shots:
            page.locator("#nyAiDeepSec").scroll_into_view_if_needed(); page.wait_for_timeout(200)
            c = clip_of(page, "#nyAiDeepSec", None, max_h=3600)
            if c:
                page.screenshot(path=os.path.join(shots, "mobile_2027_ai_result.png"), full_page=True, clip=c)
            page.locator("#nyAiOut").scroll_into_view_if_needed(); page.wait_for_timeout(200)
            page.screenshot(path=os.path.join(shots, "mobile_2027_ai_scrolled.png"))

        # 캐시 — 같은 사주면 다시 부르지 않는다
        LocalHandler.calls.clear()
        page.reload(wait_until="load"); page.wait_for_timeout(1300)
        page.locator("#nyAiDeep").scroll_into_view_if_needed(); page.locator("#nyAiDeep").click(); page.wait_for_timeout(500)
        cached = page.evaluate("() => ({ n: document.querySelectorAll('#nyAiOut .ny95-ai__sec').length, hidden: document.getElementById('nyAiOut').hidden })")
        check_b("같은 사주로 다시 눌러도 캐시(tarot_ai_store_v2)에서 바로 5갈래 복원 · 새 API 호출 0",
                cached["n"] == 5 and cached["hidden"] is False and len(LocalHandler.calls) == 0, (cached, len(LocalHandler.calls)))
        ctx.close()

        # ==================================================================
        print("--- 3-C. 한도(quota)·오류 폴백과 다시 불러오기 ---")
        # ==================================================================
        LocalHandler.mode = "quota"; LocalHandler.fail_once = 0; LocalHandler.calls.clear()
        ctx = new_ctx(browser, 390, 844, seed=SEED_1967)
        page = ctx.new_page(); attach(page)
        page.goto(base + "/?mode=2027", wait_until="load"); page.wait_for_timeout(1400)
        page.locator("#nyAiDeep").scroll_into_view_if_needed(); page.locator("#nyAiDeep").click(); page.wait_for_timeout(800)
        q = page.evaluate("""() => ({ noteHidden: document.getElementById('nyAiNote').hidden,
          note: document.getElementById('nyAiNote').innerText, retry: !!document.querySelector('[data-ny-ai-retry]'),
          outHidden: document.getElementById('nyAiOut').hidden, btnDisabled: document.getElementById('nyAiDeep').disabled,
          btnText: document.getElementById('nyAiDeep').textContent.trim() })""")
        check_b("한도(quota) 폴백: 안내(무료 AI 풀이가 잠시 쉬어 갑니다) + 다시 불러오기 버튼 · 결과칸 숨김 · 버튼 복귀",
                (not q["noteHidden"]) and "무료 AI 풀이가 잠시 쉬어 갑니다" in q["note"] and q["retry"] and q["outHidden"]
                and q["btnDisabled"] is False and q["btnText"] == "📜 AI 통합 2027 신년사주 깊이 읽기" and len(LocalHandler.calls) == 1,
                (q["note"][:60], len(LocalHandler.calls)))
        page.locator("[data-ny-ai-retry]").scroll_into_view_if_needed(); page.locator("[data-ny-ai-retry]").click(); page.wait_for_timeout(600)
        q2 = page.evaluate("() => document.querySelectorAll('#nyAiOut .ny95-ai__sec').length")
        check_b("한도여도 '다시 불러오기'를 누르면 다시 시도한다(서버 한도 해제 후라면 채워짐)", len(LocalHandler.calls) == 2, len(LocalHandler.calls))
        ctx.close()

        LocalHandler.mode = "fail2"; LocalHandler.fail_once = 0; LocalHandler.calls.clear()
        ctx = new_ctx(browser, 390, 844, seed=SEED_1967)
        page = ctx.new_page(); attach(page)
        page.goto(base + "/?mode=2027", wait_until="load"); page.wait_for_timeout(1400)
        page.locator("#nyAiDeep").scroll_into_view_if_needed()
        page.locator("#nyAiDeep").click()
        page.wait_for_selector("[data-ny-ai-retry]", timeout=9000)
        err_note = page.evaluate("() => document.getElementById('nyAiNote').innerText")
        check_b("오류 폴백: 자동 재시도 뒤에도 비면 안내 + 다시 불러오기 버튼", "다시" in err_note and len(LocalHandler.calls) == 2, (err_note[:80], len(LocalHandler.calls)))
        page.locator("[data-ny-ai-retry]").click()
        page.wait_for_selector("#nyAiOut .ny95-ai__sec", timeout=8000); page.wait_for_timeout(400)
        ok_n = page.evaluate("() => ({ n: document.querySelectorAll('#nyAiOut .ny95-ai__sec').length, noteHidden: document.getElementById('nyAiNote').hidden })")
        check_b("다시 불러오기 → 이번엔 5갈래 채워지고 안내 숨김", ok_n["n"] == 5 and ok_n["noteHidden"] and len(LocalHandler.calls) == 3,
                (ok_n, len(LocalHandler.calls)))
        ctx.close()

        real_console = [e for e in console_errors if "favicon" not in e and "503" not in e]
        check_b("콘솔 오류(console.error) 0건", len(real_console) == 0, real_console[:3])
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
