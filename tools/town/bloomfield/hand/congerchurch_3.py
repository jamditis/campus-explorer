"""The white church on Conger Street, as it was seen in the street in October 2026: a high square
front with a stepped top between two piers of pink brick, a round window with a cross, a door under
a pointed arch, clipped cones of evergreen and a blue sign,
pairs of pointed lights in the low wings. Its look stands in looks/-1_-4.json.
UNVERIFIED: every size, the back and the sides, how many cones there are, where the sign stands."""

import math
from pathlib import Path

import houses
import looks
from garden import cypress
from openings import Face, bar, circle, pointed
from shapely.geometry import Point, Polygon, box

ID = "1238387564"


def tracery(h, mats):
    """The windows of the front's two low wings are pairs of pointed lights in brown wood; a pier
    of pink brick at the outer corner of each."""
    part, (lo, hi) = h.parts[1], h.extent[h.head]
    a, b = part.side(h.head)
    w, t0 = Face(h.m, h.xy(*a), h.xy(*b), mats), h.line(part, h.head)[0]
    for at, kind, more in h.look["windows"]["front"]["1"]:
        if kind != "lancet":
            continue
        s, half, z = lo + (hi - lo) * at - t0, more["w"] / 2, h.low + h.base + more["sill"]
        top, spring = z + more["h"], z + more["h"] - 1.45
        whole = Polygon(pointed(s, half, z, spring, top, 8))
        lights = [Polygon(pointed(s + e * half / 2, half / 2 - 0.09, z + 0.1, spring - 0.1,
                                  spring + 0.6, 8)) for e in (-1, 1)]  # fmt: skip
        eye = Polygon(circle(s, spring + 0.78, 0.2))
        wood = whole.difference(whole.buffer(-0.1)) | whole.intersection(
            box(s - 0.05, z, s + 0.05, spring + 0.5))  # fmt: skip
        for q in (*lights, eye):
            wood |= q.buffer(0.07).difference(q).intersection(whole)
        w.raised(wood, "wood", 0.1, 0.0)
    for s in (0.0, w.len - 0.6):
        w.slab(s, s + 0.6, h.low - 0.4, h.low + part.low - 0.25, 0.14, "pink")


def wide_steps(m, p, h, w, mid, deep=1.2, tread=0.28):
    """The steps of the kit's stoop, wider, as wide as its landing; how far they go."""
    foot = h.low + h.base
    drop = foot - p.z(*w.at(mid, 0, deep + 0.9)[:2])
    n = max(0, min(9, math.ceil(drop / 0.19) - 1))
    for k in range(n):
        for s in (mid - 1.225, mid + 1.225):
            c = w.at(s, 0, deep + tread * (k + 0.5))[:2]
            m.box(c, w.u, (0.475, tread / 2), p.z(*c) - 0.2, foot - (k + 1) * drop / (n + 1),
                  h.mats.get("steps", h.mats["floor"]))  # fmt: skip
    return deep + tread * n


def build(m, p):
    b = next((q for q in p.d["buildings"] if q["id"] == ID), None)
    if not b:
        return
    known, road = looks.table(Path(__file__).parents[1])[ID], p.shape("road")
    home = houses.House(m, b, looks.home_mats(b, known), p.z,
                        lambda x, y: road.distance(Point(x, y)))  # fmt: skip
    with m.inferred(looks.guessed(b, known).__contains__):
        home.build(p.own.detail(Point(b["at"])))
    part = home.parts[0]
    high = known["parts"][0][5]
    mats = home.mats | {"pink": looks.material("brick", "#c08f84"), "dark": looks.paint("#3a4048"),
                        "wood": looks.paint("#4a3428")}  # fmt: skip
    x0, x1, y0 = (home.wall_line(part, s) for s in "wes")
    w = Face(m, home.xy(x0, y0), home.xy(x1, y0), mats)
    n, mid, low = w.len, w.len / 2, b["low"]
    top = low + high
    # the front goes on over the roof in steps
    shape = Polygon([(0, top - 0.4), (n, top - 0.4), (n, top + 0.5), (n - 1.2, top + 0.5),
                     (n - 1.2, top + 1.0), (n - 2.0, top + 1.0), (n - 2.0, top + 1.5),
                     (2.0, top + 1.5), (2.0, top + 1.0), (1.2, top + 1.0), (1.2, top + 0.5),
                     (0, top + 0.5)])  # fmt: skip
    w.raised(shape, "wall", 0.06, -0.35)
    for s0, s1, z in ((1.2, 2.0, 1.0), (2.0, n - 2.0, 1.5), (n - 2.0, n - 1.2, 1.0)):
        w.slab(s0 - 0.05, s1 + 0.05, top + z, top + z + 0.1, 0.12, "trim", back=-0.4)
    for s in (-0.1, n - 0.8):  # the piers
        w.slab(s, s + 0.9, low - 0.4, top + 0.75, 0.3, "pink", back=-0.4)
        w.slab(s - 0.06, s + 0.96, top + 0.75, top + 0.9, 0.36, "trim", back=-0.45)
    # the round window with a cross in it
    z, r = low + 8.0, 0.95
    w.sheet(Polygon(circle(mid, z, r)), "dark", 0.02)
    w.surround(circle(mid, z, r), 0.16, 0.08)
    w.raised(box(mid - 0.07, z - r, mid + 0.07, z + r)
             | box(mid - 0.6, z + 0.12, mid + 0.6, z + 0.26), "trim", 0.05)  # fmt: skip
    # the arch over the door that the look sets
    foot = low + home.base
    hole = pointed(mid, 1.15, foot, foot + 2.6, foot + 4.3, 8)
    head = Polygon(hole).intersection(box(0, foot + 2.56, n, foot + 5))
    w.sheet(head, "wood", 0.03)
    w.sheet(head.buffer(-0.16), "dark", 0.045)
    w.sheet(box(mid - 0.05, foot + 2.56, mid + 0.05, foot + 4.2).intersection(head), "wood", 0.055)
    w.surround(hole, 0.2, 0.1, foot=foot)
    tracery(home, mats)
    iron = looks.paint("#2f3032", "metal")
    with m.inferred():
        far = wide_steps(m, p, home, w, mid)
        for s in (mid - 1.6, mid + 1.6):  # the rails of the steps
            end = p.z(*w.at(s, 0, far)[:2])
            rail = [w.at(s, foot + 0.9, 0.05), w.at(s, foot + 0.9, 1.2), w.at(s, end + 0.9, far)]
            for a, e in zip(rail, rail[1:], strict=False):
                bar(m, a, e, 0.025, iron)
            for (x, y, z), low_ in zip(rail[1:], (foot, end), strict=True):
                m.box((x, y), w.u, (0.025, 0.025), low_ - 0.1, z, iron)
        green = looks.paint("#43583a", "grass")
        for s in (-1.5, 0.9, n - 0.9, n + 1.5):  # clipped cones before the front
            x, y, _ = w.at(s, 0, 1.5)
            cypress(m, (x, y), p.z(x, y), 0.55, 1.7, green)
        x, y, _ = w.at(n + 2.6, 0, 4.2)
        z = p.z(x, y)
        m.box((x, y), w.u, (0.05, 0.05), z - 0.2, z + 2.2, looks.paint("#2f4f86", "metal"))
        m.box((x, y), w.u, (0.5, 0.04), z + 1.3, z + 2.1, looks.paint("#2f4f86", "metal"))
