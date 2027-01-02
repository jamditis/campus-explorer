"""The inside of the College of Communication and Media as Joe's two floor signs show it: one can
walk to every room, the floors stand over each other, and the newsroom's desks and the Presentation
Hall face the way they do in the building (blender/scripted/ccom/interior.json)."""

import json
import math
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "places"))

import build_indoor  # noqa: E402  (puts blender/scripted on the path)
import geom  # noqa: E402
import room_fittings  # noqa: E402
import rooms  # noqa: E402
import writing  # noqa: E402

AREA = ROOT / "blender" / "scripted" / "ccom"
TURN = math.radians(13.66)  # the building's own axes: u along its south wall, v along its west wall


def uv(p):
    c, s = math.cos(TURN), math.sin(TURN)
    return c * p[0] - s * p[1], s * p[0] + c * p[1]


def xy(u, v):
    c, s = math.cos(TURN), math.sin(TURN)
    return c * u + s * v, -s * u + c * v


def middle(ring):
    pts = [uv(p) for p in ring]
    return tuple(sum(p[k] for p in pts) / len(pts) for k in (0, 1))


def door(o):
    """The middle and the width of a door's opening."""
    a, b = uv(o["at"]), uv(o["to"])
    return ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), math.dist(a, b)


class Inside(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        plan = json.loads((AREA / "interior.json").read_text())
        cls.raw = plan["interiors"]
        cls.floors = sorted(build_indoor.rough.expand(plan), key=lambda f: f["level"])
        cls.grid = build_indoor.Grid([p for f in cls.floors for p in f["outline"]])
        blocks = [b for f in cls.floors for b in f["blocks"]]
        cls.masks = [
            build_indoor.walkable(f, cls.grid, k == 0, blocks) for k, f in enumerate(cls.floors)
        ]

    def parts(self, floor, name):
        return [i for i in self.floors[floor]["items"] if name in i["name"]]

    def test_every_room_can_be_walked_to(self):
        for f, mask in zip(self.floors, self.masks, strict=True):
            lab, sizes = build_indoor._components(self.grid, mask)
            main = max(range(len(sizes)), key=sizes.__getitem__)
            for r in f["rooms"]:
                cell = build_indoor.nearest_cell(self.grid, mask, *r["at"], reach=0.3)
                self.assertIsNotNone(cell, f"{r['number']} stands in a wall or on furniture")
                self.assertEqual(lab[cell], main, f"{r['number']} has no way in")

    def test_the_radio_and_podcast_studios_are_named_and_have_a_microphone_for_each_seat(self):
        """Floor 2: 2025 is the radio station's studio, 2021 and 2023 are for podcasts."""
        names = {r["number"] for r in self.floors[1]["rooms"]}
        want = {"2025 WMSC radio studio", "2021 Podcast studio", "2023 Podcast studio"}
        self.assertLessEqual(want, names)
        rings = dict(radio=(19.4, 23.4, -20.1, -15.3), a=(11.6, 14.6, -20.1, -17.1))
        rings["b"] = (14.7, 18.6, -20.1, -17.1)
        mics = [middle(r) for i in self.parts(1, "_mics_") for r, *_ in rooms.copies(i)]
        for name, (u0, u1, v0, v1) in rings.items():
            here = [m for m in mics if u0 < m[0] < u1 and v0 < m[1] < v1]
            self.assertEqual(len(here), 4, name)
        self.assertEqual(len(mics), 12)

    def test_office_2012_stands_as_on_its_photographs(self):
        """Positions solved from five photographs together (within 0.3 m), in the building's own
        axes: the room as it is in use, not as on the day of the move."""
        fit = [(x["kind"], uv(x["at"]), x) for x in self.raw[1]["fitout"] if x.get("at")]
        here = [(k, p, x) for k, p, x in fit if -8.5 < p[0] < -3.3 and -2.15 < p[1] < 3.7]
        kinds = lambda name: [(p, x) for k, p, x in here if k == name]  # noqa: E731
        desks = [(p, x["face"] + 13.66) for p, x in kinds("office_desk") if x.get("seat", 1)]
        for at, face in (
            ((-7.35, -1.33), 270),  # beside the newsroom's glass
            ((-7.17, 2.8), 0),  # behind the partition
            ((-5.6, 2.93), 90),  # the art's
            ((-4.1, 2.2), 0),  # at the wall to the corridor
        ):
            near = [d for d in desks if math.dist(d[0], at) < 0.3 and abs(d[1] - face) < 1]
            self.assertEqual(len(near), 1, at)
        self.assertEqual(len(desks), 4)
        ((at, table),) = kinds("table")
        self.assertLess(math.dist(at, (-6.6, 0.97)), 0.3)
        self.assertEqual(table["legs"], "pipe")
        self.assertAlmostEqual(table["face"] % 180, 166.34, places=1)  # its length runs north
        self.assertEqual(len(kinds("office_chair")), 4, "four chairs at the table")
        ((at, files),) = [x for x in kinds("files") if x[1]["width"] > 1]
        self.assertLess(math.dist(at, (-5.3, -2.1)), 0.2)
        self.assertLess(files["height"], 1.4)
        ((at, screen),) = kinds("display")
        self.assertLess(math.dist(at, (-5.79, -2.1)), 0.2)
        self.assertGreater(screen["height"], files["height"])
        (art,) = kinds("panel")
        self.assertAlmostEqual(art[1]["width"] / art[1]["height"], 1440 / 2487, places=3)
        self.assertLess(math.dist(art[0], (-5.73, 3.64)), 0.2)
        self.assertLess(art[1]["base"] + art[1]["height"], 2.0)
        for kind, n in (("fridge", 1), ("printer", 1), ("laptop", 2)):
            self.assertEqual(len(kinds(kind)), n, kind)

    def test_office_2012_has_a_tiled_ceiling_and_a_switch_on_the_handle_side_of_its_door(self):
        here = [x for x in self.raw[1]["fitout"] if x["kind"] in room_fittings.KINDS]
        ((u, v), top) = next((uv(x["at"]), x) for x in here if x["kind"] == "ceiling")
        # from wall to wall, and right under the floor's ceiling
        self.assertAlmostEqual(u - top["width"] / 2, -8.46, delta=0.03)
        self.assertAlmostEqual(u + top["width"] / 2, -3.425, delta=0.03)
        self.assertAlmostEqual(v - top["depth"] / 2, -2.1, delta=0.03)
        self.assertAlmostEqual(v + top["depth"] / 2, 3.65, delta=0.03)
        hangs = self.raw[1]["ceiling"] - rooms.CEILING_DROP - self.raw[1]["top"]
        self.assertAlmostEqual(top["height"], hangs, places=3)
        n, m = room_fittings.modules(top["width"]), room_fittings.modules(top["depth"])
        lights = [
            (u + (i + 0.5 - n / 2) * 0.6096, v + (j + 0.5 - m / 2) * 0.6096)
            for i, j in top["lights"]
        ]
        # the places that the photographs gave, to the nearest tile
        seen = [(-7.15, 3.05), (-5.25, 3.05), (-7.15, 0.85), (-5.25, 0.85), (-6.4, -1.5)]
        for at in (*seen, (-4.55, -1.5)):
            self.assertLess(min(math.dist(at, p) for p in lights), 0.25, at)
        self.assertEqual(len(lights), 6)
        # the door hangs on its south jamb (v -1.62); its handle is at the north one (-0.72)
        ((u, v), plate) = next((uv(x["at"]), x) for x in here if x["kind"] == "switch")
        self.assertAlmostEqual(u, -3.425, delta=0.01)
        self.assertTrue(-0.72 + 0.1 < v < -0.72 + 0.35)
        self.assertEqual(plate["base"], 1.2)
        for x in here:
            self.assertTrue(x["unverified"], x["kind"])

    def test_office_2012_is_closed_to_the_corridor_by_a_white_wall_and_a_white_door(self):
        for v in (-1.9, 0.0, 1.5, 3.4):
            self.assertFalse(self.wall_at(1, -3.35, v).get("glazed"), v)
        self.assertTrue(self.wall_at(1, -3.35, -4.5)["glazed"], "room 2006 keeps its glass")
        (o,) = self.wall_at(1, -3.35, 2.0)["openings"]
        self.assertTrue(o["paint"].startswith("#e"))
        self.assertEqual(o["leaf"], "left")

    def test_the_glass_to_the_newsroom_has_one_set_of_posts_and_a_wall_over_it(self):
        (run,) = [w for w in self.raw[1]["walls"] if "stack_W_glazed" in w["name"]]
        named = {i["name"]: i for f in self.raw for i in f["items"]}
        posts = named["SW_CCOM_newsroom_upper_mullions_UNVERIFIED"]
        self.assertNotIn("bars", run, "the posts are the newsroom's own")
        self.assertAlmostEqual(run["top"], posts["z1"] - self.raw[1]["floor"], places=2)
        self.assertLessEqual(math.dist((0, 0), posts["repeat"]["step"][:2]), 1.65)
        for k in (3, 4, 5):  # foot, head and the low rail: on to the pilaster in 2012
            rail = named[f"SW_CCOM_newsroom_front_transom_{k}_UNVERIFIED"]
            self.assertGreater(max(uv(p)[1] for p in rail["ring"]), 3.35)

    def test_the_lobby_is_open_to_the_corridor_beside_the_newsroom(self):
        """A wall used to close it, on both floors."""
        for k, mask in enumerate(self.masks):
            for v in (3.4, 0.0, -8.0, -16.0):
                c, s = math.cos(TURN), math.sin(TURN)
                at = (c * -1.9 + s * v, -s * -1.9 + c * v)
                self.assertIsNotNone(
                    build_indoor.nearest_cell(self.grid, mask, *at, reach=0.3), (k + 1, v)
                )

    def test_the_offices_over_the_newsroom_stand_on_the_ones_below(self):
        """Their glass fronts were 1.3 m apart."""
        fronts = []
        for f, name in zip(self.floors, ("stack_front_glazed", "stack_W_glazed"), strict=True):
            (w,) = [w for w in f["walls"] if name in w["name"]]
            fronts.append(uv(w["path"][0])[0])
        self.assertAlmostEqual(*fronts, 2)

    def test_the_desks_open_to_the_anchor_desk(self):
        (desk,) = [s for s in self.raw[0]["fitout"] if s["kind"] == "u_desk"]
        toward = uv([math.cos(math.radians(desk["face"])), math.sin(math.radians(desk["face"]))])
        self.assertAlmostEqual(toward[0], 0, 3)
        self.assertAlmostEqual(toward[1], -1, 3)  # the set stands at the room's south end

    def test_the_hall_looks_north_to_its_stage_and_screen(self):
        (screen,) = self.parts(0, "hall_screen_UNV")
        (seats,) = self.parts(0, "hall_seat_UNV")
        rows = [middle(b[0])[1] for b in seats["boxes"]]
        self.assertGreater(len(rows), 180)
        self.assertGreater(middle(screen["boxes"][0][0])[1], max(rows) + 4.5)

    def test_routes_go_round_the_lounge_s_furniture(self):
        """It comes from the main model, so only these marks tell the routes that it is there."""
        marks = [b for b in self.floors[1]["blocks"] if b["kind"] == "furniture"]
        self.assertGreater(len(marks), 5)
        for b in marks:
            self.assertTrue(b["open"], "nothing is built from a mark")
            j, i = self.grid.cell(*(sum(p[k] for p in b["ring"]) / len(b["ring"]) for k in (0, 1)))
            self.assertFalse(self.masks[1][j * self.grid.nx + i], b["name"])

    def test_the_board_in_the_lounge_has_its_message(self):
        (words,) = [w for w in self.raw[1]["writing"] if "board" in w["name"]]
        self.assertEqual(words["text"], "Joe wuz here '26")
        ink = [p for shape in writing.pieces(words) for ring in shape for p in ring]
        self.assertGreater(min(p[2] for p in ink), 142.77)  # it stays on the cork
        self.assertLess(max(p[2] for p in ink), 143.63)
        line = [uv(p)[0] for p in ink]
        self.assertGreater(min(line), 0.07)
        self.assertLess(max(line), 2.03)
        # it reads from the east end to the west: the wall looks north
        self.assertGreater(uv(words["from"])[0], uv(words["to"])[0])

    def test_both_floors_have_the_same_stair_and_lift(self):
        cores = ("stair", "lift")
        one, two = ({b["name"] for b in f["blocks"] if b["kind"] in cores} for f in self.floors)
        self.assertLessEqual(two, one)
        self.assertEqual(sum(b["kind"] == "stair" for b in self.floors[1]["blocks"]), 2)
        slab = self.floors[1]["slabs"][0]["ring"]
        (stair,) = [b for b in self.floors[1]["blocks"] if "NE_stair" in b["name"]]
        mid = [sum(p[k] for p in stair["ring"]) / 4 for k in (0, 1)]
        self.assertFalse(geom.inside(slab, *mid), "floor 2 has no opening for the stair")

    def test_the_stair_climbs_a_whole_floor_in_even_steps(self):
        tops = []
        for name in ("NE_stair_low", "NE_stair_high"):
            (flight,) = self.parts(0, name)
            tops += [z1 for _r, _z0, z1 in rooms.copies(flight)]
        tops += [self.parts(0, "NE_stair_landing")[0]["z1"]]
        tops = sorted([137.55, *tops, 141.85])
        steps = [b - a for a, b in zip(tops, tops[1:], strict=False)]
        self.assertLess(max(steps) - min(steps), 0.005)
        self.assertLess(max(steps), 0.18)

    def wall_at(self, floor, u, v):
        """The wall run of the raw plan that passes this place."""
        for w in self.raw[floor]["walls"]:
            path = [uv(p) for p in w["path"]]
            for a, b in zip(path, path[1:], strict=False):
                if build_indoor._seg_dist(u, v, a, b) < 0.06:
                    return w
        return None

    def test_floor_1_has_a_floor_from_wall_to_wall(self):
        """One fell through rooms 1005 and 1005B: their slab stopped 4 m before the south wall."""
        f = self.floors[0]
        solid = [s["ring"] for s in f["slabs"] if abs(s["z1"] - f["floor"]) < 0.05]
        solid += [k["ring"] for k in f["keep_out"] if k["name"] == "newsroom"]
        # the steps down to the link to Morehead Hall lie in the south corridor (test_ccom_link.py)
        steps = json.loads((AREA.parent / "ccomlink" / "interior.json").read_text())["interiors"]
        for i in steps[0]["items"]:
            if "_F1_well_" in i["name"]:
                solid += [ring for ring, _z0, _z1 in rooms.copies(i)]
        for i in self.parts(0, "_hall_"):
            if re.search("hall_(tier|back_aisle|front_floor|stage_body)", i["name"]):
                solid += [ring for ring, _z0, _z1 in rooms.copies(i)]

        def on(ring, x, y):  # a joint of 5 cm hides under the glass front of 1002A
            edges = rooms._edges(ring)
            return (
                geom.inside(ring, x, y)
                or min(build_indoor._seg_dist(x, y, *e) for e in edges) < 0.06
            )

        x0, y0, x1, y1 = geom.bounds(f["inside"])
        holes = []
        for i in range(int((x1 - x0) / 0.5)):
            for j in range(int((y1 - y0) / 0.5)):
                x, y = x0 + 0.5 * i, y0 + 0.5 * j
                if geom.inside(f["inside"], x, y) and not any(on(r, x, y) for r in solid):
                    if (
                        min(build_indoor._seg_dist(x, y, *e) for e in rooms._edges(f["inside"]))
                        > 0.3
                    ):
                        holes.append(tuple(round(c, 1) for c in uv((x, y))))
        self.assertEqual(holes, [])

    def test_room_1011_has_glass_on_both_sides_of_its_corner(self):
        for u, v in [(-0.35, 4.0 - 0.8 * k) for k in range(10)]:
            self.assertTrue(self.wall_at(0, u, v).get("glazed"), (u, v))
        for u in range(8):
            self.assertTrue(self.wall_at(0, u - 0.2, 4.3).get("glazed"), u)
        self.assertFalse(self.wall_at(0, 11.0, 4.3).get("glazed"))
        for i in self.parts(0, "hallway_red_wall"):
            self.assertGreater(min(uv(p)[0] for p in i["ring"]), 7.4)

    def test_offices_and_classrooms_have_glass_doors(self):
        for f in self.raw:
            self.assertEqual(f["doors"], "glass")
            for w in f["walls"]:
                for o in w.get("openings", []):
                    if o.get("wood") or o.get("paint"):  # 2012: its own white door (photograph)
                        self.assertRegex(w["name"], "stair|_hall_|lobby_N|2012|restrooms")

    def test_room_2012_is_a_closed_office_with_a_door_to_the_corridor(self):
        for k in range(15):
            self.assertTrue(self.wall_at(1, -3.35, -2.1 + 0.4 * k), k)
        front = self.wall_at(1, -3.35, 2.0)
        places = [door(o)[0][1] for o in front["openings"]]
        self.assertEqual(sum(-2.2 < v < 3.7 for v in places), 1)

    def test_the_lobby_stair_climbs_three_flights_and_turns_to_the_bridge(self):
        """Twenty-six even steps, two landings between the flights, five steps on from the third
        landing to the bridge (Joe's photographs of 26 Dec. 2026)."""
        tops = []
        for i in self.parts(0, "lobby_stair_"):
            if re.search("tread|landing_[0-9]_top", i["name"]):
                tops += [z1 for _r, _z0, z1 in rooms.copies(i)]
        tops = sorted([137.55, *tops, 141.85])
        self.assertEqual(len(tops), 27)
        for a, b in zip(tops, tops[1:], strict=False):
            self.assertAlmostEqual(b - a, 4.3 / 26, 3)

    def test_nine_platforms_climb_beside_the_stair(self):
        """Wood, wood, stone, three times: every third one is level with a landing of the stair."""
        found = []
        for i in self.parts(0, "lobby_platform_"):
            if "_top" in i["name"]:
                found += [(z1, i["kind"], middle(r)) for r, _z0, z1 in rooms.copies(i)]
        found.sort()
        self.assertEqual([k for _z, k, _m in found], ["wood", "wood", "stone"] * 3)
        landings = [i["z1"] for i in self.parts(0, "lobby_stair_landing") if "_top" in i["name"]]
        for (z, _k, _m), level in zip(found[2::3], sorted(landings), strict=True):
            self.assertAlmostEqual(z, level, 3)
        for (_z, _k, a), (_y, _j, b) in zip(found, found[1:], strict=False):
            self.assertGreater(b[0], a[0] + 0.9)  # each one further east than the one below
        self.assertGreater(min(m[1] for _z, _k, m in found), 14)  # along the wood wall

    def test_the_hall_and_the_studio_open_to_the_lobby(self):
        """The Presentation Hall's doors stand in the wood wall's west end, and the vMix studio's
        glass front looks east right beside them (the level 1 plan)."""
        wall = self.wall_at(0, -10.0, 17.0)
        ((mid, width),) = [door(o) for o in wall["openings"]]
        self.assertAlmostEqual(mid[0], -17.1, delta=0.5)
        self.assertGreater(width, 1.5)
        front = self.wall_at(0, -18.45, 14.0)
        self.assertTrue(front["glazed"])
        self.assertEqual(len(front["openings"]), 1)
        # no gap over the glass: wall from its head to the lobby's ceiling
        over = [i for i in self.parts(0, "lobby_studio_wall") if i["z1"] > 145.9]
        self.assertEqual(len(over), 1)
        self.assertLessEqual(over[0]["z0"], self.raw[0]["ceiling"])

    def test_the_entrance_has_two_rows_of_doors(self):
        """A vestibule: four leaves in a glass wall stand behind the four of the arched window."""
        front = json.loads((AREA / "front.json").read_text())
        (outer,) = [b["doors"] for b in front["buildings"] if b["name"] == "entrance"]
        (inner,) = [d["doors"] for d in self.raw[0]["swing_doors"]]
        for a, b in zip(outer["leaves"], inner["leaves"], strict=True):
            for end in ("at", "to"):
                (u0, v0), (u1, v1) = uv(a[end]), uv(b[end])
                self.assertAlmostEqual(v0, v1, delta=0.02)
                self.assertTrue(3.4 < u1 - u0 < 4.0, u1 - u0)
        self.assertFalse(
            {d["name"] for d in outer["leaves"]} & {d["name"] for d in inner["leaves"]}
        )
        # glass or wall in every other place of that line, from the floor to the ceiling
        u = uv(inner["leaves"][0]["at"])[0]
        solid = [c for i in self.parts(0, "lobby_") for c in rooms.copies(i)]
        ends = [sorted(uv(d[e])[1] for e in ("at", "to")) for d in inner["leaves"]]
        for k in range(48):
            v = 3.75 + 0.2 * k
            for z in (137.8, 139.5, 140.3, 142.0, 143.5, 145.0, 145.9):
                if z < 140 and any(a - 0.05 < v < b + 0.05 for a, b in ends):
                    continue
                self.assertTrue(self.filled(solid, u, v, z), (v, z))
        # the way in leads through both rows
        c, s = math.cos(TURN), math.sin(TURN)
        lab, _sizes = build_indoor._components(self.grid, self.masks[0])
        at = [
            build_indoor.nearest_cell(
                self.grid, self.masks[0], c * x + s * 8.0, c * 8.0 - s * x, 0.3
            )
            for x in (-19.2, -14.0)
        ]
        self.assertEqual(lab[at[0]], lab[at[1]])

    def filled(self, solid, u, v, z, near=0.08):
        """Does a body of `solid` stand within `near` of this place, along u?"""
        c, s = math.cos(TURN), math.sin(TURN)
        for du in (0.0, near / 2, -near / 2, near, -near):
            x, y = c * (u + du) + s * v, c * v - s * (u + du)
            if any(z0 <= z <= z1 and geom.inside(r, x, y) for r, z0, z1 in solid):
                return True
        return False

    def test_the_lobby_stair_is_closed_below_and_at_its_side(self):
        """Under its upper flight the stair showed the backs of its steps, and the flight to the
        bridge hung free. The flat underside and the end of the wood side are measured on a
        photograph of the lobby (the side's plane, within 4 cm)."""
        bodies = [
            i for i in self.parts(0, "lobby_") if re.search("(stair|platform).*body", i["name"])
        ]
        flat = 137.55 + 2.37
        under = {round(z0, 2) for i in bodies for _r, z0, _z1 in rooms.copies(i)}
        self.assertEqual(len(under), 3, under)  # the floor, the flat underside, the bridge's
        self.assertLess(min(abs(z - flat) for z in under), 0.05)
        solid = [c for i in self.parts(0, "lobby_stair_") for c in rooms.copies(i)]
        tops = [
            c
            for i in self.parts(0, "lobby_stair_")
            if re.search("tread|landing_[0-9]_top", i["name"]) and "turn" not in i["name"]
            for c in rooms.copies(i)
        ]
        self.assertEqual(len(tops), 21)
        for ring, z0, _z1 in tops:
            u = middle(ring)[0]
            foot = 137.6 if u < -5.95 else flat + 0.05
            z = foot
            while z < z0:
                self.assertTrue(self.filled(solid, u, 10.98, z, 0.02), (u, z))
                z += 0.1
            # the stone lies over the wood side
            self.assertLess(min(uv(p)[1] for p in ring), 10.955)

    def test_no_ceiling_hangs_in_an_open_space_and_none_is_missing(self):
        """A strip of the floor 2 ceiling hung in the lobby before the newsroom's glass, and the
        bay at the east end was open up to the roof's inside."""
        ((_f, z, rings),) = [c for c in rooms.ceilings(self.floors) if c[0]["name"] == "CCOM_F2"]
        c, s = math.cos(TURN), math.sin(TURN)

        def low(u, v):
            x, y = c * u + s * v, c * v - s * u
            bodies = [b for i in self.floors[1]["items"] for b in rooms.copies(i)]
            return any(geom.inside(r, x, y) for r in rings) or any(
                abs(z0 - z) < 0.05 and geom.inside(r, x, y) for r, z0, _z1 in bodies
            )

        for v in (1.95, 2.5, 3.0, 3.6, 3.8, 9.0, 13.0):
            self.assertFalse(low(-12.0, v), v)
        for v in (7.0, 9.0, 11.0):  # beside the arched window
            self.assertFalse(low(-20.63, v), v)
        for u in (28.45, 30.0, 30.8):
            for v in (4.5, 7.0, 10.9):
                self.assertTrue(low(u, v), (u, v))

    def test_no_gap_beside_the_toilets_wall(self):
        """The wall south of the toilets ended 0.35 m before the outer wall's corner, on both
        floors."""
        for f, heights in zip(
            self.floors, ((137.7, 139.5, 141.3), (142.0, 143.5, 144.8)), strict=True
        ):
            solid = [c for i in f["items"] for c in rooms.copies(i)]
            for k in range(8):
                for z in heights:
                    self.assertTrue(self.filled(solid, 9.36 + 0.05 * k, 13.2, z, 0.02), (k, z))

    def test_furniture_keeps_clear_of_the_doors(self):
        """No desk or cabinet stands in a door's opening."""
        for f in self.floors:
            for w in f["walls"]:
                for o in w.get("openings", []):
                    if o.get("shut"):
                        continue
                    mid, _width = door(o)
                    for i in f["items"]:
                        if "boxes" not in i or re.search("_(floor|light)_", i["name"]):
                            continue
                        for ring, z0, z1 in rooms.copies(i):
                            if z1 < f["floor"] + 0.1 or z0 > f["floor"] + 2.0:
                                continue
                            near = math.dist(middle(ring), mid)
                            self.assertGreater(near, 0.45, f"{i['name']} in {w['name']}")

    def test_a_wall_ends_at_the_outer_wall_and_not_before_it(self):
        """A partition that stopped at the plan's inner line left a slot of 0.2 to 0.45 m beside the
        outer wall, open into the next room. The glass stands 0.11 m inside the outer face, and the
        east walls are 0.4 m thick."""
        seen = 0
        for f in self.floors:
            keep = [k["ring"] for k in f["keep_out"]]
            for w in rooms.met_runs(f):
                for p in rooms.run_pieces(w, f["floor"], f["ceiling"], keep, rooms.shell(f)):
                    for e in (p["p"], p["q"]):
                        u, v = uv(e)
                        gap, near = min(
                            (build_indoor._seg_dist(*e, a, b), (uv(a), uv(b)))
                            for a, b in rooms._edges(f["outline"])
                        )
                        east = min(near[0][0], near[1][0]) > 27.5 and 2.9 > v or u > 31
                        north = v > 12.9 and u > 10 or u > 9 and v > 14
                        if gap < 0.7 and (east or north):
                            seen += 1
                            self.assertLess(
                                gap, 0.18 if north else 0.45, (w["name"], round(u, 2), round(v, 2))
                            )
        self.assertGreater(seen, 10)

    def test_the_studio_s_frame_stands_in_its_glass_front(self):
        """The glass moved to the lobby's edge; its rails and its head hung in the middle of the
        studio, 1.35 m behind it."""
        f = self.floors[0]
        (front,) = [w for w in f["walls"] if "studio_front_glazed" in w["name"]]
        u = uv(front["path"][0])[0]
        parts = [i for i in f["items"] if "studio_front_" in i["name"]]
        self.assertEqual(len(parts), 5)
        for i in parts:
            self.assertAlmostEqual(middle(i["ring"])[0], u, delta=0.03, msg=i["name"])
        (lid,) = [i for i in f["items"] if "studio_lid" in i["name"]]
        self.assertGreater(max(uv(p)[0] for p in lid["ring"]), u - 0.12)

    def standing(self, f):
        """The boxes of the walls that stand on a floor, and its piers, as rings."""
        keep = [k["ring"] for k in f["keep_out"]]
        out = [s["ring"] for s in f["solids"]]
        for w in rooms.met_runs(f):
            for p in rooms.run_pieces(w, f["floor"], f["ceiling"], keep, rooms.shell(f)):
                if p["z0"] < f["floor"] + 0.1:
                    out.append([c[:2] for c in rooms.box(p)[:4]])
        return out

    def test_screens_and_cabinets_stand_against_a_wall(self):
        """Three screens hung up to 0.55 m before their wall, in the air."""
        for f, raw in zip(self.floors, self.raw, strict=True):
            walls = self.standing(f) + [f["outline"]]
            for s in raw["fitout"]:
                if s["kind"] in ("display", "cabinet"):
                    gap = min(
                        build_indoor._seg_dist(*s["at"], a, b)
                        for r in walls
                        for a, b in rooms._edges(r)
                    )
                    self.assertLess(gap, 0.17, (s["kind"], [round(c, 2) for c in uv(s["at"])]))

    def test_a_carpet_goes_up_to_the_wall(self):
        """A strip of the bare floor showed along the walls of seven rooms on floor 2."""
        f, raw = self.floors[1], self.raw[1]
        walls = self.standing(f)
        rugs = [s["ring"] for s in raw["fitout"] if s["kind"] == "rug" and "ring" in s]
        for ring in rugs:
            mid = middle(ring)
            for a, b in rooms._edges(ring):
                for t in (0.35, 0.65):
                    u, v = uv([a[k] + (b[k] - a[k]) * t for k in (0, 1)])
                    long = math.dist(a, b)
                    n = ((uv(b)[1] - uv(a)[1]) / long, (uv(a)[0] - uv(b)[0]) / long)
                    if (u - mid[0]) * n[0] + (v - mid[1]) * n[1] < 0:
                        n = (-n[0], -n[1])
                    out = [xy(u + n[0] * d, v + n[1] * d) for d in (0.04, 0.12, 0.2, 0.3)]
                    if any(geom.inside(r, *p) for r in walls for p in out):
                        held = any(geom.inside(r, *out[0]) for r in walls + rugs)
                        self.assertTrue(held, (round(u, 2), round(v, 2)))

    def test_a_carpet_goes_up_to_the_outer_wall(self):
        """Under the windows of fourteen rooms the bare floor showed, up to 0.6 m wide."""
        for f, raw in zip(self.floors, self.raw, strict=True):
            held = self.standing(f)
            for ring in (s["ring"] for s in raw["fitout"] if s["kind"] == "rug" and "ring" in s):
                for a, b in rooms._edges(ring):
                    pts = [[a[k] + (b[k] - a[k]) * t for k in (0, 1)] for t in (0.1, 0.5, 0.9)]
                    n = ((b[1] - a[1]) / math.dist(a, b), (a[0] - b[0]) / math.dist(a, b))
                    out = [[pts[1][k] + n[k] * e for k in (0, 1)] for e in (0.06, -0.06)]
                    for c, d in rooms._edges(f["shell"]):
                        turn = (b[0] - a[0]) * (d[1] - c[1]) - (b[1] - a[1]) * (d[0] - c[0])
                        if abs(turn) < 0.03 * math.dist(a, b) * math.dist(c, d):
                            gap = [build_indoor._seg_dist(*p, c, d) for p in pts]
                            wall = any(geom.inside(w, *spot) for w in held for spot in out)
                            bare = max(gap) < 0.7 and min(gap) > 0.1 and not wall
                            self.assertFalse(bare, (f["name"], [round(x, 2) for x in uv(pts[1])]))

    def test_furniture_stands_in_no_wall(self):
        for f in self.floors:
            keep = [k["ring"] for k in f["keep_out"]]
            walls = [
                p
                for w in f["walls"]
                for p in rooms.run_pieces(w, f["floor"], f["ceiling"], keep, rooms.shell(f))
                if p["z0"] < f["floor"] + 0.5
            ]
            for i in f["items"]:
                if "boxes" not in i or re.search(
                    "_(floor|light|hall|stripe|panel|patch)_", i["name"]
                ):
                    continue
                for ring, z0, _z1 in rooms.copies(i):
                    if z0 > f["floor"] + 2.0:
                        continue
                    for x, y in ring:
                        for w in walls:
                            gap = build_indoor._seg_dist(x, y, w["p"], w["q"]) - w["t"] / 2
                            self.assertGreater(gap, -0.03, (i["name"], uv((x, y))))

    def sets(self, floor, kind):
        """The furniture of one kind on a floor of the raw plan: (u, v) and the entry."""
        return [(uv(e["at"]), e) for e in self.raw[floor]["fitout"] if e["kind"] == kind]

    def test_both_floors_have_restrooms_behind_wood_doors(self):
        """Two rooms a floor. The level 1 plan draws eight and three stalls."""
        for floor, stalls, end in ((0, [3, 8], 27.1), (1, [3, 3], 19.4)):
            here = [s for s in self.sets(floor, "stalls") if 3 < s[0][0] < 9 and 9 < s[0][1] < end]
            self.assertEqual(sorted(e["stalls"] for _at, e in here), stalls)
            self.assertEqual(len(self.sets(floor, "basins")), 2)
            doors = [
                o
                for w in self.raw[floor]["walls"]
                if "_restrooms_" in w["name"]
                for o in w.get("openings", [])
            ]
            self.assertEqual([(o["wood"], "shut" in o) for o in doors], [(True, False)] * 2)
            self.assertIn(
                f"Restrooms, floor {floor + 1}", [r["number"] for r in self.raw[floor]["rooms"]]
            )

    def test_room_2050_is_a_computer_lab_behind_glass(self):
        """At the end of the way on from the stairs: glass and a glass door in front, computers
        round the walls, the middle open, two screens on the wall opposite the door."""
        front = self.wall_at(1, -0.5, 19.35)
        self.assertTrue(front["glazed"])
        (way,) = front["openings"]
        self.assertFalse(way.get("shut") or way.get("wood"))
        room = [i for i in self.sets(1, "desk") if -1.4 < i[0][0] < 9.4 and i[0][1] > 19.4]
        self.assertGreater(sum(e.get("count", 1) for _at, e in room), 20)
        white = [at for at, e in self.sets(1, "panel") if at[1] > 33.9 and e["colour"] == "#f4f4f1"]
        self.assertEqual(len(white), 2)
        for i in self.floors[1]["items"]:
            if "boxes" not in i or re.search("_(floor|light)_", i["name"]):
                continue
            for ring, z0, _z1 in rooms.copies(i):
                u, v = middle(ring)
                if z0 < self.floors[1]["floor"] + 2.0:  # the lamps hang over it
                    self.assertFalse(1.5 < u < 6.3 and 22.0 < v < 31.0, (i["name"], u, v))


if __name__ == "__main__":
    unittest.main()
