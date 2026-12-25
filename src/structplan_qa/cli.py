"""Command-line interface for StructPlanQA."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from structplan_qa.eval import evaluate_findings
from structplan_qa.models import DrawingSet
from structplan_qa.rules import run_all_rules


def _load_drawing_set(path: Path) -> DrawingSet:
    data = json.loads(path.read_text(encoding="utf-8"))
    return DrawingSet.from_dict(data)


def _cmd_audit(args: argparse.Namespace) -> int:
    drawing_set = _load_drawing_set(Path(args.drawing_set))
    findings = run_all_rules(drawing_set)
    if args.json:
        print(json.dumps([f.to_dict() for f in findings], indent=2))
        return 0

    if not findings:
        print("OK: 0 QA findings detected.")
        return 0

    print(f"Found {len(findings)} QA finding(s) in '{drawing_set.project_name}':")
    for f in findings:
        print(f"  [{f.severity}] {f.rule_id} ({f.sheet_id} :: {f.element_id}) — {f.message}")
    return 0


def _cmd_eval(args: argparse.Namespace) -> int:
    fixture_dir = Path(args.fixture_dir)
    drawing_set = _load_drawing_set(fixture_dir / "drawing_set.json")
    ground_truth = json.loads((fixture_dir / "ground_truth.json").read_text(encoding="utf-8"))

    findings = run_all_rules(drawing_set)
    report = evaluate_findings(findings, ground_truth.get("expected_findings", []))

    print(f"Benchmark: {fixture_dir.name}")
    print(
        f"TP={report.true_positives}  FP={report.false_positives}  FN={report.false_negatives}"
    )
    print(
        f"Precision={report.precision:.2f}  Recall={report.recall:.2f}  F1={report.f1:.2f}"
    )
    if report.extra_keys:
        print(f"Unexpected findings (FP): {list(report.extra_keys)}")
    if report.missed_keys:
        print(f"Missed defects (FN): {list(report.missed_keys)}")

    return 0 if report.f1 == 1.0 else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="structplan-qa",
        description="Deterministic structural drawing QA rule engine & eval harness.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_audit = sub.add_parser("audit", help="Run deterministic QA checks on a drawing set JSON.")
    p_audit.add_argument("drawing_set", help="Path to drawing_set.json")
    p_audit.add_argument("--json", action="store_true", help="Emit findings as JSON.")
    p_audit.set_defaults(func=_cmd_audit)

    p_eval = sub.add_parser("eval", help="Score QA rules against a golden fixture directory.")
    p_eval.add_argument("fixture_dir", help="Directory with drawing_set.json and ground_truth.json")
    p_eval.set_defaults(func=_cmd_eval)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
