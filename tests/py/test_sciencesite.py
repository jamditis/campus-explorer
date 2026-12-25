"""The old Webster Hall's building site and the ground round it (blender/scripted/sciencesite)."""

import json
import math
import sys
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPTED = ROOT / "blender/scripted"
sys.path.insert(0, str(SCRIPTED))

import geom  # noqa: E402
import layout  # noqa: E402
from sciencesite import model  # noqa: E402


class ScienceSite(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lay = layout.load(SCRIPTED / "sciencesite")
        cls.near = {a: layout.load(SCRIPTED / a) for a in ("blanton", "reidground", "stonebohn")}
        cls.fence = next(b for b in cls.lay["buildings"] if b["style"] == "site_fence")
        plans = [json.loads(p.read_text()) for p in (SCRIPTED / "sciencesite").glob("*.json")]
        cls.marks = [m for p in plans for m in p.get("markings", ())]

    def on(self, x, y, lay=None):
        """The surface that shows at a place, or None outside the area."""
        lay = lay or self.lay
        if not geom.inside(lay["footprint"], x, y):
            return None
        hit = [q for q in lay["surfaces"] if geom.inside(q["ring"], x, y)]
        return max(hit, key=lambda q: q["layer"])["kind"] if hit else "lawn"

    def anywhere(self, x, y):
        return next((k for a in (self.lay, *self.near.values()) if (k := self.on(x, y, a))), None)

    def outline(self):
        return [p[:2] for s in self.fence["sides"] for p in s["line"][:-1]]

    def test_the_fence_closes_the_site(self):
        """The site is closed: the sides meet, and no way people take leads through the fence."""
        sides = self.fence["sides"]
        for a, b in zip(sides, sides[1:] + sides[:1], strict=True):
            self.assertLess(math.dist(a["line"][-1][:2], b["line"][0][:2]), 0.01, a["name"])
        ring = self.outline()
        self.assertTrue(geom.inside(ring, 115, 370))
        for x, y in ((66.0, 362.0), (69.5, 376.0), (78.2, 399.0), (81.0, 351.0), (160.0, 383.0),
                     (165.0, 372.0), (110.0, 412.0), (140.0, 409.0)):  # fmt: skip
            self.assertFalse(geom.inside(ring, x, y), (x, y))

    def test_the_fence_is_as_high_as_in_the_photograph(self):
        """August 2026, solved camera: cloth from 0.12 to 1.87 m, posts about 3 m apart."""
        self.assertEqual(self.fence["cloth"], [0.12, 1.87])
        for side in self.fence["sides"]:
            for p, q in zip(side["line"], side["line"][1:], strict=False):
                self.assertTrue(1.0 < math.dist(p[:2], q[:2]) < 3.8, side["name"])

    def test_banners_are_plain_fields(self):
        """The university's pictures and words stay out: a field is a colour of the paint list."""
        fields = [f for s in self.fence["sides"] for f in s.get("fields", ())]
        self.assertGreaterEqual(len(fields), 13)
        self.assertEqual({f[2] for f in fields} - set(model.PAINTS), set())
        self.assertFalse([p for p in self.lay["points"] if p["kind"] in ("lettering", "hall_sign")])

    def test_the_posts_face_outward_and_the_count_stays_small(self):
        parts = model.things(self.fence)
        for _, points, faces in parts:
            if len(faces) < 5:
                continue
            mid = [sum(p[k] for p in points) / len(points) for k in range(3)]
            for f in faces:
                a, b, c = (points[i] for i in f[:3])
                u, v = ([q[k] - a[k] for k in range(3)] for q in (b, c))
                n = (
                    u[1] * v[2] - u[2] * v[1],
                    u[2] * v[0] - u[0] * v[2],
                    u[0] * v[1] - u[1] * v[0],
                )
                self.assertGreater(sum(n[k] * (a[k] - mid[k]) for k in range(3)), 0)
        self.assertLess(sum(len(f) - 2 for _, _, faces in parts for f in faces), 2000)

    def test_fields_hang_on_the_outside(self):
        ring = self.outline()
        for s in self.fence["sides"]:
            for start, end, _ in s.get("fields", ()):
                p, q = model.at(s["line"], start), model.at(s["line"], end)
                a, b = model.shift(p, q, 0.3)
                self.assertFalse(geom.inside(ring, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2), s["name"])

    def test_paved_all_the_way_from_quad_road_past_the_fence_to_blanton_hall(self):
        way = [(30, 361), (48, 359), (58, 358.0), (65, 359.5), (65.5, 367), (69.5, 378), (74, 389),
               (78.2, 399), (81, 405), (82.5, 409)]  # fmt: skip
        self.walk(way, ("asphalt", "concrete"))

    def test_paved_all_the_way_over_the_plaza_to_stone_street(self):
        way = [(112, 413), (122.5, 417), (133, 412.5), (148, 406.5), (156, 393), (163, 383),
               (166, 372), (171, 371), (173, 365)]  # fmt: skip
        self.walk(way, ("asphalt", "concrete", "brick", "pavers"))
        for c in self.lay["curbs"]:  # LiDAR 2017: no step between plaza and street
            for x, y in ((168.05, 369.3), (170.95, 375.4), (174.0, 382.0), (177.1, 388.5)):
                self.assertGreater(geom.line_distance(c["line"], x, y, False), 1.5)

    def walk(self, way, kinds):
        for a, b in zip(way, way[1:], strict=False):
            n = math.ceil(math.dist(a, b) / 0.5)
            for i in range(n + 1):
                x, y = (a[k] + (b[k] - a[k]) * i / n for k in (0, 1))
                kind = self.anywhere(x, y)
                if kind is None:  # the seam of 0.1 m between two areas, closed by the export
                    beside = ((x + 0.15, y), (x - 0.15, y), (x, y + 0.15), (x, y - 0.15))
                    kind = next((k for p in beside if (k := self.anywhere(*p))), None)
                self.assertIn(kind, kinds, (round(x, 1), round(y, 1)))

    def test_accessible_stalls_are_blue_with_their_symbols(self):
        """NJ 2020 ortho: 20 in the east block of Lot 17, four at Blanton Hall, five in Lot 38."""
        kinds = Counter(m["name"].rsplit(" symbol", 1)[0].split(" east block")[0]
                        for m in self.marks if m["type"] == "wheelchair")  # fmt: skip
        self.assertEqual(sum(kinds.values()), 29, kinds)
        for m in self.marks:
            if m["type"] == "wheelchair":
                self.assertEqual(self.on(*m["at"]), "asphalt", m["name"])
        sides = [m for m in self.marks if "side" in m["name"] and "crossing" not in m["name"]]
        self.assertTrue(all(m["colour"] == "#4d86bd" for m in sides))

    def test_the_quad_road_stalls_and_the_stop_bar(self):
        names = [m["name"] for m in self.marks]
        self.assertEqual(sum("Quad Road stall divider" in n for n in names), 5)  # six stalls
        bar = next(m for m in self.marks if "stop bar of the exit lane" in m["name"])
        self.assertAlmostEqual(math.dist(*bar["path"]), 4.8, delta=0.3)

    def test_the_bank_has_its_conifers(self):
        trees = [p for p in self.lay["points"] if "conifer" in p["name"]]
        self.assertEqual(len(trees), 5)
        self.assertTrue(all(9 < p["height"] < 16 for p in trees))  # LiDAR 2017

    def test_grass_all_over_with_a_band_of_crushed_stone(self):
        """Photographs of July and August 2026: grass and weeds, one band of crushed stone."""
        stone = next(s for s in self.lay["surfaces"] if "crushed stone" in s["name"])
        self.assertTrue(200 < abs(geom.area(stone["ring"])) < 600)
        ring = self.outline()
        for x, y, *_ in stone["ring"]:
            self.assertTrue(geom.inside(ring, x, y), (x, y))
        grass = next(b for b in self.lay["buildings"] if b["style"] == "site_grass")
        for x, y, foot, high in grass["tufts"] + grass["weeds"]:
            self.assertTrue(geom.inside(ring, x, y), (x, y))
            self.assertFalse(geom.inside(stone["ring"], x, y), (x, y))
            self.assertTrue(130 < foot < 142 and 0.3 < high < 1.0)
        blades = model.tufts(grass)
        self.assertEqual({b[0] for b in blades}, {"straw", "weed"})
        self.assertLess(sum(len(faces) for _, _, faces in blades), 5500)

    def test_the_new_asphalt_is_darker_than_the_lots(self):
        """August 2026: new asphalt on Quad Road and the walkway, old asphalt in the exit lane."""
        places = {
            "sciencesite": [(30, 361), (45, 358.5), (54, 360.4), (66, 366.9), (78.2, 399)],
            "reidground": [(50, 359), (58, 355)],
            "dinerground": [(0, 362), (-60, 362)],
        }
        new = {}
        for area in places:
            plans = [json.loads(p.read_text()) for p in sorted((SCRIPTED / area).glob("*.json"))]
            marks = [m for p in plans for m in p.get("markings", ())]
            new[area] = [m for m in marks if "new asphalt" in m["name"]]
        self.assertEqual({m["colour"] for found in new.values() for m in found}, {"#5d5b58"})

        def dark(area, x, y):
            return any(geom.inside(geom.expand(m["ring"], True), x, y) for m in new[area])

        for area, points in places.items():
            for x, y in points:
                self.assertTrue(dark(area, x, y), (area, x, y))
        for x, y in ((58, 368), (30, 368), (52, 364)):  # the lane, the stalls, the stop bar
            self.assertFalse(dark("sciencesite", x, y), (x, y))
        for area, found in new.items():  # drawn before the lines that lie on it
            lay = layout.load(SCRIPTED / area)
            first = min(i for i, m in enumerate(lay["markings"]) if m["colour"] == "#5d5b58")
            under = [m for m in lay["markings"][:first] if "ring" in m]
            for m in under:
                x, y = m["ring"][0][:2]
                self.assertFalse(any(dark(a, x, y) for a in new), (area, x, y))
            self.assertTrue(found)

    def test_the_stop_sign_is_red_with_a_bare_back(self):
        sign = next(p for p in self.lay["points"] if p["kind"] == "post_sign")
        self.assertEqual((sign["word"], sign["colour"], sign["back"]), ("STOP", "#b3202c", True))

    def test_no_lawn_shows_beside_the_kerb_of_the_exit_lane(self):
        kerb = next(c for c in self.lay["curbs"] if "exit lane and the walkway" in c["name"])
        for x, y, *_ in geom.resample(kerb["line"], 0.4, False):
            if 361 < y < 409:
                for dx in (-0.06, 0.0, 0.06):
                    self.assertIn(self.on(x + dx, y), ("asphalt", "concrete"), (x + dx, y))

    def test_the_corner_of_lot_38_is_round_and_the_walk_rolls_onto_the_crossing(self):
        """NJ 2020 ortho: a round corner of lawn; the crossing's lines end at the walk's end."""
        court = layout.load(SCRIPTED / "dinerground")
        for x, y in ((15.6, 356.6), (17.0, 356.3)):
            self.assertEqual(self.on(x, y, court), "lawn")
        self.assertEqual(self.on(16.4, 355.3), "lawn")
        self.assertEqual(self.on(14.4, 357.2, court), "asphalt")
        for x, y in ((14.5, 360.0), (15.8, 358.6), (17.0, 357.9), (18.2, 357.7)):
            self.assertIn(self.on(x, y, court), ("asphalt", "concrete"))
        for c in court["curbs"] + self.lay["curbs"]:  # no kerb across the walk's end
            for x, y in ((16.6, 358.0), (17.0, 357.9), (18.45, 357.7)):
                self.assertGreater(geom.line_distance(c["line"], x, y, False), 0.35, c["name"])

    def test_the_walk_reaches_the_foot_of_the_fence(self):
        """August 2026: paving up to the fence along Quad Road, no strip of lawn before it."""
        line = next(s for s in self.fence["sides"] if s["name"] == "quad road")["line"]
        for s in range(3, 45, 3):
            x, y, _ = model.at(line, s)
            self.assertEqual(self.on(x - 0.01, y - 0.03), "concrete", (x, y))

    def test_the_walkway_over_lot_17_reaches_the_stair_without_a_kerb_or_grass(self):
        """The painted walkway ends at the head of the stair (dormlots): paving all the way, and the
        kerb of the lot stops beside it."""
        way = next(m for m in self.marks if m["name"] == "si lot 17 walkway")
        (x0, y0), (x1, y1) = way["line"][1], way["line"][0]
        n = math.dist((x0, y0), (x1, y1))
        stairs = layout.load(SCRIPTED / "dormlots")
        for k in range(12):
            d = 0.25 * k - 1
            p = (x1 + (x1 - x0) / n * d, y1 + (y1 - y0) / n * d)
            kind = self.on(*p) or self.on(*p, stairs)
            self.assertIn(kind, ("asphalt", "concrete", None), p)
        kerb = next(c for c in self.lay["curbs"] if c["name"] == "si kerb of lot 17, north")
        self.assertGreater(min(math.dist(p, (x1, y1)) for p in kerb["line"]), way["width"] / 2)

    def test_it_ends_beside_its_neighbours(self):
        """0.1 m to the ground of the others, and never over it."""
        plan = json.loads((SCRIPTED / "sciencesite/footprint.json").read_text())
        for a in plan["supersede"]["closes_gap_to"]:
            other = layout.load(SCRIPTED / a)["footprint"]
            for x, y, *_ in geom.resample(self.lay["footprint"], 1.0, True):
                self.assertFalse(geom.inside(other, x, y), (a, x, y))


if __name__ == "__main__":
    unittest.main()
