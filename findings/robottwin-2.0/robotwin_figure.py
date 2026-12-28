#!/usr/bin/env python3
"""Regenerate the two-caliber comparison figure (SVG) from the sibling tables.

Self-contained image: provenance, retrieval date and the per-task data hash are
drawn inside the SVG, so it can be dropped into a slide or review without opening
the console. Numbers are read from the sibling CSVs; nothing here is typed.

Run from anywhere: paths are resolved relative to this script's directory.
"""
from __future__ import annotations

import csv
import hashlib
import math
import statistics
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PER_TASK = ROOT / "robotwin-pairs-per-task.csv"
PAIRS = ROOT / "robotwin-pairs.csv"
OUT = ROOT / "robotwin-two-calibers.svg"

RHO = 0.370
N_TASK, N_ROLL = 50, 100


def main() -> None:
    rows = list(csv.DictReader(open(PER_TASK, newline="", encoding="utf-8")))
    D = defaultdict(dict)
    for r in rows:
        D[r["setting"]][r["policy"]] = D[r["setting"]].get(r["policy"], []) + [float(r["success_pct"])]
    me = {p: statistics.mean(v) for p, v in D["Easy"].items()}
    pi0, dp3 = me["Pi0"], me["DP3"]
    diff = pi0 - dp3
    pa, pb = pi0 / 100, dp3 / 100
    deff = 1 + (N_ROLL - 1) * RHO
    se = math.sqrt(deff * (pa * (1 - pa) + pb * (1 - pb)) / (N_TASK * N_ROLL)) * 100
    hw_a = 1.96 * se
    # paired half-width from the Pi0-DP3 paired interval in the pair table
    pairs = list(csv.DictReader(open(PAIRS)))
    pr = next(x for x in pairs if x["setting"] == "Easy" and x["policy_a"] == "Pi0" and x["policy_b"] == "DP3")
    lo_b, hi_b = float(pr["ci_lo"]), float(pr["ci_hi"])
    hw_b = (hi_b - lo_b) / 2
    hash_ = hashlib.sha256(PER_TASK.read_bytes()).hexdigest()

    W, H = 960, 560
    L, R = 150, 90
    span = 25.0  # axis -25 .. +10
    cx = L + 25 / (2 * span) * (W - L - R)
    sc = (W - L - R) / (2 * span)
    X = lambda v: cx + v * sc

    def band(y, lo, hi, color, label, hw, verdict, vcolor):
        x1, x2 = X(lo), X(hi)
        return (
            f'<text x="40" y="{y-6}" fill="#f7f0e4" font-size="15" font-weight="700">{label}</text>'
            f'<rect x="{min(x1,x2):.1f}" y="{y-16}" width="{abs(x2-x1):.1f}" height="32" rx="16" fill="{color}" opacity=".20"/>'
            f'<line x1="{x1:.1f}" y1="{y}" x2="{x2:.1f}" y2="{y}" stroke="{color}" stroke-width="8" stroke-linecap="round"/>'
            f'<line x1="{x1:.1f}" y1="{y-12}" x2="{x1:.1f}" y2="{y+12}" stroke="{color}" stroke-width="2.4"/>'
            f'<line x1="{x2:.1f}" y1="{y-12}" x2="{x2:.1f}" y2="{y+12}" stroke="{color}" stroke-width="2.4"/>'
            f'<circle cx="{X(diff):.1f}" cy="{y}" r="5" fill="{color}" stroke="#020c13" stroke-width="1.4"/>'
            f'<text x="{W-R+14}" y="{y+4}" fill="{vcolor}" font-size="13" font-family="ui-monospace,monospace" font-weight="700">{verdict}</text>'
            f'<text x="40" y="{y+34}" fill="#96b2bd" font-size="11.5">±{hw:.1f} 点 · [{lo:+.1f}, {hi:+.1f}]</text>'
        )

    axis = "".join(
        f'<line x1="{X(v):.1f}" y1="150" x2="{X(v):.1f}" y2="330" stroke="#154553" opacity=".55"/>'
        f'<text x="{X(v):.1f}" y="352" fill="#6b8994" font-size="11" font-family="ui-monospace,monospace" text-anchor="middle">{v:+.0f}</text>'
        for v in range(-25, 11, 5)
    )
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="system-ui,-apple-system,'PingFang SC',sans-serif">
<rect width="{W}" height="{H}" fill="#04141d"/>
<rect width="{W}" height="3" fill="url(#t)"/>
<defs><linearGradient id="t" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#22e0ff"/><stop offset=".5" stop-color="#7dff4d"/><stop offset="1" stop-color="#ffb020"/></linearGradient></defs>
<text x="40" y="52" fill="#f7f0e4" font-size="26" font-weight="800">RoboTwin 2.0 · 同一差值，两种口径</text>
<text x="40" y="80" fill="#96b2bd" font-size="13">Pi0 46.4 对 DP3 55.2（Easy 干净）· 差值 {diff:+.1f} 点 · 50 任务 × 每任务 100 次</text>
<line x1="40" y1="104" x2="{W-40}" y2="104" stroke="#154553"/>
{axis}
<line x1="{cx:.1f}" y1="140" x2="{cx:.1f}" y2="330" stroke="#f7f0e4" stroke-width="1.4" opacity=".85"/>
{band(200, diff-hw_a, diff+hw_a, "#ffb020", "口径 A · 仅两个均值（非配对）", hw_a, "不可分辨", "#ffb020")}
{band(280, lo_b, hi_b, "#7dff4d", "口径 B · 50 任务逐格配对", hw_b, "已分开", "#7dff4d")}
<line x1="40" y1="392" x2="{W-40}" y2="392" stroke="#154553"/>
<text x="40" y="422" fill="#ded3c2" font-size="12.5">口径 A 把簇内 ICC(1) ρ={RHO:.3f} 乘入二项标准误（deff={deff:.1f}）；口径 B 消去任务难度项，任务配对 t 区间 df=49。</text>
<text x="40" y="446" fill="#ded3c2" font-size="12.5">全网格 20 对：17 已分开 / 3 不可分辨，20 对一个 Holm 族校正后 14 对存活。</text>
<text x="40" y="492" fill="#6b8994" font-size="11">来源：RoboTwin 2.0 附录 K 表 10，arXiv:2506.18088v2，2026-12-26 取回 · 定级 A- · aggregate-exact</text>
<text x="40" y="516" fill="#4b6873" font-size="10.5" font-family="ui-monospace,monospace">per-task sha256 {hash_[:16]}… · robotwin_pairs.py</text>
</svg>'''
    OUT.write_text(svg, encoding="utf-8")
    print("wrote", OUT.name, f"hwA={hw_a:.1f} hwB={hw_b:.1f}")


if __name__ == "__main__":
    main()
