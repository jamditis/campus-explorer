"""The library's furniture (blender/scripted/library_furniture.py) and its plan."""

import ast
import json
import math
import sys
import unittest
from collections import Counter
from pathlib import Path

SCRIPTED = Path(__file__).resolve().parents[2] / "blender" / "scripted"
sys.path.insert(0, str(SCRIPTED))

import fitout  # noqa: E402
import geom  # noqa: E402
import library_furniture as library  # noqa: E402
import library_hall  # noqa: E402
import room_fittings  # noqa: E402
import rounded  # noqa: E402
import writing  # noqa: E402

PLAN = json.loads((SCRIPTED / "libraryinside" / "interior.json").read_text())["interiors"][0]
SIZES = {"false_ceiling": {"width": 3.0, "depth": 2.0, "height": 2.7}}


class Furniture(unittest.TestCase):
    def setUp(self):
        self.f = fitout.Frame((0.0, 0.0), 90.0, 0.0)  # s is east, d is north

    def test_round_and_leaning_pieces_are_closed_and_look_outside(self):
        for name, make in {**library.KINDS, **library_hall.KINDS}.items():
            for part in make(self.f, SIZES.get(name, {})):
                if len(part) < 7 or part[0] == "chair_leg":
                    continue
                points, curved, flat = part[6]
                faces = [tuple(x) for x in curved + flat]
                edges = Counter(e for q in faces for e in zip(q, q[1:] + q[:1], strict=True))
                self.assertTrue(all(n == 1 and edges[b, a] == 1 for (a, b), n in edges.items()))
                self.assertGreater(rounded._volume(points, faces), 0, name)

    def test_the_books_of_a_range_stand_back_from_its_boards(self):
        made = library.bookcase(self.f, {"width": 4.0, "shelves": 6})
        books = next(p for p in made if p[1] == "books")
        boards = [p for p in made if p[0] == "shelf" and p[5] - p[4] < 0.03]
        depth = lambda p: max(y for _, y in p[3])  # noqa: E731
        self.assertLess(depth(books), max(map(depth, boards)) - 0.04)
        feet = sorted({round(p[4], 3) for p in boards})
        self.assertEqual(feet, [round(k * library.ROW, 3) for k in range(6)])

    def test_a_window_has_as_many_panes_as_it_says(self):
        made = library.sash(self.f, {"cols": 4, "tiers": 3, "post": 1, "base": 1.0, "height": 2.0})
        bars = [p for p in made if p[4] > 1.0 and p[5] < 3.0]
        level = [p for p in bars if p[5] - p[4] < 0.031]
        upright = [p for p in bars if p[5] - p[4] > 1.5]
        self.assertEqual((len(level), len(upright)), (2, 3))  # the middle one is the post

    def test_a_downlight_is_a_round_lens_in_its_ring_under_the_tiles(self):
        room = {"width": 6.0, "depth": 6.0, "height": 2.7}
        bare = room_fittings.ceiling(self.f, {**room, "lights": [[0, 0]]})
        lit = room_fittings.ceiling(
            self.f, {**room, "lights": [[0, 0]], "downlights": [[2, 1], [3, 3]]}
        )
        new = [p for p in lit if p not in bare]
        self.assertEqual(len(new), 4)
        self.assertEqual(sum(tuple(p[:3]) == room_fittings.LENS for p in new), 2)
        self.assertTrue(all(2.6 < p[4] < p[5] <= 2.7 for p in new))

    def test_the_stripes_of_a_rug_fill_it_without_a_gap(self):
        made = library.striped_rug(self.f, {"width": 4.3, "depth": 15.0})
        area = lambda p: geom.area(p[3])  # noqa: E731
        self.assertAlmostEqual(sum(map(area, made)), 4.3 * 15.0, places=3)


class Plan(unittest.TestCase):
    def test_everything_stands_inside_the_walls(self):
        inside = PLAN["inside"]
        for entry in PLAN["fitout"]:
            x, y = entry["at"]
            self.assertTrue(geom.inside(inside, x, y), entry)

    def test_no_furniture_stands_in_a_column(self):
        made = fitout.furnish(dict(PLAN, items=[]))["items"]
        for column in PLAN["solids"]:
            x = sum(p[0] for p in column["ring"]) / 4
            y = sum(p[1] for p in column["ring"]) / 4
            for item in made:
                for ring, z0, _ in item["boxes"]:
                    if z0 < PLAN["top"] + 1.9 and "floor" not in item["name"]:
                        hit = geom.inside(ring, x, y)
                        self.assertFalse(hit, (column["name"], item["name"]))


class Words(unittest.TestCase):
    def test_words_that_run_down_a_wall_keep_their_place(self):
        spec = {"text": "STUDY", "from": [0, 0], "to": [0.2, 0], "z": 3.0, "height": 0, "down": 1.5}
        points = [p for shape in writing.pieces(spec) for ring in shape for p in ring]
        for axis, low, high in ((0, 0.0, 0.2), (2, 1.5, 3.0)):
            values = [p[axis] for p in points]
            self.assertAlmostEqual(min(values), low, 1)
            self.assertAlmostEqual(max(values), high, 1)
        self.assertTrue(all(math.isclose(p[1], -writing.PROUD) for p in points))


class Names(unittest.TestCase):
    def test_no_module_behind_layout_has_the_name_of_a_building_in_bloomfield(self):
        """town/bloomfield/drives.py imports `layout`: a shared name gives the wrong file."""
        seen, todo = set(), ["layout"]
        while todo:
            path = SCRIPTED / f"{(name := todo.pop())}.py"
            if name in seen or not path.exists():
                continue
            seen.add(name)
            for node in ast.walk(ast.parse(path.read_text())):
                if isinstance(node, ast.Import):
                    todo += [a.name for a in node.names]
                elif isinstance(node, ast.ImportFrom) and node.module:
                    todo.append(node.module)
        self.assertIn("library_furniture", seen)
        town = SCRIPTED.parents[1] / "tools" / "town" / "bloomfield"
        self.assertEqual(seen & {p.stem for p in town.glob("*.py")}, set())


if __name__ == "__main__":
    unittest.main()
