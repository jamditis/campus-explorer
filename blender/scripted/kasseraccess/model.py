"""Alexander Kasser Theater's plaza stair rails and two-run ramp."""

import math

import kit

# Distances in the theater's LiDAR frame, with s pointing toward the plaza and u along the stair.
FRAME = kit.placer((-250.1, -46.7, 0.0), math.degrees(math.atan2(-12.8, 50.5)))
TURN, CHANGE, TOP_RUN, LANDING = 61.55, 63.55, 71.20, 73.12
FOOT = 76.35
LOW, MID, HIGH = 130.27, 131.20, 131.80
OUTSIDE, DIVIDER, INSIDE = (1.95, 2.25), (4.12, 4.47), (6.03, 6.31)


def _strip(builder, start, end, sides, lower, upper, material):
    """A solid strip between two cross sections. Each section has its own lower and upper levels."""
    corners = ((start, sides[0]), (end, sides[0]), (end, sides[1]), (start, sides[1]))
    vertices = [
        FRAME(s, u, z)
        for pair in (lower, upper)
        for (s, u), z in zip(corners, (pair[0], pair[1], pair[1], pair[0]), strict=True)
    ]
    builder.faces(
        vertices,
        [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)],
        material,
    )


def _slab(builder, a, b, sides, levels, material):
    _strip(builder, a, b, sides, tuple(z - 0.21 for z in levels), levels, material)


def _parapet(builder, a, b, sides, levels, materials):
    body, cap = materials
    below = (128.96, 128.96)
    underside = tuple(z - 0.09 for z in levels)
    _strip(builder, a, b, sides, below, underside, body)
    _strip(builder, a, b, (sides[0] - 0.034, sides[1] + 0.034), underside, levels, cap)


def _pipe_path(builder, points, red):
    for a, b in zip(points, points[1:], strict=False):
        builder.tube(FRAME(*a), FRAME(*b), 0.022, red)


def _stair_rail(builder, bottom, top, red):
    """Stair pipe with guarded returns and posts on the approach, flight and landing."""
    bs, bu, bz = bottom
    ts, tu, tz = top
    run = math.hypot(ts - bs, tu - bu)
    ds, du = (ts - bs) / run, (tu - bu) / run

    def at(run_length, level):
        return bs + ds * run_length, bu + du * run_length, level

    height = 0.88
    # The returns bend below the grip and lead back to the end posts.
    for end, sign, level in ((0.0, -1, bz), (run, 1, tz)):
        post = end + sign * 0.18
        _pipe_path(
            builder,
            [
                at(end, level + height),
                at(end + sign * 0.34, level + height),
                at(end + sign * 0.42, level + height - 0.06),
                at(end + sign * 0.42, level + height - 0.25),
                at(end + sign * 0.35, level + height - 0.31),
                at(post, level + height - 0.31),
            ],
            red,
        )
        _pipe_path(builder, [at(post, level - 0.06), at(post, level + height)], red)
    _pipe_path(builder, [at(0.0, bz + height), at(run, tz + height)], red)
    for frac in (0.33, 0.67):
        z = bz + frac * (tz - bz)
        _pipe_path(builder, [at(run * frac, z - 0.18), at(run * frac, z + height)], red)


def _ramp_rail(builder, start, end, u, start_z, end_z, red, wall_u=None):
    """Continuous grip, supported by the wall or by posts beside the low divider."""
    z0, z1 = start_z + 0.86, end_z + 0.86
    _pipe_path(
        builder,
        [
            (start, u, z0 - 0.20),
            (start + 0.08, u, z0),
            (end - 0.08, u, z1),
            (end, u, z1 - 0.20),
        ],
        red,
    )
    for frac in (0.0, 0.24, 0.5, 0.76, 1.0):
        s = start + frac * (end - start)
        z = z0 + frac * (z1 - z0) - (0.20 if frac in (0.0, 1.0) else 0.0)
        foot = (s, u, start_z + frac * (end_z - start_z) - 0.025)
        if wall_u is not None:
            foot = (s, wall_u, z - 0.07)
        _pipe_path(builder, [foot, (s, u, z)], red)


def _diagonal_guard(builder, start, end, za, zb, red):
    """Divide the catwalk guard into framed bays with parallel diagonal square bars."""
    length = math.dist(start, end)
    count = math.ceil(length / 1.6)
    bay = length / count

    def point(s, height):
        t = s / length
        return FRAME(
            start[0] + t * (end[0] - start[0]),
            start[1] + t * (end[1] - start[1]),
            za + t * (zb - za) + height,
        )

    for h, size in ((0.08, 0.035), (0.95, 0.048)):
        builder.beam(point(0, h), point(length, h), size, size, red)
    for i in range(count + 1):
        s = i * bay
        builder.beam(point(s, -0.025), point(s, 0.97), 0.047, 0.047, red)
    for i in range(count):
        left = i * bay + 0.023
        right = (i + 1) * bay - 0.023
        # Intersect each parallel bar with the inside of the frame, including the half bars at ends.
        for j in range(-3, math.ceil((right - left) / 0.11)):
            base = left + j * 0.11
            lo, hi = max(left, base), min(right, base + 0.43)
            if hi > lo:
                h0 = 0.09 + (lo - base) / 0.43 * 0.85
                h1 = 0.09 + (hi - base) / 0.43 * 0.85
                builder.beam(point(lo, h0), point(hi, h1), 0.016, 0.016, red)


def build(plan, name):
    concrete = kit.mat("concrete", "kasser_approach", kit.srgb("#b9b7ae"), 0.92)
    white = kit.mat("plaster", "kasser_parapet", kit.srgb("#d9d6ca"), 0.91)
    coping = kit.mat("stone", "kasser_coping", kit.srgb("#dad7ce"), 0.87)
    red = kit.mat("metal", "kasser_maroon", kit.srgb("#713b36"), 0.58, metal=0.27)
    ramp = kit.Builder(name.removesuffix("_UNVERIFIED") + "_ramp_UNVERIFIED")
    wall = kit.Builder(name.removesuffix("_UNVERIFIED") + "_parapets_UNVERIFIED")
    rails = kit.Builder(name.removesuffix("_UNVERIFIED") + "_rails_UNVERIFIED")

    low_lane = OUTSIDE[1], DIVIDER[0]
    high_lane = DIVIDER[1], INSIDE[0]
    _slab(ramp, TURN, CHANGE, (low_lane[0], high_lane[1]), (MID, MID), concrete)
    _slab(ramp, CHANGE, FOOT, low_lane, (MID, LOW), concrete)
    _slab(ramp, CHANGE, TOP_RUN, high_lane, (MID, HIGH), concrete)
    _slab(ramp, TOP_RUN, LANDING, high_lane, (HIGH, HIGH), concrete)
    # The turn is open across both lanes. The return lands alongside the retained top of the stair.
    _parapet(wall, TURN, FOOT, OUTSIDE, (132.00, 131.55), (white, coping))
    _parapet(wall, CHANGE, TOP_RUN, DIVIDER, (131.30, HIGH + 0.06), (white, coping))
    _parapet(wall, TOP_RUN, LANDING, DIVIDER, (HIGH + 0.06, HIGH + 0.06), (white, coping))
    _parapet(wall, LANDING, FOOT, DIVIDER, (HIGH + 0.06, 131.54), (white, coping))
    _parapet(wall, TURN, TOP_RUN, INSIDE, (131.94, 131.94), (white, coping))
    _parapet(wall, TURN - 0.27, TURN, (OUTSIDE[0], INSIDE[1]), (132.00, 132.00), (white, coping))
    # The rail on the dividing wall follows the upper deck while the lower lane's grip is inboard.
    divider_u = DIVIDER[1] - 0.08
    _diagonal_guard(rails, (CHANGE, divider_u), (TOP_RUN, divider_u), 131.30, HIGH + 0.06, red)
    _diagonal_guard(
        rails, (TOP_RUN, divider_u), (LANDING, divider_u), HIGH + 0.06, HIGH + 0.06, red
    )
    inside_u = INSIDE[0] + 0.14
    _diagonal_guard(rails, (TURN + 0.05, inside_u), (TOP_RUN, inside_u), 131.94, 131.94, red)
    # Guard the landing's drop to the plaza, leaving its north side open to the loggia.
    _diagonal_guard(
        rails, (LANDING - 0.04, divider_u), (LANDING - 0.04, INSIDE[0]), HIGH, HIGH, red
    )
    _ramp_rail(rails, CHANGE + 0.12, FOOT - 0.18, OUTSIDE[1] + 0.08, MID, LOW, red, OUTSIDE[1])
    _ramp_rail(rails, CHANGE + 0.12, FOOT - 0.18, DIVIDER[0] - 0.08, MID, LOW, red)
    for bottom, top in plan["stair_rails"]:
        _stair_rail(rails, bottom, top, red)
    objects = [builder.finish() for builder in (ramp, wall, rails)]
    for obj in objects:
        obj["tile"] = "kasseraccess"
    return objects
