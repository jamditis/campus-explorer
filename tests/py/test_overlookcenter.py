"""The Overlook Corporate Center: what the airborne scan (2023), the aerial photographs and the two
photographs from the ground say, checked on the finished faces; and that every part closes."""

import json
import re
import sys
import unittest
from pathlib import Path

SCRIPTED = Path(__file__).resolve().parents[2] / "blender" / "scripted"
sys.path[:0] = [str(Path(__file__).parent), str(SCRIPTED)]

import geom  # noqa: E402
import supersede  # noqa: E402
from facade import unseen  # noqa: E402
from facade.lines import frame  # noqa: E402
from overlookcenter import link, materials, porch, tiers, tower, wing  # noqa: E402
from solids import bounds, faces_of, islands, loose, middle, shared_planes, volume  # noqa: E402

FOLDER = SCRIPTED / "overlookcenter"
MODULES = {"tower": tower, "tiers": tiers, "wing": wing, "link": link, "porch": porch}
PLANS = {n: json.loads((FOLDER / f"{n}.json").read_text())["buildings"][0] for n in MODULES}
ALL = {(n, label): (a, b) for n, m in MODULES.items() for label, a, b in m.parts(PLANS[n])}
SMALL = {"frame", "line", "joint", "louvre", "steel"}
MIDDLE = (28.25, 28.25)  # the tower's axis in the frame


def of(name, label, key=None):
    return [f for k, faces in ALL[name, label][0] if key in (None, k) for f in faces]


def top(faces):
    return bounds(faces)[2][1]


class Solids(unittest.TestCase):
    def test_every_part_closes_and_looks_out(self):
        for key, (parts, _) in ALL.items():
            with self.subTest(key):
                self.assertEqual(loose(faces_of(parts))[:3], [])
                for piece in islands(faces_of(parts)):
                    self.assertGreater(volume(piece, middle(piece)), 0, bounds(piece))

    def test_no_two_faces_in_view_share_a_plane(self):
        """Of the frames and gaskets, whose unit repeats, test_ribbons.py checks one wall."""
        whole = [f for parts, _ in ALL.values() for f in faces_of(parts)]
        flat = [
            f for parts, _ in ALL.values() for k, faces in parts if k not in SMALL for f in faces
        ]
        self.assertEqual(shared_planes(flat, whole)[:20], [])

    def test_the_materials_are_those_in_use(self):
        used = {key for parts, _ in ALL.values() for key, faces in parts if faces}
        self.assertEqual(used, set(materials.MATERIALS))

    def test_the_names_are_short_enough_for_blender(self):
        for name, label in ALL:
            self.assertLessEqual(len(f"SW_Overlook_{name}{label}"), 63)

    def test_the_building_stays_light(self):
        rings = [f for parts, _ in ALL.values() for f in faces_of(parts)]
        self.assertLess(sum(len(r) - 2 for r in rings), 130_000)

    def test_what_no_photograph_shows_says_so_in_its_name(self):
        hidden = {label for _, label in ALL if label.endswith("_UNVERIFIED")}
        for part in (
            "_tower_north",
            "_slab_north",
            "_slab_east",
            "_roof_well",
            "_tier_5_north",
            "_tier_7_north",
            "_walls",
            "_plant",
            "_link_walls",
            "_diagonal_walls",
            "_bridge_walls",
            "_pavilion_walls",
            "_lobby",
        ):
            self.assertIn(part + "_UNVERIFIED", hidden)
        for plan in PLANS.values():
            self.assertTrue(plan["evidence"] and plan["unverified"])

    def test_each_unseen_zone_becomes_an_object_that_says_so(self):
        for name, module in MODULES.items():
            parts, zones = module.parts(PLANS[name]), PLANS[name].get("unseen", [])
            apart = unseen.apart(parts, zones)
            with self.subTest(name):
                labels = {label for label, _, _ in apart}
                self.assertLessEqual({f"_{z['name']}_UNVERIFIED" for z in zones}, labels)
                self.assertEqual(len(labels), len(apart))
                for label in labels:
                    self.assertLessEqual(len(f"SW_Overlook_{name}{label}"), 63)
                before, after = (
                    sorted(str(f) for _, pieces, rods in p for f in [*faces_of(pieces), *rods])
                    for p in (parts, apart)
                )
                self.assertEqual(before, after)


class Tower(unittest.TestCase):
    def test_the_roof_is_an_octagon_under_a_square(self):
        roof = of("tower", "_roof", "green")
        x, y, z = bounds(roof)
        self.assertAlmostEqual(x[0], MIDDLE[0] - 25.08, delta=0.05)
        self.assertAlmostEqual(y[1], MIDDLE[1] + 25.08, delta=0.05)
        self.assertAlmostEqual(z[0], 164.0, delta=0.05)
        self.assertAlmostEqual(top([f for f in roof if len(f) > 5]), 172.3, delta=0.05)

    def test_the_slabs_stand_before_the_axes(self):
        for way, axis, end in (("west", 0, 0.0), ("south", 1, 0.0)):
            box = bounds(of("tower", f"_slab_{way}", "mirror"))
            self.assertAlmostEqual(box[axis][0], end, delta=0.01)
            self.assertAlmostEqual(box[1 - axis][1] - box[1 - axis][0], 2 * 9.91, delta=0.02)
            self.assertAlmostEqual(box[2][1], 161.32, delta=0.01)
        self.assertAlmostEqual(bounds(of("tower", "_slab_west", "mirror"))[2][0], 128.8, delta=0.01)
        self.assertGreater(bounds(of("tower", "_slab_south"))[2][0], 147)  # on the tier's roof

    def test_mirror_glass_has_twelve_panes(self):
        """Upright gaskets on the west slab's front, whose photograph shows twelve panes."""
        places = {
            round(sum(p[1] for p in f) / len(f), 1)
            for f in of("tower", "_slab_west", "line")
            if abs(max(p[0] for p in f) + 0.02) < 0.001 and top([f]) - bounds([f])[2][0] > 20
        }
        self.assertEqual(len(places), 13)

    def test_the_lift_shaft_rises_over_the_roof(self):
        shaft = bounds(of("tower", "_lift_shaft", "mirror"))
        self.assertAlmostEqual(shaft[0][1], MIDDLE[0] + 29.4, delta=0.05)
        self.assertAlmostEqual(shaft[2][1], 169.84, delta=0.02)


class Tiers(unittest.TestCase):
    def test_decks_and_lips(self):
        for name, lip, deck, south in (
            ("5", 130.85, 132.0, -28.57),
            ("7", 138.95, 140.1, -19.46),
            ("9", 147.08, 148.22, -10.36),
        ):
            roof = of("tiers", f"_tier_{name}", "deck")
            self.assertAlmostEqual(top(roof), deck, delta=0.02)
            self.assertAlmostEqual(bounds(roof)[1][0], south + 1.12, delta=0.05)
            fascia = bounds(of("tiers", f"_tier_{name}_skirt", "fascia"))
            self.assertAlmostEqual(fascia[2][1], lip, delta=0.02)
            self.assertAlmostEqual(fascia[1][0], south, delta=0.05)

    def test_bands_are_a_storey_apart(self):
        sills = [z for t in PLANS["tiers"]["tiers"] for z in t["sills"]]
        for a, b in zip(sills, sills[1:], strict=False):
            self.assertAlmostEqual(b - a, 4.052, delta=0.02)
        every = PLANS["tower"]["sills"]
        self.assertTrue(set(sills) <= set(every))

    def test_glass_stands_behind_the_bands(self):
        plan = PLANS["tiers"]["tiers"][0]
        wall = tiers.outline(plan)
        glass = bounds(of("tiers", "_tier_5", "glass"))
        self.assertAlmostEqual(glass[1][0] - min(p[1] for p in wall), 0.55, delta=0.01)

    def test_the_metal_rises_to_the_glass_where_two_tiers_stand_in_one_plane(self):
        """On the west and south-west side the photograph shows no band under the lowest windows."""
        for upper, lower in (("7", "5"), ("9", "7")):
            plan = next(t for t in PLANS["tiers"]["tiers"] if t["name"] == upper)
            west, sill = min(p[0] for p in tiers.outline(plan)), plan["sills"][0]
            low = [
                f for f in of("tiers", f"_tier_{upper}", "wall") if bounds([f])[2][1] < sill + 0.01
            ]
            self.assertGreater(bounds(low)[0][0], west + 0.7)
            lip = next(t for t in PLANS["tiers"]["tiers"] if t["name"] == lower)
            slope = PLANS["tiers"]["skirt"]["rise"]
            depth = PLANS["tiers"]["foot"]["ledge"][0][0]
            level = lip["z"] + slope * (lip["inset"][0] + depth)
            trim = bounds(of("tiers", f"_tier_{upper}_ledge"))[2]
            self.assertLess(trim[0], level)
            self.assertTrue(level < trim[1] < sill)

    def test_the_vents_hang_on_the_bands(self):
        for z in (v[2] for v in PLANS["tiers"]["tiers"][1]["vents"]):
            self.assertTrue(136.91 - 2.2 < z[0] < z[1] < 136.91)


class East(unittest.TestCase):
    def test_the_wing(self):
        box = bounds(of("wing", "_roof", "fascia"))
        for got, want in zip(
            [*box[0], *box[1], box[2][1]], [75.155, 104.77, 2.05, 54.55, 127.25], strict=True
        ):
            self.assertAlmostEqual(got, want, delta=0.05)
        self.assertAlmostEqual(top(of("wing", "_roof")), 131.07, delta=0.08)

    def test_the_porch_is_open_and_stands_on_fins(self):
        box = bounds(of("porch", "_roof", "wall"))
        self.assertAlmostEqual(box[2][0], 126.55, delta=0.01)
        self.assertAlmostEqual(box[2][1], 128.8, delta=0.01)
        feet = islands(of("porch", "_fins"))
        self.assertEqual(len(feet), 5)
        for fin in feet:
            low, high = bounds(fin)[2]
            self.assertLess(low, 118.2)
            self.assertGreater(high, 126.55)

    def test_the_lattice_lies_inside_the_roof(self):
        ring = [tuple(p) for p in PLANS["porch"]["ring"]]
        for pane in islands(of("porch", "_skylights")):
            for p in {q[:2] for f in pane for q in f}:
                self.assertTrue(geom.inside(ring, *p), p)

    def test_the_terrace_under_the_porch(self):
        """Level in the scan; before its south-east edge the ground lies 1.4 m lower."""
        x, y, z = bounds(of("porch", "_terrace"))
        self.assertAlmostEqual(z[1], 118.2, delta=0.03)
        edge = max(p[0] - p[1] for f in of("porch", "_terrace") for p in f)
        self.assertAlmostEqual(edge / 2**0.5, 77.75, delta=0.05)
        ring = [tuple(p) for p in PLANS["porch"]["terrace"]["ring"]]
        for (s, u), _ in PLANS["porch"]["fins"]["at"]:
            self.assertTrue(geom.inside(ring, s, u), (s, u))
        # in the scan the steps climb through a gap in the terrace's south corner, 1.9 m wide
        self.assertFalse(geom.inside(ring, 86.3, -19.35))
        self.assertTrue(geom.inside(ring, 87.6, -20.6) and geom.inside(ring, 84.8, -18.7))


class Place(unittest.TestCase):
    def test_all_parts_share_one_frame(self):
        self.assertEqual(len({json.dumps(p["frame"]) for p in PLANS.values()}), 1)

    def test_the_volume_takes_the_old_blocks_and_no_other(self):
        plan = json.loads((FOLDER / "footprint.json").read_text())
        (volume_,) = plan["supersede"]["volumes"]
        keep = re.compile(volume_["keep"][0])
        old = json.loads((SCRIPTED / "overlook" / "ov_buildings.json").read_text())["buildings"]
        going = []
        for b in old:
            if keep.search(f"SW_{b['name']} wall"):
                continue
            going.append(b["name"])
            for p in b["ring"]:
                self.assertTrue(geom.inside(volume_["ring"], *p[:2]), b["name"])
        self.assertEqual(len(going), 11)
        self.assertFalse([n for n in going if "parking" in n or "bus" in n or "gate" in n])

    def test_the_new_building_lies_inside_the_volume(self):
        plan = json.loads((FOLDER / "footprint.json").read_text())
        ring = plan["supersede"]["volumes"][0]["ring"]
        line = frame(PLANS["tower"])
        for parts, _ in ALL.values():
            for f in faces_of(parts):
                for s, u, _ in f:
                    self.assertTrue(geom.inside(ring, *line(s, u, 0)[:2]), (s, u))

    def test_the_footprint_reads(self):
        plan = json.loads((FOLDER / "footprint.json").read_text())
        self.assertEqual(len(supersede.check_volumes(plan["supersede"]["volumes"])), 1)
        self.assertTrue(plan["own_tiles"])


if __name__ == "__main__":
    unittest.main()
