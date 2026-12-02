"""Single-tier west cupola on Cole Hall. See footprint.json for the photo and survey sources."""

import math

import kit
import massing


def _octagon(half, corner=0.78):
    side = half * corner
    return [
        (-side, -half), (side, -half), (half, -side), (half, side),
        (side, half), (-side, half), (-half, side), (-half, -side),
    ]  # fmt: skip


def _loft(builder, rings, levels, material, *, smooth=False, closed=False):
    """Connect rings in lower-to-upper order, with optional end caps."""
    n = len(rings[0])
    verts = [(x, y, z) for ring, z in zip(rings, levels, strict=True) for x, y in ring]
    faces = [
        (k + i, k + (i + 1) % n, k + (i + 1) % n + n, k + i + n)
        for k in range(0, len(verts) - n, n)
        for i in range(n)
    ]
    if closed:
        faces.extend((tuple(reversed(range(n))), tuple(range(len(verts) - n, len(verts)))))
    builder.faces(verts, faces, material, smooth=smooth)


def _moulding(builder, profile, material):
    levels, widths = zip(*profile, strict=True)
    _loft(builder, [_octagon(w) for w in widths], levels, material, closed=True)


def _round(builder, centre, profile, material, sides=24):
    levels, radii = zip(*profile, strict=True)
    x, y = centre
    unit = [(math.cos(math.tau * i / sides), math.sin(math.tau * i / sides)) for i in range(sides)]
    rings = [[(x + dx * r, y + dy * r) for dx, dy in unit] for r in radii]
    _loft(builder, rings, levels, material, smooth=True)


def _ball(builder, x, y, z, radius, material):
    # Small terminal rings keep the silhouette round without degenerate pole triangles.
    profile = [
        (z + radius * dz, radius * r)
        for dz, r in ((-1, 0.02), (-0.72, 0.69), (0, 1), (0.72, 0.69), (1, 0.02))
    ]
    _round(builder, (x, y), profile, material, sides=12)


def _arch_bay(builder, ends, inner_ends, material, trim):
    """One broad face and its inner face, joined around the round-headed opening."""
    bottom, top = -4.70, -2.55
    a, b = ends
    width = math.dist(a, b)
    left, right = width / 2 - 0.63, width / 2 + 0.63
    head = massing.arch_curve(left, right, -3.17)
    opening = [(left, bottom), *head, (right, bottom)]
    panel = [(0, bottom), *opening, (width, bottom), (width, top), (0, top)]

    def point(edge, s, z):
        p, q = edge
        t = s / width
        return (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, z)

    outside = [point(ends, *p) for p in panel]
    inside = [point(inner_ends, *p) for p in panel]
    n = len(panel)
    reveals = [(i, i + n, i + 1 + n, i + 1) for i in range(1, len(opening))]
    builder.faces(
        outside + inside,
        [tuple(range(n)), tuple(reversed(range(n, 2 * n))), *reveals],
        material,
    )

    # Two shallow archivolt mouldings track the same opening. The jambs start behind the parapet.
    outward = ((b[1] - a[1]) / width, (a[0] - b[0]) / width)
    for radius, projection in ((0.659, 0.035), (0.703, 0.024)):
        mid = width / 2
        curve = massing.arch_curve(mid - radius, mid + radius, -3.80 + radius)
        path = [(mid - radius, bottom + 0.11), *curve, (mid + radius, bottom + 0.11)]
        raised = [
            (x + outward[0] * projection, y + outward[1] * projection, z)
            for s, ht in path
            for x, y, z in [point(ends, s, ht)]
        ]
        for p, q in zip(raised, raised[1:], strict=False):
            builder.tube(p, q, 0.025, trim, sides=6, caps=False)


def _belfry(builder, wood, trim):
    ring, inner = _octagon(1.43), _octagon(1.29)
    for i, start in enumerate(ring):
        j = (i + 1) % len(ring)
        if i % 2 == 0:
            _arch_bay(builder, (start, ring[j]), (inner[i], inner[j]), wood, trim)
        else:
            verts = [(*p, z) for z in (-4.70, -2.55) for p in (start, ring[j], inner[i], inner[j])]
            builder.faces(verts, [(0, 1, 5, 4), (3, 2, 6, 7)], wood)


def build(plan, name):
    """Build the cupola in local metres from its surveyed spire tip."""
    builder = kit.Builder(name)
    wood = kit.mat("wood", "cole_cupola_red", kit.srgb("#783f3b"), rough=0.75)
    trim = kit.mat("wood", "cole_cupola_trim", kit.srgb("#693432"), rough=0.68)
    shadow = kit.mat("wood", "cole_cupola_shadow", kit.srgb("#522a2a"), rough=0.85)
    copper = kit.mat("metal", "cole_cupola_patina", kit.srgb("#528679"), rough=0.65, metal=0.24)
    bronze = kit.mat("metal", "cole_cupola_bell", kit.srgb("#65503b"), rough=0.63, metal=0.4)
    black = kit.mat("metal", "cole_cupola_hardware", kit.srgb("#363433"), rough=0.72, metal=0.25)

    # Shingled, slightly flared skirt. Each course has a small shadow lip and a sloped face.
    base, skirt_top = plan["base"] - plan["top"], -5.83
    courses = 24
    skirt = [(base, 2.13)]
    for i in range(1, courses + 1):
        t = i / courses
        z = base + (skirt_top - base) * t
        half = 2.13 - 0.24 * t
        skirt.extend(((z - 0.022, half), (z, half + 0.025)))
    _moulding(builder, skirt, wood)
    _moulding(builder, [(-5.85, 1.90), (-5.75, 2.02), (-5.64, 2.02), (-5.61, 1.91)], trim)
    _moulding(builder, [(-5.63, 1.89), (-5.58, 1.93)], copper)
    for x, y in _octagon(1.0):
        builder.beam((x * 2.14, y * 2.14, base), (x * 1.92, y * 1.92, -5.83), 0.06, 0.035, copper)

    # Parapet panels, copper cap and turned wooden finials.
    parapet = _octagon(1.84)
    _moulding(builder, [(-5.59, 1.84), (-4.73, 1.84)], wood)
    _moulding(builder, [(-4.76, 1.86), (-4.70, 1.89), (-4.67, 1.89)], copper)
    for i, (x, y) in enumerate(parapet):
        tx, ty = parapet[(i + 1) % len(parapet)]
        width = math.dist((x, y), (tx, ty))
        angle = math.degrees(math.atan2(ty - y, tx - x))
        for u in (0.1, 0.5, 0.9) if i % 2 == 0 else (0.35, 0.65):
            px = x + u * (tx - x) + (ty - y) * 0.026 / width
            py = y + u * (ty - y) - (tx - x) * 0.026 / width
            builder.box((px, py, -5.13), (0.11, 0.055, 0.77), trim, angle)
        builder.tube((x, y, -4.71), (x, y, -4.51), 0.072, trim)
        _ball(builder, x, y, -4.47, 0.13, wood)
        builder.tube((x, y, -4.39), (x, y, -4.16), 0.045, trim, radius1=0.019)
        _ball(builder, x, y, -4.15, 0.031, trim)

    _belfry(builder, wood, trim)
    _moulding(builder, [(-3.07, 1.43), (-3.02, 1.52), (-2.95, 1.52), (-2.91, 1.44)], trim)
    _moulding(builder, [(-2.58, 1.44), (-2.45, 1.72), (-2.35, 1.78), (-2.27, 1.78)], shadow)
    _moulding(builder, [(-2.30, 1.77), (-2.24, 1.68), (-2.20, 1.60)], trim)

    # Rounded copper roof with raised seams, four balls and a tapered mast.
    dome = [
        (-2.21, 1.37),
        (-2.00, 1.31),
        (-1.77, 1.14),
        (-1.56, 0.91),
        (-1.41, 0.62),
        (-1.33, 0.31),
        (-1.31, 0.17),
    ]
    _round(builder, (0, 0), dome, copper, sides=36)
    for i in range(12):
        angle = math.tau * i / 12
        seam = [((r + 0.013) * math.cos(angle), (r + 0.013) * math.sin(angle), z) for z, r in dome]
        for p, q in zip(seam, seam[1:], strict=False):
            builder.tube(p, q, 0.016, copper, sides=5, caps=False)
    for x, y in _octagon(1.05)[::2]:
        _ball(builder, x, y, -2.11, 0.138, copper)
    _round(
        builder,
        (0, 0),
        [
            (-1.34, 0.22),
            (-1.28, 0.27),
            (-1.16, 0.25),
            (-1.12, 0.15),
            (-0.93, 0.15),
            (-0.89, 0.23),
            (-0.81, 0.23),
            (-0.78, 0.13),
        ],
        copper,
        sides=16,
    )
    builder.tube((0, 0, -0.79), (0, 0, -0.049), 0.063, copper, radius1=0.017)
    _ball(builder, 0, 0, -0.049, 0.049, copper)

    # The bell hangs from a beam. The lower lip rolls back into the hollow mouth.
    builder.beam((-1.3, 0, -3.03), (1.3, 0, -3.03), 0.15, 0.14, shadow)
    builder.tube((0, 0, -3.07), (0, 0, -3.25), 0.055, black)
    bell = [
        (-4.20, 0.11),
        (-4.32, 0.38),
        (-4.34, 0.46),
        (-4.27, 0.48),
        (-4.14, 0.39),
        (-3.91, 0.30),
        (-3.59, 0.24),
        (-3.29, 0.15),
        (-3.25, 0.06),
    ]
    _round(builder, (0, 0), bell, bronze, sides=24)
    builder.tube((0, 0, -4.16), (0, 0, -4.41), 0.035, black)
    _ball(builder, 0, 0, -4.40, 0.068, bronze)

    # Two mounted horns on the north face, one turned toward the west side.
    for p, q in (
        ((0.85, 1.43, -4.32), (0.85, 1.82, -4.12)),
        ((-1.09, 1.42, -4.30), (-1.67, 1.50, -4.13)),
    ):
        builder.beam((p[0], p[1], -4.70), p, 0.09, 0.09, black)
        builder.tube(p, q, 0.061, black, sides=12, radius1=0.165, caps=False)
        builder.tube(q, p, 0.148, black, sides=12, radius1=0.045, caps=False)

    obj = builder.finish(recalc=False)
    obj.location = (*plan["at"], plan["top"])
    obj.rotation_euler.z = math.radians(plan["angle"])
    obj["tile"] = "colecupola"
    return [obj]
