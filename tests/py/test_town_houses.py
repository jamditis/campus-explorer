"""Houses of the town kit (tools/town/houses.py): a roof's parts as walls, eaves and porches."""

import importlib
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
NAMES = ("facade", "mesh", "houses", "looks", "sides", "porches", "roofparts")


def load():
    """The kit's modules, which import one another by name; blender/scripted has names like them."""
    old = {n: sys.modules.pop(n, None) for n in NAMES}
    sys.path.insert(0, str(ROOT / "tools/town"))
    try:
        return {n: importlib.import_module(n) for n in NAMES}
    finally:
        sys.path.pop(0)
        for n, m in old.items():
            sys.modules.pop(n, None)
            if m:
                sys.modules[n] = m


KIT = load()
houses, mesh = KIT["houses"], KIT["mesh"]
MATS = {
    k: (k, k, "#808080")
    for k in ("wall", "base", "roof", "glass", "frame", "floor", "chimney", "sill", "head", "pier")
}
MATS |= {k: (k, f"{k}_x", "#808080") for k in ("trim", "door", "garage", "iron")}


def built(parts, street=None, **more):
    m = mesh.Mesh()
    row = dict(low=10.0, at=[0, 0], turn=[1, 0], parts=parts, **more)
    houses.House(m, row, MATS, lambda x, y: 10.0, street).build()
    return m


def faces(m, cat):
    for (mat, *_), (pos, nrm, idx) in m.parts.items():
        if mat[0] == cat:
            for i in range(0, len(idx), 3):
                yield [pos[k] for k in idx[i : i + 3]], nrm[idx[i]]


GABLE = [0, 8, 0, 12, "ridge_y", 6.0, 0.8]


def seen_into(m, z):
    """Where a level ray along x or y first meets the back of a face: an open slit."""
    tris = [t for (mat, *_) in m.parts for t, _ in faces(m, mat[0])]
    out = []
    for axis, way in ((0, 1), (0, -1), (1, 1), (1, -1)):
        for k in range(96):
            side, best = k * 0.17 - 0.97, None
            for t in tris:
                hit = crossing([(q[axis], q[1 - axis], q[2]) for q in t], side, z)
                if hit and (best is None or way * hit[0] < way * best[0]):
                    best = hit
            if best and best[1] * way * (1 if axis == 0 else -1) > 0:
                out.append((axis, way, round(side, 2), round(best[0], 2)))
    return out


def crossing(t, y, z):
    """Where the line along the first axis at (y, z) meets a triangle, and which way it looks."""
    (_, ay, az), (_, by, bz), (_, cy, cz) = t
    area = (by - ay) * (cz - az) - (cy - ay) * (bz - az)
    if abs(area) < 1e-9:
        return None
    u = ((y - ay) * (cz - az) - (cy - ay) * (z - az)) / area
    v = ((by - ay) * (z - az) - (y - ay) * (bz - az)) / area
    if u < 0 or v < 0 or u + v > 1:
        return None
    return t[0][0] + u * (t[1][0] - t[0][0]) + v * (t[2][0] - t[0][0]), area


def corners(pos, idx):
    """The triangles of a part."""
    flat = [int(k) for k in getattr(idx, "flat", idx)]
    return [[pos[k] for k in flat[n : n + 3]] for n in range(0, len(flat), 3)]


def holds(t, x, z):
    """Whether a triangle in a wall along x covers a point of it."""
    turn = [(b[0] - a[0]) * (z - a[2]) - (b[2] - a[2]) * (x - a[0]) for a, b in
            zip(t, t[1:] + t[:1], strict=True)]  # fmt: skip
    return all(k > 0 for k in turn) or all(k < 0 for k in turn)


class Houses(unittest.TestCase):
    def test_no_slit_where_two_wings_meet(self):
        """The walls stand in from the eaves; between a house and its wing the strip was open."""
        wings = {
            "a low wing": [GABLE, [8, 12, 3, 8, "ridge_x", 3.0, 0.5]],
            "a wing a little apart": [GABLE, [8.5, 12, 3, 8, "ridge_x", 3.0, 0.5]],
            "a corner": [[0, 12, 1, 6.5, "ridge_x", 6, 0.4],
                         [12, 15.5, 1, 12.5, "ridge_y", 4, 0.4]],
            "one behind the other": [[0, 8, 0, 5, "ridge_x", 6, 0.8],
                                     [2, 8, 5, 9, "ridge_x", 6, 0.8]],
            "less than half each": [[0, 8, 0, 9, "hip", 6, 0.4], [8, 15, 6, 15, "hip", 6, 0.4]],
        }  # fmt: skip
        for name, parts in wings.items():
            for z in (10.3, 11.6):
                with self.subTest(name, z=z):
                    self.assertEqual(seen_into(built(parts), z), [])

    def test_the_roof_looks_up_and_has_its_ridge(self):
        for kind in ("ridge_x", "ridge_y", "hip", "shed_n", "shed_w", "flat"):
            row = [0, 8, 0, 12, kind, 6.0, 0.8]
            m, p = built([row]), houses.Part(row)
            with self.subTest(kind):
                self.assertTrue(all(n[2] > 0.5 for _, n in faces(m, "roof")))
                top = max(q[2] for t, _ in faces(m, "roof") for q in t)
                self.assertAlmostEqual(top, 10 + p.top(), places=6)

    def test_walls_stay_under_the_roof_and_inside_the_eaves(self):
        p = houses.Part(GABLE)
        for t, _ in faces(built([GABLE]), "wall"):
            for x, y, z in t:
                self.assertTrue(0.3 < x < 7.7 and 0.3 < y < 11.7)
                self.assertLessEqual(z, 10 + p.z(x, y) + 0.01)

    def test_a_gable_that_a_wing_cuts_in_two_is_closed_up_to_the_roof(self):
        wing = [0, 2.5, -3, 0, "flat", 3.0, 0.0]
        p, area = houses.Part(GABLE), 0.0
        for t, n in faces(built([GABLE, wing]), "wall"):
            if n[1] < -0.9 and all(abs(q[1] - p.over["s"]) < 0.01 for q in t):
                (ax, _, az), (bx, _, bz), (cx, _, cz) = t
                if min(az, bz, cz) >= p.z(p.over["w"], 0) + 10 - 0.01:
                    area += abs((bx - ax) * (cz - az) - (cx - ax) * (bz - az)) / 2
        half = 4 - p.over["w"]
        self.assertAlmostEqual(area, 0.8 * half * half, delta=0.8)  # up to the soffit

    def test_the_foot_of_the_house_closes_at_its_corners(self):
        found = faces(built([GABLE]), "base")
        ends = {(round(x, 2), round(y, 2)) for t, _ in found for x, y, _ in t}
        self.assertEqual(len(ends), 4)  # two walls share each corner

    def test_a_low_roof_on_the_street_side_is_an_open_porch(self):
        porch = [0, 8, -2.5, 0, "shed_n", 3.0, 0.2]
        m = built([GABLE, porch], street=lambda x, y: y + 20)
        self.assertFalse([t for t, _ in faces(m, "wall") if min(q[1] for q in t) < -0.1])
        self.assertTrue(list(faces(m, "floor")))
        m = built([GABLE, porch], street=lambda x, y: 20 - y)  # behind the house: a room
        self.assertTrue([t for t, _ in faces(m, "wall") if min(q[1] for q in t) < -0.1])

    def test_no_wall_inside_where_two_parts_meet(self):
        wing = [2, 6, 12, 18, "ridge_y", 6.0, 0.8]
        for t, n in faces(built([[0, 8, 0, 12, "ridge_x", 6.0, 0.8], wing]), "wall"):
            x, y, z = (sum(q[k] for q in t) / 3 for k in range(3))
            inside = abs(y - 12) < 0.5 and 2.5 < x < 5.5 and abs(n[1]) > 0.9
            self.assertFalse(inside and z < 15.5)

    def test_a_dormer_looks_out_of_its_slope(self):
        m = built([[0, 8, 0, 12, "ridge_y", 6.0, 0.8]], dormers=[[6.5, 7.5, 5, 7, "e", 8.8]])
        self.assertTrue(
            [t for t, n in faces(m, "wall") if n[0] > 0.9 and min(q[2] for q in t) > 16.05]
        )

    def test_a_window_that_is_a_guess_on_one_side_is_marked_there_only(self):
        rows = {s: {"0": [], "1": 2, "2": 2} for s in ("front", "left", "right", "back")}
        names = {(0, -1): "front", (0, 1): "back", (-1, 0): "left", (1, 0): "right"}
        every = {(s, floor) for s in names.values() for floor in (1, 2)}
        for usual, want in (
            ("trim", set()),
            ("windows", every),
            ("windows.left", {("left", 1), ("left", 2)}),
            ("windows.front.2", {("front", 2)}),
        ):
            with self.subTest(usual), mock.patch.dict(MATS, frame=("frame", "window_x", "#808080")):
                m = built([GABLE], street=lambda x, y: y + 20, says={"windows": rows},
                          usual=frozenset([usual]), storeys=2)  # fmt: skip
                marked = {True: set(), False: set()}
                for (mat, *_, guess), (pos, nrm, _) in m.parts.items():
                    if mat[0] == "frame":
                        marked[guess] |= {(names[round(n[0]), round(n[1])], 1 + (q[2] > 13))
                                          for q, n in zip(pos, nrm, strict=True)
                                          if q[2] < 15.9}  # fmt: skip
                self.assertEqual(marked, {True: want, False: every - want})

    def test_a_chimney_may_have_a_colour_of_its_own(self):
        m = built([GABLE], chimneys=[[4, 3, 10.8], [4, 9, 10.8, ["brick", "#d8c7a0"]]],
                  says={"pots": 0})  # fmt: skip
        tops = {(mat[2], round(q[1])) for (mat, *_), (pos, *_) in m.parts.items()
                for q in pos if q[2] > 20}  # fmt: skip
        self.assertIn(("#808080", 3), tops)
        self.assertNotIn(("#808080", 9), tops)
        self.assertEqual({y for tone, y in tops if tone != "#808080"}, {9})

    def test_a_chimney_before_the_wall_goes_down_to_the_ground(self):
        wing = [GABLE[1], GABLE[1] + 4, 0, 4, "flat", 3, 0]

        def foot(y, x=4, parts=(GABLE,)):
            row = [[x, y, 10.8, ["brick", "#d8c7a0"]]]
            m = built([*parts], chimneys=row, says={"chimneys": row, "pots": 0})
            return min(q[2] for (mat, *_), (pos, *_) in m.parts.items()
                       if mat[0] == "brick" for q in pos)  # fmt: skip

        self.assertLess(foot(-0.25), foot(3) - 3)
        # beside a low wing, too: the wing is the part that it belongs to, not the house
        self.assertAlmostEqual(foot(4.25, GABLE[1] + 2, (GABLE, wing)), foot(-0.25), 2)

    def test_a_square_of_the_map_holds_its_own_faces_at_their_true_place(self):
        m = mesh.Mesh(160, "town", "T")
        m.box((10, 10), (1, 0), (1, 1), 0, 2, MATS["wall"])
        m.box((-10, 10), (1, 0), (1, 1), 0, 2, MATS["wall"])
        got = m.square(-1, 0, (0, -7040))
        self.assertEqual(got.triangles() * 2, m.triangles())
        ((pos, *_),) = got.parts.values()
        self.assertEqual({(round(x), round(y)) for x, y, _ in pos},
                         {(-11, -7031), (-9, -7031), (-9, -7029), (-11, -7029)})  # fmt: skip


class Looks(unittest.TestCase):
    def test_a_finish_that_no_source_gives_is_a_guess(self):
        looks, b = KIT["looks"], {"id": "s1_2", "tone": "#606060"}
        known = {"wall": ["brick", "#8a4b3c"], "roof": "#555555"}
        for table, sure in ((None, {"roof"}), (known, {"roof", "wall"})):
            mats, guess = looks.home_mats(b, table), looks.guessed(b, table)
            self.assertEqual({k for k in ("wall", "base", "roof") if mats[k] not in guess}, sure)

    def test_what_the_table_knows_of_a_house_stands_over_the_fit(self):
        looks, b = KIT["looks"], {"id": "s1_2", "parts": [GABLE], "low": 3}
        known = {"parts": [[*GABLE[:5], 5.5, 0.8]], "bay": 2.5, "wall": ["brick", "#8a4b3c"]}
        got = looks.shaped(b, known)
        self.assertEqual((got["parts"], got["bay"], got["low"]), (known["parts"], 2.5, 3))
        self.assertEqual(got["says"]["wall"], known["wall"])
        self.assertNotIn("wall", got["usual"])
        self.assertIn("porches", got["usual"])
        self.assertIn("wall", looks.shaped(b, None)["usual"])

    def test_a_gambrel_and_a_mansard_are_closed_and_as_high_as_the_scan_says(self):
        for form in ("gambrel", "mansard", "hip"):
            with self.subTest(form):
                (part,) = KIT["looks"].formed([GABLE], form)
                top = max(p[2] for t, _ in faces(built([part]), "roof") for p in t)
                self.assertAlmostEqual(top, 10 + 6.0 + 0.8 * 4, delta=0.05)
                for z in (11.0, 14.0, 10 + part[5] + 0.6):
                    self.assertEqual(seen_into(built([part]), z), [])

    def test_a_second_wall_in_one_plane_hides_no_window(self):
        looks, main = KIT["looks"], [0, 8, 0, 12, "ridge_x", 6.0, 0.6]
        known = {"front": "s", "windows": {"front": {"1": [[0.25, "sash"]], "2": []}}}
        for y0 in (0.0, 0.3):  # a cross gable in the plane of the front, and one behind it
            row = {"id": "s1_2", "low": 10.0, "at": [0, 0], "turn": [1, 0],
                   "parts": [main, [0, 4, y0, 6, "ridge_y", 6.0, 0.8]]}  # fmt: skip
            row, m = looks.shaped(row, known), mesh.Mesh(160, "town", "T")
            KIT["houses"].House(m, row, looks.home_mats(row, known), lambda x, y: 10.0,
                                lambda x, y: y + 30).build()  # fmt: skip
            wall = [t for key, (pos, _, idx) in m.parts.items() if "wall" in key[0][1]
                    for t in corners(pos, idx)]  # fmt: skip
            low = [t for t in wall if all(p[1] < 0.8 for p in t) and min(p[2] for p in t) < 12]
            self.assertTrue(low)
            self.assertFalse([t for t in low if holds(t, 2.18, 12.2)], y0)

    def test_shutters_stand_on_both_sides_of_a_window(self):
        looks = KIT["looks"]
        known = {"shutters": "#eceae2"}
        mats = looks.home_mats({"id": "s1_2"}, known)
        self.assertNotIn(mats["shutter"], looks.guessed({"id": "s1_2"}, known))
        self.assertNotIn("shutter", looks.home_mats({"id": "s1_2"}, None))
        m = mesh.Mesh(160, "town", "T")
        wall = KIT["facade"].Wall(m, (0, 0), (4, 0), mats)
        KIT["sides"].strip(wall, 0, 3, [(2.0, "sash", {})], {}, 1)
        xs = [p[0] for key, (pos, _, _) in m.parts.items() if key[0] == mats["shutter"]
              for p in pos]  # fmt: skip
        self.assertEqual((sum(x < 1.5 for x in xs), sum(x > 2.5 for x in xs)),
                         (len(xs) // 2, len(xs) // 2))  # fmt: skip
        self.assertGreater(len(xs), 0)

    def test_the_wall_of_a_gable_stays_under_its_roof(self):
        for kind in ("ridge_y", "gambrel_y"):
            part = [0, 8, 0, 12, kind, 6.0, 0.8]
            roof = houses.Part(part)
            high = [q[2] - 10.0 - roof.z(q[0], q[1]) for t, _ in faces(built([part]), "wall")
                    for q in t if q[2] > 16.5]  # fmt: skip
            self.assertTrue(high)
            self.assertLess(max(high), -0.1)

    def test_a_gable_window_stands_under_its_own_roof(self):
        def heads(row):
            look = {"front": "s", "windows": {"front": {"1": [], "2": [], "attic": row}}}
            m = built([[0, 8, 0, 12, "ridge_y", 6.0, 0.8]], says=look, storeys=2)
            return [q[2] - 10 for t, n in faces(m, "glass") if n[1] < -0.9 for q in t]

        self.assertTrue(heads([[0.5, "small", {"sill": 0.5}]]))
        self.assertFalse(heads([[0.5, "small", {"sill": 3.0}]]))
        self.assertFalse(heads([[0.15, "sash", {"sill": 0.3, "h": 1.1}]]))


class Timbers(unittest.TestCase):
    def test_only_the_named_sides_have_them(self):
        def beams(**more):
            look = {"timbers": {"from": 2, "color": "#4a372b", **more}}
            m = built([[0, 8, 0, 12, "ridge_y", 6.0, 0.8]], says=look, storeys=2)
            return {tuple(round(c) for c in n[:2]) for _, n in faces(m, "wood")}

        self.assertEqual(len(beams()), 4)
        self.assertEqual(len(beams(sides=["front"])), 1)


class CarriedDormer(unittest.TestCase):
    def test_a_dormer_ends_with_the_roof_under_it(self):
        """A long dormer stops at the gable, and goes on where a second roof as high goes on."""
        other = [0, 8, 12, 20, "ridge_y", 6.0, 0.8]
        for parts, end in (([GABLE], 11.9), ([GABLE, other], 15.0)):
            row = dict(low=10.0, at=[0, 0], turn=[1, 0], parts=parts)
            h = houses.House(mesh.Mesh(), row, MATS, lambda x, y: 10.0, None)
            got = h.carried(h.parts[0], (0.5, 1.5, 5.0, 15.0), "w")
            self.assertAlmostEqual(got[3], end)
            self.assertEqual(got[:3], [0.5, 1.5, 5.0])


if __name__ == "__main__":
    unittest.main()
