"""The recital hall and its west block: closed shapes that look out, at the numbers measured."""

import unittest

import solids
from chapinhall_parts import checked, made
from facade.lines import Line


class Hall(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan, cls.made = made("recital")
        cls.part = {label: pieces for label, pieces, _ in cls.made}

    def test_every_part_is_a_closed_shape(self):
        checked(self, self.made, 8000)

    def test_the_gable_rises_over_the_roof_it_ends(self):
        gable, roof = (solids.faces_of(self.part[k]) for k in ("_south_gable", "_roof"))
        axis = self.plan["gable"]["axis"]
        self.assertAlmostEqual(solids.height(gable, -26.9, axis), 142.02, delta=0.03)
        for u in (13.0, 15.0, 17.0, 19.6, 22.0, 24.0):
            over = solids.height(gable, -26.9, u) - solids.height(roof, -26.5, u)
            self.assertGreater(over, 0.1, u)

    def test_the_gable_is_the_same_on_both_sides_of_its_axis(self):
        gable, axis = solids.faces_of(self.part["_south_gable"]), self.plan["gable"]["axis"]
        for o in (1.0, 2.5, 3.6, 5.2, 6.4):
            low, high = (solids.height(gable, -26.9, axis + x) for x in (-o, o))
            self.assertAlmostEqual(low, high, delta=0.005)

    def test_the_great_window_has_five_panes_over_five(self):
        glass = solids.faces_of(self.part["_south_gable"], "glass")
        self.assertEqual(len(glass), 10)
        (_, _), (u0, u1), (z0, z1) = solids.bounds(glass)
        for got, want in ((u0, 16.83), (u1, 22.83), (z0, 124.61), (z1, 134.33)):
            self.assertAlmostEqual(got, want, delta=0.08)

    def test_the_roof_as_the_scan_has_it(self):
        roof = solids.faces_of(self.part["_roof"], "tile")
        for s, u, z in ((-20, 16, 139.4), (-20, 24, 139.3), (-6, 20, 138.68)):
            self.assertAlmostEqual(solids.height(roof, s, u), z, delta=0.06)


class WestBlock(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan, cls.made = made("stairblock")
        cls.part = {label: pieces for label, pieces, _ in cls.made}

    def test_every_part_is_a_closed_shape(self):
        checked(self, self.made, 5000)

    def test_two_rows_of_four_windows(self):
        north = self.plan["s"][1]
        panes = solids.openings(self.part["_walls"], Line((north, self.plan["wall"]), 180))
        self.assertEqual(len(panes), 16)  # each has a sash below its transom
        for a0, a1, _, _, _ in panes:
            axis = [q for q in self.plan["axes"] if q[0] < north - (a0 + a1) / 2 < q[1]]
            self.assertEqual(len(axis), 1)
            self.assertAlmostEqual(a1 - a0, axis[0][1] - axis[0][0], delta=0.25)

    def test_the_cornice_stands_over_the_flat_roof(self):
        cornice = solids.bounds(solids.faces_of(self.part["_cornice"]))
        self.assertAlmostEqual(cornice[1][1], 35.57, delta=0.02)
        self.assertAlmostEqual(cornice[0][1], -3.66, delta=0.03)
        roof = solids.height(solids.faces_of(self.part["_walls"]), -12, 31)
        self.assertAlmostEqual(cornice[2][1] - roof, 0.27, delta=0.03)


if __name__ == "__main__":
    unittest.main()
