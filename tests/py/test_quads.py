"""The quads of the core campus (blender/scripted/quads): one plan file per section."""

import json
import math
import re
import sys
import unittest
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
SCRIPTED = ROOT / "blender/scripted"
sys.path.insert(0, str(SCRIPTED))

import court_steps  # noqa: E402
import geom  # noqa: E402
import layout  # noqa: E402
import plants  # noqa: E402

LISTS = ("surfaces", "curbs", "fences", "buildings", "points")
HANGS = re.compile(r"\b(duct|pipe|box|cabinet|desk)\b")  # drawn as walls, clear of the ground
GUESS = re.compile(r"\b(guess|inferred|assumed|unverified)", re.I)


def off_path(path, x, y):
    """The distance from a point to a polyline."""
    best = math.inf
    for (ax, ay), (bx, by) in zip(path, path[1:], strict=False):
        dx, dy = bx - ax, by - ay
        t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy or 1.0)))
        best = min(best, math.hypot(x - ax - t * dx, y - ay - t * dy))
    return best


class Quads(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lay = layout.load(SCRIPTED / "quads")

    def test_every_name_is_used_once(self):
        """Two things of one name become `name` and `name.001`: no rule or test finds the second."""
        for key in LISTS:
            twice = [n for n, c in Counter(o["name"] for o in self.lay[key]).items() if c > 1]
            self.assertEqual(twice, [], key)

    def test_everything_names_its_source_and_a_guess_says_so(self):
        for key in LISTS:
            for o in self.lay[key]:
                self.assertTrue(o.get("evidence") or o.get("unverified"), f"{key} {o['name']}")
                if GUESS.search(str(o.get("evidence", ""))):
                    self.assertTrue(o.get("unverified"), f"{key} {o['name']}: {o['evidence']}")

    def test_the_alumni_green_keeps_what_the_photographs_show(self):
        """The plaza before Susan A. Cole Hall: the hall's gable gives its axis (its front wall's
        middle and direction as in blender/alumni_green_fixes.py)."""
        foot, turn, half = (-105.2, -62.85), math.radians(-13.5), 11.84
        along, out = (math.cos(turn), math.sin(turn)), (-math.sin(turn), math.cos(turn))

        def place(p):
            """(metres east of the door's axis, metres out from the wall)"""
            d = (p[0] - foot[0], p[1] - foot[1])
            return d[0] * along[0] + d[1] * along[1], d[0] * out[0] + d[1] * out[1]

        def ring(name):
            s = next(s for s in self.lay["surfaces"] if s["name"] == name)
            return [place(p) for p in s["ring"]]

        def middle(points):
            return [sum(p[k] for p in points) / len(points) for k in (0, 1)]

        brick = ring("gr plaza brick")
        self.assertLess(min(u for u, _ in brick), -half)  # as wide as the gable
        self.assertGreater(max(u for u, _ in brick), half)
        edge = max(v for _, v in brick)
        self.assertAlmostEqual(edge, 14.4, delta=0.25)
        band = ring("gr plaza white quatrefoil")
        self.assertAlmostEqual(middle(band)[0], 0, delta=0.15)
        self.assertAlmostEqual(middle(band)[1], 6.3, delta=0.4)
        for k in (0, 1):
            self.assertAlmostEqual(max(p[k] for p in band) - min(p[k] for p in band), 9, delta=0.6)
        look = {s["name"]: s for s in self.lay["surfaces"]}
        for name in ("gr plaza brick", "gr plaza middle"):
            self.assertEqual(look[name]["bond"], "herringbone")
        white = plants.colour(look["gr plaza white quatrefoil"]["colour"])
        self.assertGreater(min(int(white[k : k + 2], 16) for k in (1, 3, 5)), 205)
        slabs = [ring(f"gr name slab {k}") for k in range(1, 5)]
        self.assertAlmostEqual(middle([p for s in slabs for p in s])[0], 0, delta=0.15)
        self.assertEqual(slabs, sorted(slabs, key=lambda s: s[0][0]))  # read from the door
        for s in slabs:
            for u, v in s:
                self.assertTrue(edge - 1.1 < v < edge, (u, v))
        name = next(p for p in self.lay["points"] if p["kind"] == "lettering")
        self.assertEqual(name["text"], "ALUMNI GREEN")
        self.assertAlmostEqual(name["angle"], math.degrees(turn), places=1)
        self.assertEqual(name["places"], sorted(name["places"]))
        self.assertAlmostEqual(place(name["at"])[0], 0, delta=0.1)

    def test_steps_can_be_climbed(self):
        flights = [b for b in self.lay["buildings"] if b.get("style") == "court_steps"]
        self.assertGreaterEqual(len(flights), 5)
        for f in flights:
            up, low = court_steps.Field(f["upper"]), court_steps.Field(f["lower"])
            row = court_steps.lines(f)
            top, foot = row[0][len(row[0]) // 2], row[-1][len(row[-1]) // 2]
            riser = float(up(*top)[0] - low(*foot)[0]) / f["risers"]
            tread = f["run"] / max(1, f["risers"] - 1)
            with self.subTest(f["name"], riser=round(riser, 3), tread=round(tread, 3)):
                self.assertTrue(0.10 <= riser <= 0.22)  # the amphitheatre's east stair is steep
                self.assertGreater(tread, 0.24)

    def test_no_old_wall_stands_across_the_steps(self):
        """The main model's white terrace walls stood across the middle steps at Chapin Hall and in
        the beds at Panzer: a ring takes them, wherever the photographs show none."""
        rules = json.loads((SCRIPTED / "quads/footprint.json").read_text())["supersede"]["volumes"]
        wall = "WS105_Chapin_E_bank_retaining_wall_white_ortho2020 WS105_white"
        rings = [
            v["ring"]
            for v in rules
            if "ring" in v
            and not v.get("scripted")
            and not any(re.search(k, wall) for k in v.get("keep", []))
        ]
        for place in ((-208.9, -174.75), (-207.6, -171.7), (-211.5, -186), (-228, -167.2)):
            self.assertTrue(any(geom.inside(r, *place) for r in rings), place)

    def test_the_old_ground_goes_and_the_halls_keep_their_parts(self):
        """The cut that clears the main model's walks and plants goes by names. A part it does not
        know goes too: Morehead Hall once lost every window (47 copies of one mesh) this way."""
        rules = json.loads((SCRIPTED / "quads/footprint.json").read_text())["supersede"]["volumes"]
        keep = next(v["keep"] for v in rules if v["name"] == "old_core")
        for part, stays in (
            ("MH_Win_Paired_Casement_frame MH_win_frame_wood_dark.001", True),
            ("MH_Win_Paired_Casement_glass.009 CCOM_atrium_glass_interior", True),
            ("Morehead010 six-row frame MH_win_frame_wood_dark.001", True),
            ("Morehead_008_frame MH_win_frame_wood_dark.001", True),
            ("Morehead arched window frame Window_frame_brown", True),
            ("MOREHEAD HALL Lettering_bronze", True),  # a mesh's name, not its object's
            ("Scalloped lattice geometry MH grille provisional reddish ceramic", True),
            ("Memorial Auditorium roof (LiDAR levels) Roof_tile_or_membrane", True),
            ("Susan A. Cole Hall walls TW_Cole_stucco_cream_UNVERIFIED", True),
            ("CCOM_Win_Wing_A_frame OH_Schmitt_win_frame_red_brown", True),
            ("Morehead west bed brick edging Brick_edging", False),
            ("Morehead west planting bed (mulch) Mulch_bed", False),
            ("Lamp_Post_Acorn_Period PowderCoat_Black", False),
            ("Tree_RedMaple_LOD1_v2Oct Bark_Maple.001", False),
        ):
            with self.subTest(part):
                self.assertEqual(any(re.search(p, part) for p in keep), stays)

    def test_the_road_before_university_hall_lies_level_with_its_walk(self):
        """In the 2023 scan the road is no higher than the flush bands and the walk beside it;
        smoothed together with the banks on both sides it stood 0.1 to 0.15 m over them."""
        level = court_steps.own_level(self.lay["surfaces"])
        for walk, road, z in (
            ((-117.0, 210.0), (-113.5, 210.0), 139.10),
            ((-116.6, 222.0), (-112.7, 222.0), 139.20),
            ((-116.3, 230.0), (-112.1, 230.0), 139.30),
        ):
            with self.subTest(y=road[1]):
                self.assertAlmostEqual(level(*road), z, delta=0.03)
                self.assertGreater(level(*walk), level(*road))
                self.assertLess(level(*walk) - level(*road), 0.17)

    def test_a_chain_hangs_from_posts(self):
        """`details.chain` draws the chain only; its posts are points of the plan."""
        posts = [p["at"][:2] for p in self.lay["points"] if "at" in p]
        for f in self.lay["fences"]:
            for q in f["path"] if f["kind"] == "chain" else ():
                near = min(math.dist(q[:2], p) for p in posts)
                self.assertLess(near, 0.1, f"{f['name']} at {q}")

    def test_nothing_stands_in_a_wall(self):
        """A lamp, bench or tree in a wall. (Plants and boulders may: they lie against it; so may a
        thing whose `base` puts it on top of the wall, or under it.)"""
        walls = [
            (w, [p[:2] for p in geom.expand(w["path"], False)])
            for w in self.lay["fences"]
            if w["kind"].startswith("wall")
        ]
        self.assertTrue(walls)
        for p in self.lay["points"]:
            if p["kind"] in ("clump", "boulder", "string_lights") or "at" not in p:
                continue
            for w, path in walls:
                if "base" in p and "top" in w and "foot" in w:
                    low, high = np.min(w["foot"]), np.max(w["top"])
                    if p["base"] > high - 0.02 or p["base"] + p.get("height", 1.0) < low + 0.1:
                        continue
                gap = off_path(path, *p["at"][:2]) - w.get("thickness", 0.3) / 2
                with self.subTest(p["name"], wall=w["name"], gap=round(gap, 2)):
                    self.assertGreater(gap, 0.0)

    def test_a_wall_between_two_levels_reaches_the_lower_one(self):
        """Else one looks under the upper level through the gap below the wall. Held where the plan
        gives the ground beside the wall as measured heights (`field`)."""
        seen = 0
        for f in sorted((SCRIPTED / "quads").glob("*.json")):
            plan = json.loads(f.read_text())
            fields = plan.get("fields", {})
            floors = [s for s in plan.get("surfaces", []) if s.get("field") in fields]
            for w in plan.get("fences", []):
                if not (floors and w["kind"].startswith("wall") and "foot" in w):
                    continue
                if HANGS.search(w["name"]):
                    continue
                path = [p[:2] for p in geom.expand(w["path"], False)]
                run = np.cumsum(
                    [0, *(math.dist(p, q) for p, q in zip(path, path[1:], strict=False))]
                )
                given = np.atleast_1d(w["foot"])
                feet = np.interp(run, np.linspace(0, run[-1], len(given)), given)
                if len(given) == len(path):
                    feet = given
                reach = w.get("thickness", 0.3) / 2 + 0.15
                for k, ((ax, ay), (bx, by)) in enumerate(zip(path, path[1:], strict=False)):
                    dx, dy, size = bx - ax, by - ay, math.dist((ax, ay), (bx, by))
                    for t, e in ((t, e) for t in (0.25, 0.5, 0.75) for e in (-reach, reach)):
                        at = (ax + t * dx - e * dy / size, ay + t * dy + e * dx / size)
                        for s in floors:
                            if not geom.inside(geom.expand(s["ring"], True), *at):
                                continue
                            near = min(fields[s["field"]], key=lambda q: math.dist(q[:2], at))
                            if math.dist(near[:2], at) < 2.0:
                                seen += 1
                                with self.subTest(w["name"], floor=s["name"]):
                                    foot = feet[k] + t * (feet[k + 1] - feet[k])
                                    self.assertLess(foot, near[2] + 0.35)
        self.assertGreater(seen, 100)


if __name__ == "__main__":
    unittest.main()
