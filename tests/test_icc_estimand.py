"""Errata 2026-12-06: the ICC's estimand and the 0/0 stratum.

Run: python3 -m unittest tests.test_icc_estimand -v
"""
import collections
import csv
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))

import export_public as ep


def anova_icc_reference(groups):
    """Independent restatement of one-way ANOVA ICC(1), written from the definition.

    Deliberately not calling ep.icc(): this is the bit-for-bit reference the patch
    must not move for non-degenerate input.
    """
    g = [x for x in groups if len(x) >= 2]
    m = len(g)
    N = sum(len(x) for x in g)
    grand = sum(sum(x) for x in g) / N
    msw = sum(sum((v - sum(x) / len(x)) ** 2 for v in x) for x in g) / (N - m)
    msb = sum(len(x) * (sum(x) / len(x) - grand) ** 2 for x in g) / (m - 1)
    n0 = (N - sum(len(x) ** 2 for x in g) / N) / (m - 1)
    return (msb - msw) / (msb + (n0 - 1) * msw)


NON_DEGENERATE = [[1, 0, 1, 1], [0, 0, 1, 0], [1, 1, 1, 0], [0, 1, 0, 0]]
CONSTANT = [[0, 0, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0]]
MIXED = [[1, 0, 1, 1], [0, 0, 1, 0], [0, 0, 0, 0]]      # one constant cell, two vary


class TestEstimatorUnchanged(unittest.TestCase):
    def test_non_degenerate_rho_is_bit_identical(self):
        got = ep.icc(NON_DEGENERATE)[0]
        want = anova_icc_reference(NON_DEGENERATE)
        self.assertEqual(got, want)

    def test_labeled_wrapper_does_not_move_the_estimate(self):
        rho, m, N, n0 = ep.icc(NON_DEGENERATE)
        rho_l, m_l, N_l, n0_l, degenerate = ep.icc_labeled(NON_DEGENERATE)
        self.assertEqual((rho, m, N, n0), (rho_l, m_l, N_l, n0_l))
        self.assertFalse(degenerate)

    def test_negative_icc_is_still_floored_at_zero(self):
        # A stratum where within-cell variance exceeds between-cell variance.
        groups = [[1, 0, 0, 1], [0, 1, 1, 0], [1, 0, 1, 0]]
        self.assertEqual(ep.icc(groups)[0], 0.0)
        self.assertEqual(ep.icc_labeled(groups)[0], 0.0)


class TestDegenerateStratum(unittest.TestCase):
    def test_all_constant_is_undefined_not_zero(self):
        rho, m, N, n0, degenerate = ep.icc_labeled(CONSTANT)
        self.assertIsNone(rho)
        self.assertTrue(degenerate)
        self.assertEqual(m, 3)

    def test_legacy_icc_still_returns_zero_for_backward_compatibility(self):
        # Callers outside the export path keep the old contract; only the export
        # layer stops treating 0 as a measurement.
        self.assertEqual(ep.icc(CONSTANT)[0], 0.0)

    def test_one_constant_cell_does_not_poison_the_stratum(self):
        rho, m, N, n0, degenerate = ep.icc_labeled(MIXED)
        self.assertFalse(degenerate)
        self.assertIsNotNone(rho)

    def test_single_cell_is_degenerate(self):
        self.assertTrue(ep.icc_labeled([[1, 0, 1]])[4])


class TestPublishedTable(unittest.TestCase):
    def setUp(self):
        self.root = os.path.join(ROOT, 'tests', 'fixture')
        self.release = '2026-01-01'

    def rows(self, name):
        path = os.path.join(self.root, 'public', self.release, name)
        with open(path, encoding='utf-8') as f:
            return list(csv.DictReader(f))

    def test_cells_carry_the_estimand_and_never_a_0_over_0_rho(self):
        cells = self.rows('cells.csv')
        self.assertIn('icc_estimand', cells[0])
        self.assertEqual({c['icc_estimand'] for c in cells}, {ep.ICC_ESTIMAND})
        by_stratum = collections.defaultdict(list)
        for c in cells:
            by_stratum[c['stratum']].append(c)
        for name, group in by_stratum.items():
            rho = {c['stratum_rho'] for c in group}
            self.assertEqual(len(rho), 1, name)
            all_const = all(c['cell_constant'] == 'True' for c in group)
            if all_const:
                self.assertEqual(rho.pop(), '', '%s publishes a rho for a 0/0 stratum' % name)
            else:
                self.assertNotEqual(rho.pop(), '', name)

    def test_derived_columns_are_blank_when_rho_is_blank(self):
        for c in self.rows('cells.csv'):
            if c['stratum_rho'] == '':
                self.assertEqual(c['deff_cell'], '')
                self.assertEqual(c['n_eff_cell'], '')
            else:
                self.assertNotEqual(c['deff_cell'], '')

    def test_release_summary_omits_degenerate_strata(self):
        names = {r['name'] for r in self.rows('release_summary.csv')}
        cells = self.rows('cells.csv')
        degenerate = {c['stratum'] for c in cells if c['stratum_rho'] == ''}
        self.assertFalse(names & degenerate,
                         'a 0/0 stratum reached the pooled summary')

    def test_consumers_can_read_blanks_without_crashing(self):
        for c in self.rows('cells.csv'):
            self.assertIsInstance(ep.parse_rho(c['stratum_rho']), (float, type(None)))

    def test_schema_version_is_declared(self):
        import json
        with open(os.path.join(self.root, 'public', self.release,
                               'quality_flags.json'), encoding='utf-8') as f:
            flags = json.load(f)
        self.assertEqual(flags['schema_version'], ep.SCHEMA_VERSION)


if __name__ == '__main__':
    unittest.main()
