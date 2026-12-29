"""Write schedule.js: when each train stops at Montclair State University by the open schedule.

    curl -O https://content.njtransit.com/sites/default/files/developers-resources/rail_data.zip
    python3 tools/live-trains/build_schedule.py rail_data.zip

Run it again when NJ Transit changes the timetable.
"""

import csv
import io
import json
import sys
import zipfile
from pathlib import Path

STATION = "38081"


def rows(archive, name):
    return csv.DictReader(io.TextIOWrapper(archive.open(name), "utf-8-sig"))


def main(path):
    with zipfile.ZipFile(path) as archive:
        train = {r["trip_id"]: r["block_id"] for r in rows(archive, "trips.txt")}
        times = {}
        for r in rows(archive, "stop_times.txt"):
            if r["stop_id"] != STATION:
                continue
            h, m, s = map(int, r["departure_time"].split(":"))
            number, seconds = train[r["trip_id"]], h * 3600 + m * 60 + s
            if times.setdefault(number, seconds) != seconds:
                sys.exit(f"train {number} has two times at the station: schedule.js holds one")
    if not times:
        sys.exit(f"no train stops at {STATION}")
    table = json.dumps(dict(sorted(times.items())), indent=2)
    Path(__file__).with_name("schedule.js").write_text(
        "// Written by build_schedule.py from NJ Transit's open schedule. Do not edit by hand.\n"
        "// Train number: seconds from the start of its service day to its stop at the station.\n"
        f"export const SCHEDULE = {table};\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main(sys.argv[1])
