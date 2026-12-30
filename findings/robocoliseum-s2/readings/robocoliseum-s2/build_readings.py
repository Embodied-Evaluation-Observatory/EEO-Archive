#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Build the RoboColiseum Season II DSR reading bundle from `fixtures.py`.

Single-source discipline: every Neff and episode count here is recomputed,
never transcribed. Outputs:
  - itr_robocoliseum_s2.csv : ITR-inversion budget rows (adjacent Agent pairs
    + the reference pair on the two public designs), each with the matched-
    track paired-difference 95% interval when both sides have track scores
  - reading.json            : machine-readable readout metadata (version token,
    signability, basis, re-issuance trigger, non-computable readings)
  - adjacent-table.md       : markdown table fragment for the audit note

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
READING_ID = "eeo-dsr/findings/robocoliseum-s2/0.1.0-rc1"
RETRIEVED = fixtures.RETRIEVED
M = 24.0  # Agent design clusters-per-task assumption, 50 tasks / 1,200 episodes

BASIS = ("worst-case two-group binary p=0.5 inversion; real outcome is a "
         "continuous progress+completion score, so order-of-magnitude budget "
         "only, not a precise power calculation")

NON_SIGNABLE_REASON = (
    "not issuable per-reading: no interval-method measured coverage, no "
    "simulation count, outcome is continuous rather than the binary p=0.5 "
    "basis, ICC not disclosed, and the axis is the four-track cluster mean")


def deff(rho):
    return fixtures.deff(rho, M)


def row_for(pair_type, a, b, gap_raw, note="", pair_lo=None, pair_hi=None,
            pair_sep=None):
    dp = gap_raw / 100
    neff_star = round(2 * fixtures.Z * fixtures.Z * 0.25 / dp ** 2, 1)
    return {
        "pair_type": pair_type,
        "system_high": a,
        "system_low": b,
        "gap_pts": fixtures.half_up(gap_raw),
        "gap_pts_unrounded": round(gap_raw, 6),
        "neff_star": neff_star,
        "deff_icc0": round(deff(0.0), 3),
        "deff_icc005": round(deff(0.05), 3),
        "deff_icc010": round(deff(0.10), 3),
        "required_episodes_per_system_icc0": fixtures.req_per_group(gap_raw, 0.0, M),
        "required_episodes_per_system_icc005": fixtures.req_per_group(gap_raw, 0.05, M),
        "required_episodes_per_system_icc010": fixtures.req_per_group(gap_raw, 0.10, M),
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
        rows.append(row_for(
            "adjacent", r["a"], r["b"], r["gap_raw"],
            pair_lo=r["pair_lo"], pair_hi=r["pair_hi"], pair_sep=r["pair_sep"]))

    # Reference pair 58.4 vs 54.08: the 58.4 entry's per-rollout denominator is
    # not public; its budget is projected onto the two public designs only, and
    # it has no track scores, so no paired interval can be formed.
    ref = fixtures.REFERENCE
    for key, label in (("agent", "Agent design m=24"), ("vla", "VLA design m≈5.1")):
        m = dict((("agent", 24.0), ("vla", 255 / 50)))[key]
        n0 = fixtures.req_per_group(ref["gap"], 0.0, m)
        n05 = fixtures.req_per_group(ref["gap"], 0.05, m)
        n10 = fixtures.req_per_group(ref["gap"], 0.10, m)
        rows.append({
            "pair_type": "reference",
            "system_high": ref["a"]["name"],
            "system_low": ref["b"]["name"],
            "gap_pts": ref["gap"],
            "gap_pts_unrounded": ref["gap"],
            "neff_star": round(2 * fixtures.Z * fixtures.Z * 0.25 / (ref["gap"] / 100) ** 2, 1),
            "deff_icc0": round(fixtures.deff(0.0, m), 3),
            "deff_icc005": round(fixtures.deff(0.05, m), 3),
            "deff_icc010": round(fixtures.deff(0.10, m), 3),
            "required_episodes_per_system_icc0": n0,
            "required_episodes_per_system_icc005": n05,
            "required_episodes_per_system_icc010": n10,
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
    frag = ["| 较高分 | 较低分 | 差 | Neff*/组 | N@ICC0 | N@ICC.05 | N@ICC.10 | 配对差值 95% 区间 |",
            "|---|---|---:|---:|---:|---:|---:|---|"]
    for r in adjacent:
        ci = f"[{r['paired_ci_low']:.2f}, {r['paired_ci_high']:.2f}]"
        frag.append(
            f"| {r['system_high']} | {r['system_low']} | {r['gap_pts']:.2f} | "
            f"{r['neff_star']:,.1f} | {r['required_episodes_per_system_icc0']:,} | "
            f"{r['required_episodes_per_system_icc005']:,} | "
            f"{r['required_episodes_per_system_icc010']:,} | {ci} |")
    with open(os.path.join(HERE, "adjacent-table.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(frag) + "\n")

    payload = fixtures.compute()
    metadata = {
        "reading_id": READING_ID,
        "schema": "eeo-dsr/readings/0.1",
        "retrieved": RETRIEVED,
        "board": "RoboColiseum Season II (arXiv:2611.27042v2)",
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
                    "marginal_non_overlap": payload["hero"]["marginal_sep"],
                    "paired_separable": payload["hero"]["paired_sep"],
                },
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
        "row_universe": "14 public aggregate entries (11 Agent, 3 VLA), assembled from two snapshots; reference batch scores via press report",
        "cohort_note": "Eight Agent and three VLA entries are from paperA Table III/IV; three Agent entries (HexaShell, Xiaomi-R1, Xiaomi-R0) are from paperB Tab.2. They are different batches/conditions and must not be read as one controlled cohort ranking.",
        "sources": [
            fixtures.SOURCES["paperA"],
            fixtures.SOURCES["paperB"],
            fixtures.SOURCES["leaderboard"],
            "OpenAI Voyager reference batch, press relay 2026-12-21/22",
        ],
        "reissue_trigger": "Per-task or per-rollout records (task id, seed/layout, outcome, scoring rule), ICC, and a repeated-evaluation design are disclosed; this reading is then recomputed and re-issued under a new version token, not withdrawn and rewritten as a new note.",
        "supersedes": None,
        "caveats": [
            "Agent and VLA are ranked separately; no cross-category causal comparison.",
            "The 58.4 reference entry has no track scores and no published denominator; its Neff, interval and budget cannot be computed from public data.",
            "Required episodes are per system; a paired comparison totals twice that.",
            "The Agent m=24 (1,200/50) capacity is the paperB submission's own design; other Agent denominators are undisclosed, so the Agent budgets are an illustrative order-of-magnitude on that capacity.",
        ],
    }
    with open(os.path.join(HERE, "reading.json"), "w", encoding="utf-8") as fh:
        json.dump(metadata, fh, ensure_ascii=False, indent=2)
        fh.write("\n")

    print(f"wrote {csv_path}")
    print(f"adjacent rows: {len(adjacent)}; reference rows: {len(rows) - len(adjacent)}")


if __name__ == "__main__":
    main()
