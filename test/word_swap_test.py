"""명리 용어 일상어 치환(_plain_words) 단위 테스트 — 낱말 경계와 조사 맞춤.

실행: python3 test/word_swap_test.py     (pytest 없이도 돈다: pytest test/word_swap_test.py 도 가능)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "api"))
import saju as api  # noqa: E402


# 2026-12-05 라이브에서 뭉개진 문장: '메시지'→'메앞날의 자리', '복잡하시지요'→'복잡하앞날의 자리요'
KEEP = [
    "그 메시지를 보냈어요",
    "그 메시지가 아직 안 왔어요",
    "복잡하시지요",
    "오늘은 좀 바쁘시지요",
    "지금 마시지 마세요",
    "차를 마시지 않고 나왔어",
    "보시지요",
    "주시지요",
    "일자리는 아직 구하고 있어요",
    "일간지 광고를 봤어요",
    "시간이 없어요",
    "10년지기 친구예요",
    "이 자리가 편인가요",
    "일지라도 괜찮아요",
    "그럴 일지도 몰라요",
    "상관없어요",
    "그것과 상관이 있는 건가요?",
    "그 일은 나와 상관이 없어요",
    "상관은 없어요",
    "정인물",
    "대운동을 했어요",
    "오행을 봐요",
    "그 기운을 지지해요",          # '지지하다'는 치환 대상이 아니다
    "그가 올지 안 올지 모르겠어요",
    "몇 시인지 몰라요",
    "한 시간쯤 걸려요",
]

# 독립된 명리 용어는 그대로 일상어로 바뀐다.
SWAP = {
    "오늘 일지가 좋아요": "오늘 태어난 날의 자리가 좋아요",
    "일지를 보면": "태어난 날의 자리를 보면",
    "시지는 앞날": "앞날의 자리는 앞날",
    "월지와 일지": "일과 사회의 자리와 태어난 날의 자리",
    "년지가": "집안 자리가",
    "대운이 바뀌어요": "큰 계절이 바뀌어요",
    "천간은": "위 글자는",
    "십성을 봐요": "기운의 역할을 봐요",
    "용신은": "힘이 되는 기운은",
    "기신이": "조심할 기운이",
    "형충파해": "부딪히는 자리",
    "역방향으로 뽑혔어요": "거꾸로 뽑혔어요",
    "신살이": "인연의 표시가",
    "비견과 겁재": "나와 같은 기운과 겨루는 기운",
    "식신을": "먹을 복과 여유의 기운을",
    "상관은": "말과 재주가 밖으로 나가는 기운은",
    "상관이 강한 사주예요": "말과 재주가 밖으로 나가는 기운이 강한 사주예요",
    "편재가": "돌아다니는 돈의 기운이",
    "정재는": "고정된 재물의 기운은",
    "편관이": "나를 누르는 기운이",
    "정관은": "나를 바르게 잡아 주는 기운은",
    "편인이": "기발하게 트이는 기운이",
    "정인은": "나를 받쳐 주는 기운은",
    # '~의 자리'·'~ 자리'가 겹쳐 '자리 자리'가 되지 않게
    "일지의 자리가": "태어난 날의 자리가",
    "년지의 자리는": "집안 자리는",
    "일지 자리가 흔들려요": "태어난 날의 자리가 흔들려요",
    "월지 자리는": "일과 사회의 자리는",
}

# 치환한 낱말 끝소리에 조사를 맞춘다 (받침 있음 → 이·은·을, 없음 → 가·는·를)
AGREE = {
    "정재는": "고정된 재물의 기운은",
    "편재가": "돌아다니는 돈의 기운이",
    "천간과": "위 글자와",
    "대운으로": "큰 계절로",
    "용신으로는": "힘이 되는 기운으로는",
    "용신이며": "힘이 되는 기운이며",
    "신살이": "인연의 표시가",
    "일지를": "태어난 날의 자리를",
    "월지로": "일과 사회의 자리로",
}

BODY = (
    "그날 오후에 카드를 뒤집어 보니, 두 사람 사이의 메시지가 조금씩 짧아지고 있었어요. "
    "복잡하시지요. 그래도 지금 일지가 받쳐 주는 자리라 마음을 놓아도 괜찮아요. "
    "일지 자리가 살짝 흔들리는 날이니 말을 아끼세요. "
    "정재는 천천히 쌓이는 쪽으로 들어오니, 급하게 마시지 말고 하루 이를 두고 보세요. "
    "대운이 바뀌는 때라 10년지기 친구에게 먼저 연락해 보면 좋겠어요."
)
BODY_WANT = (
    "그날 오후에 카드를 뒤집어 보니, 두 사람 사이의 메시지가 조금씩 짧아지고 있었어요. "
    "복잡하시지요. 그래도 지금 태어난 날의 자리가 받쳐 주는 자리라 마음을 놓아도 괜찮아요. "
    "태어난 날의 자리가 살짝 흔들리는 날이니 말을 아끼세요. "
    "고정된 재물의 기운은 천천히 쌓이는 쪽으로 들어오니, 급하게 마시지 말고 하루 이를 두고 보세요. "
    "큰 계절이 바뀌는 때라 10년지기 친구에게 먼저 연락해 보면 좋겠어요."
)


def _check_all():
    fails = []
    for src in KEEP:
        got = api._plain_words(src)
        if got != src:
            fails.append(f"보존 실패: {src!r} -> {got!r}")
    for src, want in SWAP.items():
        got = api._plain_words(src)
        if got != want:
            fails.append(f"치환 실패: {src!r} -> {got!r} (기대 {want!r})")
    for src, want in AGREE.items():
        got = api._plain_words(src)
        if got != want:
            fails.append(f"조사 실패: {src!r} -> {got!r} (기대 {want!r})")
    got = api._plain_words(BODY)
    if got != BODY_WANT:
        fails.append(f"문단 실패:\n  결과 {got}\n  기대 {BODY_WANT}")
    # 두 번 돌려도 더 뭉개지지 않는다.
    twice = api._plain_words(got)
    if twice != got:
        fails.append(f"두 번 치환에서 달라짐: {twice!r}")
    return fails


def test_word_swap():
    fails = _check_all()
    assert not fails, "\n".join(fails)


def test_keep_general_words():
    for src in KEEP:
        assert api._plain_words(src) == src, src


def test_swap_terms():
    for src, want in SWAP.items():
        assert api._plain_words(src) == want, src


def test_particle_agreement():
    for src, want in AGREE.items():
        assert api._plain_words(src) == want, src


def test_body_paragraph():
    assert api._plain_words(BODY) == BODY_WANT


if __name__ == "__main__":
    problems = _check_all()
    if problems:
        print("\n".join(problems))
        print(f"\n실패 {len(problems)}건")
        sys.exit(1)
    print(f"통과 — 보존 {len(KEEP)} · 치환 {len(SWAP)} · 조사 {len(AGREE)} · 문단 1")
