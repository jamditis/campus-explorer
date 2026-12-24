"""Bond House: what the photograph of 1978 and the 2017 laser scan say, checked on the finished
faces, and that every part is a closed solid."""

import json
import sys
import unittest
from pathlib import Path

SCRIPTED = Path(__file__).resolve().parents[2] / "blender" / "scripted"
sys.path[:0] = [str(Path(__file__).parent), str(SCRIPTED)]

from bondhouse import materials, rear, roof, tower, veranda, walls  # noqa: E402
from facade import unseen  # noqa: E402
from facade.lines import Line  # noqa: E402
from flicker import flickering  # noqa: E402
from solids import (  # noqa: E402
    bounds,
    faces_of,
    height,
    islands,
    loose,
    middle,
    openings,
    volume,
)

FOLDER = SCRIPTED / "bondhouse"
MODULES = {"walls": walls, "roof": roof, "tower": tower, "veranda": veranda, "rear": rear}
PLANS = {n: json.loads((FOLDER / f"{n}.json").read_text())["buildings"][0] for n in MODULES}
ALL = {(n, label): (a, b) for n, m in MODULES.items() for label, a, b in m.parts(PLANS[n])}
SEEN = [f for made, _ in ALL.values() for f in faces_of(made)]
FRONT = Line((0.0, 0.0), 0)
SHAFT = Line((4.45, -0.73), 0)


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
        """Without the cresting, whose flat castings cross in one colour a few millimetres apart."""
        seen = [
            f for (_, name), (m, _) in ALL.items() if "cresting" not in name for f in faces_of(m)
        ]
        self.assertEqual(flickering(seen)[:6], [])

    def test_the_materials_are_those_in_use(self):
        used = {key.split()[-1] for made, _ in ALL.values() for key, faces in made if faces}
        used |= {rod[0] for _, rods in ALL.values() for rod in rods}
        self.assertEqual(used, set(materials.MATERIALS))

    def test_the_names_are_short_enough_for_blender(self):
        for name, label in ALL:
            self.assertLessEqual(len(f"SW_Bond_House_{name}{label}"), 63)

    def test_the_house_stays_light(self):
        """A rod with six sides has 20 triangles."""
        rods = sum(len(r) for _, r in ALL.values())
        self.assertLess(sum(len(f) - 2 for f in SEEN) + 20 * rods, 59500)

    def test_each_unseen_zone_becomes_an_object_that_says_so(self):
        for name, module in MODULES.items():
            parts, zones = module.parts(PLANS[name]), PLANS[name].get("unseen", [])
            apart = unseen.apart(parts, zones)
            with self.subTest(name):
                labels = {label for label, _, _ in apart}
                self.assertLessEqual({f"_{z['name']}_UNVERIFIED" for z in zones}, labels)
                self.assertEqual(len(labels), len(apart))
                for label in labels:
                    self.assertLessEqual(len(f"SW_Bond_House_{name}{label}_1_4"), 63)
                before, after = (
                    sorted(str(f) for _, pieces, rods in p for f in [*faces_of(pieces), *rods])
                    for p in (parts, apart)
                )
                self.assertEqual(before, after)

    def test_what_no_photograph_shows_says_so_in_its_name(self):
        hidden = {name + label for name, label in ALL if label.endswith("_UNVERIFIED")}
        self.assertEqual(
            hidden,
            {
                "walls_foot_UNVERIFIED",
                "walls_shutters_UNVERIFIED",
                "walls_other_sides_UNVERIFIED",
                "roof_rear_chimney_UNVERIFIED",
                "roof_other_cornices_UNVERIFIED",
                "tower_door_leaves_UNVERIFIED",
                "tower_south_dormer_UNVERIFIED",
                "tower_other_dormers_UNVERIFIED",
                "tower_iron_cresting_UNVERIFIED",
                "veranda_south_posts_UNVERIFIED",
                "veranda_floor_and_skirt_UNVERIFIED",
                "veranda_front_steps_UNVERIFIED",
                "rear_wing_walls_UNVERIFIED",
                "rear_north_bay_UNVERIFIED",
                "rear_low_porches_UNVERIFIED",
            },
        )

    def test_the_walls_stand_in_the_ground(self):
        """The ground beside the house runs from 121.5 to 122.5 m in the scan."""
        for key in (
            ("walls", "_foot_UNVERIFIED"),
            ("veranda", "_front_steps_UNVERIFIED"),
            ("veranda", "_floor_and_skirt_UNVERIFIED"),
            ("rear", "_wing_walls_UNVERIFIED"),
            ("rear", "_north_bay_UNVERIFIED"),
            ("rear", "_low_porches_UNVERIFIED"),
        ):
            self.assertLessEqual(bounds(faces_of(ALL[key][0]))[2][0], 121.1)


class Roof(unittest.TestCase):
    """Planes of the scan of 2017."""

    def test_the_slopes(self):
        skin = dict(ALL["roof", ""][0])["shingle"]
        for s, u, z in (
            (0.8, 3.36, 131.92),
            (0.8, 1.36, 130.62),
            (5.92, 5.0, 132.72),
            (3.92, 5.0, 131.45),
            (0.0, 9.33, 131.51),
            (-1.0, 7.33, 130.10),
            (1.45, 12.0, 131.10),
        ):
            self.assertAlmostEqual(height(skin, s, u), z, delta=0.03)

    def test_the_flat_roofs(self):
        made = dict(ALL["roof", ""][0])
        self.assertAlmostEqual(height(made["membrane"], 8, 10), 129.0, delta=0.05)
        self.assertAlmostEqual(height(made["lead"], 12.8, 5.4), 129.0, delta=0.05)

    def test_the_cornice_of_the_front(self):
        trim = faces_of(ALL["roof", ""][0], "trim")
        self.assertAlmostEqual(bounds(trim)[1][0], -0.56, delta=0.01)
        self.assertAlmostEqual(height(trim, 1.0, -0.5), 129.74, delta=0.02)

    def test_the_chimneys(self):
        pots = faces_of(ALL["roof", "_chimneys"][0])
        self.assertAlmostEqual(bounds(pots)[2][1], 133.5, delta=0.03)


class Front(unittest.TestCase):
    """Edges read on the photograph of 1978 laid on the front (2 to 3 cm)."""

    def test_the_windows(self):
        panes = openings(ALL["walls", "_front"][0], FRONT, 0.2)
        for a0, a1 in ((0.945, 1.745), (2.85, 3.63), (8.225, 9.02), (10.15, 10.935)):
            for z0, z1 in ((126.74, 128.41), (122.62, 125.1)):
                here = [
                    p
                    for p in panes
                    if a0 - 0.01 < p[0]
                    and p[1] < a1 + 0.01
                    and z0 - 0.01 < p[2]
                    and p[3] < z1 + 0.01
                ]
                self.assertTrue(here, (a0, z0))

    def test_the_tower(self):
        made = ALL["tower", ""][0]
        s, u, _ = bounds(dict(made)["wall"])
        self.assertAlmostEqual(s[0], 4.45, delta=0.03)
        self.assertAlmostEqual(s[1], 7.32, delta=0.03)
        self.assertAlmostEqual(u[0], -0.73, delta=0.03)
        self.assertAlmostEqual(height(dict(made)["trim"], 4.0, 0.8), 133.15, delta=0.02)
        self.assertAlmostEqual(height(dict(made)["tin"], 5.9, 0.8), 135.36, delta=0.03)

    def test_the_tower_has_two_pairs_of_windows(self):
        panes = openings(ALL["tower", ""][0], SHAFT, 0.2)
        for z0, z1 in ((129.79, 131.43), (126.8, 128.22)):
            for a0, a1 in ((0.84, 1.36), (1.57, 2.09)):
                here = [
                    p
                    for p in panes
                    if a0 - 0.02 < p[0]
                    and p[1] < a1 + 0.02
                    and z0 - 0.02 < p[2]
                    and p[3] < z1 + 0.02
                ]
                self.assertTrue(here, (a0, z0))

    def test_the_door(self):
        s, u, z = bounds(faces_of(ALL["tower", "_door_leaves_UNVERIFIED"][0]))
        self.assertAlmostEqual((s[0] + s[1]) / 2, 5.885, delta=0.02)
        self.assertAlmostEqual(z[0], 122.45, delta=0.01)
        self.assertGreater(u[0], -0.6)

    def test_the_dormer_ridges(self):
        for key in ("_south_dormer_UNVERIFIED", "_other_dormers_UNVERIFIED"):
            tin = dict(ALL["tower", key][0])["tin"]
            self.assertAlmostEqual(bounds(tin)[2][1], 134.71, delta=0.02)

    def test_the_top_as_the_photograph_from_below_shows_it(self):
        """The camera of the second photograph of 1978, solved on the tower (3 to 5 cm)."""
        shutters = dict(ALL["tower", "_south_dormer_UNVERIFIED"][0])["shutter"]
        _, u, z = bounds(shutters)
        self.assertAlmostEqual(u[1] - u[0], 0.77, delta=0.03)
        self.assertAlmostEqual(z[1], 134.5, delta=0.05)
        # the smooth board under the soffit reaches from the lapped boards to the bed moulding
        trim = dict(ALL["tower", ""][0])["trim"]
        boards = [bounds(p)[2] for p in islands(trim)]
        self.assertTrue(any(abs(a - 132.51) < 0.01 and abs(b - 132.84) < 0.02 for a, b in boards))

    def test_eight_spikes_stand_between_two_finials(self):
        iron = dict(ALL["tower", "_iron_cresting_UNVERIFIED"][0])["iron"]
        tops = [bounds(p)[2][1] for p in islands(iron)]
        self.assertEqual(sum(abs(z - 135.915) < 0.005 for z in tops), 32)
        self.assertEqual(sum(abs(z - 136.215) < 0.005 for z in tops), 8)  # two plates each


class Veranda(unittest.TestCase):
    def test_the_roof_edge_and_the_gable(self):
        made = dict(ALL["veranda", ""][0])
        self.assertAlmostEqual(height(made["tin"], 1.0, -2.7), 126.11, delta=0.03)
        self.assertAlmostEqual(height(made["lead"], 5.935, -4.0), 126.48, delta=0.02)
        self.assertAlmostEqual(bounds(made["tin"])[0][0], -2.53, delta=0.03)

    def test_the_posts(self):
        trim = dict(ALL["veranda", ""][0])["trim"]
        low = {round(middle(p)[0], 2) for p in islands(trim) if bounds(p)[2][0] < 122.6}
        self.assertEqual(low, {-2.02, 0.15, 2.35, 4.56, 7.31, 9.51, 11.7})

    def test_the_floor_meets_the_steps(self):
        floor = dict(ALL["veranda", "_floor_and_skirt_UNVERIFIED"][0])["floor"]
        steps = faces_of(ALL["veranda", "_front_steps_UNVERIFIED"][0])
        self.assertAlmostEqual(height(floor, 6.0, -2.5), 122.47, delta=0.005)
        treads = [round(height(steps, 6.0, u), 2) for u in (-3.0, -3.3, -3.6, -3.9, -4.2)]
        self.assertEqual(treads, [122.3, 122.14, 121.97, 121.8, 121.64])


if __name__ == "__main__":
    unittest.main()
