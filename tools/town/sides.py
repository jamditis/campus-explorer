"""The openings of a building's sides, as a look says them. Pure: no numpy, no shapely
(tests/py/test_town_sides.py).

A side is 'front', 'right', 'back' or 'left', as one sees the building from the street. Its row of
openings on a floor is a number (so many sashes, evenly), a text ('3 pair') or a list of
[at, kind, {more}]: `at` is the share of the whole side from its left end, seen from outside.
`more`: w, h, sill (metres), panes (columns and rows of the upper sash, then of the lower one),
head (none, stone, brick, ends, hood, pediment), color (of a door, or of a window's frame and
casing), grid ([columns, rows] of bars in the wide pane of a picture, glass or flanked window),
shutters (false, true or a colour), surround (the colour of the pilasters round a door; with the
head pediment a gable over them).
A door has more words, all in one frame: `sides` (true, 'left', 'right', or the width in metres of
the lights beside it), `over` (true or a height: a row of small lights over it), `fan` (true or a
rise: an arched light over the whole), `glass` (oval or fan: the shape of the light in its leaf),
`grid` ([columns, rows] of bars in that light), `panels` (6 without a light, 0 for a flat leaf),
`lamps` (true: a black lantern at each side of it).
A garage door has sunk panels (`panels` in a row, 0 for none, "x" for
two barn leaves with crossed boards), the upper ones glass with `glazed`.
`box` (true or a colour) puts a box of plants under a window.
In `panes` 0 columns are small panes set across: [0, 0, 1, 1] in the upper sash only.
The head 'ends' is a flat one of the wall's own brick with a pale stone at both of its ends.
The head 'toothed' puts long and short stones by turns beside a window in masonry.
"""

import copy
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
    "palladian": (2.3, 1.7, 0.7, 3),  # three lights, the middle one higher, with a round head
    "trabeated": (2.3, 1.6, 0.7, 3),  # the same with a flat head
    "half": (1.1, 0.55, 1.5, 1), "oval": (0.6, 0.9, 1.3, 1), "diamond": (0.75, 0.75, 1.3, 1),
}  # fmt: skip
DOORS = ("door", "double", "french", "garage", "wide_garage")
SHAPES = ("palladian", "trabeated", "half", "oval", "diamond")  # each with its own frame
LAID = ("round", "vent", "blind", "lancet", "cellar", *SHAPES)  # drawn on the wall, no hole in it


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


POST = 0.07  # between a door and the light beside it or over it


def beside(more):
    """How wide the lights to the left and to the right of a door are, 0 for none."""
    told = more.get("sides")
    wide = told if isinstance(told, float) else 0.3
    return (wide if told and told != "right" else 0.0, wide if told and told != "left" else 0.0)


def over(more):
    """How high the row of lights over a door is, 0 for none."""
    told = more.get("over")
    return told if isinstance(told, float) else 0.32 if told else 0.0


def size(kind, more):
    """Width, height, sill and leaves of an opening, a door with the lights beside and over it."""
    w, h, sill, leaves = KINDS[kind]
    w, h = more.get("w", w), more.get("h", h)
    if kind in DOORS:
        w += sum(q + POST for q in beside(more) if q)
        h += over(more) + POST if over(more) else 0.0
    return w, h, more.get("sill", sill), more.get("leaves", leaves)


missed = []  # (kind, place) of the openings that did not fit into their wall; square.py says them


def strip(w, z0, z1, row, look, detail, floor=0.0):
    """A strip of the wall `w` from z0 to z1 with the openings `row` [(s, kind, more)], s in metres
    along the wall. `floor`: how far the floor lies over z0."""
    masonry = w.mats["wall"][0] not in ("siding", "shingle", "ribbed", "metal")
    depth, holes, laid, full = (0.16 if masonry else 0.08), [], [], []
    for s, kind, more in sorted(row, key=lambda r: (r[1] not in DOORS, r[0])):  # doors first
        wide, tall, sill, _ = size(kind, more)
        if kind in DOORS:  # the leaf stands at its place, a light on one side only beside it
            left, right = beside(more)
            s += ((right + POST if right else 0) - (left + POST if left else 0)) / 2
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
        own = w if kind in DOORS else painted(w, more)
        if not detail:
            w.flat(a, b, c, d, "door" if kind in DOORS else "glass", 0.03)
        elif kind in DOORS:
            door(w, a, b, c, d, kind, more, depth, detail)
        else:
            sashes(own, a, b, c, d, arch, kind, more, look, depth, detail)
        if detail:
            casing(own, a, b, c, d, arch, kind, more, look, masonry, detail)
    for a, b, c, d, _, kind, more in laid:
        lay(w, a, b, c, d, kind, more)


def painted(w, more):
    """The wall `w` for a window with a `color` of its own: its frame and casing in that paint."""
    if "color" not in more:
        return w
    paint, own = ("metal", "trim_" + more["color"][1:], more["color"]), copy.copy(w)
    own.mats = w.mats | {"frame": paint, "casing": paint}
    return own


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
            if "grid" in more:
                bars(w, s0, s1, c, top, *more["grid"], o)
            continue
        w.flat(s0, s1, mid - 0.03, mid + 0.03, "frame", o)
        if detail < 2 and not (more.get("panes") or look.get("panes")):
            continue
        across(w, s0, s1, c, mid, top, panes, o)


def across(w, a, b, c, mid, d, panes, out):
    """The bars of two sashes that meet at `mid`: [columns, rows] of the upper one, then of the
    lower one; no columns: small panes set across."""
    for (cols, rows), (e, f) in zip((panes[:2], panes[2:]), ((mid, d), (c, mid)), strict=True):
        if cols:
            bars(w, a, b, e, f, cols, rows, out)
        else:
            leaded(w, a, b, e, f, out)


def leaded(w, a, b, c, d, out):
    """Bars across each other in lozenges about 25 cm high."""
    cols, rows = max(2, round((b - a) / 0.18)), max(2, round((d - c) / 0.26))
    dx, dz = (b - a) / cols, (d - c) / rows
    for lean in (1, -1):
        for k in range(-rows, cols) if lean > 0 else range(cols + rows):
            i0, i1 = (
                (max(0, -k), min(rows, cols - k)) if lean > 0 else (max(0, k - cols), min(rows, k))
            )
            if i1 > i0:
                p, q = ((a + dx * (k + lean * i), c + dz * i) for i in (i0, i1))
                h = 0.011
                w.m.poly([w.at(p[0] - h, p[1], out), w.at(p[0] + h, p[1], out),
                          w.at(q[0] + h, q[1], out), w.at(q[0] - h, q[1], out)],
                         w.mats["frame"])  # fmt: skip


def shade(mat, by=0.8):
    """A material in a darker tone: what lies deeper in the same piece of wood."""
    cat, name, colour = mat
    dark = "#" + "".join(f"{round(int(colour[k : k + 2], 16) * by):02x}" for k in (1, 3, 5))
    return (cat, name.rsplit("_", 1)[0] + "_" + dark[1:], dark)


def door(w, a, b, c, d, kind, more, depth, detail):
    """The leaves of a door in front of the glass behind them, with the lights in its frame."""
    o, mat = -depth + 0.03, more.get("mat", "door")
    if "color" in more or mat != "door" or "panel" not in w.mats:  # its panels: its own colour
        leaf = w.mats[mat]
        if "color" in more:
            leaf = ("metal", "trim_" + more["color"][1:], more["color"])
        w = Wall(
            w.m, w.at(0, 0)[:2], w.at(w.len, 0)[:2], w.mats | {"leaf": leaf, "panel": shade(leaf)}
        )
        mat = "leaf"
    if more.get("lamps"):  # a black lantern at each side
        import entrances  # only here: it needs the letters

        entrances.lamps(w, (a + b) / 2, (b - a) / 2 + 0.3, min(c + 1.6, d - 0.5))
    left, right = beside(more)
    if high := over(more):
        d -= high + POST
        w.flat(a, b, d, d + POST, edge(w), o + 0.02)
        n = max(3, round((b - a) / 0.32))
        for k in range(1, n) if detail else ():
            s = a + (b - a) * k / n
            w.flat(s - 0.015, s + 0.015, d + POST, d + POST + high, "frame", o)
    for s0, s1, post in ((a, a + left, a + left), (b - right, b, b - right - POST)):
        if s1 - s0 < 0.05:
            continue
        w.flat(post, post + POST, c, d, edge(w), o + 0.02)
        foot = c + 0.22 * (d - c)
        w.flat(s0, s1, c, foot, edge(w), o)
        for k in range(1, 4) if detail else ():
            z = foot + (d - foot) * k / 4
            w.flat(s0, s1, z - 0.012, z + 0.012, "frame", o)
    a, b = a + (left + POST if left else 0), b - (right + POST if right else 0)
    if kind == "french":
        leaves(w, a, b, c, d, 2, o, mat, 0.12, 0.2)
    elif "garage" in kind:
        garage(w, a, b, c, d, more, o, detail)
        w.m.gates.append((w.at((a + b) / 2, c), w.n, b - a))
    else:
        n = 2 if kind == "double" else 1
        light = more.get("light", 0.0)  # the share of the leaf that is glass, from above
        shape = more.get("glass")
        foot = max(0.15, (d - c) * (1 - light)) if light else d - c
        if light and not shape:
            leaves(w, a, b, c, d, n, o, mat, 0.13, foot)
        else:
            w.flat(a, b, c, d, mat, o)
        for k in range(n) if detail else ():
            s0, s1 = a + (b - a) * k / n, a + (b - a) * (k + 1) / n
            if shape:
                foot = in_the_leaf(w, s0, s1, c, d, shape, o)
            elif light and "grid" in more:
                bars(w, s0 + 0.13, s1 - 0.13, c + foot, d - 0.13, *more["grid"], o)
            told = more.get("panels", 6 if foot > 1.6 else 2)
            panels(w, s0, s1, c, c + foot, told, o)
        if kind == "double":
            w.flat((a + b) / 2 - 0.015, (a + b) / 2 + 0.015, c, d, "frame", o + 0.01)


def garage(w, a, b, c, d, more, out, detail):
    """A garage door of four leaves over each other, each with its sunk panels, the uppermost of
    them glass where the look says `glazed`; `panels` 0: flat leaves, "x": two barn leaves."""
    w = Wall(w.m, w.at(0, 0)[:2], w.at(w.len, 0)[:2],
             w.mats | {k: shade(w.mats["garage"], by)
                       for k, by in (("sunk", 0.92), ("joint", 0.55))})  # fmt: skip
    w.flat(a, b, c, d, "garage", out)
    if more.get("panels") == "x":
        return barn(w, a, b, c, d, more, out) if detail else None
    tall, n = (d - c) / 4, more.get("panels", 4 * max(1, round((b - a) / 2.6)))
    for k in range(4):
        low = c + tall * k
        if k and detail:
            w.flat(a, b, low - 0.008, low + 0.008, "joint", out + 0.01)
        for i in range(n) if detail else ():
            s0, wide = a + (b - a) * (i + 0.12) / n, (b - a) * 0.76 / n
            mat = "glass" if k == 3 and more.get("glazed") else "sunk"
            w.flat(s0, s0 + wide, low + 0.2 * tall, low + 0.8 * tall, mat, out + 0.008)


def barn(w, a, b, c, d, more, out):
    """Two leaves side by side, each a frame of boards with a cross rail in the middle and an X
    below it; above it another X, or glass where the look says `glazed`."""
    wide, mid, out = 0.11, (c + d) / 2, out + 0.02
    for s0, s1 in ((a, (a + b) / 2 - 0.01), ((a + b) / 2 + 0.01, b)):
        for low, high in ((c, mid), (mid, d)):
            if low == mid and more.get("glazed"):
                w.flat(s0, s1, low, high, "glass", out - 0.01)
                continue
            w.flat(s0, s1, low, high, "sunk", out - 0.01)
            for z0, z1 in ((low, high), (high, low)):
                up = wide * math.hypot(s1 - s0, d - c) / (s1 - s0) / 2
                line = [(s0, z0 - up), (s1, z1 - up), (s1, z1 + up), (s0, z0 + up)]
                w.m.poly([w.at(s, min(max(z, low), high), out) for s, z in line], w.mats["trim"])
        for t in (s0, s1 - wide):
            w.flat(t, t + wide, c, d, "trim", out + 0.01)
        for z in (c, mid - wide / 2, d - wide):
            w.flat(s0, s1, z, z + wide, "trim", out + 0.01)


def bars(w, a, b, c, d, cols, rows, out):
    """The thin bars between small panes."""
    for i in range(1, cols):
        s = a + (b - a) * i / cols
        w.flat(s - 0.012, s + 0.012, c, d, "frame", out)
    for i in range(1, rows):
        z = c + (d - c) * i / rows
        w.flat(a, b, z - 0.012, z + 0.012, "frame", out)


def panels(w, a, b, c, d, n, out):
    """The sunk panels of a leaf from c to d, two beside each other, `n` in all."""
    rows = [(0.0, 1.0)] if n <= 2 else [(0.0, 0.5), (0.5, 1.0)] if n <= 4 else [
        (0.0, 0.38), (0.38, 0.78), (0.78, 1.0)]  # fmt: skip
    if not n or d - c < 0.3:
        return
    side, wide = 0.12, (b - a - 0.24 - 0.1) / 2
    foot, tall = c + 0.12, d - c - 0.18
    for low, high in rows:
        z0, z1 = foot + tall * low, foot + tall * high - 0.09
        for s0 in (a + side, b - side - wide) if z1 - z0 > 0.08 else ():
            w.flat(s0, s0 + wide, z0, z1, "panel", out + 0.008)


def in_the_leaf(w, a, b, c, d, shape, out):
    """A light of its own shape in a leaf, `oval` or `fan`; its foot comes back."""
    m, tall = (a + b) / 2, d - c
    if shape == "oval":
        r, high, mid = 0.27 * (b - a), 0.27 * tall, c + 0.62 * tall
        curve(w, m, mid, r, high, math.tau, 16, 0.045, out + 0.01)
        return mid - high - c - 0.08
    r = 0.36 * (b - a)
    curve(w, m, d - 0.16 - r, r, r, math.pi, 8, 0.035, out + 0.01, rays=3)
    return d - 0.16 - r - c - 0.04


def curve(w, s, z, r, high, turn, n, rim, out, rays=0):
    """A pane with an elliptic edge round (s, z) in a raised rim; a half one has a rail under it."""

    def at(k, more=0.0):
        t = turn * k / n
        return s + (r + more) * math.cos(t), z + (high + more) * math.sin(t)

    ends = [at(k) for k in range(n if turn > 4 else n + 1)]
    w.m.poly([w.at(*q, out) for q in ends], w.mats["glass"])
    for k in range(n):
        w.m.poly([w.at(*q, out + 0.015) for q in (at(k), at(k, rim), at(k + 1, rim), at(k + 1))],
                 w.mats[edge(w)])  # fmt: skip
    if turn < 4:
        w.flat(s - r - rim, s + r + rim, z - rim, z, edge(w), out + 0.015)
    for k in range(1, rays + 1):
        c, d, h = math.cos(math.pi * k / (rays + 1)), math.sin(math.pi * k / (rays + 1)), 0.012
        p = [(0.22, -1), (1.0, -1), (1.0, 1), (0.22, 1)]
        w.m.poly([w.at(s + c * r * e - d * h * f, z + d * high * e + c * h * f, out + 0.01)
                  for e, f in p], w.mats["frame"])  # fmt: skip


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
    if foot and more.get("fan"):  # an arched light as wide as the door with what stands beside it
        rise = more["fan"] if isinstance(more["fan"], float) else min(0.55, (b - a) / 2)
        curve(w, (a + b) / 2, d + 0.1, (b - a) / 2, rise, math.pi, 12, 0.1, 0.02, rays=5)
    if not masonry:
        k, top = 0.11, d - (b - a) / 2 if arch else d
        w.flat(a - k, a, c - (0 if foot else k), top, edge(w), 0.035)
        w.flat(b, b + k, c - (0 if foot else k), top, edge(w), 0.035)
        if not foot and detail > 1:
            w.slab(a - k, b + k, c - k, c, 0.07, edge(w), ends=False)
        elif not foot:
            w.flat(a - k, b + k, c - k, c, edge(w), 0.035)
        if not arch and not (foot and more.get("fan")):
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
    elif masonry and head in ("stone", "brick", "toothed") and not (foot and more.get("fan")):
        w.flat(a - 0.1, b + 0.1, d, d + 0.2, "head" if head == "brick" else "sill", 0.015)
    elif masonry and head == "ends" and not (foot and more.get("fan")):
        for e in (a - 0.24, b + 0.02):
            w.flat(e, e + 0.22, d, d + 0.24, "sill", 0.02)
    if masonry and head == "toothed" and detail:
        n = max(3, round((d - c) / 0.25))
        for k in range(n):
            z0, z1, k_ = c + (d - c) * k / n, c + (d - c) * (k + 1) / n, 0.3 if k % 2 else 0.17
            w.flat(a - k_, a, z0, z1, "sill", 0.015)
            w.flat(b, b + k_, z0, z1, "sill", 0.015)
    if head in ("hood", "pediment"):
        w.slab(a - 0.18, b + 0.18, d + 0.12, d + 0.2, 0.14, edge(w))
    if head == "pediment":
        put, at, m = w.m.poly, w.at, (a + b) / 2
        put([at(a - 0.18, d + 0.2, 0.08), at(b + 0.18, d + 0.2, 0.08), at(m, d + 0.45, 0.08)],
            w.mats[edge(w)])  # fmt: skip
    if not foot:
        told = more.get("shutters", "shutter" in w.mats and look.get("shut", True))
        shutters(w, a, b, c, d, told)
    if more.get("box") and not foot:
        flower_box(w, a, b, c, more["box"])


def shutters(w, a, b, c, d, told):
    """The shutters of a window, `told` true or a colour of their own."""
    if isinstance(told, str):
        leaf = ("wood", "trim_" + told[1:], told)
        w = Wall(w.m, w.at(0, 0)[:2], w.at(w.len, 0)[:2], {"shutter": leaf})
    if not told or "shutter" not in w.mats:
        return
    leaf = min(0.45, (b - a) / 2)
    for s0, s1 in ((a - 0.11 - leaf, a - 0.11), (b + 0.11, b + 0.11 + leaf)):
        if s0 > 0.03 and s1 < w.len - 0.03:
            w.slab(s0, s1, c - 0.05, d + 0.05, 0.05, "shutter")


def flower_box(w, a, b, c, colour):
    """A box of plants under a window, in a colour of its own or in that of the frame."""
    mat = w.mats[edge(w)] if colour is True else ("wood", "trim_" + colour[1:], colour)
    leaves, bloom = ("grass", "box_leaves", "#46603a"), ("grass", "box_bloom", "#b5485a")
    v = Wall(w.m, w.at(0, 0)[:2], w.at(w.len, 0)[:2],
             {"box": mat, "leaves": leaves, "bloom": bloom})  # fmt: skip
    n = max(2, round((b - a) / 0.35))
    v.slab(a, b, c - 0.34, c - 0.14, 0.24, "box")
    for k in range(n):
        s0, s1 = a + (b - a) * k / n, a + (b - a) * (k + 1) / n
        kind = "bloom" if k % 3 == 1 else "leaves"
        v.slab(s0, s1, c - 0.14, c - (0.02 if k % 2 else -0.04), 0.27, kind, under=False)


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
    if kind in SHAPES:
        shaped(w, a, b, c, d, kind)
        return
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


def shaped(w, a, b, c, d, kind):
    """A window of a shape of its own on the wall, with its frame."""
    s, z, e = (a + b) / 2, (c + d) / 2, edge(w)
    if kind == "half":
        curve(w, s, c, (b - a) / 2, d - c, math.pi, 10, 0.09, 0.02, rays=3)
    elif kind == "oval":
        curve(w, s, z, (b - a) / 2, (d - c) / 2, math.tau, 16, 0.08, 0.02)
    elif kind == "diamond":
        for k, mat, out in ((0.1, e, 0.02), (0.0, "glass", 0.035)):
            r, h = (b - a) / 2 + k, (d - c) / 2 + k
            w.m.poly([w.at(*q, out) for q in ((s, z - h), (s + r, z), (s, z + h), (s - r, z))],
                     w.mats[mat])  # fmt: skip
    else:  # three lights between four posts, the middle one higher
        k, half = 0.09, 0.21 * (b - a)
        low = c + 0.74 * (d - c)
        w.flat(a - k, b + k, c - 0.12, low + 0.14, e, 0.02)
        for s0, s1 in ((a, s - half - k), (s + half + k, b)):
            w.flat(s0, s1, c, low, "glass", 0.035)
            w.flat(s0, s1, (c + low) / 2 - 0.025, (c + low) / 2 + 0.025, "frame", 0.045)
        top = d - half if kind == "palladian" else d
        w.flat(s - half - k, s + half + k, low, top + (0 if kind == "palladian" else k), e, 0.025)
        w.flat(s - half, s + half, c, top, "glass", 0.035)
        w.flat(s - half, s + half, (c + low) / 2 - 0.025, (c + low) / 2 + 0.025, "frame", 0.045)
        w.slab(a - k - 0.05, s - half - k, low + 0.08, low + 0.16, 0.09, e)
        w.slab(s + half + k, b + k + 0.05, low + 0.08, low + 0.16, 0.09, e)
        w.slab(a - k - 0.04, b + k + 0.04, c - 0.14, c - 0.06, 0.08, e)
        if kind == "palladian":
            curve(w, s, top, half, half, math.pi, 10, 0.09, 0.035)
        else:
            w.slab(s - half - k - 0.05, s + half + k + 0.05, d + 0.05, d + 0.13, 0.1, e)


def cellar_row(w, z, row):
    """The low windows in a foundation whose top lies at `z`: [(s, kind, more)] on the wall `w`."""
    for s, _, more in row:
        wide, tall = more.get("w", 0.8), more.get("h", 0.32)
        if wide / 2 < s < w.len - wide / 2:
            a, b, top = s - wide / 2, s + wide / 2, z - 0.1
            lay(w, a, b, top - tall, top, "cellar", {"leaves": 2} | more)


def glass(w, a, b, c, d, arch, out):
    """A pane on the wall, with a round head where it has one."""
    s, r = (a + b) / 2, (b - a) / 2
    top, turn = d - r if arch else d, [math.pi * k / 8 for k in range(1, 8)]
    head = [(s + r * math.cos(t), top + r * math.sin(t)) for t in turn] if arch else []
    pts = [(a, c), (b, c), (b, top), *head, (a, top)]
    w.m.poly([w.at(*p, out) for p in pts], w.mats["glass"])


def flat_window(w, s, z0, wide, tall, look, kind="sash", panes=True, more=None):
    """A window laid on the wall, for a gable or a dormer: glass, casing and the meeting rail.
    It has shutters only where its own `more` says so."""
    a, b, c, d = s - wide / 2, s + wide / 2, z0, z0 + tall
    if kind in LAID:
        lay(w, a, b, c, d, kind, {})
        return
    arch = kind == "arch"
    top = d - wide / 2 if arch else d
    shutters(w, a, b, c, top + 0.1 if arch else d, (more or {}).get("shutters"))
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
        mid, told = (c + top) / 2, (more or {}).get("panes") or look.get("panes") or [1, 1, 1, 1]
        w.flat(a, b, mid - 0.025, mid + 0.025, "frame", 0.03)
        for i in range(n):
            across(w, a + wide * i / n, a + wide * (i + 1) / n, c, mid, top, told, 0.03)
