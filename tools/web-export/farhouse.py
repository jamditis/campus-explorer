"""A light house for the land round the campus (town.py): walls and a pitched roof over the rectangles that its
outline is made of, 14 triangles for a plain one and about 25 with a wing. Pure: numpy only, tested in
tests/py/test_farhouse.py.

Frame: model metres, x east, y north, z up. `Rect(x, y, angle, half, side)`: the middle, the way the first axis runs
(radians), half the length along it and half the width across it. `Roof(kind, eave, ridge)`: 'gable' (the ridge along
the first axis), 'hip' or 'flat', and two heights over the ground.

- An outline of straight walls falls into cells between its own corners; the largest rectangle of cells is the house, the
  next ones are its wings (`rectangles`). What is left over (a bay, a porch under WING m2) goes.
- The roof is the one of the shapes that lies closest to the laser scan's heights over that rectangle (`roof_of`).
- A wing whose ridge runs up to the house goes on under its roof, and has no wall there (`joined`).
- Faces turn outward. Each comes with the number of its colour (WALL or ROOF).
"""

import math
from typing import NamedTuple

import numpy as np

WALL, ROOF = 0, 1
# linear colours of the houses on Normal Avenue and Valley Road that have plans of their own (blender/scripted/plainhouse.py
# MATERIALS), so that a street goes on in the same tones: dark grey, middle grey, grey, brown, brown grey, a white membrane
ROOFS = [
    (0.047, 0.054, 0.054),
    (0.115, 0.125, 0.130),
    (0.235, 0.258, 0.235),
    (0.105, 0.069, 0.055),
    (0.178, 0.156, 0.122),
    (0.55, 0.55, 0.53),
]
# white, cream, beige, pale blue, red brown, slate blue: so many of twelve as among the 37 houses on Valley Road
WALLS = (
    [(0.77, 0.78, 0.76)] * 6
    + [(0.69, 0.67, 0.55)] * 2
    + [(0.64, 0.49, 0.36), (0.54, 0.61, 0.62), (0.25, 0.10, 0.065), (0.11, 0.17, 0.23)]
)
STREET = (
    0.15  # the light that an old asphalt street sends back: what the aerial's grey is read against
)
SNAP = 1.0  # m: corners nearer to each other than this along a side are one: the outlines are drawn from pictures
WING = 9.0  # m2: a smaller part of an outline is left out
OVERHANG = 0.35  # m, eaves and gable ends (UNVERIFIED: usual for such houses, not measured)
PITCH = 35.0  # degrees, where no scan shows the roof (UNVERIFIED)
STEEP, SHALLOW = math.tan(math.radians(56)), math.tan(math.radians(11))
MOST_CELLS = 16  # an outline with more corners than this along a side is no small house
FLAT = 0.3  # m: a roof whose points lie closer than this to one height (the middle one of them) is flat
SEEN = 0.35  # share of a roof's square metres that the scan has to hit before its shape counts


class Rect(NamedTuple):
    x: float
    y: float
    angle: float
    half: float
    side: float


class Roof(NamedTuple):
    kind: str
    eave: float
    ridge: float


def tone(rgb, street):
    """Which of ROOFS a roof is, from its colour in an aerial photograph and that of the streets in the same picture (0 to 255):
    their asphalt has a known light, and its hue is the picture's cast."""
    k, m = sum(rgb) / 3, sum(street) / 3
    light, warm = (
        STREET * (k / m) ** 2.2,
        (rgb[0] - rgb[2]) / max(k, 1) - (street[0] - street[2]) / m,
    )
    if light > 0.4:
        return 5
    if warm > 0.12:
        return 3 if light < 0.13 else 4
    return 0 if light < 0.08 else 1 if light < 0.18 else 2


def area(ring):
    """Signed area: positive when the ring runs anticlockwise."""
    p = np.asarray(ring, float)
    q = np.roll(p, -1, 0)
    return float((p[:, 0] * q[:, 1] - q[:, 0] * p[:, 1]).sum() / 2)


def inside(ring, x, y):
    """Which of the points (x, y) lie in the ring (even-odd)."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    p = np.asarray(ring, float)
    out = np.zeros(np.broadcast(x, y).shape, bool)
    for (ax, ay), (bx, by) in zip(p, np.roll(p, -1, 0), strict=True):
        if ay != by:
            out ^= ((ay > y) != (by > y)) & (x < (bx - ax) * (y - ay) / (by - ay) + ax)
    return out


def direction(ring):
    """The way most of the outline's walls run, radians in [0, pi / 2): each wall counts by its length."""
    p = np.asarray(ring, float)
    d = np.roll(p, -1, 0) - p
    n, a = np.hypot(d[:, 0], d[:, 1]), np.arctan2(d[:, 1], d[:, 0]) * 4
    return (math.atan2((n * np.sin(a)).sum(), (n * np.cos(a)).sum()) / 4) % (math.pi / 2)


def turned(ring, a):
    """The ring's corners in a frame turned by `a`."""
    c, s = math.cos(a), math.sin(a)
    return np.asarray(ring, float) @ np.array([[c, -s], [s, c]])


def _rect(a, u0, u1, v0, v1):
    """The rectangle u0..u1, v0..v1 of the frame turned by `a`, its first axis along the longer side."""
    c, s, u, v = math.cos(a), math.sin(a), (u0 + u1) / 2, (v0 + v1) / 2
    hu, hv, x, y = (u1 - u0) / 2, (v1 - v0) / 2, c * u - s * v, s * u + c * v
    return Rect(x, y, a, hu, hv) if hu >= hv else Rect(x, y, a + math.pi / 2, hv, hu)


def _marks(v):
    """The places of the corners along one side, those closer than SNAP as their mean."""
    out = []
    for x in np.sort(v):
        if out and x - out[-1][0] < SNAP:
            out[-1].append(x)
        else:
            out.append([x])
    return [float(np.mean(c)) for c in out]


def rectangles(ring, most=3):
    """The largest rectangles that fill the outline, the largest first, at most `most`: [Rect]."""
    a = direction(ring)
    p = turned(ring, a)
    xs, ys = _marks(p[:, 0]), _marks(p[:, 1])
    if min(len(xs), len(ys)) < 2:
        return []
    if max(len(xs), len(ys)) > MOST_CELLS:
        return [whole(ring)]
    mids = [[(q + r) / 2 for q, r in zip(m, m[1:], strict=False)] for m in (xs, ys)]
    free, out = inside(p, *np.meshgrid(*mids, indexing="ij")), []
    n, m = free.shape
    while len(out) < most:
        taken = np.pad((~free).cumsum(0).cumsum(1), ((1, 0), (1, 0))).tolist()
        best, at = WING, None
        for i0 in range(n):
            for i1 in range(i0 + 1, n + 1):
                for j0 in range(m):
                    for j1 in range(j0 + 1, m + 1):
                        size = (xs[i1] - xs[i0]) * (ys[j1] - ys[j0])
                        if (
                            size > best
                            and taken[i1][j1] - taken[i0][j1] - taken[i1][j0] + taken[i0][j0] == 0
                        ):
                            best, at = size, (i0, i1, j0, j1)
        if at is None:
            break
        i0, i1, j0, j1 = at
        free[i0:i1, j0:j1] = False
        out.append(_rect(a, xs[i0], xs[i1], ys[j0], ys[j1]))
    return out


def whole(ring):
    """One rectangle for the outline, with its middle and proportions and its true area."""
    a = direction(ring)
    lo, hi = turned(ring, a).min(0), turned(ring, a).max(0)
    k = math.sqrt(abs(area(ring)) / max(1e-6, float((hi - lo).prod())))
    mid, h = (lo + hi) / 2, (hi - lo) / 2 * max(0.5, min(1.0, k))
    return _rect(a, mid[0] - h[0], mid[0] + h[0], mid[1] - h[1], mid[1] + h[1])


def local(r, x, y):
    """The point (x, y) along and across the rectangle's first axis, from its middle."""
    c, s = math.cos(r.angle), math.sin(r.angle)
    return (x - r.x) * c + (y - r.y) * s, (y - r.y) * c - (x - r.x) * s


def across(r):
    """The same rectangle with its first axis the other way."""
    return Rect(r.x, r.y, r.angle + math.pi / 2, r.side, r.half)


def _rise(kind, r, u, v):
    """How far up from the eave (0) to the ridge (1) a roof of that kind is at (u, v)."""
    if kind == "gable":
        return 1 - np.abs(v) / r.side
    return np.minimum(r.side - np.abs(v), r.half - np.abs(u)) / r.side


def roof_of(r, x, y, z):
    """The roof that lies closest to the scan's points (heights `z` over the ground) on the rectangle: (Rect, Roof), the
    rectangle turned so that its first axis is the ridge's; None when there are too few points. `r` has its longer side
    first. Leaves over a roof and chimneys are outliers: every fit is made again without them.
    """
    u, v = local(r, np.asarray(x, float), np.asarray(y, float))
    z = np.asarray(z, float)
    on = (np.abs(u) < r.half - 0.4) & (np.abs(v) < r.side - 0.4) & (z > 1.8)
    u, v, z = u[on], v[on], z[on]
    if len(z) < max(8, SEEN * 4 * (r.half - 0.4) * (r.side - 0.4)):
        return None
    level = float(np.median(z))
    if float(np.median(np.abs(z - level))) < FLAT:
        return r, Roof("flat", level, level)
    best, out = np.inf, None
    # a hip or a ridge across the house has to be clearly closer: a gable along it is the usual roof here
    for kind, q, a, b, extra in (
        ("gable", r, u, v, 1.0),
        ("hip", r, u, v, 1.12),
        ("gable", across(r), v, -u, 1.12),
    ):
        t, ok, k = _rise(kind, q, a, b), np.ones(len(z), bool), None
        for _ in range(4):
            if ok.sum() < 6 or np.ptp(t[ok]) < 0.2:
                break
            k = np.polyfit(t[ok], z[ok], 1)
            off = np.abs(z - np.polyval(k, t))
            ok = off < max(0.35, 2.5 * float(np.median(off)))
        if k is None or k[1] < 1.8 or not SHALLOW < k[0] / q.side < STEEP:
            continue
        if float(np.median(off)) * extra < best:
            best, out = (
                float(np.median(off)) * extra,
                (q, Roof(kind, float(k[1]), float(k[0] + k[1]))),
            )
    if (
        out is None
    ):  # gables on several sides, or leaves over all of it: a plain one between its low and its high points
        low, high = (float(np.percentile(z, p)) for p in (10, 85))
        low = min(max(low, high - r.side * 0.84, 2.2), high - r.side * SHALLOW)
        out = r, Roof("gable", low, high) if low > 1.8 else guess_roof(r, level)
    return out


def guess_roof(r, mean):
    """A gable of PITCH degrees whose mean height is `mean` (UNVERIFIED: no scan shows it)."""
    rise = min(math.tan(math.radians(PITCH)) * r.side, 0.8 * mean)
    return Roof("gable", mean - rise / 2, mean + rise / 2)


def corner(r, u, v):
    """The place of (u, v), along and across the rectangle's first axis."""
    c, s = math.cos(r.angle), math.sin(r.angle)
    return r.x + c * u - s * v, r.y + s * u + c * v


def joined(main, wing):
    """A wing whose ridge runs up to the house, drawn on under its roof: (Rect, 1 or -1), the end that lies in the house;
    (wing, 0) for a wing beside it whose ridge runs another way."""
    u, v = local(main, wing.x, wing.y)
    same = abs(math.cos(wing.angle - main.angle)) > 0.7
    reach = (wing.half, wing.side) if same else (wing.side, wing.half)
    ends = (
        abs(u) - reach[0] > main.half - SNAP - 0.01
    )  # it stands at an end of the house, not at a long side
    if same != ends:
        return wing, 0
    # up to the house's ridge from its side, just past the wall at its end
    inner, outer = (main.half - 0.5, abs(u) + reach[0]) if ends else (0.0, abs(v) + reach[1])
    if outer - inner <= 2 * wing.half:
        return wing, 0
    mid = (inner + outer) / 2
    x, y = (
        corner(main, math.copysign(mid, u), v) if ends else corner(main, u, math.copysign(mid, v))
    )
    out = Rect(x, y, wing.angle, (outer - inner) / 2, wing.side)
    return out, 1 if local(out, wing.x, wing.y)[0] < 0 else -1


def block(r, roof, foot, open_end=0):
    """Walls and roof over one rectangle: [(colour, [(x, y, z), ...])], each face anticlockwise as seen from outside, its
    walls from the height `foot` up; the heights of `roof` count from there. `open_end` 1 or -1: no wall and no overhang
    at that end of the first axis, which lies in another block."""
    n, m, o = r.half, r.side, OVERHANG
    e, t = foot + roof.eave, foot + roof.ridge

    def p(u, v, z):
        return (*corner(r, u, v), z)

    out = []
    for side, (u0, v0, u1, v1) in enumerate(
        ((-n, -m, n, -m), (n, -m, n, m), (n, m, -n, m), (-n, m, -n, -m))
    ):
        if (side == 1 and open_end == 1) or (side == 3 and open_end == -1):
            continue
        a, b = p(u0, v0, e), p(u1, v1, e)
        # every triangle of a wall reaches from its foot to the eave and from end to end, which the viewer's windows ask for
        # (viewer/house-math.js); the gable over it is a face of its own
        out.append((WALL, [p(u0, v0, foot), p(u1, v1, foot), b, a]))
        if roof.kind == "gable" and side % 2:
            out.append((WALL, [a, b, p(u0, 0, t)]))
    if roof.kind == "flat":
        return [*out, (ROOF, [p(-n, -m, t), p(n, -m, t), p(n, m, t), p(-n, m, t)])]
    d = e - (t - e) / m * o  # the eave's edge hangs lower than the top of the wall
    if roof.kind == "hip":
        a, b, c, q = (
            p(-n - o, -m - o, d),
            p(n + o, -m - o, d),
            p(n + o, m + o, d),
            p(-n - o, m + o, d),
        )
        if n - m < 0.3:
            tip = p(0, 0, t)
            return [*out, *((ROOF, [*edge, tip]) for edge in ((a, b), (b, c), (c, q), (q, a)))]
        left, right = p(m - n, 0, t), p(n - m, 0, t)
        return [
            *out,
            (ROOF, [a, b, right, left]),
            (ROOF, [b, c, right]),
            (ROOF, [c, q, left, right]),
            (ROOF, [q, a, left]),
        ]
    u0, u1 = -n - (0 if open_end == -1 else o), n + (0 if open_end == 1 else o)
    out.append((ROOF, [p(u0, -m - o, d), p(u1, -m - o, d), p(u1, 0, t), p(u0, 0, t)]))
    out.append((ROOF, [p(u1, m + o, d), p(u0, m + o, d), p(u0, 0, t), p(u1, 0, t)]))
    return out


def _turn(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def ear_clip(ring):
    """The triangles of a simple ring that runs anticlockwise, as corner numbers: n - 2 of them."""
    p = [tuple(map(float, q)) for q in ring]
    left, out = list(range(len(p))), []
    while len(left) > 3:
        for i in range(len(left)):
            a, b, c = (p[k] for k in (left[i - 1], left[i], left[(i + 1) % len(left)]))
            if _turn(a, b, c) <= 1e-9:
                continue
            rest = [p[k] for k in left if p[k] not in (a, b, c)]
            if any(min(_turn(a, b, q), _turn(b, c, q), _turn(c, a, q)) >= 0 for q in rest):
                continue
            out.append((left[i - 1], left[i], left[(i + 1) % len(left)]))
            del left[i]
            break
        else:
            left.pop()  # corners on one line, or an outline that crosses itself: go on without one
    if len(left) == 3 and _turn(*(p[k] for k in left)) > 1e-9:
        out.append(tuple(left))
    return out


def straight(ring, tol=0.35):
    """The ring without the corners that lie within `tol` of the line between their neighbours, anticlockwise."""
    p = [tuple(map(float, q)) for q in ring]
    if p[0] == p[-1]:
        p.pop()
    if area(p) < 0:
        p.reverse()
    i = 0
    while len(p) > 4 and i < len(p):
        a, b, c = p[i - 1], p[i], p[(i + 1) % len(p)]
        d = math.dist(a, c)
        if d < 1e-6 or abs(_turn(a, c, b)) / d < tol:
            del p[i]
            i = 0
        else:
            i += 1
    return p


def slab(ring, height, foot):
    """A flat-roofed building over its whole outline: faces as `block` gives them."""
    p, top = straight(ring), foot + height
    out = [
        (WALL, [(*a, foot), (*b, foot), (*b, top), (*a, top)])
        for a, b in zip(p, [*p[1:], p[0]], strict=True)
    ]
    return out + [(ROOF, [(*p[k], top) for k in t]) for t in ear_clip(p)]


def triangles(faces):
    """How many triangles the faces make."""
    return sum(len(f) - 2 for _, f in faces)
