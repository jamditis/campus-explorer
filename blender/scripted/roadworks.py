"""Bridges, barriers and lane lines of a road plan (`roadworks` in the layout, from network.py).

A bridge is a deck between two joints: top, underside, ends, and an abutment wall below each joint.
Its edges and every other barrier are `barriers`: a wall along a line, from `down` metres below the
road it stands on to `up` above it. `lines` are lane lines as thin strips just above the road: a
highway is too long for painted sheets (ground.py), and the strips run on over the decks. Crosswalks
are painted: the plan lays a small asphalt area under each, which gets a sheet.
"""

import geom
import grades
import kit
import numpy as np

STEP = 8.0  # metres between the points of a strip or a wall along a road
LINE_STEP = 2.0  # and of a lane line, as close as the ground's own points (ground.GRID)
LIFT = 0.025  # metres: paint above the road
DECK = 1.0  # metres: ground further than this below a line's road is what a bridge crosses
PAINT = {"white": (0.80, 0.80, 0.78), "yellow": (0.75, 0.50, 0.08)}
CONCRETE = (0.46, 0.45, 0.42)


def _at(profile, pts, dz=0.0):
    z = grades.along(profile, [p[0] for p in pts], [p[1] for p in pts])
    return [(p[0], p[1], float(h) + dz) for p, h in zip(pts, z, strict=True)]


def _on_road(profile, pts, terrain):
    """Points of a lane line, just above the ground as built (where two roads join, neither's own
    height), or above the road's own height on a bridge."""
    x, y = np.array([p[0] for p in pts]), np.array([p[1] for p in pts])
    own, z = grades.along(profile, x, y), terrain.surface(x, y, True)
    z = np.where(np.abs(z - own) < DECK, z, own) + LIFT
    return [(p[0], p[1], float(h)) for p, h in zip(pts, z, strict=True)]


def _points(path, step=STEP):
    """The path's corners and arcs, and points between them, so a wall keeps its line and its
    heights."""
    return [p[:2] for p in geom.resample([q[:2] for q in geom.expand(path, False)], step)]


def wall(b, path, profile, up, down, width, material):
    """A wall `width` thick along the path (Builder.finish turns its faces outward)."""
    mid = _points(path)
    left, right = geom.offset(mid, width / 2), geom.offset(mid, -width / 2)
    verts = []
    for p, q, (_x, _y, z) in zip(left, right, _at(profile, mid), strict=True):
        verts += [(*p[:2], z - down), (*p[:2], z + up), (*q[:2], z + up), (*q[:2], z - down)]
    faces = []
    for i in range(len(mid) - 1):
        a, d = 4 * i, 4 * (i + 1)
        faces += [(a, d, d + 1, a + 1), (a + 1, d + 1, d + 2, a + 2), (a + 2, d + 2, d + 3, a + 3)]
    n = 4 * (len(mid) - 1)
    faces += [(0, 1, 2, 3), (n + 3, n + 2, n + 1, n)]
    b.faces(verts, faces, material)


def deck(b, br, profile, material):
    """The slab of a bridge: `left` and `right` are its edges, both in the direction of travel."""
    n = max(2, round(geom.length(br["left"]) / STEP) + 1)

    def even(edge):
        total, line = geom.length(edge), [p[:2] for p in edge]
        out = []
        for k in range(n):
            s = total * k / (n - 1)
            for p, q in zip(line, line[1:], strict=False):
                d = geom.length([p, q])
                if s <= d + 1e-6:
                    out.append((p[0] + (q[0] - p[0]) * s / d, p[1] + (q[1] - p[1]) * s / d))
                    break
                s -= d
        return out

    left, right = even(br["left"]), even(br["right"])
    thick = br["thick"]
    verts = []
    for a, c in zip(_at(profile, left), _at(profile, right), strict=True):
        verts += [a, c, (a[0], a[1], a[2] - thick), (c[0], c[1], c[2] - thick)]
    faces = []
    for i in range(n - 1):
        a, d = 4 * i, 4 * (i + 1)
        faces += [(a, a + 1, d + 1, d), (a + 2, d + 2, d + 3, a + 3)]
    m = 4 * (n - 1)
    faces += [(0, 2, 3, 1), (m, m + 1, m + 3, m + 2)]
    b.faces(verts, faces, material)


def build(lay, terrain):
    """The objects of the area's roadworks; `terrain` is the ground they stand on."""
    works = lay["roadworks"]
    if not works:
        return []
    profiles, area = works["profiles"], lay["area"]
    concrete = kit.mat("concrete", "bridge", CONCRETE, 0.85)
    decks = kit.Builder(f"SW_bridge_{area}_UNVERIFIED")
    for br in works["bridges"]:
        deck(decks, br, profiles[br["profile"]], concrete)
        for path in br["abutments"]:
            wall(decks, path, profiles[br["profile"]], -br["thick"], br["depth"], 0.6, concrete)
    walls = kit.Builder(f"SW_barriers_{area}_UNVERIFIED")
    for w in works["barriers"]:
        wall(walls, w["path"], profiles[w["on"]], w["up"], w["down"], w["width"], concrete)
    paint = kit.Builder(f"SW_road_paint_{area}_UNVERIFIED")
    for m in works["lines"]:
        material = kit.mat("paint", f"road_{m['colour']}", PAINT[m["colour"]], 0.7)
        profile = profiles[m["on"]]
        line = _points(m["path"], LINE_STEP)
        for part in geom.dashes(line, *m["dash"]) if m.get("dash") else [line]:
            a, c = geom.offset(part, m["width"] / 2), geom.offset(part, -m["width"] / 2)
            verts = _on_road(profile, a, terrain) + _on_road(profile, c, terrain)
            k = len(part)
            quads = [(i, k + i, k + i + 1, i + 1) for i in range(k - 1)]
            paint.faces(verts, quads, material)
    out = []
    for b, used, solid in (
        (decks, works["bridges"], True),
        (walls, works["barriers"], True),
        (paint, works["lines"], False),
    ):
        if used:
            out.append(b.finish(recalc=solid))
    return out
