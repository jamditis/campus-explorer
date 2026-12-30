"""Eight houses of two families of the 1970s round a short street off Belleville Avenue: the kit's
houses from their looks (looks/1_2.json), with what was seen in the street and a look cannot say:
front doors over the ground on stairs of their own (STAIRS), half-timbering in a gable and in part
of a front, crossed braces, arched panes in garage doors, a fanlight, shutters in a gable.
UNVERIFIED: the sizes of all of it, and how high the doors lie."""

import math
from pathlib import Path

import garden
import houses
import looks
import porches as fore
import sides
from facade import Wall
from looks import paint
from shapely.geometry import Point

# the floor of the landing over the ground, the floor of the door, its share of the front, the stoop
STAIRS = {
    "s264_376": (2.37, 2, 0.14, {"deep": 1.2, "wide": 1.7, "flight": 3.0,
                                 "colors": {"steps": ["fieldstone", "#9a8f80"]}}),
    "s279_373": (0.95, 1, 0.26, {"deep": 1.3, "wide": 2.0, "flight": 1.3}),
    "s277_427": (0.95, 1, 0.48, {"deep": 1.3, "wide": 2.0, "flight": 1.3, "hood": True,
                                 "roof": "gable", "rise": 0.75, "brackets": True}),
    "s273_412": (0.95, 1, 0.67, {"deep": 1.2, "wide": 1.8, "flight": 1.3}),
    "s272_396": (0.95, 1, 0.83, {"deep": 1.2, "wide": 1.8, "flight": 1.3, "hood": True,
                                 "roof": "round", "rise": 0.55, "colors": {"roof": "#3f3029"}}),
    "s227_448": (0.75, 1, 0.58, {"deep": 1.2, "wide": 1.8, "flight": 1.1, "hood": True,
                                 "roof": "round", "rise": 0.4,
                                 "colors": {"steps": ["brick", "#8c4236"]}}),
}  # fmt: skip
FANS, GAMBREL = "s225_426", "s256_463"
IDS = {*STAIRS, FANS, GAMBREL}
WHITE = ("wood", "trim_e9e7df", "#e9e7df")


def landing(h, z, spec):
    """The kit's stoop at the height `z`."""
    kept = h.base, h.groups
    h.base, h.groups = z, []
    with h.painted(spec):
        fore.stoop(h, spec, h.head)
    h.base, h.groups = kept


def gable(h, at, beam, gaps=()):
    """Boards upright in the gable over the wall at `at` of the front, one along its foot and one
    along each slope. `gaps`: [(from, to, up to)], metres along the wall, for its windows."""
    p = h.owner(h.head, share(h, at), 1)
    w = wall_of(h, p)
    foot = h.low + p.low
    top = lambda s: foot + p.climb(min(s, w.len - s) + houses.OVER) - 0.2  # noqa: E731
    w.mats = w.mats | {"beam": beam}
    w.flat(0, w.len, foot - 0.09, foot + 0.09, "beam", 0.03)
    n = round(w.len / 0.95)
    for k in range(1, n):
        s = w.len * k / n
        z0 = max([foot, *(foot + c for a, b, c in gaps if a < s < b)])
        w.flat(s - 0.08, s + 0.08, z0, top(s), "beam", 0.03)
    for a, b in ((0.0, w.len / 2), (w.len / 2, w.len)):
        ring = [(a, top(a) - 0.18), (b, top(b) - 0.18), (b, top(b)), (a, top(a))]
        w.m.poly([w.at(*q, 0.035) for q in ring], beam)


def share(h, at):
    lo, hi = h.extent[h.head]
    return lo + (hi - lo) * at


def wall_of(h, p):
    a, b = p.side(h.head)
    return Wall(h.m, h.xy(*a), h.xy(*b), dict(h.mats))


def spot(h, at, floor=1):
    """The front's wall at the share `at`, and the metres along it."""
    t = share(h, at)
    p = h.owner(h.head, t, floor)
    return wall_of(h, p), t - h.line(p, h.head)[0]


def uprights(w, s0, s1, z0, z1, row, beam, step=0.95):
    """Dark boards on a piece of wall, between its windows `row` [(middle, half)]."""
    w.mats = w.mats | {"beam": beam}
    for z in (z0, z1 - 0.18):
        w.flat(s0, s1, z, z + 0.18, "beam", 0.03)
    n = max(1, round((s1 - s0) / step))
    for k in range(n + 1):
        s = min(max(s0 + (s1 - s0) * k / n, s0 + 0.08), s1 - 0.08)
        if all(abs(s - q) > half + 0.12 for q, half in row):
            w.flat(s - 0.08, s + 0.08, z0 + 0.18, z1 - 0.18, "beam", 0.03)


def cross(w, s0, s1, z0, z1, beam):
    """Two boards crossed from corner to corner of a field."""
    d = 0.08 * math.hypot(s1 - s0, z1 - z0) / (z1 - z0)
    for a, b in ((s0, s1), (s1, s0)):
        ring = [(a - d, z0), (a + d, z0), (b + d, z1), (b - d, z1)]
        w.m.poly([w.at(min(max(s, s0), s1), z, 0.032) for s, z in ring], beam)


def panes(w, s, z, wide, n=4):
    """Small panes with round heads in the upper field of a garage door."""
    for k in range(n):
        c = s + wide * ((k + 0.5) / n - 0.5)
        sides.glass(w, c - 0.21, c + 0.21, z, z + 0.4, True, -0.1)


def fan(w, s, z, r):
    """A half-round light over a door in a white ring."""
    ring = [(s + r * math.cos(math.pi * k / 10), z + 0.6 * r * math.sin(math.pi * k / 10))
            for k in range(11)]  # fmt: skip
    far = [(s + (a - s) * 1.14, z + (c - z) * 1.2) for a, c in ring]
    w.m.poly([w.at(*q, 0.03) for q in ring], w.mats["glass"])
    for p, q, u, v in zip(ring, ring[1:], far[1:], far, strict=False):
        w.m.poly([w.at(*e, 0.05) for e in (p, v, u, q)], WHITE)
    for k in (3, 5, 7):
        a, c = ring[k]
        w.m.poly([w.at(s - 0.02, z, 0.04), w.at(s + 0.02, z, 0.04), w.at(a + 0.02, c, 0.04),
                  w.at(a - 0.02, c, 0.04)], WHITE)  # fmt: skip


def details(h, key):
    low = h.low
    if key == "s264_376":
        gable(h, 0.5, paint("#54402f"))
    elif key == "s279_373":  # its left part alone is half-timbered
        beam = paint("#54402f")
        w, _ = spot(h, 0.2, 2)
        z = low + h.base + (h.main.low - h.base) / 2
        top = low + h.main.low - 0.09
        uprights(w, 0, w.len, z, top, [(w.len / 2, 1.45)], beam, 0.85)
        gable(h, 0.2, beam)
    elif key == "s277_427":  # beams in the small gable of the hood
        w, s = spot(h, STAIRS[key][2])
        w.mats["beam"], z = paint("#4a382d"), low + STAIRS[key][0] + 2.45
        for d, up in ((-0.45, 0.36), (0.0, 0.66), (0.45, 0.36)):
            w.flat(s + d - 0.05, s + d + 0.05, z, z + up, "beam", 1.02)
        for d in (-1.0, 1.0):  # and along its two slopes
            ring = [(s + d, z - 0.02), (s, z + 0.65), (s, z + 0.78), (s + d, z + 0.1)]
            ring = [w.at(*q, 1.03) for q in ring]
            w.m.poly(ring if d < 0 else ring[::-1], w.mats["beam"])
        w.flat(s - 1.0, s + 1.0, z - 0.12, z, "beam", 1.02)
    elif key == "s272_396":
        beam = paint("#46362c")
        for at in (0.3, 0.8):
            gable(h, at, beam)
        z0 = low + h.base + (6.6 - h.base) / 2
        for at in (0.3, 0.8):  # under the windows and beside them
            w, s = spot(h, at, 2)
            w.mats["beam"] = beam
            w.flat(0, w.len, z0 - 0.2, z0 + 0.15, "beam", 0.03)  # the dark band
            for d in (-0.62, 0.62):
                cross(w, s + d - 0.6, s + d + 0.6, z0 + 0.33, z0 + 1.0, beam)
    elif key == "s227_448":  # the wreath
        w, s = spot(h, STAIRS[key][2])
        green = ("grass", "SW_foliage_hedge_bf", "#3a5529")
        z = low + STAIRS[key][0] + 1.5
        sides.ring(Wall(w.m, w.at(0, 0)[:2], w.at(w.len, 0)[:2], {"leaf": green}),
                   s, z, 0.13, 0.1, "leaf", math.tau, 14, -0.06)  # fmt: skip
    elif key == GAMBREL:
        w, s = spot(h, 0.5)
        z = low + h.main.low + h.main.climb(houses.OVER) + 0.85
        for at in (0.3, 0.7):
            _, s = spot(h, at)
            for d in (-1.28, 0.88):
                w.slab(s + d, s + d + 0.4, z - 0.05, z + 1.4, 0.06, "shutter")
    elif key == FANS:
        for at in (0.1, 0.28):
            w, s = spot(h, at)
            panes(w, s, low + h.base + 1.65, 2.3)
        w, s = spot(h, 0.53)
        fan(w, s, low + h.base + 2.24, 0.85)
        x, y, _ = w.at(s + 2.6, 0, 1.9)
        garden.bush(h.m, (x, y), h.ground(x, y), 0.65, 1.7, garden.HEDGE)
        x, y, _ = w.at(s + 4.2, 0, 2.3)
        z = h.ground(x, y)  # the small statue on its stand
        h.m.box((x, y), h.u, (0.17, 0.17), z - 0.1, z + 0.35, WHITE)
        for r, a, b in ((0.13, 0.35, 0.85), (0.09, 0.85, 0.95), (0.08, 0.98, 1.14)):
            ring = [(x + r * math.cos(math.tau * k / 8), y + r * math.sin(math.tau * k / 8))
                    for k in range(8)]  # fmt: skip
            h.m.prism(ring, z + a, z + b, WHITE)


def build(m, p):
    table, road = looks.table(Path(__file__).parents[1]), p.shape("road")
    for b in p.d["buildings"]:
        key = b["id"]
        if key not in IDS:
            continue
        known = table[key]
        row, mats = looks.shaped(b, known, 1975), looks.home_mats(b, known)
        h = houses.House(m, row, mats, p.z, lambda x, y: road.distance(Point(x, y)))
        with m.inferred(looks.guessed(b, known).__contains__):
            h.build(2)
        with m.inferred():
            if key in STAIRS:
                z, floor, at, spec = STAIRS[key]
                landing(h, z, {"at": at} | spec)
                if floor > 1:
                    w, s = spot(h, at)
                    h.doorway = [w.at(t, 0)[:2] for t in (0, w.len, s)]
            details(h, key)
        if h.doorway:
            p.homes.append((key, *h.doorway))
        p.fronts += h.fronts
