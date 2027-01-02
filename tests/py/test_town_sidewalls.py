"""The usual look of plain side walls and flat roofs (tools/town/sidewalls.py, rooftops.py)."""

import importlib.util
import sys
import unittest
from pathlib import Path

HAS_LIBS = all(importlib.util.find_spec(n) for n in ("shapely", "numpy"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools" / "town"))

BRICK, NEW = ("brick", "wall_brick_8a5a4a", "#8a5a4a"), ("siding", "wall_siding_a9adaf", "#a9adaf")
ROOF = ("concrete", "roof_8d8a84", "#8d8a84")


def house(mat=BRICK, tall=12.0, key="a", x=0.0, **more):
    ring = [[x, 0.0], [x + 14.0, 0.0], [x + 14.0, 20.0], [x, 20.0]]
    return {"id": key, "low": 0.0, "body": [[ring, tall]], "mat": mat, **more}


def drawn(*rows):
    import mesh

    m = mesh.Mesh()
    for b in rows:
        ring, top = b["body"][0]
        for p, q in zip(ring, [*ring[1:], ring[0]], strict=True):
            m.poly([(*p, 0.0), (*q, 0.0), (*q, top), (*p, top)], b["mat"])
        m.poly([(*p, top) for p in ring], ROOF)
    return m


def dressed(rows, table=None, years=None, own=()):
    import sidewalls

    m = drawn(*rows)
    return m, sidewalls.town(m, rows, table or {}, years or {}, own, lambda b: (0.0, -1.0))


def names(m):
    return {key[0][1].split("_")[0] for key in m.parts}


@unittest.skipUnless(HAS_LIBS, "needs shapely and numpy")
class Sheets(unittest.TestCase):
    def test_a_free_house_has_four_plain_walls(self):
        import sidewalls

        b = house()
        found = sidewalls.sheets(drawn(b), sidewalls.outlines([b]))
        self.assertEqual(len(found), 4)
        self.assertAlmostEqual(max(q.wide * q.tall for q in found), 240, delta=5)

    def test_what_a_neighbour_hides_is_left_out(self):
        import sidewalls

        rows = [house(), house(tall=5.0, key="b", x=14.0)]
        east = [q for q in sidewalls.sheets(drawn(*rows), sidewalls.outlines(rows))
                if q.id == "a" and abs(q.a[0] - 14) < 0.1 and abs(q.b[0] - 14) < 0.1]  # fmt: skip
        self.assertEqual(len(east), 1)
        self.assertGreaterEqual(east[0].z0, 5.0)

    def test_parts_keep_away_from_a_window(self):
        import sidewalls
        from facade import Wall

        b = house()
        m = drawn(b)
        Wall(m, (0, 0), (14, 0), {"g": ("glass", "window", "#2b3640")}).flat(6, 8, 5, 7, "g", 0.02)
        for q in sidewalls.sheets(m, sidewalls.outlines([b])):
            if max(q.a[1], q.b[1]) < 0.1:
                s0, s1 = sorted((q.a[0], q.b[0]))
                apart = s1 <= 6.3 - 0.9 or s0 >= 7.7 + 0.9 or q.z1 <= 4.35 or q.z0 >= 7.65
                self.assertTrue(apart, (s0, s1, q.z0, q.z1))


@unittest.skipUnless(HAS_LIBS, "needs shapely and numpy")
class Dress(unittest.TestCase):
    def test_every_part_is_marked_as_a_guess(self):
        rows = [house(), house(NEW, 24.0, "n", 40.0)]
        bare = set(drawn(*rows).parts)
        m, done = dressed(rows, years={"n": 2020})
        self.assertEqual({q.id for q in done}, {"a", "n"})
        self.assertTrue(all(key[4] for key in m.parts if key not in bare))

    def test_a_side_that_a_source_calls_blind_gets_no_window(self):
        rows = [house(key=f"k{i}", x=40.0 * i) for i in range(12)]
        sides = ("front", "right", "back", "left")
        sure = {b["id"]: {"windows": {s: [] for s in sides}} for b in rows}
        self.assertNotIn("window", names(dressed(rows, sure)[0]))
        guess = {k: v | {"unverified": ["windows"]} for k, v in sure.items()}
        self.assertIn("window", names(dressed(rows, guess)[0]))

    def test_plain_own_churches_and_wooden_houses_stay_as_they_are(self):
        self.assertEqual(dressed([house()], {"a": {"plain": True}})[1], [])
        self.assertEqual(dressed([house()], own={"a"})[1], [])
        self.assertEqual(dressed([house(use="church")])[1], [])
        self.assertEqual(dressed([house(NEW, 8.0)])[1], [])
        self.assertEqual(len(dressed([house()], {"a": {"plain": ["left"]}})[1]), 3)


@unittest.skipUnless(HAS_LIBS, "needs shapely and numpy")
class Roofs(unittest.TestCase):
    def test_parts_stand_on_the_roof_away_from_its_edge(self):
        import rooftops

        b = house()
        m = drawn(b)
        bare = set(m.parts)
        self.assertEqual(rooftops.town(m, [b], {}, ()), 1)
        for key, (pos, _, _) in m.parts.items():
            if key not in bare:
                self.assertTrue(key[4])
                for x, y, z in pos:
                    self.assertTrue(0.5 < x < 13.5 and 0.5 < y < 19.5 and z >= 12.0)

    def test_a_plain_roof_stays_bare(self):
        import rooftops

        b = house()
        self.assertEqual(rooftops.town(drawn(b), [b], {"a": {"plain": ["roof"]}}, ()), 0)


if __name__ == "__main__":
    unittest.main()
