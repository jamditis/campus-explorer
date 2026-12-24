"""The tiled roofs of Schmitt Hall: four slopes round a sunk well, the two small hipped roofs over
the entrance and the south end, with their soffits, fascias, gutters, tile ends, hip caps and snow
guards. Pure: a part is (label, [(material key, faces), ...], rods); a face is a ring of (s, u, z)
that looks out."""

import math

from facade import blocks, lowroof
from facade.lines import Line, steps

OVER = 0.02  # m: how far the lowest tiles reach over the edge they lie on


def profiles(b):
    """Soffit, fascia and gutter as anticlockwise rings of (out, z) from the gutter's front."""
    a0, a1, z0, z1 = b["soffit"]
    f0, f1, y0, y1 = b["fascia"]
    g, h0, h1 = b["gutter"]
    t = h1 - h0
    outer = [(g, h1), (g, h0), (0.52 * g, h0), (0.38 * g, h0 + 0.25 * t), (0.1 * g, h0 + 0.4 * t),
             (0.0, h0 + 0.62 * t), (0.0, h1)]  # fmt: skip
    inner = [(-0.014, h1), (-0.014, h0 + 0.66 * t), (0.16 * g, h0 + 0.46 * t),
             (0.44 * g, h0 + 0.31 * t), (0.56 * g, h0 + 0.02), (g + 0.014, h0 + 0.02),
             (g + 0.014, h1)]  # fmt: skip
    return (
        [*grooved((a0, z0), a1, b["groove"]), (a1, z1), (a0, z1)],
        [(f0, y0), (f1, y0), (f1, y1), (f0, y1)],
        [*outer, *inner],
    )


def grooved(start, end, g):
    """The underside of a boarded soffit from `start` out to `end`: a V between the boards."""
    (a, z), (wide, half, deep) = start, g
    out = [start]
    for at in steps(a, end, wide)[1:-1]:
        out += [(at - half, z), (at, z + deep), (at + half, z)]
    return [*out, (end, z)]


def slope(plan, at):
    """The height of the big roof's tiles `at` metres inside the gutter's front."""
    inset, z = plan["main"]["eave"]
    return z + plan["main"]["fall"] * (at - inset)


def main(plan):
    """The big roof as a closed ring round the well: (its slopes and the ridge that falls back to
    the well, the edge under them, the well's walls, the well's floor)."""
    m = plan["main"]
    gutter = [tuple(p) for p in m["gutter"]]
    n, inset = len(gutter), m["eave"][0]

    def ring(e, z):
        return [(*p, z) for p in blocks.drawn_in(gutter, [e] * n)]

    crest = slope(plan, m["crest"])
    rows = [ring(inset, slope(plan, inset)), ring(m["crest"], crest)]
    rows += [ring(m["crest"] + e, crest + z) for e, z in m["ridge"]]
    rows += [ring(m["crest"] + m["ridge"][-1][0], m["well"])]
    around = [
        [[low[k], low[(k + 1) % n], high[(k + 1) % n], high[k]] for k in range(n)]
        for low, high in zip(rows, rows[1:], strict=False)
    ]
    foot = ring(inset, m["under"])
    side = [[foot[k], foot[(k + 1) % n], rows[0][(k + 1) % n], rows[0][k]] for k in range(n)]
    tiles = [f for row in around[:-1] for f in row]
    return tiles, [*side, foot[::-1]], around[-1], rows[-1]


def seams(plan):
    """The upright seams of the sheets inside the well."""
    m, out = plan["main"], []
    (e, z), gutter = m["ridge"][-1], [tuple(p) for p in m["gutter"]]
    ring = blocks.drawn_in(gutter, [m["crest"] + e] * len(gutter))
    top = slope(plan, m["crest"]) + z
    for k in range(len(ring)):
        line, long = blocks.side(ring, k)
        for a in steps(0, long, m["seam"])[1:-1]:
            row = [line.at(a - 0.012, -0.01), line.at(a + 0.012, -0.01), line.at(a, 0.018)]
            foot, head = ([(*p, z) for p in row] for z in (m["well"] - 0.02, top - 0.03))
            out += [[foot[i - 1], foot[i], head[i], head[i - 1]] for i in range(3)]
            out += [foot[::-1], head]
    return out


def capped(plan):
    """Cap tiles on the hips of the big roof: at the corners that stand out."""
    m, c, out = plan["main"], plan["hips"], []
    gutter = [tuple(p) for p in m["gutter"]]
    low = blocks.drawn_in(gutter, [m["eave"][0] + 0.12] * 10)
    high = blocks.drawn_in(gutter, [m["crest"] - 0.1] * 10)
    for k, (p, q) in enumerate(zip(low, high, strict=True)):
        a, b = gutter[k - 1], gutter[(k + 1) % len(gutter)]
        here = gutter[k]
        turn = (here[0] - a[0]) * (b[1] - here[1]) - (here[1] - a[1]) * (b[0] - here[0])
        if turn > 0:
            z = slope(plan, m["eave"][0] + 0.12), slope(plan, m["crest"] - 0.1)
            out.append(([(*p, z[0]), (*q, z[1])], c))
    return out


def hipped(r):
    """A small roof with its front at the wall line `front`: `t` runs along it and `v` in from it.
    (the tiles' faces, their heights, its hips and ridge)."""
    line, wide = Line(*[tuple(r["front"][0]), r["front"][1]]), r["wide"]
    e, z0 = r["eave"]
    mid, (b0, b1) = wide / 2, r["back"]

    def p(t, v):
        return (*line.at(t, v), z0 + r["fall"] * (min(t, wide - t, v) - e))

    front = [p(e, e), p(wide - e, e), p(mid, mid)]
    right = [p(wide - e, e), p(wide - e, b0), p(mid, b1), p(mid, mid)]
    left = [p(mid, b1), p(e, b0), p(e, e), p(mid, mid)]
    hips = [[p(e + 0.1, e + 0.1), p(mid, mid)], [p(wide - e - 0.1, e + 0.1), p(mid, mid)]]
    return line, [front, right, left], [*hips, [p(mid, b1), p(mid, mid - 0.2)]]


def flanks(r, back=0.0):
    """The path of a small roof's gutter: up one side, along the front and back down the other."""
    line, wide, deep = Line(tuple(r["front"][0]), r["front"][1]), r["wide"], r["back"][0] + back
    return [line.at(0, deep), line.at(0), line.at(wide), line.at(wide, deep)]


def tile_rows(plan):
    """The tile ends of every eave: [(line, from, to, whether a hip stands at each end, z, fall,
    how far they stand in from the gutter)]."""
    m, out = plan["main"], []
    ring, inset = [tuple(p) for p in m["gutter"]], m["eave"][0]
    hidden = [(r["front"], r["wide"]) for r in plan["small"]]
    for k in range(len(ring)):
        line, long = blocks.side(ring, k)
        turns = [_convex(ring, k), _convex(ring, (k + 1) % len(ring))]
        a, b = (inset if t else -inset for t in turns)
        gap = _gap(line, long, hidden)
        runs = [(a, long - b, turns)]
        if gap:
            runs = [(a, gap[0], [turns[0], False]), (gap[1], long - b, [False, turns[1]])]
        z = slope(plan, inset)
        out += [(line, *run, z, m["fall"], inset) for run in runs if run[1] - run[0] > 0.2]
    for r in plan["small"]:
        e, z = r["eave"]
        for i, (line, long) in enumerate(edges(r)):
            a, b = (e if i > 0 else 1.2), (long - e if i < 2 else long - 1.2)
            out.append((line, a, b, [i > 0, i < 2], z, r["fall"], e))
    return out


def short_of_hips(a, b, hips, t):
    """A row of tile ends as [(from, to, reach)]: the tiles beside a hip end where it crosses
    their way up the slope."""
    out, wide = [], (b - a) / round((b - a) / t["pitch"])
    for k in range(math.ceil(t["reach"] / wide)):
        reach = min(t["reach"], (k + 0.5) * wide + OVER)
        if hips[0]:
            out.append((a, a + wide, reach))
            a += wide
        if hips[1]:
            out.append((b - wide, b, reach))
            b -= wide
    return [*out, (a, b, t["reach"])]


def edges(r):
    """A small roof's three eaves as (line, length): from the back to the front, along the front
    and to the back again."""
    path = flanks(r)
    return [
        (Line(p, math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))), math.dist(p, q))
        for p, q in zip(path, path[1:], strict=False)
    ]


def _convex(ring, k):
    p, q, r = ring[k - 1], ring[k], ring[(k + 1) % len(ring)]
    return (q[0] - p[0]) * (r[1] - q[1]) - (q[1] - p[1]) * (r[0] - q[0]) > 0


def _gap(line, long, hidden):
    """Where a small roof stands before an eave: the two values of `a`, and which roof it is."""
    for i, ((at, way), wide) in enumerate(hidden):
        front = Line(tuple(at), way)
        ends = [line.reach(front.at(t)) for t in (0.0, wide)]
        if ends[0][1] < 0 and abs(ends[0][1] - ends[1][1]) < 1e-6 and 0 < ends[1][0]:
            a = sorted(e[0] for e in ends)
            if a[1] - a[0] > 1 and a[0] < long:
                return a[0] + 0.15, a[1] - 0.15, i
    return None


def guards(plan):
    """Three rows of snow guards on the long slopes: wedge plates that hold two level rails."""
    g, m, plates, rods = plan["guards"], plan["main"], [], []
    ring = [tuple(p) for p in m["gutter"]]
    hidden = [(r["front"], r["wide"]) for r in plan["small"]]

    def add(*row):
        for made, more in zip((plates, rods), rail(g, *row), strict=True):
            made += more

    for k in range(len(ring)):
        line, long = blocks.side(ring, k)
        if long < 5:
            continue
        gap = _gap(line, long, hidden)
        for n, e in enumerate(g["insets"]):
            z = slope(plan, e)
            a = 0.25 + (e if _convex(ring, k) else 0.0)
            b = long - 0.25 - (e if _convex(ring, (k + 1) % len(ring)) else 0.0)
            runs = [(a, b)]
            if gap:  # up to where the small roof, which narrows upward, meets this height
                r = plan["small"][gap[2]]
                q = max(0.0, (z - r["eave"][1]) / r["fall"] + r["eave"][0]) - 0.1
                runs = [(a, gap[0] + q), (gap[1] - q, b)]
            for run in (r for r in runs if r[1] - r[0] > 1.0):
                add(line, run, e, z, m["fall"], g["phase"] + n % 2 * g["pitch"] / 2)
    for r in plan["small"]:
        for i, (line, long) in enumerate(edges(r)):
            for e in r["guards"]:
                a = 0.4 if i == 0 else e + 0.3  # at the back the big roof begins
                b = long - (0.4 if i == 2 else e + 0.3)
                z = r["eave"][1] + r["fall"] * (e - r["eave"][0])
                add(line, (a, b), e, z, r["fall"], g["phase"])
    return plates, rods


def rail(g, line, a, e, z, fall, phase):
    """One row between `a[0]` and `a[1]`: (the plates' faces, the rails as rods)."""
    (deep, high), h, pitch = g["plate"], g["thick"] / 2, g["pitch"]
    first, plates = math.ceil((a[0] - phase) / pitch), []
    side = [(e - 0.03, z - 0.05 - 0.03 * fall), (e + deep, z - 0.05 + deep * fall),
            (e + 0.02, z + high), (e - 0.03, z + high)]  # fmt: skip
    for k in range(first, math.floor((a[1] - phase) / pitch) + 1):
        x = phase + k * pitch
        near, far = ([(*line.at(x + s, d), y) for d, y in side] for s in (-h, h))
        plates += [near[::-1], far]
        plates += [[near[i - 1], near[i], far[i], far[i - 1]] for i in range(len(side))]
    rods = [("red", g["radius"], (*line.at(a[0], e), z + y), (*line.at(a[1], e), z + y))
            for y in g["rails"]]  # fmt: skip
    return plates, rods


def points(plan):
    """Lightning rods along the crest, and one on the peak of each small roof."""
    m, r, feet = plan["main"], plan["rods"], []
    gutter = [tuple(p) for p in m["gutter"]]
    ring = blocks.drawn_in(gutter, [m["crest"] + 0.1] * len(gutter))
    z = slope(plan, m["crest"]) - 0.03
    for k in range(len(ring)):
        line, long = blocks.side(ring, k)
        if long > 5:
            feet += [(*line.at(a), z) for a in steps(0, long, r["pitch"])[:-1]]
    feet += [hipped(s)[2][0][1] for s in plan["small"]]
    return [("galvanised", r["radius"], p, (*p[:2], p[2] + r["high"])) for p in feet]


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...]"""
    m = plan["main"]
    tiles, edge, well, floor = main(plan)
    out = [("", [("tile", tiles), ("red", edge), ("well", well), ("roof", [floor])], [])]
    gutter = [tuple(p) for p in m["gutter"]]
    keys = ("soffit", "red", "red")
    boards = {"soffit": [], "red": []}
    for key, profile in zip(keys, profiles(plan["boards"]), strict=True):
        boards[key] += blocks.loop(gutter, profile)
    small = {"tile": [], "red": []}
    ends = {"round tile": [], "tile": []}
    caps = capped(plan)
    for r in plan["small"]:
        _, tops, hips = hipped(r)
        sides, under = lowroof.body(tops, r["under"])
        small["tile"] += tops
        small["red"] += [*sides, *under]
        caps += [(h, plan["hips"]) for h in hips]
        for key, profile in zip(keys, profiles(r["boards"]), strict=True):
            boards[key] += blocks.strip(flanks(r), profile)
    t = plan["tiles"]
    for line, *run, z, fall, e in tile_rows(plan):
        for a, b, reach in short_of_hips(*run, t):
            row = lowroof.ends(line, a, b, OVER - e, z - OVER * fall, fall, t, reach, tongues=True)
            for skin, more, low in row:
                ends["round tile"] += skin
                ends["tile"] += [*more, low]
    for path, c in caps:
        for skin, more, low in lowroof.ridge(path, c["length"], c["radius"], c["high"], rise=0.0):
            ends["round tile"] += skin
            ends["tile"] += [*more, low]
    out.append(("_small_roofs", list(small.items()), []))
    out.append(("_eaves", list(boards.items()), []))
    out.append(("_tile_ends", list(ends.items()), []))
    plates, rails = guards(plan)
    out.append(("_snow_guards_and_rods", [("red", plates)], [*rails, *points(plan)]))
    out.append(("_well_seams", [("well", seams(plan))], []))
    return out
