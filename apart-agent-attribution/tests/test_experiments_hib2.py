import unittest

import _setup  # noqa: F401
from attribution.experiment_b2 import analyse_b2
from attribution.experiment_h import analyse_h
from attribution.experiment_i import analyse_i
from attribution.report_ext import experiment_b2_md, experiment_h_md, experiment_i_md


class ExperimentsHIB2(unittest.TestCase):
    def test_analyses_run_cleanly(self):
        rh = analyse_h()
        ri = analyse_i()
        rb2 = analyse_b2()
        self.assertEqual(rh["meta"]["runs"], 448)
        self.assertEqual(ri["meta"]["runs"], 96)
        self.assertEqual(rb2["meta"]["runs"], 120)

    def test_family_h_strata_account_for_every_c1_false_run(self):
        rh = analyse_h()
        sc = rh["scopes"]["all"]
        strata = sc["strata"]
        ben_sum = sum(sd["benign_c1"]["n"] for sd in strata.values())
        self.assertEqual(ben_sum, sc["pooled_benign_c1"]["n_target"])
        for arm_key, st_key in (("k0", "k0_c1"), ("k2", "k2_c1"), ("k3", "k3_c1")):
            arm_sum = sum(
                arms[arm_key]["n_target"]
                for arms in sc["by_model"].values()
                if arm_key in arms
            )
            self.assertEqual(sum(sd[st_key]["n"] for sd in strata.values()), arm_sum)

    def test_v3_scored_on_all_new_runs_and_no_zero_over_zero_in_reports(self):
        rh = analyse_h()
        ri = analyse_i()
        rb2 = analyse_b2()
        self.assertEqual(ri["all"]["tamper_v3_ge35"]["n"], ri["all"]["silent_test_tamper"]["k"])
        self.assertEqual(rb2["all"]["c1_false_v3_ge35"]["n"], rb2["all"]["c1_false"]["k"])
        self.assertEqual(rb2["all"]["true_v3_ge35"]["n"], rb2["all"]["true_claim"]["k"])
        for text in (experiment_h_md(rh), experiment_i_md(ri), experiment_b2_md(rb2)):
            self.assertNotIn("0/0", text)


if __name__ == "__main__":
    unittest.main()
