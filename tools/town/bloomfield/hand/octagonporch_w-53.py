"""The blue house of 1889 at the west edge of the town. The plan stops at the edge and holds only
its back wing with the roof terrace; the scan of 2023 goes on and shows the whole house: a gable to
the street, a cross gable to the left, a wing behind. The look (looks/-5_3.json) has its roofs; this
module says how much ground they cover, so that the plain body of the far country stays out, and
draws what a look cannot say: the porch round three sides of the front whose right corner is an
eight-sided pavilion with a pointed roof, the broad chimney, the white rail of the terrace (seen in
the street and from the air, October 2026; places and heights: scan of 2023) and the low deck behind
(scan of 2023). UNVERIFIED: how many posts the porch has, its steps (a gap in the bushes on the
scan), that it has no rail, the height of the chimney, what the low deck is made of
and its rail, and the ground west of the edge."""

import math
from pathlib import Path

import houses
import looks
import porches as fore
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

ID = "s-717_496"
AT, TURN = (-725.34, 498.29), (0.66941, -0.74289)  # as in the plan
CORNER = (8.05, -8.15)  # of the walls, the middle of the pavilion
LEAN, PEAK = 0.25, 4.94  # the slope of the porch's roof and its height at the walls
REACH = 3.25  # from the corner to the edge of the pavilion's roof
EDGE_Y, EDGE_X, END = -11.1, -1.7, -4.85  # the roof's front and left edges, its back end
STEPS = (4.4, 0.95)  # the middle of the steps and half their width
TERRACE = (7.7, 12.03, 2.32, 7.53, 4.82)  # x, x, y, y of its walls and its floor
BACK = (2.3, 9.3, 7.0, 10.3)  # the low deck behind


def pavilion(reach):
    """The five free corners of the eight-sided pavilion, from the front round to its back end."""
    (x, y), a = CORNER, reach * math.tan(math.pi / 8)
    return [(x - a, y - reach), (x + a, y - reach), (x + reach, y - a), (x + reach, y + a),
            (x + a, y + reach)]  # fmt: skip


def edge(inset=0.0):
    """The open edge of the porch from its left end to its back end, `inset` metres in."""
    x, y, r = EDGE_X + inset, EDGE_Y + inset, REACH - inset
    ring = pavilion(r)
    a = ring[0]
    return [(x, END), (x, y), (a[0] - (y - a[1]), y), *ring, (CORNER[0], CORNER[1] + r)]


def outline(inset=0.0):
    """The porch's ground, with the house's walls as its inner edge."""
    return [*edge(inset), CORNER, (-0.35, CORNER[1]), (-0.35, END)]


def height(x, y):
    """The porch's roof: it falls away from the walls and the corner to every side."""
    dx, dy, k = x - CORNER[0], y - CORNER[1], math.sqrt(0.5)
    if dx <= 0 and y <= CORNER[1]:
        away = max(-dy, EDGE_X + (y - EDGE_Y) - x - dy)  # the left strip meets the front in a hip
        return PEAK - LEAN * away
    return PEAK - LEAN * max(-dy, k * (dx - dy), dx, k * (dx + dy), dy)


class Victorian(houses.House):
    def sill_steps(self, groups):
        """The porch has the steps."""

    def roof(self, p):
        """The terrace has a pale floor."""
        old = self.mats
        if p.kind == "flat":
            self.mats = old | {"roof": looks.paint("#d6d1c2")}
        super().roof(p)
        self.mats = old

    def chimney(self, x, y, top, mat=None):
        """Broad along the slope: 0.6 by 1.7 m."""
        foot = self.low + self.main.z(x, y) - 0.9
        brick = mat or self.mats["chimney"]
        self.m.box(self.xy(x, y), self.u, (0.3, 0.85), foot, self.low + top, brick)
        self.m.box(self.xy(x, y), self.u, (0.37, 0.92), self.low + top - 0.32,
                   self.low + top - 0.12, brick, bottom=True)  # fmt: skip


def porch(h):
    ring = [h.xy(*q) for q in outline(0.3)]
    h.fronts.append(ring)
    floor, foot = h.low + h.base, min(h.ground(*q) for q in ring) - 0.3
    h.m.prism(ring, foot, floor - 0.12, h.mats["base"], top=False)
    h.m.prism(ring, floor - 0.12, floor, h.mats["floor"], bottom=True)
    # the roof: left strip, front (one plane with the pavilion's front), the pavilion's other sides
    rim, c = edge(), (*CORNER, PEAK)
    hip = CORNER[1] - EDGE_Y + EDGE_X  # where the hip meets the front wall
    left = lambda x: PEAK - LEAN * (CORNER[1] - EDGE_Y) + LEAN * (x - EDGE_X)  # noqa: E731
    low = left(EDGE_X)
    h.face([(EDGE_X, END, low), (EDGE_X, EDGE_Y, low), (hip, CORNER[1], PEAK),
            (-0.35, CORNER[1], left(-0.35)), (-0.35, END, left(-0.35))], "roof")  # fmt: skip
    at = lambda q: (*q, height(*q))  # noqa: E731
    h.face([(EDGE_X, EDGE_Y, low), at(rim[2]), at(rim[3]), at(rim[4]), c, (hip, *c[1:])], "roof")
    for a, b in zip(rim[4:], rim[5:], strict=False):
        h.face([at(a), at(b), c], "roof")
    line = [(*rim[0], low), (*rim[1], low), *(at(q) for q in rim[2:])]
    under = low - 0.26
    for a, b in zip(line, line[1:], strict=False):  # the board at the edge
        h.face([(*a[:2], under), (*b[:2], under), b, a], "trim")
    h.face([(*q, under) for q in outline()[::-1]], "trim")
    # beam and round posts
    inner = edge(0.42)
    posts = [(0.55, EDGE_Y + 0.42), (STEPS[0] - 1.25, EDGE_Y + 0.42),
             (STEPS[0] + 1.25, EDGE_Y + 0.42), inner[0][:1] + (END - 0.2,), inner[1],
             ((inner[0][0]), (END + EDGE_Y) / 2), *inner[3:8]]  # fmt: skip
    with h.m.inferred():  # white and round they are; how many and where is a guess
        for q in posts:
            fore.post(h, q, "round", h.base, under + 0.02, 0.11)
    for a, b in zip(inner, inner[1:], strict=False):
        long = math.dist(a, b)
        if long < 0.05:
            continue
        p, q = h.xy(*a), h.xy(*b)
        along = ((q[0] - p[0]) / long, (q[1] - p[1]) / long)
        middle = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        h.m.box(middle, along, (long / 2 + 0.03, 0.07), h.low + under - 0.2, h.low + under + 0.01,
                h.mats["trim"], bottom=True)  # fmt: skip
    with h.m.inferred():
        fore.steps(h, (STEPS[0], EDGE_Y + 0.3), "s", STEPS[1])


def balustrade(h, a, b, z, mat):
    """A rail from a to b on a floor `z` over the house's foot: posts, two bars, thin ones."""
    long, p, q = math.dist(a, b), h.xy(*a), h.xy(*b)
    along = ((q[0] - p[0]) / long, (q[1] - p[1]) / long)
    spot = lambda t: (p[0] + along[0] * t, p[1] + along[1] * t)  # noqa: E731
    n, z = max(1, round(long / 1.8)), h.low + z
    for k in range(n + 1):
        h.m.box(spot(long * k / n), along, (0.06, 0.06), z - 0.05, z + 1.08, mat)
    for low, high in ((0.1, 0.17), (0.92, 1.0)):
        h.m.box(spot(long / 2), along, (long / 2, 0.035), z + low, z + high, mat, bottom=True)
    count = round(long / 0.15)
    for k in range(1, count):
        h.m.box(spot(long * k / count), along, (0.018, 0.018), z + 0.15, z + 0.93, mat, top=False)


def terrace(h):
    x0, x1, y0, y1, z = TERRACE
    for a, b in (((8.15, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0 + 0.05, y1))):
        balustrade(h, a, b, z, h.mats["trim"])


def low_deck(h):
    x0, x1, y0, y1 = BACK
    wood, top = looks.paint("#8f8272", "wood"), h.low + h.base
    ring = [h.xy(*q) for q in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    h.fronts.append(ring)
    h.m.prism(ring, min(h.ground(*q) for q in ring) - 0.3, top - 0.15, wood, top=False)
    h.m.prism(ring, top - 0.15, top, wood, bottom=True)
    a, b = 5.1, 7.4
    for p, q in (((x0 + 0.06, y0 + 0.2), (x0 + 0.06, y1 - 0.06)),
                 ((x0 + 0.06, y1 - 0.06), (a, y1 - 0.06)),
                 ((b, y1 - 0.06), (x1 - 0.06, y1 - 0.06)),
                 ((x1 - 0.06, y1 - 0.06), (x1 - 0.06, 7.7))):  # fmt: skip
        balustrade(h, p, q, h.base, h.mats["trim"])
    old, h.mats = h.mats, h.mats | {"steps": wood}
    fore.steps(h, ((a + b) / 2, y1), "n", (b - a) / 2 - 0.1)
    h.mats = old


def footprint():
    """The walls of all its parts, the porch and the low deck."""
    (x, y), (u, v) = AT, TURN
    rows = [box(-0.35, -8.15, 8.05, 2.95), box(-1.45, -4.85, 3.5, 2.85), box(0.25, 2, 7.35, 7.05),
            box(7.3, 2.32, 12.03, 7.53), box(BACK[0], BACK[2], BACK[1], BACK[3]),
            Polygon(outline(0.3))]  # fmt: skip
    whole = unary_union(rows).buffer(0.02).buffer(-0.02)
    return Polygon([(x + u * a - v * b, y + v * a + u * b) for a, b in whole.exterior.coords])


def build(m, p):
    b = next((b for b in p.d["buildings"] if b["id"] == ID), None)
    if b is None or math.dist(b["at"], AT) > 0.1:
        return
    look, road = looks.table(Path(__file__).parents[1])[ID], p.shape("road")
    row = looks.shaped({k: v for k, v in b.items() if k != "dormers"}, look, look.get("year"))
    row = row | {"says": row["says"] | {"porches": [{"kind": "none"}]}}  # this module's
    mats = looks.home_mats(row, look) | {"chimney": looks.material("brick", "#8a4c3b")}
    h = Victorian(m, row, mats, p.z, lambda x, y: road.distance(Point(x, y)))
    with m.inferred(looks.guessed(row, look).__contains__):
        h.build(2)
        porch(h)
        terrace(h)
    with m.inferred():
        low_deck(h)
    if h.doorway:
        p.homes.append((ID, *h.doorway))
    p.fronts += h.fronts
