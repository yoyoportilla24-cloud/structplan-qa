"""Typed data models for structured drawing sets, QA findings, and eval reports."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(frozen=True)
class TitleBlock:
    scale: str | None = None
    revision: str | None = None
    date: str | None = None
    checked_by: str | None = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> TitleBlock:
        return cls(
            scale=data.get("scale"),
            revision=data.get("revision"),
            date=data.get("date"),
            checked_by=data.get("checked_by"),
        )


@dataclass(frozen=True)
class MaterialSpec:
    element_id: str
    element_group: str
    fc_mpa: float | None = None
    fy_mpa: float | None = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> MaterialSpec:
        return cls(
            element_id=str(data["element_id"]),
            element_group=str(data["element_group"]).lower(),
            fc_mpa=float(data["fc_mpa"]) if data.get("fc_mpa") is not None else None,
            fy_mpa=float(data["fy_mpa"]) if data.get("fy_mpa") is not None else None,
        )


@dataclass(frozen=True)
class Callout:
    element_id: str
    target_sheet: str
    target_detail: str | None = None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Callout:
        return cls(
            element_id=str(data["element_id"]),
            target_sheet=str(data["target_sheet"]),
            target_detail=str(data["target_detail"]) if data.get("target_detail") else None,
        )


@dataclass(frozen=True)
class DimensionChain:
    element_id: str
    partial_values: tuple[float, ...]
    overall_value: float
    unit: str = "m"

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> DimensionChain:
        return cls(
            element_id=str(data["element_id"]),
            partial_values=tuple(float(v) for v in data["partial_values"]),
            overall_value=float(data["overall_value"]),
            unit=str(data.get("unit", "m")),
        )


@dataclass(frozen=True)
class LevelMarker:
    element_id: str
    level_name: str
    elevation_m: float

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> LevelMarker:
        return cls(
            element_id=str(data["element_id"]),
            level_name=str(data["level_name"]).upper(),
            elevation_m=float(data["elevation_m"]),
        )


@dataclass(frozen=True)
class Sheet:
    sheet_id: str
    title: str
    discipline: str
    title_block: TitleBlock
    declared_details: tuple[str, ...] = field(default_factory=tuple)
    materials: tuple[MaterialSpec, ...] = field(default_factory=tuple)
    callouts: tuple[Callout, ...] = field(default_factory=tuple)
    dimension_chains: tuple[DimensionChain, ...] = field(default_factory=tuple)
    levels: tuple[LevelMarker, ...] = field(default_factory=tuple)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Sheet:
        return cls(
            sheet_id=str(data["sheet_id"]),
            title=str(data["title"]),
            discipline=str(data["discipline"]),
            title_block=TitleBlock.from_dict(data.get("title_block", {})),
            declared_details=tuple(str(d) for d in data.get("declared_details", ())),
            materials=tuple(MaterialSpec.from_dict(m) for m in data.get("materials", ())),
            callouts=tuple(Callout.from_dict(c) for c in data.get("callouts", ())),
            dimension_chains=tuple(
                DimensionChain.from_dict(d) for d in data.get("dimension_chains", ())
            ),
            levels=tuple(LevelMarker.from_dict(lv) for lv in data.get("levels", ())),
        )


@dataclass(frozen=True)
class DrawingSet:
    project_name: str
    design_code: str
    units: str
    sheets: tuple[Sheet, ...]

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> DrawingSet:
        return cls(
            project_name=str(data["project_name"]),
            design_code=str(data["design_code"]),
            units=str(data["units"]),
            sheets=tuple(Sheet.from_dict(s) for s in data.get("sheets", ())),
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class Finding:
    rule_id: str
    check_name: str
    severity: str
    sheet_id: str
    element_id: str
    message: str

    def key(self) -> tuple[str, str, str]:
        return (self.rule_id, self.sheet_id, self.element_id)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class EvalReport:
    true_positives: int
    false_positives: int
    false_negatives: int
    precision: float
    recall: float
    f1: float
    matched_keys: tuple[tuple[str, str, str], ...]
    extra_keys: tuple[tuple[str, str, str], ...]
    missed_keys: tuple[tuple[str, str, str], ...]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
