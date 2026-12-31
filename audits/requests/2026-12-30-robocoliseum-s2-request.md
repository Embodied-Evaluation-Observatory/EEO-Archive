# Request to the organizers — RoboColiseum Season II (arXiv:2611.27042)

To: the organizers and authors of *RoboColiseum: Co-evolution of Simulation, Evaluation,
and Models* (arXiv:2611.27042v2)
From: Embodied Evaluation Observatory
Date: 2026-12-30

## What we did

We read Table III (8 Agent) / Table IV (3 VLA) and the 2026-12-30 leaderboard snapshot, and
recomputed every published Overall as the four-track equal-weight mean. All 14 entries
reproduce to within 0.03 pp. We then overlaid the four-track cluster interval, ran the
matched-track paired-difference 95% interval (t, df=3) on the 55 Agent pairs, and inverted
the separation question into an episode-per-system budget under a p=0.5 worst-case envelope.
No observation below is a criticism of the result; both readings are limited by the same
missing material, which is the reason for this request.

## Request

Please release, with the paper or in a repository:

1. **Per-task or per-rollout records**: one row per evaluated run — task id, seed/layout,
   outcome (progress + completion score), and the scoring rule applied. This would let a
   reader reproduce the track aggregates and measure between-task variance directly.
2. **Per-entry denominators**: episode counts and task counts for each Agent entry. The paper
   prints only the VLA design (N=255, 50 tasks); the Agent 1,200 episodes / 50 tasks figure
   is the organizer-run episode count for the Paper B submission (arXiv:2610.23479v4 §4.2),
   not that submission's own design, and not the Agent board as a whole.
3. **Repeated-evaluation design and uncertainty**: whether systems were run more than once,
   the independent-repeat uncertainty, and the task-cluster ICC (or the per-task scores from
   which it can be estimated). The public aggregates do not disclose a task-cluster ICC.
4. **Invalid- and unfinished-case rules**: how invalid and unfinished episodes are booked per
   system, and the inference-call counts, so heterogeneous rules are not read as capability.
5. **Task weights and versioning**: the task weights used in the aggregate, the code/rule
   version attached to the reported numbers, and the train/test split.

## How we would use it

We would recompute the headline from the record, report whether it matches, and cite the paper
and the release. We would not redistribute your logs; the archive publishes derived tables and
hashes, not source records, and the same policy applies here. If a discrepancy appeared, we
would send it to you before publishing anything.

Per-task success rates alone would raise this audit from L1 to L2; per-episode logs, code
version and the grading rule are needed for L3.
