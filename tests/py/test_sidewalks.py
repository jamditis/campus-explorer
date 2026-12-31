"""The walks that tools/places/sidewalks.py adds beside a town's streets (stdlib only)."""

import json
import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/places"))
import sidewalks as sw  # noqa: E402


def paved(x, z):
    """Walks 4 to 6 m from the middle of two streets that cross at the origin."""
    return (4 <= abs(x) <= 6 and abs(z) >= 4) or (4 <= abs(z) <= 6 and abs(x) >= 4)


def reach(edges, start, skip=0):
    seen, todo = {start}, [start]
    while todo:
        n = todo.pop()
        for a, b, flags, _g in edges:
            if n in (a, b) and not flags & skip:
                m = b if n == a else a
                if m not in seen:
                    seen.add(m)
                    todo.append(m)
    return seen


class Sidewalks(unittest.TestCase):
    def cross(self, more=(), flags=sw.STREET):
        nodes = [(0, 0), (60, 0), (-60, 0), (0, 60), (0, -60), *more]
        edges = [[0, i, flags, 0] for i in range(1, 5)]
        return nodes, edges

    def test_a_crossroads_gets_four_corners_and_four_crossings(self):
        nodes, edges = self.cross()
        sw.add_sidewalks(nodes, edges, paved)
        walks = [e for e in edges if not e[2] & sw.STREET]
        crossings = [e for e in walks if e[2] & sw.CROSSING]
        self.assertEqual(len(crossings), 4)
        for a, b, flags, _g in walks:
            if not flags & sw.CROSSING and math.dist(nodes[a], nodes[b]) > 15:
                for x, z in (nodes[a], nodes[b]):
                    self.assertAlmostEqual(min(abs(x), abs(z)), 5, delta=0.6)
        self.assertTrue(all(e[2] & sw.BESIDE for e in edges[:4]))
        # from one walk to every other without a step along the roadway
        start = walks[0][0]
        ends = {n for e in walks for n in e[:2]}
        self.assertLessEqual(ends, reach(edges, start, sw.STREET))

    def test_a_street_with_no_paving_stays_as_it_is(self):
        nodes, edges = self.cross()
        sw.add_sidewalks(nodes, edges, lambda x, z: False)
        self.assertEqual(edges, [[0, i, sw.STREET, 0] for i in range(1, 5)])

    def test_a_driveway_gets_no_walks_and_joins_the_one_it_cuts(self):
        nodes = [(0, 0), (60, 0), (-60, 0), (0, 40)]
        edges = [[0, 1, 4, 0], [0, 2, 4, 0], [0, 3, 4 | sw.SERVICE, 0]]
        sw.add_sidewalks(nodes, edges, lambda x, z: 4 <= abs(z) <= 6)
        self.assertFalse([e for e in edges if e[2] & sw.CROSSING])
        self.assertIn(3, reach(edges, 1))
        side = next(n for n, (_x, z) in enumerate(nodes) if n > 3 and z > 4)
        self.assertIn(3, reach([e for e in edges if not e[2] & sw.BESIDE], side))

    def test_a_mapped_walk_is_not_made_twice(self):
        nodes = [(0, 0), (60, 0), (0, 5), (60, 5)]
        edges = [[0, 1, 4, 0], [2, 3, 0, 0]]
        sw.add_sidewalks(nodes, edges, lambda x, z: 4 <= z <= 6)
        long = [e for e in edges if math.dist(nodes[e[0]], nodes[e[1]]) > 30]
        self.assertEqual(len(long), 2)

    def test_the_grid_reads_a_ring_with_a_hole(self):
        square = [[0, 0], [10, 0], [10, 10], [0, 10]]
        hole = [[4, 4], [6, 4], [6, 6], [4, 6]]
        at = sw.Paving([[square, hole]], [-5, -5, 15, 15], lambda x, z: (x, -z)).at
        self.assertTrue(at(2, -2))
        self.assertFalse(at(5, -5))
        self.assertFalse(at(12, -2))
        self.assertFalse(at(200, 0))


class Bloomfield(unittest.TestCase):
    """The committed file: almost all of it hangs together, and its walks are most of the way."""

    def test_the_network_hangs_together(self):
        got = json.loads((ROOT / "viewer/bloomfield-paths.json").read_text())
        flat, edges = got["nodes"], got["edges"]
        near = {}
        for a, b, _f, _g in edges:
            near.setdefault(a, []).append(b)
            near.setdefault(b, []).append(a)
        seen, todo = {edges[0][0]}, [edges[0][0]]
        while todo:
            for m in near[todo.pop()]:
                if m not in seen:
                    seen.add(m)
                    todo.append(m)

        def length(e):
            (a, b) = e[:2]
            return math.dist(flat[2 * a : 2 * a + 2], flat[2 * b : 2 * b + 2])

        whole = sum(map(length, edges))
        self.assertGreater(sum(length(e) for e in edges if e[0] in seen) / whole, 0.99)
        reached = {e["osm"] for e in got["entrances"] if e["node"] in seen}
        listed = json.loads((ROOT / "viewer/bloomfield.json").read_text())["places"]
        self.assertEqual({p["osm"] for p in listed if "osm" in p} - reached, set())


if __name__ == "__main__":
    unittest.main()
