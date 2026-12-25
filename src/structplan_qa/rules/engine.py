"""Pure-Python deterministic QA rule engine for structural drawing sets."""

from __future__ import annotations

from collections import defaultdict

from structplan_qa.models import DrawingSet, Finding

REQUIRED_TITLE_BLOCK_FIELDS = ("scale", "revision", "date", "checked_by")


def check_callout_graph_integrity(drawing_set: DrawingSet) -> list[Finding]:
    """SPQA-001: Ensure every section/detail callout resolves to a valid sheet and detail."""
    sheet_map = {sheet.sheet_id: sheet for sheet in drawing_set.sheets}
    findings: list[Finding] = []

    for sheet in drawing_set.sheets:
        for callout in sheet.callouts:
            target = sheet_map.get(callout.target_sheet)
            if target is None:
                findings.append(
                    Finding(
                        rule_id="SPQA-001",
                        check_name="callout_graph_integrity",
                        severity="ERROR",
                        sheet_id=sheet.sheet_id,
                        element_id=callout.element_id,
                        message=(
                            f"Callout references missing target sheet '{callout.target_sheet}'."
                        ),
                    )
                )
            elif callout.target_detail and callout.target_detail not in target.declared_details:
                findings.append(
                    Finding(
                        rule_id="SPQA-001",
                        check_name="callout_graph_integrity",
                        severity="ERROR",
                        sheet_id=sheet.sheet_id,
                        element_id=callout.element_id,
                        message=(
                            f"Callout references undeclared detail '{callout.target_detail}' "
                            f"on sheet '{callout.target_sheet}'."
                        ),
                    )
                )
    return findings


def check_dimension_chains(
    drawing_set: DrawingSet, tolerance: float = 1e-3
) -> list[Finding]:
    """SPQA-002: Verify partial dimension sums match the declared overall dimension."""
    findings: list[Finding] = []
    for sheet in drawing_set.sheets:
        for chain in sheet.dimension_chains:
            partial_sum = sum(chain.partial_values)
            diff = abs(partial_sum - chain.overall_value)
            if diff > tolerance:
                findings.append(
                    Finding(
                        rule_id="SPQA-002",
                        check_name="dimension_chain_consistency",
                        severity="ERROR",
                        sheet_id=sheet.sheet_id,
                        element_id=chain.element_id,
                        message=(
                            f"Sum of partials ({partial_sum:.4g} {chain.unit}) does not match "
                            f"overall ({chain.overall_value:.4g} {chain.unit}); "
                            f"delta={diff:.4g} {chain.unit}."
                        ),
                    )
                )
    return findings


def check_material_consistency(drawing_set: DrawingSet) -> list[Finding]:
    """SPQA-003: Flag conflicting concrete/steel specs across sheets per element group."""
    fc_by_group: dict[str, list[tuple[str, str, float]]] = defaultdict(list)
    fy_by_group: dict[str, list[tuple[str, str, float]]] = defaultdict(list)

    for sheet in drawing_set.sheets:
        for mat in sheet.materials:
            if mat.fc_mpa is not None:
                fc_by_group[mat.element_group].append((sheet.sheet_id, mat.element_id, mat.fc_mpa))
            if mat.fy_mpa is not None:
                fy_by_group[mat.element_group].append((sheet.sheet_id, mat.element_id, mat.fy_mpa))

    findings: list[Finding] = []
    findings.extend(_compare_group_specs(fc_by_group, "fc_mpa", "MPa"))
    findings.extend(_compare_group_specs(fy_by_group, "fy_mpa", "MPa"))
    return findings


def _compare_group_specs(
    grouped: dict[str, list[tuple[str, str, float]]],
    spec_name: str,
    unit: str,
) -> list[Finding]:
    findings: list[Finding] = []
    for group, entries in sorted(grouped.items()):
        unique_values = sorted({round(val, 4) for _, _, val in entries})
        if len(unique_values) <= 1:
            continue
        # Treat the first sheet entry as the baseline (typically General Structural Notes).
        base_sheet, _, base_val = entries[0]
        for sheet_id, element_id, val in entries[1:]:
            if abs(val - base_val) > 1e-4:
                findings.append(
                    Finding(
                        rule_id="SPQA-003",
                        check_name="material_spec_consistency",
                        severity="ERROR",
                        sheet_id=sheet_id,
                        element_id=element_id,
                        message=(
                            f"Material conflict for '{group}' ({spec_name}): "
                            f"{val:.4g} {unit} differs from baseline "
                            f"{base_val:.4g} {unit} on sheet '{base_sheet}'."
                        ),
                    )
                )
    return findings


def check_title_block_completeness(drawing_set: DrawingSet) -> list[Finding]:
    """SPQA-004: Ensure required title block metadata fields are populated on every sheet."""
    findings: list[Finding] = []
    for sheet in drawing_set.sheets:
        missing = [
            field_name
            for field_name in REQUIRED_TITLE_BLOCK_FIELDS
            if not str(getattr(sheet.title_block, field_name) or "").strip()
        ]
        if missing:
            findings.append(
                Finding(
                    rule_id="SPQA-004",
                    check_name="title_block_completeness",
                    severity="WARNING",
                    sheet_id=sheet.sheet_id,
                    element_id="TITLE_BLOCK",
                    message=f"Missing required title block fields: {', '.join(missing)}.",
                )
            )
    return findings


def check_level_consistency(
    drawing_set: DrawingSet, tolerance: float = 1e-3
) -> list[Finding]:
    """SPQA-005: Flag elevation mismatches for the same named level across sheets."""
    by_level: dict[str, list[tuple[str, str, float]]] = defaultdict(list)
    for sheet in drawing_set.sheets:
        for lv in sheet.levels:
            by_level[lv.level_name].append((sheet.sheet_id, lv.element_id, lv.elevation_m))

    findings: list[Finding] = []
    for level_name, entries in sorted(by_level.items()):
        base_sheet, _, base_elev = entries[0]
        for sheet_id, element_id, elev in entries[1:]:
            diff = abs(elev - base_elev)
            if diff > tolerance:
                findings.append(
                    Finding(
                        rule_id="SPQA-005",
                        check_name="level_elevation_consistency",
                        severity="ERROR",
                        sheet_id=sheet_id,
                        element_id=element_id,
                        message=(
                            f"Level '{level_name}' elevation {elev:.4g} m differs from "
                            f"baseline {base_elev:.4g} m on sheet '{base_sheet}' "
                            f"(delta={diff:.4g} m)."
                        ),
                    )
                )
    return findings


def run_all_rules(
    drawing_set: DrawingSet,
    dim_tolerance: float = 1e-3,
    level_tolerance: float = 1e-3,
) -> list[Finding]:
    """Execute all deterministic structural drawing QA rules and return sorted findings."""
    findings: list[Finding] = []
    findings.extend(check_callout_graph_integrity(drawing_set))
    findings.extend(check_dimension_chains(drawing_set, tolerance=dim_tolerance))
    findings.extend(check_material_consistency(drawing_set))
    findings.extend(check_title_block_completeness(drawing_set))
    findings.extend(check_level_consistency(drawing_set, tolerance=level_tolerance))
    findings.sort(key=lambda f: (f.rule_id, f.sheet_id, f.element_id))
    return findings
