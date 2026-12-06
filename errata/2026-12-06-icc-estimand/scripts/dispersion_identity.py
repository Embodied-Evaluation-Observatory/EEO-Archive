"""Pearson dispersion is saturated for binary outcomes: it equals n/(n-m), not clustering.

Why this file exists
--------------------
A per-cell overdispersion test looks like the natural fix for a pooled ICC: compute
X^2/df inside each cell, and if it is ~1 the per-cell design effect is ~1. That test
cannot work on binary attempts, and this script demonstrates it rather than asserting it.

For a cell of k binary outcomes with p = mean,

    sum_i (v_i - p)^2 / (p(1-p)) = k exactly, for every outcome vector,

because sum v_i^2 = sum v_i = k p. So X^2 = attempts used, df = attempts - cells, and
X^2/df = n/(n-m) identically. No within-cell dependence of any strength moves it. Reading
1.03-1.50 as evidence about intra-cell correlation reads the degrees-of-freedom count as
evidence, and the per-cell design effect is not identified by this statistic.

Consequence for the archive: binary attempts with no session or scene-seed identifier
cannot separate within-cell dependence from between-cell heterogeneity. One estimand remains
estimable - the cross-cell one - and that is what the published rho already reports.

Usage:
    python3 errata/2026-12-06-icc-estimand/scripts/dispersion_identity.py
"""
import collections
import csv
import os
import random

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))))
RELEASE = '2026-11-30'
ATTEMPTS = os.path.join(ROOT, 'public', RELEASE, 'attempts.csv')
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                   'out', 'dispersion_identity.csv')

RULES = ('robodojo-rc-tier-1', 'robodojo-rc-coding-agent', 'simple-tasks',
         'datacenterbench', 'six-easy-tasks-v1')


def succ(row):
    s = row.get('score')
    if s in ('', None):
        return None
    try:
        return 1.0 if float(s) >= 0.999 else 0.0
    except ValueError:
        return None


def pearson(cells):
    chi2, df, n = 0.0, 0, 0
    for vals in cells:
        k = len(vals)
        if k < 2:
            continue
        p = sum(vals) / k
        if p in (0.0, 1.0):
            continue                      # 0/0: no test at all
        chi2 += sum((v - p) ** 2 for v in vals) / (p * (1 - p))
        df += k - 1
        n += k
    return chi2, df, n


def main():
    rows = list(csv.DictReader(open(ATTEMPTS, encoding='utf-8')))
    out = []
    for bench in RULES:
        cells = collections.defaultdict(list)
        for r in rows:
            if r['benchmark'] != bench:
                continue
            v = succ(r)
            if v is not None:
                cells[(r['model'], r['task'], r['scene'])].append(v)
        chi2, df, n = pearson(cells.values())
        if not df:
            continue
        out.append({
            'benchmark': bench,
            'cells': len(cells),
            'attempts_used': n,
            'df': df,
            'pearson_chi2': round(chi2, 6),
            'chi2_minus_attempts': round(chi2 - n, 9),
            'ratio': round(chi2 / df, 4),
            'n_over_df': round(n / df, 4),
            'identical': 'yes' if abs(chi2 - n) < 1e-9 else 'NO',
            'reads_as_deff': round(chi2 / df, 3),
            'is_deff': 'no - df count',
        })

    # Randomized check: maximal within-cell dependence, same answer.
    rng = random.Random(20261206)
    m, k = 108, 22
    dep = collections.defaultdict(list)
    for c in range(m):
        latch = 1.0 if rng.random() < 0.39 else 0.0   # one latent draw per cell
        for _ in range(k):
            # 85% of attempts follow the cell's latent state, the rest break with it,
            # so the cell is strongly clustered but not constant (and not degenerate).
            v = latch if rng.random() < 0.85 else (1.0 - latch)
            dep[c].append(v)
    chi2, df, n = pearson(dep.values())
    out.append({
        'benchmark': 'synthetic: latent draw per cell, 85% adherence (strong dependence)',
        'cells': m, 'attempts_used': n, 'df': df,
        'pearson_chi2': round(chi2, 6), 'chi2_minus_attempts': round(chi2 - n, 9),
        'ratio': round(chi2 / df, 4), 'n_over_df': round(n / df, 4),
        'identical': 'yes' if abs(chi2 - n) < 1e-9 else 'NO',
        'reads_as_deff': round(chi2 / df, 3),
        'is_deff': 'no - df count',
    })

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys()), lineterminator='\n')
        w.writeheader()
        w.writerows(out)
    for r in out:
        print('%-56s chi2=%9.3f attempts=%5d ratio=%.4f  %s'
              % (r['benchmark'], r['pearson_chi2'], r['attempts_used'], r['ratio'],
                 'IDENTICAL to n/df' if r['identical'] == 'yes' else 'DIFFERS'))


if __name__ == '__main__':
    main()
