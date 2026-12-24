"""The Student Center's shapes: closed solids that look out, no two faces in view in one plane, a
budget of triangles, and walls, panes, steps and doors where the photographs and the laser scan put
them."""

import unittest

from studentcenter_parts import NAMES, made, part, plan

import solids  # isort: skip
from facade.lines import Line  # isort: skip

GROUND = 138.6  # the walk at the east side; the sunken ramp lies lower


def edge(ring):
    """Whether a face is one of the edges of a thin print: too narrow for its flicker to be seen."""
    (s0, s1), (u0, u1), _ = solids.bounds([ring])
    return any(round(v, 4) in (0.015, 0.021) for v in (s1 - s0, u1 - u0)) and len(ring) == 4


class Shapes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.made = {name: made(name) for name in NAMES}

    def test_every_part_is_closed_and_looks_out(self):
        for name, parts in self.made.items():
            for label, pieces, _ in parts:
                with self.subTest(name + label):
                    self.assertEqual(solids.loose(solids.faces_of(pieces)), [])
                    for body in solids.islands(solids.faces_of(pieces)):
                        inside = solids.middle(body)
                        self.assertGreater(solids.volume(body, inside), 0, body[0])

    def test_no_two_faces_in_view_share_a_plane(self):
        rings = [
            ring
            for name, parts in self.made.items()
            for _, pieces, _ in parts
            for ring in solids.faces_of(pieces)
            if name != "prints" or not edge(ring)
        ]
        flat = [ring for ring in rings if max(v[2] for v in ring) > GROUND + 0.05]
        shared = [at for at in solids.shared_planes(flat, rings) if at[2] > GROUND]
        self.assertEqual(shared, [])

    def test_the_budget_of_triangles(self):
        count = 0
        for parts in self.made.values():
            for _, pieces, rods in parts:
                count += sum(len(ring) - 2 for _, faces in pieces for ring in faces)
                count += 20 * len(rods)
        self.assertLess(count, 110000)


class Heights(unittest.TestCase):
    """Against the 2023 laser scan."""

    def test_the_roofs(self):
        rings = [r for name in NAMES for _, q, _ in made(name) for r in solids.faces_of(q)]
        for (s, u), z in {
            (15.0, 10.0): 152.70,
            (60.0, 12.0): 152.70,
            (12.0, -10.0): 145.55,
            (62.0, -10.0): 145.55,
            (12.0, 28.0): 145.55,
            (33.0, 40.0): 145.55,
            (22.0, 28.0): 144.70,
            (23.0, -3.5): 144.60,
            (75.5, 4.0): 147.60,
            (72.0, -1.5): 144.20,
            (29.0, 1.0): 153.64,
            (76.0, -2.5): 140.84,
            (76.0, -5.8): 139.61,
            (36.0, -10.0): 140.77,
            (30.0, 46.0): 140.74,
            (37.0, 45.5): 143.29,
        }.items():
            with self.subTest(s=s, u=u):
                self.assertAlmostEqual(solids.height(rings, s, u), z, delta=0.03)

    def test_the_ledges_under_the_wings_ribbons(self):
        """The scan has 16 to 22 points on each at 140.79."""
        self.assertAlmostEqual(plan("wings")["base"]["z"][1], 140.79, delta=0.01)
        top = max(v[2] for r in part("wings", "_walls") for v in r if v[0] > 69.5)
        self.assertAlmostEqual(top, 140.79, delta=0.01)

    def test_the_pylons_stand_over_all(self):
        top = max(v[2] for r in part("pylons", "", "white") for v in r)
        self.assertAlmostEqual(top, 155.48, delta=0.04)

    def test_one_looks_through_under_the_west_end(self):
        """The upper block's west end hangs free over the terrace, as in the photograph of 2023."""
        low = [*part("main", "_lower_storey"), *part("wings", "_walls")]
        near = [r for r in low if min(v[2] for v in r) < 147 and max(v[2] for v in r) > 145.7]
        self.assertGreater(min(v[0] for r in near for v in r), 8.4)


class Openings(unittest.TestCase):
    south = Line((0.0, 0.0), 0)

    def test_twelve_panes_over_the_name(self):
        line = Line((0.0, plan("main")["ribbon"]["u"][0]), 0)
        rings = part("main", "_upper_ribbon", "glass")
        depth = plan("main")["ribbon"]["g"]["deep"]
        panes = [r for r in rings if all(abs(line.reach(v[:2])[1] - depth) < 1e-6 for v in r)]
        middle = {round(sum(v[0] for v in r) / 4, 2) for r in panes}
        self.assertEqual(len([s for s in middle if 29.9 < s < 44.1]), 12)

    def test_eleven_bays_of_glass_to_the_east(self):
        b = plan("box")["glass"]
        rings = part("box", "_glass", "glass")
        at = b["s"][1] - b["g"]["deep"]
        panes = [r for r in rings if all(abs(v[0] - at) < 1e-6 for v in r)]
        rows = {round(min(v[2] for v in r), 2) for r in panes}
        self.assertEqual(len(rows), 4)  # the lowest lies between two lines of red film
        self.assertEqual(len(panes), 11 * 4)
        ends = [v[1] for r in panes for v in r]
        self.assertAlmostEqual(max(ends) - min(ends), 16.1, delta=0.2)

    def test_the_front_s_steps(self):
        rings = [r for r in part("front", "_steps") if len({round(v[1], 4) for v in r}) == 1]
        levels = sorted(
            {round(max(v[2] for v in r), 2) for r in rings if max(v[1] for v in r) < -10}
        )
        rise = plan("front")["steps"]["z"]
        self.assertAlmostEqual(levels[-1] if levels else 0, rise[1], delta=0.06)
        self.assertEqual(plan("front")["steps"]["risers"], 10)
        self.assertTrue(0.14 < (rise[1] - rise[0]) / 10 < 0.155)

    def test_the_name_stands_on_the_band(self):
        (s0, s1), (u0, _), (z0, z1) = solids.bounds(part("front", "_name"))
        self.assertAlmostEqual(s0, 31.6, delta=0.1)
        self.assertAlmostEqual(s1, 42.27, delta=0.1)
        self.assertTrue(-0.05 < u0 < 0 and 147.6 < z0 < z1 < 148.51)

    def test_the_prints_lie_on_their_cloth_and_their_pane(self):
        cloth = solids.bounds(part("front", "_banners", "banner", "banner_black"))
        for side in "west", "east":
            box = solids.bounds(part("prints", f"_{side}_banner"))
            for (a, b), (c, d) in zip(box[::2], cloth[::2], strict=True):
                self.assertTrue(c - 1e-6 <= a < b <= d + 1e-6)
            self.assertTrue(0.012 < cloth[1][0] - box[1][0] < 0.03)
        (s, _), (u0, u1), (z0, z1) = solids.bounds(part("prints", "_glass", "print_pale"))
        self.assertAlmostEqual(s, plan("box")["glass"]["s"][1] - 0.045, delta=0.003)
        self.assertTrue(7.3 < u0 < u1 < 9.7 and 144.34 < z0 < z1 < 147.2)

    def test_what_is_inferred_says_so(self):
        """Parts that no photograph shows are objects of their own."""
        labels = {name + at for name in NAMES for at, _, _ in made(name) if "UNVERIFIED" in at}
        self.assertEqual(
            labels,
            {
                "front_doors_UNVERIFIED",
                "wings_west_ribbon_UNVERIFIED",
                "wings_north_walls_UNVERIFIED",
                "wings_north_door_UNVERIFIED",
                "box_door_north_UNVERIFIED",
            },
        )


if __name__ == "__main__":
    unittest.main()
