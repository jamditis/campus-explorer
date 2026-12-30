"""Franklin Street Residence Hall (2014), 41 Broad Street: a long wedge of brick between Broad and
Franklin Streets with a round corner of glass at the green.

The bays along both streets are measured on the architect's elevations (Schier + Lesser, shown to
the township), corrected by the builder's photographs of the finished house. Where the walls, the
round corner, the roofs and the court stand is from the 2023 scan; the map's outline is up to two
metres off. UNVERIFIED: the south wall, the court's walls, and what hangs on the piers now.
"""

import math

import garden
import letters
from forms import turned
from houseparts import clad, wall, win
from quad import Frame
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
from shapes import cdt
from techcenter import GLASS

ID = "786595789"
L = 39.4  # the walk at the green; heights below are over it
CREAM = ("limestone", "wall_efe3c6", "#efe3c6")
BRICK = ("brick", "wall_c08a74", "#c08a74")
METAL = ("metal", "wall_a9aeb2", "#a9aeb2")
WHITE = ("metal", "trim_f0efe9", "#f0efe9")
DARK = ("metal", "trim_3a3732", "#3a3732")
RED = ("fabric", "banner_a8202c", "#a8202c")
FLAT = ("concrete", "roof_d8d2bf", "#d8d2bf")
MATS = {"wall": BRICK, "cream": CREAM, "case": WHITE, "sash": WHITE, "glass": GLASS, "panel": METAL,
        "dark": DARK, "red": RED, "white": WHITE}  # fmt: skip
C, R, RIM = (25.0, -190.2), 4.4, 5.8  # the round corner, its wall and the disc over it
# the walls behind the bays, their outside to the right: Broad Street from the green to the south,
# Franklin Street from the south to the green
BROAD, FRANKLIN = ((20.87, -191.4), (11.5, -255.5)), ((60.3, -257.3), (29.09, -191.45))
CORNER = (53.3, -260.0)
OUT, BAND = 0.6, 0.7  # how far the brick blocks and the cream band stand before them
FOOT, HEAD, LOW, TOP, ROOF = 3.1, 4.4, 14.3, 15.0, 13.85
STOREYS = (5.4, 8.6, 11.85)
ARCADE, HALL = 1.7, 2.3  # how deep the open walk on Broad Street and the entrance are
# along Broad Street: what each bay is, from where to where
WEST = [("strip", 1.2, 5.8), ("block", 6.5, 13.7), ("strip", 14.8, 19.8), ("block", 20.9, 28.2),
        ("strip", 29.2, 34.2), ("block", 35.2, 42.6), ("narrow", 43.5, 45.0), ("block", 46.0, 53.4),
        ("glass", 53.7, 57.7), ("blank", 58.0, 64.8)]  # fmt: skip
EAST = [("slot", 0.0, 3.1), ("narrow", 3.9, 5.3), ("block", 6.4, 13.7), ("strip", 14.7, 19.7),
        ("block", 20.7, 28.1), ("strip", 29.1, 34.1), ("block", 35.2, 42.5), ("strip", 43.5, 48.5),
        ("block", 49.6, 56.9), ("strip", 58.0, 62.9), ("narrow", 64.7, 66.2),
        ("glass", 68.0, 71.4)]  # fmt: skip
HEDGES = ((15.2, 27.0), (33.2, 45.0), (45.8, 57.2))  # on photographs of 2013 and 2023
PIERS = (0.8, 6.8, 13.4, 21.2, 27.8, 35.6, 42.2, 46.4, 53.0, 57.6)
COURT = [(23.0, -244.6), (41.0, -247.2), (43.9, -243.6), (35.7, -228.0), (32.0, -230.5)]


def frame(m=None):
    return Frame(m, (0.0, 0.0), 0.0)


class Side:
    """One long wall: places along it (s) and before it (out)."""

    def __init__(self, f, line):
        self.f, self.w = f, wall(f, *line, MATS)
        self.len = self.w.len

    def at(self, s, out=0.0):
        return self.w.at(s, 0, out)[:2]

    def part(self, a, b, fields, wins=(), **more):
        """A piece of wall from a to b, each (s, out)."""
        fields = [(L + z0, L + z1, mat) for z0, z1, mat in fields]
        for q in wins:
            q.z0, q.z1 = q.z0 + L, q.z1 + L
        # the sides of a hole are in the stuff of its wall
        mats = MATS if any(q[2] == "wall" for q in fields) else MATS | {"wall": CREAM}
        return clad(self.f, self.at(*a), self.at(*b), mats, fields, wins, wide=0.06, **more)

    def slab(self, s0, s1, z0, z1, out, mat, back=0.0):
        self.w.slab(s0, s1, L + z0, L + z1, out, mat, back)

    def shade(self, s0, s1, z):
        """A sunshade of four slats on arms over a window."""
        for k in range(4):
            self.slab(s0, s1, z, z + 0.05, 0.32 + 0.27 * k, "white", 0.2 + 0.27 * k)
        for s in (s0, (s0 + s1) / 2 - 0.04, s1 - 0.08):
            self.slab(s, s + 0.08, z - 0.05, z, 1.13, "white")


def outline():
    ring = [*BROAD, CORNER, *FRANKLIN]
    return Polygon(ring)


def open_walks():
    """The walk behind the pillars of Broad Street, and the open entrance on Franklin Street."""
    west, east = Side(frame(), BROAD), Side(frame(), FRANKLIN)

    def q(w, a, b, deep):
        return Polygon([w.at(a, BAND), w.at(b, BAND), w.at(b, -deep), w.at(a, -deep)])

    return unary_union([q(west, 0, 58.0, ARCADE), q(east, 57.8, east.len, HALL)])


def footprint():
    west, east = Side(frame(), BROAD), Side(frame(), FRANKLIN)
    fronts = [
        Polygon([w.at(0), w.at(w.len), w.at(w.len, BAND), w.at(0, BAND)]) for w in (west, east)
    ]
    drum = Point(C).buffer(R)
    whole = unary_union([outline(), *fronts, drum])
    return unary_union([whole.difference(open_walks()), drum]).buffer(0)


def plaza():
    west = Side(frame(), BROAD)  # and the strip to the walk, which the map has as the house
    strip = Polygon([west.at(*q) for q in ((0, 0), (west.len, 0), (west.len, 2.4), (0, 2.4))])
    east = Side(frame(), FRANKLIN)  # concrete to the wall here too
    front = Polygon([east.at(*q) for q in ((0, 0), (east.len, 0), (east.len, 2.8), (0, 2.8))])
    return unary_union([open_walks().buffer(0.4), strip, front])


def bay(w, kind, s0, s1):
    """One bay of the three upper floors. The wall behind is drawn from bay to bay."""
    mid = (s0 + s1) / 2
    if kind in ("strip", "narrow", "glass"):
        a, b = s0 - 0.35, s1 + 0.35
        if kind == "glass":
            wins = [win(mid, s1 - s0 - 0.1, 4.6, 13.0, (4 if s1 - s0 > 3.6 else 3, 8))]
        else:
            wide, panes = (4.0, (4, 1)) if kind == "strip" else (1.3, (2, 1))
            wins = [win(mid - a, wide, z, z + 1.45, panes) for z in STOREYS]
        if kind == "glass":
            wins[0].s = mid - a
        p = w.part((a, 0), (b, 0), [(HEAD, LOW, "wall")], wins)
        if kind != "glass":
            half = wide / 2 + 0.06
            for z0, z1 in ((HEAD, 5.32), (6.95, 8.52), (10.15, 11.77)):
                p.flat(mid - a - half, mid - a + half, L + z0, L + z1, "panel", 0.03)
                for k in range(1, round((z1 - z0) / 0.2)):  # the ribs of the metal
                    z = L + z0 + 0.2 * k
                    p.flat(mid - a - half, mid - a + half, z, z + 0.02, "dark", 0.034)
            for z in STOREYS:
                w.shade(mid - half - 0.3, mid + half + 0.3, z + 1.62)
        return a, b
    fields = [(HEAD, 11.9, "wall"), (11.9, 14.4, "cream")]
    wins = []
    if kind == "slot":
        wins = [win(mid - s0, 0.8, 4.6, 13.4, (1, 8))]
    if kind == "block":
        for s in (1.95, s1 - s0 - 1.95):
            wins += [win(s, 1.3, 4.75, 10.3, (2, 5)), win(s, 1.1, 12.4, 13.8, (2, 1))]
    p = w.part((s0, OUT), (s1, OUT), fields, wins)
    w.part((s0, 0), (s0, OUT), fields)
    w.part((s1, OUT), (s1, 0), fields)
    w.slab(s0 - 0.1, s1 + 0.1, 11.8, 12.0, OUT + 0.12, "cream")
    w.slab(s0 - 0.45, s1 + 0.45, 14.4, 14.85, OUT + 0.95, "cream", -0.5)
    w.slab(s0 - 0.2, s1 + 0.2, 14.25, 14.4, OUT + 0.4, "cream", -0.1)
    for s in (s0 + 0.1, mid - 0.14, s1 - 0.38):  # the brackets under the eaves
        w.slab(s, s + 0.28, 13.95, 14.4, OUT + 0.8, "cream", OUT)
        w.slab(s, s + 0.28, 13.6, 13.95, OUT + 0.4, "cream", OUT)
    if kind == "block":
        for s in (1.95, s1 - s0 - 1.95):
            p.slab(s - 0.8, s + 0.8, L + 10.32, L + 10.52, 0.1, "cream")
    return s0, s1


def upper(w, bays):
    last = 0.0
    for kind, s0, s1 in bays:
        a, b = bay(w, kind, s0, s1)
        w.part((last, 0), (a, 0), [(HEAD, LOW, "wall")]) if a - last > 0.02 else None
        last = b
    if w.len - last > 0.02:
        w.part((last, 0), (w.len, 0), [(HEAD, LOW, "wall")])
    # the parapet: high behind the blocks, lower beside the round corner
    blocks = [q for q in bays if q[0] == "block"]
    a, b = blocks[0][1], blocks[-1][2]
    for s0, s1, top in ((0, a, 14.5), (a, b, TOP), (b, w.len, 14.5)):
        parapet(w, s0, s1, top)
    # the cream band over the ground floor
    w.slab(0, w.len, FOOT, HEAD - 0.12, BAND, "cream", -0.02)
    w.slab(0, w.len, HEAD - 0.12, HEAD + 0.04, BAND + 0.12, "cream")


def parapet(w, s0, s1, top):
    if s1 - s0 < 0.05:
        return
    ring = [w.at(s0, -0.02), w.at(s1, -0.02), w.at(s1, -0.35), w.at(s0, -0.35)]
    w.f.m.prism(ring[::-1], L + ROOF - 0.05, L + top, BRICK)
    w.slab(s0, s1, top - 0.02, top + 0.1, 0.06, "cream", -0.42)


def pillar(w, s):
    w.slab(s - 0.38, s + 0.38, -1.2, FOOT, BAND - 0.02, "cream", -0.1)
    w.slab(s - 0.48, s + 0.48, -1.2, 0.8, BAND + 0.08, "cream", -0.2)


def broad(f, w):
    """The ground floor on Broad Street: square pillars, an open walk, shop glass behind it."""
    for s in PIERS:
        pillar(w, s)
    stops = [0.0, *PIERS[1:]]
    wins = []
    for a, b in zip(stops, stops[1:], strict=False):
        wide = b - a - 1.1
        if wide > 1.2:
            wins.append(win((a + b) / 2, wide, 0.15, 2.75, (max(2, round(wide / 1.15)), 2)))
    p = w.part((0, -ARCADE), (58.0, -ARCADE), [(-1.0, FOOT, "cream")], wins)
    for s in (17.5, 31.9, 44.3, 55.3):  # the shops' glass doors
        for k in (-0.92, 0.02):
            p.slab(s + k, s + k + 0.9, L - 0.6, L + 2.2, 0.05, "white")
            p.flat(s + k + 0.09, s + k + 0.81, L - 0.35, L + 2.1, "glass", 0.06)
    soffit(f, w, 0, 58.0, ARCADE)
    w.part((58.0, -ARCADE), (58.0, BAND), [(-1.0, FOOT, "cream")])
    p = w.part((58.0, BAND), (w.len, BAND), [(-1.2, FOOT, "cream")])
    p.slab(0, p.len, L - 1.2, L + 0.55, 0.06, "cream")
    p.slab(0.9, 2.0, L - 0.5, L + 1.75, 0.03, "panel")
    p.flat(0.98, 1.92, L - 0.45, L + 1.67, "cream", 0.04)
    w.part((w.len, BAND), (w.len, 0), [(-1.2, FOOT, "cream")])


def soffit(f, w, a, b, deep):
    pts = [w.at(a, BAND), w.at(b, BAND), w.at(b, -deep), w.at(a, -deep)]
    f.face([(*p, L + FOOT) for p in pts], CREAM, (0, 0, -1))


def franklin(f, w):
    """The ground floor on Franklin Street: the garage and its louvres, windows, the entrance."""
    louvres = [win(s, 1.5, 1.35, 2.75, (1, 1)) for s in (8.0, 16.6, 21.4, 25.6, 35.0, 38.6)]
    doors = [win(s, 4.8, -0.35, 2.85, (1, 1)) for s in (12.1, 30.1)]
    clear = [win(s, 1.8, 0.7, 2.85, (2, 2)) for s in (43.0, 47.8, 51.2, 55.2)]
    w.part((0, 0), (0, BAND), [(-0.8, FOOT, "cream")])
    p = w.part((0, BAND), (57.8, BAND), [(-0.8, FOOT, "cream")], [*louvres, *doors, *clear])
    for q in louvres:
        for k in range(11):
            z = q.z0 + 0.04 + 0.125 * k
            p.flat(q.s - 0.7, q.s + 0.7, z, z + 0.08, "panel", -0.04)
    for q in doors:
        p.flat(q.s - 2.35, q.s + 2.35, q.z0, q.z1 - 0.05, "panel", -0.045)
        for k in range(1, 8):
            p.flat(q.s - 2.35, q.s + 2.35, q.z0 + 0.4 * k, q.z0 + 0.4 * k + 0.03, "dark", -0.04)
    for a, b in ((0, 9.6), (14.6, 27.6), (32.6, 57.8)):
        p.slab(a, b, L - 0.8, L + 0.5, 0.06, "cream")
    w.part((57.8, BAND), (57.8, -HALL), [(-0.8, FOOT, "cream")])
    ways = [win(4.0, 3.2, 0.4, 2.85, (3, 2)), win(10.4, 4.6, 0.02, 2.85, (4, 2))]
    p = w.part((57.8, -HALL), (w.len, -HALL), [(-0.8, FOOT, "cream")], ways)
    for k in (-0.97, 0.02):  # the entrance doors
        p.slab(10.4 + k, 10.4 + k + 0.95, L + 0.02, L + 2.25, 0.05, "white")
        p.flat(10.5 + k, 10.4 + k + 0.85, L + 0.25, L + 2.12, "glass", 0.06)
    soffit(f, w, 57.8, w.len, HALL)
    for s in (58.3, 64.7, 71.0):
        pillar(w, s)
    letters.write(w.w, "FRANKLIN STREET RESIDENCE HALL", 0.42, 64.9, L + 3.45, "dark", BAND + 0.03)


def signs(w):
    """On Broad Street: the college's name and badge, the test center, the red banners."""
    c, z, out = 60.0, L + 9.6, OUT + 0.03
    disc = [w.w.at(c + 0.62 * math.cos(t), z + 0.62 * math.sin(t), out)
            for t in (2 * math.pi * k / 24 for k in range(24))]  # fmt: skip
    w.f.m.poly(disc, WHITE)
    for a, z0, z1 in ((0.24, -0.45, 0.0), (0.19, 0.0, 0.3)):  # the tower of Seibert Hall
        w.w.flat(c - a, c + a, z + z0, z + z1, "red", out + 0.01)
    spire = [w.w.at(c + s, z + h, out + 0.01) for s, h in ((-0.15, 0.3), (0.15, 0.3), (0.02, 0.8))]
    w.f.m.poly(spire, RED)
    for text, up in (("BLOOMFIELD", 0.06), ("COLLEGE", -0.42)):
        letters.write(w.w, text, 0.36, 62.55, z + up, "white", out)
    w.slab(54.0, 57.2, 3.25, 4.15, BAND + 0.06, "cream", BAND)
    for text, up in (("TEST CENTER @", 3.75), ("BLOOMFIELD COLLEGE", 3.38)):
        letters.write(w.w, text, 0.23, 55.6, L + up, "red", BAND + 0.075)
    with w.f.m.inferred():
        for s in (7.0, 21.4, 35.7, 46.5, 53.0):
            w.slab(s, s + 0.04, 4.9, 8.0, OUT + 0.95, "red", OUT + 0.12)
            for z in (4.85, 8.0):
                w.slab(s - 0.01, s + 0.05, z, z + 0.05, OUT + 1.0, "dark", OUT)


def drum(m, body):
    """The round corner: 48 sides, two of glass and one pier in turn."""
    n = 48
    ring = lambda r: [(C[0] + r * math.cos(2 * math.pi * k / n), C[1] + r * math.sin(2 * math.pi * k / n))  # noqa: E731, E501
                      for k in range(n)]  # fmt: skip
    out, back = ring(R), ring(R - 0.14)
    lines = [LineString((out[k], out[(k + 1) % n])) for k in range(n)]
    seen = {
        low: [k for k in range(n) if not shape.contains(lines[k])]
        for low, shape in ((True, body.difference(open_walks().buffer(0.05))), (False, body))
    }

    def quad(a, b, z0, z1, mat):
        m.poly([(*a, L + z0), (*b, L + z0), (*b, L + z1), (*a, L + z1)], mat)

    def bar(k, r, z0, z1, half=0.035):
        t = 2 * math.pi * k / n
        c = (C[0] + r * math.cos(t), C[1] + r * math.sin(t))
        m.box(c, (-math.sin(t), math.cos(t)), (half, 0.03), L + z0, L + z1, WHITE, True)

    def solid(z0, z1, mat, r=None):
        q = ring(r) if r else out
        for k in seen[z0 < FOOT]:
            quad(q[k], q[(k + 1) % n], z0, z1, mat)

    def glazed(z0, z1, mat, lines):
        free = seen[z0 < FOOT]
        for k in free:
            a, b = out[k], out[(k + 1) % n]
            c, d = back[k], back[(k + 1) % n]
            if k % 3 == 2:
                quad(a, b, z0, z1, mat)
                quad(b, d, z0, z1, mat)
                quad(c, a, z0, z1, mat)
                continue
            quad(c, d, z0, z1, GLASS)
            m.poly([(*a, L + z0), (*b, L + z0), (*d, L + z0), (*c, L + z0)], CREAM)
            m.poly([(*c, L + z1), (*d, L + z1), (*b, L + z1), (*a, L + z1)], CREAM)
            p, q = ring(R - 0.09)[k], ring(R - 0.09)[(k + 1) % n]
            for z in (z0, *lines, z1 - 0.07):
                quad(p, q, z, z + 0.07, WHITE)
        for k in range(n):
            if (k % 3 == 1 and k in free) or (k % 3 != 1 and (k in free or (k - 1) % n in free)):
                bar(k, R - 0.09, z0, z1)

    solid(-1.2, 0.25, CREAM, R + 0.06)
    turned(m, C, [(R + 0.06, L + 0.25), (R, L + 0.32)], CREAM, n)
    glazed(0.3, 3.0, CREAM, (0.95,))
    solid(3.0, 4.35, CREAM)
    solid(4.5, 4.75, BRICK)
    glazed(4.75, 11.1, BRICK, (5.35, 6.95, 8.4, 9.9))
    solid(11.1, 11.6, CREAM, R + 0.05)
    glazed(11.6, 13.0, BRICK, ())
    solid(13.0, 13.25, CREAM, R + 0.04)
    solid(13.25, 14.1, BRICK)
    for profile in (((R, 4.3), (R + 0.4, 4.34), (R + 0.4, 4.46), (R, 4.52)),
                    ((R, 11.08), (R + 0.05, 11.1)), ((R + 0.05, 11.6), (R, 11.62)),
                    ((R, 14.05), (R + 0.1, 14.1), (R + 0.1, 14.95), (R + 0.3, 15.05),
                     (R + 0.3, 15.3), (R + 0.55, 15.45), (RIM - 0.1, 15.5), (RIM, 15.58),
                     (RIM, 16.0), (3.5, 16.0), (3.5, ROOF + 0.1), (0.0, ROOF + 0.1))):  # fmt: skip
        turned(m, C, [(r, L + z) for r, z in profile], CREAM, n)
    for k in range(16):  # the brackets under the disc, a sunshade over each tall window
        t = 2 * math.pi * (3 * k + 1) / n
        u, v = (math.cos(t), math.sin(t)), (-math.sin(t), math.cos(t))
        at = lambda r, s, z: (C[0] + u[0] * r + v[0] * s, C[1] + u[1] * r + v[1] * s, L + z)  # noqa: E731, B023, E501
        side = [(R + 0.08, 14.55), (RIM - 0.35, 15.3), (RIM - 0.35, 15.52), (R + 0.08, 15.4)]
        for s in (-0.09, 0.09):
            face = [at(r, s, z) for r, z in side]
            m.poly(face if s < 0 else face[::-1], CREAM)
        for (r0, z0), (r1, z1) in ((side[0], side[1]), (side[1], side[2])):
            m.poly([at(r0, -0.09, z0), at(r0, 0.09, z0), at(r1, 0.09, z1), at(r1, -0.09, z1)][::-1],
                   CREAM)  # fmt: skip
        if (3 * k + 1) % n not in seen[False]:
            continue
        for r in (0.35, 0.62, 0.89):
            m.box(at(R + r, 0, 0)[:2], v, (0.62 + 0.14 * r, 0.06), L + 11.3, L + 11.36, WHITE, True)
        for s in (-0.5, 0.5):
            m.box(at(R + 0.48, s, 0)[:2], u, (0.48, 0.035), L + 11.24, L + 11.3, WHITE, True)


def roofs(f):
    m, court = f.m, Polygon(COURT)
    for t in cdt(outline().difference(court.buffer(0.5, join_style="mitre"))):
        m.poly([(*p, L + ROOF) for p in t], FLAT)
    rim = court.buffer(0.5, join_style="mitre")
    for t in cdt(rim.difference(court)):
        m.poly([(*p, L + TOP) for p in t], CREAM)
    for shape, z0, sign in ((rim, ROOF, 1), (court, 11.0, -1)):
        ring = list(shape.exterior.coords)[:-1]
        ring = ring if shape.exterior.is_ccw else ring[::-1]
        for a, b in zip(ring, ring[1:] + ring[:1], strict=True):
            a, b = (a, b)[::sign]
            m.poly([(*a, L + z0), (*b, L + z0), (*b, L + TOP), (*a, L + TOP)], BRICK)
    for t in cdt(court):
        m.poly([(*p, L + 11.0) for p in t], FLAT)
    # air handlers and stair heads on the roof
    for at, turn, half, top in (((36.8, -216.8), 116, (2.7, 2.3), 18.9), ((41.6, -226.6), 116,
        (4.0, 1.7), 18.2), ((30.4, -224.2), 14, (3.2, 2.2), 16.4), ((29.2, -216.0), 100,
                                                                    (3.1, 1.8), 15.8)):  # fmt: skip
        t = math.radians(turn)
        m.box(at, (math.cos(t), math.sin(t)), half, L + ROOF, L + top, METAL)


def building(m, ground):
    f = frame(m)
    west, east = Side(f, BROAD), Side(f, FRANKLIN)
    upper(west, WEST)
    upper(east, EAST)
    broad(f, west)
    franklin(f, east)
    signs(west)
    drum(m, outline())
    roofs(f)
    with m.inferred():
        for line in ((BROAD[1], CORNER), (CORNER, FRANKLIN[0])):
            w = Side(f, line)
            wins = [win(s, 1.3, z, z + 1.45, (2, 1)) for z in STOREYS[1:]
                    for s in (6, 12, 18, 24, 30, 36) if w.len > 20]  # fmt: skip
            w.part((0, 0), (w.len, 0), [(-1.2, FOOT, "cream"), (FOOT, LOW, "wall")], wins)
            parapet(w, 0, w.len, TOP)


def before(m, ground):
    """Along Franklin Street: clipped hedges at the foot of the wall, a bicycle rack in the open
    entrance."""
    w = Side(frame(m), FRANKLIN)
    for a, b in HEDGES:
        garden.hedge(m, w.at(a, BAND + 0.45), w.at(b, BAND + 0.45), ground, 0.7, 0.65)
    u = w.w.u
    for k in range(3):  # three loops of one bent pipe
        x, y = w.at(60.6 + 0.62 * k, 0.1)
        z = ground(x, y)
        for s in (-0.2, 0.2):
            m.box((x + u[0] * s, y + u[1] * s), u, (0.03, 0.03), z - 0.1, z + 0.85, DARK)
        m.box((x, y), u, (0.23, 0.03), z + 0.82, z + 0.88, DARK, True)


def build(m, p):
    building(m, p.z)
    before(m, p.z)
    here = unary_union([footprint(), open_walks()]).buffer(1.2)
    p.d["trees"] = [t for t in p.d["trees"] if not here.contains(Point(t[:2]))]
