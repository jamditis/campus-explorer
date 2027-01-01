"""The drives that are read off the aerial (tools/town/bloomfield/drives.py)."""

import importlib.util
import sys
import unittest
from pathlib import Path

LIBS = all(importlib.util.find_spec(n) for n in ("numpy", "shapely"))
TOWN = Path(__file__).parents[2] / "tools" / "town"
sys.path[:0] = [str(TOWN), str(TOWN / "bloomfield")]


@unittest.skipUnless(LIBS, "needs numpy and shapely")
class Drives(unittest.TestCase):
    def test_a_bent_drive_keeps_its_width_and_ends(self):
        import drives

        for name, (line, wide) in drives.BENT.items():
            way = drives.eased(line)
            self.assertEqual(way.coords[0], line[0], name)
            self.assertEqual(way.coords[-1], line[-1], name)
            shape = way.buffer(wide / 2, cap_style="flat")
            self.assertEqual(shape.geom_type, "Polygon", name)
            self.assertAlmostEqual(shape.area / way.length, wide, delta=0.02, msg=name)

    def test_the_drives_leave_the_lawn_and_the_walks_whole(self):
        import drives
        from shapely.geometry import Polygon, box

        empty = Polygon()
        here = box(95, 90, 195, 170)
        d = {k: empty for k in ("road", "white", "yellow", "pave", "lot", "yard")} | {"lawn": here}
        out = drives.redraw(d)
        both = out["yard"].intersection(here)
        self.assertLess(both.intersection(out["lawn"]).area, 1e-6)
        total = sum(out[k].intersection(here).area for k in ("yard", "lawn", "pave", "lot"))
        self.assertAlmostEqual(total, here.area, places=3)


if __name__ == "__main__":
    unittest.main()
