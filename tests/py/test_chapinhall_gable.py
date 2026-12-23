"""The old hall's gable with its portal, balcony and reliefs: closed, on the measured places, the
same on both sides of its axis, and no face in the plane of another."""

import json
import sys
import unittest
from pathlib import Path

SCRIPTED = Path(__file__).parents[2] / "blender/scripted"
sys.path[:0] = [str(Path(__file__).parent), str(SCRIPTED)]

from chapinhall import gable, ironwork, letters, portal, reliefs  # noqa: E402
from facade import patchwork  # noqa: E402
from facade.carved import Side  # noqa: E402
from facade.lines import Line  # noqa: E402
from russhall import carving  # noqa: E402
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

PLAN = json.loads((SCRIPTED / "chapinhall/gable.json").read_text())["buildings"][0]
MADE = gable.parts(PLAN)
PARTS = {label: pieces for label, pieces, _ in MADE}
FACE, AXIS = PLAN["wall"]["u"][0], PLAN["portal"]["at"]


def reach(label, key=None):
    return bounds(faces_of(PARTS[label], key) if key else faces_of(PARTS[label]))


class Gable(unittest.TestCase):
    def test_every_part_is_closed_and_looks_out(self):
        for label, pieces in PARTS.items():
            faces = faces_of(pieces)
            self.assertEqual(loose(faces), [], label)
            for solid in islands(faces):
                self.assertGreater(volume(solid, middle(solid)), 0, (label, middle(solid)))

    def test_no_two_faces_in_view_lie_in_one_plane(self):
        rings = [r for pieces in PARTS.values() for r in faces_of(pieces)]
        # drawn in a little, so that no sample falls on the edge two faces of one plane share
        small = []
        for ring in rings:
            at = [sum(v) / len(ring) for v in zip(*ring, strict=True)]
            small.append(
                [tuple(m + 0.998 * (c - m) for c, m in zip(p, at, strict=True)) for p in ring]
            )
        self.assertEqual(shared_planes(small, rings), [])

    def test_the_coping_has_its_crown_shoulders_and_steps(self):
        top = gable.outline(PLAN)
        self.assertAlmostEqual(max(z for _, z in top), 141.715, delta=0.02)
        self.assertAlmostEqual(top[0][1], 138.815)
        self.assertAlmostEqual(top[0][0] + top[-1][0], 2 * PLAN["coping"]["axis"])
        for (s0, _), (s1, _) in zip(top, top[1:], strict=False):
            self.assertGreaterEqual(s1, s0 - 1e-6)
        s, _, _ = reach("_coping")
        self.assertLess(s[0], PLAN["wall"]["s"][0])
        self.assertGreater(s[1], PLAN["wall"]["s"][1])

    def test_the_windows_lie_where_the_photographs_have_them(self):
        found = openings(PARTS["_walls"], Side(FACE, 0).line, 0.6)
        panes = [(round((a0 + a1) / 2, 2), round(z0, 1)) for a0, a1, z0, _, _ in found]
        for s in (20.63, 26.7):
            self.assertIn((s, 135.7), panes)
        for s in (20.65, 26.75):
            self.assertIn((s, 129.5), panes)

    def test_the_gable_is_the_same_on_both_sides(self):
        for label in ("_reliefs", "_portal", "_portal_carving"):
            (s0, s1), _, _ = reach(label, "carving")
            self.assertAlmostEqual((s0 + s1) / 2, AXIS, delta=0.01, msg=label)

    def test_the_balcony_stands_before_the_windows(self):
        _, (u0, _), _ = reach("_iron", "iron")
        self.assertAlmostEqual(u0, FACE - PLAN["balcony"]["out"] - 0.02, delta=0.01)
        (s0, s1), _, (_, top) = reach("_iron", "iron_worn")
        self.assertAlmostEqual(top, PLAN["balcony"]["rail"], delta=0.001)
        self.assertLess(s0, 20.3)
        self.assertGreater(s1, 27.1)

    def test_the_name_has_ten_letters_and_the_p_its_eye(self):
        self.assertEqual(len(islands(faces_of(PARTS["_reliefs"], "letter"))), 10)
        whole = patchwork.area(letters.SHAPES["P"][0])
        self.assertLess(sum(patchwork.area(r) for r in letters.glyph("P")), 0.85 * whole)

    def test_the_portal_fills_its_outline(self):
        pieces, whole = portal.front(PLAN["portal"])
        self.assertAlmostEqual(
            sum(patchwork.area(p.ring) for p in pieces), patchwork.area(whole), delta=0.001
        )

    def test_the_budget(self):
        rods = sum(len(r) for _, _, r in MADE)
        faces = [r for pieces in PARTS.values() for r in faces_of(pieces)]
        self.assertLess(sum(len(r) - 2 for r in faces) + 20 * rods, 42500)


class Reliefs(unittest.TestCase):
    def test_every_shape_is_a_closed_solid_that_looks_out(self):
        made = {
            "foliage": reliefs.foliage(0.2, 0.4, 0.03),
            "flowers": reliefs.quarter(reliefs.flowers(1.0, 0.125, 0.1, 0.02)),
            "border": reliefs.border(2.0, 0.5, 0.09, 0.08, 0.02),
            "spandrel": reliefs.both(reliefs.spandrel(0.02)),
            "swans": reliefs.swans(0.03),
            "arms": reliefs.arms(0.03),
            "lunette": reliefs.lunette(0.03),
        }
        for name, shapes in made.items():
            for shape in shapes:
                self.assertEqual(loose(shape), [], name)
                self.assertGreater(volume(shape, middle(shape)), 0, name)

    def test_a_bent_bar_is_a_bar_all_round(self):
        line = Line((0.0, 0.0), 0.0)
        for ring in (ironwork._heart(1), ironwork._heart(-1), ironwork._diamond(0.045, 0.035)):
            bar = ironwork._open(line, (0.0, 0.0), ring, 0.28, (0.05, 0.06))
            flat = [r for r in bar if len({round(p[1], 4) for p in r}) == 1]
            around = patchwork.area(ring) * (1 - 0.72**2)
            areas = [patchwork.area([(p[0], p[2]) for p in r]) for r in flat]
            self.assertAlmostEqual(sum(map(abs, areas)), 2 * around, delta=1e-6)

    def test_a_relief_keeps_to_its_panel(self):
        relief = PLAN["bay"]["relief"]
        laid = carving.laid(reliefs.swans(0.03), lambda x, y, h: (x, y, h))
        (x0, x1), (y0, y1), _ = bounds(laid)
        half, tall = relief["half"] - relief["edge"], relief["z"][1] - relief["z"][0]
        self.assertGreater(x0, -half)
        self.assertLess(x1, half)
        self.assertLess(max(-y0, y1), tall / 2 - relief["edge"])


if __name__ == "__main__":
    unittest.main()
