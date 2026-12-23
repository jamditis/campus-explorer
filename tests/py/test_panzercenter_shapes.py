"""Panzer Athletic Center's shapes: closed solids that look out, no two faces in view in one plane,
a budget of triangles, and glass that lies where the plan puts it."""

import math
import unittest

from panzercenter_parts import NAMES, made, plan

import solids  # isort: skip
from facade.lines import Line  # isort: skip

GROUND = 118.0  # nothing shows below: walls go into the ground there
FLAT = {("wings", "iron"), ("westblock", "wire")}  # bars and netting without a thickness


class Shapes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.made = {name: made(name) for name in NAMES}

    def test_every_part_is_closed_and_looks_out(self):
        for name, parts in self.made.items():
            for label, pieces, _ in parts:
                with self.subTest(name + label):
                    self.assertEqual(solids.loose(solids.faces_of(pieces)), [])
                    thick = [(k, f) for k, f in pieces if (name, k) not in FLAT]
                    for body in solids.islands(solids.faces_of(thick)):
                        inside = solids.middle(body)
                        self.assertGreater(solids.volume(body, inside), 0, body[0])

    def test_no_two_faces_in_view_share_a_plane(self):
        pieces = [q for parts in self.made.values() for _, made, _ in parts for q in made]
        every = [ring for _, faces in pieces for ring in faces]
        flat = [ring for k, faces in pieces if not k.startswith("round") for ring in faces]
        flat = [ring for ring in flat if max(v[2] for v in ring) > GROUND + 0.05]
        shared = [at for at in solids.shared_planes(flat, every) if at[2] > GROUND]
        self.assertEqual(shared, [])

    def test_the_budget_of_triangles(self):
        count = 0
        for parts in self.made.values():
            for _, pieces, rods in parts:
                count += sum(len(ring) - 2 for _, faces in pieces for ring in faces)
                count += 40 * len(rods)
        self.assertLess(count, 45000)


class Openings(unittest.TestCase):
    def panes(self, name, label, line, **more):
        pieces = next(q for at, q, _ in made(name) if at == label)
        return solids.openings(pieces, line, **more)

    def test_the_front_has_three_arched_windows_over_its_doors(self):
        p = plan("front")
        line = Line((0.0, p["walls"]["u"][0]), 0)
        panes = self.panes("front", "_walls", line)
        high = [q for q in panes if q[2] > 125]
        self.assertEqual(len(high), 3)
        for (a0, a1, _, top, _), (s0, s1) in zip(high, p["windows"]["s"], strict=True):
            self.assertAlmostEqual(a0, s0, delta=0.09)
            self.assertAlmostEqual(a1, s1, delta=0.09)
            self.assertAlmostEqual(top, p["windows"]["z"][1], delta=0.1)
            self.assertLessEqual(top - 126.55, (s1 - s0) / 2 + 0.35)  # a half circle on posts

    def test_every_pull_of_the_front_doors_is_on_the_side_away_from_the_hinges(self):
        d = plan("front")["door_walls"]
        rods = next(r for at, _, r in made("front") if at == "_walls")
        grips = [foot[0] for _, _, foot, head in rods if foot[:2] == head[:2]]
        leaves = [(bay, k) for bay in d["bays"] for k in range(len(bay["leaves"]))]
        self.assertEqual(len(grips), len(leaves))
        for s, (bay, k) in zip(grips, leaves, strict=True):
            hinge = min(bay["leaves"][k], key=lambda v: min(abs(v - h) for h in d["hinges"]["s"]))
            pull = min(bay["leaves"][k], key=lambda v: abs(v - s))
            self.assertNotEqual(hinge, pull, (bay["s"], k))

    def test_the_north_gable_has_eight_small_windows(self):
        p = plan("gable")
        pieces = next(q for at, q, _ in made("gable") if at == "_windows")
        glass = solids.islands(solids.faces_of(pieces, "glass"))
        self.assertEqual(len(glass), 8)
        wide = p["posts"]["u"][1] - p["posts"]["u"][0]
        for body in glass:
            _, (u0, u1), (z0, z1) = solids.bounds(body)
            self.assertTrue(0.8 < u1 - u0 < wide)
            self.assertTrue(0.9 < z1 - z0 < 1.2)

    def test_the_folded_column_stands_out_of_the_panels(self):
        p = plan("gable")
        pieces = next(q for at, q, _ in made("gable") if at == "_middle_column")
        (_, s1), _, _ = solids.bounds(solids.faces_of(pieces))
        self.assertAlmostEqual(s1 - p["plane"], p["middle"]["out"], delta=0.001)

    def test_a_flat_ring_of_the_gym_s_roof_keeps_its_slope(self):
        r = plan("gym")["roof"]
        roof = next(q for at, q, _ in made("gym") if at == "_roof")
        faces = solids.faces_of(roof, "membrane")
        for u in (15.0, 40.0):
            z = r["ridge"]["z"] - r["slope"] * abs(u - r["ridge"]["u"])
            self.assertAlmostEqual(solids.height(faces, -12.0, u), z, delta=0.01)
        self.assertTrue(math.isfinite(r["thick"]))

    def part(self, name, label, key=None):
        pieces = next(q for at, q, _ in made(name) if at == label)
        return solids.faces_of(pieces, key) if key else solids.faces_of(pieces)

    def test_the_front_roof_s_well_is_open_toward_the_gym(self):
        roof = [*self.part("frontroof", ""), *self.part("frontroof", "_well")]
        middle = solids.height(roof, 9.0, 7.0)
        for u in (8.0, 9.0):
            self.assertAlmostEqual(solids.height(roof, 9.0, u), middle, delta=0.05)
        ridge = max(v[2] for ring in roof for v in ring)
        self.assertGreater(ridge - middle, 2.0)

    def test_the_well_s_unit_stands_on_its_floor_and_under_the_ridge(self):
        floor = max(v[2] for ring in self.part("frontroof", "_well") for v in ring)
        (s0, s1), (u0, u1), (z0, z1) = solids.bounds(self.part("frontroof", "_well_unit"))
        self.assertLess(z0, floor)
        self.assertLess(z1, max(v[2] for ring in self.part("frontroof", "") for v in ring))
        self.assertTrue(2.0 < s1 - s0 < 2.6 and 1.8 < u1 - u0 < 2.2)

    def test_the_gym_s_wedges_are_red_only_in_the_west(self):
        p = plan("gym")
        for ring in self.part("gym", "_roof_wedges", "fascia"):
            self.assertGreater(min(v[1] for v in ring), 32.0)
        white = solids.bounds(self.part("gym", "_roof_wedges", "membrane"))
        ends = [s for wedge in p["wedges"]["s"] for s in wedge]
        self.assertAlmostEqual(white[0][0], min(ends))
        self.assertAlmostEqual(white[0][1], max(ends))
        ridge = p["roof"]["ridge"]["z"]
        self.assertAlmostEqual(white[2][1], ridge, delta=0.03)

    def test_only_the_north_bay_of_the_east_wall_has_glass(self):
        (s0, s1), _, (z0, z1) = solids.bounds(self.part("gym", "_east_wall", "glass"))
        self.assertTrue(24.6 < s0 < s1 < 31.5 and 123.2 < z0 < z1 < 125.3)
        self.assertEqual(self.part("gym", "_east_wall_south_UNVERIFIED", "glass"), [])

    def test_no_light_comes_through_the_middle_block_s_screen(self):
        v = plan("middle")["screen"]
        (z0, z1), faces = v["z"], self.part("middle", "_screen", "screen")
        _, _, (low, high) = solids.bounds(faces)
        self.assertLess(low, z0)
        self.assertGreater(high, z1)
        sheets = [r for r in faces if max(q[2] for q in r) - min(q[2] for q in r) > z1 - z0]
        self.assertGreaterEqual(len(sheets), 2 * (len(v["east"]) + len(v["west"]) - 2))


if __name__ == "__main__":
    unittest.main()
