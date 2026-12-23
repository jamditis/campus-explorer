"""The recital hall's tower: closed shapes that look out, at the heights and planes measured."""

import unittest

import solids
from chapinhall_parts import checked, made
from facade.lines import Line


class Tower(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan, cls.made = made("belltower")
        cls.part = {label: pieces for label, pieces, _ in cls.made}

    def box(self, label, *keys):
        return solids.bounds(solids.faces_of(self.part[label], *keys))

    def test_every_part_is_a_closed_shape(self):
        checked(self, self.made, 15000)

    def test_the_storeys_step_back(self):
        for label, south, west in (
            ("_stone_base", -27.85, 35.83), ("_middle_storey", -27.79, 35.75),
        ):  # fmt: skip
            keys = ("base",) if label == "_stone_base" else ("wall_new",)
            (s0, _), (_, u1), _ = self.box(label, *keys)
            self.assertAlmostEqual(s0, south, delta=0.045)
            self.assertAlmostEqual(u1, west, delta=0.045)

    def test_the_heights_of_cornice_slab_dome_and_cap(self):
        self.assertAlmostEqual(self.box("_cornices", "wall_grey")[2][1], 138.84, places=2)
        self.assertAlmostEqual(self.box("_slab")[2][0], 142.18, delta=0.02)
        self.assertAlmostEqual(self.box("_lantern")[2][1], 146.7, delta=0.03)
        self.assertAlmostEqual(
            solids.height(solids.faces_of(self.part["_dome"]), -23.07, 30.97), 144.65, delta=0.02
        )

    def test_three_windows_a_side_with_a_small_one_over_each(self):
        west = Line((-18.25, 35.75), 180)
        panes = solids.openings(self.part["_middle_storey"], west)
        small = [p for p in panes if p[2] > 128]
        self.assertEqual(len(small), 3)
        for p, places in zip(small, sorted(self.plan["west_axes"], reverse=True), strict=True):
            self.assertAlmostEqual((p[0] + p[1]) / 2, -18.25 - sum(places) / 2, delta=0.01)

    def test_one_looks_through_belvedere_and_lantern(self):
        # over the louvres and through the lantern's arches nothing stands in the way
        for label, z in (("_belvedere", 141.4), ("_lantern", 145.1)):
            for ring in solids.faces_of(self.part[label]):
                (_, _), (u0, u1), (z0, z1) = solids.bounds([ring])
                blocked = u0 < 30.97 < u1 and z0 < z < z1 and _across(ring, 30.97, z)
                self.assertFalse(blocked, (label, ring))


def _across(ring, u, z):
    return solids.within(u, z, ring, 1, 2)


if __name__ == "__main__":
    unittest.main()
