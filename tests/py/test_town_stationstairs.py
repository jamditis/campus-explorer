"""The ends of Bloomfield station's platforms (tools/town/bloomfield/stationstairs.py): what stands
there lets a walker down the stairs, and not past them onto the railway."""

import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

TOWN = Path(__file__).resolve().parents[2] / "tools/town"
sys.path[:0] = [str(TOWN), str(TOWN / "bloomfield")]

import mesh  # noqa: E402
import numpy as np  # noqa: E402
import station  # noqa: E402
import stationstairs as ss  # noqa: E402
from frame import Frame  # noqa: E402
from hanging import cut  # noqa: E402
from shapely.geometry import Polygon  # noqa: E402

BODY, LOW, HIGH = 0.6, 0.8, 1.45  # how wide a walker is, and the heights at which a wall stops one


def drawn(build):
    """All triangles of `build(frame, plan)` in the station's frame, over flat ground."""
    m = mesh.Mesh()
    f = Frame(m, station.ORIGIN, station.TURN)
    build(f, SimpleNamespace(z=lambda x, y: 36.9))
    t = np.concatenate([np.asarray(pos, float)[np.asarray(idx, int).reshape(-1, 3)]
                        for pos, _, idx in m.parts.values() if len(idx)])  # fmt: skip
    return np.concatenate([np.stack(f.back(t[:, :, 0], t[:, :, 1]), 2), t[:, :, 2:]], 2)


def free(t, at, v0, v1):
    """The ways between v0 and v1 that no face closes at a walker's height, in one of the planes
    across the track at the places `at`."""
    spans = []
    for s in at:
        a, b = cut(t, np.array([s, 0.0]), np.array([1.0, 0.0]), np.array([0.0, 1.0]))
        v, z = np.stack([a[:, 0], b[:, 0]], 1), np.stack([a[:, 1], b[:, 1]], 1) - ss.FLOOR
        hit = (z.max(1) > LOW) & (z.min(1) < HIGH)
        spans += list(zip(v[hit].min(1), v[hit].max(1), strict=True))
    now, out = v0, []
    for a, b in sorted(spans):
        if now < a and now < v1:
            out.append((now, min(a, v1)))
        now = max(now, b)
    return [*out, (now, v1)] if now < v1 else out


class StationStairs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t = drawn(ss.build)

    def test_the_only_way_on_at_a_platforms_end_is_its_stair(self):
        for q, ring in ((ss.NW, station.WEST), (ss.NE, station.EAST), (ss.SW, station.WEST),
                        (ss.SE, station.EAST)):  # fmt: skip
            end = [v for s, v in ring if abs(s - q.head) < 0.05]
            t, at = self.t, (q.head - 0.25 * q.way, q.head + 0.45 * q.way)
            if q is ss.NE:  # its pier belongs to the bridge
                v = ss.spot(q, 0.45, 0.0)[1]
                a, b, c, d = ((-90, v - 1, 43.5), (-80, v - 1, 43.5), (-80, v, 43.5),
                              (-90, v, 43.5))  # fmt: skip
                pier = [[a, b, c], [a, c, d]]
                t = np.concatenate([t, pier])
            ways = [w for w in free(t, at, min(end), max(end)) if w[1] - w[0] > BODY]
            self.assertEqual(len(ways), 1, (q.head, ways))
            self.assertAlmostEqual(ways[0][1] - ways[0][0], q.wide, delta=0.3)

    def test_each_step_is_one_that_a_walker_climbs(self):
        for q in ss.ALL:
            for t0, z0, t1, z1 in ss.flights(q, 36.9):
                n = round((z0 - z1) / ss.RISE)
                self.assertLess((z0 - z1) / n, 0.2)
                self.assertGreater((t1 - t0) / n, 0.22)

    def test_the_platforms_leave_no_hole_beside_the_house(self):
        house = Polygon([(a, b) for a in station.SHELTER[:2] for b in station.SHELTER[2:]])
        rest = Polygon([(0, -16.9), (26, -16.9), (26, -15), (0, -15)])
        rest = rest.difference(house.convex_hull).difference(Polygon(station.WEST).buffer(1e-6))
        self.assertLess(rest.area, 0.01)


if __name__ == "__main__":
    unittest.main()
