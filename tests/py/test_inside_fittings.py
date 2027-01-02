"""Glass walls and doors with their frames (blender/scripted/rooms.py), glass guards (handrail.py),
words on an inside wall (writing.py) and the newer furniture (fitout.py)."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "blender" / "scripted"))

import fitout  # noqa: E402
import geom  # noqa: E402
import handrail  # noqa: E402
import rooms  # noqa: E402
import writing  # noqa: E402

FLOOR, CEILING = 10.0, 13.9


def wall(**more):
    run = dict(path=[[0, 0], [6, 0]], thickness=0.06, glazed=True, **more)
    return rooms.glass_wall(run, rooms.run_pieces(run, FLOOR, CEILING, [], None), FLOOR)


class GlassWall(unittest.TestCase):
    door = dict(at=[2, 0], to=[3, 0], leaf="left")

    def test_without_bars_it_is_glass_from_floor_to_ceiling(self):
        panes, bars, solid = wall()
        self.assertEqual((len(panes), bars, solid), (1, [], []))
        self.assertEqual((panes[0]["z0"], panes[0]["z1"]), (FLOOR, CEILING))

    def test_the_glass_ends_at_its_top_and_wall_stands_on_it(self):
        panes, bars, solid = wall(bars=0.9, top=2.9, over=0.2)
        self.assertEqual([p["z1"] for p in panes], [FLOOR + 2.9])
        self.assertEqual([(w["z0"], w["z1"], w["t"]) for w in solid], [(FLOOR + 2.9, CEILING, 0.2)])
        self.assertLessEqual(max(b["z1"] for b in bars), FLOOR + 2.9 + 1e-9)

    def test_posts_stand_at_the_ends_and_never_further_apart_than_asked(self):
        _panes, bars, _solid = wall(bars=0.9)
        posts = sorted(b["p"][0] for b in bars if b["z0"] == FLOOR and b["z1"] == CEILING)
        self.assertAlmostEqual(posts[0], 0.0)
        self.assertAlmostEqual(posts[-1], 6.0 - rooms.BAR)
        self.assertLessEqual(max(b - a for a, b in zip(posts, posts[1:], strict=False)), 0.9)

    def test_nothing_stands_in_a_door(self):
        for part in wall(bars=0.9, top=2.9, openings=[self.door]):
            for b in part:
                x0, x1 = sorted((b["p"][0], b["q"][0]))
                if b["z0"] < FLOOR + 2.0:
                    self.assertTrue(x1 <= 2 + 1e-9 or x0 >= 3 - 1e-9, b)

    def test_a_leaf_is_glass_in_a_frame_with_a_handle_at_its_free_edge(self):
        leaf = dict(p=(0, 0), q=(0, 0.9), t=0.04, z0=FLOOR, z1=FLOOR + 2.1)
        (pane,), frame, (handle,) = rooms.glass_leaf(leaf)
        self.assertEqual(len(frame), 4)
        for b in (pane, *frame):
            self.assertGreaterEqual(min(b["p"][1], b["q"][1]), -1e-9)
            self.assertLessEqual(max(b["p"][1], b["q"][1]), 0.9 + 1e-9)
        self.assertGreater(handle["p"][1], 0.8)  # the hinge is at `p`
        self.assertGreater(handle["t"], leaf["t"])  # it stands off on both sides


class Base(unittest.TestCase):
    """The dark base of a floor's walls."""

    piece = {"p": (0.0, 0.0), "q": (10.0, 0.0), "z0": 4.0, "z1": 7.0, "t": 0.15}

    def test_it_runs_along_a_wall_that_stands_on_the_floor(self):
        f = {"floor": 4.0, "blocks": []}
        self.assertEqual(rooms.standing(f, self.piece), [self.piece])
        self.assertEqual(rooms.standing(f, dict(self.piece, z0=6.1)), [])  # over a door

    def test_it_does_not_run_along_a_stairwell(self):
        well = [[3.0, 0.1], [6.0, 0.1], [6.0, 3.0], [3.0, 3.0]]  # the wall stands beside it
        f = {"floor": 4.0, "blocks": [{"kind": "stair", "ring": well, "z0": 0.0, "z1": 7.0}]}
        a, half, b = rooms.standing(f, self.piece)
        self.assertAlmostEqual(a["q"][0], 3.0)
        self.assertAlmostEqual(b["p"][0], 6.0)
        # the wall's other side, away from the well, keeps its base
        self.assertAlmostEqual(half["p"][1] - half["t"] / 2, -0.075)
        self.assertAlmostEqual(half["p"][1] + half["t"] / 2, 0.0)
        # on the floor where the stair starts it goes on
        low = dict(self.piece, z0=0.0)
        self.assertEqual(rooms.standing(dict(f, floor=0.0), low), [low])


class Handrail(unittest.TestCase):
    def test_a_guard_up_a_stair_keeps_its_height_over_the_nosings(self):
        out = handrail.parts(dict(path=[[0, 0, 0], [3, 0, 2], [5, 0, 2]]))
        for a, b in out["rails"]:
            for x, _y, z in (a, b):
                self.assertAlmostEqual(z, min(x * 2 / 3, 2) + handrail.HEIGHT)
        for pane in out["panes"]:
            self.assertEqual(len(pane), 8)
            self.assertLess(max(p[2] for p in pane[:4]), max(p[2] for p in pane[4:]))

    def test_posts_stand_at_every_corner_once(self):
        out = handrail.parts(dict(path=[[0, 0, 0], [2, 0, 0], [2, 2, 0]], post=1.0))
        feet = sorted(tuple(round(c, 3) for c in foot[:2]) for foot, _head in out["posts"])
        self.assertEqual(feet, [(0, 0), (1, 0), (2, 0), (2, 1), (2, 2)])

    def test_the_rail_to_hold_stands_on_the_side_asked_for(self):
        for side in (1, -1):
            out = handrail.parts(dict(path=[[0, 0, 0], [2, 0, 0]], hold=side))
            self.assertAlmostEqual(out["holds"][0][0][1], side * handrail.OFF)


class Writing(unittest.TestCase):
    line = {"name": "x", "text": "HELLO", "from": [4, 0], "to": [1, 0], "z": 2.0, "height": 0.5}

    def test_words_fill_their_line_and_look_at_their_reader(self):
        """Read from east to west, so the reader stands to the north and looks south."""
        ink = [p for shape in writing.pieces(self.line) for ring in shape for p in ring]
        self.assertAlmostEqual(max(p[0] for p in ink), 4, 2)
        self.assertAlmostEqual(min(p[0] for p in ink), 1, 2)
        self.assertAlmostEqual(min(p[2] for p in ink), 2.0, 2)
        self.assertAlmostEqual(max(p[2] for p in ink), 2.5, 2)
        self.assertGreater(min(p[1] for p in ink), 0)
        for (outline,) in writing.pieces(self.line):
            self.assertGreater(geom.area([(-x, z) for x, _y, z in outline]), 0)

    def test_on_the_floor_they_lie_flat_with_their_heads_away_from_the_reader(self):
        ink = [p for s in writing.pieces(dict(self.line, flat=True)) for r in s for p in r]
        self.assertEqual({round(p[2], 4) for p in ink}, {2.0 + writing.PROUD})
        self.assertAlmostEqual(min(p[1] for p in ink), -0.5, 2)  # west to go, so up is south
        self.assertAlmostEqual(max(p[1] for p in ink), 0.0, 2)

    def test_a_hand_keeps_its_own_shape(self):
        spec = {"from": [3, 0], "to": [1, 0], "z": 1.0, "hand": "ccom/handwriting.json"}
        ink = writing.shapes(spec)
        points = [p for shape in ink for ring in shape for p in ring]
        self.assertAlmostEqual(max(x for x, _z in points), 2.0, 2)
        self.assertAlmostEqual(max(z for _x, z in points), 1.0, 2)  # twice as long as high
        for outline, *holes in ink:
            self.assertGreater(geom.area(outline), 0)
            for hole in holes:
                self.assertLess(geom.area(hole), 0)
                self.assertTrue(all(geom.inside(outline, *p) for p in hole))


class Furniture(unittest.TestCase):
    def boxes(self, name="", **entry):
        f = dict(name="T", floor=FLOOR, ceiling=CEILING, items=[], fitout=[entry])
        items = fitout.furnish(f)["items"]
        return [(i, *b) for i in items if name in i["name"] for b in rooms.copies(i)]

    def test_a_round_table_comes_out_of_a_wall_and_ends_in_a_half_circle(self):
        more = dict(kind="table", at=[0, 0], face=0, width=2.4, depth=1.1, seats=3, round=True)
        ((_i, ring, _z0, _z1),) = [b for b in self.boxes(**more) if len(b[1]) > 8]
        ends = [min(p[1] for p in ring), max(p[1] for p in ring)]
        self.assertAlmostEqual(ends[1] - ends[0], 2.4, 1)
        # to the right of `face` 0 is south: there the end is round, at the wall it is straight
        self.assertEqual(sum(abs(p[1] - ends[1]) < 1e-6 for p in ring), 2)
        self.assertEqual(sum(abs(p[1] - ends[0]) < 1e-6 for p in ring), 1)

    def test_a_striped_carpet_lies_flat_inside_its_edges(self):
        more = dict(kind="rug", at=[0, 0], face=90, width=4.0, depth=3.0, stripes=["#112233"])
        lines = [b for b in self.boxes(**more) if b[0]["colour"] == "#112233"]
        self.assertGreater(len(lines), 1)
        for _i, ring, _z0, z1 in lines:
            x0, y0, x1, y1 = geom.bounds(ring)
            self.assertTrue(-2 <= x0 and x1 <= 2 and -1.5 <= y0 and y1 <= 1.5)
            self.assertLess(z1, FLOOR + 0.03)

    def test_a_panel_hangs_on_its_wall_with_its_patches_before_it(self):
        more = dict(kind="panel", at=[0, 0], face=90, width=2.0, base=0.8, height=1.0)
        patches = [[-0.5, 0.2, 0.3, 0.4, "#ff0000"]]
        boxes = self.boxes(patches=patches, **more)
        self.assertAlmostEqual(min(z0 for _i, _r, z0, _z1 in boxes), FLOOR + 0.8, 1)
        (patch,) = [b for b in boxes if b[0]["colour"] == "#ff0000"]
        sheet = max((b for b in boxes if b is not patch), key=lambda b: geom.area(b[1]))
        self.assertGreater(max(p[1] for p in patch[1]), max(p[1] for p in sheet[1]))


if __name__ == "__main__":
    unittest.main()
