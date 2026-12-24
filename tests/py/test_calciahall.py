"""Calcia Hall's walls, gallery and roofs: what the photographs (2017 to 2024) and the 2023 laser
scan say, checked on the finished faces, and that every part is a closed solid."""

import json
import re
import sys
import unittest
from pathlib import Path

SCRIPTED = Path(__file__).resolve().parents[2] / "blender" / "scripted"
sys.path[:0] = [str(Path(__file__).parent), str(SCRIPTED)]

import geom  # noqa: E402
import supersede  # noqa: E402
from calciahall import gallery, louvres, materials, roof, slots, walls  # noqa: E402
from facade.carved import Side  # noqa: E402
from facade.lines import frame  # noqa: E402
from solids import (  # noqa: E402
    bounds,
    faces_of,
    height,
    islands,
    loose,
    openings,
    shared_planes,
    volume,
)

FOLDER = SCRIPTED / "calciahall"
MODULES = {"walls": walls, "gallery": gallery, "roof": roof}
PLANS = {n: json.loads((FOLDER / f"{n}.json").read_text())["buildings"][0] for n in MODULES}
ALL = {(n, label): (a, b) for n, m in MODULES.items() for label, a, b in m.parts(PLANS[n])}
BRICK = ALL["walls", "_walls"][0]
EAST, NORTH = Side(0, 0).line, Side(49.164, 90).line
HIDDEN = {
    ("walls", "_north_west_ground_floor_UNVERIFIED"),
    ("walls", "_body_west_ground_floor_UNVERIFIED"),
    ("walls", "_south_east_entrance_UNVERIFIED"),
    ("walls", "_north_recess_door_UNVERIFIED"),
    ("gallery", "_mural_UNVERIFIED"),
    ("gallery", "_west_wall_foot_UNVERIFIED"),
    ("gallery", "_front_under_canopy_UNVERIFIED"),
}


def panes(line):
    """The whole panes of a wall's windows, with the shades that hang behind them."""
    return openings(BRICK, line, 0.4, ("glass", "shade", "board"))


class Solids(unittest.TestCase):
    def test_every_part_closes_and_looks_out(self):
        for key, (made, _) in ALL.items():
            with self.subTest(key):
                self.assertEqual(loose(faces_of(made))[:3], [])
                self.assertGreater(volume(faces_of(made)), 0)

    def test_every_solid_on_the_walls_looks_out(self):
        for what in (walls.solids(PLANS["walls"]), roof.small(PLANS["roof"])):
            for piece in islands([f for faces in what.values() for f in faces]):
                low = tuple(b[0] for b in bounds(piece))
                self.assertGreater(volume(piece, low), 0)

    def test_no_two_faces_in_view_share_a_plane(self):
        for (name, label), (made, _) in ALL.items():
            with self.subTest(label):
                found = shared_planes(faces_of(made), faces_of(made))
                if name == "gallery":  # the ends of the roof's sheets stand in the hall's wall
                    found = [p for p in found if p[1] > 24.25]
                self.assertEqual(found[:4], [])

    def test_the_materials_are_those_in_use(self):
        used = {key.split()[-1] for made, _ in ALL.values() for key, faces in made if faces}
        used |= {rod[0] for _, rods in ALL.values() for rod in rods}
        self.assertEqual(used, set(materials.MATERIALS))

    def test_the_names_are_short_enough_for_blender(self):
        for name, label in ALL:
            self.assertLessEqual(len(f"SW_Calcia_Hall_{name}{label}"), 63)

    def test_the_hall_stays_light(self):
        count = sum(len(f) - 2 for made, _ in ALL.values() for f in faces_of(made))
        self.assertLess(count, 30000)

    def test_what_no_photograph_shows_says_so_in_its_name(self):
        self.assertEqual({key for key in ALL if key[1].endswith("_UNVERIFIED")}, HIDDEN)

    def test_the_walls_stand_in_the_ground(self):
        for key in (("walls", "_walls"), ("gallery", "_west_wall_foot_UNVERIFIED")):
            self.assertLessEqual(bounds(faces_of(ALL[key][0]))[2][0], 138.4)


class Hidden(unittest.TestCase):
    def test_the_hidden_parts_fill_their_gaps(self):
        """Shell and parts together hold as much as the walls would without the gaps."""
        plan = PLANS["walls"]
        whole = {**plan, "zones": []}
        parts = [volume(faces_of(a), (0, 0, 138)) for (n, _), (a, _) in ALL.items() if n == "walls"]
        doors = sum(
            (z["door"]["at"][1] - z["door"]["at"][0]) * 0.16 * 2.4
            for z in plan["zones"]
            if "door" in z
        )
        full = volume(faces_of(walls.parts(whole)[0][1]), (0, 0, 138))
        self.assertAlmostEqual(sum(parts), full, delta=doors)

    def test_no_window_lies_in_a_gap(self):
        for z in PLANS["walls"]["zones"]:
            for side, w, level in walls.windows(PLANS["walls"]):
                s, u, h, _ = side.box(w["at"], (0, 0.36), (level["foot"], level["head"]), None)
                apart = [
                    a[1] <= b[0] or b[1] <= a[0]
                    for a, b in zip((s, u, h), walls.zone_box(z), strict=True)
                ]
                self.assertTrue(any(apart), (z["name"], w))


class Windows(unittest.TestCase):
    """Edges as read in two photographs of the east front from the ground, 1 cm a pixel."""

    def test_the_upper_windows_of_the_east_front(self):
        found = [p for p in panes(EAST) if p[2] > 143.6]
        self.assertEqual(len(found), 24)
        read = {2: (5.195, 6.010), 5: (11.387, 12.250), 11: (21.300, 22.157), 13: (23.776, 25.831),
                14: (28.678, 29.479), 17: (33.538, 35.554), 21: (43.150, 45.200)}  # fmt: skip
        for k, (a0, a1) in read.items():
            self.assertAlmostEqual(found[k][0] - 0.055, a0, delta=0.04)
            self.assertAlmostEqual(found[k][1] + 0.055, a1, delta=0.04)

    def test_the_lower_windows_of_the_east_front(self):
        found = [p for p in panes(EAST) if p[3] < 142.6]
        self.assertEqual(
            [round(p[0] - 0.055, 2) for p in found],
            [23.77, 25.01, 26.24, 27.46, 28.68, 39.56, 40.79, 43.17, 44.4, 46.8],
        )

    def test_heads_and_sills(self):
        """Upper heads 146.714 and lower 142.562, both a metre over the slope's inner edge."""
        for p in panes(EAST):
            head = 146.714 if p[3] > 143 else 142.562
            self.assertAlmostEqual(p[3] + 0.1, head, places=3)
            self.assertAlmostEqual(p[2] - 0.1, head - 2.134 if p[3] > 143 else 140.44, delta=0.02)

    def test_the_fins_are_two_bricks_wide(self):
        runs = PLANS["walls"]["walls"][0]
        for storey in ("upper", "lower"):
            ends = [w["at"] for w in runs[storey][1]]
            gaps = [q[0] - p[1] for p, q in zip(ends, ends[1:], strict=False)]
            self.assertTrue(all(g > 0.3 for g in gaps))
            self.assertGreater(sum(0.36 < g < 0.46 for g in gaps), 6)

    def test_a_sill_rises_from_the_face_to_the_frame(self):
        plan = PLANS["walls"]
        side, w, level = walls.windows(plan)[0]
        made = slots.sill(side, w, level, plan["window"])
        rings = [f for faces in made.values() for f in faces]
        self.assertEqual(loose(rings), [])
        middle = sum(w["at"]) / 2
        self.assertAlmostEqual(height(rings, middle, 0.15), 143.557 + 1.023 / 2, places=2)
        self.assertGreater(volume(rings, rings[0][0]), 0.1)

    def test_a_louvre_in_a_slope_stands_out_of_it_a_little(self):
        plan = PLANS["walls"]
        side, w, level = next(v for v in walls.windows(plan) if v[1].get("louvre"))
        made = slots.louvre(side, w, level, plan["window"], plan["grille"])
        (s0, s1), _, (z0, z1) = bounds([f for faces in made.values() for f in faces])
        self.assertAlmostEqual(s0, w["at"][0] + 0.15, places=2)
        self.assertAlmostEqual(s1, w["at"][1] - 0.16, places=2)
        self.assertAlmostEqual(z0, level["foot"] + 0.17, delta=0.02)
        self.assertAlmostEqual(z1, level["foot"] + 0.54, delta=0.02)

    def test_the_wall_louvres_hang_clear_of_the_windows(self):
        plan = PLANS["walls"]
        held = [
            (w["at"], v["foot"], v["head"])
            for s, w, v in walls.windows(plan)
            if s.line.start == (0, 0)
        ]
        for g in (g for g in plan["grilles"] if g["face"] == 0):
            for a, z0, z1 in held:
                self.assertTrue(
                    g["at"][1] < a[0] or a[1] < g["at"][0] or g["z"][1] < z0 or z1 < g["z"][0]
                )

    def test_the_steel_doors(self):
        doors = [f for f in dict(BRICK)["door"] if {round(p[1], 3) for p in f} == {0.07}]
        s = sorted({round(b, 2) for f in doors for b in bounds([f])[0]})
        self.assertAlmostEqual(s[0], 12.688 + 0.03, places=2)
        self.assertTrue(all(140 > bounds([f])[2][0] > 139.3 for f in doors))


class Heights(unittest.TestCase):
    def test_the_roofs(self):
        """Levels of the laser scan: roofs 147.93, 147.13 and 147.72, edges 148.03 and 147.23."""
        seen = faces_of(BRICK)
        for s, u, z in ((20, 12, 147.95), (-10, 12, 147.13), (45, 28, 147.72), (31.5, 29, 150.04)):
            self.assertAlmostEqual(height(seen, s, u), z, delta=0.03)
        for s, u, z in (
            (20, 0.05, 148.03),
            (-10, 2.37, 147.23),
            (45, 30.7, 147.946),
            (30.4, 29, 150.17),
        ):
            self.assertAlmostEqual(height(seen, s, u), z, delta=0.03)

    def test_the_parapet_falls_from_the_stack(self):
        seen = faces_of(BRICK)
        self.assertAlmostEqual(height(seen, 33.3, 30.7), 149.13, delta=0.03)
        self.assertAlmostEqual(height(seen, 36.2, 30.7), 148.0, delta=0.05)
        self.assertAlmostEqual(height(seen, 30.5, 26.1), 148.53, delta=0.04)

    def test_the_gallery_roof_follows_the_scan(self):
        seen = faces_of(ALL["gallery", "_roof"][0])
        for u in (24.8, 27.1, 30.0):
            self.assertAlmostEqual(height(seen, 20.0, u), 147.29 - 0.535 * (u - 24.24), delta=0.06)

    def test_machines_stand_as_high_as_the_scan_has_them(self):
        seen = faces_of(ALL["roof", "_machines"][0])
        for s, u, z in (
            (9, 12.6, 149.93),
            (15.5, 11.0, 149.93),
            (15.1, 11.5, 149.75),
            (24.9, 12.1, 150.07),
            (28, 12.1, 149.83),
            (36, 13.5, 149.83),
            (7.4, 6.2, 149.17),
            (8.7, 6.2, 149.17),
            (-4.05, 9.4, 148.42),
        ):
            self.assertAlmostEqual(height(seen, s, u), z, delta=0.04)

    def test_what_stands_on_a_roof_touches_it(self):
        deck = faces_of(BRICK)
        for name in ("_vents", "_machines", "_fittings"):
            for piece in islands(faces_of(ALL["roof", name][0])):
                (s0, s1), (u0, u1), (z0, _) = bounds(piece)
                under = height(deck, (s0 + s1) / 2, (u0 + u1) / 2)
                if under is not None and z0 > under + 0.6:
                    continue  # held up by other pieces of its machine
                self.assertLess(z0, (under or 148) + 0.6)


class Gallery(unittest.TestCase):
    def test_the_mural_lies_on_the_patio_wall(self):
        """Its back stands in the wall of the ground's plan, its face just before it."""
        quads = json.loads((SCRIPTED / "quads" / "calcia_quad.json").read_text())
        wall = next(f for f in quads["fences"] if f["name"] == "ca yard wall, south and west")
        v = PLANS["gallery"]["mural"]
        self.assertEqual(wall["path"], v["path"])
        self.assertEqual(wall["thickness"] / 2, v["inside"])
        self.assertIn("_resample(path, 3.0)", (SCRIPTED / "fixtures.py").read_text())
        self.assertEqual(v["pitch"], 3.0)
        self.assertLess(v["z"][1], wall["top"])
        self.assertGreater(v["proud"], 0.015)

    def test_the_door_meets_the_walk(self):
        """The concrete walk of the quads ends at the hall's north-west door."""
        door = PLANS["gallery"]["door"]
        self.assertTrue(28.0 <= 28.86 <= door["at"][1])
        self.assertAlmostEqual(door["z"][0], 139.25, delta=0.03)


class Louvres(unittest.TestCase):
    def test_a_louvre_is_a_set_of_closed_bars(self):
        size = PLANS["walls"]["grille"]
        made = louvres.on_wall(Side(0, 0), {"at": [1.0, 2.0], "z": [5.0, 5.5]}, size)
        rings = [f for faces in made.values() for f in faces]
        self.assertEqual(loose(rings), [])
        for got, want in zip(bounds(rings), ((1, 2), (-0.045, 0.012), (5, 5.5)), strict=True):
            for a, b in zip(got, want, strict=True):
                self.assertAlmostEqual(a, b, places=4)


class Old(unittest.TestCase):
    RULES = json.loads((FOLDER / "footprint.json").read_text())["supersede"]

    def test_the_rules_are_sound(self):
        self.assertEqual(len(supersede.check_volumes(self.RULES["volumes"])), 2)

    def test_the_ring_takes_only_what_stood_on_this_roof(self):
        keep = re.compile(self.RULES["volumes"][1]["keep"][0])
        for name in (
            "Roof_hvac (DSM boxes, positions UNVERIFIED)",
            "Roof_vent",
            "el_vent_hoods",
            "Roof_coping",
        ):
            self.assertIsNone(keep.search(name))
        for name in (
            "Terrain_LiDAR_DTM_1m_pf",
            "SW_ground_core_concrete_-1_1",
            "Tree_PinOak_LOD1",
            "SW_Calcia_Hall_walls",
        ):
            self.assertIsNotNone(keep.search(name))

    def test_the_ring_covers_the_hall_with_a_metre_to_spare(self):
        """So it takes the doubled coping too, for which calciacoping was an area of its own."""
        ring, at = self.RULES["volumes"][1]["ring"], frame(PLANS["walls"])
        for box in PLANS["walls"]["masses"].values():
            for s in box[0]:
                for u in box[1]:
                    x, y = at(s, u, 0)[:2]
                    self.assertTrue(geom.inside(ring, x, y))
                    self.assertGreater(geom.line_distance(ring, x, y, True), 0.8)


if __name__ == "__main__":
    unittest.main()
