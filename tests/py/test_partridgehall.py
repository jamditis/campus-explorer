"""Partridge Hall's walls, arcade, porches and roof: what the photographs (2017 to 2026) and the
2023 laser scan say, checked on the finished faces, and that every part is a closed solid."""

import json
import re
import sys
import unittest
from pathlib import Path

SCRIPTED = Path(__file__).resolve().parents[2] / "blender" / "scripted"
sys.path[:0] = [str(Path(__file__).parent), str(SCRIPTED)]

import geom  # noqa: E402
import supersede  # noqa: E402
from facade import blocks  # noqa: E402
from facade.lines import frame  # noqa: E402
from partridgehall import arcade, materials, porches, roof, rooftop, walls  # noqa: E402
from solids import (  # noqa: E402
    bounds,
    faces_of,
    height,
    islands,
    loose,
    middle,
    openings,
    shared_planes,
    volume,
)

FOLDER = SCRIPTED / "partridgehall"
MODULES = {"walls": walls, "arcade": arcade, "porches": porches, "roof": roof, "rooftop": rooftop}
PLANS = {n: json.loads((FOLDER / f"{n}.json").read_text())["buildings"][0] for n in MODULES}
ALL = {(n, label): (a, b) for n, m in MODULES.items() for label, a, b in m.parts(PLANS[n])}
SHELL = ALL["walls", "_walls"][0]
HIDDEN = {
    ("walls", "_west_high_windows_UNVERIFIED"),
    ("walls", "_south_west_porch_door_UNVERIFIED"),
    ("walls", "_north_ground_windows_UNVERIFIED"),
    ("roof", "_brackets_UNVERIFIED"),
    ("roof", "_downpipes_UNVERIFIED"),
}


def everything(*but):
    return [f for key, (made, _) in ALL.items() if key[1] not in but for f in faces_of(made)]


def panes(side, deep=0.33):
    """The panes of a wall: [(middle along the wall in the frame's own numbers, half, z0, z1)]."""
    ring = [tuple(p) for p in PLANS["walls"]["ring"]]
    line = blocks.side(ring, PLANS["walls"]["sides"][side])[0]
    k = max((0, 1), key=lambda i: abs(line.w[i]))
    found = openings(SHELL, line, deep)
    return [
        (line.start[k] + line.w[k] * (a + b) / 2, (b - a) / 2, z0, z1) for a, b, z0, z1, _ in found
    ]


class Solids(unittest.TestCase):
    def test_every_part_closes_and_looks_out(self):
        for key, (made, _) in ALL.items():
            with self.subTest(key):
                self.assertEqual(loose(faces_of(made))[:3], [])
                self.assertGreater(volume(faces_of(made)), 0)

    def test_every_single_solid_looks_out(self):
        for (name, label), (made, _) in ALL.items():
            faces = faces_of(made)
            if len(faces) > 6000:  # the walls: one body, checked above
                continue
            for piece in islands(faces):
                with self.subTest((name, label, bounds(piece))):
                    self.assertGreater(volume(piece, middle(piece)), 0)

    def test_no_two_faces_in_view_share_a_plane(self):
        """Round tiles and their caps lie over each other as they do on the roof."""
        flat = [
            face
            for (_, label), (made, _) in ALL.items()
            if label != "_caps" and not label.endswith("_rake_tiles")
            for key, faces in made
            if not key.startswith("round")
            for face in faces
        ]
        self.assertEqual(shared_planes(flat, flat)[:4], [])

    def test_the_materials_are_those_in_use(self):
        used = {key.split()[-1] for made, _ in ALL.values() for key, faces in made if faces}
        used |= {rod[0] for _, rods in ALL.values() for rod in rods}
        self.assertEqual(used, set(materials.MATERIALS))

    def test_the_names_are_short_enough_for_blender(self):
        for name, label in ALL:
            self.assertLessEqual(len(f"SW_Partridge_Hall_{name}{label}"), 63)

    def test_the_hall_stays_light(self):
        self.assertLess(sum(len(f) - 2 for f in everything()), 90000)

    def test_what_no_photograph_shows_says_so_in_its_name(self):
        self.assertEqual({key for key in ALL if key[1].endswith("_UNVERIFIED")}, HIDDEN)

    def test_walls_and_piers_stand_in_the_ground(self):
        """The lowest old ground beside the hall lies at 138.63."""
        for key in (("walls", "_walls"), ("arcade", "_wall"), ("porches", "_north")):
            self.assertAlmostEqual(bounds(faces_of(ALL[key][0]))[2][0], 138.2, delta=0.001)


class Windows(unittest.TestCase):
    def check(self, side, places, half, rows, deep=0.33):
        found = panes(side, deep)
        for at in places:
            for z0, z1 in rows:
                with self.subTest((side, at, z0)):
                    self.assertTrue(
                        any(
                            abs(c - at) < 0.03
                            and abs(h - half) < 0.03
                            and abs(a - z0) < 0.04
                            and abs(b - z1) < 0.04
                            for c, h, a, b in found
                        )
                    )

    def test_twelve_on_each_floor_of_the_long_fronts(self):
        """Three, six and three on floors 2 to 4; the middle's ground floor has doors."""
        square, tall = [(144.6, 145.84), (148.26, 149.5)], [(151.95, 153.21)]
        for side in ("south", "north"):
            for at, wall in (
                ((1.55, 3.84, 6.15), side + "_e"),
                ((9.27, 11.34, 13.4, 16.6, 18.65, 20.72), side),
                ((23.84, 26.15, 28.44), side + "_w"),
            ):
                self.check(wall, at, 0.65, square, 0.2)
                self.check(wall, at, 0.31, tall, 0.2)
        self.check("south_e", (1.55, 3.84, 6.15), 0.65, [(140.97, 142.16)], 0.2)
        self.assertEqual(len([p for p in panes("north", 0.2) if p[2] > 144]), 18)

    def test_the_inferred_windows_to_the_north_stand_in_gaps_of_the_wall(self):
        """No face of the wall lies before their glass, and the glass is that of the south front."""
        found = faces_of(ALL["walls", "_north_ground_windows_UNVERIFIED"][0], "glass")
        self.assertEqual(len(found), 24)
        wall = [bounds([f]) for f in faces_of(SHELL)]
        for f in found:
            (s, _), (u0, u1), (z0, z1) = bounds([f])
            before = [
                b
                for b in wall
                if b[0][0] > s
                and b[1][0] < (u0 + u1) / 2 < b[1][1]
                and b[2][0] < (z0 + z1) / 2 < b[2][1]
            ]
            self.assertEqual(before, [])

    def test_pairs_in_the_pavilions_to_the_east_and_the_west(self):
        """An arched pair on top, two pairs below, an arched pair in the recess at the ground."""
        rows = [(140.84, 142.81), (144.51, 146.03), (148.19, 149.72), (151.56, 153.44)]
        for face in ("east", "west"):
            for end, at in (("_s", 5.59), ("_n", 36.965)):
                self.check(face + end, (at - 0.593, at + 0.593), 0.435, rows)

    def test_the_middle_of_the_east_front(self):
        self.check("east", (21.28,), 2.22, [(144.96, 146.06), (147.46, 150.75)])
        self.check("east", (21.28,), 0.42, [(152.0, 152.82)])
        self.check("east", (14.18, 28.38), 0.7, [(144.88, 146.24), (148.16, 149.51)])
        high = sorted(round(c, 1) for c, h, a, _ in panes("east") if a > 151 and h < 0.35)
        self.assertEqual(high, [11.5, 14.2, 16.9, 25.7, 28.4, 31.1])

    def test_the_mirror_of_the_east_front(self):
        """Its two halves are twins about s 21.28."""
        found = [(round(c - 21.28, 1), round(a, 1)) for c, _, a, _ in panes("east") if a > 144]
        self.assertEqual(sorted(found), sorted((round(-c, 1) + 0.0, a) for c, a in found))


class Doors(unittest.TestCase):
    def test_doors_stand_on_the_ground_before_them(self):
        """The arcade's floor lies at 140.16, the south lawn's walk and the porches at 140.13."""
        for side, places in (
            ("east", [(11.0, 12.0), (18.9, 23.7), (30.6, 31.6)]),
            ("west", [(28.95, 30.95)]),
        ):
            for a0, a1 in places:
                lights = [p for p in panes(side) if a0 < p[0] < a1 and p[2] < 141]
                with self.subTest((side, a0)):
                    self.assertTrue(lights)
                    self.assertTrue(all(140.4 < p[2] < 140.55 for p in lights))
        n = PLANS["walls"]
        sills = [n["south_ground"]["door_z"], n["porch_doors"]["z"], n["arcade_doors"]["z"]]
        for z0, _ in sills:
            self.assertAlmostEqual(z0, 140.15, delta=0.021)

    def test_the_south_doors_are_solid(self):
        """Dark red leaves without glass, each under a small lamp."""
        doors = [(7.95, 9.6), (19.75, 21.4)]
        glass = [bounds([f])[1] for f in faces_of(SHELL, "glass") if bounds([f])[2][0] < 142]
        red = [bounds([f]) for f in faces_of(SHELL, "maroon") if bounds([f])[0][0] < 1.3]
        lamps = [bounds(p) for p in islands(faces_of(ALL["walls", "_south_door_lamps"][0], "iron"))]
        for u0, u1 in doors:
            with self.subTest(u0):
                self.assertFalse([g for g in glass if u0 < sum(g) / 2 < u1 and g[1] - g[0] < 0.8])
                within = [b for b in red if u0 - 0.01 < b[1][0] and b[1][1] < u1 + 0.01]
                self.assertAlmostEqual(min(b[2][0] for b in within), 140.15, delta=0.02)
                self.assertTrue([b for b in lamps if u0 < sum(b[1]) / 2 < u1 and b[2][0] > 142.6])

    def test_one_walks_from_the_road_through_a_porch(self):
        """The arch is open from the slab to 2.8 m over it, and no step stands in the way."""
        for name in ("north", "south"):
            porch = next(p for p in PLANS["porches"]["porches"] if p["name"] == name)
            slab = faces_of(ALL["porches", f"_{name}_slab"][0])
            tops = [height(slab, porch["arch"], u) for u in (28.7, 30, 31, 32, 34, 36, 38, 38.6)]
            for a, b in zip(tops, tops[1:], strict=False):
                self.assertLess(abs(a - b), 0.2)
            for face in faces_of(ALL["porches", "_" + name][0]):
                (s0, s1), (u0, u1), (z0, _) = bounds([face])
                if s0 < porch["arch"] < s1 and u0 < 30.45 < u1:
                    self.assertGreater(z0, 142.9)

    def test_the_slabs_fall_as_the_scan_does(self):
        for name, s, rows in (
            ("north", 29.5, ((31, 140.10), (35, 139.86), (38.5, 139.64))),
            ("south", 12.5, ((31, 140.09), (35, 139.73), (38.5, 139.43))),
        ):
            for u, z in rows:
                at = height(faces_of(ALL["porches", f"_{name}_slab"][0]), s, u)
                self.assertAlmostEqual(at, z, delta=0.04)


class Porches(unittest.TestCase):
    def test_the_roof_runs_past_a_flush_side_wall(self):
        """Where a porch is open its tiles oversail the wall as a board, with nothing under it."""
        for name, wall, over in (("_north", 27.45, 27.3), ("_south", 15.11, 15.26)):
            faces = faces_of(ALL["porches", name][0])
            for u in (29.0, 30.0):
                under = [bounds([f])[2] for f in faces if height([f], over, u) is not None]
                with self.subTest((name, u)):
                    self.assertGreater(min(z[0] for z in under), 143.6)
                    self.assertLess(height(faces, over, u) - height(faces, wall, u), 0.02)

    def test_the_gutters_lie_where_the_photographs_show_them(self):
        """0.5 m before the arcade, 0.35 m before a porch; the tiles end over them."""
        for key, at, k in ((("arcade", "_roof"), -0.57, 0), (("porches", "_north"), 30.92, 1)):
            ends = [bounds([f])[1][k] for f in faces_of(ALL[key][0], "gutter")]
            self.assertAlmostEqual((min, max)[k](ends), at, delta=0.03)


class Arcade(unittest.TestCase):
    WALL = faces_of(ALL["arcade", "_wall"][0])

    def test_five_arches_on_one_beat(self):
        for k in range(-2, 3):
            s = 21.28 + 4.28 * k
            with self.subTest(k):
                under = []
                for (s0, s1), (u0, u1), (z0, z1) in (bounds([f]) for f in self.WALL):
                    if s0 < s + 0.01 < s1 and u0 < 0.05 < u1 and z1 > 140.3:
                        under.append(z0)
                self.assertAlmostEqual(min(under), 143.17, delta=0.02)

    def test_the_letters_read_from_the_left(self):
        found = sorted(bounds(p) for p in islands(faces_of(ALL["arcade", "_letters"][0])))
        self.assertAlmostEqual(found[0][0][0], 16.45, delta=0.05)
        self.assertAlmostEqual(found[-1][0][1], 26.53, delta=0.05)
        self.assertEqual(len(found), len("SCHOOLOFNURSING") + len("THEGRADUATESCHOOL"))

    def test_the_lean_to_of_the_photographs(self):
        for u in (0.0, 1.0):
            at = height(faces_of(ALL["arcade", "_roof"][0]), 21.28, u)
            self.assertAlmostEqual(at, 143.57 + 0.53 * (u + 0.7), delta=0.1)


class Roof(unittest.TestCase):
    def test_the_slopes_of_the_scan(self):
        """Every slope rises 0.7045 from the eave at 154.47 to the crest at 158.72."""
        tiles = faces_of(ALL["roof", "_tiles"][0])
        for s, u, z in (
            (5.6, 0.0, 155.96),
            (21.3, 2.0, 156.36),
            (21.3, 28.0, 156.39),
            (3.0, 5.0, 157.27),
            (2.0, 15.0, 156.47),
            (41.0, 15.0, 156.15),
        ):
            with self.subTest((s, u)):
                self.assertAlmostEqual(height(tiles, s, u), z, delta=0.06)

    def test_the_well_and_what_stands_in_it(self):
        self.assertAlmostEqual(
            height(faces_of(ALL["roof", "_well"][0]), 21, 10), 155.47, delta=0.02
        )
        seen = everything("_caps")
        for s, u, z in ((11, 15, 158.12), (31, 15, 158.12), (21, 14, 155.77), (8, 10, 157.5)):
            self.assertAlmostEqual(height(seen, s, u), z, delta=0.03)

    def test_twelve_antennas_stand_over_the_ridge(self):
        found = [bounds(p) for p in islands(faces_of(ALL["rooftop", "_antennas"][0], "white"))]
        self.assertEqual(len(found), 12)
        for box in found:
            self.assertGreater(box[2][0], 158.8)
            self.assertLess(box[2][1], 160.8)

    def test_the_pipes_stand_behind_the_corners_and_end_on_the_roofs_below(self):
        low = {"east": ("arcade", "_roof"), "west": ("porches", "_north")}
        found = [bounds(p) for p in islands(faces_of(ALL["roof", "_downpipes"][0]))]
        for side, s, u in (("east", 10.345, 0.14), ("east", 32.215, 0.14), ("west", 32.215, 29.87)):
            pipe = [b for b in found if b[2][1] > 154.3 and b[0][0] < s < b[0][1]]
            pipe = [b for b in pipe if (b[1][0] > 20) == (side == "west")]
            with self.subTest((side, s)):
                self.assertEqual(len(pipe), 1)
                self.assertLess(pipe[0][0][1] - pipe[0][0][0], 0.12)
                out = 0.25 if side == "west" else -0.2  # where its foot turns out to
                roof = height(faces_of(ALL[low[side]][0], "tile"), s, u + out)
                self.assertAlmostEqual(pipe[0][2][0], roof, delta=0.12)

    def test_brackets_reach_the_soffit_and_the_wall(self):
        for label in ("_brackets", "_brackets_UNVERIFIED"):
            for piece in islands(faces_of(ALL["roof", label][0])):
                self.assertAlmostEqual(bounds(piece)[2][1], 154.12, delta=0.05)


class Old(unittest.TestCase):
    RULES = json.loads((FOLDER / "footprint.json").read_text())["supersede"]

    def test_the_rules_are_sound(self):
        self.assertEqual(len(supersede.check_volumes(self.RULES["volumes"])), 4)

    def test_the_ring_takes_nothing_but_the_old_arcade_floor(self):
        keep = re.compile(self.RULES["volumes"][1]["keep"][0])
        self.assertIsNone(keep.search("CM_Partridge_E_arcade_floor_and_walk_UNVERIFIED"))
        for name in ("Terrain_LiDAR_DTM_1m_pf", "SW_Partridge_Hall_arcade_wall", "SA_ground_lower"):
            self.assertIsNotNone(keep.search(name))

    def test_the_old_walks_go_only_under_the_slabs(self):
        at = frame(PLANS["porches"])
        for rule, name in zip(self.RULES["volumes"][2:], ("north", "south"), strict=True):
            slab = PLANS["porches"]["slabs"][name]
            (s0, s1), u0, u1 = slab["s"], slab["top"][0][0], slab["top"][-1][0]
            for p in rule["ring"]:
                corners = [at(*q, 0)[:2] for q in ((s0, u0), (s1, u0), (s1, u1), (s0, u1))]
                self.assertTrue(geom.inside(corners, *p))
            keep = re.compile(rule["keep"][0])
            self.assertIsNone(keep.search("SB_footway_313026396_UNVERIFIED"))
            self.assertIsNotNone(keep.search("SW_ground_quads_concrete_-1_1"))

    def test_the_ring_is_the_arcade(self):
        ring, at = self.RULES["volumes"][1]["ring"], frame(PLANS["walls"])
        for s, u, inside in ((10.4, 0, True), (32.2, 1.3, True), (21, -0.3, False), (9, 0, False)):
            self.assertEqual(geom.inside(ring, *at(s, u, 0)[:2]), inside)


if __name__ == "__main__":
    unittest.main()
