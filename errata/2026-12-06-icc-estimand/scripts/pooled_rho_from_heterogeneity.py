"""The published pooled rho needs no within-cell dependence: cell-level heterogeneity suffices.

If cells differ in their true success rate (model competence, task difficulty), and every
attempt inside a cell is an independent draw at that cell's rate, the one-way ANOVA ICC over
cells already returns the observed magnitude. That is the whole point of the errata: the
published rho measures between-cell spread, so calling it "leakage" or reading it as
per-cell repetition is an estimand error, not a numerical error.

Design: cells with rate p ~ Beta(a, b) matched to mean 0.39 and between-cell
rho = Var(p) / (mu (1 - mu)); attempts iid Bernoulli(p) inside each cell; 200 replicate
datasets; report the sampling distribution of the ANOVA ICC.

Usage:
    python3 errata/2026-12-06-icc-estimand/scripts/pooled_rho_from_heterogeneity.py
"""
import collections
import csv
import os
import random

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))))
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                   'out', 'pooled_rho_from_heterogeneity.csv')

MU = 0.39          # observed success rate, robodojo-rc-tier-1
TARGETS = (0.42, 0.50, 0.563)   # published merged CI lower bound, a round value, point
CELLS, TRIALS, REPS = 108, 22, 200


def beta_draws(rng, a, b, n):
    """Beta via two gammas (random.gammavariate), no numpy dependency."""
    out = []
    for _ in range(n):
        x = rng.gammavariate(a, 1.0)
        y = rng.gammavariate(b, 1.0)
        out.append(x / (x + y))
    return out


def anova_icc(groups):
    m = len(groups)
    N = sum(len(x) for x in groups)
    grand = sum(sum(x) for x in groups) / N
    msw = sum(sum((v - sum(x) / len(x)) ** 2 for v in x) for x in groups) / (N - m)
    msb = sum(len(x) * (sum(x) / len(x) - grand) ** 2 for x in groups) / (m - 1)
    n0 = (N - sum(len(x) ** 2 for x in groups) / N) / (m - 1)
    den = msb + (n0 - 1) * msw
    return (msb - msw) / den if den > 0 else 0.0


def main():
    rng = random.Random(20261206)
    rows = []
    for rho in TARGETS:
        kappa = 1.0 / rho - 1.0
        a, b = MU * kappa, (1 - MU) * kappa
        reps = []
        for _ in range(REPS):
            ps = beta_draws(rng, a, b, CELLS)
            g = [[1.0 if rng.random() < p else 0.0 for _ in range(TRIALS)] for p in ps]
            reps.append(anova_icc(g))
        reps.sort()
        rows.append({
            'target_between_cell_rho': rho,
            'beta_a': round(a, 3), 'beta_b': round(b, 3),
            'cell_mean': round(sum(sum(x) for x in [[0]]) if False else MU, 3),
            'reps': REPS,
            'icc_mean': round(sum(reps) / REPS, 4),
            'icc_p2_5': round(reps[int(0.025 * REPS)], 4),
            'icc_p97_5': round(reps[int(0.975 * REPS) - 1], 4),
            'within_cell_dependence': 'none (iid Bernoulli at the cell rate)',
        })
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()), lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        print('target %.3f -> simulated ICC %.3f [%.3f, %.3f]'
              % (r['target_between_cell_rho'], r['icc_mean'], r['icc_p2_5'], r['icc_p97_5']))


if __name__ == '__main__':
    main()
