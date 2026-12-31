"""Three buildings with flat roofs, built by the kit from their looks, each with what was seen in
the street in 2026 and a look cannot say: the apartment house on Liberty Street with stones
at the corners of its windows, steps in its court, clipped bushes and a green sign; the restaurant
on State Street with diamond tiles, a scalloped awning and a terrace; the park building with a
mansard of dark shingles all round. UNVERIFIED: the sizes of all of it, the number of tiles, how
long the terrace is, the words on the sign."""

import math
from contextlib import contextmanager
from pathlib import Path

import build as kit
import fronts
import houseparts
import looks
import sides
from facade import Wall
from shapely.geometry import Polygon
from shapely.geometry.polygon import orient

COURT, GRILL, PARK = "786603390", "1084096935", "468475960"
IDS = (COURT, GRILL, PARK)
SEEN = []  # the walls of the court house with their windows, for the paint on one of them
GREEN, IRON = looks.paint("#4b5d38", "grass"), looks.paint("#26282a", "metal")


@contextmanager
def instead(module, name, more):
    """The kit's function `name` with `more` drawn after it."""
    old = getattr(module, name)

    def both(*args):
        old(*args)
        more(*args)

    setattr(module, name, both)
    try:
        yield
    finally:
        setattr(module, name, old)


def corners(w, a, b, c, d, arch, kind, *_):
    """A stone at each corner of a window."""
    SEEN.append((w, (a, b, c, d)))
    if kind in sides.DOORS:
        return
    for s0, s1 in ((a - 0.3, a), (b, b + 0.3)):
        for z0, z1 in ((c - 0.12, c + 0.24), (d - 0.14, d + 0.2)):
            w.flat(s0, s1, z0, z1, "sill", 0.02)


def scallops(f, q, z0, top, pier):
    """Round tongues along the lower edge of an awning."""
    a, b = pier * 0.5, f.len - pier * 0.5
    n = max(1, round((b - a) / 0.42))
    r, z, o = (b - a) / n / 2, z0 + q["z"] - q["high"] - 0.21, q["deep"]
    for k in range(n):
        c = a + r * (2 * k + 1)
        arc = [f.at(c - r * math.cos(t), z - 0.75 * r * math.sin(t), o)
               for t in (math.pi * j / 6 for j in range(7))]  # fmt: skip
        f.m.poly(arc, f.mats["cloth"])
        f.m.poly(arc[::-1], f.mats["cloth"])


def build(m, p):
    table = looks.table(Path(__file__).parents[1])
    for b in [q for q in p.d["buildings"] if q["id"] in IDS]:
        known, ring = table[b["id"]], b["body"][0][0]
        me = Polygon(ring).buffer(0)
        near = [(s, q["body"][0][1]) for q in p.d["buildings"] if q["id"] != b["id"]
                for s in [Polygon(q["body"][0][0]).buffer(0)] if s.distance(me) < 2]  # fmt: skip
        ring = list(orient(me).exterior.coords)
        look = looks.of(b, known)
        mats = {k: looks.material(*known[k]) for k in ("wall", "base") if k in known}
        mats |= {"sill": looks.paint(known.get("sill", "#d8d1bf")), "iron": IRON}
        with instead(sides, "casing", corners if b["id"] == COURT else lambda *_: None), \
                instead(fronts, "shade", scallops):  # fmt: skip
            kit.block(m, p, b, known, look, near, p.shape("road"), 2)
        with m.inferred():
            {COURT: court, GRILL: grill, PARK: mansard}[b["id"]](m, p, ring, b, known, mats)


def wall(m, ring, mats, x, y):
    """The wall whose middle is nearest to a place."""
    away = lambda e: math.hypot((e[0][0] + e[1][0]) / 2 - x, (e[0][1] + e[1][1]) / 2 - y)  # noqa: E731
    a, b = min(zip(ring, ring[1:], strict=False), key=away)
    return Wall(m, a, b, mats)


def stand(w, p, s, out, half, high, mat, foot=0.0):
    """A box on the ground before a wall, its long side along it."""
    c, e = w.at(s, 0, out)[:2], w.at(s + 1, 0, out)[:2]
    z = p.z(*c)
    w.m.box(c, (e[0] - c[0], e[1] - c[1]), half, z + foot - (0.2 if not foot else 0), z + high, mat)


def painted(b):
    """The pale paint on the front half of the wall to the east (seen in the street, 2026)."""
    pale, east = looks.paint("#e6d9d1"), max(w.at(0, 0)[0] for w, _ in SEEN)
    for w in {(w.at(0, 0), w.at(w.len, 0)): w for w, _ in SEEN}.values():
        (x0, y0), (x1, y1) = w.at(0, 0)[:2], w.at(w.len, 0)[:2]
        if w.len < 8 or max(x0, x1) < east - 1.5 or abs(y1 - y0) < 3 * abs(x1 - x0) or y1 < y0:
            continue
        w.mats = w.mats | {"pale": pale}
        holes = {q for v, q in SEEN if v.at(0, 0)[:2] == (x0, y0)}
        holes = [(a - 0.32, b1 + 0.32, c - 0.16, d + 0.34) for a, b1, c, d in holes]
        houseparts.coat(w, 0.0, w.len / 2, b["low"] + 1.6, b["body"][0][1] - 1.1, holes, "pale")
    SEEN.clear()


def court(m, p, ring, b, known, mats):
    painted(b)
    back = wall(m, ring, mats, 272.4, -106.1)
    for k in range(8):  # up to the door over the half basement
        back.slab(back.len / 2 - 1.3, back.len / 2 + 1.3, b["low"] - 0.3, b["low"] + 1.5 - 0.19 * k,
                  1.2 + 0.3 * k, "sill")  # fmt: skip
    for x, y in ((261.7, -115.6), (281.2, -117.4)):
        w = wall(m, ring, mats, x, y)
        n = round((w.len - 1) / 1.5)
        for k in range(n):
            stand(w, p, 0.5 + (w.len - 1) * (k + 0.5) / n, 1.3, (0.55, 0.5), 0.9, GREEN)
    board = looks.paint("#2f5a3c", "metal")
    for s in (0.9, 2.3):
        stand(back, p, s, 9.6, (0.04, 0.04), 1.5, IRON)
    stand(back, p, 1.6, 9.6, (0.8, 0.05), 1.45, board, 0.7)


def grill(m, p, ring, b, known, mats):
    tile = looks.paint("#b0603c")
    for (x, y), free in (((-108.9, -106.4), (0.33, 0.67)), ((-95.9, -98.6), (2, 2))):
        w = wall(m, ring, mats, x, y)
        n = round((w.len - 2.4) / 1.5)
        for k in range(n + 1):
            s, z = 1.2 + (w.len - 2.4) * k / n, b["low"] + 3.5
            if not free[0] < s / w.len < free[1]:
                around = ((0, -0.27), (0.27, 0), (0, 0.27), (-0.27, 0))
                m.poly([w.at(s + i, z + j, 0.03) for i, j in around], tile)
    w = wall(m, ring, mats, -96.5, -121.3)  # the terrace, at the right seen from State Street
    long, deep, n = 12.0, 3.2, 5
    brick, floor = looks.material("brick", "#8b4a3b"), looks.paint("#a9a297")
    for k in range(n):
        stand(w, p, long * (k + 0.5) / n, deep / 2, (long / n / 2, deep / 2), 1.0, floor)
        stand(w, p, long * (k + 0.5) / n, deep, (long / n / 2, 0.15), 1.25, brick)
        for up in (1.45, 1.83):
            stand(w, p, long * (k + 0.5) / n, deep, (long / n / 2, 0.02), up + 0.05, IRON, up)
        for j in range(1, 16):
            stand(w, p, long * (k + j / 16) / n, deep, (0.01, 0.01), 1.85, IRON, 1.25)
    for k in range(n + 1):
        stand(w, p, long * k / n, deep, (0.24, 0.24), 2.1, brick)
        stand(w, p, long * k / n, deep, (0.29, 0.29), 2.19, looks.paint("#d8d1bf"), 2.1)


def mansard(m, p, ring, b, known, mats):
    """The steep dark roof from an edge before the walls up to the flat deck."""
    pts, n = ring[:-1], len(ring) - 1
    out = []
    for i in range(n):
        a, v, c = pts[i - 1], pts[i], pts[(i + 1) % n]
        n1, n2 = (((e[1] - d[1]) / math.dist(d, e), (d[0] - e[0]) / math.dist(d, e))
                  for d, e in ((a, v), (v, c)))  # fmt: skip
        k = 1 + n1[0] * n2[0] + n1[1] * n2[1]
        out.append(((n1[0] + n2[0]) / k, (n1[1] + n2[1]) / k))
    line = lambda d, z: [(v[0] + o[0] * d, v[1] + o[1] * d, z)  # noqa: E731
                         for v, o in zip(pts, out, strict=True)]  # fmt: skip
    top, foot = b["body"][0][1] + 0.02, b["low"] + 2.7
    roof, edge = ("shingle", "roof_" + known["roof"][1:], known["roof"]), looks.paint(known["trim"])
    walls, under = line(0, foot), line(0.75, foot)
    fascia, high = line(0.75, foot + 0.16), line(0, top)
    for low, up, mat in ((walls, under, edge), (under, fascia, edge), (fascia, high, roof)):
        for i in range(n):
            j = (i + 1) % n
            m.poly([low[i], low[j], up[j], up[i]], mat)
