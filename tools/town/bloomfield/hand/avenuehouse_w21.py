"""Two neighbours on Bloomfield Avenue, each the kit's as its look says it (looks/-2_-1.json) with
what a look cannot say. The white house with two gables: its red-brown brick steps with a thin
dark railing on both sides and the low hedge from them to its right end (street photographs of
2018). The brick hall beside it: the high white panels over its walls, standing out all round but
at the back, and the glass entrance that stands back at the corner to the car park, turned to the
corner, under the white panels on thick round columns (seen in the street, October 2026), and the
dark red words on its back wall, over the band and the large window (photograph of 3 October 2024,
which shows only the end of the words).
UNVERIFIED: how many steps, the hedge's height and distance, the first letters of the words, how
far the white panels stand out, how far the entrance stands back, the place of its rail."""

import math
from pathlib import Path

import build as kit
import fronts
import houses
import letters
import looks
import porches
from facade import Wall
from shapely.geometry import Point, Polygon

HOUSE, HALL = "1238417714", "1238417713"
IDS = (HOUSE, HALL)
# the hall's outline without its corner at the car park, where the entrance stands back; the corner
CUT = [(-149.6, -26.94), (-167.46, -31.02), (-178.62, -36.3), (-171.93, -48.22),
       (-167.21, -47.15), (-144.81, -36.96)]  # fmt: skip
CORNER = [(-170.71, -50.39), (-169.73, -50.84), (-166.61, -49.28)]
COLUMNS = [(-170.2, -49.9), (-167.1, -48.9)]


def build(m, p):
    all_, known = {b["id"]: b for b in p.d["buildings"]}, looks.table(Path(__file__).parents[1])
    if HOUSE in all_:
        house(m, p, all_[HOUSE], known[HOUSE])
    if HALL in all_:
        hall(m, p, all_, known[HALL])


def house(m, p, b, look):
    road = p.shape("road")
    row = looks.shaped({k: v for k, v in b.items() if k != "dormers"}, look, 1880)
    mats = looks.home_mats(row, look) | {"floor": looks.material("brick", "#8a4b3c")}
    home = houses.House(m, row, mats, p.z, lambda x, y: road.distance(Point(x, y)))
    with m.inferred(looks.guessed(row, look).__contains__):
        home.build(2)
    s, green = home.head, ("grass", "SW_foliage_hedge_4d6b3c", "#4d6b3c")
    porch = next(q for q in home.parts if q not in home.solids)
    t, half = home.groups[0]
    railing(m, home, porch, s, t, half - 0.1)
    lo, hi = home.extent[s]
    a, n = t + half + 0.4, 8
    way = 1 if s in "ne" else -1
    for k in range(n):
        c = a + (hi - a) * (k + 0.5) / n
        d = max(way * home.wall_line(home.owner(s, q, 1), s) for q in (c - 0.6, c, c + 0.6)) + 0.9
        x, y = home.sign(s) * c, way * d
        at = home.xy(*((x, y) if s in "sn" else (y, x)))
        m.box(at, home.u if s in "sn" else home.v, ((hi - a) / n / 2, 0.5), p.z(*at) - 0.2,
              p.z(*at) + 0.95 + 0.08 * (k % 3), green)  # fmt: skip


def railing(m, home, porch, s, t, half):
    """Along both ends of the steps that porches.steps lays before the porch."""
    away, iron = porches.OUT[s], looks.paint("#26282a", "metal")
    edge = {"s": porch.y0, "n": porch.y1, "w": porch.x0, "e": porch.x1}[s]
    edge -= sum(away) * 0.25  # the posts stand in from the roof's edge, and so does the floor
    floor = home.low + home.base
    for side in (-1, 1):
        c = home.sign(s) * t + side * (half - 0.05)
        spot = lambda d, c=c: home.xy(  # noqa: E731
            *((c, edge + away[1] * d) if s in "sn" else (edge + away[0] * d, c)))  # fmt: skip
        drop = floor - home.ground(*spot(0.9))
        n = max(1, min(9, math.ceil(drop / 0.19) - 1))
        long = 0.28 * n
        z = lambda d, drop=drop, long=long: floor - drop * d / (long + 0.14)  # noqa: E731
        for a, b in ((0, long), (long, 0)):  # seen from both sides
            w = Wall(m, spot(a), spot(b), {"iron": iron})
            for h in (0.12, 0.86):
                m.poly([w.at(0, z(a) + h), w.at(w.len, z(b) + h), w.at(w.len, z(b) + h + 0.05),
                        w.at(0, z(a) + h + 0.05)], iron)  # fmt: skip
        for k in range(2 * n + 1):
            d = 0.14 * k
            thick = 0.022 if k in (0, 2 * n) else 0.009
            m.box(spot(d), home.u, (thick, thick), z(d) - (0.2 if thick > 0.01 else 0),
                  z(d) + 0.9, iron)  # fmt: skip


def railing_at(m, p, a, b):
    """A grey rail beside the way to the hall's entrance."""
    long, grey = math.dist(a, b), looks.paint("#8d9294", "metal")
    u, n = ((b[0] - a[0]) / long, (b[1] - a[1]) / long), 4
    for k in range(n + 1):
        c = (a[0] + u[0] * long * k / n, a[1] + u[1] * long * k / n)
        m.box(c, u, (0.025, 0.025), p.z(*c) - 0.2, p.z(*c) + 0.95, grey)
    c = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    for h in (0.45, 0.9):
        m.box(c, u, (long / 2, 0.025), p.z(*c) + h, p.z(*c) + h + 0.05, grey, bottom=True)


def hall(m, p, all_, known):
    b = all_[HALL] | {"look": looks.of(all_[HALL], known)}
    (outline, top), low = b["body"][0], b["low"]
    b["body"] = [[CUT, top]]
    ground = Polygon(CUT)
    near = [(Polygon(q["body"][0][0]).buffer(0), q["body"][0][1])
            for k, q in all_.items() if k != HALL]  # fmt: skip
    near = [q for q in near if q[0].distance(ground) < 2]
    kit.block(m, p, b, known, b["look"], near, p.shape("road"), 2)
    way = fronts.sides.compass(known["front"])
    whole = Polygon(outline).buffer(0).exterior
    whole = list(whole.coords) if whole.is_ccw else list(whole.coords)[::-1]
    white, z = looks.paint("#eff0ee", "metal"), low + 3.05
    for s, e, name, *_ in fronts.Block(m, whole, low, top, known, {}, way).walls:
        if name != "back":
            w = Wall(m, s, e, {"white": white})
            w.slab(-0.34, w.len + 0.34, z, top + 0.12, 0.35, "white", under=True, back=-0.3)
    roof = [CUT[3], CORNER[0], CORNER[1], CORNER[2], CUT[4]]  # over the entrance
    m.poly([(*q, z + 0.05) for q in roof[::-1]], white)
    m.poly([(*q, top - 0.55) for q in roof], looks.paint("#2f3235"))
    paving, floor = looks.material("concrete", "#b5b1a8"), Polygon(roof)
    least = min(p.z(x, y) for x, y in roof)
    for k in range(3):  # the floor before the entrance and the steps down from it
        if k and low - 0.16 * k < least:
            break
        ring = list(floor.buffer(0.2 + 0.32 * k, join_style=2).exterior.coords)[:-1]
        m.prism(ring, least - 0.4, low - 0.16 * k + 0.01, paving)
    for x, y in COLUMNS:
        ring = [(x + 0.24 * math.cos(k * math.tau / 14), y + 0.24 * math.sin(k * math.tau / 14))
                for k in range(14)]  # fmt: skip
        m.prism(ring, p.z(x, y) - 0.3, z + 0.05, white)
    block = fronts.Block(m, [*CUT, CUT[0]], low, top, known, {}, way)
    s, e, *_ = max((q for q in block.walls if q[2] == "front"), key=lambda q: math.dist(q[0], q[1]))
    w = Wall(m, s, e, {"white": white})
    w.flat(w.len - 1.05, w.len, low, z, "white", 0.02)
    with m.inferred():
        railing_at(m, p, (-165.6, -48.6), (-161.6, -46.8))
    lo, hi = block.extent["back"]
    at, _, more = known["windows"]["back"]["1"][1]
    t = lo + (hi - lo) * at
    wall = max((q for q in block.walls if q[2] == "back" and q[3] <= t <= q[4]), key=lambda q: q[5])
    w = Wall(m, wall[0], wall[1], {"red": looks.paint("#8e2a34")})
    words, tall = "Urgent Care", 0.36
    wide = letters.word(words, tall)[1]
    s = t - wall[3] + more["w"] * 0.25 - wide / 2  # they end over the window's third quarter
    letters.write(w, words, tall, s, b["low"] + 3.75, "red", 0.05)
