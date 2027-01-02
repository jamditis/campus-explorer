"""Eight houses of two families of the 1970s round a short street off Belleville Avenue: the kit's
houses from their looks (looks/1_2.json), with what was seen in the street and a look cannot say:
front doors over the ground on stairs of their own (STAIRS), half-timbering in a gable and in part
of a front, crossed braces, arched panes in garage doors, a fanlight, shutters in a gable. With them
two older houses at the avenue that hold offices: an iron stair on a side wall, a panel of pierced
blocks, a painted room before a stone house.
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
    "s264_376": (2.37, 2, 0.14, {"deep": 1.2, "wide": 1.7, "flight": 3.0, "hood": True,
                                 "roof": "gable", "rise": 1.05, "brackets": True,
                                 "colors": {"steps": ["fieldstone", "#9a8f80"]}}),
    "s279_373": (2.37, 2, 0.32, {"deep": 1.3, "wide": 1.8, "flight": 3.0,
                                 "colors": {"steps": ["brick", "#8f5242"]}}),
    "s277_427": (2.37, 2, 0.48, {"deep": 1.3, "wide": 2.0, "flight": 3.0, "hood": True,
                                 "roof": "gable", "rise": 0.75, "brackets": True,
                                 "colors": {"steps": ["brick", "#94523f"]}}),
    "s273_412": (2.37, 2, 0.8, {"deep": 1.2, "wide": 1.7, "flight": 3.0, "hood": True,
                                 "roof": "flat", "colors": {"roof": "#e9e9e5"}}),
    "s272_396": (2.37, 2, 0.85, {"deep": 1.2, "wide": 1.8, "flight": 3.0, "hood": True,
                                 "roof": "gable", "rise": 0.6,
                                 "colors": {"roof": "#3f3029", "steps": ["brick", "#94604e"]}}),
    "s256_463": (0.95, 1, 0.85, {"deep": 1.2, "wide": 1.8, "flight": 1.5, "hood": True,
                                 "roof": "gable", "rise": 0.5, "colors": {"roof": "#40464d"}}),
    "s227_448": (0.75, 1, 0.58, {"deep": 1.2, "wide": 1.8, "flight": 1.1, "hood": True,
                                 "roof": "gable", "rise": 0.5,
                                 "colors": {"steps": ["brick", "#8c4236"]}}),
}  # fmt: skip
FANS, GAMBREL = "s225_426", "s256_463"
SCREEN, STONE = "s300_383", "s210_328"
IDS = {*STAIRS, FANS, GAMBREL, SCREEN, STONE}
YEARS = {SCREEN: 1890, STONE: 1905}  # the others: 1975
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


def share(h, at, side=None):
    lo, hi = h.extent[side or h.head]
    return lo + (hi - lo) * at


def wall_of(h, p, side=None):
    a, b = p.side(side or h.head)
    return Wall(h.m, h.xy(*a), h.xy(*b), dict(h.mats))


def spot(h, at, floor=1, side=None):
    """The wall of the front, or of `side`, at the share `at`, and the metres along it."""
    side = side or h.head
    t = share(h, at, side)
    p = h.owner(side, t, floor)
    return wall_of(h, p, side), t - h.line(p, side)[0]


def flight(h, y, foot, head, z, wide, step, rail):
    """An open stair along the house's length: from the ground at x = `foot` up to `z` at `head`."""
    sign, low = (1 if head > foot else -1), h.ground(*h.xy(foot, y))
    n = max(2, math.ceil((z - low) / 0.19))
    for k in range(1, n):
        x, up = foot + (head - foot) * (k - 0.5) / (n - 1), low + (z - low) * k / n
        h.m.box(h.xy(x, y), h.u, (abs(head - foot) / n * 0.55, wide / 2), up - 0.05, up, step,
                bottom=True)  # fmt: skip
    for v in (y - wide / 2, y + wide / 2):
        for lift, thick, mat in ((-0.28, 0.24, step), (0.85, 0.06, rail), (0.4, 0.04, rail)):
            ends = [(foot, low + lift), (head, z + lift)]
            ring = [(*h.xy(x, v), q + d) for d, row in ((0, ends), (thick, ends[::-1]))
                    for x, q in row]  # fmt: skip
            h.m.poly(ring, mat)
            h.m.poly(ring[::-1], mat)
        for k in range(4):
            x, q = foot + (head - foot) * k / 3, low + (z - low) * k / 3
            h.m.box(h.xy(x - sign * 0.02 * k, v), h.u, (0.025, 0.025), q, q + 0.88, rail)


def deck(h, x, y, z, step, rail, gap):
    """A deck on posts: `x`, `y` its edges, `gap` the side ("w" or "e") where a stair comes up."""
    (x0, x1), (y0, y1) = x, y
    mid, half = ((x0 + x1) / 2, (y0 + y1) / 2), ((x1 - x0) / 2, (y1 - y0) / 2)
    h.m.box(h.xy(*mid), h.u, half, z - 0.2, z, step, bottom=True)
    out = y0 if abs(y0 - h.main.y0) > abs(y1 - h.main.y1) else y1  # the edge away from the house
    n = max(1, round((x1 - x0) / 2.4))
    for k in range(n + 1):
        c = h.xy(x0 + 0.06 + (x1 - x0 - 0.12) * k / n, out)
        h.m.box(c, h.u, (0.06, 0.06), h.ground(*c) - 0.2, z + 0.95, step)
    lines = [((x0, out), (x1, out))]
    lines += [((e, y0), (e, y1)) for e, name in ((x0, "w"), (x1, "e")) if name != gap]
    for a, b in lines:
        long = math.dist(a, b)
        along = h.u if a[1] == b[1] else h.v
        c = h.xy((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        for lo, hi in ((0.12, 0.17), (0.88, 0.95)):
            h.m.box(c, along, (long / 2, 0.03), z + lo, z + hi, rail, bottom=True)
        for k in range(1, int(long / 0.3)):
            q = k * 0.3 / long
            c1 = h.xy(a[0] + (b[0] - a[0]) * q, a[1] + (b[1] - a[1]) * q)
            h.m.box(c1, along, (0.015, 0.015), z + 0.17, z + 0.88, rail, top=False)


def painted(h, at, side, mat, stone):
    """Smooth paint on the wall round its window at the share `at` of a side; `stone` metres of the
    stone stay bare at both ends, as piers."""
    w, s = spot(h, at, 1, side)
    row = h.look["windows"][h.name_of(side)]["1"]
    kind = min(row, key=lambda q: abs(q[0] - at))
    wide, high, sill = sides.size(*kind[1:])[0], kind[2]["h"], kind[2]["sill"]
    w.mats = w.mats | {"paint": mat}
    z0, z1 = h.low + h.base, h.low + h.owner(side, share(h, at, side), 1).low - 0.15
    a, b = s - wide / 2 - 0.14, s + wide / 2 + 0.14
    lo, hi = z0 + sill - 0.12, z0 + sill + high + 0.14
    for q in ((stone, a, z0, z1), (b, w.len - stone, z0, z1), (a, b, z0, lo), (a, b, hi, z1)):
        if q[1] - q[0] > 0.05 and q[3] - q[2] > 0.05:
            w.flat(*q, "paint", 0.02)


def screen(h, at, wide, z0, z1):
    """A panel of white pierced blocks in the front."""
    w, s = spot(h, at)
    w.mats = w.mats | {"block": paint("#efeee8"), "hole": paint("#4b4c4c")}
    a, b = s - wide / 2, s + wide / 2
    w.slab(a, b, z0, z1, 0.06, "block")
    nx, nz = round(wide / 0.4), round((z1 - z0) / 0.4)
    for i in range(nx):
        for k in range(nz):
            x, z = a + wide * (i + 0.5) / nx, z0 + (z1 - z0) * (k + 0.5) / nz
            ring = [(x - 0.13, z), (x, z - 0.13), (x + 0.13, z), (x, z + 0.13)]
            w.m.poly([w.at(*q, 0.065) for q in ring], w.mats["hole"])


def hood_beams(h, key, colour):
    """Boards in the small gable of the hood and along its slopes."""
    height, _, at, spec = STAIRS[key]
    half, rise = spec["wide"] / 2, spec["rise"]
    w, s = spot(h, at)
    w.mats["beam"], z = paint(colour), h.low + height + 2.45
    for d, up in ((-0.45 * half, 0.48), (0.0, 0.88), (0.45 * half, 0.48)):
        w.flat(s + d - 0.05, s + d + 0.05, z, z + up * rise, "beam", 1.02)
    for d in (-half, half):
        ring = [(s + d, z - 0.02), (s, z + rise - 0.1), (s, z + rise + 0.03), (s + d, z + 0.1)]
        ring = [w.at(*q, 1.03) for q in ring]
        w.m.poly(ring if d < 0 else ring[::-1], w.mats["beam"])
    w.flat(s - half, s + half, z - 0.12, z, "beam", 1.02)


def cross(w, s0, s1, z0, z1, beam):
    """Two boards crossed from corner to corner of a field."""
    d = 0.08 * math.hypot(s1 - s0, z1 - z0) / (z1 - z0)
    for a, b in ((s0, s1), (s1, s0)):
        ring = [(a - d, z0), (a + d, z0), (b + d, z1), (b - d, z1)]
        w.m.poly([w.at(min(max(s, s0), s1), z, 0.032) for s, z in ring], beam)


def braces(h, row, floors, beam):
    """A panel of two pairs of crossed boards under each window of `row` [(share, half)]."""
    each = (h.main.low - h.base) / h.look["storeys"]
    for floor in floors:
        z = h.low + h.base + each * (floor - 1)
        for at, half in row:
            w, s = spot(h, at, floor)
            for d in (-half / 2, half / 2):
                cross(w, s + d - half / 2, s + d + half / 2, z + 0.1, z + 0.62, beam)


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
        gable(h, 0.5, paint("#7a4630"))
        braces(h, ((0.5, 1.35),), (3,), paint("#7a4630"))
        hood_beams(h, key, "#7a4630")
    elif key == "s279_373":
        gable(h, 0.2, paint("#54402f"))
        braces(h, ((0.2, 1.35), (0.57, 1.1), (0.83, 1.1)), (3,), paint("#54402f"))
    elif key == "s277_427":
        hood_beams(h, key, "#4a382d")
    elif key == "s273_412":  # the deck of red wood on the south side, with its stair
        wood, z = paint("#8a4434", "wood"), low + h.base + (h.main.low - h.base) / 3 - 0.1
        deck(h, (9.5, 16.5), (0.1, 2.5), z, wood, wood, "w")
        flight(h, 1.9, 5.6, 9.5, z, 1.0, wood, wood)
    elif key == SCREEN:  # an iron stair to floor 2 on the wall by the drive; vents on the flat roof
        iron, z = paint("#26282a", "metal"), low + h.base + (h.main.low - h.base) / 2
        deck(h, (8.4, 10.1), (15.0, 16.1), z, iron, iron, "e")
        flight(h, 15.6, 16.4, 10.1, z, 0.95, iron, iron)
        screen(h, 0.17, 4.4, low + h.base + 0.35, low + h.base + 2.35)
        for y in (2.2, 4.1):
            h.m.box(h.xy(22.6, y), h.u, (0.4, 0.4), low + 4.1, low + 6.0, paint("#8d9092"))
    elif key == STONE:
        cream = paint("#e3dac3")
        painted(h, 0.17, h.head, cream, 0.5)
        painted(h, 0.95, h.side_named("left"), cream, 0.3)
    elif key == "s272_396":
        beam = paint("#46362c")
        gable(h, 0.3, beam)
        braces(h, ((0.31, 1.35),), (2, 3), beam)
    elif key == "s227_448":  # the wreath
        w, s = spot(h, STAIRS[key][2])
        green = ("grass", "SW_foliage_hedge_bf", "#3a5529")
        z = low + STAIRS[key][0] + 1.5
        sides.ring(Wall(w.m, w.at(0, 0)[:2], w.at(w.len, 0)[:2], {"leaf": green}),
                   s, z, 0.13, 0.1, "leaf", math.tau, 14, -0.06)  # fmt: skip
    elif key == GAMBREL:
        w, s = spot(h, 0.39)
        z = low + h.main.low + h.main.climb(houses.OVER) + 0.65
        for d in (-1.95, 1.55):
            w.slab(s + d, s + d + 0.4, z, z + 1.35, 0.06, "shutter")
    elif key == FANS:
        for at in (0.1, 0.28):
            w, s = spot(h, at)
            panes(w, s, low + h.base + 1.45, 2.3)
        w, s = spot(h, 0.575)  # the one white post under the narrow roof
        c = w.at(s, 0, 0.52)[:2]
        h.m.box(c, h.u, (0.07, 0.07), h.ground(*c) - 0.1, low + 4.64, WHITE)
        w, s = spot(h, 0.53)
        fan(w, s, low + h.base + 2.06, 0.6)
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
        row, mats = looks.shaped(b, known, YEARS.get(key, 1975)), looks.home_mats(b, known)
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
