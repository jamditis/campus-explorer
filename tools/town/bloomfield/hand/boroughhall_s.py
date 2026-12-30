"""The borough hall of 1931 in Glen Ridge with its arched entrance and clock tower, from two
photographs (GRborohall.jpg, Glen_Ridge_Boro_Hall_jeh.JPG on Wikimedia Commons); the library of
1918 beside it with its pillared door and belt course, from the National Register; and the annex,
which the plan's edge cuts, in the aerial's frame. UNVERIFIED: the library's sizes, the annex."""

import json
import math
from pathlib import Path

import houses
import looks
import sides
from facade import Wall
from forms import column, front, ring, turned
from shapely.geometry import Polygon, box

HALL, LIBRARY, ANNEX = "289099358", "289099356", "s-575_556"
IDS = {HALL, LIBRARY, ANNEX}
TABLE = looks.table(Path(__file__).parents[1])
FRAME = {"at": [-580.0, 550.5], "turn": [0.52008, 0.85412]}  # of the annex
WALK = 29.0  # from the hall to the sidewalk
STONE = looks.paint("#ddd3bb")
SHADE = looks.paint("#b9ad94")
RISER = looks.paint("#8f8570")
QUOIN = looks.paint("#f0eadb")
GOLD = ("metal", "trim_c9a13a", "#c9a13a")
WHITE = looks.paint("#f4f2ea")
PLAN = json.loads((Path(__file__).parents[1] / "plan.json").read_text())["buildings"]
ROWS = {b["id"]: b | (FRAME if b["id"] == ANNEX else {}) for b in PLAN if b["id"] in IDS}


def footprint():
    out = Polygon()
    for k, b in ROWS.items():
        (x, y), (ux, uy) = b["at"], b["turn"]
        for x0, x1, y0, y1, *_ in TABLE[k]["parts"]:
            r = box(x0, y0, x1, y1).buffer(-0.45, join_style="mitre").exterior.coords
            out |= Polygon([(x + ux * s - uy * t, y + uy * s + ux * t) for s, t in r])
    return out


def green():
    """What the annex leaves of its outline in the plan is lawn, and so are both sides of the
    hall's walk, where the plan has asphalt."""
    return Polygon(ROWS[ANNEX]["body"][0][0]).buffer(0.6) | area(HALL, 3.0, 23.0, -WALK, 0.0)


def area(key, x0, x1, y0, y1):
    (x, y), (ux, uy) = ROWS[key]["at"], ROWS[key]["turn"]
    r = box(x0, y0, x1, y1).exterior.coords
    return Polygon([(x + ux * s - uy * t, y + uy * s + ux * t) for s, t in r])


def plaza():
    """The straight walk to the hall, the library's terrace and its walk, from the aerial."""
    return (
        area(HALL, 10.0, 16.0, -WALK, 0.0)
        | area(LIBRARY, 14.0, 21.0, 6.2, 15.3)
        | area(LIBRARY, 20.5, 32.0, 9.8, 11.7)
    )


def entrance(h):
    """The stone front of the entrance: a wide arch between two narrow bays with a column each."""
    m, z = h.m, h.low + h.base
    a, b = h.main.side("s")
    out, mid = 0.45, 13.0
    w = Wall(
        m,
        h.xy(mid - 3.1, a[1] - out),
        h.xy(mid + 3.1, b[1] - out),
        h.mats | {"stone": STONE, "shade": SHADE, "wall": STONE},
    )
    top, spring, r, c = h.low + h.main.low - 0.25, z + 4.4, 1.5, 3.1
    w.flat(0, 0.55, z - 0.02, z + 3.9, "stone")
    w.flat(5.65, 6.2, z - 0.02, z + 3.9, "stone")
    w.flat(0, c - r, z + 3.9, top, "stone")
    w.flat(c + r, 6.2, z + 3.9, top, "stone")
    turn = [math.pi * k / 12 for k in range(13)]
    for p, q in zip(turn, turn[1:], strict=False):  # the wall over the arch
        s0, s1 = c + r * math.cos(q), c + r * math.cos(p)
        m.poly(
            [
                w.at(s0, spring + r * math.sin(q)),
                w.at(s1, spring + r * math.sin(p)),
                w.at(s1, top),
                w.at(s0, top),
            ],
            STONE,
        )
    for s0, s1 in ((0.0, c - r), (c + r, 6.2)):  # the beam over the side bays, a panel over it
        w.slab(s0, s1, z + 3.75, z + 4.35, 0.1, "stone")
        w.flat(s0 + 0.35, s1 - 0.3, z + 4.75, z + 6.3, "shade", 0.012)
        w.flat(s0 + 0.42, s1 - 0.37, z + 4.82, z + 6.23, "stone", 0.02)
    sides.ring(w, c, spring, r, 0.24, "stone", out=0.05, n=12)
    w.slab(c - 0.17, c + 0.17, spring + r - 0.05, spring + r + 0.5, 0.16, "stone")
    w.slab(-0.05, 6.25, top - 0.25, top, 0.18, "stone")
    for t in (0.0, 6.2):
        k = (0, 1) if t else (1, 0)
        e = [w.at(t, 0, -out * j)[:2] for j in k]
        Wall(m, *e, h.mats | {"wall": STONE}).flat(0, out, z - 0.5, top, "wall")
    back = out - 0.03  # what stands behind the arch, on the wall of the house
    w.flat(0.4, 5.8, z, z + 3.9, "shade", -back)
    w.flat(c - r, c + r, z + 3.9, spring + r, "shade", -back)
    w.flat(c - 0.95, c + 0.95, z, z + 3.0, "stone", -back + 0.05)
    w.flat(c - 0.75, c + 0.75, z, z + 2.8, "glass", -back + 0.07)
    for k in (-1, 0):
        s = c + 0.75 * k
        sides.leaves(w, s + 0.02, s + 0.73, z, z + 2.15, 1, -back + 0.09, "door", 0.1, 0.2)
    w.flat(c - 0.75, c + 0.75, z + 2.15, z + 2.27, "door", -back + 0.09)
    w.slab(c - 1.15, c + 1.15, z + 3.05, z + 3.25, -back + 0.25, "stone", back=-back)
    w.flat(c - 1.5, c + 1.5, z + 3.75, z + 4.2, "stone", -back + 0.05)
    w.flat(c - 0.72, c + 0.72, z + 4.25, z + 5.75, "glass", -back + 0.06)
    for k in range(5):
        s = c - 0.72 + 0.36 * k
        w.flat(s - 0.02, s + 0.02, z + 4.25, z + 5.75, "frame", -back + 0.08)
    for k in range(1, 4):
        w.flat(c - 0.72, c + 0.72, z + 4.23 + 0.38 * k, z + 4.27 + 0.38 * k, "frame", -back + 0.08)
    for s in (c - r - 0.02, c + r + 0.02):
        column(m, w.at(s, 0, -0.18)[:2], 0.2, z, z + 3.75, STONE)
    along = h.u
    ground = h.ground(*h.xy(mid, a[1] - 4.2))
    n = max(4, min(14, math.ceil((z - ground) / 0.17)))
    for k in range(n):  # wide steps down to the walk
        y = a[1] - out - 0.9 - 0.3 * k
        top = z - (z - ground) * (k + 1) / (n + 1)
        m.box(h.xy(mid, y), along, (2.9, 0.15), ground - 0.6, top - 0.04, RISER)
        m.box(h.xy(mid, y - 0.02), along, (2.9, 0.17), top - 0.045, top, STONE)  # the tread
    m.box(h.xy(mid, a[1] - out - 0.35), along, (3.1, 0.45), ground - 0.6, z, STONE)
    for s in (-3.1, 3.1):
        m.box(h.xy(mid + s, a[1] - out - 1.7), along, (0.2, 1.4), ground - 0.6, z - 0.3, STONE)
    for s in (-0.95, 0.95):
        m.box(
            h.xy(mid + s, a[1] - out - 1.2), along, (0.02, 0.02), z - 0.3, z + 0.9, h.mats["iron"]
        )


def quoins(h):
    """The stones at the corners of the main block and at the free corners of its wing."""
    for part, corners in ((h.parts[0], ("sw", "se", "nw", "ne")), (h.parts[1], ("se", "ne"))):
        for s in houses.SIDES:
            a, b = part.side(s)
            w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats | {"quoin": QUOIN})
            z0, z1 = h.low + h.base, h.low + part.low - 0.62
            n = round((z1 - z0) / 0.4)
            for end, c in enumerate(
                {"s": ("sw", "se"), "e": ("se", "ne"), "n": ("ne", "nw"), "w": ("nw", "sw")}[s]
            ):
                if c not in corners or (part is h.parts[0] and s == "e"):
                    continue
                for k in range(n):  # long and short in turn, the other way on the next side
                    wide = 0.62 if (k + (s in "ew")) % 2 else 0.4
                    z = z0 + (z1 - z0) * k / n
                    t = (-0.07, wide) if end == 0 else (w.len - wide, w.len + 0.07)
                    w.slab(*t, z + 0.02, z + (z1 - z0) / n - 0.02, 0.07, "quoin")


def doors_down(h):
    """The vehicle doors and the entrance of the annex, through the base down to the pavement."""
    row = h.look["windows"]["front"]["1"]
    lo, hi = h.extent[h.head]
    for at, kind, more in sides.items(row):
        if kind not in ("garage", "door"):
            continue
        t = lo + (hi - lo) * at
        p = h.owner(h.head, t, 1)
        a, b = p.side(h.head)
        w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats)
        s, half = t - h.line(p, h.head)[0], sides.size(kind, more)[0] / 2
        foot, top = h.low - 0.7, h.low + h.base + sides.size(kind, more)[1]
        for r in ((s - half - 0.14, s - half), (s + half, s + half + 0.14)):
            w.slab(*r, foot, top, 0.07, "trim")
        w.flat(s - half, s + half, foot, top, "garage" if kind == "garage" else "door", 0.03)
        ground = h.ground(*w.at(s, 0, 0.3)[:2])
        for k in range(1, 5) if kind == "garage" else ():
            z = ground + (top - ground) * k / 5
            w.flat(s - half, s + half, z - 0.015, z + 0.015, "iron", 0.04)
        if kind == "garage":
            z = ground + (top - ground) * 0.6
            for k in range(4):
                q = s - half + 2 * half * (k + 0.5) / 4
                w.flat(q - 0.3, q + 0.3, z + 0.08, z + 0.42, "glass", 0.045)
        else:
            w.flat(s - half + 0.15, s + half - 0.15, ground + 1.1, top - 0.15, "glass", 0.045)


def numerals(w, s, z, r):
    """A clock's dial."""
    for q, mat, out in ((r + 0.12, "stone", 0.03), (r, "dial", 0.05)):
        w.m.poly(
            [
                w.at(s + q * math.cos(t), z + q * math.sin(t), out)
                for t in (math.tau * k / 20 for k in range(20))
            ],
            w.mats[mat],
        )
    hands = [(math.pi / 6 * k, 0.72, 0.9, 0.035) for k in range(12)]
    hands += [(math.radians(35), 0, 0.72, 0.03), (math.radians(50), 0, 0.5, 0.045)]
    for t, r0, r1, half in hands:
        c, d = math.cos(t), math.sin(t)
        w.m.poly(
            [
                w.at(s + r * r0 * c + half * d, z + r * r0 * d - half * c, 0.07),
                w.at(s + r * r1 * c + half * d, z + r * r1 * d - half * c, 0.07),
                w.at(s + r * r1 * c - half * d, z + r * r1 * d + half * c, 0.07),
                w.at(s + r * r0 * c - half * d, z + r * r0 * d + half * c, 0.07),
            ],
            w.mats["iron"],
        )


def tower(h):
    """The octagon with the clock, its skirt of tiles, a balustrade and a lantern with a dome."""
    m, low, c = h.m, h.low, h.xy(13.0, 6.6)
    turn = math.atan2(h.u[1], h.u[0]) + math.pi / 8
    brick, tile = h.mats["wall"], h.mats["roof"]
    r = 2.75
    turned(m, c, [(r, low + 9.4), (r, low + 12.55)], brick, 8, turn)
    turned(
        m,
        c,
        [(r + 0.05, low + 12.35), (r + 0.3, low + 12.55), (r + 0.3, low + 12.7)],
        STONE,
        8,
        turn,
    )
    turned(m, c, [(r + 0.32, low + 12.7), (1.7, low + 13.5)], tile, 8, turn)
    turned(m, c, [(1.75, low + 13.4), (1.75, low + 13.65), (0, low + 13.65)], STONE, 8, turn)
    for k in range(8):  # the balustrade
        a, b = ring(c, 1.68, 8, turn)[k], ring(c, 1.68, 8, turn)[(k + 1) % 8]
        mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        d = math.dist(a, b)
        u = ((b[0] - a[0]) / d, (b[1] - a[1]) / d)
        m.box(a, u, (0.11, 0.11), low + 13.65, low + 14.5, STONE)
        m.box(mid, u, (d / 2, 0.08), low + 14.33, low + 14.47, STONE, bottom=True)
        for j in (-0.36, -0.12, 0.12, 0.36):
            m.box(
                (mid[0] + u[0] * j, mid[1] + u[1] * j),
                u,
                (0.05, 0.05),
                low + 13.65,
                low + 14.33,
                STONE,
            )
    r2 = 1.12
    turned(
        m,
        c,
        [
            (r2 + 0.1, low + 13.65),
            (r2 + 0.1, low + 14.4),
            (r2, low + 14.45),
            (r2, low + 17.2),
            (r2 + 0.2, low + 17.3),
            (r2 + 0.2, low + 17.55),
            (r2 - 0.15, low + 17.6),
            (r2 - 0.15, low + 18.0),
            (0.8, low + 18.0),
        ],
        STONE,
        8,
        turn,
    )
    dome = [
        (0.86 * math.cos(t), low + 18.0 + 0.9 * math.sin(t)) for t in (0, 0.35, 0.7, 1.05, 1.35)
    ]
    turned(m, c, [*dome, (0.06, low + 18.95), (0.03, low + 20.0), (0, low + 20.1)], GOLD, 16)
    pts = ring(c, r2, 8, turn)
    big = ring(c, r, 8, turn)
    for k in range(8):
        w = Wall(m, pts[k], pts[(k + 1) % 8], h.mats | {"stone": STONE})
        if k % 2:
            sides.flat_window(w, w.len / 2, low + 14.75, 0.5, 1.95, h.look, "arch")
        w = Wall(m, big[k], big[(k + 1) % 8], h.mats | {"dial": WHITE, "stone": STONE})
        if k % 2:
            numerals(w, w.len / 2, low + 11.55, 0.78)


def library(h):
    """The belt course and the pillared door."""
    m, a = h.m, h.main
    for s in houses.SIDES:
        w = Wall(m, h.xy(*a.side(s)[0]), h.xy(*a.side(s)[1]), h.mats)
        z = h.low + h.base + h.storey(None)
        w.slab(-0.06, w.len + 0.06, z - 0.05, z + 0.25, 0.07, "trim")
    z, mid, face = h.low + h.base, 10.75, a.side("e")[0][0]
    # seen from the street its left end is the southern one
    front(
        m,
        h.xy(face, mid - 1.7),
        h.xy(face, mid + 1.7),
        1.5,
        z,
        z + 3.35,
        0.85,
        2,
        0.17,
        (STONE, STONE, STONE, h.mats["roof"]),
    )


def build(m, p):
    for b in p.d["buildings"]:
        if b["id"] not in IDS:
            continue
        known = TABLE[b["id"]]
        b = b | (FRAME if b["id"] == ANNEX else {})
        h = houses.House(m, b, looks.home_mats(b, known), p.z)
        with m.inferred(looks.guessed(b, known).__contains__):
            h.build(2 if b["id"] == HALL else 1)
        if b["id"] == HALL:
            entrance(h)
            quoins(h)
            tower(h)
        elif b["id"] == LIBRARY:
            with m.inferred():
                library(h)
        else:
            with m.inferred():
                doors_down(h)
        if h.doorway:
            p.homes.append((b["id"], *h.doorway))
        p.fronts += h.fronts
