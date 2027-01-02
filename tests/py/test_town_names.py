"""The places of Bloomfield that the viewer names."""

import importlib.util
import unittest
from pathlib import Path

KIT = Path(__file__).resolve().parents[2] / "tools" / "town" / "bloomfield" / "names.py"


class Names(unittest.TestCase):
    def test_halls_and_stations_are_named_and_shops_are_not(self):
        spec = importlib.util.spec_from_file_location("town_names", KIT)
        kit = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(kit)
        ring = [[[0, 0], [20, 0], [20, 10], [0, 10]], 50]
        rows = [
            {"id": "1", "name": "Knox Hall", "use": "college", "low": 41.5, "body": [ring]},
            {"id": "2", "name": "A Shoe Shop", "use": "yes", "low": 41.5, "body": [ring]},
            {
                "id": "3",
                "name": "Christ Episcopal Church",
                "use": "yes",
                "low": 41.5,
                "body": [ring],
            },
            {"id": "4", "use": "college", "low": 41.5, "body": [ring]},
        ]
        got = kit.places(rows, [("Bloomfield station", 5.0, 7.0, 40.0)], (0.0, -7040.0))
        self.assertEqual(
            [p["name"] for p in got],
            ["Bloomfield station", "Christ Episcopal Church", "Knox Hall"],
        )
        self.assertEqual((got[2]["x"], got[2]["z"]), (10.0, 7035.0))
        self.assertEqual([p.get("use") for p in got], [None, "church", "college"])
        self.assertEqual((got[0]["x"], got[0]["z"]), (5.0, 7033.0))
        self.assertEqual((got[0]["floor"], got[2]["floor"]), (40.0, 41.5))
        self.assertAlmostEqual(got[2]["r"], 8.0, delta=0.1)
        library = {"id": "5", "name": "Library", "use": "college", "low": 41.5, "body": [ring]}
        (got,) = kit.places([library], [], (0.0, -7040.0))
        self.assertEqual((got["name"], got["use"]), ("College library", "library"))
        church = {"id": "1071175226", "name": "A Church", "use": "yes", "low": 42.0, "body": [ring]}
        (got,) = kit.places([church], [], (0.0, -7040.0))
        self.assertEqual(got["foot"], {"x": 84.3, "z": 6813.5})
        self.assertTrue(got["built"]["source"].startswith("https://"))
        (got,) = kit.places([], [], (0.0, -7040.0), [("Six Points", -21.0, -355.0, 38.1)])
        self.assertEqual(
            (got["name"], got["kind"], got["z"]), ("Six Points", "intersection", 7395.0)
        )
        rows = [{"id": "1238417689", "use": "church", "low": 41.0, "body": [ring]}]
        green = ("Bloomfield Town Green", 49.0, 30.0, 42.0)
        got = kit.places(rows, [], (0.0, -7040.0), parks=[green])
        self.assertEqual(
            [(p["name"], p["kind"]) for p in got],
            [("Bloomfield Town Green", "landmark"), ("Sacred Heart Church", "building")],
        )
        self.assertEqual(got[0]["tags"], {"alt_name": "park"})
        town = {"id": "1202455691", "use": "government", "low": 37.0, "body": [ring]}
        (got,) = kit.places([town], [], (0.0, -7040.0))
        self.assertEqual(
            (got["name"], got["tags"]),
            ("Bloomfield Municipal Building", {"alt_name": "Bloomfield Town Hall"}),
        )
        hall = ("Annex", "building", 157.8, -549.5, 37.0, 21)
        (got,) = kit.places([], [], (0.0, -7040.0), halls=[hall])
        self.assertEqual(
            (got["kind"], got["x"], got["z"], got["floor"], got["r"]),
            ("building", 157.8, 7589.5, 37.0, 21),
        )


if __name__ == "__main__":
    unittest.main()
