"""tools/places/build_trains.py: every day's trains at the campus station, from NJ Transit."""

import importlib.util
import io
import json
import pathlib
import unittest
import zipfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "tools" / "places" / "build_trains.py"
SPEC = importlib.util.spec_from_file_location("build_trains", SCRIPT)
build_trains = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(build_trains)

TRIPS = """route_id,service_id,trip_id,trip_headsign,direction_id,block_id
1,week,a,NEW YORK,0,6200
1,week,b,LITTLE FALLS,1,1001
1,week,c,NEW YORK,0,1070
1,week,d,MSU,1,6201
1,eve,e,NEW YORK,0,6200
2,week,f,DOVER,1,99
"""
STOP_TIMES = """trip_id,arrival_time,departure_time,stop_id,stop_sequence
a,04:40:00,04:40:00,38081,1
a,04:43:00,04:43:00,89,2
b,14:45:00,14:45:00,89,1
b,14:48:00,14:48:00,38081,2
b,14:54:00,14:55:00,72,3
c,06:12:00,06:13:00,72,1
c,06:19:00,06:21:00,38081,2
d,25:20:00,25:20:00,38081,2
e,04:40:00,04:40:00,38081,1
f,10:00:00,10:00:00,72,1
"""
DATES = """service_id,date,exception_type
week,20261229,1
week,20261230,1
eve,20261231,1
other,20270101,1
week,20270104,1
other,20270105,1
"""


def schedule():
    """Two weekdays, an eve with one train, a day without any, a weekday, a day past the last."""
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as z:
        for name, text in (("trips", TRIPS), ("stop_times", STOP_TIMES), ("calendar_dates", DATES)):
            z.writestr(f"{name}.txt", "\ufeff" + text)
    return zipfile.ZipFile(data)


class BuildTrains(unittest.TestCase):
    """The file's form is the one viewer/trains-math.js planDay reads."""

    def test_days_and_timetables(self):
        out = build_trains.service(schedule())
        self.assertEqual((out["from"], out["to"]), ("2026-12-29", "2027-01-04"))
        days = {"2026-12-29": 0, "2026-12-30": 0, "2026-12-31": 1, "2027-01-01": None}
        self.assertEqual(out["days"], days | {"2027-01-04": 0})
        week, eve = out["timetables"]
        self.assertEqual(week["east"], [280, 381])
        self.assertEqual(week["trains"]["east"], [[6200, 283, None], [1070, None, 373, 379]])
        self.assertEqual(week["west"], [888, 1520])
        self.assertEqual(week["trains"]["west"], [[1001, 885, 894], [6201, None, None]])
        self.assertEqual((eve["east"], eve["west"]), ([280], []))

    def test_the_town(self):
        calls = [
            ("1074", True, {"50": (599, 599), "19": (602, 602)}),
            ("204", True, {"50": (402, 402), "19": (405, 405)}),
            ("1003", False, {"19": (958, 958)}),
        ]
        out = build_trains.town_timetable(calls)
        self.assertEqual((out["east"], out["west"]), ([405, 602], [958]))
        self.assertEqual(out["trains"]["east"], [[204, 402], [1074, 599]])
        self.assertEqual(out["trains"]["west"], [[1003, None]])

    def test_the_committed_file(self):
        for name in ("service.json", "bloomfield-trains.json"):
            out = json.loads((ROOT / "viewer" / name).read_text())
            self.assertEqual(out["source"], build_trains.URL)
            self.assertGreaterEqual(len(out["timetables"][0]["east"]), 20)


if __name__ == "__main__":
    unittest.main()
