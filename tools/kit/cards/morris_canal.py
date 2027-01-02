"""The scene in the picture of the card "Morris Canal" (viewer/cards.json): a boat in its two cars
on the inclined plane of Bloomfield.

usage: python tools/kit/cards/morris_canal.py OUT.glb, then render.mjs beside it
 After the drawings in the Scientific American Supplement
of February 24, 1883 (a long boat in two halves, two cars with timber sides, a stone house beside
the track, a flume on trestles) and HAER NJ-29 (12.5 ft gauge, rails that run down into the canal).
UNVERIFIED: every size but the gauge, all colours, the trees, the workers and the land."""

import math
import random
import sys
from pathlib import Path

TOWN = Path(__file__).resolve().parents[2] / "town"
sys.path[:0] = [str(TOWN), str(TOWN / "bloomfield")]

import canalboat as cb  # noqa: E402
import looks  # noqa: E402
import mesh  # noqa: E402
from shaped import Shaped  # noqa: E402

SLOPE, CREST = 1 / 11, 150  # the hill goes up to CREST metres from the water
cb.GAUGE = G = 1.905  # 12.5 ft
STONE, QUOIN = looks.material("fieldstone", "#a19882"), looks.material("limestone", "#b8b09c")
GRAVEL, GRASS = looks.paint("#9a9078", "gravel"), ("grass", "lawn", "#a8b968")
GLASS = ("glass", "window", "#2b3640")
CABLE = looks.paint("#8b8375", "metal")  # a wire rope
WATER = ("water", "canal", "#3d4a49")
HALF = 12.0  # metres: one half of the boat
AT = 5.0  # where the lower car begins, metres up the track


def smooth(a, b, v):
    t = min(1, max(0, (v - a) / (b - a)))
    return t * t * (3 - 2 * t)


def bed(y):
    return SLOPE * min(y, CREST)


def width(y):
    """Half the width of the cut: the track's, and the canal's below it."""
    return 3.1 + 6.5 * (1 - smooth(-15, 0, y))


def ground(x, y):
    off = abs(x) - width(y)
    low = bed(max(y, 0)) + 0.6 * (1 - smooth(0, 9, y)) - 0.12 * smooth(4, 9, y)
    roll = 0.25 * math.sin(x / 7.3 + 1) * math.sin(y / 9.1) + 0.9 * math.sin(x / 23) * math.sin(
        y / 31 + 2
    )
    side = smooth(3, 40, off)
    z = low + roll * side + (2.6 if x < 0 else 1.2) * side
    return z


def land(m):
    ys = (
        [-60 + 2 * k for k in range(20)]
        + [-20 + 1.0 * k for k in range(60)]
        + [40 + 4 * k for k in range(60)]
    )
    offs = [0, 0.5, 1.2, 2, 3, 4.5, 6, 8, 10, 13, 17, 22, 28, 36, 46, 60, 80, 110]
    for way in (-1, 1):
        pts, at = [], {}
        for i, y in enumerate(ys):
            for j, o in enumerate(offs):
                x = way * (width(y) + o)
                at[i, j] = len(pts)
                pts.append((x, y, ground(x, y)))
        norm = []
        for x, y, _ in pts:
            e = 0.4
            n = (ground(x - e, y) - ground(x + e, y), ground(x, y - e) - ground(x, y + e), 2 * e)
            k = math.hypot(*n)
            norm.append(tuple(v / k for v in n))
        faces = []
        for i in range(len(ys) - 1):
            for j in range(len(offs) - 1):
                a, b, c, d = at[i, j], at[i, j + 1], at[i + 1, j + 1], at[i + 1, j]
                q = [(a, b, c), (a, c, d)]
                faces += q if way > 0 else [f[::-1] for f in q]
        m.tris(pts, faces, GRASS, norm)
    s = Shaped(m, (0, 0, 0))
    for way in (-1, 1):  # walls of stone along the cut
        for y in range(-60, 9):
            a, b = [(way * width(v), v) for v in (y, y + 1)]
            za, zb = ground(*a), ground(*b)
            lo = lambda v: bed(v) - 2.4 if v < 0 else bed(v) - 0.5  # noqa: E731
            f = [(*a, lo(y)), (*b, lo(y + 1)), (*b, zb), (*a, za)]
            s.face(STONE, *(f if way < 0 else f[::-1]))
            if y > -24:
                wob = 0.03 * math.sin(7 * y)
                lowr = [
                    (*a, za - 0.02),
                    (*b, zb - 0.02),
                    (b[0] + way * 0.5, b[1], zb - 0.02),
                    (a[0] + way * 0.5, a[1], za - 0.02),
                ]
                lowr = [(x, v + (0.02 if v == y else -0.02), z) for x, v, z in lowr]
                s.bar(lowr, [(x, v, z + 0.16 + wob) for x, v, z in lowr], QUOIN)
    w = 3.1
    for y in range(-14, 200, 2):  # the bed of the track
        s.face(
            GRAVEL,
            (-w, y, bed(y) - 0.3),
            (w, y, bed(y) - 0.3),
            (w, y + 2, bed(y + 2) - 0.3),
            (-w, y + 2, bed(y + 2) - 0.3),
        )
    for y in range(-70, 2, 4):
        a, b = width(y) + 0.1, width(y + 4) + 0.1
        s.face(WATER, (-a, y, 0), (a, y, 0), (b, y + 4, 0), (-b, y + 4, 0))


def track(s):
    """`s`: y along the slope, z from the top of the rails."""
    for way in (-1, 1):
        x = way * G
        s.box((x - 0.04, x + 0.04), (-16, 150), (-0.03, 0), cb.WORN)
        s.box((x - 0.016, x + 0.016), (-16, 150), (-0.11, -0.03), cb.IRON)
        s.box((x - 0.07, x + 0.07), (-16, 150), (-0.13, -0.11), cb.IRON)
    for k in range(230):
        y = -15.6 + 0.72 * k
        odd = 0.07 * math.sin(5.1 * k)
        s.box(
            (-2.6 + odd, 2.6 + odd),
            (y - 0.13, y + 0.13),
            (-0.34, -0.13),
            (cb.OAK, cb.OAK2, cb.OAK2)[k % 3],
        )
    for k in range(24):  # rollers under the rope
        y = -9 + 6.0 * k
        if y < AT + 2 * HALF + 1:
            continue
        s.rod((-0.4, y, 0.02), (0.4, y, 0.02), 0.13, cb.IRON, 14)
        for x in (-0.5, 0.5):
            s.box((x - 0.06, x + 0.06), (y - 0.16, y + 0.16), (-0.2, 0.1), cb.OAK)
    top = AT + 2 * HALF
    s.rod((0, top - 0.3, 0.72), (0, top + 6, 0.2), 0.035, CABLE, 8)
    s.rod((0, top + 6, 0.2), (0, 149, 0.2), 0.035, CABLE, 8)


def hull(s, stern):
    """Half of the boat, its square end at the joint."""
    long = HALF - 0.15

    def half(y):
        if stern and y < 1.4:
            return 1.55 * (0.74 + 0.26 * math.sqrt(1 - ((1.4 - y) / 1.4) ** 2))
        if not stern and y > long - 2.6:
            return 1.55 * max(0.06, 1 - ((y - long + 2.6) / 2.6) ** 2.6) ** 0.5
        return 1.55

    def ring(z, grow=0.0):
        k = 0.9 + 0.1 * min(1, z / 0.35)
        ys = (
            [0, 0.3, 0.7, 1.1, 1.4, long]
            if stern
            else [0, long / 2, *(long - 2.6 + 2.6 * t for t in (0, 0.3, 0.55, 0.75, 0.9, 0.98))]
        )
        rake = 0.0 if stern else 0.14 * z / 1.9
        r = [
            ((half(y) + grow) * k, y * (1 + rake / long) - (grow if stern and not y else 0), z)
            for y in ys
        ]
        return [*r, *((-x, y, v) for x, y, v in reversed(r))]

    red = ("#a5523a", "#9c4c36", "#ab583f", "#9a4a35", "#a65540", "#9f4f38")
    zs = [0, 0.32, 0.64, 0.96, 1.28, 1.6, 1.95]
    for k in range(6):
        s.loft([ring(zs[k] + 0.014, 0.018), ring(zs[k + 1], 0.003)], looks.paint(red[k], "wood"))
    for z, t, mat in ((1.18, 0.13, cb.OAK2), (1.8, 0.2, cb.WHITE)):
        s.loft([ring(z, 0.06), ring(z + t, 0.06)], mat)
    d = 1.95
    y0, y1 = (4.3, long - 0.5) if stern else (0.6, long - 3.2)
    for x, y in (
        ((-1.24, -1.14), (y0, y1)),
        ((1.14, 1.24), (y0, y1)),
        ((-1.24, 1.24), (y0 - 0.1, y0)),
        ((-1.24, 1.24), (y1, y1 + 0.1)),
    ):
        s.box(x, y, (d, d + 0.34), cb.OAK)
    cb.DEEP = d
    cb.heap(s, (-1.14, 1.14, y0, y1))
    return d, long


def boat(s):
    lower = s.inner((0, 0.15, 0))
    d, long = hull(lower, True)
    cb.cabin(lower, True)
    for x in (-0.95, 0.95):  # two windows in the stern
        lower.box((x - 0.3, x + 0.3), (-0.1, -0.02), (1.28, 1.72), cb.WHITE)
        lower.box((x - 0.22, x + 0.22), (-0.13, -0.1), (1.34, 1.66), GLASS)
    lower.box((-0.045, 0.045), (-1.25, -0.08), (0.15, 1.5), cb.OAK2)
    lower.rod((0, -0.12, 0.1), (0, -0.12, d + 0.8), 0.07, cb.IRON)
    lower.beam((0, -0.3, d + 0.76), (0, 1.1, d + 1.0), 0.09, 0.11, cb.OAK)
    upper = s.inner((0, HALF, 0))
    d, long = hull(upper, False)
    upper.box((-0.04, 0.04), (long - 0.05, long + 0.28), (0.25, d + 0.35), cb.IRON)
    for x in (-0.6, 0.6):
        upper.box((x - 0.1, x + 0.1), (long - 2.3, long - 2.1), (d, d + 0.55), cb.OAK2)
    for k in range(4):
        cb.ring(upper, (0, long - 1.5, d + 0.07 + 0.05 * k), 0.3 - 0.015 * k, 0.035, cb.ROPE)


def house(m):
    """The plane house: two floors of stone, a roof of shingles, a chimney."""
    x0, x1, y0, y1 = 8.5, 15.0, 40.0, 47.0
    lo, z = ground(11, 40) - 0.6, ground(11, 43) + 6.6
    s = Shaped(m, (0, 0, 0))
    mid = (x0 + x1) / 2
    s.face(STONE, (x0, y0, lo), (x1, y0, lo), (x1, y0, z), (mid, y0, z + 2.6), (x0, y0, z))
    s.face(STONE, (x1, y1, lo), (x0, y1, lo), (x0, y1, z), (mid, y1, z + 2.6), (x1, y1, z))
    s.face(STONE, (x0, y1, lo), (x0, y0, lo), (x0, y0, z), (x0, y1, z))
    s.face(STONE, (x1, y0, lo), (x1, y1, lo), (x1, y1, z), (x1, y0, z))
    shingle = ("shingle", "roof", "#6d5a4d")
    for way in (-1, 1):
        ex, ez = mid + way * (x1 - mid + 0.5), z - 0.4
        f = [
            (ex, y0 - 0.5, ez),
            (ex, y1 + 0.5, ez),
            (mid, y1 + 0.5, z + 2.6),
            (mid, y0 - 0.5, z + 2.6),
        ]
        up = [(x, y, v + 0.16) for x, y, v in f]
        s.bar(f, up, cb.WHITE)
        s.face(shingle, *([(x, y, v + 0.01) for x, y, v in (up if way > 0 else up[::-1])]))
    s.box(
        (mid - 0.5, mid + 0.5),
        (y1 - 1.7, y1 - 0.8),
        (z + 1.5, z + 4.3),
        ("brick", "chimney", "#8c4a38"),
    )
    s.box((mid - 0.6, mid + 0.6), (y1 - 1.8, y1 - 0.7), (z + 4.1, z + 4.3), QUOIN)
    g = ground(11, 40)
    for x in (mid - 1.7, mid + 1.7):
        for b in (g + 1.2, g + 4.4):
            if b < g + 2 and x > mid:
                continue
            s.box((x - 0.62, x + 0.62), (y0 - 0.05, y0 + 0.02), (b - 0.1, b + 1.7), cb.WHITE)
            s.box((x - 0.5, x + 0.5), (y0 - 0.07, y0), (b, b + 1.6), GLASS)
            s.box((x - 0.03, x + 0.03), (y0 - 0.1, y0), (b, b + 1.6), cb.WHITE)
            s.box((x - 0.5, x + 0.5), (y0 - 0.1, y0), (b + 0.77, b + 0.83), cb.WHITE)
            s.box((x - 0.8, x + 0.8), (y0 - 0.14, y0), (b - 0.25, b - 0.08), QUOIN)
    s.box(
        (mid + 0.9, mid + 2.5), (y0 - 0.08, y0), (g - 0.3, g + 2.5), looks.paint("#3f5a48", "wood")
    )
    for y in (y0 + 1.8, y0 + 5.2):  # toward the track
        for b in (g + 1.5, g + 4.5):
            s.box((x0 - 0.05, x0 + 0.02), (y - 0.62, y + 0.62), (b - 0.1, b + 1.7), cb.WHITE)
            s.box((x0 - 0.07, x0), (y - 0.5, y + 0.5), (b, b + 1.6), GLASS)
            s.box((x0 - 0.1, x0), (y - 0.03, y + 0.03), (b, b + 1.6), cb.WHITE)
    for k in range(18):  # worked corners
        for x, w in ((x0, 1), (x1, -1)):
            a = (0.75, 0.45)[k % 2]
            b = lo + 0.4 * k
            if b + 0.4 < z:
                s.box(
                    sorted((x - w * 0.03, x + w * a)),
                    (y0 - 0.04, y0 + 0.3),
                    (b + 0.01, b + 0.38),
                    QUOIN,
                )
    # the flume: a trough on bents from the canal above to the house
    top = ground(11, 43) + 5.2
    s.box((11.1, 11.3), (47, 150), (top, top + 1.0), cb.OAK)
    s.box((12.9, 13.1), (47, 150), (top, top + 1.0), cb.OAK2)
    s.box((11.1, 13.1), (47, 150), (top - 0.1, top), cb.OAK2)
    for k in range(18):
        y = 49 + 5 * k
        f = ground(12, y) - 0.4
        if f > top - 0.5:
            break
        for a, b in ((10.7, 11.2), (13.5, 13.0)):
            s.beam((a, y, f), (b, y, top - 0.1), 0.24, 0.24, cb.OAK2, (0, 1, 0))
        s.box((10.8, 13.4), (y - 0.14, y + 0.14), (top - 0.35, top - 0.1), cb.OAK)


def person(m, x, y, z, coat, way=0.0, arm=0.0):
    """A plain figure, 1.7 m tall, in a hat."""
    s = Shaped(m, (x, y, z)).inner((0, 0, 0), turn=way)
    dark, skin = looks.paint("#3b3a40", "plaster"), looks.paint("#b98a68", "plaster")
    coat = looks.paint(coat, "plaster")
    for a in (-0.11, 0.11):
        s.turned(
            (a, 0, 0), (a * 0.8, 0, 0.85), [(0, 0), (0, 0.08), (0.85, 0.1), (0.85, 0)], dark, 10
        )
    s.turned(
        (0, 0, 0.78),
        (0, 0, 1.45),
        [(0, 0), (0, 0.19), (0.3, 0.18), (0.55, 0.23), (0.64, 0.16), (0.67, 0.07), (0.67, 0)],
        coat,
        14,
    )
    for a in (-1, 1):
        s.turned(
            (a * 0.23, 0, 1.36),
            (a * 0.3, 0.1 + arm, 0.85 + arm * 0.6),
            [(0, 0), (0, 0.075), (0.5, 0.055), (0.5, 0)],
            coat,
            8,
        )
    s.turned(
        (0, 0, 1.43),
        (0, 0, 1.72),
        [(0, 0), (0, 0.05), (0.05, 0.085), (0.13, 0.11), (0.22, 0.1), (0.29, 0)],
        skin,
        12,
    )
    s.turned(
        (0, 0, 1.63),
        (0, 0, 1.8),
        [(0, 0), (0, 0.21), (0.02, 0.21), (0.025, 0.12), (0.13, 0.1), (0.15, 0)],
        looks.paint("#4a3a2c", "plaster"),
        14,
    )


def trees():
    """(kind, x, y, height): ours to choose."""
    r = random.Random(11)
    out = [
        ("PinOak", -15, 48, 17),
        ("SugarMaple", -19, 30, 15),
        ("RedMaple", 24, 50, 14),
        ("PinOak", 22, 74, 18),
    ]
    for _ in range(240):
        y = r.uniform(20, 215)
        way = r.choice((-1, 1))
        x = way * r.uniform(24 if y < 110 else 15, 105)
        if all(math.hypot(x - a, y - b) > 5.5 for _, a, b, _ in out) and not (
            way > 0 and x < 30 and y < 80
        ):
            out.append(
                (
                    r.choice(("PinOak", "SugarMaple", "RedMaple", "AmericanBeech", "TulipPoplar")),
                    x,
                    y,
                    r.uniform(11, 20),
                )
            )
    return [(k, x, y, ground(x, y), h) for k, x, y, h in out]


def rows():
    """The trees as render.mjs takes them: kind, x, y, foot, height."""
    return [[k, *(round(v, 2) for v in at)] for k, *at in trees()]


def main(out):
    m = mesh.Mesh(4000, "canal", "CARD")
    land(m)
    t = Shaped(m, (0, 0, 0)).inner((0, 0, 0.12), lean=math.degrees(math.atan(SLOPE)))
    track(t)
    c = t.inner((0, AT, 0))
    cb.truck(c, -0.5, HALF - 0.15, True)
    cb.truck(c, HALF + 0.15, 2 * HALF + 0.5, True)
    for x in (-0.45, 0.45):
        c.box((x - 0.05, x + 0.05), (HALF - 0.3, HALF + 0.3), (0.72, 0.8), cb.IRON)
    boat(c.inner((0, 0, cb.SEAT)))
    house(m)
    deck = c.at(0.75, 0.9, cb.SEAT + 1.95)
    person(m, *deck, "#3f5f86", 200, 0.15)
    person(m, 5.2, 33.0, ground(5.2, 33), "#b08a3c", 150)
    person(m, -5.4, 12.0, ground(-5.4, 12), "#e0d8c4", -75)
    mesh.write_glb(m, out, {"trees": rows()}, "campus-explorer tools/kit/cards/morris_canal.py")
    print(f"{out}: {m.triangles()} triangles")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
