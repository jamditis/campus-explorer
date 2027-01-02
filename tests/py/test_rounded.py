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


if __name__ == "__main__":
    unittest.main()
