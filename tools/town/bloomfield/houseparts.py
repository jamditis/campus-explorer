"""Parts of the college's wooden houses that are built by hand: walls with cased windows and
shutters, hipped and gabled roofs with their soffits, hipped dormers, porches with columns or posts,
balustrades and wooden steps. Places are in a quad.Frame (e along the house, n across)."""

import math

import windows
from facade import Wall
from forms import column
from shapely.geometry import Polygon, box
from shapes import cdt


def wall(f, a, b, mats):
    """A wall from a to b (its outside to the right) in the materials of windows.py and `mats`."""
    return Wall(f.m, f.at(*a), f.at(*b), {**windows.MATS, **mats})


def cased(w, hole, panes=(1, 2), pair=False, wide=0.12, sill=True, cap=True):
    """A window in boards; the wall leaves its hole. `pair`: two sashes side by side."""
    s0, s1, z0, z1 = hole
    windows.reveal(w, s0, s1, z0, z1, 0.08, "case")
    w.flat(s0, s1, z0, z1, "glass", -0.08)
    halves = [(s0, (s0 + s1) / 2 - 0.04), ((s0 + s1) / 2 + 0.04, s1)] if pair else [(s0, s1)]
    for a, b in halves:
        windows.frame(w, a, b, z0, z1, -0.05, 0.055, *panes, "sash", 0.035)
    if pair:
        w.flat(halves[0][1], halves[1][0], z0, z1, "case", -0.03)
    for a, b, c, d in ((s0 - wide, s0, z0, z1), (s1, s1 + wide, z0, z1)):
        w.flat(a, b, c, d, "case", 0.025)
    if cap:
        w.slab(s0 - wide - 0.03, s1 + wide + 0.03, z1, z1 + wide + 0.03, 0.05, "case")
    if sill:
        w.slab(s0 - wide - 0.03, s1 + wide + 0.03, z0 - 0.07, z0, 0.07, "case")


def shutters(w, hole, wide=0.45, gap=0.13):
    """Slatted shutters open on the wall, on both sides of a window."""
    s0, s1, z0, z1 = hole
    for a in (s0 - gap - wide, s1 + gap):
        w.slab(a, a + wide, z0 - 0.05, z1 + 0.05, 0.06, "shutter")
        half = (z1 - z0) / 2
        for k in (0, 1):  # two fields of slats
            foot = z0 + 0.02 + k * half
            n = round((half - 0.12) / 0.09)
            for j in range(n):
                z = foot + 0.06 + j * 0.09
                w.flat(a + 0.06, a + wide - 0.06, z, z + 0.035, "slat", 0.065)


def pierced(w, z0, z1, holes, mat="wall"):
    s = 0.0
    for a, b, foot, head in sorted(holes):
        w.flat(s, a, z0, z1, mat)
        w.flat(a, b, z0, foot, mat)
        w.flat(a, b, head, z1, mat)
        s = b
    w.flat(s, w.len, z0, z1, mat)


def hipped(f, rect, out, z0, z1, roof, trim, thick=0.2):
    """A hipped roof over `rect` (e0, e1, n0, n1) that stands out by `out`, with its soffit."""
    e0, e1, n0, n1 = rect[0] - out, rect[1] + out, rect[2] - out, rect[3] + out
    long_n = n1 - n0 >= e1 - e0
    half = min(e1 - e0, n1 - n0) / 2
    if long_n:
        a, b = ((e0 + e1) / 2, n0 + half), ((e0 + e1) / 2, n1 - half)
    else:
        a, b = (e0 + half, (n0 + n1) / 2), (e1 - half, (n0 + n1) / 2)
    q = [(e0, n0), (e1, n0), (e1, n1), (e0, n1)]
    ends = [(a, a), (b, a), (b, b), (a, b)] if long_n else [(b, a), (b, b), (a, b), (a, a)]
    for i in range(4):
        p, r = q[i], q[(i + 1) % 4]
        up, back = ends[i]
        ring = [(*p, z0), (*r, z0), (*up, z1)]
        if up != back:
            ring.append((*back, z1))
        f.m.poly([(*f.at(x, y), z) for x, y, z in ring], roof)
        f.m.poly([(*f.at(*p), z0 - thick), (*f.at(*r), z0 - thick), (*f.at(*r), z0),
                  (*f.at(*p), z0)], trim)  # fmt: skip
    f.m.poly([(*f.at(*p), z0 - thick) for p in q[::-1]], trim)


def gabled(f, rect, out, z0, z1, roof, trim, along="e", thick=0.2, over=None):
    """Two slopes over `rect`, the ridge along `along`; `out`: past the eaves, `over`: past the
    gables."""
    over = out if over is None else over
    e0, e1, n0, n1 = rect
    span = (n0, n1) if along == "e" else (e0, e1)
    run = (e0 - over, e1 + over) if along == "e" else (n0 - over, n1 + over)
    mid, half = sum(span) / 2, (span[1] - span[0]) / 2
    drop = (z1 - z0) * out / half
    put = (lambda s, t: f.at(s, t)) if along == "e" else (lambda s, t: f.at(t, s))
    for way in (-1, 1):
        t = mid + way * (half + out)
        foot = z0 - drop
        ring = [(run[0], t, foot), (run[1], t, foot), (run[1], mid, z1), (run[0], mid, z1)]
        up = [(*put(s, q), z) for s, q, z in ring]
        turn = 1 if (way < 0) == (along == "e") else -1
        f.m.poly(up[::turn], roof)
        f.m.poly([(x, y, z - thick) for x, y, z in up[::-turn]], trim)
        a, b = up[0], up[1]
        edge = [(a[0], a[1], a[2] - thick), (b[0], b[1], b[2] - thick), b, a]
        f.m.poly(edge[::turn], trim)
        for s, first in ((run[0], True), (run[1], False)):  # the boards on the gable
            board = [(*put(s, t), z0 - drop - thick), (*put(s, mid), z1 - thick),
                     (*put(s, mid), z1), (*put(s, t), z0 - drop)]  # fmt: skip
            f.m.poly(board[:: -turn if first else turn], trim)


def dormer(f, front, wide, z0, z1, peak, back, way, mats, panes=3, high=None):
    """A dormer with a hipped roof. `front`: its front's middle (e, n); `way`: the unit vector out;
    `back`: how far it reaches into the roof."""
    (e, n), (we, wn) = front, way
    across = (-wn, we)  # to the left when one looks out
    half = wide / 2
    left = (e + across[0] * half, n + across[1] * half)
    right = (e - across[0] * half, n - across[1] * half)
    deep = lambda p: (p[0] - we * back, p[1] - wn * back)  # noqa: E731
    w = wall(f, right, left, mats)
    foot, head = z0 + 0.35, high or z1 - 0.18
    pane = (wide - 0.4) / panes
    holes = [(0.2 + k * pane + 0.07, 0.2 + (k + 1) * pane - 0.07, foot, head)
             for k in range(panes)]  # fmt: skip
    pierced(w, z0, z1, holes)
    for h in holes:
        cased(w, h, (1, 2), wide=0.06, sill=False)
    for a, b in ((left, deep(left)), (deep(right), right)):
        wall(f, a, b, mats).flat(0, back, z0, z1, "wall")
    es, ns = zip(left, right, deep(left), deep(right), strict=True)
    rect = (min(es), max(es), min(ns), max(ns))
    hipped(f, rect, 0.42, z1, peak, mats["roof"], mats["case"], 0.14)


def balustrade(f, a, b, z0, z1, rail, white, step=0.16, high=0.85):
    """Turned balusters between two rails from a (floor z0) to b (floor z1)."""
    d = math.dist(a, b)
    u = ((b[0] - a[0]) / d, (b[1] - a[1]) / d)
    v = (-u[1], u[0])
    at = lambda s, t: (a[0] + u[0] * s + v[0] * t, a[1] + u[1] * s + v[1] * t)  # noqa: E731
    z = lambda s: z0 + (z1 - z0) * s / d  # noqa: E731

    def bar(low, tall, half, mat):
        c = [(at(0, -half), 0), (at(d, -half), d), (at(d, half), d), (at(0, half), 0)]
        for ring in ([(p, z(s) + low + tall) for p, s in c], [(p, z(s) + low) for p, s in c[::-1]]):
            f.m.poly([(*f.at(*p), h) for p, h in ring], mat)
        for (p, s), (q, t) in ((c[0], c[1]), (c[2], c[3])):
            p, q = f.at(*p), f.at(*q)
            f.m.poly([(*p, z(s) + low), (*q, z(t) + low), (*q, z(t) + low + tall),
                      (*p, z(s) + low + tall)], mat)  # fmt: skip
        for (p, s), (q, _) in ((c[3], c[0]), (c[1], c[2])):
            p, q = f.at(*p), f.at(*q)
            f.m.poly([(*p, z(s) + low), (*q, z(s) + low), (*q, z(s) + low + tall),
                      (*p, z(s) + low + tall)], mat)  # fmt: skip

    bar(high - 0.07, 0.07, 0.05, rail)
    bar(0.1, 0.06, 0.03, white)
    n = max(1, round(d / step))
    turn = f.at(*u)
    zero = f.at(0, 0)
    ux = (turn[0] - zero[0], turn[1] - zero[1])
    for k in range(n):
        s = d * (k + 0.5) / n
        c, half = f.at(*at(s, 0)), (0.026, 0.026)
        f.m.box(c, ux, half, z(s) + 0.13, z(s) + high - 0.05, white, top=False)


def newel(f, p, z, high, mat, half=0.07):
    """A post with a ball."""
    c = f.at(*p)
    f.m.box(c, f.E, (half, half), z, z + high, mat)
    f.m.box(c, f.E, (half * 0.8, half * 0.8), z + high, z + high + 0.12, mat)


def pillar(f, p, r, z0, z1, mat):
    """A round column on a square foot under a square cap."""
    c = f.at(*p)
    f.m.box(c, f.E, (r * 1.4, r * 1.4), z0, z0 + 0.08, mat)
    column(f.m, c, r, z0 + 0.08, z1 - 0.08, mat, 14)
    f.m.box(c, f.E, (r * 1.45, r * 1.45), z1 - 0.08, z1, mat, True)


def gable(f, a, b, z0, z1, mats, mat="wall", hole=None):
    """The triangle of a gable over the wall from a to b; `hole`: its window (s0, s1, z0, z1)."""
    w = wall(f, a, b, mats)
    shape = Polygon([(0, z0), (w.len, z0), (w.len / 2, z1)])
    if hole:
        shape = shape.difference(box(hole[0], hole[2], hole[1], hole[3]))
    for t in cdt(shape):
        f.m.poly([w.at(*p) for p in t], w.mats[mat])
    return w


def arched(w, mid, wide, z0, z1, rise, panes=(1, 2)):
    """A cased window under a low arch: its head is a fan on the wall. The hole ends at z1."""
    hole = (mid - wide / 2, mid + wide / 2, z0, z1)
    cased(w, hole, panes, cap=False)
    turns = [math.pi * k / 10 for k in range(11)]
    for r, up, out, mat in ((wide / 2 + 0.12, rise + 0.12, 0.052, "case"),
                            (wide / 2, rise, 0.056, "glass")):  # fmt: skip
        fan = [w.at(mid + r * math.cos(t), z1 + 0.04 + up * math.sin(t), out) for t in turns]
        w.m.poly(fan, w.mats[mat])


def rod(f, p, q, half, mat):
    """A square bar with its ends between two places (e, n, z); it must not stand upright."""
    a, b = (*f.at(*p[:2]), p[2]), (*f.at(*q[:2]), q[2])
    d = [b[i] - a[i] for i in range(3)]
    k, h = math.hypot(*d), math.hypot(d[0], d[1])
    side = (-d[1] / h * half, d[0] / h * half, 0.0)
    up = (-d[2] * d[0] / h / k * half, -d[2] * d[1] / h / k * half, h / k * half)
    turn = [(1, -1), (1, 1), (-1, 1), (-1, -1)]
    ends = [[tuple(c[i] + s * side[i] + t * up[i] for i in range(3)) for s, t in turn]
            for c in (a, b)]  # fmt: skip
    for i in range(4):
        j = (i + 1) % 4
        f.m.poly([ends[0][j], ends[1][j], ends[1][i], ends[0][i]], mat)
    f.m.poly(ends[0], mat)
    f.m.poly(ends[1][::-1], mat)
