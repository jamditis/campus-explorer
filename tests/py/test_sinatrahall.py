"""Sinatra Hall's wings, roofs, tower, entrance and low wing: what the photographs (2016 to 2023)
and the 2017 laser scan say, checked on the finished faces; and that every part closes."""

import json
import math
import re
import sys
import unittest
from pathlib import Path

SCRIPTED = Path(__file__).resolve().parents[2] / "blender" / "scripted"
sys.path[:0] = [str(Path(__file__).parent), str(SCRIPTED)]

import geom  # noqa: E402
import supersede  # noqa: E402
from facade import unseen  # noqa: E402
from facade.lines import Line, frame  # noqa: E402
from sinatrahall import letters, lowwing, materials, portal, roofs, tower, wings  # noqa: E402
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

FOLDER = SCRIPTED / "sinatrahall"
MODULES = {"wings": wings, "roofs": roofs, "tower": tower, "portal": portal, "lowwing": lowwing}
PLANS = {n: json.loads((FOLDER / f"{n}.json").read_text())["buildings"][0] for n in MODULES}
ALL = {(n, label): (a, b) for n, m in MODULES.items() for label, a, b in m.parts(PLANS[n])}
HIDDEN = {
    ("wings", "_south_rear_UNVERIFIED"),
    ("wings", "_north_rear_UNVERIFIED"),
    ("roofs", "_south_rear_brackets_UNVERIFIED"),
    ("roofs", "_north_rear_brackets_UNVERIFIED"),
    ("roofs", "_south_rear_downpipes_UNVERIFIED"),
    ("roofs", "_north_rear_downpipes_UNVERIFIED"),
    ("tower", "_core_rear_UNVERIFIED"),
}
COLUMNS = (1.954, 5.463, 8.837, 12.198, 15.556, 19.138, 22.66, 26.165, 29.667)
ROWS = [132.908 - 3.2512 * k for k in range(5)]
LENGTH = 70.79  # the north wing mirrors the south wing: s becomes 70.79 - s


def made(name, label):
    return ALL[name, label][0]


def lights(name, label, line, what=("glass",)):
    """The glazed openings of a wall: (middle, half, foot, head) with the frame round them."""
    found = openings(made(name, label), line, 0.2, what)
    return [((a + b) / 2, (b - a) / 2 + 0.045, z0 - 0.045, z1 + 0.045) for a, b, z0, z1, _ in found]


class Solids(unittest.TestCase):
    def test_every_part_closes_and_looks_out(self):
        for key, (parts, _) in ALL.items():
            with self.subTest(key):
                self.assertEqual(loose(faces_of(parts))[:3], [])
                for piece in islands(faces_of(parts)):
                    self.assertGreater(volume(piece, middle(piece)), 0, bounds(piece))

    def test_no_two_faces_in_view_share_a_plane(self):
        """The bars and panes of the wings' windows are left out: test_framed.py has the unit."""
        whole = [f for parts, _ in ALL.values() for f in faces_of(parts)]
        flat = [
            f
            for (name, _), (parts, _) in ALL.items()
            for key, faces in parts
            if not key.startswith("round")
            for f in faces
            if name != "wings" or _wide(f)
        ]
        self.assertEqual(shared_planes(flat, whole)[:20], [])

    def test_the_materials_are_those_in_use(self):
        used = {key.split()[-1] for parts, _ in ALL.values() for key, faces in parts if faces}
        used |= {rod[0] for _, rods in ALL.values() for rod in rods}
        self.assertEqual(used, set(materials.MATERIALS))

    def test_the_names_are_short_enough_for_blender(self):
        for name, label in ALL:
            self.assertLessEqual(len(f"SW_Sinatra_Hall_{name}{label}"), 63)

    def test_the_hall_stays_light(self):
        faces = sum(len(f) - 2 for parts, _ in ALL.values() for f in faces_of(parts))
        rods = sum(len(r) for _, r in ALL.values())
        self.assertLess(faces + 20 * rods, 100000)

    def test_what_no_photograph_shows_says_so_in_its_name(self):
        self.assertEqual({key for key in ALL if key[1].endswith("_UNVERIFIED")}, HIDDEN)

    def test_each_unseen_zone_becomes_an_object_that_says_so(self):
        for name, module in MODULES.items():
            parts, zones = module.parts(PLANS[name]), PLANS[name]["unseen"]
            apart = unseen.apart(parts, zones)
            with self.subTest(name):
                labels = {label for label, _, _ in apart}
                self.assertLessEqual({f"_{z['name']}_UNVERIFIED" for z in zones}, labels)
                before, after = (
                    sorted(str(f) for _, pieces, _ in p for _, faces in pieces for f in faces)
                    for p in (parts, apart)
                )
                self.assertEqual(before, after)

    def test_the_walls_stand_in_the_ground(self):
        """The lowest ground beside the hall lies at 113.26."""
        for key in (("wings", "_south"), ("wings", "_north"), ("wings", "_north_rear_UNVERIFIED"),
                    ("tower", ""), ("tower", "_core"), ("portal", "_wall"), ("portal", "_passage"),
                    ("lowwing", "")):  # fmt: skip
            self.assertLessEqual(bounds(faces_of(ALL[key][0]))[2][0], 112.9)


def _wide(ring):
    """A face larger than a hand: the glazing bars are checked in test_framed.py."""
    a, b, c = bounds([ring])
    return sum(v[1] - v[0] > 0.12 for v in (a, b, c)) >= 2


class Wings(unittest.TestCase):
    def check(self, found, middles, half, rows, off=0.02):
        for c in middles:
            for z0, z1 in rows:
                self.assertTrue(
                    any(
                        abs(m - c) < off and abs(h - half) < off and abs(a - z0) < off
                        and abs(b - z1) < off for m, h, a, b in found
                    ),
                    (c, z0),
                )  # fmt: skip

    def test_five_rows_of_nine_windows_on_each_front(self):
        rows = [(z - 0.749, z + 0.749) for z in ROWS]
        south = lights("wings", "_south", Line((0, 0.0), 0))
        self.check(south, COLUMNS, 0.889, rows)
        north = lights("wings", "_north", Line((0, 3.32), 0))
        self.check(north, [LENGTH - c for c in COLUMNS], 0.889, rows)
        self.assertEqual(len([w for w in south if w[2] > 118]), 45)

    def test_the_base_has_louvres_windows_and_a_door(self):
        slats = lights("wings", "_south", Line((0, 0.0), 0), ("slat",))
        for c in COLUMNS[1:4]:
            self.assertTrue(any(abs(m - c) < 0.02 for m, *_ in slats))
        glass = [w for w in lights("wings", "_south", Line((0, 0.0), 0)) if w[3] < 117]
        for c in (15.556, 19.138, 22.66, 29.667):
            self.assertTrue(any(abs(m - c) < 0.02 for m, *_ in glass))
        self.assertTrue(any(25.2 < m < 27.1 for m, *_ in glass))
        self.assertFalse(any(abs(m - COLUMNS[0]) < 1 for m, *_ in glass))

    def test_the_belts_and_joints_lie_where_the_photographs_show_them(self):
        """Two belts, and three level joints between them; none crosses a window."""
        belts = faces_of([p for p in made("wings", "_south_bands") if p[0] == "wall"])
        feet = {round(p[2], 2) for f in belts for p in f}
        self.assertTrue({118.19, 131.19} <= feet, feet)
        deep = PLANS["wings"]["joint"]["deep"]
        level = set()
        for f in faces_of(made("wings", "_south"), "wall"):
            (s0, s1), (u0, u1), (z0, z1) = bounds([f])
            if u0 == u1 == deep and z1 - z0 < 0.02 < s1 - s0:
                level.add(round((z0 + z1) / 2, 2))
        self.assertEqual(level, {121.41, 124.84, 127.97})
        self.assertEqual(PLANS["tower"]["joint"]["deep"], deep)

    def test_the_bands_of_a_bay_run_on_beside_its_windows(self):
        """From the second row to the last, and not beside the first."""
        trim = [f for f in faces_of(made("wings", "_south"), "wall") if f[0][1] == -0.025]
        for c in PLANS["wings"]["bay"]["columns"]:
            side = c + 0.889 + 0.1
            between = [(a + b) / 2 for a, b in zip(ROWS, ROWS[1:], strict=False)]
            found = [
                any(
                    min(p[0] for p in f) < side < max(p[0] for p in f)
                    and min(p[2] for p in f) < z < max(p[2] for p in f)
                    for f in trim
                )
                for z in between
            ]
            self.assertEqual(found, [False, True, True, True], c)

    def test_the_small_things_hang_on_the_walls(self):
        """A camera's dome on each wing; the bell, lamp and outlets only on the south wing."""
        for label, dome, front in (("_south", 15.56, 0.0), ("_north", LENGTH - 15.56, 3.32)):
            parts = made("wings", f"{label}_fixtures")
            own = [f for f in faces_of(parts, "vent") if abs(f[0][0] - dome) < 0.3]
            s, u, _ = bounds(own)
            self.assertAlmostEqual(sum(s) / 2, dome, delta=0.02)
            self.assertLess(u[0], front - 0.2)
            self.assertGreater(u[1], front)
            self.assertEqual("bronze" in {key for key, _ in parts}, label == "_south")

    def test_each_end_has_a_strip_of_stair_windows(self):
        for name, line, middle_ in (
            ("_south", Line((0.0, 0), -90), -8.0),
            ("_north", Line((LENGTH, 0), 90), 11.32),
        ):
            found = lights("wings", name, line)
            self.check(found, [middle_], 0.87, [(118.8, 131.05), (132.27, 133.64)])

    def test_the_wings_measure_as_the_walls_do(self):
        south = bounds(faces_of(made("wings", "_south")))
        rear = bounds(faces_of(made("wings", "_south_rear_UNVERIFIED")))
        self.assertAlmostEqual(south[0][1], 31.35)
        self.assertAlmostEqual(rear[1][1], 16.2 + 0.045, delta=0.01)
        north = bounds(faces_of(made("wings", "_north")))
        self.assertAlmostEqual(north[0][0], 39.44)
        self.assertAlmostEqual(north[1][0], 3.32 - 0.03, delta=0.01)

    def test_the_bays_rise_into_low_gables(self):
        for label, middle_ in (("_south_bay", 17.35), ("_north_bay", LENGTH - 17.35)):
            s, _, z = bounds(faces_of([p for p in made("wings", label) if p[0] == "white"]))
            self.assertAlmostEqual(sum(s) / 2, middle_, delta=0.01)
            self.assertAlmostEqual(s[1] - s[0], 7.56, delta=0.02)
            self.assertAlmostEqual(z[1], 136.8, delta=0.01)

    def test_the_round_louvre_lies_whole_in_its_slab(self):
        """A ring that reached under the slab's foot left a slit in the wall."""
        n = PLANS["wings"]["bay"]["louvre"]
        self.assertGreater(n["z"] - n["ring"], PLANS["wings"]["z"][1] + 0.01)

    def test_bands_stop_at_the_openings(self):
        for label in ("_south_bands", "_north_bands"):
            for key, faces in made("wings", label):
                for piece in islands(faces):
                    (s0, s1), (u0, _), (z0, _) = bounds(piece)
                    if key != "trim" or u0 > 3.4 or (label == "_south_bands" and u0 > 0):
                        continue
                    for c in COLUMNS[1:]:
                        c = c if label == "_south_bands" else LENGTH - c
                        if s1 - s0 > 0.5:
                            self.assertFalse(s0 < c < s1 and z0 < 115, (label, s0, s1, c))


class Roofs(unittest.TestCase):
    RED = [f for n in ("_south", "_north") for f in faces_of(made("roofs", n), "red")]

    def test_the_slopes_are_those_of_the_scan(self):
        """Points of the 2017 scan's fitted planes: 135.19 over the front wall, 0.419 a metre."""
        for s, u in ((6, 0.5), (11, 4), (25, 2), (28, 7), (45, 6), (66, 5)):
            front = 3.32 if s > 35 else 0.0
            want = 135.21 + 0.4173 * (u - front)
            self.assertAlmostEqual(self.top(s, u), want, delta=0.04, msg=(s, u))

    def top(self, s, u):
        """The sheet, between the ribs."""
        return min(height(self.RED, s + k * 0.1, u) for k in range(-1, 2))

    def test_ridge_and_eave(self):
        self.assertAlmostEqual(bounds(self.RED)[2][1], 138.62, delta=0.05)
        gutter = faces_of(made("roofs", "_south_eave"), "bronze")
        s, u, _ = bounds(gutter)
        self.assertAlmostEqual(s[0], -1.35, delta=0.02)
        self.assertAlmostEqual(u[0], -1.35, delta=0.02)
        self.assertAlmostEqual(u[1], 17.55, delta=0.02)
        lip = [p[2] for f in gutter for p in f if p[1] < -1.3]
        self.assertAlmostEqual(max(lip), 134.64, delta=0.03)

    def test_the_eave_meets_the_wall(self):
        """The brackets' tops lie in the soffit and the walls end inside the roof."""
        soffit = bounds(faces_of(made("roofs", "_south_eave"), "soffit"))[2]
        brackets = bounds(faces_of(made("roofs", "_south_brackets")))[2]
        self.assertGreaterEqual(brackets[1], soffit[0] - 0.005)
        self.assertGreater(PLANS["wings"]["z"][1], soffit[0] + 0.1)
        self.assertLess(PLANS["wings"]["z"][1], self.top(3.0, 0.1))

    def test_no_roof_stands_in_the_core(self):
        inset = PLANS["tower"]["core"]["inset"]
        for s in (31.35 + inset + 0.05, 35.4, 39.45 - inset - 0.05):
            for u in (7.2, 8.5, 12.0, 17.0):
                self.assertIsNone(height(self.RED, s, u), (s, u))

    def test_the_pipes_stand_beside_the_windows(self):
        for s in PLANS["roofs"]["pipe"]["front"]:
            for c in COLUMNS:
                self.assertGreater(abs(s - c), 0.889 + 0.215 + 0.085)


class Tower(unittest.TestCase):
    def test_the_front_windows(self):
        found = lights("tower", "", Line((0, 0.0), 0))
        for c in (35.395 - 2.661, 35.395 + 2.661):
            column = sorted(
                w[2:] for w in found if abs(w[0] - c) < 0.02 and abs(w[1] - 0.44) < 0.02
            )
            self.assertEqual(len(column), 5)
            self.assertAlmostEqual(column[-1][0], 131.53, delta=0.02)
            self.assertAlmostEqual(column[-1][1], 133.65, delta=0.02)

    def test_the_stage_has_two_arched_windows_on_three_sides(self):
        for line, middles in (
            (Line((0, 0.94), 0), (34.125, 36.665)),
            (Line((32.44, 0), -90), (-5.15, -2.6)),
            (Line((38.35, 0), 90), (2.6, 5.15)),
        ):
            found = openings(made("tower", "_stage"), line, 0.2)
            for c in middles:
                own = [w for w in found if abs((w[0] + w[1]) / 2 - c) < 0.03]
                self.assertTrue(own, c)
                self.assertAlmostEqual(max(w[3] for w in own), 139.68, delta=0.02)

    def test_the_outlet_hangs_only_at_the_south(self):
        n, tower_ = PLANS["tower"]["outlet"], faces_of(made("tower", ""), "white")
        low = [p for f in tower_ for p in f if p[2] < 135.42]
        self.assertEqual({p[0] for p in low}, set(n["s"]))

    def test_heights(self):
        for label, key, top in (
            ("", "white", 136.03),
            ("_roof", "red", 141.99),
            ("_core", "white", 138.96),
        ):
            self.assertAlmostEqual(
                bounds(faces_of(made("tower", label), key))[2][1], top, delta=0.04, msg=label
            )
        s, u, z = bounds(faces_of(made("tower", "_lantern"), "white", "round white"))
        self.assertAlmostEqual(z[1], 144.18, delta=0.02)
        self.assertAlmostEqual(sum(s) / 2, 35.395, delta=0.01)
        self.assertAlmostEqual(sum(u) / 2, 3.88, delta=0.01)

    def test_the_stage_ends_inside_its_roof(self):
        stage = PLANS["tower"]["stage"]
        red = faces_of(made("tower", "_roof"), "red")
        self.assertLess(stage["z"][1], height(red, stage["s"][0] + 0.05, 3.9))
        soffit = bounds(faces_of(made("tower", "_roof"), "soffit"))[2]
        self.assertGreater(stage["z"][1], soffit[0] + 0.1)


class Entrance(unittest.TestCase):
    def test_the_gable(self):
        wall = bounds(faces_of(made("portal", "_wall")))
        self.assertAlmostEqual(wall[0][0], 30.75, delta=0.01)
        self.assertAlmostEqual(wall[0][1], 39.92, delta=0.01)
        self.assertAlmostEqual(wall[1][0], -3.7, delta=0.01)
        self.assertAlmostEqual(wall[2][1], 122.13, delta=0.01)

    def test_the_gable_is_the_same_on_both_sides(self):
        top = portal.gable(PLANS["portal"])
        c = PLANS["portal"]["axis"]
        for (a, z), (b, w) in zip(top, reversed(top), strict=True):
            self.assertAlmostEqual(a + b, 2 * c)
            self.assertEqual(z, w)

    def test_the_name(self):
        faces = faces_of(made("portal", "_letters"))
        s, _, z = bounds(faces)
        self.assertAlmostEqual(s[0], 32.88, delta=0.02)
        self.assertAlmostEqual(s[1], 37.83, delta=0.02)
        self.assertAlmostEqual(z[1] - z[0], 0.25, delta=0.02)
        text = PLANS["portal"]["letters"]["text"]
        self.assertEqual(text, "FRANCIS A. SINATRA HALL")
        self.assertTrue(set(text) - {" "} <= set(letters.ALL))
        self.assertEqual(len(islands(faces)), len(text.replace(" ", "")))

    def test_the_plinth_is_a_band_on_a_grey_leg(self):
        bands = bounds(faces_of(made("portal", "_mouldings"), "trim"))[2]
        self.assertAlmostEqual(bands[0], 114.2)
        self.assertAlmostEqual(bounds(faces_of(made("portal", "_wall"), "grey"))[2][0], 112.9)

    def test_the_balls_are_round(self):
        """The foot meets the ball on its surface, so that no cone hangs from its middle."""
        c, b = PLANS["portal"]["axis"], PLANS["portal"]["ball"]
        for name, n, middles in (
            ("portal", b, (c - b["at"], c + b["at"])),
            ("lowwing", PLANS["lowwing"]["piers"], PLANS["lowwing"]["piers"]["at"]),
        ):
            r = n["radius"]
            faces = next(f for key, f in made(name, "_mouldings") if key.startswith("round"))
            for at in middles:
                own = [p for f in faces for p in f if abs(p[0] - at) < r + 0.05]
                u = sum(bounds([own])[1]) / 2
                high = [p for p in own if p[2] > n["z"] - 0.5 * r]
                self.assertGreater(len(high), 100)
                for p in high:
                    self.assertAlmostEqual(math.dist(p, (at, u, n["z"])), r, delta=0.005)

    def test_columns_and_doors_stand_clear(self):
        n, d = PLANS["portal"]["columns"], PLANS["portal"]["door"]
        for k in (-1, 1):
            c = PLANS["portal"]["axis"] + k * n["off"]
            self.assertFalse(d["at"][0] - n["radius"] < c < d["at"][1] + n["radius"])
        self.assertLess(n["u"] + n["radius"], PLANS["portal"]["passage"]["u"][0] + 0.03)

    def test_the_lamps_carry_names_that_the_viewer_lights(self):
        kinds = (SCRIPTED.parents[1] / "viewer" / "lamp-math.js").read_text()
        self.assertIn(materials.MATERIALS["opal"][1], kinds)


class LowWing(unittest.TestCase):
    def test_four_windows_and_one_in_the_end(self):
        found = lights("lowwing", "", Line((0, 0.0), 0))
        for c, w in zip((41.09, 44.58, 48.07, 51.6), found, strict=True):
            for got, want in zip(w, (c, 0.9, 114.0, 116.07), strict=True):
                self.assertAlmostEqual(got, want, delta=0.02)
        self.assertEqual(len(lights("lowwing", "", Line((53.57, 0), 90))), 1)

    def test_its_roof_lies_sunk_behind_the_coping(self):
        roof = bounds(faces_of(made("lowwing", ""), "roof"))[2]
        self.assertAlmostEqual(height(faces_of(made("lowwing", ""), "roof"), 46.0, 1.7), 117.95)
        self.assertAlmostEqual(roof[1], 118.28)

    def test_it_ends_at_the_north_wing(self):
        self.assertAlmostEqual(PLANS["lowwing"]["u"][1], PLANS["wings"]["shift"])


class Place(unittest.TestCase):
    PRINT = json.loads((FOLDER / "footprint.json").read_text())
    VILLAGE = json.loads((SCRIPTED / "village" / "v_buildings.json").read_text())["buildings"]

    def test_all_parts_share_one_frame(self):
        self.assertEqual(len({json.dumps(p["frame"]) for p in PLANS.values()}), 1)

    def test_the_volume_takes_the_old_blocks_and_no_other(self):
        volume_ = self.PRINT["supersede"]["volumes"][0]
        ring = volume_["ring"]
        for block in self.VILLAGE:
            inside = [geom.inside(ring, *p) for p in block["ring"]]
            self.assertEqual(all(inside), "Sinatra" in block["name"], block["name"])
            self.assertEqual(any(inside), "Sinatra" in block["name"], block["name"])
        keep = [re.compile(k) for k in volume_["keep"]]
        self.assertFalse(any(k.search("SW_V_bldg_Sinatra_core_UNVERIFIED") for k in keep))
        self.assertTrue(any(k.search("SW_V_lawn") for k in keep))

    def test_the_new_hall_lies_inside_the_volume(self):
        ring, place = self.PRINT["supersede"]["volumes"][0]["ring"], frame(PLANS["wings"])
        for parts, _ in ALL.values():
            (s0, s1), (u0, u1), _ = bounds(faces_of(parts))
            for p in ((s0, u0), (s1, u0), (s1, u1), (s0, u1)):
                self.assertTrue(geom.inside(ring, *place(*p, 120)[:2]))

    def test_the_footprint_reads(self):
        self.assertEqual(len(supersede.check_volumes(self.PRINT["supersede"]["volumes"])), 1)
        self.assertTrue(self.PRINT["own_tiles"])


if __name__ == "__main__":
    unittest.main()
