"""Small things at houses of Spruce Street and Belleville Avenue that a look cannot say: a big yew
at each side of a front (YEWS), a very big conifer (CONIFER) and a maple (MAPLE) where the scan has
trees, skylights (s422_472, s454_384), shutters in gables, a hood and the walk of s418_395, brick
pillars (s418_404), a pale chimney (s420_459), a side door (s418_440), air-conditioners in the side
windows of s454_384. The houses are the kit's own, from their looks (looks/2_2.json). Seen in the
street in views of 2024 to 2026. UNVERIFIED: the sizes, the exact places, how many skylights and
air-conditioners, and which kinds of evergreen."""

import math
from pathlib import Path

import garden
import houses
import looks
import porches
from facade import Wall
from greenkit import GLASS
from shapely.geometry import Point

YEWS = [(350.3, 332.3, 1.2, 3.2), (340.4, 332.9, 1.6, 3.8)]  # east, north, radius, height
CONIFER, MAPLE = (426.2, 448.5), (435.0, 470.1)
GREY, WHITE = looks.paint("#5b5e61"), looks.paint("#dcdcd6")


def trees(p):
    """The scan's trees at these places: the yews' go, the others get their kind."""
    kinds, all_ = p.d["kinds"], p.d["trees"]
    near = lambda t, q: math.dist(t[:2], q[:2]) < 1.5  # noqa: E731
    all_[:] = [t for t in all_ if not any(near(t, q) for q in YEWS)]
    for spot, kind in ((CONIFER, "NorwaySpruce"), (MAPLE, "RedMaple")):
        for t in all_ if kind in kinds else ():
            if near(t, spot):
                t[4] = kinds.index(kind)


def shutters(h):
    """Beside the one window in the front gable, where the kit hangs none."""
    lo, hi = h.extent[h.head]
    at, _, more = h.look["windows"]["front"]["attic"][0]
    a, b = h.main.side(h.head)
    w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats)
    c, half = lo + (hi - lo) * at - h.line(h.main, h.head)[0], more["w"] / 2 + 0.12
    z = h.low + h.main.low + 0.4
    for s in (c - half - 0.32, c + half):
        w.slab(s, s + 0.32, z, z + more["h"], 0.06, "shutter")
    return w, c, z + more["h"]


def hooded(h):
    """s418_395: a small shingled hood over the gable's window; the walk goes to the stairs, which
    lie left of the door."""
    w, c, z = shutters(h)
    porches.house_roof(w, c - 0.9, c + 0.9, 0.4, z + 0.25, "shed", 0.3)
    if h.doorway:
        a, b = h.doorway[:2]
        h.doorway = [a, b, (a[0] + (b[0] - a[0]) * 0.33, a[1] + (b[1] - a[1]) * 0.33)]


def painted_stack(h):
    """s420_459: shutters in the gable and one thick grey-white chimney on the northern slope."""
    shutters(h)
    mat = looks.material("stucco", "#c4c1b8")
    h.m.box(h.xy(6.0, 3.2), h.u, (0.5, 0.45), h.low + 7.6, h.low + 9.9, mat)


def side_door(h):
    """s418_440: a second red door at the ground in the northern wall."""
    s = h.side_named("right")
    lo, hi = h.extent[s]
    t = lo + (hi - lo) * 0.38
    p = h.owner(s, t, 1)
    a, b = p.side(s)
    w, c = Wall(h.m, h.xy(*a), h.xy(*b), h.mats), t - h.line(p, s)[0]
    z = h.ground(*w.at(c, 0)[:2])
    w.slab(c - 0.55, c + 0.55, z - 0.1, z + 2.15, 0.05, "trim")
    w.slab(c - 0.45, c + 0.45, z, z + 2.05, 0.08, "door")


def pillars(h):
    """s418_404: the posts beside the steps are of brick up to the roof."""
    q = next(p for p in h.parts if p not in h.solids)  # the porch; the front looks along -x
    mat, foot = h.mats["pier"], h.low + h.base
    for y in (q.y0 + 0.37, -(h.groups[0][0] - porches.FREE)):
        h.m.box(h.xy(q.x0 + 0.37, y), h.u, (0.265, 0.265), foot, h.low + q.low - 0.1, mat)


def skylights(h):
    """Two on the southern slope of s422_472."""
    for x in (6.2, 11.2):
        for grow, up, mat in ((0.07, 0.07, GREY), (0.0, 0.1, GLASS)):
            a, b, c, d = x - 0.4 - grow, x + 0.4 + grow, 1.6 - grow, 2.6 + grow
            ring = [(a, c), (b, c), (b, d), (a, d)]
            h.m.poly([(*h.xy(*q), h.low + 6.7 + 0.76 * q[1] + up) for q in ring], mat)


def roof_and_coolers(h):
    """s454_384: two skylights at the left of the front slope, and its air-conditioners."""
    for y in (2.4, 4.6):
        for grow, up, mat in ((0.07, 0.07, GREY), (0.0, 0.1, GLASS)):
            a, b, c, d = 8.2 - grow, 9.2 + grow, y - 0.4 - grow, y + 0.4 + grow
            ring = [(a, c), (b, c), (b, d), (a, d)]
            h.m.poly([(*h.xy(*k), h.low + 5.9 + 0.48 * (12 - k[0]) + up) for k in ring], mat)
    coolers(h)


def coolers(h):
    """Air-conditioners in windows of the southern side of s454_384."""
    for x, z in ((7.1, 1.9), (9.9, 4.45), (4.3, 4.45)):
        h.m.box(h.xy(x, 11.75), h.u, (0.31, 0.2), h.low + z, h.low + z + 0.42, WHITE, bottom=True)


def yews(h):
    for x, y, r, high in YEWS:
        garden.bush(h.m, (x, y), h.ground(x, y) - 0.05, r, high)


MORE = {"s346_326": yews, "s420_459": painted_stack, "s422_472": skylights,
        "s454_384": roof_and_coolers, "s418_395": hooded, "s419_425": shutters,
        "s418_404": pillars, "s418_440": side_door}
IDS = set(MORE)


def build(m, p):
    trees(p)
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
            # its front is near the street: detail 2 draws the bars of six over six
            h.build(2 if me == "s420_459" else p.own.detail(Point(b["at"])))
        with m.inferred():
            MORE[me](h)
        if h.doorway:
            p.homes.append((me, *h.doorway))
        p.fronts += h.fronts
