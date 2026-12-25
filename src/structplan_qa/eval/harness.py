"""Compute precision, recall, and F1 score against ground-truth drawing defects."""

from __future__ import annotations

from typing import Any

from structplan_qa.models import EvalReport, Finding


def evaluate_findings(
    predicted: list[Finding],
    expected: list[dict[str, Any]],
) -> EvalReport:
    """Compare predicted findings to ground-truth defect records.

    Matching is performed deterministically on ``(rule_id, sheet_id, element_id)``.
    """
    pred_keys = {f.key() for f in predicted}
    exp_keys = {
        (str(item["rule_id"]), str(item["sheet_id"]), str(item["element_id"]))
        for item in expected
    }

    matched = sorted(pred_keys & exp_keys)
    extra = sorted(pred_keys - exp_keys)
    missed = sorted(exp_keys - pred_keys)

    tp = len(matched)
    fp = len(extra)
    fn = len(missed)

    precision = tp / (tp + fp) if (tp + fp) > 0 else (1.0 if fn == 0 else 0.0)
    recall = tp / (tp + fn) if (tp + fn) > 0 else 1.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0

    return EvalReport(
        true_positives=tp,
        false_positives=fp,
        false_negatives=fn,
        precision=round(precision, 4),
        recall=round(recall, 4),
        f1=round(f1, 4),
        matched_keys=tuple(matched),
        extra_keys=tuple(extra),
        missed_keys=tuple(missed),
    )
