"""Interior geometry from a sign plan (blender/scripted/rooms.py) and the CCOM interior plan."""

import json
import math
import sys
import unittest
from pathlib import Path

SCRIPTED = Path(__file__).resolve().parents[2] / "blender" / "scripted"
sys.path.insert(0, str(SCRIPTED))

import geom  # noqa: E402
import layout  # noqa: E402
import rooms  # noqa: E402

SQUARE = [(0, 0), (10, 0), (10, 10), (0, 10)]


class Clip(unittest.TestCase):
    def test_a_run_through_a_keep_out_loses_the_part_inside(self):
        keep = [(4, -1), (6, -1), (6, 1), (4, 1)]
        parts = rooms.clip(((0, 0), (10, 0)), keep_out=[keep])
        self.assertEqual(len(parts), 2)
        self.assertAlmostEqual(parts[0][1][0], 4.0)
        self.assertAlmostEqual(parts[1][0][0], 6.0)

    def test_a_run_keeps_only_what_lies_inside_the_bounds(self):
        parts = rooms.clip(((-3, 5), (13, 5)), inside=SQUARE)
        self.assertEqual(len(parts), 1)
        (a, b) = parts[0]
        self.assertAlmostEqual(a[0], 0.0)
        self.assertAlmostEqual(b[0], 10.0)

    def test_a_run_wholly_in_a_keep_out_is_gone(self):
        self.assertEqual(rooms.clip(((1, 1), (2, 2)), keep_out=[SQUARE]), [])


class Runs(unittest.TestCase):
    def test_an_opening_leaves_a_lintel_and_two_full_pieces(self):
        run = dict(path=[[0, 0], [6, 0]], openings=[dict(at=[2, 0], to=[3, 0])])
        parts = rooms.run_pieces(run, 100.0, 103.0)
        full = [p for p in parts if p["z0"] == 100.0]
        lintel = [p for p in parts if p["z0"] > 100.0]
        self.assertEqual(len(full), 2)
        self.assertEqual(len(lintel), 1)
        self.assertAlmostEqual(lintel[0]["z0"], 100.0 + rooms.DOOR_HEAD)
        self.assertAlmostEqual(lintel[0]["p"][0], 2.0)
        self.assertAlmostEqual(lintel[0]["q"][0], 3.0)
        # the two full pieces leave the door clear
        self.assertAlmostEqual(full[0]["q"][0], 2.0)
        self.assertAlmostEqual(full[1]["p"][0], 3.0)

    def test_a_shut_door_fills_its_opening_with_a_thin_leaf_up_to_its_head(self):
        run = dict(path=[[0, 0], [6, 0]], openings=[dict(at=[2, 0], to=[3, 0], shut=True)])
        parts = rooms.run_pieces(run, 100.0, 103.0)
        (leaf,) = [p for p in parts if p.get("door")]
        self.assertEqual(len(parts), 4)  # two full pieces, the lintel and the leaf
        self.assertAlmostEqual(leaf["t"], rooms.LEAF)
        self.assertEqual((leaf["z0"], leaf["z1"]), (100.0, 100.0 + rooms.DOOR_HEAD))
        self.assertAlmostEqual(leaf["p"][0], 2.0)
        self.assertAlmostEqual(leaf["q"][0], 3.0)

    def test_an_opening_to_the_ceiling_has_no_lintel(self):
        run = dict(path=[[0, 0], [6, 0]], openings=[dict(at=[2, 0], to=[3, 0], head=None)])
        parts = rooms.run_pieces(run, 100.0, 103.0)
        self.assertEqual(len(parts), 2)

    def test_corners_overlap_by_half_the_thickness(self):
        run = dict(path=[[0, 0], [4, 0], [4, 4]], thickness=0.2)
        a, b = rooms.run_pieces(run, 0.0, 3.0)
        self.assertAlmostEqual(a["q"][0], 4.1)  # carried on past the corner
        self.assertAlmostEqual(b["p"][1], -0.1)

    def test_a_box_is_the_run_widened_by_its_thickness(self):
        corners = rooms.box(dict(p=(0, 0), q=(4, 0), t=0.2, z0=1.0, z1=3.0))
        xs = sorted({round(c[0], 6) for c in corners})
        ys = sorted({round(c[1], 6) for c in corners})
        zs = sorted({c[2] for c in corners})
        self.assertEqual(xs, [0.0, 4.0])
        self.assertEqual(ys, [-0.1, 0.1])
        self.assertEqual(zs, [1.0, 3.0])
        verts, faces = rooms.box_mesh(corners)
        self.assertEqual(len(verts), 8)
        self.assertEqual(len(faces), 6)

    def test_prism_faces_close_the_solid(self):
        verts, faces = rooms.prism(SQUARE, 0.0, 1.0)
        self.assertEqual(len(verts), 8)
        self.assertEqual(len(faces), 6)  # four sides, top and bottom
        edges = {}
        for f in faces:
            for i, j in zip(f, f[1:] + f[:1], strict=True):
                edges[(i, j)] = edges.get((i, j), 0) + 1
        for i, j in edges:  # every edge is used once in each direction: a closed, outward shell
            self.assertIn((j, i), edges)

    def test_a_repeated_item_steps_each_copy_and_keep_base_holds_the_bottom(self):
        item = {
            "ring": [(0, 0), (1, 0), (1, 1), (0, 1)],
            "z0": 0.0,
            "z1": 0.2,
            "repeat": {"count": 3, "step": [0.3, 0.0, 0.15]},
        }
        boxes = rooms.copies(item)
        self.assertEqual(len(boxes), 3)
        self.assertEqual(boxes[2][0][0], (0.6, 0))
        self.assertAlmostEqual(boxes[2][1], 0.3)
        self.assertAlmostEqual(boxes[2][2], 0.5)
        item["repeat"]["keep_base"] = True
        self.assertEqual([b[1] for b in rooms.copies(item)], [0.0, 0.0, 0.0])
        self.assertEqual(len(rooms.copies({"ring": SQUARE, "z0": 0, "z1": 1})), 1)

    def test_overlap_finds_a_shared_area(self):
        self.assertTrue(rooms.overlaps(SQUARE, [[(9, 9), (12, 9), (12, 12), (9, 12)]]))
        self.assertFalse(rooms.overlaps(SQUARE, [[(11, 0), (12, 0), (12, 1), (11, 1)]]))


def _floor(walls, keep=(), solids=(), z=0.0):
    return dict(
        name="T",
        floor=z,
        ceiling=z + 3.0,
        outline=SQUARE,
        inside=SQUARE,
        keep_out=[dict(name=f"k{i}", ring=r) for i, r in enumerate(keep)],
        walls=walls,
        slabs=[],
        blocks=[],
        solids=[dict(ring=r) for r in solids],
    )


class MetRuns(unittest.TestCase):
    def test_an_end_short_of_a_wall_is_carried_on_to_it(self):
        walls = [{"path": [(0, 5), (10, 5)]}, {"path": [(5, 0), (5, 4.6)]}]
        (_, short) = rooms.met_runs(_floor(walls))
        self.assertEqual(short["path"][-1], [5.0, 5.0])
        self.assertEqual(short["path"][0], [5.0, 0.0])  # already on the shell

    def test_an_end_short_of_the_shell_or_a_keep_out_meets_it(self):
        walls = [{"path": [(2, 9.5), (2, 3)]}, {"path": [(4, 2), (4, 6.6)]}]
        keep = [[(3, 7), (6, 7), (6, 9), (3, 9)]]
        a, b = rooms.met_runs(_floor(walls, keep))
        self.assertEqual(a["path"][0], [2.0, 10.0])
        self.assertEqual(b["path"][-1], [4.0, 7.0])

    def test_a_run_goes_on_to_the_shell_past_the_inner_line(self):
        square = lambda a, b: [[a, a], [b, a], [b, b], [a, b]]  # noqa: E731
        run = {"name": "w", "path": [[5, 5], [9.6, 5]], "thickness": 0.2}
        f = dict(floor=0.0, ceiling=3.0, inside=square(0, 9.7), walls=[run])
        self.assertAlmostEqual(rooms.met_runs(f)[0]["path"][1][0], 9.7)
        f["shell"] = square(0, 10)
        met = rooms.met_runs(f)[0]
        self.assertAlmostEqual(met["path"][1][0], 10)
        piece = rooms.run_pieces(met, 0.0, 3.0, [], rooms.shell(f))[0]
        self.assertAlmostEqual(piece["q"][0], 10)

    def test_a_passage_wider_than_a_door_stays_open(self):
        walls = [{"path": [(0, 5), (10, 5)]}, {"path": [(5, 0), (5, 4.0)]}]
        self.assertEqual(list(rooms.met_runs(_floor(walls))[1]["path"][-1]), [5, 4.0])

    def test_a_door_in_the_wall_ahead_is_passed_through_and_a_closed_run_kept(self):
        door = {"path": [(0, 5), (10, 5)], "openings": [{"at": (4.5, 5), "to": (5.5, 5)}]}
        room = {"path": [(1, 1), (3, 1), (3, 3), (1, 1)]}
        walls = [door, {"path": [(5, 0), (5, 4.6)]}, room]
        _, short, closed = rooms.met_runs(_floor(walls))
        self.assertEqual(list(short["path"][-1]), [5, 4.6])  # the next thing ahead is 5 m on
        self.assertIs(closed, room)


class Base(unittest.TestCase):
    def test_a_pier_has_a_base_round_it_whichever_way_its_ring_runs(self):
        """The dark base along a wall stopped where a pier stands before it."""
        ring = [(0, 0), (2, 0), (2, 1), (0, 1)]
        for r in (ring, ring[::-1]):
            base = rooms.pier_base(r, 0.015)
            xs, ys = [p[0] for p in base], [p[1] for p in base]
            for got, want in ((min(xs), -0.015), (max(xs), 2.015), (min(ys), -0.015)):
                self.assertAlmostEqual(got, want)


class Region(unittest.TestCase):
    def area(self, rings):
        return sum(geom.area(r) for r in rings)

    def test_a_hole_is_left_out_exactly(self):
        rings = rooms.region(SQUARE, [[(3, 3), (6, 3), (6, 6), (3, 6)]])
        self.assertAlmostEqual(self.area(rings), 91.0)
        self.assertTrue(all(geom.area(r) > 0 for r in rings))  # anticlockwise
        self.assertFalse(any(geom.inside(r, 4.5, 4.5) for r in rings))

    def test_within_keeps_only_the_shared_part_of_slanted_rings(self):
        tilted = [(5, -3), (13, 5), (5, 13), (-3, 5)]
        rings = rooms.region(SQUARE, within=[tilted])
        self.assertAlmostEqual(self.area(rings), 100.0 - 4 * 2.0)  # four 2x2/2 corners cut off
        for x, y in [(1, 5), (5, 5), (9.4, 5)]:
            self.assertEqual(sum(geom.inside(r, x, y) for r in rings), 1)


class Ceilings(unittest.TestCase):
    def test_a_void_is_open_to_the_ceiling_of_the_floor_above(self):
        low = _floor([], z=0.0)
        low["slabs"] = [dict(ring=SQUARE)]
        high = _floor([], keep=[[(0, 0), (2, 0), (2, 10), (0, 10)]], z=4.0)
        high["slabs"] = [dict(ring=[(4, 0), (10, 0), (10, 10), (4, 10)])]  # open over x < 4
        (f1, z1, r1), (f2, z2, r2) = rooms.ceilings([low, high])
        self.assertAlmostEqual(z1, 3.0 - rooms.CEILING_DROP)
        self.assertAlmostEqual(sum(geom.area(r) for r in r1), 60.0)  # under the slab only
        self.assertAlmostEqual(sum(geom.area(r) for r in r2), 80.0)  # all but the keep-out

    def test_a_slab_over_a_void_of_the_keep_out_gets_a_ceiling_under_it(self):
        low = _floor([], keep=[[(0, 0), (4, 0), (4, 10), (0, 10)]], z=0.0)
        high = _floor([], z=4.0)
        high["slabs"] = [
            dict(ring=SQUARE),
            dict(ring=[(2, 2), (6, 2), (6, 6), (2, 6)], ceiling_below=True),
        ]
        rings = rooms.ceilings([low, high])[0][2]
        self.assertAlmostEqual(
            sum(geom.area(r) for r in rings), 60.0 + 8.0
        )  # plus 2x4 in the keep-out
        self.assertTrue(any(geom.inside(r, 3, 3) for r in rings))
        self.assertFalse(any(geom.inside(r, 1, 1) for r in rings))

    def test_a_ceiling_goes_into_the_outer_wall(self):
        # it ended at the lining's line, a hand before the wall: from under it one saw the eaves
        f = dict(_floor([], z=0.0), inside=[(0.4, 0.4), (9.6, 0.4), (9.6, 9.6), (0.4, 9.6)])
        ((_f, _z, rings),) = rooms.ceilings([f])
        self.assertTrue(any(geom.inside(r, 0.3, 5) for r in rings))
        self.assertAlmostEqual(
            sum(geom.area(r) for r in rings), (9.2 + 2 * rooms.CEILING_IN) ** 2, places=3
        )
        for r in rings:
            for x, y in r:
                self.assertTrue(-1e-6 <= x <= 10 + 1e-6 and -1e-6 <= y <= 10 + 1e-6)

    def test_every_interior_floor_has_a_ceiling(self):
        for plan in sorted(SCRIPTED.glob("*/interior.json")):
            for f, z, rings in rooms.ceilings(layout.load(plan.parent).get("interiors", [])):
                self.assertTrue(rings, f["name"])
                self.assertLess(z, f["ceiling"])

    def test_no_room_looks_up_into_a_keep_out_of_the_floor_above(self):
        # a floor's ceiling stops at the floor above's keep-out, whose model has its own; where
        # this floor is not a keep-out itself and no slab of the floor above lies over it, nobody
        # builds that ceiling, and the room looked up to the roof (CCOM 1011A, #295 spot 9)
        step = 0.25
        for plan in sorted(SCRIPTED.glob("*/interior.json")):
            ce = rooms.ceilings(layout.load(plan.parent).get("interiors", []))
            for f, _z, rings in ce:
                above = [
                    (g, gr)
                    for g, _gz, gr in ce
                    if g["floor"] > f["floor"] + 0.5
                    and rooms.overlaps(g["outline"], [f["outline"]])
                ]
                upper_keep = [k["ring"] for g, _ in above for k in g.get("keep_out", [])]
                if not upper_keep:
                    continue
                keep = [k["ring"] for k in f.get("keep_out", [])]
                shell = f.get("inside") or f["outline"]
                x0, y0, x1, y1 = geom.bounds(shell)
                bare = 0
                for i in range(int((x1 - x0) / step)):
                    for j in range(int((y1 - y0) / step)):
                        x, y = x0 + (i + 0.637) * step, y0 + (j + 0.419) * step  # off the grid
                        if not geom.inside(shell, x, y) or any(geom.inside(k, x, y) for k in keep):
                            continue
                        if any(geom.inside(r, x, y) for r in rings):
                            continue
                        if any(geom.inside(r, x, y) for _g, gr in above for r in gr):
                            continue
                        bare += any(geom.inside(k, x, y) for k in upper_keep)
                self.assertLess(bare * step * step, 0.1, f"{plan.parent.name} {f['name']}")


class CcomPlan(unittest.TestCase):
    """The CCOM interior plan: nothing over the main model's own interior, nothing through the
    shell, every guess said."""

    @classmethod
    def setUpClass(cls):
        cls.lay = layout.load(SCRIPTED / "ccom")
        cls.floors = cls.lay["interiors"]

    def test_no_ring_crosses_itself(self):
        # a slab or item ring is extruded as it is: a ring that doubles back makes a folded mesh
        def side(p, q, r):
            return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])

        for f in self.floors:
            for item in f["slabs"] + f.get("items", []) + f["blocks"] + f["solids"]:
                r = item["ring"]
                n = len(r)
                for i in range(n):
                    a, b = r[i], r[(i + 1) % n]
                    for j in range(i + 2, n):
                        if i == 0 and j == n - 1:
                            continue
                        c, d = r[j], r[(j + 1) % n]
                        crossed = (
                            side(a, b, c) * side(a, b, d) < 0 and side(c, d, a) * side(c, d, b) < 0
                        )
                        self.assertFalse(crossed, f"{item['name']}: edges {i} and {j} cross")

    def test_there_are_two_floors_with_levels_from_the_main_model(self):
        self.assertEqual(len(self.floors), 2)
        for f in self.floors:
            self.assertLess(f["floor"], f["ceiling"])
            self.assertTrue(130 < f["floor"] < 150)
            self.assertIn("unverified", f)

    def test_nothing_is_built_in_a_keep_out_or_outside_the_shell(self):
        for f in self.floors:
            keep = [k["ring"] for k in f["keep_out"]]
            for run in f["walls"]:
                for p in rooms.run_pieces(run, f["floor"], f["ceiling"], keep, rooms.shell(f)):
                    mid = ((p["p"][0] + p["q"][0]) / 2, (p["p"][1] + p["q"][1]) / 2)
                    self.assertTrue(geom.inside(rooms.shell(f), *mid), run["name"])
                    self.assertFalse(any(geom.inside(k, *mid) for k in keep), run["name"])
            built = [b for b in f["blocks"] if not b.get("open")]  # an open block is only a place
            for item in built + f["solids"]:
                self.assertFalse(rooms.overlaps(item["ring"], keep), item["name"])
                for x, y in item["ring"]:
                    self.assertTrue(geom.inside(f["inside"], x, y), item["name"])
            # slabs reach the walls (the other sources' ground is taken out of the building), so
            # they only have to stay inside the outline; lobby items stand inside it too
            for item in f["slabs"] + f.get("items", []):
                for ring, _z0, _z1 in rooms.copies(item):
                    for x, y in ring:
                        self.assertTrue(geom.inside(f["outline"], x, y), item["name"])
            for item in f["slabs"]:  # `under`: keep-outs whose adopted objects stand on the slab
                rest = [k["ring"] for k in f["keep_out"] if k["name"] not in item.get("under", ())]
                self.assertFalse(rooms.overlaps(item["ring"], rest), item["name"])

    def test_every_object_says_its_source_and_what_is_a_guess(self):
        for f in self.floors:
            for group in ("walls", "slabs", "blocks", "solids", "items"):
                for item in f.get(group, []):
                    self.assertTrue(item["name"].endswith("_UNVERIFIED"), item["name"])
            for k in f["keep_out"]:
                self.assertTrue(k.get("why") and k.get("objects"), k["name"])

    def test_room_numbers_are_unique_and_inside_the_building(self):
        seen = set()
        for f in self.floors:
            for r in f["rooms"]:
                self.assertNotIn(r["number"], seen)
                seen.add(r["number"])
                self.assertTrue(math.isfinite(r["at"][0]) and math.isfinite(r["at"][1]))
                self.assertTrue(geom.inside(f["outline"], *r["at"]), r["number"])

    def test_room_labels_file_matches_the_plan(self):
        labels = rooms.labels(self.floors)
        self.assertEqual(len(labels), sum(len(f["rooms"]) for f in self.floors))
        for lab in labels:
            self.assertEqual(set(lab), {"name", "x", "y", "z", "floor", "unverified"})
        json.dumps(labels)  # plain data


if __name__ == "__main__":
    unittest.main()
