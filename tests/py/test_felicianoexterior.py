"""The Feliciano School of Business from outside: every part closes and looks out, nothing flickers,
what no photograph shows says so in its name, and the old building goes whole."""

import json
import math
import re
import sys
import unittest
from itertools import pairwise
from pathlib import Path

SCRIPTED = Path(__file__).resolve().parents[2] / "blender" / "scripted"
sys.path[:0] = [str(Path(__file__).parent), str(SCRIPTED)]

import geom  # noqa: E402
import supersede  # noqa: E402
from facade import patchwork, unseen  # noqa: E402
from facade.lines import frame  # noqa: E402
from felicianoexterior import coursing, materials  # noqa: E402
from felicianoexterior.parts import PARTS as MODULES  # noqa: E402
from solids import bounds, faces_of, islands, loose, middle, shared_planes, volume  # noqa: E402

FOLDER = SCRIPTED / "felicianoexterior"
PLANS = {n: json.loads((FOLDER / f"{n}.json").read_text())["buildings"][0] for n in MODULES}
WHOLE = {n: getattr(m, "whole", m.parts)(PLANS[n]) for n, m in MODULES.items()}
PARTS = {n: m.parts(PLANS[n]) for n, m in MODULES.items()}
GROUND = 133.4  # the lowest ground beside the walls
UNSEEN = {
    "walls": {
        "_court_north_windows", "_court_north_windows_east", "_court_east_windows",
        "_court_lowest_windows", "_court_lowest_windows_south", "_north_link_upper_windows",
        "_north_link_east_windows", "_wing_north_end_windows", "_slot_north_door",
    },
    "groundfloor": {
        "_north_arcade_windows", "_north_wing_windows", "_north_east_window",
        "_north_east_arcade_end", "_north_east_end_window",
    },
    "portals": {"_north_doors", "_north_relief", "_north_east_lantern", "_south_side_foot"},
    "eastfront": {"_south_cross", "_north_passage"},
    "lowbuilding": {
        "_west_wall", "_north_wall", "_south_foot", "_wing_foot",
        "_north_annexe_walls", "_south_annexe_arch",
    },
    "roofs": {
        "_west_lean_to_north", "_north_small_brackets", "_guards_north_and_west",
        "_lightning_rods", "_north_pavilion_brackets",
    },
    "fittings": {"_north_pipes"},
    "rooftop": {
        "_court_skylights", "_north_terrace_feet", "_screen_posts", "_machine_ribs",
    },
}  # fmt: skip


def of(name, label, key=None):
    return [
        f for at, pieces, _ in WHOLE[name] if at == label for k, faces in pieces
        if key in (None, k.split()[-1]) for f in faces
    ]  # fmt: skip


class Solids(unittest.TestCase):
    def test_every_part_closes_and_looks_out(self):
        for name, parts in WHOLE.items():
            for label, pieces, _ in parts:
                with self.subTest(name + label):
                    faces = faces_of(pieces)
                    self.assertEqual(loose(faces)[:3], [])
                    for piece in islands(faces):
                        self.assertGreater(volume(piece, middle(piece)), 0, bounds(piece))

    def test_no_two_faces_in_view_share_a_plane(self):
        """Of glazing bars, round tiles and snow guards, which repeat, tests of their own tell."""
        whole = [f for parts in WHOLE.values() for _, pieces, _ in parts for f in faces_of(pieces)]
        small = {"frame", "round tile"}
        flat = [
            f for parts in WHOLE.values() for _, pieces, _ in parts for k, faces in pieces
            if k not in small for f in faces if span(f) > 0.25 and bounds([f])[2][1] > GROUND
        ]  # fmt: skip
        self.assertEqual(shared_planes(flat, whole)[:20], [])

    def test_the_materials_are_those_in_use(self):
        used = {k.split()[-1] for p in PARTS.values() for _, pieces, _ in p for k, f in pieces if f}
        used |= {rod[0] for parts in PARTS.values() for _, _, rods in parts for rod in rods}
        self.assertEqual(used, set(materials.MATERIALS))

    def test_the_names_are_short_and_stand_once(self):
        names = [f"SW_Feliciano_{n}{label}" for n, parts in PARTS.items() for label, _, _ in parts]
        self.assertEqual(len(names), len(set(names)))
        self.assertLessEqual(max(map(len, names)), 63)

    def test_the_building_stays_light(self):
        """About 120,000 triangles once the mesh step has joined what lies in one plane."""
        rings = [f for parts in PARTS.values() for _, pieces, _ in parts for f in faces_of(pieces)]
        self.assertLess(sum(len(r) - 2 for r in rings), 130_000)


class Stones(unittest.TestCase):
    def test_the_stones_and_their_joints_fill_a_pier(self):
        """Also where a level joint falls close to the ground or to the cap and is left out."""
        n = PLANS["portals"]["courses"]
        for low in (133.9, 134.0, 134.04, 134.1):
            for high in (139.8, 139.75, 139.7):
                made = coursing.filled(n, (0.0, 0.98), (low, high), lambda v: v + 0.49)
                full = sum(patchwork.area(p.ring) for p in made)
                self.assertAlmostEqual(full, 0.98 * (high - low), places=6)


class Unseen(unittest.TestCase):
    def test_what_no_photograph_shows_says_so_in_its_name(self):
        for name, parts in PARTS.items():
            hidden = {label for label, _, _ in parts if label.endswith("_UNVERIFIED")}
            self.assertEqual(hidden, {x + "_UNVERIFIED" for x in UNSEEN.get(name, ())}, name)
            self.assertTrue(PLANS[name]["evidence"] and PLANS[name]["unverified"])

    def test_no_face_is_lost_when_they_are_taken_apart(self):
        for name, plan in PLANS.items():
            if "unseen" in plan:
                apart = unseen.apart(WHOLE[name], plan["unseen"])
                before, after = (
                    sorted(str(f) for _, pieces, rods in p for f in [*faces_of(pieces), *rods])
                    for p in (WHOLE[name], apart)
                )
                self.assertEqual(before, after)


class Place(unittest.TestCase):
    PLAN = json.loads((FOLDER / "footprint.json").read_text())

    def test_all_parts_share_one_frame(self):
        self.assertEqual(len({json.dumps(p["frame"]) for p in PLANS.values()}), 1)

    def test_the_footprint_reads(self):
        volumes = self.PLAN["supersede"]["volumes"]
        self.assertEqual(len(supersede.check_volumes(volumes)), len(volumes))
        self.assertTrue(self.PLAN["own_tiles"])

    def test_the_old_school_goes_and_its_neighbours_stay(self):
        """The names are those of the published tiles in and beside the ring."""
        rule = self.PLAN["supersede"]["volumes"][0]
        (keep,) = [re.compile(p) for p in rule["keep"]]
        school = "Feliciano School of Business "
        for label in (
            school + "North_Feliciano_stucco_white",
            school + "MSU_roof_tile_plain_red",
            school + "Feliciano_glass_window_dark",
            "fel_txt North_Feliciano_letters_gold",
            "fel_2015.003 North_Feliciano_caststone_incised",
        ):
            self.assertIsNone(keep.search(label), label)
        for label in (
            school + "North_Feliciano_paving_concrete",
            "UH_exterior_photo_lidar_UNVERIFIED_2 North_Feliciano_stucco_white",
            "fel_paving_brick.001 North_Feliciano_paver_brick_red",
            "Feliciano_east_door_walk UH_court_concrete_plain",
            "WS253_W63d_Feliciano_E_walk_and_stairs_UNVERIFIED WS35_concrete_steps",
            "fr_stand_seating.001 fr_alu_seat",
            "Terrain_LiDAR_DTM_1m_pf Ground_ortho_grass",
        ):
            self.assertIsNotNone(keep.search(label), label)

    def test_the_new_building_stands_inside_the_volume(self):
        ring, line = self.PLAN["supersede"]["volumes"][0]["ring"], frame(PLANS["walls"])
        for name, parts in PARTS.items():
            for label, pieces, rods in parts:
                (s0, s1), (u0, u1), _ = bounds([*faces_of(pieces), *(r[2:4] for r in rods)])
                for s, u in ((s0, u0), (s1, u0), (s1, u1), (s0, u1)):
                    self.assertTrue(geom.inside(ring, *line(s, u, 0)[:2]), name + label)


def span(ring):
    """How wide a face is, square to its longest edge: small for a bar or a single tile."""
    n, long = [0.0] * 3, max(map(math.dist, ring, [*ring[1:], ring[0]]))
    for p, q in pairwise(ring[1:]):
        a, b = ([c - o for c, o in zip(v, ring[0], strict=True)] for v in (p, q))
        n = [m + a[i - 2] * b[i - 1] - a[i - 1] * b[i - 2] for i, m in enumerate(n)]
    return math.hypot(*n) / 2 / long


if __name__ == "__main__":
    unittest.main()
