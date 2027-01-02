"""The passage part of the large new block of flats beside its parking deck: an open way for cars,
two storeys high, with a pier between its two lanes and a curved green sign over the right one; over
it three rows of windows in plum-red sheets and one in pale boards (seen in the street, October
2026; the roof and its machines seen from above in
Google Earth, by eye). Outline and height are the laser scan's, the
floors those of its neighbour (avalon.py). The plum sheets turn the corner toward the parking deck
(frames of 2018); at the other end a strip of pale boards with pairs of windows stands a little
forward. UNVERIFIED: the back, how wide that strip is, how far the plum goes round the corner, what
the court behind is paved with and where the barriers stand."""

import letters
import looks
from hand.royal import GLASS, Face, grid, volume
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union
from shapes import cdt

ID = "s-187_-387"
LOW, SOFFIT, TOP = 37.4, 5.9, 20.96
SILLS = [7.9, 11.1, 14.3, 17.5]
RING = [(-181.28, -379.03), (-189.82, -381.41), (-189.68, -381.9), (-194.02, -383.11),
        (-190.69, -395.01), (-180.23, -392.09), (-180.77, -390.16), (-178.36, -389.49)]  # fmt: skip
MATS = {
    "wall": looks.material("siding", "#d3cfc5"),
    "plum": looks.paint("#80525a", "metal"),
    "cream": looks.paint("#d8d2c4", "metal"),
    "top": looks.material("siding", "#cfc8ba"),
    "tan": looks.material("block", "#bfa680"),
    "pier": looks.material("block", "#b9b8b2"),
    "cap": looks.paint("#e2dccb"),
    "joint": looks.paint("#6b444b", "metal"),
    "green": looks.paint("#3f9a48", "metal"),
    "pale": looks.paint("#f1f1ed"),
    "red": looks.paint("#b5352c", "metal"),
    "frame": looks.paint("#eeeeea", "metal"),
    "grey": looks.paint("#a3a6a7", "metal"),
    "dark": looks.paint("#3a3b3d"),
    "glass": GLASS,
}
ROOF = ("plaster", "roof_e4e4e0", "#e4e4e0")
THICK = 0.5
RETURN = 2.2  # the plum sheets round the corner, about as far as this end stands clear of the deck
LANE = [RING[0], (-180.4, -377.6), (-128.6, -360.6), (-117.0, -364.6), (-115.0, -372.8),
        (-180.0, -392.0), *RING[6:]]  # the court, to the walls of flats and deck  # fmt: skip
ASPHALT = ("asphalt", "drive_worn", "#66656a")
STRIP, FORWARD = 2.3, 0.1  # the strip between this end and the neighbour's last bay


def joint():
    """The strip: its front from the neighbour to here, then back along the gap in the plan."""
    w = Face(None, RING[3], RING[4], LOW, MATS)
    ends = [w.at(-STRIP, 0, FORWARD)[:2], w.at(0, 0, FORWARD)[:2]]
    return [*ends, RING[3], RING[2], RING[1], RING[0], (-180.9, -377.95), (-189.3, -380.45)]


def front():
    return Face(None, RING[3], RING[4], LOW, MATS)


def inside(a, b):
    """The wall from a to b, seen from within: a line `THICK` behind its outer face."""
    w = Face(None, a, b, LOW, MATS)
    return w.at(w.len, 0, -THICK)[:2], w.at(0, 0, -THICK)[:2]


def walls():
    """The solid walls at both sides of the way, and the pier between the lanes."""
    sides = [(RING[k], RING[k + 1]) for k in (0, 2, 4)]
    w = front()
    s = w.len / 2
    pier = [w.at(q, 0, o)[:2] for q, o in ((s - 0.5, 0), (s + 0.5, 0), (s + 0.5, -2.4),
                                           (s - 0.5, -2.4))]  # fmt: skip
    return [[a, b, *inside(a, b)] for a, b in sides], pier


def footprint():
    """The walls, and the lane that is paved here; the ground goes on through the passage."""
    sides, pier = walls()
    return unary_union([Polygon(q).buffer(0) for q in (*sides, pier, LANE, joint())])


def street(w):
    n = w.len
    w.flat(0, n, SOFFIT, 17.0, "plum")
    w.flat(0, n, 17.0, TOP, "top")
    w.slab(0, n, SOFFIT, SOFFIT + 0.14, 0.05, "cap")
    for z in (*(s - 0.45 for s in SILLS), 17.0):
        w.flat(0, n, z, z + 0.04, "joint", 0.012)
    for at, lights in ((0.155, 3), (0.395, 2), (0.605, 2), (0.845, 3)):
        s, half = n * at, 1.3 if lights == 3 else 0.88
        w.flat(s - half, s + half, SILLS[0] - 0.75, 17.0, "cream", 0.02)
        for z in SILLS:
            w.win(s - half, s + half, z, z + 1.95, lights, 0.42, out=0.035)
    w.slab(0, n, TOP - 0.2, TOP + 0.03, 0.14, "cap", back=-0.3)


def corner(w):
    """The side toward the deck: plum sheets at the street, pale and blank behind."""
    w.flat(0, RETURN, SOFFIT, 17.0, "plum")
    w.flat(RETURN, w.len, SOFFIT, 17.0, "wall")
    w.flat(0, w.len, 17.0, TOP, "top")
    w.slab(0, w.len, TOP - 0.2, TOP + 0.03, 0.14, "cap", back=-0.3)


def strip(m):
    """The strip of pale boards beside the neighbour, a pair of windows on each upper floor."""
    ring = joint()
    w = Face(m, ring[0], ring[1], LOW, MATS)
    for a, b in ((ring[-1], ring[0]), ring[:2], ring[1:3]):
        f = Face(m, a, b, LOW, MATS)
        f.flat(0, f.len, -1.0, SOFFIT, "tan")
        f.flat(0, f.len, SOFFIT, TOP, "top")
    for z in SILLS:
        w.win(w.len / 2 - 0.8, w.len / 2 + 0.8, z, z + 1.95, 2, 0.42)
    w.slab(0, w.len, TOP - 0.2, TOP + 0.03, 0.1, "cap", back=-0.3)
    for t in cdt(Polygon(ring)):
        m.poly([(*q, LOW + TOP) for q in t], ROOF)


def sign(w, a, b):
    """The green board over a lane, curved out to the street, white letters on it."""
    n = b - a
    line = [(a, 0.05), (a + n * 0.05, 0.3), (a + n * 0.12, 0.45), (b - n * 0.12, 0.45),
            (b - n * 0.05, 0.3), (b, 0.05)]  # fmt: skip
    z0, z1 = 4.55, 5.75
    for (s, o), (t, q) in zip(line, line[1:], strict=False):
        face = [w.at(s, z0, o), w.at(t, z0, q), w.at(t, z1, q), w.at(s, z1, o)]
        w.m.poly(face, MATS["green"])
        w.m.poly([w.at(s, z1, o), w.at(t, z1, q), w.at(t, z1, -0.1), w.at(s, z1, -0.1)],
                 MATS["green"])  # fmt: skip
        w.m.poly([w.at(s, z0, -0.1), w.at(t, z0, -0.1), w.at(t, z0, q), w.at(s, z0, o)],
                 MATS["green"])  # fmt: skip
        w.m.poly([w.at(t, z0, -0.1), w.at(s, z0, -0.1), w.at(s, z1, -0.1), w.at(t, z1, -0.1)],
                 MATS["green"])  # fmt: skip
    letters.write(w, "BPA PARKING", 0.5, a + n / 2, z0 + 0.35, "pale", 0.47, 0.85)


def barrier(m, w, a, b, back):
    """A grey post with a red and white arm across a lane."""
    x, y = w.at(a, 0, back)[:2]
    z = Face.ground(x, y)
    m.box((x, y), w.u, (0.16, 0.2), z - 0.1, z + 1.1, MATS["grey"])
    step = (b - a - 0.2) / 6
    for k in range(6):
        c = w.at(a + 0.2 + step * (k + 0.5), 0, back)[:2]
        m.box(c, w.u, (step / 2, 0.04), z + 0.9, z + 1.0, MATS["red" if k % 2 else "pale"],
              bottom=True)  # fmt: skip


def paving(m, p):
    """The lane from the passage along the parking deck: a coat on the ground, which goes on under
    it because the neighbour's module leaves its court open."""
    lane, way = Polygon(LANE), LineString([RING[7], RING[0]])
    coat = lambda q: p.z(*q) + 0.1 * min(1.0, way.distance(Point(q)))  # noqa: E731
    for i in range(-184, -114, 2):
        for j in range(-394, -360, 2):
            piece = lane.intersection(box(i, j, i + 2, j + 2))
            if piece.area > 0.01:
                for t in cdt(piece):
                    m.poly([(*q, coat(q)) for q in t], ASPHALT)


def build(m, p):
    Face.ground = staticmethod(p.z)
    w = Face(m, RING[3], RING[4], LOW, MATS)
    sides, pier = walls()
    for ring in sides:
        m.prism(ring, LOW - 1.0, LOW + SOFFIT, MATS["tan"], top=False)
    m.prism(pier, LOW - 1.0, LOW + SOFFIT, MATS["pier"], top=False)
    a, b = inside(RING[0], RING[1])  # the long window of small panes beside the left lane
    v = Face(m, a, b, LOW, MATS)
    v.win(1.0, 7.4, 1.6, 3.6, 8, (0.33, 0.66), frame="dark")
    ring = [(q, None) for q in RING]
    ring[3], ring[4] = (RING[3], street), (RING[4], corner)

    def back(f):
        with m.inferred():
            grid(f, SOFFIT, TOP, [z - 0.85 for z in SILLS], 3.4, 1.7, "wall", 1.9)

    ring[7] = (RING[7], back)
    volume(m, LOW, ring, SOFFIT, TOP, MATS, ROOF, 0.5)
    m.poly([(*q, LOW + SOFFIT) for q in reversed((RING[0], *RING[3:6], RING[7]))], MATS["dark"])
    with m.inferred():
        paving(m, p)
        f = Face(m, RING[0], (-180.9, -377.95), LOW, MATS)  # the gap's end toward the court
        f.flat(0, f.len, -1.0, SOFFIT, "tan")
        f.flat(0, f.len, SOFFIT, TOP, "wall")
    strip(m)
    mid = w.len / 2
    sign(w, mid + 0.6, w.len - 0.6)
    with m.inferred():
        barrier(m, w, 0.75, mid - 0.6, -3.4)
        barrier(m, w, mid + 0.75, w.len - 0.6, -3.4)
    for x, y in ((-186.2, -381.8), (-184.4, -387.3), (-184.0, -390.0)):
        for d in (-0.6, 0.6):
            m.box((x + d, y), w.u, (0.45, 0.4), LOW + TOP - 0.6, LOW + TOP + 0.45, MATS["grey"])
