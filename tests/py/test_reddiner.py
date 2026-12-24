"""The Red Hawk Diner of Montclair State University: what two photographs with solved cameras and
the laser scan say, checked on the finished faces, and that every part is a closed solid."""

import json
import sys
import unittest
from pathlib import Path

SCRIPTED = Path(__file__).resolve().parents[2] / "blender" / "scripted"
sys.path[:0] = [str(Path(__file__).parent), str(SCRIPTED)]

from facade import unseen  # noqa: E402
from reddiner import band, body, court, entrance, materials, roof, sign, steps  # noqa: E402
from solids import bounds, faces_of, height, islands, loose, shared_planes, volume  # noqa: E402

FOLDER = SCRIPTED / "reddiner"
MODULES = {
    "body": body,
    "band": band,
    "entrance": entrance,
    "sign": sign,
    "steps": steps,
    "roof": roof,
    "court": court,
}
PLANS = {n: json.loads((FOLDER / f"{n}.json").read_text())["buildings"][0] for n in MODULES}
ALL = {(n, label): (a, b) for n, m in MODULES.items() for label, a, b in m.parts(PLANS[n])}
INFERRED = {
    ("body", "_west_windows_UNVERIFIED"),
    ("body", "_north_wall_UNVERIFIED"),
    ("entrance", "_east_door_UNVERIFIED"),
    ("steps", "_east_platform_UNVERIFIED"),
    ("court", "_tables_UNVERIFIED"),
}


def of(name, label, *keys):
    return faces_of(ALL[name, label][0], *keys)


class Solids(unittest.TestCase):
    def test_every_part_closes(self):
        for key, (made, _) in ALL.items():
            with self.subTest(key):
                self.assertEqual(loose(faces_of(made))[:3], [])

    def test_every_solid_looks_out(self):
        for key, (made, _) in ALL.items():
            for piece in islands(faces_of(made)):
                near = bounds(piece)
                with self.subTest((key, near)):
                    self.assertGreater(volume(piece, tuple(b[0] for b in near)), 0)

    def test_no_two_faces_in_view_share_a_plane(self):
        faces = [f for made, _ in ALL.values() for f in faces_of(made)]
        self.assertEqual(shared_planes(faces, faces)[:6], [])

    def test_the_materials_are_those_in_use(self):
        used = {k.split()[-1] for made, _ in ALL.values() for k, faces in made if faces}
        used |= {rod[0] for _, rods in ALL.values() for rod in rods}
        self.assertEqual(used, set(materials.MATERIALS))

    def test_the_names_are_short_enough_for_blender(self):
        for name, label in ALL:
            self.assertLessEqual(len(f"SW_Red_Hawk_Diner_{name}{label}"), 63)

    def test_the_diner_stays_light(self):
        rods = sum(20 for _, r in ALL.values() for _ in r)
        faces = sum(len(f) - 2 for made, _ in ALL.values() for f in faces_of(made))
        self.assertLess(faces + rods, 60000)

    def test_what_no_photograph_shows_says_so_in_its_name(self):
        self.assertEqual({key for key in ALL if key[1].endswith("_UNVERIFIED")}, INFERRED)

    def test_each_unseen_zone_becomes_an_object_that_says_so(self):
        for name, module in MODULES.items():
            parts, zones = module.parts(PLANS[name]), PLANS[name].get("unseen", [])
            apart = unseen.apart(parts, zones)
            with self.subTest(name):
                labels = {label for label, _, _ in apart}
                self.assertLessEqual({f"_{z['name']}_UNVERIFIED" for z in zones}, labels)
                self.assertEqual(len(labels), len(apart))
                for label in labels:
                    self.assertLessEqual(len(f"SW_Red_Hawk_Diner_{name}{label}"), 63)
                before, after = (
                    sorted(str(f) for _, pieces, rods in p for f in [*faces_of(pieces), *rods])
                    for p in (parts, apart)
                )
                self.assertEqual(before, after)


class Body(unittest.TestCase):
    def test_the_red_stripes_run_at_the_heights_of_the_photographs(self):
        low = [bounds(p)[2] for p in islands(of("body", "", "enamel"))]
        self.assertEqual(
            sorted({(round(a, 2), round(b, 2)) for a, b in low}),
            [(141.11, 141.28), (141.54, 141.71), (141.98, 142.1)],
        )

    def test_the_stripes_leave_the_two_doors_free(self):
        for f in of("body", "", "enamel", "chrome"):
            s, u, _ = bounds([f])
            if u[1] - u[0] > 0.1 and s[1] - s[0] < 0.2 and u[1] < 0:
                self.assertFalse(u[0] < -1.0 < u[1])

    def test_windows_and_pilasters_take_turns(self):
        w = PLANS["body"]["windows"]
        spans = sorted([p[:2] for p in w["panes"] + w["round"]] + [p[:2] for p in w["fluted"]])
        for (_, b), (c, _) in zip(spans, spans[1:], strict=False):
            self.assertGreaterEqual(c, b)
        self.assertEqual(len(w["panes"]), 8)
        self.assertEqual(len(w["round"]), 4)

    def test_walls_end_under_the_lowest_ground(self):
        self.assertLessEqual(bounds(of("body", "", "concrete"))[2][0], 139.9)


class Band(unittest.TestCase):
    def test_the_barrel(self):
        faces = of("band", "")
        self.assertAlmostEqual(height(faces, 8.0, 1.34), 145.445, delta=0.04)
        self.assertAlmostEqual(height(faces, 1.75, 5.0), 145.445, delta=0.05)
        red = bounds(of("band", "", "enamel"))
        self.assertAlmostEqual(red[2][0], 143.62, delta=0.02)
        self.assertAlmostEqual(red[0][1], 29.74, delta=0.03)

    def test_the_barrel_leaves_the_tower_free(self):
        for f in of("band", "", "enamel"):
            s, _, _ = bounds([f])
            self.assertFalse(s[0] < 16.0 and s[1] > 18.0)

    def test_the_frieze_runs_round_the_canopy(self):
        s, u, z = bounds(of("band", "", "blue"))
        self.assertAlmostEqual(u[0], -2.53, delta=0.03)
        self.assertAlmostEqual(z[0], 143.89, delta=0.02)
        self.assertGreater(s[1], 29.9)

    def test_eleven_ribs(self):
        self.assertEqual(len(PLANS["band"]["ribs"]), 11)


class Entrance(unittest.TestCase):
    def test_the_tower(self):
        s, u, z = bounds(of("entrance", "", "enamel"))
        self.assertAlmostEqual(s[0], 15.46, delta=0.03)
        self.assertAlmostEqual(s[1], 18.42, delta=0.03)
        self.assertAlmostEqual(u[0], -2.28, delta=0.03)
        self.assertAlmostEqual(z[1], 145.29, delta=0.02)
        self.assertAlmostEqual(bounds(of("entrance", ""))[2][1], 145.53, delta=0.02)

    def test_the_canopy_roof(self):
        self.assertAlmostEqual(height(of("entrance", ""), 14.4, -1.2), 143.9, delta=0.02)

    def test_the_two_doors_stand_at_the_landings(self):
        for label in ("_west_door", "_east_door_UNVERIFIED"):
            _, u, z = bounds(of("entrance", label, "steel"))
            self.assertAlmostEqual(z[0], 141.23, delta=0.03)
            self.assertAlmostEqual(z[1], 143.38, delta=0.02)
            self.assertAlmostEqual(u[0], -1.42, delta=0.03)
            self.assertAlmostEqual(u[1], -0.45, delta=0.03)


class Sign(unittest.TestCase):
    def test_the_disc(self):
        s, u, z = bounds(of("sign", "", "yellow"))
        self.assertAlmostEqual(s[1] - s[0], 1.77, delta=0.04)
        self.assertAlmostEqual(sum(s) / 2, 16.95, delta=0.02)
        self.assertAlmostEqual(z[1], 145.98, delta=0.02)
        self.assertLess(u[0], -2.28)

    def test_the_letters(self):
        self.assertEqual("".join(c for c, _ in PLANS["sign"]["disc"]["letters"]), "REDHAWK")
        self.assertEqual("".join(c for c, _ in PLANS["sign"]["diner"]["letters"]), "DINER")
        s, _, z = bounds(of("sign", "", "word"))
        self.assertAlmostEqual(s[0], 16.17, delta=0.03)
        self.assertAlmostEqual(s[1], 17.82, delta=0.03)
        self.assertAlmostEqual(z[1], 144.465, delta=0.02)


class Steps(unittest.TestCase):
    def test_landings_and_five_risers(self):
        faces = of("steps", "", "concrete")
        for s in (14.6, 19.5):
            self.assertAlmostEqual(height(faces, s, -1.7), 141.23, delta=0.01)
            for k in range(1, 5):
                level = height(faces, s, -1.95 - 0.285 * k + 0.14)
                self.assertAlmostEqual(level, 141.23 - 0.146 * k, delta=0.01)

    def test_the_ramp_is_one_to_fifteen(self):
        faces = of("steps", "", "concrete")
        rise = height(faces, 12.0, -0.7) - height(faces, 7.0, -0.7)
        self.assertAlmostEqual(5.0 / rise, 15.5, delta=0.3)
        self.assertAlmostEqual(height(faces, 6.0, -0.7), 140.76, delta=0.02)

    def test_no_rail_stands_in_the_way_to_the_west_door(self):
        for f in of("steps", "", "rail"):
            s, u, _ = bounds([f])
            self.assertFalse(13.9 < s[0] < 14.9 and -3.0 < u[0] < 0.0)


class Roof(unittest.TestCase):
    def test_the_heights_of_the_scan(self):
        faces = of("roof", "") + of("roof", "_machines_behind")
        for s, u, z in (
            (12.0, 4.0, 144.56),
            (3.0, 2.4, 145.42),
            (17.0, 5.8, 145.7),
            (24.0, 10.0, 143.85),
            (24.0, 8.6, 145.43),
        ):
            with self.subTest((s, u)):
                self.assertAlmostEqual(height(faces, s, u), z, delta=0.04)


class Closed(unittest.TestCase):
    def test_nothing_says_that_the_diner_is_open(self):
        letters = [c for c, _ in PLANS["sign"]["disc"]["letters"]]
        self.assertNotIn("O", letters)
        self.assertFalse([k for k in materials.MATERIALS if "open" in k])


class Footprint(unittest.TestCase):
    def test_only_the_old_diner_goes(self):
        plan = json.loads((FOLDER / "footprint.json").read_text())
        self.assertTrue(plan["own_tiles"])
        self.assertEqual(len(plan["supersede"]["volumes"]), 1)


if __name__ == "__main__":
    unittest.main()
