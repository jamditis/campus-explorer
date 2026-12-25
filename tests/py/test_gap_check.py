"""Slits between areas (tools/evidence/gap_check.py)."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools" / "evidence"))

import gap_check  # noqa: E402

try:
    from shapely.geometry import box
except ImportError:
    box = None


def sheet(x0, y0, x1, y1):
    """Two triangles that lie flat over a box."""
    a, b, c, d = (x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)
    return np.array([[a, b, c], [a, c, d]], "f4")


class GapCheck(unittest.TestCase):
    def test_a_point_under_a_surface_is_covered_whichever_way_it_faces(self):
        points = np.array([[0.5, 0.5], [1.5, 0.5], [2.5, 0.5], [0.5, 3.0]])
        back = sheet(2, 0, 3, 1)[:, ::-1]
        done = gap_check.covered(points, [sheet(0, 0, 1, 1), back])
        self.assertEqual(done.tolist(), [True, False, True, False])

    def test_a_place_is_open_when_one_of_its_three_points_is(self):
        owners = [("a", "b", 0, 0)] * 3 + [("a", "b", 0, 0.25)] * 3
        done = np.array([True, True, True, True, False, True])
        self.assertEqual(gap_check.report(owners, done), {("a", "b"): [2, [(0, 0.25)]]})

    def test_a_hole_with_a_step_over_it_is_not_bare(self):
        found = [dict(kind="hole", x=x, y=0.5, m2=1) for x in (0.5, 5.5)]
        found.append(dict(kind="step", x=9, y=9, m2=1))
        with tempfile.TemporaryDirectory() as tmp:
            dump, holes = Path(tmp), Path(tmp) / "holes.json"
            holes.write_text(json.dumps(dict(found=found)))
            step, skirt = sheet(0, 0, 1, 1), sheet(-50, -50, 50, 50)
            np.concatenate([step, skirt]).tofile(dump / "tiles.bin")
            meshes = [dict(mesh="step", offset=0, tris=2), dict(mesh="skirt", offset=2, tris=2)]
            (dump / "tiles.json").write_text(json.dumps(dict(entries=meshes)))
            self.assertEqual([f["x"] for f in gap_check.bare(dump, holes)], [5.5])

    @unittest.skipIf(box is None, "needs shapely")
    def test_no_strip_of_ground_is_cut_by_two_areas(self):
        self.assertEqual(gap_check.taken_twice(gap_check.outlines()), [])

    @unittest.skipIf(box is None, "needs shapely")
    def test_two_cuts_that_share_a_strip_are_named(self):
        west, east = box(0, 0, 10, 10), box(10.1, 0, 20, 10)
        areas = {"west": (west, box(0, 0, 10.1, 10)), "east": (east, box(10, 0, 20, 10))}
        ((a, b, both),) = gap_check.taken_twice(areas)
        self.assertEqual((a, b, round(both, 2)), ("east", "west", 1))
        areas["east"] = east, east
        self.assertEqual(gap_check.taken_twice(areas), [])

    @unittest.skipIf(box is None, "needs shapely")
    def test_the_strip_between_two_areas_is_found_and_seen_as_open_or_closed(self):
        areas = {"west": box(0, 0, 10, 10), "east": box(10.1, 0, 20, 10)}
        points, owners = gap_check.places(areas, box(-5, 1, 25, 9))
        self.assertTrue(len(points) and ((points[:, 0] > 10) & (points[:, 0] < 10.1)).all())
        west, east = sheet(0, 0, 10, 10), sheet(10.1, 0, 20, 10)
        (count, holes), *_ = gap_check.report(
            owners, gap_check.covered(points, [west, east])
        ).values()
        self.assertEqual(count, len(holes))
        (_, holes), *_ = gap_check.report(
            owners, gap_check.covered(points, [west, sheet(10, 0, 20, 10)])
        ).values()
        self.assertEqual(holes, [])


if __name__ == "__main__":
    unittest.main()
