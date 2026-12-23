"""The plants' shapes (blender/scripted/plants.py) and what a plan may ask of the furniture. The
furniture's meshes are built in Blender by blender/smoke_test.py."""

import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "blender" / "scripted"))
import court_steps
import geom
import layout
import leafcard
import plants


def normal(a, b, c):
    u, v = [q - p for p, q in zip(a, b, strict=True)], [q - p for p, q in zip(a, c, strict=True)]
    return (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])


class Plants(unittest.TestCase):
    def test_every_look_is_one_metre_high_and_stands_in_the_ground(self):
        for look in plants.LOOKS:
            zs = [v[2] for v in plants.shape(look).verts]
            self.assertLessEqual(min(zs), 0.0, look)
            self.assertGreater(min(zs), -0.2, look)
            self.assertAlmostEqual(max(zs), 1.0, msg=look)

    def test_a_shape_is_small_whole_and_the_same_every_time(self):
        for look in plants.LOOKS:
            s = plants.shape(look)
            self.assertEqual(s.verts, plants.shape(look).verts, look)
            self.assertLessEqual(len(s.faces), 440, look)
            self.assertEqual({len(s.verts)}, {len(s.normals), len(s.uvs)}, look)
            for n in s.normals:
                self.assertAlmostEqual(math.hypot(*n), 1.0, places=6)
            for f in s.faces:
                self.assertGreater(math.hypot(*normal(*(s.verts[i] for i in f))), 1e-6, look)

    def test_the_core_shows_a_covered_place_of_the_picture(self):
        # its triangles are one point in the picture; a gap there would make the core see-through
        for card, (u, v) in plants.SOLID.items():
            tone, cover = leafcard.card(card)
            n = len(cover)
            i, j = round(v * n), round(u * n)
            self.assertGreater(cover[i - 2 : i + 3, j - 2 : j + 3].min(), 0.99, card)
            self.assertLess(tone[i, j].max(), 1.0)

    def test_the_pictures_are_the_same_every_time_and_leave_the_card_free_at_its_sides(self):
        for card in leafcard.CARDS:
            tone, cover = leafcard.card(card, 128)
            self.assertTrue((tone == leafcard.card(card, 128)[0]).all(), card)
            self.assertEqual((cover[-1].max(), cover[:, 0].max(), cover[:, -1].max()), (0, 0, 0))
            self.assertTrue(0.35 < (cover > 0.5).mean() < 0.65, card)

    def test_the_first_cards_already_cover_the_whole_plant(self):
        # a far plant is drawn with the first part of its cards only
        for look in ("green", "red", "cone", "juniper"):
            s = plants.shape(look)
            cards = [f for f in s.faces if s.uvs[f[0]] != s.solid]
            part = cards[: len(cards) // 3]
            for sign_x in (-1, 1):
                for sign_y in (-1, 1):
                    here = [
                        f
                        for f in part
                        if sign_x * sum(s.verts[i][0] for i in f) > 0
                        and sign_y * sum(s.verts[i][1] for i in f) > 0
                    ]
                    self.assertGreater(len(here), len(part) / 8, look)

    def test_the_leaves_of_a_shrub_face_out(self):
        for look in ("green", "red", "cone", "juniper"):
            s = plants.shape(look)
            out = 0
            for f in s.faces:
                a, b, c = (s.verts[i] for i in f)
                mid = [sum(p) / 3 for p in zip(a, b, c, strict=True)]
                away = (mid[0], mid[1], mid[2] - 0.35)
                out += sum(p * q for p, q in zip(normal(a, b, c), away, strict=True)) > 0
            self.assertGreater(out / len(s.faces), 0.93, look)

    def test_a_large_plant_has_more_cards_and_smaller_twigs(self):
        for look in ("green", "red", "cone", "juniper"):
            small, tall = plants.shape(look), plants.shape(look, tall=True)
            self.assertGreater(len(tall.faces), 1.6 * len(small.faces), look)
            self.assertLessEqual(len(tall.faces), 800, look)
            self.assertEqual([max(c for q in s.uvs for c in q) for s in (small, tall)], [1.0, 2.0])
        grass = [len(plants.shape("grass", tall=tall).faces) for tall in (False, True)]
        self.assertEqual(*grass)

    def test_blossoms_are_faces_of_their_own_on_the_outside_of_the_plant(self):
        plain, s = plants.shape("green"), plants.shape("green", flower=True)
        self.assertEqual(set(plain.slots), {0})
        self.assertEqual(s.slots.count(0), len(plain.faces))
        petals = [f for f, k in zip(s.faces, s.slots, strict=True) if k == 1]
        self.assertGreater(len(petals), 60)
        for f in petals:
            a, b, c = (s.verts[i] for i in f)
            mid = [sum(p) / 3 for p in zip(a, b, c, strict=True)]
            n = normal(a, b, c)
            self.assertGreater(sum(p * q for p, q in zip(n, (*mid[:2], 0.6), strict=True)), 0)
            self.assertGreater(mid[2], 0.3)


class Points(unittest.TestCase):
    def test_an_unknown_look_stops_the_build(self):
        layout.check_point({"name": "p", "kind": "clump", "look": "red"})
        with self.assertRaisesRegex(ValueError, "unknown look 'pink'"):
            layout.check_point({"name": "p", "kind": "clump", "look": "pink"})

    def test_a_plants_own_colours_are_checked(self):
        layout.check_point({"name": "p", "kind": "clump", "colour": "#c3c9c2", "flower": "cream"})
        layout.check_point({"name": "p", "kind": "planter", "flower": "#b3202c"})
        for key, value in (("colour", "cream"), ("flower", "crimson"), ("flower", "#12")):
            with self.assertRaisesRegex(ValueError, f"{key} '{value}' is no colour"):
                layout.check_point({"name": "p", "kind": "clump", key: value})

    def test_a_planter_takes_a_plant_of_a_known_look_or_none(self):
        layout.check_point({"name": "p", "kind": "planter"})
        layout.check_point({"name": "p", "kind": "planter", "look": "cone"})
        with self.assertRaisesRegex(ValueError, "unknown look 'pink'"):
            layout.check_point({"name": "p", "kind": "planter", "look": "pink"})

    def test_an_unknown_fence_stops_the_build(self):
        # it was built as chain link before, without a word
        for kind in ("rail_tubes", "rail_pickets", "wall_stone", "hedge", "chain_link_black"):
            layout.check_fence({"name": "f", "kind": kind})
        layout.check_fence({"name": "a fence without a kind is chain link"})
        with self.assertRaisesRegex(ValueError, "fence 'f': unknown kind 'handrail'"):
            layout.check_fence({"name": "f", "kind": "handrail"})

    def test_an_unknown_flag_stops_the_build(self):
        layout.check_point({"name": "f", "kind": "flagpole", "flags": ["us", "nj", "seal"]})
        with self.assertRaisesRegex(ValueError, "point 'f': a flag is one of"):
            layout.check_point({"name": "f", "kind": "flagpole", "flags": ["usa"]})

    def test_a_wire_joins_two_poles_that_exist(self):
        lights = {"name": "walk", "kind": "string_lights", "poles": [[0, 0], [5, 0]]}
        layout.check_point({**lights, "wires": [[0, 1]]})
        for wires in ([[0, 2]], [[0]], [[-1, 0]]):
            with self.assertRaisesRegex(ValueError, "each wire joins two of its 2 poles"):
                layout.check_point({**lights, "wires": wires})


class Levels(unittest.TestCase):
    """Walls and things on terraces: levels given in the plan, not read off the graded LiDAR."""

    def test_a_wall_top_runs_from_one_level_to_the_other_by_length(self):
        path = [(0, 0), (1, 0), (4, 0), (4, 6)]
        self.assertEqual(geom.graded(path, 5), [5, 5, 5, 5])
        self.assertEqual(geom.graded(path, [10, 20]), [10, 11, 14, 20])
        self.assertEqual(geom.graded(path, [10, 20, 10]), [10, 12, 18, 10])

    def test_a_thing_stands_on_the_highest_surface_that_has_a_level(self):
        square = [(0, 0), (10, 0), (10, 10), (0, 10)]
        row = [(0, 0), (10, 0), (10, 4), (0, 4)]
        flat = [[0, 0, 7], [10, 0, 7], [0, 4, 7]]
        low = [[0, 0, 5], [9, 0, 5], [0, 9, 5]]
        hole = [(1, 1), (2, 1), (2, 2), (1, 2)]
        surfaces = [  # sorted by layer, as layout.load leaves them
            {"name": "lawn", "ring": square, "holes": [], "field": low},
            {"name": "row", "ring": row, "holes": [hole], "field": flat},
            {"name": "pond", "ring": [(6, 6), (9, 6), (9, 9), (6, 9)], "holes": [], "level": 3.5},
            {"name": "walk", "ring": [(4, 0), (5, 0), (5, 10), (4, 10)], "holes": []},
        ]
        at = court_steps.own_level(surfaces)
        self.assertAlmostEqual(at(3, 3), 7)
        self.assertAlmostEqual(at(1.5, 1.5), 5, msg="in the row's hole the lawn counts")
        self.assertAlmostEqual(at(7, 7), 3.5)
        self.assertIsNone(at(4.5, 3), "a graded walk lies on top here: its height is the terrain's")
        self.assertIsNone(at(20, 20))


if __name__ == "__main__":
    unittest.main()
