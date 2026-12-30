"""The transformer house on Washington Street: the kit's block as its look says it
(looks/-2_-3.json), and what the kit has no words for on its street side: three tall cream panels
with round heads, in each a narrow blind grid high up and a dark half-round hood, like a quarter of
a dome, at mid height; brick strips with a block at both corners, thin lines in the stucco. Before
it the black fence between brick piers, shrubs and the steel frames of the yard (all seen in the
street, October 2026). UNVERIFIED: the measures, the number of frames and shrubs and where they
stand."""

import math
from pathlib import Path

import build as kit
import garden
import looks
from facade import Wall
from shapely.geometry import Polygon

ID = "1238387573"
A, B = (-307.52, -333.56), (-286.26, -321.67)  # its street side
MATS = {
    "panel": looks.material("stucco", "#f0ead9"),
    "line": looks.paint("#cdc5b1"),
    "brick": looks.material("brick", "#9b5640"),
    "stone": looks.paint("#d9d3c3"),
    "grid": looks.paint("#262b33", "metal"),
    "pane": looks.paint("#3b434e", "metal"),
    "hood": looks.paint("#34383d", "metal"),
    "iron": looks.paint("#1f2123", "metal"),
    "steel": looks.paint("#a5a89f", "metal"),
    "tank": looks.paint("#6f7873", "metal"),
    "pale": looks.paint("#c6cabd", "metal"),
}


def arched(w, s, half, z0, z1, mat, out):
    """A panel with a round head whose top is at z1."""
    spring = z1 - half
    arc = [(s + half * math.cos(t), spring + half * math.sin(t))
           for t in (math.pi * k / 12 for k in range(13))]  # fmt: skip
    ring = [(s - half, z0), (s + half, z0), *arc]
    w.m.poly([w.at(a, z, out) for a, z in ring], w.mats[mat])


def hood(w, s, z, r, mat="hood"):
    """A quarter of a dome on the wall, open below: its half-round edge lies on the wall."""
    n, k = 10, 4
    at = lambda i, j: w.at(  # noqa: E731
        s - r * math.cos(math.pi * i / n) * math.cos(math.pi / 2 * j / k),
        z + r * math.sin(math.pi / 2 * j / k),
        0.05 + r * math.sin(math.pi * i / n) * math.cos(math.pi / 2 * j / k),
    )
    for i in range(n):
        for j in range(k):
            quad = [at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1)]
            for t in ([quad[0], quad[1], quad[2]], [quad[0], quad[2], quad[3]]):
                if j == k - 1 and t[1] == quad[2]:
                    continue
                w.m.poly(t, w.mats[mat])
    w.m.poly([at(i, 0) for i in range(n, -1, -1)], w.mats[mat])


def blind(w, s, z0, z1, half=0.55):
    """A blind window: two panes wide, five high."""
    w.slab(s - half, s + half, z0, z1, 0.1, "grid")
    wide, high = (2 * half - 0.18) / 2, (z1 - z0 - 0.36) / 5
    for i in range(2):
        for j in range(5):
            a, b = s - half + 0.06 + i * (wide + 0.06), z0 + 0.06 + j * (high + 0.06)
            w.flat(a, a + wide, b, b + high, "pane", 0.115)


def fence(m, p, w, out):
    """Brick piers with pale caps, black rails with spear tops between them."""
    n = 6
    a, b = -3.0, w.len + 1.5
    step = (b - a) / n
    for k in range(n + 1):
        x, y = w.at(a + step * k, 0, out)[:2]
        z = p.z(x, y)
        m.box((x, y), w.u, (0.28, 0.28), z - 0.4, z + 2.0, MATS["brick"], top=False)
        m.box((x, y), w.u, (0.35, 0.35), z + 2.0, z + 2.14, MATS["stone"], bottom=True)
        if k == n:
            break
        s0, s1 = a + step * k + 0.28, a + step * (k + 1) - 0.28
        z1 = p.z(*w.at(s1, 0, out)[:2])
        for h in (0.2, 1.55):
            lift = min(z, z1) + h
            c = w.at((s0 + s1) / 2, 0, out)[:2]
            m.box(c, w.u, ((s1 - s0) / 2, 0.02), lift, lift + 0.05, MATS["iron"], bottom=True)
        bars = round((s1 - s0) / 0.16)
        for i in range(1, bars):
            s, foot = s0 + (s1 - s0) * i / bars, min(z, z1)
            pts = [(s - 0.013, 0.08), (s + 0.013, 0.08), (s + 0.013, 1.72), (s, 1.84),
                   (s - 0.013, 1.72)]  # fmt: skip
            face = [w.at(q, foot + h, out) for q, h in pts]
            m.poly(face, MATS["iron"])
            m.poly(face[::-1], MATS["iron"])


def switchgear(m, p, w):
    """Steel portals across the yard, insulators on their beams, a transformer."""
    for s in (4.0, 10.0, 16.0, 21.5):
        for d in (4.0, 8.4):
            c = w.at(s, 0, d)[:2]
            z = p.z(*c)
            m.box(c, w.u, (0.11, 0.11), z - 0.3, z + 5.6, MATS["steel"])
    base = p.z(*w.at(12, 0, 6)[:2])
    for d in (4.0, 8.4):
        c = w.at(12.75, 0, d)[:2]
        m.box(c, w.u, (8.9, 0.11), base + 5.2, base + 5.45, MATS["steel"], bottom=True)
        for s in (5.5, 7.0, 8.5, 11.5, 13.0, 14.5, 17.4, 18.8, 20.2):
            m.box(w.at(s, 0, d)[:2], w.u, (0.07, 0.07), base + 4.4, base + 5.2, MATS["pale"],
                  bottom=True)  # fmt: skip
    side = (-w.u[1], w.u[0])
    for s in (4.0, 10.0, 16.0, 21.5):
        m.box(w.at(s, 0, 6.2)[:2], side, (2.2, 0.1), base + 5.2, base + 5.45, MATS["steel"],
              bottom=True)  # fmt: skip
    c = w.at(13, 0, 6.2)[:2]
    m.box(c, w.u, (1.5, 1.0), base - 0.3, base + 2.4, MATS["tank"])
    for d in (-0.8, 0, 0.8):
        m.box((c[0] + w.u[0] * d, c[1] + w.u[1] * d), w.u, (0.08, 0.08), base + 2.4, base + 3.3,
              MATS["pale"])  # fmt: skip


def shrubs(m, p, w):
    """Low shrubs along the inner side of the fence."""
    for s, back, r, high in ((-1.6, 1.0, 0.7, 1.3), (0.2, 1.2, 0.55, 1.0), (7.3, 1.1, 0.8, 1.5),
                             (8.9, 1.0, 0.6, 1.1), (15.2, 1.2, 0.65, 1.2), (19.6, 1.0, 0.75, 1.4),
                             (21.1, 1.1, 0.55, 1.0)):  # fmt: skip
        x, y = w.at(s, 0, 11.6 - back)[:2]
        garden.bush(m, (x, y), p.z(x, y) - 0.05, r, high)


def build(m, p):
    all_, known = {b["id"]: b for b in p.d["buildings"]}, looks.table(Path(__file__).parents[1])[ID]
    b = all_[ID] | {"look": looks.of(all_[ID], known)}
    ground = Polygon(b["body"][0][0]).buffer(0)
    near = [(Polygon(q["body"][0][0]).buffer(0), q["body"][0][1])
            for k, q in all_.items() if k != ID]  # fmt: skip
    near = [q for q in near if q[0].distance(ground) < 2]
    kit.block(m, p, b, known, b["look"], near, p.shape("road"), 2)
    low, top = b["low"], b["body"][0][1]
    w = Wall(m, A, B, MATS)
    n, foot = w.len, low + known["base_high"] + 0.25
    for s in (0.5, n - 0.5):  # the corner strips, a block near the top
        w.slab(s - 0.5, s + 0.5, foot, top - 0.1, 0.12, "brick", under=False)
        w.slab(s - 0.62, s + 0.62, top - 1.7, top - 0.75, 0.2, "brick")
    v = Wall(m, (-313.31, -327.94), (-311.05, -327.04), MATS)  # the set-back corner is brick
    v.flat(0, v.len, foot, top - 0.1, "brick", 0.02)
    with m.inferred():
        for z in (low + 8.3, low + 11.6):
            w.flat(1.0, n - 1.0, z, z + 0.05, "line", 0.012)
    for k in range(3):
        s = 1.0 + (n - 2.0) * (k + 0.5) / 3
        arched(w, s, 1.75, foot + 0.3, top - 0.9, "line", 0.03)
        arched(w, s, 1.65, foot + 0.4, top - 1.0, "panel", 0.045)
        for e in (-2.6, 2.6):  # the flat piers beside a panel
            w.slab(s + e - 0.3, s + e + 0.3, foot, top - 0.5, 0.1, "panel", under=False)
        blind(w, s, low + 9.6, low + 13.0)
        hood(w, s, low + 6.7, 1.25)
    fence(m, p, w, 11.6)
    with m.inferred():
        switchgear(m, p, w)
        shrubs(m, p, w)
