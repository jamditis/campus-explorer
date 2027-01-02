"""The Valley Regency, 1129 Valley Road: a banquet hall of several blocks with two hipped roofs
and a flat canopy over its drive.

Outline: OpenStreetMap. Every height and both hipped roofs: the laser scan of 2017. The colours of
the roofs and the canopy over the drive: New Jersey's aerial picture of 2020. UNVERIFIED: the walls,
their colours, windows and doors. The venue's own pictures show the rooms alone: tall windows with
round heads and small panes, and cream walls with white mouldings."""

import math

import build as town
import facade
import looks
from forms import column
from houseparts import hipped
from quad import Frame
from shapely.geometry import Polygon
from shapely.geometry.polygon import orient

ID = "1549169316"
MATS = looks.mats("stucco", "#d8cdb9", "#f0ede6", "#3a3a3c", "#f0ede6", ("fieldstone", "#b3a48c"))
ROOF, TILES = ("concrete", "roof_3a4046", "#3a4046"), ("shingle", "roof_6f7872", "#6f7872")
WHITE = MATS["trim"]
# e along the hall's south side, n to the north
AT, TURN = (298.3, 312.4), -23.3
LOW_TOP, HALL_TOP, NORTH_TOP, CANOPY_TOP = 107.9, 112.9, 109.7, 110.45
STYLE = {"bay": 3.4, "win": (1.35, 2.7), "sill": 0.55, "storey": 5.2, "shop": False, "arch": True,
         "glazing": "grid", "cornice": (0.45, 0.3), "sills": True, "parapet": 0.5,
         "pier": (0.45, 0.07)}  # fmt: skip


def walls(m, p, ring, top, foot=None, blind=()):
    """The walls round a block; `blind`: the numbers of those without windows."""
    for k, (a, b) in enumerate(zip(ring, [*ring[1:], ring[0]], strict=True)):
        ground = (p.z(*a), p.z(*b))
        low = max(ground) if foot is None else foot
        w = facade.Wall(m, a, b, MATS)
        if foot is None:
            w.flat(0, w.len, min(ground) - 0.4, low + 0.5, "base")
            w.slab(0, w.len, low + 0.5, low + 0.62, 0.05, "trim")
            low += 0.62
        if k in blind or w.len < 2 or top - low < 2.8:
            w.flat(0, w.len, low, top, "wall")
            w.slab(-0.3, w.len + 0.3, top - 0.45, top + 0.05, 0.3, "trim", back=-0.3)
        elif top - low < 7:  # one tall floor with round heads
            arcade(w, low, top)
        else:
            facade.wall(m, a, b, low, top, MATS, STYLE)


def arcade(w, low, top):
    mids, _ = facade.bays_of(w.len, STYLE["bay"])
    head = min(low + 2.9, top - 0.75)
    holes = [(s - 0.7, s + 0.7, low + 0.35, head) for s in mids]
    w.row(low, top, holes, 2, 0.18, "grid", True)
    for a, b, foot, _ in holes:
        w.slab(a - 0.1, b + 0.1, foot - 0.14, foot, 0.08, "trim")
    w.slab(-0.3, w.len + 0.3, top - 0.45, top + 0.05, 0.3, "trim", back=-0.3)


def block(m, p, ring, top, foot=None, blind=()):
    ring = list(orient(Polygon(ring)).exterior.coords)[:-1]
    walls(m, p, ring, top, foot, blind)
    town.roof(m, ring, top - 0.4, top, ROOF, WHITE)


def canopy(m, p, f):
    """The flat roof over the drive before the door: a deep white edge on four pairs of columns."""
    e0, e1, n0, n1 = -24.1, -14.0, -14.0, -8.0
    f.solid(e0, e1, n0, n1, CANOPY_TOP - 1.1, CANOPY_TOP, WHITE, True)
    f.solid(e0 + 0.3, e1 - 0.3, n0 + 0.3, n1 - 0.3, CANOPY_TOP, CANOPY_TOP + 0.02, ROOF)
    for e in (e0 + 0.7, e1 - 2.6):
        for n in (n0 + 0.7, n1 - 0.7):
            for x in (e, e + 0.9):
                at = f.at(x, n)
                foot = p.z(*at)
                m.box(at, f.E, (0.34, 0.34), foot - 0.3, foot + 0.9, MATS["base"])
                column(m, at, 0.24, foot + 0.9, CANOPY_TOP - 1.1, WHITE, 12)


def entrance(m, p, f):
    """The doors under the canopy: two glass leaves in a white frame with a round head."""
    a, b = f.at(-14.0, -8.4), f.at(-14.0, -13.6)
    w, z = facade.Wall(m, a, b, MATS), p.z(*b)
    mid = w.len / 2
    w.flat(mid - 1.5, mid + 1.5, z, z + 3.0, "trim", 0.06)
    w.flat(mid - 1.15, mid + 1.15, z + 0.05, z + 2.4, "glass", 0.08)
    for s in (-1.15, -0.05, 1.05):
        w.flat(mid + s, mid + s + 0.1, z + 0.05, z + 2.4, "frame", 0.1)
    fan = [w.at(mid + 1.15 * math.cos(t), z + 2.55 + 0.9 * math.sin(t), 0.1)
           for t in (math.pi * k / 10 for k in range(11))]  # fmt: skip
    edge = [w.at(mid + 1.5 * math.cos(t), z + 2.5 + 1.25 * math.sin(t), 0.08)
            for t in (math.pi * k / 10 for k in range(11))]  # fmt: skip
    m.poly(edge, WHITE)
    m.poly(fan, MATS["glass"])


def build(m, p):
    f = Frame(m, AT, TURN)
    whole, hall, *_ = p.rows[ID]["body"]
    outline = Polygon(whole[0]).buffer(0)
    under = Polygon([f.at(*q) for q in ((-40, -14.4), (-14, -14.4), (-14, 5), (-40, 5))])
    low = outline.difference(under).difference(Polygon(hall[0]).buffer(0.02)).simplify(0.15)
    low = max(getattr(low, "geoms", [low]), key=lambda q: q.area)
    with m.inferred():
        block(m, p, hall[0], HALL_TOP)
        block(m, p, list(low.exterior.coords), LOW_TOP)
        # over the low roof: the rooms at the door, the two pavilions and the kitchen
        rooms = ((-14, -16.8), (-1.1, -16.8), (-1.1, -3.2), (-10.8, -3.2), (-11, -5.5), (-14, -5.7))
        block(m, p, [f.at(*q) for q in rooms], NORTH_TOP, LOW_TOP - 0.5, range(6))
        for rect, eave, peak in (((-10.1, -1.1, -31.0, -19.0), 110.5, 113.2),
                                 ((5.6, 20.2, -44.0, -32.5), 108.4, 110.4)):  # fmt: skip
            e0, e1, n0, n1 = rect
            f.solid(e0, e1, n0, n1, LOW_TOP - 0.6, eave - 0.2, MATS["wall"])
            hipped(f, rect, 0.45, eave, peak, TILES, WHITE)
        kitchen = [f.at(*q) for q in ((12.9, -27), (21.9, -27), (21.9, -20), (12.9, -20))]
        block(m, p, kitchen, 110.4, LOW_TOP - 0.5, range(4))
        canopy(m, p, f)
        entrance(m, p, f)
