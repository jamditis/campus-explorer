"""The rooms behind doors (tools/town/rooms.py, bloomfield/rooms): each stands whole behind the
door that its building hangs, and is small. A walker can reach what lies on a bench or a ledge
outdoors; that the seat is there, tests/left-things.test.mjs checks in the published squares."""

import importlib.util
import json
import math
import re
import sys
import unittest
from pathlib import Path

HAS_LIBS = all(importlib.util.find_spec(n) for n in ("shapely", "matplotlib", "numpy"))
ROOT = Path(__file__).resolve().parents[2]
TOWN = ROOT / "tools" / "town"
if HAS_LIBS:
    sys.path[:0] = [str(TOWN), str(TOWN / "bloomfield")]
    import build
    import byhand
    import mesh
    import own
    import rooms
    from shapely import STRtree
    from shapely.geometry import LineString, MultiPoint, Point, Polygon
    from shapely.ops import unary_union

MOST = 60000  # triangles of a room


@unittest.skipUnless(HAS_LIBS, "needs shapely, numpy and matplotlib")
class Rooms(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        place = TOWN / "bloomfield"
        cls.where = build.read(place, "place")
        cls.p = build.Plan(build.read(place, "plan"), own)
        cls.hands = {k.__name__: k for k in byhand.modules(place)}
        cls.rooms = rooms.modules(place)

    def test_each_room_is_whole_and_small(self):
        for name, module in self.rooms.items():
            m, wrong = rooms.model(module.room(self.p), self.where)
            self.assertEqual(wrong, [], name)
            self.assertLess(m.triangles(), MOST, name)

    def test_what_moves_in_a_room_has_a_way_and_a_time(self):
        for name, module in self.rooms.items():
            m, _ = rooms.model(module.room(self.p), self.where)
            for own_ in {k[3] for k in m.parts if k[3]}:
                self.assertTrue(own_[0].startswith("MOVE_"), name)
                move = json.loads(own_[1])["move"]
                self.assertEqual(move["id"], module.KEY)
                self.assertGreater(move["seconds"], 0)

    def test_a_walker_can_stand_before_each_seat_and_reach_its_card(self):
        reach = (ROOT / "viewer" / "cards-math.js").read_text()
        reach = float(re.search(r"FOUND_AT = ([\d.]+)", reach)[1])
        for name, module in self.rooms.items():
            room = module.room(self.p)
            if not room.get("open"):
                continue
            (x, y), (a, b, ground) = room["stand"], room["door"]
            self.assertGreater(math.dist((x, y), (a, b)), 0.7, name)
            self.assertLess(
                math.dist((x, y, ground + 1.65), room["card"].at(0, 0, 0)), reach - 0.1, name
            )

    def test_the_ways_in_a_room_go_through_its_doors_to_every_named_room(self):
        for name, module in self.rooms.items():
            ways = module.room(self.p).get("ways")
            if not ways:
                continue
            spots, near = ways["points"], {ways["inside"]}
            for _ in spots:
                near |= {q for w in ways["walks"] if near & set(w) for q in w}
            self.assertEqual(set(ways["rooms"].values()) - near, set(), name)
            walks = [LineString([spots[a], spots[b]]) for a, b in ways["walks"]]
            walks.append(LineString([ways["street"], spots[ways["inside"]]]))
            for one in module.walls():
                path = [module.at(*q) for q in one["path"]]
                gaps = [
                    LineString([module.at(*o["at"]), module.at(*o["to"])]).buffer(0.05)
                    for o in one["openings"]
                    if not o.get("shut") and o.get("sill", 0) < 0.3
                ]
                solid = LineString(path).difference(unary_union(gaps))
                for walk in walks:
                    self.assertGreater(walk.distance(solid), 0.3, f"{name}: {walk} {path}")

    def test_nothing_stands_in_the_ways_of_a_room(self):
        for name, module in self.rooms.items():
            room = module.room(self.p)
            if not (ways := room.get("ways")):
                continue
            m, _ = rooms.model(room, self.where)
            low, high, things = room["floor"] + 0.35, room["floor"] + 1.7, []
            for pos, _, idx in m.parts.values():
                for i in range(0, len(idx), 3):
                    three = [pos[k] for k in idx[i : i + 3]]
                    z = [p[2] for p in three]
                    if max(z) > low and min(z) < high:
                        things.append(MultiPoint([p[:2] for p in three]).convex_hull)
            tree, spots = STRtree(things), ways["points"]
            for a, b in ways["walks"]:
                walk = LineString([spots[a], spots[b]])
                near = things[tree.nearest(walk)].distance(walk)
                self.assertGreater(near, 0.25, f"{name}: {a} to {b}")

    def test_the_building_hangs_the_rooms_door_where_the_room_says(self):
        for name, module in self.rooms.items():
            if module.room(self.p).get("open"):
                continue
            # the building is a module of hand/, or the one that the room names
            hand = getattr(module, "outside", None) or self.hands[f"hand_{name}"]
            m = mesh.Mesh(160.0)
            hand.build(m, self.p)
            doors = [(json.loads(k[3][1])["door"], v[0]) for k, v in m.parts.items() if k[3]]
            leaves = [pos for door, pos in doors if door["id"] == module.KEY]
            self.assertTrue(leaves, name)
            pts = [q for pos in leaves for q in pos]
            room = module.room(self.p)
            middle = [(min(q[i] for q in pts) + max(q[i] for q in pts)) / 2 for i in (0, 1)]
            self.assertLess(Point(middle).distance(Point(room["door"][:2])), 0.5, name)
            self.assertAlmostEqual(min(q[2] for q in pts), room["floor"], delta=0.1)
            body = next(b for b in self.p.d["buildings"] if b["id"] == hand.ID)["body"][0][0]
            if hasattr(hand, "RING"):  # its own walls, which the scan corrected
                body = [hand.at(*q) for q in hand.RING]
            self.assertTrue(Polygon(body).contains(Polygon(room["ring"])), name)


if __name__ == "__main__":
    unittest.main()
