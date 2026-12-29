"""Houses of the town kit (tools/town/houses.py): a roof's parts as walls, eaves and porches."""

import importlib
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
NAMES = ("facade", "mesh", "houses", "looks")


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
    k: (k, k, "#808080") for k in ("wall", "base", "roof", "glass", "frame", "floor", "chimney")
}
MATS |= {k: (k, f"{k}_x", "#808080") for k in ("trim", "door")}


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


class Houses(unittest.TestCase):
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
        self.assertAlmostEqual(area, 0.8 * half * half, places=2)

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
        looks, b = KIT["looks"], {"id": "s1_2", "parts": ["fit"], "low": 3}
        self.assertEqual(looks.shaped(b, None), b)
        got = looks.shaped(b, {"parts": ["known"], "bay": 2.5, "wall": ["brick", "#8a4b3c"]})
        self.assertEqual(got, {"id": "s1_2", "parts": ["known"], "low": 3, "bay": 2.5})

    def test_shutters_stand_on_both_sides_of_a_window(self):
        looks = KIT["looks"]
        known = {"shutters": "#eceae2"}
        mats = looks.home_mats({"id": "s1_2"}, known)
        self.assertNotIn(mats["shutter"], looks.guessed({"id": "s1_2"}, known))
        self.assertNotIn("shutter", looks.home_mats({"id": "s1_2"}, None))
        m = mesh.Mesh(160, "town", "T")
        house = houses.House(m, {"low": 0, "at": [0, 0], "turn": [1, 0], "parts": []}, mats, None)
        house.window(KIT["facade"].Wall(m, (0, 0), (4, 0), mats), 1.5, 2.5, 1, 2, 1)
        xs = [p[0] for key, (pos, _, _) in m.parts.items() if key[0] == mats["shutter"]
              for p in pos]  # fmt: skip
        self.assertEqual((sum(x < 1.5 for x in xs), sum(x > 2.5 for x in xs)),
                         (len(xs) // 2, len(xs) // 2))  # fmt: skip
        self.assertGreater(len(xs), 0)


if __name__ == "__main__":
    unittest.main()
