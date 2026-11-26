"""Regression fixtures from frozen research outputs and constraint checks."""

import csv
import json
import unittest
from pathlib import Path

import numpy as np

from nctm_core import NCTMScorer
from nctm_core.calibration import fit_normality_profiles, fit_pair_profile, fit_residual_profile
from nctm_core.diagnostics import fit_conflict_profile, opinion_masses

ROOT = Path(__file__).resolve().parents[1]


def read_csv(name):
    with (ROOT / "examples" / name).open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


class CoreRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profile = json.loads((ROOT / "examples/reference_profile.json").read_text())
        cls.scorer = NCTMScorer(cls.profile)
        cls.rows = read_csv("evidence.csv")

    def test_saved_current_outputs(self):
        expected = read_csv("expected_outputs.csv")
        actual = self.scorer.score_rows(self.rows)
        self.assertEqual(len(actual), len(expected))
        for row, result, reference in zip(self.rows, actual, expected):
            self.assertEqual(row["case_id"], reference["case_id"])
            for field in reference:
                if field != "case_id":
                    self.assertAlmostEqual(result[field], float(reference[field]), delta=1e-10,
                                           msg=f"{row['case_id']}: {field}")

    def test_paired_constraint_changes_trust_and_preserves_diagnostics(self):
        record = next(r for r in self.rows if r["case_id"] == "paired_constraint")
        complete = self.scorer.score_row(record)
        profile = json.loads(json.dumps(self.profile))
        profile["parameters"]["paired_strength"] = 0
        without_pair = NCTMScorer(profile).score_row(record)
        self.assertGreater(without_pair["trust"] - complete["trust"], .20)
        self.assertAlmostEqual(without_pair["trust"], complete["trust_before_pair"], delta=1e-12)
        for field in ("uncertainty", "conflict"):
            self.assertEqual(complete[field], without_pair[field])

    def test_one_sided_bounds_over_varied_evidence(self):
        rng = np.random.default_rng(2026)
        samples = []
        for _ in range(512):
            sample = dict(self.rows[int(rng.integers(len(self.rows)))])
            for field in ("distribution_percentile", "line_excess_risk", "optical_excess_risk",
                          "sparse_excess_risk", "residual_activity", "residual_tail_ratio", "diagnostic_max_risk"):
                sample[field] = float(rng.random())
            samples.append(sample)
        for score in self.scorer.score_rows(samples):
            for field in ("trust", "uncertainty", "conflict"):
                self.assertTrue(0 <= score[field] <= 1)
            self.assertLessEqual(score["trust"], score["trust_upper_bound"] + 1e-12)
            self.assertLessEqual(score["trust"], score["trust_before_pair"] + 1e-12)

    def test_metadata_does_not_enter_scoring(self):
        original = self.rows[0]
        changed = {**original, "case_id": "arbitrary", "condition": "unrelated", "label": "changed",
                   "detector_confidence": ".01", "ground_truth": "unused"}
        self.assertEqual(self.scorer.score_row(original), self.scorer.score_row(changed))

    def test_invalid_evidence_is_rejected(self):
        for value in ("nan", "inf", "-0.1", "1.1", True):
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.scorer.score_row({**self.rows[0], "distribution_percentile": value})
        missing = dict(self.rows[0])
        del missing["quality_score"]
        with self.assertRaisesRegex(ValueError, "quality_score"):
            self.scorer.score_row(missing)

    def test_reference_fitting_and_opinion_mass(self):
        rng = np.random.default_rng(7)
        quality = rng.uniform(.3, .9, 400)
        structure = rng.uniform(.1, .7, 400)
        fitted = fit_normality_profiles(quality, structure)
        self.assertLess(fitted["quality_lower"], fitted["quality_median"])
        fit_residual_profile(rng.uniform(0, .2, 400), rng.uniform(0, .3, 400))
        supports = rng.uniform(0, 1, (400, 3))
        pair = fit_pair_profile(supports[:, 1], supports[:, 2])
        self.assertLess(pair["p95_shortfall"], pair["p99_shortfall"])
        self.assertEqual(len(fit_conflict_profile(supports)["pairs"]), 3)
        belief, disbelief, uncertainty = opinion_masses(supports)
        np.testing.assert_allclose(belief + disbelief + uncertainty, 1, atol=1e-14)


if __name__ == "__main__":
    unittest.main()
