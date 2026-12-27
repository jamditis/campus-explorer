"""Tree finding in a canopy height grid (tools/evidence/trees.py).

Needs numpy and Pillow (the test is skipped where they are missing; CI installs them).
"""

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "evidence"))

try:
    import numpy as np
    import trees
except ImportError:  # no numpy or Pillow on this machine
    np = None

CELL = 0.5


def crown(grid, x, y, height, radius, every=2):
    """A leaf-off crown: scattered returns on a dome, `every`th cell only."""
    for j in range(grid.shape[0]):
        for i in range(grid.shape[1]):
            d = ((i * CELL - x) ** 2 + (j * CELL - y) ** 2) ** 0.5
            if d <= radius and (i + j) % every == 0:
                grid[j, i] = max(grid[j, i], height * (1 - 0.5 * (d / radius) ** 2))


@unittest.skipIf(np is None, "numpy and Pillow are not installed")
class Peaks(unittest.TestCase):
    def test_two_trees_are_found_once_each_with_their_heights(self):
        g = np.zeros((120, 120))
        crown(g, 15, 15, 18.0, 5.0)
        crown(g, 40, 30, 12.0, 4.0)
        found = trees.peaks(g, CELL)
        self.assertEqual(len(found), 2)
        (j0, i0, z0), (j1, i1, z1) = found  # tallest first
        self.assertAlmostEqual(z0, 18.0, delta=0.5)
        self.assertAlmostEqual(z1, 12.0, delta=0.5)
        self.assertLess(abs(i0 * CELL - 15) + abs(j0 * CELL - 15), 2.5)
        self.assertLess(abs(i1 * CELL - 40) + abs(j1 * CELL - 30), 2.5)

    def test_a_pole_is_not_a_tree(self):
        g = np.zeros((80, 80))
        g[40, 40] = 11.0  # one tall return, nothing round it
        self.assertEqual(trees.peaks(g, CELL), [])

    def test_low_growth_and_missing_cells_are_ignored(self):
        g = np.full((80, 80), np.nan)
        crown(g, 20, 20, 3.0, 4.0)  # a shrub, below the 5 m limit
        self.assertEqual(trees.peaks(g, CELL), [])

    def test_fill_takes_values_from_neighbours(self):
        g = np.full((6, 6), 100.0)
        g[2:4, 2:4] = np.nan
        self.assertTrue(np.allclose(trees.fill(g), 100.0))


@unittest.skipIf(np is None, "numpy and Pillow are not installed")
class Existing(unittest.TestCase):
    def test_a_street_is_not_a_tree(self):
        for name in ("Tree_RedMaple_LOD1_v2Oct", "ShrubLeafCard", "Context tree crowns", "tree_12"):
            self.assertTrue(trees.is_vegetation(name), name)
        for name in ("MID_streets_20261015ae_me", "MID_streets_far_20261015ag_me", "Roads_asphalt"):
            self.assertFalse(trees.is_vegetation(name), name)


class MappedBuildings(unittest.TestCase):
    def test_closed_building_ways_become_rings(self):
        osm = dict(
            elements=[
                dict(type="node", id=1, x=0.0, y=0.0),
                dict(type="node", id=2, x=4.0, y=0.0),
                dict(type="node", id=3, x=4.0, y=3.0),
                dict(type="node", id=4, x=0.0, y=3.0),
                dict(type="way", id=9, nodes=[1, 2, 3, 4, 1], tags=dict(building="yes")),
                dict(type="way", id=10, nodes=[1, 2, 3], tags=dict(highway="footway")),
                dict(type="way", id=11, nodes=[1, 2, 3], tags=dict(building="yes")),  # open
            ]
        )
        self.assertEqual(
            trees.mapped_buildings(osm), [[(0.0, 0.0), (4.0, 0.0), (4.0, 3.0), (0.0, 3.0)]]
        )


@unittest.skipIf(np is None, "numpy and Pillow are not installed")
class OnSurface(unittest.TestCase):
    def test_a_tree_in_a_hole_of_the_water_is_not_on_the_water(self):
        square = [(0.0, 0.0), (10.0, 0.0), (10.0, 10.0), (0.0, 10.0)]
        hole = [(4.0, 4.0), (6.0, 4.0), (6.0, 6.0), (4.0, 6.0)]
        pond = [dict(kind="water", ring=square, holes=[hole])]
        self.assertTrue(trees.on_surface(pond, 2.0, 2.0))
        self.assertFalse(trees.on_surface(pond, 5.0, 5.0))
        self.assertFalse(trees.on_surface(pond, 12.0, 5.0))
        self.assertTrue(trees.on_surface([dict(kind="asphalt", ring=square)], 5.0, 5.0))


class TreeRoom(unittest.TestCase):
    """No trunk in a building, stand, wall or fence, and no crown wider than its room (#243)."""

    def setUp(self):
        sys.path.insert(0, str(ROOT / "blender" / "scripted"))
        import geom

        self.geom = geom

    def test_a_trunk_in_a_retaining_wall_has_no_room(self):
        # the descent's retaining wall 6 and the LiDAR beech (Tree_125) 0.37 m from it
        wall = [[380.7, 695.39], [382.31, 695.11], [383.94, 695.02]]
        _, to_wall = self.geom.tree_room(382.2, 694.8, [], [wall])
        self.assertLess(to_wall, self.geom.TRUNK_CLEAR)
        _, to_wall = self.geom.tree_room(382.2, 692.0, [], [wall])
        self.assertGreater(to_wall, self.geom.TRUNK_CLEAR)

    def test_a_closed_fence_keeps_its_closing_side(self):
        pen = dict(path=[[0.0, 0.0], [10.0, 0.0], [10.0, 10.0], [0.0, 10.0]], closed=True)
        _, to_fence = self.geom.tree_room(0.3, 5.0, [], self.geom.fence_lines([pen]))
        self.assertAlmostEqual(to_fence, 0.3)

    def test_a_hedge_is_no_obstacle_to_a_tree(self):
        row = dict(kind="hedge", path=[[0.0, 0.0], [10.0, 0.0]])
        wall = dict(kind="wall_stone", path=[[0.0, 4.0], [10.0, 4.0]])
        lines = self.geom.fence_lines([row, wall], hedges=False)
        self.assertEqual(len(lines), 1)
        self.assertAlmostEqual(self.geom.tree_room(5.0, 0.2, [], lines)[1], 3.8)
        self.assertEqual(len(self.geom.fence_lines([row, wall])), 2)

    def test_a_trunk_inside_a_building_has_none_and_one_beside_it_the_gap(self):
        hall = [(0.0, 0.0), (10.0, 0.0), (10.0, 10.0), (0.0, 10.0)]
        self.assertEqual(self.geom.tree_room(5.0, 5.0, [hall], [])[0], 0.0)
        self.assertAlmostEqual(self.geom.tree_room(13.0, 5.0, [hall], [])[0], 3.0)
        self.assertEqual(self.geom.tree_room(13.0, 5.0, [], []), (float("inf"), float("inf")))

    def test_a_crown_stops_at_a_building_unless_it_stands_over_its_roof(self):
        reach = self.geom.tree_reach
        self.assertEqual(reach(dict(crown=16.0), 7.0, 3.0), 3.0)
        self.assertEqual(reach(dict(crown=4.0), 7.0, 3.0), 2.0)
        self.assertEqual(reach({}, 7.0, 3.0), 3.0)
        self.assertEqual(reach({}, 7.0, float("inf")), 7.0)
        self.assertEqual(reach(dict(crown=16.0, over_roofs=True), 7.0, 3.0), 8.0)

    def test_a_building_drawn_as_blocks_in_its_own_frame_keeps_a_crown_out_too(self):
        # the shop of the Exxon on US 46 and the maple behind it, whose crown went into its roof
        from facade.lines import block_rings

        area = ROOT / "blender" / "scripted" / "route46"
        plan = {n: json.loads((area / f"{n}.json").read_text()) for n in ("station", "planting")}
        shop = next(b for b in plan["station"]["buildings"] if b["name"] == "Station_shop")
        rings = block_rings(shop)
        self.assertEqual(len(rings), len(shop["blocks"]))
        maple = next(p for p in plan["planting"]["points"] if p["name"] == "Tree_015")
        room, _ = self.geom.tree_room(*maple["at"], rings, [])
        self.assertAlmostEqual(room, 2.7, delta=0.1)
        # blocks of another form (a ring, sizes of parts) are not read: such a building has its own
        self.assertEqual(block_rings(dict(shop, blocks=[dict(ring=[[0, 0], [1, 0], [1, 1]])])), [])
        self.assertEqual(block_rings(dict(shop, blocks={"south": 1})), [])
        self.assertEqual(block_rings(dict(name="wall", ring=[[0, 0], [1, 0], [1, 1]])), [])


if __name__ == "__main__":
    unittest.main()
