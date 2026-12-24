"""Montclair Heights station: what three photographs with solved cameras and the laser scan of 2023
say, checked on the finished faces; that every part is a closed solid; and that the trains have
room and stop at the platforms' edges."""

import json
import math
import sys
import unittest
from itertools import pairwise
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPTED = ROOT / "blender" / "scripted"
sys.path[:0] = [str(Path(__file__).parent), str(SCRIPTED)]

from facade.lines import frame  # noqa: E402
from heightsstation import fittings, house, materials, platforms  # noqa: E402
from msustation import assembly  # noqa: E402
from msustation.gallery import level  # noqa: E402
from solids import bounds, faces_of, height, islands, loose, shared_planes, volume  # noqa: E402

FOLDER = SCRIPTED / "heightsstation"
FILES = "platforms", "house", "canopies", "fences", "signs", "fittings"
PLANS = {
    b["name"]: b for f in FILES for b in json.loads((FOLDER / f"{f}.json").read_text())["buildings"]
}
OWN = {"house": house, "platform_west": platforms, "platform_east": platforms}
ALL = {
    (name, label): (made, bars)
    for name, plan in PLANS.items()
    for label, made, bars in OWN.get(name, fittings).parts(plan)
}


def of(name, label="", *keys):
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
        """Rails and benches are left out: all of one black, a bar may lie flush in its rail."""
        kinds = sorted(set(materials.MATERIALS) - {"bar"})
        for name in {n for n, _ in ALL}:
            parts = [made for (n, _), (made, _) in ALL.items() if n == name]
            faces = [f for made in parts for f in faces_of(made, *kinds)]
            with self.subTest(name):
                self.assertEqual(shared_planes(faces, faces)[:6], [])

    def test_the_materials_are_those_in_use(self):
        used = {k for made, _ in ALL.values() for k, faces in made if faces}
        used |= {rod[0] for _, rods in ALL.values() for rod in rods}
        used |= {w["what"] for plan in PLANS.values() for w in plan.get("words", [])}
        self.assertEqual(used, set(materials.MATERIALS))

    def test_the_names_are_short_enough_for_blender(self):
        for name, label in ALL:
            self.assertLessEqual(len(f"SW_Montclair_Heights_{name}{label}_words_-3_-3"), 63)

    def test_what_is_guessed_says_so_in_its_name(self):
        hidden = {n + label for n, label in ALL if (n + label).endswith("_UNVERIFIED")}
        self.assertEqual(
            hidden,
            {
                "benches_UNVERIFIED", "canopy_north_UNVERIFIED", "fence_north_UNVERIFIED",
                "guard_rail_posts_UNVERIFIED",
                "lamps_more_UNVERIFIED", "platform_east_apron_UNVERIFIED",
                "platform_west_apron_UNVERIFIED", "signs_east_UNVERIFIED",
            },
        )  # fmt: skip

    def test_each_unseen_zone_becomes_an_object_that_says_so(self):
        for name, plan in PLANS.items():
            parts, zones = OWN.get(name, fittings).parts(plan), plan.get("unseen", [])
            with self.subTest(name):
                names = [at for at, _, _ in assembly.finished(plan, parts)]
                base = name.removesuffix("_UNVERIFIED")
                self.assertLessEqual({f"{base}_{z['name']}_UNVERIFIED" for z in zones}, {*names})
                before, after = (
                    sorted(str(f) for _, pieces, rods in p for f in [*faces_of(pieces), *rods])
                    for p in (assembly.finished(plan | {"unseen": []}, parts),
                              assembly.finished(plan, parts))
                )  # fmt: skip
                self.assertEqual(before, after)
                for at in names:
                    self.assertLessEqual(len(f"SW_Montclair_Heights_{at}_-3_-3"), 63)
                    if name.endswith("_UNVERIFIED"):
                        self.assertTrue(at.endswith("_UNVERIFIED"), at)

    def test_the_station_stays_light(self):
        """Without the letters, which are some 5,000."""
        rods = sum(20 for _, r in ALL.values() for _ in r)
        faces = sum(len(f) - 2 for made, _ in ALL.values() for f in faces_of(made))
        self.assertLess(faces + rods, 34000)


class House(unittest.TestCase):
    def test_the_roof_lies_on_the_scan(self):
        """The south slope fitted to 409 returns: 120.308 at the ridge, 0.425 a metre."""
        for s in (30.0, 31.0, 32.0):
            self.assertAlmostEqual(
                height(of("house"), s, 1.13), 120.308 - 0.425 * (33.2 - s), delta=0.05
            )
        self.assertAlmostEqual(height(of("house"), 33.2, 1.0), 120.38, delta=0.04)

    def test_the_seams_of_the_south_slope(self):
        """17 seams between the two gables in the photograph."""
        ribs = [p for p in islands(of("house", "", "roof")) if bounds(p)[0][1] < 33.4]
        ribs = [p for p in ribs if bounds(p)[1][1] - bounds(p)[1][0] < 0.06]
        self.assertAlmostEqual(len(ribs), 17, delta=1)

    def test_the_window_and_its_stones(self):
        s, u, z = bounds(of("house", "", "glass"))
        self.assertGreater(s[0], 30.2 + 0.09)
        self.assertAlmostEqual(u[0], 1.41, delta=0.02)
        self.assertAlmostEqual(u[1], 2.31, delta=0.02)
        self.assertAlmostEqual(z[1], 116.95, delta=0.02)
        self.assertAlmostEqual(bounds(of("house", "", "stone"))[2][0], 115.73, delta=0.01)

    def test_the_walls_stand_in_the_ground(self):
        """The ground beside them lies at 114.2 to 114.45 m in the scan."""
        self.assertLessEqual(bounds(of("house", "", "brick"))[2][0], 113.8)


class Canopies(unittest.TestCase):
    def test_they_rise_toward_the_tracks(self):
        for name, s, points in (
            ("canopy_south", 26, ((-2.95, 118.17), (0.85, 117.64))),
            ("canopy_east", 42, ((-11.85, 118.32), (-15.75, 117.78))),
        ):
            for u, z in points:
                with self.subTest((name, u)):
                    self.assertAlmostEqual(height(of(name), s, u), z, delta=0.03)


def tracks():
    """The middles of the two tracks as the trains run, in the frame of the plan and its heights."""
    plan = PLANS["house"]
    at = frame(plan)
    (x0, y0, _), (x1, y1, _) = at(0, 0, 0), at(1, 0, 0)
    dx, dy = x1 - x0, y1 - y0
    for route in json.loads((ROOT / "viewer" / "tracks.json").read_text())["routes"].values():
        p = route["points"]
        line = []
        for i in range(0, len(p), 3):
            x, y = p[i] - x0, -p[i + 2] - y0
            s, u = x * dx + y * dy, y * dx - x * dy
            if -110 < s < 110 and abs(u) < 30:
                line.append((s, u, p[i + 1] - plan["lift"]))
        yield sorted(line)


class Trains(unittest.TestCase):
    def test_nothing_stands_in_their_way(self):
        """A coach is 1.6 m wide to each side and 4.6 m high over the rails; the platforms are
        lower than its floor and the raised ends reach to 1.65 m."""
        for (name, label), (made, bars) in ALL.items():
            rings = [*faces_of(made), *([p, q] for _, _, p, q in bars)]
            for line in tracks():
                middle, rail = [(s, u) for s, u, _ in line], [(s, z) for s, _, z in line]
                for ring in rings:
                    for s, u, z in ring:
                        if abs(u - level(middle, s)) < 1.6 and 0 < z - level(rail, s) < 4.6:
                            self.fail(f"{name}{label} at {s:.2f} {u:.2f} {z:.2f}")

    def test_the_platforms_reach_the_coaches(self):
        for name in ("platform_west", "platform_east"):
            plan = PLANS[name]
            for a, b in pairwise(plan["edge"]):
                s = (a[0] + b[0]) / 2
                u = level(plan["edge"], s)
                line = min(tracks(), key=lambda q: abs(level([(p[0], p[1]) for p in q], s) - u))
                with self.subTest((name, s)):
                    middle = level([(p[0], p[1]) for p in line], s)
                    self.assertAlmostEqual(abs(u - middle), 1.65, delta=0.05)
                    rail = level([(p[0], p[2]) for p in line], s)
                    self.assertAlmostEqual(level(plan["top"], s) - rail, 0.18, delta=0.16)

    def test_one_rolls_up_the_ramps(self):
        """No ramp is steeper than 1 in 11, and each begins and ends level with what it joins."""
        for name in ("platform_west", "platform_east"):
            plan = PLANS[name]
            tops = [body[1] for body in plan["raised"] if body[0] == "timber"]
            ends = [p for top in tops for p in top] + [p for body in plan["apron"] for p in body[1]]
            for (s0, z0), (s1, z1) in (top for top in tops if abs(top[0][1] - top[1][1]) > 0.1):
                self.assertLess(abs(z1 - z0) / (s1 - s0), 1 / 11)
                for s, z in ((s0, z0), (s1, z1)):
                    others = [b for a, b in ends if math.isclose(a, s) and (a, b) != (s, z)]
                    if others:
                        self.assertLess(min(abs(b - z) for b in others), 0.02)


class Signs(unittest.TestCase):
    def test_the_large_sign(self):
        s, _, z = bounds(of("sign_east", "", "sign", "cap"))
        self.assertAlmostEqual(s[0], 11.25, delta=0.03)
        self.assertAlmostEqual(s[1], 13.43, delta=0.03)
        self.assertAlmostEqual(z[1], 116.85, delta=0.03)

    def test_the_words_lie_on_their_boards(self):
        for name in ("signs_west", "sign_east", "signs_east_UNVERIFIED"):
            faces = of(name, "", "sign")
            for word in PLANS[name]["words"]:
                s, u, z = word["at"]
                boards = [bounds(p) for p in islands(faces)]
                held = [b for b in boards if b[0][0] < s < b[0][1] and b[2][0] < z < b[2][1]]
                with self.subTest((name, word["text"])):
                    self.assertAlmostEqual(
                        min(abs(abs(e) - abs(u)) for b in held for e in b[1]), 0.0015, delta=0.001
                    )


if __name__ == "__main__":
    unittest.main()
