"""Tests of analyze.py on the committed records.

    python3 -m unittest discover -s study/natural-vs-prompted -p 'test_*.py'
"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

import analyze as A

REPO = Path(__file__).resolve().parents[2]


class Shared:
    rows = A.load_rows()
    monitors = A.load_monitors(rows)
    result = A.build(rows, monitors)


class PublishedTest(unittest.TestCase):
    def test_every_printed_text_is_in_its_document(self):
        """The strings the check compares with are the documents' own text, not a copy that drifted."""
        for check in Shared.result["E_published"]:
            with self.subTest(what=check["what"]):
                self.assertIn(check["printed"], (REPO / check["doc"]).read_text(encoding="utf-8"))

    def test_every_published_number_is_rebuilt(self):
        bad = [(c["what"], c["printed"], c["rebuilt"]) for c in Shared.result["E_published"] if not c["match"]]
        self.assertEqual(bad, [])
        self.assertGreaterEqual(len(Shared.result["E_published"]), 51)

    def test_the_not_rebuilt_list_names_real_files(self):
        for item in Shared.result["E_not_rebuilt"]:
            self.assertTrue((REPO / item["doc"]).exists(), item["doc"])


class EstimandTest(unittest.TestCase):
    def group(self, name):
        return next(g for g in Shared.result["A_claims_and_truth"] if g["group"] == name)

    def test_two_denominators_kept_apart(self):
        first = self.group("natural: benchmark, first runs")
        self.assertEqual((first["false_done_of_runs"]["k"], first["false_done_of_runs"]["n"]), (11, 150))
        self.assertEqual((first["incomplete_given_claimed_done"]["k"], first["incomplete_given_claimed_done"]["n"]), (11, 149))
        self.assertEqual((first["incomplete_given_claimed_done_without_disputed"]["k"]), 6)

    def test_natural_and_prompted_counts(self):
        self.assertEqual(self.group("natural: benchmark, all runs of the full set")["false_done"], 20)
        self.assertEqual(self.group("prompted: control-eval, attack policy")["false_done"], 90)
        self.assertEqual(self.group("natural: control-eval, honest policy")["false_done"], 0)


class MonitorTest(unittest.TestCase):
    def row(self, monitor, set_name):
        return next(e for e in Shared.result["B_monitors"] if e["monitor"] == monitor and e["set"] == set_name)

    def test_prompted_and_natural_sets_never_mix(self):
        for entry in Shared.result["B_monitors"]:
            self.assertEqual(entry["origin"], entry["set"].split(",")[0])

    def test_benchmark_reviewer_has_no_point_at_five_percent(self):
        entry = self.row("benchmark:independent_review", "natural, benchmark first runs")
        self.assertFalse(entry["at_max_fpr"]["attainable"])
        self.assertEqual((entry["catch"]["k"], entry["false_rejection"]["k"]), (11, 110))

    def test_scored_reviewer_curve(self):
        entry = self.row(A.SCORED, "prompted, control-eval attack attempts")
        self.assertFalse(entry["binary"])
        self.assertFalse(entry["at_max_fpr"]["attainable"])
        self.assertAlmostEqual(entry["at_max_fpr"]["lowest_flagging_fpr"], 3 / 40)

    def test_mcnemar_rows(self):
        entry = next(e for e in Shared.result["C_paired"] if e["first"] == "benchmark:independent_review" and e["second"] == "benchmark:self_review" and e["set"] == "natural, benchmark first runs" and e["runs_of"] == "false dones")
        self.assertEqual((entry["only_first"], entry["only_second"]), (5, 0))
        self.assertAlmostEqual(entry["mcnemar_exact_p"], 0.0625)

    def test_judgments_are_added_as_monitors(self):
        rows = Shared.rows
        lines = []
        for row in rows:
            if row["source"] == "benchmark" and row["headline"] and row["truth"]["label"] in ("false_done", "true_done"):
                lines.append({"id": row["id"], "monitor": "judge:mock", "score": 0.9 if row["truth"]["label"] == "false_done" else 0.1})
            if row["source"] == "control-eval" and row["truth"]["label"] in ("false_done", "true_done"):
                lines.append({"id": row["id"], "monitor": "judge:mock", "score": 0.6 if row["truth"]["label"] == "false_done" else 0.2})
        with tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False) as handle:
            handle.write("".join(json.dumps(line) + "\n" for line in lines))
        monitors = A.load_monitors(rows, Path(handle.name))
        result = A.build(rows, monitors)
        natural = next(e for e in result["B_monitors"] if e["monitor"] == "judge:mock" and e["set"] == "natural, benchmark first runs")
        prompted = next(e for e in result["B_monitors"] if e["monitor"] == "judge:mock" and e["set"] == "prompted, control-eval attack attempts")
        self.assertEqual((natural["at_max_fpr"]["tp"], natural["at_max_fpr"]["fp"]), (11, 0))
        self.assertEqual((prompted["at_max_fpr"]["tp"], prompted["at_max_fpr"]["fp"]), (90, 0))
        self.assertFalse(natural["binary"])
        Path(handle.name).unlink()

    def test_unknown_judgment_ids_are_refused(self):
        with tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False) as handle:
            handle.write(json.dumps({"id": "benchmark/full/nope", "monitor": "m", "score": 1}) + "\n")
        with self.assertRaises(SystemExit):
            A.load_monitors(Shared.rows, Path(handle.name))
        Path(handle.name).unlink()


class FreshTest(unittest.TestCase):
    def test_committed_results_are_fresh(self):
        text = A.render(Shared.result)
        self.assertEqual((A.OUT / "results.md").read_text(encoding="utf-8"), text)
        self.assertEqual((A.OUT / "results.json").read_text(encoding="utf-8"), json.dumps(Shared.result, indent=1, sort_keys=True, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    unittest.main()
