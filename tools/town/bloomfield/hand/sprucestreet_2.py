"""What stands before houses of Spruce Street and Monroe Place and their looks (looks/2_-1.json)
cannot say: two clipped yellow-green bushes in white pots (POTS), a flag at a porch (FLAG), two
green garden chairs (CHAIRS), a red Japanese maple where the scan has a small tree (MAPLE), and
maples among the scan's trees (MAPLES), and the big spruce before 1289150673 (SPRUCE) in place of
the broadleaf tree that the plan has there (BROADLEAF). The garage door of 1289150672 (GARAGE) goes
down to the ground here: the kit ends it at the height of the house's foundation. The three houses of IDS are the kit's own,
from their looks. Seen in the street in October 2026 and in views of 2025. UNVERIFIED: the sizes,
how far they stand from the walls, which of the scan's trees are the maples, and the size and the
place of the spruce (13 m high, 2.1 m in radius)."""

import json
import math
from pathlib import Path

import garden
import houses
import looks
from shapely.geometry import Point

POTS, FLAG, CHAIRS = "1289150681", "1289150676", "1289150674"
IDS = {POTS, FLAG, CHAIRS}
# building -> the middle of its front wall, the way it looks
AT = {
    POTS: ((419.63, -5.1), (-0.996, 0.086)),
    FLAG: ((416.95, -61.8), (-0.998, 0.063)),
    CHAIRS: ((414.33, -83.26), (-0.997, 0.078)),
}
MAPLE, BESIDE = (385.1, -13.9), "1289132272"
MAPLES = ((350.8, -2.7), (325.6, -0.2), (384.9, -37.4))
SPRUCE, BROADLEAF, BEHIND = (410.4, -98.2), (412.0, -98.2), "1289150673"
# the foot of its middle, the way along the wall, half its width, the top of the foundation
GARAGE = "1289150672"
DRIVE = ((409.4603, -120.9405), (0.10122, 0.99486), 1.15, 39.12)
NEEDLES = looks.paint("#4a6350")
WHITE, CHAIR = looks.paint("#eceae4"), looks.paint("#5b8a5f", "wood")
LIME = ("leaf", "flower_8f9d45", "#8f9d45")
MAROON = ("leaf", "flower_74302e", "#74302e")
BARK = looks.paint("#5a4a3f", "wood")
STRIPES = looks.paint("#a8343a", "metal"), looks.paint("#eceae6", "metal")
BLUE = looks.paint("#2c3a5e", "metal")


def spot(key, right, out):
    """A place so many metres right of the front's middle, seen from the street, and before it."""
    (x, y), (nx, ny) = AT[key]
    return x - ny * right + nx * out, y + nx * right + ny * out


def garage(m, p):
    """The lowest panels of the door, before the foundation, with the boards at its sides."""
    at, along, half, top = DRIVE
    foot = p.z(*at) - 0.1
    m.box(at, along, (half, 0.02), foot, top, looks.paint("#efeee9", "metal"))
    for z in (top, top - 0.41):
        m.box(at, along, (half, 0.03), z - 0.012, z + 0.012, looks.paint("#26282a", "metal"))
    for side in (-half - 0.055, half + 0.055):
        c = (at[0] + along[0] * side, at[1] + along[1] * side)
        m.box(c, along, (0.055, 0.035), foot, top, WHITE)


def ring(at, r, n=10):
    return [(at[0] + r * math.cos(math.tau * k / n), at[1] + r * math.sin(math.tau * k / n))
            for k in range(n)]  # fmt: skip


def chair(m, right, z):
    n = AT[CHAIRS][1]
    along = (-n[1], n[0])
    c = spot(CHAIRS, right, 1.2)
    m.box(c, along, (0.28, 0.26), z + 0.36, z + 0.41, CHAIR, bottom=True)
    m.box(spot(CHAIRS, right, 0.95), along, (0.28, 0.025), z + 0.36, z + 1.0, CHAIR)
    for side in (-0.32, 0.32):
        m.box(spot(CHAIRS, right + side, 1.2), along, (0.06, 0.32), z + 0.58, z + 0.62, CHAIR,
              bottom=True)  # fmt: skip
        for out in (0.95, 1.46):
            m.box(spot(CHAIRS, right + side, out), along, (0.03, 0.03), z - 0.1, z + 0.58, CHAIR)


def flag(m, low):
    """On a short staff that stands out from the post of the porch."""
    n = AT[FLAG][1]
    right, out, top = 0.9, 2.3, low + 3.0
    m.box(spot(FLAG, right, out + 0.6), n, (0.6, 0.012), top, top + 0.025, WHITE, bottom=True)
    for k in range(7):
        z = top - 0.08 * (k + 1)
        m.box(spot(FLAG, right, out + 0.7), n, (0.45, 0.006), z, z + 0.08, STRIPES[k % 2],
              bottom=True)  # fmt: skip
    m.box(spot(FLAG, right, out + 0.45), n, (0.2, 0.01), top - 0.32, top, BLUE, bottom=True)


def house(m, p, b, known, year, road):
    """The kit's house as its look says it."""
    b = looks.shaped(b, known, year)
    h = houses.House(m, b, looks.home_mats(b, known), p.z, lambda x, y: road.distance(Point(x, y)))
    with m.inferred(looks.guessed(b, known).__contains__):
        h.build(p.own.detail(Point(b["at"])))
    if h.doorway:
        p.homes.append((b["id"], *h.doorway))
    p.fronts += h.fronts


def maple(m, z):
    m.prism(ring(MAPLE, 0.09, 6), z - 0.2, z + 1.3, BARK)
    for k in range(9):  # small crowns, one beside the other and one over the other
        a, out, r = 2.4 * k, 1.15 * math.sqrt(k / 8), 0.95 - 0.03 * k
        x, y, up, high = out * math.cos(a), out * math.sin(a), 1.5 - 0.07 * k, 1.25
        garden.bush(m, (MAPLE[0] + x, MAPLE[1] + y), z + up, r, high, MAROON)


def build(m, p):
    here = {b["id"]: b for b in p.d["buildings"]}
    place = Path(__file__).parents[1]
    table, road = looks.table(place), p.shape("road")
    years = json.loads((place / "years.json").read_text())
    for key in sorted(IDS & here.keys()):
        house(m, p, here[key], table[key], years.get(key), road)
    p.d["trees"] = [t for t in p.d["trees"] if math.dist(t[:2], MAPLE) > 1.0]
    if BEHIND in here:
        p.d["trees"] = [t for t in p.d["trees"] if math.dist(t[:2], BROADLEAF) > 1.0]
    for t in p.d["trees"] if "RedMaple" in p.d["kinds"] else ():
        if any(math.dist(t[:2], q) < 1.0 for q in MAPLES):
            t[4] = p.d["kinds"].index("RedMaple")
    with m.inferred():
        if BESIDE in here:
            maple(m, p.z(*MAPLE))
        if BEHIND in here:
            garden.cypress(m, SPRUCE, p.z(*SPRUCE) - 0.05, 2.1, 13.0, NEEDLES)
        if GARAGE in here:
            garage(m, p)
        if POTS in here:
            for right in (-3.05, -0.75):
                at = spot(POTS, right, 0.55)
                z = p.z(*at)
                m.prism(ring(at, 0.24), z - 0.1, z + 0.42, WHITE)
                garden.bush(m, at, z + 0.36, 0.34, 0.6, LIME)
        if FLAG in here:
            flag(m, here[FLAG]["low"])
        if CHAIRS in here:
            for right in (1.0, 2.1):
                chair(m, right, p.z(*spot(CHAIRS, right, 1.2)))
