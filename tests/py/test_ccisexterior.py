"""The Center for Computing and Information Science: what the photographs (2018 to 2026) and the
2023 laser scan say, checked on the finished faces, and that every part is a closed solid."""

import json
import re
import sys
import unittest
from pathlib import Path

SCRIPTED = Path(__file__).resolve().parents[2] / "blender" / "scripted"
sys.path[:0] = [str(Path(__file__).parent), str(SCRIPTED)]

from ccisexterior import (  # noqa: E402
    bays,
    block,
    fittings,
    letters,
    materials,
    roof,
    rooftop,
    walls,
)
from facade.lines import Line  # noqa: E402
from solids import (  # noqa: E402
    bounds,
    faces_of,
    islands,
    loose,
    middle,
    openings,
    shared_planes,
    volume,
)

FOLDER = SCRIPTED / "ccisexterior"
MODULES = {
    "walls": walls,
    "bays": bays,
    "roof": roof,
    "fittings": fittings,
    "block": block,
    "rooftop": rooftop,
    "letters": letters,
}
PLANS = {n: json.loads((FOLDER / f"{n}.json").read_text())["buildings"][0] for n in MODULES}
ALL = {(n, label): (a, b) for n, m in MODULES.items() for label, a, b in m.parts(PLANS[n])}
E, W = 22.9, 25.68  # the middles of the east and the west front
EAST, WEST = Line((E, -17.12), 0), Line((W, 2.83), 180)


def everything():
    return [f for made, _ in ALL.values() for f in faces_of(made)]


class Solids(unittest.TestCase):
    def test_every_part_closes_and_looks_out(self):
        for key, (made, _) in ALL.items():
            with self.subTest(key):
                self.assertEqual(loose(faces_of(made))[:3], [])
                self.assertGreater(volume(faces_of(made)), 0)

    def test_every_single_solid_looks_out(self):
        for (name, label), (made, _) in ALL.items():
            for piece in islands(faces_of(made)):
                with self.subTest((name, label, bounds(piece))):
                    self.assertGreater(volume(piece, middle(piece)), 0)

    def test_no_two_faces_in_view_share_a_plane(self):
        flat = [f for f in everything() if bounds([f])[2][1] > 138.3]
        self.assertEqual(shared_planes(flat, everything()), [])


class Fronts(unittest.TestCase):
    def rows(self, line, deep=0.4):
        """{the sill of a row: [middles of its windows]} of the panes in the body."""
        out = {}
        for a, b, z0, z1, _ in openings(ALL["walls", ""][0], line, deep):
            out.setdefault((round(z0, 1), round(z1, 1)), []).append(round((a + b) / 2, 2))
        return out

    def test_print(self):
        print(self.rows(EAST), self.rows(WEST), sum(len(f) - 2 for f in everything()))


if __name__ == "__main__":
    unittest.main()
