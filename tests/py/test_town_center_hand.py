"""Buildings of Bloomfield's center made by hand (tools/town/bloomfield/hand): closed walls, and
the heights of the scan."""

import copy
import importlib.util
import json
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

HAS_LIBS = all(importlib.util.find_spec(n) for n in ("shapely", "matplotlib", "numpy"))
TOWN = Path(__file__).resolve().parents[2] / "tools" / "town"
if HAS_LIBS:
    sys.path[:0] = [str(TOWN), str(TOWN / "bloomfield")]
    import build
    import byhand
    import looks
    import mesh
    import own
    from shapely.geometry import Point, box
    from town_rays import slits, top_at


def made(name):
    return next(k for k in byhand.modules(TOWN / "bloomfield") if k.__name__ == f"hand_{name}")


@unittest.skipUnless(HAS_LIBS, "needs shapely, numpy and matplotlib")
class Center(unittest.TestCase):
    def closed(self, part, site, heights, tops):
        m = mesh.Mesh()
        part(m)
        at = site(m)
        self.assertEqual(slits(m, [at.z(h) for h in heights]), 0)
        for s, d, h in tops:
            self.assertAlmostEqual(top_at(m, *at.at(s, d)), at.z(h), delta=0.3)

    def test_a_part_of_the_town_builds_with_any_one_of_a_modules_buildings(self):
        folder = TOWN / "bloomfield"
        d, table = json.loads((folder / "plan.json").read_text()), looks.table(folder)
        rows, plan = {b["id"]: b for b in d["buildings"]}, build.Plan(d, own)
        for module in byhand.modules(folder):
            ids = sorted(byhand.ids(module))
            for key in ids if len(ids) > 1 else ():
                if key in rows:
                    row = looks.shaped(copy.deepcopy(rows[key]), table.get(key))
                    p = copy.copy(plan)
                    p.d = d | {"buildings": [row], "trees": list(d["trees"])}
                    with self.subTest(module.__name__, id=key):
                        module.build(mesh.Mesh(), p)

    def test_what_a_module_calls_unverified_is_marked_in_the_model(self):
        folder = TOWN / "bloomfield"
        d, table = json.loads((folder / "plan.json").read_text()), looks.table(folder)
        years = json.loads((folder / "years.json").read_text())
        d["buildings"] = [looks.shaped(b, table.get(b["id"]), years.get(b["id"]))
                          for b in d["buildings"]]  # fmt: skip
        plan = build.Plan(d, own)
        for module in byhand.modules(folder):
            if "UNVERIFIED" in (module.__doc__ or ""):
                m = mesh.Mesh()
                p = copy.copy(plan)
                p.d = d | {"trees": list(d["trees"])}
                module.build(m, p)
                with self.subTest(module.__name__):
                    self.assertTrue(any(key[4] for key in m.parts))

    def test_the_ground_goes_on_where_a_module_draws_nothing(self):
        def drawn(m, _p):
            m.poly([(0, 0, 9), (10, 0, 9), (10, 6, 9), (0, 6, 9)], ("roof", "r", "#808080"))
            m.poly([(0, 6, 9), (0, 8, 9), (10, 8, 9), (10, 6, 9)], ("roof", "r", "#808080"))  # seen
            # from below only: from above one looks through it

        fake = SimpleNamespace(footprint=lambda: box(0, 0, 10, 10), build=drawn)
        got = build.uncovered([fake, SimpleNamespace(build=drawn)], SimpleNamespace(trees=[1]))
        self.assertAlmostEqual(got.area, 40, delta=2)
        self.assertTrue(got.covers(box(1, 6.5, 9, 9.5)))

    def test_park_place(self):
        c = made("parkplace")
        self.closed(c.flats, c.flats_site, (3.0, 7.5, 12.0, 15.9), [(5.0, 5.0, 15.4)])
        self.closed(c.house, c.house_site, (2.5, 6.0, 8.5, 10.6, 12.0), [(5.0, 6.0, 12.15)])

    def test_the_parish_schools(self):
        c = made("parish")
        self.closed(c.hall, c.hall_site, (1.0, 5.0, 11.0, 14.0), [(6.68, 15.0, 15.3)])
        self.closed(c.school, c.school_site, (2.0, 6.0, 9.0, 11.2, 14.0), [(9.93, 14.0, 16.7)])

    def test_the_manse_and_the_parish_house(self):
        c = made("manse")  # heights in feet
        self.closed(
            c.manse, c.manse_site, (2, 6, 9, 14, 18, 22, 26, 29, 33, 36), [(22, 15.17, 37.1)]
        )
        self.closed(c.parish, c.parish_site, (2, 6, 10, 13, 15, 17, 20, 24, 28), [])

    def test_the_words_before_the_central_school_lie_on_its_drive(self):
        c, m = made("ridgewoodschools_s"), mesh.Mesh()
        d = json.loads((TOWN / "bloomfield" / "plan.json").read_text())
        p = build.Plan(d, own)
        c.drive_words(c.Site(m, p, c.C_AT, c.C_TURN, c.C_LOW, "#c06a45", c.BRICK2))
        drive = p.shape("yard")
        ((pos, _, _),) = [v for k, v in m.parts.items() if k[0] == looks.paint("#d9b43a")]
        self.assertGreater(len(pos), 100)
        self.assertEqual([q for q in pos if not drive.covers(Point(q[:2]))], [])


if __name__ == "__main__":
    unittest.main()
