"""The Red Bulls field house: what five drone photographs and the 2023 scan say, checked on the
finished faces, and that every part is a closed solid."""

import json
import re
import sys
import unittest
from pathlib import Path

SCRIPTED = Path(__file__).resolve().parents[2] / "blender" / "scripted"
sys.path[:0] = [str(Path(__file__).parent), str(SCRIPTED)]

import geom  # noqa: E402
from facade import unseen  # noqa: E402
from redbulls import house, materials  # noqa: E402
from solids import bounds, faces_of, islands, loose, shared_planes, volume  # noqa: E402

PLAN = json.loads((SCRIPTED / "redbulls" / "house.json").read_text())["buildings"][0]
ALL = {label: dict(made) for label, made, _ in house.parts(PLAN)}
SEEN = [f for made in ALL.values() for f in faces_of(made.items())]


class Solids(unittest.TestCase):
    def test_every_part_closes(self):
        for key, made in ALL.items():
            with self.subTest(key):
                self.assertEqual(loose(faces_of(made.items()))[:3], [])

    def test_every_solid_looks_out(self):
        for key, made in ALL.items():
            for piece in islands(faces_of(made.items())):
                box = bounds(piece)
                with self.subTest((key, box)):
                    self.assertGreater(volume(piece, tuple(b[0] for b in box)), 0)

    def test_no_two_faces_in_view_share_a_plane(self):
        self.assertEqual(shared_planes(SEEN, SEEN)[:6], [])

    def test_the_materials_are_those_in_use(self):
        used = {key.split()[-1] for made in ALL.values() for key, faces in made.items() if faces}
        self.assertEqual(used, set(materials.MATERIALS))

    def test_what_is_guessed_carries_the_mark(self):
        marked = {label for label in ALL if label.endswith("_UNVERIFIED")}
        self.assertEqual(
            marked, {"_north_and_west_hoods_UNVERIFIED", "_north_and_west_doors_UNVERIFIED"}
        )

    def test_the_house_stays_light(self):
        self.assertLess(sum(len(f) - 2 for f in SEEN), 4000)

    def test_each_unseen_zone_becomes_an_object_that_says_so(self):
        parts, zones = house.parts(PLAN), PLAN["unseen"]
        apart = unseen.apart(parts, zones)
        labels = {label for label, _, _ in apart}
        self.assertLessEqual({f"_{z['name']}_UNVERIFIED" for z in zones}, labels)
        self.assertEqual(len(labels), len(apart))
        before, after = (
            sorted(str(f) for _, pieces, _ in p for f in faces_of(pieces)) for p in (parts, apart)
        )
        self.assertEqual(before, after)


class Volumes(unittest.TestCase):
    def test_no_other_area_takes_the_new_house_out(self):
        # the area quads clears this ground of what other scripted areas have there
        middle = (-275.4, 164.6)
        for path in SCRIPTED.glob("*/footprint.json"):
            rules = json.loads(path.read_text()).get("supersede", {}).get("volumes", [])
            for v in rules:
                if v.get("scripted") and "ring" in v and geom.inside(v["ring"], *middle):
                    for label in ALL:
                        name = "SW_Red_Bulls_House" + label
                        with self.subTest((path.parent.name, v["name"], name)):
                            self.assertTrue(any(re.search(k, name) for k in v.get("keep", [])))


class House(unittest.TestCase):
    def test_the_box(self):
        s, u, z = bounds(ALL["_walls"]["wall"])
        for got, want in zip((*s, *u), (-0.022, 20.882, -0.022, 10.972), strict=True):
            self.assertAlmostEqual(got, want, 6)
        self.assertLess(z[0], 133.05)  # 0.4 m under the lowest ground at the walls

    def test_seven_blind_arches_in_the_south_wall_and_one_in_the_east(self):
        backs = {"south": 0, "east": 0}
        for f in ALL["_walls"]["wall"]:
            if len(f) > 12 and all(abs(p[1] - 0.05) < 1e-6 for p in f):
                backs["south"] += 1
            if len(f) > 12 and all(abs(p[0] - 20.81) < 1e-6 for p in f):
                backs["east"] += 1
        self.assertEqual(backs, {"south": 7, "east": 1})

    def test_the_arches_reach_from_the_base_to_the_crown(self):
        for side, ring in house.arches(PLAN):
            with self.subTest((side, ring[0])):
                self.assertAlmostEqual(max(z for _, z in ring), 136.4, 2)
                self.assertAlmostEqual(max(a for a, _ in ring) - min(a for a, _ in ring), 2.4, 2)

    def test_no_opening_in_the_south_wall(self):
        for key in ("door", "glass"):
            faces = [f for made in ALL.values() for f in made.get(key, [])]
            self.assertTrue(all(max(p[1] for p in f) > 0.5 for f in faces))

    def test_the_screen_stands_round_the_machines(self):
        s, u, z = bounds(ALL["_roof"]["screen"])
        self.assertAlmostEqual(z[1], 139.25, delta=0.03)
        for (a, b), (c, d), _ in PLAN["units"]:
            self.assertTrue(7.68 < a < b < 15.13 and 5.17 < c < d < 9.06)

    def test_a_cover_round_each_corner_of_the_screen(self):
        n = PLAN["screen"]
        found = [bounds(i) for i in islands(ALL["_roof"]["screen"])]
        tall = [b for b in found if b[2][0] < 137.8 and b[2][1] > 139.2 and b[0][1] - b[0][0] < 0.3]
        corners = {(min(n["s"], key=lambda v: abs(v - b[0][0])), b[1][0] > 7) for b in tall}
        self.assertEqual(len(corners), 4)

    def test_four_dark_drains_lie_low_on_the_roof(self):
        low = [b for i in islands(ALL["_roof"]["dark"]) if (b := bounds(i))[2][1] < 137.8]
        self.assertEqual(len([b for b in low if b[0][1] - b[0][0] < 0.4]), 4)

    def test_no_side_of_a_hood_is_hollow(self):
        for n in PLAN["hoods"]:
            line = [(o, a) for a, (o, _) in zip(n["ends"], n["fall"], strict=True)]
            reach = line[-1][0]
            for o, share in line[1:-1]:
                self.assertGreater(share, o / reach)

    def test_the_east_hood_covers_the_door(self):
        hood, door = bounds(ALL["_east_hood"]["tile"]), PLAN["doors"][0]
        self.assertTrue(hood[1][0] < door["at"][0] and hood[1][1] > door["at"][1])
        self.assertAlmostEqual(hood[0][1], 20.86 + 1.22, 2)


if __name__ == "__main__":
    unittest.main()
