"""The Kasser Theater without its arcades: what sixteen photographs (2006 to 2026), solved
together, and the 2023 laser scan say, checked on the finished faces, and that every part is a
closed solid."""

import json
import math
import sys
import unittest
from pathlib import Path

SCRIPTED = Path(__file__).resolve().parents[2] / "blender" / "scripted"
sys.path[:0] = [str(Path(__file__).parent), str(SCRIPTED)]

from facade import relief  # noqa: E402
from kassertheater import glassroom, tower  # noqa: E402
from solids import bounds, faces_of, loose, openings, volume  # noqa: E402

FOLDER = SCRIPTED / "kassertheater"
PLAN = json.loads((FOLDER / "house.json").read_text())["buildings"][0]
TOWER, ROOM = PLAN["tower"], PLAN["glass_room"]


class Solids(unittest.TestCase):
    """Every part closes, so nothing can be seen through, and its faces look out."""

    def check(self, parts, least):
        for name, made in parts.items():
            with self.subTest(name):
                faces = faces_of(made)
                self.assertEqual(loose(faces)[:3], [])
                self.assertGreater(volume(faces), least)

    def test_tower(self):
        self.check({"walls": tower.walls(TOWER), "fittings": tower.fittings(TOWER)}, 1.0)

    def test_glass_room(self):
        made = {k: getattr(glassroom, k)(ROOM, TOWER) for k in ("walls", "brackets", "roof")}
        self.check(made, 0.3)


class Corners(unittest.TestCase):
    def test_the_skin_meets_the_next_wall_at_every_depth(self):
        square = tower.Square({"centre": (0, 0), "turn": 0.0}, 2.0)
        groove = tower.grooves([((-2, 2), 1.0)])
        made = relief.merged(
            *(
                relief.skin(square.face[side], (-2, 2), (0, 2), groove, (True, True))
                for side in tower.SIDES
            )
        )
        rims = relief.rim(made)
        self.assertEqual({p[2] for p in rims}, {0, 2})
        self.assertEqual(len(relief.walk(rims, (2, -2, 0), (2, 2, 0))), 2)


class Tower(unittest.TestCase):
    def setUp(self):
        self.square = tower.Square(TOWER, TOWER["half"])
        self.walls = tower.walls(TOWER)

    def on(self, side):
        return openings(self.walls, self.square.face[side])

    def near(self, seen, want, delta=0.03):
        for a, b in zip(seen, want, strict=False):
            self.assertAlmostEqual(a, b, delta=delta, msg=f"{seen} {want}")

    def test_it_stands_where_the_photographs_and_the_scan_put_it(self):
        self.near(self.square.corner("front"), (59.127, 17.458), 0.04)
        self.near(self.square.corner("south"), (57.288, 5.637), 0.04)
        coping = bounds(faces_of(tower.fittings(TOWER), "maroon"))
        self.near(coping[2], (145.02, 145.285), 0.02)

    def test_the_big_windows(self):
        for side in ("front", "south"):
            big = [o for o in self.on(side) if o[3] - o[2] > 5]
            self.assertEqual(len(big), 2, "two halves with the double post between them")
            left, right = big
            self.near(left[:4], (-2.73, -0.21, 137.2, 143.568))
            self.near(right[:4], (0.21, 2.73, 137.2, 143.568))
            for half in big:
                self.assertAlmostEqual(half[4], 0.185, delta=0.03)  # behind the wall's face

    def test_the_small_windows_and_those_at_the_ground(self):
        front, south, north = self.on("front"), self.on("south"), self.on("north")
        small = [o for o in front + south + north if 141 < o[2] < 142 and o[3] < 143.3]
        self.assertEqual(len(small), 5)
        for o in small:
            self.near((abs(o[0] + o[1]) / 2, o[1] - o[0]), (4.26, 0.775), 0.05)
            self.near(o[2:4], (141.915, 143.115), 0.04)
        for low, sign in ((front, -1), (south, 1)):
            low = [o for o in low if o[3] < 135.3]
            self.assertEqual(len(low), 2)
            middles = sorted(abs(o[0] + o[1]) / 2 for o in low)
            self.near(middles, (2.12, 4.27), 0.05)
            self.assertTrue(all(sign * o[0] > 0 for o in low))

    def test_it_reaches_the_terrace_only_where_the_arcades_leave_it_free(self):
        faces = faces_of(self.walls)
        low = [p for ring in faces for p in ring if p[2] < 131.6]
        front, south = self.square.face["front"], self.square.face["south"]
        for p in low:
            r, q = front.reach(p[:2])[0], south.reach(p[:2])[0]
            self.assertTrue(r < 0.21 and q > -0.61)
        self.assertEqual(min(p[2] for p in low), TOWER["foot"])
        under = {round(p[2], 3) for ring in faces for p in ring if p[2] < 135.4} - {131.5}
        self.assertIn(TOWER["over_porch"], under)

    def test_no_window_is_wider_than_its_wall(self):
        for side in tower.SIDES:
            for a0, a1, z0, z1, _ in self.on(side):
                self.assertTrue(-TOWER["half"] + 0.5 < a0 < a1 < TOWER["half"] - 0.5)
                self.assertTrue(TOWER["foot"] < z0 < z1 < TOWER["top"])


class GlassRoom(unittest.TestCase):
    def test_four_sides_of_two_windows(self):
        square = tower.Square(TOWER, ROOM["half"])
        for side in tower.SIDES:
            seen = openings(glassroom.walls(ROOM, TOWER), square.face[side])
            self.assertEqual(len(seen), 2)
            for o, middle in zip(seen, (-1.545, 1.545), strict=True):
                self.assertAlmostEqual((o[0] + o[1]) / 2, middle, delta=0.02)
                self.assertAlmostEqual(o[2], 145.15, delta=0.03)
                self.assertAlmostEqual(o[3], 147.98, delta=0.03)

    def test_the_roof(self):
        faces = faces_of(glassroom.roof(ROOM, TOWER))
        (s0, s1), (u0, u1), (z0, z1) = bounds(faces)
        # the sky line of the cap tiles, 0.13 over the hips in the telephoto picture of 2026
        self.assertAlmostEqual(z1, 150.98, delta=0.04)
        self.assertAlmostEqual(z0, 148.745, delta=0.01)
        reach = 5.66 * (math.cos(math.radians(8.84)) + math.sin(math.radians(8.84)))
        for low, high, middle in ((s0, s1, 52.298), (u0, u1, 12.467)):
            self.assertAlmostEqual(high - middle, reach, delta=0.12)
            self.assertAlmostEqual(middle - low, reach, delta=0.12)

    def test_twelve_brackets_from_the_piers_to_the_soffit(self):
        faces = faces_of(glassroom.brackets(ROOM, TOWER))
        square, room = tower.Square(TOWER, ROOM["half"]), ROOM["roof"]
        outs = {side: [] for side in tower.SIDES}
        for ring in faces:
            for p in ring:
                for side in tower.SIDES:
                    a, d = square.face[side].reach(p[:2])
                    if abs(a) < ROOM["half"] and d < 0:
                        outs[side].append((a, -d, p[2]))
        for side, spots in outs.items():
            with self.subTest(side):
                self.assertEqual(len({round(a) for a, _, _ in spots}), 3)
                self.assertAlmostEqual(max(d for _, d, _ in spots), 1.34, delta=0.1)
                highest = max(z for _, _, z in spots)
                self.assertTrue(room["soffit"] < highest < room["soffit"] + 0.05)


if __name__ == "__main__":
    unittest.main()
