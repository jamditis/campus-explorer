"""A paving with a tone of its own: a surface's `colour`, and the name of its material."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "blender" / "scripted"))

import layout  # noqa: E402

SQUARE = [[0, 0], [20, 0], [20, 20], [0, 20]]


def surface(kind="pavers", **more):
    return dict(name="Drive", kind=kind, ring=SQUARE, **more)


class Tone(unittest.TestCase):
    def test_paving_beds_and_stones_take_a_colour_of_their_own(self):
        for kind in ("pavers", "flagstone", "concrete", "concrete_worn", "river_stone", "mulch"):
            layout.check_surface(surface(kind, colour="#75625a"))

    def test_a_colour_the_viewer_would_not_show_is_an_error(self):
        # lawn and water get their colour from the viewer, asphalt and turf from the paint sheets
        for kind in ("lawn", "water", "asphalt", "turf"):
            with self.assertRaises(ValueError):
                layout.check_surface(surface(kind, colour="#75625a"))

    def test_a_colour_is_six_hex_digits(self):
        for bad in ("75625a", "#75625", "brown", "#75625g", 7):
            with self.assertRaises(ValueError):
                layout.check_surface(surface(colour=bad))

    def test_the_material_is_named_after_the_colour(self):
        self.assertEqual(layout.tone(surface()), "base")
        self.assertEqual(layout.tone(surface(colour="#75625A")), "75625a")
        self.assertEqual(layout.tone(surface(colour="#75625a")), "75625a")

    def test_pavers_in_herringbone_say_so_in_their_material(self):
        # the viewer draws the bond it finds in the name; plain pavers lie in running bond
        for kind in ("pavers", "brick_pavers"):
            s = surface(kind, bond="herringbone")
            layout.check_surface(s)
            self.assertEqual(layout.tone(s), "herringbone")
        self.assertEqual(
            layout.tone(surface(bond="herringbone", colour="#75625a")), "herringbone_75625a"
        )

    def test_octagons_say_so_too(self):
        s = surface("pavers", bond="octagon", colour="#998880")
        layout.check_surface(s)
        self.assertEqual(layout.tone(s), "octagon_998880")

    def test_the_viewer_draws_every_bond(self):
        table = (ROOT / "viewer/surfaces.js").read_text()
        for bond in {b for words in layout.BONDS.values() for b in words}:
            base = "concrete" if bond == "aggregate" else "pavers"
            picture = "gravel" if bond == "aggregate" else bond
            self.assertRegex(table, rf"(?m)^  {bond}: \{{ of: '{base}', picture: '{picture}'")
            self.assertIn(f"['{base}', /{bond}/i, '{bond}']", table)

    def test_a_bond_the_viewer_does_not_draw_is_an_error(self):
        for kind, bond in (
            ("concrete", "herringbone"),
            ("pavers", "basket"),
            ("brick", "running"),
            ("brick_pavers", "octagon"),
        ):
            with self.assertRaises(ValueError):
                layout.check_surface(surface(kind, bond=bond))

    def test_the_strips_of_a_plan_are_checked_too(self):
        plan = dict(
            footprint=SQUARE,
            strips=[dict(name="Walk", kind="lawn", centre=[[1, 1], [9, 1]], width=2)],
        )
        plan["strips"][0]["colour"] = "#112233"
        with tempfile.TemporaryDirectory() as t:
            (Path(t) / "plan.json").write_text(json.dumps(plan))
            with self.assertRaises(ValueError):
                layout.load(t)
            plan["strips"][0]["kind"] = "concrete"
            (Path(t) / "plan.json").write_text(json.dumps(plan))
            self.assertEqual(layout.tone(layout.load(t)["surfaces"][0]), "112233")


if __name__ == "__main__":
    unittest.main()
