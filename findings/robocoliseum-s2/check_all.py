#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Single-source consistency gate for the RoboColiseum S2 audit artifacts.

Asserts that every number shown in the note, the readings bundle and the
dashboard traces back to `fixtures.py`; nothing is hand-transcribed.

  1. readings CSV adjacent rows match the fixtures recomputation (incl. paired CI);
  2. the note's 4.3 adjacent table carries those same episode counts and the
     reference-pair budgets;
  3. the embedded dashboard DATA matches fixtures and the en/zh STR keys align;
  4. reading.json carries no misused pre-check marker and its counts match.

Run: python3 check_all.py
"""
import csv
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import fixtures  # noqa: E402
import dashboard_gen  # noqa: E402

NOTE = os.path.join(HERE, "..", "..", "audits", "2026-12-30-robocoliseum-s2-2611.27042.md")
CSV = os.path.join(HERE, "readings", "robocoliseum-s2", "itr_robocoliseum_s2.csv")
HTML = os.path.join(HERE, "dashboard-robocoliseum-s2.html")
READING = os.path.join(HERE, "readings", "robocoliseum-s2", "reading.json")

failures = []


def check(cond, msg):
    if not cond:
        failures.append(msg)


# 1. readings CSV vs fixtures
with open(CSV, encoding="utf-8") as fh:
    rows = list(csv.DictReader(fh))
adj = [r for r in rows if r["pair_type"] == "adjacent"]
fix = fixtures.adjacent_rows()
check(len(adj) == len(fix), f"adjacent row count {len(adj)} != {len(fix)}")
for r, f in zip(adj, fix):
    check(r["system_high"] == f["a"] and r["system_low"] == f["b"], f"pair mismatch {r['system_high']}")
    check(abs(float(r["gap_pts"]) - f["gap"]) < 1e-9, f"gap mismatch {f['a']}")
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
    for col in ("n0", "n05", "n10"):
        check(f"{f[col]:,}" in note, f"note missing {f['a']} {col}={f[col]}")
for row in fixtures.budget432():
    check(f"{row['agent']:,}" in note, f"note missing reference agent {row['agent']}")
    check(f"{row['vla']:,}" in note, f"note missing reference vla {row['vla']}")

# 3. dashboard embedded DATA matches recomputation; STR parity
payload = fixtures.compute()
embedded = dashboard_gen._balanced_json(open(HTML, encoding="utf-8").read(), "const DATA =")
strings = dashboard_gen._balanced_json(open(HTML, encoding="utf-8").read(), "const STR =")
check(embedded == payload, "dashboard DATA does not match fixtures recomputation")
check(set(strings["en"]) == set(strings["zh"]), "STR en/zh key parity fails")

# 4. reading.json governance markers
reading = json.load(open(READING, encoding="utf-8"))
check("pre_check_not_a_record" not in reading, "reading.json still carries misused pre_check marker")
check(reading["status"] == "research_readout", "reading status not research_readout")
check(reading["signable"] is False, "reading signable must be false")
sep = reading["readings"]["ITR"]["separation_criteria"]
check(sep["pairs_total"] == payload["hero"]["pairs_total"], "pairs_total mismatch")
check(sep["marginal_non_overlap"] == payload["hero"]["marginal_sep"], "marginal count mismatch")
check(sep["paired_separable"] == payload["hero"]["paired_sep"], "paired count mismatch")

if failures:
    print("FAIL")
    for f in failures:
        print(" -", f)
    sys.exit(1)
print("OK: readings CSV, note table, dashboard DATA and reading.json all trace to fixtures.py")
