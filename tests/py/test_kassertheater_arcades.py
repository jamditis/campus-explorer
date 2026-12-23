"""The Kasser Theater's arcades: what was measured in photographs from the ground and from the air
(2006 to 2026) and in the 2023 laser scan, and that every part is a closed solid that looks out."""

import json
import math
import sys
import unittest
from pathlib import Path

SCRIPTED = Path(__file__).resolve().parents[2] / "blender" / "scripted"
sys.path[:0] = [str(Path(__file__).parent), str(SCRIPTED)]

from facade import lowroof, masonry  # noqa: E402
from kasseraccess import terrace  # noqa: E402
from kassertheater import (  # noqa: E402
    deckdoor,
    gallery,
    galleryfit,
    galleryroof,
    glassbay,
    porch,
    porchroof,
    street,
    wallsign,
)
from solids import faces_of, loose, volume  # noqa: E402

PLAN = json.loads((SCRIPTED / "kassertheater" / "arcades.json").read_text())["buildings"][0]
TERRACE = json.loads((SCRIPTED / "kasseraccess" / "footprint.json").read_text())["buildings"][0]
SHAPE, SOUTH = porch.Shape(PLAN), gallery.Gallery(PLAN)
# the middles of the piers' faces, (s, u), and the arches' widths: from the piers' edges in thirteen
# photographs whose cameras were solved together, each within 3 cm
PIERS = [(63.95, 14.64), (62.28, 18.95), (60.90, 23.39), (59.81, 27.91), (59.02, 32.48),
         (58.53, 37.08), (58.35, 41.83)]  # fmt: skip
WIDE = (3.67, 3.82, 3.82, 3.82, 3.82, 3.76)
PARTS = {
    "walls": porch.walls,
    "lobby": porch.lobby,
    "vestibule": glassbay.front,
    "fittings": porch.fittings,
    "covering": porchroof.covering,
    "edges": porchroof.edges,
    "brackets": porchroof.brackets,
}
SOUTH_PARTS = {
    "walls": gallery.walls,
    "lobby": gallery.lobby,
    "bay": glassbay.south,
    "floor": gallery.floor,
    "rails": galleryfit.rails,
    "fittings": galleryfit.fittings,
    "covering": galleryroof.covering,
    "edges": galleryroof.edges,
    "brackets": galleryroof.brackets,
    "street wall": street.walls,
    "street fittings": street.fittings,
    "deck door": deckdoor.wall,
}
# the middles of the south arcade's arches, from their edges in five photographs from the air
ARCHES = (2.69, 7.31, 11.93, 16.55, 21.17, 25.79, 30.42, 35.04, 39.66, 44.28, 48.9)


class Porch(unittest.TestCase):
    def test_seven_piers_on_one_circle(self):
        self.assertEqual(len(SHAPE.piers), 7)
        for (a, b), seen in zip(SHAPE.piers, PIERS, strict=True):
            self.assertLess(math.dist(SHAPE.front.at((a + b) / 2), seen), 0.03)

    def test_six_round_arches(self):
        holes = porch.arches(SHAPE)
        wide = [o["a"][1] - o["a"][0] for o in holes]
        for w, seen in zip(wide, WIDE, strict=True):
            self.assertAlmostEqual(w, seen, delta=0.02)
        for o, w in zip(holes, wide, strict=True):
            self.assertAlmostEqual(o["crown"] - o["spring"], w / 2)
            self.assertAlmostEqual(o["crown"], 134.80, 2)
            low, high = PLAN["porch"]["impost"]["z"]
            self.assertTrue(low < o["spring"] < high)

    def test_every_part_is_closed_and_looks_out(self):
        for name, make in PARTS.items():
            with self.subTest(name):
                faces = faces_of(make(SHAPE))
                self.assertEqual(loose(faces), [])
                self.assertGreater(volume(faces), 0.02)

    def test_walls_stand_in_the_floor_and_under_the_roof(self):
        z = [p[2] for ring in faces_of(porch.walls(SHAPE)) for p in ring]
        self.assertLess(min(z), 131.7)
        roof = porchroof.Roof(SHAPE)
        for ring in faces_of(porch.walls(SHAPE)):
            for p in ring:
                if p[2] == max(z):
                    self.assertLess(p[2] + 0.1, roof.level(p[:2]))
        self.assertGreater(max(z), PLAN["porch"]["ceiling"])

    def test_windows_behind_the_arches(self):
        p = PLAN["porch"]
        spots = p["windows"]
        self.assertEqual(len(spots), 8)
        for (_, b), (c, _) in zip(spots, spots[1:], strict=False):
            self.assertGreater(c - b, 0.18)
        self.assertGreater(spots[0][0], p["vestibule"]["side"])
        self.assertLess(spots[-1][1], SHAPE.wall.cross(SHAPE.north))
        self.assertLess(p["head"], p["ceiling"])
        for (a, b), (sill, _) in ((w["a"], w["z"]) for w in p["tower_windows"]):
            self.assertTrue(0 < a < b < PLAN["tower"]["half"] and sill > p["plinth"]["top"])

    def test_the_towers_narrow_window_has_a_thin_metal_sill_and_a_low_crossbar(self):
        parts, front = dict(porch.lobby(SHAPE)), porch.inset(SHAPE.tower["front"], -porch.PROUD)
        w = PLAN["porch"]["tower_windows"][1]
        strip = [(*front.reach(p[:2]), p[2]) for r in parts["silver"] for p in r]
        a, d, z = zip(*strip, strict=True)
        self.assertAlmostEqual(min(z), 132.33)
        self.assertAlmostEqual(max(z), 132.42)
        self.assertAlmostEqual(max(a) - min(a), 0.89)
        self.assertTrue(min(d) < -0.04 and max(d) > w["back"])  # from over the wall to the frame
        bars = [[(*front.reach(p[:2]), p[2]) for p in r] for r in parts["maroon"]]
        inside = [r for r in bars if all(w["a"][0] < q[0] < w["a"][1] and q[1] < 0.2 for q in r)]
        across = {round(q[2], 3) for r in inside for q in r} - {132.42, 132.48, 135.16, 135.22}
        self.assertEqual(across, {133.59, 133.65})
        # no plaster shows between the frame and the strip
        for r in parts["wall"]:
            for q in ((*front.reach(p[:2]), p[2]) for p in r):
                if w["a"][0] + 0.01 < q[0] < w["a"][1] - 0.01 and 0 < q[1] < 0.15:
                    self.assertFalse(132.37 < q[2] < 135.2)

    def test_the_vestibule_stands_in_the_corner_by_the_tower(self):
        glass = [r for key, faces in glassbay.front(SHAPE) if key == "glass" for r in faces]
        north = max(p[1] for r in glass for p in r)
        self.assertTrue(18.7 < north < PLAN["porch"]["windows"][0][0])
        behind = min(SHAPE.tower["north"].reach(p[:2])[1] for r in glass for p in r)
        self.assertLess(behind, 0)  # it comes out of the tower
        inside = [SHAPE.tower["north"].reach(p[:2])[1] for r in glass for p in r]
        self.assertGreater(max(inside), 0.05)

    def test_the_vestibules_glass_follows_the_towers_wall(self):
        """No strip of the wall shows between the tower's corner and the glass, and no bar crosses
        the glass between the sill and the head."""
        parts = dict(glassbay.front(SHAPE))
        deep = {round(SHAPE.tower["north"].reach(p[:2])[1], 3) for r in parts["glass"] for p in r}
        self.assertEqual({d for d in deep if d > 0}, {0.1})
        front = PLAN["porch"]["vestibule"]["front"]
        flat = [r for r in parts["silver"] if len({round(p[2], 4) for p in r}) == 1]
        for ring in flat:
            if all(front - glassbay.DEEP - 1e-6 < p[0] < front + 1e-6 for p in ring):
                self.assertFalse(131.9 < ring[0][2] < 135.3)


class PorchRoof(unittest.TestCase):
    def test_the_roof_meets_the_walls_where_the_photographs_show_it(self):
        roof = porchroof.Roof(SHAPE)
        faces, hips = porchroof.tops(SHAPE)
        south, north = hips[0][-1], hips[1][-1]
        self.assertLess(math.dist(south[:2], (58.81, 15.78)), 0.12)
        self.assertLess(math.dist(north[:2], (54.49, 37.95)), 0.15)
        self.assertAlmostEqual(south[2], 136.77, delta=0.03)
        self.assertAlmostEqual(north[2], 136.69, delta=0.03)
        self.assertAlmostEqual(roof.level((54.43, 18.16)), 137.52, delta=0.03)
        for ring in [faces["south"], faces["north"], *faces["front"]]:
            turn = zip(ring, [*ring[1:], ring[0]], strict=True)
            self.assertGreater(sum(a[0] * b[1] - b[0] * a[1] for a, b in turn), 0)

    def test_the_roof_ends_five_centimetres_inside_the_walls_above(self):
        faces, _ = porchroof.tops(SHAPE)
        deep = {k: [] for k in ("front", "north", "main")}
        for ring in [faces["south"], faces["north"], *faces["front"]]:
            for p in ring:
                deep["front"].append(SHAPE.tower["front"].reach(p[:2])[1])
                deep["main"].append(SHAPE.wall.reach(p[:2])[1])
        self.assertAlmostEqual(max(deep["main"]), porch.IN)
        inside = [d for d in deep["front"] if d < 0.06]
        self.assertAlmostEqual(max(inside), porch.IN)

    def test_the_caps_on_the_hips_are_low_and_small(self):
        for hip in (*porchroof.tops(SHAPE)[1], galleryroof.tops(SOUTH)[1]):
            whole = sum(math.dist(p, q) for p, q in zip(hip, hip[1:], strict=False))
            caps = lowroof.ridge(hip, *porchroof.CAPS)
            self.assertAlmostEqual(whole / len(caps), 0.334, delta=0.012)
            for _, _, low in caps:
                self.assertAlmostEqual(math.dist(low[0], low[-1]), 0.25, 3)
            low, high = caps[0][2], caps[-1][2]
            self.assertAlmostEqual(low[3][2] - hip[0][2], 0.05, delta=0.004)
            self.assertLess(high[3][2], hip[-1][2])  # the last one starts below the wall

    def test_metal_turns_up_at_the_walls_and_lies_on_the_tiles(self):
        for part, roof, names in (
            (porchroof.edges(SHAPE), porchroof.Roof(SHAPE), ("front", "north")),
            (galleryroof.edges(SOUTH), galleryroof.Roof(SOUTH), ()),
        ):
            r = roof.r["flashing"]
            over = [p[2] - roof.level(p[:2]) for n, f in part if n == "zinc" for q in f for p in q]
            self.assertAlmostEqual(max(over), max(r["tower"], r["wall"]), delta=0.012)
            lines = [SHAPE.tower[k] for k in names] or [SOUTH.back]
            for line in lines:
                far = [
                    (-line.reach(p[:2])[1], p[2] - roof.level(p[:2]))
                    for n, f in part if n == "zinc" for q in f for p in q
                    if 0.05 < -line.reach(p[:2])[1] < 0.13
                ]  # fmt: skip
                self.assertAlmostEqual(max(o for o, _ in far), 0.12, 3)
                self.assertAlmostEqual(max(z for _, z in far), 0.03, 3)

    def test_the_eave_is_level_and_covers_the_wall(self):
        r = PLAN["porch"]["roof"]
        lip = [lowroof.out(e, r["gutter"]["out"])[:2] for e in porchroof.eave(SHAPE)]
        middle = SHAPE.front.centre
        round_part = lip[2:-2]
        for p in round_part:
            self.assertAlmostEqual(math.dist(p, middle), 69.57, 2)
        self.assertLess(math.dist(lip[1], (65.51, 13.66)), 0.05)  # the gutter's southern corner
        self.assertLess(math.dist(lip[-2], (59.44, 43.44)), 0.05)  # and its northern one
        for a, b in zip(round_part, round_part[1:], strict=False):
            self.assertLess(math.dist(a, b), 0.5)

    def test_no_tile_hangs_out_past_the_gutter(self):
        lip = PLAN["porch"]["roof"]["gutter"]["out"]
        faces = [r for key, f in porchroof.covering(SHAPE) if "tile" in key for r in f]
        for line, side in ((SHAPE.south, "south"), (SHAPE.north, "north")):
            far = max(-line.reach(p[:2])[1] for r in faces for p in r)
            self.assertLess(far, lip * PLAN["porch"][side]["over"] - 0.03)

    def test_pipes_hang_at_every_second_pier_and_both_ends(self):
        runs, boots, straps = porchroof.pipes(SHAPE)
        self.assertEqual(loose(straps), [])
        self.assertEqual(len(straps), 3 * 6)
        self.assertEqual(len(runs), 5)
        self.assertEqual(loose(boots), [])
        self.assertEqual(len(boots), 5 * 6)
        runs = [run for run, _ in runs]
        south, north = runs[3:]
        # down the corners between the end walls and the walls behind, and out of them at the foot
        for run, line, wall in (
            (south, SHAPE.south, SHAPE.tower["front"]),
            (north, SHAPE.north, SHAPE.wall),
        ):
            for q, reach in ((run[2], 0.17), (run[-1], 0.37)):
                self.assertTrue(-reach < line.reach(q[:2])[1] <= -0.05)
                self.assertTrue(-reach < wall.reach(q[:2])[1] <= -0.05)
        self.assertLess(math.dist(south[-1][:2], (58.524, 11.262)), 0.02)
        for run, i in zip(runs, PLAN["porch"]["downspouts"]["piers"], strict=False):
            a, b = SHAPE.piers[i - 1]
            at, d = SHAPE.front.reach(run[-1][:2])
            self.assertAlmostEqual(at, (a + b) / 2, delta=0.01)
            self.assertLess(d - 0.05, -PLAN["porch"]["impost"]["out"] - 0.05)  # before the impost


def corners(ring):
    """The triangles of a flat ring."""
    return [(ring[0], ring[k], ring[k + 1]) for k in range(1, len(ring) - 1)]


def meets(triangle, low, high):
    """Whether a triangle meets the box between two corners (separating axes)."""
    half = [(b - a) / 2 for a, b in zip(low, high, strict=True)]
    mid = [(b + a) / 2 for a, b in zip(low, high, strict=True)]
    v = [[c - m for c, m in zip(p, mid, strict=True)] for p in triangle]
    edges = [[b - a for a, b in zip(v[k], v[(k + 1) % 3], strict=True)] for k in range(3)]
    unit = [(1, 0, 0), (0, 1, 0), (0, 0, 1)]
    axes = [*unit, cross(edges[0], edges[1]), *(cross(e, n) for e in edges for n in unit)]
    for axis in axes:
        if max(map(abs, axis)) < 1e-9:  # an edge along the box: no axis at all
            continue
        reach = sum(h * abs(c) for h, c in zip(half, axis, strict=True))
        along = [sum(c * d for c, d in zip(p, axis, strict=True)) for p in v]
        if min(along) >= reach or max(along) <= -reach:
            return False
    return True


def cross(p, q):
    return (p[1] * q[2] - p[2] * q[1], p[2] * q[0] - p[0] * q[2], p[0] * q[1] - p[1] * q[0])


def inside(ring, s, u):
    """Whether (s, u) lies in or on a convex anticlockwise ring in plan."""
    pairs = zip(ring, [*ring[1:], ring[0]], strict=True)
    return all((q[0] - p[0]) * (u - p[1]) - (q[1] - p[1]) * (s - p[0]) > -1e-9 for p, q in pairs)


class WhetherATriangleMeetsABox(unittest.TestCase):
    """The wheelchair's test is only as good as this: it must find what stands square to the way."""

    def test_it(self):
        low, high = (0.0, -0.45, 0.01), (10.0, 0.45, 2.0)
        for name, where, seen in (
            ("in the middle", (5.0, 0.0, 1.0), True),
            ("low at the side", (5.0, 0.42, 0.05), True),
            ("just under the top", (5.0, 0.0, 1.96), True),
            ("beside", (5.0, 0.52, 1.0), False),
            ("above", (5.0, 0.0, 2.1), False),
            ("on the floor under it", (5.0, 0.0, -0.05), False),
        ):
            for lean in (0.0, 0.3):  # square to the way, and turned
                x, y = 0.05 * math.cos(lean), 0.05 * math.sin(lean)
                around = [(x, y), (-y, x), (-x, -y), (y, -x)]
                ring = [(where[0] + a, where[1] + b) for a, b in around]
                block = masonry.prism(ring, where[2] - 0.05, where[2] + 0.05)
                hit = any(meets(c, low, high) for face in block for c in corners(face))
                with self.subTest(name, lean=lean):
                    self.assertEqual(hit, seen)
        wall = [(5.0, -9.0, -9.0), (5.0, 9.0, -9.0), (5.0, 0.0, 30.0)]  # wider than the box
        self.assertTrue(meets(wall, low, high))


class WallSign(unittest.TestCase):
    """The theatre's name on the terrace's wall to the court, read in five photographs."""

    def setUp(self):
        self.parts, self.plan = dict(wallsign.sign(PLAN)), PLAN["sign"]

    def test_every_part_is_closed_and_looks_out(self):
        for key, faces in self.parts.items():
            self.assertEqual(loose(faces), [], key)
            self.assertGreater(volume(faces), 0, key)

    def test_the_words_fill_their_lines(self):
        for words, wide, (z0, z1) in self.plan["lines"]:
            letter = [p for r in self.parts["letter"] for p in r if z0 - 0.02 < p[2] < z1 + 0.02]
            s = [p[0] for p in letter]
            self.assertAlmostEqual((min(s) + max(s)) / 2, self.plan["middle"], delta=0.01)
            self.assertAlmostEqual(max(s) - min(s), wide, delta=0.02)
            made = wallsign.places(words, 0, wide, z1 - z0, self.plan["space"])
            self.assertEqual(len(made), len(words.replace(" ", "")))

    def test_it_hangs_on_the_terraces_wall_under_its_coping(self):
        south = next(w for w in TERRACE["walls"] if w["name"] == "south side")
        self.assertEqual(self.plan["face"], south["u"][0])
        s, u, z = zip(*(p for r in faces_of(self.parts.items()) for p in r), strict=True)
        self.assertGreater(min(s), south["s"][0] - 0.2)
        self.assertLess(max(z), south["top"] - TERRACE["coping"]["thick"])
        self.assertLess(max(u), south["u"][0] + 0.03)


class SouthArcade(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parts = {name: make(SOUTH) for name, make in SOUTH_PARTS.items()}
        top = PLAN["gallery"]["floor"]["level"]
        floor = faces_of(cls.parts["floor"])
        cls.slabs = [r for r in floor if all(abs(p[2] - top) < 1e-6 for p in r)]

    def level(self, s, u):
        """The height of the terrace or of the arcade's floor at a point."""
        for ring in self.slabs:
            if inside(ring, s, u):
                return ring[0][2]
        return terrace.level(TERRACE, s, u)

    def test_a_wheelchair_rolls_from_the_terrace_to_the_deck(self):
        way = [(57.0, 3.9), (52.0, 3.6), (46.5, 3.1), (2.3, 3.1)]
        last, solid = None, [r for name in self.parts for r in faces_of(self.parts[name])]
        for r in terrace.rails(TERRACE):
            for p, q, thick in r["bars"]:
                solid += galleryfit.bar(p, q, thick, (1.0, 0.0))
        for w in TERRACE["walls"]:
            (a, b), (c, d) = w["s"], w["u"]
            solid += masonry.prism([(a, c), (b, c), (b, d), (a, d)], w["foot"], w["top"])
        for start, stop in zip(way, way[1:], strict=False):
            n = math.dist(start, stop)
            x, y = ((b - a) / n for a, b in zip(start, stop, strict=True))
            at = [start[0] + x * i * n / 1000 for i in range(1001)]
            heights = [self.level(s, start[1] + y * i * n / 1000) for i, s in enumerate(at)]
            self.assertNotIn(None, heights)
            for i, h in enumerate(heights):
                if last is not None:
                    self.assertLessEqual(abs(h - last), 0.05 * n / 1000 + 2e-4)
                last = h
                self.assertLessEqual(abs(h - heights[max(0, i - round(500 / n))]), 0.02)

            # what a chair takes up, 0.9 m wide and 2 m high, along this stretch
            def along(p, o=start, x=x, y=y):
                s, u = p[0] - o[0], p[1] - o[1]
                return s * x + u * y, u * x - s * y, p[2]

            low, high = (0.0, -0.45, max(heights) + 0.01), (n, 0.45, min(heights) + 2.0)
            for ring in solid:
                turned = [along(p) for p in ring]
                if any(
                    max(c) <= a or min(c) >= b
                    for c, a, b in zip(zip(*turned, strict=True), low, high, strict=True)
                ):
                    continue
                for t in corners(turned):
                    self.assertFalse(meets(t, low, high), f"{ring} stands in the way")

    def test_the_floor_meets_the_terraces_edge_to_edge(self):
        f, east = PLAN["gallery"]["floor"], PLAN["gallery"]["floor"]["east"]
        edge = [p for p in TERRACE["floor"]["walls"] if p[0] == east]
        self.assertEqual(sorted(p[1] for p in edge), f["corners"])
        self.assertAlmostEqual(terrace.floor_level(TERRACE, east), f["level"], 3)
        mine = {round(p[1], 6) for r in self.slabs for p in r if abs(p[0] - east) < 1e-9}
        self.assertEqual((min(mine), max(mine)), tuple(f["corners"]))

    def test_the_way_is_as_wide_as_the_owners_photograph_shows(self):
        g = PLAN["gallery"]
        self.assertAlmostEqual(g["back"] - g["thick"], 2.15, delta=0.06)

    def test_eleven_round_arches(self):
        holes = gallery.arches(SOUTH)
        self.assertEqual(len(holes), 11)
        for o, seen in zip(holes, ARCHES, strict=True):
            (a, b), (low, high) = o["a"], PLAN["gallery"]["impost"]["z"]
            self.assertAlmostEqual((a + b) / 2, seen, delta=0.02)
            self.assertAlmostEqual(b - a, 3.71)
            self.assertAlmostEqual(o["crown"] - o["spring"], (b - a) / 2)
            self.assertTrue(low < o["spring"] < high)

    def test_every_part_is_closed_and_looks_out(self):
        for name, part in self.parts.items():
            with self.subTest(name):
                self.assertEqual(loose(faces_of(part)), [])
                self.assertGreater(volume(faces_of(part)), 0.01)
        for run, across in [*porchroof.pipes(SHAPE)[0], *galleryroof.pipes(SOUTH)]:
            made = lowroof.square_pipe(run, 0.1, across)
            self.assertEqual(loose(made), [])
            self.assertGreater(volume(made), 0.0)

    def test_one_white_course_runs_under_the_arches_and_the_piers(self):
        g, course = PLAN["gallery"], dict(self.parts["walls"])["coping"]
        self.assertEqual({p[2] for r in course for p in r}, {g["joint"][1], g["arches"]["sill"]})
        stones, last = [], course[-8:]
        for i in range(0, len(course) - 8, 6):
            self.assertEqual(loose(course[i : i + 6]), [])
            a, d = zip(
                *(SOUTH.outer.reach(p[:2]) for r in course[i : i + 6] for p in r), strict=True
            )
            self.assertAlmostEqual(min(d), -porch.PROUD)
            self.assertAlmostEqual(max(d), g["thick"] + porch.PROUD)
            stones.append((min(a), max(a)))
        for (_, end), (start, _), joint in zip(
            stones, stones[1:], gallery.joints(SOUTH), strict=False
        ):
            self.assertAlmostEqual((end + start) / 2, joint)
            self.assertLess(start - end, 0.01)
        self.assertEqual(len(stones), 2 * len(ARCHES))  # a joint under each pier and arch
        self.assertEqual(loose(last), [])
        start = min(SOUTH.outer.reach(p[:2])[0] for r in last for p in r)
        self.assertAlmostEqual(start - stones[-1][1], 0.008)

    def test_the_wall_runs_in_one_plane_from_the_arcade_to_the_terraces(self):
        g, course = PLAN["gallery"], dict(self.parts["walls"])["coping"]
        wall = [r for key, faces in self.parts["street wall"] if key == "wall" for r in faces]
        faces = [[SOUTH.outer.reach(p[:2]) for p in r] for r in wall]
        beside = [r for r in faces if max(a for a, _ in r) > SOUTH.east + 0.5]
        self.assertAlmostEqual(min(d for r in beside for _, d in r), 0.0, places=3)
        self.assertAlmostEqual(max(a for r in beside for a, _ in r), g["curb"]["to"] - 0.007)
        low = [p for r in course for p in r if p[0] > SOUTH.east + 0.1]
        self.assertAlmostEqual(min(SOUTH.outer.reach(p[:2])[1] for p in low), -porch.PROUD)
        self.assertAlmostEqual(max(p[0] for p in low), g["curb"]["to"] - 0.004, places=3)
        self.assertAlmostEqual(max(p[1] for p in low), g["curb"]["inner"] + porch.PROUD)
        # the terrace's wall goes on with half a joint's gap, as thick and in the same plane
        south = next(w for w in TERRACE["walls"] if w["name"] == "south side")
        self.assertEqual(south["s"][0], g["curb"]["to"])
        for (s, u), d in (
            ((south["s"][0], south["u"][0]), 0.0),
            ((south["s"][0], south["u"][1]), 0.658),
        ):
            self.assertAlmostEqual(SOUTH.outer.reach((s, u))[1], d, delta=0.002)

    def test_the_metal_climbs_as_high_on_each_wall_as_four_photographs_show(self):
        roof, metal = galleryroof.Roof(SOUTH), dict(self.parts["edges"])["zinc"]
        points = [p for r in metal for p in r]

        def climbs(line, a0, a1):
            at = [(p, *line.reach(p[:2])) for p in points]
            near = [(p[2] - roof.level(line.at(a))) for p, a, d in at if a0 < a < a1 and d < 0.0]
            return max(near)

        recess, end = PLAN["gallery"]["roof"]["band"]["from"], 1.0
        for (line, a0, a1), seen in {
            (SOUTH.tower, -5.2, -4.9): 0.14,
            (SOUTH.tower, recess + 0.01, end + 0.01): 0.235,
            (SOUTH.back, 0.0, 47.0): 0.10,
        }.items():
            self.assertAlmostEqual(climbs(line, a0, a1), seen, delta=0.015)
        reach = [SOUTH.tower.reach(p[:2]) for p in points]
        self.assertAlmostEqual(max(a for a, d in reach if abs(d) < 0.05), end, delta=0.03)

    def test_the_drain_lies_flush_in_the_floor(self):
        cover = dict(self.parts["floor"])["bronze"]
        self.assertEqual({p[2] for r in cover for p in r}, {PLAN["gallery"]["floor"]["level"]})
        s, u = zip(*(SOUTH.outer.reach(p[:2]) for r in cover for p in r), strict=True)
        self.assertAlmostEqual((max(s) - min(s)) * (max(u) - min(u)), 0.3 * 0.25)

    def test_the_way_in_lies_between_the_corner_pier_and_a_short_pier_by_the_tower(self):
        # the corners of both, at s 51.70, are plain to see in three photographs
        gap, head = PLAN["gallery"]["end"]["open"], PLAN["gallery"]["end"]["head"]
        for a, seen in zip(gap, ((51.70, 2.60), (51.70, 6.20)), strict=True):
            self.assertLess(math.dist(SOUTH.end.at(a), seen), 0.02)
        self.assertGreater(SOUTH.end.cross(SOUTH.tower), gap[1] + 0.25)  # the pier stands out of it
        under = [
            r for r in faces_of(self.parts["walls"]) if all(abs(p[2] - head) < 1e-6 for p in r)
        ]
        wide = [p[1] for r in under for p in r if p[0] > 50.9]
        self.assertAlmostEqual(max(wide) - min(wide), gap[1] - gap[0], 2)

    def test_the_glass_bay_stands_where_six_photographs_have_it(self):
        v, g = PLAN["gallery"]["bay"], PLAN["gallery"]
        back, front, nook = (porch.inset(SOUTH.outer, v[k]) for k in ("back", "front", "nook"))
        # the doors' three uprights, each where the lines of sight in two photographs cross
        seen, door = ((48.19, 4.66), (49.11, 4.59), (50.02, 4.62)), v["door"]
        for a, p in zip((door[0] + 0.06, sum(door) / 2, door[1] - 0.06), seen, strict=True):
            self.assertLess(math.dist(front.at(a), p), 0.06)
        # the hall's end shows as far as u 5.0, and a post in the sun half way from there to a step
        self.assertAlmostEqual(back.at(46.4)[1], 5.04, delta=0.02)
        self.assertAlmostEqual(v["posts"][0], (g["hall_end"] + v["step"]) / 2, delta=0.03)
        # the post in the side that looks to the terrace stands in line with that pane
        self.assertAlmostEqual(v["posts"][1], back.at(v["side"])[1], delta=0.05)
        parts = dict(self.parts["bay"])
        frame, glass = ([p for r in parts[k] for p in r] for k in ("pale", "glass"))
        self.assertAlmostEqual(max(p[0] for p in frame if p[1] < 6.2), v["side"])
        self.assertAlmostEqual(nook.at(50.8)[1], 6.25, delta=0.02)
        reach = SOUTH.end.at(0)[0] - SOUTH.thick
        self.assertGreater(min(max(p[0] for p in e) for e in (frame, glass)), reach)  # to the pier
        self.assertGreater(max(SOUTH.tower.reach(p[:2])[1] for p in glass), 0.1)  # into the tower
        self.assertLess(min(p[0] for p in glass), SOUTH.hall.at(0)[0])  # and into the hall

    def test_the_bays_frame_hides_the_edges_of_its_glass(self):
        # no glass stands before its frame, and at every corner of the glass there is a bar
        parts = dict(self.parts["bay"])
        ring = [p[:2] for p in parts["glass"][-1]]
        bars = [parts["pale"][i : i + 6] for i in range(0, len(parts["pale"]), 6)]
        corners = [p for p in ring if 45.8 < p[0] < 50.96 and p[1] < 6.4]
        self.assertEqual(len(corners), 4)
        for s, u in corners:
            near = [
                b
                for b in bars
                if all(
                    min(p[k] for r in b for p in r) - 0.05
                    < x
                    < max(p[k] for r in b for p in r) + 0.05
                    for k, x in ((0, s), (1, u))
                )
            ]
            self.assertTrue(near, (s, u))

    def test_the_bay_leaves_the_way_wide(self):
        near = min(p[1] for r in faces_of(self.parts["bay"]) for p in r)
        self.assertGreater(near - SOUTH.inner.at(48.0)[1], 2.15)

    def test_windows_stand_behind_four_of_the_arches(self):
        lit = []
        for a, b in PLAN["gallery"]["windows"]:
            near = min(range(11), key=lambda i: abs(ARCHES[i] - (a + b) / 2))
            self.assertAlmostEqual((a + b) / 2, ARCHES[near], delta=0.12)
            lit.append(near + 1)
        self.assertEqual(lit, [1, 4, 6, 9])

    def test_the_roof_lies_where_the_scan_has_it(self):
        roof, peak = galleryroof.Roof(SOUTH), None
        slopes, hip = galleryroof.tops(SOUTH)
        peak = hip[-1]
        self.assertLess(math.dist(peak, (46.3, 7.35, 137.2)), 0.12)
        for s in (5.0, 25.0, 45.0):
            self.assertAlmostEqual(roof.level(SOUTH.back.at(s)), 136.49, delta=0.02)
            self.assertAlmostEqual(roof.level(SOUTH.outer.at(s, -0.96)), 135.55, delta=0.01)
        self.assertAlmostEqual(roof.level(galleryroof.east(SOUTH).at(2.0, -0.96)), 135.55, 2)
        for ring in slopes:
            for a, b, c in corners(ring):  # flat, so that every way of cutting it gives one face
                self.assertAlmostEqual(self.slope(a, b, c), self.slope(*ring[:3]), 3)
        walls = max(p[2] for r in faces_of(self.parts["walls"]) for p in r)
        self.assertTrue(PLAN["gallery"]["ceiling"] < walls < roof.level(SOUTH.outer.at(9)))

    @staticmethod
    def slope(a, b, c):
        x, y, z = cross(*([q - p for p, q in zip(a, e, strict=True)] for e in (b, c)))
        return round(math.hypot(x, y) / abs(z), 4)

    def test_the_gutters_lip_is_where_the_scan_hits_it(self):
        lip = PLAN["gallery"]["roof"]["gutter"]["out"]
        west, corner, _ = (lowroof.out(e, lip)[:2] for e in galleryroof.eave(SOUTH))
        self.assertTrue(0.34 <= west[1] < corner[1] <= 0.62)
        self.assertTrue(52.65 < corner[0] < 52.81)

    def test_pipes_run_from_the_gutter_to_the_ground_clear_of_the_wall(self):
        runs = galleryroof.pipes(SOUTH)
        for (run, _), at in zip(runs[::2], (14.24, 28.11, 41.97), strict=True):
            a, d = SOUTH.outer.reach(run[-1][:2])
            self.assertAlmostEqual(a, at, delta=0.02)
            self.assertLess(d + 0.05, -PLAN["gallery"]["impost"]["out"] - 0.02)
            self.assertLess(run[-1][2], 126.0)

    def test_the_decks_door_stands_in_the_middle_of_the_way(self):
        d, part = PLAN["gallery"]["deck"], dict(self.parts["deck door"])
        level = PLAN["gallery"]["floor"]["level"]
        frame = [p for r in part["pale"] for p in r]  # the door and its sidelight as one
        a, b = min(p[1] for p in frame), max(p[1] for p in frame)
        way = [e.at(d["face"])[1] for e in (SOUTH.inner, SOUTH.back)]
        self.assertAlmostEqual((a + b) / 2, sum(way) / 2, delta=0.01)
        self.assertAlmostEqual(b - a, 1.8)
        self.assertAlmostEqual(max(p[2] for p in frame) - level, 2.3)
        glass = [p[2] for r in part["glass"] for p in r]
        self.assertLess(min(glass) - level, 0.25)  # a door to walk through, down to the floor
        text = [p for r in part["sign"] for p in r]
        wide = max(p[1] for p in text) - min(p[1] for p in text)
        self.assertAlmostEqual(wide, 1.44, 2)
        self.assertGreater(min(p[1] for p in text), way[0])
        self.assertGreater(min(p[0] for r in faces_of(self.parts["deck door"]) for p in r), 0.95)

    def test_what_hangs_on_the_street_wall_stands_on_it(self):
        s = PLAN["gallery"]["street"]
        for m in (*s["louvres"]["at"], *s["windows"]["at"]):  # each in a field between two joints
            step = PLAN["gallery"]["arches"]["pitch"] / 2
            place = (m - ARCHES[0]) / step % 1
            self.assertAlmostEqual(place, 0.5, delta=0.05)
        for _, a0, a1, z0, z1, *_ in s["boxes"]:
            self.assertTrue(40 < a0 < a1 < 46 and s["foot"] < z0 < z1 < 131.8)


if __name__ == "__main__":
    unittest.main()
