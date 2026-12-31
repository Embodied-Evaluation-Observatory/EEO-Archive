#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Build the RoboColiseum Season II DSR reading bundle (rc2) from `fixtures.py`.

Single-source discipline: every Neff and episode count here is recomputed,
never transcribed. Outputs:
  - itr_robocoliseum_s2.csv : ITR-inversion budget rows (adjacent pairs within
    each source queue and category, plus the Agent-design reference pair), each
    with the matched-track paired-difference 95% interval when both sides have
    track scores
  - reading.json            : machine-readable readout metadata (version token,
    signability, basis, re-issuance trigger, non-computable readings)
  - adjacent-table.md       : markdown table fragment for the audit note

rc2 scope: the full Paper B Table 2 transcript is archived; adjacency is
computed within each source queue (cohort A = paperA Table III/IV; cohort B =
paperB Table 2), not over a mixed merged ordering. rc2 supersedes rc1.

Signability (see GOVERNANCE-ADDENDUM §4): an ITR point reading is issuable
per-reading only with the interval method's measured coverage, simulation
count, size-table source, interval method, axis and varying-cluster
distribution attached. None of these exist here (no per-rollout record,
continuous outcome, ICC unknown, track-level axis only), so every row is
`signable: false` — a bounded research reading, not an issued record.
"""
import csv
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
import fixtures  # noqa: E402

HERE = os.path.dirname(__file__)
READING_ID = "eeo-dsr/findings/robocoliseum-s2/0.1.0-rc2"
SUPERSEDES = "eeo-dsr/findings/robocoliseum-s2/0.1.0-rc1"
RETRIEVED = fixtures.RETRIEVED
M = 24.0  # Agent design clusters-per-task assumption, 50 tasks / 1,200 episodes

BASIS = ("worst-case two-group binary p=0.5 inversion; real outcome is a "
         "continuous progress+completion score, so order-of-magnitude budget "
         "only, not a precise power calculation")

NON_SIGNABLE_REASON = (
    "not issuable per-reading: no interval-method measured coverage, no "
    "simulation count, outcome is continuous rather than the binary p=0.5 "
    "basis, ICC not disclosed, and the axis is the four-track cluster mean")

COHORT_LABELS = {"A": "Paper A Table III/IV", "B": "Paper B Table 2"}
AGENT_M = fixtures.AGENT_M
VLA_M = fixtures.VLA_M


def deff(rho, m):
    return fixtures.deff(rho, m)


def _blank():
    return None


def row_for(pair_type, cohort, a, b, gap_raw, category="Agent", note="",
            pair_lo=None, pair_hi=None, pair_sep=None,
            resolution_limited=False, budget_low=None, has_budget=True,
            m=AGENT_M):
    dp = None if gap_raw is None else gap_raw / 100
    if not has_budget or resolution_limited:
        neff_star = None
        n0 = n05 = n10 = None
        d0 = d05 = d10 = None
    else:
        neff_star = round(2 * fixtures.Z * fixtures.Z * 0.25 / dp ** 2, 1) if dp > 0 else None
        n0 = fixtures.req_per_group(gap_raw, 0.0, m)
        n05 = fixtures.req_per_group(gap_raw, 0.05, m)
        n10 = fixtures.req_per_group(gap_raw, 0.10, m)
        d0 = round(deff(0.0, m), 3)
        d05 = round(deff(0.05, m), 3)
        d10 = round(deff(0.10, m), 3)
    return {
        "pair_type": pair_type,
        "cohort": cohort,
        "category": category,
        "design_m": m,
        "system_high": a,
        "system_low": b,
        "gap_pts": None if gap_raw is None else fixtures.half_up(gap_raw),
        "gap_pts_unrounded": None if gap_raw is None else round(gap_raw, 6),
        "neff_star": neff_star,
        "deff_icc0": d0,
        "deff_icc005": d05,
        "deff_icc010": d10,
        "required_episodes_per_system_icc0": n0,
        "required_episodes_per_system_icc005": n05,
        "required_episodes_per_system_icc010": n10,
        "resolution_limited": resolution_limited,
        "budget_low_n0": (budget_low or {}).get("n0"),
        "budget_low_n05": (budget_low or {}).get("n05"),
        "budget_low_n10": (budget_low or {}).get("n10"),
        "paired_ci_low": pair_lo,
        "paired_ci_high": pair_hi,
        "paired_separable": pair_sep,
        "basis": BASIS,
        "signable": False,
        "signable_reason": NON_SIGNABLE_REASON,
        "note": note,
    }


def main():
    rows = []
    for r in fixtures.adjacent_rows():
        note = ""
        if r["resolution_limited"]:
            note = ("Both printed Overall scores are 1dp; envelope locked to "
                    "the printed-total layer, |δ| < 0.20. The budget diverges as "
                    "δ→0; only the δ=0.20 lower bound is printed, not a "
                    "precise estimate.")
        elif not r["has_budget"]:
            note = ("cohort-B VLA row; per-rollout denominator undisclosed, so "
                    "no episode budget is computed.")
        elif r["category"] == "VLA":
            note = ("VLA design disclosed in Paper A: N=255, 50 tasks, m≈5.1.")
        rows.append(row_for(
            "adjacent", r["cohort"], r["a"], r["b"], r["gap_raw"],
            category=r["category"], note=note, pair_lo=r["pair_lo"],
            pair_hi=r["pair_hi"], pair_sep=r["pair_sep"],
            resolution_limited=r["resolution_limited"],
            budget_low=r["budget_low"], has_budget=r["has_budget"],
            m=r["design_m"]))

    # Reference pair 58.4 vs 54.08: both sides are Agent systems, so the gap is
    # projected onto the Agent m=24 design only. The 58.4 entry's per-rollout
    # denominator is not public; it has no track scores, so no paired interval.
    ref = fixtures.REFERENCE
    n0 = fixtures.req_per_group(ref["gap"], 0.0, AGENT_M)
    n05 = fixtures.req_per_group(ref["gap"], 0.05, AGENT_M)
    n10 = fixtures.req_per_group(ref["gap"], 0.10, AGENT_M)
    rows.append({
        "pair_type": "reference",
        "cohort": "—",
        "category": "Agent",
        "design_m": AGENT_M,
        "system_high": ref["a"]["name"],
        "system_low": ref["b"]["name"],
        "gap_pts": ref["gap"],
        "gap_pts_unrounded": ref["gap"],
        "neff_star": round(2 * fixtures.Z * fixtures.Z * 0.25 / (ref["gap"] / 100) ** 2, 1),
        "deff_icc0": round(fixtures.deff(0.0, AGENT_M), 3),
        "deff_icc005": round(fixtures.deff(0.05, AGENT_M), 3),
        "deff_icc010": round(fixtures.deff(0.10, AGENT_M), 3),
        "required_episodes_per_system_icc0": n0,
        "required_episodes_per_system_icc005": n05,
        "required_episodes_per_system_icc010": n10,
        "resolution_limited": False,
        "budget_low_n0": None, "budget_low_n05": None, "budget_low_n10": None,
        "paired_ci_low": None,
        "paired_ci_high": None,
        "paired_separable": None,
        "basis": BASIS,
        "signable": False,
        "signable_reason": NON_SIGNABLE_REASON + "; reference entry denominator undisclosed",
        "note": "cross-condition system point difference, not a controlled model contrast",
    })

    fieldnames = list(rows[0].keys())
    csv_path = os.path.join(HERE, "itr_robocoliseum_s2.csv")
    with open(csv_path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fieldnames, lineterminator="\n")
        w.writeheader()
        w.writerows(rows)

    adjacent = [r for r in rows if r["pair_type"] == "adjacent"]
    frag = ["| 队列 | 较高分 | 较低分 | 差 | Neff*/组 | N@ICC0 | N@ICC.05 | N@ICC.10 | 配对差值 95% 区间 |",
            "|---|---|---|---:|---:|---:|---:|---:|---|"]
    for r in adjacent:
        ci = f"[{r['paired_ci_low']:.2f}, {r['paired_ci_high']:.2f}]"
        tag = COHORT_LABELS[r["cohort"]] + " · " + r["category"]
        if r["required_episodes_per_system_icc0"] is None and not r["resolution_limited"]:
            frag.append(
                f"| {tag} | {r['system_high']} | {r['system_low']} | "
                f"{r['gap_pts']:.2f} | — | — | — | — | {ci} |")
        elif r["resolution_limited"]:
            frag.append(
                f"| {tag} | {r['system_high']} | {r['system_low']} | "
                f"— | — | "
                f"≥{r['budget_low_n0']:,}* | ≥{r['budget_low_n05']:,}* | "
                f"≥{r['budget_low_n10']:,}* | {ci} |")
        else:
            frag.append(
                f"| {tag} | {r['system_high']} | {r['system_low']} | "
                f"{r['gap_pts']:.2f} | {r['neff_star']:,.1f} | "
                f"{r['required_episodes_per_system_icc0']:,} | "
                f"{r['required_episodes_per_system_icc005']:,} | "
                f"{r['required_episodes_per_system_icc010']:,} | {ci} |")
    frag.append("")
    frag.append("* 该对两报告 Overall 均为 1dp，真 δ∈(0, 0.20)；预算随 δ→0 发散，"
                "≥ 值为 δ=0.20 下的下界，不报精确点估值。")
    with open(os.path.join(HERE, "adjacent-table.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(frag) + "\n")

    payload = fixtures.compute()
    metadata = {
        "reading_id": READING_ID,
        "schema": "eeo-dsr/readings/0.1",
        "retrieved": RETRIEVED,
        "board": "RoboColiseum Season II",
        "status": "research_readout",
        "nees_record": "not_issued",
        "nominal_95_claim": "not_permitted",
        "signable": False,
        "readings": {
            "ITR": {
                "state": "bounded",
                "outcome_basis": "continuous progress+completion score; budget inverted on the binary p=0.5 worst case",
                "axis": "four-track cluster mean (not a task/episode axis)",
                "icc": "not disclosed; envelope 0.00 / 0.05 / 0.10",
                "interval_method": "not published",
                "measured_coverage": None,
                "simulation": None,
                "size_table": "public aggregate only; no per-rollout table",
                "rows": len(adjacent),
                "separation_criteria": {
                    "marginal_overlap_screen": "descriptive only; two track-cluster marginal intervals overlap or not. Not a significance test.",
                    "paired_difference_test": "matched-track d_i, t(df=3) 95% interval; separable when interval excludes 0. This is the criterion a separation claim rests on.",
                    "pairs_total": payload["hero"]["pairs_total"],
                    "marginal_non_overlap": payload["hero"]["marginal_non_overlap"],
                    "paired_separable": payload["hero"]["paired_sep"],
                    "vla_pairs_total": payload["hero"]["vla_pairs_total"],
                    "vla_marginal_non_overlap": payload["hero"]["vla_marginal_non_overlap"],
                    "vla_paired_separable": payload["hero"]["vla_paired_sep"],
                    "universe": "23 source rows; 4 cross-batch duplicates (3 Agent + π0.5) counted once; 19 unique systems (14 Agent, 5 VLA).",
                },
                "cohorts": payload["cohorts"],
            },
            "NEES": {
                "state": "not_estimable",
                "reason": "D2/D5a detectors not implemented and episode/cluster variance unavailable in public aggregates",
            },
            "ICR": {
                "state": "not_estimable",
                "reason": "feature-dispersion reading not built; no feature-level records disclosed",
            },
        },
        "row_universe": "19 unique systems (14 Agent, 5 VLA) across the two reported queues; 23 source rows with 4 cross-batch duplicates (3 Agent + π0.5) counted once in the descriptive merged universe; reference batch scores via press report",
        "cohort_note": "RoboColiseum has two leaderboard categories, Agent and VLA (the Season II 'policy'/WAM board is the VLA board, not a third category). Adjacency and pairs are computed within each source queue and category: cohort A = paperA Table III/IV (8 Agent, 3 VLA), cohort B = paperB Table 2 (9 Agent, 3 VLA). Pairs and adjacency are never formed across Agent/VLA or across the two queues. The two papers are different batches/conditions and are not read as one controlled cohort ranking. Cohort-B VLA rows have undisclosed denominators and carry no budget; cohort-A VLA rows use the disclosed Paper A design N=255, m≈5.1. The 58.4 reference entry has no track scores and no published denominator.",
        "sources": [
            fixtures.SOURCES["paperA"],
            fixtures.SOURCES["paperB"],
            fixtures.SOURCES["auriga"],
            fixtures.SOURCES["leaderboard"],
            "OpenAI Voyager reference batch, press relay 2026-12-21/22",
        ],
        "reissue_trigger": "Per-task or per-rollout records (task id, seed/layout, outcome, scoring rule), ICC, and a repeated-evaluation design are disclosed; this reading is then recomputed and re-issued under a new version token, not withdrawn and rewritten as a new note.",
        "supersedes": SUPERSEDES,
        "caveats": [
            "Agent and VLA are ranked in separate leaderboards; no cross-category causal comparison.",
            "The cohort-B VLA rows (Xiaomi R1/R0, π0.5) have undisclosed denominators; no episode budget is computed for them.",
            "The descriptive merged universe dedupes the four cross-batch overlaps (Fable, Astra, Opus, π0.5) by id; overlap systems carry their cohort-A values, and the cohort-B duplicate row is retained for the B-internal analysis. Merged-universe pairs are descriptive only and carry no cross-queue adjacency claim.",
            "The 58.4 reference entry has no track scores and no published denominator; its Neff, interval and budget cannot be computed from public data.",
            "Required episodes are per system; a paired comparison totals twice that.",
            "The Agent m=24 (1,200/50) capacity is the organizer-run episode count for the paperB submission; other Agent denominators are undisclosed, so the Agent budgets are an illustrative order-of-magnitude on that capacity.",
            "The cohort-A VLA budget uses the Paper A disclosed design N=255, 50 tasks, m≈5.1; the cohort-B VLA design is undisclosed.",
            "Auriga's per-task episode count is undisclosed; its adjacent budget inherits the m=24 assumption.",
            "Endpoints are computed from the warehouse 4dp board values; the Paper B 1dp/2dp values are a cross-check only.",
        ],
    }
    with open(os.path.join(HERE, "reading.json"), "w", encoding="utf-8") as fh:
        json.dump(metadata, fh, ensure_ascii=False, indent=2)
        fh.write("\n")

    print(f"wrote {csv_path}")
    print(f"adjacent rows: {len(adjacent)}; reference rows: {len(rows) - len(adjacent)}")


if __name__ == "__main__":
    main()
