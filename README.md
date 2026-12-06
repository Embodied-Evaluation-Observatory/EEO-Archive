# EEO Archive

Embodied Evaluation Observatory.

Two questions about any number a robot evaluation publishes, asked before anyone compares it:

| Question | Module | What comes back |
|---|---|---|
| Is the spread between runs real, or is it noise inside cells? | data health | rho, zero-variance share, design effect and interval — per stratum, never pooled |
| How many attempts does this claim need before its interval narrows enough to mean something? | sample budget | required attempts, target interval width, the assumption and the seed — computed before the run |

A third follows from the two: **reproduction verification** — can someone else recompute
the number from the inputs they were handed?

**We do not evaluate robots. We check the numbers that evaluations publish, and we publish
the tooling, so a reader can recompute every figure we quote.**

Live site: https://embodied-evaluation-observatory.github.io/EEO-Archive/ ·
dashboard: https://embodied-evaluation-observatory.github.io/EEO-Archive/dashboard.html

This repository publishes the derived tables for each archive release: per-attempt
records re-published in flat form, cell-level summaries, and the correlation estimates
with their design consequences. It also publishes the tooling that produces them, so a
reader can recompute every number we quote.

## What is here

| Path | Contents |
|---|---|
| `public/<release>/attempts.csv` | one row per attempt, de-identified and truncated |
| `public/<release>/cells.csv` | one row per model-task cell, with its stratum, an `icc_estimand` label and a `cell_constant` flag (schema 3) |
| `public/<release>/release_summary.csv` | stratum and merged estimates, design effects |
| `public/<release>/DATASET_CARD.md` | provenance, field dictionary, licence blocks |
| `public/<release>/checksums.txt` | sha256 of every published file |
| `releases/<release>/manifest.json` | sha256 and size of the sealed source bytes |
| `provenance/<release>.md` | where the bytes came from, when, and how many |
| `CHANGELOG.md` | schema changes and errata, one entry per release cut |
| `tools/export_public.py` | produces the public tables from sealed bytes |
| `tools/verify_public.py` | recomputes the summary from the public table alone |
| `tools/freeze_release.py` | creates an immutable release; refuses to overwrite one |
| `errata/2026-12-06-icc-estimand/` | statement, scripts and outputs for the ICC estimand label and the 0/0 stratum |
| `tools/sample_budget.py` | cell counts for a target bound or half-width; `--check` reproduces protocol section 4 |
| `tools/check_signing.py` | total, signed and unsigned commits, and whether `STATUS.md` still matches |
| `reda-protocol.md` | the ReDA protocol specification, version 1.2 |
| `reda-protocol-errata.md` | corrections to the signed protocol text, kept outside it so certificates stay bound |
| `governance/ROLES.md` | who can publish, what a contributor cannot do, and where the single point of failure sits |
| `governance/PARTNERS.md` | what a named verification partner entry means, and what it does not |
| `governance/DOMAIN_TRANSFER.md` | when a measured correlation may be used outside its own stratum, and how to measure one |
| `governance/CONTAMINATION_PROBE.md` | the operational form of provenance check 5: a reference model, a positive control, perturbation families, and the cells needed |
| `governance/SAMPLE_BUDGET_SURFACE.md` | what to plan on before a fleet's own rho exists: a fixed ladder, two measurements shown as annotations, and a rule for choosing a rung |
| `governance/DATA_TERMS.md` | terms for partner logs: de-identification, no redistribution, review rights |
| `governance/IN_LOOP.md` | auditing an evaluation loop that improves its own judge: correlated judging, ceiling-pinned skills, pruned suites |
| `governance/pilots/AMR_RHO_PILOT.md` | a 150-attempt design for measuring correlation on one AMR fleet, with its recording sheet and analysis script |
| `audits/public-data/2026-11-21/README.md` | twelve public company releases checked for a usable per-attempt label, and what DROID supports |
| `governance/POSITIONING-CLIENT-zh.md` | the four modules, the two cross-cutting axes, the three entry points, and what is not offered |
| `governance/PEV_RECEIPT.md` | the record and matrix definitions, with JSON Schemas, validator and passing examples under `governance/schema/` |

## Check it

```
python3 tools/verify_public.py --release 2026-11-17 --input releases/2026-11-17/robocurve_allruns.json
```

This verifies every published file against `checksums.txt`, then recomputes the seven
strata and both family merges from `attempts.csv` alone, and compares them with
`release_summary.csv`. On release `2026-11-17` it prints:

```
completion_family   rho=0.5025 CI=[0.3396, 0.6362]
attempt_family      rho=0.6707 CI=[0.5433, 0.7679]
safety_family       rho=0.6229 CI=[0.2388, 0.8384]
PASS: published summary reproduces from attempts.csv
```

If the numbers we quote cannot be reproduced from what we publish, that is a defect and
should be filed as an issue.

## Source bytes

Access differs by release, and `ACCESS.md` states it per release.

- `2026-11-15`: hash only. The snapshot is not redistributed; a reader holding the same
  bytes can prove they match the manifest, but cannot rebuild the tables from source.
- `2026-11-17` onward: open. The snapshot is redistributed with the release, so
  `tools/export_public.py` can be run by anyone and the published tables compared against
  a fresh export. Redistribution of third-party records is stated as a cited copy rather
  than a relicensed work; see `LICENSE-DATA.md` block 4.

`tools/verify_public.py` works from the published tables alone; `--input` adds a check
of the redistributed bytes against the manifest hash.

## Licence

Three blocks, not one.

1. The compilation and everything computed from it — table structure, de-identification,
   stratum estimates, design-effect columns — is released under CC-BY-4.0. Attribute as
   `EEO Archive, release <id>`.
2. The per-attempt result fields originate in the source archive named in each
   `provenance` file. Their rights remain with the source; this repository cites them as
   facts and does not relicense them.
3. The code in `tools/` is MIT licensed.

## Citing

```
EEO Archive, release 2026-11-18. Embodied Evaluation Observatory.
DOI 10.5281/zenodo.24325457 (concept 10.5281/zenodo.24269291)
Snapshot sha256 5d960b810011077725dee438081e0978ee640f71494a84e915c69d87eebff850.
```

Version DOI 10.5281/zenodo.24325457 identifies the 2026-11-18 deposit, which carries the
corrected 2026-11-17 tables and the redistributed snapshot. The earlier deposit
(10.5281/zenodo.24269292) remains citable for the 2026-11-15 bytes and is not withdrawn.
When citing the archive as a continuing series rather than a single release, use the concept
DOI 10.5281/zenodo.24269291.

Publication order and the pre-publication gate are in `RELEASE_GATE.md`; run it with
`python3 tools/preflight.py --release <date> --input <snapshot> --zenodo-dir <download>`.
Signing policy is in `SIGNING.md`.

## Scope

This repository does not contain evaluation conclusions about any robot or model. It
contains records and their reliability measurements. Reports are separate documents with
their own limits.
