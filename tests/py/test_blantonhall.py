"""Blanton Hall's frame, ground floor, porch and roof: what the photographs (2017 to 2025) and the
2023 laser scan say, checked on the finished faces, and that every part is a closed solid."""

import json
import math
import sys
import unittest
from itertools import combinations
from pathlib import Path

SCRIPTED = Path(__file__).resolve().parents[2] / "blender" / "scripted"
sys.path[:0] = [str(Path(__file__).parent), str(SCRIPTED)]

import geom  # noqa: E402
import supersede  # noqa: E402
from blantonhall import ground, materials, porch, rooftop, walls  # noqa: E402
from facade import blocks  # noqa: E402
from facade.lines import frame  # noqa: E402
from solids import (  # noqa: E402
    bounds,
    faces_of,
    height,
    islands,
    loose,
    middle,
    openings,
    shared_planes,
    volume,
)

FOLDER = SCRIPTED / "blantonhall"
MODULES = {"walls": walls, "ground": ground, "porch": porch, "rooftop": rooftop}
PLANS = {n: json.loads((FOLDER / f"{n}.json").read_text())["buildings"][0] for n in MODULES}
ALL = {(n, label): (a, b) for n, m in MODULES.items() for label, a, b in m.parts(PLANS[n])}
BODY = ALL["walls", ""][0]
RING = [tuple(p) for p in PLANS["walls"]["ring"]]
STOREYS = [140.99, 143.615, 146.237, 148.859]
HIDDEN = {
    ("ground", "_doors_UNVERIFIED"),
    ("ground", "_west_walls_UNVERIFIED"),
    ("ground", "_west_columns_UNVERIFIED"),
    ("ground", "_arcade_walk_UNVERIFIED"),
    ("ground", "_dock_rail_UNVERIFIED"),
    ("rooftop", "_clerestory_UNVERIFIED"),
}


def everything(*but):
    return [f for key, (made, _) in ALL.items() if key[1] not in but for f in faces_of(made)]


def turned(faces, degrees):
    """Faces turned in plan, so that slanted edges do not hide in their bounding boxes."""
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return [[(c * x - s * y, s * x + c * y, z) for x, y, z in f] for f in faces]


def panes(side, deep=0.33, what=("glass",)):
    """The panes of an upper side: [(from, to, z0, z1)] in metres from the side's left corner."""
    line = blocks.side(RING, side)[0]
    return [(a, b, z0, z1) for a, b, z0, z1, _ in openings(BODY, line, deep, what)]


def cross(ring, i, j):
    """Whether two sides of a ring cross."""
    (a, b), (c, d) = ((ring[k], ring[(k + 1) % len(ring)]) for k in (i, j))

    def side(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])

    return side(a, b, c) * side(a, b, d) < 0 and side(c, d, a) * side(c, d, b) < 0


def near(found, want, within):
    return any(all(abs(a - b) < within for a, b in zip(f, want, strict=True)) for f in found)


class Solids(unittest.TestCase):
    def test_every_part_closes_and_looks_out(self):
        for key, (made, rods) in ALL.items():
            if not made and rods:
                continue
            with self.subTest(key):
                self.assertEqual(loose(faces_of(made))[:3], [])
                self.assertGreater(volume(faces_of(made)), 0)

    def test_every_single_solid_looks_out(self):
        for (name, label), (made, _) in ALL.items():
            faces = faces_of(made)
            if len(faces) > 6000:  # the frame: one body, checked above
                continue
            for piece in islands(faces):
                with self.subTest((name, label, bounds(piece))):
                    self.assertGreater(volume(piece, middle(piece)), 0)

    def test_the_corner_columns_do_not_cross_themselves(self):
        """The two sides of a narrow corner column meet before its full depth."""
        for label in ("_columns", "_west_columns_UNVERIFIED"):
            for face in faces_of(ALL["ground", label][0]):
                if len(face) < 5:
                    continue
                ring = [p[:2] for p in face]
                for i, j in combinations(range(len(ring)), 2):
                    if len({i, j, (i + 1) % len(ring), (j + 1) % len(ring)}) == 4:
                        self.assertFalse(cross(ring, i, j), face)

    def test_no_two_faces_in_view_share_a_plane(self):
        """The letters are left out: their strokes lie over each other as they were cut. Seen from
        one way a slanted edge between two faces can look like a strip they share; a real one shows
        from any."""
        flat = [
            face
            for (_, label), (made, _) in ALL.items()
            if label != "_letters"
            for key, faces in made
            if not key.startswith("round")
            for face in faces
        ]
        found = []
        for way in (17, 61):
            around = turned(flat, way)
            spots = shared_planes(around, around)
            found.append(turned([spots], -way)[0] if spots else [])
        both = {tuple(round(c, 1) for c in p) for p in found[0] for q in found[1]
                if math.dist(p, q) < 0.4}  # fmt: skip
        # two spots of 2 by 2 cm at the porch's upper edge, beside the columns that end it
        self.assertEqual(both - {(45.2, -0.7, 139.9), (61.5, -0.7, 139.9)}, set())

    def test_the_materials_are_those_in_use(self):
        used = {key.split()[-1] for made, _ in ALL.values() for key, faces in made if faces}
        used |= {rod[0] for _, rods in ALL.values() for rod in rods}
        self.assertEqual(used, set(materials.MATERIALS))

    def test_the_names_are_short_enough_for_blender(self):
        for name, label in ALL:
            self.assertLessEqual(len(f"SW_Blanton_Hall_{name}{label}"), 63)

    def test_the_hall_stays_light(self):
        self.assertLess(sum(len(f) - 2 for f in everything()), 70000)

    def test_what_no_photograph_shows_says_so_in_its_name(self):
        self.assertEqual({key for key in ALL if key[1].endswith("_UNVERIFIED")}, HIDDEN)

    def test_walls_and_columns_stand_in_the_ground(self):
        """The lowest old ground beside the hall lies at 135.83."""
        for label in ("_walls", "_west_walls_UNVERIFIED", "_columns", "_west_columns_UNVERIFIED"):
            self.assertLess(bounds(faces_of(ALL["ground", label][0]))[2][0], 135.5)


class Frame(unittest.TestCase):
    def test_nineteen_bays_with_a_joint_after_the_eleventh(self):
        bays = [b for b in walls.openings(PLANS["walls"], "south_east")]
        self.assertEqual(len(bays), 19)
        middles = [(a + b) / 2 - 0.08 for a, b, _ in bays]
        for i, s in enumerate(middles):
            with self.subTest(i):
                want = 2.18 + 4.1 * i  # the bays beside the joint and at the ends are narrower
                self.assertAlmostEqual(s, want, delta=0.11 if i in (0, 10, 11, 18) else 0.03)

    def test_a_broad_pane_and_a_narrow_sash_in_every_bay_of_the_plaza_front(self):
        """Measured in the photograph of 2017 at the fourth bay: pane 0.10 to 2.93 m from the
        column, sash to 3.74 m, glass 0.935 to 1.70 m over the floor line (2023: 0.93 to 1.71)."""
        glass, sash = panes(0, what=("glass", "blind")), panes(0, 0.33, ("screen",))
        for i in (1, 3, 5, 7, 9, 15, 17):
            a = 0.295 + 0.08 + 4.1 * i + (0.016 if i > 10 else -0.016) if i else 0.375
            for b in STOREYS:
                with self.subTest((i, b)):
                    self.assertTrue(near(glass, (a + 0.10, a + 2.93, b + 0.935, b + 1.703), 0.03))
                    self.assertTrue(near(sash, (a + 3.06, a + 3.68, b + 0.99, b + 1.65), 0.05))

    def test_ten_blinds_are_drawn_on_the_plaza_front(self):
        """The panes that were pale from top to bottom in the photograph of 2017."""
        drawn = panes(0, 0.7, ("blind",))
        self.assertEqual(len(drawn), 10)
        self.assertTrue(near(drawn, (4.459 + 0.1, 4.459 + 2.93, 149.794, 150.562), 0.05))

    def test_the_other_fronts_have_their_bays(self):
        """Panels south, east and north-east; brown block under the windows to the north-west and
        the west; one closed bay beside the open joint."""
        for name, many, kinds in (
            ("east", 11, {"panel": 10, "slot": 1}),
            ("north_east", 5, {"panel": 4, "slot": 1}),
            ("north_west", 19, {"block": 18, "closed": 1}),
            ("west", 11, {"block": 10, "slot": 1}),
            ("south_west", 5, {"panel": 4, "slot": 1}),
        ):
            with self.subTest(name):
                found = [kind for *_, kind in walls.openings(PLANS["walls"], name)]
                self.assertEqual(len(found), many)
                self.assertEqual({k: found.count(k) for k in set(found)}, kinds)

    def test_the_parapet_and_the_corners(self):
        for part, top in (("_parapet", 152.4), ("", 151.6)):
            self.assertAlmostEqual(bounds(faces_of(ALL["walls", part][0]))[2][1], top, delta=0.01)
        s, u, _ = bounds(faces_of(BODY))
        for got, want in zip((*s, *u), (-12.7, 107.4, -0.84, 40.98), strict=True):
            self.assertAlmostEqual(got, want, delta=0.03)

    def test_the_columns_between_the_open_bays_end_on_the_first_beam(self):
        """In the passage only every second column goes down to the floor."""
        concrete = faces_of(BODY, "concrete")
        for s in (4.22, 12.42, 20.62, 28.82, 37.02):
            face = [f for f in concrete if all(abs(u + 0.84) < 1e-6 for _, u, _ in f)]
            at = [f for f in face if min(p[0] for p in f) < s < max(p[0] for p in f)]
            self.assertAlmostEqual(min(p[2] for f in at for p in f), 140.76, delta=0.01)


class Ground(unittest.TestCase):
    def test_the_passage_is_open_and_dry(self):
        """The floor lies at 136.72 from the front to the block wall 4.3 m behind it."""
        walk = faces_of(ALL["ground", "_passage_walk"][0])
        solid = faces_of(ALL["ground", "_walls"][0]) + faces_of(ALL["ground", "_columns"][0])
        for s in (6.0, 14.0, 22.0, 30.0, 38.0, 43.0, 49.0, 52.0):
            for u in (0.4, 1.8, 3.0):
                with self.subTest((s, u)):
                    self.assertAlmostEqual(height(walk, s, u), 136.72, delta=0.005)
                    self.assertIsNone(height(solid, s, u))

    def test_the_walk_round_the_west_corner_goes_on(self):
        """Known from street pictures and from a person who knows the building."""
        walk = faces_of(ALL["ground", "_arcade_walk_UNVERIFIED"][0])
        solid = [f for k, (made, _) in ALL.items() if k[0] == "ground" for f in faces_of(made)
                 if "walk" not in k[1]]  # fmt: skip
        for x, y in ((92.3, 424.1), (98.7, 439.3), (105.1, 454.5)):
            c, w = math.cos(math.radians(21.56)), math.sin(math.radians(21.56))
            s, u = (x - 105.08) * c + (y - 413.68) * w, (y - 413.68) * c - (x - 105.08) * w
            with self.subTest((x, y)):
                self.assertAlmostEqual(height(walk, s, u), 136.72, delta=0.005)
                self.assertIsNone(height(solid, s, u))

    def test_the_porch_doors(self):
        """A pair of leaves behind the porch, 8.4 m behind the columns' face."""
        glass = [bounds([f]) for f in faces_of(ALL["ground", "_walls"][0], "glass")]
        behind = [b for b in glass if abs(b[1][0] - 7.67) < 0.04 and b[1][1] - b[1][0] < 0.001]
        for s0, s1 in ((46.85, 47.68), (47.74, 48.59)):
            with self.subTest(s0):
                self.assertTrue(
                    near(
                        [(*b[0], *b[2]) for b in behind], (s0 + 0.1, s1 - 0.1, 137.0, 139.02), 0.05
                    )
                )

    def test_the_east_glass_runs_from_column_to_column(self):
        """Seen in the photograph of 2017 beyond the trees: glass from 137.45 to 139.70, a kerb
        under it and a ledge over the lawn."""
        ring = [tuple(p) for p in PLANS["ground"]["walls"]["ring"]]
        line = blocks.side(ring, 5)[0]
        found = openings(ALL["ground", "_walls"][0], line, 0.3)
        full = [f for f in found if f[0] > 19 and f[1] - f[0] > 3.3]
        self.assertEqual(len(full), 5)
        for *_, z0, z1, _ in full:
            self.assertAlmostEqual(z0, 137.51, delta=0.03)
            self.assertAlmostEqual(z1, 139.64, delta=0.03)
        ledge = bounds(faces_of(ALL["ground", "_east_ledge"][0]))
        self.assertAlmostEqual(ledge[2][1], 137.3, delta=0.01)

    def test_the_loading_dock(self):
        """In the scan of 2023: a platform at 136.78 with two toothed bays, the yard at 135.58."""
        dock = faces_of(ALL["ground", "_dock"][0])
        for s, u in ((76.5, 45.0), (78.5, 48.5), (80.0, 46.0), (84.0, 45.5), (85.5, 43.0)):
            self.assertAlmostEqual(height(dock, s, u), 136.78, delta=0.03)
        for s, u in ((76.0, 48.0), (82.3, 46.0), (81.5, 48.0), (87.0, 45.0)):
            self.assertIsNone(height(dock, s, u))
        self.assertLess(bounds(dock)[2][0], 135.3)


class Porch(unittest.TestCase):
    def test_the_name_stands_on_the_band(self):
        letters = bounds(faces_of(ALL["porch", "_letters"][0], "bronze"))
        self.assertAlmostEqual(letters[0][0], 50.96, delta=0.03)
        self.assertAlmostEqual(letters[0][1], 55.94, delta=0.03)
        self.assertAlmostEqual(letters[2][0], 143.77, delta=0.02)
        self.assertAlmostEqual(letters[2][1], 144.1, delta=0.03)
        self.assertLess(letters[1][0], -0.86)

    def test_the_balcony_folds_between_its_columns(self):
        s, u, z = bounds(faces_of(ALL["porch", "_balcony"][0]))
        self.assertAlmostEqual(z[0], 139.8, delta=0.02)
        self.assertAlmostEqual(z[1], 140.93, delta=0.02)
        self.assertGreater(s[1] - s[0], 15)
        self.assertGreater(u[1], 3)

    def test_the_porch_is_open_over_two_storeys(self):
        """From the floor to the tiles under the third storey nothing stands behind the front but
        the balcony, the columns and the lamps."""
        for s, u in ((51.0, 0.4), (55.0, 0.4)):
            over = [height([f], s, u) for f in faces_of(BODY, "soffit")]
            self.assertNotIn(139.87, [round(z, 2) for z in over if z is not None])


class Roof(unittest.TestCase):
    def test_eight_round_fans_on_the_raised_roof(self):
        """1.37 m across the open hood in the photograph of 2017, from every angle."""
        hoods = [f for f in islands(faces_of(ALL["rooftop", "_fans"][0])) if bounds(f)[2][1] > 155]
        self.assertEqual(len(hoods), 8)
        for f in hoods:
            s, u, z = bounds(f)
            self.assertAlmostEqual(z[1], 155.65, delta=0.03)
            for way in (0, 45):
                a, b, _ = bounds(turned(f, way))
                self.assertAlmostEqual(a[1] - a[0], 1.37, delta=0.02)
                self.assertAlmostEqual(b[1] - b[0], 1.37, delta=0.02)
            middle_at = (sum(s) / 2, sum(u) / 2)
            self.assertLess(height(f, *middle_at), 155.3)  # open at the top

    def test_the_raised_roof_falls_from_a_ridge_to_both_eaves(self):
        """Medians of the scan of 2023, every metre across the roof."""
        roof = faces_of(ALL["rooftop", "_raised_roof"][0])
        for u, z in (
            (12.5, 153.647),
            (15.5, 153.682),
            (19.5, 153.734),
            (23.5, 153.7),
            (27.5, 153.651),
        ):
            for s in (18.0, 46.0, 76.0):
                self.assertAlmostEqual(height(roof, s, u), z, delta=0.03)

    def test_branches_and_brackets_stand_where_the_photograph_shows_them(self):
        """Read in the photograph of 2017 laid on the planes of the ducts and of the eave."""
        faces = islands(faces_of(ALL["rooftop", "_ducts"][0], "white"))
        front = sorted(sum(bounds(f)[0]) / 2 for f in faces if bounds(f)[1][1] < 6)
        for got, want in zip(
            front, (16.3, 24.5, 32.7, 40.9, 45.6, 53.3, 61.5, 69.7, 74.9), strict=True
        ):
            self.assertAlmostEqual(got, want, delta=0.1)
        steel = islands(faces_of(ALL["rooftop", "_eave_brackets"][0]))
        at = sorted(sum(bounds(f)[0]) / 2 for f in steel)
        for got, want in zip(at[:4], (10.5, 18.6, 26.8, 34.9), strict=True):
            self.assertAlmostEqual(got, want, delta=0.1)

    def test_nothing_hangs_over_the_parapet(self):
        """The ducts stand inside it."""
        inner = blocks.drawn_in(RING, [0.5] * 6)
        for label in ("_ducts", "_blocks", "_fans", "_raised_roof"):
            for face in faces_of(ALL["rooftop", label][0]):
                for s, u, _ in face:
                    self.assertTrue(geom.inside(inner, s, u), (label, s, u))


class Place(unittest.TestCase):
    def test_all_parts_share_one_frame(self):
        spots = {n: frame(p)(10.0, 5.0, 140.0) for n, p in PLANS.items()}
        for name, spot in spots.items():
            for a, b in zip(spot, spots["walls"], strict=True):
                self.assertAlmostEqual(a, b, delta=0.001, msg=name)

    def test_the_old_hall_goes_whole_and_nothing_else_does(self):
        plan = json.loads((FOLDER / "footprint.json").read_text())
        rules = plan["supersede"]["volumes"]
        self.assertTrue(plan["own_tiles"])
        for name in rules[0]["meshes"]:
            self.assertIn("Blanton", name)
        self.assertEqual(len(supersede.check_volumes(rules)), 1)


if __name__ == "__main__":
    unittest.main()
