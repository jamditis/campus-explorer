"""The shelter at the corner of Bloomfield Avenue and Freeman Parkway: a low gabled roof, red with a
dark red board along its gable, a small brown sign at its top, on dark red posts. It is open to the
street and to the back; at each end stands a low white wall with a blue bench on its inner side, and
behind it two low notice boards on wooden posts (seen in the street, October 2026). Street
photographs of August 2018 settle the way of its ridge (to the street); roof outline and heights
from the scan.
Beside it stand three poster panels in a dark red frame under a thin grey top (the same
photographs; their place and bend from the aerial of 2020) and a round clipped bush. UNVERIFIED: the
number of the posts, the back of the panels, what hangs in them."""

import garden
import looks
from facade import Wall
from shapely.geometry import Polygon

ID = "1510704089"
AT, U = (-566.93, 458.32), (0.7633, 0.64604)  # x runs to the street
V = (-U[1], U[0])
LONG, WIDE = 4.0, 7.5  # its roof
EAVE, RIDGE = 58.93, 60.0
SIDE, BACK, OPEN = 0.75, 0.45, 0.85  # how far the walls stand in from the roof's edges
MATS = {
    "roof": ("shingle", "roof_8d5c5a", "#8d5c5a"),
    "edge": looks.paint("#7e2b2e", "wood"),
    "wall": looks.material("boards", "#4b3833"),
    "beam": looks.paint("#6b2a2a", "wood"),
    "low": looks.paint("#e6e4de"),
    "joint": looks.paint("#cbc8c0"),
    "bench": looks.paint("#2f5f96", "wood"),
    "sign": looks.paint("#5a3d2b", "wood"),
    "post": looks.paint("#7a5c43", "wood"),
    "sheet": looks.paint("#d9d8d0"),
    "stone": looks.paint("#a49c8f"),
    "gap": looks.paint("#7d776c"),
}


PANELS = ((1.5, -5.6), (2.47, -4.55), (3.06, -3.33), (3.3, -1.9))  # from the south-west
SHEETS = (("#8a5a86", "#4b3f7d"), ("#bcd0da", "#7fb3c4"), ("#dcc36a", "#d9dccf"))
HIGH = 2.2
BUSH = (2.7, -0.75)


def spot(x, y):
    return AT[0] + U[0] * x + V[0] * y, AT[1] + U[1] * x + V[1] * y


def area(x0, x1, y0, y1):
    return [spot(x0, y0), spot(x1, y0), spot(x1, y1), spot(x0, y1)]


def footprint():
    return Polygon(area(BACK, LONG - 0.2, SIDE, WIDE - SIDE))


def plaza():
    """The paving between it and the walk."""
    return Polygon(area(LONG - 0.3, LONG + 1.6, SIDE + 0.4, WIDE - SIDE - 0.4))


def green():
    """The lawn round it, where the plan has its outline."""
    whole = Polygon(area(-0.4, LONG + 0.4, -0.4, WIDE + 0.4))
    return whole.difference(plaza()).difference(footprint())


def panels(m, p):
    """Three upright panels on short legs, neutral coloured sheets in them."""
    red, top, back = looks.paint("#7c2f33", "wood"), looks.paint("#8d9290", "metal"), MATS["beam"]
    z = max(p.z(*spot(*q)) for q in PANELS)
    for a, b, colours in zip(PANELS, PANELS[1:], SHEETS, strict=False):
        up, down = map(looks.paint, colours)
        mats = {"red": red, "top": top, "back": back, "up": up, "down": down}
        w = Wall(m, spot(*a), spot(*b), mats)
        lo, hi, n = z + 0.22, z + HIGH, w.len
        for s in (0.02, n - 0.12):
            w.slab(s, s + 0.1, z - 0.4, hi, 0.05, "red", back=-0.05)
        for c, d in ((lo, lo + 0.1), (hi - 0.12, hi)):
            w.slab(0.02, n - 0.02, c, d, 0.05, "red", back=-0.05)
        w.slab(-0.03, n + 0.03, hi, hi + 0.05, 0.13, "top", back=-0.13)
        behind = Wall(m, spot(*b), spot(*a), w.mats)
        for q in (w, behind):
            q.flat(0.02, n - 0.02, hi, hi + 0.05, "top", 0.13)
        with m.inferred():
            w.flat(0.12, n - 0.12, lo + 0.1, lo + 0.75, "down", 0.02)
            w.flat(0.12, n - 0.12, lo + 0.75, hi - 0.12, "up", 0.02)
            behind.flat(0.02, n - 0.02, lo, hi, "back", 0.051)
    garden.bush(m, spot(*BUSH), p.z(*spot(*BUSH)) - 0.05, 0.85, 1.75)


def build(m, p):
    panels(m, p)
    mid = WIDE / 2
    floor = max(p.z(*spot(x, y)) for x in (0.5, LONG) for y in (1, WIDE - 1)) + 0.05
    slope = (RIDGE - EAVE) / mid
    top = lambda y: EAVE + slope * min(y, WIDE - y)  # noqa: E731
    roof(m, mid)
    m.prism(area(BACK, LONG - 0.2, SIDE, WIDE - SIDE), floor - 0.7, floor, MATS["gap"])
    a, b, c, d = BACK, LONG - OPEN, SIDE, WIDE - SIDE
    flags(m, floor)
    for y, way in ((c, 1), (d, -1)):  # the low walls at both ends, the benches inside
        mid_y = y + 0.07 * way  # its outer face stands clear of the slab's side
        half = (b - a) / 2
        m.box(spot((a + b) / 2, mid_y), U, (half, 0.1), floor - 0.6, floor + 1.2, MATS["low"])
        for face, turn in ((mid_y - 0.1, 1), (mid_y + 0.1, -1)):
            q, r = (spot(a, face), spot(b, face))[::turn]
            w = Wall(m, q, r, MATS)
            for k in range(1, 6):  # its courses of blocks
                w.flat(0, w.len, floor + 0.2 * k - 0.008, floor + 0.2 * k + 0.008, "joint", 0.004)
        seat = y + 0.42 * way
        m.box(spot((a + b) / 2, seat), U, ((b - a) / 2 - 0.12, 0.2), floor + 0.4, floor + 0.47,
              MATS["bench"], bottom=True)  # fmt: skip
        for x in (a + 0.4, b - 0.4):
            m.box(spot(x, seat), U, (0.05, 0.16), floor, floor + 0.4, MATS["bench"])
        for x in (a + 0.1, b - 0.1):
            m.box(spot(x, mid_y), U, (0.075, 0.075), floor + 1.2, top(y) - 0.02, MATS["beam"])
        m.box(spot((a + b) / 2, mid_y), U, ((b - a) / 2, 0.06), top(y) - 0.2, top(y) - 0.02,
              MATS["beam"], bottom=True)  # fmt: skip
    for x, way in ((a, 1), (a + 0.02, -1), (b, 1), (b + 0.12, -1)):  # the gables: boards
        ring = [(x, c, top(c)), (x, d, top(d)), (x, mid, RIDGE)][::way]
        m.poly([(*spot(*q[:2]), q[2] - 0.03) for q in ring[::-1]], MATS["wall"])
    for x in (a, b):
        m.box(spot(x, mid), V, ((d - c) / 2, 0.07), top(c) - 0.2, top(c), MATS["beam"], bottom=True)
    # the small brown sign at the top of the gable, before its boards
    m.box(spot(LONG + 0.09, mid), V, (0.42, 0.02), RIDGE - 0.62, RIDGE - 0.3, MATS["sign"],
          bottom=True)  # fmt: skip
    for y in (mid - 1.3, mid + 1.3):  # the notice boards behind it
        z = p.z(*spot(-0.7, y))
        for s in (-0.55, 0.55):
            m.box(spot(-0.7, y + s), U, (0.045, 0.045), z - 0.4, z + 1.35, MATS["post"])
        m.box(spot(-0.7, y), V, (0.5, 0.03), z + 0.62, z + 1.25, MATS["sheet"], bottom=True)
        for z0, z1 in ((0.57, 0.63), (1.25, 1.31)):
            m.box(spot(-0.7, y), V, (0.6, 0.045), z + z0, z + z1, MATS["post"], bottom=True)


def flags(m, floor):
    """Flat stones of uneven length on the floor."""
    x0, x1, y0, y1 = BACK, LONG - 0.2, SIDE, WIDE - SIDE
    for k in range(5):
        a, b = (x0 + (x1 - x0) * (k + e) / 5 for e in (0, 1))
        y, i = y0 - 0.3 * (k % 2), 2 * k
        while y < y1:
            c, d = max(y, y0), min(y + (0.9, 0.65, 1.15, 0.8)[i % 4], y1)
            if d - c > 0.05:
                one = area(a + 0.012, b - 0.012, c + 0.012, d - 0.012)
                m.poly([(*q, floor + 0.006) for q in one], MATS["stone"])
            y, i = y + (0.9, 0.65, 1.15, 0.8)[i % 4], i + 1


def roof(m, mid):
    pt = lambda x, y, z: (*spot(x, y), z)  # noqa: E731
    for y in (0.0, WIDE):
        up = [pt(0, y, EAVE), pt(LONG, y, EAVE), pt(LONG, mid, RIDGE), pt(0, mid, RIDGE)]
        up = up if y == 0 else up[::-1]
        m.poly(up, MATS["roof"])
        m.poly([(q[0], q[1], q[2] - 0.12) for q in up[::-1]], MATS["beam"])
        edge = [pt(0, y, EAVE - 0.16), pt(LONG, y, EAVE - 0.16), pt(LONG, y, EAVE), pt(0, y, EAVE)]
        m.poly(edge if y == 0 else edge[::-1], MATS["edge"])
        for x in (0.0, LONG):  # the broad board along the slope
            q = [pt(x, y, EAVE - 0.22), pt(x, mid, RIDGE - 0.22), pt(x, mid, RIDGE + 0.02),
                 pt(x, y, EAVE + 0.02)]  # fmt: skip
            m.poly(q if (x > 0) == (y == 0) else q[::-1], MATS["edge"])
            in_ = 0.05 if x else -0.05
            q = [(e[0] - U[0] * in_, e[1] - U[1] * in_, e[2]) for e in q]
            m.poly(q[::-1] if (x > 0) == (y == 0) else q, MATS["edge"])
