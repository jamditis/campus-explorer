"""Bloomfield station: raised tracks, a base of raw concrete with a terrace, the gabled pavilion,
two platform roofs and the house across the tracks. Every length and height is from the 2023 scan;
forms and colours are as seen in the street in October 2026 and from the state's survey of the
station. The bridge at its north end is in stationbridge.py. UNVERIFIED: what stands on the
platforms, and the doors and windows toward the tracks."""

import math

import garden
import letters
import looks
import numpy as np
import stationbridge
import stationstairs
import strips
from frame import Frame
from letters import write
from openings import Face
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union

# s runs south along the tracks, v to the street
ORIGIN, TURN = (-212.0, -425.0), (0.2726, -0.9621)  # s: south along the tracks, v: to the street
OWN = {"s-226_-437", "s-208_-424"}
STREET, DECK, FLOOR = 38.2, 42.05, 42.36
BASE = (-24.0, 29.0, 1.6, 10.0)  # the deck behind the tracks: s, s, v, v
BLOCK = (-2.7, 5.7, -1.9, 9.8)
RIDGE, HIGH = 6.6, 51.7
SHELTER = (1.0, 25.0, -23.2, -16.1)

WALL = ("concrete", "station_aggregate", "#a5927b")  # raw, its dark pebbles show, never painted
TRIM = ("concrete", "station_trim", "#968e82")
DARK = ("concrete", "station_streak", "#6b645b")
PALE = ("concrete", "station_bleached", "#a59e93")
COURSES = ("brick", "station_courses", "#6f6257")
TILE = ("rooftile", "roof_2c342d", "#2c342d")
FELT = ("metal", "roof_4b525a", "#4b525a")
SHEET = ("metal", "roof_8b978a", "#8b978a")
GUTTER = ("metal", "station_gutter", "#93b3ac")
WOOD = ("wood", "station_rafters", "#6d5a45")
STEEL = ("metal", "station_steel", "#6a2f2b")
WHITE = ("metal", "station_white", "#dcdad2")
BOARD = ("wood", "station_boards", "#a8906c")
BLACK = ("metal", "station_fence", "#232527")
RUST = ("metal", "station_gantry", "#6d3f38")
CANOPY = ("plaster", "station_canopy", "#b3a084")  # the platform roofs, smooth warm concrete
SLOT = ("plaster", "station_slots", "#8f7f68")  # in the shade of their own edges
EDGE = ("metal", "station_edge", "#4d4a45")
SHINGLE = ("rooftile", "roof_5e7a5f", "#5e7a5f")
EAVE = ("wood", "trim_8f3f35", "#8f3f35")
LAMP = ("glass", "lamp_globe", "#f3eedf")
CEILING = ("plaster", "station_ceiling", "#c7b28c")  # lit from the pale floor under it
PAVED = ("asphalt", "platform_asphalt", "#5a5958")
# under the roofs: a strip of slabs beside the yellow edge, each bay cast by itself, and the older
# concrete behind it
SLABS = [("plaster", f"platform_concrete_{c[1:]}", c) for c in ("#a8a195", "#b0a797", "#a09a90")]
OLD = ("plaster", "platform_concrete_old", "#817b70")
WORN = ("concrete", "station_terrace", "#837e73")
STONES = ("gravel", "station_stones", "#b5b1a8")
CREEPER = [("leaf", "flower_47602f", "#47602f"), ("leaf", "flower_7a4a2c", "#7a4a2c")]
YELLOW = ("", "platform_edge", "#d2a92c")
GLASS = ("glass", "window", "#2b3640")
MATS = looks.mats("concrete", "#8a8276", "#968e82", "#968e82", "#3b4a40") | {
    "wall": WALL, "trim": TRIM, "dark": DARK, "pale": PALE, "courses": COURSES, "steel": STEEL,
    "white": WHITE, "shut": ("wood", "station_shut", "#b4afa3"), "board": BOARD,
    "green": ("wood", "trim_3f6b4c", "#3f6b4c"),
    "blue": ("concrete", "station_ornament", "#7d93a3"), "red": ("", "trim_b3262b", "#b3262b"),
    "eave": EAVE,
    "stone": ("concrete", "station_step", "#8d877d")}  # fmt: skip
ROOFS = {-1: (-56.0, 64.0, 25), 1: (-24.5, 28.6, 11)}  # of both platforms: from, to and its bays
MIDDLE = 1.5  # the street door, in the pavilion's axis


def edge(way, s):
    """The edge of a platform toward its track (way -1: the western platform), one curve of about
    1,600 m radius through the corners that the scan has, at most 0.23 m from them."""
    a, b, c = (-3.408e-4, 0.02092, -10.954) if way < 0 else (-2.826e-4, 0.0168, -3.255)
    return (a * s + b) * s + c


def run(way, a, b):
    """The edge of a platform from a to b, with a point each 8 m or less."""
    n = math.ceil(abs(b - a) / 8)
    return [(a + (b - a) * i / n, edge(way, a + (b - a) * i / n)) for i in range(n + 1)]


# to the heads of the stairs (stationstairs.py); cut out for the house, whose walls close the cut
WEST = [(-81.6, -18.2), (-53.5, -16.9), (1, -16.9), (1, -16.1), (25, -16.1), (25, -16.9),
        (110.4, -16.95), *run(-1, 110.4, -81.6)]  # fmt: skip
EAST = [*run(1, -83.4, 103.0), (103.0, -1.6), (96.0, -0.35), (43.6, 1.6), (-26.6, 1.6),
        (-29.6, -0.7), (-83.4, -3.6)]  # fmt: skip


def shape(pts):
    f = Frame(None, ORIGIN, TURN)
    return Polygon([f.xy(*q) for q in pts])


def rect(s0, s1, v0, v1):
    return [(s0, v0), (s1, v0), (s1, v1), (s0, v1)]


def holes():
    return shape(rect(*SHELTER))


def raised():
    """Where the station stands on its own walls: no ground is seen there."""
    out = shape(rect(*BASE))
    for q in (WEST, EAST):
        out = out.union(shape(q).buffer(0))
    return unary_union([out, *stationbridge.raised()])


# the bank at both ends of the terrace, from the scan of 2023: s, the height beside the platform,
# how far from it the path's level begins, that level, where it ends, the foot at the street's walk
# (the place of the foot is the plan's walk) and its height
BANK = [
    (-82, 39.3, 5.0, 37.4, 9.5, 10.8, 37.3),
    (-68, 39.6, 4.0, 38.68, 9.2, 10.9, 37.55),
    (-60, 39.95, 3.5, 39.42, 8.2, 10.9, 37.66),
    (-52, 40.6, 3.0, 40.2, 7.8, 11.0, 37.75),
    (-45, 40.87, 1.7, 40.82, 7.5, 11.0, 37.85),
    (-40, 41.28, 1.7, 41.27, 6.2, 11.0, 37.88),
    (-35, 41.7, 1.7, 41.68, 5.8, 11.1, 37.9),
    (-31, 41.95, 1.7, 41.92, 5.5, 11.1, 37.95),
    (-24, DECK, 1.7, DECK, 5.3, 11.2, 38.0),
    (29, DECK, 1.7, DECK, 5.8, 12.0, 38.0),
    (33, 41.95, 1.7, 41.89, 6.3, 12.1, 38.0),
    (36, 41.85, 1.7, 41.64, 7.3, 12.2, 37.93),
    (40, 41.8, 1.8, 41.37, 7.5, 12.3, 37.9),
    (45, 41.65, 3.0, 41.06, 8.3, 12.4, 37.83),
    (50, 41.55, 3.7, 40.69, 8.8, 12.5, 37.78),
    (56, 41.4, 4.0, 40.24, 9.3, 12.6, 37.72),
    (62, 41.3, 4.8, 39.76, 10.0, 12.7, 37.66),
    (70, 41.1, 5.5, 39.13, 11.0, 12.8, 37.55),
    (80, 41.0, 6.8, 38.35, 12.0, 12.9, 37.4),
    (100, 40.8, 7.7, 37.3, 12.0, 12.8, 37.1),
]


def bank(s, v):
    """The height of that bank at a place beside the eastern platform."""
    side, a, path, b, foot, low = (np.interp(s, [q[0] for q in BANK], c)
                                   for c in list(zip(*BANK, strict=True))[1:])  # fmt: skip
    return float(np.interp(v, (1.6, max(a, 1.65), b, foot), (side, path, path, low)))


def creases():
    """Lines on which the ground has points, so that it has the bank's form."""
    f = Frame(None, ORIGIN, TURN)
    rows = [q for q in BANK if not BASE[0] < q[0] < BASE[1]]
    out = [[(q[0], -3.0), (q[0], q[5])] for q in rows]
    for way in (-1, 1):  # on past the terrace's edge, so that they meet it
        part = [q for q in rows if q[0] * way > 0]
        for k in (2, 4):
            line = [(q[0], q[k]) for q in part]
            s, v = line[-1 if way < 0 else 0]
            out.append([*line, (s + 1, v)] if way < 0 else [(s - 1, v), *line])
    return [LineString([f.xy(*q) for q in line]) for line in out]


def level(x, y, z):
    """The ground before the retaining walls and the bank at both their ends, which the plan's
    coarse net smooths away."""
    s, v = Frame(None, ORIGIN, TURN).back(x, y)
    a, b = BASE[:2]
    if BANK[0][0] < s < BANK[-1][0] and -4 < v < 13 and not a + 1 < s < b - 1:
        if v < np.interp(s, [q[0] for q in BANK], [q[5] for q in BANK]):
            t = min(1.0, (s - BANK[0][0]) / 6, (BANK[-1][0] - s) / 6)
            z += (bank(s, v) - z) * t
    if -40 < s < 45 and 9.9 < v < 26:
        return min(z, STREET + 1.2 * max(0.0, a - 0.3 - s, s - b - 0.3))
    if -4 < s < 32 and -45 < v < -22.9:
        return min(z, 38.6 + 0.45 * max(0.0, -s, s - 26))
    return z


def build(m, p):
    f = Frame(m, ORIGIN, TURN)
    platforms(f, p)
    base(f)
    door(f)
    foot(f, p)
    block(f)
    for s0, wing in ((5.7, 1), (-2.7, -1)):
        side(f, s0, wing)
    f.box((5.75, 6.45), (0.5, 1.2), (46.4, 50.15), WALL)
    f.box((5.67, 6.53), (0.42, 1.28), (50.15, 50.33), TRIM, True)
    canopy(f, *ROOFS[-1], -16.2, 45.0, -11.1, 46.65)
    canopy(f, *ROOFS[1], 1.7, 45.05, -3.1, 46.25)
    seats(f, p, -56.0, 64.0, 25, -16.2, -11.1)
    seats(f, p, -24.5, 28.6, 11, 1.7, -3.1)
    shelter(f)
    stationbridge.build(f, p)
    with m.inferred():
        for s in (-70, -28, 40, 92):
            gantry(f, s)


def platforms(f, p):
    for pts, inner in ((WEST, -1), (EAST, 1)):
        poly = Polygon(pts).buffer(0)
        line = [(s, v + 0.62 * inner) for s, v in run(inner, -90, 120)]  # yellow on one side only
        paved = poly.intersection(Polygon([*line, (120, 25 * inner - 5), (-90, 25 * inner - 5)]))
        s0, s1, n = ROOFS[inner]
        roofed = box(s0, -30, s1, 20)
        for i in range(n):  # the floor under the roof, a bay at a time
            a, b = s0 + i * (s1 - s0) / n, s0 + (i + 1) * (s1 - s0) / n
            bay = paved.intersection(box(a, -30, b, 20))
            slab = Polygon([(a, edge(inner, a)), (b, edge(inner, b)),
                            (b, edge(inner, b) + 2.7 * inner), (a, edge(inner, a) + 2.7 * inner)])
            f.sheet(SLABS[(i * 7 // 3) % 3], bay.intersection(slab), lambda s, v: FLOOR)
            f.sheet(OLD, bay.difference(slab), lambda s, v: FLOOR)
        for s0 in range(-90, 120, 15):  # a square of the map takes what lies in it
            cut = box(s0, -30, s0 + 15, 20)
            f.sheet(PAVED, paved.intersection(cut).difference(roofed), lambda s, v: FLOOR)
            f.sheet(YELLOW, poly.difference(paved).intersection(cut), lambda s, v: FLOOR)
        ring = list(Polygon(pts).exterior.coords)
        if not Polygon(pts).exterior.is_ccw:
            ring.reverse()
        ring = list(Polygon(ring).segmentize(6.0).exterior.coords)  # its foot follows the ground
        for a, b in zip(ring, ring[1:], strict=False):
            za, zb = (p.z(*f.xy(*q)) - 0.6 for q in (a, b))
            f.face(TRIM, (*a, min(za, FLOOR - 0.9)), (*b, min(zb, FLOOR - 0.9)), (*b, FLOOR),
                   (*a, FLOOR))  # fmt: skip
    with f.m.inferred():
        for line in stationstairs.EDGES:  # lamps along the fences
            for s, v, _ in stationstairs.along(line, 9.0):
                lamp(f, s, v)
            for s, v, _ in stationstairs.along(line, 27.0):
                name_board(f, s + 4.0, v)


def name_board(f, s, v):
    """The station's name between two black posts at the fence, toward the tracks (photograph
    without a date, before 2018). UNVERIFIED: how many there are and where each stands."""
    way = 1 if v < -8 else -1
    v += 0.12 * way
    for k in (-0.95, 0.95):
        f.box((s + k - 0.04, s + k + 0.04), (v - 0.04, v + 0.04), (FLOOR, FLOOR + 2.35), BLACK)
    f.box((s - 0.9, s + 0.9), (v - 0.025, v + 0.025), (FLOOR + 1.9, FLOOR + 2.25), BLACK, True)
    a, b = (f.xy(s + k * way, v + 0.026 * way) for k in (0.9, -0.9))
    face = Face(f.m, a, b, {"white": WHITE})
    write(face, "BLOOMFIELD", 0.17, 0.9, FLOOR + 1.99, "white", 0.006, 0.9)


def lamp(f, s, v):
    f.box((s - 0.07, s + 0.07), (v - 0.07, v + 0.07), (FLOOR, FLOOR + 4.3), BLACK)
    way = 1 if v < -8 else -1
    f.bar((s, v, FLOOR + 4.1), (s, v + way * 0.8, FLOOR + 4.1), 0.03, BLACK)
    c = v + way * 0.8
    shade(f, s, c, FLOOR + 4.1, 0.2)


def bays():
    """Where the piers of the street wall stand, along s: the door's bay is the widest."""
    s0, s1 = BASE[:2]
    a, b = MIDDLE - 4.3, MIDDLE + 4.3
    south, north = [b + (s1 - 0.4 - b) * k / 5 for k in range(6)], []
    north = [a - (a - s0 - 0.4) * k / 4 for k in range(5)]
    return sorted(north + south)


def base(f):
    """The street wall: between piers a parapet of upright ribs, a band, a sunk panel and a sloped
    foot. On top of it the terrace."""
    s0, s1, v0, v1 = BASE
    top = DECK + 1.0
    f.sheet(WORN, box(s0, v0, s1, v1 - 0.3), lambda s, v: DECK)
    for a, b in (((s1, v1), (s0, v1)), ((s0, v1), (s0, v1 - 5)), ((s1, v1 - 5), (s1, v1))):
        w = f.wall(a, b, MATS)
        w.flat(0, w.len, STREET - 0.6, top, "wall")
        f.wall(b, a, MATS).flat(0, w.len, DECK, top, "wall", 0.3)
        w.slab(0, w.len, top - 0.02, top + 0.14, 0.12, "trim", back=-0.36)
    front = f.wall((s1, v1), (s0, v1), MATS)
    at = [s1 - s for s in bays()][::-1]
    for c in at:
        front.slab(c - 0.36, c + 0.36, STREET - 0.6, top + 0.26, 0.3, "wall", -0.4)
        front.m.poly([front.at(c + 0.36, DECK, -0.4), front.at(c - 0.36, DECK, -0.4),
                      front.at(c - 0.36, top + 0.26, -0.4), front.at(c + 0.36, top + 0.26, -0.4)],
                     WALL)  # fmt: skip
        ring = [(c - 0.36, 0.3), (c + 0.36, 0.3), (c + 0.36, -0.4), (c - 0.36, -0.4)]
        peak = front.at(c, top + 0.44, -0.05)
        for q, r in zip(ring, ring[1:] + ring[:1], strict=True):  # its bevelled head
            f.m.poly([front.at(q[0], top + 0.26, q[1]), front.at(r[0], top + 0.26, r[1]), peak],
                     PALE)  # fmt: skip
    for i, (a, b) in enumerate(zip(at, at[1:], strict=False)):
        a, b = a + 0.36, b - 0.36
        n = round((b - a) / 0.3)
        for k in range(n):
            c = a + (b - a) * (k + 0.5) / n
            front.slab(c - 0.075, c + 0.075, top - 0.78, top - 0.04, 0.11, "trim", under=False)
        front.slab(a, b, top - 0.98, top - 0.78, 0.17, "trim")
        streaks(front, a, b, top - 0.98, STREET + 0.8, i)
        if abs(s1 - MIDDLE - (a + b) / 2) < 1:
            continue
        for c, d in ((a, a + 0.32), (b - 0.32, b)):  # the frame round the sunk panel
            front.slab(c, d, STREET + 0.7, top - 0.98, 0.1, "wall")
        front.slab(a, b, top - 1.3, top - 0.98, 0.1, "wall")
        lo, hi = STREET - 0.5, STREET + 0.75
        f.m.poly([front.at(a, lo, 0.42), front.at(b, lo, 0.42), front.at(b, hi, 0.1),
                  front.at(a, hi, 0.1)], WALL)  # fmt: skip


def streaks(w, a, b, high, low, seed):
    """Pale and dark runs that the rain has left on the concrete."""
    n = int((b - a) / 0.55)
    for k in range(n):
        q = seed * 5.1 + k
        c = a + 0.4 + (b - a - 0.9) * k / n + 0.15 * math.sin(q * 2.3)
        deep = (high - low) * (0.25 + 0.7 * abs(math.sin(q * 1.7)))
        wide = 0.04 + 0.11 * abs(math.sin(q * 3.7))
        w.flat(c, c + wide, high - deep, high, "pale" if k % 3 else "dark", 0.006)


def door(f):
    """The street door, shut with boards, in a frame of dark red metal; the steel frame that is left
    of its canopy; the builder's fence round both stands in foot()."""
    s0, s1, _, v1 = BASE
    w = Face(f.m, f.xy(s1, v1), f.xy(s0, v1), MATS)
    mid = s1 - MIDDLE
    for i in range(3):
        w.slab(mid - 2.3, mid + 2.3, STREET - 0.3, STREET + 0.45 - 0.15 * i, 0.9 + 0.36 * i,
               "stone")  # fmt: skip
    lo, hi = STREET + 0.45, STREET + 3.0
    w.slab(mid - 1.65, mid + 1.65, lo, hi, 0.05, "steel")
    for k in range(3):
        a = mid - 1.5 + 1.01 * k
        w.flat(a, a + 0.97, lo + 0.05, hi - 0.15, "board", 0.06)
    w.flat(mid - 0.45, mid + 0.45, lo + 1.0, lo + 1.9, "white", 0.07)
    for k in (-1, 1):  # the sign's cross
        pts = [(-0.38, -0.3 * k - 0.07), (0.38, 0.3 * k - 0.07), (0.38, 0.3 * k + 0.07),
               (-0.38, -0.3 * k + 0.07)]  # fmt: skip
        f.m.poly([w.at(mid + x, lo + 1.45 + z, 0.08) for x, z in pts], MATS["red"])
    for k in (-1, 1):
        c, z = mid + 2.45 * k, STREET + 2.0
        frame = box(c - 0.62, z - 0.62, c + 0.62, z + 0.62)
        w.raised(frame.difference(frame.buffer(-0.13, join_style="mitre")), "trim", 0.07)
        for i in range(9):
            t = 2 * math.pi * i / 8
            r = 0.3 if i < 8 else 0.0
            disc = [(c + r * math.cos(t) + 0.09 * math.cos(math.pi * j / 3),
                     z + r * math.sin(t) + 0.09 * math.sin(math.pi * j / 3))
                    for j in range(6)]  # fmt: skip
            f.m.poly([w.at(x, y, 0.02) for x, y in disc], MATS["blue"])
        for c in (mid + 5.5 * k, mid + 7.0 * k):  # the narrow windows
            w.slab(c - 0.45, c + 0.45, STREET + 1.0, STREET + 2.75, 0.13, "green")
            w.flat(c - 0.36, c + 0.36, STREET + 1.1, STREET + 2.65, "shut", 0.14)
        side = MIDDLE + 3.5 * k  # a foot that curves out, and the pierced bracket on it
        curve = [(0.0, 41.4), (0.34, 41.4), (0.42, 40.3), (0.62, 39.4), (1.0, 38.7), (1.15, 37.8),
                 (0.0, 37.8)]  # fmt: skip
        upright(f, side, v1, curve, 0.28, WALL)
        lace = Polygon([(0.0, 41.4), (0.45, 41.4), (1.3, 41.75), (2.6, 41.95), (4.2, 42.0),
                        (4.2, 42.45), (0.0, 42.45)])  # fmt: skip
        holes = [box(-0.09, -0.09, 0.09, 0.09)] * 9
        for i, h in enumerate(holes):
            x, y = 0.4 + 0.44 * i, 42.22 - 0.02 * (i % 2)
            lace = lace.difference(
                Polygon([(x + a, y + b) for a, b in list(h.exterior.coords)[:-1]]))  # fmt: skip
        upright(f, side, v1, lace, 0.05, WHITE)
        a, b = (side, v1 + 4.0, 42.45), (MIDDLE + 3.6 * k, v1 + 0.05, 46.4)
        f.bar(a, b, 0.025, WHITE)
        f.box((b[0] - 0.14, b[0] + 0.14), (v1 - 0.25, v1 + 0.08), (46.2, 46.6), BLACK)
    for i in range(5):
        v, z = v1 + 0.5 + 0.85 * i, 41.95 + 0.14 * i
        f.box((MIDDLE - 3.55, MIDDLE + 3.55), (v - 0.08, v + 0.08), (z, z + 0.28), STEEL, True)


def upright(f, s, v, shape, half, mat):
    """An upright plate across the street wall: `shape` is (metres before the wall, height)."""
    g = shape if hasattr(shape, "exterior") else Polygon(shape)
    for k in (1, -1):
        a, b = (f.xy(s, v), f.xy(s, v + 1)) if k > 0 else (f.xy(s, v + 1), f.xy(s, v))
        w = Face(f.m, a, b, {"it": mat})
        ring = lambda r: [(x if k > 0 else 1 - x, z) for x, z in r.coords]  # noqa: B023, E731
        h = Polygon(ring(g.exterior), [ring(i) for i in g.interiors])
        w.sheet(h, "it", half)
        if k > 0:
            w.rim(h, "it", half, -half)


def foot(f, p):
    """Before the wall: broken stones, the builder's fence, short striped posts. No tree here."""
    s0, s1, _, v1 = BASE
    z = lambda s, v: p.z(*f.xy(s, v)) + 0.03  # noqa: E731
    strip = box(s0, v1, s1, v1 + 1.25).difference(box(MIDDLE - 2.4, v1, MIDDLE + 2.4, v1 + 2))
    for q in strips.tiles(strip, 1.5):  # so small that they follow the ground
        f.sheet(STONES, q, z)
    props = getattr(p, "props", None)
    if not props:
        return
    for k in range(16):
        props.hold(*f.xy(s0 - 1 + 3.7 * k, v1 + 2.6), 1.9)
    turn = math.atan2(TURN[1], TURN[0])
    for k in range(5):  # chain link before the canopy, and at both its sides
        props.put("fence_chain", *f.xy(MIDDLE - 4.8 + 2.4 * k, v1 + 4.6), turn, always=True)
    for s in (MIDDLE - 6.0, MIDDLE + 6.0):
        for v in (v1 + 1.2, v1 + 3.4):
            props.put("fence_chain", *f.xy(s, v), turn + math.pi / 2, always=True)
    for s in (-14.0, -9.5, 12.5, 17.0, 21.5):
        x = f.xy(s, v1 + 5.6)
        for i in range(5):
            r = garden.ring_of(x, 0.06)
            f.m.prism(r, p.z(*x) - 0.1 + 0.2 * i, p.z(*x) + 0.1 + 0.2 * i,
                      WHITE if i % 2 else BLACK)  # fmt: skip


def block(f):
    """The gabled pavilion: a hall at the tracks and, toward the street, a way for carriages through
    round arches in both gables; its front is one wide square opening under a straight beam."""
    s0, s1, v0, v1 = BLOCK
    way, low, far = 4.3, 47.0, 48.4  # where the hall ends; the eaves at the tracks and the street
    gable = [(0.0, low + 0.35), (RIDGE - v0, HIGH + 0.45), (v1 - v0, far + 0.35)]
    mid, half = (way + v1) / 2 - v0, 2.05
    f.pierced((s1, v0), (s1, v1), DECK - 0.1, gable, (mid, half, DECK + 3.0), 0.45, WALL)
    turned = [(v1 - v0 - t, z) for t, z in reversed(gable)]
    f.pierced((s0, v1), (s0, v0), DECK - 0.1, turned, (v1 - v0 - mid, half, DECK + 3.0), 0.45, WALL)
    for s, k in ((s1, -1), (s0, 1)):  # corner piers, their shoulders over the eave
        f.box(sorted((s, s + 0.95 * k)), (v1 - 0.95, v1 + 0.02), (DECK - 0.1, far - 0.5), WALL)
        f.box(sorted((s - 0.12 * k, s + 0.6 * k)), (v1 - 0.4, v1 + 0.75), (47.2, 48.75), WALL, True)
    f.box((s0 + 0.95, s1 - 0.95), (v1 - 0.7, v1 + 0.02), (46.75, far - 0.3), WALL, True)
    for i in range(11):  # brackets under the eave
        c = s0 + 0.95 + (s1 - s0 - 1.9) * i / 10
        f.box((c - 0.11, c + 0.11), (v1, v1 + 0.45), (47.5, 47.78), TRIM, True)
    for s, k in ((s1, 1), (s0, -1)):  # the copings on the gables, higher than the tiles
        for (a, za), (b, zb) in zip(gable, gable[1:], strict=False):
            pts = [(s + 0.1 * k, v0 + a, za), (s + 0.1 * k, v0 + b, zb), (s - 0.55 * k, v0 + b, zb),
                   (s - 0.55 * k, v0 + a, za)]  # fmt: skip
            up = [(x, y, z + 0.2) for x, y, z in pts]
            f.face(TRIM, *(up if k > 0 else up[::-1]))
            f.face(DARK, *(pts[::-1] if k > 0 else pts))
            for i in (0, 2):
                q = [pts[i], pts[i + 1], up[i + 1], up[i]]
                f.face(TRIM, *(q if k > 0 else q[::-1]))
    e, g, lip = s0 + 0.4, s1 - 0.4, v1 + 0.62
    slope = lambda v: HIGH - (HIGH - far) * (v - RIDGE) / (v1 - RIDGE)  # noqa: E731
    f.face(TILE, (e, v0 - 0.4, low - 0.2), (g, v0 - 0.4, low - 0.2), (g, RIDGE, HIGH),
           (e, RIDGE, HIGH))  # fmt: skip
    f.face(TILE, (g, lip, slope(lip)), (e, lip, slope(lip)), (e, RIDGE, HIGH), (g, RIDGE, HIGH))
    f.face(DARK, (e, lip, slope(lip) - 0.1), (g, lip, slope(lip) - 0.1), (g, v1 - 0.3, far - 0.1),
           (e, v1 - 0.3, far - 0.1))  # fmt: skip
    z = slope(lip)
    f.box((s0 + 0.6, s1 - 0.6), (lip - 0.02, lip + 0.13), (z - 0.16, z + 0.02), GUTTER, True)
    back = lambda v: low - 0.2 + (HIGH - low + 0.2) * (v - v0 + 0.4) / (RIDGE - v0 + 0.4)  # noqa: E731
    for i, (s, v, wide, long) in enumerate(((-1.6, 0.2, 2.1, 1.6), (1.2, 2.2, 1.7, 2.4),
            (3.0, -0.9, 2.0, 1.5), (-0.4, 3.4, 1.2, 1.3), (3.6, 3.6, 1.4, 1.9))):  # fmt: skip
        f.face(PALE if i % 2 else FELT, *((a, b, back(b) + 0.03) for a, b in  # patches
               ((s, v), (s + wide, v), (s + wide, v + long), (s, v + long))))  # fmt: skip
    f.face(WOOD, (e, way, far - 0.5), (e, v1, far - 0.5), (g, v1, far - 0.5), (g, way, far - 0.5))
    w = f.wall((s0, v0), (s1, v0), MATS)  # to the tracks
    w.flat(0, w.len, DECK - 0.1, low, "wall")
    d = f.wall((g, way), (e, way), MATS)  # to the way through
    d.flat(0, d.len, DECK - 0.1, far - 0.5, "courses")
    for a, b in ((0.5, d.len / 2), (d.len - 0.5, d.len / 2)):  # a low pointed moulding over a door
        f.bar((g - a, way + 0.05, 45.3), (g - b, way + 0.05, 46.2), 0.09, TRIM)
    with f.m.inferred():
        for wall, spans in ((w, ((0.9, 2.1), (3.2, 5.2), (6.3, 7.5))), (d, ((2.6, 4.9),))):
            for a, b in spans:
                tall = 2.5 if b - a > 1.5 else 2.3
                wall.slab(a - 0.12, b + 0.12, DECK, DECK + tall + 0.12, 0.05, "frame")
                wall.flat(a, b, DECK + (0.08 if b - a > 1.5 else 0.9), DECK + tall, "glass", 0.07)


def side(f, s, way):
    """A wing: a low gabled room, its gable end with a coping, away from the block."""
    e = s + way * 4.8
    v0, v1, ridge, low, high = -1.0, 4.8, 1.8, 46.5, 47.9
    end = [(v0, low), (ridge, high), (v1, low)]
    pts = [(e, v0, DECK - 0.1), (e, v1, DECK - 0.1), (e, v1, low), (e, ridge, high), (e, v0, low)]
    f.face(WALL, *(pts if way > 0 else pts[::-1]))
    for (a, za), (b, zb) in zip(end, end[1:], strict=False):  # roof, and the coping over it
        for x0, x1, lift in ((s, e, 0.0), (e - way * 0.45, e + way * 0.12, 0.6)):
            q = [(x1, a, za + lift), (x1, b, zb + lift), (x0, b, zb + lift), (x0, a, za + lift)]
            f.face(TRIM if lift else SHINGLE, *(q if way > 0 else q[::-1]))
            if lift:
                f.face(DARK, *([(x, y, h - lift - 0.1) for x, y, h in q][:: -1 if way > 0 else 1]))
                y, h = (a, za) if b == ridge else (b, zb)  # the coping's end over the eave
                q = [(x0, y, h - 0.1), (x1, y, h - 0.1), (x1, y, h + lift), (x0, y, h + lift)]
                f.face(TRIM, *(q if (way > 0) == (y == v0) else q[::-1]))
                for x, turn in ((x1, way), (x0, -way)):
                    q = [(x, a, za - 0.1), (x, b, zb - 0.1), (x, b, zb + lift), (x, a, za + lift)]
                    f.face(WALL, *(q if turn > 0 else q[::-1]))
    lo, hi = min(s, e), max(s, e)
    walls = (f.wall((lo, v0), (hi, v0), MATS), f.wall((hi, v1), (lo, v1), MATS))
    for w in walls:
        w.flat(0, w.len, DECK - 0.1, low, "wall")
        w.slab(0, w.len, low - 0.3, low + 0.02, 0.35, "eave")
    back, street = walls
    for c in (1.4, 3.4):
        street.slab(c - 0.52, c + 0.52, low - 1.66, low - 1.52, 0.14, "stone")
        street.slab(c - 0.44, c + 0.44, low - 1.52, low - 0.3, 0.05, "eave")
        street.flat(c - 0.37, c + 0.37, low - 1.45, low - 0.37, "shut", 0.07)
    with f.m.inferred():
        for c in (1.4, 3.4):
            back.slab(c - 0.6, c + 0.6, DECK + 0.9, DECK + 2.9, 0.05, "frame")
            back.flat(c - 0.5, c + 0.5, DECK + 1.0, DECK + 2.8, "glass", 0.07)


def canopy(f, s0, s1, bays, v0, z0, v1, z1):
    """Half a butterfly: a roof of smooth concrete that rises toward the track on rafters, on piers
    with a beam over them and a slotted balustrade between them, as photographs from the platform
    show it (subwaynut.com)."""
    k = 1 if v1 > v0 else -1  # the way to the track
    at = lambda v: z0 + (z1 - z0) * (v - v0) / (v1 - v0) - 0.3  # its underside  # noqa: E731
    step = (s1 - s0) / bays
    pier, purlin = v0 + k * 0.95, v0 + k * (0.95 + 0.58 * (abs(v1 - v0) - 0.95))

    def side(s, turn, mat, pts):
        """An upright face across the tracks at `s`, of (v, z); turn 1: it looks south."""
        pts = pts if turn * k > 0 else pts[::-1]
        f.face(mat, *((s, v, z) for v, z in pts))

    for i in range(bays):  # in bays, so that each square of the map has its own
        a, b = s0 + i * step, s0 + (i + 1) * step
        for mat, low, high in ((CANOPY, 0.0, 0.22), (EDGE, 0.22, 0.3)):  # the edge's dark metal
            for v, turn in ((v0, 1), (v1, -1)):
                q = [(a, v, at(v) + low), (b, v, at(v) + low), (b, v, at(v) + high),
                     (a, v, at(v) + high)]  # fmt: skip
                f.face(mat, *(q if k * turn > 0 else q[::-1]))
        top = [(a, v0, z0), (b, v0, z0), (b, v1, z1), (a, v1, z1)]
        f.face(FELT, *(top if k > 0 else top[::-1]))
        for v, w in ((v0, v0 + k * 0.12), (v1 - k * 0.12, v1)):  # its raised metal edge
            f.box((a, b), (min(v, w), max(v, w)), (at((v + w) / 2) + 0.27, at((v + w) / 2) + 0.38),
                  EDGE, True, False)  # fmt: skip
        low = [(x, y, z - 0.3) for x, y, z in top]
        f.face(CEILING, *(low[::-1] if k > 0 else low))
        if i in (1, bays - 2):
            board(f, (a + b) / 2, pier + k * 0.62)
        f.box((a + 0.2, b - 0.2), (pier - 0.14, pier + 0.14), (at(pier) - 0.5, at(pier) + 0.05),
              CANOPY, True, False)  # fmt: skip
        f.box((a + 0.13, b - 0.13), (purlin - 0.1, purlin + 0.1),
              (at(purlin) - 0.26, at(purlin) + 0.05), CANOPY, True, False)  # fmt: skip
        if not (BLOCK[0] - 5 < (a + b) / 2 < BLOCK[1] + 5 and v0 > 0):
            balustrade(f, a + 0.2, b - 0.2, pier)
    for i in range(bays + 1):
        s = min(max(s0 + i * step, s0 + 0.2), s1 - 0.2)
        if i in (0, bays):
            e, turn = (s0, -1) if i == 0 else (s1, 1)
            for mat, low, high in ((CANOPY, 0.0, 0.22), (EDGE, 0.22, 0.3)):
                side(e, turn, mat, [(v0, at(v0) + low), (v1, at(v1) + low), (v1, at(v1) + high),
                                    (v0, at(v0) + high)])  # fmt: skip
        f.box((s - 0.2, s + 0.2), (pier - 0.28, pier + 0.28), (FLOOR - 0.35, at(pier) + 0.02),
              CANOPY, False, False)  # fmt: skip
        rafter(f, s, pier, v0, v1, at, side)
        lantern(f, s, v1 - k * 0.3, at(v1 - k * 0.3) - 0.17)


def rafter(f, s, pier, v0, v1, at, side):
    """A beam across a platform roof: deep at its pier, where its foot is round, and shallow at the
    track."""
    k = 1 if v1 > v0 else -1
    face, tip = pier + k * 0.28, v1 - k * 0.08
    knee = [(face + k * 0.42 * (1 - math.cos(t)), at(face) - 1.05 + 0.42 * math.sin(t))
            for t in (0, 0.55, 1.1, 1.5)]  # fmt: skip
    under = [*knee, (tip, at(tip) - 0.2)]
    for (a, za), (b, zb) in zip(under, under[1:], strict=False):
        for turn in (1, -1):
            side(s + 0.13 * turn, turn, CANOPY, [(a, za), (b, zb), (b, at(b)), (a, at(a))])
        q = [(s + 0.13, a, za), (s - 0.13, a, za), (s - 0.13, b, zb), (s + 0.13, b, zb)]
        f.face(CANOPY, *(q if k < 0 else q[::-1]))
    q = [(s - 0.13, tip, at(tip) - 0.2), (s + 0.13, tip, at(tip) - 0.2), (s + 0.13, tip, at(tip)),
         (s - 0.13, tip, at(tip))]  # fmt: skip
    f.face(CANOPY, *(q if k < 0 else q[::-1]))
    back = v0 + k * 0.08, pier - k * 0.28
    f.bar((s, back[0], at(back[0]) - 0.1), (s, back[1], at(back[1]) - 0.1), 0.13, CANOPY)


def balustrade(f, a, b, v):
    """A parapet between two piers, with ten upright slots in both its faces."""
    low, high, half, deep = FLOOR - 0.35, FLOOR + 1.0, 0.12, 0.05
    z0, z1, n, wide = FLOOR + 0.14, FLOOR + 0.78, 10, 0.13
    gap = (b - a - n * wide) / (n + 1)
    cuts = [a + gap + i * (gap + wide) for i in range(n)]
    for turn in (1, -1):
        out, back = v + turn * half, v + turn * (half - deep)

        def flat(x0, x1, y0, y1, w, mat=CANOPY, turn=turn):
            q = [(x0, w, y0), (x1, w, y0), (x1, w, y1), (x0, w, y1)]
            f.face(mat, *(q if turn < 0 else q[::-1]))

        flat(a, b, low, z0, out)
        flat(a, b, z1, high, out)
        for x0, x1 in zip([a, *(c + wide for c in cuts)], [*cuts, b], strict=True):
            flat(x0, x1, z0, z1, out)
        flat(a, b, z0, z1, back, SLOT)
        for c in cuts:  # the sides of a slot, which are what shows its depth
            for x, way in ((c, 1), (c + wide, -1)):
                q = [(x, out, z0), (x, back, z0), (x, back, z1), (x, out, z1)]
                f.face(CANOPY, *(q if turn * way > 0 else q[::-1]))
        q = [(a, v, high), (b, v, high), (b, out, high), (a, out, high)]
        f.face(CANOPY, *(q if turn > 0 else q[::-1]))


def board(f, s, v):
    """The station's name on a black board between two posts, to be read from the tracks."""
    for x in (s - 0.78, s + 0.78):
        f.box((x - 0.04, x + 0.04), (v - 0.04, v + 0.04), (FLOOR, FLOOR + 2.4), BLACK)
    f.box((s - 0.74, s + 0.74), (v - 0.03, v + 0.03), (FLOOR + 1.96, FLOOR + 2.36), BLACK, True)
    for turn in (1, -1):
        w = f.wall((s + 0.74 * turn, v + 0.03 * turn), (s - 0.74 * turn, v + 0.03 * turn), MATS)
        letters.write(w, "BLOOMFIELD", 0.13, w.len / 2, FLOOR + 2.1, "white", 0.008,
                      face="DejaVu Serif")  # fmt: skip


def lantern(f, s, v, top):
    """A black lantern that hangs from a beam: a hood, four glasses between black bars."""
    f.box((s - 0.03, s + 0.03), (v - 0.03, v + 0.03), (top - 0.14, top), BLACK)
    shade(f, s, v, top - 0.14, 0.16)


def shade(f, s, v, top, half):
    """The lantern itself, `half` as wide as its hood."""
    f.box((s - 0.07, s + 0.07), (v - 0.07, v + 0.07), (top - 0.07, top), BLACK)
    f.box((s - half, s + half), (v - half, v + half), (top - 0.13, top - 0.07), BLACK, True)
    g = half - 0.05
    f.box((s - g, s + g), (v - g, v + g), (top - 0.45, top - 0.13), LAMP, False, False)
    for a in (-g, g):
        for b in (-g, g):
            f.box((s + a - 0.014, s + a + 0.014), (v + b - 0.014, v + b + 0.014),
                  (top - 0.45, top - 0.13), BLACK, False, False)  # fmt: skip
    f.box((s - g - 0.02, s + g + 0.02), (v - g - 0.02, v + g + 0.02), (top - 0.5, top - 0.45),
          BLACK, True)  # fmt: skip


def seats(f, p, s0, s1, bays, v0, v1):
    """Benches along the back of a platform roof, a bin beside every third."""
    props = getattr(p, "props", None)
    if not props:
        return
    k = 1 if v1 > v0 else -1
    step = (s1 - s0) / bays
    v = v0 + k * 1.45
    turn = math.atan2(f.xy(0, k)[1] - f.xy(0, 0)[1], f.xy(0, k)[0] - f.xy(0, 0)[0])
    for n, i in enumerate(range(1, bays - 1, 3)):
        s = s0 + (i + 0.5) * step
        if BLOCK[0] - 6 < s < BLOCK[1] + 6 and v0 > 0:
            continue
        props.grow("bench", *f.xy(s, v), FLOOR, turn)
        if not n % 3:
            props.grow("bin_town", *f.xy(s + 1.5, v), FLOOR, turn)


def shelter(f):
    """Across the tracks: a long gabled house of two levels, the lower one open to the west."""
    s0, s1, v0, v1 = SHELTER
    ridge, high, low, foot = -19.4, 48.45, 46.85, 37.9
    end = [(v0, low), (ridge, high), (v1, low)]
    for s, k in ((s1, 1), (s0, -1)):
        q = [(s, v0, foot), (s, v1, foot), (s, v1, low), (s, ridge, high), (s, v0, low)]
        f.face(WALL, *(q if k > 0 else q[::-1]))
        for (a, za), (b, zb) in zip(end, end[1:], strict=False):
            q = [(s + 0.15 * k, a, za), (s + 0.15 * k, b, zb), (s - 0.4 * k, b, zb),
                 (s - 0.4 * k, a, za)]  # fmt: skip
            up = [(x, y, z + 0.3) for x, y, z in q]
            f.face(TRIM, *(up if k > 0 else up[::-1]))
            f.face(WALL, *(q[::-1] if k > 0 else q))
            for i in (0, 2):
                e = [q[i], q[i + 1], up[i + 1], up[i]]
                f.face(WALL, *(e if k > 0 else e[::-1]))
    f.face(SHEET, (s0, v0 - 0.3, low - 0.15), (s1, v0 - 0.3, low - 0.15), (s1, ridge, high),
           (s0, ridge, high))  # fmt: skip
    f.face(SHEET, (s1, v1, low), (s0, v1, low), (s0, ridge, high), (s1, ridge, high))
    for i in range(31):  # the fine ribs of its sheets
        s = s0 + 0.6 + (s1 - s0 - 1.2) * i / 30
        for a, za, b, zb in ((v0 - 0.3, low - 0.15, ridge, high), (ridge, high, v1, low)):
            f.bar((s, a, za + 0.02), (s, b, zb + 0.02), 0.025, SHEET)
    w = f.wall((s0, v1), (s0, v0), MATS)
    for i in range(800):  # creeper on the north gable, leaf by leaf, densest at its foot
        a, t = (i * 0.6180339) % 1, ((i * 0.7548777) % 1) ** 1.5
        top = 2.4 + 2.6 * math.sin(math.pi * a) + 0.7 * math.sin(a * 23)
        s, z = 0.15 + a * (w.len - 0.3), foot + 0.3 + top * t
        r, turn = 0.12 + 0.07 * (i % 3), i * 1.3
        f.m.poly([w.at(s + r * math.cos(turn + j * math.pi / 2),
                       z + r * math.sin(turn + j * math.pi / 2),
                       0.03 + 0.05 * (i * 3 % 5) / 5 + 0.03 * (j % 2)) for j in range(4)],
                 CREEPER[i % 11 == 0])  # fmt: skip
    west, east = f.wall((s0, v0), (s1, v0), MATS), f.wall((s1, v1), (s0, v1), MATS)
    west.flat(0, west.len, foot, low, "wall")
    west.slab(0, west.len, 42.1, 42.3, 0.08, "trim")
    east.flat(0, east.len, FLOOR - 0.5, low, "wall")
    with f.m.inferred():
        for i in range(5):
            c = 2.4 + i * 4.8
            for w, z in ((west, 43.3), (west, 39.6), (east, 43.3)):
                w.slab(c - 1.0, c + 1.0, z, z + 1.8, 0.05, "frame")
                for a in (-0.9, 0.04):
                    w.flat(c + a, c + a + 0.86, z + 0.1, z + 1.7, "glass", 0.07)


def gantry(f, s):
    """A steel portal over both tracks for the wires."""
    top = FLOOR + 7.0
    for v in (-16.6, 1.2 if -30 < s < 50 else -1.6):
        f.box((s - 0.15, s + 0.15), (v - 0.15, v + 0.15), (FLOOR - 0.5, top + 0.9), RUST)
    v1 = 1.2 if -30 < s < 50 else -1.6
    n = 12
    at = [-16.6 + (v1 + 16.6) * i / n for i in range(n + 1)]
    for z in (top, top + 0.7):
        f.bar((s, at[0], z), (s, at[-1], z), 0.06, RUST)
    for i, (a, b) in enumerate(zip(at, at[1:], strict=False)):
        f.bar((s, a, top + 0.7 * (i % 2)), (s, b, top + 0.7 * ((i + 1) % 2)), 0.03, RUST)
