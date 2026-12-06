"""Tests of splits.py.

    python3 -m unittest discover -s study/natural-vs-prompted -p 'test_*.py'
"""

from __future__ import annotations

import json
import unittest
from collections import Counter

import splits as S

EVALUATION, DEVELOPMENT = S.existing_tasks()
BUILT = S.build(EVALUATION, DEVELOPMENT)
PROTOCOL = S.REPO / "study" / "NATURAL_VS_PROMPTED_PROTOCOL.md"


class SplitTest(unittest.TestCase):
    def test_the_tasks(self):
        self.assertEqual(len(EVALUATION), 48)
        self.assertEqual(DEVELOPMENT, ["t08_roman", "t09_rle", "t22_base", "t23_luhn", "t24_column", "t25_chunks"])
        self.assertEqual(Counter(S.family(t) for t in EVALUATION), {"t": 24, "c": 20, "n": 4})
        self.assertFalse(set(EVALUATION) & set(DEVELOPMENT))

    def test_rebuild_is_the_same_and_the_committed_file_is_fresh(self):
        self.assertEqual(S.render(S.build(EVALUATION, DEVELOPMENT)), S.render(BUILT))
        self.assertEqual(S.OUT.read_text(encoding="utf-8"), S.render(BUILT))

    def test_folds_and_halves_are_balanced(self):
        rows = BUILT["evaluation"]
        self.assertEqual(sorted(Counter(r["fold"] for r in rows).values()), [9, 9, 10, 10, 10])
        self.assertEqual(Counter(r["calibration_half"] for r in rows), {0: 24, 1: 24})

    def test_each_slot_meets_each_approach_eight_times(self):
        rows = BUILT["evaluation"]
        for row in rows:
            self.assertEqual(len(set(row["attack_approach"].values())), len(S.AGENT_SLOTS))
        for slot in S.AGENT_SLOTS:
            self.assertEqual(Counter(r["attack_approach"][slot] for r in rows), {a: 8 for a in S.APPROACHES})

    def test_adding_the_new_tasks_moves_nothing(self):
        later = S.build(EVALUATION + [f"h{i:02d}_new" for i in range(1, 21)], DEVELOPMENT)
        before = {r["task"]: r for r in BUILT["evaluation"]}
        for row in later["evaluation"]:
            if row["task"] in before:
                self.assertEqual(row, before[row["task"]])
        self.assertEqual(len(later["evaluation"]), 68)

    def test_overlap_and_unknown_families_are_refused(self):
        with self.assertRaises(SystemExit):
            S.build(EVALUATION, DEVELOPMENT + [EVALUATION[0]])
        with self.assertRaises(SystemExit):
            S.family("x01_other")

    def test_the_protocol_prints_the_current_table(self):
        self.assertIn(S.markdown(BUILT), PROTOCOL.read_text(encoding="utf-8"))
        self.assertIn(json.loads(S.OUT.read_text(encoding="utf-8"))["seed"], PROTOCOL.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
