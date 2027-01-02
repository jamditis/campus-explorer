"""The ground round Bloomfield's campus halls (tools/town/bloomfield/grounds.py)."""

import importlib.util
import json
import sys
import types
import unittest
from pathlib import Path

HAS_LIBS = all(importlib.util.find_spec(n) for n in ("shapely", "matplotlib", "numpy"))
TOWN = Path(__file__).resolve().parents[2] / "tools" / "town"
if HAS_LIBS:
    sys.path[:0] = [str(TOWN), str(TOWN / "bloomfield")]
    import build
    import grounds
    import mesh
    import own
    from shapely.geometry import Point, Polygon


@unittest.skipUnless(HAS_LIBS, "needs shapely, numpy and matplotlib")
class Grounds(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        d = json.loads((TOWN / "bloomfield" / "plan.json").read_text())
        d["box"] = [60, -300, 180, -120]
        cls.m, cls.p = mesh.Mesh(), build.Plan(d, own)
        build.ground(cls.m, cls.p, build.surfaces(cls.p), own.holes(), Polygon())

    def kind(self, x, y):
        for key, (pos, _, idx) in self.m.parts.items():
            for i in range(0, len(idx), 3):
                if Polygon([pos[k][:2] for k in idx[i : i + 3]]).contains(Point(x, y)):
                    return key[0]
        return None

    def test_brick_lies_flat_on_the_walk_before_talbott_hall(self):
        m = mesh.Mesh()
        grounds.build(m, self.p)
        ((pos, _, _),) = m.parts.values()
        up = [z - self.p.z(x, y) for x, y, z in pos]
        self.assertLess(max(up), 0.03)
        for x0, y0, x1, y1 in grounds.BRICKS:
            for x, y in ((x0, y0), (x1, y1)):
                self.assertTrue(any(abs(a - x) + abs(b - y) < 0.01 for a, b, _ in pos))

    def test_the_roadway_is_known_to_what_stands_on_it(self):
        roadway, under = self.p.sunk
        self.assertEqual(under, build.KERB)
        self.assertGreater(roadway.area, 100)

    def test_the_stone_of_a_kerb_is_level_with_what_lies_behind_it(self):
        roadway, _ = self.p.sunk
        stone = next(v for k, v in self.m.parts.items() if k[0] == own.GROUND["kerb"])
        tops = [q for q in stone[0] if roadway.distance(Point(q[:2])) > build.TOP / 2]
        self.assertGreater(len(tops), 50)
        for x, y, z in tops:
            self.assertAlmostEqual(z, self.p.top(x, y), 6)

    def test_walks_are_paved_and_shadows_are_lawn(self):
        look = build.GROUND | own.GROUND  # the town has a color of its own for walks
        pave, lawn = look["pave"], look["lawn"]
        for x, y in ((123.41, -150.3), (139.31, -279.7), (131.51, -287.3), (124.2, -289.8)):
            self.assertEqual(self.kind(x, y), pave, f"{x}, {y}")
        for x, y in ((130.1, -200.3), (143.1, -288.1), (136.2, -278.3)):
            self.assertEqual(self.kind(x, y), lawn, f"{x}, {y}")

    def test_drives_and_verges_come_from_the_survey(self):
        """The drives between the halls on the scan (dark and even), the lawn under the tree south
        of Talbott Hall, and Beach Street's walk behind its strip of lawn."""
        drives, lawns = (
            ((81.3, -140.2), (149.3, -162.2), (150.2, -193.3)),
            ((121.4, -204.2), (133.0, -205.0), (162.5, -215.3)),
        )
        for x, y in drives + lawns:
            want = "asphalt" if (x, y) in drives else "grass"
            self.assertEqual(self.kind(x, y)[0], want, f"{x}, {y}")

    def test_the_curb_is_whole_where_a_crossings_paint_touches_it(self):
        """A sliver between the paint and the curb, too thin for the net, once left a hole."""
        from shapely.geometry import box

        class Street(build.Plan):
            def shape(self, kind):
                own_ = {
                    "road": box(80, -200, 110, -190),
                    "white": Polygon(
                        [(90, -200), (90.1, -199.99), (90.2, -200)]
                        + [(91, -200), (91, -190), (90, -190)]
                    ),
                    "pave": box(80, -190, 110, -186).union(box(80, -204, 110, -200)),
                }
                return own_.get(kind, Polygon())

        plain = types.SimpleNamespace(plaza=Polygon)
        d = json.loads((TOWN / "bloomfield" / "plan.json").read_text())
        d["box"] = [80, -204, 110, -186]
        m = mesh.Mesh()
        p = Street(d, plain)
        build.ground(m, p, build.surfaces(p), Polygon(), Polygon())
        long = 0.0
        for key, (pos, _, _) in m.parts.items():
            if key[0] == build.GROUND["kerb"]:
                long += sum(abs(pos[i + 2][0] - pos[i][0]) for i in range(0, len(pos), 4))
        self.assertAlmostEqual(long, 60.0, 1)

    def test_ground_hangs_down_a_little_where_two_squares_meet(self):
        """Each square's file is rounded by itself, and the sky showed between two of them."""
        from shapely.geometry import box

        class Street(build.Plan):
            def shape(self, kind):
                return box(130, -200, 190, -190) if kind == "road" else Polygon()

        d = json.loads((TOWN / "bloomfield" / "plan.json").read_text())
        d["box"] = [130, -200, 190, -190]
        for square, sides in ((160, {0: {160.02}, 1: {159.98}}), (0, {})):
            m, p = mesh.Mesh(160), Street(d, types.SimpleNamespace(plaza=Polygon))
            build.ground(m, p, build.surfaces(p), Polygon(), Polygon(), square=square)
            hung = {}
            for key, (pos, _, _) in m.parts.items():
                for x, y, z in pos:
                    if key[0] == build.GROUND["road"] and z < p.z(x, y) - build.KERB - 0.1:
                        hung.setdefault(key[1], set()).add(round(x, 2))
            self.assertEqual(hung, sides)

    def test_an_edge_of_a_square_reaches_under_the_ground_beyond(self):
        """An eye right above the hair's breadth between two squares sees a face, and the walk's
        does not stand out of the kerb where the ground beyond is the roadway."""
        for low, reach in ((0.0, 0.02), (-0.15, -0.02)):
            m = mesh.Mesh()
            build.apron(m, (0, 0), (5, 0), lambda x, y: 0.0, build.GROUND["pave"], (1, 1),
                        lambda x, y, low=low: low)  # fmt: skip
            ((pos, _, idx),) = m.parts.values()
            self.assertEqual({round(-y, 3) for _, y, z in pos if z < 0}, {reach})
            for i in (0, 3):
                (x0, y0, _), (x1, y1, _), (x2, y2, _) = (pos[k] for k in idx[i : i + 3])
                up = (x1 - x0) * (y2 - y0) - (y1 - y0) * (x2 - x0)
                self.assertEqual(up > 0, low == 0)

    def test_doors_and_porches_of_houses_by_hand_are_known(self):
        """What stands round a house (props.py) looks for its door and porch, whoever drew it."""
        m, p = mesh.Mesh(), type("P", (), {"homes": [], "fronts": []})()
        way = [(0, 0), (5, 0), (2, 0)]
        a = type("H", (), {"row": {"id": "a"}, "doorway": way, "fronts": [[1]]})
        b = type("H", (), {"row": {"id": "b"}, "doorway": None, "fronts": []})
        m.houses += [a, b]
        build.enter(p, m.houses)
        build.enter(p, m.houses)  # a second time adds nothing
        self.assertEqual(p.homes, [("a", *way)])
        self.assertEqual(p.fronts, [[1]])


if __name__ == "__main__":
    unittest.main()
