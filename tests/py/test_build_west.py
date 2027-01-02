"""The far ground west and north of the campus (tools/farview/build_west.py), on a made-up land."""

import sys
import unittest
from pathlib import Path

try:
    import numpy as np
    from PIL import Image  # noqa: F401
    from scipy.spatial import Delaunay  # noqa: F401
except ImportError as gone:
    raise unittest.SkipTest(f"{gone.name} is not installed") from None

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools" / "farview"))
import build_west as west  # noqa: E402


def land(x, z):
    return 60 + 40 * np.sin(x / 900) * np.cos(z / 1300) - x / 200


def make():
    x, z = np.meshgrid(np.arange(-9990, 22000, 120.0), np.arange(-9990, 18000, 120.0))
    keep = (x < -1000) | (z < -3000)
    x, z = x[keep], z[keep]
    ground = np.column_stack([x, land(x, z), z])
    side = [(-1414.0, v) for v in [*np.linspace(-3330, -1890, 9), *np.linspace(1890, 17910, 60)]]
    side += [(v, -3330.0) for v in np.linspace(-1414, 23336, 90)]
    rim = np.unique(np.array([(a, land(a, b), b) for a, b in side]), axis=0)
    return rim, west.build(rim, ground)


def edges(faces):
    pairs = np.sort(np.concatenate([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]]), axis=1)
    return np.unique(pairs, axis=0, return_counts=True)


class West(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.made = make()

    def test_it_has_every_corner_of_the_old_rim(self):
        rim, (points, _) = self.made
        gap = np.abs(points[None] - rim[:, None]).max(2).min(1)
        self.assertTrue(gap.max() < 0.001)

    def test_no_crack_inside_and_every_triangle_faces_up(self):
        rim, (points, faces) = self.made
        pairs, used = edges(faces)
        self.assertEqual(used.max(), 2)
        x, z = points[pairs][:, :, 0], points[pairs][:, :, 2]
        west_side = (np.ptp(x, 1) < 0.01) & (np.abs(x[:, 0] + 1414) < 0.01)
        north_side = (np.ptp(z, 1) < 0.01) & (np.abs(z[:, 0] + 3330) < 0.01)
        # where the two parts meet, no edge is open
        self.assertFalse(((used == 1) & north_side & (x.max(1) < -1413)).any())
        # on the old rim every edge joins two neighbours of it, so no gap opens there
        left = np.sort(rim[np.abs(rim[:, 0] + 1414) < 0.01][:, 2])
        for a, b in np.sort(z[west_side & (used == 1)], 1):
            self.assertEqual(np.searchsorted(left, b - 0.01) - np.searchsorted(left, a - 0.01), 1)
        self.assertTrue((west.normals(points, faces)[:, 1] > 0).all())

    def test_it_stays_within_its_slack_and_goes_under_the_skirt(self):
        _, (points, faces) = self.made
        mid = points[faces].mean(1)
        off = np.abs(mid[:, 1] - land(mid[:, 0], mid[:, 2]))
        free = (mid[:, 0] < -west.SKIRT - 300) | (np.abs(mid[:, 2]) > west.SKIRT + 300)
        far = west.slack(np.hypot(mid[:, 0], mid[:, 2]))
        self.assertTrue(np.quantile((off / far)[free], 0.95) < 1.5)
        deep = (points[:, 0] > -west.SKIRT + west.LAP) & (
            np.abs(points[:, 2]) < west.SKIRT - west.LAP
        )
        under = points[deep & (points[:, 0] < -1414 - 1)]
        self.assertTrue((under[:, 1] < land(under[:, 0], under[:, 2]) - west.UNDER + 0.01).all())


if __name__ == "__main__":
    unittest.main()
