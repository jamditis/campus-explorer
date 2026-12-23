"""Cole Hall's roofs, eaves and inner walls: what the drone photographs (2020 to 2024) and the 2023
laser scan say, checked on the finished faces, and that every part is a closed solid."""

import json
import math
import sys
import unittest
from pathlib import Path

SCRIPTED = Path(__file__).resolve().parents[2] / "blender" / "scripted"
sys.path[:0] = [str(Path(__file__).parent), str(SCRIPTED)]

import supersede  # noqa: E402
from coleexterior import body, eaves, innerwalls, materials, roofs, wingwall  # noqa: E402
from solids import bounds, faces_of, islands, loose, openings, shared_planes, volume  # noqa: E402

FOLDER = SCRIPTED / "coleexterior"
PLAN = json.loads((FOLDER / "body.json").read_text())["buildings"][0]
PARTS = {label: (pieces, rods) for label, pieces, rods in body.parts(PLAN)}
WALLS = {p["label"]: p for p in PLAN["walls"] if "groups" in p}


def faces(label):
    return [f for _, made in PARTS[label][0] for f in made]


class Solids(unittest.TestCase):
    def test_every_part_closes_and_looks_out(self):
        for label in PARTS:
            with self.subTest(label):
                self.assertEqual(loose(faces(label))[:3], [])
                self.assertGreater(volume(faces(label)), 0.05)

    def test_the_roofs_metal_looks_out(self):
        """The borders of the flat roofs and the valleys, small enough to hide in the sum above."""
        for key, count in (("copper", 2), ("valley", 8)):
            found = [volume(v) for made, _ in PARTS.values() for v in islands(faces_of(made, key))]
            self.assertGreaterEqual(len(found), count, key)
            self.assertGreater(min(found), 0, key)

    def test_every_material_is_known(self):
        used = {key.removeprefix("round ") for made, _ in PARTS.values() for key, _ in made}
        used |= {rod[0] for _, rods in PARTS.values() for rod in rods}
        self.assertEqual(used - set(materials.MATERIALS), set())

    def test_the_hall_stays_light(self):
        count = sum(len(f) - 2 for label in PARTS for f in faces(label))
        self.assertLess(count, 68000)

    def test_no_two_faces_of_a_wall_share_a_plane(self):
        for label, p in WALLS.items():
            with self.subTest(label):
                side, made = innerwalls.Side(p, True), faces(self.named(label))
                (s0, u0), (s1, u1) = side.line.at(0.3), side.line.at(p["long"] - 0.3)
                ends = [(min(a, b), max(a, b)) for a, b in ((s0, s1), (u0, u1))]
                k = 0 if ends[0][1] - ends[0][0] > 1 else 1
                seen = [
                    c
                    for c in shared_planes(made, made)
                    if ends[k][0] < c[k] < ends[k][1] and c[2] > p["foot"] + 0.5
                ]
                self.assertEqual(seen[:4], [])

    @staticmethod
    def named(label):
        return next(k for k in PARTS if k.startswith(f"_{label}_east"))


class Roofs(unittest.TestCase):
    def test_the_heights_of_the_scan(self):
        for s, u, z in ((-20, -33.39, 148.91), (20, -33.39, 148.91), (45.2, -45, 146.45)):
            self.assertAlmostEqual(roofs.height(s, u), z, delta=0.06)
        self.assertAlmostEqual(roofs.height(roofs.MIDDLE, -10), 148.78, delta=0.06)
        self.assertIsNone(roofs.height(20, -10))

    def test_the_hall_is_its_own_mirror_image(self):
        for a, u in ((14, -40), (20, -26), (45, -50), (30, -18), (5, -8)):
            self.assertEqual(roofs.height(roofs.MIDDLE + a, u), roofs.height(roofs.MIDDLE - a, u))

    def test_the_gutter_is_the_edge_of_everything(self):
        (s0, s1), (u0, _), _ = bounds(faces("_gutters"))
        self.assertAlmostEqual(s1 - roofs.MIDDLE, 52.09, delta=0.01)
        self.assertAlmostEqual(roofs.MIDDLE - s0, 52.09, delta=0.01)
        self.assertAlmostEqual(u0, -57.92, delta=0.01)
        (t0, t1), *_ = bounds(faces("_eave_tiles"))
        self.assertLess(t1, s1)
        self.assertGreater(t0, s0)

    def test_the_eave_runs_on_past_the_block_toward_the_green(self):
        """Its open end, read in five photographs on the block's side: u -3.20, and 0.45 m deep."""
        boards = [f for f in faces_of(PARTS["_roof"][0], "gutter") if min(p[1] for p in f) > -4]
        (s0, s1), (_, u1), (_, z1) = bounds(boards)
        self.assertAlmostEqual(u1, -3.20, delta=0.02)
        self.assertAlmostEqual(
            z1, roofs.height(10.0, -8) - 0.02 - (9.45 - 9.95) * 0.5593, delta=0.02
        )
        self.assertAlmostEqual((s1 - s0) / 2, 10.95, delta=0.02)
        white = bounds(faces_of(PARTS["_roof"][0], "wall"))
        self.assertAlmostEqual(white[1][0], -3.63, delta=0.02)

    def test_the_walls_close_under_the_soffit(self):
        soffit = bounds(faces("_soffits"))[2][0]
        for label in PARTS:
            if label.startswith(("_bar", "_leg", "_wing")):
                with self.subTest(label):
                    top = bounds(faces(label))[2][1]
                    self.assertGreater(top, soffit)
                    self.assertLess(top, PLAN["cover"]["under"])


class Windows(unittest.TestCase):
    """Middles and widths as read in the photographs, on the finished panes."""

    def panes(self, label, side):
        p = WALLS[label]
        line = innerwalls.Side(p, side == "east").line
        name = next(k for k in PARTS if k.startswith(f"_{label}_{side}"))
        return openings(PARTS[name][0], line), innerwalls.Side(p, side == "east")

    def test_the_rows(self):
        want = {"bar_south": (11, 11, 11), "leg_inner": (6, 6, 2), "leg_end": (4, 4, 2)}
        for label, count in want.items():
            for side in ("east", "west"):
                with self.subTest(label, side=side):
                    seen, _ = self.panes(label, side)
                    for (z0, z1), n in zip(
                        ((139.2, 141.8), (135.2, 137.8), (131.5, 133.8)), count, strict=True
                    ):
                        row = {
                            round(a0 + a1, 1) for a0, a1, b0, b1, *_ in seen if z0 < b0 and b1 < z1
                        }
                        self.assertGreaterEqual(len(row), n)

    def test_the_groups_stand_clear_of_each_other_and_of_the_corners(self):
        for label, p in WALLS.items():
            with self.subTest(label):
                edges = [(c - g["half"], c + g["half"]) for g in p["groups"] for c in g["at"]]
                self.assertGreater(edges[0][0], 0.3)
                self.assertLess(edges[-1][1], p["long"] - 0.3)
                for (_, end), (start, _) in zip(edges, edges[1:], strict=False):
                    self.assertGreater(start - end, 0.3)

    def test_the_same_window_in_both_halves(self):
        # a 28.13 .. 29.49 on the south bar, read in both halves
        for side, sign in (("east", 1), ("west", -1)):
            _, wall = self.panes("bar_south", side)
            s, u = wall.line.at(wall.a(19.32))
            self.assertAlmostEqual(sign * (s - roofs.MIDDLE), 28.81, delta=0.01)
            self.assertAlmostEqual(u, -43.24, delta=0.01)


class Eaves(unittest.TestCase):
    def test_the_pipes_stand_free_of_the_wing_toward_the_green(self):
        """That wing stands 0.1 m further west than the hall's middle."""
        for west, walls in ((False, (9.555, 9.44)), (True, (9.755, 9.64))):
            made, _ = eaves.pipes(PLAN, west)
            for u, wall in zip((-19.10, -3.84), walls, strict=True):
                shaft = [
                    s - roofs.MIDDLE
                    for ring in made
                    for s, v, z in ring
                    if abs(v - u) < 0.1 and s < roofs.MIDDLE + 11 and z < 142.0
                ]
                self.assertGreater(min(shaft), wall - 0.02)
                self.assertLess(min(shaft), wall + 0.05)

    def test_brackets_stand_in_the_hollows_of_the_scallops(self):
        spots = [line.at(a) for line, a in eaves.places(PLAN)]
        south = sorted(s - roofs.MIDDLE for s, u in spots if abs(u + 43.24) < 0.01)
        for a in (16.05, 17.84, 19.61, 29.70, 31.48, 33.26):
            self.assertLess(min(abs(a - b) for b in south), 0.06)

    def test_brackets_reach_past_the_soffit_and_stay_behind_the_gutter(self):
        lip = {-43.24: -44.90, -56.63: -58.12, -23.40: -21.87}
        e = PLAN["eaves"]
        out, back = max(o for o, _ in e["bracket"]["ring"]), min(o for o, _ in e["fascia"])
        edges = [u for _, u in e["soffit"]["path"]]
        for wall, edge in lip.items():
            self.assertLess(min(abs(u - wall) for u in edges), out - 0.2)
            self.assertGreater(abs(edge - wall) + back, out)

    def test_brackets_on_the_north_side_as_in_the_snow(self):
        """Read in a photograph from the Green: the feet on the wing's end and its inner wall."""
        spots = [line.at(a) for line, a in eaves.places(PLAN, True)]
        west = [(2 * roofs.MIDDLE - s, u) for s, u in spots]
        end = sorted((-s for s, u in west if abs(u + 14.55) < 0.01))
        seen = (26.86, 28.52, 30.20, 31.66, 32.96, 34.22, 35.69, 37.14, 38.60, 40.04, 41.54, 42.89)
        for a, b in zip(end, seen, strict=False):
            self.assertAlmostEqual(a, b, delta=0.06)
        inner = sorted(u for s, u in west if abs(s + 26.62) < 0.01)
        for u, v in zip(inner[1:], (-20.86, -19.46, -18.07, -16.39, -14.73), strict=True):
            self.assertAlmostEqual(u, v, delta=0.06)

    def test_a_downspout_leaves_the_gutter_and_reaches_the_ground(self):
        p = PLAN["eaves"]["pipe"]
        trough = PLAN["eaves"]["gutter"]
        self.assertGreater(p["top"], min(z for _, z in trough))
        self.assertLess(p["inside"], -min(o for o, _ in trough))
        for r in p["at"]:
            self.assertLess(r["foot"], 134.1 if "jog" in r else 133.3)

    def test_the_pipe_over_the_low_block_ends_on_its_roof(self):
        """It came through the roof into the open passage before."""
        west_side = json.loads((FOLDER / "west.json").read_text())["buildings"][0]
        roof = west_side["block"]["roof"]
        for west, foot in ((False, 130.9), (True, 134.05)):
            made, _ = eaves.pipes(PLAN, west)
            low = min(z for ring in made for s, u, z in ring if s > 50 and abs(u + 36.7) < 0.5)
            self.assertAlmostEqual(low, foot, places=2)
        self.assertTrue(0 < roof - foot < 0.1)


class Places(unittest.TestCase):
    def test_the_walls_meet_the_wings_ends(self):
        for p in PLAN["walls"]:
            if p["label"] == "wing_inner":
                self.assertAlmostEqual(p["start"][0], 26.67)
                self.assertAlmostEqual(p["start"][1] - p["long"], -23.60)
        self.assertGreaterEqual(wingwall.WINGS["wall"]["top"], 142.44)

    def test_the_base_of_a_wings_wall_in_a_court_is_open_where_its_window_or_louvre_is(self):
        for p in PLAN["walls"]:
            for c, foot, meet, *_ in p.get("small", []):
                self.assertTrue(p["foot"] < foot < meet < wingwall.WINGS["small"]["head"])
                self.assertLess(abs(c - p["great"]), wingwall.WINGS["great"]["half"])
        opened = [bool(p["small"]) + bool(p["vents"]) for p in PLAN["walls"] if "great" in p]
        self.assertEqual(opened, [1, 1])

    def test_what_goes_from_the_old_model(self):
        rules = json.loads((FOLDER / "footprint.json").read_text())["supersede"]["volumes"]
        supersede.check_volumes(rules)
        ring = next(v["ring"] for v in rules if "ring" in v)
        c, s = 0.971052, -0.238870
        for a, u in PLAN["eaves"]["path"]:
            for sign in (1, -1):
                x = roofs.MIDDLE + sign * a
                at = -105.2 + x * c - u * s, -62.85 + x * s + u * c
                self.assertTrue(self.inside(at, ring), (x, u))

    @staticmethod
    def inside(p, ring):
        turn = 0.0
        for q, r in zip(ring, [*ring[1:], ring[0]], strict=True):
            a, b = (math.atan2(k[1] - p[1], k[0] - p[0]) for k in (q, r))
            turn += math.remainder(b - a, 2 * math.pi)
        return abs(turn) > 3


if __name__ == "__main__":
    unittest.main()
