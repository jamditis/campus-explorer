"""The clocks on the campus's towers (blender/scripted/clocks): their shapes, and the plan."""

import json
import math
import sys
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "blender" / "scripted"))

import geom  # noqa: E402
import layout  # noqa: E402
import supersede  # noqa: E402
from clocks import dial  # noqa: E402

AREA = ROOT / "blender" / "scripted" / "clocks"
PLAN = json.loads((AREA / "footprint.json").read_text())
CLOCKS = {b["name"]: b for b in PLAN["buildings"]}
# the middle of each letter, clockwise of its hour, in thousandths of the dial's radius: the mean of
# 030820_32745 and 111119_6615 (the nine from the second alone: a hand hides it in the first)
LETTERS = {
    "I": (1,), "II": (-25, 30), "III": (-52, 2, 61), "IIII": (-81, -26, 31, 87), "V": (5,),
    "VI": (-26, 72), "VII": (-39, 50, 105), "VIII": (-73, 17, 73, 129), "IX": (-86, 29),
    "X": (0,), "XI": (-63, 43), "XII": (-63, 44, 101),
}  # fmt: skip


def area(pts):
    """Signed: positive anticlockwise."""
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(pts, pts[1:] + pts[:1], strict=True)) / 2


def polygons(sheet):
    return [[sheet["verts"][i] for i in f] for f in sheet["faces"]]


def holds(pts, x, y):
    """Whether a convex anticlockwise polygon holds the point."""
    return all(
        (b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0]) >= 0
        for a, b in zip(pts, pts[1:] + pts[:1], strict=True)
    )


def boxed(sheets):
    """The polygons of some sheets, each with the box round it: (x0, x1, y0, y1, points)."""
    out = []
    for p in (p for s in sheets for p in polygons(s)):
        x, y = zip(*p, strict=True)
        out.append((min(x), max(x), min(y), max(y), p))
    return out


def held(boxes, x, y):
    """How many of the polygons hold the point."""
    return sum(x0 <= x <= x1 and y0 <= y <= y1 and holds(p, x, y) for x0, x1, y0, y1, p in boxes)


def runs(sheets, r, a0, a1, n=1500):
    """How many separate pieces of `sheets` the arc of radius r from a0 to a1 (degrees from twelve,
    clockwise) crosses."""
    polys = boxed(sheets)
    count, was = 0, False
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * i / n)
        x, y = r * math.sin(a), r * math.cos(a)
        now = held(polys, x, y) > 0
        count += now and not was
        was = now
    return count


class Shapes(unittest.TestCase):
    """Dials and hands are flat sheets: x to the right as the dial is read, y up, the axis at 0."""

    def sheets(self):
        for style in dial.STYLES:
            for part in dial.dial(style, 1.5):
                yield f"{style} {part['colour']}", part
            for hand in ("hour", "minute"):
                yield f"{style} {hand} hand", dial.hand(style, hand, 1.5)

    def test_faces_are_convex_and_anticlockwise(self):
        for name, s in self.sheets():
            for p in polygons(s):
                self.assertGreater(area(p), 1e-7, name)
                for a, b, c in zip(p, p[1:] + p[:1], p[2:] + p[:2], strict=True):
                    turn = (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])
                    self.assertGreater(turn, -1e-9, name)

    def test_every_sheet_is_whole(self):
        # an edge inside a sheet belongs to two faces that run along it in opposite directions; the
        # others, once each, close into loops: no crack, no overlap along an edge
        for name, s in self.sheets():
            edges = Counter(
                (a, b) for f in s["faces"] for a, b in zip(f, f[1:] + f[:1], strict=True)
            )
            self.assertEqual(set(edges.values()), {1}, name)
            rim = [e for e in edges if e[::-1] not in edges]
            self.assertEqual(sorted(rim), sorted(dial.rim(s)), name)
            self.assertEqual(Counter(a for a, _ in rim), Counter(b for _, b in rim), name)

    def test_the_white_and_black_of_a_dial_fill_it_and_do_not_overlap(self):
        for style in dial.STYLES:
            parts = dial.dial(style, 1.5)
            total = sum(area(p) for s in parts for p in polygons(s))
            if any(s["colour"] == "white" for s in parts):
                self.assertAlmostEqual(total, math.pi * 1.5**2, delta=0.02, msg=style)
            polys = boxed(parts)
            for i in range(4000):  # points spread evenly over the dial (a golden-angle spiral)
                r, a = 1.5 * math.sqrt((i + 0.5) / 4000), i * 2.399963
                hits = held(polys, r * math.sin(a), r * math.cos(a))
                self.assertLessEqual(hits, 1, (style, r, a))

    def test_round_lines_are_true_to_three_millimetres(self):
        for style, r in (("roman", 1.524), ("bars", 1.186)):
            for s in dial.dial(style, r):
                for a, b in dial.rim(s):
                    p, q = s["verts"][a], s["verts"][b]
                    if min(math.hypot(*p), math.hypot(*q)) > 0.999 * r:
                        mid = math.hypot((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
                        self.assertGreater(mid, r - 0.003, style)

    def test_the_roman_dial_reads_one_to_twelve_with_four_strokes_for_four(self):
        # strokes crossed near the outer ends: I, II, III, IIII, V, VI ... (V and X have two each)
        strokes = [1, 2, 3, 4, 2, 3, 4, 5, 3, 2, 3, 4]
        s = dial.dial("roman", 1.0)
        for h, want in enumerate(strokes, 1):
            self.assertEqual(runs(s, 0.82, h * 30 - 15, h * 30 + 15), want, f"hour {h}")
        self.assertEqual(runs(s, 0.91, -3, 357), 60)  # the minute marks

    def test_the_letters_stand_in_reading_order(self):
        # the thick stroke of the V of VI and VIII is to the left of its bars, as one reads round
        # the dial with the feet of the letters to the middle; the X of XII too, the X of IX not
        s = dial.dial("roman", 1.0)

        def widths(h):
            polys, out, start = boxed(s), [], None
            for i in range(3001):
                a = math.radians(h * 30 - 15 + i / 100)
                on = held(polys, 0.835 * math.sin(a), 0.835 * math.cos(a)) > 0
                if on and start is None:
                    start = a
                if not on and start is not None:
                    out.append((a - start) * 0.835)
                    start = None
            return out

        thick, thin = 0.042, 0.02
        for h, want in ((6, "Tnb"), (8, "Tnbbb"), (12, "Tnbb"), (9, "bTn"), (11, "Tnb")):
            got = widths(h)
            self.assertEqual(len(got), len(want), h)
            for w, k in zip(got, want, strict=True):
                self.assertAlmostEqual(w, thin if k == "n" else thick, delta=0.006, msg=(h, got))

    def test_the_letters_stand_where_the_photographs_show_them(self):
        # to 6 thousandths of the radius: 9 mm, half a pixel of the photographs
        self.assertEqual(list(LETTERS), list(dial.HOURS))
        for word, want in LETTERS.items():
            got = [round(1000 * x) for _, x in dial._letters(word)]
            self.assertEqual(len(got), len(want), word)
            for x, m in zip(got, want, strict=True):
                self.assertLessEqual(abs(x - m), 6, (word, got, want))

    def test_the_bar_dial_has_twelve_bars_with_four_heavy_ones(self):
        black = [s for s in dial.dial("bars", 1.0) if s["colour"] == "black"]
        self.assertEqual(runs(black, 0.75, -15, 345), 12)
        self.assertEqual(runs(black, 0.4, -15, 345), 0)
        heavy = [h for h in range(12) if runs(black, 0.75, h * 30 + 2, h * 30 + 2.4, 2)]
        self.assertEqual(heavy, [0, 3, 6, 9])

    def test_hands_reach_where_they_should_and_pass_each_other(self):
        for style in dial.STYLES:
            y = {}
            for which in ("hour", "minute"):
                h = dial.hand(style, which, 1.0)
                ys, xs = [v[1] for v in h["verts"]], [v[0] for v in h["verts"]]
                y[which] = (min(ys), max(ys))
                self.assertAlmostEqual(max(xs), -min(xs), places=9)  # even about its axis
                self.assertLess(h["back"], h["front"])
            self.assertGreater(y["minute"][1], y["hour"][1] + 0.2, style)
            self.assertLess(y["minute"][1], 0.95, style)
            for low, _ in y.values():
                self.assertTrue(-0.35 < low < -0.1, style)  # a tail
            front = max(s["front"] for s in dial.dial(style, 1.0))
            hour, minute = (dial.hand(style, w, 1.0) for w in ("hour", "minute"))
            self.assertGreaterEqual(hour["back"] - front, 0.01 - 1e-9, style)
            self.assertGreaterEqual(minute["back"] - hour["front"], 0.01 - 1e-9, style)

    def test_a_dial_stays_light(self):
        for style, most in (("roman", 3000), ("bars", 1000)):
            n = sum(dial.triangles(s) for s in dial.dial(style, 1.5))
            self.assertLess(n, most, style)
            for w in ("hour", "minute"):
                self.assertLess(dial.triangles(dial.hand(style, w, 1.5)), 200)

    def test_the_dial_faces_the_way_the_plan_says(self):
        # a dial that faces north is read from the north: right is west
        at = dial.placer([10, 20, 100], 0)
        for p, q in (((0, 0, 0), (10, 20, 100)), ((1, 0, 0), (9, 20, 100)),
                     ((0, 1, 0), (10, 20, 101)), ((0, 0, 1), (10, 21, 100))):  # fmt: skip
            for a, b in zip(at(*p), q, strict=True):
                self.assertAlmostEqual(a, b)
        x, y, z = dial.placer([0, 0, 0], 90)(1, 0, 0.5)  # facing east: right is north
        self.assertAlmostEqual(x, 0.5)
        self.assertAlmostEqual(y, 1)


class Plan(unittest.TestCase):
    def test_four_clocks_where_the_photographs_show_them(self):
        self.assertEqual(sorted(CLOCKS), ["njt_north", "uh_east", "uh_north", "uh_south"])
        for name, c in CLOCKS.items():
            self.assertEqual(c["style"], "tower_clock")
            self.assertIn(c["dial"], dial.STYLES, name)
            self.assertTrue(c["evidence"] and c["unverified"], name)
            side = {"north": 0, "east": 90, "south": 180}[name.split("_")[1]]
            self.assertLess(abs(c["facing"] - side), 12, name)
        self.assertEqual({CLOCKS[n]["dial"] for n in CLOCKS if n[:2] == "uh"}, {"roman"})

    def test_the_area_has_tiles_of_its_own_and_no_ground(self):
        lay = layout.load(AREA)
        self.assertTrue(lay["own_tiles"])
        self.assertIsNone(lay["footprint"])
        cells = {layout.tile_group("clocks", *c["centre"][:2]) for c in CLOCKS.values()}
        self.assertEqual(len(cells), 2)  # one tile for each tower

    def test_a_volume_clears_each_old_dial_and_leaves_the_wall(self):
        vols = supersede.check_volumes(PLAN["supersede"]["volumes"])
        for name, c in CLOCKS.items():
            if name.startswith("uh"):  # University Hall's old clocks go with the old building
                continue
            at = dial.placer(c["centre"], c["facing"])
            x, y, z = at(0, 0, 0.12)  # where the old discs stood, 0.1 to 0.17 m off the wall
            here = [v for v in vols if geom.inside(v["ring"], x, y)]
            self.assertTrue(here, name)
            for v in here:
                self.assertLess(v["above"], z - 1.35, v["name"])
                self.assertGreater(v["below"], z + 1.35, v["name"])
                self.assertTrue(v["keep"], v["name"])  # names what it takes
                if "stucco" in v["keep"][0]:  # the wall behind has the discs' material: keep clear
                    self.assertFalse(geom.inside(v["ring"], *at(0, 0, 0.05)[:2]), v["name"])


if __name__ == "__main__":
    unittest.main()
