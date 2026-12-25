"""Unit tests for the deterministic structural drawing QA rule engine."""

from __future__ import annotations

import unittest

from structplan_qa.models import (
    Callout,
    DimensionChain,
    DrawingSet,
    LevelMarker,
    MaterialSpec,
    Sheet,
    TitleBlock,
)
from structplan_qa.rules import (
    check_callout_graph_integrity,
    check_dimension_chains,
    check_level_consistency,
    check_material_consistency,
    check_title_block_completeness,
    run_all_rules,
)


def _clean_title_block() -> TitleBlock:
    return TitleBlock(scale="1:50", revision="Rev 0", date="2026-12-01", checked_by="J.P.")


def _clean_drawing_set() -> DrawingSet:
    return DrawingSet(
        project_name="Clean Benchmark",
        design_code="ACI 318-19",
        units="SI",
        sheets=(
            Sheet(
                sheet_id="S-001",
                title="Notes",
                discipline="Structural",
                title_block=_clean_title_block(),
                materials=(
                    MaterialSpec("M1", "beams", fc_mpa=28.0, fy_mpa=420.0),
                ),
                levels=(LevelMarker("LV1", "L2", 3.5),),
            ),
            Sheet(
                sheet_id="S-101",
                title="Plan",
                discipline="Structural",
                title_block=_clean_title_block(),
                declared_details=("D-01",),
                materials=(
                    MaterialSpec("M2", "beams", fc_mpa=28.0, fy_mpa=420.0),
                ),
                callouts=(Callout("C1", "S-101", "D-01"),),
                dimension_chains=(DimensionChain("DIM1", (3.0, 4.5), 7.5, "m"),),
                levels=(LevelMarker("LV2", "L2", 3.5),),
            ),
        ),
    )


class TestRulesEngine(unittest.TestCase):
    def test_clean_drawing_set_passes_all_rules(self) -> None:
        self.assertEqual(run_all_rules(_clean_drawing_set()), [])

    def test_callout_missing_sheet_and_detail(self) -> None:
        ds = DrawingSet(
            project_name="Callout Test",
            design_code="ACI 318-19",
            units="SI",
            sheets=(
                Sheet(
                    sheet_id="S-101",
                    title="Plan",
                    discipline="Structural",
                    title_block=_clean_title_block(),
                    callouts=(
                        Callout("C-SHEET", "S-999", "D-01"),
                        Callout("C-DETAIL", "S-101", "D-404"),
                    ),
                    declared_details=("D-01",),
                ),
            ),
        )
        findings = check_callout_graph_integrity(ds)
        self.assertEqual({f.element_id for f in findings}, {"C-SHEET", "C-DETAIL"})
        self.assertTrue(all(f.rule_id == "SPQA-001" for f in findings))

    def test_dimension_chain_mismatch(self) -> None:
        ds = DrawingSet(
            project_name="Dim Test",
            design_code="ACI 318-19",
            units="SI",
            sheets=(
                Sheet(
                    sheet_id="S-101",
                    title="Plan",
                    discipline="Structural",
                    title_block=_clean_title_block(),
                    dimension_chains=(
                        DimensionChain("OK", (2.0, 3.0), 5.0, "m"),
                        DimensionChain("BAD", (2.0, 3.1), 5.0, "m"),
                    ),
                ),
            ),
        )
        findings = check_dimension_chains(ds)
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].element_id, "BAD")
        self.assertEqual(findings[0].rule_id, "SPQA-002")

    def test_material_conflict_fc_and_fy(self) -> None:
        ds = DrawingSet(
            project_name="Mat Test",
            design_code="ACI 318-19",
            units="SI",
            sheets=(
                Sheet(
                    sheet_id="S-001",
                    title="Notes",
                    discipline="Structural",
                    title_block=_clean_title_block(),
                    materials=(MaterialSpec("M-BASE", "walls", fc_mpa=35.0, fy_mpa=420.0),),
                ),
                Sheet(
                    sheet_id="S-101",
                    title="Plan",
                    discipline="Structural",
                    title_block=_clean_title_block(),
                    materials=(MaterialSpec("M-BAD", "walls", fc_mpa=28.0, fy_mpa=500.0),),
                ),
            ),
        )
        findings = check_material_consistency(ds)
        self.assertEqual(len(findings), 2)
        self.assertTrue(all(f.rule_id == "SPQA-003" for f in findings))

    def test_title_block_missing_fields(self) -> None:
        ds = DrawingSet(
            project_name="TB Test",
            design_code="ACI 318-19",
            units="SI",
            sheets=(
                Sheet(
                    sheet_id="S-201",
                    title="Details",
                    discipline="Structural",
                    title_block=TitleBlock(scale="1:20", revision="", date="2026-12-01", checked_by=None),
                ),
            ),
        )
        findings = check_title_block_completeness(ds)
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].rule_id, "SPQA-004")
        self.assertIn("revision", findings[0].message)
        self.assertIn("checked_by", findings[0].message)

    def test_level_elevation_conflict(self) -> None:
        ds = DrawingSet(
            project_name="Level Test",
            design_code="ACI 318-19",
            units="SI",
            sheets=(
                Sheet(
                    sheet_id="S-001",
                    title="Notes",
                    discipline="Structural",
                    title_block=_clean_title_block(),
                    levels=(LevelMarker("L-BASE", "ROOF", 7.0),),
                ),
                Sheet(
                    sheet_id="S-201",
                    title="Section",
                    discipline="Structural",
                    title_block=_clean_title_block(),
                    levels=(LevelMarker("L-BAD", "ROOF", 7.15),),
                ),
            ),
        )
        findings = check_level_consistency(ds)
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].rule_id, "SPQA-005")
        self.assertEqual(findings[0].element_id, "L-BAD")


if __name__ == "__main__":
    unittest.main()
