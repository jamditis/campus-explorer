"""The painted west wall of the Annex: flat paint, sixteen arches, fourteen letters, no colour on
another, and all of it on the wall."""

import unittest

from studentcenterannex_parts import made, plan

from facade.patchwork import area  # isort: skip
from studentcenterannex import mural  # isort: skip


class Mural(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = plan("mural")
        ((cls.label, cls.pieces, cls.rods),) = made("mural")

    def test_it_is_paint_and_not_relief(self):
        # two sheets, 4 and 9 mm before the wall's face at b = -12.75, and nothing that joins them
        ways = {round(v[0], 6) for _, faces in self.pieces for ring in faces for v in ring}
        self.assertEqual(ways, {-12.754, -12.759})
        for _, faces in self.pieces:
            for ring in faces:
                self.assertEqual(len({round(v[0], 6) for v in ring}), 1)
        self.assertEqual(self.rods, [])

    def test_every_face_looks_to_the_street(self):
        # seen from the west north is on the left: anticlockwise there is a negative area in (a, z)
        for what, faces in self.pieces:
            for ring in faces:
                self.assertLess(area([(v[1], v[2]) for v in ring]), 0, what)

    def test_one_letter_to_an_arch(self):
        self.assertEqual(len(self.plan["arches"]), 16)
        self.assertEqual("".join(n["letter"] for n in self.plan["letters"]), "REDHAWKCOUNTRY")
        middles = [a for a, _ in self.plan["arches"]]
        self.assertTrue(
            all(abs(b - a - 2.5) < 0.02 for a, b in zip(middles, middles[1:], strict=False))
        )
        free = middles[:3] + middles[4:8] + middles[9:]
        for n, a in zip(self.plan["letters"], free, strict=True):
            x = [p[0] for p in n["red"][0]]
            self.assertAlmostEqual((min(x) + max(x)) / 2, a, delta=0.06, msg=n["letter"])

    def test_the_colours_lie_beside_each_other(self):
        def net(rings):
            return abs(area(rings[0])) - sum(abs(area(r)) for r in rings[1:])

        for n in self.plan["letters"]:
            whole = sum(abs(area(ring)) for ring, _ in mural.letter(n))
            self.assertAlmostEqual(whole, net(n["white"]), places=5, msg=n["letter"])
        n = self.plan["arch"]
        whole = sum(area(ring) for ring, _ in mural.arch(n))
        half = n["wide"] / 2
        self.assertAlmostEqual(whole, n["wide"] * (n["high"] - half) + 1.5708 * half**2, delta=0.01)

    def test_it_stays_on_the_wall(self):
        (_, north), (_, south) = self.plan["wall"]
        points = [v for _, faces in self.pieces for ring in faces for v in ring]
        self.assertGreater(min(v[1] for v in points), south)
        self.assertLess(max(v[1] for v in points), north)
        self.assertGreater(min(v[2] for v in points), 140.4)
        self.assertLess(max(v[2] for v in points), 144.1)


if __name__ == "__main__":
    unittest.main()
