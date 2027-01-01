"""Seibert Hall, Knox Hall and the college's other old houses: those of Fremont, Liberty and
Oakland Streets by their numbers, and the college's wooden houses (seibert.py, knox.py,
park1.py, park23.py, austin.py, austin12.py, austin21.py, austin25.py, voorhees.py, jarvie.py,
richards.py, franklin41.py, oakland61.py, oakland68.py, oakland73.py, oakland74.py)."""

import importlib.util
import json
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace as Part

HAS_LIBS = all(importlib.util.find_spec(n) for n in ("shapely", "matplotlib", "numpy"))
TOWN = Path(__file__).resolve().parents[2] / "tools" / "town"
if HAS_LIBS:
    sys.path[:0] = [str(TOWN), str(TOWN / "bloomfield"),
                    str(TOWN / "bloomfield" / "hand"), str(Path(__file__).parent)]  # fmt: skip
    import austin
    import austin12
    import austin21
    import austin25
    import franklin41
    import fremont53
    import fremont59
    import fremont61
    import jarvie
    import knox
    import liberty185
    import liberty229
    import mesh
    import oakland61
    import oakland68
    import oakland73
    import oakland74
    import park1
    import park23
    import richards
    import seibert
    import voorhees
    from shapely.geometry import Point, Polygon
    from town_rays import seen_into, top_at

    def on(module, *places):
        return [(*module.frame().at(e, n), z) for e, n, z in places]

    # hall: (module, places and heights of the roof, heights of the level rays)
    HALLS = {
        "Seibert Hall": (seibert, [(68.3, -143.0, 55.55), (66.0, -153.0, 55.55)],
                         (40.6, 43.4, 47.0, 49.6, 53.0)),
        "Knox Hall": (knox, [(73.0, -178.0, 53.2), (74.0, -170.8, 46.0), (83.5, -186.0, 45.55)],
                      (40.6, 43.0, 47.0, 49.6, 52.0)),
        "1 Park Place": (park1, [(89.5, -93.3, 51.7), (99.0, -97.0, 44.8)],
                         (43.0, 46.2, 49.3)),
        "23 Park Place": (park23, on(park23,
                (6.5, 3.0, 52.2), (8.0, 34.0, 51.86), (22.0, 30.0, 47.72), (12.0, 24.6, 51.16),
                (6.0, 14.0, 50.4), (10.0, 18.0, 50.9), (3.0, 38.2, 44.68),
            ), (42.6, 45.5, 47.2)),
        "Voorhees Hall": (voorhees, on(voorhees, (5.3, 1.5, 49.25), (2.0, 5.85, 49.2),
                                       (10.2, 8.6, 50.3), (13.0, 2.9, 47.95), (6.0, 12.4, 44.0)),
                          (41.9, 45.0, 47.2)),
        "Jarvie Hall": (jarvie, on(jarvie, (5.3, 8.0, 50.1), (2.0, 12.2, 48.7), (12.0, 10.0, 49.85),
                                   (5.0, 1.5, 43.35), (14.0, 14.0, 43.8)), (41.9, 45.0, 48.3)),
        "Richards Hall": (richards, on(richards, (8.0, 7.95, 51.0), (6.0, 3.0, 50.8),
                                       (14.0, 5.35, 49.6), (18.0, 4.55, 45.95)),
                          (42.2, 45.6, 48.0)),
        "19 Austin Place": (Part(ID=austin.GREEN, building=austin.house19,
                                 footprint=austin.footprint), [(201.0, -231.8, 50.45)],
                            (42.2, 45.0, 47.0)),
        "23 Austin Place": (Part(ID=austin.BLUE, building=austin.house23,
                                 footprint=austin.footprint), [(192.9, -194.7, 51.2)],
                            (42.0, 45.0, 48.4)),
        "25 Austin Place": (austin25, on(austin25, (8.45, 2.0, 53.6), (3.0, 4.2, 52.95),
                                         (12.0, 6.45, 52.8)), (42.0, 45.4, 47.0)),
        "21 Austin Place": (austin21, on(austin21, (5.0, 5.4, 52.1), (5.0, 12.0, 45.73),
                                         (6.6, 8.0, 51.35)), (42.0, 44.9, 47.5)),
        "229 Liberty Street": (liberty229, on(liberty229, (9.0, 5.0, 50.4), (5.0, 10.0, 48.15),
                                              (2.0, 2.9, 44.17)), (42.0, 45.3, 46.5)),
        "185 Liberty Street": (liberty185, on(liberty185, (13.85, 5.0, 53.25), (4.0, 6.0, 43.75),
                                              (10.3, 10.7, 52.4)), (41.0, 42.7, 45.5, 48.2)),
        "59 Fremont Street": (fremont59, on(fremont59, (4.0, 5.35, 53.05), (8.05, 1.0, 51.5)),
                              (42.4, 45.5, 48.2)),
        "53 Fremont Street": (fremont53, on(fremont53, (7.3, 6.0, 51.9), (4.0, 4.15, 50.9),
                                            (13.0, 7.0, 49.95)), (42.4, 45.5, 47.2)),
        "61 Fremont Street": (fremont61, on(fremont61, (7.65, 5.0, 52.05), (4.0, 6.5, 51.0)),
                              (42.0, 45.4, 46.6)),
        "73 Oakland Avenue": (oakland73, on(oakland73, (5.0, 4.05, 50.15), (10.9, 8.0, 50.1)),
                              (41.9, 45.6, 47.4)),
        "74 Oakland Avenue": (oakland74, on(oakland74, (3.5, 6.4, 50.5), (7.4, 1.0, 50.6),
                                            (12.0, 5.0, 47.4)), (42.2, 45.9, 48.0)),
        "68 Oakland Avenue": (oakland68, on(oakland68, (6.5, 4.6, 51.3), (13.0, 8.05, 49.95),
                                            (13.0, 3.0, 44.05)), (42.3, 45.6, 46.9)),
        "61 Oakland Avenue": (oakland61, on(oakland61, (5.0, 4.0, 48.0), (12.0, 4.95, 45.9),
                                            (12.0, 1.5, 43.05)), (41.7, 43.4, 45.5)),
        "Franklin Street Residence Hall": (franklin41, [(25.0, -190.2, 53.35), (30.1, -190.2, 55.4),
                (24.0, -205.0, 53.25), (30.0, -243.0, 50.4)], (41.0, 45.5, 49.0, 52.9)),
        "12 Austin Place": (austin12, on(austin12, (3.0, 4.3, 50.3), (7.0, 1.5, 50.1)),
                            (41.95, 44.6, 45.9)),
    }  # fmt: skip


@unittest.skipUnless(HAS_LIBS, "needs shapely, numpy and matplotlib")
class OldHalls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = {name: mesh.Mesh() for name in HALLS}
        for name, (module, _, _) in HALLS.items():
            module.building(cls.m[name], lambda x, y: 40.2)

    def test_they_stand_where_the_map_has_them(self):
        plan = json.loads((TOWN / "bloomfield" / "plan.json").read_text())
        for name, (module, _, _) in HALLS.items():
            row = next(b for b in plan["buildings"] if b["id"] == module.ID)
            shape = Polygon(row["body"][0][0])
            # the map has the eaves, or the open corners beside the porches, of these in its outline
            # and the open walk of the residence hall, which stands up to 2 m off the map's outline
            loose = ("Voorhees", "Richards", "25 Austin", "229", "59 Fr", "53 Fr", "61 Fr", "68",
                     "Franklin")  # fmt: skip
            share = 0.86 if name.startswith(loose) else 0.93
            part = shape.intersection(module.footprint()).area
            self.assertGreater(part, share * shape.area, name)

    def test_their_roofs_are_at_the_height_of_the_scan(self):
        for name, (_, places, _) in HALLS.items():
            for x, y, z in places:
                self.assertAlmostEqual(top_at(self.m[name], x, y), z, delta=0.15, msg=name)

    def test_nothing_stands_far_from_them(self):
        for name, (module, _, _) in HALLS.items():
            reach = 2.7 if name[:2] == "19" or "Seibert" in name else 1.7  # an iron stair, a rail
            reach = 4.2 if "Franklin" in name else reach  # over its open walks
            reach = 3.9 if name == "1 Park Place" else reach  # its stair and ramp
            near = module.footprint().buffer(reach, join_style="mitre")
            points = [p for pos, _, _ in self.m[name].parts.values() for p in pos]
            self.assertEqual([p for p in points if not near.contains(Point(p[:2]))], [], name)

    def test_no_wall_is_missing_on_any_side(self):
        for name, (module, _, heights) in HALLS.items():
            # the squared stones lie 2 cm before the wall that is to be closed
            stones = getattr(module, "STONES", [])
            parts = {k: v for k, v in self.m[name].parts.items() if k[0] not in stones}
            self.assertEqual(seen_into(Part(parts=parts), heights), [], name)

    def test_what_no_photograph_shows_is_marked(self):
        for m in self.m.values():
            self.assertEqual({key[4] for key in m.parts}, {True, False})


if __name__ == "__main__":
    unittest.main()
