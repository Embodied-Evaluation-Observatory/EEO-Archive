# RoboTwin 2.0: which policy pairs separate at the published budget

Five policies, 50 tasks, 100 rollouts per task, two settings. Every pair is read from the transcribed per-task table; a paired task-level t interval (df = 49) is printed for each. The full grid is C(5,2) = 20 pairs: **17 separated, 3 unresolved** at the published budget; **14 survive a single Holm family over all 20 pairs**. The full table is 5×2×50×100 = 50,000 rollouts; the 5,000 figure is one policy×setting layer (50 tasks × 100 rollouts). The median half-width over all 20 transcribed pairs is ±4.4 pts.

## Provenance

- Source: RoboTwin 2.0 appendix K table 10, arXiv:2506.18088v2, retrieved 2026-12-26. Appendix K is policy x setting; appendix L is embodiment x pipeline.
- Transcription fidelity: per-task means match the printed values to 0.04 points; this is a best match against rounded means, not an exact count — at 1% resolution and n=100 a cell's rollout count cannot be recovered exactly. The DP3 Hard layer totals 248 in this transcribed table (sum of the printed percentages, mean 4.96; the paper's average row prints 5.0), matching appendix K table 10 cell by cell; all five policies × both settings check 0 mismatches. A second local transcription copy recorded 249 (mean 4.98), one above the source; it is unsupported by the primary source and discarded from this exhibit. Back-solving the console bin (mean_t p(1-p)) narrows the discrepancy to one cell: the copy records 1 where the primary table records 0 — Place Bread Skillet, DP3 Hard (randomized). ±1 sensitivity, the effect bound of that confirmed erroneous copy: the four DP3-Hard pairs' Δ each shift 0.02; the tightest ACT–DP3 upper endpoint stays below zero in both readings; all four remain separated, the Holm family still yields 14 survivors, and the 17/3/14 split and every readout are unchanged.
- Level: A- · aggregate-exact, rung condition on the source. Per-task counts are present; per-rollout records and timestamps are not, so the cluster ICC is estimable and the clock cannot be audited. This rung describes what the source artifact carries, not the transcription's quality.
- Per-task table: `robotwin-pairs-per-task.csv`; pair table: `robotwin-pairs.csv`; generator: `robotwin_pairs.py`.

## Easy (clean) — printed means

| DP3 | Pi0 | RDT | ACT | DP |
|---|---|---|---|---|
| 55.2 | 46.4 | 34.5 | 29.7 | 28.0 |

| Pair | Δ (pts) | 95% paired t interval | p | readout | Holm |
|---|---|---|---|---|---|
| RDT – Pi0 | -11.9 | [-16.5, -7.3] | 0.0000 | separated | survives |
| RDT – ACT | +4.8 | [+0.5, +9.0] | 0.0296 | separated | — |
| RDT – DP | +6.5 | [+1.5, +11.4] | 0.0111 | separated | — |
| RDT – DP3 | -20.7 | [-24.9, -16.6] | 0.0000 | separated | survives |
| Pi0 – ACT | +16.7 | [+11.9, +21.5] | 0.0000 | separated | survives |
| Pi0 – DP | +18.4 | [+13.0, +23.8] | 0.0000 | separated | survives |
| Pi0 – DP3 | -8.8 | [-13.0, -4.6] | 0.0001 | separated | survives |
| ACT – DP | +1.7 | [-4.1, +7.5] | 0.5595 | unresolved | — |
| ACT – DP3 | -25.5 | [-31.3, -19.7] | 0.0000 | separated | survives |
| DP – DP3 | -27.2 | [-32.6, -21.8] | 0.0000 | separated | survives |

## Hard (randomized) — printed means

| DP3 | Pi0 | RDT | ACT | DP |
|---|---|---|---|---|
| 5.0 | 16.3 | 13.7 | 1.7 | 0.6 |

| Pair | Δ (pts) | 95% paired t interval | p | readout | Holm |
|---|---|---|---|---|---|
| RDT – Pi0 | -2.6 | [-6.0, +0.7] | 0.1212 | unresolved | — |
| RDT – ACT | +12.0 | [+8.3, +15.7] | 0.0000 | separated | survives |
| RDT – DP | +13.1 | [+8.8, +17.4] | 0.0000 | separated | survives |
| RDT – DP3 | +8.8 | [+4.6, +12.9] | 0.0001 | separated | survives |
| Pi0 – ACT | +14.6 | [+10.0, +19.2] | 0.0000 | separated | survives |
| Pi0 – DP | +15.7 | [+10.5, +20.9] | 0.0000 | separated | survives |
| Pi0 – DP3 | +11.4 | [+6.3, +16.5] | 0.0000 | separated | survives |
| ACT – DP | +1.1 | [-0.4, +2.6] | 0.1475 | unresolved | — |
| ACT – DP3 | -3.2 | [-6.1, -0.3] | 0.0316 | separated | — |
| DP – DP3 | -4.3 | [-6.8, -1.8] | 0.0010 | separated | survives |

## Two calibers, same difference

The Pi0 46.4 versus DP3 55.2 contrast (Easy) shows why the caliber matters. The means-only caliber carries the cluster ICC into the binomial standard error; the paired caliber cancels the task-difficulty term.

| Caliber | Inputs | Half-width | Interval | Reads |
|---|---|---|---|---|
| Means-only (non-paired), ρ̂ at 95% lower | two means, ρ̂ = 0.290, deff = 29.7 | ±10.6 | [-19.5, +1.8] | still unresolved |
| Means-only (non-paired), point ρ̂ | two means, ρ̂ = 0.370, deff = 37.6 | ±12.0 | [-20.8, +3.2] | unresolved |
| Means-only, ρ̂ at 95% upper | two means, ρ̂ = 0.440, deff = 44.6 | ±13.0 | [-21.9, +4.2] | still unresolved |
| Paired, 50 task cells | per-task differences | ±4.2 | [-13.0, -4.6] | separated |

The means-only half-width widens with ρ̂, so the upper end of the ρ interval is the safest (widest) side and the lower end is the narrowest. Across the whole Easy bootstrap 95% ρ interval (0.290–0.440), the means-only half-width runs from ±10.6 to ±13.0; at every ρ in that range it stays unresolved. The paired ±4.2 separates and does not move with ρ. The means-only interval needs only two averages and cannot recover the task-level pairing; the paired interval needs the per-task table.

Means-only could separate Δ=8.8 only if deff ≤ 20.32, i.e. ρ̂ ≤ 0.195 (s = p₁(1−p₁)+p₂(1−p₂) = 0.496, N = 5,000). The 95% lower ρ̂ 0.290 sits 0.095 above that bound; even at the narrowest side the means-only half-width ±10.6 is 1.84 pts wider than the 8.8 gap.

This is an equal-cluster design: every task carries the same m₀ = n = 100 rollouts, so the design effect deff = 1+(n−1)ρ holds exactly rather than as an unequal-cluster approximation.

## Unresolved pairs: required task count

The required task count holds rollouts per task fixed at 100; it is solved by iterating the t quantile on the observed between-task dispersion. It is not the n→∞ limit: the rollout floor is the between-task term, which more rollouts per task cannot remove, and is listed in its own column.

The floor removes the binomial sampling term as the per-task average mean_t[p_t(1-p_t)] over the two policies, not the mean-rate product p̄(1-p̄). Because p(1-p) is concave, p̄(1-p̄) ≥ mean_t[p_t(1-p_t)], so the mean-rate product overstates the binomial term and would understate the floor; the per-task average is used here.

| Setting | Pair | Δ (pts) | Interval | Tasks to separate (100 rollouts/task) | Floor half-width at 50 tasks (pts) |
|---|---|---|---|---|---|
| Easy (clean) | ACT – DP | +1.7 | [-4.1, +7.5] | 559 | ±5.6 |
| Hard (randomized) | RDT – Pi0 | -2.6 | [-6.0, +0.7] | 80 | ±3.1 |
| Hard (randomized) | ACT – DP | +1.1 | [-0.4, +2.6] | 92 | ±1.4 |

## Estimands kept apart

| Estimator | ρ̂ | 95% CI | Verification | Source | Feeds deff |
|---|---|---|---|---|---|
| Cluster ICC(1), pooled | 0.336 | [0.26, 0.40] | verified | ICC(1) computed from appendix K table 10 (this generator) | yes |
| Cluster ICC(1), Easy | 0.370 | [0.29, 0.44] | verified | ICC(1) computed from appendix K table 10 (this generator) | yes |
| Cluster ICC(1), Hard | 0.219 | [0.14, 0.27] | verified | ICC(1) computed from appendix K table 10 (this generator) | yes |
| Cluster ICC(1), embodiment | 0.458 | [0.37, 0.52] | cited | ICC(1) for appendix L, cited from results/robotwin_summary.csv (rho_l, rho_l_lo, rho_l_hi) in EEO-PhAIL-analysis@b3922fc; file sha256 58d15563d81a8ba7b19424184d87645766a019211cb28506b0310a052a8a3678. Cross-check results/robotwin_task_icc.csv, pooled L row; sha256 c7f8b4df3b6361c5f1a8f279ff8c8401b807bebdb79182ad7feedac8149b4786. Persistent deposit: version DOI 10.5281/zenodo.25756728 (concept 10.5281/zenodo.25756727), anchored to EEO-PhAIL-analysis@b3922fc; the DOI covers commit b3922fc only. | no (other stratum reading) |
| Task-rate reliability | 0.92–0.98 | — | — | other estimand | no |

All policy ICC(1) values are the ANOVA variance-ratio estimator of the one-way equal-n form (task as cluster; MSB = n·Var(p_j), MSW = n/(n−1)·mean[p_j(1−p_j)]), pooled over policy strata by summing mean squares; not a Fisher-z average of per-stratum correlations. The K-side intervals are task-level bootstrap intervals (B = 2,000, seed 20261207) this generator recomputes from the transcribed appendix K table; the embodiment interval and ρ are cited cross-repo because appendix L's per-task table is not held here. Appendix K table 10 prints per-task success rates only; it does not print an ICC.

Bootstrap shape check: the Hard stratum has a mild left skew — point 0.219, lower tail 0.074, upper tail 0.056, with no resample below 0 (minimum 0.089). This is the data's own shape, not the right skew a zero-boundary ICC would show; the interval sits well clear of 0. The deff and half-widths in the two-caliber table are evaluated on the printed 3 dp ρ̂, not the unrounded estimate.

Appendix L scores expert-code data generation, not policy success; the two grids have different variance sources, so by the domain-transfer rule the embodiment ICC, like the task-rate reliability, does not enter the policy deff. deff = 1+(J−1)ρ accepts only the unit-level ICC(1) of policy success, whose denominator is the binomial variance; the other two use a different stratum's variance and the sampling variance of the cell means, respectively.
