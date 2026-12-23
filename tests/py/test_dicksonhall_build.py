"""Dickson Hall as built: closed shells that look out, windows and letters where the photographs
have them, walls that meet the roofs and the ground, and what is inferred says so in its name."""

import json
import sys
import unittest
from pathlib import Path

SCRIPTED = Path(__file__).resolve().parents[2] / "blender" / "scripted"
sys.path[:0] = [str(Path(__file__).parent), str(SCRIPTED)]

import solids  # noqa: E402
from dicksonhall import east, ends, entrance, portal, roof, west  # noqa: E402
from dicksonhall.walls import line  # noqa: E402
from facade.lines import Line  # noqa: E402

MODULES = {"west": west, "entrance": entrance, "ends": ends, "east": east, "portal": portal,
           "roof": roof}  # fmt: skip
FOLDER = SCRIPTED / "dicksonhall"
PLANS = {n: json.loads((FOLDER / f"{n}.json").read_text())["buildings"][0] for n in MODULES}
PARTS = {n + label: made for n, m in MODULES.items() for label, made, _ in m.parts(PLANS[n])}
INFERRED = {
    "west_front_ground_UNVERIFIED",
    "west_back_north_UNVERIFIED",
    "west_back_south_UNVERIFIED",
    "ends_south_areaway_UNVERIFIED",
    "ends_north_ground_UNVERIFIED",
    "east_south_court_west_UNVERIFIED",
    "east_north_half_UNVERIFIED",
    "portal_doors_south_UNVERIFIED",
}


def faces(*names):
    return [f for n in names for f in solids.faces_of(PARTS[n])]


class Shells(unittest.TestCase):
    def test_every_solid_is_closed_and_looks_out(self):
        for name, made in PARTS.items():
            for solid in solids.islands(solids.faces_of(made)):
                with self.subTest(name, at=solids.middle(solid)):
                    self.assertEqual(solids.loose(solid), [])
                    self.assertGreater(solids.volume(solid, solids.middle(solid)), 0)

    def test_no_two_faces_in_view_lie_in_one_plane(self):
        every = [f for n in PARTS for f in faces(n)]
        # the west roof's edge meets itself on the diagonal of each corner, which reads as shared
        flat = [
            f
            for made in PARTS.values()
            for k, fs in made
            if "round" not in k and k != "west_edge"
            for f in fs
        ]
        self.assertEqual(solids.shared_planes(flat, every), [])

    def test_what_no_photograph_shows_says_so_in_its_name(self):
        self.assertEqual({n for n in PARTS if n.endswith("_UNVERIFIED")}, INFERRED)


class Windows(unittest.TestCase):
    """The clear glass of the windows against readings in the photographs, within 5 cm."""

    def panes(self, names, wall, gap=0.2):
        """The windows of some parts in one wall: the glass of each as one opening, over the bars of
        its cross, which are narrower than `gap`."""
        rest = [list(p) for n in names for p in solids.openings(PARTS[n], wall, 0.36)]
        found = []
        while rest:
            window, grown = rest.pop(), True
            while grown:
                near = [
                    p
                    for p in rest
                    if all(
                        max(p[k], window[k]) - min(p[k + 1], window[k + 1]) < gap for k in (0, 2)
                    )
                ]
                grown = bool(near)
                for p in near:
                    rest.remove(p)
                    window = [f(x, y) for f, x, y in zip((min, max) * 2, window, p, strict=False)]
            found.append(window[:4])
        return found

    def test_the_west_front_has_27_arched_windows_on_one_grid(self):
        top = [p for p in self.panes(["west_front"], line("west")) if p[2] > 149]
        middles = sorted({round((p[0] + p[1]) / 2, 2) for p in top})
        self.assertEqual(len(top), 27)
        for i, c in enumerate(middles):
            self.assertAlmostEqual(c, 1.896 + 2.946 * i, delta=0.02)
        # glass read in the photograph of 2022 from 149.50 to 150.94, 2.17 wide
        for a0, a1, z0, z1 in top:
            self.assertAlmostEqual(a1 - a0, 2.17, delta=0.03)
            self.assertAlmostEqual(z0, 149.50, delta=0.03)
            self.assertAlmostEqual(z1, 150.94, delta=0.03)

    def test_the_back_repeats_the_front_above_the_low_roof(self):
        top = [p for p in self.panes(["west_back"], line("east")) if p[2] > 149]
        third = [p for p in self.panes(["west_back"], line("east")) if p[2] < 149]
        self.assertEqual((len(top), len(third)), (27, 27))
        self.assertGreater(min(p[2] for p in third), PLANS["west"]["east_wing"]["flashing"][1])

    def test_the_ends_have_four_windows_over_a_group_of_four(self):
        for name, side in (("ends_south", "south"), ("ends_north", "north")):
            panes = self.panes([name], line(side))
            self.assertEqual(sum(p[2] > 149 for p in panes), 4)
            group = [p for p in panes if 141.6 < p[2] and p[3] < 147.4]
            self.assertEqual(len(group), 4)

    def test_the_low_wing_has_ten_bays_on_two_floors(self):
        wall = Line((0, 46.543), 180)
        panes = self.panes(["east_south_half", "east_north_half_UNVERIFIED"], wall)
        self.assertEqual(len(panes), 20)


class Meets(unittest.TestCase):
    def test_walls_end_inside_the_edges_of_the_roofs(self):
        for names, top, part in (
            (("west_front", "west_back", "ends_south", "ends_north"), 152.48, "roof_west"),
            (("east_south_half", "east_north_half_UNVERIFIED", "portal"), 145.10, "roof_east"),
        ):
            edge = solids.bounds(solids.faces_of(PARTS[part], "west_edge", "east_edge"))
            for n in names:
                self.assertAlmostEqual(solids.bounds(faces(n))[2][1], top, delta=0.001)
                self.assertLess(edge[2][0], top)

    def test_the_roofs_lie_at_the_heights_of_the_scan(self):
        for part, points in {
            "roof_west": {(40, 1.3): 152.52, (40, 3.0): 152.45, (72, 9.0): 152.40},
            "roof_east": {(30, 46.0): 145.19, (30, 44.5): 145.12, (30, 31.0): 145.01,
                          (57.5, 42): 145.17},
        }.items():  # fmt: skip
            for (s, u), z in points.items():
                self.assertAlmostEqual(solids.height(faces(part), s, u), z, delta=0.05)

    def test_the_portals_piers_stand_back_behind_the_brick(self):
        # both lines of sight on the south pier's inner edge and on its lamp cross at u 46.45
        brown = solids.faces_of(PARTS["portal"], "brown")
        low = [f for f in brown if min(p[2] for p in f) < 140.4]
        self.assertAlmostEqual(solids.bounds(low)[1][1], 46.45, delta=0.02)
        (s0, s1), (u0, _), (z0, z1) = solids.bounds(faces("portal_lamp"))
        self.assertAlmostEqual((s0 + s1) / 2, 55.34, delta=0.02)
        self.assertLess(u0, 46.45)
        self.assertAlmostEqual(z1, 139.68, delta=0.02)
        brick = PLANS["east"]["portal_gap"]
        for (a, b), end in zip(PLANS["portal"]["piers"]["s"], brick["under"], strict=True):
            self.assertTrue(a < end < b)  # no gap between a pier and the brick
        self.assertGreaterEqual(brick["lintel"], PLANS["portal"]["lintel"])

    def test_the_plant_boxes_are_bowed_and_have_a_louvre_each(self):
        lids = solids.islands(solids.faces_of(PARTS["roof_boxes"], "box_roof"))
        for box in PLANS["roof"]["boxes"]:
            (s0, s1), (u0, u1) = box["s"], box["u"]
            lid = [
                f for i in lids for f in i if solids.bounds(i)[0][1] - solids.bounds(i)[0][0] > 5
            ]
            s = s0 + 0.5  # between two seams
            self.assertAlmostEqual(solids.height(lid, s, (u0 + u1) / 2), box["top"], delta=0.01)
            edge = solids.height(lid, s, u0 + 0.02)
            self.assertAlmostEqual(edge, box["top"] - box["rise"], delta=0.01)
            fields = [
                b
                for b in map(
                    solids.bounds,
                    solids.islands(solids.faces_of(PARTS["roof_boxes"], "curb")),
                )
                if abs(b[1][0] - u1) < 0.03 and s0 < b[0][0] and b[0][1] < s1
            ]
            self.assertEqual(len(fields), 1)

    def test_both_ducts_stand_on_the_plinth_and_look_north(self):
        plan = PLANS["roof"]
        plinth, g = plan["plinth"], plan["duct"]
        ducts = [
            solids.bounds(i)
            for i in solids.islands(solids.faces_of(PARTS["roof_small_things"], "box"))
            if solids.bounds(i)[2][1] > 154
        ]
        self.assertEqual(len(ducts), 2)
        for (s0, s1), (u0, u1), (z0, z1) in ducts:
            self.assertLess(z0, plinth["top"])
            self.assertAlmostEqual(z1, g["top"], delta=0.005)
            self.assertTrue(plinth["u"][0] < u0 and u1 < plinth["u"][1] and s1 < plinth["s"][1])
            self.assertLess(s0, s1 - g["riser"] - 0.4)

    def test_the_doors_stand_on_the_ground_before_them(self):
        south = solids.bounds(solids.faces_of(PARTS["ends_south"], "door"))
        self.assertAlmostEqual(south[2][0], 135.53, delta=0.03)
        # the floors lie as high as the ground of quads/ before them, and over the lawn inside
        for n, ground in (("entrance", 137.207), ("portal", 137.12)):
            top = solids.bounds(solids.faces_of(PARTS[n], "step"))[2][1]
            self.assertAlmostEqual(top, ground + 0.01, delta=0.02)
        for n in ("east_south_half", "east_north_half_UNVERIFIED"):
            z = solids.bounds(solids.faces_of(PARTS[n], "pale_door"))[2]
            self.assertAlmostEqual(z[0], 137.05, delta=0.03)

    def test_walls_reach_under_the_ground(self):
        for name, ground in (
            ("west_front", 132.19), ("ends_south_areaway_UNVERIFIED", 132.19),
            ("east_south_half", 136.83), ("portal", 137.16), ("entrance", 137.1),
        ):  # fmt: skip
            self.assertLessEqual(solids.bounds(faces(name))[2][0], ground - 0.35)


class Letters(unittest.TestCase):
    def test_the_name_stands_over_both_entrances(self):
        for part, (s0, s1), (z0, z1) in (
            ("portal_letters", (51.78, 54.89), (140.76, 141.02)),
            ("entrance_letters", (52.10, 54.65), (140.80, 141.02)),
        ):
            s, _, z = solids.bounds(faces(part))
            for got, want in ((s[0], s0), (s[1], s1), (z[0], z0), (z[1], z1)):
                self.assertAlmostEqual(got, want, delta=0.02)
            self.assertLess(sum(len(f) - 2 for f in faces(part)), 3000)


if __name__ == "__main__":
    unittest.main()
