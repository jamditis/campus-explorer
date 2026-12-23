"""The names the web export leaves out of every tile (tools/web-export/export_skip.py)."""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "web-export"))
from export_skip import skips  # noqa: E402


class ExportSkip(unittest.TestCase):
    def test_helpers_of_the_model_file_stay_out(self):
        for name in (
            "CCOM newsroom task chairs (mx, GN instances)",
            "WALK_3",
            "NT_grass_points",
            "Lawn_grass.002",
            "CAM_hero",
            "WS35_slab_RETIRED",
            "plaza_walk_joints_auto",
        ):
            self.assertTrue(skips(name), name)

    def test_a_scripted_build_loses_nothing_by_its_name(self):
        # 267 shrubs, grasses, posts and covers of the quads were built and never shown: their
        # names say where they stand ("... by the walk 3", "dry grass ...").
        for name in (
            "SW_gr_burgundy_shrub_north_of_the_walk_3_UNVERIFIED",
            "SW_gr_dry_grass_by_the_broad_walk_1_UNVERIFIED",
            "SW_cw_chain_post_at_the_curved_walk_1_UNVERIFIED",
        ):
            self.assertFalse(skips(name), name)


if __name__ == "__main__":
    unittest.main()
