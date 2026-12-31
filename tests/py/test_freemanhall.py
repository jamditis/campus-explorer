"""Freeman Hall and its dining hall: what the photographs (2016 to 2026) and the 2023 laser scan
say, checked on the finished faces, and that every part is a closed solid."""

import json
import re
import sys
import unittest
from pathlib import Path

SCRIPTED = Path(__file__).resolve().parents[2] / "blender" / "scripted"
sys.path[:0] = [str(Path(__file__).parent), str(SCRIPTED)]

import geom  # noqa: E402
import supersede  # noqa: E402
from facade.carved import Side  # noqa: E402
from facade.lines import frame  # noqa: E402
from freemanhall import dining, diningroof, entrances, materials, roof, tower  # noqa: E402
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

FOLDER = SCRIPTED / "freemanhall"
MODULES = {
    "tower": tower,
    "roof": roof,
    "entrances": entrances,
    "dining": dining,
    "diningroof": diningroof,
}
PLANS = {n: json.loads((FOLDER / f"{n}.json").read_text())["buildings"][0] for n in MODULES}
ALL = {(n, label): (a, b) for n, m in MODULES.items() for label, a, b in m.parts(PLANS[n])}
PLACE = frame(PLANS["dining"])
WEST, NORTH = Side(0.0, 0).line, Side(0.0, 270).line
STRIPS = ALL["tower", "_west_strips"][0]
HIDDEN = {
    ("tower", "_east_ground_storey_UNVERIFIED"),
    ("tower", "_east_south_strip_UNVERIFIED"),
    ("dining", "_low_south_wall_UNVERIFIED"),
    ("dining", "_east_walls_UNVERIFIED"),
    ("dining", "_north_glass_UNVERIFIED"),
    ("dining", "_wing_glass_UNVERIFIED"),
    ("dining", "_east_glass_UNVERIFIED"),
    ("dining", "_west_entrance_UNVERIFIED"),
    ("diningroof", "_canopies_UNVERIFIED"),
    ("diningroof", "_machines_UNVERIFIED"),
    ("roof", "_fans_and_antennas_UNVERIFIED"),
}


def everything():
    return [f for made, _ in ALL.values() for f in faces_of(made)]


def near(test, found, want, delta=0.03):
    test.assertEqual(len(found), len(want), (found, want))
    for a, b in zip(found, want, strict=True):
        test.assertAlmostEqual(a, b, delta=delta)


class Solids(unittest.TestCase):
    def test_every_part_closes_and_looks_out(self):
        for key, (made, _) in ALL.items():
            with self.subTest(key):
                self.assertEqual(loose(faces_of(made))[:3], [])
                self.assertGreater(volume(faces_of(made)), 0)

    def test_every_single_solid_looks_out(self):
        for (name, label), (made, _) in ALL.items():
            for piece in islands(faces_of(made)):
                with self.subTest((name, label, bounds(piece))):
                    self.assertGreater(volume(piece, middle(piece)), 0)

    def test_no_two_faces_in_view_share_a_plane(self):
        for key, (made, _) in ALL.items():
            with self.subTest(key):
                self.assertEqual(shared_planes(faces_of(made), faces_of(made))[:4], [])

    def test_no_face_of_one_part_flickers_with_another_part(self):
        self.assertEqual(shared_planes(everything(), everything())[:4], [])

    def test_the_materials_are_those_in_use(self):
        used = {key.split()[-1] for made, _ in ALL.values() for key, faces in made if faces}
        used |= {rod[0] for _, rods in ALL.values() for rod in rods}
        self.assertEqual(used, set(materials.MATERIALS))

    def test_one_name_is_one_material(self):
        """Blender's material goes by its name: a second colour under it would be lost."""
        names = [(kind, name) for kind, name, *_ in materials.MATERIALS.values()]
        self.assertEqual(len(names), len(set(names)))

    def test_the_names_are_short_enough_for_blender(self):
        for name, label in ALL:
            self.assertLessEqual(len(f"SW_Freeman_Hall_{name}{label}"), 63)

    def test_the_hall_stays_light(self):
        self.assertLess(sum(len(f) - 2 for f in everything()), 90000)

    def test_what_no_photograph_shows_says_so_in_its_name(self):
        self.assertEqual({key for key in ALL if key[1].endswith("_UNVERIFIED")}, HIDDEN)


class Tower(unittest.TestCase):
    def test_the_brick_box(self):
        s, u, z = bounds(faces_of(ALL["tower", "_brick"][0]))
        near(self, s, (0.0, 50.0))
        near(self, u, (0.0, 15.2))
        self.assertLess(z[0], 125.1)  # 0.4 m under the lowest ground, 125.5 at the east side

    def test_the_seven_strips_of_the_west_front(self):
        """Clear openings between the brick edges."""
        brick = [
            bounds([f])
            for f in faces_of(ALL["tower", "_brick"][0])
            if {round(p[1], 3) for p in f} == {0.0}
        ]
        piers = sorted({b[0] for b in brick if b[2][0] < 140 < b[2][1]})
        gaps = [(a[1], b[0]) for a, b in zip(piers, piers[1:], strict=False) if b[0] > a[1] + 0.01]
        want = [
            (0.27, 3.2), (7.14, 10.26), (12.69, 18.85), (21.23, 27.36), (29.75, 35.87),
            (38.22, 41.33), (44.43, 49.52),
        ]  # fmt: skip
        self.assertEqual(len(gaps), 7)
        for a, b in zip(gaps, want, strict=True):
            near(self, a, b, 0.03)

    def test_the_lights_of_each_strip(self):
        row = [
            bounds(p)[0]
            for p in islands(
                [f for f in faces_of(STRIPS, "panel") if 141.3 < bounds([f])[2][0] < 141.5]
            )
        ]
        count = [
            sum(a < (s0 + s1) / 2 < b for s0, s1 in row)
            for a, b in ((7, 11), (12, 19), (21, 28), (29, 36), (38, 42), (44, 50))
        ]
        self.assertEqual(count, [3, 6, 6, 6, 3, 5])

    def test_the_red_panels_lie_in_rows(self):
        found = {}
        for f in faces_of(STRIPS, "panel"):
            if {round(p[1], 3) for p in f} == {0.265} and 21 < f[0][0] < 28:
                z0, z1 = bounds([f])[2]
                found[round(z0, 2)] = round(z1, 2)
        near(self, sorted(found), [128.36, 130.83, 133.48, 136.11, 138.74, 141.365, 143.995])
        for z0, z1 in found.items():
            self.assertAlmostEqual(z1 - z0, 1.17 if z0 > 129 else 0.99, delta=0.02)

    def test_each_window_is_a_sash_pair_under_its_panel(self):
        d = PLANS["tower"]["depth"]
        for a0, a1, z0, z1, _ in openings(STRIPS, WEST, 0.4, ("glass", "blind", "band")):
            if a0 < 4 or z0 < 131:
                continue
            self.assertLess(a1 - a0, 0.95)
            self.assertLess(z1 - z0, 1.4)
        self.assertLess(d["mullion"], d["window"])
        self.assertLess(d["window"], d["pane"])
        self.assertLess(d["pane"], d["sash"])

    def test_the_glazed_stair(self):
        rails = sorted(
            {
                round(bounds([f])[2][0] + 0.045, 2)
                for f in faces_of(STRIPS, "frame")
                if {round(p[1], 3) for p in f} == {0.095} and f[0][0] < 3.3
            }
        )
        near(self, [z for z in rails if z > 132.5], [133.15, 135.8, 138.45, 141.1, 143.75])
        glass = [f for f in faces_of(STRIPS, "glass") if max(p[0] for p in f) < 3.3]
        self.assertGreater(bounds(glass)[2][1], 146.4)

    def test_the_north_end_is_brick_beside_five_lights(self):
        """An old entrance there is contradicted by a photograph."""
        found = openings(ALL["tower", "_north_strip"][0], NORTH, 0.4, ("glass", "blind", "band"))
        self.assertAlmostEqual(min(-p[1] for p in found), 5.27, delta=0.1)
        self.assertAlmostEqual(max(-p[0] for p in found), 10.14, delta=0.1)


class Roof(unittest.TestCase):
    def test_the_edge_stands_out_all_round(self):
        s, u, z = bounds(faces_of(ALL["roof", "_slab"][0]))
        near(self, s, (-1.11, 51.04))
        near(self, u, (-1.07, 15.1))
        near(self, z, (146.56, 147.06))

    def test_the_heights_of_the_scan(self):
        seen = everything()
        for s, u, z in (
            (17.5, 7.5, 146.84), (47.0, 6.0, 146.84), (27.0, 6.5, 150.8), (42.5, 6.0, 151.71),
            (42.6, 12.0, 149.46), (4.2, 3.8, 148.58), (19.8, 1.75, 147.69), (37.0, 1.65, 147.86),
            (31.6, 6.5, 147.85), (8.0, 6.2, 149.6),
        ):  # fmt: skip
            with self.subTest((s, u)):
                self.assertAlmostEqual(height(seen, s, u), z, delta=0.03)

    def test_the_penthouse_stands_on_beams(self):
        rust = faces_of(ALL["roof", "_penthouse_and_shaft"][0], "rust")
        cream = faces_of(ALL["roof", "_penthouse_and_shaft"][0], "cream")
        self.assertGreater(bounds(cream)[2][0], 147.5)
        self.assertLess(bounds(rust)[2][0], 146.84)

    def test_what_stands_on_the_roof_reaches_it(self):
        for label in ("_fans_pipes_pads", "_antennas"):
            low = bounds(faces_of(ALL["roof", label][0]))[2][0]
            self.assertLess(low, 146.84)
            self.assertGreater(low, 146.56)


class Entrances(unittest.TestCase):
    def leaf(self, label, key):
        return bounds(faces_of(ALL["entrances", label][0], key))

    def test_the_south_west_door(self):
        (s0, s1), (u0, _), (z0, z1) = self.leaf("_south_west_door", "silver")
        near(self, (s0, s1), (48.05, 49.475))
        near(self, (z0, z1), (127.46, 129.59))
        self.assertAlmostEqual(u0, 0.70, delta=0.03)  # the pull; the leaf lies at 0.76

    def test_every_door_stands_a_little_over_its_landing(self):
        """The ground's plan (quads) has 127.38 to 127.40, 128.11 and, by the scan, 129.5."""
        for label, key, ground in (
            ("_south_west_door", "silver", 127.4),
            ("_side_door", "white_door", 128.11),
            ("_red_steel_door", "red_door", 127.4),
        ):
            foot = self.leaf(label, key)[2][0]
            self.assertGreater(foot, ground)
            self.assertLess(foot, ground + 0.08)
        (z0, _) = self.leaf("_north_west_door", "sill")[2]
        self.assertLess(z0, 129.5)

    def test_the_red_steel_door(self):
        s, _, z = self.leaf("_red_steel_door", "red_door")
        near(self, s, (42.22, 43.26))
        near(self, z, (127.45, 129.63))


class Dining(unittest.TestCase):
    def test_the_roofs_of_the_scan(self):
        seen = [f for (n, _), (a, _) in ALL.items() if n != "roof" for f in faces_of(a)]
        for s, u, z in (
            (70.0, 30.0, 130.61), (55.0, 22.0, 130.61), (94.85, 25.0, 130.65),
            (88.0, 0.0, 129.68), (71.0, 13.0, 129.68), (69.05, 5.0, 129.72),
            (60.0, 6.0, 129.66), (67.5, 6.0, 128.88), (95.5, 20.0, 128.70), (95.5, 1.0, 128.61),
        ):  # fmt: skip
            with self.subTest((s, u)):
                self.assertAlmostEqual(height(seen, s, u), z, delta=0.03)

    def test_no_wall_reaches_past_its_eave(self):
        for s, u, _ in (p for f in faces_of(ALL["dining", "_walls"][0]) for p in f):
            if s > 58:
                self.assertGreater(u, -2.39)
                self.assertLess(s, 94.89)
                self.assertLess(u, 36.8)

    def test_every_wall_goes_into_the_ground(self):
        """The lowest ground beside each: 121.9 at the south-east corner, 124.0 south-west."""
        low = {}
        for f in faces_of(ALL["dining", "_walls"][0], "brick"):
            for s, u, z in f:
                key = "low" if u < 13 and s > 69 else "link" if u < 13 else "high"
                low[key] = min(low.get(key, 999), z)
        self.assertLessEqual(low["high"], 121.5)
        self.assertLessEqual(low["low"], 123.8)
        self.assertLessEqual(low["link"], 124.8)

    def test_the_north_front_is_glass(self):
        """Photographs of December 2026: two tall lights at the corner, then three rows."""
        north = Side(43.0, 270).line
        panes = openings(ALL["dining", "_walls"][0], north, 0.5, ("glass",))
        self.assertEqual(len(panes), 2 + 3 * 6)
        self.assertEqual(sum(p[3] - p[2] > 2.4 for p in panes), 2)
        self.assertAlmostEqual(max(abs(x) for p in panes for x in p[:2]), 28.9, delta=0.05)

    def test_the_glass_over_red_panels(self):
        made = ALL["dining", "_walls"][0]
        south = Side(94.2, 90).line
        panes = [p for p in openings(made, south, 0.3) if p[2] > 127 and p[0] > 23]
        self.assertEqual(len(panes), 11)
        near(self, (panes[0][2], panes[0][3]), (127.13, 130.17))
        west = Side(15.95, 0).line  # under the eave, 2 m behind the roof's edge at 13.88
        low = sorted(p[:3] for p in openings(made, west, 0.5, ("glass",)) if p[2] < 128)
        self.assertEqual(len(low), 7)  # the first is glass down to its sill, the others over panels
        near(self, low[0], (50.045, 50.795, 126.98))
        self.assertTrue(all(abs(p[2] - 127.55) < 0.01 for p in low[1:]))

    def test_the_high_roofs_west_edge_steps_as_the_scan_says(self):
        tops = faces_of(ALL["diningroof", "_roofs"][0], "white_edge")
        edge = [bounds([f]) for f in tops if {round(p[2], 2) for p in f} == {130.65}]
        for s, u in ((55, 13.88), (75, 14.45), (90, 13.82)):
            at = min(b[1][0] for b in edge if b[0][0] <= s <= b[0][1])
            self.assertAlmostEqual(at, u, delta=0.02)

    def test_the_patio_reaches_the_glass(self):
        """The quads' ground runs on under the glass (u 15.95), level with its foot at 126.20."""
        quad = json.loads((SCRIPTED / "quads" / "chapin_quad.json").read_text())
        ring = next(
            s["ring"] for s in quad["surfaces"] if s["name"] == "ch terrace at the dining hall"
        )
        x0, y0, _ = PLACE(0, 0, 0)
        (tx, ty), (nx, ny) = ((p[0] - x0, p[1] - y0) for p in (PLACE(1, 0, 0), PLACE(0, 1, 0)))
        ends = [((x - x0) * tx + (y - y0) * ty, (x - x0) * nx + (y - y0) * ny) for x, y, *_ in ring]
        inside = [s for s, u in ends if u > 15.95]
        self.assertLess(min(inside), 50.0)
        self.assertGreater(max(inside), 58.5)
        for *_, z in quad["fields"]["ch dining terrace"][-2:]:
            self.assertAlmostEqual(z, 126.2, delta=0.02)


class Old(unittest.TestCase):
    RULES = json.loads((FOLDER / "footprint.json").read_text())["supersede"]

    def test_the_rules_are_sound(self):
        self.assertEqual(len(supersede.check_volumes(self.RULES["volumes"])), 2)

    def test_whole_meshes_are_freeman_halls_and_never_its_ground(self):
        for name in self.RULES["volumes"][0]["meshes"]:
            self.assertRegex(name, "Freeman|Balance_Kitchen")
            self.assertNotIn("ground_patch", name)

    def test_the_ring_takes_only_what_stood_on_this_hall(self):
        keep = re.compile(self.RULES["volumes"][1]["keep"][0])
        for name in ("Roof_vent x", "el_vent_hoods", "1286 Valley Road walls", "Roof_pent (DSM"):
            self.assertIsNone(keep.search(name))
        for name in (
            "Terrain_LiDAR_DTM_1m_pf",
            "SW_ground_quads_concrete_-1_-2",
            "SW_Freeman_Hall_tower_brick",
            "WS132_Russ_Hall_dormer_windows_dark_glass",
        ):
            self.assertIsNotNone(keep.search(name))

    def test_the_ring_covers_the_hall_with_space_to_spare(self):
        ring, at = self.RULES["volumes"][1]["ring"], frame(PLANS["tower"])
        edges = [*PLANS["roof"]["slab"]["plan"]]
        edges += [p for r in PLANS["diningroof"]["roofs"] for p in r["plan"]]
        for box in edges:
            for s in box[0]:
                for u in box[1]:
                    x, y = at(s, u, 0)[:2]
                    self.assertTrue(geom.inside(ring, x, y), (s, u))
                    self.assertGreater(geom.line_distance(ring, x, y, True), 0.8)


if __name__ == "__main__":
    unittest.main()
