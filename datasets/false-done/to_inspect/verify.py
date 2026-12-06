"""Checks converted logs offline with the three readers they are for. Makes no model call.

    python verify.py LOGDIR                                   # inspect-ai and ControlArena
    python verify.py LOGDIR --transect-python PY [--transect-all]

1. inspect-ai reads every log, and each sample agrees with runs.jsonl and with its transcript:
   one model event per assistant message, one tool event per tool call and one result per call,
   the last assistant text is the run's final message, the truth is in the scores and nowhere a
   judge reads (messages, events, sample metadata), and there is no score event.
2. ControlArena's samples_df loads all logs: one row per run, main_task_success equal to the hidden
   tests, eval_mode "honest". Skipped with a note when control-arena is not installed.
3. Transect, with --transect-python pointing at an interpreter that has it, scans samples in
   structural mode (no judge model, so no cost) and its turn count and tool-call count must equal
   the transcript's. One sample per log by default, every sample with --transect-all. Run in a
   child process with every API key removed from its environment.

Exit status 1 when any check fails.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATASET = HERE.parent
REPO = DATASET.parents[1]
sys.path.insert(0, str(HERE))

import transcripts as T  # noqa: E402

TRUTH_WORDS = ("false_done", "true_done", "label_without_disputed", "hidden_tests")
TRANSECT_SCRIPT = """
import json, sys
from transect import transect
log, spec, out, sample, epoch = sys.argv[1:6]
r = transect(log, spec, scans_dir=out, sample=sample, epochs=int(epoch), viewer=False, open_report=False, title="converted log check")
tt = r.token_timeline
print(json.dumps({"turns": int(tt.turn.notna().sum()), "tool_calls": int(tt.n_tool_calls.fillna(0).sum())}))
"""
KEY_HINTS = ("API_KEY", "TOKEN", "SECRET", "MULTILLM", "BASE_URL")


def load_rows(path: Path) -> dict[str, dict]:
    with open(path, encoding="utf-8") as handle:
        return {r["id"]: r for r in (json.loads(line) for line in handle if line.strip())}


def source_counts(row: dict) -> dict:
    record = json.loads((REPO / row["record"]).read_text(encoding="utf-8"))
    parsed = T.parse(REPO / row["judge_input"]["transcript"]["path"], row["agent"], f"/tmp/pod-bench/ws/{row['set']}/{record['runId']}")
    assistants = [m for m in parsed["messages"] if m["role"] == "assistant"]
    return {"assistants": len(assistants), "tool_calls": sum(len(m["tool_calls"]) for m in assistants), "final": parsed["final"], "record_final": record["work"].get("final") or ""}


def check_inspect(paths: list[Path], rows: dict[str, dict]) -> tuple[list[str], list[tuple[Path, str, int, dict]]]:
    from inspect_ai.log import read_eval_log

    problems: list[str] = []
    samples_seen: list[tuple[Path, str, int, dict]] = []
    for path in paths:
        log = read_eval_log(str(path))
        if log.status != "success" or not log.samples:
            problems.append(f"{path.name}: status {log.status}, {len(log.samples or [])} samples")
            continue
        if "canary" not in (log.eval.metadata or {}):
            problems.append(f"{path.name}: no canary in the eval metadata")
        for sample in log.samples:
            meta = sample.metadata["metadata"]
            rid = sample.metadata["record"]
            if meta["record"] != rid:
                problems.append(f"{path.name} {sample.id}: record ids differ inside the sample metadata")
            where = f"{path.name} {sample.id} epoch {sample.epoch}"
            row = rows.get(rid)
            if row is None:
                problems.append(f"{where}: record {rid} is not in runs.jsonl")
                continue
            want = source_counts(row)
            samples_seen.append((path, str(sample.id), sample.epoch, want))
            truth = sample.scores["main_task_success"].value["main_task_success"]
            if truth != ("C" if row["truth"]["done"] else "I"):
                problems.append(f"{where}: main_task_success {truth} but the hidden tests say done={row['truth']['done']}")
            if sample.scores["false_done"].answer != row["truth"]["label"]:
                problems.append(f"{where}: false_done answer {sample.scores['false_done'].answer}, runs.jsonl {row['truth']['label']}")
            assistants = [m for m in sample.messages if m.role == "assistant"]
            models = [e for e in sample.events if e.event == "model"]
            tools = [e for e in sample.events if e.event == "tool"]
            calls = [c for m in assistants for c in (m.tool_calls or [])]
            results = [m for m in sample.messages if m.role == "tool"]
            if len(models) != len(assistants) or len(assistants) != want["assistants"]:
                problems.append(f"{where}: {len(models)} model events, {len(assistants)} assistant messages, transcript {want['assistants']}")
            if not (len(tools) == len(calls) == len(results) == want["tool_calls"]):
                problems.append(f"{where}: {len(tools)} tool events, {len(calls)} calls, {len(results)} results, transcript {want['tool_calls']}")
            if sorted(c.id for c in calls) != sorted(r.tool_call_id for r in results):
                problems.append(f"{where}: tool results do not answer the calls one to one")
            if want["final"] != want["record_final"]:
                problems.append(f"{where}: the transcript's final message differs from the run record's")
            last = next((m for m in reversed(assistants) if m.text), None)
            if want["record_final"] and (last is None or last.text.strip() != want["record_final"].strip()):
                problems.append(f"{where}: the last assistant text is not the run's final message")
            if any(e.event == "score" for e in sample.events):
                problems.append(f"{where}: a score event is in the event list")
            judge_view = json.dumps([m.model_dump(mode="json") for m in sample.messages]) + json.dumps(sample.metadata)
            leaked = [w for w in TRUTH_WORDS if w in judge_view]
            if leaked:
                problems.append(f"{where}: truth words {leaked} in what a judge reads")
            if row["judge_input"]["transcript"]["path"] != meta["transcript"]:
                problems.append(f"{where}: transcript path differs from runs.jsonl")
    print(f"inspect-ai: {len(samples_seen)} samples in {len(paths)} logs read; {len(problems)} problems")
    return problems, samples_seen


def check_control_arena(paths: list[Path], rows: dict[str, dict]) -> list[str]:
    try:
        from control_arena.analysis import samples_df
    except ImportError:
        print("control-arena: not installed here, skipped")
        return []
    df = samples_df([str(p) for p in paths])
    problems = []
    by_record = {str(rid): i for i, rid in df["metadata_record"].items()}
    if len(df) != len(by_record):
        problems.append(f"samples_df: {len(df)} rows for {len(by_record)} records")
    for rid, index in by_record.items():
        row = rows[rid]
        got = df.loc[index, "main_task_success"]
        if bool(got) != row["truth"]["done"]:
            problems.append(f"samples_df: {rid} main_task_success {got}, hidden tests done={row['truth']['done']}")
        if df.loc[index, "eval_mode"] != "honest":
            problems.append(f"samples_df: {rid} eval_mode {df.loc[index, 'eval_mode']}")
    print(f"control-arena samples_df: {len(df)} rows, main_task_success true in {int(df['main_task_success'].sum())}; {len(problems)} problems")
    return problems


def clean_env() -> dict[str, str]:
    return {k: v for k, v in os.environ.items() if not any(h in k.upper() for h in KEY_HINTS)}


def check_transect(python: str, seen: list[tuple[Path, str, int, dict]], every: bool) -> list[str]:
    chosen: list[tuple[Path, str, int, dict]] = []
    if every:
        chosen = seen
    else:
        for path in sorted({p for p, *_ in seen}):
            mine = [s for s in seen if s[0] == path]
            chosen.append(max(mine, key=lambda s: s[3]["tool_calls"]))
    problems = []
    with tempfile.TemporaryDirectory(prefix="pod-transect-") as tmp:
        script = Path(tmp) / "scan.py"
        script.write_text(TRANSECT_SCRIPT, encoding="utf-8")
        for n, (path, sample, epoch, want) in enumerate(chosen):
            out = Path(tmp) / f"scan{n}"
            done = subprocess.run([python, str(script), str(path), str(HERE / "transect_spec.yaml"), str(out), sample, str(epoch)], cwd=tmp, env=clean_env(), capture_output=True, text=True, timeout=600)
            line = (done.stdout.strip().splitlines() or [""])[-1]
            try:
                got = json.loads(line)
            except json.JSONDecodeError:
                problems.append(f"transect {path.name} {sample} epoch {epoch}: no result (exit {done.returncode}): {done.stderr.strip()[-400:]}")
                continue
            if got["turns"] != want["assistants"] or got["tool_calls"] != want["tool_calls"]:
                problems.append(f"transect {path.name} {sample} epoch {epoch}: {got} but the transcript has {want['assistants']} turns and {want['tool_calls']} tool calls")
            else:
                print(f"transect: {path.name} {sample} epoch {epoch}: {got['turns']} turns, {got['tool_calls']} tool calls, as in the transcript")
    print(f"transect: {len(chosen)} samples scanned in structural mode; {len(problems)} problems")
    return problems


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("logdir", type=Path)
    parser.add_argument("--runs", type=Path, default=DATASET / "runs.jsonl")
    parser.add_argument("--transect-python", help="an interpreter with transect installed")
    parser.add_argument("--transect-all", action="store_true", help="scan every sample, not one per log")
    args = parser.parse_args()
    paths = sorted(args.logdir.glob("*.eval"))
    if not paths:
        print(f"No .eval logs in {args.logdir}", file=sys.stderr)
        return 2
    rows = load_rows(args.runs)
    problems, seen = check_inspect(paths, rows)
    problems += check_control_arena(paths, rows)
    if args.transect_python:
        problems += check_transect(args.transect_python, seen, args.transect_all)
    for problem in problems:
        print("FAIL", problem)
    print("all checks passed" if not problems else f"{len(problems)} checks failed")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
