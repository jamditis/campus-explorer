"""The old savings bank on Broad Street: large, of tan brick, its north side blank but for big
raised letters, its front a wide flat frame of grey-tan stone round two fields of green glass, with
a navy sign band between them (seen in the street in October 2026, from the road in December). The
kit draws the walls from its look (looks/0_-3.json), here are the front, the letters and the back:
the grey stair and lift tower at its left corner with the low entry before it, the light slot, the
mast on the roof. UNVERIFIED: the letters' size, place and colour, the sizes at the back."""

import math
from pathlib import Path

import build as kit
import letters
import looks
from facade import Wall
from openings import Face
from shapely.geometry import Polygon

ID = "786603396"
INKS = {
    # painted: the kit's glass takes the sky's grey, the real panes stay green
    "green": looks.paint("#3a6a5a"), "deep": looks.paint("#1c3a36"),
    "light": looks.paint("#548d7c"), "navy": looks.paint("#1f3560"),
    "white": looks.paint("#f1f0ea"), "steel": looks.paint("#5d6f69", "metal"),
}  # fmt: skip


def build(m, p):
    known = looks.table(Path(__file__).parents[1])[ID]
    b = next(q for q in p.d["buildings"] if q["id"] == ID)
    me = Polygon(b["body"][0][0]).buffer(0)
    near = [(s, q["body"][0][1]) for q in p.d["buildings"] if q["id"] != ID
            for s in [Polygon(q["body"][0][0]).buffer(0)] if s.distance(me) < 2]  # fmt: skip
    kit.block(m, p, b, known, looks.of(b, known), near, p.shape("road"), 2)
    ring = b["body"][0][0]
    with m.inferred():
        front(Face(m, ring[0], ring[1], INKS), b["low"])
    mats = {"face": looks.paint("#5a4a3a"), "edge": looks.paint("#3f342a")}
    w = Wall(m, ring[6], ring[0], mats)  # the north side, from its left end seen from outside
    with m.inferred():
        for mat, out in (("edge", 0.03), ("edge", 0.07), ("face", 0.12)):  # the letters' depth
            letters.write(w, "SAVINGS BANK", 1.3, w.len * 0.6, b["low"] + 8.6, mat, out)
        back(m, p, ring, b["low"])


def back(m, p, ring, low):
    """The back of the bank, toward its lot."""
    mats = {"stucco": ("stucco", "wall_stucco_a9a9a4", "#a9a9a4"), "dark": looks.paint("#2c3438"),
            "white": looks.paint("#e4e4de"), "roof": looks.paint("#3a3c3e"),
            "iron": looks.paint("#55585a", "metal")}  # fmt: skip
    south, corner, north = ring[3], ring[4], ring[5]
    u = ((north[0] - corner[0]), (north[1] - corner[1]))
    u = (u[0] / math.hypot(*u), u[1] / math.hypot(*u))  # along the north side, from the corner
    v = ((south[0] - corner[0]), (south[1] - corner[1]))
    v = (v[0] / math.hypot(*v), v[1] / math.hypot(*v))  # along the back, from the corner
    spot = lambda a, b: (corner[0] + u[0] * a + v[0] * b, corner[1] + u[1] * a + v[1] * b)  # noqa: E731
    foot, top = min(p.z(*spot(a, b)) for a in (0, 4) for b in (0, 3.6)) - 0.3, low + 14.5
    m.box(spot(1.9, 1.6), u, (2.15, 1.85), foot, top, mats["stucco"])
    m.box(spot(1.9, 1.6), u, (2.25, 1.95), top, top + 0.15, mats["roof"])
    for w, places in (
        (Wall(m, spot(-0.25, 3.45), spot(-0.25, -0.25), mats), (0.9, 2.4)),
        (Wall(m, spot(-0.25, -0.25), spot(4.05, -0.25), mats), (2.1,)),
    ):
        for s in places:  # the tall narrow windows
            w.flat(s - 0.3, s + 0.3, low + 4.4, low + 13.6, "dark", 0.02)
            for k in range(9):
                z = low + 4.4 + 1.15 * k
                w.slab(s - 0.33, s + 0.33, z, z + 0.07, 0.05, "white")
    mid, along = spot(-1.55, -0.9), v  # the low entry before the tower
    z = max(p.z(*mid), low)
    m.box(mid, along, (1.5, 1.3), foot, z + 3.0, mats["stucco"])
    m.box(mid, along, (1.75, 1.55), z + 3.0, z + 3.22, mats["roof"])
    w = Wall(m, spot(-2.85, 0.6), spot(-2.85, -2.4), mats)
    w.flat(0.95, 2.05, z + 0.02, z + 2.35, "dark", 0.02)
    w.flat(1.48, 1.52, z + 0.02, z + 2.35, "white", 0.03)
    w = Wall(m, ring[3], ring[4], mats)
    s = w.len * 0.5
    w.flat(s - 0.22, s + 0.22, low + 4.9, low + 11.9, "dark", 0.03)  # one deep light slot
    for edge in (-0.3, 0.22):
        w.slab(s + edge, s + edge + 0.08, low + 4.9, low + 11.9, 0.12, "stucco")
    x, y = (sum(q[k] for q in (ring[1], ring[4])) / 2 for k in (0, 1))
    m.box((x, y), u, (0.05, 0.05), low + 11.6, low + 19.0, mats["iron"], True)
    for h, half in ((17.4, 0.5), (18.4, 0.3)):
        m.box((x, y), u, (half, 0.02), low + h, low + h + 0.04, mats["iron"], True)


def front(w, z):
    """The glass and the sign band before the plain stone, from the pavement up."""
    mid, half = w.len / 2, 6.45
    a, b = mid - half, mid + half

    def field(low, high, rows, cols):
        """Panes in a frame; every second row of them is darker, as the floors show behind."""
        w.slab(a - 0.08, b + 0.08, z + low - 0.08, z + high + 0.08, 0.05, "steel")
        for r, (h0, h1, tint) in enumerate(rows):
            for k in range(cols):
                s0, s1 = (a + (b - a) * (k + e) / cols for e in (0, 1))
                w.flat(s0 + 0.03, s1 - 0.03, z + h0 + (0.03 if r else 0), z + h1 - 0.03, tint, 0.06)

    field(0.25, 4.7, [(0.25, 2.55, "deep"), (2.55, 4.7, "green")], 8)
    field(6.45, 11.3, [(6.45, 8.0, "green"), (8.0, 9.4, "deep"), (9.4, 11.3, "light")], 6)
    w.slab(a - 0.1, b + 0.1, z + 4.85, z + 6.25, 0.3, "navy")
    for h in (4.78, 6.2):  # the white edges stand out like thin shelves
        w.slab(a - 0.35, b + 0.35, z + h, z + h + 0.12, 0.5, "white")
    letters.write(w, "Provident", 0.62, mid - 0.9, z + 5.25, "white", 0.32, bold=False)
    letters.write(w, "BANK", 0.42, mid + 2.35, z + 5.25, "white", 0.32, bold=False)
    # the door stands at the far left, in a strip of grey and white panels under a thin white shelf
    w.slab(a - 0.08, a + 2.7, z + 0.02, z + 3.1, 0.09, "steel")
    w.slab(a - 0.08, a + 2.9, z + 3.1, z + 3.24, 0.7, "white")
    w.flat(a + 2.15, a + 2.6, z + 0.1, z + 3.0, "white", 0.1)
    s = a + 1.05
    w.slab(s - 1.0, s + 1.0, z + 0.05, z + 2.55, 0.1, "steel")
    for k in (-0.95, 0.04):
        w.flat(s + k, s + k + 0.91, z + 0.1, z + 2.45, "deep", 0.11)
        w.slab(s + k + (0.8 if k < 0 else 0.05), s + k + (0.86 if k < 0 else 0.11), z + 0.9,
               z + 1.6, 0.16, "white", back=0.11)  # fmt: skip
