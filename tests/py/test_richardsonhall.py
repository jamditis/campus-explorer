"""Richardson Hall: what the drone photographs, the 2020 ortho photograph and the 2017 laser scan
say, checked on the finished faces, and that every part is a closed solid."""

import json
import sys
import unittest
from pathlib import Path

SCRIPTED = Path(__file__).resolve().parents[2] / "blender" / "scripted"
sys.path[:0] = [str(Path(__file__).parent), str(SCRIPTED)]

from facade.lines import Line  # noqa: E402
from richardsonhall import ground, hall, materials, roof, towers  # noqa: E402
from solids import (  # noqa: E402
    bounds,
    faces_of,
    height,
    islands,
    loose,
    openings,
    shared_planes,
    volume,
    within,
)

FOLDER = SCRIPTED / "richardsonhall"
MODULES = {"hall": hall, "towers": towers, "ground": ground, "roof": roof}
PLANS = {n: json.loads((FOLDER / f"{n}.json").read_text())["buildings"][0] for n in MODULES}
ALL = {(n, label): (a, b) for n, m in MODULES.items() for label, a, b in m.parts(PLANS[n])}
EVERY = [f for made, _ in ALL.values() for f in faces_of(made)]
BODY = [f for key, (made, _) in ALL.items() if key[0] in ("hall", "towers") for f in faces_of(made)]
WALLS = [group for key, (made, _) in ALL.items() if key[0] in ("hall", "towers") for group in made]
MID_S, MID_U = 24.24, 24.575


def met(line, a, z):
    """What a level ray through the line at place `a` meets first: (material, how far behind)."""
    best = None
    for key, faces in WALLS:
        for face in faces:
            seen = [(*line.reach(p[:2]), p[2]) for p in face]
            far = seen[0][1]
            if far < 0 or any(abs(p[1] - far) > 0.001 for p in seen) or (best and far >= best[1]):
                continue
            if within(a, z, seen, 0, 2):
                best = key, far
    return best


class Solids(unittest.TestCase):
    def test_every_part_closes(self):
        for key, (made, _) in ALL.items():
            with self.subTest(key):
                self.assertEqual(loose(faces_of(made))[:3], [])

    def test_every_solid_looks_out(self):
        for key, (made, _) in ALL.items():
            for piece in islands(faces_of(made)):
                box = bounds(piece)
                with self.subTest((key, box)):
                    self.assertGreater(volume(piece, tuple(b[0] for b in box)), 0)

    def test_no_two_faces_in_view_share_a_plane(self):
        self.assertEqual(shared_planes(EVERY, EVERY)[:6], [])

    def test_the_materials_are_those_in_use(self):
        used = {key.split()[-1] for made, _ in ALL.values() for key, faces in made if faces}
        used |= {rod[0] for _, rods in ALL.values() for rod in rods}
        self.assertEqual(used, set(materials.MATERIALS))

    def test_the_names_are_short_enough_for_blender(self):
        for name, label in ALL:
            self.assertLessEqual(len(f"SW_Richardson_Hall_{name}{label}"), 63)

    def test_the_hall_stays_light(self):
        self.assertLess(sum(len(f) - 2 for f in EVERY), 60000)

    def test_what_no_photograph_shows_says_so_in_its_name(self):
        hidden = {key for key in ALL if key[1].endswith("_UNVERIFIED")}
        self.assertEqual(
            hidden,
            {
                ("hall", "_north_front_UNVERIFIED"),
                ("hall", "_west_lower_front_UNVERIFIED"),
                ("towers", "_north_west_UNVERIFIED"),
                ("ground", "_porch_floor_UNVERIFIED"),
                ("ground", "_link_to_Reid_Hall_UNVERIFIED"),
                ("roof", "_north_machines_UNVERIFIED"),
            },
        )

    def test_the_walls_stand_in_the_ground(self):
        """The lowest ground beside the hall is 136.9 m."""
        for key in ALL:
            if key[0] in ("hall", "towers"):
                self.assertLessEqual(bounds(faces_of(ALL[key][0]))[2][0], 136.5)


class Heights(unittest.TestCase):
    """Flat places against the scan of 2017 (5 cm)."""

    def test_the_roof_and_its_edge(self):
        for s, u in ((12, 30), (25, 8), (47, 20), (1, 30), (24, 47)):
            self.assertAlmostEqual(height(BODY, s, u), 151.55, delta=0.02)
        for s, u in ((-0.33, 20), (48.8, 30), (24, 0.05), (24, 49.1)):
            self.assertAlmostEqual(height(BODY, s, u), 152.25, delta=0.02)

    def test_the_link_meets_reid_halls_piece(self):
        """Roof and rim as in the scan of 2023: the rim is high up to 2.4 m from the joint."""
        link = faces_of(ALL["ground", "_link_to_Reid_Hall_UNVERIFIED"][0])
        reid = json.loads((SCRIPTED / "reidhall" / "hall.json").read_text())["buildings"][0]
        there = next(b for b in reid["blocks"] if b.get("why", "").startswith("link to Rich"))
        self.assertAlmostEqual(height(link, 39.3, 51.5), there["roof"], delta=0.01)
        self.assertAlmostEqual(height(link, 37.9, 51.5), there["z"][1], delta=0.04)
        self.assertAlmostEqual(height(link, 40.8, 49.5), 152.8, delta=0.04)
        self.assertAlmostEqual(height(link, 37.9, 48.0), 151.6, delta=0.03)

    def test_the_four_towers(self):
        for s in (4.9, 43.6):
            for u in (3.2, 46.0):
                self.assertAlmostEqual(height(BODY, s, u), 157.03, delta=0.02)
        for s, u in ((2.25, 3), (46.2, -1.45), (7.55, 50.6), (40.9, 45)):
            self.assertAlmostEqual(height(BODY, s, u), 157.18, delta=0.02)

    def test_the_old_box_and_vents_are_gone(self):
        """The old model had a box of 10 by 5 m on the roof; the ortho of 2020 shows none."""
        for s in range(10, 40, 2):
            for u in range(27, 34, 2):
                self.assertLess(height(EVERY, s, u), 153.2)

    def test_the_machines_on_the_roof(self):
        made = faces_of(ALL["roof", ""][0])
        for s, u, z in (
            (18.02, 19.8, 153.1),
            (30.12, 19.8, 153.25),
            (28.7, 11.3, 153.08),
            (4.45, 39.7, 152.84),
        ):
            self.assertAlmostEqual(height(made, s, u), z, delta=0.06)


class Fronts(unittest.TestCase):
    """Windows read in the drone photographs (one pixel is 3 to 10 cm)."""

    def slits(self, line, low, high):
        glass = openings(WALLS, line, 0.6, ("glass",))
        return [p for p in glass if low < p[2] and p[3] < high and p[1] - p[0] < 0.7]

    def test_thirteen_slits_in_the_top_storey_of_the_long_sides(self):
        for line in (Line((48.66, 0.0), 90), Line((-0.18, 2 * MID_U), 270)):
            row = self.slits(line, 146.9, 150.4)
            self.assertEqual(len(row), 13)
            mids = sorted((a + b) / 2 for a, b, *_ in row)
            for i, a in enumerate(mids):
                self.assertAlmostEqual(a, MID_U + (i - 6) * 3.055, delta=0.03)

    def test_eleven_below_them(self):
        self.assertEqual(len(self.slits(Line((48.86, 0.0), 90), 142.6, 146.1)), 11)

    def test_nine_over_the_entrance(self):
        row = self.slits(Line((0.0, 0.2), 0), 146.9, 151.0)
        self.assertEqual(len(row), 9)
        self.assertAlmostEqual(min(p[0] + p[1] for p in row) / 2, MID_S - 4 * 3.055, delta=0.05)

    def test_the_pale_base_of_the_east_wall(self):
        """Its upper edge lies at 138.92 m in the photographs, between brick piers."""
        line = Line((49.2, 0.0), 90)
        for key, a, z in (("white", 24, 138.8), ("brick", 24, 139.05)):
            self.assertEqual(met(line, a, z)[0], key)
        self.assertEqual(met(line, MID_U + 4.6, 138.0)[0], "brick")

    def test_the_tower_panel_reaches_the_ground(self):
        """Depths from the edges of shadows: panel 0.57 m, the brick recess beside it 1.63 m."""
        line = Line((47.0, 0.0), 90)
        for a, z, key, deep in (
            (3.5, 137.5, "white", 0.57),
            (3.5, 149.0, "white", 0.57),
            (7.2, 140.0, "brick", 1.63),
            (7.2, 138.5, "white", 1.63),
            (3.5, 150.0, "white", 0.0),
        ):
            what, far = met(line, a, z)
            self.assertEqual(what, key)
            self.assertAlmostEqual(far, 47.0 - 46.28 + deep, delta=0.02)

    def test_the_windows_and_the_glass_front_of_the_porch(self):
        glass = openings(WALLS, Line((0.0, 1.0), 0), 6.0, ("glass",))
        low = [p for p in glass if p[3] < 142.5]
        for a0, a1, z0, z1 in (
            (13.92, 15.22, 139.53, 140.29),
            (17.5, 19.2, 138.55, 139.9),
            (33.12, 34.42, 139.53, 140.29),
        ):
            self.assertTrue(any(a0 < p[0] and p[1] < a1 and z0 < p[2] and p[3] < z1 for p in low))

    def test_the_block_of_the_loading_dock(self):
        dock = faces_of(ALL["ground", "_loading_dock"][0])
        self.assertAlmostEqual(height(dock, 49, 31.5), 138.31, delta=0.03)
        self.assertAlmostEqual(bounds(dock)[0][1], 49.45, delta=0.05)

    def test_the_name(self):
        letters = dict(ALL["ground", "_entrance"][0])["letter"]
        s, u, z = bounds([f for f in letters if bounds([f])[0][0] > 22.4])
        self.assertAlmostEqual(s[0], 22.62, delta=0.02)
        self.assertAlmostEqual(s[1], 25.52, delta=0.02)
        self.assertAlmostEqual(z[1] - z[0], 0.22, delta=0.02)
        self.assertLess(u[0], 0.32)

    def test_the_doors_stand_on_the_porch_floor(self):
        """A step of more than 2 cm would stop a wheelchair."""
        floor = faces_of(ALL["ground", "_porch_floor_UNVERIFIED"][0])
        for s in (21.1, 27.3):
            self.assertAlmostEqual(height(floor, s, 5.5), 137.67, delta=0.005)
        red = [f for key, made in ALL["hall", ""][0] if key == "red" for f in made]
        self.assertAlmostEqual(bounds(red)[2][0], 137.67, delta=0.02)


if __name__ == "__main__":
    unittest.main()
