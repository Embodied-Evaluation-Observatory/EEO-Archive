#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Single source of truth for the RoboColiseum Season II independent audit.

Every table and number in the note, the dashboard and the DSR/ERS readouts is
recomputed here from the public aggregate scores. Nothing is transcribed by
hand into a presentation artifact: `analyze.py`, `dashboard_gen.py`, the
DSR reading bundle (`readings/robocoliseum-s2/`) and the ERS skeleton
(`ers/robocoliseum-s2/`) all import this module.

Provenance (retrieved 2026-12-30):
  - paperA  arXiv:2611.27042v2 (2026-11-23) Table III (8 Agent) / Table IV
            (3 VLA), scoring Eq.7–10. v1→v2 Table III/IV were rechecked and
            unchanged.
  - paperB  arXiv:2610.23479v4 Tab.2 (HexaShell-submitted entries). The
            1,200 episodes / 50 tasks figure describes that one submission's
            own design; it is NOT printed in paperA and the public leaderboard
            snapshot exposes scores only, so per-entry Agent denominators are
            otherwise undisclosed.
  - leaderboard robocoliseum.ai Season II snapshot, scores only.

No undisclosed per-rollout record is used.
"""
import math
from decimal import Decimal, ROUND_HALF_UP
from statistics import mean, stdev

# t_{0.975, df=3}, four tracks; two-sided z for the worst-case binary budget.
T_CRIT = 3.182
Z = 1.959963985

RETRIEVED = "2026-12-30"

SOURCES = {
    "paperA": {
        "label": "arXiv:2611.27042v2",
        "where": "Table III (Agent) / Table IV (VLA), Eq.7–10",
        "url": "https://arxiv.org/abs/2611.27042",
        "retrieved": RETRIEVED,
    },
    "paperB": {
        "label": "arXiv:2610.23479v4",
        "where": "Tab.2 (HexaShell-submitted entries; 1,200 episodes / 50 tasks "
                 "reported for that submission's own design)",
        "url": "https://arxiv.org/abs/2610.23479",
        "retrieved": RETRIEVED,
    },
    "leaderboard": {
        "label": "robocoliseum.ai Season II leaderboard",
        "where": "public snapshot; scores only, no per-entry episode/denominator exposed",
        "url": "https://robocoliseum.ai/robocoliseum/leaderboard",
        "retrieved": RETRIEVED,
    },
}

# (label, category, [Precision/Fine, Cross, WBC/Whole-body, Dexterous],
#  reported Overall, source key, note)
SYSTEMS = [
    ("Claude Fable 5.2", "Agent", [33.04, 17.99, 18.42, 3.73], 18.30, "paperA", ""),
    ("GPT-6 Astra", "Agent", [23.60, 12.37, 18.96, 0.00], 13.73, "paperA", ""),
    ("Claude Opus 5.5", "Agent", [14.18, 9.25, 18.94, 4.70], 11.77, "paperA", ""),
    ("Gemini 4 Argon", "Agent", [11.49, 8.86, 17.42, 5.19], 10.74, "paperA",
     "dexterous sub-suite aggregation unresolved"),
    ("GPT-6.1 Sol", "Agent", [15.04, 8.79, 17.40, 0.07], 10.33, "paperA", ""),
    ("GPT-6.1 Terra", "Agent", [11.49, 6.96, 6.72, 0.00], 6.29, "paperA", ""),
    ("DeepSeek-V4.1-Flash", "Agent", [5.02, 3.05, 1.86, 1.15], 2.77, "paperA", ""),
    ("Muse Wonder 1.0", "Agent", [2.33, 3.46, 1.40, 0.43], 1.91, "paperA", ""),
    ("π0.5", "VLA", [4.20, 10.00, 13.87, 16.79], 11.22, "paperA", ""),
    ("LingBot-VLA-2.0", "VLA", [4.40, 5.70, 5.33, 10.66], 6.52, "paperA", ""),
    ("GR00T N1.7", "VLA", [4.60, 4.33, 9.24, 5.53], 5.93, "paperA", ""),
    ("HexaShell (GPT-6.2 Astra)", "Agent", [68.1, 55.4, 47.0, 45.8], 54.08, "paperB",
     "1,200 episodes / 50 tasks is this submission's own design; other Agent "
     "denominators are undisclosed"),
    ("Xiaomi-Robotics-1", "Agent", [7.4, 7.2, 30.2, 34.0], 19.70, "paperB", ""),
    ("Xiaomi-Robotics-0", "Agent", [4.6, 7.4, 22.4, 24.1], 14.60, "paperB", ""),
]

# The Agent design m=24 (1,200 / 50) is an illustrative capacity inherited
# from the paperB submission; the benchmark paper prints only the VLA design.
DESIGNS = [
    ("agent", "Agent · N=1,200, m=24 (paperB-submission capacity)", 1200, 50),
    ("vla", "VLA · N=255, m≈5.1", 255, 50),
]
RHOS = [0.0, 0.05, 0.10]

# Reference pair: 58.4 (Open-RUA, untrained) vs 54.08 (custom harness +
# pre-practice guidance). Cross-condition system point difference, not a
# controlled model contrast. Its per-rollout denominator is not public.
REFERENCE = {"a": {"name": "GPT-Ada", "score": 58.4,
                   "cond": "Open-RUA · untrained"},
             "b": {"name": "HexaShell + GPT-6.2 Astra", "score": 54.08,
                   "cond": "custom harness · pre-practice guidance"},
             "gap": 4.32}

# Boundary note reused by every consumer: worst-case binary p=0.5 inversion,
# whereas the real outcome is a continuous progress score with a different
# variance structure. These are order-of-magnitude budgets, not a precise
# power calculation.
BASIS_NOTE = ("Basis: worst-case two-group binary p=0.5 inversion. The real "
              "outcome is a continuous progress + completion score with a "
              "different variance structure; these are order-of-magnitude "
              "budgets, not a precise power calculation.")


def half_up(x, nd=2):
    """Reproducible half-up rounding to `nd` decimals (Decimal, not banker's).

    Display macros and reported numbers use this rule. Estimators that feed a
    budget are computed on the unrounded value, so a midpoint tie cannot move
    the episode count by 1–2%.
    """
    q = Decimal(1).scaleb(-nd)
    dec = x if isinstance(x, Decimal) else Decimal(str(x))
    return float(dec.quantize(q, rounding=ROUND_HALF_UP))


def _macro(tr):
    """Exact four-track equal-weight mean as a Decimal (keeps midpoint ties)."""
    return sum(Decimal(str(x)) for x in tr) / Decimal(4)


def deff(rho, m):
    """Design effect under equal clusters: 1 + (m-1)·ICC."""
    return 1 + (m - 1) * rho


def hw95(n_cap, rho, m):
    """95% half-width (score points) at a given published capacity."""
    neff = n_cap / deff(rho, m)
    return 1.96 * math.sqrt(0.5 / neff) * 100


def req_per_group(delta_pts, rho, m):
    """Required episodes per system to separate `delta_pts` at this ICC.

    `delta_pts` must be the unrounded point gap; the budget never derives
    from the 2dp-displayed macro.
    """
    dp = delta_pts / 100
    n_per = 2 * Z * Z * 0.25 / dp ** 2
    return math.ceil(n_per * deff(rho, m))


def entries():
    """Per-entry recomputed mean, SD, SE and track-cluster 95% interval.

    `mean_raw` is the full-precision four-track mean; `overall` is its
    half-up 2dp display value. Δ is computed on mean_raw vs the reported
    value, then rounded for display.
    """
    rows = []
    for label, cat, tr, rep, src, note in SYSTEMS:
        mm_dec = _macro(tr)
        mm_raw = float(mm_dec)
        sd_raw = stdev(tr)
        se = sd_raw / math.sqrt(4)
        hw = T_CRIT * se
        rows.append({
            "label": label, "cat": cat, "tracks": tr, "source": src,
            "mean_raw": mm_raw, "overall": half_up(mm_dec), "rep": rep,
            "delta": half_up(mm_dec - Decimal(str(rep))),
            "sd": half_up(sd_raw), "lo": half_up(mm_raw - hw),
            "hi": half_up(mm_raw + hw), "note": note,
        })
    return rows


def paired_ci(a, b):
    """Matched-track paired difference 95% interval, t(df=3).

    d_i = track_a[i] - track_b[i] over the four matched tracks; the interval
    is a test on the paired difference (ERS-13-style), not a comparison of
    two marginal intervals. Returns (mean diff, lo, hi, separable).
    """
    d = [x - y for x, y in zip(a["tracks"], b["tracks"])]
    dm = mean(d)
    sd = stdev(d)
    hw = T_CRIT * sd / math.sqrt(4)
    lo, hi = dm - hw, dm + hw
    separable = lo > 0 or hi < 0
    return dm, lo, hi, separable


def agent_pairs():
    """All Agent pairs with both a marginal-overlap screen and a paired-diff test."""
    agents = [r for r in entries() if r["cat"] == "Agent"]
    out = []
    for i, a in enumerate(agents):
        for b in agents[i + 1:]:
            dm, lo, hi, sep = paired_ci(a, b)
            marginal = a["lo"] <= b["hi"] and b["lo"] <= a["hi"]
            gap_raw = a["mean_raw"] - b["mean_raw"]
            out.append({
                "a": a["label"], "b": b["label"], "gap_raw": gap_raw,
                "gap": half_up(gap_raw),
                "marginal_overlap": marginal, "marginal_sep": not marginal,
                "pair_mean": half_up(dm), "pair_lo": half_up(lo),
                "pair_hi": half_up(hi), "pair_sep": sep,
            })
    return out


def overlap(rows):
    """Marginal interval overlap count (descriptive screen only)."""
    agents = [r for r in rows if r["cat"] == "Agent"]
    overlap_n = pairs = 0
    for i, a in enumerate(agents):
        for b in agents[i + 1:]:
            pairs += 1
            overlap_n += a["lo"] <= b["hi"] and b["lo"] <= a["hi"]
    return {"overlap": overlap_n, "pairs": pairs}


def capacity_rows():
    """Minimum separable gap at each published capacity × ICC."""
    out = []
    for key, name, N, K in DESIGNS:
        m = N / K
        out.append({
            "key": key, "name": name,
            "rows": [{"icc": f"{rho:.2f}", "deff": round(deff(rho, m), 2),
                      "min_gap": round(hw95(N, rho, m), 2)} for rho in RHOS],
        })
    return out


def budget432():
    """Episodes per system to separate the 4.32-pt reference gap."""
    out = []
    for rho in RHOS:
        row = {"icc": f"{rho:.2f}"}
        for key, _, N, K in DESIGNS:
            row[key] = req_per_group(REFERENCE["gap"], rho, N / K)
        out.append(row)
    return out


def adjacent_rows():
    """Official Agent adjacent-rank pairs: Neff* and required episodes/system.

    Rank and gap use the unrounded mean; budgets derive from gap_raw, not the
    2dp-displayed gap.
    """
    by_rank = sorted([r for r in entries() if r["cat"] == "Agent"],
                     key=lambda r: -r["mean_raw"])
    out = []
    for a, b in zip(by_rank, by_rank[1:]):
        gap_raw = a["mean_raw"] - b["mean_raw"]
        dm, lo, hi, sep = paired_ci(a, b)
        neff_star = round(2 * Z * Z * 0.25 / (gap_raw / 100) ** 2, 1)
        out.append({
            "a": a["label"], "b": b["label"], "gap": half_up(gap_raw),
            "gap_raw": gap_raw, "neff": neff_star,
            "n0": req_per_group(gap_raw, 0.0, 24.0),
            "n05": req_per_group(gap_raw, 0.05, 24.0),
            "n10": req_per_group(gap_raw, 0.10, 24.0),
            "pair_lo": half_up(lo), "pair_hi": half_up(hi), "pair_sep": sep,
        })
    return out


def compute() -> dict:
    rows = entries()
    ov = overlap(rows)
    pairs = agent_pairs()
    marginal_sep = sum(p["marginal_sep"] for p in pairs)
    paired_sep = sum(p["pair_sep"] for p in pairs)
    return {
        "entries": rows,
        "pairs": pairs,
        "overlap": ov,
        "hero": {"n": len(rows),
                 "max_delta": half_up(max(abs(r["delta"]) for r in rows)),
                 "overlap": f"{ov['overlap']}/{ov['pairs']}",
                 "marginal_sep": marginal_sep,
                 "paired_sep": paired_sep,
                 "pairs_total": ov["pairs"],
                 "gap": REFERENCE["gap"],
                 "budget0": budget432()[0]["agent"]},
        "contrast": REFERENCE,
        "capacity": capacity_rows(),
        "budget432": budget432(),
        "adjacent": adjacent_rows(),
    }
