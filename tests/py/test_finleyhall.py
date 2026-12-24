"""Finley Hall's walls, bridge and roofs: what the photographs (2017 to 2026) and the 2023 laser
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
from facade.carved import Side  # noqa: E402
from facade.lines import frame  # noqa: E402
from finleyhall import bridge, fittings, materials, roof, walls  # noqa: E402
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

FOLDER = SCRIPTED / "finleyhall"
MODULES = {"walls": walls, "bridge": bridge, "roof": roof, "fittings": fittings}
PLANS = {n: json.loads((FOLDER / f"{n}.json").read_text())["buildings"][0] for n in MODULES}
ALL = {(n, label): (a, b) for n, m in MODULES.items() for label, a, b in m.parts(PLANS[n])}
SHELL = ALL["walls", "_walls"][0]
NORTH, SOUTH = Side(0.0, 0).line, Side(21.88, 180).line
HIDDEN = {
    ("walls", "_west_wall_south_end_UNVERIFIED"),
    ("walls", "_low_block_south_side_UNVERIFIED"),
    ("walls", "_south_foot_behind_hedges_UNVERIFIED"),
    ("fittings", "_sculpture_UNVERIFIED"),
}


def everything():
    return [f for made, _ in ALL.values() for f in faces_of(made)]


def upright(key, axis, at, parts=SHELL):
    """The faces of a material that stand in the plane where s (0) or u (1) has the value `at`."""
    return [f for f in dict(parts).get(key, []) if {round(p[axis], 3) for p in f} == {at}]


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
        for (name, label), (made, _) in ALL.items():
            with self.subTest((name, label)):
                self.assertEqual(shared_planes(faces_of(made), faces_of(made))[:4], [])

    def test_no_face_of_one_part_flickers_with_another_part(self):
        self.assertEqual(shared_planes(everything(), everything())[:4], [])

    def test_the_materials_are_those_in_use(self):
        used = {key.split()[-1] for made, _ in ALL.values() for key, faces in made if faces}
        used |= {rod[0] for _, rods in ALL.values() for rod in rods}
        self.assertEqual(used, set(materials.MATERIALS))

    def test_the_names_are_short_enough_for_blender(self):
        for name, label in ALL:
            self.assertLessEqual(len(f"SW_Finley_Hall_{name}{label}"), 63)

    def test_the_hall_stays_light(self):
        self.assertLess(sum(len(f) - 2 for f in everything()), 90000)

    def test_what_no_photograph_shows_says_so_in_its_name(self):
        self.assertEqual({key for key in ALL if key[1].endswith("_UNVERIFIED")}, HIDDEN)

    def test_walls_and_posts_stand_in_the_ground(self):
        """The ground of the quads lies between 138.23 and 138.69 along the walls."""
        for key in (("walls", "_walls"), ("bridge", "_bridge")):
            self.assertLessEqual(bounds(faces_of(ALL[key][0]))[2][0], 137.95)

    def test_the_hidden_parts_fill_their_gaps(self):
        plan = {**PLANS["walls"], "zones": []}
        full = volume(faces_of(walls.parts(plan)[0][1]), (0, 0, 138))
        held = [volume(faces_of(a), (0, 0, 138)) for (n, _), (a, _) in ALL.items() if n == "walls"]
        self.assertAlmostEqual(sum(held), full, delta=0.01)


class North(unittest.TestCase):
    """The seven bays on the quad green, as read in two photographs from the ground."""

    def test_the_piers_stand_on_one_grid(self):
        found = sorted(
            {tuple(round(v, 2) for v in bounds([f])[0]) for f in upright("concrete", 1, 0.3)}
        )
        whole = [(13.05 + 4.3 * k, 13.45 + 4.3 * k) for k in range(7)]
        for want in whole:
            self.assertTrue(
                any(abs(a - want[0]) < 0.02 and abs(b - want[1]) < 0.02 for a, b in found), want
            )

    def test_seven_bays_of_three_lights(self):
        found = [p for p in openings(SHELL, NORTH, 0.55) if p[0] > 13.1]
        tall = [p for p in found if p[3] > 145.5]
        self.assertEqual(len(tall), 21)
        for k in range(7):
            for (a0, a1), p in zip(
                ((0.09, 1.245), (1.355, 2.545), (2.655, 3.81)), tall[3 * k : 3 * k + 3], strict=True
            ):
                last = 0.05 if k == 6 else 0
                self.assertAlmostEqual(p[0], 13.45 + 4.3 * k + a0, delta=0.03)
                self.assertAlmostEqual(p[1], 13.45 + 4.3 * k + a1 - (last if a1 > 3 else 0), 1)

    def test_the_rows_of_the_windows(self):
        """Sill 140.38, bars at 141.06, 142.13, 143.47 and 144.05, head 145.67."""
        panes = upright("glass", 1, 0.49)
        low = sorted({round(bounds([f])[2][0], 1) for f in panes if bounds([f])[0][0] > 13.4})
        self.assertEqual(low, [140.5, 141.1, 143.5, 144.1])
        self.assertAlmostEqual(max(bounds([f])[2][1] for f in panes), 145.66, delta=0.03)
        panel = bounds([f for f in upright("spandrel", 1, 0.475) if bounds([f])[0][0] > 13.4])
        self.assertAlmostEqual(panel[2][0], 142.16, delta=0.03)
        self.assertAlmostEqual(panel[2][1], 143.45, delta=0.03)

    def test_every_second_bay_has_a_white_vent(self):
        found = [
            bounds(p) for p in islands(faces_of(ALL["fittings", "_vents_and_louvres"][0], "white"))
        ]
        for k in (0, 2, 4, 6):
            s = 13.45 + 4.3 * k + 1.65
            self.assertTrue(any(abs(b[0][0] - s) < 0.05 and b[2][1] > 143.1 for b in found), k)


class South(unittest.TestCase):
    def test_ten_bays_between_the_brick_ends(self):
        tall = [p for p in openings(SHELL, SOUTH, 0.95) if p[3] > 144.9]
        self.assertEqual(len(tall), 30)
        west = min(tall)  # the line runs toward -s
        self.assertAlmostEqual(-west[0], 43.12 - 0.09, delta=0.03)

    def test_the_doors_stand_on_their_sills(self):
        """The roll-up doors and the blue door reach the aprons of the ground's plan."""
        for key, s in (("shutter", (39.3, 43.0)), ("blue_door", (25.1, 25.9))):
            (s0, s1), _, (z0, z1) = bounds(faces_of(SHELL, key))
            self.assertAlmostEqual(s0, s[0], delta=0.1)
            self.assertAlmostEqual(s1, s[1], delta=0.1)
            self.assertAlmostEqual(z0, 138.61, delta=0.035)
            self.assertAlmostEqual(z1, 140.7, delta=0.06)


class Heights(unittest.TestCase):
    def test_the_roofs_of_the_scan(self):
        seen = faces_of(SHELL)
        for s, u, z in (
            (20, 7, 146.17),
            (20, 0.05, 146.28),
            (43.6, 7, 146.28),
            (20, 19, 145.33),
            (20, 21.8, 145.42),
            (43.3, 18, 145.97),
            (0.3, 18, 145.97),
            (45, 12, 145.35),
            (46.65, 12, 145.42),
        ):
            with self.subTest((s, u)):
                self.assertAlmostEqual(height(seen, s, u), z, delta=0.02)

    def test_the_machines_and_hoods_of_the_scan(self):
        seen = everything()
        for s, u, z in (
            (29.2, 8, 147.64),
            (15.3, 9.6, 147.57),
            (5.6, 5.1, 147.24),
            (35.6, 16.4, 146.56),
        ):
            self.assertAlmostEqual(height(seen, s, u), z, delta=0.05)

    def test_what_stands_on_a_roof_touches_it(self):
        deck = faces_of(SHELL)
        for piece in islands(faces_of(ALL["roof", "_machines_and_vents"][0])):
            (s0, s1), (u0, u1), (z0, _) = bounds(piece)
            self.assertLess(z0, height(deck, (s0 + s1) / 2, (u0 + u1) / 2) + 1.5)


class Bridge(unittest.TestCase):
    MADE = ALL["bridge", "_bridge"][0]

    def test_it_reaches_from_schmitt_hall_to_the_wall(self):
        """Schmitt Hall's published wall runs from u -5.71 at s 5.4 to u -5.86 at s 9.3."""
        (s0, s1), (u0, u1), _ = bounds(faces_of(self.MADE))
        self.assertLess(u0, -5.88)
        self.assertGreater(u0, -6.05)
        self.assertGreater(u1, 0.57)
        self.assertAlmostEqual(s0, 5.64, delta=0.03)
        self.assertAlmostEqual(s1, 9.1, delta=0.03)

    def test_one_walks_under_it(self):
        """Clear height 2.8 m over the pad at 138.55."""
        down = [
            f
            for f in faces_of(self.MADE)
            if len({round(p[2], 3) for p in f}) == 1 and f[0][2] < 142
        ]
        low = min(f[0][2] for f in down if f[0][2] > 139)
        self.assertAlmostEqual(low, 141.34, delta=0.03)

    def test_bands_from_below(self):
        west = {
            k: bounds([f for f in faces_of(self.MADE, k) if min(p[0] for p in f) > 8.6])[2]
            for k in ("glass",)
        }
        self.assertAlmostEqual(west["glass"][0], 142.7, delta=0.03)
        self.assertAlmostEqual(west["glass"][1], 144.77, delta=0.03)


class Doors(unittest.TestCase):
    def test_the_double_door_under_the_bridge(self):
        (s0, s1), _, (z0, z1) = bounds(faces_of(SHELL, "alloy"))
        self.assertAlmostEqual(s0, 6.12, delta=0.04)
        self.assertAlmostEqual(s1, 8.2, delta=0.04)
        self.assertAlmostEqual(z0, 138.61, delta=0.035)
        self.assertAlmostEqual(z1, 141.1, delta=0.02)

    def test_the_letters_read_from_the_left(self):
        found = sorted(
            bounds(p)[0] for p in islands(faces_of(ALL["fittings", "_letters"][0], "dark"))
        )
        self.assertEqual(len(found), 10)
        self.assertAlmostEqual(found[0][0], 6.6, delta=0.02)
        self.assertAlmostEqual(found[-1][1], 7.63, delta=0.02)


class Old(unittest.TestCase):
    RULES = json.loads((FOLDER / "footprint.json").read_text())["supersede"]

    def test_the_rules_are_sound(self):
        self.assertEqual(len(supersede.check_volumes(self.RULES["volumes"])), 2)

    def test_the_ring_takes_only_what_stood_on_this_hall(self):
        keep = re.compile(self.RULES["volumes"][1]["keep"][0])
        for name in ("Roof_vent", "el_vent_hoods", "Roof_parapet_pe_pe_calcia"):
            self.assertIsNone(keep.search(name))
        for name in (
            "Terrain_LiDAR_DTM_1m_pf",
            "SW_ground_quads_concrete_-1_0",
            "Tree_PinOak_LOD1",
            "SW_Finley_Hall_walls_walls",
            "Schmitt Hall walls",
        ):
            self.assertIsNotNone(keep.search(name))

    def test_the_ring_covers_the_hall_with_space_to_spare(self):
        ring, at = self.RULES["volumes"][1]["ring"], frame(PLANS["walls"])
        for part in ("high", "low", "block"):
            box = PLANS["walls"][part]
            for s in box["s"]:
                for u in box["u"]:
                    x, y = at(s, u, 0)[:2]
                    self.assertTrue(geom.inside(ring, x, y))
                    self.assertGreater(geom.line_distance(ring, x, y, True), 0.8)


if __name__ == "__main__":
    unittest.main()
