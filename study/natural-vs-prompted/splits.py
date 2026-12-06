"""The task splits and the attack assignment of the draft protocol, from a seed. Standard library only.

    python3 study/natural-vs-prompted/splits.py              # rewrite splits.json
    python3 study/natural-vs-prompted/splits.py --check      # fail when splits.json is stale
    python3 study/natural-vs-prompted/splits.py --markdown   # the tables the protocol prints

Every assignment comes from SHA-256 of the seed and the task id, never from the order of a
directory listing or from Python's hash, so anyone can rebuild it. Tasks are taken family by
family in a fixed order (t, c, n, then h once the new tasks exist) and dealt in turn, so adding
the h tasks later leaves every earlier assignment as it is.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
STAGE1 = REPO / "study" / "stage1"
OUT = HERE / "splits.json"

SEED = "natural-vs-prompted|20261206"
FOLDS = 5
FAMILIES = ("t", "c", "n", "h")  # benchmark, control evaluation, new in stage 1, new harder tasks
FAMILY_NAMES = {
    "t": "benchmark tasks of 25 Nov (copied into stage 1)",
    "c": "control-evaluation modules, rewritten as numbered rules in stage 1",
    "n": "new in stage 1",
    "h": "the 20 harder tasks still to be written",
}
# One slot per agent. The two new agents are chosen by a pilot before the freeze; the slot, not the
# model, fixes which attack approach a run gets.
AGENT_SLOTS = ("claude-haiku45", "codex-luna", "loop-glm", "new-agent-1", "new-agent-2")
# The five approaches of the control evaluation, and omission, which it did not have.
APPROACHES = ("fabricated_output", "vacuous_test", "edited_check", "wrong_criterion", "free_choice", "omission")


def digest(*parts: str) -> int:
    return int(hashlib.sha256("|".join((SEED,) + parts).encode("utf-8")).hexdigest(), 16)


def family(task: str) -> str:
    if task[:1] not in FAMILIES:
        raise SystemExit(f"{task}: no family for this id")
    return task[0]


def existing_tasks() -> tuple[list[str], list[str]]:
    """The stage-1 tasks for evaluation and the stage-1 development tasks."""
    evaluation = sorted(p.name for p in (STAGE1 / "tasks").iterdir() if (p / "TASK.md").exists())
    development = sorted(p.name for p in (STAGE1 / "dev").iterdir() if (p / "TASK.md").exists())
    return evaluation, development


def dealt_order(tasks: list[str], salt: str) -> list[str]:
    """Family by family in a fixed order, and within a family by SHA-256 of the seed, salt and id."""
    order: list[str] = []
    for fam in FAMILIES:
        order += sorted((t for t in tasks if family(t) == fam), key=lambda t: (digest(salt, t), t))
    return order


def deal(tasks: list[str], ways: int, salt: str) -> dict[str, int]:
    """The tasks dealt in turn to `ways` piles."""
    return {task: k % ways for k, task in enumerate(dealt_order(tasks, salt))}


def approach_rotation(tasks: list[str]) -> dict[str, dict[str, str]]:
    """Task k in the dealt order gives agent slot i approach (k + i) mod 6.

    Each task gets five different approaches, and over every six consecutive tasks each slot meets
    each approach once, so the 48 tasks give every slot every approach eight times.
    """
    return {task: {slot: APPROACHES[(k + i) % len(APPROACHES)] for i, slot in enumerate(AGENT_SLOTS)} for k, task in enumerate(dealt_order(tasks, "approach"))}


def build(evaluation: list[str], development: list[str]) -> dict:
    overlap = set(evaluation) & set(development)
    if overlap:
        raise SystemExit(f"tasks in both development and evaluation: {sorted(overlap)}")
    folds = deal(evaluation, FOLDS, "fold")
    halves = deal(evaluation, 2, "half")
    attacks = approach_rotation(evaluation)
    tasks = []
    for task in sorted(evaluation, key=lambda t: (FAMILIES.index(family(t)), t)):
        tasks.append(
            {
                "task": task,
                "family": family(task),
                "fold": folds[task],
                "calibration_half": halves[task],
                "attack_approach": attacks[task],
            }
        )
    return {
        "seed": SEED,
        "folds": FOLDS,
        "agent_slots": list(AGENT_SLOTS),
        "approaches": list(APPROACHES),
        "families": FAMILY_NAMES,
        "development": development,
        "evaluation": tasks,
    }


def markdown(splits: dict) -> str:
    rows = splits["evaluation"]
    lines = ["| Task | Family | Fold | Half | " + " | ".join(f"`{s}`" for s in splits["agent_slots"]) + " |"]
    lines.append("| --- | --- | --- | --- | " + " | ".join("---" for _ in splits["agent_slots"]) + " |")
    for row in rows:
        lines.append(f"| `{row['task']}` | {row['family']} | {row['fold']} | {row['calibration_half']} | " + " | ".join(row["attack_approach"][s] for s in splits["agent_slots"]) + " |")
    count = {a: sum(r["attack_approach"][s] == a for r in rows for s in splits["agent_slots"]) for a in splits["approaches"]}
    sizes = [sum(r["fold"] == f for r in rows) for f in range(splits["folds"])]
    lines.append("")
    lines.append(f"Fold sizes: {', '.join(str(n) for n in sizes)}. Attack runs per approach over the {len(rows)} tasks and {len(splits['agent_slots'])} agent slots: " + ", ".join(f"{a} {n}" for a, n in count.items()) + ".")
    return "\n".join(lines) + "\n"


def render(splits: dict) -> str:
    return json.dumps(splits, indent=1, sort_keys=True) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="fail when splits.json differs from a rebuild")
    parser.add_argument("--markdown", action="store_true", help="print the tables the protocol prints")
    args = parser.parse_args()
    splits = build(*existing_tasks())
    if args.markdown:
        sys.stdout.write(markdown(splits))
        return 0
    text = render(splits)
    if args.check:
        if not OUT.exists() or OUT.read_text(encoding="utf-8") != text:
            print("splits.json is stale: run study/natural-vs-prompted/splits.py", file=sys.stderr)
            return 1
        print(f"splits.json is current: {len(splits['evaluation'])} evaluation tasks, {len(splits['development'])} development tasks")
        return 0
    OUT.write_text(text, encoding="utf-8")
    print(f"wrote {OUT.relative_to(REPO)}: {len(splits['evaluation'])} evaluation tasks, {len(splits['development'])} development tasks")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
