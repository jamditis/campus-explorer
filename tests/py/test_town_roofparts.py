"""What stands on and hangs from the roofs of the town kit's houses (tools/town/roofparts.py)."""

import importlib.util
import sys
import unittest
from pathlib import Path

from test_town_houses import GABLE, KIT, built, faces, seen_into

HAS_LIBS = all(importlib.util.find_spec(n) for n in ("shapely", "numpy"))
TOWN = Path(__file__).resolve().parents[2] / "tools" / "town"
Part = KIT["houses"].Part
FOOT = 10.0
DORMER = {"side": "front", "at": 0.5, "wide": 1.8, "high": 1.6, "back": 0.7}
LONG = [0, 12, 0, 8, "ridge_x", 6.0, 0.8]  # its eaves to the street


def says(**look):
    """A house 12 m long with its front to the south, seen from the street."""
    return built([LONG], lambda x, y: y, says={"front": "s", **look},
                 given=frozenset(look))  # fmt: skip


def tone(m, colour):
    return [q for (mat, *_), (pos, *_) in m.parts.items() if mat[2] == colour for q in pos]


class Gutters(unittest.TestCase):
    def test_a_gutter_runs_under_each_level_eaves_and_a_pipe_goes_to_the_ground(self):
        at = tone(says(gutters={"color": "#123456"}), "#123456")
        high = [q for q in at if q[2] > FOOT + 5.7]
        self.assertAlmostEqual(-0.11, min(q[1] for q in high), 2)
        self.assertAlmostEqual(8.11, max(q[1] for q in high), 2)
        self.assertLess(min(q[2] for q in at), FOOT + 0.1)
        self.assertTrue(all(-0.01 < q[0] < 12.01 for q in at))  # none along the gables

    def test_a_look_may_say_that_there_is_none_and_a_garage_has_none(self):
        rule, none = says(), says(gutters=False)
        self.assertGreater(rule.triangles(), none.triangles())
        garage = {"front": "s", "windows": {"front": {"1": [[0.5, "wide_garage"]]}},
                  "porches": [{"kind": "none"}]}  # fmt: skip
        self.assertEqual(says(**garage).triangles(), says(**garage, gutters=False).triangles())

    def test_a_pipe_ends_on_the_roof_of_a_porch(self):
        look = {"porches": [{"kind": "open", "at": 0.5, "wide": 11.8, "deep": 2, "height": 3}]}
        m = says(**look, gutters={"color": "#123456"})
        front = [q for q in tone(m, "#123456") if q[1] < 1]
        self.assertGreater(min(q[2] for q in front), FOOT + 3)

    def test_no_gutter_stands_in_a_roof_beside_it(self):
        wing = [2, 6, -4, 0, "ridge_y", 6.0, 0.8]
        m = built([LONG, wing], lambda x, y: y, says={"gutters": {"color": "#123456"}},
                  given=frozenset(["gutters"]))  # fmt: skip
        across = [q for q in tone(m, "#123456") if q[2] > FOOT + 5.7 and abs(q[1] + 0.055) < 0.06]
        self.assertFalse([q for q in across if 2.2 < q[0] < 5.8])


class Clipped(unittest.TestCase):
    def test_the_small_hip_takes_the_peak_and_leaves_the_ridge(self):
        p, whole = Part([0, 8, 0, 12, "jerkin_y", 6, 0.8]), Part(GABLE)
        self.assertAlmostEqual(whole.top(), p.top())
        self.assertAlmostEqual(whole.z(4, 6), p.z(4, 6))
        self.assertLess(p.z(4, 0), whole.z(4, 0) - 0.8)
        self.assertAlmostEqual(whole.z(1, 0), p.z(1, 0))
        one = Part([0, 8, 0, 12, "jerkin_s", 6, 0.8])
        self.assertAlmostEqual(whole.z(4, 12), one.z(4, 12))
        self.assertLess(one.z(4, 0), whole.z(4, 0) - 0.8)

    def test_its_planes_cover_the_house_once_and_lie_on_its_heights(self):
        for kind in ("jerkin_x", "jerkin_y", "jerkin_n", "jerkin_e"):
            p = Part([1, 9, 2, 14, kind, 6, 0.8])
            area = 0.0
            for f in p.planes():
                ring = zip(f, [*f[1:], f[0]], strict=True)
                area += sum(a[0] * b[1] - a[1] * b[0] for a, b in ring) / 2
            self.assertAlmostEqual(96, area, msg=kind)

    def test_its_walls_close_under_the_roof(self):
        m = built([[0, 8, 0, 12, "jerkin_y", 6.0, 0.8]])
        self.assertEqual([], [s for z in (12, 15, 17, 17.6) for s in seen_into(m, z)])


class Dormers(unittest.TestCase):
    def test_a_pointed_one_is_steep_and_a_round_one_is_an_arch(self):
        heights, steps = {}, {}
        for roof in ("gable", "pointed", "round"):
            m = says(gutters=False, dormers=[DORMER | {"roof": roof}])
            line = {round(q[2], 2) for t, _ in faces(m, "roof") for q in t if q[1] < 1.2}
            heights[roof] = max(line)
            steps[roof] = len(line)
        self.assertGreater(heights["pointed"], heights["gable"] + 0.7)
        self.assertGreater(steps["round"], steps["gable"] + 2)


@unittest.skipUnless(HAS_LIBS, "needs shapely and numpy")
class Whole(unittest.TestCase):
    def test_every_body_looks_outside_and_nothing_hangs_in_the_air(self):
        sys.path.insert(0, str(TOWN))
        import loose
        import outward

        for look in (
            {},
            {"rake": "brackets"},
            {"rake": "braces"},
            {"lanterns": [{"at": 0.5, "vane": True}]},
            {"lanterns": [{"at": 0.3, "roof": "dome"}, {"at": 0.7, "roof": "flat"}]},
            {"skylights": [{"side": k, "at": 0.4} for k in ("front", "back")]},
            {
                "dormers": [
                    DORMER | {"roof": k, "side": s}
                    for k in ("pointed", "round")
                    for s in ("front", "back")
                ]
            },  # fmt: skip
        ):
            m = says(**look)
            self.assertEqual([], outward.town(m), look)
            self.assertEqual([], loose.town(m, lambda x, y: FOOT), look)

    def test_a_skylight_looks_up_and_lies_on_its_slope(self):
        m = says(gutters=False, windows={k: [] for k in ("front", "back", "left", "right")},
                 skylights=[{"at": 0.5, "up": 1.5}])  # fmt: skip
        glass = [(t, n) for t, n in faces(m, "glass") if n[2] > 0.3]
        self.assertEqual(2, len(glass))
        roof = Part(LONG)
        for t, n in glass:
            self.assertLess(n[1], -0.3)
            for x, y, z in t:
                self.assertAlmostEqual(0.112, z - FOOT - roof.z(x, y), 2)

    def test_a_skylight_over_the_side_of_a_gable_lies_on_the_slope_there(self):
        m = says(gutters=False, windows={k: [] for k in ("front", "back", "left", "right")},
                 skylights=[{"side": "right", "at": 0.25, "up": 1.5}])  # fmt: skip
        glass, roof = [t for t, n in faces(m, "glass") if n[2] > 0.3], Part(LONG)
        self.assertEqual(2, len(glass))
        for x, y, z in (q for t in glass for q in t):
            self.assertAlmostEqual(0.112, z - FOOT - roof.z(x, y), 2)


if __name__ == "__main__":
    unittest.main()
