"""Bohn Hall's shapes: closed solids that look out, no two faces in view in one plane, a budget of
triangles, and as many windows on every side as the photographs show."""

import unittest

from bohnhall_parts import NAMES, made, plan

import solids  # isort: skip
from facade import blocks  # isort: skip

GROUND = 131.0  # the drive; the slope in the east lies lower and shows plain walls only
FLAT = {("rooftop", "net")}  # netting without a thickness


class Shapes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.made = {name: made(name) for name in NAMES}

    def test_every_part_is_closed_and_looks_out(self):
        for name, parts in self.made.items():
            for label, pieces, _ in parts:
                with self.subTest(name + label):
                    self.assertEqual(solids.loose(solids.faces_of(pieces)), [])
                    thick = [(k, f) for k, f in pieces if (name, k) not in FLAT]
                    for body in solids.islands(solids.faces_of(thick)):
                        inside = solids.middle(body)
                        self.assertGreater(solids.volume(body, inside), 0, body[0])

    def test_no_two_faces_in_view_share_a_plane(self):
        pieces = [q for parts in self.made.values() for _, made, _ in parts for q in made]
        every = [ring for _, faces in pieces for ring in faces]
        flat = [ring for k, faces in pieces if not k.startswith("round") for ring in faces]
        flat = [ring for ring in flat if max(v[2] for v in ring) > GROUND + 0.05]
        shared = [at for at in solids.shared_planes(flat, every) if at[2] > GROUND]
        self.assertEqual(shared, [])

    def test_the_budget_of_triangles(self):
        count = 0
        for parts in self.made.values():
            for _, pieces, rods in parts:
                count += sum(len(ring) - 2 for _, faces in pieces for ring in faces)
                count += 24 * len(rods)
        self.assertLess(count, 110000)


class Openings(unittest.TestCase):
    """The windows of a wall: panes in one opening of the grid count as one."""

    def count(self, name, label, side):
        q = next(q for q in plan(name)["shells"] if q["label"] == label)
        line, long = blocks.side(q["ring"], q["names"][side])
        pieces = next(made_ for at, made_, _ in made(name) if at == label)
        found, bar = set(), plan(name)["g"]["bar"]
        for ring in solids.faces_of(pieces, "glass"):
            on = [line.reach(p[:2]) for p in ring]
            if all(0 < d < 0.7 for _, d in on) and all(bar / 2 < a < long for a, _ in on):
                found.add(round(max(p[2] for p in ring), 2))
        return found

    def test_the_rows_of_every_side(self):
        rows = {
            ("tower", "west"): (("_high_body", "_low_body"), 10),
            ("tower", "grid"): (("_high_body", "_low_body"), 10),
            ("tower", "slot"): (("_high_body", "_low_body"), 10),
            ("tower", "stack"): (("_high_body", "_low_body"), 10),
            ("tower", "block"): (("_high_body",), 5),
            ("southwing", "grid"): (("_body",), 4),
            ("southwing", "west"): (("_body",), 4),
            ("northwing", "east"): (("_body",), 8),
            ("northwing", "west"): (("_court_grid",), 7),
            ("dining", "west"): (("_west_front",), 2),
        }
        for (name, side), (labels, count) in rows.items():
            with self.subTest(name + " " + side):
                found = set()
                for label in labels:
                    found |= self.count(name, label, side)
                self.assertEqual(len(found), count)

    def test_the_letters_are_eight_plates(self):
        pieces = next(q for at, q, _ in made("entrance") if at == "_letters")
        self.assertEqual(len(solids.islands(solids.faces_of(pieces))), 8)


if __name__ == "__main__":
    unittest.main()
