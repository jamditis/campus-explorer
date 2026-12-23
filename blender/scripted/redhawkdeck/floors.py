"""Red Hawk Deck inside: the closed levels with their ramps, the ceilings' stems, girders and
columns, the walls beside the ramps, the lamps and the slope that comes in from College Avenue.

Pure: a part is (label, [(material key, faces), ...], rods); a face is a ring of (s, u, z) that
looks out.
"""

from itertools import pairwise

from facade import blocks, masonry, plates
from facade.lines import Line

from . import structure


def within(s, u, areas):
    """Whether a place lies in one of the areas (s0, s1, u0, u1)."""
    return any(a[0] < s < a[1] and a[2] < u < a[3] for a in areas)


def slabs(d):
    """The closed levels and their ramps: [(material key, faces), ...]."""
    painted, plain, below = [], [], []
    for n in range(len(d["levels"]) - 1):
        areas = d["plain"].get(str(n), [])
        for made in [structure.decks(d, n)] + ([structure.ramp(d, n)] if n else []):
            for ring in made["face"]:
                middle = [sum(p[k] for p in ring) / len(ring) for k in (0, 1)]
                (plain if within(*middle, areas) else painted).append(ring)
            plain += made["rim"]
            below += made["back"]
    return [("painted", painted), ("slab", plain), ("tee", below)]


def slope(d):
    """The way from the street down to the lowest level, through both openings of the car entrance,
    as a plate {what: faces}."""
    w, thick, (s0, s1) = d["way_in"], d["tees"]["slab"], d["way_in"]["s"]

    def top(s, u):
        (u0, u1), foot = _ends(w, s), structure.between(w["foot"], s)
        return foot + (structure.surface(d, 0, s, u1) - foot) * (u - u0) / (u1 - u0)

    knots = {s for key in ("from", "to", "foot") for s, _ in w[key]}
    knots |= {s for s, _ in d["valley"]} | set(d["towers"]["west"]["s"])
    cuts = sorted(s for s in knots if s0 <= s <= s1)
    return plates.plate(
        [(p, q, [list(zip(_ends(w, p), _ends(w, q), strict=True))]) for p, q in pairwise(cuts)],
        lambda s, u, k: (s, u, top(s, u) - k * thick),
    )


def _ends(w, s):
    """Where the slope from the street begins and ends across the deck at a place along it."""
    return structure.between(w["from"], s), structure.between(w["to"], s)


def way_in(d):
    """The slope from the street, and the kerb that parts it in the east from the level beside."""
    w = d["way_in"]
    (_, s1), (wide, high) = w["s"], w["kerb"]
    line, (u0, u1) = Line((s1 + wide - 0.1, 0.0), 90), _ends(w, s1)  # its left is the west
    foot = min(z for _, z in w["foot"]) - 0.3
    head = [structure.surface(d, 0, s1, u) + high for u in (u0, u1)]
    kerb = plates.plate(
        [(u0 + 0.02, u1, [[(foot, foot), tuple(head)]])],
        lambda u, z, k: (*line.at(u, k * wide), z),
    )
    return [ring for made in (slope(d), kerb) for faces in made.values() for ring in faces]


def columns(d):
    """The columns at both ends of the ramp walls, through all levels, and the wall that closes the
    space under the first ramp's head."""
    g, (first, last), out = d["girders"], d["valley_lines"], []
    half, foot = g["column"] / 2, d["levels"][0] - 0.4
    top = d["levels"][-1] - max(z for _, z in d["valley"]) - 0.2
    for u in (first, last):
        for s in g["columns"]:
            line = Line((s - half, u - half), 0)
            out += masonry.block(line, (0, g["column"]), (0, g["column"]), (foot, top))
    head = d["ramp"]["west"]
    line = Line((head + 0.3, first + 0.2), 90)
    z = foot, structure.between(structure.ramp_line(d, 1), head + 0.3) - 0.05
    return out + masonry.block(line, (0, last - first - 0.4), (0, 0.3), z)


def lamps(plan, d):
    """The tubes high up between two stems, along the aisles and the ramps."""
    p, t, out = plan["lamps"], d["tees"], []
    west, east = d["edges"]["west"][0][1], d["edges"]["east"]
    for n in range(1, len(d["levels"])):
        without = p["without"].get(str(n), [])
        tower = (west, d["towers"]["west"]["s"][0], 0.0, d["towers"]["west"]["u"])
        for u in p["rows"]:
            s, k = t["first"] - 10.5 * t["pitch"], 0
            while s < east - 2:
                if s > west + 1 and not within(s, u, [*without, tower]):
                    ends = [(s, u + v * p["long"] / 2) for v in (-1, 1)]
                    under = [structure.surface(d, n, *end) - t["slab"] + 0.02 for end in ends]
                    ends = [(*end, z) for end, z in zip(ends, under, strict=True)]
                    out += plates.bar(ends, p["wide"], p["high"])
                s += p["every"][k % 2] * t["pitch"]
                k += 1
    return out


def conduits(plan, d):
    """The pipes along the outer walls over the openings."""
    c, out = plan["conduits"], []
    for n in range(1, len(d["levels"])):
        z = d["levels"][n] - c["under"]
        south, north = structure.outline(d, n)
        for steps, planes, way in ((south, c["south"], 1), (north, c["north"], -1)):
            shallow = min(steps, key=lambda p: way * p[1])[1]
            for (s0, u), (s1, _) in zip(steps, steps[1:], strict=False):
                at = planes[0] if abs(u - shallow) < 0.1 else planes[1]
                if way * (u - shallow) < 1 and s1 - s0 > 1:
                    v = at + way * c["wide"]
                    out += plates.bar(((s0 + 0.2, v, z), (s1 - 0.2, v, z)), c["wide"], c["wide"])
    return out


def wall_things(plan):
    """What the photograph taken inside shows on a wall: the emergency lamp, boxes, a sign."""
    out = {}
    for thing in plan["wall_things"]:
        out.setdefault(thing["key"], []).extend(blocks.box(thing["s"], thing["u"], thing["z"]))
    return list(out.items())


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...]"""
    d = structure.read()
    foot, top = d["levels"][0] - 0.3, d["levels"][-1] - d["ramp_walls"]["opening"]["head"]
    walls = [structure.ramp_wall(d, side, foot, top) for side in ("south", "north")]
    stems = [ring for n in range(1, len(d["levels"])) for ring in structure.stems(d, n)]
    girders = [ring for n in range(1, len(d["levels"])) for ring in structure.girders(d, n)]
    return [
        ("_slabs_UNVERIFIED", slabs(d), []),
        ("_way_in_UNVERIFIED", [("slab", way_in(d))], []),
        ("_ramp_walls_UNVERIFIED", [("ramp_wall_lit", walls[0] + walls[1])], []),
        ("_girders_and_columns_UNVERIFIED", [("tee", girders + columns(d))], []),
        ("_ceiling_stems", [("tee", stems)], []),
        ("_ceiling_lamps_UNVERIFIED", [("tube", lamps(plan, d))], []),
        ("_ceiling_pipes", [("conduit", conduits(plan, d))], []),
        ("_things_on_the_walls", wall_things(plan), []),
    ]
