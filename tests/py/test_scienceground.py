"""The ground round the two science halls: blender/scripted/scienceground (Center for Environmental
and Life Sciences), computingground (Center for Computing and Information Science) and the piece
in quads."""

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPTED = ROOT / "blender/scripted"
sys.path.insert(0, str(SCRIPTED))

import geom  # noqa: E402
import layout  # noqa: E402

C, S = 0.39715, 0.91775  # both halls stand in the same turn: s along the wing to the north, u west


def cels(s, u):
    return 70 + C * s - S * u, 168 + S * s + C * u


def ccis(s, u):
    return 8 + C * s - S * u, 199 + S * s + C * u


class ScienceGround(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cels = layout.load(SCRIPTED / "scienceground")
        cls.ccis = layout.load(SCRIPTED / "computingground")
        cls.quads = layout.load(SCRIPTED / "quads")

    @staticmethod
    def on(lay, x, y):
        """The kind of surface that shows at a place, and its name."""
        hit = [q for q in lay["surfaces"] if geom.inside(q["ring"], x, y)]
        hit = [q for q in hit if not any(geom.inside(h, x, y) for h in q.get("holes", ()))]
        top = max(hit, key=lambda q: q["layer"])
        return top["kind"], top["name"]

    def test_the_doors_are_reached_on_paving(self):
        """The photographs show no step at these doors; each stands on paving of its own area."""
        for lay, (x, y), kind in (
            (self.cels, cels(53.6, -10.8), "concrete"),  # north porch
            (self.cels, cels(0.2, -10.9), "concrete"),  # south porch
            (self.cels, cels(56.0, -26.0), "concrete"),  # service doors
            (self.cels, cels(16.0, -36.0), "brick_pavers"),  # the low block's door to the patio
            (self.quads, (79.9, 194.0), "brick_pavers"),  # west entrance
            (self.ccis, (16.0, 225.7), "concrete"),  # west door
            (self.ccis, (33.8, 240.1), "concrete"),  # north doors
            (self.ccis, (36.3, 239.1), "concrete"),
            (self.ccis, (12.3, 198.0), "concrete"),  # south doors under the bridge
            (self.ccis, (3.9, 220.4), "concrete"),  # the low block's steel door
        ):
            self.assertEqual(self.on(lay, x, y)[0], kind, (x, y))

    def test_the_floors_at_the_doors_are_the_sills(self):
        """Sills of celsexterior and ccisexterior: the level before each door is the same height."""
        for lay, field, n, sill in (
            (self.cels, "north porch", 2, 137.40),
            (self.cels, "south porch", 2, 137.34),
            (self.cels, "service door", 2, 137.31),
            (self.cels, "patio", 1, 137.40),
            (self.quads, "west entrance", 3, 137.22),
            (self.ccis, "west door", 3, 138.60),
            (self.ccis, "north doors", 7, 138.60),
            (self.ccis, "south doors", 6, 138.60),
        ):
            for *_, z in lay["fields"][field][:n]:
                self.assertAlmostEqual(z, sill, delta=0.005, msg=field)

    def test_no_way_to_a_door_is_steep(self):
        """1 in 20 at most between the measured heights that lie on one paving. The walk from the
        north porch to the road is steeper on the ground too: the scan falls 0.45 m in 5.8 m."""
        walk = self.cels["fields"]["north porch"]
        self.assertEqual(len(walk), 16)
        for i, (x, y, z) in enumerate(walk[6:]):
            for a, b, c in walk[6:][:i]:
                run = ((x - a) ** 2 + (y - b) ** 2) ** 0.5
                self.assertLess(abs(z - c) / run, 1 / 12, f"{x}, {y}")
        self.assertAlmostEqual(min(z for *_, z in walk), 136.93, delta=0.05)
        for lay, field in (
            (self.cels, "north porch"),
            (self.cels, "patio"),
            (self.cels, "service door"),
            (self.quads, "west entrance"),
            (self.ccis, "west door"),
            (self.ccis, "north doors"),
            (self.ccis, "south doors"),
        ):
            pts = lay["fields"][field]
            # the walk's east end falls 5.3 % toward the quad in the scan (a plane, 1 cm rms)
            limit = 0.06 if field == "north doors" else 0.055
            if field in ("north porch", "patio"):
                pts = pts[:6]  # on the patio: the way down its south exit to the path
            for i, (x, y, z) in enumerate(pts):
                for a, b, c in pts[:i]:
                    d = max(((x - a) ** 2 + (y - b) ** 2) ** 0.5, 0.5)
                    self.assertLess(abs(z - c) / d, limit, f"{field}: {x}, {y}")

    def test_the_passage_under_the_bridge_lies_at_the_sills(self):
        """Scans of 2017 and 2023: 138.57 to 138.60 at the hall's south doors and west mouth. The
        seam between the two areas once stood 0.1 m over the sills, read from the old model."""
        for area in ("quads", "computingground"):
            plan = json.loads((SCRIPTED / area / "edge_heights.json").read_text())
            seam = [q for q in plan["samples"] if 7.8 < q[0] < 24.95 and 191.9 < q[1] < 204.9]
            self.assertGreater(len(seam), 10, area)
            for x, y, z in seam:
                self.assertTrue(138.52 < z < 138.605, (area, x, y, z))
                if x < 20:
                    self.assertAlmostEqual(z, 138.60, delta=0.005, msg=(area, x, y))

    def test_the_south_exit_of_the_patio_has_one_step(self):
        """Scan of 2023: the brick drops 0.12 to 0.13 m within 0.3 m across the exit; round the
        north end of the low wall the patio meets the path without a step."""
        fields = self.cels["fields"]
        upper = next(z for x, y, z in fields["patio"] if (x, y) == (114.76, 166.06))
        lower = max(z for *_, z in fields["south exit"])
        self.assertAlmostEqual(upper - lower, 0.123, delta=0.02)
        flight = next(b for b in self.cels["buildings"] if b["name"].startswith("pa step"))
        self.assertGreater(flight["rise"], upper - lower)  # one riser, not two low ones
        x, y = cels(16.0, -41.95)
        self.assertEqual(self.on(self.cels, *cels(16.0, -41.0))[0], "brick_pavers")
        self.assertEqual(self.on(self.cels, *cels(16.0, -41.75))[1], "pa pale edge of the step")
        self.assertEqual(self.on(self.cels, x, y)[1], "pa step in the south exit, the opening")
        self.assertEqual(self.on(self.cels, *cels(16.0, -43.0))[1], "pa south exit")
        self.assertEqual(self.on(self.cels, 124.5, 185.3)[0], "brick_pavers")

    def test_the_low_wall_of_the_patio(self):
        """Scan of 2023: 18.9 m long, its top at 137.80 to 137.83 m, half a metre over the brick."""
        wall = next(q for q in self.cels["fences"] if q["name"] == "pa low wall")
        self.assertAlmostEqual(wall["top"], 137.82, delta=0.02)
        (a, b), (c, d) = wall["path"][-2:]
        self.assertAlmostEqual(((a - c) ** 2 + (b - d) ** 2) ** 0.5, 18.85, delta=0.1)

    def test_nothing_stands_on_the_ways(self):
        """No plant or thing of the plans stands on the path, the walks to the doors or the exit."""
        rings = [
            q["ring"]
            for lay in (self.cels, self.ccis)
            for q in lay["surfaces"]
            if "walk" in q["name"] or q["name"] == "pt path" or "branch" in q["name"]
        ]
        free = ("cover", "post_lamp", "bollard", "strap_bench")
        for lay, keys in ((self.cels, "en sv pa pt so"), (self.ccis, "wg nw ub")):
            for q in lay["points"]:
                if q["kind"] in free or q["name"].split()[0] not in keys.split():
                    continue
                x, y = q["at"][:2]
                on = [r for r in rings if geom.inside(r, x, y)]
                top = self.on(lay, x, y)[0] if on else "mulch"
                self.assertIn(top, ("mulch", "lawn", "river_stone"), q["name"])

    def test_the_planting_of_the_quad_stays_off_the_paving(self):
        """The rows and beds at the computing hall and in the seat garden (sciences_ground.json)."""
        low = [q for q in self.quads["points"] if q["name"].startswith("se ")]
        low = [q for q in low if q["kind"] == "clump"]
        self.assertGreater(len(low), 300)
        for q in low:
            kind = self.on(self.quads, *q["at"][:2])[0]
            self.assertIn(kind, ("mulch", "lawn"), (q["name"], q["at"]))

    def test_no_strip_shows_between_a_walk_and_what_lies_beside_it(self):
        """The 2020 ortho has grass up to the walks west of the computing hall, the photograph of
        July 2017 mulch up to the walk to the north porch, round the bed's tip too."""
        for lay, kind, places in (
            (self.ccis, "lawn", ((2.5, 227.2), (5.2, 229.2), (7.3, 226.6), (2.5, 222.4))),
            (self.cels, "mulch", ((101.4, 216.2), (103.0, 219.9), (104.0, 223.2))),
        ):
            for x, y in places:
                self.assertEqual(self.on(lay, x, y)[0], kind, (x, y))

    def test_the_walk_beside_the_bed_does_not_tilt_with_it(self):
        """The scan of 2023 has the walk to the Student Center level across, 138.53 to 138.60; the
        bed of the quad plaza rises beside it, and heights read there tilted the walk by 12 %."""
        plan = json.loads((SCRIPTED / "computingground/west_garden.json").read_text())
        dx, dy = 6.0, 13.7  # the bed's edge, from (-1.7, 229.8)
        beside = [
            z
            for x, y, z in plan["fields"]["garden"]
            if 230 < y < 243.5 and 0 <= ((x + 1.7) * dy - (y - 229.8) * dx) / 14.96 < 0.6
        ]
        self.assertGreater(len(beside), 4)
        for z in beside:
            self.assertTrue(138.52 < z < 138.61, z)
        for x, y in ((0.03, 233.42), (3.27, 240.65)):
            self.assertFalse(layout.meets_neighbour(self.ccis, x, y), (x, y))

    def test_the_walk_from_the_student_center_meets_the_plaza(self):
        """Two of the hall's neighbours share a walk at (10, 251): the 2023 scan has it at 138.61
        to 138.66 there, and a lip of 7 cm between them would stop a wheelchair."""
        plan = json.loads((SCRIPTED / "studentcourt/edge_heights.json").read_text())
        edge = [z for x, y, z in plan["samples"] if 9.0 < x < 11.5 and 250.5 < y < 251.2]
        self.assertEqual(len(edge), 4)
        for z in edge:
            self.assertAlmostEqual(z, 138.63, delta=0.04)

    def test_the_four_cabinets_stand_in_the_planting(self):
        """Photograph of October 2018: four dark green cabinets in a row before the east front."""
        boxes = [q for q in self.quads["points"] if q["name"].startswith("se green cabinet")]
        self.assertEqual(len(boxes), 4)
        for q in boxes:
            self.assertEqual(self.on(self.quads, *q["at"][:2])[1], "se planting along the hall")
            self.assertTrue(1.4 < q["height"] < 1.9)

    def test_the_old_trees_of_the_garden_go(self):
        """The photograph of October 2018 has two trunks at the seat garden and no pin oak; core had
        five trees there, read from the scan of 2017."""
        rules = json.loads((SCRIPTED / "computingground/footprint.json").read_text())["supersede"]
        ring = next(v for v in rules["volumes"] if v["name"] == "old_trees_at_the_garden")["ring"]
        for x, y in ((10.2, 231.8), (10.8, 236.2), (5.8, 232.2), (6.8, 229.8), (15.2, 238.2)):
            self.assertTrue(geom.inside(ring, x, y), (x, y))


if __name__ == "__main__":
    unittest.main()
