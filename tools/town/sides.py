"""The openings of a building's sides, as a look says them. Pure: no numpy, no shapely
(tests/py/test_town_sides.py).

A side is 'front', 'right', 'back' or 'left', as one sees the building from the street. Its row of
openings on a floor is a number (so many sashes, evenly), a text ('3 pair') or a list of
[at, kind, {more}]: `at` is the share of the whole side from its left end, seen from outside.
`more`: w, h, sill (metres), panes (columns and rows of the upper sash, then of the lower one),
head (none, stone, brick, hood, pediment), color (of a door), shutters, surround (the colour of the
pilasters round a door; with the head pediment a gable over them).
"""

import math

from facade import Wall

ORDER = ("front", "right", "back", "left")  # anticlockwise
# kind -> its width, height, sill over the floor, and how many leaves stand side by side
KINDS = {
    "sash": (0.95, 1.5, 0.8, 1), "tall": (0.95, 1.95, 0.5, 1), "small": (0.6, 0.8, 1.45, 1),
    "square": (0.95, 0.95, 1.2, 1), "pair": (1.85, 1.5, 0.8, 2), "triple": (2.7, 1.5, 0.8, 3),
    "picture": (2.1, 1.5, 0.75, 1), "flanked": (2.7, 1.5, 0.75, 3), "ribbon": (4.2, 1.3, 1.0, 5),
    "glass": (2.0, 2.5, 0.3, 2), "arch": (1.0, 1.9, 0.7, 1), "round": (0.75, 0.75, 1.3, 1),
    "door": (0.98, 2.1, 0.0, 1), "double": (1.7, 2.15, 0.0, 2), "french": (1.6, 2.1, 0.0, 2),
    "garage": (2.6, 2.15, 0.0, 1), "wide_garage": (4.9, 2.15, 0.0, 1),
    "vent": (0.5, 0.8, 0.6, 1), "blind": (0.95, 1.5, 0.8, 1), "lancet": (0.9, 2.1, 0.6, 1),
    "cellar": (0.9, 0.6, -1.15, 1),  # of a half basement, under the floor
}  # fmt: skip
DOORS = ("door", "double", "french", "garage", "wide_garage")
LAID = ("round", "vent", "blind", "lancet", "cellar")  # drawn on the wall, no hole in it


def turned(index):
    """The side that lies `index` quarter turns anticlockwise from the front."""
    return ORDER[index % 4]


def side_of(normal, front):
    """The side that looks along `normal`, when the front looks along `front`."""
    a = math.atan2(normal[1], normal[0]) - math.atan2(front[1], front[0])
    return turned(round(a / (math.pi / 2)))


def compass(front):
    """'n', 'sw' ... or degrees clockwise from north, as a direction in the plan."""
    names = ("n", "ne", "e", "se", "s", "sw", "w", "nw")
    d = math.radians(names.index(front) * 45 if isinstance(front, str) else front)
    return (math.sin(d), math.cos(d))


def items(row):
    """A row as a list of (at, kind, more)."""
    if isinstance(row, int):
        row = f"{row} sash"
    if isinstance(row, str):
        n, kind = row.split()
        row = [[(k + 0.5) / int(n), kind] for k in range(int(n))]
    out = [(r[0], r[1], r[2] if len(r) > 2 else {}) for r in row]
    for _, kind, _ in out:
        if kind not in KINDS:
            raise ValueError(f"no kind of opening {kind!r}: {', '.join(KINDS)}")
    return sorted(out, key=lambda r: r[0])


def row_of(look, side, floor):
    """What a look says of a floor of a side: a list of items, or None where it says nothing."""
    rows = (look.get("windows") or {}).get(side)
    if rows is None:
        return None
    if not isinstance(rows, dict):
        return items(rows)
    row = rows.get(str(floor), rows.get("+"))  # '+': every floor without a row of its own
    return None if row is None else items(row)


def wall_of(look, side, floor):
    """The wall that a look has there, [kind, colour], or None: of this floor of the side, of the
    side, of the floor; '2+' is the second floor and those over it."""
    walls = look.get("walls") or {}
    up = [f"{k}+" for k in range(floor, 0, -1)] if isinstance(floor, int) else []
    for key in (f"{side}.{floor}", *(f"{side}.{k}" for k in up), side, str(floor), *up):
        if key in walls:
            return walls[key]
    return None


def size(kind, more):
    w, h, sill, leaves = KINDS[kind]
    return more.get("w", w), more.get("h", h), more.get("sill", sill), more.get("leaves", leaves)


missed = []  # (kind, place) of the openings that did not fit into their wall; square.py says them


def strip(w, z0, z1, row, look, detail, floor=0.0):
    """A strip of the wall `w` from z0 to z1 with the openings `row` [(s, kind, more)], s in metres
    along the wall. `floor`: how far the floor lies over z0."""
    masonry = w.mats["wall"][0] not in ("siding", "shingle", "ribbed", "metal")
    depth, holes, laid, full = (0.16 if masonry else 0.08), [], [], []
    for s, kind, more in sorted(row, key=lambda r: (r[1] not in DOORS, r[0])):  # doors first
        wide, tall, sill, _ = size(kind, more)
        a, b = max(s - wide / 2, 0.08), min(s + wide / 2, w.len - 0.08)
        h0 = z0 + floor + sill
        h1 = min(h0 + tall, z1 - (0.16 if kind not in LAID else 0.0))
        h0 = max(h0, z0)  # where the pavement lies over the floor, the door begins at the pavement
        near = any(a < d + 0.05 and c < b + 0.05 and (kind != "cellar" or h1 > e)
                   for c, d, e in full)  # fmt: skip
        if b - a < min(0.4, wide * 0.6) or h1 - h0 < 0.6 * tall or near:
            missed.append((kind, w.at(s, z0)))
            continue  # it does not fit there
        if kind != "cellar":
            full.append((a, b, h0))
        (laid if kind in LAID else holes).append((a, b, h0, h1, kind == "arch", kind, more))
    holes.sort(key=lambda h: h[0])
    if detail > 1 or (detail and masonry):
        w.row(z0, z1, [h[:5] for h in holes], 1, depth, "pane")
    else:  # laid on the wall: in one of wood the glass lies so shallow that nobody sees it
        w.flat(0, w.len, z0, z1, "wall")
        depth = -0.012
        for a, b, c, d, arch, *_ in holes if detail else []:
            glass(w, a, b, c, d, arch, 0.01)
    for a, b, c, d, arch, kind, more in holes:
        if not detail:
            w.flat(a, b, c, d, "door" if kind in DOORS else "glass", 0.03)
        elif kind in DOORS:
            door(w, a, b, c, d, kind, more, depth, detail)
        else:
            sashes(w, a, b, c, d, arch, kind, more, look, depth, detail)
        if detail:
            casing(w, a, b, c, d, arch, kind, more, look, masonry, detail)
    for a, b, c, d, _, kind, more in laid:
        lay(w, a, b, c, d, kind, more)


def edge(w):
    """The material of what frames an opening: the trim's, unless the look has a `casing`."""
    return "casing" if "casing" in w.mats else "trim"


def sashes(w, a, b, c, d, arch, kind, more, look, depth, detail):
    """The leaves of a window: the posts between them, the rail of two sashes, their bars."""
    leaves = size(kind, more)[3]
    top = d - (b - a) / 2 if arch else d
    share = [1 / leaves] * leaves
    if kind == "flanked":  # a wide pane between two narrow ones
        share = [0.23, 0.54, 0.23]
    cuts = [a]
    for k in share:
        cuts.append(cuts[-1] + (b - a) * k)
    for s in cuts[1:-1]:
        w.flat(s - 0.06, s + 0.06, c, top, edge(w), max(0.0, 0.03 - depth))
    panes = more.get("panes") or look.get("panes") or [1, 1, 1, 1]
    for n, (s0, s1) in enumerate(zip(cuts, cuts[1:], strict=False)):
        o, mid = -depth + 0.025, (c + top) / 2
        for q in (s0, s1 - 0.05) if detail > 1 else ():
            w.flat(q, q + 0.05, c, top, "frame", o)
        if kind in ("picture", "glass") or (kind == "flanked" and n == 1):
            continue
        w.flat(s0, s1, mid - 0.03, mid + 0.03, "frame", o)
        if detail < 2:
            continue
        for (cols, rows), (e, f) in zip((panes[:2], panes[2:]), ((mid, top), (c, mid)),
                                        strict=True):  # fmt: skip
            for i in range(1, cols):
                s = s0 + (s1 - s0) * i / cols
                w.flat(s - 0.012, s + 0.012, e, f, "frame", o)
            for i in range(1, rows):
                z = e + (f - e) * i / rows
                w.flat(s0, s1, z - 0.012, z + 0.012, "frame", o)


def door(w, a, b, c, d, kind, more, depth, detail):
    """The leaves of a door in front of the glass behind them."""
    o, mat = -depth + 0.03, more.get("mat", "door")
    if kind == "french":
        leaves(w, a, b, c, d, 2, o, mat, 0.12, 0.2)
    elif "garage" in kind:
        w.flat(a, b, c, d, "garage", o)
        w.m.gates.append((w.at((a + b) / 2, c), w.n, b - a))
        for k in range(1, 4):  # the joints of its panels, dark: they show from across the street
            z = c + (d - c) * k / 4
            w.flat(a, b, z - 0.012, z + 0.012, "iron", o + 0.01)
    else:
        light = more.get("light", 0.0)  # the share of the leaf that is glass, from above
        if light:
            leaves(w, a, b, c, d, 2 if kind == "double" else 1, o, mat, 0.13,
                   max(0.15, (d - c) * (1 - light)))  # fmt: skip
        else:
            w.flat(a, b, c, d, mat, o)
        if kind == "double":
            w.flat((a + b) / 2 - 0.015, (a + b) / 2 + 0.015, c, d, "frame", o + 0.01)


def leaves(w, a, b, c, d, n, o, mat, stile, foot):
    """Doors with glass in them: stiles, a rail over and a panel under it."""
    for k in range(n):
        s0, s1 = a + (b - a) * k / n, a + (b - a) * (k + 1) / n
        w.flat(s0, s1, c, c + foot, mat, o)
        w.flat(s0, s1, d - stile, d, mat, o)
        w.flat(s0, s0 + stile, c + foot, d - stile, mat, o)
        w.flat(s1 - stile, s1, c + foot, d - stile, mat, o)


def casing(w, a, b, c, d, arch, kind, more, look, masonry, detail):
    """What stands round an opening: boards in a wall of wood, a sill and a head in masonry."""
    head = more.get("head") or look.get("heads") or ("stone" if masonry else "board")
    foot = kind in DOORS
    if foot and "surround" in more:
        surround(w, a, b, c, d, more["surround"], head)
        return
    if not masonry:
        k, top = 0.11, d - (b - a) / 2 if arch else d
        w.flat(a - k, a, c - (0 if foot else k), top, edge(w), 0.035)
        w.flat(b, b + k, c - (0 if foot else k), top, edge(w), 0.035)
        if not foot and detail > 1:
            w.slab(a - k, b + k, c - k, c, 0.07, edge(w), ends=False)
        elif not foot:
            w.flat(a - k, b + k, c - k, c, edge(w), 0.035)
        if not arch:
            w.flat(a - k, b + k, d, d + k + 0.03, edge(w), 0.035)
    elif not foot and detail > 1:
        w.slab(a - 0.08, b + 0.08, c - 0.12, c, 0.06, "sill")
    elif not foot:
        w.flat(a - 0.08, b + 0.08, c - 0.12, c, "sill", 0.02)
    if arch:
        ring(
            w,
            (a + b) / 2,
            d - (b - a) / 2,
            (b - a) / 2,
            0.14,
            edge(w) if head != "brick" else "head",
        )
    elif masonry and head in ("stone", "brick"):
        w.flat(a - 0.1, b + 0.1, d, d + 0.2, "sill" if head == "stone" else "head", 0.015)
    if head in ("hood", "pediment"):
        w.slab(a - 0.18, b + 0.18, d + 0.12, d + 0.2, 0.14, edge(w))
    if head == "pediment":
        put, at, m = w.m.poly, w.at, (a + b) / 2
        put([at(a - 0.18, d + 0.2, 0.08), at(b + 0.18, d + 0.2, 0.08), at(m, d + 0.45, 0.08)],
            w.mats[edge(w)])  # fmt: skip
    if "shutter" in w.mats and not foot and more.get("shutters", look.get("shut", True)):
        leaf = min(0.45, (b - a) / 2)
        for s0, s1 in ((a - 0.11 - leaf, a - 0.11), (b + 0.11, b + 0.11 + leaf)):
            if s0 > 0.03 and s1 < w.len - 0.03:
                w.slab(s0, s1, c - 0.05, d + 0.05, 0.05, "shutter")


def surround(w, a, b, c, d, colour, head):
    """Two pilasters and a beam round a door in a colour of their own, with a gable over them where
    its head is a pediment."""
    v = Wall(w.m, w.at(0, 0)[:2], w.at(w.len, 0)[:2],
             w.mats | {"around": ("wood", "trim_" + colour[1:], colour)})  # fmt: skip
    for s0, s1 in ((a - 0.24, a - 0.02), (b + 0.02, b + 0.24)):
        v.slab(s0, s1, c, d + 0.02, 0.07, "around")
        v.slab(s0 - 0.03, s1 + 0.03, c, c + 0.18, 0.1, "around")
    v.slab(a - 0.27, b + 0.27, d + 0.02, d + 0.26, 0.1, "around")
    v.slab(a - 0.34, b + 0.34, d + 0.26, d + 0.33, 0.18, "around")
    if head == "pediment":
        low, m, rise = d + 0.33, (a + b) / 2, 0.2 * (b - a + 0.68)
        put, at, mat = w.m.poly, v.at, v.mats["around"]
        put([at(a - 0.34, low, 0.16), at(b + 0.34, low, 0.16), at(m, low + rise, 0.16)], mat)
        put([at(b + 0.34, low, 0.18), at(b + 0.34, low), at(m, low + rise),
             at(m, low + rise, 0.18)], mat)  # fmt: skip
        put([at(a - 0.34, low), at(a - 0.34, low, 0.18), at(m, low + rise, 0.18),
             at(m, low + rise)], mat)  # fmt: skip


def ring(w, s, z, r, wide, mat, turn=math.pi, n=10, out=0.03):
    """An arch of flat stones round (s, z), a whole circle with `turn` 2 pi."""
    for k in range(n):
        a, b = turn * k / n, turn * (k + 1) / n
        p = [(r, a), (r + wide, a), (r + wide, b), (r, b)]
        w.m.poly([w.at(s + q * math.cos(t), z + q * math.sin(t), out) for q, t in p], w.mats[mat])


def lay(w, a, b, c, d, kind, more):
    """What needs no hole: a round window, the louvres of an attic, a window bricked up."""
    if kind == "round":
        s, z, r = (a + b) / 2, (c + d) / 2, min(b - a, d - c) / 2
        turn = [math.tau * k / 12 for k in range(12)]
        w.m.poly([w.at(s + r * math.cos(t), z + r * math.sin(t), 0.02) for t in turn],
                 w.mats["glass"])  # fmt: skip
        ring(w, s, z, r, 0.1, edge(w), math.tau, 12)
        return
    if kind == "cellar":
        n = more.get("leaves", 1)
        w.flat(a - 0.07, b + 0.07, c - 0.07, d + 0.07, "frame", 0.02)
        for k in range(n):
            s0, s1 = a + (b - a) * k / n, a + (b - a) * (k + 1) / n
            w.flat(s0 + 0.03, s1 - 0.03, c, (c + d) / 2 - 0.02, "glass", 0.03)
            w.flat(s0 + 0.03, s1 - 0.03, (c + d) / 2 + 0.02, d, "glass", 0.03)
        return
    if kind == "lancet":  # two arcs that meet in a point, each round the other's foot
        wide = b - a
        top = d - wide * 0.866
        arc = [(b - wide * math.cos(t), top + wide * math.sin(t)) for t in (0.26, 0.52, 0.79)]
        line = [(a, c), (a, top), *arc, ((a + b) / 2, d)]
        line += [(a + b - s, z) for s, z in line[-2::-1]]
        w.m.poly([w.at(s, z, 0.02) for s, z in line[::-1]], w.mats["glass"])
        m = (a + b) / 2
        far = [(m + (s - m) * (1 + 0.22 / wide), z + (0.12 if z > top else 0)) for s, z in line]
        for (p, q), (r, t) in zip(zip(line, line[1:], strict=False),
                                  zip(far, far[1:], strict=False), strict=True):  # fmt: skip
            w.m.poly([w.at(*e, 0.04) for e in (p, q, t, r)], w.mats[edge(w)])
        w.flat(m - 0.03, m + 0.03, c, d - 0.1, "frame", 0.03)
        w.flat(a - 0.1, b + 0.1, c - 0.12, c, "sill", 0.05)
        return
    w.flat(a, b, c, d, "trim" if kind == "vent" else more.get("mat", "head"), 0.02)
    if kind == "vent":
        for k in range(1, 6):
            z = c + (d - c) * k / 6
            w.flat(a + 0.06, b - 0.06, z - 0.02, z + 0.02, "iron", 0.03)


def glass(w, a, b, c, d, arch, out):
    """A pane on the wall, with a round head where it has one."""
    s, r = (a + b) / 2, (b - a) / 2
    top, turn = d - r if arch else d, [math.pi * k / 8 for k in range(1, 8)]
    head = [(s + r * math.cos(t), top + r * math.sin(t)) for t in turn] if arch else []
    pts = [(a, c), (b, c), (b, top), *head, (a, top)]
    w.m.poly([w.at(*p, out) for p in pts], w.mats["glass"])


def flat_window(w, s, z0, wide, tall, look, kind="sash", panes=True):
    """A window laid on the wall, for a gable or a dormer: glass, casing and the meeting rail."""
    a, b, c, d = s - wide / 2, s + wide / 2, z0, z0 + tall
    if kind in LAID:
        lay(w, a, b, c, d, kind, {})
        return
    arch = kind == "arch"
    top = d - wide / 2 if arch else d
    glass(w, a, b, c, d, arch, 0.025)
    k = 0.1
    for r in ((a - k, a, c - k, top), (b, b + k, c - k, top), (a, b, c - k, c)):
        w.flat(*r, edge(w), 0.04)
    if arch:
        ring(w, s, top, wide / 2, k, edge(w), out=0.04)
    else:
        w.flat(a - k, b + k, d, d + k, edge(w), 0.04)
    n = {"pair": 2, "triple": 3}.get(kind, 1)
    for i in range(1, n):
        q = a + wide * i / n
        w.flat(q - 0.05, q + 0.05, c, top, edge(w), 0.035)
    if panes:
        w.flat(a, b, (c + top) / 2 - 0.025, (c + top) / 2 + 0.025, "frame", 0.03)
