"""Small things on the Kasser Theater, measured in the drone photograph of 31 August 2016 (about 45
pixels per metre at the tower) and checked against those from the ground (2009, 2012, 2016) and the
drone's of 2024: the sills, the curb under the glass room, the quatrefoil's frame, the gutters, the
joints of the metal edges."""

import sys
import unittest
from pathlib import Path

SRC = Path(__file__).resolve().parents[2] / "blender/scripted"
sys.path[:0] = [str(Path(__file__).parent), str(SRC)]

from facade import blocks  # noqa: E402
from kassertheater import front, glassroom, hall, roofthings, tower, wings  # noqa: E402
from solids import bounds, faces_of, islands, openings  # noqa: E402
from test_kassertheater_house import PLAN, ROOM, TOWER  # noqa: E402

WINGS, FRONT = PLAN["wings"], PLAN["front"]


def along(line, rings):
    """((lowest, highest) along the wall, the same out from it, the same in height)."""
    spots = [(*line.reach(p[:2]), p[2]) for ring in rings for p in ring]
    a, d, z = zip(*spots, strict=True)
    return (min(a), max(a)), (-max(d), -min(d)), (min(z), max(z))


class Details(unittest.TestCase):
    def sill(self, line, made, a, b, foot):
        """One bright sill lies under the window from a to b, no wider than it, a hand's breadth
        high and 5 cm out; what looks like a dark sill in the photographs is its shadow."""
        found = [along(line, rings) for rings in islands(faces_of(made, "silver"))]
        near = [f for f in found if abs(f[0][0] - a) < 0.1 and abs(f[2][1] - foot) < 0.1]
        near = [f for f in near if abs(f[1][1]) < 0.3]
        self.assertEqual(len(near), 1, (a, b, foot))
        (a0, a1), (_, out), (z0, z1) = near[0]
        self.assertAlmostEqual(a0, a, delta=0.015)
        self.assertAlmostEqual(a1, b, delta=0.015)
        self.assertAlmostEqual(out, 0.05, delta=0.01)
        self.assertAlmostEqual(z1, foot, delta=0.012)
        self.assertAlmostEqual(z1 - z0, 0.09, delta=0.02)

    def test_the_sills_of_the_tower(self):
        square, made = tower.Square(TOWER, TOWER["half"]), tower.fittings(TOWER)
        for side in tower.SIDES:
            for w, a, b in tower.lights(TOWER, side):
                if not w["sill"].get("white"):
                    self.sill(square.face[side], made, a, b, w["z"][0])

    def test_the_sills_of_the_wings_and_of_the_front_wall(self):
        made = wings.fittings(WINGS, PLAN["flashings"])
        for name in ("east", "west"):
            wing = WINGS[name]
            line, w = blocks.side(wing["ring"], 0)[0], wing["windows"]
            self.assertAlmostEqual(w["z"][0], 137.57, delta=0.02)
            for a, b in wings.openings(line, w)[1]:
                self.sill(line, made, a, b, w["z"][0])
        line = front.Line((FRONT["face"], 0), 90)
        for group in FRONT["windows"]["groups"]:
            made = front.fittings(FRONT)
            self.sill(line, made, group[0][0], group[-1][1], FRONT["windows"]["z"][0])

    def test_the_glass_room_stands_on_a_black_curb_on_a_roof_that_falls_to_the_west(self):
        line = tower.Square(TOWER, ROOM["half"]).face["south"]
        dark = faces_of(tower.walls(TOWER), "dark")
        (roof,) = [r for r in dark if {p[2] for p in r} == set(TOWER["roof"])]
        ((a0, z0), *_, (a1, z1)) = sorted((line.reach(p[:2])[0], p[2]) for p in roof)
        for a, z in ((-3.25, 144.75), (0, 144.84), (3.25, 144.91)):
            self.assertAlmostEqual(z0 + (z1 - z0) * (a - a0) / (a1 - a0), z, delta=0.03)
        made = glassroom.walls(ROOM, TOWER)
        _, out, z = along(line, faces_of(made, "bronze"))
        self.assertLess(z[0], z0)
        self.assertAlmostEqual(z[1], 144.96, delta=0.02)
        self.assertLess(out[1], 0.04)
        _, out, z = along(line, faces_of(made, "silver"))
        self.assertAlmostEqual(z[0], 144.96, delta=0.02)
        self.assertAlmostEqual(z[1], ROOM["window"]["z"][0], delta=0.02)
        self.assertAlmostEqual(out[1], 0.045, delta=0.02)

    def test_the_quatrefoil_has_a_metal_frame_and_a_deep_pane(self):
        wing = WINGS["east"]
        line, made = blocks.side(wing["ring"], 0)[0], wings.south_wall(wing)
        at = line.reach((wing["quatrefoil"]["at"][0], 4.48))[0]
        here = [
            (key, along(line, [ring]))
            for key, rings in made.items()
            for ring in rings
            if key in ("glass", "maroon")
        ]
        here = [(key, a, d) for key, (a, d, _) in here if at - 1 < a[0] and a[1] < at + 1]
        ((_, a, d),) = [h for h in here if h[0] == "glass"]
        self.assertAlmostEqual(-d[0], 0.14, delta=0.02)
        metal = [h for h in here if h[0] == "maroon"]
        self.assertAlmostEqual(max(-h[2][0] for h in metal), -d[0], delta=0.001)
        self.assertAlmostEqual(min(-h[2][1] for h in metal), 0.0, delta=0.001)  # a lined reveal
        frame = [h for h in metal if h[2][1] - h[2][0] < 1e-6]
        self.assertAlmostEqual(-frame[0][2][0], 0.08, delta=0.02)
        self.assertAlmostEqual(min(h[1][0] for h in frame), a[0] - 0.05, delta=0.01)

    def test_the_hall_has_the_same_dark_gutter_on_both_sides(self):
        made = hall.eaves(PLAN["hall"])
        south = [r for r in faces_of(made, "gutter") if r[0][1] < 20]
        _, (u0, _), (z0, z1) = bounds(south)
        self.assertAlmostEqual(u0, 12.0, delta=0.03)
        self.assertAlmostEqual(z0, 142.77, delta=0.02)
        self.assertAlmostEqual(z1, 142.89, delta=0.02)
        self.assertEqual(faces_of(made, "panel"), [])

    def test_the_lids_have_a_joint_at_every_bracket_and_between(self):
        lines = [bounds(r) for r in islands(faces_of(wings.lids(PLAN["lids"]), "gutter"))]
        at = sorted(sum(b[0]) / 2 for b in lines)
        seen = (4.84, 7.19, 11.84, 14.19, 16.54, 18.84, 21.19)
        for s in (*seen, 25.81, 28.14, 30.46, 32.78, 35.05, 37.4, 39.71, 42.0):
            self.assertAlmostEqual(min(at, key=lambda v: abs(v - s)), s, delta=0.06)
        for lid in ([s for s in at if s < 24.2], [s for s in at if s > 24.2]):
            for a, b in zip(lid, lid[1:], strict=False):
                self.assertAlmostEqual(b - a, 2.325, delta=0.03)

    def test_the_joints_of_the_towers_coping_run_over_its_top(self):
        made = tower.fittings(TOWER)
        c = TOWER["coping"]
        square = tower.Square(TOWER, c["outer"])
        found = [along(square.face["west"], [r]) for r in faces_of(made, "gutter")]
        west = sorted(sum(a) / 2 for a, d, _ in found if d[1] < 0.1 and d[0] > -0.75)
        west = [a for a in west if abs(a) < 5]
        for r in (4.85, 2.47, -0.04, -2.37, -4.77):  # from the left, as seen from outside
            self.assertAlmostEqual(min(west, key=lambda a: abs(a + r)), -r, delta=0.08)

    def test_the_towers_level_joint_runs_only_from_the_big_windows_to_the_corner_by_the_plaza(self):
        made, square = tower.walls(TOWER), tower.Square(TOWER, TOWER["half"])
        for side, want in {"front": (-5.98, -2.79), "south": (2.79, 5.98), "north": None}.items():
            deep = [
                along(square.face[side], [r])
                for r in faces_of(made, "wall")
                if all(137.1 < p[2] < 137.25 for p in r)
            ]
            deep = [a for a, out, _ in deep if out[0] > -0.011 and out[1] < -0.009]
            self.assertEqual(bool(deep), bool(want), side)
            if want:
                self.assertAlmostEqual(min(a[0] for a in deep), want[0], delta=0.02)
                self.assertAlmostEqual(max(a[1] for a in deep), want[1], delta=0.02)

    def test_a_vent_pipe_stands_on_the_roof_beside_the_hall(self):
        found = [bounds(r) for r in islands(faces_of(roofthings.vents(PLAN["roof_things"])))]
        near = [b for b in found if b[0][0] < 34.5 < b[0][1] and b[1][0] < 10.69 < b[1][1]]
        self.assertEqual(len(near), 1)
        self.assertAlmostEqual(near[0][2][1], 141.69, delta=0.02)

    def test_heights_read_from_the_ground(self):
        """The photographs of 2006, 2009, 2012 and 2016, laid on the walls' planes, agree on these
        to about 2 cm. An older reading had the heads 3 to 4 cm lower and the front wall's sills
        5 cm higher, so its windows came out too short."""

        def near(seen, want):
            for a, b in zip(seen, want, strict=True):
                self.assertAlmostEqual(a, b, delta=0.012, msg=f"{seen} {want}")

        line, made = front.Line((FRONT["face"], 0), 90), front.fittings(FRONT)
        spots = [along(line, i) for i in islands(faces_of(made, "silver"))]
        sills = [z for a, _, z in spots if a[1] < 40]
        self.assertEqual(len(sills), 5)
        for z in sills:
            near(z, (137.915, 137.995))
        band = [along(line, i) for i in islands(faces_of(made, "wall"))]
        near(next(z for _, _, z in band if z[1] > 141.9), (141.772, 142.03))
        lights = openings(front.walls(FRONT), line)
        near((lights[0][2], lights[0][3]), (138.053, 141.729))  # the glass; the frame is 5.8 cm
        square = tower.Square(TOWER, TOWER["half"])
        for side in ("front", "south"):
            seen = openings(tower.walls(TOWER), square.face[side])
            small = [o for o in seen if 141 < o[2] < 142 and o[3] < 143.4]
            self.assertEqual(len(small), 2)
            for o in small:
                self.assertAlmostEqual(o[3], 143.115, delta=0.012)
            tall = [o for o in seen if o[3] - o[2] > 5]
            self.assertEqual(len(tall), 2)
            for o in tall:
                self.assertAlmostEqual(o[3], 143.568, delta=0.012)
        skin = faces_of(tower.fittings(TOWER), "maroon")
        outer = [
            p[2]
            for ring in skin
            for p in ring
            if max(abs(v) for v in square.face["front"].reach(p[:2])) < 7
            and abs(square.face["front"].reach(p[:2])[1] + 0.05) < 1e-3
        ]
        near((min(z for z in outer if z > 144), max(outer)), (145.135, 145.285))


if __name__ == "__main__":
    unittest.main()
