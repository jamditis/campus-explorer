"""Bridges, barriers and raised paint of a road plan (`roadworks` in the layout, from network.py).

A bridge is a deck between two joints: a slab, the steel girders under it (`girders` of them, as
deep as `thick` less the `slab`), an abutment wall below each joint, and a bent under it at each of
its `piers`: round columns down to `foot` and a cap beam the girders lie on.
Its edges and every other barrier are `barriers`: a wall along a line, from `down` metres below the
road it stands on to `up` above it; with `taper` its top comes down to the road over that many
metres at its first and last end, and a line thins out the same way. `lines` are paint as thin
strips just above the road: a highway is too long for painted sheets (ground.py), and the strips run
on over the decks. Crosswalks are not among them: they are painted, on small patches with sheets of
their own (network.py, `patch`).
"""

import math

import geom
import grades
import kit
import numpy as np

STEP = 8.0  # metres between the points of a strip or a wall along a road
LINE_STEP = 2.0  # and of a lane line, as close as the ground's own points (ground.GRID)
LIFT = 0.025  # metres: paint above the road
FLAT = 0.005  # metres: a lane line keeps the points that hold it this close to its road
DECK = 1.0  # metres: ground further than this below a line's road is what a bridge crosses
PAINT = {"white": (0.80, 0.80, 0.78), "yellow": (0.75, 0.50, 0.08)}
CONCRETE = (0.46, 0.45, 0.42)
STEEL = (0.16, 0.15, 0.14)
GIRDER = 0.4  # metres: a girder's width, flange to flange
OVERHANG = 1.0  # metres from the deck's edge to the middle of the outer girder
CAP = (1.3, 1.2)  # metres: width and depth of a bent's cap beam
COLUMN = (0.55, 6.0)  # metres: a column's radius, and the most two columns stand apart


def _at(profile, pts, dz=0.0, ground=None):
    """The points at the profile's height, or with `ground` (grades.Grades) at that of the paving
    they stand on."""
    height = ground.height if ground else grades.along
    z = height(profile, [p[0] for p in pts], [p[1] for p in pts])
    out = [(p[0], p[1], float(h)) for p, h in zip(pts, z, strict=True)]
    out = ground.settle(out) if ground else out
    return [(x, y, h + dz) for x, y, h in out]


def _on_road(profile, pts, terrain):
    """Points of a lane line, just above the ground as built (where two roads join, neither's own
    height), or above the road's own height on a bridge."""
    x, y = np.array([p[0] for p in pts]), np.array([p[1] for p in pts])
    own, z = terrain.grades.height(profile, x, y), terrain.surface(x, y, True)
    z = np.where(np.abs(z - own) < DECK, z, own) + LIFT
    return [(p[0], p[1], float(h)) for p, h in zip(pts, z, strict=True)]


def _points(path, step=STEP):
    """The path's corners and arcs, and points between them, so a wall keeps its line and its
    heights."""
    return [p[:2] for p in geom.resample([q[:2] for q in geom.expand(path, False)], step)]


def wall(b, path, profile, up, down, width, material, bottom=False, ground=None, taper=(0, 0)):
    """A wall `width` thick along the path, open below unless `bottom` (a girder seen from under
    its bridge); `taper`: the metres at its first and last end over which its top comes down to the
    road. Builder.finish turns the faces outward."""
    mid = _points(path)
    tops = [up * k for k in geom.taper(mid, *taper)]
    left, right = geom.offset(mid, width / 2), geom.offset(mid, -width / 2)
    verts = []
    heights = _at(profile, mid, ground=ground)
    for p, q, (_x, _y, z), up in zip(left, right, heights, tops, strict=True):
        verts += [(*p[:2], z - down), (*p[:2], z + up), (*q[:2], z + up), (*q[:2], z - down)]
    faces = []
    for i in range(len(mid) - 1):
        a, d = 4 * i, 4 * (i + 1)
        faces += [(a, d, d + 1, a + 1), (a + 1, d + 1, d + 2, a + 2), (a + 2, d + 2, d + 3, a + 3)]
        if bottom:
            faces.append((a + 3, d + 3, d, a))
    n = 4 * (len(mid) - 1)
    faces += [(0, 1, 2, 3), (n + 3, n + 2, n + 1, n)]
    b.faces(verts, faces, material)


def _even(edge, n):
    """`n` points evenly along the edge, both its ends among them."""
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


def deck(b, br, profile, material, steel):
    """The slab of a bridge and its girders: `left` and `right` are its edges, both in the direction
    of travel."""
    n = max(2, round(geom.length(br["left"]) / STEP) + 1)
    left, right = _even(br["left"], n), _even(br["right"], n)
    slab, thick = br["slab"], br["thick"]
    verts = []
    for a, c in zip(_at(profile, left), _at(profile, right), strict=True):
        verts += [a, c, (a[0], a[1], a[2] - slab), (c[0], c[1], c[2] - slab)]
    faces = []
    for i in range(n - 1):
        a, d = 4 * i, 4 * (i + 1)
        faces += [(a, a + 1, d + 1, d), (a + 2, d + 2, d + 3, a + 3)]
        faces += [(a, d, d + 2, a + 2), (a + 1, a + 3, d + 3, d + 1)]
    m = 4 * (n - 1)
    faces += [(0, 2, 3, 1), (m, m + 1, m + 3, m + 2)]
    b.faces(verts, faces, material)
    for k in range(br["girders"]):
        line = []
        for p, q in zip(left, right, strict=True):
            w = geom.length([p, q])
            t = (OVERHANG + (w - 2 * OVERHANG) * k / (br["girders"] - 1)) / w
            line.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
        wall(b, line, profile, -slab, thick, GIRDER, steel, bottom=True)


def bent(b, pier, br, profile, material):
    """A pier: the cap beam along `line` right under the girders, and round columns below it."""
    p, q = pier["line"]
    zs = [z - br["thick"] for _x, _y, z in _at(profile, [p, q])]
    width, depth = CAP
    ends = [(*p, zs[0] - depth / 2), (*q, zs[1] - depth / 2)]
    b.beam(*ends, width, depth, material)
    radius, apart = COLUMN
    n = max(2, math.ceil((geom.length([p, q]) - 2) / apart) + 1)
    for k in range(n):
        t = (1 + (geom.length([p, q]) - 2) * k / (n - 1)) / geom.length([p, q])
        x, y = (p[i] + (q[i] - p[i]) * t for i in (0, 1))
        top = zs[0] + (zs[1] - zs[0]) * t - depth + 0.05
        b.tube((x, y, pier["foot"]), (x, y, top), radius, material, sides=12, caps=False)


def build(lay, terrain):
    """The objects of the area's roadworks; `terrain` is the ground they stand on."""
    works = lay["roadworks"]
    if not works:
        return []
    ground = terrain.grades
    profiles, area = works["profiles"], lay["area"]
    concrete = kit.mat("concrete", "bridge", CONCRETE, 0.85)
    steel = kit.mat("metal", "girder", STEEL, 0.7)
    decks = kit.Builder(f"SW_bridge_{area}_UNVERIFIED")
    for br in works["bridges"]:
        deck(decks, br, profiles[br["profile"]], concrete, steel)
        for path in br["abutments"]:
            wall(decks, path, profiles[br["profile"]], -br["thick"], br["depth"], 0.6, concrete)
        for pier in br["piers"]:
            bent(decks, pier, br, profiles[br["profile"]], concrete)
    walls = kit.Builder(f"SW_barriers_{area}_UNVERIFIED")
    for w in works["barriers"]:
        wall(
            walls,
            w["path"],
            profiles[w["on"]],
            w["up"],
            w["down"],
            w["width"],
            concrete,
            ground=ground,
            taper=w.get("taper", (0, 0)),
        )
    paint = kit.Builder(f"SW_road_paint_{area}_UNVERIFIED")
    for m in works["lines"]:
        material = kit.mat("paint", f"road_{m['colour']}", PAINT[m["colour"]], 0.7)
        profile = profiles[m["on"]]
        line = _points(m["path"], LINE_STEP)
        # a line that ends with the plan thins out to nothing instead of being cut (`taper`)
        half = [m["width"] / 2 * k for k in geom.taper(line, *m.get("taper", (0, 0)))]
        parts = geom.dashes(line, *m["dash"]) if m.get("dash") else [line]
        sides = []
        for part in parts:
            wide = half if part is line else [m["width"] / 2] * len(part)
            sides += (
                [
                    (p[0] + (q[0] - p[0]) * w, p[1] + (q[1] - p[1]) * w)
                    for p, q, w in zip(part, geom.offset(part, side), wide, strict=True)
                ]
                for side in (1, -1)
            )
        # the heights of a line's dashes all at once: each question to the terrain takes its time
        high = iter(_on_road(profile, [p for side in sides for p in side], terrain))
        for part in parts:
            k = len(part)
            a, c = [next(high) for _ in range(k)], [next(high) for _ in range(k)]
            keep = sorted({*geom.thin(a, FLAT), *geom.thin(c, FLAT)})
            verts, k = [s[i] for s in (a, c) for i in keep], len(keep)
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
