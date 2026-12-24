"""CarParc Diem, checked on the finished faces: that its bodies close and look out, that no two
faces flicker, that openings, levels, roofs and doors lie where the photographs and the laser scan
have them, and that the volumes take the whole old deck and nothing beside it."""

import json
import math
import sys
import unittest
from pathlib import Path

sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parents[2] / "blender/scripted")]

from carparcdiem import entrance, fronts, levels, materials, roof, structure, towers  # noqa: E402
from facade import balcony, clip, hiproof, litewall, patchwork, strata, unseen  # noqa: E402
from facade.lines import Line, frame  # noqa: E402
from solids import (  # noqa: E402  # noqa: E402
    bounds,
    faces_of,
    height,
    islands,
    loose,
    middle,
    openings,
    plane,
    shared_planes,
    volume,
)

HERE = Path(fronts.__file__).parent
MODULES = {
    "fronts": fronts,
    "tower_south": towers,
    "tower_north": towers,
    "entrance": entrance,
    "levels": levels,
    "roof": roof,
}
PLANS = {
    b["name"]: b
    for n in ("fronts", "towers", "entrance", "levels", "roof")
    for b in json.loads((HERE / f"{n}.json").read_text())["buildings"]
}
PARTS = {name: module.parts(PLANS[name]) for name, module in MODULES.items()}
EVERY = [(name + label, pieces, rods) for name, p in PARTS.items() for label, pieces, rods in p]
LEVELS = structure.read()["levels"]
FOOTPRINT = json.loads((HERE / "footprint.json").read_text())
INFERRED = {
    "entrance_bollards_UNVERIFIED",
    "entrance_yard_wall_UNVERIFIED",
    "levels_ceiling_stems_UNVERIFIED",
    "levels_columns_UNVERIFIED",
    "levels_lamps_UNVERIFIED",
    "levels_pipes_UNVERIFIED",
    "levels_retaining_wall_UNVERIFIED",
    "levels_slabs_UNVERIFIED",
    "levels_stair_UNVERIFIED",
    "roof_stair_guard_UNVERIFIED",
    "tower_north_lantern_inside_UNVERIFIED",
    "tower_north_lobby_UNVERIFIED",
    "tower_south_lantern_inside_UNVERIFIED",
    "tower_south_lobby_UNVERIFIED",
}


def part(name, label, *keys):
    """The faces of one part."""
    return faces_of(next(pieces for at, pieces, _ in PARTS[name] if at == label), *keys)


def depth(name, c, z):
    """How far behind its face the front called `name` begins at a place and a height; None where
    it is open."""
    n = fronts.side(PLANS["fronts"], name)
    line, a, best = n["on"].line, n["on"].sign * c, None
    for ring in part("fronts", f"_{name}"):
        flat = [line.reach(p[:2]) for p in ring]
        ds = {round(d, 4) for _, d in flat}
        ring = [(q[0], p[2]) for q, p in zip(flat, ring, strict=True)]
        if len(ds) == 1 and patchwork.area(ring) > 0 and patchwork._inside((a, z), ring):
            d = ds.pop()
            best = d if best is None else min(best, d)
    return best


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
        self.assertEqual(shared_planes(faces, faces), [])

    def test_each_unseen_zone_becomes_an_object_that_says_so(self):
        for name, module in MODULES.items():
            parts, zones = module.parts(PLANS[name]), PLANS[name].get("unseen", [])
            apart = unseen.apart(parts, zones)
            with self.subTest(name):
                labels = {label for label, _, _ in apart}
                self.assertLessEqual({f"_{z['name']}_UNVERIFIED" for z in zones}, labels)
                self.assertEqual(len(labels), len(apart))
                for label in labels:
                    self.assertLessEqual(len(f"SW_CarParc_Diem_{name}{label}_1_4"), 63)
                before, after = (
                    sorted(str(f) for _, pieces, rods in p for f in [*faces_of(pieces), *rods])
                    for p in (parts, apart)
                )
                self.assertEqual(before, after)

    def test_names_say_what_is_inferred_and_fit(self):
        self.assertEqual({n for n, _, _ in EVERY if n.endswith("_UNVERIFIED")}, INFERRED)
        for label, pieces, rods in EVERY:
            self.assertLessEqual(len("SW_CarParc_Diem_" + label), 63)
            keys = {k.split()[-1] for k, _ in pieces} | {r[0] for r in rods}
            self.assertLessEqual(keys, {*materials.MATERIALS, "painted"})

    def test_the_whole_keeps_to_its_triangles(self):
        rings = [ring for _, pieces, _ in EVERY for ring in faces_of(pieces)]
        rods = sum(len(rods) for _, _, rods in EVERY)
        self.assertLess(sum(len(r) - 2 for r in rings) + 20 * rods, 130_000)


class Fronts(unittest.TestCase):
    def test_openings_lie_where_the_photographs_have_them(self):
        """(front, place, height, open): 5 cm to both sides of measured edges."""
        spots = [
            ("east", 30.0, 140.19, False), ("east", 30.0, 140.29, True),
            ("east", 30.0, 141.51, True), ("east", 30.0, 141.61, False),
            ("east", 31.58, 138.17, True), ("east", 31.58, 138.27, False),
            ("east", 31.58, 133.49, False), ("east", 31.58, 133.59, True),
            ("east", 53.5, 121.15, True), ("east", 31.58, 121.15, False),
            ("north", 41.18, 134.0, False), ("north", 41.28, 134.0, True),
            ("north", 24.35, 123.0, False), ("north", 24.45, 123.0, True),
            ("north", 31.55, 123.0, True), ("north", 31.65, 123.0, False),
            ("north", 48.05, 119.0, True), ("north", 48.05, 122.0, False),
            ("south", 24.15, 127.0, False), ("south", 24.25, 127.0, True),
            ("south", 22.9, 126.5, True), ("south", 37.0, 143.0, True),
            ("south", 37.0, 142.5, False), ("west", 30.0, 130.15, False),
            ("west", 30.0, 130.25, True), ("west", 30.0, 119.0, True),
        ]  # fmt: skip
        for front, c, z, is_open in spots:
            with self.subTest(front=front, at=c, z=z):
                self.assertEqual(depth(front, c, z) is None, is_open)

    def test_arches_are_round(self):
        """A half circle of radius 4.86 over the middle of an east bay."""
        for turn in (30, 60, 80, 110, 150):
            t = math.radians(turn)
            for r, is_open in ((4.80, True), (4.92, False)):
                c, z = 31.59 + r * math.cos(t), 133.36 + r * math.sin(t)
                if z > 136.75:
                    self.assertEqual(depth("east", c, z) is None, is_open, (turn, r))

    def test_a_blank_bay_has_no_opening_and_shallow_lines(self):
        for z in (141, 137, 134.2, 131.45, 128.9, 124.0):
            self.assertAlmostEqual(depth("north", 18.0, z), 0.04, 3)
        self.assertAlmostEqual(depth("south", 18.7, 136.77), 0.075, 3)

    def test_tiles_sit_on_piers_and_none_lies_loose(self):
        plan = PLANS["fronts"]
        for name in plan["sides"]:
            n = fronts.side(plan, name)
            faces = part("fronts", f"_{name}", "tile")
            rings = [
                r for r in faces if len({round(n["on"].line.reach(p[:2])[1], 4) for p in r}) == 1
            ]
            rows, plain = fronts.tiles(plan, n)
            self.assertGreater(len(rings), 30)
            self.assertEqual(len(rings), sum(map(len, rows.values())) + len(plain))

    def test_roofs_stand_over_open_bays_only(self):
        tops = part("fronts", "_pent_roofs", "roof")
        self.assertAlmostEqual(height(tops, 107.51, 28.0), 143.24, 1)
        self.assertIsNone(height(tops, 107.51, 18.7))
        self.assertIsNone(height(tops, 30.0, 56.4))
        (s, u, z) = bounds(tops)
        self.assertAlmostEqual(s[0], -0.88, 1)
        self.assertAlmostEqual(u[0], -0.88, 1)
        self.assertLess(z[1], 143.8)

    def test_the_east_front_has_no_guard_in_the_slots_under_its_arches(self):
        low = {
            n: min(abs(p[2] - 133.6) for r in fronts.guards(PLANS["fronts"], n_) for p in r)
            for n in ("east", "north", "south")
            for n_ in [fronts.side(PLANS["fronts"], n)]
        }
        self.assertGreater(low["east"], 1)
        self.assertLess(max(low["north"], low["south"]), 0.05)


class Inside(unittest.TestCase):
    def test_floors_follow_the_laser_scan(self):
        d = structure.read()
        deck = part("roof", "_deck")
        for s, u, z in ((50, 1.5, 142.42), (37, 18.7, 142.14), (82, 28, 142.29), (50, 28, 140.44)):
            self.assertAlmostEqual(height(deck, s, u), z, delta=0.05)
        for n, z in enumerate(d["levels"][:-1]):
            self.assertAlmostEqual(structure.surface(d, n, 50, 1.5), z, 2)

    def test_ramps_join_the_levels_without_a_step(self):
        d = structure.read()
        for n in range(1, 8):
            for s, k in ((d["ramp"]["south"], n), (d["ramp"]["north"], n - 1)):
                at = structure.between(structure.ramp_line(d, n), s)
                flat = d["levels"][k] - structure.between(d["valley"], s)
                self.assertAlmostEqual(at, flat, delta=0.03)

    def test_nothing_of_the_structure_stands_over_a_floor(self):
        d = structure.read()
        for n in range(1, 8):
            for ring in structure.stems(d, n) + structure.girders(d, n):
                for s, u, z in ring:
                    self.assertLess(z, structure.surface(d, n, s, u) + 1e-6)

    def test_lamps_hang_free_between_the_stems(self):
        stems = [bounds(rings) for rings in islands(part("levels", "_ceiling_stems_UNVERIFIED"))]
        lamps = [bounds(rings) for rings in islands(part("levels", "_lamps_UNVERIFIED"))]
        self.assertGreater(len(lamps), 300)
        for lamp in lamps:
            hit = [
                x
                for x in stems
                if all(a[0] < b[1] and b[0] < a[1] for a, b in zip(lamp, x, strict=True))
            ]
            self.assertEqual(hit, [], lamp)

    def test_one_walks_into_the_yard_beside_its_gate(self):
        faces = [r for _, pieces, _ in PARTS["entrance"] for r in faces_of(pieces)]
        near = [r for r in faces if 105.5 < r[0][0] < 107.2 and min(p[2] for p in r) < 118]
        for z in (116.5, 117.15, 117.8):
            for u in (47.9, 48.5, 49.2):
                met = [r for r in near if _meets(r, u, z)]
                self.assertEqual(met, [], (u, z))

    def test_piers_stand_where_the_laser_scan_has_them(self):
        piers = [bounds(rings) for rings in islands(part("roof", "_end_wall"))]
        high = [b for b in piers if abs(b[2][1] - 143.93) < 0.01]
        self.assertEqual(len(high), 6 + 10)
        for s in PLANS["roof"]["lamps"]["s"]:
            self.assertEqual(sum(b[0][0] < s < b[0][1] for b in high), 2, s)

    def test_a_car_drives_in_on_both_sides(self):
        d = structure.read()
        self.assertAlmostEqual(structure.surface(d, 2, 0.41, 28), 125.61, delta=0.05)
        self.assertAlmostEqual(structure.surface(d, 1, 106.66, 28), 122.22, delta=0.05)


class Towers(unittest.TestCase):
    def test_windows_and_strip_of_the_south_tower(self):
        plan = PLANS["tower_south"]
        f = towers.Face(plan, "east")
        panes = [r for r in part("tower_south", "_walls", "glass")]
        found = openings([("glass", panes)], f.line)
        small = [o for o in found if o[1] - o[0] < 1.5 and o[3] - o[2] < 1.6 and o[4] == 0.23]
        self.assertEqual(len(small), 10)
        self.assertAlmostEqual(small[-1][3], 141.55 - 0.08, 2)

    def test_a_floor_shows_behind_three_rows_of_the_east_strip(self):
        pale = part("tower_south", "_walls", "beam")
        rows = {round(sum(p[2] for p in r) / len(r) - z, 1) for r in pale for z in LEVELS}
        self.assertEqual(len(pale), 3 * 4)
        self.assertIn(-0.3, rows)
        self.assertEqual(part("tower_north", "_walls", "beam"), [])

    def test_one_sees_the_sky_through_the_glazed_storeys(self):
        """Through the middle of a pane a line from east to west meets clear sheets alone."""
        for name, z in (("tower_south", 145.0), ("tower_north", 144.1)):
            plan = PLANS[name]
            (s0, s1), (u0, u1), n = plan["s"], plan["u"], plan["lantern"]
            faces = [
                (key, r)
                for label, pieces, _ in PARTS[name]
                for key, rings in pieces
                for r in rings
                if label.startswith("_lantern")
            ]
            free = 0
            for k in range(200):
                s = s0 + 0.5 + (s1 - s0 - 1) * k / 200
                met = {
                    key
                    for key, r in faces
                    for u in _crossings([r], s, z)
                    if u0 - 0.1 < u < u1 + 0.1
                }
                free += met == {"clear"}
            self.assertGreater(free, 100, name)
            self.assertLess(n["inset"] + towers.SHEET[1], 0.2)

    def test_roofs_reach_the_measured_edges_and_ridges(self):
        for name, box, top in (
            ("tower_south", ((-4.556, 8.465), (-4.055, 5.57)), 149.77),
            ("tower_north", ((97.67, 108.56), (-1.85, 9.48)), 149.05),
        ):
            s, u, z = bounds(part(name, "_roof", "gutter"))
            for made, seen in zip((s, u), box, strict=True):
                for a, b in zip(made, seen, strict=True):
                    self.assertAlmostEqual(a, b, delta=0.02)
            self.assertAlmostEqual(bounds(part(name, "_roof", "roof"))[2][1], top, delta=0.12)

    def test_one_walks_through_the_doors_into_the_deck(self):
        """At eye level nothing stands in the way but the door's own leaves."""
        d = structure.read()
        for name, s, z in (("tower_south", 1.95, 125.66), ("tower_north", 103.09, 122.31)):
            faces = [r for _, pieces, _ in PARTS[name] for r in faces_of(pieces)]
            u0, u1 = PLANS[name]["u"]
            for h in (0.3, 1.5, 1.95):
                for c in (-0.6, 0.0, 0.6):
                    met = _crossings(faces, s + c, z + h)
                    self.assertFalse([u for u in met if u0 - 0.1 < u < u1 + 0.1], (name, h, c))
            floor = height(part(name, "_lobby_UNVERIFIED", "lobby_floor"), s, sum((u0, u1)) / 2)
            self.assertAlmostEqual(
                floor, structure.surface(d, 2 if s < 50 else 1, s, u1), delta=0.03
            )

    def test_doors_hang_on_the_wall_line(self):
        for name in ("tower_south", "tower_north"):
            plan = PLANS[name]
            for leaf in plan["doors"]["leaves"]:
                self.assertTrue(leaf["name"].startswith("DOOR_CarParc_Diem_"))
                for end in (leaf["at"], leaf["to"]):
                    self.assertAlmostEqual(su(*end)[1], plan["u"][0], 2)
            self.assertAlmostEqual(plan["doors"]["z0"], plan["lobby"][1] + 0.02, 2)


def _meets(ring, u, z):
    """Whether a line along s at a place (u, z) meets a face."""
    n = plane(ring)[0]
    return abs(n[0]) > 1e-6 and patchwork._inside((u, z), [p[1:] for p in ring])


def _crossings(faces, s, z):
    """The u of every face that a line along u meets."""
    out = []
    for ring in faces:
        found = plane(ring)
        if not found or abs(found[0][1]) < 1e-6:
            continue
        n, d = found
        if patchwork._inside((s, z), [(p[0], p[2]) for p in ring]):
            out.append((d - n[0] * s - n[2] * z) / n[1])
    return out


class Kit(unittest.TestCase):
    def test_slats_stay_in_their_field(self):
        for lean in (1, -1):
            rings = clip.slats((0, 1.2), (0, 1), 0.2, 0.05, lean)
            self.assertGreater(len(rings), 8)
            for ring in rings:
                self.assertGreater(patchwork.area(ring), 0)
                self.assertTrue(all(-1e-9 <= a <= 1.2 + 1e-9 for a, _ in ring))
                self.assertTrue(all(-1e-9 <= z <= 1 + 1e-9 for _, z in ring))

    def test_a_flat_topped_arch_is_level_in_its_middle(self):
        ring = strata.arch((0, 10), 0, 5, 3)
        self.assertEqual(sum(abs(z - 5) < 1e-9 for _, z in ring), 2)
        self.assertGreater(patchwork.area(ring), 0)

    def test_a_front_of_strata_closes(self):
        arch = strata.recess(strata.arch((1, 3), 1, 2.5), [(1, 1.4, 0.1)])
        flat = strata.recess(patchwork.box(4, 6, 0.8, 3), [(0.8, 1.5, 0.1), (2.5, 3, 0.1)])
        strings = [(3.2, 3.4, 0.05, [(3.3, 3.7, 0.01, "tile")])]
        pieces = strata.layout(
            [(0, 7, 0, 4)], [arch, flat], strings, [(3.4, 3.6, 2, 2.4, 0.01, "tile")]
        )
        made = patchwork.skin(Line((0, 0), 0), pieces, 0.4)
        self.assertEqual(loose([r for faces in made.values() for r in faces]), [])

    def test_a_wall_with_rows_of_openings_holds_its_volume(self):
        made = litewall.wall(
            Line((0, 0), 0), (0, 4), 0.3, 0, 5, [(1, 2, [(1, 1.1, 2), (3, 3.1, 4)])]
        )
        faces = [r for f in made.values() for r in f]
        self.assertEqual(loose(faces), [])
        self.assertAlmostEqual(volume(faces), 0.3 * (20 - 0.95 - 0.95), 4)

    def test_a_hip_roof_and_a_balcony_close(self):
        n = {"z": 3.0, "fall": 0.5, "pitch": 0.4, "wide": 0.03, "high": 0.04, "soffit": 2.6}
        n |= {"cap": {"wide": 0.2, "high": 0.05}, "gutter": {"reach": 0.1, "z": [2.7, 2.95]}}
        for faces in hiproof.roof((0, 6, 0, 9), n).values():
            self.assertEqual(loose(faces), [])
        tops, _ = hiproof.slopes((0, 6, 0, 9), 3.0, 0.5)
        rails = hiproof.snow_guard(tops, {"up": 0.5, "over": 0.05, "bar": 0.04})
        self.assertEqual((loose(rails), len(islands(rails))), ([], 4))
        for rail in islands(rails):
            (s0, s1), (u0, u1), (z0, z1) = bounds(rail)
            self.assertAlmostEqual(min(s0, 6 - s1, u0, 9 - u1), 0.48, 2)
            self.assertAlmostEqual(z0, 3.0 + 0.25 + 0.05, 2)
            self.assertLess(z1 - z0, 0.05)
        made = balcony.guard(Line((0, 0), 0), (0, 4), (0, 1), 0.2, towers.GUARD)
        self.assertEqual(loose(made), [])


class Ground(unittest.TestCase):
    def test_the_volumes_take_the_old_deck_and_the_ground_inside(self):
        old, ground = FOOTPRINT["supersede"]["volumes"]
        ring = [su(*p) for p in old["ring"]]
        for name in ("NE_bldg_CarParc_Diem_deck", "NE_bldg_CarParc_Diem_stair_tower_SW"):
            plan = json.loads((HERE.parent / "northeast/ne_buildings.json").read_text())
            b = next(b for b in plan["buildings"] if b["name"] == name)
            for p in b["ring"]:
                self.assertTrue(patchwork._inside(su(*p[:2]), ring), name)
        others = [b for b in plan["buildings"] if "CarParc" not in b["name"]]
        for b in others:  # no other building of that area stands in the ring
            self.assertFalse(any(patchwork._inside(su(*p[:2]), ring) for p in b["ring"]), b["name"])
        inside = [su(*p) for p in ground["ring"]]
        at = frame(PLANS["fronts"])
        self.assertAlmostEqual(math.dist(su(*at(5, 5, 0)[:2]), (5, 5)), 0, 6)
        for spot in ((1.95, -2.5), (103, -0.4), (50, 0.3), (50, 55.7), (0.3, 28), (106.8, 28)):
            self.assertTrue(patchwork._inside(spot, inside), spot)
        for spot in ((1.95, -3.0), (103, -0.8), (50, 0.0), (50, 56.0), (0.0, 28), (107.1, 28)):
            self.assertFalse(patchwork._inside(spot, inside), spot)


if __name__ == "__main__":
    unittest.main()
