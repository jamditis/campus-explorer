"""Speech Building with the L. Howard Fox Studio Theatre: what four drone photographs, two from the
walk and the scans say, checked on the finished faces, and that every part is a closed solid."""

import json
import sys
import unittest
from pathlib import Path

SCRIPTED = Path(__file__).resolve().parents[2] / "blender" / "scripted"
sys.path[:0] = [str(Path(__file__).parent), str(SCRIPTED)]

import solids  # noqa: E402
from facade import fittings, flathall, unseen  # noqa: E402
from facade.lines import Line  # noqa: E402
from speechbuilding import entrance, letters, materials  # noqa: E402

MODULES = {"hall": flathall, "entrance": entrance, "yard": fittings, "roof": fittings}
FOLDER = SCRIPTED / "speechbuilding"
PLANS = {n: json.loads((FOLDER / f"{n}.json").read_text())["buildings"][0] for n in MODULES}
ALL = {(n, label): (a, b) for n, m in MODULES.items() for label, a, b in m.parts(PLANS[n])}
HALL = [group for key, (made, _) in ALL.items() if key[0] == "hall" for group in made]
SHELL = solids.faces_of(HALL)
YARD = [group for key, (made, _) in ALL.items() if key[0] == "yard" for group in made]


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
        """Two faces of one material in one plane do not flicker: a letter's strokes."""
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
            self.assertLessEqual(len(f"SW_Speech_Building_{name}{label}"), 63)

    def test_the_building_stays_light(self):
        every = [f for made, _ in ALL.values() for f in solids.faces_of(made)]
        self.assertLess(sum(len(f) - 2 for f in every), 15000)

    def test_what_no_photograph_shows_says_so_in_its_name(self):
        self.assertEqual(
            {key for key in ALL if key[1].endswith("_UNVERIFIED")},
            {
                ("hall", "_south_door_UNVERIFIED"),
                ("hall", "_vestibule_door_UNVERIFIED"),
                ("yard", "_platform_posts_UNVERIFIED"),
                ("yard", "_vestibule_step_UNVERIFIED"),
            },
        )

    def test_each_unseen_zone_becomes_an_object_that_says_so(self):
        for name, module in MODULES.items():
            parts, zones = module.parts(PLANS[name]), PLANS[name].get("unseen", [])
            apart = unseen.apart(parts, zones)
            with self.subTest(name):
                labels = {label for label, _, _ in apart}
                self.assertLessEqual({f"_{z['name']}_UNVERIFIED" for z in zones}, labels)
                self.assertEqual(len(labels), len(apart))
                for label in labels:
                    self.assertLessEqual(len(f"SW_Speech_Building_{name}{label}_1_4"), 63)
                before, after = (
                    sorted(
                        str(f) for _, pieces, rods in p for f in [*solids.faces_of(pieces), *rods]
                    )
                    for p in (parts, apart)
                )
                self.assertEqual(before, after)

    def test_the_walls_stand_in_the_ground(self):
        """The lowest ground beside each side by the scan of 2023, and 0.4 m more."""
        for (s, u), ground in {(34.9, 10): 135.3, (30, -5): 135.5, (5, 5): 137.4}.items():
            with self.subTest((s, u)):
                upside = [[(x, y, -z) for x, y, z in f] for f in SHELL]
                self.assertGreaterEqual(solids.height(upside, s, u), 0.4 - ground)


class Shape(unittest.TestCase):
    """Flat places and outlines against the scans of 2017 and 2023 (5 cm)."""

    def test_the_roofs(self):
        for s, u, z in (
            (5, 15, 143.05),
            (24, 10, 145.92),
            (30, -5, 145.31),
            (11, 21, 142.7),
            (14.5, 20, 144.0),
            (17, 20, 140.79),
        ):
            with self.subTest((s, u)):
                self.assertAlmostEqual(solids.height(SHELL, s, u), z, delta=0.02)

    def test_the_outline(self):
        s, u, z = solids.bounds(SHELL)
        self.assertAlmostEqual(s[0], -2.95, delta=0.05)
        self.assertAlmostEqual(s[1], 35.5, delta=0.05)
        self.assertAlmostEqual(u[1], 22.6, delta=0.05)
        self.assertAlmostEqual(z[1], 146.15, delta=0.03)

    def test_the_link_runs_into_the_annex_of_life_hall(self):
        """Its north wall runs from (24.62, -9.84) to (35.43, -8.04) in this frame."""
        self.assertLess(solids.bounds(SHELL)[1][0], -9.9)
        self.assertAlmostEqual(solids.height(SHELL, 28, -7.9), 145.31, delta=0.02)


class Fronts(unittest.TestCase):
    """Edges read in the photographs (one pixel is 1 to 6 cm)."""

    def holes(self, face, heading, low, high, *what):
        """Panes of a wall one above the other as one: [(from, to, foot, head)] along the frame."""
        line, made = Line((face, 0.0) if heading % 180 else (0.0, face), heading), {}
        turn = 1 if heading < 180 else -1
        for a0, a1, z0, z1, _ in solids.openings(HALL, line, what=what or ("glass",)):
            if low < z0 and z1 < high:
                made.setdefault(tuple(sorted((turn * a0, turn * a1))), []).extend((z0, z1))
        return sorted((*a, min(z), max(z)) for a, z in made.items())

    def test_six_windows_and_a_door_in_the_east_side(self):
        made = [(p[0] + p[1]) / 2 for p in self.holes(35.33, 90, 135.3, 137.8, "glass", "pale")]
        want = (2.82, 5.1, 7.38, 9.8, 12.1, 14.5, 16.85)
        for got, at in zip(sorted(set(round(m, 2) for m in made)), want, strict=True):
            self.assertAlmostEqual(got, at, delta=0.05)

    def test_the_doors_of_the_platform(self):
        made = self.holes(18.52, 180, 139.5, 142.1, "black")
        for place, want in ((made[0][0], 26.72), (made[0][1], 27.57), (made[-1][1], 33.75)):
            self.assertAlmostEqual(place, want, delta=0.06)

    def test_the_name_over_the_entrance(self):
        made = solids.faces_of(
            ALL["entrance", next(k for n, k in ALL if n == "entrance")][0], "letter"
        )
        s, u, z = solids.bounds(made)
        self.assertAlmostEqual(u[0], 8.76, delta=0.03)
        self.assertAlmostEqual(u[1], 11.22, delta=0.03)
        self.assertGreater(z[0], 142.15)
        self.assertLess(z[1], 142.9)

    def test_every_letter_has_a_shape(self):
        for line in PLANS["entrance"]["lines"]:
            for c in set(line["text"]) - {" "}:
                self.assertTrue(letters.shape(c), c)

    def test_the_entrance_has_no_step_at_its_leaves(self):
        """A step of more than 2 cm would stop a wheelchair."""
        below = [f for f in SHELL if max(z for *_, z in f) < 139]
        self.assertAlmostEqual(solids.height(below, -2.75, 10), 137.6, delta=0.005)
        leaf = [f for f in solids.faces_of(HALL, "white") if min(z for *_, z in f) > 137.5]
        self.assertAlmostEqual(solids.bounds(leaf)[2][0], 137.61, delta=0.015)


class Steps(unittest.TestCase):
    def test_the_platform_steps_go_down_to_the_drive(self):
        """Seven risers from the floor at 139.61 to the drive at 138.4, falling to the north."""
        made = solids.faces_of(YARD, "old_concrete")
        at = [solids.height(made, 27.2, 19.95 + 0.25 * i) for i in range(6)]
        self.assertEqual(at, sorted(at, reverse=True))
        self.assertAlmostEqual(139.61 - at[0], 0.174, delta=0.01)
        self.assertAlmostEqual(at[-1], 138.39 + 0.174, delta=0.01)

    def test_the_south_steps_end_at_the_door(self):
        made = solids.faces_of(YARD, "stone")
        self.assertAlmostEqual(solids.height(made, 7.7, -0.3), 138.68, delta=0.01)


if __name__ == "__main__":
    unittest.main()
