#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Single source of truth for the RoboColiseum Season II independent audit (rc2).

Every table and number in the note, the dashboard and the DSR/ERS readouts is
recomputed here from the public aggregate scores. Nothing is transcribed by
hand into a presentation artifact: `analyze.py`, `dashboard_gen.py`, the
DSR reading bundle (`readings/robocoliseum-s2/`) and the ERS skeleton
(`ers/robocoliseum-s2/`) all import this module.

Provenance (retrieved 2026-12-30; re-verified against the first-hand sources
2026-12-31 for the Paper B Table 2 transcript and the Auriga repository):
  - paperA  arXiv:2611.27042v2 (2026-11-23) Table III (8 Agent) / Table IV
            (3 VLA), scoring Eq.7–10. v1→v2 Table III/IV were rechecked and
            unchanged. Per §IV-D the benchmark keeps a dedicated Agent
            leaderboard separate from the VLA/WAM leaderboard; the Season II
            "policy" results contain VLA models only — "policy" is the name of
            the VLA/WAM board, not a third system category.
  - paperB  arXiv:2610.23479v4 Tab.2 (RoboColiseum Season II rows reported by
            the HexaShell paper). Per §4.2, the organizers ran and scored the
            HexaShell submission on 1,200 episodes of the 50 tasks; this is the
            organizer-run episode count for that submission, NOT the
            submission's self-designed run. Per the Tab.2 caption, entries
            named after a VLM are the organizers' baseline agent [47] paired
            with that VLM — not a bare model.
  - auriga  GitHub repository `lose4578/Auriga`; eval UUID 984582cd-...,
            revision 59e0cb8..., four-track 4dp values are the first-hand
            primary values; the Paper B 1dp/2dp values are a cross-check only.
  - leaderboard robocoliseum.ai Season II snapshot, scores only.

Cohort and category discipline (rc2):
  * Two leaderboard categories: Agent and VLA (the Season II "policy"/WAM
    board). Pairs and adjacency are never formed across Agent and VLA.
  * Two source queues (batches/conditions): cohort A = paperA Table III/IV;
    cohort B = paperB Table 2. Adjacency is computed within one queue and one
    category, never over a mixed merged ordering and never across queues.
  * The merged-universe counts in `hero` are descriptive only and carry no
    cross-queue adjacency claim. Cross-batch duplicate systems are counted once
    (see `entries()`): 23 source rows, 4 cross-batch duplicates (the three
    Agent overlaps Fable / Astra / Opus, plus π0.5), 19 unique systems. A
    duplicated system in the descriptive merged universe carries its cohort-A
    reported values; its cohort-B duplicate row is retained for the B-internal
    analysis.

No undisclosed per-rollout record is used.
"""
import math
from decimal import Decimal, ROUND_HALF_UP
from statistics import mean, stdev

# t_{0.975, df=3}, four tracks; two-sided z for the worst-case binary budget.
# t critical fixed at full precision (scipy stats.t.ppf(0.975, 3)); endpoints
# below are computed from the warehouse 4dp board values.
T_CRIT = 3.1824463052837078
Z = 1.959963985

RETRIEVED = "2026-12-30"
RC_DATE = "2026-12-31"

SOURCES = {
    "paperA": {
        "label": "arXiv:2611.27042v2",
        "where": "Table III (Agent) / Table IV (VLA), Eq.7–10",
        "url": "https://arxiv.org/abs/2611.27042",
        "retrieved": RETRIEVED,
    },
    "paperB": {
        "label": "arXiv:2610.23479v4",
        "where": "Tab.2 (RoboColiseum Season II rows reported by the HexaShell "
                 "paper; §4.2: organizers ran and scored that submission on "
                 "1,200 episodes of the 50 tasks; VLM-named entries are the "
                 "organizers' baseline agent [47] with that VLM)",
        "url": "https://arxiv.org/abs/2610.23479",
        "retrieved": RETRIEVED,
    },
    "auriga": {
        "label": "lose4578/Auriga repository",
        "where": "eval UUID 984582cd-7504-4292-b762-01ea949aa6d9, revision "
                 "59e0cb84ab43b41914242d311d1ab85e903553f5; four-track 4dp "
                 "values are the first-hand primary",
        "url": "https://github.com/lose4578/Auriga",
        "retrieved": RC_DATE,
    },
    "leaderboard": {
        "label": "robocoliseum.ai Season II leaderboard",
        "where": "public snapshot; scores only, no per-entry episode/denominator exposed",
        "url": "https://robocoliseum.ai/robocoliseum/leaderboard",
        "retrieved": RETRIEVED,
    },
}

# Track order: [Fine, Cross, WBC/Whole-body, Dexterous].
# (label, dedup-id, category, tracks, reported Overall, cohort, source, note)
# The three Agent overlaps and π0.5 share an id across the two queues; the
# merged descriptive universe dedupes by id (cohort A wins).
SYSTEMS = [
    # ---- cohort A: paperA Table III (Agent) ----
    ("Claude Fable 5.2", "fable", "Agent", [33.04, 17.99, 18.42, 3.73], 18.30, "A", "paperA", ""),
    ("GPT-6 Astra", "astra", "Agent", [23.60, 12.37, 18.96, 0.00], 13.73, "A", "paperA", ""),
    ("Claude Opus 5.5", "opus", "Agent", [14.18, 9.25, 18.94, 4.70], 11.77, "A", "paperA", ""),
    ("Gemini 4 Argon", "argon", "Agent", [11.49, 8.86, 17.42, 5.19], 10.74, "A", "paperA",
     "dexterous sub-suite aggregation unresolved"),
    ("GPT-6.1 Sol", "sol", "Agent", [15.04, 8.79, 17.40, 0.07], 10.33, "A", "paperA", ""),
    ("GPT-6.1 Terra", "terra", "Agent", [11.49, 6.96, 6.72, 0.00], 6.29, "A", "paperA", ""),
    ("DeepSeek-V4.1-Flash", "dsflash", "Agent", [5.02, 3.05, 1.86, 1.15], 2.77, "A", "paperA", ""),
    ("Muse Wonder 1.0", "muse", "Agent", [2.33, 3.46, 1.40, 0.43], 1.91, "A", "paperA", ""),
    # ---- cohort A: paperA Table IV (VLA) ----
    ("π0.5", "pi05", "VLA", [4.20, 10.00, 13.87, 16.79], 11.22, "A", "paperA", ""),
    ("LingBot-VLA-2.0", "lingbot", "VLA", [4.40, 5.70, 5.33, 10.66], 6.52, "A", "paperA", ""),
    ("GR00T N1.7", "groot", "VLA", [4.60, 4.33, 9.24, 5.53], 5.93, "A", "paperA", ""),
    # ---- cohort B: paperB Table 2 (Agent leaderboard) ----
    ("HexaShell (GPT-6.2 Astra)", "hexashell", "Agent", [68.1, 55.4, 47.0, 45.8], 54.08, "B", "paperB",
     "Organizers ran and scored this submission on 1,200 episodes of the 50 "
     "tasks; other Agent denominators are undisclosed"),
    ("Auriga", "auriga", "Agent", [60.67, 37.06, 51.46, 20.07], 42.31, "B", "auriga",
     "First-hand 4dp warehouse values; Paper B reports 42.3 (1dp). Per-task "
     "episode count undisclosed; adjacent budget inherits the m=24 assumption"),
    ("FF Omnimind", "omnimind", "Agent", [32.1, 14.3, 24.6, 38.9], 27.5, "B", "paperB", ""),
    ("GPT-6.2-Astra baseline", "baseline", "Agent", [40.7, 21.7, 31.0, 16.1], 27.4, "B", "paperB",
     "Organizers' baseline agent [47] with that VLM, per Tab.2 caption; the "
     "27.4 condition referenced in the same-model contrast, not a bare model"),
    ("Gemini 4 Neon", "neon", "Agent", [48.3, 27.2, 14.2, 8.0], 24.4, "B", "paperB", ""),
    ("Claude Fable 5.2", "fable", "Agent", [33.0, 18.0, 18.4, 3.7], 18.3, "B", "paperB",
     "overlap system; cohort B 1dp/2dp values"),
    ("JoyIndustrial-RUA", "joy", "Agent", [56.8, 0.0, 0.1, 0.0], 14.2, "B", "paperB", ""),
    ("GPT-6 Astra", "astra", "Agent", [23.6, 12.4, 19.0, 0.0], 13.7, "B", "paperB",
     "overlap system; cohort B 1dp/2dp values"),
    ("Claude Opus 5.5", "opus", "Agent", [14.2, 9.3, 18.9, 4.7], 11.8, "B", "paperB",
     "overlap system; cohort B 1dp/2dp values"),
    # ---- cohort B: paperB Table 2 (VLA / Season II "policy" leaderboard) ----
    ("Xiaomi-Robotics-1", "r1", "VLA", [7.4, 7.2, 30.2, 34.0], 19.70, "B", "paperB",
     "VLA on the Season II policy board; per-rollout denominator undisclosed, "
     "no Agent m=24 budget"),
    ("Xiaomi-Robotics-0", "r0", "VLA", [4.6, 7.4, 22.4, 24.1], 14.60, "B", "paperB",
     "VLA on the Season II policy board; per-rollout denominator undisclosed, "
     "no Agent m=24 budget"),
    ("π0.5", "pi05", "VLA", [4.2, 10.0, 13.9, 16.8], 11.2, "B", "paperB",
     "overlap system: listed as VLA in Paper A Table IV and on the Paper B "
     "policy board; per-rollout denominator undisclosed"),
]

# Public designs. Agent m=24 is the organizer-run episode count for the paperB
# submission; the VLA design N=255, k=50, m≈5.1 is disclosed in Paper A Table IV.
DESIGNS = [
    ("agent", "Agent · N=1,200, m=24 (paperB-submission capacity)", 1200, 50),
    ("vla", "VLA · N=255, m≈5.1", 255, 50),
]
AGENT_M = 24.0
VLA_M = 255 / 50.0
RHOS = [0.0, 0.05, 0.10]

# Reference pair: 58.4 (Open-RUA, untrained) vs 54.08 (HexaShell harness +
# task skills + GPT-6.2-Astra). Both sides are Agent systems; the reference
# gap is projected onto the Agent design only. Cross-condition system point
# difference, not a controlled model contrast. Its per-rollout denominator
# is not public.
REFERENCE = {"a": {"name": "GPT-Ada", "score": 58.4,
                   "cond": "Open-RUA · untrained"},
             "b": {"name": "HexaShell + GPT-6.2 Astra", "score": 54.08,
                   "cond": "custom harness + task skills · pre-practice guidance"},
             "gap": 4.32}

# Same-model contrast on RoboColiseum (Paper B Tab.2). The 27.4 row is the
# organizers' baseline agent [47] with GPT-6.2-Astra (Tab.2 caption), not a bare
# model; 54.08 is HexaShell harness + skills + the same model. The model is held
# fixed while the harness and skills both differ, so the 26.7 gap is the
# combined harness+skills effect, neither a pure harness effect nor a model
# effect. It is a different contrast from the 4.32 reference pair and its
# magnitude must not be compared as a "multiple of the rank gap".
SAME_MODEL = {
    "baseline": {"name": "GPT-6.2-Astra",
                 "agent": "organizers' baseline agent [47]", "score": 27.4},
    "hexashell": {"name": "HexaShell + GPT-6.2-Astra", "score": 54.08},
    "gap": 26.7,
    "basis": "model held fixed; harness and task skills differ",
}

# Boundary note reused by every consumer: worst-case binary p=0.5 inversion,
# whereas the real outcome is a continuous progress score with a different
# variance structure. These are order-of-magnitude budgets, not a precise
# power calculation.
BASIS_NOTE = ("Basis: worst-case two-group binary p=0.5 inversion. The real "
              "outcome is a continuous progress + completion score with a "
              "different variance structure; these are order-of-magnitude "
              "budgets, not a precise power calculation.")

# Resolution ceiling for the Omnimind−baseline adjacent row: both reported
# overall scores are 1dp, so the true gap lies in (0, 0.2) rather than 0.10.
# The budget envelope is locked to the printed-total layer (|δ| < 0.20); the
# track-derived 0.100 point gap is not printed, and only the δ=0.2 lower bound
# is reported.
RESOLUTION_LIMIT = 0.20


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


def _entry(rec):
    label, sid, cat, tr, rep, cohort, src, note = rec
    mm_dec = _macro(tr)
    mm_raw = float(mm_dec)
    sd_raw = stdev(tr)
    se = sd_raw / math.sqrt(4)
    hw = T_CRIT * se
    return {
        "id": sid, "label": label, "cat": cat, "tracks": tr, "source": src,
        "cohort": cohort, "mean_raw": mm_raw, "overall": half_up(mm_dec),
        "rep": rep, "delta": half_up(mm_dec - Decimal(str(rep))),
        "sd": half_up(sd_raw), "lo": half_up(mm_raw - hw),
        "hi": half_up(mm_raw + hw), "note": note,
    }


def entries():
    """Merged descriptive universe, deduped by cross-batch id (cohort A wins).

    23 source rows, 4 cross-batch duplicates (fable, astra, opus, pi05),
    19 unique systems. Overlap systems carry their cohort-A values here; the
    cohort-B duplicate rows are retained in `cohort_entries` for the B-internal
    analysis.
    """
    seen = {}
    order = []
    for rec in SYSTEMS:
        if rec[1] in seen:
            continue
        seen[rec[1]] = rec
        order.append(rec)
    return [_entry(r) for r in order]


def cohort_entries(key):
    """Rows belonging to one source queue, in that queue's own tracks."""
    return [_entry(r) for r in SYSTEMS if r[5] == key]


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


def _queue_rows(key, category):
    """Rows in one source queue and one leaderboard category."""
    return [r for r in cohort_entries(key) if r["cat"] == category]


def cohort_pairs(key, category):
    """Pairs within one queue and one category, with both screens.

    Pairs are never formed across categories (Agent×VLA) or across queues.
    """
    rows = _queue_rows(key, category)
    out = []
    for i, a in enumerate(rows):
        for b in rows[i + 1:]:
            dm, lo, hi, sep = paired_ci(a, b)
            marginal = a["lo"] <= b["hi"] and b["lo"] <= a["hi"]
            gap_raw = a["mean_raw"] - b["mean_raw"]
            out.append({
                "cohort": key, "category": category,
                "a": a["label"], "b": b["label"],
                "gap_raw": gap_raw, "gap": half_up(gap_raw),
                "marginal_overlap": marginal, "marginal_non_overlap": not marginal,
                "pair_mean": half_up(dm), "pair_lo": half_up(lo),
                "pair_hi": half_up(hi), "pair_sep": sep,
            })
    return out


def _design_for(a):
    """(has_budget, design m) for an adjacent row in one queue/category."""
    if a["cat"] == "Agent":
        return True, AGENT_M
    if a["cat"] == "VLA" and a["cohort"] == "A":
        return True, VLA_M
    return False, None


def _adj_row(a, b):
    gap_raw = a["mean_raw"] - b["mean_raw"]
    dm, lo, hi, sep = paired_ci(a, b)
    has_budget, m = _design_for(a)
    row = {
        "cohort": a["cohort"], "category": a["cat"],
        "a": a["label"], "b": b["label"],
        "gap": half_up(gap_raw), "gap_raw": gap_raw,
        "design_m": m, "has_budget": has_budget,
        "neff": None, "n0": None, "n05": None, "n10": None,
        "pair_lo": half_up(lo), "pair_hi": half_up(hi), "pair_sep": sep,
        "resolution_limited": False, "budget_low": None,
    }
    if has_budget:
        row["neff"] = round(2 * Z * Z * 0.25 / (gap_raw / 100) ** 2, 1)
        row["n0"] = req_per_group(gap_raw, 0.0, m)
        row["n05"] = req_per_group(gap_raw, 0.05, m)
        row["n10"] = req_per_group(gap_raw, 0.10, m)
    # Omnimind − baseline: both printed Overall values are 1dp. The budget
    # envelope is locked to the printed-total layer (|δ| < 0.20); the
    # track-derived 0.100 point gap is not printed, and only the δ=0.2 lower
    # bound is reported.
    if a["label"].startswith("FF Omnimind") and b["label"].startswith("GPT-6.2-Astra"):
        row["resolution_limited"] = True
        row["gap"] = None
        row["gap_raw"] = None
        row["neff"] = None
        row["n0"] = row["n05"] = row["n10"] = None
        row["budget_low"] = {
            "delta": RESOLUTION_LIMIT,
            "n0": req_per_group(RESOLUTION_LIMIT, 0.0, AGENT_M),
            "n05": req_per_group(RESOLUTION_LIMIT, 0.05, AGENT_M),
            "n10": req_per_group(RESOLUTION_LIMIT, 0.10, AGENT_M),
        }
    return row


def cohort_adjacent(key, category):
    """Adjacent-rank pairs within one queue and one leaderboard category."""
    by_rank = sorted(_queue_rows(key, category), key=lambda r: -r["mean_raw"])
    return [_adj_row(a, b) for a, b in zip(by_rank, by_rank[1:])]


def adjacent_rows():
    """All source-queue adjacent pairs: A Agent, A VLA, B Agent, B VLA."""
    return (cohort_adjacent("A", "Agent") + cohort_adjacent("A", "VLA")
            + cohort_adjacent("B", "Agent") + cohort_adjacent("B", "VLA"))


def _merged_pairs(category):
    """Descriptive merged-universe pairs within one category (no adjacency claim)."""
    rows = [r for r in entries() if r["cat"] == category]
    out = []
    for i, a in enumerate(rows):
        for b in rows[i + 1:]:
            dm, lo, hi, sep = paired_ci(a, b)
            marginal = a["lo"] <= b["hi"] and b["lo"] <= a["hi"]
            gap_raw = a["mean_raw"] - b["mean_raw"]
            out.append({
                "a": a["label"], "b": b["label"], "gap_raw": gap_raw,
                "gap": half_up(gap_raw),
                "marginal_overlap": marginal, "marginal_non_overlap": not marginal,
                "pair_mean": half_up(dm), "pair_lo": half_up(lo),
                "pair_hi": half_up(hi), "pair_sep": sep,
            })
    return out


def agent_pairs():
    return _merged_pairs("Agent")


def vla_pairs():
    return _merged_pairs("VLA")


def overlap(rows):
    """Marginal interval overlap count (descriptive screen only), Agent."""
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
    """Episodes per system to separate the 4.32-pt reference gap (Agent design).

    The reference pair (GPT-Ada vs HexaShell) are both Agent systems, so the
    gap is projected onto the Agent m=24 design only; the VLA m≈5.1 design
    does not apply to this contrast.
    """
    out = []
    for rho in RHOS:
        out.append({"icc": f"{rho:.2f}",
                    "agent": req_per_group(REFERENCE["gap"], rho, AGENT_M)})
    return out


def _cat_summary(key, category):
    ps = cohort_pairs(key, category)
    return {
        "entries": len(_queue_rows(key, category)),
        "pairs_total": len(ps),
        "marginal_non_overlap": sum(p["marginal_non_overlap"] for p in ps),
        "paired_sep": sum(p["pair_sep"] for p in ps),
        "adjacent": len(cohort_adjacent(key, category)),
    }


def _cohort_summary(key):
    return {"agent": _cat_summary(key, "Agent"), "vla": _cat_summary(key, "VLA")}


def compute() -> dict:
    rows = entries()
    ov = overlap(rows)
    agents = agent_pairs()
    vlas = vla_pairs()
    return {
        "entries": rows,
        "pairs": agents,
        "vla_pairs": vlas,
        "overlap": ov,
        "cohorts": {"A": _cohort_summary("A"), "B": _cohort_summary("B")},
        "hero": {"n": len(rows),
                 "max_delta": half_up(max(abs(r["delta"]) for r in rows)),
                 "overlap": f"{ov['overlap']}/{ov['pairs']}",
                 "marginal_non_overlap": sum(p["marginal_non_overlap"] for p in agents),
                 "paired_sep": sum(p["pair_sep"] for p in agents),
                 "pairs_total": len(agents),
                 "vla_pairs_total": len(vlas),
                 "vla_marginal_non_overlap": sum(p["marginal_non_overlap"] for p in vlas),
                 "vla_paired_sep": sum(p["pair_sep"] for p in vlas),
                 "gap": REFERENCE["gap"],
                 "budget0": budget432()[0]["agent"]},
        "contrast": REFERENCE,
        "capacity": capacity_rows(),
        "budget432": budget432(),
        "adjacent": adjacent_rows(),
    }
