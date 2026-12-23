"""The New York skyline: solids from outlines, kinds, corrections, the order of the faces."""

import json
import math
import struct
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/skyline"))

import kinds  # noqa: E402
import made  # noqa: E402
import prisms  # noqa: E402

try:
    import glb
    import numpy as np
    import order
    import terraces
except ImportError:  # no numpy on this machine
    np = None
try:
    import build
    import check
    import heights
    import lights
    import sources
except ImportError:  # no shapely, duckdb or pyproj: CI has only numpy and Pillow
    build = None

SQUARE = [(0.0, 0.0), (20.0, 0.0), (20.0, 20.0), (0.0, 20.0)]
SLAB = [(0.0, 0.0), (60.0, 0.0), (60.0, 20.0), (0.0, 20.0)]


def volume(faces):
    """What a closed shell holds, from its faces' triangles; right only when every face looks out
    and no face is missing (the floor, which no one sees, is added)."""
    total = 0.0
    for f in faces:
        for i, j, k in prisms.triangles(f):
            a, b, c = f[i], f[j], f[k]
            total += (
                a[0] * (b[1] * c[2] - b[2] * c[1])
                - a[1] * (b[0] * c[2] - b[2] * c[0])
                + a[2] * (b[0] * c[1] - b[1] * c[0])
            ) / 6
    return total


def holds(faces, ring, low=0.0):
    floor = [(*p, low) for p in reversed(ring)]
    return volume(faces + [floor])


class Solids(unittest.TestCase):
    def test_tidy_turns_the_ring_anticlockwise_and_drops_what_does_not_show(self):
        ring = [(0, 0), (0, 20), (10, 20.3), (20, 20), (20, 0), (0, 0)]
        out = prisms.tidy(ring, 1.0)
        self.assertEqual(len(out), 4)
        self.assertGreater(prisms.area(out), 0)
        self.assertEqual(len(prisms.tidy(ring, 0.1)), 5)
        self.assertEqual(len(prisms.tidy([(0, 0), (1, 0), (0, 1)], 50)), 3)

    def test_box_finds_the_long_side_at_any_angle(self):
        for turn in (0, 29, 90, 200):
            c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
            ring = [(x * c - y * s, x * s + y * c) for x, y in SLAB]
            u, along, left = prisms.box(ring)
            self.assertAlmostEqual(along[1] - along[0], 60)
            self.assertAlmostEqual(left[1] - left[0], 20)
            self.assertAlmostEqual(abs(u[0] * c + u[1] * s), 1)

    def test_a_flat_part_is_its_walls_and_a_lid(self):
        faces = prisms.solid(SQUARE, 10, 110)
        self.assertEqual(len(faces), 5)
        self.assertAlmostEqual(holds(faces, SQUARE, 10), 400 * 100)

    def test_roofs_hold_what_they_should(self):
        base = 1200 * 100
        for shape, share in {
            "pyramidal": 1 / 3,
            "gabled": 1 / 2,
            "skillion": 1 / 2,
            "hipped": 1 / 2 - 1 / 18,
        }.items():
            faces = prisms.solid(SLAB, 0, 130, shape, rise=30, toward=90)
            self.assertAlmostEqual(holds(faces, SLAB), base + 1200 * 30 * share, places=3)
            self.assertAlmostEqual(max(p[2] for f in faces for p in f), 130)
        bow = holds(prisms.solid(SLAB, 0, 130, "round", rise=30), SLAB) - base
        self.assertAlmostEqual(bow / (1200 * 30), math.pi / 4, delta=0.05)
        dome = holds(prisms.solid(SQUARE, 0, 30, "dome", rise=10), SQUARE) - 400 * 20
        self.assertAlmostEqual(dome / 4000, 2 / 3, delta=0.08)

    def test_a_skillion_falls_toward_its_bearing(self):
        for toward, corner in {0: (0, 20), 90: (20, 0), 180: (0, 0), 270: (0, 20)}.items():
            faces = prisms.solid(SQUARE, 0, 100, "skillion", rise=40, toward=toward)
            low = {p[:2]: p[2] for p in faces[-1]}
            self.assertAlmostEqual(low[corner], 60)

    def test_the_ridge_can_run_along_the_short_side(self):
        tops = lambda faces: {p[:2] for f in faces for p in f if p[2] == 50}  # noqa: E731
        self.assertEqual({p[1] for p in tops(prisms.solid(SLAB, 0, 50, "gabled", 10))}, {10.0})
        across = prisms.solid(SLAB, 0, 50, "gabled", 10, across=True)
        self.assertEqual({p[0] for p in tops(across)}, {30.0})

    def test_a_folded_roof_has_its_own_height_at_each_corner(self):
        faces = prisms.folded(SQUARE, 0.0, 40.0, [5, 10, 0, 5])
        self.assertEqual(max(c[2] for f in faces for c in f), 40)
        self.assertEqual({c[2] for f in faces for c in f if c[:2] == (20.0, 0.0)}, {0, 30})
        roof = [f for f in faces if prisms.normal(f)[2] > 1]
        self.assertEqual([len(f) for f in roof], [3, 3])  # folded from the first corner
        self.assertAlmostEqual(holds(faces, SQUARE), 400 * 40 - 200 * (15 + 10) / 3)

    def test_a_tower_that_turns_has_triangles_for_walls(self):
        turned = [(10, -4.142), (24.142, 10), (10, 24.142), (-4.142, 10)]
        faces = prisms.taper(SQUARE, 0, turned, 100)
        self.assertEqual([len(f) for f in faces], [3] * 8 + [4])
        straight = prisms.taper(SQUARE, 0, prisms._scaled(SQUARE, 0.5), 100)
        self.assertEqual([len(f) for f in straight], [4] * 5)
        self.assertAlmostEqual(holds(straight, SQUARE), 100 / 3 * (400 + 200 + 100))

    def test_every_wall_looks_out(self):
        for f in prisms.solid(SLAB, 0, 50, "round", rise=15):
            n = prisms.normal(f)
            c = [sum(p[k] for p in f) / len(f) for k in range(3)]
            out = n[0] * (c[0] - 30) + n[1] * (c[1] - 10) + n[2] * (c[2] - 20)
            self.assertGreater(out, 0)

    def test_triangles_fill_a_face_with_a_notch(self):
        notch = [(0, 0), (30, 0), (30, 30), (20, 30), (20, 10), (10, 10), (10, 30), (0, 30)]
        tri = prisms.triangles([(*p, 5.0) for p in notch])
        size = [abs(prisms.area([notch[i] for i in t])) for t in tri]
        self.assertAlmostEqual(sum(size), prisms.area(notch))
        self.assertEqual(len(tri), 6)


def block(x, y, wide, deep, low, top):
    ring = [(x, y), (x + wide, y), (x + wide, y + deep), (x, y + deep)]
    return prisms.solid(ring, low, top)


@unittest.skipIf(np is None, "numpy is not installed")
class Order(unittest.TestCase):
    """Seen from the origin: what stands behind is drawn first."""

    eye = (0.0, 0.0, 120.0)

    def facing(self, *blocks):
        faces, owner = [], []
        for k, b in enumerate(blocks):
            for f, ok in zip(b, order.turned(b, [self.eye, (0, 0, 600)]), strict=True):
                if ok:
                    faces.append(f)
                    owner.append(k)
        return faces, owner

    def test_faces_that_look_away_are_told_apart(self):
        b = block(20000, -10, 40, 40, 0, 200)
        self.assertEqual(list(order.turned(b, [self.eye])), [False, False, False, True, False])
        self.assertTrue(order.turned(b, [(0, 0, 600)])[4])  # its roof, from the air

    def test_the_far_tower_comes_first_whatever_the_order_given(self):
        near = block(20000, -20, 40, 40, 0, 100)
        far = block(20300, -30, 40, 50, 0, 200)
        side = block(20300, 500, 40, 50, 0, 200)
        for given in ((near, far, side), (side, far, near)):
            faces, owner = self.facing(*given)
            out = [owner[f] for f in order.painter(faces, owner)]
            i, j = given.index(near), given.index(far)
            last_far = max(k for k, o in enumerate(out) if o == j)
            first_near = min(k for k, o in enumerate(out) if o == i)
            self.assertLess(last_far, first_near)
            self.assertEqual(sum(a != b for a, b in zip(out, out[1:], strict=False)), 2)

    def test_a_shaft_is_drawn_over_the_roof_it_stands_on(self):
        podium, shaft = block(20000, -40, 80, 80, 0, 50), block(20030, -10, 20, 20, 0, 300)
        faces, owner = self.facing(podium, shaft)
        out = order.painter(faces, owner)
        roof = next(i for i, f in enumerate(faces) if owner[i] == 0 and f[0][2] == f[2][2] == 50)
        wall = next(i for i, f in enumerate(faces) if owner[i] == 1 and f[0][2] != f[2][2])
        front = next(i for i, f in enumerate(faces) if owner[i] == 0 and f[0][2] != f[2][2])
        self.assertLess(out.index(roof), out.index(wall))
        self.assertLess(out.index(wall), out.index(front))

    def test_a_tower_is_drawn_in_one_go_where_no_other_stands_in_its_way(self):
        """Two rows of towers, each with a podium: 24 towers, 23 changes from one to the next."""
        towers = []
        for row in range(2):
            for k in range(12):
                x, y = 20000 + 150 * row, 70 * k + 25 * row
                towers.append(block(x, y, 60, 60, 0, 40) + block(x + 20, y + 20, 20, 20, 0, 200))
        faces, owner = self.facing(*towers)
        out = [owner[f] for f in order.painter(faces, owner)]
        self.assertEqual(sum(a != b for a, b in zip(out, out[1:], strict=False)), 23)

    def test_two_towers_in_each_others_way_are_told_apart_face_by_face(self):
        """An L round a square tower: its one arm is behind the tower, its other in front."""
        back, front = block(20200, 0, 20, 100, 0, 90), block(20000, 80, 200, 20, 0, 90)
        tower = block(20080, 20, 40, 90, 0, 120)
        faces, owner = self.facing(back + front, tower)
        out = order.painter(faces, owner)
        self.assertEqual(sorted(out), list(range(len(faces))))
        west = {k: i for i, k in enumerate(out)}
        behind = next(i for i, f in enumerate(faces) if min(p[0] for p in f) == 20200)
        wall = next(
            i for i, f in enumerate(faces) if owner[i] == 1 and max(p[0] for p in f) == 20080
        )
        self.assertLess(west[behind], west[wall])

    def test_seen_counts_what_is_not_covered(self):
        near = block(20000, -20, 40, 40, 0, 100)
        far = block(20300, -20, 40, 40, 0, 200)
        gone = block(20600, -10, 20, 20, 0, 90)
        faces, owner = self.facing(near, far, gone)
        n = order.seen(faces, order.painter(faces, owner), self.eye, fine=1e-4)
        by = [sum(int(n[i]) for i in range(len(faces)) if owner[i] == k) for k in range(3)]
        self.assertAlmostEqual(by[0], 40 / 2.0 * 100 / 2.0, delta=150)
        self.assertAlmostEqual(by[1], 40 / 2.03 * 100 / 2.03, delta=150)
        self.assertEqual(by[2], 0)
        hill = lambda eye, bearing, away: np.full(len(away), -20 / 19000)  # noqa: E731
        low = order.seen(faces, order.painter(faces, owner), self.eye, hill)
        self.assertLess(sum(low), sum(n))


@unittest.skipIf(np is None, "numpy is not installed")
class Terraces(unittest.TestCase):
    def test_a_flat_roof_is_one_level(self):
        z = np.full((10, 10), 80.0)
        z[0, 0] = np.nan  # outside
        z[4, 4] = 84.0  # a tank on the roof
        levels = terraces.steps(z)
        self.assertEqual(len(levels), 1)
        self.assertAlmostEqual(levels[0][0], 80, delta=0.5)

    def test_a_wedding_cake_has_a_level_for_each_step(self):
        z = np.full((20, 20), 40.0)
        z[3:17, 3:17] = 70.0
        z[6:14, 6:14] = 110.0
        levels = terraces.steps(z)
        self.assertEqual([round(h) for h, _ in levels], [40, 70, 110])
        self.assertEqual([int(m.sum()) for _, m in levels], [400, 196, 64])

    def test_a_yard_beside_the_tower_is_no_level(self):
        z = np.full((10, 10), 1.0)
        z[:, 2:] = 90.0
        levels = terraces.steps(z)
        self.assertEqual([round(h) for h, _ in levels], [90])
        self.assertEqual(int(levels[0][1].sum()), 80)

    def test_the_grid_knows_what_is_inside_a_turned_ring(self):
        c, s = math.cos(0.5), math.sin(0.5)
        ring = [(x * c - y * s, x * s + y * c) for x, y in SLAB]
        inside = terraces._within(ring, (c, s), np.arange(-15, 90, 10), np.arange(-15, 40, 10))
        self.assertEqual(int(inside.sum()), 6 * 2)

    def test_the_last_level_has_the_towers_height_and_no_level_is_close_under_it(self):
        ring = [[0, 0], [9, 0], [9, 9]]
        levels = [[40.0, ring], [86.5, "a"], [88.0, "b"]]  # b: a lift house on the roof a
        self.assertEqual(terraces.to_top(levels, 90.0), [[40.0, ring], [90.0, "a"]])
        self.assertEqual(terraces.to_top([[88.0, "b"]], 90.0), [[90.0, "b"]])


def tower(**more):
    """A plain building of the map, as sources.towers gives it."""
    blank = dict.fromkeys(("name", "floors", "year", "lot", "use", "colour", "material"))
    part = {"ring": SQUARE, "low": 0.0, "top": 100.0, "shape": "flat", "rise": 0.0}
    part |= dict.fromkeys(("toward", "colour", "material", "roof"))
    t = {"id": "a1", **blank, "x": 10.0, "y": 10.0, "ground": 5.0, "height": 100.0}
    return {**t, "mapped": False, "parts": [part], **more}


class Kinds(unittest.TestCase):
    def test_the_maps_colour_and_material_come_first(self):
        look = kinds.look(tower(colour="#C2A98B", material="brick", use="apartments"))
        self.assertEqual(look["use"], kinds.HOME)
        self.assertAlmostEqual(look["glass"], kinds.FAMILY["red"][0])
        for a, b in zip(look["colour"], kinds.rgb("#C2A98B"), strict=True):
            self.assertAlmostEqual(a, b, delta=0.05)

    def test_a_colour_no_building_has_is_tamed(self):
        self.assertGreater(min(kinds.tame((0, 0, 0))), 0.1)
        self.assertLess(max(kinds.tame((1, 1, 1))), 0.9)
        r, g, b = kinds.tame(kinds.rgb("#00FFFF"))
        self.assertLess(b - r, 0.3)

    def test_an_old_office_is_stone_and_a_new_one_glass(self):
        for i in range(20):
            old = kinds.family(tower(id=f"t{i}", year=1928, lot="O4"), kinds.OFFICE)
            new = kinds.family(tower(id=f"t{i}", year=2015, lot="O4"), kinds.OFFICE)
            self.assertIn(old, ("stone", "buff"))
            self.assertIn(new, ("blue", "silver", "green", "dark"))

    def test_the_tax_class_tells_homes_from_offices(self):
        self.assertEqual(kinds.use_of(tower(lot="D8")), kinds.HOME)
        self.assertEqual(kinds.use_of(tower(lot="RB")), kinds.OFFICE)
        self.assertEqual(kinds.use_of(tower(lot="H1")), kinds.HOTEL)
        self.assertEqual(kinds.use_of(tower(use="bridge_structure", lot="D8")), kinds.NONE)

    def test_a_tower_looks_the_same_from_build_to_build(self):
        t = tower(id="e7", year=1971, lot="O4")
        self.assertEqual(kinds.look(t), kinds.look(dict(t)))
        self.assertNotEqual(kinds.look(t)["seed"], kinds.look(tower(id="e8"))["seed"])

    def test_a_look_set_by_hand_holds_for_the_maps_parts_too(self):
        t = tower(look={"colour": (0.1, 0.2, 0.3), "glass": 0.9})
        part = {**t["parts"][0], "colour": "#ffffff"}
        self.assertEqual(kinds.part_look(t, kinds.look(t), part)["colour"], (0.1, 0.2, 0.3))
        part["made"] = True
        self.assertGreater(kinds.part_look(t, kinds.look(t), part)["colour"][0], 0.7)


class Corrections(unittest.TestCase):
    """The entries of towers.json."""

    def work(self, *entries, towers=None):
        return made.correct(
            towers or [tower()], list(entries), lambda lon, lat: (lon, lat), lambda x, y: 7.0
        )

    def test_a_tower_that_was_never_built_goes(self):
        self.assertEqual(self.work({"name": "no", "id": "a", "drop": True}), [])
        with self.assertRaises(SystemExit):
            self.work({"name": "no", "id": "zz", "drop": True})

    def test_a_height_raises_every_part_in_proportion(self):
        t = tower()
        t["parts"].append({**t["parts"][0], "low": 50.0, "top": 100.0, "rise": 10.0})
        out = self.work({"name": "up", "id": "a1", "height": 200}, towers=[t])[0]
        self.assertEqual([(p["low"], p["top"]) for p in out["parts"]], [(0, 200), (100, 200)])
        self.assertEqual(out["parts"][1]["rise"], 20)
        self.assertEqual(t["height"], 100)  # the map's own row is left alone

    def test_parts_too_high_for_the_building_go(self):
        t = tower()
        t["parts"].append({**t["parts"][0], "low": 0.0, "top": 30.0})
        out = self.work({"name": "low", "id": "a1", "cap": 60}, towers=[t])[0]
        self.assertEqual((len(out["parts"]), out["height"]), (1, 30))

    def test_a_shape_lies_in_the_outlines_own_frame(self):
        """The map's outline is turned 29 degrees; `turn` says which of its sides is up."""
        c, s = math.cos(math.radians(-29)), math.sin(math.radians(-29))
        ring = [(x * c - y * s, x * s + y * c) for x, y in SLAB]
        t = tower()
        t["parts"][0]["ring"] = ring
        entry = {"name": "a", "id": "a1", "parts": [{"size": [60, 20], "top": 80}]}
        out = self.work(entry, towers=[t])[0]
        for p in out["parts"][0]["ring"]:
            self.assertLess(min(math.dist(p, q) for q in ring), 0.01)
        self.assertEqual(out["height"], 80)

    def test_a_wall_can_lean(self):
        part = made.part(
            {"size": [40, 20], "to": [10, 20], "shift": [5, 0], "top": 9}, (0, 0), (1, 0), (0, 1)
        )
        self.assertEqual(sorted({p[0] for p in part["upper"]}), [0, 10])

    def test_a_crown_can_fall_from_corner_to_corner(self):
        folded = {"size": [10, 10], "low": 100, "top": 120, "under": [4, 6, 0, 4]}
        out = self.work({"name": "crown", "id": "a1", "add": [folded]})[0]
        self.assertEqual((out["parts"][-1]["under"], out["height"]), ([4, 6, 0, 4], 120))

    def test_a_new_tower_stands_on_the_ground_there(self):
        entry = {"name": "New", "at": [500, 600], "parts": [{"size": [30, 30], "top": 90}]}
        old, new = self.work(entry)
        self.assertEqual((new["x"], new["y"], new["ground"], new["height"]), (500, 600, 7, 90))
        self.assertEqual(kinds.look(new)["use"], kinds.look(dict(new))["use"])

    def test_the_file_is_sound(self):
        """Every correction says where it comes from, and holds only fields made.py knows."""
        fields = {"name", "id", "at", "drop", "cap", "height", "ground", "turn", "move", "parts"}
        fields |= {"add", "look", "tints", "glow", "source", "north"}
        entries = json.loads((ROOT / "tools/skyline/towers.json").read_text())["towers"]
        ids = [e["id"] for e in entries if "id" in e]
        self.assertEqual(len(ids), len(set(ids)))
        for e in entries:
            with self.subTest(e["name"]):
                self.assertTrue(e.get("source"))
                self.assertLessEqual(set(e), fields)
                self.assertNotEqual("id" in e, "at" in e)
                self.assertIn(e.get("look", {}).get("use", "none"), made.USES)
                for g in e.get("glow", []) + e.get("tints", []):
                    self.assertLess(g["above"], g.get("below", 1e9))

    def test_the_looks_and_masts_of_the_file_are_sound(self):
        told = json.loads((ROOT / "tools/skyline/towers.json").read_text())
        ids = [i for e in told["looks"] + told["masts"] for i in e["ids"]]
        self.assertEqual(len(ids), len(set(ids)))
        for e in told["looks"]:
            self.assertEqual(set(e), {"name", "ids", "look", "source"})
            self.assertIn(e["look"].get("use", "none"), made.USES)

    def test_a_look_leaves_the_measured_shape_alone(self):
        t = {"id": "abc123", "height": 58.0, "parts": [1]}
        made.looks([t], [{"name": "T", "ids": ["abc"], "look": {"colour": "#FF0000"}}])
        self.assertEqual((t["look"]["colour"], t["height"]), ((1.0, 0.0, 0.0), 58.0))
        self.assertNotIn("made", t)
        with self.assertRaises(SystemExit):
            made.looks([t], [{"name": "U", "ids": ["zzz"]}])

    def test_the_parts_of_a_crooked_building_can_lie_along_true_north(self):
        crooked = [(0, 0), (30, 10), (20, 40), (-10, 30)]
        t = {"id": "a", "x": 10, "y": 20, "ground": 0, "height": 9, "parts": [{"ring": crooked}]}
        ring = [[-5, -5], [5, -5], [5, 5], [-5, 5]]
        new = made.change(t, {"name": "A", "north": True, "parts": [{"ring": ring, "top": 20}]})
        want = [(5, 15), (15, 15), (15, 25), (5, 25)]
        for got, w in zip(new["parts"][0]["ring"], want, strict=True):
            self.assertAlmostEqual(math.dist(got, w), 0)


@unittest.skipIf(np is None, "numpy is not installed")
class File(unittest.TestCase):
    look = {
        "colour": (0.5, 0.6, 0.7),
        "glass": 1.0,
        "use": kinds.OFFICE,
        "lit": 0.5,
        "floor": 4.0,
        "seed": 0.2,
        "glow": (0.0, 0.0, 0.0, 0.0),
    }

    def read(self, chosen):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "a.glb"
            told = glb.write(path, chosen)
            raw = path.read_bytes()
        size = struct.unpack("<I", raw[12:16])[0]
        return told, json.loads(raw[20 : 20 + size]), raw[28 + size :]

    def test_the_triangles_keep_the_order_of_the_faces(self):
        wall = [(20000, 0, 0), (20000, -50, 0), (20000, -50, 90), (20000, 0, 90)]
        near = [(19000, 0, 0), (19000, -50, 0), (19000, -50, 90), (19000, 0, 90)]
        told, doc, data = self.read([(wall, self.look, 0), (near, self.look, 1)])
        self.assertEqual((told["triangles"], told["vertices"]), (4, 8))
        view = doc["bufferViews"][2]
        index = np.frombuffer(data[view["byteOffset"] :][: view["byteLength"]], np.uint16)
        self.assertEqual(index[:6].max(), 3)
        self.assertEqual(index[6:].min(), 4)
        node = doc["nodes"][0]
        p = np.frombuffer(data, np.uint16, 4 * 8).reshape(-1, 4)[:, :3] * node["scale"]
        p = p + node["translation"]
        self.assertAlmostEqual(p[0][0], 20000, delta=0.5)
        self.assertAlmostEqual(p[2][1], 90, delta=0.2)
        self.assertAlmostEqual(p[1][2], 50, delta=0.5)  # north is minus z

    def test_a_mast_is_a_strip_with_its_half_width_beside_it(self):
        mast = ([(20000, 0, 300), (20000, 0, 400)], {**self.look, "mast": (2.0, 0.5)}, 0)
        told, doc, data = self.read([mast])
        self.assertEqual(told["triangles"], 2)
        codes = np.frombuffer(data[doc["bufferViews"][1]["byteOffset"] :][: 4 * 12], np.uint8)
        codes = codes.reshape(4, 12)
        self.assertEqual(set(codes[:, 4]), {glb.MAST_USE})
        half = (codes[:, 7].astype(float) - 128) / glb.MAST
        self.assertEqual([round(float(v), 1) for v in half], [-2, 2, 0.5, -0.5])


@unittest.skipIf(build is None, "shapely, duckdb or pyproj is not installed")
class Heights(unittest.TestCase):
    def test_the_list_gives_a_blank_building_its_height(self):
        t = tower(height=1.0)
        t["parts"][0]["top"] = 1.0
        heights.raise_blanks([t], [{"x": 10, "y": 10, "height": 150}], [])
        self.assertEqual((t["height"], t["parts"][0]["top"]), (150, 150))

    def test_a_point_its_own_tower_explains_raises_no_neighbour(self):
        tall = tower(mapped=True, height=300.0)
        tall["parts"][0]["top"] = 300.0
        low = tower(id="b")
        low["parts"][0]["ring"] = [(x + 24, y) for x, y in SQUARE]
        point = {"x": 21.0, "y": 10.0, "agl": 305.0, "type": "BLDG"}
        heights.raise_blanks([tall, low], [], [point])
        self.assertEqual(low["height"], 100)

    def test_an_apartment_house_on_a_whole_block_is_a_tower_on_a_podium(self):
        ring = [(0.0, 0.0), (90.0, 0.0), (90.0, 60.0), (0.0, 60.0)]
        t = tower(use="apartments", floors=40, height=1.0)
        t["parts"][0] |= {"ring": ring, "top": 1.0}
        heights.raise_blanks([t], [], [])
        block, shaft = t["parts"]
        self.assertAlmostEqual(shaft["top"], 40 * 3.1 + 4)
        self.assertAlmostEqual(abs(prisms.area(shaft["ring"])), 960, delta=1)
        self.assertLessEqual(block["top"], 20)

    def test_a_listed_tower_is_stretched_only_when_it_is_off(self):
        near, off = tower(height=98.0), tower(id="c", x=500.0)
        off["parts"][0]["ring"] = [(x + 490, y) for x, y in SQUARE]
        lost = heights.settle(
            [near, off],
            [
                {"name": "A", "x": 10, "y": 10, "height": 101},
                {"name": "B", "x": 500, "y": 10, "height": 120},
                {"name": "C", "x": 5000, "y": 10, "height": 120},
            ],
        )
        self.assertEqual((near["height"], near["known"]), (98, "A"))
        self.assertEqual((off["height"], off["known"]), (120, "B"))
        self.assertEqual(len(lost), 1)


@unittest.skipIf(build is None, "shapely, duckdb or pyproj is not installed")
class Build(unittest.TestCase):
    def test_a_face_is_cut_at_a_height(self):
        wall = [(0, 0, 0), (10, 0, 0), (10, 0, 100), (0, 0, 100)]
        under, over = build.split(wall, 40)
        self.assertEqual(max(p[2] for p in under), 40)
        self.assertEqual(min(p[2] for p in over), 40)
        self.assertEqual(build.split(wall, 120)[1], None)
        point = build.split([(0, 0, 0), (10, 0, 0), (5, 0, 100)], 50)
        self.assertEqual([len(f) for f in point], [4, 3])

    def test_no_part_hangs_in_the_air(self):
        t = tower()
        top = {**t["parts"][0], "ring": [(5, 5), (15, 5), (15, 15), (5, 15)]}
        parts = [t["parts"][0], {**top, "low": 130.0, "top": 160.0}]
        build.settle_down(parts)
        self.assertEqual(parts[1]["low"], 100)
        alone = [{**top, "low": 130.0, "top": 160.0}]
        build.settle_down(alone)
        self.assertEqual(alone[0]["low"], 0)

    def test_a_tower_is_lit_and_coloured_by_height(self):
        t = tower(
            tints=[{"above": 50, "colour": (1, 0, 0), "glass": 0.1}],
            glow=[{"above": 80, "below": 90, "colour": (1, 1, 1), "share": 0.5}],
        )
        own = {"colour": (0, 0, 1), "glass": 0.9, "use": kinds.OFFICE}
        low, high = build.dressed(t, own, 20), build.dressed(t, own, 85)
        self.assertEqual((low["colour"], low["glow"][3]), ((0, 0, 1), 0))
        self.assertEqual((high["colour"], high["glass"], high["glow"][3]), ((1, 0, 0), 0.1, 0.5))
        roof = build.dressed(t, own, 85, level=True)
        self.assertEqual((roof["use"], roof["glow"][3]), (kinds.NONE, 0))

    def test_a_crown_can_shine_without_its_walls(self):
        t = tower()
        t["foot"] = 0.0
        ring = [(0.0, 20.0), (0.0, 0.0), (20.0, 0.0), (20.0, 20.0)]
        crown = {"low": 60.0, "top": 100.0, "under": [10, 20, 0, 10], "shine": ["#FFFFFF", 0.5]}
        t["parts"][0] |= {"ring": ring, **crown}
        faces, looks, _ = build.faces_of([t])
        up = [prisms.normal(f)[2] > 1 for f in faces]
        self.assertEqual([d["glow"][3] for d in looks], [0.5 if u else 0.0 for u in up])
        self.assertEqual(sum(up), 2)
        beam = {"upper": [(x + 40, y) for x, y in ring], "shine": ["#FFFFFF", 0.9]}
        t["parts"][0] |= {**beam, "under": None}
        self.assertEqual({d["glow"][3] for d in build.faces_of([t])[1]}, {0.9})  # a beam: all of it

    def test_a_slim_part_is_a_mast(self):
        ring = [(0, 0), (3, 0), (3, 3), (0, 3)]
        part = {"ring": ring, "low": 100.0, "top": 160.0, "shape": "flat"}
        self.assertEqual(build.slim(part), (1.5, 1.5, 1.5, 1.5))
        self.assertIsNone(build.slim({**part, "top": 103.0}))
        self.assertIsNone(build.slim({**part, "ring": SQUARE}))

    def test_the_ground_sinks_with_the_earth(self):
        self.assertAlmostEqual(build.drop(20000, 0), 27.3, delta=0.1)

    def test_a_building_that_would_hang_in_the_air_past_the_models_ground_is_left_out(self):
        places = {
            "empire": (17_905.0, -12_305.0),
            "narrows": (13_535.0, -27_855.0),  # 11 km past the end, on the horizon from the campus
            "orange": (-6_600.0, -23_000.0),  # to the south-west the ground ends 5 km away
        }
        self.assertEqual(build.aloft(*places["empire"], 600), 0)
        self.assertAlmostEqual(build.aloft(*places["narrows"], 165), 0.0022, places=4)
        towers = [tower(id=k, x=x, y=y) for k, (x, y) in places.items()]
        self.assertEqual([t["id"] for t in build.far(towers, 30.0)], ["empire", "narrows"])


@unittest.skipIf(build is None, "shapely, duckdb or pyproj is not installed")
class GroundGrid(unittest.TestCase):
    def test_a_height_is_read_where_the_file_says_it_lies(self):
        """The service widens the box it is asked for until its cells are square: the file's own
        corner and step count, not the box."""
        from PIL import Image, TiffImagePlugin

        tags = TiffImagePlugin.ImageFileDirectory_v2()
        tags[33550], tags.tagtype[33550] = (0.1, 0.1, 0.0), 12
        tags[33922], tags.tagtype[33922] = (0.0, 0.0, 0.0, -74.5, 41.0, 0.0), 12
        z = np.repeat(np.arange(4.0, dtype=np.float32)[:, None] * 10, 6, axis=1)
        with tempfile.TemporaryDirectory() as folder:
            Image.fromarray(z).save(Path(folder) / "ground.tif", tiffinfo=tags)
            ground = sources.Ground(folder)
        x, y = sources.to_model([-74.2, -74.2, -74.0], [40.85, 40.75, 40.80])
        for got, want in zip(ground(np.array(x), np.array(y)), (10, 20, 15), strict=True):
            self.assertAlmostEqual(float(got), want, places=3)


@unittest.skipIf(build is None, "shapely, duckdb or pyproj is not installed")
class Masts(unittest.TestCase):
    def test_a_radio_tower_in_the_open_is_a_slim_part_and_one_on_a_roof_is_not(self):
        alone = {"id": "m", "x": 900.0, "y": 0.0, "agl": 200.0, "amsl": 203.0, "type": "TOWER"}
        roof = {**alone, "id": "r", "x": 60.0}  # beside a building the map has
        others = [{**alone, "agl": 40.0}, {**alone, "type": "POLE"}]
        (t,) = build.sources.masts([alone, roof, *others], [tower()])
        self.assertEqual((t["id"], t["ground"], t["height"]), ("m", 3.0, 200.0))
        self.assertTrue(np.allclose(build.slim(t["parts"][0])[:2], (900.0, 0.0)))
        self.assertEqual(kinds.look(t)["use"], kinds.NONE)
        lamp = {**alone, "x": 16_900.0, "light": "R"}
        (t,) = build.sources.masts([lamp], [])
        (red,) = lights.tops([lamp], [{**t, "foot": 0.0}], lambda x, y: 3.0)
        self.assertEqual((red[2], red[3][0]), (201.0, lights.RED[0]))  # as strong as they come


@unittest.skipIf(build is None, "shapely, duckdb or pyproj is not installed")
class Check(unittest.TestCase):
    """The table of the towers people know."""

    def test_a_tower_is_measured_against_the_nearest_listed_height_and_its_own_obstacle(self):
        t = tower(name="Alpha", height=101.0)
        known = [
            {"name": "Alpha", "x": 23.0, "y": 10.0, "roof": 80.0, "height": 100.0, "tip": 140.0},
            {"name": "Beta", "x": 0.0, "y": 0.0, "height": 90.0},
        ]
        other = {"x": 10.0, "y": 10.0, "agl": 60.0}  # a lower building's
        own = {"x": 5.0, "y": 5.0, "agl": 104.0}
        alpha, beta = check.compare(known, [t], [other, own])
        self.assertEqual((alpha["listed"], alpha["off"], alpha["faa"]), (100.0, 1.0, 104.0))
        self.assertAlmostEqual(alpha["away"], 3.0)
        self.assertIsNone(beta["built"])


@unittest.skipIf(build is None, "shapely, duckdb or pyproj is not installed")
class Lights(unittest.TestCase):
    """The lamps of the view at night."""

    def test_lamps_stand_evenly_along_a_road_and_round_its_corner(self):
        road = np.array([(0.0, 0.0), (100.0, 0.0), (100.0, 100.0)])
        out = lights.along(road, 40, 30)
        self.assertEqual(out.tolist(), [[30, 0], [70, 0], [100, 10], [100, 50], [100, 90]])

    def test_one_lamp_is_kept_in_each_piece_of_the_picture(self):
        def arc(start, away):
            """Ten degrees of lamps, far closer together than one is kept."""
            turn = np.radians(np.arange(start, start + 10, 0.004))
            return np.column_stack([away * np.sin(turn), away * np.cos(turn), 0 * turn])

        def kept(start, away):
            return len(lights.thin(arc(start, away), eye=(0.0, 0.0, 100.0))[0])

        self.assertAlmostEqual(kept(110, 16_000), 10 / lights.PIECES[2][1], delta=2)
        self.assertLess(kept(110, 6_000), kept(110, 16_000) / 3)  # nearer lamps stand farther apart
        # and those beside the great towers
        self.assertLess(kept(80, 16_000), kept(110, 16_000) / 2)

    def test_a_house_in_front_hides_a_lamp_and_one_behind_it_does_not(self):
        t = tower(foot=0.0)
        points = np.array([(300.0, 10.0, 10.0), (-300.0, 10.0, 10.0), (300.0, 10.0, 150.0)])
        eye = (-5000.0, 10.0, 60.0)
        self.assertEqual(lights.hidden(points, [t], eye).tolist(), [True, False, False])
        far = lights.hidden(points, [t], eye, reach=100.0)
        self.assertEqual(far.tolist(), [False, False, False])

    def test_a_lamp_behind_the_ridge_is_left_out(self):
        eye = (0.0, 0.0, 165.0)
        points = np.array([(0.0, 15_000.0, 20.0), (0.0, 18_000.0, 20.0), (0.0, 18_000.0, 90.0)])

        def ridge(_, bearings, distances):  # a crest of 60 m, 16 km away, to the north only
            self.assertTrue(np.allclose(bearings, 0))
            return np.where(distances > 16_000, (60.0 - 165.0) / 16_000, -1.0)

        self.assertEqual(lights.in_sight(points, ridge, eye).tolist(), [True, False, True])

    def test_the_lamps_of_a_quarter_are_mostly_of_one_kind_and_few_blaze(self):
        chance = np.random.default_rng(1)
        p = np.column_stack([chance.uniform(0, 600, 4000), chance.uniform(0, 600, 4000)])
        kind, bright = lights.kinds_of(p, chance)
        self.assertGreater(np.bincount(kind).max() / len(kind), lights.SAME - 0.02)
        self.assertEqual((bright.min() >= 15, bright.max() <= 127), (True, True))
        self.assertLess(np.mean(bright > 100), 0.15)

    def test_a_red_light_stands_on_the_very_top_of_the_tower_it_belongs_to(self):
        t = tower(foot=2.0, height=100.0, x=16_000.0, y=0.0)
        t["parts"][0]["ring"] = [(16_000 + x, y) for x, y in SQUARE]
        spire = [(16_009.0, 9.0), (16_011.0, 9.0), (16_011.0, 11.0), (16_009.0, 11.0)]
        t["parts"].append({**t["parts"][0], "ring": spire, "low": 90.0, "top": 130.0})
        t["height"] = 130.0
        on = {"x": 16_015.0, "y": 5.0, "agl": 128.0, "light": "R", "type": "BLDG", "amsl": 133.0}
        none = {**on, "x": 17_000.0, "light": "N", "type": "TOWER"}
        mast = {**on, "x": 18_000.0, "light": "R", "type": "TOWER"}
        out = lights.tops([on, none, mast], [t], lambda x, y: 3.0)
        self.assertEqual(sorted(p[2] for p in out), [130.0, 133.0])
        x, y = next(p[:2] for p in out if p[2] == 133)
        self.assertTrue(16_009 < x < 16_011 and 9 < y < 11)
        self.assertTrue(all(p[4] >= 128 for p in out))
        low, high = sorted(sum(p[3]) for p in out)
        self.assertLess(low, 0.7 * high)  # a mast alone in the dark shines most

    def test_the_light_of_a_roof_that_slopes_stands_on_its_high_side(self):
        ring = [(16_000 + x, y) for x, y in SQUARE]
        self.assertEqual(lights.peak({"ring": ring}), (16_010.0, 10.0))
        folded = {"ring": ring, "under": [20, 33, 0, 20]}
        self.assertEqual(lights.peak(folded), ring[2])
        leaning = {"ring": ring, "upper": [(x + 40, y) for x, y in ring]}
        self.assertEqual(lights.peak(leaning), (16_050.0, 10.0))

    def test_the_cables_hang_between_the_towers(self):
        out = lights.necklace((0.0, 0.0), (1000.0, 0.0), 180.0, 80.0, lambda x, y: 0.0)
        z = [p[2] for p in out]
        self.assertAlmostEqual(min(z), 80, delta=1)
        self.assertGreater(max(z), 165)
        self.assertEqual({round(p[1]) for p in out}, {-16, 16})


if __name__ == "__main__":
    unittest.main()
