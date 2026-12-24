"""The ground round the Maintenance Building and the cogeneration plant
(blender/scripted/serviceground): levels at the doors, walls that hold up what stands behind them,
and no thing twice."""

import json
import math
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
SCRIPTED = ROOT / "blender/scripted"
sys.path.insert(0, str(SCRIPTED))

import court_steps  # noqa: E402
import geom  # noqa: E402
import layout  # noqa: E402

HERE = SCRIPTED / "serviceground"


class ServiceGround(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lay = layout.load(HERE)
        cls.area = json.loads((HERE / "footprint.json").read_text())

    def surface(self, name):
        return next(s for s in self.lay["surfaces"] if s["name"] == "sv " + name)

    def fence(self, name):
        return next(f for f in self.lay["fences"] if f["name"] == "sv " + name)

    def level(self, name, x, y):
        s = self.surface(name)
        self.assertTrue(geom.inside(geom.expand(s["ring"], True), x, y), f"{name} at {x}, {y}")
        return float(np.ravel(court_steps.Field(s["field"])(x, y))[0])

    def test_the_paving_lies_level_with_the_sill_of_the_north_door(self):
        """Maintenance's north door has its sill at 119.25 m: a wheelchair rolls in."""
        ring = self.surface("paving at the north door of the maintenance building")["ring"]
        x, y = (sum(p[i] for p in ring) / len(ring) for i in (0, 1))
        z = self.level("paving at the north door of the maintenance building", x, y)
        self.assertAlmostEqual(z, 119.25, delta=0.06)

    def test_the_ramp_joins_the_two_slabs_west_of_the_plant(self):
        ramp = self.surface("ramp between the slabs")
        level = court_steps.Field(ramp["field"])
        z = [float(np.ravel(level(p[0], p[1]))[0]) for p in ramp["ring"]]
        self.assertAlmostEqual(max(z) - min(z), 0.6, delta=0.15)

    def test_a_wheelchair_rolls_from_the_lot_to_the_east_door(self):
        """The walkway between Maintenance and the plant lies flat: 120.6 m at the lot, 120.68 m at
        the door's sill, no hump, and the machines' pad stands 0.35 m beside it."""
        slab = "upper slab west of the plant"
        way = [(-326.8, -59.6), (-326.4, -61.5), (-326.5, -63.5), (-327.0, -65.5), (-327.6, -68.0)]
        z = []
        for (x0, y0), (x1, y1) in zip(way, way[1:], strict=False):
            z += [
                self.level(slab, x0 + (x1 - x0) * k / 4, y0 + (y1 - y0) * k / 4) for k in range(5)
            ]
        self.assertTrue(120.5 < min(z) and max(z) < 120.72, z)
        self.assertLess(max(abs(a - b) for a, b in zip(z, z[1:], strict=False)), 0.05)
        pad = self.level("raised pad under the machines", -323.0, -63.0)
        self.assertAlmostEqual(pad - self.level(slab, -325.6, -63.0), 0.38, delta=0.06)

    def test_the_fence_along_the_drive_leaves_the_steps_open(self):
        fence = self.fence("fence along the drive")["path"]
        for b in (b for b in self.lay["buildings"] if b.get("style") == "court_steps"):
            for x, y in b["line"]:
                d = min(math.hypot(x - p[0], y - p[1]) for p in fence)
                self.assertGreater(d, 0.6, b["name"])

    def test_the_steps_to_the_field_have_even_risers(self):
        flights = [b for b in self.lay["buildings"] if b.get("style") == "court_steps"]
        self.assertEqual(len(flights), 2)
        for b in flights:
            (x0, y0), (x1, y1) = b["line"]
            x, y = (x0 + x1) / 2, (y0 + y1) / 2
            top, foot = (
                float(np.ravel(court_steps.Field(b[k])(x, y))[0]) for k in ("upper", "lower")
            )
            riser = (top - foot) / b["risers"]
            self.assertTrue(0.15 < riser < 0.19, f"{b['name']}: {riser:.3f}")

    def test_the_wall_at_the_field_is_a_true_arc_and_holds_the_bank(self):
        """Its face is an arc round the middle of the field's end, 36 to 39 m from it; the bank
        behind it never stands over its top."""
        wall = self.fence("wall at the foot of the bank")
        bank = self.surface("bank over the field")
        level, ring = court_steps.Field(bank["field"]), geom.expand(bank["ring"], True)
        path = wall["path"]
        r = [math.hypot(x + 327.979, y + 122.755) for x, y in path[2:]]
        self.assertTrue(36.0 < min(r) and max(r) < 39.0, r)
        self.assertTrue(all(117.4 < z < 118.4 for z in wall["top"]))
        behind = 0
        for i, (x, y) in enumerate(path):
            d = math.hypot(x + 327.979, y + 122.755)
            x, y = x + 0.3 * (x + 327.979) / d, y + 0.3 * (y + 122.755) / d
            if geom.inside(ring, x, y):
                top = np.interp(
                    i / (len(path) - 1), np.linspace(0, 1, len(wall["top"])), wall["top"]
                )
                self.assertLess(float(np.ravel(level(x, y))[0]), top + 0.1, (x, y))
                behind += 1
        self.assertGreater(behind, 10)

    def test_the_outline_leaves_no_gap_to_its_neighbours(self):
        """The strip between the areas was the reason for this one: it closes on both sides."""
        self.assertEqual(self.area["supersede"]["claim"], ["southwest"])
        self.assertEqual(self.area["supersede"]["closes_gap_to"], ["collegeave", "quads", "west"])

    def test_a_name_is_used_once_and_fits_the_exporter(self):
        names = [o["name"] for k in ("surfaces", "fences", "points") for o in self.lay[k]]
        names += [b["name"] for b in self.lay["buildings"]]
        steps = {b["name"] for b in self.lay["buildings"] if b.get("style") == "court_steps"}
        self.assertEqual(len(names), len(set(names)))
        self.assertEqual(len(steps), 2)
        things = [o["name"] for k in ("fences", "points", "buildings") for o in self.lay[k]]
        self.assertLessEqual(max(map(len, things)), 63 - len("SW_" + "_UNVERIFIED"))


if __name__ == "__main__":
    unittest.main()
