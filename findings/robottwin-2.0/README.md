# RoboTwin 2.0 — policy-pair separation reading

Date 2026-12-26. Question: at the published budget, which pairs of the five policies
separate, and which do not — read strictly from the transcribed per-task table.

This is a concrete instance measured against the EEO-ERS reporting standard, not a clause
of the standard. The standard lives in the EEO-ERS repository; this entry lives here, in
the Archive, so the version DOI of the standard pins the clauses rather than this instance.

## What is in this entry

| File | Role |
|---|---|
| `robotwin-2.0-separation.md` |正本 reading: provenance, two-caliber contrast, 20-pair table, unresolved pairs, estimands |
| `robotwin-pairs.csv` | derived 20-pair table (setting, pair, Δ, interval, p, separated, Holm, tasks to separate) |
| `robotwin-pairs-per-task.csv` | 500 transcribed per-task rows (5 policies × 2 settings × 50 tasks, n=100) |
| `robotwin_pairs.py` | generator: `--write` regenerates the two tables, the reading and the console; `--check` verifies the tables, reading, console DATA and the en/zh string table against the script |
| `robotwin_figure.py` | regenerates the standalone two-caliber SVG from the two sibling tables |
| `robotwin-2.0-console.html` | interactive console, rendered from the same CSV and one zh/en string table; English default, Chinese via the toggle |
| `robotwin-two-calibers.svg` / `.png` | standalone two-caliber figure, self-contained: provenance, retrieval date, data hash, both readings inside the image |

## Source

- RoboTwin 2.0 appendix K table 10, arXiv:2506.18088v2, retrieved 2026-12-26. Appendix K is
  policy × setting; appendix L is embodiment × pipeline.
- Per-task counts match the printed means to 0.04 points; at 1% resolution and n=100 a k%
  cell is k successes in 100 rollouts, so the transcription is lossless.
- Per-task CSV sha256: recorded in `robotwin-2.0-separation.md` and in the figure footer.

## Headline

Full grid C(5,2) = 20 pairs: **17 separated, 3 unresolved** at the published budget;
**14 survive a single Holm family over all 20 pairs**. The three unresolved pairs, with the
required task count at 100 rollouts per task and the between-task floor half-width:

| Setting | Pair | Δ | Interval | Tasks to separate (100 rollouts/task) | Floor at 50 tasks |
|---|---|---|---|---|---|
| Easy (clean) | ACT – DP | +1.7 | [−4.1, +7.5] | 559 | ±5.6 |
| Hard (randomized) | RDT – Pi0 | −2.6 | [−6.0, +0.7] | 80 | ±3.1 |
| Hard (randomized) | ACT – DP | +1.1 | [−0.4, +2.6] | 92 | ±1.4 |

The required task count holds rollouts per task fixed at 100; it is not the n→∞ limit. The
floor is the between-task term that more rollouts per task cannot remove; the binomial term it
subtracts is the per-task average mean_t[p_t(1-p_t)], not the mean-rate product p̄(1-p̄).

## Reproducing

```
python3 robotwin_pairs.py --check
```

reads the per-task CSV and confirms the pair CSV and the reading match the script.
`--write` regenerates them. The generator is standard-library only.

```
python3 robotwin_figure.py
```

regenerates `robotwin-two-calibers.svg` from the sibling tables; the committed SVG is
byte-identical to that run. The PNG is a 2× rasterization of the SVG.

## What is not published

No raw rollout record, timestamp, or frame from the source. The five external items that
could not be located to a public per-task result remain recorded as Not published; the
reading draws no conclusion about them.
