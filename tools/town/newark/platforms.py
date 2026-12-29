"""The platforms of Newark Broad Street with their roofs, the covered stair to the street, the light
rail's platform before the building, and the wires. Measured as station.py says. UNVERIFIED: the
columns' spacing, all that stands on the platforms."""

import math

import letters
from facade import Wall
from shapely.geometry import LineString, Polygon, box
from shapes import edges
from stationkit import (
    CONCRETE,
    DARK,
    DECK,
    EDGE,
    GANTRIES,
    ISLAND,
    LAMP,
    ORIGIN,
    RED,
    SIGN,
    SOUTH,
    STAIR,
    STRIP,
    TURN,
    WHITE,
    gable,
    lerp,
    level,
    post,
    rail,
    xy,
)


def platforms(k, p, rail_z):
    for pts, name in ((SOUTH, "south"), (ISLAND, "island")):
        poly = Polygon(pts)
        cut = [poly.intersection(box(u, 0, u + 15, 60)) for u in range(-270, 60, 15)]
        inner = poly.buffer(-0.62, join_style="mitre")
        if name == "south":  # the yellow strip lies only at the tracks
            inner = poly.intersection(box(-300, 0, 60, EDGE - 0.62))
        for c in cut:
            if c.is_empty:
                continue
            k.sheet(DECK, c.intersection(inner), lambda u, v: level(u))
            k.sheet(STRIP, c.difference(inner), lambda u, v: level(u))
        for a, b in edges(poly):
            n = max(1, round(math.dist(a, b) / 15))
            for i in range(n):
                q = [
                    (a[0] + (b[0] - a[0]) * j / n, a[1] + (b[1] - a[1]) * j / n) for j in (i, i + 1)
                ]
                low = [
                    (p.z(*xy(*e)) - 0.4 if name == "south" and e[1] < 15.2 else level(e[0]) - 1.75)
                    for e in q
                ]
                k.face(
                    CONCRETE,
                    (*q[0], low[0]),
                    (*q[1], low[1]),
                    (*q[1], level(q[1][0])),
                    (*q[0], level(q[0][0])),
                )
    z = lambda u, v: level(u)  # noqa: E731
    rail(k, (-255, 15.25), (-57.6, 15.25), z)
    rail(k, (-255, 15.25), (-255, 18.8), z)
    rail(k, (-2.5, 15.25), (9.9, 15.25), z)
    rail(k, (9.8, 17.85), (9.8, 18.8), z)
    rail(k, (47.85, 31.2), (47.85, 34.8), z)
    # steps from each platform's end to the tracks, so that nobody stays there
    for u, v0, v1, way in (
        (9.9, 18.9, 19.6, 1),
        (-255, 18.9, 19.6, -1),
        (-163, 27.4, 29.2, -1),
    ):
        for i in range(8):
            a, b = sorted((u + way * 0.3 * i, u + way * 0.3 * (i + 1)))
            k.box(a, b, v0, v1, level(u) - 1.8, level(u) - 0.19 * (i + 1), CONCRETE)
    # their roofs
    gable(
        k,
        [
            (-105, 17.1, 1.95, 23.05, 23.5),
            (-59.4, 17.1, 1.95, 22.65, 23.05),
            (10.4, 17.15, 2.05, 22.45, 22.8),
        ],
    )
    for i in range(20):
        u = -103 + i * 5.9
        post(k, p, u, 17.1, 22.6, level(u), 0.1)
        for way in (-1, 1):
            k.bar((u, 17.1, 21.6), (u, 17.1 + way * 1.3, 22.4), 0.035, RED)
    path = [(-112, 29.8, 3.1, 23.0, 24.2), (-60, 30.4, 3.3, 22.95, 24.2),
            (-20, 30.75, 3.3, 22.85, 24.05), (31.5, 32.0, 2.4, 22.4, 23.1),
            (48, 33.0, 1.95, 22.0, 22.5)]  # fmt: skip
    gable(k, path)
    for i in range(27):
        u = -110 + i * 6.0
        v = lerp([(q[0], q[1]) for q in path], u)
        post(k, p, u, v, 22.7, level(u), 0.1)
        for way in (-1, 1):
            k.bar((u, v, 21.7), (u, v + way * 1.6, 22.7), 0.035, RED)
    with k.m.inferred():  # what stands and hangs on the platforms
        things(k, path)


def things(k, path):
    """Lamps, name boards and benches."""
    for i in range(19):  # lamps under both roofs, between the posts
        u = -100 + i * 5.9
        w = lerp([(q[0], q[1]) for q in path], u)
        for v, under in ((18.2, 22.35), (w - 1.5, 22.75), (w + 1.5, 22.75)):
            if under < 22.5 or -103 < u < 9:
                k.box(u - 0.6, u + 0.6, v - 0.09, v + 0.09, under - 0.1, under, LAMP, bottom=True)
    # the name on both platforms, benches between the posts
    for u in (-94, -70, -41, -17, 4):
        name_board(k, u, 17.1, level(u))
        name_board(k, u + 2, lerp([(q[0], q[1]) for q in path], u + 2), level(u))
        for du in (-6.2, 5.6):
            bench(k, u + du, 17.1, level(u))
            bench(k, u + du, lerp([(q[0], q[1]) for q in path], u + du), level(u))


def name_board(k, u, v, z):
    s = k.wall(u - 1.7, v, u + 1.7, v)
    t = k.wall(u + 1.7, v, u - 1.7, v)
    for w in (s, t):
        w.flat(0, 3.4, z + 2.15, z + 2.75, "wall", 0.04)
        q = Wall(k.m, w.a, w.at(3.4, 0)[:2], {"board": SIGN, "ink": WHITE})
        q.flat(0, 3.4, z + 2.15, z + 2.75, "board", 0.05)
        letters.write(q, "Newark Broad Street", 0.22, 1.7, z + 2.35, "ink", 0.06)
    for e in (-1.6, 1.6):
        k.bar((u + e, v, z + 2.75), (u + e, v, 22.6), 0.02, DARK)


def bench(k, u, v, z):
    k.box(u - 0.9, u + 0.9, v - 0.24, v + 0.24, z + 0.4, z + 0.46, DARK, bottom=True)
    for e in (-0.75, 0.75):
        k.box(u + e - 0.04, u + e + 0.04, v - 0.2, v + 0.2, z, z + 0.4, DARK, top=False)


def stair(k, p):
    """From the platform before the building down to the street, under its own roof."""
    u0, u1, v0, v1 = STAIR
    top, low = level(u0), p.z(*xy(u1, 16.5))
    n = round((top - low) / 0.168)
    rise, flat = (top - low) / n, 2.2
    tread, half = (u1 - u0 - flat) / (n - 1), n // 2
    u, line = u0, [(u0, top)]
    for i in range(n - 1):
        z = top - rise * (i + 1)
        wide = tread + (flat if i == half else 0)
        k.face(CONCRETE, (u, v0, z + rise), (u, v0, z), (u, v1, z), (u, v1, z + rise))
        k.face(DECK, (u, v0, z), (u + wide, v0, z), (u + wide, v1, z), (u, v1, z))
        u += wide
        if i in (half - 1, half):
            line.append((u, z))
    k.face(CONCRETE, (u, v0, low + rise), (u, v0, low), (u, v1, low), (u, v1, low + rise))
    line.append((u1, low))
    run = lambda q, v=0: lerp([(a, b) for a, b in line], q) + 0.12  # noqa: E731
    for v, out in ((v0, -1), (v1, 1)):  # a wall on both sides, a railing on it
        for (a, za), (b, zb) in zip(line, line[1:], strict=False):
            if b - a < 0.05:
                continue
            for vv, way in ((v, out), (v + out * 0.18, out)):
                ga, gb = p.z(*xy(a, v)) - 0.3, p.z(*xy(b, v)) - 0.3
                pts = [(a, vv, ga), (b, vv, gb), (b, vv, zb + 0.35), (a, vv, za + 0.35)]
                outside = (vv != v) == (way > 0)
                k.face(CONCRETE, *(reversed(pts) if outside else pts))
            e = [
                (a, v, za + 0.35),
                (b, v, zb + 0.35),
                (b, v + out * 0.18, zb + 0.35),
                (a, v + out * 0.18, za + 0.35),
            ]
            k.face(CONCRETE, *(reversed(e) if out > 0 else e))
            rail(k, (a, v + out * 0.09), (b, v + out * 0.09), lambda q, w: run(q) + 0.2, tall=0.85)
    mid = (v0 + v1) / 2
    gable(k, [(10.4, mid, 1.55, 22.3, 22.55), (28.9, mid, 1.55, 14.2, 14.45)])
    for i in range(6):
        u = 11.5 + 3.35 * i
        for v in (v0 - 0.09, v1 + 0.09):
            k.box(
                u - 0.05,
                u + 0.05,
                v - 0.05,
                v + 0.05,
                run(u) + 0.2,
                22.05 - (u - 10.4) * 8.1 / 18.5,
                RED,
                top=False,
            )


def light_rail(k, p):
    """The light rail's platform in the street before the front, with its flat roof."""
    pts = [(-57, -8.4), (10, -9.9), (10, -4.6), (-57, -4.6)]
    poly = Polygon(pts)
    z = lambda u, v: p.z(*xy(u, v)) + 0.3  # noqa: E731
    for u in range(-60, 15, 15):
        c = poly.intersection(box(u, -20, u + 15, 0))
        if not c.is_empty:
            k.sheet(DECK, c.intersection(box(-60, -20, 60, -5.2)), z)
            k.sheet(STRIP, c.difference(box(-60, -20, 60, -5.2)), z)
    for a, b in edges(poly):
        k.face(CONCRETE, (*a, z(*a) - 0.6), (*b, z(*b) - 0.6), (*b, z(*b)), (*a, z(*a)))
    grey = ("metal", "trim_9aa0a2", "#9aa0a2")
    zs = {-5.0: 16.85, -10.4: 15.85}
    pts = [(-29.3, -10.4), (0.2, -10.4), (0.2, -5.0), (-29.3, -5.0)]
    k.face(grey, *((u, v, zs[v]) for u, v in pts))
    k.face(grey, *((u, v, zs[v] - 0.18) for u, v in reversed(pts)))
    for (ua, va), (ub, vb) in zip(pts, [*pts[1:], pts[0]], strict=True):
        k.face(
            grey,
            (ua, va, zs[va] - 0.18),
            (ub, vb, zs[vb] - 0.18),
            (ub, vb, zs[vb]),
            (ua, va, zs[va]),
        )
    for u in (-26, -18.5, -11, -3.5):
        k.box(u - 0.09, u + 0.09, -7.6, -7.4, z(u, -7.5), 16.3, DARK, top=False)


def wires(k, p, rail_z):
    """The gantries over the tracks and a contact wire over each track."""
    for u, v0, v1 in GANTRIES:
        for v in (v0, v1):
            g = p.z(*xy(u, v)) if v < 20 else rail_z(*xy(u, v))
            k.box(u - 0.16, u + 0.16, v - 0.16, v + 0.16, min(g, 17), 29.3, DARK)
        for z in (28.2, 28.95):
            k.box(u - 0.09, u + 0.09, v0, v1, z, z + 0.12, DARK, bottom=True)
        n = round((v1 - v0) / 1.5)
        for i in range(n):
            a, b = v0 + (v1 - v0) * i / n, v0 + (v1 - v0) * (i + 1) / n
            zs = (28.3, 28.95) if i % 2 else (28.95, 28.3)
            k.bar((u, a, zs[0]), (u, b, zs[1]), 0.04, DARK)
    c, s = math.cos(TURN), math.sin(TURN)
    for line in p.d["rails"]:
        t = LineString(
            [
                (
                    (x - ORIGIN[0]) * c + (y - ORIGIN[1]) * s,
                    -(x - ORIGIN[0]) * s + (y - ORIGIN[1]) * c,
                )
                for x, y in line
            ]
        )
        t = t.intersection(box(-237, 18, 64.5, 42))
        if t.geom_type != "LineString" or t.length < 5:
            continue
        us = sorted({g[0] for g in GANTRIES})
        n = max(1, round(t.length / 12))
        pts = [t.interpolate(t.length * i / n) for i in range(n + 1)]
        for a, b in zip(pts, pts[1:], strict=False):
            for high, half in ((6.4, 0.012), (7.7, 0.012)):
                zz = []
                for q in (a, b):
                    sag = 0.0
                    if high > 7:  # the messenger hangs between the gantries
                        i = next((j for j in range(len(us) - 1) if us[j] <= q.x <= us[j + 1]), 0)
                        f = (q.x - us[i]) / (us[i + 1] - us[i])
                        sag = 3.4 * f * (1 - f)
                    zz.append(level(q.x) - 1.4 + high + (0.0 if high < 7 else 0.55 - sag))
                k.bar((a.x, a.y, zz[0]), (b.x, b.y, zz[1]), half, DARK)
