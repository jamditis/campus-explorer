"""The gap between two areas with tiles of their own (blender/scripted/gaps.py)."""

import itertools
import json
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "blender" / "scripted"))

import gaps  # noqa: E402
import geom  # noqa: E402
import layout  # noqa: E402
import seam  # noqa: E402
import supersede  # noqa: E402

HERE = [(0, 0), (10, 0), (10, 5), (4, 5), (4, 9), (0, 9)]
# lies 0.1 m east of HERE's long side and in its inner corner
THERE = [(10.1, -3), (20, -3), (20, 20), (4.1, 20), (4.1, 5.1), (10.1, 5.1)]


def area(ring):
    return abs(geom.area(ring))


def box(ring):
    xs, ys = [p[0] for p in ring], [p[1] for p in ring]
    return min(xs), min(ys), max(xs), max(ys)


class Gaps(unittest.TestCase):
    def test_a_point_beside_a_gap_goes_across_it(self):
        x, y = gaps.across((10, 2), [THERE], 0.03)
        self.assertAlmostEqual(x, 10.13)
        self.assertAlmostEqual(y, 2)
        self.assertAlmostEqual(gaps.across((10, 2), [THERE], -0.01)[0], 10.09)

    def test_a_point_away_from_every_neighbour_stays(self):
        self.assertIsNone(gaps.across((0, 0), [THERE], 0.03))
        self.assertIsNone(gaps.across((10, 2), [], 0.03))

    def test_corners_point_at_corners(self):
        # the outer and the inner corner: both ends of the gap's bend, half a right angle each
        for p, q in (((10, 5), (10.1, 5.1)), ((4, 5), (4.1, 5.1))):
            x, y = gaps.across(p, [THERE], 0.0)
            self.assertLess(math.hypot(x - q[0], y - q[1]), 1e-9)

    def test_the_cut_takes_the_strip_and_not_the_neighbour(self):
        ring = gaps.closed(HERE, [THERE])
        self.assertGreater(area(ring), area(HERE) + 0.8)
        for x, y, *_ in geom.resample(ring, 0.1, True):
            self.assertFalse(geom.inside(THERE, x, y), (x, y))

    def test_the_outline_steps_across_where_a_gap_ends(self):
        # the neighbour lies beside the upper half only: the long run below it stays where it was
        ring = gaps.closed(
            [(0, 0), (5, 0), (5, 4), (5, 9), (0, 9)], [[(5.1, 4), (9, 4), (9, 9), (5.1, 9)]]
        )
        self.assertIn((5, 4), ring)
        self.assertIn((5, 9), ring)
        self.assertAlmostEqual(area(ring), 45 + 5 * 0.09, places=6)

    def test_the_cut_leaves_the_strip_of_a_neighbour_that_closes_the_gap_itself(self):
        # an older area ends where a new one begins: this area closes its gap to the old one, the
        # new one its gap to this area. Two cuts over one strip left it empty
        old = [(10.1, 0), (20, 0), (20, 9), (10.1, 9)]
        new = [(10.1, 3), (20, 3), (20, 6), (10.1, 6)]
        here = [(0, 0), (10, 0), (10, 9), (0, 9)]
        self.assertTrue(geom.inside(gaps.closed(here, [old]), 10.05, 4.5))
        ring = gaps.closed(here, [old], kept=[new])
        for y in (3.1, 4.5, 5.9):
            self.assertFalse(geom.inside(ring, 10.05, y), y)
        for y in (0.5, 2.5, 6.5, 8.5):
            self.assertTrue(geom.inside(ring, 10.05, y), y)
        self.assertGreater(area(ring), area(here))
        away = [(30, 0), (40, 0), (40, 9), (30, 9)]
        self.assertEqual(gaps.closed(here, [old], kept=[away]), gaps.closed(here, [old]))

    def test_one_of_two_neighbours_closes_a_gap(self):
        """No area's cut takes the strip that the neighbour's ground closes: both would cut away
        each other's, and the slot stays open."""
        lays = {d.name: (d, layout.load(d)) for d in layout.areas()}
        rules, found = {}, 0
        for name, (d, lay) in lays.items():
            if not (d / "footprint.json").exists():
                continue
            for other in supersede.closes(d):
                self.assertNotIn(name, supersede.closes(lays[other][0]), f"{name} and {other}")
                if not json.loads((lays[other][0] / "footprint.json").read_text()).get("own_tiles"):
                    continue
                if other not in rules:
                    rules[other] = supersede.area_rules(lays[other][0], True)["footprint"]
                foot = [(p[0], p[1]) for p in lays[other][1]["footprint"]]
                ring = [(p[0], p[1]) for p in lay["footprint"]]
                for x, y, *_ in geom.resample(ring, 1.0, True):
                    over = gaps.across((x, y), [foot], 0.0)
                    if over is None or geom.inside(foot, x, y):
                        continue
                    found += 1
                    mid = (x + over[0]) / 2, (y + over[1]) / 2
                    self.assertFalse(geom.inside(rules[other], *mid), f"{other} cuts {name}: {mid}")
        self.assertGreater(found, 1000)

    def test_a_paved_joint_is_closed(self):
        """Where paving runs on from one part into the next across a gap, one of the two closes
        the gap: its edge then meets the other's paving. Left open, both meet the far ground that
        stands in the gap, and the road bends to it from both sides."""
        kinds = ("asphalt", "concrete", "concrete_worn", "brick", "pavers", "brick_pavers")
        parts = {}
        for d in layout.areas():
            lay = layout.load(d)
            if not lay["footprint"]:
                continue
            ring = [(p[0], p[1]) for p in lay["footprint"]]
            paved = [geom.expand(s["ring"], True) for s in lay["surfaces"] if s["kind"] in kinds]
            parts[d.name] = dict(
                ring=(ring, box(ring)),
                paved=[(r, box(r)) for r in paved],
                closes=supersede.closes(d),
                claim=lay["claim"],
            )

        def within(ring, at):
            (x0, y0, x1, y1), (x, y) = ring[1], at
            return x0 <= x <= x1 and y0 <= y <= y1 and geom.inside(ring[0], x, y)

        joints, still_open = 0, []
        for (a, pa), (b, pb) in itertools.combinations(parts.items(), 2):
            if b in pa["claim"] or a in pb["claim"]:
                continue
            heirs = [p["ring"] for p in parts.values() if a in p["claim"] or b in p["claim"]]
            x0, y0, x1, y1 = pb["ring"][1]
            long = 0
            for x, y, *_ in geom.resample(pa["ring"][0], 1.0, True):
                if not (x0 - 1 <= x <= x1 + 1 and y0 - 1 <= y <= y1 + 1):
                    continue
                there, here = (gaps.across((x, y), [pb["ring"][0]], d) for d in (0.3, -0.5))
                if not there or within(pb["ring"], (x, y)):
                    continue
                if math.dist((x, y), there) < 0.3 + seam.TOL:
                    continue  # one shared edge, no gap (seam.py)
                if any(within(h, p) for h in heirs for p in (here, there)):
                    continue  # another part has taken the ground over
                long += any(within(r, here) for r in pa["paved"]) and any(
                    within(r, there) for r in pb["paved"]
                )
            if long >= 2:
                joints += 1
                if b not in pa["closes"] and a not in pb["closes"]:
                    still_open.append(f"{a} and {b}: {long} m")
        self.assertGreater(joints, 30)
        self.assertEqual(still_open, [])

    def test_paving_that_ends_just_short_of_the_outline_reaches_it(self):
        road = [(0.5, 1.0), (9.994, 1.0), (9.97, 4.0, 2.0), (0.5, 4.0)]
        [out] = gaps.to_outline([road], HERE)
        self.assertEqual([out[0], out[3]], [road[0], road[3]])
        self.assertAlmostEqual(out[1][0], 10.0 + gaps.PAST)
        self.assertAlmostEqual(out[2][0], 10.0 + gaps.PAST)
        self.assertEqual(out[2][1:], (4.0, 2.0))
        on = [(10.0, 1.0), (10.0, 4.0), (9.9, 4.0), (9.9, 1.0)]
        self.assertEqual(gaps.to_outline([on], HERE), [on])

    def test_a_painted_line_runs_up_to_the_joint_where_the_neighbour_goes_on_with_it(self):
        def line(*ps, colour="yellow"):
            return dict(line=list(ps), width=0.1, colour=colour)

        mine, go_on = line((2.0, 2.0), (9.2, 2.0)), line((9.9, 2.1), (15.0, 2.1))
        (out,) = gaps.lines_meet([mine], HERE, [go_on])
        self.assertEqual(out["line"][:2], mine["line"])
        self.assertAlmostEqual(out["line"][2][0], 10 + gaps.PAST)
        late = line((11.3, 2.0), (15.0, 2.0))  # each plan stops short of the joint
        self.assertEqual(gaps.lines_meet([mine], HERE, [late])[0]["line"], out["line"])
        back = line(*mine["line"][::-1])
        self.assertAlmostEqual(gaps.lines_meet([back], HERE, [go_on])[0]["line"][0][0], 10.02)
        for other in (
            line((9.9, 2.1), (15.0, 2.1), colour="white"),  # another paint
            line((9.9, 2.4), (15.0, 2.4)),  # the other line of a pair
            line((11.6, 2.0), (15.0, 2.0)),  # it begins far past the joint: a gap that is meant
            line((10.0, 1.0), (10.0, 5.0)),  # it crosses
        ):
            self.assertEqual(gaps.lines_meet([mine], HERE, [other])[0]["line"], mine["line"])
        short, ring = line((2.0, 2.0), (8.0, 2.0)), dict(ring=HERE, colour="white")
        self.assertEqual(gaps.lines_meet([short, ring], HERE, [go_on]), [short, ring])

    def test_the_published_gaps_are_closed(self):
        found = 0
        for d in layout.areas():
            lay = layout.load(d)
            if not lay["beside"]:
                continue
            found += 1
            foot = [(p[0], p[1]) for p in lay["footprint"]]
            ring = [(p[0], p[1]) for p in supersede.area_rules(d, True)["footprint"]]
            self.assertGreater(area(ring), area(foot))
            for x, y, *_ in geom.resample(ring, 0.5, True):
                for other in lay["beside"]:
                    self.assertFalse(geom.inside(other, x, y), f"{d.name} cuts into it at {x, y}")
            n = len(ring)
            for i in range(n):
                for j in range(i + 2, n - (i == 0)):
                    self.assertFalse(
                        supersede._crosses(ring[i], ring[i + 1], ring[j], ring[(j + 1) % n]),
                        f"{d.name}: the cut crosses itself at {ring[i]}",
                    )
        self.assertGreater(found, 0)


if __name__ == "__main__":
    unittest.main()
