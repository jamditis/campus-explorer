"""The pins of the web export: tools/web-export/plan_pins.py."""

import json
import struct
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools" / "web-export"))

import plan_pins  # noqa: E402


def glb(folder, *names):
    text = json.dumps({"asset": {"version": "2.0"}, "nodes": [{"name": n} for n in names]})
    body = text.encode().ljust((len(text) + 3) // 4 * 4)
    path = Path(folder) / "t_0_0.glb"
    path.write_bytes(
        struct.pack("<4sIIII", b"glTF", 2, 20 + len(body), len(body), 0x4E4F534A) + body
    )
    return path


class Pins(unittest.TestCase):
    def test_a_pin_moves_an_object_or_leaves_it_out(self):
        plan = {"a": {"objects": ["roof", "door"]}, "b": {"objects": []}}
        moved = plan_pins.apply(plan, {"roof": None, "door": "b", "gone": None})
        self.assertEqual(moved, 2)
        self.assertEqual(plan, {"a": {"objects": []}, "b": {"objects": ["door"]}})

    def test_a_tile_with_an_object_pinned_to_no_tile_is_refused(self):
        name = "WS456_CCIS_north_flagpoles_UNVERIFIED"
        self.assertIsNone(plan_pins.read_pins()[name])
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(plan_pins.main(["--check", str(glb(folder, "Life Hall roof"))]), 0)
            self.assertEqual(plan_pins.main(["--check", str(glb(folder, name + ".001"))]), 1)


if __name__ == "__main__":
    unittest.main()
