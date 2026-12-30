"""What hangs on a building's walls and roofs where its look says so (tools/town/fittings.py), and
the words that came with it: casing, hipped dormers, gaps in fences, a door's surround."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import test_town_sides as base  # noqa: E402

house, shop = base.house, base.shop
CLEAR = {"porches": [{"kind": "none"}], "dormers": []}


def near(m, mat, colour):
    """The points of a painted part in one colour."""
    return [p for key, (pos, _, _) in m.parts.items() if colour[1:] in str(key) for p in pos
            if key[0][0] == mat]  # fmt: skip


class Houses(unittest.TestCase):
    def test_casings_have_a_colour_apart_from_the_trim(self):
        m, _ = house(
            CLEAR | {"trim": "#ffffff", "casing": "#112233", "wall": ["siding", "#dddddd"]}
        )
        self.assertTrue(near(m, "concrete", "#112233"))
        self.assertTrue(near(m, "concrete", "#ffffff"))  # the eaves
        m, _ = house(CLEAR | {"trim": "#ffffff"})
        self.assertFalse(near(m, "concrete", "#112233"))

    def test_a_hipped_dormer_slopes_to_the_front_and_rises(self):
        d = {"side": "right", "at": 0.5, "wide": 2.4, "high": 1.6, "windows": 1}
        flat, _ = house(CLEAR | {"dormers": [d | {"roof": "shed"}], "roof": "#445566"})
        hip, _ = house(CLEAR | {"dormers": [d | {"roof": "hip"}], "roof": "#445566"})
        slopes = lambda m: {tuple(round(k, 2) for k in n)  # noqa: E731
                            for key, (_, normals, _) in m.parts.items() if "445566" in str(key)
                            for n in normals}  # fmt: skip
        self.assertGreater(len(slopes(hip)), len(slopes(flat)))

    def test_a_fence_runs_from_and_to_with_gaps(self):
        f = {"kind": "wall", "color": "#010203", "from": -0.5, "to": 1.0, "gaps": [[0.5, 3.0]]}
        m, _ = house(CLEAR | {"fences": [f]})
        xs = [p[0] for p in near(m, "stone", "#010203")]
        self.assertAlmostEqual(min(xs), -3.3, 1)
        self.assertAlmostEqual(max(xs), 7.65, 1)
        self.assertFalse([x for x in xs if 2.6 < x < 5.4])

    def test_solar_panels_lie_over_their_slope(self):
        m, _ = house(CLEAR | {"solar": [{"side": "right", "cols": 3, "rows": 1}]})
        pts = near(m, "metal", "#161c28")
        self.assertEqual(len({tuple(p) for p in pts}), 12)
        self.assertTrue(all(p[0] > 4 for p in pts))  # east of the ridge
        for x, _, z in pts:
            self.assertAlmostEqual(z, 10 + 6.3 + 0.8 * (8 - x) + 0.12, 1)

    def test_a_low_room_at_the_street_stays_where_the_look_names_its_own_porch(self):
        parts = ([0, 8, 0, 12, "ridge_y", 6.3, 0.8], [0, 8, -3, 0, "flat", 3.2, 0])
        known = {"porches": [{"kind": "stoop"}], "dormers": [], "wall": ["brick", "#884433"]}

        def wall(m):
            return [p for k, v in m.parts.items() if k[0][0] == "brick" for p in v[0] if p[1] < -1]

        self.assertFalse(wall(house(known, parts)[0]))
        self.assertTrue(wall(house(known | {"wings": True}, parts)[0]))

    def test_a_door_with_a_surround(self):
        row = {"front": {"1": [[0.5, "door", {"surround": "#0a0b0c", "head": "pediment"}]]}}
        m, _ = house(CLEAR | {"windows": row})
        z = [p[2] for p in near(m, "wood", "#0a0b0c")]
        self.assertGreater(max(z) - min(z), 2.5)


@unittest.skipUnless(base.HAS_LIBS, "shapely is not here")
class Flats(unittest.TestCase):
    def test_a_fire_escape_has_a_landing_on_each_floor(self):
        q = {"side": "left", "at": 0.5, "color": "#0b0c0d", "floors": [2, 3]}
        m, _ = shop({"floors": 3, "escapes": [q]})
        pts = near(m, "metal", "#0b0c0d")
        self.assertTrue(pts and all(p[0] <= 0.01 for p in pts))
        self.assertAlmostEqual(min(p[0] for p in pts), -1.1, 2)
        self.assertGreater(min(p[2] for p in pts), 12)  # the ladder ends out of reach

    def test_quoins_stand_at_both_ends_of_a_front(self):
        m, _ = shop({"floors": 3, "quoins": [{"sides": ["front"], "color": "#0b0c0d"}]})
        xs = {round(p[0], 1) for p in near(m, "concrete", "#0b0c0d")}
        self.assertEqual(xs, {0.0, 0.3, 0.5, 9.5, 9.7, 10.0})

    def test_shutters_hang_on_the_front_only(self):
        rows = {k: {"+": 2} for k in ("front", "right")}
        m, _ = shop({"floors": 2, "windows": rows, "shutters": "#0b0c0d"})
        pts = near(m, "wood", "#0b0c0d")
        self.assertTrue(pts and all(p[1] < 0.1 for p in pts))

    def test_a_board_on_a_bracket_has_words_on_both_faces(self):
        q = {"at": 0.3, "wide": 1.0, "text": ["ONE", "TWO"], "ink": "#0b0c0d"}
        m, _ = shop({"floors": 2, "blades": [q]})
        pts = near(m, "metal", "#0b0c0d")
        self.assertEqual({round(p[0], 2) for p in pts}, {2.96, 3.04})
        self.assertTrue(all(-1.15 <= p[1] <= -0.15 for p in pts))

    def test_one_awning_over_several_shops(self):
        shops = [{"from": 0, "to": 0.5}, {"from": 0.5, "to": 1}]
        q = {"from": 0.1, "to": 0.9, "color": "#0b0c0d", "deep": 1.0}
        m, _ = shop({"floors": 2, "shops": shops, "awnings": [q]})
        xs = [p[0] for p in near(m, "plaster", "#0b0c0d")]
        self.assertAlmostEqual(min(xs), 1, 2)
        self.assertAlmostEqual(max(xs), 9, 2)


if __name__ == "__main__":
    unittest.main()
