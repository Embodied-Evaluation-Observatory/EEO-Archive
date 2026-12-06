# Reproduction invitation

This archive distinguishes three things that are often conflated:

| Layer | What it means | Who can issue it |
|---|---|---|
| **L1 — arithmetic** | the published summary recomputes from the published tables | anyone, with `verify.html` or `verify_public.py` |
| **L2 — sealed bytes** | the redistributed snapshot's bytes match the manifest | anyone holding the snapshot, with `verify_public.py --input` |
| **L3 — export** | the public tables can be rebuilt from the redistributed snapshot and match byte for byte | an outside party, with `reproduce.py --scope export` |

The certificate's `L3: true` means **L3 is reachable** because the snapshot is redistributed. It is not by itself a record of an outside run; those are listed in `governance/verification_partners.csv`. One external export run is recorded as of 2026-12-04 (GTIIT). This file is the request and the procedure for that outside run.

## What to run

### L1 — arithmetic (about 3 minutes, browser or terminal)

Browser: open `verify.html`, press **Load this release's published files**, then **Download receipt**.

Terminal:

```bash
git clone https://github.com/Embodied-Evaluation-Observatory/EEO-Archive.git
cd EEO-Archive
python3 tools/verify_public.py --release 2026-11-30
```

Use the default branch, not the `v2026.11.30` tag. The tag is the frozen release
commit; the external-check tooling (`reproduce.py --scope export`) is on `main` after
the 2026-12-02 patch. Record `git rev-parse HEAD` in what you report.

### L2 — add the sealed snapshot hash

```bash
python3 tools/verify_public.py --release 2026-11-30 \
    --input releases/2026-11-30/robocurve_allruns.json
```

This adds `input: sealed bytes match manifest sha256` to the L1 output.

### L3 — full export (one command)

```bash
python3 tools/reproduce.py --release 2026-11-30 --scope export \
    --input releases/2026-11-30/robocurve_allruns.json \
    --name "Your Name" --org "Your Organisation"
```

`--scope export` now does the export, not just label a receipt:

1. creates a temporary clean root with `tools/`, `releases/`, and `reda-protocol.md`;
2. runs `tools/export_public.py` there, so the existing `public/2026-11-30` is never overwritten;
3. compares all eight published files byte for byte;
4. writes a receipt with `scope: "export"` and an `export` block listing `matched`, `missing`, `mismatches`, and `extra`.

Expected result:

```json
{
 "result": "pass",
 "export": {"files_compared": 8, "matched": 8,
            "missing": [], "mismatches": [], "extra": []}
}
```

If you want to inspect the temporary export, add `--keep-export`; the receipt will include its path. Without it the temporary root is removed.

No Zenodo deposit is needed for L3. `tools/preflight.py` is a separate deposit check; without a local deposit copy it blocks that item by design. Do not use it as a substitute for L3.

## What to report

- the receipt JSON written by `reproduce.py` (for L3 it is `receipts/2026-11-30-*.json`);
- the console output, verbatim, and the exit status;
- the machine: OS, Python version, and whether the checkout was clean (`git rev-parse HEAD`, `git status --porcelain`);
- anything that differed, including differences you consider cosmetic;
- whether you consent to being named in `governance/verification_partners.csv`; if not, omit `--name`/`--org` and the run is recorded anonymously.

## Where it goes

A completed run is recorded in `governance/verification_partners.csv` with date, scope
(`arithmetic` / `export` / `deposit`), access route, and outcome. A row is added only after
the receipt has been inspected and the verdict reproduced by the maintainer. One run is
recorded as of 2026-12-04: GTIIT, 2026-11-30 export, 8/8 files. That is a record of the
check, not a placeholder to be filled in with friendly-sounding entries.

## What it does not cover

Reproduction confirms that the published tables follow from the published attempts, that
the snapshot matches the manifest, and — for L3 — that a fresh export from the snapshot
matches the published files. It does not confirm that the attempts reflect the original
evaluations; that requires source access the archive does not have. An outside L3 run is a
statement about the arithmetic and export chain, and is described that way wherever it is
cited.
