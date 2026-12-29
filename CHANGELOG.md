# Changelog

Schema identifiers are the `schema_version` written into `public/<release>/quality_flags.json`.

## 2026-12-29 — backfill: analysis package version DOI pinned beside the cited embodiment row

- The cited embodiment ICC(1) row (ρ̂ 0.458, [0.37, 0.52]) now carries the persistent Zenodo deposit of `EEO-PhAIL-analysis` beside the commit and the two cross-repo file hashes: version DOI `10.5281/zenodo.25756728` (concept `10.5281/zenodo.25756727`), anchored to commit `b3922fc4be5d0ce25385a3bb3ee05f796aaf6988`.
- The DOI covers commit `b3922fc` only (the arXiv v1 citation commit); commits after it are not in that deposit. The two pinned file hashes are unchanged: `results/robotwin_summary.csv` `58d15563…8a3678`, `results/robotwin_task_icc.csv` `c7f8b4df…49b4786`.
- The generator's cited source string now includes the version/concept DOI; `--check` still binds both hashes to the console payload and the en/zh string parity holds. No readout number changes: Easy ρ̂ 0.370, deff 37.6, ±12.0, 17/3/14 unchanged.

## 2026-12-29 — errata: RoboTwin 2.0 exhibit ρ/deff rounding, interval span and cited hashes

- Rounding self-consistency: the two-caliber deff and half-widths are evaluated on the printed 3 dp ρ̂ (not the unrounded estimate), so a reader recomputing deff = 1+(n−1)ρ from the printed ρ gets the printed deff. The Easy upper row now prints deff 44.6 at ρ̂ 0.440 (the prior 44.5 came from the unrounded 0.4397 and did not match the printed ρ); point deff 37.6 and ±12.0 are unchanged.
- Interval span, not only the safe side: the 95% lower ρ̂ 0.290 half-width ±10.6 is added beside the point ±12.0 and upper ±13.0. The means-only caliber stays unresolved across the whole Easy 95% ρ interval (±10.6 to ±13.0); the paired ±4.2 separates and does not move with ρ. The upper end is the widest/trivial side; the lower end is the narrowest, and the full span is now stated.
- Means-only separation threshold: to separate Δ=8.8 at N=5,000 (s=0.496), the means-only caliber would need deff ≤ 20.32, i.e. ρ̂ ≤ 0.195; the 95% lower ρ̂ 0.290 sits 0.095 above that bound, and even at the narrowest side the ±10.6 half-width is 1.84 pts wider than the gap. This calibrates the unresolved verdict on the ρ scale rather than only stating it qualitatively.
- Method-check tolerance: the independent ICC(1) comparison is on a relative 1e-10 scale instead of an absolute 1e-12 bound, which was ill-conditioned for a near-zero ρ. Data changes remain caught by the per-task CSV sha256, not by this method check.
- Cited row checkable: the two cross-repo embodiment files are pinned by commit and sha256 — `results/robotwin_summary.csv` (rho_l, rho_l_lo, rho_l_hi) and `results/robotwin_task_icc.csv` pooled L row. `--check` asserts both hashes land in the console payload's cited source string.
- Hard bootstrap shape recorded: mild left skew (point 0.219, lower tail 0.074, upper tail 0.056), no resample below 0 (minimum 0.089); the data's own shape, not the zero-boundary right skew.
- The bullets in the entry below (absolute 1e-12 method tolerance, upper-end-only half-width, cited address traceable but not hashed) are superseded by this entry. Committed readout numbers otherwise unchanged: Easy ρ̂ 0.370, deff 37.6, ±12.0; 17/3/14.

## 2026-12-29 — errata: RoboTwin 2.0 exhibit readout gate, local CIs and verification levels

- Data check: `--check` binds the per-task CSV bytes by sha256 against the console `DATA.hash`, the standalone `DATA_HASH` constant and the figure footer. A one-cell transcription change fails the gate even when the rounded ρ̂ barely moves. The independent ICC(1) recompute stays as the method check, tightened to ~1e-12 on the unrounded values (two implementations of the same estimator), not 3 dp.
- Local bootstrap: the Easy/Hard/pooled 95% intervals are now recomputed in this generator (task-level bootstrap, B=2,000, seed 20261207, 50 tasks resampled jointly across strategy strata), matching the analysis repo's `robotwin_icc.py` scheme: Easy [0.29, 0.44], Hard [0.14, 0.27], pooled [0.26, 0.40]. The means-only half-width at the Easy ρ̂ upper 0.440 is ±13.0 (vs ±12.0 at the point ρ̂); the contrast stays unresolved and the paired ±4.2 does not move with ρ.
- Verification level: the estimand ledger gains a Verification column. The three K rows are verified (recomputable locally from the transcribed table); the embodiment row is cited (cross-repo; the appendix L table is not held here).
- Estimand naming: every policy ICC(1) is named as the ANOVA variance-ratio estimator, one-way equal-n, task as cluster, pooled by summing mean squares over policy×setting strata; explicitly not a Fisher-z average of per-stratum correlations. The embodiment ρ̂=0.458 and [0.37, 0.52] are pinned to `results/robotwin_summary.csv` (rho_l, rho_l_lo, rho_l_hi) in EEO-PhAIL-analysis@b3922fc, cross-check `results/robotwin_task_icc.csv` pooled L row.
- The bullets in the entry below (3 dp tolerance, blank Easy/Hard CIs, K CIs cited only) are superseded by this entry. Committed readout numbers are unchanged: Easy ρ̂ 0.370, deff 37.6, ±12.0; 17/3/14.

## 2026-12-29 — errata: RoboTwin 2.0 exhibit ρ attribution and interval labels

- Corrected the ICC(1) attribution on every surface: appendix K table 10 prints per-task success rates only; the Easy/Hard/pooled ρ̂ are variance-ratio ICC(1) values this generator recomputes from that rate table, not values printed by K. The earlier "declared input from appendix K" wording is withdrawn.
- K-side ρ̂ are computed in `robotwin_pairs.py` (and the Easy ρ̂ in `robotwin_figure.py`) from the transcribed CSV; `--check` now independently recomputes the Easy/Hard/pooled ICC(1) on a separate estimator path and rejects any typed constant that drifts from the table (3 dp tolerance). The embodiment ρ̂=0.458 still has no local appendix L table and remains a cited cross-repo readout from EEO-PhAIL-analysis@b3922fc.
- Estimand ledger gains a 95% CI column: pooled K [0.26, 0.40] and embodiment [0.37, 0.52] are task-level bootstrap intervals (B=2,000) cited from the analysis repo; no separate Easy/Hard CI is published there, so those cells stay blank.
- Means-only deff and the ±12.0 half-width are marked computed at the point ρ̂; substituting the upper end of the ρ interval widens the interval. The half-width is a point-estimate design effect, not a bound on the true deff.
- Committed readout numbers are unchanged: Easy ρ̂ 0.370, deff 37.6, means-only ±12.0; the 17/3/14 split and every other readout match the prior snapshot.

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
