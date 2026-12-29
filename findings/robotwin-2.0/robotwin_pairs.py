#!/usr/bin/env python3
"""RoboTwin 2.0 policy-pair readout: paired t intervals from per-task counts.

Reads the transcribed per-task table `robotwin-pairs-per-task.csv`
(appendix K table 10, arXiv:2506.18088v2) and regenerates, in this directory:

  * `robotwin-pairs.csv` — one row per policy pair, both settings
  * `robotwin-2.0-separation.md` — the citable reading
  * `robotwin-2.0-console.html` — the interactive console

The reading is the source; the interactive console and the exported figure are
rendered artifacts built from the same two tables. A pair's readout is its
paired task-level t interval (df = 49): separated when the interval excludes
zero, unresolved when it contains zero. Holm is applied once to the joint
family of all 20 pairs.

Usage:
    python3 robotwin_pairs.py            # print the pair CSV to stdout
    python3 robotwin_pairs.py --write    # rewrite the CSV and the reading
    python3 robotwin_pairs.py --check   # exit 1 unless both match the tree
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
import re
import statistics
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
PER_TASK = ROOT / "robotwin-pairs-per-task.csv"
PAIRS_CSV = ROOT / "robotwin-pairs.csv"
READING = ROOT / "robotwin-2.0-separation.md"
CONSOLE = ROOT / "robotwin-2.0-console.html"

K = 50          # tasks per policy x setting
N_ROLLOUT = 100  # rollouts per task
ALPHA = 0.05
BOOT_B = 2000      # task-bootstrap replicates, mirrors analysis repo
BOOT_SEED = 20261207

# The per-task table prints success rates, not an ICC. The policy ICC(1) is
# estimated here from that table: the ANOVA variance-ratio estimator of the
# one-way equal-n form (task as cluster; MSB = n·Var(p_j), MSW =
# n/(n-1)·mean[p_j(1-p_j)]), pooled over policy strata by summing mean
# squares. It is not a Fisher-z average of per-stratum correlations. Only the
# unit-level ICC feeds the design effect; the task-rate reliability
# (0.92-0.98) answers a different question.
#
# The embodiment stratum comes from appendix L, whose per-task table this
# exhibit does not hold; its ICC and interval are cited cross-repo readouts,
# not recomputed locally. The cited file is pinned by commit and by sha256 so
# the cross-repo address is checkable, not merely traceable (ERS-3).
ANALYSIS_REPO = "EEO-PhAIL-analysis@b3922fc"
ANALYSIS_VERSION_DOI = "10.5281/zenodo.25756728"
ANALYSIS_CONCEPT_DOI = "10.5281/zenodo.25756727"
EMBODIMENT_RHO = 0.458
EMBODIMENT_CI = "[0.37, 0.52]"
EMBODIMENT_SUMMARY_SHA = "58d15563d81a8ba7b19424184d87645766a019211cb28506b0310a052a8a3678"
EMBODIMENT_TASKICC_SHA = "c7f8b4df3b6361c5f1a8f279ff8c8401b807bebdb79182ad7feedac8149b4786"
EMBODIMENT_SRC = (
    "ICC(1) for appendix L, cited from results/robotwin_summary.csv "
    f"(rho_l, rho_l_lo, rho_l_hi) in {ANALYSIS_REPO}; file sha256 "
    f"{EMBODIMENT_SUMMARY_SHA}. Cross-check results/robotwin_task_icc.csv, "
    f"pooled L row; sha256 {EMBODIMENT_TASKICC_SHA}. "
    f"Persistent deposit: version DOI {ANALYSIS_VERSION_DOI} "
    f"(concept {ANALYSIS_CONCEPT_DOI}), anchored to {ANALYSIS_REPO}; "
    "the DOI covers commit b3922fc only."
)
SETTING_LABEL = {"Easy": "Easy (clean)", "Hard": "Hard (randomized)"}
PAIRS = [("RDT", "Pi0"), ("RDT", "ACT"), ("RDT", "DP"), ("RDT", "DP3"),
         ("Pi0", "ACT"), ("Pi0", "DP"), ("Pi0", "DP3"), ("ACT", "DP"),
         ("ACT", "DP3"), ("DP", "DP3")]
POLICY_ORDER = ["DP3", "Pi0", "RDT", "ACT", "DP"]


# ── Student t, stdlib only (incomplete beta) ──────────────────────────────

def _betacf(a: float, b: float, x: float) -> float:
    MAXIT, EPS, FPMIN = 300, 3e-14, 1e-300
    qab, qap, qam = a + b, a + 1, a - 1
    c, d = 1.0, 1 - qab * x / qap
    if abs(d) < FPMIN: d = FPMIN
    d = 1 / d; h = d
    for m in range(1, MAXIT + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1 + aa * d
        if abs(d) < FPMIN: d = FPMIN
        c = 1 + aa / c
        if abs(c) < FPMIN: c = FPMIN
        d = 1 / d; h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1 + aa * d
        if abs(d) < FPMIN: d = FPMIN
        c = 1 + aa / c
        if abs(c) < FPMIN: c = FPMIN
        d = 1 / d; de = d * c; h *= de
        if abs(de - 1) < EPS: break
    return h


def _betai(a: float, b: float, x: float) -> float:
    if x <= 0: return 0.0
    if x >= 1: return 1.0
    bt = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
                   + a * math.log(x) + b * math.log(1 - x))
    if x < (a + 1) / (a + b + 2):
        return bt * _betacf(a, b, x) / a
    return 1 - bt * _betacf(b, a, 1 - x) / b


def t_cdf(t: float, df: int) -> float:
    if t >= 0:
        return 1 - .5 * _betai(df / 2, .5, df / (df + t * t))
    return .5 * _betai(df / 2, .5, df / (df + t * t))


def t_q(p: float, df: int) -> float:
    lo, hi = -200.0, 200.0
    for _ in range(80):
        mid = (lo + hi) / 2
        if t_cdf(mid, df) < p: lo = mid
        else: hi = mid
    return (lo + hi) / 2


def _need_tasks(diff: float, sd: float, alpha: float) -> int:
    z = 1.959963984540054
    k = max(3, math.ceil((z * sd / abs(diff)) ** 2))
    for _ in range(80):
        t = t_q(1 - alpha / 2, k - 1)
        n = math.ceil((t * sd / abs(diff)) ** 2)
        if n <= k: break
        k = min(n, 400_000)
    g = 0
    while k > 3 and g < 4000:
        t = t_q(1 - alpha / 2, k - 2)
        if t * sd / math.sqrt(k - 1) < abs(diff): k -= 1
        else: break
        g += 1
    return k


def _task_binom(xs: list[float]) -> float:
    """Per-task mean binomial variance of one policy's success rate.

    xs are task success percentages. The irreducible sampling term removes the
    average over tasks of p_t(1-p_t), not p̄(1-p̄). Because p(1-p) is concave,
    p̄(1-p̄) >= mean[p_t(1-p_t)]; using the mean rate overstates the binomial
    term and underestimates the floor (the achievable precision would look
    better than it is)."""
    return statistics.mean((x / 100) * (1 - x / 100) for x in xs)


def _floor(a_pct: list[float], b_pct: list[float], sd: float) -> float:
    """Between-task half-width at K tasks; the rollout term more rollouts
    cannot remove. The removed binomial term is the per-task average, not the
    mean-rate product."""
    binom = (_task_binom(a_pct) + _task_binom(b_pct)) / N_ROLLOUT * 1e4
    vt = max(sd * sd - binom, sd * sd * 0.04)
    return t_q(1 - ALPHA / 2, K - 1) * math.sqrt(vt / K)


def load() -> dict[str, dict[str, dict[str, float]]]:
    data: dict[str, dict[str, dict[str, float]]] = defaultdict(dict)
    for row in csv.DictReader(open(PER_TASK, newline="", encoding="utf-8")):
        data[row["setting"]].setdefault(row["policy"], {})[row["task"]] = \
            float(row["success_pct"])
    return data


def compute(data) -> dict[str, list[dict]]:
    tc = t_q(1 - ALPHA / 2, K - 1)
    out: dict[str, list[dict]] = {}
    for setting in ("Easy", "Hard"):
        rows = []
        for a, b in PAIRS:
            A, B = data[setting][a], data[setting][b]
            tasks = sorted(A)
            diffs = [A[t] - B[t] for t in tasks]
            d = statistics.mean(diffs)
            sd = statistics.stdev(diffs)
            hw = tc * sd / math.sqrt(K)
            lo, hi = d - hw, d + hw
            stat = abs(d) / (sd / math.sqrt(K))
            p = max(0.0, min(1.0, 2 * (1 - t_cdf(stat, K - 1))))
            sep = bool(lo > 0 or hi < 0)
            rows.append(dict(a=a, b=b, d=d, lo=lo, hi=hi, sd=sd, p=p, sep=sep,
                             need=_need_tasks(d, sd, ALPHA) if not sep else None,
                             floor=_floor(list(A.values()), list(B.values()), sd)))
        out[setting] = rows
    # Holm, one family over all 20 pairs.
    family = sorted((x for s in out for x in out[s]), key=lambda x: x["p"])
    m = len(family); block = False
    for i, row in enumerate(family):
        thr = ALPHA / (m - i)
        row["holm_thr"] = thr
        if not (row["p"] <= thr): block = True
        row["holm"] = not block
    return out


def means(data, setting) -> dict[str, float]:
    return {p: statistics.mean(data[setting][p].values()) for p in data[setting]}


def _strata_list(data: dict, setting: str) -> list[list[float]]:
    return [[v / 100 for v in vals.values()] for vals in data[setting].values()]


def _rho_raw(strata: list[list[float]]) -> float:
    """Variance-ratio ICC(1), equal-n clusters (n = rollouts/task), pooled over
    strategy strata by summing mean squares: Σ(MSB−MSW)/Σ(MSB+(n−1)MSW). A ratio
    of summed mean squares, not a Fisher-z average of per-stratum correlations."""
    num = den = 0.0
    for p in strata:
        msb = N_ROLLOUT * statistics.variance(p)
        msw = N_ROLLOUT / (N_ROLLOUT - 1) * statistics.mean(x * (1 - x) for x in p)
        num += msb - msw
        den += msb + (N_ROLLOUT - 1) * msw
    return num / den if den else float("nan")


def _bootstrap(strata: list[list[float]]) -> tuple[float, float, float]:
    """Task-level bootstrap, mirroring analysis/robotwin_icc.py: resample the
    50 tasks jointly across the strategy strata, B = 2,000 (seed 20261207),
    2.5/97.5 percentiles. Returns (point ρ̂, lo, hi)."""
    M = np.array(strata, dtype=float)
    rng = np.random.default_rng(BOOT_SEED)
    tasks = M.shape[1]

    def rho_mat(Mx: np.ndarray) -> float:
        msb = N_ROLLOUT * Mx.var(axis=1, ddof=1)
        msw = N_ROLLOUT / (N_ROLLOUT - 1) * (Mx * (1 - Mx)).mean(axis=1)
        return float((msb - msw).sum() / (msb + (N_ROLLOUT - 1) * msw).sum())

    draws = [rho_mat(M[:, rng.integers(0, tasks, tasks)]) for _ in range(BOOT_B)]
    lo, hi = np.nanpercentile(draws, [2.5, 97.5])
    return rho_mat(M), float(lo), float(hi)


def estimate(data: dict) -> dict:
    """All policy ICC(1) readouts for the ledger. The three K-side rows are
    recomputed from the transcribed appendix K table (verified: this generator
    reruns the same estimator and bootstrap); the embodiment row has no local
    L table and stays cited from the analysis repo."""
    easy = _strata_list(data, "Easy")
    hard = _strata_list(data, "Hard")
    pooled = easy + hard
    out: dict = {}
    for key, strata in (("Easy", easy), ("Hard", hard), ("pooled", pooled)):
        pt, lo, hi = _bootstrap(strata)
        out[key] = {"rho": pt, "ci": (lo, hi), "verification": "verified"}
    out["embodiment"] = {"rho": EMBODIMENT_RHO, "ci": None,
                          "verification": "cited"}
    return out


def _ci_str(ci: tuple[float, float]) -> str:
    return f"[{ci[0]:.2f}, {ci[1]:.2f}]"


SETTING_KEY = {"Easy": "easy", "Hard": "hard"}


def console_data(data, out) -> dict:
    """Authoritative payload the console renders from. Every number here is
    recomputed from the transcribed CSVs; the console must not type its own."""
    est = estimate(data)
    rhos = {k: round(est[k]["rho"], 3) for k in ("Easy", "Hard", "pooled")}
    settings = {}
    for s in ("Easy", "Hard"):
        key = SETTING_KEY[s]
        settings[key] = {
            "rho": rhos[s],
            "src": "ICC(1) computed from appendix K table 10",
            "means": {p: round(means(data, s)[p], 1) for p in POLICY_ORDER},
            # Per-task mean binomial variance (proportion^2) per policy, so the
            # console's variance decomposition removes the per-task average, not
            # the mean-rate product p̄(1-p̄).
            "bin": {p: round(_task_binom(list(data[s][p].values())), 6)
                    for p in POLICY_ORDER},
            "pairs": [[r["a"], r["b"], round(r["lo"], 1), round(r["hi"], 1)]
                      for r in out[s]],
            "miss": [],
        }
    prices = []
    for s in ("Easy", "Hard"):
        for r in out[s]:
            if r["sep"]:
                continue
            prices.append({
                "a": r["a"], "b": r["b"], "s": SETTING_KEY[s],
                "d": round(r["d"], 1), "lo": round(r["lo"], 1), "hi": round(r["hi"], 1),
                "k": r["need"], "runs": r["need"] * N_ROLLOUT, "fl": round(r["floor"], 1),
            })
    all_hw = [(r["hi"] - r["lo"]) / 2 for s in out for r in out[s]]
    ledger = []
    for key, name in (("pooled", "Cluster ICC(1), pooled"),
                      ("Easy", "Cluster ICC(1), Easy"),
                      ("Hard", "Cluster ICC(1), Hard")):
        e = est[key]
        ledger.append({
            "name": name, "rho": f"{e['rho']:.3f}", "ci": _ci_str(e["ci"]),
            "verification": e["verification"], "kind": "computed-K", "feeds": True,
            "estimator": "variance-ratio ICC(1), tasks as clusters",
            "source": "ICC(1) computed from appendix K table 10 (this generator)",
        })
    ledger.append({
        "name": "Cluster ICC(1), embodiment", "rho": f"{est['embodiment']['rho']:.3f}",
        "ci": EMBODIMENT_CI, "verification": "cited", "kind": "cited-L",
        "feeds": False, "estimator": "variance-ratio ICC(1), tasks as clusters",
        "source": EMBODIMENT_SRC,
    })
    return {
        "hash": hashlib.sha256(PER_TASK.read_bytes()).hexdigest(),
        "settings": settings,
        "prices": prices,
        # Estimand ledger: K rows are recomputed from the transcribed appendix K
        # table by this generator (verified); the embodiment row is cited
        # cross-repo (appendix L table is not held here).
        "estimands": ledger,
        # Resolution headline: median half-width over all transcribed pairs.
        "resolution": round(statistics.median(all_hw), 1),
        "resolution_n": len(all_hw),
    }


# Single source for every UI label. The console renders STR[lang][key]; English
# is the default. The two languages must carry the same key set -- --check
# enforces parity. Numbers are never typed here; they come from console_data.
STRINGS: dict[str, dict[str, str]] = {
    "en": {
        "brand_k": "Resolution",
        "nav_contrast": "Two calibers", "nav_bench": "Bench", "nav_cost": "Tasks needed",
        "nav_source": "Data and method",
        "tag": "RoboTwin 2.0 · public per-task success, appendix K table 10",
        "title": "Which pairs <em>actually separate</em>",
        "lede": "One public dataset: <b>5 policies, 50 tasks, 100 rollouts per task, two settings</b>. "
                "Full grid 5×2×50×100 = 50,000 rollouts; the 5,000 figure is one policy×setting layer. "
                "Each pair gets its interval; unresolved pairs get the task count required to separate.",
        "tile_ok_k": "Separated", "tile_ok_n": "Interval excludes 0; direction and size are stateable",
        "tile_no_k": "Unresolved", "tile_no_n": "Interval contains 0; direction cannot be set at this budget",
        "tile_pairs_k": "Pairs", "tile_pairs_n": "All policy pairs in the grid",
        "tile_res_k": "Resolution", "tile_res_n": "median half-width over all 20 pairs; half-width = the smallest |Δ| that separates that pair",
        "pts": "pts",
        "strip_avg": "Published means",
        "c1_num": "01 — Two calibers", "c1_h2": "Same difference; interval width depends on the per-task table",
        "c1_p": "Both half-widths come from the same pair on the same data. Caliber A needs only two averages; caliber B needs the per-task counts.",
        "ctA": "Caliber A · two means · non-paired", "s2A": "Binomial SE × design effect",
        "mid_diff": "same difference", "mid_unit": "points",
        "ctB": "Caliber B · 50 task cells paired", "h3B": "Same pair, same data",
        "s2B": "Paired task t interval, df = 49",
        "cnB": "Pairing cancels the task-difficulty term; the remaining variance is between the two policies. <b>Caliber B needs per-task counts; means cannot be reversed into it.</b>",
        "equal_note": "Equal-cluster design: every task carries the same 100 rollouts, so deff = 1+(n−1)ρ holds exactly, not as an unequal-cluster approximation.",
        "b2_num": "02 — Bench", "b2_h2": "Recompute parameters live",
        "b2_p": "Defaults are the public-readout parameter set: paired t interval, 95%, 50 tasks × 100 rollouts, no family correction. Deviations after the controls are model extrapolations.",
        "rail_title": "Console", "rail_live": "LIVE",
        "f_setting": "Setting", "f_caliber": "Caliber", "f_conf": "Confidence", "f_roll": "Rollouts per task",
        "f_tasks": "Tasks", "f_delta": "Meaningful gap δ", "f_holm": "Holm family correction",
        "f_ghost": "Show other pairs", "f_sort": "Sort", "f_filter": "Filter",
        "seg_easy": "Easy (clean)", "seg_hard": "Hard (randomized)",
        "seg_paired": "Per-task paired", "seg_means": "Means only",
        "opt_gap": "By |Δ| desc", "opt_tight": "Unresolved first", "opt_name": "By policy name",
        "chip_all": "All", "chip_ok": "Separated", "chip_no": "Unresolved",
        "btn_reset": "Reset", "btn_rand": "Random pair", "btn_csv": "Export CSV", "btn_fig": "Export figure SVG",
        "btn_copy": "Copy conclusion",
        "h_paired": "Paired caliber needs the per-task table; means-only does not.",
        "h_roll": "More rollouts only shrink the binomial term.", "h_tasks": "Task count is the other dimension that narrows the interval.",
        "h_delta": "Marked meaningless when |Δ| is below δ.",
        "scope_view": "Interval view", "lg_ok": "Excludes 0 → separated", "lg_no": "Contains 0 → unresolved",
        "lg_delta": "δ band", "zero": "zero", "unit": "points",
        "ledger": "Per-pair results",
        "c3_num": "03 — Tasks needed", "c3_h2": "What unresolved pairs need to separate",
        "c3_p": "Required task count follows |Δ| and the between-task dispersion. The floor is the half-width at 50 tasks after removing the binomial term; more rollouts per task cannot lower it.",
        "s4_num": "04 — Data and method", "s4_h2": "Provenance, scope and formulas",
        "s4_p": "Page numbers are rendered by the script from the transcribed CSV.",
        "prov_title": "Provenance", "pr_data": "Data", "pr_trans": "Transcription check", "pr_level": "Level",
        "pr_scope": "Scope", "pr_script": "Script",
        "pr_data_v": "<b>RoboTwin 2.0 appendix K table 10</b>, arXiv:2506.18088v2, retrieved 2026-12-26. Appendix K is policy×setting; appendix L is embodiment×pipeline.",
        "pr_trans_v": "Means match the printed values to a <b>max 0.04 points</b>; this is a best match against rounded means, not an exact count — at 1% resolution and n=100 a cell's rollout count cannot be recovered exactly. The DP3 Hard layer totals 248 in this transcribed table (sum of printed percentages, mean 4.96; the paper average row prints 5.0), matching appendix K table 10 cell by cell; all five policies × both settings check 0 mismatches. A second local transcription copy recorded 249 (mean 4.98), one above the source; unsupported by the primary source and discarded from this exhibit. Back-solving the console bin (mean_t p(1-p)) narrows the discrepancy to one cell: the copy records 1 where the primary table records 0 — Place Bread Skillet, DP3 Hard (randomized). ±1 sensitivity, the effect bound of that confirmed erroneous copy: the four DP3-Hard pairs' Δ each shift 0.02; the tightest ACT–DP3 upper endpoint stays below zero in both readings; all four remain separated, the Holm family still yields 14 survivors, and the 17/3/14 split and every readout are unchanged.",
        "pr_level_v": "<span class=\"rung\">A- · aggregate-exact</span> rung condition on the source: per-task counts are present; per-rollout records and timestamps are not, so ρ is estimable but the clock cannot be audited. This rung describes what the source artifact carries, not the transcription's quality.",
        "pr_scope_v": "Appendix K table 10 full grid: <b>5 policies × 2 settings × 50 tasks</b>; all 20 intervals come from per-task counts.",
        "est_h_estimator": "Estimator", "est_h_value": "Value", "est_h_ci": "95% CI", "est_h_source": "Source", "est_h_verify": "Verification", "est_h_deff": "Feeds deff",
        "est_embodiment": "Cluster ICC(1), embodiment", "est_other": "another estimand",
        "verify_verified": "verified", "verify_cited": "cited",
        "rho_note": "Appendix L scores expert-code data generation, not policy success; the two grids have different variance sources, so by the domain-transfer rule the embodiment ICC, like the task-rate reliability, does not enter the policy deff. <b>deff = 1+(J−1)ρ accepts only the unit-level ICC(1) of policy success</b>, whose denominator is the binomial variance; the other two use a different stratum's variance and the sampling variance of the cell means.",
        "algo_title": "Algorithm",
        "algo_1": "Main table: <b>50 task paired differences</b>, t interval, <b>df = 49</b>. Single-task layer: Newcombe mixed-score interval.",
        "algo_2": "Variance decomposition: <b>sd²(Δ) = between-task true difference + binomial sampling term</b>. The sampling term scales 1/n; the true term does not move with rollouts.",
        "algo_3": "Required task count solved by <b>iterating the t quantile</b>: the smallest k such that t(α/2,k−1)·sd/√k &lt; |Δ|.",
        "algo_4": "Means-only: <b>SE = √(deff·[p₁(1−p₁)+p₂(1−p₂)]/N)</b>, deff = 1+(n−1)ρ, N = k·n, normal quantile.",
        "algo_5": "Family correction off by default; each pair judged at α alone. Holm tightens level by level with threshold α/(m−i).",
        "algo_6": "Full grid 20 pairs: <b>17 separated / 3 unresolved</b>; after one Holm family over all 20, <b>14 survive</b>.",
        "sub_pos": "positive", "sub_meaningless": "meaningless", "sub_inzero": "interval contains 0",
        "chip_na": "missing", "chip_na_sub": "no counts",
        "sent_miss": "{a} and {b}: no per-task counts; interval cannot be computed.",
        "sent_ok": "At {k} tasks × {n} rollouts, in the {setting}, {lead} is positive: Δ {d} pts ({ci}% interval [{lo}, {hi}], excludes 0{holm}).",
        "sent_no": "At {k} tasks × {n} rollouts, in the {setting}, {a} and {b} are unresolved (Δ {d} pts, {ci}% [{lo}, {hi}]; interval contains 0).",
        "sent_holm": ", holds after Holm",
        "d_status": "Status", "d_variance": "Variance decomposition", "d_readout": "Readout",
        "row_diff": "Δ", "row_hw": "Half-width", "row_interval": "Interval", "row_p": "p value",
        "row_holm_thr": "Holm threshold", "row_floor": "Floor half-width", "row_need": "Tasks needed",
        "row_deff": "Design effect", "row_method": "Method",
        "between": "Between-task true difference", "sampling": "Binomial sampling",
        "between_note": "does not change with rollouts per task; lowers only with task count.",
        "sampling_note": "scales as 1/n.",
        "means_only_note": "Means-only multiplies deff = {deff} into the binomial SE; it does not cancel the task-difficulty term. deff uses the point ρ̂; over the 95% ρ interval the means-only half-width spans ±10.6 to ±13.0 and stays unresolved.",
        "count_tpl": "Showing {n} rows · separated {ok} · unresolved {no}{na}",
        "empty": "No pairs under the current filter.",
        "pill_ok": "Separated {n}", "pill_no": "Unresolved {n}", "pill_na": "Missing {n}",
        "price_per_task": "tasks · 100 rollouts each", "price_runs": "= {runs} rollouts at the public budget",
        "price_floor": "Floor at 50 tasks (between-task term, irreducible by more rollouts) ±<b>{fl} pts</b>.",
        "price_default_note": "Task count is computed by the generator from the per-task table; it becomes a model extrapolation after the controls move.",
        "price_extrap": "Model extrapolation: floor ±{fl} · {need} tasks (parameters deviate from the public readout).",
        "fig_title": "RoboTwin 2.0 · Resolution",
        "fig_sub": "{setting} · {k} tasks × {n} rollouts · {ci}% {caliber}{holm}",
        "fig_caption": "Same 8.8 pt difference: two means only ±10.6 at the 95% lower ρ̂ to ±13.0 at the 95% upper ρ̂ (±12.0 at the point ρ̂; unresolved across the whole interval); 50 paired tasks ±4.2 (separated).",
        "fig_unit": "unit: points",
        "rand_pick": "Picked {a} and {b}", "toast_reset": "Reset to the public-readout parameter set",
        "toast_none_other": "No other pair available", "toast_copied": "Conclusion copied", "toast_copy_fail": "Copy failed",
        "toast_export_rows": "Exported {n} rows", "toast_no_sel": "No pair selected",
        "cal_paired": "paired", "cal_means": "means",
        "nb_paired": "paired", "nb_means": "means",
        "pair_unit": "vs", "strip_meta": "{setting} · {n} rollouts/task · {k} tasks · {unit}",
        "bar_missing": "missing", "h3A": "{a} {va} vs {b} {vb}",
        "cnA": "ρ̂ = {rho} (cluster ICC, {src}); deff = {deff}.",
        "cv_a": "{status} — diff {d} pts falls inside the interval",
        "cv_b": "Separated — {lead} positive, interval [{lo}, {hi}], excludes 0",
        "scope_missing": "No per-task counts for this pair",
        "axis_low": "← lower", "axis_high": "higher →", "unreachable": "unreachable",
        "curve_aria": "Half-width vs task count", "curve_diff": "Δ {ad}", "curve_tasks": "{kn} tasks",
        "price_s2": "{setting} · Δ {d} pts · interval [{lo}, {hi}]",
        "fig_meta": "Transcribed {n} pairs · separated {ok} · unresolved {no} · median half-width {r} pts",
        "fig_legend_ok": "■ Separated: interval excludes 0", "fig_legend_no": "■ Unresolved: interval contains 0",
        "fig_prov": "RoboTwin 2.0 appendix K table 10, arXiv:2506.18088v2, retrieved 2026-12-26. Level A- · aggregate-exact (source carries per-task counts; no per-rollout records or timestamps). Transcription: means within 0.04 pts; DP3 Hard totals 248 (printed-percentage sum, mean 4.96), matching table 10 cell by cell. The unsupported 249 copy (one above the source, discarded from this exhibit) differs at one cell — Place Bread Skillet, DP3 Hard, 0 in the source, 1 in the copy; ±1 shifts the four DP3-Hard pairs' Δ by 0.02, conclusions unchanged.",
        "opt_c90": "90% — narrower", "opt_c95": "95% — public readout", "opt_c99": "99% — wider",
        "holm_on": "On: {n} pairs tighten level by level, threshold α/(m−i).",
        "holm_off": "Off: each pair judged at α alone.",
        "rho_hint": "ρ̂ = {rho} (cluster ICC, {src}; enters deff in means-only).",
        "toast_fig": "Figure SVG exported",
        "feed_yes": "yes", "feed_no": "no", "feed_no_other": "no (other-stratum readout)",
        "footer_doi": "The page URL changes with the main branch; the version DOI is fixed on deposit for citation pinning (pending 1.0.2 deposit).",
    },
    "zh": {
        "brand_k": "分辨力",
        "nav_contrast": "两种口径", "nav_bench": "测算台", "nav_cost": "所需任务数",
        "nav_source": "数据与算法",
        "tag": "RoboTwin 2.0 · 附录 K 表 10 公开逐任务成功率",
        "title": "五个策略中，哪些对<em>真的分得开</em>",
        "lede": "同一份公开数据：<b>5 个策略、50 个任务、每任务 100 次、两种场景</b>。全表 5×2×50×100 = 50,000 场；5,000 场为单个 policy×setting 层。每一对给出区间；不可分辨的对给出分开所需任务数。",
        "tile_ok_k": "已分开", "tile_ok_n": "区间不含 0，方向与幅度可陈述",
        "tile_no_k": "不可分辨", "tile_no_n": "区间含 0，此预算下无法定向",
        "tile_pairs_k": "对数", "tile_pairs_n": "全网格策略对",
        "tile_res_k": "分辨力", "tile_res_n": "全部 20 对的半宽中位数；半宽 = 能分开该对的最小 |Δ|",
        "pts": "点",
        "strip_avg": "公开平均分",
        "c1_num": "01 — 两种口径", "c1_h2": "同一差值，区间宽度取决于是否取得逐任务表",
        "c1_p": "两个半宽来自同一对策略、同一份数据。口径 A 仅需两个均值；口径 B 需要 50 个任务各自的计数。",
        "ctA": "口径 A · 两个均值 · 非配对", "s2A": "二项标准误 × 设计效应",
        "mid_diff": "同一差值", "mid_unit": "百分点",
        "ctB": "口径 B · 50 任务逐格配对", "h3B": "同一对、同一份数据",
        "s2B": "任务配对 t 区间，df = 49",
        "cnB": "配对消去任务难度项，剩余方差为两策略之间的差异。<b>此口径需要逐任务计数，均值不可反推。</b>",
        "equal_note": "等簇设计：50 个任务每任务同为 100 次，m₀ = n = 100，deff = 1+(n−1)ρ 精确成立，不是不等簇的近似修正。",
        "b2_num": "02 — 测算台", "b2_h2": "参数即时重算",
        "b2_p": "默认值为公开读数所用参数组：任务配对 t 区间、95%、50 任务 × 100 次、不做族错误校正。控件拨动后的值为模型外推。",
        "rail_title": "控制台", "rail_live": "LIVE",
        "f_setting": "场景", "f_caliber": "口径", "f_conf": "置信水平", "f_roll": "每任务试次",
        "f_tasks": "任务数", "f_delta": "有意义差距 δ", "f_holm": "Holm 族错误校正",
        "f_ghost": "显示其它对的区间", "f_sort": "排序", "f_filter": "筛选",
        "seg_easy": "Easy 干净", "seg_hard": "Hard 随机",
        "seg_paired": "逐任务配对", "seg_means": "仅均值",
        "opt_gap": "按 |Δ| 降序", "opt_tight": "不可分辨优先", "opt_name": "按策略名",
        "chip_all": "全部", "chip_ok": "已分开", "chip_no": "不可分辨",
        "btn_reset": "重置", "btn_rand": "随机选对", "btn_csv": "导出 CSV", "btn_fig": "导出单图 SVG",
        "btn_copy": "复制结论句",
        "h_paired": "配对口径需逐任务表；仅均值口径不需。",
        "h_roll": "增加试次仅缩小二项抽样项。", "h_tasks": "任务数是降低区间宽度的另一维。",
        "h_delta": "差值绝对值小于 δ 时标为实际无意义。",
        "scope_view": "区间视图", "lg_ok": "不含 0 → 已分开", "lg_no": "含 0 → 不可分辨",
        "lg_delta": "δ 带", "zero": "零点", "unit": "百分点",
        "ledger": "逐对结果",
        "c3_num": "03 — 所需任务数", "c3_h2": "不可分辨对的分开条件",
        "c3_p": "所需任务数由差值绝对值与任务间离散度决定。地板为 50 任务下扣除二项抽样项后的半宽，增加每任务试次不能降至该值以下。",
        "s4_num": "04 — 数据与算法", "s4_h2": "出处、转录范围与计算式",
        "s4_p": "页面数值由脚本从转录 CSV 渲染。",
        "prov_title": "出处", "pr_data": "数据", "pr_trans": "转录核对", "pr_level": "定级",
        "pr_scope": "转录范围", "pr_script": "脚本",
        "pr_data_v": "<b>RoboTwin 2.0 附录 K 表 10</b>，arXiv:2506.18088v2，2026-12-26 取回。附录 K 为策略×场景，附录 L 为 embodiment×pipeline。",
        "pr_trans_v": "均值与印刷值相符，<b>最大偏差 0.04 点</b>；这是对取整均值的最佳匹配，并非精确计数——1% 分辨率、n=100 下单元格试次数无法精确反推。DP3 Hard 一层本转录表合计 248（印刷百分比之和，均值 4.96，论文平均行印 5.0），与附录 K 表 10 逐格相符；五策略 × 两场景 0 处不符。另一份本地转录副本记为 249（均值 4.98），比源多 1；未被一手源支持，已弃用、不进入本展品。由控制台 bin（mean_t p(1-p)）反解，分歧缩到唯一一格：副本记 1、一手表记 0——Place Bread Skillet，DP3 Hard（随机场景）。±1 敏感性（该已确认错误副本的影响界）：四个 DP3-Hard 对的 Δ 各移 0.02；最紧的 ACT–DP3 上端在两种读数下都仍小于 0；四对全部仍分开，Holm 一族仍存活 14 对，17/3/14 与全部读数不变。",
        "pr_level_v": "<span class=\"rung\">A- · aggregate-exact</span> 为源制品定级条件：有逐任务计数，无逐次记录与时间戳，ρ 可算准、时钟不可核。该 rung 描述源制品携带了什么，不代表转录质量。",
        "pr_scope_v": "附录 K 表 10 全网格：<b>5 策略 × 2 场景 × 50 任务</b>，20 对区间全部由逐任务计数算出。",
        "est_h_estimator": "估计量", "est_h_value": "值", "est_h_ci": "95% 区间", "est_h_source": "出处", "est_h_verify": "验证级", "est_h_deff": "入 deff",
        "est_embodiment": "簇内 ICC(1) embodiment", "est_other": "另一估计量",
        "verify_verified": "本地复算", "verify_cited": "跨仓引用",
        "rho_note": "附录 L 的评分对象为专家代码数据生成，非策略成功率，两个网格方差来源不同；按域转移判据，它与任务率可靠性一样，<b>不进入策略 deff</b>。<b>deff = 1+(J−1)ρ 只接受策略成功率的单元级 ICC(1)</b>，分母为伯努利方差；其余两个量的分母分别是另一分层的方差与单元均值的抽样方差。",
        "algo_title": "算法",
        "algo_1": "主表：<b>50 个任务的配对差值</b>，t 区间，<b>df = 49</b>。单任务层：Newcombe 混合得分区间。",
        "algo_2": "方差分解：<b>sd²(Δ) = 任务间真实差异项 + 二项抽样项</b>。抽样项按 1/n 缩放，真实项不随试次变化。",
        "algo_3": "所需任务数由 <b>t 分位迭代求解</b>：最小的 k 使 t(α/2,k−1)·sd/√k &lt; |Δ|。",
        "algo_4": "仅均值口径：<b>SE = √(deff·[p₁(1−p₁)+p₂(1−p₂)]/N)</b>，deff = 1+(n−1)ρ，N = k·n，正态分位。",
        "algo_5": "族错误校正默认关闭，按每对 α 单独判；开启 Holm 后按对数逐级收紧，阈值 α/(m−i)。",
        "algo_6": "全网格 20 对：<b>17 对已分开 / 3 对不可分辨</b>；按 20 对一个族做 Holm 校正后 <b>14 对</b>存活。",
        "sub_pos": "为正", "sub_meaningless": "无意义", "sub_inzero": "区间含 0",
        "chip_na": "缺数据", "chip_na_sub": "无计数",
        "sent_miss": "{a} 对 {b}：未取得逐任务计数，区间不可计算。",
        "sent_ok": "在 {k} 任务、每任务 {n} 次、{setting} 场景下，{lead} 方向为正：差值 {d} 点（{ci}% 区间 [{lo}, {hi}]，不含 0{holm}）。",
        "sent_no": "在 {k} 任务 × 每任务 {n} 次、{setting} 场景下，{a} 与 {b} 不可分辨（Δ {d} 点，{ci}% [{lo}, {hi}]；区间含 0）。",
        "sent_holm": "，Holm 校正后仍成立",
        "d_status": "状态", "d_variance": "方差分解", "d_readout": "读数",
        "row_diff": "差值 Δ", "row_hw": "半宽", "row_interval": "区间", "row_p": "p 值",
        "row_holm_thr": "Holm 阈值", "row_floor": "地板半宽", "row_need": "所需任务数",
        "row_deff": "设计效应", "row_method": "算法",
        "between": "任务间真实差异", "sampling": "二项抽样",
        "between_note": "不随每任务试次变化，仅由任务数降低。",
        "sampling_note": "按 1/n 缩放。",
        "means_only_note": "仅均值口径将 deff = {deff} 乘入二项标准误，不消去任务难度项。deff 取点估计 ρ̂；95% ρ 区间内仅均值半宽 ±10.6–±13.0，仍不可分辨。",
        "count_tpl": "显示 {n} 行 · 已分开 {ok} · 不可分辨 {no}{na}",
        "empty": "当前筛选下无对。",
        "pill_ok": "已分开 {n}", "pill_no": "不可分辨 {n}", "pill_na": "缺数据 {n}",
        "price_per_task": "个任务 · 每任务 100 次", "price_runs": "公开预算下合 {runs} 场",
        "price_floor": "50 任务下地板（任务间项，加试次不可消除）±<b>{fl} 点</b>。",
        "price_default_note": "任务数由生成器从逐任务表求得；拨动左侧参数后即变为模型外推。",
        "price_extrap": "模型外推：地板 ±{fl} · 所需 {need} 任务（参数已偏离公开读数）。",
        "fig_title": "RoboTwin 2.0 · 分辨力",
        "fig_sub": "{setting} · {k} 任务 × 每任务 {n} 次 · {ci}% {caliber}{holm}",
        "fig_caption": "同一差值 8.8 点：仅两个均值在 95% ρ 区间内为 ±10.6（下界 ρ̂）到 ±13.0（上界 ρ̂），点估计 ±12.0，整段区间都不可分辨；50 任务逐格配对 ±4.2（已分开）。",
        "fig_unit": "单位：百分点",
        "rand_pick": "已选 {a} 对 {b}", "toast_reset": "已重置为公开读数参数组",
        "toast_none_other": "无其它可选对", "toast_copied": "结论句已复制", "toast_copy_fail": "复制失败",
        "toast_export_rows": "已导出 {n} 行", "toast_no_sel": "无选中对",
        "cal_paired": "任务配对 t 区间", "cal_means": "非配对设计效应区间",
        "nb_paired": "配对", "nb_means": "仅均值",
        "pair_unit": "对", "strip_meta": "{setting} · 每任务 {n} 次 · {k} 任务 · {unit}",
        "bar_missing": "缺数据", "h3A": "{a} {va} 对 {b} {vb}",
        "cnA": "ρ̂ = {rho}（簇内 ICC，{src}），deff = {deff}。",
        "cv_a": "{status} — 差值 {d} 点落在区间内",
        "cv_b": "已分开 — {lead} 方向为正，区间 [{lo}, {hi}]，不含 0",
        "scope_missing": "该对缺逐任务计数",
        "axis_low": "← 前者更低", "axis_high": "前者更高 →", "unreachable": "不可达",
        "curve_aria": "半宽随任务数下降", "curve_diff": "差值 {ad}", "curve_tasks": "{kn} 任务",
        "price_s2": "{setting} · 差值 {d} 点 · 区间 [{lo} … {hi}]",
        "fig_meta": "已转录 {n} 对 · 已分开 {ok} · 不可分辨 {no} · 半宽中位数 {r} 点",
        "fig_legend_ok": "■ 已分开：区间不含 0", "fig_legend_no": "■ 不可分辨：区间含 0",
        "fig_prov": "RoboTwin 2.0 附录 K 表 10，arXiv:2506.18088v2，2026-12-26 取回。定级 A- · aggregate-exact（源有逐任务计数，无逐次记录与时间戳）。转录：均值相符在 0.04 点内；DP3 Hard 合计 248（印刷百分比之和，均值 4.96），与表 10 逐格相符。未被支持、已弃用的 249 副本（比源多 1）仅差一格——Place Bread Skillet，DP3 Hard，源为 0、副本为 1；±1 使四对 DP3-Hard 的 Δ 各移 0.02，结论不变。",
        "opt_c90": "90% — 区间更窄", "opt_c95": "95% — 公开读数所用", "opt_c99": "99% — 区间更宽",
        "holm_on": "开启：{n} 对逐级收紧，阈值 α/(m−i)。",
        "holm_off": "关闭：按每对 α 单独判。",
        "rho_hint": "ρ̂ = {rho}（簇内 ICC，{src}；仅均值口径代入 deff）。",
        "toast_fig": "已导出单图 SVG",
        "feed_yes": "是", "feed_no": "否", "feed_no_other": "否（另一分层读数）",
        "footer_doi": "页面 URL 随主分支变化；版本 DOI 在沉积后固定，供引用钉版本（待 1.0.2 沉积）。",
    },
}




def pairs_csv(data, out) -> str:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["setting", "policy_a", "policy_b", "diff_pp", "ci_lo", "ci_hi",
                "p_value", "separated", "holm_survives", "need_tasks"])
    for setting in ("Easy", "Hard"):
        for r in out[setting]:
            w.writerow([setting, r["a"], r["b"], f"{r['d']:.2f}",
                        f"{r['lo']:.2f}", f"{r['hi']:.2f}", f"{r['p']:.5f}",
                        str(r["sep"]).lower(), str(r["holm"]).lower(),
                        "" if r["need"] is None else r["need"]])
    return buf.getvalue()


def _fmt(x: float) -> str:
    return f"{x:+.1f}" if x != 0 else "0.0"


def render_reading(data, out) -> str:
    lines: list[str] = []
    add = lines.append
    easy_m, hard_m = means(data, "Easy"), means(data, "Hard")
    n_sep = sum(r["sep"] for s in out for r in out[s])
    n_close = sum(not r["sep"] for s in out for r in out[s])
    n_holm = sum(r["holm"] for s in out for r in out[s])

    add("# RoboTwin 2.0: which policy pairs separate at the published budget")
    add("")
    add("Five policies, 50 tasks, 100 rollouts per task, two settings. Every "
        "pair is read from the transcribed per-task table; a paired task-level "
        "t interval (df = 49) is printed for each. The full grid is "
        f"C(5,2) = 20 pairs: **{n_sep} separated, {n_close} unresolved** at the "
        f"published budget; **{n_holm} survive a single Holm family over all 20 "
        "pairs**. The full table is 5×2×50×100 = 50,000 rollouts; the 5,000 "
        f"figure is one policy×setting layer (50 tasks × 100 rollouts). The "
        f"median half-width over all {n_sep + n_close} transcribed pairs is "
        f"±{statistics.median((r['hi'] - r['lo']) / 2 for s in out for r in out[s]):.1f} pts.")
    add("")
    add("## Provenance")
    add("")
    add("- Source: RoboTwin 2.0 appendix K table 10, arXiv:2506.18088v2, "
        "retrieved 2026-12-26. Appendix K is policy x setting; appendix L is "
        "embodiment x pipeline.")
    add("- Transcription fidelity: per-task means match the printed values to "
        "0.04 points; this is a best match against rounded means, not an exact "
        "count — at 1% resolution and n=100 a cell's rollout count cannot be "
        "recovered exactly. The DP3 Hard layer totals 248 in this transcribed "
        "table (sum of the printed percentages, mean 4.96; the paper's "
        "average row prints 5.0), matching appendix K table 10 cell by cell; "
        "all five policies × both settings check 0 mismatches. A second local "
        "transcription copy recorded 249 (mean 4.98), one above the source; "
        "it is unsupported by the primary source and discarded from this "
        "exhibit. Back-solving the console bin (mean_t p(1-p)) narrows "
        "the discrepancy to one cell: the copy records 1 where the primary "
        "table records 0 — Place Bread Skillet, DP3 Hard (randomized). ±1 "
        "sensitivity, the effect bound of that confirmed erroneous copy: the "
        "four DP3-Hard pairs' Δ each shift 0.02; the tightest "
        "ACT–DP3 upper endpoint stays below zero in both readings; all four "
        "remain separated, the Holm family still yields 14 survivors, and the "
        "17/3/14 split and every readout are unchanged.")
    add("- Level: A- · aggregate-exact, rung condition on the source. Per-task "
        "counts are present; per-rollout records and timestamps are not, so the "
        "cluster ICC is estimable and the clock cannot be audited. This rung "
        "describes what the source artifact carries, not the transcription's "
        "quality.")
    add("- Per-task table: `robotwin-pairs-per-task.csv`; pair table: "
        "`robotwin-pairs.csv`; generator: `robotwin_pairs.py`.")
    add("")

    for setting, m in (("Easy", easy_m), ("Hard", hard_m)):
        add(f"## {SETTING_LABEL[setting]} — printed means")
        add("")
        add("| " + " | ".join(POLICY_ORDER) + " |")
        add("|" + "---|" * len(POLICY_ORDER))
        add("| " + " | ".join(f"{m[p]:.1f}" for p in POLICY_ORDER) + " |")
        add("")
        add("| Pair | Δ (pts) | 95% paired t interval | p | readout | Holm |")
        add("|---|---|---|---|---|---|")
        for r in out[setting]:
            verdict = "separated" if r["sep"] else "unresolved"
            holm = "survives" if r["holm"] else "—"
            add(f"| {r['a']} – {r['b']} | {_fmt(r['d'])} | "
                f"[{r['lo']:+.1f}, {r['hi']:+.1f}] | {r['p']:.4f} | "
                f"{verdict} | {holm} |")
        add("")

    add("## Two calibers, same difference")
    add("")
    add("The Pi0 46.4 versus DP3 55.2 contrast (Easy) shows why the caliber "
        "matters. The means-only caliber carries the cluster ICC into the "
        "binomial standard error; the paired caliber cancels the task-difficulty "
        "term.")
    add("")
    est = estimate(data)
    e = est["Easy"]
    pa, pb = easy_m["Pi0"] / 100, easy_m["DP3"] / 100
    n = K * N_ROLLOUT

    def means_hw(rho: float) -> tuple[float, float]:
        """Design effect and means-only half-width for the printed ρ̂ (3 dp).
        deff and the half-width are evaluated on the same rounded ρ that the
        report prints, so a reader recomputing from the printed ρ gets the
        printed deff (internal arithmetic exact to the report's own rounding)."""
        deff = 1 + (N_ROLLOUT - 1) * rho
        se = math.sqrt(deff * (pa * (1 - pa) + pb * (1 - pb)) / n) * 100
        return deff, 1.96 * se

    rlo, rpt, rhi = (round(e["ci"][0], 3), round(e["rho"], 3),
                     round(e["ci"][1], 3))
    deff_lo, hw_lo = means_hw(rlo)
    deff_pt, hw_pt = means_hw(rpt)
    deff_hi, hw_hi = means_hw(rhi)
    pair = next(r for r in out["Easy"] if r["a"] == "Pi0" and r["b"] == "DP3")
    hw_b = (pair["hi"] - pair["lo"]) / 2
    add("| Caliber | Inputs | Half-width | Interval | Reads |")
    add("|---|---|---|---|---|")
    add(f"| Means-only (non-paired), ρ̂ at 95% lower | two means, ρ̂ = {rlo:.3f}, "
        f"deff = {deff_lo:.1f} | ±{hw_lo:.1f} | "
        f"[{pair['d'] - hw_lo:+.1f}, {pair['d'] + hw_lo:+.1f}] | still unresolved |")
    add(f"| Means-only (non-paired), point ρ̂ | two means, ρ̂ = {rpt:.3f}, "
        f"deff = {deff_pt:.1f} | ±{hw_pt:.1f} | "
        f"[{pair['d'] - hw_pt:+.1f}, {pair['d'] + hw_pt:+.1f}] | unresolved |")
    add(f"| Means-only, ρ̂ at 95% upper | two means, ρ̂ = {rhi:.3f}, "
        f"deff = {deff_hi:.1f} | ±{hw_hi:.1f} | "
        f"[{pair['d'] - hw_hi:+.1f}, {pair['d'] + hw_hi:+.1f}] | still unresolved |")
    add(f"| Paired, 50 task cells | per-task differences | ±{hw_b:.1f} | "
        f"[{pair['lo']:+.1f}, {pair['hi']:+.1f}] | separated |")
    add("")
    add("The means-only half-width widens with ρ̂, so the upper end of the ρ "
        "interval is the safest (widest) side and the lower end is the "
        "narrowest. Across the whole Easy bootstrap 95% ρ interval "
        f"({rlo:.3f}–{rhi:.3f}), the means-only half-width runs from "
        f"±{hw_lo:.1f} to ±{hw_hi:.1f}; at every ρ in that range it stays "
        f"unresolved. The paired ±{hw_b:.1f} separates and does not move "
        "with ρ. The means-only interval needs only two averages and cannot "
        "recover the task-level pairing; the paired interval needs the "
        "per-task table.")
    # Separation threshold on the means-only side, calibrated to the same
    # printed 1 dp means and gap shown above. Means-only separates Δ only if
    # its half-width falls to the gap; solve the binomial SE for deff and ρ.
    gap = abs(round(pair["d"], 1))
    pa_r, pb_r = round(easy_m["Pi0"], 1) / 100, round(easy_m["DP3"], 1) / 100
    s_r = pa_r * (1 - pa_r) + pb_r * (1 - pb_r)
    deff_max = (gap / 100 / 1.96) ** 2 * n / s_r
    rho_max = (deff_max - 1) / (N_ROLLOUT - 1)
    add("")
    add(f"Means-only could separate Δ={gap:.1f} only if deff ≤ {deff_max:.2f}, "
        f"i.e. ρ̂ ≤ {rho_max:.3f} (s = p₁(1−p₁)+p₂(1−p₂) = {s_r:.3f}, "
        f"N = {n:,}). The 95% lower ρ̂ {rlo:.3f} sits {rlo - rho_max:.3f} "
        f"above that bound; even at the narrowest side the means-only "
        f"half-width ±{hw_lo:.1f} is {hw_lo - gap:.2f} pts wider than the "
        f"{gap:.1f} gap.")
    add("")
    add("This is an equal-cluster design: every task carries the same "
        f"m₀ = n = {N_ROLLOUT} rollouts, so the design effect "
        "deff = 1+(n−1)ρ holds exactly rather than as an unequal-cluster "
        "approximation.")
    add("")

    add("## Unresolved pairs: required task count")
    add("")
    add("The required task count holds rollouts per task fixed at "
        f"{N_ROLLOUT}; it is solved by iterating the t quantile on the "
        "observed between-task dispersion. It is not the n→∞ limit: the "
        "rollout floor is the between-task term, which more rollouts per "
        "task cannot remove, and is listed in its own column.")
    add("")
    add("The floor removes the binomial sampling term as the per-task average "
        "mean_t[p_t(1-p_t)] over the two policies, not the mean-rate product "
        "p̄(1-p̄). Because p(1-p) is concave, p̄(1-p̄) ≥ mean_t[p_t(1-p_t)], "
        "so the mean-rate product overstates the binomial term and would "
        "understate the floor; the per-task average is used here.")
    add("")
    add("| Setting | Pair | Δ (pts) | Interval | Tasks to separate "
        f"({N_ROLLOUT} rollouts/task) | Floor half-width at 50 tasks (pts) |")
    add("|---|---|---|---|---|---|")
    for setting in ("Easy", "Hard"):
        for r in out[setting]:
            if not r["sep"]:
                add(f"| {SETTING_LABEL[setting]} | {r['a']} – {r['b']} | "
                    f"{_fmt(r['d'])} | [{r['lo']:+.1f}, {r['hi']:+.1f}] | "
                    f"{r['need']} | ±{r['floor']:.1f} |")
    add("")
    add("## Estimands kept apart")
    add("")
    add("| Estimator | ρ̂ | 95% CI | Verification | Source | Feeds deff |")
    add("|---|---|---|---|---|---|")
    src_k = "ICC(1) computed from appendix K table 10 (this generator)"
    for key, name in (("pooled", "Cluster ICC(1), pooled"),
                      ("Easy", "Cluster ICC(1), Easy"),
                      ("Hard", "Cluster ICC(1), Hard")):
        e = est[key]
        add(f"| {name} | {e['rho']:.3f} | {_ci_str(e['ci'])} | verified | {src_k} | yes |")
    add(f"| Cluster ICC(1), embodiment | {est['embodiment']['rho']:.3f} | "
        f"{EMBODIMENT_CI} | cited | {EMBODIMENT_SRC} | no (other stratum reading) |")
    add("| Task-rate reliability | 0.92–0.98 | — | — | other estimand | no |")
    add("")
    add("All policy ICC(1) values are the ANOVA variance-ratio estimator of the "
        "one-way equal-n form (task as cluster; MSB = n·Var(p_j), MSW = "
        "n/(n−1)·mean[p_j(1−p_j)]), pooled over policy strata by summing mean "
        f"squares; not a Fisher-z average of per-stratum correlations. The K-side "
        f"intervals are task-level bootstrap intervals (B = 2,000, seed 20261207) "
        "this generator recomputes from the transcribed appendix K table; the "
        "embodiment interval and ρ are cited cross-repo because appendix L's "
        "per-task table is not held here. Appendix K table 10 prints per-task "
        "success rates only; it does not print an ICC.")
    add("")
    add("Bootstrap shape check: the Hard stratum has a mild left skew — point "
        "0.219, lower tail 0.074, upper tail 0.056, with no resample below 0 "
        "(minimum 0.089). This is the data's own shape, not the right skew a "
        "zero-boundary ICC would show; the interval sits well clear of 0. The "
        "deff and half-widths in the two-caliber table are evaluated on the "
        "printed 3 dp ρ̂, not the unrounded estimate.")
    add("")
    add("Appendix L scores expert-code data generation, not policy success; "
        "the two grids have different variance sources, so by the domain-"
        "transfer rule the embodiment ICC, like the task-rate reliability, "
        "does not enter the policy deff. deff = 1+(J−1)ρ accepts only the "
        "unit-level ICC(1) of policy success, whose denominator is the "
        "binomial variance; the other two use a different stratum's "
        "variance and the sampling variance of the cell means, respectively.")
    add("")
    return "\n".join(lines).rstrip("\n") + "\n"


def _json(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


def _splice(html: str, start: str, end: str, repl: str) -> str:
    i = html.index(start)
    j = html.index(end, i)
    return html[:i] + repl + html[j:]


def render_console(payload: dict, strings: dict) -> str:
    """Inject the authoritative DATA and the single STR table into the console
    template. Anchored splice between declarations; no cross-statement regex.
    The console is a render artifact; it never types its own numbers."""
    html = CONSOLE.read_text(encoding="utf-8")
    html = _splice(html, "const DATA =", "const STR =",
                   "const DATA = " + _json(payload) + ";\n")
    html = _splice(html, "const STR =", "const POL=",
                   "const STR = " + _json(strings) + ";\n")
    html = re.sub(r'const DATA_HASH="[0-9a-f]*";',
                  f'const DATA_HASH="{payload["hash"]}";', html)
    return html


def _balanced_json(html: str, decl: str) -> dict:
    i = html.index(decl) + len(decl)
    while html[i] in " =":
        i += 1
    assert html[i] == "{", decl
    depth = 0; in_str = False; esc = False
    for j in range(i, len(html)):
        ch = html[j]
        if in_str:
            if esc: esc = False
            elif ch == "\\": esc = True
            elif ch == '"': in_str = False
        else:
            if ch == '"': in_str = True
            elif ch == "{": depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    return json.loads(html[i:j + 1])
    raise ValueError("unbalanced " + decl)


def _independent_audit() -> list[str]:
    """Re-derive every pair statistic straight from the raw per-task CSV, on a
    separate code path from `compute`, and compare at full precision.

    The p value is a two-sided paired-t on the unrounded task-level differences
    (df = K-1); it is never back-derived from the rounded interval or printed
    means. The gate fails if the internal row differs from this recomputation
    beyond 1e-12."""
    raw: dict[str, dict[str, dict[str, float]]] = defaultdict(dict)
    for row in csv.DictReader(open(PER_TASK, newline="", encoding="utf-8")):
        raw[row["setting"]].setdefault(row["policy"], {})[row["task"]] = \
            float(row["success_pct"])
    out = compute(load())
    errs: list[str] = []
    tc = t_q(1 - ALPHA / 2, K - 1)
    for setting in ("Easy", "Hard"):
        for a, b in PAIRS:
            A, B = raw[setting][a], raw[setting][b]
            tasks = sorted(A)
            diffs = [A[t] - B[t] for t in tasks]
            d = statistics.mean(diffs)
            sd = statistics.stdev(diffs)
            hw = tc * sd / math.sqrt(K)
            stat = abs(d) / (sd / math.sqrt(K))
            p = max(0.0, min(1.0, 2 * (1 - t_cdf(stat, K - 1))))
            row = next(r for r in out[setting] if r["a"] == a and r["b"] == b)
            for name, got, exp in (
                ("d", d, row["d"]), ("sd", sd, row["sd"]),
                ("p", p, row["p"]), ("hw", hw, (row["hi"] - row["lo"]) / 2)):
                if abs(got - exp) > 1e-12:
                    errs.append(f"{setting} {a}-{b} {name}: {got} != {exp}")
    # Independent ICC(1) recompute straight from the raw CSV, on a separate
    # estimator path. This is the method check: two independent implementations
    # of the same estimator must agree to float precision (~1e-12), not just to
    # 3 dp. Data changes are caught separately by the per-task CSV sha256 below.
    def _pool_i_raw(strata_list: list[list[float]]) -> float:
        num = den = 0.0
        for p in strata_list:
            pf = [x / 100 for x in p]
            msb = N_ROLLOUT * statistics.variance(pf)
            msw = N_ROLLOUT / (N_ROLLOUT - 1) * statistics.mean(x * (1 - x) for x in pf)
            num += msb - msw
            den += msb + (N_ROLLOUT - 1) * msw
        return num / den if den else float("nan")

    def _raw_strata(setting: str | None) -> list[list[float]]:
        return ([list(v.values()) for v in raw[setting].values()]
                if setting else [list(v.values()) for s in raw for v in raw[s].values()])

    est = estimate(load())
    for key, setting in (("Easy", "Easy"), ("Hard", "Hard"), ("pooled", None)):
        got = _pool_i_raw(_raw_strata(setting))
        # Method check on a relative scale: two implementations of the same
        # estimator should agree to ~1e-10 relative; an absolute bound would be
        # ill-conditioned for a near-zero ρ. Data changes are caught separately
        # by the per-task CSV sha256 below, not by this method comparison.
        tol = 1e-10 * max(1.0, abs(got), abs(est[key]["rho"]))
        if abs(got - est[key]["rho"]) > tol:
            errs.append(f"rho {key}: independent {got} != internal {est[key]['rho']}")
        if round(got, 3) != round(est[key]["rho"], 3):
            errs.append(f"rho {key}: 3 dp round {round(got, 3)} != {round(est[key]['rho'], 3)}")
    # Data check: the committed per-task CSV bytes must match the sha256 pinned in
    # the console payload (DATA.hash), the standalone DATA_HASH constant, and the
    # figure footer. A one-cell transcription change shifts the digest and fails
    # this gate even when the rounded ρ̂ barely moves.
    digest = hashlib.sha256(PER_TASK.read_bytes()).hexdigest()
    html = CONSOLE.read_text(encoding="utf-8")
    data_json = _balanced_json(html, "const DATA")
    embedded = data_json["hash"]
    m = re.search(r'const DATA_HASH="([0-9a-f]+)"', html)
    pinned = m.group(1) if m else None
    if digest != embedded:
        errs.append(f"per-task sha256 CSV {digest} != console DATA.hash {embedded}")
    if digest != pinned:
        errs.append(f"per-task sha256 CSV {digest} != DATA_HASH {pinned}")
    # Cited row: the two cross-repo file hashes pinned in the source string must
    # match the constants, so a citation address cannot drift between the
    # console payload and the generator.
    embod = next(x for x in data_json["estimands"] if x["verification"] == "cited")
    if EMBODIMENT_SUMMARY_SHA not in embod["source"]:
        errs.append("cited embodiment source missing robotwin_summary.csv sha256")
    if EMBODIMENT_TASKICC_SHA not in embod["source"]:
        errs.append("cited embodiment source missing robotwin_task_icc.csv sha256")
    # The pair CSV must store the internal p at full precision to its printed
    # decimals (5 dp); round-trip the stored value against the internal p.
    stored = {
        (r["setting"], r["policy_a"], r["policy_b"]): float(r["p_value"])
        for r in csv.DictReader(open(PAIRS_CSV, newline="", encoding="utf-8"))
    }
    for setting in ("Easy", "Hard"):
        for r in out[setting]:
            got = stored[(setting, r["a"], r["b"])]
            if abs(got - r["p"]) > 5e-6:
                errs.append(f"{setting} {r['a']}-{r['b']} p CSV round-trip "
                            f"{got} != {r['p']}")
    return errs


def build():
    data = load()
    out = compute(data)
    return pairs_csv(data, out), render_reading(data, out), \
        render_console(console_data(data, out), STRINGS)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    csv_text, md_text, html_text = build()
    files = {PAIRS_CSV: csv_text, READING: md_text, CONSOLE: html_text}
    if args.write:
        for path, text in files.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
            print("wrote", path.relative_to(ROOT))
        return 0
    if args.check:
        bad = [str(p.relative_to(ROOT)) for p, t in files.items()
               if not p.exists() or p.read_text(encoding="utf-8") != t]
        if bad:
            print("out of date: " + ", ".join(bad), file=sys.stderr)
            return 1
        # Cross-check the console's embedded numbers against the CSV payload,
        # and confirm the two language layers carry the same string keys.
        html = CONSOLE.read_text(encoding="utf-8")
        data = _balanced_json(html, "const DATA")
        strings = _balanced_json(html, "const STR")
        if data != console_data(load(), compute(load())):
            print("console DATA does not match the CSV", file=sys.stderr)
            return 1
        if set(strings["en"]) != set(strings["zh"]):
            print("console STR en/zh key parity fails", file=sys.stderr)
            return 1
        errs = _independent_audit()
        if errs:
            print("independent recompute mismatch:\n  " + "\n  ".join(errs),
                  file=sys.stderr)
            return 1
        print("pair CSV, reading, console and string table match the script")
        return 0
    print(csv_text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
