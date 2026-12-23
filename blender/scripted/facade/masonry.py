"""Walls with arches and windows as closed faces that look out. Pure: a face is a ring of (s, u, z),
anticlockwise as seen from outside."""

import math

from .lines import steps

ARCH = 28  # parts of a half circle


def arch(a0, a1, crown, foot=None):
    """A round-headed opening between a0 and a1 whose half circle ends at `crown`."""
    return {"a": (a0, a1), "crown": crown, "spring": crown - (a1 - a0) / 2, "foot": foot}


def flat(a0, a1, head, foot=None):
    """An opening with a level head."""
    return {"a": (a0, a1), "spring": head, "foot": foot}


def _curve(o, most):
    """The underside over an opening from left to right: [(a, z), ...]."""
    (a0, a1), r = o["a"], (o["a"][1] - o["a"][0]) / 2
    if "crown" not in o:
        return [(a, o["spring"]) for a in steps(a0, a1, most)]
    turn = [math.pi * i / ARCH for i in range(ARCH + 1)]
    return [(a0 + r - r * math.cos(t), o["spring"] + r * math.sin(t)) for t in turn]


def wall(
    line, a, z, thick, openings=(), most=0.4, skew=(0.0, 0.0), caps=(True, True), joints=(),
    rounds=None,
):  # fmt: skip
    """A wall along `line` between the two values of `a` and of `z`.

    `skew` moves the back's two ends along the wall, for a corner that is not square. `caps` says
    which ends are closed. The back stays open between each pair in `joints`, where another wall
    stands against it with an open end of the same shape: the two are then one closed shell. The
    undersides of arches go to the list `rounds` when there is one, to be shaded as curves.
    """
    (a0, a1), (z0, z1), faces = a, z, []
    ends = {a0: skew[0], a1: skew[1]}

    def p(x, d, h):
        return (*line.at(x + (ends.get(x, 0.0) if d else 0.0), d), h)

    def joined(x):
        return any(lo < x < hi for lo, hi in joints)

    def pair(ring):  # an elevation's ring, on the front and turned round on the back
        faces.append([p(x, 0, h) for x, h in ring])
        if not joined(sum(x for x, _ in ring) / len(ring)):
            faces.append([p(x, thick, h) for x, h in reversed(ring)])

    def across(x, y, h, k, up, into=faces):  # a level or sloping strip through the wall
        ring = [p(x, 0, h), p(y, 0, k), p(y, thick, k), p(x, thick, h)]
        into.append(ring if up else ring[::-1])

    def upright(x, lo, hi, right):  # a face across the wall that looks along it
        ring = [p(x, 0, lo), p(x, thick, lo), p(x, thick, hi), p(x, 0, hi)]
        faces.append(ring if right else ring[::-1])

    marks, at = {}, a0
    for o in openings:
        foot = z0 if o["foot"] is None else o["foot"]
        for x in o["a"]:
            marks[x] = sorted({h for h in (foot, o["spring"]) if h > z0})
    cuts = sorted(x for j in joints for x in j)
    for o in [*openings, None]:
        end = a1 if o is None else o["a"][0]
        stops = [at, *(c for c in cuts if at + 1e-6 < c < end - 1e-6), end]
        run = [end]
        for s, t in reversed(list(zip(stops, stops[1:], strict=False))):
            run = [*([s] if joined((s + t) / 2) else steps(s, t, most)[:-1]), *run]
        for x, y in zip(run, run[1:], strict=False):
            left, right = [(x, h) for h in marks.get(x, ())], [(y, h) for h in marks.get(y, ())]
            pair([(x, z0), (y, z0), *right, (y, z1), (x, z1), *left[::-1]])
            across(x, y, z1, z1, True)
            across(x, y, z0, z0, False)
        if o is None:
            break
        curve, foot = _curve(o, most), z0 if o["foot"] is None else o["foot"]
        under = rounds if rounds is not None and "crown" in o else faces
        for (x, h), (y, k) in zip(curve, curve[1:], strict=False):
            pair([(x, h), (y, k), (y, z1), (x, z1)])
            across(x, y, z1, z1, True)
            across(x, y, h, k, False, under)
            if foot > z0:
                pair([(x, z0), (y, z0), (y, foot), (x, foot)])
                across(x, y, z0, z0, False)
                across(x, y, foot, foot, True)
        upright(o["a"][0], foot, o["spring"], True)
        upright(o["a"][1], foot, o["spring"], False)
        at = o["a"][1]
    if caps[0]:
        upright(a0, z0, z1, False)
    if caps[1]:
        upright(a1, z0, z1, True)
    return faces


def panel(line, a, z, thick, windows, reveal, most=3.0):
    """A wall slab with windows: {"wall": faces, "glass": faces}. A window is (a0, a1, z0, z1); its
    pane closes the opening `reveal` metres behind the face, so slab and panes make one shell."""

    def cut(ends, inner):
        lines = sorted({*ends, *inner})
        spans = zip(lines, lines[1:], strict=False)
        return [v for s, t in spans for v in steps(s, t, most)[:-1]] + [lines[-1]]

    xs = cut(a, [w[i] for w in windows for i in (0, 1)])
    hs = cut(z, [w[i] for w in windows for i in (2, 3)])
    out = {"wall": [], "glass": []}

    def ring(pts):
        return [(*line.at(x, d), h) for x, d, h in pts]

    def inside(x, h):
        return any(w[0] < x < w[1] and w[2] < h < w[3] for w in windows)

    cells = [
        (x, y, h, k)
        for x, y in zip(xs, xs[1:], strict=False)
        for h, k in zip(hs, hs[1:], strict=False)
    ]
    for x, y, h, k in cells:
        pane = inside((x + y) / 2, (h + k) / 2)
        d = reveal if pane else 0.0
        out["glass" if pane else "wall"].append(ring([(x, d, h), (y, d, h), (y, d, k), (x, d, k)]))
        out["wall"].append(ring([(y, thick, h), (x, thick, h), (x, thick, k), (y, thick, k)]))
        if not pane:
            continue
        for e, look in ((x, -1), (y, 1)):  # the sides of the opening, where the wall goes on
            if not inside(e + look * 1e-4, (h + k) / 2):
                r = ring([(e, 0, h), (e, reveal, h), (e, reveal, k), (e, 0, k)])
                out["wall"].append(r if look < 0 else r[::-1])
        for e, look in ((h, -1), (k, 1)):
            if not inside((x + y) / 2, e + look * 1e-4):
                r = ring([(x, 0, e), (y, 0, e), (y, reveal, e), (x, reveal, e)])
                out["wall"].append(r if look < 0 else r[::-1])
    for x, y in zip(xs, xs[1:], strict=False):
        out["wall"].append(ring([(x, 0, z[1]), (y, 0, z[1]), (y, thick, z[1]), (x, thick, z[1])]))
        out["wall"].append(ring([(x, 0, z[0]), (x, thick, z[0]), (y, thick, z[0]), (y, 0, z[0])]))
    for h, k in zip(hs, hs[1:], strict=False):
        out["wall"].append(ring([(a[0], thick, h), (a[0], 0, h), (a[0], 0, k), (a[0], thick, k)]))
        out["wall"].append(ring([(a[1], 0, h), (a[1], thick, h), (a[1], thick, k), (a[1], 0, k)]))
    return out


def block(line, a, d, z):
    """A closed box along a wall between two values each of a, d and z."""
    (a0, a1), (d0, d1), (z0, z1) = a, d, z
    return prism([line.at(a0, d1), line.at(a0, d0), line.at(a1, d0), line.at(a1, d1)], z0, z1)


def strap(line, a, impost):
    """What holds a downspout to the impost: a flat bar that shows a little beside the pipe."""
    z, out = impost["z"][0] + 0.03, impost["out"]
    return block(line, (a - 0.1, a + 0.1), (-out - 0.03, 0.015 - out), (z, z + 0.05))


def prism(ring, z0, z1):
    """An anticlockwise ring in plan as a closed upright solid."""
    n = len(ring)
    sides = [
        [(*ring[i], z0), (*ring[(i + 1) % n], z0), (*ring[(i + 1) % n], z1), (*ring[i], z1)]
        for i in range(n)
    ]
    return [*sides, [(*p, z1) for p in ring], [(*p, z0) for p in reversed(ring)]]


def frame(line, window, d, bar, mullions=(), transoms=()):
    """A window's frame as closed bars between the two values of `d`: stiles, rails, the mullions at
    their `a` and the transoms at their `z`. The bars stop against each other, so no two share a
    face."""
    a0, a1, z0, z1 = window
    ups = [(a0, a0 + bar), *((m - bar / 2, m + bar / 2) for m in mullions), (a1 - bar, a1)]
    out = [block(line, ups[0], d, (z0, z1)), block(line, ups[-1], d, (z0, z1))]
    out += [block(line, (a0 + bar, a1 - bar), d, h) for h in ((z0, z0 + bar), (z1 - bar, z1))]
    out += [block(line, u, d, (z0 + bar, z1 - bar)) for u in ups[1:-1]]
    for left, right in zip(ups, ups[1:], strict=False):
        for t in transoms:
            out.append(block(line, (left[1], right[0]), d, (t - bar / 2, t + bar / 2)))
    return out
