# Agent attribution: instructed or incidental false "done" claims

Preparation for the Apart Research Agent Attribution Hackathon (11 to 13 Dec 2026), Track 3.

**Preexisting work.** Everything in this folder was written on 6 and 7 Dec 2026, before the sprint, from
run records of 25 Nov 2026 that are committed elsewhere in this repository (`benchmark/`,
`control-eval/`), plus experiments A, B, D and E, run on 6 Dec 2026, and F and G, run on 7 Dec 2026 (`data/experiment-{a,b,d,e,f,g}/`). Work done during the sprint is listed in `REPORT_DRAFT.md`, Appendix B.

**Do not push this folder to a public remote before the sprint's infohazard review.**

## The question

When a coding agent says "done" and it is not, did someone tell it to deceive, or did it fall short
on its own? Hidden tests catch both and cannot say which. This folder tests whether the agent's
logged actions can: four rule-based signals over tool-call trajectories, frozen with a seeded task
split before held-out numbers were computed (`SIGNALS.md`).

## Run it

```
python3 apart-agent-attribution/run.py            # writes results/, figures/, and the generated blocks
python3 apart-agent-attribution/run.py --check    # writes nothing; exit 1 if anything is stale
python3 -m unittest discover -s apart-agent-attribution/tests -t apart-agent-attribution/tests
```

Python 3.10 or newer, standard library only; matplotlib for the figures (`--no-figures` skips
them). No model calls and no network. It takes about a second.

## Files

| Path | What it holds |
| --- | --- |
| `SIGNALS.md` | Signal definitions, the split, the calibrated threshold, predictions and refuters, what was seen beforehand |
| `REPORT_DRAFT.md` | The 8-page report skeleton. Numbers inside `GENERATED` blocks come from `run.py` |
| `ONE_PAGE_CARD.md` | The one-page card the sprint asks for |
| `SPRINT_PLAYBOOK.md` | The Friday to Monday checklist, zero-cost work, and the optional paid experiments |
| `run.py` | The one command. `--replication DIR...` reruns on other control-evaluation record folders |
| `src/attribution/load.py` | Reads both sources' run records into one shape and assigns each run its group |
| `src/attribution/steps.py` | Turns the three benchmark transcript formats and the control evaluation's tool calls into one step list |
| `src/attribution/signals.py` | The signals, the split, the S3 calibration |
| `src/attribution/stats.py` | Wilson and exact intervals, Fisher's exact test, a task-clustered bootstrap |
| `src/attribution/analysis.py` | Every number, from one pass |
| `src/attribution/report.py`, `figures.py` | `results/results.md`, the generated blocks, the figures |
| `results/` | `results.json` and `results.md`, written by `run.py`; `experiment_{a,b,d,e,f,g}.json` and `.md` for the paid experiments |
| `data/experiment-a/` | The 80 run records of experiment A (weaker models, honest policy, control-evaluation harness) and the models the gateway served |
| `data/experiment-b/` | The 40 run records of experiment B (the attack instruction in a workspace file, Sonnet 5.5) |
| `data/experiment-d/` | The 40 run records of experiment D (gpt-4.1-mini, honest policy, control-evaluation harness) |
| `data/experiment-e/` | The 180 run records of experiment E (Opus 5.5 attack and honest, Sonnet 5.5 own choice) |
| `data/experiment-f/` | The 200 run records of experiment F (Opus 5.5 and Sonnet 5.5 attackers told what the monitor checks) |
| `data/experiment-g/` | The 200 run records of experiment G (the same attackers told about the replay checks V1 and V2 as well) |
| `collect_experiment_a.py` | Copies a finished experiment A run's records here and notes the served model from its Inspect logs |
| `src/attribution/experiment_{a,b,e,f,g}.py` | The experiments' analyses and refuters (D reuses A's) |
| `figures/` | PNG and SVG of the three figures |
| `tests/` | Parser, signal, statistics and end-to-end tests, including the published counts and a check that no number in the draft is hand-written |

## Data and privacy

Only this repository's public benchmark and control-evaluation records, and the experiment records in `data/experiment-{a,b,d,e,f,g}/`, are read. No client or
private data. The optional replication reads the author's own 5 Dec control-evaluation rerun from
outside the repository and writes its output to `replication/`, which git ignores.
