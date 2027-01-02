"""Franklin Street Residence Hall (2014), 41 Broad Street: a long wedge of brick between Broad and
Franklin Streets with a round corner of glass at the green.

The bays along both streets are measured on the architect's elevations (Schier + Lesser, shown to
the township), corrected by the builder's photographs of the finished house. Where the walls, the
round corner, the roofs and the court stand is from the 2023 scan; the map's outline is up to two
metres off. Colours, the ground floor, the end wall and the court as seen by eye in October 2026.
UNVERIFIED: the long south wall, where the openings of the garage lie, the pipes on the roof.
"""

import math

import garden
import letters
from forms import turned
from houseparts import clad, rod, wall, win
from quad import Frame
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
from shapes import cdt

ID = "786595789"
L = 39.4  # the walk at the green; heights below are over it
# plaster, not stone: stone in the shade turns olive on the screen, and these walls are a warm cream
CREAM = ("plaster", "wall_fbe6cf", "#fbe6cf")
PALE = ("plaster", "wall_fdf4e8", "#fdf4e8")  # the shelf over the ground floor
SAND = ("plaster", "wall_ecd3b6", "#ecd3b6")  # the base course and the joints
TAN = ("plaster", "wall_c9ae8a", "#c9ae8a")
BRICK = ("brick", "wall_b98270", "#b98270")
METAL = ("metal", "wall_eef0f1", "#eef0f1")
RIB = ("metal", "trim_b4babf", "#b4babf")
STEEL = ("metal", "trim_fafcff", "#fafcff")
WHITE = ("metal", "trim_f7f6f1", "#f7f6f1")
GLASS = ("glass", "window_blue", "#1f4a7c")
DARK = ("metal", "trim_3a3732", "#3a3732")
RED = ("fabric", "banner_a8202c", "#a8202c")
POSTER = ("fabric", "banner_6b1f28", "#6b1f28")
FRAME = ("metal", "trim_2f5f8f", "#2f5f8f")
BOARD = ("plaster", "wall_d3d8c8", "#d3d8c8")
BRONZE = ("metal", "trim_8d8475", "#8d8475")
BRONZE_RIM = ("metal", "trim_5f594f", "#5f594f")
FLAT = ("concrete", "roof_ffffff", "#ffffff")
PAVED = ("concrete", "paving_b9b2a6", "#b9b2a6")
TERRACE = ("concrete", "paving_c8a988", "#c8a988")
UNITS = [("metal", "trim_ece9dd", "#ece9dd"), ("metal", "trim_c9cdcf", "#c9cdcf"),
         ("metal", "trim_3fa7a3", "#3fa7a3")]  # fmt: skip
YELLOW = ("metal", "trim_e3b92c", "#e3b92c")
STONES = [("stone", f"wall_{c}", f"#{c}") for c in ("8d8378", "a0958a", "7b7067")]
SHRUB = ("grass", "SW_foliage_shrub_bf", "#4a6a35")
STRAW = ("grass", "SW_foliage_plume_bf", "#c9b98a")
MATS = {"wall": BRICK, "cream": CREAM, "case": WHITE, "sash": WHITE, "glass": GLASS, "panel": METAL,
        "dark": DARK, "red": RED, "white": WHITE, "pale": PALE, "joint": SAND, "tan": TAN,
        "rib": RIB, "steel": STEEL, "poster": POSTER, "board": BOARD, "bronze": BRONZE,
        "rim": BRONZE_RIM}  # fmt: skip
C, R, RIM = (25.0, -190.2), 4.4, 5.8  # the round corner, its wall and the disc over it
# the walls behind the bays, their outside to the right: Broad Street from the green to the south,
# Franklin Street from the south to the green
BROAD, FRANKLIN = ((20.87, -191.4), (11.5, -255.5)), ((60.3, -257.3), (29.09, -191.45))
CORNER = (53.3, -260.0)
OUT, BAND = 0.6, 0.7  # how far the brick blocks and the cream band stand before them
FOOT, HEAD, LOW, TOP, ROOF = 3.1, 4.4, 14.3, 15.0, 13.85
STOREYS = (5.4, 8.6, 11.85)
DECK = 11.0  # the terrace in the court, one storey under the roof
ARCADE, HALL = 1.7, 2.3  # how deep the open walk on Broad Street and the entrance are
# along Broad Street: what each bay is, from where to where
WEST = [("strip", 1.2, 5.8), ("block", 6.5, 13.7), ("strip", 14.8, 19.8), ("block", 20.9, 28.2),
        ("strip", 29.2, 34.2), ("block", 35.2, 42.6), ("narrow", 43.5, 45.0), ("block", 46.0, 53.4),
        ("glass", 53.7, 57.7), ("blank", 58.0, 64.8)]  # fmt: skip
EAST = [("slot", 0.0, 3.1), ("narrow", 3.9, 5.3), ("block", 6.4, 13.7), ("strip", 14.7, 19.7),
        ("block", 20.7, 28.1), ("strip", 29.1, 34.1), ("block", 35.2, 42.5), ("strip", 43.5, 48.5),
        ("block", 49.6, 56.9), ("strip", 58.0, 62.9), ("narrow", 64.7, 66.2),
        ("glass", 68.0, 71.4)]  # fmt: skip
BEDS = ((1.0, 26.8), (33.4, 36.6), (39.4, 57.0))  # planted strips along Franklin Street
MAST = (31.0, -184.3)
CROWN = 15.9  # the brick parapet over the cream box at the two south corners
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

    def joints(self, wall, s0, s1, holes, out=0.008, rows=(1.15, 1.75, 2.35, 2.95)):
        """Thin level joints on a piece of cream wall, from s0 to s1 of it, beside its windows."""
        for z in rows:
            at = s0
            for a, b in [*sorted((q.s - q.wide / 2 - 0.08, q.s + q.wide / 2 + 0.08) for q in holes
                                 if q.z0 - 0.1 < L + z < q.z1 + 0.1), (s1, s1)]:  # fmt: skip
                if a - at > 0.1:
                    wall.flat(at, a, L + z, L + z + 0.03, "joint", out)
                at = max(at, b)

    def shade(self, s0, s1, z):
        """A sunshade of four slats on arms over a window."""
        bars = [(s0, s1, z, 0.05, 0.2 + 0.27 * k, 0.32 + 0.27 * k) for k in range(4)]
        bars += [(s, s + 0.08, z - 0.05, 0.05, 0.0, 1.13)
                 for s in (s0, (s0 + s1) / 2 - 0.04, s1 - 0.08)]  # fmt: skip
        for a, b, low, tall, near, far in bars:
            self.w.slab(a, b, L + low, L + low + tall, far, "steel", near, under=False)
            ring = [self.at(*q) for q in ((a, near), (b, near), (b, far), (a, far))]
            silver_under(self.f.m, ring, L + low, self.w.n)


def silver_under(m, ring, z, way):
    """The underside of a silver bar over the street, lit as a face that looks along `way`: metal
    mirrors the sky there, and lit from the ground alone it turned brown."""
    ring = list(ring if Polygon(ring).exterior.is_ccw else ring[::-1])
    m.tris([(*p, z) for p in ring], [(0, 2, 1), (0, 3, 2)], STEEL, [(*way, 0.0)] * 4)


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


def eave(w, s0, s1, brackets, out):
    """The ledge under a cream box, and its wide eave on brackets."""
    w.slab(s0 - 0.1, s1 + 0.1, 11.8, 12.0, out + 0.12, "pale")
    w.slab(s0 - 0.45, s1 + 0.45, 14.4, 14.85, out + 0.95, "pale", -0.5)
    w.slab(s0 - 0.2, s1 + 0.2, 14.25, 14.4, out + 0.4, "cream", -0.1)
    for s in brackets:
        w.slab(s, s + 0.28, 13.95, 14.4, out + 0.8, "cream", out)
        w.slab(s, s + 0.28, 13.6, 13.95, out + 0.4, "cream", out)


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
                for k in range(1, round((z1 - z0) / 0.13)):  # the ribs of the metal
                    z = L + z0 + 0.13 * k
                    p.flat(mid - a - half, mid - a + half, z, z + 0.035, "rib", 0.034)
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
    eave(w, s0, s1, (s0 + 0.1, mid - 0.14, s1 - 0.38), OUT)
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
    ends = [q for q in bays if q[0] in ("slot", "blank")]  # the cream box at the south corner
    c, d = (0, ends[0][2]) if ends[0][0] == "slot" else (ends[0][1], w.len)
    parapet(w, c, d, CROWN)
    for s0, s1, top in ((0, a, 14.5), (a, b, TOP), (b, w.len, 14.5)):
        parapet(w, max(s0, d) if c == 0 else s0, s1 if c == 0 else min(s1, c), top)
    # the cream band over the ground floor
    w.slab(0, w.len, FOOT, HEAD - 0.12, BAND, "pale", -0.02)
    w.slab(0, w.len, HEAD - 0.12, HEAD + 0.04, BAND + 0.12, "pale")


def parapet(w, s0, s1, top):
    if s1 - s0 < 0.05:
        return
    ring = [w.at(s0, -0.02), w.at(s1, -0.02), w.at(s1, -0.35), w.at(s0, -0.35)]
    w.f.m.prism(ring[::-1], L + ROOF - 0.05, L + top, BRICK)
    w.slab(s0, s1, top - 0.02, top + 0.1, 0.06, "pale", -0.42)


def pillar(w, s):
    w.slab(s - 0.38, s + 0.38, -1.2, FOOT, BAND - 0.02, "cream", -0.1)
    w.slab(s - 0.48, s + 0.48, -1.2, 0.8, BAND + 0.08, "cream", -0.2)


def broad(f, w):
    """The ground floor on Broad Street: square pillars, an open walk, shop glass behind it, and
    under the tall window the one way in, with four steps and a ramp."""
    for s in PIERS:
        pillar(w, s)
    stops, wins, cover = [0.0, *PIERS[1:]], [], []
    for a, b in zip(stops, stops[1:], strict=False):
        wide = b - a - 1.1
        if wide > 1.2:
            wins.append(win((a + b) / 2, wide, 0.3, 2.95, (max(2, round(wide / 1.25)), 1)))
            if 42 < a < 47:
                cover.append(wins[-1])
    p = w.part((0, -ARCADE), (58.0, -ARCADE), [(-1.0, FOOT, "cream")], wins)
    for q in wins:  # a low row of panes over the large ones
        p.slab(q.s - q.wide / 2, q.s + q.wide / 2, L + 2.3, L + 2.36, 0.0, "white", -0.06)
    for q in cover:  # posters behind the glass
        half = q.wide / 2 - 0.06
        p.flat(q.s - half, q.s + half, L + 0.36, L + 2.28, "poster", -0.07)
    p.slab(55.35, 57.25, L + 0.2, L + 2.42, 0.04, "white", -0.08)
    for s in (55.45, 56.34):
        p.flat(s, s + 0.81, L + 0.45, L + 2.32, "glass", 0.045)
        p.slab(s + (0.7 if s < 56 else 0.05), s + (0.75 if s < 56 else 0.1), L + 1.0, L + 1.5, 0.1,
               "steel", 0.045)  # fmt: skip
    soffit(f, w, 0, 58.0, ARCADE)
    entry(f, w)
    w.part((58.0, -ARCADE), (58.0, BAND), [(-1.0, FOOT, "cream")])
    p = w.part((58.0, BAND), (w.len, BAND), [(-1.2, FOOT, "cream")])
    w.joints(p, 0, p.len, [win(1.45, 1.3, L - 1.2, L + 1.95)])
    for a, b in ((0, 0.8), (2.1, p.len)):
        p.slab(a, b, L - 1.2, L + 0.4, 0.05, "joint")
    p.slab(0.85, 2.05, L - 0.5, L + 1.9, 0.05, "cream")  # a steel door with a small window
    p.flat(0.95, 1.95, L - 0.4, L + 1.8, "pale", 0.055)
    p.flat(1.55, 1.75, L + 0.75, L + 1.5, "glass", 0.06)
    p.slab(1.2, 1.7, L + 2.3, L + 2.5, 0.16, "steel")
    w.part((w.len, BAND), (w.len, 0), [(-1.2, FOOT, "cream")])


def entry(f, w):
    """The landing at the test center's doors, its steps on the right, the ramp on the left."""
    floor, low, out = L + 0.26, L - 0.32, -0.45
    ring = lambda a, b, c, d: [w.at(*q) for q in ((a, c), (b, c), (b, d), (a, d))]  # noqa: E731
    f.m.prism(ring(53.4, 58.0, -ARCADE, out), low - 0.4, floor, PAVED)
    for k in range(1, 4):
        f.m.prism(ring(55.3, 57.5, out, out + 0.32 * k), low - 0.4, floor - 0.145 * k, PAVED)
    a, b, c, d = ring(46.2, 53.4, -ARCADE, out)
    f.face([(*a, low), (*b, floor), (*c, floor), (*d, low)], PAVED)
    f.face([(*d, low), (*c, low - 0.4), (*c, floor)], PAVED, (w.w.n[0], w.w.n[1], 0))
    for s0, z0, s1, z1 in ((46.2, low, 53.4, floor), (53.4, floor, 55.2, floor)):
        rail = lambda s, up, z0=z0, z1=z1, s0=s0, s1=s1: (  # noqa: E731
            *w.at(s, out - 0.05), z0 + (z1 - z0) * (s - s0) / (s1 - s0) + up)  # fmt: skip
        for up in (0.12, 0.5, 0.92):
            rod(f, rail(s0, up), rail(s1, up), 0.025, STEEL)
        for k in range(n := round((s1 - s0) / 0.9), -1, -1):
            x, y, z = rail(s0 + (s1 - s0) * k / n, 0)
            f.m.box((x, y), w.w.u, (0.025, 0.025), z, z + 0.92, STEEL)
    for s in (55.3, 57.45):
        rod(f, (*w.at(s, out), floor + 0.9), (*w.at(s, out + 1.0), low + 0.9), 0.025, STEEL)
        for o, z in ((out, floor), (out + 1.0, low)):
            f.m.box(w.at(s, o), w.w.u, (0.025, 0.025), z - 0.1, z + 0.9, STEEL)


def soffit(f, w, a, b, deep):
    pts = [w.at(a, BAND), w.at(b, BAND), w.at(b, -deep), w.at(a, -deep)]
    f.face([(*p, L + FOOT) for p in pts], CREAM, (0, 0, -1))


def franklin(f, w):
    """The ground floor on Franklin Street: the garage and its louvres, windows, the entrance."""
    louvres = [win(s, 2.6, 1.55, 2.3, (1, 1)) for s in (9.0, 17.0, 23.4)]
    roller = win(30.1, 4.8, -0.35, 2.85, (1, 1))
    clear = [win(s, 3.1, 0.5, 2.98, (4, 1)) for s in (42.6, 46.6, 50.6, 54.7)]
    w.part((0, 0), (0, BAND), [(-0.8, FOOT, "cream")])
    holes = [*louvres, roller, *clear]
    p = w.part((0, BAND), (57.8, BAND), [(-0.8, FOOT, "cream")], holes)
    for q in louvres:
        p.flat(q.s - q.wide / 2, q.s + q.wide / 2, q.z0, q.z1, "tan", -0.045)
        for k in range(6):
            z = q.z0 + 0.06 + 0.12 * k
            p.slab(q.s - q.wide / 2, q.s + q.wide / 2, z, z + 0.03, 0.0, "tan", -0.045)
    p.flat(roller.s - 2.35, roller.s + 2.35, roller.z0, roller.z1 - 0.05, "cream", -0.045)
    for k in range(1, 13):
        z = roller.z0 + 0.25 * k
        p.flat(roller.s - 2.35, roller.s + 2.35, z, z + 0.025, "tan", -0.04)
    for q in clear:  # a low row of panes over the large ones
        p.slab(q.s - q.wide / 2, q.s + q.wide / 2, L + 2.38, L + 2.44, 0.0, "white", -0.06)
    p.slab(37.4, 38.6, L - 0.3, L + 2.2, 0.05, "cream")  # a plain steel door
    p.flat(37.5, 38.5, L - 0.2, L + 2.1, "pale", 0.055)
    p.slab(38.32, 38.4, L + 0.9, L + 1.05, 0.1, "steel", 0.05)
    p.slab(13.0, 13.45, L + 2.0, L + 2.45, 0.25, "tan")  # an exhaust vent
    door = win(38.0, 1.2, L - 0.8, L + 2.25)
    w.joints(p, 0, 57.8, [*holes, door])
    for a, b in ((0, 27.6), (32.6, 37.3), (38.7, 57.8)):
        p.slab(a, b, L - 0.8, L + 0.35, 0.05, "joint")
    w.part((57.8, BAND), (57.8, -HALL), [(-0.8, FOOT, "cream")])
    ways = [win(4.0, 3.2, 0.4, 2.85, (3, 2)), win(10.4, 4.6, 0.02, 2.85, (4, 2))]
    p = w.part((57.8, -HALL), (w.len, -HALL), [(-0.8, FOOT, "cream")], ways)
    for k in (-0.97, 0.02):  # the entrance doors
        p.slab(10.4 + k, 10.4 + k + 0.95, L + 0.02, L + 2.25, 0.05, "white")
        p.flat(10.5 + k, 10.4 + k + 0.85, L + 0.25, L + 2.12, "glass", 0.06)
    soffit(f, w, 57.8, w.len, HALL)
    for s in (58.3, 64.7):
        pillar(w, s)
    # metal letters that stand on the edge of a thin canopy, clear of the band behind them
    w.slab(58.2, 71.6, FOOT, 3.24, BAND + 0.62, "pale", BAND)
    for out, mat in ((0.5, "rim"), (0.55, "bronze")):  # their thickness, their faces
        letters.write(w.w, "FRANKLIN STREET RESIDENCE HALL", 0.44, 64.9, L + 3.24, mat,
                      BAND + out, face="DejaVu Serif")  # fmt: skip


def badge(w, c, z, out):
    """The college's round badge at c with its name beside it."""
    disc = [w.w.at(c + 0.62 * math.cos(t), z + 0.62 * math.sin(t), out)
            for t in (2 * math.pi * k / 24 for k in range(24))]  # fmt: skip
    w.f.m.poly(disc, WHITE)
    for a, z0, z1 in ((0.24, -0.45, 0.0), (0.19, 0.0, 0.3)):  # the tower of Seibert Hall
        w.w.flat(c - a, c + a, z + z0, z + z1, "red", out + 0.01)
    spire = [w.w.at(c + s, z + h, out + 0.01) for s, h in ((-0.15, 0.3), (0.15, 0.3), (0.02, 0.8))]
    w.f.m.poly(spire, RED)
    for text, up in (("BLOOMFIELD", 0.06), ("COLLEGE", -0.42)):
        letters.write(w.w, text, 0.36, c + 2.55, z + up, "white", out)


def signs(w):
    """On Broad Street: the college's name and badge, the test center."""
    badge(w, 60.0, L + 9.6, OUT + 0.03)
    w.slab(53.25, 57.95, 3.27, 4.2, BAND + 0.06, "board", BAND)
    for text, up in (("TEST CENTER @", 3.78), ("BLOOMFIELD COLLEGE", 3.38)):
        letters.write(w.w, text, 0.26, 55.6, L + up, "red", BAND + 0.09)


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

    solid(-1.2, 0.25, SAND, R + 0.06)
    turned(m, C, [(R + 0.06, L + 0.25), (R, L + 0.32)], CREAM, n)
    glazed(0.3, 3.0, CREAM, (0.95,))
    solid(3.0, 4.35, PALE)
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
    for k in range(16):  # the brackets under the disc, a sunshade in two layers to the north-west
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
        if not math.radians(80) < t < math.radians(165):
            continue
        for z in (10.55, 11.3):
            for r in (0.35, 0.62, 0.89):
                wide = 0.62 + 0.14 * r
                m.box(at(R + r, 0, 0)[:2], v, (wide, 0.06), L + z, L + z + 0.06, STEEL)
                ring = [(r - 0.06, -wide), (r + 0.06, -wide), (r + 0.06, wide), (r - 0.06, wide)]
                silver_under(m, [at(R + q, s, 0)[:2] for q, s in ring], L + z, u)
            for s in (-0.5, 0.5):
                m.box(at(R + 0.48, s, 0)[:2], u, (0.48, 0.035), L + z - 0.06, L + z, STEEL)
                ring = [(0.0, s - 0.035), (0.96, s - 0.035), (0.96, s + 0.035), (0.0, s + 0.035)]
                silver_under(m, [at(R + q, t, 0)[:2] for q, t in ring], L + z - 0.06, u)


def roofs(f):
    m, court = f.m, Polygon(COURT)
    for t in cdt(outline().difference(court.buffer(0.5, join_style="mitre"))):
        m.poly([(*p, L + ROOF) for p in t], FLAT)
    rim = court.buffer(0.5, join_style="mitre")
    for t in cdt(rim.difference(court)):
        m.poly([(*p, L + TOP) for p in t], PALE)
    ring = list(rim.exterior.coords)[:-1]
    ring = ring if rim.exterior.is_ccw else ring[::-1]
    for a, b in zip(ring, ring[1:] + ring[:1], strict=True):
        m.poly([(*a, L + ROOF), (*b, L + ROOF), (*b, L + TOP), (*a, L + TOP)], CREAM)
    for t in cdt(court):
        m.poly([(*p, L + DECK) for p in t], TERRACE)
    ring = list(court.exterior.coords)[:-1]
    ring = ring[::-1] if court.exterior.is_ccw else ring  # the walls look into the court
    for k, (a, b) in enumerate(zip(ring, ring[1:] + ring[:1], strict=True)):
        wide = math.dist(a, b) - 0.8
        way = k == max(range(len(ring)), key=lambda i: math.dist(ring[i], ring[i - len(ring) + 1]))
        gap = 1.6 if way else 0.0  # the door
        wins = [win(0.4 + (wide - gap) / 2, wide - gap, L + 11.85, L + 13.3,
                    (max(2, round((wide - gap) / 1.3)), 1))] if wide > 1.5 else []  # fmt: skip
        w = clad(f, a, b, MATS | {"wall": CREAM}, [(L + DECK, L + TOP, "cream")], wins, wide=0.06)
        if way:
            s = w.len - 1.15
            w.slab(s - 0.55, s + 0.55, L + DECK, L + DECK + 2.2, 0.05, "white")
            w.flat(s - 0.45, s + 0.45, L + DECK + 0.1, L + DECK + 2.1, "glass", 0.055)
            w.slab(s - 0.95, s + 0.95, L + DECK + 2.4, L + DECK + 2.65, 1.3, "cream")
            for q in (s - 0.85, s + 0.7):
                w.slab(q, q + 0.15, L + DECK, L + DECK + 2.4, 1.25, "cream", 1.1)
    # air handlers and stair heads on the roof, and the pipes between them
    boxes = (((36.8, -216.8), 116, (2.7, 2.3), 18.9, 0), ((41.6, -226.6), 116, (4.0, 1.7), 18.2, 0),
             ((30.4, -224.2), 14, (3.2, 2.2), 16.4, 1), ((29.2, -216.0), 100, (3.1, 1.8), 15.8, 1),
             ((33.4, -210.6), 116, (1.3, 0.8), 15.5, 2))  # fmt: skip
    for at, turn, half, top, mat in boxes:
        t = math.radians(turn)
        u = (math.cos(t), math.sin(t))
        m.box(at, u, half, L + ROOF, L + top, UNITS[mat])
        m.box(at, u, (half[0] * 0.55, half[1] * 0.55), L + top, L + top + 0.25, UNITS[1])
    with m.inferred():
        pipes(f, boxes)


def pipes(f, boxes):
    """Pipes in pairs on low feet from unit to unit, risers into the units, flues and vents."""
    m, low = f.m, L + ROOF
    lines = [(boxes[a][0], boxes[b][0]) for a, b in ((0, 1), (0, 2), (2, 3), (3, 4), (0, 4))]
    lines += [((41.6, -226.6), (48.5, -240.0)), ((48.5, -240.0), (50.5, -251.0)),
              ((30.4, -224.2), (22.0, -226.5)), ((22.0, -226.5), (20.0, -240.5)),
              ((29.2, -216.0), (24.0, -205.5))]  # fmt: skip
    for p, q in lines:
        d = math.dist(p, q)
        u = ((q[0] - p[0]) / d, (q[1] - p[1]) / d)
        for off, half, mat in ((-0.32, 0.13, 1), (0.0, 0.09, 0), (0.28, 0.13, 1)):
            a, b = ((c[0] - u[1] * off, c[1] + u[0] * off, low + 0.5) for c in (p, q))
            rod(f, a, b, half, UNITS[mat])
        for k in range(1, n := max(2, round(d / 3.5))):
            c = (p[0] + u[0] * d * k / n, p[1] + u[1] * d * k / n)
            m.box(c, u, (0.06, 0.5), low, low + 0.4, UNITS[1])
    for at, turn, half, top, _ in boxes[:4]:  # up the side of a unit and over its edge
        t = math.radians(turn)
        u, v = (math.cos(t), math.sin(t)), (-math.sin(t), math.cos(t))
        for k in (-0.45, 0.1, 0.55):
            c = tuple(at[i] + u[i] * half[0] * k + v[i] * (half[1] + 0.14) for i in (0, 1))
            m.box(c, u, (0.11, 0.11), low, L + top - 0.35, UNITS[1])
            c = tuple(at[i] + u[i] * half[0] * k for i in (0, 1))
            m.prism(garden.ring_of(c, 0.22), L + top + 0.2, L + top + 0.75, UNITS[1])
    for x, y in ((26.5, -206.0), (33.0, -205.0), (19.5, -232.0), (17.5, -246.0), (45.5, -234.0),
                 (52.0, -246.5), (36.0, -252.5)):  # fmt: skip
        m.prism(garden.ring_of((x, y), 0.16), low, low + 0.7, UNITS[0])
        m.prism(garden.ring_of((x, y), 0.26), low + 0.7, low + 0.82, UNITS[1], True)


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
    fields = [(-1.2, HEAD, "cream"), (HEAD, 11.9, "wall"), (11.9, 14.4, "cream")]
    end = Side(f, (CORNER, FRANKLIN[0]))  # toward the car park
    south(end, fields, [])
    badge(end, 1.25, L + 9.9, 0.03)
    with m.inferred():
        w = Side(f, (BROAD[1], CORNER))
        south(w, fields, [win(s, 1.3, z, z + 1.45, (2, 1)) for z in (8.6, 12.3)
                          for s in (6, 12, 18, 24, 30, 36)])  # fmt: skip


def south(w, fields, wins):
    """An end wall: the cream box with its eave goes on round the corner, brick over it."""
    p = w.part((0, 0), (w.len, 0), fields, wins)
    w.joints(p, 0, w.len, [], rows=(1.15, 1.75, 2.35, 2.95, 3.55))
    n = max(2, round(w.len / 3.4))
    eave(w, 0, w.len, [0.15 + (w.len - 0.6) * k / n for k in range(n + 1)], 0.0)
    parapet(w, 0, w.len, CROWN)


def before(m, ground, props):
    """Along Franklin Street: a planted strip behind a low edge of rough stones, posts at the roller
    door, a bicycle rack in the open entrance."""
    w = Side(frame(m), FRANKLIN)
    inner, outer = BAND + 0.06, BAND + 1.2
    for a, b in BEDS:
        garden.bed(m, [w.at(*q) for q in ((a, inner), (b, inner), (b, outer), (a, outer))], ground)
        for k in range(n := round((b - a) / 0.55)):  # the edge
            at = w.at(a + (b - a) * (k + 0.5) / n, outer + 0.02 * math.sin(k * 2.3))
            m.box(at, w.w.u, (0.27, 0.11), ground(*at) - 0.1,
                  ground(*at) + 0.16 + 0.05 * math.sin(k * 1.9), STONES[k * 5 % 3])  # fmt: skip
        for k in range(int((b - a - 0.6) / 1.15)):
            s, kind = a + 0.7 + 1.15 * k, "ogl-oglo-gl"[k * 7 % 11]  # with gaps
            at = w.at(s, BAND + (0.62 if kind == "o" else 0.7))
            if kind == "o":
                garden.bush(m, at, ground(*at), 0.42, 0.75)
            elif kind == "g":
                garden.grass(m, at, ground(*at), 0.42, 0.95, SHRUB, STRAW, 26)
            elif kind == "l":
                for d in (-0.28, 0.25):
                    q = w.at(s + d, BAND + 0.75 + d * 0.5)
                    garden.bush(m, q, ground(*q), 0.24, 0.3, SHRUB)
    for s in (27.2, 33.0):
        at = w.at(s, BAND + 0.7)
        m.prism(garden.ring_of(at, 0.08), ground(*at) - 0.1, ground(*at) + 1.0, YELLOW)
    if props:  # the signal's grey mast before the round tower, its arm over Franklin Street
        props.put("signal_mast_grey", *MAST, math.radians(25), 0.4)
    u = w.w.u
    for k in range(3):  # three loops of one bent pipe
        x, y = w.at(60.6 + 0.62 * k, 0.1)
        z = ground(x, y)
        for s in (-0.2, 0.2):
            m.box((x + u[0] * s, y + u[1] * s), u, (0.03, 0.03), z - 0.1, z + 0.85, DARK)
        m.box((x, y), u, (0.23, 0.03), z + 0.82, z + 0.88, DARK, True)
    for s, out, paint in ((60.5, -0.35, POSTER), (61.6, -0.3, FRAME)):  # two bicycles at them
        bicycle(m, w.at(s, out), w.w.n, ground(*w.at(s, out)), paint)


def bicycle(m, at, u, z, paint):
    """A bicycle on its wheels, its length along u: two tyres, a frame of flat bars, the seat and
    the handlebar."""
    v = (-u[1], u[0])
    pt = lambda s, h, o: (at[0] + u[0] * s + v[0] * o, at[1] + u[1] * s + v[1] * o, z + h)  # noqa: E731

    def bar(a, b, half, mat):
        d = math.dist(a, b)
        n = (-(b[1] - a[1]) / d * half, (b[0] - a[0]) / d * half)
        ring = [(a[0] - n[0], a[1] - n[1]), (b[0] - n[0], b[1] - n[1]), (b[0] + n[0], b[1] + n[1]),
                (a[0] + n[0], a[1] + n[1])]  # fmt: skip
        for o in (-0.018, 0.018):
            m.poly([pt(*q, o) for q in (ring if o < 0 else ring[::-1])], mat)

    for c in (-0.52, 0.52):
        rim = [(c + 0.32 * math.cos(math.pi * k / 7), 0.34 + 0.32 * math.sin(math.pi * k / 7))
               for k in range(14)]  # fmt: skip
        for a, b in zip(rim, rim[1:] + rim[:1], strict=True):
            bar(a, b, 0.022, DARK)
    seat, crank, head = (-0.16, 0.8), (-0.08, 0.32), (0.36, 0.84)
    for a, b in (((-0.52, 0.34), crank), ((-0.52, 0.34), seat), (seat, crank), (seat, head),
                 (crank, (0.38, 0.74)), (head, (0.52, 0.34)), (head, (0.34, 0.98)),
                 (seat, (-0.19, 0.92))):  # fmt: skip
        bar(a, b, 0.02, paint)
    for s, h, half in ((-0.2, 0.92, (0.12, 0.06)), (0.34, 0.97, (0.02, 0.27))):
        m.box(pt(s, h, 0)[:2], u, half, z + h, z + h + 0.04, DARK, True)


def build(m, p):
    building(m, p.z)
    before(m, p.z, getattr(p, "props", None))
    # no tree in the walk round the tower
    here = unary_union([footprint(), open_walks()]).buffer(1.2) | Point(C).buffer(R + 5)
    p.d["trees"] = [t for t in p.d["trees"] if not here.contains(Point(t[:2]))]
