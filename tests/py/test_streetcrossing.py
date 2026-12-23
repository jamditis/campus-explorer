"""Street Crossing: the seven figures as the photographs of the work show them. No Blender needed.

The facts (heights, strides, who carries what on which side) were read off photographs of the
edition taken from ten camera positions, which were solved together with the figures' joints.
"""

import json
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "blender" / "scripted"))
import court_steps  # noqa: E402
from streetcrossing import figures, shapes, skin, surface  # noqa: E402

AREA = json.loads((ROOT / "blender/scripted/streetcrossing/footprint.json").read_text())
PLAN = AREA["buildings"][0]["figures"]
PLAZA = json.loads((ROOT / "blender/scripted/quads/cole_west.json").read_text())
TERRACE = court_steps.Field(PLAZA["fields"]["cw terrace"])
STEP = 0.018  # a coarse skin is enough for the facts
LEVELS = (-0.003, 0.003, 0.012)  # under the ground, on it, and as high as a sole may curve up
# pose: height; the foot in front; the distance between the toes in plan, all metres
FACTS = {
    "long_stride": (1.79, "left", 0.48),
    "shirt": (1.80, "left", 0.42),
    "coat": (1.65, "left", 0.42),
    "satchel": (1.66, "left", 0.31),
    "short_jacket": (1.64, "right", 0.31),
    "shoulder_bag": (1.66, "right", 0.32),
    "backpack": (1.83, "left", 0.39),
}
# pose: what it carries, and a point (right, ahead, up) inside it
CARRIED = {
    "coat": ("bag", (-0.12, 0.17, 0.80)),
    "satchel": ("handbag", (-0.08, 0.17, 0.95)),
    "shoulder_bag": ("bag", (0.17, 0.12, 0.82)),
    "backpack": ("backpack", (0.03, -0.30, 1.25)),
}
# pose, a part (None: the whole figure), points inside it and points beside it. These are lines
# inside the outline, which comparing outlines with the photographs cannot check: the light
# between the thighs, how high and how slanting the hems hang, how broad the pack is, the cloth
# pulled flat across the rear shin of the woman with the shoulder bag
INNER = [
    ("long_stride", None, [(-0.08, 0.02, 0.8), (0.08, 0.02, 0.8)], [(-0.005, 0.02, 0.8)]),
    ("shirt", "left leg", [(-0.14, 0.05, 0.14)], [(-0.14, 0.05, 0.105), (-0.1, 0.03, 0.09)]),
    ("shirt", "right leg", [(0.03, -0.1, 0.15)], [(0.06, -0.12, 0.105), (0.04, -0.2, 0.12)]),
    ("coat", "right leg", [(0.09, -0.09, 0.25)], [(0.09, -0.1, 0.15)]),
    ("coat", None, [(0.1, -0.045, 0.11)], [(0.13, -0.11, 0.14)]),
    (
        "satchel",
        "skirt",
        [(0.10, 0.06, 0.45), (0.13, -0.04, 0.46)],
        [(0.10, -0.15, 0.58), (-0.08, 0.02, 0.48)],
    ),
    (
        "short_jacket",
        "jacket",
        [(0.14, 0.08, 0.81), (0.14, 0.0, 0.87)],
        [(-0.14, 0.04, 0.86), (-0.06, -0.12, 0.91), (0.06, -0.16, 0.89)],
    ),
    ("short_jacket", "left leg", [(-0.045, -0.2, 0.13)], [(-0.045, -0.2, 0.07)]),
    (
        "shoulder_bag",
        "left leg",
        [(-0.083, -0.061, 0.2), (-0.14, -0.13, 0.12)],
        [(-0.15, -0.04, 0.2), (-0.145, -0.05, 0.25), (-0.15, -0.09, 0.075)],
    ),
    # the front trouser leg ends in a tongue over the ankle, ridden up before and behind it
    (
        "backpack",
        None,
        [(-0.158, 0.012, 0.11)],
        [(-0.16, 0.055, 0.105), (-0.155, -0.045, 0.13), (-0.165, 0.012, 0.075)],
    ),
    (
        "backpack",
        "backpack",
        [(-0.03, -0.28, 1.25), (0.18, -0.28, 1.25)],
        [(-0.08, -0.28, 1.25), (0.25, -0.28, 1.25)],
    ),
]
# pose: the shoe behind, and how far its heel is off the ground, metres
LIFTED = {
    "shirt": ("right", 0.02),
    "satchel": ("right", 0.02),
    "short_jacket": ("left", 0.01),
    "coat": ("right", 0.005),
}


def named(parts, name):
    return next(p for p in parts if p["name"] == name)


def inside(parts, point):
    return figures.field(parts, *(np.array([v]) for v in point))[0] < 0


def placed(figure, verts):
    """Vertices of a figure where the plan puts it."""
    c, s = np.cos(np.radians(figure["angle"])), np.sin(np.radians(figure["angle"]))
    x, y, z = (verts * figure["height"] / verts[:, 2].max()).T
    at = figure["at"]
    return np.stack([at[0] + x * c - y * s, at[1] + x * s + y * c, at[2] + z], 1)


class TestShapes(unittest.TestCase):
    """The clay: distances, joins and the mesh made from them."""

    def test_a_ball_comes_out_round_and_closed(self):
        ball = [{"name": "ball", "ball": [0.1, 0.2, 0.3, 0.1, 0.1, 0.1]}]
        verts, quads = figures.mesh(ball, 0.01)
        far = np.linalg.norm(verts - [0.1, 0.2, 0.3], axis=1)
        self.assertLess(np.abs(far - 0.1).max(), 0.002)
        self.assertEqual(surface.open_edges(quads), 0)
        self.assertAlmostEqual(surface.volume(verts, quads), 4 / 3 * np.pi * 0.001, delta=1e-4)
        faces = np.concatenate([quads[:, [0, 1, 2]], quads[:, [0, 2, 3]]])
        out = skin.normals(ball, verts, faces)
        self.assertGreater(np.einsum("ij,ij->i", out, verts - [0.1, 0.2, 0.3]).min(), 0.09)

    def test_a_missing_face_is_noticed(self):
        _, quads = figures.mesh([{"name": "ball", "ball": [0, 0, 0, 0.1, 0.1, 0.1]}], 0.02)
        self.assertGreater(surface.open_edges(quads[1:]), 0)

    def test_edges_turn_along_a_fold(self):
        """The fold runs across the diagonals of the quads; turned ones shade closer to it."""
        fold = {"name": "fold", "fold": [[-0.1, 0.06, 0.05], [0.1, -0.06, 0.05]]}
        slab = {"name": "slab", "box": [0, 0, 0, 0.15, 0.1, 0.05], "soft": 0.02}
        parts = [slab, {**fold, "by": 0.012, "wide": 0.03}]
        verts, quads = figures.mesh(parts, 0.02)
        faces = np.concatenate([quads[:, [0, 1, 2]], quads[:, [0, 2, 3]]])

        def error(faces, normals):
            middle, shown = verts[faces].mean(axis=1), normals[faces].mean(axis=1)
            _, true = skin.read(parts, middle, 0.004)
            shown /= np.linalg.norm(shown, axis=1)[:, None]
            return np.arccos(np.clip((shown * true).sum(axis=1), -1, 1)).mean()

        before = error(faces, skin.normals(parts, verts, faces))
        turned, normals = skin.shaded(parts, verts, faces)
        self.assertEqual(turned.shape, faces.shape)
        self.assertEqual(surface.open_edges(turned), 0)
        self.assertLess(error(turned, normals), 0.8 * before)

    def test_flaps_go_and_leave_no_hole(self):
        """Thinning can leave two triangles back to back on the same corners."""
        verts, quads = figures.mesh([{"name": "ball", "ball": [0, 0, 0, 0.1, 0.1, 0.1]}], 0.02)
        faces = np.concatenate([quads[:, [0, 1, 2]], quads[:, [0, 2, 3]]])
        a, b, tip = *faces[0, :2], len(verts)
        more = np.vstack([verts, [0, 0, 1]]), np.vstack([[[a, b, tip], [b, a, tip]], faces])
        out = skin.without_flaps(*more)
        self.assertEqual((len(out[0]), len(out[1])), (len(verts), len(faces)))
        self.assertEqual(surface.open_edges(out[1]), 0)

    def test_a_curve_keeps_to_its_rows(self):
        q = np.linspace(-1, 4, 101)
        (v,) = shapes.curve([0, 1, 2, 3], [[1.0], [0.2], [0.2], [0.9]], q)
        self.assertGreaterEqual(v.min(), 0.2 - 1e-9)
        self.assertLessEqual(v.max(), 1.0 + 1e-9)
        for at, value in ((-1, 1.0), (1, 0.2), (2, 0.2), (4, 0.9)):
            self.assertAlmostEqual(v[np.argmin(np.abs(q - at))], value, places=6)

    def test_a_soft_join_adds_and_a_cut_takes(self):
        self.assertLess(shapes.join(np.array(0.01), np.array(0.01), 0.04), 0.01)
        self.assertAlmostEqual(float(shapes.join(np.array(0.01), np.array(0.2), 0.04)), 0.01)
        self.assertGreater(shapes.both(np.array(-0.01), np.array(-0.01), 0.04), -0.01)

    def test_a_fold_thins_out_at_its_open_ends(self):
        across = np.linspace(-0.03, 0.03, 61)
        line = {"fold": [[0, 0, 0], [0, 0, 0.1], [0, 0, 0.2]], "by": 0.01, "wide": 0.02}
        ring = [[0.05, 0, 0], [0, 0.05, 0], [-0.05, 0, 0], [0, -0.05, 0], [0.05, 0, 0]]

        def high(part, x, y, z):
            points = np.broadcast_arrays(np.asarray(x, float), float(y), float(z))
            return figures.bump(part, *points)

        middle, end = high(line, across, 0, 0.1), high(line, across, 0, 0.005)
        self.assertAlmostEqual(middle.max(), 0.01, places=5)
        self.assertLess(end.max(), 0.3 * middle.max())
        self.assertLess((end > 1e-5).sum(), (middle > 1e-5).sum())
        start = high({**line, "fold": ring}, [0.05], 0, 0)
        self.assertAlmostEqual(start.max(), 0.01, places=5)

    def test_the_edge_of_a_layer_of_cloth(self):
        """It sinks away over the cloth and drops at once beside it. With `fade` it runs out at
        both ends instead of stopping short like a cut."""
        line = {"fold": [[0, 0, 0], [0, 0, 0.1], [0, 0, 0.2]], "by": 0.01, "wide": 0.04}
        edge = {**line, "side": [1, 0, 0]}

        def high(part, x, z):
            return figures.bump(part, *(np.array([float(v)]) for v in (x, 0, z)))[0]

        for part in (edge, {**edge, "fade": 0.05}):
            self.assertAlmostEqual(high(part, 0, 0.1), 0.01, places=5)
            self.assertGreater(high(part, 0.015, 0.1), 0.004)
            self.assertAlmostEqual(high(part, -0.0101, 0.1), 0, places=5)
        for end in (0.002, 0.198):
            self.assertGreater(high(edge, 0, end), 0.009)
            self.assertLess(high({**edge, "fade": 0.05}, 0, end), 0.0001)

    def test_a_limb_grows_without_rings(self):
        """A calf thickens evenly: no ring where one short piece of the limb meets the next."""
        z, across = np.meshgrid(np.linspace(0.05, 0.15, 101), np.linspace(0.03, 0.06, 301))
        limb = [[0, 0, a, 0.03 + 0.15 * a] for a in np.linspace(0, 0.2, 5)]
        away = shapes.tube(across, 0 * z, z, limb)
        radius = [np.interp(0, away[:, i], across[:, i]) for i in range(z.shape[1])]
        grows = np.diff(radius)
        self.assertLess(grows.max(), 1.2 * grows.min())

    def test_a_wide_seam_leaves_no_step(self):
        """A part reaches as far as its soft seam, however near the surface is read."""
        parts = [
            {"name": "trunk", "tube": [[0, 0, 0, 0.1], [0, 0, 0.4, 0.1]]},
            {"name": "limb", "tube": [[0.02, 0, 0.42, 0.1], [0.05, 0, 0.6, 0.1]], "join": 0.08},
        ]
        z = np.linspace(0.05, 0.4, 351)
        read = [figures.field(parts, 0 * z + 0.1, 0 * z, z, margin) for margin in (0.01, 0.5)]
        self.assertLess(np.abs(read[0] - read[1]).max(), 1e-9)


class TestFigures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parts = {f["pose"]: figures.load(f["pose"])["parts"] for f in PLAN}
        cls.full = {
            pose: surface.nets(*figures.solid(parts, STEP)) for pose, parts in cls.parts.items()
        }
        cls.mesh = {pose: surface.largest(*full) for pose, full in cls.full.items()}

    def test_seven_people(self):
        self.assertEqual(sorted(f["pose"] for f in PLAN), sorted(FACTS))
        files = {p.stem for p in figures.HERE.glob("*.json")} - {"common"}
        self.assertEqual(files, set(FACTS))

    def test_each_is_one_closed_surface(self):
        for pose, (verts, quads) in self.mesh.items():
            with self.subTest(pose):
                self.assertEqual(surface.open_edges(quads), 0)
                self.assertGreater(surface.volume(verts, quads), 0.05)
                self.assertLess(surface.volume(verts, quads), 0.16)

    def test_nothing_hangs_loose(self):
        """Every bag, hand and shoe is joined to its figure: no piece is lost from the mesh."""
        for pose, (verts, _) in self.full.items():
            with self.subTest(pose):
                self.assertLess(len(verts) - len(self.mesh[pose][0]), 0.002 * len(verts))

    def test_heights(self):
        for figure in PLAN:
            pose = figure["pose"]
            with self.subTest(pose):
                self.assertAlmostEqual(figure["height"], FACTS[pose][0], delta=0.021)
                high = self.mesh[pose][0][:, 2].max()
                self.assertAlmostEqual(high, figure["height"], delta=0.02)
        tallest = max(PLAN, key=lambda f: f["height"])
        self.assertEqual((tallest["pose"], tallest["height"]), ("backpack", 1.83))

    def test_both_feet_stand_on_the_ground(self):
        x, y = (a.ravel() for a in np.meshgrid(*2 * [np.arange(-0.55, 0.56, 0.01)]))
        for pose, parts in self.parts.items():
            with self.subTest(pose):
                under, on, low = (figures.field(parts, x, y, 0 * x + z) < 0 for z in LEVELS)
                self.assertFalse(under.any())
                self.assertTrue(on.any())
                for shoe in ("left", "right"):
                    foot = self.foot(pose, shoe, np.stack([x, y, 0 * x], 1)[low])
                    self.assertGreater(len(foot), 12, shoe)
                    self.assertGreater(np.ptp(foot[:, :2], axis=0).max(), 0.05, shoe)

    def foot(self, pose, side, verts):
        """The vertices of one foot: those nearer to its shoe than to the other."""
        shoes = [p for p in self.parts[pose] if p.get("use") in figures.SHOES]
        self.assertEqual(len(shoes), 2)
        middle = []
        for p in shoes:
            a = np.radians(p.get("turn", 0))
            ahead = 0.0 if p["use"] == "raised shoe" else 0.14
            middle.append([p["at"][0] - ahead * np.sin(a), p["at"][1] + ahead * np.cos(a)])
        near = np.argmin([np.linalg.norm(verts[:, :2] - m, axis=1) for m in middle], axis=0)
        return verts[near == [p["name"].startswith(side) for p in shoes].index(True)]

    def toe(self, pose, side):
        verts = self.mesh[pose][0]
        foot = self.foot(pose, side, verts[verts[:, 2] < 0.05])
        shoe = next(
            p
            for p in self.parts[pose]
            if p["name"].startswith(side) and "sho" in p["name"] or p["name"] == side + " boot"
        )
        a = np.radians(shoe.get("turn", 0))
        return foot[np.argmax(foot[:, :2] @ [-np.sin(a), np.cos(a)]), :2]

    def test_steps(self):
        for pose, (_, front, stride) in FACTS.items():
            with self.subTest(pose):
                left, right = self.toe(pose, "left"), self.toe(pose, "right")
                self.assertEqual("left" if left[1] > right[1] else "right", front)
                self.assertAlmostEqual(np.linalg.norm(left - right), stride, delta=0.05)
                self.assertLess(left[0], right[0])

    def test_five_walk_with_the_rear_heel_up(self):
        """The long stride rolls off the toes and leaves the sole flat on the ground, with light
        between it and the heel; four others lift the heel of the whole shoe a little."""
        parts = self.parts["long_stride"]
        sole, light, heel = (
            figures.field(parts, 0 * z + 0.11, 0 * z - 0.29, z)
            for z in (np.array([0.01, 0.02]), np.linspace(0.04, 0.08, 9), np.array([0.12, 0.15]))
        )
        self.assertLess(sole.max(), 0)
        self.assertGreater(light.min(), 0)
        self.assertLess(heel.max(), 0)
        for pose, (side, high) in LIFTED.items():
            with self.subTest(pose):
                self.assertGreater(self.heel(pose, side), high)
                self.assertLess(self.heel(pose, side), 0.06)
        for pose in ("shoulder_bag", "backpack"):
            with self.subTest(pose):
                rear = "left" if FACTS[pose][1] == "right" else "right"
                self.assertLess(self.heel(pose, rear), 0.005)

    def heel(self, pose, side):
        """How high the lowest point of the last 4 cm of a shoe is."""
        verts = self.mesh[pose][0]
        foot = self.foot(pose, side, verts[verts[:, 2] < 0.2])
        shoes = (p for p in self.parts[pose] if p.get("use") in figures.SHOES)
        a = np.radians(next(p for p in shoes if p["name"].startswith(side)).get("turn", 0))
        along = foot[:, :2] @ [-np.sin(a), np.cos(a)]
        return foot[along < along.min() + 0.04][:, 2].min()

    def test_what_they_carry(self):
        for pose, (name, point) in CARRIED.items():
            with self.subTest(pose):
                load = named(self.parts[pose], name)
                self.assertTrue(inside([load], point))
                self.assertTrue(inside(self.parts[pose], point))
        for pose in set(FACTS) - set(CARRIED):
            for part in self.parts[pose]:
                self.assertNotIn("bag", part["name"].split(), pose)

    def test_lines_inside_the_outline(self):
        for pose, name, there, free in INNER:
            parts = [named(self.parts[pose], name)] if name else self.parts[pose]
            for points, expected in ((there, True), (free, False)):
                for point in points:
                    with self.subTest(pose=pose, point=point):
                        self.assertEqual(bool(inside(parts, point)), expected)

    def test_hands(self):
        """Hands in pockets have no hand of their own; everybody else shows two."""
        for pose, parts in self.parts.items():
            with self.subTest(pose):
                shown = [p["name"] for p in parts if p["name"].endswith(" hand")]
                pockets = pose in ("short_jacket", "backpack")
                self.assertEqual(len(shown), 0 if pockets else 2)

    def test_the_strap_lies_on_the_blouse(self):
        """The strap of the shoulder bag goes up the front and over the right shoulder on the
        cloth: it never stands off as a ring of its own."""
        parts = self.parts["shoulder_bag"]
        body = [p for p in parts if not p["name"].startswith("strap")]
        front, over = (
            np.array(named(parts, name)["tube"])[:, :3].T
            for name in ("strap", "strap over the shoulder")
        )
        for line in (front, over):
            self.assertLess(figures.field(body, *line).max(), 0.012)
        self.assertTrue((front[0] > 0.08).all())
        self.assertLess(front[2].min(), 0.95)
        self.assertGreater(over[2].max(), 1.38)

    def test_stoop_and_bowed_head(self):
        """The man in the shirt carries his head well ahead of his hips; the woman in the short
        jacket looks down."""
        head = {pose: named(parts, "head") for pose, parts in self.parts.items()}
        verts = self.mesh["shirt"][0]
        hips = verts[(verts[:, 2] > 0.88) & (verts[:, 2] < 0.94) & (np.abs(verts[:, 0]) < 0.25)]
        self.assertGreater(head["shirt"]["at"][1] - np.median(hips[:, 1]), 0.12)
        self.assertLess(head["short_jacket"]["tilt"], -5)
        self.assertLess(head["short_jacket"]["tilt"], head["coat"]["tilt"])

    def test_nobody_touches_anybody(self):
        """At least a hand's breadth and a half between any two: only what is that near the box
        round the other one can be closer."""
        clouds = [placed(f, self.mesh[f["pose"]][0]) for f in PLAN]

        def beside(cloud, other, gap):
            inside = (cloud > other.min(axis=0) - gap) & (cloud < other.max(axis=0) + gap)
            return cloud[inside.all(axis=1)]

        for i, a in enumerate(clouds):
            for j, b in enumerate(clouds[:i]):
                near, other = beside(a, b, 0.25), beside(b, a, 0.25)
                if len(near) and len(other):
                    way = [np.linalg.norm(other - p, axis=1).min() for p in near]
                    self.assertGreater(min(way), 0.25, (PLAN[i]["pose"], PLAN[j]["pose"]))

    def test_everybody_stands_on_the_terrace(self):
        """The soles are at the height of the paving under them: nobody floats or is sunk in."""
        for figure in PLAN:
            x, y, z = figure["at"]
            with self.subTest(figure["pose"]):
                self.assertLess(z, TERRACE(x, y)[0])
                self.assertGreater(z, TERRACE(x, y)[0] - 0.01)

    def test_the_set_keeps_its_size(self):
        """The published size of the group: 72 x 192 x 144 inches."""
        cloud = np.concatenate([placed(f, self.mesh[f["pose"]][0]) for f in PLAN])
        turned = [
            np.ptp(cloud[:, :2] @ [np.cos(a), np.sin(a)]) for a in np.radians(np.arange(0, 180, 3))
        ]
        self.assertAlmostEqual(np.ptp(cloud[:, 2]), 1.83, delta=0.02)
        self.assertLess(max(turned), 5.6)
        self.assertGreater(max(turned), 4.6)

    def test_regions_follow_the_parts(self):
        """The triangles meant for a hand or a shoe go there, not to the trousers beside it."""
        order = [*skin.SHARE, "body"]
        for pose, parts in self.parts.items():
            verts = self.mesh[pose][0]
            place = skin.regions(parts, verts)
            for region, ending in (("hands", " hand"), ("feet", ("shoe", "boot"))):
                own = [p for p in parts if p["name"].endswith(ending)]
                there = verts[place == order.index(region)]
                with self.subTest(pose=pose, region=region):
                    self.assertEqual(len(there) > 0, len(own) > 0)
                    if own:
                        away = [figures.shape(p, *there.T, 0.05, 1.0) for p in own]
                        self.assertLess(np.min(away, axis=0).max(), 0.015)

    def test_ears_are_a_region_of_their_own(self):
        """Both ears of the figures whose hair leaves them free, and nothing on the others."""
        ears = list(skin.SHARE).index("ears")
        for pose, parts in self.parts.items():
            head = next(p for p in parts if p["name"] == "head")
            free = any(p["name"] == "ears" for p in head["more"])
            verts = self.mesh[pose][0]
            there = verts[skin.regions(parts, verts) == ears]
            with self.subTest(pose):
                self.assertEqual(len(there) > 0, free)
                if free:
                    side = figures.shapes.local(*there.T, head["at"], figures.frame_of(head))[0]
                    self.assertGreater(side.max(), 0.06)
                    self.assertLess(side.min(), -0.06)

    def test_the_last_digit_decides_nothing(self):
        """Sums can end in another last digit from one run to the next. A surface that jumps at a
        nudge that small would come out different in every build."""
        for pose, parts in self.parts.items():
            verts = self.mesh[pose][0]
            nudge = np.random.default_rng(1).uniform(-1e-15, 1e-15, verts.shape)
            read = [figures.field(parts, *points.T) for points in (verts, verts + nudge)]
            with self.subTest(pose):
                self.assertLess(np.abs(read[0] - read[1]).max(), 1e-9)

    def test_same_result_every_time(self):
        again = figures.mesh(self.parts["coat"], STEP)
        self.assertTrue((again[0] == self.mesh["coat"][0]).all())
        self.assertTrue((again[1] == self.mesh["coat"][1]).all())

    def test_triangle_budget(self):
        self.assertLessEqual(skin.TRIANGLES, 6000)
        self.assertLessEqual(skin.TRIANGLES * len(PLAN), 40000)

    def test_the_plans_hold_no_slips(self):
        """Rows of a garment rise, and no limb or fold has the same point twice in a row: either
        slip leaves holes or nothing at all where the part should be."""

        def every(parts):
            for part in parts:
                yield part
                yield from every(part.get("group", []) + part.get("more", []))

        for figure in PLAN:
            for part in every(figures.load(figure["pose"])["parts"]):
                with self.subTest(pose=figure["pose"], part=part["name"]):
                    if "loft" in part:
                        self.assertGreater(np.diff([r[0] for r in part["loft"]]).min(), 0.001)
                    line = np.array(part.get("tube", part.get("fold", [[0], [1]])), float)[:, :3]
                    self.assertGreater(np.linalg.norm(np.diff(line, axis=0), axis=1).min(), 0.001)

    def test_every_line_shows(self):
        """A fold or crease beside the body, under its skin or covered by a later part does
        nothing, and nobody would notice: each must move the surface it is drawn on."""
        lists = [(pose, parts, parts) for pose, parts in self.parts.items()]
        lists += [(name, parts, parts) for name, parts in figures.common().items()]
        for pose, parts in self.parts.items():
            for part in parts:
                if "more" in part:
                    own = figures.parts_of(part)
                    lists.append((f"{pose}, {part['name']}", own, part["more"]))
        for name, parts, drawn in lists:
            folds = [p for p in drawn if "fold" in p]
            paths = [self.along(p["fold"]) for p in folds]
            now = figures.field(parts, *np.hstack([np.empty((3, 0)), *paths])).reshape(-1, 9)
            for part, path, here in zip(folds, paths, now, strict=True):
                bare = figures.field([p for p in parts if p is not part], *path)
                moved = np.abs(here - bare)
                moved[np.abs(bare) > max(0.6 * part["wide"], 0.012)] = 0
                with self.subTest(figure=name, line=part["name"], at=path[:, 0].tolist()):
                    self.assertGreater(np.sort(moved)[-3], abs(part["by"]) / 3)

    def along(self, line):
        """Nine points along a path."""
        at = np.linspace(0, len(line) - 1, 9)
        return np.stack([np.interp(at, np.arange(len(line)), v) for v in np.array(line, float).T])

    def test_files_stay_small(self):
        for path in figures.HERE.glob("*.json"):
            self.assertLess(path.stat().st_size, 40_000, path.name)


if __name__ == "__main__":
    unittest.main()
