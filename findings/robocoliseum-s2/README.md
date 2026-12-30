# findings/robocoliseum-s2 — RoboColiseum Season II separation readout (worked example)

A reusable worked example for a third-party leaderboard separation readout. The same
pattern — public aggregates in, pair-level overlap / paired-difference intervals and an
episode-budget inversion out — can be copied to audit another benchmark.

- Audit note (published record): [`../../audits/2026-12-30-robocoliseum-s2-2611.27042.md`](../../audits/2026-12-30-robocoliseum-s2-2611.27042.md)
- Readout bundle: this directory. Reading id `eeo-dsr/findings/robocoliseum-s2/0.1.0-rc1`,
  `signable: false`, bounded research readout (NEES/ICR not estimable).
- Retrieved: 2026-12-30. Level: L1 (aggregate internal consistency only; L2/L3 unreachable
  without per-task or per-rollout records).

## Layout

| Path | Contents |
|---|---|
| `fixtures.py` | Single source: public aggregate scores, formulas and every recomputed number. `analyze.py`, `dashboard_gen.py`, `build_readings.py` and the gate all import it; nothing is hand-transcribed. |
| `analyze.py` | Recomputes Overall means, track-cluster intervals, marginal-overlap screen and paired-difference intervals. |
| `dashboard_gen.py` | Generates the archived exhibit page; `--write` writes the HTML, `--check` verifies embedded `DATA` matches the recomputation and en/zh key parity. |
| `readings/robocoliseum-s2/` | DSR readout: `reading.json` metadata, `itr_robocoliseum_s2.csv` budget rows, `adjacent-table.md`, `ITR-READOUT.md`, `build_readings.py`. |
| `ers/robocoliseum-s2/` | Synthesized ERS Rung C skeleton `report.json`, the 1.0.1 machine verdict `validator-1.0.1.json`, and `ERS-STATUS.md`. |
| `check_all.py` | Consistency gate: CSV ↔ fixtures, note table ↔ fixtures, dashboard `DATA` ↔ fixtures, governance markers. |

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
- Agent and VLA are ranked separately; no cross-category causal comparison.
- The 58.4 reference entry has no track scores and no published denominator; its Neff,
  interval and budget cannot be computed from public data.
- This readout does not rule on any ranking error and does not replace the organizers'
  uncertainty report. If per-task or per-rollout records, ICC and a repeated-evaluation design
  are disclosed, the readout is recomputed and re-issued under a new version token.
