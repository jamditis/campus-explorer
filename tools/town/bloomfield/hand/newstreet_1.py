"""Four houses of New Street: the kit's own from their looks (looks/1_3.json), with what was seen
in the street and a look cannot say: a raised door with white rails beside its stairs and
a small white gable on two posts over it (STAIRS), a
long ramp with rails to a door under a flat hood, and a flag (RAMP), a white chimney (CHIMNEY),
a tall brick chimney outside its west wall, evergreen cones at the front and the low white sign
walls at the drive west of the house (CONES).
Seen in the street, views of 2021 and 2026. UNVERIFIED: the sizes and exact places of all of it,
which way the ramp runs, how many cones."""

import json
import math
from pathlib import Path

import garden
import houses
import looks
import porches as fore
from facade import Wall
from shapely.geometry import Point

STAIRS, RAMP, CHIMNEY, CONES = "1126027200", "s193_540", "s310_525", "s175_504"
IDS = {STAIRS, RAMP, CHIMNEY, CONES}
FLOOR, WHITE = looks.paint("#c9c6bd"), looks.paint("#f0efea")
PAINTED = looks.material("brick", "#e2dfd7")
STRIPES, BLUE = (looks.paint("#a8443f"), looks.paint("#e9e6de")), looks.paint("#35425f")
STACK = (8.5, 4.5, 9.6)  # x and y in the house's frame, on the ridge, and the top


def front(h):
    """The front as one wall of the plan, `s` from its left end, on the wall's own line."""
    s, (lo, hi) = h.head, h.extent[h.head]
    p = h.owner(s, (lo + hi) / 2, 1)
    face, sign = h.wall_line(p, s), h.sign(s)
    a, b = (h.xy(*((sign * t, face) if s in "sn" else (face, sign * t))) for t in (lo, hi))
    return Wall(h.m, a, b, h.mats)


def rail(m, a, b, z0, z1):
    """A white rail from a to b in the plan, over a floor that goes from z0 to z1."""
    long = math.dist(a, b)
    u = ((b[0] - a[0]) / long, (b[1] - a[1]) / long)
    v = (-u[1] * 0.03, u[0] * 0.03)
    at = lambda t: (a[0] + u[0] * t, a[1] + u[1] * t)  # noqa: E731
    high = lambda t: z0 + (z1 - z0) * t / long  # noqa: E731
    posts, bars = max(1, round(long / 1.7)), round(long / 0.16)
    for k in range(posts + 1):
        t = long * k / posts
        m.box(at(t), u, (0.045, 0.045), high(t) - 0.15, high(t) + 1.0, WHITE)
    for k in range(1, bars):
        t = long * k / bars
        m.box(at(t), u, (0.015, 0.015), high(t) + 0.15, high(t) + 0.88, WHITE, top=False)
    for low, up in ((0.12, 0.18), (0.86, 0.94)):
        for w in (1, -1):
            c, d = ((q[0] + v[0] * w, q[1] + v[1] * w) for q in (a, b))
            ring = [(*c, z0 + low), (*d, z1 + low), (*d, z1 + up), (*c, z0 + up)]
            m.poly(ring[::-1] if w > 0 else ring, WHITE)
        c, d, e, f = (*a, z0 + up), (*b, z1 + up), v, (-v[0], -v[1])
        m.poly([(c[0] + f[0], c[1] + f[1], c[2]), (d[0] + f[0], d[1] + f[1], d[2]),
                (d[0] + e[0], d[1] + e[1], d[2]), (c[0] + e[0], c[1] + e[1], c[2])],
               WHITE)  # fmt: skip


def raised(h, w):
    """Where the raised door of the look stands on the wall, and the height of its floor."""
    row = h.look["windows"]["front"]["1"]
    at, more = next((q[0], q[2]) for q in row if q[1] == "door")
    return at * w.len, h.low + h.base + more["sill"]


def stairs(h, w, p):
    """A landing before the raised door and steps down to the street, white rails beside them."""
    s, floor = raised(h, w)
    half, deep, tread = 0.8, 1.1, 0.29
    spot = lambda i, o: w.at(s + i, 0, o)[:2]  # noqa: E731
    n = max(2, math.ceil((floor - p.z(*spot(0, deep + 1.5))) / 0.185))
    ground = p.z(*spot(0, deep + tread * (n - 1)))
    rise = (floor - ground) / n
    w.slab(s - half, s + half, ground - 0.3, floor, deep, "base")
    for k in range(1, n):
        o = deep + tread * k
        w.slab(s - half, s + half, ground - 0.3, floor - rise * k, o, "base", back=o - tread)
    far = deep + tread * (n - 1)
    fore.house_roof(w, s - half - 0.1, s + half + 0.1, deep + 0.1, floor + 2.3, "gable", 0.45)
    for i in (-half + 0.05, half - 0.05):  # the slim posts of its hood
        h.m.box(spot(i, deep - 0.05), w.u, (0.04, 0.04), floor, floor + 2.32, WHITE)
    for i in (-half + 0.05, half - 0.05):
        rail(h.m, spot(i, 0.06), spot(i, deep), floor, floor)
        rail(h.m, spot(i, deep), spot(i, far), floor, ground + rise)


def ramp(h, w, p):
    """The landing and the ramp to the right along the front, the flat hood and the flag."""
    m, at, (s, floor) = h.m, w.at, raised(h, w)
    near, far = 0.25, 1.55
    a, b = s + 0.85, w.len + 1.2
    foot = p.z(*at(b, 0, 0.9)[:2]) + 0.03
    low = min(p.z(*at(e, 0, far)[:2]) for e in (a, b)) - 0.3
    w.slab(s - 0.85, a, low, floor, far, "base")
    m.poly([at(a, floor, far), at(b, foot, far), at(b, foot, near), at(a, floor, near)], FLOOR)
    for o in (near, far):
        ring = [at(a, low, o), at(b, low, o), at(b, foot, o), at(a, floor, o)]
        m.poly(ring if o == far else ring[::-1], w.mats["base"])
        rail(m, at(a, 0, o)[:2], at(b, 0, o)[:2], floor, foot)
    rail(m, at(s - 0.8, 0, far)[:2], at(a, 0, far)[:2], floor, floor)
    rail(m, at(s - 0.8, 0, 0.06)[:2], at(s - 0.8, 0, far)[:2], floor, floor)
    fore.house_roof(w, s - 1.0, s + 1.0, 1.2, floor + 2.32, "flat", 0.0)
    (x0, y0), (x1, y1) = at(s + 1.35, 0, 0)[:2], at(s + 1.35, 0, 1)[:2]
    n = (x1 - x0, y1 - y0)
    out, top = (lambda o: (x0 + n[0] * o, y0 + n[1] * o)), floor + 2.3
    m.box(out(0.65), n, (0.65, 0.013), top, top + 0.026, WHITE, bottom=True)
    for k in range(7):
        z = top - 0.085 * (k + 1)
        m.box(out(0.75), n, (0.5, 0.006), z, z + 0.085, STRIPES[k % 2], bottom=True)
    m.box(out(0.46), n, (0.21, 0.01), top - 0.34, top, BLUE, bottom=True)


def cones(h, w, p):
    """The chimney, clipped evergreens before the front, a low white wall at each side of the
    drive."""
    q = h.xy(4.25, -0.32)
    h.m.box(q, h.u, (0.42, 0.3), p.z(*q) - 0.3, h.low + 11.0, h.mats["chimney"])
    for share, high in ((0.3, 1.7), (0.86, 1.7), (0.96, 2.2)):
        c = w.at(w.len * share, 0, 1.1)[:2]
        garden.cypress(h.m, c, p.z(*c) - 0.05, 0.5, high, garden.BODY)
    for s in (w.len - 1.2, w.len + 5.8):
        c, d = w.at(s, 0, 4.2)[:2], w.at(s + 1, 0, 4.2)[:2]
        u = (d[0] - c[0], d[1] - c[1])
        z = p.z(*c)
        h.m.box(c, u, (0.75, 0.16), z - 0.3, z + 0.95, WHITE)
        h.m.box(c, u, (0.82, 0.22), z + 0.95, z + 1.03, WHITE, bottom=True)


def build(m, p):
    place = Path(__file__).parents[1]
    table, road = looks.table(place), p.shape("road")
    years = json.loads((place / "years.json").read_text())
    for b in p.d["buildings"]:
        key = b["id"]
        if key not in IDS:
            continue
        known = table[key]
        b = looks.shaped(b, known, years.get(key))
        h = houses.House(
            m, b, looks.home_mats(b, known), p.z, lambda x, y: road.distance(Point(x, y))
        )
        with m.inferred(looks.guessed(b, known).__contains__):
            h.build(p.own.detail(Point(b["at"])))
        with m.inferred():
            if key == CHIMNEY:
                x, y, top = STACK
                foot = h.low + h.main.z(x, y) - 0.5
                m.box(h.xy(x, y), h.u, (0.4, 0.3), foot, h.low + top, PAINTED)
            else:
                {STAIRS: stairs, RAMP: ramp, CONES: cones}[key](h, front(h), p)
        if h.doorway:
            p.homes.append((key, *h.doorway))
        p.fronts += h.fronts
