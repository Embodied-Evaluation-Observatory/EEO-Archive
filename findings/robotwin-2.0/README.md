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
| `robotwin_pairs.py` | generator: `--write` regenerates the two tables, the reading and the console; `--check` verifies the tables, reading, console DATA and the en/zh string table against the script, binds the per-task CSV bytes by sha256, pins the two cross-repo embodiment files by sha256, and re-derives the ICC(1) (relative 1e-10 tolerance) and pair statistics on an independent path |
| `robotwin_figure.py` | regenerates the standalone two-caliber SVGs (English primary, Chinese variant) from the two sibling tables |
| `robotwin-2.0-console.html` | interactive console, rendered from the same CSV and one zh/en string table; English default, Chinese via the toggle |
| `robotwin-two-calibers.svg` / `.png` (en), `robotwin-two-calibers-zh.svg` / `.png` (zh) | standalone two-caliber figures, self-contained: level condition, transcription fidelity, retrieval date and data hash inside the image |

## Source

- RoboTwin 2.0 appendix K table 10, arXiv:2506.18088v2, retrieved 2026-12-26. Appendix K is
  policy × setting; appendix L is embodiment × pipeline.
- Level: A- · aggregate-exact, the rung condition on the source. Per-task counts are present;
  per-rollout records and timestamps are not. This rung describes what the source artifact
  carries, not the transcription's quality.
- Transcription fidelity: means match the printed values to 0.04 points — a best match against
  rounded means, not an exact count (1% resolution, n=100; a cell's rollout count cannot be
  recovered exactly). DP3 Hard totals 248 in this transcribed table (sum of the printed
  percentages, mean 4.96; the average row prints 5.0), matching appendix K table 10
  cell by cell; all five policies × both settings check 0 mismatches. A second local copy recorded
  249 (mean 4.98), one above the source; unsupported by the primary source and discarded from this exhibit; back-solving the console bin
  (mean_t p(1-p)) locates the single differing cell — Place Bread Skillet, DP3 Hard
  (randomized), 0 in the source, 1 in the copy. ±1 shifts the four DP3-Hard
  pairs' Δ by 0.02; all four stay separated, the Holm family still yields 14 survivors, and
  the 17/3/14 split and every readout are unchanged.
- Per-task CSV sha256: recorded in `robotwin-2.0-separation.md` and in the figure footer.
- Cross-repo embodiment source: the cited `results/robotwin_summary.csv` and
  `results/robotwin_task_icc.csv` rows are pinned to `EEO-PhAIL-analysis@b3922fc`,
  persisted on Zenodo as version DOI `10.5281/zenodo.25756728` (concept
  `10.5281/zenodo.25756727`). The DOI covers commit `b3922fc` only; later commits
  are not in that deposit.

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

reads the per-task CSV and confirms the pair CSV and the reading match the
script. `--write` regenerates them. The paired-t and ICC statistics use the
Python standard library; the task-level bootstrap (B = 2,000, seed 20261207)
uses numpy.

```
python3 robotwin_figure.py
```

regenerates the English `robotwin-two-calibers.svg` and the Chinese `robotwin-two-calibers-zh.svg`
from the sibling tables; the committed SVGs are byte-identical to that run. The PNGs are 2×
rasterizations produced by an external rasterizer.

## What is not published

No raw rollout record, timestamp, or frame from the source. The five external items that
could not be located to a public per-task result remain recorded as Not published; the
reading draws no conclusion about them.
