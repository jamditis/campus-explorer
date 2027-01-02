"""The trees of the land round a town stand free of what people use there (tools/town/woods.py)."""

import importlib.util
import sys
import unittest
from pathlib import Path

HAS_LIBS = all(importlib.util.find_spec(n) for n in ("shapely", "numpy"))
TOWN = Path(__file__).resolve().parents[2] / "tools" / "town"
if HAS_LIBS:
    sys.path.insert(0, str(TOWN))
    import numpy as np
    import outskirts
    import shapely
    import woods

ROWS = [
    (150.0, 50.0, 3.0, 12.0),  # free
    (200.5, 49.0, 3.0, 12.0),  # over the edge of a street
    (210.0, 50.0, 3.0, 12.0),  # in the middle of a wide one
    (50.0, 50.0, 3.0, 12.0),  # in the town
    (900.0, 50.0, 3.0, 12.0),  # past the land
]


@unittest.skipUnless(HAS_LIBS, "needs shapely and numpy")
class Woods(unittest.TestCase):
    def test_no_trunk_stands_on_a_street_or_in_the_town(self):
        core, street = shapely.box(0, 0, 100, 100), shapely.box(200, -500, 220, 500)
        rows = woods.stand(np.array(ROWS), street, core, 400)
        self.assertEqual(2, len(rows))
        at = shapely.points(rows[:, :2])
        self.assertTrue((shapely.distance(street, at) >= woods.ROOM - 1e-6).all())
        self.assertAlmostEqual(200 - woods.ROOM, rows[1, 0])

    def test_a_track_goes_straight_on_past_its_ends(self):
        way = outskirts.onward([(0, 0), (0, 300)])
        self.assertEqual([(0, -240), (0, 0), (0, 300), (0, 540)], list(way.coords))

    def test_a_list_comes_back_from_its_text(self):
        corner = (-2530.0, -9490.0)
        rows = np.array([(-2500.3, -9400.7, 3.5, 12.25), (1200.1, -9490.0, 9.125, 30.0)])
        back = woods.unpack(woods.pack(rows, corner), corner)
        self.assertLess(abs(back - rows).max(), 0.07)

    def test_the_land_of_bloomfield_is_wooded(self):
        rows = woods.read(TOWN / "bloomfield")
        self.assertGreater(len(rows), 20000)
        self.assertTrue((rows[:, 3] > 2).all() and (rows[:, 3] < 50).all())


if __name__ == "__main__":
    unittest.main()
