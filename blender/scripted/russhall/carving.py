"""Shapes for carved ornament: ribbons, scrolls, rosettes, leaves, shells and turned shafts. Pure.

Each shape is a closed solid of rings of (x, y, h) on a flat sheet, x to the right, y up and h out
of it, whose foot reaches `SUNK` into the ground. `laid` bends the sheet onto a wall: `at` gives the
place of (x, y, h). So the same scroll runs along a frieze or round an arch.
"""

import math

SUNK = -0.006  # m: how far a shape reaches into what it lies on


def laid(shapes, at):
    """The faces of the shapes, each point where `at` has it."""
    return [[at(*p) for p in ring] for shape in shapes for ring in shape]


def on(line, out=0.0, turn=lambda x, y: (x, y)):
    """The sheet on a wall, `out` from its face; `turn` moves its points first."""

    def at(x, y, h):
        a, z = turn(x, y)
        return (*line.at(a, -out - h), z)

    return at


def round_band(centre, radius):
    """For `turn`: x runs along an arch from its left foot over its crown, y out from `radius`."""

    def turn(x, y):
        t, r = math.pi - x / radius, radius + y
        return centre[0] + r * math.cos(t), centre[1] + r * math.sin(t)

    return turn


def _rightly(faces):
    """The faces of a closed solid turned so that they look out."""
    volume = 0.0
    for ring in faces:
        for p, q in zip(ring[1:], ring[2:], strict=False):
            (a, b, c), (d, e, f), (g, h, i) = ring[0], p, q
            volume += a * (e * i - f * h) - b * (d * i - f * g) + c * (d * h - e * g)
    return faces if volume > 0 else [ring[::-1] for ring in faces]


def ribbon(points, wide, high):
    """A band with a ridge along a path; `wide` and `high` are one number or one for each point."""
    n = len(points)
    wide, high = (v if isinstance(v, list) else [v] * n for v in (wide, high))
    rows = []
    for i, (x, y) in enumerate(points):
        (ax, ay), (bx, by) = points[max(i - 1, 0)], points[min(i + 1, n - 1)]
        long = math.hypot(bx - ax, by - ay)
        e = wide[i] / 2 / long
        dx, dy = (by - ay) * e, (ax - bx) * e
        rows.append([(x + dx, y + dy, SUNK), (x, y, high[i]), (x - dx, y - dy, SUNK)])
    faces = [
        [r[j], t[j], t[(j + 1) % 3], r[(j + 1) % 3]]
        for r, t in zip(rows, rows[1:], strict=False)
        for j in range(3)
    ]
    return _rightly([*faces, rows[0], rows[-1][::-1]])


def scroll(centre, radius, start, turns, wide, high, tail=()):
    """A ribbon that winds into a bud: from `radius` at the angle `start` (degrees) through `turns`,
    minus for clockwise. `tail` are points it comes from."""
    n = max(5, round(8 * abs(turns)))
    points = list(tail)
    for i in range(n + 1):
        t = math.radians(start + 360 * turns * i / n)
        r = radius * (1 - 0.72 * i / n)
        points.append((centre[0] + r * math.cos(t), centre[1] + r * math.sin(t)))
    m = len(points)
    body = [wide * (0.75 + 0.25 * i / m) for i in range(m - 2)]
    return ribbon(
        points, [wide * 0.4, *body, wide * 1.5], [high * 0.6, *[high] * (m - 2), high * 1.3]
    )


def leaf(foot, tip, wide, high):
    """A leaf from its foot to its tip with a ridge along it."""
    (x0, y0), (x1, y1) = foot, tip
    mx, my = x0 + 0.45 * (x1 - x0), y0 + 0.45 * (y1 - y0)
    e = wide / 2 / math.dist(foot, tip)
    dx, dy = (y1 - y0) * e, (x0 - x1) * e
    ring = [(x0, y0, SUNK), (mx + dx, my + dy, SUNK), (x1, y1, SUNK), (mx - dx, my - dy, SUNK)]
    top = (mx, my, high)
    return _rightly([ring[::-1], *([ring[k], ring[(k + 1) % 4], top] for k in range(4))])


def fan(foot, radius, first, last, count, wide, high):
    """Leaves that spread from a point: the ribs of a shell."""
    out = []
    for k in range(count):
        t = math.radians(first + (last - first) * k / (count - 1))
        tip = foot[0] + radius * math.cos(t), foot[1] + radius * math.sin(t)
        out.append(leaf(foot, tip, wide, high))
    return out


def dome(centre, rings, sides=12, petals=0.0):
    """A round boss: `rings` are [(radius, height), ...] from its rim in; `petals` is how much every
    other point of the rim is drawn in."""
    rows = []
    for k, (r, h) in enumerate(rings):
        row = []
        for i in range(sides):
            t, e = 2 * math.pi * i / sides, r * (1 - petals * (i % 2) * (k < 2))
            row.append((centre[0] + e * math.cos(t), centre[1] + e * math.sin(t), h))
        rows.append(row)
    sides_ = [
        [a[i - 1], a[i], b[i], b[i - 1]]
        for a, b in zip(rows, rows[1:], strict=False)
        for i in range(sides)
    ]
    return _rightly([*sides_, rows[0][::-1], rows[-1]])


def rosette(centre, radius, high):
    """An open flower: a round of eight folded petals about a cup with a button in it."""
    rows = []
    for r, ridge, fold in ((1.0, None, None), (0.95, 0.6, 0.32), (0.6, 0.95, 0.55),
                           (0.44, 0.45, 0.45), (0.26, 1.0, 1.0)):  # fmt: skip
        row = []
        for i in range(16):
            t = math.pi * i / 8
            e = radius * r * (0.95 if i % 2 and r > 0.5 else 1.0)
            h = SUNK if ridge is None else high * (fold if i % 2 else ridge)
            row.append((centre[0] + e * math.cos(t), centre[1] + e * math.sin(t), h))
        rows.append(row)
    sides = [
        [a[i - 1], a[i], b[i], b[i - 1]]
        for a, b in zip(rows, rows[1:], strict=False)
        for i in range(16)
    ]
    return _rightly([*sides, rows[0][::-1], rows[-1]])


def vase(foot, tall, wide, high):
    """An urn in relief with two scrolls for its handles."""
    x, y = foot
    shape = [(0.0, 0.9), (0.08, 0.75), (0.2, 0.2), (0.42, 0.35), (0.6, 0.95), (0.72, 1.0),
             (0.8, 0.5),
             (0.88, 0.95), (1.0, 1.0)]  # fmt: skip
    body = ribbon(
        [(x, y + tall * t) for t, _ in shape],
        [wide * 0.62 * w for _, w in shape],
        [high * (0.6 + 0.4 * w) for _, w in shape],
    )
    out = [body]
    for e in (-1, 1):
        middle = (x + e * wide * 0.36, y + tall * 0.42)
        out.append(scroll(middle, wide * 0.15, 90, -0.9 * e, 0.09 * wide, high * 0.7))
        out.append(leaf((x + e * wide * 0.3, y + tall * 0.72),
                        (x + e * wide * 0.5, y + tall * 0.98),
                        0.12 * wide, high * 0.6))  # fmt: skip
    return out


def vine(length, wide, period, high, first=1):
    """A running scroll along a band of the given length whose middle is y 0: a wave with a bud
    wound into each half of it and a leaf in each gap."""
    n = max(1, round(length / period))
    step, out, r = length / n, [], 0.36 * wide
    for k in range(n):
        e = first * (1 if k % 2 == 0 else -1)
        x = (k + 0.5) * step
        tail = [(x - 0.62 * step, e * 0.42 * wide), (x - 0.34 * step, e * 0.1 * wide)]
        out.append(scroll((x, 0.06 * e * wide), r, 180, 1.15 * e, 0.2 * wide, high, tail))
        out.append(leaf((x + 0.3 * step, -e * 0.1 * wide), (x + 0.52 * step, -e * 0.46 * wide),
                        0.22 * wide, high * 0.8))  # fmt: skip
        out.append(leaf((x + 0.1 * step, e * 0.3 * wide), (x + 0.42 * step, e * 0.48 * wide),
                        0.2 * wide, high * 0.8))  # fmt: skip
    return out


def lathe(at, profile, sides=16, flat=1.0):
    """A turned shaft; `profile` is [(radius, z, flute), ...] going up. Every other point stands in
    by `flute`, which makes the flutes of a foot and the lobes of a belly; `flat` is how deep the
    round is for its width. Gives what is round, and what has edges: the fluted lengths and both
    ends."""
    turn = [2 * math.pi * (i + 0.5) / sides for i in range(sides)]
    rows = [
        [
            (
                at[0] + (r - f * (i % 2)) * math.cos(t),
                at[1] + flat * (r - f * (i % 2)) * math.sin(t),
                z,
            )
            for i, t in enumerate(turn)
        ]
        for r, z, f in ((*p, 0.0)[:3] for p in profile)
    ]
    smooth, sharp = [], []
    for low, high, a, b in zip(profile, profile[1:], rows, rows[1:], strict=False):
        fluted = len(low) + len(high) > 4
        (sharp if fluted else smooth).extend([a[i - 1], a[i], b[i], b[i - 1]] for i in range(sides))
    return smooth, [*sharp, rows[0][::-1], rows[-1]]
