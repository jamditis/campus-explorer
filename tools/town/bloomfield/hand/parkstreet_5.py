"""Two apartment houses by the green of which a look says all but a few pieces
(looks/-1_0.json): the
one beside the church, with its flat pointed (Tudor) stone doorway and its fire escape, and its twin
west of it: a high stone basement, corner stones round every window, a pointed stone doorway with a
carved balcony over it, steps with iron rails, a low hedge, an iron fence before the court between.

The east one: what shows of it beside the church on photographs of 2010 and 2024. The west one: seen
in the street, view of 2017. UNVERIFIED: every size."""

import json
from pathlib import Path

import build as town
import looks
import sides
from openings import Face
from shapely.geometry import LineString, Polygon
from shapely.geometry import box as rect

FLATS = "1075613346"
GRAND = "1075613345"
IDS = (FLATS, GRAND)
FILE = Path(__file__).parent.parent / "looks" / "-1_0.json"


def tudor(mid, half, foot, spring, head):
    """A flat pointed opening: round at the shoulders, then nearly straight up to the point."""
    rise = head - spring
    right = [
        (half * s, spring + rise * z) for s, z in ((1, 0), (0.95, 0.27), (0.8, 0.48), (0.62, 0.61))
    ]
    return [(mid - half, foot), (mid + half, foot), *((mid + s, z) for s, z in right), (mid, head),
            *((mid - s, z) for s, z in right[::-1])]  # fmt: skip


def doorway(f, mid, low):
    """The stone front before the wall with the pointed arch in it, the door on the height `low`."""
    half, foot = 1.2, low - 0.1
    hole = Polygon(tudor(mid, half, foot, low + 2.55, low + 3.35))
    panel = rect(mid - 1.9, foot, mid + 1.9, low + 4.3)
    f.sheet(panel.difference(hole), "stone", 0.4)
    f.rim(hole, "stone", 0.0, 0.4)
    for s in (mid - 1.9, mid + 1.6):  # its ends stand out a little more
        f.slab(s, s + 0.3, foot, low + 4.5, 0.55, "stone")
    f.slab(mid - 2.0, mid + 2.0, low + 4.3, low + 4.55, 0.6, "stone")


def corner_stones(f, rows, levels, low):
    """Long and short stones at both sides of every window of a wall."""
    for n, z in enumerate(levels):
        for at, kind, more in sides.items(rows.get(str(n + 1), rows.get("+"))):
            if kind in sides.DOORS:
                continue
            wide, tall, sill, _ = sides.size(kind, more)
            foot, high = low + z + sill, tall / 6
            for k in range(6):
                out = 0.36 if k % 2 == 0 else 0.2
                for way in (-1, 1):
                    s, e = sorted(
                        (at * f.len + way * wide / 2, at * f.len + way * (wide / 2 + out))
                    )
                    f.flat(s, e, foot + high * k, foot + high * (k + 1) - 0.015, "stone", 0.03)


def grand(m, p, b, known, road, detail):
    town.block(m, p, b, known, looks.of(b, known), [], road, detail)
    ring, low = b["body"][0][0], b["low"]
    mats = looks.of(b, known)["mats"] | {
        "iron": ("metal", "trim_26282a", "#26282a"),
        "stone": looks.material("limestone", known["trim"]),
        "pale": looks.material(*known["base"]),
        "hedge": ("grass", "fence_hedge_3f5230", "#3f5230"),
    }
    walls = {
        k: Face(m, ring[n], ring[n + 1], mats) for n, k in enumerate(("left", "front", "right"))
    }
    f = walls["front"]
    mid = next(at for at, kind, _ in known["windows"]["front"]["1"] if kind == "double") * f.len
    landing, high = 0.45, 1.4
    for name, w in walls.items():
        gaps = [(0, mid - 1.9), (mid + 1.9, w.len)] if name == "front" else [(0, w.len)]
        for s, e in gaps:  # the basement
            w.slab(s, e, low - 0.4, low + high, 0.07, "pale")
            w.slab(s, e, low + high, low + high + 0.2, 0.13, "stone")
        corner_stones(w, known["windows"][name], known["levels"], low)
    top = b["body"][0][1]
    for q in known["parapets"]:  # the raised ornaments of the parapet, of its stone
        line = [(s * f.len, top + h) for s, h in q["line"]]
        crest = Polygon([(0, top - 0.02), *line, (f.len, top - 0.02)])
        f.sheet(crest.buffer(0), "stone", 0.03)
    doorway(f, mid, low + landing)
    # the balcony over it: two brackets, the floor, a parapet of three carved panels
    z = low + landing + 4.55
    for s in (mid - 1.35, mid + 1.1):
        f.slab(s, s + 0.25, z - 0.5, z, 0.85, "stone")
    f.slab(mid - 1.7, mid + 1.7, z, z + 0.16, 1.05, "stone")
    f.slab(mid - 1.6, mid + 1.6, z + 0.16, z + 0.8, 0.95, "stone", back=0.8)
    for s in (mid - 1.6, mid + 1.45):
        f.slab(s, s + 0.15, z + 0.16, z + 0.8, 0.8, "stone")
    f.slab(mid - 1.7, mid + 1.7, z + 0.8, z + 0.92, 1.02, "stone", back=0.75)
    for k in range(3):
        s = mid - 1.02 + 1.02 * k
        f.raised(rect(s - 0.4, z + 0.24, s + 0.4, z + 0.72).difference(
            rect(s - 0.32, z + 0.32, s + 0.32, z + 0.64)), "pale", 0.99, 0.95)  # fmt: skip
        f.raised(LineString([(s, z + 0.36), (s, z + 0.6)]).buffer(0.09), "pale", 1.0, 0.95)
    # a landing, two steps and their rails
    f.slab(mid - 1.6, mid + 1.6, low - 0.4, low + landing, 1.5, "pale")
    for k in (1, 2):
        out = 1.5 + 0.32 * (3 - k)
        f.slab(mid - 1.6, mid + 1.6, low - 0.4, low + 0.15 * k, out, "pale")
    for s in (mid - 1.5, mid + 1.5):
        for o0, o1, z0, z1 in ((0.6, 1.5, landing, landing), (1.5, 2.1, landing, 0.1)):
            for lift in (0.15, 0.9):
                q = [f.at(s, low + z0 + lift, o0), f.at(s, low + z1 + lift, o1),
                     f.at(s, low + z1 + lift + 0.06, o1), f.at(s, low + z0 + lift + 0.06, o0)]  # fmt: skip  # noqa: E501
                m.poly(q, mats["iron"])
                m.poly(q[::-1], mats["iron"])
            for k in range(6):
                o, h = o0 + (o1 - o0) * k / 5, z0 + (z1 - z0) * k / 5
                m.box(f.at(s, 0, o)[:2], f.u, (0.015, 0.015), low + h, low + h + 0.93, mats["iron"])
    # the hedge before the front, the fence before the court towards the twin
    for s, e in ((0.4, mid - 2.2), (mid + 2.2, f.len - 0.4)):
        n = round((e - s) / 2.4)
        for k in range(n):
            c = f.at(s + (e - s) * (k + 0.5) / n, 0, 1.3)[:2]
            m.box(c, f.u, ((e - s) / n / 2, 0.35), p.z(*c) - 0.3, p.z(*c) + 0.7, mats["hedge"])
    s, e = f.len + 0.1, f.len + 7.1
    c = f.at((s + e) / 2, 0, -0.3)[:2]
    foot = p.z(*c)
    for h in (0.15, 1.2):
        m.box(c, f.u, ((e - s) / 2, 0.02), foot + h, foot + h + 0.05, mats["iron"], bottom=True)
    for k in range(48):
        half = 0.035 if k % 8 == 0 else 0.01
        c = f.at(s + (e - s) * k / 47, 0, -0.3)[:2]
        m.box(c, f.u, (half, half), p.z(*c) - 0.1, foot + 1.35, mats["iron"])


def apartments(m, p, b, known, near, road, detail):
    town.block(m, p, b, known, looks.of(b, known), near, road, detail)
    ring = b["body"][0][0]
    mats = looks.of(b, known)["mats"] | {
        "iron": ("metal", "trim_3a2f2b", "#3a2f2b"),
        # fmt: skip
        "stone": looks.material("limestone", "#dcd3bd"),
    }
    f = Face(m, ring[1], ring[2], mats)  # the south front, from the west
    low, mid = b["low"], 0.43 * f.len
    with m.inferred():
        # the doorway: a stone front before the wall with a flat pointed arch in it
        doorway(f, mid, low)
        # the fire escape: a balcony on each upper floor before the paired windows, stairs between
        a, c, deep = 0.55 * f.len, 0.7 * f.len, 1.05
        rows = [low + z + 0.35 for z in known["levels"][1:]]
        for z in rows:
            f.slab(a, c, z - 0.07, z, deep, "iron")
            for z1 in (z + 0.5, z + 0.95):
                m.box(
                    f.at((a + c) / 2, 0, deep)[:2],
                    f.u,
                    ((c - a) / 2, 0.02),
                    z1 - 0.04,
                    z1,
                    mats["iron"],
                    bottom=True,
                )
                for s in (a, c):
                    m.box(
                        f.at(s, 0, deep / 2)[:2],
                        f.u,
                        (0.02, deep / 2),
                        z1 - 0.04,
                        z1,
                        mats["iron"],
                        bottom=True,
                    )
            for k in range(9):
                m.box(
                    f.at(a + (c - a) * k / 8, 0, deep)[:2],
                    f.u,
                    (0.015, 0.015),
                    z,
                    z + 0.95,
                    mats["iron"],
                )
        for z0, z1 in zip(rows, rows[1:], strict=False):
            for o in (0.45, 0.95):
                s0, s1 = a + 0.5, c - 0.6
                for lift in (0.0, 0.5):
                    q = [f.at(s0, z0 + lift, o), f.at(s1, z1 + lift, o),
                    f.at(s1, z1 + lift + 0.1, o),
                         f.at(s0, z0 + lift + 0.1, o)]  # fmt: skip
                    m.poly(q, mats["iron"])
                    m.poly(q[::-1], mats["iron"])
            for k in range(1, 12):
                t = k / 12
                m.box(f.at(s0 + (s1 - s0) * t, 0, 0.7)[:2], f.u, (0.12, 0.25), z0 + (z1 - z0) * t,
                      z0 + (z1 - z0) * t + 0.03, mats["iron"], bottom=True)  # fmt: skip


def build(m, p):
    table, road = json.loads(FILE.read_text()), p.shape("road")
    rows = {b["id"]: b for b in p.d["buildings"]}
    if GRAND in rows:
        b = rows[GRAND]
        near = Polygon(b["body"][0][0]).distance(LineString(p.own.ROUTE)) < p.own.NEAR
        grand(m, p, b, table[GRAND], road, 2 if near else 1)
    if FLATS in rows:
        b, whole = rows[FLATS], Polygon(rows[FLATS]["body"][0][0])
        near = [
            (Polygon(q["body"][0][0]).buffer(0), q["body"][0][1])
            for k, q in rows.items()
            # fmt: skip
            if k != FLATS and q["body"][0][1] and Polygon(q["body"][0][0]).distance(whole) < 2
        ]
        detail = 2 if whole.distance(LineString(p.own.ROUTE)) < p.own.NEAR else 1
        apartments(m, p, b, table[FLATS], near, road, detail)
