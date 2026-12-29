"""The tracks of Bloomfield for the viewer's trains (tools/town/bloomfield/rails.py)."""

import importlib.util
import json
import pathlib
import sys
import unittest

HAS_SHAPELY = importlib.util.find_spec("shapely") is not None
TOWN = pathlib.Path(__file__).resolve().parents[2] / "tools" / "town"


@unittest.skipUnless(HAS_SHAPELY, "needs shapely")
class TheTracks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sys.path[:0] = [str(TOWN), str(TOWN / "bloomfield")]
        import rails

        plan = json.loads((TOWN / "bloomfield" / "plan.json").read_text())
        cls.routes = rails.routes(plan["rails"], lambda _x, _y: 40.0, (0.0, 0.0))

    def test_each_way_passes_both_stations_in_its_order(self):
        out, back = (self.routes[k]["stops"] for k in ("outBloomfield", "inBloomfield"))
        self.assertLess(out["bloomfield"]["at"], out["glenridge"]["at"])
        self.assertLess(back["glenridge"]["at"], back["bloomfield"]["at"])
        self.assertAlmostEqual(out["glenridge"]["at"] - out["bloomfield"]["at"], 930, delta=25)

    def test_trains_keep_right(self):
        """Side by side, the way out lies east of the way in, as the line runs north."""
        out, back = (self.routes[k]["points"] for k in ("outBloomfield", "inBloomfield"))
        for i in range(3, len(out) - 3, 30):
            x, z = out[i], out[i + 2]
            near = min((abs(back[j + 2] - z), back[j]) for j in range(3, len(back) - 3, 3))
            self.assertGreater(x, near[1] + 1)

    def test_the_way_has_no_jump(self):
        for r in self.routes.values():
            p = r["points"]
            for i in range(6, len(p) - 6, 3):
                step = ((p[i] - p[i - 3]) ** 2 + (p[i + 2] - p[i - 1]) ** 2) ** 0.5
                self.assertLess(step, 10)
                self.assertGreater(step, 5)


if __name__ == "__main__":
    unittest.main()
