"""The old hall's roofs, dormers and small towers: closed, on the measured planes, open where the
gable and the towers stand, and no face in the plane of another."""

import json
import sys
import unittest
from pathlib import Path

SCRIPTED = Path(__file__).parents[2] / "blender/scripted"
sys.path[:0] = [str(Path(__file__).parent), str(SCRIPTED)]

from chapinhall import gable, hall, quatrefoil, roofs, towers  # noqa: E402
from facade import patchwork  # noqa: E402
from facade.carved import Side  # noqa: E402
from facade.lines import Line  # noqa: E402
from solids import (  # noqa: E402
    bounds,
    faces_of,
    height,
    islands,
    loose,
    middle,
    openings,
    shared_planes,
    volume,
)


def plan(name):
    return json.loads((SCRIPTED / f"chapinhall/{name}.json").read_text())["buildings"][0]


def shrunk(ring):
    """A face drawn in a little, so that no sample of the plane check falls on the edge that two
    faces of one plane share, where it would count for both."""
    middle = [sum(v) / len(ring) for v in zip(*ring, strict=True)]
    return [tuple(m + 0.998 * (c - m) for c, m in zip(p, middle, strict=True)) for p in ring]


HALL, ROOFS, TOWERS = plan("hall"), plan("roofs"), plan("towers")
UP = {label: pieces for label, pieces, _ in roofs.parts(ROOFS)}
SMALL = {label: pieces for label, pieces, _ in towers.parts(TOWERS)}


class Roofs(unittest.TestCase):
    def test_every_part_is_closed_and_looks_out(self):
        for label, pieces in (UP | SMALL).items():
            faces = faces_of(pieces)
            self.assertEqual(loose(faces), [], label)
            for solid in islands(faces):
                self.assertGreater(volume(solid, middle(solid)), 0, label)

    def test_the_slopes_lie_where_the_scan_has_them(self):
        tiles = faces_of([UP["_main"][0]])
        m = ROOFS["main"]
        for s, u in ((14.0, 3.0), (33.0, 11.0), (2.0, 7.0), (45.5, 8.0)):
            into = min(s - 0.17, 47.12 - s, u - 0.21, 14.68 - u)
            self.assertAlmostEqual(height(tiles, s, u), 136.85 + m["slope"] * into, delta=0.06)

    def test_the_roof_is_open_for_the_gable_and_the_towers(self):
        tiles = faces_of([UP["_main"][0]])
        self.assertIsNone(height(tiles, 23.6, 0.5))
        self.assertIsNotNone(height(tiles, 12.0, 0.5))
        for tower in ("middle", "north"):
            s = sum(TOWERS[tower]["walls"]["s"]) / 2
            self.assertIsNone(height(tiles, s, 14.5))

    def test_the_cross_roof_ends_just_past_the_gable(self):
        """A wider one shows a sheet of metal beside the gable that is not there."""
        (s0, s1), _, _ = bounds(faces_of([UP["_cross"][0]]))
        g0, g1 = ROOFS["main"]["gable"]["s"]
        for past in (g0 - s0, s1 - g1):
            self.assertTrue(0.1 < past < 0.3, past)

    def test_the_brackets_hang_beside_the_windows(self):
        arms = [r for r in faces_of(UP["_eave"]) if len(r) == len(ROOFS["brackets"]["profile"])]
        east = {round(r[0][0], 2) for r in arms if max(p[1] for p in r) < 2 and r[0][0] > 2}
        a, b = HALL["axes"]["east"]["south_half"][-1]
        for edge in (a - 0.1 - 0.07, b + 0.1 + 0.07):
            self.assertIn(round(edge, 2), east)

    def test_there_are_twelve_dormers(self):
        knobs = [
            ring for ring in faces_of(UP["_dormers"], "tile")
            if len(ring) == 10 and max(p[2] for p in ring) - min(p[2] for p in ring) < 1e-6
        ]  # fmt: skip
        self.assertEqual(len(knobs) / 2, 12)


class Towers(unittest.TestCase):
    def test_the_quatrefoil_closes_and_has_four_lobes(self):
        q, line = TOWERS["quatrefoil"], Line((0, 0), 0)
        pieces, outline = quatrefoil.window((2.0, 3.0), q)
        made = patchwork.skin(line, pieces, 1.0)
        self.assertEqual(loose([r for faces in made.values() for r in faces]), [])
        for k in (0, 1):
            wide = max(p[k] for p in outline) - min(p[k] for p in outline)
            self.assertAlmostEqual(wide, 2 * (q["lobe"] + q["off"]))
        self.assertEqual(len(made["glass"]), 5)
        self.assertEqual(loose(quatrefoil.moulding(line, (2.0, 3.0), q)), [])

    def test_two_towers_look_over_the_yard(self):
        for name in ("middle", "north"):
            t = TOWERS[name]
            line = Side(t["walls"]["u"][1], 180).line
            panes = openings(SMALL["_" + name], line, 0.5)
            self.assertEqual(len(panes), 5)
            a0, z0 = (min(p[k] for p in panes) for k in (0, 2))
            a1, z1 = (max(p[k] for p in panes) for k in (1, 3))
            self.assertAlmostEqual(-(a0 + a1) / 2, t["window"][0], delta=0.01)
            self.assertAlmostEqual((z0 + z1) / 2, t["window"][1], delta=0.01)
        self.assertEqual(openings(SMALL["_stair_UNVERIFIED"], Side(9.75, 180).line, 0.5), [])

    def test_the_shafts_go_through_the_eave_and_stand_in_the_hall(self):
        for name in ("middle", "north"):
            w = TOWERS[name]["walls"]
            self.assertLess(w["u"][0], HALL["walls"]["u"][1])
            self.assertGreater(w["u"][1], HALL["walls"]["u"][1])
        self.assertEqual(bounds(faces_of(SMALL["_stair_UNVERIFIED"], "wall"))[2][0], 123.5)


class Together(unittest.TestCase):
    def test_no_two_faces_in_view_lie_in_one_plane(self):
        parts = [*UP.values(), *SMALL.values()]
        for module, p in ((hall, HALL), (gable, plan("gable"))):
            parts += [pieces for _, pieces, _ in module.parts(p)]
        rings = [r for pieces in parts for r in faces_of(pieces)]
        self.assertEqual(shared_planes([shrunk(r) for r in rings], rings), [])


if __name__ == "__main__":
    unittest.main()
