"""The one-storey shops behind the car park on Bloomfield Avenue: the kit's block as its look has it
(looks/-3_0.json), and here what a look cannot say: the fascia of the right-hand shop as a box
that steps forward and turns the north corner, the canopy and the long green sign round that
corner, the thick yellow letters that stand on the fascia itself, the holes in the corner pier,
and the sign on two posts at the road, and the white bars of the left shop's glass, broader than
the kit's, with two rows of small panes on top. After street photographs of August 2018 (the look
names one) and the aerial of 2020, which shows how far the fascia goes round the corner, where
the sign at the road stands and the clipped hedge along the pavement (seen in the street too,
October 2026, like the white frames, the brick of the piers and the yellow edges of the road
sign). UNVERIFIED: the widths of the bars and panes, how far the right-hand box steps out, the
sizes of the letters and of the sign at the road, how far canopy and green sign go along the
north side; the words are neutral ones."""

import math
from pathlib import Path

import build as kit
import letters
import looks
from facade import Wall
from shapely.geometry import Polygon

ID = "1362892636"
STEP = 31.4  # metres from the south corner to where the fascia of the right-hand shop begins
CANOPY, FASCIA, TOP = 3.62, 3.92, 6.6  # heights over the building's low point
OUT, BOX, NORTH = 1.2, 1.1, 6.2  # the canopy, the box before the wall, its way round the corner
BAR, SMALL = 0.11, 0.42  # the bars, the height of the small panes
HEDGES = [((-279.9, 98.3), (-275.4, 90.6)), ((-274.4, 89.0), (-271.2, 83.4)),
          ((-269.9, 81.0), (-267.4, 76.4))]  # fmt: skip
PYLON, ALONG = (-284.0, 100.8), (0.91, 0.414)  # the sign at the road and the way it runs
MATS = looks.mats("siding", "#dcdace", "#dcd9cf", "#24483c") | {
    "canopy": looks.paint("#b4b8b4"),
    "under": looks.paint("#8f9490"),
    "yellow": looks.paint("#f2e11c"),
    "shade": looks.paint("#b3a012"),
    "green": looks.paint("#38473e", "metal"),
    "leaf": looks.paint("#2f7d4c", "metal"),
    "pale": looks.paint("#c3d2c6"),
    "hole": looks.paint("#1d1c1a"),
    "bars": looks.paint("#f0f0ec", "metal"),
    "teal": looks.paint("#1f8391", "metal"),
    "hedge": looks.paint("#3c5230"),
    "disc": looks.paint("#234f40", "metal"),
}


def corner(m, b):
    """The two walls that meet at the north corner: the front and the return."""
    ring = list(Polygon(b["body"][0][0]).exterior.coords)[:-1]
    ring = ring if Polygon(ring).exterior.is_ccw else ring[::-1]
    k = max(range(len(ring)), key=lambda i: ring[i][0] + ring[i][1])
    a, c, d = ring[k - 1], ring[k], ring[(k + 1) % len(ring)]
    return Wall(m, a, c, MATS), Wall(m, c, d, MATS)


def head(front, north, low):
    """Fascias, canopy, signs and the pierced pier."""
    z0, z1, long = low + FASCIA, low + TOP, front.len
    front.slab(0, STEP, z0, z1, 0.1, "wall", back=-0.3)
    front.slab(STEP, long + 0.3, z0, z1, BOX, "wall", back=-0.3)
    north.slab(-0.05, NORTH, z0, z1, 0.3, "wall", back=-0.3)
    front.slab(-0.6, long + OUT, low + CANOPY, z0, OUT, "canopy")
    north.slab(0, NORTH + 0.8, low + CANOPY, z0, OUT, "canopy")
    for word, high, s, z, mats, wide in (
        ("WINE SHOP", 1.85, 13.6, z0 + 0.5, ("shade", "yellow"), 0.82),
        ("COFFEE HOUSE", 0.62, 38.6, z0 + 0.06, ("leaf",), 1.3),
    ):
        out = BOX if s > STEP else 0.1
        for mat, o in zip(mats, (0.06, 0.22), strict=False):
            letters.write(front, word, high, s, z, mat, out + o, wide)
    north.slab(-0.7, NORTH - 0.6, z0, z0 + 0.62, OUT - 0.05, "sign", back=OUT - 0.25)
    letters.write(north, "COFFEE", 0.3, 2.4, z0 + 0.16, "pale", OUT - 0.035, 1.6)
    for s in (long - 1.75, long - 0.75):
        for z in (0.95, 1.9, 2.85):
            front.flat(s - 0.19, s + 0.19, low + z, low + z + 0.38, "hole", 0.015)
            front.slab(s - 0.23, s + 0.23, low + z - 0.06, low + z, 0.05, "trim")


def grid(front, b, look):
    """The white bars of the left shop's glass before the kit's thin ones: two rows of small panes
    over large ones, and a rail across those."""
    q, long = look["shops"][0], front.len
    a, c = (long * q[k] for k in ("from", "to"))
    door = a + (c - a) * q["doors"][0]
    foot, head, z0 = b["low"] + q["sill"], b["low"] + q["head"], b["low"]
    rows = [head - 2 * SMALL, head - SMALL]
    for s0, s1 in ((a + 0.25, door - 0.5), (door + 0.5, c - 0.25)):
        n = max(1, round((s1 - s0) / q["pane"]))
        each = (s1 - s0) / n
        for k in range(n + 1):
            s = min(max(s0 + each * k, s0 + BAR / 2), s1 - BAR / 2)
            front.flat(s - BAR / 2, s + BAR / 2, foot, head, "bars", -0.06)
            if k < n:
                m = s0 + each * (k + 0.5)
                front.flat(m - 0.035, m + 0.035, rows[0], head, "bars", -0.065)
        for z in (foot + BAR / 2, z0 + 1.45, *rows, head - BAR / 2):
            front.flat(s0, s1, z - BAR / 2, z + BAR / 2, "bars", -0.055)
    for z in rows:
        front.flat(door - 0.5, door + 0.5, z - BAR / 2, z + BAR / 2, "bars", -0.055)


def pylon(m, p):
    """Two boards one over the other between two posts, a round disc on top."""
    x, y = PYLON
    foot = p.z(x, y)
    spot = lambda s: (x + ALONG[0] * s, y + ALONG[1] * s)  # noqa: E731
    for s in (-1.2, 1.2):
        m.box(spot(s), ALONG, (0.13, 0.13), foot - 0.3, foot + 3.75, MATS["teal"])
    for half, z0, z1 in ((1.65, 3.7, 6.2), (1.07, 1.45, 3.2)):
        m.box((x, y), ALONG, (half, 0.16), foot + z0, foot + z1, MATS["teal"], bottom=True)
    c, r, n = foot + 6.85, 0.65, 20
    ring = [(r * math.cos(math.tau * k / n), c + r * math.sin(math.tau * k / n)) for k in range(n)]
    for way in (1, -1):
        w = Wall(m, spot(-2 * way), spot(2 * way), MATS)
        for size, mat, o in ((1.0, "disc", 0.08), (0.86, "pale", 0.085), (0.8, "disc", 0.09)):
            m.poly([w.at(2 + s * size, c + (z - c) * size, o) for s, z in ring], MATS[mat])
        for (s, z), (t, h) in zip(ring, [*ring[1:], ring[0]], strict=True):
            m.poly([w.at(2 + s, z, 0.08), w.at(2 + s, z, 0), w.at(2 + t, h, 0),
                    w.at(2 + t, h, 0.08)], MATS["disc"])  # fmt: skip
        for word, high, z in (("WINE", 0.78, 5.1), ("SHOP", 0.78, 4.05), ("DISCOUNT", 0.27, 2.6),
                              ("WINE - BEER", 0.2, 1.85)):  # fmt: skip
            letters.write(w, word, high, 2, foot + z, "yellow", 0.175)
        for half, z0, z1 in ((1.65, 3.7, 6.2), (1.07, 1.45, 3.2)):  # their yellow edges
            for q in (
                (2 - half, 2 + half, z0, z0 + 0.07),
                (2 - half, 2 + half, z1 - 0.07, z1),
                (2 - half, 2 - half + 0.07, z0, z1),
                (2 + half - 0.07, 2 + half, z0, z1),
            ):
                w.flat(q[0], q[1], foot + q[2], foot + q[3], "yellow", 0.17)
        w.flat(1.15, 2.85, foot + 2.36, foot + 2.4, "yellow", 0.175)


def hedges(m, p):
    """The low clipped hedge between the car park and the pavement."""
    for a, b in HEDGES:
        n = max(1, round(math.dist(a, b) / 2))
        u = [(q - r) / math.dist(a, b) for q, r in zip(b, a, strict=True)]
        for k in range(n):
            c = tuple(r + (q - r) * (k + 0.5) / n for q, r in zip(b, a, strict=True))
            z = p.z(*c)
            m.box(c, u, (math.dist(a, b) / n / 2, 0.65), z - 0.3, z + 0.85, MATS["hedge"])


def build(m, p):
    all_ = {b["id"]: b for b in p.d["buildings"]}
    b, known = all_[ID], looks.table(Path(__file__).parents[1])[ID]
    b = b | {"look": looks.of(b, known)}
    ground = Polygon(b["body"][0][0]).buffer(0)
    near = [(Polygon(q["body"][0][0]).buffer(0), q["body"][0][1])
            for k, q in all_.items() if k != ID]  # fmt: skip
    near = [q for q in near if q[0].distance(ground) < 2]
    kit.block(m, p, b, known, b["look"], near, p.shape("road"), 2)
    kit.units(m, ground, kit.first_roof(b, known), ID, [])
    front, north = corner(m, b)
    head(front, north, b["low"])
    with m.inferred():
        grid(front, b, known)
    hedges(m, p)
    pylon(m, p)
