"""Structures of the quads that are neither ground nor furniture: the curved arcade beside Cole
Hall and the pavilion at its end (their shapes: arcade.py), and the amphitheatre's stage lights."""

import math

import arcade
import geom
import kit
import massing

STONE = "#e2dbcf"  # pale cast stone and render of both, from drone photos in flat light


def _add(b, rings, material):
    for ring in rings:
        b.faces(ring, [tuple(range(len(ring)))], material)


def build_arcade(plan, name):
    stone = kit.mat("plaster", "cast_stone", kit.srgb(plan.get("colour", STONE)), 0.85)
    b = kit.Builder(name)
    for shape in (arcade.wall, arcade.plinths, arcade.coping):
        _add(b, shape(plan), stone)
    return [b.finish(weld=0.0, recalc=False)]


def build_pavilion(plan, name):
    """Four corner piers with an arch between each two, under a pyramid roof of clay tiles."""
    stone = kit.mat("plaster", "cast_stone", kit.srgb(plan.get("colour", STONE)), 0.85)
    tile = kit.mat("rooftile", "pavilion", kit.srgb(plan["roof_colour"]), 0.75)
    dark = kit.mat("paint", "pavilion_eaves", kit.srgb("#3a2a24"), 0.7)
    b = kit.Builder(name)
    for i, part in enumerate(arcade.pavilion(plan)):
        _add(b, arcade.wall(part), stone)
        if i % 2 == 0:
            _add(b, arcade.plinths(part), stone)
    ring, eave = arcade.corners(plan, plan["side"] + 2 * plan["overhang"]), plan["eave"]
    _, slopes, _ = massing.roof(ring, "hip", plan["apex"], eave)
    _add(b, slopes, tile)
    low = plan["top"]  # the dark eaves board, and the ceiling under the roof
    for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1], strict=True):
        _add(b, [[(x0, y0, low), (x1, y1, low), (x1, y1, eave), (x0, y0, eave)]], dark)
    _add(b, [[(x, y, low) for x, y in ring[::-1]]], dark)
    peak = (*plan["at"], plan["apex"])
    for x, y in ring:  # the rows of round ridge tiles down the four hips
        _add(b, _ridge((x, y, eave), peak), tile)
    return [b.finish(weld=0.0, recalc=False)]


def _ridge(foot, peak, half=0.09, high=0.07):
    """Two faces that stand over a hip of a roof from `foot` to `peak`."""
    dx, dy = peak[0] - foot[0], peak[1] - foot[1]
    n = math.hypot(dx, dy)
    sx, sy = dy / n * half, -dx / n * half

    def at(p, side, up):
        return (p[0] + sx * side, p[1] + sy * side, p[2] + up)

    ends = [[at(p, 1, -0.02), at(p, 0, high), at(p, -1, -0.02)] for p in (foot, peak)]
    (a, b, c), (d, e, f) = ends
    faces = [[a, d, e, b], [b, e, f, c], [a, b, c]]
    assert geom.area([q[:2] for q in faces[0]]) > 0
    return faces


def _steel():
    return kit.mat("metal", "stage_steel", kit.srgb("#8fa3ad"), 0.5, 0.4)


def _black():
    return kit.mat("paint", "stage_lamp", kit.srgb("#1b1c1e"), 0.6)


def _lens():
    return kit.mat("glass", "stage_lens", kit.srgb("#5d6670"), 0.2)


def _hoop(b, P, centre, radius, material, tube=0.02, sides=16):
    """A ring of tube round a plan point `centre` (u, v, w)."""
    u, v, w = centre
    turn = [2 * math.pi * k / sides for k in range(sides + 1)]
    pts = [P(u + radius * math.cos(a), v + radius * math.sin(a), w) for a in turn]
    for p, q in zip(pts, pts[1:], strict=False):
        b.tube(p, q, tube, material, sides=5, caps=False)


def _flood(b, P, u, v, w, angle, size=(0.34, 0.5, 0.34)):
    """A black box flood on its bracket, its lens toward `angle`."""
    b.box(P(u, v, w), size, _black(), angle=angle)
    a = math.radians(angle)
    x, y, z = P(u, v, w)
    front = (x + math.cos(a) * (size[0] / 2 + 0.004), y + math.sin(a) * (size[0] / 2 + 0.004), z)
    b.box(front, (0.01, size[1] * 0.86, size[2] * 0.76), _lens(), angle=angle)


def build_light_tower(plan, name):
    """A stage light tower: a round mast and a square post on a common foot, a caged ladder, a
    round railed platform, and over it a bar and two pipes that carry three flat floods. `at` is
    the mast, `angle` the bearing it lights toward, `ladder` the plan point of the ladder's cage."""
    steel, black = _steel(), _black()
    foot, deck, top = plan["foot"], plan["platform"], plan["top"]
    b, P = kit.Builder(name), kit.placer((*plan["at"], 0.0), plan["angle"])
    b.tube(P(0, 0, foot), P(0, 0, top - 0.75), 0.2, steel, sides=14)
    x, y = plan["post"]
    b.box((x, y, (foot + deck) / 2), (0.15, 0.15, deck - foot), steel, angle=plan["angle"])
    # the platform: a disc on a deep rim, three hoops of rail on ten posts
    r = 1.22
    turn = [2 * math.pi * k / 24 for k in range(24)]
    disc = [P(r * math.cos(a), r * math.sin(a))[:2] for a in turn]
    b.prism(disc, deck - 0.16, deck, steel, bottom=True)
    for w in (0.12, 0.55, 1.07):
        _hoop(b, P, (0, 0, deck + w), r - 0.03, steel, 0.024, 24)
    for k in range(10):
        a = 2 * math.pi * k / 10
        u, v = (r - 0.03) * math.cos(a), (r - 0.03) * math.sin(a)
        b.tube(P(u, v, deck), P(u, v, deck + 1.07), 0.022, steel, sides=5, caps=False)
    # the ladder, in a cage from 2.1 m up
    lx, ly = plan["ladder"]
    face = math.degrees(math.atan2(plan["at"][1] - ly, plan["at"][0] - lx))
    L = kit.placer((lx, ly, 0.0), face)
    for v in (-0.2, 0.2):
        b.tube(L(0.3, v, foot + 0.1), L(0.3, v, deck + 0.9), 0.022, steel, sides=5, caps=False)
    n = int((deck - foot) / 0.3)
    for k in range(1, n):
        b.tube(L(0.3, -0.2, foot + 0.3 * k), L(0.3, 0.2, foot + 0.3 * k), 0.013, steel, sides=4)
    low = foot + 2.1
    for k in range(5):
        _hoop(b, L, (0, 0, low + (deck - low) * k / 4), 0.36, steel, 0.018, 12)
    for a in (90, 135, 180, 225, 270):
        u, v = 0.36 * math.cos(math.radians(a)), 0.36 * math.sin(math.radians(a))
        b.tube(L(u, v, low), L(u, v, deck), 0.014, steel, sides=4, caps=False)
    # over the platform: a box bar across the mast's head, two pipes before it, three floods
    head = top - 0.75
    a = math.radians(plan["bar"])
    ux, uy = math.cos(a) * 1.3, math.sin(a) * 1.3
    (x, y), z = plan["at"], head - 0.08
    b.beam((x - ux, y - uy, z), (x + ux, y + uy, z), 0.12, 0.18, steel)
    for w in (head - 0.28, head - 0.95):
        b.beam(P(0, 0, w), P(0.36, 0, w), 0.1, 0.1, steel)
        b.tube(P(0.36, -1.0, w), P(0.36, 1.0, w), 0.035, steel, sides=6)
    b.box(P(0.02, 0.3, head - 1.0), (0.3, 0.26, 0.62), steel, angle=plan["angle"])
    for v in (-0.85, 0.0, 0.85):
        w = head - 0.28
        b.tube(P(0.36, v, w), P(0.42, v, w + 0.42), 0.035, steel, sides=6)
        b.beam(P(0.4, v, w + 0.4), P(0.78, v, w + 0.9), 0.34, 0.07, black)
    return [b.finish(recalc=False)]


def build_light_frame(plan, name):
    """A goal-like frame of steel on a bastion: `feet` its two posts' plan points, `foot` and `top`
    their heights; five black floods along the top and two on the middle rail, toward `angle`."""
    steel = _steel()
    (x0, y0), (x1, y1) = plan["feet"]
    n, turn = math.hypot(x1 - x0, y1 - y0), math.degrees(math.atan2(y1 - y0, x1 - x0))
    b, P = kit.Builder(name), kit.placer((x0, y0, 0.0), turn)
    foot, top = plan["foot"], plan["top"] - 0.42
    for u in (0, n):
        b.box(P(u, 0, (foot + top) / 2 - 0.1), (0.12, 0.12, top - foot + 0.2), steel, angle=turn)
    for w in (top - 0.05, foot + (top - foot) * 0.58):
        b.beam(P(0, 0, w), P(n, 0, w), 0.09, 0.09, steel)
    for k in range(5):
        _flood(b, P, n * (0.09 + 0.205 * k), 0, top + 0.23, plan["angle"])
    for u in (0.14 * n, 0.88 * n):
        _flood(b, P, u, 0, foot + (top - foot) * 0.58 + 0.2, plan["angle"], (0.2, 0.28, 0.3))
    return [b.finish(recalc=False)]


def build_crescent(plan, name):
    """A sculpture: a round slab on a narrower foot, and on its rim a blade that bends up and over
    the slab. `at` the slab's centre, `radius`, `foot` the ground, `slab` the slab's top, `top` the
    blade's tip; the blade stands toward `angle`, `reach` from the centre, `width` [foot, tip]."""
    stone = kit.mat("stone", "crescent_slab", kit.srgb(plan["slab_colour"]), rough=0.85)
    blade = kit.mat("metal", "crescent_blade", kit.srgb(plan["blade_colour"]), rough=0.5)
    dark = kit.mat("metal", "crescent_hole", kit.srgb("#1d2122"), rough=0.9)
    (x, y), r, z = plan["at"], plan["radius"], plan["slab"]
    b, P = kit.Builder(name), kit.placer((x, y, 0.0), plan["angle"])
    b.tube((x, y, plan["foot"] - 0.3), (x, y, z - 0.22), 0.62 * r, stone, sides=20, caps=False)
    b.tube((x, y, z - 0.22), (x, y, z), r, stone, sides=28)
    b.tube((x, y, z - 0.02), (x, y, z + 0.004), 0.24 * r, dark, sides=14)
    # the blade: sections along a true arc, upright at the foot and leaning over the slab at the tip
    n, high, lean = 9, plan["top"] - z, plan["lean"]
    radius = (high**2 + lean**2) / (2 * lean)
    span, verts = math.asin(min(1.0, high / radius)), []
    for i in range(n):
        t = i / (n - 1)
        a, half = span * t, (1 - t) * plan["width"][0] / 2 + t * plan["width"][1] / 2
        thick = 0.11 * (1 - t) + 0.03 * t
        for d, v in ((thick, -half), (thick, half), (-thick, half), (-thick, -half)):
            u = plan["reach"] - radius + (radius + d) * math.cos(a)
            verts.append(P(u, v, z - 0.02 + (radius + d) * math.sin(a)))
    rings = [[4 * i + k for k in range(4)] for i in range(n)]
    faces = [
        (p[k], p[(k + 1) % 4], q[(k + 1) % 4], q[k])
        for p, q in zip(rings, rings[1:], strict=False)
        for k in range(4)
    ]
    b.faces(verts, [*faces, tuple(rings[-1]), tuple(rings[0][::-1])], blade)
    return [b.finish(weld=0)]
