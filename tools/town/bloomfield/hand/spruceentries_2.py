"""Parts of three houses of Spruce Street, which a look cannot say: in the closed porch of
s458_440 dark narrow sidelights beside a white door with a half-round light, a small yellow gable
over it in the pent roof, white sloping cellar doors right of the steps; in the entry of s457_450 a
black door with a half-round light, pale panels and a broad black frame; the white corner boards of
s460_464. The houses are the kit's own, from their looks (looks/2_2.json). Seen in the street,
October 2026. UNVERIFIED: the sizes."""

import json
import math
from pathlib import Path

import houses
import looks
import porches
from facade import Wall
from greenkit import GLASS
from shapely.geometry import Point

IDS = {"s458_440", "s457_450", "s460_464"}
WHITE, BLACK, PALE = (looks.paint(c) for c in ("#efeee8", "#26241f", "#cfccc2"))


def front(h):
    """The front wall of the closed porch, and where its door has its middle."""
    c = h.closed[0]
    if h.head == "e":  # the frame of this house is turned: its x runs to the street
        ends = (c.x1 - 0.25, c.y0 + 0.25), (c.x1 - 0.25, c.y1 - 0.25)
    else:
        ends = (c.x0 + 0.25, c.y1 - 0.25), (c.x0 + 0.25, c.y0 + 0.25)
    begin = h.sign(h.head) * ends[0][1]
    mats = h.mats | {"glass": GLASS, "white": WHITE, "black": BLACK, "pale": PALE}
    return Wall(h.m, h.xy(*ends[0]), h.xy(*ends[1]), mats), h.groups[0][0] - begin


def door(w, s, z, leaf, panel, frame, wide):
    """A leaf with a half-round light over four panels, over the kit's own door."""
    for a, b in ((s - 0.49 - wide, s - 0.49), (s + 0.49, s + 0.49 + wide)):
        w.slab(a, b, z, z + 2.1 + wide, 0.09, frame)
    w.slab(s - 0.49, s + 0.49, z + 2.1, z + 2.1 + wide, 0.09, frame)
    w.slab(s - 0.52, s + 0.52, z, z + 2.13, 0.05, leaf)
    arc = [math.pi * k / 10 for k in range(11)]
    light = [w.at(s + 0.32 * math.cos(t), z + 1.5 + 0.32 * math.sin(t), 0.06) for t in arc]
    w.m.poly(light, w.mats["glass"])
    for a in (s - 0.36, s + 0.06):
        for low, high in ((0.2, 0.7), (0.82, 1.38)):
            w.flat(a, a + 0.3, z + low, z + high, panel, 0.06)


def yellow(h):
    w, s = front(h)
    z = h.low + h.base
    door(w, s, z, "white", "trim", "trim", 0.08)
    for a in (s - 0.88, s + 0.6):
        w.slab(a, a + 0.28, z + 0.1, z + 2.1, 0.05, "trim")
        w.flat(a + 0.05, a + 0.23, z + 0.35, z + 2.0, "glass", 0.06)
    # the gable: its ridge runs back level until the pent roof meets it
    eaves, half, high, out = h.low + h.base + 2.75, 0.95, 0.5, 0.3
    at, back = w.at, 0.25 - high / porches.ROOFS["shed"]
    left, right = at(s - half, eaves, out), at(s + half, eaves, out)
    top, far = at(s, eaves + high, out), at(s, eaves + high, back)
    w.m.poly([left, right, top], w.mats["wall"])
    w.m.poly([right, at(s + half, eaves, 0.25), far, top], w.mats["roof"])
    w.m.poly([at(s - half, eaves, 0.25), left, top, far], w.mats["roof"])
    for e in (-half, half):  # a white board along each edge
        foot = [at(s + e, eaves, out + 0.01), at(s, eaves + high, out + 0.01)]
        rise = [at(s, eaves + high - 0.12, out + 0.01), at(s + e * 0.76, eaves, out + 0.01)]
        w.m.poly((foot + rise)[:: 1 if e > 0 else -1], w.mats["trim"])
    cellar(w, h, s + 1.05, s + 2.45)


def cellar(w, h, a, b, out=1.3):
    """Two white leaves that slope from the wall down to a low frame."""
    at, put, white = w.at, w.m.poly, w.mats["white"]
    ground = h.ground(*at((a + b) / 2, 0, out)[:2])
    foot, low, high = ground - 0.3, ground + 0.16, ground + 0.62
    put([at(a, foot, out), at(b, foot, out), at(b, low, out), at(a, low, out)], white)
    put([at(a, foot, 0), at(a, foot, out), at(a, low, out), at(a, high, 0)], white)
    put([at(b, foot, out), at(b, foot, 0), at(b, high, 0), at(b, low, out)], white)
    put([at(a, low, out), at(b, low, out), at(b, high, 0), at(a, high, 0)], white)
    c = (a + b) / 2
    gap = [at(c - 0.012, low + 0.01, out), at(c + 0.012, low + 0.01, out)]
    gap += [at(c + 0.012, high + 0.01, 0), at(c - 0.012, high + 0.01, 0)]
    put(gap, w.mats["black"])


def white(h):
    w, s = front(h)
    door(w, s, h.low + h.base, "black", "pale", "black", 0.16)


def boards(h):
    """White boards at the outer corners of the L, from the foundation to the eaves."""
    for x, y, top in ((0.3, 9.2, 6.2), (0.3, 4.3, 6.2), (3.8, 0.3, 6.2)):
        c, z = h.xy(x, y), h.low + h.base
        h.m.box(c, h.u, (0.08, 0.08), z, h.low + top - 0.1, h.mats["trim"], bottom=True)


def build(m, p):
    place = Path(__file__).parents[1]
    table, road = looks.table(place), p.shape("road")
    years = json.loads((place / "years.json").read_text())
    for b in p.d["buildings"]:
        if b["id"] not in IDS:
            continue
        me, known = b["id"], table[b["id"]]
        b = looks.shaped(b, known, years.get(me))
        h = houses.House(
            m, b, looks.home_mats(b, known), p.z, lambda x, y: road.distance(Point(x, y))
        )
        with m.inferred(looks.guessed(b, known).__contains__):
            h.build(p.own.detail(Point(b["at"])))
        with m.inferred():
            {"s458_440": yellow, "s457_450": white, "s460_464": boards}[me](h)
        if h.doorway:
            p.homes.append((me, *h.doorway))
        p.fronts += h.fronts
