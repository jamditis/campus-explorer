"""Reid Hall: what the drone photographs, the photograph from the walk and the laser scans say,
checked on the finished faces, and that every part is a closed solid."""

import json
import sys
import unittest
from pathlib import Path

SCRIPTED = Path(__file__).resolve().parents[2] / "blender" / "scripted"
sys.path[:0] = [str(Path(__file__).parent), str(SCRIPTED)]

import solids  # noqa: E402
from facade import fittings, flathall, unseen  # noqa: E402
from facade.lines import Line  # noqa: E402
from reidhall import entrance, materials  # noqa: E402

MODULES = {"hall": flathall, "entrance": entrance, "yard": fittings, "roof": fittings}
FOLDER = SCRIPTED / "reidhall"
PLANS = {n: json.loads((FOLDER / f"{n}.json").read_text())["buildings"][0] for n in MODULES}
ALL = {(n, label): (a, b) for n, m in MODULES.items() for label, a, b in m.parts(PLANS[n])}
HALL = [group for key, (made, _) in ALL.items() if key[0] == "hall" for group in made]
SHELL = solids.faces_of(HALL)


class Solids(unittest.TestCase):
    def test_every_part_closes(self):
        for key, (made, _) in ALL.items():
            with self.subTest(key):
                self.assertEqual(solids.loose(solids.faces_of(made))[:3], [])

    def test_every_solid_looks_out(self):
        for key, (made, _) in ALL.items():
            for piece in solids.islands(solids.faces_of(made)):
                box = solids.bounds(piece)
                with self.subTest((key, box)):
                    self.assertGreater(solids.volume(piece, tuple(b[0] for b in box)), 0)

    def test_no_two_materials_share_a_plane(self):
        """Two faces of one material in one plane do not flicker: a post in its rail."""
        flats = [
            (key.split()[-1], ring)
            for made, _ in ALL.values()
            for key, rings in made
            for ring in rings
            if not key.startswith("round")
        ]
        every = [ring for _, ring in flats]
        found = set(solids.shared_planes(every, every))
        for key in {k for k, _ in flats}:
            found -= set(solids.shared_planes([r for k, r in flats if k == key], every))
        self.assertEqual(sorted(found)[:4], [])

    def test_the_materials_are_those_in_use(self):
        used = {key.split()[-1] for made, _ in ALL.values() for key, faces in made if faces}
        used |= {rod[0] for _, rods in ALL.values() for rod in rods}
        self.assertEqual(used, set(materials.MATERIALS))

    def test_the_names_are_short_enough_for_blender(self):
        for name, label in ALL:
            self.assertLessEqual(len(f"SW_Reid_Hall_{name}{label}"), 63)

    def test_the_hall_stays_light(self):
        every = [f for made, _ in ALL.values() for f in solids.faces_of(made)]
        self.assertLess(sum(len(f) - 2 for f in every), 30000)

    def test_each_unseen_zone_becomes_an_object_that_says_so(self):
        for name, module in MODULES.items():
            parts, zones = module.parts(PLANS[name]), PLANS[name].get("unseen", [])
            apart = unseen.apart(parts, zones)
            with self.subTest(name):
                labels = {label for label, _, _ in apart}
                self.assertLessEqual({f"_{z['name']}_UNVERIFIED" for z in zones}, labels)
                self.assertEqual(len(labels), len(apart))
                for label in labels:
                    self.assertLessEqual(len(f"SW_Reid_Hall_{name}{label}_1_4"), 63)
                before, after = (
                    sorted(
                        str(f) for _, pieces, rods in p for f in [*solids.faces_of(pieces), *rods]
                    )
                    for p in (parts, apart)
                )
                self.assertEqual(before, after)

    def test_what_no_photograph_shows_says_so_in_its_name(self):
        self.assertEqual(
            {key for key in ALL if key[1].endswith("_UNVERIFIED")},
            {
                ("hall", "_south_ribbon_UNVERIFIED"),
                ("hall", "_east_door_UNVERIFIED"),
                ("yard", "_low_passage_UNVERIFIED"),
                ("yard", "_yard_canopy_UNVERIFIED"),
                ("roof", "_terrace_machines_UNVERIFIED"),
            },
        )

    def test_the_walls_stand_in_the_ground(self):
        """The lowest ground beside the hall is 136.47 m, at its north-east corner."""
        self.assertAlmostEqual(solids.bounds(SHELL)[2][0], 136.0)


class Heights(unittest.TestCase):
    """Flat places against the scans of 2017 and 2023 (5 cm)."""

    def test_the_roofs(self):
        for s, u, z in (
            (20, 16, 157.08),
            (40, 25, 157.08),
            (25, 10, 157.08),
            (-8, 20, 142.95),
            (5, 7, 151.6),
            (46, 7, 151.65),
            (49, 25, 153.3),
            (4, 2, 154.76),
            (45, 3, 154.75),
            (42, -3, 151.5),
        ):
            with self.subTest((s, u)):
                self.assertAlmostEqual(solids.height(SHELL, s, u), z, delta=0.02)

    def test_the_rims(self):
        for s, u, z in (
            (20, 26.7, 157.46),
            (-4.3, 9, 152.8),
            (-10.1, 20, 144.2),
            (53.4, 8, 152.8),
            (53.6, 18, 153.72),
        ):
            with self.subTest((s, u)):
                self.assertAlmostEqual(solids.height(SHELL, s, u), z, delta=0.02)

    def test_the_four_stacks(self):
        made = solids.faces_of(ALL["roof", "_main"][0], "stack")
        caps = [b for b in map(solids.bounds, solids.islands(made)) if b[2][1] > 161.9]
        middles = sorted(round(sum(s) / 2, 2) for s, _, _ in caps)
        self.assertEqual(middles, [21.4, 23.16, 27.05, 28.77])
        for s, _, _ in caps:
            self.assertAlmostEqual(s[1] - s[0], 1.58, delta=0.05)

    def test_the_slope_of_the_greenhouse(self):
        made = solids.faces_of(ALL["roof", "_greenhouse"][0], "pane")
        for u, z in ((4.5, 155.22), (8.6, 156.26)):
            self.assertAlmostEqual(solids.height(made, 25, u), z, delta=0.05)


class Fronts(unittest.TestCase):
    """Edges read in the photographs (one pixel is 2 to 6 cm)."""

    def panes(self, face, heading, low, high):
        """Windows of a wall by the places along the frame that they cover."""
        line = Line((face, 0.0) if heading % 180 else (0.0, face), heading)
        turn = 1 if heading < 180 else -1
        for a0, a1, z0, z1, _ in solids.openings(HALL, line):
            if low < z0 and z1 < high:
                yield (*sorted((turn * a0, turn * a1)), z0, z1)

    def test_the_north_front(self):
        for z, count in (((148.3, 149.9), 6), ((144.1, 145.7), 8), ((152.9, 154.0), 2)):
            self.assertEqual(len(list(self.panes(26.9, 180, *z))), count)

    def test_the_ribbon_runs_on_in_both_walls(self):
        ribbon = [*self.panes(26.9, 180, 138.9, 140.6), *self.panes(27.1, 180, 138.9, 140.6)]
        self.assertAlmostEqual(min(p[0] for p in ribbon if p[0] > 2), 3.95, delta=0.08)
        self.assertAlmostEqual(max(p[1] for p in ribbon), 45.0, delta=0.08)

    def test_five_windows_high_in_the_east_side(self):
        made = [round(sum(p[:2]) / 2, 1) for p in self.panes(53.55, 90, 148.2, 149.9)]
        self.assertEqual(made, [6.1, 9.4, 12.7, 18.0, 20.7])

    def test_the_west_wing_stands_over_the_entrance(self):
        soffit = solids.bounds(solids.faces_of(HALL, "soffit"))
        self.assertAlmostEqual(soffit[2][1], 141.88, delta=0.06)

    def test_the_door_stands_on_its_floor(self):
        """A step of more than 2 cm would stop a wheelchair."""
        floor = solids.faces_of(ALL["entrance", "_west_floor"][0])
        door = solids.bounds(solids.faces_of(ALL["entrance", "_west"][0], "door"))
        self.assertAlmostEqual(solids.height(floor, -4.1, 9.5), 137.9, delta=0.005)
        self.assertAlmostEqual(door[2][0], 137.92, delta=0.02)

    def test_the_year(self):
        s, u, z = solids.bounds(solids.faces_of(ALL["entrance", "_year_stone"][0], "letter"))
        self.assertAlmostEqual(z[1] - z[0], 0.21, delta=0.02)
        self.assertLess(s[0], -10.33)
        self.assertGreater(u[0], 16.2)

    def test_the_link_meets_richardson_hall(self):
        """That hall's own piece of the link ends at 5.8 m south of this frame's axis."""
        self.assertAlmostEqual(solids.bounds(SHELL)[1][0], -5.8, delta=0.005)


if __name__ == "__main__":
    unittest.main()
