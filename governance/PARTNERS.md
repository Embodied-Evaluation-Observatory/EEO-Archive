# Verification partners

Some releases are hash-only: the input holder publishes a sha256 and a byte count, not the
bytes. A reader with only the hash cannot finish the chain, and this archive cannot finish
it either. A named third party can. This file states who may be named, what the entry
means, and how one is added or removed. `verification_partners.csv` holds the entries.

## What an entry means

An entry records either a named external run or a standing route for a restricted
release. For an open release, the run is the record: the party need not hold anything
the archive lacks. An entry does **not** say the party endorses anything here; a receipt
row says the run happened and what it covered, not that the result is an endorsement.

Registration is never used as evidence in a certificate. A certificate can record that a
route exists; it cannot record that a partner used it.

## Who can be named

Any of these, recorded with the access route actually used:

- the holder of a restricted input, able to recompute a published estimate from its own
  copy;
- an institution able to run the checker against a copy it already holds under a licence;
- a reader who obtained a copy through the source's own access route;
- an external reproducer of an open release, whose run and receipt are the record.

An entity that only has the published tables is not a partner for a hash-only release: it
has nothing the archive lacks, and the check it can run is the one any reader can run.
For an open release, that is exactly the point: anyone can run the export, and the first
named run is recorded as such.

## What is recorded

The columns in `verification_partners.csv`:

| Column | Meaning |
|---|---|
| `organisation` | name as the party writes it |
| `role` | `external reproducer`, `input holder`, `independent recheck`, or `route provider` |
| `release_scope` | the release ids the agreement covers, comma separated |
| `access_route` | `public tables`, `redistributed snapshot`, or `sealed bytes`, per `REPRODUCTION.md` |
| `scope_of_check` | `arithmetic`, `export`, or `deposit` |
| `agreed_on` | date the receipt was issued; for a standing route, the date of written agreement, `YYYY-MM-DD` |
| `public_note` | one sentence the party has approved for publication |
| `evidence_link` | public artifact produced by the check, if any; empty until one exists |

No phone numbers, no personal mailboxes, no internal contacts. The contact route is
`archive@embodied-evaluation.org`, which receives mail and does not send; see `ACCESS.md`.

## How an entry is added

1. Request arrives, in writing, at `archive@embodied-evaluation.org`, or is proposed by the
   maintainer and accepted in writing by the party.
2. The maintainer confirms the scope in the party's own words. If the party has not stated
   a scope, the entry waits; a scope written by the archive and attributed to someone else
   is not acceptable.
3. The row is added in a commit. The commit message names the date of the agreement.
4. `agreed_on` is the agreement date, not the commit date.
5. `public_note` is published only in wording the party has seen and approved.

## How an entry is removed or changed

On request, at any time, without a reason being required: the row is deleted, or set to
`withdrawn` in `public_note` when the fact of earlier registration matters. Git history
keeps the earlier state; the archive does not rewrite it.

Adding a release to an existing entry's scope needs the party's agreement for that release.
Silence is not agreement.

## What is not offered

No payment, no exclusivity, no co-authorship, no logo placement, no claim of endorsement,
no confidentiality beyond whatever the source's own terms impose. A partner is free to
publish its own findings, including findings that contradict this archive.

## Current state

One entry as of 2026-12-04: GTIIT, external reproducer, 2026-11-30 export, redistributed
snapshot. The receipt is `receipts/2026-11-30-2026-12-04T1112Z.json`; the run matched
all eight published files. This is the only registered run.

The 2026-11-19 and 2026-11-30 releases are `open`, so a reader can rerun the export from
the referenced or redistributed snapshot without any partner at all.
