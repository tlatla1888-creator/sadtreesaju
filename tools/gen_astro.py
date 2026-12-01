#!/usr/bin/env python3
"""astro-data.js 생성 스크립트 — PyMeeus(MIT)의 VSOP87 + 장동 계수를 잘라 쓴다.

    pip install pymeeus
    python3 tools/gen_astro.py


The tables are truncated mechanically (terms below a threshold dropped) and the
resulting file is validated against the full series and against Skyfield/DE421.
"""
import json
import math
import os

import pymeeus.Coordinates as C
import pymeeus.Earth as E

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "astro-data.js")

# --- truncation thresholds (series amplitudes are stored in units of 1e-8 rad) ---
L_THRESHOLD = 20.0     # 20e-8 rad ~ 0.04"
R_THRESHOLD = 500.0    # 500e-8 AU ~ 5e-6 AU


def truncate(series, threshold):
    out = []
    for terms in series:
        kept = [[a, b, c] for (a, b, c) in terms if abs(a) >= threshold]
        out.append(kept)
    return out


def drop_empty(series):
    while series and not series[-1]:
        series = series[:-1]
    return series


def main():
    vsop_l = drop_empty(truncate(E.VSOP87_L, L_THRESHOLD))
    vsop_r = drop_empty(truncate(E.VSOP87_R, R_THRESHOLD))

    n_l = sum(len(s) for s in vsop_l)
    n_r = sum(len(s) for s in vsop_r)
    print("L terms kept:", n_l, "of", sum(len(s) for s in E.VSOP87_L))
    print("R terms kept:", n_r, "of", sum(len(s) for s in E.VSOP87_R))

    nut_arg = [[float(x) for x in row] for row in C.NUTATION_ARG_TABLE]
    nut_sin = [[float(x) for x in row] for row in C.NUTATION_SINE_COEF_TABLE]

    def fmt_series(series):
        return "[\n" + ",\n".join(
            "    [" + ",".join(
                "[" + ",".join(repr(float(v)) for v in term) + "]" for term in terms
            ) + "]"
            for terms in series
        ) + "\n]"

    js = []
    js.append("/* 지구 궤도(VSOP87D) 및 장동(nutation) 계수 테이블")
    js.append(" * 출처: VSOP87 (Bretagnon & Francou, 1988) 계수를 담은 PyMeeus(MIT License)에서")
    js.append(" *       기계적으로 잘라내어 생성. 전체 항 대비 잘라낸 오차는 검증 스크립트에서 확인.")
    js.append(" * 형식: [진폭(A, 1e-8 rad), 위상(B, rad), 주기계수(C, 1e-8 rad/천년)]")
    js.append(" * A, B, C는 모두 VSOP87 표기 그대로이며, 계산 시 A*1e-8 을 사용합니다.")
    js.append(" */")
    js.append("export const VSOP87_L = " + fmt_series(vsop_l) + ";")
    js.append("export const VSOP87_R = " + fmt_series(vsop_r) + ";")
    js.append("// 장동 계산용: [D, M, M', F, Ω] 정수 계수 (Meeus 표 22.A)")
    js.append("export const NUTATION_ARG = " + json.dumps(nut_arg, separators=(",", ":")) + ";")
    js.append("// [Δψ 계수(0.0001\"), Δψ의 t 계수]")
    js.append("export const NUTATION_SINE = " + json.dumps(nut_sin, separators=(",", ":")) + ";")

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(js) + "\n")
    print("wrote", OUT, os.path.getsize(OUT), "bytes")


if __name__ == "__main__":
    main()
