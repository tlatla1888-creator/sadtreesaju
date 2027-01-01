#!/usr/bin/env python3
"""v82 검증 — 질문 100% 직결 · 만능 복붙 조언 전면 금지 · 사주 탭 중복 일간·오행 박스 제거.

정적:
  api/saju.py — V82_FOCUS_SYSTEM(TAROT_SYSTEM_PROMPT 36번) · 금지 문구 목록 · 질문 유형별 초점(직업·사람·돈) ·
                _v82_focus_block / _v82_question_kind · 다섯 칸 프롬프트에 v82 블록 포함 · 기존 가드레일 유지
  index.html — 사주 탭 solo 보기에서만 .sj-basis 숨김(상세 표 유지) · 돈 질문 주제어 보완
  sw.js · index.html · saju.html — v82 버전 표기
브라우저(stub API):
  사주 탭(?tab=saju) 결과에 .sj-basis(일간+오행 막대) 없음 · 요약 카드(#sajuBadge)는 그대로 · 상세 표 유지 ·
  질문 '보너스 300만 원, 쓸까 모을까?' → topicKey money(오늘의 흐름 아님)

실행:
    python3 test/verify_v82.py
"""
from __future__ import annotations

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

failures: list[str] = []
passed = 0
calls: list[dict] = []


def check(name, ok, detail=""):
    global passed
    if ok:
        passed += 1
    else:
        failures.append(f"{name}{' — ' + str(detail) if detail else ''}")
        print(f"  ✗ {name}" + (f" — {detail}" if detail else ""))


idx = (ROOT / "index.html").read_text(encoding="utf-8")
api_src = (ROOT / "api" / "saju.py").read_text(encoding="utf-8")
sw = (ROOT / "sw.js").read_text(encoding="utf-8")
saju_html = (ROOT / "saju.html").read_text(encoding="utf-8")

print("--- 0. 버전 표기 (v82) ---")
check("sw.js CACHE_NAME = 'saju-web-v96.3'", "const CACHE_NAME = 'saju-web-v96.3';" in sw, sw[:120])
check("sw.js 예전 이름(saju-web-v81) 없음", "saju-web-v81" not in sw, "")
check("index.html 푸터에 v96.3 표기", re.search(r"site-foot.*?v96\.3", idx) is not None, "")
check("saju.html 푸터에 v96.3 표기", re.search(r'<footer class="footer">.*?v96\.3', saju_html, re.S) is not None, "")

print("--- A. api/saju.py (v82 질문 직결·만능 복붙 금지) ---")
os.environ.pop("GEMINI_API_KEY", None)
os.environ.pop("OPENAI_API_KEY", None)
import saju as api  # noqa: E402
check("V82_FOCUS_SYSTEM 정의 + TAROT_SYSTEM_PROMPT 36번으로 추가",
      "V82_FOCUS_SYSTEM = (" in api_src and '"36. " + V82_FOCUS_SYSTEM' in api_src
      and "36. v82 질문 직결 원칙" in api.TAROT_SYSTEM_PROMPT)

sys_p = api.TAROT_SYSTEM_PROMPT
check("TAROT_SYSTEM_PROMPT에 v82 질문 직결 원칙 포함", "v82 질문 직결 원칙" in sys_p and "100% 집중" in sys_p, "")
BANNED = [
    "현재 업무 서류와 일정을 정리/점검하세요",
    "차분히 내실을 다지며 기다리세요",
    "마음을 가라앉히고 지켜보세요",
    "충동적인 결정은 피하세요",
]
check("금지 문구 4종이 V82_FOCUS_SYSTEM·시스템 프롬프트에 명시", all(b in sys_p for b in BANNED), [b for b in BANNED if b not in sys_p])
check("만능 복붙 조언 전면 금지 문구", "만능 복붙 조언 전면 금지" in sys_p and "단독으로 쓰지 않습니다" in sys_p, "")
check("질문 유형별 초점 — 이직·직업: 옮길 조건 vs 남을 조건 · 퇴사 전 확인 1가지 · 유리한 달/피할 달",
      all(x in sys_p for x in ["옮길 조건 vs 남을 조건", "퇴사·이동 전 반드시 확인할 1가지", "제안·면접·협의에 유리한 달과 피할 달"]), "")
check("질문 유형별 초점 — 상대 마음·연애: 연락 안 하는 이유 · 호감 vs 경계 온도 · 첫 한마디",
      all(x in sys_p for x in ["먼저 연락하지 않는 진짜 이유", "호감 vs 경계의 온도", "첫 한마디"]), "")
check("상대 마음: 기다리는 판정이면 서랍·물건 정리 대신 그 사람과 직접 닿는 행동",
      "기다리라는 판정이면" in api.V82_FOCUS_PERSON and "그 사람과의 관계에 직접 닿는 작은 행동" in api.V82_FOCUS_PERSON
      and "서랍이나 방 정리" in api.V82_FOCUS_PERSON, "")
check("금지 목록에 서랍·방 정리·마음 가라앉히기류 추가",
      "서랍이나 방을 정리하세요" in api.V82_FOCUS_SYSTEM and "마음을 가라앉히세요" in api.V82_FOCUS_SYSTEM, "")
check("질문 유형별 초점 — 돈·지출·투자: 쓸 조건 vs 아낼 조건 · 돈 새는 상황 · 지갑 지킬 기준",
      all(x in sys_p for x in ["쓸 조건 vs 아낄 조건", "돈이 새기 쉬운 구체적 상황", "지갑을 지킬 기준 1개"]), "")

# 기존 가드레일 유지 (한 글자도 약화 없음)
check("정확도 가드레일 상수·시스템 프롬프트 유지",
      all(x in api_src for x in ["V70_NO_FABRICATION = (", "V70_REALITY_CHECK = (", "V70_NO_CONTRADICTION = (",
                                 "V71_GANZHI_GUARD = (", "V72_TENSE_SYSTEM = (", "V81_STYLE_SYSTEM = ("])
      and all(x in sys_p for x in ["근거 꾸며내기 금지", "원금 보장 문구가 있으면 안전하다", "모순 금지",
                                    "v71 연·월 간지 경계 가드", "v81 풀이 품질 원칙"]), "")
check("v82 원칙도 가드레일 비약화를 명시", "한 글자도 약화하지 않습니다" in api.V82_FOCUS_SYSTEM, "")

FIX = ROOT / "test" / "fixtures"
p_saju = json.loads((FIX / "v81_s1_saju_payload.json").read_text(encoding="utf-8"))
p_all = json.loads((FIX / "v81_s1_all_payload.json").read_text(encoding="utf-8"))
p_tarot = json.loads((FIX / "v81_s1_tarot_payload.json").read_text(encoding="utf-8"))

QS = [("직업을 바꾸고 싶어요", "job", "job"), ("그 사람 속마음이 궁금해요", "person", "person"),
      ("보너스 300만 원, 쓸까 모을까?", "money", "money")]
for q, tk, kind in QS:
    d = dict(p_saju); d["question"] = q; d["topicKey"] = tk
    pr = api.build_tarot_prompt(d, ["weather"])
    check(f"질문 '{q}' → 질문 유형 {kind}", api._v82_question_kind(q, tk) == kind, api._v82_question_kind(q, tk))
    check(f"'{q}' 프롬프트: 질문 집중 블록 + 질문 원문 + 금지 목록",
          "[v82 질문 집중 — 이 질문에만 100% 답한다]" in pr and f'"{q}"' in pr and all(b in pr for b in BANNED), "")
    check(f"'{q}' 프롬프트: v82 시스템 원칙 + v83 직언 서사 머리말",
          "v82 질문 직결 원칙" in pr and "[v83 직언 서사 — 이 지시가 위의 ▸ 다섯 칸 안내보다 먼저입니다]" in pr, "")
check("질문 없으면 v82 질문 집중 블록 없음", "[v82 질문 집중 — 이 질문에만" not in api.build_tarot_prompt(
    {**p_saju, "question": "", "topicKey": "job"}, ["weather"]), "")
check("V82_FOCUS_JOB/PERSON/MONEY 상수 정의",
      all(x in api_src for x in ["V82_FOCUS_JOB = (", "V82_FOCUS_PERSON = (", "V82_FOCUS_MONEY = ("]), "")
check("_v82_focus_block / _v82_question_kind 정의",
      "def _v82_focus_block(" in api_src and "def _v82_question_kind(" in api_src, "")
check("돈 질문 '쓸까·모을까' 프롬프트에 양쪽 선택지 비교 지시",
      "쓸까" in api.V82_FOCUS_MONEY and "모을까" in api.V82_FOCUS_MONEY and "300만 원" in api.V82_FOCUS_MONEY, "")
check("서버 V75_TOPIC_WORDS money에 보너스·모을까·쓸까 추가",
      '"보너스"' in api_src and '"모을까"' in api_src and '"쓸까"' in api_src
      and '"저축"' in api_src, "")
# v83 — 다섯 칸(▸) 대신 이야기체 + '한눈에 보기' · 질문 직결 지시가 그와 부딪히지 않음
pr_all = api.build_tarot_prompt(p_all, ["step"])
check("v82 이후 v83 서사 형식(한눈에 보기) 유지 · 옛 ▸ 다섯 칸 소제목 · 350~450자 문단 지시 없음",
      all(h in pr_all for h in ["한눈에 보기", "시기 · ...", "피할 것 · ...", "잡을 것 · ..."])
      and all(x not in pr_all for x in ["▸ 한 줄 판정", "▸ 겉과 속 (가려운 곳 콕)", "▸ 시기 · 절대 피할 함정", "▸ 딱 1가지 행동 & 따뜻한 한마디"])
      and "350~450자 내외입니다" not in pr_all, "")

print("--- B. index.html (사주 탭 중복 박스 제거 · 돈 주제어) ---")
seg = idx[idx.find("function sajuStageHTML("):idx.find("function fusionStageHTML(")]
check("sajuStageHTML: solo일 때만 .sj-basis를 비운다(조건부 렌더)",
      "(opts.solo ? '' :" in seg and '<div class="sj-basis">' in seg, "")
check("sajuStageHTML: 상세 표(sj-rows · 오늘 부는 바람 · 사람과의 결 · 채우는 법 · 주요 합·충)는 그대로",
      all(x in seg for x in ['<ul class="sj-rows">', '오늘 부는 바람', '사람과의 결', '부족한 기운', '채우는 법', '주요 합·충']), "")
check("sajuStageHTML: solo에서 오행 막대 문구(rstage-note)도 함께 정리",
      "(opts.solo ? '에요.' : '고, 오행 막대는 년·월·일'" in seg, "")
check("프론트 TOPIC_WORDS money에 보너스·상여·저축·모을까·쓸까·아낄·지갑 추가",
      "보너스|상여|저축|모을까|쓸까|아낄|지갑" in idx, "")
check("프론트 V75_TOPIC_WORDS money에도 같은 주제어 추가",
      "'보너스', '상여', '저축', '모을까', '쓸까', '아낄', '지갑'" in idx, "")

# ---------------------------------------------------------------------------
print("--- C. 브라우저 검증(stub API) ---")
try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover
    print("playwright 가 필요합니다")
    sys.exit(1)

H3 = {"mirror": "▸ 근거 (타로 카드)", "weather": "▸ 근거 (사주 명식)", "step": "▸ 근거 (사주 명식 · 타로 카드)"}
SEC_TITLE = {"mirror": "타로 풀이", "weather": "사주 풀이", "step": "타로·사주 통합 풀이"}


def stub_body(stage):
    return (f"▸ 한 줄 판정\n{stage} 질문에 맞춘 판정 문장이에요. (일간 辛·용신 金)\n\n"
            "▸ 겉과 속 (가려운 곳 콕)\n질문 속 대상에 맞춘 문장이에요.\n\n"
            f"{H3[stage]}\n근거 문장 {stage}. (정재·일지 未)\n\n"
            "▸ 시기 · 절대 피할 함정\n시기·함정 문장.\n\n"
            "▸ 딱 1가지 행동 & 따뜻한 한마디\n행동 문장.")


class LocalHandler(http.server.SimpleHTTPRequestHandler):
    def do_POST(self):  # noqa: N802
        n = int(self.headers.get("Content-Length") or 0)
        try:
            body = json.loads(self.rfile.read(n).decode("utf-8") or "{}")
        except Exception:
            body = {}
        calls.append(body)
        stages = body.get("stages") or ["mirror", "weather", "step"]
        secs = [{"key": st, "title": SEC_TITLE.get(st, st), "body": stub_body(st)} for st in stages]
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

    def log_message(self, *a):
        pass


SEED = {
    "tarot_birth_profile": json.dumps({"y": 1967, "m": 3, "d": 8, "h": 11, "cal": "solar", "g": "male"}),
    "saju_profile_v1": json.dumps({"v": 1, "y": 1967, "m": 3, "d": 8, "hh": 11, "mm": None, "g": "male",
                                   "cal": "solar", "leap": False, "jasi": "josi", "name": "성민"}),
}


def main():
    libs = "/workspace/tmpwork/libs/usr/lib/x86_64-linux-gnu"
    if os.path.isdir(libs) and libs not in os.environ.get("LD_LIBRARY_PATH", ""):
        os.environ["LD_LIBRARY_PATH"] = libs + ((":" + os.environ.get("LD_LIBRARY_PATH", "")) if os.environ.get("LD_LIBRARY_PATH") else "")
    handler = functools.partial(LocalHandler, directory=str(ROOT))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = server.server_address[1]
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{port}"
    chrome = os.environ.get("CHROME") or "/workspace/tmpwork/chrome/chrome-linux64/chrome"
    console_errors, page_errors = [], []

    with sync_playwright() as pw:
        br = pw.chromium.launch(executable_path=chrome, args=["--no-sandbox", "--disable-gpu"])
        ctx = br.new_context(viewport={"width": 390, "height": 844}, locale="ko-KR", timezone_id="Asia/Seoul",
                             is_mobile=True, has_touch=True)
        ctx.add_init_script("(() => { try { const seed = %s; for (const [k,v] of Object.entries(seed)) localStorage.setItem(k, v); } catch(e){} })();"
                            % json.dumps(SEED, ensure_ascii=False))
        pg = ctx.new_page()
        pg.on("console", lambda m: console_errors.append(m.text[:300]) if m.type == "error" else None)
        pg.on("pageerror", lambda e: page_errors.append(str(e)[:300]))
        pg.goto(base + "/?tab=saju", wait_until="load"); pg.wait_for_timeout(900)
        pg.locator("#qInput").fill("직업을 바꾸고 싶어요"); pg.wait_for_timeout(1300)
        for _ in range(40):
            pg.wait_for_timeout(200)
            h = pg.evaluate("() => { const z = document.getElementById('sajuAskZone'); const b = z && z.querySelector('.tr-ai[data-ai=\\\"weather\\\"]'); return b && !b.hidden ? b.querySelectorAll('.tr-ai__h').length : 0; }")
            if h >= 5:
                break
        s = pg.evaluate("""() => {
          const z = document.getElementById('sajuAskZone');
          const rows = z ? [...z.querySelectorAll('.sj-rows .sj-row .sj-k')].map(e => e.textContent.trim()) : [];
          const badge = document.getElementById('sajuBadge');
          const stage = z ? z.querySelector('.rstage--saju') : null;
          return { basis: z ? z.querySelectorAll('.sj-basis').length : -1,
                   basisTop: z ? z.querySelectorAll('.sb-top').length : -1,
                   badgeSb: !!(badge && badge.querySelector('.sb')),
                   badgeGraph: !!(badge && badge.querySelector('.elgraph, .sb-bars, .elgraph__bar')),
                   rows, rowCount: rows.length,
                   labelInZone: z ? z.innerText.includes('나를 나타내는 중심 기운 · 일간') : null,
                   note: z ? (z.querySelector('.rstage-note') || {}).textContent || '' : '',
                   badge: stage ? (stage.querySelector('.rstage-no') || {}).textContent || '' : '',
                   h: z ? z.querySelectorAll('.tr-ai__h').length : 0,
                   scroll: document.documentElement.scrollWidth - document.documentElement.clientWidth };
        }""")
        check("사주 탭(solo): 중복 .sj-basis(일간+오행 막대) 0개", s["basis"] == 0 and s["basisTop"] == 0, s)
        check("사주 탭(solo): '나를 나타내는 중심 기운 · 일간' 문구 사라짐", s["labelInZone"] is False, s["labelInZone"])
        check("위 요약 카드(#sajuBadge .sb + 오행 그래프)는 그대로", s["badgeSb"] and s["badgeGraph"], s)
        check("상세 표 유지: 오늘 부는 바람 · 사람과의 결 등 행 4개 이상",
              s["rowCount"] >= 4 and "오늘 부는 바람" in s["rows"] and "사람과의 결" in s["rows"], s["rows"])
        check("solo rstage-note: 오행 막대 문구 없음", "오행 막대" not in s["note"] and s["note"].strip().endswith("이름 붙인 것이에요."), s["note"][-60:])
        check("사주 탭: 다섯 칸 소제목 5개 · 배지 ✦ · 가로 넘침 0", s["h"] == 5 and s["badge"] == "✦" and s["scroll"] <= 0, s)
        c1 = calls[-1] if calls else {}
        check("사주 API: mode sajuask · stages [weather] · detail saju · question 일치 · topicKey job",
              c1.get("mode") == "sajuask" and c1.get("stages") == ["weather"] and c1.get("detail") == "saju"
              and c1.get("question") == "직업을 바꾸고 싶어요" and c1.get("topicKey") == "job",
              {k: c1.get(k) for k in ("mode", "stages", "detail", "question", "topicKey")})

        # 돈 질문 — '오늘의 운세'로 떨어지지 않고 money 주제로
        n0 = len(calls)
        pg.locator("#qInput").fill("보너스 300만 원, 쓸까 모을까?"); pg.wait_for_timeout(1500)
        for _ in range(30):
            pg.wait_for_timeout(200)
            if len(calls) > n0:
                break
        c2 = calls[-1] if len(calls) > n0 else {}
        check("'보너스 300만 원, 쓸까 모을까?' → topicKey money · topicLabel '돈·재물 흐름'",
              c2.get("topicKey") == "money" and c2.get("topicLabel") == "돈·재물 흐름",
              {k: c2.get(k) for k in ("topicKey", "topicLabel", "topic")})
        check("돈 질문 monthly.topic.label = '돈·재물'(돈 기준 달 계산)",
              ((c2.get("monthly") or {}).get("topic") or {}).get("label") == "돈·재물",
              ((c2.get("monthly") or {}).get("topic") or {}).get("label"))

        check("콘솔 오류(console.error) 0건", len(console_errors) == 0, console_errors[:3])
        check("페이지 오류(pageerror) 0건", len(page_errors) == 0, page_errors[:3])
        ctx.close()
        br.close()

    print()
    if failures:
        print(f"FAIL — {len(failures)}건 실패 (통과 {passed}건)")
        for f in failures:
            print("  -", f)
        sys.exit(1)
    print(f"PASS — {passed}건 모두 통과")


if __name__ == "__main__":
    main()
