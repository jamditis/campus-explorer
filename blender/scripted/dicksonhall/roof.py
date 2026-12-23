"""The two flat dark roofs with their edges, the two plant boxes, the pads and the vents."""

import math

from facade import blocks, masonry
from facade.lines import Line, grown

from .plans import EAST, PORTAL, WEST

UNDER = 0.36  # how far a roof's closed body reaches down behind the walls
LAP = 0.15  # how far the low roof runs into the high wing's wall


def _ring(points, z):
    return [(*p, z) for p in points]


def _closed(tops, low):
    """A roof's body: its top faces, and the sides and underside that close it at `low`."""
    ends = {}
    for face in tops:
        for p, q in zip(face, [*face[1:], face[0]], strict=True):
            if ends.pop((q, p), None) is None:
                ends[p, q] = True
    sides = [[(*p[:2], low), (*q[:2], low), q, p] for p, q in ends]
    return [*tops, *sides, *([(*p[:2], low) for p in reversed(face)] for face in tops)]


def _step(outer, inner):
    """The slopes between two rings with as many corners."""
    n = len(outer)
    return [[outer[k], outer[(k + 1) % n], inner[(k + 1) % n], inner[k]] for k in range(n)]


def _edge(roof):
    """The profile of the metal edge, (out, z): it hangs a little over the wall."""
    (z0, z1), out, back = roof["fascia"], roof["out"], -roof["slope"][0][0] - 0.03
    return [(back, z0 - 0.002), (out, z0 - 0.002), (out, z1), (back, z1)]


def high(roof):
    """The west wing's roof: it falls inward from its edge on all four sides."""
    (s0, s1), (u0, u1) = roof["s"], roof["u"]
    outline = [(s0, u0), (s1, u0), (s1, u1), (s0, u1)]
    rings = [_ring(grown(outline, -inset), z) for inset, z in roof["slope"]]
    tops = [f for a, b in zip(rings, rings[1:], strict=False) for f in _step(a, b)]
    tops.append(rings[-1])
    body = _closed(tops, roof["edge"] - UNDER)
    return [("west_roof", body), ("west_edge", blocks.loop(outline, _edge(roof)))]


def _outline():
    """The low wing from above with the portal's step, from the high wing's north side round."""
    (s0, s1), (u0, u1), p = EAST["s"], EAST["u"], EAST["projections"]
    (n0, _), (_, n1), v, (a, b), face = (
        p["north"],
        p["south"],
        p["u"][0],
        PORTAL["s"],
        PORTAL["u"][1],
    )
    way = [(s1, u0 - LAP), (s1, v), (n1, v), (n1, u1), (b, u1), (b, face), (a, face), (a, u1)]
    return [*way, (n0, u1), (n0, v), (s0, v), (s0, u0 - LAP)]


def low(roof):
    """The east wing's roof: a rim that falls from the edge, and a wide shallow trough inside it."""
    (i0, z0), (i1, z1), (i2, z2) = roof["slope"]
    ring = _outline()
    widths = [*[1.0] * (len(ring) - 1), 0.0]  # the last side lies in the high wing's wall
    outer = _ring(blocks.drawn_in(ring, [w * i0 for w in widths]), z0)
    # the portal's step is left out of the inner ring: both its corners fall on one line
    flat = [p for k, p in enumerate(ring) if k not in (4, 5, 6, 7)]
    inner = _ring(blocks.drawn_in(flat, [*[i1] * (len(flat) - 1), 0.0]), z1)
    a, b, c, d, n1, n2, e, f = inner
    o, p, q = outer, (b[0], d[1], z1), (e[0], d[1], z1)
    tops = [[o[0], o[1], b, a], [o[1], o[2], c, b], [o[2], o[3], d, c]]
    # the rim along the front is one face, with the inner corners of both projections on it
    tops.append([*o[3:9], n1, q, p, d])
    tops += [[o[8], o[9], n2, n1], [o[9], o[10], e, n2], [o[10], o[11], f, e]]
    # the trough: four slopes to a level middle, and the two projections beside it
    middle = [(a[0] - i2, a[1] + i2, z2), (a[0] - i2, d[1] - i2, z2)]
    middle += [(f[0] + i2, d[1] - i2, z2), (f[0] + i2, f[1] + i2, z2)]
    tops += [[a, b, p, middle[1], middle[0]], [p, q, middle[2], middle[1]]]
    tops += [[q, e, f, middle[3], middle[2]], [f, a, middle[0], middle[3]], middle]
    tops += [[b, c, d, p], [q, n1, n2, e]]
    body = _closed([_level(t) for t in tops], roof["edge"] - UNDER)
    return [("east_roof", body), ("east_edge", blocks.strip(ring, _edge(roof)))]


def _level(ring):
    return [tuple(round(c, 6) for c in p) for p in ring]


def flashing(plan):
    """What closes the low roof against the high wall: the roof's own upturn and a metal strip."""
    (s0, s1), (z0, z1) = EAST["s"], plan["flashing"]
    wall = Line((s1, EAST["u"][0]), 180)
    up = masonry.block(
        wall, (-0.02, s1 - s0 + 0.02), (-0.02, 0.05), (plan["roof"] - 0.25, z0 + 0.02)
    )
    strip = masonry.block(wall, (-0.04, s1 - s0 + 0.04), (-0.045, 0.06), (z0, z1))
    return [("east_roof", up), ("sill", strip)]


def _bowed(box, out, low, up):
    """Points across a plant box, from its west side to its east one, at `low` and on the shallow
    arc of its roof, `up` over it: [(u, z), ...] once round."""
    (u0, u1), top, rise = box["u"], box["top"], box["rise"]
    a0, a1, n = u0 - out, u1 + out, 8
    arc = [(a0 + (a1 - a0) * i / n, top - rise * (2 * i / n - 1) ** 2 + up) for i in range(n + 1)]
    return [(a0, low), (a1, low), *arc[::-1]]


def _along(s, ring):
    """A closed body between two values of `s` over a section [(u, z), ...]."""
    near, far = ([(v, *p) for p in ring] for v in s)
    n = len(ring)
    return [
        far,
        near[::-1],
        *([near[i], near[(i + 1) % n], far[(i + 1) % n], far[i]] for i in range(n)),
    ]


def plant(box, g):
    """A plant box of sheet metal on its dark curb: flush under a roof that is bowed a little and
    has standing seams across, one joint up each long side, one level joint in the south end, and
    over that the weather hood."""
    (s0, s1), (u0, u1), (c0, c1) = box["s"], box["u"], g["curb"]
    inside, lip = 0.1, box["top"] - box["rise"] - g["lip"]
    curb = blocks.box((s0 + inside, s1 - inside), (u0 + inside, u1 - inside), (c0 - 0.1, c1 + 0.02))
    angle = blocks.box((s0 - 0.04, s1 + 0.04), (u0 - 0.04, u1 + 0.04), (c1, g["angle"][1]))
    body = blocks.box((s0, s1), (u0, u1), (g["angle"][1] - 0.02, lip + 0.02))
    cap = _along((s0 - 0.016, s1 + 0.016), _bowed(box, 0.016, lip, 0.0))
    seams, half = [], 0.02
    n = round((s1 - s0) / g["seams"])
    for i in range(1, n):
        s = s0 + i * (s1 - s0) / n
        seams += _along((s - half, s + half), _bowed(box, 0.03, lip + 0.02, g["seam_high"]))
    s, z = box["joint"], (g["angle"][1] - 0.01, lip - 0.002)
    joints = blocks.box((s - 0.015, s + 0.015), (u0 - 0.016, u1 + 0.016), z)
    level = g["joint"] - 0.012, g["joint"] + 0.012
    joints += blocks.box((s1 - 0.05, s1 + 0.016), (u0 + 0.02, u1 - 0.02), level)
    h = g["hood"]
    (a0, a1), (z0, z1) = h["u"], h["z"]
    front = [(-0.01, z0), (h["out"], z0), (0.12, z1), (-0.01, z1)]
    hood = blocks.strip([(s1, a0), (s1, a1)], front)
    return [
        ("curb", curb + joints),
        ("sill", angle),
        ("box", body + hood),
        ("box_roof", cap + seams),
    ]


def louvre(box, u):
    """The louvre in a plant box's east side: a dark field behind level blades."""
    (s0, s1), (z0, z1) = box["louvre"]["s"], box["louvre"]["z"]
    wall = Line((s1, u), 180)
    field = masonry.block(wall, (0.0, s1 - s0), (-0.02, 0.01), (z0, z1))
    n = round((z1 - z0) / 0.12)
    blades = []
    for i in range(n):
        z = z0 + (i + 0.5) * (z1 - z0) / n
        blades += masonry.block(wall, (0.02, s1 - s0 - 0.02), (-0.04, 0.0), (z - 0.02, z + 0.02))
    return [("curb", field), ("box", blades)]


def pads(plan, rows, level, loose=()):
    """Square pads in rows, each row along s or along u, and `loose` ones, (s, u, turned degrees);
    `level` is the roof's height at a point. Where rows meet, the later one leaves out the pads
    that would lie on the earlier one's."""
    g, out, laid = plan["pad"], [], []
    (ds, du), step = g["size"], g["step"]
    for row in rows:
        along = "s" if isinstance(row["s"], list) else "u"
        a, b = row[along]
        n = max(1, round((b - a) / step))
        for i in range(n + 1):
            v = a + i * (b - a) / n
            s, u = (v, row["u"]) if along == "s" else (row["s"], v)
            if any(abs(s - p) < ds and abs(u - q) < du for p, q in laid):
                continue
            laid.append((s, u))
            z = level(s, u)
            out += blocks.box((s - ds / 2, s + ds / 2), (u - du / 2, u + du / 2),
                              (z - 0.03, z + g["thick"]))  # fmt: skip
    for s, u, turn in loose:
        t, z = math.radians(turn), level(s, u)
        corners = [(-ds / 2, -du / 2), (ds / 2, -du / 2), (ds / 2, du / 2), (-ds / 2, du / 2)]
        ring = [
            (s + a * math.cos(t) - b * math.sin(t), u + a * math.sin(t) + b * math.cos(t))
            for a, b in corners
        ]
        out += masonry.prism(ring, z - 0.03, z + g["thick"])
    return [("pad", out)]


def fall(roof, s, u, sides):
    """A roof's height at a point from how far it lies from the nearest of `sides`."""
    (s0, s1), (u0, u1) = sides
    d = min(s - s0, s1 - s, u - u0, u1 - u)
    slope = roof["slope"]
    for (a, z), (b, y) in zip(slope, slope[1:], strict=False):
        if d < b:
            return z + (y - z) * max(0.0, d - a) / (b - a)
    return slope[-1][1]


def vent(v, z):
    """A round pipe vent under a wide cap."""
    r, top = v["radius"], v["top"]
    shape = [(0.95, -0.07), (0.95, 0.1), (0.75, 0.18), (0.75, 0.5), (1.0, 0.56), (1.0, 0.72)]
    shape = [(r * k, z + h * (top - z)) for k, h in [*shape, (0.8, 0.9), (0.35, 1.0)]]
    skin, ends = blocks.turned(v["at"], shape, 14)
    return [("round vent", skin), ("vent", ends)]


def fan(f, z):
    """An exhaust fan: a square metal curb under a wide spun drum."""
    (s, u), r, half, (c, top) = f["at"], f["radius"], f["curb"] / 2, (f["curb_top"], f["top"])
    curb = blocks.box((s - half, s + half), (u - half, u + half), (z - 0.05, c))
    plate = blocks.box((s - half - 0.04, s + half + 0.04), (u - half - 0.04, u + half + 0.04),
                       (c - 0.03, c + 0.02))  # fmt: skip
    shape = [
        (0.7, 0.0),
        (0.7, 0.1),
        (0.98, 0.16),
        (1.0, 0.3),
        (0.92, 0.36),
        (0.9, 0.8),
        (0.75, 0.94),
    ]
    shape = [(r * k, c + 0.01 + h * (top - c)) for k, h in [*shape, (0.2, 1.0)]]
    skin, ends = blocks.turned(f["at"], shape, 20)
    return [("box", curb), ("vent", [*plate, *ends]), ("round vent", skin)]


def duct(d, g, z):
    """A duct that rises from the plinth and bends over to the north, its dark mouth down."""
    (s, u), h, turn = d["at"], g["half"], [math.radians(90 * i / 8) for i in range(9)]
    top, r, back, deep = g["top"], g["bend"], s - g["reach"], g["riser"]
    # from the riser's foot up its south side, over the bend and down to the lip in the north
    ring = [(s - deep, z), (s, z), *((s - r + r * math.cos(t), top - r + r * math.sin(t))
            for t in turn), (back, top), (back, g["mouth"]), (s - deep, g["mouth"])]  # fmt: skip
    west, east = ([(a, v, b) for a, b in ring] for v in (u - h, u + h))
    n = len(ring)
    faces = [[west[(i + 1) % n], west[i], east[i], east[(i + 1) % n]] for i in range(n)]
    dark = blocks.box((back + 0.04, s - deep - 0.02), (u - h + 0.04, u + h - 0.04),
                      (g["mouth"] - 0.015, g["mouth"] + 0.05))  # fmt: skip
    return [("box", [*faces, west, east[::-1]]), ("curb", dark)]


def post(p, z):
    """A thin vent pipe."""
    skin, ends = blocks.turned(p["at"], [(0.05, z - 0.05), (0.05, z + p["high"])], 8)
    return [("round curb", skin), ("curb", ends)]


def _fan(wall, a, z, r):
    """The dark ring of a fan on a cooling unit's face."""
    turn = [2 * math.pi * i / 16 for i in range(16)]
    near, far = (
        [(*wall.at(a + r * math.cos(t), d), z + r * math.sin(t)) for t in turn]
        for d in (-0.02, 0.02)
    )
    return [near, far[::-1], *([near[i], near[i - 1], far[i - 1], far[i]] for i in range(16))]


def cooler(c, z):
    """A flat upright cooling unit on two feet, its fans one over the other in a broad side."""
    (s, u), (ds, du), low, top = c["at"], c["size"], z + 0.12, c["top"]
    x, y = (s - ds / 2, s + ds / 2), (u - du / 2, u + du / 2)
    body, dark, foot = blocks.box(x, y, (low, top)), [], (z - 0.03, low + 0.02)
    if c["toward"] == "south":
        wall, wide = Line((x[1], y[0]), 90), du
        for v in (y[0] + 0.1, y[1] - 0.1):
            dark += blocks.box((x[0] - 0.05, x[1] + 0.05), (v - 0.04, v + 0.04), foot)
    else:  # it stands along the hall and looks away from the photographs
        wall, wide = Line((x[0], y[0]), 0), ds
        for v in (x[0] + 0.1, x[1] - 0.1):
            dark += blocks.box((v - 0.04, v + 0.04), (y[0] - 0.05, y[1] + 0.05), foot)
    tall = (top - low) / c["fans"]
    for i in range(c["fans"]):
        dark += _fan(wall, wide / 2, low + (i + 0.5) * tall, 0.38 * min(tall, wide))
    return [("lamp", body), ("curb", dark)]


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...] in the hall's own frame (s, u, z)."""
    w, e = plan["west"], plan["east"]
    west_sides, east_sides = (w["s"], w["u"]), (EAST["s"], (EAST["u"][0] - 4.0, EAST["u"][1]))

    def over_west(s, u):
        return fall(w, s, u, west_sides)

    def over_east(s, u):
        return fall(e, s, u, east_sides)

    h, w_low = plan["hatch"], w["slope"][-1][1]
    small = [("hatch", blocks.box(h["s"], h["u"], (e["slope"][-1][1] - 0.03, h["top"])))]
    h = plan["skylight"]
    small.append(("hatch", blocks.box(h["s"], h["u"], (w_low - 0.03, h["top"] - 0.05))))
    small.append(
        ("pad", blocks.box(*([a - 0.03, b + 0.03] for a, b in (h["s"], h["u"])),
                           (h["top"] - 0.06, h["top"])))
    )  # fmt: skip
    h = plan["plinth"]
    small.append(("curb", blocks.box(h["s"], h["u"], (w_low - 0.05, h["top"]))))
    small += fan(plan["fan"], over_west(*plan["fan"]["at"]))
    for p in plan["posts"]:
        small += post(p, over_west(*p["at"]))
    for v in plan["east_vents"]:
        small += vent(v, over_east(*v["at"]))
    for d in plan["ducts"]:
        small += duct(d, plan["duct"], plan["plinth"]["top"] - 0.02)
    for c in plan["cooling_units"]:
        small += cooler(c, over_east(*c["at"]))
    boxes = []
    for box in plan["boxes"]:
        boxes += plant(box, plan["box"]) + louvre(box, box["u"][1])
    return [
        ("_west", high(w), []),
        ("_east", [*low(e), *flashing(WEST["east_wing"])], []),
        ("_boxes", boxes, []),
        ("_west_pads", pads(plan, plan["west_pads"], over_west, plan["west_loose"]), []),
        ("_east_pads", pads(plan, plan["east_pads"], over_east), []),
        ("_small_things", small, []),
    ]
