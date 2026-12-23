"""The 2023 LiDAR in tools/evidence/fetch.py: the tiles a box needs, the brightness picture."""

import importlib.util
import tempfile
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("fetch", ROOT / "tools/evidence/fetch.py")
fetch = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(fetch)


class ScanTest(unittest.TestCase):
    def test_a_box_names_its_tiles(self):
        """The two tiles meet at x -268 m; the campus core lies in both."""
        self.assertEqual(fetch.scan_tiles(-450, -350, 350, 250), (["J5D5", "J5D6"], True))
        self.assertEqual(fetch.scan_tiles(-450, -350, -300, 250), (["J5D5"], True))
        names, whole = fetch.scan_tiles(-450, -350, 350, 2000)
        self.assertEqual((names, whole), (["J5D5", "J5D6"], False))

    def test_an_empty_cell_takes_its_neighbours_brightness(self):
        """Bright paving west, dark asphalt east, one cell without a return in each; a leaf over
        them does not count."""
        rows = []
        for i in range(10):
            for j in range(5):
                if (i, j) not in ((2, 2), (7, 2)):
                    rows.append(
                        [i * 0.2 + 0.1, j * 0.2 + 0.1, 0, 2, 1, 1, 2023, 200 if i < 5 else 30]
                    )
        rows.append([0.5, 0.5, 9, 5, 1, 2, 2023, 9000])
        grey = fetch.brightness(np.array(rows), 0, 0, 2, 1)
        self.assertEqual(grey.shape, (5, 10))
        self.assertEqual((grey[2, 2], grey[2, 7]), (200, 30))
        self.assertTrue((grey[:, :5] == 200).all() and (grey[:, 5:] == 30).all())

    def test_what_no_return_is_near_stays_black(self):
        """Under a roof the picture says nothing: it is filled for a metre and no further."""
        grey = fetch.brightness(np.array([[0.1, 0.1, 0, 2, 1, 1, 2023, 80]]), 0, 0, 2, 0.2)
        self.assertEqual(grey.tolist(), [[80.0] * 6 + [0.0] * 4])

    def test_the_grids_keep_the_ground_under_a_crown(self):
        """The top of a cell is its highest return, its ground the mean of the ground returns."""
        p = np.array(
            [
                [0.2, 0.2, 8, 5, 1, 2, 2023],
                [0.2, 0.2, 1, 2, 2, 2, 2023],
                [0.7, 0.2, 2, 2, 1, 1, 2023],
            ]
        )
        with tempfile.TemporaryDirectory() as d:
            fetch.grids(Path(d), p, 0, 0, 1, 0.5, 0.5)
            with np.load(Path(d) / "lidar.npz") as z:
                self.assertEqual(z["dsm"].tolist(), [[8, 2]])
                self.assertEqual(z["ground"].tolist(), [[1, 2]])
                self.assertEqual(len(z["pts"]), 3)


if __name__ == "__main__":
    unittest.main()
