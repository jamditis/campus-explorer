"""The station's parking deck, checked on the finished faces: that its bodies close and look out,
that no two faces flicker, that openings, levels, windows, roofs and doors lie where the photographs
and the laser scan have them, and that the volumes take the whole old deck and nothing beside it."""

import json
import math
import re
import sys
import unittest
from pathlib import Path

sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parents[2] / "blender/scripted")]

from facade import panelled, panes, patchwork, unseen  # noqa: E402
from facade.lines import Line  # noqa: E402
from solids import bounds, faces_of, islands, loose, middle, shared_planes, volume  # noqa: E402
from stationdeck import entrance, fronts, materials, roof, structure, towers  # noqa: E402

HERE = Path(fronts.__file__).parent
MODULES = {
    "fronts": fronts,
    "levels": structure,
    "roof": roof,
    "entrance": entrance,
    "clock_tower": towers,
    "clock_tower_roof_door": towers,
    "stair_tower": towers,
    "stair_tower_roof_door": towers,
}
PLANS = {
    b["name"]: b
    for n in ("fronts", "structure", "roof", "entrance", "towers")
    for b in json.loads((HERE / f"{n}.json").read_text())["buildings"]
}
PARTS = {name: module.parts(PLANS[name]) for name, module in MODULES.items()}
APART = {name: unseen.apart(p, PLANS[name].get("unseen", [])) for name, p in PARTS.items()}
EVERY = [(name + label, pieces, rods) for name, p in PARTS.items() for label, pieces, rods in p]
FOOTPRINT = json.loads((HERE / "footprint.json").read_text())
INFERRED = {
    "clock_tower_floors_UNVERIFIED",
    "clock_tower_inner_ways_UNVERIFIED",
    "clock_tower_west_scores_UNVERIFIED",
    "entrance_cameras_UNVERIFIED",
    "entrance_gates_UNVERIFIED",
    "entrance_machines_UNVERIFIED",
    "fronts_repeated_trim_UNVERIFIED",
    "levels_columns_UNVERIFIED",
    "levels_ramp_wall_west_UNVERIFIED",
    "levels_slabs_UNVERIFIED",
    "levels_tees_UNVERIFIED",
    "roof_tower_vents_UNVERIFIED",
    "stair_tower_east_pipe_UNVERIFIED",
    "stair_tower_floors_UNVERIFIED",
    "stair_tower_inner_way_UNVERIFIED",
    "stair_tower_roof_door_pane_UNVERIFIED",
}
D = PLANS["levels"]


def part(name, label, *keys):
    """The faces of one part."""
    return faces_of(next(pieces for at, pieces, _ in PARTS[name] if at == label), *keys)


def open_at(name, label, line, a, z):
    """Whether no face of the front's outer skin stands at a place and a height."""
    for ring in part(name, label):
        flat = [line.reach(p[:2]) for p in ring]
        ds = {round(d, 3) for _, d in flat}
        face = [(q[0], p[2]) for q, p in zip(flat, ring, strict=True)]
        if len(ds) == 1 and ds.pop() < 0.03 and patchwork.area(face) > 0:
            if patchwork._inside((a, z), face):
                return False
    return True


def top_at(faces, s, u):
    """The heights of the faces that look up over a place."""
    out = []
    for ring in faces:
        plan = [p[:2] for p in ring]
        if patchwork.area(plan) > 1e-6 and patchwork._inside((s, u), plan):
            n = [0.0, 0.0, 0.0]  # by all its points: the first three may lie in one line
            for p, q in zip(ring, [*ring[1:], ring[0]], strict=True):
                for k in range(3):
                    i, j = (k + 1) % 3, (k + 2) % 3
                    n[k] += (p[i] - q[i]) * (p[j] + q[j])
            m = [sum(p[k] for p in ring) / len(ring) for k in range(3)]
            out.append(m[2] - (n[0] * (s - m[0]) + n[1] * (u - m[1])) / n[2])
    return sorted(out)


def su(x, y):
    """A place of the model in the deck's own frame."""
    (x0, y0), (dx, dy) = PLANS["fronts"]["frame"]["origin"], PLANS["fronts"]["frame"]["toward"]
    n = math.hypot(dx, dy)
    x, y = x - x0, y - y0
    return (x * dx + y * dy) / n, (-x * dy + y * dx) / n


class Shape(unittest.TestCase):
    def test_every_part_closes_and_its_faces_look_out(self):
        for label, pieces, _ in EVERY:
            faces = faces_of(pieces)
            with self.subTest(part=label):
                self.assertEqual(loose(faces), [])
                for rings in islands(faces):
                    self.assertGreater(volume(rings, middle(rings)), 0)

    def test_no_two_faces_in_view_flicker(self):
        faces = [ring for _, pieces, _ in EVERY for ring in faces_of(pieces)]
        found = shared_planes(faces, faces)
        # where two walls meet in a mitre, a point on the slant line itself counts as in both
        corners = [(69.12, 0.0), (0.0, 88.42), (5.43, 99.05)]
        corners += [(s, u) for s in (0.0, 6.27) for u in (0.0, 3.5)]
        corners += [(s, u) for s in (60.69, 69.12) for u in (91.66, 105.42)]
        beside = [
            p for p in found
            if not any(
                abs(abs(p[0] - s) - abs(p[1] - u)) < 0.11 and math.dist(p[:2], (s, u)) < 0.7
                for s, u in corners
            )
        ]  # fmt: skip
        self.assertEqual(beside, [])

    def test_names_say_what_is_inferred_and_fit(self):
        named = [(name + label, *rest) for name, p in APART.items() for label, *rest in p]
        self.assertEqual({n for n, _, _ in named if n.endswith("_UNVERIFIED")}, INFERRED)
        for label, pieces, rods in named:
            self.assertLessEqual(len(f"SW_Station_Deck_{label}_-3_-3"), 63)
            keys = {k.split()[-1] for k, _ in pieces} | {r[0] for r in rods}
            self.assertLessEqual(keys, {*materials.MATERIALS, "painted"})

    def test_each_unseen_zone_becomes_an_object_that_says_so(self):
        for name, parts in PARTS.items():
            apart, zones = APART[name], PLANS[name].get("unseen", [])
            with self.subTest(name):
                labels = {label for label, _, _ in apart}
                self.assertLessEqual({f"_{z['name']}_UNVERIFIED" for z in zones}, labels)
                before, after = (
                    sorted(str(f) for _, pieces, rods in p for f in [*faces_of(pieces), *rods])
                    for p in (parts, apart)
                )
                self.assertEqual(before, after)

    def test_the_whole_keeps_to_its_triangles(self):
        rings = [ring for _, pieces, _ in EVERY for ring in faces_of(pieces)]
        rods = sum(len(rods) for _, _, rods in EVERY)
        self.assertLess(sum(len(r) - 2 for r in rings) + 20 * rods, 120_000)


class Fronts(unittest.TestCase):
    def test_openings_lie_where_the_photographs_have_them(self):
        south, east = Line((0.0, 0.0), 0), Line((69.12, 0.0), 90)
        for s in (10.4, 26.0, 43.0, 60.1):
            for z in (125.2, 122.0, 118.8, 115.6):
                self.assertTrue(open_at("fronts", "_south", south, s, z), (s, z))
        for s, z in ((17.3, 122.0), (34.4, 118.8), (43.0, 124.2), (43.0, 111.0)):
            self.assertFalse(open_at("fronts", "_south", south, s, z), (s, z))
        self.assertTrue(open_at("fronts", "_south", south, 10.4, 111.0))  # the way in for cars
        for u, z, is_open in (
            (89.7, 122.0, 1), (89.7, 118.8, 0), (81.5, 118.8, 0), (81.5, 115.6, 1),
            (81.5, 109.2, 1),
        ):  # fmt: skip
            self.assertEqual(open_at("fronts", "_east", east, u, z), bool(is_open), (u, z))

    def test_the_third_row_beside_the_tower_is_walled_up_and_cars_pass_below(self):
        north = Line((0.0, 99.05), 180)
        self.assertFalse(open_at("fronts", "_north", north, -56.0, 118.8))
        self.assertTrue(open_at("fronts", "_north", north, -56.0, 115.6))
        for s in (43.0, 56.0):
            self.assertTrue(open_at("fronts", "_north", north, -s, 107.2), s)

    def test_the_walls_stand_deep_enough_and_as_high_as_the_scan(self):
        faces = [r for _, p, _ in PARTS["fronts"] for r in faces_of(p)]
        (s0, s1), (u0, u1), (z0, z1) = bounds(faces)
        for got, want in ((s0, 0), (s1, 69.12), (u0, 0), (u1, 99.05), (z1, 127.72)):
            self.assertAlmostEqual(got, want, 2)
        self.assertLessEqual(z0, 106.95 - 0.4)  # the lowest ground beside them

    def test_joints_and_tiles_run_round_the_corner(self):
        # cch_rg6: the same level joints on both sides of the south-east corner, one tile group each
        def bottoms(label):
            corner = part("fronts", label, "joint")
            near = [r for r in corner if min(math.dist(p[:2], (69.12, 0.0)) for p in r) < 0.1]
            return {round(max(p[2] for p in r), 2) for r in near}

        both = bottoms("_south") & bottoms("_east")
        want = {127.57} | {z for h in (125.72, 122.515, 119.3, 116.12) for z in (h, h - 1.12)}
        for z in want:
            self.assertTrue(any(abs(z - got) < 0.02 for got in both), z)
        for label, k, at in (("_south", 0, 68.7), ("_east", 1, 0.46)):
            places = [bounds([r])[k] for r in part("fronts", label, "tile")]
            group = [sum(p) / 2 for p in places if abs(sum(p) / 2 - at) < 0.4]
            self.assertEqual(len(group), 20, label)
            self.assertAlmostEqual(sum(group) / 20, at, 2)

    def test_the_lowest_row_runs_along_the_whole_east_front(self):
        east = Line((69.12, 0.0), 90)
        for u in (5.0, 18.0, 30.0, 43.0, 56.0, 68.0, 81.0):
            self.assertTrue(open_at("fronts", "_east", east, u, 109.3), u)
            self.assertFalse(open_at("fronts", "_east", east, u, 108.4), u)

    def test_tiles_come_in_fours(self):
        for f in PLANS["fronts"]["fronts"]:
            n = len(part("fronts", f"_{f['name']}", "tile"))
            self.assertEqual(n % 4, 0, f["name"])


class Inside(unittest.TestCase):
    def test_the_roof_lies_as_the_scan_has_it(self):
        deck = part("roof", "_deck", "painted", "slab")
        scan = [
            (3.0, 45.0, 126.55), (17.0, 87.0, 126.33), (34.5, 5.0, 126.60), (60.0, 40.0, 126.45),
            (26.0, 18.5, 126.85), (43.0, 80.5, 126.85),
        ]  # fmt: skip
        for s, u, z in scan:
            self.assertLess(abs(top_at(deck, s, u)[-1] - z), 0.09, (s, u))
        ramps = [
            (26, 80, 125.97), (26, 70, 125.48), (26, 60, 125.02), (26, 50, 124.75),
            (26, 40, 124.47), (26, 30, 123.99), (43, 25, 125.67), (43, 35, 125.19),
            (43, 50, 124.72), (43, 65, 124.24), (43, 75, 123.74),
        ]  # fmt: skip
        for s, u, z in ramps:
            self.assertLess(abs(top_at(deck, s, u)[-1] - z), 0.13, (s, u))

    def test_one_can_drive_from_the_south_way_in_to_the_roof(self):
        d = D
        for n in range(1, len(d["levels"])):
            low, high = d["ends"]["south"], d["ends"]["north"]
            self.assertAlmostEqual(structure.ramp(d, n, "west", low), d["levels"][n - 1], 6)
            self.assertAlmostEqual(structure.ramp(d, n, "east", high), d["levels"][n - 1], 6)
            west, east = (structure.ramp(d, n, side, 49.7) for side in ("west", "east"))
            self.assertAlmostEqual(west, east, 6)  # there the two cross
        self.assertLess(abs(PLANS["fronts"]["fronts"][0]["ways"]["sill"] - d["levels"][1]), 0.06)

    def test_no_ramp_is_steeper_than_a_car_can_take(self):
        for (u0, p), (u1, q) in zip(D["ramp"], D["ramp"][1:], strict=False):
            self.assertLess((q - p) * 3.4 / (u1 - u0), 0.09)

    def test_the_lowest_storey_has_no_hole_to_the_ground(self):
        floor = [r for r in part("levels", "_slabs_UNVERIFIED", "slab")]
        for s, u in ((1.0, 5.0), (60.0, 1.0), (60.0, 90.0), (30.0, 98.0), (8.0, 1.0)):
            self.assertAlmostEqual(top_at(floor, s, u)[0], 107.1, 3)


class Towers(unittest.TestCase):
    def test_roofs_lie_where_the_scan_has_them(self):
        for name, place, ridge in (
            ("clock_tower", (59.67, 69.88, 90.76, 106.25), 138.41),
            ("stair_tower", (-0.77, 7.2, -0.8, 4.32), 131.84),
        ):
            s, u, z = bounds(part(name, "_roof"))
            for got, want in zip((*s, *u), place, strict=True):
                self.assertLess(abs(got - want), 0.09, name)  # the caps reach out at the corners
            self.assertLess(abs(z[1] - ridge), 0.12, name)

    def test_the_clock_hangs_on_the_north_wall_and_nowhere_else(self):
        clocks = json.loads((HERE.parent / "clocks/footprint.json").read_text())["buildings"]
        here = [c for c in clocks if -60 < c["centre"][0] < -40 and c["centre"][1] > 1040]
        self.assertEqual([c["name"] for c in here], ["njt_north"])
        c = here[0]
        s, u = su(*c["centre"][:2])
        self.assertLess(abs(u - 105.42), 0.01)
        self.assertLess(abs(s - 64.93), 0.05)
        self.assertAlmostEqual(c["facing"], 9.05, 2)
        # it touches neither the belt nor a window
        north = PLANS["clock_tower"]["walls"][0]
        a0, a1 = north["belt_gap"]
        self.assertTrue(a0 < s - c["radius"] and s + c["radius"] < a1)
        head = max(w["z"][1] for w in north["windows"] if w["at"][0] == 64.17 and len(w["z"]) > 1)
        self.assertLess(head, c["centre"][2] - c["radius"])

    def test_the_stair_tower_has_an_arched_window_over_its_door(self):
        # cch_rg6 shows its crown at 130.0 and the head of the door frame at 128.93
        (_, _), (u0, u1), (_, z1) = bounds(part("stair_tower", "_east_windows", "frame"))
        for got, want in ((u0, 0.55), (u1, 2.15), (z1, 130.01)):
            self.assertAlmostEqual(got, want, 2)
        flat = [sum(p[2] for p in r) / len(r) for r in part("stair_tower", "_east", "wall")
                if all(abs(p[0] - 6.27) < 1e-6 for p in r)
                and any(abs(p[1] - 1.35) < 0.01 for p in r)]  # fmt: skip
        self.assertTrue(any(z > 129.8 for z in flat))  # the wall stands over the arch too

    def test_doors_stand_in_their_frames(self):
        for name, plan in PLANS.items():
            if "doors" not in plan:
                continue
            doors = plan["doors"]
            for lf in doors["leaves"]:
                self.assertTrue(lf["name"].startswith("DOOR_Station_Deck_"))
                p, q = su(*lf["at"]), su(*lf["to"])
                bay = next(
                    b for b in plan["bays"]
                    if all(
                        b["at"][0] - 0.01 < v[b["heading"] % 180 == 90] < b["at"][1] + 0.01
                        for v in (p, q)
                    )
                )  # fmt: skip
                k = bay["heading"] % 180 == 90
                for v in (p, q):
                    self.assertLess(abs(v[not k] - bay["face"]), 0.01, lf["name"])
                self.assertAlmostEqual(doors["z0"], bay["z"][0], 3)
                # building.py ends a leaf 0.1 under z1: against the frame's head, 0.04 high
                gap = bay["z"][1] - 0.04 - (doors["z1"] - 0.1)
                self.assertTrue(0 < gap < 0.01, name)
                self.assertGreater(math.dist(p, q), 0.8)
                heading = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])) % 360
                self.assertLess(abs((heading - bay["heading"] + 180) % 360 - 180), 1, name)


class Kit(unittest.TestCase):
    LINE = Line((0.0, 0.0), 0)

    def closed(self, pieces, thick=0.3):
        faces = [r for f in patchwork.skin(self.LINE, pieces, thick, "wall").values() for r in f]
        self.assertEqual(loose(faces), [])
        return volume(faces)

    def test_a_panelled_wall_holds_its_volume(self):
        gap = panelled.flat((2, 4), 1, 2)
        made = panelled.layout((0, 10), (0, 5), [gap], [(3.0, 0, 10)], [(6.0, 0, 5)])
        grooves = 0.03 * 0.02 * (10 + 5 - 0.03)
        self.assertAlmostEqual(self.closed(made), 0.3 * (50 - 2) - grooves, 4)

    def test_a_curved_head_can_run_through_joints_and_bands(self):
        arch = panelled.under((2, 4), 1, (3, 1.5), 1.5, 40)
        made = panelled.layout(
            (0, 6), (0, 5), [arch], [(2.7, 0, 6)], (), [(0, 6, 2.75, 2.85, -0.05)]
        )
        half = 2 * (1.5 * math.cos(math.asin(1 / 1.5)) / 2 + 1.5**2 * math.asin(1 / 1.5) / 2)
        self.assertLess(abs(self.closed(made) - 0.3 * (30 - 1 - half)), 0.03)

    def test_an_arch_line_is_a_true_arc(self):
        ring = panelled.arch_line((0, 10), 2, 0.9, 0.04)
        r = (25 + 0.81) / 1.8
        for a, z in ring:
            self.assertAlmostEqual(abs(math.hypot(a - 5, z - (2.9 - r)) - r), 0.02, 6)

    def test_an_arch_line_can_run_down_to_its_opening(self):
        ring = panelled.arch_line((0, 10), 2, 0.9, 0.04, foot=1.8)
        self.assertGreater(patchwork.area(ring), 10 * 0.04)
        self.assertEqual(min(z for _, z in ring), 1.8)
        self.assertEqual((min(a for a, _ in ring), max(a for a, _ in ring)), (0, 10))

    def test_the_line_between_two_windows_follows_their_circle(self):
        ring = panelled.arc_line((1, 3), (2, -5), 6, 0.03)
        self.assertGreater(patchwork.area(ring), 2 * 0.03)
        for a, z in ring:
            r = math.hypot(a - 2, z + 5)
            self.assertTrue(abs(r - 6) < 1e-9 or abs(r - 6.03) < 1e-9)

    def test_a_circle_may_touch_the_edge_of_its_row(self):
        gap = panelled.under((1, 3), 1, (2, 1.5), 1.5)  # its crown lies on the joint's lower edge
        made = panelled.layout((0, 4), (0, 5), [gap], [(3.03, 0, 4)])
        for piece in made:  # no ring touches itself
            for p, q in zip(piece.ring, [*piece.ring[1:], piece.ring[0]], strict=True):
                for r in piece.ring:
                    away = math.dist(p, r) + math.dist(r, q) - math.dist(p, q)
                    self.assertTrue(r in (p, q) or away > 1e-6, r)
        self.closed(made)

    def test_two_walls_meet_in_a_mitre(self):
        made = panelled.layout((0, 4), (0, 2), (), [(1.0, 0, 4)], [(0.2, 0, 2)])
        skin = patchwork.skin(self.LINE, made, 0.3, "inner")
        skin = panelled.mitred(self.LINE, skin, [(0, -1), (4, 1)])
        faces = [r for f in skin.values() for r in f]
        self.assertEqual(loose(faces), [])
        self.assertTrue(all(u - 1e-6 <= s <= 4 - u + 1e-6 for r in faces for s, u, _ in r))

    def test_an_inlay_may_not_cross_a_joint(self):
        tile = (patchwork.box(1, 2, 0.9, 1.2), 0.0, "tile")
        with self.assertRaises(ValueError):
            panelled.layout((0, 3), (0, 2), (), [(1.0, 0, 3)], (), (), [tile])

    def test_a_window_fills_its_opening(self):
        n = {"bar": 0.06, "d": [0.08, 0.15], "pane": [0.105, 0.125]}
        hole = panelled.under((0, 1.5), 0, (0.75, 1.5), 1.2)
        made = panes.window(self.LINE, hole, n, [0.75], [0.7, 1.4])
        for faces in made.values():
            self.assertEqual(loose(faces), [])
        (s0, s1), _, (z0, z1) = bounds(made["frame"])
        for got, want in ((s0, 0), (s1, 1.5), (z0, 0), (z1, 2.7)):
            self.assertAlmostEqual(got, want, 3)


class Ground(unittest.TestCase):
    def test_the_volumes_take_the_old_deck_and_the_ground_inside(self):
        old, top, lawn, far = FOOTPRINT["supersede"]["volumes"]
        gone = ["JQ Deck ramp E low-end shadow band North_concrete_shadowline.001",
                "KH_NJT_clock_tower_lidar_footprint KH_NJT_clock_tower_precast_panels",
                "JO3 door glass.001 Tower_Glass_Dark_Reflective"]  # fmt: skip
        stays = ["SW_ground_village_asphalt_-1_6_UNVERIFIED SW_asphalt_base", "JS3 asphalt x",
                 "NJT_CometV_trailer NJT_blue", "Tree_Sweetgum_LOD1 Bark_Sweetgum"]  # fmt: skip
        for v in (old, top):
            keep = [re.compile(k) for k in v["keep"]]
            self.assertFalse(any(k.search(n) for k in keep for n in gone))
            self.assertTrue(all(any(k.search(n) for k in keep) for n in stays))
        # the old deck reached from s -0.89 to 69.46, u -0.03 to 105.79; the platform's own stair
        # begins at s 69.8
        s, u = zip(*(su(*p) for p in old["ring"]), strict=True)
        self.assertTrue(min(s) < -0.95 and 69.48 < max(s) < 69.7 and max(u) > 105.9)
        for v in (lawn, far):
            for p in v["ring"]:
                s, u = su(*p)
                inside = 0.1 < s < 69.02 and 0.1 < u < 105.32
                self.assertTrue(inside, p)


if __name__ == "__main__":
    unittest.main()
