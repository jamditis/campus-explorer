"""What the college's wooden houses built by hand have in common: the materials from a few colours,
walls of boards with corner boards and a frieze, doors, rows of windows, the ground they take."""

from houseparts import clad, win
from shapely.geometry import Point
from shapely.ops import unary_union
from techcenter import GLASS

STONE = ("concrete", "trim_a19c92", "#a19c92")
IRON = ("metal", "trim_2e2c2a", "#2e2c2a")
WHITE = ("plaster", "trim_f1f0ea", "#f1f0ea")


def paint(colour):
    return ("plaster", "trim_" + colour[1:], colour)


def materials(wall, trim, roof, door="#4a3527", base=STONE, shut=None, post=None):
    """Two sets of materials, for the house and for its porch, from colours."""
    house = {"wall": ("siding", "wall_siding_" + wall[1:], wall), "case": paint(trim),
             "sash": WHITE, "glass": GLASS, "trim": paint(trim), "base": base,
             "roof": ("shingle", "roof_" + roof[1:], roof),
             "door": ("wood", "trim_" + door[1:], door)}  # fmt: skip
    if shut:
        house |= {"shutter": paint(shut), "slat": paint(shut)}
    porch = {"post": paint(post or trim), "rail": paint(trim), "white": WHITE, "floor": STONE,
             "roof": house["roof"], "trim": paint(trim), "pier": base, "dark": IRON}  # fmt: skip
    return house, porch


class House:
    """`low`: under the ground; `sill`: where the boards begin; `eave`: where the walls end."""

    def __init__(self, f, mats, low, sill, eave):
        self.f, self.mats, self.low, self.sill, self.eave = f, mats, low, sill, eave

    def boards(self, a, b, wins=(), high=None, top=None, low=None):
        """A wall from a to b, its outside to the right; `top` as for clad()."""
        high = high or self.eave
        fields = [(self.low, self.sill, "base"), (self.sill, high, "wall")]
        w = clad(
            self.f, a, b, self.mats, fields if low is None else [(low, high, "wall")], wins, top
        )
        foot = self.sill if low is None else low
        for s in (0, w.len - 0.14):
            w.slab(s, s + 0.14, foot, high, 0.03, "case")
        w.slab(0, w.len, high - 0.22, high, 0.05, "case")
        return w

    def block(self, rect, wins=(), high=None, tops=(), skip=()):
        """Four walls round `rect` (e0, e1, n0, n1): 0 the front (-e), 1 the side of n0, 2 the back,
        3 the side of n1. `wins` and `tops`: {wall: ...}, places from the left seen from outside."""
        e0, e1, n0, n1 = rect
        ends = [((e0, n1), (e0, n0)), ((e0, n0), (e1, n0)), ((e1, n0), (e1, n1)),
                ((e1, n1), (e0, n1))]  # fmt: skip
        wins, tops = dict(wins), dict(tops)
        return [None if k in skip else self.boards(*ends[k], wins.get(k, ()), high, tops.get(k))
                for k in range(4)]  # fmt: skip

    def solid(self, *place, mat="case"):
        self.f.solid(*place, self.mats[mat], True)


def door(w, s, floor, wide=0.96, tall=2.1, light=True):
    """A door in its white frame at s along a wall."""
    half = wide / 2
    w.slab(s - half - 0.14, s + half + 0.14, floor, floor + tall + 0.16, 0.05, "case")
    w.slab(s - half, s + half, floor, floor + tall, 0.07, "door")
    if light:
        w.flat(s - half + 0.18, s + half - 0.18, floor + 1.05, floor + tall - 0.2, "glass", 0.075)


def rows(places, *heights, wide=0.9, **more):
    """The same windows in each storey."""
    return [win(s, wide, *z, **more) for s in places for z in heights]


def area(f, *rects):
    return unary_union([f.ring([(a, c), (b, c), (b, d), (a, d)]) for a, b, c, d in rects]).buffer(0)


def clear(p, shape):
    """No tree of the survey stands in the house."""
    p.d["trees"] = [t for t in p.d["trees"] if not shape.contains(Point(t[:2]))]
