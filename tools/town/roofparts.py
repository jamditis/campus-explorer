"""What stands on the roofs of houses and hangs from them: gutters with their downspouts, the caps
and pots of chimneys, brackets and braces under a gable, lanterns, skylights, and the curved or
steep roofs of dormers. Pure: no numpy, no shapely (tests/py/test_town_roofparts.py).

`h` is a houses.House; places are in its frame (x, y, and z over the ground at its foot)."""

import math

from facade import Wall
from looks import material, paint

GUTTER = 0.11  # how far a gutter stands out from the eaves' board, and how high it is
PIPE = (0.04, 0.03)  # half the width and half the depth of a downspout
RISE = {"gable": 0.6, "pointed": 1.7}  # the slope of a dormer's own roof
OUT = {"s": (0, -1), "n": (0, 1), "e": (1, 0), "w": (-1, 0)}


def free(p, s, a, b):
    """The lengths of the eaves from `a` to `b` on the side `s` of a part over which no higher
    roof stands."""
    out = [(a, b)]
    for c, d, q in p.next[s]:
        if q.top() > p.low - 0.25:
            out = [k for lo, hi in out for k in ((lo, min(hi, c)), (max(lo, d), hi))]
    return [(lo, hi) for lo, hi in out if hi - lo > 1.5]


def gutters(h, rises, over, edge):
    """A gutter along each level eaves of the rooms, and downspouts at the corners of the walls: by
    rule, unless the look's `gutters` says false, or {color, spouts: false}. Garages have none."""
    said = h.look.get("gutters")
    if said is False or (said is None and h.on_the_ground()):
        return
    said = said if isinstance(said, dict) else {}
    mat = paint(said["color"], "metal") if "color" in said else h.mats["trim"]
    for p in h.solids:
        if p.kind in ("flat", "mansard") or p.low < 2.2:
            continue
        for s in rises[p.kind]:
            if abs(p.over[s] - over) > 0.01:
                continue
            axis, away = (0 if s in "sn" else 1), OUT[s]
            line = h.face_of(p, s)
            lo, hi = (p.x0, p.x1) if axis == 0 else (p.y0, p.y1)
            for a, b in free(p, s, lo, hi):
                mid, way = (a + b) / 2, sum(away)
                at = (mid, line + way * GUTTER / 2) if axis == 0 else (line + way * GUTTER / 2, mid)
                z = h.low + p.low
                h.m.box(h.xy(*at), h.u if axis == 0 else h.v, ((b - a) / 2, GUTTER / 2),
                        z - edge + 0.05, z - 0.02, mat, bottom=True)  # fmt: skip
                turned = p.kind == "hip" and (s in "sn") != (h.head in "sn")
                if said.get("spouts", True) and not turned:  # one pipe at a corner is enough
                    for t in corners(h, p, s, a, b):
                        spout(h, p, s, t, over, edge, mat)


def corners(h, p, s, a, b):
    """Where the downspouts of one eaves run: near the ends of the wall under it, the end at the
    street first, a second one where the eaves are long."""
    axis = 0 if s in "sn" else 1
    wall = sorted(e[axis] for e in p.side(s))
    ends = [max(a, wall[0]) + 0.12, min(b, wall[1]) - 0.12]
    if s == h.head or axis == (0 if h.head in "sn" else 1):
        ends = ends if h.sign(s) < 0 else ends[::-1]  # the right end first, seen from outside
    elif sum(OUT[h.head]) > 0:
        ends = ends[::-1]
    return ends if b - a > 8 else ends[:1]


def spout(h, p, s, t, over, edge, mat):
    axis, (ox, oy) = (0 if s in "sn" else 1), OUT[s]
    wall = h.wall_line(p, s)
    spot = lambda out, d=0.0: ((t + d, wall + oy * out) if axis == 0  # noqa: E731
                               else (wall + ox * out, t + d))  # fmt: skip
    x, y = spot(0.02)
    under = [q.z(x, y) for c, d, q in p.next[s] if c - 0.2 <= t <= d + 0.2]
    foot = max([h.ground(*h.xy(x, y)) - h.low, *under]) + 0.03
    head = p.low - edge + 0.06
    knee = head - 0.45
    if knee < foot + 0.4:
        return
    half, deep = PIPE
    h.m.box(h.xy(*spot(deep + 0.01)), h.u if axis == 0 else h.v, (half, deep), h.low + foot,
            h.low + knee, mat)  # fmt: skip
    far, ring = over + GUTTER / 2, []
    for out, z in ((0.01, knee), (0.01 + 2 * deep, knee), (far + deep, head), (far - deep, head)):
        ring.append((out, z))
    for d, turn in ((-half, 1), (half, -1)):
        facing(h, [(*spot(o, d), z) for o, z in ring], mat, (-turn, 0) if axis == 0 else (0, -turn))
    for (o, z), (q, w), up in ((ring[1], ring[2], 1), (ring[3], ring[0], -1)):
        facing(h, [(*spot(o, -half), z), (*spot(o, half), z), (*spot(q, half), w),
                   (*spot(q, -half), w)], mat, (up * ox, up * oy))  # fmt: skip


def facing(h, pts, mat, way, up=0.0):
    """A flat face in the frame of the house that looks along `way` (x, y) and `up`."""
    (ax, ay, az), (bx, by, bz), (cx, cy, cz) = pts[0], pts[1], pts[2]
    ux, uy, uz, vx, vy, vz = bx - ax, by - ay, bz - az, cx - bx, cy - by, cz - bz
    n = (uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx)
    right = n[0] * way[0] + n[1] * way[1] + n[2] * up >= 0
    h.m.poly([h.pt(*q) for q in (pts if right else pts[::-1])], mat)


def cap(h, x, y, half, foot, top, mat, pots):
    """The shaft of a chimney with two courses that stand out near its top, and its pots."""
    c, z = h.xy(x, y), h.low + top
    h.m.box(c, h.u, half, h.low + foot, z, mat)
    if not h.fine or top - foot < 0.8:
        return
    long, clay = 0 if half[0] > half[1] else 1, paint("#9c6a50")
    with h.m.nearby():
        h.m.box(c, h.u, (half[0] + 0.05, half[1] + 0.05), z - 0.3, z - 0.1, mat, bottom=True)
        for k in range(pots):
            d = (k - (pots - 1) / 2) * 2 * half[long] / max(pots, 1)
            at = h.xy(x + d, y) if long == 0 else h.xy(x, y + d)
            h.m.box(at, h.u, (0.11, 0.11), z - 0.02, z + 0.24, clay)


def rake(h, p, s, over, edge):
    """`rake` of a look, under the slopes of a gable: 'brackets', small ones all along, or 'braces',
    a wooden strut at its feet, half way up and at the peak."""
    kind, away = h.look["rake"], OUT[s]
    a, b = p.side(s, inset=False)
    length, trim = math.dist(a, b), h.mats["trim"]
    along = h.u if s in "sn" else h.v
    spot = lambda t, d: (a[0] + (b[0] - a[0]) * t - away[0] * d,  # noqa: E731
                         a[1] + (b[1] - a[1]) * t - away[1] * d)  # fmt: skip
    if kind == "brackets":
        n = max(1, round((length / 2 - 0.6) / 0.8))
        for k in range(2 * n + 1):
            t = 0.5 + (k - n) / n * (0.5 - 0.45 / length)
            z = h.low + p.z(*spot(t, 0)) - edge
            h.m.box(h.xy(*spot(t, over - 0.15)), along, (0.06, 0.15), z - 0.28, z + 0.05, trim,
                    bottom=True)  # fmt: skip
        return
    for t in (0.6 / length, 0.27, 0.5, 0.73, 1 - 0.6 / length) if length > 6 else (0.12, 0.5, 0.88):
        z = p.z(*spot(t, 0)) - edge
        h.m.box(h.xy(*spot(t, over / 2 + 0.03)), along, (0.05, over / 2 - 0.02), h.low + z - 0.1,
                h.low + z + 0.04, trim, bottom=True)  # fmt: skip
        h.m.box(h.xy(*spot(t, over - 0.05)), along, (0.05, 0.05), h.low + z - 0.62, h.low + z,
                trim, bottom=True)  # fmt: skip
        line = [(over - 0.1, z - 0.58), (0.1, z - 0.1), (0.2, z - 0.1), (over - 0.1, z - 0.44)]
        side = (b[0] - a[0], b[1] - a[1])
        shift = 0.04 / length
        for d, way in ((-shift, (-side[0], -side[1])), (shift, side)):
            facing(h, [(*spot(t + d, o), w) for o, w in line], trim, way)
        for (o, w), (q, v), way, up in ((line[0], line[1], away, -1), (line[2], line[3], away, 1)):
            sign = 1 if up < 0 else -1
            plank = [(t - shift, o, w), (t + shift, o, w), (t + shift, q, v), (t - shift, q, v)]
            facing(h, [(*spot(e, f), g) for e, f, g in plank], trim,
                   (sign * way[0], sign * way[1]), up)  # fmt: skip


def arched(a, b, foot, high, n=8):
    """The outline of a round roof from `a` to `b`: a piece of an ellipse, `high` over its feet."""
    mid, half = (a + b) / 2, (b - a) / 2
    return [(mid - half * math.cos(math.pi * k / n), foot + high * math.sin(math.pi * k / n))
            for k in range(n + 1)]  # fmt: skip


def over_dormer(h, s, line, near, far):
    """The roof of a dormer: the outline `line` [(t, z)] from the left to the right, seen from
    outside, drawn from its front `near` to `far` in the roof, with a board at its front."""
    axis, sign, trim = (0 if s in "sn" else 1), h.sign(s), h.mats["trim"]
    spot = lambda t, q, z: (*((sign * t, q) if axis == 0 else (q, sign * t)), z)  # noqa: E731
    for (t, z), (u, w) in zip(line, line[1:], strict=False):
        top = [spot(t, near, z), spot(u, near, w), spot(u, far, w), spot(t, far, z)]
        facing(h, top, h.mats["roof"], (0, 0), 1)
        low = [(x, y, k - 0.1) for x, y, k in top]
        facing(h, low, trim, (0, 0), -1)
        facing(h, [top[0], top[1], low[1], low[0]], trim, OUT[s])
    for (t, z), way in ((line[0], -sign), (line[-1], sign)):
        ends = [spot(t, near, z), spot(t, far, z), spot(t, far, z - 0.1), spot(t, near, z - 0.1)]
        facing(h, ends, trim, (way, 0) if axis == 0 else (0, way))


def lantern(h, q, window):
    """A small house with windows on the ridge: `at` along the ridge (from the left or, where the
    ridge runs away from the street, from the front), `wide`, `high`, `roof` pyramid, dome or flat,
    `windows` in each side, `vane`."""
    p, wide, high = h.main, q.get("wide", 1.6), q.get("high", 1.5)
    level = p.kind in ("hip", "flat", "mansard")
    x_way = p.x1 - p.x0 >= p.y1 - p.y0 if level else p.kind[-1] in "xwe"
    lo, hi = (p.x0, p.x1) if x_way else (p.y0, p.y1)
    along = (h.head in "sn") == x_way
    flip = h.head in "nw" if along else h.head in "ne"
    t = 1 - q.get("at", 0.5) if flip else q.get("at", 0.5)
    c = lo + (hi - lo) * t
    x, y = (c, (p.y0 + p.y1) / 2) if x_way else ((p.x0 + p.x1) / 2, c)
    k = wide / 2
    ring = [(x - k, y - k), (x + k, y - k), (x + k, y + k), (x - k, y + k)]
    foot, top = min(p.z(*e) for e in ring) - 0.1, p.top() + high
    for a, b in zip(ring, [*ring[1:], ring[0]], strict=True):
        w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats)
        w.flat(0, w.len, h.low + foot, h.low + top, "wall")
        n = q.get("windows", 1)
        for i in range(n):
            each = min(0.9, wide / n - 0.35)
            if each > 0.25 and high > 0.8:
                window(w, wide * (i + 0.5) / n, h.low + p.top() + 0.2, each, high - 0.5, h.look,
                       q.get("kind", "sash"))  # fmt: skip
    eave = k + 0.18
    h.m.box(h.xy(x, y), h.u, (eave, eave), h.low + top - 0.02, h.low + top + 0.1, h.mats["trim"],
            bottom=True)  # fmt: skip
    peak = q.get("peak", {"dome": wide * 0.5}.get(q.get("roof"), wide * 0.45))
    rows = {"pyramid": [(1.0, 0.0), (0.0, 1.0)], "flat": [],
            "dome": [*((math.cos(a), math.sin(a)) for a in (0, 0.4, 0.8, 1.2)),
                     (0.0, 1.0)]}  # fmt: skip
    rows = rows[q.get("roof", "pyramid")]
    square = [(-eave, -eave), (eave, -eave), (eave, eave), (-eave, eave)]
    for (r0, z0), (r1, z1) in zip(rows, rows[1:], strict=False):
        for (ax, ay), (bx, by) in zip(square, [*square[1:], square[0]], strict=True):
            face = [(x + ax * r0, y + ay * r0, top + 0.1 + peak * z0),
                    (x + bx * r0, y + by * r0, top + 0.1 + peak * z0),
                    (x + bx * r1, y + by * r1, top + 0.1 + peak * z1)]  # fmt: skip
            face += [(x + ax * r1, y + ay * r1, top + 0.1 + peak * z1)] if r1 else []
            h.m.poly([h.pt(*e) for e in face], h.mats["roof"])
    if q.get("vane"):
        z = h.low + top + 0.1 + (peak if rows else 0)
        h.m.box(h.xy(x, y), h.u, (0.02, 0.02), z - 0.05, z + 0.8, h.mats["iron"])
        h.m.box(h.xy(x, y), h.u, (0.3, 0.015), z + 0.55, z + 0.63, h.mats["iron"], bottom=True)


def skylight(h, q):
    """A window in the slope over a side: `at`, `up` metres in from the eaves to its lower edge,
    `wide`, `high` along the slope."""
    s = h.side_named(q.get("side", "front"))
    lo, hi = h.extent[s]
    t = lo + (hi - lo) * q.get("at", 0.5)
    p, sign = h.owner(s, t, 1), h.sign(s)
    edge, way, run = h.face_of(p, s), 1 if s in "sw" else -1, q.get("up", 1.8)
    flat = lambda e, r: (sign * e, edge + way * r) if s in "sn" else (edge + way * r, sign * e)  # noqa: E731
    (x, y), d = flat(t, run + 0.05), 0.02  # the plane of the roof there, also over a gable's side
    base, dx, dy = p.z(x, y), p.z(x + d, y) - p.z(x - d, y), p.z(x, y + d) - p.z(x, y - d)
    dx, dy = dx / (2 * d), dy / (2 * d)
    slope = way * (dy if s in "sn" else dx)
    far, half = run + q.get("high", 1.1) / math.hypot(1, slope), q.get("wide", 0.75) / 2

    def spot(e, r, z):
        u, v = flat(e, r)
        return u, v, base + dx * (u - x) + dy * (v - y) + z

    ring = [(t - half, run), (t + half, run), (t + half, far), (t - half, far)]
    top = [spot(e, r, 0.1) for e, r in ring]
    facing(h, top, h.mats["frame"], (0, 0), 1)
    k = 0.07
    inner = [(t - half + k, run + k), (t + half - k, run + k), (t + half - k, far - k),
             (t - half + k, far - k)]  # fmt: skip
    facing(h, [spot(e, r, 0.112) for e, r in inner], h.mats["glass"], (0, 0), 1)
    low = [spot(e, r, -0.02) for e, r in ring]
    mid = [sum(c[i] for c in top) / 4 for i in (0, 1)]
    for i in range(4):
        j = (i + 1) % 4
        out = ((top[i][0] + top[j][0]) / 2 - mid[0], (top[i][1] + top[j][1]) / 2 - mid[1])
        facing(h, [low[i], low[j], top[j], top[i]], h.mats["frame"], out)


def stack(q, name, on, low, levels, top, detail):
    """A chimney or a stair box on a flat roof: `at` a share of the side, its middle `back` metres
    in from that wall, `wide`, `deep` and `high` over the roof, `wall` [kind, colour], `pots`."""
    spot = on(name, q.get("at", 0.5), 1)
    if not spot:
        return
    w, s = spot
    c, wall = w.at(s, 0, -q.get("back", 3.0))[:2], material(*q.get("wall", ("brick", "#7f4a3c")))
    half, z = (q.get("wide", 0.9) / 2, q.get("deep", 0.6) / 2), top + q.get("high", 1.5)
    w.m.box(c, w.u, half, top - 1.6, z, wall)  # the roof lies under the parapet
    if detail < 2 or half[0] > 1:  # a stair box has no courses and no pots
        return
    n = q.get("pots", 0)
    with w.m.nearby():
        w.m.box(c, w.u, (half[0] + 0.05, half[1] + 0.05), z - 0.3, z - 0.1, wall, bottom=True)
        for k in range(n):
            d = (k - (n - 1) / 2) * 2 * half[0] / n
            at = (c[0] + w.u[0] * d, c[1] + w.u[1] * d)
            w.m.box(at, w.u, (0.11, 0.11), z - 0.02, z + 0.24, paint("#9c6a50"))


def flue(q, name, on, low, levels, top, detail):
    """A metal pipe up the outside of a wall: `at` a share of the side, `from` and `to` metres over
    the ground floor, `wide`, `color`, with a hat."""
    spot = on(name, q.get("at", 0.5), 1)
    if not spot:
        return
    w, s = spot
    half, out = q.get("wide", 0.2) / 2, q.get("out", 0.4)
    c, mat = w.at(s, 0, out + half)[:2], paint(q.get("color", "#d9d9d6"), "metal")
    foot, head = low + q.get("from", 0.6), low + q["to"] if "to" in q else top + 1.4
    w.m.box(c, w.u, (half, half), foot, head, mat, bottom=True)
    w.m.box(c, w.u, (half + 0.06, half + 0.06), head, head + 0.1, mat, bottom=True)
    w.slab(s - half, s + half, foot, foot + 2 * half, out + 0.01, "trim")  # its elbow
