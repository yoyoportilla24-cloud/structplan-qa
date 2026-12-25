"""Spatial tiling planner and optional PyMuPDF vector text block extractor."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class TileBox:
    """Axis-aligned bounding box of a sheet tile in global page coordinates."""

    row: int
    col: int
    x0: float
    y0: float
    x1: float
    y1: float

    @property
    def width(self) -> float:
        return self.x1 - self.x0

    @property
    def height(self) -> float:
        return self.y1 - self.y0


def compute_spatial_tiles(
    page_width: float,
    page_height: float,
    tile_size: float = 1024.0,
    overlap: float = 128.0,
) -> list[TileBox]:
    """Partition a drawing sheet into overlapping tiles covering 100% of the page.

    Parameters
    ----------
    page_width:
        Total width of the sheet in page units (e.g., PDF points or pixels).
    page_height:
        Total height of the sheet in page units.
    tile_size:
        Target side length of each square tile. Must be positive.
    overlap:
        Overlap between adjacent tiles so edge annotations are never clipped.
        Must be non-negative and strictly smaller than ``tile_size``.
    """
    if page_width <= 0 or page_height <= 0:
        raise ValueError("page_width and page_height must be positive")
    if tile_size <= 0:
        raise ValueError("tile_size must be positive")
    if overlap < 0 or overlap >= tile_size:
        raise ValueError("overlap must satisfy 0 <= overlap < tile_size")

    stride = tile_size - overlap
    x_starts = _axis_starts(page_width, tile_size, stride)
    y_starts = _axis_starts(page_height, tile_size, stride)

    tiles: list[TileBox] = []
    for row, y0 in enumerate(y_starts):
        y1 = min(y0 + tile_size, page_height)
        for col, x0 in enumerate(x_starts):
            x1 = min(x0 + tile_size, page_width)
            tiles.append(TileBox(row=row, col=col, x0=x0, y0=y0, x1=x1, y1=y1))
    return tiles


def _axis_starts(total: float, tile_size: float, stride: float) -> list[float]:
    if total <= tile_size:
        return [0.0]
    starts: list[float] = []
    pos = 0.0
    while pos + tile_size < total:
        starts.append(pos)
        pos += stride
    last = max(0.0, total - tile_size)
    if not starts or abs(starts[-1] - last) > 1e-6:
        starts.append(last)
    return starts


def extract_pdf_text_blocks(pdf_path: str | Path) -> list[dict[str, Any]]:
    """Extract text blocks with global coordinates from a vector PDF using PyMuPDF.

    Requires the optional ``pdf`` extra (``pip install "structplan-qa[pdf]"``).
    """
    try:
        import pymupdf  # type: ignore[import-not-found]
    except ImportError as exc:
        raise ImportError(
            "PyMuPDF is required for extract_pdf_text_blocks. "
            'Install it with: pip install "structplan-qa[pdf]"'
        ) from exc

    pages: list[dict[str, Any]] = []
    with pymupdf.open(str(pdf_path)) as doc:
        for page_index, page in enumerate(doc):
            blocks = []
            for x0, y0, x1, y1, text, *_ in page.get_text("blocks"):
                cleaned = str(text).strip()
                if cleaned:
                    blocks.append(
                        {
                            "x0": round(float(x0), 2),
                            "y0": round(float(y0), 2),
                            "x1": round(float(x1), 2),
                            "y1": round(float(y1), 2),
                            "text": cleaned,
                        }
                    )
            pages.append(
                {
                    "page_index": page_index,
                    "width": float(page.rect.width),
                    "height": float(page.rect.height),
                    "blocks": blocks,
                }
            )
    return pages
