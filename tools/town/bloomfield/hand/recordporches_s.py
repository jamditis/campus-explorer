"""Wooden houses that the kit builds from their looks, each with the one part that no look can say:
a fieldstone wall with a round arch before the door (two houses), porches round a corner in one
piece, one of them with a round roof on the corner, a porch with paired columns and a closed
railing, a round arched hood on consoles, lattice under a round hood, a garage door under a low
window, a chimney outside its gable, windows in two pointed dormers, a long dormer with two windows
apart and rafter ends, lattice between paired posts, a round arch in the gable of a hood, shutters
beside an arched attic window, a walk of red brick.
Sources: Glen Ridge nomination, 1978-80; seen in the street, 2020 to 2026.
Three outlines of the plan hold two houses each (`TWO`): their looks say `split`.
UNVERIFIED: the sizes of all, and where these sources are silent."""

import math
from pathlib import Path

import houses
import looks
import porches as fore
import sides
from facade import Wall
from openings import Face, arch
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
from shapes import cdt

# id: how far the stone stands out, half its width, the arch's radius and spring over the floor,
# and the radius of the small arches at the ends (None: closed)
STONE = {
    "s-506_-34": (1.6, 2.2, 1.15, 1.3, 0.5),
    "s-486_-45": (1.3, 2.55, 1.35, 1.15, None),
}
LSHAPE, PAIRED, HOOD = "s-631_-80", "s-573_-130", "s-606_-52"
CORNER, LATTICE, LOW, STACK = "s-568_-14", "s-543_-143", "s-481_-112", "s-575_-74"
BRICK, ARCHED, POSTS, ATTIC = "s-532_-95", "s-589_-118", "s-557_-86", "s-592_-28"
TWO = (BRICK, ARCHED, STACK)
IDS = (*STONE, LSHAPE, PAIRED, HOOD, CORNER, LATTICE, LOW, POSTS, ATTIC, *TWO)


def deck(h, x0, x1, y0, y1):
    """The floor of a porch on its foundation."""
    ring = [h.xy(*q) for q in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    foot, top = min(h.ground(*q) for q in ring) - 0.3, h.low + h.base
    h.m.prism(ring, foot, top - 0.12, h.mats["base"], top=False)
    h.m.prism(ring, top - 0.12, top, h.mats["floor"], bottom=True)
    h.fronts.append(ring)


def stone(h):
    """A fieldstone wall up to the next floor, with one round arch to the street."""
    m, wall = h.m, h.wall_line(h.main, "e")
    run, half, wide, spring, small = STONE[h.row["id"]]
    x1, thick, head = wall + run, 0.32, h.base + spring + wide + 0.35
    mid = min(h.groups[0][0], h.extent["e"][1] - half)
    y0, y1 = mid - half, mid + half
    deck(h, wall, x1, y0, y1)
    mats = h.mats | {"wall": h.mats["pier"], "ring": looks.material("limestone", "#a3947f")}
    ends = [(run / 2, small, 0.72)] if small else []
    sides_ = {
        "e": ((x1, y0), (x1, y1), [(h.groups[0][0] - y0, wide, 0.0)]),
        "s": ((wall, y0), (x1, y0), ends),
        "n": ((x1, y1), (wall, y1), ends),
    }
    for s, (a, b, holes) in sides_.items():
        long, out = math.dist(a, b), fore.OUT[s]
        z = h.low + h.base
        cuts = [arch(t, r, z + sill, z + spring + r) for t, r, sill in holes]
        cuts = [[(t, max(q, z + 0.001)) for t, q in c] for c in cuts]
        shape = Polygon([(0, z), (long, z), (long, h.low + head), (0, h.low + head)])
        for c in cuts:
            shape = shape.difference(Polygon(c))
        w = Face(m, h.xy(*a), h.xy(*b), mats)
        w.sheet(shape, "wall")
        for c in cuts:
            w.rim(Polygon(c), "wall", -thick, 0.0)
        back = [(q[0] - out[0] * thick, q[1] - out[1] * thick) for q in (b, a)]
        Face(m, h.xy(*back[0]), h.xy(*back[1]), mats).sheet(
            Polygon(
                [(long - t, q) for t, q in shape.exterior.coords],
                [[(long - t, q) for t, q in i.coords] for i in shape.interiors],
            ),
            "wall",
        )
        for t, r, sill in holes:  # the ring of dressed stones, with their joints
            n = 13 if r > 0.6 else 7
            for k in range(n):
                c, d = (math.pi * (k + e) / n for e in (0.06, 0.94))
                deep = r + (0.38 if r > 0.6 else 0.22)
                pts = [(r, c), (deep, c), (deep, d), (r, d)]
                m.poly(
                    [w.at(t + q * math.cos(v), z + spring + q * math.sin(v), 0.04) for q, v in pts],
                    mats["ring"],
                )
            if sill:
                w.slab(t - r - 0.08, t + r + 0.08, z + sill - 0.1, z + sill, 0.06, "ring")
    roof = houses.Part([wall, x1 + 0.35, y0 - 0.35, y1 + 0.35, "shed_w", head, 0.17])
    roof.over["w"] = 0.0
    h.roof(roof)
    for a, b in (((wall, y0), (x1, y0)), ((x1, y1), (wall, y1))):  # up to the roof that leans
        h.face([(*a, head), (*b, head), (*b, roof.z(*b)), (*a, roof.z(*a))], "pier")
    h.face(
        [
            (wall, y1, head - 0.06),
            (x1, y1, head - 0.06),
            (x1, y0, head - 0.06),
            (wall, y0, head - 0.06),
        ],
        "trim",
    )
    fore.steps(h, (x1, h.groups[0][0]), "e", 0.8)


def lshape(h):
    """One deck, one roof and one railing round the corner, and steps only before the door. Drawn
    for
    a front to the east with the other arm on the south; `k` = -1 turns it half round, to the west
    and the north. The arms end where the scan has them."""
    k = 1 if h.head == "e" else -1
    name = dict(zip("esnw", "esnw" if k > 0 else "wnse", strict=True))
    turn = lambda *q: (k * q[0], k * q[1], *q[2:])  # noqa: E731
    line = lambda s: k * h.wall_line(h.main, name[s])  # noqa: E731
    face = lambda pts, mat: h.face([turn(*q) for q in pts], mat)  # noqa: E731

    # noqa: E731
    def floor(a, b, c, d):
        return deck(h, *(sorted((k * a, k * b)) + sorted((k * c, k * d))))

    xw, yw = line("e"), line("s")
    if h.row["id"] == LSHAPE:
        run, low, up, x0, y1, gable = 2.35, 3.3, 0.23, 8.0, line("n") + 0.25, True
    else:
        run, low, up, x0, y1, gable = 2.6, 3.5, 0.25, -9.0, line("n"), False
    x1, y0 = xw + run, yw - run
    xf, yf, xb, ye = x1 - 0.25, y0 + 0.25, x0 + 0.25, y1 - 0.25
    floor(xw, xf, yf, ye)
    floor(xb, xw, yf, yw)
    top, door = low + up * run, k * h.sign(h.head) * h.groups[0][0]
    face([(x1, y0, low), (x1, y1, low), (xw, y1, top), (xw, yw, top)], "roof")
    face([(x0, y0, low), (x1, y0, low), (xw, yw, top), (x0, yw, top)], "roof")
    foot = low - 0.2
    edge = [(x0, y0), (x1, y0), (x1, y1)]
    for a, b in zip(edge, edge[1:], strict=False):
        face([(*a, foot), (*b, foot), (*b, low), (*a, low)], "trim")
    # both ends closed from the beam up to the roof
    face([(x0, yw, foot), (x0, y0, foot), (x0, y0, low), (x0, yw, top)], "trim")
    face([(x1, y1, foot), (xw, y1, foot), (xw, y1, top), (x1, y1, low)], "trim")
    z = low - 0.12
    face([(xw, y1, z), (x1, y1, z), (x1, y0, z), (xw, y0, z)], "trim")
    face([(x0, yw, z), (xw, yw, z), (xw, y0, z), (x0, y0, z)], "trim")
    if gable:
        a, b, peak, x = door - 1.45, door + 1.45, low + 1.4, x1 + 0.06
        face([(x, a, foot), (x, b, foot), (x, b, low), (x, door, peak), (x, a, low)], "trim")
        face([(x, door, peak), (xw, door, peak), (xw, a, low), (x, a, low)], "roof")
        face([(x, b, low), (xw, b, low), (xw, door, peak), (x, door, peak)], "roof")
    else:  # the round roof on the corner
        cx, cy, r, n = xw + run / 2 + 0.35, yw - run / 2 - 0.35, 1.75, 20
        ring = [
            (cx + r * math.cos(math.tau * i / n), cy + r * math.sin(math.tau * i / n))
            for i in range(n)
        ]
        for a, b in zip(ring, [*ring[1:], ring[0]], strict=True):
            face([(*a, foot), (*b, foot), (*b, low + 0.03), (*a, low + 0.03)], "trim")
            face([(*a, low + 0.03), (*b, low + 0.03), (cx, cy, low + 1.7)], "roof")
        face([(*q, foot) for q in ring[::-1]], "trim")
    head, spec = (lambda *q: low - 0.1), {"posts": "turned"}
    way = [(door - yf, 1.1)]
    cuts, gates = fore.spaced(ye - yf, way, way, 2.5)
    even = lambda n, j: [n * i / j for i in range(j + 1)]  # noqa: E731
    side = lambda a, b, s, c, g: fore.bay(  # noqa: E731
        h, (turn(*a), turn(*b)), name[s], c, g, h.base, head, spec
    )
    side((xf, yf), (xf, ye), "e", cuts, gates)
    side((xb, yf), (xf, yf), "s", even(xf - xb, 4), ())
    side((xf, ye), (xw, ye), "n", even(xf - xw, 1), ())
    side((xb, yw), (xb, yf), "w", even(yw - yf, 1), ())
    fore.steps(h, turn(xf, door), h.head, 0.95)


def paired(h):
    """Two columns side by side at each place of the kit's porch, and boards for its railing."""
    spec, s = h.row["porch"], h.head
    p = houses.Part(fore.rect(h, spec, s))
    axis, way, sign = (0, 1) if s in "sn" else (1, 0), fore.OUT[s], h.sign(s)
    lo, hi = sorted(sign * k for k in ((p.x0, p.x1) if s in "sn" else (p.y0, p.y1)))
    lo, hi = lo + 0.25, hi - 0.25
    face, wall = h.face_of(p, s) - sum(way) * 0.37, h.wall_line(h.main, s)
    spot = lambda t, d: (sign * t, d) if s in "sn" else (d, sign * t)  # noqa: E731
    ways = [(t - lo, half) for t, half in h.groups]
    cuts, gates = fore.spaced(hi - lo, ways, ways, 3.4)
    along, across = (h.u, h.v) if axis[0] == 0 else (h.v, h.u)
    for t in cuts:
        t = min(max(t, 0.42), hi - lo - 0.42)
        # beside the steps the pair stands on the far side, so the way in stays free
        for d in (-0.2, 0.2):
            fore.post(
                h, spot(lo + t + d, face), "round", h.base + 0.8, p.z(*spot(lo + t, face)) - 0.1
            )
    z0, z1 = h.low + h.base, h.low + h.base + 0.8

    def closed(c, line, half):
        h.m.box(h.xy(*c), line, (half, 0.17), z0, z1 - 0.06, h.mats["wall"])
        h.m.box(h.xy(*c), line, (half + 0.03, 0.22), z1 - 0.06, z1, h.mats["trim"], bottom=True)

    for k, (a, b) in enumerate(zip(cuts, cuts[1:], strict=False)):
        if k not in gates:
            closed(spot(lo + (a + b) / 2, face), along, (b - a) / 2)
    for t in (lo + 0.17, hi - 0.17):
        closed(spot(t, (face + wall) / 2), across, abs(face - wall) / 2)


def hood(h):
    """A half round roof on two consoles over the door."""
    s, (t, _) = h.head, h.groups[0]
    lo, hi = h.extent[s]
    p = h.owner(s, t, 1)
    line, sign = h.wall_line(p, s), h.sign(s)
    spot = lambda q: (sign * q, line) if s in "sn" else (line, sign * q)  # noqa: E731
    w = Wall(h.m, h.xy(*spot(lo)), h.xy(*spot(hi)), h.mats)
    t, z, deep, r = t - lo, h.low + h.base + 2.3, 0.95, 0.88
    at, put, trim, n = w.at, h.m.poly, h.mats["trim"], 12
    arc = [(math.cos(math.pi * k / n), math.sin(math.pi * k / n)) for k in range(n + 1)]
    for (a, c), (b, d) in zip(arc, arc[1:], strict=False):
        o = [at(t + a * r, z + c * r, deep), at(t + b * r, z + d * r, deep)]
        i = [
            at(t + a * (r - 0.13), z + c * (r - 0.13), deep),
            at(t + b * (r - 0.13), z + d * (r - 0.13), deep),
        ]
        back = [at(t + a * r, z + c * r), at(t + b * r, z + d * r)]
        deepin = [
            at(t + a * (r - 0.13), z + c * (r - 0.13)),
            at(t + b * (r - 0.13), z + d * (r - 0.13)),
        ]
        put([o[0], back[0], back[1], o[1]], h.mats["roof"])
        put([o[0], o[1], i[1], i[0]], trim)
        put([i[0], i[1], deepin[1], deepin[0]], trim)
        put(
            [
                at(t, z, 0.03),
                at(t + a * (r - 0.13), z + c * (r - 0.13), 0.03),
                at(t + b * (r - 0.13), z + d * (r - 0.13), 0.03),
            ],
            trim,
        )
    for e in (-1, 1):
        q = t + e * (r - 0.09)
        w.slab(q - 0.09, q + 0.09, z - 0.13, z, deep, "trim")
        w.slab(q - 0.07, q + 0.07, z - 0.42, z - 0.13, 0.55, "trim")
        w.slab(q - 0.07, q + 0.07, z - 0.72, z - 0.42, 0.25, "trim")


def pointed(h):
    """The porch round its corner, and a window in each of the two tall dormers."""
    lshape(h)
    for p in h.solids:
        if p.low == 8.9:
            a, b = p.side("w")
            w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats)
            sides.flat_window(w, w.len / 2, h.low + 7.75, 0.9, 1.3, h.look)


def lattice(h):
    """Lattice between the wall and the front of the round hood, at both sides of the door."""
    s, (t, _), sign = h.head, h.groups[0], h.sign(h.head)
    face, away = h.wall_line(h.owner(s, t, 1), s), sum(fore.OUT[s])
    along, z = h.u if s in "ew" else h.v, h.low + h.base
    spot = lambda q, d: (sign * q, face + away * d) if s in "sn" else (face + away * d, sign * q)  # noqa: E731
    for side in (-0.93, 0.93):
        for d in (0.05, 0.93):
            h.m.box(h.xy(*spot(t + side, d)), along, (0.05, 0.05), z, z + 2.4, h.mats["trim"])
        for k in range(1, 6):
            c = h.xy(*spot(t + side, 0.05 + 0.88 * k / 6))
            h.m.box(c, along, (0.015, 0.012), z + 0.1, z + 2.35, h.mats["trim"])
        for k in range(15):
            c = h.xy(*spot(t + side, 0.49))
            h.m.box(c, along, (0.42, 0.015), z + 0.1 + 0.155 * k, z + 0.13 + 0.155 * k,
                    h.mats["trim"], bottom=True)  # fmt: skip


def low_garage(h):
    """A garage door at the ground under the wide window of the low part."""
    s = h.head
    lo, hi = h.extent[s]
    t = lo + (hi - lo) * 0.905
    p = h.owner(s, t, 1)
    a, b = p.side(s)
    w, t = Wall(h.m, h.xy(*a), h.xy(*b), h.mats), t - h.line(p, s)[0]
    half = min(1.1, t - 0.08, w.len - t - 0.08)
    foot, top = h.ground(*w.at(t, 0, 0.3)[:2]), h.low + h.base + 1.25
    w.slab(t - half - 0.08, t + half + 0.08, foot - 0.2, top + 0.1, 0.04, "trim")
    w.slab(t - half, t + half, foot - 0.2, top, 0.07, "garage")
    for k in (1, 2, 3):
        z = foot + (top - foot) * k / 4
        w.flat(t - half, t + half, z, z + 0.025, "trim", 0.075)


def stack(h):
    """The brick chimney outside the left gable, broad at its foot."""
    for half, top in (((0.36, 0.75), 3.2), ((0.32, 0.45), 11.9)):
        c = h.xy(0.12, 7.4)
        foot = h.ground(*c) - 0.3
        h.m.box(c, h.u, half, foot, h.low + top, h.mats["chimney"])


def long_dormer(h):
    """The chimney outside the gable; in the long dormer two windows well apart, each with its own
    shutters, and the ends of the rafters under its eave."""
    stack(h)
    x0, x1, y0, y1, s, top = h.dormer_row(h.look["dormers"][0])
    q = houses.Part([x0, x1, y0, y1, "flat", 0, 0])
    a, b = q.side(s, inset=False)
    w, eave = Wall(h.m, h.xy(*a), h.xy(*b), h.mats), h.low + top - 0.35
    wide, tall, z = 1.1, 1.0, eave - 1.22
    for t in (w.len * 0.27, w.len * 0.75):
        sides.flat_window(w, t, z, wide, tall, h.look)
        for e in (-1, 1):
            c = t + e * (wide / 2 + 0.36)
            w.slab(c - 0.22, c + 0.22, z - 0.05, z + tall + 0.05, 0.06, "shutter")
    w.slab(-0.12, w.len + 0.12, eave - 0.03, eave + 0.05, 0.36, "trim")
    h.m.poly([w.at(-0.12, eave + 0.06, 0.36), w.at(w.len + 0.12, eave + 0.06, 0.36),
              w.at(w.len + 0.12, eave + 0.1), w.at(-0.12, eave + 0.1)], h.mats["roof"])  # fmt: skip
    for k in range(9):
        t = 0.1 + (w.len - 0.2) * k / 8
        w.slab(t - 0.04, t + 0.04, eave - 0.13, eave - 0.03, 0.31, "trim")


def lattice_posts(h):
    """Lattice between the two slender posts at each place along the front of the kit's porch."""
    s = h.head
    p = next(p for p in h.parts if p not in h.solids)
    x0, x1, y0, y1 = p.x0 + 0.25, p.x1 - 0.25, p.y0 + 0.25, p.y1 - 0.25
    a, b = {"s": ((x0, y0), (x1, y0)), "e": ((x1, y0), (x1, y1)),
            "n": ((x1, y1), (x0, y1)), "w": ((x0, y1), (x0, y0))}[s]  # fmt: skip
    long, begin = math.dist(a, b), h.sign(s) * a[0 if s in "sn" else 1]
    ways = [(t - begin, half) for t, half in h.groups]
    free = [(t, half + fore.PAIR + 0.05) for t, half in ways]
    cuts, _ = fore.spaced(long, free, ways, 2.5)
    w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats)
    z0, clear = h.low + h.base + 0.1, fore.PAIR - 0.07
    z1 = h.low + p.z(*a) - 0.3
    n = round((z1 - z0) / 0.2)
    for t in fore.middles(cuts, long, {"pairs": True}):
        for out in (-0.105, -0.135):  # seen from the street and from the porch
            for k in range(n):  # the laths cross
                e, f = z0 + (z1 - z0) * k / n, z0 + (z1 - z0) * (k + 1) / n
                for c, d in ((-clear, clear), (clear, -clear)):
                    u = 0.022
                    ring = [(t + c, e - u), (t + d, f - u), (t + d, f + u), (t + c, e + u)]
                    ring = ring if (d > c) == (out > -0.12) else ring[::-1]
                    h.m.poly([w.at(q, z, out) for q, z in ring], h.mats["trim"])


def arched_hood(h):
    """The hood over the west house's door: a gable on brackets with a round arch cut into it."""
    s, sign = h.head, h.sign(h.head)
    lo, hi = h.extent[s]
    at = lo + (hi - lo) * 0.7037
    mid = min((t for t, _ in h.groups), key=lambda t: abs(t - at))
    line = h.wall_line(h.owner(s, mid, 1), s)
    spot = lambda t: (sign * t, line) if s in "sn" else (line, sign * t)  # noqa: E731
    w = Face(h.m, h.xy(*spot(lo)), h.xy(*spot(hi)), h.mats)
    t, z, half, deep, r = mid - lo, h.low + h.base + 2.3, 1.12, 1.0, 0.8
    peak, foot = z + 1.3, z + 0.16
    bow = [(t + r * math.cos(math.pi * k / 14), z + r * math.sin(math.pi * k / 14))
           for k in range(15)]  # fmt: skip
    gable = Polygon([(t - half, z), (t + half, z), (t + half, foot), (t, peak), (t - half, foot)])
    front = gable.difference(Polygon([(t + r, z - 0.01), *bow, (t - r, z - 0.01)]))
    w.sheet(front, "trim", deep)
    w.rim(front, "trim", deep)
    over = 0.1
    for e in (-1, 1):  # the two slopes, a little past the gable, and the boards at their ends
        low = (t + e * (half + over), foot - over * (peak - foot) / half)
        a, b = (low, (t, peak)) if e > 0 else ((t, peak), low)
        up = [(q, v + 0.05) for q, v in (a, b)]
        h.m.poly([w.at(*up[0], deep + over), w.at(*up[0]), w.at(*up[1]),
                  w.at(*up[1], deep + over)], h.mats["roof"])  # fmt: skip
        h.m.poly([w.at(*q, deep + over) for q in (b, a, *up)], h.mats["trim"])
        fore.bracket(w, t + e * (half - 0.08) - 0.04, z, deep * 0.8)


def attic_shutters(h):
    """A small shutter at each side of the arched window in the front gable."""
    s, p = h.head, h.main
    a, b = p.side(s)
    w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats)
    lo, hi = h.extent[s]
    at, _, more = h.look["windows"]["front"]["attic"][0]
    t, half = lo + (hi - lo) * at - h.line(p, s)[0], more["w"] / 2
    z = h.low + p.low + more["sill"]
    for e in (-1, 1):
        c = t + e * (half + 0.12 + 0.17)
        w.slab(c - 0.17, c + 0.17, z - 0.05, z + more["h"] - half + 0.12, 0.06, "shutter")


def brick_walk(m, p, h):
    """The straight walk of red brick from the foot of the east house's steps to the pavement; the
    kit finds no way for one there."""
    s, sign = h.head, h.sign(h.head)
    lo, hi = h.extent[s]
    t = min((t for t, _ in h.groups), key=lambda t: abs(t - lo - (hi - lo) * 0.7327))
    line, away = h.wall_line(h.owner(s, t, 1), s), sum(fore.OUT[s])
    spot = lambda d: h.xy(*((sign * t, line + away * d) if s in "sn" else  # noqa: E731
                            (line + away * d, sign * t)))  # fmt: skip
    pave = p.shape("pave")
    ray = LineString([spot(1.5), spot(24.0)])
    hit = ray.intersection(pave)
    if hit.is_empty:
        return
    far = LineString([spot(1.5), spot(1.6 + Point(spot(1.5)).distance(hit) + 0.5)])
    stops = [pave, p.shape("road"), *(Polygon(q).buffer(0) for q in h.fronts)]
    left = far.buffer(0.6, cap_style="flat").difference(unary_union(stops))
    red = looks.material("brick", "#97503f")
    for g in getattr(left, "geoms", [left]):
        for f in cdt(g.segmentize(1.0)) if g.geom_type == "Polygon" else ():
            m.poly([(x, y, p.z(x, y) + 0.04) for x, y in f], red)


def prepared(b):
    """The row of a house without the part that is made here."""
    says, more = dict(b["says"]), {}
    if b["id"] in STONE:
        says["porches"] = [q for q in says["porches"] if q.get("side", "front") != "front"]
    elif b["id"] in (LSHAPE, CORNER):
        says["porches"] = [{"kind": "none"}]
    elif b["id"] == PAIRED:
        more["porch"] = says["porches"][0]
        says["porches"] = [more["porch"] | {"posts": "none", "rail": False}]
    elif b["id"] == HOOD:
        says["porches"] = [q | {"hood": False} for q in says["porches"]]
    elif b["id"] == STACK:  # so many that none fits: they are made here
        says["dormers"] = [q | {"windows": 99} for q in says["dormers"]]
    elif b["id"] == ARCHED:
        says["porches"] = [q | {"hood": False} for q in says["porches"]]
    return b | more | {"says": says}


def build(m, p):
    table, road = looks.table(Path(__file__).parent.parent), p.shape("road")
    made = dict.fromkeys(STONE, stone) | {
        LSHAPE: lshape,
        PAIRED: paired,
        HOOD: hood,
        CORNER: pointed,
        LATTICE: lattice,
        LOW: low_garage,
        STACK: long_dormer,
        POSTS: lattice_posts,
        ARCHED: arched_hood,
        ATTIC: attic_shutters,
    }
    for b in p.d["buildings"]:
        if b["id"] not in IDS:
            continue
        known = table[b["id"]]
        mats = looks.home_mats(b, known)
        if b["id"] == LOW:
            mats["chimney"] = looks.material("stucco", "#ddd4bb")
        if b["id"] in (LSHAPE, CORNER):
            mats["steps"] = looks.material("concrete", "#e4e1d8")
        h = houses.House(m, prepared(b), mats, p.z, lambda x, y: road.distance(Point(x, y)))
        if b["id"] in (*STONE, LSHAPE, CORNER):
            h.sill_steps = lambda groups: None  # the steps lie before the porch made here
        guess = looks.guessed(b, known)
        with m.inferred(guess.__contains__):
            h.build(p.own.detail(Polygon(b["body"][0][0])))
        if b["id"] in made:
            with m.inferred():
                made[b["id"]](h)
        if b["id"] == BRICK:
            with m.inferred():
                brick_walk(m, p, h)
        if h.doorway:
            p.homes.append((b["id"], *h.doorway))
        p.fronts += h.fronts
