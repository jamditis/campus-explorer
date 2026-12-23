"""Red Hawk Deck's levels, ramps and roof, checked on the finished faces against what the laser scan
of 2023 and the photographs of 2016, 2024 and 2026 say."""

import json
import re
import sys
import unittest
from itertools import pairwise
from pathlib import Path

sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parents[2] / "blender/scripted")]

from redhawkdeck import floors, materials, roof, structure  # noqa: E402
from solids import bounds, faces_of, height, loose, shared_planes, volume  # noqa: E402

HERE = Path(floors.__file__).parent
D = structure.read()
PLANS = {
    n: json.loads((HERE / f"{n}.json").read_text())["buildings"][0] for n in ("floors", "roof")
}
PARTS = [*floors.parts(PLANS["floors"]), *roof.parts(PLANS["roof"])]
NETS = {"wire", "wire_zinc"}  # strips that show both sides
TOP = len(D["levels"]) - 1


def floor_of(n):
    """What one drives on at level n, in triangles: its floor and the way that comes up to it."""
    made = [structure.decks(D, n), structure.ramp(D, n) if n else floors.slope(D)]
    rings = [ring for m in made for ring in m["face"]]
    return [[ring[0], *pair] for ring in rings for pair in pairwise(ring[1:])]


def solid(pieces):
    """The faces of a part without its nets."""
    return [ring for key, made in pieces if key.split()[-1] not in NETS for ring in made]


def triangles(parts):
    """The triangles of a list of parts, a rod counted as mesh.objects makes it."""
    return sum(
        sum(len(ring) - 2 for _, faces in pieces for ring in faces) + 20 * len(rods)
        for _, pieces, rods in parts
    )


class Solids(unittest.TestCase):
    def test_every_part_is_closed_and_looks_out(self):
        for label, pieces, _ in PARTS:
            faces = solid(pieces)
            with self.subTest(label):
                self.assertEqual(loose(faces), [])
                if faces:
                    self.assertGreater(volume(faces), 0)

    def test_no_two_faces_of_a_part_lie_in_one_plane(self):
        whole = [ring for _, pieces, _ in PARTS for ring in solid(pieces)]
        for label, pieces, _ in PARTS:
            if label == "_caps":  # the samples of its two undersides fall on their mitre
                continue
            with self.subTest(label):
                self.assertEqual(shared_planes(solid(pieces), whole), [])

    def test_triangles_stay_in_the_budget(self):
        self.assertLess(triangles(PARTS), 42000)


class Names(unittest.TestCase):
    def test_every_material_is_known(self):
        used = {key.split()[-1] for _, pieces, _ in PARTS for key, _ in pieces}
        used |= {rod[0] for *_, rods in PARTS for rod in rods}
        self.assertEqual(used - set(materials.MATERIALS) - {"painted"}, set())

    def test_the_far_version_drops_small_things_and_keeps_the_floors(self):
        drops = re.compile(
            r"(^|_)int_|interior|ceiling|carpet|_floor|floor_|_room|lounge|newsroom", re.I
        )
        for label, *_ in PARTS:
            with self.subTest(label):
                self.assertEqual(bool(drops.search(label)), label.startswith("_ceiling"))
                self.assertLessEqual(len("SW_Red_Hawk_Deck_levels" + label), 63)
        for _, name, *_ in materials.MATERIALS.values():
            self.assertIsNone(drops.search(name), name)


class Measured(unittest.TestCase):
    def test_the_roof_lies_as_the_scan_has_it(self):
        made = floor_of(TOP)
        for s, u, z in ((20, 2.6, 144.35), (9, 19.0, 144.09), (59, 29, 141.3), (9.9, 29, 143.95)):
            with self.subTest(s=s, u=u):
                self.assertAlmostEqual(height(made, s, u), z, delta=0.06)

    def test_the_ramp_walls_have_their_openings(self):
        rows = structure.openings(D, TOP - 1)
        self.assertEqual(len(rows), 26)
        self.assertAlmostEqual(rows[1][0] - rows[0][0], 1.8288, places=4)
        for s0, s1, *_, head in rows:
            self.assertAlmostEqual(s1 - s0, 1.2, delta=0.01)
            self.assertAlmostEqual(head, 143.88, delta=0.01)

    def test_the_metal_caps_are_thin_sheets(self):
        caps = next(pieces for label, pieces, _ in PARTS if label == "_caps")
        self.assertAlmostEqual(bounds(faces_of(caps))[2][1], 145.545, delta=0.01)

    def test_the_roof_is_open_over_the_stair_in_the_north_east(self):
        self.assertIsNone(height(floor_of(TOP), 80, 52))
        self.assertIsNotNone(height(floor_of(TOP - 1), 80, 52))
        self.assertIsNotNone(height(floor_of(TOP), 80, 45))


class Labels(unittest.TestCase):
    def test_what_repeats_the_roof_on_the_closed_levels_says_that_it_is_inferred(self):
        said = json.loads((HERE / "structure.json").read_text())["unverified"]
        self.assertIn("their falls, their ramps and the openings", said)
        inferred = {label for label, *_ in floors.parts(PLANS["floors"]) if "UNVERIFIED" in label}
        self.assertLessEqual({"_slabs_UNVERIFIED", "_ramp_walls_UNVERIFIED"}, inferred)


class Way(unittest.TestCase):
    """A car's way up: along the aisle of a bay, round the ramp's foot, up the ramp, to the next."""

    def test_no_hole_and_no_step_up_to_the_roof(self):
        for n in range(1, TOP + 1):
            low, high = floor_of(n - 1), floor_of(n)
            aisle, back = (12.6, 33.4) if n % 2 else (45.5, 24.8)
            corners = [(3.9, 29), (3.9, aisle), (74.5, aisle), (74.5, back), (5.0, back)]
            points = []
            for (s0, u0), (s1, u1) in pairwise(corners):
                k = round(max(abs(s1 - s0), abs(u1 - u0)) / 0.2)
                points += [(s0 + (s1 - s0) * i / k, u0 + (u1 - u0) * i / k) for i in range(k)]
            last = None
            for s, u in points:
                on_ramp = u == back and s < D["ramp"]["east"]
                z = height(high if on_ramp else low, s, u)
                self.assertIsNotNone(z, (n, s, u))
                if last is not None:
                    self.assertLess(abs(z - last), 0.03, (n, s, u))
                last = z
            self.assertAlmostEqual(last, D["levels"][n], delta=0.35)

    def test_nothing_hangs_lower_than_two_metres_ten(self):
        low = max(z for _, z in D["valley"])
        for n in range(1, TOP + 1):
            storey = D["levels"][n] - D["levels"][n - 1]
            self.assertGreaterEqual(storey - D["tees"]["deep"], 2.1)
            self.assertGreaterEqual(storey - D["girders"]["deep"], 2.1)
        self.assertLess(low, 0.3)


if __name__ == "__main__":
    unittest.main()
