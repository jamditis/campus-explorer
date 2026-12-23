"""The old hall of Chapin Hall: closed walls, the windows of all three fronts where the photographs
have them, blind arches, strings and the bay in the north."""

import json
import sys
import unittest
from pathlib import Path

SCRIPTED = Path(__file__).parents[2] / "blender/scripted"
sys.path[:0] = [str(Path(__file__).parent), str(SCRIPTED)]

from chapinhall import hall, sashes  # noqa: E402
from facade import patchwork, relief  # noqa: E402
from facade.carved import Side  # noqa: E402
from facade.lines import Line  # noqa: E402
from solids import (  # noqa: E402
    bounds,
    faces_of,
    islands,
    loose,
    middle,
    openings,
    shared_planes,
    volume,
)

PLAN = json.loads((SCRIPTED / "chapinhall/hall.json").read_text())["buildings"][0]
PARTS = {label: pieces for label, pieces, _ in hall.parts(PLAN)}
SASH = PLAN["sash"]


class Sash(unittest.TestCase):
    def test_both_kinds_of_window_show_two_panes_and_a_casing(self):
        a, z = (2.0, 2.985), (5.0, 6.6)
        flat = relief.skin(Line((0, 0), 0), (0, 5), (0, 8), sashes.patches(a, z, SASH))
        for crown in (False, True):
            pieces, outline = sashes.pieces(a, z, SASH, 0.03, crown)
            made = patchwork.skin(Line((0, 0), 0), pieces, 1.0)
            self.assertEqual(loose([r for faces in made.values() for r in faces]), [])
            self.assertEqual(len(made["glass"]), 2)
            self.assertAlmostEqual(max(h for _, h in outline), 6.6)
            for wide in (0, 1):  # the lower pane is the same in the flat-headed patches
                low = [min(p[wide * 2] for p in ring) for ring in made["glass"]]
                self.assertAlmostEqual(min(low), min(p[wide * 2] for r in flat["glass"] for p in r))

    def test_the_lower_sash_is_heavier_and_stands_further_out(self):
        glass = patchwork.skin(Line((0, 0), 0), sashes.pieces((0, 1), (0, 1.6), SASH)[0])["glass"]
        low, high = sorted(glass, key=lambda ring: ring[0][2])
        self.assertLess(low[0][1], high[0][1])
        self.assertLess(bounds([low])[0][1], bounds([high])[0][1])


class Hall(unittest.TestCase):
    def test_every_part_is_closed_and_looks_out(self):
        for label, pieces in PARTS.items():
            faces = faces_of(pieces)
            self.assertEqual(loose(faces), [], label)
            for solid in islands(faces):
                self.assertGreater(volume(solid, middle(solid)), 0, label)

    def test_the_walls_stand_on_their_planes(self):
        s, u, z = bounds(faces_of(PARTS["_walls"]))
        self.assertEqual(s, tuple(PLAN["walls"]["s"]))
        self.assertEqual(u[0], PLAN["walls"]["u"][0])
        self.assertAlmostEqual(u[1], PLAN["walls"]["u"][1] + PLAN["terrace_door"]["arch"]["out"])
        self.assertLessEqual(z[0], 124.7 - 0.4)

    def test_the_court_front_has_four_rows_of_fourteen_windows(self):
        panes = openings(PARTS["_walls"], Side(PLAN["walls"]["u"][0], 0).line)
        halves = PLAN["axes"]["east"]
        axes = [sum(p) / 2 for half in halves.values() for p in half]
        for row, z in PLAN["rows"]["east"].items():
            level = sum(z) / 2
            found = [(a0 + a1) / 2 for a0, a1, z0, z1, _ in panes if z0 < level + 0.1 < z1]
            self.assertEqual(len(found), 14, row)
            for a, b in zip(sorted(axes), sorted(found), strict=True):
                self.assertAlmostEqual(a, b, delta=0.005)

    def test_the_yard_front_has_its_windows_and_its_door(self):
        panes = openings(PARTS["_walls"], Side(PLAN["walls"]["u"][1], 180).line)
        rows, first = PLAN["rows"]["west"], PLAN["west_first_row"]
        for row, count in (("second", 13), ("third", 13), ("first", 9)):
            level = sum(rows[row]) / 2 + 0.1
            self.assertEqual(sum(z0 < level < z1 for *_, z0, z1, _ in panes), count, row)
        door = [p for p in panes if p[0] < -first["door"] < p[1] and p[3] < 131]
        self.assertEqual(len(door), 1)

    def test_no_window_is_drawn_that_no_photograph_shows(self):
        s0 = PLAN["walls"]["s"][0]
        south = [r for r in faces_of(PARTS["_walls"]) if all(p[0] == s0 for p in r)]
        self.assertEqual(len(south), 1)
        self.assertEqual(openings(PARTS["_walls"], Side(s0, 270).line), [])

    def test_the_string_goes_round_and_carries_teeth_where_they_are_seen(self):
        s, u, z = bounds(faces_of(PARTS["_strings"]))
        out = max(o for o, _ in PLAN["string"]["profile"])
        self.assertAlmostEqual(s[0], PLAN["walls"]["s"][0] - out)
        self.assertAlmostEqual(u[1], PLAN["walls"]["u"][1] + out)
        self.assertLess(z[1] - PLAN["rows"]["east"]["second"][0], 0.02)

    def test_no_two_faces_in_view_lie_in_one_plane(self):
        rings = [r for pieces in PARTS.values() for r in faces_of(pieces)]
        self.assertEqual(shared_planes(rings, rings), [])


if __name__ == "__main__":
    unittest.main()
