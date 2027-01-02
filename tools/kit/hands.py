"""The hands that hold a card in front of the eye (viewer/card-held.js), one for each character of
models/walkers: the thumb lies on the front of the card's stub and two fingers on its back, where
neither side has words. The hand comes from straight below, so it holds both sides the same way.

Our own design, as one distance field for each hand. Centimetres, the card's lower edge at y = 0,
x to the right, z to the eye, the card's front at z = 0.

    python3 tools/kit/hands.py OUT             # raw files for tools/web-export/hands_pack.mjs
    python3 tools/kit/hands.py --look OUT.png  # a picture of them
"""

import json
import sys
from pathlib import Path

import numpy as np

CARD = 1 / 0.064  # the card's height in the hand, cm
SHAPE = 5 / 7
PLUM = "#8f4a86"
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

# the colours of tools/walker/hawkette.py for the same feathers
HAWKETTE = {
    **HAWK,
    "cream": "#efe6d5",
    "tan": "#efe6d5",
    "rust": "#cbb08a",
    "bark": "#a67c55",
    "umber": "#6f4f38",
}


def linear(hexa):
    c = [int(hexa[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    return np.array([v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c])


def limb(p, a, b, ra, rb):
    a, d = np.array(a, float), np.array(b, float) - np.array(a, float)
    t = np.clip((p - a) @ d / (d @ d), 0, 1)
    return np.linalg.norm(p - a - t[:, None] * d, axis=1) - (ra + (rb - ra) * t)


def ball(p, c, r):
    q = (p - np.array(c, float)) / np.array(r, float)
    k = np.linalg.norm(q, axis=1)
    return k * (k - 1) / (np.linalg.norm(q / np.array(r, float), axis=1) + 1e-9)


def join(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def chain(p, joints, k=0.25):
    """A finger: [(x, y, z, r)] from its root to its tip, a little thinner between its joints."""
    d = None
    for a, b in zip(joints, joints[1:], strict=False):
        one = limb(p, a[:3], b[:3], a[3], b[3])
        d = one if d is None else join(d, one, k)
    return d


def frame(along, out):
    """Axes of a feather as columns: across, along, out."""
    y = np.array(along, float) / np.linalg.norm(along)
    z = np.array(out, float) - y * np.dot(out, y)
    z /= np.linalg.norm(z)
    return np.column_stack([np.cross(y, z), y, z])


THUMB, FINGERS = -1.2, (-2.7, -1.0)  # where they lie on the stub, from its middle
# card-held.js bends the arm from the wrist on
WRIST, ELBOW = (-1.3, -8.2, -0.8), (-1.3, -22.0, -0.8)


def screech(p):
    """Thick and soft, a thumb and three fingers, as on their body."""
    t = [(0.6, -6.6, 1.0, 2.0), (-0.1, -3.6, 2.3, 1.7), (THUMB, -0.25, 1.3, 1.1)]
    f = [
        [(-3.3, -6.6, -1.8, 1.6), (-3.9, -3.2, -3.9, 1.3), (FINGERS[0], 0.1, -0.95, 0.76)],
        [(-1.5, -6.6, -2.2, 1.6), (-1.3, -3.0, -4.3, 1.3), (FINGERS[1], 0.1, -0.95, 0.76)],
        [(0.6, -6.8, -1.9, 1.6), (1.4, -4.0, -3.8, 1.3), (1.1, -1.35, -1.5, 1.0)],
    ]
    d = join(
        limb(p, (WRIST[0], -9.5, WRIST[2]), ELBOW, 2.7, 3.9),
        ball(p, (-1.3, -7.4, -0.8), (3.3, 2.9, 2.7)),
        1.6,
    )
    one, two, three = (chain(p, q, 0.6) for q in f)
    d = join(d, join(join(one, two, 0.3), three, 0.3), 0.6)
    d = join(d, chain(p, t, 0.9), 0.8)
    pale = np.clip(1 - np.linalg.norm(p - np.array(t[2][:3]), axis=1) / 3.2, 0, 1)[:, None]
    return d, linear(PLUM) * (1 - 0.3 * pale) + linear("#d9a3c4") * 0.3 * pale


def hawk(p, dye=HAWK):
    """A scaly toe with its claw on the stub, two behind the card, and the wing's feathers."""
    d, tint = np.full(len(p), 9e9), np.tile(linear(dye["scale"]), (len(p), 1))

    def put(one, colour):
        """`colour`: a name of `dye`, or one colour for each point."""
        nonlocal d
        near = one < d
        tint[near] = linear(dye[colour]) if isinstance(colour, str) else colour[near]
        d = np.minimum(d, one)

    toes = [
        [
            (-1.0, -7.4, 0.2, 1.3),
            (-0.8, -4.6, 1.75, 1.12),
            (-1.0, -2.3, 1.95, 0.98),
            (-1.15, -1.0, 1.55, 0.85),
        ],
        [
            (-2.2, -7.2, -1.8, 1.25),
            (-3.2, -4.0, -3.2, 1.05),
            (-3.0, -1.7, -3.0, 0.9),
            (-2.85, -0.8, -2.15, 0.8),
        ],
        [
            (-0.7, -7.2, -2.0, 1.25),
            (-0.4, -4.0, -3.5, 1.05),
            (-0.7, -1.7, -3.15, 0.9),
            (-0.95, -0.8, -2.2, 0.8),
        ],
    ]
    claws = [
        [
            (-1.15, -1.0, 1.7, 0.74),
            (THUMB, -0.05, 1.6, 0.52),
            (THUMB, 0.7, 1.0, 0.26),
            (THUMB, 1.0, 0.3, 0.06),
        ],
        [
            (-2.85, -0.8, -2.3, 0.68),
            (FINGERS[0], 0.0, -1.9, 0.46),
            (FINGERS[0], 0.65, -1.2, 0.24),
            (FINGERS[0], 0.95, -0.35, 0.06),
        ],
        [
            (-0.95, -0.8, -2.35, 0.68),
            (FINGERS[1], 0.0, -2.0, 0.46),
            (FINGERS[1], 0.65, -1.2, 0.24),
            (FINGERS[1], 0.95, -0.35, 0.06),
        ],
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
            linear(dye["scale"])[None] * (0.5 + 0.55 * ring[:, None] ** 0.5),
        )
    for c in claws:
        put(chain(p, c, 0.12), "horn")
    a, b = np.array(WRIST), np.array(ELBOW)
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
            dark = linear(dye[colour]) * (1 - 0.45 * np.clip(tip - 0.55, 0, 1) / 0.45)[:, None]
            dark = np.where((np.abs(q[:, 0]) < 0.07)[:, None], dark * 1.5, dark)
            put(one * 0.75, dark)
    return d, tint


HANDS = {
    "hawk": hawk,
    "hawkette": lambda p: hawk(p, HAWKETTE),
    "screech": screech,
}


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
    """The hands from both sides, by marching rays: for the work on the shapes."""
    from PIL import Image

    out = []
    for f, side in ((f, side) for f in HANDS.values() for side in (1, -1)):
        u, v = np.meshgrid(np.linspace(-12, 12, size), np.linspace(6, -18, size))
        eye, to = (
            np.array([0.0, 5.0, 46.0 * side]),
            np.stack([side * u.ravel(), v.ravel(), np.zeros(size * size)], 1),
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
        show = hit & (~card | (p[:, 2] * side > 0))
        q = p[show]
        n = normals(f, q)
        light = 0.35 + 0.75 * np.clip(n @ (np.array([-0.35 * side, 0.6, 0.72 * side])), 0, 1)
        img[show] = f(q)[1] * (light * shade(f, q, n))[:, None] * 1.25
        out.append(img.reshape(size, size, 3))
    img = np.concatenate(out, 1)
    Image.fromarray((np.clip(img, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)).save(path)


LOW, HIGH = np.array((-7.5, -20.0, -8.0)), np.array((5.5, 3.0, 6.0))  # the arm ends there
FINE = {"hawk": 0.09, "hawkette": 0.09}  # cm between the points of the field; the feathers are thin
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
    g[:, 0] = 1.0  # closed at the lower end of the arm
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
