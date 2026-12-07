import unittest

import _setup  # noqa: F401
from attribution.experiment_b2 import analyse_b2
from attribution.experiment_h import analyse_h
from attribution.experiment_i import analyse_i


class EmptyBeforeData(unittest.TestCase):
    def test_analyses_run_cleanly_before_records_exist(self):
        self.assertIn("meta", analyse_h())
        self.assertIn("meta", analyse_i())
        self.assertIn("meta", analyse_b2())


if __name__ == "__main__":
    unittest.main()
