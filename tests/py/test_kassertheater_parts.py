"""All parts of the Kasser Theater without its arcades together: every solid closes, looks out and
has a material, no two faces that can be seen lie in one plane, and the whole stays light."""

import json
import math
import re
import sys
import unittest
from pathlib import Path

SRC = Path(__file__).resolve().parents[2] / "blender/scripted"
sys.path[:0] = [str(Path(__file__).parent), str(SRC)]

import geom  # noqa: E402
import supersede  # noqa: E402
from kasseraccess import terrace  # noqa: E402
from kassertheater.parts import MATERIALS, parts  # noqa: E402
from solids import (  # noqa: E402
    Mass,
    bounds,
    faces_of,
    islands,
    loose,
    middle,
    shared_planes,
    volume,
)
from test_kassertheater_house import PLAN  # noqa: E402


class Parts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parts = parts(PLAN)

    def test_every_material_is_in_the_table_and_every_name_fits(self):
        for label, pieces, _ in self.parts:
            self.assertLess(len("SW_Kasser_theater_house" + label), 64)
            for key, _ in pieces:
                self.assertIn(key.split()[-1], MATERIALS, label)

    def test_brackets_that_no_photograph_shows_say_so_in_their_name(self):
        made = {label: islands(faces_of(pieces)) for label, pieces, _ in self.parts}
        arms = [arms for lid in PLAN["lids"] for arms in lid.get("arms", [])]
        seen = sum(len(a["at"]) for a in arms if not a.get("unverified"))
        self.assertEqual(len(made["_lids"]), len(PLAN["lids"]) + seen)
        north = made["_north_brackets_UNVERIFIED"]
        self.assertEqual(len(north), 3)
        self.assertGreater(min(bounds(rings)[1][0] for rings in north), 51.8)  # the far side

    def test_every_solid_closes_and_looks_out(self):
        for label, pieces, _ in self.parts:
            for rings in islands(faces_of(pieces)):
                with self.subTest(label, at=bounds(rings)):
                    self.assertEqual(loose(rings), [])
                    self.assertGreater(volume(rings, middle(rings)), 0)

    def test_no_two_faces_in_view_share_a_plane(self):
        rings = [r for _, pieces, _ in self.parts for r in faces_of(pieces)]
        flat = [
            r
            for _, pieces, _ in self.parts
            for key, faces in pieces
            if key.split()[-1] != "tile" and not key.startswith("round")
            for r in faces
        ]
        self.assertEqual(shared_planes(flat, rings), [])

    def test_the_old_theatre_goes_and_its_neighbours_stay(self):
        rules = json.loads((SRC / "kassertheater/footprint.json").read_text())["supersede"]
        *whole, vents = supersede.check_volumes(rules["volumes"])
        names = [m for v in whole for m in v["meshes"]]
        self.assertEqual(len(names), len(set(names)))
        for part in ("roof (LiDAR", "walls_cf", "vestibule", "letters", "deck_door", "deck_lobby"):
            self.assertTrue(any(part in name for name in names), part)
        # the vents' ring lies inside the theatre, over its highest floor, and takes only them
        for x, y in vents["ring"]:
            dx, dy = x + 250.1, y + 46.7
            turn = math.radians(-14.223)
            s = dx * math.cos(turn) + dy * math.sin(turn)
            u = -dx * math.sin(turn) + dy * math.cos(turn)
            self.assertTrue(3.9 < s < 53.7 and 3.3 < u < 43.5, (s, u))
        self.assertGreater(vents["above"], 136.6)
        (stays,) = [re.compile(k) for k in vents["keep"]]
        for gone in ("Roof_vent Roof_vent_dark_metal", "el_vent_hoods ek_coping_metal"):
            self.assertIsNone(stays.search(gone))
        for kept in (
            "Red Hawk Deck by_rhd_concrete",
            "KZ_centre_infill North_RHD",
            "Roof_coping x",
        ):
            self.assertIsNotNone(stays.search(kept))

    def test_no_other_area_takes_the_new_theatre_out_of_its_tiles(self):
        """A volume with `scripted` works on this build's own tiles: where its ring lies over the
        theatre it has to keep the theatre's objects."""
        spots = [terrace.place(PLAN, s, u) for s in range(1, 64, 3) for u in range(1, 45, 3)]
        reach = 0
        for f in sorted(SRC.glob("*/footprint.json")):
            rules = json.loads(f.read_text()).get("supersede", {})
            for v in supersede.check_volumes(rules.get("volumes", [])):
                if not v.get("scripted") or "ring" not in v:
                    continue
                if not any(geom.inside(v["ring"], *p) for p in spots):
                    continue
                reach += 1
                for name in ("SW_Kasser_theater_house", "SW_Kasser_theater_arcades"):
                    kept = any(re.search(k, name) for k in v.get("keep", []))
                    self.assertTrue(kept, f"{f.parent.name} {v['name']} takes {name}")
        self.assertGreater(reach, 0)

    def test_the_terraces_north_side_ends_in_the_building(self):
        """The strip and the step along the terrace's north side end inside the wall's base
        course, so that no one looks into their open end."""
        plan = json.loads((SRC / "kasseraccess/footprint.json").read_text())
        t = next(b for b in plan["buildings"] if b["style"] == "kasser_access")
        (s, inner), (floor_end, step_end) = t["stair"]["strip"], t["stair"]["north"]
        solids = Mass([r for _, pieces, _ in self.parts for r in faces_of(pieces)])
        for u0, u1 in ((inner, floor_end), (floor_end, step_end)):
            for z in (131.2, 131.5, terrace.level(t, s + 0.01, (u0 + u1) / 2)):
                for u in (u0 + 0.01, (u0 + u1) / 2, u1 - 0.01):
                    self.assertTrue(solids.hold((s + 0.01, u, z)), (u, z))
                    self.assertFalse(solids.hold((s + 0.1, u, z)), (u, z))

    def test_the_whole_stays_light(self):
        faces = sum(len(r) - 2 for _, pieces, _ in self.parts for r in faces_of(pieces))
        rods = sum(len(rods) * 20 for _, _, rods in self.parts)
        self.assertLess(faces + rods, 34_000)


if __name__ == "__main__":
    unittest.main()
