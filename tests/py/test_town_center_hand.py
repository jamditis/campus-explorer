"""Buildings of Bloomfield's center made by hand (tools/town/bloomfield/hand): closed walls, and
the heights of the scan."""

import importlib.util
import sys
import unittest
from pathlib import Path

HAS_LIBS = all(importlib.util.find_spec(n) for n in ("shapely", "matplotlib", "numpy"))
TOWN = Path(__file__).resolve().parents[2] / "tools" / "town"
if HAS_LIBS:
    sys.path[:0] = [str(TOWN), str(TOWN / "bloomfield")]
    import byhand
    import mesh
    from town_rays import seen_into, top_at


def made(name):
    return next(k for k in byhand.modules(TOWN / "bloomfield") if k.__name__ == f"hand_{name}")


@unittest.skipUnless(HAS_LIBS, "needs shapely, numpy and matplotlib")
class Center(unittest.TestCase):
    def closed(self, part, site, heights, tops):
        m = mesh.Mesh()
        part(m)
        at = site(m)
        self.assertLessEqual(len(seen_into(m, [at.z(h) for h in heights])), 1)  # one grazes an edge
        for s, d, h in tops:
            self.assertAlmostEqual(top_at(m, *at.at(s, d)), at.z(h), delta=0.3)

    def test_park_place(self):
        c = made("parkplace")
        self.closed(c.flats, c.flats_site, (3.0, 7.5, 12.0, 14.9), [(5.0, 5.0, 14.5)])
        self.closed(c.house, c.house_site, (2.5, 6.0, 8.5, 10.6, 12.0), [(5.0, 6.0, 12.15)])

    def test_the_parish_schools(self):
        c = made("parish")
        self.closed(c.hall, c.hall_site, (1.0, 5.0, 11.0, 14.0), [(6.68, 15.0, 15.3)])
        self.closed(c.school, c.school_site, (2.0, 6.0, 9.0, 11.2, 14.0), [(9.93, 14.0, 16.7)])

    def test_the_manse_and_the_parish_house(self):
        c = made("manse")  # heights in feet
        self.closed(
            c.manse, c.manse_site, (2, 6, 9, 14, 18, 22, 26, 29, 33, 36), [(22, 15.17, 37.1)]
        )
        self.closed(c.parish, c.parish_site, (2, 6, 10, 13, 15, 17, 20, 24, 28), [])


if __name__ == "__main__":
    unittest.main()
