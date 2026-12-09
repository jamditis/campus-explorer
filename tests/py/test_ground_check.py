"""tools/evidence/ground_check.py: holes, steps and sunken ground on a grid."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools/evidence"))
import ground_check as gc  # noqa: E402


def quads(x0, y0, x1, y1, z, n=1.0):
    """Triangles of a level square, in n-metre quads."""
    out = []
    for x in np.arange(x0, x1, n):
        for y in np.arange(y0, y1, n):
            a, b, c, d = (x, y, z), (x + n, y, z), (x + n, y + n, z), (x, y + n, z)
            out += [(a, b, c), (a, c, d)]
    return np.array(out, np.float32)


def dump(dirpath, parts, box):
    """A triangle dump like dump_tiles.mjs writes: parts are (mesh, triangles)."""
    entries, off, blobs = [], 0, []
    for mesh, t in parts:
        entries.append(
            dict(
                tile="t_0_0.glb",
                mesh=mesh,
                node=mesh,
                material="lawn",
                color=[1, 1, 1, 1],
                cat="grass",
                alpha="OPAQUE",
                instanced=False,
                offset=off,
                tris=len(t),
            )
        )
        off += len(t)
        blobs.append(t)
    (dirpath / "tiles.json").write_text(json.dumps(dict(box=box, entries=entries)))
    np.concatenate(blobs).astype(np.float32).tofile(dirpath / "tiles.bin")


class TopSurface(unittest.TestCase):
    def test_the_top_of_two_layers_is_kept_and_rows_run_north_to_south(self):
        t = np.concatenate([quads(0, 0, 4, 4, 1.0), quads(0, 2, 4, 4, 3.0)])
        top = gc.top_surface(t, 0, 0, 8, 8, 0.5)
        self.assertTrue(np.all(top[:4] == 3.0))  # the north half (rows 0 to 3) is the upper layer
        self.assertTrue(np.all(top[4:] == 1.0))

    def test_a_large_triangle_covers_every_cell_under_it(self):
        t = np.array([[(0, 0, 2), (40, 0, 2), (0, 40, 2)]], np.float32)
        top = gc.top_surface(t, 0, 0, 80, 80, 0.5)
        self.assertEqual(
            int(np.isfinite(top).sum()), 80 * 81 // 2
        )  # centres (i+0.5, j+0.5) with i + j <= 79, the edge included

    def test_no_triangles_give_no_ground(self):
        self.assertTrue(np.isnan(gc.top_surface(np.zeros((0, 3, 3)), 0, 0, 3, 3, 1.0)).all())


class Fill(unittest.TestCase):
    def test_a_gap_in_the_lidar_takes_its_neighbours_heights(self):
        a = np.full((5, 5), 2.0)
        a[2, 2] = np.nan
        a[0, :] = np.nan
        out = gc.fill(a)
        self.assertTrue(np.isfinite(out).all())
        self.assertAlmostEqual(out[2, 2], 2.0)


class Findings(unittest.TestCase):
    def run_check(self, parts, lidar=None):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            dump(d, parts, [0, 0, 20, 20])
            lp = None
            if lidar is not None:
                lp = d / "lidar.npz"
                np.savez(lp, ground=lidar, box=np.array([0, 0, 20, 20, 0.5]))
            out, _ = gc.check(d, str(lp) if lp else None)
            return out["found"]

    def test_a_cut_with_nothing_put_back_is_a_hole(self):
        ground = [
            t
            for t in quads(0, 0, 20, 20, 100.0)
            if not (8 <= t[:, 0].mean() <= 11 and 8 <= t[:, 1].mean() <= 11)
        ]
        found = self.run_check(
            [
                ("Terrain_LiDAR_DTM_1m_pf", np.array(ground)),
                ("Context_skirt_3DEP", quads(0, 0, 20, 20, 99.0)),
            ]
        )
        self.assertEqual([f["kind"] for f in found], ["hole"])
        self.assertAlmostEqual(found[0]["x"], 9.5, delta=0.5)
        self.assertAlmostEqual(found[0]["y"], 9.5, delta=0.5)

    def test_a_trench_is_a_step_and_sunk_but_a_wall_in_the_lidar_is_not(self):
        base = [t for t in quads(0, 0, 20, 20, 100.0) if not (5 <= t[:, 0].mean() <= 8)]
        trench = quads(5, 0, 8, 20, 97.5)
        lidar = np.full((40, 40), 100.0)
        found = self.run_check(
            [("Terrain_LiDAR_DTM_1m_pf", np.concatenate([np.array(base), trench]))], lidar
        )
        kinds = sorted({f["kind"] for f in found})
        self.assertEqual(kinds, ["step", "sunk"])
        self.assertTrue(all(f["dz"] >= 2.4 for f in found))
        # the same ground where the LiDAR has the same drop: a real retaining wall, no finding
        lidar[:, 10:16] = 97.5
        self.assertEqual(
            self.run_check(
                [("Terrain_LiDAR_DTM_1m_pf", np.concatenate([np.array(base), trench]))], lidar
            ),
            [],
        )

    def test_a_curb_height_is_not_a_step(self):
        found = self.run_check(
            [
                ("Terrain_LiDAR_DTM_1m_pf", quads(0, 0, 10, 20, 100.0)),
                ("Terrain_LiDAR_DTM_1m_pf", quads(10, 0, 20, 20, 100.15)),
            ]
        )
        self.assertEqual(found, [])

    def test_the_skirt_and_instances_are_not_ground(self):
        self.assertFalse(
            gc.is_ground(
                dict(mesh="Context_skirt_3DEP_ortho_4km", material="grass", instanced=False)
            )
        )
        self.assertFalse(
            gc.is_ground(dict(mesh="SW_ground_streets_asphalt", material="a", instanced=True))
        )
        self.assertTrue(
            gc.is_ground(
                dict(mesh="SW_ground_streets_asphalt_-1_-2", material="a", instanced=False)
            )
        )


if __name__ == "__main__":
    unittest.main()
