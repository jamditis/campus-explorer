"""The tiled roofs of the Center for Computing and Information Science: four slopes round a sunk
well with a notch at two corners, and a raised roof over each glazed bay, with their soffit panels,
fascias, gutters, tile ends, hip caps, verges and snow guards. Pure: a part is (label, [(material
key, faces), ...], rods); a face is a ring of (s, u, z) that looks out."""

import math

from facade import blocks, lowroof, masonry
from facade.lines import Line, steps
from facade.patchwork import area
from schmitthall.roof import OVER, capped, profiles, rail, seams, short_of_hips, slope

NO_BOARDS = [9, 0.0, 0.0]  # a soffit without grooves


def ring(plan):
    return [tuple(p) for p in plan["main"]["gutter"]]


def turns_out(points, k):
    """Whether the outline turns to the left at a corner, as at the end of a hip."""
    p, q, r = points[k - 1], points[k], points[(k + 1) % len(points)]
    return (q[0] - p[0]) * (r[1] - q[1]) - (q[1] - p[1]) * (r[0] - q[0]) > 0


def raised(plan):
    """[(the line of the raised gutter's front with a = 0 in the bay's middle, its numbers)]"""
    r = plan["raised"]
    out = []
    for b in r["bays"]:
        n = r[b["kind"]]
        out.append((Line(Line(tuple(b["at"]), b["way"]).at(0, -n["out"]), b["way"]), n))
    return out


def gaps(plan, k):
    """Where the bays interrupt a side's eave: [(from, to, how deep it stands open)]."""
    line, long = blocks.side(ring(plan), k)
    out = []
    for front, n in raised(plan):
        (a, _), way = (
            line.reach(front.at(0)),
            sum(p * q for p, q in zip(line.w, front.w, strict=True)),
        )
        if way > 0.99 and 0 < a < long:
            out.append((a - n["gap"], a + n["gap"], plan["raised"]["meet"][0]))
    return sorted(out)


def runs(plan, k):
    """The pieces of a side's eave: [(from, to, (what stands at each end: 1 a hip, -1 a valley, 0
    the end at a bay))]."""
    points = ring(plan)
    _, long = blocks.side(points, k)
    ends = [1 if turns_out(points, j % len(points)) else -1 for j in (k, k + 1)]
    edges = [(0.0, ends[0])]
    for a, b, _ in gaps(plan, k):
        edges += [(a, 0), (b, 0)]
    edges.append((long, ends[1]))
    return [(p, q, (m, n)) for (p, m), (q, n) in zip(edges[::2], edges[1::2], strict=True)]


def paths(plan):
    """The paths of the gutter from bay to bay round the building."""
    points, out, start = ring(plan), [], []
    for k in range(len(points)):
        line, _ = blocks.side(points, k)
        (*_, first), *more = found = runs(plan, k)
        out = out or [[]]
        out[-1].append(line.at(found[0][0]))
        for (_, b, _), (a, _, _) in zip(found, more, strict=False):
            out[-1].append(line.at(b))
            out.append([line.at(a)])
    start = out.pop(0)
    out[-1] += start
    return out


def edge(plan, inset):
    """The outline of the big roof's foot, `inset` inside the gutter's front, with the openings for
    the bays: for each side its points as (a, d) from the first corner to the one after it."""
    points, out = ring(plan), []
    for k in range(len(points)):
        _, long = blocks.side(points, k)
        ends = [inset if turns_out(points, j % len(points)) else -inset for j in (k, k + 1)]
        row = [(ends[0], inset)]
        for a, b, d in gaps(plan, k):
            row += [(a, inset), (a, d + 0.06), (b, d + 0.06), (b, inset)]
        out.append([*row, (long - ends[1], inset)])
    return out


def main(plan):
    """The big roof as one closed body: {what: faces}."""
    m, points = plan["main"], ring(plan)
    n, inset = len(points), m["eave"][0]

    def level(e, z):
        return [(*p, z) for p in blocks.drawn_in(points, [e] * n)]

    crest = slope(plan, m["crest"])
    rows = [level(m["crest"], crest)]
    rows += [level(m["crest"] + e, crest + z) for e, z in m["ridge"]]
    rows.append(level(m["crest"] + m["ridge"][-1][0], m["well"]))
    tiles, sides, foot = [], [], []
    for k, low in enumerate(edge(plan, inset)):
        line, j = blocks.side(points, k)[0], (k + 1) % n
        top = [(*line.at(a, d), slope(plan, d)) for a, d in low]
        tiles.append([*top, rows[0][j], rows[0][k]])
        under = [(*p[:2], m["under"]) for p in top]
        sides += [[p, q, t, s] for p, q, s, t in zip(under, under[1:], top, top[1:], strict=False)]
        foot += under[:-1]
    around = [
        [[low[k], low[(k + 1) % n], high[(k + 1) % n], high[k]] for k in range(n)]
        for low, high in zip(rows, rows[1:], strict=False)
    ]
    tiles += [f for row in around[:-1] for f in row]
    return {"tile": tiles, "red": [*sides, foot[::-1]], "well": around[-1], "roof": [rows[-1]]}


def upright(line, a, profile):
    """A closed plate between two places `a` along a line; `profile` is a ring of (v, z), `v` in
    from the line."""
    out = [(-v, z) for v, z in profile]
    out = out if area(out) > 0 else out[::-1]
    return lowroof.bracket(line, sum(a) / 2, a[1] - a[0], out)


def bay_roof(plan, line, n):
    """A raised roof: (its body {what: faces}, its boards, the red cheeks between its foot and the
    big roof)."""
    r, m, h = plan["raised"], plan["main"], n["half"]
    e, z0 = r["eave"]
    (v1, z1), b = r["box"], r["boards"]
    back = 5.4  # where all of it has gone into the big roof

    def top(v, over=0.0):
        return z0 + r["fall"] * (v - e) + over

    under = b["soffit"][3] - 0.02
    ring = [
        (e, b["gutter"][1] + 0.02),
        (0.21, b["gutter"][1] + 0.02),
        (0.21, under),
        (v1 - 0.016, under),
        (v1 - 0.016, top(v1, 0.02 - r["deep"])),
        (back, top(back, 0.02 - r["deep"])),
        (back, top(back)),
        (e, top(e)),
    ]
    faces = upright(line, (0.03 - h, h - 0.03), ring)
    high = [f for f in faces if len(f) == 4 and min(p[2] for p in f) >= top(e) - 1e-6]
    body = {"tile": high, "red": [f for f in faces if f not in high]}
    low = [
        (0.15, b["fascia"][2]),
        (v1, z1),
        (v1, top(v1, -r["deep"])),
        (back, top(back, -r["deep"])),
        (back, top(back, 0.02)),
        (0.08, top(0.08, 0.02)),
        (0.08, b["gutter"][2] + 0.012),
        (0.15, b["gutter"][2] + 0.012),
    ]
    tall, out = r["verge"]
    band = [
        (0.05, top(0.05, 0.035 - tall)),
        (back, top(back, 0.035 - tall)),
        (back, top(back, 0.035)),
        (0.05, top(0.05, 0.035)),
    ]
    boards = []
    for side in (-1, 1):
        for profile, (p, q) in ((low, (h - 0.04, h)), (band, (h - 0.015, h + out))):
            boards += upright(line, sorted((side * p, side * q)), profile)
    plate = [
        (-h + 0.03, 0.22),
        (h - 0.03, 0.22),
        (h - 0.03, v1 - 0.032),
        (n["wall"] - 0.05, v1 - 0.032),
        (n["wall"] - 0.05, n["out"] + 0.06),
        (0.05 - n["wall"], n["out"] + 0.06),
        (0.05 - n["wall"], v1 - 0.032),
        (0.03 - h, v1 - 0.032),
    ]
    soffit = prism(line, plate, b["soffit"][2:])
    for profile, x in zip(
        profiles({**b, "groove": NO_BOARDS})[1:], (h - 0.02, h + 0.014), strict=True
    ):
        boards += blocks.strip([line.at(-x), line.at(x)], profile)
    # over the big roof the bay's side walls are clad in red metal
    shift = n["out"] - r["meet"][0]
    p, w = n["out"] + 0.07, n["wall"] + 0.02

    def big(v):
        return slope(plan, v - shift) - 0.1

    lift = 0.05 - r["deep"]
    v = p + (top(p, lift) - big(p)) / (m["fall"] - r["fall"])
    cheeks = upright(line, (-w, w), [(p, big(p)), (v, big(v)), (p, top(p, lift))])
    return body, boards, soffit, cheeks


def prism(line, ring, z):
    """A closed plate with the outline `ring` of (a, d) along a line, between two heights."""
    return masonry.prism([line.at(a, d) for a, d in ring], *z)


def panels(plan):
    """The square panels under the big eave, hung below the roof's flat underside: a border along
    the fascia, the panels between it and the wall, parted on the hips' and valleys' lines."""
    p, points, out = plan["panels"], ring(plan), []
    v0, g = -plan["boards"]["fascia"][0], p["gap"] / 2
    v1, v2 = v0 + p["border"], p["wall"]
    for k in range(len(points)):
        line, _ = blocks.side(points, k)
        for a, b, (m, n) in runs(plan, k):
            q = (a + g + 0.001, b - g - 0.001)
            out += _cut(line, q, (v0 + 0.002, v1 - g), (m, n), p["z"], 99)
            out += _cut(line, q, (v1 + g, v2), (m, n), p["z"], p["long"], g)
    return out


def _cut(line, ends, v, slant, z, long, g=0.0):
    """Panels between two ends whose sides follow a hip (1), a valley (-1) or go straight in."""
    (a, b), (m, n), out = ends, slant, []

    def lo(d):
        return a + m * d

    def hi(d):
        return b - n * d

    first, last = min(map(lo, v)), max(map(hi, v))
    cuts = [
        first,
        *(long * i for i in range(-3, 40) if first + 0.25 < long * i < last - 0.25),
        last,
    ]
    for x, y in zip(cuts, cuts[1:], strict=False):
        x, y = x + g * (x != first), y - g * (y != last)
        cell = [(x, v[0]), (y, v[0]), (y, v[1]), (x, v[1])]
        cell = _clip(cell, lambda p: p[0] - lo(p[1]))
        cell = _clip(cell, lambda p: hi(p[1]) - p[0])
        if len(cell) > 2 and area(cell) > 0.004:
            out += prism(line, cell, z)
    return out


def _clip(cell, inside):
    """What of a convex cell lies where `inside` is not negative."""
    out = []
    for p, q in zip(cell, [*cell[1:], cell[0]], strict=False):
        d, e = inside(p), inside(q)
        if d >= -1e-9:
            out.append(p)
        if (d > 1e-9 and e < -1e-9) or (d < -1e-9 and e > 1e-9):
            t = d / (d - e)
            out.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
    return (
        [p for p, q in zip(out, [out[-1], *out[:-1]], strict=True) if math.dist(p, q) > 1e-6]
        if out
        else out
    )


def bay_panels(plan, line, n):
    """The panels under a raised eave."""
    p, r = plan["panels"], plan["raised"]
    g, z = p["gap"] / 2, r["soffit"]
    v0 = -r["boards"]["fascia"][0]
    v1, h, z = v0 + p["border"], n["wall"] - 0.02, (z, z + 0.025)
    out = _cut(line, (-h, h), (v0 + 0.002, v1 - g), (0, 0), z, 99)
    return out + _cut(line, (-h, h), (v1 + g, n["out"] + 0.03), (0, 0), z, p["long"], g)


def closers(plan):
    """The red plates that end the big eave on both sides of a bay."""
    b, out = plan["boards"], []
    deep, over = plan["raised"]["meet"][0] + 0.02, 0.02
    lip = b["gutter"][2] + 0.012
    plate = [
        (0.15, b["fascia"][2] - 0.016),
        (deep, b["fascia"][2] - 0.016),
        (deep, slope(plan, deep) + over),
        (0.08, slope(plan, 0.08) + over),
        (0.08, lip),
        (0.15, lip),
    ]
    points = ring(plan)
    for k in range(len(points)):
        line = blocks.side(points, k)[0]
        for a, c, _ in gaps(plan, k):
            out += upright(line, (a - 0.01, a + 0.02), plate) + upright(
                line, (c - 0.02, c + 0.01), plate
            )
    return out


def tile_ends(plan):
    """The ends of the lowest tiles on every eave: (the round faces, the others)."""
    m, r, t = plan["main"], plan["raised"], plan["tiles"]
    e, points, rows = m["eave"][0], ring(plan), []
    for k in range(len(points)):
        line = blocks.side(points, k)[0]
        for a, b, (p, q) in runs(plan, k):
            rows.append((line, a + p * e, b - q * e, [p > 0, q > 0], slope(plan, e), m["fall"], e))
    for line, n in raised(plan):
        rows.append((line, 0.04 - n["half"], n["half"] - 0.04, [0, 0], r["eave"][1], r["fall"], e))
    skins, rest = [], []
    for line, *run, z, fall, e in rows:
        for a, b, reach in short_of_hips(*run, t):
            for skin, more, low in lowroof.ends(
                line, a, b, OVER - e, z - OVER * fall, fall, t, reach, tongues=True
            ):
                skins += skin
                rest += [*more, low]
    return skins, rest


def guards(plan):
    """A row of snow guards along every eave: plates that hold two level rails."""
    g, m, r, plates, rods = plan["guards"], plan["main"], plan["raised"], [], []
    points, rows = ring(plan), []
    for e in g["insets"]:
        for k in range(len(points)):
            line = blocks.side(points, k)[0]
            for a, b, (p, q) in runs(plan, k):
                rows.append(
                    (
                        line,
                        (a + 0.15 + (p > 0) * e, b - 0.15 - (q > 0) * e),
                        e,
                        slope(plan, e),
                        m["fall"],
                    )
                )
        z = r["eave"][1] + r["fall"] * (e - r["eave"][0])
        rows += [
            (line, (0.12 - n["half"], n["half"] - 0.12), e, z, r["fall"])
            for line, n in raised(plan)
        ]
    for row in rows:
        for made, more in zip((plates, rods), rail(g, *row, g["phase"]), strict=True):
            made += more
    return plates, rods


def points(plan):
    """Lightning rods: along the crest, and at both ends of every raised eave."""
    m, r, v, feet = plan["main"], plan["rods"], plan["raised"], []
    crest = blocks.drawn_in(ring(plan), [m["crest"] + 0.1] * 8)
    z = slope(plan, m["crest"]) - 0.03
    for k in range(len(crest)):
        line, long = blocks.side(crest, k)
        feet += [(*line.at(a), z) for a in steps(0, long, r["pitch"])[:-1]]
    for line, n in raised(plan):
        feet += [(*line.at(e * (n["half"] - 0.55), 0.25), v["eave"][1] + 0.03) for e in (-1, 1)]
    return [("galvanised", r["radius"], p, (*p[:2], p[2] + r["high"])) for p in feet]


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...]"""
    boards = {"red": closers(plan), "soffit": panels(plan)}
    red = profiles({**plan["boards"], "groove": NO_BOARDS})[1:]
    for path in paths(plan):
        for profile in red:
            boards["red"] += blocks.strip(path, profile)
    small = {"tile": [], "red": []}
    for line, n in raised(plan):
        body, trim, plate, cheeks = bay_roof(plan, line, n)
        for key, faces in body.items():
            small[key] += faces
        small["red"] += [*trim, *cheeks]
        boards["soffit"] += [*plate, *bay_panels(plan, line, n)]
    skins, rest = tile_ends(plan)
    for path, c in capped(plan):
        for skin, more, low in lowroof.ridge(path, c["length"], c["radius"], c["high"], rise=0.0):
            skins += skin
            rest += [*more, low]
    plates, rails = guards(plan)
    return [
        ("", list(main(plan).items()), []),
        ("_raised_roofs", list(small.items()), []),
        ("_eaves", list(boards.items()), []),
        ("_tile_ends", [("round tile", skins), ("tile", rest)], []),
        ("_snow_guards_and_rods", [("red", plates)], [*rails, *points(plan)]),
        ("_well_seams_UNVERIFIED", [("well", seams(plan))], []),
    ]
