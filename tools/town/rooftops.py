"""What stands on flat roofs by rule (UNVERIFIED): a hatch, vent pipes, a fan, a unit on its curb
with its conduit, by the size of the roof that is free on the drawn mesh. The smallest are for a
near eye only (Mesh.nearby). Needs numpy and shapely.

It stays away from the buildings that the place draws itself, and from a look with
`"plain": true` or `"roof"` in its list."""

from collections import defaultdict

import numpy as np
import shapely
from looks import paint
from sidewalls import dice, outlines

CELL, FREE = 0.5, 0.9  # metres of a cell; how far a part stays from an edge and from others
LEAST = 30.0  # square metres of a roof
GREY, PALE, DARK = (paint(c, "metal") for c in ("#8f9292", "#b9b9b4", "#74777a"))


def level(m):
    """(triangles, whether of a roof) of the level faces that look up, and all others' boxes."""
    flat, rest = [], []
    for key, (pos, n, idx) in m.parts.items():
        at = np.asarray(idx, int).reshape(-1, 3)
        p, up = np.asarray(pos, float)[at], np.asarray(n, float)[at[:, 0], 2] > 0.999
        roof = key[0][1].startswith("roof_")
        flat.append(p[up & roof])
        other = p[~(up & roof)]
        rest.append(np.concatenate([other.min(1), other.max(1)], 1))
    return np.concatenate(flat), np.concatenate(rest)


def town(m, buildings, table, own):
    """Puts the parts on every flat roof; returns how many roofs got some."""
    flat, rest = level(m)
    bodies, rows = outlines(buildings), {b["id"]: b for b in buildings}
    tree = shapely.STRtree([q[0] for q in bodies])
    near = shapely.STRtree(shapely.box(*(rest[:, k] for k in (0, 1, 3, 4))))
    roofs = defaultdict(list)
    for i, k in zip(*tree.query(shapely.points(flat.mean(1)[:, :2]), "within").tolist(),
                    strict=True):  # fmt: skip
        roofs[bodies[k][2], round(float(flat[i, 0, 2]), 2)].append(i)
    count = 0
    for (key, z), faces in sorted(roofs.items()):
        plain = (table.get(key) or {}).get("plain", ())
        if key in own or plain is True or "roof" in plain or rows[key].get("use") == "church":
            continue
        shape = shapely.union_all(shapely.polygons(flat[sorted(set(faces))][:, :, :2]))
        if shape.area < LEAST:
            continue
        hit = near.query(shape, predicate="intersects")
        hit = hit[(rest[hit, 5] > z + 0.06) & (rest[hit, 2] < z + 2.5)]
        boxes = shapely.box(*(rest[hit, k] for k in (0, 1, 3, 4)))
        slim = shapely.area(boxes) < 40  # a slanting wall's box says nothing of where it stands
        free = shape.buffer(-FREE).difference(shapely.union_all(boxes[slim]).buffer(FREE))
        if free.area > 4:
            count += furnish(m, free, shape, z, key, z - rows[key]["low"])
    return count


def furnish(m, free, shape, z, key, high):
    """The parts of one roof `z` metres over the sea and `high` over the ground."""
    area, left = shape.area, [free]
    frame = np.array(shapely.oriented_envelope(shape).exterior.coords)
    u = frame[1] - frame[0]
    u = tuple(u / max(np.hypot(*u), 1e-6))
    x0, y0, x1, y1 = free.bounds

    def spot(name, r):
        """A free place for a part `r` metres round, then taken."""
        for k in range(14):
            x = x0 + (x1 - x0) * dice(key, z, name, k, "x")
            y = y0 + (y1 - y0) * dice(key, z, name, k, "y")
            if left[0].buffer(-r).contains(shapely.Point(x, y)):
                left[0] = left[0].difference(shapely.Point(x, y).buffer(r + 0.6))
                return x, y
        return None

    made = 0
    with m.inferred():
        unit = spot("unit", 1.3) if 70 < area < 260 else None  # build.units has the larger roofs
        if unit:
            half = (0.75 + 0.3 * dice(key, "unit"), 0.5)
            m.box(unit, u, (half[0] + 0.12, half[1] + 0.12), z, z + 0.25, PALE)
            m.box(unit, u, half, z + 0.25, z + 1.2, GREY)
            made += 1
        hatch = spot("hatch", 0.8) if high > 5.5 else None
        if hatch:
            m.box(hatch, u, (0.5, 0.42), z, z + 0.38, PALE)
            made += 1
        for k in range(min(4, int(area // 160))):
            at = spot(f"fan{k}", 0.5)
            if at:
                m.box(at, u, (0.22, 0.22), z, z + 0.35, GREY)
                m.box(at, u, (0.34, 0.34), z + 0.35, z + 0.62, PALE, bottom=True)
                made += 1
        with m.nearby():
            for k in range(min(5, 1 + int(area // 70))):
                at = spot(f"vent{k}", 0.15)
                if at:
                    m.box(at, u, (0.06, 0.06), z, z + 0.32 + 0.2 * dice(key, k), DARK)
                    made += 1
    return bool(made)
