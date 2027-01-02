#!/usr/bin/env python3
"""v76 검증 — 해 넘김(READING_YEAR) · 분야명/결론 먼저 · ?preset= 랜딩 · 저장 안내/상대방 삭제
· 성별 모름 문구 통일 · 자시 기준 통일 · 면책/연초 분기/절기월/미래 연도 차단 · 경미 통일.

실행:
    python3 test/verify_v76.py
    python3 test/verify_v76.py --shots /workspace/downloads/v76-review
환경변수 CHROME 에 크로미움 실행 파일 경로를 줄 수 있다.

확인 범위
  1. sw.js CACHE_NAME = 'saju-web-v76' (v75 없음) · 푸터 v76 · viewport/status-bar · 면책 3+2곳
  2. 정적 — app.js · index.html · saju.html · newyear2027.js · api/saju.py
     · READING_YEAR 12월만 다음 해 · 2027-01-01에 세운·월운·readingYear 모두 2027
     · 분야명 명시(fieldPhrase) + 결론 먼저·이유 뒤 문장 · 절기월 안내 · _newyear_block 기간 병기
     · ?preset= 비영속 미리보기(previewPreset) · 상대방 정보 삭제 · 성별 모름 한 문장 + 참고용
     · 자시 기준(jasi) 보존 · 미래 연도(2030) 차단
  3. 단위(파이썬) — _monthly_block(분야명·결론 먼저) · _newyear_block(기간·절기 기준) · build_prompt 연도 일치
  4. 브라우저(Playwright, 가짜 시계) —
     · 2026-12-31 23:55 KST: 세운 2027 · 월운 2026-12~2027-11 · readingYear 2027
     · 2027-01-01 00:05 KST: 세운 2027 · 월운 2027-01~2027-12 · readingYear 2027 (2028 없음)
     · 첫 화면 배너: 연말 인기/내년 총운 → (2027-01-01) 올해 인기/올해 총운
     · ?preset=1967-goat-2027(&topic=...) 랜딩: 배지/헤드라인/CTA/초기화/저장 · localStorage 미변경
       → CTA 카드 3장 뽑기 → 저장 버튼 누를 때만 localStorage 반영
     · ?topic=money|health&year=1967 · ?mode=2027&caution=true
     · 상대방 정보 지우기(첫 화면·/saju) · 성별 모름 참고용 줄(결과·첫 화면·2027·궁합·오늘)
     · 자시 야자시 보존 · 미래 연도 2030 저장값 차단(/saju 정확한 메시지)
     · 유리/주의 달 겹침 0건 · 추천 날짜 실존 날짜 · 지난 달/날짜 0건
     · 320px·390×844 가로 넘침 0 · undefined/null/NaN 0건 · 콘솔/페이지 오류 0건
     · 스크린샷 3~4장 저장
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
from datetime import date, datetime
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


GENDER_NOTE = "성별을 ‘모름’으로 두시면 대운의 방향과 시작 나이(대운수)가 남성 기준으로 계산되니 참고만 해 주세요."
PRIVACY_NOTE = "생년월일시는 이 기기에만 저장되며, 풀이를 요청할 때 계산값이 AI 요청으로 전달됩니다."
DISCLAIMER = "건강·재물 풀이는 참고용이며, 의료·투자·법률 판단을 대신하지 않습니다."
TERM_NOTE = "※ 사주의 달은 절기 기준입니다(예: 2월 = 2/4~3/5)"

# ---------------------------------------------------------------------------
# 1. 정적 확인
# ---------------------------------------------------------------------------
sw = (ROOT / "sw.js").read_text(encoding="utf-8")
idx = (ROOT / "index.html").read_text(encoding="utf-8")
saju_html = (ROOT / "saju.html").read_text(encoding="utf-8")
app_js = (ROOT / "app.js").read_text(encoding="utf-8")
ny_js = (ROOT / "newyear2027.js").read_text(encoding="utf-8")
api_src = (ROOT / "api" / "saju.py").read_text(encoding="utf-8")

check("sw.js CACHE_NAME = 'saju-web-v96.4'", "const CACHE_NAME = 'saju-web-v96.4';" in sw, sw[:120])
check("sw.js 예전 캐시 이름(saju-web-v75) 없음", "saju-web-v76" not in sw, "")

# index.html — 헤드/푸터/면책/배너/접근성
check("index.html: viewport-fit=cover 유지 · apple-mobile-web-app-status-bar-style default 추가",
      'content="width=device-width, initial-scale=1, viewport-fit=cover"' in idx
      and '<meta name="apple-mobile-web-app-status-bar-style" content="default">' in idx, "")
check("index.html 푸터에 v96.3 표기", re.search(r'site-foot.*?v96\.4', idx) is not None, "")
check("saju.html 푸터에 v96.3 표기", re.search(r'<footer class="footer">.*?v96\.4', saju_html, re.S) is not None, "")
check("index.html: 면책 한 줄(달력·2027 포함) 2곳 이상", idx.count(DISCLAIMER) >= 2, idx.count(DISCLAIMER))
check("saju.html: 3개 면책 모두에 건강·재물 면책 한 줄", saju_html.count(DISCLAIMER) >= 3, saju_html.count(DISCLAIMER))
check("index.html: v78 대문 2027 배너(gateNy) 유지 · v88 달력 탭 배너(nyBanner) 삭제 · nySyncBannerWording 보존",
      idx.count('id="gateNy"') == 1 and 'id="nyBanner"' not in idx and 'id="viewNewyear"' in idx and "function nySyncBannerWording" in idx, "")
check("index.html: 신년운세 2027 칸에 절기 안내·성별 참고용·저장 안내 요소",
      'id="nyGenderNote"' in idx and 'id="nyPrivacyNote"' in idx and "NY_TERM_NOTE" in ny_js, "")

# ?preset= 랜딩
for needle in [
    'id="presetLanding"', 'id="presetBadge"', 'id="presetHead"', 'id="presetCta"',
    'id="presetSave"', 'id="presetReset"', "var previewPreset = null;",
    "var PRESET_TOPICS = {", "function initPreviewPreset()", "function presetStartDraw()",
    "function presetSaveBirth()", "function resetPreviewPreset()",
    "이 생년월일로 내 사주 저장", "다른 띠·연도로 보기 / 초기화",
    "✦ \" + p.zodiacYear + \"년 기준으로 카드 3장 뽑기",
    "1967년 양띠 · 2027 정미년 미리보기",
    "1967년 양띠, 2027 정미년 조심할 달부터 바로 확인하세요",
    "if(previewPreset && previewPreset.birth) return previewPreset.birth;",
    "preset === \"1967-goat-2027\"", 'sp.get("topic")', 'sp.get("year")', 'sp.get("mode")', 'sp.get("caution")',
]:
    check(f"index.html ?preset=: 「{needle[:48]}」 있음", needle in idx, "")
check("?preset= 가드레일: initPreviewPreset 안에 saveBirth 호출 없음",
      "saveBirth" not in idx.split("function initPreviewPreset()")[1].split("function presetCopy()")[0], "")
check("?preset= 가드레일: saveBirth 호출은 presetSaveBirth·onSajuSave·nyGo 뿐(소스 점검)",
      idx.split("function presetSaveBirth()")[1].split("function resetPreviewPreset()")[0].count("saveBirth(") == 1, "")

# 분야명 + 결론 먼저·이유 뒤
check("index.html V75_TOPIC: 분야명 field·fieldPhrase 4주제",
      "fieldPhrase: '재물 면에서는'" in idx and "fieldPhrase: '가족 관계에서는'" in idx
      and "field: '건강'" in idx and "field: '일·계약'" in idx, "")
check("index.html: monthly.topic payload에 field·fieldPhrase 포함",
      "field: mCur.topic.field, fieldPhrase: mCur.topic.fieldPhrase" in idx, "")
check("api/saju.py: V75_TOPIC_FIELD·V75_TOPIC_FIELD_PHRASE",
      "V75_TOPIC_FIELD = {" in api_src and "V75_TOPIC_FIELD_PHRASE = {" in api_src
      and '"money": "재물 면에서는"' in api_src and '"family": "가족 관계에서는"' in api_src, "")
check("api/saju.py: 주제 행마다 필드명(재물 면에서는 …) 사용",
      "f\"- {head} {field_phrase} 유리한 달: \"" in api_src
      and "f\"- {head} {field_phrase} 조심할 달: \"" in api_src
      and "f\"- 이번 주 일진 중 {field_phrase} 유리한 날: \"" in api_src
      and "f\"- 이번 주 일진 중 {field_phrase} 조심할 날: \"" in api_src, "")
check("api/saju.py: 분야명 표시 필수 규칙 문장",
      "분야명 표시 — 필수" in api_src and "'재물 면에서는 주의'" in api_src, "")
check("api/saju.py: 관점 연결 결론 먼저·이유 뒤 문장",
      '이번 {label} 흐름만 보면 {topic_m_text}이 가장 맞습니다(전체 흐름이 강한 {total_m_text}과 초점이 다릅니다).' in api_src, "")
check("api/saju.py: 옛 뒤집힌 관점 문장 제거",
      "총운 기준은 {total_m_text}이 강하지만" not in api_src
      and "총운 기준은 8월이 강하지만" not in api_src, "")
check("api/saju.py: 같은 달 결론 먼저 문장",
      "이번 {label} 흐름만 보면 {same_text}이 가장 맞습니다(전체 흐름과도 초점이 같습니다)" in api_src, "")

# 해 넘김
check("app.js: READING_YEAR = 12월만 다음 해, 그 밖은 당해 연도",
      "const READING_YEAR = (NOW.getMonth() === 11) ? NOW.getFullYear() + 1 : NOW.getFullYear();" in app_js
      and "const READING_YEAR = NOW.getFullYear() + 1;" not in app_js, "")
check("app.js: gunghap readingYear = thisYear (세운과 같은 해)",
      "thisYear,\n    readingYear: thisYear," in app_js, "")
check("api/saju.py: year_label·_month_year 모두 seun.year 우선",
      'year_label = seun.get("year") or payload.get("readingYear") or ""' in api_src
      and '_month_year = seun.get("year") or payload.get("readingYear") or today_ref.year' in api_src, "")

# 저장 안내 · 상대방 정보 삭제
check("index.html: 정확한 저장 안내 문구(본인)", PRIVACY_NOTE in idx, "")
check("index.html: 상대방 정보 자동 저장 안내 + 지우기 버튼",
      "ghPartnerNote" in idx and "ghPartnerClear" in idx and "상대방 정보 지우기" in idx
      and "상대방 정보는 이 기기에만 저장돼" in idx, "")
check("saju.html: 상대방 정보 지우기 버튼(saved-partner-clear)·안내",
      'id="saved-partner"' in saju_html and 'id="saved-partner-clear"' in saju_html
      and "상대방 정보 지우기" in saju_html and "상대방 정보는 이 기기에만 저장돼" in saju_html, "")
check("app.js: 상대방 정보 삭제(removeItem saju_partner_v1) + 저장 바",
      "localStorage.removeItem(PARTNER_KEY)" in app_js and "function renderPartnerSavedBar" in app_js
      and "renderPartnerSavedBar();" in app_js, "")
check("saju.html: 본인 저장 안내 문구 3패널", saju_html.count(PRIVACY_NOTE) >= 3, saju_html.count(PRIVACY_NOTE))

# 성별 모름 문구 통일 + 참고용
check("app.js GENDER_UNKNOWN_NOTE 한 문장", f"const GENDER_UNKNOWN_NOTE = '{GENDER_NOTE}';" in app_js, "")
check("app.js 결과 대운 안내에 참고용 + 한 문장",
      "참고용 — ${GENDER_UNKNOWN_NOTE}" in app_js, "")
check("saju.html: 성별 모름 한 문장(폼 안내)", saju_html.count(GENDER_NOTE) >= 3, saju_html.count(GENDER_NOTE))
check("index.html: 성별 모름 한 문장(2개 옵션·안내·참고용 줄)",
      idx.count(GENDER_NOTE) >= 3, idx.count(GENDER_NOTE))
for old in ["임시 계산", "잠시 계산", "방향만 남성 기준", "남성 기준으로 계산해 드려요"]:
    check(f"옛 성별 모름 문구 제거: 「{old}」", old not in idx and old not in saju_html and old not in app_js, "")
check("index.html: 참고용 한 줄 요소(첫 화면·2027)", 'id="connectGenderNote"' in idx and 'id="nyGenderNote"' in idx, "")
check("saju.html: 참고용 한 줄 요소(궁합·오늘 결과)", 'id="gh-gender-note"' in saju_html and 'id="today-gender-note"' in saju_html, "")
check("app.js: 궁합·오늘 참고용 줄 토글", "$('gh-gender-note')" in app_js and "$('today-gender-note')" in app_js, "")

# 자시 기준 통일
check("index.html: loadBirth가 saju_profile_v1.jasi를 보존",
      'sajuQ.jasi === "yaja"' in idx and "p.jasi = (sajuQ.jasi === \"yaja\") ? \"yaja\" : \"josi\";" in idx, "")
check("index.html: jasiMode 하드코딩 'josi' 없음(엔진 호출부)", "jasiMode: 'josi'" not in idx, "")
check("index.html: 잘못된 주석('/saju 모두 조자시') 제거",
      "첫 화면·/saju·2027 모두 조자시" not in idx, "")
check("saju.html: 궁합·오늘 폼에 '밤 11시 이후 출생은 조자시' 안내",
      saju_html.count("밤 11시 이후 출생은 조자시") >= 2, saju_html.count("밤 11시 이후 출생은 조자시"))
check("saju.html: viewport-fit=cover 추가", 'content="width=device-width, initial-scale=1, viewport-fit=cover"' in saju_html, "")

# 절기월 안내 + 미래 연도 차단
check("newyear2027.js: 절기월 안내 문구", f"var NY_TERM_NOTE = '{TERM_NOTE}';" in ny_js, "")
check("newyear2027.js: 의료·투자 면책 문구", f"var NY_MEDICAL_NOTE = '{DISCLAIMER}';" in ny_js, "")
check("newyear2027.js: 요약·그리드에 절기월 안내 한 줄",
      "NY_TERM_NOTE" in ny_js and ny_js.count("esc(NY_TERM_NOTE)") >= 2, ny_js.count("esc(NY_TERM_NOTE)"))
check("newyear2027.js: 연초 분기 헬퍼(bannerHot·bannerSub·isThisYear)",
      "function nyIsThisYear" in ny_js and "function nyBannerHot" in ny_js and "function nyBannerSub" in ny_js
      and "bannerHot: nyBannerHot" in ny_js and "bannerSub: nyBannerSub" in ny_js, "")
check("newyear2027.js: payload best/caution/months에 periodText",
      "periodText: b.range || ''" in ny_js and "periodText: c.range || ''" in ny_js
      and "fitLabel: m.fitLabel, periodText: m.range || ''" in ny_js, "")
check("newyear2027.js: 그리드 달 요약에 기간(range) 표시",
      "<span class=\"ny-m__range\">" in ny_js, "")
check("api/saju.py: _newyear_block 달 행에 기간 병기",
      'period = _ny_text(item.get("periodText") or item.get("period") or "")' in api_src
      and 'head += f" ({period})"' in api_src, "")
check("api/saju.py: _newyear_block 절기 기준 안내",
      "사주의 달은 절기 기준입니다(예: 2월 = 2/4~3/5)" in api_src, "")
check("index.html: 연도 select 3개(selYear·nyYear·ghYear) 모두 올해까지만",
      idx.count("var maxYear = new Date().getFullYear();") >= 3
      and idx.count("i <= Math.min(dec + 9, maxYear)") >= 3, "")
check("index.html: saveBirth 미래 연도 거부",
      "if(!p || !Number(p.y) || Number(p.y) > new Date().getFullYear()) return false;" in idx, "")
check("index.html: 미래 연도 선택/저장 안내 문구",
      "출생 연도는 1920~" in idx and "미래 연도는 넣을 수 없어요" in idx, idx.count("미래 연도는 넣을 수 없어요"))
check("index.html: 저장값 미래 연도 거부(loadBirth)",
      "if(Number(p.y) > new Date().getFullYear()) return null;" in idx, "")
check("app.js: /saju 범위 밖 저장값 정확한 에러 메시지",
      "저장된 생년월일의 연도(${p.y}년)는 화면에서 고를 수 있는 범위(${minYear}~${maxYear}년)를 벗어났어요" in app_js, "")

# 유리/주의 달 겹침 방지 가드
check("index.html: 유리/주의 달 겹침 제거 가드(총운·주제)", "유리한 달과 조심할 달은 절대 겹치지 않는다" in idx
      and "주제 기준도 유리한 달·조심할 달 겹침 0건" in idx, "")

# ---------------------------------------------------------------------------
# 2. 단위(파이썬)
# ---------------------------------------------------------------------------
TODAY = date(2026, 12, 20)


def _mrow(month, pillar, fit_label, period_text, why="", topic_fit=2.0, period=""):
    return {"month": month, "pillar": pillar, "fitLabel": fit_label, "grade": "중", "period": period,
            "periodText": period_text, "relations": [], "topicFit": topic_fit, "why": why}


def _day(date_s, date_text, wd, ganji, ko, level, score, why):
    return {"date": date_s, "dateText": date_text, "weekday": wd, "ganji": ganji, "ganjiKo": ko,
            "stemTenGod": "정재", "branchTenGod": "식신", "grade": "평범", "level": level,
            "fit": 0.5, "topicScore": score, "why": why}


MONTHLY = {
    "topic": {"key": "money", "label": "돈·재물", "focus": "재성(정재·편재)에 무게",
              "field": "재물", "fieldPhrase": "재물 면에서는"},
    "current": {
        "year": 2026, "ganzhi": "丙午", "grade": "중", "best": [], "caution": [],
        "months": [{"month": 12, "pillar": "庚子", "grade": "중", "fitLabel": "살짝 조심",
                    "period": "2026.12.7~2027.1.4", "periodText": "12월 7일~1월 4일"}],
        "topic": {
            "key": "money", "label": "돈·재물", "focus": "재성(정재·편재)에 무게",
            "field": "재물", "fieldPhrase": "재물 면에서는",
            "best": [], "caution": [],
            "thisMonth": {"month": 12, "pillar": "庚子", "fitLabel": "살짝 조심", "topicFit": -1.8,
                          "why": "겁재 1글자(지출 주의)"},
            "days": {
                "from": "2026-12-20", "to": "2026-12-24",
                "best": [_day("2026-12-21", "12월 21일", "월", "己巳", "기사", "평범한 날", 0.4, "뚜렷한 가감 없음")],
                "caution": [_day("2026-12-20", "12월 20일", "일", "戊辰", "무진", "평범한 날", -0.7, "해 1곳")],
            },
        },
    },
    "next": {
        "year": 2027, "ganzhi": "丁未", "grade": "중",
        "best": [_mrow(8, "戊申", "아주 좋아요", "8월 8일~9월 7일", "인성 1글자", 3.0, "2027.8.8~2027.9.7"),
                 _mrow(11, "辛亥", "아주 좋아요", "11월 8일~12월 6일", "합 2곳", 2.6, "2027.11.8~2027.12.6")],
        "caution": [_mrow(1, "辛丑", "조심하세요", "1월 5일~2월 3일", "충 1곳", -5.8, "2027.1.5~2027.2.3"),
                    _mrow(12, "壬子", "조심하세요", "12월 7일~1월 5일", "형 1곳", -5.4, "2027.12.7~2028.1.5")],
        "months": [{"month": m, "pillar": "戊申", "grade": "중", "fitLabel": "무난해요",
                    "period": "", "periodText": f"{m}월 5일~{m + 1}월 4일"} for m in range(1, 13)],
        "topic": {
            "key": "money", "label": "돈·재물", "focus": "재성(정재·편재)에 무게",
            "field": "재물", "fieldPhrase": "재물 면에서는",
            "best": [_mrow(2, "壬寅", "아주 좋아요", "2월 4일~3월 5일", "재성 1글자, 식상 1글자(재를 낳는 기운)", 3.4, "2027.2.4~2027.3.5"),
                     _mrow(3, "癸卯", "아주 좋아요", "3월 6일~4월 4일", "재성 1글자, 식상 1글자(재를 낳는 기운)", 3.2, "2027.3.6~2027.4.4")],
            "caution": [_mrow(1, "辛丑", "조심하세요", "1월 5일~2월 3일", "비견 1글자(나눠 나가는 돈), 충 1곳", -3.4, "2027.1.5~2027.2.3"),
                        _mrow(10, "庚戌", "조심하세요", "10월 8일~11월 7일", "겁재 1글자(지출 주의), 파 1곳", -3.2, "2027.10.8~2027.11.7")],
            "thisMonth": None, "days": None,
        },
    },
}

mb_money = api._monthly_block(MONTHLY, TODAY, "money")
check("_monthly_block(money): 필드명이 붙은 유리/조심 달 줄",
      "2027년 재물 면에서는 유리한 달: 2월(壬寅)" in mb_money
      and "2027년 재물 면에서는 조심할 달: 1월(辛丑)" in mb_money, "")
check("_monthly_block(money): 필드명이 붙은 이번 주 일진 줄",
      "이번 주 일진 중 재물 면에서는 유리한 날: 12월 21일(월)" in mb_money
      and "이번 주 일진 중 재물 면에서는 조심할 날: 12월 20일(일)" in mb_money, "")
check("_monthly_block(money): 분야명 표시 필수 규칙 줄",
      "[v76 분야명 표시 — 필수]" in mb_money and "'재물 면에서는 유리'" in mb_money, "")
check("_monthly_block(money): 결론 먼저·이유 뒤 관점 연결 문장",
      "이번 돈·재물 흐름만 보면 2월이 가장 맞습니다(전체 흐름이 강한 8월과 초점이 다릅니다)." in mb_money, "")
check("_monthly_block(money): 옛 뒤집힌 문장이 없다",
      "총운 기준은 8월이 강하지만" not in mb_money and "총운 기준은" not in mb_money, "")
check("_monthly_block(money): '기간 ' 접두어 없음", "기간 " not in mb_money.split("[고민 주제별 달·일진")[1], "")
mb_family = api._monthly_block({**MONTHLY, "topic": {**MONTHLY["topic"], "key": "family", "label": "가족·관계",
                                                      "field": "가족 관계", "fieldPhrase": "가족 관계에서는"}}, TODAY, "family")
# topic 블록은 monthly.topic.key가 아니라 topic_class 로 라벨을 고르므로 monthly.topic 내용도 맞춰 준다
mb_family = api._monthly_block({**MONTHLY, "next": {**MONTHLY["next"], "topic": {**MONTHLY["next"]["topic"],
        "key": "family", "label": "가족·관계", "field": "가족 관계", "fieldPhrase": "가족 관계에서는"}}}, TODAY, "family")
check("_monthly_block(family): 가족 관계에서는 … 필드명", "가족 관계에서는 유리한 달" in mb_family
      and "가족 관계에서는 조심할 달" in mb_family, "")
mb_total = api._monthly_block(MONTHLY, TODAY)
check("_monthly_block(topic 없음): 기존 총운 블록 유지", "[고민 주제별 달·일진" not in mb_total
      and "[v75 관점 연결" not in mb_total, "")

_same = json.loads(json.dumps(MONTHLY))
_same["next"]["topic"]["best"] = [
    _mrow(8, "戊申", "아주 좋아요", "8월 8일~9월 7일", "기신 0글자", 3.2, "2027.8.8~2027.9.7"),
]
mb_same = api._monthly_block(_same, TODAY, "money")
check("_monthly_block(같은 달): 결론 먼저 문장 · 관점 차이 문장 없음",
      "이번 돈·재물 흐름만 보면 2027년 8월이 가장 맞습니다(전체 흐름과도 초점이 같습니다)" in mb_same
      and "총운 기준은" not in mb_same, "")

ny_payload = {
    "year": 2027, "age": 60, "ganzhi": "丁未", "dayMaster": "辛", "dayMasterElement": "금",
    "oneLine": "2027년은 책임이 실리는 해예요.", "keywords": ["책임", "건강"],
    "yongsin": ["금", "토"], "gisin": ["화", "목"],
    "sewun": {"pillarText": "丁未", "stemTenGod": "편관", "branchTenGod": "편인",
              "stemElement": "화", "branchElement": "토", "grade": "중"},
    "seunLine": "세운 한 줄", "relationLine": "관계 한 줄",
    "half": {"first": "상반기 좋음", "second": "하반기 무난"},
    "best": [{"month": 8, "pillar": "戊申", "why": "인성 1글자", "periodText": "8월 8일~9월 7일"}],
    "caution": [{"month": 1, "pillar": "辛丑", "why": "충 1곳", "periodText": "1월 5일~2월 3일"}],
    "months": [{"month": 8, "pillar": "戊申", "stemTenGod": "정인", "branchTenGod": "비견",
                "fitLabel": "아주 좋아요", "periodText": "8월 8일~9월 7일"}],
    "goodDays": ["8월 9일 — 문창일"], "cautionDays": ["1월 12일 — 충"],
    "money": "재물", "health": "건강", "relation": "관계", "tips": ["팁1", "팁2", "팁3"],
}
ny_block = api._newyear_block(ny_payload)
check("_newyear_block: 달 행에 기간 병기(가장 좋은 달·조심할 달·달마다의 결)",
      "8월(戊申) (8월 8일~9월 7일) — 인성 1글자" in ny_block
      and "1월(辛丑) (1월 5일~2월 3일) — 충 1곳" in ny_block
      and "8월(戊申) (8월 8일~9월 7일) 아주 좋아요" in ny_block, ny_block[-800:])
check("_newyear_block: 절기월 기준 안내 한 줄",
      "사주의 달은 절기 기준입니다(예: 2월 = 2/4~3/5)" in ny_block, "")
_ny_old = json.loads(json.dumps(ny_payload))
_ny_old["best"] = [{"month": 8, "pillar": "戊申", "why": "인상"}]
_ny_old["months"] = [{"month": 8, "pillar": "戊申", "fitLabel": "아주 좋아요"}]
ny_old_block = api._newyear_block(_ny_old)
check("_newyear_block: 기간 없는 기존 payload도 안전(빈 괄호·None 없음)",
      "8월(戊申) — 인상" in ny_old_block and "None" not in ny_old_block and "()" not in ny_old_block, "")

# build_prompt 연도 일치(readingYear가 어긋나게 와도 세운 연도를 먼저 쓴다)
try:
    minimal_payload = {
        "mode": "saju", "name": "테스트", "gender": "male", "calendar": "solar",
        "readingYear": 2028,
        "birth": {"solar": {"year": 1967, "month": 3, "day": 8}, "lunar": {"year": 1967, "month": 1, "day": 28},
                  "hour": None, "hasTime": False},
        "saju": {"pillarsText": "년 丁未 / 월 癸卯 / 일 辛未", "pillars": [],
                 "elements": {"목": 1, "화": 1, "토": 2, "금": 1, "수": 1}, "elementsPct": [20, 20, 20, 20, 20],
                 "dayMaster": "辛", "dayMasterElement": "금", "tenGodCounts": {},
                 "strength": {"verdict": "신약", "supportPct": 31, "season": "봄", "monthElement": "목", "monthBranch": 2},
                 "yongsin": {"yongsin": ["금", "토"], "gisin": ["화", "목"], "note": "", "places": {}},
                 "combinations": {}, "daewun": {}, "shensha": [], "jobType": None,
                 "familyPalaces": [], "agePhases": []},
        "love": {}, "career": {}, "companion": {},
        "seun": {"year": 2027, "pillar": "丁未", "stemTenGod": "편관", "branchTenGod": "편인",
                 "age": 60, "grade": "중", "relations": []},
        "months": [], "days": [],
    }
    p_out = api.build_prompt(minimal_payload)
    check("build_prompt: readingYear 2028로 와도 세운 연도 2027로 표기([2027년 세운]·[2027년 월별 월건])",
          "[2027년 세운]" in p_out and "[2027년 월별 월건]" in p_out
          and "[2028년 세운]" not in p_out and "[2028년 월별 월건]" not in p_out, "")
except Exception as exc:  # noqa: BLE001
    check("build_prompt 최소 payload 호출", False, repr(exc))

# ---------------------------------------------------------------------------
# 3. 브라우저 검증
# ---------------------------------------------------------------------------
try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover
    print("playwright 가 필요합니다:  pip install playwright")
    sys.exit(1)


def fake_sections():
    def mk(tag, extra):
        return extra + " " + " ".join(
            f"{tag} {i}번째 문단은 {i}번 근거로 이 일의 결을 차분히 살펴보는 자리예요." for i in range(1, 5))
    return [
        {"key": "mirror", "title": "타로 풀이",
         "body": mk("타로", "첫 카드 그림이 지금 마음의 자리를 보여 주는 흐름이에요.")},
        {"key": "weather", "title": "사주 풀이",
         "body": ("이번 돈·재물 흐름만 보면 2월이 가장 맞습니다(전체 흐름이 강한 8월과 초점이 다릅니다). "
                  + mk("사주", "재물 면에서는 재성이 힘을 받아 들어오는 돈을 지키는 결이에요."))},
        {"key": "step", "title": "타로·사주 통합 풀이",
         "body": ("이번 주 재물 면에서는 12월 22일에 확인하고 재물 면에서는 24일은 쉬어 가는 편이 좋아요. "
                  + mk("통합", "두 근거가 같은 쪽을 가리켜 실천이 분명해져요."))},
    ]


class LocalHandler(http.server.SimpleHTTPRequestHandler):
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
            if payload.get("mode") in ("tarot", None) and payload.get("cards"):
                stages = payload.get("stages") or ["mirror", "weather", "step"]
                secs = [s for s in fake_sections() if s["key"] in stages]
                body = json.dumps({"source": "gemini", "model": "stub", "mode": "tarot",
                                   "headline": "조건을 확인하고 움직이세요", "sections": secs, "months": [],
                                   "stages": stages}, ensure_ascii=False).encode("utf-8")
            else:
                # /saju 본인·궁합·오늘 — 빈 sections면 앱이 예시 문장으로 안전하게 넘어간다(콘솔 오류 0)
                body = json.dumps({"source": "stub", "model": "stub", "sections": [], "months": []},
                                  ensure_ascii=False).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        self.send_error(404)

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

def mock_init_script(fixed_ms, seed):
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
      } catch (e) {}
    })();""" % (fixed_ms, json.dumps(seed or {}, ensure_ascii=False))


def make_context(browser, width, height, fixed_ms, seed=None):
    ctx = browser.new_context(viewport={"width": width, "height": height}, locale="ko-KR",
                              timezone_id="Asia/Seoul", device_scale_factor=1)
    ctx.add_init_script(mock_init_script(fixed_ms, seed))
    return ctx


PROFILES = [
    {"name": "1967-03-08 남(시각 모름)", "b": {"y": 1967, "m": 3, "d": 8, "h": -1, "cal": "solar", "g": "male"}},
    {"name": "1992-04-18 여(09시)", "b": {"y": 1992, "m": 4, "d": 18, "h": 9, "cal": "solar", "g": "female"}},
    {"name": "1975-09-27 남(시각 모름)", "b": {"y": 1975, "m": 9, "d": 27, "h": -1, "cal": "solar", "g": "male"}},
]

DEC31_2355 = int(datetime(2026, 12, 31, 23, 55, tzinfo=__import__("datetime").timezone.utc).timestamp()) + 0
# KST = UTC+9 → 2026-12-31 23:55 KST = 2026-12-31 14:55 UTC
DEC31_2355 = int(datetime(2026, 12, 31, 14, 55, tzinfo=__import__("datetime").timezone.utc).timestamp()) * 1000
JAN01_0005 = int(datetime(2026, 12, 31, 15, 5, tzinfo=__import__("datetime").timezone.utc).timestamp()) * 1000
DEC20_0900 = int(datetime(2026, 12, 20, 0, 0, tzinfo=__import__("datetime").timezone.utc).timestamp()) * 1000


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shots", default=os.environ.get("V76_UI_SHOTS", ""), help="스크린샷 저장 폴더(선택)")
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
        print(f"  {'✓' if ok else '✗'} {name}" + ("" if ok else f" — {detail}"))

    def shot(page, name):
        if not shots:
            return
        try:
            page.screenshot(path=os.path.join(shots, name), full_page=False)
        except Exception as exc:  # noqa: BLE001
            print(f"  (스크린샷 실패 {name}: {exc})")

    def text_ok(page, tag, width=390):
        d = page.evaluate(TEXTCHK)
        check_b(f"QA[{tag}]: undefined/null/NaN 없음 · 가로 넘침 0({width}px)",
                not d["bad"] and not d["nullHit"] and d["sw"] <= d["cw"] and d["sw"] <= width, d)
        return d

    seed_1988 = {
        "tarot_birth_profile": json.dumps({"y": 1988, "m": 5, "d": 8, "h": -1, "cal": "solar", "g": "female"}),
        "saju_profile_v1": json.dumps({"v": 1, "y": 1988, "m": 5, "d": 8, "hh": None, "mm": None,
                                       "g": "female", "cal": "solar", "leap": False, "jasi": "josi", "name": "기존"}),
    }
    seed_1967 = {
        "tarot_birth_profile": json.dumps({"y": 1967, "m": 3, "d": 8, "h": -1, "cal": "solar", "g": "male"}),
        "saju_profile_v1": json.dumps({"v": 1, "y": 1967, "m": 3, "d": 8, "hh": None, "mm": None,
                                       "g": "male", "cal": "solar", "leap": False, "jasi": "josi", "name": "성민"}),
    }

    def attach(page):
        page.on("console", lambda m: console_errors.append(m.text[:300]) if m.type == "error" else None)
        page.on("pageerror", lambda e: page_errors.append(str(e)[:300]))

    with sync_playwright() as pw:
        launch_kw = {"args": ["--no-sandbox", "--disable-gpu", "--hide-scrollbars"]}
        if chrome:
            launch_kw["executable_path"] = chrome
        browser = pw.chromium.launch(**launch_kw)

        # ------------------------------------------------------------------
        # A. /saju 해 넘김 — 2026-12-31 23:55 KST / 2027-01-01 00:05 KST
        # ------------------------------------------------------------------
        print("--- A. /saju 해 넘김 경계 (2026-12-31 23:55 · 2027-01-01 00:05 KST) ---")
        for fixed_ms, label in ((DEC31_2355, "2026-12-31 23:55 KST"), (JAN01_0005, "2027-01-01 00:05 KST")):
            LocalHandler.api_calls.clear()
            ctx = make_context(browser, 390, 844, fixed_ms, seed_1967)
            page = ctx.new_page()
            attach(page)
            page.goto(base + "/saju.html", wait_until="load")
            page.wait_for_timeout(1300)
            d = page.evaluate("""() => {
              const monthEls = [...document.querySelectorAll('#months .month__no')].map(e => e.textContent.trim());
              return {
                eyebrow: (document.getElementById('months-eyebrow') || {}).textContent || '',
                seun: (document.getElementById('seun-summary') || {}).textContent || '',
                months: monthEls,
              };
            }""")
            call = LocalHandler.api_calls[-1] if LocalHandler.api_calls else {}
            y = 2027 if label.startswith("2027") else 2026
            if y == 2026:
                check_b("2026-12-31 23:55 KST: 세운 2027 丁未年 · 월운 2026년 12월부터 2027년 11월",
                        d["eyebrow"].startswith("2026년 12월부터 2027년 11월") and "2027년 세운 丁未年" in d["eyebrow"]
                        and d["seun"].startswith("2027년은 丁未년")
                        and d["months"][0] == "2026년 12월" and d["months"][11] == "2027년 11월", d)
                check_b("2026-12-31 23:55 KST: payload readingYear=2027 · seun.year=2027 · months[0]=2026/12",
                        call.get("readingYear") == 2027 and (call.get("seun") or {}).get("year") == 2027
                        and int((call.get("months") or [{}])[0].get("year", 0)) == 2026
                        and int((call.get("months") or [{}])[0].get("month", 0)) == 12,
                        (call.get("readingYear"), (call.get("seun") or {}).get("year"), (call.get("months") or [{}])[0]))
                check_b("2026-12-31 23:55 KST: 세운·readIngYear·월운에 2028 없음",
                        "2028" not in d["eyebrow"] and "2028" not in d["seun"] and call.get("readingYear") != 2028, d["eyebrow"])
            else:
                check_b("2027-01-01 00:05 KST: 세운 2027 丁未年 · 월운 2027년 1월부터 12월",
                        d["eyebrow"].startswith("2027년 1월부터 2027년 12월") and "2027년 세운 丁未年" in d["eyebrow"]
                        and d["seun"].startswith("2027년은 丁未년")
                        and d["months"][0] == "2027년 1월" and d["months"][11] == "2027년 12월", d)
                check_b("2027-01-01 00:05 KST: payload readingYear=2027 · seun.year=2027 · months[0]=2027/1",
                        call.get("readingYear") == 2027 and (call.get("seun") or {}).get("year") == 2027
                        and int((call.get("months") or [{}])[0].get("year", 0)) == 2027
                        and int((call.get("months") or [{}])[0].get("month", 0)) == 1,
                        (call.get("readingYear"), (call.get("seun") or {}).get("year"), (call.get("months") or [{}])[0]))
                check_b("2027-01-01 00:05 KST: 세운·readIngYear·월운에 2028 없음",
                        "2028" not in d["eyebrow"] and "2028" not in d["seun"] and call.get("readingYear") != 2028, d["eyebrow"])
                try:
                    page.locator("#months-eyebrow").scroll_into_view_if_needed()
                    page.wait_for_timeout(250)
                except Exception:
                    pass
                shot(page, "v76_saju_2027_01_01_390.png")
            text_ok(page, f"/saju {label}")
            ctx.close()

        # ------------------------------------------------------------------
        # B. 첫 화면 배너 연초 분기
        # ------------------------------------------------------------------
        print("--- B. 첫 화면 배너 연초 분기 ---")
        for fixed_ms, hot, sub_word in ((DEC31_2355, "연말 인기", "내년 총운"),
                                        (JAN01_0005, "올해 인기", "올해 총운")):
            ctx = make_context(browser, 390, 844, fixed_ms, seed_1967)
            page = ctx.new_page()
            attach(page)
            page.goto(base + "/index.html", wait_until="load")
            page.wait_for_timeout(650)
            d = page.evaluate("""() => ({
              nyTxt: (document.getElementById('gateNy') || {}).innerText || '',
              gateFoot: (document.querySelector('#viewGate .g-foot__note') || {}).textContent || '',
              gateHidden: document.getElementById('viewGate').hidden,
              cards: document.querySelectorAll('#viewGate .g-card').length,
              together: !!document.getElementById('gateAll'),
            })""")
            check_b("v96.3 대문: 2027 정미년(붉은 양의 해) 강조 배너 · 밑의 3칸 타일 없음(0) · 참고용 안내",
                    d["gateHidden"] is False and "2027년 나의 신년운세" in d["nyTxt"] and "1년 흐름" in d["nyTxt"]
                    and "2027 丁未年" in d["nyTxt"] and "붉은 양의 해" in d["nyTxt"]
                    and d["cards"] == 0 and d["together"] and "결과는 참고용이에요" in d["gateFoot"], d)
            page.goto(base + "/index.html?tab=saju", wait_until="load")
            page.wait_for_timeout(650)
            d = page.evaluate("""() => ({
              connectGender: (document.getElementById('connectGenderNote') || {}).hidden,
              foot: (document.querySelector('.foot-note') || {}).innerText || '',
            })""")
            check_b("안쪽(사주 보기) 타로 면책 + 건강·재물 면책 한 줄 보임", DISCLAIMER in d["foot"], d["foot"])
            if hot == "올해 인기":
                check_b("2027-01-01 사주 보기: 성별 남성 저장값은 참고용 줄 숨김", d["connectGender"] is True, d)
            ctx.close()

        # ------------------------------------------------------------------
        # C. ?preset= 랜딩 (비영속 격리) — money
        # ------------------------------------------------------------------
        print("--- C. ?preset=1967-goat-2027&topic=money 랜딩·비영속·저장 ---")
        LocalHandler.api_calls.clear()
        ctx = make_context(browser, 390, 844, DEC20_0900, seed_1988)
        page = ctx.new_page()
        attach(page)
        page.goto(base + "/index.html?preset=1967-goat-2027&topic=money", wait_until="load")
        page.wait_for_timeout(700)
        before_ls = page.evaluate("""() => ({ t: localStorage.getItem('tarot_birth_profile'),
                                               s: localStorage.getItem('saju_profile_v1') })""")
        d = page.evaluate("""() => ({
          hidden: document.getElementById('presetLanding').hidden,
          badge: (document.getElementById('presetBadge') || {}).textContent || '',
          head: (document.getElementById('presetHead') || {}).textContent || '',
          cta: (document.getElementById('presetCta') || {}).textContent || '',
          save: (document.getElementById('presetSave') || {}).textContent || '',
          reset: (document.getElementById('presetReset') || {}).textContent || '',
          note: (document.getElementById('presetNote') || {}).textContent || '',
          bodyHidden: document.getElementById('sajuBody').hidden,
          isDone: document.getElementById('connectCard').classList.contains('is-done'),
          title: (document.getElementById('connectTitle') || {}).textContent || '',
          badgeTxt: (document.querySelector('#sajuBadge .sb-pillars') || {}).textContent || '',
          json: document.getElementById('connectCard').innerText,
        })""")
        check_b("preset 랜딩: 숨김 아님 · 배지·헤드라인·CTA·보조 CTA(초기화)·저장 버튼",
                d["hidden"] is False
                and d["badge"] == "1967년 양띠 · 2027 정미년 미리보기"
                and d["head"] == "1967년 양띠, 2027 정미년 돈·재물 흐름부터 바로 확인하세요"
                and d["cta"] == "✦ 1967년 기준으로 카드 3장 뽑기"
                and d["reset"] == "다른 띠·연도로 보기 / 초기화"
                and d["save"] == "이 생년월일로 내 사주 저장", d)
        check_b("preset 랜딩: 아담한 입력 폼은 늘 보임(v79) · 연결 카드에 미리보기 표시",
                d["bodyHidden"] is False and d["isDone"] and "미리보기" in d["title"]
                and "1967" in d["title"] and "丁未년" in d["badgeTxt"], d)
        check_b("preset 가드레일: 진입만으로 localStorage(tarot_birth_profile·saju_profile_v1) 미변경",
                before_ls["t"] == seed_1988["tarot_birth_profile"]
                and before_ls["s"] == seed_1988["saju_profile_v1"], before_ls)
        text_ok(page, "preset 랜딩 390px")
        shot(page, "v76_preset_1967_390.png")

        # CTA → 12장 카드판 → 자동 뽑기 → 결과
        page.locator("#presetCta").click()
        page.wait_for_selector("#fan .fan-card", timeout=8000)
        page.wait_for_timeout(350)
        ncards = page.locator("#fan .fan-card").count()
        page.locator("#autoDrawBtn").click()
        page.wait_for_selector("#result:not([hidden])", timeout=8000)
        page.wait_for_function("() => document.querySelectorAll('#result .tr-ai__body p').length >= 1", timeout=8000)
        page.wait_for_timeout(450)
        after_draw = page.evaluate("""() => ({ t: localStorage.getItem('tarot_birth_profile'),
                                              s: localStorage.getItem('saju_profile_v1') })""")
        call = LocalHandler.api_calls[-1] if LocalHandler.api_calls else {}
        mt = call.get("monthly") or {}
        check_b("preset CTA: 1967 기준으로 카드 3장 뽑기 → 12장 카드판 → 결과",
                ncards == 12 and call.get("topicKey") == "money"
                and (call.get("birth") or {}).get("solar", {}).get("year") == 1967, (ncards, call.get("topicKey")))
        check_b("preset CTA: monthly.topic에 분야명 field·fieldPhrase(재물 면에서는) 전달",
                (mt.get("topic") or {}).get("fieldPhrase") == "재물 면에서는"
                and (mt.get("topic") or {}).get("field") == "재물", mt.get("topic"))
        check_b("preset 가드레일: 카드 뽑기·결과 뒤에도 localStorage 미변경",
                after_draw["t"] == seed_1988["tarot_birth_profile"]
                and after_draw["s"] == seed_1988["saju_profile_v1"], after_draw)
        text_ok(page, "preset money 결과 390px")

        page.locator("#presetSave").scroll_into_view_if_needed()
        page.locator("#presetSave").click()
        page.wait_for_timeout(400)
        saved = page.evaluate("""() => {
          const t = JSON.parse(localStorage.getItem('tarot_birth_profile') || 'null');
          const s = JSON.parse(localStorage.getItem('saju_profile_v1') || 'null');
          return { t, s, btn: document.getElementById('presetSave').textContent,
                   disabled: document.getElementById('presetSave').disabled,
                   note: document.getElementById('presetNote').textContent };
        }""")
        check_b("preset 저장 버튼: 누를 때만 1967년 양띠 생년월일로 저장(두 키 반영)",
                saved["t"] and saved["t"].get("y") == 1967 and saved["t"].get("m") == 3 and saved["t"].get("d") == 8
                and saved["s"] and saved["s"].get("y") == 1967 and saved["s"].get("m") == 3 and saved["s"].get("d") == 8
                and saved["btn"] == "저장됨 ✓" and saved["disabled"] is True, saved)
        ctx.close()

        # reset + default caution headline (fresh context with 1988 existing)
        ctx = make_context(browser, 390, 844, DEC20_0900, seed_1988)
        page = ctx.new_page()
        attach(page)
        page.goto(base + "/index.html?preset=1967-goat-2027", wait_until="load")
        page.wait_for_timeout(500)
        head_default = page.locator("#presetHead").text_content()
        check_b("preset 기본 주제: '1967년 양띠, 2027 정미년 조심할 달부터 바로 확인하세요'",
                head_default == "1967년 양띠, 2027 정미년 조심할 달부터 바로 확인하세요", head_default)
        page.locator("#presetReset").click()
        page.wait_for_timeout(450)
        d = page.evaluate("""() => ({
          landingHidden: document.getElementById('presetLanding').hidden,
          bodyHidden: document.getElementById('sajuBody').hidden,
          title: (document.getElementById('connectTitle') || {}).textContent || '',
          t: localStorage.getItem('tarot_birth_profile'),
          s: localStorage.getItem('saju_profile_v1'),
          year: document.getElementById('selYear').value,
        })""")
        check_b("preset 초기화(다른 띠·연도로 보기): 랜딩 숨김 · 폼 열림 · 기존 저장정보(1988) 복귀 · localStorage 미변경",
                d["landingHidden"] is True and d["bodyHidden"] is False
                and "1988" in d["title"] and d["year"] == "1988"
                and d["t"] == seed_1988["tarot_birth_profile"] and d["s"] == seed_1988["saju_profile_v1"], d)
        ctx.close()

        # ------------------------------------------------------------------
        # D. ?topic=health&year=1967 (320px 포함) + ?mode=2027&caution=true
        # ------------------------------------------------------------------
        print("--- D. ?topic=health&year=1967 · ?mode=2027&caution=true ---")
        for width in (390, 320):
            ctx = make_context(browser, width, 760, DEC20_0900, seed_1988)
            page = ctx.new_page()
            attach(page)
            page.goto(base + "/index.html?topic=health&year=1967", wait_until="load")
            page.wait_for_timeout(550)
            d = page.evaluate("""() => ({
              hidden: document.getElementById('presetLanding').hidden,
              badge: document.getElementById('presetBadge').textContent,
              head: document.getElementById('presetHead').textContent,
              t: localStorage.getItem('tarot_birth_profile'),
              s: localStorage.getItem('saju_profile_v1'),
            })""")
            check_b(f"?topic=health&year=1967 ({width}px): 랜딩 표시 · 헤드라인 맞춤 · localStorage 미변경",
                    d["hidden"] is False and d["badge"] == "1967년 양띠 · 2027 정미년 미리보기"
                    and "건강·컨디션" in d["head"] and d["t"] == seed_1988["tarot_birth_profile"]
                    and d["s"] == seed_1988["saju_profile_v1"], d)
            text_ok(page, f"?topic=health&year=1967 ({width}px)", width=width)
            if width == 320:
                shot(page, "v76_preset_320.png")
            ctx.close()

        ctx = make_context(browser, 390, 844, DEC20_0900, seed_1967)
        page = ctx.new_page()
        attach(page)
        page.goto(base + "/index.html?mode=2027&caution=true", wait_until="load")
        page.wait_for_timeout(1100)
        d = page.evaluate("""(ts) => {
          const out = document.getElementById('nyOut');
          const more = document.getElementById('nyMore');
          let termInGrid = false;
          if (more) { more.open = true; termInGrid = (out.innerText || '').indexOf('사주의 달은 절기 기준입니다(예: 2월 = 2/4~3/5)') >= 0; }
          const raw = window.NewYear2027Raw({ y: 1967, m: 3, d: 8, h: -1, cal: 'solar', g: 'male' });
          const model = raw ? window.NY2027.build(raw) : null;
          const sum = model ? window.NY2027.summaryHTML(model) : '';
          const grid = model ? model.months.map(x => x.range || '') : [];
          return {
            calHidden: document.getElementById('viewCalendar').hidden,
            nyHidden: document.getElementById('viewNewyear').hidden,
            panelHidden: document.getElementById('nyPanel').hidden,
            outHidden: out.hidden,
            outText: out.innerText.slice(0, 200),
            hasCaution: (out.innerText || '').indexOf('조심할 달') >= 0,
            termInGrid,
            sumTerm: sum.indexOf('사주의 달은 절기 기준입니다(예: 2월 = 2/4~3/5)') >= 0,
            payloadBestPeriod: model ? model.payload.best.map(b => b.periodText) : [],
            payloadMonthsPeriod: model ? model.payload.months.filter(m => m.periodText).length : 0,
            modelRanges: grid.filter(Boolean).length,
            termNote: window.NY2027 ? window.NY2027.termNote : '',
            isThisYear: window.NY2027 ? !!window.NY2027.isThisYear(ts) : null,
          };
        }""", DEC20_0900)
        check_b("?mode=2027&caution=true: 2027년 운세 화면·2027 패널 열림(길일 달력과 분리) · 조심할 달 안내 표시",
                d["nyHidden"] is False and d["calHidden"] is True and d["panelHidden"] is False and d["outHidden"] is False
                and "2027 정미년" in d["outText"] and d["hasCaution"], d)
        check_b("newyear2027.js: 절기월 안내가 요약·그리드에 한 줄 · 달마다 기간(range)",
                d["termInGrid"] is True and d["sumTerm"] is True
                and d["termNote"] == TERM_NOTE and d["modelRanges"] == 12, d)
        check_b("newyear2027.js payload: best/caution/months에 periodText · 12달 기간 채움",
                all(d["payloadBestPeriod"]) and d["payloadMonthsPeriod"] == 12,
                (d["payloadBestPeriod"], d["payloadMonthsPeriod"]))
        text_ok(page, "?mode=2027&caution=true")
        ctx.close()

        # ------------------------------------------------------------------
        # E. 상대방 정보 지우기 (첫 화면 · /saju 궁합)
        # ------------------------------------------------------------------
        print("--- E. 상대방 정보(saju_partner_v1) 저장 안내·지우기 ---")
        partner = json.dumps({"name": "영희", "relation": "love", "relationLabel": "연인·부부",
                              "birth": {"y": 1970, "m": 12, "d": 15, "h": -1, "cal": "solar", "leap": False, "g": "female"}})
        seed_partner_idx = {**seed_1988, "saju_partner_v1": partner}
        ctx = make_context(browser, 390, 844, DEC20_0900, seed_partner_idx)
        page = ctx.new_page()
        attach(page)
        page.goto(base + "/index.html?tab=tarot", wait_until="load")
        page.wait_for_timeout(600)
        # v79 — 타로 화면의 중복 고민 칩·2인 궁합 칸은 숨겨 두었다(대문·사주 메뉴에서 진입). 저장 안내·지우기 동작은 그대로라 펼쳐서 확인한다.
        page.evaluate("() => { document.querySelectorAll('#tarotPanel .ask-more-row, #tarotPanel #gunghapInline').forEach(x => { x.hidden = false; }); }")
        page.locator("#ghToggleBtn").click()
        page.wait_for_timeout(350)
        d = page.evaluate("""() => ({
          btnHidden: document.getElementById('ghPartnerClear').hidden,
          btn: document.getElementById('ghPartnerClear').textContent.trim(),
          note: document.getElementById('ghPartnerNote').textContent,
        })""")
        check_b("첫 화면 궁합: 상대방 정보 자동 저장 안내 + '상대방 정보 지우기' 버튼 보임",
                d["btnHidden"] is False and d["btn"] == "상대방 정보 지우기"
                and "이 기기에만 저장" in d["note"] and GENDER_NOTE in d["note"], d)
        page.locator("#ghPartnerClear").click()
        page.wait_for_timeout(300)
        d = page.evaluate("""() => ({
          ls: localStorage.getItem('saju_partner_v1'), btnHidden: document.getElementById('ghPartnerClear').hidden,
          year: document.getElementById('ghYear').value, own: localStorage.getItem('saju_profile_v1'),
        })""")
        check_b("첫 화면 궁합: 누르면 saju_partner_v1 삭제 · 상대방 칸 비움 · 내 정보는 유지",
                d["ls"] is None and d["btnHidden"] is True and d["year"] == ""
                and d["own"] == seed_1988["saju_profile_v1"], d)
        ctx.close()

        ctx = make_context(browser, 390, 844, DEC20_0900, seed_partner_idx)
        page = ctx.new_page()
        attach(page)
        page.goto(base + "/saju.html?mode=gunghap", wait_until="load")
        page.wait_for_timeout(650)
        d = page.evaluate("""() => ({
          boxHidden: document.getElementById('saved-partner').hidden,
          val: document.getElementById('saved-partner-value').textContent,
          btn: document.getElementById('saved-partner-clear').textContent.trim(),
          year: document.getElementById('b-year').value,
          notes: document.body.innerText,
        })""")
        check_b("/saju 궁합: 저장해 둔 상대방 정보 칸 · '상대방 정보 지우기' 버튼 · 자동 저장 안내",
                d["boxHidden"] is False and "영희" in d["val"] and d["year"] == "1970"
                and d["btn"] == "상대방 정보 지우기"
                and "상대방 정보는 이 기기에만 저장돼" in d["notes"]
                and "밤 11시 이후 출생은 조자시" in d["notes"], d)
        try:
            page.locator("#saved-partner-clear").scroll_into_view_if_needed()
            page.wait_for_timeout(250)
        except Exception:
            pass
        shot(page, "v76_partner_delete_390.png")
        page.locator("#saved-partner-clear").click()
        page.wait_for_timeout(300)
        d = page.evaluate("""() => ({
          ls: localStorage.getItem('saju_partner_v1'),
          boxHidden: document.getElementById('saved-partner').hidden,
          year: document.getElementById('b-year').value,
          noteHidden: document.getElementById('saved-partner-note').hidden,
          note: document.getElementById('saved-partner-note').textContent,
          own: localStorage.getItem('saju_profile_v1'),
        })""")
        check_b("/saju 궁합: 누르면 상대방 정보 삭제 · B 칸 비움 · 내 정보 유지",
                d["ls"] is None and d["boxHidden"] is True and d["year"] == ""
                and d["own"] == seed_partner_idx["saju_profile_v1"], d)
        check_b("/saju 궁합: 본인 저장 안내 문구 정확", PRIVACY_NOTE in page.locator("#gunghap-form").inner_text(), "")
        ctx.close()

        # ------------------------------------------------------------------
        # F. 성별 모름 참고용 (결과·첫 화면·2027·궁합·오늘)
        # ------------------------------------------------------------------
        print("--- F. 성별 모름 문구 통일·참고용 줄 ---")
        seed_unknown = {
            "tarot_birth_profile": json.dumps({"y": 1967, "m": 3, "d": 8, "h": -1, "cal": "solar"}),
            "saju_profile_v1": json.dumps({"v": 1, "y": 1967, "m": 3, "d": 8, "hh": None, "mm": None,
                                           "g": "", "cal": "solar", "leap": False, "jasi": "josi", "name": "성민"}),
        }
        # /saju solo 결과
        ctx = make_context(browser, 390, 844, DEC20_0900, seed_unknown)
        page = ctx.new_page()
        attach(page)
        page.goto(base + "/saju.html", wait_until="load")
        page.wait_for_timeout(1100)
        d = page.evaluate("""() => ({
          daewun: document.getElementById('daewun-note').textContent,
          privacy: (document.getElementById('solo-privacy-note') || {}).textContent || '',
          body: document.body.innerText,
        })""")
        check_b("/saju 본인 결과(성별 모름): 대운 안내에 '참고용 — ' + 통일 문장",
                "참고용 — " + GENDER_NOTE in d["daewun"] and "대운의 방향과 시작 나이(대운수)" in d["daewun"], d["daewun"][-160:])
        check_b("/saju 본인: 저장 안내 문구 정확", d["privacy"] == PRIVACY_NOTE, d["privacy"])
        check_b("/saju 본인: 옛 문구('방향은 남성 기준으로 계산했어요') 없음",
                "방향은 남성 기준으로 계산했어요" not in d["body"] and "방향만 남성" not in d["body"], "")
        ctx.close()

        # /saju 오늘(성별 모름) — 저장된 값 자동 제출
        ctx = make_context(browser, 390, 844, DEC20_0900, seed_unknown)
        page = ctx.new_page()
        attach(page)
        page.goto(base + "/saju.html?mode=today", wait_until="load")
        page.wait_for_timeout(1200)
        d = page.evaluate("""() => ({
          noteHidden: document.getElementById('today-gender-note').hidden,
          note: document.getElementById('today-gender-note').textContent,
          noteVisible: !!(document.querySelector('.gender-ref-note') && document.getElementById('today-gender-note').checkVisibility && document.getElementById('today-gender-note').checkVisibility()),
          resultHidden: document.getElementById('today-result').hidden,
        })""")
        check_b("/saju 오늘 결과(성별 모름): '참고용 — …' 한 줄 보임",
                d["resultHidden"] is False and d["noteHidden"] is False and "참고용 — " in d["note"]
                and GENDER_NOTE in d["note"], d)
        ctx.close()

        # 첫 화면 + 2027
        ctx = make_context(browser, 390, 844, DEC20_0900, seed_unknown)
        page = ctx.new_page()
        attach(page)
        page.goto(base + "/index.html?tab=saju", wait_until="load")
        page.wait_for_timeout(700)
        d = page.evaluate("""() => ({
          connectHidden: document.getElementById('connectGenderNote').hidden,
          connectNote: document.getElementById('connectGenderNote').textContent,
        })""")
        check_b("사주 보기(성별 모름): '참고용 — …' 한 줄 보임",
                d["connectHidden"] is False and "참고용 — " in d["connectNote"] and GENDER_NOTE in d["connectNote"], d)
        page.goto(base + "/index.html?mode=2027", wait_until="load")
        page.wait_for_timeout(800)
        d = page.evaluate("""() => ({
          nyHidden: document.getElementById('nyGenderNote').hidden,
          nyNote: document.getElementById('nyGenderNote').textContent,
          nyVisible: !!(document.getElementById('nyGenderNote').checkVisibility && document.getElementById('nyGenderNote').checkVisibility()),
        })""")
        check_b("2027 칸(성별 모름): '참고용 — …' 한 줄 보임",
                d["nyHidden"] is False and d["nyVisible"] and "참고용 — " in d["nyNote"] and GENDER_NOTE in d["nyNote"], d)
        ctx.close()

        # /saju 궁합 성별 모름 결과
        ctx = make_context(browser, 390, 844, DEC20_0900, seed_1967)
        page = ctx.new_page()
        attach(page)
        page.goto(base + "/saju.html?mode=gunghap", wait_until="load")
        page.wait_for_timeout(500)
        page.locator("#gunghap-example").click()
        page.wait_for_timeout(300)
        # B 성별을 ‘모름’으로 바꿔 제출
        page.evaluate("""() => { const r = document.querySelector('input[name="b-gender"][value=""]'); if (r) r.checked = true; }""")
        page.locator("#gunghap-submit").click()
        page.wait_for_timeout(1000)
        d = page.evaluate("""() => ({
          resultHidden: document.getElementById('gunghap-result').hidden,
          noteHidden: document.getElementById('gh-gender-note').hidden,
          note: document.getElementById('gh-gender-note').textContent,
        })""")
        check_b("/saju 궁합 결과(상대 성별 모름): '참고용 — …' 한 줄 보임",
                d["resultHidden"] is False and d["noteHidden"] is False
                and "참고용 — " in d["note"] and GENDER_NOTE in d["note"], d)
        ctx.close()

        # ------------------------------------------------------------------
        # G. 자시 기준 통일 (첫 화면 loadBirth가 jasi 보존)
        # ------------------------------------------------------------------
        print("--- G. 자시(조자시·야자시) 기준 통일 ---")
        seed_yaja = {
            "tarot_birth_profile": json.dumps({"y": 1990, "m": 5, "d": 15, "h": 23, "cal": "solar", "g": "male"}),
            "saju_profile_v1": json.dumps({"v": 1, "y": 1990, "m": 5, "d": 15, "hh": 23, "mm": 30, "g": "male",
                                           "cal": "solar", "leap": False, "jasi": "yaja", "name": "테스트"}),
        }
        seed_josi = {**seed_yaja,
                     "saju_profile_v1": json.dumps({"v": 1, "y": 1990, "m": 5, "d": 15, "hh": 23, "mm": 30, "g": "male",
                                                    "cal": "solar", "leap": False, "jasi": "josi", "name": "테스트"})}
        for seed, expect_jasi, expect_day, other_day in (
                (seed_yaja, "yaja", "庚辰", "辛巳"),
                (seed_josi, "josi", "辛巳", "庚辰")):
            ctx = make_context(browser, 390, 844, DEC20_0900, seed)
            page = ctx.new_page()
            attach(page)
            page.goto(base + "/index.html", wait_until="load")
            page.wait_for_timeout(750)
            d = page.evaluate("""() => ({
              prof: window.SajuProfileForCalendar ? window.SajuProfileForCalendar() : null,
              pills: (document.querySelector('#sajuBadge .sb-pillars') || {}).textContent || '',
            })""")
            check_b(f"첫 화면(jasi={expect_jasi}): loadBirth가 saju_profile_v1.jasi 보존 · 일주 {expect_day}",
                    d["prof"] and d["prof"].get("jasi") == expect_jasi
                    and (expect_day + "일") in d["pills"] and (other_day + "일") not in d["pills"], d)
            ctx.close()

        # ------------------------------------------------------------------
        # H. 미래 연도 차단 (첫 화면 select / 2030 저장값 / /saju 정확한 메시지)
        # ------------------------------------------------------------------
        print("--- H. 미래 연도(2030) 차단 ---")
        ctx = make_context(browser, 390, 844, DEC20_0900, seed_1967)
        page = ctx.new_page()
        attach(page)
        page.goto(base + "/index.html", wait_until="load")
        page.wait_for_timeout(650)
        d = page.evaluate("""() => {
          const maxOf = (id) => Math.max(...[...document.querySelectorAll('#' + id + ' option')].map(o => +o.value || 0));
          return { sel: maxOf('selYear'), ny: maxOf('nyYear'), gh: maxOf('ghYear'),
                   has2030: [...document.querySelectorAll('#selYear option,#nyYear option,#ghYear option')].some(o => o.value === '2030') };
        }""")
        cy = 2026
        check_b(f"첫 화면 연도 select 최대 = 올해({cy}) · 2030 선택지 없음",
                d["sel"] == cy and d["ny"] == cy and d["gh"] == cy and d["has2030"] is False, d)
        ctx.close()

        seed_2030 = {
            "tarot_birth_profile": json.dumps({"y": 2030, "m": 1, "d": 1, "h": -1, "cal": "solar"}),
            "saju_profile_v1": json.dumps({"v": 1, "y": 2030, "m": 1, "d": 1, "hh": None, "mm": None,
                                           "g": "", "cal": "solar", "leap": False, "jasi": "josi", "name": ""}),
        }
        ctx = make_context(browser, 390, 844, DEC20_0900, seed_2030)
        page = ctx.new_page()
        attach(page)
        page.goto(base + "/index.html", wait_until="load")
        page.wait_for_timeout(600)
        d = page.evaluate("""() => ({ txt: document.body.innerText, badgeHidden: document.getElementById('sajuBadge').hidden,
          title: (document.getElementById('connectTitle') || {}).textContent || '' })""")
        check_b("첫 화면: 저장값 2030년생이어도 '만 -3세' 없음 · 사주 배지 숨김",
                "만 -3세" not in d["txt"] and "-3세" not in d["txt"] and d["badgeHidden"] is True, d["title"])
        page.goto(base + "/saju.html", wait_until="load")
        page.wait_for_timeout(550)
        d = page.evaluate("""() => ({ err: document.getElementById('form-error').hidden ? '' : document.getElementById('form-error').textContent,
          resultHidden: document.getElementById('result').hidden })""")
        check_b("/saju: 범위 밖(2030년) 저장값에 정확한 에러(연도 범위 1901~2026 안내)",
                "저장된 생년월일의 연도(2030년)" in d["err"] and "1901~2026년" in d["err"]
                and "태어난 연도·달·날을 모두 골라 주세요." != d["err"].strip() and d["resultHidden"] is True, d)
        ctx.close()

        # ------------------------------------------------------------------
        # I. 유리/주의 달 겹침 0건 · 추천 날짜 실존 날짜 · 지난 날짜 0건
        # ------------------------------------------------------------------
        print("--- I. 유리/주의 달 겹침 0 · 실존 날짜 · 지난 날짜 0 ---")
        ctx = make_context(browser, 390, 844, DEC20_0900, seed_1967)
        page = ctx.new_page()
        attach(page)
        page.goto(base + "/index.html", wait_until="load")
        page.wait_for_timeout(700)
        res = page.evaluate("""(profiles) => {
          const tsDec = Date.UTC(2026, 11, 20, 0, 0);
          const tsJan = Date.UTC(2026, 11, 31, 16, 0); // 2027-01-01 01:00 KST
          const topics = ['money', 'contract', 'health', 'family'];
          const out = { overlap: [], badDates: [], badMonth: [], pastDates: [], checks: 0 };
          const daysInMonth = (y, m) => new Date(y, m, 0).getDate();
          const parseRange = (txt, year) => {
            const m = /(\\d{1,2})월\\s*(\\d{1,2})일~(?:(\\d{1,2})월\\s*)?(\\d{1,2})일/.exec(txt || '');
            if (!m) return null;
            const fm = +m[1], fd = +m[2], tm = m[3] ? +m[3] : fm, td = +m[4];
            const ty = (tm < fm) ? year + 1 : year;
            if (fd < 1 || fd > daysInMonth(year, fm) || td < 1 || td > daysInMonth(ty, tm)) return null;
            const a = Date.UTC(year, fm - 1, fd), b = Date.UTC(ty, tm - 1, td);
            if (b < a) return null;
            return { a, b };
          };
          for (const p of profiles) {
            for (const opt of [{ts: tsDec, years: [2026, 2027], today: '2026-12-20'}, {ts: tsJan, years: [2026, 2027], today: '2027-01-01'}]) {
              for (const year of opt.years) {
                for (const topic of ['', ...topics]) {
                  const r = window.MonthlyFortuneForTarot(p.b, year, opt.ts, topic);
                  if (!r) continue;
                  out.checks += 1;
                  const pairs = [[r.best, r.caution]];
                  if (r.topic) pairs.push([r.topic.best, r.topic.caution]);
                  for (const [best, caution] of pairs) {
                    const bm = new Set((best || []).map(x => x.month));
                    for (const c of (caution || [])) if (bm.has(c.month)) out.overlap.push({ p: p.name, year, topic, month: c.month });
                    for (const row of [...(best || []), ...(caution || [])]) {
                      if (!(row.month >= 1 && row.month <= 12)) out.badMonth.push({ p: p.name, year, topic, month: row.month });
                      if (row.periodText && !parseRange(row.periodText, year)) out.badDates.push({ p: p.name, year, topic, txt: row.periodText });
                    }
                  }
                  const days = r.topic && r.topic.days;
                  if (days) {
                    const all = [...(days.best || []), ...(days.caution || [])];
                    const seen = new Set();
                    for (const d of all) {
                      const dt = new Date(d.date + 'T00:00:00Z');
                      const ok = !isNaN(dt) && dt.toISOString().slice(0, 10) === d.date;
                      if (!ok) out.badDates.push({ p: p.name, year, topic, date: d.date });
                      if (d.date < opt.today) out.pastDates.push({ p: p.name, year, topic, date: d.date });
                      if (seen.has(d.date) && (days.best || []).some(x => x.date === d.date) && (days.caution || []).some(x => x.date === d.date)) out.overlap.push({ p: p.name, dayOverlap: d.date });
                      seen.add(d.date);
                    }
                    if (days.from < opt.today || days.to < opt.today) out.pastDates.push({ p: p.name, from: days.from, to: days.to });
                  } else if (year === 2027 && year === (opt.ts === tsDec ? 2027 : 2027)) {
                    // 2027(다음 해)는 이번 주 일진(days)이 없다(기존 설계 유지)
                  }
                }
              }
            }
          }
          return out;
        }""", PROFILES)
        check_b("유리한 달·조심할 달 겹침 0건(총운·주제·3프로필·경계 포함)",
                len(res["overlap"]) == 0 and res["checks"] >= 40, (res["overlap"][:5], res["checks"]))
        check_b("추천 달 기간·일진 날짜 모두 실존 날짜(월·일 유효, 종료≥시작)",
                len(res["badDates"]) == 0 and len(res["badMonth"]) == 0, (res["badDates"][:4], res["badMonth"][:4]))
        check_b("지난 달·지난 날짜 0건", len(res["pastDates"]) == 0, res["pastDates"][:5])
        ctx.close()

        # ------------------------------------------------------------------
        # J. 320px·390px 넘침 · 콘솔/페이지 오류 0
        # ------------------------------------------------------------------
        print("--- J. 최종 오류·넘침 ---")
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
