#!/usr/bin/env python3
"""v94 검증 — 타로 3장 가로 3열 풀카드 · 상단 잔여 안내 제거 · 해석 읽을거리 1.5~2배 보강.

정적:
  · sw.js CACHE_NAME = 'saju-web-v96.4'(v94.1 핫픽스) · index.html/saju.html 푸터 v94.1 · README v94 절
  · index.html — @media (min-width:600px) 3열 그리드(.cards-grid--n3 · repeat(3,minmax(0,1fr)) · gap) ·
    @media (min-width:700px) 중형 덮어쓰기 · @media (min-width:840px) v94 확정 시안(카드 148px) 덮어쓰기 ·
    카드 타일(--w:148px · .draw-meta display:contents · pos ① ② ③ · 첫 풀이 소제목 숨김 · 2~3줄 요약 구분선) ·
    2장(.cards-grid--n2) 2열 · 배지 '정방향 · 흙'(카드 기운) · 타일 안 이름 수 번호 숨김
  · #qHint('카드 뽑기를 눌러 주세요') 요소·.q-hint CSS 제거 · 안내 문구 '카드를 뽑아 주세요'로 정리
  · api/saju.py — v94 분량 상수(V81_BASE_LEN 620~800 · V81_DEEP_LEN 타로 1000~1240 · 사주 980~1200 · 종합 1080~1320 ·
    v79 한 장 전용 920~1120/860~1060/1000~1200 · 기존 3단 560~720 · TAROT_MIN_CHARS 500) ·
    '이야기체 3~4문단' · paras 4~5개 · '읽을거리를 두텁게(v94)' 현실 장면 → 명리·카드 접점 → 2~4주 실전 팁 ·
    옛 분량(350~450 · 400~520) 잔재 0 · MAX_OUTPUT_TOKENS 8192 유지
  · app.js renderSoloTotal — '내 일주·기질'을 첫 문장이 아닌 일간 해설 전체로

단위:
  · generate_tarot(stub) — 네 문단짜리 긴 본문(띄어쓰기 제외 1,000자 이상)도 잘림 없이 통째로 파싱 ·
    headline == 첫 문장 · verdictEvidence 보존 · '한눈에 보기' 유지

브라우저(Playwright, stub API, 실제 타로 3장 뽑기):
  · 840×1000 (폴더블·태블릿) — 카드 3장이 같은 줄 3열 그리드 · 타일끼리 겹침 0 · 각 타일에 카드 그림(로드·잘림 0) ·
    방향 배지('정방향 · 흙') · 이름(.num 숨김) · 키워드 3개 · 구분선 아래 2~3줄 요약 · 첫 풀이 소제목 숨김 ·
    가로 넘침 0 · AI 본문(4문단 + 한눈에 보기 3줄) 통째 표시
  · 1280×900 (데스크톱) — 같은 3열 배치 · 가로 넘침 0
  · 390×844 (일반 폰) — 기존 세로 1열 유지 · 키워드·자리 이름이 2~3글자씩 깨지지 않음(한 줄) · 가로 넘침 0 ·
    한 줄 결론 카드 먼저 · 물음 헤더 숨김(v93) 그대로
  · 콘솔 오류 0건 · 페이지 오류 0건

실행:
    python3 test/verify_v94.py [--shots /workspace/downloads/saju-v94-20261228]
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
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "api"))
os.environ.pop("GEMINI_API_KEY", None)
os.environ.pop("OPENAI_API_KEY", None)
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


sw = (ROOT / "sw.js").read_text(encoding="utf-8")
idx = (ROOT / "index.html").read_text(encoding="utf-8")
saju_html = (ROOT / "saju.html").read_text(encoding="utf-8")
api_src = (ROOT / "api" / "saju.py").read_text(encoding="utf-8")
readme = (ROOT / "README.md").read_text(encoding="utf-8")
app_js = (ROOT / "app.js").read_text(encoding="utf-8")

# ---------------------------------------------------------------------------
# 0. 버전 표기
# ---------------------------------------------------------------------------
print("--- 0. 버전 표기 (v94 / v94.1) ---")
check("sw.js CACHE_NAME = 'saju-web-v96.4'", "const CACHE_NAME = 'saju-web-v96.4';" in sw, sw[:120])
check("index.html 푸터에 v96.3 표기", re.search(r"site-foot.*?v96\.4", idx) is not None, "")
check("saju.html 푸터에 v96.3 표기", re.search(r'<footer class="footer">.*?v96\.4', saju_html, re.S) is not None, "")
check("README v94 절 추가", "v94 — 타로 3장 가로 3열 풀카드" in readme and "saju-web-v96.4" in readme, "")
check("v94 는 v93 다음 버전(옛 캐시 이름 없음)", "saju-web-v93" not in sw, "")

# ---------------------------------------------------------------------------
# 1. 정적 — 타로 3장 가로 3열
# ---------------------------------------------------------------------------
print("--- 1. 정적 — 타로 3장 가로 3열 풀카드 (600px 이상 / 700px / 840px) ---")

def _media_block(width):
    m = re.search(r"@media \(min-width:%dpx\)\{(.*?)\n  \}\n" % width, idx, re.S)
    return m.group(1) if m else ""

blk = _media_block(600)
blk700 = _media_block(700)
blk840 = _media_block(840)
check("index.html: @media (min-width:600px) 3열 기본 블록 찾음(v94.1 — 840px → 600px)",
      bool(blk) and "v94/v94.1 — 타로 3장 가로 3열 풀카드" in idx, len(blk))
check("index.html: @media (min-width:700px) 중형 덮어쓰기 · @media (min-width:840px) v94 확정 덮어쓰기",
      bool(blk700) and bool(blk840) and "--w:134px" in blk700 and "--w:148px" in blk840, (len(blk700), len(blk840)))
check("3열 그리드: .cards-grid--n3{grid-template-columns:repeat(3,minmax(0,1fr))} · gap · align stretch",
      ".rstage--tarot .cards-grid.cards-grid--n3{grid-template-columns:repeat(3,minmax(0,1fr))}" in blk
      and "display:grid" in blk and "gap:8px" in blk and "align-items:stretch" in blk, "")
check("2열 그리드: .cards-grid--n2{grid-template-columns:repeat(2,minmax(0,1fr))}",
      ".rstage--tarot .cards-grid.cards-grid--n2{grid-template-columns:repeat(2,minmax(0,1fr))" in blk, "")
check("타일: 기본 카드 --w:122px · .draw-meta display:contents · 타일 테두리·둥근 모서리",
      "> .draw .card{--w:122px}" in blk and "> .draw .draw-meta{display:contents}" in blk
      and "border-radius:14px;background:var(--surface)" in blk, "")
check("자리 제목: ① ② ③ 번호(::before) + 가운데 정렬 · pos-label/pos-note 한 줄",
      '.draw:nth-child(1) .pos-label::before{content:"① "}' in blk
      and '.draw:nth-child(2) .pos-label::before{content:"② "}' in blk
      and '.draw:nth-child(3) .pos-label::before{content:"③ "}' in blk
      and "flex-direction:column;align-items:center" in blk and "white-space:nowrap" in blk, "")
check("이름: 타일 안에서 수 번호(.num) 숨김 · 영문 이름 작게",
      "> .draw .draw-title .num{display:none}" in blk and "> .draw .draw-title .en{" in blk, "")
check("요약: 구분선 아래 2~3줄(reading) · 큰 아르카나는 첫 풀이 소제목(.dh) 숨김",
      "> .draw .reading{" in blk and "border-top:1px solid var(--line)" in blk
      and "> .draw .deep .dpart:first-child .dh{display:none}" in blk, "")
check("키워드: 가운데 정렬 · 한 줄(white-space:nowrap) · 자세한 풀이(dp/dsteps) 타일 폭에 맞춰 작게",
      "> .draw .keys{order:4;justify-content:center" in blk and "white-space:nowrap}" in blk
      and ".dp{font-size:12.5px;line-height:1.72" in blk and "dsteps li{font-size:12px" in blk, "")
check("840px 이상은 v94 확정 시안 그대로: 카드 148px · 요약 13.5px/1.78 · 이름 20px · 자세한 풀이 13px",
      "> .draw .card{--w:148px}" in blk840 and ".dp{font-size:13.5px;line-height:1.78" in blk840
      and "font-size:20px;line-height:1.35" in blk840 and "dsteps li{font-size:13px" in blk840, "")
check("tarotStageHTML: 카드 수에 따라 cards-grid--n3 / cards-grid--n2 / single-wrap",
      'reading.items.length === 2 ? " cards-grid--n2" : " cards-grid--n3"' in idx
      and '(single ? " single-wrap" :' in idx, "")
check("배지: 방향 + 카드 기운(불·물·바람·흙) — '정방향 · 흙' · 역방향은 .rev",
      "var elWord = TAROT_EL_WORD[TAROT_EL[item.n]] || \"\";" in idx
      and 'var dirBadge = (item.rev ? "역방향" : "정방향") + (elWord ? " · " + elWord : "");' in idx
      and "'>' + dirBadge + '</span>'" in idx, "")
# v94 — 잔여 오류 수정: 큰 아르카나 × 주제별 깊은 풀이가 없는 주제(계약·가족·자녀 등)에서 요약·풀이가 빈칸이던 문제
check("deepPart: 주제별 깊은 풀이 없으면 표 전체가 아니라 null → 카드 요약(.reading)으로",
      "return p || null;" not in idx and "    return null;\n  }\n\n  /* 마음 모드" in idx
      and "v94 — 이 주제(topicKey)의 깊은 풀이가 없는 카드" in idx, "")
check("fillAiBlocks: mirror 한 줄 결론(headline)과 겹치는 본문 첫 문장을 stripLeadingVerdictSentence 로 걷어 냄",
      "function stripLeadingVerdictSentence(body, head)" in idx
      and "_bt = stripLeadingVerdictSentence(_bt, _hd);" in idx, "")
check("390px 폰은 기존 세로 배치 그대로(3열 규칙은 600px 이상 미디어 안에만)",
      ".cards-grid{display:flex;flex-direction:column}" in idx and ".draw .card{--w:104px}" in idx
      and idx.count(".rstage--tarot .cards-grid.cards-grid--n3{grid-template-columns:repeat(3,minmax(0,1fr))}") == 1
      and "grid-template-columns:repeat(3,minmax(0,1fr))}" in blk, "")

# ---------------------------------------------------------------------------
# 2. 정적 — 상단 잔여 안내 제거
# ---------------------------------------------------------------------------
print("--- 2. 정적 — 상단 잔여 안내 '카드 뽑기를 눌러 주세요' 제거 ---")
check("index.html 에 '카드 뽑기를 눌러 주세요' 0건", "카드 뽑기를 눌러 주세요" not in idx, "")
check("index.html 에 #qHint · .q-hint 0건", 'id="qHint"' not in idx and ".q-hint" not in idx, "")
check("index.html 에 qHint 를 건드리는 스크립트 0건", 'el("qHint")' not in idx, "")
check("안내 문구 정리: 2인 궁합·주제 채움 모두 '카드를 뽑아 주세요.'",
      "상대방 생년월일시를 넣고 카드를 뽑아 주세요." in idx and "’ 물음을 채웠어요. 카드를 뽑아 주세요." in idx, "")

# ---------------------------------------------------------------------------
# 3. 정적 — 해석 읽을거리 1.5~2배 보강
# ---------------------------------------------------------------------------
print("--- 3. 정적 — 해석 분량 1.5~2배 (프롬프트 상수) ---")
check("V81_BASE_LEN 400~520 → 620~800", 'V81_BASE_LEN = "620~800"' in api_src, "")
check("V81_DEEP_LEN: 타로 1000~1240 · 사주 980~1200 · 종합 1080~1320",
      'V81_DEEP_LEN = {"tarot": "1000~1240", "saju": "980~1200", "all": "1080~1320"}' in api_src, "")
check("v79 한 장 전용: tarot 920~1120 · saju 860~1060 · all 1000~1200",
      '"tarot": ("타로 풀이", "920~1120"),' in api_src and '"saju": ("사주 풀이", "860~1060"),' in api_src
      and '"all": ("타로·사주 종합 풀이", "1000~1200"),' in api_src, "")
check("TAROT_MIN_CHARS 기본 320 → 500 (재시도 기준)", 'os.environ.get("SAJU_TAROT_MIN", "500")' in api_src, "")
check("기존 3단 분량 350~450 → 560~720 · 세 단 합계 1,680~2,160 · 옛 값 잔재 0",
      "560~720자 내외" in api_src and "1,680~2,160자" in api_src
      and "350~450" not in api_src and "400~520" not in api_src, "")
check("v83 서사: 이야기체 3~4문단 · paras 4~5개(앞의 3~4개) · JSON 문단 예시 넷째 문단까지",
      "이야기체 3~4문단" in api_src and "paras는 4~5개이고, 앞의 3~4개는" in api_src
      and "넷째 문단 — 따뜻한 한마디" in api_src and "이야기체 2~3문단" not in api_src, "")
check("v94 읽을거리 지시: 현실 장면 → 명리·카드 접점 → 2~4주 실전 팁 (근거는 그 단이 보는 것에서만)",
      "읽을거리를 두텁게(v94)" in api_src and "현실 장면(하루 일과·돈·가족·일터의 구체적 장면)" in api_src
      and "명리·카드 근거와 맞물리는 접점" in api_src and "2~4주 안에 해 볼 실전 팁" in api_src, "")
check("build_expand_prompt v83: 620~800자 기준 · 3~4문단 유지", "아니면 620~800자)" in api_src and "v83 직언 서사" in api_src, "")
check("MAX_OUTPUT_TOKENS = 8192 유지(보조 모델 gemini-2.0-flash 상한) + 주석",
      "MAX_OUTPUT_TOKENS = 8192" in api_src, "")

# 프롬프트 실물
FIX = ROOT / "test" / "fixtures"
p_all = json.loads((FIX / "v81_s1_all_payload.json").read_text(encoding="utf-8"))
p_saju = json.loads((FIX / "v81_s1_saju_payload.json").read_text(encoding="utf-8"))
p_tarot = json.loads((FIX / "v81_s1_tarot_payload.json").read_text(encoding="utf-8"))
pr_all = api.build_tarot_prompt(p_all, ["step"])
pr_saju = api.build_tarot_prompt(p_saju, ["weather"])
pr_tarot = api.build_tarot_prompt(p_tarot, ["mirror"])
check("종합(step) 프롬프트: 1080~1320자 · 이야기체 3~4문단 · 읽을거리(v94) · 한눈에 보기 유지 · ▸ 다섯 칸 0",
      "1080~1320자" in pr_all and "이야기체 3~4문단" in pr_all and "읽을거리를 두텁게(v94)" in pr_all
      and "한눈에 보기" in pr_all and "▸ 한 줄 판정" not in pr_all and "680~850" not in pr_all
      and "45~65자 이내" in pr_all, "")
check("타로(mirror) 프롬프트: 1000~1240자 · 사주 언급 금지 경계 유지", "1000~1240자" in pr_tarot
      and "사주·오행·일간" in pr_tarot and "620~780" not in pr_tarot, "")
check("사주(weather) 프롬프트: 980~1200자 · 카드 금지 경계 유지", "980~1200자" in pr_saju
      and "카드 이야기는 한 마디도 하지 않습니다" in pr_saju and "600~760" not in pr_saju, "")
_d_today = dict(p_tarot)
_d_today["topicKey"] = "today"
_d_today["topic"] = "today"
_d_today["question"] = ""
pr_today = api.build_tarot_prompt(_d_today, ["mirror"])
check("오늘의 운세(기존 3단 경로) 한 장 전용 프롬프트: 타로 920~1120자 · 560~720자 · 옛 350~450 0",
      "920~1120자" in pr_today and "560~720자" in pr_today and "350~450" not in pr_today, "")
pr_today3 = api.build_tarot_prompt(_d_today, ["mirror", "weather", "step"])
check("오늘의 운세 3단 프롬프트: 세 단 합계 1,680~2,160자 · 세 문단 유지", "1,680~2,160자" in pr_today3, "")

# 정적/폴백 해석 점검
check("app.js renderSoloTotal: '내 일주·기질' = 일간 해설 전체(첫 문장 자르기 제거)",
      "t: `${profile.text}` });" in app_js and "profile.text.split('. ')[0]" not in app_js, "")
check("정적 카드 요약(mockup 2~3줄 풀이)은 길이 그대로 — 소 아르카나 '펜타클 7' 오늘 요약 유지",
      "애써 뿌린 씨앗이 자라는 시간이 필요한 때예요. 조급해하지 말고 지금까지 해 온 것을 차분히 돌아보세요." in idx, "")
check("네 기둥 유추(AGE_* 표) · 타로 DEEP · TOPIC_SAJU 정적 문장 그대로 존재",
      "const AGE_YEAR_STEM = {" in (ROOT / "manseryeok.js").read_text(encoding="utf-8")
      and "DEEP[0] = {" in idx and "var TOPIC_SAJU = {" in idx, "")

# ---------------------------------------------------------------------------
# 4. 단위 — generate_tarot(stub) 긴 본문
# ---------------------------------------------------------------------------
print("--- 4. 단위 — generate_tarot(stub) 네 문단 긴 본문 ---")
PARA = [
    "완드 2(Two of Wands) 정방향이 나와 지금 계약과 이사 같은 중대한 일을 앞두고 먼 미래의 계획을 세우며 서서히 방향을 정하는 자리예요. (완드 2 정방향·용신 金) 요즘은 아침에 일어나자마자 계약서와 관리비 내역을 먼저 펼쳐 보고, 저녁에는 이사 갈 동네의 버스 노선과 장 보는 길을 지도에 표시하며 하루를 보내고 있을 거예요. 카드 그림 속 인물이 손에 든 지구를 바라보는 자세 그대로, 아직 손에 쥐지 못한 미래를 미리 그려 보는 시기예요. 손에 쥔 지팡이 하나를 단단히 잡고 지평선을 바라보니, 마음은 이미 옮겨 갔는데 발은 아직 현재에 붙어 있는 상태라고 보시면 돼요. 카드가 가리키는 때는 이번 주 안이니, 오늘 저녁에 이사 갈 집 주변을 열 분만 걸어 보셔도 마음이 한결 가벼워집니다.",
    "일간 辛이 未월에 앉아 흙이 금을 받쳐 주는 신약한 구조라 큰돈을 서둘러 옮기기보다 조건을 글로 남길 때 마음이 놓여요(일간 辛·신약 33%·용신 金). 다음 달까지는 잔금 날짜와 이사 날짜를 한 장에 적어 두고, 계약서의 해지와 위약금 조항만 따로 표시해 확인해 보세요. 집주인에게 관리비 정산 기준을 문자로 한 번 더 남겨 두면 나중에 말이 달라져도 다툴 일이 줄어듭니다. 오늘 부는 바람은 재성 기운이라 들어오는 돈보다 나가는 돈의 조건을 먼저 챙기는 쪽이 유리해요. 용신인 금 기운은 정리와 기준을 뜻하니, 정산표를 한 장 적어 두는 것만으로도 새는 돈을 막을 수 있어요.",
    "이번 주 안에 계약서 사본 두 통과 신분증을 한 봉투에 넣어 두시면 이사 당일에 서류를 찾느라 뛰지 않아도 돼요. 12월 28일부터 1월 4일 사이에는 이사 업체 견적을 두 곳 이상 받아 비교해 보시고, 1월 5일 이후에는 잔금 조건을 다시 한 번 확인해 보세요. 확정일자 받는 날짜와 전입신고 기한을 달력에 함께 적어 두시면 놓칠 일이 없습니다. 이사 업체에 견적을 물을 때는 계단 운반비와 사다리차 비용을 따로 물어보시면 나중에 추가 요금이 붙지 않습니다.",
    "서두른 서명만 피하면 설비 점검과 이삿짐 정리는 생각보다 매끄럽게 풀립니다. 이사 날 아침에 챙길 것 세 가지를 메모해 두고, 저녁에는 가족과 밥 한 그릇 나눠 드시며 하루를 따뜻하게 닫아 보세요. 새 집 현관 열쇠를 받는 순간 ‘이번 결정 잘했다’는 확신이 들도록, 계약 조건 한 줄만 오늘 다시 확인해 두시면 충분합니다. 일정표는 냉장고 문에 붙여 두고, 가족 모두 같은 날짜를 보고 움직이시면 당일 혼선이 줄어들어요. 첫날 밤에는 꼭 필요한 물건 세 상자만 먼저 풀고, 나머지는 주말에 천천히 정리하셔도 충분합니다.",
]
GLANCE = "한눈에 보기\n시기 · 이번 주~다음 달\n피할 것 · 서두른 서명\n잡을 것 · 관리비 정산 기준 문자 확인"
LONG_BODY = "\n\n".join(PARA) + "\n\n" + GLANCE
_long_ns = len(re.sub(r"\s", "", LONG_BODY))
check("stub 본문이 v94 목표 분량(띄어쓰기 제외 900자 이상 · 종합 기준 960 이상)", _long_ns >= 960, _long_ns)

_orig_call = api.call_gemini
_orig_keys = api.gemini_keys


def _stub_run_v94():
    def fake(prompt, deadline, system=api.SYSTEM_PROMPT, keys=None, temperature=0.68):
        stage = "step" if "3) step — 타로·사주 통합 풀이." in prompt else "weather"
        return json.dumps({"sections": [{"key": stage, "title": "x", "paras": LONG_BODY.split("\n\n")}]},
                          ensure_ascii=False), "stub", 1

    api.call_gemini = fake
    api.gemini_keys = lambda: ["stub-key"]
    try:
        return api.generate_tarot(json.loads(json.dumps(p_all)), api.TAROT_SYSTEM_PROMPT, time.monotonic() + 30)
    finally:
        api.call_gemini = _orig_call
        api.gemini_keys = _orig_keys


out_v94 = _stub_run_v94()
_secs = out_v94.get("sections") or []
_vb = (_secs[0].get("body") or "") if _secs else ""
check("generate_tarot(stub): 네 문단 + 한눈에 보기 — 잘림 없이 통째로(본문 길이 ≥ 900, 끝까지)",
      len(_secs) == 1 and len(re.sub(r"\s", "", _vb)) >= 900 and _vb.rstrip().endswith("문자 확인")
      and "한눈에 보기" in _vb and "시기 ·" in _vb, (len(_vb), _vb[-24:]))
_A = "완드 2(Two of Wands) 정방향이 나와 지금 계약과 이사 같은 중대한 일을 앞두고 먼 미래의 계획을 세우며 서서히 방향을 정하는 자리예요."
check("generate_tarot(stub): headline·verdict == 첫 문장(82자 통째) · verdictEvidence == '완드 2 정방향·용신 金'",
      out_v94.get("headline") == _A and out_v94.get("verdict") == _A
      and out_v94.get("verdictEvidence") == "완드 2 정방향·용신 金", (out_v94.get("headline"), out_v94.get("verdictEvidence")))
check("generate_tarot(stub): ▸ 0 · 본문에 근거 괄호 그대로", "▸" not in _vb and "(완드 2 정방향·용신 金)" in _vb, "")

# v94 — 한 장 전용(deep) 보정 기준
check("DEEP_MIN_CHARS 900/880/960 · generate_tarot 이 deep 에 기준을 올려 씀",
      'DEEP_MIN_CHARS = {"tarot": 900, "saju": 880, "all": 960}' in api_src
      and 'min_chars = max(min_chars, DEEP_MIN_CHARS[_detail])' in api_src, "")
check("비-v83 보정 프롬프트: 한 장 전용이면 [추가 지시 — 한 장 전용] 분량으로 (560~720 고정 문구 제거)",
      "한 장 전용이면 [추가 지시 — 한 장 전용]의 글자 수, 아니면 560~720자·스무 문장 안팎" in api_src, "")
_calls = {"n": 0}


def _fake_deep(prompt, deadline, system=api.SYSTEM_PROMPT, keys=None, temperature=0.68):
    _calls["n"] += 1
    n = 700 if _calls["n"] == 1 else 950
    return json.dumps({"headline": "", "sections": [{"key": "mirror", "title": "x", "body": "가" * n}]},
                      ensure_ascii=False), "stub", 1


api.call_gemini = _fake_deep
api.gemini_keys = lambda: ["stub-key"]
try:
    out_deep = api.generate_tarot(json.loads(json.dumps(p_tarot)), api.TAROT_SYSTEM_PROMPT, time.monotonic() + 30)
finally:
    api.call_gemini = _orig_call
    api.gemini_keys = _orig_keys
check("generate_tarot(deep tarot): 첫 답 700자(기준 900 미만) → 보정 1회 → 950자로 · complete True · calls 2",
      out_deep.get("calls") == 2 and (out_deep.get("lengths") or {}).get("mirror") == 950
      and out_deep.get("complete") is True and _calls["n"] == 2,
      (out_deep.get("calls"), out_deep.get("lengths"), out_deep.get("complete"), _calls["n"]))

# v94 — 이어 쓰기(append): 다시 써도 짧으면(600자) 새 문단 두 개를 받아 '한눈에 보기' 앞에 잇는다
_calls2 = {"n": 0}


def _fake_append(prompt, deadline, system=api.SYSTEM_PROMPT, keys=None, temperature=0.68):
    _calls2["n"] += 1
    if _calls2["n"] <= 2:
        body = "가" * 600 + "\n\n한눈에 보기\n시기 · 이번 주\n피할 것 · 서두른 서명\n잡을 것 · 조건 확인"
        return json.dumps({"headline": "", "sections": [{"key": "mirror", "title": "x", "body": body}]},
                          ensure_ascii=False), "stub", 1
    return json.dumps({"paras": ["나" * 180, "다" * 180]}, ensure_ascii=False), "stub", 1


api.call_gemini = _fake_append
api.gemini_keys = lambda: ["stub-key"]
try:
    out_app = api.generate_tarot(json.loads(json.dumps(p_tarot)), api.TAROT_SYSTEM_PROMPT, time.monotonic() + 30)
finally:
    api.call_gemini = _orig_call
    api.gemini_keys = _orig_keys
_app_body = ((out_app.get("sections") or [{}])[0].get("body") or "")
check("generate_tarot(deep tarot): 보정 뒤에도 600자(기준 900 미만) → 이어 쓰기 1회(총 3회) · 새 문단이 '한눈에 보기' 앞에 · complete True",
      out_app.get("calls") == 3 and _calls2["n"] == 3
      and "나" * 50 in _app_body and "다" * 50 in _app_body
      and 0 < _app_body.find("나" * 50) < _app_body.find("한눈에 보기")
      and (out_app.get("lengths") or {}).get("mirror", 0) >= 900 and out_app.get("complete") is True,
      (out_app.get("calls"), _calls2["n"], out_app.get("lengths"), out_app.get("complete"), _app_body[-40:]))
check("build_append_prompt: 이어 쓰기 지시(현실 장면 · 2~4주 실전 팁 · '한눈에 보기' 금지 · JSON paras)",
      "이어 쓰기 — v94 깊은 풀이 보강" in api_src and "이어 붙일" in api_src
      and '{{"paras":["첫째 새 문단","둘째 새 문단"]}}' in api_src, "")

# ---------------------------------------------------------------------------
# 5. 브라우저(Playwright) — 실제 3장 뽑기
# ---------------------------------------------------------------------------
try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover
    print("playwright 가 필요합니다:  pip install playwright")
    sys.exit(1)

FIXED_MS = 1798425600000  # 2026-12-28 12:00 KST


class LocalHandler(http.server.SimpleHTTPRequestHandler):
    calls: list[dict] = []

    def _send(self, obj):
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
        stages = body.get("stages") or ["mirror", "weather", "step"]
        titles = {"mirror": "타로 풀이", "weather": "사주 풀이", "step": "타로·사주 통합 풀이"}
        secs = [{"key": k, "title": titles.get(k, k), "paras": LONG_BODY.split("\n\n"), "body": LONG_BODY} for k in stages]
        # 실제 서버(v83)처럼: headline·verdict = 본문 첫 문장(근거 괄호 포함) · verdictEvidence = 괄호 안
        head_v = ("완드 2(Two of Wands) 정방향이 나와 지금 계약과 이사 같은 중대한 일을 앞두고 "
                  "먼 미래의 계획을 세우며 서서히 방향을 정하는 자리예요.")
        out = {"source": "stub", "mode": "tarot", "sections": secs,
               "headline": head_v + " (완드 2 정방향·용신 金)", "verdict": head_v,
               "verdictEvidence": "완드 2 정방향·용신 金"}
        self._send(out)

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


SEED = {
    "tarot_birth_profile": json.dumps({"y": 1967, "m": 3, "d": 8, "h": 11, "cal": "solar", "g": "male"}),
    "saju_profile_v1": json.dumps({"v": 1, "y": 1967, "m": 3, "d": 8, "hh": 11, "mm": None, "g": "male",
                                   "cal": "solar", "leap": False, "jasi": "josi", "name": "성민"}, ensure_ascii=False),
    "saju-install-banner-hidden": "1",
}

COLLECT = r"""() => {
  const R = document.getElementById('result');
  const nrm = (s) => String(s || '').replace(/\s+/g, ' ').trim();
  const box = (e) => { if (!e) return null; const r = e.getBoundingClientRect();
    return {l: r.left, t: r.top, r: r.right, b: r.bottom, w: r.width, h: r.height}; };
  const vis = (e) => { if (!e) return false; const st = getComputedStyle(e); const b = e.getBoundingClientRect();
    return st.display !== 'none' && st.visibility !== 'hidden' && !e.hidden && b.width > 0 && b.height > 0; };
  const g = R.querySelector('.cards-grid');
  const tiles = [...R.querySelectorAll('.cards-grid > .draw')];
  const info = tiles.map((d, i) => {
    const card = d.querySelector('.card');
    const img = d.querySelector('.card .art-img') || d.querySelector('.card img');
    const badge = d.querySelector('.badge');
    const title = d.querySelector('.draw-title');
    const num = d.querySelector('.draw-title .num');
    const keys = [...d.querySelectorAll('.keys li')];
    const reading = d.querySelector('.reading');
    const deep = d.querySelector('.deep');
    const firstPart = deep ? deep.querySelector('.dpart:first-child') : null;
    const firstDp = firstPart ? firstPart.querySelector('.dp') : null;
    const firstDh = firstPart ? firstPart.querySelector('.dh') : null;
    const summ = reading || firstDp;
    const cs = summ ? getComputedStyle(summ) : null;
    const lh = cs ? (parseFloat(cs.lineHeight) || parseFloat(cs.fontSize) * 1.7) : 0;
    const posEl = d.querySelector('.pos-label');
    const before = posEl ? getComputedStyle(posEl, '::before').content : '';
    const tb = box(d), cb = box(card), sb = box(summ);
    return {
      cls: String(d.className || ''),
      tile: tb, scrollW: d.scrollWidth, clientW: d.clientWidth,
      hasCard: !!card, imgLoaded: !!(img && img.complete && img.naturalWidth > 0), cardBox: cb,
      badgeText: nrm(badge ? badge.textContent : ''), badgeVis: vis(badge),
      titleText: nrm(title ? title.textContent : ''), titleVis: vis(title),
      numDisplay: num ? getComputedStyle(num).display : '',
      keyCount: keys.length,
      keys: keys.map((k) => ({t: nrm(k.textContent), w: Math.round(k.getBoundingClientRect().width),
                              h: Math.round(k.getBoundingClientRect().height), vis: vis(k)})),
      hasReading: !!reading, hasDeep: !!deep,
      summText: nrm(summ ? summ.textContent : ''), summVis: vis(summ),
      summFont: cs ? cs.fontSize : '', summW: sb ? Math.round(sb.w) : 0,
      summLines: (summ && lh) ? Math.round((sb ? sb.h : 0) / lh) : 0,
      firstDhDisplay: firstDh ? getComputedStyle(firstDh).display : '',
      posBefore: before, posLabel: nrm(posEl ? posEl.textContent : ''),
      posBeforeText: posEl ? getComputedStyle(posEl, '::before').content : '',
      posLabelH: posEl ? Math.round(posEl.getBoundingClientRect().height) : 0,
      posNoteVis: vis(d.querySelector('.pos-note')),
      elVis: vis(d.querySelector('.draw-el')),
      drawMetaDisplay: (() => { const m = d.querySelector('.draw-meta'); return m ? getComputedStyle(m).display : ''; })(),
      badgeTop: badge ? Math.round(badge.getBoundingClientRect().top) : 0,
      cardBottom: cb ? Math.round(cb.b) : 0,
      titleTop: title ? Math.round(title.getBoundingClientRect().top) : 0,
      keysTop: keys.length ? Math.round(keys[0].getBoundingClientRect().top) : 0,
      summTop: sb ? Math.round(sb.t) : 0,
    };
  });
  const gcs = g ? getComputedStyle(g) : null;
  const de = document.documentElement;
  const ai = R.querySelector('.tr-ai[data-ai="mirror"]');
  const aiPs = ai ? [...ai.querySelectorAll('.tr-ai__body p')].filter((p) => p.getBoundingClientRect().height > 0) : [];
  const aiHead = ai ? ai.querySelector('.tr-ai__head') : null;
  const aiStory = ai ? [...ai.querySelectorAll('.tr-ai__body p:not(.tr-ai__head)')].filter((p) => p.getBoundingClientRect().height > 0) : [];
  const glance = ai ? [...ai.querySelectorAll('.tr-ai__glance li')] : [];
  const vl = R.querySelector('[data-verdict-line]');
  const head = R.querySelector('.result-head');
  const flow = R.querySelector('.flow');
  const over = [...R.querySelectorAll('#result *')].filter((e) => {
    const b = e.getBoundingClientRect(); const st = getComputedStyle(e);
    if (b.width <= 0 || b.height <= 0 || st.display === 'none' || st.visibility === 'hidden' || st.position === 'fixed') return false;
    return b.right > de.clientWidth + 0.5 || b.left < -0.5;
  }).slice(0, 6).map((e) => e.tagName + '.' + String(e.className || '').slice(0, 24));
  return {
    gridClasses: g ? String(g.className || '') : '', gridDisplay: gcs ? gcs.display : '',
    gridCols: gcs ? gcs.gridTemplateColumns : '', gridBox: box(g),
    gridScrollW: g ? g.scrollWidth : 0, gridClientW: g ? g.clientWidth : 0,
    tiles: info,
    verdict: nrm(vl ? vl.textContent : ''), verdictReady: !!(vl && vl.classList.contains('is-ai')),
    headVis: vis(head), headH: head ? Math.round(head.getBoundingClientRect().height) : 0,
    modeVis: vis(R.querySelector('.result-mode')), subjectVis: vis(R.querySelector('.result-subject')),
    qVis: vis(R.querySelector('.result-q')),
    aiVis: !!(ai && !ai.hidden && aiPs.length > 0 && !ai.classList.contains('is-loading')),
    aiTextLen: aiPs.reduce((a, p) => a + nrm(p.textContent).length, 0), aiParas: aiPs.length,
    aiHeadText: nrm(aiHead ? aiHead.textContent : ""), aiStory1: nrm(aiStory[0] ? aiStory[0].textContent : ""),
    aiStoryCount: aiStory.length,
    glanceCount: glance.length,
    flowVis: vis(flow), fsteps: flow ? flow.querySelectorAll('.fstep').length : 0,
    cardBeforeFlow: !!(g && flow && (g.compareDocumentPosition(flow) & Node.DOCUMENT_POSITION_FOLLOWING)),
    hasRevGlyph: R.innerText.indexOf('↺') !== -1,
    iw: de.clientWidth, sw: de.scrollWidth, over,
  };
}"""

WAIT_READY = """() => { const r = document.getElementById('result');
  const vl = r.querySelector('[data-verdict-line]');
  const ai = r.querySelector('.tr-ai[data-ai="mirror"]');
  const ps = ai ? [...ai.querySelectorAll('.tr-ai__body p')].filter(p => p.getBoundingClientRect().height > 0) : [];
  return !!(!r.hidden && vl && vl.classList.contains('is-ai') && vl.textContent.trim()
    && ai && !ai.hidden && !ai.classList.contains('is-loading') && ps.length >= 4
    && r.querySelectorAll('.cards-grid > .draw').length === 3); }"""


def scroll_to(page, sel, offset=120):
    page.evaluate("""(a) => { const e = document.querySelector(a.sel); if (!e) return;
      const y = e.getBoundingClientRect().top + (window.pageYOffset || 0) - a.offset;
      window.scrollTo({ top: Math.max(0, y), behavior: 'instant' }); }""", {"sel": sel, "offset": offset})
    page.wait_for_timeout(300)


def overlap_x(a, b):
    return min(a["r"], b["r"]) - max(a["l"], b["l"])


def overlap_y(a, b):
    return min(a["b"], b["b"]) - max(a["t"], b["t"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", default=os.environ.get("V94_SHOTS", ""))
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

    def shot(page, name):
        if not shots:
            return
        try:
            page.screenshot(path=os.path.join(shots, name))
        except Exception as exc:  # noqa: BLE001
            print(f"  (스크린샷 실패 {name}: {exc})")

    def make_ctx(browser, w, h, dsf=None):
        mob = w < 600
        ctx = browser.new_context(viewport={"width": w, "height": h}, locale="ko-KR", timezone_id="Asia/Seoul",
                                  device_scale_factor=dsf or (2 if mob else 1), is_mobile=True, has_touch=True)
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
        })();""" % (FIXED_MS, json.dumps(SEED, ensure_ascii=False)))
        return ctx

    def attach(page):
        page.on("console", lambda m: console_errors.append(m.text[:300]) if m.type == "error" else None)
        page.on("pageerror", lambda e: page_errors.append(str(e)[:300]))

    def draw3(browser, w, h):
        LocalHandler.calls = []
        ctx = make_ctx(browser, w, h)
        page = ctx.new_page()
        attach(page)
        page.goto(base + "/?tab=tarot", wait_until="load")
        page.wait_for_timeout(700)
        page.locator("#shuffleBtn").click()
        page.wait_for_function("() => document.querySelectorAll('#fan .fan-card').length === 12", timeout=8000)
        page.wait_for_timeout(300)
        page.locator("#autoDrawBtn").click()
        page.wait_for_function(WAIT_READY, timeout=15000)
        # v94 — 카드 세 장은 520ms 간격으로 차례로 뒤집혀 is-in(0.6s 전환)이 붙는다. 다 붙은 뒤에 잰다.
        page.wait_for_function("""() => { const d = [...document.querySelectorAll('#result .cards-grid > .draw')];
          return d.length === 3 && d.every(x => x.classList.contains('is-in')); }""", timeout=9000)
        page.wait_for_timeout(800)
        return ctx, page

    with sync_playwright() as pw:
        launch_kw = {"args": ["--no-sandbox", "--disable-gpu", "--hide-scrollbars"]}
        if chrome:
            launch_kw["executable_path"] = chrome
        browser = pw.chromium.launch(**launch_kw)

        # ==================================================================
        print("--- 5. 840×1000 (폴더블·태블릿) — 타로 3장 가로 3열 풀카드 ---")
        # ==================================================================
        ctx, page = draw3(browser, 840, 1000)
        info = page.evaluate(COLLECT)
        g = info["gridBox"]
        tiles = info["tiles"]
        check_b("840: cards-grid--n3 · display:grid · 3열 트랙",
                "cards-grid--n3" in info["gridClasses"] and info["gridDisplay"] == "grid"
                and len(info["gridCols"].split(" ")) == 3, (info["gridClasses"], info["gridDisplay"], info["gridCols"]))
        check_b("840: 카드 3장이 같은 줄(세로 위치 같음) · 왼쪽→오른쪽 순서 · 폭 220px 이상",
                len(tiles) == 3 and max(t["tile"]["t"] for t in tiles) - min(t["tile"]["t"] for t in tiles) <= 1
                and tiles[0]["tile"]["l"] < tiles[1]["tile"]["l"] < tiles[2]["tile"]["l"]
                and all(t["tile"]["w"] >= 220 for t in tiles),
                [round(t["tile"]["l"]) for t in tiles] + [round(t["tile"]["w"]) for t in tiles])
        check_b("840: 타일끼리 겹침 0 · 타일이 그리드 안(좌우)",
                all(overlap_x(tiles[i]["tile"], tiles[j]["tile"]) <= 0.5 or overlap_y(tiles[i]["tile"], tiles[j]["tile"]) <= 0.5
                    for i in range(3) for j in range(i + 1, 3))
                and all(t["tile"]["l"] >= g["l"] - 0.5 and t["tile"]["r"] <= g["r"] + 0.5 for t in tiles),
                [(round(t["tile"]["l"]), round(t["tile"]["r"])) for t in tiles] + [(round(g["l"]), round(g["r"]))])
        check_b("840: 세 타일 높이 같음(격자 stretch) · 타일 안 가로 넘침 0",
                max(t["tile"]["h"] for t in tiles) - min(t["tile"]["h"] for t in tiles) <= 1
                and all(t["scrollW"] <= t["clientW"] + 1 for t in tiles),
                ([round(t["tile"]["h"]) for t in tiles], [t["scrollW"] - t["clientW"] for t in tiles]))
        check_b("840: 타일마다 카드 그림 로드 · 카드가 타일 안에 들어옴(잘림 0) · 폭 140px 이상",
                all(t["hasCard"] and t["imgLoaded"] and t["cardBox"] is not None
                    and t["cardBox"]["l"] >= t["tile"]["l"] - 0.5 and t["cardBox"]["r"] <= t["tile"]["r"] + 0.5
                    and t["cardBox"]["t"] >= t["tile"]["t"] - 0.5 and t["cardBox"]["b"] <= t["tile"]["b"] + 0.5
                    and t["cardBox"]["w"] >= 140 for t in tiles),
                [(t["imgLoaded"], t["cardBox"] and round(t["cardBox"]["w"])) for t in tiles])
        check_b("840: 방향 배지 '정방향/역방향 · 기운(불·물·바람·흙)' 보임",
                all(t["badgeVis"] and re.match(r"^(정방향|역방향) · (불|물|바람|흙)$", t["badgeText"]) for t in tiles),
                [t["badgeText"] for t in tiles])
        check_b("840: 이름 보임 · 수 번호(.num) 숨김 · 영문 이름 포함",
                all(t["titleVis"] and t["titleText"] and t["numDisplay"] == "none" for t in tiles), [t["titleText"] for t in tiles])
        check_b("840: 핵심 키워드 3개씩 · 한 줄(nowrap) · 폭 30px 이상",
                all(t["keyCount"] == 3 and all(k["vis"] and k["w"] >= 30 and k["h"] <= 32 for k in t["keys"]) for t in tiles),
                [[(k["t"], k["w"], k["h"]) for k in t["keys"]] for t in tiles][:1])
        check_b("840: 요약(2~3줄 풀이) 보임 · 폭 170px 이상 · 글씨 13px 이상 · 1~9줄",
                all(t["summVis"] and len(t["summText"]) >= 25 and t["summW"] >= 170
                    and float(t["summFont"].replace("px", "")) >= 13 and 1 <= t["summLines"] <= 9 for t in tiles),
                [(t["summW"], t["summFont"], t["summLines"], len(t["summText"])) for t in tiles])
        check_b("840: 큰 아르카나 타일은 첫 풀이 소제목(.dh)을 숨기고 요약으로 보여 줌",
                all((not t["hasDeep"]) or t["firstDhDisplay"] == "none" for t in tiles),
                [(t["hasDeep"], t["firstDhDisplay"]) for t in tiles])
        check_b("840: 자리 제목 ① ② ③ 가운데 정렬 · 한 줄(높이 ≤ 26px)",
                all(t["posBeforeText"] != "none" and t["posLabelH"] <= 26 for t in tiles)
                and "①" in tiles[0]["posBeforeText"] and "②" in tiles[1]["posBeforeText"] and "③" in tiles[2]["posBeforeText"],
                [t["posBeforeText"] for t in tiles])
        check_b("840: 타일 안 순서 — 자리 제목 → 카드 → 배지 → 이름 → 키워드 → 요약",
                all(t["posLabelH"] and t["tile"]["t"] <= t["titleTop"] and t["cardBottom"] <= t["badgeTop"] + 1
                    and t["badgeTop"] <= t["titleTop"] and t["titleTop"] <= t["keysTop"]
                    and t["keysTop"] <= t["summTop"] + 1 for t in tiles),
                [(t["cardBottom"], t["badgeTop"], t["titleTop"], t["keysTop"], t["summTop"]) for t in tiles][:1])
        check_b("840: 가로 넘침 0 · 결과 안 화면 밖으로 나간 요소 0",
                info["sw"] <= info["iw"] and info["over"] == [] and info["gridScrollW"] <= info["gridClientW"] + 1,
                (info["sw"], info["iw"], info["over"]))
        check_b("840: AI 타로 풀이 — 네 문단 + '한눈에 보기' 3줄 통째로 표시(≥ 900자)",
                info["aiVis"] and info["aiParas"] >= 4 and info["aiTextLen"] >= 900 and info["glanceCount"] == 3,
                (info["aiVis"], info["aiParas"], info["aiTextLen"], info["glanceCount"]))
        check_b("840: AI 칸 맨 위 굵은 한 줄(headline)과 본문 첫 문장이 겹치지 않음(v94 — 본문 첫 문장 걷어 냄)",
                info["aiHeadText"].startswith("완드 2(Two of Wands) 정방향이 나와")
                and info["aiStory1"].startswith("요즘은 아침에 일어나자마자")
                and "완드 2(Two of Wands)" not in info["aiStory1"]
                and info["aiStoryCount"] >= 4,
                (info["aiHeadText"][:30], info["aiStory1"][:30], info["aiStoryCount"]))
        check_b("840: 한 줄 결론 = stub verdict · 불러오는 중 아님 · 물음 헤더 숨김(v93) · (역) 기호 없음",
                info["verdictReady"] and info["verdict"].startswith("완드 2(Two of Wands) 정방향이 나와") and info["headVis"]
                and info["headH"] <= 60 and not info["modeVis"] and not info["subjectVis"] and not info["qVis"]
                and not info["hasRevGlyph"], (info["verdict"][:40], info["headH"]))
        check_b("840: 카드 그리드 아래 세 장 흐름(.flow) · 3단계 유지 · 콘텐츠 순서 그대로",
                info["flowVis"] and info["fsteps"] == 3 and info["cardBeforeFlow"], (info["flowVis"], info["fsteps"]))
        scroll_to(page, "#verdictCard", 120)
        shot(page, "v94_840x1000_tarot_top.png")
        scroll_to(page, "#result .cards-grid", 120)
        shot(page, "v94_840x1000_cards_3col.png")
        ctx.close()

        # ==================================================================
        print("--- 5b. 큰 아르카나 3장 × 계약 주제(시드) — 주제별 깊은 풀이가 없어도 요약 빈칸 0 ---")
        # ==================================================================
        READING_C = {"id": "v94c", "ts": 1798425600000, "mode": "ask", "q": "지금 계약하고 이사해도 될까요?",
                     "topic": "contract", "topicKey": "contract", "topicLabel": "계약·문서·이사",
                     "items": [{"n": 5, "rev": False}, {"n": 21, "rev": False}, {"n": 0, "rev": False}]}
        SEED_C = dict(SEED)
        SEED_C["tarot_reading_v94c"] = json.dumps(READING_C, ensure_ascii=False)
        ctx = browser.new_context(viewport={"width": 840, "height": 1000}, locale="ko-KR", timezone_id="Asia/Seoul",
                                  device_scale_factor=1, is_mobile=False, has_touch=True)
        ctx.add_init_script("""(() => { try { const seed = %s;
          for (const [k, v] of Object.entries(seed)) localStorage.setItem(k, v); const __rk = Object.keys(seed).find(k => k.indexOf('tarot_reading_') === 0); if (__rk) sessionStorage.setItem('saju_session_reading_v1', __rk.slice(14)); } catch (e) {} })();"""
                            % json.dumps(SEED_C, ensure_ascii=False))
        page = ctx.new_page()
        attach(page)
        page.goto(base + "/?tab=all", wait_until="load")
        page.wait_for_timeout(1100)
        page.locator("#itabTarot").click()
        page.wait_for_function("() => document.querySelectorAll('#result .cards-grid > .draw').length === 3", timeout=8000)
        page.wait_for_timeout(700)
        info_c = page.evaluate(COLLECT)
        tiles_c = info_c["tiles"]
        check_b("840 계약 주제: 큰 아르카나 3장 타일 모두 카드 요약(.reading) 보임(빈칸 0 · 25자 이상) · .num 숨김 · 배지 기호",
                len(tiles_c) == 3 and all(t["summVis"] and len(t["summText"]) >= 25 and not t["hasDeep"]
                                          and t["numDisplay"] == "none" and (" · " in t["badgeText"]) for t in tiles_c)
                and "cards-grid--n3" in info_c["gridClasses"],
                [(t["summVis"], len(t["summText"]), t["hasDeep"], t["titleText"][:12]) for t in tiles_c])
        check_b("840 계약 주제: 폰트 13px 이상 · 3열 같은 줄 · 가로 넘침 0",
                all(float(t["summFont"].replace("px", "")) >= 13 for t in tiles_c)
                and max(t["tile"]["t"] for t in tiles_c) - min(t["tile"]["t"] for t in tiles_c) <= 1
                and info_c["sw"] <= info_c["iw"] and info_c["over"] == [], info_c["over"])
        ctx.close()

        # ==================================================================
        print("--- 6. 1280×900 (데스크톱) — 같은 3열 배치 ---")
        # ==================================================================
        ctx, page = draw3(browser, 1280, 900)
        info = page.evaluate(COLLECT)
        g = info["gridBox"]
        tiles = info["tiles"]
        check_b("1280: cards-grid--n3 · display:grid · 3열 · 카드 3장 같은 줄 · 겹침 0",
                "cards-grid--n3" in info["gridClasses"] and info["gridDisplay"] == "grid"
                and len(info["gridCols"].split(" ")) == 3
                and max(t["tile"]["t"] for t in tiles) - min(t["tile"]["t"] for t in tiles) <= 1
                and all(overlap_x(tiles[i]["tile"], tiles[j]["tile"]) <= 0.5 for i in range(3) for j in range(i + 1, 3)),
                (info["gridCols"], [round(t["tile"]["l"]) for t in tiles]))
        check_b("1280: 그리드 폭 700px 이상 · 타일 폭 220px 이상 · 카드 148px · 타일 안 넘침 0",
                g["w"] >= 700 and all(t["tile"]["w"] >= 220 and t["cardBox"]["w"] >= 140
                                      and t["scrollW"] <= t["clientW"] + 1 for t in tiles),
                (round(g["w"]), [round(t["tile"]["w"]) for t in tiles]))
        check_b("1280: 요약·키워드·배지 보임 · 가로 넘침 0 · AI 4문단+한눈에 보기 3줄",
                all(t["summVis"] and t["keyCount"] == 3 and t["badgeVis"] for t in tiles)
                and info["sw"] <= info["iw"] and info["over"] == [] and info["aiVis"] and info["glanceCount"] == 3,
                (info["sw"], info["iw"], info["over"]))
        scroll_to(page, "#result .cards-grid", 120)
        shot(page, "v94_1280x900_cards_3col.png")
        ctx.close()

        # ==================================================================
        print("--- 7. 390×844 (일반 폰) — 기존 세로 1열 그대로 · 글자 깨짐 0 ---")
        # ==================================================================
        ctx, page = draw3(browser, 390, 844)
        info = page.evaluate(COLLECT)
        tiles = info["tiles"]
        check_b("390: 세로 1열(flex column · grid 트랙 없음) · 카드 3장 위→아래 차례 · 겹침 0 · 타일 폭 300px 이상",
                info["gridDisplay"] == "flex" and info["gridCols"] in ("none", "")
                and len(tiles) == 3 and tiles[0]["tile"]["t"] < tiles[1]["tile"]["t"] < tiles[2]["tile"]["t"]
                and tiles[1]["tile"]["t"] >= tiles[0]["tile"]["b"] - 1 and tiles[2]["tile"]["t"] >= tiles[1]["tile"]["b"] - 1
                and all(t["tile"]["w"] >= 300 for t in tiles),
                ([round(t["tile"]["t"]) for t in tiles], [round(t["tile"]["w"]) for t in tiles]))
        check_b("390: 카드 폭 104px 그대로 · 키워드 한 줄(높이 ≤ 30px · 폭 ≥ 42px) — 2~3글자씩 깨짐 0",
                all(abs(t["cardBox"]["w"] - 104) <= 2 for t in tiles)
                and all(k["vis"] and k["h"] <= 30 and k["w"] >= 42 for t in tiles for k in t["keys"]),
                [round(t["cardBox"]["w"]) for t in tiles] + [[(k["t"], k["w"], k["h"]) for k in t["keys"]] for t in tiles][:1])
        check_b("390: 자리 제목 한 줄(높이 ≤ 26px) · 요약 보임 · 글씨 13px 이상 · 1~12줄",
                all(t["posLabelH"] <= 26 and t["summVis"] and float(t["summFont"].replace("px", "")) >= 13
                    and 1 <= t["summLines"] <= 12 for t in tiles),
                [(t["posLabelH"], t["summFont"], t["summLines"]) for t in tiles])
        check_b("390: 가로 넘침 0 · 화면 밖 요소 0",
                info["sw"] <= info["iw"] and info["over"] == [], (info["sw"], info["iw"], info["over"]))
        check_b("390: 한 줄 결론 카드 먼저 · 물음 헤더 숨김 · AI 4문단+한눈에 보기 3줄",
                info["verdictReady"] and info["headVis"] and not info["modeVis"] and not info["subjectVis"]
                and not info["qVis"] and info["aiVis"] and info["glanceCount"] == 3,
                (info["verdictReady"], info["headVis"], info["aiVis"], info["glanceCount"]))
        scroll_to(page, "#verdictCard", 110)
        shot(page, "v94_390x844_tarot_top.png")
        scroll_to(page, "#result .cards-grid", 110)
        shot(page, "v94_390x844_cards.png")
        ctx.close()

        real_console_errors = [e for e in console_errors if "503" not in e and "favicon" not in e]
        check_b("콘솔 오류(console.error) 0건", len(real_console_errors) == 0, real_console_errors[:3])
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
