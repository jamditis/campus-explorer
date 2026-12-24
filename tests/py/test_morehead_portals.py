"""Morehead Hall's two portals: the measured heights and depths on the finished faces, and what
the door meets."""

import json
import sys
import unittest
from pathlib import Path

SCRIPTED = Path(__file__).resolve().parents[2] / "blender" / "scripted"
sys.path[:0] = [str(Path(__file__).parent), str(SCRIPTED)]

from facade.lines import Line  # noqa: E402
from moreheadhall import carving, forms, portals, serifs  # noqa: E402
from solids import bounds, faces_of, islands, loose, openings, shared_planes, volume  # noqa: E402

PLAN = json.loads((SCRIPTED / "moreheadhall" / "portals.json").read_text())["buildings"][0]
PARTS = {label: (pieces, rods) for label, pieces, rods in portals.parts(PLAN)}
NORTH, SOUTH = PLAN["at"]


def near(rings, c, half=2.5):
    return [f for f in rings if all(abs(p[0] - c) < half for p in f)]


class Portals(unittest.TestCase):
    def test_the_two_are_twins(self):
        """All but the steps, which follow the ground, and what only the north door has."""
        alone = {"_phone", "_access_sign", "_steps_UNVERIFIED", "_north_door"}
        for label, (made, _) in PARTS.items():
            if label in alone or label == "_south_door_UNVERIFIED":
                continue
            with self.subTest(label):
                one, two = (bounds(near(faces_of(made), c, 4)) for c in (NORTH, SOUTH))
                for (a, b), (c, d), move in zip(one, two, (SOUTH - NORTH, 0, 0), strict=True):
                    self.assertAlmostEqual(a + move, c, places=3)
                    self.assertAlmostEqual(b + move, d, places=3)

    def test_the_outlines_read_in_the_photographs(self):
        gable = near(faces_of(PARTS["_gables"][0], "wall"), NORTH)
        (s0, s1), _, (z0, z1) = bounds(gable)
        self.assertAlmostEqual(s1 - s0, 3.2, delta=0.05)
        self.assertAlmostEqual(z1, 147.46, delta=0.03)
        carved = bounds(near(faces_of(PARTS["_carving_UNVERIFIED"][0], "trim"), NORTH))
        self.assertAlmostEqual(carved[2][1], 148.4, delta=0.04)  # the crest's highest leaf
        crest = near(faces_of(PARTS["_carving_UNVERIFIED"][0]), NORTH)
        out = min(p[1] for f in crest for p in f if p[2] > 148.2)
        self.assertAlmostEqual(out, -0.8, delta=0.03)  # and how far it leans out
        letters = bounds(near(faces_of(PARTS["_doorcases"][0], "letter"), NORTH))
        self.assertAlmostEqual(letters[2][1] - letters[2][0], 0.136, delta=0.01)
        self.assertAlmostEqual(letters[0][1] - letters[0][0], 1.818, delta=0.02)

    def test_the_hollow_curve_of_the_gable_is_as_deep_as_in_the_photograph(self):
        wall = near(faces_of(PARTS["_gables"][0], "wall"), NORTH)
        low = [p for f in wall for p in f if 1.2 < p[0] - NORTH < 1.45 and p[2] > 145.8]
        self.assertAlmostEqual(min(p[2] for p in low), 146.31, delta=0.03)
        waist = [p[0] - NORTH for f in wall for p in f if 146.7 < p[2] < 147.5]
        self.assertAlmostEqual(max(waist), 0.965, delta=0.03)

    def test_the_door_and_the_tall_window_hold_glass(self):
        for c in (NORTH, SOUTH):
            panes = openings(PARTS["_bays"][0], Line((c, PLAN["face"]), 0), 0.4)
            for low, high in ((135.4, 137.6), (139.2, 143.6)):
                held = [p for p in panes if low < p[2] < p[3] < high and abs(p[0]) < 2.5]
                self.assertTrue(held)
                self.assertLess(max(abs(a) for p in held for a in p[:2]), 1.0)

    def test_the_door_step_meets_the_landings_of_the_ground(self):
        """The finished ground lies at 135.25 at the north door and at 135.20 at the south one."""
        for c, ground in ((NORTH, 135.25), (SOUTH, 135.20)):
            step = near(faces_of(PARTS["_steps_UNVERIFIED"][0], "step"), c)
            foot, top = bounds(step)[2]
            self.assertAlmostEqual(top - ground, 0.02, places=3)
            self.assertLess(foot, 134.3)
            leaf = near(faces_of(PARTS["_bays"][0], "door"), c)
            self.assertLess(bounds(leaf)[2][0] - top, 0.03)

    def test_the_door_has_one_leaf_between_two_side_lights(self):
        panes = openings(PARTS["_bays"][0], Line((NORTH, PLAN["face"]), 0), 0.4)
        low = sorted(p[:2] for p in panes if p[3] < 137.6 and abs(p[0]) < 1.1)
        self.assertEqual(len(low), 3)
        self.assertAlmostEqual(low[1][0], -low[1][1], places=3)

    def test_the_tall_window_stands_almost_flush_in_its_frame(self):
        """The photograph from the north-west shows no white reveal beside its timber."""
        frame = near(faces_of(PARTS["_bays"][0], "frame"), NORTH, 0.8)
        front = bounds([f for f in frame if min(p[2] for p in f) > 139])[1][0]
        rim = PLAN["face"] - PLAN["surround"]["steps"][-1][1]
        self.assertTrue(-0.01 < front - rim < 0.06)

    def test_the_eaves_of_the_cornice_reach_as_far_as_measured(self):
        out = min(p[1] for f in near(faces_of(PARTS["_bays"][0], "trim"), NORTH, 4) for p in f)
        self.assertAlmostEqual(PLAN["face"] - out, 0.39, delta=0.01)

    def test_what_is_only_inferred_says_so(self):
        self.assertEqual(
            {label for label in PARTS if label.endswith("_UNVERIFIED")},
            {"_steps_UNVERIFIED", "_south_door_UNVERIFIED", "_carving_UNVERIFIED"},
        )

    def test_the_sign_of_the_phone_is_a_closed_board(self):
        self.assertEqual(loose(faces_of(PARTS["_phone"][0]))[:3], [])

    def test_the_pieces_of_the_carving_close_one_by_one(self):
        flat = near(faces_of(PARTS["_carving_UNVERIFIED"][0], "carved"), NORTH)
        for body in islands(flat):
            self.assertEqual(loose(body), [])
            self.assertGreater(volume(body), 0)

    def test_no_two_faces_of_a_bay_share_a_plane(self):
        made = near(faces_of(PARTS["_bays"][0]), NORTH)
        self.assertEqual(shared_planes(made, made)[:4], [])


class Shapes(unittest.TestCase):
    LINE = Line((0, 0), 0)

    def test_leaf_coil_and_hoop_are_closed_bodies_on_the_wall(self):
        for made in (
            forms.leaf(self.LINE, (0, 0), 1.5, 0.3, 0.1, 0.05),
            forms.coil(self.LINE, (0, 0), 0.1, 0.05, 1),
            forms.coil(self.LINE, (0, 0), 0.05, 0.05, -1, parts=6),
            forms.star(self.LINE, (0, 0), carving.HUSK, 0.05),
            forms.ribbon(self.LINE, [((a, 1), (a, 0)) for a in (0, 1, 2)], 0.05, 0.02),
            forms.across(self.LINE, [(0, 0), (0.2, 0), (0.1, 0.3)], (-0.1, 0.1), 0.1),
            forms.gadroon((0, 0), [(0.1, 0, 0), (0.2, 0.1, 0.2), (0.1, 0.3, 0.1)], 8),
            forms.visage(self.LINE, (0, 0), carving.VISAGE, 0.1, 0.02),
            forms.hoop(self.LINE, (0, 0), (0.3, 0.4), 0.1, 0.1),
            carving.shell(self.LINE, (0, 2), carving.PLUME, 0.02, 0.1),
        ):
            rings = made if isinstance(made, list) else [f for more in made for f in more]
            self.assertEqual(loose(rings)[:3], [])
            self.assertGreater(volume(rings), 0)

    def test_a_traced_leaf_is_lower_in_its_notches(self):
        ring = [(0.3, -0.1), (0.3, 0.1), (0.05, 0.05), (0.1, 0.3), (-0.2, 0.0)]
        made = forms.traced(self.LINE, (0, 0), ring, 0.1, 0.0)
        self.assertEqual(loose(made), [])
        out = {(round(p[0], 3), round(p[2], 3)): -p[1] for f in made for p in f if p[1] < -1e-6}
        self.assertAlmostEqual(out[0.05, 0.05], 0.035)
        self.assertAlmostEqual(out[0.3, 0.1], 0.065)

    def test_the_word_has_its_letters_in_their_order(self):
        made = serifs.word(self.LINE, "MOREHEAD HALL", (0, 2), (0, 0.14), (-0.02, 0.01))
        self.assertEqual(loose(made)[:3], [])
        (a0, a1), _, _ = bounds(made)
        self.assertAlmostEqual(a1 - a0, 2, delta=0.02)


if __name__ == "__main__":
    unittest.main()
