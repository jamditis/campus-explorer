"""Machuga Heights from outside: what the photographs and the 2023 laser scan say, checked on the
finished faces, and that every part is a closed solid."""

import json
import math
import sys
import unittest
from pathlib import Path

SCRIPTED = Path(__file__).resolve().parents[2] / "blender" / "scripted"
sys.path[:0] = [str(Path(__file__).parent), str(SCRIPTED)]

import geom  # noqa: E402
import supersede  # noqa: E402
from facade import courses, serifs, tiled  # noqa: E402
from facade.lines import Line, frame  # noqa: E402
from machugaheights import annex, lean, materials, rooftop, terrace, tower, wing  # noqa: E402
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

FOLDER = SCRIPTED / "machugaheights"
HALLS = ("gordon", "barton", "mills", "gibson")
MODULES = {name: wing for name in HALLS} | {
    "tower": tower,
    "entrance": annex,
    "eastlink": annex,
    "gibson_yard": annex,
    "barton_yard": annex,
    "courtyard": annex,
    "court_wall": annex,
    "dock": lean,
    "terrace": terrace,
}
FILES = ["gordon", "barton", "mills", "gibson", "tower", "entrance", "eastlink"]
FILES += ["courts", "terrace", "roofs"]
PLANS = {
    b["name"]: b for f in FILES for b in json.loads((FOLDER / f"{f}.json").read_text())["buildings"]
}
MODULES |= {name: rooftop for name in PLANS if name.endswith("_roof")}
ALL = {
    (name, label): made for name, p in PLANS.items() for label, made, _ in MODULES[name].parts(p)
}


def _entries(thing):
    """Every dictionary in a plan, at any depth."""
    if isinstance(thing, dict):
        yield thing
        thing = list(thing.values())
    if isinstance(thing, list):
        for one in thing:
            yield from _entries(one)


def world(name, faces):
    at = frame(PLANS[name])
    return [[at(*p) for p in ring] for ring in faces]


def panes(name, label, side):
    """The glazed openings of a hall's west or east front as {row: [(middle, width)]}."""
    n = PLANS[name]
    (s0, s1), (u0, u1) = n["s"], n["u"]
    line = Line((s0, u0), 0.0) if side == "east" else Line((s1, u1), 180.0)
    rows = {}
    for a0, a1, z0, z1, _ in openings(ALL[name, label], line, 0.3, ("glass",)):
        s = s0 + (a0 + a1) / 2 if side == "east" else s1 - (a0 + a1) / 2
        rows.setdefault(round(z0, 1), []).append((s, a1 - a0, z1 - z0))
    return rows


class Solids(unittest.TestCase):
    def test_every_part_closes_and_looks_out(self):
        for key, made in ALL.items():
            with self.subTest(key):
                self.assertEqual(loose(faces_of(made))[:3], [])
                self.assertGreater(volume(faces_of(made)), 0)

    def test_the_hall_stays_light(self):
        """The build then joins faces in one plane: 109,600 triangles are left of these."""
        self.assertLess(sum(len(f) - 2 for made in ALL.values() for f in faces_of(made)), 141000)

    def test_the_materials_are_those_in_use(self):
        used = {key.split()[-1] for made in ALL.values() for key, faces in made if faces}
        self.assertEqual(used, set(materials.MATERIALS))

    def test_the_names_are_short_enough_for_blender(self):
        for name, label in ALL:
            self.assertLessEqual(len(f"SW_Machuga_Heights_{name}{label}"), 63)

    def test_what_no_photograph_shows_says_so(self):
        """Whole inferred parts in their names, all else in the plan."""
        named = {name for name, label in ALL if label.endswith("_UNVERIFIED")}
        self.assertEqual(named, {"gordon", "mills", "gibson", "dock", "courtyard", "court_wall"})
        for name, plan in PLANS.items():
            with self.subTest(name):
                self.assertGreater(len(plan["evidence"]), 40)
                self.assertGreater(len(plan["unverified"]), 10)

    def test_no_two_materials_flicker_in_one_plane(self):
        """In world metres, so that neighbours in different frames are compared as well."""
        near = {"terrace", "tower", "entrance", "mills"}
        kinds = {}
        everything = []
        for (name, label), made in ALL.items():
            if name not in near or label in ("_name", "_rails"):
                continue
            for key, faces in made:
                turned = [
                    [(x - 200, y - 700, z) for x, y, z in ring] for ring in world(name, faces)
                ]
                everything += turned
                if not key.startswith("round"):
                    kinds.setdefault(key, []).extend(
                        f for f in turned if min(z for *_, z in f) > 128
                    )
        # the lamps, letters and dark parts stand on walls that other tests look at
        for a, b in (("wall", "tan"), ("wall", "step"), ("glass", "wall"), ("coping", "wall")):
            with self.subTest((a, b)):
                alone = len(shared_planes(kinds[a], everything)) + len(
                    shared_planes(kinds[b], everything)
                )
                both = len(shared_planes(kinds[a] + kinds[b], everything))
                self.assertLessEqual(both, alone)


class Windows(unittest.TestCase):
    def test_the_wide_windows_of_the_top_storeys(self):
        """On one beat of 4.04 m about the middle of each hall, 5.53 m between strips."""
        for name, side, z in (("gordon", "east", 150.3), ("mills", "west", 144.6)):
            halves = sorted(w[0] for w in panes(name, "_walls", side)[z] if w[1] > 1.2)
            found = [(a + b) / 2 for a, b in zip(halves[::2], halves[1::2], strict=True)]
            with self.subTest(name):
                self.assertGreater(len(found), 5)
                gaps = [b - a for a, b in zip(found, found[1:], strict=False)]
                for gap in gaps:
                    self.assertTrue(
                        any(abs(gap - k) < 0.12 for k in (4.04, 5.53, 8.08, 9.57, 11.06)), gap
                    )

    def test_the_storeys_lie_2_845_apart(self):
        for name, top, count in (
            ("gordon", 150.23, 6),
            ("barton", 150.23, 6),
            ("mills", 144.55, 3),
        ):
            rows = panes(name, "_walls", "east" if name != "mills" else "west")
            with self.subTest(name):
                for k in range(count):
                    want = round(top - 2.845 * k + 0.05, 1)
                    self.assertTrue(any(abs(z - want) < 0.11 for z in rows), (want, sorted(rows)))

    def test_a_sill_course_runs_under_the_windows_of_the_ground_storey(self):
        for name, z in (("gordon", 132.0), ("barton", 132.0), ("barton", 127.8), ("gibson", 127.8)):
            heights = {p[2] for f in faces_of(ALL[name, "_mouldings"], "tan") for p in f}
            with self.subTest((name, z)):
                self.assertTrue(any(z - 0.04 < h < z for h in heights))

    def test_the_string_of_the_upper_storeys_leaves_out_the_end_windows(self):
        """It runs from pair to pair as one long sill; the single windows have their own."""
        for name, z in (
            ("gordon", 147.4),
            ("barton", 147.4),
            ("mills", 141.71),
            ("gibson", 141.71),
        ):
            spans = next(b["spans"] for b in PLANS[name]["belts"] if "spans" in b)
            for side, (s0, s1) in spans.items():
                f = PLANS[name]["fronts"][side]
                with self.subTest((name, side)):
                    self.assertTrue(f["columns"][0] + 1 < s0 < f["columns"][1])
                    self.assertTrue(f["columns"][-2] < s1 < f["columns"][-1] - 1)
                    row = next(r for r in f["rows"] if abs(r["z"][0] - z) < 0.01)
                    self.assertEqual(row["sill"], [0, len(row["kinds"]) - 1])

    def test_the_strings_stop_at_the_windows_of_the_stairs(self):
        for name, side, s, at in (
            ("gordon", "south_block_east", 0.9, 143.85),
            ("gibson", "north_block_east", 54.75, 141.0),
        ):
            ring, sides = wing.outline(PLANS[name])
            u = ring[sides[side]][1]
            for face in faces_of(ALL[name, "_mouldings"], "wall"):
                (s0, s1), (u0, u1), (z0, z1) = bounds([face])
                if at - 0.13 < z0 and z1 < at + 0.03 and u0 - 0.1 < u < u1 + 0.1:
                    self.assertFalse(s0 < s < s1, (name, face))

    def test_every_pane_lies_behind_the_wall(self):
        for name in HALLS:
            for side in ("east", "west"):
                n = PLANS[name]
                line = (
                    Line((n["s"][0], n["u"][0]), 0.0)
                    if side == "east"
                    else Line((n["s"][1], n["u"][1]), 180.0)
                )
                for *_, d in openings(ALL[name, "_walls"], line, 0.3):
                    self.assertGreater(d, -0.05)


class Doors(unittest.TestCase):
    def test_the_portal_reaches_the_plaza(self):
        """Its leaves end over the paving at 131.4."""
        portal = [b["portal"] for b in _entries(PLANS["entrance"]) if "portal" in b][0]
        low = min(z[0] for _, _, z, _, _ in portal["fields"])
        self.assertAlmostEqual(portal["steps"][-1][1], 131.4, delta=0.03)
        panes = [bounds([f])[2] for f in faces_of(ALL["entrance", "_entrance_link"], "glass")]
        self.assertTrue([z for z in panes if abs(z[0] - low) < 0.01])

    def test_a_small_door_in_the_north_end_of_gibson(self):
        door = bounds(faces_of(ALL["gibson", "_walls"], "door"))
        self.assertAlmostEqual(door[0][1], 56.05 - 0.1, delta=0.05)
        self.assertAlmostEqual(door[1][1] - door[1][0], 0.9, delta=0.02)
        self.assertAlmostEqual(door[2][0], 127.0, delta=0.05)

    def test_the_yard_doors_stand_at_the_courts(self):
        for name, z in (("gibson_yard", 127.3), ("barton_yard", 127.45)):
            made = [m for (n, _), m in ALL.items() if n == name]
            low = min(bounds([f])[2][0] for m in made for f in faces_of(m, "door"))
            with self.subTest(name):
                self.assertAlmostEqual(low, z, delta=0.12)


class Terrace(unittest.TestCase):
    STEPS = faces_of(ALL["terrace", "_stair"], "step")

    def test_twenty_three_steps_in_three_flights(self):
        n = PLANS["terrace"]["stair"]
        self.assertEqual([k for k, _ in n["flights"]], [7, 9, 7])
        s = 64.0
        tops, u = [], -0.5
        while u > -13.4:
            z = height(self.STEPS, s, u)
            if z is not None and (not tops or abs(z - tops[-1]) > 0.01):
                tops.append(z)
            u -= 0.05
        rises = [b - a for a, b in zip(tops, tops[1:], strict=False)]
        self.assertEqual(len(rises), 22)  # and the first one from the walk
        for r in rises:
            self.assertAlmostEqual(r, 4.05 / 23, delta=0.004)

    def test_the_stair_meets_the_terrace(self):
        self.assertAlmostEqual(height(self.STEPS, 64.0, -13.3), 131.4, delta=0.01)

    def test_one_walks_up_between_the_walls(self):
        """2.1 m clear between a side wall and the rails, and nothing stands on the landings."""
        rails = [bounds(p) for p in islands(faces_of(ALL["terrace", "_rails"]))]
        for u in (-1.5, -4.0, -8.4):
            inside = [b for b in rails if b[1][0] < u < b[1][1] and 62.0 < b[0][0] < 62.9]
            self.assertEqual(inside, [])


class Tower(unittest.TestCase):
    def test_the_belvedere_is_open(self):
        """From side to side through the middle there is nothing but air over the rails."""
        n = PLANS["tower"]
        u = sum(n["u"]) / 2
        faces = [f for (name, label), m in ALL.items() if name == "tower" for f in faces_of(m)]
        for z in (149.5, 150.5):
            hit = [
                b
                for b in map(lambda f: bounds([f]), faces)
                if b[1][0] < u + 0.3 < b[1][1]
                and b[2][0] < z < b[2][1]
                and b[0][1] - b[0][0] < 0.02
            ]
            self.assertEqual(hit, [])

    def test_the_roof_is_wide_and_flat(self):
        n = PLANS["tower"]
        (s0, s1), _, (z0, z1) = bounds(faces_of(ALL["tower", "_roof"]))
        self.assertGreater(s0, n["s"][0] - 1.6)
        self.assertLess(s0, n["s"][0] - 0.6)
        self.assertGreater(s1, n["s"][1] + 0.6)
        self.assertLess(z1 - z0, 1.6)
        self.assertAlmostEqual(z1, 153.3, delta=0.8)


class Roofs(unittest.TestCase):
    def test_the_fans_stand_where_the_scan_has_them(self):
        """Returns of 2023 on the drums, in each hall's own frame."""
        for name, s, u in (
            ("gordon_roof", 18.8, 7.5),
            ("gordon_roof", 40.9, 5.4),
            ("gordon_roof", 51.7, 5.6),
            ("mills_roof", 29.9, 10.1),
            ("mills_roof", 45.7, 10.0),
            ("barton_roof", 82.5, 6.8),
        ):
            with self.subTest((name, s)):
                fans = PLANS[name]["fans"]
                self.assertLess(min(math.dist(f, (s, u)) for f in fans), 0.35)

    def test_nothing_floats_over_a_roof(self):
        for (name, label), made in ALL.items():
            if label in ("_pads", "_fans", "_vents"):
                with self.subTest((name, label)):
                    low = [bounds(p)[2][0] for p in islands(faces_of(made))]
                    drums = 0.45 if label == "_fans" else 0.0
                    self.assertLess(max(low), PLANS[name]["z"] + drums)


class Names(unittest.TestCase):
    def test_each_hall_bears_its_name(self):
        for name in HALLS:
            sign = PLANS[name]["sign"]
            self.assertEqual(sign["text"], name.upper() + " HALL")
        self.assertEqual(PLANS["tower"]["sign"]["text"], "MACHUGA HEIGHTS")

    def test_the_letters_stand_evenly(self):
        """The drawn edges of upright letters are one gap apart, at any stretch."""
        faces = serifs.word(Line((0.0, 0.0), 0.0), "HEIGHTS", (0, 5), (0, 1), (0.02, 0.06))
        spans = sorted(bounds(p)[0] for p in islands(faces))
        merged = [spans[0]]
        for a, b in spans[1:]:
            if a < merged[-1][1]:
                merged[-1] = (merged[-1][0], max(b, merged[-1][1]))
            else:
                merged.append((a, b))
        self.assertEqual(len(merged), 7)
        gaps = [q[0] - p[1] for p, q in zip(merged, merged[1:], strict=False)]
        self.assertLess(max(gaps) - min(gaps), 0.002)

    def test_every_letter_closes(self):
        line = Line((0.0, 0.0), 0.0)
        for c in serifs.LETTERS:
            with self.subTest(c):
                faces = serifs.word(line, c, (0, 1), (0, 1), (0.02, 0.06))
                self.assertEqual(loose(faces), [])
                self.assertGreater(volume(faces), 0)


class Kit(unittest.TestCase):
    def test_a_course_ends_past_an_outer_corner_and_in_an_inner_one(self):
        ring = [(0, 0), (4, 0), (4, 2), (2, 2), (2, 4), (0, 4)]
        self.assertAlmostEqual(courses.path(ring, [0])[0][0], -courses.PAST)
        self.assertAlmostEqual(courses.path(ring, [2])[-1][0], 2 - courses.INTO)

    def test_a_tiled_roof_round_a_corner_and_a_valley_closes(self):
        t = {"pitch": 0.4, "radius": 0.1, "low": 0.02, "out": 0.05, "reach": 0.3}
        t["cap"] = {"length": 0.45, "radius": 0.12, "high": 0.1}
        eave = [(0, -3, 0), (6, -3, 0), (6, -6, 0), (10, -6, 0), (10, 4, 0)]
        crest = [(0, -1, 1), (4, -1, 1), (4, -4, 1), (8, -4, 1), (8, 4, 1)]
        made = tiled.roof(eave[::1], crest, t, (3,))
        self.assertEqual(loose(faces_of(made)), [])


class Old(unittest.TestCase):
    RULES = [
        json.loads((SCRIPTED / area / "footprint.json").read_text())["supersede"]
        for area in ("machugaheights", "samsplaceexterior")
    ]

    def test_the_rules_are_sound(self):
        for rules, count in zip(self.RULES, (1, 2), strict=True):
            self.assertEqual(len(supersede.check_volumes(rules["volumes"])), count)

    def test_the_two_rings_hold_the_old_blocks_and_no_other_building(self):
        rings = [rules["volumes"][0]["ring"] for rules in self.RULES]
        old = json.loads((SCRIPTED / "northeast" / "ne_buildings.json").read_text())["buildings"]
        for b in old:
            outline = b.get("outline") or b.get("ring")
            inside = [any(geom.inside(r, *p[:2]) for r in rings) for p in outline]
            with self.subTest(b["name"]):
                if "Machuga" in b["name"]:
                    self.assertTrue(all(inside))
                else:
                    self.assertFalse(any(inside))

    def test_the_new_walls_stand_where_the_scan_has_them(self):
        """Corners of the halls' walls in world metres."""
        for name, corner, x, y in (
            ("gordon", (0, 0), 255.51, 671.56),
            ("mills", (0, 1), 190.27, 683.59),
        ):
            n = PLANS[name]
            at = frame(n)(n["s"][corner[0]], n["u"][corner[1]], 0)
            self.assertLess(math.dist(at[:2], (x, y)), 0.05, at)


if __name__ == "__main__":
    unittest.main()
