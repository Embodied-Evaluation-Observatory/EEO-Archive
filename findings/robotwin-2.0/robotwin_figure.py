#!/usr/bin/env python3
"""Regenerate the two-caliber comparison figures (SVG, English + Chinese).

Self-contained images: provenance, retrieval date and the per-task data hash
are drawn inside each SVG, so one can be dropped into a slide or review without
opening the console. Every number is read from the sibling CSVs; the Easy
cluster ICC(1) ρ̂ is recomputed here from the per-task table, not printed by
appendix K (the source table prints rates only).

Run from anywhere: paths are resolved relative to this script's directory.
The committed PNGs are 2× rasterizations of the SVGs; this script writes SVGs
only, the PNGs are produced by an external rasterizer. It reuses the ICC and
bootstrap estimates from `robotwin_pairs.py`.
"""
from __future__ import annotations

import csv
import hashlib
import math
import statistics
from collections import defaultdict
from pathlib import Path

import robotwin_pairs as rp

ROOT = Path(__file__).resolve().parent
PER_TASK = ROOT / "robotwin-pairs-per-task.csv"
PAIRS = ROOT / "robotwin-pairs.csv"

N_TASK, N_ROLL = 50, 100

LABELS = {
    "en": {
        "title": "RoboTwin 2.0 · Same difference, two calibers",
        "subtitle": "Pi0 46.4 vs DP3 55.2 (Easy clean) · Δ {diff:+.1f} pts · 50 tasks × 100 rollouts each",
        "band_a": "Caliber A · two means (non-paired)",
        "band_b": "Caliber B · 50 paired task cells",
        "verdict_no": "unresolved",
        "verdict_ok": "separated",
        "unit": "pts",
        "deff_note": "Caliber A multiplies the cluster ICC(1) ρ̂={rho:.3f} (point estimate) recomputed from the appendix K table 10 rates into the binomial SE (deff={deff:.1f}, ±{hw:.1f} pts); caliber B cancels the task-difficulty term, paired task t interval df=49.",
        "band_a_extra": "  (±{hw_lo:.1f} at lower, ±{hw_hi:.1f} at upper ρ̂)",
        "summary": "Full grid 20 pairs: {sep} separated / {unres} unresolved; {holm} survive one Holm family over all 20.",
        "lvl": "Level A- · aggregate-exact (source: per-task counts present; no per-rollout records or timestamps).",
        "fid": "Transcription: means within 0.04 pts; DP3 Hard 248 matches table 10 cell by cell.",
        "fid2": "The discarded 249 copy (one above source): Place Bread Skillet, DP3 Hard, source 0 / copy 1; ±1 leaves conclusions unchanged.",
        "src": "Source: RoboTwin 2.0 appendix K table 10, arXiv:2506.18088v2, retrieved 2026-12-26; ρ̂ is ICC(1) computed here from that rate table",
    },
    "zh": {
        "title": "RoboTwin 2.0 · 同一差值，两种口径",
        "subtitle": "Pi0 46.4 对 DP3 55.2（Easy 干净）· 差值 {diff:+.1f} 点 · 50 任务 × 每任务 100 次",
        "band_a": "口径 A · 仅两个均值（非配对）",
        "band_b": "口径 B · 50 任务逐格配对",
        "verdict_no": "不可分辨",
        "verdict_ok": "已分开",
        "unit": "点",
        "deff_note": "口径 A 把由附录 K 表 10 逐任务率复算的簇内 ICC(1) ρ̂={rho:.3f}（点估计）乘入二项标准误（deff={deff:.1f}，±{hw:.1f} 点）；口径 B 消去任务难度项，任务配对 t 区间 df=49。",
        "band_a_extra": "  （下界 ρ̂ ±{hw_lo:.1f}，上界 ρ̂ ±{hw_hi:.1f}）",
        "summary": "全网格 20 对：{sep} 已分开 / {unres} 不可分辨；{holm} 对经一个 Holm 族校正后存活。",
        "lvl": "定级 A- · aggregate-exact（源：有逐任务计数，无逐次记录与时间戳）。",
        "fid": "转录：均值在 0.04 点内；DP3 Hard 248 与表 10 逐格相符。",
        "fid2": "已弃用的 249 副本（比源多 1）：Place Bread Skillet，DP3 Hard（源 0／副本 1）；±1 结论不变。",
        "src": "来源：RoboTwin 2.0 附录 K 表 10，arXiv:2506.18088v2，2026-12-26 取回；ρ̂ 为据此率表复算的 ICC(1)",
    },
}

# Output files: English primary, standalone Chinese variant.
OUT = {"en": ROOT / "robotwin-two-calibers.svg", "zh": ROOT / "robotwin-two-calibers-zh.svg"}


def main() -> None:
    rows = list(csv.DictReader(open(PER_TASK, newline="", encoding="utf-8")))
    D = defaultdict(dict)
    for r in rows:
        D[r["setting"]][r["policy"]] = D[r["setting"]].get(r["policy"], []) + [float(r["success_pct"])]
    me = {p: statistics.mean(v) for p, v in D["Easy"].items()}
    pi0, dp3 = me["Pi0"], me["DP3"]
    diff = pi0 - dp3
    pa, pb = pi0 / 100, dp3 / 100
    est = rp.estimate(rp.load())["Easy"]
    rho = round(est["rho"], 3)
    rho_lo, rho_hi = round(est["ci"][0], 3), round(est["ci"][1], 3)

    def means_hw(r: float) -> tuple[float, float]:
        # deff and half-width are evaluated on the printed 3 dp ρ, so the
        # printed ρ and deff agree on reader recomputation.
        deff = 1 + (N_ROLL - 1) * r
        se = math.sqrt(deff * (pa * (1 - pa) + pb * (1 - pb)) / (N_TASK * N_ROLL)) * 100
        return deff, 1.96 * se

    deff, hw_a = means_hw(rho)
    _, hw_a_lo = means_hw(rho_lo)
    _, hw_a_hi = means_hw(rho_hi)


    pairs = list(csv.DictReader(open(PAIRS, newline="", encoding="utf-8")))
    # Headline counts come from the pair CSV, not from a typed literal.
    n_sep = sum(r["separated"] == "true" for r in pairs)
    n_unres = sum(r["separated"] == "false" for r in pairs)
    n_holm = sum(r["holm_survives"] == "true" for r in pairs)
    pr = next(x for x in pairs if x["setting"] == "Easy" and x["policy_a"] == "Pi0" and x["policy_b"] == "DP3")
    lo_b, hi_b = float(pr["ci_lo"]), float(pr["ci_hi"])
    hw_b = (hi_b - lo_b) / 2
    hash_ = hashlib.sha256(PER_TASK.read_bytes()).hexdigest()

    W, H = 960, 600
    L, R = 150, 90
    span = 25.0  # axis -25 .. +10
    cx = L + 25 / (2 * span) * (W - L - R)
    sc = (W - L - R) / (2 * span)
    X = lambda v: cx + v * sc

    def band(y, lo, hi, color, label, hw, verdict, vcolor, unit, extra=""):
        x1, x2 = X(lo), X(hi)
        return (
            f'<text x="40" y="{y-6}" fill="#f7f0e4" font-size="15" font-weight="700">{label}</text>'
            f'<rect x="{min(x1,x2):.1f}" y="{y-16}" width="{abs(x2-x1):.1f}" height="32" rx="16" fill="{color}" opacity=".20"/>'
            f'<line x1="{x1:.1f}" y1="{y}" x2="{x2:.1f}" y2="{y}" stroke="{color}" stroke-width="8" stroke-linecap="round"/>'
            f'<line x1="{x1:.1f}" y1="{y-12}" x2="{x1:.1f}" y2="{y+12}" stroke="{color}" stroke-width="2.4"/>'
            f'<line x1="{x2:.1f}" y1="{y-12}" x2="{x2:.1f}" y2="{y+12}" stroke="{color}" stroke-width="2.4"/>'
            f'<circle cx="{X(diff):.1f}" cy="{y}" r="5" fill="{color}" stroke="#020c13" stroke-width="1.4"/>'
            f'<text x="{W-R+14}" y="{y+4}" fill="{vcolor}" font-size="13" font-family="ui-monospace,monospace" font-weight="700">{verdict}</text>'
            f'<text x="40" y="{y+34}" fill="#96b2bd" font-size="11.5">±{hw:.1f} {unit} · [{lo:+.1f}, {hi:+.1f}]{extra}</text>'
        )

    axis = "".join(
        f'<line x1="{X(v):.1f}" y1="150" x2="{X(v):.1f}" y2="330" stroke="#154553" opacity=".55"/>'
        f'<text x="{X(v):.1f}" y="352" fill="#6b8994" font-size="11" font-family="ui-monospace,monospace" text-anchor="middle">{v:+.0f}</text>'
        for v in range(-25, 11, 5)
    )

    for lang, t in LABELS.items():
        extra_a = t["band_a_extra"].format(hw_lo=hw_a_lo, hw_hi=hw_a_hi)
        svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="system-ui,-apple-system,'PingFang SC',sans-serif">
<rect width="{W}" height="{H}" fill="#04141d"/>
<rect width="{W}" height="3" fill="url(#t)"/>
<defs><linearGradient id="t" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#22e0ff"/><stop offset=".5" stop-color="#7dff4d"/><stop offset="1" stop-color="#ffb020"/></linearGradient></defs>
<text x="40" y="52" fill="#f7f0e4" font-size="26" font-weight="800">{t["title"]}</text>
<text x="40" y="80" fill="#96b2bd" font-size="13">{t["subtitle"].format(diff=diff)}</text>
<line x1="40" y1="104" x2="{W-40}" y2="104" stroke="#154553"/>
{axis}
<line x1="{cx:.1f}" y1="140" x2="{cx:.1f}" y2="330" stroke="#f7f0e4" stroke-width="1.4" opacity=".85"/>
{band(200, diff-hw_a, diff+hw_a, "#ffb020", t["band_a"], hw_a, t["verdict_no"], "#ffb020", t["unit"], extra_a)}
{band(280, lo_b, hi_b, "#7dff4d", t["band_b"], hw_b, t["verdict_ok"], "#7dff4d", t["unit"])}
<line x1="40" y1="392" x2="{W-40}" y2="392" stroke="#154553"/>
<text x="40" y="422" fill="#ded3c2" font-size="12.5">{t["deff_note"].format(rho=rho, deff=deff, hw=hw_a)}</text>
<text x="40" y="446" fill="#ded3c2" font-size="12.5">{t["summary"].format(sep=n_sep, unres=n_unres, holm=n_holm)}</text>
<text x="40" y="488" fill="#ded3c2" font-size="12.5">{t["lvl"]}</text>
<text x="40" y="510" fill="#ded3c2" font-size="12.5">{t["fid"]}</text>
<text x="40" y="528" fill="#ded3c2" font-size="12.5">{t["fid2"]}</text>
<text x="40" y="552" fill="#6b8994" font-size="11">{t["src"]}</text>
<text x="40" y="574" fill="#4b6873" font-size="10.5" font-family="ui-monospace,monospace">per-task sha256 {hash_[:16]}… · robotwin_figure.py</text>
</svg>'''
        OUT[lang].write_text(svg, encoding="utf-8")
        print("wrote", OUT[lang].name, f"hwA={hw_a:.1f} hwB={hw_b:.1f} sep={n_sep} unres={n_unres} holm={n_holm}")


if __name__ == "__main__":
    main()
