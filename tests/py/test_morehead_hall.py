"""Morehead Hall's walls, roofs, belvederes and back: what the photographs (2017 to 2024) and the
2023 laser scan say, checked on the finished faces, and that every part is a closed solid."""

import json
import math
import re
import sys
import unittest
from pathlib import Path

SCRIPTED = Path(__file__).resolve().parents[2] / "blender" / "scripted"
sys.path[:0] = [str(Path(__file__).parent), str(SCRIPTED)]

import supersede  # noqa: E402
from facade.lines import Line  # noqa: E402
from moreheadhall import hall, materials, portals, rear, towers  # noqa: E402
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

FOLDER = SCRIPTED / "moreheadhall"
MODULES = {"hall": hall, "portals": portals, "towers": towers, "rear": rear}
PLANS = {n: json.loads((FOLDER / f"{n}.json").read_text())["buildings"][0] for n in MODULES}
MADE = {n: {label: (a, b) for label, a, b in m.parts(PLANS[n])} for n, m in MODULES.items()}
ALL = {(n, label): made for n, parts in MADE.items() for label, made in parts.items()}
WEST = [2.07, 4.88, 7.69, *(15.614 + 3.057 * i for i in range(7)), 41.88, 44.69, 47.5]


def faces(name, label):
    return faces_of(MADE[name][label][0])


class Solids(unittest.TestCase):
    def test_every_part_closes_and_looks_out(self):
        for key, (made, _) in ALL.items():
            if made:
                with self.subTest(key):
                    self.assertEqual(loose(faces_of(made))[:3], [])
                    self.assertGreater(volume(faces_of(made)), 0)

    def test_the_materials_are_those_in_use(self):
        used = {key.removeprefix("round ") for made, _ in ALL.values() for key, _ in made}
        used |= {rod[0] for _, rods in ALL.values() for rod in rods}
        self.assertEqual(used, set(materials.MATERIALS))

    def test_the_names_are_short_enough_for_blender(self):
        for name, label in ALL:
            self.assertLessEqual(len(f"SW_Morehead_Hall_{name}{label}"), 63)

    def test_the_hall_stays_light(self):
        """Blender joins neighbours in one plane, so the meshes hold a little less than this."""
        count = sum(len(f) - 2 for made, _ in ALL.values() for f in faces_of(made))
        self.assertLess(count, 110500)

    def test_no_two_faces_of_the_west_front_share_a_plane(self):
        made = [f for f in faces("hall", "_walls") if max(p[1] for p in f) < 0.4]
        self.assertEqual(shared_planes(made, made)[:4], [])

    def test_the_walls_stand_in_the_ground(self):
        for name, label in (("hall", "_walls"), ("portals", "_bays"), ("rear", "_low_hall")):
            self.assertLessEqual(bounds(faces(name, label))[2][0], 134.3)

    def test_the_west_wall_goes_below_the_floor_of_the_sunk_yards(self):
        floor = 133.40
        low = [p for f in faces("hall", "_walls") for p in f if p[2] < floor and p[1] < 0.5]
        for north, south in ((33.0, 34.6), (41.4, 42.6), (43.7, 48.3)):
            self.assertLess(min(p[0] for p in low), north)
            self.assertGreater(max(p[0] for p in low), south)


class Windows(unittest.TestCase):
    """Middles as measured in five solved photographs, on the finished panes."""

    def middles(self, line, low, high):
        """The middles of the pairs of one storey."""
        made = openings(MADE["hall"]["_walls"][0], line)
        sashes = sorted((a, b) for a, b, z, y, _ in made if low < z < y < high)
        return [(a[0] + b[1]) / 2 for a, b in zip(sashes[::2], sashes[1::2], strict=True)]

    def test_the_pairs_of_the_west_front(self):
        for z in ((140.8, 143.7), (136.6, 139.6)):
            for seen, want in zip(self.middles(Line((0, 0), 0), *z), WEST, strict=True):
                self.assertAlmostEqual(seen, want, delta=0.03)

    def test_the_pairs_at_the_back_answer_those_of_the_front(self):
        seen = self.middles(Line((49.57, 18.45), 180), 140.8, 143.7)
        self.assertEqual([round(49.57 - a, 1) for a in seen], [47.5, 44.7, 41.9, 7.7, 4.9, 2.1])

    def test_two_downspouts_stand_between_the_seven_pairs(self):
        west = PLANS["hall"]["pipes"]["west"]
        for at, pair in zip(west, (4, 7), strict=True):  # after the second and the fifth
            self.assertTrue(WEST[pair] + 1.03 < at < WEST[pair + 1] - 1.03)


class Roofs(unittest.TestCase):
    def test_the_heights_of_the_scan(self):
        roof = faces("hall", "_roof")
        for s, u, z in ((25, 0, 144.75), (25, 4, 146.70), (25, 9, 147.22), (49, 9, 145.09)):
            self.assertAlmostEqual(height(roof, s, u), z, delta=0.06)

    def test_nothing_under_the_eaves_comes_through_the_roof(self):
        roof = [f for f in faces("hall", "_roof") if height([f], *f[0][:2]) is not None]
        for f in faces("hall", "_rafters_UNVERIFIED"):
            for s, u, z in f:
                over = height(roof, s, u)
                self.assertTrue(over is None or z < over + 0.005, (s, u, z, over))

    def test_the_rafters_grow_out_of_their_walls(self):
        for body in islands(faces("hall", "_rafters_UNVERIFIED")):
            (s0, s1), (u0, u1), _ = bounds(body)
            self.assertTrue(s0 < 49.57 and s1 > 0 and u0 < 18.45 and u1 > 0, (s0, s1, u0, u1))

    def test_the_tile_ends_stand_clear_of_the_boards_and_the_gutters(self):
        whole = [f for name, label in ALL for f in faces(name, label)]
        for name, labels in (
            ("hall", ("_roof", "_eave_tiles", "_gutters", "_rafters_UNVERIFIED")),
            ("towers", ("_tower_roofs",)),
            ("rear", ("_high_wall", "_lean_tos_UNVERIFIED")),
        ):
            with self.subTest(name):
                made = [f for label in labels for f in faces(name, label)]
                self.assertEqual(shared_planes(made, whole)[:4], [])

    def test_the_belvederes_are_twins(self):
        one, two = PLANS["towers"]["at"]
        made = faces("towers", "_towers")
        (s0, s1), *_ = bounds(made)
        self.assertAlmostEqual((s0 + s1) / 2, (one[0] + two[0]) / 2, delta=0.01)

    def test_a_belvedere_is_open_through_its_arches(self):
        arch, (s, u) = PLANS["towers"]["arch"], PLANS["towers"]["at"][0]
        z = (arch["foot"] + arch["crown"]) / 2
        wall = [f for label in MADE["towers"] for f in faces("towers", label)]
        for a, count in ((arch["at"][0], 0), (0, 2), (arch["at"][1], 0)):  # two faces of the pier
            ahead = [f for f in wall if self.crossed(f, s + a, z) and max(p[1] for p in f) < u]
            self.assertEqual(len(ahead), count)

    @staticmethod
    def crossed(ring, s, z):
        """Whether a line along u through (s, z) meets the face."""
        odd = False
        for p, q in zip(ring, [ring[-1], *ring[:-1]], strict=True):
            if (p[2] > z) != (q[2] > z) and s < p[0] + (z - p[2]) / (q[2] - p[2]) * (q[0] - p[0]):
                odd = not odd
        return odd


class Places(unittest.TestCase):
    RULE = json.loads((FOLDER / "footprint.json").read_text())["supersede"]["volumes"][0]

    def test_the_old_hall_goes_and_the_neighbours_stay(self):
        supersede.check_volumes([self.RULE])
        keep = re.compile("|".join(self.RULE["keep"]))
        for name in ("Morehead Hall roof (LiDAR)", "MOREHEAD HALL", "MH_Win_Paired_Casement_03",
                     "Downspouts (3f)", "CCOM newsroom bay glass (mw)",
                     "CCOM newsroom desk monitors (mw) Dark_glass"):  # fmt: skip
            self.assertIsNone(keep.search(name), name)
        for name in ("CCOM newsroom bay sills (mw)", "Bench_Campus_WoodSlat", "SW_ground_quads_x"):
            self.assertIsNotNone(keep.search(name), name)

    def test_the_ring_holds_the_whole_hall(self):
        frame = PLANS["hall"]["frame"]
        (x0, y0), (tx, ty) = frame["origin"], frame["toward"]
        for name, label in ALL:
            made = faces(name, label)
            if not made:
                continue
            (s0, s1), (u0, u1), _ = bounds(made)
            for s in (s0, s1):
                for u in (u0, u1):
                    at = x0 + s * tx - u * ty, y0 + s * ty + u * tx
                    self.assertTrue(self.inside(at, self.RULE["ring"]), (name, label, s, u))

    @staticmethod
    def inside(p, ring):
        turn = 0.0
        for q, r in zip(ring, [*ring[1:], ring[0]], strict=True):
            a, b = (math.atan2(k[1] - p[1], k[0] - p[0]) for k in (q, r))
            turn += math.remainder(b - a, 2 * math.pi)
        return abs(turn) > 3


if __name__ == "__main__":
    unittest.main()
