"""Unit tests for the spatial tiling planner."""

from __future__ import annotations

import unittest

from structplan_qa.ingest import compute_spatial_tiles


class TestSpatialTiler(unittest.TestCase):
    def test_full_coverage_and_overlap_on_large_sheet(self) -> None:
        width, height = 2400.0, 1700.0
        tiles = compute_spatial_tiles(width, height, tile_size=1024.0, overlap=128.0)
        self.assertGreater(len(tiles), 1)
        # Edge boundaries reach 0 and full page dimensions.
        self.assertEqual(min(t.x0 for t in tiles), 0.0)
        self.assertEqual(min(t.y0 for t in tiles), 0.0)
        self.assertEqual(max(t.x1 for t in tiles), width)
        self.assertEqual(max(t.y1 for t in tiles), height)
        # Verify adjacent horizontal tiles overlap by at least 128 units.
        row0 = [t for t in tiles if t.row == 0]
        for left, right in zip(row0, row0[1:]):
            self.assertGreaterEqual(left.x1 - right.x0, 128.0 - 1e-6)

    def test_small_sheet_returns_single_tile(self) -> None:
        tiles = compute_spatial_tiles(600.0, 400.0, tile_size=1024.0, overlap=128.0)
        self.assertEqual(len(tiles), 1)
        self.assertEqual((tiles[0].x0, tiles[0].y0, tiles[0].x1, tiles[0].y1), (0.0, 0.0, 600.0, 400.0))

    def test_invalid_parameters_raise(self) -> None:
        with self.assertRaises(ValueError):
            compute_spatial_tiles(0.0, 100.0)
        with self.assertRaises(ValueError):
            compute_spatial_tiles(1000.0, 1000.0, tile_size=512.0, overlap=512.0)


if __name__ == "__main__":
    unittest.main()
