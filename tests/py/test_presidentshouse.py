"""The President's House and its garage from outside: what the 2017 laser scan says, checked on the
finished faces, and that every part is a closed solid."""

import json
import sys
import unittest
from pathlib import Path

SCRIPTED = Path(__file__).resolve().parents[2] / "blender" / "scripted"
sys.path[:0] = [str(Path(__file__).parent), str(SCRIPTED)]

from facade import unseen  # noqa: E402
from flicker import flickering  # noqa: E402
from presidentshouse import garage, house, materials  # noqa: E402
from solids import (  # noqa: E402
    bounds,
    faces_of,
    height,
    islands,
    loose,
    middle,
    volume,
)

FOLDER = SCRIPTED / "presidentshouse"
MODULES = {"house": house, "garage": garage}
PLANS = {n: json.loads((FOLDER / f"{n}.json").read_text())["buildings"][0] for n in MODULES}
ALL = {(n, label): (a, b) for n, m in MODULES.items() for label, a, b in m.parts(PLANS[n])}

GARAGE = {key: made for key, made in ALL.items() if key[0] == "garage"}


class Solids(unittest.TestCase):
    def test_every_part_closes(self):
        for key, (made, _) in ALL.items():
            with self.subTest(key):
                self.assertEqual(loose(faces_of(made))[:3], [])

    def test_every_solid_looks_out(self):
        for key, (made, _) in ALL.items():
            for piece in islands(faces_of(made)):
                with self.subTest((key, bounds(piece))):
                    self.assertGreater(volume(piece, middle(piece)), 0)

    def test_no_two_faces_in_view_share_a_plane(self):
        for name in MODULES:  # each has a frame of its own
            seen = [f for (n, _), (made, _) in ALL.items() if n == name for f in faces_of(made)]
            self.assertEqual(flickering(seen)[:6], [])

    def test_the_materials_are_those_in_use(self):
        used = {key.split()[-1] for made, _ in ALL.values() for key, faces in made if faces}
        self.assertEqual(used, set(materials.MATERIALS))

    def test_the_names_are_short_enough_for_blender(self):
        for name, label in ALL:
            self.assertLessEqual(len(f"SW_Presidents_House_{name}{label}"), 63)

    def test_only_what_the_scan_shows_is_sure(self):
        sure = {name + label for name, label in ALL if not label.endswith("_UNVERIFIED")}
        self.assertEqual(sure, {"house_roof", "house_chimney", "house_west_landing", "garage_roof"})

    def test_each_unseen_zone_becomes_an_object_that_says_so(self):
        for name, module in MODULES.items():
            parts, zones = module.parts(PLANS[name]), PLANS[name].get("unseen", [])
            apart = unseen.apart(parts, zones)
            with self.subTest(name):
                labels = {label for label, _, _ in apart}
                self.assertLessEqual({f"_{z['name']}_UNVERIFIED" for z in zones}, labels)
                self.assertEqual(len(labels), len(apart))
                for label in labels:
                    self.assertLessEqual(len(f"SW_Presidents_House_{name}{label}_1_4"), 63)
                before, after = (
                    sorted(str(f) for _, pieces, rods in p for f in [*faces_of(pieces), *rods])
                    for p in (parts, apart)
                )
                self.assertEqual(before, after)

    def test_only_the_walls_that_a_source_shows_have_windows(self):
        panes = [p for k, f in ALL["house", "_windows_UNVERIFIED"][0] if k == "glass" for p in [f]]
        places = {round(bounds(p)[1][0]) for p in islands(panes[0])}
        self.assertEqual(places, {0, 10})  # the west gable and the east wall
        self.assertNotIn("glass", {k for made, _ in GARAGE.values() for k, _ in made})

    def test_both_stay_light(self):
        self.assertLess(sum(len(f) - 2 for made, _ in ALL.values() for f in faces_of(made)), 3000)


class House(unittest.TestCase):
    ROOF = faces_of(ALL["house", "_roof"][0])

    def test_the_slopes_lie_on_the_scan(self):
        for s, u, z in (
            (5.0, 3.735, 132.70),
            (5.0, 1.0, 129.34),
            (13.0, 5.5, 130.56),
            (9.267, 8.0, 132.69),
            (11.267, 8.5, 130.63),
            (2.0, 6.0, 131.03),
            (2.0, 10.0, 125.61),
            (11.0, 12.0, 125.44),
            (-2.0, 6.144, 129.735),
            (-2.0, 4.144, 127.29),
            (2.4, 0.2, 129.8),
            (11.4, 0.2, 129.8),
        ):
            self.assertAlmostEqual(height(self.ROOF, s, u), z, delta=0.05, msg=(s, u))

    def test_the_chimney(self):
        s, u, z = bounds(faces_of(ALL["house", "_chimney"][0]))
        self.assertAlmostEqual(z[1], 133.8, delta=0.02)
        self.assertAlmostEqual(sum(s) / 2, 0.15, delta=0.03)

    def test_the_landing_and_the_edges_under_the_east_eave(self):
        """Returns of the scan: level stone between the west rooms, three edges on the east wall."""
        stone = faces_of(ALL["house", "_west_landing"][0])
        for s, u in ((4.96, 10.6), (6.77, 10.78), (8.04, 11.15), (6.89, 11.4)):
            self.assertAlmostEqual(height(stone, s, u), 122.82, delta=0.03)
        trim = faces_of(ALL["house", "_windows_UNVERIFIED"][0])
        for s in (2.3, 10.33, 11.19, 11.86, 12.61):
            self.assertAlmostEqual(height(trim, s, -0.04), 125.23, delta=0.03)
        hood = faces_of(ALL["house", "_hood_UNVERIFIED"][0])
        for s, u in ((5.61, -0.67), (6.27, -0.52), (7.71, -0.68), (8.41, -0.49)):
            self.assertAlmostEqual(height(hood, s, u), 125.57, delta=0.04)

    def test_no_wall_comes_out_of_a_roof(self):
        walls = faces_of(ALL["house", "_walls_UNVERIFIED"][0])
        for i in range(-34, 141, 3):
            for j in range(0, 127, 3):
                s, u = i / 10 + 0.013, j / 10 + 0.017
                top, cover = height(walls, s, u), height(self.ROOF, s, u)
                if top is not None:
                    self.assertIsNotNone(cover, (s, u))
                    self.assertGreater(cover, top, (s, u))

    def test_the_walls_stand_in_the_ground(self):
        """The ground beside the house runs from 121.05 to 122.8 m, before the garage from 122.6."""
        for name, low in (("house", 120.9), ("garage", 122.2)):
            walls = faces_of(ALL[name, "_walls_UNVERIFIED"][0])
            self.assertLessEqual(bounds(walls)[2][0], low)


class Garage(unittest.TestCase):
    def test_the_roof_lies_on_the_scan(self):
        skin = faces_of(ALL["garage", "_roof"][0])
        for s, u, z in ((3.0, 3.895, 127.46), (3.0, 1.0, 126.03), (3.0, 7.0, 125.92)):
            self.assertAlmostEqual(height(skin, s, u), z, delta=0.03)


if __name__ == "__main__":
    unittest.main()
