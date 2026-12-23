"""The bare structure of Red Hawk Deck: floors on double tees that fall to their drains, one ramp a
storey in the middle bay, the walls beside the ramps, girders and columns. The closed levels and the
roof are built alike, so floors.py and roof.py both take it from here.

Pure: faces are rings of (s, u, z) that look out. A level is given by its number, 0 for the lowest;
its height is the one at the outer walls, where the falls begin.
"""

import json
from itertools import pairwise
from pathlib import Path

from facade import plates
from facade.lines import Line


def read():
    """The numbers: structure.json, which has no building of its own."""
    return json.loads((Path(__file__).parent / "structure.json").read_text())["structure"]


def between(knots, x):
    """The height over x of the straight pieces through the `knots`."""
    for (x0, y0), (x1, y1) in zip(knots, knots[1:], strict=False):
        if x <= x1:
            return y0 + (y1 - y0) * max(0.0, x - x0) / (x1 - x0)
    return knots[-1][1]


def edge(steps, x):
    """What an outline given as [(from here on, value), ...] has at x."""
    return [v for start, v in steps if start <= x + 1e-9][-1]


def share(x, ends):
    """How far x lies from the first to the second of two values, from 0 to 1."""
    return min(1.0, max(0.0, (x - ends[0]) / (ends[1] - ends[0])))


def fall(d, s, u):
    """How far a flat floor lies under its level. It is level along the outer walls and falls to
    the valleys beside the ramp walls; the stair towers' walls are outer walls too."""
    south, north = d["valley_lines"]
    low = between(d["valley"], s)
    if south <= u <= north:
        east = d["ramp"]["east"], d["ramp_walls"]["s"][1]
        if s >= east[0]:  # the middle bay goes on falling from the ramp's foot
            t = share(s, east)
            low = -(1 - t) * d["ramp"]["rise"] + t * between(d["valley"], max(s, east[1]))
        return low
    if u > north:
        return low * share(u, (edge(d["edges"]["north"], s), north))
    west, east = d["towers"]["west"], d["towers"]["east"]
    plain = share(u, (edge(d["edges"]["south"][:-1], max(s, 1.53)), south))
    near, tower = 0.0, west
    if s < west["s"][1]:
        near = 1 - share(s, west["s"])
    elif s > east["s"][0]:
        near, tower = share(s, east["s"]), east
    return low * ((1 - near) * plain + near * share(u, (tower["u"], south)))


def ramp_line(d, n):
    """The top of the ramp that comes up to level n from its head to its foot: [(s, z), ...]. It
    dips a little at the head."""
    r, z = d["ramp"], d["levels"][n]
    head, (s, down) = r["west"], r["fold"]
    foot = r["east"], d["levels"][n - 1] + r["rise"]
    return [(head, z - between(d["valley"], head)), (s, z - down), foot]


def surface(d, n, s, u):
    """The height of level n's floor, or of the ramp that comes up to it."""
    south, north = d["valley_lines"]
    r = d["ramp"]
    if n and south < u < north and r["west"] < s < r["east"]:
        return between(ramp_line(d, n), s)
    return d["levels"][n] - fall(d, s, u)


def outline(d, n):
    """The edges of level n in the south and the north, as edge() takes them."""
    low = "south_low" if n < d["low"] else "south"
    south = [[d["edges"]["west"][0][1], d["edges"]["west"][0][0]], *d["edges"][low]]
    north, well = d["edges"]["north"], d["well"]
    if n == well["level"]:  # open to the level below in its north-east corner
        north = [*(p for p in north if p[0] < well["s"]), [well["s"], well["u"]]]
    return south, north


def slab(d, n, strips):
    """A floor of level n over `strips` in plan (plates.plate)."""
    thick = d["tees"]["slab"]
    return plates.plate(strips, lambda s, u, k: (s, u, surface(d, n, s, u) - k * thick))


def decks(d, n):
    """Level n's floors: the south bay, the north bay and the middle bay at both ends of the ramp.
    Cuts and folds keep the areas apart that have no stall lines ("plain")."""
    e, r, first, last = d["edges"], d["ramp"], *d["valley_lines"]
    south, north = outline(d, n)
    west, east = e["west"][0][1], e["east"]
    far = min(s for _, s in e["west"])  # the west bay's wide parts stand out to here
    set_back = [u for u, s in e["west"] if s == west]
    plain = d["plain"].get(str(n), [])
    folds = {d["towers"][k]["u"] for k in d["towers"]}
    knots = {s for s, _ in d["valley"]}
    ends = {s for k in d["towers"] for s in d["towers"][k]["s"]} | {s for a in plain for s in a[:2]}
    walls = {*d["ramp_walls"]["s"], r["east"]}
    way = d["way_in"] if n == 0 else None

    def strips(cuts, s0, s1, pieces):
        cuts = sorted({s for s in cuts if s0 < s < s1} | {s0, s1})
        return [(p, q, pieces((p + q) / 2)) for p, q in zip(cuts, cuts[1:], strict=False)]

    def flat(*lines):
        return [(u, u) for u in sorted(lines)]

    def in_south(s):
        start = edge(south, s)
        own = {a[3] for a in plain if a[0] < s < a[1] and a[3] < first}
        if not (way and way["s"][0] < s < way["s"][1]):
            return [flat(start, first, *(u for u in folds | own if u > start + 1e-6))]
        p, q = next(c for c in pairwise(ramped) if c[0] < s < c[1])
        ends = between(way["to"], p), between(way["to"], q)  # where the slope from the street ends
        return [[ends, *flat(first, *(u for u in folds | own if u > max(ends) + 1e-6))]]

    def in_north(s):
        own = {a[2] for a in plain if a[0] < s < a[1] and a[2] > last}
        return [flat(last, edge(north, s) if s > west else e["west"][-1][0], *own)]

    def in_middle(s):
        return [flat(first, last if s > west else set_back[1])]

    beside = {s for s in {*(s for s, _ in south), *(s for s, _ in north), *knots, *ends, west}
              if s < r["west"] or s > d["ramp_walls"]["s"][1]}  # fmt: skip
    own = {s for s, _ in south} | knots | ends | beside | walls
    if way:
        own |= {s for s, _ in way["to"]}
    ramped = sorted(own | {west, east})
    other = {s for s, _ in north} | knots | beside | walls
    made = [
        slab(d, n, strips(own, west, east, in_south)),
        slab(d, n, strips(other, far, east, in_north)),
        slab(d, n, strips(beside, far, r["west"], in_middle)),
        slab(d, n, strips(beside | walls, r["east"], east, in_middle)),
    ]
    return {key: [ring for m in made for ring in m[key]] for key in made[0]}


def ramp(d, n):
    """The ramp that comes up to level n."""
    thick, line = d["tees"]["slab"], ramp_line(d, n)
    lines = [[(u, u) for u in d["valley_lines"]]]
    strips = [(p[0], q[0], lines) for p, q in zip(line, line[1:], strict=False)]
    return plates.plate(strips, lambda s, u, k: (s, u, between(line, s) - k * thick))


def tees(d):
    """The places of the stems along s."""
    t, west = d["tees"], d["edges"]["west"][0][1]
    first = t["first"] - 40 * t["pitch"]
    places = [first + k * t["pitch"] for k in range(100)]
    return [s for s in places if west + 0.3 < s < d["edges"]["east"] - 0.3]


def stems(d, n):
    """The tees' stems under level n and under the ramp that comes up to it."""
    t, r, out = d["tees"], d["ramp"], []
    south, north = outline(d, n)
    first, last = d["valley_lines"]
    sunk = t["slab"] / 3  # the stems' tops lie in the slab

    def stem(s, u0, u1):
        ends = [(s, u, surface(d, n, s, u) - sunk) for u in (u0, u1)]
        out.extend(plates.bar(ends, t["wide"], t["deep"] - sunk))

    for s in tees(d):
        near = [s - t["wide"], s + t["wide"]]
        stem(s, max(edge(south, x) for x in near) + t["short"], first - 0.1)
        stem(s, last + 0.1, min(edge(north, x) for x in near) - t["short"])
        if s < r["west"] or s > r["east"] or n:
            stem(s, first + 0.2, last - 0.2)
    return out


def girders(d, n):
    """The beams under level n that carry the tees past both ends of the ramp walls."""
    g, out = d["girders"], []
    for u in d["valley_lines"]:
        line = Line((0.0, u - g["wide"] / 2), 0)
        for s0, s1 in (g["west"], g["east"]):
            knots = [s for s, _ in d["valley"] if s0 < s < s1]
            cuts = [s0, *knots, s1]

            def top(s):
                return d["levels"][n] - between(d["valley"], s)

            strips = [
                (p, q, [[(top(p) - g["deep"], top(q) - g["deep"]), (top(p) - 0.05, top(q) - 0.05)]])
                for p, q in zip(cuts, cuts[1:], strict=False)
            ]
            made = plates.plate(strips, lambda a, z, k, at=line.at: (*at(a, k * g["wide"]), z))
            out += [ring for faces in made.values() for ring in faces]
    return out


def openings(d, n):
    """The openings of a ramp wall between level n and the next: [(s0, s1, sill, sill, head)], the
    sill at both ends. They stand over the ramp, or over the floor east of it."""
    o, r = d["ramp_walls"]["opening"], d["ramp"]
    head, out = d["levels"][n + 1] - o["head"], []
    for k in range(o["count"]):
        middle = o["first"] + k * d["tees"]["pitch"]
        ends = middle - o["wide"] / 2, middle + o["wide"] / 2
        if k in o["without"]:
            continue
        if ends[1] < r["east"]:
            sill = [between(ramp_line(d, n + 1), s) + o["sill"] for s in ends]
        else:
            sill = [d["levels"][n] + o["flat_sill"]] * 2
        out.append((*ends, *sill, head))
    return out


def ramp_wall(d, side, foot, top):
    """One of the two walls beside the ramps, from `foot` up to `top`, with every storey's
    openings."""
    u0, u1 = d["ramp_walls"][side]
    line, (s0, s1) = Line((0.0, u0), 0), d["ramp_walls"]["s"]
    rows = [openings(d, n) for n in range(len(d["levels"]) - 1)]
    strips, at = [], s0
    for column in zip(*rows, strict=True):
        a, b = column[0][:2]
        lines, low = [], (foot, foot)
        for *_, left, right, head in column:
            lines.append([low, (left, right)])
            low = (head, head)
        if top > low[0] + 1e-6:
            lines.append([low, (top, top)])
        strips += [(at, a, [[(foot, foot), (top, top)]]), (a, b, lines)]
        at = b
    strips.append((at, s1, [[(foot, foot), (top, top)]]))
    made = plates.plate(strips, lambda a, z, k: (*line.at(a, k * (u1 - u0)), z))
    return [ring for faces in made.values() for ring in faces]
