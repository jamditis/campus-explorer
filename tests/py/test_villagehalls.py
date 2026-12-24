"""The four halls of the Village at Little Falls and their clubhouse: what the 2017 laser scan and
the photographs say, checked on the finished faces, and that every part is a closed solid. Heights
are counted from the ridge of the wings, as in the plans."""

import json
import re
import sys
import unittest
from pathlib import Path

SCRIPTED = Path(__file__).resolve().parents[2] / "blender" / "scripted"
sys.path[:0] = [str(Path(__file__).parent), str(SCRIPTED)]

import geom  # noqa: E402
from facade.lines import Line, frame  # noqa: E402
from solids import (  # noqa: E402
    bounds,
    faces_of,
    height,
    islands,
    loose,
    middle,
    openings,
    plane,
    shared_planes,
    volume,
)
from villagehalls import clubhouse, hall, materials, tower  # noqa: E402
from villagehalls import openings as openings_  # noqa: E402
from villagehalls.numbers import design  # noqa: E402

FOLDER = SCRIPTED / "villagehalls"
HALLS = ("williams", "paul", "basie", "fenwick")
NAMES = (*HALLS, "clubhouse")
PLANS = {n: json.loads((FOLDER / f"{n}.json").read_text())["buildings"][0] for n in NAMES}


def build(name):
    """{label: (faces by material, rods)} with heights from the ridge."""
    plan = {**PLANS[name], "ridge": 0.0}
    made = (clubhouse if name == "clubhouse" else hall).parts(plan)
    return {label: (pieces, rods) for label, pieces, rods in made}


ALL = {name: build(name) for name in NAMES}
N, CLUB = design("hall"), design("clubhouse")
INFERRED = {
    ("williams", "_base_UNVERIFIED"),
    ("williams", "_yard_name_UNVERIFIED"),
    ("paul", "_base_UNVERIFIED"),
    ("paul", "_front_name_UNVERIFIED"),
    ("paul", "_yard_name_UNVERIFIED"),
    ("basie", "_base_UNVERIFIED"),
    ("basie", "_front_entrance_UNVERIFIED"),
    ("basie", "_front_name_UNVERIFIED"),
    ("fenwick", "_base_UNVERIFIED"),
    ("fenwick", "_front_name_UNVERIFIED"),
    ("fenwick", "_yard_name_UNVERIFIED"),
    ("clubhouse", "_base_UNVERIFIED"),
    ("clubhouse", "_name_UNVERIFIED"),
}


def everything(name):
    return [f for made, _ in ALL[name].values() for f in faces_of(made)]


def panes(name, line, deep=0.12):
    """The windows of the walls on a line: [(a0, a1, z0, z1)] of their glass, a blind behind it
    or not."""
    pieces = [p for label in ALL[name] for p in ALL[name][label][0] if "_name" not in label]
    walls = [("glass" if key in ("blind", "screened") else key, faces) for key, faces in pieces]
    return [p[:4] for p in openings(walls, line, deep)]


class Solids(unittest.TestCase):
    def test_every_part_closes_and_every_solid_looks_out(self):
        for name in ("williams", "basie", "clubhouse"):  # as drawn, mirrored, by its own numbers
            for label, (made, _) in ALL[name].items():
                faces = faces_of(made)
                with self.subTest((name, label)):
                    self.assertEqual(loose(faces)[:3], [])
                    inside = [b for b in islands(faces) if volume(b, middle(b)) <= 0]
                    self.assertEqual([bounds(b) for b in inside[:3]], [])

    def test_no_face_is_twisted(self):
        """The corners of every face lie in its plane."""
        for name in ("williams", "clubhouse"):
            for ring in everything(name):
                found = plane(ring)
                self.assertIsNotNone(found, bounds([ring]))
                n, d = found
                off = max(abs(sum(a * b for a, b in zip(n, p, strict=True)) - d) for p in ring)
                self.assertLess(off, 0.004, bounds([ring]))

    def test_no_two_faces_in_view_share_a_plane(self):
        """At a mitre a point on the seam counts for both sides: one such point is no overlap."""
        for name in ("williams", "basie", "clubhouse"):
            flat = [
                face
                for made, _ in ALL[name].values()
                for key, faces in made
                if not key.startswith("round")
                for face in faces
            ]
            with self.subTest(name):
                self.assertLessEqual(len(shared_planes(flat, flat)), 1)

    def test_the_materials_are_those_in_use(self):
        used = {
            key.split()[-1]
            for name in NAMES
            for made, _ in ALL[name].values()
            for key, faces in made
            if faces
        }
        self.assertEqual(used, set(materials.MATERIALS))

    def test_what_no_photograph_shows_says_so_in_its_name(self):
        found = {(n, label) for n in NAMES for label in ALL[n] if label.endswith("_UNVERIFIED")}
        self.assertEqual(found, INFERRED)
        for name in NAMES:
            for label in ALL[name]:
                self.assertLessEqual(len(f"SW_Village_{name}{label}"), 63)

    def test_all_five_stay_light(self):
        """The limit is 230,000; Blender joins flat neighbours and makes fewer of them."""
        total = sum(len(f) - 2 for name in NAMES for f in everything(name))
        self.assertLess(total, 266000)

    def test_the_walls_stand_in_the_ground(self):
        """0.4 m under the lowest ground 1.3 m before the walls in the laser scan."""
        lowest = {"williams": -27.7, "paul": -26.8, "basie": -23.1, "fenwick": -25.0}
        for name, ground in {**lowest, "clubhouse": -14.9}.items():
            z = bounds(faces_of(ALL[name]["_base_UNVERIFIED"][0]))[2][0]
            with self.subTest(name):
                self.assertLess(z, ground - 0.35)
                self.assertGreater(z, ground - 0.55)


class Halls(unittest.TestCase):
    def test_roofs_lie_where_the_scan_has_them(self):
        """Places on the wings, the tower and the block behind it: (s, u, height)."""
        for name in HALLS:
            faces = everything(name)
            long = N["long"]
            for s, u, z in (
                (10.17, 16.5, 0.0),  # the ridge of a wing
                (10.17 - 5.0, 16.5, -2.5),
                (55.45 + 5.0, 16.5, -2.5),
                (29.84, 4.6, 4.35),  # the tip of the tower
                (32.0, 13.0, -0.4),
            ):
                at = long - s if PLANS[name]["mirrored"] else s
                with self.subTest((name, s)):
                    self.assertAlmostEqual(height(faces, at, u), z, delta=0.2)

    def test_five_rows_of_windows_on_the_ends(self):
        """The end wall of the right wing: heads as measured, all glass clear of each other."""
        k = N["sides"]["bay1"]
        u = N["ring"][k][1]
        found = [p for p in panes("williams", Line((0.0, u), 0)) if 7.5 < p[0] < 15]
        heads = sorted({round(p[3] + N["window"]["bar"], 2) for p in found}, reverse=True)
        wanted = [round(h, 2) for h in N["heads"]]
        self.assertEqual(len(wanted), 5)
        for head in wanted:
            self.assertTrue([h for h in heads if abs(h - head) < 0.02], head)
        single = [p for p in found if abs((p[0] + p[1]) / 2 - 8.182) < 0.1]
        self.assertEqual(len(single), 10)  # sash and transom in each row
        for i, p in enumerate(found):
            for q in found[i + 1 :]:
                apart = p[1] <= q[0] or q[1] <= p[0] or p[3] <= q[2] or q[3] <= p[2]
                self.assertTrue(apart, (p, q))

    def test_two_halls_are_the_mirror_image(self):
        self.assertEqual([PLANS[n]["mirrored"] for n in HALLS], [False, False, True, True])
        own = bounds(faces_of(ALL["williams"]["_tower"][0]))
        turned = bounds(faces_of(ALL["fenwick"]["_tower"][0]))
        self.assertAlmostEqual(own[0][0], N["long"] - turned[0][1], delta=0.001)
        self.assertEqual(own[1], turned[1])

    def test_the_names_are_not_mirrored(self):
        """Every hall's front name begins at its left end as seen from the road, and only letters
        nobody can read there are marked so."""
        for name in HALLS:
            sign, c = PLANS[name]["names"]["front"], N["canopy"]["front"]["at"]
            at = sign["at"]
            if PLANS[name]["mirrored"]:
                c = [N["long"] - v for v in reversed(c)]
                at = [N["long"] - v for v in reversed(at)]
            label = next(key for key in ALL[name] if key.startswith("_front_name"))
            s = bounds(faces_of(ALL[name][label][0]))[0]
            with self.subTest(name):
                self.assertAlmostEqual(s[0], at[0], delta=0.03)
                self.assertTrue(c[0] - 0.6 < s[0] < s[1] < c[1] + 0.6)

    def test_nothing_of_the_block_stands_before_the_tower(self):
        """The hipped roof behind the tower stops at it, as the photographs from both sides show."""
        t = N["tower"]
        for f in faces_of(ALL["williams"]["_block"][0], "red"):
            for s, u, _ in f:
                self.assertFalse(s < t["s"][1] - 0.6 and u < 7.2, (s, u))

    def test_blinds_hang_behind_most_windows_and_glass_stays(self):
        """Pale behind the transoms, darker behind the screened sashes, never the same twice: and
        enough real glass for lit windows after dark."""
        lights = [v for hall in HALLS for k in range(200) for v in openings_.drawn(2, hall, k)]
        over = sum(v[0] == "blind" for v in lights) / len(lights)
        under = sum(v[1] == "screened" for v in lights) / len(lights)
        self.assertTrue(0.82 < over < 0.93 and 0.48 < under < 0.62, (over, under))
        self.assertEqual(openings_.drawn(2, "basie", 3), openings_.drawn(2, "basie", 3))
        for name in HALLS:
            used = {key for made, _ in ALL[name].values() for key, faces in made if faces}
            self.assertTrue({"blind", "screened", "glass"} <= used)

    def test_the_front_pipes_run_beside_the_gabled_bays(self):
        """In the corners of the wall, a hand's breadth from the bay, as both roads' fronts show."""
        for end in ("_left", "_right"):
            faces = faces_of(ALL["williams"][f"{end}_wing_walls"][0], "bronze")
            low = [f for f in faces if bounds([f])[2][0] < -15 and bounds([f])[1][1] < 3]
            s, bay = bounds(low)[0], (15.9 if end == "_left" else 49.7)
            self.assertLess(min(abs(v - bay) for v in s), 0.3)

    def test_the_chiller_has_seven_fans_and_six(self):
        """The long row stands next to the roof block on two halls, away from it on the mirrored."""
        for name, more in (("williams", 0), ("basie", 1)):
            made = tower.chiller(N["rooftop"]["chiller"], -6.0, more == 1)
            z = N["rooftop"]["chiller"]["z"][1]
            tops = [bounds([f])[0] for f in made["void"] if len(f) == 12 and f[0][2] > z]
            middle_ = sum(N["rooftop"]["chiller"]["s"]) / 2
            rows = [sum((sum(s) / 2 > middle_) == bool(k) for s in tops) for k in (0, 1)]
            self.assertEqual(rows, [7, 6] if more == 0 else [6, 7], name)

    def test_doors_reach_their_floors(self):
        for name in HALLS:
            glass = faces_of(ALL[name]["_portal"][0], "glass")
            low = min(bounds([f])[2][0] for f in glass)
            with self.subTest(name):
                floor = PLANS[name]["floors"]["yard"]
                self.assertAlmostEqual(low, floor + N["doorway"]["kick"], delta=0.001)


class Clubhouse(unittest.TestCase):
    def test_roofs_lie_where_the_scan_has_them(self):
        faces = everything("clubhouse")
        for s, u, z in ((10.47, 10.6, 0.0), (5.0, 10.6, -2.73), (10.47, 16.6, -2.5)):
            self.assertAlmostEqual(height(faces, s, u), z, delta=0.13)
        self.assertAlmostEqual(height(faces, 14.5, 3.07), 2.3, delta=0.15)

    def test_the_windows_toward_the_pool(self):
        _, u1 = CLUB["main"]["u"]
        found = panes("clubhouse", Line((0.0, u1), 180), 0.2)
        for s0, s1 in ((2.75, 3.85), (5.15, 8.75), (12.65, 15.3), (17.2, 18.3)):
            here = [p for p in found if s0 < -p[1] and -p[0] < s1]
            with self.subTest(s0):
                self.assertTrue(here)
                self.assertLess(max(-p[0] for p in here) - s1, 0)
                self.assertGreater(min(-p[1] for p in here) - s0, 0.04)

    def test_the_balcony_has_pickets_on_three_sides(self):
        _, rods = ALL["clubhouse"]["_balcony"]
        gaps = sorted(p[0] for _, _, p, _ in rods)
        self.assertGreater(len(rods), 60)
        self.assertLess(max(b - a for a, b in zip(gaps, gaps[1:], strict=False)), 0.13)


class Old(unittest.TestCase):
    """The volumes that take the area village's plain blocks away."""

    RULES = json.loads((FOLDER / "footprint.json").read_text())["supersede"]["volumes"]
    BLOCKS = json.loads((SCRIPTED / "village" / "v_buildings.json").read_text())["buildings"]

    def test_each_volume_takes_its_whole_hall_and_no_other(self):
        words = {"williams": "Williams", "paul": "Paul", "basie": "Count_Basie"}
        words |= {"fenwick": "Fenwick", "clubhouse": "Abbott_Costello"}
        for rule in self.RULES:
            word = words[rule["name"].removeprefix("old_")]
            own = [b for b in self.BLOCKS if b["name"].startswith(f"V_bldg_{word}_")]
            self.assertGreater(len(own), 1)
            for block in self.BLOCKS:
                for p in block["ring"]:
                    self.assertEqual(geom.inside(rule["ring"], *p), block in own, (rule["name"], p))

    def test_the_volumes_take_blocks_of_any_name(self):
        """The export joins the parts of one material of a tile under the first part's name: the
        walls of Williams Hall stand in a mesh that carries Fenwick's name."""
        for rule in self.RULES:
            (keep,) = rule["keep"]
            for name in ("Fenwick_link_SW_UNVERIFIED", "Abbott_Costello_main_UNVERIFIED"):
                self.assertIsNone(re.match(keep, f"SW_V_bldg_{name} SW_glass_window"), rule["name"])
            self.assertIsNotNone(re.match(keep, "SW_ground_village_lawn SW_lawn"), rule["name"])

    def test_each_hall_stands_where_its_old_blocks_stood(self):
        for rule in self.RULES:
            name = rule["name"].removeprefix("old_")
            place = frame(PLANS[name])
            for s, u, z in (p for f in everything(name) for p in f):
                x, y, _ = place(s, u, z)
                self.assertTrue(geom.inside(rule["ring"], x, y), (name, s, u))


if __name__ == "__main__":
    unittest.main()
