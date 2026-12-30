"""Four houses of Hickory Street: the kit's houses from their looks (looks/3_-2.json), with what
was seen in the street (view of 2018) and a look cannot say: cone evergreens (CONES), round bushes
(ROUND), the windows of a basement (CELLAR) and a flag by a door (FLAGS). UNVERIFIED: the number,
sizes and exact places of all of it, and which flag it is."""

from pathlib import Path

import garden
import houses
import looks
import sides
from facade import Wall
from shapely.geometry import Point

# along the front (a share), metres before its wall, radius, height
CONES = {
    "s533_-262": [(0.04, 1.1, 0.55, 2.3), (0.83, 1.2, 0.5, 2.0), (0.97, 1.1, 0.55, 2.4)],
    "1202455479": [(k, 0.9, 0.36, 1.15) for k in (0.08, 0.27, 0.52, 0.66, 0.93)],
}
ROUND = {"s526_-214": [(0.52, 0.9, 0.5, 0.85), (0.71, 0.95, 0.55, 0.95), (0.91, 0.9, 0.5, 0.85)]}
CELLAR = {"s526_-214": {"front": (0.61, 0.81), "right": (0.2, 0.5, 0.8), "left": (0.2, 0.5, 0.8)}}
FLAGS = {"s540_-277": (0.88, 2.5)}
IDS = {*CONES, *ROUND, *FLAGS}
STRIPES = looks.paint("#a8343a", "metal"), looks.paint("#eceae6", "metal")
BLUE, STAFF = looks.paint("#2c3a5e", "metal"), looks.paint("#eceae4")
GREEN = looks.paint("#40583a")


def wall_of(h, name):
    """A side of the house's main part as one wall."""
    a, b = h.main.side(h.side_named(name))
    return Wall(h.m, h.xy(*a), h.xy(*b), h.mats)


def flag(m, w, at, high):
    """On a short staff that stands out level from the wall."""
    spot = lambda out: w.at(w.len * at, 0, out)[:2]  # noqa: E731
    (ax, ay), (bx, by) = spot(0), spot(1)
    n = (bx - ax, by - ay)
    top = w.at(0, high, 0)[2]
    m.box(spot(0.6), n, (0.6, 0.012), top, top + 0.025, STAFF, bottom=True)
    for k in range(7):
        z = top - 0.08 * (k + 1)
        m.box(spot(0.7), n, (0.45, 0.006), z, z + 0.08, STRIPES[k % 2], bottom=True)
    m.box(spot(0.45), n, (0.2, 0.01), top - 0.32, top, BLUE, bottom=True)


def build(m, p):
    table, road = looks.table(Path(__file__).parents[1]), p.shape("road")
    for b in p.d["buildings"]:
        if b["id"] not in IDS:
            continue
        me, known = b["id"], table[b["id"]]
        b = looks.shaped(b, known)
        h = houses.House(m, b, looks.home_mats(b, known), p.z,
                         lambda x, y: road.distance(Point(x, y)))  # fmt: skip
        with m.inferred(looks.guessed(b, known).__contains__):
            h.build(p.own.detail(Point(b["at"])))
        with m.inferred():
            w = wall_of(h, "front")
            for at, out, r, high in CONES.get(me, []):
                q = w.at(w.len * at, 0, out)[:2]
                garden.cypress(m, q, p.z(*q) - 0.05, r, high, GREEN)
            for at, out, r, high in ROUND.get(me, []):
                q = w.at(w.len * at, 0, out)[:2]
                garden.bush(m, q, p.z(*q) - 0.05, r, high)
            if me in FLAGS:
                at, high = FLAGS[me]
                flag(m, w, at, h.low + h.base + high)
            for name, row in CELLAR.get(me, {}).items():
                w = wall_of(h, name)
                for at in row:
                    sides.flat_window(w, w.len * at, h.low + h.base - 0.6, 0.75, 0.42, h.look)
        if h.doorway:
            p.homes.append((me, *h.doorway))
        p.fronts += h.fronts
