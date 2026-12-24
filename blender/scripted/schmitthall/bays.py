"""The bays of the hall's fronts as pieces of a patchwork: three small windows over a stone base, a
wide window under a flat arch and a ribbon of lights under the eave. Pure. In a bay `x` runs to the
right from its middle; a piece is a ring of (a, z) at its own depth in the wall."""

import math

from facade.patchwork import Piece, arc, around, box

PARTS = 18  # straight pieces of a flat arch
NEAR = 0.05  # m: a point of the arch this close to a bar's edge gives way to it


def flat_arch(half, rise):
    """(the height over the springing at a place, `inset` inside the arch; its radius)."""
    r = (half * half + rise * rise) / (2 * rise)
    return lambda x, inset=0.0: math.sqrt((r - inset) ** 2 - x * x) - r + rise


def spans(x, bar, posts):
    """What lies between the bars of a frame: `posts` are (middle, width)."""
    edges = [x[0] + bar, *(c for m, w in posts for c in (m - w / 2, m + w / 2)), x[1] - bar]
    return list(zip(edges[::2], edges[1::2], strict=True))


def places(half, edges):
    """Where an arch has its points: evenly apart, and at each of `edges`."""
    even = [half * (2 * i / PARTS - 1) for i in range(1, PARTS)]
    free = [x for x in even if all(abs(x - e) > NEAR for e in edges)]
    return sorted({-half, half, *edges, *free})


def band(xs, x, low, high):
    """The ring between two edges, each a height or a curve with its points at `xs`."""

    def edge(g):
        if not callable(g):
            return [(x[0], g), (x[1], g)]
        return [(v, g(v)) for v in xs if x[0] - 1e-9 <= v <= x[1] + 1e-9]

    return [*edge(low), *edge(high)[::-1]]


def window(x, z, posts, rails, g, xs=(), top=None):
    """A window: a frame at g["back"] with panes g["deep"] behind it. `rails` are (middle, width);
    `top` is the arch over it, a curve of (x, inset), else it ends at z[1]."""
    back, bar, out = g["back"], g["bar"], []
    cols, rows = spans(x, bar, posts), spans(z, bar, rails)
    outer = top or z[1]
    inner = (lambda v: top(v, bar)) if top else z[1] - bar
    rows[-1] = rows[-1][0], inner
    uprights = [x[0], *(v for c in cols for v in c), x[1]]
    for a in zip(uprights[::2], uprights[1::2], strict=True):
        out.append(Piece(band(xs, a, z[0], outer), back, "frame"))
    levels = [z[0], *(v for r in rows for v in r), outer]
    for a in cols:
        for low, high in zip(levels[::2], levels[1::2], strict=True):
            out.append(Piece(band(xs, a, low, high), back, "frame"))
        for low, high in rows:
            out.append(Piece(band(xs, a, low, high), back + g["deep"], "glass", "frame"))
    return out


def moved(pieces, a):
    for p in pieces:
        p.ring = [(x + a, z) for x, z in p.ring]
    return pieces


def bay(v, b, x, ends=(0.0, 0.0)):
    """The whole front of a bay between `x[0]` and `x[1]`; `v` are the front's heights and depths,
    `b` the bay's own openings. `ends` keep the joint clear of the wall's ends."""
    arch, ribbon, ground = b["arch"], b["ribbon"], b["ground"]
    h, hr, half = arch["half"], ribbon["half"], v["joint"] / 2
    z0, z1 = v["foot"], v["top"]
    foot, spring, head = arch["foot"], arch["spring"], ribbon["head"]
    rise = flat_arch(h, arch["crown"] - spring)

    def top(q, inset=0.0):
        return spring + rise(q, inset)

    g = v["window"]
    bars = [c for s in spans((-h, h), g["bar"], arch["posts"]) for c in s]
    xs = places(h, [*bars, -half, half])
    j0, j1, low, sill = v["level"] - half, v["level"] + half, z0 + 0.1, ribbon["foot"]
    left, right = (x[0], -half), (half, x[1])
    out = [Piece(box(*x, z0, low), 0.0, "wall"), Piece(box(*x, head, z1), 0.0, "wall")]
    curve = [(q, top(q)) for q in xs]
    out.append(Piece([(x[0], low), (-h, low), *(p for p in curve if p[0] <= -half + 1e-9),
                      (-half, j0), (x[0], j0)], 0.0, "wall"))  # fmt: skip
    out.append(Piece([(half, j0), *(p for p in curve if p[0] >= half - 1e-9), (h, low),
                      (x[1], low), (x[1], j0)], 0.0, "wall"))  # fmt: skip
    out.append(Piece(band(xs, (-half, half), top, j0), v["groove"], "wall"))
    out.append(Piece(box(x[0] + ends[0], x[1] - ends[1], j0, j1), v["groove"], "wall"))
    for a, e in ((x[0], ends[0]), (x[1] - ends[1], ends[1])):
        if e:
            out.append(Piece(box(a, a + e, j0, j1), 0.0, "wall"))
    out.append(Piece(box(-half, half, j1, sill), v["groove"], "wall"))
    out.append(Piece([(left[0], j1), (left[1], j1), (left[1], sill), (-hr, sill), (-hr, head),
                      (left[0], head)], 0.0, "wall"))  # fmt: skip
    out.append(Piece([(right[0], j1), (right[1], j1), (right[1], head), (hr, head), (hr, sill),
                      (right[0], sill)], 0.0, "wall"))  # fmt: skip
    out += window((-hr, hr), (sill, head), ribbon["posts"], v["ribbon_rails"], g)
    out += window((-h, h), (foot, spring), arch["posts"], v["rails"], g, xs, top)
    out += panel(v, ground, (-h, h), (low, foot))
    return out


def set_back(v, b, x, ends):
    """A bay whose whole wall stands as far back as its lowest part, between two piers: `inset` is
    what of that wall shows beside the wide window, `levels` are the piers' joints."""
    r, half, low = b["arch"]["half"] + b["inset"], v["joint"] / 2, v["foot"] + 0.1
    out = bay(v, b, (-r, r))
    for p in out:
        heights = [z for _, z in p.ring]
        under = min(heights) < b["ribbon"]["head"] - 1e-6  # over it the soffit hides the wall
        if p.d in (0.0, v["groove"]) and max(heights) > low + 1e-6 and under:
            p.d += v["panel"]
    for (a0, a1), (e0, e1) in (((x[0], -r), (ends[0], 0.0)), ((r, x[1]), (0.0, ends[1]))):
        z = v["foot"]
        for h in b["levels"]:
            out.append(Piece(box(a0, a1, z, h - half), 0.0, "wall"))
            out.append(Piece(box(a0 + e0, a1 - e1, h - half, h + half), v["groove"], "wall"))
            for a, e in ((a0, e0), (a1 - e1, e1)):
                if e:
                    out.append(Piece(box(a, a + e, h - half, h + half), 0.0, "wall"))
            z = h + half
        out.append(Piece(box(a0, a1, z, v["top"]), 0.0, "wall"))
    return out


def panel(v, ground, x, z):
    """The wall under the wide window, set back, with its small windows and a level joint."""
    d, w, half = v["panel"], ground["half"], v["joint"] / 2
    (w0, w1), j = v["ground"], v["panel_joint"]
    edges = [x[0], *(c for m in ground["at"] for c in (m - w, m + w)), x[1]]
    out = [Piece(box(*x, z[0], w0), d, "wall"), Piece(box(*x, w1, j - half), d, "wall")]
    out.append(Piece(box(*x, j - half, j + half), d + v["groove"], "wall"))
    out.append(Piece(box(*x, j + half, z[1]), d, "wall"))
    out += [
        Piece(box(*a, w0, w1), d, "wall")
        for a in zip(edges[::2], edges[1::2], strict=True)
    ]  # fmt: skip
    for m in ground["at"]:
        g = v["ground_window"]
        pieces = window((-w, w), (w0, w1), ground["posts"], v["ground_rails"], g)
        out += moved(pieces, m)
    return out


def fan(at, radius, foot, posts, rails, ring, g, parts=32):
    """The round-headed glazing of the pavilion: upright lights below its springing `at`, and over
    it a half ring and three spokes. Depths are those of `g`."""
    (m, z), bar, back, w = at, g["bar"], g["back"], g["thin"]
    out = window((-radius, radius), (foot, z), posts, rails, g)
    pane, spokes = back + g["deep"], [0, 45, 90, 135, 180]
    disc = arc((0, z), radius, 0, 180, parts)
    holes = []

    def sector(r0, r1, a, b):
        def edge(r, n):
            lo = a + (math.degrees(math.asin(w / 2 / r)) if a else 0.0)
            hi = b - (math.degrees(math.asin(w / 2 / r)) if b < 180 else 0.0)
            return arc((0, z), r, lo, hi, n)

        inner = edge(r0, 3 if r0 > 0.2 else 1)
        return [*edge(r1, 6), *inner[::-1]]

    for a, b in zip(spokes, spokes[1:], strict=False):
        holes.append(sector(ring + w / 2, radius - bar, a, b))
        holes.append(sector(0.09, ring - w / 2, a, b))
    # the frame goes a little under the lowest lights, so that none of them touches its edge
    lifted = [[(x, max(y, z + 0.012)) for x, y in h] for h in holes]
    out += [Piece(r, back, "frame") for r in around(disc, lifted)]
    out += [Piece(h, pane, "glass", "frame") for h in lifted]
    return moved(out, m)
