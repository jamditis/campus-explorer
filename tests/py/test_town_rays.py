"""The rays that look for slits in the town's walls (town_rays.py) find one, and only a real one."""

import importlib.util
import pathlib
import sys
import types
import unittest

HERE = pathlib.Path(__file__).resolve().parent
HAS_NUMPY = bool(importlib.util.find_spec("numpy"))
if HAS_NUMPY:
    sys.path.insert(0, str(HERE))
    from town_rays import seen_into


def box(slit=0.0):
    """Four walls of 10 by 10 m, 8 m high, in two leaves each with `slit` metres between them."""
    c = [(0, 0), (10, 0), (10, 10), (0, 10)]
    pos, idx = [], []
    for (x0, y0), (x1, y1) in zip(c, c[1:] + c[:1], strict=True):
        half = slit / 20
        for a, b in ((0.0, 0.37 - half), (0.37 + half, 1.0)):
            p, q = (((x0 + (x1 - x0) * t), (y0 + (y1 - y0) * t)) for t in (a, b))
            k = len(pos)
            pos += [(*p, 0.0), (*q, 0.0), (*q, 8.0), (*p, 8.0)]
            idx += [k, k + 1, k + 2, k, k + 2, k + 3]
    return types.SimpleNamespace(parts={"wall": (pos, None, idx)})


@unittest.skipUnless(HAS_NUMPY, "needs numpy")
class Rays(unittest.TestCase):
    def test_a_closed_box_shows_nothing(self):
        self.assertEqual(seen_into(box(), (1.0, 4.0, 7.0)), [])

    def test_a_slit_is_found(self):
        self.assertTrue(seen_into(box(0.5), (1.0, 4.0, 7.0)))

    def test_a_missing_wall_is_found(self):
        m = box()
        pos, _, idx = m.parts["wall"]
        m.parts["wall"] = (pos, None, idx[12:])
        self.assertGreater(len(seen_into(m, (1.0, 4.0))), 10)


if __name__ == "__main__":
    unittest.main()
