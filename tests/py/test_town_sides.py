"""What a look can say of a building (tools/town/sides.py, porches.py, fronts.py, byhand.py)."""

import importlib
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HAS_LIBS = all(importlib.util.find_spec(n) for n in ("shapely", "matplotlib"))
NAMES = ("facade", "mesh", "looks", "sides", "porches", "fittings", "houses", "byhand")
if HAS_LIBS:
    NAMES += ("shapes", "letters", "fronts")


def load():
    """The kit's modules, which import one another by name; blender/scripted has names like them."""
    old = {n: sys.modules.pop(n, None) for n in NAMES}
    sys.path.insert(0, str(ROOT / "tools/town"))
    try:
        return {n: importlib.import_module(n) for n in NAMES}
    finally:
        sys.path.pop(0)
        for n, m in old.items():
            sys.modules.pop(n, None)
            if m:
                sys.modules[n] = m


KIT = load()
sides, looks, houses, mesh = (KIT[k] for k in ("sides", "looks", "houses", "mesh"))
PART = [0, 8, 0, 12, "ridge_y", 6.3, 0.8]
RING = [(0, 0), (10, 0), (10, 20), (0, 20), (0, 0)]


def house(known, parts=(PART,), year=1910, street=lambda x, y: y + 30):
    m = mesh.Mesh()
    b = {"id": "s1_2", "low": 10.0, "at": [0, 0], "turn": [1, 0], "parts": [list(p) for p in parts]}
    row = looks.shaped(b, known, year)
    mats = looks.home_mats(row, known)
    houses.House(m, row, mats, lambda x, y: 10.0, street).build()
    return m, mats


def shop(known, detail=2):
    m = mesh.Mesh()
    mats = looks.mats("brick", "#8a4a3a", "#cccccc", "#222222") | looks.sometimes(known)
    block = KIT["fronts"].Block(m, RING, 10.0, 20.0, known, mats, (0, -1))
    block.build(lambda a, b: [(a, b, None)], lambda a, b: 9.7, detail, True)
    return m, mats


def points(m, mat, where=lambda p: True):
    return [p for key, (pos, _, _) in m.parts.items() if key[0] == mat for p in pos if where(p)]


class Rows(unittest.TestCase):
    def test_a_row_is_a_number_a_text_or_a_list(self):
        self.assertEqual([r[0] for r in sides.items(2)], [0.25, 0.75])
        self.assertEqual({r[1] for r in sides.items("3 pair")}, {"pair"})
        self.assertEqual(
            sides.items([[0.7, "door"], [0.2, "arch", {"w": 2}]])[0][1:], ("arch", {"w": 2})
        )
        with self.assertRaises(ValueError):
            sides.items([[0.5, "porthole"]])

    def test_a_wall_by_side_and_floor(self):
        look = {
            "walls": {"front": ["brick", "a"], "2+": ["siding", "b"], "front.3": ["stucco", "c"]}
        }
        got = [(sides.wall_of(look, s, f) or [None] * 2)[1] for s, f in
               (("front", 1), ("front", 2), ("front", 3), ("left", 1), ("left", 3))]  # fmt: skip
        self.assertEqual(got, ["a", "a", "c", None, "b"])

    def test_left_and_right_are_those_of_someone_in_the_street(self):
        south = (0, -1)  # the front looks south: east is on the right of who looks at it
        self.assertEqual(sides.side_of((1, 0), south), "right")
        self.assertEqual(sides.side_of((-1, 0), south), "left")
        self.assertEqual(sides.side_of((0, 1), south), "back")


class Houses(unittest.TestCase):
    def test_every_kind_of_opening_stands_in_the_wall_it_is_said_for(self):
        for kind in set(sides.KINDS) - {"cellar"}:  # that one lies under the floor of a flat front
            with self.subTest(kind):
                row = {"1": [[0.3, kind]], "2": [], "attic": []}
                bare = {"1": [], "2": [], "attic": []}
                look = {"windows": {"front": row, "left": bare, "right": bare, "back": bare},
                        "porches": [{"kind": "none"}], "wall": ["siding", "#ffffff"]}  # fmt: skip
                m, mats = house(look)
                name = "glass" if kind not in ("garage", "wide_garage", "vent", "blind") else {
                    "vent": "trim", "blind": "head"}.get(kind, "garage")  # fmt: skip
                got = points(m, mats[name], lambda p: p[1] < 1 and 10.6 < p[2] < 13.2)
                self.assertTrue(got)
                x = sum(p[0] for p in got) / len(got)
                self.assertLess(abs(x - (0.35 + 0.3 * 7.3)), 0.6)

    def test_a_look_stands_over_what_is_usual_and_the_guess_is_marked(self):
        for known, marked in ((None, True), ({"porches": [{"kind": "open", "wide": 4}]}, False)):
            m, mats = house(known)
            keys = [k for k in m.parts if k[0] == mats["floor"]]
            self.assertEqual({k[4] for k in keys}, {marked})

    def test_the_roof_of_a_guessed_porch_is_marked_whatever_the_tone(self):
        town = ROOT / "tools/town/bloomfield"
        plan = json.loads((town / "plan.json").read_text())["buildings"]
        row = next(b for b in plan if b["id"] == "s-100_-511")
        self.assertTrue(row["tone"])  # the aerial shows the colour of the house's own roof
        for known, marked in (
            ({}, {False, True}),
            ({"porches": [{"kind": "open", "wide": 3, "at": 0.5}]}, {False}),
        ):
            shaped = looks.shaped(row, known, 1910)
            mats, m = looks.home_mats(shaped, known), mesh.Mesh()
            with m.inferred(looks.guessed(shaped, known).__contains__):
                houses.House(m, shaped, mats, lambda x, y: row["low"], lambda x, y: y).build()
            self.assertEqual({k[4] for k in m.parts if k[0] == mats["roof"]}, marked)

    def test_each_kind_of_porch_and_its_place(self):
        for kind in ("open", "enclosed", "two", "stoop"):
            for at, low, high in ((0.0, -1, 4), (1.0, 4, 9)):
                with self.subTest(kind, at=at):
                    m, mats = house({"porches": [{"kind": kind, "wide": 3.0, "at": at}]})
                    got = points(m, mats["floor"])
                    self.assertTrue(got)
                    self.assertTrue(all(low < p[0] < high and p[1] < 0.6 for p in got))
        m, mats = house({"porches": [{"kind": "two", "wide": 6}]})
        self.assertGreater(max(p[2] for p in points(m, mats["trim"], lambda p: p[1] < -1)), 15)

    def test_a_tower_stands_at_its_corner_and_brackets_hang_under_the_eaves(self):
        m, mats = house({"towers": [{"at": 0.0, "wide": 3.0, "high": 8.0, "peak": 3.0}]})
        roof = points(m, mats["roof"], lambda p: p[0] < -0.5 and p[1] < -0.5)
        self.assertTrue(roof)
        plain, more = house(None)[0], house({"eaves": "brackets"})[0]
        count = lambda m: len(points(m, mats["trim"]))  # noqa: E731
        self.assertGreater(count(more), count(plain))

    def test_a_bay_a_dormer_and_a_fence(self):
        names = ("fence", "SW_foliage_hedge")
        m, mats = house({"bays": [{"side": "left", "at": 0.5, "floors": [1, 2]}]})
        self.assertTrue(points(m, mats["glass"], lambda p: p[0] < -0.3))
        for roof in ("gable", "shed"):
            look = {"dormers": [{"side": "right", "at": 0.5, "roof": roof, "windows": 2}]}
            m, mats = house(look)
            self.assertTrue(points(m, mats["glass"], lambda p: p[2] > 16.4 and p[0] > 5))
        for kind in ("picket", "iron", "chain", "hedge", "wall", "board"):
            m, _ = house({"fences": [{"kind": kind, "out": 4, "gate": 0.5}]})
            got = [p for k, v in m.parts.items() if k[0][1].startswith(names) for p in v[0]]
            self.assertTrue(got)
            self.assertTrue(all(-4.5 < p[1] < -3.2 for p in got))

    def test_paired_posts_and_arches(self):
        def count(more):
            m, mats = house({"porches": [{"kind": "open", "wide": 8, "rail": False, **more}]})
            return len(points(m, mats["trim"]))

        self.assertGreater(count({"pairs": True}), count({}))
        m, mats = house({"porches": [{"kind": "open", "wide": 8, "arches": "wall"}]})
        self.assertTrue(points(m, mats["wall"], lambda p: p[1] < -1.5 and 11.5 < p[2] < 13.5))

    def test_two_slender_posts_stand_apart_under_their_arches(self):
        spec = {"kind": "open", "wide": 8, "deep": 2.4, "posts": "round", "rail": False}
        m, mats = house({"porches": [spec | {"pairs": True, "arches": "trim"}]})
        low = points(m, mats["trim"], lambda p: p[1] < -1.5 and 10.8 < p[2] < 11.9)
        self.assertFalse(low)  # nothing between the feet of the posts and where the arches spring
        feet = sorted(
            {p[0] for p in points(m, mats["trim"], lambda p: p[1] < -1.5 and p[2] < 10.6)}
        )
        gaps = [b - a for a, b in zip(feet, feet[1:], strict=False) if b - a > 0.1]
        self.assertLess(min(gaps), 0.2)
        self.assertGreater(max(gaps), 1.2)

    def test_a_rail_reaches_the_posts(self):
        m, mats = house({"porches": [{"kind": "open", "wide": 8, "posts": "turned"}],
                         "windows": {"front": {"1": [[0.2, "door"]]}}})  # fmt: skip
        rail = points(m, mats["trim"], lambda p: p[1] < -1.5 and abs(p[2] - 11.45) < 0.01)
        post = [p[0] for p in points(m, mats["trim"], lambda p: p[1] < -1.5 and p[2] < 10.6)]
        self.assertLess(min(abs(q - min(p[0] for p in rail if p[0] > 2)) for q in post), 0.07)

    def test_steps_of_wood_are_open_below(self):
        def built(kind):
            spec = {"kind": "open", "wide": 4, "flight": 3.0}
            spec["colors"] = {"steps": [kind, "#eeeeee"]}
            m, _ = house({"base_high": 1.1, "porches": [spec]})
            return points(m, looks.material(kind, "#eeeeee"), lambda p: p[1] > -3.2 and p[2] < 10)

        self.assertTrue(built("concrete"))
        self.assertFalse(built("wood"))

    def test_a_closed_porch_has_whole_panes_and_a_low_wall(self):
        red = ["shingles", "#993322"]
        spec = {"kind": "enclosed", "wide": 6, "knee": red, "glazing": "picture",
                "steps": False}  # fmt: skip
        m, mats = house({"porches": [spec], "frame": "#123456"})
        self.assertLess(max(p[2] for p in points(m, looks.material(*red))), 11.3)
        self.assertFalse(points(m, mats["floor"]))
        bars = points(m, mats["frame"], lambda p: p[1] < -1 and 11.9 < p[2] < 12.2)
        self.assertFalse(bars)

    def test_a_tower_can_have_a_window_in_every_free_face(self):
        def panes(more):
            tower = {"at": 0.0, "out": 0, "wide": 3.4, "shape": "octagon", "high": 6.2, **more}
            m, mats = house({"towers": [tower], "windows": dict.fromkeys(sides.ORDER, [])})
            return points(m, mats["glass"], lambda p: p[1] < 6)

        front = lambda ps: [p for p in ps if p[1] < -1.2 and abs(p[0] - 0.35) < 0.6]  # noqa: E731
        self.assertFalse(front(panes({})))
        self.assertTrue(front(panes({"every": True})))
        self.assertFalse([p for p in panes({"every": True}) if p[0] > 0.5 and p[1] > 0.5])

    def test_a_long_flight_of_steps_has_rails(self):
        def built(more):
            m, mats = house({"porches": [{"kind": "open", "wide": 4, "deep": 2, **more}]})
            return m, mats, min(p[1] for p in points(m, mats["floor"]))

        m, mats, short = built({})
        self.assertFalse(points(m, mats["trim"], lambda p: p[1] < -2.2))
        m, mats, far = built({"flight": 3.0})
        self.assertAlmostEqual(far, short - 3.0 + 2 * 0.28, delta=0.01)
        rail = points(m, mats["trim"], lambda p: p[1] < -4)
        self.assertTrue(any(p[2] > 10.9 for p in rail))
        self.assertGreater(max(p[0] for p in rail) - min(p[0] for p in rail), 1.2)

    def test_a_porch_can_have_no_steps_and_steps_of_their_own_kind(self):
        brick = ("brick", "#8b5145")
        for more, there in (({}, True), ({"steps": False}, False)):
            spec = {"kind": "open", "wide": 4, "colors": {"steps": brick}, **more}
            m, _ = house({"porches": [spec]})
            self.assertEqual(bool(points(m, looks.material(*brick))), there)

    def test_a_porch_goes_round_the_corner_it_is_told(self):
        for way, x in (("left", -1.0), ("right", 9.0)):
            with self.subTest(way):
                m, mats = house({"porches": [{"kind": "open", "wrap": way, "along": 6}]})
                side = lambda p, x=x: (p[0] < x if x < 0 else p[0] > x) and p[1] > 2  # noqa: E731
                self.assertTrue(points(m, mats["floor"], side))
                self.assertTrue(points(m, mats["trim"], side))
                other = lambda p, x=x: p[0] > 8.6 if x < 0 else p[0] < -0.6  # noqa: E731
                self.assertFalse(points(m, mats["floor"], other))

    def test_a_porch_that_covers_little_of_a_side_reaches_its_wall(self):
        m, mats = house({"porches": [{"kind": "open", "wide": 3, "at": 0.3}]})
        self.assertAlmostEqual(max(p[1] for p in points(m, mats["floor"])), houses.OVER)

    def test_roofs_and_walls_of_their_own_colour(self):
        red = ("shingle", "roof_7a2f28", "#7a2f28")
        for key, more in (("porches", {"kind": "open"}), ("towers", {"at": 0}),
                          ("bays", {"at": 0.5}), ("pents", {}),
                          ("porches", {"kind": "stoop", "hood": 1, "roof": "round"}),
                          ("dormers", {"side": "right", "at": 0.5, "roof": "eyebrow"}),
                          ):  # fmt: skip
            with self.subTest(key):
                m, mats = house({key: [more | {"colors": {"roof": "#7a2f28"}}]})
                self.assertTrue(points(m, red))
                self.assertTrue(points(m, mats["roof"], lambda p: p[2] > 17))

    def test_houses_in_one_outline_have_their_own_walls_and_roofs(self):
        split = [{"to": 0.5, "wall": ["siding", "#c8a84f"], "roof": "#7a2f28"}, {}]
        m, mats = house({"split": split, "wall": ["siding", "#ffffff"]})
        middle = 4.0
        yellow = looks.material("siding", "#c8a84f")
        self.assertTrue(all(p[0] < middle + 0.01 for p in points(m, yellow)))
        self.assertTrue(all(p[0] > middle - 0.01 for p in points(m, mats["wall"])))
        self.assertTrue(points(m, ("shingle", "roof_7a2f28", "#7a2f28")))

    def test_the_high_wall_of_a_shed_roof_reaches_its_underside(self):
        m, mats = house({}, parts=([0, 8, 0, 12, "shed_n", 4.0, 0.8],))
        wall = max(p[2] for p in points(m, mats["wall"], lambda p: p[1] > 11))
        under = min(p[2] for p in points(m, mats["trim"], lambda p: 11.6 < p[1] < 11.7))
        self.assertLessEqual(under, wall)

    def test_the_front_that_the_look_says(self):
        door = lambda known: points(house(known)[0], house(known)[1]["door"])  # noqa: E731
        self.assertTrue(all(p[1] < 1 for p in door({})))
        self.assertTrue(all(p[0] > 7 for p in door({"front": "e"})))


@unittest.skipUnless(HAS_LIBS, "needs shapely and matplotlib")
class Fronts(unittest.TestCase):
    LOOK = {
        "floors": 3,
        "shops": [
            {"to": 0.5, "doors": [0.5], "stairs": [0.9], "recess": 0.8, "transom": 0.5,
             "sign": {"text": "SHOP", "color": "#aa0000"}, "awning": {"color": "#00aa00"}},
            {"from": 0.55, "shutter": True, "awning": {"kind": "round"}},
        ],
        "windows": {"front": {"2": "3 sash", "3": "2 arch"}, "right": {"+": []}},
        "bands": [{"floor": 2, "color": "#dddddd"}],
        "pilasters": [{"at": [0, 1]}],
        "cornices": [{"kind": k, "z": 2.0 + n} for n, k in
                     enumerate(("plain", "bracket", "dentil", "corbel", "tile", "cap"))],
        "parapets": [{"line": [[0, 0], [0.3, 1], [0.7, 1], [1, 0]]}],
        "bays": [{"at": 0.5, "floors": [3]}],
    }  # fmt: skip

    def test_a_front_said_part_by_part(self):
        m, mats = shop(self.LOOK)
        red, green = looks.paint("#aa0000", "metal"), looks.paint("#00aa00", "plaster")
        self.assertTrue(all(p[0] < 5.01 for p in points(m, red)))
        self.assertTrue(min(p[1] for p in points(m, green)) < -1)
        self.assertGreater(max(p[2] for p in points(m, mats["wall"])), 20.9)
        self.assertFalse(points(m, mats["glass"], lambda p: p[0] > 9.9 and p[1] > 1))

    def test_shops_in_one_outline_and_a_pent_roof(self):
        look = {"floors": 2, "split": [{"to": 0.3, "wall": ["brick", "#aa0000"]}, {}],
                "pents": [{"z": 4, "colors": {"roof": "#7a2f28"}}]}  # fmt: skip
        m, _ = shop(look)
        self.assertTrue(all(p[0] < 3.01 for p in points(m, looks.material("brick", "#aa0000"))))
        roof = points(m, ("shingle", "roof_7a2f28", "#7a2f28"))
        self.assertTrue(roof and all(13.9 < p[2] < 14.5 for p in roof))

    def test_a_strip_of_the_front_only_leaves_the_side_wall(self):
        for more in ({}, {"only": "front"}):
            zones = [{"to": 0.7}, {"wall": ["brick", "#aa0000"], **more}]
            m, _ = shop({"floors": 2, "split": zones})
            p = points(m, looks.material("brick", "#aa0000"))
            self.assertTrue(p and all(q[0] > 6.99 for q in p))
            self.assertEqual(max(q[1] for q in p) > 1, not more)

    def test_a_front_goes_down_to_its_pavement(self):
        look = {"floors": 2, "base_high": 4, "bands": [{"floor": 2, "color": "#dddddd"}],
                "pilasters": [{"at": [0.5], "wall": ["stucco", "#c8c8c8"]}]}  # fmt: skip
        for down in (0.0, 0.25):
            m, _ = shop(look | {"down": down})
            foot = min(p[2] for p in points(m, looks.material("stucco", "#c8c8c8")))
            self.assertAlmostEqual(foot, 10 - down)
            band = min(p[2] for p in points(m, looks.paint("#dddddd")))
            self.assertAlmostEqual(band, 14)  # the floors over it stay

    def test_slates_on_a_cornice_and_the_underside_of_a_bay(self):
        m, _ = shop({"floors": 2, "cornices": [{"kind": "tile", "slate": True, "color": "#50565c"}],
                     "bays": [{"at": 0.5, "floors": [2], "under": "#123456"}]})  # fmt: skip
        self.assertTrue(points(m, ("shingle", "roof_50565c", "#50565c")))
        self.assertTrue(points(m, looks.paint("#123456")))

    def test_an_awning_with_a_stripe_has_two_colours(self):
        awning = {"color": "#00aa00", "stripe": "#eeeeee", "step": 0.5}
        m, _ = shop({"floors": 2, "shops": [{"awning": awning}]})
        green, white = (points(m, looks.paint(c, "plaster")) for c in ("#00aa00", "#eeeeee"))
        self.assertGreater(len({round(p[0], 2) for p in white}), 12)
        self.assertLess(min(p[0] for p in green), min(p[0] for p in white))

    def test_a_pediment_is_a_curve_broken_in_its_middle(self):
        q = {"kind": "pediment", "at": 0.6, "wide": 4, "high": 0.8, "z": 4, "color": "#eeddcc"}
        m, _ = shop({"floors": 2, "cornices": [q]})
        p = points(m, looks.paint("#eeddcc"))
        self.assertAlmostEqual(min(x for x, _, _ in p), 4)
        self.assertAlmostEqual(max(x for x, _, _ in p), 8)
        high = [(x, z) for x, _, z in p if z > 13.4]
        self.assertTrue(high and all(abs(x - 6) > 0.4 and z < 14.01 for x, z in high))
        self.assertTrue(min(x for x, _ in high) < 6 < max(x for x, _ in high))

    def test_the_grooves_of_a_pilaster_lie_within_it(self):
        q = {"at": [0.5], "wide": 0.6, "flutes": 4, "wall": ["stucco", "#c8c8c8"]}
        m, _ = shop({"floors": 2, "pilasters": [q]})
        x = {round(p[0], 3) for p in points(m, looks.paint("#8c8c8c"))}
        self.assertEqual(len(x), 8)
        self.assertTrue(all(4.7 < v < 5.3 for v in x))

    def test_a_window_on_a_corner_of_the_wall_moves_beside_it(self):
        ring = [(0, 0), (5, 0), (5, -2), (10, -2), (10, 20), (0, 20), (0, 0)]
        look = {"floors": 1, "windows": {"front": {"1": [[0.49, "sash"], [0.8, "sash"]]}}}
        m, mats = mesh.Mesh(), looks.mats("brick", "#8a4a3a", "#cccccc", "#222222")
        block = KIT["fronts"].Block(m, ring, 10.0, 14.0, look, mats, (0, -1))
        block.build(lambda a, b: [(a, b, None)], lambda a, b: 10.0, 2, True)
        x = {round(p[0], 1) for p in points(m, mats["glass"], lambda p: p[1] < 1 and p[0] < 9)}
        self.assertEqual(x, {3.9, 4.9, 7.5, 8.5})  # 4.9 lay on the corner at 5

    def test_a_door_keeps_its_place_and_the_window_beside_it_gives_way(self):
        row = [[0.4, "triple"], [0.55, "door"], [0.9, "sash"]]
        sides.missed.clear()
        m, _ = house({"wall": ["siding", "#dddddd"], "windows": {"front": {"1": row}}})
        self.assertIn("triple", [k for k, _ in sides.missed])
        self.assertNotIn("door", [k for k, _ in sides.missed])
        self.assertTrue(m.houses[0].groups)

    @unittest.skipUnless(HAS_LIBS, "shapely and matplotlib are needed")
    def test_a_parapet_line_ends_with_its_wall(self):
        cut = KIT["fronts"].cut
        self.assertEqual(cut([(-2, 0), (2, 1), (6, 1)], 4), [(0.0, 0.5), (2, 1), (4, 1.0)])
        self.assertEqual(cut([(0, 1), (3, 1), (3, 2), (5, 2)], 5), [(0, 1), (3, 1), (3, 2), (5, 2)])
        self.assertEqual(cut([(5, 1), (8, 1)], 4), [])

    def test_a_front_has_no_open_slit(self):
        """Every face of the front looks out: the wall and what lies in it cover the whole of it."""
        look = {"floors": 2, "windows": {"front": {"1": [[0.2, "door"], [0.6, "arch"]], "2": 3}}}
        m, mats = shop(look | {"cornices": []}, 1)
        area = 0.0
        for (mat, *_), (pos, nrm, idx) in m.parts.items():
            for i in range(0, len(idx), 3):
                a, b, c = (pos[k] for k in idx[i : i + 3])
                if nrm[idx[i]][1] < -0.99 and max(a[1], b[1], c[1]) < 1 and mat in (
                        mats["wall"], mats["glass"], mats["base"]):  # fmt: skip
                    area += abs((b[0] - a[0]) * (c[2] - a[2]) - (c[0] - a[0]) * (b[2] - a[2])) / 2
        self.assertAlmostEqual(area, 10 * 10.3, delta=0.6)  # the arch is a circle of flat pieces


class Tables(unittest.TestCase):
    def test_a_square_has_a_file_and_a_building_one_place(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "looks").mkdir()
            (Path(d) / "looks.json").write_text(json.dumps({"1": {"name": "a"}}))
            (Path(d) / "looks/0_0.json").write_text(json.dumps({"2": {"name": "b"}}))
            self.assertEqual(set(looks.table(d)), {"1", "2"})
            (Path(d) / "looks/0_1.json").write_text(json.dumps({"1": {}}))
            looks.table.cache_clear()  # one process reads the files once
            with self.assertRaises(ValueError):
                looks.table(d)

    def test_a_module_in_the_folder_is_found_by_its_name(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "hand").mkdir()
            (Path(d) / "hand/mill.py").write_text('ID = "7"\n\n\ndef build(m, p):\n    pass\n')
            got = KIT["byhand"].modules(d)
            self.assertEqual(list(KIT["byhand"].owned(got)), ["7"])
            (Path(d) / "hand/shed.py").write_text('IDS = {"7", "8"}\n')
            with self.assertRaises(ValueError):
                KIT["byhand"].owned(KIT["byhand"].modules(d))

    def test_the_looks_of_bloomfield_say_only_what_the_kit_knows(self):
        place = ROOT / "tools/town/bloomfield"
        plan = {b["id"]: b for b in json.loads((place / "plan.json").read_text())["buildings"]}
        said = [json.loads(f.read_text()) for f in (place / "looks").glob("*.json")]
        looks.table(place)
        for key, look in (e for table in said for e in table.items()):
            with self.subTest(key):
                self.assertIn(key, plan)
                self.assertTrue(look.get("src") or look.get("unverified"))
                for side, rows in (look.get("windows") or {}).items():
                    self.assertIn(side, sides.ORDER)
                    for row in rows.values() if isinstance(rows, dict) else [rows]:
                        sides.items(row)


class Openings(unittest.TestCase):
    LOOK = {"wall": ["siding", "#d9d2bf"], "door": "#7a2a26", "base_high": 1.0}

    def test_a_head_with_pale_ends_has_a_stone_at_both_sides_of_the_brick(self):
        look = {"wall": ["brick", "#8a4a3c"], "heads": "ends", "sill": "#dddddd",
                "porches": [{"kind": "none"}],
                "windows": {"front": {"1": [[0.5, "sash", {"w": 1.0, "h": 1.5, "sill": 0.8}]],
                                      "2": [], "attic": []}, **dict.fromkeys(
                                          ("left", "right", "back"),
                                          {"1": [], "2": []})}}  # fmt: skip
        m, mats = house(look)
        top = max(p[2] for p in points(m, mats["glass"], lambda p: p[1] < 1))
        over = lambda p: p[1] < 1 and p[2] > top + 0.02  # noqa: E731
        stone = {round(p[0], 2) for p in points(m, mats["sill"], over)}
        glass = [p[0] for p in points(m, mats["glass"], lambda p: p[1] < 1)]
        left, right = min(glass), max(glass)
        self.assertTrue(stone)
        self.assertFalse([x for x in stone if left + 0.1 < x < right - 0.1])
        self.assertLess(min(stone), left - 0.15)
        self.assertGreater(max(stone), right + 0.15)

    def test_a_window_with_a_colour_has_its_frame_and_casing_in_it(self):
        m, mats = self.front([0.3, "sash"], [0.7, "picture", {"color": "#5b2f28"}])
        red = [p for (mat, *_), (pos, *_) in m.parts.items()
               if mat == ("metal", "trim_5b2f28", "#5b2f28") for p in pos]  # fmt: skip
        self.assertTrue(red)
        wide = max(p[0] for p in red) - min(p[0] for p in red)
        self.assertAlmostEqual(wide, sides.size("picture", {})[0] + 0.22, delta=0.03)
        self.assertTrue(points(m, mats["frame"], lambda p: p[1] < 1))  # the other keeps its own

    def test_a_garage_without_a_porch_keeps_its_low_part_at_the_street(self):
        """The ground is cut out under every part of so low a building."""
        parts = [[0.0, 12.0, 0.0, 6.0, "flat", 3.1, 0.0], [2.0, 6.0, -3.0, 0.0, "flat", 2.9, 0.0]]
        look = {"wall": ["block", "#cccccc"], "porches": [{"kind": "none"}]}
        m, mats = house(look, parts)
        self.assertLess(min(p[1] for p in points(m, mats["wall"])), -2.0)

    def test_a_picture_window_has_bars_with_a_grid(self):
        def count(more):
            m, _ = self.front([0.5, "picture", more])
            return sum(len(idx) for *_, idx in m.parts.values())

        self.assertGreater(count({"grid": [4, 3]}), count({}))

    def front(self, *row, **more):
        return house(self.LOOK | more | {"windows": {"front": {"1": list(row), "2": []}}})

    def test_a_door_with_lights_beside_and_over_it_is_one_opening(self):
        self.assertEqual(sides.size("door", {})[:2], (0.98, 2.1))
        wide, high, *_ = sides.size("door", {"sides": True, "over": True})
        self.assertAlmostEqual(wide, 0.98 + 2 * (0.3 + sides.POST))
        self.assertAlmostEqual(high, 2.1 + 0.32 + sides.POST)
        self.assertAlmostEqual(sides.size("door", {"sides": "left"})[0], 0.98 + 0.3 + sides.POST)

    def test_the_leaf_stays_where_it_is_with_a_light_on_one_side(self):
        def leaf(more):
            m, mats = self.front([0.5, "door", more])
            x = [q[0] for q in points(m, mats["door"], lambda q: q[2] > 11)]
            return min(x), max(x)

        for a, b in zip(leaf({}), leaf({"sides": "right"}), strict=True):
            self.assertAlmostEqual(a, b, places=2)

    def test_a_door_takes_its_own_colour(self):
        m, mats = self.front([0.5, "door", {"color": "#26354a"}])
        self.assertTrue(points(m, ("metal", "trim_26354a", "#26354a")))
        self.assertFalse(points(m, mats["door"]))

    def test_an_arched_light_stands_over_the_door(self):
        plain, mats = self.front([0.5, "door"])
        arched, _ = self.front([0.5, "door", {"fan": True}])
        over = lambda q: q[1] < 0.2 and 11 < q[2] < 14 and abs(q[0] - 4) < 1  # noqa: E731
        top = [max(q[2] for q in points(m, mats["glass"], over)) for m in (plain, arched)]
        self.assertGreater(top[1], top[0] + 0.4)

    def test_windows_of_a_shape_of_their_own_stand_on_the_wall_and_in_a_gable(self):
        for kind in sides.SHAPES:
            m, mats = self.front([0.5, "door"], [0.15, kind])
            bare, _ = self.front([0.5, "door"])
            self.assertGreater(
                len(points(m, mats["glass"])), len(points(bare, mats["glass"])), kind
            )

    def test_the_panels_of_a_door_have_the_tone_of_its_own_leaf(self):
        for more, leaf in (({}, "door"), ({"mat": "trim"}, "trim")):
            m, mats = self.front([0.5, "door", more])
            other = "trim" if leaf == "door" else "door"
            self.assertTrue(points(m, sides.shade(mats[leaf])), leaf)
            self.assertFalse(points(m, sides.shade(mats[other])), leaf)

    def test_a_garage_door_has_panels_and_glass_in_the_upper_ones(self):
        def look(more):
            m, mats = self.front([0.5, "garage", more])
            near = lambda q: q[1] < 0.2 and 12.4 < q[2] < 13.2  # noqa: E731
            sunk = sides.shade(mats["garage"], 0.92)
            return len(points(m, sunk)) / 4, len(points(m, mats["glass"], near))

        plain, glazed = look({}), look({"glazed": True})
        self.assertEqual((plain[0], glazed[0], look({"panels": 0})[0]), (16, 12, 0))
        self.assertEqual(glazed[1] - plain[1], 16)

    def test_the_outer_door_of_a_closed_porch_takes_the_words_of_a_door(self):
        def leaf(**more):
            porch = {"kind": "enclosed", "at": 0.5, "wide": 5.0, "deep": 2.0} | more
            m, mats = self.front([0.5, "door"], porches=[porch])
            return len(points(m, mats["frame"]))

        self.assertGreater(leaf(door={"sides": True}), leaf())

    def test_a_barn_door_has_crossed_boards_in_two_leaves(self):
        def look(more):
            m, mats = self.front([0.5, "garage", more])
            return len(points(m, mats["trim"])), len(points(m, mats["glass"]))

        barn, glazed = look({"panels": "x"}), look({"panels": "x", "glazed": True})
        self.assertGreater(barn[0], look({})[0])
        self.assertGreater(barn[0], glazed[0])
        self.assertGreater(glazed[1], barn[1])

    def test_shutters_and_a_box_of_plants_come_where_the_row_says_so(self):
        blue = ("wood", "trim_26354a", "#26354a")
        m, _ = self.front([0.5, "sash", {"shutters": "#26354a"}])
        self.assertTrue(points(m, blue))
        row = [[0.5, "sash", {"shutters": "#26354a"}]]
        gable, _ = house(self.LOOK | {"windows": {"front": {"1": [], "2": [], "attic": row}}})
        self.assertGreater(min(q[2] for q in points(gable, blue)), 16)
        bare, _ = self.front([0.5, "sash", {"shutters": False}])
        self.assertFalse(points(bare, blue))
        leaves = lambda m: points(m, ("grass", "box_leaves", "#46603a"))  # noqa: E731
        self.assertTrue(leaves(self.front([0.5, "sash", {"box": True}])[0]))
        self.assertFalse(leaves(bare) + leaves(self.front([0.5, "door", {"box": True}])[0]))

    def test_a_look_places_the_windows_of_a_dormer(self):
        def glass(row):
            spec = {"side": "left", "at": 0.5, "wide": 5, "high": 1.6, "roof": "shed"}
            m, mats = house(self.LOOK | {"dormers": [spec | {"windows": row}], "windows": {}})
            return [q for q in points(m, mats["glass"]) if q[2] > 16.4 and 1 < q[1] < 11]

        apart = glass([[0.15, "sash"], [0.85, "sash"]])
        self.assertEqual(len(apart), len(glass(2)))
        spread = [max(q[1] for q in g) - min(q[1] for q in g) for g in (apart, glass(2))]
        self.assertGreater(spread[0], spread[1] + 0.8)

    def test_an_attic_window_stays_with_a_sill_under_the_eaves(self):
        def glass(sill):
            row = [[0.5, "sash", {"sill": sill}]]
            m, mats = house(self.LOOK | {"windows": {"front": {"1": [], "2": [], "attic": row}}})
            return sorted(q[2] for q in points(m, mats["glass"], lambda q: q[1] < 0.2))

        self.assertTrue(glass(-0.9))
        self.assertAlmostEqual(glass(0.4)[0] - glass(-0.9)[0], 1.3, delta=0.01)

    def test_no_columns_are_small_panes_set_across_in_that_sash_only(self):
        def bars(panes, low, high):
            row = [[0.5, "sash", {"panes": panes}]]
            m, mats = house(self.LOOK | {"windows": {"front": {"1": [], "2": [], "attic": row}}})
            near = lambda q: q[1] < 0.2 and low < q[2] < high  # noqa: E731
            return len(points(m, mats["frame"], near))

        z = sorted({q[2] for q in self.attic([1, 1, 1, 1])})
        mid = (z[0] + z[-1]) / 2
        plain, upper = [1, 1, 1, 1], [0, 0, 1, 1]
        self.assertGreater(bars(upper, mid, z[-1] + 1), bars(plain, mid, z[-1] + 1))
        self.assertEqual(bars(upper, 0, mid - 0.1), bars(plain, 0, mid - 0.1))

    def attic(self, panes):
        row = [[0.5, "sash", {"panes": panes}]]
        m, mats = house(self.LOOK | {"windows": {"front": {"1": [], "2": [], "attic": row}}})
        return points(m, mats["glass"], lambda q: q[1] < 0.2 and q[2] > 16)

    def test_low_windows_in_a_foundation(self):
        low = lambda q: q[2] < 10.98  # noqa: E731
        none, one = {"0": []}, {"0": [[0.5, "cellar"]]}
        for told, some in (
            ({}, True),
            ({"left": none, "right": none}, False),
            ({"left": one, "right": none}, True),
        ):
            m, mats = house(self.LOOK | {"windows": told})
            self.assertEqual(bool(points(m, mats["glass"], low)), some, told)
        m, mats = house(self.LOOK | {"base_high": 0.3})
        self.assertFalse(points(m, mats["glass"], lambda q: q[2] < 10.3))


class Floors(unittest.TestCase):
    def test_no_row_of_windows_lies_over_the_last_floor(self):
        """A look that names fewer floors than rows of windows loses the upper rows in silence."""
        lost = []
        for f in sorted((ROOT / "tools/town/bloomfield/looks").glob("*.json")):
            for i, look in json.loads(f.read_text()).items():
                for name, q in {"": look, **look.get("bodies", {})}.items():
                    for side, rows in (q.get("windows") or {}).items():
                        rows = rows if isinstance(rows, dict) else {}
                        top = max((int(k) for k, v in rows.items() if k.isdigit() and v), default=0)
                        if q.get("levels") and top > len(q["levels"]):
                            lost.append((f.name, i, name, side))
        self.assertEqual(lost, [])


if __name__ == "__main__":
    unittest.main()
