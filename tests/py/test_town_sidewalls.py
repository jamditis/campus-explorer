"""The usual look of plain side walls and flat roofs (tools/town/sidewalls.py, rooftops.py)."""

import importlib.util
import math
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

    def test_a_side_whose_windows_a_source_gives_gets_no_others(self):
        rows = [house(key=f"k{i}", x=40.0 * i) for i in range(12)]
        sides = ("front", "right", "back", "left")
        sure = {b["id"]: {"windows": {s: [] for s in sides}} for b in rows}
        self.assertNotIn("window", names(dressed(rows, sure)[0]))
        some = {k: {"windows": dict.fromkeys(sides, {"1": [[0.5, "sash"]]})} for k in sure}
        self.assertNotIn("window", names(dressed(rows, some)[0]))
        guess = {k: v | {"unverified": ["windows"]} for k, v in sure.items()}
        self.assertIn("window", names(dressed(rows, guess)[0]))

    def test_it_adds_no_kind_of_material_to_a_square_that_has_guesses(self):
        import mesh
        import sidewalls

        m = mesh.Mesh(160)
        with m.inferred():
            m.poly([(0, 0, 0), (9, 0, 0), (9, 0, 9)], ("concrete", "trim_ffffff", "#ffffff"))
        boxes = sidewalls.guesses(m)
        for x in (1, 200):
            one = mesh.Mesh(math.inf)
            with one.inferred():
                face = [(x, 0, 0), (x + 1, 0, 0), (x + 1, 0, 1)]
                one.poly(face, ("brick", "wall_112233", "#112233"))
            sidewalls.fold(m, one, boxes)
        kinds = {(key[0][:2], key[1]) for key in m.parts}
        self.assertIn((("concrete", "trim_112233"), 0), kinds)
        self.assertIn((("brick", "wall_112233"), 1), kinds)

    def test_a_wall_over_a_border_is_cut_there(self):
        import mesh
        import sidewalls

        m, one = mesh.Mesh(160), mesh.Mesh(math.inf)
        face = [(200, -10, 0), (100, -10, 0), (100, -10, 9), (200, -10, 9)]
        one.poly(face, ("brick", "wall_112233", "#112233"))
        sidewalls.fold(m, one, {})
        wide = {}
        for key, (pos, _, idx) in m.parts.items():
            wide[key[1:3]] = min(p[0] for p in pos), max(p[0] for p in pos)
            area = sum(
                abs((b[0] - a[0]) * (c[2] - a[2]) - (c[0] - a[0]) * (b[2] - a[2])) / 2
                for a, b, c in ([pos[q] for q in idx[k : k + 3]] for k in range(0, len(idx), 3))
            )
            self.assertAlmostEqual(area, 9 * (wide[key[1:3]][1] - wide[key[1:3]][0]))
        self.assertEqual(wide, {(0, -1): (100, 160), (1, -1): (160, 200)})

    def test_two_buildings_in_one_plane_have_a_sheet_each(self):
        import sidewalls

        rows = [house(), house(key="b", x=14.0)]
        m = drawn(*rows)
        south = [q for q in sidewalls.sheets(m, sidewalls.outlines(rows)) if q.a[1] == q.b[1] == 0]
        self.assertEqual(sorted(q.id for q in south), sorted(b["id"] for b in rows))
        done = dressed(rows, {"b": {"plain": True}})[1]
        self.assertNotIn("b", {q.id for q in done})
        self.assertLessEqual(max(max(q.a[0], q.b[0]) for q in done), 14.3)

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
