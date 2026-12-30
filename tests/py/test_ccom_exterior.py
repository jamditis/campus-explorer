"""The outside of the College of Communication and Media: blender/scripted/ccom (front.json,
roofs.json and their modules)."""

import json
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] / "blender"
sys.path.insert(0, str(ROOT / "scripted"))
sys.path.insert(0, str(ROOT))

import ccom_adopt_fixes as fixes  # noqa: E402
import geom  # noqa: E402
import massing  # noqa: E402
import solids  # noqa: E402
from ccom import (  # noqa: E402
    east,
    entrance,
    glazing,
    letters,
    link,
    roofs,
    roofworks,
    south,
    tower,
    west,
)
from facade import eaves  # noqa: E402
from facade.lines import frame  # noqa: E402

AREA = ROOT / "scripted" / "ccom"
MODULES = {
    "west": west, "tower": tower, "entrance": entrance, "roof": roofs, "roofworks": roofworks,
    "link": link, "south": south, "east": east,
}  # fmt: skip
PLANS = {
    b["name"]: b
    for name in ("front.json", "east.json", "roofs.json")
    for b in json.loads((AREA / name).read_text())["buildings"]
}
FLOORS = json.loads((AREA / "interior.json").read_text())["interiors"]
PARTS = {name: MODULES[name].parts(plan) for name, plan in PLANS.items()}
UNVERIFIED = {
    "_blinds_UNVERIFIED", "_beside_life_hall_UNVERIFIED", "_belfry_inside_UNVERIFIED",
    "_roof_machines_UNVERIFIED", "_link_inside_UNVERIFIED", "_tower_blinds_UNVERIFIED",
    "_gable_downspout_UNVERIFIED", "_south_window_middle_UNVERIFIED", "_south_blinds_UNVERIFIED",
    "_east_wall_south_blinds_UNVERIFIED", "_east_wall_middle_blinds_UNVERIFIED",
    "_east_bay_blinds_UNVERIFIED",
}  # fmt: skip


def faces(name, label, *keys):
    """The faces of one part, those of the keys given or all."""
    pieces = {lab: p for lab, p, _ in PARTS[name]}[label]
    return [r for key, made in pieces for r in made if not keys or key.split()[-1] in keys]


def crosses(ring):
    """Whether an edge of a flat outline runs through another."""

    def side(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])

    edges = list(zip(ring, [*ring[1:], ring[0]], strict=True))
    return any(
        side(a, b, c) * side(a, b, d) < -1e-12 and side(c, d, a) * side(c, d, b) < -1e-12
        for i, (a, b) in enumerate(edges)
        for c, d in edges[i + 2 :]
    )


def _covers(ring, u, z):
    """Whether a face across the front, seen along it, covers a point."""
    return geom.inside([(p[1], p[2]) for p in ring], u, z)


class Whole(unittest.TestCase):
    def test_every_part_is_a_closed_body_that_looks_out(self):
        for name, parts in PARTS.items():
            for label, pieces, _rods in parts:
                made = [r for key, rings in pieces for r in rings if key.split()[-1] != "glass"]
                self.assertEqual(solids.loose(made), [], (name, label))
                for body in solids.islands(made):  # one turned inside out does not hide in a sum
                    self.assertGreater(solids.volume(body), 0, (name, label, body[0]))

    def test_no_face_folds_over_itself(self):
        for name, parts in PARTS.items():
            for label, pieces, _rods in parts:
                for _key, rings in pieces:
                    for r in rings:
                        normal = [abs(v) for v in _normal(r)]
                        drop = normal.index(max(normal))
                        flat = [tuple(v for k, v in enumerate(p) if k != drop) for p in r]
                        self.assertFalse(crosses(flat), (name, label, r[:3]))

    def test_no_two_faces_in_view_lie_in_one_plane_over_each_other(self):
        flat, every = [], []
        for parts in PARTS.values():
            for label, pieces, _rods in parts:
                made = [r for _key, rings in pieces for r in rings]
                every += made
                if label not in ("_roof_tiles", "_snow_guards", "_letters", "_tower_roof"):
                    # The small repeated bodies are looked at in the pictures. The joints of the
                    # base are lines 1 cm wide, 3 mm before the stone: too fine to see from where
                    # the two could flicker.
                    flat += [r for key, rings in pieces if key != "seam" for r in rings]
        self.assertEqual(solids.shared_planes(flat, every), [])

    def test_what_is_inferred_as_a_whole_says_so_in_its_label(self):
        labels = [label for parts in PARTS.values() for label, _pieces, _rods in parts]
        self.assertEqual({v for v in labels if v.endswith("_UNVERIFIED")}, UNVERIFIED)
        self.assertEqual(len(labels), len(set(labels)))
        for v in labels:
            self.assertLessEqual(len("SW_CCOM" + v), 63)
        for plan in PLANS.values():
            self.assertTrue(plan["evidence"] and plan["unverified"])
            self.assertEqual(plan["style"], "ccom_exterior")

    def test_the_outside_stays_under_its_triangle_budget(self):
        n = sum(
            len(r) - 2
            for parts in PARTS.values()
            for _label, pieces, _rods in parts
            for _key, rings in pieces
            for r in rings
        )
        self.assertLess(n, 62000)


def _normal(ring):
    nx = ny = nz = 0.0
    for (x0, y0, z0), (x1, y1, z1) in zip(ring, [*ring[1:], ring[0]], strict=True):
        nx += (y0 - y1) * (z0 + z1)
        ny += (z0 - z1) * (x0 + x1)
        nz += (x0 - x1) * (y0 + y1)
    return nx, ny, nz


class Windows(unittest.TestCase):
    ROUND = {"at": 0.0, "half": 1.46, "spring": 143.9, "foot": 138.1}
    FRAME = {"edge": 0.065, "bar": 0.075, "foot": 138.1}

    def test_a_wing_window_has_four_lights_in_five_rows(self):
        panes = glazing.lights(
            self.ROUND, self.FRAME, [-0.93, 0, 0.93], [139.3, 140.8, 142.3, 143.86]
        )
        self.assertEqual(len(panes), 20)
        for ring in panes:
            self.assertFalse(crosses(ring))
            self.assertGreater(geom.area(ring), 0)
            for a, z in ring:
                up = max(z - 143.9, 0.0)
                self.assertLess(math.hypot(a, up), 1.46 - 0.065 + 1e-6)

    def test_a_pane_under_the_round_reaches_the_frame_and_no_further(self):
        ring = glazing._under_round(self.ROUND, 1.395, (0.03, 0.9), (143.9, 150.0))
        self.assertAlmostEqual(max(z for _, z in ring), 143.9 + math.sqrt(1.395**2 - 0.03**2), 2)
        ring = glazing._under_round(self.ROUND, 1.395, (-0.9, 0.9), (143.9, 144.4))
        self.assertAlmostEqual(max(z for _, z in ring), 144.4)
        self.assertIsNone(glazing._under_round(self.ROUND, 1.395, (1.3, 1.39), (145.0, 145.2)))

    def test_seven_windows_stand_where_they_were_measured(self):
        plan = PLANS["west"]
        glass = faces("west", "_west_windows", "glass")
        self.assertEqual(len(glass), 7)
        for at, ring in zip(sorted(plan["windows"]["at"]), sorted(glass), strict=True):
            (s0, s1), (u0, u1), _ = solids.bounds([ring])
            self.assertAlmostEqual((s0 + s1) / 2, at, 3)
            self.assertAlmostEqual(u0, plan["wall"]["u"] + plan["windows"]["frame"]["pane"], 6)
            self.assertAlmostEqual(u1, u0, 6)

    def test_fins_stand_out_from_the_frame_but_not_from_the_wall(self):
        plan = PLANS["west"]
        front = min(p[1] for r in faces("west", "_west_windows", "frame") for p in r)
        n = plan["windows"]
        self.assertAlmostEqual(front, plan["wall"]["u"] + n["frame"]["front"] - n["fin"]["out"], 6)
        self.assertGreater(front, plan["wall"]["u"])

    def test_one_can_look_through_the_wall_at_each_window(self):
        wall, plan = faces("west", "_west_wall"), PLANS["west"]
        for at in plan["windows"]["at"]:
            deep = [r for r in wall if abs(_normal(r)[1]) > 1e-9 and max(p[1] for p in r) > 3]
            hits = [r for r in deep if _holds(r, at + 0.3, 141.0)]
            self.assertEqual(hits, [], at)


def _holds(ring, s, z):
    return geom.inside([(p[0], p[2]) for p in ring], s, z) or geom.inside(
        [(p[0], p[2]) for p in reversed(ring)], s, z
    )


class Tower(unittest.TestCase):
    def test_two_open_arches_on_each_side(self):
        for k in range(4):
            self.assertEqual(len(tower.openings(PLANS["tower"], k)), 2)
        wall = faces("tower", "_tower", "wall")
        s0 = PLANS["tower"]["walls"]["s"][0]
        b = PLANS["tower"]["belfry"]
        length = PLANS["tower"]["walls"]["s"][1] - s0
        for x in (-b["off"], b["off"]):
            at = s0 + length / 2 + x
            self.assertFalse(
                any(abs(_normal(r)[1]) > 1e-9 and _holds(r, at, b["spring"] - 0.5) for r in wall)
            )

    def test_the_tall_window_has_two_lights_in_nine_rows(self):
        n = PLANS["tower"]["window"]
        o = {"at": 0.0, "half": n["half"], "spring": n["spring"], "foot": n["frame"]["foot"]}
        self.assertEqual(len(glazing.lights(o, n["frame"], n["mullions"], n["transoms"])), 18)

    def test_the_roof_ends_at_the_measured_heights(self):
        _, _, (low, top) = solids.bounds(faces("tower", "_tower_roof"))
        self.assertAlmostEqual(top, 157.76, 2)
        self.assertAlmostEqual(low, 155.49, 1)

    def test_the_name_is_as_wide_as_measured(self):
        n = PLANS["tower"]["letters"]
        for text, z0, z1, wide in n["lines"]:
            from facade.lines import Line

            made = letters.line_of(Line((0.0, 0.0), 0), 0.0, (z0, z1), wide, text, n["off"])
            (a0, a1), _, (b0, b1) = solids.bounds(made)
            self.assertAlmostEqual(a1 - a0, wide, 2)
            self.assertAlmostEqual((a0 + a1) / 2, 0.0, 2)
            self.assertAlmostEqual(b1 - b0, z1 - z0, 3)
        for c in "COLLEGEOFCOMMUNICATIONANDMEDIA":
            for ring in letters.GLYPHS[c]:
                self.assertFalse(crosses(ring), c)
                self.assertGreater(geom.area(ring), 0, c)


class Entrance(unittest.TestCase):
    P = PLANS["entrance"]

    def leaves(self):
        """Each leaf's ends along the front."""
        at = frame(self.P)
        o, e = at(0.0, 0.0, 0.0), at(1.0, 0.0, 0.0)
        way = [e[k] - o[k] for k in (0, 1)]
        for leaf in self.P["doors"]["leaves"]:
            yield (
                leaf,
                *(sum((leaf[k][i] - o[i]) * way[i] for i in (0, 1)) for k in ("at", "to")),
            )

    def test_the_leaves_fill_the_doorways_and_open_in_pairs(self):
        ring = self.P["ring"]
        dr, g, mid = self.P["doors"], self.P["glazing"], self.P["arch"]["at"]
        self.assertEqual(dr["building"], "ccom_main")
        pairs = {}
        for leaf, a, b in self.leaves():
            self.assertTrue(leaf["name"].startswith("DOOR_ccom_main_"))
            self.assertTrue(massing.edge_openings(ring, [dict(leaf, z0=0, z1=1)]))
            low, high = mid + g["mullions"][0], mid + g["mullions"][-1]
            self.assertTrue(low < min(a, b) and max(a, b) < high)
            self.assertAlmostEqual(abs(b - a), 0.927, 2)
            pairs.setdefault(leaf["pair"], []).append(leaf)
        self.assertEqual(sorted(len(v) for v in pairs.values()), [2, 2])

    def test_nothing_of_the_frame_stands_in_a_doorway(self):
        made = faces("entrance", "_entrance_glazing")
        floor = self.P["floor"]["z"][1]
        for _leaf, a, b in self.leaves():
            s = (a + b) / 2
            for r in made:
                if abs(_normal(r)[1]) > 1e-9:
                    self.assertFalse(_holds(r, s, floor + 1.0))

    def test_one_walks_in_without_a_step(self):
        f = self.P["floor"]
        slab = next(
            s
            for s in json.loads((AREA / "interior.json").read_text())["interiors"][0]["slabs"]
            if s["name"] == "SW_CCOM_F1_slab_north_UNVERIFIED"
        )
        self.assertLess(abs(slab["z1"] - f["z"][1]), 0.02)
        u = [_place(self.P, p)[1] for p in slab["ring"] if -5 < _place(self.P, p)[0] < 3.4]
        self.assertAlmostEqual(min(u), f["u"][1], 2)  # the brick and the terrazzo meet
        top = max(p[2] for r in faces("entrance", "_entrance_floor") for p in r)
        self.assertLess(top - f["z"][1], 0.015)

    def test_the_surround_has_five_faces_that_step_back(self):
        a, u, cap = self.P["arch"], self.P["wall"]["u"], self.P["plinth"]["top"] + 0.01
        made = faces("entrance", "_entrance_gable", "stone")
        depths = {round(r[0][1] - u, 3) for r in made if abs(_normal(r)[1]) > 1e-9 and
                  len({round(p[1], 4) for p in r}) == 1 and
                  max(p[2] for p in r) > cap}  # fmt: skip
        self.assertEqual(depths, {-a["out"], *(d for _, d in a["orders"])})


def _place(plan, p):
    """A place of the model in the building's own frame."""
    at = frame(plan)
    o, e = at(0.0, 0.0, 0.0), at(1.0, 0.0, 0.0)
    w = [e[k] - o[k] for k in (0, 1)]
    x, y = p[0] - o[0], p[1] - o[1]
    return x * w[0] + y * w[1], -x * w[1] + y * w[0]


class South(unittest.TestCase):
    PLAN = PLANS["south"]

    def test_the_dock_doors_stand_over_the_dock(self):
        """The dock is the ground's (quads/cole_east.json): both sills lie at its height."""
        ground = json.loads((AREA.parent / "quads" / "cole_east.json").read_text())
        dock = next(v for v in ground["surfaces"] if v["name"] == "ce dock")
        at = frame(self.PLAN)
        for _x, _y, z in ground["fields"][dock["field"]]:
            self.assertAlmostEqual(self.PLAN["dock"]["sill"], z, 3)
        for a0, a1, z0, z1 in south.doors(self.PLAN):
            self.assertGreater(z1 - z0, 2.1)
            for a in (a0 + 0.1, a1 - 0.1):
                x, y, _ = at(self.PLAN["wall"]["s"] + 0.6, a, z0)
                self.assertTrue(geom.inside(dock["ring"], x, y), a)

    def test_the_window_over_the_dock_door_is_the_short_one(self):
        """Five windows one bay apart; the roller door stands under the second."""
        made, (roller, _person) = south.windows(self.PLAN), south.doors(self.PLAN)
        steps = [b["at"] - a["at"] for a, b in zip(made, made[1:], strict=False)]
        self.assertEqual(len(made), 5)
        self.assertLess(max(steps) - min(steps), 0.01)
        for i, o in enumerate(made):
            over = o["at"] - o["half"] < roller[1] and roller[0] < o["at"] + o["half"]
            self.assertEqual(over, i == 1)
            self.assertEqual(o["foot"] > roller[3], i == 1)

    def test_the_dark_row_hides_the_edge_of_floor_2(self):
        slab = next(v for v in FLOORS[1]["slabs"] if v["name"] == "SW_CCOM_F2_slab_UNVERIFIED")
        low, high = self.PLAN["windows"]["middle"]["dark"]
        self.assertTrue(low < slab["z0"] and slab["z1"] < high)

    def test_a_partition_meets_the_south_wall_at_a_mullion_or_between_windows(self):
        n, s = self.PLAN["windows"], self.PLAN["wall"]["s"]
        for floor in FLOORS:
            ends = [_place(self.PLAN, w["path"][-1]) for w in floor["walls"]]
            hits = [u for a, u in ends if s - 0.4 < a < s + 1.0 and u < 44.0]
            self.assertTrue(hits)
            for u in hits:
                near = min((u - a for a in n["at"]), key=abs)
                self.assertTrue(abs(near) < 0.02 or abs(near) > n["half"] - 0.03, (u, near))


class Roofs(unittest.TestCase):
    def test_the_slopes_have_one_pitch_and_look_up(self):
        plan = PLANS["roof"]
        o = roofs.Outline(plan)
        for ring in o.slopes():
            nx, ny, nz = _normal(ring)
            self.assertGreater(nz, 0)
            if len(ring) > 3 and abs(max(p[2] for p in ring) - plan["crest"]) < 1e-9:
                self.assertAlmostEqual(math.hypot(nx, ny) / nz, plan["pitch"], 3)

    def test_the_gutter_is_a_trough(self):
        ring = eaves.gutter(0.02, 147.31, 147.455)
        self.assertGreater(geom.area([(p[0], p[1]) for p in ring]), 0)
        self.assertFalse(crosses(ring))
        self.assertLess(geom.area([(p[0], p[1]) for p in ring]), 0.3 * 0.17 * 0.145)

    def test_no_snow_guard_stands_in_the_tower_or_under_the_gable(self):
        for r in faces("roof", "_snow_guards"):
            for s, u, _z in r:
                self.assertFalse(-11.4 < s < -6.1 and u < 5.0)

    def test_snow_guards_stand_on_every_slope_over_a_walk(self):
        """North, west and south slope: the drone photographs show rows on each."""
        s = [p[0] for ring in faces("roof", "_snow_guards") for p in ring]
        eave = roofs.Outline(PLANS["roof"]).eaves()
        north, south_ = (f(p[0] for path in eave for p in path) for f in (min, max))
        self.assertTrue(any(v < north + 2.0 for v in s) and any(v > south_ - 2.0 for v in s))


class Rooms(unittest.TestCase):
    def test_the_rooms_outline_holds_the_glass(self):
        floor = FLOORS[0]
        at = frame(PLANS["west"])
        for name, label in (("west", "_west_windows"), ("tower", "_tower_windows"),
                            ("entrance", "_entrance_glazing"),
                            ("south", "_south_windows"), ("south", "_dock_doors")):  # fmt: skip
            for ring in faces(name, label, "glass"):
                for p in ring:
                    x, y, _ = at(*p)
                    self.assertTrue(geom.inside(floor["outline"], x, y), (name, p))

    def test_the_newsroom_is_pressed_back_to_the_walls_inner_face(self):
        plan = PLANS["west"]
        (x, y), _way = fixes.WALL
        u = _place(plan, (x, y))[1]
        self.assertGreater(u, plan["wall"]["u"] + plan["wall"]["thick"])
        self.assertLess(u, plan["wall"]["u"] + plan["wall"]["thick"] + 0.05)
        at = frame(plan)
        (a, b) = fixes.pressed([at(3.0, 2.0, 140.0), at(3.0, 9.0, 140.0)])
        self.assertAlmostEqual(_place(plan, a)[1], u, 3)
        self.assertAlmostEqual(_place(plan, a)[0], 3.0, 3)
        self.assertAlmostEqual(_place(plan, b)[1], 9.0, 6)

    def test_the_newsrooms_south_end_is_lined_where_the_adopted_wall_is_missing(self):
        plan = PLANS["link"]
        made = faces("link", "_link_inside_UNVERIFIED", "wall")
        inside = [r for r in made if _normal(r)[0] < -0.9]  # they look north, into the room
        for u in (4.05, 4.3, 5.0, 6.0, 8.0, 11.0):
            for z in (138.0, 141.0, 144.0, 146.5):
                hit = [r for r in inside if _covers(r, u, z) and 24.2 < r[0][0] < 24.69]
                self.assertTrue(hit, (u, z))
        self.assertLess(plan["lining"]["s"][1], plan["room"])

    def test_the_lobby_looks_up_at_a_white_ceiling(self):
        down = [r for r in faces("roof", "_roofs") if _normal(r)[2] < -0.9]
        white = [r for r in faces("roof", "_roofs", "wall") if _normal(r)[2] < -0.9]
        self.assertTrue(white)
        self.assertEqual(len(down), len(white))


class Link(unittest.TestCase):
    PLAN = PLANS["link"]

    def test_it_has_eight_lights_and_reaches_morehead_halls_wall(self):
        g = self.PLAN["glass"]
        self.assertEqual(len(g["posts"]) + 1, 8)
        self.assertGreater(self.PLAN["s"][1], 32.24)  # that hall's north wall, s 32.17 to 32.24
        self.assertLess(self.PLAN["s"][1], 32.5)

    def test_the_ledges_lie_where_the_scan_has_them(self):
        g = self.PLAN["glass"]
        tops = [z + g["bar"] / 2 for z in (g["head"], *g["rows"])]
        for z in (138.30, 139.82, 141.37):
            self.assertLess(min(abs(z - t) for t in tops), 0.03)
        up = [max(p[2] for p in r) for r in faces("link", "_link", "wall") if _normal(r)[2] > 0.9]
        for z in (143.32, 146.5):
            self.assertLess(min(abs(z - t) for t in up), 0.03)

    def test_the_doors_stand_on_the_terrace(self):
        low = min(p[2] for r in faces("link", "_link", "frame") for p in r)
        self.assertAlmostEqual(low, 136.03, delta=0.025)


class Neighbours(unittest.TestCase):
    def test_the_old_link_goes_up_to_morehead_halls_wall(self):
        """The main model's connector stands where the link is built: its ring covers the link."""
        volumes = json.loads((AREA / "footprint.json").read_text())["supersede"]["volumes"]
        ring = [v for v in volumes if v["name"] == "link"][0]["ring"]
        plan = PLANS["link"]
        at, (s0, s1), (u0, u1) = frame(plan), plan["s"], plan["u"]
        for s, u in ((s0 + 0.4, u0), (s1 - 0.2, u0), (s1 - 0.2, u1), (s0 + 0.4, u1)):
            x, y, _ = at(s, u, 0.0)
            self.assertTrue(geom.inside(ring, x, y), (s, u))


if __name__ == "__main__":
    unittest.main()
