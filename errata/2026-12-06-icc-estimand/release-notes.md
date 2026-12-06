# Release notes — errata 2026-12-06 (`EEO-PUBLIC-CELLS-3`)

Suggested tag: `errata-2026-12-06-icc-estimand`. Body below is the exact text to paste.

---

**Estimand clarification and a 0/0 fix in the published design-effect columns.**

The `stratum_rho` / `deff_cell` / `n_eff_cell` fields in this archive are computed with
`(model, task, scene)` cells as clusters. They therefore describe the sampling variability of
a **model-level average over tasks**, not the precision of an individual cell: the between-cell
term contains model competence and task difficulty, which is precisely the quantity a leaderboard
is meant to measure. Read as a per-cell precision statement, "20 attempts ≈ 1.7 effective
samples" does not hold — and on this archive the per-cell design effect is not identified at all,
because binary attempts carry no session or scene-seed identifier and the per-cell Pearson
statistic is saturated (X² = n for every outcome vector, so X²/df = n/(n−m) by identity).

Two changes ship with this release:

- **Every row now carries `icc_estimand`**, naming trial unit, cluster unit and target.
- **A constant-outcome stratum is no longer reported as ρ = 0.** With MSB = MSW = 0 the ratio is
  0/0; publishing 0 read as "no clustering, full information", the opposite of what a
  fully-determined stratum means. Such a stratum now publishes blank ρ with `cell_constant = True`
  and is omitted from the pooled summary.

What changes in the frozen 2026-11-30 snapshot: `six-easy-tasks-v1` goes from ρ = 0.0, deff = 1,
n_eff = 20 to *undefined*, and its summary row is dropped. What does not change: every other
stratum's ρ, the merged completion family (ρ 0.563, n_eff 1.71), the merged attempt family
(ρ 0.695), and every raw attempt.

The 1.7 figure itself is arithmetically correct for its own estimand; what was wrong was the
sentence around it. Correct phrasing:

> For estimating the population-average success rate across (model, task, scene) cells, a
> 20-attempt cell contributes ≈1.7 independent observations (between-cell ρ = 0.56). Precision
> about that population mean is bought by sampling more cells, not more attempts per cell.

Reproduce: `python3 errata/2026-12-06-icc-estimand/scripts/dispersion_identity.py` and
`.../pooled_rho_from_heterogeneity.py`, outputs in `.../out/`. Full statement:
`errata/2026-12-06-icc-estimand/ERRATA.md`. Schema: `EEO-PUBLIC-CELLS-3`.

Raw data unchanged; derived statistics corrected in reading and, for one stratum, in value.
