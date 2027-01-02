"""The faults of a town's ground and what takes them out (tools/town/paving.py, treebeds.py)."""

import importlib.util
import json
import math
import struct
import sys
import tempfile
import types
import unittest
from pathlib import Path

HAS_LIBS = all(importlib.util.find_spec(n) for n in ("shapely", "matplotlib", "numpy"))
TOWN = Path(__file__).resolve().parents[2] / "tools" / "town"
if HAS_LIBS:
    sys.path[:0] = [str(TOWN), str(TOWN / "bloomfield")]
    import build
    import dips
    import mesh
    import own
    import paving
    import stallrows
    import treebeds
    from shapely.geometry import LineString, Point, Polygon, box
    from shapely.ops import unary_union

NEVER = (
    "crossings in each other",
    "short pieces of centre line",
    "leaps of a centre line",
    "short dashes",
    "lines of stalls alone",
    "drives with lawn at the kerb",
)


def bars(x, y, n, along=True):
    """The rings of a crossing of `n` bars from (x, y) on, to the east or to the north."""
    out = []
    for k in range(n):
        c = (x + 1.1 * k, y) if along else (x, y + 1.1 * k)
        a, b = (0.25, 1.45) if along else (1.45, 0.25)
        out.append([list(box(c[0] - a, c[1] - b, c[0] + a, c[1] + b).exterior.coords)])
    return out


@unittest.skipUnless(HAS_LIBS, "needs shapely, numpy and matplotlib")
class Shapes(unittest.TestCase):
    def test_two_crossings_part_at_the_corner(self):
        white = bars(0, 0, 8) + bars(0.5, 0.5, 8, False)
        self.assertEqual(len(paving.crossed(white)), 1)
        self.assertEqual(paving.crossed(paving.apart(white)), [])

    def test_a_corner_becomes_one_arc(self):
        road = unary_union([box(0, 0, 60, 10), box(50, -60, 60, 10)])
        road = road | Polygon([(47, 0), (50, 0), (50, -4), (49.6, -2)])  # an angular corner
        new, n = paving.smooth(road)
        self.assertGreaterEqual(n, 1)
        inner = [paving.off_arc(k) for k in paving.corners(new)]
        self.assertLess(max(inner), 0.25)

    def test_a_drive_loses_its_steps(self):
        teeth = [box(0, k, 3 + 0.5 * (k % 2), k + 1) for k in range(12)]
        yard, lawn = unary_union(teeth), box(-10, -5, 20, 20)
        lawn = lawn.difference(yard)
        self.assertGreater(len(paving.jags(yard, lawn)), 8)
        new, green = paving.straight(yard, lawn)
        self.assertEqual(paving.jags(new, green), [])
        self.assertAlmostEqual(new.area + green.area, 30 * 25, 3)

    def test_asphalt_too_small_for_a_car_is_walk_or_lawn(self):
        empty = Polygon()
        d = {"road": box(0, -10, 40, 0), "white": empty, "yellow": empty, "lot": empty,
             "pave": box(0, 0, 40, 2), "lawn": box(20, 2, 40, 20),
             "yard": unary_union([box(2, 2, 8, 3),  # a slip between the walk and a wall
                                  box(12, 2, 16, 10),  # a drive
                                  box(30, 8, 32, 10)])}  # a spot in the lawn  # fmt: skip
        d["lawn"] = d["lawn"].difference(d["yard"])
        wall = box(2, 3, 8, 12)
        cut = {k: g.intersection(box(-5, -12, 5, 30)) for k, g in d.items()}
        self.assertEqual(paving.no_yards(cut, wall, box(-5, -12, 5, 30)), 0)  # the rest is outside
        self.assertEqual(paving.no_yards(d, wall, box(-5, -12, 45, 30)), 2)
        self.assertEqual(d["yard"].bounds, (12, 2, 16, 10))
        self.assertTrue(d["pave"].contains(Point(5, 2.5)))
        self.assertTrue(d["lawn"].contains(Point(31, 9)))

    def test_a_drive_reaches_the_walk(self):
        yard, walk = box(0, 3, 3, 15), box(-20, -2, 20, 0)
        new, scraps, lost = paving.reach_out(yard, box(-20, 0, 20, 20).difference(yard), walk)
        self.assertEqual((lost, scraps.is_empty), (0, True))
        self.assertLess((yard | new).distance(walk), 0.01)

    def test_a_tuft_of_lawn_in_a_walk_is_found_and_a_verge_is_not(self):
        walk, tuft, verge = box(0, 0, 9, 4), box(4, 1, 5, 2), box(0, 4, 9, 5)
        found = paving.tufts(unary_union([tuft, verge]), walk.difference(tuft))
        self.assertEqual([round(g.area, 2) for g in found], [1.0])

    def test_slits_blots_and_lone_stalls(self):
        self.assertEqual(
            len(paving.slits(box(0, 0, 10, 0.3), box(0, -2, 10, 0) | box(0, 0.3, 10, 2))), 1
        )
        self.assertEqual(paving.slits(box(0, 0, 10, 3), box(0, -2, 10, 0)), [])
        lot = box(0, 0, 20, 20)
        self.assertEqual(len(paving.blots(box(5, 5, 7, 7), lot.difference(box(5, 5, 7, 7)))), 1)
        row = [box(2.65 * k, 0, 2.65 * k + 0.1, 5) for k in range(5)]
        self.assertEqual(len(paving.lone(unary_union([*row, box(50, 0, 50.1, 5)]))), 1)
        joined = unary_union([*row, box(0, 2.45, 10.7, 2.55)])
        self.assertEqual(paving.lone(joined), [])
        rows = [Polygon(q) for r in stallrows.ROWS for q in stallrows.lines(r)]
        self.assertEqual(paving.lone(unary_union(rows)), [])

    def test_a_centre_line_is_led_over_where_it_leaps(self):
        def pair(x0, x1, y):
            return [LineString([(x0, y + e), (x1, y + e)]).buffer(0.055, cap_style="flat")
                    for e in (-0.13, 0.13)]  # fmt: skip

        lines = unary_union([*pair(0, 30, 0), *pair(30, 60, 0.6)])
        self.assertEqual(len(paving.leaps(lines)), 1)
        new, n = paving.splice(lines)
        self.assertEqual((n, len(paving.leaps(new))), (1, 0))

    def test_a_crossing_gets_a_paved_way_over_the_lawn(self):
        ends = [((0.0, 0.0), (1.0, 0.0), 0.75)]  # the kerb runs east, the walk is south of it
        new, n, lost = dips.ways(ends, box(-9, -4.5, 9, -3), box(-9, -3, 9, 0), Polygon())
        self.assertEqual((n, lost), (1, 0))
        self.assertTrue(new.contains(LineString([(0, -0.1), (0, -3)])))
        self.assertEqual(dips.ways(ends, Polygon(), box(-9, -9, 9, 0), Polygon())[2], 1)

    def test_joints_follow_the_kerb(self):
        from shapely.strtree import STRtree

        runs = [LineString([(0, 0), (30, 30)])]
        slim, broad = box(5, 1, 6, 2), box(5, -9, 12, -2)
        self.assertAlmostEqual(dips.joints(slim, runs, STRtree(runs)) * 360, 45)
        self.assertAlmostEqual(dips.joints(broad, runs, STRtree(runs)) * 360, 225)


@unittest.skipUnless(HAS_LIBS, "needs shapely, numpy and matplotlib")
class Trees(unittest.TestCase):
    def plan(self, wide, lawn=None):
        laid = {
            "road": box(-50, -8, 50, 0),
            "pave": box(-50, 0, 50, wide),
            "lawn": lawn or Polygon(),
        }
        level = lambda x, y: 0.0  # noqa: E731
        return types.SimpleNamespace(laid=laid, dip=None, top=level, drawn=level,
                                     d={"trees": [[0.0, 1.8, 8.0, 3.0, "PinOak"]]})  # fmt: skip

    def test_a_tree_stands_in_a_bed_at_the_kerb(self):
        p, m = self.plan(4.0), mesh.Mesh()
        treebeds.plant(m, p, Polygon())
        ((x, y, *_),) = p.d["trees"]
        self.assertLess(y, 1.0)
        self.assertGreaterEqual(4.0 - (y + treebeds.BED / 2), treebeds.FREE)
        self.assertGreater(len(m.parts), 0)

    def test_a_tree_goes_to_the_lawn_beside_it_and_out_of_a_narrow_walk(self):
        p = self.plan(2.2, box(-50, 2.2, 50, 9))
        treebeds.plant(mesh.Mesh(), p, Polygon())
        self.assertGreater(p.d["trees"][0][1], 2.2)
        p = self.plan(1.9)
        self.assertEqual(treebeds.plant(mesh.Mesh(), p, Polygon())["taken out"], 1)


@unittest.skipUnless(HAS_LIBS, "needs shapely, numpy and matplotlib")
class Gaps(unittest.TestCase):
    def test_a_gap_beside_a_house_is_lawn_but_the_drive_goes_on_to_the_garage(self):
        gap, drive = box(0, 0, 10, 2), box(0, -8, 3, 0)
        d = {"lawn": box(3, -8, 20, 0), "yard": drive, "pave": Polygon(), "lot": Polygon()}
        paving.fill(d, gap)
        self.assertTrue(d["yard"].buffer(0.01).covers(box(0, 0, 3, 0.8)))
        self.assertTrue(d["lawn"].buffer(0.01).covers(box(4, 0, 10, 2)))
        self.assertAlmostEqual(d["yard"].union(d["lawn"]).area, 8 * 20 + gap.area, 2)

    def test_a_gap_with_paving_all_round_is_paved(self):
        d = {"lawn": Polygon(), "yard": Polygon(), "pave": Polygon()}
        d["lot"] = box(-9, -9, 9, 9).difference(box(0, 0, 4, 4))
        paving.fill(d, box(0, 0, 4, 4))
        self.assertAlmostEqual(d["lot"].area, 18 * 18, 2)


@unittest.skipUnless(HAS_LIBS, "needs shapely, numpy and matplotlib")
class Bloomfield(unittest.TestCase):
    """A piece of the town round the green; the build prints the sweep of the whole."""

    def test_the_ground_round_the_green_has_none_of_the_faults(self):
        d = json.loads((TOWN / "bloomfield" / "plan.json").read_text())
        p = build.Plan(d, own)
        p.window = box(-160, -80, 160, 260)
        left = paving.faults(build.surfaces(p), p.d["white"])
        inside = p.window.buffer(-3)
        for name in NEVER:
            at = [q for q in left[name] if inside.contains(Point(q))]
            self.assertEqual(at, [], name)
        self.assertLess(len(left["steps in the edge of a drive"]), 80)

    def test_no_lawn_lies_on_the_forecourt_of_a_filling_station(self):
        p = build.Plan(json.loads((TOWN / "bloomfield" / "plan.json").read_text()), own)
        p.window = box(465, 105, 535, 170)
        court = own.forecourts().intersection(p.window)
        self.assertGreater(court.area, 500)
        self.assertLess(build.surfaces(p)["lawn"].intersection(court).area, 1)

    def test_the_drive_of_the_flats_is_split_by_a_low_divider(self):
        import drives

        line = LineString(drives.DIVIDER)
        lane = Polygon(drives.DRIVES["flats"])
        self.assertGreater(line.intersection(lane).length, 0.9 * line.length)
        self.assertTrue(math.isclose(drives.HIGH, 0.15))


@unittest.skipUnless(HAS_LIBS, "needs shapely, numpy and matplotlib")
class Rolled(unittest.TestCase):
    def test_the_bars_of_a_crossing_wear_where_wheels_go(self):
        at = paving.rolled([[(0, -50), (0, 50)]])
        bars = [at(box(x - 0.25, -1.5, x + 0.25, 1.5)) for x in (0, 1, 1.8, 2.6, 5)]
        self.assertGreater(min(bars[1], bars[3]), 0.9)
        self.assertLess(max(bars[0], bars[2], bars[4]), 0.1)
        self.assertEqual(at(box(0.2, -0.2, 3.4, 0.2)), 0.0)  # a line to stop at
        self.assertEqual(at(box(0.85, -2.5, 1.15, 2.5)), 0.0)  # thin: a walk's line, no bar
        self.assertEqual(paving.rolled([])(box(0, 0, 0.5, 3)), 0.0)

    def test_worn_paint_says_so_in_its_points(self):
        m = mesh.Mesh(place="t")
        for way, x in ((0.25, 0), (None, 5)):
            m.tris([(x, 0, 0), (x + 1, 0, 0), (x, 1, 0)], [(0, 1, 2)],
                   ("asphalt", "painted_street", "#ffffff"), way=way)  # fmt: skip
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "a.glb"
            mesh.write_glb(m, path)
            raw = path.read_bytes()
        n = struct.unpack("<I", raw[12:16])[0]
        j, blob = json.loads(raw[20 : 20 + n]), raw[28 + n :]
        at = j["meshes"][0]["primitives"][0]["attributes"]
        self.assertNotIn("_WAY", at)
        start = j["bufferViews"][j["accessors"][at["COLOR_0"]]["bufferView"]]["byteOffset"]
        alpha = [struct.unpack_from("<4H", blob, start + 8 * k)[3] for k in range(6)]
        self.assertEqual(alpha, [49151] * 3 + [65535] * 3)


if __name__ == "__main__":
    unittest.main()
