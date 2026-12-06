# Errata 2026-12-06 — the ICC's estimand, and the 0/0 stratum

Status: proposed in a pull request, not merged. Applies to `tools/export_public.py`,
`tools/verify_public.py`, `tools/layers_report.py`, and the `cells.csv` schema.

## 1 What was wrong

Two defects, one of them in the reading rather than the arithmetic.

1. **The published `stratum_rho` was reported without an estimand label.** Its clusters are
   `(model, task, scene)` cells, so the between-cluster term contains model competence and
   task difficulty. That quantity answers "how much would a model-level average over tasks
   move if the task sample were redrawn", which is the number a leaderboard needs. It does
   not answer "how precise is this cell's success rate", which is what readers took from it,
   and from which "20 attempts ≈ 1.7 effective samples" was derived.
2. **A constant-outcome stratum was published as ρ = 0.** With MSB = MSW = 0 the ratio is
   0/0. `return 0.0 if den <= 0` turned that into "no clustering, full information", the
   opposite of what a stratum where every attempt has the same outcome means. This is a real
   numeric error, not a labelling one: `six-easy-tasks-v1` carries ρ = 0.0, deff = 1,
   n_eff = 20 in the frozen snapshot.

## 2 What is corrected

- Every export row now carries `icc_estimand`, stating trial unit, cluster unit and target.
- A 0/0 stratum is published **blank**, with `cell_constant` per row, and is excluded from
  the pooled summary. `icc()` itself keeps its old signature and return value so downstream
  callers do not break; the export layer uses `icc_labeled()`.
- `parse_rho()` is exported for consumers: blank reads as `None`, not as 0.0.
- `cells.csv` gains `icc_estimand` and `cell_constant`; `quality_flags.json` gains
  `schema_version: EEO-PUBLIC-CELLS-3`.
- `verify_public.py` now fails a release that publishes a number for an all-constant stratum,
  or a derived `deff`/`n_eff` behind a blank ρ.

## 3 What is *not* corrected, because it was never measured

The natural follow-up — "then compute the per-cell design effect with a within-cell
overdispersion test" — does not work on this archive, and the errata should say so rather
than publish a number.

For binary outcomes, a cell's Pearson statistic is

    X² = Σ_i (v_i − p̂)² / (p̂(1 − p̂)) = k     exactly, for every outcome vector,

because Σ v_i² = Σ v_i = k p̂. So X²/df = n/(n − m) identically, and no within-cell
dependence of any strength changes it. Reproduced in
`scripts/dispersion_identity.py` → `out/dispersion_identity.csv`:

| stratum | X² | attempts | X²/df | n/(n−m) |
|---|---|---|---|---|
| robodojo-rc-tier-1 | 920.000 | 920 | 1.0466 | 1.0466 |
| robodojo-rc-coding-agent | 220.000 | 220 | 1.0526 | 1.0526 |
| simple-tasks | 200.000 | 200 | 1.0309 | 1.0309 |
| datacenterbench | 78.000 | 78 | 1.5000 | 1.5000 |
| synthetic, one latent draw per cell at 85% adherence | 2310.000 | 2310 | 1.0476 | 1.0476 |

The last row is the point: a deliberately, strongly clustered synthetic dataset returns
exactly the same family of values. An earlier internal note read 1.03–1.50 as evidence that
per-cell repetition is mild. It was reading the degrees-of-freedom count. That number is
withdrawn here; it should not be quoted in either direction.

Since the release has no session or scene-seed identifier, within-cell dependence cannot be
separated from between-cell heterogeneity by any test available here. **The per-cell design
effect on this archive is unidentified, not ≈1.**

## 4 What the published rho does mean

Cell-level heterogeneity alone reproduces it, with every attempt inside a cell an
independent draw at that cell's rate (`scripts/pooled_rho_from_heterogeneity.py` →
`out/pooled_rho_from_heterogeneity.csv`, 108 cells × 22 attempts × 200 replicates):

| between-cell ρ | simulated ICC | 2.5–97.5% |
|---|---|---|
| 0.420 | 0.421 | 0.348–0.500 |
| 0.500 | 0.503 | 0.424–0.580 |
| 0.563 | 0.564 | 0.492–0.636 |

So the published 0.563 [0.421, 0.678] and n_eff 1.71 are numerically right and require no
within-cell correlation whatsoever. They are **unaffected by this errata**. What changes is
the sentence around them:

> For estimating the population-average success rate across (model, task, scene) cells, a
> 20-attempt cell contributes ≈1.7 independent observations (between-cell ρ = 0.56). Precision
> about that population mean is bought by sampling more cells, not more attempts per cell.

## 5 Impact on the frozen snapshot

Raw attempts: untouched. Derived columns: one stratum changes, and one summary row disappears.

| object | before | after |
|---|---|---|
| `cells.csv` rows | 406 | 406 (still published; derived columns blanked for the 0/0 stratum) |
| `six-easy-tasks-v1` cells | ρ = 0.0, deff = 1, n_eff = 20 | blank ρ, blank deff/n_eff, `cell_constant = True` |
| `release_summary.csv` | contains `Six-easy task success (floor sample)` at ρ = 0 | row omitted as degenerate |
| merged completion family | ρ 0.563, n_eff 1.71 | unchanged |
| merged attempt family | ρ 0.695 | unchanged |
| other strata ρ | — | bit-identical (verified by diffing a re-export of 2026-11-30 against the snapshot) |

Policy: the 2026-11-30 snapshot is frozen and is **not** rewritten. Consumers needing
corrected derived columns regenerate them with the patched exporter:

```bash
python3 tools/export_public.py --release 2026-11-30 --root <copy-of-releases> --J 20
```

`errata/2026-12-06-icc-estimand/out/six_easy_corrected.csv` states the replacement row.
The next release cut ships schema 3 directly.

## 6 Reproduction

```bash
python3 errata/2026-12-06-icc-estimand/scripts/dispersion_identity.py          # ~2 s
python3 errata/2026-12-06-icc-estimand/scripts/pooled_rho_from_heterogeneity.py  # ~20 s
python3 -m unittest tests.test_icc_estimand -v
bash tests/run_tests.sh
```

All three read only `public/2026-11-30/attempts.csv`; no network, no private data.

## 7 Tests added

`tests/test_icc_estimand.py` (12 cases):

- non-degenerate ρ is **bit-identical** to an independently written ANOVA reference
  (`assertEqual`, not a tolerance);
- the negative-ICC floor at 0 is preserved;
- a single cell, or a stratum with no within-cell df, is degenerate and does not raise;
- one constant cell among varying ones does not poison the stratum;
- the legacy `icc()` contract (`0.0` on den ≤ 0) is preserved for external callers;
- the published table never carries a number for an all-constant stratum;
- derived `deff`/`n_eff` are blank whenever ρ is blank;
- the pooled summary omits degenerate strata;
- `parse_rho` handles blanks;
- `schema_version` is declared.

`bash tests/run_tests.sh` runs the unit tests and then the byte-for-byte fixture gate.
Note that the fixture gate was already red on the release branch before this change: its
committed golden `cells.csv` predates the DatacenterBench layer commit. This PR regenerates
the golden output, so the gate is green again — recorded here rather than fixed silently.
