"""The rooms behind doors (tools/town/rooms.py, bloomfield/rooms): each stands whole behind the
door that its building hangs, and is small. The benches with things on them: each is a real bench,
and a walker can reach what lies on it."""

import importlib.util
import json
import math
import re
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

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
    import sixcorners
    import station
    import towngreen
    from shapely.geometry import LineString, Point, Polygon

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

    def test_a_walker_can_stand_before_each_bench_and_reach_its_card(self):
        reach = (ROOT / "viewer" / "cards-math.js").read_text()
        reach = float(re.search(r"FOUND_AT = ([\d.]+)", reach)[1])
        ground = self.p.shape("pave").union(self.p.shape("lawn"))
        walls = [Polygon(r[0]) for b in self.p.d["buildings"] for r in b["body"]]
        f = station.Frame(None, station.ORIGIN, station.TURN)
        for name, module in self.rooms.items():
            room = module.room(self.p)
            if not room.get("open"):
                continue
            x, y = room["stand"]
            body = Point(x, y).buffer(0.3)
            if name == "station_bench":
                track = Polygon([f.back(*q.exterior.coords[k]) for q in (body,) for k in range(16)])
                self.assertTrue(Polygon(station.WEST).buffer(0).contains(track), name)
            else:
                self.assertTrue(ground.buffer(0.05).contains(body), name)
                self.assertTrue(all(w.distance(Point(x, y)) > 0.4 for w in walls), name)
            way = LineString([(x, y), room["door"][:2]])
            self.assertGreater(way.length, 0.7, name)
            eye = (x, y, room["door"][2] + 1.65)
            self.assertLess(math.dist(eye, room["card"].at(0, 0, 0)), reach - 0.1, name)

    def test_each_bench_stands_where_its_things_lie(self):
        put = []
        p = SimpleNamespace(props=SimpleNamespace(grow=lambda kind, *at: put.append((kind, *at))))
        f = station.Frame(None, station.ORIGIN, station.TURN)
        station.seats(f, p, -56.0, 64.0, 25, -16.2, -11.1)
        seats = [q[1:3] for q in put if q[0] == "bench"]
        seats += [towngreen.seat(*b)[0] for b in towngreen.BENCHES]
        seats += [q for q, _ in sixcorners.BENCHES]
        for name, module in self.rooms.items():
            room = module.room(self.p)
            if room.get("open"):
                near = min(math.dist(q, room["door"][:2]) for q in seats)
                self.assertLess(near, 0.05, name)

    def test_the_building_hangs_the_rooms_door_where_the_room_says(self):
        for name, module in self.rooms.items():
            if module.room(self.p).get("open"):
                continue
            hand, m = self.hands[f"hand_{name}"], mesh.Mesh(160.0)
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
            self.assertTrue(Polygon(body).contains(Polygon(room["ring"])), name)


if __name__ == "__main__":
    unittest.main()
