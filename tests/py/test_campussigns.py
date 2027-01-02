"""The signs of the campus: that each stands on the ground it was given, that its words lie inside
its board and can be read from in front, and that what no photograph shows says so."""

import json
import sys
import types
import unittest
from pathlib import Path

SCRIPTED = Path(__file__).resolve().parents[2] / "blender" / "scripted"
sys.path[:0] = [str(Path(__file__).parent), str(SCRIPTED)]
for _name in ("bmesh", "bpy", "mathutils", "kit", "ground"):
    sys.modules.setdefault(_name, types.ModuleType(_name))
for _name in ("sheet_material", "sheet_uvs"):  # the facades' mesh maker takes them by name
    if not hasattr(sys.modules["ground"], _name):
        setattr(sys.modules["ground"], _name, None)

from campussigns import materials, model  # noqa: E402

PLAN = json.loads((SCRIPTED / "campussigns" / "signs.json").read_text())["buildings"][0]
ROWS = {v["name"]: v for v in PLAN["signs"]}
MADE = {
    v["name"]: dict(faces)
    for v, (_, faces, _) in zip(PLAN["signs"], model.pieces(PLAN), strict=True)
}


def heights(faces):
    return [p[2] for f in faces for p in f]


class Signs(unittest.TestCase):
    def test_every_sign_has_a_name_of_its_own_and_a_known_kind(self):
        self.assertEqual(len(ROWS), len(PLAN["signs"]))
        for v in PLAN["signs"]:
            self.assertIn(v["kind"], model.KINDS)

    def test_a_standing_sign_reaches_the_ground(self):
        for name, v in ROWS.items():
            if v["kind"] in ("names", "marquee", "plate"):  # on a wall or a lamp post
                continue
            low = min(z for faces in MADE[name].values() for z in heights(faces))
            with self.subTest(name):
                self.assertLessEqual(low, v["at"][2] + 0.02)
                self.assertGreater(low, v["at"][2] - 1.0)

    def test_every_material_is_known(self):
        used = {k for faces in MADE.values() for k in faces}
        self.assertLessEqual(used, set(materials.MATERIALS))

    def test_the_signs_stay_light(self):
        every = [f for made in MADE.values() for faces in made.values() for f in faces]
        self.assertLess(sum(len(f) - 2 for f in every), 24000)

    def test_a_place_that_was_worked_out_says_so(self):
        labels = [label for label, _, _ in model.pieces(PLAN)]
        for v, label in zip(PLAN["signs"], labels, strict=True):
            self.assertEqual(label.endswith("_UNVERIFIED"), bool(v.get("unverified")))


if __name__ == "__main__":
    unittest.main()
