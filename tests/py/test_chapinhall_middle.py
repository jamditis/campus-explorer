"""The music school's glass box, link, entrance and half-round wing: closed shapes that look out, at
the numbers measured."""

import math
import unittest

import solids
from chapinhall_parts import checked, made
from facade.lines import Line


class Middle(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan, cls.made = made("middle")
        cls.part = {label: pieces for label, pieces, _ in cls.made}

    def test_every_part_is_a_closed_shape(self):
        checked(self, self.made, 9000)

    def test_ten_bays_of_glass_on_the_avenue_in_three_rows(self):
        box = self.plan["glass_box"]
        glass = solids.faces_of(self.part["_glass_box"], "glass")
        west = [f for f in glass if all(abs(p[1] - box["west"] + box["pane"]) < 1e-6 for p in f)]
        self.assertEqual(len(west), 30)
        wide = [solids.bounds([f])[0] for f in west]
        for low, high in wide:
            self.assertAlmostEqual(high - low, 1.15, delta=0.08)

    def test_the_heights_of_ledge_roof_and_rim(self):
        for label, z in (("_ledge", 131.97), ("_coping", 136.7), ("_link", 135.96)):
            self.assertAlmostEqual(
                solids.bounds(solids.faces_of(self.part[label]))[2][1], z, delta=0.03
            )
        self.assertAlmostEqual(
            solids.height(solids.faces_of(self.part["_glass_box"]), 7, 21), 136.3
        )

    def test_the_skylight_rises_to_the_north(self):
        faces = solids.faces_of(self.part["_skylight"])
        self.assertGreater(solids.height(faces, -0.5, 20.6), solids.height(faces, -2.5, 20.6) + 0.4)


class Entrance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan, cls.made = made("entrance")
        cls.part = {label: pieces for label, pieces, _ in cls.made}

    def test_every_part_is_a_closed_shape(self):
        checked(self, self.made, 7000)

    def test_four_door_leaves_and_four_lights(self):
        line = Line((0.9, self.plan["wall_u"]), 180)
        panes = solids.openings(self.part["_front"], line)
        self.assertEqual(sum(p[2] > 127.7 for p in panes), 4)
        self.assertEqual(sum(p[2] < 127 for p in panes), 8)

    def test_the_letters_stand_on_the_sign(self):
        s, u, z = solids.bounds(solids.faces_of(self.part["_letters"]))
        f = self.plan["fascia"]
        self.assertGreater(u[0], f["u"])
        self.assertLess(u[1], f["u"] + 0.03)
        self.assertGreater(z[0], f["z"][0])
        self.assertLess(z[1], f["z"][1])
        self.assertAlmostEqual(sum(s) / 2, sum(f["s"]) / 2, delta=0.02)

    def test_one_looks_up_behind_the_sign(self):
        # straight up before the doors there is nothing below the canopy
        low = [f for f in solids.faces_of(self.part["_sign"]) if solids.within(-1.5, 31, f, 0, 1)]
        self.assertEqual(low, [])


class HalfRound(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan, cls.made = made("halfround")
        cls.part = {label: pieces for label, pieces, _ in cls.made}

    def test_every_part_is_a_closed_shape(self):
        checked(self, self.made, 4000)

    def test_the_fascia_lies_on_its_circle(self):
        cs, cu = self.plan["centre"]
        for label, r in (("_rim", 11.94), ("_wall", 11.43)):
            far = max(
                math.dist((cs, cu), p[:2])
                for f in solids.faces_of(self.part[label])
                for p in f
                if p[0] < 48 and p[1] > cu
            )
            self.assertAlmostEqual(far, r, delta=0.03)

    def test_the_roof_reaches_the_old_hall_and_its_bay(self):
        for s, u in ((46.2, 13.0), (47.0, 11.0), (46.2, 9.7), (48.2, 12.0), (34.6, 13.7)):
            top = solids.height(solids.faces_of(self.part["_wall"]), s, u)
            self.assertAlmostEqual(top, self.plan["roof"], delta=0.01)

    def test_each_window_stands_at_its_angle(self):
        cs, cu = self.plan["centre"]
        glass = solids.faces_of(self.part["_wall"], "glass")
        for w in self.plan["openings"]["windows"]:
            low, high = w["degrees"]
            turn = [math.degrees(math.atan2(p[0] - cs, p[1] - cu)) for f in glass for p in f]
            inside = [t for t in turn if low < t < high]
            self.assertAlmostEqual(min(inside) + max(inside), low + high, delta=0.1)


if __name__ == "__main__":
    unittest.main()
