"""The porch of Blanton Hall, four bays wide and two storeys high: the balcony whose solid front
runs in a zigzag, the glass over it, the columns behind, the tiled ceiling and the building's name.
Pure; points in the plan are (s, d) with `d` into the building from the columns' face; faces are
rings of (s, u, z) that look out."""

import math

from facade import blocks, relief
from facade.lines import Line
from facade.masonry import block, prism

from . import lettering


def ring_of(plan, points):
    return [(s, plan["corner"][1] + d) for s, d in points]


def line_of(plan, p, q):
    p, q = ring_of(plan, (p, q))
    return Line(p, math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))), math.dist(p, q)


def balcony(plan):
    n = plan["balcony"]
    made = blocks.shell(ring_of(plan, n["ring"]), *n["z"], inset=n["inset"], roof=n["deck"])
    return [("concrete", [f for faces in made.values() for f in faces])]


def columns(plan):
    """The two set-back columns, the upper part of the one that ends the porch, and the beam."""
    out, u0, (foot, top) = [], plan["corner"][1], plan["columns_z"]
    for c in plan["columns"]:
        out += blocks.box(c["s"], [u0 + d for d in c["d"]], (c.get("foot", foot), top))
    n = plan["beam"]
    return out + blocks.box(n["s"], [u0 + d for d in n["d"]], n["z"])


def clipped(ring, p, q):
    """The part of the straight line through p and q that lies in a convex anticlockwise ring, as
    two values of t along it, or None."""
    low, high = -1e9, 1e9
    for a, b in zip(ring, [*ring[1:], ring[0]], strict=True):
        nx, ny = a[1] - b[1], b[0] - a[0]  # into the ring
        at = nx * (p[0] - a[0]) + ny * (p[1] - a[1])
        step = nx * (q[0] - p[0]) + ny * (q[1] - p[1])
        if abs(step) < 1e-9:
            if at < 0:
                return None
        elif step > 0:
            low = max(low, -at / step)
        else:
            high = min(high, -at / step)
    return (low, high) if high > low else None


def ceiling(plan):
    """A slab of white tiles whose bars run at 45 degrees to the front, broad ones and narrow ones,
    and the dark slots in it."""
    n = plan["ceiling"]
    z, drop, step = n["z"][0], n["drop"], n["step"]
    slab = prism(ring_of(plan, n["ring"]), *n["z"])
    field, (s0, d0), r = n["field"], n["at"], math.sqrt(0.5)
    bars = []
    for k, way in enumerate(((r, r), (-r, r))):
        across, half = (way[1], -way[0]), n["bars"][k] / 2
        for i in range(-40, 41):
            p = (s0 + across[0] * i * step, d0 + across[1] * i * step)
            cut = clipped(field, p, (p[0] + way[0], p[1] + way[1]))
            if cut is None or cut[1] - cut[0] < 0.1:
                continue
            line = line_of(plan, *((p[0] + way[0] * t, p[1] + way[1] * t) for t in cut))
            level = z - drop * (k + 1)  # so that crossing bars have no common face
            bars += block(line[0], (0, line[1]), (-half, half), (level, z + 0.02))
    dark = []
    for (s, d, t, e), wide in zip(n["slots"], n["slot"], strict=True):
        line, long = line_of(plan, (s, d), (t, e))
        dark += block(line, (0, long), (-wide / 2, wide / 2), (z - 3 * drop, z + 0.02))
    return [("tile", slab), ("bar", bars), ("black", dark)]


def glass(plan):
    """Black frames with a rail at half height, set before the wall; panels under the rail."""
    n, out = plan["glass"], []
    f, g = n["front"], n["slant"]
    front, long = line_of(plan, (f["s"][0], f["d"]), (f["s"][1], f["d"]))
    slant, wide = line_of(plan, g["from"], g["to"])
    for line, length, posts in (
        (front, long, [s - f["s"][0] for s in f["posts"]]),
        (slant, wide, g["posts"]),
    ):
        half, (z0, z1), p = n["bar"] / 2, n["z"], relief.Patch
        xs, zs, patches = [half, *posts, length - half], [z0 + half, n["rail"], z1 - half], []
        for x, y in zip(xs, xs[1:], strict=False):
            for h, k, what in ((zs[0], zs[1], "panel"), (zs[1], zs[2], "glass")):
                patches.append(p(x + half, y - half, h + half, k - half, 0.05, what))
        skin = relief.skin(line, (0.0, length), n["z"], patches, face="black")
        ring = [line.at(0), line.at(length), line.at(length, n["thick"]), line.at(0, n["thick"])]
        made = blocks.shell(ring, *n["z"], {0: skin})
        made["black"] += made.pop("wall") + made.pop("dark")
        out.append(made)
    return list(relief.merged(*out).items())


def lamps(plan):
    n, out = plan["lamps"], []
    for s, d, t, e in n["way"]:
        line, long = line_of(plan, (s, d), (t, e))
        out += block(line, (0, long), (-n["wide"] / 2, n["wide"] / 2), n["z"])
    return out


def signs(plan):
    """The bronze name over the porch and the small dark one over the north-west entrance."""
    n, m = plan["sign"], plan["north_sign"]
    s0, u0 = plan["corner"]
    front = Line((s0, u0), 0)
    south = dict(n, at=[(c, a - s0, b - s0) for c, a, b in n["at"]])
    s1, u1 = m["corner"]
    back = Line((s1, u1 - m["back"]), 180)
    north = dict(m, at=[(c, s1 - a, s1 - b) for c, a, b in m["at"]])
    return [("bronze", lettering.plates(front, south)), ("iron", lettering.plates(back, north))]


def parts(plan):
    """[(label, [(material key, faces)], rods)]."""
    return [
        ("_balcony", balcony(plan), []),
        ("_columns", [("concrete", columns(plan))], []),
        ("_ceiling", ceiling(plan), []),
        ("_glass", glass(plan), []),
        ("_lamps", [("strip", lamps(plan))], []),
        ("_letters", signs(plan), []),
    ]
