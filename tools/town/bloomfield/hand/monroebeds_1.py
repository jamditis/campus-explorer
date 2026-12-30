"""What stands before six houses of Monroe Place and Beach Street, and a look cannot say: clipped
bushes, a cone, a weeping bush, flowers at a porch, two beds of ivy, lattice under a porch; and
before the apartment house two hedges, a sign board, the walk and the steps to its door. The houses
of IDS are the kit's own, from their looks (looks/1_0.json). Seen in the street, October 2026 (Beach
Street in a view of 2025). UNVERIFIED: the sizes, how many there are and their exact places, and the
walk and steps of the apartment house."""

import json
from pathlib import Path
from types import SimpleNamespace

import build as town
import garden
import houseparts
import houses
import looks
from facade import Wall
from shapely.geometry import LineString, Point, Polygon

IDS = {"1202455755", "1289161146", "1289161148", "1289161151", "1289161154", "1289161164"}
FLATS = "1202455756"
FRAME = ((262.59, 24.14), (0.9966, -0.0827))  # of FLATS: its left front corner, along its front
# places are x, y in the building's own frame (`at`, `turn` of the plan)
BUSHES = {  # at, radius, height
    "1202455755": [((x, -0.9), 0.5, 0.85) for x in (1.3, 2.9, 9.6, 11.2)],
    "1289161151": [((3.0, -1.7), 0.95, 1.7), ((3.0, -1.7), 1.25, 1.1)],  # the weeping one
}
CONES = {"1289161154": [((12.4, 1.2), 0.6, 2.9)]}
FLOWERS = {"1289161148": [(8.8 + 0.16 * k, -0.3 - 0.22 * (k % 3)) for k in range(34)]}
BEDS = {"1289161164": [((x, 22.4), (x, 33.0), 3.2, 0.09) for x in (2.9, 8.8)]}  # of ivy
HEDGES = {FLATS: [((0.3, -1.3), (11.8, -1.3), 0.7, 0.9), ((20.4, -1.3), (31.8, -1.3), 0.7, 0.9)]}
SIGN = (13.6, -0.6)
BLOOM = [("leaf", "flower_b5484a", "#b5484a"), garden.BODY]
DARK = looks.paint("#3a3936")
LATTICE = [
    ((0.98, 2.5), (0.98, 0.23)),
    ((0.98, 0.23), (10.87, 0.23)),
    ((10.87, 0.23), (10.87, 8.27)),
]
WHITE, POST = looks.paint("#e9e7df"), looks.paint("#3a3b3a")


def build(m, p):
    here = {b["id"]: b for b in p.d["buildings"]}
    place = Path(__file__).parents[1]
    table, road = looks.table(place), p.shape("road")
    years = json.loads((place / "years.json").read_text())
    for key in sorted(IDS & here.keys()):
        house(m, p, here[key], table[key], years.get(key), road)
    with m.inferred():
        for key in sorted((BUSHES | CONES | FLOWERS | BEDS | HEDGES).keys() & here.keys()):
            stand(m, p, key, here[key])


def house(m, p, b, known, year, road):
    """The kit's house as its look says it."""
    b = looks.shaped(b, known, year)
    h = houses.House(m, b, looks.home_mats(b, known), p.z, lambda x, y: road.distance(Point(x, y)))
    with m.inferred(looks.guessed(b, known).__contains__):
        h.build(p.own.detail(Point(b["at"])))
    if b["id"] == "1289161146":
        with m.inferred():
            lattice(h)
    if h.doorway:
        p.homes.append((b["id"], *h.doorway))
    p.fronts += h.fronts


def lattice(h):
    """White laths before the dark under the porch, on its front and its two ends."""
    top = h.low + h.base - 0.12
    flat = SimpleNamespace(m=h.m, at=lambda x, y: (x, y))
    for a, b in LATTICE:
        a, b = h.xy(*a), h.xy(*b)
        foot = min(h.ground(*a), h.ground(*b)) - 0.05
        w = Wall(h.m, a, b, {"dark": DARK})
        w.flat(0, w.len, foot, top, "dark")
        houseparts.lattice(flat, a, b, foot, top, h.mats["trim"])


def stand(m, p, key, b):
    ground = p.z
    (ox, oy), (ux, uy) = FRAME if key == FLATS else (b["at"], b["turn"])

    def spot(q):
        return ox + ux * q[0] - uy * q[1], oy + uy * q[0] + ux * q[1]

    for q, r, high in BUSHES.get(key, ()):
        garden.bush(m, spot(q), ground(*spot(q)), r, high)
    for q, r, high in CONES.get(key, ()):
        garden.cypress(m, spot(q), ground(*spot(q)), r, high, garden.BODY)
    garden.flowers(m, [spot(q) for q in FLOWERS.get(key, ())], ground, BLOOM, 0.16)
    for (x, y0), (_, y1), wide, high in BEDS.get(key, ()):
        ring = [
            spot(q)
            for q in (
                (x - wide / 2, y0),
                (x + wide / 2, y0),
                (x + wide / 2, y1),
                (x - wide / 2, y1),
            )
        ]
        town.lay(
            m,
            Polygon(ring).segmentize(1.0),
            garden.BODY,
            lambda x, y, up=high: ground(x, y) + up,
            p.up,
        )
    for a, c, wide, high in HEDGES.get(key, ()):
        garden.hedge(m, spot(a), spot(c), ground, wide, high)
    if key == FLATS:
        floor, stone = b["low"] + 0.95, looks.paint("#c2baa7")
        for k in range(6):  # a landing and five steps up to the glazed doors
            deep = 1.3 + 0.3 * k
            m.box(
                spot((16.34, 9.02 - deep / 2)),
                (ux, uy),
                (1.15, deep / 2),
                b["low"] - 0.3,
                floor - 0.158 * k,
                stone,
            )
        way = LineString([spot((16.34, 6.3)), spot((16.34, -3.0))]).buffer(0.9, cap_style="flat")
        way = way.difference(p.shape("pave").union(p.shape("road"))).segmentize(0.8)
        for g in getattr(way, "geoms", [way]):
            town.lay(m, g, town.GROUND["pave"], lambda x, y: ground(x, y) + 0.03, p.up)
        z = ground(*spot(SIGN))
        for x in (-0.75, 0.75):
            m.box(spot((SIGN[0] + x, SIGN[1])), (ux, uy), (0.05, 0.05), z - 0.2, z + 1.5, POST)
        m.box(spot(SIGN), (ux, uy), (0.7, 0.03), z + 0.7, z + 1.45, WHITE, bottom=True)
