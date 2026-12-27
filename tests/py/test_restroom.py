"""Stalls, washbasins and urinals (blender/scripted/restroom.py) in a floor's `fitout`."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "blender/scripted"))

import fitout  # noqa: E402
import restroom  # noqa: E402
import rooms  # noqa: E402


def made(**entry):
    """The boxes of one set that looks along +x from (0, 0): (name, x range, y range, z range)."""
    plan = dict(
        name="T_F1", floor=0.0, ceiling=3.0, items=[], fitout=[dict(at=[0, 0], face=0, **entry)]
    )
    out = []
    for i in fitout.furnish(plan)["items"]:
        for ring, z0, z1 in rooms.copies(i):
            xs, ys = [p[0] for p in ring], [p[1] for p in ring]
            out.append((i["name"], (min(xs), max(xs)), (min(ys), max(ys)), (z0, z1)))
    return out


def named(boxes, word):
    return [b for b in boxes if word in b[0]]


class Restroom(unittest.TestCase):
    def test_nothing_reaches_into_the_wall_behind(self):
        for kind in restroom.KINDS:
            for name, (x0, _x1), _y, _z in made(kind=kind):
                self.assertGreaterEqual(x0, -0.001, (kind, name))

    def test_a_row_is_as_wide_as_its_stalls_and_each_has_a_seat(self):
        for n in (1, 3, 8):
            boxes = made(kind="stalls", stalls=n, pitch=0.9)
            self.assertEqual(len(named(boxes, "seat")), n)
            low, high = min(b[2][0] for b in boxes), max(b[2][1] for b in boxes)
            self.assertAlmostEqual(high - low, 0.9 * n, delta=0.002)

    def test_stall_doors_leave_no_gap_one_can_look_through(self):
        front = [
            b[2]
            for b in named(made(kind="stalls", stalls=4), "partition")
            if b[1][0] > 1.49 and b[3][1] > 1.8
        ]
        at = min(y for y, _ in front)
        for y0, y1 in sorted(front):
            self.assertLess(y0 - at, 0.012)
            at = max(at, y1)
        self.assertAlmostEqual(at, 2 * restroom.STALL, delta=0.002)

    def test_basins_share_one_counter_and_urinals_have_screens_between_them(self):
        boxes = made(kind="basins", basins=4, width=3.2)
        self.assertEqual(len(named(boxes, "drain")), 4)
        self.assertEqual(len(named(boxes, "mirror")), 1)
        self.assertTrue(all(-1.601 < b[2][0] and b[2][1] < 1.601 for b in boxes))
        self.assertEqual(len(named(made(kind="urinals", urinals=3), "partition")), 2)


if __name__ == "__main__":
    unittest.main()
