"""Newark Broad Street Station: the building with its clock tower, the platforms, their roofs, the
covered stair to the street and the wires. Measured in the USGS survey of 2023 (13 points per
m²): outlines and heights of walls, roofs, tower, platforms, stairs and gantries. Windows, stone
and colours after the National Register's description and photographs (looks.json names the
sources). UNVERIFIED: the rooms' windows on the track side, the columns' spacing, all that stands
on the platforms.

Its frame: u along the front (15.9 degrees south of east), v towards the tracks, z up (NAVD88).
"""

import math

import letters
from facade import Wall
from platforms import light_rail, platforms, stair, wires
from shapely.geometry import LineString, Polygon, box
from shapes import edges
from stationkit import (
    BELFRY,
    BRICK,
    CEILING,
    DARK,
    INK,
    LIME,
    ORIGIN,
    RED,
    SHINGLE,
    SIGN,
    SOUTH,
    TURN,
    Kit,
    gable,
    level,
    post,
    ring,
    xy,
)


def holes():
    """The outline of the walls, which the ground leaves free."""
    return ring([(-57.5, 3.6), (-46, 3.6), (-46, 3), (-8.4, 3), (-8.4, 2.2), (-2.3, 2.2),
                 (-2.3, 8.3), (-2.7, 8.3), (-2.7, 15), (-46, 15), (-46, 14),
                 (-57.5, 14)])  # fmt: skip


def raised():
    """Where the platform before the building stands on its own wall: no ground is seen there."""
    return ring(SOUTH)


def plaza():
    """The paved ground round the building."""
    return ring([(-60, -4.4), (34, -4.4), (34, 20.0), (9.9, 20.0), (9.9, 15.1), (-60, 15.1)])


def hip(k, u0, u1, v0, v1, z0, z1, mat, cuts=(), run=None, wall=None):
    """A hipped roof on its eaves, ridge along u; `cuts`: boxes (u0, u1, v0, v1) that a dormer's
    roof takes out of it. Fascia and underside with it."""
    vc = (v0 + v1) / 2
    run = run or vc - v0
    r0, r1, tall = u0 + run, u1 - run, z1 - z0
    for poly, z in (
        ([(u0, v0), (u1, v0), (r1, vc), (r0, vc)], lambda u, v: z0 + tall * (v - v0) / (vc - v0)),
        ([(u1, v1), (u0, v1), (r0, vc), (r1, vc)], lambda u, v: z0 + tall * (v1 - v) / (v1 - vc)),
        ([(u0, v1), (u0, v0), (r0, vc)], lambda u, v: z0 + tall * (u - u0) / run),
        ([(u1, v0), (u1, v1), (r1, vc)], lambda u, v: z0 + tall * (u1 - u) / run),
    ):
        p = Polygon(poly)
        for c in cuts:
            p = p.difference(box(c[0], c[2], c[1], c[3]))
        k.sheet(mat, p, z)
    eaves(k, box(u0, v0, u1, v1), z0, cuts)


def eaves(k, plan, z, cuts=()):
    for c in cuts:
        plan = plan.difference(box(c[0], c[2], c[1], c[3]))
    k.sheet(RED, plan, lambda u, v: z - 0.28, down=True)
    for a, b in edges(plan):
        k.face(RED, (*a, z - 0.28), (*b, z - 0.28), (*b, z), (*a, z))


def main_block(k, p):
    foot = lambda u, v: p.z(*xy(u, v)) - 0.4  # noqa: E731
    string = 19.0
    eave, ridge, v0, v1 = 23.75, 28.9, 1.8, 16.2
    dormers = (-36.7, -20.4)
    # the lower storey: brick on a stone base, round arches behind the low roof
    w = k.wall(-46, 3, -8.4, 3)
    z0, sill = foot(-46, 3), 12.75
    middles = [(3.2, 0.7), (6.4, 1.05), (10.6, 1.05), (14.8, 1.05), (18.8, 1.25), (23.0, 1.05),
               (27.2, 1.05), (31.2, 1.05), (34.8, 0.7)]  # fmt: skip
    arches = [(s - r, s + r) for s, r in middles]
    w.row(z0, string, [(a, b, sill, 15.4) for a, b in arches], 2, 0.3, "grid", True)
    last = 0.0
    for a, b in [*arches, (w.len, w.len)]:
        w.slab(last, a, z0, 13.6, 0.09, "base", under=False)
        last = b
    # the storey at the tracks: groups of four windows, and two large arches under the dormers
    for u0, u1 in ((-46, -40), (-33.4, -23.7), (-17.1, -8.4)):
        s = k.wall(u0, 3, u1, 3)
        mid = s.len / 2
        got = [(mid - 2.45 + 1.3 * i, mid - 1.45 + 1.3 * i, 19.75, 22.35) for i in range(4)]
        s.row(string, eave, got, 2, 0.2, "sash")
        s.slab(mid - 2.7, mid + 2.7, 22.35, 22.7, 0.07, "trim")
        s.slab(mid - 2.7, mid + 2.7, 19.5, 19.75, 0.1, "trim")
    for c in dormers:
        s = k.wall(c - 3.3, 3, c + 3.3, 3)
        s.row(string, 25.25, [(1.75, 4.85, 19.6, 24.3)], 2, 0.3, "grid", True)
        for a in (0.95, 5.05):
            s.slab(a, a + 0.6, string, 24.9, 0.18, "wall")
        s.slab(0.7, 5.9, 24.85, 25.1, 0.24, "trim")
        for u, side in ((c - 3.3, 1), (c + 3.3, -1)):
            tri = [(u, 3, 24.6), (u, 3, 25.25), (u, 3.95, 25.25)]
            k.face(BRICK["wall"], *(tri if side < 0 else reversed(tri)))
        e, r, back, meet = 25.3, 27.4, 6.85, 3.9
        k.face(SHINGLE, (c - 4.2, 1.0, e), (c + 4.2, 1.0, e), (c, 4.4, r))
        k.face(SHINGLE, (c + 4.2, 1.0, e), (c + 4.2, meet, e), (c, back, r), (c, 4.4, r))
        k.face(SHINGLE, (c - 4.2, meet, e), (c - 4.2, 1.0, e), (c, 4.4, r), (c, back, r))
        eaves(k, box(c - 4.2, 1.0, c + 4.2, 3.4), e)
    k.wall(-46, 3, -8.4, 3).slab(0, 37.6, 18.85, 19.15, 0.16, "trim")
    # the end towards Broad Street, the side at the tracks
    s = k.wall(-2.7, 8.3, -2.7, 15)
    s.row(
        foot(-2.7, 10),
        string,
        [(0.5 + 2.1 * i, 2.0 + 2.1 * i, 12.3, 15.2) for i in range(3)],
        2,
        0.3,
        "grid",
        True,
    )
    s.row(
        string,
        eave,
        [(0.7 + 2.1 * i, 1.8 + 2.1 * i, 19.75, 22.35) for i in range(3)],
        2,
        0.2,
        "sash",
    )
    s.slab(0, s.len, 18.85, 19.15, 0.16, "trim")
    s = k.wall(-2.7, 15, -46, 15)
    sash = [(1.6 + 3.3 * i, 3.0 + 3.3 * i, 19.3, 21.9) for i in range(13)]
    with k.m.inferred(lambda mat: mat[0] == "glass"):  # no source shows this side
        s.row(18.9, eave, sash, 2, 0.2, "sash")
    hip(
        k,
        -47.2,
        -1.5,
        v0,
        v1,
        eave,
        ridge,
        SHINGLE,
        [(c - 3.3, c + 3.3, 1.7, 3.0) for c in dormers],
    )
    for i in range(38):  # pairs of brackets under the eaves
        u = -46.5 + i * 1.0
        if all(abs(u - c) > 3.6 for c in dormers) and u < -9:
            k.box(u - 0.07, u + 0.07, 1.95, 3.0, 23.05, 23.47, DARK)


def wing(k, p):
    z0, eave, ridge = p.z(*xy(-52, 3)) - 0.4, 21.6, 26.1
    for a, b, n in (
        ((-57.5, 3.6), (-46, 3.6), 3),
        ((-57.5, 14), (-57.5, 3.6), 3),
        ((-46, 14), (-57.5, 14), 0),
    ):
        s = k.wall(*a, *b)
        at = [s.len * (i + 0.5) / n for i in range(n)]
        s.row(z0, 19.0, [(c - 0.75, c + 0.75, 13.5, 16.2) for c in at], 2, 0.25, "grid", True)
        s.row(19.0, eave, [(c - 0.55, c + 0.55, 19.4, 21.1) for c in at], 2, 0.2, "sash")
        s.slab(0, s.len, 18.85, 19.15, 0.14, "trim")
        if not n:
            s.row(19.2, eave, [(3.0, 4.2, 19.3, 21.3), (7.2, 8.4, 19.3, 21.3)], 2, 0.15, "sash")
    vc = 8.8
    k.face(
        SHINGLE,
        (-59.3, 2.0, eave),
        (-46, 2.0, eave),
        (-46, 3.0, eave + 0.66),
        (-44, vc, ridge),
        (-51.5, vc, ridge),
    )
    k.face(SHINGLE, (-46, 15.6, eave), (-59.3, 15.6, eave), (-51.5, vc, ridge), (-44, vc, ridge))
    k.face(SHINGLE, (-59.3, 15.6, eave), (-59.3, 2.0, eave), (-51.5, vc, ridge))
    eaves(k, box(-59.3, 2.0, -46, 15.6), eave)
    k.box(-48.9, -48.1, 8.9, 9.7, 25, 30.1, BRICK["wall"])
    k.box(-49.0, -48.0, 8.8, 9.8, 29.7, 29.95, BRICK["trim"])


def tower(k, p):
    u0, u1, v0, v1 = -8.4, -2.3, 2.2, 8.3
    c = ((u0 + u1) / 2, (v0 + v1) / 2)
    z0 = p.z(*xy(u1, v0)) - 0.4
    street = z0 + 0.4
    for i, (a, b) in enumerate(
        (((u0, v0), (u1, v0)), ((u1, v0), (u1, v1)), ((u1, v1), (u0, v1)), ((u0, v1), (u0, v0)))
    ):
        s = k.wall(*a, *b)
        seen = i < 2
        s.row(
            z0,
            19.0,
            [(2.05, 4.05, street, street + 3.9)] if seen else [],
            2,
            0.45,
            "grid",
            True,
            "base",
        )
        s.slab(-0.2, 6.3, 18.8, 19.2, 0.22, "trim")
        # two arched windows in one stone surround
        s.flat(0, 1.45, 19.0, 23.1, "wall")
        s.flat(4.65, 6.1, 19.0, 23.1, "wall")
        t = Wall(k.m, s.at(1.45, 0)[:2], s.at(4.65, 0)[:2], LIME)
        t.row(
            19.0,
            23.1,
            [(0.45, 1.4, 19.7, 22.4), (1.8, 2.75, 19.7, 22.4)] if seen else [],
            2,
            0.25,
            "sash",
            True,
        )
        # the plain shaft with its sunk panel
        s.flat(0, 6.1, 23.1, 34.05, "wall")
        for q in (0.0, 5.45):
            s.slab(q, q + 0.65, 23.1, 34.05, 0.1, "wall", under=False)
        s.slab(0.65, 5.45, 33.2, 34.05, 0.1, "wall")
        clock(k, s, "nesw"[(i + 2) % 4], 30.0)
        # the belfry
        s.slab(-0.3, 6.4, 34.05, 34.4, 0.3, "trim")
        f = Wall(k.m, s.at(0, 0)[:2], s.at(6.1, 0)[:2], BELFRY)
        f.row(
            34.4,
            38.75,
            [(0.86 + 1.21 * j, 1.61 + 1.21 * j, 34.75, 37.6) for j in range(4)],
            2,
            0.45,
            "pane",
            True,
        )
        for j in range(5):
            f.slab(0.5 + 1.21 * j, 0.74 + 1.21 * j, 34.4, 37.5, 0.12, "wall")
        f.slab(-0.1, 6.2, 37.75, 38.05, 0.14, "wall")
    rings = [(4.5, 38.95), (3.7, 39.45), (0.0, 43.1)]
    for (ra, za), (rb, zb) in zip(rings, rings[1:], strict=False):
        for i in range(4):
            (ax, ay), (bx, by) = (
                ((-1, -1), (1, -1), (1, 1), (-1, 1))[i],
                ((1, -1), (1, 1), (-1, 1), (-1, -1))[i],
            )
            low = [(c[0] + ra * ax, c[1] + ra * ay, za), (c[0] + ra * bx, c[1] + ra * by, za)]
            high = [(c[0] + rb * bx, c[1] + rb * by, zb), (c[0] + rb * ax, c[1] + rb * ay, zb)]
            k.face(SHINGLE, *low, *(high if rb else high[:1]))
    plan = box(c[0] - 4.5, c[1] - 4.5, c[0] + 4.5, c[1] + 4.5)
    k.sheet(BELFRY["wall"], plan, lambda u, v: 38.7, down=True)
    for a, b in edges(plan):
        k.face(RED, (*a, 38.7), (*b, 38.7), (*b, 38.95), (*a, 38.95))
    k.box(c[0] - 0.07, c[0] + 0.07, c[1] - 0.07, c[1] + 0.07, 43.0, 44.4, DARK)


def clock(k, s, name, z):
    """A dial in its stone frame, with the hands that viewer/clocks.js turns."""
    mid, m = s.len / 2, k.m

    def disc(ru, rz, out, mat, n=28, dz=0.0):
        m.poly([s.at(mid + ru * math.cos(t), z + dz + rz * math.sin(t), out)
                for t in (2 * math.pi * i / n for i in range(n))], mat)  # fmt: skip

    stone = BRICK["trim"]
    disc(1.3, 1.55, 0.13, stone)
    for i in range(28):
        t0, t1 = 2 * math.pi * i / 28, 2 * math.pi * (i + 1) / 28
        m.poly([s.at(mid + 1.3 * math.cos(t), z + 1.55 * math.sin(t), o)
                for t, o in ((t0, 0), (t1, 0), (t1, 0.13), (t0, 0.13))], stone)  # fmt: skip
    s.slab(mid - 0.6, mid + 0.6, z + 1.45, z + 1.95, 0.16, "trim")
    s.slab(mid - 0.35, mid + 0.35, z - 2.0, z - 1.45, 0.14, "trim")
    disc(1.08, 1.08, 0.16, DARK)
    m.named(f"SW_clock_newark_{name}_dial")
    disc(0.97, 0.97, 0.19, ("", "clock_dial", "#e8e6da"))
    for h in range(12):
        t, r0, r1 = math.radians(30 * h), 0.72 if h % 3 else 0.66, 0.9
        side = 0.028 if h % 3 else 0.045
        ca, sa = math.sin(t), math.cos(t)
        m.poly([s.at(mid + r * ca + q * sa, z + r * sa - q * ca, 0.2)
                for r, q in ((r0, side), (r1, side), (r1, -side), (r0, -side))], INK)  # fmt: skip
    centre, axis = [round(v, 4) for v in s.at(mid, z, 0.2)], [*(round(v, 5) for v in s.n), 0]
    for hand, length, half, out in (("hour", 0.55, 0.05, 0.215), ("minute", 0.82, 0.032, 0.23)):
        m.named(
            f"CLOCK_newark_{name}_{hand}",
            {"clock": {"id": f"newark_{name}", "hand": hand, "centre": centre, "axis": axis}},
        )
        tip = half * 0.4
        shape = ((-half, -0.15), (half, -0.15), (tip, length), (-tip, length))
        m.poly([s.at(mid + a, z + b, out) for a, b in shape], INK)
    m.named(None)


def low_roof(k, p):
    """The lean-to along the front and round the tower, and the covered walk to Broad Street."""
    for plan, v0, zin in ((box(-51, -0.1, -12, 3.0), -0.1, 16.2),
                          (box(-12, -1.4, -8.4, 3.0), -1.4, 16.2),
                          (box(-8.4, -1.4, 0.1, 2.2), -1.4, 16.1)):  # fmt: skip
        k.sheet(SHINGLE, plan, lambda u, v, v0=v0, zin=zin: 15.6 + (zin - 15.6) * (v - v0) / 3.1)
        k.sheet(CEILING, plan, lambda u, v: 15.35, down=True)
    for a, b in edges(box(-51, -0.1, -12, 3.0).union(box(-12, -1.4, 0.1, 3.0))):
        if a[1] < 2.9 or b[1] < 2.9:
            k.face(RED, (*a, 15.35), (*b, 15.35), (*b, 15.62), (*a, 15.62))
    for u in [-50.5 + 3.75 * i for i in range(11)]:
        post(k, p, u, 0.25, 15.35)
    for u in (-11.6, -8.2, -4.2, -0.3):
        post(k, p, u, -1.05, 15.35)
    walk = [
        (-2.3, 2.7, 2.75, 15.45, 16.05),
        (15.2, 2.5, 2.7, 15.4, 15.95),
        (32.2, -0.1, 3.0, 14.85, 15.35),
    ]
    gable(k, walk)
    for u in (4.5, 9.0, 13.5, 18.0, 22.5, 27.0, 31.5):
        mid = 2.6 if u < 15 else 2.5 - (u - 15.2) * 2.6 / 17
        for v in (mid - 2.4, mid + 2.4):
            post(k, p, u, v, 15.1 if u < 20 else 14.8)
    s = k.wall(4.0, -0.25, 13.0, -0.25)
    s.slab(0, 9, 14.45, 15.05, 0.08, "trim", back=-0.08)
    letters.write(
        Wall(k.m, s.a, xy(13.0, -0.25), {"ink": SIGN}),
        "Newark Broad Street Station",
        0.3,
        4.5,
        14.6,
        "ink",
        0.1,
    )


def build(m, p, rail_z):
    k = Kit(m)
    main_block(k, p)
    wing(k, p)
    tower(k, p)
    low_roof(k, p)
    platforms(k, p, rail_z)
    stair(k, p)
    light_rail(k, p)
    wires(k, p, rail_z)


def place(p, rail_z):
    """What the viewer needs to know of the place (viewer/newark.json), in its metres (x east, y up,
    z south): the rails of the train at the platform from the east end to the west, how far along
    them its middle stands, where a visitor stands and looks, and the box to move in."""

    def see(u, v, z):
        x, y = xy(u, v)
        return [round(x, 2), round(z, 2), round(-y, 2)]

    c, s = math.cos(TURN), math.sin(TURN)
    lines = [LineString([((x - ORIGIN[0]) * c + (y - ORIGIN[1]) * s,
                          (y - ORIGIN[1]) * c - (x - ORIGIN[0]) * s) for x, y in r])
             for r in p.d["rails"]]  # fmt: skip
    at = {-25: 21.4}  # the track before the building, followed from there to both sides
    for way in (range(-25, 170, 15), range(-25, -350, -25)):
        for was, u in zip(way, way[1:], strict=False):
            cut = [t.intersection(LineString([(u, -20), (u, 120)])) for t in lines]
            got = [q.y for g in cut for q in getattr(g, "geoms", [g]) if q.geom_type == "Point"]
            at[u] = min(got, key=lambda v: abs(v - at[was]), default=at[was])
    line = sorted(at.items(), reverse=True)
    rails = [see(u, v, rail_z(*xy(u, v)) + 0.21) for u, v in line]
    run = [math.dist(a, b) for a, b in zip(line, line[1:], strict=False)]
    stand = -80.0  # the middle of the train; its last car ends under the platform's roof
    i = next(i for i, (u, _) in enumerate(line) if u <= stand)
    here = see(-16, 18.0, level(-16))
    ahead = see(20, 17.0, level(9))
    return {
        "track": rails, "stand": round(sum(run[:i]) - (stand - line[i][0]), 2),
        "spawn": {"x": here[0], "y": here[1], "z": here[2],
                  "lookAt": {"x": ahead[0], "y": round(ahead[1] + 1.3, 2), "z": ahead[2]}},
        "limit": {"x0": p.x0 + 5, "x1": p.x1 - 5, "z0": -p.y1 + 5, "z1": -p.y0 - 5, "y1": 420},
        "bounds": {"min": [p.x0, 0, -p.y1], "max": [p.x1, 160, -p.y0]},
    }  # fmt: skip
