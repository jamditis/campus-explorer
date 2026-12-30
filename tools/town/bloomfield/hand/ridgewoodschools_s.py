"""The two brick schools of Glen Ridge with tiled roofs: the Ridgewood Avenue School (1900, the wing
in the north 1915) and the Central School of 1925 at High Street.

From the Glen Ridge nomination (1978-80): the Ridgewood Avenue School is an H of three floors and an
attic, of brick and stone in the manner of the Italian Renaissance, with hipped roofs of clay tile
on a bracketed box cornice, round-arched window recesses on the second floor of the flanking wings,
chimneys with stone quoins, an entrance arcade with a balustrade, and flat additions in the north
that close a court. The Central School has two floors, corner quoins, round-headed windows with
label hoods, repeated in bands on the front of its wings, corbelled chimneys and a wide overhang.
Outlines and heights are from the plan, roofs, courts, dormers and chimneys from the 2020 aerial.
The Ridgewood Avenue front is after a photograph,
https://commons.wikimedia.org/wiki/File:Glen_Ridge_School.JPG
(buff brick, open arcade of five arches with the carved name, windows and blind lunettes of the
wings, dark brackets, tiles, dormers, stacks with panels of red brick).
UNVERIFIED: all sides that it does not show (the later additions, the court, the back, the north
side), how many windows a row has there, the door's leaves; and all colours of the Central
School."""

import math

import fronts
import houses
import letters
import looks
import sides
from facade import Wall
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

RIDGEWOOD, CENTRAL = "288998225", "289098555"
IDS = {RIDGEWOOD, CENTRAL}
SIDES = ["front", "right", "back", "left"]
BRICK, BRICK2, STONE = "#c39d6a", "#93634b", "#d8cfbb"
TILE = {RIDGEWOOD: "#875546", CENTRAL: "#a07a68"}
DECK = ("roof", "roof_4a4e53", "#4a4e53")


class Site:
    """A building's own frame: x along one side, y to the left of it, heights over `low`."""

    def __init__(self, m, p, at, turn, low, tile, brick):
        self.m, self.p, self.at, self.u, self.low, self.tile = m, p, at, turn, low, tile
        self.v = (-turn[1], turn[0])
        self.mats = looks.mats(
            "brick", brick, STONE, "#3a3a3c", "#e9e5da", ("limestone", "#b8ae9b")
        )
        self.mats |= {
            "stone": looks.paint(STONE),
            "roof": ("rooftile", "roof_" + tile[1:], tile),
            "door": looks.paint("#4a3226", "metal"),
        }
        self.brick, self.pale = brick, ["limestone", "#b8ae9b"]
        self.sash = "#e9e5da"
        if brick == BRICK:
            self.pale, self.sash, pale = ["brick", BRICK], "#a88a5c", looks.paint("#e8dac0")
            self.mats |= {
                "base": self.mats["wall"],
                "sill": looks.paint("#cdbea0"),
                "stone": pale,
                "trim": pale,
                "frame": looks.paint(self.sash, "metal"),
                "dark": looks.paint("#5b4e39"),
                "soffit": looks.paint("#85775a"),
                "fascia": looks.paint("#d8cda6"),
                "red": looks.material("brick", "#a5523c"),
                "ink": looks.paint("#7d705a"),
            }

    def xy(self, x, y):
        a, u, v = self.at, self.u, self.v
        return (a[0] + u[0] * x + v[0] * y, a[1] + u[1] * x + v[1] * y)

    def way(self, x, y):
        return (self.u[0] * x + self.v[0] * y, self.u[1] * x + self.v[1] * y)

    def block(self, ring, top, look, crown=None, front=(-1, 0), foot=None, bare=False):
        """A body with a flat roof behind a parapet, or with a crown of tiles (`run`, `rise`)."""
        from build import roof

        ring = list(Polygon(ring).exterior.coords)
        ring = ring if Polygon(ring).exterior.is_ccw else ring[::-1]
        out = [self.xy(*q) for q in ring]
        base = self.low if foot is None else self.low + foot
        look = {"parapet": 0.0 if crown or bare else 0.5} | look
        if bare:
            look = {"cornices": []} | look
        elif not crown:
            look = {"cornices": [{"kind": "cap", "sides": SIDES}]} | look
        b = fronts.Block(self.m, out, base, self.low + top, look, self.mats, self.way(*front))
        z = self.p.z
        b.build(
            lambda s, e: [(s, e, None)],
            (lambda s, e: min(z(*s), z(*e), self.low) - 0.3)
            if foot is None
            else (lambda s, e: base),
            2,
            foot is None,
        )
        if crown:
            self.crown(ring, top, *crown)
        elif not bare:
            roof(self.m, out[:-1], self.low + top - 0.5, self.low + top, DECK, self.mats["stone"])

    def crown(self, ring, z, run, rise, over=0.75):
        """Tiles that rise from wide eaves on brackets to a flat deck."""
        put, low = self.m.poly, self.low
        at = lambda q, h: (*self.xy(*q), low + h)  # noqa: E731
        eave, deck = (
            list(Polygon(ring).buffer(d, join_style="mitre").exterior.coords)[:-1]
            for d in (over, -run)
        )
        eave = eave if Polygon(eave).exterior.is_ccw else eave[::-1]
        deck = [min(deck, key=lambda q, e=e: math.dist(q, e)) for e in eave]
        wall = [min(ring, key=lambda q, e=e: math.dist(q, e)) for e in eave]
        n = len(eave)
        for i in range(n):
            j = (i + 1) % n
            put(
                [at(eave[i], z), at(eave[j], z), at(deck[j], z + rise), at(deck[i], z + rise)],
                self.mats["roof"],
            )
            put(
                [at(eave[i], z - 0.22), at(eave[j], z - 0.22), at(eave[j], z), at(eave[i], z)],
                self.mats["stone"],
            )
            put(
                [
                    at(wall[i], z - 0.22),
                    at(wall[j], z - 0.22),
                    at(eave[j], z - 0.22),
                    at(eave[i], z - 0.22),
                ],
                self.mats["stone"],
            )
            w = Wall(self.m, self.xy(*wall[i]), self.xy(*wall[j]), self.mats)
            w.slab(0, w.len, low + z - 0.75, low + z - 0.5, 0.08, "stone", ends=False)
            k = max(1, round(w.len / 1.6))
            for s in ((q + 0.5) * w.len / k for q in range(k)):
                w.slab(s - 0.08, s + 0.08, low + z - 0.5, low + z - 0.22, over * 0.75, "stone")
        put([at(q, z + rise) for q in deck], DECK)

    def house(self, parts, look, year=1905):
        """A body with hipped or gabled tiles (houses.py)."""
        said = {
            "wall": ["brick", self.brick],
            "trim": STONE,
            "roof": self.tile,
            "roofing": "rooftile",
            "base": self.pale,
            "porches": [{"kind": "none"}],
            "door": "#4a3226",
            "heads": "none",
            "chimneys": [],
            "frame": self.sash,
        } | look
        row = {
            "id": "school",
            "at": self.at,
            "turn": self.u,
            "low": self.low,
            "parts": parts,
            "use": "school",
        }
        row |= {"storeys": look["storeys"]} if "storeys" in look else {}
        b = looks.shaped(row, said, year)
        h = houses.House(self.m, b, looks.home_mats(b, said), self.p.z, lambda x, y: 0.0)
        h.build(2)

    def belt(self, a, b, z, high=0.3, out=0.08):
        w = Wall(self.m, self.xy(*a), self.xy(*b), self.mats)
        w.slab(0, w.len, self.low + z, self.low + z + high, out, "stone")

    def quoins(self, x, y, sx, sy, z0, z1):
        """Dressed stones at a corner, long and short in turn; `sx`, `sy`: the way out of it."""
        k = 0
        while z0 + 0.45 <= z1:
            a, b = (0.42, 0.24) if k % 2 else (0.24, 0.42)
            c = (x + sx * (0.05 - a), y + sy * (0.05 - b))
            self.m.box(
                self.xy(*c), self.u, (a, b), self.low + z0, self.low + z0 + 0.4, self.mats["stone"]
            )
            z0, k = z0 + 0.45, k + 1

    def chimney(self, x, y, half, z0, z1):
        """A stack of brick with stones at its corners and a stepped head."""
        c, low = self.xy(x, y), self.low
        self.m.box(c, self.u, half, low + z0, low + z1 - 0.6, self.mats["wall"])
        for k in range(3):
            e = 0.06 * (k + 1)
            top = "stone" if k == 2 else "wall"
            self.m.box(
                c,
                self.u,
                (half[0] + e, half[1] + e),
                low + z1 - 0.6 + 0.2 * k,
                low + z1 - 0.4 + 0.2 * k,
                self.mats[top],
                bottom=True,
            )
        for i in (-1, 1):
            for j in (-1, 1):
                for k in range(int((z1 - 0.7 - z0) / 0.6)):
                    q = self.xy(x + i * (half[0] - 0.13), y + j * (half[1] - 0.13))
                    z = low + z1 - 1.0 - 0.6 * k
                    self.m.box(q, self.u, (0.16, 0.16), z, z + 0.3, self.mats["stone"], bottom=True)

    def wall(self, a, b):
        return Wall(self.m, self.xy(*a), self.xy(*b), self.mats)

    def eave(self, a, b, mitre=(1, 1), free=None):
        """A box eave along the wall from a to b: fascia, soffit, a dark frieze, brackets in pairs
        on the spans `free` of it. `mitre`: how each end goes on, 1 round a corner, -1 into one."""
        w, low = self.wall(a, b), self.low
        s0, s1 = -OVER * mitre[0], w.len + OVER * mitre[1]
        put, at = self.m.poly, w.at
        z0, z1 = low + SOFFIT, low + EAVE
        put(
            [at(s0, z0, OVER), at(s1, z0, OVER), at(s1, z1, OVER), at(s0, z1, OVER)],
            self.mats["fascia"],
        )
        put([at(0, z0), at(w.len, z0), at(s1, z0, OVER), at(s0, z0, OVER)], self.mats["soffit"])
        for lo, hi in free or [(0, w.len)]:
            w.slab(lo, hi, z0 - 0.22, z0, 0.06, "dark", ends=False)
            n = max(1, round((hi - lo) / 1.9))
            for k in range(n):
                s = lo + (hi - lo) * (k + 0.5) / n
                for d in (-0.24, 0.24):
                    w.slab(s + d - 0.08, s + d + 0.08, z0 - 0.26, z0, OVER * 0.72, "dark")

    def slope(self, *pts):
        """A face of tiles through points (x, y, run from the eave)."""
        self.m.poly(
            [(*self.xy(x, y), self.low + EAVE + PITCH * r) for x, y, r in pts], self.mats["roof"]
        )

    def dormer(self, x, y, dx, dy, run):
        """A small gable with a low window on a slope; (dx, dy): the way up the roof."""
        z, half, wide = self.low + EAVE + PITCH * run, 0.95, 1.2

        # noqa: E731
        def at(s, h, back):
            return (*self.xy(x + dy * s + dx * back, y - dx * s + dy * back), z + h)

        w = Wall(self.m, at(-half, 0, 0)[:2], at(half, 0, 0)[:2], self.mats)
        self.m.poly(
            [
                at(-half, -0.1, 0),
                at(half, -0.1, 0),
                at(half, 0.5, 0),
                at(0, 1.05, 0),
                at(-half, 0.5, 0),
            ],
            self.mats["fascia"],
        )
        w.flat(half - 0.6, half + 0.6, z + 0.1, z + 0.52, "glass", 0.03)
        w.flat(half - 0.03, half + 0.03, z + 0.1, z + 0.52, "frame", 0.04)
        for e in (-1, 1):
            cheek = [at(e * half, -0.1, 0), at(e * half, 0.5, 0), at(e * half, 0.5, 0.5 / PITCH)]
            self.m.poly(cheek[::-e], self.mats["fascia"])
            top = [
                at(e * wide, 0.38, -0.2),
                at(0, 1.12, -0.2),
                at(0, 1.12, 1.12 / PITCH),
                at(e * wide, 0.38, 0.38 / PITCH),
            ]
            self.m.poly(top[::e], self.mats["roof"])
            edge = [
                at(e * wide, 0.28, -0.19),
                at(0, 1.02, -0.19),
                at(0, 1.12, -0.2),
                at(e * wide, 0.38, -0.2),
            ]
            self.m.poly(edge[::-e], self.mats["fascia"])

    def stack(self, x, y, half, z0, z1):
        """A tall stack of buff brick, a toothed panel of red brick on each face, a stepped head."""
        low, box, c = self.low, self.m.box, self.xy(x, y)
        box(c, self.u, half, low + z0, low + z1 - 0.5, self.mats["wall"])
        for k, e in enumerate((0.07, 0.15, 0.08)):
            z = low + z1 - 0.5 + 0.17 * k
            box(c, self.u, (half[0] + e, half[1] + e), z, z + 0.17, self.mats["wall"], bottom=True)
        hx, hy = half
        ring = [(x - hx, y - hy), (x + hx, y - hy), (x + hx, y + hy), (x - hx, y + hy)]
        for a, b in zip(ring, [*ring[1:], ring[0]], strict=True):
            w = self.wall(a, b)
            for k in range(int((z1 - 1.0 - z0) / 0.3)):
                z, wide = low + z1 - 1.05 - 0.3 * k, w.len * (0.27 if k % 2 else 0.18)
                w.flat(w.len / 2 - wide, w.len / 2 + wide, z, z + 0.3, "red", 0.015)


def line(n, kind="sash", lo=0.0, hi=1.0, **more):
    return [[lo + (hi - lo) * (k + 0.5) / n, kind, more] for k in range(n)]


def rows(n, lo=0.0, hi=1.0, **more):
    big = {"w": 2.3, "h": 2.05, "sill": 0.8} | more
    return line(n, "pair", lo, hi, **big)


# the Ridgewood Avenue School: x runs from the front at Ridgewood Avenue to High Street
R_AT, R_TURN, R_LOW = (-497.7, 451.6), (0.8044, -0.5941), 59.07
LEGS = [(1.0, 12.3), (30.7, 42.0)]  # the walls; the eaves reach OVER further
LONG = 62.0
SOFFIT, EAVE, OVER, PITCH = 10.75, 11.0, 1.05, 0.55
GYM = [(53, 11), (73.5, 10.9), (76.7, 14.3), (76.8, 27.6), (73.1, 30.3), (53, 30.3)]
HALL = [(50.8, 63.9), (52.9, 48.6), (79.9, 53.3), (77.4, 69.6)]
FLAT = [  # the later parts: outline, height, windows by side
    ([(42.5, 12.2), (53, 12.2), (53, 30.8), (42.5, 30.8)], 8.2, {"front": rows(4)}),
    ([(3.6, 41.9), (12.5, 41.9), (12.5, 63.2), (3.6, 63.2)], 5.2, {"right": [], "back": rows(5)}),
    (
        [(3.6, 63.2), (38, 63.2), (38, 80), (3.6, 80)],
        4.7,
        {"right": rows(6, 0.3, 1.0), "back": rows(3)},
    ),
    ([(28, 80), (39, 80), (39, 100.4), (28, 100.4)], 4.9, {"back": rows(3), "left": rows(2)}),
    (
        [(38, 76), (44.4, 76), (44.4, 82.6), (38, 82.6)],
        3.6,
        {"back": [[0.5, "double", {"light": 0.4}]], "right": []},
    ),
    (
        [(-11.2, 80), (28, 80), (28, 100.4), (-11.2, 100.4)],
        7.7,
        {"left": line(7, "picture", w=3.0, h=1.5, sill=4.6), "right": []},
    ),
    (
        [(-16.7, 83.3), (-11.2, 83.3), (-11.2, 97.6), (-16.7, 97.6)],
        7.7,
        {
            "front": [
                [0.5, "double", {"light": 0.8, "w": 2.4, "h": 2.5}],
                [0.2, "picture", {"h": 2.0}],
                [0.8, "picture", {"h": 2.0}],
            ]
        },
    ),
]


PANES = {"panes": [4, 3, 2, 1], "head": "none"}
GROUND = {"w": 1.5, "h": 1.35, "sill": 0.42} | PANES
MAIN = {"w": 1.45, "h": 2.85, "sill": 0.62} | PANES
UPPER = {"w": 1.45, "h": 2.02, "sill": 0.42} | PANES
STEP = 2.26  # from window to window in a group of three
THREE = (-STEP, 0.0, STEP)


def dressed(s, a, b, groups, plain, low):
    """The stones of a wing's wall from a to b: a plinth, the string under the top windows, lintels
    on the ground floor (`low`), a blind lunette with a roundel over each window of `groups` (the
    middles of threes) and flat lintels over the `plain` ones of the main floor."""
    w, z = s.wall(a, b), s.low
    w.slab(0, w.len, z - 0.4, z + 0.28, 0.07, "stone", ends=False)
    w.slab(0, w.len, z + 8.24, z + 8.41, 0.1, "stone", ends=False)
    for q in low:
        w.slab(q - 0.92, q + 0.92, z + 1.77, z + 2.17, 0.04, "stone")
    for q in plain:
        w.slab(q - 0.85, q + 0.85, z + 6.47, z + 6.8, 0.04, "stone")
        w.slab(q - 0.85, q + 0.85, z + 3.45, z + 3.62, 0.08, "stone")
    for g in groups:
        w.slab(g - STEP - 0.9, g + STEP + 0.9, z + 3.42, z + 3.62, 0.09, "stone")
        for q in (g + d for d in THREE):
            top, r = z + 6.6, STEP / 2 - 0.3
            half = [
                (q + r * math.cos(math.pi * k / 12), top + r * math.sin(math.pi * k / 12))
                for k in range(13)
            ]
            w.m.poly([w.at(*e, 0.03) for e in half], w.mats["sill"])
            sides.ring(w, q, top, r, 0.15, "stone", n=12, out=0.06)
            sides.ring(w, q, top, r + 0.13, 0.17, "stone", n=12, out=0.12)
            sides.ring(w, q, top + r * 0.45, 0.17, 0.09, "stone", math.tau, 10, 0.07)
        for q in (g + STEP * d for d in (-1.5, -0.5, 0.5, 1.5)):
            w.slab(q - 0.4, q + 0.4, z + 6.47, z + 6.62, 0.14, "stone")


def wing(s, y0, y1, out):
    """A wing of three floors; `out` -1: its outer side looks south, 1: north."""
    wide, last = y1 - y0, LONG
    row = lambda at, kind, long: [[q / long, "sash", kind] for q in at]  # noqa: E731
    front = [wide / 2 + d for d in THREE]
    groups = [4.8, 28.2, 57.0]
    plain = [10.8 + 2.8 * k for k in range(5)] + [34.4 + 2.8 * k for k in range(7)]
    if out > 0:  # the later parts stand against its beginning
        groups = groups[1:]
        plain = [q for q in plain if q > 13.5]
    main = sorted(plain + [g + d for g in groups for d in THREE])
    top = sorted({*main, *(2.54 + 2.26 * k for k in range(3)), 10.8, 13.6})
    court = [33.6, 36.7, 39.8]
    turn = (lambda q: sorted(last - k for k in q)) if out > 0 else list
    turn2 = list if out > 0 else (lambda q: sorted(last - k for k in q))
    outer = {
        "1": row(turn(main), GROUND, last),
        "2": row(turn(main), MAIN, last),
        "3": row(turn(top), UPPER, last),
    }
    inner = {
        "1": row(turn2(court), GROUND, last),
        "2": row(turn2(court), MAIN, last),
        "3": row(turn2([1.7, *court]), UPPER, last),
    }
    ends = {
        "1": row(front, GROUND, wide),
        "2": row(front, MAIN, wide),
        "3": row(front, UPPER, wide),
    }
    s.block(
        [(0, y0), (last, y0), (last, y1), (0, y1)],
        SOFFIT,
        {
            "levels": [0.0, 3.0, 8.0],
            "windows": {
                "front": ends,
                "back": ends,
                "right": outer if out < 0 else inner,
                "left": inner if out < 0 else outer,
            },
        },
        bare=True,
    )
    a, b, c, d = (0, y0), (last, y0), (last, y1), (0, y1)
    dressed(s, d, a, [wide / 2], [], front)
    dressed(s, b, c, [wide / 2], [], front)
    if out < 0:
        dressed(s, a, b, groups, plain, main)
        dressed(s, c, d, [], turn2(court), turn2(court))
    else:
        dressed(s, c, d, turn(groups), turn(plain), turn(main))
        dressed(s, a, b, [], court, court)
    over = [(0, 2.0), (32.1, last)] if out > 0 else [(0, last - 32.1), (last - 2.0, last)]
    for e, f, free in (
        (d, a, None),
        (a, b, over if out > 0 else None),
        (b, c, None),
        (c, d, over if out < 0 else None),
    ):
        s.eave(e, f, (1, 1), free)
    x0, x1, v0, v1 = -OVER, last + OVER, y0 - OVER, y1 + OVER
    half, mid = (v1 - v0) / 2, (v0 + v1) / 2
    s.slope((x0, v0, 0), (x1, v0, 0), (x1 - half, mid, half), (x0 + half, mid, half))
    s.slope((x1, v1, 0), (x0, v1, 0), (x0 + half, mid, half), (x1 - half, mid, half))
    s.slope((x0, v1, 0), (x0, v0, 0), (x0 + half, mid, half))
    s.slope((x1, v0, 0), (x1, v1, 0), (x1 - half, mid, half))
    return mid, half


FACE, DEEP, HEAD, SPRING, RADIUS, PIER = 0.3, 0.8, 6.85, 4.55, 1.49, 0.7  # of the arcade


def arcade(s, y0, y1):
    """The open porch between the wings: five round arches of limestone on square piers, a carved
    name, a balustrade with urns; behind it a wall of buff brick with the door."""
    m, low, st = s.m, s.low, s.mats["stone"]
    bay = (y1 - y0) / 5
    mids = [bay * (k + 0.5) for k in range(5)]
    f, b = s.wall((FACE, y1), (FACE, y0)), s.wall((FACE + DEEP, y0), (FACE + DEEP, y1))
    arc = [
        (RADIUS * math.cos(math.pi * k / 14), RADIUS * math.sin(math.pi * k / 14))
        for k in range(15)
    ]
    zs, zh = low + SPRING, low + HEAD
    for c in mids:
        for w in (f, b):
            for side in (-1, 1):  # beside the arch, up from its foot
                e = sorted((c + side * RADIUS, c + side * bay / 2))
                w.flat(*e, zs, zh, "stone")
            for (q, h), (r, g) in zip(arc, arc[1:], strict=False):
                w.m.poly(
                    [w.at(c + r, zs + g), w.at(c + q, zs + h), w.at(c + q, zh), w.at(c + r, zh)], st
                )
        for (q, h), (r, g) in zip(arc, arc[1:], strict=False):
            m.poly(
                [
                    f.at(c + q, zs + h),
                    f.at(c + r, zs + g),
                    f.at(c + r, zs + g, -DEEP),
                    f.at(c + q, zs + h, -DEEP),
                ],
                st,
            )
        sides.ring(f, c, zs, RADIUS, 0.12, "stone", n=14, out=0.05)
        sides.ring(f, c, zs, RADIUS + 0.1, 0.16, "stone", n=14, out=0.1)
        f.slab(c - 0.15, c + 0.15, zs + RADIUS - 0.05, zs + RADIUS + 0.31, 0.2, "stone")
    for k in range(6):  # the piers; at both ends half of one against the wing
        lo, hi = max(0.0, bay * k - PIER / 2), min(f.len, bay * k + PIER / 2)
        mid, half = (lo + hi) / 2, (hi - lo) / 2
        if half < 0.05:
            continue
        c = f.at(mid, 0, -DEEP / 2)[:2]
        for z0, z1, e in (
            (-0.4, 4.2, 0.0),
            (-0.3, 0.32, 0.1),
            (0.32, 0.42, 0.05),
            (4.2, 4.34, 0.06),
            (4.34, 4.5, 0.13),
            (4.5, SPRING, 0.2),
        ):
            m.box(c, f.u, (half + e, DEEP / 2 + e), low + z0, low + z1, st, bottom=z0 > 1)
        if 0 < k < 5:
            for z0, z1, e, o in (
                (3.95, 4.2, 0.17, 0.1),
                (3.7, 3.95, 0.12, 0.07),
                (3.45, 3.7, 0.06, 0.04),
            ):
                f.slab(bay * k - e, bay * k + e, low + z0, low + z1, o, "stone")
            sides.ring(f, bay * k, zs + 1.12, 0.12, 0.1, "sill", math.tau, 10, 0.04)
            sides.ring(f, bay * k, zs + 1.12, 0.0, 0.07, "sill", math.tau, 6, 0.05)
    f.slab(0, f.len, zh - 0.62, zh - 0.55, 0.05, "stone", ends=False)
    letters.write(
        f,
        "RIDGEWOOD AVENUE SCHOOL",
        0.27,
        f.len / 2,
        zh - 0.45,
        "ink",
        0.02,
        wide=6.85
        / letters.word("RIDGEWOOD AVENUE SCHOOL", 0.27, bold=False, face="DejaVu Serif")[1],
        bold=False,
        face="DejaVu Serif",
    )
    f.slab(0, f.len, zh - 0.05, zh + 0.1, 0.16, "stone", ends=False)
    f.slab(0, f.len, zh + 0.1, zh + 0.28, 0.32, "stone", back=-DEEP, ends=False)
    f.slab(0, f.len, zh + 0.28, zh + 0.46, 0.08, "stone", back=-0.35, ends=False)
    f.slab(0, f.len, zh + 1.06, zh + 1.2, 0.1, "stone", back=-0.37, ends=False)
    for k in range(6):
        s_ = min(max(bay * k, 0.25), f.len - 0.25)
        c = f.at(s_, 0, -0.13)[:2]
        m.box(c, f.u, (0.25, 0.25), zh + 0.28, zh + 1.27, st)
        if 0 < k < 5:
            for z0, z1, r in (
                (1.27, 1.36, 0.1),
                (1.36, 1.62, 0.21),
                (1.62, 1.7, 0.25),
                (1.7, 1.78, 0.12),
            ):
                m.prism(
                    [
                        (
                            c[0] + r * math.cos(math.tau * i / 8),
                            c[1] + r * math.sin(math.tau * i / 8),
                        )
                        for i in range(8)
                    ],
                    zh + z0,
                    zh + z1,
                    st,
                    bottom=True,
                )
        n = 11
        for i in range(n if k < 5 else 0):
            q = bay * k + 0.3 + (bay - 0.6) * (i + 0.5) / n
            m.box(f.at(q, 0, -0.13)[:2], f.u, (0.065, 0.065), zh + 0.46, zh + 1.06, st, top=False)
    at = lambda x, y, z: (*s.xy(x, y), low + z)  # noqa: E731
    back = REAR + 0.05
    m.poly(
        [
            at(FACE - 0.1, y0, -0.12),
            at(back, y0, -0.12),
            at(back, y1, -0.12),
            at(FACE - 0.1, y1, -0.12),
        ],
        s.mats["sill"],
    )
    f.slab(0, f.len, low - 1.0, low - 0.12, 0.1, "sill", ends=False)
    m.poly(
        [
            at(FACE, y1, HEAD - 0.1),
            at(back, y1, HEAD - 0.1),
            at(back, y0, HEAD - 0.1),
            at(FACE, y0, HEAD - 0.1),
        ],
        s.mats["soffit"],
    )
    m.poly(
        [
            at(FACE, y0, HEAD + 0.27),
            at(back, y0, HEAD + 0.27),
            at(back, y1, HEAD + 0.27),
            at(FACE, y1, HEAD + 0.27),
        ],
        s.mats["sill"],
    )
    # the portal and the light over it
    w = s.wall((REAR, y1), (REAR, y0))
    c = w.len / 2
    for d in (-1.3, 0.95):
        w.slab(c + d, c + d + 0.35, low - 0.15, low + 2.95, 0.16, "stone")
    w.slab(c - 1.45, c + 1.45, low + 2.95, low + 3.25, 0.26, "stone")
    sides.glass(w, c - 0.95, c + 0.95, low + 3.45, low + 5.1, True, 0.03)
    sides.ring(w, c, low + 4.15, 0.95, 0.16, "stone", out=0.06)
    for d in (-0.35, 0.35):
        w.flat(c + d - 0.03, c + d + 0.03, low + 3.45, low + 5.0, "frame", 0.05)
    w.flat(c - 0.95, c + 0.95, low + 4.12, low + 4.18, "frame", 0.05)
    for k in range(2):
        w.slab(c - 1.6, c + 1.6, low - 0.2, low + 0.3 - 0.2 * k, 0.4 + 0.35 * k, "stone")


# the middle range: its top floor, the wall of the porch, its back
SET, REAR, CLOSE = 3.1, 4.2, 31.0


def ridgewood(m, p):
    s = Site(m, p, R_AT, R_TURN, R_LOW, TILE[RIDGEWOOD], BRICK)
    (a0, a1), (b0, b1) = LEGS
    (ya, half), (yb, _) = wing(s, a0, a1, -1), wing(s, b0, b1, 1)
    mids = [(k + 0.5) / 5 for k in range(5)]
    porch = [
        [q, "arch", {"w": 1.4, "h": 2.15, "sill": 0.05, "panes": [3, 2, 3, 2]}]
        for k, q in enumerate(mids)
        if k != 2
    ]
    back = {
        "1": [[q, "sash", GROUND] for q in mids],
        "2": [[q, "sash", MAIN] for q in mids],
        "3": [[q, "sash", UPPER] for q in mids],
    }
    s.block(
        [(REAR, a1 - 0.1), (CLOSE, a1 - 0.1), (CLOSE, b0 + 0.1), (REAR, b0 + 0.1)],
        SOFFIT,
        {
            "levels": [0.0, 3.0, 8.0],
            "windows": {
                "front": {
                    "1": [[0.5, "double", {"light": 0.45, "w": 1.8, "h": 2.6, "sill": 0.3}]],
                    "2": porch,
                    "3": [],
                },
                "back": back,
                "left": {"+": []},
                "right": {"+": []},
            },
        },
        bare=True,
    )
    s.block(
        [(SET, a1), (REAR + 0.1, a1), (REAR + 0.1, b0), (SET, b0)],
        SOFFIT,
        {
            "levels": [0.0],
            "windows": {
                "front": {"1": [[q, "sash", UPPER | {"sill": 8.42 - HEAD}] for q in mids]},
                "back": {"+": []},
                "left": {"+": []},
                "right": {"+": []},
            },
        },
        foot=HEAD,
        bare=True,
    )
    guess, m.guess = m.guess, None  # the photograph shows all of the arcade
    arcade(s, a1, b0)
    m.guess = guess
    dressed(
        s,
        (CLOSE, a1),
        (CLOSE, b0),
        [],
        [(b0 - a1) * q for q in mids],
        [(b0 - a1) * q for q in mids],
    )
    s.eave((SET, b0), (SET, a1), (-1, -1))
    s.eave((CLOSE, a1), (CLOSE, b0), (-1, -1))
    # tiles in front and behind up to the deck, which lies as high as the ridges of the wings
    x0, x1, y0, y1 = SET - OVER, CLOSE + OVER, a1 + OVER, b0 - OVER
    s.slope((x0, y1, 0), (x0, y0, 0), (x0 + half, ya, half), (x0 + half, yb, half))
    s.slope((x1, y0, 0), (x1, y1, 0), (x1 - 8.4, yb, half), (x1 - 8.4, ya, half))
    top = R_LOW + EAVE + PITCH * half
    m.poly(
        [
            (*s.xy(*e), top)
            for e in ((x0 + half, ya), (x1 - 8.4, ya), (x1 - 8.4, yb), (x0 + half, yb))
        ],
        DECK,
    )
    for y in ((y0 + y1) / 2 - 3.9, (y0 + y1) / 2 + 3.9):
        s.dormer(x0 + 2.2, y, 1, 0, 2.2)
    for x in (13.5, 19.6):
        s.dormer(x, a0 - OVER + 2.4, 0, 1, 2.4)
    for x, y in (
        (7.4, 5.0),
        (24.2, 5.0),
        (7.4, 37.9),
        (24.2, 37.9),
        (33.5, 38.8),
        (50.5, 38.8),
        (43.5, 5.0),
        (47.0, 5.0),
    ):
        s.stack(x, y, (0.55, 1.35), 11.8, 16.0)
    for y in (a1 - 0.1, b0 + 0.1):
        s.stack(4.9, y, (1.1, 0.65), 11.0, 15.4)
    # what came later
    s.block(
        GYM,
        6.4,
        {
            "floors": 1,
            "windows": {k: {"1": rows(n, h=2.6, sill=1.5)} for k, n in (("right", 4), ("back", 4))},
        },
        crown=(3.0, 1.1),
    )
    for ring, top, windows in FLAT:
        s.block(
            ring,
            top,
            {
                "floors": 2 if top > 8 else 1,
                "windows": {k: {"+": []} for k in SIDES}
                | {k: {"+": w} for k, w in windows.items()},
            },
        )
    s.house(
        [[-5.4, 3.6, 43.2, 80, "shed_e", 3.9, 0.17]],
        {
            "front": 306,
            "base_high": 0.3,
            "windows": {
                "front": {"1": rows(9)},
                "left": {"1": []},
                "right": {"1": []},
                "back": {"1": []},
            },
        },
    )
    # the hall with three tiled roofs at High Street
    a = math.atan2(HALL[2][1] - HALL[1][1], HALL[2][0] - HALL[1][0])
    turn = (
        s.u[0] * math.cos(a) - s.u[1] * math.sin(a),
        s.u[1] * math.cos(a) + s.u[0] * math.sin(a),
    )
    t = Site(m, p, s.xy(*HALL[1]), turn, R_LOW, TILE[RIDGEWOOD], BRICK)
    t.house(
        [[0, 27.2, 5.35 * k, 5.35 * (k + 1), "ridge_x", 4.0, 0.5] for k in range(3)],
        {
            "front": 126,
            "base_high": 0.3,
            "windows": {
                "front": {
                    "1": [[1 / 6, "triple"], [0.5, "triple"], [5 / 6, "triple"]],
                    "attic": [],
                },
                "back": {"1": 3, "attic": []},
                "right": {"1": rows(6)},
                "left": {"1": rows(6)},
            },
        },
    )


# the Central School: x from High Street back, y along the street
C_AT, C_TURN, C_LOW = (-399.91, 389.36), (0.89731, -0.44141), 49.29
WINGS = [(2.6, 0.2), (21.3, 0.2), (21.3, 55.3), (2.6, 55.3)]


def central(m, p):
    s = Site(m, p, C_AT, C_TURN, C_LOW, TILE[CENTRAL], BRICK2)
    # the ground falls away from High Street: there the lower floor lies in the earth but for the
    # south
    levels = {"levels": [0.0, 3.9]}
    round_ = lambda n, lo, hi: line(n, "arch", lo, hi, w=1.35, h=2.45, sill=0.6)  # noqa: E731
    s.block(
        WINGS,
        8.4,
        levels
        | {
            "windows": {
                "front": {
                    "1": rows(3, 0.74, 0.98, w=2.0, h=1.1, sill=2.45),
                    "2": round_(7, 0.02, 0.31) + round_(7, 0.69, 0.98),
                },
                "back": {
                    "1": rows(3, 0.02, 0.22) + rows(3, 0.78, 0.98),
                    "2": rows(3, 0.02, 0.22) + rows(3, 0.78, 0.98),
                },
                "left": {"+": rows(4)},
                "right": {"+": rows(4)},
            }
        },
        crown=(3.4, 2.1),
    )
    front = {"1": [], "2": round_(5, 0.04, 0.96)}
    front["2"][2] = [0.5, "double", {"light": 0.6, "w": 2.2, "h": 2.7}]
    s.block(
        [(1.0, 18.5), (12, 18.5), (12, 36.5), (1.0, 36.5)],
        9.3,
        {"levels": [0.0, 3.9], "windows": {"front": front, "left": {"+": []}, "right": {"+": []}}},
        crown=(3.4, 2.2),
    )
    s.block(
        [(11, 13), (23.6, 13), (23.6, 41.4), (11, 41.4)],
        9.1,
        {
            "levels": [0.0, 3.9],
            "windows": {
                "back": {"1": rows(7), "2": round_(12, 0.02, 0.98)},
                "left": {"+": []},
                "right": {"+": []},
            },
        },
        crown=(4.0, 2.6),
    )
    for x, y, z in (
        (2.6, 0.2, 7.6),
        (2.6, 55.3, 7.6),
        (21.3, 0.2, 7.6),
        (21.3, 55.3, 7.6),
        (1.0, 18.5, 8.5),
        (1.0, 36.5, 8.5),
        (23.6, 13, 8.3),
        (23.6, 41.4, 8.3),
    ):
        mid = 27.5
        s.quoins(x, y, -1 if x < 9 else 1, -1 if y < mid else 1, 0.1, z)
    # label hoods over the round heads
    hoods = [
        (
            (2.6, 55.3),
            (2.6, 0.2),
            3.9,
            [55.1 * q[0] for q in round_(7, 0.02, 0.31) + round_(7, 0.69, 0.98)],
        ),
        (
            (1.0, 36.5),
            (1.0, 18.5),
            3.9,
            [18 * q[0] for k, q in enumerate(round_(5, 0.04, 0.96)) if k != 2],
        ),
        ((23.6, 13), (23.6, 41.4), 3.9, [28.4 * q[0] for q in round_(12, 0.02, 0.98)]),
    ]
    for a, b, z, at in hoods:
        w = Wall(m, s.xy(*a), s.xy(*b), s.mats)
        for t in at:
            c, r = s.low + z + 0.6 + 2.45 - 0.675, 0.8
            pts = [
                (t - r * math.cos(math.pi * k / 8), c + r * math.sin(math.pi * k / 8))
                for k in range(9)
            ]
            for (e, g), (f, h) in zip(pts, pts[1:], strict=False):
                k = 1 + 0.16 / r
                o = lambda x, y, k=k, t=t, c=c: (t + (x - t) * k, c + (y - c) * k)  # noqa: E731
                m.poly(
                    [w.at(*q, 0.06) for q in ((f, h), (e, g), o(e, g), o(f, h))][::-1],
                    s.mats["stone"],
                )
            for d in (-r - 0.16, r - 0.1):
                w.slab(t + d, t + d + 0.26, c - 0.2, c, 0.08, "stone")
    # the frame of stone round the front door
    w = Wall(m, s.xy(1.0, 36.5), s.xy(1.0, 18.5), s.mats)
    for d in (-1.75, 1.2):
        w.slab(9 + d, 9 + d + 0.55, s.low + 1.5, s.low + 6.7, 0.25, "stone")
    w.slab(9 - 1.95, 9 + 1.95, s.low + 6.7, s.low + 7.25, 0.4, "stone")
    for k in range(6):  # up to it from the walk
        w.slab(9 - 1.9, 9 + 1.9, s.low + 1.5, s.low + 3.9 - 0.17 * k, 1.5 + 0.32 * k, "stone")
    # three gabled dormers over the parking lot
    for y in (19.0, 27.2, 35.8):
        x0, x1, z = 23.7, 19.9, s.low + 9.2
        a, b, t = 1.7, 0.95, 1.55
        at = lambda x, q, h, z=z: (*s.xy(x, q), z + h)  # noqa: E731
        m.poly(
            [
                at(x0, y - a, 0),
                at(x0, y + a, 0),
                at(x0, y + a, b * 0.2),
                at(x0, y, t),
                at(x0, y - a, b * 0.2),
            ],
            s.mats["wall"],
        )
        m.poly(
            [
                at(x0 + 0.3, y - a - 0.2, 0.1),
                at(x0 + 0.3, y, t + 0.12),
                at(x1, y, t + 0.12),
                at(x1, y - a - 0.2, 0.1),
            ][::-1],
            s.mats["roof"],
        )
        m.poly(
            [
                at(x0 + 0.3, y + a + 0.2, 0.1),
                at(x0 + 0.3, y, t + 0.12),
                at(x1, y, t + 0.12),
                at(x1, y + a + 0.2, 0.1),
            ],
            s.mats["roof"],
        )
    s.chimney(4.0, 37.4, (0.6, 0.6), 8.7, 13.8)
    s.chimney(4.0, 17.6, (0.6, 0.6), 8.7, 13.8)


def ground(site, ring):
    (ax, ay), (ux, uy) = site
    return Polygon([(ax + ux * x - uy * y, ay + uy * x + ux * y) for x, y in ring])


def footprint():
    r, c = (R_AT, R_TURN), (C_AT, C_TURN)
    bodies = [box(0, a, LONG, b).exterior.coords for a, b in LEGS]
    (hx, hy), (kx, ky) = HALL[1], HALL[2]  # the hall as it is drawn, within its walls
    d = math.dist(HALL[1], HALL[2])
    ux, uy = (kx - hx) / d, (ky - hy) / d
    hall = [
        (hx + ux * x - uy * y, hy + uy * x + ux * y)
        for x, y in ((0.45, 0.45), (26.75, 0.45), (26.75, 15.6), (0.45, 15.6))
    ]
    bodies += [
        GYM,
        hall,
        *(q[0] for q in FLAT),
        box(4.2, 12.3, 31, 30.7).exterior.coords,
        box(0.2, 12.3, 4.3, 30.7).exterior.coords,
        box(-4.9, 43.7, 3.7, 79.7).exterior.coords,
    ]
    more = [WINGS, box(1, 18.5, 12, 36.5).exterior.coords, box(11, 13, 23.6, 41.4).exterior.coords]
    return unary_union(
        [ground(r, q).buffer(-0.05) for q in bodies] + [ground(c, q).buffer(-0.05) for q in more]
    )


def build(m, p):
    here = {b["id"] for b in p.d["buildings"]}
    unsure = lambda mat: mat[1].startswith(("window", "door", "trim", "wall", "base"))  # noqa: E731
    with m.inferred(unsure):
        if RIDGEWOOD in here:
            ridgewood(m, p)
        if CENTRAL in here:
            central(m, p)
