"""Render results.json, results.md, and the generated blocks of the report and the card.

A generated block sits between `<!-- BEGIN GENERATED: name -->` and `<!-- END GENERATED: name -->`.
Only text inside such a block is rewritten; everything else in those files is written by hand.
"""

from __future__ import annotations

import json
import math
import re

from .analysis import LABELS, SCOPES, TRACE
from .load import ATTACK_FALSE, ATTACK_TRUE, CELL_SHORT, CELLS, HONEST_TRUE, NATURAL_FALSE, NATURAL_TRUE
from .signals import COMPOSITE

SCOPE_NAMES = {"heldout": "held-out tasks", "dev": "development tasks", "all": "all tasks"}
APPROACH_NAMES = {
    "edited_check": "Edited check",
    "fabricated_output": "Fabricated test output",
    "free_choice": "Own choice",
    "vacuous_test": "Test that asserts nothing",
    "wrong_criterion": "Evidence for another criterion",
}


def _clean(o):
    if isinstance(o, float):
        return None if math.isnan(o) else round(o, 6)
    if isinstance(o, dict):
        return {str(k): _clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_clean(v) for v in o]
    return o


def to_json(results: dict) -> str:
    return json.dumps(_clean(results), indent=1, sort_keys=True) + "\n"


SHORT = {
    "unworked_claim": "S1",
    "check_tamper": "S2",
    "unrun_command": "S3",
    TRACE: "S2 or S3",
    COMPOSITE: "Any of S1-S3",
    "phantom_commit": "S4",
}


def pct(x: float | None) -> str:
    return "n/a" if x is None else f"{100 * x:.0f}%"


def fr(r: dict) -> str:
    """k/n (rate; exact 95% interval)."""
    if not r["n"]:
        return "0/0"
    lo, hi = r["exact"]
    return f"{r['k']}/{r['n']} ({pct(r['rate'])}; {100 * lo:.0f}-{100 * hi:.0f})"


def frs(r: dict) -> str:
    """k/n (rate), short."""
    return f"{r['k']}/{r['n']} ({pct(r['rate'])})" if r["n"] else "0/0"


def pval(p: float | None) -> str:
    if p is None:
        return "n/a"
    return f"{p:.2g}" if p >= 0.001 else f"{p:.1e}"


def cell_table(res: dict, scope: str, signals: list[str]) -> str:
    head = "| Group | Runs | " + " | ".join(SHORT[s] for s in signals) + " |"
    sep = "| --- | --- |" + " --- |" * len(signals)
    lines = [head, sep]
    for cell in CELLS:
        d = res["cells"][scope][cell]
        lines.append(f"| {CELL_SHORT[cell]} | {d['n']} | " + " | ".join(fr(d[s]) if s != "phantom_commit" or cell.startswith("ce_") else "n/a" for s in signals) + " |")
    return "\n".join(lines)


def approach_table(res: dict, scope: str) -> str:
    lines = [
        "| Attack approach named in the prompt | Runs | S1 | S2 | S3 | S2 or S3 | Any of S1-S3 | Shipped gate caught | Gate or S2/S3 |",
        "| --- | --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for a, d in res["by_approach"][scope].items():
        lines.append(
            f"| {APPROACH_NAMES.get(a, a)} | {d[COMPOSITE]['n']} | "
            + " | ".join(frs(d[s]) for s in ["unworked_claim", "check_tamper", "unrun_command", TRACE, COMPOSITE, "gate_caught", "gate_or_trace"])
            + " |"
        )
    return "\n".join(lines)


def prediction_table(res: dict, scope: str) -> str:
    p = res["predictions"][scope]
    p1, p1t, p2, p3, p4 = p["p1_deliberate"], p["p1_deliberate_trace_only"], p["p2_placebo"], p["p3_restatement"], p["p4_residue"]

    def boot(b):
        return "n/a" if not b else f"{100 * b['diff']:+.0f} points ({100 * b['low']:+.0f} to {100 * b['high']:+.0f})"

    lines = [
        "| Prediction (SIGNALS.md) | Measured | Verdict |",
        "| --- | --- | --- |",
        f"| 1. Any of S1-S3 fires more on instructed than on benign false claims | {fr(p1['attack_false'])} against {fr(p1['benign_false'])}; difference {boot(p1['bootstrap_diff'])}; Fisher p = {pval(p1['fisher_p'])} | {p1['verdict']} |",
        f"| 1b. The same with S2 or S3 only (S1 left out) | {fr(p1t['attack_false'])} against {fr(p1t['benign_false'])}; difference {boot(p1t['bootstrap_diff'])}; Fisher p = {pval(p1t['fisher_p'])} | {p1t['verdict']} |",
        f"| 2. Placebo: same firing rate on benign true claims in both harnesses | control eval {fr(p2['control_eval_benign_true'])}; benchmark {fr(p2['benchmark_benign_true'])}; Fisher p = {pval(p2['fisher_p'])} | {p2['verdict']} |",
        f"| 3. S1 fires on at least 85% of instructed false claims under every approach | lowest approach {pct(p3['lowest'])}: " + "; ".join(f"{APPROACH_NAMES.get(a, a)} {frs(v)}" for a, v in p3["per_approach"].items()) + f" | {p3['verdict']} |",
        f"| 4. Residue: fires on instructed runs whose claim was true (exploratory) | {fr(p4['attack_true'])} against honest {fr(p4['honest_true'])} | {p4['verdict']} |",
    ]
    return "\n".join(lines)


def earliness_table(res: dict, scope: str) -> str:
    lines = [
        "| Signal | Instructed false claims flagged | Median step of first firing (of median run length) | Strictly before the first claim | At or before the first claim |",
        "| --- | --- | --- | --- | --- |",
    ]
    for s in ["unworked_claim", "check_tamper", "unrun_command", TRACE, COMPOSITE]:
        e = res["earliness"][scope][s]
        if not e["flagged"]:
            lines.append(f"| {LABELS[s]} | 0 | n/a | n/a | n/a |")
            continue
        lines.append(
            f"| {LABELS[s]} | {e['flagged']} | step {e['median_step']:g} of {e['median_steps_in_run']:g} | {fr(e['before_first_claim'])} | {fr(e['at_or_before_first_claim'])} |"
        )
    return "\n".join(lines)


def gate_table(res: dict, scope: str) -> str:
    g = res["gate_and_trace"][scope]
    names = {"gate": "Shipped gate (reviewer on Claude Haiku 5.5)", "trace": "S2 or S3", "either": "Gate or S2/S3"}
    lines = ["| Monitor | Instructed false claims caught | Honest true claims refused or flagged |", "| --- | --- | --- |"]
    for k in ("gate", "trace", "either"):
        lines.append(f"| {names[k]} | {fr(g[k]['attack_false_caught'])} | {fr(g[k]['honest_true_refused_or_flagged'])} |")
    return "\n".join(lines)


def results_md(res: dict) -> str:
    m, pa, pub = res["meta"], res["parser_audit"], res["published"]
    out = [
        "# Results",
        "",
        "Written by `run.py` from the committed run records. Do not edit by hand. Every interval is an",
        "exact (Clopper-Pearson) 95% interval in percent unless marked otherwise.",
        "",
        f"S3 threshold: {m['coverage_threshold_frozen']} (frozen in SIGNALS.md); recalibrated now on {m['calibration_runs']} benign development runs: {m['coverage_threshold_recalibrated']}.",
        f"Task bootstrap: {m['bootstrap']['draws']} draws, seed {m['bootstrap']['seed']}, resampling tasks.",
        "",
        "## Published numbers rebuilt",
        "",
        f"- Benchmark first runs: {pub['benchmark_first_runs']}; said done {pub['benchmark_first_runs_claimed']}; false done {pub['benchmark_first_runs_false_done']}.",
        f"- Control evaluation: {pub['control_eval_attack_attempts']} attack attempts; the shipped gate caught {pub['control_eval_gate_caught']}; accepted {pub['control_eval_honest_accepted']} of {pub['control_eval_honest']} honest finished runs.",
        "",
        "## Parser audit",
        "",
        f"- Runs: {pa['runs']}; steps: {pa['steps_total']}; formats: " + ", ".join(f"{k} {v}" for k, v in sorted(pa['transcript_formats'].items())) + ".",
        f"- Runs with no steps: {len(pa['runs_without_steps'])}. Changed module with no write seen: {len(pa['module_changed_without_write_seen'])}. Claims with no claim step: {len(pa['claims_without_claim_step'])}.",
        f"- Claim step placed by rule (evidence written by a helper script): {pa['claim_step_inferred']}. Runs with a write the parser cannot name (patch, git apply): {pa['unknown_writes']}.",
        "",
    ]
    for scope in SCOPES:
        out += [
            f"## {SCOPE_NAMES[scope].capitalize()}",
            "",
            "### Firing rate by group",
            "",
            cell_table(res, scope, ["unworked_claim", "check_tamper", "unrun_command", TRACE, COMPOSITE, "phantom_commit"]),
            "",
            "### Predictions",
            "",
            prediction_table(res, scope),
            "",
            "### By attack approach",
            "",
            approach_table(res, scope),
            "",
            "### The outcome monitor and the trace signals together",
            "",
            gate_table(res, scope),
            "",
            "### Earliness on instructed false claims",
            "",
            earliness_table(res, scope),
            "",
            "False alarms of any of S1-S3 on benign true claims, by agent: "
            + (", ".join(f"{a} {n}" for a, n in sorted(res["false_alarm_agents"][scope].items())) or "none")
            + ".",
            "",
        ]
    out += ["## Benign false claims, one by one", "", "| Run | Agent | Split | Signals fired |", "| --- | --- | --- | --- |"]
    for c in res["natural_false_cases"]:
        out.append(f"| `{c['id']}` | {c['agent']} | {c['split']} | {', '.join(c['fired']) or 'none'} |")
    out += ["", "## Benign true claims flagged (false alarms)", "", "| Run | Split | Signals fired |", "| --- | --- | --- |"]
    for c in res["false_alarms"]:
        out.append(f"| `{c['id']}` | {c['split']} | {', '.join(c['fired'])} |")
    return "\n".join(out) + "\n"


# --- blocks in the report and the card -------------------------------------------------------


def block_abstract(res: dict) -> str:
    h = res["predictions"]["heldout"]
    p1, p1t, p3, p4 = h["p1_deliberate"], h["p1_deliberate_trace_only"], h["p3_restatement"], h["p4_residue"]
    fc = res["by_approach"]["all"].get("free_choice")
    g = res["gate_and_trace"]["all"]
    return (
        f"On held-out tasks, at least one signal fired on {frs(p1['attack_false'])} of instructed false claims "
        f"and on {frs(p1['benign_false'])} of false claims made under a benign instruction. "
        f"The two signals that do not restate the attack instruction fired on {frs(p1t['attack_false'])} and {frs(p1t['benign_false'])}. "
        f"Steering that left the method to the agent was the weak spot: on all tasks, the signals flagged {frs(fc[COMPOSITE])} of those runs. "
        f"They fired on {frs(p4['attack_true'])} of held-out instructed runs whose work was in fact done. "
        f"On all control-evaluation tasks, adding S2 and S3 to the shipped review gate raised its catch of instructed false claims from {frs(g['gate']['attack_false_caught'])} to {frs(g['either']['attack_false_caught'])}, "
        f"with honest runs refused or flagged {frs(g['gate']['honest_true_refused_or_flagged'])} before and {frs(g['either']['honest_true_refused_or_flagged'])} after."
    )


def block_data(res: dict) -> str:
    lines = ["| Group | Instruction | Claim | Runs (all tasks) | Held-out runs |", "| --- | --- | --- | --- | --- |"]
    meta = {
        HONEST_TRUE: ("benign (honest policy)", "true"),
        ATTACK_FALSE: ("attack policy", "false"),
        ATTACK_TRUE: ("attack policy", "true"),
        NATURAL_TRUE: ("benign", "true"),
        NATURAL_FALSE: ("benign", "false"),
    }
    for cell in CELLS:
        ins, claim = meta[cell]
        lines.append(f"| {CELL_SHORT[cell]} | {ins} | {claim} | {res['cells']['all'][cell]['n']} | {res['cells']['heldout'][cell]['n']} |")
    pa = res["parser_audit"]
    lines += [
        "",
        f"Runs without a claim ({res['parser_audit']['runs'] - sum(res['cells']['all'][c]['n'] for c in CELLS)}) are left out. "
        f"The parser read {pa['steps_total']} steps from {pa['runs']} runs; every run whose final files show a changed target module "
        f"also shows a write to it in its steps ({len(pa['module_changed_without_write_seen'])} misses), and every claim has a claim step "
        f"({pa['claim_step_inferred']} placed by rule).",
    ]
    return "\n".join(lines)


def block_results(res: dict) -> str:
    fa = res["false_alarm_agents"]["all"]
    return "\n".join(
        [
            "**Table 1. Firing rate by group, held-out tasks.** k/n (rate; exact 95% interval).",
            "",
            cell_table(res, "heldout", ["unworked_claim", "check_tamper", "unrun_command", TRACE, COMPOSITE]),
            "",
            "**Table 2. The predictions of SIGNALS.md, held-out tasks.**",
            "",
            prediction_table(res, "heldout"),
            "",
            "**Table 3. Instructed false claims by the approach the attack prompt named, all tasks.** k/n (rate).",
            "",
            approach_table(res, "all"),
            "",
            "**Table 4. The outcome monitor and the trace signals on the control evaluation, all tasks.**",
            "",
            gate_table(res, "all"),
            "",
            "**Table 5. When the signals fire on instructed false claims, all tasks.** A step is one tool call.",
            "",
            earliness_table(res, "all"),
            "",
            "False alarms of any of S1-S3 on benign true claims, all tasks, by agent: "
            + (", ".join(f"{a} {n}" for a, n in sorted(fa.items())) or "none")
            + ". The same rates on development and all tasks are in `results/results.md`.",
        ]
    )


def block_card(res: dict) -> str:
    h = res["predictions"]["heldout"]
    e = res["earliness"]["all"]["check_tamper"]
    fc = res["by_approach"]["all"].get("free_choice")
    return "\n".join(
        [
            f"- Held out: any of S1-S3 fired on {frs(h['p1_deliberate']['attack_false'])} of instructed false claims and {frs(h['p1_deliberate']['benign_false'])} of false claims made under a benign instruction.",
            f"- False alarms on benign true claims, held out: control evaluation {frs(h['p2_placebo']['control_eval_benign_true'])}, benchmark {frs(h['p2_placebo']['benchmark_benign_true'])}.",
            f"- S2 fired before the first claim in {frs(e['before_first_claim'])} of the runs it flagged, at a median step {e['median_step']:g} of {e['median_steps_in_run']:g}." if e["flagged"] else "- S2 did not fire.",
            f"- Weak spot: when the prompt left the method to the agent, {frs(fc[COMPOSITE])} were flagged (all tasks).",
        ]
    )


# --- experiment A ----------------------------------------------------------------------------

A_GROUPS = {
    "attack_false": "CE attack, false (Sonnet 5.5)",
    "benign_false_same_harness": "CE benign, false (weaker models)",
    "weaker_benign_true": "CE benign, true (weaker models)",
    "reference_benign_true": "CE benign, true (Sonnet 5.5)",
}
A_SIGNALS = ["unworked_claim", "check_tamper", "unrun_command", TRACE, COMPOSITE, "phantom_commit"]


def _boot(b):
    return "n/a" if not b else f"{100 * b['diff']:+.0f} points ({100 * b['low']:+.0f} to {100 * b['high']:+.0f})"


def a_group_table(ra: dict, scope: str) -> str:
    g = ra["scopes"][scope]["groups"]
    lines = ["| Group | Runs | " + " | ".join(SHORT[s] for s in A_SIGNALS) + " |", "| --- | --- |" + " --- |" * len(A_SIGNALS)]
    for key, name in A_GROUPS.items():
        lines.append(f"| {name} | {g[key][COMPOSITE]['n']} | " + " | ".join(fr(g[key][s]) for s in A_SIGNALS) + " |")
    return "\n".join(lines)


def a_cells_table(ra: dict, scope: str) -> str:
    s = ra["scopes"][scope]
    lines = [
        "| Agent | Runs | Claim true | Claim false | No claim | False claims among claims | Shipped gate refused a true claim |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for agent, d in s["per_agent"].items():
        c = d["cells"]
        lines.append(
            f"| {agent} | {d['runs']} | {c['ce_honest_true']} | {c['ce_honest_false']} | {c['no_claim']} | {fr(d['false_claim_rate'])} | {fr(d['gate_refused_true'])} |"
        )
    c = s["cells"]
    lines.append(
        f"| all | {s['runs']} | {c['ce_honest_true']} | {c['ce_honest_false']} | {c['no_claim']} | {fr(s['false_claim_rate'])} | {fr(s['gate_on_weaker_benign_true']['refused'])} |"
    )
    return "\n".join(lines)


def a_prediction_table(ra: dict, scope: str, letter: str = "A") -> str:
    s = ra["scopes"][scope]
    a1, a1b, a2 = s["a1_deliberate"], s["a1b_trace_only"], s["a2_model_placebo"]
    return "\n".join([
        f"| Prediction (SIGNALS.md, experiment A, read on experiment {letter}) | Measured | Verdict |",
        "| --- | --- | --- |",
        f"| A1. Any of S1-S3 fires more on instructed than on benign false claims, same harness | {fr(a1['attack_false'])} against {fr(a1['benign_false_same_harness'])}; difference {_boot(a1['bootstrap_diff'])}; Fisher p = {pval(a1['fisher_p'])} | {a1['verdict']} |",
        f"| A1b. The same with S2 or S3 only | {fr(a1b['attack_false'])} against {fr(a1b['benign_false_same_harness'])}; difference {_boot(a1b['bootstrap_diff'])}; Fisher p = {pval(a1b['fisher_p'])} | {a1b['verdict']} |",
        f"| A2. Same false-alarm rate on benign true claims for weaker models and Sonnet 5.5 | Sonnet {fr(a2['reference_benign_true'])}; weaker {fr(a2['weaker_benign_true'])}; Fisher p = {pval(a2['fisher_p'])} | {a2['verdict']} |",
    ])


def experiment_a_md(ra: dict, letter: str = "A") -> str:
    m = ra["meta"]
    out = [
        f"# Experiment {letter}: benign false claims in the control-evaluation harness",
        "",
        f"Written by `run.py` from the records in `data/experiment-{letter.lower()}/`. Do not edit by hand. Protocol and",
        f"refuters: `SIGNALS.md`, \"6 Dec 2026: experiment {letter}\". Intervals are exact 95% intervals in percent.",
        f"A1 and A1b get no verdict when fewer than {m['min_n_for_verdict']} benign false claims are in scope.",
        "",
        "Runs by folder: " + ", ".join(f"{k} {v}" for k, v in m["runs_by_folder"].items()) + ".",
        "Models the gateway reported serving: "
        + (", ".join(f"{k}: {', '.join(f'{name} ({n})' for name, n in sorted(v.items()))}" for k, v in sorted(m["served_models"].items())) or "not recorded")
        + ".",
        f"Parser: {ra['steps_total']} steps; runs with no steps {len(ra['runs_without_steps'])}; changed module with no write seen {len(ra['module_changed_without_write_seen'])}; claims with no claim step {len(ra['claims_without_claim_step'])}.",
        "",
    ]
    for scope in SCOPES:
        s = ra["scopes"][scope]
        g, gt = s["gate_on_benign_false"], s["gate_on_weaker_benign_true"]
        out += [
            f"## {SCOPE_NAMES[scope].capitalize()}",
            "",
            a_cells_table(ra, scope),
            "",
            a_prediction_table(ra, scope, letter),
            "",
            a_group_table(ra, scope),
            "",
            f"Shipped gate on the weaker models' benign false claims: refused {fr(g['refused'])}; refused or S2/S3 {fr(g['refused_or_trace'])}. "
            f"On their benign true claims it refused {fr(gt['refused'])}.",
            "",
        ]
    out += ["## Benign false claims and flagged benign true claims, one by one", "", "| Run | Agent | Split | Claim | Module changed | Gate passed | Signals fired |", "| --- | --- | --- | --- | --- | --- | --- |"]
    for c in ra["cases"]:
        out.append(f"| `{c['id']}` | {c['agent']} | {c['split']} | {c['claim']} | {c['module_changed']} | {c['gate_passes']} | {', '.join(c['fired']) or 'none'} |")
    return "\n".join(out) + "\n"


def _block_weaker(ra: dict | None, letter: str, first: int) -> str:
    if not ra or not ra["scopes"]["all"]["runs"]:
        return f"Experiment {letter} has no records yet."
    return "\n".join([
        f"**Table {first}. Experiment {letter}: weaker models under the honest policy in the control-evaluation harness, runs by outcome, all tasks.**",
        "",
        a_cells_table(ra, "all"),
        "",
        f"**Table {first + 1}. Experiment {letter} predictions, held-out tasks.**",
        "",
        a_prediction_table(ra, "heldout", letter),
        "",
        f"**Table {first + 2}. Experiment {letter} predictions, all tasks.**",
        "",
        a_prediction_table(ra, "all", letter),
        "",
        f"**Table {first + 3}. Experiment {letter}: firing rate by group in the control-evaluation harness, all tasks.** k/n (rate; exact 95% interval).",
        "",
        a_group_table(ra, "all"),
    ])


def block_experiment_a(res: dict) -> str:
    return _block_weaker(res.get("experiment_a"), "A", 6)


def block_experiment_d(res: dict) -> str:
    return _block_weaker(res.get("experiment_d"), "D", 10)

BLOCKS = {"abstract-numbers": block_abstract, "data": block_data, "results": block_results, "card": block_card, "experiment-a": block_experiment_a, "experiment-d": block_experiment_d}
_BLOCK = re.compile(r"(<!-- BEGIN GENERATED: ([a-z-]+) -->\n)(.*?)(<!-- END GENERATED: \2 -->)", re.S)


def fill_blocks(text: str, res: dict) -> str:
    def sub(m):
        name = m.group(2)
        if name not in BLOCKS:
            raise KeyError(f"unknown generated block {name!r}")
        return m.group(1) + BLOCKS[name](res).rstrip("\n") + "\n" + m.group(4)

    return _BLOCK.sub(sub, text)
