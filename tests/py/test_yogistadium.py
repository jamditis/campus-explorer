"""Yogi Berra Stadium of Montclair State University: what the laser scan of 2017 and photographs
with solved cameras say, checked on the finished faces, and that every part is a closed solid."""

import itertools
import json
import math
import sys
import unittest
from pathlib import Path

SCRIPTED = Path(__file__).resolve().parents[2] / "blender" / "scripted"
sys.path[:0] = [str(Path(__file__).parent), str(SCRIPTED)]

from facade import unseen  # noqa: E402
from solids import (  # noqa: E402
    bounds,
    faces_of,
    islands,
    loose,
    pairs,
    shared_planes,
    volume,
)
from yogistadium import (  # noqa: E402
    boards,
    bullpens,
    dugouts,
    gate,
    houses,
    masts,
    materials,
    net,
    pressbox,
    pylons,
    seats,
    stair,
    yard,
)

FOLDER = SCRIPTED / "yogistadium"
MODULES = {
    m.__name__.split(".")[-1]: m
    for m in (
        gate,
        pylons,
        stair,
        houses,
        pressbox,
        seats,
        dugouts,
        boards,
        masts,
        bullpens,
        net,
        yard,
    )  # fmt: skip
}
PLANS = {
    plan["name"]: (module, plan)
    for name, module in MODULES.items()
    for plan in json.loads((FOLDER / f"{name}.json").read_text())["buildings"]
}
ALL = {(n, label): (a, b) for n, (m, p) in PLANS.items() for label, a, b in m.parts(p)}
STADIUM = json.loads((SCRIPTED / "stadium" / "st_stadium.json").read_text())


def of(name, *keys, label=None):
    """The faces of a building's parts, or of one of them, in its own frame."""
    made = [parts for (n, at), (parts, _) in ALL.items() if n == name and label in (None, at)]
    return [ring for parts in made for ring in faces_of(parts, *keys)]


def world(name, *keys, label=None):
    """The same faces in the model's frame."""
    f = PLANS[name][1]["frame"]
    (x, y), (e, n) = f["origin"], f["toward"]
    return [[(x + s * e - u * n, y + s * n + u * e, z) for s, u, z in ring]
            for ring in of(name, *keys, label=label)]  # fmt: skip


def over(p, q, n):
    """The bounds of two faces along the two axes that their common plane runs along most."""
    k = max(range(3), key=lambda c: abs(n[c]))
    return [pair for i, pair in enumerate(zip(bounds([p]), bounds([q]), strict=True)) if i != k]


class Solids(unittest.TestCase):
    def test_every_part_closes(self):
        for key, (made, _) in ALL.items():
            with self.subTest(key):
                self.assertEqual(loose(faces_of(made))[:3], [])

    def test_every_solid_looks_out(self):
        for key, (made, _) in ALL.items():
            if key[0].startswith("Seats"):  # one chair is like the next: the first row of each
                made = [(material, faces[:900]) for material, faces in made]
            for piece in islands(faces_of(made)):
                if key[0].startswith("Seats") and loose(piece):
                    continue  # the last one, cut
                near = bounds(piece)
                with self.subTest((key, near)):
                    self.assertGreater(volume(piece, tuple(b[0] for b in near)), 0)

    def test_no_two_colours_share_a_plane(self):
        """Tubes and bars of one colour run into each other at their joints; that does not show, and
        nor do undersides and strips narrower than 4 cm."""
        for name in PLANS:
            if name.startswith("Seats"):
                continue
            colour = {
                id(ring): key.split()[-1]
                for (n, _), (made, _) in ALL.items()
                if n == name
                for key, faces in made
                for ring in faces
            }
            seen = of(name)
            for (p, n, _), (q, m, _) in pairs(seen):
                if colour[id(p)] == colour[id(q)] or math.dist(n, m) > 0.03 or n[2] < -0.9:
                    continue
                if all(min(a[1], b[1]) - max(a[0], b[0]) > 0.04 for a, b in over(p, q, n)):
                    with self.subTest((name, colour[id(p)], colour[id(q)])):
                        self.assertEqual(shared_planes([p, q], seen), [])

    def test_the_materials_are_those_in_use(self):
        used = {k.split()[-1] for made, _ in ALL.values() for k, faces in made if faces}
        used |= {rod[0] for _, rods in ALL.values() for rod in rods}
        self.assertEqual(used, set(materials.MATERIALS))

    def test_the_names_are_short_enough_for_blender(self):
        for name, label in ALL:
            self.assertLessEqual(len(f"SW_Yogi_Stadium_{name}{label}_0_5"), 63)

    def test_the_stadium_stays_light(self):
        rods = sum(20 for _, r in ALL.values() for _ in r)
        faces = sum(len(f) - 2 for made, _ in ALL.values() for f in faces_of(made))
        self.assertLess(faces + rods, 150000)

    def test_each_unseen_zone_becomes_an_object_that_says_so(self):
        for name, (module, plan) in PLANS.items():
            parts, zones = module.parts(plan), plan.get("unseen", [])
            with self.subTest(name):
                apart = unseen.apart(parts, zones)
                labels = {label for label, _, _ in apart}
                self.assertLessEqual({f"_{z['name']}_UNVERIFIED" for z in zones}, labels)
                before, after = (
                    sorted(str(f) for _, pieces, rods in p for f in [*faces_of(pieces), *rods])
                    for p in (parts, apart)
                )
                self.assertEqual(before, after)
                for label in labels:
                    self.assertLessEqual(len(f"SW_Yogi_Stadium_{name}{label}_0_5"), 63)

    def test_what_no_photograph_shows_says_so_in_its_name(self):
        hidden = {key for key in ALL if key[1].endswith("_UNVERIFIED")}
        pens = {(name, "_UNVERIFIED") for name in ("Bullpen_LCF", "Bullpen_RCF", "Shed_CF")}
        self.assertEqual(
            hidden,
            {
                *pens,
                ("Stair", "_curbs_UNVERIFIED"),
                ("Backstop", "_west_UNVERIFIED"),
                ("Terrace", "_west_UNVERIFIED"),
            },
        )

    def test_what_stands_on_the_ground_reaches_into_it(self):
        """The levels of the ground beside each thing in the scan of 2017, 0.2 m to spare."""
        for name, ground in (
            ("Entrance", 118.6), ("Tickets", 115.5), ("Dugout_3B", 109.6),
            ("Dugout_1B", 109.6), ("Scoreboard", 108.75), ("Long_Board", 108.75),
            ("Batters_Eye", 108.7), ("Mast_Home_3B", 112.2), ("Mast_Home_1B", 119.6),
            ("Mast_3B", 112.9), ("Mast_LF", 108.8), ("Mast_LCF", 108.7), ("Mast_RCF", 108.8),
            ("Mast_RF", 109.2), ("Bullpen_LCF", 108.7), ("Bullpen_RCF", 108.9),
        ):  # fmt: skip
            with self.subTest(name):
                self.assertLess(bounds(of(name))[2][0], ground - 0.03)


class Stair(unittest.TestCase):
    """The way from the gate down to the concourse, in the gate's frame (u into the stadium)."""

    def test_twenty_six_risers_from_the_gate_to_the_concourse(self):
        flat = [f for f in of("Stair", "step") if len({round(p[2], 4) for p in f}) == 1]
        top = [f for f in flat if bounds([f])[0][1] - bounds([f])[0][0] > 10]
        levels = sorted({round(f[0][2], 3) for f in top if f[0][2] > 115.5}, reverse=True)
        self.assertAlmostEqual(levels[0], 119.79, delta=0.17)
        steps = [a - b for a, b in zip(levels, levels[1:], strict=False)]
        for step in steps:
            self.assertAlmostEqual(step, 0.1635, delta=0.002)
        self.assertEqual(round((119.79 - 115.54) / 0.1635), 26)

    def test_a_walker_steps_from_the_last_tread_onto_the_concourse(self):
        """The concourse is level at 115.54 m (LiDAR of 2017), one riser under the last tread."""
        floor = next(s for s in STADIUM["surfaces"] if s["name"] == "ST_yogi_concourse_floor")
        self.assertEqual(floor["level"], 115.54)
        for (x0, y0), (x1, y1) in zip(
            floor["ring"], [*floor["ring"][1:], floor["ring"][0]], strict=False
        ):
            for stand in STADIUM["stands"]:  # no tongue of it runs in between the stands
                mid = ((x0 + x1) / 2, (y0 + y1) / 2)
                if stand["walk"][1] > 113.0:  # the upper steps beside the press box
                    continue
                front = min(math.dist(mid, q) for q in stand["front"])
                self.assertGreater(front, 7.0, stand["name"])
        last = PLANS["Stair"][1]["head"][1] - 25 * PLANS["Stair"][1]["rise"]
        self.assertAlmostEqual(last - floor["level"], PLANS["Stair"][1]["rise"], delta=0.01)

    def test_the_outline_is_the_grounds_opening(self):
        s, u, _ = bounds(world("Stair", "step"))
        hole = next(q for q in STADIUM["surfaces"] if q["name"] == "ST_yogi_entry_steps")
        self.assertTrue(hole["opening"])
        for got, k in ((s, 0), (u, 1)):
            want = [p[k] for p in hole["ring"]]
            self.assertAlmostEqual(got[0], min(want), delta=0.06)
            self.assertAlmostEqual(got[1], max(want), delta=0.06)


class Gate(unittest.TestCase):
    """Edges read in the photograph from the forecourt (3 cm), in the gate's frame."""

    def test_the_outline_of_the_sign_crosses_itself_nowhere(self):
        """A fold in it shows a face from behind under the board."""
        ring = PLANS["Gate"][1]["sign"]["body"]
        edges = list(zip(ring, ring[1:] + ring[:1], strict=True))

        def side(a, b, c):
            return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])

        for (a, b), (c, d) in itertools.combinations(edges, 2):
            across = side(a, b, c) * side(a, b, d) < 0 and side(c, d, a) * side(c, d, b) < 0
            self.assertFalse(across, (a, c))

    def test_the_middle_gate_opens_for_a_walker(self):
        """Two leaves that turn a quarter into the stadium, over the level landing."""
        from facade import swings

        plan = PLANS["Entrance"][1]
        landing = next(q for q in STADIUM["surfaces"] if q["name"] == "ST_yogi_entry_landing")
        self.assertEqual(plan["gate"]["sill"], landing["level"])
        clear = 0.0
        for name, (hinge, free) in pylons.doors(plan).items():
            self.assertIn(("Entrance", name), ALL)
            door = swings.swing("gate", "stadium", hinge, free, (0.0, 1.0), 119.79, 122.25)
            self.assertEqual(door["open"], 90 if name.endswith("W") else -90)
            self.assertEqual(door["facing"], 180.0)
            long = math.dist(hinge, free)
            self.assertLess(hinge[1] + long, PLANS["Stair"][1]["head"][0])
            clear += long
        self.assertGreater(clear, 4.5)

    def test_asphalt_from_the_road_to_the_gate_and_the_ticket_windows(self):
        """Photograph from the forecourt; lawn lay there."""
        import geom

        court = next(q for q in STADIUM["surfaces"] if q["name"] == "ST_yogi_forecourt")
        self.assertEqual(court["kind"], "asphalt")
        for x, y in ((194.3, 901.0), (187.0, 901.0), (166.0, 899.0), (195.0, 892.0)):
            with self.subTest((x, y)):
                self.assertTrue(geom.inside(court["ring"], x, y))

    def test_the_truss_and_its_posts(self):
        frame = bounds(of("Gate", label="_frame"))
        self.assertAlmostEqual(frame[2][1], 129.07, delta=0.05)
        self.assertAlmostEqual(frame[0][0], -frame[0][1], delta=0.02)
        self.assertAlmostEqual(frame[0][1], 3.697 + 0.098, delta=0.06)

    def test_the_round_sign(self):
        ball = [f for f in of("Gate", label="_sign") if bounds([f])[2][0] > 125.7]
        s, _, z = bounds(ball)
        self.assertAlmostEqual((s[0] + s[1]) / 2, -0.07, delta=0.05)
        self.assertAlmostEqual(z[1], 126.70, delta=0.08)

    def test_the_pylons(self):
        self.assertAlmostEqual(bounds(of("Entrance", label="_pylons"))[2][1], 123.175, delta=0.05)


class Yard(unittest.TestCase):
    def test_the_lanterns_leave_the_aisles_open(self):
        """They stand at the ends of the rails behind the upper tier, on the level concourse."""
        _, plan = PLANS["Concourse"]
        x0, y0 = plan["frame"]["origin"]
        ends = []
        for name in (n for n in PLANS if n.startswith("Seats")):
            (x, y), (e, n) = PLANS[name][1]["frame"].values()
            for rail in PLANS[name][1]["rails_back"]:
                ends += [(x + s * e - u * n, y + s * n + u * e) for s, u, _ in rail]
        self.assertEqual(len(plan["lanterns"]), 11)
        for s, u in plan["lanterns"]:
            with self.subTest((s, u)):
                self.assertLess(min(math.dist((x0 + s, y0 + u), q) for q in ends), 0.45)
        self.assertAlmostEqual(bounds(of("Concourse", "lens"))[2][0], 115.54 + 2.28, delta=0.01)

    def test_the_terrace_lies_inside_its_fence_and_rail(self):
        deck = next(s for s in STADIUM["surfaces"] if s["name"] == "ST_yogi_picnic_deck")
        fence, rail = (bounds(world("Terrace", key)) for key in ("white", "black"))
        ring = bounds([[(*q, deck["level"]) for q in deck["ring"]]])
        self.assertLess(fence[0][0], ring[0][0])  # in the west
        self.assertLess(fence[1][0], ring[1][0])  # in the south
        self.assertAlmostEqual(rail[0][1], ring[0][1], delta=0.1)  # up to the cross aisle
        self.assertAlmostEqual(rail[2][0], deck["level"] - 0.05, delta=0.01)


class Houses(unittest.TestCase):
    def test_the_ticket_block_and_its_wing(self):
        """Walls in the drone photograph and the scan (5 cm); the red coping stands out 5 cm."""
        block = bounds(world("Tickets", "coping", label=""))
        for got, want in zip(
            (*block[0], *block[1], block[2][1]), (159.47, 173.22, 899.51, 913.09, 125.77),
            strict=True,
        ):  # fmt: skip
            self.assertAlmostEqual(got, want, delta=0.12)
        wing = bounds(world("Tickets", "coping", label="_Wing"))
        self.assertAlmostEqual(wing[0][0], 122.95, delta=0.15)
        self.assertAlmostEqual(wing[1][1], 932.05, delta=0.15)

    def test_sixteen_lites_in_the_press_box(self):
        glass = [f for f in world("Press_Box", "glass", label="") if len(f) == 4]
        front = [f for f in glass if bounds([f])[1][1] - bounds([f])[1][0] < 0.01]
        spans = {bounds([f])[0] for f in front if bounds([f])[1][0] > 924.5}
        self.assertEqual(len(spans), 16)
        z = bounds(front)[2]
        self.assertAlmostEqual(z[0], 116.70, delta=0.08)
        self.assertAlmostEqual(z[1], 118.03, delta=0.08)


class Field(unittest.TestCase):
    def test_the_steps_beside_the_press_box_reach_its_walls(self):
        """The rows before it end under its front, and the aisle goes on up to its east wall: a
        slope of the concourse's concrete hung there."""
        import geom

        box = PLANS["Press_Box"][1]["ring"]
        stands = {s["name"]: s for s in STADIUM["stands"]}
        home = stands["ST_yogi_stand_home"]["ring"]
        wedge = stands["ST_yogi_stand_home_E_wedge"]["ring"]
        self.assertLess(home[2][1], min(y for _, y in box[2:]))
        for corner in (wedge[0], wedge[3]):
            self.assertTrue(geom.inside(box, *corner), corner)
        aisle = stands["ST_yogi_stand_home_E_aisle_H"]["ring"]
        self.assertLess(math.dist(wedge[2], aisle[3]), 0.01)

    def test_the_seats_stand_on_their_steps(self):
        """The steps are the area stadium's; a row's level is that of the tread under it."""
        import stand

        treads = []
        for s in STADIUM["stands"]:
            (x0, y0), (x1, y1) = s["front"]
            long = math.dist((x0, y0), (x1, y1))
            off = [abs((x - x0) * (y1 - y0) - (y - y0) * (x1 - x0)) for x, y in s["ring"]]
            far = s["ring"][off.index(max(off))]
            side = (x1 - x0) * (far[1] - y0) - (y1 - y0) * (far[0] - x0)
            sign = math.copysign(1.0, side)
            depth = abs(side) / long
            flats = stand.bowl_profile(
                s["walk"], s["tiers"], s["aisles"], s["back"], depth - s.get("inset", 0.0)
            )
            axis = ((x1 - x0) / long, (y1 - y0) / long)
            treads.append(((x0, y0), axis, sign, long, s.get("inset", 0.0), flats))

        def level(x, y):
            out = []
            for (x0, y0), (e, n), sign, _, inset, flats in treads:
                v = ((y - y0) * e - (x - x0) * n) * sign - inset
                out += [round(f["level"], 3) for f in flats if f["v"][0] < v < f["v"][1]]
            return out

        for name, (_, plan) in PLANS.items():
            if not name.startswith("Seats"):
                continue
            (x, y), (e, n) = plan["frame"]["origin"], plan["frame"]["toward"]
            rows = [r for kind in ("chairs", "benches", "benches_red") for r in plan[kind]]
            for s0, s1, back, z in rows:
                s, u = (s0 + s1) / 2, back - 0.3
                under = level(x + s * e - u * n, y + s * n + u * e)
                near = min(abs(q - z) for q in under)
                with self.subTest((name, back, z)):
                    self.assertLess(near, 0.004)

    def test_the_seats_lie_behind_the_wall_and_off_the_field(self):
        turf = next(s for s in STADIUM["surfaces"] if s["name"] == "ST_yogi_field_turf")["ring"]

        def inside(x, y):
            hit = False
            for (x0, y0), (x1, y1) in zip(turf, turf[1:] + turf[:1], strict=True):
                if (y0 > y) != (y1 > y) and x < x0 + (y - y0) / (y1 - y0) * (x1 - x0):
                    hit = not hit
            return hit

        for name in (n for n in PLANS if n.startswith("Seats")):
            with self.subTest(name):
                self.assertFalse(any(inside(*f[0][:2]) for f in world(name, "chair")))

    def test_the_benches_have_backs(self):
        """Painted boards over the planks, not the risers behind them (photographs of 2024)."""
        z = bounds(of("Seats_3B", "crimson"))[2]
        first = min(row[3] for row in PLANS["Seats_3B"][1]["benches_red"])
        self.assertAlmostEqual(z[0], first + 0.5, delta=0.01)

    def test_the_dugout_roofs(self):
        for name, front, back, z in (
            ("Dugout_3B", -0.95, 1.0, 111.84), ("Dugout_1B", -0.2, 1.75, 111.88),
        ):  # fmt: skip
            with self.subTest(name):
                s, u, top = bounds(of(name, label=""))
                self.assertAlmostEqual(s[1] - s[0], 16.9, delta=0.2)
                self.assertAlmostEqual(u[0], front, delta=0.05)
                self.assertAlmostEqual(u[1], back, delta=0.05)
                self.assertAlmostEqual(top[1], z, delta=0.1)

    def test_the_net_hangs_without_posts(self):
        """The rope in the photograph from the stands of 2024 and in the one from the field."""
        top = {
            round(x, 1): z for ring in world("Backstop", "net") for x, _, z in ring if z > 112
        }  # fmt: skip
        self.assertAlmostEqual(top[170.9], 118.45, delta=0.1)
        self.assertAlmostEqual(top[178.7], 118.2, delta=0.1)
        self.assertAlmostEqual(min(z for x, z in top.items() if x > 189), 112.8, delta=0.1)
        rods = [r for (n, _), (_, rods) in ALL.items() if n == "Backstop" for r in rods]
        self.assertTrue(all(radius < 0.02 for _, radius, _, _ in rods))
        self.assertFalse([f["name"] for f in STADIUM["fences"] if "yogi_backstop" in f["name"]])

    def test_no_tree_stands_where_a_mast_does(self):
        """The masts are peaks of the LiDAR canopy too, and the tool that finds trees took five."""
        trees = json.loads((SCRIPTED / "stadium" / "st_trees.json").read_text())["points"]
        for name in (n for n in PLANS if n.startswith("Mast_")):
            mast = PLANS[name][1]["frame"]["origin"]
            with self.subTest(name):
                self.assertGreater(min(math.dist(mast, q["at"]) for q in trees), 5.0)

    def test_the_boards(self):
        s, _, z = bounds(of("Scoreboard", "red_post"))
        self.assertAlmostEqual(z[1], 120.1, delta=0.02)
        self.assertAlmostEqual(s[1] - s[0], 13.3, delta=0.05)
        s, _, z = bounds(of("Long_Board"))
        self.assertAlmostEqual(s[0], -25.77, delta=0.05)  # 2024, from the stands
        self.assertAlmostEqual(s[1], -7.2, delta=0.05)
        self.assertAlmostEqual(z[1], 113.9, delta=0.02)
        eye = bounds(world("Batters_Eye", "eye"))
        for got, want in zip((*eye[0], eye[2][1]), (145.1, 172.8, 114.4), strict=True):
            self.assertAlmostEqual(got, want, delta=0.02)

    def test_the_highest_lamps_of_the_masts(self):
        """The tops of the scan less the frame over the lamps; behind home the photograph from the
        outfield (0.1 m), because a rod stands up to 0.9 m higher there."""
        for name, top, lamps in (
            ("Home_3B", 143.7, 24), ("Home_1B", 144.5, 24), ("3B", 141.65, 19), ("LF", 141.05, 19),
            ("LCF", 141.15, 19), ("RCF", 141.15, 19), ("RF", 141.25, 19),
        ):  # fmt: skip
            with self.subTest(name):
                self.assertAlmostEqual(bounds(of(f"Mast_{name}", "flood"))[2][1], top, delta=0.25)
                self.assertEqual(len(islands(of(f"Mast_{name}", "flood"))), lamps)

    def test_stripes_of_five_yards_from_the_track_to_the_infield(self):
        stripes = [m for m in STADIUM["markings"] if m["name"].startswith("ST_yogi_stripe_")]
        for m in stripes:
            xs = [p[0] for p in m["ring"]]
            self.assertLessEqual(max(xs) - min(xs), 4.571)
            self.assertAlmostEqual((min(xs) - 149.7 + 4.57) % 9.14, 4.57, delta=4.0)
        self.assertGreater(len(stripes), 12)


if __name__ == "__main__":
    unittest.main()
