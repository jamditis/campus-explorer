"""Houses that the kit builds from their looks (looks/-2_2.json), each with the one thing a look
cannot say: a second open porch, narrower than the one it stands on, with its own posts, arches and
rail; and the slanted bars of the diamond panes in a closed porch. Seen in the street, 2025 and
2026. UNVERIFIED: the sizes of the upper porches and where they begin and end, and the size of the
panes."""

from pathlib import Path

import houses
import looks
import porches as fore
from facade import Wall
from shapely.geometry import Point, Polygon

PANES = "s-220_467"
WHITE = "#ece9e1"
# id: where it stands along the front, how wide and deep, from which height, how far to its roof
UPPER = {
    "s-294_409": {"at": 0.243, "wide": 4.8, "deep": 2.0, "z": 3.65, "tall": 2.75, "bays": 1,
                  "posts": "box", "arches": "wall", "rise": 0.5, "rail": True,
                  "colors": {"trim": "#d9cbab"}},
    "s-277_441": {"at": 0.5, "wide": 5.6, "deep": 2.0, "z": 3.65, "tall": 2.85, "bays": 2,
                  "posts": "pier", "arches": "trim", "rise": 0.7, "rail": "wall"},
    "s-258_478": {"at": 0.5, "wide": 5.4, "deep": 2.0, "z": 3.65, "tall": 2.8, "bays": 1,
                  "posts": "box", "arches": "trim", "rise": 0.55, "rail": True},
    "s-262_469": {"at": 0.5, "wide": 7.0, "deep": 2.3, "z": 3.65, "tall": 2.8, "bays": 3,
                  "posts": "round", "pairs": True, "rail": True},
    "s-306_385": {"at": 0.64, "wide": 4.4, "deep": 2.0, "z": 3.4, "tall": 2.8, "bays": 2,
                  "posts": "square", "rail": True},
}  # fmt: skip
IDS = (*UPPER, PANES)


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
    back = {"s": "n", "n": "s", "e": "w", "w": "e"}[s]
    z, top = spec["z"] + 0.04, spec["z"] + spec["tall"]
    ring = [h.xy(*q) for q in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    h.m.prism(ring, h.low + z - 0.04, h.low + z, h.mats["floor"])
    h.m.prism(ring, h.low + top, h.low + top + 0.16, h.mats["trim"], bottom=True)
    for side in "senw":
        if side != back:
            n = spec["bays"] if side == s else 1
            long = spec["wide"] if side == s else spec["deep"]
            cuts = [long * k / n for k in range(n + 1)]
            fore.bay(h, line[side], side, cuts, (), z, lambda *q: top, spec)


def diamonds(h, step=0.3, wide=0.028):
    """The bars of the diamond panes, laid before the glass of the closed porch."""
    s = h.head
    p = next(q for q in h.parts if q not in h.solids)
    spec = next(q for q in h.look["porches"] if q["kind"] == "enclosed")
    x0, x1, y0, y1 = p.x0 + 0.25, p.x1 - 0.25, p.y0 + 0.25, p.y1 - 0.25
    a, b = {"s": ((x0, y0), (x1, y0)), "e": ((x1, y0), (x1, y1)), "n": ((x1, y1), (x0, y1)),
            "w": ((x0, y1), (x0, y0))}[s]  # fmt: skip
    w = Wall(h.m, h.xy(*a), h.xy(*b), h.mats)
    begin = h.sign(s) * (a[0] if s in "sn" else a[1])
    doors = [(t - begin, half) for t, half in h.groups]
    cuts, _ = fore.spaced(w.len, doors + doors, doors, w.len / spec["bays"])
    z0 = h.low + h.base + 0.75
    for c, d in zip(cuts, cuts[1:], strict=False):
        if d - c <= 0.9 or any(c <= t <= d for t, _ in doors):
            continue
        s0, s1, high = (c + d) / 2 - (d - c - 0.45) / 2, (c + d) / 2 + (d - c - 0.45) / 2, 1.45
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
                h.m.poly([w.at(t, z0 + z, -0.045) for t, z in ring], h.mats["frame"])


def build(m, p):
    table, road = looks.table(Path(__file__).parent.parent), p.shape("road")
    for b in p.d["buildings"]:
        if b["id"] not in IDS:
            continue
        known = table[b["id"]]
        h = houses.House(
            m, b, looks.home_mats(b, known), p.z, lambda x, y: road.distance(Point(x, y))
        )
        detail = p.own.detail(Polygon(b["body"][0][0]))
        with m.inferred(looks.guessed(b, known).__contains__):
            h.build(detail)
        if b["id"] == PANES:
            if detail > 1:
                with m.inferred():
                    diamonds(h)
        else:
            with m.inferred(), h.painted(UPPER[b["id"]]):
                upper(h, UPPER[b["id"]])
        if h.doorway:
            p.homes.append((b["id"], *h.doorway))
        p.fronts += h.fronts
