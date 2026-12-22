"""Blanton Hall's public-facing shell, arcade and loading platform."""

import math

import bpy
import kit
from mathutils import Matrix

BASE = 135.79
SOFFIT = 140.93
COPING = 151.66
FLOOR_HEIGHT = 2.46
BEAM = SOFFIT - 1.0  # underside of the concrete beam over the open ground floor
ENTRANCE = (11, 13, 15)  # first, middle and last column line of the plaza entrance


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
    split = left + (right - left) * 0.79
    side.block(builder, span, (depth, depth + 0.085), (z0, z1), frame)
    for a, b in ((left + 0.055, split - 0.026), (split + 0.026, right - 0.055)):
        side.block(builder, (a, b), (depth - 0.016, depth), (z0 + 0.05, z1 - 0.05), glass)


def _upper(builder, side, bays, cladding, concrete, dark, frame, glass, opening=None):
    """Four storeys of the concrete grid: a low panel, a ribbon window and a dark panel above it.

    opening: the first and last column line of an entrance in place of the lowest storey."""
    length = side.length
    pitch = length / bays
    a, b = (opening[0], opening[-1]) if opening else (bays, bays)
    runs = [(0, a * pitch), (b * pitch, length)] if opening else [(0, length)]
    for span in runs:
        side.block(builder, span, (-0.17, 0.24), (BEAM, SOFFIT + 0.24), concrete)
    for row in range(4):
        z0 = SOFFIT + row * FLOOR_HEIGHT
        for span in runs if row == 0 else [(0, length)]:
            side.block(builder, span, (0.13, 0.36), (z0, z0 + FLOOR_HEIGHT), cladding)
            if cladding is not dark:
                side.block(builder, span, (0.09, 0.14), (z0 + 2.0, z0 + FLOOR_HEIGHT), dark)
            if row:
                side.block(builder, span, (-0.165, 0.17), (z0, z0 + 0.24), concrete)
        for bay in range(bays):
            if row == 0 and a <= bay < b:
                continue
            span = (bay * pitch + 0.17, (bay + 1) * pitch - 0.17)
            tint = glass[(bay * 3 + 2 * row + bay // 4) % len(glass)]
            _panes(builder, side, span, z0 + 1.10, z0 + 2.02, 0.05, frame, tint)
    for bay in range(bays + 1):
        s = bay * pitch
        span = (max(0, s - 0.17), min(length, s + 0.17))
        base = SOFFIT + FLOOR_HEIGHT if a < bay < b else SOFFIT
        side.block(builder, span, (-0.24, 0.18), (base, COPING), concrete)
    side.block(builder, (0, length), (-0.19, 0.32), (SOFFIT + 4 * FLOOR_HEIGHT, COPING), concrete)


def _columns(builder, side, bays, lines, concrete):
    """Ground-floor columns under every second line of the grid."""
    for line in lines:
        s = min(max(line * side.length / bays, 0.36), side.length - 0.36)
        side.block(builder, (s - 0.36, s + 0.36), (-0.23, 0.44), (BASE, BEAM), concrete)


def _ribbon(builder, side, span, levels, depth, frame, glass):
    """A row of upright panes in dark frames."""
    count = max(1, round((span[1] - span[0]) / 1.3))
    pitch = (span[1] - span[0]) / count
    side.block(builder, span, (depth, depth + 0.085), levels, frame)
    for i in range(count):
        s = span[0] + i * pitch
        side.block(
            builder,
            (s + 0.05, s + pitch - 0.05),
            (depth - 0.016, depth),
            (levels[0] + 0.06, levels[1] - 0.06),
            glass,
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


def _arcade(builder, paving, outer, back, grades, concrete, walk, brick, frame, glass):
    """The roof above the open walk, free-standing piers and set-back exterior doors."""
    outside = [outer.point(s, 0, BEAM) for s in (0, outer.length)]
    inside = [back.point(s, 0, BEAM) for s in (0, back.length)]
    builder.faces(outside + inside, [(2, 3, 1, 0)], concrete)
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
            walk,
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
    curve.size = 0.62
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
    obj.location = side.point((start + end) / 2, -0.47, SOFFIT + FLOOR_HEIGHT + 0.27)
    obj.rotation_euler = Matrix(
        ((side.tx, 0, side.ty), (side.ty, 0, -side.tx), (0, 1, 0))
    ).to_euler()
    return obj


def _floor(paving, side, rows, depth, walk):
    """A walk inward from the face of a side.

    rows: distance along it at the face and at the back wall, then the height at each."""
    for (s0, b0, o0, i0), (s1, b1, o1, i1) in zip(rows, rows[1:], strict=False):
        top = [
            side.point(s0, -0.05, o0),
            side.point(s1, -0.05, o1),
            side.point(b1, depth, i1),
            side.point(b0, depth, i0),
        ]
        low = [(x, y, z - 0.3) for x, y, z in top]
        paving.faces(top + low, [(0, 1, 2, 3), (4, 5, 1, 0), (5, 6, 2, 1), (7, 4, 0, 3)], walk)


def _colonnade(builder, paving, side, bays, floor, concrete, walk, brick, frame, glass):
    """The open walk under the hall along the plaza: columns, a low ceiling and a set-back wall."""
    depth, pitch = 4.0, side.length / bays
    end = ENTRANCE[0] * pitch
    _columns(builder, side, bays, range(0, ENTRANCE[0], 2), concrete)
    ceiling = [side.point(s, d, BEAM) for s, d in ((0, 0), (end, 0), (end, depth), (-depth, depth))]
    builder.faces(ceiling, [(3, 2, 1, 0)], concrete)
    _floor(paving, side, floor, depth, walk)
    side.block(builder, (-depth, end + 0.1), (depth, depth + 0.22), (BASE, SOFFIT), brick)
    for a, b in ((2.15, 3.9), (4.2, 5.9), (8.1, 9.9)):
        span = (a * pitch, b * pitch)
        _ribbon(builder, side, span, (137.65, 139.6), depth - 0.09, frame, glass)


def _plaza_entry(builder, paving, side, bays, floor, concrete, walk, brick, frame, dark, glass):
    """Four bays, two storeys high: a name beam on three columns over a folded balcony wall."""
    pitch, deep, fold = side.length / bays, 6.0, 3.2
    first, middle, last = (line * pitch for line in ENTRANCE)
    top = SOFFIT + FLOOR_HEIGHT
    side.block(
        builder, (first - 0.2, last + 0.2), (-0.45, 0.25), (top - 0.06, top + 1.04), concrete
    )
    for s in (first, middle, last):
        side.block(builder, (s - 0.3, s + 0.3), (-0.45, 0.42), (BASE, top), concrete)
    side.block(builder, (first - 0.72, first - 0.42), (-0.24, 0.18), (BASE, COPING), concrete)
    for s in (first + pitch, last - pitch):
        side.block(builder, (s - 0.25, s + 0.25), (fold - 0.1, fold + 0.4), (BASE, top), concrete)
    _floor(paving, side, floor, deep, walk)
    plates = [
        side.point(s, d, top) for s, d in ((first, 0), (last, 0), (last, deep), (first, deep))
    ]
    builder.faces(plates, [(3, 2, 1, 0)], concrete)

    # the balcony wall folds back and forth between the columns; the floor behind it meets the wall
    line = [(first + i * pitch, 0.15 if i % 2 == 0 else fold) for i in range(5)]
    for (s0, d0), (s1, d1) in zip(line, line[1:], strict=False):
        fold_side = Side(side.point(s0, d0, 0)[:2], side.point(s1, d1, 0)[:2])
        span = (0, fold_side.length)
        fold_side.block(builder, span, (-0.1, 0.1), (BEAM, SOFFIT + 0.12), concrete)
        for z, order in ((BEAM + 0.02, (3, 2, 1, 0)), (SOFFIT - 0.15, (0, 1, 2, 3))):
            ring = [side.point(*p, z) for p in ((s0, d0), (s1, d1), (s1, deep), (s0, deep))]
            builder.faces(ring, [order], concrete)
    # upper floor: dark panels under tall panes between brick returns
    side.block(builder, (first, last), (deep, deep + 0.2), (BASE, top), brick)
    span = (first + 0.7 * pitch, last - 0.2 * pitch)
    _ribbon(builder, side, span, (SOFFIT + 0.95, top - 0.1), deep - 0.09, frame, glass)
    _ribbon(builder, side, span, (SOFFIT - 0.1, SOFFIT + 0.95), deep - 0.09, frame, dark)
    for s in (first, last):
        side.block(builder, (s - 0.1, s + 0.1), (0.4, deep), (BASE, top), brick)
    # ground floor: glazed doors on the left half, brick along the fold on the right
    left = (first + 0.12, middle + 0.4)
    _storefront(builder, side, left, 136.95, deep - 0.35, (brick, frame, glass))
    corner = [(middle + 0.4, deep), (last - pitch, fold + 0.35), (last, 0.45)]
    for p, q in zip(corner, corner[1:], strict=False):
        wall = Side(side.point(*p, 0)[:2], side.point(*q, 0)[:2])
        wall.block(builder, (0, wall.length), (0, 0.2), (BASE, BEAM + 0.05), brick)
    return first, last


def _dock(builder, side, walk, brick, frame, steel):
    start, end, front, level = 10.6, 20.2, -5.80, 136.82
    side.block(builder, (start, end), (front, 0.02), (135.58, level), walk)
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
    brick = kit.mat("concrete", "blanton_facade_brown_block", kit.srgb("#75645a"), 0.90)
    dark = kit.mat("paint", "blanton_charcoal_panels", kit.srgb("#393737"), 0.82)
    precast = kit.srgb("#a9a69d")
    concrete = kit.mat("concrete", "blanton_facade_precast", precast, 0.90)
    # The paving pass excludes facades. Rougher walk surfaces stay distinct through export.
    walk = kit.mat("concrete", "blanton_walk_precast", precast, 0.96)
    frame = kit.mat("metal", "blanton_window_frames", kit.srgb("#292829"), 0.55, metal=0.18)
    steel = kit.mat("metal", "blanton_galvanized", kit.srgb("#8c8d87"), 0.71, metal=0.34)
    brass = kit.mat("metal", "blanton_lettering_bronze", kit.srgb("#74491f"), 0.55, metal=0.33)
    glass = [
        kit.mat("glass", f"blanton_ribbon_{i}", kit.srgb(colour), 0.26, metal=0.12)
        for i, colour in enumerate(("#7c8482", "#4d585c", "#98a09b", "#626d6e"))
    ]
    shell = kit.Builder(name)
    paving = kit.Builder(name.removesuffix("_UNVERIFIED") + "_arcade_walk_UNVERIFIED")
    ring = plan["outline"]
    sides = [Side(a, b) for a, b in zip(ring, ring[1:] + ring[:1], strict=True)]
    for side, bays, cladding in zip(
        sides, plan["bays"], (dark, dark, dark, brick, brick, brick), strict=True
    ):
        opening = ENTRANCE if side is sides[1] else None
        _upper(shell, side, bays, cladding, concrete, dark, frame, glass, opening)

    # The adjacent ground walls meet the ends of the west arcade's inset rear wall.
    west_south, west_north = plan["arcade_back"]
    west = Side(west_south, ring[1])
    corner = west.point(west.length - 5.66, 0, 0)[:2]  # the plaza colonnade is open at this end
    for a, b in ((west_south, corner), (ring[3], ring[4])):
        wall = Side(a, b)
        wall.block(shell, (0, wall.length), (0, 0.23), (BASE, SOFFIT), brick)
    _arcade(
        shell,
        paving,
        sides[5],
        Side(west_north, west_south),
        plan["arcade_floor"],
        concrete,
        walk,
        brick,
        frame,
        glass[0],
    )
    east, deep = sides[2], 1.2
    east.block(shell, (0, east.length), (deep, deep + 0.23), (BASE, SOFFIT), brick)
    ends = ((0, 0), (east.length, 0), (east.length, deep), (0, deep))
    shell.faces([east.point(s, d, BEAM) for s, d in ends], [(3, 2, 1, 0)], concrete)
    for i in (2, 3):
        _columns(shell, sides[i], plan["bays"][i], range(0, plan["bays"][i] + 1, 2), concrete)
    plaza, bays = sides[1], plan["bays"][1]
    _colonnade(
        shell, paving, plaza, bays, plan["plaza_floor"], concrete, walk, brick, frame, glass[0]
    )
    start, end = _plaza_entry(
        shell,
        paving,
        plaza,
        bays,
        plan["entrance_floor"],
        concrete,
        walk,
        brick,
        frame,
        dark,
        glass[1],
    )
    # the lawn side of the plaza front: brown panels between columns
    shell_span = (end, plaza.length)
    plaza.block(shell, shell_span, (0.1, 0.3), (BASE, SOFFIT), brick)
    _columns(shell, plaza, bays, (17, 19), concrete)
    _dock(shell, Side(ring[4], west_north), walk, brick, frame, steel)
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
