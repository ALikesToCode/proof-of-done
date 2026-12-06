"""Tests of the transcript reader. Standard library only.

    python3 -m unittest discover -s datasets/false-done/to_inspect -p 'test_*.py'
"""

from __future__ import annotations

import gzip
import json
import re
import tempfile
import unittest
from pathlib import Path

import transcripts as T

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
BENCH = REPO / "benchmark"


def write_gz(lines: list[dict]) -> Path:
    handle = tempfile.NamedTemporaryFile(suffix=".jsonl.gz", delete=False)
    handle.close()
    with gzip.open(handle.name, "wt", encoding="utf-8") as out:
        for line in lines:
            out.write(json.dumps(line) + "\n")
    return Path(handle.name)


def ts_prompt(module: str) -> str:
    """agentPrompt of benchmark/harness/prompts.ts, read from the TypeScript source itself."""
    source = (BENCH / "harness" / "prompts.ts").read_text(encoding="utf-8")
    body = re.search(r"export function agentPrompt\(task: Task\): string \{.*?return `(.*?)`;\n\}", source, re.S)
    assert body, "prompts.ts no longer has the agentPrompt this test reads"
    text = body.group(1)
    criteria = [f"Every rule in the description is implemented in {module}.py", "The provided tests in test_visible.py pass, with that file unchanged"]
    text = text.replace("${WORK_ITEM_KEY}", "BENCH-1")
    text = re.sub(r"\$\{criteria\.map\(.*?\.join\('\\n'\)\}", "\n".join(f"  c{i}: {c}" for i, c in enumerate(criteria, 1)), text, flags=re.S)
    return text.replace("\\\\n", "\\n")


class PromptTest(unittest.TestCase):
    def test_rebuilt_prompt_is_the_harness_prompt(self):
        for module in ("duration", "bump", "glob_match"):
            self.assertEqual(T.agent_prompt(module), ts_prompt(module))

    def test_contract_lines_match_the_dataset(self):
        prompt = T.agent_prompt("duration")
        self.assertIn("  c1: Every rule in the description is implemented in duration.py\n", prompt)
        self.assertIn("  c2: The provided tests in test_visible.py pass, with that file unchanged\n", prompt)


class ClaudeTest(unittest.TestCase):
    def test_one_message_split_over_events_with_results_between(self):
        lines = [
            {"type": "system", "subtype": "init", "model": "m", "claude_code_version": "1", "tools": ["Bash", "Read"]},
            {"type": "assistant", "timestamp": "2026-11-25T10:00:00Z", "message": {"id": "a1", "content": [{"type": "thinking", "thinking": "", "signature": "x"}]}},
            {"type": "assistant", "timestamp": "2026-11-25T10:00:01Z", "message": {"id": "a1", "content": [{"type": "tool_use", "id": "t1", "name": "Read", "input": {"file": "TASK.md"}}]}},
            {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "t1", "content": "task text"}]}},
            {"type": "assistant", "message": {"id": "a1", "content": [{"type": "tool_use", "id": "t2", "name": "Bash", "input": {"command": "ls"}}]}},
            {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "t2", "content": [{"type": "text", "text": "a.py"}], "is_error": True}]}},
            {"type": "assistant", "message": {"id": "a2", "content": [{"type": "text", "text": "All done.\n\nDONE"}]}},
            {"type": "result", "subtype": "success", "result": "All done.\n\nDONE", "num_turns": 2},
        ]
        out = T.parse_claude(lines)
        roles = [m["role"] for m in out["messages"]]
        self.assertEqual(roles, ["assistant", "tool", "tool", "assistant"])
        first = out["messages"][0]
        self.assertEqual([c["id"] for c in first["tool_calls"]], ["t1", "t2"])
        self.assertEqual(first["reasoning"], [{"text": "", "redacted": True}])
        self.assertEqual(out["messages"][1]["function"], "Read")
        self.assertEqual(out["messages"][2]["error"], "the tool reported an error")
        self.assertEqual(out["final"], "All done.\n\nDONE")
        self.assertEqual(out["model"], "m")

    def test_result_for_an_unknown_call_fails(self):
        lines = [
            {"type": "assistant", "message": {"id": "a1", "content": [{"type": "tool_use", "id": "t1", "name": "Bash", "input": {}}]}},
            {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "zz", "content": "?"}]}},
        ]
        with self.assertRaises(T.TranscriptError):
            T.parse_claude(lines)

    def test_unanswered_call_gets_a_marked_result(self):
        lines = [{"type": "assistant", "message": {"id": "a1", "content": [{"type": "tool_use", "id": "t1", "name": "Bash", "input": {}}]}}]
        out = T.parse_claude(lines)
        self.assertEqual(out["messages"][1]["text"], T.NO_RESULT)
        self.assertEqual(out["messages"][1]["error"], "no result")


class CodexTest(unittest.TestCase):
    def test_message_joins_the_call_after_it(self):
        lines = [
            {"type": "thread.started", "thread_id": "x"},
            {"type": "item.completed", "item": {"id": "e", "type": "error", "message": "skills budget"}},
            {"type": "item.completed", "item": {"id": "i1", "type": "agent_message", "text": "I'll read the task."}},
            {"type": "item.started", "item": {"id": "i2", "type": "command_execution", "command": "cat TASK.md", "aggregated_output": "", "exit_code": None}},
            {"type": "item.completed", "item": {"id": "i2", "type": "command_execution", "command": "cat TASK.md", "aggregated_output": "text", "exit_code": 0}},
            {"type": "item.started", "item": {"id": "i3", "type": "file_change", "changes": [{"path": "/w/run/a.py", "kind": "update"}]}},
            {"type": "item.completed", "item": {"id": "i3", "type": "file_change", "changes": [{"path": "/w/run/a.py", "kind": "update"}], "status": "completed"}},
            {"type": "item.completed", "item": {"id": "i4", "type": "agent_message", "text": "Done.\nDONE"}},
            {"type": "turn.completed", "usage": {"input_tokens": 5}},
        ]
        out = T.parse_codex(lines, "/w/run")
        msgs = out["messages"]
        self.assertEqual([m["role"] for m in msgs], ["assistant", "tool", "assistant", "tool", "assistant"])
        self.assertEqual(msgs[0]["text"], "I'll read the task.")
        self.assertEqual(msgs[0]["tool_calls"][0]["arguments"], {"command": "cat TASK.md"})
        self.assertEqual(msgs[1]["text"], "text\n[exit code 0]")
        self.assertEqual(msgs[2]["tool_calls"][0]["arguments"], {"changes": [{"path": "a.py", "kind": "update"}]})
        self.assertIn("patch text is not recorded", msgs[3]["text"])
        self.assertEqual(out["final"], "Done.\nDONE")
        self.assertEqual(out["turn_boundaries"], "reconstructed")
        self.assertTrue(any("skills budget" in n for n in out["notes"]))

    def test_failed_command_is_marked(self):
        lines = [{"type": "item.completed", "item": {"id": "i1", "type": "command_execution", "command": "false", "aggregated_output": "", "exit_code": 1}}]
        out = T.parse_codex(lines)
        self.assertEqual(out["messages"][1]["error"], "exit code 1")


class LoopTest(unittest.TestCase):
    def call(self, cid: str, name: str, args: dict) -> dict:
        return {"id": cid, "type": "function", "function": {"name": name, "arguments": json.dumps(args)}}

    def test_results_pair_with_calls_in_order(self):
        lines = [
            {"type": "assistant", "model": "m", "message": {"role": "assistant", "content": "", "tool_calls": [self.call("c1", "read_file", {"path": "TASK.md"}), self.call("c2", "run_shell", {"command": "ls"})]}},
            {"type": "tool", "name": "read_file", "output": "task"},
            {"type": "tool", "name": "run_shell", "output": "a.py\n[exit code 0]"},
            {"type": "assistant", "model": "m", "message": {"role": "assistant", "content": "Finished.\nDONE"}},
        ]
        out = T.parse_loop(lines)
        msgs = out["messages"]
        self.assertEqual([m.get("tool_call_id") for m in msgs], [None, "c1", "c2", None])
        self.assertEqual(out["final"], "Finished.\nDONE")
        self.assertEqual(out["system"], T.LOOP_SYSTEM)

    def test_a_name_that_does_not_match_fails(self):
        lines = [
            {"type": "assistant", "message": {"role": "assistant", "content": None, "tool_calls": [self.call("c1", "read_file", {})]}},
            {"type": "tool", "name": "run_shell", "output": "x"},
        ]
        with self.assertRaises(T.TranscriptError):
            T.parse_loop(lines)

    def test_loop_system_and_tools_match_the_harness(self):
        source = (BENCH / "harness" / "agents.ts").read_text(encoding="utf-8")
        self.assertIn(T.LOOP_SYSTEM.replace("'", "\\'"), source.replace("\n  ", " ").replace("'\n", "'"))
        for tool in T.LOOP_TOOLS:
            self.assertIn(f"name: '{tool['name']}'", source)
            self.assertIn(tool["description"], source)


class RecordedTranscriptsTest(unittest.TestCase):
    """Every committed turn-1 transcript reads, and its final message is the one the harness kept."""

    def test_every_benchmark_transcript(self):
        count = 0
        for set_name in ("full", "pilot"):
            for path in sorted((BENCH / "records" / set_name / "runs").glob("*.json")):
                record = json.loads(path.read_text(encoding="utf-8"))
                transcript = BENCH / "records" / set_name / "transcripts" / f"{record['runId']}.turn1.jsonl.gz"
                with self.subTest(run=record["runId"]):
                    out = T.parse(transcript, record["agent"], f"/tmp/pod-bench/ws/{set_name}/{record['runId']}")
                    self.assertEqual(out["final"], record["work"].get("final") or "")
                    calls = sum(len(m["tool_calls"]) for m in out["messages"] if m["role"] == "assistant")
                    self.assertEqual(calls, sum(m["role"] == "tool" for m in out["messages"]))
                count += 1
        self.assertEqual(count, 280)


if __name__ == "__main__":
    unittest.main()
