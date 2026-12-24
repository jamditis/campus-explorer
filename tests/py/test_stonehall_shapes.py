"""Stone Hall's shapes: closed solids that look out, no two faces in view in one plane, a budget of
triangles, and glass and doors that lie where the photographs show them."""

import unittest

from stonehall_parts import NAMES, made, plan

import solids  # isort: skip
from facade.lines import Line  # isort: skip

GROUND = 136.0  # the lowest ground beside the walls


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
        pieces = [q for parts in self.made.values() for _, made, _ in parts for q in made]
        every = [ring for _, faces in pieces for ring in faces]
        flat = [ring for k, faces in pieces if not k.startswith("round") for ring in faces]
        shared = [at for at in solids.shared_planes(flat, every) if at[2] > GROUND]
        self.assertEqual(shared, [])

    def test_the_budget_of_triangles(self):
        count = 0
        for parts in self.made.values():
            for _, pieces, rods in parts:
                count += sum(len(ring) - 2 for _, faces in pieces for ring in faces)
                count += 20 * len(rods)
        self.assertLess(count, 30000)

    def test_the_walls_reach_into_the_ground_and_into_the_roofs(self):
        for name, label, roof in (
            ("slab", "_west_front", "_roof"),
            ("slab", "_east_front_UNVERIFIED", "_roof"),
            ("lounge", "", "_roof"),
            ("eastblock", "_front_UNVERIFIED", "_roof"),
        ):
            found = {at: solids.bounds(solids.faces_of(q)) for at, q, _ in self.made[name]}
            low, high = found[label][2]
            self.assertLessEqual(low, GROUND - 0.4)
            self.assertGreater(high, found[roof][2][0], name + label)
            self.assertLess(high, found[roof][2][1], name + label)


class Openings(unittest.TestCase):
    def panes(self, name, label, line, **more):
        pieces = next(q for at, q, _ in made(name) if at == label)
        return solids.openings(pieces, line, **more)

    def near(self, found, wanted, delta=0.12):
        self.assertEqual(len(found), len(wanted), found)
        for f, w in zip(found, wanted, strict=True):
            for a, b in zip(f, w, strict=False):
                self.assertAlmostEqual(a, b, delta=delta, msg=(f, w))

    def test_the_upper_west_windows_stand_where_the_photographs_show_them(self):
        found = self.panes("slab", "_west_front", Line((0.0, 1.2), 0))
        high = [q for q in found if q[2] > 141]
        # measured frames, 2016 from the road and 2020 from the court; the sixth of the band stands
        # behind a lamp post
        single = [(17.05, 19.72), (22.08, 23.83), (27.43, 29.15), (32.03, 34.21), (36.92, 39.0)]
        band = [(40.35, 42.84), (43.29, 45.7), (46.06, 48.54), (48.91, 51.42), (51.76, 54.27)]
        band += [(54.7, 57.22), (57.59, 60.16), (60.54, 63.04)]
        self.near(high, [(a + 0.07, b - 0.07) for a, b in (*single, *band)], 0.13)
        for q in high:
            self.assertAlmostEqual(q[3], 142.84, delta=0.03)

    def test_the_lounge_has_eight_low_windows_in_one_band(self):
        found = self.panes("lounge", "", Line((49.35, -12.2), 90))
        self.assertEqual(len(found), 8)
        for (a0, a1, z0, z1, _), u in zip(
            found, (-11.77, -10.65, -9.51, -8.40, -7.24, -6.10, -5.05, -3.99), strict=True
        ):
            self.assertAlmostEqual(a0 - 12.2, u, delta=0.13)
            self.assertAlmostEqual(a1 - a0, 1.04, delta=0.03)
            self.assertAlmostEqual(z0, 139.08, delta=0.03)
            self.assertAlmostEqual(z1, 139.5, delta=0.03)

    def test_the_south_window_has_three_lights_in_three_rows(self):
        found = self.panes("lounge", "", Line((60.75, -3.0), 90))
        columns = [(0.51, 1.21), (1.37, 2.44), (2.6, 3.72)]
        self.near(found, [(*c, 138.22, 140.1) for c in columns], 0.03)
        w = plan("lounge")["south_window"]
        self.assertEqual((len(w["columns"]), len(w["rows"])), (3, 3))

    def test_the_name_stands_right_of_the_doors(self):
        letters = next(q for at, q, _ in made("lounge") if at == "_letters")
        s, u, z = solids.bounds(solids.faces_of(letters))
        self.assertAlmostEqual(s[0], 52.56, delta=0.02)
        self.assertAlmostEqual(z[1] - z[0], 0.27, delta=0.03)
        self.assertTrue(u[1] < -3.0 < u[1] + 0.02)
        self.assertGreater(s[0], plan("lounge")["entrance"]["s"][1])
        self.assertEqual(len(solids.islands(solids.faces_of(letters))), 9)

    def test_the_low_block_s_roof_edge_sags_between_its_ends(self):
        roof = next(q for at, q, _ in made("northwest") if at == "_roof")
        tops = [solids.height(solids.faces_of(roof), s, -12.0) for s in (22.6, 30.0, 37.0)]
        self.assertAlmostEqual(tops[0], 140.59, delta=0.05)
        self.assertAlmostEqual(tops[1], 140.12, delta=0.05)
        self.assertAlmostEqual(tops[2], 140.42, delta=0.05)


if __name__ == "__main__":
    unittest.main()
