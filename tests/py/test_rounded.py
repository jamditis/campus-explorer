"""Round, bent and leaning pieces of furniture (blender/scripted/rounded.py)."""

import math
import sys
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "blender" / "scripted"))

import fitout
import office
import rounded

LOOK = ("part", "plastic", "#112233")


def volume(points, faces):
    return rounded._volume(points, faces) / 6


class Rounded(unittest.TestCase):
    def setUp(self):
        self.f = fitout.Frame((3.0, -2.0), 25.0, 10.0)

    def closed(self, piece):
        """Each edge is used once in each direction, and the shape looks outside."""
        points, curved, flat = piece[6]
        edges = Counter(
            (a, b) for face in curved + flat for a, b in zip(face, face[1:] + face[:1], strict=True)
        )
        self.assertTrue(all(n == 1 and edges[b, a] == 1 for (a, b), n in edges.items()))
        self.assertGreater(volume(points, curved + flat), 0)

    def test_every_piece_is_closed_and_looks_outside(self):
        f = self.f
        pieces = [
            rounded.slab(f, -0.5, 0.5, 0.0, 0.4, 0.7, 0.73, *LOOK),
            rounded.board(f, -0.2, 0.2, 0.0, 0.02, 0.1, 0.4, *LOOK),
            *(
                rounded.turned(f, (0, 0, 1), [(0, 0.1), (0.2, 0.05)], *LOOK, axis=a)
                for a in ("z", "s", "d")
            ),
            rounded.pipe(f, [(0, 0, 0), (0, 0, 1), (0.3, 0.2, 1.2)], 0.02, *LOOK),
        ]
        made = (
            office.chair(f, "#1d1e20"),
            office.desk(f, {"drawers": True, "screen": 1.1, "monitor": 2}),
            *(
                make(f, {})
                for make in (
                    office.files,
                    office.partition,
                    office.fridge,
                    office.printer,
                    office.laptop,
                    office.mouse,
                    office.mug,
                    office.lamp,
                    office.plant,
                )
            ),
            office.plant(f, {"broad": 0.3, "height": 1.2}),
        )
        pieces += [piece for group in made for piece in group if len(piece) > 6]
        self.assertGreater(len(pieces), 60)
        for piece in pieces:
            self.closed(piece)

    def test_the_box_round_a_piece_holds_it(self):
        piece = rounded.slab(self.f, -0.5, 0.5, 0.0, 0.4, 0.7, 0.73, *LOOK, r=0.05)
        _part, _kind, _colour, ring, z0, z1, (points, _curved, _flat) = piece
        self.assertEqual((round(z0, 6), round(z1, 6)), (10.7, 10.73))
        self.assertAlmostEqual(math.dist(ring[0], ring[2]), math.hypot(1.0, 0.4))
        self.assertTrue(all(z0 - 1e-9 <= p[2] <= z1 + 1e-9 for p in points))

    def test_a_pipe_keeps_its_thickness(self):
        path = [(0, 0, 0), (0, 0, 1)]
        points = rounded.pipe(fitout.Frame((0, 0), 0.0, 0.0), path, 0.02, *LOOK)[6][0]
        for x, y, _z in points:
            self.assertAlmostEqual(math.hypot(x, y), 0.02)


class Screens(unittest.TestCase):
    def test_a_map_lies_before_its_glass_and_looks_at_the_sitter(self):
        f = fitout.Frame((0.0, 0.0), 90.0, 0.0)  # s is x, d is y
        desk = {"width": 1.85, "monitor": 2, "shows": ["near", "wide"], "seat": 0, "drawers": True}
        for pieces in (office.desk(f, desk), office.laptop(f, {"shows": "near"})):
            shown = [p for p in pieces if p[0].startswith("map_")]
            self.assertTrue({"map_land", "map_own", "map_here"} <= {p[0] for p in shown})
            for part, _, _, _, z0, z1, (points, curved, flat) in shown:
                self.assertTrue(0.73 < z0 < z1 < 1.2, part)
                self.assertEqual(curved, [])
                for a, b, c in flat:
                    (ax, _, az), (bx, _, bz), (cx, _, cz) = points[a], points[b], points[c]
                    # against the clock for someone who looks ahead
                    self.assertGreater((bx - ax) * (cz - az) - (bz - az) * (cx - ax), 0, part)

    def test_no_part_of_a_map_lies_over_another_but_the_land(self):
        """The site's build rounds places to 0.49 mm: thinner layers would change their order."""
        f = fitout.Frame((0.0, 0.0), 90.0, 0.0)
        planes, areas = {}, {"map_land": 0.0, "other": 0.0}
        for part, *_, (points, _, flat) in office._shown(f, "near", 0.544, lambda up: (0.0, up)):
            planes.setdefault(part == "map_land", set()).update(round(p[1], 6) for p in points)
            size = sum(
                (points[b][0] - points[a][0]) * (points[c][2] - points[a][2])
                - (points[b][2] - points[a][2]) * (points[c][0] - points[a][0])
                for a, b, c in flat
            )
            areas["map_land" if part == "map_land" else "other"] += size / 2
        (land,), (rest,) = planes[True], planes[False]
        self.assertGreater(land - rest, 2 * 0.00049)
        self.assertLess(land, -2 * 0.00049)
        self.assertLess(areas["other"], areas["map_land"])

    def test_a_screen_without_a_picture_is_dark(self):
        f = fitout.Frame((0.0, 0.0), 90.0, 0.0)
        pieces = office.desk(f, {"monitor": 2, "shows": ["near"]}) + office.laptop(f, {})
        self.assertEqual(sum(p[0] == "map_land" for p in pieces), 1)


if __name__ == "__main__":
    unittest.main()
