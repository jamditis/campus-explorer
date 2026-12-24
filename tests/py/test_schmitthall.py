"""Schmitt Hall: what the photographs (2015 to 2026) and the 2023 laser scan say, checked on the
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
from facade.lines import Line, frame  # noqa: E402
from schmitthall import (  # noqa: E402
    fittings,
    link,
    materials,
    pavilion,
    roof,
    rooftop,
    southend,
    walls,
)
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

FOLDER = SCRIPTED / "schmitthall"
MODULES = {
    "walls": walls,
    "pavilion": pavilion,
    "southend": southend,
    "roof": roof,
    "rooftop": rooftop,
    "fittings": fittings,
    "link": link,
}
PLANS = {n: json.loads((FOLDER / f"{n}.json").read_text())["buildings"][0] for n in MODULES}
ALL = {(n, label): (a, b) for n, m in MODULES.items() for label, a, b in m.parts(PLANS[n])}
WALLS = ALL["walls", ""][0] + ALL["walls", "_west_bays_UNVERIFIED"][0]
EAST, WEST = Line((0.0, 2.18), 0), Line((0.0, 26.17), 180)
P = 7.31  # m: the pitch of the bays
EAST_BAYS = [5.58, 12.9, 20.2, *(64.06 - P * k for k in (4, 3, 2, 1, 0))]
WEST_BAYS = [57.45 - P * k for k in range(8)]


def everything():
    return [f for made, _ in ALL.values() for f in faces_of(made)]


def looks_down(f):
    return plane(f) is not None and plane(f)[0][2] < -0.5


def panes(line, z0, z1):
    """[(middle, half, sill, head)] of the glazed openings of a front whose sills lie between two
    heights; lights that only a mullion parts belong to one opening."""
    out = []
    for a, b, lo, hi, _ in openings(WALLS, line, 1.3):
        if not z0 < lo < z1:
            continue
        if out and a - out[-1][1] < 0.3:
            out[-1][1], out[-1][3] = b, max(hi, out[-1][3])
        else:
            out.append([a, b, lo, hi])
    return [((a + b) / 2, (b - a) / 2, lo, hi) for a, b, lo, hi in out]


class Solids(unittest.TestCase):
    def test_every_part_closes_and_looks_out(self):
        for key, (made, _) in ALL.items():
            with self.subTest(key):
                self.assertEqual(loose(faces_of(made))[:3], [])
                self.assertGreater(volume(faces_of(made)), 0)

    def test_every_single_solid_looks_out(self):
        for (name, label), (made, _) in ALL.items():
            for piece in islands(faces_of(made)):
                with self.subTest((name, label, bounds(piece))):
                    self.assertGreater(volume(piece, middle(piece)), 0)

    def test_no_face_of_one_part_flickers_with_another_part(self):
        """But underground, inside the Computing Center's wall, and under the hips' cap tiles."""
        flat = []
        for (_, label), (made, _) in ALL.items():
            for f in faces_of(made):
                b = bounds([f])
                hidden = b[2][1] < 138.3 or b[0][0] > 81.33
                if not hidden and not (label == "_tile_ends" and looks_down(f)):
                    flat.append(f)
        self.assertLess(len(shared_planes(flat, everything())), 3)  # two corners meet in a point

    def test_the_materials_are_those_in_use(self):
        used = {key.split()[-1] for made, _ in ALL.values() for key, faces in made if faces}
        used |= {rod[0] for _, rods in ALL.values() for rod in rods}
        self.assertEqual(used, set(materials.MATERIALS))

    def test_the_names_are_short_enough_for_blender(self):
        for name, label in ALL:
            self.assertLessEqual(len(f"SW_Schmitt_Hall_{name}{label}"), 50)  # and a tile's name

    def test_every_plan_has_its_module(self):
        """model.py runs in Blender only, so its table is read as text."""
        table = (FOLDER / "model.py").read_text().split("PARTS = {")[1].split("}")[0]
        self.assertEqual(set(re.findall(r'"(\w+)":', table)), set(MODULES))
        plans = {p.stem for p in FOLDER.glob("*.json")} - {"footprint"}
        self.assertEqual(plans, set(MODULES))

    def test_the_hall_stays_light(self):
        self.assertLess(sum(len(f) - 2 for f in everything()), 110000)

    def test_the_walls_stand_in_the_ground(self):
        """The ground of the quads lies between 138.45 and 138.75 along the walls."""
        for key in (("walls", ""), ("pavilion", ""), ("southend", ""), ("link", "")):
            self.assertLessEqual(bounds(faces_of(ALL[key][0]))[2][0], 138.05)

    def test_what_no_photograph_shows_carries_it_in_its_name(self):
        named = {label for _, label in ALL if "UNVERIFIED" in label}
        inferred = ["west_bays", "west_bays_trim", "door", "letters", "passage", "hood"]
        inferred += ["brackets", "downpipes", "east_wall"]
        self.assertEqual(named, {f"_{n}_UNVERIFIED" for n in inferred})
        (s0, s1), _, _ = bounds(faces_of(ALL["walls", "_west_bays_UNVERIFIED"][0]))
        self.assertAlmostEqual(s0, 9.935, delta=0.01)
        self.assertAlmostEqual(s1, 31.865, delta=0.01)

    def test_every_plan_tells_what_is_inferred(self):
        for name, plan in PLANS.items():
            with self.subTest(name):
                self.assertTrue(plan["evidence"])
                self.assertTrue(plan["unverified"])


class Fronts(unittest.TestCase):
    def test_eight_wide_windows_to_the_east(self):
        found = panes(EAST, 142.2, 142.6)
        self.assertEqual(len(found), 8)
        for (m, half, lo, hi), want in zip(found, EAST_BAYS, strict=True):
            self.assertAlmostEqual(m, want, delta=0.03)
            self.assertAlmostEqual(half, 3.18 - 0.07, delta=0.03)
            self.assertAlmostEqual(lo, 142.39, delta=0.03)
            self.assertAlmostEqual(hi, 145.34, delta=0.03)

    def test_nine_wide_windows_to_the_west(self):
        """A narrow bay beside the north corner, then eight; the last one is the ninth."""
        found = panes(WEST, 142.2, 142.6)[::-1]
        middles = sorted((-m for m, *_ in found), reverse=True)
        self.assertEqual(len(found), 9)
        for m, want in zip(middles, [64.165, *WEST_BAYS], strict=True):
            self.assertAlmostEqual(m, want, delta=0.03)

    def test_three_small_windows_in_every_bay_but_one(self):
        """The photograph of April 2023 shows a blank wall under the fourth full bay."""
        for line, bays in ((EAST, EAST_BAYS), (WEST, WEST_BAYS)):
            found = [abs(m) for m, *_ in panes(line, 139.5, 140.2)]
            for k, bay in enumerate(bays):
                n = sum(abs(m - bay) < 3.2 for m in found)
                self.assertEqual(n, 0 if line is WEST and k == 3 else 3, bay)

    def test_a_ribbon_of_lights_over_every_wide_window(self):
        for line, n in ((EAST, 8), (WEST, 9)):
            found = panes(line, 147.0, 147.4)
            self.assertEqual(len(found), n)
            self.assertAlmostEqual(found[0][3], 148.71, delta=0.03)

    def test_the_corner_bay_stands_back_between_its_piers(self):
        """The photograph of 2025: the wall round its windows stands as far back as its foot."""
        flat = [
            f
            for f in faces_of(WALLS, "wall")
            if {round(p[1], 3) for p in f} == {23.48} and min(p[2] for p in f) > 145.0
        ]
        (s0, s1), _, (_, z1) = bounds(flat)
        self.assertAlmostEqual(s0, -0.505, delta=0.02)
        self.assertAlmostEqual(s1, 2.505, delta=0.02)
        self.assertAlmostEqual(z1, 148.78, delta=0.02)


class Entrance(unittest.TestCase):
    def test_the_pavilion_as_measured(self):
        (s0, s1), (u0, _), _ = bounds(faces_of(ALL["pavilion", ""][0], "wall"))
        self.assertAlmostEqual(s0, 24.48, delta=0.06)
        self.assertAlmostEqual(s1, 30.33, delta=0.06)
        self.assertAlmostEqual(u0, -2.95, delta=0.06)

    def test_two_pairs_of_doors_on_the_sill(self):
        made = ALL["pavilion", ""][0]
        low = [f for f in faces_of(made, "glass") if min(p[2] for p in f) < 139.5]
        (s0, s1), _, (z0, z1) = bounds([f for f in low if max(p[1] for p in f) < -2.0])
        self.assertAlmostEqual((s0 + s1) / 2, 27.35, delta=0.04)
        self.assertGreater(z0, 138.73)
        self.assertLess(z1, 141.2)

    def test_the_name_reads_from_the_left(self):
        """Seen from the east, south is on the left."""
        letters = islands(faces_of(ALL["pavilion", "_letters"][0]))
        where = sorted(bounds(p)[0] for p in letters)
        self.assertGreaterEqual(len(where), 18)  # CONRAD J. SCHMITT HALL
        self.assertGreater(where[0][0], 24.48)
        self.assertLess(where[-1][1], 30.33)


class Heights(unittest.TestCase):
    def test_the_roofs_of_the_scan(self):
        seen = [
            f
            for key, (made, _) in ALL.items()
            if key[0] in ("roof", "link") and key[1] in ("",)
            for f in faces_of(made)
        ]
        for s, u, z in ((40, 4.0, 152.19), (40, 14.0, 150.52), (75, 14.0, 145.79)):
            with self.subTest((s, u)):
                self.assertAlmostEqual(height(seen, s, u), z, delta=0.06)

    def test_the_crest_runs_round_the_well(self):
        top = bounds(faces_of(ALL["roof", ""][0]))[2][1]
        self.assertAlmostEqual(top, 153.5, delta=0.2)

    def test_the_machines_stand_in_the_well(self):
        for piece in islands(faces_of(ALL["rooftop", "_machines"][0])):
            (s0, s1), (u0, u1), (z0, z1) = bounds(piece)
            self.assertGreater(s0, 2.5)
            self.assertLess(s1, 68)
            self.assertGreater(u0, 5)
            self.assertLess(u1, 24)
            self.assertGreater(z0, 150.4)
            self.assertLess(z1, 155.5)


class Joints(unittest.TestCase):
    def test_the_south_end_meets_finley_halls_bridge(self):
        """The bridge's own end lies 1 cm in front of the wall, or less, or in it."""
        s0 = bounds(faces_of(ALL["southend", ""][0], "wall"))[0][0]
        self.assertAlmostEqual(s0, -6.5, delta=0.011)
        from finleyhall import bridge

        plan = json.loads((SCRIPTED / "finleyhall" / "bridge.json").read_text())["buildings"][0]
        theirs, ours = frame(plan), frame(PLANS["walls"])
        (o, a, b) = (ours(0, 0, 0), ours(1, 0, 0), ours(0, 1, 0))
        points = [
            theirs(*p) for made in bridge.parts(plan)[:1] for f in faces_of(made[1]) for p in f
        ]
        s = [(p[0] - o[0]) * (a[0] - o[0]) + (p[1] - o[1]) * (a[1] - o[1]) for p in points]
        u = [(p[0] - o[0]) * (b[0] - o[0]) + (p[1] - o[1]) * (b[1] - o[1]) for p in points]
        self.assertGreater(max(s), -6.52)  # it reaches the wall
        self.assertLess(max(s), -6.2)
        ends = [v for v, w in zip(u, s, strict=True) if w > -6.6]
        self.assertGreater(min(ends), 11.72)
        self.assertLess(max(ends), 19.62)

    def test_the_link_reaches_the_computing_centers_wall(self):
        """The old model of that hall has its south wall at s 81.32."""
        (s0, s1), _, _ = bounds(faces_of(ALL["link", ""][0]))
        self.assertLess(s0, 69.31)
        self.assertAlmostEqual(s1, 81.36, delta=0.05)

    def test_one_walks_under_the_link(self):
        down = [
            f
            for f in faces_of(ALL["link", ""][0])
            if len({round(p[2], 3) for p in f}) == 1 and 140 < f[0][2] < 142
        ]
        self.assertAlmostEqual(min(f[0][2] for f in down), 141.63, delta=0.05)

    def test_the_grey_doors_stand_on_their_sills(self):
        for key, (z0, z1) in {
            ("walls", ""): (138.73, 141.0),
            ("southend", "_door_UNVERIFIED"): (138.64, 140.96),
        }.items():
            _, _, (lo, hi) = bounds(faces_of(ALL[key][0], "door"))
            self.assertAlmostEqual(lo, z0, delta=0.02)
            self.assertAlmostEqual(hi, z1, delta=0.12)


class Old(unittest.TestCase):
    RULES = json.loads((FOLDER / "footprint.json").read_text())["supersede"]

    def test_the_rules_are_sound(self):
        self.assertEqual(len(supersede.check_volumes(self.RULES["volumes"])), 3)

    def test_the_ring_takes_only_what_stood_on_this_hall(self):
        keep = re.compile(self.RULES["volumes"][1]["keep"][0])
        # the auditorium's window sills share the mesh of the old pavilion's stone cap
        shared = "OK_Schmitt_pavilion_plinth_cast_stone_cap"
        self.assertNotIn(shared, self.RULES["volumes"][0]["meshes"])
        for name in ("Roof_vent", "el_vent_hoods", "CCOM_Win_Wing_A_frame", shared):
            self.assertIsNone(keep.search(name), name)
        for name in (
            "Terrain_LiDAR_DTM_1m_pf",
            "SW_ground_quads_concrete_-1_0",
            "Tree_PinOak_LOD1",
            "SW_Schmitt_Hall_walls_-1_0",
            "SW_Finley_Hall_walls_walls",
            "OK_Schmitt_entrance_walk_lawn_embankment",
        ):
            self.assertIsNotNone(keep.search(name), name)

    def test_the_ring_covers_the_hall_with_space_to_spare(self):
        ring, at = self.RULES["volumes"][1]["ring"], frame(PLANS["walls"])
        for s, u in [*PLANS["walls"]["ring"], *PLANS["southend"]["ring"][:2]]:
            x, y = at(s, u, 0)[:2]
            self.assertTrue(geom.inside(ring, x, y), (s, u))
            self.assertGreater(geom.line_distance(ring, x, y, True), 1.0)

    def test_the_quads_volumes_keep_this_hall(self):
        quads = json.loads((SCRIPTED / "quads" / "footprint.json").read_text())["supersede"]
        for v in quads["volumes"]:
            if v.get("scripted") and any("Finley_Hall" in k for k in v.get("keep", [])):
                kept = any(re.search(k, "SW_Schmitt_Hall_walls_-1_0") for k in v["keep"])
                self.assertTrue(kept, v["name"])


if __name__ == "__main__":
    unittest.main()
