"""The Student Center Quad's plaza (blender/scripted/quadplaza): its levels and its steps."""

import json
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
SCRIPTED = ROOT / "blender/scripted"
sys.path.insert(0, str(SCRIPTED))

import court_steps  # noqa: E402
import geom  # noqa: E402
import layout  # noqa: E402

FLAT = {"line": [[0, 0], [10, 0], [10, 10]], "run": 1.5, "risers": 6}


def normal(verts, face):
    a, b, c = (np.array(verts[i]) for i in face[:3])
    return np.cross(b - a, c - a)


class Field(unittest.TestCase):
    def test_exact_at_its_points_and_level_between(self):
        pts = [[0, 0, 5], [10, 0, 5], [0, 10, 5], [10, 10, 5], [30, 5, 6]]
        f = court_steps.Field(pts)
        for x, y, z in pts:
            self.assertAlmostEqual(float(f(x, y)[0]), z, places=6)
        plane = court_steps.Field([[0, 0, 1], [4, 0, 2], [0, 4, 1], [4, 4, 2]])
        self.assertAlmostEqual(float(plane(2, 2)[0]), 1.5, places=6)


class Steps(unittest.TestCase):
    def setUp(self):
        self.upper = court_steps.Field([[0, 9, 1], [9, 0, 1], [-5, 0, 1], [5, 20, 1]])
        self.lower = court_steps.Field([[0, 9, 0.1], [9, 0, 0.1], [-5, 0, 0.1], [5, 20, 0.1]])

    def test_the_lower_level_lies_on_the_right(self):
        rows = court_steps.lines(FLAT)
        self.assertEqual(len(rows), 6)
        self.assertAlmostEqual(rows[0][0][1], 0.75)
        self.assertAlmostEqual(rows[-1][0][1], -0.75)

    def test_a_curved_flight_has_concentric_risers(self):
        # a corner of radius 6 on the line: every riser is an arc about the same centre
        bend = {"line": [[0, 0], [10, 0, 6], [10, 10]], "run": 1.2, "risers": 4}
        for off, row in zip((0.6, 0.2, -0.2, -0.6), court_steps.lines(bend), strict=True):
            turn = row[(row[:, 0] > 4.5) & (row[:, 1] < 5.5)]
            self.assertGreater(len(turn), 8)
            np.testing.assert_allclose(np.hypot(turn[:, 0] - 4, turn[:, 1] - 6), 6 - off, atol=0.02)

    def test_even_risers_from_level_to_level(self):
        rows = court_steps.lines(FLAT)
        top, foot, tread = court_steps.levels(rows, self.upper, self.lower)
        z = np.array([top, *tread, foot])
        np.testing.assert_allclose(-np.diff(z, axis=0), 0.15, atol=1e-6)

    def test_low_steps_end_in_ground_that_climbs(self):
        # the lower level rises along the first run: at its far end only half the height is left
        lower = court_steps.Field([[0, 9, 0.1], [9, 0, 0.55], [-5, 0, 0.1], [9, 9, 0.55]])
        rows = court_steps.lines(FLAT)
        top, foot, tread = court_steps.levels(rows, self.upper, lower, rise=0.15)
        z = np.array([top, *tread, foot])
        self.assertTrue((np.diff(z, axis=0) <= 1e-9).all(), "no step climbs again")
        self.assertTrue((tread[0] <= top - 0.15 + 1e-9).all(), "no step lower than the rise")
        self.assertTrue((np.array(tread) >= foot - 1e-9).all(), "no tread under the lower ground")

    def test_treads_look_up_and_risers_down_the_flight(self):
        verts, quads, _ = court_steps.faces(FLAT, self.upper, self.lower)
        area = 0.0
        for q in quads:
            n = normal(verts, q)
            if abs(n[2]) > 1e-6:
                self.assertGreater(n[2], 0)
                area += abs(n[2])
            else:  # a riser on the first run faces south, the lower side
                if max(verts[i][0] for i in q) < 8:
                    self.assertLess(n[1], 0)
        self.assertGreater(area, 1.5 * 18)


class EveryFlight(unittest.TestCase):
    def test_each_flight_goes_down_from_its_upper_level_to_its_lower(self):
        # a line with its points in the wrong order builds the flight backwards, a hole at each end
        def near(q, points):
            return min(np.hypot(q[0] - p[0], q[1] - p[1]) for p in points)

        seen = 0
        for path in sorted(SCRIPTED.glob("*/*.json")):
            plan = json.loads(path.read_text())
            fields = plan.get("fields", {}) if isinstance(plan, dict) else {}
            rows = [p for v in plan.values() if isinstance(v, list) for p in v] if fields else []
            for p in rows:
                if not isinstance(p, dict) or p.get("style") != "court_steps":
                    continue
                up, low = fields[p["upper"]], fields[p["lower"]]
                lines = court_steps.lines(p)
                top, foot = lines[0].mean(0), lines[-1].mean(0)
                with self.subTest(plan=path.name, flight=p["name"]):
                    right = near(top, up) + near(foot, low)
                    self.assertLess(right, near(top, low) + near(foot, up) + 0.5)
                seen += 1
        self.assertGreater(seen, 100)


class CurbLevel(unittest.TestCase):
    """A curb stands on the road beside it, also where that road has a level of its own."""

    ROAD = {"ring": [[0, 0], [10, 0], [10, 4], [0, 4]], "holes": [], "kind": "asphalt"}

    def test_a_curb_takes_the_level_of_the_road_beside_it(self):
        own = court_steps.own_level(
            [{**self.ROAD, "field": [[0, 0, 5], [10, 0, 6], [0, 4, 5], [10, 4, 6]]}]
        )
        line = [(0.5, 4.0), (5.0, 4.0), (9.5, 4.0), (14.0, 4.0)]
        z = court_steps.beside(line, 1.0, own, [4.0] * 4, lambda x, y, z: z)
        np.testing.assert_allclose(z, [5.05, 5.5, 5.95, 4.0], atol=1e-6)

    def test_a_road_on_the_graded_ground_leaves_the_curb_as_it_is(self):
        own = court_steps.own_level([self.ROAD])
        z = court_steps.beside([(1.0, 4.0), (9.0, 4.0)], 1.0, own, [4.0, 4.2], None)
        self.assertEqual(list(z), [4.0, 4.2])


class Builder(unittest.TestCase):
    def test_the_builder_keeps_the_winding_of_the_faces(self):
        """court_steps.faces winds every face outward. Blender's own guess turned open flights
        inside out: their treads looked down."""
        fakes = {n: mock.MagicMock() for n in ("kit", "ground")}
        with mock.patch.dict(sys.modules, fakes):
            sys.modules.pop("quadplaza.model", None)
            from quadplaza import model

            level = [[0, 9, 1], [9, 0, 1], [-5, 0, 1], [5, 20, 1]]
            low = [[x, y, 0.1] for x, y, _ in level]
            model.build({**FLAT, "upper": level, "lower": low}, "x")
            sys.modules.pop("quadplaza.model", None)
        fakes["kit"].Builder.return_value.finish.assert_called_once_with(weld=0.0, recalc=False)


class Kinds(unittest.TestCase):
    def test_every_material_kind_has_a_texture_category(self):
        # a kind the export does not know ships with no category, and the viewer draws it flat
        kinds = re.search(r"^KINDS = \{(.*?)^\}", (SCRIPTED / "kit.py").read_text(), re.M | re.S)
        words = {w.split("_")[0] for w in re.findall(r': "(\w+)"', kinds[1])}
        src = (ROOT / "tools/web-export/export_web.py").read_text()
        cats = re.search(r"^SW_CAT = \{(.*?)^\}", src, re.M | re.S)[1]
        known = set(re.findall(r'"(\w+)": ', cats))
        # these are drawn from their own colour, without a texture
        plain = {"coat", "foliage", "plastic", "rubber", "sign"}
        self.assertEqual(words - known - plain, set())


class Quad(unittest.TestCase):
    """The plan: two level courts and a flight that fills the opening between them."""

    @classmethod
    def setUpClass(cls):
        cls.lay = layout.load(SCRIPTED / "quadplaza")
        cls.steps = next(b for b in cls.lay["buildings"] if b["style"] == "court_steps")

    def test_the_inferred_brick_says_so(self):
        """Its bond and tone are not read from a photo, so its objects must end in _UNVERIFIED."""
        brick = [s for s in self.lay["surfaces"] if s["kind"] == "brick_pavers"]
        self.assertTrue(brick)
        self.assertEqual([s["name"] for s in brick if not s.get("unverified")], [])

    def test_the_opening_is_the_flights_outline(self):
        opening = next(s for s in self.lay["surfaces"] if s.get("opening"))
        ring = court_steps.outline(self.steps)
        self.assertAlmostEqual(abs(geom.area(opening["ring"])), abs(geom.area(ring)), delta=0.3)
        for x, y in opening["ring"]:
            self.assertLess(min(np.hypot(x - a, y - b) for a, b in ring), 0.05)

    def test_six_steps_of_fifteen_centimetres(self):
        upper, lower = (court_steps.Field(self.steps[k]) for k in ("upper", "lower"))
        rows = court_steps.lines(self.steps)
        top, foot, tread = court_steps.levels(rows, upper, lower, self.steps["rise"])
        z = np.array([top, *tread, foot])
        north = (rows[0][:, 0] > -36) & (rows[0][:, 0] < -15)
        rise = -np.diff(z[:, north], axis=0)
        self.assertGreater(rise.min(), 0.13)
        self.assertLess(rise.max(), 0.17)
        self.assertGreater(-np.diff(z, axis=0).max(), -1e-9)

    def test_the_courts_are_near_level(self):
        for key in ("upper", "lower"):
            for x, y, z in self.steps[key]:
                self.assertTrue(138.2 < z < 139.45, (x, y, z))


class Ends(unittest.TestCase):
    """The ground and the opening meet the first and the last riser of a flight."""

    def flight(self):
        level = lambda z: [[-5, -5, z], [5, -5, z], [-5, 5, z], [5, 5, z]]  # noqa: E731
        # down toward the south: the line runs west, so the lower level is on its left
        return dict(line=[[2, 0], [-2, 0]], run=2.0, risers=5, upper=level(1.0), lower=level(0.0))

    def test_an_opening_ends_at_the_risers(self):
        part = self.flight()
        rows = court_steps.lines(part)
        y = sorted((rows[0][0][1], rows[-1][0][1]))
        opening = dict(
            opening=True, ring=[(-2, y[0]), (2, y[0]), (2, y[1] + 0.1), (-2, y[1] + 0.1)]
        )
        landing = dict(ring=[(-2, y[1] + 0.1), (2, y[1] + 0.1), (2, 4), (-2, 4)])
        court_steps.fit_openings([opening, landing], [part])
        self.assertAlmostEqual(max(p[1] for p in opening["ring"]), y[1])
        self.assertAlmostEqual(min(p[1] for p in landing["ring"]), y[1])
        self.assertAlmostEqual(min(p[1] for p in opening["ring"]), y[0])

    def test_the_ground_lies_on_the_level_of_each_end(self):
        part = self.flight()
        (head, up, _), (foot, down, _) = court_steps.ends(part)
        at = np.array([head.mean(0) + up * r for r in (0.0, 0.3, 4.0)])
        z = court_steps.meet_ends(*at.T, [0.5, 0.5, 0.5], [part])
        self.assertAlmostEqual(z[0], 1.0)
        self.assertGreater(z[1], 0.9)
        self.assertAlmostEqual(z[2], 0.5)
        under = foot.mean(0) - down * 0.5  # beside or under the steps nothing changes
        self.assertAlmostEqual(court_steps.meet_ends(*under[:, None], [0.3], [part])[0], 0.3)
        wall = foot.mean(0) + down * 0.1  # another level, over a wall
        self.assertAlmostEqual(court_steps.meet_ends(*wall[:, None], [0.9], [part])[0], 0.9)


if __name__ == "__main__":
    unittest.main()
