# PR — errata: ICC(1) estimand label and the 0/0 stratum (schema 3)

Base: the published freeze `v2026.11.30` (`e5dfe9c`), target `main`. Branch:
`errata/icc-estimand-2026-12-06`. (The local `release/2026-11-30` branch carries the same tree —
`b4d7c80` — so the commits are replayed onto the tag rather than onto a second freeze commit.
An errata against a published artifact should sit on the artifact, not on a look-alike.)

## Why

Two defects in the published design-effect columns.

1. `stratum_rho` is clustered on `(model, task, scene)` cells, so its between-cluster term
   contains model competence and task difficulty. That is the estimand a leaderboard needs, but
   it was published without a label, and readers took it as per-cell precision. The "20 attempts
   ≈ 1.7 effective samples" line followed from that misreading.
2. `icc()` returns `0.0` when `den <= 0`. A constant-outcome stratum has MSB = MSW = 0, so this
   is 0/0 reported as "no clustering, full information" — the opposite of the truth.
   `six-easy-tasks-v1` ships ρ = 0.0, deff = 1, n_eff = 20 because of it.

## What this changes

- `icc_labeled(groups) -> (rho|None, m, N, n0, degenerate)`; `icc()` unchanged (signature and
  `0.0` return kept) so `layers.py`, `sensitivity.py`, `verify_public.py`, `issue_certificate.py`
  are untouched.
- `build_cell_rows`: degenerate stratum keeps its cell rows, but `stratum_rho`, `deff_cell`,
  `n_eff_cell` are blank; `cell_constant` marks the rows. Dropping the rows would have broken
  the "every published cell is auditable" property; blanking keeps coverage and stops the
  false number.
- `build_summary`: degenerate stratum is omitted from `release_summary.csv`.
- `cells.csv` columns: `+icc_estimand`, `+cell_constant`. `quality_flags.json`: `+schema_version`.
- `verify_public.py`: fails a release that publishes a ρ for an all-constant stratum, or a
  derived deff/n_eff behind a blank ρ; prints a compatibility note for pre-schema-3 releases.
- `layers_report.py`: undefined ρ renders as `undefined (0/0)` instead of raising `ValueError` on
  `float('')`.
- `parse_rho()` exported for consumers.

## What it deliberately does not do

Publish a per-cell design effect. On this archive it is not identified: for binary outcomes
X² = n for every outcome vector, so X²/df ≡ n/(n−m) and no within-cell dependence can move it
(demonstrated, including a strongly-clustered synthetic control, in
`errata/2026-12-06-icc-estimand/scripts/dispersion_identity.py`). Without a session or
scene-seed identifier there is no second route. The honest statement is "unidentified", not "≈1".

## Invariants checked

- Non-degenerate ρ: **bit-identical** to an independently written ANOVA reference
  (`assertEqual`, not a tolerance), and to the frozen snapshot (re-export diff: 0 value changes
  outside the 12 blanked six-easy rows).
- Merged completion family ρ 0.563 / n_eff 1.71 unchanged; merged attempt family ρ 0.695 unchanged.
- Raw attempts untouched; the 2026-11-30 snapshot is not rewritten.
- Legacy `icc()` returns `0.0` on den ≤ 0 — pinned by a test, so external callers keep working.

## Tests

`tests/test_icc_estimand.py` — 12 cases covering bit-identity, degenerate detection (all-constant,
single-cell, no-within-df), mixed stratum, legacy contract, published-table invariants
(no 0/0 ρ, blank-derived columns, summary omission, `parse_rho`, schema version).
`tests/run_tests.sh` — unit tests then the byte-for-byte fixture gate.

The fixture gate was already failing on `release/2026-11-30` before this branch — the committed
golden `cells.csv` predates the DatacenterBench layer commit. The drift fix is its **own commit**
(`test: refresh the fixture golden…`, regenerated from the unpatched exporter, green on its own),
so the errata diff contains only errata. Reviewing the two separately is possible.

## Freeze policy

`public/2026-11-30` is not edited. Corrected derived columns regenerate on demand with
`python3 tools/export_public.py --release 2026-11-30 --root <copy> --J 20`; the replacement row
for six-easy is recorded in `errata/2026-12-06-icc-estimand/out/six_easy_corrected.csv`. The next
release cut ships schema 3 directly.

## Landing

Per the working rule for this environment, nothing is pushed from here: the branch is handed over
as a bundle for review, and the commits are landed from the maintainer's clone.

## Asked of the reviewer

Not a rubber stamp. Confirm the wording in `ERRATA.md` §4 and `release-notes.md`, and decide
whether the fixture-golden drift belongs in this commit or its own. The errata is meant to be
cited by an external methods paper, so the sentence about the estimand needs to be defensible
in your own words, not only mine.
