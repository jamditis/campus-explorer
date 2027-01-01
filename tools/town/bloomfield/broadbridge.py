"""The disused Erie line's bridge over Broad Street, 70 m north of the plan, with its banks: part
of the land outside (`FAR` in own.py), and of the town itself once the plan goes that far. The
track's height, the banks, the sides, the abutments' places and the trees are from the 2014 survey;
the length and the slant also from the aerial of 2020; the forms and colours as seen in the street
in October 2026. UNVERIFIED: the height of the opening (the survey has a ledge at 44.2 on both
sides), the parts between the two girders, the wing walls' heights, the railing's measures, the
kinds of the trees, and the banks west of x 48. Town banners and the murals on the wing walls are
left out.

Frame: `a` along the track to the south-east, `b` across it to the north-east, both from CENTRE;
`h` across the street to the east."""

import math
import zlib

from shapely.geometry import LineString, Point, box
from shapes import cdt

CENTRE, TRACK, STREET = (141.0, 641.0), (0.7165, -0.6976), (0.41, 0.9121)
SIDES = (-5.8, 3.8)  # the outer faces
HALF, DEEP = 12.2, 1.9  # from the street's middle to an abutment, and how thick that is
FLOOR, SEAT, BAND = 40.0, 44.1, 47.35  # the street, the girders' lower edge, the concrete's
ENDS, TOWN = (131.2, 619.1), 40.23  # where the town's own roadway ends, and just under its top
LIP = 48.95  # the top of the concrete band in the middle
FALL = 0.0155  # the track falls to the east, the bridge with it
EDGE = 560.02  # where the plan's own ground begins
TO = -165.0  # how far west the bank goes

CONCRETE = ("concrete", "bridge_concrete", "#8d8577")
STAIN = ("concrete", "bridge_stain", "#7a7266")
PALE = ("concrete", "bridge_pale", "#a29a8b")
STEEL = ("metal", "bridge_steel", "#94a595")
RUST = ("metal", "bridge_rust", "#7c5f49")
UNDER = ("", "bridge_under", "#33342f")
PIPE = ("metal", "bridge_pipe", "#85898a")
BED = ("gravel", "track_ballast", "#77716a")
RAIL = ("metal", "rail_disused", "#6b5547")
BANK = ("grass", "far_lawn", "#4b5d2c")
KERB = ("concrete", "kerb", "#a79f91")

# the bank's section: across the track, and the height over the bed
SECTION = ((-23.0, -8.9), (-18.0, -6.9), (-12.0, -3.9), (-8.0, -1.1), (-5.8, -0.35), (3.3, -0.2),
           (6.0, -1.7), (12.0, -5.0), (18.0, -7.2), (23.0, -8.9))  # fmt: skip
# where the eastern bank begins on its north side, beside the street that comes in there: (b, a)
CORNER = ((4.0, 12.6), (6.5, 17.0), (9.0, 19.0), (12.0, 22.5), (15.0, 28.0), (18.0, 31.0),
          (23.0, 36.0))  # fmt: skip
# trees whose boughs hang over the ends of the deck, as seen in the street: (a, b, height)
HANGING = ((-19, 7.5, 12), (-16, -9.5, 11), (-26, -9, 13), (21.5, -9, 12), (23, 8, 12), (29, 9, 13))
# where a tree's top stands in the survey and how high it is: (x, y, height)
TREES = (
    (131, 682, 23), (131, 675, 23), (124, 690, 22), (122, 676, 21), (114, 688, 21),
    (123, 682, 21), (102, 693, 20), (108, 685, 20), (138, 677, 20), (111, 694, 20),
    (183, 620, 19), (189, 619, 19), (199, 612, 19), (112, 679, 19), (122, 669, 19),
    (186, 613, 19), (150, 602, 19), (193, 607, 18), (129, 668, 18), (100, 704, 18), (88, 673, 18),
    (199, 604, 17), (82, 675, 17), (106, 699, 16), (162, 596, 16), (95, 698, 16), (194, 601, 16),
    (167, 601, 16), (168, 595, 16), (106, 705, 16), (167, 657, 16), (161, 602, 16),
    (118, 692, 16), (102, 686, 15), (112, 700, 15), (79, 682, 15), (177, 627, 15), (103, 663, 14),
    (118, 683, 14), (199, 618, 14), (152, 607, 13), (159, 607, 13), (193, 613, 13), (98, 691, 13),
    (176, 620, 13), (182, 625, 13), (156, 602, 12), (125, 664, 12), (87, 667, 12), (154, 596, 12),
    (98, 668, 12), (178, 614, 12), (182, 610, 12), (142, 681, 12), (87, 678, 12), (210, 608, 12),
    (211, 616, 12), (186, 608, 11), (101, 658, 11), (134, 690, 11), (140, 686, 11),
    (126, 700, 10), (130, 696, 10), (199, 598, 10), (121, 703, 10), (204, 599, 10),
    (170, 650, 10), (189, 603, 10), (172, 636, 10), (122, 696, 10), (137, 683, 10),
    (170, 632, 10), (192, 625, 10), (208, 612, 10), (172, 627, 9), (116, 703, 9), (161, 612, 9),
    (96, 660, 9), (131, 663, 9), (157, 615, 9), (118, 641, 2), (117, 651, 3), (107, 653, 3),
    (146, 615, 3), (133, 667, 3), (111, 653, 4), (112, 646, 4), (103, 651, 4), (181, 629, 4),
    (115, 654, 5), (150, 622, 5), (168, 626, 5), (149, 619, 5), (98, 657, 5), (113, 641, 5),
    (117, 674, 6), (123, 645, 6), (150, 613, 6), (133, 671, 6), (109, 659, 7), (166, 632, 7),
    (121, 686, 7), (119, 670, 8), (166, 605, 8), (173, 618, 8), (188, 623, 8), (106, 665, 9),
    (163, 609, 9), (104, 660, 9), (123, 672, 9), (99, 663, 9), (162, 605, 9), (119, 678, 9),
    (155, 610, 9), (127, 680, 9), (167, 637, 9), (136, 673, 9), (177, 631, 9),
)  # fmt: skip


def xy(a, b):
    (cx, cy), (ux, uy) = CENTRE, TRACK
    return cx + ux * a - uy * b, cy + uy * a + ux * b


def along(h, b):
    """`a` of the point on a line along the track that lies `h` across the street."""
    return (h - 0.343 * b) / 0.939


def bed(a):
    """The track's bed falls to the east."""
    return 48.5 - FALL * a


def start(side, b):
    """Where the bank west (-1) or east (1) of the street begins."""
    if side < 0 or b <= CORNER[0][0]:
        return along(side * (HALF + 1.0), b)
    for (b0, a0), (b1, a1) in zip(CORNER, CORNER[1:], strict=False):
        if b <= b1:
            return a0 + (a1 - a0) * (b - b0) / (b1 - b0)
    return CORNER[-1][1]


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def ground(x, y, z):
    """The ground outside is known each 120 m, and there the bank lifts it over the street. By the
    survey the land round the bank is flat. It goes over into `z` at the plan's edge and 50 m
    out."""
    a = (x - CENTRE[0]) * TRACK[0] + (y - CENTRE[1]) * TRACK[1]
    flat = FLOOR + min(1.2, 0.01 * max(0.0, abs(a) - 20))
    out = math.hypot(max(60 - x, x - 250, 0), max(y - 720, 0))
    w = smooth((y - 560) / 14) * smooth(1 - out / 50)
    along, beside = on_street(x, y)
    meets = min(1.0, max(0.0, 1 + along / 6 if along < 0 else 1 - along / 18))
    flat += (TOWN - FLOOR) * meets * smooth((24 - abs(beside)) / 10)
    return z + (flat - z) * w


def on_street(x, y):
    """(metres along the street from where the town's own roadway ends, metres beside it)."""
    dx, dy = x - ENDS[0], y - ENDS[1]
    return dx * STREET[0] + dy * STREET[1], dx * STREET[1] - dy * STREET[0]


def net():
    """Lines for the net of the land, where `ground` bends it."""
    rows = [LineString([(10, y), (300, y)]) for y in (567, 574, *range(590, 771, 20))]
    for s in (-6, 0, 9, 18):
        x, y = ENDS[0] + STREET[0] * s, ENDS[1] + STREET[1] * s
        rows.append(LineString([(x + STREET[1] * k, y - STREET[0] * k) for k in (-24, 24)]))
    return rows + [LineString([(x, 560), (x, 770)]) for x in range(10, 301, 20)]


def footprint(beside=14):
    """What the bridge and its banks cover. No house stands on a bank's upper half, and with
    `beside` 23 no other tree on all of it."""
    line = LineString([xy(-120, -1), xy(112, -1)]).buffer(beside, cap_style="flat")
    return line.intersection(box(-400, 560, 600, 900))


def facing(m, pts, mat, to):
    """A flat face that looks toward the point `to`."""
    (ax, ay, az), (bx, by, bz), (cx, cy, cz) = pts[:3]
    u, v = (bx - ax, by - ay, bz - az), (cx - ax, cy - ay, cz - az)
    n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
    if sum(k * (t - p) for k, t, p in zip(n, to, pts[0], strict=True)) < 0:
        pts = pts[::-1]
    m.poly(pts, mat)


def lie(x, y, z):
    """The height of the bank or of the ground at a point."""
    dx, dy = x - CENTRE[0], y - CENTRE[1]
    a, b = dx * TRACK[0] + dy * TRACK[1], dy * TRACK[0] - dx * TRACK[1]
    low = z(x, y)
    if not SECTION[0][0] < b < SECTION[-1][0] or start(-1, b) < a < start(1, b):
        return low
    for (b0, over0), (b1, over1) in zip(SECTION, SECTION[1:], strict=False):
        if b <= b1:
            return max(low, bed(a) + over0 + (over1 - over0) * (b - b0) / (b1 - b0))
    return low


def trees(z):
    """[x, y, height, radius, kind, ground], as outskirts.py has them."""
    over = [(*(round(v) for v in xy(a, b)), tall) for a, b, tall in HANGING]
    return [[x, y, tall, round(1.6 + 0.2 * tall, 1), (x * 7 + y * 3) % 4, round(lie(x, y, z), 2)]
            for x, y, tall in (*TREES, *over)]  # fmt: skip


def shrubs(z):
    """The growth that hides the banks beside the walls: the kit's loose shrubs, grown wild. That
    it is dense is as seen in the street; where each stands is UNVERIFIED."""
    out = []
    for side in (-1, 1):
        for i in range(21):
            for j in range(-9, 10):
                h = zlib.crc32(f"{side}/{i}/{j}".encode())
                b = -1.25 + 2.5 * j + h % 97 / 60 - 0.8
                a = start(side, b) + side * (1.5 + 2.5 * i + h // 97 % 89 / 60)
                if SIDES[0] - 0.9 < b < SIDES[1] + 0.9 or not -22 < b < 20 or h % 11 < i / 3 - 2:
                    continue
                x, y = xy(a, b)
                if y < 566:
                    continue
                kind = ("shrub_loose", "shrub_loose", "shrub_wide", "shrub_round")[h // 9000 % 4]
                size = 2.1 + h // 500 % 100 / 70
                out.append([kind, x, y, lie(x, y, z) - 0.25, h % 628 / 100, size, -1, 0.0, 0.0])
    return out


def build(m, z, road=None):
    """`z(x, y)`: the ground. `road`: the roadway there, for its curbs."""
    for side in (-1, 1):
        bank(m, z, side)
        abutment(m, z, side)
    span(m)
    rails(m)
    if road is not None:
        kerbs(m, z, road)


def bank(m, z, side):
    """The bank from the abutment outward, and the wing wall that holds its end."""
    rows = []
    for b, over in SECTION:
        a0 = start(side, b)
        if side < 0:
            stations = [a0, -32.0, -60.0, -95.0, -130.0, TO]
        else:
            end = (EDGE - CENTRE[1] - TRACK[0] * b) / TRACK[1]
            stations = [a0, 45.0, 75.0, end - 12, end]
        row = []
        for a in stations:
            x, y = xy(a, b)
            low = z(x, y)
            high = max(bed(a) + over, low - 0.3)
            last = a == stations[-1]
            row.append((x, y, low - (0.3 if side < 0 else 0.0) if last else high))
        rows.append(row)
    for k, (p, q) in enumerate(zip(rows, rows[1:], strict=False)):
        mat = BED if SECTION[k][0] == -5.8 else BANK
        for i in range(len(p) - 1):
            four = [p[i], p[i + 1], q[i + 1], q[i]]
            top = (four[0][0], four[0][1], 1000.0)
            facing(m, [four[0], four[1], four[2]], mat, top)
            facing(m, [four[0], four[2], four[3]], mat, top)
    street = (*CENTRE, 43.0)
    for k, (p, q) in enumerate(
        zip(rows, rows[1:], strict=False)
    ):  # a wall, a little over the earth
        if SECTION[k][0] == SIDES[0]:
            continue  # the abutment is there
        (ax, ay, az), (bx, by, bz) = p[0], q[0]
        la, lb = z(ax, ay), z(bx, by)
        if max(az - la, bz - lb) < 0.1:
            continue
        ta, tb = max(az, la) + 0.25, max(bz, lb) + 0.25
        facing(m, [(ax, ay, la - 0.3), (bx, by, lb - 0.3), (bx, by, tb), (ax, ay, ta)], CONCRETE,
               street)  # fmt: skip
        d = math.dist((ax, ay), (bx, by))
        n = (-(by - ay) / d * 0.4, (bx - ax) / d * 0.4)
        if (n[0] * STREET[1] - n[1] * STREET[0]) * side < 0:  # away from the street
            n = (-n[0], -n[1])
        back = [(bx + n[0], by + n[1], tb), (ax + n[0], ay + n[1], ta)]
        facing(m, [(ax, ay, ta), (bx, by, tb), *back], PALE, (ax, ay, 1000.0))


def abutment(m, z, side):
    """A block of concrete across the track's whole width, up to the deck's lip."""
    b0, b1 = SIDES[0] - 0.15, SIDES[1] + 0.15
    near, far = side * HALF, side * (HALF + DEEP)
    ring = [xy(along(h, b), b) for h, b in ((near, b0), (far, b0), (far, b1), (near, b1))]
    low = min(z(*q) for q in ring) - 0.4
    for a, b in ((b0, b0 + 1.1), (b1 - 1.1, b1)):  # the squared ends beside the track
        block = [xy(along(h, q), q) for h, q in ((near, a), (far, a), (far, b), (near, b))]
        m.prism(block, low, LIP - FALL * along(near, a) + 0.1, CONCRETE)
    inner = [(near, b0 + 1.1), (far, b0 + 1.1), (far, b1 - 1.1), (near, b1 - 1.1)]
    m.prism([xy(along(h, b), b) for h, b in inner], low, BAND + 0.3, CONCRETE)


def slab(m, b, way, ends, off, wide, z0, z1, mat, bottom=False):
    """A beam along the track that falls with it. `b`, `way`: the bridge's outer face and its side;
    `ends`: from and to along the track; `off`: how far it lies behind that face; `z0`, `z1`: its
    heights in the middle of the bridge."""
    out, back = b - way * off, b - way * (off + wide)
    at = lambda a, q, z: (*xy(a, q), z - FALL * a)  # noqa: E731
    (a0, a1), c = ends, xy(sum(ends) / 2, (out + back) / 2)
    facing(m, [at(a0, out, z0), at(a1, out, z0), at(a1, out, z1), at(a0, out, z1)], mat,
           (*xy(a0, out + way), z0))  # fmt: skip
    facing(m, [at(a0, back, z0), at(a1, back, z0), at(a1, back, z1), at(a0, back, z1)], mat,
           (*xy(a0, back - way), z0))  # fmt: skip
    facing(m, [at(a0, out, z1), at(a1, out, z1), at(a1, back, z1), at(a0, back, z1)], mat,
           (*c, 1000.0))  # fmt: skip
    if bottom:
        facing(m, [at(a0, out, z0), at(a1, out, z0), at(a1, back, z0), at(a0, back, z0)], mat,
               (*c, 0.0))  # fmt: skip


def span(m):
    """Two plate girders with ribs, the band of concrete on them with its lip, and the railing."""
    for b, way in ((SIDES[0], -1), (SIDES[1], 1)):
        a0, a1 = along(-HALF, b), along(HALF, b)

        def put(ends, *more, b=b, way=way):
            slab(m, b, way, ends, *more)

        full = a0, a1
        put(full, 0.42, 0.05, SEAT, BAND, STEEL)  # the plate
        put(full, 0.2, 0.5, SEAT + 0.05, SEAT + 0.13, STEEL)
        put(full, 0.2, 0.5, SEAT, SEAT + 0.05, RUST, True)
        put(full, 0.2, 0.5, BAND - 0.08, BAND, STEEL, True)
        for k in range(13):
            at = a0 + 0.12 + (a1 - a0 - 0.24) * k / 12
            m.box(xy(at, b - way * 0.34), TRACK, (0.05, 0.09), SEAT + 0.1 - FALL * at,
                  BAND - 0.05 - FALL * at, STEEL)  # fmt: skip
        put(full, 0.12, 0.5, BAND, LIP - 0.22, CONCRETE, True)
        put(full, 0.0, 0.62, LIP - 0.22, LIP, PALE, True)
        for k in range(26):  # what the rain has left: a flat mark on the band
            s = a0 + (a1 - a0) * (k + 0.5 + 0.35 * math.sin(k * 2.7)) / 26
            half = 0.03 + 0.07 * abs(math.sin(k * 3.3))
            foot = max(BAND + 0.03, LIP - 0.22 - 0.3 - 0.9 * abs(math.sin(k * 1.9)))
            q = b - way * 0.112
            mark = [(*xy(a, q), z - FALL * a) for a, z in (
                (s - half, LIP - 0.22), (s + half, LIP - 0.22), (s + half * 0.3, foot),
                (s - half * 0.4, foot))]  # fmt: skip
            facing(m, mark, STAIN, (*xy(s, q + way), foot))
        for k in range(14):
            at = a0 + (a1 - a0) * k / 13
            m.box(xy(at, b - way * 0.275), TRACK, (0.025, 0.025), LIP - FALL * at,
                  LIP + 1.05 - FALL * at, PIPE)  # fmt: skip
        for high in (0.55, 1.03):
            put(full, 0.25, 0.05, LIP + high, LIP + high + 0.05, PIPE, True)
    b0, b1 = SIDES[0] + 0.5, SIDES[1] - 0.5
    corners = [(along(h, b), b) for h, b in ((-HALF, b0), (HALF, b0), (HALF, b1), (-HALF, b1))]
    facing(m, [(*xy(a, b), bed(a) - 0.05) for a, b in corners], BED, (*CENTRE, 1000.0))
    facing(m, [(*xy(a, b), SEAT + 1.1 - FALL * a) for a, b in corners], UNDER, (*CENTRE, 0.0))
    for k in range(1, 8):  # beams from girder to girder
        c = (b0 + b1) / 2
        at = along(-HALF + 2 * HALF * k / 8, c)
        low = SEAT + 0.4 - FALL * at
        half = (b1 - b0) / 2 - 0.12, 0.15
        m.box(xy(at, c), (-TRACK[1], TRACK[0]), half, low, low + 0.7, UNDER, bottom=True)


def rails(m):
    """The one track that is left, without its ties: nobody stands as high."""
    for b in (0.8 - 0.7175, 0.8 + 0.7175):
        end = (EDGE - CENTRE[1] - TRACK[0] * b) / TRACK[1] - 12
        cuts = [-130.0 + (end + 130.0) * k / 6 for k in range(7)]
        for a0, a1 in zip(cuts, cuts[1:], strict=False):
            for off, out in ((-0.035, -1), (0.035, 1)):
                side = [(*xy(a, b + off), bed(a) + dz)
                        for a, dz in ((a0, -0.3), (a1, -0.3), (a1, 0.15), (a0, 0.15))]  # fmt: skip
                facing(m, side, RAIL, (*xy((a0 + a1) / 2, b + out), bed(a0)))
            corners = (a0, -0.035), (a1, -0.035), (a1, 0.035), (a0, 0.035)
            top = [(*xy(a, b + off), bed(a) + 0.15) for a, off in corners]
            facing(m, top, RAIL, (*xy(a0, b), 1000.0))


def kerbs(m, z, road):
    """Curbs of the street on its way under the bridge, from where those of the town end."""
    here = LineString([(CENTRE[0] - STREET[0] * 20, CENTRE[1] - STREET[1] * 20),
                       (CENTRE[0] + STREET[0] * 45, CENTRE[1] + STREET[1] * 45)])  # fmt: skip
    zone = here.buffer(13, cap_style="flat").intersection(box(-400, 560.1, 600, 900))
    strip = road.buffer(0.15, join_style="mitre").difference(road).intersection(zone)
    for g in getattr(strip, "geoms", [strip]):
        if g.geom_type == "Polygon" and g.area > 0.1:
            rim(m, g.simplify(0.03), z)


def rim(m, g, z):
    """A curb's top and sides, 12 cm over the roadway."""
    for three in cdt(g):
        pts = [(x, y, z(x, y) + 0.12) for x, y in three]
        facing(m, pts, KERB, (*pts[0][:2], 1000.0))
    for ring in (g.exterior, *g.interiors):
        line = LineString(ring.coords).segmentize(15.0)
        c = list(line.coords)
        for p, q in zip(c, c[1:], strict=False):
            if math.dist(p, q) < 0.05:
                continue
            four = [(*p, z(*p) - 0.1), (*q, z(*q) - 0.1), (*q, z(*q) + 0.12), (*p, z(*p) + 0.12)]
            d = math.dist(p, q)
            n = ((q[1] - p[1]) / d, -(q[0] - p[0]) / d)
            mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
            if g.contains(Point(mid[0] + n[0] * 0.05, mid[1] + n[1] * 0.05)):
                n = (-n[0], -n[1])
            facing(m, four, KERB, (mid[0] + n[0], mid[1] + n[1], z(*mid)))
