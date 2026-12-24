"""The places builder shows the university's own name where OpenStreetMap has another."""

import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "places"))

import build_places  # noqa: E402


class Area(unittest.TestCase):
    def test_the_highway_past_the_campus_is_not_the_campus(self):
        # the same line as FRAME in viewer/schedule.js: nobody walks along US 46 out there
        js = (ROOT / "viewer/schedule.js").read_text()
        found = re.search(r"FRAME = \{ x1: (-?\d+), z0: (-?\d+) \}", js)
        self.assertEqual(build_places.CAMPUS_END, (float(found[1]), float(found[2])))
        with tempfile.TemporaryDirectory() as d:
            main = Path(d) / "models/main"
            main.mkdir(parents=True)
            for name in ("t_0_0", "sw_t_-1_9", "sw_interchangepjph_t_9_7", "sw_x_t_-3_11"):
                (main / f"{name}.glb").touch()
            self.assertEqual(build_places.load_tiles(Path(d)), [(-80.0, -1520.0), (80.0, -80.0)])
            (main / "sw_interchangepdph_t_3_7.glb").touch()
            self.assertEqual(len(build_places.load_tiles(Path(d))), 3)
            self.assertEqual(len(build_places.load_tiles(Path(d), without=("interchange",))), 2)


class Names(unittest.TestCase):
    def test_the_college_of_communication_and_media_has_its_own_name(self):
        tags = {"name": "School of Communication and Media"}
        self.assertEqual(
            build_places.place_name("way", 1188721159, tags), "College of Communication and Media"
        )
        self.assertEqual(build_places.place_name("way", 1, {"name": " Life Hall "}), "Life Hall")

    def test_the_published_places_carry_the_overrides(self):
        places = json.loads((ROOT / "viewer" / "places.json").read_text())
        items = places["places"] if isinstance(places, dict) else places
        by_osm = {p.get("osm"): p["name"] for p in items}
        for osm, name in build_places.NAMES.items():
            self.assertEqual(by_osm[osm], name)

    def test_no_published_place_is_gone(self):
        places = json.loads((ROOT / "viewer" / "places.json").read_text())["places"]
        self.assertEqual({p["osm"] for p in places} & set(build_places.DEMOLISHED), set())


if __name__ == "__main__":
    unittest.main()
