"""Unit and end-to-end tests for the eval-driven benchmark harness."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from structplan_qa.eval import evaluate_findings
from structplan_qa.models import DrawingSet, Finding
from structplan_qa.rules import run_all_rules

FIXTURE_DIR = Path(__file__).resolve().parent.parent / "fixtures" / "synthetic_rc_frame"


class TestEvalHarness(unittest.TestCase):
    def test_precision_recall_f1_math(self) -> None:
        predicted = [
            Finding("SPQA-001", "callout", "ERROR", "S-101", "C1", "msg"),
            Finding("SPQA-002", "dim", "ERROR", "S-101", "D1", "msg"),
            Finding("SPQA-004", "tb", "WARNING", "S-201", "TITLE_BLOCK", "msg"),
        ]
        expected = [
            {"rule_id": "SPQA-001", "sheet_id": "S-101", "element_id": "C1"},
            {"rule_id": "SPQA-003", "sheet_id": "S-101", "element_id": "M1"},
        ]
        report = evaluate_findings(predicted, expected)
        self.assertEqual(report.true_positives, 1)
        self.assertEqual(report.false_positives, 2)
        self.assertEqual(report.false_negatives, 1)
        self.assertAlmostEqual(report.precision, 1 / 3, places=3)
        self.assertAlmostEqual(report.recall, 0.5, places=3)
        self.assertAlmostEqual(report.f1, 0.4, places=3)

    def test_synthetic_rc_frame_fixture_perfect_score(self) -> None:
        ds_data = json.loads((FIXTURE_DIR / "drawing_set.json").read_text(encoding="utf-8"))
        gt_data = json.loads((FIXTURE_DIR / "ground_truth.json").read_text(encoding="utf-8"))
        findings = run_all_rules(DrawingSet.from_dict(ds_data))
        report = evaluate_findings(findings, gt_data["expected_findings"])
        self.assertEqual(report.true_positives, 5)
        self.assertEqual(report.false_positives, 0)
        self.assertEqual(report.false_negatives, 0)
        self.assertEqual(report.precision, 1.0)
        self.assertEqual(report.recall, 1.0)
        self.assertEqual(report.f1, 1.0)


if __name__ == "__main__":
    unittest.main()
