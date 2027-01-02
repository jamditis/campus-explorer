"""Signs and boxes at the curb: road signs, parking meters, the mail box, a news box, the signal
cabinet, and the iron covers in the road.

A sign's face is a plate with marks (letters, arrows, borders) made of convex polygons in the y-z
plane, as its reader sees them: y to the right, z up. Near by each mark is drawn 3 mm before the
plate; a small one becomes a block of its mean colour at lod 1, and at lod 2 the blocks and the
field are one flat patchwork with nothing laid over it, so that far signs do not flicker.
"""

import math

import numpy as np
from shape import prop, shade

INCH = 0.0254
FOOT = 2.1  # the foot of a sign over a walk: MUTCD 2A, 7 ft
ZINC, ZINC_DARK, REAR = "#8f9495", "#3b3e3f", "#a3a7a8"
WHITE, BLACK, RED, GREEN = "#e6e5df", "#1d1d1f", "#b01f29", "#0c6844"
BROWN, INK = "#8f493d", "#232527"
SMALL, SIGN = (900, 220, 40), (1400, 300, 40)
POST = (-0.05, -0.05, 0.05, 0.05)


# ---- colours and flat polygons ----
def mix(a, b, k):
    """The colour of a face that is `k` parts of `b` and the rest `a`: mixed as the screen mixes the
    samples of a pixel, on the sRGB values."""
    u, v = (np.array([int(c[i : i + 2], 16) for i in (1, 3, 5)]) for c in (a, b))
    return "#" + "".join(f"{round(float(c)):02x}" for c in u * (1 - k) + v * k)


def area(o):
    """The area of a polygon, more than 0 when it runs anticlockwise."""
    ends = zip(o, [*o[1:], *o[:1]], strict=True)
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in ends) / 2


def rect(y0, z0, y1, z1):
    return [(y0, z0), (y1, z0), (y1, z1), (y0, z1)]


def bounds(polys):
    p = np.array([q for o in polys for q in o])
    return *p.min(0), *p.max(0)


def ring(r, n, y=0.0, z=0.0, turn=0.0):
    a = [turn + 2 * math.pi * i / n for i in range(n)]
    return [(y + r * math.cos(t), z + r * math.sin(t)) for t in a]


def bend(path, steps, closed=False):
    """A path whose corners (y, z, radius) are rounded in `steps` pieces; 0 leaves them sharp."""
    out, n = [], len(path)
    for i, p in enumerate(path):
        r = (p[2] if len(p) > 2 else 0) * (0.6 if steps == 1 else 1)  # one cut alone: a smaller one
        if not r or not steps or (not closed and i in (0, n - 1)):
            out.append(tuple(p[:2]))
            continue
        c, a, b = (np.array(path[j % n][:2], float) for j in (i, i - 1, i + 1))
        u, v = a - c, b - c
        lu, lv = np.linalg.norm(u), np.linalg.norm(v)
        u, v = u / lu, v / lv
        half = math.acos(np.clip(u @ v, -1, 1)) / 2
        cut = min(r / math.tan(half), lu * 0.499, lv * 0.499)
        mid = c + (u + v) / np.linalg.norm(u + v) * cut / math.cos(half)
        s, e = c + u * cut - mid, c + v * cut - mid
        way = math.atan2(s[0] * e[1] - s[1] * e[0], s @ e)
        for k in range(steps + 1):
            t = way * k / steps
            co, si = math.cos(t), math.sin(t)
            out.append((mid[0] + s[0] * co - s[1] * si, mid[1] + s[0] * si + s[1] * co))
    return out


def ribbon(path, wide, closed=False):
    """Quads along a path, `wide` across, mitred at its corners so that none lies on another."""
    p, n = np.array(path, float), len(path)
    left, right = [], []
    for i in range(n):
        ways = []
        if closed or i:
            ways.append(p[i] - p[i - 1])
        if closed or i < n - 1:
            ways.append(p[(i + 1) % n] - p[i])
        ways = [w / np.linalg.norm(w) for w in ways]
        m = sum(ways) / np.linalg.norm(sum(ways))
        off = np.array([-m[1], m[0]]) * wide / 2 / max(0.4, m @ ways[0])
        left.append(tuple(p[i] + off))
        right.append(tuple(p[i] - off))
    return [
        [right[i], right[(i + 1) % n], left[(i + 1) % n], left[i]]
        for i in range(n if closed else n - 1)
    ]


# ---- letters ----
WIDTH = {"I": 0, "1": 0.3, "M": 0.6, "W": 0.68, "A": 0.58, "Y": 0.56, "E": 0.43, "L": 0.42,
         "T": 0.46, " ": 0.24, "-": 0.3, "J": 0.44, "F": 0.42, "Q": 0.54}  # fmt: skip


def glyph(c, w, t, steps):
    """A capital or a digit, 1 high and `w` wide with strokes `t` thick, near to the road letters
    of the Standard Highway Signs book: convex polygons that do not overlap."""
    a, r, m = t / 2, w / 2, w / 2
    d = t * 1.12  # a slanting stroke, measured along the level
    stem = rect(0, 0, t, 1)

    def run(*pts):
        return ribbon(bend(pts, steps), t)

    def pair(o):
        return [o, [(w - y, z) for y, z in o]]

    if c == "I":
        return [stem]
    if c == "-":
        return [rect(0, 0.45, w, 0.45 + t)]
    if c in "O0Q":
        o = [(a, a, r), (w - a, a, r), (w - a, 1 - a, r), (a, 1 - a, r)]
        o = ribbon(bend(o, steps, True), t, True)
        return [*o, [(m, 0.26), (w - d, 0), (w, 0), (m + d, 0.26)]] if c == "Q" else o
    if c == "C":
        return run((w - a, 0.72), (w - a, 1 - a, r), (a, 1 - a, r), (a, a, r), (w - a, a, r),
                   (w - a, 0.28))  # fmt: skip
    if c == "J":
        return run((w - a, 1), (w - a, a, r), (a, a, r), (a, 0.3))
    if c == "F":
        return [stem, rect(t, 0.5 - a, w * 0.92, 0.5 + a), rect(t, 1 - t, w, 1)]
    if c == "X":
        return [[(0, 0), (d, 0), (w, 1), (w - d, 1)], [(w - d, 0), (w, 0), (d, 1), (0, 1)]]
    if c == "Z":
        return [
            rect(0, 0, w, t),
            rect(0, 1 - t, w, 1),
            [(0, t), (d, t), (w, 1 - t), (w - d, 1 - t)],
        ]
    if c == "7":
        return [rect(0, 1 - t, w, 1), [(w * 0.2, 0), (w * 0.2 + d, 0), (w, 1 - t), (w - d, 1 - t)]]
    if c == "4":
        return [rect(w - 1.9 * t, 0, w - 0.9 * t, 1), rect(0, 0.24, w, 0.24 + t),
                [(0, 0.24 + t), (d, 0.24 + t), (w - 0.9 * t, 1), (w - 1.9 * t, 1)]]  # fmt: skip
    if c in "38":
        low = (a, a, r), (a, 0.52, r * 0.9)
        o = [*run((a, 0.72 if c == "3" else 0.6), (a, 1 - a, r), (w - a, 1 - a, r),
                  (w - a, 0.53, r * 0.9), (m, 0.53)),
             *run((m, 0.53), (w - a, 0.53, r * 0.9), (w - a, a, r), *low[:1],
                  (a, 0.27 if c == "3" else 0.45))]  # fmt: skip
        return o if c == "3" else [*o, *run((a, 0.44), (a, 0.53, r * 0.6), (m, 0.53)),
                                   *run((a, 0.62), (a, 0.53, r * 0.6), (m, 0.53))]  # fmt: skip
    if c == "U":
        return run((a, 1), (a, a, r), (w - a, a, r), (w - a, 1))
    if c == "T":
        return [rect(0, 1 - t, w, 1), rect(m - a, 0, m + a, 1 - t)]
    if c == "L":
        return [stem, rect(t, 0, w, t)]
    if c == "E":
        return [stem, rect(t, 0, w, t), rect(t, 0.5 - a, w * 0.92, 0.5 + a), rect(t, 1 - t, w, 1)]
    if c == "H":
        return [stem, rect(w - t, 0, w, 1), rect(t, 0.5 - a, w - t, 0.5 + a)]
    if c == "D":
        return [stem, *run((t, 1 - a), (w - a, 1 - a, r), (w - a, a, r), (t, a))]
    if c in "PR":
        low = 0.44
        bowl = [stem, *run((t, 1 - a), (w - a, 1 - a, 0.28), (w - a, low, 0.28), (t, low))]
        leg = [(w - d, 0), (w, 0), (w * 0.5 + d, low - a), (w * 0.5, low - a)]
        return [*bowl, leg] if c == "R" else bowl
    if c == "B":
        top = run((t, 1 - a), (w - a, 1 - a, 0.24), (w - a, 0.52, 0.24), (t, 0.52))
        return [stem, *top, *run((w - a, 0.52 - a), (w - a, a, 0.24), (t, a))]
    if c == "S":
        return run((w - a, 0.7), (w - a, 1 - a, r), (a, 1 - a, r), (a, 0.52, r), (w - a, 0.5, r),
                   (w - a, a, r), (a, a, r), (a, 0.3))  # fmt: skip
    if c == "G":
        return run((w - a, 0.72), (w - a, 1 - a, r), (a, 1 - a, r), (a, a, r), (w - a, a, r),
                   (w - a, 0.48), (m, 0.48))  # fmt: skip
    if c == "1":
        return [rect(w - t, 0, w, 1), [(0, 0.78), (0, 0.78 - t), (w - t, 1 - 1.6 * t), (w - t, 1)]]
    if c == "2":
        o = run((a, 0.68), (a, 1 - a, r), (w - a, 1 - a, r), (w - a, 0.52, r * 0.8), (a, a),
                (w, a))  # fmt: skip
        return [[(max(0, y), z) for y, z in q] for q in o]
    if c == "5":
        return run((w * 0.94, 1 - a), (a * 1.2, 1 - a), (a, 0.56), (w - a, 0.6, r), (w - a, a, r),
                   (a, a, r), (a, 0.27))  # fmt: skip
    if c in "69":
        o = run((w - a, 0.74), (w - a, 1 - a, r), (a, 1 - a, r), (a, a, r), (w - a, a, r),
                (w - a, 0.58, r), (t, 0.58))  # fmt: skip
        return o if c == "6" else [[(w - y, 1 - z) for y, z in q] for q in o]
    if c in "AV":
        join = 1 - a / (m - d / 2) * 1.12
        half = [(0, 0), (d, 0), (m, join), (m, 1), (m - d / 2, 1)]
        if c == "V":
            return pair([(y, 1 - z) for y, z in half])
        inner = [d + (m - d) * z / join for z in (0.2, 0.2 + t * 0.9)]
        return [*pair(half), [(inner[0], 0.2), (w - inner[0], 0.2), (w - inner[1], 0.2 + t * 0.9),
                              (inner[1], 0.2 + t * 0.9)]]  # fmt: skip
    if c == "W":
        q = w / 4 + d / 8
        legs = [(0, 1), (q - d / 2, 0), (q + d / 2, 0), (d, 1)]
        arm = [(q + d / 2, 0.0), (m, 1 - 2.2 * t), (m, 1), (m - d * 0.25, 1), (q + d * 0.08, 0.36)]
        return pair(legs) + pair(arm)
    if c == "N":
        return [
            stem,
            rect(w - t, 0, w, 1),
            [(t, 1), (t, 1 - 2.1 * t), (w - t, 0), (w - t, 2.1 * t)],
        ]
    if c == "M":
        return [stem, rect(w - t, 0, w, 1), *pair([(t, 1), (t, 1 - 2.2 * t), (m, 0.12),
                                                   (m, 0.12 + 2.2 * t)])]  # fmt: skip
    if c == "Y":
        return [rect(m - a, 0, m + a, 0.4),
                *pair([(m - a, 0.4), (m, 0.4), (m, 0.4 + t), (d, 1), (0, 1)])]  # fmt: skip
    if c == "K":
        leg = [(w - d, 0), (w, 0), (t + (w - t) * 0.44, 0.61), (t + (w - t) * 0.16, 0.42)]
        return [stem, [(t, 0.3), (w, 1), (w - d * 1.05, 1), (t, 0.3 + 1.75 * t)], leg]
    raise ValueError(c)


def line(text, z, h, steps, y=0.0, wide=1.0, t=0.15, gap=0.13):
    """A line of letters `h` high, its foot at `z`, its middle at `y`."""
    out, at = [], 0.0
    for c in text:
        w = t if c == "I" else WIDTH.get(c, 0.5) * wide
        if c != " ":
            out += [[(p + at, q) for p, q in o] for o in glyph(c, w, t, steps)]
        at += w + (0 if c == " " else gap)
    b = bounds(out)
    mid = (b[0] + b[2]) / 2
    return [[(y + (p - mid) * h, z + min(1, max(0, q)) * h) for p, q in o] for o in out]


def arrow(a, b, wide, head):
    """An arrow from `a` to `b`, its shaft `wide` across, its head `head` long and as broad."""
    a, b = np.array(a, float), np.array(b, float)
    u = (b - a) / np.linalg.norm(b - a)
    v, n = np.array([-u[1], u[0]]), b - u * head
    tip = [b, n + v * head / 2, n - v * head / 2]
    return [*ribbon([tuple(a), tuple(n)], wide), [tuple(p) for p in tip]]


# ---- plates ----
def sheet(w, h, r, lod, y=0.0, z=0.0):
    """A plate's outline: `w` by `h` with its foot at `z`, corners of radius `r`."""
    o = [(y + i * w / 2, z + h / 2 + j * h / 2, r) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    return bend(o, (4, 2, 0)[lod], True)


def lay(s, polys, x, colour):
    """Marks at the depth `x`, whichever way round each was written."""
    for o in polys:
        if len(o) < 3:
            continue
        o = o if area(o) > 0 else o[::-1]
        s.poly([(x, y, z) for y, z in o], "paint", colour)


def clip(o, axis, at, keep):
    """The part of a convex polygon where its `axis` is over (`keep` 1) or under (-1) `at`."""
    out = []
    for a, b in zip(o, [*o[1:], *o[:1]], strict=True):
        da, db = (a[axis] - at) * keep, (b[axis] - at) * keep
        if da >= -1e-9:
            out.append(a)
        if da * db < -1e-12:
            k = da / (da - db)
            out.append((a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k))
    return out


def quilt(s, outline, x, field, bands):
    """A flat face of pieces side by side: `bands` [(y0, z0, y1, z1, colour)], none beside another,
    in a field."""
    rest = outline
    for y0, z0, y1, z1, colour in sorted(bands, key=lambda b: b[1]):
        row = clip(clip(rest, 1, z0, 1), 1, z1, -1)
        beside = (clip(rest, 1, z0, -1), clip(row, 0, y0, -1), clip(row, 0, y1, 1))
        lay(s, beside, x, field)
        lay(s, [clip(clip(row, 0, y0, 1), 0, y1, -1)], x, colour)
        rest = clip(rest, 1, z1, 1)
    lay(s, [rest], x, field)


def face(s, lod, outline, field, marks, border=None, rear=REAR):
    """A sign's plate, its rear on x = 0. `marks`: [(polygons, ink, small)]. `border`: (from the
    edge, width, ink)."""
    inset = at_edge = None
    if border:
        gap, wide, ink = border
        # moved in along each edge's own normal, so that the border is as wide all round
        k = [np.array(p) for p in outline]
        inner = []
        for i in range(len(k)):
            u, v = k[i] - k[i - 1], k[(i + 1) % len(k)] - k[i]
            u, v = u / np.linalg.norm(u), v / np.linalg.norm(v)
            m = (u + v) / np.linalg.norm(u + v)
            inner.append(tuple(k[i] + np.array([-m[1], m[0]]) * (gap + wide / 2) / (m @ u)))
        inset = ribbon(inner, wide, True)
        if not gap:  # the border runs to the edge: the field lies on it
            at_edge = [q[3] for q in inset]
    if lod == 2:
        x = 0.02
        bands = []
        for polys, ink, _ in marks:
            b = bounds(polys)
            k = sum(abs(area(o)) for o in polys) / ((b[2] - b[0]) * (b[3] - b[1]))
            bands.append((*b, mix(field, ink, min(1, k))))
        if inset:
            field = mix(field, ink, sum(abs(area(o)) for o in inset) / area(outline))
        quilt(s, outline, x, field, bands)
        s.poly([(0.004, y, z) for y, z in outline[::-1]], "paint", rear)
        return
    at = 0.007
    with s.move(x=0.002):
        s.plate(outline, 0.004, "paint", field if at_edge is None else border[2], rear)
    if at_edge:
        lay(s, [at_edge], at, field)
        at = 0.01
    elif inset:
        lay(s, inset, at, border[2])
    for polys, ink, small in marks:
        if lod and small:
            b = bounds(polys)
            k = sum(abs(area(o)) for o in polys) / ((b[2] - b[0]) * (b[3] - b[1]))
            polys, ink = [rect(*b)], mix(field, ink, min(1, k))
        lay(s, polys, at, ink)


# ---- posts ----
def channel(s, lod, top):
    """A galvanised U-channel post: 80 mm over its flanges, 38 mm deep, open to the front, with a
    hole at each second inch."""
    if lod == 2:
        s.loft([[(-0.034, -0.03, z), (0, -0.036, z), (0, 0.036, z), (-0.034, 0.03, z)][::-1]
                for z in (0, top)], "paint", shade(ZINC, 0.93), caps=False)  # fmt: skip
        return
    skin = [(0, 0.04), (0, 0.023), (-0.034, 0.015), (-0.034, -0.015), (0, -0.023), (0, -0.04)]
    back = [(-0.004, -0.04), (-0.004, -0.026), (-0.038, -0.018), (-0.038, 0.018), (-0.004, 0.026),
            (-0.004, 0.04)]  # fmt: skip
    if lod:
        skin = [(0, 0.04), (-0.034, 0.02), (-0.034, -0.02), (0, -0.04)]
        back = [(-0.005, -0.04), (-0.039, -0.02), (-0.039, 0.02), (-0.005, 0.04)]
    o = skin + back
    if area(o) < 0:
        o = o[::-1]
    s.loft([[(x, y, z) for x, y in o] for z in (0, top)], "paint", ZINC, caps=False)
    if lod:
        return
    n = len(skin)
    for i in range(n - 1):
        q = [skin[i], skin[i + 1], back[n - 2 - i], back[n - 1 - i]]
        q = q if area(q) > 0 else q[::-1]
        s.poly([(x, y, top) for x, y in q], "paint", ZINC)
    for i in range(1, int(top / (2 * INCH))):
        z = i * 2 * INCH
        s.poly([(-0.031, y, z + h) for y, h in ring(0.0055, 4)], "paint", ZINC_DARK)
        s.poly([(-0.041, y, z + h) for y, h in ring(0.0055, 4)][::-1], "paint", ZINC_DARK)


def square(s, lod, top, half=0.0222):
    """A perforated square steel post, 1 3/4 inch, its front face on x = 0."""
    with s.move(x=-half):
        o = [(half, -half), (half, half), (-half, half), (-half, -half)]
        s.loft([[(x, y, z) for x, y in o] for z in (0, top)], "paint", ZINC, caps=(False, lod < 2))
        if lod:
            return
        for i in range(1, int(top / (2 * INCH))):
            z = i * 2 * INCH
            for turn in (0, 90, 180, 270):
                with s.move(turn=turn):
                    hole = [(half + 0.003, y, z + h) for y, h in ring(0.0058, 4)]
                    s.poly(hole, "paint", ZINC_DARK)


def pipe(s, lod, top, r=0.03, colour=ZINC, at=(0, 0)):
    n, r = (12, 6, 4)[lod], r * (1, 1.05, 1.2)[lod]
    end = [(r, top), (0, top)] if lod else [(r, top - 0.008), (r - 0.008, top), (0, top)]
    s.lathe([(r, 0), *(end[:1] if lod == 2 else end)], "paint", colour, n, at, math.pi / n)


def bolts(s, lod, zs, colour=REAR):
    """The heads of the bolts that hold a plate to its post."""
    if lod == 0:
        for z in zs:
            o = ring(0.009, 6, 0, z)
            s.loft([[(x, y, h) for y, h in o] for x in (0.004, 0.012)], "paint", colour,
                   caps=(False, True))  # fmt: skip


# ---- road signs ----
@prop("sign_stop", most=SIGN, solid=(*POST, 2.86), reach=220)
def sign_stop(s, lod):
    """A stop sign on a U-channel post: R1-1, an octagon 30 inches over its flats with letters of 10
    inches and a white border of 3/4 inch, its foot 7 ft up (MUTCD, Standard Highway Signs)."""
    r = 15 * INCH / math.cos(math.pi / 8)
    mid = FOOT + 15 * INCH
    channel(s, lod, mid + 0.35)
    word = line("STOP", mid - 5 * INCH, 10 * INCH, (6, 2, 1)[lod], wide=1.06, t=0.16)
    face(s, lod, ring(r, 8, 0, mid, math.pi / 8), RED, [(word, WHITE, False)],
         (0, 0.75 * INCH, WHITE))  # fmt: skip
    bolts(s, lod, (mid - 0.3, mid + 0.3))


@prop("sign_yield", most=SIGN, solid=(*POST, 2.86), reach=220)
def sign_yield(s, lod):
    """A yield sign: R1-2, a triangle of 36 inches with its point down, a broad red border and the
    word in red on white (MUTCD)."""
    r, mid = 36 * INCH / math.sqrt(3), FOOT + 24 * INCH
    channel(s, lod, mid + 0.25)
    white = ring(r * 0.62, 3, 0, mid, -math.pi / 2)
    word = line("YIELD", mid + 1.2 * INCH, 4 * INCH, (6, 2, 1)[lod], t=0.16)
    face(s, lod, ring(r, 3, 0, mid, -math.pi / 2), RED, [([white], WHITE, False)])
    if lod < 2:
        lay(s, word, 0.03, RED)
    bolts(s, lod, (mid - 0.3, mid + 0.2))


def curb_sign(s, lod, ink, rows, z=FOOT):
    """A 12 x 18 inch parking plate: `rows` [(text, foot in inches, height in inches, width)] over a
    double arrow."""
    channel(s, lod, z + 0.43)
    marks = [(line(t, z + f * INCH, h * INCH, (3, h > 3, 0)[lod], wide=w, t=0.17), ink, h < 1.7)
             for t, f, h, w in rows]  # fmt: skip
    ends = arrow((0, z + 2.3 * INCH), (4 * INCH, z + 2.3 * INCH), 0.45 * INCH, 1.5 * INCH)
    marks.append((ends + [[(-y, h) for y, h in o] for o in ends], ink, False))
    if lod == 2:
        marks = [marks[0], ([o for m in marks[1:] for o in m[0]], ink, False)]
    face(s, lod, sheet(12 * INCH, 18 * INCH, 1.5 * INCH, lod, z=z), WHITE, marks,
         (0.375 * INCH, 0.375 * INCH, ink))  # fmt: skip
    bolts(s, lod, (z + 1.05 * INCH, z + 17 * INCH))


@prop("sign_no_parking", most=SMALL, solid=(*POST, 2.55), reach=160)
def sign_no_parking(s, lod):
    """NO PARKING ANY TIME, red on white: R7-1, 12 x 18 inches, its foot 7 ft up (MUTCD)."""
    curb_sign(s, lod, RED, [("NO", 12.2, 3.4, 1.35), ("PARKING", 8.8, 2.3, 0.94),
                            ("ANY", 6.2, 1.8, 1.1), ("TIME", 3.8, 1.8, 1.1)])  # fmt: skip


@prop("sign_parking", most=SMALL, solid=(*POST, 2.55), reach=160)
def sign_parking(s, lod):
    """2 HR PARKING with its hours, green on white: of the R7-5 kind, 12 x 18 inches (MUTCD)."""
    curb_sign(s, lod, GREEN, [("2 HR", 12.0, 3.7, 1.2), ("PARKING", 8.4, 2.3, 0.94),
                              ("9AM-6PM", 5.4, 1.65, 1.0)])  # fmt: skip


@prop("sign_speed", most=SIGN, solid=(*POST, 2.85), reach=160)
def sign_speed(s, lod):
    """SPEED LIMIT 25: R2-1, 24 x 30 inches, words of 4 inches and a number of 10 (MUTCD, Standard
    Highway Signs), on a perforated square post."""
    square(s, lod, FOOT + 0.73)
    z = FOOT
    n = (4, 1, 0)[lod]
    marks = [
        (line("SPEED", z + 23 * INCH, 4 * INCH, n, wide=1.25, t=0.17, gap=0.18), BLACK, False),
        (line("LIMIT", z + 16.8 * INCH, 4 * INCH, n, wide=1.25, t=0.17, gap=0.2), BLACK, False),
        (line("25", z + 3.6 * INCH, 10.5 * INCH, (7, 2, 1)[lod], wide=1.3, t=0.17), BLACK, False),
    ]
    face(s, lod, sheet(24 * INCH, 30 * INCH, 1.5 * INCH, lod, z=z), WHITE, marks,
         (0.375 * INCH, 0.625 * INCH, BLACK))  # fmt: skip
    bolts(s, lod, (z + 1.9 * INCH, z + 28.2 * INCH))


def walker(lod, y, z, h):
    """The walking figure of W11-2, `h` high, its feet at `z`, going to the left."""
    n = 0 if lod else 2
    limb = [
        ribbon(bend([(-0.01, 0.52), (-0.095, 0.27, 0.1), (-0.19, 0.02)], n), 0.125),
        ribbon(bend([(0.045, 0.52), (0.1, 0.27, 0.1), (0.255, 0.05)], n), 0.115),
        ribbon(bend([(-0.06, 0.785), (-0.2, 0.62, 0.05), (-0.33, 0.53)], n), 0.075),
        ribbon(bend([(0.075, 0.785), (0.195, 0.61, 0.05), (0.2, 0.43)], n), 0.075),
        [[(-0.27, 0.0), (-0.12, 0.0), (-0.125, 0.05), (-0.25, 0.04)]],
        [[(0.2, 0.03), (0.3, 0.02), (0.335, 0.1), (0.28, 0.11)]],
    ]
    trunk = [
        (-0.075, 0.48),
        (0.1, 0.48),
        (0.125, 0.76),
        (0.085, 0.825),
        (-0.07, 0.825),
        (-0.11, 0.76),
    ]
    polys = [trunk, ring(0.078, (14, 8, 5)[lod], -0.01, 0.922), *(o for q in limb for o in q)]
    if lod == 0:  # round shoulders
        polys += [ring(0.0375, 10, p, 0.785) for p in (-0.06, 0.075)]
    return [[(y + p * h, z + q * h) for p, q in o] for o in polys]


@prop("sign_crossing_lamps", most=(1100, 300, 70), solid=(*POST, 3.9), reach=200)
def sign_crossing_lamps(s, lod):
    """A flashing walk crossing: the walker and the arrow of sign_crossing on a black post, a bar
    with two yellow lamps between them (shown lit) and a small solar panel on top, as before Glen
    Ridge station in 2026. UNVERIFIED: its sizes."""
    lime, black, z = "#bfd730", "#1e2022", 6 * 12 * INCH
    edge = (0.5 * INCH, 0.625 * INCH, BLACK)
    s.box((-0.035, 0, 1.9), (0.06, 0.06, 3.8), "paint", black)
    pointer = arrow((0.14, z + 9.4 * INCH), (-0.14, z + 2.4 * INCH), 1.7 * INCH, 4.6 * INCH)
    face(s, lod, sheet(24 * INCH, 12 * INCH, 1.5 * INCH, lod, z=z), lime,
         [(pointer, BLACK, False)], edge)  # fmt: skip
    bar = z + 12 * INCH + 0.09
    s.box((0.025, 0, bar), (0.06, 0.61, 0.11), "paint", black)
    for y in (-0.19, 0.19):
        s.poly([(0.058, y + a * 0.09, bar + b * 0.035)
                for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], "paint", "#ffd75e")  # fmt: skip
    half = 15 * INCH * math.sqrt(2)
    mid = bar + 0.08 + half
    half -= 0.012 if lod == 2 else 0
    o = [(0, mid - half, 0.045), (half, mid, 0.045), (0, mid + half, 0.045), (-half, mid, 0.045)]
    if lod == 2:
        man = [([rect(-0.1, mid - 0.27, 0.1, mid + 0.27)], mix(lime, BLACK, 0.6), False)]
    else:
        man = [(walker(lod, 0, mid - 0.275, 0.55), BLACK, False)]
    face(s, lod, bend(o, (4, 2, 0)[lod], True), lime, man, edge)
    with s.move(-0.035, 0, 3.86, pitch=-35):
        s.box((0, 0, 0), (0.34, 0.42, 0.03), "paint", "#1b2a44")


@prop("post_flex", most=(300, 90, 24), solid=(-0.05, -0.05, 0.05, 0.05, 1.0), reach=120)
def post_flex(s, lod):
    """A flexible post beside a crossing, orange with two white bands, a metre high. UNVERIFIED: its
    height."""
    n = (12, 8, 4)[lod]
    rows = [(0.0, "#ee6a24"), (0.55, "#f2f1ec"), (0.67, "#ee6a24"), (0.78, "#f2f1ec"),
            (0.9, "#ee6a24"), (1.0, None)]  # fmt: skip
    if lod == 2:
        rows = [(0.0, "#ee6a24"), (0.55, "#f0a98a"), (1.0, None)]
    around = lambda z: [(0.04 * math.cos(2 * math.pi * k / n), 0.04 * math.sin(2 * math.pi * k / n), z)  # noqa: E731, E501
                        for k in range(n)]  # fmt: skip
    for (a, ink), (b, _) in zip(rows, rows[1:], strict=False):
        s.loft([around(a), around(b)], "paint", ink, caps=(False, b == 1.0 and lod < 2))


@prop("sign_crossing", most=SMALL, solid=(*POST, 3.2), reach=160)
def sign_crossing(s, lod):
    """A walk crossing: W11-2, a diamond 30 inches on its side in fluorescent yellow-green, over the
    arrow plate W16-7P, 24 x 12 inches, whose foot may be 6 ft up (MUTCD 2A, 2C)."""
    lime, z = "#bfd730", 6 * 12 * INCH
    square(s, lod, z + 1.25)
    pointer = arrow((0.14, z + 9.4 * INCH), (-0.14, z + 2.4 * INCH), 1.7 * INCH, 4.6 * INCH)
    edge = (0.5 * INCH, 0.625 * INCH, BLACK)
    face(s, lod, sheet(24 * INCH, 12 * INCH, 1.5 * INCH, lod, z=z), lime,
         [(pointer, BLACK, False)], edge)  # fmt: skip
    half = 15 * INCH * math.sqrt(2)
    mid = z + 12.8 * INCH + half
    half -= 0.012 if lod == 2 else 0  # its corners are sharp there
    o = [(0, mid - half, 0.045), (half, mid, 0.045), (0, mid + half, 0.045), (-half, mid, 0.045)]
    # the figure stands 22 inches high
    if lod == 2:  # far off: the body over the wider, thinner legs
        foot = mid - 0.275
        man = [
            ([rect(-0.11, foot, 0.11, foot + 0.26)], mix(lime, BLACK, 0.5), False),
            ([rect(-0.075, foot + 0.26, 0.075, foot + 0.55)], mix(lime, BLACK, 0.7), False),
        ]
    else:
        man = [(walker(lod, 0, mid - 0.275, 0.55), BLACK, False)]
    face(s, lod, bend(o, (4, 2, 0)[lod], True), lime, man, edge)
    bolts(s, lod, (z + 0.03, z + 11 * INCH, mid - half + 0.09, mid + half - 0.1))


@prop("sign_school", most=SMALL, solid=(*POST, 3.05), reach=160)
def sign_school(s, lod):
    """A school: S1-1, a pentagon 36 inches wide with its point up in fluorescent yellow-green, two
    walkers on it (MUTCD 7B)."""
    lime, half, z = "#bfd730", 18 * INCH, FOOT
    square(s, lod, z + 0.75)
    o = [(-half, z), (half, z), (half, z + half), (0, z + 2 * half), (-half, z + half)]
    if lod == 2:  # far off: the two as one patch
        man = [([rect(-0.28, z + 0.1, 0.28, z + 0.5)], mix(lime, BLACK, 0.4), False)]
    else:
        n = max(lod, 1)
        man = [(walker(n, -0.17, z + 0.1, 0.43) + walker(n, 0.17, z + 0.1, 0.52), BLACK, False)]
    face(s, lod, o, lime, man, (0.5 * INCH, 0.625 * INCH, BLACK))
    bolts(s, lod, (z + 0.05, z + 0.7))


@prop("sign_hump", most=SIGN, solid=(*POST, 3.4), reach=160)
def sign_hump(s, lod):
    """SPEED HUMP AHEAD: an orange diamond 30 inches on its side over a plate with 15 MPH (of the
    W17-1 and W13-1 kinds, MUTCD 2C and 6F)."""
    orange, z = "#f07f22", 6 * 12 * INCH
    square(s, lod, z + 1.2)
    n, edge = (3, 0, 0)[lod], (0.4 * INCH, 0.6 * INCH, BLACK)
    speed = [
        (line("15", z + 6.6 * INCH, 8 * INCH, n, wide=1.1, t=0.17), BLACK, False),
        (line("MPH", z + 2.2 * INCH, 3 * INCH, n, wide=1.1, t=0.17), BLACK, True),
    ]
    face(s, lod, sheet(18 * INCH, 18 * INCH, 1.5 * INCH, lod, z=z), orange,
         speed[: 3 - max(lod, 1)], edge)  # fmt: skip
    half = 15 * INCH * math.sqrt(2)
    mid = z + 18.8 * INCH + half
    half -= 0.012 if lod == 2 else 0  # its corners are sharp there
    o = [(0, mid - half, 0.045), (half, mid, 0.045), (0, mid + half, 0.045), (-half, mid, 0.045)]
    words = [(line(t, mid + f * INCH, 4.6 * INCH, n, wide=1.0, t=0.17), BLACK, False)
             for t, f in (("SPEED", 4.4), ("HUMP", -2.3), ("AHEAD", -9))]  # fmt: skip
    if lod == 2:
        words = [([q for w in words for q in w[0]], BLACK, False)]
    face(s, lod, bend(o, (4, 2, 0)[lod], True), orange, words, edge)
    bolts(s, lod, (z + 0.03, z + 17 * INCH, mid - half + 0.09, mid + half - 0.1))


@prop("sign_centre", most=SMALL, solid=(-0.2, -0.2, 0.2, 0.2, 1.15), reach=160)
def sign_centre(s, lod):
    """The paddle on the centre line at a crossing: fluorescent yellow-green on a black foot, with a
    white field and the walking figure (R1-6, 12 x 36 inches, MUTCD). Both sides are alike."""
    lime = "#bfd730"
    s.box((0, 0, 0.03), (0.36, 0.42, 0.06), "paint", BLACK)
    s.box((0, 0, 0.62), (0.03, 0.32, 1.08), "paint", lime)
    for turn in (0, 180):
        with s.move(turn=turn):
            lay(s, [rect(-0.125, 0.45, 0.125, 0.98)], 0.018, "#efefe9")
            if lod < 2:
                lay(s, walker(1, 0, 0.52, 0.4), 0.022, BLACK)


@prop("sign_one_way", most=SMALL, solid=(*POST, 2.42), reach=160)
def sign_one_way(s, lod):
    """ONE WAY in an arrow to the reader's right: R6-1, 36 x 12 inches (MUTCD)."""
    square(s, lod, FOOT + 0.29)
    z = FOOT + 6 * INCH
    word = line("ONE WAY", z - 1.75 * INCH, 3.5 * INCH, (3, 1, 0)[lod], y=-0.055, wide=1.1, t=0.16)
    body = [
        rect(-16 * INCH, z - 2.6 * INCH, 9.5 * INCH, z + 2.6 * INCH),
        [(9.5 * INCH, z - 4.6 * INCH), (16.4 * INCH, z), (9.5 * INCH, z + 4.6 * INCH)],
    ]
    if (
        lod == 2
    ):  # the arrow in the mean colour of itself and its letters, the field in pieces round it
        ink = mix(WHITE, BLACK, sum(abs(area(o)) for o in word) / sum(area(o) for o in body))
        w, h = 18 * INCH, 6 * INCH
        x0, x1, x2, a, b = -16 * INCH, 9.5 * INCH, 16.4 * INCH, 2.6 * INCH, 4.6 * INCH
        field = [rect(-w, z - h, x0, z + h), rect(x2, z - h, w, z + h)]
        for k in (-1, 1):
            field.append([(x0, z + k * a), (x1, z + k * a), (x1, z + k * h), (x0, z + k * h)])
            field.append([(x1, z + k * b), (x2, z), (x2, z + k * h), (x1, z + k * h)])
        lay(s, field, 0.02, mix(BLACK, WHITE, 0.07))  # with its thin white border
        lay(s, body, 0.02, ink)
        s.poly([(0.004, p, q) for p, q in rect(-w, z - h, w, z + h)[::-1]], "paint", REAR)
        return
    face(
        s,
        lod,
        sheet(36 * INCH, 12 * INCH, 1.5 * INCH, lod, z=FOOT),
        BLACK,
        [(body, WHITE, False)],
        (0.375 * INCH, 0.4 * INCH, WHITE),
    )
    lay(s, word, 0.011, BLACK)


def steeple(z, lod):
    """The small plate on top of a name post: a low wide block with a spire, in convex pieces."""
    rows = [(0.17, 0), (0.17, 0.1), (0.07, 0.14), (0.035, 0.2), (0.016, 0.34)]
    rows = rows if lod < 2 else [rows[0], rows[1], rows[1], (0.03, 0.34)]
    return [[(-a, z + g), (a, z + g), (b, z + h), (-b, z + h)]
            for (a, g), (b, h) in zip(rows, rows[1:], strict=False) if h > g]  # fmt: skip


@prop("sign_street_name", most=SMALL, solid=(*POST, 2.95), reach=160)
def sign_street_name(s, lod):
    """The two street name blades of a corner in Bloomfield, brown with a thin white edge, the
    town's round mark at the left end, crossed on a round black post with a brown plate in the
    shape of a steeple on top (photograph of Franklin and Fremont Streets, October 2024; its small
    words cannot be read). The lower one hangs across the way of who reads the sign and names the
    street that crosses, the upper one names their own; the names are the sheet's (words.py).
    UNVERIFIED: the sizes, 36 x 8 inches, estimated against the STOP sign beside them."""
    long, high, low = 36 * INCH, 8 * INCH, 8 * 12 * INCH
    mark, aside = long / 2 - 4.2 * INCH, 3.5 * INCH  # where the mark is, how far the words go over
    pipe(s, lod, (low - 0.01, low - 0.01, low)[lod], 0.036, INK)
    tall = low + 2 * high + 0.06
    o = [(-0.011, -0.011), (0.011, -0.011), (0.011, 0.011), (-0.011, 0.011)]
    s.loft([[(x, y, h) for x, y in o] for h in (low - 0.02, tall)], "paint", INK, caps=False)
    for i, z in enumerate((low, low + high + 0.02)):
        with s.move(turn=90 * i):
            o = sheet(long, high, 0.6 * INCH, lod, z=z)
            for turn in (0, 180):
                with s.move(turn=turn, x=0):
                    if lod == 2:
                        edge = 2 * (long + high) * 0.4 * INCH / (long * high)
                        lay(s, [o], 0.004, mix(BROWN, WHITE, edge))
                        continue
                    lay(s, [o], 0.003, BROWN)
                    rim = [(y * (1 - 0.5 * INCH / long * 2), z + high / 2 + (h - z - high / 2)
                            * (1 - 0.5 * INCH / high * 2)) for y, h in o]  # fmt: skip
                    lay(s, ribbon(rim, 0.35 * INCH, True), 0.006, WHITE)
                    if lod:
                        continue
                    lay(s, ribbon(ring(2.5 * INCH, 14, -mark, z + high / 2), 0.3 * INCH, True),
                        0.006, WHITE)  # fmt: skip
                    lay(s, line("B", z + high / 2 - 1.4 * INCH, 2.8 * INCH, 2, y=-mark), 0.006,
                        WHITE)  # fmt: skip
                    with s.move(y=aside):
                        s.words(("cross", "own")[i], z + high / 2, 27 * INCH, 5.9 * INCH, 0.008)
            if lod == 0:
                s.loft([[(x, y, h) for y, h in o] for x in (-0.003, 0.003)], "paint", INK,
                       caps=False)  # fmt: skip
                for y in (-0.16, 0.16):  # the black clamps that hold it
                    for h in (z + high, z):
                        s.box((0, y / 2, h), (0.014, 0.16, 0.02), "paint", INK)
                continue
            for turn in (90, -90):  # the two upright edges alone
                with s.move(turn=turn):
                    cut = 0.018 if lod == 1 else 0  # clear of the round corners
                    edge = rect(-0.004, z + cut, 0.004, z + high - cut)
                    s.poly([(long / 2, y, h) for y, h in edge], "paint", INK)
    for turn in (90, 270):
        with s.move(turn=turn):
            lay(s, steeple(tall, lod), 0.004, BROWN)


@prop("sign_street_name_green", most=SMALL, solid=(*POST, 2.95), reach=160)
def sign_street_name_green(s, lod):
    """The two street name blades of a corner, green with a white border: each 30 x 8 inches (D3-1),
    crossed on a pipe of 2 3/8 inches, the lower foot 8 ft up. The lower one hangs across the way of
    who reads the sign and names the street that crosses, the upper one names their own; the
    names are the sheet's (words.py)."""
    long, high, low = 30 * INCH, 8 * INCH, 8 * 12 * INCH
    pipe(s, lod, (low - 0.03, low - 0.01, low)[lod])
    if lod == 0:  # the cap and the cross piece that hold the blades
        s.lathe([(0.036, low - 0.09), (0.036, low - 0.02), (0.024, low - 0.004), (0, low - 0.004)],
                "paint", REAR, 12)  # fmt: skip
    if lod < 2:
        s.box((0, 0, low + 0.004), (0.022, 0.1, 0.05), "paint", REAR)
        s.box((0, 0, low + high + 0.02), (0.05, 0.05, 0.05), "paint", REAR)
    else:
        o = [(-0.025, -0.025), (0.025, -0.025), (0.025, 0.025), (-0.025, 0.025)]
        s.loft([[(x, y, h) for x, y in o] for h in (low + high - 0.005, low + high + 0.045)],
               "paint", REAR, caps=False)  # fmt: skip
    for i, z in enumerate((low, low + high + 0.04)):
        with s.move(turn=90 * i):
            o = sheet(long, high, 1.0 * INCH, lod, z=z)
            for turn in (0, 180):
                with s.move(turn=turn, x=0):
                    if not lod:
                        s.words(
                            ("cross", "own")[i], z + high / 2, long - 2.4 * INCH, 6 * INCH, 0.008
                        )
                    if lod == 2:
                        edge = 2 * (long + high) * 0.5 * INCH / (long * high)
                        lay(s, [o], 0.004, mix(GREEN, WHITE, edge))
                    else:
                        lay(s, [o], 0.003, GREEN)
                        rim = [(y * (1 - 0.6 * INCH / long * 2), z + high / 2 + (h - z - high / 2)
                                * (1 - 0.6 * INCH / high * 2)) for y, h in o]  # fmt: skip
                        lay(s, ribbon(rim, 0.5 * INCH, True), 0.006, WHITE)
            if lod == 0:
                s.loft([[(x, y, h) for y, h in o] for x in (-0.003, 0.003)], "paint", REAR,
                       caps=False)  # fmt: skip
                continue
            for turn in (90, -90):  # the two upright edges alone
                with s.move(turn=turn):
                    cut = 0.018 if lod == 1 else 0  # clear of the round corners
                    edge = rect(-0.004, z + cut, 0.004, z + high - cut)
                    s.poly([(long / 2, y, h) for y, h in edge], "paint", REAR)


@prop("sign_bus_stop", most=SMALL, solid=(*POST, 2.95), reach=160)
def sign_bus_stop(s, lod):
    """A bus stop's plate, 12 x 30 inches: a bus on blue, BUS STOP on white and orange stripes. Of
    no bus company; its size is that of the common flag plates."""
    blue, orange = "#1c4a86", "#dd7a26"
    w, h, z = 12 * INCH, 30 * INCH, FOOT
    pipe(s, lod, z + h - 0.03, 0.026, at=(-0.028, 0))
    o = sheet(w, h, 1.25 * INCH, lod, z=z)
    n = (3, 1, 0)[lod]
    side = w / 2 + 0.01
    white = (z + 0.23, z + 0.45)
    stripe = [(-side, z + 0.035 + 0.07 * i, side, z + 0.07 + 0.07 * i, orange) for i in range(3)]
    x = 0.02 if lod == 2 else 0.004
    if lod == 2:
        stripe = [(-side, z, side, white[0], mix(WHITE, orange, 0.105 / 0.23))]
    top = clip(o, 1, white[1], 1)
    low = clip(o, 1, white[1], -1)
    words = [line("BUS", z + 0.35, 0.07, n, wide=1.25, t=0.18),
             line("STOP", z + 0.255, 0.07, n, wide=1.1, t=0.18)]  # fmt: skip
    if lod == 2:
        b = bounds(words[0] + words[1])
        k = sum(abs(area(q)) for t in words for q in t) / ((b[2] - b[0]) * (b[3] - b[1]))
        stripe.append((*b, mix(WHITE, blue, k)))
    quilt(s, low, x, WHITE, stripe)
    mid = z + 0.6
    bus = sheet(0.19, 0.2, 0.03, min(lod, 1), z=mid - 0.095)
    if lod == 2:
        quilt(s, top, x, blue, [(-0.095, mid - 0.12, 0.095, mid + 0.105, mix(WHITE, blue, 0.44))])
    else:
        lay(s, [top], x, blue)
        lay(s, [bus, rect(-0.075, mid - 0.12, -0.04, mid - 0.095),
                rect(0.04, mid - 0.12, 0.075, mid - 0.095)], 0.007, WHITE)  # fmt: skip
        dark = [
            ring(0.013, (6, 4)[lod], y, mid - 0.058, (0, math.pi / 4)[lod]) for y in (-0.065, 0.065)
        ]
        dark.append(sheet(0.155, 0.085, 0.012, 1, z=mid - 0.02))
        dark.append(rect(-0.05, mid + 0.077, 0.05, mid + 0.092))
        lay(s, dark, 0.011, blue)
        for t in words:
            lay(s, t, 0.007, blue)
        s.loft([[(d, y, q) for y, q in o] for d in (0, 0.004)], "paint", REAR, caps=False)
    s.poly([(0, y, q) for y, q in o[::-1]], "paint", REAR)
    bolts(s, lod, (z + 0.02, z + h - 0.03))


# ---- meters and boxes ----
def slab(s, outline, xs, colour, mat="paint"):
    """A body with one outline in the y-z plane, along x: `xs` [(x, its edge drawn in by)]."""
    p = np.array(outline)
    mid = (p.min(0) + p.max(0)) / 2
    half = (p.max(0) - p.min(0)) / 2
    rows = []
    for x, inset in xs:
        q = mid + (p - mid) * (1 - inset / half)
        rows.append([(x, y, z) for y, z in q])
    s.loft(rows, mat, colour)


@prop("meter_single", most=(1500, 340, 60), solid=(-0.06, -0.09, 0.06, 0.09, 1.5), reach=140)
def meter_single(s, lod):
    """A parking meter for one space on its pipe: a round-shouldered head of cast metal, 0.17 m wide
    and 1.45 m high, with a window under its dome, the slots for coin and card, the turning handle
    and a small plate with its rates. Its face looks along x, to the walk."""
    n, body, dark = (28, 14, 7)[lod], "#6f767b", "#2b3033"
    pipe(s, lod, 1.08, 0.03, dark)
    skin = [(0.034, 1.03), (0.052, 1.045), (0.052, 1.075), (0.07, 1.1), (0.084, 1.15),
            (0.086, 1.27), (0.086, 1.33), (0.079, 1.37), (0.062, 1.41), (0.036, 1.437),
            (0.012, 1.447), (0, 1.448)]  # fmt: skip
    if lod == 2:
        skin = [skin[i] for i in (0, 4, 6, 8, 11)]
    elif lod:
        skin = [skin[i] for i in (0, 2, 3, 4, 6, 7, 8, 9, 11)]
    s.lathe(skin, "paint", body, n, squash=1.0)
    if lod == 2:
        s.poly([(0.088, y, z) for y, z in rect(-0.04, 1.28, 0.04, 1.36)], "paint", dark)
        return
    # the face: a flat boss before the round body, with its rim
    steps = (6, 2)[lod]
    boss = bend([(-0.062, 1.13, 0.012), (0.062, 1.13, 0.012), (0.062, 1.375, 0.06),
                 (-0.062, 1.375, 0.06)], steps, True)  # fmt: skip
    slab(s, boss, [(0.03, 0), (0.09, 0), (0.094, 0.004)], shade(body, 1.12))
    glass = bend([(-0.045, 1.275, 0.008), (0.045, 1.275, 0.008), (0.045, 1.362, 0.044),
                  (-0.045, 1.362, 0.044)], steps, True)  # fmt: skip
    lay(s, [glass], 0.1, "#1b2326")
    lay(s, [rect(-0.036, 1.285, 0.036, 1.322)], 0.105, "#a9b8a6")  # the display
    if lod:
        lay(s, [rect(-0.045, 1.15, 0.045, 1.2)], 0.1, WHITE)
        lay(s, [rect(-0.03, 1.225, 0.03, 1.26)], 0.1, dark)
        return
    lay(s, line("45 MIN", 1.291, 0.025, 3, t=0.17), 0.108, "#20282a")
    lay(s, line("PAY HERE", 1.334, 0.011, 2, t=0.17), 0.105, "#e8e6dc")
    lay(s, [rect(-0.044, 1.222, -0.006, 1.262)], 0.1, dark)  # the card's slot and the coin's
    lay(s, [rect(-0.04, 1.24, -0.01, 1.244)], 0.105, "#c9ccca")
    slab(s, ring(0.017, 20, 0.022, 1.242), [(0.094, 0), (0.101, 0.002)], "#b9bec0")
    lay(s, [rect(0.0202, 1.231, 0.0238, 1.253)], 0.106, "#15191b")
    lay(s, [rect(-0.047, 1.147, 0.047, 1.208)], 0.1, WHITE)  # its rates
    lay(s, line("2 HR LIMIT", 1.187, 0.012, 2, t=0.17), 0.105, GREEN)
    lay(s, line("9AM-6PM", 1.17, 0.011, 2, t=0.17), 0.105, "#22272a")
    lay(s, line("MON-SAT", 1.153, 0.011, 2, t=0.17), 0.105, "#22272a")
    s.box((0.1, 0, 1.12), (0.012, 0.05, 0.012), "paint", dark, 0.003)  # the lock of the vault
    lay(s, [bend([(-0.03, 1.1, 0.005), (0.03, 1.1, 0.005), (0.03, 1.118, 0.005),
                  (-0.03, 1.118, 0.005)], 2, True)], 0.082, shade(body, 0.8))  # fmt: skip


@prop("meter_station", most=SMALL, solid=(-0.17, -0.18, 0.17, 0.18, 1.6), reach=160)
def meter_station(s, lod):
    """A pay station for many spaces, 0.32 x 0.30 m (12.5 x 12 inches, as the IPS MS3) and 1.6 m
    high with the small solar panel on its head."""
    dark, trim = "#383d42", "#8f969b"
    w = 0.32
    if lod == 2:
        s.box((0, 0, 0.55), (0.26, 0.28, 1.1), "paint", dark)
        side = [(-0.15, 1.1), (0.15, 1.1), (0.1, 1.5), (-0.15, 1.5)]
        across(s, side, -w / 2, w / 2, dark)
        o = [(0.148, -0.13, 1.14), (0.148, 0.13, 1.14), (0.116, 0.13, 1.45), (0.116, -0.13, 1.45)]
        s.poly(o, "paint", mix(dark, trim, 0.66))
        with s.move(z=1.555, pitch=18):
            s.box((0, 0, 0), (0.28, 0.32, 0.03), "paint", "#26304a")
        return
    b = 0.012 if lod == 0 else 0
    s.box((0, 0, 0.03), (0.3, 0.32, 0.06), "paint", "#5a5f62", b)
    s.box((0, 0, 0.58), (0.26, 0.28, 1.04), "paint", dark, 0.02 if lod == 0 else 0)
    # the head: its face leans back from the hand to the eye
    side = [(-0.15, 1.05), (0.13, 1.05), (0.15, 1.08), (0.095, 1.49), (-0.15, 1.49)]
    if lod:
        across(s, side, -w / 2, w / 2, dark)
    else:
        ends = ((w / 2, 0.96), (w / 2 - 0.01, 1), (-w / 2 + 0.01, 1), (-w / 2, 0.96))
        s.loft([[(d * k, y, 1.27 + (z - 1.27) * k) for d, z in side] for y, k in ends],
               "paint", dark)  # fmt: skip
    lean = math.degrees(math.atan2(0.055, 0.41))
    with s.move(x=0.1225, z=1.285, pitch=-lean):
        g = 0.001 if lod == 0 else 0.002
        slab(s, sheet(0.27, 0.36, 0.015, lod, z=-0.18), [(g, 0), (g + 0.005, 0.002)], trim)
        g += 0.009
        lay(s, [rect(-0.105, 0.03, 0.105, 0.15)], g, "#1f2a30")  # the screen
        if lod == 0:
            lay(s, [rect(-0.095, 0.045, 0.095, 0.14)], g + 0.004, "#7f98a0")
            for i in range(12):
                key = (-0.1 + 0.034 * (i % 3), -0.03 - 0.03 * (i // 3))
                s.box((g, key[0] + 0.012, key[1] + 0.01), (0.008, 0.025, 0.021), "paint", "#d2d4d0")
            for y, z, c in ((0.05, -0.02, "#3f8d50"), (0.09, -0.02, "#b23a33")):
                slab(s, ring(0.013, 8, y, z), [(g - 0.003, 0), (g + 0.005, 0.002)], c)
            lay(
                s, [rect(0.025, -0.075, 0.115, -0.065), rect(0.03, -0.14, 0.11, -0.1)], g, "#24282b"
            )
        else:
            lay(s, [rect(-0.095, 0.045, 0.095, 0.14)], g + 0.005, "#7f98a0")
            lay(s, [rect(-0.1, -0.14, -0.005, -0.02)], g, "#a9aba9")
            lay(s, [rect(0.025, -0.14, 0.115, -0.065)], g, "#565c60")
    # the tray for the ticket, the door's lock and its edge
    s.box((0.134, 0, 0.94), (0.016, 0.15, 0.09), "paint", trim, 0.006 if lod == 0 else 0)
    lay(s, [rect(-0.055, 0.915, 0.055, 0.965)], 0.146, "#202427")
    s.box((0.133, 0, 0.47), (0.01, 0.23, 0.7), "paint", shade(dark, 1.18), 0.004 if lod == 0 else 0)
    if lod == 0:
        slab(s, ring(0.014, 10, 0.08, 0.6), [(0.137, 0), (0.145, 0.002)], trim)
    # the panel for the sun, on a short neck
    s.box((-0.02, 0, 1.51), (0.08, 0.08, 0.06), "paint", trim)
    with s.move(z=1.555, pitch=18):
        s.box((0, 0, 0), (0.28, 0.32, 0.022), "paint", trim)
        cells = 4 if lod == 0 else 1
        step = 0.3 / cells
        for i in range(cells):
            y = -0.15 + step * i
            o = [
                (-0.13, y + 0.002),
                (0.13, y + 0.002),
                (0.13, y + step - 0.002),
                (-0.13, y + step - 0.002),
            ]
            s.poly([(p, q, 0.0155) for p, q in o], "paint", "#1d2946")


def curve(z0, z1, r, steps):
    """The side of the mail box: (x, z) from the front foot up over the rounded head to the rear."""
    n = steps * 2
    a = [math.pi * i / n for i in range(n + 1)]
    return [(r, z0), *((r * math.cos(t), z1 - r + r * math.sin(t)) for t in a), (-r, z0)]


def across(s, side, y0, y1, colour, caps=True):
    """A body of one side outline (x, z), anticlockwise seen from the right, between two y."""
    s.loft([[(x, y, z) for x, z in side] for y in (y1, y0)], "paint", colour, caps)


def patch(s, line, out, y0, y1, colour, rim=True):
    """A panel that follows a side line [(x, z)] going up, `out` metres before it."""
    p = np.array(line, float)
    way = np.gradient(p, axis=0)
    way /= np.linalg.norm(way, axis=1)[:, None]
    q = p + np.stack([way[:, 1], -way[:, 0]], 1) * out
    rows = [[(x, y0, z), (x, y1, z)] for x, z in q]
    s.loft(rows, "paint", colour, caps=False, closed=False)
    if rim:
        for a, b, i in ((p, q, 0), (q, p, -1)):
            s.poly([(a[i][0], y0, a[i][1]), (a[i][0], y1, a[i][1]), (b[i][0], y1, b[i][1]),
                    (b[i][0], y0, b[i][1])], "paint", colour)  # fmt: skip
        s.loft([[(*v[:1], y0, v[1]), (*u[:1], y0, u[1])] for u, v in zip(q, p, strict=True)],
               "paint", colour, caps=False, closed=False)  # fmt: skip
        s.loft([[(*u[:1], y1, u[1]), (*v[:1], y1, v[1])] for u, v in zip(q, p, strict=True)],
               "paint", colour, caps=False, closed=False)  # fmt: skip


@prop("mailbox_street", most=SMALL, solid=(-0.3, -0.265, 0.3, 0.265, 1.27), reach=160)
def mailbox_street(s, lod):
    """The blue box for letters, with no mark on it: 1.27 high, 0.53 wide and 0.6 deep, its head
    rounded from front to rear between two flat sides, on four legs."""
    blue = "#24477f"
    n = (9, 4, 2)[lod]
    foot, top, r, w = 0.19, 1.27, 0.3, 0.53
    legs = [(x, y) for x in (-0.25, 0.25) for y in (-0.225, 0.225)]
    if lod == 2:
        side = curve(foot, top, r, n)  # open below, where no eye comes
        s.loft([[(x, y, z) for x, z in side] for y in (w / 2, -w / 2)], "paint", blue, closed=False)
        for i in (-1, 1):  # the two outer faces of each leg
            for j in (-1, 1):
                x, y = 0.275 * i, 0.25 * j
                a, b = (x, y - 0.05 * j), (x - 0.05 * i, y)
                for p, q in ((a, (x, y)), ((x, y), b)):
                    p, q = (p, q) if i * j > 0 else (q, p)
                    s.poly([(*p, 0), (*q, 0), (*q, foot), (*p, foot)], "paint", shade(blue, 0.88))
        return
    wall = 0.016
    inner = curve(foot + 0.004, top - 0.01, r - 0.01, n)
    across(s, inner, -w / 2 + wall, w / 2 - wall, blue, False)
    s.poly([(x, y, foot + 0.004) for x, y in ((-r, -w / 2), (-r, w / 2), (r, w / 2), (r, -w / 2))],
           "paint", shade(blue, 0.7))  # fmt: skip
    for y0, y1 in ((-w / 2, -w / 2 + wall), (w / 2 - wall, w / 2)):
        across(s, curve(foot, top, r, n), y0, y1, blue)
    for x, y in legs:
        if lod == 0:
            s.box((x, y, foot / 2 + 0.006), (0.045, 0.05, foot - 0.01), "paint", shade(blue, 0.9))
            s.box((x, y, 0.006), (0.075, 0.075, 0.012), "paint", shade(blue, 0.8))
        else:
            s.box((x, y, foot / 2), (0.045, 0.05, foot), "paint", shade(blue, 0.88))
    # the mouth: a door that is pulled down, on the curve of the front
    f = r - 0.01
    a = [math.radians(v) for v in np.linspace(2, 58, (8, 3)[lod])]
    mouth = [(f * math.cos(t), top - r + f * math.sin(t)) for t in a]
    patch(s, mouth, 0.012, -0.2, 0.2, shade(blue, 1.14), lod == 0)
    if lod == 0:
        lip = math.radians(47)
        at = (f + 0.034) * math.cos(lip), top - r + (f + 0.034) * math.sin(lip)
        s.tube([(at[0], -0.13, at[1]), (at[0], 0.13, at[1])], 0.009, "paint", "#a9adae", 8)
        for y in (-0.115, 0.115):
            root = (f + 0.005) * math.cos(lip), top - r + (f + 0.005) * math.sin(lip)
            s.tube([(root[0], y, root[1]), (at[0], y, at[1])], 0.007, "paint", "#a9adae", 6, False)
    # the door that the carrier opens, the card with the hours, the lock
    s.box((f + 0.004, 0, 0.55), (0.014, 0.42, 0.56), "paint", shade(blue, 1.08),
          0.005 if lod == 0 else 0)  # fmt: skip
    lay(s, [rect(-0.085, 0.63, 0.085, 0.77)], f + 0.016, "#dcdcd5")
    if lod == 0:
        rows = [
            rect(-0.07, 0.65 + 0.018 * i, 0.07 - 0.03 * (i % 2), 0.657 + 0.018 * i)
            for i in range(5)
        ]
        lay(s, [*rows, rect(-0.07, 0.742, 0.07, 0.758)], f + 0.02, "#5b6a86")
        slab(s, ring(0.016, 10, 0.17, 0.56), [(f + 0.011, 0), (f + 0.018, 0.002)], "#b4b7b6")
        for z in (0.36, 0.74):
            s.tube([(f + 0.008, -0.217, z), (f + 0.008, -0.217, z + 0.07)], 0.009, "paint", blue, 6)


@prop("newsbox", most=SMALL, solid=(-0.22, -0.25, 0.22, 0.25, 1.25), reach=160)
def newsbox(s, lod):
    """A box that sells newspapers, red, on a pedestal: 0.48 wide, 0.42 deep and 1.25 high, by eye
    from the common coin racks. The paper in its window bears no name."""
    red, dark = "#ab2a28", "#2b2c2e"
    w, low, top = 0.48, 0.46, 1.14
    side = [(0.2, low), (0.2, top - 0.05), (0.15, top), (-0.2, top), (-0.2, low)]
    if lod == 2:
        s.lathe([(0.268, 0), (0, 0.07)], "paint", dark, 4, turn=math.pi / 4)
        s.lathe([(0.07, 0.02), (0.07, low)], "paint", dark, 3)
        across(s, side, -w / 2, w / 2, red)
        lay(s, [rect(-0.18, 0.665, 0.18, 1.03)], 0.215, "#a5a19a")
        with s.move(x=0.03, y=0.12):
            o = [(0.09, -0.085), (0.09, 0.085), (-0.09, 0.085), (-0.09, -0.085)]
            s.loft([[(x, y, z) for x, y in o] for z in (top, 1.25)], "paint", shade(red, 0.9),
                   (False, True))  # fmt: skip
        return
    b = 0.01 if lod == 0 else 0
    s.box((0, 0, 0.02), (0.36, 0.4, 0.04), "paint", dark, b)
    s.box((0, 0, 0.25), (0.11, 0.11, 0.42), "paint", dark, b)
    if lod == 0:
        s.box((0, 0, low - 0.008), (0.3, 0.34, 0.024), "paint", dark)
        lip = [(x * 0.97, 0.8 + (z - 0.8) * 0.97) for x, z in side]
        rows = [(w / 2, lip), (w / 2 - 0.012, side), (-w / 2 + 0.012, side), (-w / 2, lip)]
        s.loft([[(x, y, z) for x, z in o] for y, o in rows], "paint", red)
    else:
        across(s, side, -w / 2, w / 2, red)
    # the door: a frame round the window, the paper behind it, a handle, a card under it
    door = sheet(0.43, 0.56, 0.02, lod, z=0.5)
    slab(s, door, [(0.199, 0), (0.21, 0.003)], shade(red, 1.12))
    pane = sheet(0.365, 0.315, 0.02, lod, z=0.715)
    lay(s, [pane], 0.214, "#1e2326")
    paper = rect(-0.155, 0.735, 0.155, 1.015)
    lay(s, [paper], 0.218, "#d3d0c5" if lod == 0 else "#b3b1a8")
    lay(s, [rect(-0.18, 0.545, 0.18, 0.665)], 0.215, "#e2e0d8")
    lay(s, [rect(-0.14, 0.82, 0.02, 0.925)], 0.222, "#75808a")
    lay(s, [rect(-0.18, 0.565, 0.18, 0.58), rect(-0.18, 0.63, 0.18, 0.645)], 0.219, red)
    if lod:
        lay(s, [rect(-0.14, 0.945, 0.12, 0.965)], 0.222, "#77756f")
    if lod == 0:
        rows = [rect(-0.14, 0.985, 0.14, 0.993), rect(-0.14, 0.945, 0.12, 0.965)]
        rows += [rect(0.035, 0.76 + 0.018 * i, 0.14, 0.767 + 0.018 * i) for i in range(9)]
        rows += [rect(-0.14, 0.76 + 0.018 * i, 0.02, 0.767 + 0.018 * i) for i in range(3)]
        lay(s, rows, 0.222, "#77756f")
        for y in (-0.08, 0.08):
            s.box((0.222, y, 1.045), (0.028, 0.012, 0.014), "paint", "#a9adae")
        s.tube([(0.24, -0.1, 1.045), (0.24, 0.1, 1.045)], 0.008, "paint", "#b4b7b6", 8)
    # the coin works on the head
    s.box((0.03, 0.12, 1.193), (0.18, 0.17, 0.114), "paint", shade(red, 0.9), b * 1.5)
    lay(s, [rect(0.055, 1.155, 0.185, 1.235)], 0.125, "#b5b8b6")
    if lod == 0:
        lay(s, [rect(0.15, 1.19, 0.156, 1.222), rect(0.075, 1.168, 0.11, 1.188)], 0.129, dark)
        slab(s, ring(0.012, 8, 0.092, 1.212), [(0.125, 0), (0.134, 0.002)], "#8b9092")


@prop("box_signal", most=SMALL, solid=(-0.225, -0.375, 0.225, 0.375, 1.4), reach=160)
def box_signal(s, lod):
    """The cabinet of a traffic signal: bare aluminium, 0.75 wide, 0.45 deep and 1.4 high (of the
    NEMA P kind, the smaller size) on a low concrete pad."""
    metal, pad = "#a5a9aa", "#a19d95"
    pad_h, d, w = 0.08, 0.41, 0.71
    s.box((0, 0, pad_h / 2), (0.45, 0.75, pad_h), "paint", pad, 0.012 if lod == 0 else 0)
    roof = [(0.225, 1.33), (0.225, 1.355), (0.17, 1.4), (-0.225, 1.385), (-0.225, 1.33)]
    s.box(
        (0, 0, (pad_h + 1.335) / 2), (d, w, 1.335 - pad_h), "paint", metal, 0.008 if lod == 0 else 0
    )
    across(s, roof, -0.375, 0.375, shade(metal, 1.05))
    if lod == 2:
        return
    f = d / 2
    b = 0.004 if lod == 0 else 0
    s.box((f + 0.005, 0, 0.72), (0.02, 0.64, 1.13), "paint", shade(metal, 1.06), b)
    g = f + 0.015
    # the small door for the police, the slits for air
    s.box((g + 0.004, -0.09, 1.1), (0.016, 0.24, 0.2), "paint", metal, b)
    slits = 9 if lod == 0 else 1
    for i in range(slits):
        z = 0.235 + 0.024 * i
        if lod:
            lay(s, [rect(-0.22, 0.225, 0.22, 0.44)], g + 0.005, shade(metal, 1.13))
        else:
            q = [(g + 0.011, z), (g + 0.002, z + 0.017)]
            s.poly([(q[0][0], -0.22, z), (q[0][0], 0.22, z), (q[1][0], 0.22, q[1][1]),
                    (q[1][0], -0.22, q[1][1])], "paint", metal)  # fmt: skip
            s.poly([(g + 0.002, 0.22, z - 0.005), (q[0][0], 0.22, z), (q[0][0], -0.22, z),
                    (g + 0.002, -0.22, z - 0.005)][::-1], "paint", "#4d5152")  # fmt: skip
    # the handle, turned down, on its round plate
    if lod == 0:
        slab(s, ring(0.034, 14, 0.24, 0.8), [(g, 0), (g + 0.01, 0.003)], shade(metal, 0.85))
        s.tube([(g + 0.005, 0.24, 0.8), (g + 0.04, 0.24, 0.8), (g + 0.045, 0.24, 0.68)], 0.0095,
               "paint", "#7c8183", 8)  # fmt: skip
        slab(s, ring(0.013, 10, 0.24, 0.89), [(g, 0), (g + 0.007, 0.002)], "#6f7476")
        slab(s, ring(0.01, 8, -0.0, 1.1), [(g + 0.012, 0), (g + 0.018, 0.002)], "#6f7476")
        for z in (0.24, 0.66, 1.08):  # the hinges
            s.tube([(f + 0.008, -0.335, z), (f + 0.008, -0.335, z + 0.13)], 0.009, "paint",
                   shade(metal, 0.9), 8)  # fmt: skip
        for turn in (90, -90):  # a lifting eye and a pressed panel on each side
            with s.move(turn=turn):
                s.box((w / 2 + 0.002, 0, 0.72), (0.012, 0.3, 0.95), "paint", metal, 0.004)
        for y in (-0.28, 0.28):
            s.box((0, y, 1.392), (0.05, 0.008, 0.03), "paint", shade(metal, 0.85))
    else:
        s.box((g + 0.015, 0.24, 0.74), (0.03, 0.022, 0.13), "paint", "#7c8183")


# ---- iron in the road ----
def bar(s, lod, x0, y0, x1, y1, z, colour):
    """A flat iron bar whose top is at `z`: its top, and near by its sides."""
    s.poly([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], "paint", colour)
    if lod:
        return
    c = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    long = (1, 3) if y1 - y0 > x1 - x0 else (0, 2)
    for i in long:
        (ax, ay), (bx, by) = c[i], c[(i + 1) % 4]
        s.poly(
            [(ax, ay, 0.002), (bx, by, 0.002), (bx, by, z), (ax, ay, z)],
            "paint",
            shade(colour, 0.7),
        )


@prop("hatch_storm", most=SMALL, solid=None, reach=60)
def hatch_storm(s, lod):
    """The iron grate of a storm drain, flat in the road with its rear edge (-x) at the curb: 0.6 m
    from the curb and 1.2 m along it, its slots across the flow so that no wheel falls in."""
    iron, deep = "#5b5651", "#17181a"
    w, h, rim = 0.3, 0.6, 0.04
    bars, wide = 21, 0.026
    gap = (2 * h - 2 * rim - bars * wide) / (bars + 1)
    ribs = (-0.1, 0.1)
    if lod == 2:
        o = [(-w, -h), (w, -h), (w, h), (-w, h)]
        i = [(-w + rim, -h + rim), (w - rim, -h + rim), (w - rim, h - rim), (-w + rim, h - rim)]
        s.loft([[(x, y, 0.012) for x, y in v] for v in (o, i)], "paint", iron, caps=False)
        open_ = (1 - bars * wide / (2 * h - 2 * rim)) * (1 - 2 * 0.03 / (2 * w - 2 * rim))
        s.poly([(x, y, 0.012) for x, y in i], "paint", mix(iron, deep, open_))
        return
    z = 0.012
    s.loft([[(x * (1 + (0.012 if k == 0 else 0)), y * (1 + (0.006 if k == 0 else 0)), q)
             for x, y in ((-w, -h), (w, -h), (w, h), (-w, h))] for k, q in ((0, 0), (1, z))],
           "paint", shade(iron, 0.85), caps=False)  # fmt: skip
    bar(s, lod, -w, -h, -w + rim, h, z, iron)
    bar(s, lod, w - rim, -h, w, h, z, iron)
    bar(s, lod, -w + rim, -h, w - rim, -h + rim, z, iron)
    bar(s, lod, -w + rim, h - rim, w - rim, h, z, iron)
    x, y = w - 0.01, h - 0.01
    s.poly([(-x, -y, 0.003), (x, -y, 0.003), (x, y, 0.003), (-x, y, 0.003)], "paint", deep)
    for i in range(bars):
        y = -h + rim + gap * (i + 1) + wide * (i + 0.5)
        bar(s, lod, -w + rim, y - wide / 2, w - rim, y + wide / 2, z, iron)
    for x in ribs:
        bar(s, lod, x - 0.015, -h + rim, x + 0.015, h - rim, z - 0.004, shade(iron, 0.9))


@prop("manhole", most=SMALL, solid=None, reach=60)
def manhole(s, lod):
    """A round cover of cast iron, 0.66 m (26 inches), in its frame ring of 0.74, worn blocks on it;
    10 mm high at most."""
    iron, worn, deep = "#4f4b47", "#66615b", "#201f1f"
    n = (40, 18, 12)[lod]
    turn = math.pi / n
    if lod == 2:
        s.lathe(
            [(0.376, 0), (0.37, 0.009), (0, 0.009)], "paint", mix(iron, worn, 0.42), n, turn=turn
        )
        return
    ring_ = [(0.37, 0), (0.365, 0.007), (0.337, 0.007), (0.336, 0.003)]
    s.lathe(ring_[: 4 - lod], "paint", worn, n, turn=turn)
    groove = [(0.337, 0.007), (0.328, 0.006)] if lod else [(0.336, 0.003), (0.33, 0.003)]
    s.lathe(groove, "paint", deep, n, turn=turn)
    s.lathe([(0.33, 0.003), (0.328, 0.006), (0, 0.006)][lod:], "paint", iron, n, turn=turn)
    # rings of raised blocks
    for r0, r1, k in ((0.245, 0.305, 18), (0.165, 0.225, 12), (0.085, 0.145, 7)):
        if lod:
            # an unbroken ring in the mean colour of its blocks
            tone = mix(iron, worn, 0.74)
            s.lathe([(r1, 0.0098), (r0, 0.0098)], "paint", tone, {18: 18, 12: 12, 7: 9}[k])
            continue
        for i in range(k):
            a0, a1 = (2 * math.pi * (i + e) / k for e in (0.1, 0.9))
            top = [(r0, a0), (r1, a0), (r1, a1), (r0, a1)]
            o = [(r * math.cos(t), r * math.sin(t)) for r, t in top]
            s.loft([[(x, y, z) for x, y in o] for z in (0.006, 0.01)], "paint", worn, (False, True))
    if lod == 0:
        for y in (-0.316, 0.316):  # the two holes for the hook
            s.poly([(p, y + q, 0.0095) for p, q in ring(0.009, 8)], "paint", deep)
        s.lathe([(0.05, 0.006), (0.048, 0.01), (0, 0.01)], "paint", worn, 14)
