"""Write viewer/service.json: the trains of every day at Montclair State University station.

    python3 tools/places/build_trains.py [--zip rail_data.zip]

Source: NJ Transit's open rail schedule (GTFS, no login). It says for each date which trips run,
so weekends, holidays and early closings are the real ones. Days that run the same trains share
one timetable: the first is the ordinary weekday's. Run it again when NJ Transit gives out a new
schedule: past the file's last day the viewer goes by the ordinary weekday.
"""

import argparse
import csv
import datetime
import io
import json
import pathlib
import urllib.request
import zipfile
from collections import defaultdict

URL = "https://www.njtransit.com/rail_data.zip"
OUT = pathlib.Path(__file__).resolve().parents[2] / "viewer" / "service.json"
# stop_id of this station, Montclair Heights and Little Falls
STATION, HEIGHTS, FALLS = "38081", "89", "72"
ABOUT = (
    "The trains of every day at Montclair State University station, from NJ Transit's open rail "
    "schedule (GTFS). Written by tools/places/build_trains.py. Times are minutes after midnight "
    "of the service day (past 1440 is after midnight). East: trains leaving toward Newark, "
    "Hoboken and New York; west: trains arriving from New York. trains: one row for each time, in"
    " the same order: train number, minute at Montclair Heights (null: does not stop there), "
    "minute at Little Falls (null: begins or ends here) and, for a train from Little Falls, the "
    "minute it arrives here. days: which timetable a date runs, null for none; the first is the "
    "ordinary weekday's."
)


def table(archive, name):
    """The rows of one file of the schedule, as dictionaries."""
    return csv.DictReader(io.TextIOWrapper(archive.open(name), "utf-8-sig"))


def minute(text):
    """Minutes after midnight of the service day for "25:20:00": past 1440 is after midnight."""
    hours, minutes, _ = text.split(":")
    return int(hours) * 60 + int(minutes)


def timetable(calls):
    """One day's trains in the form trains-math.js planDay reads.

    `calls`: [(train, whether it goes toward New York, {stop: (arrives, leaves)})].
    """
    out = {"east": [], "west": [], "trains": {"east": [], "west": []}}
    for east in (True, False):
        way, rows = "east" if east else "west", []
        for train, toward, stops in calls:
            if toward != east:
                continue
            here, heights, falls = (stops.get(s) for s in (STATION, HEIGHTS, FALLS))
            row = [int(train), heights and heights[1], falls and falls[1 if east else 0]]
            if east and falls:
                row.append(here[0])
            rows.append((here[1 if east else 0], row))
        rows.sort(key=lambda r: (r[0], r[1][0]))
        out[way], out["trains"][way] = [r[0] for r in rows], [r[1] for r in rows]
    return out


def service(archive):
    """{ from, to, timetables, days }: the timetables, and which of them each date runs."""
    trips = {t["trip_id"]: t for t in table(archive, "trips.txt")}
    stops = defaultdict(dict)
    for r in table(archive, "stop_times.txt"):
        if r["stop_id"] in (STATION, HEIGHTS, FALLS):
            at = minute(r["arrival_time"]), minute(r["departure_time"])
            stops[r["trip_id"]][r["stop_id"]] = at
    calls = defaultdict(list)
    for trip, at in stops.items():
        if STATION in at:
            t = trips[trip]
            calls[t["service_id"]].append((t["block_id"], t["direction_id"] == "0", at))
    running, dates = defaultdict(list), set()
    for c in table(archive, "calendar_dates.txt"):
        dates.add(c["date"])
        if c["exception_type"] == "1":
            running[c["date"]] += calls.get(c["service_id"], [])
    seen = defaultdict(list)
    for date in sorted(dates):
        trains = running[date]
        seen[json.dumps(timetable(trains)) if trains else None].append(date)
    last = max(d for k, days in seen.items() if k for d in days)
    # after the line's last day the schedule is not out yet
    closed = [d for d in seen.pop(None, []) if d < last]
    kinds = sorted(seen, key=lambda k: -len(seen[k]))  # the ordinary weekday is the most common
    iso = "{0[0]}{0[1]}{0[2]}{0[3]}-{0[4]}{0[5]}-{0[6]}{0[7]}".format
    days = {iso(d): i for i, k in enumerate(kinds) for d in seen[k]} | {
        iso(d): None for d in closed
    }
    return {
        "from": iso(min(dates)),
        "to": iso(last),
        "timetables": [json.loads(k) for k in kinds],
        "days": dict(sorted(days.items())),
    }


def main():
    """Fetch the schedule (or read `--zip`) and write the file."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--zip", type=pathlib.Path, help="a schedule already fetched")
    args = parser.parse_args()
    if args.zip:
        data = args.zip.read_bytes()
    else:
        request = urllib.request.Request(URL, headers={"User-Agent": "places-builder/1.0"})
        with urllib.request.urlopen(request, timeout=120) as answer:
            data = answer.read()
    found = service(zipfile.ZipFile(io.BytesIO(data)))
    if not found["timetables"] or len(found["timetables"][0]["east"]) < 20:
        raise SystemExit("the schedule has no ordinary weekday at this station: nothing written")
    out = {"about": ABOUT, "source": URL, "fetched": datetime.date.today().isoformat(), **found}
    text = json.dumps(out, indent=1)
    for i, t in enumerate(found["timetables"]):  # one timetable on one line
        long = json.dumps(t, indent=1).replace("\n", "\n  ")
        text = text.replace(long, json.dumps(t, separators=(",", ":")), 1)
        days = sum(v == i for v in found["days"].values())
        print(f"timetable {i}: {len(t['east'])} east, {len(t['west'])} west, {days} days")
    OUT.write_text(text + "\n")
    print(f"{OUT.name}: {found['from']} to {found['to']}, {OUT.stat().st_size} bytes")


if __name__ == "__main__":
    main()
