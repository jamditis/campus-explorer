"""What hangs on a building's walls and roofs where its look says so (tools/town/fittings.py), and
the words that came with it: casing, hipped dormers, gaps in fences, a door's surround."""

import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).parent))
import test_town_sides as base  # noqa: E402

house, shop = base.house, base.shop
CLEAR = {"porches": [{"kind": "none"}], "dormers": []}


def near(m, mat, colour):
    """The points of a painted part in one colour; letters have no surface of the kit: `""`."""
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

    def test_a_low_wall_is_of_brick_with_a_coping(self):
        f = {"kind": "wall", "material": "brick", "color": "#884433", "cap": "#010203", "high": 0.6}
        m, _ = house(CLEAR | {"wall": ["siding", "#ffffff"], "fences": [f]})
        brick = [p for k, v in m.parts.items() if k[0][0] == "brick" for p in v[0]]
        self.assertAlmostEqual(
            max(p[2] for p in brick), min(p[2] for p in near(m, "concrete", "#010203"))
        )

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

    def test_an_awning_stands_out_before_a_closed_porch(self):
        q = {"side": "front", "from": 0.2, "to": 0.8, "z": 2.8, "color": "#0b0c0d", "deep": 0.5}
        ys = [[p[1] for p in near(house(CLEAR | {"awnings": [q | more]})[0], "plaster", "#0b0c0d")]
              for more in ({}, {"out": 2.0})]  # fmt: skip
        self.assertAlmostEqual(max(ys[0]) - max(ys[1]), 2.0, 2)

    def test_a_flue_runs_up_outside_the_wall_and_over_the_eaves(self):
        m, _ = house(CLEAR | {"flues": [{"side": "right", "at": 0.3, "color": "#0b0c0d"}]})
        pts = near(m, "metal", "#0b0c0d")
        self.assertGreater(max(p[2] for p in pts), 10 + 6.3 + 1)  # the eaves
        self.assertGreater(min(p[0] for p in pts), 7.65)  # clear of the wall

    def test_a_stack_stands_on_a_flat_roof(self):
        q = {"side": "front", "at": 0.5, "back": 3, "high": 1.5, "wall": ["brick", "#0b0c0d"]}
        m, _ = shop({"stacks": [q]})
        pts = near(
            m, "brick", base.looks.material("brick", "#0b0c0d")[2]
        )  # the kit shifts it a little
        self.assertTrue(pts)
        # its foot reaches the roof behind a parapet of 1.5 m
        self.assertAlmostEqual(max(p[2] for p in pts) - min(p[2] for p in pts), 3.1, 2)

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
        pts = near(m, "", "#0b0c0d")
        self.assertEqual({round(p[0], 2) for p in pts}, {2.96, 3.04})
        self.assertTrue(all(-1.15 <= p[1] <= -0.15 for p in pts))

    def test_one_awning_over_several_shops(self):
        shops = [{"from": 0, "to": 0.5}, {"from": 0.5, "to": 1}]
        q = {"from": 0.1, "to": 0.9, "color": "#0b0c0d", "deep": 1.0}
        m, _ = shop({"floors": 2, "shops": shops, "awnings": [q]})
        xs = [p[0] for p in near(m, "plaster", "#0b0c0d")]
        self.assertAlmostEqual(min(xs), 1, 2)
        self.assertAlmostEqual(max(xs), 9, 2)


class Yards(unittest.TestCase):
    """Lattice, a rail on a porch roof, brackets, iron balconies, fences of flat buildings."""

    PORCH = {"kind": "open", "wide": 6, "deep": 2, "roof": "flat"}

    def test_lattice_closes_the_foot_of_a_porch(self):
        plain, _ = house(CLEAR | {"porches": [self.PORCH]})
        m, _ = house(CLEAR | {"base_high": 0.9, "porches": [self.PORCH | {"lattice": "#112233"}]})
        self.assertFalse(near(plain, "concrete", "#112233"))
        slats = near(m, "concrete", "#112233")
        self.assertGreater(min(z for *_, z in slats), 10.0)
        self.assertLess(max(z for *_, z in slats), 10.9)

    def test_a_deck_stands_before_its_wall_with_a_way_down(self):
        q = {"at": 0.5, "wide": 4.0, "deep": 2.5, "colors": {"floor": "#112233", "rail": "#332211"}}
        look = CLEAR | {"base_high": 0.9}
        m, _ = house(look | {"decks": [q]})
        floor = [p for p in near(m, "concrete", "#112233") if p[2] > 10.75]
        self.assertAlmostEqual(min(y for _, y, _ in floor), 0.35 - 2.5, 2)
        self.assertAlmostEqual(max(x for x, _, _ in floor) - min(x for x, _, _ in floor), 4.0, 2)
        posts = near(m, "concrete", "#332211")
        self.assertGreater(max(z for *_, z in posts), 11.7)
        gate = [p for p in posts if p[1] < -1.95 and abs(p[0] - 4.0) < 0.55]
        self.assertFalse(gate)
        bare, _ = house(look | {"decks": [q | {"rail": False}]})
        self.assertLess(max(z for *_, z in near(bare, "concrete", "#332211")), 10.9)

    def test_a_rail_has_crosses(self):
        flat = lambda rail: len(near(house(CLEAR | {"porches": [self.PORCH | {  # noqa: E731
            "rail": rail, "colors": {"rail": "#112233"}}]})[0], "concrete", "#112233"))  # fmt: skip
        self.assertTrue(0 < flat("crossed") < flat(True))

    def test_a_rail_stands_on_a_flat_porch_roof_only(self):
        for roof, there in (("flat", True), ("shed", False)):
            q = self.PORCH | {"roof": roof, "height": 3.0, "balcony": "#112233"}
            m, _ = house(CLEAR | {"porches": [q]})
            self.assertEqual(bool(near(m, "concrete", "#112233")), there)

    def test_brackets_stand_under_the_beam(self):
        plain, _ = house(CLEAR | {"trim": "#112233", "porches": [self.PORCH]})
        m, _ = house(CLEAR | {"trim": "#112233", "porches": [self.PORCH | {"brackets": True}]})
        more = set(near(m, "concrete", "#112233")) - set(near(plain, "concrete", "#112233"))
        self.assertTrue(more)
        self.assertGreater(min(z for *_, z in more), 11.8)

    def test_iron_balconies_hang_at_their_floors(self):
        q = {"at": 0.5, "wide": 2.0, "floors": [2], "color": "#112233"}
        m, _ = shop({"levels": [0, 3.5, 6.8], "balconies": [q], "windows": {"front": 2}})
        pts = near(m, "metal", "#112233")
        self.assertAlmostEqual(min(z for *_, z in pts), 13.38, 2)
        self.assertAlmostEqual(min(y for _, y, _ in pts), -0.9, 2)

    @unittest.skipUnless(base.HAS_LIBS, "shapely and matplotlib are needed")
    def test_a_sign_has_two_lines(self):
        word = lambda text: {"shops": [{"sign": {"text": text, "ink": "#112233", "high": 0.9}}]}  # noqa: E731
        tops = [max(z for *_, z in near(shop(word(t))[0], "", "#112233"))
                for t in ("ONE", ["ONE", "TWO"])]  # fmt: skip
        self.assertGreater(tops[1], tops[0])

    def test_a_hedge_in_its_own_colour_is_a_hedge_to_the_viewer(self):
        m, _ = house(CLEAR | {"fences": [{"kind": "hedge", "out": 3.0, "color": "#2c3a24"}]})
        names = {key[0][1] for key in m.parts if "2c3a24" in str(key)}
        self.assertEqual(names, {"SW_foliage_hedge_2c3a24"})  # viewer/cat.js shrubPart

    def test_a_hedge_is_that_of_the_street_kit_with_its_gap(self):
        m, rows = base.mesh.Mesh(), []
        m.props = SimpleNamespace(put=lambda *q, **k: rows.append((q, k)))
        block = base.KIT["fronts"].Block(m, base.RING, 10.0, 20.0, {}, {"wall": ("a", "b", "c")},
                                         (0, -1))  # fmt: skip
        q = {"kind": "hedge", "out": 3.0, "over": 0, "high": 1.08, "gaps": [[0.5, 2.0]]}
        base.KIT["porches"].fence_of_flat(block, q, lambda x, y: 10.0, 2)
        lo, hi = block.extent["front"]
        self.assertEqual({r[0][0] for r in rows}, {"hedge"})
        self.assertAlmostEqual(sum(r[1]["lie"] for r in rows), hi - lo - 2.0)
        self.assertFalse(m.parts, "no box of lawn beside it")

    def test_a_hedge_leaves_the_gate_beside_it_open(self):
        for wide in (2.0, 2.9, 5.0, 7.3):  # shorter than a piece of 1.6 m high, one, and more
            m, rows = base.mesh.Mesh(), []
            m.props = SimpleNamespace(put=lambda *q, **k: rows.append(q))  # noqa: B023
            house = SimpleNamespace(m=m, ground=lambda x, y: 0.0, fine=2)
            spec = {"kind": "hedge", "high": 1.6, "over": 0}
            base.KIT["porches"].fenced(house, spec, (0.0, wide), lambda t: (t, 0.0), (1, 0))
            ends = [t for q in rows for t in (q[1] - q[5], q[1] + q[5])]
            ends += [p[0] for pos, _, _ in m.parts.values() for p in pos]
            self.assertAlmostEqual(min(ends), 0.0, 1, wide)
            self.assertAlmostEqual(max(ends), wide, 1, wide)
            self.assertEqual(bool(rows), wide > 2.96)

    def test_lamps_hang_beside_a_house_door(self):
        for more, there in (({}, False), ({"lamps": True}, True)):
            door = {"windows": {"front": {"1": [[0.5, "door", more]]}}}
            m, _ = house(CLEAR | door)
            self.assertEqual(bool(near(m, "concrete", "#f3e3b4")), there)

    def test_a_flat_building_has_a_fence_with_a_gap(self):
        m = base.mesh.Mesh()
        block = base.KIT["fronts"].Block(m, base.RING, 10.0, 20.0, {}, {"wall": ("a", "b", "c")},
                                         (0, -1))  # fmt: skip
        q = {"kind": "wall", "color": "#010203", "out": 3.0, "over": 0, "gaps": [[0.5, 2.0]]}
        base.KIT["porches"].fence_of_flat(block, q, lambda x, y: 10.0, 2)
        pts = near(m, "stone", "#010203")
        self.assertEqual({round(y, 2) for _, y, _ in pts}, {-3.15, -2.85})
        self.assertFalse([x for x, *_ in pts if 4.05 < x < 5.95])


if __name__ == "__main__":
    unittest.main()
