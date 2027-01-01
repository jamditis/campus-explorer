"""Richards Hall (about 1885), the college's grey-green wooden house beside Knox Hall: a hipped roof
with a gable to the street and an arched window in it, wide eaves on small brackets, a pillared
porch, and a white wing behind with a bay of two floors.

Places, eaves and ridges are from the 2023 scan. The front is from the register's photograph of
1977; colours, the dark porch, the bay and the red side door were seen in street-level imagery,
October 2026, by eye. UNVERIFIED: the north side, the back, and the sizes of the windows.
"""

import garden
from houseparts import clad, gable, hipped, stairs, win
from quad import Frame
from shapely.ops import unary_union
from techcenter import GLASS

ID = "786595796"
WHITE = ("plaster", "trim_ecebe4", "#ecebe4")
DARK = ("wood", "trim_3a3532", "#3a3532")
RED = ("wood", "trim_74352b", "#74352b")
OCHRE = ("wood", "trim_ddd4ba", "#ddd4ba")
TAN = ("wood", "trim_cdbb93", "#cdbb93")
GREY = ("concrete", "trim_a19c92", "#a19c92")
CABINET = ("metal", "trim_8d9290", "#8d9290")
ROOF = ("shingle", "roof_4e4f51", "#4e4f51")
CHIMNEY = ("brick", "wall_brick_7d4c3d", "#7d4c3d")
MATS = {"wall": ("siding", "wall_siding_969d90", "#969d90"), "case": WHITE, "sash": WHITE,
        "glass": GLASS, "trim": WHITE, "base": GREY, "ochre": OCHRE, "tan": TAN, "red": RED,
        "dark": DARK,
        "white": ("siding", "wall_siding_e6e4da", "#e6e4da")}  # fmt: skip
PORCH = {"white": GREY, "floor": GREY, "rail": DARK}
LOW, FLOOR, EAVE = 39.2, 40.75, 48.75
E0, E1, N0, N1 = 1.55, 11.6, 2.45, 13.35
MID, HALF, PEAK, CROSS = 7.95, 2.9, 50.95, (6.0, 50.8)  # the front gable, the ridge along the house
WING = (E1, 16.3, 2.3, 8.4, 47.75, 49.6)
BACK = (16.3, 19.5, 0.7, 8.4, 44.2, 45.9)
LOWER = (E1, 15.4, 8.4, 13.3, 44.7)
BAY = [(5.4, N0), (5.9, 0.95), (8.2, 0.95), (8.7, N0)]
PORTICO = (-0.75, 6.35, 9.75)
UP, DOWN = (44.75, 46.6), (41.3, 43.35)


def frame(m=None):
    return Frame(m, (74.97, -218.34), 5.6)


def rect(f, e0, e1, n0, n1):
    return f.ring([(e0, n0), (e1, n0), (e1, n1), (e0, n1)])


def footprint():
    f = frame()
    parts = [(E0, E1, N0, N1), WING[:4], BACK[:4], LOWER[:4], (-1.9, E0, *PORTICO[1:]),
             (14.4, 16.6, -1.0, 2.35)]  # fmt: skip
    return unary_union([f.ring(BAY), *(rect(f, *q) for q in parts)]).buffer(0)


def plaza():
    f = frame()
    return rect(f, -7.5, -1.9, 7.1, 9.0)


def boards(f, a, b, wins, top=None, mat="wall", high=EAVE - 0.1):
    w = clad(f, a, b, MATS, [(LOW, 40.45, "base"), (40.45, high, mat)], wins, top, wide=0.13)
    for s in (0, w.len - 0.16):
        w.slab(s, s + 0.16, 40.45, high - 0.4, 0.03, "case")
    return w


def caps(w, wins):
    """The small shelf over each window of the old house."""
    for q in wins:
        if not q.rise:
            w.slab(q.s - q.wide / 2 - 0.22, q.s + q.wide / 2 + 0.22, q.z1 + 0.16, q.z1 + 0.24, 0.13,
                   "case")  # fmt: skip


def tan(w, wins):
    """Frames of cream and tan round the windows of the white side."""
    for q in wins:
        a, b = q.s - q.wide / 2, q.s + q.wide / 2
        for s in (a - 0.1, b):
            w.slab(s, s + 0.1, q.z0, q.z1, 0.06, "tan")
        w.slab(a - 0.1, b + 0.1, q.z1, q.z1 + 0.1, 0.07, "tan")
        w.slab(a - 0.14, b + 0.14, q.z0 - 0.08, q.z0, 0.09, "tan")


def eave(w, gap=None):
    """The frieze and its row of small brackets."""
    w.slab(0, w.len, EAVE - 0.5, EAVE - 0.2, 0.03, "case")
    n = round(w.len / 0.55)
    for k in range(n):
        s = (k + 0.5) * w.len / n
        if not gap or not gap[0] < s < gap[1]:
            w.slab(s - 0.05, s + 0.05, EAVE - 0.5, EAVE - 0.2, 0.32, "case")


def building(m, ground):
    f = frame(m)
    s = lambda n: N1 - n  # noqa: E731
    wins = [
        win(s(n), 0.95, *z, (2, 4) if z == UP else (1, 2)) for n in (11.6, 4.3) for z in (UP, DOWN)
    ]
    wins += [win(s(MID), 0.62, 48.35, 49.5, (1, 2), rise=0.31)]
    w = boards(f, (E0, N1), (E0, N0), wins, [(s(MID - HALF), EAVE - 0.1), (s(MID), PEAK - 0.12),
                                            (s(MID + HALF), EAVE - 0.1)])  # fmt: skip
    caps(w, wins)
    eave(w, (s(MID + HALF), s(MID - HALF)))
    entrance(w, s(MID))
    with m.inferred():
        others(f)
    white(f)
    roofs(f)
    portico(f, ground)
    hood(f, ground)


def entrance(w, s):
    w.slab(s - 1.05, s + 1.05, FLOOR, 43.6, 0.05, "case")
    w.slab(s - 0.5, s + 0.5, FLOOR, 43.0, 0.08, "dark")
    for a in (s - 0.92, s + 0.62):
        w.flat(a, a + 0.3, 41.4, 43.0, "glass", 0.06)
    w.flat(s - 0.9, s + 0.9, 43.12, 43.42, "glass", 0.06)


def others(f):
    rows = lambda *q: [win(x, 0.95, *z) for x in q for z in (UP, DOWN)]  # noqa: E731
    w = boards(f, (E1, N1), (E0, N1), rows(2.4, 7.6), [(E1 - CROSS[0], CROSS[1] - 0.1)])
    caps(w, rows(2.4, 7.6))
    eave(w)
    boards(f, (E1, N0), (E1, N1), rows(8.4))
    wins = [*rows(2.2), win(1.6, 0.8, 39.75, 40.25), win(8.6, 0.8, 39.75, 40.25)]
    w = boards(f, (E0, N0), (E1, N0), wins, [(CROSS[0] - E0, CROSS[1] - 0.1)], "white")
    tan(w, wins)
    eave(w, (BAY[0][0] - E0, BAY[3][0] - E0))


def white(f):
    """The bay with its ochre panels, the white wing and the low parts behind."""
    for a, b in zip(BAY, BAY[1:], strict=False):
        d = ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5
        front = d > 2
        spots = (d / 2 - 0.55, d / 2 + 0.55) if front else (d / 2,)
        wins = [win(s, 0.72, *z, (1, 2)) for s in spots for z in ((44.72, 46.7), (41.25, 43.45))]
        fields = [(LOW, 40.45, "base")]
        for z0, z1, mat in ((40.45, 41.2, "ochre"), (41.2, 43.5, "white"), (43.5, 44.65, "ochre"),
                            (44.65, 46.7, "white"), (46.7, 47.7, "ochre")):  # fmt: skip
            fields.append((z0, z1, mat))
        w = clad(f, a, b, MATS, fields, wins)
        tan(w, wins)
        for z in (40.45, 41.12, 43.5, 44.57, 46.72, 47.55):
            w.slab(0, d, z, z + 0.09, 0.04, "case")
        for s in (0, d - 0.1):
            w.slab(s, s + 0.1, 40.45, 47.6, 0.045, "case")
    hipped(f, (BAY[0][0], BAY[3][0], BAY[1][1], N0 + 0.3), 0.2, 47.75, 48.1, ROOF, WHITE, 0.18)
    with f.m.inferred():
        for e0, e1, n0, n1, top, peak in (WING, BACK):
            mid = (n1 - n0) / 2
            up = [win(s, 0.9, *z) for s in (1.2, 3.4) for z in ((44.7, 46.3), (41.3, 42.9))]
            up = up if top > 46 else [win(1.6, 0.9, 41.4, 42.9)]
            args = {"mat": "white", "high": top - 0.05}
            boards(f, (e0, n0), (e1, n0), up[:3] if top > 46 else up, **args)
            boards(f, (e1, n0), (e1, n1), [win(q.s + 1.2, q.wide, q.z0, q.z1) for q in up],
                   [(mid, peak - 0.1)], **args)  # fmt: skip
            boards(f, (e1, n1), (e0, n1), [], **args)
            if n0 < N0 - 1:  # the end that stands out past the wing
                boards(f, (e0, WING[2]), (e0, n0), [], **args)
            else:  # the wing stands a little before the house
                clad(f, (e0, N0), (e0, n0), MATS,
                     [(LOW, 40.45, "base"), (40.45, top - 0.05, "white")], [])  # fmt: skip
            for low in (n0 - 0.35, n1 + 0.35):
                pitch_e(f, (e0 - 1.2, e1 + 0.35), low, (n0 + n1) / 2, top - 0.1, peak + 0.05)
        e0, e1, n0, n1, top = LOWER
        boards(
            f, (e1, n0), (e1, n1), [win(2.4, 1.9, 41.5, 43.0, (1, 2), True)], mat="white", high=top
        )
        boards(f, (e1, n1), (e0, n1), [win(1.9, 0.9, 41.5, 43.0)], mat="white", high=top)
        f.solid(e0, e1 + 0.25, n0, n1 + 0.25, top - 0.1, top + 0.1, WHITE, True)
        q = [(e0, n0, top + 0.6), (e1 + 0.25, n0, top + 0.12)]
        q += [(e1 + 0.25, n1 + 0.25, top + 0.12), (e0, n1 + 0.25, top + 0.6)]
        f.face(q, ROOF)
        f.face([(e0, n1 + 0.25, top), (e1 + 0.25, n1 + 0.25, top), q[3]], WHITE, (0, 1, 0))


def pitch_e(f, run, low, mid, z0, z1, thick=0.2):
    """A slope whose ridge runs along e."""
    way = 1 if low > mid else -1
    top = [(run[0], low, z0), (run[1], low, z0), (run[1], mid, z1), (run[0], mid, z1)]
    under = [(e, n, z - thick) for e, n, z in top]
    f.face(top, ROOF, (0, way, 3))
    f.face(under, WHITE, (0, 0, -1))
    f.face([under[0], under[1], top[1], top[0]], WHITE, (0, way, 0))
    f.face([under[1], under[2], top[2], top[1]], WHITE, (1, 0, 0))
    f.face([under[0], under[3], top[3], top[0]], WHITE, (-1, 0, 0))


def pitch_n(f, low, mid, run, z0, z1, thick=0.2):
    way = 1 if low > mid else -1
    top = [(low, run[0], z0), (low, run[1], z0), (mid, run[1], z1), (mid, run[0], z1)]
    under = [(e, n, z - thick) for e, n, z in top]
    f.face(top, ROOF, (way, 0, 3))
    f.face(under, WHITE, (0, 0, -1))
    f.face([under[0], under[1], top[1], top[0]], WHITE, (way, 0, 0))
    for a, b, side in ((0, 3, -1), (1, 2, 1)):
        f.face([under[a], under[b], top[b], top[a]], WHITE, (0, side, 0))


def roofs(f):
    out, (ridge, high) = 0.6, CROSS
    drop = lambda e: EAVE + (high - EAVE) * (1 - abs(e - ridge) / (ridge - E0))  # noqa: E731
    for n0, n1 in ((N0 - out, MID - HALF), (MID + HALF, N1 + out)):  # beside the front gable
        pitch_n(f, E0 - out, ridge, (n0, n1), drop(E0 - out), high)
    far = E1 + 0.35
    pitch_n(f, far, ridge, (N0 - out, N1 + out), EAVE - 0.05, high)
    for low in (MID - HALF - 0.5, MID + HALF + 0.5):
        rise = (PEAK - EAVE) * (0.5 / HALF)
        pitch_e(f, (E0 - out, E1 + 0.2), low, MID, EAVE - rise, PEAK + 0.05)
    f.solid(9.0, 9.7, 8.6, 9.3, 50.0, 52.0, CHIMNEY)
    f.solid(3.7, 4.4, 10.4, 11.1, 49.6, 51.9, CHIMNEY)


def portico(f, ground):
    e0, n0, n1 = PORTICO
    mid = (n0 + n1) / 2
    f.solid(e0, E0, n0, n1, LOW, FLOOR, GREY)
    stairs(f, (e0, n0 + 0.6, n1 - 0.6), FLOOR, ground, PORCH, rails=False)
    for n in (n0 + 0.16, n0 + 0.6, n1 - 0.6, n1 - 0.16):
        f.solid(e0 + 0.06, e0 + 0.26, n - 0.1, n + 0.1, FLOOR, 43.7, DARK)
        f.solid(e0 + 0.02, e0 + 0.3, n - 0.14, n + 0.14, 43.55, 43.7, DARK, True)
    f.solid(e0, E0, n0, n1, 43.7, 44.0, DARK, True)
    f.solid(e0 - 0.15, E0, n0 - 0.15, n1 + 0.15, 44.0, 44.12, WHITE, True)
    gable(f, (e0 + 0.05, n1 - 0.05), (e0 + 0.05, n0 + 0.05), 44.12, 45.2, MATS, "case")
    for low in (n0 - 0.25, n1 + 0.25):
        pitch_e(f, (e0 - 0.25, E0), low, mid, 44.1, 45.4, 0.13)


def hood(f, ground):
    """The side entrance on the south: a small gable on two posts over a red door."""
    e0, e1, n0, n1 = 14.55, 16.45, -0.35, WING[2]
    f.solid(e0, e1, n0, n1, LOW, 40.7, GREY)
    f.solid(e0 + 0.2, e1 - 0.2, n0 - 0.32, n0, LOW, 40.5, GREY)
    f.solid(e0 + 0.2, e1 - 0.2, n0 - 0.64, n0 - 0.32, LOW, 40.32, GREY)
    for e in (e0 + 0.12, e1 - 0.12):
        f.solid(e - 0.07, e + 0.07, n0 + 0.05, n0 + 0.19, 40.7, 43.2, WHITE)
    f.solid(e0, e1, n0, n1, 43.2, 43.4, WHITE, True)
    mid = (e0 + e1) / 2
    gable(f, (e0, n0 + 0.03), (e1, n0 + 0.03), 43.4, 44.15, MATS, "white")
    for low in (e0 - 0.2, e1 + 0.2):
        pitch_n(f, low, mid, (n0 - 0.2, n1), 43.35, 44.35, 0.12)
    f.solid(mid - 0.62, mid + 0.62, n1 - 0.05, n1, 40.7, 43.0, WHITE)
    f.solid(mid - 0.46, mid + 0.46, n1 - 0.09, n1, 40.72, 42.8, RED)


def build(m, p):
    building(m, p.z)
    f = frame(m)
    for n, r, high in ((3.2, 1.0, 1.5), (5.0, 0.8, 1.1), (11.0, 0.9, 1.3), (12.8, 1.1, 1.7)):
        spot = f.at(0.4, n)
        garden.bush(m, spot, p.z(*spot), r, high)
    with m.inferred():  # a cabinet of grey metal and a black bin on the lawn
        c = f.at(-4.6, 3.4)
        m.box(c, (1.0, 0.0), (0.45, 0.3), p.z(*c) - 0.1, p.z(*c) + 1.15, CABINET)
        garden.bin_(m, f.at(-5.8, 5.0), p.z(*f.at(-5.8, 5.0)))
