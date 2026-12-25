"""The press box of Sprague Field with the mast beside it and the field house: what two photographs
with solved cameras and the laser scan of 2023 say, checked on the finished parts, and that all is
closed."""

import json
import math
import sys
import unittest
from pathlib import Path

SCRIPTED = Path(__file__).resolve().parents[2] / "blender" / "scripted"
sys.path[:0] = [str(Path(__file__).parent), str(SCRIPTED)]

import geom  # noqa: E402
from facade import unseen  # noqa: E402
from facade.lines import frame  # noqa: E402
from pressbox import access, fieldhouse, mast, materials, tower, yard  # noqa: E402
from solids import (  # noqa: E402
    bounds,
    faces_of,
    islands,
    loose,
    openings,
    shared_planes,
    volume,
)

FOLDER = SCRIPTED / "pressbox"
MODULES = {
    "tower": tower,
    "access": access,
    "mast": mast,
    "yard": yard,
    "fieldhouse": fieldhouse,
}
PLANS = {n: json.loads((FOLDER / f"{n}.json").read_text())["buildings"][0] for n in MODULES}
ALL = {
    (n, label): (pieces, rods)
    for n, m in MODULES.items()
    for label, pieces, rods in unseen.apart(m.parts(PLANS[n]), PLANS[n].get("unseen", []))
}
TOWER = PLANS["tower"]


def body(*keys):
    return [f for (n, _), (made, _) in ALL.items() if n == "tower" for f in faces_of(made, *keys)]


def closed(made):
    """All but the wire, which is one sheet that shows the same from both sides."""
    return [(key, faces) for key, faces in made if key != "wire"]


class Solids(unittest.TestCase):
    def test_every_plan_closes(self):
        for name in MODULES:  # the tower's back is a part of its own, but of the same shell
            made = [f for (n, _), (m, _) in ALL.items() if n == name for f in faces_of(m)]
            with self.subTest(name):
                self.assertEqual(loose(made)[:3], [])

    def test_every_solid_looks_out(self):
        for name in MODULES:
            made = [f for (n, _), (m, _) in ALL.items() if n == name for f in faces_of(closed(m))]
            for piece in islands(made):
                box = bounds(piece)
                with self.subTest((name, box)):
                    self.assertGreater(volume(piece, tuple(b[0] for b in box)), 0)

    def test_no_two_faces_in_view_share_a_plane(self):
        faces = [f for made, _ in ALL.values() for f in faces_of(made)]
        self.assertEqual(shared_planes(faces, faces)[:6], [])

    def test_the_materials_are_those_in_use(self):
        used = {key.split()[-1] for made, _ in ALL.values() for key, faces in made if faces}
        used |= {rod[0] for _, rods in ALL.values() for rod in rods}
        self.assertEqual(used, set(materials.MATERIALS))

    def test_the_names_are_short_enough_for_blender(self):
        for name, label in ALL:
            self.assertLessEqual(len(f"SW_Press_box_{name}{label}"), 63)

    def test_it_stays_light(self):
        faces = sum(len(f) - 2 for made, _ in ALL.values() for f in faces_of(made))
        self.assertLess(faces + sum(20 * len(rods) for _, rods in ALL.values()), 8500)

    def test_what_no_photograph_shows_says_so_in_its_name(self):
        hidden = {key for key in ALL if key[1].endswith("_UNVERIFIED")}
        self.assertEqual(
            hidden,
            {
                ("tower", "_south_wall_UNVERIFIED"),
                ("tower", "_back_wall_UNVERIFIED"),
                ("access", "_back_stair_UNVERIFIED"),
                ("access", "_frame_UNVERIFIED"),
                ("mast", "_lower_antennas_UNVERIFIED"),
                ("yard", "_fence_sides_UNVERIFIED"),
                ("fieldhouse", "_walls_to_the_lot_UNVERIFIED"),
            },
        )


class Tower(unittest.TestCase):
    def test_the_roof_lies_on_the_scan(self):
        """128.8 m over the front, 128.6 m at the back, 9.5 by 4.1 m."""
        (s0, s1), (u0, u1), (_, top) = bounds(body("steel"))
        self.assertAlmostEqual(top, 128.8, delta=0.02)
        self.assertAlmostEqual(s1 - s0, 9.47, delta=0.05)
        self.assertAlmostEqual(u1 - u0, 4.08, delta=0.05)

    def test_two_rows_of_three_windows(self):
        """A thick bar parts each into two halves of two lights."""
        line, _ = tower.lines(TOWER)["front"]
        panes = openings([("glass", body("glass"))], line, deep=0.2)
        rows = [[round(p[0], 2) for p in panes if int(p[2]) == floor] for floor in (123, 126)]
        self.assertEqual(len(rows[0]), 6)
        self.assertEqual(rows[0], rows[1])
        self.assertAlmostEqual(min(p[2] for p in panes), 123.72, delta=0.02)
        self.assertAlmostEqual(max(p[3] for p in panes), 127.88, delta=0.02)

    def test_the_panels_are_half_circles_on_the_ledge(self):
        """Three of them, 3.03 m apart, 1.27 m high, plain: the university's marks stay out."""
        arches = [
            b
            for b in (bounds(i) for i in islands(body("grey")))
            if b[2][0] > 125 and b[2][1] > 126 and b[0][1] - b[0][0] > 2.4
        ]
        middles = sorted({round((b[0][0] + b[0][1]) / 2, 2) for b in arches})
        self.assertEqual(len(middles), 3)
        self.assertAlmostEqual(middles[1] - middles[0], 3.02, delta=0.04)
        self.assertAlmostEqual(max(b[2][1] for b in arches), 126.29, delta=0.02)
        self.assertFalse({"text", "sign", "mark"} & {m[1] for m in materials.MATERIALS.values()})

    def test_the_door_stands_on_the_platform(self):
        door = TOWER["north"]["door"]["z"]
        top = PLANS["access"]["platform"]["z"][1]
        self.assertAlmostEqual(door[0], top, delta=0.04)
        self.assertAlmostEqual(top, 122.92, delta=0.02)

    def test_it_stands_behind_the_stand_on_the_fifty_yard_line(self):
        at = frame(TOWER)
        x, y, _ = at(-0.05, 53.87, 0)
        self.assertLess(math.dist((x, y), (-388.8, -144.51)), 0.1)


class Access(unittest.TestCase):
    def test_every_flight_reaches_both_its_floors(self):
        n = PLANS["access"]
        self.assertEqual(n["up"]["foot"][2], n["landing"]["z"][1])
        self.assertEqual(n["up"]["head"][2], n["platform"]["z"][1])
        self.assertEqual(n["back_stair"]["head"][2], n["back_landing"]["z"][1])
        self.assertEqual(n["back_stair"]["foot"][2], n["platform"]["z"][1])

    def test_no_step_is_higher_than_a_stair_allows(self):
        n = PLANS["access"]
        flights = [(n[k]["foot"], n[k]["head"], n[k]["risers"]) for k in ("up", "back_stair")]
        flights += [(foot, head, 3) for foot, head, _ in n["short_steps"]]
        for foot, head, risers in flights:
            self.assertLess((head[2] - foot[2]) / risers, 0.21)

    def test_ten_white_seats(self):
        seats = [b for b in map(bounds, islands(faces_of(ALL["access", ""][0], "white")))]
        self.assertEqual(len(seats), 10)
        self.assertAlmostEqual(max(b[2][1] for b in seats), 121.78, delta=0.02)
        self.assertAlmostEqual(min(b[0][0] for b in seats), -4.56, delta=0.02)
        self.assertAlmostEqual(max(b[0][1] for b in seats), 0.44, delta=0.04)

    def test_the_deck_has_a_red_front(self):
        """Red from the plank before it up to the floor, with no gap one looks through."""
        step, riser, floor = PLANS["access"]["deck"]
        self.assertEqual((riser["z"][0], riser["z"][1]), (step["z"][1], floor["z"][0]))
        red = [bounds(i) for i in islands(faces_of(ALL["access", ""][0], "red"))]
        self.assertTrue(any(b[2] == tuple(riser["z"]) for b in red))


class Mast(unittest.TestCase):
    def test_the_pole_is_37_metres_high_and_as_wide_as_in_the_photographs(self):
        pole = PLANS["mast"]["pole"]
        (r0, z0), (r1, z1) = pole["profile"]
        self.assertAlmostEqual(z1, 152.75, delta=0.03)
        self.assertGreater(z1 - z0, 37)
        for z, wide in ((122.5, 0.90), (129.6, 0.84)):
            self.assertAlmostEqual(2 * (r0 + (r1 - r0) * (z - z0) / (z1 - z0)), wide, delta=0.03)

    def test_two_rows_of_six_lamps_look_at_the_field(self):
        """In a part of their own: the viewer lights the highest points of a field light pole."""
        lamps = [r for r in ALL["mast", "_field_light_pole_lamps"][1] if r[0] == "lens"]
        lamps = [r for r in lamps if r[2][2] > 140]
        self.assertEqual(len(lamps), 12)
        for _, _, back, front in lamps:
            self.assertLess(front[1], back[1])
            self.assertLess(front[2], back[2])

    def test_the_antennas_hang_where_the_scan_has_them(self):
        """Its returns lie between s -10.8 and -3.9, u 55.2 and 60.5, up to 152.2 m."""
        (s0, s1), (u0, u1), (z0, z1) = bounds(faces_of(ALL["mast", ""][0], "white"))
        scan = ((s0, -10.8), (s1, -3.9), (u0, 55.6), (u1, 60.5), (z0, 149.6), (z1, 152.05))
        for value, seen in scan:
            self.assertAlmostEqual(value, seen, delta=0.4)


class FieldHouse(unittest.TestCase):
    def test_two_roofs_at_right_angles_on_the_scan(self):
        """Ridges at 120.05 and 119.70 m, the eaves of the larger one 1.3 m lower."""
        roof = faces_of(ALL["fieldhouse", ""][0], "roof")
        high = sorted({round(p[2], 2) for f in roof for p in f}, reverse=True)
        self.assertEqual(high[0], 120.05)
        self.assertIn(119.7, high)
        (s0, s1), (u0, u1), _ = bounds(roof)
        self.assertAlmostEqual(s1 - s0, 16.9, delta=0.2)
        self.assertAlmostEqual(u1 - u0, 12.6, delta=0.2)

    def test_its_door_stands_on_the_ground_a_person_walks(self):
        self.assertAlmostEqual(PLANS["fieldhouse"]["door"]["z"][0], 115.9, delta=0.05)

    def test_the_sheds_and_the_shelter_do_not_stand_in_it(self):
        sheds = json.loads((FOLDER / "sheds.json").read_text())["buildings"]
        self.assertEqual(len(sheds), 5)
        at, n = frame(PLANS["fieldhouse"]), PLANS["fieldhouse"]
        for part in ("hall", "annex"):
            (s0, s1), (u0, u1) = n[part]["s"], n[part]["u"]
            ring = [at(s, u, 0)[:2] for s, u in ((s0, u0), (s1, u0), (s1, u1), (s0, u1))]
            for shed in sheds:
                for x, y in shed["ring"]:
                    self.assertFalse(geom.inside(ring, x, y), shed["name"])
        shelter = next(s for s in sheds if s["name"] == "shelter")
        self.assertTrue(shelter["open"])  # one walks under it


class Supersede(unittest.TestCase):
    def test_every_volume_works_on_the_scripted_tiles_and_leaves_the_ground(self):
        plan = json.loads((FOLDER / "footprint.json").read_text())
        self.assertNotIn("footprint", plan)
        for v in plan["supersede"]["volumes"]:
            self.assertTrue(v["scripted"], v["name"])
            self.assertIn("^SW_ground_", v["keep"])
            self.assertTrue(v["why"])


if __name__ == "__main__":
    unittest.main()
