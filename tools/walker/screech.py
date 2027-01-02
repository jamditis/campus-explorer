"""Screech, a portly cyclops: shapes that flow into each other, on a skeleton of their own.

Our own design, from a brief in words. They look along -y here, z is up, metres;
build.py turns them.
A colour is a function of the point, so that belly and cheeks shade off softly.
"""

from math import asin, cos, pi, sin, tau

import bpy
import numpy as np
import openvdb
from mathutils import Euler, Vector

STEP = 0.0125  # m between the points of the field that the skin comes from
SKIN = 8600  # triangles of the skin
LOW, HIGH = np.array([-0.68, -0.52, -0.06]), np.array([0.68, 0.5, 1.2])
EYE, EYE_R = Vector((0, -0.165, 0.845)), 0.142
LID = EYE_R + 0.008  # the inside of the lids: clear of the shine on the eye

# joints: parent and place; the feet hang from the hips, for their legs are too short for knees
SKELETON = {
    "hips": (None, (0, 0, 0.3)),
    "spine1": ("hips", (0, 0, 0.3)),
    "belly": ("spine1", (0, -0.02, 0.44)),
    "neck": ("spine1", (0, 0, 0.6)),
    "head": ("neck", (0, 0, 0.72)),
    "eye": ("head", tuple(EYE)),
    "lid": ("head", tuple(EYE)),
    "mouth": ("head", (0.006, -0.25, 0.592)),
    "tongue": ("mouth", (0.02, -0.245, 0.585)),
    "hair": ("head", (0, 0.02, 1.02)),
}
for _s, _k in (("L", 1), ("R", -1)):
    SKELETON |= {
        f"cheek.{_s}": ("head", (_k * 0.165, -0.17, 0.645)),
        f"arm.{_s}": ("spine1", (_k * 0.27, 0, 0.67)),
        f"forearm.{_s}": (f"arm.{_s}", (_k * 0.36, -0.03, 0.58)),
        f"hand.{_s}": (f"forearm.{_s}", (_k * 0.435, -0.055, 0.49)),
        f"foot.{_s}": ("hips", (_k * 0.18, 0, 0.1)),
        f"toe.{_s}": (f"foot.{_s}", (_k * 0.19, -0.17, 0.03)),
    }
JOINTS = {b: Vector(at) for b, (_, at) in SKELETON.items()}

PLUM, PALE, BLUSH = "#8f4a86", "#d9a3c4", "#d9708f"


def linear(hexa):
    c = [int(hexa[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    return np.array([v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c])


def smooth(a, b, v):
    t = np.clip((v - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ---- the body as one distance field; `p`: arrays x, y, z ----
def ball(p, c, r):
    r = np.broadcast_to(np.asarray(r, float), (3,))
    d = [(p[i] - c[i]) / r[i] for i in range(3)]
    q = np.sqrt(sum(v * v for v in d))
    return q * (q - 1) / (np.sqrt(sum((v / k) ** 2 for v, k in zip(d, r, strict=True))) + 1e-9)


def limb(p, a, b, ra, rb):
    a, d = np.array(a), np.array(b) - np.array(a)
    t = np.clip(sum((p[i] - a[i]) * d[i] for i in range(3)) / (d @ d), 0, 1)
    return np.sqrt(sum((p[i] - a[i] - t * d[i]) ** 2 for i in range(3))) - (ra + (rb - ra) * t)


def join(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def cut(a, b, k):
    return -join(-a, b, k)


def trunk(p):
    f = join(
        ball(p, (0, 0, 0.46), (0.365, 0.33, 0.315)),
        ball(p, (0, -0.075, 0.42), (0.29, 0.31, 0.255)),
        0.08,
    )
    f = join(f, ball(p, (0, 0.01, 0.82), (0.262, 0.24, 0.225)), 0.2)
    for s in (1, -1):
        f = join(f, ball(p, (s * 0.15, -0.165, 0.655), 0.095), 0.075)  # cheeks
    return f


def leg(p, s):
    foot = ball(p, (s * 0.19, -0.075, 0.07), (0.12, 0.17, 0.075))
    for t in (-1, 1):
        foot = join(
            foot, ball(p, (s * 0.19 + t * 0.06, -0.215, 0.058), (0.064, 0.072, 0.056)), 0.022
        )
    return join(limb(p, (s * 0.165, 0.01, 0.27), (s * 0.18, 0, 0.1), 0.125, 0.105), foot, 0.05)


def arm(p, s):
    hand = join(
        ball(p, (s * 0.465, -0.07, 0.445), (0.072, 0.066, 0.088)),
        ball(p, (s * 0.42, -0.135, 0.465), (0.034, 0.042, 0.04)),
        0.028,
    )
    return join(limb(p, (s * 0.27, 0, 0.67), (s * 0.43, -0.05, 0.5), 0.078, 0.066), hand, 0.03)


def field(p):
    f = trunk(p)
    for s in (1, -1):
        f = join(join(f, leg(p, s), 0.045), arm(p, s), 0.05)
    f = cut(f, ball(p, (0, -0.405, 0.405), (0.017, 0.045, 0.014)), 0.02)  # the navel
    f = cut(f, ball(p, EYE, EYE_R + 0.004), 0.012)
    return -join(-f, p[2], 0.018)  # flat soles


def on_skin(x, z, back=False):
    """The point of the skin straight before (x, z), or behind it, and the way out of it there."""
    y = np.linspace(-0.5, 0.15, 1400) * (-1 if back else 1)
    at = np.array([x, y[np.argmax(field((np.full_like(y, x), y, np.full_like(y, z))) < 0)], z])
    e = np.eye(3) * 0.004
    n = [field((at + e[i])[:, None])[0] - field((at - e[i])[:, None])[0] for i in range(3)]
    return Vector(at), Vector(n).normalized()


# ---- what each point follows, and its colour ----
def share(pairs):
    """Weights by bone, without the ones that count for nothing."""
    return {b: float(w) for b, w in pairs.items() if w > 0.01}


def follows(p):
    q = np.array(p)[:, None]
    s = 1 if p.x > 0 else -1
    side = "L" if s > 0 else "R"
    body = float(trunk(q)[0])
    out, rest = {}, 1.0
    limb_ = float(smooth(-0.02, 0.06, body - float(arm(q, s)[0]))) if p.z > 0.33 else 0.0
    if limb_:
        x = abs(p.x)
        hand, fore = float(smooth(0.4, 0.45, x)), float(smooth(0.31, 0.38, x))
        out |= {f"hand.{side}": limb_ * hand, f"forearm.{side}": limb_ * fore * (1 - hand)}
        out[f"arm.{side}"] = limb_ * (1 - fore) * (1 - hand)
        rest -= limb_
    low = rest * float(1 - smooth(0.1, 0.33, p.z)) * float(smooth(0.0, 0.05, abs(p.x)))
    # over the foot only the leg goes along: the belly before and behind it stays where it is
    leg = 1 - float(smooth(0.1, 0.24, np.hypot(abs(p.x) - 0.18, p.y)))
    low *= leg + (1 - leg) * float(1 - smooth(0.1, 0.17, p.z))
    toe = float(smooth(0.13, 0.19, -p.y))
    out |= {f"foot.{side}": low * (1 - toe), f"toe.{side}": low * toe}
    rest -= low
    head, neck = float(smooth(0.58, 0.72, p.z)), float(smooth(0.47, 0.62, p.z))
    soft = 0.85 * float(smooth(-0.05, 0.22, -p.y)) * float(1 - smooth(0.1, 0.27, abs(p.z - 0.43)))
    # the cheeks, which fill when they hold their breath (viewer/screech.js)
    far = (Vector(p) - Vector((s * 0.185, -0.24, 0.655))).length
    cheek = 0.95 * float(1 - smooth(0.03, 0.12, far))
    out |= {f"cheek.{side}": rest * cheek}
    rest *= 1 - cheek
    out |= {"head": rest * head, "neck": rest * neck * (1 - head)}
    rest *= (1 - head) * (1 - neck)
    out |= {"belly": rest * soft, "spine1": rest * (1 - soft)}
    return share(out)


def tone(p):
    plum, pale, blush = linear(PLUM), linear(PALE), linear(BLUSH)
    near = np.hypot(p.x / 0.255, (p.z - 0.43) / 0.215)
    c = plum + (pale - plum) * ((1 - smooth(0.6, 0.98, near)) * smooth(0.02, 0.16, -p.y))
    for s in (1, -1):
        d = (p - Vector((s * 0.185, -0.24, 0.655))).length
        c = c + (blush - c) * (0.55 * (1 - smooth(0.02, 0.085, d)))
    toes = (1 - smooth(0.05, 0.11, abs(p.y + 0.25))) * (1 - smooth(0.07, 0.12, p.z))
    return [float(v) for v in c + (pale - c) * (0.45 * toes)]


# ---- parts ----
def skin():
    n = np.ceil((HIGH - LOW) / STEP).astype(int)
    p = np.meshgrid(*[LOW[i] + STEP * np.arange(n[i]) for i in range(3)], indexing="ij")
    grid = openvdb.FloatGrid(STEP * 3)
    grid.copyFromArray(np.clip(field(p), -STEP * 3, STEP * 3).astype(np.float32))
    grid.gridClass = openvdb.GridClass.LEVEL_SET
    points, quads = grid.convertToQuads(isovalue=0.0)
    mesh = bpy.data.meshes.new("skin")
    mesh.from_pydata(
        [tuple(v) for v in points * STEP + LOW], [], [tuple(map(int, q)) for q in quads]
    )
    o = bpy.data.objects.new("skin", mesh)
    bpy.context.scene.collection.objects.link(o)
    few = o.modifiers.new("few", "DECIMATE")
    few.ratio, few.use_symmetry = SKIN / (2 * len(quads)), False
    # finer where the belly's edge and the cheeks fade into the skin
    keep = o.vertex_groups.new(name="keep")
    for v in mesh.vertices:
        fine = v.co.y < -0.05 and 0.25 < v.co.z < 0.78
        keep.add([v.index], 0.1 if fine else 1.0, "REPLACE")
    few.vertex_group, few.vertex_group_factor = "keep", 0.12
    made = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    at = [v.co.copy() for v in made.vertices]
    ws, cs = [follows(v) for v in at], [tone(v) for v in at]
    # the field's own slope is the skin's normal: it stays smooth over few triangles
    e = np.eye(3) * 0.006
    q = np.array(at).T
    slope = np.array([field(q + e[i][:, None]) - field(q - e[i][:, None]) for i in range(3)]).T
    ns = [Vector(v).normalized() for v in slope]
    flat = (
        made.loop_triangles
        if len(made.loop_triangles)
        else (made.calc_loop_triangles() or made.loop_triangles)
    )
    return [
        (
            "skin",
            [cs[i] for i in t],
            [at[i] for i in t],
            [ws[i] for i in t],
            [ns[i] for i in t],
        )
        for t in (tuple(reversed(f.vertices)) for f in flat)  # openvdb winds them inward
    ]


def patch(part, colour, rows, bone):
    """A smooth sheet over rows of points; every row has the same count and runs round,
    counterclockwise seen from where the rows go to."""
    c, out, n = [float(v) for v in linear(colour)], [], len(rows[0])
    for a, b in zip(rows, rows[1:], strict=False):
        for i in range(n):
            j = (i + 1) % n
            pts = [a[i], a[j], b[j], b[i]]
            pts = [q for k, q in enumerate(pts) if (q - pts[k - 1]).length > 1e-6]
            if len(pts) > 2:
                ws = [follows(p) if bone == "skin" else {bone: 1.0} for p in pts]
                out.append((part, [c] * len(pts), pts, ws))
    return out


def cap(part, colour, c, r, way, end, bone, n=36, rows=5, start=0.0):
    """The part of a sphere within `end` radians of the direction `way`."""
    turn = Vector(way).normalized().to_track_quat("Z", "Y")
    ring = lambda a: [  # noqa: E731
        Vector(c)
        + turn @ Vector((r * sin(a) * cos(tau * j / n), r * sin(a) * sin(tau * j / n), r * cos(a)))
        for j in range(n)
    ]
    return patch(
        part, colour, [ring(end + (start - end) * i / rows) for i in range(rows + 1)], bone
    )


def drop(part, colour, c, r, bone, turn=None, n=14, rows=8, power=1.0):
    """An ellipsoid, or with `power` under 1 a block with round edges."""
    bend = lambda t: (abs(t) ** power) * (1 if t > 0 else -1)  # noqa: E731
    out = []
    for i in range(rows + 1):
        a = pi * (i / rows - 0.5)
        ring = [
            Vector(
                (
                    r[0] * bend(cos(a)) * bend(cos(tau * j / n)),
                    r[1] * bend(cos(a)) * bend(sin(tau * j / n)),
                    r[2] * bend(sin(a)),
                )
            )
            for j in range(n)
        ]
        out.append([Vector(c) + (turn @ v if turn else v) for v in ring])
    return patch(part, colour, out, bone)


def rope(part, colour, path, radii, bone, n=8):
    rows = []
    for i, p in enumerate(path):
        d = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
        u = d.cross(Vector((0, 1, 0)) if abs(d.y) < 0.8 else Vector((1, 0, 0))).normalized()
        v = d.cross(u)
        rows.append(
            [p + (u * cos(tau * j / n) + v * sin(tau * j / n)) * radii[i] for j in range(n)]
        )
    return patch(part, colour, rows, bone)


def lid(part, way, end, bone):
    """A lid with some thickness and a round rim."""
    turn, n = Vector(way).normalized().to_track_quat("Z", "Y"), 40
    line = [(LID + 0.012, end * i / 7) for i in range(8)]
    line += [
        (LID + 0.006 + 0.006 * cos(a), end + 0.045 * sin(a)) for a in (pi / 4, pi / 2, 3 * pi / 4)
    ]
    line += [(LID, end), (LID, end - 0.25)]
    return patch(
        part,
        "#7d3f76",
        [
            [
                EYE
                + turn
                @ Vector((r * sin(a) * cos(tau * j / n), r * sin(a) * sin(tau * j / n), r * cos(a)))
                for j in range(n)
            ]
            for r, a in reversed(line)
        ],
        bone,
    )


def face():
    gaze = Vector((0.1, -1, 0.05))
    out = cap("white", "#f6efe6", EYE, EYE_R, (0, -1, 0), 1.9, "eye", rows=12)
    for i, (colour, size) in enumerate(
        (("#8a4a10", 0.094), ("#eda32a", 0.085), ("#1a0f14", 0.059))
    ):
        out += cap(
            f"iris{i}", colour, EYE, EYE_R + 0.0012 * (i + 1), gaze, asin(size / EYE_R), "eye"
        )
    for k, (way, size) in enumerate((((-0.3, -1, 0.36), 0.019), ((0.27, -1, -0.17), 0.009))):
        out += cap(
            f"shine{k}", "#ffffff", EYE, EYE_R + 0.0052, way, size / EYE_R, "head", n=16, rows=2
        )
    out += lid("lid", (0.05, 0.45, 1), 1.28, "lid") + lid("under", (0.05, 0.5, -1), 0.98, "head")
    # the smile, crooked, and two teeth that are not a pair
    line = []
    for i in range(21):
        k = i / 10 - 1
        p, n = on_skin(0.112 * k + 0.006, 0.598 + 0.034 * abs(k) ** 1.8 + 0.013 * k)
        line.append(p + n * 0.0015)
    out += rope(
        "smile",
        "#3a1531",
        line,
        [0.0035 + 0.0065 * (1 - abs(i / 10 - 1) ** 3) for i in range(21)],
        "skin",
    )
    for e in (line[0], line[-1]):
        out += drop("dimple", "#5b2852", e, (0.0085,) * 3, "skin", n=8, rows=5)
    for i, wide, high in ((6, 0.0205, 0.031), (13, 0.0145, 0.0205)):
        p, n = on_skin(line[i].x, line[i].z)
        turn = Vector((n.x * 0.6, n.y, 0)).normalized().to_track_quat("Y", "Z")
        out += drop(
            f"tooth{i}",
            "#fbf1d9",
            p + n * 0.005 + Vector((0, 0, high * 0.42)),
            (wide, 0.013, high * 0.62),
            "skin",
            turn,
            power=0.65,
        )
    # the open mouth and the tongue: drawn small as nothing until they run or jump
    # (viewer/screech.js)
    p, n = on_skin(0.006, 0.575)
    turn = n.to_track_quat("Y", "Z")
    out += drop(
        "mouth", "#3a1531", p + n * 0.001, (0.066, 0.012, 0.047), "mouth", turn, n=20, rows=8
    )
    tip = [
        p + n * 0.006 + Vector((0.014, 0, -0.012)),
        p + n * 0.03 + Vector((0.02, 0, -0.03)),
        p + n * 0.04 + Vector((0.028, 0, -0.07)),
        p + n * 0.034 + Vector((0.034, 0, -0.1)),
    ]
    out += rope("tongue", "#e0637f", tip, [0.026, 0.028, 0.026, 0.014], "tongue", n=12)
    out += drop("tongue", "#e0637f", tip[-1], (0.014, 0.014, 0.012), "tongue", n=12, rows=6)
    for k, (x, lean, high) in enumerate(
        ((-0.035, -0.055, 0.1), (0.004, 0.012, 0.135), (0.042, 0.075, 0.085))
    ):
        path = [
            Vector((x + lean * t * t, 0.02 + 0.025 * t, 1.02 + high * t))
            for t in (0, 0.25, 0.5, 0.75, 1)
        ]
        out += rope(
            f"hair{k}", "#3d1d3a", path, [0.0085, 0.0078, 0.0066, 0.005, 0.0022], "hair", n=7
        )
    front = (
        (0.235, 0.735, 0.011),
        (0.262, 0.7, 0.008),
        (0.225, 0.69, 0.007),
        (-0.24, 0.73, 0.009),
        (-0.222, 0.695, 0.012),
        (-0.262, 0.695, 0.007),
    )
    behind = ((0.13, 0.84, 0.016), (0.175, 0.77, 0.011), (0.09, 0.78, 0.009))
    for k, (x, z, r) in enumerate(front + behind):
        p, n = on_skin(x, z, k >= len(front))
        out += drop(
            f"freckle{k}",
            "#7a3b72",
            p,
            (r, r, 0.0018),
            "skin",
            n.to_track_quat("Z", "Y"),
            n=10,
            rows=4,
        )
    return out


# ---- clips: turns of each bone in its parent's axes, and where hips and feet are ----
def deg(x=0.0, y=0.0, z=0.0):
    """x: forward (+), y: over to their left side (+), z: to their left (+), degrees."""
    return Euler((x * pi / 180, y * pi / 180, z * pi / 180), "XYZ").to_quaternion()


def wave(t, late=0.0, times=1):
    return cos(tau * times * (t - late))


def step(t, duty, cycle, lift):
    """A foot at `t` of its own cycle, down at 0: how far ahead, how high, and its pitch."""
    t %= 1
    reach = cycle * duty / 2
    if t < duty:
        return reach * (1 - 2 * t / duty), 0.0, 0.0
    u = (t - duty) / (1 - duty)
    k = u * u * (3 - 2 * u)
    return reach * (2 * k - 1), lift * sin(pi * u) ** 0.8, 24 * sin(tau * u) * (1 - 0.3 * u)


def pose(turns=None, hips=(0, 0, 0), feet=None):
    return turns or {}, Vector(hips), feet or {"L": ((0, 0, 0), 0), "R": ((0, 0, 0), 0)}


ARMS = {"arm.L": deg(0, 3), "arm.R": deg(0, -3)}  # + lowers their left arm, - their right one


WALK, JOG, RUN = 0.85, 1.4, 2.6  # metres of ground in a cycle


def walk(t):
    roll, late = wave(t, 0.27), wave(t, 0.39)  # over the foot that carries; the belly comes after
    dip = wave(t, 0.07, 2)
    feet = {
        s: ((0, *step(t + o, 0.54, WALK, 0.07)[:2]), step(t + o, 0.54, WALK, 0.07)[2])
        for s, o in (("L", 0), ("R", 0.5))
    }
    return pose(
        {
            "spine1": deg(3 + 1.5 * dip, 13 * roll, 9 * wave(t, 0.5)),
            "belly": deg(5 * wave(t, 0.2, 2), -6 * late, 9 * wave(t, 0.66)),
            "neck": deg(0, -5 * roll, -4 * wave(t, 0.5)),
            "head": deg(-2, -3.5 * late, 0),
            "arm.L": deg(16 * wave(t, 0.5), -9 + 7 * late),
            "arm.R": deg(-16 * wave(t, 0.5), 9 + 7 * late),
            "hair": deg(7 * wave(t, 0.2, 2), 8 * late),
        },
        (0.06 * roll, 0, -0.015 - 0.016 * dip),
        feet,
    )


def run(t, duty=0.17, cycle=RUN, hop=0.075, flap=30):
    up = wave(t, 0.37, 2)  # in the air between two steps
    feet = {
        s: ((0, *step(t + o, duty, cycle, 0.13)[:2]), step(t + o, duty, cycle, 0.13)[2])
        for s, o in (("L", 0), ("R", 0.5))
    }
    feet = {s: ((x, y, z + max(0, hop * up)), p) for s, ((x, y, z), p) in feet.items()}
    beat = wave(t, 0.47, 2)
    return pose(
        {
            "spine1": deg(9 + 3 * up, 7 * wave(t, 0.12), 5 * wave(t, 0.5)),
            "belly": deg(13 * wave(t, 0.5, 2), -4 * wave(t, 0.25), 6 * wave(t, 0.7)),
            "neck": deg(-3, -3 * wave(t, 0.12)),
            "head": deg(-6 + 3 * beat, -3 * wave(t, 0.25)),
            "arm.L": deg(-10, -44 - flap * beat),
            "arm.R": deg(-10, 44 + flap * beat),
            "forearm.L": deg(0, -14 * up),
            "forearm.R": deg(0, 14 * up),
            "hair": deg(-16 + 12 * beat),
        },
        (0.02 * wave(t, 0.12), 0, hop * up - 0.01),
        feet,
    )


def swell(t, a, b, c, d):
    return float(smooth(a, b, t) * (1 - smooth(c, d, t)))


def fidget(t):
    """They sway, look the wrong way, and scratch their belly."""
    sway, scratch, look = (
        sin(tau * 2 * t) * swell(t, 0, 0.15, 0.85, 1),
        swell(t, 0.34, 0.46, 0.8, 0.93),
        swell(t, 0.05, 0.18, 0.4, 0.55),
    )
    rub = sin(tau * 9 * t) * scratch
    return pose(
        {
            "spine1": deg(-3 * scratch, 4.5 * sway, 0),
            "belly": deg(3 * rub, 0, 5 * rub),
            "neck": deg(0, 0, 13 * look),
            "head": deg(5 * scratch, -3 * sway + 5 * look, 17 * look - 9 * scratch),
            "arm.L": deg(0, 3 + 4 * sway),
            "arm.R": ARMS["arm.R"].slerp(deg(-40 + 7 * rub, 0, 20), scratch),
            "forearm.R": deg(14 * rub, -20 * scratch, 60 * scratch),
            "hair": deg(0, -9 * sway),
        },
        (0.022 * sway, 0, 0),
    )


def wobble(t):
    """They go too far after a run, tip back and recover, all on the walker's place."""
    fade = float(1 - smooth(0.55, 1, t))
    tip = cos(tau * 1.6 * t) * (1 - t) ** 1.3 * fade
    return pose(
        {
            "spine1": deg(19 * tip, 7 * sin(tau * 2 * t) * fade * (1 - t)),
            "belly": deg(-14 * cos(tau * (1.6 * t - 0.2)) * (1 - t) * fade),
            "head": deg(-9 * tip),
            "arm.L": deg(
                -20 * tip, -58 * fade * (1 - t) + 3 + 22 * sin(tau * 3 * t) * fade * (1 - t)
            ),
            "arm.R": deg(
                -20 * tip, 58 * fade * (1 - t) - 3 + 22 * sin(tau * 3 * t) * fade * (1 - t)
            ),
            "hair": deg(24 * tip),
        },
        (0, -0.03 * tip, -0.02 * abs(tip)),
    )


def air(t):
    kick = sin(tau * 1.5 * t)
    feet = {"L": ((0, 0.05 + 0.03 * kick, 0.05), 18), "R": ((0, -0.02 - 0.03 * kick, 0.07), 12)}
    turns = {
        "spine1": deg(-6),
        "belly": deg(-9 + 5 * kick),
        "head": deg(-9),
        "arm.L": deg(-12, -84 - 16 * kick),
        "arm.R": deg(-12, 84 + 16 * kick),
        "hair": deg(-14),
    }
    return pose(turns, (0, 0, 0.03), feet)


def glide(t):
    """Round and full of air: a balloon that paddles, with stubby arms that flap and feet that
    kick behind like a swimmer's."""
    a, b = sin(tau * t), cos(tau * t)
    # the feet hang from the hips, so they lie behind when those tip over: y is up and down there
    feet = {s: ((0, 0.11 * k * a - 0.2, 0.1), 50 + 26 * k * b) for s, k in (("L", 1), ("R", -1))}
    turns = {
        "hips": deg(40 + 3 * b, 5 * a),
        "spine1": deg(-4, -3 * a),
        "neck": deg(-8),
        "head": deg(-22, -2 * a),
        "arm.L": deg(0, -8 - 26 * a, -14 * b),
        "arm.R": deg(0, 8 + 26 * a, 14 * b),
        "forearm.L": deg(0, 16 * b),
        "forearm.R": deg(0, -16 * b),
        "hair": deg(-30 + 7 * b),
    }
    return pose(turns, (0, 0.2, 0.24), feet)


def land(t):
    """The knees they have not, and a stumble to the side."""
    down, fade = float(1 - smooth(0.05, 0.4, t)), float(1 - smooth(0.6, 1, t))
    trip = sin(tau * 1.1 * t) * fade
    feet = {
        "L": ((0, 0, 0), 0),
        "R": (
            (0, 0.05 * swell(t, 0.15, 0.3, 0.5, 0.75), 0.035 * swell(t, 0.15, 0.25, 0.35, 0.5)),
            0,
        ),
    }
    turns = {
        "spine1": deg(12 * down, 11 * trip),
        "belly": deg(16 * down - 6 * trip),
        "head": deg(8 * down, -6 * trip),
        "arm.L": deg(0, 3 - 45 * fade * abs(trip)),
        "arm.R": deg(0, -3 + 45 * fade * abs(trip)),
        "hair": deg(22 * down, -10 * trip),
    }
    return pose(turns, (0.03 * trip, 0, -0.055 * down), feet)


def clips():
    """name: (poses, seconds, metres of ground one cycle covers or None)"""
    loop = lambda f, n=24: [f(i / n) for i in range(n + 1)]  # noqa: E731
    stand = pose(dict(ARMS))
    return {
        "walk": (loop(walk), 0.6, WALK),
        "jog": (loop(lambda t: run(t, 0.34, JOG, 0.03, 12)), 0.5, JOG),
        "sprint": (loop(run), 0.4, RUN),
        "idle": ([stand, stand], 1, None),
        "air": (loop(air, 12), 0.8, None),
        "land": (loop(land, 20), 0.85, None),
        "glide": (loop(glide, 12), 1.3, None),
        "stop": (loop(wobble, 26), 1.15, None),
        "fidget": (loop(fidget, 64), 3.4, None),
    }


def screech():
    """The faces: part, colours, corners, weights by bone, and for the skin its normals."""
    return skin() + face()
