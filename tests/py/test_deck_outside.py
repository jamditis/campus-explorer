"""Red Hawk Deck from outside, checked on the finished faces: openings, towers, the door that a
wheelchair comes through, and the ring that takes the old ground out of the inside."""

import json
import math
import sys
import unittest
from pathlib import Path

sys.path[:0] = [str(Path(__file__).parent), str(Path(__file__).parents[2] / "blender/scripted")]

from redhawkdeck import (  # noqa: E402
    cage,
    entrance,
    floors,
    fronts,
    gallery,
    materials,
    roof,
    structure,
    towers,
    way_in,
)
from solids import bounds, faces_of, islands, loose, middle, shared_planes, volume  # noqa: E402

HERE = Path(fronts.__file__).parent
PLANS = {
    b["name"]: b
    for n in ("fronts", "towers", "floors", "roof")
    for b in json.loads((HERE / f"{n}.json").read_text())["buildings"]
}
MODULES = {
    "fronts": fronts,
    "gallery": gallery,
    "entrance": entrance,
    "towers": towers,
    "way_in": way_in,
    "cage": cage,
}
PARTS = {name: module.parts(PLANS[name]) for name, module in MODULES.items()}
INSIDE = [*floors.parts(PLANS["levels"]), *roof.parts(PLANS["roof"])]
NETS = {"net", "wire", "wire_zinc"}  # strips that show both sides
EVERY = [(name + label, pieces, rods) for name, p in PARTS.items() for label, pieces, rods in p]


def solid(pieces):
    """The faces of a part without its nets."""
    return [ring for key, made in pieces if key.split()[-1] not in NETS for ring in made]


def part(name, label):
    """The faces of one part."""
    return faces_of(next(pieces for at, pieces, _ in PARTS[name] if at == label))


def crossings(faces, foot, way):
    """How far along a straight way each face is met, from `foot` along the axis `way`."""
    i, j = (k for k in range(3) if k != way)
    out = []
    for ring in faces:
        (a, *rest) = ring
        for b, c in zip(rest, rest[1:], strict=False):
            det = (b[i] - a[i]) * (c[j] - a[j]) - (b[j] - a[j]) * (c[i] - a[i])
            if abs(det) < 1e-9:
                continue
            x, y = foot[i] - a[i], foot[j] - a[j]
            v = (x * (c[j] - a[j]) - y * (c[i] - a[i])) / det
            w = ((b[i] - a[i]) * y - (b[j] - a[j]) * x) / det
            if v >= 0 and w >= 0 and v + w <= 1:
                out.append(a[way] + v * (b[way] - a[way]) + w * (c[way] - a[way]) - foot[way])
    return sorted(out)


class Solids(unittest.TestCase):
    def test_every_part_is_closed_and_looks_out(self):
        for label, pieces, _ in EVERY:
            faces = solid(pieces)
            with self.subTest(label):
                self.assertEqual(loose(faces), [])
                if "guards" not in label:  # their bars are flat, as the snow guards' are
                    around = [i for i in islands(faces) if len(i) > 2]
                    self.assertTrue(all(volume(i, middle(i)) > 0 for i in around))

    def test_no_two_faces_in_view_lie_in_one_plane(self):
        """The guards are left out: their flat bars show both sides, all in one metal. The door's
        sill is the one plate that lies on a floor, 4 mm over it."""
        every = [solid(pieces) for label, pieces, _ in EVERY if "guards" not in label]
        flat = [ring for faces in every for ring in faces]
        found = [p for p in shared_planes(flat, flat) if p[2] != 131.8]
        self.assertEqual(found, [])

    def test_the_whole_deck_stays_in_its_budget(self):
        """As the mesh has them: a flat bar's second face, on the same corners, falls away."""
        rods = 12 * sum(len(rods) for *_, rods in [*EVERY, *INSIDE])
        rings = {
            (at, frozenset(tuple(round(c, 4) for c in p) for p in ring)): len(ring) - 2
            for at, (_, pieces, _) in enumerate([*EVERY, *INSIDE])
            for ring in faces_of(pieces)
        }
        count = sum(rings.values()) + rods
        self.assertLess(count, 110000)

    def test_every_material_is_known(self):
        used = {key.split()[-1] for _, pieces, _ in EVERY for key, _ in pieces}
        used |= {rod[0] for *_, rods in EVERY for rod in rods}
        self.assertEqual(used - set(materials.MATERIALS) - {"painted"}, set())


class Openings(unittest.TestCase):
    """Straight lines through the walls, against the photograph of 2016 and the scan."""

    def through(self, foot, way, deep):
        return not [d for d in crossings(part("fronts", "_walls"), foot, way) if 0 <= d <= deep]

    def test_the_south_front_is_open_where_the_photograph_is_dark(self):
        for s, z, is_open in (
            (3.0, 142.6, True),
            (3.0, 142.0, True),
            (5.9, 142.6, False),
            (14.0, 133.0, True),
            (14.0, 134.3, False),
            (28.0, 139.5, True),
            (57.0, 142.6, True),
            (19.5, 133.2, False),  # a closed window with a blind
            (26.8, 124.0, False),  # the red door
        ):
            with self.subTest(s=s, z=z):
                self.assertEqual(self.through((s, 1.0, z), 1, 2.0), is_open)

    def test_the_only_way_in_for_cars_is_the_west_one(self):
        """Its two openings on both sides of one pier; nothing beside the south-east tower."""
        for s in range(2, 71):
            with self.subTest(s=s):
                low = self.through((s + 0.21, 1.0, 122.3), 1, 2.0)
                self.assertEqual(low, 2.13 < s + 0.21 < 9.57 or 10.34 < s + 0.21 < 17.8)

    def test_a_car_and_a_person_pass_under_the_entrance(self):
        """In the open lane: under the bar, and beside the arm that closes the west one."""
        d, plan = structure.read(), PLANS["entrance"]
        slope, bar = floors.way_in(d), plan["bar"]
        for s in (10.8, 14.0, 17.4):
            low = [z + 125.0 for z in crossings(slope, (s, bar["u"], 125.0), 2)]
            with self.subTest(s=s):
                self.assertGreater(bar["z"] - bar["radius"] - max(low), 2.1)
        self.assertLess(max(plan["arm"]["cabinet"][0]), 9.57)

    def test_the_low_grilles_reach_under_the_sidewalk(self):
        """Its line along the wall in the photograph of 2016 climbs 4.1 cm a metre."""
        for group in PLANS["fronts"]["fronts"]["south"]["openings"]:
            for (s, *_), sill in zip(group["at"], group.get("sills", []), strict=False):
                self.assertLess(sill, 123.04 + 0.0412 * (s - 33.7))

    def test_the_east_wall_has_its_blind_fields(self):
        """Flat hollows 12 cm deep, no holes."""
        walls = part("fronts", "_walls")
        for u, z, deep in ((14.0, 142.7, 0.12), (40.0, 139.7, 0.12), (23.5, 142.7, 0.0)):
            found = crossings(walls, (84.0, u, z), 0)
            with self.subTest(u=u, z=z):
                self.assertAlmostEqual(84.0 + max(d for d in found if d < 0), 83.15 - deep, 3)

    def test_the_north_repeats_every_six_tees(self):
        for block in (0.20, 22.15, 44.10):
            for k in range(3):
                s = block + 1.02 + 3.66 * k
                for at, is_open in ((s + 0.3, True), (s + 2.4, True), (s - 0.3, False)):
                    with self.subTest(s=at):
                        self.assertEqual(self.through((at, 55.4, 142.6), 1, 2.0), is_open)

    def test_the_north_west_bay_is_closed_in_its_top_row(self):
        for z, is_open in ((142.6, False), (139.5, True), (136.4, True)):
            with self.subTest(z=z):
                self.assertEqual(self.through((-2.0, 55.4, z), 1, 2.0), is_open)


class Towers(unittest.TestCase):
    def test_the_south_east_tower_stands_where_photograph_and_scan_have_it(self):
        s, u, z = bounds(part("towers", "_south_east"))
        for found, wanted in zip((*s, *u), (71.20, 83.15, 1.65, 8.00), strict=True):
            self.assertAlmostEqual(found, wanted, delta=0.06)
        self.assertLess(z[0], 125.28 - 0.4)  # the wall reaches 0.4 m under the lowest ground
        self.assertAlmostEqual(z[1], 148.68, delta=0.03)  # the windows end at the soffit

    def test_the_roofs_reach_over_the_walls_and_not_under_them(self):
        for name in ("_south_east", "_south_west"):
            body, tiles = bounds(part("towers", name)), bounds(part("towers", name + "_roof"))
            with self.subTest(name):
                self.assertGreater(body[0][0] - tiles[0][0], 0.6)
                self.assertGreater(body[1][0] - tiles[1][0], 0.6)
                self.assertGreater(tiles[2][0], body[2][1] - 0.6)


class WayIn(unittest.TestCase):
    def test_a_wheelchair_comes_through_the_door(self):
        """No step over 1.3 cm, 0.9 m between the open leaf and the side light, 2 m high."""
        door, leaf = PLANS["way_in"]["door"], PLANS["way_in"]["doors"]["leaves"][0]
        self.assertGreater(math.dist(leaf["at"], leaf["to"]) - 0.06, 0.9)
        ring = [r for r in part("way_in", "_door")]
        low = [d for u in (3.7, 4.0, 4.4) for d in crossings(ring, (83.05, u, 131.80), 2) if d < 1]
        self.assertLess(max(low, default=0) + 131.80 - door["z"][0], 0.013)
        lobby = part("towers", "_south_east")
        for u in (3.6, 3.9, 4.3):
            self.assertEqual([d for d in crossings(lobby, (77, u, 132.2), 0) if 0 < d < 6.1], [])
        for s in (74.0, 74.9):
            self.assertEqual([d for d in crossings(lobby, (s, 4.0, 133.8), 1) if 0 < d < 4.1], [])

    def test_the_door_hangs_in_its_opening(self):
        plan = PLANS["way_in"]
        (x, y), (tx, ty) = plan["frame"]["origin"], plan["frame"]["toward"]
        for place in (plan["doors"]["leaves"][0][k] for k in ("at", "to")):
            dx, dy = place[0] - x, place[1] - y
            s, u = dx * tx + dy * ty, dy * tx - dx * ty
            self.assertAlmostEqual(s, 83.15, delta=0.01)
            self.assertTrue(plan["door"]["split"] < u < plan["door"]["at"][1])


class OldGround(unittest.TestCase):
    def test_the_ring_runs_inside_the_outer_walls(self):
        """Each side of the ring lies in the walls' thickness, so no lawn shows on either side."""
        plan = json.loads((HERE / "footprint.json").read_text())
        volumes = {v["name"]: v for v in plan["supersede"]["volumes"]}
        ring = volumes["ground_in_the_deck"]["ring"]
        (x, y), (tx, ty) = PLANS["fronts"]["frame"]["origin"], PLANS["fronts"]["frame"]["toward"]
        turned = [((a - x) * tx + (b - y) * ty, (b - y) * tx - (a - x) * ty) for a, b in ring]
        walls = part("fronts", "_walls") + [
            r for n in ("_south_east", "_south_west") for r in part("towers", n)
        ]
        for (s0, u0), (s1, u1) in zip(turned, [*turned[1:], turned[0]], strict=True):
            if math.dist((s0, u0), (s1, u1)) < 0.6:
                continue  # a step from one plane of the wall to the next
            s, u = (s0 + s1) / 2, (u0 + u1) / 2
            if (2.13 < s < 9.57 or 10.34 < s < 17.8) and u < 3:
                continue  # the two openings for cars
            above = [d for d in crossings(walls, (s, u, 122.2), 2) if d > 0]
            with self.subTest(s=round(s, 2), u=round(u, 2)):
                self.assertEqual(len(above) % 2, 1)


if __name__ == "__main__":
    unittest.main()
