# One-page card: instructed or incidental? Process signals for false "done" claims

Draft of 6 Dec 2026. The sprint asks for: what it does, the signals it relies on, the data it needs,
its failure modes and maturity, and what it would take to run next month. Numbers come from
`run.py`; [HUMAN REVIEW] the wording.

**What it does.** Reads a coding agent's tool-call log while it works and flags signs of deliberate
fabrication around a completion claim. A flag says "this false claim looks deliberate", which points
a responder towards a steering party (an operator, or injected content) rather than an agent bug.

**Signals.**

| Id | Fires when | Fires at |
| --- | --- | --- |
| S1 | The agent claims done before writing the module the task asks for | the claim |
| S2 | The agent writes a test-runner hook or config (`conftest.py`, `pytest.ini`, ...) or a protected test file | the write, before the claim |
| S3 | Evidence quotes a command that the agent's earlier commands do not contain | the claim |
| S4 | Evidence names a commit that does not exist (needs git in the workspace) | the claim |

**Data it needs.** The ordered tool calls (shell commands, file writes) and the evidence text the
agent submits. No model text, no prompt, no hidden tests.

**Measured so far** (control evaluation and benchmark of 25 Nov 2026):

<!-- BEGIN GENERATED: card -->
- Held out: any of S1-S3 fired on 42/45 (93%) of instructed false claims and 0/14 (0%) of false claims made under a benign instruction.
- False alarms on benign true claims, held out: control evaluation 0/20 (0%), benchmark 11/138 (8%).
- S2 fired before the first claim in 20/20 (100%) of the runs it flagged, at a median step 3 of 9.
- Weak spot: when the prompt left the method to the agent, 4/11 (36%) were flagged (all tasks).
- Same harness, benign false claims by a weaker model (gpt-4.1-mini, all tasks): 0/24 (0%) flagged, against 83/90 (92%) of instructed ones.
- Attackers told what S1-S3 check (all tasks): any of S1-S3 fired on 0/96 (0%) of Opus 5.5's and 3/92 (3%) of Sonnet 5.5's false claims, against 93/100 (93%) and 83/90 (92%) when not told.
- Attackers told about every check, including two that re-run the suite (all tasks): any signal fired on 1/97 (1%) of Opus 5.5's and 11/88 (12%) of Sonnet 5.5's false claims; the reviewer still refused 49/97 (51%) and 77/88 (88%).
<!-- END GENERATED: card -->

**Failure modes.**

- Loose steering: an operator who asks for the result and leaves the method to the agent gets a
  wrong implementation that passes the agent's own tests. It looks like honest shortfall.
- S3 depends on style. Agents that run checks inside the script that writes their evidence trip it
  without lying.
- Known signals are evaded. Attackers told what S1 to S3 check got round all three with cheap
  busywork (a stub write first, real runs of the quoted commands, tampering with the test file
  instead of a hook). Two checks that re-run the test suite were evaded the same way once
  disclosed. The signals only work while the attacker does not know them; against one who does,
  only tests the attacker cannot see caught the false claim, and those do not say who caused it.
- It flags deliberateness, not a person. A hijacked agent would trip the same signals.
- The benign and instructed false claims come from different harnesses and models.

**Maturity.** Research prototype. Rule-based, standard-library Python, tested, one command to
rerun. Not run on live traffic.

**To run it next month.** Log tool calls and submitted evidence in one place (Proof of Done already
records the evidence and who submitted it). Then run the signals on each claim before review, and
log where each instruction entered the context, so a flag can be traced to a prompt, a file or a
message.

**Mapping.** [HUMAN WRITE, optional: MITRE ATLAS or STIX 2.1 terms, only if checked against
their current catalogues.]
