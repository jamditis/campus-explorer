"""Steps and stone fronts at the doors of flat buildings (tools/town/entrances.py), and parts that
hang in the air (tools/town/loose.py)."""

import importlib.util
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "town"))
import mesh  # noqa: E402

HAS_LIBS = all(importlib.util.find_spec(n) for n in ("shapely", "numpy"))
if HAS_LIBS:
    import fronts
    import loose

BRICK = ("brick", "wall_brick_8e5b48", "#8e5b48")
LOOK = {"levels": [0, 4], "windows": {"front": {"1": [[0.5, "door", {"sill": 0.66}]]}},
        "entrances": [{"at": 0.5, "urns": True, "lamps": True, "number": "12",
                       "portal": {"wide": 3, "high": 3.8}}],
        "bands": [{"z": 1.4, "color": "#e2dccb"}]}  # fmt: skip


@unittest.skipUnless(HAS_LIBS, "needs shapely and numpy")
class Entrance(unittest.TestCase):
    def block(self, look):
        m = mesh.Mesh()
        ring = [(0, 0), (12, 0), (12, 8), (0, 8), (0, 0)]
        names = ("trim", "door", "frame", "sill", "glass", "base", "iron", "head")
        paint = {k: ("metal", f"trim_{k}", "#223344") for k in names}
        b = fronts.Block(m, ring, 0.0, 8.0, look, paint | {"wall": BRICK}, (0, -1))
        b.key = "x"
        b.build(lambda s, e: [(s, e, None)], lambda s, e: -0.3, 2, True)
        return m

    def spots(self, m, mat):
        return [p for k, v in m.parts.items() if k[0] == mat for p in v[0]]

    def test_the_steps_go_from_the_ground_to_the_door(self):
        m = self.block(LOOK)
        stone = self.spots(m, ("stone", "trim_d9d2c1", "#d9d2c1"))
        steps = [p for p in stone if p[1] < -0.99]
        self.assertAlmostEqual(max(p[2] for p in steps if abs(p[0] - 6) < 0.8), 0.66)
        self.assertAlmostEqual(min(p[1] for p in steps), -1.9)

    def test_the_door_is_known_for_its_walk(self):
        (home,) = self.block(LOOK).houses
        self.assertEqual(home.row["id"], "x")
        self.assertEqual(tuple(round(c, 6) for c in home.doorway[2]), (6, 0))
        self.assertEqual(len(home.fronts), 1)

    def test_no_band_runs_over_the_door(self):
        for look, crosses in ((LOOK, False), ({**LOOK, "entrances": []}, True)):
            band = [p for k, v in self.block(look).parts.items() if k[0][2] == "#e2dccb"
                    for f in range(0, len(v[2]), 3)
                    for p in [[v[0][i][0] for i in v[2][f : f + 3]]]]  # fmt: skip
            self.assertTrue(band)
            self.assertEqual(any(min(x) < 6 < max(x) for x in band), crosses)

    def test_the_windows_of_a_half_basement_lie_under_those_of_the_floor(self):
        row = [[0.2, "sash", {"sill": 1.8}], [0.2, "cellar", {"sill": 0.3}]]
        m = self.block({"levels": [0, 4], "windows": {"front": {"1": row}}})
        low = [p[2] for p in self.spots(m, ("metal", "trim_glass", "#223344")) if p[1] < 0]
        self.assertAlmostEqual(min(low), 0.3)
        self.assertLess(max(low), 1.0)

    def test_a_guess_of_one_side_is_marked_there_only(self):
        m = self.block(LOOK | {"unverified": ["walls.back"]})
        ys = {k[4]: {round(p[1]) for p in v[0]} for k, v in m.parts.items() if k[0] == BRICK}
        self.assertEqual(ys[True], {8})


@unittest.skipUnless(HAS_LIBS, "needs shapely and numpy")
class Loose(unittest.TestCase):
    def parts(self, *boxes):
        m = mesh.Mesh()
        for c, half, z0, z1 in boxes:
            m.box(c, (1, 0), half, z0, z1, BRICK, bottom=True)
        return loose.town(m, lambda x, y: 0.0)

    def test_what_hangs_free_is_found(self):
        house = ((5, 5), (4, 4), -0.3, 6)
        self.assertEqual(self.parts(house, ((5, 5), (1, 1), 6, 8)), [])
        ((at, size),) = self.parts(house, ((5, 5), (1, 1), 6.6, 8))
        self.assertAlmostEqual(at[0], 5, 0)
        self.assertAlmostEqual(size[2], 1.4, delta=0.3)

    def test_a_part_over_the_seam_of_two_squares_is_not_loose(self):
        self.assertEqual(self.parts(((200, 5), (6, 4), -0.3, 6), ((203, 5), (4, 1), 6, 7)), [])


if __name__ == "__main__":
    unittest.main()
