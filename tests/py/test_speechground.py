"""The ground round the Speech Building (blender/scripted/speechground)."""

import json
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPTED = ROOT / "blender/scripted"
sys.path.insert(0, str(SCRIPTED))

import geom  # noqa: E402
import layout  # noqa: E402

ORIGIN, TURN = (
    (65.38, 130.01),
    math.radians(-23.25),
)  # the hall's frame (speechbuilding): s east, u north


def at(s, u):
    c, d = math.cos(TURN), math.sin(TURN)
    return ORIGIN[0] + s * c - u * d, ORIGIN[1] + s * d + u * c


class SpeechGround(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lay = layout.load(SCRIPTED / "speechground")
        cls.edge = json.loads((SCRIPTED / "speechground/edge_heights.json").read_text())["samples"]

    def on(self, s, u):
        """The surface that shows at a place in the hall's frame."""
        x, y = at(s, u)
        hit = [q for q in self.lay["surfaces"] if geom.inside(q["ring"], x, y)]
        return max(hit, key=lambda q: q["layer"])["name"] if hit else "lawn"

    def test_the_ground_reaches_every_wall(self):
        """10 cm outside each wall there is ground of this area or of the science quad."""
        quad = layout.load(SCRIPTED / "quads")["footprint"]
        walls = [((0.3, 19.62), (8.5, 19.62), (0, 1)), ((18.4, 18.52), (25.9, 18.52), (0, 1)),
                 ((30.8, 18.52), (35.2, 18.52), (0, 1)), ((35.33, 1.4), (35.33, 18.4), (1, 0)),
                 ((34.85, -7.8), (34.85, 1.0), (1, 0)), ((24.65, -10), (24.65, 1), (-1, 0)),
                 ((0.3, 0.05), (11.4, 0.05), (0, -1)), ((11.7, 1.17), (24.5, 1.17), (0, -1)),
                 ((0.07, 0.3), (0.07, 8), (-1, 0)),
                 ((0.07, 12), (0.07, 19.5), (-1, 0))]  # fmt: skip
        for a, b, (ds, du) in walls:
            for i in range(21):
                s, u = (a[k] + (b[k] - a[k]) * i / 20 for k in (0, 1))
                x, y = at(s + 0.1 * ds, u + 0.1 * du)
                mine = geom.inside(self.lay["footprint"], x, y)
                near = geom.line_distance(self.lay["footprint"], x, y, True) < 0.12
                self.assertTrue(mine or near or geom.inside(quad, x, y), f"s {s:.2f} u {u:.2f}")

    def test_paving_runs_to_the_doors(self):
        """The grey door and the west door are reached on concrete, without a step in the plan."""
        self.assertEqual(self.on(36.0, 7.4), "sg pad at the grey door")
        self.assertEqual(self.on(-3.1, 9.95), "sg before the west door")
        self.assertIn(self.on(17.0, 22.4), ("sg walk north of the theatre",))

    def test_the_stair_goes_down_seventy_centimetres(self):
        """2023 scan: 137.6 m at the head, 136.88 m at the foot; the photo has five risers."""
        head = [z for *_, z in self.lay["fields"]["stair head"]]
        foot = [z for *_, z in self.lay["fields"]["stair foot"]]
        self.assertTrue(all(abs(z - 137.6) < 0.05 for z in head))
        self.assertTrue(all(abs(z - 136.87) < 0.04 for z in foot))
        flight = next(b for b in self.lay["buildings"] if b["style"] == "court_steps")
        self.assertEqual(flight["risers"], 5)

    def test_the_path_is_wide_enough_for_a_wheelchair(self):
        """The path on the low side is 1.6 m wide or more all along (scan and ortho)."""
        path = next(q for q in self.lay["surfaces"] if q["name"] == "sg path on the low side")
        for u in (4, 7, 14, 20, 26, 32, 40, 45, 48):
            inside = sum(geom.inside(path["ring"], *at(35 + i / 10, u)) for i in range(70))
            self.assertGreater(inside, 15, f"u {u}")

    def test_no_edge_sample_reads_the_old_pit(self):
        """The old model's ground fell to 134 m at the walls: no counted sample may."""
        for x, y, z in self.edge:
            if y > 124 and x < 84 and layout.meets_neighbour(self.lay, x, y):
                self.assertGreater(z, 137.0, f"{x}, {y}")

    def test_the_sill_of_the_west_door_is_flush(self):
        """Photo 2026: no step there. The seam before the door carries the quad's height."""
        for u in (9, 10, 11):
            x, y = at(-2.99, u)
            self.assertTrue(layout.meets_neighbour(self.lay, x, y), (x, y))
            z = min(self.edge, key=lambda q: math.dist(q[:2], (x, y)))[2]
            self.assertAlmostEqual(z, 137.585, delta=0.02)

    def test_fence_and_brush_leave_the_path_free(self):
        """The fence stands beyond the path; the brush and the young trees beyond the fence."""
        path = next(q["ring"] for q in self.lay["surfaces"] if "path on the low side" in q["name"])
        fence = next(q for q in self.lay["fences"] if q["name"] == "sg fence along the path")
        for (x0, y0), (x1, y1) in zip(fence["path"], fence["path"][1:], strict=False):
            for i in range(11):
                x, y = x0 + (x1 - x0) * i / 10, y0 + (y1 - y0) * i / 10
                self.assertFalse(geom.inside(path, x, y), f"{x:.1f}, {y:.1f}")
        names = ("sg brush beyond", "sg shrub outside", "sg young tree in the brush")
        plants = [q for q in self.lay["points"] if q["name"].startswith(names)]
        self.assertGreater(len(plants), 40)
        for q in plants:
            x, y = q["at"][:2]
            half = q.get("width", q.get("crown", 0)) / 2
            self.assertGreater(geom.line_distance(path, x, y, True), half, q["name"])
            self.assertFalse(geom.inside(path, x, y), q["name"])


if __name__ == "__main__":
    unittest.main()
