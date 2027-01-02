"""The places with things on them on the campus in Montclair (tools/town/montclair/rooms)."""

import importlib.util
import json
import math
import sys
import unittest
from pathlib import Path

HAS_LIBS = all(importlib.util.find_spec(n) for n in ("shapely", "matplotlib", "numpy"))
ROOT = Path(__file__).resolve().parents[2]
TOWN = ROOT / "tools" / "town"
if HAS_LIBS:
    sys.path[:0] = [str(TOWN), str(TOWN / "montclair")]
    import build
    import rooms


@unittest.skipUnless(HAS_LIBS, "needs shapely, numpy and matplotlib")
class StudioCameras(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        place = TOWN / "montclair"
        cls.module = rooms.modules(place, ["studio_cameras"])["studio_cameras"]
        cls.room = cls.module.room(None)
        cls.m, cls.wrong = rooms.model(cls.room, build.read(place, "place"))

    def test_they_are_whole_and_hang_over_everybody_s_head(self):
        self.assertEqual(self.wrong, [])
        low = min(p[2] for pos, _, _ in self.m.parts.values() for p in pos)
        self.assertGreater(low, self.module.FLOOR + 2.3)
        self.assertLess(low, self.module.FLOOR + self.module.LOW + 0.05)

    def test_each_looks_at_the_desk_in_the_middle_of_its_way(self):
        moves = {k[3] for k in self.m.parts if k[3]}
        self.assertEqual(len(moves), 2)
        for _, said in moves:
            move = json.loads(said)["move"]
            x, y = move["hinge"][:2]
            lens = [
                p
                for key, (pos, _, _) in self.m.parts.items()
                if key[3] and key[3][1] == said and key[0] == self.module.GLASS
                for p in pos
            ]
            at = [sum(p[k] for p in lens) / len(lens) for k in (0, 1)]
            way = math.atan2(at[1] - y, at[0] - x) + math.radians(move["open"] / 2)
            desk = math.atan2(self.module.DESK[1] - y, self.module.DESK[0] - x)
            self.assertAlmostEqual(math.cos(way - desk), 1.0, places=3)


if __name__ == "__main__":
    unittest.main()
