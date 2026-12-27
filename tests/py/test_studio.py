"""Cameras, curtains, the lamp grid, platforms and counters (blender/scripted/studio.py) in a
floor's `fitout`."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "blender/scripted"))

import fitout  # noqa: E402
import geom  # noqa: E402
import rooms  # noqa: E402
import studio  # noqa: E402


def made(**entry):
    """The solids of one set that looks along +x from (0, 0): (name, ring, z0, z1)."""
    plan = dict(
        name="T_F1", floor=0.0, ceiling=5.0, items=[], fitout=[dict(at=[0, 0], face=0, **entry)]
    )
    return [(i["name"], *c) for i in fitout.furnish(plan)["items"] for c in rooms.copies(i)]


class Studio(unittest.TestCase):
    def test_every_solid_is_upright_and_runs_anticlockwise(self):
        for kind in studio.KINDS:
            for name, ring, z0, z1 in made(kind=kind, glow="#ffffff"):
                self.assertGreater(geom.area(ring), 0, (kind, name))
                self.assertGreater(z1, z0, (kind, name))

    def test_curtain_and_counters_do_not_reach_into_the_wall_behind(self):
        for kind in ("curtain", "kitchen"):
            for name, ring, *_z in made(kind=kind):
                self.assertGreater(min(p[0] for p in ring), -0.001, (kind, name))

    def test_a_curtain_is_as_wide_as_asked_with_its_coloured_parts(self):
        folds = made(kind="curtain", width=6.0, parts=[[-1.0, 1.0, "#00ff00"]])
        ys = [p[1] for _n, ring, *_z in folds for p in ring]
        self.assertAlmostEqual(max(ys) - min(ys), 6.0, delta=0.01)
        green = [p[1] for n, ring, *_z in folds if "00ff00" in n for p in ring]
        self.assertAlmostEqual(max(green) - min(green), 2.0, delta=1.0)

    def test_lamps_hang_clear_of_a_walker(self):
        low = min(z0 for _n, _r, z0, _z1 in made(kind="light_grid", height=4.75))
        self.assertGreater(low, 4.0)

    def test_the_desk_stands_on_its_platform(self):
        top = max(z1 for *_x, z1 in made(kind="platform", sides=6, height=0.35, glow="#ffffff"))
        foot = min(z0 for _n, _r, z0, _z1 in made(kind="news_desk", base=0.35))
        self.assertAlmostEqual(top, 0.35)
        self.assertLess(foot - top, 0.06)


if __name__ == "__main__":
    unittest.main()
