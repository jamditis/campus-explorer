"""The indoor graph builder (tools/places/build_indoor.py) on a small two-floor plan: walls with a
door, a stair and a lift core, rooms, and a cut entrance in the shell."""

import heapq
import json
import math
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "places"))

import build_indoor  # noqa: E402

RING = [[0, 0], [30, 0], [30, 12], [0, 12]]
# a wall across at x = 15 with a 1 m door at y 1.5..2.5; the stair and lift cores east of it
WALL = dict(name="T_wall", path=[[15, 0], [15, 12]], openings=[dict(at=[15, 1.5], to=[15, 2.5])])
CORES = [
    dict(
        name="T_stair",
        kind="stair",
        ring=[[25, 8], [28, 8], [28, 11], [25, 11]],
        z0=100.0,
        z1=107.0,
    ),
    dict(name="T_lift", kind="lift", ring=[[25, 1], [27, 1], [27, 3], [25, 3]], z0=100.0, z1=107.0),
]


def floor(level, z, rooms, blocks=(), slabs=()):
    return dict(
        name=f"T_F{level}", level=level, floor=z, ceiling=z + 3.0, unverified="test plan",
        outline=RING, keep_out=[], walls=[WALL], slabs=list(slabs), blocks=list(blocks), solids=[],
        rooms=[dict(number=n, at=at) for n, at in rooms],
    )  # fmt: skip


PLAN = dict(
    interiors=[
        floor(1, 100.0, [("101", [5, 10]), ("102", [20, 6])], CORES),
        floor(2, 104.0, [("201", [5, 6])], slabs=[dict(ring=RING, z0=103.7, z1=104.0)]),
    ]
)
# the entrance: a door cut in the east wall (door_index), so a walk to 101 passes the door in the
# inner wall
DOORS = [dict(id="t_main", building="t", at=(30.0, 6.0), z=100.0)]
PLACES = [dict(name="Test Hall", kind="building", x=15, z=-6, osm="way/7")]


def graph(b):
    n = len(b["nodes"]) // 3
    pts = [b["nodes"][3 * i : 3 * i + 3] for i in range(n)]
    adj = [[] for _ in range(n)]
    for a, c, k in b["edges"]:
        w = math.dist(pts[a][:2], pts[c][:2])
        adj[a].append((c, w, k))
        adj[c].append((a, w, k))
    return pts, adj


def walk(b, src, dst, no_stairs=False):
    """Shortest walked metres and the kinds of edges used, or (None, set())."""
    _pts, adj = graph(b)
    dist, kinds, q = {src: 0.0}, {src: set()}, [(0.0, src)]
    while q:
        d, u = heapq.heappop(q)
        if u == dst:
            return d, kinds[u]
        if d > dist[u]:
            continue
        for v, w, k in adj[u]:
            if no_stairs and k == build_indoor.STAIR:
                continue
            if d + w < dist.get(v, math.inf):
                dist[v], kinds[v] = d + w, kinds[u] | {k}
                heapq.heappush(q, (d + w, v))
    return None, set()


class Build(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.b = build_indoor.building("test", PLAN, DOORS, PLACES)

    def test_names_and_frame(self):
        b = self.b
        self.assertEqual(b["building"], "Test Hall")
        self.assertEqual(b["osm"], "way/7")
        self.assertEqual([lv["floor"] for lv in b["levels"]], [1, 2])
        pts, _ = graph(b)
        # viewer frame: z = -model y
        self.assertTrue(all(-12.5 <= p[1] <= 0.5 for p in pts))

    def test_entrance_is_cut_and_outside(self):
        (e,) = self.b["entrances"]
        self.assertTrue(e["cut"])
        self.assertAlmostEqual(e["x"], 30 + build_indoor.OUT, places=1)
        self.assertAlmostEqual(e["z"], -6, places=1)

    def test_every_room_is_reached_through_the_door(self):
        b = self.b
        e = b["entrances"][0]["node"]
        rooms = {r["name"]: r["node"] for r in b["rooms"]}
        self.assertEqual(set(rooms), {"101", "102", "201"})
        d, kinds = walk(b, e, rooms["101"])
        self.assertIsNotNone(d)
        # 101 lies behind the wall: the walk goes round by the door at y 2, not straight across
        pts, _ = graph(b)
        straight = math.dist(pts[e][:2], pts[rooms["101"]][:2])
        self.assertGreater(d, straight + 2)
        self.assertEqual(kinds, {build_indoor.WALK})

    def test_floor_two_by_stair_or_lift(self):
        b = self.b
        e = b["entrances"][0]["node"]
        room = next(r["node"] for r in b["rooms"] if r["name"] == "201")
        kinds = {k for *_, k in b["edges"]}
        self.assertEqual(kinds, {build_indoor.WALK, build_indoor.STAIR, build_indoor.LIFT})
        d, used = walk(b, e, room, no_stairs=True)
        self.assertIsNotNone(d)
        self.assertIn(build_indoor.LIFT, used)

    def test_no_walk_edge_crosses_the_wall_but_at_the_door(self):
        pts, _ = graph(self.b)
        for a, c, k in self.b["edges"]:
            if k != build_indoor.WALK:
                continue
            (x0, z0, _), (x1, z1, _) = pts[a], pts[c]
            if (x0 - 15) * (x1 - 15) < 0:
                t = (15 - x0) / (x1 - x0)
                y = -(z0 + (z1 - z0) * t)
                self.assertTrue(1.5 <= y <= 2.5, f"edge crosses the wall at y {y:.2f}")

    def test_floor_two_stands_on_its_slab_only(self):
        grid = build_indoor.Grid(RING)
        upper = dict(
            PLAN["interiors"][1],
            slabs=[dict(ring=[[0, 0], [15, 0], [15, 12], [0, 12]], z0=103.7, z1=104.0)],
        )
        mask = build_indoor.walkable(upper, grid, lowest=False)
        j, i = grid.cell(22, 6)
        self.assertFalse(mask[j * grid.nx + i])
        j, i = grid.cell(7, 6)
        self.assertTrue(mask[j * grid.nx + i])


class Landings(unittest.TestCase):
    def test_a_stair_is_met_at_the_landing_its_block_names(self):
        """Without one the nearest cell to the core's middle may lie behind the wall beside it."""
        plan = json.loads(json.dumps(PLAN))
        for f, at in zip(plan["interiors"], ([24.5, 8.6], [24.5, 10.4]), strict=True):
            f["blocks"] = [dict(CORES[0], landing=at)]
        b = build_indoor.building("t", plan, DOORS, PLACES)
        pts, _adj = graph(b)
        (ends,) = [e[:2] for e in b["edges"] if e[2] == build_indoor.STAIR]
        for i, at in zip(ends, ((24.5, 8.6), (24.5, 10.4)), strict=True):
            self.assertLess(math.dist((pts[i][0], -pts[i][1]), at), 0.3)


class Parts(unittest.TestCase):
    """A plan that is part of another area's building: its rooms lie on one graph with it."""

    def test_a_route_from_the_main_plan_s_door_leads_into_the_part(self):
        east = [[30, 0], [42, 0], [42, 12], [30, 12]]
        shut = dict(floor(1, 100.05, [("P1", [36, 9])]), outline=east, walls=[])
        plan = json.loads(json.dumps(PLAN))
        doors = [dict(id="t_west", building="t", at=(0.0, 6.0), z=100.0)]
        alone = build_indoor.building("t", plan, doors, PLACES)
        whole = build_indoor.building("t", plan, doors, PLACES, [shut])
        self.assertNotIn("P1", [r["name"] for r in alone["rooms"]])
        (room,) = [r for r in whole["rooms"] if r["name"] == "P1"]
        self.assertTrue(room["door"])
        pts, _adj = graph(whole)
        self.assertEqual(pts[room["node"]][2], 1)
        self.assertLess(walk(whole, whole["entrances"][0]["node"], room["node"])[0], 50)
        self.assertEqual(whole["levels"], alone["levels"])


class OpenDoors(unittest.TestCase):
    def test_a_route_goes_round_the_leaf_of_an_open_door(self):
        """The leaf is solid in the model: it hangs at (15, 1.5) and points to the west."""
        door = dict(WALL["openings"][0], leaf="left")
        f = dict(PLAN["interiors"][0], walls=[dict(WALL, openings=[door])], blocks=[])
        grid = build_indoor.Grid(RING)
        mask = build_indoor.walkable(f, grid, True)

        def free(x, y):
            j, i = grid.cell(x, y)
            return bool(mask[j * grid.nx + i])

        self.assertFalse(free(14.5, 1.5))
        self.assertTrue(free(14.5, 2.1), "the way through is shut")
        self.assertTrue(free(15.5, 1.5), "the leaf stands on the wrong side")


class DoorIndex(unittest.TestCase):
    def test_reads_the_door_index_beside_the_tiles(self):
        rec = dict(id="x_A", building="x", kind="swing", at=[1.0, 0.0, 100.0], facing=90.0)
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "doors").mkdir()
            (Path(d) / "doors" / "t.json").write_text(json.dumps(dict(doors=[rec])))
            (door,) = build_indoor.door_index(d)
        self.assertEqual(door, dict(id="x_A", building="x", at=(1.0, 0.0), z=100.0))


if __name__ == "__main__":
    unittest.main()
