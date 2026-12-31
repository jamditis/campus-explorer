"""The front of the office house of 2004 at Bloomfield Avenue and Park Street, whose look
(looks/-2_0.json) cannot say it: a white cornice that steps up over the middle of the front, and
one slot of dark glass in a white frame through both floors. From the street photographs of 2018
that the look names; what stands on the roof and the pipes on the back wall: seen from above in
Google Earth, by eye, December 2026. UNVERIFIED: the bars in the glass."""

import json
from pathlib import Path

import build as town
import fronts
import garden
import letters
import looks
from facade import Wall

ID = "1126027203"
LOOKS = Path(__file__).parent.parent / "looks" / "-2_0.json"


def corners(m, ring, mats, low, top):
    """The raised blocks at both ends of the front, on both walls in turn long and short."""
    n = len(ring) - (ring[0] == ring[-1])
    for i, end in ((n - 1, 1), (0, 0), (0, 1), (1, 0)):
        w = Wall(m, ring[i], ring[(i + 1) % n], mats)
        for k in range(int((top - 0.7 - low - 0.8) / 0.62)):
            z, long = low + 0.85 + 0.62 * k, 0.62 if (k + i) % 2 else 0.36
            a = w.len - long if end else 0.0
            w.slab(a, a + long, z, z + 0.42, 0.045, "wall")


def planting(m, p, w, c, half):
    """Lawn on both sides of the door with the round bushes along the wall: seen in the street,
    October 2026, and on the photographs of August 2018. UNVERIFIED: their number and places, how
    deep the lawn is."""
    turf = ("grass", "lawn_front", "#5d7a3c")
    leaves = [garden.leafy(looks.paint(c)) for c in ("#5b2f33", "#5b2f33", "#9aa04a")]
    with m.inferred():
        for a, b, spots in (
            (0.1, c - half - 0.5, ((0.8, 0.75, 1.15), (2.2, 0.8, 1.2), (3.4, 0.5, 0.75))),
            (c + half + 0.5, w.len - 0.1, ((0.8, 0.6, 0.85), (2.0, 0.8, 1.25), (3.4, 0.7, 1.0))),
        ):
            n = max(1, round((b - a) / 1.0))
            for i in range(n):
                s0, s1 = a + (b - a) * i / n, a + (b - a) * (i + 1) / n
                for o0, o1 in ((0.0, 1.1), (1.1, 2.3)):
                    q = [(s0, o1), (s1, o1), (s1, o0), (s0, o0)]
                    pts = [w.at(s, 0, o)[:2] for s, o in q]
                    m.poly([(*e, p.z(*e) + 0.05) for e in pts], turf)
            for k, (s, r, high) in enumerate(spots):
                if a + s + r * 0.6 < b:
                    at = w.at(a + s, 0, 0.95)[:2]
                    garden.bush(m, at, p.z(*at) - 0.05, r, high, leaves[k])


def roof(m, ring, mats, top):
    """Three air units in the middle, a red-brown box and thin pipes; two white pipes at the back.
    UNVERIFIED: their places."""
    pts = ring[:-1] if ring[0] == ring[-1] else ring
    w = Wall(m, pts[0], pts[1], mats)
    s = [(x - pts[0][0]) * w.u[0] + (y - pts[0][1]) * w.u[1] for x, y in pts]
    o = [(x - pts[0][0]) * w.n[0] + (y - pts[0][1]) * w.n[1] for x, y in pts]
    c, d = sum(s) / len(s), sum(o) / len(o)
    unit, box = looks.paint("#b9bdbd", "metal"), looks.paint("#7c4a3c")
    with m.inferred():
        for k in (-1, 0, 1):
            m.box(w.at(c + 1.7 * k, 0, d)[:2], w.u, (0.6, 0.6), top - 0.6, top + 0.7, unit, True)
        m.box(w.at(c + 3.2, 0, d - 2)[:2], w.u, (0.35, 0.35), top - 0.6, top + 0.4, box, True)
        for a, b in ((-3, 1.5), (-2, -2.4), (1, 2), (2.6, 1.2)):
            m.box(w.at(c + a, 0, d + b)[:2], w.u, (0.05, 0.05), top - 0.6, top + 0.5, unit, True)


def build(m, p):
    b = next((q for q in p.d["buildings"] if q["id"] == ID), None)
    if b is None:
        return
    known, low = json.loads(LOOKS.read_text())[ID], b["low"]
    look = looks.of(b, known)
    town.block(m, p, b, known, look, [], p.shape("road"), 2)
    ring, top = b["body"][0]
    mats = look["mats"] | {"dark": looks.paint("#1b1f23", "metal"),
                           "white": looks.paint("#eceae4", "metal"),
                           "blue": looks.paint("#2f5f9e", "metal")}  # fmt: skip
    w = Wall(m, ring[0], ring[1], mats)
    part = lambda a, c: Wall(m, w.at(w.len * a, 0)[:2], w.at(w.len * c, 0)[:2], mats)  # noqa: E731
    line = {"kind": "plain", "high": 0.55, "deep": 0.36, "color": "#eef0ee"}
    up, lo, hi = 0.75, 0.26, 0.74
    fronts.cornice(part(0, lo), line, top, 2)
    fronts.cornice(part(hi, 1), line, top, 2)
    part(lo, hi).slab(0, w.len * (hi - lo), top - 0.6, top + up, 0.02, "wall", back=-0.35)
    back = Wall(m, w.at(w.len * hi, 0, -0.35)[:2], w.at(w.len * lo, 0, -0.35)[:2], mats)
    back.flat(0, back.len, top - 0.1, top + up, "wall")
    fronts.cornice(part(lo, hi), line, top + up, 2)
    # the slot: white posts and head, dark glass, the door's leaves at its foot
    c, half, foot, head = w.len / 2, 1.5, low + 0.02, low + 7.0
    w.flat(c - half, c + half, foot, head, "glass", 0.03)
    for s in (c - half - 0.24, c + half):
        w.slab(s, s + 0.24, foot, head, 0.1, "trim")
    w.slab(c - half - 0.4, c + half + 0.4, head, head + 0.32, 0.2, "trim")
    with m.inferred():
        for s in (c - 0.5, c + 0.5):
            w.flat(s - 0.03, s + 0.03, foot, head, "dark", 0.045)
        for h in (2.3, 3.7, 5.3):
            w.flat(c - half, c + half, low + h, low + h + 0.07, "dark", 0.045)
    corners(m, ring, mats, low, top)
    planting(m, p, w, c, half)
    for s in (c - half - 0.55, c + half + 0.55):  # a lantern on each side of the slot
        w.slab(s - 0.05, s + 0.05, low + 2.95, low + 3.05, 0.2, "dark")
        w.slab(s - 0.1, s + 0.1, low + 2.62, low + 2.95, 0.25, "dark", back=0.06)
        w.slab(s - 0.07, s + 0.07, low + 2.55, low + 2.62, 0.21, "dark", back=0.1)
    side = Wall(m, ring[1], ring[2], mats)  # the words on the wall to Park Street
    s, z = 2.2, low + 0.5  # its one white door over three steps, near the avenue; October 2026
    side.slab(s - 0.6, s + 0.6, z, z + 2.22, 0.07, "trim")
    side.flat(s - 0.47, s + 0.47, z + 0.03, z + 2.1, "white", 0.08)
    side.flat(s + 0.34, s + 0.4, z + 0.95, z + 1.1, "dark", 0.09)
    for k in range(3):
        c = side.at(s, 0, 0.5 + 0.15 * k)[:2]
        half = (0.7, 0.5 + 0.15 * k)
        m.box(c, side.u, half, p.z(*c) - 0.2, z - 0.17 * k, looks.paint("#b5b1a7"))
    roof(m, ring, mats, top)
    rear = Wall(m, ring[2], ring[3], mats)
    for s in (0.25, rear.len - 0.35):
        rear.slab(s, s + 0.1, low, top - 0.3, 0.12, "trim")
    letters.write(side, "DENTAL", 0.75, side.len * 0.4, low + 5.6, "white", 0.06)
    letters.write(side, "CENTER", 0.75, side.len * 0.4, low + 4.6, "blue", 0.06)
