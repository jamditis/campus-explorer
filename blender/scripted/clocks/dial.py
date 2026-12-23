"""The clocks on the campus's towers, as flat shapes: dials and hands. Pure (no Blender).

A shape is a sheet in the plane of its dial: x to the right as the dial is read, y up, the axis of
the hands at (0, 0), in metres. A sheet is a dict: `verts`, `faces` (convex, anticlockwise; faces
that meet share their vertices, so a sheet has no crack and nothing lies twice), `colour`, `front`
(metres off the wall) and `back` (how far its sides reach back; None: no sides). `outer_back` is
for the sides on the outline of the whole dial. A hand is drawn as it stands at twelve.

The proportions are parts of the dial's outer radius, read off photographs (footprint.json names
them): `roman` off one that sees University Hall's north dial almost squarely, `bars` off one of the
NJ Transit deck's tower. Where the letters of a numeral stand is the mean of two photographs. The
distances off the wall are the mean of what the shadows of dial and hands tell in a third and of how
far beside the middle of the dial the first two see the hands (`roman`), or come from the same fit
as the dial (`bars`).
"""

import math

HOURS = ("I", "II", "III", "IIII", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII")
BAR = 0.042  # a thick stroke of a numeral
FINE = (0.015, 0.018)  # the thin stroke of a V and of an X
# between two letters of a numeral, and after the first one of these (even below 0 the thin stroke
# of the V ends short of the I)
GAP, SPACE = 0.014, {"VI": 0.004, "VII": -0.004, "VIII": -0.004, "IX": 0.02}
# how far a numeral stands off its hour, clockwise: the eleven leans well toward the ten
SHIFT = {"V": 0.005, "VI": -0.003, "VII": 0.008, "VIII": 0.002, "IX": -0.002, "XI": -0.036,
         "XII": -0.008}  # fmt: skip
# a V: the middle of its thick and of its thin stroke, at the inner and at the outer end
V_THICK, V_THIN = (0.0015, -0.0525), (0.0115, 0.06)
V_FOOT = 0.56  # how far in the thin stroke of a V points (it ends on the thick one)
X_THICK, X_THIN = (0.0445, -0.0445), (-0.064, 0.064)
WIDTH = {"I": BAR, "V": 0.146, "X": 0.146}

STYLES = {
    "roman": {  # a skeleton: rings, minute marks and numerals, the wall between them
        "rim": (0.947, 1.0),
        "track": (0.8405, 0.872),  # the numerals end on it, the minute marks start on it
        "ring": (0.5025, 0.545),
        "mark": 0.0365,
        "hub": 0.075,
        "depth": (0.02, 0.05),
        # (along the hand, half its width); the tail is behind the axis
        "hour": [(-0.29, 0), (-0.265, 0.062), (-0.2, 0.048), (-0.1, 0.04), (0.13, 0.054),
                 (0.25, 0.034), (0.36, 0.021), (0.385, 0.024), (0.42, 0.046), (0.45, 0.058),
                 (0.48, 0.052), (0.52, 0.032), (0.56, 0.014), (0.6, 0)],
        "minute": [(-0.29, 0), (-0.265, 0.062), (-0.2, 0.048), (-0.1, 0.04), (0.1, 0.051),
                   (0.3, 0.035), (0.5, 0.025), (0.62, 0.021), (0.67, 0.025), (0.7, 0.04),
                   (0.735, 0.0515), (0.76, 0.047), (0.8, 0.03), (0.84, 0.014), (0.885, 0)],
        "hour_depth": (0.108, 0.12),
        "minute_depth": (0.198, 0.21),
    },
    "bars": {  # a white face in a black drum, a bar for each hour
        "rim": (0.932, 1.0),
        "bar": (0.617, 0.873),
        "heavy": 0.0734,  # twelve, three, six and nine
        "light": 0.032,
        "hub": 0.0,
        "depth": (0.0, 0.165),
        "face": 0.155,
        "hour": [(-0.19, 0.0464), (-0.02, 0.0464), (0.0, 0.0329), (0.531, 0.0329)],
        "minute": [(-0.287, 0.0337), (0.793, 0.0329)],
        "hour_depth": (0.176, 0.185),
        "minute_depth": (0.22, 0.229),
    },
}  # fmt: skip
ARBOR = 0.028  # the axle behind the hands


class Sheet:
    """Collects faces; corners at the same place are one vertex."""

    def __init__(self, colour, front, back=None, outer_back=None):
        self.out = dict(verts=[], faces=[], colour=colour, front=front, back=back)
        if outer_back is not None:
            self.out["outer_back"] = outer_back
        self.at = {}

    def add(self, *pts):
        """One convex face, its corners in either order; without area it is an error."""
        a = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(pts, pts[1:] + pts[:1], strict=True)) / 2
        if abs(a) < 1e-9:
            raise ValueError(f"a face without area: {pts}")
        ids = []
        for x, y in pts if a > 0 else pts[::-1]:
            key = (round(x, 7), round(y, 7))
            if key not in self.at:
                self.at[key] = len(self.out["verts"])
                self.out["verts"].append((x, y))
            ids.append(self.at[key])
        self.out["faces"].append(tuple(ids))

    def band(self, inner, outer):
        """The ring between two closed lines round the axis, each a list of points."""
        inner, outer = (sorted(line, key=_angle) for line in (inner, outer))
        n, m = len(inner), len(outer)
        # start where the outer line has a point nearest the inner line's first one
        s = min(range(m), key=lambda k: abs(_turn(_angle(outer[k]) - _angle(inner[0]))))
        i = j = 0
        while i < n or j < m:
            p, q = inner[i % n], outer[(s + j) % m]
            p1, q1 = inner[(i + 1) % n], outer[(s + j + 1) % m]
            if j == m or (i < n and _turn(_angle(p1) - _angle(q1)) < 0):
                self.add(p, p1, q)
                i += 1
            else:
                self.add(p, q1, q)
                j += 1


def _angle(p):
    """Clockwise from twelve, 0 to 2 pi."""
    return math.atan2(p[0], p[1]) % (2 * math.pi)


def _turn(a):
    """The same angle between -pi and pi."""
    return (a + math.pi) % (2 * math.pi) - math.pi


def _spin(p, a):
    """The point turned clockwise by `a` radians."""
    c, s = math.cos(a), math.sin(a)
    return (p[0] * c + p[1] * s, p[1] * c - p[0] * s)


def _circle(r, n):
    return [_spin((0.0, r), 2 * math.pi * k / n) for k in range(n)]


def _fill(points, r, step):
    """The points on the circle r with more between them wherever they lie more than `step` radians
    apart."""
    points = sorted(points, key=_angle)
    out = []
    for p, q in zip(points, points[1:] + points[:1], strict=True):
        a, gap = _angle(p), (_angle(q) - _angle(p)) % (2 * math.pi)
        n = math.ceil(gap / step - 1e-9)
        out += [p, *(_spin((0.0, r), a + gap * k / n) for k in range(1, n))]
    return out


def _on(p, q, r):
    """Where the straight line from p through q leaves the circle r."""
    d = (q[0] - p[0], q[1] - p[1])
    a, b = d[0] ** 2 + d[1] ** 2, p[0] * d[0] + p[1] * d[1]
    t = (-b + math.sqrt(b * b - a * (p[0] ** 2 + p[1] ** 2 - r * r))) / a
    return (p[0] + d[0] * t, p[1] + d[1] * t)


def _cross(p, q, a, b):
    """Where the lines p q and a b cross."""
    ux, uy, vx, vy = q[0] - p[0], q[1] - p[1], b[0] - a[0], b[1] - a[1]
    t = ((a[0] - p[0]) * vy - (a[1] - p[1]) * vx) / (ux * vy - uy * vx)
    return (p[0] + ux * t, p[1] + uy * t)


def _stroke(x_in, x_out, width, r_in, r_out, y_in=None):
    """The left and the right side of a stroke from the circle r_in to the circle r_out, each as its
    (inner, outer) end. Its middle is at x_in on the inner circle (or at the height y_in) and at
    x_out on the outer one."""
    sides = []
    for d in (-width / 2, width / 2):
        a, b = (x_in + d, y_in or r_in), (x_out + d, r_out)
        sides.append((_on(a, b, r_in), _on(a, b, r_out)))
    return sides


def _letters(word):
    """(letter, x of its middle) for each letter of a numeral, which stands even about its hour but
    for its SHIFT."""
    gaps = [GAP] * (len(word) - 1) + [0.0]
    if word in SPACE:
        gaps[0] = SPACE[word]
    x = SHIFT.get(word, 0.0) - (sum(WIDTH[c] for c in word) + sum(gaps)) / 2
    out = []
    for c, gap in zip(word, gaps, strict=True):
        out.append((c, x + WIDTH[c] / 2))
        x += WIDTH[c] + gap
    return out


def _numeral(word, r_in, r_out):
    """Faces of an upright numeral between two circles, and its corners on each circle."""
    faces, low, high = [], [], []

    def ends(*sides):
        for a, b in sides:
            low.append(a)
            high.append(b)

    for c, x in _letters(word):
        if c == "I":
            (a, b), (d, e) = _stroke(x, x, BAR, r_in, r_out)
            faces.append((a, d, e, b))
            ends((a, b), (d, e))
            continue
        thick = V_THICK if c == "V" else X_THICK
        (a, b), (d, e) = _stroke(x + thick[0], x + thick[1], BAR, r_in, r_out)
        ends((a, b), (d, e))
        if c == "V":  # the thin stroke ends on the thick one's right side
            thin = _stroke(x + V_THIN[0], x + V_THIN[1], FINE[0], r_in, r_out, V_FOOT)
            (_, p), (_, q) = thin
            u, v = _cross(*thin[0], d, e), _cross(*thin[1], d, e)
            faces += [(a, d, v, u, e, b), (u, v, q, p)]
            high += [p, q]
        else:  # the thin stroke is cut in two by the thick one
            thin = _stroke(x + X_THIN[0], x + X_THIN[1], FINE[1], r_in, r_out)
            (s, p), (t, q) = thin
            u, v = _cross(s, p, d, e), _cross(t, q, d, e)
            m, n = _cross(s, p, a, b), _cross(t, q, a, b)
            faces += [(a, d, v, u, e, b, m, n), (u, v, q, p), (s, t, n, m)]
            ends((s, p), (t, q))
    return faces, low, high


def _roman(st):
    r = st["ring"], st["track"], st["rim"]
    sheet = Sheet("black", st["depth"][1], st["depth"][0])
    low, high = [], []
    for h, word in enumerate(HOURS, 1):
        a = math.radians(30 * h)
        faces, lo, hi = _numeral(word, r[0][1], r[1][0])
        for f in faces:
            sheet.add(*(_spin(p, a) for p in f))
        low += [_spin(p, a) for p in lo]
        high += [_spin(p, a) for p in hi]
    marks_in, marks_out = [], []
    for k in range(60):
        a, w = math.radians(6 * k), st["mark"] / 2
        q = [(x, math.sqrt(s * s - w * w)) for s, x in ((r[1][1], -w), (r[1][1], w),
                                                       (r[2][0], w), (r[2][0], -w))]  # fmt: skip
        q = [_spin(p, a) for p in q]
        sheet.add(*q)
        marks_in += q[:2]
        marks_out += q[2:]
    step = math.radians(6)
    sheet.band(_circle(r[0][0], 48), _fill(low, r[0][1], step))
    sheet.band(_fill(high, r[1][0], step), marks_in)
    sheet.band(marks_out, _circle(r[2][1], 72))
    return [sheet.out]


def _bars(st):
    (r0, r1), rim = st["bar"], st["rim"]
    white, bars = Sheet("white", st["face"]), Sheet("black", st["face"])
    edge = Sheet("black", st["depth"][1], st["face"], st["depth"][0])
    boxes = []
    for h in range(12):
        w = (st["light"] if h % 3 else st["heavy"]) / 2
        q = [_spin(p, math.radians(30 * h)) for p in ((-w, r0), (w, r0), (w, r1), (-w, r1))]
        boxes.append(q)
        bars.add(*q)
    inner = [p for q in boxes for p in q[:2]]
    for p, q in zip(inner, inner[1:] + inner[:1], strict=True):
        white.add((0.0, 0.0), p, q)
    for p, q in zip(boxes, boxes[1:] + boxes[:1], strict=True):  # between two bars
        white.add(p[1], p[2], q[3], q[0])
    line = _circle(rim[0], 72)
    white.band([p for q in boxes for p in (q[3], q[2])], line)
    edge.band(line, _circle(rim[1], 72))
    return [white.out, bars.out, edge.out]


def _scaled(sheet, radius):
    return dict(sheet, verts=[(x * radius, y * radius) for x, y in sheet["verts"]])


def dial(style, radius):
    """The sheets of a dial of `radius` metres, without its hands."""
    make = {"roman": _roman, "bars": _bars}[style]
    return [_scaled(s, radius) for s in make(STYLES[style])]


def hand(style, which, radius):
    """The 'hour' or 'minute' hand of a dial of `radius` metres, standing at twelve."""
    st = STYLES[style]
    line, hub = list(st[which]), st["hub"]
    if hub:  # the hub is a disc: where it is wider than the hand, the outline follows it
        line = [p for p in line if abs(p[0]) >= hub]
        k = next(i for i, p in enumerate(line) if p[0] > 0)
        turns = [math.radians(d) for d in range(-60, 61, 20)]
        line[k:k] = [(hub * math.sin(t), hub * math.cos(t)) for t in turns]
    back, front = st[f"{which}_depth"]
    sheet = Sheet("black", front, back)
    for (y, w), (y1, w1) in zip(line, line[1:], strict=False):
        f = [(-w, y), (w, y)] if w else [(0.0, y)]
        sheet.add(*f, *([(w1, y1), (-w1, y1)] if w1 else [(0.0, y1)]))
    return _scaled(sheet.out, radius)


def arbor(style, radius):
    """The axle from the wall to the back of the minute hand: its sides are all one sees."""
    sheet = Sheet("black", STYLES[style]["minute_depth"][0], 0.0)
    sheet.add(*_circle(ARBOR, 10))
    return _scaled(sheet.out, radius)


def rim(sheet):
    """The edges round a sheet and its holes, as vertex pairs in the order of their face."""
    edges = {(a, b) for f in sheet["faces"] for a, b in zip(f, f[1:] + f[:1], strict=True)}
    return [e for e in edges if e[::-1] not in edges]


def side_back(sheet, edge):
    """How far back the side on an edge of rim() reaches, or None where the sheet has no side."""
    if "outer_back" in sheet:
        far = max(math.hypot(*v) for v in sheet["verts"])
        if all(math.hypot(*sheet["verts"][i]) > 0.999 * far for i in edge):
            return sheet["outer_back"]
    return sheet["back"]


def triangles(sheet):
    """How many triangles the sheet has once it is drawn, its sides included."""
    sides = sum(2 for e in rim(sheet) if side_back(sheet, e) is not None)
    return sum(len(f) - 2 for f in sheet["faces"]) + sides


def placer(centre, facing):
    """Function from a dial's (x, y, metres off the wall) to model space, for a dial with its middle
    on the wall at `centre` that faces the compass direction `facing` (degrees from grid north)."""
    a = math.radians(facing)
    n = (math.sin(a), math.cos(a))

    def place(x, y, off=0.0):  # the reader looks against n: their right hand is (-n_y, n_x)
        return (centre[0] - n[1] * x + n[0] * off, centre[1] + n[0] * x + n[1] * off, centre[2] + y)

    return place
