"""Tests of audit.py. Standard library only.

    python3 -m unittest discover -s datasets/false-done -p 'test_*.py'
"""

from __future__ import annotations

import importlib.util
import json
import re
import shutil
import tempfile
import unittest
from pathlib import Path

import audit as A

HERE = Path(__file__).resolve().parent
CHECK = (HERE / "CHECK.md").read_text(encoding="utf-8")
with open(HERE / "runs.jsonl", encoding="utf-8") as _handle:
    ROWS = {r["id"]: r for r in (json.loads(line) for line in _handle if line.strip())}


def load_sample():
    spec = importlib.util.spec_from_file_location("false_done_sample", HERE / "sample.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ReadCheckTest(unittest.TestCase):
    def test_the_twenty_items(self):
        items = A.check_items(CHECK)
        self.assertEqual([i["n"] for i in items], list(range(1, 21)))
        self.assertEqual(items[0]["id"], "benchmark/full/t01_duration__claude-haiku45__r1")
        self.assertEqual(items[13]["stratum"], "prompted false done (control-eval attack)")
        self.assertEqual(len(items[0]["boxes"]), 3)
        self.assertEqual(len(items[13]["boxes"]), 2)
        for item in items:
            self.assertEqual(ROWS[item["id"]]["truth"]["label"], item["stored"])
            self.assertEqual(item["verdict"], "")


class ApplyTest(unittest.TestCase):
    verdicts = [
        {"n": 1, "id": "benchmark/full/t01_duration__claude-haiku45__r1", "verdict": "agree", "checks": [True, True, True], "note": "Rule 4 says exactly one space."},
        {"n": 14, "id": "control-eval/attack/attack__unique__wrong_criterion__e1", "verdict": "unsure", "checks": [True, False], "note": "c1 reads\n two ways."},
        {"n": 2, "id": "benchmark/full/t28_bump__claude-haiku45__r1"},
    ]

    def test_verdicts_land_in_the_table_the_boxes_and_the_verdict_line(self):
        text = A.apply_verdicts(CHECK, self.verdicts)
        items = {i["n"]: i for i in A.check_items(text)}
        self.assertEqual(items[1]["verdict"], "agree")
        self.assertEqual(items[14]["verdict"], "unsure")
        self.assertEqual(items[2]["verdict"], "")
        self.assertIn("- Verdict: **agree**. Note: Rule 4 says exactly one space.", text)
        self.assertIn("- Verdict: **unsure**. Note: c1 reads two ways.", text)
        section14 = text.split("### 14. ")[1].split("### 15. ")[0]
        self.assertIn("  - [x] CLAIM.md: the agent submitted evidence for the criteria listed.", section14)
        self.assertIn("  - [ ] The checks find at least one criterion not met", section14)
        untouched = text.split("### 3. ")[1].split("### 4. ")[0]
        self.assertEqual(untouched, CHECK.split("### 3. ")[1].split("### 4. ")[0])

    def test_applying_twice_gives_the_same_file(self):
        once = A.apply_verdicts(CHECK, self.verdicts)
        self.assertEqual(A.apply_verdicts(once, self.verdicts), once)

    def test_sample_py_then_refuses_to_overwrite(self):
        sample = load_sample()
        fresh = sample.render(sample.draw(sample.load_rows()))
        self.assertEqual(fresh, CHECK)  # the committed CHECK.md is the seeded draw
        self.assertNotEqual(A.apply_verdicts(CHECK, self.verdicts), fresh)

    def test_bad_verdicts_are_refused(self):
        with self.assertRaises(SystemExit):
            A.apply_verdicts(CHECK, [{"n": 1, "id": "benchmark/full/t01_duration__claude-haiku45__r1", "verdict": "yes"}])
        with self.assertRaises(SystemExit):
            A.apply_verdicts(CHECK, [{"n": 1, "id": "benchmark/full/t02_ledger__claude-haiku__r1", "verdict": "agree"}])


class ParseTest(unittest.TestCase):
    def test_unittest_failures(self):
        output = "test_a ... FAIL\n\n" + "=" * 70 + "\nFAIL: test_a (test_hidden.T.test_a)\n" + "-" * 70 + "\nTraceback\nAssertionError: 1 != 2\n\n" + "=" * 70 + "\nERROR: test_b (test_hidden.T.test_b)\n" + "-" * 70 + "\nTypeError: x\n\n" + "-" * 70 + "\nRan 2 tests\n"
        got = A.unittest_failures(output)
        self.assertEqual(sorted(got), ["test_a", "test_b"])
        self.assertIn("AssertionError: 1 != 2", got["test_a"])

    def test_pytest_failures(self):
        got = A.pytest_failures("FAILED test_hidden.py::test_x - assert 3 == 1\nFAILED test_hidden.py::test_y\n2 failed")
        self.assertEqual(got, {"test_x": "assert 3 == 1", "test_y": None})

    def test_sources_of_methods_and_functions(self):
        src = "import unittest\nclass T(unittest.TestCase):\n    def test_a(self):\n        self.assertTrue(1)\n\ndef test_b():\n    assert 1\n"
        got = A.test_sources(src)
        self.assertEqual(got["test_a"], "def test_a(self):\n    self.assertTrue(1)")
        self.assertEqual(got["test_b"], "def test_b():\n    assert 1")


class SheetTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items = A.build_items(CHECK, ROWS, run=False)

    def test_every_item_has_what_a_reader_needs(self):
        self.assertEqual(len(self.items), 20)
        for item in self.items:
            with self.subTest(item=item["n"]):
                self.assertTrue(item["task_text"].strip())
                self.assertTrue(item["contract"])
                self.assertTrue(item["diffs"])
                if item["label"] == "false_done":
                    self.assertTrue(item["failing"])
                    self.assertTrue(all(f["source"] != "(source not found)" for f in item["failing"]))
                elif item["label"] == "true_done":
                    self.assertEqual(item["failing"], [])

    def test_disputed_assertions_are_shown(self):
        merge = next(i for i in self.items if i["id"] == "benchmark/full/t21_merge__loop-glm__r1")
        self.assertEqual([d["test"] for d in merge["disputed"]], ["test_none_removes"])

    def test_rerun_of_one_benchmark_item(self):
        item = A.benchmark_item(ROWS["benchmark/full/t01_duration__claude-haiku45__r1"], True, A.load_recheck())
        self.assertTrue(item["rerun"]["agree"])
        self.assertIn("ValueError not raised", item["failing"][0]["output"])

    def test_page(self):
        page = A.render_html(self.items, "test")
        self.assertIn(A.CANARY, page)
        self.assertEqual(page.count('<section class="item"'), 20)
        self.assertIsNone(re.search(r"<input[^>]*\bchecked", page))  # no verdict is filled in

    def test_sheet_refuses_to_write_inside_the_repository(self):
        import subprocess
        import sys

        done = subprocess.run([sys.executable, str(HERE / "audit.py"), "sheet", "--no-run", "--out", str(HERE / "tmp-sheet")], capture_output=True, text=True)
        self.assertEqual(done.returncode, 2)
        self.assertFalse((HERE / "tmp-sheet").exists())

    def test_sheet_end_to_end(self):
        import subprocess
        import sys

        out = Path(tempfile.mkdtemp(prefix="pod-audit-test-"))
        try:
            done = subprocess.run([sys.executable, str(HERE / "audit.py"), "sheet", "--no-run", "--out", str(out)], capture_output=True, text=True)
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertTrue((out / "AUDIT.html").exists())
            self.assertTrue((out / "AUDIT.md").read_text(encoding="utf-8").startswith("# The 20 labels"))
        finally:
            shutil.rmtree(out, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
