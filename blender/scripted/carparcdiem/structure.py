"""The bare structure of CarParc Diem: seven storeys on double tees, one ramp a storey in the middle
bay between two walls with openings. The closed levels (levels.py) and the roof (roof.py) are built
alike and take it from here.

Pure: faces are rings of (s, u, z) that look out; s runs north along the east front, u west from it.
A level is given by its number, 0 for the lowest; its height is the one along the outer walls.
"""

import json
from itertools import pairwise
from pathlib import Path

from facade import blocks, litewall, plates
from facade.lines import Line


def read():
    """The numbers: structure.json, which has no building of its own."""
    return json.loads((Path(__file__).parent / "structure.json").read_text())["structure"]


def between(knots, x):
    """The height over x of the straight pieces through the `knots`."""
    for (x0, y0), (x1, y1) in pairwise(knots):
        if x <= x1:
            return y0 + (y1 - y0) * max(0.0, x - x0) / (x1 - x0)
    return knots[-1][1]


def fall(d, s, u):
    """How far a flat floor lies under its level: nothing along the outer walls, and most between
    the two lines beside the ramp walls."""
    (e, w), (first, last) = d["crest"], d["valleys"]
    part = min(1.0, max(0.0, (u - e) / (first - e), 0.0), max(0.0, (w - u) / (w - last)))
    return part * between(d["valley"], s)


def ramp_line(d, n):
    """The ramp that comes up to level n: [(s, z), ...] from its head in the south to its foot."""
    r, z = d["ramp"], d["levels"]
    return [(r["south"], z[n] - r["head"]), (r["north"], z[n - 1] - r["foot"])]


def surface(d, n, s, u):
    """The height of level n's floor, or of the ramp that comes up to it."""
    first, last = d["valleys"]
    if n and first < u < last and d["ramp"]["south"] < s < d["ramp"]["north"]:
        return between(ramp_line(d, n), s)
    if n == 0 and u > d["way_out"]["u"]:
        return between(d["way_out"]["foot"], s)
    return d["levels"][n] - fall(d, s, u)


def flat(*places):
    return [(u, u) for u in sorted(set(places))]


def strips(d, lines, ends, knots=()):
    """Strips along s between two `ends`, cut at the valley's knots; `lines` gives a strip its
    pieces at a place in it."""
    cuts = {s for s, _ in d["valley"]} | set(knots)
    cuts = sorted({s for s in cuts if ends[0] < s < ends[1]} | set(ends))
    return [(p, q, lines((p + q) / 2)) for p, q in pairwise(cuts)]


def decks(d, n):
    """Level n's floors: the east bay, the west bay, and the middle bay at both ends of the ramp."""
    (s0, s1), (u0, u1) = d["inside"]["s"], d["inside"]["u"]
    (first, last), r = d["valleys"], d["ramp"]
    south, north, stair = d["towers"]["south"], d["towers"]["north"], d["stair"]

    def east(s):
        start = south["u"] if s < south["s"] else north["u"] if s > north["s"] else u0
        return [flat(start, first, *(u for u in [d["crest"][0], 4.47, 8.38] if u > start))]

    def west(s):
        end = stair["u"] if n and s > stair["s"] else u1
        return [flat(last, *(u for u in (stair["u"], d["crest"][1]) if u < end), end)]

    def way_out(_):
        return [flat(d["way_out"]["u"], u1)]

    def middle(_):
        return [flat(first, last)]

    runs = [
        strips(d, east, (s0, s1), (south["s"], north["s"])),
        strips(d, middle, (s0, r["south"])),
        strips(d, middle, (r["north"], s1)),
    ]
    if n:
        runs.append(strips(d, west, (s0, s1), (stair["s"],)))
    else:
        ends = d["way_out"]["foot"][1][0]
        runs.append([(s0, ends, way_out(0)), (ends, s1, way_out(0))])
    thick = d["tees"]["slab"] if n else d["way_out"]["slab"]  # the lowest one lies on the ground

    def place(s, u, k):
        return s, u, d["levels"][n] - fall(d, s, u) - k * thick

    def low(s, u, k):
        return s, u, between(d["way_out"]["foot"], s) - k * thick

    made = [plates.plate(run, place) for run in runs[:3]]
    made.append(plates.plate(runs[3], place if n else low))
    return {key: [ring for m in made for ring in m[key]] for key in made[0]}


def ramp(d, n):
    """The ramp that comes up to level n."""
    line, thick = ramp_line(d, n), d["tees"]["slab"]
    run = [(line[0][0], line[1][0], [flat(*d["valleys"])])]
    return plates.plate(run, lambda s, u, k: (s, u, between(line, s) - k * thick))


def stems(d, n):
    """The tees' stems under level n and under the ramp that comes up to it."""
    t, r, out = d["tees"], d["ramp"], []
    (s0, s1), (u0, u1) = d["inside"]["s"], d["inside"]["u"]
    first, last = d["valleys"]
    south, north, stair = d["towers"]["south"], d["towers"]["north"], d["stair"]
    count = int((s1 - s0 - t["first"]) / t["pitch"])

    def stem(s, a, b):
        ends = [(s, u, surface(d, n, s, u) - 0.05) for u in (a, b)]
        out.extend(plates.bar(ends, t["wide"], t["deep"]))

    for s in (s0 + t["first"] + k * t["pitch"] for k in range(count + 1)):
        start = south["u"] if s < south["s"] + 0.3 else north["u"] if s > north["s"] - 0.3 else u0
        stem(s, start + 0.1, first - 0.2)
        if n:
            stem(s, last + 0.2, (stair["u"] if s > stair["s"] - 0.3 else u1) - 0.1)
        if min(abs(s - r[k]) for k in ("south", "north")) > 0.3:
            stem(s, first + 0.2, last - 0.2)
    return out


def girders(d, n):
    """The beams under level n that go on from the ramp walls to the outer walls."""
    g, out = d["girders"], []
    for u in d["valleys"]:
        for s0, s1 in g["s"]:
            ends = [(s, u, d["levels"][n] - between(d["valley"], s) - 0.45) for s in (s0, s1)]
            out += plates.bar(ends, g["wide"], g["deep"])
    return out


def openings(d):
    """The columns of openings in a ramp wall for litewall.py, through all closed storeys."""
    w, r = d["ramp_walls"], d["ramp"]
    o, out = w["opening"], []
    for k in range(o["count"]):
        a = o["first"] + k * o["pitch"]
        ends, holes = (a - o["wide"] / 2, a + o["wide"] / 2), []
        for n in range(1, len(d["levels"])):
            line = ramp_line(d, n)
            sills = [between(line, s) + o["sill"] for s in ends]
            head = d["levels"][n] - o["head"]
            if head - max(sills) > 0.25:
                holes.append((*sills, head))
        if ends[1] < r["north"] - 0.5:
            out.append((*ends, holes))
    return out


def ramp_wall(d, side, foot):
    """One of the two walls beside the ramps, from `foot` to its top over the roof."""
    w = d["ramp_walls"]
    u = d["valleys"][0 if side == "east" else 1] - w["wide"] / 2
    line = Line((0.0, u), 0)
    made = litewall.wall(line, w["s"], w["wide"], foot, w["top"], openings(d))
    return [ring for faces in made.values() for ring in faces]


def columns(d):
    """The columns behind the piers of the four outer walls, from the lowest floor to the roof."""
    (s0, s1), (u0, u1) = d["inside"]["s"], d["inside"]["u"]
    c, top, out = d["columns"], d["levels"][-1] - 0.75, []
    h, deep, low = c["half"], c["deep"], d["levels"][0] - 0.3
    south, north = d["towers"]["south"], d["towers"]["north"]
    for s in d["grid"]:
        if south["s"] < s < north["s"]:
            out += blocks.box((s - h, s + h), (u0, u0 + deep), (low, top))
        if s - h > 1:
            z = between(d["way_out"]["foot"], s) - 0.3
            if s < d["stair"]["s"]:
                out += blocks.box((s - h, s + h), (u1 - deep, u1 - 0.03), (z, top))
    for u in d["bays"]:
        foot = low if u < d["way_out"]["u"] else 115.6
        out += blocks.box((s0, s0 + deep), (u - h, u + h), (low, top))
        if u > north["u"] and u < d["stair"]["u"]:
            out += blocks.box((s1 - deep, s1), (u - h, u + h), (foot, top))
    return out
