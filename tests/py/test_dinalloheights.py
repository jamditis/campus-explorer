"""Dinallo Heights: what the photographs (2017 to 2025) and the 2023 laser scan say, checked on the
finished faces, and that every part is a closed solid."""

import json
import re
import sys
import unittest
from pathlib import Path

SCRIPTED = Path(__file__).resolve().parents[2] / "blender" / "scripted"
sys.path[:0] = [str(Path(__file__).parent), str(SCRIPTED)]

import geom  # noqa: E402
import supersede  # noqa: E402
from dinalloheights import (  # noqa: E402
    drivewall,
    materials,
    pergola,
    portal,
    rooftop,
    stair,
    tower,
    vestibule,
    wing,
)
from facade.lines import Line, frame  # noqa: E402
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

FOLDER = SCRIPTED / "dinalloheights"
HALLS = ("whitman", "parker", "einstein", "basilone")
LOW = ("eastlink", "westlink", "lowbuilding", "annex")
MODULES = {
    **{name: wing for name in (*HALLS, *LOW)},
    **{name: rooftop for name in ("roofeast", "roofwest", "roofbasilone")},
    "tower": tower,
    "vestibule": vestibule,
    "pergola": pergola,
    "portal": portal,
    "drivewall": drivewall,
    "stair": stair,
}
PLANS = {n: json.loads((FOLDER / f"{n}.json").read_text())["buildings"][0] for n in MODULES}
ALL = {(n, label): (a, b) for n, m in MODULES.items() for label, a, b in m.parts(PLANS[n])}


def everything():
    return [f for made, _ in ALL.values() for f in faces_of(made)]


def on_the_map(name, faces):
    """The faces in metres from a point in the middle of the halls."""
    at = frame(PLANS[name])
    return [[(p[0] - 100.0, p[1] - 590.0, p[2]) for p in (at(*q) for q in f)] for f in faces]


def panes(name, line, z0, z1, deep=0.4):
    """[(middle, width, sill, head)] of the glazed openings of a front whose sills lie between two
    heights; lights that only a mullion parts belong to one opening."""
    out = []
    for a, b, lo, hi, _ in openings(ALL[name, "_walls"][0], line, deep):
        if not z0 < lo < z1:
            continue
        if out and a - out[-1][1] < 0.3:
            out[-1][1], out[-1][3] = b, max(hi, out[-1][3])
        else:
            out.append([a, b, lo, hi])
    return [((a + b) / 2, b - a, lo, hi) for a, b, lo, hi in out]


class Solids(unittest.TestCase):
    def test_every_part_closes_and_looks_out(self):
        for key, (made, _) in ALL.items():
            faces = faces_of(made)
            with self.subTest(key):
                self.assertEqual(loose(faces)[:3], [])
                self.assertTrue(not faces or volume(faces) > 0)

    def test_every_small_solid_looks_out(self):
        for (name, label), (made, _) in ALL.items():
            faces = faces_of(made)
            for piece in islands(faces) if len(faces) < 1500 else ():
                with self.subTest((name, label, bounds(piece))):
                    self.assertGreater(volume(piece, middle(piece)), 0)

    def test_no_face_flickers_with_another(self):
        """But the undersides of walls and piers, which stand in the ground."""
        rings = [
            f for (name, _), (made, _) in ALL.items() for f in on_the_map(name, faces_of(made))
        ]
        hidden = {125.3, 129.2, 133.0}
        flat = [f for f in rings if {round(p[2], 2) for p in f} not in [{z} for z in hidden]]
        self.assertEqual(shared_planes(flat, rings), [])

    def test_the_halls_stay_light(self):
        """The build joins the faces that lie in one plane: 127,000 triangles here were 105,000 in
        the meshes, and those shall stay under 120,000."""
        self.assertLess(sum(len(f) - 2 for f in everything()), 140000)


class Plans(unittest.TestCase):
    def test_the_materials_are_those_in_use(self):
        used = {key.split()[-1] for made, _ in ALL.values() for key, faces in made if faces}
        used |= {rod[0] for _, rods in ALL.values() for rod in rods}
        self.assertEqual(used, set(materials.MATERIALS))

    def test_the_names_are_short_enough_for_blender(self):
        for name, label in ALL:
            self.assertLessEqual(len(f"SW_Dinallo_Heights_{name}{label}"), 55)  # and a tile's name

    def test_every_plan_has_its_module(self):
        """model.py runs in Blender only, so its table is read as text."""
        table = (FOLDER / "model.py").read_text().split("PARTS = {")[1].split("}")[0]
        found = dict(re.findall(r'"(\w+)": (\w+),', table))
        self.assertEqual(found, {n: m.__name__.split(".")[-1] for n, m in MODULES.items()})
        plans = {p.stem for p in FOLDER.glob("*.json")} - {"footprint"}
        self.assertEqual(plans, set(MODULES))

    def test_every_plan_tells_what_is_inferred(self):
        for name, plan in PLANS.items():
            with self.subTest(name):
                self.assertTrue(plan["evidence"])
                self.assertTrue(plan["unverified"])

    def test_what_no_photograph_shows_carries_it_in_its_name(self):
        """The windows toward the court of the two buildings, and those beside Whitman Hall's
        south end."""
        named = {key for key in ALL if "UNVERIFIED" in key[1]}
        want = ("whitman", "einstein", "basilone", "westlink")
        self.assertEqual(named, {(n, "_court_windows_UNVERIFIED") for n in want})

    def test_the_walls_stand_in_the_ground(self):
        """The lowest ground beside them in the scan, less 0.4 m."""
        ground = {
            "whitman": 129.7,
            "parker": 125.8,
            "einstein": 125.8,
            "basilone": 125.85,
            "eastlink": 129.7,
            "westlink": 125.9,
            "tower": 133.4,
            "vestibule": 133.7,
            "pergola": 133.4,
            "portal": 125.9,
            "drivewall": 123.9,
        }
        for name, z in ground.items():
            low = min(bounds(faces_of(m))[2][0] for (n, _), (m, _) in ALL.items() if n == name)
            with self.subTest(name):
                self.assertLessEqual(low, z - 0.4)


class Fronts(unittest.TestCase):
    ROWS_EAST = ((137.61, 139.12), (140.43, 141.95), (143.25, 144.77), (146.08, 147.6))
    ROWS_EAST += ((148.91, 150.43),)

    def check(self, name, line, columns, wide, rows):
        for row in rows:
            low = row[0] - 0.1, row[0] + 0.2
            # the windows of the raised bays stand 5 cm behind the wall, all others half of that
            found = [w for w in panes(name, line, *low, 0.04) if w[1] > 0.6]
            self.assertEqual(len(found), len(columns), (name, row))
            for (m, w, lo, hi), at, want in zip(found, columns, wide, strict=True):
                self.assertAlmostEqual(m, at, delta=0.05)
                self.assertAlmostEqual(w, want - 0.11, delta=0.03)
                self.assertAlmostEqual(lo, row[0], delta=0.07)
                self.assertAlmostEqual(hi, row[1], delta=0.07)

    def test_whitman_halls_wide_top_storey_to_the_east(self):
        """Read in the photograph of the front; raised bays at the third and eighth column."""
        columns = [2.15, 6.2, 10.1, 14.21, 18.19, 22.17, 26.14, 30.0, 33.95, 37.9]
        wide = [1.93, 2.85, 1.93, 2.85, 2.85, 2.85, 2.85, 1.93, 2.85, 1.93]
        flush = [k for k in range(10) if k not in (2, 7)]
        line = Line((0.0, 0.0), 0)
        top = self.ROWS_EAST[-1:]
        self.check("whitman", line, [columns[k] for k in flush], [wide[k] for k in flush], top)
        raised = Line((0.0, -0.2), 0)
        found = [w for w in panes("whitman", raised, 148.8, 149.1) if w[1] > 1.5]
        for at in (10.1, 30.0):
            self.assertTrue(any(abs(m - at) < 0.05 for m, *_ in found), at)

    def test_whitman_halls_pairs_below(self):
        columns = [2.15, 37.9]
        for at in (6.2, 14.21, 18.19, 22.17, 26.14, 33.95):
            columns += [at - 0.635, at + 0.635]
        line = Line((0.0, 0.0), 0)
        self.check("whitman", line, sorted(columns), [0.9] * 14, self.ROWS_EAST[:4])

    def test_einstein_halls_rows_to_the_west(self):
        """Six storeys, the top one with wide windows; the base storey stands in tan stucco."""
        line = Line((0.0, 0.0), 0)
        rows = ((130.65, 132.62), (134.58, 136.1), (137.61, 139.12), (140.43, 141.95))
        for lo, hi in rows:
            found = panes("einstein", line, lo - 0.1, lo + 0.2)
            self.assertEqual(sum(w < 1.0 for _, w, *_ in found), 14)
            self.assertAlmostEqual(max(q[3] for q in found), hi, delta=0.07)
        self.assertEqual(len(panes("einstein", line, 143.1, 143.4, 0.04)), 8)
        self.assertGreater(len(panes("einstein", line, 126.6, 126.9)), 7)

    def test_the_west_link_has_narrow_wide_narrow_in_five_rows(self):
        line = Line((0.0, 0.0), 0)
        for lo in (131.13, 134.6, 137.6, 140.45, 143.3):
            found = panes("westlink", line, lo - 0.1, lo + 0.2)
            self.assertEqual([round(w) for _, w, *_ in found], [1, 3, 1], lo)

    def test_the_names_read_from_the_left(self):
        letters = {"whitman": 11, "parker": 10, "einstein": 12, "basilone": 12, "westlink": 14}
        for name, count in letters.items():
            found = islands(faces_of(ALL[name, "_name"][0]))
            self.assertEqual(len(found), count, name)


class Heights(unittest.TestCase):
    def over(self, x, y, names):
        rings = [f for n in names for f in on_the_map(n, faces_of(ALL[n, "_walls"][0]))]
        return height(rings, x - 100.0, y - 590.0)

    def test_the_roofs_of_the_scan(self):
        """Points in the middle of a roof, clear of the plant."""
        for name, z in (("whitman", 151.75), ("parker", 151.75), ("einstein", 146.05)):
            at = frame(PLANS[name])
            (s0, _), (_, u1) = [bounds(faces_of(ALL[name, "_walls"][0]))[k] for k in (0, 1)]
            x, y, _ = at(s0 + 12.0, u1 - 6.0, 0.0)
            with self.subTest(name):
                self.assertAlmostEqual(self.over(x, y, [name]), z, delta=0.05)

    def test_the_roofs_run_on_from_hall_to_link(self):
        """The scan has a low curb there, 0.2 to 0.5 m high, and no parapet; both roofs of a pair
        are level within 0.1 m."""
        for name, link in (("whitman", "eastlink"), ("parker", "eastlink")):
            self.assertAlmostEqual(PLANS[name]["roof"], PLANS[link]["roof"], delta=0.1)
        for name, s, u in (("whitman", 39.7, 9.0), ("parker", 55.7, 7.0), ("einstein", 39.5, 8.0)):
            x, y, _ = frame(PLANS[name])(s, u, 0.0)
            top = self.over(x, y, [name, "eastlink", "westlink"])
            with self.subTest(name):
                self.assertAlmostEqual(top, PLANS[name]["roof"], delta=0.1)

    def test_einstein_halls_south_end(self):
        """At s 39.75 by the scan and both photographs."""
        self.assertAlmostEqual(max(s for s, _ in PLANS["einstein"]["ring"]), 39.75, delta=0.05)

    def test_no_shaft_stays_open_between_the_blocks(self):
        """The corners where the low building, a hall and a link meet, and the entrance hall, the
        tower and the link."""
        rings = []
        for name in (*HALLS, "eastlink", "westlink", "lowbuilding", "vestibule", "tower"):
            at = frame(PLANS[name])
            rings.append([at(s, u, 0.0)[:2] for s, u in PLANS[name]["ring"]])
        for x, y in ((122.3, 603.4), (122.6, 602.6), (103.0, 605.2), (132.1, 596.7)):
            self.assertTrue(any(geom.inside(r, x, y) for r in rings), (x, y))

    def test_the_tower(self):
        """Its roof reaches 156.57, its eave 0.79 m past the walls, two openings in each face."""
        (s0, s1), (u0, u1), (_, top) = bounds(faces_of(ALL["tower", "_roof"][0], "red"))
        self.assertAlmostEqual(top, 156.57, delta=0.05)
        self.assertAlmostEqual((s1 - s0) - 2 * 0.79, 4.85, delta=0.05)
        self.assertAlmostEqual((u1 - u0) - 2 * 0.79, 4.85, delta=0.05)
        self.assertEqual(len(PLANS["tower"]["belvedere"]["openings"]), 2)

    def test_the_belvedere(self):
        """Its soffit is red outside the walls and pale within; each of the eight openings has a
        rail of three bars, two posts, eleven balusters, two short posts under the handrail and
        four plates on the wall."""
        made = ALL["tower", "_roof"][0]
        (s0, s1), _, (low, _) = bounds(faces_of(made, "red"))
        (a0, a1), *_ = bounds(faces_of(made, "board"))
        self.assertAlmostEqual(low, 156.0, delta=0.01)
        self.assertTrue(s0 < a0 - 0.8 and a1 + 0.8 < s1)
        rails = islands(faces_of(ALL["tower", "_belvedere"][0], "rail"))
        self.assertEqual(len(rails), 8 * (3 + 2 + 11 + 2 + 4))

    def test_the_two_storeys_of_stucco_differ(self):
        """The base of the east building is greyer than that of the west one."""
        base = {n: {k for k, f in ALL[n, "_walls"][0] if f} & {"stone", "tan"} for n in HALLS}
        want = {"whitman": "stone", "parker": "stone", "einstein": "tan", "basilone": "tan"}
        self.assertEqual(base, {n: {k} for n, k in want.items()})

    def test_the_pergola(self):
        """Beams and rafters at the scan's heights; 25 rafters in the photograph of the front."""
        wood = islands(faces_of(ALL["pergola", "_beams"][0]))
        rafters = [p for p in wood if bounds(p)[2][1] > 137.9]
        self.assertEqual((len(rafters), len(wood) - len(rafters)), (25, 3))
        for piece in rafters:
            self.assertAlmostEqual(bounds(piece)[2][1], 138.0, delta=0.01)
        self.assertEqual(len(PLANS["pergola"]["piers"]), 13)


class Doors(unittest.TestCase):
    def door(self, part, line, key="door"):
        rings = faces_of(ALL[part][0], key)
        flat = [f for f in rings if len({round(line.reach(p[:2])[1], 3) for p in f}) == 1]
        return bounds(flat)

    def test_the_main_doors_under_the_pergola(self):
        (s0, s1), (u0, _), (z0, z1) = self.door(("vestibule", "_walls"), Line((0, 0), 0))
        self.assertAlmostEqual((s0 + s1) / 2, 46.25, delta=0.05)
        self.assertAlmostEqual(u0, -1.6 + 0.12, delta=0.03)
        self.assertAlmostEqual(z0, 133.88, delta=0.02)
        self.assertAlmostEqual(z1, 136.07, delta=0.03)

    def test_the_portal_of_the_west_link(self):
        (s0, s1), _, (z0, z1) = self.door(("portal", "_walls"), Line((0, 0), 0))
        self.assertAlmostEqual((s0 + s1) / 2, 0.0, delta=0.05)
        self.assertAlmostEqual(z0, 125.95, delta=0.02)
        self.assertAlmostEqual(z1, 128.06, delta=0.03)

    def test_the_stair_to_the_road(self):
        """Four flights of four risers, none higher than 0.16 m."""
        plan = PLANS["stair"]
        self.assertEqual([f[4] for f in plan["flights"]], [4, 4, 4, 4])
        line = [z for _, z in stair.tread_line(plan)]
        steps = [a - b for a, b in zip(line, line[1:], strict=False) if a - b > 0.1]
        self.assertEqual(len(steps), 16)
        self.assertLess(max(steps), 0.16)

    def test_the_wall_along_the_drive(self):
        """Its top runs level at 126.9, its head on a true arc."""
        top = [p for f in faces_of(ALL["drivewall", "_coping"][0]) for p in f if p[2] > 126.89]
        self.assertAlmostEqual(max(p[2] for p in top), 126.9, delta=0.02)
        for x, y, _ in (p for p in top if p[1] > 637):
            r = ((x - 104.15) ** 2 + (y - 636.0) ** 2) ** 0.5
            self.assertAlmostEqual(r, 28.15, delta=0.33)


class Old(unittest.TestCase):
    RULES = json.loads((FOLDER / "footprint.json").read_text())["supersede"]

    def test_the_rules_are_sound(self):
        self.assertEqual(len(supersede.check_volumes(self.RULES["volumes"])), 1)

    def test_the_ring_takes_only_the_old_buildings(self):
        keep = re.compile(self.RULES["volumes"][0]["keep"][0])
        for name in ("Dinallo_east_wing", "Dinallo_link", "CarParc_Diem_stair_tower_SE"):
            self.assertIsNone(keep.search(f"SW_NE_bldg_{name}_UNVERIFIED"), name)
        for name in (
            "SW_ground_blanton_lawn_0_3",
            "SW_ground_northeast_asphalt_0_3",
            "SW_curbs_northeast_concrete",
            "Tree_PinOak_LOD1_v2Oct",
            "SW_Dinallo_Heights_whitman_walls",
            "SW_Machuga_Heights_walls",
        ):
            self.assertIsNotNone(keep.search(name), name)

    def test_the_ring_covers_the_halls_and_stops_before_the_parking_deck(self):
        ring = self.RULES["volumes"][0]["ring"]
        for name in HALLS:
            at = frame(PLANS[name])
            for s, u in PLANS[name]["ring"]:
                x, y, _ = at(s, u, 0.0)
                self.assertTrue(geom.inside(ring, x, y), (name, s, u))
                self.assertGreater(geom.line_distance(ring, x, y, True), 1.0)
        self.assertGreater(min(x for x, _ in ring), 51.6)  # the deck's stair tower ends there


if __name__ == "__main__":
    unittest.main()
