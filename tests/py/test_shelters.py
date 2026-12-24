"""The light roofs of the quads (blender/scripted/quads/shelters.py)."""

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "blender/scripted")]

import geom  # noqa: E402
from quads import lowhouse, shelters  # noqa: E402

PLANS = json.loads((ROOT / "blender/scripted/quads/structures.json").read_text())["buildings"]


def plan(style):
    return next(p for p in PLANS if p.get("style") == style)


# a trellis over a terrace, 12 m long: no plan draws one now (the School of Business has its own in
# felicianoexterior), the style stays in the plan format
TRELLIS = {
    "name": "trellis",
    "line": [[-210.11, 162.62], [-198.18, 161.9]],
    "columns": [1.35, 5.31, 6.75, 10.7],
    "size": 0.7,
    "front": 3.2,
    "back": 3.0,
    "cut": 0.55,
    "foot": 133.95,
    "stone": 135.3,
    "beam": 137.9,
    "rest": 138.3,
    "top": 138.5,
}


class Trellis(unittest.TestCase):
    def setUp(self):
        self.plan = TRELLIS
        self.boxes, self.long = shelters.trellis(self.plan)

    def test_it_reaches_its_measured_top_and_nothing_stands_over_it(self):
        tops = [b[5] for items in (*self.boxes.values(), self.long) for b in items]
        self.assertAlmostEqual(max(tops), self.plan["top"])

    def test_every_part_has_a_body(self):
        for items in (*self.boxes.values(), self.long):
            for u0, u1, v0, v1, z0, z1, *cut in items:
                self.assertTrue(u0 < u1 and v0 < v1 and z0 < z1)
                self.assertGreater(u1 - u0, 2 * sum(cut))

    def test_the_columns_carry_the_girders_and_the_girders_the_slats(self):
        cap = max(b[5] for b in self.boxes["shafts"])
        self.assertEqual({cap}, {b[4] for b in self.boxes["girders"]})
        rest = {b[5] for b in self.boxes["girders"]}
        self.assertEqual(rest, {b[4] for b in self.boxes["slats"]})
        for u0, u1, *_ in self.boxes["girders"]:
            near = min(abs((u0 + u1) / 2 - c) for c in self.plan["columns"])
            self.assertLess(near, self.plan["size"] / 2)

    def test_a_person_walks_under_it(self):
        low = min(b[4] for items in (self.boxes["girders"], self.long) for b in items)
        self.assertGreater(low - self.plan["foot"], 2.4)

    def test_the_slats_cover_about_half_of_the_roof(self):
        # half of the scan's pulses go through to the floor
        n = max(b[1] for b in self.boxes["slats"])
        area = sum((b[1] - b[0]) * (b[3] - b[2]) for b in self.boxes["slats"])
        share = area / (n * (self.plan["front"] + self.plan["back"]))
        self.assertTrue(0.3 < share < 0.55, share)

    def test_a_column_outside_the_roof_is_refused(self):
        with self.assertRaises(ValueError):
            shelters.trellis({**self.plan, "columns": [0.1]})


class Round(unittest.TestCase):
    def test_the_roof_is_one_closed_shell_that_looks_outward(self):
        verts, faces = shelters.bell(plan("round_shelter"))
        ways = [e for f in faces for e in zip(f, (*f[1:], f[0]), strict=True)]
        self.assertEqual(len(ways), len(set(ways)))
        self.assertEqual({(b, a) for a, b in ways}, set(ways))
        volume = 0.0
        x, y = plan("round_shelter")["at"]
        verts = [(p[0] - x, p[1] - y, p[2] - 137) for p in verts]
        for f in faces:
            for i in range(1, len(f) - 1):
                (ax, ay, az), (bx, by, bz), (cx, cy, cz) = (verts[f[k]] for k in (0, i, i + 1))
                volume += ax * (by * cz - bz * cy) + ay * (bz * cx - bx * cz)
                volume += az * (bx * cy - by * cx)
        self.assertGreater(volume / 6, 0.3)

    def test_a_profile_that_goes_down_is_refused(self):
        with self.assertRaises(ValueError):
            shelters.bell({**plan("round_shelter"), "profile": [(2, 1), (1, 0.5)]})


class Awning(unittest.TestCase):
    HOUSE = {"at": (10.0, 20.0), "angle": 0.0, "length": 8.0, "depth": 6.0}
    AWNINGS = [  # on its east, north and west walls, each line left to right as one faces it
        {
            "name": name,
            "wall": wall,
            "depth": depth,
            "high": 136.6,
            "edge": 136.2,
            "valance": 0.2,
            "arched": arched,
            "colour": "#7d2f36",
            "foot": 133.55,
        }
        for name, wall, depth, arched in (
            ("east", [[14.0, 18.5], [14.0, 21.5]], 1.3, True),
            ("north", [[11.0, 23.0], [9.0, 23.0]], 0.95, False),
            ("west", [[6.0, 21.0], [6.0, 19.0]], 1.1, False),
        )
    ]

    def test_it_hangs_outside_its_house_and_starts_on_the_wall(self):
        self.assertEqual(len(self.AWNINGS), 3)
        ring = lowhouse.outline(self.HOUSE)
        for p in self.AWNINGS:
            verts, _ = shelters.awning(p)
            out = [v for v in verts if not geom.inside(ring, *v[:2])]
            far = max(geom.line_distance(ring, *v[:2], closed=True) for v in out)
            self.assertAlmostEqual(far, p["depth"], delta=0.05, msg=p["name"])
            for q in p["wall"]:
                self.assertLess(geom.line_distance(ring, *q, closed=True), 0.05, p["name"])

    def test_its_slope_looks_up_and_its_front_outward(self):
        for p in self.AWNINGS:
            verts, faces = shelters.awning(p)
            (x0, y0), (x1, y1) = p["wall"]
            for f in faces:
                a, b, c = (verts[i] for i in f[:3])
                e, g = [b[i] - a[i] for i in range(3)], [c[i] - a[i] for i in range(3)]
                n = (
                    e[1] * g[2] - e[2] * g[1],
                    e[2] * g[0] - e[0] * g[2],
                    e[0] * g[1] - e[1] * g[0],
                )
                mid = [sum(verts[i][k] for i in f) / len(f) for k in range(3)]
                out = (mid[0] - (x0 + x1) / 2, mid[1] - (y0 + y1) / 2, 1.0)
                self.assertGreater(sum(u * v for u, v in zip(n, out, strict=True)), 0, p["name"])

    def test_a_person_walks_under_its_front(self):
        for p in self.AWNINGS:
            self.assertGreater(p["edge"] - p["valance"] - p["foot"], 2.2)


if __name__ == "__main__":
    unittest.main()
