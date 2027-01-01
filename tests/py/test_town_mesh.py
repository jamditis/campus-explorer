"""The faces, walls and usual looks of the town kit (tools/town): the parts that need no shapely."""

import importlib.util
import json
import math
import struct
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TOOL = ROOT / "tools" / "town"
sys.path.insert(0, str(TOOL))  # what the kit's modules import from one another


def load(name):
    """A module of the tool under its own name: blender/scripted has files with the same names."""
    spec = importlib.util.spec_from_file_location(f"town_{name}", TOOL / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


mesh, facade, looks = load("mesh"), load("facade"), load("looks")
MATS = {k: ("brick", f"wall_{k}", "#804030") for k in ("wall", "base", "trim", "sign", "frame")}
MATS["glass"] = ("glass", "window", "#223344")


def faces(m):
    """(material's name, three points) of every triangle."""
    for (mat, *_), (pos, _, idx) in m.parts.items():
        for i in range(0, len(idx), 3):
            yield mat[1], [pos[k] for k in idx[i : i + 3]]


def area(a, b, c):
    u, v = [b[i] - a[i] for i in range(3)], [c[i] - a[i] for i in range(3)]
    return math.hypot(u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2],
                      u[0] * v[1] - u[1] * v[0]) / 2  # fmt: skip


def head(path):
    """The description in a glTF binary."""
    raw = path.read_bytes()
    return json.loads(raw[20 : 20 + struct.unpack("<I", raw[12:16])[0]])


def written(m, path):
    mesh.write_glb(m, path)
    return head(path)


class Meshes(unittest.TestCase):
    def test_a_box_is_closed_and_faces_out(self):
        m = mesh.Mesh()
        m.box((5, 7), (0.6, 0.8), (3, 1), 2, 6, MATS["wall"], bottom=True)
        volume = sum(
            a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0])
            + a[2] * (b[0] * c[1] - b[1] * c[0])
            for _, (a, b, c) in faces(m)
        )  # fmt: skip
        self.assertAlmostEqual(volume / 6, 6 * 2 * 4, places=6)
        self.assertEqual(m.triangles(), 12)

    def test_the_file_has_y_up_one_wall_material_and_named_nodes(self):
        m = mesh.Mesh()
        m.poly([(0, 10, 3), (1, 10, 3), (1, 11, 3)], ("brick", "wall_a", "#ff0000"))
        m.poly([(2, 10, 3), (3, 10, 3), (3, 11, 3)], ("brick", "wall_b", "#00ff00"))
        m.named("CLOCK_x_hour", {"clock": {"hand": "hour"}})
        m.poly([(0, 0, 0), (1, 0, 0), (0, 0, 1)], ("", "ink", "#000000"))
        with tempfile.TemporaryDirectory() as d:
            mesh.write_glb(m, Path(d) / "x.glb", {"place": 1})
            doc = head(Path(d) / "x.glb")
        self.assertEqual([x["name"] for x in doc["materials"]].count("wall_brick"), 1)
        walls = next(n for n in doc["nodes"] if n["name"].startswith("TOWN_wall_brick"))
        at = doc["meshes"][walls["mesh"]]["primitives"][0]["attributes"]
        self.assertIn("COLOR_0", at)  # each wall keeps its own colour
        self.assertEqual(doc["accessors"][at["POSITION"]]["min"], [0, 3, -11])
        hand = next(n for n in doc["nodes"] if n["name"] == "CLOCK_x_hour")
        self.assertEqual(hand["extras"], {"clock": {"hand": "hour"}})
        self.assertEqual(doc["scenes"][0]["extras"], {"place": 1})

    def test_road_and_paint_are_one_material_in_the_tones_of_the_viewer(self):
        m = mesh.Mesh()
        for x, (_, colour) in enumerate(mesh.ROAD.items()):
            m.poly([(x, 0, 0), (x + 1, 0, 0), (x, 1, 0)], ("asphalt", "painted_street", colour))
        with tempfile.TemporaryDirectory() as d:
            doc = written(m, Path(d) / "x.glb")
        self.assertEqual([x["name"] for x in doc["materials"]], ["SW_asphalt_painted_town"])
        self.assertEqual(len(doc["nodes"]), 1)
        for name in ("road", "lot"):  # viewer/tone.js ASPHALT: drawn as they are
            r, g, b = mesh._hex(mesh.ROAD[name])
            self.assertTrue(0.108 < 0.2126 * r + 0.7152 * g + 0.0722 * b < 0.19, name)

    def test_what_was_inferred_says_so_in_its_name(self):
        m, tri = mesh.Mesh(), [(0, 0, 0), (1, 0, 0), (0, 1, 0)]
        m.poly(tri, MATS["wall"])
        with m.inferred():
            m.poly(tri, MATS["wall"])
        with m.inferred(lambda mat: mat[0] == "glass"):
            m.poly(tri, MATS["glass"])
            m.poly(tri, ("metal", "rail_steel", "#000000"))
        m.named("MOVE_known")
        m.poly(tri, MATS["wall"])
        with m.inferred():
            m.named("MOVE_guess")
            m.poly(tri, MATS["wall"])
        m.named(None)
        with tempfile.TemporaryDirectory() as d:
            names = sorted(n["name"] for n in written(m, Path(d) / "x.glb")["nodes"])
        self.assertEqual(names, ["MOVE_guess_UNVERIFIED", "MOVE_known",
                                 "TOWN_rail_steel_0_0", "TOWN_wall_brick_0_0",
                                 "TOWN_wall_brick_UNVERIFIED_0_0",
                                 "TOWN_window_UNVERIFIED_0_0"])  # fmt: skip

    def test_what_only_a_near_eye_sees_is_a_file_of_its_own(self):
        m, tri = mesh.Mesh(), [(0, 0, 0), (1, 0, 0), (0, 1, 0)]
        m.poly(tri, MATS["wall"])
        with m.inferred(), m.nearby():
            m.poly(tri, MATS["wall"])
        m.poly([(300, 0, 0), (301, 0, 0), (300, 1, 0)], MATS["wall"])
        self.assertEqual([m.square(0, 0, (0, 0), near=k).triangles() for k in (None, True, False)],
                         [2, 1, 1])  # fmt: skip
        self.assertEqual(m.square(1, 0, (0, 0), near=True).triangles(), 0)
        with tempfile.TemporaryDirectory() as d:
            out = written(m.square(0, 0, (0, 0), near=True), Path(d) / "x.glb")
        self.assertEqual([n["name"] for n in out["nodes"]], ["TOWN_wall_brick_near_UNVERIFIED_0_0"])

    def test_a_small_draw_goes_in_the_painted_stone_of_its_square(self):
        stone, wood = ("concrete", "trim_cccccc", "#cccccc"), ("wood", "trim_553311", "#553311")
        m = mesh.Mesh(160)
        m.box((20, 20), (1, 0), (15, 15), 0, 9, stone)
        m.box((20, 20), (1, 0), (0.5, 0.5), 2, 3, wood)  # small, and inside the stone's box
        m.box((20, 120), (1, 0), (15, 15), 0, 9, ("brick", "wall_803020", "#803020"))  # large
        with m.inferred():
            m.box((20, 20), (1, 0), (0.5, 0.5), 2, 3, wood)  # no guess is in the stone's draw
        before = m.triangles()
        self.assertEqual(mesh.gather(m), 1)
        self.assertEqual(m.triangles(), before)
        names = {(key[0][:2], key[4]) for key in m.parts}
        self.assertEqual(names, {(stone[:2], False), (("concrete", "trim_553311"), False),
                                 (("brick", "wall_803020"), False), (wood[:2], True)})  # fmt: skip


class Walls(unittest.TestCase):
    def test_floors_and_bays_fill_the_wall(self):
        self.assertEqual(facade.floors_of(10, 25, 5, 3.5), [10, 15, 15 + 10 / 3, 15 + 20 / 3])
        self.assertEqual(len(facade.floors_of(10, 40, 4, 3.5, count=6)), 6)
        self.assertEqual(facade.floors_of(10, 12, 5, 3.5), [10])
        mids, w = facade.bays_of(20, 3.6)
        self.assertAlmostEqual(mids[0] - w / 2, 20 - (mids[-1] + w / 2))

    def test_a_wall_with_windows_has_no_hole(self):
        for style in ({"shop": False}, {"shop": False, "arch": True}, {"shop": True, "group": 2}):
            m, plain = mesh.Mesh(), {"cornice": None, "pier": None, "bands": False}
            facade.wall(m, (0, 0), (18, 0), 0, 16, MATS, plain | style)
            # what is seen from straight before the wall, the thin frames before the glass left out
            seen = sum(area(*p) for name, p in faces(m)
                       if name not in ("wall_frame", "wall_sign", "wall_trim")
                       and max(q[1] for q in p) - min(q[1] for q in p) < 1e-9
                       and mesh.normal(p)[1] < -0.99)  # fmt: skip
            self.assertAlmostEqual(seen, 18 * 16, delta=0.02 * 18 * 16, msg=str(style))
            glass = sum(area(*p) for name, p in faces(m) if name == "window")
            self.assertGreater(glass, 0.1 * 18 * 16, str(style))

    def test_a_wall_against_a_higher_neighbour_has_no_windows(self):
        m = mesh.Mesh()
        facade.wall(m, (0, 0), (18, 0), 0, 16, MATS, {}, side="party", party=16)
        self.assertNotIn("window", {name for name, _ in faces(m)})

    def test_only_a_shallow_part_has_no_underside(self):
        for out, back, seen in ((0.05, 0.0, False), (0.3, 0.0, True), (0.0, -1.3, True)):
            m = mesh.Mesh()
            facade.Wall(m, (0, 0), (10, 0), MATS).slab(2, 4, 3, 3.2, out, "trim", back=back)
            down = [n for _, nrm, _ in m.parts.values() for n in nrm if n[2] < -0.9]
            self.assertEqual(bool(down), seen, (out, back))


class Looks(unittest.TestCase):
    def test_a_building_looks_the_same_in_every_build(self):
        ring = [[0, 0], [20, 0], [20, 15], [0, 15]]
        b = {"id": "1", "low": 10, "body": [[ring, 24.0]]}
        self.assertEqual(looks.of(b, {}), looks.of(json.loads(json.dumps(b)), {}))


if __name__ == "__main__":
    unittest.main()
