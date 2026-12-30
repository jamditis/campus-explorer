"""Walls and rings of the town kit (tools/town/facade.py, mesh.py)."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools" / "town"))
import facade
import mesh

MATS = {k: (k, k, "#808080") for k in ("wall", "glass", "trim", "frame", "base")}


def faces(m, kind):
    for key, (pos, nrm, idx) in m.parts.items():
        if key[0][0] == kind:
            for i in range(0, len(idx), 3):
                yield [pos[k] for k in idx[i : i + 3]], nrm[idx[i]]


def area(tri):
    u, v = ([tri[k][i] - tri[0][i] for i in range(3)] for k in (1, 2))
    c = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
    return sum(x * x for x in c) ** 0.5 / 2


class Row(unittest.TestCase):
    def test_a_door_among_windows_keeps_its_own_foot_and_head(self):
        m = mesh.Mesh()
        w = facade.Wall(m, (0, 0), (10, 0), MATS)
        w.row(0, 3, [(1, 2, 1, 2.5), (4, 6, 0.1, 2.2), (8, 9, 1, 2.5)], 2, 0.1, "pane")
        glass = [p for tri, _ in faces(m, "glass") for p in tri]
        door = [p[2] for p in glass if 3.9 < p[0] < 6.1]
        self.assertEqual((min(door), max(door)), (0.1, 2.2))
        self.assertEqual(min(p[2] for p in glass if p[0] < 3), 1)
        front = sum(area(t) for t, n in faces(m, "wall") if n[1] < -0.9)
        self.assertAlmostEqual(front, 30 - 1.5 * 2 - 2 * 2.1, places=3)


class Prism(unittest.TestCase):
    def test_a_ring_given_clockwise_still_looks_outside(self):
        m = mesh.Mesh()
        m.prism([(0, 0), (0, 4), (4, 4), (4, 0)], 0, 2, MATS["wall"])
        for tri, n in faces(m, "wall"):
            mid = [sum(p[i] for p in tri) / 3 - (2, 2, 1)[i] for i in range(3)]
            self.assertGreater(sum(a * b for a, b in zip(mid, n, strict=True)), 0)

    def test_the_caps_of_a_ring_with_a_corner_turned_inward_stay_inside_it(self):
        m = mesh.Mesh()
        m.prism([(2, 1), (0, 4), (0, 0), (2, 0), (4, 0), (4, 4)], 0, 2, MATS["wall"], True)
        for way in (1, -1):
            caps = [area(t) for t, n in faces(m, "wall") if n[2] * way > 0.9]
            self.assertAlmostEqual(sum(caps), 10, places=3)


if __name__ == "__main__":
    unittest.main()
