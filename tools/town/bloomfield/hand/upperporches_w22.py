"""Houses that the kit builds from their looks (looks/-2_2.json), each with the one thing a look
cannot say: a second open porch, narrower than the one it stands on, with its own posts, arches and
rail; the slanted bars of the diamond panes in a closed porch; a front gable that runs back to the
main ridge; closed parapets at a stair; a wide flight of steps; a wall of rubble at the street;
flower boxes; a star on the wall; dark screens round an upper porch. Seen in the street, 2025 and
2026. UNVERIFIED: all sizes; where the upper porches begin and end; the colour of the star and of
the boxes (the flowers of one house are red, of the others unknown)."""

import math
from pathlib import Path

import houses
import looks
import porches as fore
import sides
from facade import Wall
from shapely.geometry import Point, Polygon

PANES, GABLE, STAIR, WIDE, STAR = "s-220_467", "s-273_450", "s-310_472", "s-287_422", "s-233_434"
BEAMS = {STAR: ("#5c4232", 0.04), "s-294_409": ("#4f382b", 0.08)}  # its paint, how far out
BOXES = ("s-207_412", "s-259_374", "s-227_362")  # the last under the window of the front wall
WHITE = "#ece9e1"
BOX = {"s-207_412": "#6d2527"}  # dark red, the others are of wood painted white
# id: where it stands along the front, how wide and deep, from which height, how far to its roof
UPPER = {
    "s-277_441": {"at": 0.5, "wide": 5.6, "deep": 2.0, "z": 3.65, "tall": 2.85, "bays": 1,
                  "posts": "pier", "arches": "trim", "rise": 0.7, "rail": "wall", "screen": True},
    "s-258_478": {"at": 0.5, "wide": 5.4, "deep": 2.0, "z": 3.65, "tall": 2.8, "bays": 1,
                  "posts": "box", "arches": "trim", "rise": 0.55, "rail": True},
    "s-262_469": {"at": 0.32, "wide": 4.2, "deep": 2.3, "z": 3.65, "tall": 2.8, "bays": 2,
                  "posts": "round", "pairs": True, "rail": True},
    "s-294_409": {"at": 0.55, "wide": 5.6, "deep": 2.2, "z": 3.65, "tall": 2.85, "bays": 1,
                  "posts": "pier", "arches": "wall", "rise": 0.45, "rail": "wall",
                  "colors": {"trim": "#dccb9b"}, "edge": "#4f382b"},
}  # fmt: skip
SCREENED = ("s-317_459", STAIR)  # the upper one of two porches
IDS = (*UPPER, PANES, GABLE, STAIR, WIDE, STAR, *BOXES, SCREENED[0])
BACK = {"s": "n", "n": "s", "e": "w", "w": "e"}


class House(houses.House):
    """A house of the kit: one with wide steps, one with a gable up to the ridge, one with a wall
    of rubble."""

    def set_doors(self, porches):
        super().set_doors(porches)
        if self.row["id"] == WIDE:  # the steps and the bay before them follow the group's width
            self.groups = [(t, 1.3) for t, _ in self.groups]

    aloft = False  # while the posts of an upper porch are set

    def before_a_door(self, q):
        return not self.aloft and super().before_a_door(q)

    def solid(self, colour, kind):
        if self.row["id"] == STAIR and kind == "wall":
            return looks.material("fieldstone", colour)
        return super().solid(colour, kind)

    def dormer(self, d, spec=None):
        super().dormer(d, spec)
        y0, y1, s, top = d[2:]
        if self.row["id"] == GABLE and s == "w":  # the kit's roof ends 5 m in from the eaves
            p, mid, eaves = self.main, (y0 + y1) / 2, top - (y1 - y0) * 0.3
            a, b = p.x0 + 4.98, p.x0 + p.run_to(top - p.low)
            for y in (y0, y1):
                ring = [(a, y, eaves), (b, y, eaves), (b, mid, top), (a, mid, top)]
                self.face(fore.outward(ring, (0, 0, 1)), "roof")


def upper(h, spec):
    """An open porch on the roof of the one below it."""
    s = h.head
    (lo, hi), way = h.extent[s], sum(fore.OUT[s])
    mid, half = lo + (hi - lo) * spec["at"], spec["wide"] / 2
    a, b = sorted((h.sign(s) * (mid - half), h.sign(s) * (mid + half)))
    wall = h.wall_line(h.owner(s, mid, 2), s)
    c, d = sorted((wall, wall + way * spec["deep"]))
    x0, x1, y0, y1 = (a, b, c, d) if s in "sn" else (c, d, a, b)
    line = {"s": ((x0, y0), (x1, y0)), "e": ((x1, y0), (x1, y1)), "n": ((x1, y1), (x0, y1)),
            "w": ((x0, y1), (x0, y0))}  # fmt: skip
    back = BACK[s]
    z, top = spec["z"] + 0.04, spec["z"] + spec["tall"]
    ring = [h.xy(*q) for q in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    edge = looks.paint(spec["edge"], "wood") if "edge" in spec else h.mats["trim"]
    h.m.prism(ring, h.low + z - 0.04, h.low + z, h.mats["floor"])
    h.m.prism(ring, h.low + top, h.low + top + 0.16, edge, bottom=True)
    h.aloft = True
    for side in "senw":
        if side != back:
            if spec.get("screen"):
                screen(h, line[side], z, top - 0.5)
            n = spec["bays"] if side == s else 1
            long = spec["wide"] if side == s else spec["deep"]
            cuts = [long * k / n for k in range(n + 1)]
            fore.bay(h, line[side], side, cuts, (), z, lambda *q: top, spec)


def screen(h, ends, z0, z1):
    """Dark insect screens between the rail and the beam of a porch, behind its posts."""
    w = Wall(h.m, h.xy(*ends[0]), h.xy(*ends[1]), h.mats | {"mesh": looks.paint("#34393c")})
    n = max(1, round(w.len / 1.4))
    for k in range(n):
        a, b = 0.12 + (w.len - 0.24) * k / n, 0.12 + (w.len - 0.24) * (k + 1) / n
        w.flat(a, b, h.low + z0 + 0.1, h.low + z1, "mesh", -0.24)
        w.slab(b - 0.03, b + 0.03, h.low + z0 + 0.1, h.low + z1, -0.2, "trim", back=-0.23)


def screens(h):
    """The same on the upper one of two porches that the kit draws one over the other."""
    p = next(q for q in h.parts if q not in h.solids)
    deck = h.base + h.storey(None)
    for ends in porch_lines(h).values():
        screen(h, ends, deck, p.low - 0.3)


def porch_lines(h):
    """The porch before the front, as porches.porch sets it out: its open sides {side: ends}."""
    p, s = next(q for q in h.parts if q not in h.solids), h.head
    i = dict.fromkeys("senw", 0.25) | {BACK[s]: 0.0}
    x0, x1, y0, y1 = p.x0 + i["w"], p.x1 - i["e"], p.y0 + i["s"], p.y1 - i["n"]
    line = {"s": ((x0, y0), (x1, y0)), "e": ((x1, y0), (x1, y1)), "n": ((x1, y1), (x0, y1)),
            "w": ((x0, y1), (x0, y0))}  # fmt: skip
    return {side: ends for side, ends in line.items() if side != BACK[s]}


def panes(h):
    """The windows of the closed porch: [(its side, the wall, from, to)] in metres."""
    spec = next(q for q in h.look["porches"] if q["kind"] == "enclosed")
    out = []
    for side, (a, b) in porch_lines(h).items():
        w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats)
        k, doors = max(1, round(w.len / 2.4)), []
        cuts = [w.len * j / k for j in range(k + 1)]
        if side == h.head:
            begin = h.sign(side) * (a[0] if side in "sn" else a[1])
            doors = [(t - begin, half) for t, half in h.groups]
            step = w.len / spec["bays"] if spec.get("bays") else 2.5
            cuts, _ = fore.spaced(w.len, doors + doors, doors, step)
        for c, d in zip(cuts, cuts[1:], strict=False):
            if d - c > 0.9 and not any(c <= t <= d for t, _ in doors):
                out.append((side, w, c + 0.225, d - 0.225))
    return out


def diamonds(h, out, step=0.3, wide=0.028):
    """The bars of the diamond panes, laid before the glass of the closed porch."""
    z0, high = h.low + h.base + 0.75, 1.45
    for _, w, s0, s1 in panes(h):
        for lean in (1, -1):
            for k in range(-int(high / step) - 1, int((s1 - s0 + high) / step) + 2):
                foot = s0 + k * step if lean > 0 else s1 - k * step
                ends = []
                for t in (0.0, 1.0):  # cut to the pane, as heights over its foot
                    edge = s0 if (t == 0) == (lean > 0) else s1
                    ends.append(min(max((edge - foot) * lean, 0.0), high))
                u, v = min(ends), max(ends)
                if v - u < 0.08:
                    continue
                q = [(foot + lean * u, u), (foot + lean * v, v)]
                ring = [(q[0][0] - wide, q[0][1]), (q[0][0] + wide, q[0][1]),
                        (q[1][0] + wide, q[1][1]), (q[1][0] - wide, q[1][1])]  # fmt: skip
                h.m.poly([w.at(t, z0 + z, out) for t, z in ring], h.mats["frame"])


def flower_box(w, s0, s1, z, colour=WHITE):
    """A long box under a window whose sill lies at `z`, with leaves and red flowers."""
    v = Wall(w.m, w.at(0, 0)[:2], w.at(w.len, 0)[:2], w.mats | {
        "box": looks.paint(colour, "wood"), "leaf": looks.paint("#4d6b35", "grass"),
        "bloom": looks.paint("#c22f31", "grass")})  # fmt: skip
    z -= 0.16
    v.slab(s0, s1, z - 0.24, z, 0.3, "box", back=0.03)
    v.slab(s0 + 0.04, s1 - 0.04, z, z + 0.09, 0.26, "leaf", back=0.07)
    n = max(2, round((s1 - s0) / 0.2))
    for k in range(n):
        s, up = s0 + (s1 - s0) * (k + 0.5) / n, 0.03 * (k * 7 % 3)
        v.slab(s - 0.06, s + 0.06, z + 0.06 + up, z + 0.17 + up, 0.28 - up, "bloom", back=0.12)


def wall_at(h, at):
    """The front wall of the ground floor at a share of the front, and that share in metres."""
    s = h.head
    lo, hi = h.extent[s]
    p = h.owner(s, lo + (hi - lo) * at, 1)
    a, b = p.side(s)
    return Wall(h.m, h.xy(*a), h.xy(*b), h.mats), lo + (hi - lo) * at - h.line(p, s)[0]


def boxes(h):
    z = h.low + h.base + 0.75
    if h.row["id"] != BOXES[-1]:
        for side, w, s0, s1 in panes(h):
            if side == h.head:
                flower_box(w, s0, s1, z, BOX.get(h.row["id"], WHITE))
        return
    at, kind, more = next(q for q in sides.row_of(h.look, "front", 1) if q[1] == "pair")
    w, s = wall_at(h, at)
    half = sides.size(kind, more)[0] / 2
    flower_box(w, s - half, s + half, z)


def star(h, at=0.655, r=0.3):
    """A star of five points between the door and the window."""
    w, s = wall_at(h, at)
    z, mat = h.low + h.base + 1.75, looks.paint("#5c4232", "metal")
    far = [r, r * 0.4] * 5
    q = lambda k: w.at(s - far[k] * math.sin(math.pi * k / 5),  # noqa: E731
                       z + far[k] * math.cos(math.pi * k / 5), 0.05)  # fmt: skip
    for k in range(0, 10, 2):
        h.m.poly([w.at(s, z, 0.05), q(k - 1), q(k), q(k + 1)], mat)


def beam(h):
    """The dark beam of a porch whose posts are of another colour, before the kit's own."""
    p = next(q for q in h.parts if q not in h.solids)
    (colour, out), z = BEAMS[h.row["id"]], h.low + p.low
    for a, b in porch_lines(h).values():
        w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats | {"beam": looks.paint(colour, "wood")})
        w.slab(0.05, w.len - 0.05, z - 0.38, z - 0.08, out, "beam", back=-0.2)


def parapets(h, thick=0.07):
    """Closed sides at the stair before the porch, over the kit's open rails."""
    screens(h)
    s, away = h.head, fore.OUT[h.head]
    (a, b), spec = porch_lines(h)[s], h.look["porches"][0]
    run, share = spec["flight"], spec.get("steps")
    mat, along = looks.paint("#6b3a2e", "wood"), h.u if s in "sn" else h.v
    if share is None:
        ways = [(t * h.sign(s), half) for t, half in h.groups]
    else:  # the look says where on the porch the stair lies, not before the door
        k = 0 if s in "sn" else 1
        ways = [(a[k] + (b[k] - a[k]) * share, fore.FREE)]
    for t, half in ways:
        mid = (t, a[1]) if s in "sn" else (a[0], t)
        spot = lambda d, e, m=mid: h.xy(m[0] + away[0] * d + away[1] * e,  # noqa: E731
                                        m[1] + away[1] * d + away[0] * e)  # fmt: skip
        foot = h.ground(*spot(run, 0))
        top = h.low + h.base
        for e in (0.15 - half, half - 0.15):
            ends = [(0.0, top - 0.3, top + 0.95), (run + 0.03, foot - 0.1, foot + 1.15)]
            faces = {}
            for k in (-1, 1):
                faces[k] = [(*spot(d, e + k * thick), z) for d, *zs in ends for z in zs]
                p, q, r, u = faces[k]
                turn = away[1] + away[0]  # `e` grows along or against the front's own axis
                h.m.poly(fore.outward([p, r, u, q], (along[0] * k * turn, along[1] * k * turn, 0)),
                         mat)  # fmt: skip
            f, g = faces[-1], faces[1]
            h.m.poly(fore.outward([f[1], f[3], g[3], g[1]], (0, 0, 1)), mat)
            way = h.xy(*away)
            way = (way[0] - h.at[0], way[1] - h.at[1], 0)
            h.m.poly(fore.outward([f[2], g[2], g[3], f[3]], way), mat)


MADE = {STAIR: parapets, SCREENED[0]: screens, STAR: star, **dict.fromkeys(BOXES, boxes)}


def build(m, p):
    table, road = looks.table(Path(__file__).parent.parent), p.shape("road")
    for b in p.d["buildings"]:
        if b["id"] not in IDS:
            continue
        known = table[b["id"]]
        h = House(m, b, looks.home_mats(b, known), p.z, lambda x, y: road.distance(Point(x, y)))
        detail = p.own.detail(Polygon(b["body"][0][0]))
        with m.inferred(looks.guessed(b, known).__contains__):
            h.build(detail)
        if b["id"] == PANES:
            if detail:  # with the least detail the panes lie on the wall
                with m.inferred():
                    diamonds(h, -0.045 if detail > 1 else 0.02)
        elif b["id"] in MADE:
            if detail:
                with m.inferred():
                    MADE[b["id"]](h)
        elif b["id"] in UPPER:
            with m.inferred(), h.painted(UPPER[b["id"]]):
                upper(h, UPPER[b["id"]])
        if b["id"] in BEAMS and detail:
            with m.inferred():
                beam(h)
        if h.doorway:
            p.homes.append((b["id"], *h.doorway))
        p.fronts += h.fronts
