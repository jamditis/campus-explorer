"""University Hall from outside: what the airborne scan (2023) and the photographs with solved
cameras say, checked on the finished faces; and that every part closes."""

import json
import math
import re
import sys
import unittest
from importlib import import_module
from pathlib import Path

SCRIPTED = Path(__file__).resolve().parents[2] / "blender" / "scripted"
sys.path[:0] = [str(Path(__file__).parent), str(SCRIPTED)]

import geom  # noqa: E402
import supersede  # noqa: E402
from facade.lines import frame  # noqa: E402
from solids import bounds, faces_of, islands, loose, middle, shared_planes, volume  # noqa: E402
from universityhallexterior import materials  # noqa: E402

FOLDER = SCRIPTED / "universityhallexterior"
NAMES = sorted(p.stem for p in FOLDER.glob("*.json") if p.stem != "footprint")
PLANS = {n: json.loads((FOLDER / f"{n}.json").read_text())["buildings"][0] for n in NAMES}
MODULES = {n: import_module(f"universityhallexterior.{n}") for n in NAMES}
ALL = {(n, label): (a, b) for n, m in MODULES.items() for label, a, b in m.parts(PLANS[n])}
VOLUME = json.loads((FOLDER / "footprint.json").read_text())["supersede"]["volumes"][0]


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
        whole = [f for parts, _ in ALL.values() for f in faces_of(parts)]
        self.assertEqual(shared_planes(whole, whole)[:20], [])

    def test_the_materials_are_those_in_use(self):
        used = {k.removeprefix("round ") for parts, _ in ALL.values() for k, f in parts if f}
        self.assertEqual(used, set(materials.MATERIALS))

    def test_the_names_are_short_enough_for_blender(self):
        for name, label in ALL:
            self.assertLessEqual(len(f"SW_University_Hall_{name}{label}"), 63)

    def test_the_building_stays_light(self):
        rings = [f for parts, _ in ALL.values() for f in faces_of(parts)]
        self.assertLess(sum(len(r) - 2 for r in rings), 150_000)

    def test_what_no_photograph_shows_says_so_in_its_name(self):
        hidden = {name + label for name, label in ALL if label.endswith("_UNVERIFIED")}
        self.assertEqual(hidden, {"belfry_steel_UNVERIFIED"})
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


class Place(unittest.TestCase):
    def test_the_model_builds_every_plan(self):
        """model.py needs Blender, so its list is read as text."""
        text = (FOLDER / "model.py").read_text()
        self.assertEqual(set(re.findall(r'"(\w+)": \w+[,}]', text)), set(NAMES))

    def test_all_parts_share_one_frame(self):
        self.assertEqual(len({json.dumps(p["frame"]) for p in PLANS.values()}), 1)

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
