"""The three places on US 46 below Overlook Terrace: that every part of their buildings is a closed
solid that looks out, that the roofs and signs stand at the measured heights, and that the plan of
the car parks keeps off the walls beside it."""

import json
import math
import sys
import types
import unittest
from pathlib import Path

SCRIPTED = Path(__file__).resolve().parents[2] / "blender" / "scripted"
sys.path[:0] = [str(Path(__file__).parent), str(SCRIPTED)]
for _name in ("bmesh", "bpy", "mathutils", "kit", "ground"):
    sys.modules.setdefault(_name, types.ModuleType(_name))
for _name in ("sheet_material", "sheet_uvs"):  # the facades' mesh maker takes them by name
    if not hasattr(sys.modules["ground"], _name):
        setattr(sys.modules["ground"], _name, None)

import geom  # noqa: E402
import layout  # noqa: E402
import solids  # noqa: E402
from facade import fittings, flathall  # noqa: E402
from route46 import materials, model, sheets, signs  # noqa: E402

FOLDER = SCRIPTED / "route46"
BUILDERS = {"blocks": flathall, "parts": fittings, "roofs": sheets, "signs": signs}
PLANS = {
    plan["name"]: plan
    for f in ("hotpot", "mcdonalds", "station")
    for plan in json.loads((FOLDER / f"{f}.json").read_text())["buildings"]
}
ALL = {
    (name, key, label): (faces, rods)
    for name, plan in PLANS.items()
    for key, builder in BUILDERS.items()
    if key in plan
    for label, faces, rods in builder.parts(plan)
}
LETTERS = {k for k in ALL if "letters" in k[2]}  # flat faces, as film on a board


def top(name, label):
    return max(p[2] for k, (made, _) in ALL.items() if k[0] == name and k[2] == label
               for ring in solids.faces_of(made) for p in ring)  # fmt: skip


class Names(unittest.TestCase):
    def test_an_object_with_a_guess_in_it_says_so(self):
        # AGENTS.md rule 2: the sides that no photograph shows, and sizes scaled from a photograph
        names = {n + label for n, plan in PLANS.items() for label, _, _ in model.pieces(plan)}
        for part in ("HotPot_walls", "HotPot_sign_boards", "HotPot_sign_letters"):
            self.assertIn(part + "_UNVERIFIED", names)
        for part in ("McDonalds_walls", "Station_shop_walls"):
            self.assertIn(part + "_UNVERIFIED", names)
        self.assertIn("Station_canopy_walls", names, "its roof is measured")


class Solids(unittest.TestCase):
    def test_every_part_but_the_letters_closes(self):
        for key, (made, _) in ALL.items():
            if key not in LETTERS:
                with self.subTest(key):
                    self.assertEqual(solids.loose(solids.faces_of(made))[:3], [])

    def test_every_solid_looks_out(self):
        for key, (made, _) in ALL.items():
            if key in LETTERS:
                continue
            for piece in solids.islands(solids.faces_of(made)):
                box = solids.bounds(piece)
                with self.subTest((key, box)):
                    self.assertGreater(solids.volume(piece, tuple(b[0] for b in box)), 0)

    def test_no_two_materials_share_a_plane(self):
        for name in PLANS:
            flats = [
                (key.split()[-1], ring)
                for k, (made, _) in ALL.items()
                if k[0] == name
                for key, rings in made
                for ring in rings
            ]
            every = [ring for _, ring in flats]
            found = set(solids.shared_planes(every, every))
            for key in {k for k, _ in flats}:
                found -= set(solids.shared_planes([r for k, r in flats if k == key], every))
            with self.subTest(name):
                self.assertEqual(sorted(found)[:4], [])

    def test_the_materials_are_those_in_use(self):
        used = {key.split()[-1] for made, _ in ALL.values() for key, faces in made if faces}
        used |= {rod[0] for _, rods in ALL.values() for rod in rods}
        self.assertEqual(used, set(materials.MATERIALS))

    def test_the_places_stay_light(self):
        every = [f for made, _ in ALL.values() for f in solids.faces_of(made)]
        self.assertLess(sum(len(f) - 2 for f in every), 14000)


class Heights(unittest.TestCase):
    """What the laser scan has, in metres over sea level (NAVD88)."""

    def test_roofs_and_signs(self):
        for name, label, z in (
            ("HotPot", "_roof", 98.0),
            ("McDonalds", "_beams", 95.3),
            ("McDonalds_sign", "_arches", 98.1),
            ("Station_shop", "_roof", 98.1),
            ("Station_canopy", "", 92.4),
        ):
            with self.subTest(name):
                self.assertAlmostEqual(top(name, label), z, delta=0.15)


class Arches(unittest.TestCase):
    V = {"at": [0, 0, 10], "toward": 0, "wide": 3.0, "high": 3.4, "pen": 0.4, "deep": 0.5}

    def test_they_are_as_wide_and_high_as_the_plan_says(self):
        s, u, z = zip(*(p for ring in signs.arches(self.V) for p in ring), strict=True)
        self.assertAlmostEqual(max(s) - min(s), 3.0, delta=0.02)
        self.assertAlmostEqual(max(z), 13.4, delta=0.02)
        self.assertAlmostEqual(max(u) - min(u), 0.5, places=6)


class Ground(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lay = layout.load(FOLDER)

    def test_tiles_of_its_own_and_what_it_claims(self):
        self.assertTrue(self.lay["own_tiles"])
        self.assertEqual(self.lay["claim"], ["interchange", "cloveeast"])

    def test_it_keeps_off_the_walls_below_clove_road(self):
        plan = json.loads((SCRIPTED / "cloveeast" / "road.json").read_text())
        names = "ce hotel wall", "ce north wall"
        walls = [[p[:2] for p in b["line"]] for b in plan["buildings"] if b["name"] in names]
        self.assertEqual(len(walls), 2)
        for x, y, *_ in geom.resample(self.lay["footprint"], 0.5, True):
            for line in walls:
                near = min(math.dist((x, y), p[:2]) for p in geom.resample(line, 0.5))
                self.assertGreater(near, 0.6, (x, y))

    def test_no_barrier_of_the_highway_shuts_the_drives(self):
        # the interchange's plan ran one along the road before the station's two drives; the
        # aerial of 2020 has none there
        plan = json.loads((SCRIPTED / "interchange" / "vn_roads.json").read_text())
        ring = self.lay["footprint"]
        for b in (b for b in plan["roadworks"]["barriers"] if b["on"] == "us46"):
            near = min(
                0 if geom.inside(ring, *p[:2]) else geom.line_distance(ring, *p[:2], closed=True)
                for p in geom.resample(b["path"], 1.0)
            )
            self.assertGreater(near, 6, b["name"])


if __name__ == "__main__":
    unittest.main()
