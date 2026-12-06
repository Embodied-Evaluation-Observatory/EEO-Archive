#!/usr/bin/env bash
# Land the errata branch from your own clone. Two phases.
#
#   ./push.sh /path/to/icc-estimand.bundle                  # inside your existing clone
#   ./push.sh /path/to/icc-estimand.bundle ./new-clone URL  # clone from the bundle, then push
#   ./push.sh --release                                     # after the PR is merged
#
set -euo pipefail

BRANCH="errata/icc-estimand-2026-12-06"
BODY="errata/2026-12-06-icc-estimand/pr-body.md"
NOTES="errata/2026-12-06-icc-estimand/release-notes.md"
say() { printf '\n== %s\n' "$*"; }
die() { printf '%s\n' "$*" >&2; exit 1; }

if [[ "${1:-}" == "--release" ]]; then
  state="$(gh pr view "$BRANCH" --json state --jq '.state')"
  [[ "$state" == "MERGED" ]] || die "PR state is $state; nothing to publish yet"
  say "publishing the errata release"
  gh release create errata-2026-12-06-icc-estimand --target main \
    --title "Errata 2026-12-06: ICC estimand label, 0/0 stratum, schema 3" \
    --notes-file "$NOTES"
  say "done"; exit 0
fi

BUNDLE="${1:?usage: ./push.sh <bundle> [clone-dir] [remote-url]}"
BUNDLE="$(cd "$(dirname "$1")" && pwd)/$(basename "$1")"

if [[ -n "${2:-}" ]]; then
  say "unpacking into $2"
  git clone "$BUNDLE" "$2"
  cd "$2"
  if [[ -n "${3:-}" ]]; then git remote set-url origin "$3"
  else printf 'note: origin still points at the bundle; fix with git remote set-url origin <url>\n' >&2; fi
fi

say "bundle verification"
git bundle verify "$BUNDLE"

say "fetching $BRANCH"
git fetch "$BUNDLE" "$BRANCH"
FETCHED="$(git rev-parse FETCH_HEAD)"
if git show-ref --verify --quiet "refs/heads/$BRANCH"; then
  [[ "$(git rev-parse "refs/heads/$BRANCH")" == "$FETCHED" ]] \
    || die "local $BRANCH differs from the bundle; move it aside and rerun"
  git switch "$BRANCH"
else
  git branch "$BRANCH" "$FETCHED" && git switch "$BRANCH"
fi

say "history check: four commits on the merge base with origin/main"
git fetch -q origin main
BASE="$(git merge-base HEAD FETCH_HEAD)"
git merge-base --is-ancestor "$BASE" HEAD || die "cannot locate the merge base"
[[ "$(git rev-parse "$BASE^{tree}")" == "$(git rev-parse "$(git rev-list --reverse "$BASE"..HEAD | head -1)^^{tree}")" ]] \
  || printf 'note: the first errata commit does not sit directly on %s\n' "$BASE" >&2
[[ "$(git rev-list --count "$BASE"..HEAD)" -eq 4 ]] || die "expected 4 commits above $BASE"
git log --oneline --reverse "$BASE"..HEAD

say "test gate"
bash tests/run_tests.sh

if [[ "$BASE" == "$(git rev-parse FETCH_HEAD)" ]] || git merge-base --is-ancestor "$BASE" FETCH_HEAD; then
  PRBASE=main
else
  printf 'note: %s is not yet in origin/main; basing the PR on release/2026-11-30\n' "$BASE" >&2
  PRBASE=release/2026-11-30
fi
say "PR base = $PRBASE"

say "push"
REMOTE_HEAD="$(git ls-remote --heads origin "$BRANCH" | cut -f1)"
if [[ -n "$REMOTE_HEAD" && "$REMOTE_HEAD" != "$(git rev-parse HEAD)" ]]; then
  printf 'origin/%s is at %s, rewinding to the rebased history\n' "$BRANCH" "${REMOTE_HEAD:0:7}" >&2
  git push --force-with-lease -u origin "$BRANCH"
else
  git push -u origin "$BRANCH"
fi
if gh pr view "$BRANCH" >/dev/null 2>&1; then
  gh pr edit "$BRANCH" --base "$PRBASE" --body-file "$BODY"
else
  gh pr create --base "$PRBASE" --head "$BRANCH" \
    --title "errata: ICC(1) estimand label and the 0/0 stratum (schema 3)" \
    --body-file "$BODY"
fi

say "done. Review the PR; after merge run ./push.sh --release"
