"""A wall of precast concrete cut by joints: level and upright grooves, bands that stand out, arch
lines and small tiles, round openings with level or curved heads. It gives the pieces for
patchwork.py. Pure; places are the wall line's own `a`, heights are z.

An opening is a dict: `a`, its two ends, `foot`, and `head`, [(a, z), ...] from its left end to its
right one (two points for a level head). What lies in it is not part of the wall.
"""

import math

from .patchwork import Piece, around, box

NEAR = 1e-6


def flat(a, foot, head):
    """An opening with a level head."""
    return {"a": tuple(a), "foot": foot, "head": [(a[0], head), (a[1], head)]}


def under(a, foot, centre, radius, parts=10):
    """An opening whose head follows a wide circle that other openings can share."""
    x, y = centre
    steps = [a[0] + (a[1] - a[0]) * k / parts for k in range(parts + 1)]
    head = [(p, y + math.sqrt(radius**2 - (p - x) ** 2)) for p in steps]
    return {"a": tuple(a), "foot": foot, "head": head}


def arch_line(a, spring, rise, wide, parts=16, foot=None):
    """The outline of a line drawn along a shallow arch: a part of a true circle through both ends
    at the height `spring`, `rise` high in its middle. With `foot` it goes on straight down from
    its two ends to that height."""
    half, legs = (a[1] - a[0]) / 2, foot is not None
    r = (half**2 + rise**2) / (2 * rise)
    x, y = (a[0] + a[1]) / 2, spring + rise - r

    def way(radius, end):
        turn = math.asin(end / radius)
        for k in range(parts + 1):
            t = turn - 2 * turn * k / parts
            yield x + radius * math.sin(t), y + radius * math.cos(t)

    inner = half - (wide if legs else 0.0)
    left = [(x - half, foot), (x - inner, foot)] if legs else []
    right = [(x + inner, foot), (x + half, foot)] if legs else []
    return [*way(r + wide / 2, half), *left, *reversed(list(way(r - wide / 2, inner))), *right]


def arc_line(a, centre, radius, wide, parts=12):
    """The outline of a line that goes on between two openings along the circle of their heads."""
    steps = [a[0] + (a[1] - a[0]) * k / parts for k in range(parts + 1)]
    low, high = (
        [(p, centre[1] + math.sqrt(r**2 - (p - centre[0]) ** 2)) for p in steps]
        for r in (radius, radius + wide)
    )
    return [*low, *reversed(high)]


def mitred(line, faces, ends):
    """The faces {key: rings} of a wall whose thickness ends in a mitre at each of the places
    `ends`, the outer edges of corners where the next wall's face and joints begin."""

    def cut(p):
        a, d = line.reach(p[:2])
        for end, way in ends:
            if way * (end - a) < d - NEAR:
                return (*line.at(end - way * d, d), p[2])
        return p

    def clean(ring):
        """The ring without the points that the mitre has laid on their neighbours."""
        ring = [cut(p) for p in ring]
        return [
            p for p, q in zip(ring, [ring[-1], *ring[:-1]], strict=True) if math.dist(p, q) > NEAR
        ]

    out = {key: [clean(ring) for ring in rings] for key, rings in faces.items()}
    return {key: [ring for ring in rings if len(ring) > 2] for key, rings in out.items()}


def _over(o, z0, z1):
    """What lies over a curved head between two heights: rings, anticlockwise."""
    points = []
    for p, q in zip(o["head"], o["head"][1:], strict=False):
        cuts = [p, q]
        for z in (z0, z1):
            if (p[1] - z) * (q[1] - z) < -(NEAR**2):
                t = (z - p[1]) / (q[1] - p[1])
                cuts.append((p[0] + t * (q[0] - p[0]), z))
        points += sorted(cuts)[:-1]
    points = [(a, min(max(z, z0), z1)) for a, z in [*points, o["head"][-1]]]
    runs, run = [], []
    for p, q in zip(points, points[1:], strict=False):
        if min(p[1], q[1]) < z1 - NEAR:
            run = [*run, q] if run else [p, q]
        if run and q[1] > z1 - NEAR:  # where the crown touches the row's edge the wall parts
            runs.append(run)
            run = []
    out = []
    for r in [*runs, run] if run else runs:
        lid = [(a, z1) for a in (r[-1][0], r[0][0])]
        ring = [*r, *(p for p in lid if p not in (r[-1], r[0]))]
        out.append([p for p, q in zip(ring, [ring[-1], *ring], strict=False) if p != q])
    return out


def layout(a, z, openings=(), lines=(), posts=(), bands=(), inlays=(), groove=(0.03, 0.02, "wall")):
    """The pieces of a wall between two values of `a` and of `z`. `lines` are level grooves
    (z of the upper edge, a0, a1), `posts` upright ones (a, z0, z1); `bands` are (a0, a1, z0, z1, d)
    whose face lies `d` behind the wall's (a minus stands out). `inlays` are (ring, d, what) that
    lie in one row between the grooves. `groove` has the grooves' width and depth and what their
    bottom is made of."""
    wide, deep, dark = groove
    lines = [(y - wide, y, p, q) for y, p, q in lines]
    posts = [(p - wide / 2, p + wide / 2, y0, y1) for p, y0, y1 in posts]
    ends = [(o, min(y for _, y in o["head"]), max(y for _, y in o["head"])) for o in openings]
    cuts = {*z, *(y for line in lines for y in line[:2]), *(y for p in posts for y in p[2:])}
    cuts |= {y for b in bands for y in b[2:4]} | {y for o, y, x in ends for y in (o["foot"], y, x)}
    rows = sorted(y for y in cuts if z[0] - NEAR < y < z[1] + NEAR)
    rows = [y for y, x in zip(rows, [None, *rows], strict=False) if x is None or y - x > NEAR]
    out, left = [], list(inlays)
    for z0, z1 in zip(rows, rows[1:], strict=False):
        m = (z0 + z1) / 2
        inside = [r for r in left if z0 - NEAR < min(y for _, y in r[0]) < z1]
        left = [r for r in left if r not in inside]
        for spans, d, cut in _row(a, m, ends, lines, posts, bands, deep):
            what = dark if cut else "wall"
            if not isinstance(spans, tuple):
                out += [Piece(r, d, what, "wall") for r in _over(spans, z0, z1)]
                continue
            p, q = spans
            holes = [r for r in inside if p < min(x for x, _ in r[0]) < q]
            inside = [r for r in inside if r not in holes]
            for ring, _, _ in holes:
                if max(y for _, y in ring) > z1 or max(x for x, _ in ring) > q:
                    raise ValueError(f"an inlay crosses a joint at {ring[0]}")
            rest = around(box(p, q, z0, z1), [h[0] for h in holes])
            out += [Piece(r, d, what, "wall") for r in rest]
            out += [Piece(r, k, w, "wall" if w == dark else w) for r, k, w in holes]
        left += inside
    if left:
        raise ValueError(f"an inlay lies in no wall at {left[0][0][0]}")
    return out


def _row(a, m, ends, lines, posts, bands, deep):
    """What the wall is along one row whose middle lies at the height m: [((a0, a1), d, in a
    groove or not), ...], with the opening itself in the place of its two ends where its curved head
    runs through the row."""
    here = [(o["a"], o, y) for o, y, x in ends if o["foot"] < m < x]
    line = [k[2:] for k in lines if k[0] < m < k[1]]
    post = [p[:2] for p in posts if p[2] < m < p[3]]
    band = [b for b in bands if b[2] < m < b[3]]
    stops = {*a, *(x for h in here for x in h[0]), *(x for v in (line, post) for k in v for x in k)}
    stops |= {x for b in band for x in b[:2]}
    stops = sorted(x for x in stops if a[0] - NEAR < x < a[1] + NEAR)
    out = []
    for p, q in zip(stops, stops[1:], strict=False):
        if q - p < NEAR:
            continue
        x = (p + q) / 2
        d = next((b[4] for b in band if b[0] < x < b[1]), 0.0)
        cut = any(k[0] < x < k[1] for k in (*line, *post))
        d += deep if cut else 0.0
        opening = next((h for h in here if h[0][0] < x < h[0][1]), None)
        if opening:
            if m > opening[2] and not any(k[0] is opening[1] for k in out):
                out.append((opening[1], d, cut))
        elif (
            out and isinstance(out[-1][0], tuple) and out[-1][1:] == (d, cut) and out[-1][0][1] == p
        ):
            out[-1] = ((out[-1][0][0], q), d, cut)
        else:
            out.append(((p, q), d, cut))
    return out
