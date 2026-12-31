# ERS conformance skeleton — RoboColiseum Season II

Audit level EEO L1 · synthesized ERS Rung C skeleton · validator recorded below.

## Validator and version (ERS-10)

- Report skeleton: `report.json` (k=50 tasks, N=1,200 Agent episodes = the organizer-run
  count for the Paper B submission per §4.2; budget basis ρ_hi=0.10).
- **Official verdict: EEO-ERS 1.0.1** (released 2026-12-26), its standard-bundled
  validator `tools/validate.py` (`schema/ers-report.schema.json`), run 2026-12-31 (rc2).
  Machine output: `validator-1.0.1.json` (verdict REJECTED, exit code 1).
- Draft checkpoints 0.9.1-draft and 0.11.0-draft were run earlier and returned the
  same blocking clauses (ERS-3, ERS-5); they are retained here as history only. The
  conformance record below is the 1.0.1 output, not the draft checkpoints.

## Three-state clause map (1.0.1 output)

| State | Clauses | Basis |
|---|---|---|
| **Floor met** | ERS-1, ERS-2, ERS-4, ERS-8, ERS-9, ERS-10 | Triple complete, `attribution: composite`; floor interval [k, N] = [50, 1200] printed; C-tier artifact set; degenerate-rule exclusion declaration; budget on ρ_hi=0.10 with a source; version/object recognised |
| **Vacuous (conditional, nothing to check at Rung C)** | ERS-6, ERS-7, ERS-11, ERS-12, ERS-13 | ERS-6: no published p-value / claims_tests. ERS-7: no annotation block. ERS-11: no judges declared, so no calibration owed. ERS-12: no planner declared, so no search accounting. ERS-13: no stability block, no seed dispersion claimed |
| **Undeterminable (no public attestation)** | ERS-3, ERS-5 | ERS-3 preregistration: not disclosed, no attestation. ERS-5 headline recompute: commit/seeds/scripts and numeric tolerance missing; reproduction is attested, not verified here |

`verdict: REJECTED` on the 1.0.1 validator (exit 1). The rejection is a
**missing-evidence** state (ERS-3 attestation, ERS-5 recompute); it is **not** a
benchmark failure. A Rung C report that stays aggregate-only is compliant at C, but
by design makes no statistical promise that adjacent rank differences are
distinguishable.

Counts: pass 9 · vacuous 5 · blocking 4 · attested 0 · warning 0.
`blocking_clauses = [ERS-3, ERS-5]`.

## Note on ERS-7 wording

ERS-7 is "State annotation provenance and run the sensitivity" — an annotation-provenance
/ disagreement-rate clause, conditionally triggered only when outcome rates are
classifier-derived rather than human-reviewed. It is **not** a "classifier-derived
outcome" clause; the continuous progress score here does not trigger it.

## Note on ERS-1 attribution

`triple.attribution` is declared `"composite"`: the printed score stacks model,
framework (HexaShell) and pre-practice task guidance, i.e. a composite system rather
than a single component. This follows the 1.0.1 enum `^(composite|component:.+)$`;
the 0.10.2-era draft wording that accepted a bare whole-system whole is not reused.
