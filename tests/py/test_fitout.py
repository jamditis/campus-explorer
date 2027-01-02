"""Furniture and fittings from one line of plan data each (blender/scripted/fitout.py), doors that
stand open (rooms.leaves) and the auditorium (blender/scripted/auditorium.py)."""

import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "blender/scripted"))

import auditorium  # noqa: E402
import fitout  # noqa: E402
import geom  # noqa: E402
import rooms  # noqa: E402


def floor(*sets, **more):
    return dict(name="T_F1", floor=10.0, ceiling=13.0, fitout=list(sets), items=[], **more)


def boxes(f):
    return [b for i in fitout.furnish(f)["items"] for b in rooms.copies(i)]


class Furniture(unittest.TestCase):
    def test_a_floor_without_a_fitout_stays_as_it_is(self):
        f = dict(name="T", items=[1])
        self.assertIs(fitout.furnish(f), f)

    def test_an_unknown_kind_is_an_error(self):
        with self.assertRaisesRegex(ValueError, "throne"):
            fitout.furnish(floor(dict(kind="throne", at=[0, 0], face=0)))

    def test_every_kind_stands_on_the_floor_under_the_ceiling_with_an_unverified_name(self):
        for kind in fitout.KINDS:
            f = fitout.furnish(floor(dict(kind=kind, at=[3.0, 4.0], face=30.0)))
            self.assertTrue(f["items"], kind)
            for item in f["items"]:
                self.assertTrue(item["name"].startswith("SW_T_F1_"), item["name"])
                self.assertTrue(item["name"].endswith("_UNVERIFIED"), item["name"])
                self.assertLess(len(item["name"]), 60)
                for ring, z0, z1 in rooms.copies(item):
                    self.assertLess(z0, z1)
                    self.assertGreaterEqual(z0, 10.0 - 1e-9, kind)
                    self.assertLessEqual(z1, 13.0, kind)
                    self.assertGreater(geom.area(ring), 0, f"{kind}: ring not anticlockwise")

    def test_parts_of_one_finish_make_one_object_a_floor(self):
        desks = [dict(kind="desk", at=[k * 2.0, 0.0], face=90.0) for k in range(5)]
        names = [i["name"] for i in fitout.furnish(floor(*desks))["items"]]
        self.assertEqual(len(names), len(set(names)))
        one = [i["name"] for i in fitout.furnish(floor(desks[0]))["items"]]
        self.assertEqual(sorted(names), sorted(one))

    def test_count_and_pitch_make_a_row_and_rows_a_block(self):
        a = len(boxes(floor(dict(kind="desk", at=[0, 0], face=90.0))))
        b = len(boxes(floor(dict(kind="desk", at=[0, 0], face=90.0, count=3, rows=2))))
        self.assertEqual(b, 6 * a)

    def test_the_chair_of_a_desk_stands_behind_it(self):
        # face 90: the sitter looks north over the desk, so the chair is south of its top
        items = fitout.furnish(floor(dict(kind="desk", at=[0, 0], face=90.0)))["items"]
        seat = next(i for i in items if "seat" in i["name"])
        self.assertLess(max(y for _x, y in seat["boxes"][0][0]), 0.0)

    def test_a_microphone_hangs_before_every_seat_of_a_studio_table(self):
        f = fitout.furnish(floor(dict(kind="mic_table", at=[0, 0], face=90.0, seats=2)))
        mics = [b for i in f["items"] if "_mics_" in i["name"] for b in rooms.copies(i)]
        seats = [b for i in f["items"] if "_seat_" in i["name"] for b in rooms.copies(i)]
        cushions = [ring for ring, z0, _ in seats if z0 < 10.5]
        self.assertEqual((len(mics), len(cushions)), (4, 4))
        for ring in cushions:
            x, y = (sum(p[k] for p in ring) / 4 for k in (0, 1))
            near = min(
                math.dist((x, y), [sum(p[k] for p in m) / 4 for k in (0, 1)]) for m, *_ in mics
            )
            self.assertLess(near, 0.6, "the microphone is within reach of the sitter")

    def test_the_host_of_a_radio_desk_sits_before_the_mixer_and_the_guests_look_back(self):
        f = fitout.furnish(floor(dict(kind="radio_desk", at=[0, 0], face=90.0, guests=3)))

        def of(n):
            return [b for i in f["items"] if n in i["name"] for b in rooms.copies(i)]

        self.assertEqual(len(of("_mics_")), 4)
        host = [r for r, z0, _ in of("_seat_") if z0 < 10.5 and max(p[1] for p in r) < 0]
        guests = [r for r, z0, _ in of("_seat_") if z0 < 10.5 and min(p[1] for p in r) > 0.8]
        self.assertEqual((len(host), len(guests)), (1, 3))
        mixer = of("_console_")[0][0]
        self.assertLess(max(p[1] for p in mixer), 0.8)
        self.assertGreater(min(p[1] for p in mixer), 0.0)

    def test_a_light_may_be_a_panel_and_stripes_may_be_close(self):
        (i,) = fitout.furnish(floor(dict(kind="light", at=[0, 0], face=0, width=0.6, length=0.6)))[
            "items"
        ]
        xs = [p[0] for p in rooms.copies(i)[0][0]]
        self.assertAlmostEqual(max(xs) - min(xs), 0.6)
        rug = dict(kind="rug", at=[0, 0], face=0, width=4, depth=5, stripes=["#aa0000"], pitch=0.1)
        lines = [i for i in fitout.furnish(floor(rug))["items"] if "stripe" in i["name"]]
        self.assertEqual(sum(len(rooms.copies(i)) for i in lines), 40)

    def test_the_things_of_an_office_stand_on_the_floor_or_on_a_desk(self):
        for kind, more, low, top in (
            ("files", dict(width=1.75, height=1.37), 10.0, 11.37),
            ("fridge", dict(), 10.0, 11.16),
            ("printer", dict(base=0.73), 10.73, 11.1),
            ("laptop", dict(base=0.73), 10.73, 10.96),
            ("plant", dict(height=1.2, broad=0.3), 10.0, 11.2),
            ("table", dict(legs="pipe", seats=0), 10.0, 10.75),
        ):
            f = fitout.furnish(floor(dict(kind=kind, at=[2, 3], face=0, **more)))
            boxes = [b for i in f["items"] for b in rooms.copies(i)]
            self.assertAlmostEqual(min(b[1] for b in boxes), low, delta=0.03, msg=kind)
            self.assertAlmostEqual(max(b[2] for b in boxes), top, delta=0.08, msg=kind)

    def test_a_table_on_pipes_has_its_chairs_too(self):
        n = {}
        for seats in (0, 2):
            f = fitout.furnish(
                floor(dict(kind="table", at=[0, 0], face=0, legs="pipe", seats=seats))
            )
            n[seats] = sum(len(rooms.copies(i)) for i in f["items"])
        self.assertGreater(n[2], n[0])

    def test_file_cabinets_show_their_drawers(self):
        f = fitout.furnish(floor(dict(kind="files", at=[0, 0], face=0, units=2, drawers=4)))
        grips = [i for i in f["items"] if "grip" in i["name"]]
        self.assertEqual(sum(len(rooms.copies(i)) for i in grips), 8)

    def test_an_office_chair_stands_on_a_star_of_five(self):
        for star, n in ((0, 0), (1, 5)):
            f = fitout.furnish(floor(dict(kind="chair", at=[0, 0], face=0, star=star)))
            arms = [i for i in f["items"] if "star" in i["name"]]
            self.assertEqual(sum(len(rooms.copies(i)) for i in arms), n)

    def test_what_lies_on_a_desk_lies_on_it_and_stays_on_it(self):
        desk = dict(kind="office_desk", at=[0, 0], face=90, width=1.6, seat=0, monitor=0)
        top = max(b[2] for i in fitout.furnish(floor(desk))["items"] for b in rooms.copies(i))
        for kind in ("keyboard", "mouse", "paper", "mug", "lamp", "laptop"):
            f = fitout.furnish(floor(dict(kind=kind, at=[0, 0.35], face=90, base=0.73)))
            boxes = [b for i in f["items"] for b in rooms.copies(i)]
            self.assertAlmostEqual(min(b[1] for b in boxes), top, msg=kind)
            for x, y in (p for b in boxes for p in b[0]):
                self.assertTrue(-0.8 < x < 0.8 and 0 < y < 0.72, (kind, x, y))

    def test_an_office_desk_has_the_size_of_a_plain_one(self):
        for more in (dict(drawers=True, screen=1.1, monitor=2, star=True), dict(wood=True)):
            sizes = []
            for kind in ("desk", "office_desk"):
                f = fitout.furnish(floor(dict(kind=kind, at=[2, 3], face=30, width=1.7, **more)))
                boxes = [b for i in f["items"] for b in rooms.copies(i)]
                ends = [
                    v
                    for p in zip(*(p for b in boxes for p in b[0]), strict=True)
                    for v in (min(p), max(p))
                ]
                sizes.append([*ends, min(b[1] for b in boxes), max(b[2] for b in boxes)])
            for a, b in zip(*sizes, strict=True):
                self.assertAlmostEqual(a, b, delta=0.16)

    def test_a_desk_may_stand_without_a_chair(self):
        f = fitout.furnish(floor(dict(kind="desk", at=[0, 0], face=0, seat=0)))
        self.assertFalse([i for i in f["items"] if "_seat_" in i["name"]])

    def test_a_plant_stands_in_its_pot_and_a_small_one_on_a_partition(self):
        for more, foot in ((dict(), 10.0), (dict(base=1.1, height=0.4), 11.1)):
            f = fitout.furnish(floor(dict(kind="plant", at=[2, 3], face=0, **more)))
            low = min(b[1] for i in f["items"] for b in rooms.copies(i))
            top = max(b[2] for i in f["items"] for b in rooms.copies(i))
            self.assertAlmostEqual(low, foot)
            self.assertAlmostEqual(top, foot + more.get("height", 1.0), delta=0.06)

    def test_patches_of_a_picture_that_lie_over_each_other_do_not_share_a_plane(self):
        patches = [[0, 0.1, 0.4, 0.4, "#aa0000"], [0.1, 0.2, 0.4, 0.4, "#00aa00"]]
        f = fitout.furnish(floor(dict(kind="panel", at=[0, 0], face=90, patches=patches)))
        front = {max(p[1] for p in i["boxes"][0][0]) for i in f["items"] if "patch" in i["name"]}
        self.assertEqual(len(front), 2)

    def test_a_carpet_of_its_own_outline_may_have_stripes_too(self):
        ring = [[-2, -2], [2, -2], [2, 2], [-2, 2]]
        more = dict(at=[0, 0], face=0, width=3.8, depth=3.8, stripes=["#112233"])
        f = fitout.furnish(floor(dict(kind="rug", ring=ring, colour="#5f6670", **more)))
        self.assertTrue([i for i in f["items"] if "stripe_112233" in i["name"]])
        self.assertTrue([i for i in f["items"] if "floor_5f6670" in i["name"]])

    def test_a_u_of_desks_is_open_on_the_side_it_faces(self):
        f = floor(dict(kind="u_desk", at=[0.0, 0.0], face=270.0, width=8.0, depth=7.0))
        rings = [r for r, z0, z1 in boxes(f)]
        xs = [x for r in rings for x, _y in r]
        ys = [y for r in rings for _x, y in r]
        self.assertAlmostEqual(max(xs) - min(xs), 8.0, delta=0.3)
        self.assertLess(min(ys), -6.5)  # the arms run south, the way it faces
        south = [r for r in rings if max(y for _x, y in r) < -4.0]
        self.assertFalse(
            [r for r in south if min(abs(x) for x, _y in r) < 1.5], "a desk in the mouth"
        )


class OpenDoors(unittest.TestCase):
    RUN = {"path": [[0, 0], [10, 0]], "thickness": 0.2}

    def test_a_single_leaf_hangs_on_the_first_jamb_and_leaves_the_way_free(self):
        run = dict(self.RUN, openings=[{"at": [2, 0], "to": [3, 0], "leaf": "left"}])
        (leaf,) = rooms.leaves(run, 0.0)
        self.assertAlmostEqual(math.dist(leaf["p"], leaf["q"]), 1.0, delta=0.1)
        self.assertGreater(leaf["q"][1], 0.8)  # left of a path that runs east is north
        self.assertLess(abs(leaf["q"][0] - 2.0), 0.2)
        self.assertEqual((leaf["z0"], leaf["z1"]), (0.0, rooms.DOOR_HEAD))

    def test_a_wide_door_is_a_pair(self):
        run = dict(self.RUN, openings=[{"at": [2, 0], "to": [3.8, 0], "leaf": "right"}])
        a, b = rooms.leaves(run, 0.0)
        for leaf in (a, b):
            self.assertAlmostEqual(math.dist(leaf["p"], leaf["q"]), 0.9, delta=0.1)
            self.assertLess(leaf["q"][1], -0.7)

    def test_an_open_door_leaves_its_opening_open(self):
        run = dict(self.RUN, openings=[{"at": [2, 0], "to": [3, 0], "leaf": "left"}])
        low = [p for p in rooms.run_pieces(run, 0.0, 3.0) if p["z0"] < 1.0]
        self.assertFalse([p for p in low if p["p"][0] < 2.5 < p["q"][0]])


class Auditorium(unittest.TestCase):
    SPEC = dict(kind="auditorium", at=[0.0, 0.0], face=90.0, half_width=8.3, depth=17.3)

    def setUp(self):
        self.parts = auditorium.parts(self.SPEC)
        self.by = {}
        for p in self.parts:
            self.by.setdefault(p["part"], []).append(p)

    def test_the_audience_looks_at_the_stage_and_the_screen_behind_it(self):
        ys = lambda name: [y for p in self.by[name] for _x, y in p["ring"]]  # noqa: E731
        self.assertGreater(min(ys("stage")), max(ys("seat")))
        self.assertGreater(min(ys("screen")), sum(ys("stage")) / len(ys("stage")))
        for back, seat in zip(self.by["seat_back"], self.by["seat"], strict=True):
            self.assertLess(
                sum(y for _x, y in back["ring"]), sum(y for _x, y in seat["ring"]), "seat turned"
            )

    def test_there_are_as_many_seats_as_the_university_says(self):
        self.assertAlmostEqual(len(self.by["seat"]), auditorium.SEATS, delta=4)

    def test_the_tiers_step_down_to_the_stage_and_the_stage_stands_over_the_front_floor(self):
        tops = [p["z1"] for p in self.by["tier"]]
        self.assertEqual(tops, sorted(tops, reverse=True))
        self.assertTrue(all(0 < a - b < 0.2 for a, b in zip(tops, tops[1:], strict=False)))
        self.assertAlmostEqual(self.by["stage"][0]["z1"], 0.0)
        self.assertLess(self.by["front_floor"][0]["z1"], -0.4)

    def test_no_seat_stands_in_an_aisle_or_a_wall(self):
        for p in self.by["seat"]:
            for x, _y in p["ring"]:
                self.assertLess(abs(x), 8.3)
        for k in range(auditorium.ROWS):
            xs = sorted(x for p in self.by["seat"] if p["row"] == k for x, _y in p["ring"] if x > 0)
            gap = max(b - a for a, b in zip(xs, xs[1:], strict=False))
            self.assertGreater(gap, 0.9, f"row {k}: no aisle")

    def test_the_side_walls_have_no_slot(self):
        """Between two slanted bays the plain wall behind them showed as a white line."""
        for side in (-1, 1):
            spans = sorted(
                (min(y for _x, y in p["ring"]), max(y for _x, y in p["ring"]))
                for p in self.by["side_wall"]
                if p["ring"][0][0] * side > 0
            )
            for (_a, end), (start, _b) in zip(spans, spans[1:], strict=False):
                self.assertLessEqual(start, end + 1e-6)

    def test_the_whole_hall_stays_inside_its_walls(self):
        for p in self.parts:
            for x, y in p["ring"]:
                self.assertLessEqual(abs(x), 8.31, p["part"])
                self.assertTrue(-0.35 <= y <= 17.31, p["part"])


if __name__ == "__main__":
    unittest.main()
