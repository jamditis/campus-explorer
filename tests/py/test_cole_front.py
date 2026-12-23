"""Cole Hall's south gable with the main door, its two belvederes and three cupolas: what the
photographs (2020 to 2026) and the laser scan of 2023 say, checked on the finished faces, and that
every part is made of closed solids."""

import json
import math
import sys
import unittest
from pathlib import Path

SCRIPTED = Path(__file__).resolve().parents[2] / "blender" / "scripted"
sys.path[:0] = [str(Path(__file__).parent), str(SCRIPTED)]

from coleexterior import front, materials, towers  # noqa: E402
from facade.lines import Line  # noqa: E402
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


def built(module, name):
    plan = json.loads((SCRIPTED / "coleexterior" / f"{name}.json").read_text())["buildings"][0]
    return plan, {label: (made, rods) for label, made, rods in module.parts(plan)}


FRONT, GABLE = built(front, "front")
TOWERS, HIGH = built(towers, "towers")
PARTS = {**GABLE, **HIGH}
BELVEDERES = ("_belvedere_west", "_belvedere_east")
MIDDLE = FRONT["middle"]
WALL = Line((MIDDLE, FRONT["wall"]["u"]), 0)


def faces(label, *keys):
    return faces_of(PARTS[label][0], *keys)


def centre(rings):
    (s0, s1), (u0, u1), _ = bounds(rings)
    return (s0 + s1) / 2, (u0 + u1) / 2


class Solids(unittest.TestCase):
    def test_every_part_closes_and_looks_out(self):
        for label in PARTS:
            with self.subTest(label):
                made = faces(label)
                self.assertEqual(loose(made)[:3], [])
                small = [v for v in islands(made) if volume(v, middle(v)) <= 0]
                self.assertEqual([bounds(v) for v in small], [])

    def test_every_material_is_known(self):
        used = {key.removeprefix("round ") for made, _ in PARTS.values() for key, _ in made}
        used |= {rod[0] for _, rods in PARTS.values() for rod in rods}
        self.assertEqual(used - set(materials.MATERIALS), set())

    def test_the_front_and_the_towers_stay_light(self):
        for parts, most in ((GABLE, 13000), (HIGH, 47000)):
            count = sum(len(f) - 2 for made, _ in parts.values() for f in faces_of(made))
            self.assertLess(count, most)

    def test_no_two_faces_of_the_walls_share_a_plane(self):
        walls = [f for k in ("_gable", *BELVEDERES) for f in faces(k, "wall")]
        seen = shared_planes(walls, [f for label in PARTS for f in faces(label)])
        # in the corners the bands of the gable run into those of the towers, at one height
        corner = lambda p: 5.1 < abs(p[0] - MIDDLE) < 5.5  # noqa: E731
        self.assertEqual([p for p in seen if p[2] > 131.5 and not corner(p)][:4], [])


class Front(unittest.TestCase):
    """The gable's wall stands at u -47.65; `a` runs to the east from its middle."""

    def test_the_gables_outline(self):
        made, u = faces("_gable", "wall"), FRONT["wall"]["u"] + 0.2
        # beside the bell's wall the shoulder, the scallop's lowest point, the flat end
        for a, z in ((0.7, 151.11), (1.2, 149.27), (3.1, 148.15), (5.2, 146.45)):
            for sign in (-1, 1):
                with self.subTest(a=sign * a):
                    self.assertAlmostEqual(height(made, MIDDLE + sign * a, u), z, delta=0.03)

    def test_the_windows(self):
        seen = openings(PARTS["_gable"][0], WALL, 0.7, ("glass", "blind", "frosted"))
        middles = lambda z0, z1: sorted(  # noqa: E731
            {round((a0 + a1) / 2, 2) for a0, a1, b0, b1, _ in seen if z0 < b0 and b1 < z1}
        )
        for (z0, z1), want in (
            # with the round one over the pair
            ((139.2, 142.8), (-3.50, -0.83, 0.0, 0.83, 3.50)),
            ((135.1, 137.7), (-3.50, 0.0, 3.445)),  # with the light over the door
        ):
            found = middles(z0, z1)
            self.assertEqual(len(found), len(want), found)
            for a, b in zip(found, want, strict=True):
                self.assertAlmostEqual(a, b, delta=0.05)

    def test_the_way_through_the_wall_at_the_bell(self):
        a0, a1 = -FRONT["belfry"]["half"], FRONT["belfry"]["half"]
        z0, z1 = FRONT["belfry"]["sill"], FRONT["belfry"]["crown"]
        self.assertAlmostEqual(a1 - a0, 0.845, delta=0.01)
        self.assertAlmostEqual(z1 - z0, 1.825, delta=0.01)
        (s0, s1), _, (b0, b1) = bounds(faces("_bell"))
        self.assertGreater(s0, MIDDLE + a0 - 0.1)
        self.assertLess(s1, MIDDLE + a1 + 0.1)
        self.assertGreater(b0, z0 - 0.1)
        self.assertLess(b1, z1)

    def test_the_letters_stand_on_the_wall(self):
        letters = faces("_letters", "letter")
        (s0, s1), _, (z0, z1) = bounds(letters)
        self.assertAlmostEqual(z0, 138.385, delta=0.01)
        self.assertAlmostEqual(z1 - z0, 0.32, delta=0.02)
        self.assertAlmostEqual(s0 - MIDDLE, -0.93, delta=0.02)
        self.assertAlmostEqual(s1 - MIDDLE, 0.882, delta=0.02)
        self.assertEqual(len(islands(letters)), 8)

    def test_the_steps_rise_evenly_to_the_door(self):
        v, treads = FRONT["steps"], faces("_steps", "tread")
        levels = sorted({round(bounds([f])[2][1], 3) for f in treads})
        rises = [b - a for a, b in zip(levels, levels[1:], strict=False)]
        steps = [r for r in rises if r > 0.1]
        self.assertEqual(len(steps), v["risers"])
        for r in steps[:-1]:
            self.assertAlmostEqual(r, (v["top"] - v["ground"]) / v["risers"], delta=0.005)
        self.assertAlmostEqual(steps[-1], FRONT["door"]["foot"] - v["top"], delta=0.03)

    def test_the_pots_and_lamps_stand_on_the_side_walls(self):
        side, bodies = faces("_steps", "wall"), islands(faces("_steps_fittings"))
        for v in (FRONT["pots"], FRONT["lamps"]):
            for sign in (-1, 1):
                s, u = MIDDLE + sign * v["a"], FRONT["wall"]["u"] - v["d"]
                self.assertAlmostEqual(height(side, s, u), v["z"], delta=0.012)
                feet = [bounds(b)[2][0] for b in bodies if math.dist(centre(b), (s, u)) < 0.06]
                self.assertAlmostEqual(min(feet), v["z"], delta=0.012)


class Towers(unittest.TestCase):
    AXES = {
        "_belvedere_west": (-7.375, -46.01),
        "_belvedere_east": (7.475, -46.01),
        "_cupola_west": (-24.643, -33.39),
        "_cupola_east_UNVERIFIED": (24.742, -33.35),
        "_cupola_middle": (0.05, -33.375),
    }

    def test_the_axes_of_the_scan(self):
        for label, (s, u) in self.AXES.items():
            with self.subTest(label):
                key = ("tile",) if "belvedere" in label else ("patina",)
                x, y = centre(faces(label, *key))
                self.assertAlmostEqual(x, s, delta=0.03)
                self.assertAlmostEqual(y, u, delta=0.03)

    def test_the_tops(self):
        for label, want in (
            ("_belvedere_west", 151.24), ("_belvedere_east", 151.24), ("_cupola_west", 156.9),
            ("_cupola_east_UNVERIFIED", 156.9), ("_cupola_middle", 160.02),
        ):  # fmt: skip
            with self.subTest(label):
                made, _ = PARTS[label]
                self.assertAlmostEqual(bounds(faces_of(made))[2][1], want, delta=0.05)

    def test_the_belvederes_eave(self):
        for label in BELVEDERES:
            (s0, s1), (u0, u1), (_, z) = bounds(faces(label, "gutter"))
            for wide in (s1 - s0, u1 - u0):
                self.assertAlmostEqual(wide, 6.14, delta=0.02)
            self.assertAlmostEqual(z, 148.33, delta=0.02)

    def test_what_no_photograph_shows_says_so_in_its_name(self):
        inferred = {label for label in PARTS if label.endswith("_UNVERIFIED")}
        hall = {f"{label}_hall_side_UNVERIFIED" for label in BELVEDERES}
        more = {"_cupola_east_UNVERIFIED", "_cupola_huts_UNVERIFIED", "_pot_plants_UNVERIFIED"}
        self.assertEqual(inferred, hall | more)
        self.assertEqual(faces("_steps_fittings", "green"), [])
        for label in BELVEDERES:
            _, u = self.AXES[label]
            made = faces(f"{label}_hall_side_UNVERIFIED")
            self.assertTrue(made)
            self.assertGreater(centre(made)[1], u + 1.5)
        huts = islands(faces("_cupola_huts_UNVERIFIED", "zinc"))
        self.assertEqual(len(huts), 3)

    def test_the_towers_reach_into_the_wall_behind(self):
        for label in BELVEDERES:
            low = [f for f in faces(label, "wall") if bounds([f])[2][1] < 140]
            self.assertAlmostEqual(bounds(low)[1][1], -43.16, delta=0.02)
            self.assertAlmostEqual(bounds(low)[2][0], 130.7, delta=0.001)

    def test_three_windows_in_each_tower(self):
        for label in BELVEDERES:
            with self.subTest(label):
                s, u = self.AXES[label]
                seen = openings(PARTS[label][0], Line((s, u - 2.16), 0))
                self.assertEqual({round(a0 + a1, 1) for a0, a1, *_ in seen}, {0.0})
                self.assertGreaterEqual(len(seen), 3)


if __name__ == "__main__":
    unittest.main()
