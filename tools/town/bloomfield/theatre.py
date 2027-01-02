"""The front of Westminster Arts Center at the corner of Franklin and Fremont Streets: the two
doors of the theatre round the tower's foot, the stair turret, the porch on Franklin Street, the
tower and the chimney. Places and heights are from the 2023 scan; forms from photographs of 2010,
2023 and 2024 (looks.json `src`). The stone, the tiles, the brown doors under their gables, the
tower's taper, the pale ring under its cone and the dark leaded glass are as seen by eye in October
2026. UNVERIFIED: which pane of a window has which colour, and the tall windows on the far side of
the tower. The panes are opaque and nearly black by day; the viewer lights
them from within after dark (glass-look.js churchGlass)."""

import math
import random

import signs
from facade import Wall
from forms import ring, turned
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
from shapes import cdt

LOW = 39.6  # the ground; all heights below are over it
STONE = ("rubble", "wall_94776a", "#94776a")
TRIM = ("limestone", "stone_8e6a5d", "#8e6a5d")
DEEP = ("limestone", "stone_6f4a41", "#6f4a41")
TILE = ("shingle", "roof_ab6658", "#ab6658")
RIDGE = ("plaster", "trim_bd7c6d", "#bd7c6d")
GLASS = ("glass", "church_1c2227", "#1c2227")
PANES = [("glass", "church_" + c, "#" + c) for c in ("4a2529", "4d3d24", "20393d", "2b3a4d")]
LEAD = ("metal", "lead_5d6366", "#5d6366")
IRON = ("metal", "iron_23262a", "#23262a")
BROWN, PLANK = ("wood", "door_7f6248", "#7f6248"), ("wood", "door_84704f", "#84704f")
PALE_RING = ("metal", "trim_dcdcd6", "#dcdcd6")
SHADE = ("limestone", "belfry_shade", "#3d332c")
DECK = ("roof", "roof_dedcd5", "#dedcd5")
MATS = {"wall": STONE, "trim": TRIM, "band": TRIM, "frame": ("wood", "trim_4a3a30", "#4a3a30"),
        "glass": GLASS, "door": BROWN, "plank": PLANK, "iron": IRON, "lead": LEAD,
        "shade": ("limestone", "stone_shade", "#3f3229"),
        **{f"pane{k}": mat for k, mat in enumerate(PANES)},
        "white": ("sign", "plate_efede6", "#efede6")}  # fmt: skip

TURRET = (105.5, -285.1)
FLOOR = 0.65  # the doors stand on a landing above the walk
# the walls round the tower's foot: from the turret past both doors to the side of the south gable
FOOT = [(105.29, -285.6), (106.25, -290.03), (109.6, -291.7), (112.9, -291.8), (113.7, -288.0)]
PORCH_AT, PORCH_WAY = (99.9, -271.7), (-0.925, -0.38)  # the middle of the porch's front


def strip(w, p, q, half, out, mat):
    """A flat line on a wall from p to q, each (along, height)."""
    d = math.dist(p, q)
    if d < 1e-3:
        return
    a, b = -(q[1] - p[1]) / d * half, (q[0] - p[0]) / d * half
    pts = [(p[0] - a, p[1] - b), (q[0] - a, q[1] - b), (q[0] + a, q[1] + b), (p[0] + a, p[1] + b)]
    w.m.poly([w.at(s, z, out) for s, z in pts], MATS[mat])


def unsure(mat):
    """What is a guess on the sides that no picture shows: the windows and the doors."""
    return mat == GLASS or mat in PANES or mat[0] in ("glass", "wood")


def leads(w, s0, s1, z0, z1, out, arch, seed):
    """The glass of the church: a regular net of lead, some of its panes in dark colours; a wide
    window has curved lines over the net."""
    wide = s1 - s0
    r, mid = wide / 2, (s0 + s1) / 2
    spring = z1 - r if arch else z1

    def top(s):
        return spring + math.sqrt(max(0.0, r * r - (s - mid) ** 2)) if arch else z1

    def half(z):
        return math.sqrt(max(0.0, r * r - (z - spring) ** 2)) if z > spring else r

    cols, rows = max(2, round(wide / 0.38)), max(2, round((z1 - z0) / 0.48))
    dice = random.Random(seed)
    across = [s0 + wide * k / cols for k in range(cols + 1)]
    up = [z0 + (z1 - z0) * k / rows for k in range(rows + 1)]
    with w.m.inferred():
        for a, b in zip(across, across[1:], strict=False):
            for c, d in zip(up, up[1:], strict=False):
                if dice.random() < 0.3 and d < min(top(a), top(b)) + 0.01:
                    w.flat(a, b, c, d, f"pane{dice.randrange(len(PANES))}", out - 0.012)
    for s in across[1:-1]:
        w.flat(s - 0.01, s + 0.01, z0, top(s), "lead", out)
    for z in up[1:-1]:
        w.flat(mid - half(z), mid + half(z), z - 0.01, z + 0.01, "lead", out)
    if wide > 2 and arch:
        for size in (0.42, 0.72):
            turns = [math.pi * k / 10 for k in range(11)]
            for foot, way in ((spring, 1), (spring - r * 0.9, 1), (z0 + r * 0.95, -1)):
                pts = [(mid + r * size * math.cos(t), foot + way * r * size * math.sin(t))
                       for t in turns]  # fmt: skip
                for p, q in zip(pts, pts[1:], strict=False):
                    if way * (q[0] - p[0]) < 0:
                        p, q = q, p
                    strip(w, p, q, 0.013, out + 0.004, "lead")


def curl(w, s, z, way, out):
    """An iron hinge: a bar with two leaves that bend away from its end."""
    strip(w, (s, z), (s + way * 0.5, z), 0.022, out, "iron")
    for up in (-1, 1):
        a, b = (s + way * 0.3, z), (s + way * 0.45, z + up * 0.12)
        for p, q in ((a, b), (b, (s + way * 0.62, z + up * 0.1))):
            strip(w, *((p, q) if way > 0 else (q, p)), 0.02, out, "iron")


def doors(w, mid, half, foot, leaf, wood, panes, depth=0.7):
    """An arched doorway in a wall already open there: two leaves with iron hinges, a beam of
    stone, and over it glass in the form of a fan."""
    head = foot + leaf + 0.3 + half
    w.opening(mid - half, mid + half, foot, head, depth, "pane", "wall", True)
    o = -depth + 0.02
    w.slab(
        mid - half,
        mid + half,
        foot + leaf,
        foot + leaf + 0.3,
        -depth + 0.25,
        "trim",
        -depth,
        ends=False,
    )
    hub = (mid, foot + leaf + 0.34)
    for k in range(1, 8):
        t = math.pi * k / 8
        end = (mid + 0.93 * half * math.cos(t), hub[1] + 0.9 * half * math.sin(t))
        strip(w, hub, end, 0.014, o, "white")
    for a, b, way in ((mid - half, mid, 1), (mid, mid + half, -1)):
        w.flat(a + 0.03, b - 0.012, foot, foot + leaf, wood, o + 0.02)
        for k in range(1, 5):  # the joints between the boards
            s = a + (b - a) * k / 5
            w.flat(s - 0.005, s + 0.005, foot, foot + leaf, "frame", o + 0.025)
        if panes:
            c = (a + b) / 2 - way * 0.02
            w.flat(c - 0.2, c + 0.2, foot + 0.85, foot + 2.0, "frame", o + 0.03)
            w.flat(c - 0.16, c + 0.16, foot + 0.9, foot + 1.95, "glass", o + 0.035)
        hinge = a + 0.05 if way > 0 else b - 0.05
        for z in (foot + 0.4, foot + leaf - 0.4):
            curl(w, hinge, z, way, o + 0.045)
        s = mid - way * 0.09
        w.slab(s - 0.02, s + 0.02, foot + 1.0, foot + 1.35, o + 0.08, "lead", o)
    arch_ring(w, mid, half, head - half)


def arch_ring(w, mid, half, spring, n=9):
    """The long stones round an arch, every second one longer."""
    for k in range(n):
        t0, t1 = (math.pi * (k + e) / n for e in (0.04, 0.96))
        r1 = half + (0.55 if k % 2 else 0.45)
        pts = [(half, t0), (r1, t0), (r1, t1), (half, t1)]
        w.m.poly([w.at(mid + r * math.cos(t), spring + r * math.sin(t), 0.05) for r, t in pts],
                 TRIM)  # fmt: skip


def flat_door(w, mid, half, foot, head, out=0.04):
    """An arched door of brown boards on a wall, in a frame of smooth stone."""
    turns = [math.pi * k / 8 for k in range(9)]
    for grow, o, mat in ((0.2, out, "band"), (0.0, out + 0.04, "door")):
        r = half + grow
        ring_ = [(mid - r, foot), (mid + r, foot)]
        ring_ += [(mid + r * math.cos(t), head - half + r * math.sin(t)) for t in turns]
        w.m.poly([w.at(s, z, o) for s, z in ring_], MATS[mat])
    for k in range(1, 5):
        s = mid - half + 2 * half * k / 5
        w.flat(s - 0.008, s + 0.008, foot, head - half, "frame", out + 0.045)
    for z in (foot + 0.4, head - half - 0.15):
        strip(w, (mid - half + 0.05, z), (mid + half - 0.05, z), 0.02, out + 0.05, "iron")


def pierced(w, z0, z1, holes, deep):
    """A stone wall `deep` thick with open arches (middle, half as wide, foot, head)."""
    rings = []
    for mid, half, foot, head in holes:
        arc = [(mid + half * math.cos(t), head - half + half * math.sin(t))
               for t in (math.pi * k / 12 for k in range(13))]  # fmt: skip
        rings.append([(mid - half, foot), (mid + half, foot), *arc])
        arch_ring(w, mid, half, head - half, 13 if half > 1 else 9)
    shape = box(0, z0, w.len, z1).difference(unary_union([Polygon(r) for r in rings]))
    for t in cdt(shape):
        w.m.poly([w.at(*q) for q in t], STONE)
        w.m.poly([w.at(*q, -deep) for q in t[::-1]], STONE)
    for r in rings:
        for a, b in zip(r, r[1:] + r[:1], strict=True):
            if math.dist(a, b) > 1e-6:
                w.m.poly([w.at(*a), w.at(*b), w.at(*b, -deep), w.at(*a, -deep)], TRIM)


def lantern(w, s, z):
    """A small lamp on an arm over a door."""
    m = w.m
    x, y, _ = w.at(s, z, 0.28)
    m.box(w.at(s, z, 0.14)[:2], w.n, (0.14, 0.015), z + 0.36, z + 0.39, IRON, True)
    turned(m, (x, y), [(0.0, z - 0.02), (0.05, z), (0.1, z + 0.24)], ("glass", "lampglass",
           "#dfe6dc"), 6)  # fmt: skip
    turned(m, (x, y), [(0.13, z + 0.24), (0.0, z + 0.4)], IRON, 6)


def rail_of_stone(w, s0, s1, z, pitch=0.3):
    """A pierced balustrade: a foot, short posts and a coping."""
    w.slab(s0, s1, z - 0.12, z + 0.12, 0.08, "band", back=-0.3)
    w.slab(s0, s1, z + 0.62, z + 0.8, 0.08, "band", back=-0.3)
    n = max(1, round((s1 - s0) / pitch))
    for k in range(n):
        s = s0 + (k + 0.5) * (s1 - s0) / n
        c = w.at(s, 0, -0.12)[:2]
        w.m.box(c, w.u, (0.075, 0.09), z + 0.12, z + 0.62, STONE, top=False)


def pier(m, c, r, z0, z1, n=10):
    """A round stone post with a top like an acorn."""
    rows = ((1, 0), (1.08, 0.2), (0.95, 1), (0.5, 1.9), (0, 2.2))
    turned(m, c, [(r, z0), *((r * a, z1 + r * b) for a, b in rows)], STONE, n)


def beam(m, p, q, half, mat=IRON):
    """A thin square bar between two points in space."""
    d = math.dist(p[:2], q[:2])
    v = (-(q[1] - p[1]) / d * half, (q[0] - p[0]) / d * half) if d > 1e-3 else (half, 0.0)
    at = lambda e, s, t: (e[0] + v[0] * s, e[1] + v[1] * s, e[2] + half * t)  # noqa: E731
    turns = ((-1, -1), (1, -1), (1, 1), (-1, 1))
    for i in range(4):
        a, b = turns[i], turns[(i + 1) % 4]
        m.poly([at(p, *a), at(p, *b), at(q, *b), at(q, *a)], mat)


def handrail(m, top, foot, high=0.9):
    """An iron rail down the steps from `top` to `foot`, both (x, y, z) on the stone."""
    lift = lambda p, h: (p[0], p[1], p[2] + h)  # noqa: E731
    beam(m, lift(top, high), lift(foot, high), 0.025)
    beam(m, lift(top, 0.15), lift(foot, 0.15), 0.015)
    for k in range(9):
        p = tuple(a + (b - a) * k / 8 for a, b in zip(top, foot, strict=True))
        r = 0.022 if k in (0, 8) else 0.009
        m.box(p[:2], (1.0, 0.0), (r, r), p[2] - 0.05, p[2] + high, IRON)


def fan(p, q, r, n0, n1, d):
    """The outer edge of a landing `d` deep before the walls p-q and q-r, round at the corner."""
    add = lambda c, n: (c[0] + n[0] * d, c[1] + n[1] * d)  # noqa: E731
    t0, t1 = (math.atan2(n[1], n[0]) for n in (n0, n1))
    t1 += 2 * math.pi if t1 < t0 else 0.0
    turns = (t0 + (t1 - t0) * k / 6 for k in range(7))
    arc = [(q[0] + d * math.cos(t), q[1] + d * math.sin(t)) for t in turns]
    return [p, add(p, n0), *arc, add(r, n1), r]


def scroll_gable(w, s0, s1, foot, peak):
    """The pointed gable over a door: steep sides under a coping, a field with a carved scroll, a
    knob on top."""
    w = Wall(w.m, w.at(0, 0, 0.09)[:2], w.at(w.len, 0, 0.09)[:2], w.mats)  # before the tower
    at, m, mid = w.at, w.m, (s0 + s1) / 2
    field = [(s0, foot), (s1, foot), (s1, foot + 0.7), (mid, peak), (s0, foot + 0.7)]
    m.poly([at(s, z, 0.06) for s, z in field], STONE)
    m.poly([at(s, z, -0.35) for s, z in reversed(field)], STONE)
    for s, turn in ((s0, 1), (s1, -1)):
        end = [at(s, foot, -0.35), at(s, foot, 0.06), at(s, foot + 0.7, 0.06),
               at(s, foot + 0.7, -0.35)]  # fmt: skip
        m.poly(end[::turn], STONE)
    for a, b in ((field[4], field[3]), (field[3], field[2])):
        strip(w, a, b, 0.09, 0.1, "band")
        m.poly([at(*a, 0.1), at(*b, 0.1), at(*b, -0.35), at(*a, -0.35)], TRIM)
    k = (s1 - s0) / 3.0
    carved = [(mid - k, foot + 0.45), (mid + k, foot + 0.45), (mid + 0.75 * k, foot + 1.1),
              (mid, peak - 0.35), (mid - 0.75 * k, foot + 1.1)]  # fmt: skip
    m.poly([at(s, z, 0.09) for s, z in carved], TRIM)
    for way in (-1, 1):
        c = (mid + way * 0.72 * k, foot + 0.72)
        turns = [j * math.pi / 5 for j in range(10)]
        for r, mat, out in ((0.24, DEEP, 0.11), (0.15, TRIM, 0.13)):
            m.poly([at(c[0] + r * math.cos(t), c[1] + r * math.sin(t), out) for t in turns], mat)
    knob(m, at(mid, 0, -0.12)[:2], peak - 0.05)


def knob(m, c, z, r=0.17):
    """A round stone knob on the point of a gable."""
    rows = [(0.09, z), (r, z + 0.12), (r, z + 0.26), (0.08, z + 0.42), (0.0, z + 0.45)]
    turned(m, c, rows, TRIM, 8)


def theatre_doors(m):
    """The foot of the tower: two arched doors, one under a gable with a carved scroll, broad steps
    round the corner, and the low side room with its balustrade."""
    walls = [Wall(m, a, b, MATS) for a, b in zip(FOOT, FOOT[1:], strict=False)]
    left, front, room, flank = walls
    top, half, leaf = LOW + 5.5, 0.8, 2.75
    foot = LOW + FLOOR
    head = foot + leaf + 0.3 + half
    for w, mid in ((left, 2.75), (front, front.len / 2)):
        w.flat(0, mid - half, LOW - 0.5, top, "wall")
        w.flat(mid + half, w.len, LOW - 0.5, top, "wall")
        w.flat(mid - half, mid + half, LOW - 0.5, foot, "wall")
        w.flat(mid - half, mid + half, head, top, "wall")
        doors(w, mid, half, foot, leaf, "door", True)
        lantern(w, mid, head + 0.12)
    hole = (1.0, 2.0, LOW + 2.2, LOW + 3.3)  # small and square, its glass reddish
    room.row(LOW - 0.5, top, [hole], 2, 0.25, "pane")
    room.flat(*hole, "pane0", -0.24)
    leads(room, *hole, -0.22, False, 5)
    flank.flat(0, flank.len, LOW - 0.5, top, "wall")
    for w, s0, s1 in ((left, 0.6, 1.2), (room, 0.3, room.len), (flank, 0, flank.len)):
        rail_of_stone(w, s0, s1, top)
    m.poly([(*p, top) for p in FOOT] + [(107.0, -286.0, top)], DECK)
    scroll_gable(front, 0.2, front.len - 0.2, top, LOW + 7.7)
    scroll_gable(left, 1.35, 4.15, top, LOW + 7.3)
    for p in (FOOT[1], FOOT[2]):
        pier(m, p, 0.3, LOW + 4.6, LOW + 6.4)
        turned(m, p, [(0.0, LOW + 4.0), (0.3, LOW + 4.6)], STONE, 10)
    p = left.at(1.3, 0)[:2]
    pier(m, p, 0.24, LOW + 4.8, LOW + 6.3)
    turned(m, p, [(0.0, LOW + 4.3), (0.24, LOW + 4.8)], STONE, 10)
    at = front.at
    case = Wall(m, at(0.12, 0, 0.0)[:2], at(0.78, 0, 0.0)[:2], MATS)  # the case with the programme
    case.slab(0, 0.6, foot + 1.0, foot + 1.9, 0.08, "iron")
    case.flat(0.05, 0.55, foot + 1.05, foot + 1.85, "white", 0.085)
    # six steps all round
    n0, n1 = left.n, front.n
    for k in range(7):
        rim = fan(*FOOT[:3], n0, n1, 0.85 + 0.33 * k)
        z, mat = foot - 0.17 * k, TRIM if k % 2 else STONE_TOP
        m.poly([(*FOOT[1], z), *((*p, z) for p in rim)], mat)
        for a, b in zip(rim, rim[1:], strict=False):
            m.poly([(*a, LOW - 0.6), (*b, LOW - 0.6), (*b, z), (*a, z)], mat)
    for w, s in ((left, 1.75), (left, 3.75), (front, 0.9), (front, 2.85)):
        (x0, y0, z0), (x1, y1, z1) = w.at(s, foot, 0.75), w.at(s, foot - 1.0, 2.75)
        handrail(m, (x0, y0, z0), (x1, y1, z1))
    end = front.at(front.len + 0.18, 0, 1.6)[:2]  # the low wall at the right end of the steps
    m.box(end, front.n, (1.6, 0.18), LOW - 0.6, LOW + 0.55, STONE)
    pier(m, front.at(front.len + 0.18, 0, 3.2)[:2], 0.27, LOW - 0.6, LOW + 0.6)
    # the high piece of wall between the turret and the tower
    a, b = (104.9, -286.35), (107.2, -286.95)
    w = Wall(m, a, b, MATS)
    hole = (1.3, 1.95, LOW + 8.75, LOW + 9.75)
    w.row(LOW + 5.0, LOW + 10.2, [hole], 2, 0.2, "pane")
    m.poly([(*a, LOW + 10.2), (*b, LOW + 10.2), (107.2, -284.6, LOW + 11.2),
            (104.9, -284.6, LOW + 11.2)], TILE)  # fmt: skip
    m.poly([(104.9, -284.6, LOW + 5.0), (*a, LOW + 5.0), (*a, LOW + 10.2),
            (104.9, -284.6, LOW + 11.2)], STONE)  # fmt: skip


STONE_TOP = ("limestone", "stone_8c7a71", "#8c7a71")


def turret(m):
    """The stair beside the doors: a slim round tower, its top storey a ring of small windows."""
    z = LOW
    turned(m, TURRET, [(1.3, z - 0.5), (1.3, z + 0.7), (1.2, z + 0.75), (1.2, z + 8.3)], STONE, 20)
    rows = [(1.2, z + 8.3), (1.32, z + 8.42), (1.32, z + 8.6), (1.22, z + 8.65)]
    turned(m, TURRET, rows, TRIM, 20)
    turned(m, TURRET, [(1.16, z + 8.65), (1.16, z + 9.9)], GLASS, 20)
    for x, y in ring(TURRET, 1.17, 12):
        d = ((x - TURRET[0]) / 1.17, (y - TURRET[1]) / 1.17)
        m.box((x, y), d, (0.1, 0.12), z + 8.65, z + 9.9, TRIM, top=False)
    rows = [(1.24, z + 9.9), (1.28, z + 10.2), (1.52, z + 10.35), (1.52, z + 10.5)]
    turned(m, TURRET, rows, TRIM, 20)
    m.poly([(*p, z + 9.9) for p in reversed(ring(TURRET, 1.24, 20))], TRIM)
    turned(m, TURRET, [(1.52, z + 10.5), (0.13, z + 13.3)], TILE, 20)
    turned(m, TURRET, [(0.15, z + 13.3), (0.05, z + 13.75), (0.09, z + 13.85), (0.0, z + 13.95)],
           TRIM, 8)  # fmt: skip
    for t in (math.radians(215),):  # the arched window half way up
        n = (math.cos(t), math.sin(t))
        c = (TURRET[0] + n[0] * 1.2, TURRET[1] + n[1] * 1.2)
        u = (-n[1], n[0])
        w = Wall(m, (c[0] - u[0], c[1] - u[1]), (c[0] + u[0], c[1] + u[1]), MATS)
        glazed(w, 1.0, 0.25, LOW + 5.3, LOW + 7.2, 0.03)
    t = math.radians(238)  # the theatre's name, white, left of the doors
    n = (math.cos(t), math.sin(t))
    c = (TURRET[0] + n[0] * 1.21, TURRET[1] + n[1] * 1.21)
    w = Wall(m, (c[0] + n[1], c[1] - n[0]), (c[0] - n[1], c[1] + n[0]), MATS)
    signs.plate(w, 1.0, LOW + 2.75, ("ROBERT V. VAN FOSSAN", "THEATRE"), 1.15, 0.44, 0.056)


def glazed(w, mid, half, z0, z1, out, seed=0):
    """An arched window set on a round wall: stone frame, dark glass, a grid of lead."""
    turns = [math.pi * k / 8 for k in range(9)]
    for grow, o, mat in ((0.16, out, "band"), (0.0, out + 0.03, "glass")):
        r = half + grow
        pts = [(mid - r, z0 - grow), (mid + r, z0 - grow)]
        pts += [(mid + r * math.cos(t), z1 - half + r * math.sin(t)) for t in turns]
        w.m.poly([w.at(s, z, o) for s, z in pts], MATS[mat])
    w.slab(mid - half - 0.2, mid + half + 0.2, z0 - 0.22, z0 - 0.04, out + 0.1, "band")
    leads(w, mid - half, mid + half, z0, z1, out + 0.045, True, seed)


def porch_plan(half=1.8, deep=5.4):
    """The four corners of the porch, anticlockwise from the left end of its front."""
    (x, y), n = PORCH_AT, PORCH_WAY
    ends = ((-half, 0.0), (half, 0.0), (half, -deep), (-half, -deep))
    return [(x - n[1] * s + n[0] * d, y + n[0] * s + n[1] * d) for s, d in ends]


def franklin_porch(m):
    """The square porch on Franklin Street: a round arch with doors of planks, a balustrade on top
    between four round posts, and five steps between low walls."""
    n, half, deep = PORCH_WAY, 1.8, 5.4
    u = (-n[1], n[0])
    at = lambda s, d: (PORCH_AT[0] + u[0] * s + n[0] * d, PORCH_AT[1] + u[1] * s + n[1] * d)  # noqa: E731
    a, b, back_b, back_a = porch_plan(half, deep)
    top, foot, wide, leaf = LOW + 4.6, LOW + 0.65, 0.8, 2.4
    head = foot + leaf + 0.3 + wide
    w = Wall(m, a, b, MATS)
    w.flat(0, half - wide, LOW - 0.6, top, "wall")
    w.flat(half + wide, 2 * half, LOW - 0.6, top, "wall")
    w.flat(half - wide, half + wide, LOW - 0.6, foot, "wall")
    w.flat(half - wide, half + wide, head, top, "wall")
    doors(w, half, wide, foot, leaf, "plank", False)
    lantern(w, half, head + 0.05)
    for p, q in ((b, back_b), (back_a, a)):
        s = Wall(m, p, q, MATS)
        mid = 1.6 if p == b else deep - 1.6
        s.row(LOW - 0.6, top, [(mid - 0.3, mid + 0.3, LOW + 1.9, LOW + 3.3)], 2, 0.25, "pane")
        rail_of_stone(s, 0.0, s.len, top)
        s.slab(-0.08, s.len, LOW - 0.6, LOW + 0.7, 0.1, "wall")
    m.poly([(*p, top) for p in (a, b, back_b, back_a)], DECK)
    rail_of_stone(w, 0.3, 2 * half - 0.3, top)
    for x in (-1, 1):
        pier(m, at(x * (half - 0.25), -0.25), 0.3, top - 0.2, top + 0.65)
        end = 1.75
        m.box(at(x * 1.15, end / 2), n, (end / 2, 0.2), LOW - 0.6, LOW + 0.5, STONE)
        pier(m, at(x * 1.15, end), 0.26, LOW - 0.6, LOW + 0.55)
    for k in range(5):
        m.box(at(0, 0.15 + 0.32 * k), n, (0.18, 0.96), LOW - 0.6, foot - 0.17 * k, STONE_TOP)


def chimney(m):
    """The round chimney north of the nave, with a crown of small arches."""
    c, z = (114.6, -264.4), LOW
    turned(m, c, [(1.0, z + 5.0), (0.86, z + 9.0), (0.78, z + 13.4)], STONE, 16)
    turned(m, c, [(0.7, z + 13.4), (0.7, z + 14.3)], SHADE, 16)
    for x, y in ring(c, 0.82, 10):
        d = ((x - c[0]) / 0.82, (y - c[1]) / 0.82)
        m.box((x, y), d, (0.1, 0.11), z + 13.4, z + 14.3, STONE, top=False)
    turned(m, c, [(0.72, z + 14.2), (0.95, z + 14.3), (0.95, z + 14.7), (0.0, z + 14.7)], STONE, 16)


def tower(m, c, low, turn=0.0):
    """The round tower: a shaft with slim arched windows, a pierced balustrade, a belfry like a
    grid of stone, a heavy cornice and a tall cone of tile with a cross."""
    up = lambda rows: [(r, z + low) for r, z in rows]  # noqa: E731
    turned(m, c, up([(2.3, -0.6), (2.3, 5.4), (3.0, 5.42), (2.86, 11.2), (2.72, 15.4)]), STONE,
           32, turn)  # fmt: skip
    turned(m, c, up([(2.72, 15.4), (3.05, 15.6), (3.05, 15.95), (2.95, 16.1), (0.0, 16.1)]), TRIM,
           32, turn)  # fmt: skip
    spots = ring(c, 2.86, 16, turn)
    for k, (x, y) in enumerate(spots):  # the balustrade: posts, a cross of stone between them
        d = ((x - c[0]) / 2.86, (y - c[1]) / 2.86)
        m.box((x, y), d, (0.11, 0.2), low + 16.1, low + 17.0, STONE, top=False)
        x1, y1 = spots[(k + 1) % 16]
        mid, long = ((x + x1) / 2, (y + y1) / 2), math.dist((x, y), (x1, y1))
        u = ((x1 - x) / long, (y1 - y) / long)
        m.box(mid, u, (0.08, 0.08), low + 16.1, low + 17.0, STONE, top=False)
        m.box(mid, u, (0.24, 0.08), low + 16.42, low + 16.68, STONE, True)
    turned(m, c, up([(2.7, 17.0), (2.98, 17.0), (2.98, 17.2), (2.7, 17.2), (2.7, 17.0)]), TRIM, 32,
           turn)  # fmt: skip
    for x, y in spots:  # the grid
        d = ((x - c[0]) / 2.86, (y - c[1]) / 2.86)
        at = (c[0] + d[0] * 2.62, c[1] + d[1] * 2.62)
        m.box(at, d, (0.2, 0.12), low + 17.2, low + 21.5, TRIM, top=False)
    for z in (18.6, 20.0):
        rows = [(2.42, z), (2.8, z), (2.8, z + 0.17), (2.42, z + 0.17), (2.42, z)]
        turned(m, c, up(rows), TRIM, 32, turn)
    turned(m, c, up([(0.7, 16.1), (0.7, 21.5)]), SHADE, 8, turn)
    # behind the uppermost row it is dark: one sees two rows of openings
    turned(m, c, up([(2.5, 20.05), (2.5, 21.5)]), SHADE, 32, turn)
    m.poly([(*p, low + 20.05) for p in reversed(ring(c, 2.5, 32, turn))], SHADE)
    turned(m, c, up([(0.0, 21.4), (2.85, 21.4), (2.85, 21.75), (3.0, 21.9), (3.0, 22.2),
                     (3.18, 22.45)]), TRIM, 32, turn)  # fmt: skip
    turned(m, c, up([(3.18, 22.45), (3.24, 22.47), (3.24, 22.82)]), PALE_RING, 32, turn)
    turned(m, c, up([(3.24, 22.82), (2.35, 23.0)]), TILE, 32, turn)
    turned(m, c, up([(2.35, 23.0), (0.27, 31.0)]), TILE, 32, turn)
    turned(m, c, up([(0.29, 31.0), (0.09, 32.2), (0.13, 32.3), (0.0, 32.4)]), TRIM, 10)
    u = (0.777, -0.629)
    m.box(c, u, (0.05, 0.05), low + 32.3, low + 33.0, DEEP)
    m.box(c, u, (0.24, 0.05), low + 32.6, low + 32.72, DEEP, True)

    def window(angle, half, z0, z1, r):
        n = (math.cos(angle), math.sin(angle))
        o = (c[0] + n[0] * r, c[1] + n[1] * r)
        w = Wall(m, (o[0] + n[1], o[1] - n[0]), (o[0] - n[1], o[1] + n[0]), MATS)
        glazed(w, 1.0, half, z0 + low, z1 + low, 0.0, round(angle * 100))

    south = math.atan2(-0.894, -0.447)  # over the right door
    window(south, 0.62, 7.9, 10.9, 2.95)
    for k in range(8):
        window(south + math.pi / 8 + math.pi * k / 4, 0.33, 11.8, 14.9, 2.85)
    with m.inferred():
        window(south + math.pi / 2, 0.62, 7.9, 10.9, 2.95)
