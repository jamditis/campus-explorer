"""Geometry of walls with arches (blender/scripted/arcade.py)."""

import math
import sys
import unittest
from collections import Counter
from pathlib import Path

SRC = Path(__file__).resolve().parents[2] / "blender/scripted"
sys.path.insert(0, str(SRC))

import arcade  # noqa: E402

ARC = {
    "centre": [10.0, 5.0], "radius": 13.85, "thick": 0.86, "piers": [150, 168, 182.4, 196.8],
    "pier": 0.9, "foot": 130.17, "top": 133.84, "crown": 133.33,
}  # fmt: skip
STRAIGHT = {
    "line": [[0, 0], [8, 6]], "thick": 0.8, "piers": [0.45, 4.0, 7.5], "ends": [-1.0, 7.95],
    "pier": 0.9, "foot": 1.0, "top": 5.0, "crown": 4.4,
}  # fmt: skip
PAVILION = {
    "at": [-180.1, -71.8], "angle": -13.6, "side": 3.65, "pier": 0.62, "foot": 130.17,
    "crown": 134.05, "top": 134.47,
}  # fmt: skip


def edges(faces):
    """How often each edge between two places is used, by its two ends in either order."""
    count = Counter()
    for ring in faces:
        at = [tuple(round(c, 5) for c in p) for p in ring]
        for a, b in zip(at, at[1:] + at[:1], strict=True):
            if a != b:
                count[frozenset((a, b))] += 1
    return count


def volume(faces):
    """The volume inside closed faces that look out (negative when they look in)."""
    total = 0.0
    for ring in faces:
        (x0, y0, z0), *rest = ring
        for (x1, y1, z1), (x2, y2, z2) in zip(rest, rest[1:], strict=False):
            total += x0 * (y1 * z2 - y2 * z1) + y0 * (z1 * x2 - z2 * x1) + z0 * (x1 * y2 - x2 * y1)
    return total / 6


class Walls(unittest.TestCase):
    def test_a_wall_is_closed_but_for_its_feet(self):
        for part in (ARC, STRAIGHT):
            once = [e for e, n in edges(arcade.wall(part)).items() if n != 2]
            self.assertTrue(once)
            for e in once:  # only the piers' feet are open: they stand in the ground
                for p in e:
                    self.assertAlmostEqual(p[2], part["foot"], places=4)

    def test_faces_look_out(self):
        for part in (ARC, STRAIGHT):  # moved to stand on zero, the open feet add nothing
            faces = [[(x, y, z - part["foot"]) for x, y, z in ring] for ring in arcade.wall(part)]
            unit = math.radians(part["radius"]) if "radius" in part else 1.0
            piers = [a * unit for a in part["piers"]]
            a, b = part.get("ends", (piers[0] - 0.45, piers[-1] + 0.45))
            solid = (b - a) * (part["top"] - part["foot"])
            for s, t, i in zip(piers, piers[1:], range(9), strict=False):
                w = t - s - part["pier"]
                spring = arcade.spring(part, *part["piers"][i : i + 2]) - part["foot"]
                solid -= w * spring + math.pi * w * w / 8
            self.assertAlmostEqual(volume(faces) / (solid * part["thick"]), 1, delta=0.01)
        for name in ("plinths", "coping"):
            self.assertGreater(volume(getattr(arcade, name)(ARC)), 0)

    def test_openings_are_clear_and_round(self):
        cx, cy = ARC["centre"]
        low = {}
        for ring in arcade.wall(ARC):
            for x, y, z in ring:
                a = math.degrees(math.atan2(y - cy, x - cx)) % 360
                low.setdefault(round(a, 3), []).append(z)
        for a, b in zip(ARC["piers"], ARC["piers"][1:], strict=False):
            mid = min(low, key=lambda k: abs(k - (a + b) / 2))
            self.assertAlmostEqual(min(low[mid]), ARC["crown"], places=2)
        half = math.radians(14.4) * ARC["radius"] / 2 - 0.45
        self.assertAlmostEqual(arcade.spring(ARC, 168, 182.4), ARC["crown"] - half, places=3)

    def test_plinths_and_coping_stand_proud(self):
        for name, lo, hi in (("plinths", 130.17, 130.82), ("coping", 133.74, 133.85)):
            rings = getattr(arcade, name)(ARC)
            self.assertTrue(all(n == 2 for n in edges(rings).values()), name)
            z = [p[2] for ring in rings for p in ring]
            self.assertAlmostEqual(min(z), lo, places=2)
            self.assertAlmostEqual(max(z), hi, places=2)

    def test_a_pavilion_is_open_on_four_sides(self):
        parts = arcade.pavilion(PAVILION)
        a = math.radians(PAVILION["angle"])
        u, v = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
        out, crowns = 0.0, []
        for part in parts:
            faces = arcade.wall(part)
            for ring in faces:
                for x, y, _ in ring:
                    d = (x - PAVILION["at"][0], y - PAVILION["at"][1])
                    out = max(out, abs(d[0] * u[0] + d[1] * u[1]), abs(d[0] * v[0] + d[1] * v[1]))
            crowns.append(
                max(
                    min(p[2] for p in ring)
                    for ring in faces
                    if min(p[2] for p in ring) < PAVILION["top"] - 0.1
                )
            )
            w = part["piers"][1] - part["piers"][0] - part["pier"]
            self.assertAlmostEqual(w, 3.65 - 2 * 0.62, places=6)
        self.assertAlmostEqual(out, 3.65 / 2, places=6)
        self.assertEqual(len(crowns), 4)
        # the two whole walls are the four corner piers and what stands over their arches
        w, h = 3.65 - 2 * 0.62, PAVILION["top"] - PAVILION["foot"]
        spring = PAVILION["crown"] - w / 2 - PAVILION["foot"]
        over = 0.62 * (w * (h - spring) - math.pi * w * w / 8)
        z0 = PAVILION["foot"]
        total = sum(
            volume([[(x, y, z - z0) for x, y, z in r] for r in arcade.wall(q)]) for q in parts[::2]
        )
        self.assertAlmostEqual(total / (2 * (2 * 0.62**2 * h + over)), 1, delta=0.01)


if __name__ == "__main__":
    unittest.main()
