"""Drives as the state's aerial of 2020 shows them, round the green and between the flats and the
brick house on Park Avenue. The survey takes the dark ground of a scan for a drive, so a tree's
shadow cut notches into some and hid others. Edges are read off the aerial, within half a metre;
UNVERIFIED where a tree or a shadow lies over them (OVERCAST), and how high the divider is."""

import math

import looks
from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union

# what the survey has there goes: [(x0, y0, x1, y1)]
CLEAR = [
    (88.5, 97, 131, 107),
    (84, 58, 119, 66),
    (124, 33.5, 137.5, 42),
    (72.8, -82, 108, -75.5),
    (-142.5, 247, -127.5, 266),
    (-655.5, -252.5, -644, -239),  # a pool
    (123.4, 128, 142.5, 158.2),  # the drive round a walled terrace
    (117, 138.9, 136, 146.9),
    (171, 97, 187.5, 155.2),  # the drive that bends round a tree
    (-48.3, -30.6, 0, 15.8),  # shadows in the beds round the Library Esplanade
    (-56, -45, -26, -30.6),
    (-44, 15.8, -37.5, 31.4),
    (-77.5, 8, -74.5, 16),
]
NO_YARD = [  # a drive that spread before the porch of a house with its own drive on the other side
    [(-357.0, 474.1), (-353.7, 480.4), (-361.3, 484.3), (-364.6, 478.0)],
]
DRIVES = {
    # east of the green, from the north
    "north house": [(110.6, 174.9), (115.9, 174.9), (117.2, 210.0), (111.9, 210.0)],
    "two garages": [(86, 105.6), (99.8, 104.6), (118.1, 104.3), (125.3, 107.8), (129.8, 107.8),
                    (130.1, 98.9), (118.1, 97.2), (117, 94.7), (112, 94.7), (86, 94.7)],
    "corner house": [(84, 64.7), (96.7, 64.4), (100, 65.2), (114.2, 64.7), (123.4, 61.3),
                     (129.8, 60.6), (129.8, 58.3), (116.3, 59.3), (107.8, 60.6), (96.4, 60.2),
                     (84, 59.9)],
    "brown garage": [(134.5, 43.2), (139.1, 43.2), (139.4, 31), (136.2, 31)],
    "church": [(73.5, -50.6), (84.8, -51.3), (105.2, -52.9), (111.5, -51.1), (111.5, -55.1),
               (104.3, -55.4), (84.8, -53.8), (73.5, -53.6)],
    "south of the church": [(72.5, -80.3), (81.2, -79.4), (107.5, -80.6), (107.5, -83.3),
                            (84.8, -83.3), (72.5, -83.3)],
    # south of the long street at the green's north end
    "round the terrace": [(136.9, 158.6), (136.7, 150), (136.1, 143), (135.7, 140.6),
                          (134.6, 138.6), (132.6, 137.4), (130, 137.1), (124.6, 137.5),
                          (124.6, 129.6),
                          (141.2, 128.4), (141.3, 133.5), (139.5, 136.5), (139.7, 147),
                          (140.9, 158.6)],
    "before the barn": [(172.7, 103), (172.6, 99.6), (187, 98.4), (187, 101.2), (180, 103.2),
                        (176.1, 107.5), (172.7, 107.5)],
    # Park Avenue: the left lane to the garages of the flats, the right one to the brick house
    "flats": [(-149.4, 254.9), (-147.6, 263.4), (-144.5, 276.9), (-139.5, 300), (-139.3, 316),
              (-131.5, 316), (-133.2, 308.5), (-137, 282), (-140, 265.6), (-142.1, 253.6)],
    "beside the flats": [(-141.7, 261.3), (-135.8, 260.1), (-136.4, 254.8), (-142.2, 256)],
}  # fmt: skip
# the end of a lot, where no car stands: the walk to the Library Esplanade begins there
LOT = [(-45.8, -30.6), (-36.5, -32.6), (-35.2, -37.4), (-40, -40), (-45.8, -41)]
# a drive of one width along its middle: the points and metres across
BENT = {
    "round the tree": ([(177.8, 155.8), (177.3, 148), (178.7, 143.6), (181.3, 140), (182.6, 136.6),
                        (182.4, 132.5), (180.4, 128.4), (177.2, 125), (174.9, 121), (174.4, 116),
                        (174.4, 105)], 3.4),
}  # fmt: skip
# paving of the survey behind the walk that the aerial does not have, and a front walk it does
NO_PAVING = [[(-144.5, 257), (-136, 255.8), (-136, 252.95), (-144.5, 254.55)]]
WALKS = [
    [(-135.2, 264.6), (-133.4, 264.3), (-134.9, 252.3), (-136.4, 252.6)],
    # the terrace
    [(117.8, 146), (135, 147), (134.9, 143.4), (133.8, 140.6), (132, 139), (117.8, 138.9)],
    [(-43.6, 25), (-38.4, 25), (-38.1, 31), (-43.6, 31.2)],  # between the library's halves
]
PATHS = [  # Park Avenue: at the west corner of each of the three flats, a thin walk to its side
    ((-209.7, 277.0), (-211.7, 267.4), 1.1),
    ((-187.1, 272.2), (-188.5, 263.2), 1.1),
    ((-163.9, 267.4), (-165.8, 257.6), 1.1),
    ((-180.7, 261.5), (-181.0, 257.5), 2.5),  # and two ways over the strip at the curb
    ((-157.6, 257.4), (-158.0, 253.0), 2.6),
    ((-48.2, -25.8), (-43.0, -21.6), 1.4),  # from the library's lot to the esplanade
    ((122.9, 154.4), (122.6, 160.8), 1.1),  # a front walk
]
# a walk with lawn on both sides, where the scan had paving up to the curb: what goes, its middle
# and its width
VERGES = [
    ([(106.5, 166), (112.6, 166), (112.6, 159), (106.5, 159)], ((106, 162.2), (113, 161.6)), 1.3),
    ([(142.2, 164), (168.6, 161), (168.6, 153), (142.2, 156)], ((141, 159), (169.5, 156.35)), 1.3),
]
# the ground round the pumps of the filling stations, as the aerial has it: no lawn there
FORECOURTS = [
    [(-169, -151.5), (-151.5, -141.5), (-136, -170), (-161.5, -184)],  # Bloomfield Avenue 630
    [(482.5, 165), (479.5, 131), (490, 127), (499, 122), (511, 113), (515, 117), (497, 138.5),
     (503, 145), (492, 157)],  # Beach Street: paved from the walk to the shop and the bank
    [(-261.5, 121), (-238, 122), (-232, 108), (-233, 99), (-247, 94)],  # Bloomfield Avenue 717
]
# the paving between a drive and the roadway
APRONS = [[(-149.6, 255.3), (-141.4, 253.7), (-142.6, 249.5), (-150.8, 251.5)]]
# ways for cars through a building, as asphalt that runs from the roadway straight in between curbs
# with round ends, two white lines for the walk across (frames of 2018 on Lackawanna Place, the
# aerial on Glenwood Avenue): [(its two corners at the wall and two in the street, the radius of the
# ends, how far the lines' middle lies from the wall, or None)]
WAYS = [
    # the passage beside the parking deck, and the court behind it
    ([(-190.2, -394.35), (-193.5, -382.95), (-204.2, -386.1), (-200.8, -397.5)], 2.6, 2.6),
    # the way in for deliveries, south of the deck
    ([(-178.05, -431.0), (-176.45, -436.4), (-187.3, -439.6), (-188.9, -434.2)], 2.6, 2.6),
    # the deck's way to Glenwood Avenue; the aerial shows no line across
    ([(-101.62, -427.22), (-97.42, -421.62), (-87.58, -429.01), (-91.79, -434.6)], 2.0, None),
]
COURT = [(-190.8, -394.5), (-194.1, -383.1), (-193.2, -381.0), (-180.4, -377.0), (-128.6, -360.0),
         (-116.4, -364.0), (-114.5, -372.4), (-189.0, -396.0)]  # fmt: skip
# the small raised island in the mouth of Lackawanna Place, with a STOP sign on it (the aerial of
# 2020 for its place, frames of July 2018; its exact outline is UNVERIFIED); the walk that leads
# over it: the four corners of its strip of bars, which has a line at each side on the left part
# only; the double yellow line that ends at it and the arrows of the two lanes (a view of October
# 2026; where exactly they lie is UNVERIFIED): [(shape, middle, angle)]
ISLAND = [(-215.0, -322.5), (-211.5, -320.8), (-210.9, -321.4), (-213.9, -324.7), (-215.0, -324.1)]
MOUTH = [(-224.6, -325.2), (-206.9, -323.1), (-206.5, -326.1), (-223.9, -328.2)]
MIDST = [[(-214.445, -340.2), (-214.2, -327.7)], [(-214.155, -340.2), (-213.91, -327.7)]]
ARROWS = [("left", (-212.6, -333.2), 88), ("straight", (-209.9, -332.9), 86)]
OVERCAST = ("corner house", "south of the church", "flats", "round the tree", "before the barn",
            "LOT")  # fmt: skip
DIVIDER = [(-145.9, 254.4), (-142.1, 270.4), (-138.8, 284.4), (-132.9, 308.2)]
BROAD, HIGH = 0.35, 0.15
STONE = looks.material("concrete", "#c4beb1")


def eased(line, times=3):
    """The line with its corners cut, so that it bends (Chaikin)."""
    for _ in range(times):
        cut = [((3 * a[0] + b[0]) / 4, (3 * a[1] + b[1]) / 4, (a[0] + 3 * b[0]) / 4,
                (a[1] + 3 * b[1]) / 4) for a, b in zip(line, line[1:], strict=False)]  # fmt: skip
        line = [line[0], *(q for c in cut for q in (c[:2], c[2:])), line[-1]]
    return LineString(line)


def lanes():
    """The drives of this file as one shape."""
    bent = [eased(line).buffer(w / 2, cap_style="flat") for line, w in BENT.values()]
    return unary_union([*(Polygon(r).buffer(0) for r in DRIVES.values()), *bent])


def mouth(d):
    """The ISLAND, and the paint before it."""
    import streetlines  # noqa: F401  (it finds the shapes of the campus's paint)
    from layout import primitives

    isle = Polygon(ISLAND).buffer(-0.3).buffer(0.3)
    street = d["road"] | d["white"] | d["yellow"]
    left = [[MOUTH[0], MOUTH[1]], [MOUTH[3], MOUTH[2]]]
    white = [LineString(q).buffer(0.1, cap_style="flat") for q in left]
    white = [unary_union(white).intersection(box(-226, -330, isle.centroid.x, -320))]
    for shape, at, angle in ARROWS:
        mark = {"type": "arrow", "shape": shape, "at": list(at), "angle": angle}
        white += [Polygon(q["ring"]) for q in primitives(mark)]
    yellow = unary_union([LineString(q).buffer(0.065, cap_style="flat") for q in MIDST])
    yellow = d["yellow"] | yellow.intersection(street)
    white = d["white"] | unary_union(white).intersection(street)
    d["yellow"] = yellow.difference(isle)
    d["white"] = white.difference(isle.buffer(0.2) | d["yellow"])
    d["road"] = street.difference(d["white"] | d["yellow"] | isle)
    d["pave"] = d["pave"] | isle
    return d


def ways(d):
    """The roadway through WAYS, and the white lines of the walks across them."""
    street = d["road"] | d["white"] | d["yellow"]
    new, lines = [Polygon(COURT)], []
    for ring, r, mid in WAYS:
        way = Polygon(ring)
        near = street.intersection(way.buffer(12))
        both = near.union(way).buffer(r).buffer(-r)  # closes the corners with an arc
        new.append(both.intersection(way.buffer(r + 0.5)))
        (ax, ay), (bx, by), (cx, cy) = ring[:3]  # its corners at the wall, and one in the street
        d1 = math.dist(ring[1], ring[2])
        n = (cx - bx) / d1, (cy - by) / d1
        for off in (mid - 1.35, mid + 1.35) if mid else ():
            a, b = (ax + n[0] * off, ay + n[1] * off), (bx + n[0] * off, by + n[1] * off)
            lines.append(LineString([a, b]).buffer(0.08, cap_style="flat"))
    new, lines = unary_union(new), unary_union(lines)
    for k in d.keys() - {"road", "white", "yellow"}:
        d[k] = d[k].difference(new)
    d["road"] = d["road"] | new.difference(d["white"] | d["yellow"])
    d["white"] = d["white"] | lines
    return d


def redraw(d):
    gone = unary_union([Polygon(r) for r in NO_PAVING])
    for frame, line, wide in VERGES:
        gone |= Polygon(frame).difference(LineString(line).buffer(wide / 2))
    gone = gone.intersection(d["pave"])
    d["pave"], d["lawn"] = d["pave"].difference(gone), d["lawn"] | gone
    old = unary_union([Polygon([(a, b), (c, b), (c, e), (a, e)]) for a, b, c, e in CLEAR]
                      + [Polygon(r) for r in NO_YARD])  # fmt: skip
    new = lanes()
    new = new.difference(unary_union([d["road"], d["white"], d["yellow"], d["pave"], d["lot"]]))
    scraps = d["yard"].intersection(old).difference(new)
    d["yard"] = d["yard"].difference(old) | new
    lot = Polygon(LOT).difference(d["pave"])
    d["lot"] |= lot
    d["lawn"] = (d["lawn"] | scraps).difference(new | lot)
    apron = unary_union(
        [
            *(Polygon(r) for r in APRONS + WALKS),
            *(LineString([a, b]).buffer(w / 2, cap_style="flat") for a, b, w in PATHS),
        ]
    ).intersection(d["lawn"])
    d["pave"], d["lawn"] = d["pave"] | apron, d["lawn"].difference(apron)
    return ways(mouth(d))


def drawn():
    """What is no strip: the drives above, and the courts of the college's halls and the plaza at
    the green, pale paving with curved edges that the survey has as asphalt (open)."""
    courts = [box(75, -300, 170, -135), box(-50, -50, 12, 15)]
    return unary_union([lanes(), *courts])


def forecourts():
    return unary_union([Polygon(q) for q in FORECOURTS])


def build(m, p):
    """The low divider of pale stone along the middle of the drive on Park Avenue."""
    line = LineString(DIVIDER)
    if not p.window.intersects(line):
        return
    n = round(line.length / 4)
    rows = []
    for k in range(n + 1):
        q = line.interpolate(k / n, True)
        a, b = line.interpolate(max(k / n - 0.01, 0), True), line.interpolate(k / n + 0.01, True)
        s = BROAD / 2 / math.dist(a.coords[0], b.coords[0])
        side = (b.y - a.y) * s, (a.x - b.x) * s
        rows.append([(q.x + side[0] * e, q.y + side[1] * e) for e in (-1, 1)])
    low, top = (lambda q: (*q, p.top(*q) - 0.1)), (lambda q: (*q, p.top(*q) + HIGH))
    with m.inferred():  # its height is a guess
        for (a, b), (c, d) in zip(rows, rows[1:], strict=False):  # left and right, here and next
            m.poly([top(a), top(b), top(d), top(c)], STONE)
            m.poly([low(b), low(d), top(d), top(b)], STONE)
            m.poly([low(c), low(a), top(a), top(c)], STONE)
        (a, b), (c, d) = rows[0], rows[-1]
        m.poly([low(a), low(b), top(b), top(a)], STONE)
        m.poly([low(d), low(c), top(c), top(d)], STONE)
