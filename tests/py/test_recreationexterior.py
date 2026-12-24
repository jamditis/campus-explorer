"""The Student Recreation Center from outside: what the photographs and the 2023 laser scan say,
checked on the finished faces, and that every part is a closed solid."""

import json
import math
import sys
import unittest
from pathlib import Path

SCRIPTED = Path(__file__).resolve().parents[2] / "blender" / "scripted"
sys.path[:0] = [str(Path(__file__).parent), str(SCRIPTED)]

import geom  # noqa: E402
from facade import blocks, curtain, cuteave, unseen  # noqa: E402
from facade.lines import Line, frame  # noqa: E402
from recreationexterior import (  # noqa: E402
    arches,
    hall,
    lobby,
    materials,
    pergola,
    sheds,
    tower,
)
from solids import (  # noqa: E402
    bounds,
    faces_of,
    height,
    islands,
    loose,
    middle,
    openings,
    shared_planes,
    volume,
)

FOLDER = SCRIPTED / "recreationexterior"
MODULES = {
    "tower": tower,
    "westhall": hall,
    "easthall": hall,
    "lobby": lobby,
    "pergola": pergola,
    "sheds": sheds,
}
PLANS = {n: json.loads((FOLDER / f"{n}.json").read_text())["buildings"][0] for n in MODULES}
ALL = {(n, label): made for n, m in MODULES.items() for label, made, _ in m.parts(PLANS[n])}


def wall(name, side):
    return blocks.side(hall.ring(PLANS[name]), hall.SIDES[side])[0]


def across(line, a):
    """The place on a hall's wall in the hall's own numbers."""
    s, u = line.at(a, 0)
    return u if abs(line.w[1]) > 0.5 else s


class Solids(unittest.TestCase):
    def test_every_part_closes_and_looks_out(self):
        for key, made in ALL.items():
            with self.subTest(key):
                self.assertEqual(loose(faces_of(made))[:3], [])
                self.assertGreater(volume(faces_of(made)), 0)

    def test_every_single_solid_looks_out(self):
        for key, made in ALL.items():
            for piece in islands(faces_of(made)):
                with self.subTest((key, bounds(piece))):
                    self.assertGreater(volume(piece, middle(piece)), 0)

    def test_the_building_stays_light(self):
        self.assertLess(sum(len(f) - 2 for made in ALL.values() for f in faces_of(made)), 70000)

    def test_the_materials_are_those_in_use(self):
        used = {key.split()[-1] for made in ALL.values() for key, faces in made if faces}
        self.assertEqual(used, set(materials.MATERIALS))

    def test_the_names_are_short_enough_for_blender(self):
        for name, label in ALL:
            base = f"SW_Recreation_Center_outside_{PLANS[name]['name']}"
            self.assertLessEqual(len(base + label + "_1_4"), 63)  # the build adds the tile

    def test_what_is_inferred_whole_says_so(self):
        inferred = {label for _, label in ALL if label.endswith("_UNVERIFIED")}
        self.assertEqual(
            inferred,
            {
                "_high_shed_UNVERIFIED",
                "_low_shed_UNVERIFIED",
                "_roof_pads_UNVERIFIED",
                "_windows_UNVERIFIED",
            },
        )

    def test_each_unseen_zone_becomes_an_object_that_says_so(self):
        for name, module in MODULES.items():
            parts, zones = module.parts(PLANS[name]), PLANS[name].get("unseen", [])
            apart = unseen.apart(parts, zones)
            with self.subTest(name):
                labels = {label for label, _, _ in apart}
                self.assertLessEqual({f"_{z['name']}_UNVERIFIED" for z in zones}, labels)
                self.assertEqual(len(labels), len(apart))
                for label in labels:
                    self.assertLessEqual(
                        len(f"SW_Recreation_Center_outside_{PLANS[name]['name']}{label}_1_4"), 63
                    )
                before, after = (
                    sorted(str(f) for _, pieces, rods in p for f in [*faces_of(pieces), *rods])
                    for p in (parts, apart)
                )
                self.assertEqual(before, after)

    def test_no_two_faces_in_view_share_a_plane(self):
        """Neighbouring pieces of one material in one part may, as a frame's bars do."""
        everything, kinds = [], {}
        for (name, label), made in ALL.items():
            put, (x, y) = frame(PLANS[name]), PLANS["tower"]["frame"]["origin"]
            for key, faces in made:
                placed = [
                    [(a - x, b - y, z - 138) for a, b, z in (put(*p) for p in ring)]
                    for ring in faces
                ]
                everything += placed
                if not key.startswith("round") and label not in ("_letters", "_lanterns"):
                    kinds.setdefault(key, []).extend(placed)
        alone = sum(len(shared_planes(faces, everything)) for faces in kinds.values())
        whole = [f for faces in kinds.values() for f in faces]
        self.assertLessEqual(len(shared_planes(whole, everything)), alone)


class Tower(unittest.TestCase):
    PLAN = PLANS["tower"]
    LINE = tower.front(PLANS["tower"])

    def test_the_arch(self):
        """Measured in the photograph from the plaza, to about 1 cm."""
        trim = [r for r in faces_of(ALL["tower", "_walls"], "trim")]
        hoop = [p for r in trim for p in r if p[1] > -3.2 and p[2] > 146]
        self.assertAlmostEqual(max(z for *_, z in hoop if z < 147.4), 147.209, delta=0.02)
        panes = openings(ALL["tower", "_walls"], self.LINE, 0.2)
        self.assertAlmostEqual(max(p[3] for p in panes), 146.72, delta=0.05)
        self.assertAlmostEqual(min(p[0] for p in panes), -2.025, delta=0.02)
        self.assertAlmostEqual(max(p[1] for p in panes), 2.025, delta=0.02)

    def test_two_pairs_of_doors_in_the_middle(self):
        leaves = [bounds(p) for p in islands(faces_of(ALL["tower", "_doors"], "leaf"))]
        self.assertAlmostEqual(min(b[2][0] for b in leaves), 138.955, delta=0.01)
        self.assertAlmostEqual(max(b[2][1] for b in leaves), 141.33, delta=0.01)
        glass = [bounds(p) for p in islands(faces_of(ALL["tower", "_doors"], "glass"))]
        self.assertEqual(len(glass), 4)
        self.assertAlmostEqual(sum(sum(b[0]) for b in glass), 0, delta=0.01)

    def test_the_doors_stand_where_the_rooms_have_their_opening(self):
        plan = json.loads((SCRIPTED / "recreationcenter" / "interior.json").read_text())
        self.assertTrue(plan)
        x, y, _ = frame(self.PLAN)(0, -3.07, 0)
        self.assertLess(math.dist((x, y), (191.08, 591.09)), 0.1)

    def test_the_letters(self):
        b = bounds(faces_of(ALL["tower", "_letters"]))
        self.assertAlmostEqual(b[0][0], -2.55, delta=0.02)
        self.assertAlmostEqual(b[0][1], 2.52, delta=0.02)
        self.assertAlmostEqual(b[2][0], 147.55, delta=0.02)
        self.assertEqual(self.PLAN["letters"]["text"], "STUDENT RECREATION CENTER")
        self.assertGreaterEqual(len(islands(faces_of(ALL["tower", "_letters"]))), 23)

    def test_the_roof_of_the_scan(self):
        tiles = faces_of(ALL["tower", "_roof"], "tile")
        for s, u in ((2, 0.5), (-1, 3), (0.5, -3.5)):
            z = 151.893 - 0.4167 * max(abs(s), abs(u))
            self.assertAlmostEqual(height(tiles, s, u), z, delta=0.13)

    def test_the_spire_ends_in_its_ball(self):
        b = bounds(faces_of(ALL["tower", "_spire"]))
        self.assertAlmostEqual(b[2][1], 154.947, delta=0.01)

    def test_four_lights_to_each_side_of_the_clerestory(self):
        half = self.PLAN["clerestory"]["half"]
        for turn, start in ((0, (0, -half)), (90, (half, 0)), (180, (0, half)), (270, (-half, 0))):
            found = openings(ALL["tower", "_clerestory"], Line(start, turn), 0.2)
            self.assertEqual(len(found), 4)


class Halls(unittest.TestCase):
    ROOF = {"westhall": (155.386, 9.016, 0.4176), "easthall": (155.779, 6.687, 0.4161)}

    def test_the_roofs_of_the_scan(self):
        for name, (crest, ridge, fall) in self.ROOF.items():
            tiles = faces_of(ALL[name, "_roof"], "tile")
            for s, u in (
                (6, 3),
                (-13, -2),
                (3, -20),
                (-2, 21),
                (3, 26.5 if name[0] == "w" else 24.5),
            ):
                with self.subTest((name, s, u)):
                    z = crest - fall * max(abs(s), abs(u) - ridge)
                    self.assertAlmostEqual(height(tiles, s, u), z, delta=0.06)

    def test_the_windows_and_arches_of_the_photographs(self):
        rows = [14.663 - 4.872 * n for n in range(8)]
        for name, side, places in (
            ("westhall", "west", rows),
            ("westhall", "south", [-9.175, -4.303]),
            ("easthall", "west", [17.12, 12.207, 7.294]),
            ("easthall", "north", [-10.505]),
        ):
            line = wall(name, side)
            found = openings(ALL[name, "_walls"], line, 1.8)
            for low, z0, z1 in ((False, 144.238, 146.873), (True, 139.15, 142.64)):
                group = [p for p in found if (p[2] < 143) == low]
                for at in places:
                    here = [p for p in group if abs(across(line, (p[0] + p[1]) / 2) - at) < 1.5]
                    with self.subTest((name, side, at, low)):
                        self.assertAlmostEqual(min(p[2] for p in here), z0, delta=0.12)
                        self.assertAlmostEqual(max(p[3] for p in here), z1, delta=0.12)
                        middle_ = (min(p[0] for p in here) + max(p[1] for p in here)) / 2
                        self.assertAlmostEqual(across(line, middle_), at, delta=0.01)

    def test_the_windows_to_the_west_lie_deep(self):
        """In the photograph from the north-west the posts of both rows stand in the middle of
        their openings when they are laid 1.38 m behind the wall. The other sides' are flush."""
        for name, side, back in (("westhall", "west", 1.41), ("easthall", "west", 0.15)):
            deep = [p[4] for p in openings(ALL[name, "_walls"], wall(name, side), 2)]
            self.assertAlmostEqual(min(deep), back, delta=0.02)
            self.assertAlmostEqual(max(deep), back, delta=0.02)

    def test_a_bracket_stands_over_every_window(self):
        for name, side, places in (
            ("westhall", "west", [14.663 - 4.872 * n for n in range(8)]),
            ("westhall", "south", [-9.175, -4.303]),
            ("easthall", "west", [17.12, 12.207, 7.294]),
            ("easthall", "north", [-10.505]),
        ):
            line = wall(name, side)
            solids = [bounds(p) for p in islands(faces_of(ALL[name, "_brackets"]))]
            k, out = (0 if side in ("south", "north") else 1), []
            for b in solids:
                middle_ = [sum(v) / 2 for v in b[:2]]
                if abs(line.reach(middle_)[1]) < 0.7:
                    out.append(middle_[k])
            for at in places:
                with self.subTest((name, side, at)):
                    self.assertLess(min(abs(v - at) for v in out), 0.18)

    def test_the_louvre_fills_the_wall_beside_the_bay(self):
        found = openings(ALL["westhall", "_walls"], wall("westhall", "north"), 0.4, ("louvre",))
        line = wall("westhall", "north")
        ends = [across(line, v) for p in found for v in p[:2] if p[2] > 135]
        self.assertAlmostEqual(min(ends), -13.99, delta=0.02)
        self.assertAlmostEqual(max(ends), -2.31, delta=0.02)

    def test_no_downpipe_before_a_window(self):
        for name in self.ROOF:
            pipes = [bounds(p) for p in islands(faces_of(ALL[name, "_downpipes"]))]
            for side in ("west", "south"):
                line = wall(name, side)
                for p in openings(ALL[name, "_walls"], line, 2):
                    a, b = sorted(across(line, v) for v in p[:2])
                    for q in pipes:
                        k = 0 if side == "south" else 1
                        beside = abs(line.reach([sum(v) / 2 for v in q[:2]])[1]) < 0.4
                        self.assertFalse(beside and a - 0.05 < sum(q[k]) / 2 < b + 0.05, (name, q))

    def test_the_walls_reach_the_eaves(self):
        for name in self.ROOF:
            top = bounds(faces_of(ALL[name, "_walls"], "wall"))[2][1]
            p = PLANS[name]
            r, e = p["roof"], p["roof"]["eave"]
            edge = r["crest"] - e["fall"] * r["half"]
            under = edge + cuteave.soffit(e, p["half"][0] - r["half"])
            self.assertGreater(top, under)
            self.assertLess(top, edge + e["fall"] * (r["half"] - p["half"][0]))

    def test_the_bays(self):
        """Glass from the court to the eave in the west one, two tall groups in the east one."""
        for name, u, low, count in (("westhall", 27.3, 133.5, 3), ("easthall", 24.7, 139.11, 2)):
            b = bounds(faces_of(ALL[name, "_north_bay"], "wall"))
            self.assertAlmostEqual(b[1][1], u, delta=0.01)
            glass = faces_of(ALL[name, "_north_bay"], "glass")
            self.assertAlmostEqual(bounds(glass)[2][0], low, delta=0.02)
            self.assertEqual(len(PLANS[name]["bay"]["columns"]), count)

    def test_the_walls_go_into_the_ground(self):
        """The lowest ground beside them is 131.2 at the west hall, 130.8 in the court."""
        for name, ground in (("westhall", 131.2), ("easthall", 130.8)):
            self.assertLess(bounds(faces_of(ALL[name, "_walls"], "base"))[2][0], ground - 0.35)


class Glass(unittest.TestCase):
    PLAN = PLANS["lobby"]

    def panes(self, name):
        line, _ = blocks.side(lobby.outline(self.PLAN), self.PLAN["glass"][name]["side"])
        return line, openings(ALL["lobby", "_glass"], line, 0.1, ("glass", "pale"))

    def test_the_mullions_beside_the_tower(self):
        """Read in the photograph from the plaza."""
        ring = lobby.outline(self.PLAN)
        g = self.PLAN["glass"]["west"]
        at = [a + ring[7][0] for a in g["at"]]
        for want, got in zip((-9.358, -7.0, -4.738, 4.85, 7.117, 9.476, 11.134), at, strict=True):
            self.assertAlmostEqual(want, got, delta=0.01)

    def test_four_panes_to_every_pair_of_piers(self):
        at = self.PLAN["glass"]["south"]["at"]
        self.assertAlmostEqual((at[-1] - at[0]) / (len(at) - 1) * 4, 7.745, delta=0.01)

    def test_the_glass_meets_the_halls(self):
        """The ends of the ring lie inside the halls' walls, so no gap opens beside them."""
        put, ring = frame(self.PLAN), lobby.outline(self.PLAN)
        for name, corners in (("easthall", (2, 3, 4)), ("westhall", (5, 6, 7))):
            p = PLANS[name]
            (x0, y0), (dx, dy) = p["frame"]["origin"], p["frame"]["toward"]
            for k in corners:
                x, y, _ = put(*ring[k], 0)
                s = (x - x0) * dx + (y - y0) * dy
                u = -(x - x0) * dy + (y - y0) * dx
                with self.subTest((name, k)):
                    self.assertLess(abs(s), p["half"][0] - 0.1)
                    self.assertLess(abs(u), p["half"][1] - 0.1)

    def test_the_roof_is_flat_at_the_height_of_the_scan(self):
        self.assertAlmostEqual(
            height(faces_of(ALL["lobby", "_glass"], "white"), 5, 20), 147.75, delta=0.01
        )


class Pergola(unittest.TestCase):
    def test_the_piers_of_the_scan(self):
        found = [bounds(p) for p in islands(faces_of(ALL["pergola", "_piers"], "wall"))]
        at = sorted(sum(b[1]) / 2 for b in found)
        want = [
            -6.184,
            *sorted([-0.63 + 7.745 * i for i in range(6)] + [1.25 + 7.745 * i for i in range(5)]),
        ]
        self.assertEqual(len(at), 12)
        for a, b in zip(at, want, strict=True):
            self.assertAlmostEqual(a, b, delta=0.02)

    def test_the_piers_keep_off_the_glass(self):
        (s0, _), _, _ = bounds(faces_of(ALL["pergola", "_piers"]))
        self.assertGreater(s0, 13.276 + 0.5)

    def test_every_layer_rests_on_the_one_below(self):
        p = PLANS["pergola"]
        self.assertLess(p["post"]["z"][0], p["piers"]["cap"][2])
        self.assertLess(p["beam"]["z"][0], p["post"]["z"][1])
        self.assertLess(p["rafters"]["z"][0], p["beam"]["z"][1])
        self.assertLess(p["boards"]["z"][0], p["rafters"]["z"][1])


class Sheds(unittest.TestCase):
    def test_the_slopes_of_the_scan(self):
        for r in PLANS["sheds"]["roofs"]:
            u = sum(r["u"]) / 2
            tiles = faces_of(ALL["sheds", r["name"]], "tile")
            for s in (17, 20, 22):
                z = r["at_0"] - r["fall"] * s
                self.assertAlmostEqual(height(tiles, s, u), z, delta=0.02)


class Shapes(unittest.TestCase):
    def test_an_eave_closes(self):
        e = {"fall": 0.4, "foot": [-0.2, -0.5], "top": [-0.05, -0.1], "inner": 1.0}
        square = [(0, 0), (5, 0), (5, 4), (0, 4)]
        for made in (cuteave.round_all(square, 3, e), cuteave.along(square[:3], 3, e)):
            faces = [f for group in made.values() for f in group]
            self.assertEqual(loose(faces), [])
            self.assertGreater(volume(faces), 0)
        self.assertAlmostEqual(cuteave.soffit(e, -1.0), -0.5 + 0.8 * 0.4)

    def test_a_curtain_wall_has_a_pane_between_all_bars(self):
        ups = curtain.ups(6.0, [2.0, 4.0, 5.99], 0.1, 0.2)
        self.assertEqual(len(ups), 4)
        grid = (ups, [(0.1, 0.2), (1.5, 0.1), (2.9, 0.2)], ["glass", "pale"])
        made = curtain.skin(Line((0, 0), 0), 6.0, (0.0, 3.0), grid, 0.05)
        found = openings(list(made.items()), Line((0, 0), 0), 0.1, ("glass", "pale"))
        self.assertEqual(len(found), 6)

    def test_an_arch_window_fills_its_outline(self):
        w = {**PLANS["westhall"]["arches"]}
        pieces, outline = arches.window(4.0, w, 0.12)
        whole = sum(abs(geom.area(p.ring)) for p in pieces)
        self.assertAlmostEqual(whole, abs(geom.area(outline)), delta=0.02)
        self.assertEqual(len([p for p in pieces if p.what == "glass"]), 12)


if __name__ == "__main__":
    unittest.main()
