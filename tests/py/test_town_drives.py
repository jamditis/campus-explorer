"""The drives that are read off the aerial (tools/town/bloomfield/drives.py)."""

import importlib.util
import sys
import unittest
from pathlib import Path

LIBS = all(importlib.util.find_spec(n) for n in ("numpy", "shapely"))
TOWN = Path(__file__).parents[2] / "tools" / "town"
sys.path[:0] = [str(TOWN), str(TOWN / "bloomfield"), str(TOWN / "bloomfield" / "hand")]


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

    def test_an_opening_for_air_over_a_sill_is_no_way_in_for_cars(self):
        import mesh
        import royal

        m = mesh.Mesh()
        stone = ("wall", "tan", "#ccbb99")
        f = royal.Face(m, (0, 0), (20, 0), 30.0, {"tan": stone, "frame": stone})
        f.pierced(-1.0, 5.0, [(1, 7, -0.1, 3.0), (10, 16, 0.9, 3.0)], "tan", 5.0)
        self.assertEqual([round(g[0][0], 2) for g in m.gates], [4.0])

    def test_a_way_for_cars_runs_from_the_street_to_the_wall(self):
        import drives
        from shapely.geometry import LineString, Point, Polygon, box

        for ring, _, mid in drives.WAYS:
            (ax, ay), (bx, by), (cx, cy), (ex, ey) = ring
            street = LineString([(3 * cx - 2 * ex, 3 * cy - 2 * ey),
                                 (3 * ex - 2 * cx, 3 * ey - 2 * cy)]).buffer(6)  # fmt: skip
            here = Polygon(ring).buffer(20)
            d = {k: Polygon() for k in ("white", "yellow", "lot", "yard", "stall", "lawn")}
            d |= {"road": street, "pave": here.difference(street)}
            out = drives.ways(d)
            drawn = out["road"] | out["white"]
            inside = Point((ax + bx) / 2, (ay + by) / 2).buffer(0.3)
            one = [g for g in getattr(drawn, "geoms", [drawn]) if g.intersects(street)]
            self.assertEqual(len(one), 1)
            self.assertTrue(one[0].intersects(inside))
            self.assertLess(out["pave"].intersection(Polygon(ring)).area, 0.01)
            lines = out["white"].intersection(box(*Polygon(ring).buffer(2).bounds))
            n = len([g for g in getattr(lines, "geoms", [lines]) if g.area > 0])
            self.assertEqual(n, 2 if mid else 0)  # of the walk across


if __name__ == "__main__":
    unittest.main()
