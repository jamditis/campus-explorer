"""The bare structure of the station's parking deck: seven storeys on double tees and, between three
walls in its middle, two ramps a storey that cross half-way, one falling south and one north.

Pure: faces are rings of (s, u, z) that look out; s runs east along the south front, u north from
it. A level is given by its number, 0 for the lowest.
"""

import json
from itertools import pairwise
from pathlib import Path

from facade import blocks, litewall, plates
from facade.lines import Line


def read(name="structure"):
    """The numbers of a plan file's first part; those of the structure by default."""
    return json.loads((Path(__file__).parent / f"{name}.json").read_text())["buildings"][0]


def between(knots, x):
    """The height over x of the straight pieces through the `knots`."""
    for (x0, y0), (x1, y1) in pairwise(knots):
        if x <= x1:
            return y0 + (y1 - y0) * max(0.0, x - x0) / (x1 - x0)
    return knots[-1][1]


def ramp(d, n, side, u):
    """The height of a ramp that comes up to level n: the west one climbs to the north, the east
    one to the south."""
    low, high = d["levels"][n - 1 : n + 1]
    ends = d["ends"]["south"] + d["ends"]["north"]
    return low + (high - low) * between(d["ramp"], u if side == "west" else ends - u)


def _roof(d, s, u):
    """How far the roof's deck lies over its level: it falls from the outer walls and the middle to
    drains along the ramp walls, and climbs to the walls at the ends of the ramps."""
    r, (west, mid, east), e = d["roof"], d["lines"], d["ends"]
    (s0, s1), v = d["inside"]["s"], between(r["valley"], u)
    dip = [(s0, r["edge"]), (west, r["edge"] - v), (mid, r["crest"]), (east, r["edge"] - v)]
    high = between([*dip, (s1, r["edge"])], s)
    if west < s <= mid and e["south"] < u <= e["over_south"]:
        high += r["rise"] * (u - e["south"]) / (e["over_south"] - e["south"])
    if mid <= s < east and e["over_north"] <= u < e["north"]:
        high += r["rise"] * (e["north"] - u) / (e["north"] - e["over_north"])
    return high


def surface(d, n, s, u):
    """The height of level n's floor."""
    return d["levels"][n] + (_roof(d, s, u) if n == len(d["levels"]) - 1 else 0.0)


def _spans(d, n, u):
    """Where level n has a floor over a place along u: [(s0, s1), ...] from west to east, cut in the
    walls beside the ramps."""
    i, e, (west, mid, east) = d["inside"], d["ends"], d["lines"]
    (s0, s1), last = i["s"], len(d["levels"]) - 1
    if u < i["stair"][1]:
        s0 = i["stair"][0]
    if u > i["notch"][1]:
        s0 = i["notch"][0]
    if u > i["tower"][1]:
        s1 = i["tower"][0]
    if n == 0 or u < e["south"] or u > e["north"]:
        return [(s0, s1)]
    middle = []
    if n == last and u < e["over_south"]:  # no ramp climbs on from the roof: it goes over its foot
        middle = [(west + 0.2, mid)]
    if n == last and u > e["over_north"]:
        middle = [(mid, east - 0.2)]
    return [(s0, west), *middle, (east, s1)]


def deck(d, n):
    """Level n's floor as one plate."""
    i, e = d["inside"], d["ends"]
    cuts = {*i["u"], i["stair"][1], i["notch"][1], i["tower"][1], *e.values()}
    if n == len(d["levels"]) - 1:
        cuts |= {u for u, _ in d["roof"]["valley"]}
    folds, strips = d["lines"], []
    for u0, u1 in pairwise(sorted(cuts)):
        pieces = []
        for s0, s1 in _joined(_spans(d, n, (u0 + u1) / 2)):
            stops = [s0, *(s for s in folds if s0 < s < s1), s1]
            pieces.append([(-s, -s) for s in stops[::-1]])
        strips.append((u0, u1, pieces[::-1]))

    def place(u, b, k):
        return -b, u, surface(d, n, -b, u) - k * d["slab"]

    return plates.plate(strips, place)


def _joined(spans):
    out = [spans[0]]
    for s0, s1 in spans[1:]:
        if s0 - out[-1][1] < 1e-6:
            out[-1] = (out[-1][0], s1)
        else:
            out.append((s0, s1))
    return out


def ramps(d, n):
    """The two ramps that come up to level n, one plate: they meet where they cross."""
    west, mid, east = d["lines"]
    e = d["ends"]
    knots = {u for u, _ in d["ramp"]} | {e["south"] + e["north"] - u for u, _ in d["ramp"]}
    knots = sorted(k for k in knots if e["south"] <= k <= e["north"])
    out = {"face": [], "back": [], "rim": []}
    for side, ends in (("west", (west, mid)), ("east", (mid, east))):
        strips = [(p, q, [[(-ends[1],) * 2, (-ends[0],) * 2]]) for p, q in pairwise(knots)]

        def place(u, b, k, side=side):
            top = u == e["north" if side == "west" else "south"]  # there it meets the floor
            z = surface(d, n, -b, u) if top else ramp(d, n, side, u)
            return -b, u, z - k * d["slab"]

        for key, faces in plates.plate(strips, place).items():
            out[key] += faces
    return out


def _beside(d, s, way):
    """The face of the wall that stands on the line s, seen from the side `way`; elsewhere a place
    a little inside the slab's edge."""
    west, mid, east = d["lines"]
    walls = d["ramp_walls"]["sides"]
    faces = {west: walls["west"], mid: d["middle_wall"]["s"], east: walls["east"]}
    return faces[s][way > 0] + 0.02 * way if s in faces else s + 0.12 * way


def stems(d, n):
    """The stems of the tees under level n and under the ramps that come up to it."""
    t, i, e, out = d["tees"], d["inside"], d["ends"], []
    west, mid, east = d["lines"]
    u = i["u"][0] + t["first"]
    while u < i["u"][1] - 0.2:
        spans = []
        for s0, s1 in _joined(_spans(d, n, u)):
            stops = [s0, *(s for s in d["lines"] if s0 + 0.3 < s < s1 - 0.3), s1]
            spans += pairwise(stops)
        for s0, s1 in spans:
            # they end at the ramp walls' faces, or on their lines where no wall stands
            walled = e["south"] < u < e["north"]
            s0, s1 = (_beside(d, s, k) if walled else s + 0.12 * k for s, k in ((s0, 1), (s1, -1)))
            ends = [(s, u, surface(d, n, s, u) - 0.05) for s in (s0, s1)]
            out += plates.bar(ends, t["wide"], t["deep"])
        if e["south"] + 0.2 < u < e["north"] - 0.2:
            for side, (s0, s1) in (("west", (west, mid)), ("east", (mid, east))):
                z = min(ramp(d, n, side, u - t["wide"]), ramp(d, n, side, u + t["wide"])) - 0.05
                if z - t["deep"] > d["levels"][0] + 0.02:  # not through the lowest floor
                    out += plates.bar([(s0 + 0.4, u, z), (s1 - 0.4, u, z)], t["wide"], t["deep"])
        u += t["pitch"]
    return out


def _columns(d, side, u, o):
    """The openings of a ramp wall for litewall.py, in groups between its columns."""
    w, out = d["ramp_walls"]["opening"], []
    half = (w["count"] - 1) / 2
    for a in (m + (k - half) * w["pitch"] for m in w["middles"] for k in range(w["count"])):
        ends, holes = (a - w["wide"] / 2, a + w["wide"] / 2), []
        if ends[0] < u[0] + 0.3 or ends[1] > u[1] - 0.3:
            continue
        for n in range(1, len(d["levels"])):
            sills = [ramp(d, n, side, x) + o["sill"] for x in ends]
            head = d["levels"][n] - o["head"]
            if head - max(sills) > 0.25:
                holes.append((*sills, head))
        out.append((*ends, holes))
    return [c for c in out if c[2]]


def ramp_wall(d, side):
    """The wall beside the ramp on the `side`, from the lowest floor to its top on the roof."""
    w = d["ramp_walls"]
    s0, s1 = w["sides"][side]
    columns = _columns(d, side, w["u"], w["opening"])
    made = litewall.wall(Line((s1, 0.0), 90), w["u"], s1 - s0, w["foot"], w["top"], columns)
    return [ring for faces in made.values() for ring in faces]


def middle_wall(d, part):
    """One of the two walls between the ramps. The south one has openings over the west ramp."""
    m = d["middle_wall"]
    s0, s1 = m["s"]
    tops = [tuple(k) for k in m[part]]
    u = tops[0][0], tops[-1][0]
    columns = _columns(d, "west", u, m["opening"]) if part == "south" else []
    made = litewall.wall(Line((s1, 0.0), 90), u, s1 - s0, d["ramp_walls"]["foot"], tops, columns)
    return [ring for faces in made.values() for ring in faces]


def end_wall(d, part):
    """The parapet on the roof over the foot of a ramp, and the beam under it."""
    e, w = d["end_walls"], d["ramp_walls"]["sides"]
    m = d["middle_wall"]["s"]
    s = (w["west"][1], m[0]) if part == "south" else (m[1], w["east"][0])
    return blocks.box(s, e[part], (d["levels"][-1] - e["low"], e["top"]))


def columns(d):
    """The columns behind the piers of the long walls and under the lines of the ramp walls."""
    c, i, foot, top = d["columns"], d["inside"], d["levels"][0] - 0.2, d["levels"][-1] - 0.5
    h, deep, out = c["half"], c["deep"], []
    for u in c["u"]:
        v = u if u < i["notch"][1] - h else i["notch"][1] - h - 0.03
        out += blocks.box((i["s"][0] + 0.01, i["s"][0] + deep), (v - h, v + h), (foot, top))
        out += blocks.box((i["s"][1] - deep, i["s"][1] - 0.01), (u - h, u + h), (foot, top))
    for s in c["s"]:
        out += blocks.box((s - h, s + h), (i["u"][0] + 0.01, i["u"][0] + deep), (foot, top))
        out += blocks.box((s - h, s + h), (i["u"][1] - deep, i["u"][1] - 0.01), (foot, top))
    return out


def parts(plan):
    """The closed storeys: [(label, [(material key, faces), ...], rods), ...]. Slabs, tees and
    columns are inferred from the roof."""
    d, last = plan, len(plan["levels"]) - 1
    floors, under = [], []
    for n in range(last + 1):
        for made in ([deck(d, n)] if n < last else []) + ([ramps(d, n)] if 0 < n < last else []):
            floors += made["face"]
            under += made["back"] + made["rim"]
    tees = [ring for n in range(1, last + 1) for ring in stems(d, n)]
    return [
        ("_slabs_UNVERIFIED", [("slab", floors), ("tee", under)], []),
        ("_tees_UNVERIFIED", [("tee", tees)], []),
        ("_columns_UNVERIFIED", [("tee", columns(d))], []),
        ("_ramp_wall_east", [("ramp_wall", ramp_wall(d, "east"))], []),
        ("_ramp_wall_west_UNVERIFIED", [("ramp_wall", ramp_wall(d, "west"))], []),
        ("_middle_wall_south", [("ramp_wall", middle_wall(d, "south"))], []),
        ("_middle_wall_north", [("ramp_wall", middle_wall(d, "north"))], []),
        *(
            (f"_ramp_end_wall_{side}", [("ramp_wall", end_wall(d, side))], [])
            for side in ("south", "north")
        ),
    ]
