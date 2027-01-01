"""Build viewer/tracks.json, the four routes the viewer's trains run (viewer/trains.js).

The centrelines are the NJ Transit Montclair Line's ways in OpenStreetMap, the same ways the
modelled rails were built from. Which way leads where is OpenStreetMap's too: north of the campus
road bridge two crossovers join track 1 and track 2; east of the station's island platform runs the
single main track to Little Falls, west of it the track into Great Notch Yard. Rail-top heights
come from the modelled rails where the tiles have them, elsewhere from the USGS 3DEP 1 m bare-earth
DEM raised by the usual difference between the two.

Which of the two tracks a train takes is right-hand running (UNVERIFIED): OpenStreetMap numbers the
right-hand track of a westbound train 1, and the crossover for trains toward New York leads from the
main track to track 2, which fits, but no source here says so.

Usage (evidence stays outside the repository):
    node tools/evidence/dump_tiles.mjs DUMP -700 -450 200 1400
    python3 tools/places/build_tracks.py --cache DIR --dump DUMP

Output (three.js metres, the frame of places.json): routes.<name> = {points: flat [x, y, z, ...] in
the direction of travel, y the top of the rails; limits: [[metres from the start, m/s], ...], the
speed limits in OpenStreetMap from there on; rails: [from, to] metres, where the model has rails
(the viewer lays a plain track beyond them); stops: {heights, msu: {at: metres from the start,
side: the platform's side of a train running that way}}}. Data (c) OpenStreetMap contributors, ODbL
1.0. Heights: USGS 3DEP, public domain.
"""

from __future__ import annotations

import argparse
import array
import json
import math
import statistics
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_paths as bpaths  # noqa: E402
import build_places as bp  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
TRACK_1 = [1412391900, 313715850, 758461312]
TRACK_2 = [1412391899, 373812547]
MAIN = [758461311, 313715852, 313715853, 849360316, 1218607645, 313715851]
YARD = [1218607646, 758461313, 1218607643, 274639153, 758461310, 274639160]
OUT_CROSSOVER, IN_CROSSOVER, TRACK_2_NORTH = 758461316, 758461315, 758461314
# from the New York end to the far end; the two "in" routes are turned round at the end
ROUTES = {
    "outMain": TRACK_1 + MAIN,
    "outYard": TRACK_1 + [OUT_CROSSOVER] + YARD,
    "inMain": TRACK_2 + [IN_CROSSOVER, 758461312] + MAIN,
    "inYard": TRACK_2 + [TRACK_2_NORTH] + YARD,
}
CROSSOVER_MPH = 30  # not mapped: the lower of the limits either side (UNVERIFIED)
MPH = 0.44704
BRIDGES = [313715852, 274639153]  # rail over a road: the bare-earth DEM has the road below
STATION, HEIGHTS_EAST, HEIGHTS_WEST = 758461321, 313715859, 313715860  # platforms
STEP_M = 4.0  # sampling along a route
EASE_M = 6.0  # a mapped corner becomes a bend over about twice this length
STIFF = 1e4  # how much an even bend counts against the map beyond the modelled rails
HOLD = 1e6  # how much a modelled rail counts there: the line stays on it
TIES = 60.0  # and the modelled ties and ballast past the rails' north end, up to this northing:
TIES_Y = 1425.0  # the line stays within 0.3 m of them
THIN_M = 0.03  # how far a dropped point may be off
RAIL_REACH_M = 1.0  # a modelled rail this near the centreline belongs to it (rails are 0.75 m off)
BLEND_M = 150.0  # DEM heights ease onto the modelled rails' over this length
SMOOTH_M = 40.0  # half the window that evens out DEM heights along the line


def join(ways: list[list]) -> list:
    """Ways that share end points as one line, each turned to follow on from the one before."""
    out = list(ways[0])
    if len(ways) > 1 and out[-1] not in (ways[1][0], ways[1][-1]):
        out.reverse()
    for way in ways[1:]:
        if way[0] == out[-1]:
            out += way[1:]
        elif way[-1] == out[-1]:
            out += way[-2::-1]
        else:
            raise ValueError(f"no way on from {out[-1]}")
    return out


def lengths(pts: list) -> list[float]:
    """Distance along the line at each point, in plan."""
    s = [0.0]
    for a, b in zip(pts, pts[1:], strict=False):
        s.append(s[-1] + math.dist(a[:2], b[:2]))
    return s


def steps(pts: list, step: float) -> list:
    """The line sampled at even steps of at most `step`, both ends kept."""
    s = lengths(pts)
    n = max(1, math.ceil(s[-1] / step))
    out, k = [], 0
    for i in range(n + 1):
        d = s[-1] * i / n
        while k < len(s) - 2 and s[k + 1] < d:
            k += 1
        t = (d - s[k]) / ((s[k + 1] - s[k]) or 1)
        out.append(tuple(p + t * (q - p) for p, q in zip(pts[k], pts[k + 1], strict=True)))
    out[0], out[-1] = pts[0], pts[-1]
    return out


def ease(pts: list, step: float, reach: float) -> list:
    """Round the corners: each point becomes the mean of its neighbours within `reach` each way."""
    k = max(1, round(reach / step))
    out = []
    for i in range(len(pts)):
        m = min(k, i, len(pts) - 1 - i)
        near = pts[i - m : i + m + 1]
        out.append(tuple(sum(p[j] for p in near) / len(near) for j in range(len(pts[0]))))
    return out


def weights(line: list, s: list[float], rails: list[float]) -> list[float]:
    """How much the map counts at each point of a line for `curve`, by what the model has there."""
    first, last = rails
    return [
        HOLD if first - 8 <= m <= last + 8 else TIES if 1200 < p[1] < TIES_Y and p[0] > -60 else 1.0
        for p, m in zip(line, s, strict=True)
    ]


def curve(pts: list, weight: list[float]) -> list:
    """A line at even steps with its corners out: as near to the map, each point with its `weight`,
    as the least change of its curvature lets it be; its ends stay. The map draws a curve as
    straight pieces of 40 m with a corner of 3 to 7 degrees between them, and a train would turn
    at each.
    """
    w = np.array(weight, dtype=float)
    w[[0, -1]] = HOLD
    d = np.diff(np.eye(len(pts)), 3, axis=0)
    out = np.linalg.solve(np.diag(w) + STIFF * d.T @ d, w[:, None] * np.array(pts))
    return [tuple(map(float, p)) for p in out]


def thin(pts: list, tol: float) -> list[int]:
    """Douglas-Peucker over (x, y, height): the indices kept, no dropped point more than `tol` off
    the straight run between its neighbours, across or in height.
    """
    keep, stack = {0, len(pts) - 1}, [(0, len(pts) - 1)]
    s = lengths(pts)
    while stack:
        i, j = stack.pop()
        best, at = tol, None
        for k in range(i + 1, j):
            t = (s[k] - s[i]) / ((s[j] - s[i]) or 1)
            d = math.dist(pts[k], [a + t * (b - a) for a, b in zip(pts[i], pts[j], strict=True)])
            if d > best:
                best, at = d, k
        if at is not None:
            keep.add(at)
            stack += [(i, at), (at, j)]
    return sorted(keep)


def fill(values: list[float | None]) -> list[float]:
    """Unknown values set on the straight line between the known ones beside them."""
    known = [i for i, v in enumerate(values) if v is not None]
    out = []
    for i, v in enumerate(values):
        if v is not None:
            out.append(v)
            continue
        a = max((k for k in known if k < i), default=known[0])
        b = min((k for k in known if k > i), default=known[-1])
        t = (i - a) / (b - a) if b != a else 0
        out.append(values[a] + t * (values[b] - values[a]))
    return out


def rail_top(rail: list, ground: list[float], s: list[float], blend: float) -> list[float]:
    """Rail-top heights: the modelled rails' where there are any; elsewhere the ground raised by
    the usual (median) difference, eased over `blend` metres onto the modelled rails' own end.
    """
    diff = {i: r - g for i, (r, g) in enumerate(zip(rail, ground, strict=True)) if r is not None}
    usual = statistics.median(diff.values())
    out = []
    for i, g in enumerate(ground):
        if i in diff:
            out.append(rail[i])
            continue
        near = min(diff, key=lambda k: abs(s[k] - s[i]))
        w = max(0.0, 1 - abs(s[near] - s[i]) / blend)
        out.append(g + usual + w * (diff[near] - usual))
    return out


def modelled_rails(dump: Path) -> list[tuple[float, float, float]]:
    """Corner points of the rail meshes in a tile dump (tools/evidence/dump_tiles.mjs)."""
    entries = json.loads((dump / "tiles.json").read_text())["entries"]
    pts = []
    with open(dump / "tiles.bin", "rb") as f:
        for e in entries:
            name = e["mesh"]
            if name.startswith("Rail ties") or not name.startswith(("Rail ", "MH Rail r")):
                continue
            f.seek(e["offset"] * 36)
            a = array.array("f")
            a.frombytes(f.read(e["tris"] * 36))
            pts += zip(a[0::3], a[1::3], a[2::3], strict=True)
    return pts


def rail_heights(line: list, rails: list) -> list[float | None]:
    """The top of the modelled rails at each point of the line, None where there are none."""
    cells: dict[tuple[int, int], list] = {}
    for p in rails:
        cells.setdefault((int(p[0] // STEP_M), int(p[1] // STEP_M)), []).append(p)
    s, tops = lengths(line), {}  # the rail meshes' cross-sections: metres along the line -> top
    for i, (x, y) in enumerate(line):
        a, b = line[max(0, i - 1)], line[min(len(line) - 1, i + 1)]
        n = math.dist(a, b)
        ux, uy = (b[0] - a[0]) / n, (b[1] - a[1]) / n
        cx, cy = int(x // STEP_M), int(y // STEP_M)
        for p in (q for j in range(9) for q in cells.get((cx - 1 + j // 3, cy - 1 + j % 3), [])):
            along = (p[0] - x) * ux + (p[1] - y) * uy
            across = (p[0] - x) * uy - (p[1] - y) * ux
            if abs(along) <= STEP_M / 2 and abs(across) < RAIL_REACH_M:
                k = round((s[i] + along) * 2) / 2
                tops[k] = max(tops.get(k, p[2]), p[2])
    # the foot of a rail is 0.17 m under its top: a section where only foot corners were in reach
    # stands that much under its neighbours and is left out
    at = sorted(tops)
    good = [k for k in at if tops[k] > max(tops[j] for j in at if abs(j - k) < 6) - 0.12]
    out = []
    for d in s:
        a = max((k for k in good if k <= d), default=None)
        b = min((k for k in good if k >= d), default=None)
        if a is None or b is None or b - a > 4 * STEP_M:
            out.append(None)
        else:
            out.append(tops[a] + (d - a) / ((b - a) or 1) * (tops[b] - tops[a]))
    return out


def rail_span(found: list[float | None], s: list[float], back: bool) -> list[float]:
    """Where the modelled rails begin and end, in metres of a line run forward or `back`."""
    at = [m for m, h in zip(s, found, strict=True) if h is not None]
    first, last = (s[-1] - at[-1], s[-1] - at[0]) if back else (at[0], at[-1])
    return [round(first, 1), round(last, 1)]


def stop(line: list, platform: list) -> dict:
    """Where a train stops: the middle of the platform beside the line, and on which side it is."""
    ring = platform[0] == platform[-1]
    body = steps(platform, 5)[: -1 if ring else None]
    mid = [sum(p[k] for p in body) / len(body) for k in (0, 1)]
    s = lengths(line)
    i = min(range(1, len(line) - 1), key=lambda k: math.dist(line[k][:2], mid))
    a, b = line[i - 1], line[i + 1]
    cross = (b[0] - a[0]) * (mid[1] - a[1]) - (b[1] - a[1]) * (mid[0] - a[0])
    return {"at": round(s[i], 1), "side": "left" if cross > 0 else "right"}


def speed_limits(spans: list[tuple[float, float]], back: bool) -> list[list[float]]:
    """(length, limit) of the ways of a line as [from, limit] steps in the direction of travel."""
    out, at = [], 0.0
    for length, limit in reversed(spans) if back else spans:
        if not out or out[-1][1] != limit:
            out.append([round(at, 1), limit])
        at += length
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--cache", type=Path, required=True, help="raw OSM and DEM answers")
    parser.add_argument("--dump", type=Path, required=True, help="dump_tiles.mjs output folder")
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--out", type=Path, default=REPO / "viewer" / "tracks.json")
    args = parser.parse_args(argv)
    if REPO in args.cache.resolve().parents:
        parser.error("--cache must be outside the repository")

    fetcher, data = bp.Fetcher(args.cache, args.offline), bp.OsmData()
    wanted = {w for r in ROUTES.values() for w in r} | {STATION, HEIGHTS_EAST, HEIGHTS_WEST}
    for way in sorted(wanted):
        data.add(fetcher.get(f"/way/{way}/full", f"way_{way}_full") or b"<osm/>")

    def shape(way):  # model metres: x east, y north
        ll = [data.nodes[n] for n in data.ways[way]]
        return [(x, -z) for x, z in (bp.to_local(lat, lon) for lat, lon in ll)]

    rails = modelled_rails(args.dump)
    heights = bpaths.Heights(args.cache, args.offline)
    routes = {}
    for name, ways in ROUTES.items():
        line = ease(steps(join([shape(w) for w in ways]), STEP_M), STEP_M, EASE_M)
        ground = heights.sample([bp.from_local(x, -y) for x, y in line])
        for way in BRIDGES:
            span = shape(way)
            mid = [(span[0][k] + span[-1][k]) / 2 for k in (0, 1)]
            reach = math.dist(span[0], span[-1]) / 2 + 12  # the abutments' slopes too
            ground = [
                None if math.dist(p, mid) < reach else g for p, g in zip(line, ground, strict=True)
            ]
        s = lengths(line)
        ground = [v[0] for v in ease([(g,) for g in fill(ground)], STEP_M, SMOOTH_M)]
        found = rail_heights(line, rails)
        line = curve(line, weights(line, s, rail_span(found, s, False)))
        top = rail_top(found, ground, s, BLEND_M)
        top = [v[0] for v in ease([(t,) for t in top], STEP_M, 8)]
        pts = [(x, y, h) for (x, y), h in zip(line, top, strict=True)]
        if name.startswith("in"):
            pts.reverse()
        pts = [pts[i] for i in thin(pts, THIN_M)]
        spans = []
        for way in ways:
            mph = data.way_tags[way].get("maxspeed", f"{CROSSOVER_MPH} mph")
            spans.append((lengths(shape(way))[-1], round(float(mph.split()[0]) * MPH, 1)))
        routes[name] = {
            "limits": speed_limits(spans, name.startswith("in")),
            "points": [v for x, y, h in pts for v in (round(x, 2), round(h, 2), round(-y, 2))],
            "rails": rail_span(found, s, name.startswith("in")),
            "stops": {
                "heights": stop(
                    steps(pts, 1), shape(HEIGHTS_EAST if name.startswith("out") else HEIGHTS_WEST)
                ),
                "msu": stop(steps(pts, 1), shape(STATION)),
            },
        }
        print(f"{name}: {s[-1]:.0f} m, {len(pts)} points", file=sys.stderr)

    fetched = sorted(fetcher.fetched_dates)
    out = {
        "about": "NJ Transit Montclair Line, the routes trains run past the campus, in the "
        "direction of travel; y is the top of the rails. out: from New York; in: toward New York. "
        "Main: the single main track to and from Little Falls; Yard: the track to and from Great "
        "Notch Yard. Right-hand running UNVERIFIED (tools/places/build_tracks.py).",
        "source": "OpenStreetMap ways; heights from the modelled rails, beyond them USGS 3DEP",
        "licence": "Data (c) OpenStreetMap contributors, ODbL 1.0; 3DEP public domain",
        "fetched": fetched[-1],
        "frame": bp.FRAME,
        "routes": routes,
    }
    args.out.write_text(json.dumps(out, separators=(",", ":")) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
