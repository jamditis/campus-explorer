"""The Annex's shapes: closed solids that look out, no two faces in view in one plane, a budget of
triangles, and walls, panes, doors and glass where the photographs and the laser scan put them."""

import unittest

from studentcenterannex_parts import NAMES, made, part, plan

import solids  # isort: skip

GROUND = 140.4  # the terrace and the lawns round the walls; the walk at the canopy lies lower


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
        for name, ground in (("walls", GROUND), ("canopy", 137.7)):
            rings = [
                ring
                for _, pieces, _ in self.made[name]
                for key, faces in pieces
                if key != "sign_white"  # letters 6 cm high: their strokes are 4 mm broad
                for ring in faces
            ]
            flat = [ring for ring in rings if max(v[2] for v in ring) > ground + 0.05]
            shared = [at for at in solids.shared_planes(flat, rings) if at[2] > ground]
            self.assertEqual(shared, [], name)

    def test_the_budget_of_triangles(self):
        count = 0
        for parts in self.made.values():
            for _, pieces, rods in parts:
                count += sum(len(ring) - 2 for _, faces in pieces for ring in faces)
                count += 20 * len(rods)
        self.assertLess(count, 15000)


class Places(unittest.TestCase):
    def test_roof_and_rim(self):
        rings = [r for _, q, _ in made("walls") for r in solids.faces_of(q)]
        for (b, a), z in {(-6.0, 8.0): 144.20, (-1.5, 3.0): 144.20, (-0.2, 12.0): 145.15}.items():
            with self.subTest(b=b, a=a):
                self.assertAlmostEqual(solids.height(rings, b, a), z, delta=0.03)

    def test_twelve_panes_to_the_terrace(self):
        at = -0.1 - plan("walls")["frames"]["back"] - plan("walls")["frames"]["deep"]
        panes = [
            r
            for r in part("walls", "", "glass")
            if all(abs(v[0] - at) < 1e-6 for v in r) and min(v[2] for v in r) < 142.2
        ]
        ends = {round(sum(v[1] for v in r) / len(r), 1) for r in panes if max(v[1] for v in r) < 26}
        self.assertEqual(len(ends), 12)

    def test_the_red_door_stands_at_the_terrace(self):
        (b0, b1), (a0, a1), (z0, z1) = solids.bounds(part("walls", "", "red_door"))
        self.assertTrue(2.3 < b0 <= b1 < 2.45)
        self.assertAlmostEqual(a0, -11.5, delta=0.05)
        self.assertAlmostEqual(a1, -9.67, delta=0.05)
        self.assertAlmostEqual(z0, 140.82, delta=0.03)
        self.assertAlmostEqual(z1, 142.92, delta=0.05)

    def test_the_canopy_s_glass_against_the_scan(self):
        rings = part("canopy", "", "glass")
        for (s, u), z in {
            (0.8, -21.0): 140.02,
            (0.8, -19.5): 140.37,
            (2.7, -18.0): 140.76,
            (15.0, -20.6): 140.16,
            (-10.75, -23.35): 139.98,
            (-12.25, -23.4): 140.06,
        }.items():
            with self.subTest(s=s, u=u):
                self.assertAlmostEqual(solids.height(rings, s, u), z, delta=0.08)

    def test_what_is_inferred_says_so(self):
        labels = {name + at for name in NAMES for at, _, _ in made(name) if "UNVERIFIED" in at}
        self.assertEqual(labels, {"walls_west_and_south_UNVERIFIED"})


if __name__ == "__main__":
    unittest.main()
