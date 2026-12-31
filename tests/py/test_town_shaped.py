"""Shapes in frames that lean and turn, and doorways with doors (tools/town/shaped.py and
doorway.py)."""

import json
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools" / "town"))
import doorway
import mesh
from facade import Wall
from shaped import Shaped, cross, dot, sub

MAT = ("wood", "trim_x", "#808080")


def volume(m):
    """What the triangles of a mesh hold, below 0 for a body whose faces look into it."""
    total = 0
    for pos, _, idx in m.parts.values():
        for k in range(0, len(idx), 3):
            a, b, c = (pos[i] for i in idx[k : k + 3])
            total += dot(a, cross(b, c)) / 6
    return total


class Shapes(unittest.TestCase):
    def frames(self):
        for turn, lean, scale in ((0, 0, 1), (130, 25, 1), (-70, -40, 0.5)):
            m = mesh.Mesh()
            yield m, Shaped(m, (3, 4, 5)).inner((1, 0, 0), scale, turn, lean), scale**3

    def test_solids_hold_what_they_should_and_look_outside(self):
        for m, s, k in self.frames():
            s.box((0, 1), (0, 2), (0, 3), MAT)
            self.assertAlmostEqual(volume(m), 6 * k, 6)
        for m, s, k in self.frames():
            s.beam((0, 0, 0), (0, 2, 1), 0.2, 0.3, MAT)
            self.assertAlmostEqual(volume(m), 0.06 * math.sqrt(5) * k, 6)
        for m, s, k in self.frames():
            s.rod((0, 0, 0), (2, 0, 0), 0.5, MAT, 64)
            self.assertAlmostEqual(volume(m) / k, math.pi * 0.5, 2)
        for m, s, k in self.frames():  # the same outlines the other way round
            ring = [(0, 0), (1, 0), (1, 1), (0, 1)]
            for some in (ring, ring[::-1]):
                s.loft([[(*p, z) for p in some] for z in (0, 1, 2)], MAT)
            self.assertAlmostEqual(volume(m), 4 * k, 6)

    def test_a_round_body_is_lit_from_its_axle_outward(self):
        m = mesh.Mesh()
        Shaped(m, (0, 0, 0)).turned((0, 0, 0), (0, 0, 1), [(0, 1), (1, 1)], MAT, 12)
        ((pos, normals, _),) = m.parts.values()
        for p, n in zip(pos, normals, strict=True):
            self.assertAlmostEqual(dot((p[0], p[1], 0), n), 1, 6)


class Doors(unittest.TestCase):
    def setUp(self):
        self.m = mesh.Mesh()
        mats = dict.fromkeys(("wall", "door", "ledge", "iron"), MAT)
        self.w = Wall(self.m, (10, 0), (16, 0), mats)

    def test_the_hole_goes_through_the_wall(self):
        doorway.hole(self.w, (2, 4), (0, 2.4), -0.3, 3)
        for pos, _, idx in self.m.parts.values():
            for k in range(0, len(idx), 3):
                x, _, z = (sum(pos[i][a] for i in idx[k : k + 3]) / 3 for a in range(3))
                flat = all(abs(pos[i][1]) < 1e-6 for i in idx[k : k + 3])
                self.assertFalse(flat and 12 < x < 14 and 0 < z < 2.4)

    def test_two_leaves_hang_at_the_sides_of_the_hole_and_open_into_the_house(self):
        doorway.leaves(self.w, "house", (2, 4), (0, 2.4), (100, 200))
        found = {}
        for (_, _, _, own, _), (pos, _, _) in self.m.parts.items():
            door = json.loads(own[1])["door"]
            self.assertEqual(door["id"], "house")
            found[own[0]] = door
            hinge = (door["hinge"][0] - 100, door["hinge"][1] - 200)
            far = max(pos, key=lambda p: math.dist(p[:2], hinge))
            t = math.radians(door["open"])
            v = sub(far[:2], hinge)
            self.assertGreater(hinge[1] + v[0] * math.sin(t) + v[1] * math.cos(t), 0.9)
        self.assertEqual(sorted(found), ["DOOR_house_e", "DOOR_house_w"])
        self.assertEqual([found[k]["hinge"][0] for k in sorted(found)], [114, 112])


if __name__ == "__main__":
    unittest.main()
