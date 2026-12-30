"""The front of the office house of 2004 at Bloomfield Avenue and Park Street, whose look
(looks/-2_0.json) cannot say it: a white cornice that steps up over the middle of the front, and
one slot of dark glass in a white frame through both floors. From the street photographs of 2018
that the look names. UNVERIFIED: the bars in the glass."""

import json
from pathlib import Path

import build as town
import fronts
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
    for s in (c - half - 0.55, c + half + 0.55):  # a lantern on each side of the slot
        w.slab(s - 0.05, s + 0.05, low + 2.95, low + 3.05, 0.2, "dark")
        w.slab(s - 0.1, s + 0.1, low + 2.62, low + 2.95, 0.25, "dark", back=0.06)
        w.slab(s - 0.07, s + 0.07, low + 2.55, low + 2.62, 0.21, "dark", back=0.1)
    side = Wall(m, ring[1], ring[2], mats)  # the words on the wall to Park Street
    letters.write(side, "DENTAL", 0.75, side.len * 0.4, low + 5.6, "white", 0.06)
    letters.write(side, "CENTER", 0.75, side.len * 0.4, low + 4.6, "blue", 0.06)
