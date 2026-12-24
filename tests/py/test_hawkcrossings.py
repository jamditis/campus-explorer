"""Hawk Crossings from outside: the three rows are one design set by each row's plan. What the
photographs and the laser scan say, checked on the finished faces, and that every part is a closed
solid."""

import json
import math
import sys
import types
import unittest
from pathlib import Path

SCRIPTED = Path(__file__).resolve().parents[2] / "blender" / "scripted"
sys.path[:0] = [str(Path(__file__).parent), str(SCRIPTED)]

import geom  # noqa: E402
from facade.lines import frame  # noqa: E402
from solids import bounds, faces_of, loose, openings, shared_planes, volume  # noqa: E402

# `model` hands its parts to Blender at its end only: the pure part runs without it
for name in ("bpy", "bmesh", "mathutils", "kit", "ground"):
    if name not in sys.modules:
        try:
            __import__(name)
        except ImportError:
            sys.modules[name] = types.ModuleType(name)
            if name == "ground":
                sys.modules[name].sheet_material = sys.modules[name].sheet_uvs = None

from hawkcrossings import materials, model, rooftop, shape, windows  # noqa: E402

FOLDER = SCRIPTED / "hawkcrossings"
ROWS = ("falco", "accipiter", "buteo")
PLANS = {r: json.loads((FOLDER / f"{r}.json").read_text())["buildings"][0] for r in ROWS}
DESIGN = model.DESIGN
FULL = {r: dict(p, design=DESIGN) for r, p in PLANS.items()}
ALL = {(r, label): made for r, p in PLANS.items() for label, made, _ in model.parts(p)}

FLAT = [("vent", "coping"), ("lamp", "lamp_glass"), ("glass", "sash"), ("trim", "sash")]
FLAT += [("portal", "plinth"), ("portal", "cornice"), ("wall", "trim"), ("wall", "portal")]
FLAT += [("lining", "coping"), ("lining", "roof"), ("white", "coping"), ("white", "wall")]
FLAT += [("box", "wall"), ("cabinet", "wall"), ("fan", "cabinet"), ("coping", "roof")]


def lower(row, k):
    """(the level of a section, the u of its lower wall)."""
    group, sec, _ = shape.sections(FULL[row])[k]
    over = 0 if group.get("plain") else DESIGN["overhang"]
    return shape.level(group), sec["u"][0] + over


class Solids(unittest.TestCase):
    def test_every_part_closes_and_looks_out(self):
        for key, made in ALL.items():
            with self.subTest(key):
                self.assertEqual(loose(faces_of(made))[:3], [])
                self.assertGreater(volume(faces_of(made)), 0)

    def test_the_three_rows_stay_light(self):
        count = sum(len(f) - 2 for made in ALL.values() for f in faces_of(made))
        self.assertLess(count, 110000)

    def test_the_materials_are_those_in_use(self):
        used = {key.split()[-1] for made in ALL.values() for key, faces in made if faces}
        self.assertEqual(used, set(materials.MATERIALS))

    def test_the_names_are_short_enough_for_blender(self):
        for row, label in ALL:  # and the tile's place behind them
            self.assertLessEqual(len(f"SW_Hawk_Crossings_{row}{label}_-2_4"), 63)

    def test_what_no_photograph_shows_says_so(self):
        named = {(r, label) for r, label in ALL if label.endswith("_UNVERIFIED")}
        parts = ("rear_windows", "portals", "hoods", "spouts", "lamps")
        want = {(r, f"_{p}_UNVERIFIED") for r in ROWS for p in parts}
        self.assertEqual(named, want | {("buteo", "_wing_UNVERIFIED")})
        for row, plan in PLANS.items():
            with self.subTest(row):
                self.assertGreater(len(plan["evidence"]), 40)
                self.assertGreater(len(plan["unverified"]), 10)

    def test_no_two_materials_flicker_in_one_plane(self):
        """Over the ground; under it the feet of walls and entrances share a level unseen."""
        for row in ROWS:
            kinds, everything = {}, []
            for (r, _), made in ALL.items():
                if r == row:
                    for key, faces in made:
                        everything += faces
                        kinds.setdefault(key, []).extend(faces)
            low = max(g["foot"] for g in PLANS[row]["groups"]) + 0.1
            found = {}
            for key in {k for pair in FLAT for k in pair}:
                found[key] = shared_planes(kinds.get(key, []), everything)
            for a, b in FLAT:
                both = shared_planes(kinds.get(a, []) + kinds.get(b, []), everything)
                new = {p for p in both if p[2] > low} - set(found[a]) - set(found[b])
                with self.subTest((row, a, b)):
                    self.assertEqual(sorted(new)[:3], [])


class Rows(unittest.TestCase):
    def test_a_row_steps_back_section_by_section(self):
        for row, plan in PLANS.items():
            fronts = [s["u"][0] for g in plan["groups"] for s in g["sections"]]
            with self.subTest(row):
                self.assertEqual(fronts, sorted(fronts, reverse=True))

    def test_the_sections_touch(self):
        for row, plan in PLANS.items():
            ends = [s["s"] for g in plan["groups"] for s in g["sections"]]
            for (_, b), (a, _) in zip(ends, ends[1:], strict=False):
                with self.subTest((row, a)):
                    self.assertAlmostEqual(a, b, delta=0.002)

    def test_the_copings_lie_at_the_heights_of_the_scan(self):
        want = {"falco": (136.5, 135.61), "accipiter": (135.25, 133.74),
                "buteo": (130.55, 132.19, 131.6)}  # fmt: skip
        for row, tops in want.items():
            found = [g["top"] for g in PLANS[row]["groups"]]
            for a, b in zip(found, tops, strict=True):
                self.assertAlmostEqual(a, b, delta=0.03)
            high = bounds(faces_of(ALL[row, "_mouldings"], "coping"))[2][1]
            self.assertAlmostEqual(high, max(tops), delta=0.03)

    def test_the_top_storey_stands_out_on_both_sides(self):
        for row in ROWS:
            soffit = faces_of(ALL[row, "_walls"], "soffit")
            level = {round(p[2], 3) for f in soffit for p in f}
            want = {
                round(shape.level(g) - DESIGN["soffit"], 3)
                for g in PLANS[row]["groups"]
                if not g.get("plain")
            }
            self.assertEqual(level, want)

    def test_a_dark_cover_lies_over_every_joint_in_a_roof(self):
        for row, plan in PLANS.items():
            groups = plan["groups"]
            joints = sorted(s["s"][0] for g in groups for s in g["sections"][1:])
            covers = [bounds([f])[0] for f in rooftop.ridges(FULL[row])["lining"]]
            found = sorted({round(sum(c) / 2, 3) for c in covers if c[1] - c[0] > 0.05})
            self.assertEqual(found, [round(s, 3) for s in joints])

    def test_strings_and_coping_run_round_every_free_end(self):
        for row in ROWS:
            first, last = PLANS[row]["groups"][0], PLANS[row]["groups"][-1]
            ends = first["sections"][0]["s"][0], last["sections"][-1]["s"][1]
            for key in ("string", "coping", "plinth"):
                faces = faces_of(ALL[row, "_mouldings"], key)
                for s in ends:
                    with self.subTest((row, key, s)):
                        near = [bounds([f]) for f in faces if all(abs(p[0] - s) < 0.13 for p in f)]
                        long = max((b[1][1] - b[1][0] for b in near), default=0)
                        self.assertGreater(long, 8)

    def test_the_walls_go_into_the_ground(self):
        """0.4 m under the lowest ground of the model beside each group."""
        low = {"falco": (126.96, 126.55), "accipiter": (125.21, 124.62),
               "buteo": (123.21, 122.96, 122.46)}  # fmt: skip
        for row, grounds in low.items():
            for group, z in zip(PLANS[row]["groups"], grounds, strict=True):
                self.assertLessEqual(group["foot"], z - 0.4)


class Windows(unittest.TestCase):
    def test_every_half_section_has_a_window_on_each_storey(self):
        for row in ROWS:
            halves = sum(len(s["halves"]) for g in PLANS[row]["groups"] for s in g["sections"])
            units = [
                u
                for g, s, k in shape.sections(FULL[row])
                for u in windows.units(FULL[row], g, s, k)
            ]
            front = [u for u in units if u["side"].startswith("front")]
            own = sum(len(s.get("own_windows", ())) for g in PLANS[row]["groups"]
                      for s in g["sections"])  # fmt: skip
            self.assertEqual(len(front), 3 * halves + own)

    def test_the_panes_lie_where_the_photograph_shows_them(self):
        """The south edges of the first panes of five windows, read off the photographs from the
        ground with their solved cameras."""
        for row, k, what, s in (
            ("falco", 2, "top", 35.07),
            ("falco", 3, "top", 42.10),
            ("falco", 3, "middle", 41.12),
            ("accipiter", 0, "top", 3.30),
            ("accipiter", 0, "middle", 5.09),
        ):
            level, _ = lower(row, k)
            group, sec, _ = shape.sections(FULL[row])[k]
            line = shape.body(FULL[row], group, (0, 1), DESIGN["overhang"] * (what != "top"))
            found = openings(ALL[row, "_front_windows"], line.line(f"front{k}"), 0.3)
            z = level + DESIGN["windows"][what]["z"][0]
            starts = [sec["s"][0] + a0 for a0, _, z0, _, _ in found if abs(z0 - z) < 0.01]
            with self.subTest((row, k, what)):
                self.assertLess(min(abs(a - s) for a in starts), 0.05, starts)

    def test_a_window_clears_the_ends_of_its_section(self):
        for row in ROWS:
            for g, sec, k in shape.sections(FULL[row]):
                for u in windows.units(FULL[row], g, sec, k):
                    a, b = windows.reach(DESIGN, u)
                    with self.subTest((row, k, u["what"])):
                        self.assertGreater(a, sec["s"][0] + 0.1)
                        self.assertLess(b, sec["s"][1] - 0.1)

    def test_no_entrance_covers_a_window(self):
        for row in ROWS:
            for g, sec, k in shape.sections(FULL[row]):
                for u in windows.units(FULL[row], g, sec, k):
                    if u["side"] != f"front{k}" or u["upper"] or u["what"] != "ground":
                        continue
                    a, b = windows.reach(DESIGN, u)
                    for p in PLANS[row]["portals"] + PLANS[row]["hoods"]:
                        if p["section"] == k:
                            with self.subTest((row, k, p["s"])):
                                self.assertTrue(b < p["s"][0] or a > p["s"][1])


class Pipes(unittest.TestCase):
    def test_a_pipe_on_a_deep_step_runs_straight_down(self):
        """The photographs show the pipes bent under the soffit where a section steps back 1.5 m
        before a roof of another height, and straight on every step of 3 m."""
        for row, plan in PLANS.items():
            secs = [s for g in plan["groups"] for s in g["sections"]]
            for before, sec in zip(secs, secs[1:], strict=False):
                deep = before["u"][0] - sec["u"][0]
                for p in plan["spouts"]:
                    near = abs(p["points"][0][0] - sec["s"][0] + 0.11) < 0.01
                    if deep > 2 and p.get("head") == [-1, 0] and near:
                        with self.subTest((row, sec["s"][0])):
                            self.assertEqual(len(p["points"]), 2)
                            self.assertAlmostEqual(
                                p["points"][0][1] - sec["u"][0], 1.38, delta=0.01
                            )

    def test_the_heads_on_the_rears_are_white(self):
        """Their places as the aerial shows them."""
        want = {"falco": [20.0], "accipiter": [12.6, 19.4, 28.7, 43.3, 60.5],
                "buteo": [11.9, 20.0, 35.0, 53.9, 67.2]}  # fmt: skip
        for row, places in want.items():
            rear = [p for p in PLANS[row]["spouts"] if p.get("head") == [0, 1]]
            found = [p["points"][0][0] for p in rear if p["what"] == "white"]
            self.assertEqual(sorted(found), places)


class Doors(unittest.TestCase):
    def test_every_half_section_has_its_door(self):
        for row in ROWS:
            halves = sum(len(s["halves"]) for g in PLANS[row]["groups"] for s in g["sections"])
            portals = PLANS[row]["portals"]
            doors = sum(p["doors"] for p in portals) + len(PLANS[row]["hoods"])
            low = sum(1 for g in PLANS[row]["groups"] if g.get("plain"))
            with self.subTest(row):  # the low block of Buteo has the second door of a double portal
                self.assertEqual(doors, halves + low)

    def test_the_doors_stand_on_their_sills(self):
        n = DESIGN["portal"]
        self.assertAlmostEqual(n["head"] - n["sill"], 2.132, delta=0.02)
        for row in ROWS:
            keys = ("door", "faded")
            made = [m for (r, label), m in ALL.items() if r == row and "portals" in label]
            z = [bounds([f])[2] for m in made for f in faces_of(m, *keys)]
            sills = {
                round(lower(row, p["section"])[0] + n["sill"], 2) for p in PLANS[row]["portals"]
            }
            for sill in sills:
                with self.subTest((row, sill)):
                    self.assertTrue(any(abs(a - sill) < 0.02 for a, _ in z))

    def test_no_wall_stands_in_a_doorway(self):
        """From before each door to its leaf nothing of the walls or their mouldings."""
        n = DESIGN["portal"]
        for row in ROWS:
            faces = faces_of(ALL[row, "_walls"]) + faces_of(ALL[row, "_mouldings"])
            boxes = [bounds([f]) for f in faces]
            for p in PLANS[row]["portals"]:
                level, u = lower(row, p["section"])
                s, z = sum(p["s"]) / 2, level - 7.0
                if p["doors"] == 2:
                    s -= 0.6
                leaf = u - n["out"] + n["recess"] + p.get("leaf_back", n["leaf_back"])
                near = [
                    b
                    for b in boxes
                    if b[0][0] < s < b[0][1]
                    and b[2][0] < z < b[2][1]
                    and b[1][1] - b[1][0] < 0.01
                    and u - 1 < b[1][0] < leaf
                ]
                with self.subTest((row, p["s"])):
                    self.assertEqual(near, [])


class Old(unittest.TestCase):
    def test_the_volumes_hold_the_old_rows_whole_and_no_other_building(self):
        volumes = json.loads((FOLDER / "footprint.json").read_text())["supersede"]["volumes"]
        rings = [v["ring"] for v in volumes]
        old = json.loads((SCRIPTED / "village" / "v_buildings.json").read_text())["buildings"]
        for b in old:
            inside = [any(geom.inside(r, *p[:2]) for r in rings) for p in b["ring"]]
            with self.subTest(b["name"]):
                self.assertEqual(set(inside), {b["name"].startswith("V_bldg_HC_")})
        for v in volumes:
            self.assertTrue(v["scripted"])

    def test_the_new_rows_stand_in_the_volumes(self):
        volumes = json.loads((FOLDER / "footprint.json").read_text())["supersede"]["volumes"]
        for row, v in zip(ROWS, volumes, strict=True):
            at = frame(PLANS[row])
            for f in faces_of(ALL[row, "_walls"]):
                for p in f:
                    self.assertTrue(geom.inside(v["ring"], *at(*p)[:2]), (row, p))

    def test_the_rows_stand_where_the_scan_has_them(self):
        corners = {"falco": (-314.64, 618.84), "accipiter": (-283.15, 713.47),
                   "buteo": (-258.3, 792.88)}  # fmt: skip
        for row, want in corners.items():
            self.assertLess(math.dist(PLANS[row]["frame"]["origin"], want), 0.12)


if __name__ == "__main__":
    unittest.main()
