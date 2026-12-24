"""The outside of Life Hall: blender/scripted/lifehall, a plan file and a module for each part."""

import json
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2] / "blender" / "scripted"
sys.path[:0] = [str(Path(__file__).parent), str(ROOT)]

import solids  # noqa: E402
from facade.lines import frame  # noqa: E402
from lifehall import (  # noqa: E402
    halls,
    letters,
    links,
    machines,
    materials,
    memorial,
    pavilion,
    roofs,
    tower,
)

MODULES = {"tower": tower, "links": links, "pavilion": pavilion}
MODULES |= {"tower_roof": roofs, "pavilion_roof": roofs, "halls": halls}
MODULES |= {"roof_machines": machines, "memorial": memorial}
PLANS = {
    b["name"]: b
    for path in sorted((ROOT / "lifehall").glob("*.json"))
    for b in json.loads(path.read_text()).get("buildings", [])
}
PARTS = {name: MODULES[name].parts(plan) for name, plan in PLANS.items()}
UNVERIFIED = {
    "roof_machines_UNVERIFIED", "halls_east_strip_UNVERIFIED", "halls_east_basement_UNVERIFIED",
    "halls_south_east_strip_UNVERIFIED", "memorial_stair_UNVERIFIED",
    "memorial_annex_south_UNVERIFIED", "roof_machines_cases_UNVERIFIED",
}  # fmt: skip


def faces(name, label, *keys):
    """The faces of one part, those of the keys given or all."""
    pieces = {lab: p for lab, p, _ in PARTS[name]}[label]
    return [r for key, made in pieces for r in made if not keys or key.split()[-1] in keys]


def flat(name):
    """All but the small repeated bodies on the roofs, which lap over each other, and the upright
    joints of the stone: lines 1 cm wide, 3 mm before it, too fine to see from where they could
    flicker."""
    kept = [
        p
        for label, p, _ in PARTS[name]
        if label not in ("_tiles", "_snow_guards", "_joints") and name != "roof_machines"
    ]
    return [(key, r) for p in kept for key, made in p for r in made if "round" not in key]


def whole(name):
    return [r for _, p, _ in PARTS[name] for _, made in p for r in made]


class Whole(unittest.TestCase):
    def test_every_part_is_closed_and_looks_out(self):
        for name, parts in PARTS.items():
            made = {label: [r for _, m in pieces for r in m] for label, pieces, _ in parts}
            if name == "memorial":  # the wall that no photograph shows is a part of its own
                made["_annex"] += made.pop("_annex_south_UNVERIFIED")
            for label, rings in made.items():
                with self.subTest(name + label):
                    for solid in solids.islands(rings):
                        if len(solid) == 1:  # the pane of a door leaf
                            continue
                        self.assertEqual(solids.loose(solid)[:3], [])
                        self.assertGreater(solids.volume(solid, solids.middle(solid)), 0)

    def test_no_two_materials_lie_in_one_plane(self):
        """Two faces of one material in one plane look alike; those of two would flicker."""
        every = [r for name in PARTS for r in whole(name)]
        flats = [pair for name in PARTS for pair in flat(name)]
        found = set(solids.shared_planes([r for _, r in flats], every))
        for key in {k for k, _ in flats}:
            found -= set(solids.shared_planes([r for k, r in flats if k == key], every))
        # under the ground and behind the College's north wall nobody sees them
        self.assertEqual(sorted(p for p in found if p[2] > 137.2 and p[0] < 70.6)[:8], [])

    def test_materials_and_names(self):
        for name, parts in PARTS.items():
            for label, pieces, rods in parts:
                self.assertLess(len("SW_Life_Hall_" + name + label), 64)
                for key in [k for k, _ in pieces] + [r[0] for r in rods]:
                    self.assertIn(key.split()[-1], materials.MATERIALS)
        named = {name + label for name, p in PARTS.items() for label, *_ in p}
        self.assertEqual({n for n in named if n.endswith("_UNVERIFIED")}, UNVERIFIED)

    def test_all_plans_stand_in_one_frame_and_say_where_they_come_from(self):
        for plan in PLANS.values():
            self.assertEqual(plan["frame"], PLANS["tower"]["frame"])
            self.assertTrue(plan["evidence"] and plan["unverified"])

    def test_the_triangles_stay_in_the_budget(self):
        made = [r for name in PARTS for r in whole(name)]
        rods = sum(len(r) for parts in PARTS.values() for _, _, r in parts)
        self.assertLess(sum(len(r) - 2 for r in made) + 28 * rods, 70_000)


class Links(unittest.TestCase):
    """Beside the tower: straight to the north, a true circle to the south."""

    def test_the_round_wall_is_one_circle(self):
        n = PLANS["links"]["south"]
        (s, u), r = n["centre"], n["radius"]
        rings = [ring for ring in faces("links", "_south", "wall") if min(p[1] for p in ring) < 3]
        front = [p for ring in rings for p in ring if n["bend"] + 0.1 < p[0] < 70.6]
        off = [math.dist(p[:2], (s, u)) - r for p in front]
        off = [v for v in off if v > -0.3]  # the front, not the parapet's back
        self.assertGreater(len(off), 100)
        for v in off:  # out to the lintels, in to the joint and the window frames
            self.assertLess(min(abs(v - w) for w in (0, 0.035, -0.03, -0.07)), 0.006)

    def test_the_link_ends_on_the_wall_of_the_college(self):
        front = json.loads((ROOT / "ccom" / "front.json").read_text())["buildings"][0]
        to = frame(PLANS["links"])
        back = to(70.66, 2.28, 0)[:2]
        x0, y0 = front["frame"]["origin"]
        dx, dy = front["frame"]["toward"]
        s = (back[0] - x0) * dx + (back[1] - y0) * dy
        self.assertAlmostEqual(s, front["wall"]["north"], delta=0.04)
        u = -(back[0] - x0) * dy + (back[1] - y0) * dx
        self.assertAlmostEqual(u, front["north"]["free"], delta=0.06)

    def test_every_window_is_as_high_as_measured(self):
        for label in ("_north", "_south"):
            _, _, (z0, z1) = solids.bounds(faces("links", label, "glass"))
            self.assertAlmostEqual(z0, 138.2, delta=0.07)
            self.assertAlmostEqual(z1, 142.37, delta=0.07)


class Behind(unittest.TestCase):
    """Roof levels of the halls and of Memorial Auditorium, from the 2023 laser scan."""

    def test_the_roofs_lie_where_the_scan_has_them(self):
        halls_, hall = PLANS["halls"], PLANS["memorial"]
        roofs_ = {b["label"]: b.get("roof", b["z"][1]) for b in halls_["blocks"] + hall["blocks"]}
        for label, z in (("_well", 141.35), ("_north_hall", 144.35), ("_south_block_roof", 144.70),
                         ("_south_hall", 144.38), ("_auditorium", 150.20), ("_annex", 145.43),
                         ("_stage_tower", 156.03), ("_north_annex", 142.70)):  # fmt: skip
            self.assertAlmostEqual(roofs_[label], z, delta=0.02, msg=label)

    def test_the_lobby_has_five_pairs_of_doors(self):
        glass = [r for r in faces("memorial", "_lobby", "glass") if max(p[2] for p in r) < 139.7]
        self.assertEqual(len(glass), 2 * (10 + 2))  # ten leaves and two side lights, each in two
        self.assertEqual(len(solids.islands(faces("memorial", "_lobby", "lamp"))), 10)

    def test_the_old_halls_go_up_to_the_line_of_the_speech_building(self):
        rules = json.loads((ROOT / "lifehall" / "footprint.json").read_text())
        ring = rules["supersede"]["volumes"][1]["ring"]
        s0, u0 = PLANS["halls"]["frame"]["origin"], PLANS["halls"]["frame"]["toward"]
        along = [((x - s0[0]) * u0[0] + (y - s0[1]) * u0[1]) for x, y in ring]
        across = [(-(x - s0[0]) * u0[1] + (y - s0[1]) * u0[0]) for x, y in ring]
        for s, u in zip(along, across, strict=True):
            if u > 66.3:
                self.assertGreater(s, -23.0)


class Tower(unittest.TestCase):
    """Measured in the photographs of 2023 and 2026 (hx/life/BRIEF.md), in metres."""

    def test_the_glazing_stands_in_the_arch(self):
        glass = [r for r in faces("tower", "_walls", "glass") if max(p[1] for p in r) < -1.2]
        (s0, s1), _, (z0, z1) = solids.bounds([r for r in glass if min(p[2] for p in r) < 144])
        self.assertAlmostEqual((s0 + s1) / 2, 39.76, delta=0.01)
        self.assertAlmostEqual(z1, 141.45 + 1.797, delta=0.07)

    def test_the_door_leaves_meet_where_the_photograph_shows_them(self):
        # 37.95 to 41.56 with the leaves meeting at 38.83 and 40.63, the post at 39.73
        rings = solids.islands(faces("tower", "_doors", "frame"))
        edges = {round(v, 2) for solid in rings for v in solids.bounds(solid)[0]}
        for at in (37.99, 38.86, 39.73, 40.66, 41.53):
            self.assertLess(min(abs(at - e) for e in edges), 0.04, at)
        (_, _), _, (z0, z1) = solids.bounds(faces("tower", "_doors", "frame"))
        self.assertAlmostEqual(z0, 137.59, delta=0.02)
        self.assertAlmostEqual(z1, 140.02, delta=0.02)

    def test_the_letters_have_the_measured_places(self):
        (s0, s1), _, (z0, z1) = solids.bounds(faces("tower", "_letters"))
        for value, want in ((s0, 39.15), (s1, 40.43), (z0, 140.185), (z1, 140.44)):
            self.assertAlmostEqual(value, want, delta=0.01)
        depth = solids.bounds(faces("tower", "_letters"))[1]
        self.assertAlmostEqual(depth[0], -1.81 + 0.365 - 0.03, delta=0.01)  # on the red panel
        self.assertEqual(len(solids.islands(faces("tower", "_letters"))), 8)
        self.assertEqual(set("LIFEHALL"), set(letters.GLYPHS))

    def test_the_middle_of_the_doors_in_the_world(self):
        x, y, _ = frame(PLANS["tower"])(39.76, -1.46, 137.59)
        self.assertAlmostEqual(x, 3.78, delta=0.02)
        self.assertAlmostEqual(y, 67.94, delta=0.02)


if __name__ == "__main__":
    unittest.main()
