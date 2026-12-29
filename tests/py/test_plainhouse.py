"""Plain houses (plainhouse.py): closed solids that look out, their roofs at the heights the plan
gives, few triangles, and windows and doors that lie on their walls."""

import json
import math
import sys
import unittest
from pathlib import Path

SCRIPTED = Path(__file__).resolve().parents[2] / "blender" / "scripted"
sys.path[:0] = [str(Path(__file__).parent), str(SCRIPTED)]

import plainhouse  # noqa: E402
from facade.lines import Line  # noqa: E402
from solids import bounds, faces_of, height, islands, loose, middle, openings, volume  # noqa: E402

FOOT = "_foundation_UNVERIFIED"
PLAIN = {
    "name": "plain",
    "frame": {"origin": [100, 200], "toward": [0, 1]},
    "foot": 50.0,
    "floor": 50.6,
    "wall": "white",
    "roof": "roof_mid_grey",
    "blocks": [
        {"s": [0, 10], "u": [0, 8], "eaves": 55.6, "ridge": 58.4},
        {
            "s": [3, 7],
            "u": [-1.8, 0.6],
            "roof": "shed",
            "eaves": [53.0, 53.6],
            "posts": [[3.3, -1.5], [6.7, -1.5]],
        },
    ],
    "doors": [{"face": "front", "at": 5, "porch": 2.15}],
    "chimneys": [{"at": [8, 4], "size": [0.6, 0.8], "top": 59.2}],
}
FULL = PLAIN | {
    "base": "foundation",
    "blocks": [
        {"s": [0, 10], "u": [0, 8], "eaves": [56, 55.5], "ridge": 59, "peak": 4.4},
        {"s": [6, 9.5], "u": [-2.5, 4], "along": "u", "eaves": 55.8, "ridge": 57.6},
        {"s": [-3.5, 0.9], "u": [1, 7], "roof": "shed", "along": "u", "eaves": [52.6, 53.7]},
        {"s": [0, 5.8], "u": [-2, 0.8], "roof": "shed", "eaves": [52.8, 53.8]},
        {"s": [2, 4], "u": [5.2, 7.6], "along": "u", "foot": 55.6, "eaves": 57, "ridge": 57.8},
        {"s": [10, 15], "u": [2, 7], "roof": "hip", "along": "u", "eaves": 53, "ridge": 54.5},
        {"s": [15, 21], "u": [1, 8], "roof": "hip", "eaves": 53.2, "ridge": 55},
        {"s": [7, 9.8], "u": [7, 10], "roof": "flat", "eaves": 53},
        {"s": [0, 6], "u": [12, 18], "roof": "cross", "eaves": 53, "ridge": 55},
    ],
    "doors": [
        {"face": "front", "at": 3, "porch": 2.2},
        {"face": "back", "at": 5.5, "ground": 49.6},
        {"face": "front", "block": 5, "at": 12.5, "kind": "garage"},
        {"face": "left", "block": 2, "at": 5},
        {"face": "right", "at": 5.5, "z": 50.6},
    ],
    "chimneys": [
        {"at": [9, 4.4], "size": [0.6, 0.9], "top": 60},
        {"at": [-4, 3], "size": [0.8, 0.8], "top": 58},
    ],
}
FULL["blocks"][0]["bends"] = [[1.5, 57.6]]
FULL["blocks"][3]["posts"] = [[0.3, -1.7], [5.5, -1.7]]
FULL["blocks"][4]["face"] = "back"
FULL["blocks"][6] |= {"ends": [16.5, 19], "deck": [3, 6]}

FRONT = Line((0, 0.3), 0)  # just before the wall, which stands 0.35 inside the roof's edge


def made(house):
    return {label: pieces for label, pieces, _ in plainhouse.parts(house)}


class PlainHouse(unittest.TestCase):
    def test_every_piece_is_a_closed_solid_that_looks_out(self):
        for house in (PLAIN, FULL):
            groups = made(house)
            groups["_shell"] += groups.pop(FOOT, [])  # the walls stand on it: one solid
            for label, pieces in groups.items():
                for solid in islands(faces_of(pieces)):
                    with self.subTest(house=house["name"], label=label, at=bounds(solid)):
                        self.assertEqual(loose(solid), [])
                        self.assertGreater(volume(solid, middle(solid)), 0)

    def test_the_roofs_lie_where_the_plan_says(self):
        roofs = faces_of(made(FULL)["_shell"])
        for s, u, z in (
            (1, 4.4, 59.0),  # the ridge
            (1, 1.5, 57.6),  # the bend before it
            (9.9, 7.9, 55.6),  # low behind
            (7.75, -2.4, 57.6),  # the wing's ridge runs along u
            (-3.4, 3, 52.62),  # a shed roof is high at the house
            (3, 7.5, 57.8),  # the dormer
            (12.5, 4.5, 54.5),  # a square hip is a pyramid
            (18, 4.5, 55.0),  # and one with a flat top
            (17, 5.5, 55.0),
            (15.75, 4.5, 54.1),
            (3, 12.1, 55.0),  # two gables that cross
            (0.1, 15, 55.0),
        ):
            with self.subTest(s=s, u=u):
                self.assertAlmostEqual(height(roofs, s, u), z, delta=0.05)

    def test_the_height_of_a_block_is_that_of_its_faces(self):
        for plan in FULL["blocks"]:
            if plan.get("roof") == "cross":
                continue
            block = plainhouse.Block(plan, FULL)
            roof = [ring for _, ring in plainhouse.slab(block, "roof", "trim")]
            (s0, s1), (u0, u1) = block.s, block.u
            for i, j in ((0.13, 0.21), (0.37, 0.81), (0.61, 0.33), (0.87, 0.58)):
                s, u = s0 + i * (s1 - s0), u0 + j * (u1 - u0)
                self.assertAlmostEqual(block.height(s, u), height(roof, s, u), places=6)

    def test_the_masonry_foot_ends_just_under_the_ground_floor(self):
        """Also on a slope, where the floor lies far over the ground of the low side: a wall that
        runs into the lawn there without a foot makes the house look sunk."""
        for floor, top in ((50.6, 50.4), (52.3, 52.1), (50.3, 50.35)):
            house = PLAIN | {"base": "foundation", "floor": floor, "chimneys": [], "doors": []}
            pieces = made(house)
            wall = [z for f in dict(pieces["_shell"])["white"] for _, _, z in f]
            self.assertAlmostEqual(min(wall), top, places=6)
            foot = [z for _, some in pieces[FOOT] for f in some for _, _, z in f]
            self.assertAlmostEqual(max(foot), top, places=6)

    def test_no_foot_reaches_into_the_top_of_its_wall(self):
        for area in ("valleyhouses", "valleybank"):
            plan = json.loads((SCRIPTED / area / "houses.json").read_text(encoding="utf-8"))
            for house in plan["buildings"]:
                if not house.get("base"):
                    continue
                self.assertIn("foundation", house["unverified"], house["name"])
                floor = house.get("floor", house["foot"] + plainhouse.LIFT)
                for block in plainhouse.blocks_of(house):
                    if "posts" in block.plan or "foot" in block.plan:
                        continue
                    faces = plainhouse.body(block, "white", "base", floor)
                    foot = max(z for key, f in faces if key == "base" for _, _, z in f)
                    top = [z for key, f in faces if key == "white" for _, _, z in f]
                    wall = min(z for z in top if z > foot + 1e-6)
                    self.assertAlmostEqual(min(top), foot, places=6, msg=house["name"])
                    self.assertGreater(wall - foot, 1.0, house["name"])

    def test_the_guessed_foot_is_no_part_of_the_measured_shell(self):
        pieces = made(PLAIN | {"base": "foundation"})
        self.assertNotIn("foundation", dict(pieces["_shell"]))
        self.assertEqual(set(dict(pieces[FOOT])), {"foundation"})
        self.assertIn("base", dict(pieces["_openings_UNVERIFIED"]), "steps are paving")
        # so that the site build takes its underside for no paving (pave.mjs, NOT_PAVING)
        self.assertIn("wall", plainhouse.MATERIALS["foundation"][1])

    def test_every_house_on_valley_road_stands_on_a_masonry_foot(self):
        for area in ("valleyhouses", "valleybank"):
            plan = json.loads((SCRIPTED / area / "houses.json").read_text(encoding="utf-8"))
            for house in plan["buildings"]:
                if house.get("style") == "plain_house" and " house " in house["name"]:
                    self.assertEqual(house.get("base"), "foundation", house["name"])

    def test_roofs_and_chimneys_end_in_the_air_and_no_house_goes_deep_into_the_ground(self):
        """In every plan of the campus: a chimney with its top at 0 went 109 m down (#729)."""
        checked = 0
        for path in sorted(SCRIPTED.glob("*/houses.json")):
            for house in json.loads(path.read_text(encoding="utf-8"))["buildings"]:
                if house.get("style") != "plain_house":
                    continue
                checked += 1
                blocks = plainhouse.blocks_of(house)
                for b in blocks:  # an eave under the ground makes a tent of a wing's roof
                    if "foot" not in b.plan:  # a dormer's is low over the roof it stands in
                        low = min(z for _, z in b.line)
                        self.assertGreater(low, b.foot + 1.5, house["name"])
                for c in house.get("chimneys", ()):
                    roofs = [h for b in blocks if (h := b.height(*c["at"])) is not None]
                    self.assertGreater(c["top"], max(roofs, default=house["foot"]), house["name"])
                faces = (
                    f
                    for _, groups, _ in plainhouse.parts(house)
                    for _, some in groups
                    for f in some
                )
                deep = min(z for face in faces for _, _, z in face)
                self.assertGreater(deep, house["foot"] - 3.5, house["name"])
        self.assertGreater(checked, 40)

    def test_a_plain_house_has_few_triangles(self):
        self.assertLessEqual(plainhouse.triangles(PLAIN), 260)
        self.assertLessEqual(plainhouse.triangles(PLAIN | {"blocks": PLAIN["blocks"][:1]}), 230)
        shed = PLAIN | {"blocks": PLAIN["blocks"][:1], "windows": False, "chimneys": []}
        shed["doors"] = [{"face": "front", "at": 5, "kind": "garage"}]
        self.assertLessEqual(plainhouse.triangles(shed), 50)

    def test_windows_and_the_door_lie_on_the_front_clear_of_each_other(self):
        pieces = made(PLAIN)["_openings_UNVERIFIED"]
        front = openings(pieces, FRONT)
        self.assertEqual(len(front), 5)  # two beside the door, three above
        door = openings(pieces, FRONT, what=("door",))
        self.assertEqual(len(door), 1)
        for a0, a1, z0, z1, _ in front:
            self.assertGreater(a0, 0.25)
            self.assertLess(a1, 9.75)
            self.assertLess(z1, 55.6)
            if z0 < 53:
                self.assertTrue(a1 < door[0][0] - 0.1 or a0 > door[0][1] + 0.1)

    def test_no_window_stands_in_a_wing_or_out_of_its_wall(self):
        house = FULL | {"most": 99}
        blocks = plainhouse.blocks_of(house)
        for wall, place, (z0, z1), wide in plainhouse.rows(house, blocks, []):
            for k in (-0.5, 0.5):
                self.assertLess(z1, wall.block.wall_top(wall.face, place + k * wide))
                s, u = wall.spot(place + k * wide, 0.1)
                for block in blocks:
                    if (
                        block is wall.block
                        or "posts" in block.plan
                        or (h := block.height(s, u)) is None
                    ):
                        continue
                    (s0, s1), (u0, u1) = block.walls()
                    if s0 < s < s1 and u0 < u < u1:
                        self.assertTrue(z0 > h or z1 < block.foot, (wall.face, place, z0, h))

    def test_a_plan_may_tell_its_windows(self):
        block = PLAIN["blocks"][0] | {
            "windows": {"front": [[2, 51.4, 1.2, 1.5]], "left": 0, "right": 0, "back": 0}
        }
        panes = openings(
            made(PLAIN | {"blocks": [block], "doors": []})["_openings_UNVERIFIED"], FRONT
        )
        self.assertEqual([round(v, 2) for v in panes[0][:4]], [1.5, 2.5, 51.5, 52.8])
        self.assertEqual(len(panes), 1)

    def test_the_outline_runs_round_the_walls_in_the_model(self):
        ring = plainhouse.outline(PLAIN)
        area = (
            sum(a[0] * b[1] - a[1] * b[0] for a, b in zip(ring, ring[1:] + ring[:1], strict=True))
            / 2
        )
        self.assertAlmostEqual(area, 9.5 * 7.3, delta=0.1)
        self.assertIn((99.65, 200.25), ring)  # s runs north here, and u to the left of it, west

    def test_a_round_porch_is_closed_and_the_outline_goes_round_it(self):
        tower = {"at": [10, 2], "r": 2, "top": 56, "bands": [[52.4, 53.2]], "core": "glass"}
        house = PLAIN | {"rounds": [tower], "windows": False, "doors": []}
        pieces = made(house)
        for made_of in pieces.values():
            for solid in islands(faces_of(made_of)):
                self.assertEqual(loose(solid), [])
                self.assertGreater(volume(solid, middle(solid)), 0)
        self.assertAlmostEqual(height(faces_of(pieces["_shell"]), 11.7, 2), 56.0)
        plain = plainhouse.triangles(house | {"rounds": []})
        self.assertEqual(plainhouse.triangles(house) - plain, 3 * 36)
        self.assertIn((100.0, 212.0), plainhouse.outline(house))

    def test_the_boards_of_a_timber_frame_lie_on_their_wall(self):
        boards = [[1, 53, 9, 53, 0.3], [2, 53.2, 2, 55, 0.2], [9, 53.2, 7.5, 55, 0.2]]
        for face, d in (("front", 0.35), ("back", 7.65)):
            house = PLAIN | {"doors": [], "windows": False}
            bare = plainhouse.triangles(house)
            house["timbers"] = [{"face": face, "boards": boards}]
            self.assertEqual(plainhouse.triangles(house) - bare, 3 * 12)
            faces = faces_of(made(house)["_openings_UNVERIFIED"])
            solids = [s for s in islands(faces) if any(abs(p[1] - d) < 0.05 for f in s for p in f)]
            self.assertEqual(len(solids), 3)
            for solid in solids:
                self.assertEqual(loose(solid), [])
                self.assertGreater(volume(solid, middle(solid)), 0)
            ends = [(p[0], p[2]) for solid in solids for f in solid for p in f]
            self.assertAlmostEqual(min(a for a, _ in ends), 1)
            self.assertAlmostEqual(min(z for _, z in ends), 52.85)

    def test_steps_may_stand_at_the_end_of_a_porch(self):
        """A door without a leaf: only the steps, and the windows beside them stay."""
        end = {"face": "left", "block": 1, "at": -0.6, "leaf": False, "porch": 0.25}
        doors = [PLAIN["doors"][0] | {"steps": 0}, end]
        pieces = made(PLAIN | {"doors": doors})["_openings_UNVERIFIED"]
        self.assertEqual(len(openings(pieces, FRONT, what=("door",))), 1)
        steps = [f for key, faces in pieces if key == "base" for f in faces]
        low = [p for f in steps for p in f if p[2] < 49.8]
        self.assertAlmostEqual(max(p[0] for p in low if p[1] < 0.2), 7.0)  # the porch's own base
        self.assertLess(min(p[0] for p in low), 2.8)

    def test_what_is_not_known_is_refused(self):
        for bad in (
            {"blocks": [PLAIN["blocks"][0] | {"height": 3}]},
            {"blocks": [{"s": [4, 1], "u": [0, 1], "eaves": 1}]},
        ):
            with self.assertRaises(ValueError):
                plainhouse.parts(PLAIN | bad)

    def test_materials_have_one_look_each(self):
        looks = {}
        for kind, name, colour, *_ in plainhouse.MATERIALS.values():
            self.assertEqual(looks.setdefault(name, (kind, colour)), (kind, colour))
        self.assertTrue(all(math.isfinite(m[3]) for m in plainhouse.MATERIALS.values()))


if __name__ == "__main__":
    unittest.main()
