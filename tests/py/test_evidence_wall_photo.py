"""tools/evidence/wall_photo.py: a wall seen at a slant comes out straight, windows in metres."""

import importlib.util
import unittest
from pathlib import Path

try:
    import cv2
    import numpy as np
except ImportError:
    cv2 = None
TOOL = Path(__file__).resolve().parents[2] / "tools" / "evidence" / "wall_photo.py"


@unittest.skipIf(cv2 is None, "needs OpenCV")
class Facade(unittest.TestCase):
    def test_windows_on_a_slanting_photograph_are_measured(self):
        spec = importlib.util.spec_from_file_location("wall_photo_tool", TOOL)
        tool = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(tool)
        # a brick wall of 20 x 8 m with two rows of five windows, 1.2 x 1.8 m, 3.5 m apart
        wall = np.full((320, 800, 3), (70, 90, 170), np.uint8)
        for z in (1.0, 4.5):
            for i in range(5):
                s = 2.4 + 3.5 * i
                a, b = (
                    (round(s * 40), round((8 - z - 1.8) * 40)),
                    (round((s + 1.2) * 40), round((8 - z) * 40)),
                )
                cv2.rectangle(wall, a, (b[0] - 1, b[1] - 1), (80, 60, 40), -1)
        corners = [(120, 90), (900, 210), (880, 520), (100, 640)]
        turn = cv2.getPerspectiveTransform(
            np.float32([(0, 0), (800, 0), (800, 320), (0, 320)]), np.float32(corners)
        )
        photo = cv2.warpPerspective(wall, turn, (1000, 700), borderValue=(230, 200, 180))
        found = tool.openings(tool.straight(photo, corners, 20, 8))
        self.assertEqual(len(found), 10)
        for row, foot in zip(tool.rows(found), (1.0, 4.5), strict=True):
            for got, want in zip(row, (foot, 1.2, 1.8, 3.5, 5), strict=True):
                self.assertAlmostEqual(got, want, delta=0.12)


if __name__ == "__main__":
    unittest.main()
