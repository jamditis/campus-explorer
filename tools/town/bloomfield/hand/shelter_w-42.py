"""The shelter at the corner of Bloomfield Avenue and Freeman Parkway: a low gabled roof, red with a
bright red board along its gable, that stands out over dark red-brown walls, open to the street,
with a grey bench and a low grey wall. Seen in street photographs of August 2018 from the east,
which also settle the way of its ridge (to the street); roof outline and heights from the scan.
Beside it stand three poster panels in a dark red frame under a thin grey top (the same
photographs; their place and bend from the aerial of 2020) and a round clipped bush. UNVERIFIED: the
sides that no photograph shows, the posts, the back of the panels, what hangs in them."""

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
    "edge": looks.paint("#a5494b", "wood"),
    "wall": looks.material("boards", "#4b3833"),
    "beam": looks.paint("#40302c", "wood"),
    "low": looks.paint("#a7a5a1"),
    "floor": looks.paint("#a9a69e"),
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
    m.prism(area(BACK, LONG - 0.2, SIDE, WIDE - SIDE), floor - 0.7, floor, MATS["floor"])
    a, b, c, d = BACK, LONG - OPEN, SIDE, WIDE - SIDE
    walls = (((a, c), (b, c), 1), ((b, d), (a, d), 1), ((a, d), (a, c), 0))
    for q, r, flank in walls:
        w = Wall(m, spot(*q), spot(*r), MATS)
        back = Wall(m, spot(*r), spot(*q), MATS)  # its inner face
        with m.inferred(lambda mat, flank=flank: not flank or mat == MATS["low"]):
            for e in (w, back):
                e.flat(0, e.len, floor - 0.6, floor + 0.85, "low")
                e.flat(0, e.len, floor + 0.85, top(c), "wall")
    for x, way in ((a, 1), (a + 0.02, -1), (b, 1), (b + 0.12, -1)):  # the gables: boards
        ring = [(x, c, top(c)), (x, d, top(d)), (x, mid, RIDGE)][::way]
        m.poly([(*spot(*q[:2]), q[2] - 0.03) for q in ring[::-1]], MATS["wall"])
    with m.inferred():
        for y in (c + 0.08, d - 0.08):
            m.box(spot(b, y), U, (0.08, 0.08), floor, top(y) - 0.05, MATS["beam"])
        m.box(spot(b, mid), V, ((d - c) / 2, 0.07), top(c) - 0.2, top(c), MATS["beam"], bottom=True)
    m.box(spot(a + 0.4, mid), V, ((d - c) / 2 - 0.3, 0.22), floor + 0.38, floor + 0.46, MATS["low"],
          bottom=True)  # fmt: skip
    for y in (c + 0.6, mid, d - 0.6):
        m.box(spot(a + 0.4, y), V, (0.06, 0.18), floor, floor + 0.38, MATS["low"])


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
