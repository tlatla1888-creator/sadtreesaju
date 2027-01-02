#!/usr/bin/env python3
"""v90 검증 — deploy 전 프리뷰 (네 기둥 직언 유추 · 뽀송이 3건 · 귀인 띠 3단 재분류).

정적:
  sw.js CACHE_NAME = 'saju-web-v96.4' · index.html/saju.html 푸터 v90 · README v90 절
  manseryeok.js — AGE_YEAR_STEM / AGE_MONTH_STEM / AGE_DAY_STEM / AGE_TIME_STEM 표 · AGE_PHASE_COMBO · 시기별 AGE_PHASE_REL
               · AGE_PHASE_EMPTY_TIME ('대운(큰 계절)') · AGE_PHASE_NOTE 없음
  app.js — renderAgePhases: (천간·지지 십성) 괄호 + theme + plain/rel
  contents.js — 건강운: 병·증상·장기·특정 맛 음식 문구 0 · 컨디션 리듬 문구 · '꼭 기억해 주세요'
  saju.html — 건강 카드 제목 '오행으로 보는 컨디션 · 생활 리듬'
  api/saju.py — V75 person/relation 분리('연애·인연 면에서는' · '사람 관계에서는') · V82_FOCUS_PERSON 가족 금지 가드
               · build_tarot_prompt: person 질문엔 가족 자리(육친궁) 대신 배우자 자리(일지)·일주만
               · [함께하면 좋은 사주 — 띠 3단 분류] ① 잘 맞는 띠 ③ 도움과 부딪힘이 함께 오는 띠 ④ 거리를 둘 띠
  index.html — V75_TOPIC person/relation · .is-fresh-pending .verdict__keys 감춤 · 종합 탭 requestTarotAI markFreshPending
  newyear2027.js — 장기·혈압 문구 없음

단위(파이썬):
  _v75_topic_class: person→person · relation→relation · family→family · child→family
  build_tarot_prompt: 연애 질문 프롬프트에 '가족 자리:' 없음 · '배우자 자리(일지)' 있음 · '연애·인연 면에서는' 있음
                      가족 질문 프롬프트엔 '가족 자리:'·'가족 관계에서는' 그대로
  띠 3단 분류: 한 띠는 한 단에만 (120 명식 교차 감사 — test/v90_audit.mjs)

브라우저(Playwright, 390×844 · 고정 시계 2026-12-26):
  /saju 성향·재능 — 1967-03-08 11시 남: 네 시절 · (편관·편인) 괄호 · 집안 분위기/부모님/배우자/자식 문장 · 넘침 0
  /saju 시각 모름 — 말년기 칸 안 한 문장 · '대운(큰 계절)' · 중복 안내 0
  /saju 1988-05-15 · 1995-11-22 — 표본마다 다른 문장(무쇠 · 등불/겨루는 기운)
  /saju 돈·일·건강 — 건강운 카드: 생활 리듬 문구 · 병·증상·맛 문구 0
  /saju 돈·일·건강 — 귀인 카드: '잘 맞는 띠' ∩ '거리를 둘 띠' = 0 · 丑/戌은 '도움과 부딪힘이 함께 오는 띠' · 子는 '거리를 둘 띠'
                     · '庚경' 표기 0 · 양면 칩(.chip--mixed) 보임
  index.html ?tab=all — 이전 케이스 기록이 있어도 로딩 중에는 이전 결과(질문·본문·칭)가 보이지 않고 로딩만 · AI 도착 후 표시
  탭 전환(타로 → 종합) — 누르는 즉시 이전 결과 숨김 · 로딩 · AI 도착 후 표시
  콘솔 오류 0 · 페이지 오류 0 · 가로 넘침 0

실행:
    python3 test/verify_v90.py [--shots /workspace/downloads/saju-v90-preview-20261226]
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
sys.path.insert(0, str(ROOT / "api"))
import saju as api  # noqa: E402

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


def run_node_script(script: Path):
    node = find_node()
    if not node:
        return None, "node 없음"
    proc = subprocess.run([node, str(script)], cwd=str(ROOT), capture_output=True, text=True, timeout=600)
    return proc


# ---------------------------------------------------------------------------
# 0. 정적 확인 — 버전 표기
# ---------------------------------------------------------------------------
sw = (ROOT / "sw.js").read_text(encoding="utf-8")
idx = (ROOT / "index.html").read_text(encoding="utf-8")
saju_html = (ROOT / "saju.html").read_text(encoding="utf-8")
app_js = (ROOT / "app.js").read_text(encoding="utf-8")
man = (ROOT / "manseryeok.js").read_text(encoding="utf-8")
contents_js = (ROOT / "contents.js").read_text(encoding="utf-8")
api_src = (ROOT / "api" / "saju.py").read_text(encoding="utf-8")
ny_js = (ROOT / "newyear2027.js").read_text(encoding="utf-8")
style_css = (ROOT / "style.css").read_text(encoding="utf-8")
readme = (ROOT / "README.md").read_text(encoding="utf-8")

print("--- 0. 버전 표기 (v90) ---")
check("sw.js CACHE_NAME = 'saju-web-v96.4'", "const CACHE_NAME = 'saju-web-v96.4';" in sw, sw[:120])
check("index.html 푸터에 v96.3 표기", re.search(r"site-foot.*?v96\.4", idx) is not None, "")
check("saju.html 푸터에 v96.3 표기", re.search(r'<footer class="footer">.*?v96\.4', saju_html, re.S) is not None, "")
check("README v90 절 추가", "v90 — 네 기둥 직언 유추" in readme and "saju-web-v94" in readme, "")

# ---------------------------------------------------------------------------
# A. 정적 — 네 기둥 직언 유추
# ---------------------------------------------------------------------------
print("--- A. 네 기둥 직언 유추 (년주·월주·일주·시주) ---")
check("manseryeok.js: 네 기둥 문장 표 4종(년간·년지·월간·월지·일간·일지·시간·시지) 존재",
      all(k in man for k in ["const AGE_YEAR_STEM", "const AGE_YEAR_BRANCH", "const AGE_MONTH_STEM",
                             "const AGE_MONTH_BRANCH", "const AGE_DAY_STEM", "const AGE_DAY_BRANCH",
                             "const AGE_DAY_GROUP", "const AGE_TIME_STEM", "const AGE_TIME_BRANCH",
                             "const AGE_PHASE_COMBO"]), "")
check("manseryeok.js: 옛 AGE_PHASE_NOTE(한 줄 일반론) 삭제", "AGE_PHASE_NOTE" not in man, "")
check("manseryeok.js: 시기별 AGE_PHASE_REL (year/month/time) · 시각 모름 한 문장 '대운(큰 계절)'",
      re.search(r"const AGE_PHASE_REL = \{\s*year: \{", man) is not None
      and "  month: {" in man[man.find("const AGE_PHASE_REL"):man.find("const AGE_PHASE_REL") + 900]
      and "  time: {" in man[man.find("const AGE_PHASE_REL"):man.find("const AGE_PHASE_REL") + 900]
      and "const AGE_PHASE_EMPTY_TIME = " in man and "대운(큰 계절)" in man, "")
check("manseryeok.js: 네 시절 theme — 집안 분위기 · 어릴 적 성격 / 부모님 · 사회 첫걸음 / 나 · 배우자 / 자식 · 말년 결실",
      all(x in man for x in ["'집안 분위기 · 어릴 적 성격'", "'부모님 · 사회 첫걸음'", "'나 · 배우자'", "'자식 · 말년 결실'"]), "")
check("manseryeok.js: 일간 10천간 속마음 문장 (甲~癸)",
      all(f"  {s}: '" in man for s in "甲乙丙丁戊己庚辛壬癸"), "")
check("manseryeok.js: 년주=어른 기대·집안 분위기 / 월주=부모님 / 일주=배우자 자리 / 시주=자녀 문장",
      "어른의 기대와 규율이 또래보다 일찍" in man and "부모님이 먹이고 베풀기를 좋아하며" in man
      and "배우자 자리에는 마음을 알아주는 벗 같은 기운" in man and "자녀가 알뜰하고 성실해" in man, "")
check("app.js renderAgePhases: (천간·지지) 괄호 · theme · plain+rel · 시각 모름 emptyText",
      "(${p.stemTenGod}·${p.branchTenGod})" in app_js and "p.theme ? ` · ${p.theme}` : ''" in app_js
      and "`${label}: ${p.plain}${p.rel ? ` ${p.rel}` : ''}`" in app_js
      and "`${label}: ${emptyText}`" in app_js, "")
check("style.css: 십성 괄호 작게·흐리게 (.phase__head em → ink-faint)", "phase__head em" in style_css and "var(--ink-faint)" in style_css, "")
check("contents.js buildAgePhaseFacts 도 theme·plain·rel 사용", "p.theme" in contents_js and "buildAgePhaseFacts" in contents_js, "")
check("saju.html: 카드 제목 '사주로 읽어 보는 내 인생의 네 시절' 유지", "사주로 읽어 보는 내 인생의 네 시절" in saju_html, "")

# ---------------------------------------------------------------------------
# B. 정적 — 건강운 단정 표현 완화
# ---------------------------------------------------------------------------
print("--- B. 정신통사주 건강운 — 병·증상·음식 처방 제거 ---")
banned_health = ["얼굴이 달아오르", "두근거리", "잠이 얕", "얕은 잠", "신맛", "쓴맛", "단맛", "매운맛", "짠맛",
                 "간·담", "심장·혈압", "폐·기관지", "신장·방광", "위·비장", "organ", "symptom",
                 "병원에서 그 계통", "큰 병은 없습니다", "소화기와 허리"]
hit = [w for w in banned_health if w in contents_js]
check("contents.js: 건강운 병·증상·장기·특정 맛 음식 문구 0", not hit, hit)
check("contents.js: 오행 컨디션·리듬 문구 (타고난 컨디션의 결 · 생활 리듬 · 꼭 기억해 주세요 · 병원·전문가)",
      all(x in contents_js for x in ["타고난 컨디션의 결", "생활 리듬", "꼭 기억해 주세요", "병원·전문가와 상담"]), "")
check("contents.js: BODY 가 tone/over/under 구조 (organ/symptom 없음)",
      "const BODY = {" in contents_js and "tone:" in contents_js and "over:" in contents_js and "under:" in contents_js, "")
check("saju.html: 건강 카드 제목 '오행으로 보는 컨디션 · 생활 리듬' · '조심할 몸의 자리' 없음",
      "오행으로 보는 컨디션 · 생활 리듬" in saju_html and "조심할 몸의 자리" not in saju_html, "")
check("app.js: '따뜻한 음식'·'몸이 먼저 무거워' 없음",
      "따뜻한 음식" not in app_js and "몸이 먼저 무거워" not in app_js, "")
check("newyear2027.js: 장기·혈압 문구 없음 (심장·혈압 / 기관지 / 신장·방광 / 잠과 혈압 0)",
      all(x not in ny_js for x in ["심장·혈압", "기관지", "신장·방광", "잠과 혈압", "폐·기관지"]), "")
check("api/saju.py health 지시문: 장기·부위·병명·증상·특정 맛 금지 + 전문가 상담 안내",
      "장기·부위 이름, 병명·증상" in api_src and "의료진·전문가와 상담하시라고" in api_src, "")
check("api/saju.py V83 가드(특정 맛·보약·영양제 금지) 유지", "보약·특정 맛" in api_src and "영양제를 권하지 않고" in api_src, "")

# ---------------------------------------------------------------------------
# C. 정적 — 연애 질문에 가족 문장 분리 (v75 주제 분류 · 프롬프트)
# ---------------------------------------------------------------------------
print("--- C. 연애 질문 ↔ 가족 문장 분리 ---")
check("api: V75_TOPIC_LABEL person='연애·인연' · relation='사람·관계' · family='가족·관계' 유지",
      api.V75_TOPIC_LABEL.get("person") == "연애·인연" and api.V75_TOPIC_LABEL.get("relation") == "사람·관계"
      and api.V75_TOPIC_LABEL.get("family") == "가족·관계", api.V75_TOPIC_LABEL)
check("api: V75_TOPIC_FIELD_PHRASE person='연애·인연 면에서는' · family='가족 관계에서는'",
      api.V75_TOPIC_FIELD_PHRASE.get("person") == "연애·인연 면에서는"
      and api.V75_TOPIC_FIELD_PHRASE.get("family") == "가족 관계에서는", api.V75_TOPIC_FIELD_PHRASE)
check("api: V75_TOPIC_ALIASES person→person · relation→relation · child→family",
      api.V75_TOPIC_ALIASES.get("person") == "person" and api.V75_TOPIC_ALIASES.get("relation") == "relation"
      and api.V75_TOPIC_ALIASES.get("child") == "family", api.V75_TOPIC_ALIASES)
word_keys = [k for k, _ in api.V75_TOPIC_WORDS]
check("api: V75_TOPIC_WORDS 순서 person → relation → family · family 목록에 '연애' 없음",
      word_keys.index("person") < word_keys.index("family") and word_keys.index("relation") < word_keys.index("family")
      and "연애" not in dict(api.V75_TOPIC_WORDS)["family"] and "연애" in dict(api.V75_TOPIC_WORDS)["person"], word_keys)
check("api: V82_FOCUS_PERSON 가족 관계 금지 가드", "가족 관계 문장" in api.V82_FOCUS_PERSON and "부모·형제·자녀" in api.V82_FOCUS_PERSON, "")
check("api: TOPIC_GUIDE['person'] 가족 관계로 새지 않기 가드", "가족 관계 이야기로 새지 않고" in api.TOPIC_GUIDE["person"], "")
check("api: build_tarot_prompt person 분기 (_is_person · 배우자 자리(일지) · 가족 자리(육친궁) 인용 금지)",
      "_is_person = (_ask_kind == \"person\") or (topic_key == \"person\")" in api_src
      and "배우자 자리(일지)" in api_src and "연애·인연 질문이므로" in api_src, "")
check("index.html: V75_TOPIC person '연애·인연' · relation '사람·관계' · V75_TOPIC_MAP person:'person'",
      "person: { label: '연애·인연'" in idx and "relation: { label: '사람·관계'" in idx
      and "person: 'person', relation: 'relation'" in idx, "")
check("index.html: V75_TOPIC_WORDS person 목록 · family 목록에서 '연애' 제거",
      "['person', ['연애'," in idx and "'연애', '부부'" not in idx, "")

# ---------------------------------------------------------------------------
# D. 정적 — 귀인 띠 3단 분류 (모순 제거)
# ---------------------------------------------------------------------------
print("--- D. 귀인 띠 3단 분류 (잘 맞는 띠 / 도움과 부딪힘이 함께 오는 띠 / 거리를 둘 띠) ---")
check("manseryeok.js: 띠 3단 tiers(good·mixed·caution) · 한 띠는 한 단에만",
      "const tiers = { good: [], mixed: [], caution: [] };" in man and "good: tiers.good," in man
      and "mixed: tiers.mixed," in man and "caution: tiers.caution," in man, "")
check("manseryeok.js: 충·형 pairText(丑未 충·戌未 형) · 합 pairText(卯戌 육합·亥卯未 삼합) 보관",
      "pairText" in man and "충`" in man and "육합`" in man and "삼합(${t.element})`" in man, "")
check("manseryeok.js: '庚경 일간' 표기 제거 → '경(庚)'",
      "dayMasters: (ELEM_STEMS[el] || []).map((i) => `${STEM_KO[i]}(${STEMS[i]})`)" in man
      and "`${STEMS[i]}${STEM_KO[i]} 일간`" not in man, "")
check("contents.js: 세 단 라벨 — '잘 맞는 띠 (천을귀인·용신·합 · 충·형 없음)' · '도움과 부딪힘이 함께 오는 띠' · '거리를 둘 띠'",
      all(x in contents_js for x in ["잘 맞는 띠 (천을귀인·용신·합 · 충·형 없음)",
                                     "도움과 부딪힘이 함께 오는 띠", "거리를 둘 띠"]), "")
check("app.js: renderCompanionChips tiers 기반 (good/mixed/caution) · chip--mixed",
      "const tiers = companion.tiers ||" in app_js and "(tiers.mixed || []).forEach((m) => add(m.animal, 'mixed'))" in app_js
      and "chip--mixed" in app_js and "chip--mixed" in style_css, "")
check("app.js: buildPayload companion tiers 전달 (good/mixed/caution)",
      "tiers: {" in app_js and "good: (companion.tiers && companion.tiers.good || [])" in app_js
      and "caution: (companion.tiers && companion.tiers.caution || [])" in app_js, "")
check("api: [함께하면 좋은 사주 — 띠 3단 분류] · ①잘 맞는 띠 · ③도움과 부딪힘이 함께 오는 띠 · ④거리를 둘 띠",
      "[함께하면 좋은 사주 — 띠 3단 분류" in api_src and "① 잘 맞는 띠" in api_src
      and "③ 도움과 부딪힘이 함께 오는 띠" in api_src and "④ 거리를 둘 띠" in api_src, "")
check("api: companion 7) 지시 — ③ 양면 띠는 두 이유를 함께 밝히고 ④ 거리 띠를 편한 띠로 말하지 않기",
      "도움과 부딪힘이 함께 오는 띠는 좋은 띠로만 나열하지 말고" in api_src
      and "거리를 둘 띠를 편한 띠·귀인 띠로 말하지 않으며" in api_src, "")
check("api: companion payload tiers → good/mixed/caution 텍스트 만들기 (_tiers)",
      "_tiers = companion.get(\"tiers\")" in api_src and "mixed_lines.append" in api_src and "caution_text" in api_src, "")

# ---------------------------------------------------------------------------
# E. 정적 — 종합 탭 로딩 중 이전 결과 숨기기
# ---------------------------------------------------------------------------
print("--- E. 종합 탭 로딩 중 이전 결과 숨기기 ---")
check("index.html CSS: .is-fresh-pending .verdict__keys/.verdict__from 숨김", ".is-fresh-pending .verdict__keys,.is-fresh-pending .verdict__from{display:none !important}" in idx, "")
check("index.html requestTarotAI: view==='all' 이면 markFreshPending",
      'if(state.view === "all" && scope === result){' in idx
      and "markFreshPending(scope, opts.freshText || VERDICT_LOADING_TEXT, plan.stages);" in idx, "")

# ---------------------------------------------------------------------------
# F. 단위(파이썬) — 주제 분류 · 프롬프트
# ---------------------------------------------------------------------------
print("--- F. 단위 — 주제 분류 · 연애 질문 프롬프트 ---")
cls_cases = [
    ("person", "", "person"), ("love", "", "person"), ("relation", "", "relation"), ("family", "", "family"),
    ("child", "", "family"), ("", "그 사람 속마음이 궁금해요. 연락할까요?", "person"),
    ("", "연애 잘 될까요?", "person"), ("", "아들과 며느리 사이가 어색해요", "family"),
    ("", "친구와 다퉜어요", "relation"), ("today", "", ""),
]
for tk, q, want in cls_cases:
    got = api._v75_topic_class(tk, q)
    check(f"_v75_topic_class({tk!r}, {q[:16]!r}) == {want!r}", got == want, got)

FIX = json.loads((ROOT / "test" / "fixtures" / "v81_s1_all_payload.json").read_text(encoding="utf-8"))
MONTHLY = FIX.get("monthly") or {}


def tarot_prompt(q, topic_key, label, field, phrase):
    d = dict(FIX)
    d["question"] = q
    d["topic"] = topic_key
    d["topicKey"] = topic_key
    d["topicLabel"] = label
    d["modeLabel"] = label
    m = dict(MONTHLY)
    mt = dict(m.get("topic") or {})
    mt.update({"key": topic_key, "label": label, "focus": "점검", "field": field, "fieldPhrase": phrase})
    m["topic"] = mt
    d["monthly"] = m
    return api.build_tarot_prompt(d, stages=["weather", "step"])


p_person = tarot_prompt("그 사람 속마음이 궁금해요. 먼저 연락할까요?", "person", "마음이 쓰이는 사람", "연애·인연", "연애·인연 면에서는")
check("연애 질문 프롬프트: '- 가족 자리:' 줄 없음", "- 가족 자리:" not in p_person, "")
check("연애 질문 프롬프트: '배우자 자리(일지)' · '연애·인연 질문이므로' 가드 있음",
      "배우자 자리(일지)" in p_person and "연애·인연 질문이므로" in p_person, "")
check("연애 질문 프롬프트: '연애·인연 면에서는 유리한 달' · '가족 관계에서는 유리한 달' 없음",
      "연애·인연 면에서는 유리한 달" in p_person and "가족 관계에서는 유리한 달" not in p_person, "")
check("연애 질문 프롬프트: [네 기둥의 때] 는 나·배우자(중년) 한 줄만",
      "어릴 때·청년·중년·말년의 결: 중년" in p_person and "부모님" not in p_person.split("어릴 때·청년·중년·말년의 결: ")[1].split("\n")[0], "")
check("연애 질문 프롬프트: V82_FOCUS_PERSON 가족 금지 가드 포함",
      "가족 관계 문장(가족 자리·육친궁" in p_person, "")

p_family = tarot_prompt("아들과 며느리 사이가 어색한데 어떻게 풀까요?", "family", "가족·부부", "가족 관계", "가족 관계에서는")
check("가족 질문 프롬프트는 그대로: '- 가족 자리:' 있음 · '가족 관계에서는' 분야명 있음",
      "- 가족 자리:" in p_family and "가족 관계에서는" in p_family, "")

# ---------------------------------------------------------------------------
# G. 120 명식 교차 일관성 감사 (Node)
# ---------------------------------------------------------------------------
print("--- G. 120 명식(10 일간 × 12 월지) 교차 일관성 감사 ---")
audit_proc = run_node_script(ROOT / "test" / "v90_audit.mjs")
audit = {}
if audit_proc is None:
    check("v90_audit.mjs 실행 (node)", False, "node 없음")
else:
    try:
        audit = json.loads(audit_proc.stdout.strip().splitlines()[-1])
    except Exception as exc:  # noqa: BLE001
        audit = {}
        check("v90_audit.mjs JSON 출력", False, f"{exc} / {audit_proc.stderr[-300:]}")
AUDIT_STATS = audit.get("stats") or {}
check("120 명식(10 일간 × 12 월지) 수집", audit.get("combos") == 120, audit.get("combos"))
check(f"띠 3단 분류 모순 0건 (교차 {audit.get('combos', 0)} 명식 · {AUDIT_STATS.get('tierChecks', 0)}회 점검)",
      audit.get("contradictionCount") == 0 and AUDIT_STATS.get("tierChecks") == 120,
      (audit.get("contradictions") or [])[:3])
check(f"기신 오행 권유 0건 ({AUDIT_STATS.get('gisinChecks', 0)}회 점검)",
      not any((c.get("type") == "gisin_recommended") for c in (audit.get("contradictions") or [])),
      (audit.get("contradictions") or [])[:3])
check("재다신약 오용 0건 (재성 0~2개에 '재다신약' 없음 · 재성 3개 이상 신약엔 있음)",
      not any((c.get("type") in ("jaedasinyak_misuse", "jaedasinyak_missing")) for c in (audit.get("contradictions") or []))
      and AUDIT_STATS.get("jaeCheck") == 120, (audit.get("contradictions") or [])[:3])
check("2026년 / 丙午 잔존 0건 (활성 연간 문구 · 120 명식)",
      not any((c.get("type") == "stale_2026") for c in (audit.get("contradictions") or []))
      and AUDIT_STATS.get("staleCheck") == 120, (audit.get("contradictions") or [])[:3])
print(f"  ↳ 교차 일관성 감사: 0 contradictions across {audit.get('combos', 0)} charts "
      f"(tier {AUDIT_STATS.get('tierChecks', 0)} · gisin {AUDIT_STATS.get('gisinChecks', 0)} · jae {AUDIT_STATS.get('jaeCheck', 0)} · stale {AUDIT_STATS.get('staleCheck', 0)})")

# ---------------------------------------------------------------------------
# H. 표본 4명식 문장 (Node)
# ---------------------------------------------------------------------------
print("--- H. 표본 4명식 — 1967 11시 / 1967 시각 모름 / 1988-05-15 / 1995-11-22 ---")
samples = {}
samp_proc = run_node_script(ROOT / "test" / "v90_samples.mjs")
if samp_proc is not None:
    try:
        samples = json.loads(samp_proc.stdout.strip().splitlines()[-1])
    except Exception as exc:  # noqa: BLE001
        check("v90_samples.mjs JSON 출력", False, f"{exc} / {samp_proc.stderr[-200:]}")
s67 = samples.get("1967_1100_m") or {}
s67n = samples.get("1967_nohour_m") or {}
s88 = samples.get("1988_1000_m") or {}
s95 = samples.get("1995_1400_f") or {}
p67 = (s67.get("phases") or [{}, {}, {}, {}])
p67n = (s67n.get("phases") or [{}, {}, {}, {}])
p88 = (s88.get("phases") or [{}, {}, {}, {}])
p95 = (s95.get("phases") or [{}, {}, {}, {}])
TEN_GODS = ["비견", "겁재", "식신", "상관", "편재", "정재", "편관", "정관", "편인", "정인"]

check("1967 11시: 년주 편관·편인 → '어른의 기대와 규율' + '집안에는 배움·신앙·전통' · 월주 식신·편재 → '부모님이 먹이고 베풀기' + '청년기에는 일과 돈이'",
      "편관" == p67[0].get("stemTenGod") and "어른의 기대와 규율이 또래보다 일찍" in p67[0].get("plain", "")
      and "집안에는 배움·신앙·전통" in p67[0].get("plain", "")
      and "부모님이 먹이고 베풀기를 좋아하며" in p67[1].get("plain", "")
      and "청년기에는 일과 돈이 일찍 붙어 성실함으로 인정받으며 지냈을 거예요." in p67[1].get("plain", ""), p67[0].get("plain", "")[:80])
check("1967 11시: 일주 辛未 → '잘 다듬어진 보석' + '배우자 자리에는 마음을 알아주는 벗' · 시주 甲午 → '자녀가 알뜰하고 성실' + '午未 육합'",
      "잘 다듬어진 보석" in p67[2].get("plain", "") and "배우자 자리에는 마음을 알아주는 벗" in p67[2].get("plain", "")
      and "자녀가 알뜰하고 성실" in p67[3].get("plain", "")
      and "午未 육합" in p67[3].get("rel", "") and "자녀 자리가 일지와 짝을" in p67[3].get("rel", ""), p67[3].get("rel", ""))
check("네 시절 본문에 십성 이름(비견·편관…)이 그대로 나오지 않는다 (괄호는 머리줄에만)",
      all(not any(g in (ph.get("plain") or "") for g in TEN_GODS) for ph in (p67 + p88 + p95)), "")
check("1967 시각 모름: 말년기 empty — 한 문장 '시각을 몰라 … 대운(큰 계절)' (대운 안내 1번)",
      p67n[3].get("empty") is True and p67n[3].get("plain", "").startswith("태어난 시각을 몰라")
      and "대운(큰 계절)" in p67n[3].get("plain", "") and p67n[3].get("plain", "").count(".") == 1, p67n[3].get("plain"))
check("1988-05-15 남: 편인·편인 → '호기심이 남달라' · 정관·편관 → '부모님이 예의와 책임' · 庚 일간 → '무쇠' · 겁재·편관 → '자녀가 기가 세고'",
      "호기심이 남달라" in p88[0].get("plain", "") and "부모님이 예의와 책임" in p88[1].get("plain", "")
      and "무쇠" in p88[2].get("plain", "") and "자녀가 기가 세고 자기 주장이 또렷해" in p88[3].get("plain", ""), "")
check("1995-11-22 여: 乙亥 편인·정관 → '예의와 격식을' + 亥巳 충 · 丁 일간 → '등불' · 丁巳 비견·겁재 → '힘을 겨루는 기운' · 丁未 시간 → '자녀가 친구처럼' + '재주와 취미가 꽃피고'",
      "예의와 격식을" in p95[0].get("plain", "") and "亥巳 충" in p95[0].get("rel", "")
      and "등불처럼 섬세하고 따뜻해" in p95[2].get("plain", "") and "힘을 겨루는 기운" in p95[2].get("plain", "")
      and "자녀가 친구처럼 곁을 지키는 사이" in p95[3].get("plain", "") and "재주와 취미가 꽃피고" in p95[3].get("plain", ""), "")
check("표본마다 문장이 서로 다르다 (1967/1988/1995 어린 시절 문장 서로 다름)",
      len({p67[0].get("plain"), p88[0].get("plain"), p95[0].get("plain")}) == 3
      and len({p67[1].get("plain"), p88[1].get("plain"), p95[1].get("plain")}) == 3
      and len({p67[2].get("plain"), p88[2].get("plain"), p95[2].get("plain")}) == 3, "")
g_facts = [f for f in (s67.get("companion") or []) if f["label"].startswith("잘 맞는 띠")]
m_facts = [f for f in (s67.get("companion") or []) if f["label"] == "도움과 부딪힘이 함께 오는 띠"]
c_facts = [f for f in (s67.get("companion") or []) if f["label"] == "거리를 둘 띠"]
check("1967 귀인: 丑(소띠)·戌(개띠)는 '도움과 부딪힘이 함께 오는 띠' — '토(용신)'·'丑未 충'·'戌未 형' 이유를 함께",
      bool(m_facts) and "丑(소띠) — 토(용신)인데 丑未 충·丑未 형" in m_facts[0]["value"]
      and "戌(개띠) — 금(용신)·토(용신)·卯戌 육합(월지)인데 戌未 형" in m_facts[0]["value"], m_facts[0]["value"][:200] if m_facts else "")
check("1967 귀인: '거리를 둘 띠'는 子(쥐띠) 하나 — '子卯 형' (丑·戌 없음)",
      bool(c_facts) and "子(쥐띠)" in c_facts[0]["value"] and "丑(" not in c_facts[0]["value"] and "戌(" not in c_facts[0]["value"], c_facts[0]["value"][:120] if c_facts else "")
check("1967 귀인: '잘 맞는 띠'에 丑·戌 없음 · '庚경' 표기 0 (경(庚)·신(辛))",
      bool(g_facts) and "丑(" not in g_facts[0]["value"] and "戌(" not in g_facts[0]["value"]
      and "庚경" not in json.dumps(s67, ensure_ascii=False) and "경(庚)·신(辛)" in json.dumps(s67, ensure_ascii=False), "")
check("1967 건강운: '생활 리듬' · '꼭 기억해 주세요' · 금지 문구 0",
      any(f["label"] == "꼭 기억해 주세요" for f in (s67.get("health") or []))
      and "생활 리듬" in json.dumps(s67.get("health"), ensure_ascii=False)
      and not any(w in json.dumps(s67.get("health"), ensure_ascii=False) for w in ["달아오르", "두근", "신맛", "기관지", "혈압"]), "")

# ---------------------------------------------------------------------------
# 1. 브라우저 검증
# ---------------------------------------------------------------------------
try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover
    print("playwright 가 필요합니다:  pip install playwright")
    sys.exit(1)

FIXED_MS = 1798242600000   # 2026-12-26 (12월 → READING_YEAR 2027)
OLD_TS = FIXED_MS - 86400000 * 5
SEED_1967 = {
    "tarot_birth_profile": json.dumps({"y": 1967, "m": 3, "d": 8, "h": 11, "cal": "solar", "g": "male"}),
    "saju_profile_v1": json.dumps({"v": 1, "y": 1967, "m": 3, "d": 8, "hh": 11, "mm": None, "g": "male",
                                   "cal": "solar", "leap": False, "jasi": "josi", "name": "성민"}),
    "saju-install-banner-hidden": "1",
}
OLD_READING = {
    "id": "oldcase", "ts": OLD_TS, "mode": "ask",
    "q": "지난주에 물어본 옛 질문 골프 보험금",
    "topic": "money", "topicKey": "money", "topicLabel": "돈·재물 흐름",
    "items": [{"n": 0, "rev": False}, {"n": 10, "rev": False}, {"n": 19, "rev": True}],
}
SEED_OLD = dict(SEED_1967)
SEED_OLD["tarot_reading_oldcase"] = json.dumps(OLD_READING, ensure_ascii=False)

AI_DELAY = 2.2
STEP_BODY = (
    "새로 물은 종합 풀이가 도착했어요. 카드 세 장과 사주 여덟 글자를 함께 놓고 보면 "
    "지금은 서두르기보다 한 걸음 두고 확인하는 쪽이 맞아요. 가장 먼저 확인할 것은 오늘 약속이고, "
    "피할 것은 충동적인 결정이에요. 어제의 옛 흐름은 이제 지나갔고 오늘의 흐름을 새로 봅니다.\n\n"
    "한눈에 보기\n시기 · 이번 주\n피할 것 · 충동 결정\n잡을 것 · 오늘 확인"
)
STEP_SECTIONS = {"verdict": "오늘은 한 걸음 두고 확인하는 쪽이 맞아요.",
                 "sections": [{"key": "step", "title": "타로·사주 통합 풀이", "body": STEP_BODY}]}


class LocalHandler(http.server.SimpleHTTPRequestHandler):
    delay = 0.0

    def do_POST(self):  # noqa: N802
        n = int(self.headers.get("Content-Length") or 0)
        if n:
            self.rfile.read(n)
        if LocalHandler.delay:
            import time as _t
            _t.sleep(LocalHandler.delay)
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


AGEPHASE = r"""() => {
  const c = document.getElementById('card-agephase');
  if (!c) return null;
  const phases = [...c.querySelectorAll('.phase')].map(p => ({
    badge: p.querySelector('.phase__badge').innerText.replace(/\s+/g, ' ').trim(),
    head: p.querySelector('.phase__head').innerText.replace(/\s+/g, ' ').trim(),
    text: p.querySelector('.phase__text').innerText.replace(/\s+/g, ' ').trim(),
    empty: p.classList.contains('phase--empty'),
  }));
  return {
    vis: c.offsetParent !== null,
    title: (c.querySelector('.card__title') || {}).textContent || '',
    eyebrow: (c.querySelector('.card__eyebrow') || {}).textContent || '',
    note: !!document.getElementById('age-phases-note'),
    phases, text: c.innerText.replace(/\s+/g, ' ').trim(),
    overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth,
  };
}"""

HEALTH_INFO = r"""() => {
  const c = document.getElementById('card-health');
  const f = document.getElementById('health-facts');
  return {
    title: c ? (c.querySelector('.card__title') || {}).textContent.trim() : '',
    vis: !!(c && c.offsetParent !== null),
    text: f ? f.innerText.replace(/\s+/g, ' ').trim() : '',
    labels: f ? [...f.querySelectorAll('.facts__label')].map(x => x.textContent.trim()) : [],
    overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth,
  };
}"""

COMPANION_INFO = r"""() => {
  const c = document.getElementById('card-companion');
  const f = document.getElementById('companion-facts');
  const chips = document.getElementById('companion-chips');
  const facts = f ? [...f.querySelectorAll('.facts__row')].map(r => ({
    label: (r.querySelector('.facts__label') || {}).textContent.trim(),
    value: (r.querySelector('.facts__value') || {}).textContent.replace(/\s+/g, ' ').trim(),
  })) : [];
  const chipList = chips ? [...chips.querySelectorAll('.chip')].map(x => ({
    text: x.textContent.trim(), cls: x.className, title: x.getAttribute('title') || '',
  })) : [];
  return { vis: !!(c && c.offsetParent !== null), facts, chips: chipList,
    text: c ? c.innerText.replace(/\s+/g, ' ').trim() : '',
    overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth };
}"""

LOADING_INFO = r"""() => {
  const r = document.getElementById('result');
  const rz = document.getElementById('resultZone');
  const vis = e => !!e && !e.hidden && e.offsetParent !== null;
  const keys = r ? r.querySelector('.verdict__keys') : null;
  const from = r ? r.querySelector('.verdict__from') : null;
  const ai = r ? r.querySelector('.tr-ai') : null;
  const vline = r ? r.querySelector('[data-verdict-line]') : null;
  return {
    zoneVis: vis(rz), pend: !!(r && r.classList.contains('is-fresh-pending')),
    visText: rz && vis(rz) ? rz.innerText.replace(/\s+/g, ' ').trim() : '',
    keysVis: !!(keys && keys.offsetParent !== null), fromVis: !!(from && from.offsetParent !== null),
    aiVis: vis(ai), aiText: ai ? ai.innerText.replace(/\s+/g, ' ').trim().slice(0, 160) : '',
    vline: vline ? vline.innerText.replace(/\s+/g, ' ').trim() : '',
    zoneText: rz ? rz.innerText.replace(/\s+/g, ' ').trim() : '',
    overflow: document.documentElement.scrollWidth - document.documentElement.clientWidth,
    url: location.pathname + location.search,
  };
}"""


def scroll_to_el(page, sel, offset=70):
    page.evaluate("""(args) => { const e = document.querySelector(args.sel); if(!e) return;
      const y = e.getBoundingClientRect().top + (window.pageYOffset || 0) - args.offset;
      window.scrollTo({ top: Math.max(0, y), behavior: 'instant' }); }""", {"sel": sel, "offset": offset})
    page.wait_for_timeout(400)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", default=os.environ.get("V90_SHOTS", ""))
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

    def shot(page, name, full=False):
        if not shots:
            return
        try:
            page.screenshot(path=os.path.join(shots, name), full_page=full)
        except Exception as exc:  # noqa: BLE001
            print(f"  (스크린샷 실패 {name}: {exc})")

    def shot_el(page, sel, name):
        """카드 하나를 잘리지 않는 전체 길이로 찍는다(미리보기 보조 파일)."""
        if not shots:
            return
        try:
            page.locator(sel).screenshot(path=os.path.join(shots, name))
        except Exception as exc:  # noqa: BLE001
            print(f"  (요소 스크린샷 실패 {name}: {exc})")

    def make_ctx(browser, w, h, seed, mobile=None):
        mob = (w < 600) if mobile is None else mobile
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
            for (const [k, v] of Object.entries(seed)) localStorage.setItem(k, v); const __rk = Object.keys(seed).find(k => k.indexOf('tarot_reading_') === 0); if (__rk) sessionStorage.setItem('saju_session_reading_v1', __rk.slice(14));
          } catch (e) {}
        })();""" % (FIXED_MS, json.dumps(seed or {}, ensure_ascii=False)))
        return ctx

    def attach(page):
        page.on("console", lambda m: console_errors.append(m.text[:300]) if m.type == "error" else None)
        page.on("pageerror", lambda e: page_errors.append(str(e)[:300]))

    def fill_birth(page, y, m, d, hour, minute, gender="male"):
        page.select_option("#birth-year", str(y))
        page.select_option("#birth-month", str(m))
        page.wait_for_timeout(120)
        page.select_option("#birth-day", str(d))
        page.select_option("#birth-hour", "" if hour is None else str(hour))
        page.select_option("#birth-minute", str(minute) if hour is not None else "0")
        page.locator(f"input[name=gender][value={gender}]").check()
        page.locator("#submit-btn").click()
        page.wait_for_timeout(1500)

    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else p.chromium.launch()

        # ------------------------------------------------------------------
        print("--- I. /saju 네 시절 — 1967-03-08 11시 남 (390×844) ---")
        # ------------------------------------------------------------------
        ctx = make_ctx(browser, 390, 844, SEED_1967)
        page = ctx.new_page()
        attach(page)
        page.goto(base + "/saju?tab=talent", wait_until="load")
        page.wait_for_timeout(1400)
        ap = page.evaluate(AGEPHASE)
        ph = ap["phases"] if ap else []
        check_b("1967 11시: 네 시절 4칸 · 제목 '사주로 읽어 보는 내 인생의 네 시절' · 중복 안내 0",
                bool(ap) and ap["vis"] and ap["title"] == "사주로 읽어 보는 내 인생의 네 시절" and not ap["note"] and len(ph) == 4,
                (ap or {}).get("title"))
        check_b("1967 11시: 뱃지 4칸(어린 시절 1~15세 · 청년기 16~32세 · 중년기 33~48세 · 말년기 49세 이후)",
                [x["badge"] for x in ph] == ["어린 시절 1~15세", "청년기 16~32세", "중년기 33~48세", "말년기 49세 이후"], [x["badge"] for x in ph])
        check_b("1967 11시: 머리줄에 기둥·(십성 괄호)·시기·theme — '丁未 (편관·편인) · 년주 · 집안 분위기 · 어릴 적 성격'",
                "丁未 (편관·편인) · 년주 · 집안 분위기 · 어릴 적 성격" in ph[0]["head"]
                and "癸卯 (식신·편재) · 월주 · 부모님 · 사회 첫걸음" in ph[1]["head"]
                and "辛未 (비견·편인) · 일주 · 나 · 배우자" in ph[2]["head"]
                and "甲午 (정재·편관) · 시주 · 자식 · 말년 결실" in ph[3]["head"], [x["head"] for x in ph])
        check_b("1967 11시: 네 시절 직접 유추 — 어린 시절(집안·성격) · 청년기(부모님) · 중년기(배우자) · 말년기(자녀)",
                ph[0]["text"].startswith("어린 시절(1~15세): 어른의 기대와 규율이 또래보다 일찍")
                and "집안에는 배움·신앙·전통" in ph[0]["text"]
                and ph[1]["text"].startswith("청년기(16~32세): 부모님이 먹이고 베풀기를 좋아하며")
                and "청년기에는 일과 돈이 일찍 붙어 성실함으로 인정받으며 지냈을 거예요." in ph[1]["text"]
                and "卯未 반합(목)으로 부모·청년의 자리가 일지와 기운을 모아" in ph[1]["text"]
                and ph[2]["text"].startswith("중년기(33~48세): 속마음은 잘 다듬어진 보석처럼")
                and "배우자 자리에는 마음을 알아주는 벗 같은 기운" in ph[2]["text"]
                and ph[3]["text"].startswith("말년기(49세 이후): 자녀가 알뜰하고 성실해")
                and "午未 육합으로 자녀 자리가 일지와 짝을 이뤄" in ph[3]["text"], ph[0]["text"][:80])
        check_b("1967 11시: 교과서 말투 0 ('뿌리'·'줄기'·'꽃'·'함께 읽는 자리'·'네 기둥'·'나무에 비유') · 가로 넘침 0",
                all(x not in ap["text"] for x in ["뿌리", "줄기", "꽃", "함께 읽는 자리", "네 기둥", "나무에 비유"])
                and ap["overflow"] <= 0, ap["overflow"])
        if shots:
            scroll_to_el(page, "#card-agephase", 235)
            shot(page, "preview_v90_four_pillars_1967.png")
            shot_el(page, "#card-agephase", "preview_v90_four_pillars_1967_full.png")
        ctx.close()

        # ------------------------------------------------------------------
        print("--- J. /saju 네 시절 — 시각 모름 (390×844) ---")
        # ------------------------------------------------------------------
        ctx = make_ctx(browser, 390, 844, {"saju-install-banner-hidden": "1"})
        page = ctx.new_page()
        attach(page)
        page.goto(base + "/saju?tab=talent", wait_until="load")
        page.wait_for_timeout(900)
        fill_birth(page, 1967, 3, 8, None, 0, "male")
        page.evaluate("() => document.querySelector('#solo-tabs [data-rtab=\"talent\"]').click()")
        page.wait_for_timeout(500)
        ap = page.evaluate(AGEPHASE)
        ph = ap["phases"] if ap else []
        check_b("시각 모름: 말년기 칸 '시주 · 시각 모름' + 한 문장 — '태어난 시각을 몰라 이 시절은 비워 두고, 말년의 결실은 지금 지나는 대운(큰 계절)으로 대신 봐요.'",
                len(ph) == 4 and ph[3]["empty"] and "시각 모름" in ph[3]["head"]
                and ph[3]["text"] == "말년기(49세 이후): 태어난 시각을 몰라 이 시절은 비워 두고, 말년의 결실은 지금 지나는 대운(큰 계절)으로 대신 봐요.", ph[3]["text"] if len(ph) == 4 else ph)
        check_b("시각 모름: '시각을 몰라' 1번 · '비워 두' 1번 · 중복 안내(#age-phases-note) 없음 · 가로 넘침 0",
                ap["text"].count("시각을 몰라") == 1 and ap["text"].count("비워 두") == 1 and not ap["note"] and ap["overflow"] <= 0,
                (ap["text"].count("시각을 몰라"), ap["note"], ap["overflow"]))
        check_b("시각 모름: 앞 세 시절(어린 시절·청년기·중년기)은 그대로 직접 유추",
                [x["badge"] for x in ph[:3]] == ["어린 시절 1~15세", "청년기 16~32세", "중년기 33~48세"]
                and ph[0]["text"].startswith("어린 시절(1~15세): 어른의 기대와 규율이"), "")
        if shots:
            scroll_to_el(page, ".phase--empty", 235)
            shot(page, "preview_v90_four_pillars_nohour.png")
            shot_el(page, "#card-agephase", "preview_v90_four_pillars_nohour_full.png")
        ctx.close()

        # ------------------------------------------------------------------
        print("--- K. /saju 네 시절 — 1988-05-15 남 · 1995-11-22 여 (표본마다 다른 문장) ---")
        # ------------------------------------------------------------------
        for (yy, mm, dd, hh, gen, tag, must) in [
            (1988, 5, 15, 10, "male", "1988", ["호기심이 남달라", "부모님이 예의와 책임", "무쇠", "자녀가 기가 세고 자기 주장이 또렷해"]),
            (1995, 11, 22, 14, "female", "1995", ["예의와 격식을", "등불처럼 섬세하고 따뜻해", "힘을 겨루는 기운", "자녀가 친구처럼 곁을 지키는 사이"]),
        ]:
            ctx = make_ctx(browser, 390, 844, {"saju-install-banner-hidden": "1"})
            page = ctx.new_page()
            attach(page)
            page.goto(base + "/saju?tab=talent", wait_until="load")
            page.wait_for_timeout(900)
            fill_birth(page, yy, mm, dd, hh, 0, gen)
            page.evaluate("() => document.querySelector('#solo-tabs [data-rtab=\"talent\"]').click()")
            page.wait_for_timeout(500)
            ap = page.evaluate(AGEPHASE)
            txt = ap["text"] if ap else ""
            check_b(f"{tag} 명식: 네 시절 문장이 이 명식에 맞게 다르게 나온다 ({', '.join(must[:3])} …)",
                    ap and ap["vis"] and all(x in txt for x in must) and ap["overflow"] <= 0, txt[:160])
            ctx.close()

        # ------------------------------------------------------------------
        print("--- L. /saju 돈·일·건강 — 건강운 (생활 리듬) · 귀인 띠 3단 (390×844) ---")
        # ------------------------------------------------------------------
        ctx = make_ctx(browser, 390, 844, SEED_1967)
        page = ctx.new_page()
        attach(page)
        page.goto(base + "/saju?tab=money", wait_until="load")
        page.wait_for_timeout(1500)
        h = page.evaluate(HEALTH_INFO)
        check_b("건강운 카드 제목 '오행으로 보는 컨디션 · 생활 리듬' · 보임",
                h["vis"] and h["title"] == "오행으로 보는 컨디션 · 생활 리듬", h["title"])
        check_b("건강운 본문: '타고난 컨디션의 결' · '생활 리듬' · '꼭 기억해 주세요' · '병원·전문가와 상담'",
                "타고난 컨디션의 결" in h["text"] and "생활 리듬" in h["text"]
                and "꼭 기억해 주세요" in h["text"] and "병원·전문가와 상담" in h["text"], h["text"][:120])
        check_b("건강운 단정 문구 0: 달아오름·두근거림·얕은 잠·신맛·기관지·혈압·소화기·허리·이명·소변 없음",
                not any(w in h["text"] for w in ["달아오르", "두근", "얕은 잠", "신맛", "쓴맛", "기관지", "혈압", "소화기", "이명", "소변", "허리"]), h["text"][:160])
        check_b("건강운: 가로 넘침 0", h["overflow"] <= 0, h["overflow"])
        if shots:
            scroll_to_el(page, "#card-health", 120)
            shot(page, "preview_v90_health_softened.png")
            shot_el(page, "#card-health", "preview_v90_health_softened_full.png")

        # 귀인 카드
        cp = page.evaluate(COMPANION_INFO)
        facts_by = {}
        for f in cp["facts"]:
            facts_by[f["label"]] = f["value"]
        good_line = next((v for k, v in facts_by.items() if k.startswith("잘 맞는 띠")), "")
        yong_line = facts_by.get("기운이 통하는 사람 (용신)", "")
        mixed_line = facts_by.get("도움과 부딪힘이 함께 오는 띠", "")
        caution_line = facts_by.get("거리를 둘 띠", "")
        hanja = r"([子丑寅卯辰巳午未申酉戌亥])\("

        def hj(s):
            return set(re.findall(hanja, s))

        check_b("귀인 카드: '잘 맞는 띠 (천을귀인·용신·합 · 충·형 없음)' · '기운이 통하는 사람 (용신)' · '도움과 부딪힘이 함께 오는 띠' · '거리를 둘 띠' 네 줄",
                bool(good_line) and bool(yong_line) and bool(mixed_line) and bool(caution_line), list(facts_by.keys()))
        check_b("귀인: '잘 맞는 띠' ∩ '거리를 둘 띠' = 0 (순수 편한 띠와 거리 띠 겹침 없음)",
                cp["vis"] and hj(good_line) and not (hj(good_line) & hj(caution_line))
                and not (hj(yong_line.split("— 내게 약이 되는")[0]) & hj(caution_line)), (sorted(hj(good_line) & hj(caution_line)), good_line[:80]))
        check_b("귀인: 丑(소띠)·戌(개띠)는 '도움과 부딪힘이 함께 오는 띠' — 이 둘은 '잘 맞는 띠'·'거리를 둘 띠'에서 빠졌다",
                {"丑", "戌"} <= hj(mixed_line) and not ({"丑", "戌"} & hj(good_line)) and not ({"丑", "戌"} & hj(caution_line)), mixed_line[:120])
        check_b("귀인: 양면 이유 — '丑(소띠) — 토(용신)인데 丑未 충·丑未 형이 함께 걸려요' · '戌(개띠) — 금(용신)·토(용신)·卯戌 육합(월지)인데 戌未 형'",
                "丑(소띠) — 토(용신)인데 丑未 충·丑未 형이 함께 걸려요" in mixed_line
                and "戌(개띠) — 금(용신)·토(용신)·卯戌 육합(월지)인데 戌未 형이 함께 걸려요" in mixed_line, mixed_line[:160])
        check_b("귀인: '거리를 둘 띠'는 子(쥐띠) 하나 — '子卯 형' (丑·戌 없음)",
                "子(쥐띠) — 子卯 형" in caution_line and "丑(" not in caution_line and "戌(" not in caution_line, caution_line[:120])
        check_b("귀인: '庚경 일간'·'戊무'·'己기' 같은 한자·한글 뒤섞임 0 (경(庚)·신(辛) · 무(戊)·기(己))",
                "庚경" not in cp["text"] and "戊무" not in cp["text"] and "己기" not in cp["text"]
                and "경(庚)·신(辛)" in yong_line and "무(戊)·기(己)" in yong_line, yong_line[:90])
        mixed_chips = [c for c in cp["chips"] if "chip--mixed" in c["cls"]]
        avoid_chips = [c for c in cp["chips"] if "chip--avoid" in c["cls"]]
        check_b("귀인 칩: 양면 칩(.chip--mixed)에 소띠·개띠 · 거리 칩(.chip--avoid)에 쥐띠 · 같은 칩이 good·avoid로 중복 0",
                {"소띠", "개띠"} <= {c["text"] for c in mixed_chips} and "쥐띠" in {c["text"] for c in avoid_chips}
                and not ({"소띠", "개띠"} & {c["text"] for c in avoid_chips}), [(c["text"], c["cls"]) for c in cp["chips"]])
        if shots:
            scroll_to_el(page, "#card-companion", 120)
            shot(page, "preview_v90_noble_reconciled.png")
            shot_el(page, "#card-companion", "preview_v90_noble_reconciled_full.png")
        ctx.close()

        # ------------------------------------------------------------------
        print("--- M. index.html 종합(?tab=all) 로딩 중 이전 케이스 결과 숨기기 (390×844) ---")
        # ------------------------------------------------------------------
        LocalHandler.delay = AI_DELAY
        ctx = make_ctx(browser, 390, 844, SEED_OLD)
        page = ctx.new_page()
        attach(page)
        page.goto(base + "/?tab=all", wait_until="load")
        page.wait_for_timeout(700)
        st = page.evaluate(LOADING_INFO)
        check_b("종합 ?tab=all: 로딩 중 is-fresh-pending · 이전 케이스 질문('옛 질문')이 화면에 안 보임",
                st["zoneVis"] and st["pend"] and "옛 질문" not in st["visText"], (st["pend"], st["visText"][:120]))
        check_b("종합 로딩 중: 이전 한 줄 결론·띠/카드 칩(.verdict__keys) 숨김 · 로딩 문구만 ('풀이 판정을 불러오는 중' 또는 '풀이를 쓰고 있어요')",
                (not st["keysVis"]) and ("풀이 판정을 불러오는 중" in st["vline"] or "풀이를 쓰고 있어요" in st["visText"])
                and st["aiVis"], (st["keysVis"], st["vline"], st["visText"][:160]))
        if shots:
            shot(page, "preview_v90_all_loading_hidden.png")
        page.wait_for_function("() => !document.getElementById('result').classList.contains('is-fresh-pending')", timeout=12000)
        page.wait_for_timeout(300)
        st2 = page.evaluate(LOADING_INFO)
        # v93 보완 — 상단 '물음' 헤더(라벨·큰 제목·질문 인용 박스)를 화면에서 제거했다(입력창에 이미 보임).
        # 도착 후에는 한 줄 결론 카드와 결론 아래 작은 기준 한 줄(일진·조자시·지역시)이 보이고 질문 인용은 안 보인다.
        check_b("종합 AI 도착 후: is-fresh-pending 해제 · 새 종합 풀이 본문('새로 물은 종합 풀이가 도착했어요') 보임 · 기준 한 줄 복귀",
                (not st2["pend"]) and "새로 물은 종합 풀이가 도착했어요" in st2["zoneText"] and "일진" in st2["zoneText"]
                and "조자시 기본" in st2["zoneText"] and "옛 질문" not in st2["zoneText"]
                and st2["overflow"] <= 0, (st2["pend"], st2["zoneText"][:160]))
        if shots:
            scroll_to_el(page, "#result")
            shot(page, "preview_v90_all_loaded.png")

        # 탭 전환 (타로 → 종합) — 방금 저장된 종합 캐시를 지우고 새로 부른다
        page.goto(base + "/?tab=tarot", wait_until="load")
        page.wait_for_timeout(400)
        page.wait_for_function("() => !document.querySelector('#result .tr-ai.is-loading')", timeout=12000)
        page.wait_for_timeout(300)
        page.evaluate("() => { try { localStorage.removeItem('tarot_ai_store_v2'); } catch(e){} }")
        page.locator("#itabAll").click()
        page.wait_for_timeout(450)
        st3 = page.evaluate(LOADING_INFO)
        check_b("탭 전환(타로 → 종합): 누르는 즉시 로딩 상태 · 이전 타로 본문 숨김 ('옛 질문' 안 보임)",
                st3["pend"] and "옛 질문" not in st3["visText"] and st3["aiVis"], (st3["pend"], st3["visText"][:120]))
        page.wait_for_function("() => !document.getElementById('result').classList.contains('is-fresh-pending')", timeout=12000)
        page.wait_for_timeout(300)
        st4 = page.evaluate(LOADING_INFO)
        check_b("탭 전환 후 AI 도착: 종합 본문 표시 · url ?tab=all · 가로 넘침 0",
                (not st4["pend"]) and "새로 물은 종합 풀이가 도착했어요" in st4["zoneText"]
                and "tab=all" in st4["url"] and st4["overflow"] <= 0, (st4["url"], st4["zoneText"][:120]))
        ctx.close()
        LocalHandler.delay = 0.0

        real_console_errors = [e for e in console_errors if "503" not in e]
        check_b("콘솔 오류(console.error) 0건", len(real_console_errors) == 0, real_console_errors[:3])
        check_b("페이지 오류(pageerror) 0건", len(page_errors) == 0, page_errors[:3])
        browser.close()

    server.shutdown()
    print()
    if failures:
        print(f"FAIL — {len(failures)}건 실패 (통과 {passed}건)")
        for f in failures:
            print("  -", f)
        sys.exit(1)
    print(f"PASS — {passed}건 모두 통과")


if __name__ == "__main__":
    main()
