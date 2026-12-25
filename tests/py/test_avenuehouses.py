"""The twelve houses on Normal Avenue, ten of the university and the two between them: what the
laser scan of 2023, the photographs of 2016, 2017 and 2025 and the leaning aerial of 2023 say,
checked on the finished faces, and that every part is a closed solid."""

import json
import sys
import unittest
from pathlib import Path

SCRIPTED = Path(__file__).resolve().parents[2] / "blender" / "scripted"
sys.path[:0] = [str(Path(__file__).parent), str(SCRIPTED)]

from avenuehouses import house  # noqa: E402
from avenuehouses.materials import MATERIALS  # noqa: E402
from avenuehouses.planes import side  # noqa: E402
from solids import (  # noqa: E402
    bounds,
    faces_of,
    height,
    islands,
    loose,
    middle,
    openings,
    shared_planes,
    volume,
)

FOLDER = SCRIPTED / "avenuehouses"
HOUSES = ("10", "14", "18", "20", "22", "30", "34", "36", "38", "42", "west", "middle")
PLANS = {n: json.loads((FOLDER / f"house_{n}.json").read_text())["buildings"][0] for n in HOUSES}
ALL = {n: {label: made for label, made, _ in house.parts(PLANS[n])} for n in HOUSES}
SEEN = {n: [f for made in ALL[n].values() for f in faces_of(made)] for n in HOUSES}

# Heights of the roofs in the airborne scan of 2023: (s, u, z), the median of the points within
# 0.45 m, each carried along the slope to the spot. Two spots for each slope that is free.
ROOFS = {
    "10": [
        (1.78, 6.29, 130.37),
        (2.47, 2.51, 130.74),
        (7.44, 2.69, 130.0),
        (6.58, 6.47, 130.45),
        (1.31, 12.57, 126.54),
        (1.8, 10.28, 126.73),
        (4.71, 10.39, 126.6),
        (4.27, 12.68, 126.77),
        (3.26, -0.54, 126.29),
        (10.49, 2.88, 126.2),
        (10.28, 5.92, 126.25),
    ],
    "14": [
        (3.2, 1.91, 129.6),
        (7.69, 2.54, 130.0),
        (7.48, 6.47, 129.59),
        (2.99, 5.86, 130.04),
        (6.03, 6.51, 130.57),
        (4.81, 5.9, 130.74),
        (-2.23, 7.92, 125.75),
        (-1.54, 3.74, 125.92),
        (1.79, 9.5, 125.67),
        (-1.86, 9.09, 125.85),
        (-2.95, 3.02, 125.68),
        (-1.06, 3.71, 126.02),
        (4.82, -0.27, 125.22),
    ],
    "18": [
        (2.15, 2.26, 128.31),
        (5.71, 3.19, 128.63),
        (1.98, 8.09, 128.67),
        (2.5, 2.56, 128.34),
        (5.44, 3.4, 128.73),
        (5.3, 8.74, 128.32),
        (2.36, 7.9, 128.72),
        (1.93, 13.58, 124.9),
        (2.49, 12.05, 125.23),
        (6.47, 12.12, 125.08),
        (5.91, 13.65, 124.91),
        (5.79, 13.03, 125.04),
        (2.45, 12.49, 125.17),
    ],
    "20": [
        (5.96, 2.95, 127.97),
        (2.19, 7.75, 128.06),
        (2.69, 2.45, 127.73),
        (5.76, 3.27, 128.15),
        (5.61, 8.47, 127.71),
        (2.54, 7.65, 128.13),
        (1.43, 13.21, 124.3),
        (1.99, 11.66, 124.56),
        (5.72, 11.74, 124.4),
        (5.16, 13.29, 124.25),
        (5.11, 12.66, 124.41),
        (1.88, 12.11, 124.51),
    ],
    "22": [
        (4.65, 2.15, 124.28),
        (11.37, 2.86, 124.65),
        (11.05, 7.37, 124.26),
        (4.33, 6.66, 124.58),
    ],
    "30": [
        (2.62, 2.14, 124.43),
        (6.63, 2.83, 124.76),
        (6.44, 7.17, 124.77),
        (2.42, 6.49, 124.79),
        (3.59, 9.63, 124.15),
        (4.15, 6.67, 124.7),
        (7.66, 6.81, 124.59),
        (7.11, 9.78, 124.42),
        (-1.71, 5.33, 120.56),
        (-1.14, 2.07, 120.6),
        (10.21, 2.42, 120.48),
        (2.68, -0.07, 120.99),
        (7.04, 12.54, 120.68),
        (4.02, 12.18, 120.83),
        (2.07, -0.23, 120.69),
        (2.34, -1.11, 120.76),
        (4.08, -1.07, 120.69),
        (3.8, -0.19, 120.82),
    ],
    "34": [
        (2.3, 1.88, 121.72),
        (5.52, 2.47, 122.05),
        (5.36, 6.22, 121.7),
        (2.14, 5.63, 122.02),
        (8.59, 1.33, 121.45),
        (9.9, 1.72, 121.64),
        (9.84, 4.21, 121.42),
        (8.53, 3.82, 121.65),
        (6.64, -1.04, 118.95),
        (9.08, -0.64, 119.07),
        (-1.26, 6.43, 118.82),
        (-0.86, 4.1, 118.95),
        (8.78, 6.09, 118.98),
        (8.39, 7.28, 119.12),
    ],
    "36": [
        (2.31, 1.94, 121.37),
        (5.54, 2.52, 121.69),
        (5.39, 6.22, 121.39),
        (2.16, 5.64, 121.69),
        (8.65, 1.37, 121.09),
        (9.98, 1.77, 121.28),
        (9.92, 4.28, 121.07),
        (8.58, 3.88, 121.29),
        (6.74, -0.66, 118.54),
        (9.18, -0.37, 118.66),
        (-1.16, 6.56, 118.43),
        (-0.78, 4.33, 118.58),
        (8.91, 6.11, 118.63),
        (8.52, 7.34, 118.8),
    ],
    "38": [
        (2.02, 2.02, 121.73),
        (5.07, 2.63, 122.11),
        (4.92, 6.52, 121.74),
        (1.88, 5.91, 122.17),
        (8.1, 1.58, 121.2),
        (9.51, 2.02, 121.5),
        (9.44, 4.79, 121.29),
        (8.04, 4.36, 121.55),
        (8.02, -0.39, 117.61),
        (9.45, -0.15, 117.72),
        (8.33, 6.61, 118.43),
        (7.97, 7.59, 118.6),
        (2.38, 9.93, 118.18),
        (0.95, 9.43, 118.34),
    ],
    "42": [
        (3.62, 1.92, 119.15),
        (8.63, 6.17, 120.26),
        (3.36, 5.59, 119.6),
        (2.0, 2.59, 120.16),
        (2.15, 1.53, 120.24),
        (3.1, 1.58, 120.12),
        (2.95, 2.64, 120.24),
        (9.3, 2.59, 120.12),
        (9.45, 1.53, 120.23),
        (10.4, 1.58, 120.14),
        (10.25, 2.64, 120.23),
        (7.32, 5.78, 120.36),
        (4.97, 5.34, 120.53),
        (7.54, 12.23, 117.85),
        (7.84, 9.48, 118.02),
        (9.76, 9.61, 117.87),
        (9.46, 12.36, 118.01),
        (6.67, 13.43, 117.86),
        (9.36, 13.7, 118.07),
        (9.23, 15.43, 117.85),
        (6.54, 15.16, 118.02),
        (5.57, -0.02, 117.94),
        (5.73, -0.64, 118.01),
        (6.69, -0.61, 117.96),
        (6.53, 0.0, 118.09),
    ],
    "west": [
        (1.37, 2.81, 122.08),
        (5.71, 1.05, 120.91),
        (5.65, 8.17, 120.58),
        (1.43, 7.32, 121.18),
        (8.19, 0.73, 120.43),
        (9.67, 2.76, 121.78),
        (9.72, 5.26, 120.88),
        (8.21, 5.49, 120.77),
        (7.98, -0.06, 117.53),
        (9.54, -0.64, 117.16),
        (7.8, 6.88, 118.41),
        (7.75, 7.67, 118.44),
        (2.66, 9.5, 118.11),
        (1.0, 10.34, 117.89),
    ],
    "middle": [
        (1.4, 3.81, 123.72),
        (6.24, 3.33, 123.47),
        (6.17, 6.83, 122.66),
        (1.46, 7.04, 122.59),
        (8.91, 1.36, 122.48),
        (10.25, 1.02, 122.29),
        (10.37, 4.92, 122.35),
        (8.91, 4.39, 122.62),
        (6.44, -0.52, 119.76),
        (9.87, -0.42, 119.78),
        (9.53, 6.44, 119.97),
        (8.63, 7.54, 120.33),
        (-2.53, 14.08, 119.85),
        (-1.65, 9.91, 120.18),
        (1.8, 9.51, 120.0),
        (1.09, 14.26, 120.27),
        (-0.56, 7.19, 120.57),
        (-1.52, 4.38, 120.22),
        (0.93, 12.37, 120.48),
        (2.13, 12.09, 120.37),
        (2.25, 13.91, 120.34),
        (1.26, 13.41, 120.52),
    ],
}

# The lowest point of the scan within 0.8 m of each house: its walls go 0.4 m under it.
GROUND = {"10": 122.87, "14": 121.87, "18": 120.68, "20": 119.82, "22": 118.18, "30": 116.62}
GROUND |= {"34": 115.25, "36": 114.94, "38": 114.61, "42": 114.1}
GROUND |= {"west": 114.25, "middle": 116.27}

# Windows that a photograph shows: the house, the side, the wall's place, what is measured there,
# and the glass as (from, to, low, high) along the wall. Photographs of 11 October 2025 (36, 38,
# 42) and of 2016 (14 west): one of their pixels is about 0.12 m, a border can be read to half of
# it; of 21 September 2017 (10, 22, 14 north): one pixel is 0.04 m.
WINDOWS = {
    ("36", "north", 0.28): [(7.78, 8.52, 119.2, 120.15)],
    ("38", "north", 0.38): [(2.15, 2.9, 119.25, 120.25), (3.95, 4.8, 119.25, 120.25)],
    ("42", "north", 0.3): [(8.71, 8.93, 115.8, 116.9), (9.15, 10.22, 115.8, 116.9)],
    ("14", "west", 10.4): [(2.3, 2.95, 126.5, 127.7), (2.3, 2.97, 123.5, 124.83),
                           (4.11, 4.53, 130.0, 130.4), (5.42, 6.08, 126.5, 127.7)],
    ("14", "north", 0.42): [(2.1, 2.8, 126.5, 127.7), (1.52, 2.23, 123.52, 124.8),
                            (2.6, 3.32, 123.52, 124.8)],
    ("10", "north", 0.1): [(4.1, 4.8, 127.4, 128.62), (5.45, 6.15, 127.4, 128.62),
                           (4.28, 4.65, 130.28, 130.75)],
    ("10", "north", 1.75): [(8.6, 9.18, 127.05, 128.08)],
    ("10", "north", 0.15): [(6.48, 6.93, 124.55, 125.88)],
    ("22", "north", 0.15): [(13.75, 14.5, 122.0, 122.9), (11.5, 12.3, 122.0, 122.9),
                            (8.02, 8.52, 122.2, 122.9), (1.55, 2.85, 120.3, 121.85)],
}  # fmt: skip

# Parts of which size, place or shape is inferred, for each house.
ALWAYS = {"_corner_boards", "_foundation", "_walls"}
INFERRED = {
    "10": {"_back_ramp_rails", "_downspouts", "_front_steps", "_pent_brackets", "_west_step"},
    "14": {"_back_door", "_downspouts", "_hood_brackets"},
    "18": {"_front_steps"},
    "20": {"_back_step", "_front_steps"},
    "22": {"_back_step", "_downspouts", "_front_steps", "_west_footing"},
    "30": {"_back_step", "_downspouts", "_front_steps", "_hood_posts"},
    "34": {"_downspouts", "_front_steps", "_garage_frieze"},
    "36": {"_downspouts", "_front_lamp"},
    "38": {"_downspouts", "_front_steps", "_hood_posts"},
    "42": {"_back_step", "_downspouts", "_hood_posts"},
    "west": {"_downspouts", "_front_steps", "_hood_posts"},
    "middle": {"_downspouts", "_front_steps"},
}  # fmt: skip


class Solids(unittest.TestCase):
    def test_every_part_closes(self):
        for n in HOUSES:
            for label, made in ALL[n].items():
                with self.subTest((n, label)):
                    self.assertEqual(loose(faces_of(made))[:3], [])

    def test_every_solid_looks_out(self):
        for n in HOUSES:
            for label, made in ALL[n].items():
                for piece in islands(faces_of(made)):
                    at = middle(piece)
                    with self.subTest((n, label, at)):
                        self.assertGreater(volume(piece, at), 0)

    def test_no_two_faces_in_view_share_a_plane(self):
        for n in HOUSES:
            with self.subTest(n):
                self.assertEqual(shared_planes(SEEN[n], SEEN[n])[:12], [])

    def test_the_materials_are_those_in_use(self):
        used = {key for house in ALL.values() for made in house.values() for key, _ in made}
        self.assertEqual(used, set(MATERIALS))

    def test_the_names_are_short_enough_for_blender(self):
        for n in HOUSES:
            for label in ALL[n]:
                self.assertLessEqual(len(f"SW_Avenue_House_{n}{label}"), 63)

    def test_each_house_stays_light(self):
        """The build joins neighbours in one plane, which leaves about four fifths of this: at most
        9,000 triangles for a house."""
        for n in HOUSES:
            with self.subTest(n):
                self.assertLess(sum(len(f) - 2 for f in SEEN[n]), 11700)


class Measured(unittest.TestCase):
    def test_the_roofs_lie_where_the_scan_has_them(self):
        for n, spots in ROOFS.items():
            off = [height(SEEN[n], s, u) - z for s, u, z in spots]
            with self.subTest(n):
                self.assertLess(max(abs(d) for d in off), 0.11)
                self.assertLess(sum(abs(d) for d in off) / len(off), 0.035)

    def test_the_windows_lie_where_the_photographs_have_them(self):
        for (n, look, place), windows in WINDOWS.items():
            face = side(look, place)
            made = [m for label, part in ALL[n].items() if "_walls" in label for m in part]
            glass = [
                (*sorted(face.sign * a for a in pane[:2]), *pane[2:4])
                for pane in openings(made, face.line, 0.12)
            ]
            for window in windows:
                near = min(
                    max(abs(a - b) for a, b in zip(pane, window, strict=True)) for pane in glass
                )
                with self.subTest((n, window)):
                    self.assertLess(near, 0.06)

    def test_what_no_photograph_shows_says_so(self):
        for n in HOUSES:
            named = {label[: -len("_UNVERIFIED")] for label in ALL[n] if "UNVERIFIED" in label}
            with self.subTest(n):
                self.assertEqual(named, ALWAYS | INFERRED[n])
                self.assertTrue(PLANS[n]["evidence"] and PLANS[n]["unverified"])

    def test_nobody_saw_the_walls_of_two_houses(self):
        for n in ("34", "middle"):
            self.assertNotIn("_walls", ALL[n])


class Ground(unittest.TestCase):
    def test_the_masonry_goes_into_the_ground(self):
        for n in HOUSES:
            with self.subTest(n):
                low = bounds(faces_of(ALL[n]["_foundation_UNVERIFIED"]))[2][0]
                self.assertLessEqual(low, GROUND[n] - 0.4)

    def test_every_door_has_its_floor_before_it(self):
        """A step, a stoop or a ramp ends 0.02 to 0.3 m under each door, or the ground does."""
        for n in HOUSES:
            floors = [
                ring for label, part in ALL[n].items()
                if any(k in label for k in ("step", "stoop", "ramp")) and "rail" not in label
                for ring in faces_of(part)
            ]  # fmt: skip
            for body in PLANS[n]["bodies"]:
                for look in ("north", "east", "south", "west"):
                    for door in (body.get(look) or {}).get("doors", ()):
                        if door["kind"] != "door":
                            continue
                        key, end = {"north": ("u", 0), "south": ("u", 1),
                                    "east": ("s", 0), "west": ("s", 1)}[look]  # fmt: skip
                        face = side(look, body[key][end])
                        middle_ = face.sign * sum(door["at"]) / 2
                        floor = height(floors, *face.line.at(middle_, -0.45))
                        floor = GROUND[n] if floor is None else floor
                        with self.subTest((n, look, door["at"])):
                            self.assertTrue(0.02 < door["z"][0] - floor < 0.3, floor)
