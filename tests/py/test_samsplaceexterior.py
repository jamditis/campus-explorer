"""Sam's Place from outside: what the photographs and the 2023 laser scan say, checked on the
finished faces, and that every part is a closed solid."""

import json
import math
import sys
import unittest
from pathlib import Path

SCRIPTED = Path(__file__).resolve().parents[2] / "blender" / "scripted"
sys.path[:0] = [str(Path(__file__).parent), str(SCRIPTED)]

import geom  # noqa: E402
from facade import blocks, pickets  # noqa: E402
from facade.lines import frame  # noqa: E402
from machugaheights import terrace as stair  # noqa: E402
from samsplaceexterior import materials, panes, roof, terrace, walls  # noqa: E402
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

FOLDER = SCRIPTED / "samsplaceexterior"
MODULES = {"walls": walls, "roof": roof, "terrace": terrace}
PLANS = {n: json.loads((FOLDER / f"{n}.json").read_text())["buildings"][0] for n in MODULES}
ALL = {(n, label): made for n, m in MODULES.items() for label, made, _ in m.parts(PLANS[n])}
WALLS, ROOF = PLANS["walls"], PLANS["roof"]
ARCHES = [3.2 + 3.967 * k for k in range(15)]  # from the south
FLOOR = 131.2


def line_of(ring, k):
    return blocks.side([tuple(p) for p in ring], k)[0]


class Solids(unittest.TestCase):
    def test_every_part_closes_and_looks_out(self):
        for key, made in ALL.items():
            with self.subTest(key):
                self.assertEqual(loose(faces_of(made))[:3], [])
                self.assertGreater(volume(faces_of(made)), 0)

    def test_every_single_solid_looks_out(self):
        for key, made in ALL.items():
            faces = faces_of(made)
            if len(faces) > 1500:  # rails and guards come from tested pieces
                continue
            for piece in islands(faces):
                with self.subTest((key, bounds(piece))):
                    self.assertGreater(volume(piece, middle(piece)), 0)

    def test_the_building_stays_light(self):
        self.assertLess(sum(len(f) - 2 for made in ALL.values() for f in faces_of(made)), 33000)

    def test_the_materials_are_those_in_use(self):
        used = {key.split()[-1] for made in ALL.values() for key, faces in made if faces}
        self.assertEqual(used, set(materials.MATERIALS))

    def test_the_names_are_short_enough_for_blender(self):
        for _, label in ALL:
            self.assertLessEqual(len(f"SW_Sams_Place_outside{label}"), 63)
        self.assertEqual(len({label for _, label in ALL}), len(ALL))

    def test_no_two_faces_in_view_share_a_plane(self):
        """Neighbouring pieces of one material may, as the pier bands do at the corners."""
        kinds, everything = {}, []
        for (_, label), made in ALL.items():
            if label.endswith("rails") or label in ("_terrace_rail", "_snow_guards"):
                continue
            for key, faces in made:
                everything += faces
                if not key.startswith("round"):
                    kinds.setdefault(key, []).extend(faces)
        alone = sum(len(shared_planes(faces, everything)) for faces in kinds.values())
        whole = [f for faces in kinds.values() for f in faces]
        self.assertLessEqual(len(shared_planes(whole, everything)), alone)


class Arcade(unittest.TestCase):
    SKIN = faces_of(ALL["walls", "_arcade"])

    def under(self, s, u):
        """The lowest face over the arcade's floor at a place."""
        low = []
        for ring in self.SKIN:
            (s0, s1), (u0, u1), (z0, _) = bounds([ring])
            if s0 - 1e-6 < s < s1 + 1e-6 and u0 - 1e-6 < u < u1 + 1e-6:
                low.append(z0)
        return min(low)

    def test_fifteen_arches_to_the_road(self):
        self.assertEqual(len(WALLS["arches"]["west"]["at"]), 15)
        for s in ARCHES:
            with self.subTest(round(s, 2)):
                self.assertAlmostEqual(self.under(s, -0.6), 134.0, delta=0.02)
                for e in (-1.9, 1.9):
                    self.assertAlmostEqual(self.under(s + e, -0.6), FLOOR, delta=0.01)

    def test_three_arches_at_the_stair_and_one_to_the_south(self):
        for u in (-2.65, -6.7, -10.75):
            self.assertAlmostEqual(self.under(61.0, u), 134.0, delta=0.02)
        self.assertAlmostEqual(self.under(0.95, -2.78), 134.0, delta=0.02)

    def test_the_bands_of_the_piers_leave_the_arches_free(self):
        for ring in faces_of(ALL["walls", "_bands"], "wall"):
            (s0, _), (u0, u1), _ = bounds([ring])
            if -0.1 < s0 < 1.3:
                self.assertFalse(u0 < -2.78 < u1, ring)

    def test_a_window_stands_behind_each_arch(self):
        """The first and the last arch look into the arcade's ends."""
        line = line_of(WALLS["hall"]["ring"], WALLS["hall"]["sides"]["arcade"])
        found = openings(ALL["walls", "_hall"], line, 0.3)
        spots = {}
        for a0, a1, z0, z1, _ in found:
            s = line.at((a0 + a1) / 2, 0)[0]
            near = min(ARCHES, key=lambda c: abs(c - s))
            spots.setdefault(round(near, 2), []).append((a0, a1, z0, z1))
        self.assertEqual(sorted(spots), [round(s, 2) for s in ARCHES[1:14]])
        for s, group in spots.items():
            with self.subTest(s):
                self.assertAlmostEqual(max(p[3] for p in group), 133.9, delta=0.05)
                wide = max(p[1] for p in group) - min(p[0] for p in group)
                self.assertAlmostEqual(wide, 2.86, delta=0.05)

    def test_the_doors_are_shut_and_stand_on_the_floor(self):
        """The dining floor behind them is listed as closed (closed.json)."""
        leaves = [bounds(p) for p in islands(faces_of(ALL["walls", "_hall"], "leaf"))]
        self.assertAlmostEqual(min(b[2][0] for b in leaves), FLOOR + 0.02, delta=0.01)
        self.assertAlmostEqual(max(b[2][1] for b in leaves), 133.15, delta=0.01)
        door = json.loads((SCRIPTED / "closed.json").read_text())["closed"]["samsplace"]["door"]
        at = frame(WALLS)(WALLS["entrance"]["at"], -3.1, 0)
        self.assertLess(math.dist(at[:2], door[:2]), 6.2)

    def test_one_arch_opens_to_the_terrace(self):
        """The tenth from the north has no rail; the terrace lies level with the floor."""
        rails = [bounds(p) for p in islands(faces_of(ALL["walls", "_arcade_rails"]))]
        for s in ARCHES:
            there = [b for b in rails if b[0][0] < s < b[0][1] and abs(b[1][0] + 0.5) < 0.3]
            with self.subTest(round(s, 2)):
                self.assertEqual(bool(there), abs(s - ARCHES[5]) > 0.1)

    def test_the_rails_are_1_07_high(self):
        top = max(
            b[2][1] for b in map(lambda f: bounds([f]), faces_of(ALL["walls", "_arcade_rails"]))
        )
        self.assertAlmostEqual(top, 132.27, delta=0.01)


class Names(unittest.TestCase):
    def test_the_name_stands_on_three_sides(self):
        """To the south, to the north and over the northmost arch of the west side."""
        spots = [middle(p) for p in islands(faces_of(ALL["walls", "_names_and_lamps"], "letter"))]
        for side, (lo, hi), axis in (
            ("south", (0.6, 0.75), 0),
            ("north", (61.2, 61.4), 0),
            ("west", (-0.4, -0.2), 1),
        ):
            with self.subTest(side):
                self.assertGreaterEqual(len([p for p in spots if lo < p[axis] < hi]), 10)


class LowerStorey(unittest.TestCase):
    def test_windows_and_doors(self):
        line = line_of(WALLS["ring"], WALLS["sides"]["west"])
        found = openings(ALL["walls", "_lower_storey"], line, 0.3)
        rows = {}
        for a0, a1, *_ in found:
            s = line.at((a0 + a1) / 2, 0)[0]
            near = min((58.77, 54.79, 50.82, 46.87, 43.58), key=lambda c: abs(c - s))
            self.assertLess(abs(near - s), 1.0)
            rows[near] = rows.get(near, 0) + 1
        self.assertEqual(len(rows), 5)
        doors = faces_of(ALL["walls", "_lower_storey"], "door")
        flat = [bounds([f]) for f in doors if bounds([f])[2][1] - bounds([f])[2][0] > 1]
        self.assertEqual(len([b for b in flat if b[0][1] - b[0][0] > 0.5]), 5)
        self.assertAlmostEqual(min(b[2][0] for b in flat), 127.0, delta=0.06)

    def test_no_window_or_door_hides_a_downpipe(self):
        pipes = [bounds(p)[0] for p in islands(faces_of(ALL["roof", "_downpipes"]))]
        spans = [s for s, _ in WALLS["lower"]["surrounds"]]
        for lo, hi in pipes:
            for a, b in spans:
                self.assertFalse(a < (lo + hi) / 2 < b)


class Roof(unittest.TestCase):
    TILES = faces_of(ALL["roof", "_tiled_roof"], "tile")

    def test_the_slopes_of_the_scan(self):
        """Medians of the 2023 returns in cells of half a metre."""
        for s, u, z in (
            (30.0, -0.35, 135.33),
            (30.0, -2.5, 136.43),
            (30.0, -4.75, 137.5),
            (61.0, -6.0, 135.54),
            (58.5, -6.0, 136.8),
            (60.0, -13.0, 135.75),
            (54.0, -10.2, 137.2),
            (54.0, -18.6, 136.7),
            (52.0, -21.4, 137.8),
        ):
            with self.subTest((s, u)):
                self.assertAlmostEqual(height(self.TILES, s, u), z, delta=0.18)

    def test_the_flat_roof_behind_the_crest(self):
        gravel = faces_of(ALL["roof", "_flat_roof"], "gravel")
        for s, u in ((30, -10), (20, -14), (53, -7), (0, -11), (4, -20)):
            self.assertAlmostEqual(height(gravel, s, u), 135.5, delta=0.03)
        self.assertIsNone(height(gravel, 58, -7))

    def test_the_high_parapet(self):
        cap = faces_of(ALL["roof", "_roof_edges"], "coping")
        for s, u in ((0, -7.3), (-6.0, -11), (-2, -15.3), (2.8, -20)):
            self.assertAlmostEqual(height(cap, s, u), 138.5, delta=0.02)

    def test_the_guards_keep_to_the_north_half_of_the_west_slope(self):
        (s0, s1), (u0, u1), _ = bounds(faces_of(ALL["roof", "_snow_guards"], "coping"))
        self.assertGreater(s0, 33)
        self.assertLess(s1, 61.3)
        self.assertGreater(u0, -1)
        self.assertLess(u1, 0)

    def test_the_guards_stand_on_the_tiles(self):
        for piece in islands(faces_of(ALL["roof", "_snow_guards"], "coping"))[::7]:
            (s0, s1), (u0, u1), (z0, z1) = bounds(piece)
            z = height(self.TILES, (s0 + s1) / 2, (u0 + u1) / 2)
            self.assertTrue(z0 < z < z1, (s0, u0, z0, z))


class Terrace(unittest.TestCase):
    def test_the_curb_of_the_scan(self):
        """The middle of the raised returns along the edge, and their height."""
        curb = faces_of(ALL["terrace", "_terrace_wall"], "band")
        for s, u, z in (
            (21.5, 4.0, 131.41),
            (18.5, 4.7, 131.3),
            (13.5, 6.0, 131.14),
            (10.5, 6.3, 131.03),
            (5.5, 6.5, 130.84),
            (0.5, 6.0, 130.64),
        ):
            with self.subTest(s):
                self.assertAlmostEqual(height(curb, s, u), z, delta=0.06)

    def test_the_wall_leaves_the_open_arch_free(self):
        (s0, _), _, _ = bounds(faces_of(ALL["terrace", "_terrace_wall"]))
        self.assertLess(s0, 0)
        wall = [bounds([f]) for f in faces_of(ALL["terrace", "_terrace_wall"])]
        for b in wall:
            if b[1][0] < 0.5:
                self.assertGreater(b[0][0], ARCHES[5] + 1.49)

    def test_the_stair_of_the_heights_stands_beside_the_north_wall(self):
        """Its side wall and the arcade's wall touch and do not run into each other."""
        plan = json.loads((SCRIPTED / "machugaheights" / "terrace.json").read_text())
        plan = plan["buildings"][0]
        self.assertEqual(plan["frame"], WALLS["frame"])
        made = dict((label, m) for label, m, _ in stair.parts(plan))
        (s0, _), _, _ = bounds(faces_of(made["_stair"], "tan"))
        self.assertAlmostEqual(s0, 61.25, delta=0.06)


class Dock(unittest.TestCase):
    """The loading dock behind the building, by the scan and the photograph from the east."""

    MADE = ALL["terrace", "_loading_dock"]

    def test_the_platform_and_its_side_wall(self):
        for s, u, z in ((-5.0, -17.5, 131.3), (1.0, -16.5, 131.3), (-6.2, -17.0, 132.4)):
            with self.subTest((s, u)):
                self.assertAlmostEqual(height(faces_of(self.MADE), s, u), z, delta=0.05)

    def test_the_door_stands_at_the_platform(self):
        (s0, _), (_, u1), (z0, z1) = bounds(faces_of(ALL["walls", "_hall"], "duct"))
        self.assertAlmostEqual(s0, -5.05, delta=0.05)
        self.assertGreater(u1, -15.75)
        self.assertAlmostEqual(z0, 131.33, delta=0.02)
        self.assertAlmostEqual(z1, 133.95, delta=0.02)


class Shapes(unittest.TestCase):
    def test_a_pane_is_cut_out_of_a_round_head(self):
        w = {"half": 1.0, "crown": 3.0, "foot": 0.0, "under": 0.1, "bar": 0.1, "mullion": 0.2}
        w |= {"cross": 0.05, "bar_at": 1.0, "back": 0.1, "deep": 0.05}
        _, pieces = panes.window(5.0, w)
        glass = [p.ring for p in pieces if p.what == "glass"]
        self.assertEqual(len(glass), 4)
        for ring in glass:
            self.assertGreater(geom.area(ring), 0.5)
            self.assertLess(max(z for _, z in ring), 2.9001)

    def test_a_rail_up_a_slope_closes(self):
        n = {"top": 1.0, "foot": 0.1, "step": 0.13, "bar": 0.02, "post": 0.05, "posts": 1.5}
        faces = pickets.rail([(0, 0, 0), (3, 0, 1), (3, 4, 1)], n | {"rail": [0.05, 0.045]})
        self.assertEqual(loose(faces), [])
        self.assertAlmostEqual(bounds(faces)[2][1], 2.0, delta=0.01)


if __name__ == "__main__":
    unittest.main()
