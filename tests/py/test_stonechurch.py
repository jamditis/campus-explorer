"""The stone church on Mount Hebron Road: that its walls, roofs and what stands round it are closed
solids that look out, that tower, spire and gables stand at the measured heights, that stones keep
off the openings, and that nothing grows in the road or the walls."""

import json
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
from stonechurch import materials, model, pointed, stones  # noqa: E402

FOLDER = SCRIPTED / "stonechurch"
PLANS = {p["name"]: p for p in json.loads((FOLDER / "church.json").read_text())["buildings"]}
ALL = {
    (name, label): (faces, rods)
    for name, plan in PLANS.items()
    for label, faces, rods in model.pieces(plan)
}


def span(label, axis, name="Church"):
    at = [p[axis] for ring in solids.faces_of(ALL[name, label][0]) for p in ring]
    return min(at), max(at)


class Solids(unittest.TestCase):
    def test_every_part_but_the_film_closes_and_looks_out(self):
        # stones, leads and courses of shingles are skins, open toward the body they lie on
        for key, (made, _) in ALL.items():
            if key[1].startswith(("_film", "_shingles")):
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
                if k[0] == name and not k[1].startswith("_shingles")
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

    def test_the_church_stays_within_its_count(self):
        every = [f for made, _ in ALL.values() for f in solids.faces_of(made)]
        self.assertLess(sum(len(f) - 2 for f in every), 120000)


class Openings(unittest.TestCase):
    def test_heads_are_convex_and_meet_at_the_crown(self):
        for head in (pointed.lancet, pointed.depressed):
            ring = head(0.0, 2.0, 0.0, 2.0, 3.2)
            with self.subTest(head.__name__):
                self.assertEqual(max(ring, key=lambda p: p[1]), (1.0, 3.2))
                for o, p, q in zip(ring[-1:] + ring[:-1], ring, ring[1:] + ring[:1], strict=True):
                    turn = (p[0] - o[0]) * (q[1] - p[1]) - (p[1] - o[1]) * (q[0] - p[0])
                    self.assertGreaterEqual(turn, -1e-9, p)

    def test_the_face_of_a_wall_is_whole(self):
        # what the wall, its frames and its panes cover together is the wall's own outline
        for name, plan in PLANS.items():
            for wall in plan.get("walls", []):
                whole = sum(stones.area(r) for r in wall.get("fields", [wall["ring"]]))
                made = sum(stones.area(p.ring) for p in pointed.pieces(wall))
                self.assertAlmostEqual(made, whole, 3, name)
                self.assertAlmostEqual(stones.area(wall["ring"]), whole, delta=0.005, msg=name)

    def test_an_opening_takes_its_part_of_a_stone(self):
        stone = [(0, 0), (2, 0), (2, 1), (0, 1)]
        left = stones.outside(stone, [(1, -1), (3, -1), (3, 3), (1, 3)])
        self.assertAlmostEqual(sum(stones.area(r) for r in left), 1.0)
        self.assertEqual(stones.outside(stone, [(5, 5), (6, 5), (6, 6)]), [stone])


class Measured(unittest.TestCase):
    """What the photographs and the laser scan have, in metres (heights over NAVD88)."""

    def test_heights(self):
        for label, z in (("_spire", 129.72), ("_masonry_tower", 118.33), ("_hall_roof", 118.35)):
            with self.subTest(label):
                self.assertAlmostEqual(span(label, 2)[1], z, delta=0.1)

    def test_the_spire_stands_on_the_tower(self):
        for axis in (0, 1):
            tower = (1.0 + 4.65) / 2 if axis == 0 else (0.0 + 3.7) / 2
            self.assertAlmostEqual(sum(span("_spire_point", axis)) / 2, tower, delta=0.05)

    def test_the_steps_lead_up_to_the_door(self):
        self.assertAlmostEqual(span("_steps", 2)[1], 109.45, delta=0.05)

    def test_what_no_photograph_shows_says_so(self):
        labels = {label for _, label in ALL}
        for part in ("tower_north", "body_north", "west_bay", "north_wing", "hall_north"):
            self.assertIn(f"_masonry_{part}_UNVERIFIED", labels)

    def test_the_sign_is_a_plain_board(self):
        for plan in PLANS.values():
            self.assertNotIn("signs", plan)


class Ground(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lay = layout.load(FOLDER)

    def test_tiles_of_its_own(self):
        self.assertTrue(self.lay["own_tiles"])

    def test_no_tree_stands_in_a_road_or_the_church(self):
        plan = PLANS["Church"]
        c, n = plan["frame"]["toward"]
        roads = [s for s in self.lay["surfaces"] if s["kind"] == "asphalt"]
        self.assertTrue(roads)
        for p in self.lay["points"]:
            if p["kind"] != "tree":
                continue
            for road in roads:
                self.assertFalse(geom.inside(road["ring"], *p["at"]), p["name"])
            x, y = (a - b for a, b in zip(p["at"], plan["frame"]["origin"], strict=True))
            s, u = x * c + y * n, y * c - x * n
            self.assertFalse(0.5 < s < 37.4 and 0 < u < 12.9, (p["name"], s, u))


if __name__ == "__main__":
    unittest.main()
