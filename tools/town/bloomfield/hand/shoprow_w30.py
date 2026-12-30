"""The one-storey shops behind the car park on Bloomfield Avenue: the kit's block as its look has it
(looks/-3_0.json), and here what a look cannot say: the fascia of the right-hand shop as a box that
steps forward and turns the north corner, the canopy and the long green sign round that corner, the
thick yellow letters that stand on the fascia itself, the holes in the corner pier, and the sign on
two posts at the road. After street photographs of August 2018 (the look names one) and the aerial
of 2020, which shows how far the fascia goes round the corner and where the sign at the road stands.
UNVERIFIED: the sizes of the letters and of the sign at the road, how far canopy and green sign go
along the north side; the words are neutral ones."""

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
OUT, BOX, NORTH = 1.2, 0.75, 6.2  # the canopy, the box before the wall, its way round the corner
PYLON, ALONG = (-284.0, 100.8), (0.91, 0.414)  # the sign at the road and the way it runs
MATS = looks.mats("siding", "#dcdace", "#dcd9cf", "#24483c") | {
    "canopy": looks.paint("#b4b8b4"),
    "under": looks.paint("#8f9490"),
    "yellow": looks.paint("#f2e11c"),
    "shade": looks.paint("#b3a012"),
    "green": looks.paint("#38473e", "metal"),
    "pale": looks.paint("#c3d2c6"),
    "hole": looks.paint("#1d1c1a"),
    "teal": looks.paint("#1f8391", "metal"),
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
        ("COFFEE HOUSE", 0.62, 38.6, z0 + 0.06, ("green",), 1.3),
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
        w.flat(1.15, 2.85, foot + 2.36, foot + 2.4, "yellow", 0.175)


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
    head(*corner(m, b), b["low"])
    pylon(m, p)
