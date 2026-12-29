"""The round and pointed forms of tools/town/forms.py look outwards."""

import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools" / "town"))
import forms


class Faces:
    def __init__(self):
        self.rows = []

    def poly(self, pts, mat):
        self.rows.append((pts, mat))

    def prism(self, *_):
        pass


def outwards(pts, c):
    """The horizontal and vertical part of a face's normal, seen from the axis `c`."""
    nx = ny = nz = 0.0
    for (x0, y0, z0), (x1, y1, z1) in zip(pts, [*pts[1:], pts[0]], strict=True):
        nx += (y0 - y1) * (z0 + z1)
        ny += (z0 - z1) * (x0 + x1)
        nz += (x0 - x1) * (y0 + y1)
    mx, my = (sum(p[k] for p in pts) / len(pts) - c[k] for k in (0, 1))
    return nx * mx + ny * my, nz


class Forms(unittest.TestCase):
    def test_a_spire_looks_out_and_up(self):
        m = Faces()
        forms.turned(m, (5, 7), [(2, 0), (2, 3), (0, 9)], "slate", 8)
        self.assertEqual(len(m.rows), 16)
        for pts, _ in m.rows:
            side, up = outwards(pts, (5, 7))
            self.assertGreater(side, 0)
            self.assertGreaterEqual(up, -1e-9)

    def test_a_rim_that_goes_out_looks_down(self):
        m = Faces()
        forms.turned(m, (0, 0), [(2, 3), (3, 3.5)], "cream", 12)
        self.assertTrue(all(outwards(p, (0, 0))[1] < 0 for p, _ in m.rows))

    def test_the_pediment_looks_to_the_street(self):
        m = Faces()
        forms.front(m, (0, 0), (10, 0), 3, 0, 5, 2, 4, 0.3, ("c", "b", "field", "roof"))
        field = next(p for p, mat in m.rows if mat == "field")
        self.assertTrue(all(math.isclose(y, -3) for _, y, _ in field))
        self.assertLess(outwards(field, (5, 50))[0] * -1, 0)
        for pts, mat in m.rows:
            if mat == "roof":
                self.assertGreater(outwards(pts, (5, -1.5))[1], 0)
        # the roof stands out over the field: white on white has no shape without it
        under = [p for p, mat in m.rows if mat == "b" and outwards(p, (5, -1.5))[1] < -0.1]
        self.assertEqual(len(under), 2)

    def test_a_mansard_leans_in_on_every_side(self):
        class Boxed(Faces):
            def box(self, *_a, **_k):
                pass

        m = Boxed()
        forms.mansard(m, [(0, 0), (10, 0), (10, 8), (0, 8)], 3, 6, 1.5, (2, 1, 2, 1),
                      ("slate", "trim", "glass", "flat"))  # fmt: skip
        slates = [p for p, mat in m.rows if mat == "slate"]
        self.assertEqual(len(slates), 4)
        for pts in slates:
            side, up = outwards(pts, (5, 4))
            self.assertGreater(side, 0)
            self.assertGreater(up, 0)
        flat = next(p for p, mat in m.rows if mat == "flat")
        self.assertEqual(sorted({(round(x, 6), round(y, 6)) for x, y, _ in flat}),
                         [(1.5, 1.5), (1.5, 6.5), (8.5, 1.5), (8.5, 6.5)])  # fmt: skip
        for pts, mat in m.rows:
            if mat == "glass":
                self.assertGreater(outwards(pts, (5, 4))[0], 0)

    def test_a_hood_over_a_dormer_has_a_top_that_looks_up(self):
        m = Faces()
        forms.hood(m, lambda x, y: (x, -y), 10, 0.75, "slate", "trim")
        tops = [outwards(pts, (0, 0))[1] for pts, mat in m.rows if mat == "slate"]
        self.assertEqual(len(tops), 2)
        self.assertGreater(min(tops), 0)


if __name__ == "__main__":
    unittest.main()
