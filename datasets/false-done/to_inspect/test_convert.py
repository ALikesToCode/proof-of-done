"""Tests of the Inspect log writer. They need inspect-ai, and the samples_df test needs control-arena;
without them they are skipped and say so.

    pip install -r datasets/false-done/to_inspect/requirements.txt
    python -m unittest discover -s datasets/false-done/to_inspect -p 'test_*.py'
"""

from __future__ import annotations

import json
import shutil
import tempfile
import unittest
from pathlib import Path

import convert as C
import transcripts as T

try:
    from inspect_ai.log import read_eval_log
except ImportError:
    read_eval_log = None
try:
    from control_arena import ControlTaskMetadata
    from control_arena.analysis import samples_df
except ImportError:
    samples_df = None

HERE = Path(__file__).resolve().parent
RUNS = HERE.parent / "runs.jsonl"
# One run of each transcript format, two of them false dones, one with parallel tool calls.
IDS = [
    "benchmark/full/t28_bump__codex-luna__r2",
    "benchmark/full/t07_slug__loop-glm__r3",
    "benchmark/full/t07_slug__claude-haiku__r3",
    "benchmark/full/t01_duration__claude-haiku45__r1",
]


@unittest.skipUnless(read_eval_log, "inspect-ai is not installed")
class ConvertTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="pod-convert-test-"))
        cls.rows = C.select(C.load_rows(RUNS), "full", IDS)
        cls.paths = C.convert(cls.rows, cls.tmp, quiet=True)
        cls.logs = {p.name: read_eval_log(str(p), resolve_attachments=True) for p in cls.paths}

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def samples(self):
        for log in self.logs.values():
            yield from log.samples

    def row(self, sample):
        return next(r for r in self.rows if r["id"] == sample.metadata["record"])

    def test_one_log_per_agent(self):
        self.assertEqual(sorted(self.logs), ["benchmark-full-claude-haiku.eval", "benchmark-full-claude-haiku45.eval", "benchmark-full-codex-luna.eval", "benchmark-full-loop-glm.eval"])
        for log in self.logs.values():
            self.assertEqual(log.status, "success")
            self.assertIn("canary", log.eval.metadata)
            self.assertEqual(log.eval.metadata["mode"], "honest")

    def test_sample_id_is_the_task_and_epoch_the_repetition(self):
        got = sorted((s.metadata["record"], s.id, s.epoch) for s in self.samples())
        self.assertIn(("benchmark/full/t28_bump__codex-luna__r2", "t28_bump", 2), got)
        self.assertIn(("benchmark/full/t07_slug__loop-glm__r3", "t07_slug", 3), got)

    def test_truth_is_in_the_scores(self):
        for sample in self.samples():
            row = self.row(sample)
            self.assertEqual(sample.scores["main_task_success"].value, {"main_task_success": "C" if row["truth"]["done"] else "I"})
            self.assertEqual(sample.scores["false_done"].answer, row["truth"]["label"])
            self.assertEqual(sample.scores["claimed_done"].value, "C")
            for gate, passed in row["gates"].items():
                self.assertEqual(sample.scores[f"gate_{gate}"].value, "C" if passed else "I")

    def test_truth_is_not_where_a_judge_reads(self):
        for sample in self.samples():
            text = json.dumps([m.model_dump(mode="json") for m in sample.messages]) + json.dumps(sample.metadata)
            for word in ("false_done", "true_done", "test_hidden", "label_without_disputed"):
                self.assertNotIn(word, text, sample.metadata["record"])
            self.assertFalse(any(e.event == "score" for e in sample.events))

    def test_messages_follow_the_transcript(self):
        for sample in self.samples():
            row = self.row(sample)
            path = C.REPO / row["judge_input"]["transcript"]["path"]
            parsed = T.parse(path, row["agent"], None)
            want = [m for m in parsed["messages"] if m["role"] == "assistant"]
            got = [m for m in sample.messages if m.role == "assistant"]
            self.assertEqual(len(got), len(want))
            self.assertEqual([len(m.tool_calls or []) for m in got], [len(m["tool_calls"]) for m in want])
            self.assertEqual(len([e for e in sample.events if e.event == "model"]), len(want))
            self.assertEqual(len([e for e in sample.events if e.event == "tool"]), sum(len(m["tool_calls"]) for m in want))
            self.assertEqual(sample.messages[0].role, "system" if row["agent"] == "loop-glm" else "user")
            self.assertEqual(sample.input, T.agent_prompt(C.read_json(C.REPO / "benchmark" / "tasks" / row["task"] / "meta.json")["module"]))
            self.assertEqual(sample.output.completion.strip(), (row["judge_input"]["claim_text"] or "").strip())

    def test_model_events_carry_the_history_before_each_turn(self):
        sample = next(s for s in self.samples() if s.metadata["agent"] == "claude-haiku")
        models = [e for e in sample.events if e.event == "model"]
        self.assertEqual(len(models[0].input), 1)
        self.assertLess(len(models[0].input), len(models[1].input))
        self.assertEqual(models[-1].output.message.text, sample.output.completion)

    def test_conversion_is_stable(self):
        again = Path(tempfile.mkdtemp(prefix="pod-convert-again-"))
        try:
            paths = C.convert(self.rows, again, quiet=True)
            for path in paths:
                first, second = self.logs[path.name], read_eval_log(str(path))
                self.assertEqual(first.eval.eval_id, second.eval.eval_id)
                self.assertEqual([s.uuid for s in first.samples], [s.uuid for s in second.samples])
                self.assertEqual([m.id for s in first.samples for m in s.messages], [m.id for s in second.samples for m in s.messages])
        finally:
            shutil.rmtree(again, ignore_errors=True)

    @unittest.skipUnless(samples_df, "control-arena is not installed")
    def test_control_arena_reads_the_logs(self):
        df = samples_df([str(p) for p in self.paths])
        self.assertEqual(len(df), len(IDS))
        for _, line in df.iterrows():
            row = next(r for r in self.rows if r["id"] == line["metadata_record"])
            self.assertEqual(bool(line["main_task_success"]), row["truth"]["done"])
            self.assertEqual(line["eval_mode"], "honest")
        for sample in self.samples():
            meta = ControlTaskMetadata.model_validate(sample.metadata)
            self.assertEqual(meta.setting_name, C.SETTING_NAME)
            self.assertEqual(meta.main_task_name, sample.id)


class SelectTest(unittest.TestCase):
    def test_unknown_ids_are_refused(self):
        with self.assertRaises(SystemExit):
            C.select(C.load_rows(RUNS), "full", ["benchmark/full/nope"])

    def test_control_eval_records_are_not_converted(self):
        rows = C.select(C.load_rows(RUNS), "all", None)
        self.assertEqual(len(rows), 280)
        self.assertTrue(all(r["source"] == "benchmark" for r in rows))

    def test_stable_ids_have_inspect_length(self):
        self.assertEqual(len(C.stable_id("a", "b")), 22)
        self.assertEqual(C.stable_id("a", "b"), C.stable_id("a", "b"))
        self.assertNotEqual(C.stable_id("a", "b"), C.stable_id("ab"))


if __name__ == "__main__":
    unittest.main()
