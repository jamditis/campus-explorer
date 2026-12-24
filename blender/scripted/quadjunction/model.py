"""Things of the junction north of University Hall that no other builder makes: the steel pole of
the power line on the bank north of it, the plastic road blocks in the mouth of Quad Road, the
barrier across the road in the west and the mast with a solar panel beside the road to the diner.
The shapes are pure geometry (tests/py/test_quadjunction.py); the `build_` functions write them."""

import math

try:
    import kit
except ImportError:  # outside Blender: the tests use the pure part
    kit = None


def pole(plan):
    """The rods of a tapered steel pole with cross arms: [(from, to, radius, radius at the end)].
    `at` is its foot [x, y, z], `top` its height above the sea, `thick` the radius at the foot and
    at the top. Every arm of `arms` is [z, south end, north end]: a pair of rods that taper from the
    pole to the ends (y), or one rod where an end is None."""
    x, y, z = plan["at"]
    r0, r1 = plan["thick"]
    out = [((x, y, z), (x, y, plan["top"]), r0, r1)]
    for high, south, north in plan["arms"]:
        for end in (south, north):
            if end is not None:
                out.append(((x, y, high - 0.25), (x, end, high + 0.1), 0.17, 0.07))
    return out


def strings(plan, long=1.9):
    """The insulator strings that hang from the arm ends: [(top, bottom)]."""
    x, y, _z = plan["at"]
    out = []
    for high, south, north in plan["arms"]:
        for end in (south, north):
            if end is not None:
                at = end + math.copysign(0.15, y - end)
                out.append(((x, at, high + 0.05), (x, at, high + 0.05 - long)))
    return out


def block(length=1.7, wide=0.5, high=0.95):
    """One road block of moulded plastic, along x with its foot at 0: a wide foot, sloped sides, a
    narrow top, closed. Points and faces, wound outward."""
    half = [(wide / 2, 0.0), (wide / 2, 0.18), (0.13, 0.5), (0.09, high)]
    ring = half + [(-v, z) for v, z in reversed(half)]
    n = len(ring)
    verts = [(s * length / 2, v, z) for s in (-1, 1) for v, z in ring]
    faces = [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
    faces += [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    return verts, faces


def barrier(plan):
    """The members of a road barrier with one arm from each of its two `posts` [x, y, ground] toward
    the other: [(from, to, width)]. The arms are `arms` metres long, their middle `high` over the
    ground; what they leave between them stays open."""
    a, b = plan["posts"]
    long = math.dist(a[:2], b[:2])
    out = [((x, y, z - 0.3), (x, y, z + plan["high"] + 0.25), 0.2) for x, y, z in (a, b)]
    for (p, q), arm in zip(((a, b), (b, a)), plan["arms"], strict=True):
        tip = [p[k] + (q[k] - p[k]) * arm / long for k in range(3)]
        up = plan["high"]
        out.append(((p[0], p[1], p[2] + up), (tip[0], tip[1], tip[2] + up), 0.09))
    return out


def panel(plan):
    """The four corners of a solar panel, anticlockwise from above: `at` its middle [x, y, over the
    ground], `size` along and down its slope, the long side along `turn`, falling `tilt` degrees to
    the right of it."""
    x, y, z = plan["at"]
    c, s = math.cos(math.radians(plan["turn"])), math.sin(math.radians(plan["turn"]))
    flat, fall = math.cos(math.radians(plan["tilt"])), math.sin(math.radians(plan["tilt"]))
    u, v = plan["size"][0] / 2, plan["size"][1] / 2
    return [
        (x + a * u * c + d * v * flat * s, y + a * u * s - d * v * flat * c, z - d * v * fall)
        for a, d in ((-1, 1), (1, 1), (1, -1), (-1, -1))
    ]


def build_pole(plan, name):
    steel = kit.mat("metal", "galvanised", kit.srgb(plan.get("colour", "#a9adae")), 0.45, 0.6)
    dark = kit.mat("plastic", "insulator_grey", kit.srgb("#6f6a66"), 0.5)
    grey = kit.mat("concrete", "wall_b5b2a9", kit.srgb("#b5b2a9"), rough=0.85)
    b = kit.Builder(name)
    for i, (p, q, r0, r1) in enumerate(pole(plan)):
        b.tube(p, q, r0, steel, sides=8 if i else 12, radius1=r1)
    for p, q in strings(plan):
        b.tube(p, q, 0.07, dark, sides=6)
    x, y, z = plan["at"]
    wide, up = plan["base"]
    b.tube((x, y, z - 0.6), (x, y, z + up), wide / 2, grey, sides=16)
    return [b.finish(weld=0.0)]


def build_blocks(plan, name):
    b = kit.Builder(name)
    for x, y, z, turn, colour in plan["at"]:
        m = kit.mat("plastic", f"road_block_{colour[1:]}", kit.srgb(colour), 0.5)
        place = kit.placer((x, y, z), turn)
        verts, faces = block(plan.get("length", 1.7))
        b.faces([place(*v) for v in verts], faces, m)
    return [b.finish(weld=0.0)]


def build_barrier(plan, name):
    white = kit.mat("metal", "barrier_white", kit.srgb("#e6e6e1"), 0.45, 0.2)
    b = kit.Builder(name)
    for p, q, wide in barrier(plan):
        b.beam(p, q, wide, wide, white)
    return [b.finish(weld=0.0)]


def build_mast(plan, name):
    steel = kit.mat("metal", "galvanised", kit.srgb("#a9adae"), 0.45, 0.6)
    dark = kit.mat("metal", "solar_panel", kit.srgb("#2c3a4d"), 0.3, 0.2)
    lens = kit.mat("glass", "lamp_lens", kit.srgb("#d8dcdf"), rough=0.15)
    b, (x, y, z), top = kit.Builder(name), plan["at"], plan["top"]
    b.tube((x, y, z - 0.3), (x, y, z + top), 0.09, steel, sides=10, radius1=0.05)
    face = [(px, py, z + pz) for px, py, pz in panel(plan["panel"])]
    under = [(px, py, pz - 0.05) for px, py, pz in face]
    sides = [(i, i + 4, (i + 1) % 4 + 4, (i + 1) % 4) for i in range(4)]
    b.faces(face + under, [(0, 1, 2, 3)], dark)
    b.faces(face + under, [(7, 6, 5, 4), *sides], steel)
    mx, my, mz = (sum(p[k] for p in under) / 4 for k in range(3))
    b.tube((x, y, mz - 0.45), (mx, my, mz + 0.02), 0.035, steel)
    b.tube((x, y, mz + 0.1), (mx, my, mz + 0.02), 0.035, steel)
    place, half = kit.placer((x, y, z + top), plan["panel"]["turn"]), plan["head"] / 2
    b.beam(place(-half, 0, -0.06), place(half, 0, -0.06), 0.05, 0.05, steel)
    for s in (-1, 1):
        ends = place(s * (half - 0.6), 0, -0.1), place(s * half, 0, -0.1)
        b.beam(*ends, 0.24, 0.07, steel)
        low = place(s * (half - 0.55), 0, -0.145), place(s * (half - 0.05), 0, -0.145)
        b.beam(*low, 0.18, 0.02, lens)
    return [b.finish(weld=0.0)]
