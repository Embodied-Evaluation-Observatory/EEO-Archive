#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Single-source consistency gate for the RoboColiseum S2 audit artifacts (rc2).

Asserts that every number shown in the note, the readings bundle and the
dashboard traces back to `fixtures.py`; nothing is hand-transcribed.

  1. readings CSV adjacent rows match the fixtures recomputation (incl. paired CI);
  2. the note's per-queue adjacent tables carry those same episode counts and the
     reference-pair budgets (resolution-limited rows carry the δ=0.2 lower bound);
  3. the embedded dashboard DATA matches fixtures and the en/zh STR keys align;
  4. reading.json carries no misused pre-check marker and its counts match.

Run: python3 check_all.py
"""
import csv
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import fixtures  # noqa: E402
import dashboard_gen  # noqa: E402

NOTE = os.path.join(HERE, "..", "..", "audits", "2026-12-31-robocoliseum-s2-2611.27042.md")
CSV = os.path.join(HERE, "readings", "robocoliseum-s2", "itr_robocoliseum_s2.csv")
RC2_HTML = os.path.join(HERE, "dashboard-robocoliseum-s2-0.1.0-rc2.html")
RC1_HTML = os.path.join(HERE, "dashboard-robocoliseum-s2.html")
READING = os.path.join(HERE, "readings", "robocoliseum-s2", "reading.json")
FINDING = os.path.join(HERE, "finding.json")

failures = []


def check(cond, msg):
    if not cond:
        failures.append(msg)


def _num(x):
    return None if x in (None, "") else float(x)


# 1. readings CSV vs fixtures
with open(CSV, encoding="utf-8") as fh:
    rows = list(csv.DictReader(fh))
adj = [r for r in rows if r["pair_type"] == "adjacent"]
fix = fixtures.adjacent_rows()
check(len(adj) == len(fix), f"adjacent row count {len(adj)} != {len(fix)}")
for r, f in zip(adj, fix):
    check(r["cohort"] == f["cohort"], f"cohort mismatch {r['system_high']}")
    check(r["category"] == f["category"], f"category mismatch {r['system_high']}")
    check(r["system_high"] == f["a"] and r["system_low"] == f["b"], f"pair mismatch {r['system_high']}")
    if f["gap"] is None:
        check(r["gap_pts"] == "", f"gap must be blank on resolution row {f['a']}")
    else:
        check(abs(float(r["gap_pts"]) - f["gap"]) < 1e-9, f"gap mismatch {f['a']}")
    if f["resolution_limited"]:
        check(r["neff_star"] == "", f"neff must be blank on resolution row {f['a']}")
        for col in ("required_episodes_per_system_icc0", "required_episodes_per_system_icc005",
                    "required_episodes_per_system_icc010"):
            check(r[col] == "", f"budget must be blank on resolution row {f['a']}")
        check(int(r["budget_low_n0"]) == f["budget_low"]["n0"], f"low n0 mismatch {f['a']}")
        check(int(r["budget_low_n05"]) == f["budget_low"]["n05"], f"low n05 mismatch {f['a']}")
        check(int(r["budget_low_n10"]) == f["budget_low"]["n10"], f"low n10 mismatch {f['a']}")
    elif not f["has_budget"]:
        for col in ("neff_star", "required_episodes_per_system_icc0",
                    "required_episodes_per_system_icc005", "required_episodes_per_system_icc010"):
            check(r[col] == "", f"{col} must be blank on undisclosed-denominator row {f['a']}")
    else:
        check(abs(float(r["neff_star"]) - f["neff"]) < 1e-6, f"neff mismatch {f['a']}")
        check(int(r["required_episodes_per_system_icc0"]) == f["n0"], f"n0 mismatch {f['a']}")
        check(int(r["required_episodes_per_system_icc005"]) == f["n05"], f"n05 mismatch {f['a']}")
        check(int(r["required_episodes_per_system_icc010"]) == f["n10"], f"n10 mismatch {f['a']}")
    check(abs(float(r["paired_ci_low"]) - f["pair_lo"]) < 1e-9, f"CI low mismatch {f['a']}")
    check(abs(float(r["paired_ci_high"]) - f["pair_hi"]) < 1e-9, f"CI high mismatch {f['a']}")
    check(r["paired_separable"] == ("True" if f["pair_sep"] else "False"), f"pair_sep mismatch {f['a']}")

# 2. note carries the same episode counts and reference budgets
note = open(NOTE, encoding="utf-8").read()
for f in fix:
    if f["resolution_limited"]:
        bl = f["budget_low"]
        for col in ("n0", "n05", "n10"):
            check(f"{bl[col]:,}" in note, f"note missing resolution lower bound {f['a']} {col}={bl[col]}")
    elif f["has_budget"]:
        for col in ("n0", "n05", "n10"):
            check(f"{f[col]:,}" in note, f"note missing {f['a']} {col}={f[col]}")
for row in fixtures.budget432():
    check(f"{row['agent']:,}" in note, f"note missing reference agent {row['agent']}")

# 3. rc2 dashboard embedded DATA matches recomputation; STR parity.
#    rc1 dashboard is a frozen static artifact: its bytes must equal the sha
#    recorded in the versioned finding metadata, so it can never be silently
#    overwritten by an rc2 regeneration.
payload = fixtures.compute()
finding = json.load(open(FINDING, encoding="utf-8"))
rc1_meta = next((v for v in finding.get("versions", [])
                 if v["reading_id"].endswith("rc1")), None)

check(os.path.exists(RC2_HTML), "rc2 dashboard missing")
embedded = dashboard_gen._balanced_json(open(RC2_HTML, encoding="utf-8").read(), "const DATA =")
strings = dashboard_gen._balanced_json(open(RC2_HTML, encoding="utf-8").read(), "const STR =")
check(embedded == payload, "rc2 dashboard DATA does not match fixtures recomputation")
check(set(strings["en"]) == set(strings["zh"]), "STR en/zh key parity fails")

# 3b. every rendered category/source label must resolve to a non-empty en/zh STR
#     key. Previously only DATA<->fixtures and en/zh parity were checked, so a
#     source key absent from the label table rendered as `undefined` in the page.
for e in payload["entries"]:
    for lang in ("en", "zh"):
        check(bool(strings[lang].get("cat_" + e["cat"])),
              f"missing {lang} category label cat_{e['cat']}")
        check(bool(strings[lang].get("src_" + e["source"])),
              f"missing {lang} source label src_{e['source']} ({e['id']})")

# 3c. the finished exhibit must not carry unresolved labels, numeric sentinels
#     or blank label/value cells in its shipped markup.
html_text = open(RC2_HTML, encoding="utf-8").read()
check(not re.search(r">undefined<", html_text), "rc2 exhibit renders an unresolved 'undefined' label")
check(not re.search(r">NaN<", html_text), "rc2 exhibit renders a NaN sentinel")
check(not re.search(r"<td[^>]*>\s*</td>", html_text), "rc2 exhibit has an empty label/value cell")

check(os.path.exists(RC1_HTML), "frozen rc1 dashboard missing")
if rc1_meta:
    rc1_bytes = open(RC1_HTML, "rb").read()
    rc1_sha = hashlib.sha256(rc1_bytes).hexdigest()
    check(rc1_sha == rc1_meta.get("dashboard_sha256"),
          "rc1 dashboard bytes drifted from frozen release snapshot")
    repo_root = os.path.join(HERE, "..", "..")
    rc1_pointer = os.path.normpath(os.path.join(repo_root, rc1_meta["dashboard"]))
    check(rc1_pointer == os.path.normpath(RC1_HTML), "rc1 dashboard pointer mismatch")
# rc1 and rc2 exhibit must be distinct files
check(os.path.normpath(RC1_HTML) != os.path.normpath(RC2_HTML),
      "rc1 and rc2 dashboard paths must be distinct")

# rc2 exhibit is paired with its version metadata: bytes hash must equal the
# recorded release snapshot, and the pointer must resolve to this file.
rc2_meta = next((v for v in finding.get("versions", [])
                 if v["reading_id"].endswith("rc2")), None)
if rc2_meta:
    rc2_bytes = open(RC2_HTML, "rb").read()
    rc2_sha = hashlib.sha256(rc2_bytes).hexdigest()
    check(rc2_sha == rc2_meta.get("dashboard_sha256"),
          "rc2 dashboard bytes drifted from the versioned release snapshot")
    repo_root = os.path.join(HERE, "..", "..")
    rc2_pointer = os.path.normpath(os.path.join(repo_root, rc2_meta["dashboard"]))
    check(rc2_pointer == os.path.normpath(RC2_HTML), "rc2 dashboard pointer mismatch")

# 4. reading.json governance markers
reading = json.load(open(READING, encoding="utf-8"))
check("pre_check_not_a_record" not in reading, "reading.json still carries misused pre_check marker")
check(reading["status"] == "research_readout", "reading status not research_readout")
check(reading["signable"] is False, "reading signable must be false")
check(reading["supersedes"] == "eeo-dsr/findings/robocoliseum-s2/0.1.0-rc1", "reading supersedes rc1 pointer missing")
sep = reading["readings"]["ITR"]["separation_criteria"]
check(sep["pairs_total"] == payload["hero"]["pairs_total"], "pairs_total mismatch")
check(sep["marginal_non_overlap"] == payload["hero"]["marginal_non_overlap"], "marginal count mismatch")
check(sep["paired_separable"] == payload["hero"]["paired_sep"], "paired count mismatch")
check(sep["vla_pairs_total"] == payload["hero"]["vla_pairs_total"], "vla pairs_total mismatch")
check(sep["vla_marginal_non_overlap"] == payload["hero"]["vla_marginal_non_overlap"], "vla marginal count mismatch")
check(sep["vla_paired_separable"] == payload["hero"]["vla_paired_sep"], "vla paired count mismatch")
coh = reading["readings"]["ITR"]["cohorts"]
check(coh["A"] == payload["cohorts"]["A"], "cohort A summary mismatch")
check(coh["B"] == payload["cohorts"]["B"], "cohort B summary mismatch")

if failures:
    print("FAIL")
    for f in failures:
        print(" -", f)
    sys.exit(1)
print("OK: readings CSV, note table, dashboard DATA and reading.json all trace to fixtures.py")
