"""Ways in for cars (blender/scripted/doorways.py): the drive reaches every garage door."""

import sys
import unittest
from pathlib import Path

SCRIPTED = Path(__file__).resolve().parents[2] / "blender" / "scripted"
sys.path.insert(0, str(SCRIPTED))
import doorways  # noqa: E402
import geom  # noqa: E402
import layout  # noqa: E402


def ground(near, **more):
    """A door 3 m wide at the origin that looks east, and a drive that begins `near` m before it."""
    ring = [(near, -3.0), (20.0, -3.0), (20.0, 3.0), (near, 3.0)]
    drive = dict(name="drive", kind="asphalt", layer=2.8, ring=ring, holes=[], **more)
    lawn = dict(name="lawn", kind="lawn", ring=[(-9, -9), (30, -9), (30, 9), (-9, 9)], holes=[])
    door = dict(name="door", at=(0.0, 0.0), out=(1.0, 0.0), wide=3.0)
    return dict(area="here", surfaces=[lawn, drive], ways_in=[door], buildings=[])


class TestDoorways(unittest.TestCase):
    def test_grass_before_a_door_becomes_paving_of_the_drive(self):
        lay = ground(1.4, colour="#8c897f")
        doorways.pave(lay)
        new = lay["surfaces"][-1]
        self.assertEqual((new["kind"], new["layer"], new["colour"]), ("asphalt", 2.8, "#8c897f"))
        for x in (-0.3, 0.1, 1.5):
            for y in (-1.45, 1.45):
                self.assertTrue(geom.inside(new["ring"], x, y), (x, y))

    def test_paving_that_reaches_the_leaf_stays_as_it_is(self):
        lay = ground(-0.5)
        doorways.pave(lay)
        self.assertEqual(len(lay["surfaces"]), 2)

    def test_the_hole_of_a_building_leaves_grass_at_a_leaf_that_stands_back(self):
        lay = ground(-9.0)
        lay["surfaces"][1]["holes"] = [[(-8, -2), (0, -2), (0, 2), (-8, 2)]]
        doorways.pave(lay)
        self.assertEqual(lay["surfaces"][-1]["name"], "door sill")

    def test_a_door_without_a_drive_stops_the_build(self):
        for lay in (ground(6.0), ground(1.0)):
            lay["ways_in"].append(dict(lay["ways_in"][0], name="back door", out=(-1.0, 0.0)))
            with self.assertRaisesRegex(SystemExit, "no drive reaches the door of .*back door"):
                doorways.pave(lay)

    def test_a_fixed_sill_off_the_drive_stops_the_build(self):
        lay = ground(0.0)
        lay["ways_in"][0]["sill"] = 10.0
        doorways.set_sills(lay, lambda x, y: 10.05)
        with self.assertRaisesRegex(SystemExit, r"door \+0.20 m"):
            doorways.set_sills(lay, lambda x, y: 9.8)

    def test_every_door_of_the_campus_has_its_drive(self):
        found = 0
        for plan in layout.areas():
            if not (plan / "footprint.json").exists():
                continue
            lay = layout.load(plan)  # stops at a door without one
            hard = [s for s in lay["surfaces"] if s["kind"] in doorways.HARD]
            for door in doorways.doors(lay):
                found += 1
                far = [t for t, _ in doorways.ahead(door, hard)]
                self.assertEqual(len(far), len(doorways.RAYS), door["name"])
                self.assertLess(max(far), doorways.LEAST, door["name"])
        self.assertGreater(found, 20)

    def test_a_plain_garage_takes_the_height_of_its_drive(self):
        lay = layout.load(SCRIPTED / "gatestreets")
        doorways.set_sills(lay, lambda x, y: 113.0 + 0.01 * x)
        for door in doorways.doors(lay):
            x = min(doorways.point(door, k, 0.05)[0] for k in doorways.RAYS)
            self.assertAlmostEqual(door["house"]["z"], 113.0 + 0.01 * x, places=2)


if __name__ == "__main__":
    unittest.main()
