# Land this errata branch — one runbook

There are no GitHub credentials in the environment the branch was prepared in, so it is handed
over as a self-contained bundle (`git bundle verify` → "records a complete history"). Everything
is committed; nothing needs staging. Run the three steps below from your own clone.

## 0. What you need

- a clone of `EEO-Archive` with `origin` pointing at GitHub and push rights, `gh` authenticated
  (`gh auth status`), and the bundle next to it;
- the branch sits on the **published freeze** `v2026.11.30` (`e5dfe9c`), which is the same tree
  as the local `release/2026-11-30` branch (`b4d7c80`). An errata against a published artifact
  is based on that artifact, not on a second freeze commit with identical content; that is why
  the four commits are replayed onto the tag.

## 1. Land the branch and open the PR

```bash
cd <your-clone-of-EEO-Archive>
chmod +x <path>/push.sh            # shipped in errata/2026-12-06-icc-estimand/
./push.sh <path>/icc-estimand.bundle
```

The script stops on any failed check and prints the reason. In order it does:

1. `git bundle verify` — the bundle holds the full history, so it unpacked or fetched into
   any clone;
2. `git fetch <bundle> errata/icc-estimand-2026-12-06` and switch to it (aborts if you already
   have a divergent local branch of that name);
3. locates the merge base with `origin/main` and asserts there are **exactly four commits**
   above it, printing them;
4. runs `bash tests/run_tests.sh` — 12 unit tests plus the byte-for-byte fixture gate;
5. picks the PR base: `main` when the merge base is on `origin/main`, otherwise it says which
   branch it fell back to;
6. pushes the branch — with `--force-with-lease` if `origin` still holds an older copy of it, as
   it will if you pushed before the rebase — then `gh pr create` with `pr-body.md` (or
   `gh pr edit` if the PR already exists).

If you want a throwaway clone instead: `./push.sh <bundle> ./tmp-clone <git@github.com:…/EEO-Archive.git>`.

Manual equivalent, if you prefer not to run the script:

```bash
git fetch <bundle> errata/icc-estimand-2026-12-06:refs/heads/errata/icc-estimand-2026-12-06
git switch errata/icc-estimand-2026-12-06
BASE="$(git merge-base HEAD origin/main)"
git log --oneline --reverse "$BASE"..HEAD        # must be 4
bash tests/run_tests.sh
git push -u origin errata/icc-estimand-2026-12-06
gh pr create --base main --head errata/icc-estimand-2026-12-06 \
  --title "errata: ICC(1) estimand label and the 0/0 stratum (schema 3)" \
  --body-file errata/2026-12-06-icc-estimand/pr-body.md
```

## 2. Review — what to look for

The PR is deliberately four commits, and the first one must **not** be squashed into the rest:

| # | commit | why it is separate |
|---|---|---|
| 1 | `test: refresh the fixture golden that predates the DatacenterBench layer` | The fixture gate was already red on `release/2026-11-30` (committed golden 20 rows, generator 24). Regenerated with the *unpatched* exporter, so it is green alone and cannot be mistaken for a consequence of the errata. |
| 2 | `errata: ICC(1) estimand label and the 0/0 stratum (schema 3)` | The pipeline change itself. |
| 3 | `errata: reproducible bundle, changelog and pointers` | Statement, scripts + their outputs, `release-notes.md`, `pr-body.md`, `CHANGELOG.md`, README. |
| 4 | `errata: hand-off note and PR body record the split drift commit` | Meta only: the split decision, the landing rule, this runbook. |

Three invariants a reviewer should be able to check by hand:

- non-degenerate cells: `icc()` output unchanged digit for digit — pinned by
  `tests/test_icc_estimand.py` against an independently written ANOVA reference, no tolerance;
- degenerate cells: cell row kept, `stratum_rho` / `deff_cell` / `n_eff_cell` blank,
  `cell_constant = true`, removed from `release_summary.csv` only;
- frozen snapshot `public/2026-11-30` untouched: a re-export differs on 12 six-easy rows
  (ρ `0.0` → blank) and one summary row disappears; merged-family ρ 0.563 / n_eff 1.71 unchanged.

## 3. After merge, publish the errata release

```bash
./push.sh --release
```

It refuses if the PR is not `MERGED`, then creates the tag and release
`errata-2026-12-06-icc-estimand` from main with `release-notes.md` verbatim. Publish this **before**
the arXiv submission: §3.2 of the paper cites the released pipeline, and an errata that exists only
on a branch is not a citation.

Do not push to `main` directly. The point of the errata is that a pipeline which criticises other
people's numbers holds itself to the same process.

## If you would rather not take the bundle

```bash
git switch -c errata/icc-estimand-2026-12-06 v2026.11.30
git am <path>/0001-*.patch <path>/0002-*.patch <path>/0003-*.patch <path>/0004-*.patch
```

## If you already pushed the pre-rebase branch

The first push created `origin/errata/icc-estimand-2026-12-06` at a commit based on `f0deb88`,
which does not exist on GitHub — that is why `gh pr create` answered "No commits between
release/2026-11-30 and …". The branch has been rebased onto `v2026.11.30`; land the rewrite
once, with the lease guard on, then open the PR:

```bash
git fetch <bundle> errata/icc-estimand-2026-12-06
git switch -C errata/icc-estimand-2026-12-06 FETCH_HEAD
bash tests/run_tests.sh
git push --force-with-lease origin errata/icc-estimand-2026-12-06
gh pr create --base main --head errata/icc-estimand-2026-12-06 \
  --title "errata: ICC(1) estimand label and the 0/0 stratum (schema 3)" \
  --body-file errata/2026-12-06-icc-estimand/pr-body.md
```

Four commits, same content, new base. `git rev-list --count v2026.11.30..HEAD` must be 4.
