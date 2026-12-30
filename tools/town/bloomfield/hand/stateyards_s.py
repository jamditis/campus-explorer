"""Houses of State Street: the kit's houses from their looks (looks/-1_0.json), with what was seen
in the street and a look cannot say: a white cross-piece in the gable (CROSSED), lattice under the
porch (CROSSED), brackets at its posts (LAVENDER), posts brown below and white above (BROWN), red
and white patterns in the upper windows and a door in a shallow recess (PATTERNED), a thin metal
awning along a closed porch and a tall evergreen (EVERGREEN), a white ramp (RAMP), two clipped
bushes (BUSHES), a chimney outside the side wall (STACK). UNVERIFIED: the sizes and exact places of
all of it, the pattern itself, which way the ramp runs."""

from pathlib import Path

import garden
import houses
import looks
import porches as fore
from facade import Wall
from shapely.geometry import Point

LAVENDER, TAN, PATTERNED = "1289161187", "1289161188", "1289161189"
BROWN, EVERGREEN, RAMP, BUSHES = "1289202460", "1289202459", "1289202463", "1289202466"
STACK = "1289202462"
CROSSED = {LAVENDER, TAN}
IDS = {LAVENDER, TAN, PATTERNED, BROWN, EVERGREEN, RAMP, BUSHES, STACK}
DARK, RED = looks.paint("#34332f"), looks.paint("#a2534d")
WOOD, METAL = looks.paint("#7a5c46"), looks.paint("#c4c8c8", "metal")
FLOOR, NEEDLES = looks.paint("#d5d4cd"), ("grass", "BF_shrub_mass", "#2f4a2c")


class Yard(houses.House):
    def solid(self, colour, kind):
        return garden.HEDGE if kind == "hedge" else super().solid(colour, kind)


def front(h):
    """The front as one wall of the plan, `s` from its left end, on the wall's own line."""
    s, (lo, hi) = h.head, h.extent[h.head]
    p = h.owner(s, (lo + hi) / 2, 2)
    face, sign = h.wall_line(p, s), h.sign(s)
    a, b = (h.xy(*((sign * t, face) if s in "sn" else (face, sign * t))) for t in (lo, hi))
    return Wall(h.m, a, b, h.mats | {"dark": DARK, "red": RED, "metal": METAL}), p


def crosspiece(h, w, p):
    """A level board between the gable's rakes and a short post from it to the peak."""
    high, half, mid = p.top() - p.low, w.len / 2 + houses.OVER, w.len / 2
    z, out = h.low + p.low + high * 0.62, houses.OVER + 0.02
    reach = half * 0.38 - 0.05
    w.slab(mid - reach, mid + reach, z, z + 0.16, out, "trim", back=out - 0.1)
    w.slab(mid - 0.07, mid + 0.07, z, h.low + p.top() - 0.1, out, "trim", back=out - 0.1)


def lattice(h, w, deep):
    """Crossed white laths before the dark under the porch, free of the steps, which cover them."""
    a, b, out = 0.05, w.len - 0.05, deep - 0.22
    top, foot = h.low + h.base - 0.16, h.ground(*w.at(w.len / 2, 0, deep)[:2]) + 0.06
    w.flat(a, b, foot, top, "dark", out)
    high, step = top - foot, 0.22
    for k in range(-int(high / step) - 1, int((b - a) / step) + 1):
        s = a + k * step
        for up in (True, False):
            t0, t1 = max(0.0, a - s), min(high, b - s)
            if t1 - t0 < 0.05:
                continue
            q = [(s + t0, t0), (s + t0 + 0.055, t0), (s + t1 + 0.055, t1), (s + t1, t1)]
            ring = [w.at(min(e, b), foot + z if up else top - z, out + 0.012) for e, z in q]
            w.m.poly(ring if up else ring[::-1], w.mats["trim"])
    for z0, z1 in ((foot - 0.05, foot + 0.05), (top - 0.05, top + 0.05)):
        w.flat(a, b, z0, z1, "trim", out + 0.02)


def patterns(h, w, p):
    """Red lozenges on white in the upper windows."""
    z0 = h.low + h.base + h.storey(p) + 0.86
    for at in (0.2, 0.5, 0.8):
        c, wide, high, n, rows = w.len * at, 0.8, 1.52, 3, 5
        w.flat(c - wide / 2, c + wide / 2, z0, z0 + high, "trim", -0.03)
        for i in range(n):
            for j in range(rows):
                s, z = c - wide / 2 + wide * (i + 0.5) / n, z0 + high * (j + 0.5) / rows
                r, q = wide / n * 0.46, high / rows * 0.46
                w.m.poly([w.at(s, z - q, -0.02), w.at(s + r, z, -0.02), w.at(s, z + q, -0.02),
                          w.at(s - r, z, -0.02)], RED)  # fmt: skip


def recess(h, w, deep):
    """Cheeks and a lintel round the door, which so lies back between them."""
    s, z = w.len * 0.8, h.low + h.base
    for a, b in ((s - 0.8, s - 0.62), (s + 0.62, s + 0.8)):
        w.slab(a, b, z - 0.1, z + 2.45, deep + 0.05, "wall", back=deep - 0.4)
    w.slab(s - 0.8, s + 0.8, z + 2.27, z + 2.47, deep + 0.05, "trim", back=deep - 0.4)


def shelf(h, w, deep, high):
    """A thin awning of metal along the front of the closed porch, under the edge of its roof."""
    z = h.low + high - 0.42
    at, far = w.at, deep + 0.65
    top = [at(0, z + 0.22, deep - 0.3), at(0, z, far), at(w.len, z, far),
           at(w.len, z + 0.22, deep - 0.3)]  # fmt: skip
    for ring in (top, top[::-1]):
        w.m.poly(ring, METAL)
    w.slab(0, w.len, z - 0.09, z, far, "metal", back=far - 0.03)


def ramp(h, w, p):
    """A landing before the door and a ramp along the front, both with white rails."""
    mid, floor, wide, near = w.len / 2, h.low + h.base - 0.02, 1.25, 0.3
    ground = lambda s, o: p.z(*w.at(s, 0, o)[:2])  # noqa: E731
    a, b, far = mid + 0.9, w.len + 0.6, near + wide
    foot = ground(b, near + wide / 2) + 0.03
    at, put = w.at, w.m.poly
    put([at(a, floor, far), at(b, foot, far), at(b, foot, near), at(a, floor, near)], FLOOR)
    for o in (near, far):
        low = min(ground(a, o), ground(b, o)) - 0.3
        ring = [at(a, low, o), at(b, low, o), at(b, foot, o), at(a, floor, o)]
        put(ring if o == far else ring[::-1], w.mats["trim"])
    w.slab(mid - 0.9, a, floor - 0.8, floor, far, "trim")

    def rail(s0, z0, s1, z1, o):
        n = max(1, round((s1 - s0) / 1.6))
        z = lambda s: z0 + (z1 - z0) * (s - s0) / (s1 - s0)  # noqa: E731
        for k in range(n + 1):
            s = s0 + (s1 - s0) * k / n
            w.slab(s - 0.045, s + 0.045, z(s) - 0.1, z(s) + 1.0, o + 0.045, "trim", back=o - 0.045)
            w.flat(s - 0.045, s + 0.045, z(s) - 0.1, z(s) + 1.0, "trim", o - 0.045)
        for up, high in ((0.86, 0.08), (0.12, 0.06)):
            for side in (0.03, -0.03):
                r = [at(s0, z0 + up, o + side), at(s1, z1 + up, o + side),
                     at(s1, z1 + up + high, o + side), at(s0, z0 + up + high, o + side)
                     ]  # fmt: skip
                put(r if side > 0 else r[::-1], w.mats["trim"])
        for k in range(1, round((s1 - s0) / 0.16)):
            s = s0 + 0.16 * k
            for r in ((s - 0.02, s + 0.02), (s + 0.02, s - 0.02)):
                put([at(r[0], z(s) + 0.16, o), at(r[1], z(s) + 0.16, o), at(r[1], z(s) + 0.88, o),
                     at(r[0], z(s) + 0.88, o)], w.mats["trim"])  # fmt: skip

    for o in (near, far):
        rail(a, floor, b, foot, o)
    rail(mid + 0.6, floor, a, floor, far)


def build(m, p):
    table, road = looks.table(Path(__file__).parent.parent), p.shape("road")
    plain = fore.post
    for b in p.d["buildings"]:
        if b["id"] not in IDS:
            continue
        me, known = b["id"], table[b["id"]]
        b = looks.shaped(b, known)
        h = Yard(m, b, looks.home_mats(b, known), p.z, lambda x, y: road.distance(Point(x, y)))

        def post(house, q, kind, z, top, round_=0.14, me=me):
            plain(house, q, kind, z, top, round_)
            if me == BROWN:
                house.m.box(house.xy(*q), house.u, (0.1, 0.1), house.low + z, house.low + z + 1.0,
                            WOOD)  # fmt: skip
            elif me == LAVENDER:  # sawn brackets to both sides under the beam
                for way in (1, -1):
                    for side in (0.03, -0.03):
                        along = house.v if house.head in "we" else house.u
                        c, u = house.xy(*q), house.u if house.head in "we" else house.v
                        k = lambda d, z, c=c, u=u, along=along, way=way, side=side: (  # noqa: E731
                            c[0] + along[0] * d * way + u[0] * side,
                            c[1] + along[1] * d * way + u[1] * side, z)  # fmt: skip
                        head = house.low + top - 0.2
                        ring = [k(0.05, head), k(0.5, head), k(0.2, head - 0.17),
                                k(0.05, head - 0.5)]  # fmt: skip
                        for r in (ring, ring[::-1]):
                            house.m.poly(r, house.mats["trim"])

        fore.post = post
        try:
            with m.inferred(looks.guessed(b, known).__contains__):
                h.build(p.own.detail(Point(b["at"])))
        finally:
            fore.post = plain
        w, part = front(h)
        deep = known["porches"][0].get("deep", 1.2)
        with m.inferred():
            if me in CROSSED:
                crosspiece(h, w, part)
                lattice(h, w, deep)
            elif me == PATTERNED:
                patterns(h, w, part)
                recess(h, w, deep)
            elif me == EVERGREEN:
                shelf(h, w, deep, known["porches"][0]["height"])
                c = w.at(w.len * 0.9, 0, deep + 2.0)[:2]
                garden.cypress(m, c, p.z(*c) - 0.05, 0.85, 6.5, NEEDLES)
            elif me == RAMP:
                ramp(h, w, p)
            elif me == BUSHES:
                for s in (0.18, 0.46):
                    c = w.at(w.len * s, 0, deep + 0.95)[:2]
                    garden.bush(m, c, p.z(*c) - 0.05, 0.65, 1.15)
            elif me == STACK:  # the look's chimney, from the roof down to the ground
                x, y, _ = known["chimneys"][0]
                c = h.xy(x, y)
                m.box(c, h.u, (0.42, 0.3), p.z(*c) - 0.3, h.low + h.main.z(x, y), h.mats["chimney"])
        if h.doorway:
            if me == TAN:  # the walk goes to the stairs, which do not lie before the door
                h.doorway = [*h.doorway[:2], w.at(w.len * 0.38, 0)[:2]]
            p.homes.append((b["id"], *h.doorway))
        p.fronts += h.fronts
