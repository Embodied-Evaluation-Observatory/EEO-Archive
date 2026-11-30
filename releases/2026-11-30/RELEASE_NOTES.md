# EEO Archive, release 2026-11-30 — November coverage

This release freezes the 2026-11-30 public-run snapshot and adds three coverage
layers that were previously outside the exported tables.

## Snapshot

| Field | Value |
|---|---|
| Records | 4,911 |
| Models | 30 |
| Benchmarks | 7 |
| Record range | 2026-09-04 to 2026-11-25 |
| Cohort | 2026-09-29 |
| Frozen bytes | 5,993,940 |

Compared with `2026-11-19` (4,239 records, 25 models, 5 benchmarks), the release
adds 672 attempts, 5 models and 2 benchmark families.

## Coverage layers

- `RoboDojo-RC coding-agent task success`: 18 cells, 360 attempts, 20 per cell,
  rho 0.3843. Kept as its own `coding` family; not merged into `completion_family`.
- `DatacenterBench task success`: 90 cells, 270 attempts, 3 per cell, rho 0.4258.
  Kept as its own `datacenter` family; not merged into `completion_family`.
- `Six-easy task success (floor sample)`: 12 cells, 72 attempts, all constant zero.
  Kept as `floor`; no family merge, no rank use.

`completion_family` now reads rho 0.5628, CI [0.4212, 0.6776], 115 cells / 2,611
attempts. `attempt_family` is 0.6949, CI [0.5344, 0.8071]. `safety_family` is
0.6845, CI [0.2274, 0.8945].

## Data health

- 260 of 406 cells are zero-variance.
- 383 of 406 cells hold fewer than 30 attempts.
- The 3-per-cell DatacenterBench board has 0 of 36 separable pairs at 95%;
  its rank intervals all span 1–9.

The first two flags are published in `quality_flags.json` and
`zero_variance_cells.csv`; they are not removed from the headline estimate.

## Gate

`tools/preflight.py` passes manifest, public tables, recompute, certificates and
protocol binding. The deposit-file check blocks until the Zenodo draft is
downloaded back and compared. **Do not publish this release until that check
passes and `preflight.json` records six PASS items.**

## Scope note

This is a formal archive release because November changed the frozen input by
+672 attempts, +5 models and +2 benchmark families. The 2026-11-30 site page
remains a separate readout; it is not this release.
