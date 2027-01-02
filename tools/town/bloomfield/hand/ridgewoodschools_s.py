"""The two brick schools of Glen Ridge with tiled roofs: the Ridgewood Avenue School (1900, the wing
in the north 1915) and the Central School of 1925 at High Street.

From the Glen Ridge nomination (1978-80): the Ridgewood Avenue School is an H of three floors and an
attic, of brick and stone in the manner of the Italian Renaissance, with hipped roofs of clay tile
on a bracketed box cornice, round-arched window recesses on the second floor of the flanking wings,
chimneys, an entrance arcade with a balustrade, and flat additions in the north
that close a court. The Central School has two floors, round-headed windows in fours on the front
of its wings, corbelled chimneys and three wall gables at the back, as seen in October 2026.
Outlines and heights are from the plan, roofs, courts, dormers and chimneys from the 2020 aerial.
The Ridgewood Avenue front is after a photograph,
https://commons.wikimedia.org/wiki/File:Glen_Ridge_School.JPG
(open arcade of five arches with the carved name, windows and blind lunettes of the wings, dark
brackets, tiles, dormers). Its colours, the blank halls at High Street, the entrance in the north
and the ground round it are as seen by eye in October 2026.
UNVERIFIED: all sides that it does not show (the later additions, the court, the back, the north
side), how many windows a row has there, the door's leaves; at the Central School every
size of a window and the places on its playground."""

import math

import civic
import entrances
import fronts
import garden
import houses
import letters
import looks
import sides
from facade import Wall
from forms import turned
from openings import bar
from shapely.geometry import LinearRing, LineString, Point, Polygon, box
from shapely.ops import unary_union

RIDGEWOOD, CENTRAL = "288998225", "289098555"
SHED = "s-407_354"  # the outline that the survey has where the playground is
LINK = "s-418_440"  # the blank wall at High Street between the two halls
IDS = {RIDGEWOOD, CENTRAL, SHED, LINK}
SIDES = ["front", "right", "back", "left"]
BRICK, BRICK2, STONE = "#c2ad89", "#bd9a72", "#d8cfbb"
TILE = {RIDGEWOOD: "#94503c", CENTRAL: "#c06a45"}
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
        self.simple = brick == BRICK2  # no stone and no brackets under the tiles
        if self.simple:
            self.pale = ["brick", BRICK2]
            self.mats |= {"base": self.mats["wall"], "edge": looks.paint("#3a3632", "metal")}
        if brick == BRICK:
            self.pale, self.sash, pale = ["brick", BRICK], "#4f3a2c", looks.paint("#e3dac4")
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
                "ink": looks.paint("#cfc4ab"),
                "iron": looks.paint("#26282a", "metal"),
                "white": looks.paint("#efece2"),
                "cream": looks.material("brick", "#dccaa6"),
                "glasswhite": looks.paint("#d9dcd6"),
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
        if "wall" in look:  # one brick down to the ground
            look = {"base": look["wall"]} | look
        if crown and self.simple:
            look = {"cornices": []} | look
        if bare:
            look = {"cornices": []} | look
        elif not crown:
            look = {"cornices": [{"kind": "cap", "sides": SIDES}]} | look
        own = {q: looks.material(*look[q]) for q in ("wall", "base") if q in look}
        mats = self.mats | own | k.get("mats", {})
        b = fronts.Block(self.m, out, base, self.low + top, look, mats, self.way(*front))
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
            edge = self.mats["edge" if self.simple else "stone"]
            put(
                [at(eave[i], z - 0.22), at(eave[j], z - 0.22), at(eave[j], z), at(eave[i], z)],
                edge,
            )
            put(
                [
                    at(wall[i], z - 0.22),
                    at(wall[j], z - 0.22),
                    at(eave[j], z - 0.22),
                    at(eave[i], z - 0.22),
                ],
                edge,
            )
            if self.simple:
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
        """A tall stack of plain brick with a stepped head."""
        low, box, c = self.low, self.m.box, self.xy(x, y)
        box(c, self.u, half, low + z0, low + z1 - 0.5, self.mats["wall"])
        for k, e in enumerate((0.07, 0.15, 0.08)):
            z = low + z1 - 0.5 + 0.17 * k
            box(c, self.u, (half[0] + e, half[1] + e), z, z + 0.17, self.mats["wall"], bottom=True)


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
LINK_RING = [(58.2, 32.0), (72.4, 32.0), (72.4, 52.3), (58.2, 49.8)]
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
                [q, "sash", {"w": 1.7, "h": 1.5, "sill": 5.35, "panes": [4, 3, 4, 1]}]
                for q in (0.34, 0.53, 0.72)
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


def steps(s, w, c, wide, foot, deep=1.0, rails=True):
    """Steps from a door's sill down to the ground before it."""
    ground = min(s.p.z(*w.at(c, 0, d)[:2]) for d in (deep, deep + 0.9))
    n = round((foot - ground) / entrances.RISE)
    if n > 0:
        v = entrances.colours(w, stone=CONCRETE, iron=IRON)
        said = {"wide": wide, "deep": deep, "rail": IRON[2] if rails else False}
        entrances.steps(said, v, c, wide / 2, foot, ground, n, 2)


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
    guess = [[0.3, "sash", {"w": 1.1, "h": 0.8, "sill": 4.2}]]
    s.block(
        GYM,
        6.4,
        {"floors": 1, "wall": ["brick", CREAM], "windows": {k: {"+": []} for k in SIDES}
         | {"back": {"+": guess}}},
        crown=(1.6, 1.0),
    )  # fmt: skip
    street_doors(s)
    link(s)
    for ring, top, windows in FLAT:
        s.block(
            ring,
            top,
            {
                "floors": 2 if top > 8 else 1,
                "wall": ["brick", NORTHERN if top == 7.7 else BRICK],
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
                "front": {"1": rows(11, 0.0, 0.7, h=1.9)},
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
            "wall": ["brick", CREAM],
            "base": ["brick", CREAM],
            "base_high": 0.3,
            "windows": {
                "front": {"1": [], "attic": []},
                "back": {"1": [], "attic": []},
                "right": {"1": []},
                "left": {"1": []},
            },
        },
    )
    screen(t)
    north_entrance(s)
    low_arches(s)
    coolers(s)
    roof_plant(s)
    court(s)
    bank(s)
    street_wall(s)
    old_trees(p)


CREAM, NORTHERN = "#d8c6a2", "#cbb48c"
IRON = looks.paint("#26282a", "metal")
CONCRETE = ("concrete", "stone_b9ab98", "#b9ab98")
PALE = ("concrete", "stone_dedbd2", "#dedbd2")
ASPHALT = ("concrete", "lane_84837f", "#84837f")
LANE = [(-381.0, 478.4), (-383.4, 481.6), (-405.0, 491.4), (-403.0, 497.0), (-396.4, 495.0),
        (-394.2, 492.0), (-380.0, 485.2), (-377.4, 486.6)]  # fmt: skip
MARK = ("", "trim_e6e4de", "#e6e4de")


def screen(t):
    """The front of the hall at High Street: three blank panels that stand like a folded screen,
    flat piers between them, a thin edge of metal; on the long side a dark door and a machine."""
    ends = [((27.2, 0.0), (27.2, 16.05)), ((27.2, 16.05), (0.0, 16.05))]
    w = t.wall(*ends[0])
    w.mats = w.mats | {"pier": looks.material("brick", "#c9b48c")}
    low, eave, rise = t.low - 3.2, t.low + 4.0, 2.675 * 0.5
    for k in range(4):
        c = min(max(5.35 * k, 0.4), w.len - 0.4)
        w.slab(c - 0.4, c + 0.4, low, eave - 0.1, 0.22, "pier")
    for k in range(3):
        s = 5.35 * k
        for a, b, z0, z1 in ((s, s + 2.675, eave, eave + rise),
                             (s + 2.675, s + 5.35, eave + rise, eave)):  # fmt: skip
            q = [w.at(a, z0 - 0.12, 0.3), w.at(b, z1 - 0.12, 0.3), w.at(b, z1 + 0.12, 0.3),
                 w.at(a, z0 + 0.12, 0.3)]  # fmt: skip
            t.m.poly(q, t.mats["iron"])
            under = [q[1], q[0], w.at(a, z0 - 0.12, 0.0), w.at(b, z1 - 0.12, 0.0)]
            t.m.poly(under, t.mats["iron"])
    w = t.wall(*ends[1])
    z = t.p.z(*w.at(6.0, 0, 1)[:2])
    w.slab(5.4, 6.6, z, z + 2.2, 0.05, "iron")
    c = w.at(12.0, 0, 1.6)[:2]
    z = t.p.z(*c)
    t.m.box(c, w.u, (2.0, 1.1), z - 0.1, z + 2.3, looks.paint("#9a9e9f", "metal"))
    for k in range(6):
        q = w.at(10.3 + 0.62 * k, 0, 2.71)[:2]
        t.m.box(q, w.u, (0.22, 0.02), z + 0.5, z + 1.9, t.mats["iron"])


def street_doors(s):
    """The blank face of the round hall toward High Street: dark doors, rain pipes on the corners,
    the stair up from the crosswalk with a wire fence at its left."""
    w, m, p = s.wall(GYM[2], GYM[3]), s.m, s.p
    c = 8.6
    z = p.z(*w.at(c, 0, 1)[:2])
    w.slab(c - 0.95, c + 0.95, z, z + 2.3, 0.06, "iron")
    for q in (0.25, w.len - 0.25):
        w.slab(q - 0.06, q + 0.06, z - 0.3, s.low + 5.7, 0.12, "iron")
    top, foot = w.at(c - 5.0, 0, 3.0)[:2], (-411.0, 418.6)
    stair(m, p, top, foot, 2.6)
    fence(m, p, (top[0] - 2.2, top[1] - 1.2), (foot[0] - 2.0, foot[1] - 1.6), 2.0, s.mats["iron"])


def stair(m, p, top, foot, wide, n=None):
    """A stair of concrete between two spots of the ground, with a rail on both sides."""
    z1, z0 = p.z(*top) + 0.05, p.z(*foot)
    n = n or max(3, round((z1 - z0) / 0.17))
    d = math.dist(top, foot)
    u = ((top[0] - foot[0]) / d, (top[1] - foot[1]) / d)
    for k in range(n):
        a = d * (k + 0.5) / n
        c = (foot[0] + u[0] * a, foot[1] + u[1] * a)
        h = z0 + (z1 - z0) * (k + 1) / n
        m.box(c, u, (d / n / 2 + 0.01, wide / 2), h - 0.6, h, CONCRETE)
    iron = looks.paint("#26282a", "metal")
    for way in (-1, 1):
        off = (-u[1] * (wide / 2 - 0.1) * way, u[0] * (wide / 2 - 0.1) * way)
        a, b = (foot[0] + off[0], foot[1] + off[1]), (top[0] + off[0], top[1] + off[1])
        bar(m, (*a, z0 + 1.0), (*b, z1 + 0.95), 0.025, iron)
        for k in range(4):
            q = [a[i] + (b[i] - a[i]) * k / 3 for i in (0, 1)]
            h = z0 + (z1 - z0) * k / 3
            m.box(q, u, (0.02, 0.02), h, h + 0.98, iron)


def fence(m, p, a, b, high, mat, step=2.4):
    """Posts and wires from a to b on the ground as it lies."""
    n = max(1, round(math.dist(a, b) / step))
    for k in range(n):
        q, e = ([a[i] + (b[i] - a[i]) * (k + j) / n for i in (0, 1)] for j in (0, 1))
        g, h = p.z(*q), p.z(*e)
        for c, z in ((q, g), (e, h)) if k == n - 1 else ((q, g),):
            m.box(c, (1, 0), (0.035, 0.035), z - 0.1, z + high, mat)
        for f in (0.05, high * 0.33, high * 0.66, high):
            bar(m, (*q, g + f), (*e, h + f), 0.014, mat)
        for j in range(1, 8):
            c = [q[i] + (e[i] - q[i]) * j / 8 for i in (0, 1)]
            z = g + (h - g) * j / 8
            m.box(c, (1, 0), (0.007, 0.007), z + 0.05, z + high, mat)


def link(s):
    """One blank low wall of brick with a thin dark edge, between the two halls at High Street: a
    narrow recess with a dark door on its left, a second box a little higher behind its right end.
    UNVERIFIED: how deep the recess is, how large the box."""
    ring = LINK_RING
    door = s.wall((70.2, 30.2), (70.2, 32.0))
    door.flat(0, door.len, s.low - 1.5, s.low + 2.9, "wall")
    sill = s.p.z(*door.at(0.85, 0, 0.3)[:2])
    door.slab(0.35, 1.35, sill, sill + 2.1, 0.04, "iron")
    s.block([(60.0, 44.0), (69.6, 44.0), (69.6, 50.6), (60.0, 49.0)], 4.3,
            {"floors": 1, "wall": ["brick", CREAM], "parapet": 0.1,
             "windows": {k: {"+": []} for k in SIDES}}, foot=3.0, bare=True)  # fmt: skip
    s.m.poly([(*s.xy(*q), s.low + 4.3) for q in ((60.0, 44.0), (69.6, 44.0), (69.6, 50.6),
                                                 (60.0, 49.0))], DECK)  # fmt: skip
    s.block(ring, 3.1, {"floors": 1, "wall": ["brick", CREAM], "parapet": 0.1,
                        "windows": {k: {"+": []} for k in SIDES}}, bare=True)  # fmt: skip
    top = [(*s.xy(*q), s.low + 3.1) for q in ring]
    s.m.poly(top, DECK)
    for a, b in zip(ring, [*ring[1:], ring[0]], strict=True):
        w = s.wall(a, b)
        w.slab(-0.1, w.len + 0.1, s.low + 2.9, s.low + 3.14, 0.12, "iron")


def north_entrance(s):
    """The public entrance of the north hall: a porch with three round arches and pale doors, a
    strip of red tile over it, a wide stair in two flights between low walls of brick, a ramp."""
    m, p, low, mats = s.m, s.p, s.low, s.mats
    x0, y0, y1, floor = -19.2, 84.0, 95.4, 1.0
    top = 4.3
    ring = [(x0, y1), (x0, y0), (-16.7, y0), (-16.7, y1)]
    for a, b in ((ring[1], ring[2]), (ring[3], ring[0])):
        s.wall(a, b).flat(0, 2.5, low - 0.8, low + top, "wall")
    w = s.wall(ring[0], ring[1])
    w.flat(0, w.len, low - 0.8, low + top, "wall")
    z = low + floor
    for c in (w.len / 2 - 3.2, w.len / 2, w.len / 2 + 3.2):
        half, spring = 1.15, 1.95
        head = [(c + half * math.cos(math.pi * k / 10),
                 z + spring + half * math.sin(math.pi * k / 10))
                for k in range(11)]  # fmt: skip
        m.poly([w.at(q, h, 0.02) for q, h in [(c - half, z), (c + half, z), *head]], mats["glass"])
        w.slab(c - half, c + half, z, z + spring, 0.04, "white")
        for d in (-0.55, 0.55):
            w.flat(c + d - 0.36, c + d + 0.36, z + 0.7, z + spring - 0.2, "glass", 0.05)
        w.slab(c - 0.015, c + 0.015, z, z + spring, 0.06, "iron")
        for t in (0.25, 0.5, 0.75):
            q = w.at(
                c + half * math.cos(math.pi * t), z + spring + half * math.sin(math.pi * t), 0.04
            )
            bar(m, w.at(c + 0.001, z + spring, 0.04), q, 0.025, mats["white"])
        sides.ring(w, c, z + spring, half, 0.3, "stone", n=12, out=0.08)
    w.slab(-0.1, w.len + 0.1, low + top, low + top + 0.2, 0.15, "stone", back=-2.5)
    roof = [
        w.at(-0.2, low + top + 0.2, 0.35),
        w.at(w.len + 0.2, low + top + 0.2, 0.35),
        w.at(w.len + 0.2, low + top + 0.95, -2.45),
        w.at(-0.2, low + top + 0.95, -2.45),
    ]
    m.poly(roof, mats["roof"])
    g = p.z(*w.at(w.len / 2, 0, 6)[:2])
    n = max(4, round((z - g) / 0.16))
    half = n // 2
    out, run = 1.6, 0.34
    w.slab(0.4, w.len - 0.4, g - 0.4, z, out, "stone")
    for k in range(n):
        depth = out + run * (k + 1) + (1.6 if k >= half else 0.0)
        w.slab(1.6, w.len - 1.6, g - 0.4, z - (z - g) * (k + 1) / (n + 1), depth, "stone")
    end = out + run * n + 1.7
    for c in (1.35, w.len - 1.35):
        w.slab(c - 0.22, c + 0.22, g - 0.4, z + 0.3, out + 1.5, "wall")
        w.slab(c - 0.26, c + 0.26, z + 0.3, z + 0.42, out + 1.55, "stone")
        w.slab(c - 0.22, c + 0.22, g - 0.4, g + 0.65, end, "wall")
        w.slab(c - 0.26, c + 0.26, g + 0.65, g + 0.77, end + 0.05, "stone")
    for c in (w.len / 2 - 1.8, w.len / 2 + 1.8):
        a, b = w.at(c, z + 0.95, out), w.at(c, g + 0.95, end)
        bar(m, a, b, 0.025, mats["iron"])
        for q, h in ((a, z), (b, g)):
            m.box(q[:2], s.u, (0.025, 0.025), h, h + 0.97, mats["iron"])
    a, b = w.at(-7.5, 0, 1.4), w.at(0.4, 0, 1.4)  # the ramp at the left
    q = [w.at(-7.5, g + 0.05, 0.7), w.at(-7.5, g + 0.05, 2.0), w.at(0.4, z, 2.0), w.at(0.4, z, 0.7)]
    m.poly(q[::-1] if (q[1][0] - q[0][0]) * (q[2][1] - q[0][1])
           - (q[1][1] - q[0][1]) * (q[2][0] - q[0][0]) < 0 else q, CONCRETE)  # fmt: skip
    for k in range(4):
        w.slab(-7.5 + 1.975 * k, -5.525 + 1.975 * k, g - 0.4, g + 0.5 + (z - g) * (k + 1) / 4, 2.2,
               "stone", back=2.0)  # fmt: skip


def low_arches(s):
    """The open porch where the low wing meets the old school: three round arches, a larger one."""
    w, z, m = s.wall((-5.4, 52.6), (-5.4, 43.2)), s.low, s.m
    dark = looks.paint("#3a3630")
    for c, half, spring in ((1.4, 0.85, 1.7), (3.5, 0.85, 1.7), (5.6, 0.85, 1.7), (8.1, 1.05, 1.9)):
        ring = [(c + half * math.cos(math.pi * k / 10),
                 z + spring + half * math.sin(math.pi * k / 10))
                for k in range(11)]  # fmt: skip
        m.poly(
            [w.at(q, h, 0.03) for q, h in [(c - half, z - 0.2), (c + half, z - 0.2), *ring]], dark
        )
        sides.ring(w, c, z + spring, half, 0.24, "stone", n=10, out=0.07)
        w.slab(c - half - 0.24, c - half, z - 0.2, z + spring, 0.07, "stone")
        w.slab(c + half, c + half + 0.24, z - 0.2, z + spring, 0.07, "stone")
    w.slab(7.15, 9.05, z - 0.1, z + 2.1, 0.06, "door")


def coolers(s):
    """Air conditioners in windows of the wall toward Bloomfield Avenue."""
    w, z = s.wall((0, LEGS[0][0]), (LONG, LEGS[0][0])), s.low
    for c in (WIDE[1], WIDE[3], WIDE[6], WIDE[7]):
        w.slab(c - 0.35, c + 0.35, z + 3.7, z + 4.15, 0.45, "white")


def roof_plant(s):
    """Machines on the flat roofs, two skylights on the old school."""
    m, low = s.m, s.low
    grey, pale = looks.paint("#999d9e", "metal"), looks.paint("#dfe0dc", "metal")
    for x, y, a, b, z, h in ((-8.0, 91.5, 1.0, 1.7, 7.5, 1.6), (4.0, 92.0, 1.6, 1.0, 7.5, 1.7),
                             (12.0, 91.0, 1.6, 1.1, 7.5, 1.7), (20.0, 86.0, 1.2, 1.8, 7.5, 1.6),
                             (14.4, 71.0, 1.5, 1.0, 4.6, 1.8)):  # fmt: skip
        m.box(s.xy(x, y), s.u, (a, b), low + z - 1.4, low + z + h, grey)  # down to the roof
    for x, y in ((-2.0, 86.5), (31.0, 72.0)):  # six fans each
        z = low + (7.5 if y > 80 else 4.6)
        m.box(s.xy(x, y), s.u, (2.0, 1.3), z - 1.4, z + 1.0, pale)
        for i in (-1.3, 0, 1.3):
            for j in (-0.6, 0.6):
                turned(m, s.xy(x + i, y + j), [(0.45, z + 1.0), (0.45, z + 1.14), (0.0, z + 1.14)],
                       s.mats["iron"], 10)  # fmt: skip
    for x, y in ((14.0, 17.0), (17.0, 26.0)):
        m.box(s.xy(x, y), s.u, (0.7, 1.4), low + 13.6, low + 15.7, pale)


# the ground before the school, from the 2020 aerial
COURT = [(-528.0, 463.4), (-519.0, 474.6), (-492.6, 512.0), (-476.4, 497.0), (-474.6, 486.4),
         (-480.6, 476.0), (-478.8, 473.0), (-487.4, 460.8), (-490.6, 461.6), (-498.8, 451.4),
         (-511.0, 456.6), (-524.0, 455.6)]  # fmt: skip
DRIVE = [(-523.6, 468.0), (-517.4, 463.8), (-510.0, 461.9), (-501.6, 462.0), (-494.0, 465.0),
         (-487.2, 471.0), (-482.6, 479.0), (-481.2, 487.0), (-483.0, 495.0), (-487.4, 503.0),
         (-492.6, 510.4)]  # fmt: skip
ROUND = (-503.6, 482.6)


def green():
    """Lawn before the school but for its drive; the strip at High Street."""
    lane = LineString(DRIVE).buffer(3.8, cap_style="flat")
    street = Polygon([(-411.0, 418.0), (-402.6, 436.0), (-392.4, 456.6), (-396.0, 460.0),
                      (-403.0, 447.0), (-408.0, 445.6), (-416.0, 432.4), (-419.4, 428.0),
                      (-424.0, 419.0)])  # fmt: skip
    edge = LineString(COURT[1:3]).buffer(3.8, cap_style="flat")  # up to the sidewalk
    court = unary_union([Polygon(COURT), edge])
    return unary_union([court.difference(lane), street]).difference(footprint())


def sheets():
    """The drives and the rubber floor, which lie over the plan's ground."""
    lane = LineString(DRIVE).buffer(3.8, cap_style="flat")
    return unary_union([lane, Polygon(LANE), Polygon(RUBBER)]).difference(footprint())


def court(s):
    """One curved drive round a half-round lawn, play squares on it, the pole in its small paved
    place with a low curved wall, steps down to the sidewalk, a fence and bushes."""
    m, p = s.m, s.p
    line = LineString(DRIVE)
    lane = line.buffer(3.8, cap_style="flat").difference(footprint())
    for g in getattr(lane, "geoms", [lane]):
        civic.laid(m, p, g.exterior.coords[:-1], ASPHALT, 0.05)
    for way in (-3.8, 3.8):  # curbs of pale stone
        q = [e for e in line.parallel_offset(way, "left").segmentize(3).coords]
        for a, b in zip(q, q[1:], strict=False):
            c, d = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), math.dist(a, b)
            if d < 0.05 or footprint().contains(Point(c)):
                continue
            n = ((b[1] - a[1]) / d * 0.08, -(b[0] - a[0]) / d * 0.08)
            r = [(e[0] + k * n[0], e[1] + k * n[1]) for e, k in ((a, 1), (b, 1), (b, -1), (a, -1))]
            top = [(*e, p.z(*o) + 0.16) for e, o in zip(r, (a, b, b, a), strict=True)]
            m.poly(top, PALE)
            for i in range(4):
                e, g = top[i], top[(i + 1) % 4]
                m.poly([(*e[:2], e[2] - 0.4), (*g[:2], g[2] - 0.4), g, e], PALE)
    # play squares before the arches, two by six
    at, u = (-489.4, 463.6), (0.594, 0.804)
    v = (-u[1], u[0])
    for i in range(7):
        a = (at[0] + u[0] * 1.5 * i, at[1] + u[1] * 1.5 * i)
        strip(m, p, a, (a[0] + v[0] * 3.0, a[1] + v[1] * 3.0))
    for j in range(3):
        a = (at[0] + v[0] * 1.5 * j, at[1] + v[1] * 1.5 * j)
        strip(m, p, a, (a[0] + u[0] * 9.0, a[1] + u[1] * 9.0))
    x, y = ROUND
    z = p.z(x, y)
    floor = [(x + 3.6 * math.cos(math.pi * k / 12), y + 3.6 * math.sin(math.pi * k / 12))
             for k in range(24)]  # fmt: skip
    civic.laid(m, p, floor, PALE, 0.04)
    for k in range(9):  # the wall stands behind, toward the school
        t = -0.9 + 0.225 * k
        c = (x + 3.4 * math.cos(t), y + 3.4 * math.sin(t))
        m.box(c, (-math.sin(t), math.cos(t)), (0.4, 0.2), z - 0.2, z + 0.6, PALE)
    turned(m, ROUND, [(0.7, z - 0.1), (0.7, z + 0.35), (0.4, z + 0.4), (0.12, z + 0.6),
                      (0.06, z + 12.0), (0.0, z + 12.0)], SNOW, 12)  # fmt: skip
    turned(m, ROUND, [(0.0, z + 12.0), (0.12, z + 12.12), (0.0, z + 12.25)],
           looks.paint("#c79a3a", "metal"), 8)  # fmt: skip
    civic.flag(m, ROUND, z + 11.8, 0.7)
    stair(m, p, (-507.4, 485.4), (-510.2, 487.4), 3.0, 5)
    (x, y), u = (-510.2, 487.4), (-0.814, 0.581)  # from the foot of the steps to the sidewalk
    foot = [(x + u[0] * d - u[1] * e, y + u[1] * d + u[0] * e)
            for d, e in ((-0.1, -1.5), (3.6, -1.5), (3.6, 1.5), (-0.1, 1.5))]  # fmt: skip
    civic.laid(m, p, foot[::-1], PALE, 0.03)
    civic.laid(m, p, [(-509.4, 489.0), (-507.0, 485.8), (-505.4, 484.0), (-507.0, 482.0),
                      (-509.4, 483.6), (-511.6, 486.0)], PALE, 0.03)  # fmt: skip
    for q in ((-509.0, 482.4), (-505.6, 488.0), (-511.4, 484.2), (-507.6, 490.0)):
        garden.bush(m, q, p.z(*q), 0.7, 1.0)
    rim = list(line.parallel_offset(-4.6, "left").segmentize(4).coords)
    for a, b in zip(rim, rim[1:], strict=False):
        c = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        if a[1] < 463 and b[1] < 463:
            fence(m, p, a, b, 1.1, s.mats["iron"])
            garden.bush(m, (c[0], c[1] - 0.9), p.z(*c), 0.55, 0.85)


def strip(m, p, a, b, half=0.04):
    """A painted line."""
    d = math.dist(a, b)
    n = ((a[1] - b[1]) / d * half, (b[0] - a[0]) / d * half)
    q = [(a[0] - n[0], a[1] - n[1]), (b[0] - n[0], b[1] - n[1]), (b[0] + n[0], b[1] + n[1]),
         (a[0] + n[0], a[1] + n[1])]  # fmt: skip
    m.poly([(*e, p.z(*e) + 0.07) for e in q], MARK)


def bank(s):
    """The bank to Bloomfield Avenue: a low dark stone wall with a wire fence at its top, a shorter
    one below it, and the playground at the south corner."""
    m, p = s.m, s.p
    stone = looks.material("fieldstone", "#6d6760")
    for pts, high in (([(1.0, -3.4), (22.0, -3.4), (43.0, -3.4), (61.0, -3.4)], 0.55),
                      ([(12.0, -8.4), (30.0, -8.8)], 0.6)):  # fmt: skip
        for a, b in zip(pts, pts[1:], strict=False):
            n = max(1, round(math.dist(a, b) / 4))
            for k in range(n):
                e, f = (s.xy(a[0] + (b[0] - a[0]) * j / n, a[1] + (b[1] - a[1]) * j / n)
                        for j in (k, k + 1))  # fmt: skip
                c, d = ((e[0] + f[0]) / 2, (e[1] + f[1]) / 2), math.dist(e, f)
                u = ((f[0] - e[0]) / d, (f[1] - e[1]) / d)
                g = [p.z(*e), p.z(*f)]
                m.box(c, u, (d / 2 + 0.02, 0.22), min(g) - 0.3, max(g) + high, stone)
                if high < 0.6:
                    fence(
                        m,
                        p,
                        s.xy(a[0] + (b[0] - a[0]) * k / n, -4.0),
                        s.xy(a[0] + (b[0] - a[0]) * (k + 1) / n, -4.0),
                        1.9,
                        s.mats["iron"],
                    )
    c = (-441.6, 400.0)
    ring = [(-451.0, 401.6), (-444.4, 409.4), (-434.8, 401.4), (-436.6, 391.4), (-443.4, 393.4)]
    civic.laid(m, p, ring[::-1] if not LinearRing(ring).is_ccw else ring, looks.paint("#84654f"),
               0.05)  # fmt: skip
    z = p.z(*c)
    green_, tan = looks.paint("#3f7d58"), looks.paint("#cdb98c")
    for k in range(6):  # a round climbing frame
        t, e = math.pi * k / 3, math.pi * (k + 1) / 3
        a = (c[0] + 2.2 * math.cos(t), c[1] + 2.2 * math.sin(t))
        b = (c[0] + 2.2 * math.cos(e), c[1] + 2.2 * math.sin(e))
        m.box(a, (1, 0), (0.05, 0.05), z - 0.1, z + 2.2, green_)
        for h in (0.7, 1.4, 2.15):
            bar(m, (*a, z + h), (*b, z + h), 0.03, green_)
        bar(m, (*a, z + 2.15), (*c, z + 2.9), 0.03, green_)
    q = (c[0] + 4.4, c[1] - 2.2)
    m.box(q, (1, 0), (0.8, 0.8), z + 1.3, z + 1.4, tan, True)
    for i in (-0.75, 0.75):
        for j in (-0.75, 0.75):
            m.box((q[0] + i, q[1] + j), (1, 0), (0.05, 0.05), z - 0.1, z + 2.3, green_)
    bar(m, (q[0] - 0.8, q[1], z + 1.4), (q[0] - 3.0, q[1] - 0.4, z + 0.25), 0.25, tan)


def street_wall(s):
    """High Street lies lower: a wall of brown concrete along its sidewalk, a long stair beside the
    folded screen, the drive between two high white walls with its paint."""
    m, p = s.m, s.p
    brown = looks.material("concrete", "#b08672")
    line = LineString([(-410.4, 420.6), (-402.2, 436.6), (-392.6, 455.4), (-390.4, 459.6)])
    q = list(line.segmentize(4).coords)
    for a, b in zip(q, q[1:], strict=False):
        c, d = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), math.dist(a, b)
        z = min(p.z(*a), p.z(*b))
        m.box(c, ((b[0] - a[0]) / d, (b[1] - a[1]) / d), (d / 2, 0.14), z - 0.3, z + 0.95, brown)
    stair(m, p, (-396.4, 463.8), (-389.4, 460.6), 2.0)
    civic.laid(m, p, LANE if LinearRing(LANE).is_ccw else LANE[::-1], ASPHALT, 0.05)
    for a, b in (((-381.6, 477.0), (-383.4, 481.4)), ((-383.4, 481.4), (-394.2, 486.4)),
                 ((-394.2, 486.4), (-405.0, 491.4)), ((-380.0, 485.2), (-394.2, 492.0)),
                 ((-394.2, 492.0), (-396.2, 494.6))):  # fmt: skip
        n = 4
        for k in range(n):
            e, f = ([a[i] + (b[i] - a[i]) * (k + j) / n for i in (0, 1)] for j in (0, 1))
            c, d = ((e[0] + f[0]) / 2, (e[1] + f[1]) / 2), math.dist(e, f)
            z = max(p.z(*e), p.z(*f))
            low = min(p.z(*e), p.z(*f))
            u = ((f[0] - e[0]) / d, (f[1] - e[1]) / d)
            m.box(c, u, (d / 2 + 0.01, 0.15), low - 0.3, z + 1.5, PALE)
    c, u = (-390.0, 487.2), (-0.431, -0.902)  # read by who drives down to the street
    v = (0.902, -0.431)
    for t in letters.word("STOP", 1.6)[0]:
        pts = [(c[0] + u[0] * a * 0.6 - v[0] * b, c[1] + u[1] * a * 0.6 - v[1] * b) for a, b in t]
        pts = pts if LinearRing(pts).is_ccw else pts[::-1]
        m.poly([(*e, p.z(*e) + 0.06) for e in pts], MARK)


def old_trees(p):
    """Full old trees before the front and on the south bank, small round ones at the pole."""
    kinds = p.d["kinds"]
    zone = unary_union([Polygon(COURT), LineString([(-498, 440), (-452, 406)]).buffer(9)])
    p.d["trees"] = [t for t in p.d["trees"] if not zone.contains(Point(t[0], t[1]))]
    oak, maple = kinds.index("PinOak"), kinds.index("RedMaple")
    for x, y, h, r, k in ((-515.0, 459.0, 17.0, 6.4, oak), (-506.0, 455.4, 15.0, 5.6, maple),
                          (-498.0, 493.0, 14.0, 5.2, maple), (-505.4, 476.2, 5.6, 2.2, maple),
                          (-499.0, 486.8, 5.8, 2.4, maple), (-494.0, 504.0, 12.0, 4.4, oak),
                          (-495.0, 438.0, 18.0, 6.6, oak), (-483.6, 430.4, 17.0, 6.2, maple),
                          (-471.6, 420.4, 19.0, 6.8, oak),
                          (-459.6, 411.0, 16.0, 6.0, maple)):  # fmt: skip
        p.d["trees"].append([x, y, h, r, k])


# the Central School: x from High Street back, y along the street
C_AT, C_TURN, C_LOW = (-399.91, 389.36), (0.89731, -0.44141), 49.29
WINGS = [(2.6, 0.2), (21.3, 0.2), (21.3, 55.3), (2.6, 55.3)]


PANED = {"panes": [3, 3, 3, 2], "head": "none"}
OAK = ("wood", "trim_5a4232", "#5a4232")
SNOW = looks.paint("#efece2")
RED = looks.paint("#9c3a33")


def central(m, p):
    s = Site(m, p, C_AT, C_TURN, C_LOW, TILE[CENTRAL], BRICK2)
    s.mats |= {"white": SNOW, "oak": OAK, "edge": s.mats["edge"], "dark": looks.paint("#2f2c2a")}
    brown = {"frame": "#5a4636"}
    s.mats["frame"] = looks.paint("#5a4636")
    # the ground falls away from High Street: there the lower floor lies in the earth but for the
    # south; a group of four arched windows is 5.4 m long
    long = WINGS[2][1] - WINGS[0][1]
    fours = [50.6, 41.6, 13.9, 4.9]
    front = sorted((long - (y - 0.2 + d)) / long for y in fours for d in (-2.01, -0.67, 0.67, 2.01))
    four = {"w": 1.1, "h": 2.45, "sill": 0.75} | PANED
    slot = {"w": 0.3, "h": 1.2, "sill": 1.3, "panes": [1, 2, 1, 1], "head": "none"}
    up = [[q, "arch", four] for q in front]
    up += [[(long - y + 0.2) / long, "sash", slot] for y in (46.1, 9.4)]
    big = {"w": 1.25, "h": 2.15, "sill": 0.9} | PANED
    back = [[q, "sash", big] for q in (0.035, 0.07, 0.105, 0.155, 0.19, 0.225, 0.775, 0.81, 0.845,
                                       0.895, 0.93, 0.965)]  # fmt: skip
    low = [[q, "sash", {"w": 1.2, "h": 1.7, "sill": 1.0} | PANED] for q in (0.1, 0.17, 0.24, 0.31)]
    s.block(
        WINGS,
        8.0,
        {
            "levels": [0.0, 3.9],
            "windows": {
                "front": {"1": [], "2": sorted(up, key=lambda q: q[0])},
                "back": {"1": back, "2": back},
                "left": {"+": []},
                "right": {"1": low, "2": []},
            },
        }
        | brown,
        crown=(3.4, 2.1),
    )
    pair = {"w": 0.85, "h": 1.9, "sill": 1.0} | PANED
    high = {"w": 1.0, "h": 0.55, "sill": 4.35, "panes": [2, 1, 2, 1], "head": "none"}
    s.block(
        [(1.0, 18.5), (12, 18.5), (12, 36.5), (1.0, 36.5)],
        9.0,
        {
            "levels": [0.0, 3.9],
            "windows": {
                "front": {
                    "1": [],
                    "2": [[q, "arch", pair] for q in (0.17, 0.24, 0.76, 0.83)]
                    + [[q, "sash", high] for q in (0.34, 0.66)],
                },
                "left": {"+": []},
                "right": {"+": []},
            },
        }
        | brown,
        crown=(3.4, 2.4),
    )
    # the range at the back under one long roof: three wall gables, a group of three under each
    mids, wide = (18.4, 27.2, 36.0), 28.4
    at = lambda y: (y - 13.0) / wide  # noqa: E731
    three = {"w": 1.1, "h": 2.7, "sill": 0.75} | PANED
    lower = {"w": 1.2, "h": 2.2, "sill": 0.95} | PANED
    tops = [[at(y + d), "arch" if y == 27.2 else "sash", three] for y in mids
            for d in (-1.32, 0, 1.32)]  # fmt: skip
    foot = [[at(y + d), "sash", lower] for y in (19.6, 34.8) for d in (-1.95, -0.65, 0.65, 1.95)]
    s.block(
        [(11, 13), (23.6, 13), (23.6, 41.4), (11, 41.4)],
        8.9,
        {
            "levels": [0.0, 4.2],
            "windows": {
                "back": {"1": sorted(foot, key=lambda q: q[0]), "2": tops},
                "left": {"+": []},
                "right": {"+": []},
            },
        },
        bare=True,
    )
    long_roof(s, 13.0, 41.4)
    for y in mids:
        wall_gable(s, y)
    columns(s, fours)
    front_door(s)
    back_doors(s)
    south_bay(s)
    for y in (37.0, 18.0):  # short square stacks at the ends of the middle roof
        q = s.xy(4.6, y)
        m.box(q, s.u, (0.75, 0.75), C_LOW + 8.4, C_LOW + 12.3, s.mats["wall"])
        for k, e in enumerate((0.1, 0.2, 0.08)):
            z = C_LOW + 12.3 + 0.18 * k
            m.box(q, s.u, (0.75 + e, 0.75 + e), z, z + 0.18, s.mats["wall"], bottom=True)
    grey, pale = looks.paint("#9a9d9c", "metal"), looks.paint("#d6d7d2", "metal")
    for x, y, a, b in ((12.6, 44.6, 1.0, 2.6), (12.2, 9.6, 1.0, 2.6)):
        m.box(s.xy(x, y), s.u, (a, b), C_LOW + 10.0, C_LOW + 12.1, grey)
    for y in (23.0, 31.0):
        m.box(s.xy(9.0, y), s.u, (0.6, 0.6), C_LOW + 11.4, C_LOW + 11.9, pale)
    entrance_yard(s)
    playground(s)


def long_roof(s, y0, y1):
    """The tiled roof with one ridge along the back range, a gable at each end."""
    z, m, tiles = C_LOW + 8.9, s.m, s.mats["roof"]
    at = lambda x, y, h: (*s.xy(x, y), z + h)  # noqa: E731
    top, ridge, over = 3.9, 17.2, 0.6
    low = -over * top / (23.6 - ridge)
    a, b = y0 - 0.3, y1 + 0.3
    m.poly([at(23.6 + over, a, low), at(23.6 + over, b, low), at(ridge, b, top),
            at(ridge, a, top)], tiles)  # fmt: skip
    m.poly([at(ridge, a, top), at(ridge, b, top), at(11, b, 1.4), at(11, a, 1.4)], tiles)
    m.poly([at(23.6 + over, b, low), at(23.6 + over, a, low), at(23.6 + over, a, low - 0.2),
            at(23.6 + over, b, low - 0.2)][::-1], s.mats["edge"])  # fmt: skip
    m.poly([at(23.6, a, -0.1), at(23.6, b, -0.1), at(23.6 + over, b, low - 0.2),
            at(23.6 + over, a, low - 0.2)][::-1], s.mats["edge"])  # fmt: skip
    for y, way in ((y0, 1), (y1, -1)):
        ring = [at(23.6, y, 0), at(ridge, y, top - 0.05), at(11, y, 1.4), at(11, y, 0)]
        m.poly(ring[::-way], s.mats["wall"])


def wall_gable(s, y, half=2.5, top=3.2):
    """A steep gable of the back wall whose tiles cut into the long roof."""
    z, m = C_LOW + 8.9, s.m
    at = lambda x, q, h: (*s.xy(x, q), z + h)  # noqa: E731
    x0, slope = 23.72, 3.9 / 6.4
    m.poly([at(x0, y - half, -0.5), at(x0, y + half, -0.5), at(x0, y + half, 0), at(x0, y, top),
            at(x0, y - half, 0)], s.mats["wall"])  # fmt: skip
    for k in (-1, 1):  # its cheeks, its two slopes and their edges
        m.poly([at(23.55, y + k * half, -0.5), at(x0, y + k * half, -0.5),
                at(x0, y + k * half, 0.0),
                at(23.55, y + k * half, 0.0)][::-k], s.mats["wall"])  # fmt: skip
        e, low = y + k * (half + 0.3), -0.3 * top / half
        q = [at(x0 + 0.3, e, low), at(x0 + 0.3, y, top), at(23.6 - top / slope, y, top),
             at(23.6 - low / slope - 0.4, e, low)]  # fmt: skip
        m.poly(q[::-k], s.mats["roof"])
        d = [(a, b, c - 0.16) for a, b, c in q[:2]]
        m.poly([q[1], q[0], *d][::k], s.mats["edge"])
        m.poly([d[0], d[1], at(x0, y, top - 0.16), at(x0, e, low - 0.16)][::k], s.mats["edge"])
    m.box(s.xy(x0 + 0.02, y), s.u, (0.03, 0.18), z + 1.3, z + 2.0, s.mats["dark"], True)


def columns(s, groups):
    """Small white columns between the arched windows of the front, a long sill under each four."""
    w, z = s.wall((2.6, 55.3), (2.6, 0.2)), C_LOW + 3.9
    for y in groups:
        c = 55.3 - y
        w.slab(c - 2.75, c + 2.75, z + 0.6, z + 0.75, 0.14, "white")
        for d in (-1.34, 0.0, 1.34):
            x, q, _ = w.at(c + d, 0, 0.06)
            turned(s.m, (x, q), [(0.11, z + 0.75), (0.11, z + 0.85), (0.07, z + 0.9),
                                 (0.065, z + 2.4), (0.12, z + 2.55), (0.12, z + 2.65),
                                 (0.0, z + 2.65)], SNOW, 8)  # fmt: skip
        for d in (-2.01, -0.67, 0.67, 2.01):
            sides.ring(w, c + d, z + 0.75 + 2.45 - 0.55, 0.55, 0.22, "wall", n=8, out=0.05)
    w, z = s.wall((1.0, 36.5), (1.0, 18.5)), C_LOW + 3.9
    for q in (0.205, 0.795):
        x, y, _ = w.at(18 * q, 0, 0.06)
        turned(s.m, (x, y), [(0.09, z + 1.0), (0.06, z + 1.1), (0.055, z + 2.3), (0.1, z + 2.45),
                             (0.0, z + 2.5)], SNOW, 8)  # fmt: skip
        w.slab(18 * q - 1.2, 18 * q + 1.2, z + 0.88, z + 1.0, 0.12, "white")


def front_door(s):
    """One tall round arch of cream stone, brown leaves with many small panes, light over them."""
    w, z, c = s.wall((1.0, 36.5), (1.0, 18.5)), C_LOW + 3.85, 9.0
    half, spring = 1.25, 2.9
    mats, m = s.mats, s.m
    turn = [(c + half * math.cos(math.pi * k / 12), z + spring + half * math.sin(math.pi * k / 12))
            for k in range(13)]  # fmt: skip
    m.poly([w.at(q, h, 0.02) for q, h in [(c - half, z), (c + half, z), *turn]], mats["glass"])
    w.slab(c - half, c + half, z, z + 2.35, 0.05, "oak")
    for k in (-1, 1):
        a, b = sorted((c + k * 0.1, c + k * (half - 0.12)))
        w.flat(a, b, z + 0.85, z + 2.2, "glass", 0.06)
        for j in range(1, 4):
            q = a + (b - a) * j / 4
            w.slab(q - 0.015, q + 0.015, z + 0.85, z + 2.2, 0.075, "oak")
            h = z + 0.85 + 1.35 * j / 4
            w.slab(a, b, h - 0.015, h + 0.015, 0.075, "oak")
    w.slab(c - 0.02, c + 0.02, z, z + 2.35, 0.08, "dark")
    for h in (2.35, 2.85):
        w.slab(c - half, c + half, z + h, z + h + 0.08, 0.07, "oak")
    for q in (-0.42, 0.42):
        w.slab(c + q - 0.03, c + q + 0.03, z + 2.4, z + 3.95, 0.06, "oak")
    n = 11  # the blocks of the arch, each second one a little forward
    for k in range(n):
        t0, t1 = math.pi * k / n, math.pi * (k + 1) / n
        o = 0.16 if k % 2 else 0.12
        ring = [(half, t0), (half + 0.5, t0), (half + 0.5, t1), (half, t1)]
        m.poly([w.at(c + r * math.cos(t), z + spring + r * math.sin(t), o) for r, t in ring],
               mats["stone"])  # fmt: skip
        for (r0, a), (r1, b) in ((ring[1], ring[2]), (ring[3], ring[0])):
            q = [(c + r0 * math.cos(a), z + spring + r0 * math.sin(a)),
                 (c + r1 * math.cos(b), z + spring + r1 * math.sin(b))]  # fmt: skip
            m.poly([w.at(*q[1], 0), w.at(*q[0], 0), w.at(*q[0], o), w.at(*q[1], o)][::-1],
                   mats["stone"])  # fmt: skip
    for k in range(6):
        for d in (-half - 0.5, half):
            h = spring / 6
            w.slab(c + d, c + d + 0.5, z + h * k, z + h * (k + 1) - 0.02, 0.16 if k % 2 else 0.12,
                   "stone")  # fmt: skip
    low = s.p.z(*w.at(c, 0, 3.4)[:2])
    n = 6
    rise = (z - low) / n
    for k in range(n):
        w.slab(c - 1.9, c + 1.9, low - 0.4, z - rise * k - 0.01, 1.4 + 0.32 * k, "stone",
               back=1.4 + 0.32 * (k - 1) if k else 0.0)  # fmt: skip
    for d in (-1.8, 1.8):
        a, b = w.at(c + d, z + 0.95, 0.3), w.at(c + d, z + 0.95, 1.4)
        e = w.at(c + d, low + 0.95, 1.4 + 0.32 * n)
        bar(m, a, b, 0.025, mats["dark"])
        bar(m, b, e, 0.025, mats["dark"])
        for q in (a, b, e):
            m.box(q[:2], s.u, (0.02, 0.02), q[2] - 0.95, q[2], mats["dark"])


def back_doors(s):
    """Two entrances under a hood of red tile, a brown door under the middle gable."""
    w, z, m = s.wall((23.6, 13), (23.6, 41.4)), C_LOW - 0.35, s.m
    for c in (2.2, 26.2):
        leaf(w, c, z, 1.8, 2.3)
        hood = [w.at(c - 1.5, z + 2.9, 1.25), w.at(c + 1.5, z + 2.9, 1.25),
                w.at(c + 1.5, z + 3.75, 0.02), w.at(c - 1.5, z + 3.75, 0.02)]  # fmt: skip
        m.poly(hood, s.mats["roof"])
        under = [(x, y, h - 0.12) for x, y, h in hood]
        m.poly(under[::-1], s.mats["oak"])
        for i, j in ((0, 1), (1, 2), (3, 0)):
            m.poly([under[i], under[j], hood[j], hood[i]], s.mats["edge"])
        for d in (-1.2, 1.2):
            bar(m, w.at(c + d, z + 2.2, 0.06), w.at(c + d, z + 2.85, 1.0), 0.06, s.mats["oak"])
            w.slab(c + d - 0.06, c + d + 0.06, z + 2.0, z + 3.4, 0.12, "oak")
    leaf(w, 14.2, z, 1.0, 2.2)
    w.slab(23.5, 24.4, z + 1.1, z + 1.9, 0.08, "dark")


def leaf(w, c, z, wide, high):
    """A brown door, two leaves if it is wide, with a pane of glass in each."""
    w.slab(c - wide / 2 - 0.08, c + wide / 2 + 0.08, z, z + high + 0.08, 0.05, "oak")
    n = 2 if wide > 1.4 else 1
    for k in range(n):
        a = c - wide / 2 + wide / n * k
        w.flat(a + 0.15, a + wide / n - 0.15, z + 1.0, z + high - 0.15, "glass", 0.06)


def south_bay(s):
    """The wall toward Bloomfield Avenue: one narrow gabled bay with a pair of small windows."""
    w, z, m, c, h = s.wall((2.6, 0.2), (21.3, 0.2)), C_LOW, s.m, 9.4, 1.6
    top, peak, o = z + 8.6, z + 10.4, 0.5
    ring = [(c - h, z - 0.9), (c + h, z - 0.9), (c + h, top), (c, peak), (c - h, top)]
    m.poly([w.at(*q, o) for q in ring], s.mats["wall"])
    for k in (-1, 1):
        q = [w.at(c + k * h, z - 0.9, 0), w.at(c + k * h, z - 0.9, o), w.at(c + k * h, top, o),
             w.at(c + k * h, top, 0)]  # fmt: skip
        m.poly(q[::-k], s.mats["wall"])
        t = [w.at(c + k * (h + 0.25), top - 0.28, o + 0.2), w.at(c, peak + 0.05, o + 0.2),
             w.at(c, peak + 0.05, -3.2), w.at(c + k * (h + 0.25), top - 0.28, -1.0)]  # fmt: skip
        m.poly(t[::k], s.mats["roof"])
        d = [(x, y, v - 0.15) for x, y, v in t[:2]]
        m.poly([t[1], t[0], *d][::-k], s.mats["edge"])
        q = c + k * 0.5
        w.slab(q - 0.36, q + 0.36, z + 5.2, z + 6.6, o + 0.03, "white", back=o)
        w.flat(q - 0.3, q + 0.3, z + 5.26, z + 6.54, "glass", o + 0.035)
        sides.ring(w, q, z + 6.6, 0.0, 0.36, "white", n=8, out=o + 0.03)
        w.slab(q - 0.015, q + 0.015, z + 5.26, z + 6.6, o + 0.05, "white", back=o)
        w.slab(q - 0.3, q + 0.3, z + 5.9, z + 5.93, o + 0.05, "white", back=o)
    w.slab(c - 0.95, c + 0.95, z + 5.05, z + 5.18, o + 0.12, "white", back=o)
    w.slab(c - 0.55, c + 0.55, z - 0.8, z + 1.45, o + 0.05, "dark", back=o)
    # the walled yard of the machines at the corner
    yard = [(-405.2, 384.0), (-397.6, 380.4), (-395.6, 385.0)]
    for a, b in zip(yard, yard[1:], strict=False):
        u = ((b[0] - a[0]) / math.dist(a, b), (b[1] - a[1]) / math.dist(a, b))
        c = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        g = min(s.p.z(*a), s.p.z(*b))
        m.box(c, u, (math.dist(a, b) / 2, 0.15), g - 0.3, g + 2.3, s.mats["wall"])
    for q in ((-401.6, 385.2), (-398.8, 383.8)):
        g = s.p.z(*q)
        m.box(q, s.u, (0.9, 0.9), g - 0.1, g + 1.8, looks.paint("#b9bcb9", "metal"))


def entrance_yard(s):
    """What stands before the front: hedges along the wall, the pole, the school's board."""
    m, p = s.m, s.p
    for y0, y1 in ((38.5, 54.5), (1.0, 17.5)):
        garden.hedge(m, s.xy(1.5, y0), s.xy(1.5, y1), p.z, 0.8, 0.75)
    for y0, y1 in ((29.6, 36.0), (19.0, 25.4)):
        garden.hedge(m, s.xy(0.1, y0), s.xy(0.1, y1), p.z, 0.7, 0.7)
    c = s.xy(-3.4, 23.4)
    z = p.z(*c)
    turned(m, c, [(0.3, z - 0.1), (0.3, z + 0.15), (0.09, z + 0.2), (0.05, z + 9.5),
                  (0.0, z + 9.5)], SNOW, 10)  # fmt: skip
    civic.flag(m, c, z + 9.3, 0.7)
    a, b = s.xy(-5.0, 45.6), s.xy(-5.0, 43.0)
    z = p.z(*a)
    for q in (a, b):
        m.box(q, s.u, (0.06, 0.06), z - 0.2, z + 1.9, OAK, True)
    for i, j in ((a, b), (b, a)):
        w = Wall(m, i, j, s.mats | {"red": RED})
        w.slab(0.06, w.len - 0.06, z + 0.6, z + 1.8, 0.04, "white")
        letters.write(w, "CENTRAL", 0.24, w.len / 2, z + 1.35, "dark", 0.05)
        letters.write(w, "to Glen Ridge", 0.13, w.len / 2, z + 1.1, "dark", 0.05)
        letters.write(w, "a School for a New", 0.1, w.len / 2, z + 0.9, "red", 0.05)
        letters.write(w, "Generation of Students", 0.1, w.len / 2, z + 0.73, "red", 0.05)
    drive_words(s)


def drive_words(s):
    """The yellow words on the half-round drive, along the walk."""
    for text, x, y in (("NO PARKING", -6.2, 34.0), ("FIRE LANE", -6.2, 21.5)):
        for t in letters.word(text, 0.6)[0]:
            pts = [s.xy(x + h, y - a) for a, h in t]
            s.m.poly([(*q, s.p.z(*q) + 0.05) for q in pts], looks.paint("#d9b43a"))


RUBBER = [(-405.4, 382.2), (-391.2, 375.6), (-399.6, 358.8), (-411.6, 364.0), (-411.4, 369.4)]
YARD = [(-398.2, 379.6), (-389.4, 375.4), (-401.4, 350.6), (-405.8, 349.2), (-411.2, 352.4),
        (-414.8, 357.8), (-413.8, 363.4), (-406.0, 381.4)]  # fmt: skip


def shelter(m, p):
    """The open shelter at the playground's south end: a roof of teal-green ribbed metal in two low
    slopes on dark green steel posts, no walls. Its outline and height: the scan; its look: seen
    in the street, October 2026; the two slopes and the ridge: seen from above in Google Earth, by
    eye, December 2026. UNVERIFIED: how many posts it has, which way the ridge runs."""
    at, u, long, deep, low, rise = (-411.27, 354.38), (0.91051, -0.41348), 8.2, 4.2, 2.55, 0.6
    steel, rib = looks.paint("#24483a", "metal"), looks.paint("#1d4a3d", "metal")
    sheets = looks.material("boards", "#255a48")

    def spot(x, y):
        return at[0] + u[0] * x - u[1] * y, at[1] + u[1] * x + u[0] * y

    mid = deep / 2
    foot = max(p.z(*spot(x, y)) for x in (0, long) for y in (0, deep))
    top = lambda y: foot + low + rise * (1 - abs(y - mid) / mid)  # noqa: E731
    pt = lambda x, y, h=0.0: (*spot(x, y), top(y) + h)  # noqa: E731
    for lo, hi in ((0, mid), (mid, deep)):  # two slopes, their undersides, the ribs
        sheet = [pt(0, lo), pt(long, lo), pt(long, hi), pt(0, hi)]
        m.poly(sheet, sheets)
        m.poly([(*q[:2], q[2] - 0.1) for q in sheet[::-1]], steel)
        for k in range(1, 20):
            a, b = long * k / 20 - 0.03, long * k / 20 + 0.03
            m.poly([pt(a, lo, 0.04), pt(b, lo, 0.04), pt(b, hi, 0.04), pt(a, hi, 0.04)], rib)
    m.box(spot(long / 2, mid), u, (long / 2, 0.12), top(mid) - 0.02, top(mid) + 0.07, steel)
    rim = [pt(0, 0), pt(long, 0), pt(long, mid), pt(long, deep), pt(0, deep), pt(0, mid)]
    for a, b in zip(rim, [*rim[1:], rim[0]], strict=True):  # its edge
        m.poly([(*a[:2], a[2] - 0.2), (*b[:2], b[2] - 0.2), b, a], steel)
    for y in (0.5, deep - 0.5):
        w = Wall(m, spot(0.3, y), spot(long - 0.3, y), {"beam": steel})
        w.slab(0, w.len, top(y) - 0.3, top(y) - 0.1, 0.06, "beam", back=-0.06)
        with m.inferred():
            for x in (0.6, long / 2, long - 0.6):
                c = spot(x, y)
                m.box(c, u, (0.07, 0.07), p.z(*c) - 0.3, top(y) - 0.1, steel)


def playground(s):
    """The playground toward Bloomfield Avenue: green rubber, an open shelter, two climbing frames
    with slides, a black fence, a clipped hedge outside it."""
    m, p = s.m, s.p
    civic.laid(m, p, RUBBER, looks.paint("#5d8c74"), 0.05)
    green, tan = looks.paint("#4f8f5b"), looks.paint("#d8c69a")
    shelter(m, p)
    for (x, y), turn in (((-402.0, 374.6), 0.5), ((-405.6, 365.4), 1.4)):
        u = (math.cos(turn), math.sin(turn))
        v = (-u[1], u[0])
        z = p.z(x, y)
        for k, deck in ((-1.6, 1.3), (1.6, 1.7)):
            q = (x + u[0] * k, y + u[1] * k)
            for i in (-0.6, 0.6):
                for j in (-0.6, 0.6):
                    e = (q[0] + u[0] * i + v[0] * j, q[1] + u[1] * i + v[1] * j)
                    m.box(e, u, (0.05, 0.05), z - 0.1, z + deck + 1.6, green)
            m.box(q, u, (0.65, 0.65), z + deck - 0.08, z + deck, tan, True)
            roof = [(q[0] + u[0] * i + v[0] * j, q[1] + u[1] * i + v[1] * j, z + deck + 1.6)
                    for i, j in ((-0.8, -0.8), (0.8, -0.8), (0.8, 0.8), (-0.8, 0.8))]  # fmt: skip
            for a, b in zip(roof, [*roof[1:], roof[0]], strict=True):
                m.poly([a, b, (*q, z + deck + 2.3)], tan)
                m.poly([b, a, (*q, z + deck + 2.3)], tan)
        a, b = (x - u[0], y - u[1], z + 1.3), (x + u[0], y + u[1], z + 1.7)
        bar(m, a, b, 0.3, tan)
        for k, way in ((-1.6, 1), (1.6, -1)):
            q = (x + u[0] * k + v[0] * 0.65 * way, y + u[1] * k + v[1] * 0.65 * way)
            e = (q[0] + v[0] * 2.4 * way, q[1] + v[1] * 2.4 * way)
            bar(m, (*q, z + 1.35), (*e, z + 0.25), 0.22, green if way > 0 else tan)
    ring = [*YARD, YARD[0]]
    for a, b in zip(ring[1:], ring[2:], strict=False):
        rails(s, a, b)
        if a[0] < -401 and b[0] < -401:  # outside, toward the streets
            d = math.dist(a, b)
            n = ((b[1] - a[1]) / d, -(b[0] - a[0]) / d)
            if Polygon(YARD).contains(Point(a[0] + n[0], a[1] + n[1])):
                n = (-n[0], -n[1])
            e = [(q[0] + n[0] * 0.9, q[1] + n[1] * 0.9) for q in (a, b)]
            garden.hedge(m, *e, p.z, 0.8, 0.9)


def rails(s, a, b, high=1.3):
    """A black metal fence from a to b on the ground as it lies."""
    m, p, iron = s.m, s.p, s.mats["dark"]
    n = max(1, round(math.dist(a, b) / 2.4))
    for k in range(n):
        q, e = (tuple(a[i] + (b[i] - a[i]) * (k + j) / n for i in (0, 1)) for j in (0, 1))
        g, h = p.z(*q), p.z(*e)
        m.box(q, s.u, (0.035, 0.035), g - 0.1, g + high + 0.08, iron)
        for f in (0.12, high):
            bar(m, (*q, g + f), (*e, h + f), 0.02, iron)
        for j in range(1, 12):
            t = [q[i] + (e[i] - q[i]) * j / 12 for i in (0, 1)]
            z = g + (h - g) * j / 12
            m.box(t, s.u, (0.009, 0.009), z + 0.12, z + high, iron)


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
        LINK_RING,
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
