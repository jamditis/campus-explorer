"""The hands that hold a card in front of the eye (viewer/card-held.js), one for each character of
models/walkers: the thumb lies on the card's stub, the fingers behind it.

Our own design, as one distance field for each hand. Centimetres, the card's lower edge at y = 0,
x to the right, z to the eye, the card's front at z = 0.

    python3 tools/kit/hands.py OUT             # raw files for tools/web-export/hands_pack.mjs
    python3 tools/kit/hands.py --look OUT.png  # a picture of all four
"""

import json
import sys
from pathlib import Path

import numpy as np

CARD = 1 / 0.064  # the card's height in the hand, cm
LEAN = np.radians(
    -22
)  # the whole hand leans to the right round the thumb's tip, so that the wrist is in view
SHAPE = 5 / 7
SKIN = {"hoodie": "#b98260", "tee": "#8a5a3e"}  # tools/walker/build.py
CLOTH, PLUM = "#a9242b", "#8f4a86"
HAWK = {
    "scale": "#dba63a",
    "horn": "#2c2a2b",
    "bark": "#5d4030",
    "umber": "#452e23",
    "night": "#2b1f1a",
    "rust": "#96593a",
    "cream": "#ecdcc0",
    "tan": "#c39a6e",
}


def linear(hexa):
    c = [int(hexa[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    return np.array([v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c])


def limb(p, a, b, ra, rb):
    a, d = np.array(a, float), np.array(b, float) - np.array(a, float)
    t = np.clip((p - a) @ d / (d @ d), 0, 1)
    return np.linalg.norm(p - a - t[:, None] * d, axis=1) - (ra + (rb - ra) * t)


def ball(p, c, r, turn=None):
    q = p - np.array(c, float)
    q = (q @ turn if turn is not None else q) / np.array(r, float)
    k = np.linalg.norm(q, axis=1)
    return k * (k - 1) / (np.linalg.norm(q / np.array(r, float), axis=1) + 1e-9)


def join(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def cut(a, b, k):
    return -join(-a, b, k)


def chain(p, joints, k=0.25):
    """A finger: [(x, y, z, r)] from its root to its tip, a little thinner between its joints."""
    d = None
    for a, b in zip(joints, joints[1:], strict=False):
        one = limb(p, a[:3], b[:3], a[3], b[3])
        d = one if d is None else join(d, one, k)
    return d


def frame(along, out):
    """Axes of a nail as columns: across, along, out."""
    y = np.array(along, float) / np.linalg.norm(along)
    z = np.array(out, float) - y * np.dot(out, y)
    z /= np.linalg.norm(z)
    return np.column_stack([np.cross(y, z), y, z])


# a right hand that comes from below: the thumb's tip on the stub, the fingers curled behind
THUMB = [
    (6.3, -7.6, 0.4, 1.5),
    (3.9, -4.6, 1.5, 1.12),
    (2.0, -1.95, 1.45, 0.94),
    (0.8, 0.2, 0.86, 0.8),
]
FINGERS = [
    [
        (7.3, -3.4, -2.4, 1.05),
        (5.2, 0.3, -4.9, 0.92),
        (3.2, 0.9, -3.2, 0.8),
        (1.3, 0.3, -1.0, 0.72),
    ],
    [
        (8.0, -4.9, -3.3, 1.08),
        (5.3, -1.6, -6.1, 0.95),
        (3.2, -1.4, -4.4, 0.83),
        (1.9, -1.9, -2.4, 0.74),
    ],
    [
        (8.4, -6.5, -3.8, 1.0),
        (5.5, -3.7, -6.4, 0.9),
        (3.5, -3.6, -4.7, 0.79),
        (3.0, -4.2, -2.8, 0.7),
    ],
    [
        (8.6, -8.0, -3.8, 0.9),
        (6.1, -5.9, -5.9, 0.78),
        (4.5, -5.8, -4.5, 0.68),
        (4.2, -6.4, -3.0, 0.62),
    ],
]
TIP = np.array((0.8, 0.2, 0.0))
WRIST, ELBOW = (10.6, -12.4, -0.9), (17.5, -24.0, 0.5)


def human(p, sleeve):
    d = limb(p, WRIST, ELBOW, 2.45, 3.7)
    for f in FINGERS:
        d = join(d, limb(p, f[0][:3], WRIST, f[0][3] + 0.12, 2.1), 0.7)
    d = join(d, limb(p, THUMB[0][:3], WRIST, 1.65, 2.2), 0.9)
    d = join(d, ball(p, (7.0, -6.6, -0.9), (1.7, 2.4, 1.5)), 1.2)  # the web from thumb to finger
    fingers = np.min([chain(p, f) for f in FINGERS], axis=0)
    d = join(d, fingers, 0.28)
    d = join(d, chain(p, THUMB, 0.45), 0.35)
    tip, back = np.array(THUMB[3][:3]), np.array(THUMB[2][:3])
    way = frame(tip - back, (-0.25, 0.2, 1))
    at = tip + way @ (0, 0.12, 0.62)
    nail = ball(p, at, (0.56, 0.72, 0.3), way)
    d = join(d, nail, 0.05)
    skin, tint = linear(SKIN["hoodie" if sleeve else "tee"]), np.zeros((len(p), 3))
    tint[:] = skin
    rosy = np.clip(1 - np.linalg.norm(p - tip, axis=1) / 2.2, 0, 1)[:, None]
    tint = tint * (1 - 0.25 * rosy) + 0.25 * rosy * skin * (1.25, 0.9, 0.86)
    tint[nail < 0.03] = skin * 0.55 + np.array([0.75, 0.52, 0.45]) * 0.45
    for i, j in ((1, 0.5), (2, 0.5)):  # the creases on the back of the thumb
        c = np.array(THUMB[i][:3])
        axis = np.array(THUMB[i + 1][:3]) - c
        axis = axis / np.linalg.norm(axis)
        for o in (-0.16, 0.16):
            d = d + 0.035 * np.exp(-((((p - c) @ axis - o) / 0.07) ** 2)) * (d < 0.4) * j
    if sleeve:
        a, b = np.array(WRIST), np.array(ELBOW)
        u = (b - a) / np.linalg.norm(b - a)
        s = (p - a) @ u
        folds = 0.13 * np.sin(s * 2.1 + 0.8 * np.sin(p[:, 0] * 0.9)) * np.clip(s - 1.4, 0, 1)
        cuff = np.maximum(limb(p, a - u * 1.4, a + u * 1.3, 3.0, 3.05), -1.25 - s)
        cuff = np.maximum(cuff, s - 1.5) + 0.05 * np.cos(
            np.arctan2(*(p - a - s[:, None] * u).T[:2]) * 26
        )
        arm = np.maximum(limb(p, a + u, b, 3.35, 4.6) + folds, 0.9 - s)
        cloth = join(cuff, arm, 0.35)
        tint[cloth < d] = linear(CLOTH)
        tint[(cloth < d) & (s < 1.3)] = linear(CLOTH) * 0.8
        d = np.minimum(d, cloth)
    return d, tint


def screech(p):
    """Thick and soft, a thumb and three fingers, as on his body."""
    t = [(6.6, -6.6, 0.9, 2.1), (3.6, -3.6, 1.9, 1.75), (0.9, -0.35, 1.25, 1.14)]
    f = [
        [(7.6, -3.3, -3.2, 1.8), (4.6, 0.0, -4.9, 1.6), (1.4, -0.4, -1.9, 1.35)],
        [(8.6, -6.2, -4.0, 1.9), (5.0, -3.4, -6.4, 1.7), (2.3, -3.4, -3.2, 1.45)],
        [(9.0, -9.0, -3.6, 1.8), (5.9, -6.9, -5.9, 1.6), (3.9, -6.9, -3.3, 1.4)],
    ]
    d = join(
        limb(p, (10.5, -11.5, -0.8), (18, -24, 0.5), 4.1, 5.2),
        ball(p, (8.6, -7.6, -1.4), (3.7, 4.4, 3.4)),
        1.8,
    )
    d = join(d, np.min([chain(p, q, 0.6) for q in f], axis=0), 0.6)
    d = join(d, chain(p, t, 0.9), 0.8)
    pale = np.clip(1 - np.linalg.norm(p - np.array(t[2][:3]), axis=1) / 3.2, 0, 1)[:, None]
    return d, linear(PLUM) * (1 - 0.3 * pale) + linear("#d9a3c4") * 0.3 * pale


def hawk(p):
    """A scaly toe with its claw on the stub, two behind the card, and the wing's feathers."""
    d, tint = np.full(len(p), 9e9), np.tile(linear(HAWK["scale"]), (len(p), 1))

    def put(one, colour):
        """`colour`: a name of HAWK, or one colour for each point."""
        nonlocal d
        near = one < d
        tint[near] = linear(HAWK[colour]) if isinstance(colour, str) else colour[near]
        d = np.minimum(d, one)

    toes = [
        [
            (6.8, -7.2, 0.3, 1.25),
            (4.6, -4.6, 1.7, 1.12),
            (2.7, -2.3, 1.75, 0.98),
            (1.75, -0.95, 1.35, 0.85),
        ],
        [
            (7.4, -6.6, -2.2, 1.2),
            (6.0, -1.9, -4.8, 1.05),
            (3.6, 0.2, -3.0, 0.9),
            (2.3, 0.3, -1.6, 0.8),
        ],
        [
            (8.2, -8.0, -2.6, 1.2),
            (6.4, -4.8, -5.6, 1.05),
            (4.0, -3.6, -4.1, 0.9),
            (2.8, -3.7, -2.6, 0.8),
        ],
    ]
    claws = [
        [
            (1.75, -0.95, 1.5, 0.74),
            (1.0, -0.05, 1.5, 0.52),
            (0.55, 0.65, 0.95, 0.26),
            (0.45, 0.95, 0.3, 0.06),
        ],
        [(2.3, 0.3, -1.6, 0.66), (1.4, 0.9, -1.2, 0.4), (0.9, 1.2, -0.5, 0.08)],
        [(2.8, -3.7, -2.6, 0.66), (1.9, -3.5, -1.8, 0.4), (1.3, -3.9, -1.0, 0.08)],
    ]
    for t in toes:
        s, ring = 0.0, np.zeros(len(p))
        for a, b in zip(t, t[1:], strict=False):  # scales: rings along the toe
            a3, v = np.array(a[:3]), np.array(b[:3]) - np.array(a[:3])
            n = np.linalg.norm(v)
            k = (p - a3) @ v / n
            ring = np.where((k > 0) & (k < n), np.abs(np.sin((s + k) * 3.6)), ring)
            s += n
        put(
            chain(p, t, 0.4) - 0.035 * ring,
            linear(HAWK["scale"])[None] * (0.5 + 0.55 * ring[:, None] ** 0.5),
        )
    for c in claws:
        put(chain(p, c, 0.12), "horn")
    a, b = np.array((8.4, -8.2, -1.2)), np.array((18.0, -23.0, 0.5))
    u = (b - a) / np.linalg.norm(b - a)
    put(limb(p, a, b, 2.1, 3.4), "cream")
    side = np.cross(u, (0, 0, 1.0))
    side /= np.linalg.norm(side)
    face = np.cross(side, u)
    rows = [  # from the wrist up the arm: how far out to each side, colours
        (0.4, 2.1, 1.5, "tan"),
        (1.9, 2.5, 1.7, "rust"),
        (3.6, 2.9, 1.9, "bark"),
        (5.4, 3.2, 2.1, "rust"),
        (7.3, 3.5, 2.3, "umber"),
        (9.3, 3.7, 2.5, "bark"),
        (11.4, 3.9, 2.7, "umber"),
        (13.6, 4.1, 2.8, "bark"),
    ]
    for s, r, long, colour in rows:
        n = 9
        for i in range(n):
            w = 2 * np.pi * (i + (0.5 if rows.index((s, r, long, colour)) % 2 else 0)) / n
            out = np.cos(w) * side + np.sin(w) * face
            c = a + u * (s + 1.2) + out * r
            way = frame(-u + out * 0.28, out)  # the tips point to the claw
            q = (p - c) @ way
            tip = np.clip((q[:, 1] + long) / (2 * long), 0, 1)
            wide = 1.15 * np.sqrt(np.clip(1 - tip**2.6, 0, 1)) + 0.02
            one = np.maximum.reduce(
                [
                    np.abs(q[:, 0]) - wide,
                    np.abs(q[:, 1]) - long,
                    np.abs(q[:, 2] + 0.16 * q[:, 0] ** 2) - 0.13,
                ]
            )
            dark = linear(HAWK[colour]) * (1 - 0.45 * np.clip(tip - 0.55, 0, 1) / 0.45)[:, None]
            dark = np.where((np.abs(q[:, 0]) < 0.07)[:, None], dark * 1.5, dark)
            put(one * 0.75, dark)
    return d, tint


HANDS = {
    "hawk": hawk,
    "hoodie": lambda p: human(p, True),
    "tee": lambda p: human(p, False),
    "screech": screech,
}


def leant(f):
    c, s = np.cos(LEAN), np.sin(LEAN)
    back = np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]])
    return lambda p: f((p - TIP) @ back + TIP)


HANDS = {k: leant(f) for k, f in HANDS.items()}


def normals(f, p, e=0.03):
    n = np.column_stack([f(p + d)[0] - f(p - d)[0] for d in np.eye(3) * e])
    return n / (np.linalg.norm(n, axis=1)[:, None] + 1e-9)


def shade(f, p, n):
    """How open the skin lies: 1 free, less in the folds and behind the card."""
    o = np.zeros(len(p))
    for h, w in ((0.35, 0.3), (0.9, 0.4), (1.9, 0.3)):
        o += w * np.clip(f(p + n * h)[0] / h, 0, 1)
    return 0.35 + 0.65 * o


def look(path, size=560):
    """The four hands as the eye sees them, by marching rays: for the work on the shapes."""
    from PIL import Image

    out = []
    for f in HANDS.values():
        u, v = np.meshgrid(np.linspace(-7, 17, size), np.linspace(10, -14, size))
        eye, to = (
            np.array([0.0, 5.0, 46.0]),
            np.stack([u.ravel(), v.ravel(), np.zeros(size * size)], 1),
        )
        ray = to - eye
        ray /= np.linalg.norm(ray, axis=1)[:, None]
        t, live = np.full(len(ray), 34.0), np.ones(len(ray), bool)
        for _ in range(90):
            i = np.flatnonzero(live)
            d = f(eye + ray[i] * t[i, None])[0]
            t[i] += np.clip(d * 0.8, 0.004, 2)
            live[i] = (d > 0.008) & (t[i] < 62)
        p = eye + ray * t[:, None]
        hit = (t < 62) & ~live
        img = np.tile([0.06, 0.06, 0.06], (len(ray), 1))
        x, y = to[:, 0], to[:, 1]
        card = (np.abs(x) < CARD * SHAPE / 2) & (y > 0)
        img[card] = linear("#efe3c6")
        img[card & (np.abs(y - 0.099 * CARD) < 0.05)] = 0.05
        show = hit & (~card | (p[:, 2] > 0))
        q = p[show]
        n = normals(f, q)
        light = 0.35 + 0.75 * np.clip(n @ (np.array([-0.35, 0.6, 0.72])), 0, 1)
        img[show] = f(q)[1] * (light * shade(f, q, n))[:, None] * 1.25
        out.append(img.reshape(size, size, 3))
    img = np.concatenate([np.concatenate(out[:2], 1), np.concatenate(out[2:], 1)], 0)
    Image.fromarray((np.clip(img, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)).save(path)


LOW, HIGH = np.array((-3.0, -13.0, -10.0)), np.array((22.0, 5.5, 6.0))  # what a screen shows of it
FINE = {"hawk": 0.09}  # cm between the points of the field; the feathers are thin
STEP = 0.14


def sample(f, step):
    """The field on a grid, worked out near the skin alone: elsewhere it only says which side."""
    n = np.ceil((HIGH - LOW) / step).astype(int) + 1
    wide = 6
    m = n // wide + 2
    at = np.stack(np.meshgrid(*[np.arange(k) for k in m], indexing="ij"), -1).reshape(-1, 3)
    far = np.concatenate([f(LOW + q * wide * step)[0] for q in np.array_split(at, 40)]).reshape(m)
    grid = np.kron(far, np.ones((wide,) * 3, np.float32))[: n[0], : n[1], : n[2]].astype(np.float32)
    near = np.abs(grid) < wide * step * 2.2
    at = np.argwhere(near)
    grid[near] = np.concatenate(
        [f(LOW + q * step)[0] for q in np.array_split(at, len(at) // 60000 + 1)]
    )
    return grid


def skin(f, step):
    """Surface nets: a point in each cell that the skin goes through, a face round each edge."""
    g = sample(f, step)
    g[:, 0] = g[-1] = 1.0  # closed where it leaves the picture
    inside = g < 0
    corners = np.array([(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)])
    some = sum(
        inside[i : g.shape[0] - 1 + i, j : g.shape[1] - 1 + j, k : g.shape[2] - 1 + k].astype(
            np.int8
        )
        for i, j, k in corners
    )
    cells = np.argwhere((some > 0) & (some < 8))
    number = np.full(some.shape, -1)
    number[tuple(cells.T)] = np.arange(len(cells))
    total, count = np.zeros((len(cells), 3)), np.zeros(len(cells))
    for a in corners:
        for axis in range(3):
            if a[axis]:
                continue
            b = a + np.eye(3, dtype=int)[axis]
            u, v = g[tuple((cells + a).T)], g[tuple((cells + b).T)]
            hit = (u < 0) != (v < 0)
            t = np.where(hit, u / np.where(hit, u - v, 1), 0)
            total += hit[:, None] * (a + t[:, None] * np.eye(3)[axis])
            count += hit
    points = LOW + (cells + total / count[:, None]) * step
    faces = []
    for axis in range(3):
        o, p = (axis + 1) % 3, (axis + 2) % 3
        e = np.eye(3, dtype=int)
        upper = tuple(slice(1, None) if i == axis else slice(None) for i in range(3))
        lower = tuple(slice(None, -1) if i == axis else slice(None) for i in range(3))
        q = np.argwhere(inside[lower] != inside[upper])
        q = q[(q[:, o] > 0) & (q[:, p] > 0) & (q[:, o] < some.shape[o]) & (q[:, p] < some.shape[p])]
        ring = [number[tuple((q - a).T)] for a in (0 * e[o], e[o], e[o] + e[p], e[p])]
        out = inside[tuple(q.T)]
        ring = np.stack(ring, 1)
        ring = np.where(out[:, None], ring, ring[:, ::-1])
        faces += [ring[:, [0, 1, 2]], ring[:, [0, 2, 3]]]
    return points, np.concatenate(faces)


def write(out):
    """Points for a card 1 high about its middle, as card-held.js has it; colours hold the shade."""
    for name, f in HANDS.items():
        p, faces = skin(f, FINE.get(name, STEP))
        n = normals(f, p)
        colour = f(p)[1] * shade(f, p, n)[:, None]
        at = (p - (0, CARD / 2, 0)) / CARD
        raw = {
            "position": at.round(5),
            "normal": n.round(3),
            "color": np.clip(colour, 0, 1).round(4),
            "index": faces,
        }
        raw = {k: v.ravel().tolist() for k, v in raw.items()}
        (out / f"hand-{name}.json").write_text(json.dumps(raw))
        print(f"{name}: {len(p)} points, {len(faces)} triangles before the packing")


if __name__ == "__main__":
    if sys.argv[1] == "--look":
        look(sys.argv[2])
    else:
        out = Path(sys.argv[1])
        out.mkdir(parents=True, exist_ok=True)
        write(out)
