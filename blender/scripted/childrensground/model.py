"""What stands in the Children's Center's garden and no other builder makes: play towers with
slides, swings, small play houses, gazebos, white tents and the two sails. Plain solids of few flat
faces in the colours of the aerial photographs; their inner build is a guess (UNVERIFIED). The
shapes are pure geometry (tests/py/test_childrensground.py): every function returns solids as
(material, corners, faces), the faces wound anticlockwise from outside."""

import math

try:
    import kit
    import plants
except ImportError:  # outside Blender: the tests use the pure part
    kit = None

# material: (kind, name, colour, roughness, metal); all but the orange are the campus's own
PAINTS = {
    "dark red": ("metal", "partridge_dark_red", "#5c2a28", 0.55, 0.0),
    "white": ("paint", "goal_white", "#e6e6e2", 0.5, 0.0),
    "red": ("paint", "goal_rim", "#c0432a", 0.5, 0.0),
    "blue": ("paint", "phone_blue", "#0f4fc4", 0.5, 0.0),
    "orange": ("paint", "canopy_e8893f", "#e8893f", 0.8, 0.0),
    "steel": ("metal", "rail_b4b7ba", "#b4b7ba", 0.45, 0.5),
}


def placer(at, angle):
    """A point (u, v) of a thing's own frame, u toward `angle`, and a level, in the model."""
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    return lambda u, v, z: (at[0] + u * c - v * s, at[1] + u * s + v * c, z)


def box(place, u, v, z, paint):
    """An upright box between two values of u, of v and of the level."""
    corners = [(u[i], v[j]) for i, j in ((0, 0), (1, 0), (1, 1), (0, 1))]
    points = [place(a, b, h) for h in z for a, b in corners]
    sides = [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)]
    return paint, points, [(3, 2, 1, 0), (4, 5, 6, 7), *sides]


def bar(p, q, wide, paint):
    """A square bar from `p` to `q`, level or sloping (not upright)."""
    d = [b - a for a, b in zip(p, q, strict=True)]
    flat = math.hypot(d[0], d[1])
    s = (-d[1] / flat * wide / 2, d[0] / flat * wide / 2)
    points = []
    for x, y, z in (p, q):
        for k, up in ((1, -1), (-1, -1), (-1, 1), (1, 1)):
            points.append((x + k * s[0], y + k * s[1], z + up * wide / 2))
    sides = [(i, 4 + i, 4 + (i + 1) % 4, (i + 1) % 4) for i in range(4)]
    return paint, points, [(0, 1, 2, 3), (7, 6, 5, 4), *sides]


def pyramid(place, half, low, top, thick, paint):
    """A four-sided roof: its tip, its eaves and a flat underside `thick` below them."""
    ring = [(-half, -half), (half, -half), (half, half), (-half, half)]
    points = [place(u, v, low - thick) for u, v in ring] + [place(u, v, low) for u, v in ring]
    sides = [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)]
    slopes = [(4 + i, 4 + (i + 1) % 4, 8) for i in range(4)]
    return paint, [*points, place(0, 0, top)], [(3, 2, 1, 0), *sides, *slopes]


def gable(place, long, wide, low, top, hem, paint):
    """A tent's roof with its ridge along u: two slopes, both ends, and the hem that hangs down
    from its eaves, closed underneath at the hem's foot."""
    a, b = long / 2, wide / 2
    ring = [(-a, -b), (a, -b), (a, b), (-a, b)]
    points = [place(u, v, low - hem) for u, v in ring] + [place(u, v, low) for u, v in ring]
    points += [place(-a, 0, top), place(a, 0, top)]
    faces = [(3, 2, 1, 0), *[(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)]]
    return paint, points, [*faces, (4, 5, 9, 8), (6, 7, 8, 9), (5, 6, 9), (7, 4, 8)]


def chute(at, bearing, start, deck, ground, length, paint):
    """A slide from a deck's edge, `start` metres from the tower's middle, down to the ground: a
    slab with two sides, carried straight down and level at its foot."""
    place = placer(at, bearing)
    line = [(start, deck), (start + length - 0.5, ground + 0.3), (start + length, ground + 0.27)]
    across = [(-0.3, 0.22), (-0.3, -0.06), (0.3, -0.06), (0.3, 0.22), (0.24, 0.22), (0.24, 0.0)]
    across += [(-0.24, 0.0), (-0.24, 0.22)]
    points = [place(u, v, z + up) for u, z in line for v, up in across]
    n, faces = len(across), []
    for k in range(len(line) - 1):
        for i in range(n):
            j = (i + 1) % n
            faces.append((k * n + i, k * n + j, (k + 1) * n + j, (k + 1) * n + i))
    first = [(0, 1, 6, 7), (1, 2, 5, 6), (2, 3, 4, 5)]
    last = [tuple(16 + i for i in f[::-1]) for f in first]
    return paint, points, faces + [f[::-1] for f in first + last]


def tower(plan):
    """A deck on four posts under a roof with slides from its sides and panels between the posts."""
    at, z, half, deck = plan["at"], plan["z"], plan["side"] / 2, plan["z"] + plan["deck"]
    place, (eave, top) = placer(at, plan["angle"]), plan["roof"]
    out = [box(place, (-half, half), (-half, half), (deck - 0.1, deck), "blue")]
    for u in (-half, half):
        for v in (-half, half):
            a, b = (u - 0.05, u + 0.05), (v - 0.05, v + 0.05)
            out.append(box(place, a, b, (z - 0.2, z + eave + 0.02), "steel"))
    paint = plan.get("roof_colour", "blue")
    out.append(pyramid(place, half + 0.25, z + eave, z + top, 0.06, paint))
    # low panels on the two sides without a slide, between the posts
    for v in (-half, half):
        out.append(
            box(place, (0.05 - half, half - 0.05), (v - 0.02, v + 0.02), (deck, deck + 0.7), "red")
        )
    for bearing, length, colour in plan["slides"]:
        out.append(chute(at, bearing, half - 0.05, deck, z, length, colour))
    return out


def swings(x0, y0, x1, y1, z, height, count):
    """A bar on two pairs of legs, and `count` seats that hang from it on two ropes each."""
    long, turn = math.dist((x0, y0), (x1, y1)), math.degrees(math.atan2(y1 - y0, x1 - x0))
    place = placer((x0, y0), turn)
    top = z + height
    out = [bar(place(0, 0, top), place(long, 0, top), 0.09, "steel")]
    for u in (0.05, long - 0.05):
        for v in (-1.0, 1.0):
            out.append(bar(place(u, v, z - 0.1), place(u, v * 0.03, top), 0.07, "steel"))
    for i in range(count):
        u = long * (i + 0.5) / count
        seat = z + 0.45
        for s in (-0.22, 0.22):
            a, b = (u + s - 0.01, u + s + 0.01), (-0.01, 0.01)
            out.append(box(place, a, b, (seat, top - 0.04), "steel"))
        out.append(box(place, (u - 0.25, u + 0.25), (-0.09, 0.09), (seat - 0.03, seat), "blue"))
    return out


def house(x, y, z, angle, side, height, walls="white", cover="red"):
    """A small play house: its walls and its `cover`, a roof with its ridge along u."""
    place, half, wall = placer((x, y), angle), side / 2, z + height * 0.65
    roof = gable(place, side + 0.2, side + 0.3, wall, z + height, 0.06, cover)
    return [box(place, (-half, half), (-half, half), (z - 0.1, wall - 0.05), walls), roof]


def gazebo(x, y, z, angle, side, eave, top):
    """A four-sided roof on four posts."""
    place, half = placer((x, y), angle), side / 2
    out = [pyramid(place, half, z + eave, z + top, 0.12, "white")]
    for u in (0.3 - half, half - 0.3):
        for v in (0.3 - half, half - 0.3):
            a, b = (u - 0.07, u + 0.07), (v - 0.07, v + 0.07)
            out.append(box(place, a, b, (z - 0.2, z + eave - 0.1), "steel"))
    return out


def tent(x, y, z, angle, long, wide):
    """A white tent without sides: a roof 2.1 to 3 m up on six thin posts."""
    place = placer((x, y), angle)
    out = [gable(place, long, wide, z + 2.1, z + 3.0, 0.25, "white")]
    for u in (0.08 - long / 2, 0.0, long / 2 - 0.08):
        for v in (0.08 - wide / 2, wide / 2 - 0.08):
            a, b = (u - 0.03, u + 0.03), (v - 0.03, v + 0.03)
            out.append(box(place, a, b, (z - 0.1, z + 1.87), "steel"))
    return out


def sail(corners, z, low, top, colour):
    """A cloth between four posts: its middle stands up, its edges hang in between the posts."""
    cx, cy = (sum(p[k] for p in corners) / 4 for k in (0, 1))
    rim = []
    for (ax, ay), (bx, by) in zip(corners, corners[1:] + corners[:1], strict=True):
        mx, my = (ax + bx) / 2, (ay + by) / 2
        rim += [(ax, ay, z + low), (mx + (cx - mx) * 0.1, my + (cy - my) * 0.1, z + low + 0.08)]
    n, out = len(rim), []
    turn = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(rim, rim[1:] + rim[:1], strict=True))
    order = rim if turn > 0 else rim[::-1]
    over = [*order, (cx, cy, z + top)]
    points = over + [(x, y, h - 0.03) for x, y, h in over]
    faces = [(i, (i + 1) % n, n) for i in range(n)]
    under = [(n + 1 + (i + 1) % n, n + 1 + i, 2 * n + 1) for i in range(n)]
    hem = [(n + 1 + i, n + 1 + (i + 1) % n, (i + 1) % n, i) for i in range(n)]
    out.append((colour, points, [*faces, *under, *hem]))
    for x, y in corners:
        d = math.dist((x, y), (cx, cy))
        at = (x + (x - cx) / d * 0.12, y + (y - cy) / d * 0.12)
        out.append(
            box(placer(at, 0), (-0.06, 0.06), (-0.06, 0.06), (z - 0.2, z + low + 0.05), "steel")
        )
    return out


def band(line, half, high):
    """A low row of clipped plants along `line` ([x, y, foot], ...): a body narrower at its top."""
    points, n = [], len(line)
    for i, (x, y, z) in enumerate(line):
        a, b = line[max(i - 1, 0)], line[min(i + 1, n - 1)]
        d = math.dist(a[:2], b[:2])
        s = (-(b[1] - a[1]) / d, (b[0] - a[0]) / d)
        for k, up in ((-half, -0.1), (-half * 0.8, high), (half * 0.8, high), (half, -0.1)):
            points.append((x + k * s[0], y + k * s[1], z + up))
    faces = [
        (4 * i + k, 4 * i + 4 + k, 4 * i + 5 + k, 4 * i + 1 + k)
        for i in range(n - 1)
        for k in range(3)
    ]
    ends = [(0, 1, 2, 3), tuple(4 * n - 4 + k for k in (3, 2, 1, 0))]
    under = [(4 * i, 4 * i + 3, 4 * i + 7, 4 * i + 4) for i in range(n - 1)]
    return "plants", points, [*faces, *ends, *under]


def things(plan):
    """All solids of one plan part."""
    out = []
    if "tower" in plan:
        out += tower(plan["tower"])
    if "sail" in plan:
        out += sail(*(plan["sail"][k] for k in ("corners", "z", "low", "top", "colour")))
    out += [band(*row) for row in plan.get("bands", [])]
    for key, make in (("swings", swings), ("houses", house), ("gazebos", gazebo), ("tents", tent)):
        for row in plan.get(key, []):
            out += make(*row)
    return out


def build(plan, name):
    """One object with a slot for each colour."""
    b = kit.Builder(name)
    green = plants.HEDGE  # as in plants.hedge: the core of the campus's clipped hedges
    for paint, points, faces in things(plan):
        if paint == "plants":
            leaves = kit.mat("foliage", "hedge_core", tuple(0.6 * c for c in green), rough=1.0)
            b.faces(points, faces, leaves)
            continue
        kind, called, colour, rough, metal = PAINTS[paint]
        b.faces(points, faces, kit.mat(kind, called, kit.srgb(colour), rough, metal))
    return [b.finish(weld=0.0, recalc=False)]
