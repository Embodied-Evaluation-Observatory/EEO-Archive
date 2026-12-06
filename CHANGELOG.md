# Changelog

Schema identifiers are the `schema_version` written into `public/<release>/quality_flags.json`.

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
