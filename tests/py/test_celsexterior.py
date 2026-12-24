"""The Center for Environmental and Life Sciences outside: what the airborne scans (2017, 2023) and
the photographs whose cameras were solved say, checked on the finished faces; and that every part
closes. The frame's s runs along the long side to the north-north-east, u to the west."""

import json
import math
import sys
import unittest
from pathlib import Path

SCRIPTED = Path(__file__).resolve().parents[2] / "blender" / "scripted"
sys.path[:0] = [str(Path(__file__).parent), str(SCRIPTED)]

from celsexterior import gables, materials, porches, roof, terrace, walls  # noqa: E402
from facade import fittings, unseen  # noqa: E402
from facade.lines import Line  # noqa: E402
from solids import (  # noqa: E402
    bounds,
    faces_of,
    islands,
    loose,
    middle,
    openings,
    shared_planes,
    volume,
)

FOLDER = SCRIPTED / "celsexterior"
MODULES = {
    "walls": walls,
    "gables": gables,
    "roof": roof,
    "rooftop": fittings,
    "terrace": terrace,
    "porches": porches,
}
PLANS = {n: json.loads((FOLDER / f"{n}.json").read_text())["buildings"][0] for n in MODULES}
ALL = {(n, label): (a, b) for n, m in MODULES.items() for label, a, b in m.parts(PLANS[n])}

GROUND = 137.0  # the lowest ground beside the building
WEST = Line((52.91, 0.48), 180)  # `a` runs from the north corner to the south one
SOUTH = Line((-2.3, -12.0), 270)
EAST = Line((-2.3, -26.66), 0)


def of(name, label, *keys):
    return faces_of(ALL[name, label][0], *keys)


def rows(name, label, line, wide=(0.5, 2.0)):
    """The windows on a wall as {foot: [middle, ...]}; two lights beside a post are one window."""
    lights = {}
    for a0, a1, z0, _, _ in openings(ALL[name, label][0], line):
        lights.setdefault(round(z0, 1), []).append([a0, a1])
    found = {}
    for foot, spans in lights.items():
        whole = []
        for a0, a1 in sorted(spans):
            if whole and a0 - whole[-1][1] < 0.15:
                whole[-1][1] = a1
            else:
                whole.append([a0, a1])
        found[foot] = [round((a + b) / 2, 2) for a, b in whole if wide[0] < b - a < wide[1]]
    return found


class Solids(unittest.TestCase):
    def test_every_part_closes_and_looks_out(self):
        for key, (parts, _) in ALL.items():
            with self.subTest(key):
                self.assertEqual(loose(faces_of(parts))[:3], [])
                for piece in islands(faces_of(parts)):
                    self.assertGreater(volume(piece, middle(piece)), 0, bounds(piece))

    def test_no_two_faces_in_view_share_a_plane(self):
        whole = [f for parts, _ in ALL.values() for f in faces_of(parts)]
        flat = [f for f in whole if max(p[2] for p in f) > GROUND]
        self.assertEqual(shared_planes(flat, whole)[:20], [])

    def test_the_materials_are_those_in_use(self):
        used = {key.split()[-1] for parts, _ in ALL.values() for key, faces in parts if faces}
        used |= {rod[0] for _, rods in ALL.values() for rod in rods}
        self.assertEqual(used, set(materials.MATERIALS))

    def test_the_building_stays_light(self):
        rings = [f for parts, _ in ALL.values() for f in faces_of(parts)]
        rods = sum(len(rods) for _, rods in ALL.values())
        # Blender joins faces that lie in one plane; about 84,000 of them are left in the tiles
        self.assertLess(sum(len(r) - 2 for r in rings) + 12 * rods, 102_000)

    def test_what_no_photograph_shows_says_so_in_its_name(self):
        found = {
            label
            for n, m in MODULES.items()
            for label, _, _ in unseen.apart(m.parts(PLANS[n]), PLANS[n].get("unseen", []))
            if label.endswith("_UNVERIFIED")
        }
        self.assertEqual(
            found,
            {
                "_service_floor_UNVERIFIED",
                "_north_porch_door_UNVERIFIED",
                "_south_porch_floor_UNVERIFIED",
                "_north_porch_floor_UNVERIFIED",
            },
        )
        for plan in PLANS.values():
            self.assertTrue(plan["evidence"] and plan["unverified"])

    def test_the_names_are_short_enough_for_blender(self):
        for name, label in ALL:
            self.assertLessEqual(len(f"SW_CELS_{name}{label}"), 63)


class Walls(unittest.TestCase):
    def test_the_outline_is_that_of_the_scans(self):
        s, u, z = bounds(of("walls", ""))
        self.assertAlmostEqual(s[1] - s[0], 58.67, delta=0.1)
        self.assertAlmostEqual(u[1] - u[0], 43.17, delta=0.1)
        self.assertLess(z[0], GROUND - 0.39)
        self.assertAlmostEqual(z[1], 158.85, delta=0.03)

    def test_the_west_front_has_its_windows_in_four_rows(self):
        found = rows("walls", "", WEST)
        top = [a for foot, at in found.items() if abs(foot - 152.9) < 0.15 for a in at]
        at = [52.91 - s for s in (50.94, 47.46, 45.02, 34.87, 32.37, 28.27, 25.78)]
        at += [52.91 - s for s in (21.63, 19.13, 9.08, 6.62, 3.07)]
        self.assertEqual(len(top), len(at))
        for a, b in zip(sorted(top), sorted(at), strict=True):
            self.assertAlmostEqual(a, b, delta=0.03)
        low = [a for foot, at in found.items() if abs(foot - 138.3) < 0.15 for a in at]
        self.assertEqual(len(low), 10)  # none beside the entrance

    def test_the_east_wall_has_a_window_every_three_metres(self):
        top = [a for foot, at in rows("walls", "", EAST).items() if foot > 152 for a in at]
        steps = [b - a for a, b in zip(sorted(top), sorted(top)[1:], strict=False)]
        self.assertEqual(len(top), 13)
        self.assertTrue(all(3.05 < v < 3.25 for v in steps[:9]))
        self.assertAlmostEqual(steps[-1], 1.12, delta=0.05)  # the three before the terrace's end

    def test_the_entrance_is_a_deep_arch(self):
        glass = [f for f in of("walls", "", "glass") if max(p[2] for p in f) > 145]
        arch = [f for f in glass if min(p[2] for p in f) < 138]
        (s, u, z) = bounds(arch)
        self.assertAlmostEqual(sum(s) / 2, 26.98, delta=0.03)
        self.assertAlmostEqual(s[1] - s[0], 5.06, delta=0.05)
        self.assertAlmostEqual(z[1], 145.95, delta=0.05)
        self.assertAlmostEqual(u[0], 0.48 - 1.38, delta=0.03)

    def test_the_name_is_over_the_doors(self):
        letters = islands(of("walls", "_entrance_name"))
        self.assertEqual(len(letters), len("CENTERFORENVIRONMENTALANDLIFESCIENCES"))
        s, _, z = bounds(of("walls", "_entrance_name"))
        self.assertAlmostEqual(z[1], 142.26, delta=0.03)
        self.assertAlmostEqual(sum(s) / 2, 26.98, delta=0.06)

    def test_the_string_course_runs_at_one_height(self):
        band = [f for f in of("walls", "_courses", "pale") if 142 < f[0][2] < 143]
        self.assertAlmostEqual(bounds(band)[2][0], 142.45, delta=0.03)
        self.assertAlmostEqual(bounds(band)[2][1], 142.77, delta=0.03)


class Gables(unittest.TestCase):
    MIDDLES = {
        "west_bay_south": 14.1,
        "west_bay_north": 40.02,
        "south_bay": -19.35,
        "north_bay": -19.3,
    }

    def test_each_gable_rises_to_the_same_height(self):
        for name, at in self.MIDDLES.items():
            with self.subTest(name):
                stone = of("gables", f"_{name}_trim", "stone")
                s, u, z = bounds([f for f in stone if min(p[2] for p in f) > 159])
                along = s if name.startswith("west") else u
                self.assertAlmostEqual(z[1], 161.97, delta=0.03)
                self.assertAlmostEqual(sum(along) / 2, at, delta=0.02)
                self.assertAlmostEqual(
                    along[1] - along[0], 6.4 if "th_b" in name else 6.7, delta=0.1
                )

    def test_the_gable_is_a_curve_and_not_a_step(self):
        for key in ("wide", "narrow"):
            half = PLANS["gables"]["gable"][key]
            turn = [
                abs(math.atan2(r[1] - q[1], r[0] - q[0]) - math.atan2(q[1] - p[1], q[0] - p[0]))
                for p, q, r in zip(half[-9:], half[-8:], half[-7:], strict=False)
            ]
            self.assertLess(max(turn), 0.3)

    def test_the_west_bays_hang_and_the_others_stand(self):
        for name in self.MIDDLES:
            foot = bounds(of("gables", f"_{name}"))[2][0]
            self.assertAlmostEqual(foot, 142.05 if "west" in name else 136.6, delta=0.03)

    def test_three_narrow_windows_in_the_west_bays_and_two_in_the_others(self):
        for bay in PLANS["gables"]["bays"]:
            line = gables.line_of(bay)
            found = rows("gables", "_" + bay["name"], line, (0.5, 1.2))
            top = [a for foot, at in found.items() if 152.5 < foot < 153.5 for a in at]
            self.assertEqual(len(top), 3 if "west" in bay["name"] else 2)

    def test_a_tiled_hood_covers_the_top_windows_of_the_west_bays(self):
        for name in ("west_bay_south", "west_bay_north"):
            s, u, z = bounds(of("gables", f"_{name}_trim", "tile"))
            self.assertAlmostEqual(u[1], 2.32, delta=0.06)
            self.assertAlmostEqual(z[1], 156.26, delta=0.03)
            self.assertAlmostEqual(s[1] - s[0], 5.4, delta=0.1)


if __name__ == "__main__":
    unittest.main()
