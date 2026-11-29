"""tools/evidence/windows.py: each side's wall from a probe of a synthetic shell.

Needs numpy (the test is skipped where it is missing).
"""

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "evidence"))

try:
    import numpy as np
    import windows
except ImportError:  # no numpy on this machine
    np = windows = None

OUTLINE = [[0, 0], [20, 0], [20, 10], [0, 10]]


def quad(a, b, z0, z1):
    """Two triangles of an upright wall from (x, y) a to b, z0 to z1."""
    p = [(*a, z0), (*b, z0), (*b, z1), (*a, z1)]
    return [[p[0], p[1], p[2]], [p[0], p[2], p[3]]]


def dump(folder, walls, glass=()):
    """A dump_tiles folder of one shell: `walls` and `glass` as lists of quads."""
    tris, entries = [], []
    for name, quads in (("Shell_walls", walls), ("Shell_glass", glass)):
        t = [tri for q in quads for tri in q]
        if t:
            entries.append(
                dict(
                    tile="t_0_0.glb",
                    mesh=name,
                    material="Glass_clear" if "glass" in name else "Wall",
                    offset=len(tris),
                    tris=len(t),
                    instanced=False,
                )
            )
            tris += t
    np.array(tris, np.float32).tofile(folder / "tiles.bin")
    (folder / "tiles.json").write_text(json.dumps(dict(entries=entries)))


def shell(north):
    """The four facades: 0.1 m inside the outline, the north one `north` metres in."""
    return [
        quad((0, 0.1), (20, 0.1), 100, 112),
        quad((19.9, 0), (19.9, 10), 100, 112),
        quad((20, 10 - north), (0, 10 - north), 100, 112),
        quad((0.1, 10), (0.1, 0), 100, 112),
    ]


@unittest.skipIf(np is None, "numpy is not installed")
class Facades(unittest.TestCase):
    def test_sides_that_barely_turn_are_one_facade(self):
        ring = [(0, 0), (10, 0.01), (20, 0), (20, 10), (0, 10)]
        self.assertEqual(windows.facades(ring), [0, 0, 1, 2, 3])

    def test_one_facade_shares_one_wall(self):
        ring = [(0, 0), (10, 0.01), (20, 0), (20, 10), (0, 10)]
        tri = np.array(
            [t for q in shell(2.0)[:1] + [quad((0, 0.1), (20, 0.1), 100, 112)] for t in q], float
        )
        heights = [[(101.0, 0.0, 30.0)] for _ in ring]
        d = windows.side_depths(tri, ring, heights)
        self.assertEqual(d[0], d[1])


@unittest.skipIf(np is None, "numpy is not installed")
class SideWalls(unittest.TestCase):
    def plan(self, folder, north, glass=()):
        dump(folder, shell(north), glass)
        plan = dict(
            rough=[
                dict(
                    name="T",
                    outline=OUTLINE,
                    levels=[dict(level=1, floor=100.0), dict(level=2, floor=104.0)],
                    roof=108.0,
                )
            ]
        )
        f = folder / "interior.json"
        f.write_text(json.dumps(plan))
        windows.main([str(f), "T", str(folder), "a test"])
        return json.loads(f.read_text())["rough"][0]

    def test_one_deep_side_moves_only_its_own_wall(self):
        with tempfile.TemporaryDirectory() as d:
            r = self.plan(Path(d), 2.0)
        got = [w["wall"] for w in r["walls"]]
        self.assertEqual(got, [0.3, 0.3, 2.2, 0.3])
        self.assertNotIn("capped", r["walls_evidence"])

    def test_a_side_deeper_than_the_cap_is_capped_and_named(self):
        with tempfile.TemporaryDirectory() as d:
            r = self.plan(Path(d), 2.95)
        self.assertEqual(r["walls"][2]["wall"], windows.CAP)
        self.assertIn("sides [2] capped", r["walls_evidence"])

    def test_a_facade_past_the_cap_is_capped_and_named(self):
        with tempfile.TemporaryDirectory() as d:
            r = self.plan(Path(d), 3.4)
        self.assertEqual(r["walls"][2]["wall"], windows.CAP)
        self.assertIn("sides [2] capped", r["walls_evidence"])

    def test_one_recessed_window_does_not_move_its_side(self):
        # three windows in the south face's plane, one recessed 1 m: the side follows the facade
        glass = [
            quad((1, 0.1), (4, 0.1), 101, 103),
            quad((6, 0.1), (9, 0.1), 101, 103),
            quad((11, 0.1), (14, 0.1), 101, 103),
            quad((16, 1.0), (19, 1.0), 101, 103),
        ]
        with tempfile.TemporaryDirectory() as d:
            r = self.plan(Path(d), 2.0, glass)
        self.assertEqual(len(r["windows"]), 4)
        self.assertEqual(r["walls"][0]["wall"], 0.3)

    def test_the_lining_stands_behind_a_sides_window_glass(self):
        # glass set 0.8 m back in the south face, wide and tall enough to be a window
        glass = [quad((4, 0.8), (16, 0.8), 101, 103)]
        with tempfile.TemporaryDirectory() as d:
            r = self.plan(Path(d), 2.0, glass)
        self.assertEqual(len(r["windows"]), 1)
        self.assertEqual(r["walls"][0]["wall"], 1.0)


if __name__ == "__main__":
    unittest.main()
