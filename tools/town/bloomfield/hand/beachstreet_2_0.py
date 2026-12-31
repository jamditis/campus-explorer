"""The auction house at 20 Beach Street and the carport of 37 Monroe Place: the kit's buildings from
their looks (looks/2_0.json), with what a look cannot say. The auction house has a grey concrete
band under the eaves of its blank street side, white downpipes, black lamps, a white sign on the
ridge and a dark board at the south end. The words come from a photograph of January 2026
(Wikimedia Commons, Mapillary by alrekur), which shows them in part, and from the firm's name in
public listings. UNVERIFIED: the sizes, the places and the number of lamps and pipes, the letters'
shapes, the posts and the height of the carport."""

from pathlib import Path

import houses
import letters
import looks
from facade import Wall
from shapely.geometry import Point

AUCTION, CARPORT = "751425020", "1289161145"
IDS = {AUCTION, CARPORT}
BAND, WHITE = looks.paint("#a5a39c"), looks.paint("#eeede8")
DARK, INK = looks.paint("#4a2c33"), looks.paint("#3d4247")
NAME = "NYE & COMPANY"
ROOF = (338.6, 344.0, 34.6, 42.0)  # of the carport: east and north, from and to


def board(h, a, b, z0, z1, lines, mat, ink):
    """A sign with words on both faces, from a to b in the building's frame."""
    a, b = h.xy(*a), h.xy(*b)
    for p, q in ((a, b), (b, a)):
        w = Wall(h.m, p, q, {"ink": ink})
        for text, high, z in lines:
            letters.write(w, text, high, w.len / 2, z0 + z, "ink", 0.11)
    mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    way = ((b[0] - a[0]), (b[1] - a[1]))
    long = (way[0] ** 2 + way[1] ** 2) ** 0.5
    h.m.box(mid, (way[0] / long, way[1] / long), (long / 2, 0.09), z0, z1, mat, bottom=True)


def auction(h):
    main = h.solids[0]
    eave, x = h.low + main.low, main.x0
    w = Wall(h.m, h.xy(x, main.y1), h.xy(x, main.y0), {"band": BAND, "pipe": WHITE, "lamp": INK})
    w.slab(0, w.len, eave - 1.35, eave - 0.12, 0.05, "band")
    for k in range(6):
        s = w.len * (k + 0.5) / 6
        w.slab(s - 0.05, s + 0.05, h.low + 0.1, eave - 0.1, 0.14, "pipe")
        if k:
            c = w.len * k / 6
            w.slab(c - 0.09, c + 0.09, eave - 0.85, eave - 0.5, 0.2, "lamp")
    ridge, mid = h.low + main.top(), (main.x0 + main.x1) / 2
    lines = ((NAME, 0.62, 0.72), ("AUCTIONEERS", 0.36, 0.2))
    board(h, (mid, 16.0), (mid, 24.5), ridge - 0.1, ridge + 1.5, lines, WHITE, INK)
    south = h.solids[1]
    top = h.low + south.top()
    board(h, (6.0, 0.7), (12.0, 0.7), top - 0.1, top + 1.0, ((NAME, 0.4, 0.38),), DARK, WHITE)


def carport(h, p):
    x0, x1, y0, y1 = ROOF
    mid, half = ((x0 + x1) / 2, (y0 + y1) / 2), ((x1 - x0) / 2, (y1 - y0) / 2)
    top = max(p.z(x, y) for x in (x0, x1) for y in (y0, y1)) + 2.6
    h.m.box(mid, (1, 0), half, top - 0.18, top, WHITE, bottom=True)
    for x in (x0 + 0.2, x1 - 0.2):
        for y in (y0 + 0.3, mid[1], y1 - 0.3):
            h.m.box((x, y), (1, 0), (0.05, 0.05), p.z(x, y) - 0.1, top - 0.18, WHITE)


def build(m, p):
    table, road = looks.table(Path(__file__).parents[1]), p.shape("road")
    for b in p.d["buildings"]:
        if b["id"] not in IDS:
            continue
        me, known = b["id"], table[b["id"]]
        b = looks.shaped(b, known)
        h = houses.House(
            m, b, looks.home_mats(b, known), p.z, lambda x, y: road.distance(Point(x, y))
        )
        with m.inferred(looks.guessed(b, known).__contains__):
            h.build(p.own.detail(Point(b["at"])))
        with m.inferred():
            if me == AUCTION:
                auction(h)
            else:
                carport(h, p)
        if h.doorway:
            p.homes.append((me, *h.doorway))
        p.fronts += h.fronts
