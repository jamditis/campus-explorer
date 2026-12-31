"""The Delta filling station on Valley Road: that every part of it is a closed solid that looks out,
that roofs and signs stand at the measured heights, that its flags read the right way round, and
that its yard meets the road and keeps off the neighbours."""

import json
import re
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
import plainhouse  # noqa: E402
import solids  # noqa: E402
from deltastation import feathers, materials, model  # noqa: E402

FOLDER = SCRIPTED / "deltastation"
PLANS = {p["name"]: p for p in json.loads((FOLDER / "station.json").read_text())["buildings"]}
ALL = {
    (name, label): (faces, rods)
    for name, plan in PLANS.items()
    for label, faces, rods in model.pieces(plan)
}
# film on a board or on cloth
FLAT = {k for k in ALL if "letters" in k[1] or k[1].startswith("_flag_")}


def span(key, axis):
    at = [p[axis] for ring in solids.faces_of(ALL[key][0]) for p in ring]
    return min(at), max(at)


class Solids(unittest.TestCase):
    def test_every_part_but_the_film_closes_and_looks_out(self):
        for key, (made, _) in ALL.items():
            if key in FLAT:
                continue
            faces = solids.faces_of(made)
            with self.subTest(key):
                self.assertEqual(solids.loose(faces)[:3], [])
                for piece in solids.islands(faces):
                    corner = tuple(b[0] for b in solids.bounds(piece))
                    self.assertGreater(solids.volume(piece, corner), 0, corner)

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

    def test_the_place_stays_light(self):
        every = [f for made, _ in ALL.values() for f in solids.faces_of(made)]
        self.assertLess(sum(len(f) - 2 for f in every), 14000)


class Measured(unittest.TestCase):
    """What the photographs and the laser scan have, in metres (heights over NAVD88)."""

    def test_heights(self):
        for key, z in (
            (("Canopy", "_walls"), 85.97),
            (("Shop", "_mansard"), 85.2),
            (("Yard", "_main_sign_post"), 84.25),
            (("Yard", "_south_sign"), 85.34),
        ):
            with self.subTest(key):
                self.assertAlmostEqual(span(key, 2)[1], z, delta=0.1)

    def test_a_car_passes_under_the_canopy(self):
        pumps = span(("Pumps", "_pumps"), 2)[1]
        self.assertGreater(span(("Canopy", "_ceiling"), 2)[0] - pumps, 1.5)
        self.assertGreater(span(("Canopy", "_ceiling"), 2)[0] - 80.44, 4.2)

    def test_what_no_photograph_shows_says_so(self):
        labels = {name + label for name, label in ALL}
        for part in (
            "Shop_back",
            "Shop_boards",
            "Canopy_canopy_lamp",
            "Yard_main_sign_south",
            "Yard_main_sign_letters_south",
            "Yard_south_sign_letters",
        ):
            self.assertIn(part + "_UNVERIFIED", labels)


class Neighbours(unittest.TestCase):
    def test_every_window_stands_in_its_wall(self):
        # a window told by itself has its sill as a height in the model, not over the floor
        near = json.loads((FOLDER / "neighbours.json").read_text())["buildings"]
        for house in (h for h in near if h["style"] == "plain_house"):
            blocks = plainhouse.blocks_of(house)
            rows = plainhouse.rows(house, blocks, [])
            self.assertTrue(rows, house["name"])
            for wall, place, (low, high), _ in rows:
                with self.subTest((house["name"], wall.face, place)):
                    self.assertGreater(low, house["floor"])
                    self.assertLess(high, wall.block.wall_top(wall.face, place))


class Words(unittest.TestCase):
    def test_no_telephone_number_and_no_name_of_the_shop_or_the_charity(self):
        words = [v["text"] for p in PLANS.values() for v in p.get("signs", [])]
        words += [w["text"] for f in PLANS["Yard"]["feathers"] for w in f["words"]]
        self.assertFalse([w for w in words if re.search(r"\d{3}\D?\d{3,4}", w)])
        self.assertLessEqual(
            set(words),
            {"WE ARE OPEN", "OIL CHANGE", "SUSPENSION", "NEW TIRES", "BRAKES", "BRAKES & TIRES"}
            | {"ELTA", "DIESEL", "2", "3", "3.25", "3.35", "Regular", "Cash", "Credit"}
            | {"REGULAR", "CASH", "CREDIT", "Clothes", "& Shoes", "BRAKE", "OPEN", "NOW"},
        )

    def test_a_flag_shows_its_print_mirrored_from_behind(self):
        flag = feathers.Flag(PLANS["Yard"]["feathers"][0])
        front, back = flag.film([(0, 0), (1, 0), (0, 1)], 0.06)
        self.assertEqual([round(p[2], 6) for p in front], [round(p[2], 6) for p in back[::-1]])
        for a, b in zip(front, back[::-1], strict=True):
            self.assertAlmostEqual(sum((x - y) ** 2 for x, y in zip(a, b, strict=True)), 0.12**2)

    def test_the_film_lies_over_the_cloth(self):
        for v in PLANS["Yard"]["feathers"]:
            flag = feathers.Flag(v)
            for word in v["words"]:
                for ring in feathers.letters(flag, word):
                    for a, z in ring:
                        low, high = flag.edges(z / flag.high)
                        self.assertTrue(low < a < high, (word["text"], a, z))


class Ground(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lay = layout.load(FOLDER)

    def test_tiles_of_its_own_and_what_it_claims(self):
        self.assertTrue(self.lay["own_tiles"])
        self.assertEqual(self.lay["claim"], ["interchange"])

    def test_the_yard_is_open_to_the_road(self):
        # the asphalt runs along the carriageway's edge from one mouth to the other, and no kerb
        # shuts it
        yard = next(s for s in self.lay["surfaces"] if s["name"] == "delta yard")
        for x, y in ((501.4, 902.1), (511.5, 926.6), (521.8, 951.5)):
            near = geom.line_distance(yard["ring"], x, y, closed=True)
            self.assertTrue(geom.inside(yard["ring"], x, y) or near < 0.3, (x, y, near))
        self.assertEqual(self.lay["curbs"], [])

    def test_no_tree_stands_in_the_yard(self):
        yard = next(s for s in self.lay["surfaces"] if s["name"] == "delta yard")
        for p in self.lay["points"]:
            if p["kind"] == "tree":
                self.assertFalse(geom.inside(yard["ring"], *p["at"]), p["name"])


if __name__ == "__main__":
    unittest.main()
