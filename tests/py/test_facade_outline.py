"""A block over an outline with returns: windows, a panel that reaches the edge of the skin, and a
moulding with gaps close into one solid."""

import sys
import unittest
from pathlib import Path

SCRIPTED = Path(__file__).resolve().parents[2] / "blender" / "scripted"
sys.path[:0] = [str(Path(__file__).parent), str(SCRIPTED)]

from facade.outline import Outline, course  # noqa: E402
from facade.patchwork import Piece, box  # noqa: E402
from solids import bounds, faces_of, loose, volume  # noqa: E402

# an L with a front that steps back between s 4 and s 10
RING = [(0.0, 0.0), (4.0, 0.0), (4.0, 2.0), (10.0, 2.0), (10.0, 8.0), (0.0, 8.0)]
NAMES = {"front": 0, "return": 1, "middle": 2, "back": 4}


def made(block):
    return block.faces("wall", "wall")


class Blocks(unittest.TestCase):
    def test_a_plain_block_has_the_outline_s_volume(self):
        faces = faces_of(made(Outline(RING, (1.0, 5.0), NAMES)).items())
        self.assertEqual(loose(faces), [])
        self.assertAlmostEqual(volume(faces), (80 - 12) * 4, delta=1e-6)

    def test_a_patch_is_placed_by_the_frame_s_own_numbers(self):
        for side, places, axis in (
            ("front", (1, 2), 0),
            ("return", (0.5, 1.5), 1),
            ("back", (3, 7), 0),
        ):
            block = Outline(RING, (1.0, 5.0), NAMES)
            block.patch(side, places, (2, 3), 0.1, "stone")
            parts = made(block)
            with self.subTest(side):
                self.assertEqual(loose(faces_of(parts.items())), [])
                found = bounds(parts["stone"])
                self.assertEqual(tuple(round(v, 6) for v in found[axis]), places)
                self.assertEqual(tuple(found[2]), (2, 3))

    def test_a_panel_takes_the_place_of_the_skin_down_to_its_edge(self):
        block = Outline(RING, (1.0, 5.0), NAMES)
        pieces = [
            Piece(box(1.0, 3.0, 2.0, 3.0), 0.0, "stone"),
            Piece(box(1.0, 3.0, 3.0, 4.0), 0.0, "red"),
        ]
        block.panel("front", (1.0, 3.0), (2.0, 4.0), pieces)
        parts = made(block)
        self.assertEqual(loose(faces_of(parts.items())), [])
        self.assertAlmostEqual(volume(faces_of(parts.items())), 68 * 4, delta=1e-6)
        self.assertEqual(tuple(bounds(parts["red"])[2]), (3, 4))

    def test_a_moulding_stops_at_its_gaps(self):
        profile = [(-0.05, 3.0), (0.1, 3.0), (0.1, 3.2), (-0.05, 3.2)]
        whole = course(RING, profile)
        cut = course(RING, profile, [(0, 1.0, 2.0), (4, 3.0, 4.0)])
        for faces in (whole, cut):
            self.assertEqual(loose(faces), [])
        self.assertAlmostEqual(volume(whole) - volume(cut), 2 * 0.15 * 0.2, delta=1e-6)
        front = [p[0] for f in cut for p in f if abs(p[1] + 0.1) < 1e-6 and p[0] < 4.2]
        self.assertFalse([s for s in front if 1.001 < s < 1.999])


if __name__ == "__main__":
    unittest.main()
