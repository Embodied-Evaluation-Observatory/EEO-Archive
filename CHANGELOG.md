# Changelog

Schema identifiers are the `schema_version` written into `public/<release>/quality_flags.json`.

## 2026-12-29 — errata: RoboTwin 2.0 separation exhibit transcription claims

- `findings/robottwin-2.0/` renamed to `findings/robotwin-2.0/`; the internal files already used the single-t spelling.
- Dropped the "lossless / 无损" transcription claim on every surface: console EN/ZH, reading provenance, README, and the standalone figures (EN/ZH SVG + PNG). At 1% resolution and n=100 a cell's rollout count cannot be recovered exactly from the printed means.
- DP3 Hard discrepancy closed against the primary source: appendix K table 10 (arXiv:2506.18088v2) sums DP3 Hard to 248 (printed-percentage sum, mean 4.96; average row 5.0), matching the transcribed table cell by cell; all five policies × both settings 0 mismatches. The unsupported second local copy recorded 249 (mean 4.98), one above the source, discarded from this exhibit; back-solving the console bin (mean_t p(1-p)) locates the single differing cell: Place Bread Skillet, DP3 Hard (randomized), 0 in the source, 1 in the copy. The earlier "249 in the source" wording and the "cell could not be located" caveat are withdrawn; the 249-bearing copy is not part of this commit.
- A- · aggregate-exact is kept as the source rung condition (per-task counts present; no per-rollout records or timestamps), stated in its own sentence apart from transcription fidelity. The ±1 sensitivity is retained as the effect bound of that confirmed erroneous copy: the four DP3-Hard pairs' Δ each shift 0.02; the tightest ACT–DP3 upper endpoint stays below zero in both readings; all four remain separated, the Holm family still yields 14 survivors, and the 17/3/14 split and every readout are unchanged.
- Fixed three dangling citations in the reading (`readings/data/...`, `tools/robotwin_pairs.py`) to sibling filenames; cleaned stale paths from the generator docstring.
- Standalone figure: separated / unresolved / Holm counts are now read from `robotwin-pairs.csv` instead of typed literals; ρ=0.370 is marked a declared input from appendix K; the figure renders an English and a Chinese SVG (with 2× PNGs).
- Per-task and pair CSV bytes are unchanged; figures regenerated from the same tables.

## 2026-12-06 — errata: estimand label + 0/0 stratum (schema 3)

- `cells.csv`: adds `icc_estimand` (trial unit, cluster unit, target) and `cell_constant`.
- A stratum whose outcome is constant across all its cells is no longer published as ρ = 0.
  Its cells remain published with `stratum_rho`, `deff_cell` and `n_eff_cell` blank, and the
  stratum is omitted from `release_summary.csv`. Rationale: MSB = MSW = 0 makes the ratio 0/0,
  and 0 reads as "no clustering, full information".
- `tools/export_public.py`: `icc_labeled()` alongside `icc()` (which keeps its signature and
  its `0.0` return for existing callers); `parse_rho()` for consumers reading blank cells;
  `SCHEMA_VERSION = EEO-PUBLIC-CELLS-3` written to `quality_flags.json`.
- `tools/verify_public.py`: rejects a release that publishes a ρ for an all-constant stratum,
  or a derived deff/n_eff behind a blank ρ; tolerates and reports pre-schema-3 releases.
- `tools/layers_report.py`: renders undefined ρ as `undefined (0/0)` instead of crashing.
- `tests/test_icc_estimand.py` (12 cases) + `tests/run_tests.sh`; fixture goldens regenerated.
  The fixture gate had drifted red on `release/2026-11-30` since the DatacenterBench layer
  commit; it is green again with this change.
- `errata/2026-12-06-icc-estimand/`: statement, reproducible scripts, outputs, release notes.

The frozen `public/2026-11-30` snapshot is not rewritten. Numbers in it that are affected:
`six-easy-tasks-v1` ρ = 0.0 → undefined; its summary row removed. All other ρ values are
bit-identical to a re-export. The merged completion family (ρ 0.563, n_eff 1.71) is unchanged.

## 2026-11-30 — release freeze

- Freeze of the 2026-11-30 public snapshot; adds the coding-agent, DatacenterBench and floor
  layers. (Predates this changelog; recorded here for continuity.)
