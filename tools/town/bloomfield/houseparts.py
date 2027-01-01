"""Parts of the college's wooden houses that are built by hand: walls with cased windows and
shutters, hipped and gabled roofs with their soffits, hipped dormers, porches with columns or posts,
balustrades and wooden steps. Places are in a quad.Frame (e along the house, n across)."""

import copy
import math
from types import SimpleNamespace

import windows
from facade import Wall
from forms import column
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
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


def win(s, wide, z0, z1, panes=(1, 2), pair=False, rise=0.0, shut=""):
    """A window for clad(): `s` its middle along the wall; `rise`: how high its arched head is;
    `shut`: the sides with an open shutter, "l", "r" or "lr"."""
    return SimpleNamespace(
        s=s, wide=wide, z0=z0, z1=z1, panes=panes, pair=pair, rise=rise, shut=shut
    )


def clad(f, a, b, mats, fields, wins=(), top=None, skin=None, wide=0.1, leaf=0.45):
    """A wall from a to b with its windows. `fields`: [(z0, z1, material)], from below; `top`: the
    points of a gable over it [(s, z)], from right to left; `skin`: {material: what draws a field
    of it (wall, shape)}; `wide`: the casing; `leaf`: how wide a shutter is."""
    w = wall(f, a, b, mats)
    holes = unary_union([box(q.s - q.wide / 2, q.z0, q.s + q.wide / 2, q.z1) for q in wins])
    for z0, z1, mat in fields:
        shape = box(0, z0, w.len, z1)
        if top and z1 == fields[-1][1]:
            shape = unary_union([shape, Polygon([(0, z1), (w.len, z1), *top])])
        shape = shape.difference(holes)
        for part in getattr(shape, "geoms", [shape]):
            if skin and mat in skin:
                skin[mat](w, part)
                continue
            for t in cdt(part):
                w.m.poly([w.at(*p) for p in t], w.mats[mat])
    for q in wins:
        if q.rise:
            arched(w, q.s, q.wide, q.z0, q.z1, q.rise, q.panes)
        else:
            cased(w, (q.s - q.wide / 2, q.s + q.wide / 2, q.z0, q.z1), q.panes, q.pair, wide)
        for side in q.shut:
            s = (
                q.s - q.wide / 2 - wide - 0.03 - leaf
                if side == "l"
                else q.s + q.wide / 2 + wide + 0.03
            )
            shutter(w, s, leaf, q.z0 - 0.05, q.z1 + q.rise * 0.7 + 0.05)
    return w


def shutter(w, a, wide, z0, z1):
    """One shutter open on the wall, with two fields of slats."""
    w.slab(a, a + wide, z0, z1, 0.06, "shutter")
    half = (z1 - z0) / 2
    for k in (0, 1):
        n = round((half - 0.12) / 0.09)
        for j in range(n):
            z = z0 + k * half + 0.07 + j * 0.09
            w.flat(a + 0.06, a + wide - 0.06, z, z + 0.035, "slat", 0.065)


def pitch(f, low, high, n0, n1, roof, trim, thick=0.2):
    """One slope of a roof, its ridge along n: from the eave `low` (e, z) to `high` (e, z)."""
    (e0, z0), (e1, z1) = low, high
    top = [(e0, n0, z0), (e1, n0, z1), (e1, n1, z1), (e0, n1, z0)]
    under = [(e, n, z - thick) for e, n, z in top]
    side = -1 if e1 > e0 else 1
    f.face(top, roof, (0, 0, 1))
    f.face(under, trim, (0, 0, -1))
    f.face([under[0], under[3], top[3], top[0]], trim, (side, 0, 0))
    f.face([under[0], under[1], top[1], top[0]], trim, (0, -1, 0))
    f.face([under[3], under[2], top[2], top[3]], trim, (0, 1, 0))


def porch(f, area, floor, eave, posts, mats, ground, steps, rise=0.55, out=0.35, half=0.08,
          cap=True, ends=True, rail=True, skirt="lattice", brackets=None,
          columns=False, piers=None):  # fmt: skip
    """A front porch before the wall at e = `area[1]`. `area`: (front, wall, n0, n1); `posts`: their
    places along n in the front row; `steps`: (n0, n1). Keys of `mats`: post, rail, white, floor,
    roof, trim, pier, dark. `ends`: rails at the ends, or (right, left); `columns`: round posts;
    `piers`: (half their width, top) of brick under the posts; `steps` may be None."""
    e0, e1, n0, n1 = area
    post, white, trim = mats["post"], mats["white"], mats["trim"]
    low = min(ground(*f.at(e0, n0)), ground(*f.at(e0, n1))) - 0.3
    f.solid(e0, e1, n0, n1, floor - 0.12, floor, mats["floor"], True)
    f.solid(e0 + 0.04, e1, n0 + 0.04, n1 - 0.04, floor - 0.34, floor - 0.12, white, True)
    f.solid(e0 + 0.12, e1, n0 + 0.12, n1 - 0.12, low, floor - 0.3, mats["dark"])
    f.solid(e1 - 0.03, e1, n0 + 0.01, n1 - 0.01, low, floor - 0.12, mats["pier"])
    if skirt == "lattice":
        lattice(
            f, (e0 + 0.08, n1 - 0.08), (e0 + 0.08, n0 + 0.08), low + 0.3, floor - 0.34, white, steps
        )
        lattice(f, (e1, n1 - 0.08), (e0 + 0.08, n1 - 0.08), low + 0.3, floor - 0.34, white)
        lattice(f, (e0 + 0.08, n0 + 0.08), (e1, n0 + 0.08), low + 0.3, floor - 0.34, white)
    elif skirt:
        f.solid(e0 + 0.06, e1, n0 + 0.06, n1 - 0.06, low, floor - 0.32, mats["pier"])
    row = [(e0 + half + 0.04, n) for n in posts]
    for e, n in row:
        f.solid(e - 0.2, e + 0.2, n - 0.2, n + 0.2, low, floor - 0.3, mats["pier"])
        base = piers[1] if piers else floor
        if piers:
            f.solid(e - piers[0], e + piers[0], n - piers[0], n + piers[0], low, base, mats["pier"])
            f.solid(e - piers[0] - 0.04, e + piers[0] + 0.04, n - piers[0] - 0.04,
                    n + piers[0] + 0.04, base, base + 0.07, trim, True)  # fmt: skip
        if columns:
            pillar(f, (e, n), half, base, eave - 0.3, post)
        else:
            f.solid(e - half, e + half, n - half, n + half, base, eave - 0.1, post)
        if cap and not columns:
            f.solid(
                e - half * 1.5,
                e + half * 1.5,
                n - half * 1.5,
                n + half * 1.5,
                floor,
                floor + 0.7,
                post,
            )
            for z in (eave - 0.62, eave - 0.36):
                f.solid(
                    e - half * 1.6,
                    e + half * 1.6,
                    n - half * 1.6,
                    n + half * 1.6,
                    z,
                    z + 0.08,
                    post,
                    True,
                )
        if brackets:
            for way in (-1, 1):
                rod(
                    f,
                    (e, n + way * half, eave - 0.75),
                    (e, n + way * 0.45, eave - 0.3),
                    0.04,
                    brackets,
                )
            f.solid(e - 0.3, e, n - 0.05, n + 0.05, eave - 0.6, eave - 0.2, brackets, True)
    # the beam on the posts, the ceiling, the roof
    first, last, line = min(posts), max(posts), row[0][0]
    f.solid(
        line - 0.07, line + 0.07, first - 0.07, last + 0.07, eave - 0.32, eave - 0.1, white, True
    )
    for n in (first, last):
        f.solid(line, e1, n - 0.07, n + 0.07, eave - 0.32, eave - 0.1, white, True)
    a, c, d = e0 - out, n0 - out, n1 + out
    f.solid(a, e1, c, d, eave - 0.16, eave, trim, True)
    run = min(e1 - a, (d - c) / 2 - 0.1)
    t0, t1 = (e1, c + run, eave + rise), (e1, d - run, eave + rise)
    f.face([(a, c, eave), (a, d, eave), t1, t0], mats["roof"], (-1, 0, 1))
    f.face([(a, c, eave), (e1, c, eave), t0], mats["roof"], (0, -1, 1))
    f.face([(a, d, eave), (e1, d, eave), t1], mats["roof"], (0, 1, 1))
    both = ends if isinstance(ends, tuple) else (ends, ends)
    if rail:
        for p, q in zip(sorted(posts), sorted(posts)[1:], strict=False):
            if steps and p < sum(steps) / 2 < q:  # beside the steps
                for u, v in ((p, steps[0]), (steps[1], q)):
                    if v - u > 0.3:
                        balustrade(
                            f, (line, u + half), (line, v), floor, floor, mats["rail"], white, 0.14
                        )
            else:
                balustrade(
                    f, (line, p + half), (line, q - half), floor, floor, mats["rail"], white, 0.14
                )
        if any(both):
            for n in [k for k, on in zip((first, last), both, strict=True) if on]:
                balustrade(f, (line + half, n), (e1, n), floor, floor, mats["rail"], white, 0.14)
    if steps:
        stairs(f, (e0, *steps), floor, ground, mats)


def stairs(f, place, floor, ground, mats, rails=True, tread=0.3):
    """Steps (`step`, or white wood) down to the street from the porch's edge (e, n0, n1)."""
    e0, n0, n1 = place
    foot, step = ground(*f.at(e0 - 1.6, (n0 + n1) / 2)), mats.get("step", mats["white"])
    count = max(2, round((floor - foot) / 0.175))
    rise = (floor - foot) / count
    for k in range(1, count):
        e = e0 - tread * (k - 1)
        f.solid(e - tread, e, n0, n1, foot - 0.3, floor - k * rise - 0.04, step)
        top = floor - k * rise
        f.solid(e - tread - 0.03, e, n0 - 0.02, n1 + 0.02, top - 0.04, top, mats["floor"], True)
    if rails:
        end = e0 - tread * (count - 1) + 0.1
        for n in (n0 + 0.06, n1 - 0.06):
            balustrade(
                f, (e0 + 0.05, n), (end, n), floor, foot + rise, mats["rail"], mats["white"], 0.14
            )
            for e, z in ((e0 + 0.08, floor), (end - 0.05, foot)):
                newel(f, (e, n), z, 1.05 if z == floor else 1.2, mats["white"], 0.075)


def lattice(f, a, b, z0, z1, mat, gap=None):
    """Crossed laths before the dark under a porch."""
    w = wall(f, a, b, {"lath": mat})
    n = max(2, round(w.len / 0.17))
    free = lambda s: not gap or not gap[0] < a[1] - s < gap[1]  # noqa: E731
    for k in range(n + 1):
        s = min(w.len - 0.03, k * w.len / n)
        if free(s):
            w.flat(s, s + 0.045, z0, z1, "lath", 0.012)
    for z in (z0, *(z0 + (z1 - z0) * k / 4 for k in (1, 2, 3))):
        w.flat(0, w.len, z, z + 0.045, "lath", 0.006)


def barrel(f, e0, e1, mid, half, z, rise, roof, trim, thick=0.26, n=14):
    """A low round roof from its front at e0 back to e1 over `mid` +- `half` along n. Returns the
    height of its underside at a place along n."""
    r = (half**2 + rise**2) / (2 * rise)
    up = lambda q: z + math.sqrt(r * r - (q - mid) ** 2) - (r - rise)  # noqa: E731
    spots = [mid - half + 2 * half * k / n for k in range(n + 1)]
    for a, b in zip(spots, spots[1:], strict=False):
        f.face(
            [(e0, a, up(a)), (e1, a, up(a)), (e1, b, up(b)), (e0, b, up(b))], roof, (0, a - mid, 9)
        )
        f.face([(e0, a, up(a) - thick), (e1, a, up(a) - thick), (e1, b, up(b) - thick),
                (e0, b, up(b) - thick)], trim, (0, 0, -1))  # fmt: skip
        f.face([(e0, a, up(a) - thick), (e0, b, up(b) - thick), (e0, b, up(b)), (e0, a, up(a))],
               trim, (-1, 0, 0))  # fmt: skip
    return lambda q: up(q) - thick


def turned(f, quarters):
    """The same house seen from another side: a frame with the same corner, `quarters` turns to the
    left. One turn: (e, n) there is (-n, e) here."""
    out = copy.copy(f)
    for _ in range(quarters % 4):
        out.E, out.N = out.N, (-out.E[0], -out.E[1])
    return out


def peaked(f, front, back, sides, z, mats, wins=(), wall="wall", out=0.3, over=0.3, skin=None):
    """A gabled dormer that looks along -e: its front and back along e, its two `sides` along n,
    `z` its foot, eaves and ridge."""
    (n0, n1), (foot, head, peak) = sides, z
    top = [((n1 - n0) / 2, peak - 0.1)]
    w = clad(f, (front, n1), (front, n0), mats, [(foot, head, wall)], wins, top, skin)
    clad(f, (back, n1), (front, n1), mats, [(foot, head, wall)], skin=skin)
    clad(f, (front, n0), (back, n0), mats, [(foot, head, wall)], skin=skin)
    gabled(f, (front, back, n0, n1), out, head, peak, mats["roof"], mats["case"], "e", 0.18, over)
    return w


def scales(mat, dark, size=0.2):
    """What draws a field of round-ended shingles (skin of clad): rows of them."""

    def draw(w, shape):
        for t in cdt(shape):
            w.m.poly([w.at(*p) for p in t], dark)
        s0, z0, s1, z1 = shape.bounds
        rows = math.ceil((z1 - z0) / (size * 0.8))
        for k in range(rows):
            top = z1 - k * size * 0.8
            for j in range(math.ceil((s1 - s0) / size) + 1):
                s = s0 + (j - 0.5 * (k % 2)) * size
                pts = [(s + 0.008, top), (s + 0.008, top - size * 0.5),
                       (s + size * 0.3, top - size * 0.78), (s + size * 0.7, top - size * 0.78),
                       (s + size - 0.008, top - size * 0.5),
                       (s + size - 0.008, top)]  # fmt: skip
                if shape.contains(Polygon(pts)):
                    w.m.poly([w.at(x, z, 0.012) for x, z in pts], mat)

    return draw


def bay(f, ring, fields, mats, wins, roof=None):
    """Walls along `ring` (e, n) from left to right; `wins`: one list for each wall; `roof`: the
    height of a flat lid over it."""
    for a, b, q in zip(ring, ring[1:], wins, strict=False):
        w = clad(f, a, b, mats, fields, q, wide=0.08)
        for s in (0, w.len - 0.07):
            w.slab(s, s + 0.07, fields[0][0], fields[-1][1], 0.03, "case")
    if roof:
        f.face([(*p, roof) for p in ring], mats["roof"])
        f.face([(*p, fields[0][0]) for p in ring], mats["case"], (0, 0, -1))


def coat(w, s0, s1, z0, z1, holes, mat, out=0.015):
    """Paint or other cladding on a part of a wall that stands, round its windows `holes`
    [(from, to, low, high)]: one strip after another from the foot up."""
    levels = sorted({z0, z1, *(z for q in holes for z in q[2:] if z0 < z < z1)})
    for low, high in zip(levels, levels[1:], strict=False):
        s = s0
        for a, b, *_ in sorted(q for q in holes if q[2] < high - 1e-3 and q[3] > low + 1e-3):
            if s < a:
                w.flat(s, min(a, s1), low, high, mat, out)
            s = max(s, b)
        w.flat(s, s1, low, high, mat, out)
