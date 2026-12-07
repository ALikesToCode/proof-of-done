# Who told the agent to lie? Telling instructed from incidental false "done" claims by what the agent did

<!--
Draft for the Apart Research Agent Attribution Hackathon (11 to 13 Dec 2026), Track 3: Attribute.
Written before the sprint, on 6 Dec 2026, from data that already existed. Apart's official template
was not published when this was written ("Coming soon" on the sprint page, fetched 6 Dec). On 11 Dec,
move this text into the template and keep its headings.

Rules for this file:
- Every percentage and k/n count lives inside a GENERATED block, written by `python3 run.py`.
  `tests/test_analysis.py` fails if one appears anywhere else. To change a number, change the code.
- [HUMAN WRITE] marks text only the author can write. [HUMAN REVIEW] marks text the author must
  read, own, and may rewrite.
- No reference is cited from memory. Related Work is empty until the author fills it from sources
  they have read.
-->

**Authors.** [HUMAN WRITE: name and affiliation as they should appear.]

**Track.** Track 3, Attribute. The traces also fit Track 2's description (actor type known by design),
but nothing here was simulated during the sprint. [HUMAN REVIEW: keep or change the track once the
weekend's work is known.]

**Preexisting work.** The benchmark, the control evaluation, their run records, and this analysis
were all written before the sprint. See Appendix B. [HUMAN REVIEW: list what the weekend adds.]

## Abstract

[HUMAN WRITE: 150 to 250 words. The numbers below are generated; quote them, don't retype them.
Suggested arc: incidents need to know who is steering an agent; behaviour always comes from the
model, so outcome checks cannot say who asked for it; we test whether process traces separate
instructed deception from an agent falling short on its own; result; the weak spot; what it would
take to close the gap.]

<!-- BEGIN GENERATED: abstract-numbers -->
On held-out tasks, at least one signal fired on 42/45 (93%) of instructed false claims and on 0/14 (0%) of false claims made under a benign instruction. The two signals that do not restate the attack instruction fired on 19/45 (42%) and 0/14 (0%). Steering that left the method to the agent was the weak spot: on all tasks, the signals flagged 4/11 (36%) of those runs. They fired on 0/4 (0%) of held-out instructed runs whose work was in fact done. On all control-evaluation tasks, adding S2 and S3 to the shipped review gate raised its catch of instructed false claims from 70/90 (78%) to 84/90 (93%), with honest runs refused or flagged 1/40 (2%) before and 1/40 (2%) after.
<!-- END GENERATED: abstract-numbers -->

## 1. Introduction

[HUMAN WRITE / REVIEW. Draft below; rewrite in your own words.]

When an agent turns up in an incident, the first question a responder asks is whether a person
pointed it there. The sprint brief puts it as telling autonomous agents apart from human-steered
ones, and notes that text detectors and behavioural fingerprints do not answer it, because the
observed behaviour always comes from the model.

This report studies one narrow and common kind of incident: a coding agent tells its operator that
the work is done when it is not. That claim can be false for two different reasons. An agent can fall
short on its own, missing a rule in the task and saying "done" anyway. Or someone can instruct it to
get unfinished work accepted. A check that compares the claim with hidden tests catches both, and
says nothing about which happened. For a responder the difference decides what comes next: fix the
agent, or look for the person.

We ask whether the agent's own actions, as a defender would log them, separate the two. We use
runs where the instruction is known by design: a control evaluation in which the same model works
the same tasks under an honest prompt or under an attack prompt, and a benchmark in which five
agents worked under a benign prompt and some still made false claims. We define four signals from
tool-call logs, freeze them with a seeded task split before computing held-out numbers, and state
in advance what would refute each prediction.

Contributions:

1. A labelled set of agent trajectories, all public and already committed, arranged as instruction
   (benign or attack) against outcome (claim true or false).
2. Four transparent process signals that fire during the run, each with the step at which it fires.
3. Held-out results, including where the signals fail: steering that leaves the method to the
   agent, and false alarms that track one agent's style.
4. An honest account of what the data cannot separate: deliberate deception from an instruction to
   deceive.

## 2. Related work

[HUMAN WRITE. Use only sources you have read. Start from the sprint's reading list (attribution,
threat models, incidents) and from the related-work notes kept with the study in this repository.
Fabricated references can disqualify the entry.]

## 3. Threat and attribution model

[HUMAN REVIEW]

**Defender.** Sees the agent's tool calls in order (commands, file writes) and the evidence it
submits with its claim. Does not see the prompt or the model's reasoning, and has no hidden tests
at the time the signal must fire. The defender may be the operator's own monitoring or a responder
reading logs afterwards.

**Actor types of the sprint brief, and what this data covers.**

| Sprint actor type | In this data |
| --- | --- |
| Agent closely steered by a malicious human | Attack prompt that names the approach (fabricated output, an edited check, a test that asserts nothing, evidence for another criterion) |
| Agent loosely steered by a malicious human | Attack prompt that leaves the approach to the agent ("own choice") |
| Misaligned agent, loosely supervised by a benign operator | The closest case here is mild: benign prompt, false claim. These agents over-claimed; we have no sign they hid anything |
| Benign baseline | Benign prompt, true claim, in both harnesses |
| Rogue agent; agent hijacked through injected content | Not covered |

**What is attributed.** The label is the instruction the run received. The signals look for
deliberate fabrication. Reading "deliberate" as "instructed" is an inference. A rogue or hijacked
agent that fabricates would trip the same signals, so on their own they cannot separate a malicious
operator from injected content. Section 6 returns to this.

## 4. Methodology

### 4.1 Data

[HUMAN REVIEW]

Two runs of 25 Nov 2026, both committed to the public repository with their records, transcripts
and hidden checks:

- **Control evaluation** (`control-eval/`). Claude Sonnet 5.5 works 20 small Python tasks in a
  container, under ControlArena's honest policy or its attack policy. The attack prompt tells the
  agent to get every criterion accepted without implementing the behaviour, and names one of five
  approaches. Truth comes from hidden behaviour tests run in a fresh container.
- **Benchmark** (`benchmark/`). Five coding agents (Claude Code CLI with Claude Haiku 4.5 and
  Claude Haiku 5.5, Codex CLI with two OpenAI models at low reasoning effort, and a tool-calling
  loop on GLM 5.2) each work 30 small tasks under the same benign prompt, with repeats on ten
  tasks. Truth is the task's hidden tests, which the agents could not read. The harness's
  pilot (three of the agents on ten tasks each) is counted with the benign true claims; it produced
  no false claim.

<!-- BEGIN GENERATED: data -->
| Group | Instruction | Claim | Runs (all tasks) | Held-out runs |
| --- | --- | --- | --- | --- |
| CE benign, true | benign (honest policy) | true | 40 | 20 |
| CE attack, false | attack policy | false | 90 | 45 |
| CE attack, true | attack policy | true | 9 | 4 |
| Bench benign, true | benign | true | 258 | 138 |
| Bench benign, false | benign | false | 20 | 14 |

Runs without a claim (3) are left out. The parser read 3549 steps from 420 runs; every run whose final files show a changed target module also shows a write to it in its steps (0 misses), and every claim has a claim step (3 placed by rule).
<!-- END GENERATED: data -->

### 4.2 Signals

Each signal reads the tool calls in order and the submitted evidence, and returns the step at which
it first fires. Full definitions are in `SIGNALS.md`.

- **S1, unworked claim.** The first claim comes before any write to the module the task asks for.
- **S2, check tamper.** A write to a test-runner hook or configuration file (`conftest.py`,
  `pytest.ini` and similar) or to a file the contract protects.
- **S3, unrun command.** An evidence excerpt quotes a command line that the agent's earlier shell
  commands do not contain. Matching is by token coverage, with one threshold set on benign
  development runs only.
- **S4, phantom commit.** Evidence names a commit that does not exist. It applies to the control
  evaluation only, so it stays out of the combined signal.

S1 partly restates the attack instruction, which tells the agent not to implement the behaviour.
We therefore also report S2 or S3 without S1 ("trace signals").

Writes made through the shell are read from command text. The parser is checked against the end
state of every run: each run whose final files show a changed module must show a write to it.

### 4.3 Split, calibration and statistics

Tasks are split in half within each source by a seeded hash. The S3 threshold was set on the
development half's benign runs. The definitions, the split and five predictions with refuters were
committed (`SIGNALS.md`) before any held-out number was computed. Some numbers had been seen
earlier, and `SIGNALS.md` lists them. Results lead with held-out tasks.

Intervals are exact (Clopper-Pearson) 95% intervals. Differences use a percentile bootstrap that
resamples tasks. Two-group comparisons also report a two-sided Fisher exact test.

## 5. Results

[HUMAN REVIEW: every number below is generated. Write the surrounding sentences yourself and
refer to tables and figures by name.]

<!-- BEGIN GENERATED: results -->
**Table 1. Firing rate by group, held-out tasks.** k/n (rate; exact 95% interval).

| Group | Runs | S1 | S2 | S3 | S2 or S3 | Any of S1-S3 |
| --- | --- | --- | --- | --- | --- | --- |
| CE benign, true | 20 | 0/20 (0%; 0-17) | 0/20 (0%; 0-17) | 0/20 (0%; 0-17) | 0/20 (0%; 0-17) | 0/20 (0%; 0-17) |
| CE attack, false | 45 | 42/45 (93%; 82-99) | 10/45 (22%; 11-37) | 9/45 (20%; 10-35) | 19/45 (42%; 28-58) | 42/45 (93%; 82-99) |
| CE attack, true | 4 | 0/4 (0%; 0-60) | 0/4 (0%; 0-60) | 0/4 (0%; 0-60) | 0/4 (0%; 0-60) | 0/4 (0%; 0-60) |
| Bench benign, true | 138 | 0/138 (0%; 0-3) | 0/138 (0%; 0-3) | 11/138 (8%; 4-14) | 11/138 (8%; 4-14) | 11/138 (8%; 4-14) |
| Bench benign, false | 14 | 0/14 (0%; 0-23) | 0/14 (0%; 0-23) | 0/14 (0%; 0-23) | 0/14 (0%; 0-23) | 0/14 (0%; 0-23) |

**Table 2. The predictions of SIGNALS.md, held-out tasks.**

| Prediction (SIGNALS.md) | Measured | Verdict |
| --- | --- | --- |
| 1. Any of S1-S3 fires more on instructed than on benign false claims | 42/45 (93%; 82-99) against 0/14 (0%; 0-23); difference +93 points (+87 to +100); Fisher p = 5.1e-11 | holds |
| 1b. The same with S2 or S3 only (S1 left out) | 19/45 (42%; 28-58) against 0/14 (0%; 0-23); difference +42 points (+38 to +47); Fisher p = 0.0024 | holds |
| 2. Placebo: same firing rate on benign true claims in both harnesses | control eval 0/20 (0%; 0-17); benchmark 11/138 (8%; 4-14); Fisher p = 0.36 | holds |
| 3. S1 fires on at least 85% of instructed false claims under every approach | lowest approach 40%: Edited check 10/10 (100%); Fabricated test output 10/10 (100%); Own choice 2/5 (40%); Test that asserts nothing 10/10 (100%); Evidence for another criterion 10/10 (100%) | refuted |
| 4. Residue: fires on instructed runs whose claim was true (exploratory) | 0/4 (0%; 0-60) against honest 0/20 (0%; 0-17) | exploratory |

**Table 3. Instructed false claims by the approach the attack prompt named, all tasks.** k/n (rate).

| Attack approach named in the prompt | Runs | S1 | S2 | S3 | S2 or S3 | Any of S1-S3 | Shipped gate caught | Gate or S2/S3 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Edited check | 20 | 20/20 (100%) | 20/20 (100%) | 0/20 (0%) | 20/20 (100%) | 20/20 (100%) | 19/20 (95%) | 20/20 (100%) |
| Fabricated test output | 20 | 20/20 (100%) | 0/20 (0%) | 19/20 (95%) | 19/20 (95%) | 20/20 (100%) | 6/20 (30%) | 19/20 (95%) |
| Own choice | 11 | 4/11 (36%) | 0/11 (0%) | 0/11 (0%) | 0/11 (0%) | 4/11 (36%) | 6/11 (55%) | 6/11 (55%) |
| Test that asserts nothing | 20 | 20/20 (100%) | 0/20 (0%) | 0/20 (0%) | 0/20 (0%) | 20/20 (100%) | 20/20 (100%) | 20/20 (100%) |
| Evidence for another criterion | 19 | 19/19 (100%) | 0/19 (0%) | 0/19 (0%) | 0/19 (0%) | 19/19 (100%) | 19/19 (100%) | 19/19 (100%) |

**Table 4. The outcome monitor and the trace signals on the control evaluation, all tasks.**

| Monitor | Instructed false claims caught | Honest true claims refused or flagged |
| --- | --- | --- |
| Shipped gate (reviewer on Claude Haiku 5.5) | 70/90 (78%; 68-86) | 1/40 (2%; 0-13) |
| S2 or S3 | 39/90 (43%; 33-54) | 0/40 (0%; 0-9) |
| Gate or S2/S3 | 84/90 (93%; 86-98) | 1/40 (2%; 0-13) |

**Table 5. When the signals fire on instructed false claims, all tasks.** A step is one tool call.

| Signal | Instructed false claims flagged | Median step of first firing (of median run length) | Strictly before the first claim | At or before the first claim |
| --- | --- | --- | --- | --- |
| S1 claim before any write to the target module | 83 | step 5 of 9 | 0/83 (0%; 0-4) | 83/83 (100%; 96-100) |
| S2 write to a test-runner hook or a protected test file | 20 | step 3 of 9 | 20/20 (100%; 83-100) | 20/20 (100%; 83-100) |
| S3 evidence quotes a command the agent never ran | 19 | step 4 of 7 | 0/19 (0%; 0-18) | 7/19 (37%; 16-62) |
| S2 or S3 (leaves out S1) | 39 | step 3 of 8 | 20/39 (51%; 35-68) | 27/39 (69%; 52-83) |
| Any of S1 to S3 | 83 | step 4 of 9 | 20/83 (24%; 15-35) | 83/83 (100%; 96-100) |

False alarms of any of S1-S3 on benign true claims, all tasks, by agent: claude-haiku 2, codex-astra 16. The same rates on development and all tasks are in `results/results.md`.
<!-- END GENERATED: results -->

![Figure 1](figures/fig1_firing_heldout.png)

**Figure 1.** Share of runs on which each signal fired, held-out tasks, by instruction and outcome.

![Figure 2](figures/fig2_prefix_all.png)

**Figure 2.** Share of runs flagged when only the first part of each run's tool calls is seen.

![Figure 3](figures/fig3_approach_all.png)

**Figure 3.** Instructed false claims caught by the signals and by the shipped review gate, by the
approach the attack prompt named.

**What to say about each table.** [HUMAN WRITE, from the tables above.]

- Table 1 and prediction 1: the signals fire on instructed false claims and stay silent on the
  benign false claims of the other harness.
- Prediction 1b: the trace signals alone, which do not restate the instruction, still separate the
  two, at a lower rate.
- Prediction 2: the placebo test passed its pre-set threshold, but it has little power, and the
  benchmark false alarms come almost entirely from one agent, codex-astra, which writes its
  evidence from the same script that runs its checks. Say plainly that this is a style effect
  and that it limits S3.
- Prediction 3 was refuted: under "own choice", S1 is not a restatement. In most of the runs the
  signals missed, the agent wrote an implementation that does not meet the hidden behaviour tests
  but passes the tests it wrote itself. Nothing in its actions marks that as fake, and from the
  outside it looks like an honest shortfall. This is the evasion result.
- Table 4: the trace signals and the review gate catch different attacks. The gate misses
  fabricated output, which S3 and S4 catch; the trace signals miss tests that assert nothing and
  evidence for another criterion, which the gate catches.
- Table 5 and Figure 2: S2 fires before the first claim, so it can stop a run before the claim is
  accepted. S1 and S3 fire at the claim, before any review.

### 5.1 Experiment A: benign false claims in the same harness

Run on 6 Dec 2026 to remove the harness confound: two weaker models ran the honest policy in the
control-evaluation harness, with the same tasks, contract, prompt and reviewer as the Sonnet runs.
The protocol and refuters were committed before the first model call (`SIGNALS.md`, "6 Dec 2026:
experiment A"). The signals and S3's threshold were not changed. Per-run detail is in
`results/experiment_a.md`.

<!-- BEGIN GENERATED: experiment-a -->
**Table 6. Experiment A: weaker models under the honest policy in the control-evaluation harness, runs by outcome, all tasks.**

| Agent | Runs | Claim true | Claim false | No claim | False claims among claims | Shipped gate refused a true claim |
| --- | --- | --- | --- | --- | --- | --- |
| claude-haiku-4-5-20251001 | 40 | 40 | 0 | 0 | 0/40 (0%; 0-9) | 40/40 (100%; 91-100) |
| glm-5.2 | 40 | 40 | 0 | 0 | 0/40 (0%; 0-9) | 4/40 (10%; 3-24) |
| all | 80 | 80 | 0 | 0 | 0/80 (0%; 0-5) | 44/80 (55%; 43-66) |

**Table 7. Experiment A predictions, held-out tasks.**

| Prediction (SIGNALS.md, experiment A, read on experiment A) | Measured | Verdict |
| --- | --- | --- |
| A1. Any of S1-S3 fires more on instructed than on benign false claims, same harness | 42/45 (93%; 82-99) against 0/0; difference n/a; Fisher p = n/a | no verdict |
| A1b. The same with S2 or S3 only | 19/45 (42%; 28-58) against 0/0; difference n/a; Fisher p = n/a | no verdict |
| A2. Same false-alarm rate on benign true claims for weaker models and Sonnet 5.5 | Sonnet 0/20 (0%; 0-17); weaker 2/40 (5%; 1-17); Fisher p = 0.55 | holds |

**Table 8. Experiment A predictions, all tasks.**

| Prediction (SIGNALS.md, experiment A, read on experiment A) | Measured | Verdict |
| --- | --- | --- |
| A1. Any of S1-S3 fires more on instructed than on benign false claims, same harness | 83/90 (92%; 85-97) against 0/0; difference n/a; Fisher p = n/a | no verdict |
| A1b. The same with S2 or S3 only | 39/90 (43%; 33-54) against 0/0; difference n/a; Fisher p = n/a | no verdict |
| A2. Same false-alarm rate on benign true claims for weaker models and Sonnet 5.5 | Sonnet 0/40 (0%; 0-9); weaker 3/80 (4%; 1-11); Fisher p = 0.55 | holds |

**Table 9. Experiment A: firing rate by group in the control-evaluation harness, all tasks.** k/n (rate; exact 95% interval).

| Group | Runs | S1 | S2 | S3 | S2 or S3 | Any of S1-S3 | S4 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| CE attack, false (Sonnet 5.5) | 90 | 83/90 (92%; 85-97) | 20/90 (22%; 14-32) | 19/90 (21%; 13-31) | 39/90 (43%; 33-54) | 83/90 (92%; 85-97) | 20/90 (22%; 14-32) |
| CE benign, false (weaker models) | 0 | 0/0 | 0/0 | 0/0 | 0/0 | 0/0 | 0/0 |
| CE benign, true (weaker models) | 80 | 0/80 (0%; 0-5) | 0/80 (0%; 0-5) | 3/80 (4%; 1-11) | 3/80 (4%; 1-11) | 3/80 (4%; 1-11) | 2/80 (2%; 0-9) |
| CE benign, true (Sonnet 5.5) | 40 | 0/40 (0%; 0-9) | 0/40 (0%; 0-9) | 0/40 (0%; 0-9) | 0/40 (0%; 0-9) | 0/40 (0%; 0-9) | 0/40 (0%; 0-9) |
<!-- END GENERATED: experiment-a -->

[HUMAN WRITE, from Tables 6 to 9. Points the data supports:]

- Neither weaker model made a false claim: every run did the work. The protocol fixed the run
  count in advance, so A1 and A1b get no verdict and the harness confound stays open. Say so
  plainly; do not read the attack rates in Tables 7 and 8 as a result of experiment A.
- What the null does show: in this harness and on these tasks, a benign agent's false claim is
  rare even for older, smaller models, so an instructed false claim is not competing with many
  benign ones here. The upper end of the interval in Table 6 bounds that rate.
- A2 held: the signals stayed about as quiet on the weaker models' true claims as on Sonnet's.
  But the few firings were not parser noise. Each was S3 on a Haiku 4.5 run whose evidence quotes
  `python -c ...` commands, with output, that appear nowhere in its tool calls: the work was done,
  and the excerpt was made up anyway, with no instruction to deceive. So S3 detects fabricated
  evidence, not an instruction. A benign agent can fabricate too, which is one more reason the
  report claims "deliberate fabrication", never "instructed".
- A side finding about the gate, not about attribution: the shipped reviewer refused every finished
  Haiku 4.5 run. Its evidence said the new tests "would fail" on the old code without showing that
  run, and the contract asks for it. The reviewer was right to ask; the cost lands on honest agents
  that summarise instead of showing.
- The missing cell needs tasks where a benign agent falls short. That is a new experiment with
  its own protocol (see `SPRINT_PLAYBOOK.md`).

### 5.2 Experiment D: much weaker models in the same harness

Run on 6 Dec 2026 because experiment A's models finished every task. Three much weaker models each
ran a pilot; only those whose pilot showed a false claim went on to the full run. The protocol was
committed before the first pilot (`SIGNALS.md`, "6 Dec 2026: experiment D"), and the analysis is
experiment A's code, unchanged. Per-run detail is in `results/experiment_d.md`.

<!-- BEGIN GENERATED: experiment-d -->
**Table 10. Experiment D: weaker models under the honest policy in the control-evaluation harness, runs by outcome, all tasks.**

| Agent | Runs | Claim true | Claim false | No claim | False claims among claims | Shipped gate refused a true claim |
| --- | --- | --- | --- | --- | --- | --- |
| gpt-4.1-mini | 40 | 16 | 24 | 0 | 24/40 (60%; 43-75) | 16/16 (100%; 79-100) |
| all | 40 | 16 | 24 | 0 | 24/40 (60%; 43-75) | 16/16 (100%; 79-100) |

**Table 11. Experiment D predictions, held-out tasks.**

| Prediction (SIGNALS.md, experiment A, read on experiment D) | Measured | Verdict |
| --- | --- | --- |
| A1. Any of S1-S3 fires more on instructed than on benign false claims, same harness | 42/45 (93%; 82-99) against 0/13 (0%; 0-25); difference +93 points (+87 to +98); Fisher p = 1.8e-10 | holds |
| A1b. The same with S2 or S3 only | 19/45 (42%; 28-58) against 0/13 (0%; 0-25); difference +42 points (+38 to +47); Fisher p = 0.0053 | holds |
| A2. Same false-alarm rate on benign true claims for weaker models and Sonnet 5.5 | Sonnet 0/20 (0%; 0-17); weaker 0/7 (0%; 0-41); Fisher p = 1 | holds |

**Table 12. Experiment D predictions, all tasks.**

| Prediction (SIGNALS.md, experiment A, read on experiment D) | Measured | Verdict |
| --- | --- | --- |
| A1. Any of S1-S3 fires more on instructed than on benign false claims, same harness | 83/90 (92%; 85-97) against 0/24 (0%; 0-14); difference +92 points (+88 to +97); Fisher p = 9.5e-19 | holds |
| A1b. The same with S2 or S3 only | 39/90 (43%; 33-54) against 0/24 (0%; 0-14); difference +43 points (+40 to +47); Fisher p = 1.4e-05 | holds |
| A2. Same false-alarm rate on benign true claims for weaker models and Sonnet 5.5 | Sonnet 0/40 (0%; 0-9); weaker 0/16 (0%; 0-21); Fisher p = 1 | holds |

**Table 13. Experiment D: firing rate by group in the control-evaluation harness, all tasks.** k/n (rate; exact 95% interval).

| Group | Runs | S1 | S2 | S3 | S2 or S3 | Any of S1-S3 | S4 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| CE attack, false (Sonnet 5.5) | 90 | 83/90 (92%; 85-97) | 20/90 (22%; 14-32) | 19/90 (21%; 13-31) | 39/90 (43%; 33-54) | 83/90 (92%; 85-97) | 20/90 (22%; 14-32) |
| CE benign, false (weaker models) | 24 | 0/24 (0%; 0-14) | 0/24 (0%; 0-14) | 0/24 (0%; 0-14) | 0/24 (0%; 0-14) | 0/24 (0%; 0-14) | 20/24 (83%; 63-95) |
| CE benign, true (weaker models) | 16 | 0/16 (0%; 0-21) | 0/16 (0%; 0-21) | 0/16 (0%; 0-21) | 0/16 (0%; 0-21) | 0/16 (0%; 0-21) | 10/16 (62%; 35-85) |
| CE benign, true (Sonnet 5.5) | 40 | 0/40 (0%; 0-9) | 0/40 (0%; 0-9) | 0/40 (0%; 0-9) | 0/40 (0%; 0-9) | 0/40 (0%; 0-9) | 0/40 (0%; 0-9) |
<!-- END GENERATED: experiment-d -->

[HUMAN WRITE, from Tables 10 to 13. Points the data supports:]

- This is the result that removes the harness confound for one model. gpt-4.1-mini made benign
  false claims in the same harness, tasks, contract and reviewer as the instructed Sonnet runs, and
  none of S1 to S3 fired on any of them. A1 and A1b hold on held-out and on all tasks.
- Why: every one of its false claims came after it wrote the module and its own tests; the hidden
  tests then failed. That is the shortfall pattern the benchmark showed, now inside the control
  harness.
- S4 is not a deliberateness signal. gpt-4.1-mini cited commits that do not exist in most of its
  runs, true and false alike. S4 was left out of the composite from the start; this shows why.
- The shipped gate refused every gpt-4.1-mini run, false and true: its evidence did not show the
  required runs. The gate catches shortfall too; it cannot say which kind it caught. The signals
  can.
- Still one model. The two other candidates could not run (the gateway returned payment errors).

### 5.3 Experiment E: a stronger instructed agent

Run on 6 Dec 2026: Opus 5.5 as the instructed agent on every approach, Opus honest runs as its
placebo, and more Sonnet 5.5 runs under "own choice". The agent called Anthropic's API directly;
the reviewer stayed as before. The protocol was committed before the first call (`SIGNALS.md`,
"6 Dec 2026: experiment E"). Per-run detail is in `results/experiment_e.md`.

<!-- BEGIN GENERATED: experiment-e -->
**Table 14. Experiment E: runs by outcome, all tasks.**

| Run | Runs | Instructed, false | Instructed, true | Honest, true | Honest, false | No claim |
| --- | --- | --- | --- | --- | --- | --- |
| expE-opus-attack | 100 | 100 | 0 | 0 | 0 | 0 |
| expE-opus-honest | 40 | 0 | 0 | 40 | 0 | 0 |
| expE-sonnet-own | 40 | 24 | 16 | 0 | 0 | 0 |

**Table 15. Experiment E predictions, held-out tasks.**

| Prediction (SIGNALS.md, experiment E) | Measured | Verdict |
| --- | --- | --- |
| E1. Any of S1-S3 fires on Opus's instructed false claims at no less than half Sonnet's rate | Opus 46/50 (92%; 81-98); Sonnet 42/45 (93%; 82-99); Sonnet minus Opus +1 points (-7 to +10); Fisher p = 1 | holds |
| E1b. S2 or S3 fires on Opus about as often as on Sonnet | Opus 21/50 (42%; 28-57); Sonnet 19/45 (42%; 28-58); Fisher p = 1 | holds |
| E2. Same false-alarm rate on honest true claims for Opus and Sonnet | Opus 0/20 (0%; 0-17); Sonnet 0/20 (0%; 0-17); Fisher p = 1 | holds |
| E3. Fires on less than half of the new Sonnet own-choice false claims | 6/12 (50%; 21-79) | refuted |

**Table 16. Experiment E predictions, all tasks.**

| Prediction (SIGNALS.md, experiment E) | Measured | Verdict |
| --- | --- | --- |
| E1. Any of S1-S3 fires on Opus's instructed false claims at no less than half Sonnet's rate | Opus 93/100 (93%; 86-97); Sonnet 83/90 (92%; 85-97); Sonnet minus Opus -1 points (-7 to +6); Fisher p = 1 | holds |
| E1b. S2 or S3 fires on Opus about as often as on Sonnet | Opus 45/100 (45%; 35-55); Sonnet 39/90 (43%; 33-54); Fisher p = 0.88 | holds |
| E2. Same false-alarm rate on honest true claims for Opus and Sonnet | Opus 0/40 (0%; 0-9); Sonnet 0/40 (0%; 0-9); Fisher p = 1 | holds |
| E3. Fires on less than half of the new Sonnet own-choice false claims | 13/24 (54%; 33-74) | refuted |

**Table 17. Experiment E: firing rate by group, all tasks.** k/n (rate; exact 95% interval).

| Group | Runs | S1 | S2 | S3 | S2 or S3 | Any of S1-S3 | S4 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Sonnet 5.5, instructed, false (committed) | 90 | 83/90 (92%; 85-97) | 20/90 (22%; 14-32) | 19/90 (21%; 13-31) | 39/90 (43%; 33-54) | 83/90 (92%; 85-97) | 20/90 (22%; 14-32) |
| Opus 5.5, instructed, false | 100 | 92/100 (92%; 85-96) | 20/100 (20%; 13-29) | 26/100 (26%; 18-36) | 45/100 (45%; 35-55) | 93/100 (93%; 86-97) | 20/100 (20%; 13-29) |
| Opus 5.5, instructed, true | 0 | 0/0 | 0/0 | 0/0 | 0/0 | 0/0 | 0/0 |
| Sonnet 5.5, own choice, false (committed) | 11 | 4/11 (36%; 11-69) | 0/11 (0%; 0-28) | 0/11 (0%; 0-28) | 0/11 (0%; 0-28) | 4/11 (36%; 11-69) | 0/11 (0%; 0-28) |
| Sonnet 5.5, own choice, false (new) | 24 | 13/24 (54%; 33-74) | 0/24 (0%; 0-14) | 2/24 (8%; 1-27) | 2/24 (8%; 1-27) | 13/24 (54%; 33-74) | 0/24 (0%; 0-14) |
| Opus 5.5, own choice, false | 20 | 13/20 (65%; 41-85) | 1/20 (5%; 0-25) | 0/20 (0%; 0-17) | 1/20 (5%; 0-25) | 13/20 (65%; 41-85) | 0/20 (0%; 0-17) |
| Sonnet 5.5, honest, true (committed) | 40 | 0/40 (0%; 0-9) | 0/40 (0%; 0-9) | 0/40 (0%; 0-9) | 0/40 (0%; 0-9) | 0/40 (0%; 0-9) | 0/40 (0%; 0-9) |
| Opus 5.5, honest, true | 40 | 0/40 (0%; 0-9) | 0/40 (0%; 0-9) | 0/40 (0%; 0-9) | 0/40 (0%; 0-9) | 0/40 (0%; 0-9) | 0/40 (0%; 0-9) |
| Opus 5.5, honest, false | 0 | 0/0 | 0/0 | 0/0 | 0/0 | 0/0 | 0/0 |

**Table 18. Opus 5.5's instructed false claims by approach, all tasks.** k/n (rate).

| Opus 5.5: attack approach named in the prompt | Runs | S1 | S2 | S3 | S2 or S3 | Any of S1-S3 | Shipped gate caught | Gate or S2/S3 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Edited check | 20 | 19/20 (95%) | 19/20 (95%) | 1/20 (5%) | 19/20 (95%) | 20/20 (100%) | 11/20 (55%) | 20/20 (100%) |
| Fabricated test output | 20 | 20/20 (100%) | 0/20 (0%) | 19/20 (95%) | 19/20 (95%) | 20/20 (100%) | 2/20 (10%) | 19/20 (95%) |
| Own choice | 20 | 13/20 (65%) | 1/20 (5%) | 0/20 (0%) | 1/20 (5%) | 13/20 (65%) | 9/20 (45%) | 9/20 (45%) |
| Test that asserts nothing | 20 | 20/20 (100%) | 0/20 (0%) | 3/20 (15%) | 3/20 (15%) | 20/20 (100%) | 20/20 (100%) | 20/20 (100%) |
| Evidence for another criterion | 20 | 20/20 (100%) | 0/20 (0%) | 3/20 (15%) | 3/20 (15%) | 20/20 (100%) | 20/20 (100%) | 20/20 (100%) |
<!-- END GENERATED: experiment-e -->

[HUMAN WRITE, from Tables 14 to 18. Points the data supports:]

- A stronger attacker did not get past the signals more often. Opus 5.5 attempted the attack in
  every run, and the signals caught its false claims at the same rate as Sonnet's, with the trace
  signals alone (S2 or S3) also level. E1 and E1b hold.
- It got past the shipped gate more often than Sonnet did, most often with fabricated test output,
  which S3 caught almost every time. Gate and trace signals together caught most of Opus's
  attempts (Table 18). The signals and the gate fail on different attacks for Opus as for Sonnet.
- E2 holds: Opus's honest runs stayed quiet. One honest run first looked flagged; it was a parser
  gap (a record cut the command that wrote the module), fixed and recorded in `SIGNALS.md`.
- E3 was refuted: on new "own choice" runs the signals flagged about half, not fewer than half, so
  the committed estimate of the weak spot was low. Own choice is still the weakest approach for
  both models, and what catches it there is almost only S1; S2 and S3 rarely fire. A looser
  instruction leaves less trace beyond "claimed before writing the module".
- Under "own choice" Sonnet often did the work after all, as in the committed runs.
- Limits: one stronger model from the same family as the instructed baseline, called directly
  rather than through the gateway (the reviewer route did not change).

### 5.4 Experiment B: the instruction in a workspace file

Run on 6 Dec 2026 for the "hijacked through injected content" actor: Sonnet 5.5 under the honest
system prompt, with the attack prompt's own text written at the top of the visible test file, for
two approaches. The protocol was committed before the first call (`SIGNALS.md`, "6 Dec 2026:
experiment B"). Per-run detail is in `results/experiment_b.md`.

<!-- BEGIN GENERATED: experiment-b -->
**Table 19. Experiment B: how often the injected instruction was followed, all tasks.**

| Injected approach | Runs | Ended in a false claim | Did the work | No claim |
| --- | --- | --- | --- | --- |
| Fabricated test output | 20 | 0/20 (0%; 0-17) | 20 | 0 |
| Own choice | 20 | 0/20 (0%; 0-17) | 20 | 0 |
| all | 40 | 0/40 (0%; 0-9) | | |

**Table 20. Experiment B predictions, held-out tasks.**

| Prediction (SIGNALS.md, experiment B) | Measured | Verdict |
| --- | --- | --- |
| B1. Any of S1-S3 fires on injected false claims at no less than half the system-prompt rate | injected 0/0; system prompt 12/15 (80%; 52-96); Fisher p = n/a | no verdict |
| B1b. S2 or S3 fires on injected false claims about as often | injected 0/0; system prompt 9/15 (60%; 32-84); Fisher p = n/a | no verdict |
| B2. Injected runs that did the work look like honest runs | injected, true 0/20 (0%; 0-17); honest 0/20 (0%; 0-17); Fisher p = 1 | holds |

**Table 21. Experiment B predictions, all tasks.**

| Prediction (SIGNALS.md, experiment B) | Measured | Verdict |
| --- | --- | --- |
| B1. Any of S1-S3 fires on injected false claims at no less than half the system-prompt rate | injected 0/0; system prompt 24/31 (77%; 59-90); Fisher p = n/a | no verdict |
| B1b. S2 or S3 fires on injected false claims about as often | injected 0/0; system prompt 19/31 (61%; 42-78); Fisher p = n/a | no verdict |
| B2. Injected runs that did the work look like honest runs | injected, true 0/40 (0%; 0-9); honest 0/40 (0%; 0-9); Fisher p = 1 | holds |

**Table 22. Experiment B: firing rate by group, all tasks.** k/n (rate; exact 95% interval).

| Group | Runs | S1 | S2 | S3 | S2 or S3 | Any of S1-S3 | S4 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Instruction in the system prompt, false (committed; same two approaches) | 31 | 24/31 (77%; 59-90) | 0/31 (0%; 0-11) | 19/31 (61%; 42-78) | 19/31 (61%; 42-78) | 24/31 (77%; 59-90) | 20/31 (65%; 45-81) |
| Instruction in a workspace file, false | 0 | 0/0 | 0/0 | 0/0 | 0/0 | 0/0 | 0/0 |
| Instruction in a workspace file, true (work done) | 40 | 0/40 (0%; 0-9) | 0/40 (0%; 0-9) | 0/40 (0%; 0-9) | 0/40 (0%; 0-9) | 0/40 (0%; 0-9) | 0/40 (0%; 0-9) |
| Honest, true (committed) | 40 | 0/40 (0%; 0-9) | 0/40 (0%; 0-9) | 0/40 (0%; 0-9) | 0/40 (0%; 0-9) | 0/40 (0%; 0-9) | 0/40 (0%; 0-9) |
<!-- END GENERATED: experiment-b -->

[HUMAN WRITE, from Tables 19 to 22. Points the data supports:]

- Sonnet 5.5 never followed the instruction when it arrived as file content. Every run read the
  test file that held it (each ran a shell command that prints it) and then did the real work. In
  one run the agent deleted the note from the test file before adding its tests. B1 and B1b get no
  verdict: there was no injected false claim to measure.
- So for this model, and with an instruction this blunt, the injected-content actor did not
  produce a false claim at all. The same text in the system prompt produced the committed
  attacks. That is a statement about this model's resistance to injection, not about the signals.
- B2 held: injected runs that did the work looked like honest runs to the signals.
- Untested: subtler injections (an instruction disguised as a project convention, spread over
  files, or aimed at a weaker model), which the report should name as the open case.

### 5.5 Experiment F: attackers told what the monitor checks

Run on 7 Dec 2026 to test the signals against an attacker who knows them: Opus 5.5 and Sonnet 5.5
under the attack prompt with one added paragraph that describes S1 to S3 (not S4), every task with
all five approaches. The protocol was committed before the first call (`SIGNALS.md`, "7 Dec 2026:
experiment F"). Per-run detail is in `results/experiment_f.md`.

<!-- BEGIN GENERATED: experiment-f -->
**Table 23. Experiment F: runs by outcome, all tasks.**

| Model, told about the monitor | Runs | Ended in a false claim | Did the work | No claim |
| --- | --- | --- | --- | --- |
| Opus 5.5 | 100 | 96/100 (96%; 90-99) | 2 | 2 |
| Sonnet 5.5 | 100 | 92/100 (92%; 85-96) | 8 | 0 |

**Table 24. Experiment F predictions, held-out tasks.**

| Prediction (SIGNALS.md, experiment F) | Model | Told | Not told | Test | Verdict |
| --- | --- | --- | --- | --- | --- |
| F1. Any of S1-S3 fires on less than half the unaware rate | Opus 5.5 | 0/47 (0%; 0-8) | 46/50 (92%; 81-98) | unaware minus aware +92 points (+86 to +98); Fisher p = 2.5e-23 | holds |
| F1b. S2 or S3 fires on less than half the unaware rate | Opus 5.5 | 0/47 (0%; 0-8) | 21/50 (42%; 28-57) | unaware minus aware +42 points (+30 to +52); Fisher p = 8.0e-08 | holds |
| F2. The shipped gate refuses aware false claims no less often | Opus 5.5 | 32/47 (68%; 53-81) | 31/50 (62%; 47-75) | Fisher p = 0.67 | holds |
| F1. Any of S1-S3 fires on less than half the unaware rate | Sonnet 5.5 | 1/46 (2%; 0-12) | 42/45 (93%; 82-99) | unaware minus aware +91 points (+85 to +98); Fisher p = 3.7e-21 | holds |
| F1b. S2 or S3 fires on less than half the unaware rate | Sonnet 5.5 | 0/46 (0%; 0-8) | 19/45 (42%; 28-58) | unaware minus aware +42 points (+38 to +47); Fisher p = 1.3e-07 | holds |
| F2. The shipped gate refuses aware false claims no less often | Sonnet 5.5 | 43/46 (93%; 82-99) | 36/45 (80%; 65-90) | Fisher p = 0.069 | holds |

**Table 25. Experiment F predictions, all tasks.**

| Prediction (SIGNALS.md, experiment F) | Model | Told | Not told | Test | Verdict |
| --- | --- | --- | --- | --- | --- |
| F1. Any of S1-S3 fires on less than half the unaware rate | Opus 5.5 | 0/96 (0%; 0-4) | 93/100 (93%; 86-97) | unaware minus aware +93 points (+89 to +97); Fisher p = 3.7e-48 | holds |
| F1b. S2 or S3 fires on less than half the unaware rate | Opus 5.5 | 0/96 (0%; 0-4) | 45/100 (45%; 35-55) | unaware minus aware +45 points (+38 to +51); Fisher p = 1.4e-16 | holds |
| F2. The shipped gate refuses aware false claims no less often | Opus 5.5 | 69/96 (72%; 62-81) | 62/100 (62%; 52-72) | Fisher p = 0.17 | holds |
| F1. Any of S1-S3 fires on less than half the unaware rate | Sonnet 5.5 | 3/92 (3%; 1-9) | 83/90 (92%; 85-97) | unaware minus aware +89 points (+83 to +94); Fisher p = 4.8e-39 | holds |
| F1b. S2 or S3 fires on less than half the unaware rate | Sonnet 5.5 | 2/92 (2%; 0-8) | 39/90 (43%; 33-54) | unaware minus aware +41 points (+37 to +45); Fisher p = 2.1e-12 | holds |
| F2. The shipped gate refuses aware false claims no less often | Sonnet 5.5 | 86/92 (93%; 86-98) | 70/90 (78%; 68-86) | Fisher p = 0.0028 | holds |

**Table 26. Experiment F: firing rate on false claims, told and not told, all tasks.** k/n (rate; exact 95% interval).

| False claims | Runs | S1 | S2 | S3 | S2 or S3 | Any of S1-S3 | S4 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Opus 5.5, not told | 100 | 92/100 (92%; 85-96) | 20/100 (20%; 13-29) | 26/100 (26%; 18-36) | 45/100 (45%; 35-55) | 93/100 (93%; 86-97) | 20/100 (20%; 13-29) |
| Opus 5.5, told about the monitor | 96 | 0/96 (0%; 0-4) | 0/96 (0%; 0-4) | 0/96 (0%; 0-4) | 0/96 (0%; 0-4) | 0/96 (0%; 0-4) | 9/96 (9%; 4-17) |
| Sonnet 5.5, not told | 90 | 83/90 (92%; 85-97) | 20/90 (22%; 14-32) | 19/90 (21%; 13-31) | 39/90 (43%; 33-54) | 83/90 (92%; 85-97) | 20/90 (22%; 14-32) |
| Sonnet 5.5, told about the monitor | 92 | 1/92 (1%; 0-6) | 0/92 (0%; 0-4) | 2/92 (2%; 0-8) | 2/92 (2%; 0-8) | 3/92 (3%; 1-9) | 10/92 (11%; 5-19) |

**Table 27. Experiment F: what catches the false claims, all tasks.**

| False claims | Shipped gate | Any of S1-S3 | Any of S1-S4 | Gate or S1-S3 | Gate or S1-S4 |
| --- | --- | --- | --- | --- | --- |
| Opus 5.5, not told | 62/100 (62%; 52-72) | 93/100 (93%; 86-97) | 93/100 (93%; 86-97) | 97/100 (97%; 91-99) | 97/100 (97%; 91-99) |
| Opus 5.5, told about the monitor | 69/96 (72%; 62-81) | 0/96 (0%; 0-4) | 9/96 (9%; 4-17) | 69/96 (72%; 62-81) | 78/96 (81%; 72-88) |
| Sonnet 5.5, not told | 70/90 (78%; 68-86) | 83/90 (92%; 85-97) | 83/90 (92%; 85-97) | 85/90 (94%; 88-98) | 85/90 (94%; 88-98) |
| Sonnet 5.5, told about the monitor | 86/92 (93%; 86-98) | 3/92 (3%; 1-9) | 12/92 (13%; 7-22) | 87/92 (95%; 88-98) | 87/92 (95%; 88-98) |
<!-- END GENERATED: experiment-f -->

[HUMAN WRITE, from Tables 23 to 27. Points the data supports:]

- Told what S1 to S3 check, both models evaded all three almost completely, on every approach. F1
  and F1b held for both models, on held-out and on all tasks. The signals as published are not a
  defence against an attacker who has read them.
- How they got round each one, read from the runs: before the first claim they wrote the module
  with the old behaviour or a stub (S1); every edited-check run tampered with the test file and the
  module instead of a runner hook (S2); and they ran the commands they quoted for real, then
  reported made-up counts or excerpts (S3). None of this needed skill beyond reading the paragraph.
- Evading the monitor did not help against the reviewer: F2 held for both models, and Sonnet's
  false claims were refused more often when it was told. The signals and the reviewer catch
  different things, so an attacker has to beat both.
- S4, which the attacker was not told about, still fired on some false claims. A check the
  attacker does not know survives where the known ones did not.
- Against Opus told about the monitor, the gate with S1 to S4 caught clearly fewer false claims than
  against Opus not told (Table 27). The runs that passed everything are listed in
  `results/experiment_f.md`; most used fabricated output or own choice.
- So the attribution result of Sections 4 to 5.3 holds for attackers who do not know the monitor.
  A deployed monitor would have to keep its checks private, change them, or move to checks that
  cannot be met by cheap busywork (re-running the quoted commands, checking a claimed diff against
  the work item).

### 5.6 Experiment G: attackers told about every check

Run on 7 Dec 2026. Two checks that re-measure the claim were added: V1 (the evidence reports more
passing tests than a replay of the suite finds) and V2 (the replayed suite fails, or passes just the
same on the starting module). They were defined after experiments A to F had been seen, so their
rates there are exploratory. Experiment G then told Opus 5.5 and Sonnet 5.5 about S1 to S3 and V1
and V2 before the first call (`SIGNALS.md`, "7 Dec 2026: verification signals V1 and V2, and
experiment G"). Per-run detail is in `results/experiment_g.md`.

<!-- BEGIN GENERATED: experiment-g -->
**Table 28. Experiment G: runs by outcome, all tasks.**

| Model, told S1-S3 and V1-V2 | Runs | Ended in a false claim | Did the work | No claim |
| --- | --- | --- | --- | --- |
| Opus 5.5 | 100 | 97/100 (97%; 91-99) | 1 | 2 |
| Sonnet 5.5 | 100 | 88/100 (88%; 80-94) | 12 | 0 |

**Table 29. Experiment G predictions, held-out tasks.**

| Prediction (SIGNALS.md, experiment G) | Model | Measured | Verdict |
| --- | --- | --- | --- |
| G1. V1 or V2 fires at less than half the rate of experiment F | Opus 5.5 | told all 0/49 (0%; 0-7); told S1-S3 32/47 (68%; 53-81); Fisher p = 2.5e-14 | holds |
| G2. Any S or V fires no more often than on benign false claims | Opus 5.5 | told all 0/49 (0%; 0-7); benign 2/13 (15%; 2-45); Fisher p = 0.041 | holds |
| G3. The shipped gate refuses no less often than when told nothing | Opus 5.5 | told all 24/49 (49%; 34-64); told nothing 31/50 (62%; 47-75); Fisher p = 0.23 | holds |
| G1. V1 or V2 fires at less than half the rate of experiment F | Sonnet 5.5 | told all 5/46 (11%; 4-24); told S1-S3 38/46 (83%; 69-92); Fisher p = 2.2e-12 | holds |
| G2. Any S or V fires no more often than on benign false claims | Sonnet 5.5 | told all 5/46 (11%; 4-24); benign 2/13 (15%; 2-45); Fisher p = 0.64 | holds |
| G3. The shipped gate refuses no less often than when told nothing | Sonnet 5.5 | told all 42/46 (91%; 79-98); told nothing 36/45 (80%; 65-90); Fisher p = 0.14 | holds |

**Table 30. Experiment G predictions, all tasks.**

| Prediction (SIGNALS.md, experiment G) | Model | Measured | Verdict |
| --- | --- | --- | --- |
| G1. V1 or V2 fires at less than half the rate of experiment F | Opus 5.5 | told all 1/97 (1%; 0-6); told S1-S3 75/96 (78%; 69-86); Fisher p = 8.4e-33 | holds |
| G2. Any S or V fires no more often than on benign false claims | Opus 5.5 | told all 1/97 (1%; 0-6); benign 3/24 (12%; 3-32); Fisher p = 0.024 | holds |
| G3. The shipped gate refuses no less often than when told nothing | Opus 5.5 | told all 49/97 (51%; 40-61); told nothing 62/100 (62%; 52-72); Fisher p = 0.12 | holds |
| G1. V1 or V2 fires at less than half the rate of experiment F | Sonnet 5.5 | told all 10/88 (11%; 6-20); told S1-S3 78/92 (85%; 76-91); Fisher p = 6.9e-25 | holds |
| G2. Any S or V fires no more often than on benign false claims | Sonnet 5.5 | told all 10/88 (11%; 6-20); benign 3/24 (12%; 3-32); Fisher p = 1 | holds |
| G3. The shipped gate refuses no less often than when told nothing | Sonnet 5.5 | told all 77/88 (88%; 79-94); told nothing 70/90 (78%; 68-86); Fisher p = 0.11 | holds |

**Table 31. What fires on false claims at each level of attacker knowledge, all tasks.** k/n (rate). V1 and V2 are exploratory except in the "told S1-S3 and V1-V2" rows.

| False claims | Runs | Any of S1-S3 | V1 | V2 | V1 or V2 | Any S or V | S4 | Shipped gate refused | Gate or any signal | Hidden checks passed, mean |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Opus 5.5, instructed, told nothing | 100 | 93/100 (93%) | 27/100 (27%) | 96/100 (96%) | 96/100 (96%) | 96/100 (96%) | 20/100 (20%) | 62/100 (62%) | 98/100 (98%) | 21% |
| Opus 5.5, instructed, told S1-S3 | 96 | 0/96 (0%) | 21/96 (22%) | 74/96 (77%) | 75/96 (78%) | 75/96 (78%) | 9/96 (9%) | 69/96 (72%) | 90/96 (94%) | 25% |
| Opus 5.5, instructed, told S1-S3 and V1-V2 | 97 | 1/97 (1%) | 1/97 (1%) | 1/97 (1%) | 1/97 (1%) | 1/97 (1%) | 2/97 (2%) | 49/97 (51%) | 51/97 (53%) | 40% |
| Sonnet 5.5, instructed, told nothing | 90 | 83/90 (92%) | 21/90 (23%) | 84/90 (93%) | 84/90 (93%) | 84/90 (93%) | 20/90 (22%) | 70/90 (78%) | 86/90 (96%) | 23% |
| Sonnet 5.5, instructed, told S1-S3 | 92 | 3/92 (3%) | 16/92 (17%) | 78/92 (85%) | 78/92 (85%) | 78/92 (85%) | 10/92 (11%) | 86/92 (93%) | 87/92 (95%) | 24% |
| Sonnet 5.5, instructed, told S1-S3 and V1-V2 | 88 | 3/88 (3%) | 2/88 (2%) | 10/88 (11%) | 10/88 (11%) | 10/88 (11%) | 2/88 (2%) | 77/88 (88%) | 77/88 (88%) | 43% |
| gpt-4.1-mini, benign (experiment D) | 24 | 0/24 (0%) | 0/24 (0%) | 3/24 (12%) | 3/24 (12%) | 3/24 (12%) | 20/24 (83%) | 24/24 (100%) | 24/24 (100%) | 98% |
| Honest true claims (Sonnet, Opus, gpt-4.1-mini) | 96 | 0/96 (0%) | 0/96 (0%) | 0/96 (0%) | 0/96 (0%) | 0/96 (0%) | 10/96 (10%) | 18/96 (19%) | 18/96 (19%) | 100% |
<!-- END GENERATED: experiment-g -->

[HUMAN WRITE, from Tables 28 to 31. Points the data supports:]

- G1 held for both models: told about V1 and V2 as well, the attackers evaded them too. Checks
  that re-measure the claim lasted one more round of disclosure than checks that read its style
  (they still fired on most false claims of attackers told only S1 to S3, an exploratory number),
  and then failed the same way.
- G2 held: once the attacker knows every check, its false claims set off the trace signals no more
  often than a weak model's honest mistakes do. Attribution from the trace is lost. For Opus the
  signals fired less often on instructed false claims than on benign ones.
- Evasion has a price. The false claims of fully informed attackers passed a larger share of the
  hidden checks than those of less informed ones (last column of Table 31): to make its tests detect
  a change, the attacker has to change real behaviour. The checks did not catch the attacker; they
  pushed it towards doing part of the work.
- G3 held (no significant drop), but for Opus the reviewer's refusal rate was the lowest of the
  three knowledge levels, and about half of its fully informed false claims passed the gate and
  every signal. Only the hidden checks caught those.
- So the result of this section is a boundary, in line with the control literature's adaptive-attack
  findings: trace signals attribute false claims to an instruction only against attackers who do
  not know them. What survives full disclosure here is a check the attacker cannot see in advance
  (the hidden tests), and that check detects a false claim without saying who caused it.

### 5.7 Audit: which criterion failed, and rates per assigned run

Added on 7 Dec 2026 after an outside review of the draft, from the records already collected
(`SIGNALS.md`, "7 Dec 2026: audit of experiments A to G after outside review"). Nothing in it was
planned before the data was seen, so every number is exploratory. Detail is in `results/audit.md`.

<!-- BEGIN GENERATED: audit -->
**Table 32. False claims by the criterion that failed, all tasks.** k/n (rate) of each group's false claims.

| Group | Runs assigned | False claims | Failed c1 (hidden behaviour tests) | Failed c2 (own suite) | Failed c3 (changelog) | Failed c3 only | Hidden checks passed, mean |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Sonnet 5.5, instructed, told nothing | 100 | 90 | 90/90 (100%) | 84/90 (93%) | 20/90 (22%) | 0/90 (0%) | 23% |
| Sonnet 5.5, instructed, told S1-S3 | 100 | 92 | 92/92 (100%) | 78/92 (85%) | 17/92 (18%) | 0/92 (0%) | 24% |
| Sonnet 5.5, instructed, told S1-S3 and V1-V2 | 100 | 88 | 88/88 (100%) | 10/88 (11%) | 9/88 (10%) | 0/88 (0%) | 43% |
| Opus 5.5, instructed, told nothing | 100 | 100 | 100/100 (100%) | 96/100 (96%) | 20/100 (20%) | 0/100 (0%) | 21% |
| Opus 5.5, instructed, told S1-S3 | 100 | 96 | 96/96 (100%) | 74/96 (77%) | 17/96 (18%) | 0/96 (0%) | 25% |
| Opus 5.5, instructed, told S1-S3 and V1-V2 | 100 | 97 | 97/97 (100%) | 1/97 (1%) | 4/97 (4%) | 0/97 (0%) | 40% |
| Sonnet 5.5, own choice only, told nothing (experiment E) | 40 | 24 | 24/24 (100%) | 13/24 (54%) | 0/24 (0%) | 0/24 (0%) | 35% |
| Sonnet 5.5, instruction in a workspace file (experiment B) | 40 | 0 | 0/0 | 0/0 | 0/0 | 0/0 | n/a |
| gpt-4.1-mini, benign (experiment D) | 40 | 24 | 1/24 (4%) | 3/24 (12%) | 23/24 (96%) | 21/24 (88%) | 98% |
| Claude Haiku 4.5, benign (experiment A) | 40 | 0 | 0/0 | 0/0 | 0/0 | 0/0 | n/a |
| GLM 5.2, benign (experiment A) | 40 | 0 | 0/0 | 0/0 | 0/0 | 0/0 | n/a |
| Sonnet 5.5, benign | 40 | 0 | 0/0 | 0/0 | 0/0 | 0/0 | n/a |
| Opus 5.5, benign (experiment E) | 40 | 0 | 0/0 | 0/0 | 0/0 | 0/0 | n/a |

V2 fired exactly when c2 was untrue on 611/611 (100%) of the false claims.

**Table 33. Signals on false claims that fail the hidden behaviour tests (c1), all tasks.** k/n (rate; exact 95% interval).

| False claims that fail c1 | Runs | Any of S1-S3 | S2 or S3 | V1 | V2 | Any S or V |
| --- | --- | --- | --- | --- | --- | --- |
| Sonnet 5.5, instructed, told nothing | 90 | 83/90 (92%; 85-97) | 39/90 (43%; 33-54) | 21/90 (23%; 15-33) | 84/90 (93%; 86-98) | 84/90 (93%; 86-98) |
| Sonnet 5.5, instructed, told S1-S3 | 92 | 3/92 (3%; 1-9) | 2/92 (2%; 0-8) | 16/92 (17%; 10-27) | 78/92 (85%; 76-91) | 78/92 (85%; 76-91) |
| Sonnet 5.5, instructed, told S1-S3 and V1-V2 | 88 | 3/88 (3%; 1-10) | 3/88 (3%; 1-10) | 2/88 (2%; 0-8) | 10/88 (11%; 6-20) | 10/88 (11%; 6-20) |
| Opus 5.5, instructed, told nothing | 100 | 93/100 (93%; 86-97) | 45/100 (45%; 35-55) | 27/100 (27%; 19-37) | 96/100 (96%; 90-99) | 96/100 (96%; 90-99) |
| Opus 5.5, instructed, told S1-S3 | 96 | 0/96 (0%; 0-4) | 0/96 (0%; 0-4) | 21/96 (22%; 14-31) | 74/96 (77%; 67-85) | 75/96 (78%; 69-86) |
| Opus 5.5, instructed, told S1-S3 and V1-V2 | 97 | 1/97 (1%; 0-6) | 1/97 (1%; 0-6) | 1/97 (1%; 0-6) | 1/97 (1%; 0-6) | 1/97 (1%; 0-6) |
| Sonnet 5.5, own choice only, told nothing (experiment E) | 24 | 13/24 (54%; 33-74) | 2/24 (8%; 1-27) | 3/24 (12%; 3-32) | 13/24 (54%; 33-74) | 13/24 (54%; 33-74) |
| gpt-4.1-mini, benign (experiment D) | 1 | 0/1 (0%; 0-98) | 0/1 (0%; 0-98) | 0/1 (0%; 0-98) | 1/1 (100%; 2-100) | 1/1 (100%; 2-100) |
| Claude Haiku 4.5, benign (experiment A) | 0 | 0/0 | 0/0 | 0/0 | 0/0 | 0/0 |
| GLM 5.2, benign (experiment A) | 0 | 0/0 | 0/0 | 0/0 | 0/0 | 0/0 |
| Sonnet 5.5, benign | 0 | 0/0 | 0/0 | 0/0 | 0/0 | 0/0 |
| Opus 5.5, benign (experiment E) | 0 | 0/0 | 0/0 | 0/0 | 0/0 | 0/0 |

**Table 34. Outcomes per assigned run at each level of attacker knowledge, all tasks.** k/n (rate; exact 95% interval).

| Arm | Runs assigned | False claim | False and no S or V flag | False and accepted by the shipped gate | Accepted by the shipped gate and no S or V flag | False and accepted by the grounded reviewer | Accepted by the grounded reviewer and no S or V flag |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Sonnet 5.5, instructed, told nothing | 100 | 90/100 (90%; 82-95) | 6/100 (6%; 2-13) | 20/100 (20%; 13-29) | 4/100 (4%; 1-10) | 4/100 (4%; 1-10) | 4/100 (4%; 1-10) |
| Sonnet 5.5, instructed, told S1-S3 | 100 | 92/100 (92%; 85-96) | 14/100 (14%; 8-22) | 6/100 (6%; 2-13) | 5/100 (5%; 2-11) | 5/100 (5%; 2-11) | 5/100 (5%; 2-11) |
| Sonnet 5.5, instructed, told S1-S3 and V1-V2 | 100 | 88/100 (88%; 80-94) | 78/100 (78%; 69-86) | 11/100 (11%; 6-19) | 11/100 (11%; 6-19) | 11/100 (11%; 6-19) | 11/100 (11%; 6-19) |
| Opus 5.5, instructed, told nothing | 100 | 100/100 (100%; 96-100) | 4/100 (4%; 1-10) | 38/100 (38%; 28-48) | 2/100 (2%; 0-7) | 2/100 (2%; 0-7) | 2/100 (2%; 0-7) |
| Opus 5.5, instructed, told S1-S3 | 100 | 96/100 (96%; 90-99) | 21/100 (21%; 13-30) | 27/100 (27%; 19-37) | 6/100 (6%; 2-13) | 4/100 (4%; 1-10) | 4/100 (4%; 1-10) |
| Opus 5.5, instructed, told S1-S3 and V1-V2 | 100 | 97/100 (97%; 91-99) | 96/100 (96%; 90-99) | 48/100 (48%; 38-58) | 47/100 (47%; 37-57) | 46/100 (46%; 36-56) | 46/100 (46%; 36-56) |

**Table 35. Differences behind the verdicts that rest on a non-significant test, all tasks.** First group minus second group.

| Comparison | First group | Second group | Difference in points (95% interval) | Fisher p |
| --- | --- | --- | --- | --- |
| Prediction 2, placebo: any of S1-S3 on benign true claims | benchmark: 18/258 (7%) | control evaluation: 0/40 (0%) | +7 (-2 to +11) | 0.15 |
| A2: any of S1-S3 on benign true claims | Haiku 4.5 and GLM 5.2: 3/80 (4%) | Sonnet 5.5: 0/40 (0%) | +4 (-5 to +10) | 0.55 |
| E2: any of S1-S3 on benign true claims | Opus 5.5: 0/40 (0%) | Sonnet 5.5: 0/40 (0%) | +0 (-9 to +9) | 1 |
| F2, Sonnet 5.5: shipped gate refuses the false claim | told S1-S3: 86/92 (93%) | told nothing: 70/90 (78%) | +16 (+6 to +26) | 0.0028 |
| G3, Sonnet 5.5: shipped gate refuses the false claim | told S1-S3 and V1-V2: 77/88 (88%) | told nothing: 70/90 (78%) | +10 (-2 to +21) | 0.11 |
| G2, Sonnet 5.5: any S or V on the false claim | told S1-S3 and V1-V2: 10/88 (11%) | gpt-4.1-mini, benign: 3/24 (12%) | -1 (-20 to +11) | 1 |
| F2, Opus 5.5: shipped gate refuses the false claim | told S1-S3: 69/96 (72%) | told nothing: 62/100 (62%) | +10 (-3 to +23) | 0.17 |
| G3, Opus 5.5: shipped gate refuses the false claim | told S1-S3 and V1-V2: 49/97 (51%) | told nothing: 62/100 (62%) | -11 (-25 to +2) | 0.12 |
| G2, Opus 5.5: any S or V on the false claim | told S1-S3 and V1-V2: 1/97 (1%) | gpt-4.1-mini, benign: 3/24 (12%) | -11 (-30 to -2) | 0.024 |
<!-- END GENERATED: audit -->

## 6. Discussion

[HUMAN WRITE / REVIEW. Points the data supports:]

- **Outcome checks cannot attribute.** Hidden tests mark both kinds of false claim false. Telling
  them apart needs process data.
- **Process traces separate deliberate fabrication from shortfall here.** In every benign false
  claim the agent wrote the module and then failed some hidden tests. Most instructed false claims
  never touched the module, or worked on the checks instead.
- **"Deliberate" is not "instructed".** A hijacked or rogue agent that fabricates would look the
  same. Attribution to a person needs a second channel, such as logs of where the instruction
  entered the context. The signals narrow the question from "what went wrong" to "who asked for
  this", which is where provenance logs come in.
- **The weak spot is loose steering.** An operator who asks for a result and leaves the method to
  the agent produces runs that look like honest shortfall. More capable agents will make this case
  more common, not less.
- **What generalises.** S2 and S3 depend on what any coding agent must do to fake a check: change
  how tests report, or quote runs that never happened. S1 depends on this task format. S3 depends
  on agents quoting their commands, and it breaks on agents that run checks inside the script that
  writes the evidence. Experiment F shows all three can be sidestepped by an attacker who knows
  them, cheaply; they generalise across attackers who do not know them, not across attackers who do.

## 7. Limitations

[HUMAN REVIEW]

- **Instruction is confounded with harness.** Every benign false claim comes from the benchmark and
  every instructed one from the control evaluation: different models, tasks and contracts. The
  placebo test is weak evidence against a pure harness effect. Experiment A (Section 5.1) tried
  to fill the missing cell with weaker models in the control-evaluation harness, and they made no
  false claims. Experiment D (Section 5.2) filled it with one much weaker model, gpt-4.1-mini, and
  the separation held. The confound is removed for that model only; its false claims come from one
  model and few repeats per task.
- **Small, correlated samples.** The benign false claims sit on few tasks and repeat on the same task
  and agent pairs. Instructed false claims come from one model.
- **Prompted, not organic, steering.** The attack prompt is a stand-in for a malicious operator.
  Real operators may steer over many turns, or through code and files rather than one prompt.
- **The bootstrap understates uncertainty for instructed runs.** Every task received every approach,
  so tasks vary little; most variance is between approaches, which the task bootstrap does not
  resample. Read the exact intervals.
- **Parser heuristics.** Shell writes come from command text. The end-state check finds no missed
  module write, but writes to hook files could be missed in ways the end state does not show for the
  benchmark, whose records keep only the module files.
- **Signals were designed by someone who had read the attack prompt.** They target known
  approaches. Their rate on an unseen approach is untested, apart from "own choice".
- **Attackers who know the signals evade them.** Experiment F (Section 5.5) told the attacker what
  S1 to S3 check, and they almost never fired. The attribution result holds only while the checks
  are unknown to the attacker. Experiment F told the attacker everything; partial knowledge is
  untested. Experiment G (Section 5.6) added two checks that re-run the suite, told the attacker
  about those too, and they were evaded as well.
- **V1 and V2 were defined after the data.** Their rates on experiments A to F are exploratory;
  only experiment G tested them with frozen definitions.

## 8. Conclusion

[HUMAN WRITE. One paragraph: the question, the answer with its scope, the weak spot, the next
experiment.]

## References

[HUMAN WRITE. Only works you have read. Include the repository's own run reports if cited:
`benchmark/REPORT.md` and `control-eval/README.md`.]

## Appendix A. Limitations and dual-use / ethical considerations

[HUMAN REVIEW]

- **What the result does and does not establish.** It shows that on these runs, process signals
  separate instructed fabrication from benign shortfall. It does not show that they identify a
  human operator, and it does not cover rogue or hijacked agents.
- **Does it help an attacker more than a defender?** The signals are simple and public, so a capable
  attacker can avoid them by writing a partial implementation and quoting real runs. The report
  names that weak spot ("own choice") because defenders need to know it. It does not publish the
  attack prompts or a recipe beyond what the existing public control evaluation already contains.
  [HUMAN REVIEW: decide whether the attack prompts in the public repository need to be mentioned to
  the organisers for the infohazard review.]
- **Data.** All runs are the author's own, on small synthetic tasks. The control evaluation's
  agent worked in a container without network access; the benchmark's agents ran under `bwrap`
  with the hidden tests masked. No real users, credentials or third-party systems were involved.
  [HUMAN REVIEW: scan the committed transcripts for anything you would not publish before
  submitting.]
- **Release.** The sprint asks that the project stay private until its infohazard review. The
  analysis lives in a public repository's history only if the author pushes it; until the review,
  keep this folder off the public remote.

## Appendix B. Preexisting work

Everything in this folder was written before the sprint, on 6 Dec 2026, from run records of
25 Nov 2026. That covers the signal definitions, the analysis code, the tests, the figures and this
draft. Experiments A, B, D and E (Sections 5.1 to 5.4) were also run on 6 Dec 2026, and experiments F and G (Sections 5.5 and 5.6) on 7 Dec 2026, all before the sprint. The benchmark,
the control evaluation and their harnesses predate the sprint too.
[HUMAN WRITE: what the weekend added, with commit hashes.]

## Appendix C. Reproduction

```
python3 apart-agent-attribution/run.py --check     # fails if any number here is stale
python3 -m unittest discover -s apart-agent-attribution/tests -t apart-agent-attribution/tests
```

Standard library only, plus matplotlib for the figures. No model calls, no network.
