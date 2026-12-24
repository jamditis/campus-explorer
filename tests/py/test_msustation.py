"""Montclair State University station: what photographs with solved cameras and the laser scan of
2017 say, checked on the finished faces; that every part is a closed solid; that one can walk from
the plaza over the bridge to the platform; and that the trains have room."""

import json
import math
import sys
import unittest
from itertools import pairwise
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPTED = ROOT / "blender" / "scripted"
sys.path[:0] = [str(Path(__file__).parent), str(SCRIPTED)]

from facade.lines import frame  # noqa: E402
from msustation import assembly, canopy, materials, platform  # noqa: E402
from solids import bounds, faces_of, height, islands, loose, shared_planes, volume  # noqa: E402

FOLDER = SCRIPTED / "msustation"
OWN = {"platform": platform, "canopy": canopy}
FILES = "stairs", "bridge", "towers", "platform", "canopy", "sign"
PLANS = {
    b["name"]: assembly.whole(b)
    for f in FILES
    for b in json.loads((FOLDER / f"{f}.json").read_text())["buildings"]
}
ALL = {
    (name, label): (made, bars)
    for name, plan in PLANS.items()
    for label, made, bars in OWN.get(name, assembly).parts(plan)
}
ISLAND = "platform", "canopy"  # these stand in the platform's own frame
HALLS = [f for (n, _), (made, _) in ALL.items() if n not in (*ISLAND, "sign_UNVERIFIED")
         for f in faces_of(made)]  # fmt: skip


def of(name, label="", *keys):
    return faces_of(ALL[name, label][0], *keys)


def placed(name, faces):
    """Faces in the model's metres."""
    at = frame(PLANS[name])
    return [[tuple(at(*p)) for p in ring] for ring in faces]


class Solids(unittest.TestCase):
    def test_every_part_closes(self):
        for key, (made, _) in ALL.items():
            with self.subTest(key):
                self.assertEqual(loose(faces_of(made))[:3], [])

    def test_every_solid_looks_out(self):
        for key, (made, _) in ALL.items():
            for piece in islands(faces_of(made)):
                near = bounds(piece)
                with self.subTest((key, near)):
                    self.assertGreater(volume(piece, tuple(b[0] for b in near)), 0)

    def test_no_two_faces_in_view_share_a_plane(self):
        self.assertEqual(shared_planes(HALLS, HALLS)[:6], [])
        island = [f for (n, _), (made, _) in ALL.items() if n in ISLAND for f in faces_of(made)]
        self.assertEqual(shared_planes(island, island)[:6], [])

    def test_the_materials_are_those_in_use(self):
        used = {k for made, _ in ALL.values() for k, faces in made if faces}
        used |= {rod[0] for _, rods in ALL.values() for rod in rods}
        used |= {w["what"] for plan in PLANS.values() for w in plan.get("words", [])}
        self.assertEqual(used, set(materials.MATERIALS))

    def test_the_names_are_short_enough_for_blender(self):
        for name, label in ALL:
            self.assertLessEqual(len(f"SW_MSU_Station_{name}{label}_words_-1_6"), 63)

    def test_what_is_guessed_says_so_in_its_name(self):
        hidden = {n + label for n, label in ALL if (n + label).endswith("_UNVERIFIED")}
        self.assertEqual(hidden, {"canopy_windbreaks_south_UNVERIFIED", "sign_UNVERIFIED"})

    def test_each_unseen_zone_becomes_an_object_that_says_so(self):
        for name, plan in PLANS.items():
            parts, zones = OWN.get(name, assembly).parts(plan), plan.get("unseen", [])
            with self.subTest(name):
                names = [at for at, _, _ in assembly.finished(plan, parts)]
                base = name.removesuffix("_UNVERIFIED")
                self.assertLessEqual({f"{base}_{z['name']}_UNVERIFIED" for z in zones}, {*names})
                before, after = (
                    sorted(str(f) for _, pieces, rods in p for f in [*faces_of(pieces), *rods])
                    for p in (assembly.finished(plan | {"unseen": []}, parts),
                              assembly.finished(plan, parts))
                )  # fmt: skip
                self.assertEqual(before, after)
                for at in names:
                    self.assertLessEqual(len(f"SW_MSU_Station_{at}_-3_-3"), 63)
                    if name.endswith("_UNVERIFIED"):
                        self.assertTrue(at.endswith("_UNVERIFIED"), at)

    def test_the_station_stays_light(self):
        """Before faces in one plane are joined, and without the letters."""
        rods = sum(20 for _, r in ALL.values() for _ in r)
        faces = sum(len(f) - 2 for made, _ in ALL.values() for f in faces_of(made))
        self.assertLess(faces + rods, 93000)


class Scan(unittest.TestCase):
    """Roof planes of the laser scan of 2017."""

    def test_the_ridges(self):
        for name, s, u, z in (
            ("bridge", 81.49, 9, 121.64), ("lantern", 77.53, 0.05, 124.72),
            ("lift_tower", 84.56, -11.77, 123.85), ("lift_house", 86.2, -12.4, 111.53),
            ("stair_west", 84.0, 12.67, 120.67),
            ("stair_north", 96.9, 0.05, 114.99), ("stair_south", 63.5, 0.05, 114.99),
        ):  # fmt: skip
            with self.subTest(name):
                self.assertAlmostEqual(height(of(name), s, u), z, delta=0.1)

    def test_the_canopy_keeps_its_height_over_the_platform(self):
        """The valley 112.788 - 0.0101 s and the platform 109.62 - 0.01036 s, both raised."""
        for s in (20, 60.5 - 2, 110, 150, 200):
            valley = min(height(of("canopy"), s, u) for u in (-0.02, 0.02))
            top = height(of("platform"), s, 1.2)
            with self.subTest(s):
                self.assertAlmostEqual(valley - top, 3.17 + 0.00026 * s, delta=0.09)

    def test_the_length_of_the_platform(self):
        s, _, _ = bounds(of("platform", "", "tactile"))
        self.assertEqual(s, (-2.0, 244.0))


def tracks():
    """The middles of the two tracks by the platform as the trains run, in the model's metres."""
    routes = json.loads((ROOT / "viewer" / "tracks.json").read_text())["routes"]
    for route in routes.values():
        p = route["points"]
        yield [(p[i], -p[i + 2], p[i + 1]) for i in range(0, len(p), 3)]


def away(p, line):
    """How far a point is from a track's middle in plan, and the height of its rails there."""
    best = math.inf, 0.0
    for a, b in pairwise(line):
        d = b[0] - a[0], b[1] - a[1]
        long = d[0] ** 2 + d[1] ** 2
        t = ((p[0] - a[0]) * d[0] + (p[1] - a[1]) * d[1]) / long if long else 0.0
        t = min(1.0, max(0.0, t))
        x = a[0] + t * d[0], a[1] + t * d[1]
        best = min(best, (math.dist(p[:2], x), a[2] + t * (b[2] - a[2])))
    return best


class Trains(unittest.TestCase):
    def test_nothing_stands_in_their_way(self):
        """A coach is 1.6 m wide to each side and 4.6 m high over the rails."""
        lines = [[p for p in line if 900 < p[1] < 1300] for line in tracks()]
        for (name, label), (made, bars) in ALL.items():
            corners = {p for f in placed(name, faces_of(made)) for p in f}
            at = frame(PLANS[name])
            corners |= {tuple(at(*p)) for _, _, *ends in bars for p in ends}
            for line in lines:
                if len(line) < 2:
                    continue
                for p in corners:
                    d, rail = away(p, line)
                    if d < 1.6 and rail + 0.15 < p[2] < rail + 4.6:
                        self.fail(f"{name}{label} at {[round(c, 2) for c in p]}, {d:.2f} m")

    def test_the_platform_reaches_the_coaches(self):
        lines = [[p for p in line if 900 < p[1] < 1300] for line in tracks()]
        at = frame(PLANS["platform"])
        for side in ("east", "west"):
            for s, u in PLANS["platform"][side]:
                if not 0 < s < 230:
                    continue
                p = at(s, u, platform.level(PLANS["platform"]["top"], s))
                d, rail = min(away(p, line) for line in lines if len(line) > 1)
                with self.subTest((side, s)):
                    self.assertAlmostEqual(d, 1.7, delta=0.06)
                    self.assertAlmostEqual(p[2] - rail, 1.21, delta=0.06)


def floor(faces, s, u, z):
    """The level one stands on at a place, coming from the level z."""
    near = [f for f in faces if all(z - 0.4 < p[2] < z + 0.25 for p in f)]
    return height(near, s, u)


def struck(faces, p, q):
    """Whether a wall stands between two points at one level: seen in plan, face by face."""
    for ring in faces:
        zs = [x[2] for x in ring]
        if not min(zs) < p[2] < max(zs):
            continue
        cut = []
        for a, b in zip(ring, [*ring[1:], ring[0]], strict=True):
            if (a[2] > p[2]) != (b[2] > p[2]):
                t = (p[2] - a[2]) / (b[2] - a[2])
                cut.append((a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])))
        for a, b in zip(cut[::2], cut[1::2], strict=False):
            d = (q[0] - p[0]) * (b[1] - a[1]) - (q[1] - p[1]) * (b[0] - a[0])
            if abs(d) < 1e-9:
                continue
            t = ((a[0] - p[0]) * (b[1] - a[1]) - (a[1] - p[1]) * (b[0] - a[0])) / d
            w = ((a[0] - p[0]) * (q[1] - p[1]) - (a[1] - p[1]) * (q[0] - p[0])) / d
            if 0 <= t <= 1 and 0 <= w <= 1:
                return True
    return False


class Ways(unittest.TestCase):
    """One walks through: at every step a floor no more than a stair's rise away, and no wall."""

    def walk(self, way, z):
        for a, b in pairwise(way):
            count = max(1, round(math.dist(a, b) / 0.1))
            for k in range(count):
                p, q = ([a[i] + (b[i] - a[i]) * t / count for i in (0, 1)] for t in (k, k + 1))
                level = floor(HALLS, *q, z)
                self.assertIsNotNone(level, (q, z))
                self.assertLess(abs(level - z), 0.19, (q, z, level))
                for up in (0.5, 1.2, 1.9):
                    high = max(level, z) + up
                    self.assertFalse(struck(HALLS, (*p, high), (*q, high)), (q, high))
                z = level
        return z

    west = [(96.08, 13.0), (93.0, 12.67), (88.2, 12.67), (88.2, 15.43), (94.7, 15.43),
            (94.7, 12.67), (81.5, 12.67), (81.5, 0.05)]  # fmt: skip

    def test_from_the_plaza_to_the_bridge(self):
        self.assertAlmostEqual(self.walk(self.west, 107.29), 117.07, places=2)

    def test_from_the_east_door_to_the_bridge(self):
        s, u = PLANS["stair_east"]["turn"]
        east = [(2 * s - a, 2 * u - b) for a, b in self.west]
        self.assertAlmostEqual(self.walk(east, 107.29), 117.07, places=2)

    def test_from_the_bridge_to_the_platform(self):
        """The last riser of either stair comes down on the platform."""
        at, on = frame(PLANS["bridge"]), frame(PLANS["platform"])
        (x0, y0, _), (x1, y1, _) = on(0, 0, 0), on(1, 0, 0)
        south = [(81.5, 2.4), (76.2, 2.4), (76.2, 0.05), (59.75, 0.05)]  # round the lift
        for way in ([(81.5, 0.05), (101.6, 0.05)], south):
            z = self.walk(way, 117.07)
            x, y, _ = at(*way[-1], 0)
            s = (x - x0) * (x1 - x0) + (y - y0) * (y1 - y0)
            top = platform.level(PLANS["platform"]["top"], s)
            with self.subTest(way[-1]):
                self.assertLess(abs(z - top), 0.19)
                self.assertLess(top - z, 0.02)


class Doors(unittest.TestCase):
    def test_the_leaves_fill_their_opening(self):
        for name in ("stair_west", "stair_east"):
            at = frame(PLANS[name])
            leaves = PLANS[name]["doors"]["leaves"]
            for leaf in leaves:
                self.assertAlmostEqual(math.dist(leaf["at"], leaf["to"]), 1.04, delta=0.01)
            ends = [at(s, 13.67, 0)[:2] for s in (97.12, 95.04)]
            if name == "stair_east":
                ends = [at(162.98 - s, 0.12 - 13.67, 0)[:2] for s in (97.12, 95.04)]
            spots = [tuple(leaf[k]) for leaf in leaves for k in ("at", "to")]
            for end in ends:
                self.assertLess(min(math.dist(end, p) for p in spots), 0.03)


if __name__ == "__main__":
    unittest.main()
