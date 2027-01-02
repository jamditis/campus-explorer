"""The Frank M. Leo Associates Building at the Six Points, the former Bloomfield Bank and Trust:
a base of smooth limestone, its lower half painted white, with windows under flat arches, grey-brown
brick over it with darker brick between the windows of the long sides, and a higher tower at the
corner.
Outline and heights from the plan; the avenue's side and the entrance from a photograph of 2011
(looks/-1_-2.json `src`), the Broad Street side after an old card, the rear and the
windows from photographs of August 2018 (Mapillary, page 332425728321457 and its neighbours), the
colours and the two awnings as seen in the street in December 2026."""

import math

import letters
from build import roof
from facade import Wall
from looks import material, paint

ID = "1238417683"
RING = [
    (-44.09, -286.28),
    (-26.05, -319.09),
    (-18.86, -317.88),
    (-16.73, -280.19),
    (-31.31, -279.06),
]
BASE, STOREY, MAIN, TOWER, DEEP = 9.0, 3.35, 30.0, 34.3, 14.2  # DEEP: of the tower along a side
PAINT = 4.4  # the white paint on the base ends here
STONE = material("stucco", "#cdc6b0")  # its joints do not show from the street
BRICK = material("brick", "#706b66")
MATS = {
    "wall": STONE, "stone": STONE, "brick": BRICK, "plinth": material("concrete", "#7d848c"),
    "trim": paint("#cbc5b6"), "spandrel": material("brick", "#544b44"),
    "pier": material("brick", "#827d76"),
    "dark": paint("#7d6e60"), "frame": paint("#34383a", "metal"),
    "glass": ("glass", "window", "#2b3640"), "ink": paint("#35322e", "metal"),
    "white": paint("#e4e4e0", "metal"), "paint": material("stucco", "#e9e6d8"),
    "dark_green": paint("#24543a", "plaster"),
    "bronze": paint("#3a2f28", "metal"),
    "sash": paint("#73808c", "metal"),
}  # fmt: skip


def awning(w, s, z, cloth):
    """A sloped awning under the arch at s, over the shop's door."""
    a, b, top, deep = s - 1.55, s + 1.55, z + 4.1, 1.25
    line = [(0.02, top), (deep, top - 1.25), (deep, top - 1.45)]
    for (o0, z0), (o1, z1) in zip(line, line[1:], strict=False):
        face = [w.at(a, z1, o1), w.at(b, z1, o1), w.at(b, z0, o0), w.at(a, z0, o0)]
        w.m.poly(face, w.mats[cloth])
        w.m.poly(face[::-1], w.mats[cloth])
    for q in (a, b):
        end = [w.at(q, h, o) for o, h in line] + [w.at(q, top - 1.45, 0.02)]
        w.m.poly(end, w.mats[cloth])
        w.m.poly(end[::-1], w.mats[cloth])


def holes(w, z0, z1, row, wall, glazing="sash", depth=0.22, arch=False, detail=2):
    """A strip with openings [(middle, width, foot, head)] in the wall `wall`."""
    w.row(
        z0,
        z1,
        [(s - q / 2, s + q / 2, a, b) for s, q, a, b in row],
        detail,
        depth,
        glazing,
        arch,
        wall,
    )


def shield(w, s, z0, z1):
    """A carved drop of stone on the base."""
    w.slab(s - 0.22, s + 0.22, z0, z1, 0.14, "trim")
    w.slab(s - 0.12, s + 0.12, z0 - 0.3, z0, 0.1, "trim")


def side(m, a, b, low, flip):
    """A long side: `flip` when the tower stands at its beginning."""
    w = Wall(m, a, b, MATS)
    n = w.len
    at = (lambda s: n - s) if flip else (lambda s: s)  # s from the far end of the main block
    body = n - DEEP
    span = lambda s0, s1: sorted((at(s0), at(s1)))  # noqa: E731
    step = body / 4
    arches = [at(step * (k + 0.5)) for k in range(4)]
    slots = [at(body + 5.0), at(body + 8.0)]
    z = low
    corner = mitre(RING, 2 if flip else 1, 0.05)
    plinth(w, 0, n, z, *((corner, 0.0) if flip else (0.0, corner)))
    w.flat(0, n, z + 1.5, z + 1.6, "stone")
    row = [(s, 3.0, z + 1.6, z + 7.4) for s in arches]
    p = Wall(m, w.at(span(0, body)[0], 0)[:2], w.at(span(0, body)[1], 0)[:2], MATS)
    o = span(0, body)[0]
    end, big = 0.0, 7.4
    for s, *_ in sorted((s - o, *r) for s, *r in row):  # tall windows under flat arches
        p.flat(end, s - 1.5, z + 1.6, z + big, "stone")
        p.flat(end, s - 1.5, z + 1.6, z + PAINT, "paint", 0.012)
        doorway(
            p,
            s,
            1.5,
            z + 1.6,
            z + big,
            0.8,
            0.5,
            7,
            [z + 1.6 + 0.72 * k for k in range(1, 8)],
            0.018,
        )
        end = s + 1.5
    if not flip:  # the avenue's side, from the far end to the corner
        for s, cloth in zip(arches, ("dark_green", "dark_green"), strict=False):
            awning(w, s, z, cloth)
        letters.write(w, "SUBWAY", 0.42, arches[0], z + 4.35, "ink", 0.1)
    p.flat(end, p.len, z + 1.6, z + big, "stone")
    p.flat(end, p.len, z + 1.6, z + PAINT, "paint", 0.012)
    p.flat(0, p.len, z + big, z + BASE, "stone")
    q0, q1 = span(body, n)
    t = Wall(m, w.at(q0, 0)[:2], w.at(q1, 0)[:2], MATS)
    two = sorted(s - q0 for s in slots)
    holes(t, z + 1.6, z + 5.0, [(s, 1.0, z + 1.6, z + 4.6) for s in two], "stone", "grid", 0.3)
    holes(
        t, z + 5.0, z + BASE + 0.9, [(s, 1.0, z + 6.2, z + 8.6) for s in two], "stone", "grid", 0.3
    )
    end = 0.0
    for s in [*two, t.len + 0.5]:
        t.flat(end, s - 0.5, z + 1.6, z + PAINT, "paint", 0.012)
        end = s + 0.5
    for s in two:
        t.slab(s - 0.35, s + 0.35, z + 4.75, z + 5.95, 0.07, "trim")
    for s in (0.9, 2.1, t.len - 2.1, t.len - 0.9):
        shield(t, s, z + 7.6, z + BASE + 1.2)
    for k in range(5):  # flat shields between the arches
        s = min(max(at(step * k), 0.4), n - 0.4)
        w.slab(s - 0.32, s + 0.32, z + 6.9, z + 8.1, 0.08, "trim")
        w.slab(s - 0.18, s + 0.18, z + 6.55, z + 6.9, 0.06, "trim")
        w.slab(s - 0.12, s + 0.12, z + 3.0, z + 3.6, 0.26, "bronze")  # a black box lamp
    p.slab(0, p.len, z + BASE - 0.15, z + BASE + 0.1, 0.22, "trim")
    # brick: eight pairs of windows between piers on the main block
    p.mats = p.mats | {"frame": MATS["sash"]}  # grey-blue
    pair = body / 8
    mids = [pair * (k + 0.5) for k in range(8)]
    for k in range(6):
        f = z + BASE + STOREY * k
        row = [(c + d, 0.85, f + 0.85, f + 2.65) for c in mids for d in (-0.62, 0.62)]
        holes(p, f, f + STOREY, row, "spandrel", detail=2 if k < 3 else 1)
    p.flat(0, p.len, z + BASE + 6 * STOREY, z + MAIN, "brick")
    for c in range(9):
        s = min(max(pair * c, 0.35), p.len - 0.35)
        p.slab(s - 0.3, s + 0.3, z + BASE + 0.1, z + MAIN - 0.5, 0.2, "pier")
    for c in mids:
        p.slab(c - 0.13, c + 0.13, z + BASE + 0.1, z + MAIN - 0.9, 0.12, "pier")
        p.slab(c - 0.22, c + 0.22, z + MAIN - 1.0, z + MAIN - 0.35, 0.2, "trim")
    p.slab(-0.02, p.len + 0.02, z + MAIN, z + MAIN + 0.14, 0.08, "trim", back=-0.34)
    crown(
        t,
        z,
        [(s, 1.0) for s in two],
        [0.35, two[0] - 1.5, sum(two) / 2, two[1] + 1.5, t.len - 0.35],
    )


def crown(t, z, cols, piers):
    """The tower's brick on one side, from the base to its top; `cols`: its columns of windows."""
    t.mats, z0 = t.mats | {"frame": MATS["sash"]}, z + BASE + 0.9
    for k in range(6):
        f = z + BASE + STOREY * k
        a, b = max(f, z0), (f + STOREY if k < 5 else z + 29.2)
        h0 = max(f + 0.85, z0 + 0.25)
        holes(
            t,
            a,
            b,
            [(s, q, h0, f + 2.75) for s, q in cols],
            "brick",
            detail=2 if k < 3 else 1,
            arch=k == 5,
        )
    t.flat(0, t.len, z + 29.2, z + 30.1, "stone", 0.04)
    holes(t, z + 29.2, z + 32.9, [(s, q, z + 30.6, z + 32.3) for s, q in cols], "brick", detail=1)
    t.flat(0, t.len, z + 32.9, z + TOWER, "brick")
    for s in piers:
        t.slab(max(s - 0.28, 0), min(s + 0.28, t.len), z0, z + TOWER - 0.7, 0.18, "brick")
        t.slab(max(s - 0.24, 0), min(s + 0.24, t.len), z + 32.8, z + 33.7, 0.24, "trim")
    t.slab(0, t.len, z + TOWER, z + TOWER + 0.14, 0.08, "trim", back=-0.34)


def mitre(ring, k, out):
    """How far a course that stands `out` before the walls goes on past the corner `k` of them."""
    a, b, c = (ring[(k + i) % len(ring)] for i in (-1, 0, 1))
    way = [math.atan2(q[1] - p[1], q[0] - p[0]) for p, q in ((a, b), (b, c))]
    return out * math.tan(math.remainder(way[1] - way[0], math.tau) / 2)


def plinth(w, s0, s1, z, e0=0.0, e1=0.0, out=0.05):
    """The grey foot of a wall, closed on top; `e0`, `e1`: how far its front goes past its ends to
    meet the next wall's; where it does not, the end is closed."""
    low, top = z - 0.6, z + 1.5
    put = lambda *p: w.m.poly(list(p), w.mats["plinth"])  # noqa: E731
    w.flat(s0 - e0, s1 + e1, low, top, "plinth", out)
    put(w.at(s0 - e0, top, out), w.at(s1 + e1, top, out), w.at(s1, top), w.at(s0, top))
    if not e0:
        put(w.at(s0, low), w.at(s0, low, out), w.at(s0, top, out), w.at(s0, top))
    if not e1:
        put(w.at(s1, low, out), w.at(s1, low), w.at(s1, top), w.at(s1, top, out))


def doorway(w, c, r, z0, z1, rise, deep, cols=4, bars=None, half=0.025, floor="trim"):
    """An opening `2 r` wide with a flat curve for a head, its top at z1, its floor or sill, and the
    bars of its upper light."""
    big = (r * r + rise * rise) / (2 * rise)
    head = lambda s: z1 - big + math.sqrt(big * big - (s - c) ** 2)  # noqa: E731
    put = lambda mat, *p: w.m.poly(list(p), w.mats[mat])  # noqa: E731
    at, foot = w.at, z1 - rise
    arc = [(c + r - 2 * r * k / 12, head(c + r - 2 * r * k / 12)) for k in range(13)]
    put("glass", at(c - r, z0, -deep), at(c + r, z0, -deep), *(at(s, z, -deep) for s, z in arc))
    put(floor, at(c - r, z0), at(c + r, z0), at(c + r, z0, -deep), at(c - r, z0, -deep))
    put("stone", at(c - r, z0), at(c - r, z0, -deep), at(c - r, foot, -deep), at(c - r, foot))
    put("stone", at(c + r, z0, -deep), at(c + r, z0), at(c + r, foot), at(c + r, foot, -deep))
    for (sa, za), (sb, zb) in zip(arc, arc[1:], strict=False):
        put("stone", at(sa, za, -deep), at(sa, za), at(sb, zb), at(sb, zb, -deep))
        put("stone", at(sb, zb), at(sa, za), at(sa, z1), at(sb, z1))
    o = 0.04 - deep
    for k in range(cols + 1):
        s = c - r + 0.03 + (2 * r - 0.06) * k / cols
        w.flat(s - half, s + half, z0, head(s) - 0.02, "frame", o)
    for z in bars or (foot - 0.95, foot):
        wide = r if z <= foot else math.sqrt(max(big * big - (z - z1 + big) ** 2, 0))
        w.flat(c - wide, c + wide, z - 0.02, z + 0.02, "frame", o)


def clock(w, s, z, r, out):
    """The clock over the doors (the survey of the town, 2018, and an old card). Its time is no
    fact."""

    def ring(q):
        return [
            (s + q * math.cos(math.tau * k / 20), z + q * math.sin(math.tau * k / 20))
            for k in range(20)
        ]  # noqa: E731, E501

    w.m.poly([w.at(*p, out + 0.1) for p in ring(r)], w.mats["bronze"])
    for p, q in zip(ring(r), [*ring(r)[1:], ring(r)[0]], strict=True):
        w.m.poly(
            [w.at(*q, out + 0.1), w.at(*p, out + 0.1), w.at(*p, out - 0.08), w.at(*q, out - 0.08)],
            w.mats["bronze"],
        )
    w.m.poly([w.at(*p, out + 0.115) for p in ring(r * 0.86)], w.mats["white"])

    def bar(turn, r0, r1, half):
        u, v = (math.sin(turn), math.cos(turn)), (math.cos(turn), -math.sin(turn))
        put = [(r0, half), (r0, -half), (r1, -half), (r1, half)]
        w.m.poly(
            [
                w.at(s + u[0] * a + v[0] * b, z + u[1] * a + v[1] * b, out + 0.13)
                for a, b in put[::-1]
            ],
            w.mats["bronze"],
        )

    for k in range(12):
        bar(math.tau * k / 12, r * 0.68, r * 0.8, 0.014)
    bar(math.radians(305), -0.05, r * 0.45, 0.02)
    bar(math.radians(60), -0.05, r * 0.66, 0.014)


def entrance(m, a, b, low):
    """The narrow front at the Six Points."""
    w, z = Wall(m, a, b, MATS), low
    c, r = w.len / 2, 1.75
    plinth(w, 0, c - r, z, e0=mitre(RING, 1, 0.05))
    plinth(w, c + r, w.len, z, e1=mitre(RING, 2, 0.05))
    for s0, s1 in ((0, c - r), (c + r, w.len)):
        w.flat(s0, s1, z + 1.5, z + 1.6, "stone")
    w.flat(c - r, c + r, z - 0.6, z + 0.05, "plinth")
    # the wall beside the doorway, from the plinth's top; the doorway itself down to the walk
    w.flat(0, c - r, z + 1.6, z + 7.3, "stone")
    w.flat(c + r, w.len, z + 1.6, z + 7.3, "stone")
    for s0, s1 in ((0, c - r), (c + r, w.len)):
        w.flat(s0, s1, z + 1.6, z + PAINT, "paint", 0.012)
    w.flat(0, w.len, z + 7.3, z + BASE + 0.9, "stone")
    doorway(w, c, r, z + 0.05, z + 7.3, 0.85, 0.7, floor="plinth")
    clock(w, c, z + 5.62, 0.5, -0.6)
    o = -0.6
    w.flat(c - r, c + r, z + 3.0, z + 3.15, "frame", o)
    w.slab(c - r, c + r, z + 3.75, z + 4.4, o + 0.12, "bronze", back=-0.7)
    letters.write(w, "TWO BROAD STREET", 0.2, c, z + 3.98, "white", o + 0.14)
    for k in range(1, 8):  # the lights over the doors
        s = c - r + 2 * r * k / 8
        w.flat(s - 0.025, s + 0.025, z + 3.15, z + 3.75, "frame", o)
    for s in (-1.2, -0.4, 0.4, 1.2):  # the leaves of the doors
        w.flat(c + s - 0.05, c + s + 0.05, z + 0.05, z + 3.0, "bronze", o + 0.02)
    w.flat(c - r, c + r, z + 0.05, z + 0.35, "bronze", o + 0.02)
    for text, tall, up in (
        ("THE", 0.24, 9.0),
        ("FRANK M. LEO", 0.34, 8.5),
        ("ASSOCIATES BUILDING", 0.25, 8.08),
    ):
        letters.write(w, text, tall, c, z + up, "ink", 0.02)
    for s in (0.75, w.len - 0.75):
        shield(w, s, z + 8.3, z + BASE + 1.3)
        w.slab(s - 0.13, s + 0.13, z + 2.7, z + 3.5, 0.3, "bronze", back=0.08)  # lanterns
        w.slab(s - 0.09, s + 0.09, z + 2.8, z + 3.38, 0.31, "white", back=0.29)  # their panes
        w.slab(s - 0.14, s + 0.14, z + 2.8, z + 3.38, 0.27, "white", back=0.12)
        w.slab(s - 0.5, s + 0.5, z + 1.9, z + 2.25, 0.05, "bronze")
    w.slab(c - r - 0.3, c + r + 0.3, z + BASE + 0.65, z + BASE + 0.9, 0.16, "trim")
    cols = [(c + d, 0.98) for d in (-1.2, 0, 1.2)]
    crown(w, z, cols, [0.35, c - 1.95, c + 1.95, w.len - 0.35])
    for d in (-0.6, 0.6):
        w.slab(c + d - 0.09, c + d + 0.09, z + BASE + 0.9, z + 32.9, 0.1, "brick")
    top = z + TOWER  # the raised middle of the parapet, on both faces
    line = [(c - 1.9, 0), (c - 0.9, 0.85), (c + 0.9, 0.85), (c + 1.9, 0)]
    m.poly([w.at(s, top + h, 0.02) for s, h in line], MATS["brick"])
    m.poly([w.at(s, top + h, -0.3) for s, h in line[::-1]], MATS["brick"])
    for (s0, h0), (s1, h1) in zip(line, line[1:], strict=False):
        m.poly([w.at(s0, top + h0, 0.08), w.at(s1, top + h1, 0.08), w.at(s1, top + h1, -0.36),
                w.at(s0, top + h0, -0.36)], MATS["trim"])  # fmt: skip
    for d in (-0.8, 0.8):
        w.slab(c + d - 0.2, c + d + 0.2, top - 1.0, top + 1.2, 0.16, "trim", back=-0.3)


def antennas(m, a, b, low, spots):
    """White panel aerials on the parapet, as the photograph has them."""
    w = Wall(m, a, b, MATS)
    for s, high in spots:
        w.slab(s - 0.15, s + 0.15, low + high - 0.4, low + high + 1.9, 0.3, "white", back=0.12)


def build(m, p):
    low = min(b["low"] for b in p.d["buildings"] if b["id"] == ID)
    a, b, c, d, e = RING

    def along(s, t, n):
        return (
            s[0] + (t[0] - s[0]) * n / math.dist(s, t),
            s[1] + (t[1] - s[1]) * n / math.dist(s, t),
        )  # noqa: E731, E501

    side(m, a, b, low, False)
    entrance(m, b, c, low)
    west, east = along(b, a, DEEP), along(c, d, DEEP)
    antennas(
        m,
        a,
        b,
        low,
        [
            (3, MAIN),
            (9, MAIN),
            (14, MAIN),
            (18.5, MAIN),
            (24.5, TOWER),
            (28, TOWER),
            (30.5, TOWER),
            (36.2, TOWER),
        ],
    )
    with m.inferred():
        side(m, c, d, low, True)
        back = Wall(m, east, west, MATS)
        back.flat(0, back.len, low + MAIN - 0.9, low + TOWER, "brick")
        for s, t in ((d, e), (e, a)):
            w = Wall(m, s, t, MATS)
            w.flat(0, w.len, low - 0.6, low + BASE + STOREY, "brick")
            # single windows by the avenue; groups of three and pairs on the slanting part
            if s == e:
                row = [(w.len - 2.6, 0.95), (w.len - 6.6, 0.95)]
                row += [(w.len - 10.2 + d, 0.8) for d in (-0.95, 0, 0.95)]
            else:
                row = [(w.len - 2.4 + d, 0.8) for d in (-0.95, 0, 0.95)]
                row += [(w.len - 6.0 + d, 0.85) for d in (-0.5, 0.5)] + [(w.len - 9.4, 0.8)]
            row = [q for q in row if q[0] > 0.8]
            w.mats = w.mats | {"frame": MATS["sash"]}
            for k in range(1, 6):
                f = low + BASE + STOREY * k
                now = [(q, wide, f + 0.85, f + 2.6) for q, wide in row]
                holes(w, f, f + STOREY, sorted(now), "brick", detail=1)
            w.flat(0, w.len, low + BASE + 6 * STOREY, low + MAIN, "brick")
    flat = ("concrete", "roof_a9a7a1", "#a9a7a1")
    roof(m, [a, west, east, d, e], low + MAIN - 0.9, low + MAIN, flat, BRICK)
    roof(m, [west, b, c, east], low + TOWER - 1.0, low + TOWER, flat, BRICK)
    x, y = (b[0] + c[0]) / 2 - 0.3, (b[1] + c[1]) / 2 + 1.6
    m.box((x, y), (1, 0), (0.07, 0.07), low + TOWER - 1.0, low + TOWER + 10.5, MATS["white"])
    with m.inferred():  # stair and lift house, from the scan
        m.box((-23.6, -306.5), (0.2, 0.98), (2.6, 1.8), low + TOWER - 1.0, low + 35.7, BRICK)
