"""The ground between CarParc Diem, Dinallo Heights and the Recreation Center (scripted/dormlots):
walks and lanes that go through, the stair's flights, Lot 19's arc, rocks beside the ways."""

import json
import math
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
SCRIPTED = ROOT / "blender/scripted"
sys.path.insert(0, str(SCRIPTED))

import geom  # noqa: E402
import layout  # noqa: E402

HERE = SCRIPTED / "dormlots"
NEIGHBOURS = ["blanton", "heightsground", "recground", "sciencesite", "stonebohn"]
PAVED = ("concrete", "concrete_worn", "asphalt", "pavers")
# the middle of each way people take without a stair, by foot and by car
WALKS = {
    "drive to Webster Road": [(29.6, 518), (28.3, 513), (24.8, 504.4), (23.4, 499), (14.8, 474),
                              (14.6, 470.6), (20, 468.3), (27.9, 466), (52, 472.4), (77.2, 479),
                              (77.7, 477), (88.0, 458.4)],
    "foot of the stair to the drive": [(10.6, 462.5), (14.0, 471.5)],
    "Webster Road, north side": [(87, 467.2), (101.6, 473.2), (116.9, 479.3), (119.7, 480.8),
                                 (122.4, 484.4), (125.5, 491.5), (128, 506), (132.2, 536)],
    "Blanton to the Recreation Center": [(139.5, 498.5), (140.8, 501), (140.9, 514), (141.7, 517),
                                         (145.6, 524.9), (158.3, 549.5)],
    "round the corner to Lot 19": [(141.7, 515), (143.4, 512.4), (145.7, 511.5), (176, 511.8),
                                   (178.6, 514), (178.8, 520.5)],
    "bus stop to Dinallo Heights": [(29.6, 518), (33.5, 530), (38, 538.5), (41.5, 543),
                                    (51, 547.8), (52.6, 549), (57.8, 552.7), (59, 549), (59, 541),
                                    (58, 534.3)],
}  # fmt: skip
LANES = {
    "Lot 25, both ways in": [(24, 509.5), (34, 506.5), (35.5, 505.9), (41, 515), (48, 534),
                             (54.5, 546)],
    "Lot 25, round the islands": [(41, 515), (33, 492), (33, 484), (44, 489), (49.5, 497),
                                  (57.5, 524), (50, 528)],
    "Lot 19": [(145, 507.5), (178, 508), (195, 509), (205, 506), (215, 490), (222, 481),
               (236, 489), (244, 505), (243.5, 522), (234, 555), (233, 568), (200, 554.5),
               (179, 536), (178, 528), (192, 519), (200, 506)],
    "Webster Road": [(74, 457), (84, 462), (100, 468.5), (118, 476), (127, 486), (131, 500),
                     (136, 535)],
}  # fmt: skip


def along(line, step=0.5):
    for a, b in zip(line, line[1:], strict=False):
        n = max(1, round(math.dist(a, b) / step))
        yield from ((a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n))
    yield line[-1]


def crosses(a, b, c, d):
    def side(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])

    return side(a, b, c) * side(a, b, d) < 0 and side(c, d, a) * side(c, d, b) < 0


class DormLots(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lay = layout.load(HERE)
        cls.area = json.loads((HERE / "footprint.json").read_text())
        cls.rings = [(s, geom.expand(s["ring"], True)) for s in cls.lay["surfaces"]]
        cls.kerbs = [geom.expand(c["path"], False) for c in cls.lay["curbs"]]

    def on_top(self, x, y):
        found = [s for s, ring in self.rings if geom.inside(ring, x, y)]
        return max(found, key=lambda s: s["layer"]) if found else {"name": "", "kind": ""}

    def test_tiles_of_its_own_beside_its_neighbours(self):
        """0.1 m from every area with tiles of its own (the export closes it): no overlap."""
        self.assertTrue(self.area["own_tiles"] and self.area["own_tiles_why"])
        self.assertEqual(self.area["build_after"], NEIGHBOURS)
        rules = self.area["supersede"]
        self.assertEqual(rules["claim"], ["northeast", "webster"])
        self.assertEqual(rules["closes_gap_to"], NEIGHBOURS)
        mine = geom.expand(self.area["footprint"], True)
        for name in NEIGHBOURS:
            other = layout.load(SCRIPTED / name)["footprint"]
            near = min(geom.line_distance(mine, *p[:2], True) for p in other)
            self.assertTrue(0.05 < near < 0.15, (name, near))
            for p in along([q[:2] for q in other]):
                self.assertFalse(geom.inside(mine, *p), (name, p))

    def test_every_walk_goes_through_without_a_stair_or_a_kerb(self):
        for name, way in WALKS.items():
            for x, y in along(way):
                top = self.on_top(x, y)
                self.assertIn(top["kind"], PAVED, (name, round(x, 1), round(y, 1)))
                self.assertFalse(top.get("opening"), (name, x, y))
            for kerb in self.kerbs:
                for a, b in zip(way, way[1:], strict=False):
                    for c, d in zip(kerb, kerb[1:], strict=False):
                        self.assertFalse(crosses(a, b, c[:2], d[:2]), (name, a, b, c))

    def test_every_lane_goes_through(self):
        """Asphalt all along: no lawn across the lanes, no island in the way."""
        for name, way in LANES.items():
            for x, y in along(way):
                self.assertEqual(self.on_top(x, y)["kind"], "asphalt", (name, x, y))
                near = min(geom.line_distance(k, x, y, False) for k in self.kerbs)
                self.assertGreater(near, 1.2, (name, round(x, 1), round(y, 1)))

    def test_lot_19_ends_in_one_arc(self):
        """The 2020 ortho: from (250, 510) round to (231, 477) on a radius of 48 m, with stalls."""
        kerb = next(c for c in self.lay["curbs"] if c["name"] == "dl kerb of the lot, east")
        corner = next(p for p in kerb["path"] if len(p) > 2 and p[2] > 45)
        self.assertAlmostEqual(corner[2], 48.2, delta=1)
        for at in ((246.5, 504), (243.5, 495.5), (237, 486.5)):  # was bare terrain
            self.assertEqual(self.on_top(*at)["kind"], "asphalt", at)

    def test_the_stair_climbs_what_the_scan_shows(self):
        """Six flights from 126.71 to 136.13 m (LiDAR 2017), every riser between 14 and 17 cm."""
        flights = [b for b in self.lay["buildings"] if b["style"] == "court_steps"]
        self.assertEqual(len(flights), 6)
        ends = []
        for b in flights:
            up, down = (sum(p[2] for p in b[k]) / len(b[k]) for k in ("upper", "lower"))
            self.assertTrue(0.14 < (up - down) / b["risers"] < 0.17, b["name"])
            ends += [up, down]
        self.assertAlmostEqual(max(ends), 136.13, delta=0.05)
        self.assertAlmostEqual(min(ends), 126.71, delta=0.05)

    def test_rocks_and_brush_stand_beside_the_ways(self):
        rocks = [p for p in self.lay["points"] if p["kind"] == "boulder"]
        self.assertGreater(len(rocks), 80)
        for p in rocks:
            self.assertTrue(0.4 < p["length"] < 3 and p["height"] < 1.25 * p["length"], p["name"])
            self.assertNotIn(self.on_top(*p["at"])["kind"], PAVED, p["name"])
        ways = [(*q, name) for name, way in WALKS.items() for q in along(way)]
        for p in self.lay["points"]:
            if p["kind"] == "clump":
                near = min(math.dist(p["at"], q[:2]) for q in ways)
                self.assertGreater(near, p.get("width", p["height"]) / 2 + 0.8, p["name"])

    def test_posts_and_bins_leave_the_walks_free(self):
        # 0.8 m to either side of the middle of a way: a wheelchair passes every post
        ways = [(*q, name) for name, way in WALKS.items() for q in along(way)]
        for p in self.lay["points"]:
            near, way = min((math.dist(p["at"], q[:2]), q[2]) for q in ways)
            self.assertGreater(near, 0.8, f"{p['name']} on the {way}")
            top = self.on_top(*p["at"])["kind"]
            if p["kind"] in ("tree", "clump", "boulder", "equipment_box"):
                self.assertNotEqual(top, "concrete", p["name"])
            if p["kind"] in ("post_sign", "hall_sign", "post_lamp", "litter_bin"):
                self.assertNotEqual(top, "asphalt", p["name"])

    def test_a_tree_stands_once(self):
        trees = [p for p in self.lay["points"] if p["kind"] == "tree"]
        for i, p in enumerate(trees):
            for q in trees[:i]:
                self.assertGreater(math.dist(p["at"], q["at"]), 4, p["name"])
        # the main model's three beeches that hang over the ground go by volumes of their own
        volumes = [v for v in self.area["supersede"]["volumes"] if "tree" in v["name"]]
        self.assertEqual(len(volumes), 8)
        self.assertTrue(all(v["keep"] == ["^(?!Tree_)"] for v in volumes))


if __name__ == "__main__":
    unittest.main()
