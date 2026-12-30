"""What stands before ten buildings of Park Place, Monroe Place, Elm Street and Church Street
East and a look cannot say: clipped bushes, cones and hedges, a flagpole, a flower box, a big shrub
in its autumn colours; on one apartment house the pale diamond in the raised parapet. The seven
houses of IDS are the kit's own, from their looks (looks/0_0.json, 1_1.json). Seen in the street, October 2026 (Church Street East in views of 2013 and 2018).
UNVERIFIED: the sizes, how many bushes, and how far they stand from the walls."""

import json
import math
from pathlib import Path

import garden
import houses
import looks
from facade import Wall
from shapely.geometry import Point

IDS = {
    "s310_229", "s283_207", "s265_211", "s209_287", "s248_305", "1202455754", "1289161159",
}  # fmt: skip

FLATS = "1289132257"
FRONT = ((89.65, 18.7), (87.61, -3.87))  # of FLATS, from its left end
# building -> the middle of its front, the way it looks
AT = {
    "s310_229": ((304.42, 229.07), (-0.984, 0.176)),
    "s283_207": ((282.61, 213.83), (-0.061, 0.998)),
    "s265_211": ((264.98, 219.06), (0.036, 0.999)),
    "s201_221": ((208.39, 219.94), (0.988, 0.152)),
    "s209_287": ((213.52, 286.87), (0.998, -0.059)),
    "s248_305": ((243.12, 304.31), (-0.996, -0.091)),
    "1202455754": ((151.4, 42.54), (-0.093, -0.996)),
    "1289132258": ((127.39, 15.07), (0.09, 0.996)),
    "1289161159": ((111.75, 90.86), (-0.996, 0.089)),
}
# (metres to the right of the front's middle, seen from the street; metres before it), radius, height
BUSHES = {
    "s310_229": [((-5.6, 1.2), 0.6, 0.9), ((-3.6, 1.2), 0.7, 1.1), ((-1.7, 1.2), 0.6, 0.9),
                 ((2.6, 1.2), 0.65, 1.0), ((4.4, 1.2), 0.6, 0.9)],
    "s265_211": [((-2.6, 2.4), 1.1, 1.6)],
    "s201_221": [((-0.9, 3.0), 1.3, 2.2), ((4.4, 3.0), 1.3, 2.2)],
    "1202455754": [((x, 1.1), 0.5, 0.85) for x in (-4.7, -3.3, 3.3, 4.7)],
}  # fmt: skip
CONES = {
    "s209_287": [((-4.5, 1.2), 0.6, 2.9), ((-1.2, 1.2), 0.6, 2.9)],
    "1289132258": [((-2.0, 1.1), 0.55, 2.3), ((2.0, 1.1), 0.55, 2.3)],
}
HEDGES = {  # from, to, metres before the wall, height
    "s283_207": [(-4.5, -1.4, 0.9, 0.75), (1.4, 4.5, 0.9, 0.75)],
    "s209_287": [(-0.4, 5.0, 1.2, 0.8)],
}
AUTUMN = ("grass", "SW_foliage_hedge_autumn", "#a97a3c")
WHITE, PALE = looks.paint("#eeeeea", "metal"), looks.paint("#cbc2ae")


def spot(key, right, out):
    (x, y), (nx, ny) = AT[key]
    return x - ny * right + nx * out, y + nx * right + ny * out


def pole(m, at, z, high):
    """A slender white pole with a ball at its top, without its flag."""
    for r, z0, z1 in ((0.045, -0.2, high), (0.09, high, high + 0.16)):
        ring = [(at[0] + r * math.cos(math.tau * k / 8), at[1] + r * math.sin(math.tau * k / 8))
                for k in range(8)]  # fmt: skip
        m.prism(ring, z + z0, z + z1, WHITE)


def flowers(m, key, low):
    """The box under the wide window of the cottage."""
    (_, _), (nx, ny) = AT[key]
    along, sill = (-ny, nx), low + 1.3
    m.box(spot(key, 3.15, 0.0), along, (1.5, 0.22), sill - 0.3, sill - 0.05,
          looks.paint("#4a3b31"), bottom=True)  # fmt: skip
    for k in range(9):
        mat = ("leaf", "flower_b5484a", "#b5484a") if k % 3 == 1 else garden.BODY
        garden.bush(m, spot(key, 1.85 + 0.325 * k, 0.05), sill - 0.12, 0.18, 0.28, mat)


def diamond(m, top):
    w = Wall(m, *FRONT, {})
    s, z = w.len * 0.475, top - 0.6
    m.poly([w.at(s + i, z + j, 0.05) for i, j in ((0, -0.4), (0.4, 0), (0, 0.4), (-0.4, 0))],
           PALE)  # fmt: skip


def house(m, p, b, known, year, road):
    """The kit's house as its look says it."""
    b = looks.shaped(b, known, year)
    h = houses.House(
        m, b, looks.home_mats(b, known), p.z, lambda x, y: road.distance(Point(x, y))
    )
    with m.inferred(looks.guessed(b, known).__contains__):
        h.build(p.own.detail(Point(b["at"])))
    if h.doorway:
        p.homes.append((b["id"], *h.doorway))
    p.fronts += h.fronts


def build(m, p):
    here = {b["id"]: b for b in p.d["buildings"]}
    place = Path(__file__).parents[1]
    table, road = looks.table(place), p.shape("road")
    years = json.loads((place / "years.json").read_text())
    for key in sorted(IDS & here.keys()):
        house(m, p, here[key], table[key], years.get(key), road)
    with m.inferred():
        for key in sorted(AT.keys() & here.keys()):
            for q, r, high in BUSHES.get(key, ()):
                at = spot(key, *q)
                garden.bush(m, at, p.z(*at) - 0.05, r, high)
            for q, r, high in CONES.get(key, ()):
                at = spot(key, *q)
                garden.cypress(m, at, p.z(*at), r, high, garden.HEDGE)
            for a, b, out, high in HEDGES.get(key, ()):
                garden.hedge(m, spot(key, a, out), spot(key, b, out), p.z, 0.7, high)
        if "s310_229" in here:
            at = spot("s310_229", -3.0, 6.0)
            pole(m, at, p.z(*at), 6.5)
        if "s248_305" in here:
            flowers(m, "s248_305", here["s248_305"]["low"])
        if "1289161159" in here:
            for q, r, high in (((3.4, 14.0), 1.5, 2.7), ((5.2, 14.4), 1.3, 2.2),
                               ((1.9, 14.5), 1.1, 1.8)):  # fmt: skip
                at = spot("1289161159", *q)
                garden.bush(m, at, p.z(*at) - 0.1, r, high, AUTUMN)
        if FLATS in here:
            diamond(m, here[FLATS]["body"][0][1])
