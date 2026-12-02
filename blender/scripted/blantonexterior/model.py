"""Blanton Hall's public-facing shell, arcade and loading platform."""

import math

import bpy
import kit
from mathutils import Matrix

BASE = 135.79
SOFFIT = 140.93
COPING = 151.66
FLOOR_HEIGHT = 2.57


class Side:
    """Coordinates along a facade and inward from its face, in metres."""

    def __init__(self, start, end):
        self.start = start
        self.length = math.dist(start, end)
        self.tx = (end[0] - start[0]) / self.length
        self.ty = (end[1] - start[1]) / self.length
        self.angle = math.degrees(math.atan2(self.ty, self.tx))

    def point(self, s, depth, z):
        return (
            self.start[0] + self.tx * s - self.ty * depth,
            self.start[1] + self.ty * s + self.tx * depth,
            z,
        )

    def block(self, builder, span, depths, levels, material):
        centre = self.point(sum(span) / 2, sum(depths) / 2, sum(levels) / 2)
        size = tuple(b - a for a, b in (span, depths, levels))
        builder.box(centre, size, material, self.angle)


def _panes(builder, side, span, z0, z1, depth, frame, glass):
    """Deep shadow line, inset opaque glass and a vertical mullion on the outside face."""
    left, right = span
    split = left + (right - left) * 0.68
    side.block(builder, span, (depth, depth + 0.085), (z0, z1), frame)
    for a, b in ((left + 0.055, split - 0.026), (split + 0.026, right - 0.055)):
        side.block(builder, (a, b), (depth - 0.016, depth), (z0 + 0.05, z1 - 0.05), glass)


def _upper(builder, side, bays, cladding, concrete, frame, glass):
    length = side.length
    pitch = length / bays
    side.block(builder, (0, length), (-0.19, 0.22), (SOFFIT, SOFFIT + 0.34), concrete)
    for row in range(4):
        z0 = SOFFIT + 0.34 + row * FLOOR_HEIGHT
        side.block(builder, (0, length), (0.13, 0.36), (z0, z0 + FLOOR_HEIGHT), cladding)
        side.block(builder, (0, length), (-0.165, 0.17), (z0, z0 + 0.26), concrete)
        for bay in range(bays):
            span = (bay * pitch + 0.24, (bay + 1) * pitch - 0.24)
            tint = glass[(bay + 2 * row) % len(glass)]
            _panes(builder, side, span, z0 + 1.06, z0 + 2.34, 0.05, frame, tint)
    for bay in range(bays + 1):
        s = bay * pitch
        span = (max(0, s - 0.17), min(length, s + 0.17))
        side.block(builder, span, (-0.24, 0.18), (SOFFIT, COPING), concrete)
    side.block(
        builder,
        (0, length),
        (-0.19, 0.32),
        (SOFFIT + 0.34 + 4 * FLOOR_HEIGHT, COPING),
        concrete,
    )


def _storefront(builder, side, span, floor, depth, materials):
    brick, frame, glass = materials
    a, b = span
    side.block(builder, span, (depth + 0.07, depth + 0.26), (BASE, floor), brick)
    side.block(builder, span, (depth + 0.07, depth + 0.26), (floor + 2.61, SOFFIT), brick)
    count = round((b - a) / 1.65)
    pitch = (b - a) / count
    for i in range(count):
        s0 = a + i * pitch
        _panes(
            builder,
            side,
            (s0 + 0.035, s0 + pitch - 0.035),
            floor,
            floor + 2.61,
            depth,
            frame,
            glass,
        )


def _arcade(builder, paving, outer, back, grades, concrete, soffit, brick, frame, glass):
    """The roof above the open walk, free-standing piers and set-back exterior doors."""
    outside = [outer.point(s, 0, SOFFIT) for s in (0, outer.length)]
    inside = [back.point(s, 0, SOFFIT) for s in (0, back.length)]
    builder.faces(outside + inside, [(2, 3, 1, 0)], soffit)
    for a, b in zip(grades, grades[1:], strict=False):
        (t0, outer0, inner0), (t1, outer1, inner1) = a, b
        top = [
            outer.point(t0 * outer.length, 0, outer0),
            outer.point(t1 * outer.length, 0, outer1),
            back.point(t1 * back.length, 0, inner1),
            back.point(t0 * back.length, 0, inner0),
        ]
        bottom = [(x, y, z - 0.18) for x, y, z in top]
        paving.faces(
            top + bottom,
            [(0, 1, 2, 3), (4, 5, 1, 0), (5, 6, 2, 1), (6, 7, 3, 2), (7, 4, 0, 3)],
            concrete,
        )
    for i in range(10):
        s = 0.32 + (outer.length - 0.64) * i / 9
        outer.block(builder, (s - 0.24, s + 0.24), (-0.23, 0.44), (BASE, SOFFIT), concrete)
    middle = back.length * 0.52
    a, b = middle - 7.5, middle + 6.0
    for span in ((0, a), (b, back.length)):
        back.block(builder, span, (0, 0.24), (BASE, SOFFIT), brick)
    _storefront(builder, back, (a, b), 136.74, 0, (brick, frame, glass))


def _sign(side, start, end, brass, name):
    curve = bpy.data.curves.new(name, "FONT")
    curve.body = "BLANTON HALL"
    curve.align_x = "CENTER"
    curve.size = 0.36
    curve.space_character = 1.1
    curve.extrude = 0.008
    curve.resolution_u = 5
    original = bpy.data.objects.new(name, curve)
    kit.collection().objects.link(original)
    depsgraph = bpy.context.evaluated_depsgraph_get()
    mesh = bpy.data.meshes.new_from_object(original.evaluated_get(depsgraph))
    bpy.data.objects.remove(original, do_unlink=True)
    bpy.data.curves.remove(curve)
    mesh.materials.append(brass)
    obj = bpy.data.objects.new(name, mesh)
    kit.collection().objects.link(obj)
    obj.location = side.point((start + end) / 2, -0.27, SOFFIT - 0.31)
    obj.rotation_euler = Matrix(
        ((side.tx, 0, side.ty), (side.ty, 0, -side.tx), (0, 1, 0))
    ).to_euler()
    return obj


def _plaza_entry(builder, side, concrete, soffit, brick, frame, glass):
    start, end, depth = 48.1, 59.7, 2.65
    for span in ((0, start), (end, side.length)):
        side.block(builder, span, (0, 0.25), (BASE, SOFFIT), brick)
    for s in (start, (start + end) / 2, end):
        side.block(builder, (s - 0.30, s + 0.30), (-0.21, 0.46), (BASE, SOFFIT), concrete)
    for s in (start, end):
        side.block(builder, (s - 0.09, s + 0.09), (0, depth), (BASE, SOFFIT), brick)
    side.block(builder, (start, end), (0, depth), (SOFFIT, SOFFIT + 0.17), soffit)
    side.block(builder, (start, end), (-0.19, 0.24), (SOFFIT - 0.50, SOFFIT), soffit)
    side.block(builder, (start, end), (0.01, depth), (136.77, 136.98), concrete)
    _storefront(builder, side, (start, end), 136.98, depth, (brick, frame, glass))
    return start, end


def _dock(builder, side, concrete, brick, frame, steel):
    start, end, front, level = 10.6, 20.2, -5.80, 136.82
    side.block(builder, (start, end), (front, 0.02), (135.58, level), concrete)
    # Dock door and the return rails alongside the clear loading edge.
    opening = (start + 4.2, start + 5.4)
    for span in ((0, opening[0]), (opening[1], side.length)):
        side.block(builder, span, (0, 0.25), (BASE, SOFFIT), brick)
    side.block(builder, opening, (0.075, 0.25), (BASE, level), brick)
    side.block(builder, opening, (0.075, 0.25), (level + 2.20, SOFFIT), brick)
    side.block(builder, opening, (0.05, 0.22), (level, level + 2.20), frame)
    side.block(
        builder, (opening[0] + 0.07, opening[1] - 0.07), (0.03, 0.05), (level, level + 2.14), steel
    )
    for s, a, b in ((start + 0.15, front + 0.14, -0.55), (end - 0.15, front + 0.14, -0.55)):
        for depth in (a, (a + b) / 2, b):
            builder.tube(
                side.point(s, depth, level - 0.02), side.point(s, depth, level + 0.98), 0.026, steel
            )
        for z in (level + 0.48, level + 0.98):
            builder.tube(side.point(s, a, z), side.point(s, b, z), 0.027, steel)


def build(plan, name):
    brick = kit.mat("brick", "blanton_tan_brown", kit.srgb("#806456"), 0.90)
    dark = kit.mat("paint", "blanton_charcoal_panels", kit.srgb("#393737"), 0.82)
    precast = kit.srgb("#aaa69b")
    concrete = kit.mat("concrete", "blanton_precast", precast, 0.90)
    # The smoother soffit stays distinct through export. The paving pass excludes roof materials.
    soffit = kit.mat("concrete", "blanton_soffit_roof", precast, 0.82)
    frame = kit.mat("metal", "blanton_window_frames", kit.srgb("#292829"), 0.55, metal=0.18)
    steel = kit.mat("metal", "blanton_galvanized", kit.srgb("#8c8d87"), 0.71, metal=0.34)
    brass = kit.mat("metal", "blanton_lettering_bronze", kit.srgb("#997444"), 0.55, metal=0.33)
    glass = [
        kit.mat("glass", f"blanton_ribbon_{i}", kit.srgb(colour), 0.26, metal=0.12)
        for i, colour in enumerate(("#354049", "#42515a", "#4e5b63", "#637076"))
    ]
    shell = kit.Builder(name)
    paving = kit.Builder(name.removesuffix("_UNVERIFIED") + "_arcade_walk_UNVERIFIED")
    ring = plan["outline"]
    sides = [Side(a, b) for a, b in zip(ring, ring[1:] + ring[:1], strict=True)]
    for side, bays, cladding in zip(
        sides, plan["bays"], (dark, dark, dark, brick, brick, brick), strict=True
    ):
        _upper(shell, side, bays, cladding, concrete, frame, glass)

    # The adjacent ground walls meet the ends of the west arcade's inset rear wall.
    west_south, west_north = plan["arcade_back"]
    for a, b in ((west_south, ring[1]), (ring[2], ring[3]), (ring[3], ring[4])):
        wall = Side(a, b)
        wall.block(shell, (0, wall.length), (0, 0.23), (BASE, SOFFIT), brick)
    _arcade(
        shell,
        paving,
        sides[5],
        Side(west_north, west_south),
        plan["arcade_floor"],
        concrete,
        soffit,
        brick,
        frame,
        glass[0],
    )
    start, end = _plaza_entry(shell, sides[1], concrete, soffit, brick, frame, glass[1])
    _dock(shell, Side(ring[4], west_north), concrete, brick, frame, steel)
    for x, y in plan["roof_vents"]:
        shell.tube((x, y, 153.18), (x, y, 153.64), 0.29, steel, sides=12)
        shell.tube((x, y, 153.63), (x, y, 153.76), 0.39, frame, sides=12, radius1=0.32)

    sign = _sign(
        sides[1], start, end, brass, name.removesuffix("_UNVERIFIED") + "_letters_UNVERIFIED"
    )
    objects = [shell.finish(recalc=False), paving.finish(recalc=False), sign]
    for obj in objects:
        obj["tile"] = "blantonexterior"
    return objects
