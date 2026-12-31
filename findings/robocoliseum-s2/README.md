# findings/robocoliseum-s2 — RoboColiseum Season II separation readout (worked example)

A reusable worked example for a third-party leaderboard separation readout. The same
pattern — public aggregates in, pair-level overlap / paired-difference intervals and an
episode-budget inversion out — can be copied to audit another benchmark.

- Audit note (published record): [`../../audits/2026-12-31-robocoliseum-s2-2611.27042.md`](../../audits/2026-12-31-robocoliseum-s2-2611.27042.md)
- Readout bundle: this directory. Reading id `eeo-dsr/findings/robocoliseum-s2/0.1.0-rc2`,
  `signable: false`, bounded research readout (NEES/ICR not estimable). Supersedes
  `eeo-dsr/findings/robocoliseum-s2/0.1.0-rc1`; the 2026-12-30 note is preserved unchanged.
- Retrieved: 2026-12-30 (Auriga repository re-verified 2026-12-31). Level: L1 (aggregate
  internal consistency only; L2/L3 unreachable without per-task or per-rollout records).

## Layout

| Path | Contents |
|---|---|
| `fixtures.py` | Single source: public aggregate scores, formulas and every recomputed number. `analyze.py`, `dashboard_gen.py`, `build_readings.py` and the gate all import it; nothing is hand-transcribed. |
| `analyze.py` | Recomputes Overall means, track-cluster intervals, marginal-overlap screen and paired-difference intervals. |
| `dashboard_gen.py` | Generates the rc2 exhibit page at the versioned path `dashboard-robocoliseum-s2-0.1.0-rc2.html`; `--write` writes that HTML, `--check` verifies embedded `DATA` matches the recomputation and en/zh key parity. The rc1 exhibit `dashboard-robocoliseum-s2.html` is a frozen release snapshot (sha256 recorded in `finding.json` `versions[]`) and is never overwritten by regeneration. |
| `readings/robocoliseum-s2/` | DSR readout: `reading.json` metadata, `itr_robocoliseum_s2.csv` budget rows, `adjacent-table.md`, `ITR-READOUT.md`, `build_readings.py`. |
| `ers/robocoliseum-s2/` | Synthesized ERS Rung C skeleton `report.json`, the 1.0.1 machine verdict `validator-1.0.1.json`, and `ERS-STATUS.md`. |
| `check_all.py` | Consistency gate: CSV ↔ fixtures, note table ↔ fixtures, rc2 dashboard `DATA` ↔ fixtures, governance markers, per-entry category/source label resolution to non-empty en/zh strings, a rendered-markup scan for `undefined`/`NaN`/blank cells, and per-version dashboard sha256 pairing (rc1 frozen snapshot + rc2 release snapshot) against `finding.json` `versions[]`. |

## Reproduce

```
python3 readings/robocoliseum-s2/build_readings.py
python3 dashboard_gen.py --write
python3 check_all.py
```

## Boundary

- Continuous progress + completion score (Eq.7 P=100 / Q=25), **not** a binary success
  rate. The episode budget is a worst-case two-group binary p=0.5 inversion; order-of-magnitude
  budget only, not a precise power calculation.
- Agent and VLA are ranked in separate leaderboards; no cross-category causal comparison.
  (The Season II "policy"/WAM board is the VLA board, not a third category.)
- Adjacency is computed within each source queue (Paper A Table III/IV; Paper B Table 2)
  and within one category, not over a mixed merged ordering; the two queues are different
  batches/conditions. Cohort-B VLA rows have undisclosed denominators and carry no budget;
  cohort-A VLA rows use the disclosed Paper A design N=255, m≈5.1.
- The descriptive merged universe dedupes the four cross-batch overlaps (Fable, Astra,
  Opus, π0.5) by id; 23 source rows → 19 unique systems (14 Agent, 5 VLA). Merged-universe
  pairs are descriptive only and carry no cross-queue adjacency claim; overlap systems
  carry their cohort-A values.
- The 58.4 reference entry has no track scores and no published denominator; its Neff,
  interval and budget cannot be computed from public data.
- This readout does not rule on any ranking error and does not replace the organizers'
  uncertainty report. If per-task or per-rollout records, ICC and a repeated-evaluation design
  are disclosed, the readout is recomputed and re-issued under a new version token.
