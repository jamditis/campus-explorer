"""35 Park Place, the Dr. Wilson House of about 1885 on the corner of Monroe Place: a wide house in
pale boards under a steep truncated roof, tall broad chimneys, a porch with a closed rail along the
green and a bay with tall windows at its corner.

Heights of roofs, dormer and chimneys are from the 2023 scan; porch, bay and windows from a
photograph of the district's National Register nomination (1977). The house was restored later:
UNVERIFIED are today's colours, the south side beyond the bay, the back and the plants.
"""

import garden
from greenkit import BLACK, FLAT, GLASS, SLAT, STONE, WHITE, boards, chimney, rows
from houseparts import cased, dormer, pierced, wall
from looks import material
from quad import Frame
from shapely.ops import unary_union

ID = "1289161157"
BOARDS = material("siding", "#d8d3c1")
ROOF = ("shingle", "roof_7a6f68", "#7a6f68")
DARK = ("wood", "trim_3b3a37", "#3b3a37")
FLOOR = ("wood", "trim_9a9791", "#9a9791")
MATS = {"wall": BOARDS, "case": WHITE, "sash": WHITE, "glass": GLASS, "shutter": BLACK,
        "slat": SLAT, "door": ("wood", "door_4a3227", "#4a3227"), "roof": ROOF, "dark": DARK,
        "white": WHITE, "stone": STONE}  # fmt: skip
LOW = 41.03
WIDE, DEEP = (1.5, 14.0), (1.0, 11.0)  # e and n of the main block
OUTER = -0.75  # the porch's edge toward the green
DECK, RAIL, HEAD, EDGE, TOP = 0.95, 1.85, 3.3, 3.75, 4.75
BAY = [(-0.75, 3.7), (-0.75, 1.5), (0.35, 0.3), (2.6, 0.3), (3.5, 1.0)]  # the corner's bay
POSTS = (3.8, 5.55, 7.3)
STEPS = (8.0, 9.5)
REST = [(14.0, 20.2, 1.0, 7.5), (14.0, 21.8, 7.5, 12.8), (3.0, 14.0, 11.0, 12.7)]


def z(h):
    return LOW + h


def frame(m=None):
    return Frame(m, (98.34, 43.41), -5.3)


def rect(f, a, b, c, d):
    return f.ring([(a, c), (b, c), (b, d), (a, d)])


def footprint():
    f = frame()
    rings = [rect(f, *WIDE, *DEEP), rect(f, OUTER, WIDE[0] + 0.1, 3.6, 10.8),
             f.ring([*BAY, (3.5, 3.7)]), rect(f, OUTER - 1.5, OUTER, *STEPS)]  # fmt: skip
    rings += [rect(f, a - 0.1, b, c - 0.1, d) for a, b, c, d in REST]
    return unary_union(rings).buffer(0)


def plaza():
    f, mid = frame(), sum(STEPS) / 2
    return rect(f, -12.5, OUTER - 1.45, mid - 0.7, mid + 0.7)


def main(f):
    e0, e1, n0, n1 = *WIDE, *DEEP
    w = wall(f, (e0, n1), (e0, n0), MATS)  # toward the green; s from the north end
    at = lambda n: n1 - n  # noqa: E731
    upper = [(at(n), 0.42, z(5.35), z(7.0)) for n in (10.0, 8.5, 6.2, 3.9, 2.0)]
    lower = [(at(n) - 0.45, at(n) + 0.45, z(1.35), z(3.15)) for n in (10.1, 6.6, 4.7)]
    door = (at(8.75) - 0.55, at(8.75) + 0.55, z(DECK), z(3.2))
    pierced(w, z(-0.4), z(4.7), [*lower, door])
    for h in lower:
        cased(w, h, (1, 2))
    cased(w, door, (1, 1), sill=False)
    w.slab(door[0] + 0.08, door[1] - 0.08, z(DECK), z(2.2), -0.02, "door", back=-0.08)
    rows(w, [z(4.7), z(7.5)], [upper], panes=(1, 2))
    boards(w, z(-0.4), z(7.3))
    with f.m.inferred():
        s = wall(f, (e0, n0), (e1, n0), MATS)
        pairs = [(4.6, 0.85, z(1.3), z(3.2)), (8.9, 0.85, z(1.3), z(3.2))]
        up = [(c, 0.42, z(5.35), z(7.0)) for c in (1.6, 4.1, 5.1, 8.4, 9.4, 11.4)]
        cut = [(c - h, c + h, a, b) for c, h, a, b in pairs]
        pierced(s, z(-0.4), z(4.7), cut)
        for h in cut:
            cased(s, h, (1, 2), pair=True)
        rows(s, [z(4.7), z(7.5)], [up], panes=(1, 2))
        boards(s, z(-0.4), z(7.3))
        for a, b in (((e1, n0), (e1, n1)), ((e1, n1), (e0, n1))):
            w = wall(f, a, b, MATS)
            mids = [w.len * (k + 0.5) / 3 for k in range(3)]
            rows(w, [z(-0.4), z(4.7), z(7.5)],
                 [[], [(c, 0.42, z(5.35), z(7.0)) for c in mids]], panes=(1, 2))  # fmt: skip
            boards(w, z(-0.4), z(7.3))
    roof(f, e0, e1, n0, n1)


def roof(f, e0, e1, n0, n1):
    out, run = 0.55, 5.0
    f.solid(e0 - out, e1 + out, n0 - out, n1 + out, z(7.35), z(7.5), WHITE, True)
    low = [(e0 - out, n0 - out), (e1 + out, n0 - out), (e1 + out, n1 + out), (e0 - out, n1 + out)]
    i, j = run - out, 4.0
    up = [(e0 + i, n0 + j), (e1 - i, n0 + j), (e1 - i, n1 - j), (e0 + i, n1 - j)]
    for k, way in enumerate(((0, -1, 1), (1, 0, 1), (0, 1, 1), (-1, 0, 1))):
        q = (k + 1) % 4
        f.face(
            [(*low[k], z(7.5)), (*low[q], z(7.5)), (*up[q], z(12.5)), (*up[k], z(12.5))], ROOF, way
        )
    f.solid(up[0][0] - 0.08, up[1][0] + 0.08, up[0][1] - 0.08, up[2][1] + 0.08, z(12.42), z(12.6),
            FLAT, True)  # fmt: skip
    dormer(f, (2.55, 4.2), 2.3, z(8.6), z(10.35), z(11.3), 2.8, (-1, 0), MATS, 2, z(10.1))
    with f.m.inferred():
        dormer(f, (8.6, 2.1), 2.3, z(8.8), z(10.35), z(11.2), 2.4, (0, -1), MATS, 2, z(10.1))
    chimney(f, 8.4, 9.0, z(8.5), z(13.45), (1.15, 0.6))
    chimney(f, 5.4, 1.75, z(7.5), z(13.35), (0.95, 0.45))


def skirt(f, a, b, up_a, up_b, way):
    """A piece of the low roof from its edge a-b up to the wall."""
    f.face([(*a, z(EDGE)), (*b, z(EDGE)), (*up_b, z(TOP)), (*up_a, z(TOP))], ROOF, way)
    f.face([(*a, z(EDGE - 0.22)), (*b, z(EDGE - 0.22)), (*b, z(EDGE)), (*a, z(EDGE))], WHITE,
           (way[0], way[1], 0))  # fmt: skip


def bay(f):
    for a, b in zip(BAY, BAY[1:], strict=False):
        w = wall(f, a, b, MATS)
        n = max(1, round(w.len / 0.95))
        holes = [(w.len * (k + 0.5) / n, 0.27, z(1.55), z(3.2)) for k in range(n)]
        rows(w, [z(-0.1), z(EDGE - 0.1)], [holes], panes=(1, 2))
        w.flat(0, w.len, z(-0.5), z(-0.1), "stone", -0.03)
        w.slab(0, w.len, z(DECK + 0.02), z(DECK + 0.12), 0.05, "case")


def porch(f, ground):
    n0, n1 = 3.7, 10.7
    f.solid(OUTER, WIDE[0], n0, n1, z(DECK - 0.18), z(DECK), FLOOR, True)
    lattice(wall(f, (OUTER + 0.05, n1), (OUTER + 0.05, n0), MATS))
    lattice(wall(f, (WIDE[0], n1), (OUTER + 0.05, n1), MATS))
    for a, b in (((OUTER, n0), (OUTER, STEPS[0])), ((OUTER, STEPS[1]), (OUTER, n1))):
        f.solid(a[0], a[0] + 0.12, a[1], b[1], z(DECK - 0.1), z(RAIL), BOARDS)
        f.solid(a[0] - 0.04, a[0] + 0.16, a[1], b[1], z(RAIL), z(RAIL + 0.07), WHITE, True)
    f.solid(OUTER, WIDE[0], n1 - 0.12, n1, z(DECK - 0.1), z(RAIL), BOARDS)
    f.solid(OUTER, WIDE[0], n1 - 0.16, n1 + 0.04, z(RAIL), z(RAIL + 0.07), WHITE, True)
    for n in (*POSTS, STEPS[0] - 0.05, STEPS[1] + 0.05, n1 - 0.1):
        post(f, (OUTER + 0.08, n), z(DECK), z(HEAD + 0.25))
    f.solid(OUTER - 0.02, OUTER + 0.18, n0, n1, z(HEAD + 0.1), z(EDGE - 0.05), WHITE, True)
    f.solid(OUTER, WIDE[0], n1 - 0.2, n1, z(HEAD + 0.1), z(EDGE - 0.05), WHITE, True)
    f.face([(OUTER, n0, z(EDGE - 0.1)), (WIDE[0], n0, z(EDGE - 0.1)), (WIDE[0], n1, z(EDGE - 0.1)),
            (OUTER, n1, z(EDGE - 0.1))], WHITE, (0, 0, -1))  # fmt: skip
    x, y = OUTER - 0.4, n1 + 0.4
    edge = [(x, y), (x, 1.35), (0.15, -0.1), (2.8, -0.1), (4.1, 0.95)]
    wall_ = [
        (WIDE[0], n1 - 1.2),
        (WIDE[0], 2.0),
        (WIDE[0], DEEP[0]),
        (2.6, DEEP[0]),
        (4.0, DEEP[0]),
    ]
    ways = [(-1, 0, 2), (-1, -1, 2), (0, -1, 2), (1, -1, 2)]
    for i, way in enumerate(ways):
        skirt(f, edge[i], edge[i + 1], wall_[i], wall_[i + 1], way)
    f.face([(x, y, z(EDGE)), (WIDE[0], y, z(EDGE)), (WIDE[0], n1 - 1.2, z(TOP))], ROOF, (0, 1, 2))
    f.face([(x, y, z(EDGE - 0.22)), (WIDE[0], y, z(EDGE - 0.22)), (WIDE[0], y, z(EDGE)),
            (x, y, z(EDGE))], WHITE, (0, 1, 0))  # fmt: skip
    low = ground(*f.at(OUTER - 1.4, sum(STEPS) / 2))
    for k in range(1, 5):
        top = z(DECK) - (z(DECK) - low) * k / 5
        e = OUTER - 0.3 * k
        f.solid(e, e + 0.32, *STEPS, low - 0.3, top, FLOOR)
    for n in (STEPS[0] - 0.12, STEPS[1]):
        f.solid(OUTER - 0.62, OUTER, n, n + 0.12, low - 0.3, z(DECK + 0.45), BOARDS)


def post(f, p, foot, top):
    """A turned post with small curved brackets under the beam."""
    f.solid(p[0] - 0.07, p[0] + 0.07, p[1] - 0.07, p[1] + 0.07, foot, z(RAIL + 0.1), WHITE)
    f.solid(p[0] - 0.045, p[0] + 0.045, p[1] - 0.045, p[1] + 0.045, z(RAIL + 0.1), z(HEAD - 0.35),
            WHITE)  # fmt: skip
    f.solid(p[0] - 0.07, p[0] + 0.07, p[1] - 0.07, p[1] + 0.07, z(HEAD - 0.35), top, WHITE, True)
    for way in (-1, 1):
        pts = [(p[0], p[1] + way * 0.06, z(HEAD - 0.25)), (p[0], p[1] + way * 0.45, z(HEAD + 0.12)),
               (p[0], p[1] + way * 0.06, z(HEAD + 0.12))]  # fmt: skip
        f.face(pts, WHITE, (-1, 0, 0))
        f.face(pts, WHITE, (1, 0, 0))


def lattice(w):
    w.flat(0, w.len, z(-0.4), z(DECK - 0.1), "dark", -0.04)
    n = max(2, round(w.len / 0.2))
    for k in range(n + 1):
        s = (w.len - 0.04) * k / n
        w.flat(s, s + 0.05, z(-0.4), z(DECK - 0.1), "white")
    for k in range(4):
        h = z(0.1 + 0.2 * k)
        w.flat(0, w.len, h - 0.025, h + 0.025, "white", 0.004)


def back(f):
    """The lower parts behind, from the scan's heights only."""
    for i, (a, b, c, d) in enumerate(REST):
        top = 4.2
        for p, q in (((a, c), (b, c)), ((b, c), (b, d)), ((b, d), (a, d)), ((a, d), (a, c))):
            if (i == 0 and p == (b, d)) or p == (a, d):
                continue
            w = wall(f, p, q, MATS)
            n = max(1, round(w.len / 2.8))
            rows(w, [z(-0.4), z(top)],
                 [[(w.len * (k + 0.5) / n, 0.42, z(1.4), z(3.0)) for k in range(n)]],
                 panes=(1, 2))  # fmt: skip
            boards(w, z(-0.4), z(top - 0.1))
        if i:
            f.solid(a, b + 0.2, c, d + 0.2, z(top), z(top + 0.2), WHITE, True)
            f.flats([(a, b + 0.15, c, d + 0.15)], z(top + 0.21), FLAT)
    a, b, c, d = REST[0]  # its roof leans on the house
    ring = [
        (b + 0.25, c - 0.25, z(4.2)),
        (b + 0.25, d, z(4.2)),
        (a, d, z(7.3)),
        (a, c - 0.25, z(7.3)),
    ]
    f.face(ring, ROOF, (1, 0, 1))
    side = wall(f, (a, c), (b, c), MATS)
    f.m.poly([side.at(0, z(4.2)), side.at(side.len, z(4.2)), side.at(0, z(7.2))], BOARDS)
    side = wall(f, (b, d), (a, d), MATS)
    f.m.poly([side.at(0, z(4.2)), side.at(side.len, z(4.2)), side.at(side.len, z(7.2))], BOARDS)


def build(m, p):
    f = frame(m)
    main(f)
    bay(f)
    porch(f, p.z)
    with m.inferred():
        back(f)
        for e, n, r, h in ((-1.6, 5.0, 0.6, 0.9), (-1.6, 6.6, 0.5, 0.8), (-1.8, 10.6, 1.1, 1.9),
                           (-1.7, 2.4, 0.6, 1.0), (1.4, -0.7, 0.55, 0.9), (6.0, 0.1, 0.6, 1.0),
                           (10.5, 0.1, 0.6, 1.0)):  # fmt: skip
            q = f.at(e, n)
            garden.bush(m, q, p.z(*q) - 0.05, r, h)
