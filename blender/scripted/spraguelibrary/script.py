"""The red script "Cafe Diem" on the canopy: flat letters with one even stroke, as channel letters
have. Drawn by eye after photographs of April 2009 and December 2019, in which it shines. Pure."""

import math

STEP = 0.006

# The strokes of the pen, where a capital is 1 high and a small letter 0.5. A stroke does not cross
# itself: its front becomes one face.
SCRIPT = [
    [(0.70, 0.78), (0.62, 0.96), (0.42, 0.98), (0.2, 0.78), (0.1, 0.42), (0.18, 0.12), (0.4, 0.02),
     (0.62, 0.1), (0.76, 0.24)],
    [(1.2, 0.44), (1.06, 0.51), (0.9, 0.4), (0.84, 0.18), (0.94, 0.03), (1.08, 0.1), (1.19, 0.32)],
    [(1.24, 0.52), (1.2, 0.2), (1.26, 0.04), (1.4, 0.1), (1.52, 0.26)],
    [(1.52, 0.26), (1.68, 0.56), (1.76, 0.86), (1.69, 1.0), (1.58, 0.86), (1.53, 0.5), (1.5, 0.1),
     (1.48, -0.24)],
    [(1.49, -0.08), (1.48, -0.28), (1.56, -0.35), (1.65, -0.14), (1.58, 0.06)],
    [(1.58, 0.06), (1.74, 0.07), (1.9, 0.16)],
    [(1.9, 0.16), (2.06, 0.26), (2.13, 0.4), (2.05, 0.51), (1.92, 0.42), (1.87, 0.22)],
    [(1.92, 0.42), (1.87, 0.22), (1.94, 0.05), (2.1, 0.03), (2.28, 0.16)],
    [(2.1, 0.66), (2.25, 0.84)],
    [(2.98, 0.9), (2.92, 0.5), (2.84, 0.08)],
    [(2.64, 0.72), (2.7, 0.92), (2.94, 1.0), (3.26, 0.92), (3.46, 0.62), (3.38, 0.26),
     (3.12, 0.05), (2.84, 0.03), (2.66, 0.1)],
    [(3.74, 0.5), (3.7, 0.18), (3.77, 0.04), (3.9, 0.1), (3.98, 0.18)],
    [(3.79, 0.68), (3.81, 0.77)],
    [(3.98, 0.18), (4.14, 0.27), (4.21, 0.4), (4.13, 0.51), (4.0, 0.42), (3.95, 0.22)],
    [(4.0, 0.42), (3.95, 0.22), (4.02, 0.05), (4.18, 0.03), (4.32, 0.14), (4.42, 0.32)],
    [(4.45, 0.51), (4.42, 0.02)],
    [(4.43, 0.16), (4.52, 0.4), (4.66, 0.51), (4.76, 0.4), (4.74, 0.02)],
    [(4.75, 0.16), (4.84, 0.4), (4.98, 0.51), (5.08, 0.4), (5.06, 0.14), (5.14, 0.03), (5.3, 0.12)],
]  # fmt: skip


def smooth(pts, steps=8):
    """A curve through the points (Catmull and Rom), in short straight runs."""
    ends = [[2 * a - b for a, b in zip(p, q, strict=True)] for p, q in (pts[:2], pts[:-3:-1])]
    p, out = [ends[0], *pts, ends[1]], []
    for four in zip(p, p[1:], p[2:], p[3:], strict=False):
        for t in (i / steps for i in range(steps)):
            at = []
            for a, b, c, d in zip(*four, strict=True):
                bend = (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t**3
                at.append((2 * b + (c - a) * t + bend) / 2)
            out.append(tuple(at))
    return [*out, tuple(pts[-1])]


def thin(pts, off):
    """Without the points within `off` of the line between those that stay (Douglas, Peucker)."""
    (ax, ay), (bx, by) = pts[0], pts[-1]
    way = math.hypot(bx - ax, by - ay)
    far = [abs((bx - ax) * (y - ay) - (by - ay) * (x - ax)) / way for x, y in pts]
    i = max(range(len(pts)), key=far.__getitem__)
    return [pts[0], pts[-1]] if far[i] <= off else thin(pts[: i + 1], off)[:-1] + thin(pts[i:], off)


def edges(pts, half):
    """The left and the right edge of a stroke `half` to each side of its line, its ends rounded."""

    def past(end, before):
        way = math.dist(end, before) / (0.6 * half)
        return tuple(a + (a - b) / way for a, b in zip(end, before, strict=True))

    line = [past(pts[0], pts[1]), *pts, past(pts[-1], pts[-2])]
    turns = [math.atan2(y - v, x - u) for (u, v), (x, y) in zip(line, line[1:], strict=False)]
    left, right = [], []
    for i, (x, y) in enumerate(line):
        a, b = turns[max(i - 1, 0)], turns[min(i, len(turns) - 1)]
        bend = math.remainder(b - a, 2 * math.pi) / 2
        wide = half * (0.5 if i in (0, len(line) - 1) else 1) / math.cos(bend)
        dx, dy = -math.sin(a + bend) * wide, math.cos(a + bend) * wide
        left.append((x + dx, y + dy))
        right.append((x - dx, y - dy))
    return left, right


def plates(line, place, pen, d):
    """The words as closed plates: (the front and back faces, the sides). `place(x, y)` gives a
    point's way along the wall and its height, `pen` is the width of a stroke, a capital being 1
    high, and `d` holds the back's and the front's way out of the wall. Strokes that cross stand a
    step apart, so that no two faces share a plane."""
    flat, sides = [], []
    for n, stroke in enumerate(SCRIPT):
        back, front = (out + STEP * (n % 4) for out in d)
        left, right = edges(thin(smooth(stroke), 0.015), pen / 2)
        for i in range(len(left) - 1):
            ring = [place(*p) for p in (right[i], right[i + 1], left[i + 1], left[i])]
            near, far = ([(*line.at(a, -out), z) for a, z in ring] for out in (front, back))
            flat += [near, far[::-1]]
            sides += [[near[1], near[0], far[0], far[1]], [near[3], near[2], far[2], far[3]]]
            if i == 0:
                sides.append([near[0], near[3], far[3], far[0]])
            if i == len(left) - 2:
                sides.append([near[2], near[1], far[1], far[2]])
    return flat, sides
