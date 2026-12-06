# How to push this branch (1 command)

This environment has no GitHub credentials, so the branch was prepared locally and
bundled. Everything is committed; nothing is left to stage.

```bash
cd <your-clone-of-EEO-Archive>
git fetch /path/to/icc-estimand.bundle errata/icc-estimand-2026-12-06:errata/icc-estimand-2026-12-06
git push -u origin errata/icc-estimand-2026-12-06
gh pr create --base main --head errata/icc-estimand-2026-12-06 \
  --title "errata: ICC(1) estimand label and the 0/0 stratum (schema 3)" \
  --body-file errata/2026-12-06-icc-estimand/pr-body.md
```

Then, after review and merge, publish the release with the body in
`release-notes.md`:

```bash
gh release create errata-2026-12-06-icc-estimand \
  --target main --title "Errata 2026-12-06: ICC estimand label, 0/0 stratum, schema 3" \
  --notes-file errata/2026-12-06-icc-estimand/release-notes.md
```

## What is in the branch

Two commits on top of `release/2026-11-30` (`f0deb88`):

1. `ebe8c3a` — pipeline: `icc_labeled()`, blank ρ for 0/0 strata, `icc_estimand` /
   `cell_constant` columns, `schema_version = EEO-PUBLIC-CELLS-3`, verifier and
   `layers_report` fixes, 12 unit tests, fixture goldens regenerated.
2. `957e1a3` — errata bundle: statement, two reproduction scripts, their outputs,
   release notes, PR body, CHANGELOG, README pointers.

26 files, +882/−78. `bash tests/run_tests.sh` is green (12 unit tests + byte-for-byte
fixture gate). The fixture gate was red before this branch, due to a stale golden predating
the DatacenterBench commit; that is recorded in the PR body rather than fixed silently.

## If you would rather not bundle

Apply the two commits with a patch instead:

```bash
git format-patch release/2026-11-30..errata/icc-estimand-2026-12-06 -o /tmp/eeo-errata
git am /tmp/eeo-errata/*.patch
```

Do not push to `main` directly; the point of the errata is that the pipeline that criticises
other people's numbers holds itself to the same process.
