"""Round, bent and leaning pieces of furniture for `fitout.py` and its modules: closed shapes
through a row of outlines, in the frame of a set (`f`: s to the right, d ahead, z up). Pure, tested.

A piece is what `Frame.box` returns, (part, kind, colour, ring, z0, z1), with its mesh as a seventh:
(points, round faces, flat faces). The ring and the heights are those of the box round it, which the
indoor walking graph reads."""

import math


def _volume(points, faces):
    """Six times what the faces hold: below 0 when they look inside."""
    total = 0.0
    for face in faces:
        (ax, ay, az) = points[face[0]]
        for i, j in zip(face[1:], face[2:], strict=False):
            (bx, by, bz), (cx, cy, cz) = points[i], points[j]
            total += ax * (by * cz - bz * cy) - ay * (bx * cz - bz * cx) + az * (bx * cy - by * cx)
    return total


def loft(f, loops, part, kind, colour, smooth=True):
    """A closed shape through `loops`, outlines of the same number of points (s, d, z), with a flat
    face on the first and on the last. Its sides are shaded round unless `smooth` is off."""
    n, points = len(loops[0]), [p for loop in loops for p in loop]
    sides = [
        (k + i, k + (i + 1) % n, k + n + (i + 1) % n, k + n + i)
        for k in range(0, n * (len(loops) - 1), n)
        for i in range(n)
    ]
    ends = [tuple(range(n - 1, -1, -1)), tuple(range(len(points) - n, len(points)))]
    if _volume(points, sides + ends) < 0:
        sides, ends = ([face[::-1] for face in faces] for faces in (sides, ends))
    (s0, s1), (d0, d1), (z0, z1) = ((min(v), max(v)) for v in zip(*points, strict=True))
    there = [(*f.xy(s, d), f.z + z) for s, d, z in points]
    mesh = (there, sides, ends) if smooth else (there, [], sides + ends)
    ring = f.ring([(s0, d0), (s1, d0), (s1, d1), (s0, d1)])
    return (part, kind, colour, ring, f.z + z0, f.z + z1, mesh)


def hoop(f, loops, part, kind, colour):
    """A closed band: as `loft`, but its last outline joins the first and it has no ends."""
    n, points = len(loops[0]), [p for loop in loops for p in loop]
    m = len(points)
    faces = [
        (k + i, k + (i + 1) % n, (k + n) % m + (i + 1) % n, (k + n) % m + i)
        for k in range(0, m, n)
        for i in range(n)
    ]
    if _volume(points, faces) < 0:
        faces = [face[::-1] for face in faces]
    (s0, s1), (d0, d1), (z0, z1) = ((min(v), max(v)) for v in zip(*points, strict=True))
    ring = f.ring([(s0, d0), (s1, d0), (s1, d1), (s0, d1)])
    there = [(*f.xy(s, d), f.z + z) for s, d, z in points]
    return (part, kind, colour, ring, f.z + z0, f.z + z1, (there, faces, []))


def corners(s0, s1, d0, d1, r, n=2):
    """An outline [(s, d)] of a rectangle with round corners of radius `r`, each in `n` steps."""
    return [
        (s + r * math.cos(a), d + r * math.sin(a))
        for s, d, start in (
            (s1 - r, d1 - r, 0),
            (s0 + r, d1 - r, 90),
            (s0 + r, d0 + r, 180),
            (s1 - r, d0 + r, 270),
        )
        for a in (math.radians(start + 90 * k / n) for k in range(n + 1))
    ]


def slab(f, s0, s1, d0, d1, z0, z1, part, kind, colour, r=0.02, edge=0.004):
    """A board that lies flat, with round corners and a small chamfer round its top and its foot."""
    outer = corners(s0, s1, d0, d1, r)
    inner = corners(s0 + edge, s1 - edge, d0 + edge, d1 - edge, max(r - edge, 0.001))
    loops = [(inner, z0), (outer, z0 + edge), (outer, z1 - edge), (inner, z1)]
    return loft(f, [[(*p, z) for p in ring] for ring, z in loops], part, kind, colour, False)


def board(f, s0, s1, d0, d1, z0, z1, part, kind, colour, r=0.02, edge=0.004):
    """A board that stands and looks ahead: round corners at its four ends, a chamfer round its
    front."""
    outer = corners(s0, s1, z0, z1, r)
    inner = corners(s0 + edge, s1 - edge, z0 + edge, z1 - edge, max(r - edge, 0.001))
    loops = [(outer, d0), (outer, d1 - edge), (inner, d1)]
    return loft(f, [[(s, d, z) for s, z in ring] for ring, d in loops], part, kind, colour, False)


def turned(f, at, profile, part, kind, colour, axis="z", n=10):
    """A round body: `profile` [(along, radius)] about the line through `at` along `axis`."""
    loops = []
    for along, r in profile:
        ring = [(r * math.cos(a), r * math.sin(a)) for a in (2 * math.pi * k / n for k in range(n))]
        put = {"z": lambda u, v, w: (u, v, w), "s": lambda u, v, w: (w, u, v)}.get(
            axis, lambda u, v, w: (v, w, u)
        )
        loops.append(
            [tuple(a + b for a, b in zip(at, put(u, v, along), strict=True)) for u, v in ring]
        )
    return loft(f, loops, part, kind, colour)


def pipe(f, path, r, part, kind, colour, n=6):
    """A round bar along `path` [(s, d, z)], bent at each of its points."""
    ways = []
    for i in range(len(path)):
        before, after = path[max(i - 1, 0)], path[min(i + 1, len(path) - 1)]
        way = [b - a for a, b in zip(before, after, strict=True)]
        ways.append([v / math.hypot(*way) for v in way])
    # the axis that the path follows least: one for all its points, so that the bar does not twist
    least = min(range(3), key=lambda j: max(abs(way[j]) for way in ways))
    side, loops = [float(j == least) for j in range(3)], []
    for p, (x, y, z) in zip(path, ways, strict=True):
        u = (y * side[2] - z * side[1], z * side[0] - x * side[2], x * side[1] - y * side[0])
        size = math.hypot(*u)
        u = tuple(v / size for v in u)
        w = (y * u[2] - z * u[1], z * u[0] - x * u[2], x * u[1] - y * u[0])
        turn = [2 * math.pi * k / n for k in range(n)]
        loops.append(
            [
                tuple(p[j] + r * (math.cos(a) * u[j] + math.sin(a) * w[j]) for j in range(3))
                for a in turn
            ]
        )
    return loft(f, loops, part, kind, colour)
