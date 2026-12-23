"""The filming tower west of Pittser Field: a round galvanised column, a spiral stair of steel round
it, and a square deck with mesh rails at its top. The plan's numbers are measured in the 2023 LiDAR
and in two drone photos of October 2024. Pure geometry (tests/py/test_filmtower.py); `build` writes
the mesh."""

import math

try:
    import kit
except ImportError:  # outside Blender: the tests use the pure part
    kit = None

RISER = 0.19  # about; the number of steps is whole
RAIL = 1.1  # height of the hand rails over tread and deck


def treads(plan):
    """The steps of the spiral as (start angle, end angle, level), radians anticlockwise from east,
    from the ground up. The last one lies a riser under the deck, and ends at the angle `ends`."""
    height = plan["deck_level"] - plan["foot"]
    n = round(height / RISER)
    rise, last = height / n, math.radians(plan["ends"])
    step = 2 * math.pi * rise / plan["pitch"]
    count = n - 1
    return [
        (last - (count - k) * step, last - (count - k - 1) * step, plan["foot"] + (k + 1) * rise)
        for k in range(count)
    ]


def gap(plan):
    """The part of the deck's west side, as two y, where the stair comes up to it."""
    a = math.radians(plan["ends"])
    y = plan["at"][1] + (plan["column"] + plan["reach"]) / 2 * math.sin(a)
    half = (plan["reach"] - plan["column"]) / 2 + 0.1
    return max(plan["deck"][1], y - half), min(plan["deck"][3], y + half)


def rails(plan):
    """The deck's rails as straight lines between two points: all four sides, less the gap."""
    x0, y0, x1, y1 = plan["deck"]
    g0, g1 = gap(plan)
    lines = [((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1))]
    lines += [((x0, y1), (x0, g1)), ((x0, g0), (x0, y0))]
    return [(p, q) for p, q in lines if math.dist(p, q) > 0.05]


def build(plan, name):
    steel = kit.mat("metal", "tower_steel", kit.srgb(plan.get("colour", "#9aa1ab")), 0.5, 0.5)
    mesh = kit.mat("metal", "tower_mesh", kit.srgb("#8e949c"), 0.6, 0.3, alpha=0.45)
    b, (x, y), inner, outer = kit.Builder(name), plan["at"], plan["column"], plan["reach"]
    deck = plan["deck_level"]
    b.tube((x, y, plan["foot"] - 0.2), (x, y, deck - 0.1), inner, steel, sides=14)

    def at(r, a, z):
        return (x + r * math.cos(a), y + r * math.sin(a), z)

    steps, edge = treads(plan), outer - 0.04
    for a0, a1, z in steps:
        ring = [(inner - 0.02, a0), (outer, a0), (outer, a1), (inner - 0.02, a1)]
        b.prism([at(r, a, 0)[:2] for r, a in ring], z - 0.045, z, steel)
        mid = (a0 + a1) / 2
        b.beam(at(edge, mid, z - 0.02), at(edge, mid, z + RAIL), 0.022, 0.022, steel)
    line = [(steps[0][0], steps[0][2])] + [(a1, z) for _, a1, z in steps]
    for up, r in ((RAIL, 0.024), (RAIL * 0.68, 0.012), (RAIL * 0.36, 0.012)):
        points = [at(edge, a, z + up) for a, z in line]
        for p, q in zip(points, points[1:], strict=False):
            b.tube(p, q, r, steel, sides=5, caps=False)
    x0, y0, x1, y1 = plan["deck"]
    b.box(((x0 + x1) / 2, (y0 + y1) / 2, deck - 0.07), (x1 - x0, y1 - y0, 0.14), steel)
    for (ax, ay), (bx, by) in rails(plan):
        for up, r in ((RAIL, 0.03), (0.12, 0.02)):
            b.tube((ax, ay, deck + up), (bx, by, deck + up), r, steel, sides=6)
        for px, py in ((ax, ay), (bx, by)):
            b.tube((px, py, deck - 0.05), (px, py, deck + RAIL), 0.028, steel, sides=6)
        pane = [(ax, ay, 0.12), (bx, by, 0.12), (bx, by, RAIL), (ax, ay, RAIL)]
        pane = [(u, v, deck + w) for u, v, w in pane]
        b.faces(pane, [(0, 1, 2, 3)], mesh)
        b.faces(pane, [(3, 2, 1, 0)], mesh)
    return [b.finish(weld=0.0)]
