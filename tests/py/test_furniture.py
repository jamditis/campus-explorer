"""The plants' shapes (blender/scripted/plants.py) and what a plan may ask of the furniture. The
furniture's meshes are built in Blender by blender/smoke_test.py."""

import math
import sys
import unittest
from pathlib import Path

import numpy as np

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
            least = 0.18 if card in ("blades", "reeds") else 0.35  # grass is mostly gaps
            self.assertTrue(least < (cover > 0.5).mean() < 0.65, card)

    def test_a_blade_of_grass_is_narrow_and_its_foot_is_closed(self):
        # a real blade is about 1 cm wide on a plant 1 m high; the old ones were 4 to 8 cm
        for card in ("blades", "reeds"):
            _tone, cover = leafcard.card(card)
            n = len(cover)
            row = np.flatnonzero(np.diff((cover[n // 2] > 0.5).astype(int)))
            runs = row[1::2] - row[::2]
            self.assertGreater(len(runs), 12, card)
            self.assertLess(np.median(runs) / n, 0.02, card)
            foot = cover[2 : n // 20, round(0.36 * n) : round(0.64 * n)]
            self.assertGreater((foot > 0.5).mean(), 0.85, card)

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
        # and from HIGH on the same cards with twigs half as large
        high = plants.shape("cone", tall=2)
        self.assertEqual(len(high.faces), len(plants.shape("cone", tall=1).faces))
        self.assertEqual(max(u for u, _ in high.uvs), 4.0)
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

    def test_bedding_flowers_hide_most_of_their_leaves(self):
        # a cushion (petunias) seen from above and a feathered flower (celosia) from the side: what
        # a flower bed shows is its blossoms' colour
        for look, away in (
            ("cushion", (0.0, 0.0, 1.0)),
            ("bedding", (0.0, 0.0, 1.0)),
            ("plume", (0.0, -1.0, 0.25)),
        ):
            s = plants.shape(look, flower=True)
            faced = [0.0, 0.0]
            for f, k in zip(s.faces, s.slots, strict=True):
                n = normal(*(s.verts[i] for i in f))
                faced[k] += max(0.0, sum(p * q for p, q in zip(n, away, strict=True)))
            self.assertGreater(faced[1], 0.6 * faced[0], look)

    def test_a_flower_bed_seen_from_the_air_is_its_flowers(self):
        # far away the leaf cards close up: none may stand over the blossoms
        for look, reach in (("cushion", 0.75), ("bedding", 0.55)):
            s = plants.shape(look, flower=True)
            tops = [0, 0]
            for i in range(400):
                r, a = reach * math.sqrt((i + 0.5) / 400), i * 2.399963
                x, y, best = r * math.cos(a), r * math.sin(a), (-1.0, 0)
                for f, k in zip(s.faces, s.slots, strict=True):
                    (ax, ay, az), (bx, by, bz), (cx, cy, cz) = (s.verts[j] for j in f)
                    whole = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay)
                    if abs(whole) < 1e-9:
                        continue
                    u = ((bx - x) * (cy - y) - (cx - x) * (by - y)) / whole
                    v = ((cx - x) * (ay - y) - (ax - x) * (cy - y)) / whole
                    if u >= 0 and v >= 0 and u + v <= 1:
                        best = max(best, (u * az + v * bz + (1 - u - v) * cz, k))
                tops[best[1]] += 1
            self.assertGreater(tops[1], 0.7 * sum(tops), look)

    def test_a_bed_of_hundreds_is_light(self):
        # the bed round the stage of the amphitheatre holds about 800 of them
        self.assertLess(len(plants.shape("bedding", flower=True).faces), 130)

    def test_a_blade_with_two_faces_shows_each_from_its_own_side(self):
        # drawn from both sides, the back face would lie over the front one with its light turned
        for look in plants.LOOKS:
            s = plants.shape(look)
            faces = {tuple(sorted(map(s.verts.__getitem__, f))) for f in s.faces}
            self.assertEqual(s.doubled, len(faces) < len(s.faces), look)

    def test_a_grass_is_a_round_plant_from_every_side(self):
        # its cards stand all round the foot: no side of it is a card seen on edge only
        for look in ("grass", "straw"):
            s = plants.shape(look)
            wide = plants.LOOKS[look]["wide"]
            for k in range(12):
                a = math.tau * k / 12
                reach = max(v[0] * math.cos(a) + v[1] * math.sin(a) for v in s.verts)
                self.assertGreater(reach, 0.75 * wide, look)
                seen = 0.0
                for f in s.faces:
                    n = normal(*(s.verts[i] for i in f))
                    seen += abs(n[0] * math.cos(a) + n[1] * math.sin(a)) / 2
                self.assertGreater(seen, 1.5, look)

    def test_a_broad_plant_has_wide_leaves(self):
        # across the picture at half its height: how wide the covered runs are
        wide = {}
        for look in ("grass", "broad"):
            _tone, cover = leafcard.card(plants.LOOKS[look]["card"])
            n = len(cover)
            row = np.flatnonzero(np.diff((cover[n // 2] > 0.5).astype(int)))
            wide[look] = np.mean(row[1::2] - row[::2]) / n
        self.assertGreater(wide["broad"], 3 * wide["grass"])


class Hedges(unittest.TestCase):
    """A clipped hedge: leaves over a dark solid core that stops a walker."""

    LINE = [(0.0, 0.0), (6.0, 0.0), (6.0, 4.0)]

    def leaves(self, s):
        """The middle of every card: its four corners follow each other."""
        first = s.slots.index(0)
        return [
            tuple(sum(s.verts[j][k] for j in {*s.faces[n], *s.faces[n + 1]}) / 4 for k in range(3))
            for n in range(first, len(s.faces), 2)
        ]

    def test_a_hedge_has_its_height_and_width(self):
        s = plants.row(self.LINE, 0.8, 0.9)
        xs, ys, zs = zip(*s.verts, strict=True)
        self.assertAlmostEqual(max(zs), 0.8, delta=0.1)  # a few shoots stand out
        self.assertLess(min(zs), 0.0)
        self.assertAlmostEqual(min(ys), -0.45, delta=0.12)
        self.assertAlmostEqual(max(xs), 6.45, delta=0.12)

    def test_leaves_cover_the_top_and_the_sides_without_a_gap(self):
        mids = self.leaves(plants.row(self.LINE, 0.8, 0.9))
        for k in range(20):
            x = 0.2 + 0.25 * k
            for y, z in ((0.0, 0.76), (-0.25, 0.76), (-0.42, 0.45), (-0.42, 0.15), (0.42, 0.3)):
                near = min(math.dist((x, y, z), m) for m in mids)
                self.assertLess(near, 0.2, (x, y, z))

    def test_its_top_is_the_densest_part_and_the_core_under_it_is_lit(self):
        # a walker looks down on the top in full sun: a dark hole there is the first thing one sees
        s = plants.row([(0.0, 0.0), (20.0, 0.0)], 0.8, 0.9)
        mids = [m for m in self.leaves(s) if 1 < m[0] < 19]
        top = sum(m[2] > 0.6 and abs(m[1]) < 0.2 for m in mids) / 0.4
        side = sum(m[1] < -0.3 and 0.2 < m[2] < 0.5 for m in mids) / 0.3
        self.assertGreater(top, 1.25 * side)
        core = {i for f, k in zip(s.faces, s.slots, strict=True) if k == 1 for i in f}
        self.assertTrue(all(s.normals[i][2] > 0.5 for i in core if s.verts[i][2] > 0.6))

    def test_the_sky_lights_the_sides_of_the_core(self):
        # a gap between the leaves of a side shows the core: deep green, not a black hole
        s = plants.row(self.LINE, 0.8, 0.9)
        core = {i for f, k in zip(s.faces, s.slots, strict=True) if k == 1 for i in f}
        self.assertTrue(all(s.normals[i][2] > 0.2 for i in core))

    def test_the_faces_of_the_core_look_outward(self):
        # the viewer turns the light round on a face that is wound the other way: a black hole
        s = plants.row(self.LINE, 0.8, 0.9)
        core = [f for f, k in zip(s.faces, s.slots, strict=True) if k == 1]
        ways = [e for f in core for e in zip(f, (*f[1:], f[0]), strict=True)]
        self.assertEqual(len(ways), len(set(ways)))  # neighbours are wound the same way
        volume = 0.0
        for a, b, c in ([s.verts[i] for i in f] for f in core):
            volume += a[0] * (b[1] * c[2] - b[2] * c[1]) + a[1] * (b[2] * c[0] - b[0] * c[2])
            volume += a[2] * (b[0] * c[1] - b[1] * c[0])
        self.assertGreater(volume / 6, 3.0)  # m3; less than nothing when they look inward

    def test_a_solid_core_fills_the_hedge(self):
        s = plants.row(self.LINE, 0.8, 0.9)
        core = [f for f, k in zip(s.faces, s.slots, strict=True) if k == 1]
        zs = [s.verts[i][2] for f in core for i in f]
        self.assertGreater(max(zs), 0.6)
        ys = [s.verts[i][1] for f in core for i in f if s.verts[i][0] < 5]
        self.assertLess(min(ys), -0.3)
        self.assertGreater(max(ys), 0.3)
        edges = {}
        for f in core:  # closed: every edge has two faces
            for a, b in zip(f, (*f[1:], f[0]), strict=True):
                edges[frozenset((a, b))] = edges.get(frozenset((a, b)), 0) + 1
        self.assertEqual(set(edges.values()), {2})

    def test_a_hedge_stands_on_its_ground(self):
        s = plants.row([(0.0, 0.0), (10.0, 0.0)], 0.6, 0.8, lambda x, y: 0.1 * x)
        far = [z for x, _, z in s.verts if x > 9.9]
        self.assertAlmostEqual(max(far), 1.6, delta=0.14)

    def test_a_tall_row_costs_less_for_each_square_metre(self):
        low, tall = plants.row(self.LINE, 0.8, 0.9), plants.row(self.LINE, 6.0, 4.0)
        area = lambda h, w: 10.0 * (2 * h + w)  # noqa: E731
        self.assertLess(len(tall.faces) / area(6.0, 4.0), 0.5 * len(low.faces) / area(0.8, 0.9))
        self.assertLess(len(low.faces) / area(0.8, 0.9), 130)

    def test_a_far_row_takes_larger_and_fewer_cards(self):
        near, far = plants.row(self.LINE, 3.3, 2.4), plants.row(self.LINE, 3.3, 2.4, twig=0.9)
        self.assertLess(len(far.faces), 0.5 * len(near.faces))
        self.assertAlmostEqual(max(v[2] for v in far.verts), 3.3, delta=0.3)
        # the picture is drawn three times across a card of 0.9 m, twice across one of 0.6 m: the
        # twigs keep their size
        self.assertEqual((max(u for u, _ in near.uvs), max(u for u, _ in far.uvs)), (2.0, 3.0))


class Beds(unittest.TestCase):
    """A point with a `ring` is a bed set with one kind of plant."""

    RING = [[0, 0], [8, 0], [8, 3], [0, 3]]

    def bed(self, **own):
        return {"name": "b", "kind": "clump", "ring": self.RING, "spacing": 0.5, **own}

    def test_a_bed_is_filled_evenly_and_the_same_every_time(self):
        got = layout.planted(self.bed(look="cushion", height=0.3))
        self.assertEqual(got, layout.planted(self.bed(look="cushion", height=0.3)))
        self.assertAlmostEqual(len(got), 24 / (0.5 * 0.5 * 0.866), delta=20)
        self.assertEqual([p["name"] for p in got[:2]], ["b 1", "b 2"])
        self.assertEqual({(p["kind"], p["look"]) for p in got}, {("clump", "cushion")})
        for p in got:
            self.assertNotIn("ring", p)
            self.assertTrue(geom.inside(self.RING, *p["at"]))
            self.assertAlmostEqual(p["height"], 0.3, delta=0.04)
            near = min(math.dist(p["at"], q["at"]) for q in got if q is not p)
            self.assertTrue(0.25 < near < 0.6, near)

    def test_a_bed_of_several_colours_mixes_them(self):
        got = layout.planted(self.bed(flower=["red", "cream", "#d8502a"]))
        counts = [sum(p["flower"] == c for p in got) for c in ("red", "cream", "#d8502a")]
        self.assertEqual(sum(counts), len(got))
        self.assertGreater(min(counts), len(got) / 5)

    def test_a_corner_radius_rounds_the_bed(self):
        ring = [[0, 0, 1.4], [3, 0, 1.4], [3, 3, 1.4], [0, 3, 1.4]]
        got = layout.planted(self.bed(ring=ring, spacing=0.3))
        self.assertGreater(min(math.dist(p["at"], (0, 0)) for p in got), 0.55)

    def test_a_plain_point_stays_as_it_is(self):
        for p in (
            {"name": "p", "kind": "clump", "at": [1, 2]},
            {"name": "a platform has a ring of its own", "kind": "mini_high", "ring": self.RING},
        ):
            layout.check_point(p)
            self.assertEqual(layout.planted(p), [p])

    def test_what_makes_no_bed_stops_the_build(self):
        layout.check_point(self.bed(flower=["red", "white"]))
        for own, why in (
            (dict(spacing=0.05), "spacing"),
            (dict(flower=["red", "crimson"]), "flower 'crimson' is no colour"),
        ):
            with self.assertRaisesRegex(ValueError, why):
                layout.check_point(self.bed(**own))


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
        for kind in ("rail_tubes", "rail_beam", "wall_stone", "hedge", "chain_link_black"):
            layout.check_fence({"name": "f", "kind": kind})
        layout.check_fence({"name": "a fence without a kind is chain link"})
        with self.assertRaisesRegex(ValueError, "fence 'f': unknown kind 'handrail'"):
            layout.check_fence({"name": "f", "kind": "handrail"})

    def test_an_unknown_flag_stops_the_build(self):
        layout.check_point({"name": "f", "kind": "flagpole", "flags": ["us", "nj", "seal"]})
        with self.assertRaisesRegex(ValueError, "point 'f': a flag is one of"):
            layout.check_point({"name": "f", "kind": "flagpole", "flags": ["usa"]})

    def test_a_sign_prints_only_lines_it_has_strokes_for(self):
        sign = {"name": "s", "kind": "post_sign", "lines": [["\u267f", 0.1], ["ENTRANCE", 0.03]]}
        layout.check_point(sign)
        with self.assertRaises(ValueError):
            layout.check_point({**sign, "lines": [["EXIT \u2191", 0.03]]})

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
