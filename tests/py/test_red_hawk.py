"""The Red Hawk: the bronze on its pad as eight photographs measure it. No Blender needed.

The facts come from blender/scripted/redhawk/measured.json (cameras solved with the pad's joints,
points seen in several photographs) and from the 2023 LiDAR, which the photographs did not use.
"""

import ast
import json
import re
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
SCRIPTED = ROOT / "blender" / "scripted"
sys.path.insert(0, str(SCRIPTED))
from redhawk import (  # noqa: E402
    coat,
    combed,
    hawk,
    head,
    mane,
    mesh,
    picture,
    plumage,
    rock,
    surface,
    thin,
)

MEASURED = json.loads((SCRIPTED / "redhawk/measured.json").read_text())
MARKS = {k: np.array(v[:3]) for k, v in MEASURED["landmarks"].items()}
AREA = json.loads((SCRIPTED / "redhawk/footprint.json").read_text())
PLAN = AREA["buildings"][0]
QUADS = json.loads((SCRIPTED / "quads/footprint.json").read_text())
BUDGET, HALVED = 45000, 12000  # triangles in all; the web export halves a bigger object
# the object on which each measured point lies, by a word in its name
WHERE = {
    **{word: "head" for word in ("beak", "cere", "eye", "mouth", "nostril")},
    **{"talon": "feet", "tail": "tail", "left": "wing_left", "right": "wing_right"},
}
# returns of the 2023 LiDAR on the statue: metres east, north and up from the middle of the pad
SCAN = """
1.165 -0.912 2.993, 0.833 -0.896 2.868, 0.492 -0.875 2.670, 1.165 -0.451 2.466, 0.824 -0.433 2.295
0.473 -0.418 2.185, 0.132 -0.399 2.033, -0.624 1.051 2.792, -0.679 0.609 2.713, -0.462 0.302 2.393
-0.398 0.628 2.292, -0.151 0.317 2.009, -0.371 -0.061 1.957, -0.536 -0.375 1.914
-0.191 -0.384 1.914, -0.578 -0.802 1.832, -0.045 -0.055 1.704, 0.291 -0.043 1.396
0.138 0.356 1.216, 0.473 0.353 1.128, 0.153 0.689 1.048, 0.796 0.356 0.939, 0.476 0.686 0.914
"""


def nearest(points, verts):
    """Distance of each point to the nearest of the vertices."""
    away = np.asarray(points, float)[:, None] - verts[None]
    return np.sqrt((away**2).sum(-1).min(axis=1))


def spread(verts, faces, n=8):
    """Points spread over the triangles."""
    i, j = np.meshgrid(np.arange(n + 1), np.arange(n + 1))
    share = np.stack([i, j, n - i - j], -1)[i + j <= n] / n
    return np.einsum("pk,fkx->fpx", share, verts[faces]).reshape(-1, 3)


def winding(points, verts, faces):
    """How often a closed mesh goes round each point: 1 inside, 0 outside."""
    out = np.zeros(len(points))
    for start in range(0, len(points), 200):
        a, b, c = verts[faces].transpose(1, 0, 2)[:, None] - points[start : start + 200, None]
        la, lb, lc = (np.linalg.norm(v, axis=-1) for v in (a, b, c))
        top = np.einsum("nfk,nfk->nf", a, np.cross(b, c))
        low = la * lb * lc + (a * b).sum(-1) * lc + (b * c).sum(-1) * la + (c * a).sum(-1) * lb
        out[start : start + 200] = np.arctan2(top, low).sum(axis=1) / (2 * np.pi)
    return out


def free(points, eye, verts, faces):
    """Which points nothing hides from an eye that looks at them."""
    a, b, c = verts[faces].transpose(1, 0, 2)
    ab, ac = b - a, c - a
    out = []
    for way in points - eye:
        p = np.cross(way, ac)
        turn = (ab * p).sum(axis=1)
        turn = np.where(abs(turn) < 1e-14, np.inf, turn)
        q = np.cross(eye - a, ab)
        u, v = ((eye - a) * p).sum(axis=1) / turn, (q @ way) / turn
        far = (ac * q).sum(axis=1) / turn * np.linalg.norm(way)
        hit = (u >= 0) & (v >= 0) & (u + v <= 1) & (far > 0.1)
        out.append(far[hit].min(initial=np.inf) > np.linalg.norm(way) - 0.004)
    return np.array(out)


def loose(faces, count):
    """The number of the connected part each vertex belongs to."""
    part = np.arange(count)
    while True:
        low = part[faces].min(axis=1)
        new = part.copy()
        for k in range(3):
            np.minimum.at(new, faces[:, k], low)
        new = new[new]
        if (new == part).all():
            return np.unique(part, return_inverse=True)[1]
        part = new


def flaws(faces):
    """Edges that do not lie between exactly two triangles, and triangles that lie there twice."""
    ends = np.sort(faces[:, [[0, 1], [1, 2], [2, 0]]].reshape(-1, 2), axis=1)
    count = np.unique(ends, axis=0, return_counts=True)[1]
    return (count != 2).sum() + len(faces) - len(np.unique(np.sort(faces, axis=1), axis=0))


class TestStatue(unittest.TestCase):
    """The sculpture as it leaves hawk.py, in the hawk's own frame."""

    @classmethod
    def setUpClass(cls):
        cls.statue = hawk.sculpt()
        cls.verts = {k: np.concatenate([p.verts for p in v]) for k, v in cls.statue.items()}
        cls.all = np.concatenate(list(cls.verts.values()))

    def pieces(self):
        for name, pieces in self.statue.items():
            for k, piece in enumerate(pieces):
                yield f"{name} {k}", piece

    def test_stands_as_high_as_measured(self):
        """Paving to the right wing's tip 3.60 m: the twelve feet its maker gives. The left wing
        ends 14 cm lower."""
        self.assertAlmostEqual(self.verts["wing_right"][:, 2].max(), 3.595, delta=0.02)
        self.assertAlmostEqual(self.verts["wing_left"][:, 2].max(), 3.456, delta=0.02)
        self.assertEqual(self.all[:, 2].max(), self.verts["wing_right"][:, 2].max())

    def test_wings_span_as_measured(self):
        """The ends of the longest feathers are 3.33 m apart; the vanes stand out a little more."""
        ends = np.concatenate([np.array(v)[:, 9:] for v in MEASURED["feathers"].values()])
        self.assertAlmostEqual(np.ptp(ends[:, 1]), 3.33, delta=0.01)
        self.assertAlmostEqual(np.ptp(self.all[:, 1]), 3.35, delta=0.04)

    def test_every_flight_feather_ends_where_the_photographs_have_it(self):
        for side, count in (("left", 26), ("right", 28)):
            ends = np.array(MEASURED["feathers"][side])[:, 9:]
            self.assertEqual(len(ends), count)
            self.assertLess(nearest(ends, self.verts[f"wing_{side}"]).max(), 0.01, side)

    def test_measured_points_lie_on_it(self):
        """Beak, eyes, mouth, claws, the tail's corners, the thumbs' feathers and the wings' tips
        are where the photographs have them."""
        for mark, at in MARKS.items():
            name = next(v for k, v in WHERE.items() if k in mark)
            error = max(0.025, 2 * MEASURED["landmarks"][mark][3])
            self.assertLess(nearest([at], self.verts[name])[0], error, mark)

    def test_agrees_with_the_scan(self):
        """The LiDAR hit the statue 23 times above its rock; it was not used to build it. Its
        heights are good to 5 cm, its places to 30 cm."""
        turn = np.radians(PLAN["angle"])
        c, s = np.cos(turn), np.sin(turn)
        scan = np.array([[float(v) for v in p.split()] for p in re.split(r"[,\n]", SCAN.strip())])
        self.assertEqual(len(scan), 23)
        local = np.stack([scan[:, 0] * c + scan[:, 1] * s, scan[:, 1] * c - scan[:, 0] * s], 1)
        away = nearest(np.c_[local, scan[:, 2]], self.all)
        self.assertLess(away.max(), 0.16)
        self.assertLess(np.median(away), 0.03)

    def test_right_foot_is_lifted_and_the_left_one_stands(self):
        feet = self.verts["feet"]
        left, right = (
            nearest(feet, np.array([v for k, v in MARKS.items() if side in k and "talon" in k]))
            for side in ("left", "right")
        )
        self.assertGreater(feet[right < 0.05][:, 2].min(), 0.70)
        self.assertLess(feet[left < 0.05][:, 2].min(), 0.53)
        heap = self.statue["rock"][0]
        tips = [v for k, v in MARKS.items() if k.startswith("left_") and k.endswith("tip")]
        away = nearest(tips, spread(heap.verts, heap.faces))
        self.assertLess(away.max(), 0.015, "a claw of the standing foot hangs in the air")

    def test_head_is_bowed_and_looks_straight_ahead(self):
        """The beak points down, in front of the breast, in the middle between the eyes."""
        golden = [p for p in self.statue["head"] if isinstance(p.kind, str) and p.kind == "gold"]
        beak = np.concatenate([p.verts for p in golden])
        self.assertAlmostEqual(beak[:, 2].min(), 1.367, delta=0.01)
        self.assertGreater(beak[:, 0].max(), self.verts["body"][:, 0].max())
        eyes = (MARKS["eye_left"] + MARKS["eye_right"]) / 2
        self.assertAlmostEqual((beak[:, 1].min() + beak[:, 1].max()) / 2, eyes[1], delta=0.01)

    def test_eyes_look_out_from_under_the_brow(self):
        """Two photographs show an eye each: the ring round its pupil lies free under the brow."""
        verts, faces = mesh.gather((p.verts, p.faces) for p in self.statue["head"])
        turn = 2 * np.pi * np.arange(24) / 24
        for side, way, camera in (
            ("right", -1, (2.09, -1.10, 1.59)),
            ("left", 1, (5.7, 2.2, 1.23)),
        ):
            out = np.array(head.LOOK) * [1, way, 1]
            flat = np.cross((0, 0, 1), out)
            ring = np.cos(turn)[:, None] * flat + np.sin(turn)[:, None] * np.cross(out, flat)
            ring = head.sided([head.EYE], way) + 0.0145 * ring + 0.009 * out
            seen = free(ring, np.array(camera), verts, faces)
            self.assertGreater(seen.mean(), 0.7, side)

    def test_big_locks_lie_where_the_photographs_show_them(self):
        """The crown's lobes, the curls over the nape and those behind the cheeks, traced in one
        photograph from either side: each runs along its line, and only its tip rises from it."""
        skin = np.concatenate([spread(p.verts, p.faces, 4) for p in self.statue["head"][:3]])
        for side, count in (("left", 19), ("right", 31)):
            self.assertEqual(len(MEASURED["locks"][side]), count)
            for k, (_, lift, *line) in enumerate(MEASURED["locks"][side]):
                away = nearest(np.reshape(line, (-1, 3)), skin)
                self.assertLess(away.max(), lift + 0.004, f"{side} {k}")

    def test_mane_is_one_relief_of_waving_locks(self):
        """The combed skin stands up in locks and lies calmer on the forehead than on the neck; the
        picture on it shows the same locks."""
        n, f = mane.number(), np.linspace(0.05, 0.9, 60)
        rows = combed.heights(np.arange(n)[:, None], f[None])
        self.assertGreater(np.ptp(rows), 0.5)
        np.testing.assert_allclose(combed.heights([0.0], [0.5]), combed.heights([n], [0.5]))
        tone = combed.locks().mean(axis=2)
        steps = [np.abs(np.diff(tone, axis=a)).mean() for a in (0, 1)]
        self.assertGreater(steps[1], 2 * steps[0], "the strokes run along the comb")
        calm = np.interp([1.0, 0.6], *mane.CALM)
        self.assertLess(calm[0], 0.5 * calm[1])

    def test_scales_are_as_broad_as_in_the_photograph(self):
        """From the right they measure 5.5 cm across on the shoulder and 4.5 cm on the belly."""
        shape = self.statue["body"][1]
        count = len(plumage.SCALE[0])
        each = shape.verts.reshape(-1, count, 3)
        b = plumage.SCALE[0][:, 1]
        wide = np.linalg.norm(each[:, b.argmax()] - each[:, b.argmin()], axis=1)
        far = coat.away(*each.mean(axis=1).T)
        self.assertAlmostEqual(np.median(wide[far < 0.45]), 0.066, delta=0.006)  # a sixth hidden
        self.assertAlmostEqual(np.median(wide[far > 0.80]), 0.055, delta=0.006)

    def test_surfaces_are_closed_and_face_outward(self):
        for name, piece in self.pieces():
            self.assertEqual(surface.open_edges(piece.faces), 0, name)
            self.assertEqual(flaws(piece.faces), 0, name)
            self.assertGreater(surface.volume(piece.verts, piece.faces), 0, name)

    def test_nothing_floats(self):
        """Every feather, claw and sliver begins inside a solid part, or inside one that does."""
        solid = [p for _, p in self.pieces() if p.core]
        carried = [p for _, p in self.pieces() if not p.core]
        for name, piece in self.pieces():
            if piece.core:
                continue
            part = loose(piece.faces, len(piece.verts))
            left = np.unique(part)
            for other in (o for o in solid + carried if o is not piece):
                near = (piece.verts > other.verts.min(axis=0)).all(axis=1)
                near &= (piece.verts < other.verts.max(axis=0)).all(axis=1)
                ask = near & np.isin(part, left)
                held = winding(piece.verts[ask], other.verts, other.faces) > 0.5
                left = np.setdiff1d(left, part[ask][held])
                if not len(left):
                    break
            self.assertEqual(len(left), 0, f"{len(left)} parts of {name} float")

    def test_block_is_as_wide_and_high_as_measured(self):
        block = self.verts["block"]
        middle = (block.min(axis=0) + block.max(axis=0)) / 2
        self.assertLess(np.hypot(*(middle[:2] - rock.MIDDLE)), 0.02)
        self.assertAlmostEqual(block[:, 2].max(), 0.344, delta=0.005)
        top = block[block[:, 2] > 0.34]
        self.assertAlmostEqual(np.ptp(top[:, 0]) / 2, 0.693, delta=0.015)
        self.assertAlmostEqual(np.ptp(block[:, 1]) / 2, 0.72, delta=0.03)
        heap = self.verts["rock"]
        self.assertLess(np.hypot(*(heap[:, :2] - middle[:2]).T).max(), 0.65)
        self.assertAlmostEqual(heap[:, 2].max(), 0.60, delta=0.02)

    def test_nothing_is_under_the_ground(self):
        self.assertGreaterEqual(self.all[:, 2].min(), 0)

    def test_keeps_the_budget(self):
        count = {k: sum(len(p.faces) for p in v) for k, v in self.statue.items()}
        self.assertLessEqual(sum(count.values()), BUDGET, count)
        self.assertLess(max(count.values()), HALVED, count)

    def test_is_the_same_every_time(self):
        """All but the rock again, and the rock twice on a coarser grid, which is much faster."""
        pairs = [(make(), self.statue[k]) for k, make in hawk.PARTS.items() if k != "rock"]
        for one, other in pairs:
            for a, b in zip(one, other, strict=True):
                np.testing.assert_array_equal(a.verts, b.verts)
                np.testing.assert_array_equal(a.faces, b.faces)
        one, other = (rock.rock(step=0.05, count=500) for _ in range(2))
        for a, b in zip(one, other, strict=True):
            for u, v in zip(a, b, strict=True):
                np.testing.assert_array_equal(u, v)

    def test_normals_point_outward(self):
        for name, piece in self.pieces():
            normals = hawk.normals(piece)
            self.assertEqual(normals.shape, (len(piece.faces), 3, 3), name)
            np.testing.assert_allclose(np.linalg.norm(normals, axis=2), 1, atol=1e-6)
            a, b, c = piece.verts[piece.faces].transpose(1, 0, 2)
            flat = np.cross(b - a, c - a)
            seen = np.linalg.norm(flat, axis=1) > 1e-9
            self.assertGreater(np.einsum("ijk,ik->ij", normals, flat)[seen].min(), 0, name)

    def test_every_corner_has_its_place_in_one_cell_of_the_feathers_sheet(self):
        """Else a feather would show a piece of its neighbour in the sheet."""
        low, high = [], []
        for left, foot, wide, tall, count, *_ in picture.CELLS.values():
            for k in range(count):
                low.append((left + k * wide, foot))
                high.append((left + (k + 1) * wide, foot + tall))
        low, high = np.array(low), np.array(high)
        self.assertLessEqual(high.max(), picture.SIZE)
        for name, piece in self.pieces():
            kind = np.broadcast_to(piece.kind, len(piece.faces))
            drawn = np.isin(kind, ("plume", "locks", "gold", "rock", "cleft", "split"))
            self.assertTrue(piece.spot is not None or not drawn.any(), name)
            at = (
                piece.spot[np.isin(kind, ("plume", "gold"))] if drawn.any() else np.zeros((0, 3, 2))
            )
            at = at[:, :, None] * picture.SIZE  # triangle, corner, cell, xy
            inside = ((at > low + 1) & (at < high - 1)).all(axis=(1, 3))
            self.assertTrue(inside.any(axis=1).all(), name)

    def test_every_material_is_known(self):
        looks = (SCRIPTED / "redhawk/model.py").read_text()
        for name, piece in self.pieces():
            for kind in np.unique(piece.kind):
                self.assertIn(f'"{kind}": (', looks, name)


class TestPictures(unittest.TestCase):
    """What is drawn on the bronze and on the granite."""

    DRAWN = (picture.feathers, combed.locks, picture.rock, picture.clefts, picture.split)

    def test_are_small_and_the_same_every_time(self):
        for draw in self.DRAWN:
            one = draw()
            self.assertLessEqual(one[..., 0].size, 512 * 512)
            self.assertGreaterEqual(one.min(), 0)
            self.assertLess(one.max(), 0.7)
            np.testing.assert_array_equal(one, draw.__wrapped__())

    def test_show_a_dark_bronze_on_a_grey_block(self):
        """Dark, warm and dull on the whole, the beak's gold much lighter, the granite neutral."""
        sheet, u = picture.feathers(), picture.CELLS
        dark = np.concatenate(
            [sheet[y : y + h, x : x + w * n].reshape(-1, 3) for x, y, w, h, n, *_ in u.values()][:3]
        ).mean(axis=0)
        np.testing.assert_allclose(dark, picture.BRONZE, rtol=0.25)
        x, y, w, h, *_ = u["horn"]
        gold = sheet[y : y + h, x : x + w].mean(axis=(0, 1))
        self.assertGreater(gold.mean(), 1.5 * dark.mean())
        self.assertGreater(gold[0] / gold[2], 1.6 * dark[0] / dark[2])
        self.assertLess(picture.rock().mean(), 0.10)
        grey = picture.split().mean(axis=(0, 1))
        self.assertLess(np.ptp(grey) / grey.mean(), 0.15)

    def test_repeat_without_a_seam(self):
        """The rock's grain in both ways, the block's side round it, the mane round the head."""
        for draw, axes in ((picture.rock, (0, 1)), (picture.split, (1,)), (combed.locks, (1,))):
            for axis in axes:
                step = np.abs(np.roll(draw(), -1, axis) - draw()).mean(axis=(1 - axis, 2))
                self.assertLess(step[-1], 2 * step.mean(), draw.__name__)

    def test_the_web_export_lets_them_through(self):
        rules = {}
        for node in ast.parse((ROOT / "tools/web-export/export_web.py").read_text()).body:
            name = getattr(node.targets[0], "id", "") if isinstance(node, ast.Assign) else ""
            if name in ("ALLOW", "DENY"):
                rules[name] = re.compile(ast.literal_eval(node.value.args[0]), re.I)
        name = re.search(r'f"(authored_red_hawk_.*?)"', (SCRIPTED / "redhawk/model.py").read_text())
        for draw in self.DRAWN:
            path = "//" + name[1].replace("{drawn.__name__}", draw.__name__)
            self.assertRegex(path, rules["ALLOW"])
            self.assertNotRegex(path, rules["DENY"])


class TestSkin(unittest.TestCase):
    """The meshing of the body, the head and the rock."""

    @staticmethod
    def pair(x, y, z):
        """Two balls that touch in one point."""
        return np.minimum(
            np.sqrt((x - 0.1) ** 2 + (y - 0.1) ** 2 + z**2) - 0.1414,
            np.sqrt((x + 0.1) ** 2 + (y + 0.1) ** 2 + z**2) - 0.1414,
        )

    def test_is_closed_where_two_shapes_touch(self):
        for step in (0.05, 0.04, 0.03):
            verts, faces = mesh.skin(self.pair, mesh.grid([-0.3] * 3, [0.3] * 3, step))
            self.assertEqual(flaws(faces), 0)
            full = 2 * 4 / 3 * np.pi * 0.1414**3
            self.assertAlmostEqual(surface.volume(verts, faces) / full, 1, delta=0.08)

    def test_thinned_keeps_the_shape(self):
        """A box keeps its corners with a few triangles, a ball its size."""

        def box(x, y, z):
            return np.maximum(np.maximum(abs(x) - 0.2, abs(y) - 0.15), abs(z) - 0.1)

        lines = mesh.grid([-0.3] * 3, [0.3] * 3, 0.04)
        verts, faces = mesh.skin(box, lines)
        verts, faces = thin.thinned(mesh.crisp(box, verts, 0.016), faces, 40)
        self.assertLessEqual(len(faces), 40)
        self.assertEqual(flaws(faces), 0)
        np.testing.assert_allclose(abs(verts).max(axis=0), [0.2, 0.15, 0.1], atol=0.002)
        self.assertAlmostEqual(surface.volume(verts, faces), 0.4 * 0.3 * 0.2, delta=0.001)
        verts, faces = thin.thinned(*mesh.skin(self.pair, lines), 300)
        self.assertEqual(flaws(faces), 0)
        self.assertAlmostEqual(np.ptp(verts[:, 2]), 0.283, delta=0.01)


class TestPlan(unittest.TestCase):
    """Where the statue stands, and that it stands there once."""

    def test_place_and_heading(self):
        self.assertEqual(PLAN["style"], "red_hawk_statue")
        self.assertEqual(PLAN["at"], [-186.1, -112.2, 129.21])
        self.assertEqual(PLAN["angle"], 223)
        self.assertIn('"red_hawk_statue": ', (SCRIPTED / "building.py").read_text())
        self.assertLessEqual(set(PLAN["inferred"]), set(hawk.PARTS))

    def test_stands_on_the_pad_that_the_quads_lay(self):
        """The pad rises a little to the north-east, and the statue stands square to it."""
        plan = json.loads((SCRIPTED / "quads/cole_west.json").read_text())
        x, y, z = (np.array(plan["fields"]["cw hawk pad"]) - PLAN["at"]).T
        east, north = PLAN["slope"]
        np.testing.assert_allclose(z, x * east + y * north, atol=0.01)

    def test_the_old_model_is_gone(self):
        self.assertFalse((SCRIPTED / "quads/adopt.json").exists())
        volumes = {v["name"]: v for v in QUADS["supersede"]["volumes"]}
        old = [
            "RedHawk_bronze_v4_ws39",
            "WS35_RedHawk_plinth_granite_PHOTO_JOE",
            "WS35_RedHawk_mulch_ring_PHOTO_JOE",
        ]
        for name in old:
            self.assertFalse(any(re.search(k, name) for k in volumes["old_core"]["keep"]), name)

    def test_the_quads_leave_the_new_one_standing(self):
        """The quads take core's furniture out of the other scripted tiles, but not the statue."""
        volumes = {v["name"]: v for v in QUADS["supersede"]["volumes"]}
        keep = volumes["old_core_scripted"]["keep"]
        for part in hawk.PARTS:
            self.assertTrue(any(re.search(k, f"SW_red_hawk_{part}") for k in keep), part)


if __name__ == "__main__":
    unittest.main()
