"""What stands before the walls of a house: porches, stoops, bay windows, fences and hedges. Works
in the frame of a houses.House. Pure (tests/py/test_town_sides.py)."""

import math

import sides
from facade import Wall

OUT = {"s": (0, -1), "n": (0, 1), "e": (1, 0), "w": (-1, 0)}
LEAN = {"s": "shed_n", "n": "shed_s", "e": "shed_w", "w": "shed_e"}  # a roof that rises to the wall
FREE = 0.85  # from the middle of a door to the posts beside it
ROOFS = {"shed": 0.25, "gable": 0.55, "flat": 0.0, "hip": 0.4}


def rect(house, spec, s):
    """The roof of a porch that a look describes, as a part's row: on the side `s`, `at` (a share of
    the side) its middle, `wide` (metres; without it the whole side) and `deep`."""
    lo, hi = house.extent[s]
    wide = min(max(spec.get("wide", hi - lo), 2.4), hi - lo)
    mid = min(max(lo + (hi - lo) * spec.get("at", 0.5), lo + wide / 2), hi - wide / 2)
    p = house.owner(s, mid, 1)
    face, deep = house.face_of(p, s), spec.get("deep", 2.1)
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


def porch(house, p, spec, shut):
    """The porch under the roof `p`: open, enclosed or of two storeys. `shut`: the side of it that
    is the house's wall."""
    m, mats, low = house.m, house.mats, house.low
    out = {"s": "n", "n": "s", "e": "w", "w": "e"}[shut]
    i = {s: 0.25 for s in "senw"} | {shut: 0.0}
    x0, x1, y0, y1 = p.x0 + i["w"], p.x1 - i["e"], p.y0 + i["s"], p.y1 - i["n"]
    line = {"s": ((x0, y0), (x1, y0)), "e": ((x1, y0), (x1, y1)), "n": ((x1, y1), (x0, y1)),
            "w": ((x0, y1), (x0, y0))}  # fmt: skip
    ring_ = [house.xy(*q) for q in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    house.fronts.append(ring_)
    foot = min(house.ground(*q) for q in ring_) - 0.3
    under = mats["base"] if spec.get("solid", True) else mats["trim"]
    m.prism(ring_, foot, low + house.base - 0.12, under, top=False)
    m.prism(ring_, low + house.base - 0.12, low + house.base, mats["floor"], bottom=True)
    level = p.kind == "flat" or p.kind.startswith("ridge")
    top = lambda x, y: p.low - 0.1 if level else p.z(x, y) - 0.1  # noqa: E731
    open_ = [s for s in "senw" if s != shut]
    (ax, ay), (bx, by) = line[out]
    length = math.dist((ax, ay), (bx, by))
    begin = house.sign(out) * (ax if out in "sn" else ay)
    doors = [(t - begin, half) for t, half in house.groups] if out == house.head else []
    doors = [(t, half) for t, half in doors if -0.3 < t < length + 0.3]
    if "steps" in spec and not (doors and "porches" in house.usual):
        ways = [(length * spec["steps"], FREE)]
    else:
        ways = doors or [(length / 2, FREE)]
    cuts, gates = spaced(
        length, doors + ways, ways, length / spec["bays"] if spec.get("bays") else 2.5
    )
    if p.kind.startswith("ridge"):  # the gable over the beam
        ends = line[out]
        mid = p.ridge(*ends)
        if mid:
            house.face([(*ends[0], p.low - 0.1), (*ends[1], p.low - 0.1), (*ends[1], p.z(*ends[1])),
                        (*mid, p.z(*mid)), (*ends[0], p.z(*ends[0]))], "trim")  # fmt: skip
    if spec["kind"] == "enclosed":
        walls(house, p, spec, line, open_, out, ways, cuts)
    else:
        floors = [(house.base, None)]
        if spec["kind"] == "two":
            deck = house.base + house.storey(None)
            m.prism(ring_, low + deck - 0.25, low + deck, mats["trim"], bottom=True)
            floors = [(house.base, deck - 0.25), (deck, None)]
        for z, head in floors:
            for s in open_:
                side = math.dist(*line[s])
                k = max(1, round(side / 2.6))
                where = cuts if s == out else [side * j / k for j in range(k + 1)]
                bay(house, line[s], s, where, gates if s == out and z == house.base else (), z,
                    (lambda *q, h=head: h) if head else top, spec)  # fmt: skip
    u = ((bx - ax) / length, (by - ay) / length)
    for t, half in ways:
        steps(house, (ax + u[0] * t, ay + u[1] * t), out, half - 0.1)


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
    house's."""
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
        row = [(t, "door", {"light": 0.6}) for t, _ in ways] if s == out else []
        for c, d in zip(where, where[1:], strict=False):
            if d - c > 0.9 and not (s == out and any(c <= t <= d for t, _ in ways)):
                more = {"w": d - c - 0.45, "h": 1.45, "sill": 0.75, "leaves": leaves}
                row.append(((c + d) / 2, "pair", more))
        sides.strip(w, house.low + house.base, house.low + head, row, house.look, 1)
        za, zb = p.z(*a), p.z(*b)
        if max(za, zb) > head + 0.05:  # up to a roof that leans on the house
            house.face([(*a, head), (*b, head), (*b, zb), (*a, za)], "wall")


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
    for t in cuts:
        q = at(min(max(t, 0.12), length - 0.12))
        if house.before_a_door(q):  # a porch too narrow for its door
            continue
        post(house, q, kind, z, head(*q))
    e = [head(*at(t)) for t in (0.0, length)]
    if abs(e[0] - e[1]) < 0.05:  # the beam, where the roof's edge is level
        c = at(length / 2)
        m.box(house.xy(*c), along, (length / 2, 0.07), low + e[0] - 0.22, low + e[0], mats["trim"],
              bottom=True)  # fmt: skip
    if spec.get("rail", True) is False:
        return
    rail = mats["rail"] if "rail" in mats else mats["trim"]
    for k, (a, b) in enumerate(zip(cuts, cuts[1:], strict=False)):
        a, b = a + 0.1, b - 0.1
        if k in gates or b - a < 0.1:
            continue
        c = at((a + b) / 2)
        if kind == "pier" and spec.get("rail") == "wall":
            m.box(house.xy(*c), along, ((b - a) / 2, 0.1), low + z, low + z + 0.75, mats["pier"])
            continue
        for z0, z1 in ((0.82, 0.9), (0.1, 0.16)):
            m.box(house.xy(*c), along, ((b - a) / 2, 0.03), low + z + z0, low + z + z1, rail,
                  bottom=True)  # fmt: skip
        if house.fine > 1:
            w = Wall(m, house.xy(*at(a)), house.xy(*at(b)), mats | {"rail": rail})
            for j in range(1, max(2, round((b - a) / 0.17))):
                t = (b - a) * j / max(2, round((b - a) / 0.17))
                for out in (0.015, -0.015):  # a flat bar seen from both sides
                    r = [
                        w.at(t - 0.02, low + z + 0.16, out),
                        w.at(t + 0.02, low + z + 0.16, out),
                        w.at(t + 0.02, low + z + 0.82, out),
                        w.at(t - 0.02, low + z + 0.82, out),
                    ]
                    m.poly(r if out > 0 else r[::-1], rail)


def post(house, q, kind, z, top):
    m, mats, low = house.m, house.mats, house.low
    c = house.xy(*q)
    if kind == "pier":  # a pillar of masonry and a stout post on it
        m.box(c, house.u, (0.26, 0.26), low + z, low + z + 1.05, mats["pier"])
        m.box(c, house.u, (0.15, 0.15), low + z + 1.05, low + top, mats["trim"])
    elif kind in ("round", "turned"):
        r, n = (0.14, 10) if kind == "round" else (0.06, 6)
        for r1, z0, z1 in ((r, z, top), (r * 1.4, z, z + 0.12), (r * 1.4, top - 0.12, top)):
            pts = [(c[0] + r1 * math.cos(math.tau * k / n), c[1] + r1 * math.sin(math.tau * k / n))
                   for k in range(n)]  # fmt: skip
            m.prism(pts, low + z0, low + z1, mats["trim"])
    elif kind == "iron":
        m.box(c, house.u, (0.03, 0.03), low + z, low + top, mats["iron"])
    elif kind != "none":
        half = 0.13 if kind == "box" else 0.08
        m.box(c, house.u, (half, half), low + z, low + top, mats["trim"])


def steps(house, mid, out, wide=0.75, foot=0.0):
    """Steps from the floor of a porch, a stoop or a door to the ground."""
    away, along = OUT[out], house.u if out in "sn" else house.v
    spot = house.xy(mid[0] + away[0] * 0.9, mid[1] + away[1] * 0.9)
    drop = house.low + house.base - house.ground(*spot)
    n = max(0, min(9, math.ceil(drop / 0.19) - 1))
    for k in range(n):
        d = foot + 0.14 + 0.28 * k
        c = house.xy(mid[0] + away[0] * d, mid[1] + away[1] * d)
        top = house.low + house.base - (k + 1) * drop / (n + 1)
        house.m.box(c, along, (wide, 0.14), house.ground(*c) - 0.2, top, house.mats["floor"])


def stoop(house, spec, s):
    """A landing before a door with steps; `hood`: a small roof over it on brackets."""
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
                house.mats["floor"])  # fmt: skip
    steps(house, spot(t, deep), s, min(half, 0.75))
    if spec.get("hood"):
        z = house.base + 2.45
        w = Wall(house.m, house.xy(*spot(lo, 0)), house.xy(*spot(hi, 0)), house.mats)
        a, b, d = t - lo - half, t - lo + half, min(deep, 1.0)
        house_roof(w, a, b, d, house.low + z, spec.get("roof", "shed"), 0.45)


def house_roof(w, a, b, deep, z, kind, rise):
    """A small roof on the wall from a to b: 'shed', 'gable', 'flat'."""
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
                      w.at(a, z0, oa)], mats["trim"])  # fmt: skip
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
    """A fence, a low wall or a hedge along a side of the house, `out` metres before its wall, from
    `over` metres beyond one end to as much beyond the other, with a gap `gate` (a share)."""
    lo, hi = house.extent[s]
    over, away, sign = spec.get("over", 1.5), OUT[s], house.sign(s)
    p = house.owner(s, (lo + hi) / 2, 1)
    d = house.wall_line(p, s) + (away[0] + away[1]) * spec.get("out", 4.0)
    a, b, kind, high = lo - over, hi + over, spec["kind"], spec.get("high", 1.0)
    usual = {"hedge": "#3f5230", "iron": "#26282a", "chain": "#8f9496", "wall": "#8d8578"}
    mat = house.solid(spec.get("color", usual.get(kind, "#e8e6df")), kind)
    runs = [(a, b)]
    if spec.get("gate") is not None:
        g = lo + (hi - lo) * spec["gate"]
        runs = [(a, g - 0.7), (g + 0.7, b)]
    spot = lambda t: house.xy(*((sign * t, d) if s in "sn" else (d, sign * t)))  # noqa: E731
    along = house.u if s in "sn" else house.v
    for c, e in runs:
        n = max(1, round((e - c) / 2.4))
        for k in range(n if e - c > 0.4 else 0):
            q0, q1 = c + (e - c) * k / n, c + (e - c) * (k + 1) / n
            mid = spot((q0 + q1) / 2)
            z = house.ground(*mid)
            half = (q1 - q0) / 2
            if kind in ("hedge", "wall"):
                house.m.box(
                    mid, along, (half, 0.35 if kind == "hedge" else 0.15), z - 0.3, z + high, mat
                )
                continue
            house.m.box(spot(q0), along, (0.04, 0.04), z - 0.2, z + high, mat)
            for h in (0.15, high - 0.12):
                house.m.box(mid, along, (half, 0.02), z + h, z + h + 0.06, mat, bottom=True)
            if kind == "board":
                house.m.box(mid, along, (half, 0.015), z, z + high, mat)
            step = {"picket": 0.16, "iron": 0.14, "chain": 0.6}.get(kind)
            wide = 0.04 if kind == "picket" else 0.009
            for j in range(1, int(2 * half / step) if step and house.fine > 1 else 0):
                house.m.box(
                    spot(q0 + j * step), along, (wide, 0.008), z + 0.05, z + high + 0.04, mat
                )
