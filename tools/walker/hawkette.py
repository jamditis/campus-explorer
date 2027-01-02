"""The second hawk, a character of her own: a red-tailed hawk of the pale kind, still with the long
banded tail of a young bird. Our own design in code, with the shapes of hawk.py on the same joints.

From behind she is told apart by her sandy, loose nape, the ruff round her neck, the white on her
back and the long barred fan of her tail. Her wings are whole when they are open: long feathers from
the body to the hand, dark at their ends, pale below with a dark bar at the front edge.
"""

from math import cos, pi, sin

from hawk import TAU, arm, fan, feather, lean, limb, on_body, oval, rings, section, trunk, tube
from hawk import head as plain_head
from mathutils import Vector

BODY = [
    (0.67, -0.02, 0.07, 0.075),
    (0.72, -0.025, 0.135, 0.13),
    (0.81, -0.035, 0.178, 0.168),
    (0.92, -0.045, 0.184, 0.176),
    (1.02, -0.055, 0.178, 0.174),
    (1.12, -0.065, 0.184, 0.178),
    (1.24, -0.07, 0.198, 0.182),
    (1.34, -0.06, 0.19, 0.165),
    (1.43, -0.045, 0.15, 0.135),
    (1.51, -0.045, 0.108, 0.108),
    (1.58, -0.05, 0.095, 0.1),
]
HEAD = {
    "head": {"bark": "sand", "umber": "sand", "rust": "snow"},
    "crown": {"bark": "sand", "umber": "ash", "rust": "fawn"},
    "brow": {"umber": "ash"},
    "eye": {"amber": "lemon"},
}
LEGS = {"rust": "snow", "bark": "sand", "tan": "sand", "cream": "snow"}


def dyed(faces, colours):
    """`faces` in other colours: {colour: another}."""
    return [(part, colours.get(c, c), pts, ws) for part, c, pts, ws in faces]


def head():
    return [f for face in plain_head() for f in dyed([face], HEAD.get(face[0], {}))]


def plumage():
    """Rows of feathers: a white breast with a loose belt of spots, a brown back with much white."""
    out, rows = [], 13
    for r in range(rows):
        z = 0.81 + r * (1.48 - 0.81) / (rows - 1)
        _, rx, ry = section(z, BODY)
        count = max(10, round(TAU * (rx + ry) / 2 / 0.083))
        for i in range(count):
            turn = TAU * (i + 0.5 * (r % 2)) / count
            front, pick = cos(turn), (i * 7 + r * 5) % 4
            p, n = on_body(turn, z, 0.004, BODY)
            down = Vector((0, 0, -1)) + n * 0.16
            if front > 0.1:
                tones = ["snow"]
                if 0.93 < z < 1.12 and pick % 2 == 0:
                    at = p + n * 0.012 + Vector((0, 0, -0.05))
                    out += feather("streak", ["ash"], at, down, n, 0.045, 0.034, trunk, 0.1, 3)
            else:
                # the white lies in two bands that run down from the shoulders to the middle
                band = abs(abs(sin(turn)) - (z - 0.9) * 1.5) < 0.24
                tones = (
                    ["snow", "snow", "fawn"]
                    if band
                    else ["ash", "ash", "snow" if pick == 1 else "fawn"]
                )
            out += feather("plumage", tones, p, down, n, 0.11, 0.092, trunk, 0.1)
    return out


def ruff():
    """Loose feathers round the neck and down the nape."""
    out = []
    for z, far, count, long in ((1.475, 0.016, 13, 0.13), (1.535, 0.012, 12, 0.12)):
        for i in range(count):
            turn = TAU * (i + 0.5 * (z > 1.5)) / count
            p, n = on_body(turn, z, far, BODY)
            tones = ["snow", "snow", "fawn" if i % 3 else "ash"]
            out += feather(
                "ruff", tones, p, Vector((0, 0, -1)) + n * 0.85, n, long, 0.085, trunk, 0.3, 3
            )
    # the nape: loose feathers that lie back from the crown and stand off a little at their ends
    for row, (y, z, long) in enumerate(
        ((0.045, 1.79, 0.13), (0.075, 1.745, 0.14), (0.088, 1.69, 0.13))
    ):
        for i in range(5):
            k = (i - 2) / 2
            at = Vector((k * 0.085, y - 0.045 * k * k, z - 0.01 * k * k))
            way = Vector((k * 0.35, 1.0 - 0.25 * row, -0.45 - 0.3 * row))
            tones = ["sand", "sand", "fawn" if (i + row) % 2 else "ash"]
            out += feather(
                "nape", tones, at, way, Vector((k * 0.5, 0.7, 1)), long, 0.07, {"head": 1.0}, 0, 3
            )
    return out


def wing(side):
    """A whole wing when it is open; when it hangs, its long feathers lie back along the body."""
    s, w, up = (1 if side == "L" else -1), arm(side), Vector((0, 0, 1))
    path = [(0.07, -0.045, 1.4), (0.15, -0.055, 1.425), (0.24, -0.06, 1.428), (0.33, -0.06, 1.428)]
    path += [(0.45, -0.07, 1.43), (0.57, -0.08, 1.43), (0.64, -0.085, 1.43), (0.7, -0.087, 1.43)]
    thick = [0.08, 0.078, 0.062, 0.053, 0.046, 0.034, 0.028, 0.011]
    front = lambda p: "ash" if p.y < -0.055 else "snow"  # noqa: E731
    out = tube("wing", front, [(s * x, y, z) for x, y, z in path], thick, w, 10)
    barred = ["snow", "snow", "fawn", "fawn", "ash"]
    for i in range(10):  # from the body to the wrist: straight back
        t = i / 9
        way = Vector((s * (0.02 + 0.26 * t), 1, 0))
        at = (s * (0.15 + 0.39 * t), -0.04 - 0.03 * t, 1.42 - 0.0012 * i)
        out += feather(
            "flight",
            barred,
            at,
            way,
            up,
            0.27 + 0.02 * sin(pi * t),
            0.088,
            w,
            0.03,
            5,
            0.05,
            {f"quill.{side}": 1.0},
        )
    for i in range(7):  # the hand's: they open like fingers
        t = i / 6
        turn = 0.42 + 1.02 * t
        way = Vector((s * sin(turn), cos(turn), 0))
        at = (s * (0.565 + 0.095 * t), -0.065 - 0.025 * t, 1.43 - 0.0012 * i)
        long = 0.29 + 0.06 * sin(pi * min(1, 0.25 + 0.6 * t))
        out += feather(
            "flight",
            ["snow", "fawn", "ash", "night", "night"],
            at,
            way,
            up,
            long,
            0.066,
            w,
            -0.05,
            5,
            0.05,
            lean({f"aft.{side}": 1.0}, {f"fore.{side}": 1.0}, t),
        )
    for row, (lift, long) in enumerate(((0.02, 0.16), (0.036, 0.1))):
        for sign, tones in ((1, ("ash", "snow")), (-1, ("snow", "sand"))):
            for i in range(8 - row):
                t = i / (7 - row)
                r = 0.06 - 0.03 * t
                way = Vector((s * (0.1 + 0.75 * t * t), 1.0 - 0.45 * t * t, 0))
                at = (
                    s * (0.15 + 0.47 * t),
                    -0.06 - 0.03 * t + 0.01 * row,
                    1.428 + sign * (r * 0.55 + lift * 0.4),
                )
                out += feather("covert", tones, at, way, up * sign, long, 0.085, w, 0.08, 3)
    for i in range(9):  # over the shoulder
        a = TAU * i / 9
        d = Vector((0, cos(a), sin(a)))
        at = Vector((s * 0.1, -0.05, 1.41)) + d * 0.078
        tones = ["snow", "fawn"] if i % 2 else ["ash", "fawn"]
        out += feather(
            "covert", tones, at, Vector((s, 0, 0)) + d * 0.02, d, 0.12, 0.085, w, 0.12, 3
        )
    return out


def tail():
    """A long fan with the dark bars of a young bird."""
    out = []
    bars = [
        "fawn",
        "fawn",
        "ash",
        "fawn",
        "ash",
        "fawn",
        "ash",
        "fawn",
        "ash",
        "fawn",
        "umber",
        "snow",
    ]
    for layer, count, long in ((0, 9, 0.6), (1, 5, 0.2)):
        for i in range(count):
            k = (i - (count - 1) / 2) / ((count - 1) / 2)
            root = Vector((k * 0.07, 0.13 - 0.014 * abs(k) + 0.022 * layer, 0.92 - 0.004 * i))
            way, up = Vector((k * 0.42, 0.46, -1.0)), Vector((k * 0.25, 1.0, 0.45))
            tones = ["ash", "snow"] if layer else bars
            steps, curl = (3, 0.02) if layer else (12, -0.1)
            out += feather(
                "tail",
                tones,
                root,
                way,
                up,
                long * (1 - 0.14 * abs(k)),
                0.108,
                fan(k),
                curl,
                steps,
                0.06,
            )
    return out


def hawkette():
    loops = [oval((0, cy, z), (1, 0, 0), (0, 1, 0), rx, ry, 20) for z, cy, rx, ry in BODY]
    pale = lambda p: "snow" if p.y < -0.03 or p.z > 1.45 or p.z < 0.8 else "ash"  # noqa: E731
    out = rings("trunk", pale, loops, trunk)
    out += plumage() + head() + ruff() + tail()
    for side in "LR":
        out += wing(side) + dyed(limb(side), LEGS)
    # a ring round one leg, as people who count birds put on them
    ring = [(0.12, -0.046, z) for z in (0.185, 0.19, 0.225, 0.23)]
    return out + tube(
        "ring", "red", ring, [0.036, 0.041, 0.041, 0.036], lambda p: {"shin.L": 1.0}, 12
    )
