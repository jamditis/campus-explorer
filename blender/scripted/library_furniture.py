"""Furniture of a library for `fitout.py`: ranges of shelves, carrels, glass study pods, tables of
readers, service counters and hanging lines of light; oak tables on trestles, window casings, a
striped rug and small things. After the university's photographs of Sprague Library's first level
and of the library in Bloomfield (its tour pages, 2022 to 2026); sizes by eye. Pure Python (no bpy).

The books are a picture (viewer/library-math.js): each shelf is ROW high, and the picture begins at
a multiple of ROW over the sea, so a floor with a range on it lies at such a height."""

import math

import office
import rounded

ROW = 0.32
OAK, BEIGE, DARK, STEEL = "#c2925a", "#cbc4b3", "#2b2d31", "#a9abad"
TEAL, WHITE, LAMP = "#1f5a5c", "#e9e8e4", "#f6f7fb"
PAPER = "#a4a4a4"  # under the picture of the books: each has the colour of its own cloth
WOOD, SHELF = ("oak", "wood", OAK), ("shelf", "metal", BEIGE)
BIRCH = ("birch", "wood", "#dac197")


def bookcase(f, e):
    """A range of shelves `width` long with books on both sides, `shelves` over each other, between
    two oak ends; with `back` it stands against a wall, its books before it. `top` lays an oak board
    on a low one."""
    w, n, deep = e.get("width", 3.0) / 2, e.get("shelves", 7), e.get("depth", 0.56)
    d0, d1 = (0.0, deep) if e.get("back") else (-deep / 2, deep / 2)
    high, lip, rib = n * ROW, 0.045, 0.025
    near = d0 if e.get("back") else d0 + lip
    out = [f.box(-w + 0.03, w - 0.03, near, d1 - lip, 0.0, high, "books", "books", PAPER)]
    sides = [(d1 - lip, d1)] + ([] if e.get("back") else [(d0, d0 + lip)])
    bays = max(1, round(2 * (w - 0.03) / 0.92))
    for a, b in sides:
        out += [
            f.box(-w + 0.03, w - 0.03, a, b, k * ROW, k * ROW + 0.022, *SHELF) for k in range(n)
        ]
        for k in range(1, bays):
            s = -w + 0.03 + k * 2 * (w - 0.03) / bays
            out.append(f.box(s - rib / 2, s + rib / 2, a, b - 0.004, 0.0, high, *SHELF))
    for s in (-w, w - 0.03):
        out.append(f.box(s, s + 0.03, d0 - 0.01, d1 + 0.01, 0.0, high + 0.06, *WOOD))
    board = (*WOOD,) if e.get("top") else SHELF
    out.append(f.box(-w + 0.03, w - 0.03, d0, d1, high, high + 0.03, *board))
    if not e.get("top") and not e.get("back"):  # a card with its call numbers on each end
        for s in (-w - 0.006, w):
            out.append(f.box(s, s + 0.006, -0.11, 0.11, 1.5, 1.64, "card", "paint", WHITE))
    return out


def reader_chair(f, colour=OAK, leg=TEAL):
    """A chair with a bent wooden seat and back on a frame of square tubes."""
    wood, steel = ("chair_" + colour[1:], "wood", colour), ("legs_" + leg[1:], "metal", leg)
    out = [rounded.slab(f, -0.22, 0.22, -0.20, 0.24, 0.43, 0.455, *wood, r=0.05)]
    out.append(rounded.slab(f, -0.21, 0.21, -0.25, -0.225, 0.60, 0.84, *wood, r=0.01))
    for s in (-0.215, 0.19):
        out.append(f.box(s, s + 0.025, -0.24, -0.215, 0.0, 0.80, *steel))
        out.append(f.box(s, s + 0.025, 0.19, 0.215, 0.0, 0.43, *steel))
        out.append(f.box(s, s + 0.025, -0.215, 0.19, 0.40, 0.425, *steel))
    return out


def study_table(f, e):
    """A table on four square legs with `seats` chairs on each long side: of oak on `leg`s of one
    colour, or office chairs of `chair`. `lamp`: a reading lamp with a white shade in its middle."""
    w, deep, n = e.get("width", 1.8) / 2, e.get("depth", 1.2) / 2, e.get("seats", 2)
    leg, top = e.get("leg", TEAL), e.get("top", "#d9d7d0")
    steel = ("legs_" + leg[1:], "metal", leg)
    kind = "wood" if e.get("wood") else "plastic"
    out = [rounded.slab(f, -w, w, -deep, deep, 0.715, 0.75, "top_" + top[1:], kind, top, r=0.04)]
    for s in (-w + 0.05, w - 0.11):
        for d in (-deep + 0.05, deep - 0.11):
            out.append(f.box(s, s + 0.06, d, d + 0.06, 0.0, 0.715, *steel))
    for i in range(n):
        s = (i - (n - 1) / 2) * 2 * w / n
        for side, turn in ((-1, 0.0), (1, 180.0)):
            g = f.moved(s, side * (deep + 0.16), turn)
            out += (
                office.side_chair(g, e["chair"], e.get("back"))
                if e.get("chair")
                else reader_chair(g, e.get("seat", OAK), leg)
            )
    if e.get("lamp"):
        out.append(
            rounded.turned(
                f,
                (0, 0, 0.75),
                [(0.0, 0.09), (0.02, 0.09), (0.03, 0.02), (0.3, 0.02)],
                "dark",
                "metal",
                DARK,
                n=10,
            )
        )
        out.append(
            rounded.turned(
                f, (0, 0, 0.75), [(0.26, 0.2), (0.4, 0.03)], "shade", "paint", WHITE, n=14
            )
        )
    return out


def carrel(f, e):
    """A desk for one: oak sides, a shelf over it, its chair; `double`: another back to back."""
    w, deep = e.get("width", 0.95) / 2, 0.66
    out = []
    for g in (f, f.moved(0.0, 2 * deep, 180.0)) if e.get("double") else (f,):
        out.append(g.box(-w, w, 0.02, deep - 0.03, 0.70, 0.73, *WOOD))
        out.append(g.box(-w, w, deep - 0.03, deep - 0.003, 0.12, 1.28, *WOOD))
        for s in (-w, w - 0.03):
            out.append(g.box(s, s + 0.03, 0.0, deep - 0.03, 0.12, 1.28, *WOOD))
            for d in (0.02, deep - 0.09):
                leg = (s + 0.002, s + 0.028, d, d + 0.04, 0.0, 0.12)
                out.append(g.box(*leg, "legs_" + TEAL[1:], "metal", TEAL))
        out.append(g.box(-w + 0.03, w - 0.03, deep - 0.25, deep - 0.03, 1.1, 1.125, *WOOD))
        if e.get("seat", 1):
            out += reader_chair(g.moved(0.0, -0.12))
    return out


def pod(f, e):
    """A glass room in the room, `width` by `depth` round `at`, open at the top under grey fins:
    birch posts and beams, a white back wall with a screen on birch, a grey side, a door of glass
    that stands open, and a long round table with its chairs. It is entered from the near side."""
    w, deep, h = e.get("width", 4.4) / 2, e.get("depth", 4.2) / 2, 2.45
    t, glass = 0.012, ("pod_glass", "glass", "#9fb3bd")
    out = []
    for s in (-w, w - 0.16):
        for d in (-deep, deep - 0.16):
            out.append(f.box(s, s + 0.16, d, d + 0.16, 0.0, h, *BIRCH))
    for d in (-deep, deep - 0.12):
        out.append(f.box(-w + 0.16, w - 0.16, d, d + 0.12, h - 0.24, h, *BIRCH))
    for s in (-w, w - 0.12):
        out.append(f.box(s, s + 0.12, -deep + 0.16, deep - 0.16, h - 0.24, h, *BIRCH))
    low, top, door = 0.05, h - 0.24, -w + 0.16 + 0.95
    out.append(f.box(door, w - 0.16, -deep + 0.05, -deep + 0.05 + t, low, top, *glass))
    for z0, z1 in ((0.0, low), (top - 0.04, top)):
        out.append(
            f.box(door, w - 0.16, -deep + 0.03, -deep + 0.09, z0, z1, "rail", "metal", "#d5d3cd")
        )
    g = f.moved(-w + 0.17, -deep + 0.05)  # the leaf, swung out
    out.append(g.box(0.0, t, -0.93, 0.0, 0.01, top - 0.05, *glass))
    for s in (-0.05, 0.05):
        out.append(g.box(s - 0.012, s + 0.012, -0.87, -0.845, 0.8, 1.35, "metal", "metal", STEEL))
    out.append(f.box(w - 0.06, w - 0.06 + t, -deep + 0.16, deep - 0.16, low, top, *glass))
    out.append(
        f.box(
            -w + 0.05, -w + 0.09, -deep + 0.16, deep - 0.16, 0.0, top, "felt", "carpet", "#a9aaa3"
        )
    )
    out.append(
        f.box(
            -w + 0.16, w - 0.16, deep - 0.11, deep - 0.06, 0.0, top, "white", "plastic", "#e4e4e1"
        )
    )
    out.append(f.box(-0.85, 0.85, deep - 0.13, deep - 0.11, 0.0, top, *BIRCH))
    out.append(f.box(-0.72, 0.72, deep - 0.18, deep - 0.13, 1.12, 1.95, "dark", "metal", DARK))
    out.append(
        f.box(-0.70, 0.70, deep - 0.185, deep - 0.18, 1.14, 1.93, "screens", "paint", "#1a2333")
    )
    for side in (  # the boards outside, on the closed side and on the back
        (-w + 0.01, -w + 0.05, -deep + 0.16, deep - 0.16),
        (-w + 0.16, w - 0.16, deep - 0.06, deep - 0.02),
    ):
        out.append(f.box(*side, 0.0, top, *BIRCH))
    n = int((2 * w - 0.3) / 0.3)
    for i in range(1, n):
        s = -w + 0.15 + i * (2 * w - 0.3) / n
        out.append(
            f.box(
                s - 0.012,
                s + 0.012,
                -deep + 0.02,
                deep - 0.02,
                h,
                h + 0.16,
                "fins",
                "plastic",
                "#8b8d8c",
            )
        )
    r, half = 0.6, 0.5  # the table: two half circles and what is between them
    ring = [(-half - r * math.sin(a), -r * math.cos(a)) for a in _turns()][::-1]
    ring = [(half + r * math.sin(a), -r * math.cos(a)) for a in _turns()] + ring
    out.append(("white", "plastic", "#e4e4e1", f.ring(ring), f.z + 0.72, f.z + 0.75))
    for s in (-0.6, 0.6):
        out.append(f.box(s - 0.03, s + 0.03, -0.25, 0.25, 0.0, 0.72, "metal", "metal", STEEL))
    for s, d, turn in (
        (-0.5, -0.85, 0),
        (0.5, -0.85, 0),
        (-0.5, 0.85, 180),
        (0.5, 0.85, 180),
        (-1.35, 0.0, -90),
        (1.35, 0.0, 90),
    ):
        out += office.side_chair(f.moved(s, d, turn), "#46606a", "#c9c7c1")
    return out


def _turns():
    return [math.pi * k / 10 for k in range(11)]


def counter(f, e):
    """A service desk `width` long that is met from ahead: an oak front with a pale top over a lower
    desk for those who work there, with `monitor`s, and a clear screen on it."""
    w, h, n = e.get("width", 2.4) / 2, e.get("height", 1.08), e.get("monitor", 1)
    out = [
        f.box(-w, w, -0.05, 0.0, 0.1, h - 0.04, *WOOD),
        f.box(-w + 0.02, w - 0.02, -0.07, -0.02, 0.0, 0.1, "dark", "metal", DARK),
        f.box(-w - 0.02, w + 0.02, -0.34, 0.03, h - 0.04, h, "desk_top", "wood", "#d3b184"),
        f.box(-w, w, -0.85, -0.05, 0.70, 0.73, "desk_top", "wood", "#d3b184"),
    ]
    for k in range(1, max(1, round(2 * w / 0.9))):  # the joints of its front
        s = -w + k * 2 * w / max(1, round(2 * w / 0.9))
        out.append(f.box(s - 0.004, s + 0.004, 0.0, 0.002, 0.1, h - 0.04, "dark", "metal", DARK))
    for s in (-w, w - 0.03):
        out.append(f.box(s, s + 0.03, -0.85, -0.05, 0.0, h - 0.04, *WOOD))
    for i in range(n):
        g = f.moved((i - (n - 1) / 2) * 2 * w / n, -0.95)
        out += office.monitor(g.moved(0.0, 0.5)) + office.chair(g.moved(0.0, -0.25), "#3a3d42")
        if e.get("screen"):
            out.append(
                g.box(-0.45, 0.45, 0.80, 0.806, h, h + 0.75, "pod_glass", "glass", "#9fb3bd")
            )
    return out


def pendant(f, e):
    """A hanging line of light, `length` along `face`, its lens `height` over the floor, on a rod
    every 2.4 m up to the ceiling at `ceiling`."""
    half, z, top = e.get("length", 7.2) / 2, e.get("height", 2.55), e.get("ceiling", 2.95)
    body = ("fixture", "metal", "#b9bbbd")
    out = [
        f.box(-0.08, 0.08, -half, half, z + 0.01, z + 0.08, *body),
        f.box(-0.065, 0.065, -half + 0.02, half - 0.02, z, z + 0.01, "light", "paint", LAMP),
    ]
    n = max(2, round(2 * half / 2.4))
    for k in range(n):
        d = -half + (k + 0.5) * 2 * half / n
        out.append(f.box(-0.012, 0.012, d - 0.012, d + 0.012, z + 0.08, top, *body))
    return out


def false_ceiling(f, e):
    """The board over a lower ceiling of `width` by `depth`, `height` over the floor: the tiles of a
    `ceiling` hang under it."""
    w, deep = e.get("width", 3.0) / 2, e.get("depth", 3.0) / 2
    h = e.get("height", 2.7)
    return [f.box(-w, w, -deep, deep, h, h + 0.03, "false_ceiling", "plaster", "#eceae5")]


def bin_(f, e):
    """A round bin with a dark mouth."""
    r, colour = e.get("width", 0.5) / 2, e.get("colour", "#26374f")
    body = [(0.0, r - 0.01), (0.02, r), (0.84, r), (0.86, r - 0.01)]
    return [
        rounded.turned(f, (0, 0, 0), body, "bin_" + colour[1:], "metal", colour, n=20),
        rounded.turned(f, (0, 0, 0), [(0.86, 0.1), (0.866, 0.1)], "dark", "metal", DARK, n=12),
    ]


def nap_pod(f, e):
    """A reclining seat for a nap under a white half globe, the sleeper's feet ahead."""
    white, black = ("pod_shell", "plastic", "#eceae6"), ("pod_seat", "plastic", "#2a2c30")
    line = [(-0.72, 0.80), (-0.25, 0.44), (0.2, 0.56), (0.55, 0.62), (1.05, 0.44)]
    loops = [
        [(-0.3, d, z), (0.3, d, z), (0.33, d, z + 0.11), (-0.33, d, z + 0.11)] for d, z in line
    ]
    out = [rounded.loft(f, loops, *black, smooth=False)]
    loops = [
        [(s * 0.9, d, z - 0.07) for s, d, z in ring[:2]]
        + [
            (s, d, z + 0.02)
            for s, d, z in ((0.37, ring[0][1], ring[0][2]), (-0.37, ring[0][1], ring[0][2]))
        ]
        for ring in loops
    ]
    out.append(rounded.loft(f, loops, *white, smooth=False))
    out.append(
        rounded.turned(
            f, (0, -0.1, 0), [(0.0, 0.36), (0.05, 0.34), (0.09, 0.1), (0.42, 0.08)], *white, n=18
        )
    )
    # the globe: a shell round the head, open to the front, `turn` from its back to its rim
    r, cut = 0.62, 9
    for k in range(cut):  # bands from the pole behind the head
        a0, a1 = (math.radians(100) * j / cut for j in (k, k + 1))
        band = []
        for a, q in ((a0, r), (a1, r), (a1, r - 0.03), (a0, max(r - 0.03, 0.0))):
            d, rad = -math.cos(a) * q, max(math.sin(a) * q, 0.004)
            tilt = math.radians(28)
            band.append(
                [
                    (
                        rad * math.cos(t),
                        -0.42 + d * math.cos(tilt) + rad * math.sin(t) * math.sin(tilt),
                        1.02 - d * math.sin(tilt) + rad * math.sin(t) * math.cos(tilt),
                    )
                    for t in (2 * math.pi * i / 20 for i in range(20))
                ]
            )
        out.append(rounded.hoop(f, band, *white))
    return out


def trestle_table(f, e):
    """An oak table on two trestles with a beam between them, with `seats` chairs on each long side
    and a flat box of sockets in its middle."""
    w, deep, n = e.get("width", 1.8) / 2, e.get("depth", 1.2) / 2, e.get("seats", 2)
    top = ("table_oak", "wood", e.get("top", "#d09a50"))
    leg = ("trestle", "wood", e.get("leg", "#a8692f"))
    out = [rounded.slab(f, -w, w, -deep, deep, 0.71, 0.75, *top, r=0.02, edge=0.006)]
    s = w - min(0.35, 0.4 * w)
    for a in (-s - 0.04, s - 0.04):
        out.append(f.box(a, a + 0.08, -deep + 0.12, deep - 0.12, 0.0, 0.07, *leg))
        out.append(f.box(a, a + 0.08, -deep + 0.08, deep - 0.08, 0.64, 0.71, *leg))
        for d in (-0.17, 0.09):
            out.append(f.box(a, a + 0.08, d, d + 0.08, 0.07, 0.64, *leg))
    out.append(f.box(-s - 0.1, s + 0.1, -0.02, 0.02, 0.3, 0.42, *leg))
    out.append(f.box(-0.11, 0.11, -0.05, 0.05, 0.75, 0.756, "dark", "metal", DARK))
    for i in range(n):
        s = (i - (n - 1) / 2) * 2 * w / n
        for side, turn in ((-1, 0.0), (1, 180.0)):
            out += office.side_chair(f.moved(s, side * (deep + 0.2), turn), e.get("chair", DARK))
    return out


FOOT = [(0.0, 0.24), (0.02, 0.24), (0.03, 0.04), (0.71, 0.04)]  # a disc and its column


def cafe_table(f, e):
    """A small square table with round corners on a column, and `seats` upholstered cubes to sit on
    at its two sides."""
    half, top = e.get("width", 0.76) / 2, ("top_e8e6e0", "plastic", "#e8e6e0")
    dark, cube = ("dark", "metal", DARK), e.get("seat", "#b6432b")
    out = [
        rounded.slab(f, -half, half, -half, half, 0.71, 0.74, *top, r=0.12),
        rounded.turned(f, (0, 0, 0), FOOT, *dark),
    ]
    for side in (-1, 1)[: e.get("seats", 2)]:
        s = side * (half + 0.24)
        soft = ("cube_" + cube[1:], "rubber", cube)
        out.append(rounded.slab(f, s - 0.21, s + 0.21, -0.21, 0.21, 0.03, 0.45, *soft, r=0.05))
    return out


def sash(f, e):
    """The inner side of a window or of a glazed door, `width` by `height` in a wall behind `at`,
    its foot `base` over the floor: a casing round it that fills the wall `depth` deep, `cols` by
    `tiers` panes between thin bars, and with `post` a thick one in the middle. `glass`: with a pane
    of its own; `both`: the casing shows on the far side too; `sill` 0: no board at its foot."""
    w, z0, deep = e.get("width", 2.6) / 2, e.get("base", 0.9), e.get("depth", 0.2)
    z1, colour = z0 + e.get("height", 2.0), e.get("colour", "#b06a2e")
    wood, edge, bar = ("sash_" + colour[1:], e.get("finish", "wood"), colour), 0.09, 0.03
    out, near = [], [(-0.01, 0.022)] + ([(-deep - 0.022, -deep + 0.01)] if e.get("both") else [])
    for d0, d1 in near:
        for s0, s1, a, b in (
            (-w - edge, -w, z0, z1 + edge),
            (w, w + edge, z0, z1 + edge),
            (-w, w, z1, z1 + edge),
        ):
            out.append(f.box(s0, s1, d0, d1, a, b, *wood))
    if e.get("sill", 1):
        out.append(f.box(-w - edge - 0.03, w + edge + 0.03, -deep, 0.06, z0 - 0.04, z0, *wood))
        out.append(f.box(-w - edge, w + edge, 0.0, 0.02, z0 - 0.12, z0 - 0.04, *wood))
    for s0, s1, a, b in (
        (-w, -w + 0.035, z0, z1),
        (w - 0.035, w, z0, z1),
        (-w + 0.035, w - 0.035, z1 - 0.035, z1),
        (-w + 0.035, w - 0.035, z0, z0 + 0.035),
    ):
        out.append(f.box(s0, s1, -deep, 0.0, a, b, *wood))
    d = -deep * e.get("at_depth", 0.85)
    cols, tiers = e.get("cols", 4), e.get("tiers", 3)
    if e.get("post"):
        out.append(f.box(-0.08, 0.08, -deep, 0.01, z0 + 0.035, z1 - 0.035, *wood))
    for k in range(1, cols):
        s = -w + 2 * w * k / cols
        if not (e.get("post") and abs(s) < 0.1):
            out.append(f.box(s - bar / 2, s + bar / 2, d, d + 0.03, z0 + 0.035, z1 - 0.035, *wood))
    for k in range(1, tiers):
        z = z0 + (z1 - z0) * k / tiers
        out.append(f.box(-w + 0.035, w - 0.035, d + 0.002, d + 0.028, z - 0.015, z + 0.015, *wood))
    if e.get("glass"):
        pane = (-w + 0.035, w - 0.035, d + 0.01, d + 0.02, z0 + 0.035, z1 - 0.035)
        out.append(f.box(*pane, "pod_glass", "glass", "#9fb3bd"))
    return out


def striped_rug(f, e):
    """A long rug with stripes of many widths along `face`, `width` by `depth`, and a band of
    blocks across each end. The same widths every time."""
    w, deep = e.get("width", 4.0) / 2, e.get("depth", 10.0) / 2
    tints = e.get("tints", ["#8d4536", "#a9673f", "#743c3a", "#7d816e", "#b5845a", "#98523c"])
    out, s, k = [], -w, 0
    while s < w - 1e-6:
        wide = 0.05 + 0.035 * ((k * 7 + 3) % 5) + (0.12 if k % 9 == 4 else 0.0)
        end = min(w, s + wide)
        end = w if w - end < 0.04 else end
        tint = tints[(k * 5 + k // 4) % len(tints)]
        out.append(
            f.box(s, end, -deep + 0.5, deep - 0.5, 0.0, 0.01, "rug_" + tint[1:], "rubber", tint)
        )
        s, k = end, k + 1
    n = max(1, round(2 * w / 0.28))
    for side in (-1, 1):
        for i in range(n):
            a, b = -w + 2 * w * i / n, -w + 2 * w * (i + 1) / n
            for row, (d0, d1) in enumerate(((0.0, 0.2), (0.2, 0.34), (0.34, 0.5))):
                tint = tints[(i * (row + 1) + 2 * row + (side > 0)) % len(tints)]
                p, q = sorted((side * (deep - d0), side * (deep - d1)))
                out.append(f.box(a, b, p, q, 0.0, 0.01, "rug_" + tint[1:], "rubber", tint))
    return out


def reading_lamp(f, e):
    """A lamp of dark wood with a four-sided amber shade, `base` over the floor."""
    z, wood = e.get("base", 0.75), ("lamp_wood", "wood", "#6b4526")
    out = [
        f.box(-0.08, 0.08, -0.08, 0.08, z, z + 0.03, *wood),
        f.box(-0.02, 0.02, -0.02, 0.02, z + 0.03, z + 0.32, *wood),
    ]
    rings = [
        [(-r, -r, z + h), (r, -r, z + h), (r, r, z + h), (-r, r, z + h)]
        for r, h in ((0.17, 0.27), (0.07, 0.42))
    ]
    out.append(rounded.loft(f, rings, "shade", "paint", "#e9c98a", smooth=False))
    return out


def book_cart(f, e):
    """A white cart on castors with three shelves of bright books."""
    white, out = ("cart", "metal", "#e4e2de"), []
    for s in (-0.42, 0.40):
        out.append(f.box(s, s + 0.02, -0.19, 0.19, 0.1, 1.15, *white))
        for d in (-0.15, 0.11):
            out.append(f.box(s - 0.01, s + 0.03, d, d + 0.05, 0.0, 0.1, "dark", "metal", DARK))
    tints = ("#6d4a9c", "#b23a48", "#d9a13b", "#4d7ea8", "#8e5ea2", "#5b8a62")
    for row, z in enumerate((0.16, 0.5, 0.84)):
        out.append(f.box(-0.40, 0.40, -0.18, 0.18, z, z + 0.02, *white))
        for k in range(5):
            s, tint = -0.37 + 0.15 * k, tints[(k + 2 * row) % len(tints)]
            high = 0.2 + 0.02 * ((k * 3 + row) % 4)
            spine = ("cart_" + tint[1:], "paint", tint)
            out.append(f.box(s, s + 0.1, -0.03, 0.14, z + 0.02, z + high, *spine))
    return out


def easel(f, e):
    """A white board on a folded stand, met from ahead."""
    dark = ("dark", "metal", DARK)
    board = [[(s, d, z) for s in (-0.42, 0.42)] for d, z in ((0.30, 0.25), (0.06, 1.78))]
    (a, b), (c, d) = board
    ring = [a, b, d, c]
    back = [(s, y - 0.03, z) for s, y, z in ring]
    out = [rounded.loft(f, [back, ring], "white", "paint", "#f1f1ee", smooth=False)]
    for s in (-0.45, 0.42):
        foot = [(s, 0.335, 0.0), (s + 0.03, 0.335, 0.0), (s + 0.03, 0.30, 0.0), (s, 0.30, 0.0)]
        head = [(x, y - 0.28, 1.83) for x, y, _ in foot]
        out.append(rounded.loft(f, [foot, head], *dark, smooth=False))
        foot = [(x, y - 0.66, 0.0) for x, y, _ in foot]
        head = [(x, y + 0.34, 1.8) for x, y, _ in foot]
        out.append(rounded.loft(f, [foot, head], *dark, smooth=False))
    return out


KINDS = {
    "trestle_table": trestle_table,
    "cafe_table": cafe_table,
    "sash": sash,
    "striped_rug": striped_rug,
    "reading_lamp": reading_lamp,
    "book_cart": book_cart,
    "easel": easel,
    "false_ceiling": false_ceiling,
    "bin": bin_,
    "nap_pod": nap_pod,
    "bookcase": bookcase,
    "study_table": study_table,
    "carrel": carrel,
    "pod": pod,
    "counter": counter,
    "pendant": pendant,
}
