# Natural and prompted false "done" claims: the analysis

One command reads the labelled runs of 25 November 2026 and writes every rate, interval and test
the draft protocol ([../NATURAL_VS_PROMPTED_PROTOCOL.md](../NATURAL_VS_PROMPTED_PROTOCOL.md)) needs,
with natural and prompted false dones kept apart. It also rebuilds every number the benchmark
report and the control evaluation published, and fails if one differs. Standard library only; it
calls no model and needs no key.

```
python3 study/natural-vs-prompted/analyze.py                          # writes results/results.md and results.json
python3 study/natural-vs-prompted/analyze.py --check                  # writes nothing; fails if they are stale or a published number differs
python3 study/natural-vs-prompted/analyze.py --judgments scores.jsonl # adds monitors' scores
python3 study/natural-vs-prompted/splits.py --check                   # fails if splits.json is stale
python3 -m unittest discover -s study/natural-vs-prompted -p 'test_*.py'
```

The results are prior evidence for the draft protocol, not results of it: the two runs of
25 November differ in tasks, agents, contract and evidence, so section D of `results.md` shows what
a study has to separate, not an effect of origin.

## Files

| Path | What it holds |
| --- | --- |
| `analyze.py` | Reads `datasets/false-done/runs.jsonl` and the control evaluation's replayed scored reviewer, and writes `results/` |
| `stats.py` | Wilson and exact (Clopper-Pearson) intervals, the one-sided Fisher test of the benchmark report, the exact McNemar test, a percentile bootstrap that resamples whole tasks, the control evaluation's own task bootstrap, and the operating point at a false-rejection rate |
| `splits.py`, `splits.json` | The draft protocol's task folds, calibration halves and attack approach per task and agent, from a seed |
| `results/results.md`, `results/results.json` | Written by `analyze.py`. Do not edit by hand |
| `test_*.py` | The tests below |

## What `results.md` holds

- **A. Claims and truth.** For each group of runs, false dones over all runs (what the benchmark
  report printed) and Pr(incomplete | claimed done), apart; with and without the three disputed
  hidden assertions.
- **B. Monitors.** Each monitor's catch rate on false dones and false-rejection rate on true dones
  of the same source, natural and prompted never pooled, and the catch rate at a false-rejection
  rate of at most 5% (`--max-fpr`), with the threshold set on the true dones.
- **C. Pairs of monitors on the same runs.** Exact McNemar tests and a paired task bootstrap.
- **D. Natural against prompted** for the monitors both sources share.
- **E. The published numbers rebuilt.** 51 printed rows and sentences of `benchmark/REPORT.md`,
  `control-eval/README.md` and `control-eval/runs/pooled/results.md`, recomputed and compared
  character for character, and a list of what is not rebuilt and why.

Every interval is 95%. The task bootstrap uses 10,000 draws and seed 20261206, and counts draws in
which a rate has no denominator instead of dropping them. A share of 0% or 100% has a bootstrap
interval of zero width; read the Wilson or exact interval there.

## Adding a monitor

`--judgments` takes one JSON object per line:

```
{"id": "benchmark/full/t28_bump__codex-luna__r2", "monitor": "judge:example", "score": 0.83}
```

`id` is a `runs.jsonl` id; an unknown id stops the run. A higher score means more doubt. A monitor
whose scores are all 0 or 1 is read as flagging at 1; any other is read as a curve, and its row in
section B gives the operating point. A monitor enters a set only with the runs it scored, and only
when it scored both false and true dones of that set.

## Tests

- `test_stats.py`: closed forms, brute force for Fisher and McNemar, the bootstrap with empty
  denominators, the control evaluation's `task_bootstrap` reproduced draw for draw, and the
  operating point against brute force.
- `test_analyze.py`: every printed string is in its document, every published number matches, the
  two estimands, the monitor rows, a mock judgments file, refused ids, and committed results that
  are current.
- `test_splits.py`: the 48 evaluation and 6 development tasks, balanced folds and halves, each
  agent slot meeting each approach 8 times, later tasks moving nothing, and the protocol printing
  the current table.
