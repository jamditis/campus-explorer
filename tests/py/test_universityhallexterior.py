"""University Hall from outside: what the airborne scan (2023) and the photographs with solved
cameras say, checked on the finished faces; and that every part closes."""

import json
import math
import re
import sys
import unittest
from itertools import combinations
from pathlib import Path

SCRIPTED = Path(__file__).resolve().parents[2] / "blender" / "scripted"
sys.path[:0] = [str(Path(__file__).parent), str(SCRIPTED)]

import geom  # noqa: E402
import supersede  # noqa: E402
from facade import unseen  # noqa: E402
from facade.lines import frame  # noqa: E402
from solids import (  # noqa: E402
    bounds,
    faces_of,
    islands,
    loose,
    middle,
    plane,
    shared_planes,
    volume,
)
from universityhallexterior import eaves, materials  # noqa: E402
from universityhallexterior.parts import PARTS  # noqa: E402

FOLDER = SCRIPTED / "universityhallexterior"
PLANS = {n: json.loads((FOLDER / f"{n}.json").read_text())["buildings"][0] for n in PARTS}
ALL = {(n, label): (a, b) for n, m in PARTS.items() for label, a, b in m.parts(PLANS[n])}
VOLUME = json.loads((FOLDER / "footprint.json").read_text())["supersede"]["volumes"][0]


def turn(a, b, c):
    """Above zero when c lies to the left of the way from a to b."""
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def of(name, label, key=None):
    return [f for k, faces in ALL[name, label][0] if key in (None, k) for f in faces]


class Solids(unittest.TestCase):
    def test_every_part_closes_and_looks_out(self):
        for key, (parts, _) in ALL.items():
            with self.subTest(key):
                self.assertEqual(loose(faces_of(parts))[:3], [])
                for piece in islands(faces_of(parts)):
                    self.assertGreater(volume(piece, middle(piece)), 0, bounds(piece))

    def test_no_two_faces_in_view_share_a_plane(self):
        """Leaves out the round faces, of which none is flat, and what lies under the ground."""
        whole = [f for parts, _ in ALL.values() for f in faces_of(parts)]
        flat = [
            shrunk(f)
            for parts, _ in ALL.values()
            for k, faces in parts
            for f in faces
            if not k.startswith("round") and max(p[2] for p in f) > 135.0
        ]
        self.assertEqual(shared_planes(flat, whole)[:20], [])

    def test_no_face_folds_over_itself(self):
        """Where a moulding runs round a block that is narrower than twice its depth, the inner
        edges of its ends cross, and a piece of them would be seen from behind."""
        for key, (parts, _) in ALL.items():
            for f in faces_of(parts):
                if len(f) < 4:
                    continue
                n, _ = plane(f)
                i, j = ((1, 2), (2, 0), (0, 1))[max(range(3), key=lambda k: abs(n[k]))]
                flat = [(p[i], p[j]) for p in f]
                sides = list(zip(flat, [*flat[1:], flat[0]], strict=True))
                for (a, b), (c, d) in combinations(sides, 2):
                    if len({a, b, c, d}) == 4:
                        apart = turn(a, b, c) * turn(a, b, d), turn(c, d, a) * turn(c, d, b)
                        self.assertFalse(max(apart) < -1e-12, (key, f[:4]))

    def test_the_materials_are_those_in_use(self):
        used = {k.removeprefix("round ") for parts, _ in ALL.values() for k, f in parts if f}
        self.assertEqual(used, set(materials.MATERIALS))

    def test_no_profile_of_an_eave_folds_over_itself(self):
        """Two of its edges that cross would turn a strip of the gutter inside out."""
        styles = json.loads((FOLDER / "styles.json").read_text())["styles"]
        for name, eave in styles["eaves"].items():
            for ring in (ring for some in eaves.profiles(eave, 0.0).values() for ring in some):
                sides = list(zip(ring, [*ring[1:], ring[0]], strict=True))
                for (a, b), (c, d) in combinations(sides, 2):
                    crossed = (
                        turn(a, b, c) * turn(a, b, d) < 0 and turn(c, d, a) * turn(c, d, b) < 0
                    )
                    self.assertFalse(crossed, (name, a, b, c, d))

    def test_the_names_are_short_enough_for_blender(self):
        for name, label in ALL:
            self.assertLessEqual(len(f"SW_University_Hall_{name}{label}"), 63)

    def test_the_building_stays_light(self):
        """About 150,000 triangles were planned; the largest building of the campus takes 167,000 in
        Blender, which joins flat neighbours that are still counted one by one here."""
        rings = [f for parts, _ in ALL.values() for f in faces_of(parts)]
        self.assertLess(sum(len(r) - 2 for r in rings), 176_000)

    def test_what_no_photograph_shows_says_so_in_its_name(self):
        labels = [
            name + label
            for name, module in PARTS.items()
            for label, *_ in unseen.apart(module.parts(PLANS[name]), PLANS[name].get("unseen", []))
        ]
        hidden = {label for label in labels if label.endswith("_UNVERIFIED")}
        self.assertEqual(
            hidden,
            {
                "belfry_steel_UNVERIFIED",
                "arcade_arch_UNVERIFIED",
                "arcade_end_window_UNVERIFIED",
                "arcade_lantern_UNVERIFIED",
                "gables_doors_UNVERIFIED",
                "gables_door_leaves_UNVERIFIED",
                "gables_column_feet_UNVERIFIED",
                "gables_base_UNVERIFIED",
                "gables_stops_UNVERIFIED",
                "entrance_door_pulls_UNVERIFIED",
                "upper_south_windows_UNVERIFIED",
                "upper_north_arches_UNVERIFIED",
                "upper_court_foot_UNVERIFIED",
                "west_north_wall_UNVERIFIED",
                "west_low_windows_UNVERIFIED",
                "west_foot_UNVERIFIED",
                "west_projection_UNVERIFIED",
                "wings_court_windows_UNVERIFIED",
                "court_east_windows_UNVERIFIED",
                "court_strip_windows_UNVERIFIED",
                "court_terrace_windows_UNVERIFIED",
            },
        )
        for plan in PLANS.values():
            self.assertTrue(plan["evidence"] and plan["unverified"])


class Tower(unittest.TestCase):
    def test_the_walls_stand_where_the_scan_has_them(self):
        s, u, _ = bounds(of("tower", "_shaft", "wall"))
        self.assertAlmostEqual(sum(s) / 2, 32.05, delta=0.03)
        self.assertAlmostEqual(sum(u) / 2, 31.0, delta=0.03)
        for a, b in (s, u):
            self.assertAlmostEqual(b - a, 11.94, delta=0.3)  # with the raised parts

    def test_the_cornice_and_the_finial_have_the_measured_heights(self):
        self.assertAlmostEqual(bounds(of("tower", "_cornice"))[2][1], 179.2, delta=0.05)
        top = max(bounds(faces_of(p))[2][1] for (n, _), (p, _) in ALL.items() if n == "belfry")
        self.assertAlmostEqual(top, 190.28, delta=0.15)

    def test_the_recesses_have_round_edges(self):
        """Five faces to each quarter round, shaded as one; the splays of the windows stay flat."""
        self.assertEqual(len(of("tower", "_shaft", "round wall")), 3 * 2 * 5 * 7)  # seven storeys
        for way in of("tower", "_shaft", "round wall"):
            s, u, _ = bounds([way])
            near = min(abs(abs(v - c) - 5.85) for v, c in ((s[0], 32.05), (u[0], 31.0)))
            self.assertLess(near, 0.3)
            self.assertLess(max(s[1] - s[0], u[1] - u[0]), 0.1)

    def test_the_base_is_that_of_the_entrance_beside_it_and_follows_the_recesses(self):
        """Read in 040914_9312 and mcx_2019_12_IMG_3397: the cap from 140.95 to 141.17, and a step
        back where the tall recess of each face begins."""
        cap = of("entrance", "_base", "trim")
        self.assertAlmostEqual(bounds(cap)[2][1], 141.17, delta=0.03)
        for k, places in (
            (1, ((27.2, 38.02), (31.0, 37.75), (35.5, 38.02))),
            (0, ((36.0, 36.97), (32.0, 36.7), (29.0, 36.97))),
        ):
            for at, wall in places:
                past = [f for f in cap if min(p[k] for p in f) < at < max(p[k] for p in f)]
                out = max(p[1 - k] for f in past for p in f)
                self.assertAlmostEqual(out, wall + 0.2, delta=0.02, msg=at)

    def test_each_clock_hangs_on_the_floor_of_a_sunk_panel(self):
        """The hands and faces are the area clocks'; their middle lies on the panel's floor."""
        clocks = json.loads((SCRIPTED / "clocks" / "footprint.json").read_text())["buildings"]
        line, plan = frame(PLANS["tower"]), PLANS["tower"]
        (s, u), half = plan["centre"], plan["half"] - plan["clock"]["deep"]
        places = {"north": (s, u + half), "east": (s + half, u), "south": (s, u - half)}
        turn = math.degrees(math.atan2(plan["frame"]["toward"][1], plan["frame"]["toward"][0]))
        for side, about in (("north", 0), ("east", 90), ("south", 180)):
            clock = next(c for c in clocks if c["name"] == "uh_" + side)
            for a, b in zip(clock["centre"], line(*places[side], 175.1), strict=True):
                self.assertAlmostEqual(a, b, delta=0.01)
            self.assertAlmostEqual(clock["facing"], about - turn, delta=0.05)
            self.assertLess(clock["radius"], plan["clock"]["inner"])


def shrunk(ring, by=0.002):
    """A face drawn in a little on all sides, so that no sample of the plane check falls on the
    edge that two faces of one plane share, where it would count for both."""
    n, _ = plane(ring)
    out = []
    for p, q, r in zip([ring[-1], *ring[:-1]], ring, [*ring[1:], ring[0]], strict=True):
        a, b = (_inward(n, x, y) for x, y in ((p, q), (q, r)))
        over = max(0.1, 1 + sum(x * y for x, y in zip(a, b, strict=True)))
        out.append(tuple(c + by * (x + y) / over for c, x, y in zip(q, a, b, strict=True)))
    return out


def _inward(n, p, q):
    """The unit vector in a face with the normal `n` that leads square off its edge into it."""
    e = [(b - a) / math.dist(p, q) for a, b in zip(p, q, strict=True)]
    return n[1] * e[2] - n[2] * e[1], n[2] * e[0] - n[0] * e[2], n[0] * e[1] - n[1] * e[0]


def panes(name, label, key="glass"):
    """The middles of the panes of a part."""
    return [middle([f]) for f in of(name, label, key)]


def apart(name):
    """The panes of the parts of a plan as the build names them: what no photograph shows is taken
    out of its part. {label: middles}."""
    made = [(label, *held) for (n, label), held in ALL.items() if n == name]
    out = {}
    for label, parts, *_ in unseen.apart(made, PLANS[name]["unseen"]):
        out[label] = [middle([f]) for k, faces in parts if k == "glass" for f in faces]
    return out


class Belfry(unittest.TestCase):
    def test_the_soffit_closes_the_eave_behind_its_board(self):
        """In 111119_6615 no gap shows between the two, and the soffit reaches the slanted piers."""
        plan, soffit = PLANS["belfry"], of("belfry", "_roof", "soffit")
        (s, u), roof = plan["centre"], plan["roof"]
        board = min(p[2] for f in of("belfry", "_roof", "frame") for p in f)
        low = min(p[2] for f in soffit for p in f)
        self.assertGreater(low, board)
        self.assertLess(low, board + 0.05)
        out = roof["half"] - 0.2
        under = [[p[:2] for p in f] for f in soffit if max(p[2] for p in f) < low + 1e-6]
        for x, y in ((3.9, 3.9), (3.75, 3.6), (4.5, 0.3), (-3.9, 3.7), (-out, -out)):
            held = [ring for ring in under if geom.inside(ring, s + x, u + y)]
            self.assertEqual(len(held), 1, (x, y))

    def test_a_beam_end_stands_out_over_each_bracket(self):
        s, u, z = bounds(of("belfry", "_brackets"))
        self.assertAlmostEqual(s[1] - s[0], 2 * (4.0 + 0.74), delta=0.01)
        self.assertAlmostEqual(z[0], 184.4, delta=0.01)


class Wings(unittest.TestCase):
    def test_the_roofs_have_the_heights_of_the_scan(self):
        """The scan's median height within 35 cm of a place."""
        tops = [f for f in of("wings", "_roofs", "tile") if len(f) > 3]
        for place, z in (
            ((-20.0, -34.5), 158.31), ((-18.3, -10.0), 161.12), ((5.0, -25.0), 158.32),
            ((-12.2, -10.5), 158.7), ((29.9, -30.4), 159.62), ((29.9, -35.6), 160.47),
            ((24.6, -39.8), 158.25), ((-21.2, -38.7), 156.56), ((22.4, 4.1), 159.92),
        ):  # fmt: skip
            self.assertAlmostEqual(over(tops, *place), z, delta=0.12, msg=place)

    def test_every_window_seen_in_the_photographs_is_there(self):
        """One sheet of glass to a window behind its bars; the tall ones of the lowest storey on the
        west are counted apart."""
        west = [p for p in panes("wings", "_west_wall") if p[0] < -25]
        south = [p for p in panes("wings", "_west_wall") if p[1] < -43.5]
        self.assertEqual(len(west), 26 + 4)
        self.assertEqual(len(south), 5 + 3 + 5)
        self.assertEqual(len([p for p in panes("wings", "_top_storey") if p[1] < -34]), 13)
        self.assertEqual(len([p for p in panes("wings", "_top_storey") if p[0] > 33]), 12)
        self.assertEqual(len([p for p in panes("wings", "_top_storey") if p[0] < -25]), 11)
        self.assertEqual(len([p for p in panes("wings", "_south_wall") if p[1] < -36]), 24)


class Arcade(unittest.TestCase):
    MIDDLE, RADIUS = (4.79, -21.49), 24.2

    def test_the_bow_lies_under_the_cap_that_the_scan_shows(self):
        """Three places on the outer edge of the cap round the terrace, and its height."""
        cap = [p for f in of("arcade", "_bow", "weathered") for p in f]
        round_ = [p for p in cap if p[1] < -40.4]
        self.assertAlmostEqual(
            max(math.dist(p[:2], self.MIDDLE) for p in round_), 24.57, delta=0.03
        )
        self.assertAlmostEqual(max(p[2] for p in cap), 146.04, delta=0.03)

    def test_the_arches_stand_where_the_photographs_show_them(self):
        """The bearings of three arches and four lanterns round the middle of the bow."""

        def bearing(p):
            return math.degrees(math.atan2(p[0] - self.MIDDLE[0], self.MIDDLE[1] - p[1]))

        glass = sorted(bearing(p) for p in panes("arcade", "_bow") if p[1] < -40.2)
        for want in (-29.35, -13.9, 1.35):
            one = [b for b in glass if abs(b - want) < 6]
            self.assertAlmostEqual((one[0] + one[-1]) / 2, want, delta=0.2)
        self.assertEqual(len(glass) % 5, 0)
        lamps = {round(bearing(middle([f])), 0) for f in of("arcade", "_lanterns") if f[0][0] < 34}
        for want in (-21.68, -6.35, 8.63, 23.75):
            self.assertTrue(any(abs(want - b) < 1 for b in lamps), want)

    def test_the_east_front_has_its_windows_and_arches(self):
        east = panes("arcade", "_east_wall")
        self.assertEqual(len([p for p in east if p[2] > 146.0 and p[1] > -25]), 20)
        self.assertEqual(len([p for p in east if p[1] < -25]), 4 * 3)
        for u in (-15.13, -8.98, -2.84):
            one = [p[1] for p in east if p[2] < 146.0 and abs(p[1] - u) < 2.2]
            self.assertAlmostEqual((min(one) + max(one)) / 2, u, delta=0.01)

    def test_the_posts_of_the_arches_stand_before_their_rails(self):
        """In 100526_32275 the three posts of an arch cast shadows on the rails."""
        frame_ = [p for f in of("arcade", "_east_wall", "frame") for p in f if p[2] < 144.5]
        for u in (-15.13, -8.98, -2.84):
            for off in (-1.0, 0.0, 1.0):
                near = [p[0] for p in frame_ if abs(p[1] - u - off) < 0.08]
                self.assertAlmostEqual(max(near), 34.84 - 0.3 + 0.07, delta=0.005)

    def test_the_base_has_the_heights_read_from_close_by(self):
        """100526_32275 and 040914_9312: the cap of the east wing's base from 141.17 to 141.37."""
        cap = bounds(of("arcade", "_east_base", "trim"))[2]
        self.assertAlmostEqual(cap[0], 141.17, delta=0.03)
        self.assertAlmostEqual(cap[1], 141.37, delta=0.03)


class Gables(unittest.TestCase):
    """The south-east pavilion: two gables alike, on the south and on the east."""

    def test_the_gables_have_the_steps_that_the_photograph_shows(self):
        """Heights read in 080514_5159: shoulders, both ledges, the neck, the ball's top."""
        top = faces_of(ALL["gables", "_gables"][0])
        self.assertAlmostEqual(bounds(top)[2][1], 161.9, delta=0.02)
        coping = [p for f in of("gables", "_walls", "trim") for p in f if p[1] < -42.05]
        for s, z in ((27.3, 158.61), (28.95, 159.8), (30.0, 160.24), (31.14, 160.24)):
            near = [p[2] for p in coping if abs(p[0] - s) < 0.25]
            self.assertAlmostEqual(max(near), z, delta=0.05, msg=s)

    def test_both_gables_have_their_windows(self):
        """The arched window, two quatrefoils, the triple window and the entrance under it."""
        for axis, middle_ in ((0, 30.57), (1, -36.15)):
            glass = [p for p in panes("gables", "_walls") if abs(p[axis] - middle_) < 4]
            glass = [p for p in glass if (p[1] < -41.5 if axis == 0 else p[0] > 35.5)]
            self.assertEqual(len([p for p in glass if p[2] > 154.6]), 2 * 5 + 2 * 5)
            triple = [p for p in glass if 150 < p[2] < 153]
            self.assertEqual(len(triple), 6 * 4)
            self.assertAlmostEqual(sum(p[axis] for p in triple) / 24, middle_, delta=0.01)
            head = [p[2] for p in glass if p[2] < 149]
            self.assertAlmostEqual(max(head), 148.1, delta=0.2)

    def test_the_columns_swell_and_carry_the_entablature(self):
        shafts = [p for f in of("gables", "_portals", "round trim") for p in f if p[1] < -42]
        for z, radius in ((148.81, 0.33), (148.07, 0.4), (147.5, 0.42)):
            at = [math.dist(p[:2], (33.64, -42.66)) for p in shafts if abs(p[2] - z) < 0.005]
            self.assertAlmostEqual(min(at), radius, delta=0.01, msg=z)
        front = [p for f in of("gables", "_portals", "trim") for p in f if 149.7 < p[2] < 149.93]
        self.assertAlmostEqual(min(p[1] for p in front), -43.13, delta=0.02)

    def test_both_entrances_have_doors_under_a_solid_panel(self):
        """The panel shows between the trees in 2j3ZqDc and 101822_8907; the four leaves under it
        are inferred from the main entrance."""
        doors = apart("gables")["_doors_UNVERIFIED"]
        self.assertEqual(len(doors), 2 * 8)
        self.assertTrue(all(140.9 < p[2] < 142.8 for p in doors))
        seen = [p[2] for p in apart("gables")["_walls"]]
        self.assertAlmostEqual(min(seen), (143.76 + 144.24) / 2, delta=0.02)

    def test_the_columns_stand_on_pedestals(self):
        """In 101822_8907 the western edge and the foot of one shows, in 2j3ZqDc the eastern edge
        of the other: 1.26 m wide about the column, as at the main entrance."""
        foot = [p for f in of("gables", "_portals", "trim") for p in f if 139.9 < p[2] < 141.62]
        south = [p for p in foot if p[1] < -42.2]
        self.assertAlmostEqual(min(p[0] for p in south), 26.87, delta=0.05)
        self.assertAlmostEqual(max(p[0] for p in south), 34.27, delta=0.05)
        shaft = [p[2] for f in of("gables", "_portals", "round trim") for p in f]
        self.assertGreater(min(shaft), 141.8)

    def test_the_letters_stand_over_the_triple_window(self):
        s, u, z = bounds(of("gables", "_walls", "iron"))
        self.assertAlmostEqual(s[0], 28.43, delta=0.01)
        self.assertAlmostEqual(s[1], 32.56, delta=0.01)
        self.assertAlmostEqual(z[0], 153.6, delta=0.02)
        self.assertLess(u[1], -42.05)


class Entrance(unittest.TestCase):
    """The north-east pavilion with the main entrance."""

    AXIS, FACE = 18.92, 39.27

    def test_the_gable_has_the_steps_that_the_photograph_shows(self):
        """Coping tops read in 040914_9312: the ledge, both curves; and the finial's tip."""
        top = bounds(faces_of(ALL["entrance", "_gable"][0]))[2][1]
        self.assertAlmostEqual(top, 162.95, delta=0.02)
        coping = [p for f in of("entrance", "_walls", "trim") for p in f if p[2] > 158.6]
        for off, z in ((3.63, 158.88), (2.2, 159.3), (1.27, 160.36)):
            for side in (-1, 1):
                near = [p[2] for p in coping if abs(p[1] - self.AXIS - side * off) < 0.1]
                self.assertAlmostEqual(max(near), z, delta=0.1, msg=side * off)

    def test_the_glazed_entrance_has_its_panes(self):
        """Six columns of ten panes over four leaves with two narrow lights each, and three
        quatrefoils: a big one parted in four and two small ones."""
        glass = [p for p in panes("entrance", "_walls") if p[0] > 38]
        door = [p for p in glass if p[2] < 142.8]
        self.assertEqual(len(door), 8)
        self.assertEqual(len([p for p in glass if 143.6 < p[2] < 150.6]), 6 * 10)
        self.assertEqual(len([p for p in glass if p[2] > 153]), 4 + 4 + 2)
        self.assertAlmostEqual(sum(p[1] for p in glass) / len(glass), self.AXIS, delta=0.02)

    def test_the_closed_building_starts_its_visitor_before_these_doors(self):
        """closed.json puts a walker who would start inside before a door: level with it, clear of
        the portal, and near enough to have the entrance in front of him."""
        door = json.loads((SCRIPTED / "closed.json").read_text())["closed"]["universityhall"][
            "door"
        ]
        leaves = [p for p in panes("entrance", "_walls") if p[0] > 38 and p[2] < 142.8]
        line = frame(PLANS["entrance"])
        x, y = (sum(line(*p)[k] for p in leaves) / len(leaves) for k in (0, 1))
        away = math.dist((x, y), door[:2])
        front = max(p[0] for f in of("entrance", "_portal") for p in f)
        self.assertGreater(away, front - leaves[0][0] + 0.5)
        self.assertLess(away, 6.0)
        self.assertLess(abs(door[1] - y), 1.0)
        foot = min(p[2] for f in of("entrance", "_walls", "frame") for p in f if p[0] > 38)
        self.assertTrue(foot < door[2] < foot + 0.5, foot)

    def test_the_golden_letters_stand_on_the_beam_over_the_doors(self):
        s, u, z = bounds(of("entrance", "_doors", "gold"))
        for got, want in ((u[0], 17.29), (u[1], 20.58), (z[0], 143.1), (z[1], 143.36)):
            self.assertAlmostEqual(got, want, delta=0.03)
        self.assertGreater(s[1], self.FACE - 0.45)

    def test_the_columns_carry_the_entablature_and_its_balls(self):
        portal = ALL["entrance", "_portal"][0]
        stone = [p for what, fs in portal if "trim" in what for f in fs for p in f]
        self.assertAlmostEqual(max(p[2] for p in stone), 153.13, delta=0.02)
        for side in (-1, 1):
            axis = (39.97, self.AXIS + side * 3.63)
            shaft = [math.dist(p[:2], axis) for p in stone if 146 < p[2] < 148]
            self.assertAlmostEqual(min(shaft), 0.42, delta=0.01)

    def test_the_wall_flares_out_at_the_foot_of_both_cut_corners(self):
        """In 062117_3421 the corners are square under a curved stop."""
        wall = [f for f in of("entrance", "_walls", "wall") for p in f if p[2] < 141.3]
        for corner in ((39.27, 12.0), (39.27, 26.0)):
            self.assertTrue(any(math.dist(p[:2], corner) < 0.01 for f in wall for p in f), corner)


class Upper(unittest.TestCase):
    """The high block with the glazed storey, its roof and deck, and both turrets."""

    def test_the_roofs_have_the_heights_of_the_scan(self):
        """The scan's median height within 35 cm of a place: slopes, deck, sunk strip, penthouse
        and both turrets."""
        parts = [p for (n, _), (p, _) in ALL.items() if n == "upper"]
        kinds = ("tile", "roof", "white", "sheet")
        tops = [f for p in parts for k, faces in p if k in kinds for f in faces]
        for place, z in (
            ((10.0, 8.0), 176.74), ((17.0, 5.0), 174.98), ((10.0, 35.0), 174.6),
            ((-10.0, 30.0), 176.76), ((-10.0, 36.0), 174.17), ((8.0, 28.0), 177.47),
            ((3.0, 18.0), 177.97), ((-14.0, 19.0), 178.04), ((-14.0, 12.8), 174.01),
            ((-23.0, 3.0), 180.65), ((-24.0, 7.0), 180.18), ((-20.0, 6.0), 180.0),
            ((-20.0, 29.0), 180.07),
        ):  # fmt: skip
            self.assertAlmostEqual(over(tops, *place), z, delta=0.15, msg=place)

    def test_the_south_corner_has_the_heights_read_in_5159(self):
        """Sill band, glass and eave of the glazed storey, and the piers at the corner."""
        glass = [p for f in of("upper", "_glazed_storey", "glass") for p in f]
        self.assertAlmostEqual(min(p[2] for p in glass), 168.4, delta=0.02)
        self.assertAlmostEqual(max(p[2] for p in glass), 171.65, delta=0.02)
        sill = [p for f in of("upper", "_walls", "trim") for p in f if p[2] > 167.8]
        self.assertAlmostEqual(max(p[2] for p in sill), 168.16, delta=0.02)
        pier = [p for f in of("upper", "_glazed_storey", "wall") for p in f if p[1] < 0.9]
        self.assertAlmostEqual(max(p[0] for p in pier), 19.5, delta=0.02)

    def test_the_block_has_its_windows(self):
        """On the south two single windows and three groups of three to a row, on the north six
        groups of three; three on the east, two on the set-back and three beside the tower."""
        glass = panes("upper", "_walls")
        rows = {
            "south": [p for p in glass if p[1] < 0.3 and p[0] < 19.4],
            "north": [p for p in glass if p[1] > 37.5],
            "east": [p for p in glass if abs(p[0] - 19.4) < 0.3 and p[1] > 0.4],
            "set-back": [p for p in glass if abs(p[1] - 13.8) < 0.3 and p[0] > 19.7],
            "beside the tower": [p for p in glass if p[0] > 26.9 and p[1] > 14],
        }
        for side, top, all_ in (
            ("south", 11, 11 * 5), ("north", 18, 18 * 5), ("east", 3, 6), ("set-back", 2, 2),
            ("beside the tower", 3, 4),
        ):  # fmt: skip
            self.assertEqual(len([p for p in rows[side] if p[2] > 164.3]), top, side)
            self.assertEqual(len(rows[side]), all_, side)
        self.assertEqual(sum(map(len, rows.values())), len(glass))

    def test_the_blind_arches_on_the_north_are_as_wide_as_the_photograph_shows(self):
        """Read in mcx_2019_12_IMG_3397: 4.6 m wide about the middle window of the group over it,
        the crown at 144.45."""
        made = [(label, *held) for (n, label), held in ALL.items() if n == "upper"]
        named = {label: f for label, f, _ in unseen.apart(made, PLANS["upper"]["unseen"])}
        for label, at in (("_walls", 22.81), ("_north_arches_UNVERIFIED", -15.29)):
            floor = [
                p for f in faces_of(named[label]) for p in f
                if abs(p[1] - 37.56) < 0.02 and p[2] < 145 and abs(p[0] - at) < 3
            ]  # fmt: skip
            s, _, z = ([f(p[k] for p in floor) for f in (min, max)] for k in range(3))
            self.assertAlmostEqual(s[1] - s[0], 4.6, delta=0.05)
            self.assertAlmostEqual(z[1], 144.45, delta=0.05)

    def test_the_turrets_reach_the_measured_height(self):
        walls = bounds(of("upper", "_turrets", "wall"))[2][1]
        self.assertAlmostEqual(walls, 178.72, delta=0.02)

    def test_the_black_shafts_stand_where_two_photographs_agree(self):
        """In 111119_6615 and 2j3ZqDc: four of them, each as wide in both, in the sunk strip round
        the penthouse."""
        tops = [f for f in of("upper", "_equipment", "iron") if min(p[2] for p in f) > 178]
        shafts = {tuple(round(v, 1) for v in middle([f])) for f in tops}
        want = {(-12.2, 12.3), (-9.2, 12.2), (-13.0, 25.4), (-10.5, 25.8)}
        self.assertEqual({p[:2] for p in shafts}, want)
        for f in tops:
            self.assertAlmostEqual(f[0][2], 179.35, delta=0.06)


class West(unittest.TestCase):
    """The west wing, the low block before it and the north-west projection."""

    def test_the_flat_roofs_have_the_heights_of_the_scan(self):
        """The scan's median height: the low block, its parapet, the well in the wing's roof with a
        unit and a duct, the projection, its parapet and the yard that is left open in it."""
        tops = [f for (n, _), (p, _) in ALL.items() if n == "west" for f in faces_of(p)]
        for place, z in (
            ((-32.0, -8.0), 145.75), ((-32.0, -18.75), 146.0), ((-30.7, 12.5), 159.2),
            ((-27.9, 19.0), 160.5), ((-24.5, 19.1), 160.0), ((-33.0, 35.5), 145.55),
            ((-33.7, 37.05), 146.0), ((-28.0, 34.8), 134.9),
        ):  # fmt: skip
            self.assertAlmostEqual(over(tops, *place), z, delta=0.1, msg=place)

    def test_the_rows_have_the_windows_that_the_aerial_photograph_shows(self):
        """Ten under the eave of the west wall, six and eight below; four, two and two on the south;
        the low block has five on the south, and seven on the west of which two are inferred."""
        glass = panes("west", "_walls")
        for wall, counts in (
            ([p for p in glass if p[0] < -39.3], (10, 6, 8)),
            ([p for p in glass if p[1] < 3.9 and p[0] > -39.3], (4, 2, 2)),
        ):
            rows = [[p for p in wall if z < p[2] < z + 2] for z in (155.2, 150.8, 146.3)]
            self.assertEqual(tuple(map(len, rows)), counts)
        low = panes("west", "_low_block")
        self.assertEqual(len([p for p in low if p[1] < -18.4]), 5)
        self.assertEqual(len([p for p in low if p[0] < -39.3]), 7)


class Court(unittest.TestCase):
    """The light court between the wings: its terrace, its low roof, both lean-to roofs, windows."""

    def test_the_roofs_have_the_heights_of_the_scan(self):
        """The scan's median height: the terrace in the middle and at its western end, the low roof
        and its parapet; both lean-to roofs at their low and at their high end."""
        rings = [
            f for (n, _), (p, _) in ALL.items() if n in ("court", "wings") for f in faces_of(p)
        ]
        rings = [r for r in rings if max(p[2] for p in r) < 156]  # under the main eaves
        for place, z in (
            ((3.0, -21.5), 154.75), ((-7.0, -22.9), 154.75), ((8.0, -18.0), 146.0),
            ((14.0, -18.6), 145.75), ((13.0, -17.6), 146.0), ((-8.9, -10.0), 154.44),
            ((-10.3, -10.0), 154.93), ((19.1, -10.0), 154.4), ((20.9, -10.0), 155.06),
        ):  # fmt: skip
            self.assertAlmostEqual(over(rings, *place), z, delta=0.1, msg=place)

    def test_the_aerial_photograph_shows_these_windows(self):
        """Six on the south under the eave from the western corner, four on the west, and below the
        western lean-to one, a pair and the first of the next pair."""
        south = [-7.91, -4.83, -1.7, 1.34, 4.42, 7.47]
        west = [-22.35, -19.3, -16.2, -13.2]
        made = apart("wings")
        top, low = made["_top_storey"], made["_west_wall"]
        for seen, places in (
            ([p[0] for p in top if abs(p[1] + 24.5) < 0.3 and -10.6 < p[0] < 8.0], south),
            ([p[1] for p in top if abs(p[0] + 10.7) < 0.3], west),
            ([p[1] for p in low if p[0] > -10.5 and p[2] > 150], [-19.2, -16.0, -13.75, -9.9]),
        ):
            self.assertEqual(sorted(round(v, 2) for v in seen), places)

    def test_the_other_windows_of_the_court_are_named_as_inferred(self):
        """The storeys under the terrace, the low storey, the east side and the northern end."""
        for name, label, count in (
            ("wings", "_court_windows_UNVERIFIED", 28),
            ("court", "_east_windows_UNVERIFIED", 20),
            ("court", "_strip_windows_UNVERIFIED", 10),
            ("court", "_terrace_windows_UNVERIFIED", 12),
        ):
            self.assertEqual(len(apart(name)[label]), count, msg=label)


def over(tops, s, u):
    """The height of the highest of the faces over a place."""
    found = []
    for ring in tops:
        n, d = plane(ring)
        if n[2] > 1e-3 and geom.inside([p[:2] for p in ring], s, u):
            found.append((d - n[0] * s - n[1] * u) / n[2])
    return max(found, default=None)


class Place(unittest.TestCase):
    def test_every_plan_is_built(self):
        found = {p.stem for p in FOLDER.glob("*.json")} - {"footprint", "styles"}
        self.assertEqual(found, set(PARTS))

    def test_the_volume_takes_the_old_building_and_no_other(self):
        """The old building was one mesh in two halves in the published tiles."""
        keep = re.compile(VOLUME["keep"][0])
        for name, stays in (
            ("UH_exterior_photo_lidar_UNVERIFIED MSU_roof_tile_dark_red", False),
            ("UH_exterior_photo_lidar_UNVERIFIED_2 UH_glass_dark_plain", False),
            ("UH_front_court_ortho_UNVERIFIED UH_apron_paver_red", True),
            ("Feliciano School of Business North_Feliciano_stucco_white", True),
            ("SC_soil_313023297 SC_walk_soil_edge_UNVERIFIED", True),
        ):
            self.assertEqual(bool(keep.search(name)), stays, name)

    def test_the_new_building_lies_inside_the_volume(self):
        line = frame(PLANS["tower"])
        for parts, _ in ALL.values():
            for f in faces_of(parts):
                for s, u, _ in f:
                    self.assertTrue(geom.inside(VOLUME["ring"], *line(s, u, 0)[:2]), (s, u))

    def test_the_footprint_reads(self):
        plan = json.loads((FOLDER / "footprint.json").read_text())
        self.assertEqual(len(supersede.check_volumes(plan["supersede"]["volumes"])), 1)
        self.assertTrue(plan["own_tiles"])


if __name__ == "__main__":
    unittest.main()
