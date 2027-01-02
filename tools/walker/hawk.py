"""The red hawk: our own design, after the red-tailed hawk that lives on the campus (a brown back, a
pale streaked breast,
a brick red tail). Made in code from simple shapes on the walkers' joints; no mascot's picture, logo
or costume was used.

Every shape is a list of faces: (part, colour name, corner points, corner weights by bone). Pure but
for mathutils.
"""

from math import cos, pi, sin

from mathutils import Vector

TAU = 2 * pi


def mix(stops, t):
    """Weights between the two of `stops` [(place, bone)] on either side of t."""
    if t <= stops[0][0]:
        return {stops[0][1]: 1.0}
    for (a, one), (b, two) in zip(stops, stops[1:], strict=False):
        if t <= b:
            k = (t - a) / (b - a)
            k = k * k * (3 - 2 * k)
            return {one: 1 - k, two: k} if one != two else {one: 1.0}
    return {stops[-1][1]: 1.0}


TRUNK = [
    (0.9, "hips"),
    (1.03, "spine1"),
    (1.18, "spine2"),
    (1.36, "spine3"),
    (1.46, "spine3"),
    (1.55, "neck"),
    (1.63, "head"),
]


def trunk(p):
    return mix(TRUNK, p.z)


def arm(side):
    s = 1 if side == "L" else -1
    stops = [
        (0.07, "spine3"),
        (0.16, f"shoulder.{side}"),
        (0.22, f"arm.{side}"),
        (0.3, f"arm.{side}"),
        (0.37, f"forearm.{side}"),
        (0.53, f"forearm.{side}"),
        (0.6, f"hand.{side}"),
    ]
    return lambda p: mix(stops, s * p.x)


def leg(side):
    stops = [
        (0.04, f"foot.{side}"),
        (0.1, f"shin.{side}"),
        (0.45, f"shin.{side}"),
        (0.6, f"thigh.{side}"),
        (0.8, f"thigh.{side}"),
        (0.95, "hips"),
    ]
    return lambda p: mix(stops, p.z)


def rings(part, colour, loops, weigh, caps=(True, True)):
    """A skin over closed loops of points, all with the same count. `colour`: a name, or a function
    of the face's middle.
    """
    faces = []

    def add(pts):
        mid = sum(pts, Vector()) / len(pts)
        faces.append(
            (part, colour(mid) if callable(colour) else colour, pts, [weigh(p) for p in pts])
        )

    n = len(loops[0])
    for a, b in zip(loops, loops[1:], strict=False):
        for i in range(n):
            j = (i + 1) % n
            add([a[i], a[j], b[j], b[i]])
    if caps[0]:
        c = sum(loops[0], Vector()) / n
        for i in range(n):
            add([c, loops[0][(i + 1) % n], loops[0][i]])
    if caps[1]:
        c = sum(loops[-1], Vector()) / n
        for i in range(n):
            add([c, loops[-1][i], loops[-1][(i + 1) % n]])
    return faces


def oval(c, u, v, ru, rv, n):
    return [
        Vector(c) + Vector(u) * (ru * cos(TAU * i / n)) + Vector(v) * (rv * sin(TAU * i / n))
        for i in range(n)
    ]


def tube(part, colour, path, radii, weigh, n=8, flat=1.0, caps=(True, True)):
    """A round limb along `path`."""
    loops = []
    for i, p in enumerate(path):
        d = (Vector(path[min(i + 1, len(path) - 1)]) - Vector(path[max(i - 1, 0)])).normalized()
        u = d.cross(Vector((0, 1, 0)) if abs(d.y) < 0.8 else Vector((1, 0, 0))).normalized()
        v = d.cross(u).normalized()
        loops.append(oval(p, u, v, radii[i], radii[i] * flat, n))
    return rings(part, colour, loops, weigh, caps)


def feather(
    part,
    colours,
    root,
    along,
    normal,
    length,
    width,
    weigh,
    curl=0.0,
    steps=4,
    keel=0.12,
    ends=None,
):
    """One feather: a leaf with a raised shaft. `colours`: a list along its length. `curl` bends its
    tip down the normal. `ends`: the weights of its tip, if another bone draws that out.
    """
    along, normal = Vector(along).normalized(), Vector(normal)
    normal = (normal - along * normal.dot(along)).normalized()
    side = along.cross(normal)
    rows = []
    for i in range(steps + 1):
        t = i / steps
        w = (
            width
            / 2
            * (0.5 + 0.7 * t if t < 0.6 else 0.92 * (1 - ((t - 0.6) / 0.4) ** 2.2) ** 0.5 + 0.0)
        )
        c = Vector(root) + along * (length * t) - normal * (curl * length * t * t)
        lift = normal * (keel * w)
        rows.append((c - side * w, c + lift, c + side * w))
    faces, of = [], weigh(Vector(root)) if callable(weigh) else weigh
    for i in range(steps):
        a, b = rows[i], rows[i + 1]
        col = colours[min(len(colours) - 1, i * len(colours) // steps)]
        for k in (0, 1):
            pts = [a[k], a[k + 1], b[k + 1], b[k]]
            if (pts[2] - pts[3]).length < 1e-5:
                pts = pts[:3]
            ws = [of] * len(pts)
            if ends:
                near, far = (lean(of, ends, (i + j) / steps) for j in (0, 1))
                ws = [near, near, far, far][: len(pts)]
            faces.append((part, col, pts, ws))
    return faces


def lean(a, b, t):
    """Weights `t` of the way from `a` to `b`."""
    return {k: a.get(k, 0) * (1 - t) + b.get(k, 0) * t for k in {**a, **b}}


def fan(k):
    """The weights of a tail feather at `k`, -1 (right) to 1 (left)."""
    return {"tail": 1 - abs(k), f"fan.{'L' if k > 0 else 'R'}": abs(k)}


# the trunk: height, middle (y), half width, half depth
BODY = [
    (0.67, -0.02, 0.08, 0.08),
    (0.72, -0.025, 0.145, 0.135),
    (0.81, -0.035, 0.193, 0.178),
    (0.92, -0.045, 0.211, 0.195),
    (1.02, -0.055, 0.216, 0.2),
    (1.12, -0.06, 0.214, 0.198),
    (1.24, -0.06, 0.205, 0.185),
    (1.34, -0.05, 0.185, 0.16),
    (1.43, -0.045, 0.15, 0.135),
    (1.51, -0.045, 0.115, 0.115),
    (1.58, -0.05, 0.1, 0.105),
]


def section(z, body=BODY):
    for a, b in zip(body, body[1:], strict=False):
        if z <= b[0]:
            k = max(0, (z - a[0]) / (b[0] - a[0]))
            return [a[i] + (b[i] - a[i]) * k for i in range(1, 4)]
    return body[-1][1:]


def on_body(turn, z, out=0.0, body=BODY):
    """A point of the trunk's skin and the way out of it there; turn 0 is the front."""
    cy, rx, ry = section(z, body)
    n = Vector((sin(turn) / rx, -cos(turn) / ry, 0)).normalized()
    return Vector((sin(turn) * rx, cy - cos(turn) * ry, z)) + n * out, n


def plumage():
    """Rows of feathers over the trunk, each row over the one below."""
    out, rows = [], 15
    for r in range(rows):
        z = 0.81 + r * (1.5 - 0.81) / (rows - 1)
        cy, rx, ry = section(z)
        count = max(10, round(TAU * (rx + ry) / 2 / 0.078))
        for i in range(count):
            turn = TAU * (i + 0.5 * (r % 2)) / count
            front = cos(turn)
            p, n = on_body(turn, z, 0.004)
            down = Vector((0, 0, -1)) + n * 0.16
            pick = (i * 7 + r * 5) % 4
            if front > 0.35:  # the breast: cream, a belt of dark streaks low on it, as the bird has
                cols = ["cream"]
                if (0.95 < z < 1.18 and pick != 1) or (z < 1.36 and pick == 0):
                    out += feather(
                        "streak",
                        ["streak"],
                        p + n * 0.012 + Vector((0, 0, -0.045)),
                        down,
                        n,
                        0.036 + 0.007 * pick,
                        0.02 + 0.004 * pick,
                        trunk,
                        curl=0.1,
                        steps=3,
                    )
            elif front > -0.05:
                cols = ["rust", "rust", "cream" if pick == 1 else "rust", "tan"]
            else:
                cols = [
                    "bark",
                    "bark",
                    "umber" if pick % 2 else "bark",
                    "tan" if pick == 1 else "umber",
                ]
            out += feather("plumage", cols, p, down, n, 0.105, 0.088, trunk, curl=0.1)
    return out


def head():
    out, n = [], 18
    c = Vector((0, -0.06, 1.7))
    loops = []
    for i in range(1, 11):
        a = pi * i / 11
        z, r = -cos(a), sin(a)
        ry = 0.158 * r * (1.0 + 0.05 * (z < 0))
        loop = oval(
            c + Vector((0, 0.012 * z, 0.132 * z * (0.86 if z > 0 else 1.1))),
            (1, 0, 0),
            (0, 1, 0),
            0.128 * r,
            ry,
            n,
        )
        loops.append(loop)

    def shade(p):
        if p.y > -0.03 or p.z > 1.745:
            return "bark" if p.z < 1.79 else "umber"
        if p.z < 1.665 and abs(p.x) < 0.075:
            return "cream"
        return "rust"

    out += rings("head", shade, loops, trunk)
    # nape and crown: short feathers that lie back
    for r in range(6):
        a = -0.2 + r * 0.42
        count = 7 if r in (0, 5) else 9
        for i in range(count):
            s = (i - (count - 1) / 2) / ((count - 1) / 2) * (1.15 if r else 0.8)
            nrm = Vector(
                (sin(s) * 0.95, -cos(s) * cos(a + 0.75) if r < 2 else cos(s) * sin(a - 0.35), 0)
            )
            nrm.z = max(0.0, 1.0 - abs(nrm.x) - abs(nrm.y)) + (0.35 if r < 3 else 0.05)
            nrm.normalize()
            p = c + Vector((nrm.x * 0.126, nrm.y * 0.156, nrm.z * 0.114))
            back = Vector((0, 1, 0)) * max(0.15, nrm.z) + Vector((0, 0, -1)) * (1 - nrm.z)
            crest = 0.1 if r < 4 else 0.085
            out += feather(
                "crown",
                ["bark", "umber" if (i + r) % 3 else "rust"],
                p,
                back,
                nrm,
                crest,
                0.07,
                trunk,
                curl=0.03,
                steps=3,
            )
    for sx in (-1, 1):
        # the heavy brow that gives a hawk its look, the eye under it
        out += tube(
            "brow",
            "umber",
            [
                (sx * 0.045, -0.212, 1.728),
                (sx * 0.085, -0.185, 1.752),
                (sx * 0.118, -0.125, 1.768),
                (sx * 0.126, -0.07, 1.768),
            ],
            [0.011, 0.018, 0.017, 0.006],
            trunk,
            n=6,
            flat=0.7,
        )
        eye = Vector((sx * 0.092, -0.158, 1.722))
        way = Vector((sx * 0.72, -0.69, 0.03)).normalized()
        out += ball("eye", "amber", eye, 0.026, trunk)
        out += ball("eye", "pupil", eye + way * 0.0135, 0.0168, trunk)
    # the beak: yellow at its root, a dark hook at its end
    path = [
        (0, -0.19, 1.7),
        (0, -0.225, 1.702),
        (0, -0.258, 1.692),
        (0, -0.284, 1.668),
        (0, -0.293, 1.64),
        (0, -0.287, 1.618),
    ]
    loops = []
    for i, p in enumerate(path):
        t = i / (len(path) - 1)
        d = (Vector(path[min(i + 1, 5)]) - Vector(path[max(i - 1, 0)])).normalized()
        up = Vector((1, 0, 0)).cross(d)
        r = 0.05 * (1 - t) ** 0.8 + 0.003
        loops.append(oval(p, (1, 0, 0), up, r * 0.82, r, 10))
    out += rings("beak", lambda p: "beak" if p.y > -0.255 else "horn", loops, trunk)
    out += tube(
        "beak",
        "beak",
        [(0, -0.17, 1.662), (0, -0.22, 1.66), (0, -0.252, 1.65)],
        [0.034, 0.024, 0.008],
        trunk,
        n=8,
        flat=0.55,
    )
    return out


def ball(part, colour, c, r, weigh, n=10, m=6):
    loops = [
        oval(
            Vector(c) + Vector((0, 0, -r * cos(pi * i / m))),
            (1, 0, 0),
            (0, 1, 0),
            r * sin(pi * i / m),
            r * sin(pi * i / m),
            n,
        )
        for i in range(1, m)
    ]
    return rings(part, colour, loops, weigh)


def wing(side):
    """An arm that is a wing: when it hangs, its long feathers lie back along the body."""
    s, w = (1 if side == "L" else -1), arm(side)
    out = tube(
        "wing",
        "bark",
        [
            (s * x, y, z)
            for x, y, z in (
                (0.08, -0.045, 1.4),
                (0.15, -0.055, 1.425),
                (0.24, -0.06, 1.428),
                (0.33, -0.06, 1.428),
                (0.45, -0.07, 1.43),
                (0.57, -0.08, 1.43),
                (0.64, -0.085, 1.43),
                (0.7, -0.087, 1.43),
            )
        ],
        [0.085, 0.082, 0.066, 0.056, 0.05, 0.036, 0.03, 0.012],
        w,
        n=10,
    )
    up = Vector((0, 0, 1))
    # long feathers: ten along the lower arm and the hand, then two rows of coverts over them, above
    # and below the arm
    for i in range(11):
        t = i / 10
        x = 0.27 + 0.4 * t
        way = Vector((s * (0.55 + 0.75 * t), 1.0 - 0.62 * t, 0))
        long = 0.25 + 0.1 * sin(pi * min(1, t * 0.9)) - 0.05 * max(0, 1 - i / 4)
        out += feather(
            "flight",
            # the inner ones lie against the back when the arm hangs: no dark tips there
            ["bark", "umber", "bark", "umber", "night" if i > 3 else "bark"],
            (s * x, -0.05 - 0.035 * t, 1.42 - 0.0015 * i),
            way,
            up,
            long,
            0.085,
            w,
            curl=0.04,
            steps=5,
            keel=0.05,
            ends={f"quill.{side}" if i < 7 else f"tip.{side}": 1.0},
        )
    for row, (lift, long, wide) in enumerate(((0.02, 0.17, 0.08), (0.037, 0.11, 0.075))):
        for sign, tone in ((1, ["bark", "rust"]), (-1, ["tan", "cream"])):
            for i in range(9 - row):
                t = i / (8 - row)
                x = 0.16 + 0.44 * t
                r = 0.062 - 0.03 * t
                way = Vector((s * (0.6 + 0.5 * t), 0.9 - 0.4 * t, 0))
                out += feather(
                    "covert",
                    tone,
                    (s * x, -0.055 - 0.03 * t + 0.01 * row, 1.428 + sign * (r * 0.55 + lift * 0.4)),
                    way,
                    up * sign,
                    long,
                    wide,
                    w,
                    curl=0.08,
                    steps=3,
                )
    # shoulder feathers cover the joint
    for i in range(12):
        a = TAU * i / 12
        d = Vector((0, cos(a), sin(a)))
        out += feather(
            "covert",
            ["bark", "umber" if i % 2 else "bark"] if d.y > -0.4 else ["rust", "rust"],
            Vector((s * 0.1, -0.05, 1.41)) + d * 0.083,
            Vector((s, 0, 0)) + d * 0.02,
            d,
            0.13,
            0.085,
            w,
            curl=0.12,
            steps=3,
        )
    for k in (-1, -0.5, 0, 0.5, 1):  # the finger feathers
        ends = {f"tip.{side}": 1 - abs(k), f"{'aft' if k > 0 else 'fore'}.{side}": abs(k)}
        out += feather(
            "flight",
            ["umber", "night"],
            (s * 0.62, -0.085 + 0.012 * k, 1.43 - 0.001 * k),
            (s, 0.28 * k + 0.1, 0),
            up,
            0.18 - 0.03 * abs(k),
            0.042,
            w,
            steps=3,
            ends=ends,
        )
    return out


def limb(side):
    """A feathered thigh, a bare yellow shank, four toes with claws. Flat soles."""
    s, w = (1 if side == "L" else -1), leg(side)
    out = tube(
        "thigh",
        lambda p: "tan" if p.y < -0.06 else "rust",
        [
            (s * 0.105, -0.045, 0.93),
            (s * 0.118, -0.05, 0.84),
            (s * 0.122, -0.06, 0.72),
            (s * 0.122, -0.07, 0.6),
            (s * 0.122, -0.072, 0.48),
            (s * 0.12, -0.068, 0.37),
            (s * 0.12, -0.058, 0.27),
        ],
        [0.1, 0.122, 0.133, 0.13, 0.112, 0.08, 0.036],
        w,
        n=14,
    )
    for r in range(6):
        z = 0.8 - r * 0.085
        rad = (0.126, 0.134, 0.134, 0.126, 0.11, 0.084)[r]
        cy = (-0.053, -0.06, -0.067, -0.071, -0.072, -0.068)[r]
        for i in range(10):
            a = TAU * (i + 0.5 * (r % 2)) / 10
            n = Vector((sin(a), -cos(a), 0))
            tone = ["cream", "tan"] if n.y < -0.2 else ["rust", "bark" if i % 2 else "rust"]
            out += feather(
                "trousers",
                tone,
                Vector((s * 0.12, cy, z)) + n * rad,
                Vector((0, 0, -1)) + n * 0.03,
                n,
                0.13,
                0.1,
                w,
                curl=0.05,
                steps=3,
            )
    out += tube(
        "shank",
        "scale",
        [
            (s * 0.12, -0.058, 0.36),
            (s * 0.12, -0.05, 0.25),
            (s * 0.12, -0.04, 0.14),
            (s * 0.12, -0.037, 0.06),
            (s * 0.12, -0.04, 0.025),
        ],
        [0.036, 0.033, 0.032, 0.039, 0.034],
        w,
        n=8,
    )
    foot, toe = f"foot.{side}", f"toe.{side}"
    out += ball("shank", "scale", (s * 0.12, -0.065, 0.036), 0.036, lambda p: {foot: 1.0}, n=8, m=5)
    for turn, long in ((-0.5, 0.145), (0.0, 0.175), (0.5, 0.145), (pi, 0.075)):
        d = Vector((sin(turn), -cos(turn), 0))
        o = Vector((s * 0.12, -0.065, 0))
        front = turn != pi
        by = (
            (lambda p: mix([(0.09, foot), (0.13, toe)], -p.y)) if front else (lambda p: {foot: 1.0})
        )
        pts = [
            o + d * (long * k) + Vector((0, 0, z))
            for k, z in ((0.0, 0.034), (0.35, 0.03), (0.6, 0.026), (0.85, 0.024), (1.0, 0.02))
        ]
        out += tube("toe", "scale", pts, [0.026, 0.021, 0.022, 0.018, 0.013], by, n=7, flat=0.85)
        tip = o + d * long
        out += tube(
            "claw",
            "horn",
            [
                tip + Vector((0, 0, 0.026)),
                tip + d * 0.025 + Vector((0, 0, 0.026)),
                tip + d * 0.048 + Vector((0, 0, 0.004)),
            ],
            [0.0125, 0.0095, 0.002],
            by,
            n=6,
        )
    return out


def tail():
    out = []
    for layer, count, long in ((0, 7, 0.44), (1, 4, 0.2)):
        for i in range(count):
            k = (i - (count - 1) / 2) / max(1, (count - 1) / 2)
            root = Vector((k * 0.055, 0.13 - 0.012 * abs(k) + 0.022 * layer, 0.9 - 0.004 * i))
            way = Vector((k * 0.26, 0.62, -1.0))
            up = Vector((k * 0.25, 1.0, 0.6))
            tones = (
                ["bark", "bark"]
                if layer
                else ["brick", "brick", "brick", "brick", "night", "cream"]
            )
            out += feather(
                "tail",
                tones,
                root,
                way,
                up,
                long * (1 - 0.1 * abs(k)),
                0.105,
                fan(k),
                curl=-0.1 if layer == 0 else 0.02,
                steps=6 if layer == 0 else 3,
                keel=0.06,
            )
    return out


def scarf():
    """A red scarf, so that the hawk is somebody."""
    n, m = 16, 7
    loops = []
    for i in range(n + 1):
        a = TAU * i / n
        c = Vector(
            (sin(a) * 0.123, -0.05 - cos(a) * 0.126, 1.535 + 0.014 * cos(a * 2) - 0.02 * cos(a))
        )
        out = Vector((sin(a), -cos(a), 0))
        loops.append(oval(c, out, (0, 0, 1), 0.027, 0.043, m))
    faces = rings("scarf", "red", loops, trunk, (False, False))
    for x, long in ((0.05, 0.27), (0.085, 0.2)):
        p, nrm = on_body(pi - x / 0.12, 1.53, 0.036)
        at = trunk(Vector((0, 0, 1.44)))
        for face in feather(
            "scarf",
            ["red", "red", "red", "cream", "red"],
            p,
            (0.05, 0.42, -1),
            nrm + Vector((0, 0, 0.3)),
            long,
            0.075,
            at,
            steps=5,
            keel=0.02,
        ):
            faces.append(face)
    return faces


def hawk():
    trunk_loops = [oval((0, cy, z), (1, 0, 0), (0, 1, 0), rx, ry, 20) for z, cy, rx, ry in BODY]
    # the end under the tail is pale too: it shows from behind in the glide
    pale = lambda p: "cream" if p.y < -0.1 or p.z < 0.8 else "bark"  # noqa: E731
    out = rings("trunk", pale, trunk_loops, trunk)
    out += plumage() + head() + scarf() + tail()
    for side in "LR":
        out += wing(side) + limb(side)
    return out
