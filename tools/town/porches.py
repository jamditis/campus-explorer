"""What stands before the walls of a house: porches, stoops, bay windows, fences and hedges. Works
in the frame of a houses.House. Pure (tests/py/test_town_sides.py)."""

import itertools
import math
from types import SimpleNamespace

import sides
from facade import Wall
from looks import material, paint

OUT = {"s": (0, -1), "n": (0, 1), "e": (1, 0), "w": (-1, 0)}
LEAN = {"s": "shed_n", "n": "shed_s", "e": "shed_w", "w": "shed_e"}  # a roof that rises to the wall
FREE = 0.85  # from the middle of a door to the posts beside it
PAIR = 0.2  # from the middle of two slender posts to each
ROOFS = {"shed": 0.25, "gable": 0.55, "flat": 0.0, "hip": 0.4}


def rect(house, spec, s):
    """The roof of a porch that a look describes, as a part's row: on the side `s`, `at` (a share of
    the side) its middle, `wide` (metres; without it the whole side) and `deep`."""
    lo, hi = house.extent[s]
    wide = min(max(spec.get("wide", hi - lo), 2.4), hi - lo)
    mid = min(max(lo + (hi - lo) * spec.get("at", 0.5), lo + wide / 2), hi - wide / 2)
    p = house.owner(s, mid, 1)
    face, deep = foot_of(house, p, s, wide), spec.get("deep", 2.1)
    kind = spec.get("roof", "shed")
    two = spec["kind"] == "two"
    low = spec.get("height") or (
        house.base + 2 * house.storey(p) - 0.15 if two else 2.75 + house.base
    )
    sign, out = house.sign(s), OUT[s]
    a, b = sorted((sign * (mid - wide / 2), sign * (mid + wide / 2)))
    c, d = sorted((face, face + (out[0] + out[1]) * deep))
    roof = {"shed": LEAN[s], "flat": "flat", "hip": "hip",
            "gable": "ridge_y" if s in "sn" else "ridge_x"}[kind]  # fmt: skip
    if s in "sn":
        return [a, b, c, d, roof, low, ROOFS[kind]]
    return [c, d, a, b, roof, low, ROOFS[kind]]


def foot_of(house, p, s, wide):
    """Where a porch meets the wall: a roof edge that is mostly over porches moves out of the way
    (houses.meet), under any other one the wall stands in from it."""
    a, b = house.line(p, s)
    return house.face_of(p, s) if wide > 0.5 * (b - a) else house.wall_line(p, s)


def wrapped(house, spec, s, row):
    """A porch round a corner (`wrap` 'left' or 'right'): the front's roof `row` up to the corner,
    a strip `along` metres of that side, and the corner between them, [(row, name, the sides
    where it goes on)]. The sides are those of the porch, seen from outside."""
    order, back = "senw", {"s": "n", "n": "s", "e": "w", "w": "e"}
    r = order[(order.index(s) + (1 if spec["wrap"] == "right" else -1)) % 4]
    lo, hi = house.extent[r]
    along = min(spec.get("along", (hi - lo) / 2), hi - lo)
    p = house.owner(r, lo if spec["wrap"] == "right" else hi, 1)
    face, deep = foot_of(house, p, r, along), row[3] - row[2] if s in "sn" else row[1] - row[0]
    x, y = (0, 2) if s in "sn" else (2, 0)  # where a row holds what lies along the front
    front, side, corner = list(row), list(row), list(row)
    way, out = (1 if r in "ne" else -1), (1 if s in "ne" else -1)
    front[x + (1 if way > 0 else 0)] = face
    side[x], side[x + 1] = corner[x], corner[x + 1] = sorted((face, face + way * deep))
    wall = row[y] if out > 0 else row[y + 1]
    side[y], side[y + 1] = sorted((wall, wall - out * along))
    side[4] = LEAN[r] if row[4] != "flat" else "flat"
    corner[4] = "hip_" + s + r if row[4] != "flat" else "flat"
    return [(front, "front", r), (side, "side", s), (corner, "corner", back[s] + back[r])]


def porch(house, p, spec, shut):
    """The porch under the roof `p`: open, enclosed or of two storeys. `shut`: the side of it that
    is the house's wall. A piece of one that goes round a corner (`p.piece`) is open to the next
    (`p.joined`)."""
    m, mats, low = house.m, house.mats, house.low
    back = {"s": "n", "n": "s", "e": "w", "w": "e"}
    corner = p.piece == "corner"
    out = p.joined and back[p.joined[0]] if corner else back[shut]
    i = {s: 0.25 for s in "senw"} | {s: 0.0 for s in ("" if corner else shut) + p.joined}
    x0, x1, y0, y1 = p.x0 + i["w"], p.x1 - i["e"], p.y0 + i["s"], p.y1 - i["n"]
    line = {"s": ((x0, y0), (x1, y0)), "e": ((x1, y0), (x1, y1)), "n": ((x1, y1), (x0, y1)),
            "w": ((x0, y1), (x0, y0))}  # fmt: skip
    ring_ = [house.xy(*q) for q in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    house.fronts.append(ring_)
    foot = min(house.ground(*q) for q in ring_) - 0.3
    under = mats["base"] if spec.get("solid", True) else mats["trim"]
    under = DARK if spec.get("lattice") else under
    m.prism(ring_, foot, low + house.base - 0.12, under, top=False)
    slab = under if spec["kind"] == "enclosed" else mats["floor"]  # no floor shows under a wall
    slab = mats["trim"] if spec["kind"] == "enclosed" and spec.get("lattice") else slab
    m.prism(ring_, low + house.base - 0.12, low + house.base, slab, bottom=True)
    level = p.kind == "flat" or p.kind.startswith("ridge")
    top = lambda x, y: p.low - 0.1 if level else p.z(x, y) - 0.1  # noqa: E731
    open_ = [s for s in "senw" if s not in p.joined and (corner or s != shut)]
    if spec.get("lattice"):
        for s in open_:
            lattice(house, *line[s], own_colour(house, spec["lattice"]))
    if spec.get("balcony") and p.kind == "flat":
        for s in open_:
            balcony(house, line[s], s, p.low + 0.02, own_colour(house, spec["balcony"]))
    (ax, ay), (bx, by) = line[out]
    length = math.dist((ax, ay), (bx, by))
    begin = house.sign(out) * (ax if out in "sn" else ay)
    doors = [(t - begin, half) for t, half in house.groups] if out == house.head else []
    doors = [(t, half) for t, half in doors if -0.3 < t < length + 0.3]
    if "steps" in spec and not (doors and "porches" in house.usual):
        ways = [] if spec["steps"] is False else [(length * spec["steps"], FREE)]
    else:
        ways = doors or ([] if p.piece in ("side", "corner") else [(length / 2, FREE)])
    more = PAIR + 0.05 if spec.get("pairs") else 0.0  # two posts take more room beside a door
    free = [(t, half + more) for t, half in doors + ways]
    cuts, gates = spaced(length, free, ways, length / spec["bays"] if spec.get("bays") else 2.5)
    if p.kind.startswith("ridge"):  # the gable over the beam
        ends = line[out]
        mid = p.ridge(*ends)
        if mid:
            house.face([(*ends[0], p.low - 0.1), (*ends[1], p.low - 0.1), (*ends[1], p.z(*ends[1])),
                        (*mid, p.z(*mid)), (*ends[0], p.z(*ends[0]))], "trim")  # fmt: skip
    if spec["kind"] == "enclosed":
        walls(house, p, spec, line, open_, out, ways, cuts)
    else:
        places = {}
        for s in open_:
            side = math.dist(*line[s])
            k = max(1, round(side / 2.6))
            places[s] = cuts if s == out else [side * j / k for j in range(k + 1)]
        if spec.get("arches"):  # they all spring from one height, that of the widest
            clear = [b - a for s in open_ for a, b in gaps(places[s], math.dist(*line[s]), spec)]
            spec = {"rise": max(clear) / 2} | spec
        floors = [(house.base, None)]
        if spec["kind"] == "two":
            deck = house.base + house.storey(None)
            m.prism(ring_, low + deck - 0.25, low + deck, mats["trim"], bottom=True)
            floors = [(house.base, deck - 0.25), (deck, None)]
        for z, head in floors:
            for s in open_:
                if p.joined:  # the next piece has the post where the two meet
                    near = "senw"[("senw".index(s) - 1) % 4], "senw"[("senw".index(s) + 1) % 4]
                    spec = spec | {"bare": [t for t, q in zip((0, -1), near, strict=True)
                                            if corner and q in p.joined]}  # fmt: skip
                bay(house, line[s], s, places[s], gates if s == out and z == house.base else (), z,
                    (lambda *q, h=head: h) if head else top, spec)  # fmt: skip
    u = ((bx - ax) / length, (by - ay) / length)
    for t, half in ways:
        steps(house, (ax + u[0] * t, ay + u[1] * t), out, half - 0.1, 0.0, spec.get("flight"))


DARK = ("wood", "trim_24221f", "#24221f")  # the shade under a floor, behind its lattice


def own_colour(house, said):
    """`true`: the colour of the trim; or a colour of its own."""
    return house.mats["trim"] if said is True else paint(said)


def lattice(house, a, b, mat):
    """Crossed slats between the ground and the floor of a porch, in a frame."""
    w = Wall(house.m, house.xy(*a), house.xy(*b), house.mats | {"slat": mat})
    top = house.low + house.base - 0.12
    foot = min(house.ground(*house.xy(*q)) for q in (a, b)) + 0.04
    high = top - foot
    if high < 0.2:
        return
    near = house.fine > 1
    w.slab(0, w.len, top - 0.07, top, 0.045, "slat", ends=False)
    w.slab(0, w.len, foot, foot + 0.07, 0.045, "slat", ends=False)
    n = max(1, round(w.len / 2.4))
    for k in range(n + 1):
        s = min(max(w.len * k / n, 0.05), w.len - 0.05)
        w.slab(s - 0.05, s + 0.05, foot, top, 0.05, "slat", under=False)
    step, wide = (0.17, 0.055) if near else (0.4, 0.13)
    for k in range(-math.ceil(high / step), math.ceil(w.len / step)):
        lo, hi = max(0.0, -k * step), min(high, w.len - wide - k * step)
        if hi - lo < 0.02:
            continue
        s, t = k * step + lo, k * step + hi
        up = [(s, lo), (s + wide, lo), (t + wide, hi), (t, hi)]
        w.m.poly([w.at(q, foot + z, 0.018) for q, z in up], mat)
        w.m.poly([w.at(w.len - q, foot + z, 0.028) for q, z in up[::-1]], mat)


def balcony(house, ends, s, z, mat):
    """A rail round the flat roof of a porch: posts at its corners and about every two metres."""
    (ax, ay), (bx, by) = ends
    length, away = math.dist(*ends), OUT[s]
    u = ((bx - ax) / length, (by - ay) / length)
    at = lambda t: (ax + u[0] * t - away[0] * 0.08, ay + u[1] * t - away[1] * 0.08)  # noqa: E731
    along, n = house.u if s in "sn" else house.v, max(1, round(length / 2.2))
    cuts = [min(max(length * k / n, 0.08), length - 0.08) for k in range(n + 1)]
    for t in cuts:
        house.m.box(house.xy(*at(t)), along, (0.06, 0.06), house.low + z, house.low + z + 0.98, mat)
    for a, b in zip(cuts, cuts[1:], strict=False):
        rails(house, at, along, a, b, z, mat)


def braces(house, at, mids, length, head, mat):
    """Curved brackets from the posts of a porch to the beam over them, to both sides."""
    w = Wall(house.m, house.xy(*at(0.0)), house.xy(*at(length)), house.mats)
    deep, n = 0.42, 4 if house.fine > 1 else 2
    bow = [(deep * (1 - math.sin(math.pi / 2 * k / n)), deep * (1 - math.cos(math.pi / 2 * k / n)))
           for k in range(n + 1)]  # fmt: skip
    for t in mids:
        top = house.low + head(*at(t)) - 0.22
        for way in (-1, 1):
            if not 0.0 <= t + way * 0.5 <= length:
                continue
            for (s0, d0), (s1, d1) in zip(bow, bow[1:], strict=False):
                ring = [(t + way * (0.06 + s0), top - d0), (t + way * (0.06 + s1), top - d1),
                        (t + way * 0.06, top - d1), (t + way * 0.06, top - d0)]  # fmt: skip
                ring = [q for k, q in enumerate(ring) if q != ring[k - 1]]
                for r, out in ((ring, 0.02), (ring[::-1], -0.02)):
                    pts = r if (way < 0) == (out > 0) else r[::-1]
                    w.m.poly([w.at(s, z, out) for s, z in pts], mat)


def spaced(length, free, ways, step):
    """Where the posts of a porch stand along its front: at both ends and beside every door (`free`,
    [(middle, half)]), between them about every `step` metres; and which of the bays are open
    (`ways`): [metres], {number of the bay}."""
    edges = []
    for t, half in sorted(set(free)):
        a, b = max(0.0, t - half), min(length, t + half)
        a, b = 0.0 if a < 0.7 else a, length if b > length - 0.7 else b
        if edges and a < edges[-1][1] + 0.3:
            edges[-1][1] = max(b, edges[-1][1])
        else:
            edges.append([a, b])
    cuts = [0.0]
    for a, b in [*edges, [length, length]]:
        n = max(1, round((a - cuts[-1]) / step))
        cuts += [cuts[-1] + (a - cuts[-1]) * (k + 1) / n for k in range(n)] if a > cuts[-1] else []
        cuts += [b] if b > a else []
    gates = {k for k, (a, b) in enumerate(zip(cuts, cuts[1:], strict=False))
             if any(a <= t <= b for t, _ in ways)}  # fmt: skip
    return cuts, gates


def walls(house, p, spec, line, open_, out, ways, cuts):
    """An enclosed porch: a band of windows on every open side, and a door before each of the
    house's, with the words of `door` as a window row's (sides.py)."""
    m, mats = house.m, house.mats
    if spec.get("wall"):
        mats = mats | {"wall": house.paint(spec["wall"])}
    head = p.low - (0.0 if p.kind != "flat" else 0.05)
    leaves = 1 if spec.get("glazing", "sash") == "picture" else 2
    for s in open_:
        a, b = line[s]
        w = Wall(m, house.xy(*a), house.xy(*b), mats)
        k = max(1, round(w.len / 2.4))
        where = cuts if s == out else [w.len * j / k for j in range(k + 1)]
        leaf = {"light": 0.6} | spec.get("door", {})
        row = [(t, "door", leaf) for t, _ in ways] if s == out else []
        kind = "picture" if leaves == 1 else "pair"
        for c, d in zip(where, where[1:], strict=False):
            if d - c > 0.9 and not (s == out and any(c <= t <= d for t, _ in ways)):
                more = {"w": d - c - 0.45, "h": 1.45, "sill": 0.75, "leaves": leaves}
                row.append(((c + d) / 2, kind, more))
        sides.strip(w, house.low + house.base, house.low + head, row, house.look, 1)
        if spec.get("knee"):
            knee(w, house.low + house.base, house.low + head, where, row, house.paint(spec["knee"]))
        za, zb = p.z(*a), p.z(*b)
        if max(za, zb) > head + 0.05:  # up to a roof that leans on the house
            house.face([(*a, head), (*b, head), (*b, zb), (*a, za)], "wall")


def knee(w, z0, z1, cuts, row, mat):
    """The low wall `mat` under the windows of an enclosed porch, and the square posts on it."""
    w.mats, top = w.mats | {"knee": mat}, z0 + 0.62
    at = [0.0, *(q for t, kind, _ in row if kind == "door" for q in (t - 0.6, t + 0.6)), w.len]
    for a, b in zip(at[::2], at[1::2], strict=True):
        w.flat(a, b, z0, top, "knee", 0.015)
    for t in cuts:
        t = min(max(t, 0.09), w.len - 0.09)
        if all(kind != "door" or abs(t - q) > 0.7 for q, kind, _ in row):
            w.slab(t - 0.09, t + 0.09, top, z1, 0.05, "trim")


def middles(cuts, length, spec):
    """Where the posts (or pairs of them) at `cuts` have their middles: whole within the side."""
    end = 0.12 + (PAIR if spec.get("pairs") else 0.0)
    return [min(max(t, end), length - end) for t in cuts]


def gaps(cuts, length, spec):
    """What is clear between the posts of one side for its arches [(from, to)]."""
    half = PAIR + 0.09 if spec.get("pairs") else 0.14
    at = middles(cuts, length, spec)
    clear = [(a + half, b - half) for a, b in zip(at, at[1:], strict=False)]
    return [(a, b) for a, b in clear if b - a > 0.6] or [(0.0, 0.0)]


def bay(house, ends, s, cuts, gates, z, head, spec):
    """One open side of a porch: posts at `cuts`, the beam over them, the rail between them but in
    the bays `gates`."""
    m, mats, low = house.m, house.mats, house.low
    (ax, ay), (bx, by) = ends
    length = math.dist(*ends)
    u = ((bx - ax) / length, (by - ay) / length)
    inner = (-OUT[s][0], -OUT[s][1])
    at = lambda t: (ax + u[0] * t + inner[0] * 0.12, ay + u[1] * t + inner[1] * 0.12)  # noqa: E731
    along = house.u if s in "sn" else house.v
    kind = spec.get("posts", "square")
    skip = {cuts[k] for k in spec.get("bare", ())}
    pair = PAIR if spec.get("pairs") else 0.0  # two slender columns side by side
    mids = middles(cuts, length, spec)
    spring = arcade(house, at, length, cuts, z, head, spec) if spec.get("arches") else None
    for cut, t in zip(cuts, mids, strict=True):
        if cut in skip or house.before_a_door(at(t)):  # a porch too narrow for its door
            continue
        for q in {at(t - pair), at(t + pair)}:
            post(house, q, kind, z, spring or head(*q), 0.09 if pair else 0.14)
    if spec.get("brackets") and not spring and kind != "pier":
        braces(house, at, [t for c, t in zip(cuts, mids, strict=True) if c not in skip], length,
               head, mats["trim"])  # fmt: skip
    e = [head(*at(t)) for t in (0.0, length)]
    if abs(e[0] - e[1]) < 0.05 and not spring:  # the beam, where the roof's edge is level
        c = at(length / 2)
        m.box(house.xy(*c), along, (length / 2, 0.07), low + e[0] - 0.22, low + e[0], mats["trim"],
              bottom=True)  # fmt: skip
    if spec.get("rail", True) is False:
        return
    rail = mats["rail"] if "rail" in mats else mats["trim"]
    # from post to post, into both; where the next piece has the post, to the joint
    run = [(c, c) if c in skip else (t - pair, t + pair) for c, t in zip(cuts, mids, strict=True)]
    for k, ((_, a), (b, _)) in enumerate(zip(run, run[1:], strict=False)):
        if k in gates or b - a < 0.1:
            continue
        c = at((a + b) / 2)
        if spec.get("rail") == "wall":
            m.box(
                house.xy(*c),
                along,
                ((b - a) / 2, 0.1),
                low + z,
                low + z + 0.75,
                mats["pier" if kind == "pier" else "wall"],
            )
            continue
        rails(house, at, along, a, b, z, rail, spec.get("rail") == "crossed")


def rails(house, at, along, a, b, z, rail, crossed=False):
    """A top and a bottom bar from a to b along `at` and the flat bars between them, fewer and
    broader ones on a house far from the route. `crossed`: two slanting bars in each field."""
    m, low, c = house.m, house.low, at((a + b) / 2)
    for z0, z1 in ((0.82, 0.9), (0.1, 0.16)):
        m.box(house.xy(*c), along, ((b - a) / 2, 0.03), low + z + z0, low + z + z1, rail,
              bottom=True)  # fmt: skip
    if not house.fine:
        return
    if crossed:
        crosses(house, at, a, b, z, rail)
        return
    step, half = (0.17, 0.02) if house.fine > 1 else (0.27, 0.027)
    w, n = Wall(m, house.xy(*at(a)), house.xy(*at(b)), house.mats), max(2, round((b - a) / step))
    for j in range(1, n):
        t = (b - a) * j / n
        for out in (0.015, -0.015):  # a flat bar seen from both sides
            r = [w.at(t + k * half, low + z + h, out)
                 for k, h in ((-1, 0.16), (1, 0.16), (1, 0.82), (-1, 0.82))]  # fmt: skip
            m.poly(r if out > 0 else r[::-1], rail)


def crosses(house, at, a, b, z, rail):
    """A cross in each field of a rail, the fields about a metre wide, with a bar between two."""
    w = Wall(house.m, house.xy(*at(a)), house.xy(*at(b)), house.mats)
    n, lo, hi = max(1, round((b - a) / 1.0)), house.low + z + 0.16, house.low + z + 0.82
    wide = (b - a) / n
    for j in range(n):
        s, t = wide * j, wide * (j + 1)
        bars = [[(s, lo), (s + 0.07, lo), (t, hi), (t - 0.07, hi)],
                [(t - 0.07, lo), (t, lo), (s + 0.07, hi), (s, hi)]]  # fmt: skip
        if j < n - 1:
            bars.append([(t - 0.02, lo), (t + 0.02, lo), (t + 0.02, hi), (t - 0.02, hi)])
        for k, ring in enumerate(bars):
            for out in (0.012 + 0.006 * k, -0.012 - 0.006 * k):
                pts = [w.at(q, h, out) for q, h in ring]
                w.m.poly(pts if out > 0 else pts[::-1], rail)


def deck(house, spec):
    """A floor before a door without a roof over it, as high as the floor of the house: boards on
    posts, or with `solid` a terrace of the foundation's masonry; a rail round it (`rail`: false,
    or crossed), `lattice` under it, and `steps` away from the house at that share of its width."""
    s = house.side_named(spec.get("side", "front"))
    lo, hi = house.extent[s]
    half, sign = min(spec.get("wide", 3.5), hi - lo) / 2, house.sign(s)
    t = min(max(lo + (hi - lo) * spec.get("at", 0.5), lo + half), hi - half)
    face, away = house.wall_line(house.owner(s, t, 1), s), OUT[s]
    deep, z = spec.get("deep", 3.0), house.base - 0.02
    spot = lambda t, d: ((sign * t, face + away[1] * d) if s in "sn" else  # noqa: E731
                         (face + away[0] * d, sign * t))  # fmt: skip
    m, mats, low, along = house.m, house.mats, house.low, house.u if s in "sn" else house.v
    c = house.xy(*spot(t, deep / 2))
    corners = [spot(t - half, 0), spot(t - half, deep), spot(t + half, deep), spot(t + half, 0)]
    foot = min(house.ground(*house.xy(*q)) for q in corners) - 0.2
    if spec.get("solid") or spec.get("lattice"):
        under = mats["base"] if spec.get("solid") else DARK
        m.box(c, along, (half - 0.02, deep / 2 - 0.02), foot, low + z - 0.12, under)
    m.box(c, along, (half, deep / 2), low + z - 0.12, low + z, mats["floor"], bottom=True)
    way = -half + 2 * half * spec.get("steps", 0.5) if spec.get("steps", 0.5) is not False else None
    if way is not None:
        way = min(max(way, 0.65 - half), half - 0.65)
        steps(house, spot(t + way, deep), s, 0.6, 0.0, spec.get("flight"))
    rail, high = mats.get("rail", mats["trim"]), spec.get("rail", True)
    beside = house.v if s in "sn" else house.u
    for k, (p, q) in enumerate(itertools.pairwise(corners)):  # left, front and right, from outside
        long = math.dist(p, q)
        u = ((q[0] - p[0]) / long, (q[1] - p[1]) / long)
        at = lambda d, p=p, u=u: (p[0] + u[0] * d - u[1] * 0.08,  # noqa: E731
                                  p[1] + u[1] * d + u[0] * 0.08)  # fmt: skip
        gate = [half + way - 0.65, half + way + 0.65] if k == 1 and way is not None else []
        ends = [0.08, *gate, long - 0.08]
        for a, b in zip(ends[::2], ends[1::2], strict=True):
            if b - a < 0.1:
                continue
            n = max(1, round((b - a) / 2.0))
            cuts = [a + (b - a) * j / n for j in range(n + 1)]
            for d in cuts:
                g, top = house.xy(*at(d)), low + z + (0.98 if high else -0.01)
                m.box(g, along, (0.05, 0.05), house.ground(*g) - 0.2, top, rail)
            for c, d in itertools.pairwise(cuts) if high else ():
                rails(house, at, along if k == 1 else beside, c, d, z, rail, high == "crossed")
        if spec.get("lattice") and not spec.get("solid"):
            lattice(house, p, q, own_colour(house, spec["lattice"]))


def arcade(house, at, length, cuts, z, head, spec):
    """The wall over the posts of one side with a round arch between each two, flush with the edge
    of the porch. `arches`: 'trim' or 'wall', what it is made of; `rise`: the height of the widest.
    Returns the height where they spring and the posts end."""
    low, mat = house.low, house.mats["wall" if spec["arches"] == "wall" else "trim"]
    top = min(head(*at(0.0)), head(*at(length))) - 0.24
    most = min(spec["rise"], top - z - 1.5)
    spring, n, line = top - most, 12, [(0.0, top - most)]
    for a, b in gaps(cuts, length, spec):
        c, r = (a + b) / 2, (b - a) / 2
        high = min(r, most)
        line += [(c - r * math.cos(math.pi * k / n), spring + high * math.sin(math.pi * k / n))
                 for k in range(n + 1)]  # fmt: skip
    line.append((length, spring))
    w = Wall(house.m, house.xy(*at(0.0)), house.xy(*at(length)), house.mats)
    for (s, zs), (t, zt) in zip(line, line[1:], strict=False):
        if t - s < 1e-3:
            continue
        ts, tt = head(*at(s)), head(*at(t))
        front = [(s, zs), (t, zt), (t, tt), (s, ts)]
        w.m.poly([w.at(q, low + h, 0.12) for q, h in front], mat)
        w.m.poly([w.at(q, low + h, -0.12) for q, h in front[::-1]], mat)
        w.m.poly([w.at(s, low + zs, -0.12), w.at(t, low + zt, -0.12), w.at(t, low + zt, 0.12),
                  w.at(s, low + zs, 0.12)], mat)  # fmt: skip
    return spring


def post(house, q, kind, z, top, round_=0.14):
    m, mats, low = house.m, house.mats, house.low
    c = house.xy(*q)
    if kind == "pier":  # a pillar of masonry and a stout post on it
        m.box(c, house.u, (0.26, 0.26), low + z, low + z + 1.05, mats["pier"])
        m.box(c, house.u, (0.15, 0.15), low + z + 1.05, low + top, mats["trim"])
    elif kind in ("round", "turned"):
        r, n = (round_, 10) if kind == "round" else (0.06, 6)
        for r1, z0, z1 in ((r, z, top), (r * 1.4, z, z + 0.12), (r * 1.4, top - 0.12, top)):
            pts = [(c[0] + r1 * math.cos(math.tau * k / n), c[1] + r1 * math.sin(math.tau * k / n))
                   for k in range(n)]  # fmt: skip
            m.prism(pts, low + z0, low + z1, mats["trim"])
    elif kind == "iron":
        m.box(c, house.u, (0.03, 0.03), low + z, low + top, mats["iron"])
    elif kind != "none":
        half = 0.13 if kind == "box" else 0.08
        m.box(c, house.u, (half, half), low + z, low + top, mats["trim"])


def steps(house, mid, out, wide=0.75, foot=0.0, flight=None):
    """Steps from the floor of a porch, a stoop or a door to the ground; `flight`: they run so many
    metres out, with a rail at both sides, and if they are of wood they are open below."""
    away, along = OUT[out], house.u if out in "sn" else house.v
    far = foot + flight if flight else 0.9
    spot = house.xy(mid[0] + away[0] * far, mid[1] + away[1] * far)
    drop = house.low + house.base - house.ground(*spot)
    n = max(0, min(9, math.ceil(drop / 0.19) - 1))
    tread = flight / n if flight and n else 0.28
    mat = house.mats.get("steps", house.mats["floor"])
    timber = flight and mat[0] == "wood"
    for k in range(n):
        d = foot + tread * (k + 0.5)
        c = house.xy(mid[0] + away[0] * d, mid[1] + away[1] * d)
        top = house.low + house.base - (k + 1) * drop / (n + 1)
        if timber:  # a board to step on and one behind it
            house.m.box(c, along, (wide, tread / 2 + 0.015), top - 0.05, top, mat, bottom=True)
            c = house.xy(mid[0] + away[0] * (d - tread / 2), mid[1] + away[1] * (d - tread / 2))
            house.m.box(c, along, (wide - 0.03, 0.012), top, top + drop / (n + 1) - 0.05, mat)
            continue
        house.m.box(c, along, (wide, tread / 2), house.ground(*c) - 0.2, top, mat)
    if flight and n:
        for side in (-1, 1):
            hand_rail(house, mid, out, side * (wide - 0.05), (foot + 0.05, far - 0.05), drop, n,
                      mat if timber else None)  # fmt: skip


def hand_rail(house, mid, out, aside, run, drop, n, string=None):
    """The rail at one side of a flight of `n` steps, `aside` metres from its middle, from the
    first to the last of `run`: a post at each end, two slanting bars and the bars between
    them. `string`: what the slanting board is made of that carries steps of wood; the posts then
    stand on the ground."""
    m, away, usual = house.m, OUT[out], house.mats.get("rail", house.mats["trim"])
    mat = house.mats.get("step_rail", usual)
    along = house.u if out in "sn" else house.v
    spot = lambda d: house.xy(mid[0] + away[0] * d + away[1] * aside,  # noqa: E731
                              mid[1] + away[1] * d + away[0] * aside)  # fmt: skip
    first, last = (house.low + house.base - drop * k / (n + 1) for k in (1, n))
    line = lambda d: first + (last - first) * (d - run[0]) / (run[1] - run[0])  # noqa: E731
    for d in run:
        under = house.ground(*spot(d)) - 0.2 if string else line(d) - 0.1
        m.box(spot(d), along, (0.05, 0.05), under, line(d) + 0.98, mat)
    (p, q), (a, b) = map(spot, run), map(line, run)
    half = (along[0] * 0.03, along[1] * 0.03)
    bars = [(0.12, 0.18, mat), (0.84, 0.92, mat), *([(-0.3, 0.04, string)] if string else [])]
    for lo, hi, mat_ in bars:
        ring = [(p, a + lo), (q, b + lo), (q, b + hi), (p, a + hi)]
        for t in (1, -1):  # both faces, whichever way the flight looks
            face = [(c[0] + half[0] * t, c[1] + half[1] * t, z) for c, z in ring]
            m.poly(outward(face, (along[0] * t, along[1] * t, 0)), mat_)
        for z, up in ((hi, 1), (lo, -1)):
            face = [(c[0] + half[0] * t, c[1] + half[1] * t, h + z)
                    for c, h, t in ((p, a, -1), (q, b, -1), (q, b, 1), (p, a, 1))]  # fmt: skip
            m.poly(outward(face, (0, 0, up)), mat_)
    count = round((run[1] - run[0]) / (0.17 if house.fine > 1 else 0.27)) if house.fine else 0
    for k in range(1, count):
        d = run[0] + (run[1] - run[0]) * k / count
        m.box(spot(d), along, (0.015, 0.015), line(d) + 0.18, line(d) + 0.84, mat, top=False)


def outward(face, way):
    """A flat face turned so that it looks along `way`."""
    (ax, ay, az), (bx, by, bz), (cx, cy, cz) = face[:3]
    u, v = (bx - ax, by - ay, bz - az), (cx - bx, cy - by, cz - bz)
    look = (u[1] * v[2] - u[2] * v[1]) * way[0] + (u[2] * v[0] - u[0] * v[2]) * way[1]
    return face if look + (u[0] * v[1] - u[1] * v[0]) * way[2] > 0 else face[::-1]


def stoop(house, spec, s):
    """A landing before a door with steps; `hood`: a small roof over it, its shape `roof` (shed,
    gable, flat, round), its height `rise`, on `brackets`; `rail`: rails beside the steps."""
    lo, hi = house.extent[s]
    half, sign = min(spec.get("wide", 1.7), hi - lo) / 2, house.sign(s)
    t = min(max(lo + (hi - lo) * spec.get("at", 0.5), lo + half), hi - half)
    if s == house.head and house.groups:  # before the door that is nearest
        t, wide = min(house.groups, key=lambda g: abs(g[0] - t))
        half = max(half, wide)
    p = house.owner(s, t, 1)
    face, away, deep = house.wall_line(p, s), OUT[s], spec.get("deep", 1.2)
    spot = lambda t, d: ((sign * t, face + away[1] * d) if s in "sn" else  # noqa: E731
                         (face + away[0] * d, sign * t))  # fmt: skip
    c, along = house.xy(*spot(t, deep / 2)), house.u if s in "sn" else house.v
    house.m.box(c, along, (half, deep / 2), house.ground(*c) - 0.2, house.low + house.base - 0.02,
                house.mats.get("steps", house.mats["floor"]))  # fmt: skip
    flight = spec.get("flight") or (1.2 if spec.get("rail") else None)  # a rail needs its steps
    steps(house, spot(t, deep), s, min(half, 0.75), 0.0, flight)
    if spec.get("hood"):
        z = house.base + 2.45
        w = Wall(house.m, house.xy(*spot(lo, 0)), house.xy(*spot(hi, 0)), house.mats)
        a, b, d = t - lo - half, t - lo + half, min(deep, 1.0)
        house_roof(w, a, b, d, house.low + z, spec.get("roof", "shed"), spec.get("rise", 0.45))
        for s0 in (a + 0.06, b - 0.14) if spec.get("brackets") else ():
            bracket(w, s0, house.low + z - 0.12, d * 0.8)


def bracket(w, s, z, deep, wide=0.08, high=0.55):
    """A bracket under a hood: a slanted timber from the wall to its edge."""
    at, put, mat = w.at, w.m.poly, w.mats["trim"]
    foot, head, tip = (z - high, 0.0), (z, 0.0), (z, deep)
    for q, ring in ((s, (head, foot, tip)), (s + wide, (foot, head, tip))):
        put([at(q, h, o) for h, o in ring], mat)
    put([at(s, *foot), at(s + wide, *foot), at(s + wide, *tip), at(s, *tip)], mat)


def pent(house, spec):
    """A narrow roof along a wall: `side`, `from`, `to` (shares), over the ground floor or at `z`
    (metres over the ground), `deep`, `rise`."""
    s = house.side_named(spec.get("side", "front"))
    lo, hi = house.extent[s]
    a, b = (lo + (hi - lo) * spec.get(k, d) for k, d in (("from", 0), ("to", 1)))
    p, rise = house.owner(s, (a + b) / 2, 1), spec.get("rise", 0.4)
    ends = p.side(s)
    w = Wall(house.m, house.xy(*ends[0]), house.xy(*ends[1]), house.mats)
    t0 = house.line(p, s)[0]
    z = spec.get("z", house.base + house.storey(p) - 0.15)
    house_roof(w, max(a - t0, 0.0), min(b - t0, w.len), spec.get("deep", 0.6), house.low + z,
               "shed", rise)  # fmt: skip


def house_roof(w, a, b, deep, z, kind, rise):
    """A small roof on the wall from a to b: 'shed', 'gable', 'flat', 'round'."""
    at, put = w.at, w.m.poly
    roof, trim = w.mats["roof"], w.mats["trim"]
    w.slab(a, b, z - 0.12, z, deep, "trim")
    if kind == "shed":
        put([at(a, z, deep), at(b, z, deep), at(b, z + rise, 0), at(a, z + rise, 0)], roof)
        put([at(a, z, 0), at(a, z, deep), at(a, z + rise, 0)], trim)
        put([at(b, z, deep), at(b, z, 0), at(b, z + rise, 0)], trim)
    elif kind == "gable":
        m = (a + b) / 2
        put([at(a, z, deep), at(b, z, deep), at(m, z + rise, deep)], trim)
        put([at(b, z, deep), at(b, z, 0), at(m, z + rise, 0), at(m, z + rise, deep)], roof)
        put([at(a, z, 0), at(a, z, deep), at(m, z + rise, deep), at(m, z + rise, 0)], roof)
    elif kind == "round":
        m, r, n = (a + b) / 2, (b - a) / 2, 10
        line = [(m + r * math.cos(math.pi * k / n), z + rise * math.sin(math.pi * k / n))
                for k in range(n + 1)]  # fmt: skip
        put([at(*q, deep) for q in line], trim)
        for q, t in zip(line, line[1:], strict=False):
            put([at(*q, deep), at(*q, 0), at(*t, 0), at(*t, deep)], roof)


def plan_of(shape, wide):
    """The plan of a tower round its middle, anticlockwise."""
    if shape == "rounded":  # a square one with round corners
        r = wide * 0.28
        q = wide / 2 - r
        return [(cx * q + r * math.cos(t), cy * q + r * math.sin(t))
                for cx, cy, k in ((1, -1, 3), (1, 1, 0), (-1, 1, 1), (-1, -1, 2))
                for t in (math.pi / 2 * (k + j / 3) for j in range(4))]  # fmt: skip
    n = {"round": 12, "octagon": 8, "square": 4}[shape]
    r = wide / 2 / math.cos(math.pi / n)
    turn = [math.tau * (k + 0.5) / n for k in range(n)]
    return [(r * math.cos(t), r * math.sin(t)) for t in turn]


def outline(shape, wide, deep):
    """The plan of a bay window from the wall and back to it, [(along, out)]."""
    h = wide / 2
    if shape == "square":
        return [(-h, 0), (-h, deep), (h, deep), (h, 0)]
    if shape == "round":
        return [
            (-h * math.cos(math.pi * k / 6), deep * math.sin(math.pi * k / 6)) for k in range(7)
        ]
    k = min(deep, wide * 0.3)
    return [(-h, 0), (-h + k, deep), (h - k, deep), (h, 0)]


def bay_window(w, s, z0, z1, spec, look, detail, storeys, foot):
    """A bay on the wall `w` round `s` from z0 to z1: `storeys` rows of windows on every face, a
    skirt down to `foot` (None: it hangs over the ground on a sloped underside), a roof."""
    shape = outline(spec.get("shape", "canted"), spec.get("wide", 2.6), spec.get("deep", 0.85))
    mats = w.mats | ({"wall": spec["paint"]} if "paint" in spec else {})
    under = paint(spec["under"]) if "under" in spec else mats["trim"]
    tall = (z1 - z0) / storeys
    pts = [(s + a, o) for a, o in shape]
    for (a, oa), (b, ob) in zip(pts, pts[1:], strict=False):
        f = Wall(w.m, w.at(a, 0, oa)[:2], w.at(b, 0, ob)[:2], mats)
        for k in range(storeys):
            kind = spec.get("windows", "sash")
            n = max(1, round(f.len / 1.5))
            wide = min(sides.KINDS[kind][0], f.len / n - 0.3)
            row = (
                [(f.len * (j + 0.5) / n, kind, {"w": wide}) for j in range(n)] if wide > 0.4 else []
            )
            sides.strip(
                f, z0 + tall * k, z0 + tall * (k + 1), row, look | {"heads": "none"}, detail
            )
        if foot is not None:
            f.flat(0, f.len, foot, z0, "base")
        else:  # the sloped underside of a bay that hangs over the ground
            c = lambda q: (s + (q - s) * 0.75)  # noqa: E731
            w.m.poly([w.at(c(a), z0 - 0.45, 0), w.at(c(b), z0 - 0.45, 0), w.at(b, z0, ob),
                      w.at(a, z0, oa)], under)  # fmt: skip
        f.slab(-0.05, f.len + 0.05, z1 - 0.18, z1, 0.1, "trim", under=True)
    kind, rise = spec.get("roof", "hip"), spec.get("rise", 0.6)
    if kind == "none":
        return
    over = [(s + (a - s) * 1.08, o + 0.12 if o else 0) for a, o in pts]
    deep = max(o for _, o in over)
    if kind == "gable":
        house_roof(w, over[0][0], over[-1][0], deep, z1 + 0.1, "gable", max(rise, 0.8))
        return
    if kind == "flat":
        w.m.poly([w.at(a, z1, o) for a, o in over], w.mats["trim"])
        return
    for (a, oa), (b, ob) in zip(over, over[1:], strict=False):
        t = [min(max(q, s - 0.5), s + 0.5) if kind != "cone" else s for q in (a, b)]
        top = [w.at(t[1], z1 + rise, 0), w.at(t[0], z1 + rise, 0)]
        w.m.poly([w.at(a, z1, oa), w.at(b, z1, ob), *(top if t[0] != t[1] else top[:1])],
                 w.mats["roof"])  # fmt: skip


def fence(house, spec, s):
    """A fence, a low wall or a hedge along a side of the house, `out` metres before its wall."""
    (lo, hi), away, sign = house.extent[s], OUT[s], house.sign(s)
    p = house.owner(s, (lo + hi) / 2, 1)
    d = house.wall_line(p, s) + (away[0] + away[1]) * spec.get("out", 4.0)
    spot = lambda t: house.xy(*((sign * t, d) if s in "sn" else (d, sign * t)))  # noqa: E731
    fenced(house, spec, (lo, hi), spot, house.u if s in "sn" else house.v)


def fence_of_flat(block, spec, ground, detail):
    """The same before a side of a building with a flat roof (fronts.Block)."""
    name = spec.get("side", "front")
    if name not in block.extent:
        return
    u = block.along(name)
    d = max(w[5] for w in block.walls if w[2] == name) + spec.get("out", 4.0)
    here = SimpleNamespace(m=block.m, mats=block.mats, ground=ground, fine=detail)
    fenced(here, spec, block.extent[name],
           lambda t: (u[0] * t + u[1] * d, u[1] * t - u[0] * d), u)  # fmt: skip


def hedge(house, a, b, spot, along, high):
    """A clipped hedge of the street kit from `a` to `b`, the same as those that the rule of
    props.yard plants."""
    size = high / 1.08  # the piece is 2 metres long and 1.08 high
    n = max(1, math.ceil((b - a) / (2 * size) - 0.1))
    step, turn = (b - a) / n, math.atan2(-along[0], along[1])
    for k in range(n):  # the first and the last end where the hedge ends, so that a gate stays open
        at = a + size + (b - a - 2 * size) * k / (n - 1) if n > 1 else (a + b) / 2
        house.m.props.put("hedge", *spot(at), turn, step / 2 - 0.15, size, lie=step, always=True)


def fence_paint(colour, kind):
    if kind == "hedge":  # the viewer draws clipped leaves on this name (viewer/cat.js), not lawn
        return ("grass", f"SW_foliage_hedge_{colour[1:]}", colour)
    cat = {"wall": "stone", "picket": "wood", "board": "wood"}
    return (cat.get(kind, "metal"), f"fence_{kind}_{colour[1:]}", colour)


def fenced(house, spec, extent, spot, along):
    """What `spec` says, along the line `spot` of a side from `over` metres beyond one end of its
    `extent` to as much beyond the other, or `from` ... `to` (shares, also under 0 and over 1),
    with a gap `gate` (a share) and `gaps` [[at, metres], ...] for drives."""
    (lo, hi), over = extent, spec.get("over", 1.5)
    kind, high, share = spec["kind"], spec.get("high", 1.0), lambda at: lo + (hi - lo) * at
    a = share(spec["from"]) if "from" in spec else lo - over
    b = share(spec["to"]) if "to" in spec else hi + over
    usual = {"hedge": "#3f5230", "iron": "#26282a", "chain": "#8f9496", "wall": "#8d8578"}
    mat = fence_paint(spec.get("color", usual.get(kind, "#e8e6df")), kind)
    if kind == "wall" and "material" in spec:  # of brick or stone, as a house wall is
        mat = material(spec["material"], spec.get("color", "#8a4a3c"))
    cap = paint(spec["cap"]) if kind == "wall" and spec.get("cap") else None
    gaps = [*spec.get("gaps", []), *([[spec["gate"], 1.4]] if spec.get("gate") is not None else [])]
    runs, c = [], a
    for at, wide in sorted(gaps):
        runs.append((c, min(b, share(at) - wide / 2)))
        c = max(c, share(at) + wide / 2)
    runs.append((c, b))
    for c, e in runs:
        if kind == "hedge" and "color" not in spec and getattr(house.m, "props", None):
            if e - c <= 0.6:
                continue
            if e - c >= 2 * high / 1.08 - 0.02:  # a piece would close the gate
                hedge(house, c, e, spot, along, high)
                continue
        n = max(1, round((e - c) / 2.4))
        if kind not in ("hedge", "wall") and e - c > 0.4:  # the last post of the run
            z = house.ground(*spot(e))
            house.m.box(spot(e), along, (0.04, 0.04), z - 0.2, z + high, mat)
        for k in range(n if e - c > 0.4 else 0):
            q0, q1 = c + (e - c) * k / n, c + (e - c) * (k + 1) / n
            mid = spot((q0 + q1) / 2)
            z = house.ground(*mid)
            half = (q1 - q0) / 2
            if kind in ("hedge", "wall"):
                house.m.box(
                    mid, along, (half, 0.35 if kind == "hedge" else 0.15), z - 0.3, z + high, mat
                )
                if cap:
                    top = z + high
                    house.m.box(mid, along, (half, 0.2), top, top + 0.07, cap, bottom=True)
                continue
            house.m.box(spot(q0), along, (0.04, 0.04), z - 0.2, z + high, mat)
            for h in (0.15, high - 0.12):
                house.m.box(mid, along, (half, 0.02), z + h, z + h + 0.06, mat, bottom=True)
            if kind == "board":
                house.m.box(mid, along, (half, 0.015), z, z + high, mat)
            if kind == "picket" and house.fine < 2:  # broad boards, flat, seen from both sides
                w, n_ = Wall(house.m, spot(q0), spot(q1), house.mats), round(2 * half / 0.3)
                for j in range(n_):
                    t = 2 * half * (j + 0.5) / n_
                    ring = [w.at(t + i, z + h, 0) for i, h in ((-0.07, 0.05), (0.07, 0.05),
                            (0.07, high + 0.04), (-0.07, high + 0.04))]  # fmt: skip
                    house.m.poly(ring, mat)
                    house.m.poly(ring[::-1], mat)
                continue
            step = {"picket": 0.16, "iron": 0.14, "chain": 0.6}.get(kind)
            wide = 0.04 if kind == "picket" else 0.009
            for j in range(1, int(2 * half / step) if step and house.fine > 1 else 0):
                house.m.box(
                    spot(q0 + j * step), along, (wide, 0.008), z + 0.05, z + high + 0.04, mat
                )
