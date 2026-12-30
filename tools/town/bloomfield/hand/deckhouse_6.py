"""The Georgian Revival house on the corner, whose hipped roof is cut off to a flat deck, with broad
gables that rise from the eaves to the deck, a balustrade on its porch and a closed side porch with
single windows and no door: none of them can a look say. The rest is its look in looks/1_-3.json. The deck, the slope and the gables' width and height
are measured on the scan, the gable and the balustrade are drawn after the photograph that the look
names. UNVERIFIED: the gable at the back but for its shape, the bars of the balustrade, the two ends
of the side porch and what the trees hide of its windows."""

from pathlib import Path

import houses
import looks
import porches as fore
import sides
from facade import Wall
from shapely.geometry import LineString, Point, Polygon

ID = "1289132303"
INSET = 3.5  # metres from the eaves in to the deck
HALF, MIDDLE = (
    3.0,
    10.25,
)  # half the width of the broad gables, and where they stand along the front
SIDE, SIDE_DEEP, SIDE_HIGH = (5.7, 12.3), 2.3, 3.9  # the side porch along the west wall
DARK = "#45464a"


class Cut(houses.Part):
    """A hipped roof that ends in a flat deck."""

    def climb(self, run):
        return self.rise * min(run, INSET)

    def planes(self):
        rings = [
            [
                (self.x0 + i, self.y0 + i),
                (self.x1 - i, self.y0 + i),
                # fmt: skip
                (self.x1 - i, self.y1 - i),
                (self.x0 + i, self.y1 - i),
            ]
            for i in (0.0, INSET)
        ]
        a, b = rings
        return [[a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]] for k in range(4)]


def deck(h, p):
    """The flat deck with the moulding round it."""
    x0, x1, y0, y1 = (p.x0 + INSET, p.x1 - INSET, p.y0 + INSET, p.y1 - INSET)
    o, z = 0.18, h.low + p.top()
    ring = [
        h.xy(*q) for q in ((x0 - o, y0 - o), (x1 + o, y0 - o), (x1 + o, y1 + o), (x0 - o, y1 + o))
    ]
    h.m.prism(ring, z - 0.22, z + 0.12, h.mats["trim"], bottom=True, top=False)
    h.m.poly([(*q, z + 0.12) for q in ring], looks.paint("#d3d1ca"))


def gable(h, p, front):
    """A broad gable on the wall under it, up to the deck, with a window of three parts."""
    edge, way = (p.y0, 1) if front else (p.y1, -1)
    y = edge + way * houses.OVER
    a, b = ((MIDDLE - HALF, y), (MIDDLE + HALF, y))[::way]
    z0 = p.z(MIDDLE, y)
    peak = z0 + HALF * 0.98
    back = edge + way * min((peak - p.low) / p.rise, INSET)
    m = (MIDDLE, y)
    h.face([(*a, z0), (*b, z0), (*m, peak)], "wall")
    out = lambda q, d: (q[0], q[1] - way * d)  # noqa: E731
    for e, first in ((a, False), (b, True)):  # the roof, a little before the wall, and its board
        n, f, r = out(e, 0.22), out(m, 0.22), (MIDDLE, back)
        roof = [(*n, z0), (*r, peak + 0.03), (*f, peak + 0.03)]
        roof.insert(1, (*e, z0))
        h.face(roof if first else roof[::-1], "roof")
        side = 1 if e[0] > MIDDLE else -1
        board = [(*n, z0), (*f, peak + 0.03), (*f, peak - 0.3), (n[0] - side * 0.34, n[1], z0)]
        h.face(board if first else board[::-1], "trim")
        soffit = [(n[0] - side * 0.34, n[1], z0), (*f, peak - 0.3), (*m, peak - 0.3),
                  (e[0] - side * 0.34, e[1], z0)]  # fmt: skip
        h.face(soffit if first else soffit[::-1], "trim")
    w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats)
    foot = h.low + z0 + 0.2
    sides.flat_window(w, HALF, foot, 0.95, 1.65, h.look)
    for i in (1, 2, 3):  # the bars of its upper sash
        w.flat(HALF - 0.475 + 0.2375 * i - 0.012, HALF - 0.475 + 0.2375 * i + 0.012, foot + 0.85,
               foot + 1.65, "frame", 0.03)  # fmt: skip
    for s in (-1, 1):
        sides.flat_window(w, HALF + s * 0.8, foot, 0.42, 1.0, h.look)


def balustrade(h, spec):
    """Posts, rails and bars round the flat roof of the porch before the door."""
    x0, x1, y0, y1, _, z, _ = fore.rect(h, spec, h.head)
    i, z = 0.3, h.low + z
    x0, x1, y0, y1, mat = x0 + i, x1 - i, y0 + i, y1 + houses.OVER, h.mats["trim"]
    third = (x1 - x0) / 3
    runs = [((x0 + third * k, y0), (x0 + third * (k + 1), y0)) for k in range(3)]
    runs += [((x0, y1), (x0, y0)), ((x1, y0), (x1, y1))]
    for x in (x0, x0 + third, x1 - third, x1):
        h.m.box(h.xy(x, y0), h.u, (0.12, 0.12), z, z + 0.92, mat)
        h.m.box(h.xy(x, y0), h.u, (0.16, 0.16), z + 0.92, z + 0.98, mat, bottom=True)
    for a, b in runs:
        line = LineString([a, b])
        along = h.u if a[1] == b[1] else h.v
        c = h.xy((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        for low, top in ((0.1, 0.17), (0.74, 0.83)):
            h.m.box(c, along, (line.length / 2, 0.045), z + low, z + top, mat, bottom=True)
        w, n = Wall(h.m, h.xy(*a), h.xy(*b), h.mats), round(line.length / 0.17)
        for k in range(1, n):
            s = line.length * k / n
            for o in (0.02, -0.02):  # a flat bar seen from both sides
                r = [w.at(s - 0.03, z + 0.17, o), w.at(s + 0.03, z + 0.17, o),
                     w.at(s + 0.03, z + 0.74, o), w.at(s - 0.03, z + 0.74, o)]  # fmt: skip
                h.m.poly(r if o > 0 else r[::-1], mat)


def side_porch(h, p):
    """The closed porch on the west: plain clapboard, single windows in dark casings, a dark edge."""
    x1 = p.x0 + houses.OVER
    x0, (y0, y1) = x1 - SIDE_DEEP, SIDE
    mats = h.mats | {"trim": looks.paint(DARK), "frame": h.mats["trim"]}
    foot = min(h.ground(*h.xy(x0, y)) for y in SIDE) - 0.3
    more = {"w": 0.85, "h": 1.5, "sill": 1.0}
    ends = [((x0, y1), (x0, y0), (0.85, 2.3, 3.95, 5.05, 6.0)), ((x0, y0), (x1, y0), (1.1,)),
            ((x1, y1), (x0, y1), (1.1,))]  # fmt: skip
    for a, b, row in ends:
        with h.m.inferred(lambda mat, n=len(row): n == 1):
            w = Wall(h.m, h.xy(*a), h.xy(*b), mats)
            w.flat(0, w.len, foot, h.low + h.base, "base")
            sides.strip(w, h.low + h.base, h.low + SIDE_HIGH - 0.3, [(s, "sash", more) for s in row],
                        h.look, h.fine)  # fmt: skip
    c, half = h.xy((x0 + x1) / 2 - 0.08, (y0 + y1) / 2), (SIDE_DEEP / 2 + 0.08, (y1 - y0) / 2 + 0.16)
    h.m.box(c, h.u, half, h.low + SIDE_HIGH - 0.4, h.low + SIDE_HIGH, mats["trim"], bottom=True)


def build(m, p):
    b = next((q for q in p.d["buildings"] if q["id"] == ID), None)
    if not b:
        return
    known, road = looks.table(Path(__file__).parents[1])[ID], p.shape("road")
    h = houses.House(m, b, looks.home_mats(b, known), p.z,
                     lambda x, y: road.distance(Point(x, y)))  # fmt: skip
    roof = Cut(b["parts"][0])
    h.parts[0] = h.main = roof
    ground = Polygon(b["body"][0][0]).buffer(0)
    with m.inferred(looks.guessed(b, known).__contains__):
        h.build(p.own.detail(ground))
        deck(h, roof)
        gable(h, roof, True)
        balustrade(h, known["porches"][0])
        side_porch(h, roof)
        with m.inferred():
            gable(h, roof, False)
