"""The borough hall of 1931 in Glen Ridge with its arched entrance and clock tower, from two
photographs (GRborohall.jpg, Glen_Ridge_Boro_Hall_jeh.JPG on Wikimedia Commons), the library of 1918
beside it and the police and fire house on Herman Street, all three as seen in the street in October
and December 2026: colours, windows, doors, roofs, the forecourt with its flagpole. The places of
the police house's parts are in the aerial's frame. UNVERIFIED: the sizes of the smaller parts, what
stands beside the library's door, the library's side to the north-east and the backs."""

import json
import math
from pathlib import Path

import garden
import houses
import looks
import sides
import towngreen
from facade import Wall
from forms import column, front, ring, turned
from letters import write
from shapely.geometry import Polygon, box

HALL, LIBRARY, ANNEX = "289099358", "289099356", "s-575_556"
IDS = {HALL, LIBRARY, ANNEX}
TABLE = looks.table(Path(__file__).parents[1])
FRAME = {"at": [-580.0, 550.5], "turn": [0.52008, 0.85412]}  # of the annex
WALK = 29.0  # from the hall to the sidewalk
STONE = looks.paint("#ddd3bb")
SHADE = looks.paint("#b9ad94")
RISER = looks.paint("#8f8570")
LEAD = looks.paint("#a3a6a2", "metal")
DIAL = looks.paint("#6d84a0")
WHITE = looks.paint("#f4f2ea")
TAR = looks.paint("#4b4a48")
IRON = looks.paint("#1f2123", "metal")
LAMP = ("glass", "window_lamp", "#d9d3bd")
PAVER = ("pavers", "paver_8d8073", "#8d8073")
BROWN = ("square_block", "wall_8a6a58_block", "#8a6a58")
RED = looks.paint("#8f2430")
LEAVES = looks.paint("#7d8a4e"), looks.paint("#c9b98e")
FLOOR = 58.32  # the library's door is level with the walk before it
PLAN = json.loads((Path(__file__).parents[1] / "plan.json").read_text())["buildings"]
OWN = {ANNEX: FRAME, LIBRARY: {"low": FLOOR}}
ROWS = {b["id"]: b | OWN.get(b["id"], {}) for b in PLAN if b["id"] in IDS}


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
        relief(w, (s0 + s1) / 2, z + 5.5)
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
    foot = a[1] - out - 0.9 - 0.3 * n
    for s in (-2.75, -0.95, 0.95, 2.75):
        top, low = (*h.xy(mid + s, a[1] - out - 0.75), z), (*h.xy(mid + s, foot), ground)
        rail(m, h.u, top, low)
    for s in (-3.1, 3.1):  # a stone vase on each side
        vase(m, h.xy(mid + s, a[1] - out - 2.7), z - 0.3)


def relief(w, s, z):
    """A robed figure with a raised arm between branches, cut into a panel."""
    put = lambda pts, out: w.m.poly([w.at(s + a, z + b, out) for a, b in pts], SHADE)  # noqa: E731
    put([(-0.2, -0.62), (0.2, -0.62), (0.13, 0.2), (-0.13, 0.2)], 0.035)
    put([(0.05, 0.05), (0.13, 0.02), (0.33, 0.42), (0.27, 0.45)], 0.036)
    put([(-0.3, -0.2), (-0.24, -0.24), (-0.06, 0.12), (-0.12, 0.18)], 0.036)
    put([(0.085 * math.cos(math.tau * k / 10), 0.31 + 0.1 * math.sin(math.tau * k / 10))
         for k in range(10)], 0.036)  # fmt: skip
    for k in (-1, 1):
        for j in range(5):
            x, y = 0.37 * k, -0.62 + 0.25 * j
            for way in (-1, 1):
                leaf = [(x, y), (x + 0.12 * way, y + 0.1), (x + 0.03 * way, y + 0.2)]
                put(leaf if way > 0 else leaf[::-1], 0.035)


def vase(m, c, z):
    line = [(0.24, 0), (0.24, 0.1), (0.1, 0.16), (0.12, 0.3), (0.34, 0.62), (0.36, 0.85),
            (0.42, 0.9), (0.42, 0.96), (0.3, 0.96)]  # fmt: skip
    turned(m, c, [(r, z + up) for r, up in line], STONE, 14)
    turned(m, c, [(0.3, z + 0.9), (0.0, z + 0.92)], garden.MULCH, 14)


def rail(m, u, a, b):
    """An iron handrail with its bars from a to b, (x, y, z) at its foot."""
    for up in (0.12, 0.88):
        line = [(*a[:2], a[2] + up), (*b[:2], b[2] + up), (*b[:2], b[2] + up + 0.05),
                (*a[:2], a[2] + up + 0.05)]  # fmt: skip
        m.poly(line, IRON)
        m.poly(line[::-1], IRON)
    n = max(1, round(math.dist(a[:2], b[:2]) / 0.16))
    for k in range(n + 1):
        x, y, z = (p + (q - p) * k / n for p, q in zip(a, b, strict=True))
        thick = 0.025 if k % 9 == 0 or k == n else 0.009
        m.box((x, y), u, (thick, thick), z - 0.05, z + 0.92, IRON)


def lantern(w, s, z):
    """A black wall lantern."""
    c = w.at(s, 0, 0.28)[:2]
    turned(w.m, c, [(0.0, z - 0.14), (0.1, z)], IRON, 6)
    turned(w.m, c, [(0.1, z), (0.15, z + 0.32)], LAMP, 6)
    turned(w.m, c, [(0.2, z + 0.32), (0.05, z + 0.46), (0.0, z + 0.56)], IRON, 6)
    w.m.box(w.at(s, 0, 0.14)[:2], w.n, (0.16, 0.02), z - 0.12, z - 0.08, IRON, bottom=True)


def stones(h):
    """The pale band between the storeys and the stone frames of the ground floor's windows."""
    a, b = h.main.side("s")
    w = Wall(h.m, h.xy(*a), h.xy(33.6, b[1]), h.mats | {"stone": STONE})
    z = h.low + h.base + h.storey(None)
    for s0, s1 in ((0.0, 9.9 - a[0]), (16.1 - a[0], w.len)):
        w.slab(s0, s1, z - 0.05, z + 0.2, 0.06, "stone")
    lo, hi = h.extent["s"]
    for at, _, more in h.look["windows"]["front"]["1"]:
        s, half, foot = lo + (hi - lo) * at - a[0], more["w"] / 2, h.low + h.base + more["sill"]
        top = foot + more["h"]
        for q in ((s - half - 0.2, s - half, foot, top), (s + half, s + half + 0.2, foot, top)):
            w.slab(*q, 0.05, "stone")
        w.slab(s - half - 0.2, s + half + 0.2, top, top + 0.24, 0.05, "stone")
        w.slab(s - half - 0.3, s + half + 0.3, top + 0.24, top + 0.34, 0.16, "stone")


def flat_roofs(h):
    """The flat roofs are dark, not tiled, with a pale edge."""
    for q in h.parts:
        if q.kind == "flat":
            z = h.low + q.low
            ring_ = [(q.x0 + 0.3, q.y0 + 0.3), (q.x1 - 0.3, q.y0 + 0.3),
                     (q.x1 - 0.3, q.y1 - 0.3), (q.x0 + 0.3, q.y1 - 0.3)]  # fmt: skip
            h.m.prism([h.xy(*k) for k in ring_], z - 0.1, z + 0.05, TAR)


def forecourt(h, p):
    """Before the hall: small pavers round the flagpole, long beds beside the walk, shrubs."""
    m, z = h.m, p.z
    for k in range(11):
        y0, y1 = -15.0 + k, -14.0 + k
        q = [h.xy(9.9, y0), h.xy(16.1, y0), h.xy(16.1, y1), h.xy(9.9, y1)]
        m.poly([(*c, z(*c) + 0.03) for c in q], PAVER)
    c = h.xy(13.0, -10.5)
    m.prism(ring(c, 1.5, 20, 0), z(*c) - 0.3, z(*c) + 0.16, STONE)
    m.prism(ring(c, 1.05, 20, 0), z(*c), z(*c) + 0.32, STONE)
    towngreen.flagpole(m, p, c, 11.0, 0.7)
    towngreen.black_flag(m, p, c, 9.3, 1.2)
    for x in (8.9, 17.1):
        garden.bed(m, [h.xy(x - 0.9, -27), h.xy(x + 0.9, -27), h.xy(x + 0.9, -16),
                       h.xy(x - 0.9, -16)], z, 0.1)  # fmt: skip
        for k in range(7):
            q = h.xy(x, -26 + 1.55 * k)
            if k % 2:
                garden.grass(m, q, z(*q), 0.45, 0.8, *LEAVES, 26)
            else:
                garden.bush(m, q, z(*q), 0.5, 0.75)
    for x, y, r_ in (
        (8.0, -1.9, 1.5),
        (5.6, -1.6, 1.3),
        (18.0, -1.9, 1.5),
        (20.4, -1.6, 1.3),
        (3.6, -1.2, 0.8),
        (22.4, -1.2, 0.8),
        (1.8, -1.2, 0.7),
        (24.2, -1.2, 0.7),
    ):
        q = h.xy(x, y)
        garden.bush(m, q, z(*q), r_, r_ * 1.5)
    q = h.xy(8.4, -6.0)
    m.box(q, h.u, (0.05, 0.05), z(*q) - 0.2, z(*q) + 0.8, IRON)
    m.box(q, h.u, (0.25, 0.2), z(*q) + 0.8, z(*q) + 1.35, RED, bottom=True)
    m.box(q, h.u, (0.255, 0.205), z(*q) + 0.95, z(*q) + 1.15, looks.paint("#27406f", "metal"),
          bottom=True)  # fmt: skip


def garages(h):
    """The vehicle doors of the police and fire house, cream with two rows of panes, down to the
    yard, each under a flat brick arch with a raised rim."""
    row, (lo, hi) = h.look["windows"]["front"]["1"], h.extent[h.head]
    for at, kind, more in sides.items(row):
        if kind != "garage":
            continue
        t = lo + (hi - lo) * at
        p = h.owner(h.head, t, 1)
        a, b = p.side(h.head)
        w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats | {"brick": looks.material("brick", "#a2835d")})
        s, half = t - h.line(p, h.head)[0], more["w"] / 2
        ground = h.ground(*w.at(s, 0, 0.3)[:2])
        foot, top = ground - 0.3, ground + more["h"] + 0.35
        w.flat(s - half, s + half, foot, top, "garage", 0.03)
        for q in ((s - half - 0.1, s - half), (s + half, s + half + 0.1)):
            w.slab(*q, foot, top, 0.06, "garage")
        for k in range(1, 5):
            z = ground + (top - ground) * k / 5
            w.flat(s - half, s + half, z - 0.012, z + 0.012, "base", 0.04)
        for j in (0.62, 0.82):
            z = ground + (top - ground) * j
            for k in range(4):
                q = s - half + 2 * half * (k + 0.5) / 4
                w.flat(q - half * 0.2, q + half * 0.2, z, z + 0.4, "glass", 0.045)
        for up, wide, out in ((0.0, 0.42, 0.05), (0.42, 0.12, 0.1)):  # the arch and its rim
            for k in range(10):
                x0, x1 = (-half - 0.1 + (2 * half + 0.2) * (k + i) / 10 for i in (0, 1))
                z0, z1 = (top + up + 0.3 * (1 - (x / (half + 0.1)) ** 2) for x in (x0, x1))
                w.m.poly([w.at(s + x0, z0, out), w.at(s + x1, z1, out),
                          w.at(s + x1, z1 + wide, out), w.at(s + x0, z0 + wide, out)],
                         w.mats["brick"])  # fmt: skip
        w.flat(s - half - 0.1, s + half + 0.1, top, top + 0.06, "brick", 0.045)


def police(h):
    """Its door in a stone frame with a hood, steps and the long ramp; the balconies; the arches."""
    m, (lo, hi) = h.m, h.extent[h.head]
    a, b = h.parts[0].side(h.head)
    w = Wall(m, h.xy(*a), h.xy(*b), h.mats | {"stone": STONE})
    first, z = h.line(h.parts[0], h.head)[0], h.low + h.base
    at = next(q[0] for q in h.look["windows"]["front"]["1"] if q[1] == "double")
    s = lo + (hi - lo) * at - first
    for k in (-1, 1):
        q = sorted((s + 0.88 * k, s + 1.3 * k))
        w.slab(*q, z, z + 2.95, 0.14, "stone")
        lantern(w, s + 1.75 * k, z + 1.9)
    w.slab(s - 1.3, s + 1.3, z + 2.65, z + 3.15, 0.14, "stone")
    w.slab(s - 1.5, s + 1.5, z + 3.15, z + 3.35, 0.4, "stone")
    ground = h.ground(*w.at(s, 0, 2.6)[:2])
    n = 5
    spot = lambda x, o: w.at(x, 0, o)[:2]  # noqa: E731
    ring_ = lambda x0, x1, o0, o1: [spot(x0, o1), spot(x1, o1), spot(x1, o0),  # noqa: E731
                                    spot(x0, o0)]  # fmt: skip
    m.prism(ring_(s - 1.4, s + 1.4, 0, 1.4), ground - 0.4, z, STONE)
    for k in range(1, n):
        m.prism(ring_(s - 1.4, s + 1.4, 1.4 + 0.3 * (k - 1), 1.4 + 0.3 * k), ground - 0.4,
                z - (z - ground) * k / n, STONE)  # fmt: skip
    for x in (s - 1.34, s + 1.34):
        rail(m, w.u, (*spot(x, 1.4), z), (*spot(x, 1.4 + 0.3 * n), ground))
    rail(m, w.u, (*spot(s - 1.34, 0.05), z), (*spot(s - 1.34, 1.4), z))
    end = w.len - 0.2
    low = h.ground(*spot(end, 0.8)) + 0.02
    top = [(*spot(s + 1.4, 1.4), z), (*spot(end, 1.4), low), (*spot(end, 0.15), low),
           (*spot(s + 1.4, 0.15), z)]  # fmt: skip
    m.poly(top, h.mats["floor"])
    side = [(*spot(s + 1.4, 1.4), ground - 0.4), (*spot(end, 1.4), ground - 0.4), top[1], top[0]]
    m.poly(side, STONE)
    for o in (0.2, 1.35):
        rail(m, w.u, (*spot(s + 1.4, o), z), (*spot(end, o), low))
    a, b = h.parts[1].side(h.head)
    w, first = Wall(m, h.xy(*a), h.xy(*b), h.mats), h.line(h.parts[1], h.head)[0]
    floor = z + h.storey(None)
    for at, kind, more in h.look["windows"]["front"]["2"]:
        if kind != "tall":
            continue
        s, sill = lo + (hi - lo) * at - first, floor + more["sill"]
        w.slab(s - 0.8, s + 0.8, sill - 0.12, sill - 0.04, 0.5, "trim")
        for q, r_ in (((s - 0.78, 0.02), (s - 0.78, 0.47)), ((s - 0.78, 0.47), (s + 0.78, 0.47)),
                      ((s + 0.78, 0.47), (s + 0.78, 0.02))):  # fmt: skip
            rail(m, w.u, (*w.at(q[0], 0, q[1])[:2], sill - 0.04),
                 (*w.at(r_[0], 0, r_[1])[:2], sill - 0.04))  # fmt: skip
    a, b = h.parts[0].side(h.side_named("right"))  # two tall blind arches in the end wall
    w = Wall(m, h.xy(*a), h.xy(*b), h.mats | {"brick": looks.material("brick", "#a2835d")})
    for s in (w.len * 0.27, w.len * 0.73):
        for x in (s - 1.95, s + 1.7):
            w.slab(x, x + 0.25, z, z + 4.4, 0.06, "brick")
        sides.ring(w, s, z + 4.4, 1.7, 0.25, "brick", n=14, out=0.06)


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
            w.mats["mark"],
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
    turned(m, c, [*dome, (0.06, low + 18.95), (0.03, low + 20.0), (0, low + 20.1)], LEAD, 16)
    for k in range(16):  # the ribs of the dome
        q = math.tau * k / 16
        for (r0, z0), (r1, z1) in zip(dome, dome[1:], strict=False):
            e = (-math.sin(q) * 0.025, math.cos(q) * 0.025)
            x, y = math.cos(q), math.sin(q)
            lo, hi = ((c[0] + x * (g + 0.03), c[1] + y * (g + 0.03)) for g in (r0, r1))
            m.poly(
                [
                    (lo[0] - e[0], lo[1] - e[1], z0),
                    (lo[0] + e[0], lo[1] + e[1], z0),
                    (hi[0] + e[0], hi[1] + e[1], z1),
                    (hi[0] - e[0], hi[1] - e[1], z1),
                ],
                LEAD,
            )
    pts = ring(c, r2, 8, turn)
    big = ring(c, r, 8, turn)
    for k in range(8):
        w = Wall(m, pts[k], pts[(k + 1) % 8], h.mats | {"stone": STONE})
        if k % 2:
            sides.flat_window(w, w.len / 2, low + 14.75, 0.5, 1.95, h.look, "arch")
        w = Wall(
            m, big[k], big[(k + 1) % 8], h.mats | {"dial": DIAL, "stone": STONE, "mark": WHITE}
        )
        if k % 2:
            numerals(w, w.len / 2, low + 11.55, 0.78)


def library(h, p):
    """The belt course, the fans in the round windows, the pillared door level with the walk, and
    what stands before it."""
    m, a, z = h.m, h.main, h.low + h.base
    for s in houses.SIDES:
        w = Wall(m, h.xy(*a.side(s)[0]), h.xy(*a.side(s)[1]), h.mats)
        q, row = z + 3.55, h.look["windows"].get("left", {}).get("1", []) if s == "s" else []
        ends = [-0.06, *(w.len * at + k * (more["w"] / 2 + 0.12) for at, _, more in row
                         for k in (-1, 1)), w.len + 0.06]  # fmt: skip
        for c, d in zip(ends[::2], ends[1::2], strict=True):  # it stops at the tall windows
            w.slab(c, d, q, q + 0.2, 0.06, "trim")
        eave = h.low + a.low
        for k in range(round(w.len / 0.3)):  # the small teeth under the brackets
            w.flat(0.3 * k + 0.07, 0.3 * k + 0.23, eave - 0.62, eave - 0.48, "trim", 0.05)
    w = Wall(m, h.xy(*a.side("e")[0]), h.xy(*a.side("e")[1]), h.mats)
    floor = z + h.storey(None)
    for at, _, more in h.look["windows"]["front"]["2"]:
        s, r = w.len * at, more["w"] / 2
        top = floor + more["sill"] + more["h"] - r
        sides.ring(w, s, top, r, 0.24, "wall", n=14, out=0.05)
        for k in range(1, 6):  # the fan
            c, d = math.cos(math.pi * k / 6), math.sin(math.pi * k / 6)
            x, y = 0.022 * d, 0.022 * c
            w.m.poly([w.at(s + x, top - y, -0.1), w.at(s + r * c + x, top + r * d - y, -0.1),
                      w.at(s + r * c - x, top + r * d + y, -0.1), w.at(s - x, top + y, -0.1)],
                     h.mats["casing"])  # fmt: skip
        sides.ring(w, s, top, r * 0.45, 0.04, "casing", n=10, out=-0.1)
        foot = floor + more["sill"]
        w.slab(s - r, s + r, foot - 0.75, foot - 0.2, 0.04, "trim")
    mid, face = 10.75, a.side("e")[0][0]
    # seen from the street its left end is the southern one
    ends = h.xy(face, mid - 1.9), h.xy(face, mid + 1.9)
    front(m, *ends, 2.2, z, z + 3.15, 0.8, 2, 0.19, (STONE, STONE, STONE, h.mats["roof"]))
    w = Wall(m, h.xy(face + 2.2, mid - 1.9), h.xy(face + 2.2, mid + 1.9),
             h.mats | {"cut": looks.paint("#8f8570")})  # fmt: skip
    write(w, "GLEN RIDGE LIBRARY", 0.17, w.len / 2, z + 2.86, "cut", 0.01, face="DejaVu Serif")
    w = Wall(m, *ends, h.mats | {"stone": STONE})
    for s in (0.0, 3.4):
        w.slab(s, s + 0.4, z, z + 2.65, 0.12, "stone")
    lantern(w, 1.9 - 1.35, z + 1.8)
    walk = [h.xy(face, mid - 1.9), h.xy(face + 2.3, mid - 1.9), h.xy(face + 2.3, mid + 1.9),
            h.xy(face, mid + 1.9)]  # fmt: skip
    m.prism(walk, min(p.z(*q) for q in walk) - 0.3, z - 0.01, STONE)
    with m.inferred():
        beside(h, p, face, mid, z)


def beside(h, p, face, mid, z):
    """The white piers with their beams right of the door, the boxes for returned books, benches,
    the brown stone wall of the lawn next door, the town's board at the crossing."""
    m = h.m
    for y in (mid + 3.2, mid + 5.4, mid + 7.6):
        m.box(h.xy(face + 2.6, y), h.u, (0.2, 0.2), z - 0.6, z + 2.6, WHITE)
        m.box(h.xy(face + 1.3, y), h.u, (1.6, 0.08), z + 2.6, z + 2.8, WHITE, bottom=True)
    m.box(h.xy(face + 2.6, mid + 5.4), h.u, (0.16, 2.6), z + 2.42, z + 2.6, WHITE, bottom=True)
    m.box(h.xy(face + 2.6, mid + 5.4), h.u, (0.14, 2.2), z - 0.6, z + 0.6, h.mats["wall"])
    for y in (mid - 3.4, mid - 4.8):
        q = h.xy(face + 4.6, y)
        g = p.z(*q)
        m.box(q, h.u, (0.4, 0.5), g - 0.1, g + 1.35, looks.paint("#d3d5d3"))
        e = h.xy(face + 5.0, y - 0.5), h.xy(face + 5.0, y + 0.5)
        w = Wall(m, *e, {"sign": looks.paint("#2f5a78"), "slot": IRON})
        w.flat(0.12, 0.88, g + 0.35, g + 0.8, "sign", 0.012)
        w.flat(0.2, 0.8, g + 1.0, g + 1.12, "slot", 0.012)
    for x, y in ((4.4, mid + 3.9), (4.5, mid + 6.6)):
        cafe(m, h, h.xy(face + x, y), p.z)
    for y in (mid - 6.6, mid + 9.6):
        q, r = h.xy(face + 5.0, y - 0.8), h.xy(face + 5.0, y + 0.8)
        garden.bench(m, q, r, p.z(*q), WHITE, 1)
    for k in range(11):
        c = h.xy(27.4, 22.0 + 2.0 * k)
        g = p.z(*c)
        m.box(c, h.u, (0.22, 1.02), g - 0.6, g + 0.75, BROWN)
        m.box(c, h.u, (0.28, 1.04), g + 0.75, g + 0.87, SHADE, bottom=True)
    c = h.xy(27.4, 20.7)
    m.box(c, h.u, (0.36, 0.36), p.z(*c) - 0.6, p.z(*c) + 1.05, BROWN)
    m.box(c, h.u, (0.42, 0.42), p.z(*c) + 1.05, p.z(*c) + 1.18, SHADE, bottom=True)
    c = h.xy(12.0, -27.0)
    g = p.z(*c)
    garden.bed(m, [h.xy(x, y) for x, y in ((9.6, -28.4), (14.4, -28.4), (14.4, -25.8),
                                           (9.6, -25.8))], p.z)  # fmt: skip
    for x in (10.3, 13.7):
        q = h.xy(x, -26.2)
        garden.bush(m, q, p.z(*q), 0.55, 0.8)
    for x in (-1.5, 1.5):
        m.box((c[0] + h.u[0] * x, c[1] + h.u[1] * x), h.u, (0.08, 0.08), g - 0.2, g + 1.95, RED)
    m.box(c, h.u, (1.44, 0.06), g + 0.55, g + 1.9, WHITE, bottom=True)
    for way in (1, -1):
        e = [h.xy(12.0 + 1.44 * k * way, -27.0 - 0.065 * way) for k in (-1, 1)]
        w = Wall(m, *e, {"red": RED, "ink": IRON})
        write(w, "GLEN RIDGE", 0.27, 1.44, g + 0.72, "ink", 0.01, face="DejaVu Serif")
        sides.ring(w, 1.44, g + 1.12, 0.52, 0.035, "ink", n=14, out=0.01)
        w.flat(1.4, 1.48, g + 1.15, g + 1.4, "ink", 0.012)
        w.flat(1.35, 1.53, g + 1.33, g + 1.55, "red", 0.014)


def cafe(m, h, c, ground):
    """A round table with two chairs on the terrace."""
    z = ground(*c)
    m.prism(ring(c, 0.4, 12, 0), z + 0.7, z + 0.74, IRON, bottom=True)
    m.box(c, h.u, (0.04, 0.04), z, z + 0.7, IRON)
    for k in (-1, 1):
        q = (c[0] + h.v[0] * 0.75 * k, c[1] + h.v[1] * 0.75 * k)
        m.box(q, h.u, (0.21, 0.21), z + 0.42, z + 0.46, IRON, bottom=True)
        for i in (-1, 1):
            for j in (-1, 1):
                leg = [q[n] + 0.18 * (i * h.u[n] + j * h.v[n]) for n in (0, 1)]
                m.box(leg, h.u, (0.015, 0.015), z, z + 0.42, IRON)
        back = (q[0] + h.v[0] * 0.2 * k, q[1] + h.v[1] * 0.2 * k)
        m.box(back, h.u, (0.21, 0.015), z + 0.55, z + 0.9, IRON, bottom=True)


def build(m, p):
    for b in p.d["buildings"]:
        if b["id"] not in IDS:
            continue
        known = TABLE[b["id"]]
        b = b | OWN.get(b["id"], {})
        h = houses.House(m, b, looks.home_mats(b, known), p.z)
        if b["id"] != HALL:
            h.sill_steps = lambda _: None
        with m.inferred(looks.guessed(b, known).__contains__):
            h.build(2)
        flat_roofs(h)
        if b["id"] == HALL:
            entrance(h)
            stones(h)
            tower(h)
            forecourt(h, p)
            c = h.xy(18.4, 19.0)
            m.box(c, h.u, (0.5, 0.5), h.low + 7.5, h.low + 11.4, h.mats["wall"])
        elif b["id"] == LIBRARY:
            library(h, p)
        else:
            garages(h)
            police(h)
        if h.doorway:
            p.homes.append((b["id"], *h.doorway))
        p.fronts += h.fronts
