"""The main gates and the sign walls at Valley Road: what the photographs and the 2023 laser scan
say, checked on the finished faces, and that every part is a closed solid."""

import json
import math
import sys
import unittest
from pathlib import Path

SCRIPTED = Path(__file__).resolve().parents[2] / "blender" / "scripted"
sys.path[:0] = [str(Path(__file__).parent), str(SCRIPTED)]

from facade import unseen  # noqa: E402
from facade.lines import frame  # noqa: E402
from maingates import copings, materials, message, pavilions, signs, steps  # noqa: E402
from solids import (  # noqa: E402
    bounds,
    faces_of,
    height,
    islands,
    loose,
    middle,
    shared_planes,
    volume,
)

FOLDER = SCRIPTED / "maingates"
MODULES = {"pavilions": pavilions, "steps": steps, "signs": signs, "message": message}
PLANS = {n: json.loads((FOLDER / f"{n}.json").read_text())["buildings"][0] for n in MODULES}
ALL = {label: made for n, m in MODULES.items() for label, made, _ in m.parts(PLANS[n])}
WALLS = {w["name"]: w for w in PLANS["signs"]["walls"]}
FLOORS = {"west": 118.70, "east": 118.715}
MIDDLES = {"west": (1.66, 1.66), "east": (21.94, 1.455)}


def only(label, key):
    return [f for k, faces in ALL[label] if k == key for f in faces]


class Solids(unittest.TestCase):
    def test_every_part_closes_and_looks_out(self):
        for label, made in ALL.items():
            with self.subTest(label):
                self.assertEqual(loose(faces_of(made))[:3], [])
                self.assertGreater(volume(faces_of(made)), 0)

    def test_every_single_solid_looks_out(self):
        for label, made in ALL.items():
            faces = faces_of(made)
            if len(faces) > 1500:  # tiles come from tested pieces
                continue
            for piece in islands(faces):
                with self.subTest((label, bounds(piece))):
                    self.assertGreater(volume(piece, middle(piece)), 0)

    def test_the_gates_stay_light(self):
        """Before flat neighbours are joined, which takes a good fifth away."""
        self.assertLess(sum(len(f) - 2 for m in ALL.values() for f in faces_of(m)), 58000)

    def test_materials_are_all_in_use(self):
        used = {k.split()[-1] for made in ALL.values() for k, faces in made if faces}
        self.assertEqual(used, set(materials.MATERIALS))

    def test_names_fit_and_say_what_is_inferred(self):
        for label in ALL:
            self.assertLessEqual(len("SW_Main_Gates_" + label), 63)
        inferred = {label for label in ALL if label.endswith("_UNVERIFIED")}
        self.assertEqual(
            inferred,
            {
                "east_pavilion_lantern_lamp_UNVERIFIED",
                "east_sign_letters_UNVERIFIED",
                "east_sign_floodlight_2_UNVERIFIED",
                "valley_corner_coping_ends_UNVERIFIED",
                "valley_island_wall_UNVERIFIED",
                "valley_island_coping_UNVERIFIED",
                "message_sign_UNVERIFIED",
                "message_sign_screen_UNVERIFIED",
            },
        )

    def test_each_unseen_zone_becomes_an_object_that_says_so(self):
        for name, module in MODULES.items():
            parts, zones = module.parts(PLANS[name]), PLANS[name].get("unseen", [])
            apart = unseen.apart(parts, zones)
            with self.subTest(name):
                labels = {label for label, _, _ in apart}
                self.assertLessEqual({f"_{z['name']}_UNVERIFIED" for z in zones}, labels)
                self.assertEqual(len(labels), len(apart))
                for label in labels:
                    self.assertLessEqual(len(f"SW_Main_Gates_{label}_1_4"), 63)
                before, after = (
                    sorted(str(f) for _, pieces, rods in p for f in [*faces_of(pieces), *rods])
                    for p in (parts, apart)
                )
                self.assertEqual(before, after)

    def test_no_two_materials_share_a_plane(self):
        for name in ("west_pavilion", "west_sign", "east_sign", "message_sign"):
            kinds, everything = {}, []
            for label, made in ALL.items():
                if not label.startswith(name) or "roof" in label or "coping" in label:
                    continue  # tiles come from tested pieces
                for key, faces in made:
                    everything += faces
                    if not key.startswith("round"):
                        kinds.setdefault(key, []).extend(faces)
            alone = sum(len(shared_planes(faces, everything)) for faces in kinds.values())
            whole = [f for faces in kinds.values() for f in faces]
            self.assertLessEqual(len(shared_planes(whole, everything)), alone, name)


class Pavilions(unittest.TestCase):
    def test_square_and_gutter(self):
        for side, (s, u) in MIDDLES.items():
            (s0, s1), (u0, u1), _ = bounds(only(f"{side}_pavilion_walls", "wall"))
            self.assertAlmostEqual(s1 - s0, 3.318, 2)
            self.assertAlmostEqual((u0 + u1) / 2, u, 2)
            (s0, s1), _, (_, top) = bounds(only(f"{side}_pavilion_eaves", "gutter"))
            self.assertAlmostEqual(s1 - s0, 4.498, 2)
            self.assertAlmostEqual((s0 + s1) / 2, s, 2)
            self.assertAlmostEqual(top - FLOORS[side], 3.74, 3)

    def test_the_arch_is_a_half_circle_on_piers(self):
        for side, (s, u) in MIDDLES.items():
            points = [p for f in only(f"{side}_pavilion_walls", "round wall") for p in f]
            crown = max(p[2] for p in points)
            self.assertAlmostEqual(crown - FLOORS[side], 3.28, 2)
            front = [p for p in points if abs(p[1] - (u - 1.659)) < 1e-6]
            for x, _, z in front:
                r = math.hypot(x - s, z - FLOORS[side] - 2.238)
                self.assertAlmostEqual(r, 1.042, 3)

    def test_the_arches_are_open_on_all_four_sides(self):
        for side, (s, u) in MIDDLES.items():
            walls, z = faces_of(ALL[f"{side}_pavilion_walls"]), FLOORS[side]
            for x, y in ((s, u - 1.5), (s, u + 1.5), (s - 1.5, u), (s + 1.5, u)):
                self.assertGreater(height(walls, x, y), z + 3.6)
                under = [f for f in walls if all(abs(p[0] - x) + abs(p[1] - y) < 0.9 for p in f)]
                self.assertGreater(min(p[2] for f in under for p in f), z + 2.5)

    def test_the_stone_base(self):
        base = only("west_pavilion_walls", "base")
        self.assertAlmostEqual(bounds(base)[2][1] - 118.70, 0.7235, 3)
        self.assertAlmostEqual(bounds(base)[0][0], 1.66 - 1.659 - 0.061, 3)
        self.assertLess(bounds(base)[2][0], 118.3)

    def test_the_roof_on_the_scan(self):
        for side, (s, u) in MIDDLES.items():
            roof = faces_of(ALL[f"{side}_pavilion_roof"])
            self.assertAlmostEqual(bounds(roof)[2][1] - FLOORS[side], 4.958, delta=0.04)
            for out in (0.6, 1.2, 1.8):  # planes of the scan: tip 123.56, slope 0.475
                rows = [height(roof, s + a / 20, u - out) for a in range(-6, 7)]
                mean, plane = sum(rows) / len(rows), 123.56 - 118.70 + FLOORS[side] - 0.475 * out
                self.assertAlmostEqual(mean, plane, delta=0.06)

    def test_fourteen_rows_of_tiles_at_the_eave(self):
        edge = [p for f in only("west_pavilion_roof", "round tile") for p in f if p[1] < -0.505]
        tops = {round(p[0], 2) for p in edge if 122.50 < p[2] < 122.56}
        self.assertGreaterEqual(len(tops), 13)

    def test_the_pipes_stand_on_the_sides_that_look_at_each_other(self):
        west = bounds(only("west_pavilion_eaves", "round pipe"))
        east = bounds(only("east_pavilion_eaves", "round pipe"))
        self.assertGreater(west[0][0], 1.66 + 1.659)
        self.assertLess(east[0][1], 21.94 - 1.659 + 0.05)
        for (_, _), (u0, u1), (z0, _) in (west, east):
            self.assertAlmostEqual((u0 + u1) / 2, 2.86, delta=0.06)
            self.assertLess(z0, 118.95)

    def test_the_lantern_hangs_under_the_ceiling(self):
        (s0, s1), _, (z0, z1) = bounds(faces_of(ALL["west_pavilion_lantern_lamp"]))
        self.assertAlmostEqual((s0 + s1) / 2, 1.637, 2)
        self.assertAlmostEqual(z0, 121.625, 2)
        self.assertAlmostEqual(z1, 122.07, 2)
        self.assertEqual(materials.MATERIALS["lamp"][:2], ("glass", "lamp_frosted"))


class Steps(unittest.TestCase):
    TREADS = faces_of(ALL["west_pavilion_steps"])

    def test_four_risers_to_the_south(self):
        for u, z in ((-1.05, 118.64), (-1.3, 118.485), (-1.66, 118.33), (-2.0, 118.175)):
            self.assertAlmostEqual(height(self.TREADS, 2.0, u), z, 3)

    def test_the_pavement_starts_behind_a_narrow_band(self):
        self.assertIsNone(height(self.TREADS, 2.0, -0.95))

    def test_the_corner_turns(self):
        self.assertAlmostEqual(height(self.TREADS, 4.3, 1.5), 118.64, 3)
        self.assertAlmostEqual(height(self.TREADS, 4.6, 0.0), 118.485, 3)
        self.assertIsNone(height(self.TREADS, 3.9, 1.5))
        self.assertIsNone(height(self.TREADS, 4.0, -2.0))


class SignWalls(unittest.TestCase):
    def test_three_facets_at_the_gates_two_and_three_at_valley_road(self):
        count = {name: len(w["front"]) - 1 for name, w in WALLS.items()}
        self.assertEqual(
            count, {"west_sign": 3, "east_sign": 3, "valley_corner": 2, "valley_island": 3}
        )

    def test_valley_road_corners_in_the_world(self):
        at = frame(PLANS["signs"])
        for name, k, (x, y) in (
            ("valley_corner", 0, (-82.03, -304.78)),
            ("valley_corner", 2, (-68.94, -300.72)),
            ("valley_island", 0, (-58.21, -293.93)),
            ("valley_island", 3, (-52.22, -283.39)),
        ):
            found = at(*WALLS[name]["front"][k], 0.0)
            self.assertLess(math.hypot(found[0] - x, found[1] - y), 0.02)

    def test_the_coping_falls_to_the_front(self):
        for name, w in WALLS.items():
            tiles = next(faces_of(m) for label, m in ALL.items() if label.startswith(name + "_cop"))
            line = signs.facet(w, 1)
            long = math.dist(w["front"][1], w["front"][2])
            rows = [
                [height(tiles, *line.at(long * k / 40, d)) for k in range(12, 29)]
                for d in (0.05, 0.5)
            ]
            front, back = (sum(r) / len(r) for r in rows)
            self.assertAlmostEqual((back - front) / 0.45, 0.335, delta=0.09, msg=name)

    def test_the_letters_stand_on_the_middle_facet(self):
        line = signs.facet(WALLS["west_sign"], 1)
        points = [p for f in faces_of(ALL["west_sign_letters"]) for p in f]
        out = [line.reach(p[:2])[1] for p in points]
        self.assertAlmostEqual(max(abs(d) for d in out), 0.028, 3)
        self.assertAlmostEqual(max(p[2] for p in points), 119.358, delta=0.008)
        self.assertAlmostEqual(min(p[2] for p in points), 118.77, delta=0.008)

    def test_the_words(self):
        for name in ("west_sign", "east_sign"):
            rows = WALLS[name]["letters"]["rows"]
            words = ["".join(row[0] for row in r["at"]) for r in rows]
            self.assertEqual(words, ["MONTCLAIRSTATE", "UNIVERSITY"])
            for r in rows:
                spans = [(a, b) for _, a, b in r["at"]]
                self.assertEqual(spans, sorted(spans))

    def test_the_floodlights_look_at_the_wall(self):
        for name in ("west_sign", "east_sign"):
            w = WALLS[name]
            line, long = signs.facet(w, 1), math.dist(w["front"][1], w["front"][2])
            for lamp in w["floodlights"]:
                t = math.radians(lamp["looks"])
                goal = line.at(long / 2)
                way = goal[0] - lamp["at"][0], goal[1] - lamp["at"][1]
                self.assertGreater(way[0] * math.cos(t) + way[1] * math.sin(t), 0)
        self.assertEqual(materials.MATERIALS["beam"][:2], ("glass", "lamp_uplight"))

    def test_a_skewed_end_leaves_the_front_where_it_is(self):
        front = [(0.0, 0.0), (2.0, 0.0)]
        (a, b), (c, d) = copings.backs(front, 0.5, (0.2, 0.1))
        self.assertAlmostEqual(a, 0.2)
        self.assertAlmostEqual(b, 0.5)
        self.assertAlmostEqual(c, -0.1)
        self.assertAlmostEqual(d, 0.5)


class Feet(unittest.TestCase):
    def test_everything_goes_into_the_ground(self):
        """0.4 m below the lowest ground beside it in the 2023 scan."""
        for start, ground in (
            ("west_pavilion_walls", 118.55),
            ("east_pavilion_walls", 118.62),
            ("west_pavilion_steps", 117.95),
            ("west_sign_wall", 118.41),
            ("east_sign_wall", 118.86),
            ("valley_corner_wall", 116.4),
            ("valley_island_wall_UNVERIFIED", 115.6),
            ("message_sign_UNVERIFIED", 117.0),
        ):
            with self.subTest(start):
                self.assertLessEqual(bounds(faces_of(ALL[start]))[2][0], ground - 0.39)


class MessageSign(unittest.TestCase):
    def test_block_on_the_scan(self):
        faces = faces_of(ALL["message_sign_UNVERIFIED"])
        self.assertAlmostEqual(bounds(faces)[2][1], 121.15, 2)
        self.assertLess(bounds(faces)[2][0], 116.6)

    def test_the_screen_is_dark_and_stands_in_the_opening(self):
        plan = PLANS["message"]
        s, o = plan["screen"], plan["opening"]
        self.assertGreater(s["a"][0], o["a"][0])
        self.assertLess(s["a"][1], o["a"][1])
        self.assertLess(s["d"][1], o["deep"])
        self.assertLess(int(materials.MATERIALS["screen"][2][1:3], 16), 32)


if __name__ == "__main__":
    unittest.main()
