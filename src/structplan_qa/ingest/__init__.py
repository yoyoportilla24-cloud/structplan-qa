"""Deterministic ingestion helpers (PDF vector extraction and spatial tiling)."""

from structplan_qa.ingest.pdf_vector import TileBox, compute_spatial_tiles, extract_pdf_text_blocks

__all__ = ["TileBox", "compute_spatial_tiles", "extract_pdf_text_blocks"]
