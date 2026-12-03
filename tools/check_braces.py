"""간단한 JS 괄호 균형 점검 — 문자열·주석·정규식 리터럴을 건너뛰고 {[()]} 짝을 센다."""
import sys
from pathlib import Path

OPEN = "{[("
CLOSE = "}])"
PAIR = {"}": "{", "]": "[", ")": "("}


def check(src: str, name: str) -> bool:
    i, n = 0, len(src)
    stack = []
    line = 1
    prev_significant = ""
    while i < n:
        ch = src[i]
        if ch == "\n":
            line += 1
            i += 1
            continue
        if ch == "/" and i + 1 < n and src[i + 1] == "/":
            while i < n and src[i] != "\n":
                i += 1
            continue
        if ch == "/" and i + 1 < n and src[i + 1] == "*":
            i += 2
            while i + 1 < n and not (src[i] == "*" and src[i + 1] == "/"):
                if src[i] == "\n":
                    line += 1
                i += 1
            i += 2
            continue
        if ch in "\"'`":
            quote = ch
            i += 1
            while i < n:
                if src[i] == "\\":
                    i += 2
                    continue
                if src[i] == quote:
                    break
                if src[i] == "\n":
                    line += 1
                i += 1
            i += 1
            prev_significant = "str"
            continue
        if ch == "/" and prev_significant in "=(,:[!&|?{;}\n" :
            i += 1
            in_class = False
            while i < n:
                c = src[i]
                if c == "\\":
                    i += 2
                    continue
                if c == "[":
                    in_class = True
                elif c == "]":
                    in_class = False
                elif c == "/" and not in_class:
                    break
                elif c == "\n":
                    break
                i += 1
            i += 1
            prev_significant = "re"
            continue
        if ch in OPEN:
            stack.append((ch, line))
        elif ch in CLOSE:
            if not stack or stack[-1][0] != PAIR[ch]:
                print(f"{name}:{line} unmatched {ch!r}")
                return False
            stack.pop()
        if not ch.isspace():
            prev_significant = ch
        i += 1
    if stack:
        print(f"{name}: unclosed {stack[-5:]}")
        return False
    print(f"{name}: balanced")
    return True


if __name__ == "__main__":
    ok = True
    for path in sys.argv[1:]:
        ok = check(Path(path).read_text(encoding="utf-8"), path) and ok
    sys.exit(0 if ok else 1)
