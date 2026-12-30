"""The two brick schools of Glen Ridge with tiled roofs: the Ridgewood Avenue School (1900, the wing
in the north 1915) and the Central School of 1925 at High Street.

From the Glen Ridge nomination (1978-80): the Ridgewood Avenue School is an H of three floors and an
attic, of brick and stone in the manner of the Italian Renaissance, with hipped roofs of clay tile
on a bracketed box cornice, round-arched window recesses on the second floor of the flanking wings,
chimneys with stone quoins, an entrance arcade with a balustrade, and flat additions in the north
that close a court.
Outlines and heights are from the plan, roofs, courts, dormers and chimneys from the 2020 aerial.
The Ridgewood Avenue front is after a photograph of 2008,
https://commons.wikimedia.org/wiki/File:Glen_Ridge_School.JPG
(open arcade of five arches with the carved name, windows and blind lunettes of the wings, dark
brackets, tiles, dormers, stacks with panels of red brick).
Seen in the street, October 2026: all of the Central School but its north end, which looks other
than the nomination says (plain tan brick, no quoins, no label hoods); the bricks of the parts of
the Ridgewood Avenue School and its window frames; the porch of the north hall with its stair
(its place and size: aerial 2020); the mixed groups of windows, the doors and the steps in the wall
to Bloomfield Avenue; the blank hall with three peaks at High Street, the round low building with
its dark door, pipes, stair and fence, the wall at the sidewalk.
UNVERIFIED: which window stands where in the wall to Bloomfield Avenue; how high the pavement of
the north porch lies; the door in the long side of the blank hall; all sides that no source shows
(the later additions, the court, the back); of the Central School the north end and the windows of
the wings toward the parking lot."""

import math

import entrances
import fronts
import houses
import letters
import looks
import porches
import sides
from facade import Wall
from shapely.geometry import Polygon, box
from shapely.ops import unary_union

RIDGEWOOD, CENTRAL = "288998225", "289098555"
IDS = {RIDGEWOOD, CENTRAL}
SIDES = ["front", "right", "back", "left"]
# grey-buff, light cream-tan and tan: seen in the street, October 2026
BRICK, BRICK_HALL, BRICK2, STONE = "#b7a688", "#cbb086", "#bd9a72", "#d8cfbb"
WHITE, BROWN = looks.paint("#eeebe2", "metal"), looks.paint("#4f3a2c", "metal")
CONCRETE, IRON = looks.paint("#b9b4a8"), looks.paint("#26282a", "metal")
GREY = looks.paint("#8f9392", "metal")
TILE = {RIDGEWOOD: "#875546", CENTRAL: "#b0755a"}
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
        self.sash, self.mats["white"] = "#e9e5da", WHITE
        if brick == BRICK2:
            dark = looks.paint("#3b3632", "metal")
            self.mats |= {
                "base": self.mats["wall"],
                "head": looks.material("brick", "#ab8860"),
                "sill": WHITE,
                "frame": BROWN,
                "soffit": dark,
                "fascia": dark,
                "cream": looks.paint("#e2d8c0"),
                "cream2": looks.paint("#d6cab0"),
                "iron": IRON,
            }
        else:
            self.pale, self.sash, pale = ["brick", brick], BROWN[2], looks.paint("#e0d6bf")
            self.mats |= {
                "base": self.mats["wall"],
                "sill": looks.paint("#cbbfa6"),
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

    def block(self, ring, top, look, crown=None, front=(-1, 0), foot=None, bare=False, **k):
        """A body with a flat roof behind a parapet, or with a crown of tiles (`run`, `rise`).
        `only`: just these of its sides; `mats`: materials of its own; `sink`: how far its walls
        go into the ground."""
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
        b = fronts.Block(
            self.m, out, base, self.low + top, look, self.mats | k.get("mats", {}), self.way(*front)
        )
        b.walls = [w for w in b.walls if w[2] in k.get("only", SIDES)]
        z = self.p.z
        b.build(
            lambda s, e: [(s, e, None)],
            (lambda s, e: min(z(*s), z(*e), self.low) - k.get("sink", 0.3))
            if foot is None
            else (lambda s, e: base),
            2,
            foot is None,
        )
        if crown:
            self.crown(ring, top, *crown)
        elif not bare:
            roof(self.m, out[:-1], self.low + top - 0.5, self.low + top, DECK, self.mats["stone"])

    def crown(self, ring, z, run, rise, over=0.75, plain=False):
        """Tiles that rise from wide eaves on brackets to a flat deck; `plain`: from a thin dark
        gutter right over the brick."""
        put, low = self.m.poly, self.low
        at = lambda q, h: (*self.xy(*q), low + h)  # noqa: E731
        eave, deck = (
            list(Polygon(ring).buffer(d, join_style="mitre").exterior.coords)[:-1]
            for d in (over, -run)
        )
        eave = eave if Polygon(eave).exterior.is_ccw else eave[::-1]
        deck = [min(deck, key=lambda q, e=e: math.dist(q, e)) for e in eave]
        wall = [min(ring, key=lambda q, e=e: math.dist(q, e)) for e in eave]
        n, thick = len(eave), 0.13 if plain else 0.22
        edge, under = ("fascia", "soffit") if plain else ("stone", "stone")
        for i in range(n):
            j = (i + 1) % n
            put(
                [at(eave[i], z), at(eave[j], z), at(deck[j], z + rise), at(deck[i], z + rise)],
                self.mats["roof"],
            )
            put(
                [at(eave[i], z - thick), at(eave[j], z - thick), at(eave[j], z), at(eave[i], z)],
                self.mats[edge],
            )
            put(
                [
                    at(wall[i], z - thick),
                    at(wall[j], z - thick),
                    at(eave[j], z - thick),
                    at(eave[i], z - thick),
                ],
                self.mats[under],
            )
            if plain:
                continue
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

    def face(self, pts, mat):
        """A flat face through points (x, y, height over `low`), anticlockwise from outside."""
        self.m.poly([(*self.xy(x, y), self.low + z) for x, y, z in pts], self.mats.get(mat, mat))

    def chimney(self, x, y, half, z0, z1):
        """A plain short stack of brick with a stepped cap."""
        c, low = self.xy(x, y), self.low
        self.m.box(c, self.u, half, low + z0, low + z1 - 0.45, self.mats["wall"])
        for k, e in enumerate((0.07, 0.14, 0.05)):
            z, r = low + z1 - 0.45 + 0.15 * k, (half[0] + e, half[1] + e)
            self.m.box(c, self.u, r, z, z + 0.15, self.mats["wall"], bottom=True)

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


def panes(w, c, half, z0, z1, mat, cols, rows, arch=False, out=-0.128):
    """The frame of one leaf and its small panes, in front of the kit's glass."""
    top, o = z1 - half if arch else z1, out
    for a in (c - half, c + half - 0.06):
        w.flat(a, a + 0.06, z0, top, mat, o)
    w.flat(c - half + 0.06, c + half - 0.06, z0, z0 + 0.06, mat, o)
    if arch:
        sides.ring(w, c, top, half - 0.06, 0.06, mat, n=8, out=o)
    else:
        w.flat(c - half + 0.06, c + half - 0.06, z1 - 0.06, z1, mat, o)
    for k in range(1, cols):
        s = c - half + 2 * half * k / cols
        up = top + (math.sqrt(max(half**2 - (s - c) ** 2, 0.0)) if arch else 0.0)
        w.flat(s - 0.018, s + 0.018, z0 + 0.06, up - 0.05, mat, o)
    for k in range(1, rows + 1 if arch else rows):
        z = z0 + (top - z0) * k / rows
        w.flat(c - half + 0.06, c + half - 0.06, z - 0.018, z + 0.018, mat, o)


def upper_sashes(w, low, rows):
    """White upper sashes with small panes in the dark frames of the Ridgewood Avenue School."""
    tops = [3.0, 8.0, SOFFIT]
    for floor, level, top in zip("123", (0.0, 3.0, 8.0), tops, strict=True):
        for at, kind, more in rows.get(floor, []):
            if kind != "sash" or more.get("low"):
                continue
            z0 = level + more["sill"]
            z1, wide = min(z0 + more["h"], top - 0.16), more["w"]
            cols = 4 if wide > 1.2 else 2
            mid, half = (z0 + z1) / 2 + 0.03, wide / 2 - 0.05
            panes(w, w.len * at, half, low + mid, low + z1, "white", cols, 3)


def round_door(w, c, half, z0, z1, mat, cols=2, foot=0.7):
    """Two leaves with small panes under half-round glass, in a round-headed opening."""
    top, o = z1 - half, -0.1
    sides.leaves(w, c - half, c + half, z0, top - 0.05, 2, o, mat, 0.1, foot)
    w.flat(c - half, c + half, top - 0.05, top + 0.05, mat, o + 0.01)
    for e in (c - half, c):
        for k in range(1, cols):
            s = e + 0.1 + (half - 0.2) * k / cols
            w.flat(s - 0.018, s + 0.018, z0 + foot, top - 0.15, mat, o)
        n = max(2, round((top - z0 - foot) / 0.4))
        for k in range(1, n):
            z = z0 + foot + (top - 0.15 - z0 - foot) * k / n
            w.flat(e + 0.1, e + half - 0.1, z - 0.018, z + 0.018, mat, o)
    sides.ring(w, c, top, half - 0.07, 0.07, mat, n=10, out=o)
    for k in range(1, 4):
        a = math.pi * k / 4
        p, q = (math.cos(a), math.sin(a)), (-math.sin(a) * 0.02, math.cos(a) * 0.02)
        r = half - 0.07
        ends = [(q[0], q[1]), (-q[0], -q[1]), (r * p[0] - q[0], r * p[1] - q[1])]
        ends.append((r * p[0] + q[0], r * p[1] + q[1]))
        w.m.poly([w.at(c + x, top + z, o) for x, z in ends], w.mats[mat])


def stair(m, at, u, half, runs, z, foot, mat):
    """Steps down from `at` (the middle of their upper edge) along `u`; `runs`: [(length, steps,
    their rise)], a landing has no steps. Returns the line [(way along it, height)]."""
    d, out = 0.0, [(0.0, z)]
    for long, n, rise in runs:
        for _ in range(max(n, 1)):
            tread = long / max(n, 1)
            z -= rise if n else 0.0
            c = (at[0] + u[0] * (d + tread / 2), at[1] + u[1] * (d + tread / 2))
            m.box(c, u, (tread / 2, half), foot, z, mat)
            d += tread
        out.append((d, z))
    return out


def rail(m, at, u, aside, way, mat, high=0.95):
    """A rail along the line of a stair, `aside` metres left of its middle."""
    spot = lambda d: (at[0] + u[0] * d - u[1] * aside, at[1] + u[1] * d + u[0] * aside)  # noqa: E731
    for d, z in way:
        m.box(spot(d), u, (0.025, 0.025), z - 0.1, z + high, mat)
    for (a, za), (b, zb) in zip(way, way[1:], strict=False):
        for up in (high, high / 2):
            entrances.bar(m, (*spot(a), za + up), (*spot(b), zb + up), 0.022, mat)


def steps(s, w, c, wide, foot, deep=1.0, rails=True):
    """Steps from a door's sill down to the ground before it."""
    ground = min(s.p.z(*w.at(c, 0, d)[:2]) for d in (deep, deep + 0.9))
    n = round((foot - ground) / entrances.RISE)
    if n > 0:
        v = entrances.colours(w, stone=CONCRETE, iron=IRON)
        said = {"wide": wide, "deep": deep, "rail": IRON[2] if rails else False}
        entrances.steps(said, v, c, wide / 2, foot, ground, n, 2)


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
                [q, "sash", {"w": 1.3, "h": 1.35, "sill": 5.55, "panes": [3, 2, 3, 2]}]
                for q in (0.34, 0.5, 0.66)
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


# the long wall to Bloomfield Avenue: groups of wide windows, high ones through both upper floors,
# narrow ones, doors, and the pieces that step forward (their middles along the wall)
WIDE = [9.2 + 2.2 * k for k in range(5)] + [39.2 + 2.2 * k for k in range(4)]
HIGH, NARROW, FOOT_DOORS = [22.7, 33.6, 35.9], [20.4, 48.1, 50.1], [21.0, 49.1]
AHEAD, FORTH = [(24.6, 31.8, 28.2), (53.4, 61.9, 57.0)], 0.45
BROAD = {"w": 1.95}
SLIM = {"w": 0.75}


def spans(length, gaps):
    """What is left of a wall between `gaps` [(from, to)]."""
    out, s = [], 0.0
    for a, b in sorted(gaps):
        out.append((s, a))
        s = b
    return [q for q in [*out, (s, length)] if q[1] - q[0] > 0.05]


def bloomfield_side(s, y0):
    """The outer wall of the south wing with its mixed windows."""
    low = s.low
    pairs = [(q, 0.975) for q in WIDE] + [(q, 0.375) for q in NARROW]
    corner = [4.8 + d for d in THREE]
    at = lambda q, more: [q / LONG, "sash", more]  # noqa: E731
    tall = {"w": 1.6, "h": 4.3, "sill": 0.62, "panes": [4, 5, 1, 1], "head": "none", "low": True}
    rows = {
        "1": [at(q, GROUND) for q in corner]
        + [at(q, GROUND | BROAD) for q in WIDE]
        + [[q / LONG, "arch", {"w": 1.5, "h": 2.75, "sill": 0.05}] for q in FOOT_DOORS],
        "2": [at(q, MAIN) for q in corner]
        + [at(q, MAIN | BROAD) for q in WIDE]
        + [at(q, MAIN | SLIM | {"panes": [2, 3, 1, 1]}) for q in NARROW]
        + [at(q, tall) for q in HIGH],
        "3": [at(q, UPPER) for q in corner]
        + [at(q, UPPER | BROAD) for q in WIDE]
        + [at(q, UPPER | SLIM | {"panes": [2, 3, 1, 1]}) for q in NARROW]
        + [at(q, UPPER | {"w": 1.6, "h": 2.35, "sill": 0.1}) for q in HIGH],
    }
    w = s.wall((0, y0), (LONG, y0))
    upper_sashes(w, low, rows)
    plain = [*pairs, *((q, 0.0) for q in HIGH)]
    low_ = [(q, 0.92) for q in corner] + [(q, 1.1) for q in WIDE]
    dressed(s, (0, y0), (LONG, y0), [4.8], plain, low_, FOOT_DOORS, HIGH)
    for q in HIGH:
        w.slab(q - 0.8, q + 0.8, low + 3.45, low + 3.62, 0.08, "stone")
        w.slab(q - 0.8, q + 0.8, low + 7.82, low + 8.12, 0.075, "frame")
        w.slab(q - 0.95, q + 0.95, low + 10.46, low + 10.52, 0.04, "stone")
    for q in FOOT_DOORS:
        round_door(w, q, 0.75, low + 0.05, low + 2.8, "door")
        steps(s, w, q, 2.2, low + 0.05)
    for x0, x1, mid in AHEAD:
        long = x1 - x0
        ring = [(x0, y0 - FORTH), (x1, y0 - FORTH), (x1, y0 + 0.1), (x0, y0 + 0.1)]
        three = [[(mid - x0 + d) / long, "sash"] for d in THREE]
        own = {str(k + 1): [[*q, e] for q in three] for k, e in enumerate((GROUND, MAIN, UPPER))}
        blind = {k: {"+": []} for k in ("front", "back")}
        look = {"levels": [0.0, 3.0, 8.0], "windows": {"right": own, **blind}}
        s.block(ring, SOFFIT, look, bare=True, only=("front", "right", "back"))
        upper_sashes(s.wall(ring[0], ring[1]), low, own)
        at_ = [long * q[0] for q in three]
        dressed(s, ring[0], ring[1], [mid - x0], [], at_)
        for a, b in ((ring[1], ring[2]), (ring[3], ring[0])):
            dressed(s, a, b, [], [], [])
    return rows


def dressed(s, a, b, groups, plain, low, doors=(), high=()):
    """The stones of a wing's wall from a to b: a plinth, the string under the top windows, lintels
    on the ground floor (`low`), a blind lunette with a roundel over each window of `groups` (the
    middles of threes) and flat lintels over the `plain` ones of the main floor. A window is its
    middle, or that and half its width. No plinth runs before `doors`, no string over the windows
    that go through two floors (`high`)."""
    w, z = s.wall(a, b), s.low
    for e, f in spans(w.len, [(q - 0.9, q + 0.9) for q in doors]):
        w.slab(e, f, z - 0.4, z + 0.28, 0.07, "stone")
    for e, f in spans(w.len, [(q - 0.82, q + 0.82) for q in high]):
        w.slab(e, f, z + 8.24, z + 8.41, 0.1, "stone")
    for q, half in (q if isinstance(q, tuple) else (q, 0.92) for q in low):
        w.slab(q - half, q + half, z + 1.77, z + 2.17, 0.04, "stone")
    for q, half in (q if isinstance(q, tuple) else (q, 0.72) for q in plain):
        if half:
            half += 0.13
            w.slab(q - half, q + half, z + 6.47, z + 6.8, 0.04, "stone")
            w.slab(q - half, q + half, z + 3.45, z + 3.62, 0.08, "stone")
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
    groups = groups[1:]  # the later parts stand against the beginning of the north wing
    plain = [q for q in plain if q > 13.5]
    main = sorted(plain + [g + d for g in groups for d in THREE])
    top = sorted({*main, *(2.54 + 2.26 * k for k in range(3)), 10.8, 13.6})
    court = [33.6, 36.7, 39.8]
    turn = lambda q: sorted(last - k for k in q)  # noqa: E731
    turn2 = list if out > 0 else (lambda q: sorted(last - k for k in q))
    outer = {
        "1": row(turn(main), GROUND, last),
        "2": row(turn(main), MAIN, last),
        "3": row(turn(top), UPPER, last),
    }
    if out < 0:
        outer = bloomfield_side(s, y0)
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
    for e, f, some in ((d, a, ends), (b, c, ends), (c, d, inner if out < 0 else outer)):
        upper_sashes(s.wall(e, f), s.low, some)
    if out > 0:
        upper_sashes(s.wall(a, b), s.low, inner)
    dressed(s, d, a, [wide / 2], [], front)
    dressed(s, b, c, [wide / 2], [], front)
    if out < 0:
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


# the low tiled building at High Street, whose ground lies ROUND_FOOT under the school's floor:
# blank but for one small high window and a dark door to the street
ROUND_FOOT = -2.9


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
    upper_sashes(s.wall((CLOSE, a1 - 0.1), (CLOSE, b0 + 0.1)), R_LOW, back)
    w = s.wall((SET, b0), (SET, a1))
    for q in mids:
        z = R_LOW + 8.42
        panes(w, w.len * q, 0.675, z + 1.04, z + 2.02, "white", 4, 3)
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
    hall = Site(m, p, R_AT, R_TURN, R_LOW, TILE[RIDGEWOOD], BRICK_HALL)
    guess, m.guess = m.guess, None
    round_hall(hall)
    north_porch(s)
    high_street_stair(m, p)
    m.guess = guess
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
    t = Site(m, p, s.xy(*HALL[1]), turn, R_LOW, TILE[RIDGEWOOD], BRICK_HALL)
    guess, m.guess = m.guess, None  # the walls toward the street were seen
    t.house(
        [[0, 25.2, 5.35 * k, 5.35 * (k + 1), "ridge_x", HALL_EAVE, 0.5] for k in range(3)],
        {
            "front": 126,
            "base_high": 0.3,
            "windows": {k: {"+": [], "attic": []} for k in SIDES},
        },
    )
    peaks = [q for k in range(3) for q in ([k / 3, 0.12], [(k + 0.5) / 3, 1.7])] + [[1, 0.12]]
    t.block(
        [(25.1, 0), (27.2, 0), (27.2, 16.05), (25.1, 16.05)],
        HALL_EAVE,
        {
            "floors": 1,
            "windows": {k: {"+": []} for k in SIDES},
            "parapets": [{"line": peaks, "color": "#4a4440"}],
            "pilasters": [{"at": [k / 3 for k in range(4)], "wide": 0.8, "out": 0.4, "from": -5.0}],
        },
        front=(1, 0),
        bare=True,
        sink=1.5,
        mats={"trim": GREY},
    )
    # on its long north side a dark door and a big machine in a grey metal box (this: aerial 2020)
    w, (bx, by) = t.wall((25, 16.05), (0, 16.05)), (8.2, 17.7)
    ground = p.z(*t.xy(bx, by))
    m.box(t.xy(bx, by), t.u, (1.7, 0.85), ground - 0.2, ground + 2.1, GREY, bottom=True)
    for k in range(7):
        m.box(t.xy(bx - 1.4 + 0.46 * k, by), t.u, (0.02, 0.87), ground + 0.3, ground + 1.9, IRON)
    with m.inferred():
        z = p.z(*t.xy(3.4, 16.6)) + 0.05
        w.slab(21.05, 22.15, z, z + 2.2, 0.04, "iron")
        w.slab(21.12, 22.08, z, z + 2.12, 0.05, "door")
    corners = [(25.1, 0), (27.2, 0), (27.2, 16.05), (25.1, 16.05)]
    m.poly([(*t.xy(*q), R_LOW + HALL_EAVE) for q in corners], DECK)
    street_wall(m, p)
    m.guess = guess


def round_hall(s):
    """The low tiled building: seen in the street, October 2026."""
    blank = {k: {"1": []} for k in ("front", "left", "right")}
    door = {"w": 1.7, "h": 2.2, "sill": 0.44, "color": "#3d2b20"}
    small = {"w": 0.8, "h": 0.8, "sill": 5.2}
    to_street = {"1": [[0.62, "double", door], [0.36, "sash", small]]}
    s.block(
        GYM,
        6.4,
        {"floors": 1, "windows": blank | {"back": to_street}},
        crown=(3.0, 1.1),
        foot=ROUND_FOOT,
        sink=0.0,
    )
    w = s.wall(GYM[2], GYM[3])
    lo, hi = GYM[1][1], GYM[3][1]  # the side counts the slanting wall south of it too
    c = lo + (hi - lo) * 0.62 - GYM[2][1]
    if 0 < c < w.len:
        steps(s, w, c, 2.6, s.low + ROUND_FOOT + 0.44, rails=False)
    for x, y in GYM[1:5]:  # dark pipes at the corners
        d = math.hypot(x - 65, y - 20)
        q = s.xy(x + 0.08 * (x - 65) / d, y + 0.08 * (y - 20) / d)
        s.m.box(q, s.u, (0.06, 0.06), s.low - 3.3, s.low + 6.2, IRON)


PORCH = (-18.6, 86.1, 94.7)  # its face, its ends: aerial 2020


def north_porch(s):
    """The public entrance of the north hall: a porch with three round arches, a strip of red tiles
    on it, and a wide stair in two flights between low walls of brick."""
    m, low, (x, y0, y1) = s.m, s.low, PORCH
    floor, top = 0.9, 4.3
    arch = {"w": 1.9, "h": 3.0, "sill": floor, "panes": [1, 1, 1, 1]}
    ring = [(x, y0), (-16.6, y0), (-16.6, y1), (x, y1)]
    row = [[(k + 0.5) / 3, "arch", arch] for k in range(3)]
    none = {k: {"+": []} for k in ("right", "back", "left")}
    look = {"levels": [0.0], "windows": {"front": {"1": row}, **none}}
    s.block(ring, top, look, bare=True, only=("front", "left", "right"))
    w = s.wall((x, y1), (x, y0))
    w.mats = w.mats | {"pale": looks.paint("#d9d2bf", "metal")}
    for at, *_ in row:
        round_door(w, w.len * at, 0.95, low + floor, low + floor + 3.0, "pale")
    # its tiles
    a, b, c, e = x - 0.35, y0 - 0.25, y1 + 0.25, top + 1.1
    s.face([(a, c, top), (a, b, top), (-16.6, b, e), (-16.6, c, e)], "roof")
    s.face([(a, c, top - 0.18), (a, b, top - 0.18), (a, b, top), (a, c, top)], "fascia")
    s.face([(a, b, top - 0.18), (a, c, top - 0.18), (x, c, top - 0.18), (x, b, top - 0.18)], "sill")
    s.face([(a, b, top - 0.18), (-16.6, b, top - 0.18), (-16.6, b, e), (a, b, top)], "fascia")
    s.face([(-16.6, c, top - 0.18), (a, c, top - 0.18), (a, c, top), (-16.6, c, e)], "fascia")
    # the stair
    at, u, half = s.xy(x, (y0 + y1) / 2), s.way(-1, 0), 3.7
    end = low - 0.98  # the ground at its foot
    n = 12
    rise = (low + floor - end) / n
    runs = [(1.5, 0, 0.0), (0.34 * 6, 6, rise), (1.4, 0, 0.0), (0.34 * 6, 6, rise)]
    way = stair(m, at, u, half, runs, low + floor, end - 0.5, CONCRETE)
    for q in (-half + 0.12, 0.0, half - 0.12):
        rail(m, at, u, q, way, IRON)
    for (d0, z0), (d1, _) in zip(way, way[1:], strict=False):
        for q in (-half - 0.2, half + 0.2):
            mid = (d0 + d1) / 2
            c = (at[0] + u[0] * mid - u[1] * q, at[1] + u[1] * mid + u[0] * q)
            m.box(c, u, ((d1 - d0) / 2, 0.2), end - 0.5, z0 + 0.4, s.mats["wall"])
            m.box(c, u, ((d1 - d0) / 2, 0.25), z0 + 0.4, z0 + 0.5, s.mats["stone"], bottom=True)


UP, DOWN = (-419.7, 420.25), (-410.9, 416.7)  # the stair from the crosswalk: aerial 2020


def high_street_stair(m, p):
    """The wide concrete stair with rails up the bank at High Street, and the high wire fence left
    of it: seen in the street, October 2026. UNVERIFIED: how many steps it has."""
    long = math.dist(UP, DOWN)
    u = ((DOWN[0] - UP[0]) / long, (DOWN[1] - UP[1]) / long)
    top, end = p.z(*UP) + 0.08, p.z(*DOWN) + 0.04
    flights, each = 4, 4
    rise, land = (top - end) / flights / each, long / flights - 0.32 * each
    runs = [(land, 0, 0.0), (0.32 * each, each, rise)] * flights
    way = stair(m, UP, u, 1.7, runs, top, end - 0.6, CONCRETE)
    for q in (-1.6, 0.0, 1.6):
        rail(m, UP, u, q, way, IRON)
    side, n = -2.15, round(long / 2.4)  # left as one goes up is the south
    line_ = []
    for k in range(n + 1):
        d = long * k / n
        c = (UP[0] + u[0] * d - u[1] * side, UP[1] + u[1] * d + u[0] * side)
        z = p.z(*c)
        m.box(c, u, (0.035, 0.035), z - 0.3, z + 2.5, IRON)
        line_.append((*c, z))
    for a, b in zip(line_, line_[1:], strict=False):
        for up in (0.1, 1.25, 2.45):
            entrances.bar(m, (*a[:2], a[2] + up), (*b[:2], b[2] + up), 0.018, IRON)
        for k in range(1, 16):
            f = k / 16
            c = [a[i] + (b[i] - a[i]) * f for i in range(3)]
            m.box(c[:2], u, (0.006, 0.006), c[2] + 0.1, c[2] + 2.45, IRON)


HALL_EAVE = 5.8  # over the lot behind it, from its shadow on the aerial of 2020
KERB = [(-389.8, 460.8), (-404.0, 431.0), (-410.0, 418.6)]  # the inner edge of the sidewalk


def street_wall(m, p):
    """The long wall of brown-red rough stone at the foot of the bank along High Street: seen in the
    street, view of 2025; its line from the aerial of 2020. UNVERIFIED: how high it is."""
    mat, cap = looks.material("fieldstone", "#a98a74"), looks.paint("#a08a78")
    for a, b in zip(KERB, KERB[1:], strict=False):
        d = math.dist(a, b)
        u, n = ((b[0] - a[0]) / d, (b[1] - a[1]) / d), round(d / 2)
        for k in range(n):
            s = d * (k + 0.5) / n
            c = (a[0] + u[0] * s, a[1] + u[1] * s)
            z = p.z(*c)
            m.box(c, u, (d / n / 2 + 0.01, 0.2), z - 0.5, z + 0.95, mat)
            m.box(c, u, (d / n / 2 + 0.01, 0.25), z + 0.95, z + 1.05, cap, bottom=True)


# the Central School: x from High Street back, y along the street
C_AT, C_TURN, C_LOW = (-399.91, 389.36), (0.89731, -0.44141), 49.29
WINGS = [(2.6, 0.2), (21.3, 0.2), (21.3, 55.3), (2.6, 55.3)]


def small_gable(s, x, y, way, half, high, z=8.4, slope=0.56):
    """A small gable with tiles over an end wall of the Central School; `way`: 1 looks south."""
    at = lambda q, d, h: (x + way * q, y + way * d, z + h)  # noqa: E731
    s.face([at(-half, 0, 0), at(half, 0, 0), at(0, 0, high)], "wall")
    k = 1 + 0.25 / half
    a, b, low, deep = half * k, high + 0.1, high + 0.1 - high * k, (high + 0.1) / slope
    s.face([at(0, -0.3, b), at(-a, -0.3, low), at(0, deep, b)], "roof")
    s.face([at(a, -0.3, low), at(0, -0.3, b), at(0, deep, b)], "roof")
    for e in (-1, 1):  # what one sees of it from under
        eave = [at(e * a, -0.3, low - 0.12), at(0, -0.3, b - 0.12), at(0, 0, b - 0.12)]
        s.face([*eave, at(e * a, 0, low - 0.12)][::e], "soffit")
    for e in (-1, 1):
        edge = [at(e * a, -0.3, low - 0.12), at(0, -0.3, b - 0.12), at(0, -0.3, b)]
        s.face([*edge, at(e * a, -0.3, low)][::-e], "fascia")


def group(mid, n, pitch, long, kind, more):
    """`n` windows close together round `mid`, metres along a wall `long` metres long."""
    return [[(mid + pitch * (k - (n - 1) / 2)) / long, kind, more] for k in range(n)]


def filled(s, w, rows, mat, cols=3):
    """The small panes of the windows in `rows` {floor: row} of the wall `w`."""
    for floor, row in rows.items():
        level = s.low + (3.9 if floor == "2" else 0.0)
        for at, kind, more in row:
            if kind not in ("sash", "arch"):
                continue
            z0, half, c = level + more["sill"], more["w"] / 2, w.len * at
            n = 1 if more["w"] < 0.4 else 2 if more["w"] < 0.8 else cols
            high = max(1, round(more["h"] / 0.45))
            panes(w, c, half, z0, z0 + more["h"], mat, n, high, kind == "arch")
            if more["h"] > 1.2:  # where the two sashes meet
                z = z0 + more["h"] / 2
                w.flat(c - half, c + half, z - 0.035, z + 0.035, mat, -0.122)


def columns(w, mid, n, pitch, z0, spring, wide):
    """Small white columns between the `n` arches of a group, one long sill under all of them."""
    for k in range(1, n):
        c = mid + pitch * (k - n / 2)
        w.slab(c - 0.065, c + 0.065, z0, spring, 0.05, "white", back=-0.1)
        w.slab(c - 0.1, c + 0.1, spring - 0.14, spring, 0.09, "white", back=-0.1)
        w.slab(c - 0.1, c + 0.1, z0, z0 + 0.12, 0.09, "white", back=-0.1)
    half = (pitch * (n - 1) + wide) / 2 + 0.12
    w.slab(mid - half, mid + half, z0 - 0.14, z0, 0.12, "white")


LEVELS = {"levels": [0.0, 3.9]}
FOUR = {"w": 1.1, "h": 2.6, "sill": 0.7, "head": "brick"}
TWO = {"w": 0.85, "h": 1.9, "sill": 1.0, "head": "brick"}
TALL = {"w": 0.95, "h": 2.7, "sill": 0.8, "head": "none"}
LARGE = {"w": 1.05, "h": 1.95, "sill": 0.8, "head": "none"}
UNDER = (6.0, 14.2, 22.8)  # the gables to the parking lot, metres from the south of the middle part
DOOR = {"light": 0.5}
RIDGE, TOP, FOLD = 13.8, 13.0, 10.5  # of the tiles behind the middle deck, aerial and scan
ROOF_PITCH = (TOP - 9.1) / (23.6 - RIDGE)
MIDDLE_DECK = 11.45


def central(m, p):
    """Seen in the street, October 2026: one floor to High Street, two to the parking lot."""
    s = Site(m, p, C_AT, C_TURN, C_LOW, TILE[CENTRAL], BRICK2)
    white = {"frame": WHITE}
    wings(s, white)
    front_part(s)
    back_part(s, white)
    # what stands on the roofs: aerial 2020
    for x, y, half, z, high in (
        (10.2, 45.8, (0.9, 2.9), 10.5, 1.7),
        (9.7, 9.6, (0.9, 2.9), 10.5, 1.7),
        (8.2, 38.7, (1.3, 0.8), 10.5, 1.4),
    ):
        m.box(s.xy(x, y), s.u, half, s.low + z, s.low + z + high, GREY)
        for k in range(1, 6):
            q = s.xy(x, y - half[1] + 2 * half[1] * k / 6)
            m.box(q, s.u, (half[0] + 0.02, 0.03), s.low + z + 0.3, s.low + z + high - 0.2, IRON)
    for x, y in ((6.9, 28.9), (6.3, 24.7)):
        box_ = s.low + MIDDLE_DECK - 0.2
        m.box(s.xy(x, y), s.u, (0.85, 0.5), box_, box_ + 0.5, WHITE)
    for y in (35.6, 19.4):
        s.chimney(4.6, y, (0.62, 0.62), 10.5, 12.9)


def wings(s, white):
    low, long, back = s.low, 55.1, {}
    a, b, c, d = WINGS
    mids = (4.7, 14.1, 41.4, 50.5)
    slot = {"w": 0.32, "h": 0.95, "sill": 1.35, "head": "none"}
    row = [q for g in mids for q in group(g, 4, 1.28, long, "arch", FOUR)]
    row += [[q / long, "sash", slot] for q in (9.4, 45.95)]
    s.block(WINGS, 8.4, LEVELS | {"windows": {"front": {"1": [], "2": row}}}, only=("front",),
            bare=True)  # fmt: skip
    w = s.wall(d, a)
    filled(s, w, {"2": row}, "frame")
    for g in mids:
        columns(w, g, 4, 1.28, low + 4.6, low + 4.6 + 2.6 - 0.55, 1.1)
    # the end to Bloomfield Avenue: plain but for one narrow bay and four windows low on the left
    south = {"1": group(2.55, 4, 1.07, 18.7, "sash", LARGE | {"w": 0.95, "h": 1.6}), "2": []}
    s.block(WINGS, 8.4, LEVELS | {"windows": {"right": south}}, only=("right",), mats=white,
            bare=True)  # fmt: skip
    filled(s, s.wall(a, b), south, "white")
    bay = [(7.6, -0.4), (11.1, -0.4), (11.1, 0.3), (7.6, 0.3)]
    rows_ = {
        "1": [[0.5, "door", {"color": "#3d2b20", "sill": 0.05}]],
        "2": group(1.75, 2, 1.0, 3.5, "arch", TWO | {"sill": 1.3}),
    }
    blind = {"front": {"+": []}, "back": {"+": []}}
    s.block(bay, 8.4, LEVELS | {"windows": blind | {"right": rows_}}, mats=white,
            only=("front", "right", "back"), bare=True)  # fmt: skip
    w = s.wall(bay[0], bay[1])
    filled(s, w, rows_, "white")
    columns(w, 1.75, 2, 1.0, low + 5.2, low + 5.2 + 1.9 - 0.425, 0.85)
    steps(s, w, 1.75, 1.7, low + 0.05, 0.9)
    small_gable(s, 9.35, -0.4, 1, 1.75, 1.7)
    with s.m.inferred():  # trees hide the north end and the wings toward the parking lot
        for lo, hi in ((0.02, 0.22), (0.78, 0.98)):
            for k, e in (("1", LARGE), ("2", LARGE | {"h": 2.2})):
                mid, n = long * (lo + hi) / 2, 3
                back.setdefault(k, [])
                back[k] += group(mid - 2.6, n, 1.2, long, "sash", e)
                back[k] += group(mid + 2.6, n, 1.2, long, "sash", e)
        north = {"1": line(4, **LARGE), "2": line(4, **LARGE)}
        s.block(WINGS, 8.4, LEVELS | {"windows": {"back": back, "left": north}},
                only=("back", "left"), mats=white, bare=True)  # fmt: skip
        filled(s, s.wall(b, c), back, "white")
        filled(s, s.wall(c, d), north, "white")
    small_gable(s, 9.4, 55.2, -1, 1.5, 1.35)
    s.crown(WINGS, 8.4, 3.4, 2.1, 0.35, True)


def front_part(s):
    """The part with the front door before the wings, and the flat roof over the middle."""
    low, top = s.low, 9.3
    ring = [(1.0, 18.5), (12, 18.5), (12, 36.5), (1.0, 36.5)]
    high = {"w": 0.75, "h": 0.75, "sill": 4.2, "head": "none"}
    row = [q for g in (3.4, 14.6) for q in group(g, 2, 1.02, 18, "arch", TWO)]
    row += [[q / 18, "sash", high] for q in (6.1, 11.9)]
    door = [0.5, "arch", {"w": 2.3, "h": 3.85, "sill": 0.0, "head": "brick"}]
    windows = {"front": {"1": [], "2": [*row, door]}, "left": {"+": []}, "right": {"+": []}}
    s.block(ring, top, LEVELS | {"windows": windows}, bare=True, only=("front", "left", "right"))
    w = s.wall((1.0, 36.5), (1.0, 18.5))
    filled(s, w, {"2": row}, "frame")
    for g in (3.4, 14.6):
        columns(w, g, 2, 1.02, low + 4.9, low + 4.9 + 1.9 - 0.425, 0.85)
    # the door in its round arch of cream blocks
    foot, spring = low + 3.9, low + 3.9 + 3.85 - 1.15
    round_door(w, 9.0, 1.15, foot, spring + 1.15, "frame", 3, 0.5)
    n = 11
    for k in range(n):
        a, b = math.pi * k / n, math.pi * (k + 1) / n
        mat = w.mats["cream2" if k % 2 else "cream"]
        r0, r1, o = 1.15, 1.72, 0.14
        at = lambda r, t, q: w.at(9 + r * math.cos(t), spring + r * math.sin(t), q)  # noqa: E731
        w.m.poly([at(r0, a, o), at(r1, a, o), at(r1, b, o), at(r0, b, o)], mat)
        w.m.poly([at(r1, a, o), at(r1, a, 0), at(r1, b, 0), at(r1, b, o)], mat)
        w.m.poly([at(r0, b, o), at(r0, b, 0), at(r0, a, 0), at(r0, a, o)], mat)
    k, z = 0, foot
    while z < spring - 0.05:
        up, wide = min(z + 0.45, spring), 0.57 if k % 2 else 0.68
        for e in (-1, 1):
            q = sorted((9 + e * 1.15, 9 + e * (1.15 + wide)))
            w.slab(*q, z, up, 0.14, "cream2" if k % 2 else "cream")
        z, k = up, k + 1
    steps(s, w, 9.0, 4.0, foot, 1.2)
    # tiles to the street, brick at both ends, a flat roof with a pale edge
    t, deck = 4.5, MIDDLE_DECK
    s.face([(0.65, 36.75, 9.2), (0.65, 18.25, 9.2), (t, 18.25, 11.6), (t, 36.75, 11.6)], "roof")
    s.face([(0.65, 36.75, 9.07), (0.65, 18.25, 9.07), (0.65, 18.25, 9.2), (0.65, 36.75, 9.2)],
           "fascia")  # fmt: skip
    s.face([(0.65, 18.25, 9.07), (0.65, 36.75, 9.07), (1, 36.75, 9.07), (1, 18.25, 9.07)], "soffit")
    for y, turn in ((18.5, 1), (36.5, -1)):
        end = [(1.0, y, 9.2), (12, y, 9.2), (12, y, deck + 0.1), (t, y, deck + 0.1)]
        s.face(end[::turn], "wall")
        v = y - 0.25 * turn
        under = [(0.65, v, 9.07), (t, v, 11.47), (t, v, 11.6), (0.65, v, 9.2)]
        s.face(under[::turn], "fascia")
        under = [(0.65, v, 9.07), (0.65, y, 9.07), (t, y, 11.47), (t, v, 11.47)]
        s.face(under[::turn], "soffit")
        s.m.box(
            s.xy((t + 12) / 2, y), s.u, ((12 - t) / 2, 0.15), low + deck, low + deck + 0.2, WHITE
        )
    s.face([(t, 18.5, deck - 0.2), (12.5, 18.5, deck - 0.2), (12.5, 36.5, deck - 0.2),
            (t, 36.5, deck - 0.2)], DECK)  # fmt: skip


def back_part(s, white):
    """The middle part to the parking lot: three steep gables, windows in groups, three doors."""
    low, long = s.low, 28.4
    a, b = (23.6, 13.0), (23.6, 41.4)
    second = []
    for k, q in enumerate(UNDER):
        kind = "arch" if k == 1 else "sash"
        second += group(q, 3, 1.1, long, kind, TALL | {"head": "brick" if k == 1 else "none"})
    first = group(6.0, 4, 1.2, long, "sash", LARGE) + group(22.4, 4, 1.2, long, "sash", LARGE)
    first += group(10.9, 3, 1.2, long, "sash", LARGE) + group(17.5, 3, 1.2, long, "sash", LARGE)
    first += [[q / long, "door", DOOR] for q in (1.7, 14.2, 26.7)]
    windows = {"back": {"1": first, "2": second}} | {
        k: {"+": []} for k in ("front", "left", "right")
    }
    ring = [(11, 13), (23.6, 13), (23.6, 41.4), (11, 41.4)]
    s.block(ring, 9.1, LEVELS | {"windows": windows}, bare=True, mats=white | {"door": BROWN})
    w = s.wall(a, b)
    filled(s, w, {"1": first, "2": second}, "white")
    for q in (1.7, 14.2, 26.7):
        steps(s, w, q, 1.8, low, 1.0)
    for q in (1.7, 26.7):  # a hood of red tiles on brackets
        porches.house_roof(w, q - 1.0, q + 1.0, 1.0, low + 2.75, "shed", 0.6)
        for e in (q - 0.8, q + 0.8):
            w.slab(e - 0.06, e + 0.06, low + 2.0, low + 2.63, 0.1, "frame")
            m, up = w.m, low + 2.55
            entrances.bar(m, w.at(e, low + 2.05, 0.08), w.at(e, up, 0.85), 0.05, BROWN)
    w.slab(2.75, 3.3, low + 1.1, low + 1.95, 0.07, "iron")  # a notice board
    # tiles: a long slope to the lot, a short one to the flat roof
    k, y0, y1 = ROOF_PITCH, 12.75, 41.65
    s.face([(11, y1, FOLD), (11, y0, FOLD), (RIDGE, y0, TOP), (RIDGE, y1, TOP)], "roof")
    half, high = 1.8, 2.15
    gables = [(13 + q - half, 13 + q + half) for q in UNDER]
    edges = [y0, *(e for g in gables for e in g), y1]
    for n, (e, f) in enumerate(zip(edges, edges[1:], strict=False)):
        x = 23.6 if n % 2 else 23.95
        z = 9.1 - k * (x - 23.6)
        s.face([(x, e, z), (x, f, z), (RIDGE, f, TOP), (RIDGE, e, TOP)], "roof")
        if n % 2 == 0:
            u = z - 0.13
            s.face([(x, e, u), (x, f, u), (x, f, z), (x, e, z)], "fascia")
            s.face([(23.6, e, u), (23.6, f, u), (x, f, u), (x, e, u)], "soffit")
    for e, f in gables:
        y, tip, reach = (e + f) / 2, 23.9, 23.6 - (high + 0.1) / k
        s.face([(23.6, e, 9.1), (23.6, f, 9.1), (23.6, y, 9.1 + high)], "wall")
        g, z = 0.22, 9.1 + 0.1 - 0.22 * high / half
        s.face([(tip, e - g, z), (tip, y, 9.2 + high), (reach, y, 9.2 + high)], "roof")
        s.face([(tip, y, 9.2 + high), (tip, f + g, z), (reach, y, 9.2 + high)], "roof")
        for v, turn in ((e - g, 1), (f + g, -1)):
            edge = [(tip, v, z - 0.13), (tip, y, 9.07 + high), (tip, y, 9.2 + high), (tip, v, z)]
            s.face(edge[::turn], "fascia")
            under = [(tip, v, z - 0.13), (tip, y, 9.07 + high), (23.6, y, 9.07 + high)]
            s.face([*under, (23.6, v, z - 0.13)][::-turn], "soffit")
    for y, turn in ((13.0, 1), (41.4, -1)):  # its ends
        end = [(11, y, 9.1), (23.6, y, 9.1), (RIDGE, y, TOP), (11, y, FOLD)]
        s.face(end[::turn], "wall")
    s.face([(11, 41.4, 9.1), (11, 13, 9.1), (11, 13, FOLD), (11, 41.4, FOLD)], "wall")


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


def green():
    """The lawn goes up to the walls that stand on it: the plan leaves bare ground there."""
    a, b = HALL[1], HALL[2]
    d = math.dist(a, b)
    u = ((b[0] - a[0]) / d, (b[1] - a[1]) / d)
    hall = [(a[0] + u[0] * x - u[1] * y, a[1] + u[1] * x + u[0] * y)
            for x, y in ((26, -0.4), (28.4, -0.4), (28.4, 16.5), (26, 16.5))]  # fmt: skip
    north = [hall, [(76, 14.2), (78.2, 13.8), (78.2, 28), (72.8, 32), (72.8, 30)]]
    north += [box(0, -1.3, LONG, 1.1).exterior.coords]
    south = [box(1.7, a, 2.7, b).exterior.coords for a, b in ((0.2, 18.5), (36.5, 55.3))]
    return unary_union(
        [ground((R_AT, R_TURN), q) for q in north] + [ground((C_AT, C_TURN), q) for q in south]
    )


def build(m, p):
    here = {b["id"] for b in p.d["buildings"]}
    unsure = lambda mat: mat[1].startswith(("window", "door", "trim"))  # noqa: E731
    with m.inferred(unsure):
        if RIDGEWOOD in here:
            ridgewood(m, p)
    if CENTRAL in here:
        central(m, p)
