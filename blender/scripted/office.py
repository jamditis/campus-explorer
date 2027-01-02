"""What stands in an office: desks and chairs for a close look, file cabinets, a small fridge with
a microwave, a printer, a laptop, low partitions, plants, a table on black pipes and what lies on a
desk. Pieces for `fitout.py` in the frame of a set (`f`: s to the right, d ahead, z up),
round ones from `rounded.py`. Pure, tested."""

import json
import math
from pathlib import Path

import rounded

BLACK, DARK, STEEL = "#1c1d1f", "#26282b", "#b9bcbf"
MAPLE = "#d2b183"
GLASS = ("screens", "paint", "#1a2333")  # of a monitor
WALNUT, POT = "#59402f", "#7d8084"
# pictures of our own map for the screens, made by screen_map.py
MAPS = json.loads(Path(__file__).with_name("screen_map.json").read_text())
LEAF, STEPS = 6, 5  # pieces in a plant's narrow leaf and in a broad one
GOLDEN = 137.5  # degrees from one leaf of a broad-leaved plant to the next


def star(f):
    """Five arms on castors and the column over them, for a chair."""
    out = [f.box(-0.03, 0.03, -0.03, 0.03, 0.08, 0.43, "column", "plastic", BLACK)]
    for i in range(5):
        g = f.moved(0.0, 0.0, 72.0 * i)
        out.append(g.box(-0.022, 0.022, 0.0, 0.31, 0.03, 0.08, "star", "plastic", BLACK))
    return out


def chair(f, colour, back=None):
    """An office chair, its sitter looking ahead: a round seat and a back that bends and leans, arms
    with pads, and a column on five arms with a castor under each."""
    rest = ("back" if back else "seat", "plastic", back or colour)
    black, metal = ("column", "plastic", BLACK), ("column_steel", "metal", "#6d7074")
    seat = [
        [(s, d, z) for s, d in rounded.corners(-w, w, -0.22 + g, 0.25 - g, 0.09)]
        for z, w, g in (
            (0.44, 0.20, 0.04),
            (0.465, 0.245, 0.0),
            (0.495, 0.245, 0.0),
            (0.52, 0.215, 0.03),
        )
    ]
    lean = (  # height, half the width, how far back: in at the small of the back, then away
        (0.55, 0.12, -0.240),
        (0.58, 0.175, -0.233),
        (0.66, 0.21, -0.222),
        (0.80, 0.225, -0.238),
        (0.95, 0.215, -0.278),
        (1.02, 0.18, -0.299),
        (1.045, 0.13, -0.307),
    )
    bow = [-1.0, -0.5, 0.0, 0.5, 1.0]  # its sides stand 3 cm further ahead than its middle
    shell = [
        [(w * t, d + 0.03 * t * t, z) for t in bow]
        + [(w * t, d - 0.032 + 0.03 * t * t, z) for t in reversed(bow)]
        for z, w, d in lean
    ]
    spine = [(0, -0.04, 0.42), (0, -0.20, 0.42), (0, -0.285, 0.50), (0, -0.272, 0.74)]
    out = [
        rounded.loft(f, seat, "seat", "plastic", colour),
        rounded.loft(f, shell, *rest),
        rounded.pipe(f, spine, 0.018, *black),
        f.box(-0.06, 0.06, -0.08, 0.08, 0.405, 0.445, *black),
        rounded.turned(f, (0, 0, 0), [(0.10, 0.027), (0.27, 0.027)], *black, n=8),
        rounded.turned(f, (0, 0, 0), [(0.27, 0.016), (0.41, 0.016)], *metal, n=8),
    ]
    for side in (-1, 1):
        post = [(side * 0.20, 0.0, 0.45), (side * 0.285, 0.0, 0.46), (side * 0.285, -0.01, 0.67)]
        pad = rounded.corners(side * 0.285 - 0.038, side * 0.285 + 0.038, -0.13, 0.12, 0.03)
        out += [
            rounded.pipe(f, post, 0.014, *black),
            rounded.loft(f, [[(*p, z) for p in pad] for z in (0.67, 0.695)], *black),
        ]
    for i in range(5):
        g = f.moved(0.0, 0.0, 72.0 * i)
        arm = [
            [(-w, d, z0), (w, d, z0), (w * 0.7, d, z1), (-w * 0.7, d, z1)]
            for w, d, z0, z1 in ((0.03, 0.02, 0.08, 0.13), (0.017, 0.30, 0.056, 0.082))
        ]
        wheel = [(-0.022, 0.02), (-0.018, 0.027), (0.018, 0.027), (0.022, 0.02)]
        out += [
            rounded.loft(g, arm, "star", "plastic", BLACK, smooth=False),
            rounded.turned(g, (0, 0.285, 0.027), wheel, "castor", "plastic", DARK, "s", 8),
        ]
    return out


def side_chair(f, colour, back=None):
    """A light chair of a class or a meeting, its sitter looking ahead: a thin seat and a back that
    bends round the sitter, on four legs that stand out a little."""
    seat = [
        [(s, d, z) for s, d in rounded.corners(-w, w, -0.21 + g, 0.23 - g, 0.07, 1)]
        for z, w, g in ((0.435, 0.19, 0.03), (0.45, 0.225, 0.0), (0.465, 0.215, 0.01))
    ]
    shell = [
        [(w * t, d + 0.04 * t * t, z) for t in (-1, -0.4, 0.4, 1)]
        + [(w * t, d - 0.014 + 0.04 * t * t, z) for t in (1, 0.4, -0.4, -1)]
        for z, w, d in ((0.58, 0.17, -0.20), (0.64, 0.21, -0.205), (0.82, 0.215, -0.235))
        + ((0.88, 0.17, -0.25),)
    ]
    out = [
        rounded.loft(f, seat, "seat", "plastic", colour),
        rounded.loft(f, shell, "back" if back else "seat", "plastic", back or colour),
    ]
    for side in (-1, 1):
        for d0, d1, z1 in ((0.17, 0.21, 0.44), (-0.17, -0.24, 0.44), (-0.17, -0.215, 0.66)):
            s0, s1, z0 = side * 0.17, side * 0.20, 0.0
            if z1 > 0.5:  # the bar that holds the back
                s0, s1, z0 = side * 0.14, side * 0.16, 0.42
                d0, d1 = d1, d0
            ends = ((s1, d1, z0), (s0, d0, z1))
            leg = [
                [(s + a, d + b, z) for a, b in ((-r, -r), (r, -r), (r, r), (-r, r))]
                for r, (s, d, z) in zip((0.009, 0.011), ends, strict=True)
            ]
            *bar, (points, sides, _) = rounded.loft(f, leg, "chair_leg", "metal", "#9fa3a6")
            out.append((*bar, (points, sides, [])))  # its ends stand in the seat and the floor
    return out


def office_chair(f, e):
    """That chair on its own, its sitter looking along `face`."""
    return chair(f, e.get("colour", BLACK), e.get("back"))


def _shown(f, name, w, glass):
    """A picture of our own map (`name` in screen_map.json), `w` wide, on the glass of a screen:
    `glass(up)` is how far ahead and how high the glass is, `up` over the picture's middle."""
    out = []
    for i, (part, colour, points, faces) in enumerate(MAPS[name]):
        # the land, and before it all that lies on it: steps that the site's grid of 0.49 mm keeps
        over, there = 0.0025 if i else 0.0012, []
        for x, y in points:
            d, z = glass(y * w / 1000)
            there.append((x * w / 1000, d - over, z))
        (s0, s1), (d0, d1), (z0, z1) = ((min(v), max(v)) for v in zip(*there, strict=True))
        mesh = [(*f.xy(s, d), f.z + z) for s, d, z in there], [], [tuple(t) for t in faces]
        ring = f.ring([(s0, d0), (s1, d0), (s1, d1 + over), (s0, d1 + over)])
        out.append((f"map_{part}", "paint", colour, ring, f.z + z0, f.z + z1, mesh))
    return out


def monitor(f, z=0.73, w=0.56, shows=None):
    """A flat screen in a thin dark frame that looks at the sitter, on a neck and a foot; `shows`:
    the picture on it, none for a dark one."""
    dark, high = ("dark", "metal", DARK), (z + 0.11, z + 0.44)
    return [
        rounded.board(f.moved(0, 0.03, 180.0), -w / 2, w / 2, 0.0, 0.03, *high, *dark, r=0.008),
        f.box(-w / 2 + 0.008, w / 2 - 0.008, -0.002, 0.001, z + 0.118, z + 0.432, *GLASS),
        f.box(-0.03, 0.03, 0.03, 0.055, z + 0.01, z + 0.27, *dark),
        rounded.slab(f, -0.12, 0.12, -0.03, 0.13, z, z + 0.01, *dark),
        *(_shown(f, shows, w - 0.016, lambda up: (-0.002, z + 0.275 + up)) if shows else ()),
    ]


def _pedestal(f, s, deep):
    """Three drawers under a desk's top, each a front of its own with a grip, their fronts to the
    sitter, on a dark plinth."""
    grey = ("drawers", "metal", "#9a9da1")
    out = [
        f.box(s - 0.2, s + 0.2, 0.08, deep - 0.06, 0.04, 0.70, *grey),
        f.box(s - 0.18, s + 0.18, 0.1, deep - 0.08, 0.0, 0.04, "dark", "metal", DARK),
    ]
    for z0, z1 in ((0.045, 0.345), (0.351, 0.515), (0.521, 0.685)):
        g = f.moved(s, 0.08, 180.0)  # its front looks at the sitter
        out.append(rounded.board(g, -0.197, 0.197, 0.0, 0.018, z0, z1, *grey, r=0.005, edge=0.003))
        out.append(g.box(-0.06, 0.06, 0.018, 0.03, z1 - 0.045, z1 - 0.035, "metal", "metal", STEEL))
    return out


def desk(f, e):
    """A desk for a close look: what `desk` of fitout.py is, with fronts and grips on its drawers,
    feet, a partition behind it (`screen`: its height) and a fine chair. `monitor`: how
    many, `shows`: the pictures on them from the left, `seat` 0: no chair, `wood`: a light wood top
    without drawers."""
    w, deep = e.get("width", 1.5), e.get("depth", 0.72)
    wood = e.get("drawers") or e.get("wood")
    top = ("maple", "wood", MAPLE) if wood else ("top", "plastic", "#e9e8e4")
    out = [rounded.slab(f, -w / 2, w / 2, 0.0, deep, 0.70, 0.73, *top, r=0.015)]
    if e.get("drawers"):
        out += _pedestal(f, -w / 2 + 0.24, deep) + _pedestal(f, w / 2 - 0.24, deep)
        back = (-w / 2 + 0.44, w / 2 - 0.44, deep - 0.09, deep - 0.07, 0.25, 0.70)
        if w > 1.2:  # a panel between the drawers, before the sitter's knees
            out.append(f.box(*back, "drawers", "metal", "#9a9da1"))
    else:
        for s in (-w / 2 + 0.02, w / 2 - 0.05):
            out.append(f.box(s, s + 0.03, 0.05, deep - 0.05, 0.02, 0.70, "metal", "metal", STEEL))
            for d in (0.07, deep - 0.1):
                out.append(f.box(s, s + 0.03, d, d + 0.03, 0.0, 0.02, "dark", "metal", DARK))
    if e.get("screen"):
        out += partition(f.moved(0.0, deep + 0.005), {"width": w, "height": e["screen"]})
    n, shows = e.get("monitor", 1), e.get("shows", [])
    for i in range(n):
        there = f.moved((i - (n - 1) / 2) * 0.6, deep - 0.25)
        out += monitor(there, shows=shows[i] if i < len(shows) else None)
    if not e.get("seat", 1):
        return out
    return out + chair(f.moved(0.0, -0.28), e.get("chair", BLACK))


def pipe_table(f, w, deep):
    """Two dark wood tops end to end on black pipes, with a low rail along the middle."""
    top = ("walnut", "wood", WALNUT)
    pipe = ("pipe", "metal", BLACK)
    out = [
        f.box(-w / 2, -0.002, -deep / 2, deep / 2, 0.71, 0.75, *top),
        f.box(0.002, w / 2, -deep / 2, deep / 2, 0.71, 0.75, *top),
        f.box(-w / 2 + 0.12, w / 2 - 0.12, -0.015, 0.015, 0.16, 0.19, *pipe),
    ]
    for s in (-w / 2 + 0.12, 0.0, w / 2 - 0.12):
        out.append(f.box(s - 0.015, s + 0.015, -deep / 2 + 0.1, deep / 2 - 0.1, 0.16, 0.19, *pipe))
        for d in (-deep / 2 + 0.1, deep / 2 - 0.1):
            out.append(f.box(s - 0.018, s + 0.018, d - 0.018, d + 0.018, 0.0, 0.71, *pipe))
    return out


def files(f, e):
    """Lateral file cabinets side by side, their backs at `at`: `units` of `drawers` each, every
    drawer a front of its own with a grip and a holder for its label, on a dark plinth."""
    w, deep, h = e.get("width", 0.9), e.get("depth", 0.49), e.get("height", 1.37)
    n, rows, colour = e.get("units", 2), e.get("drawers", 4), e.get("colour", "#7d8083")
    body, front = ("files_" + colour[1:], "metal", colour), deep - 0.02
    grip = ("grip", "metal", STEEL)
    out = [
        f.box(-w / 2 + 0.01, w / 2 - 0.01, 0.01, front - 0.03, 0.0, 0.05, "dark", "metal", DARK),
        f.box(-w / 2 + 0.006, w / 2 - 0.006, 0.01, front, 0.05, h - 0.02, "dark", "metal", DARK),
        rounded.slab(f, -w / 2, w / 2, 0.0, deep, h - 0.022, h, *body, r=0.006),
        f.box(-w / 2, -w / 2 + 0.008, 0.0, front + 0.002, 0.05, h - 0.022, *body),
        f.box(w / 2 - 0.008, w / 2, 0.0, front + 0.002, 0.05, h - 0.022, *body),
    ]
    tall, wide, gap = (h - 0.077) / rows, w / n, 0.003
    for k in range(rows):
        z0, z1 = 0.055 + k * tall + gap, 0.055 + (k + 1) * tall - gap
        for i in range(n):
            s0, s1 = -w / 2 + i * wide + 0.006 + gap, -w / 2 + (i + 1) * wide - 0.006 - gap
            mid = (s0 + s1) / 2
            bar = [(mid - 0.065, deep, z1 - 0.07), (mid - 0.065, deep + 0.025, z1 - 0.07)]
            bar += [(mid + 0.065, deep + 0.025, z1 - 0.07), (mid + 0.065, deep, z1 - 0.07)]
            label = (mid - 0.035, mid + 0.035, deep, deep + 0.003, z1 - 0.045, z1 - 0.02)
            out += [
                rounded.board(f, s0, s1, front, deep, z0, z1, *body, r=0.006),
                rounded.pipe(f, bar, 0.005, *grip),
                f.box(*label, "paper", "paint", "#e9e7df"),
            ]
    return out


def partition(f, e):
    """A low partition between desks: cloth in a metal frame with a cap, on two feet."""
    w, h, deep = e.get("width", 1.2), e.get("height", 1.09), e.get("depth", 0.05)
    cloth, rail = ("partition", "plastic", e.get("colour", "#a3a6a8")), ("rail", "metal", "#c3c6c8")
    out = [
        f.box(-w / 2 + 0.02, w / 2 - 0.02, 0.006, deep - 0.006, 0.09, h - 0.02, *cloth),
        f.box(-w / 2 + 0.02, w / 2 - 0.02, 0.003, deep - 0.003, 0.03, 0.09, *rail),
        rounded.slab(f, -w / 2, w / 2, 0.0, deep, h - 0.022, h, *rail, r=0.01),
    ]
    for s in (-w / 2, w / 2 - 0.022):
        out.append(f.box(s, s + 0.022, 0.0, deep, 0.02, h - 0.022, *rail))
    for s in (-w / 2 + 0.05, w / 2 - 0.05):
        foot = [(0.0, 0.022), (0.006, 0.022), (0.006, 0.008), (0.03, 0.008)]
        out.append(rounded.turned(f, (s, deep / 2, 0.0), foot, "dark", "metal", DARK, n=8))
    return out


def fridge(f, e):
    """A small fridge with its back at `at` and a microwave on it."""
    w, deep = e.get("width", 0.46), e.get("depth", 0.5)
    black, steel = ("black", "plastic", BLACK), ("fridge", "metal", "#5f6265")
    dark, grip = ("dark", "metal", DARK), ("grip", "metal", STEEL)
    bar = [(w / 2 - 0.04, deep, 0.56), (w / 2 - 0.04, deep + 0.03, 0.56)]
    bar += [(w / 2 - 0.04, deep + 0.03, 0.78), (w / 2 - 0.04, deep, 0.78)]
    out = [
        rounded.slab(f, -w / 2, w / 2, 0.0, deep - 0.045, 0.02, 0.86, *black, r=0.012),
        rounded.board(f, -w / 2, w / 2, deep - 0.035, deep, 0.05, 0.85, *steel, r=0.012),
        rounded.pipe(f, bar, 0.007, *grip),
        rounded.slab(f, -w / 2, w / 2, 0.06, deep - 0.09, 0.875, 1.15, *black, r=0.01),
        rounded.board(f, -w / 2, w / 2, deep - 0.085, deep - 0.065, 0.88, 1.145, *steel, r=0.01),
        rounded.board(
            f, -w / 2 + 0.025, w / 2 - 0.13, deep - 0.065, deep - 0.06, 0.91, 1.115, *black
        ),
        f.box(
            w / 2 - 0.095,
            w / 2 - 0.02,
            deep - 0.065,
            deep - 0.061,
            1.08,
            1.115,
            "screens",
            "paint",
            "#1a2333",
        ),
    ]
    for s in (-w / 2 + 0.05, w / 2 - 0.05):
        for d, z in ((0.05, 0.0), (deep - 0.09, 0.0), (0.1, 0.86), (deep - 0.12, 0.86)):
            out.append(f.box(s - 0.015, s + 0.015, d - 0.015, d + 0.015, z, z + 0.02, *dark))
    for k in range(3):
        for i in range(3):
            s, z = w / 2 - 0.085 + 0.025 * i, 1.03 - 0.03 * k
            out.append(f.box(s, s + 0.016, deep - 0.065, deep - 0.062, z, z + 0.018, *grip))
    return out


def printer(f, e):
    """An office printer with its back at `at`, `base` over the floor: two paper trays, a slot where
    the paper comes out, a scanner with its lid and a panel that leans back."""
    z, w, deep = e.get("base", 0.0), e.get("width", 0.42), e.get("depth", 0.39)
    white, dark = ("printer", "plastic", "#e3e4e4"), ("dark", "metal", DARK)
    grey = ("printer_grey", "plastic", "#b9bcbd")
    h, panel = w / 2, (-0.10, 0.10)
    face = [
        [
            (s, d, z + up)
            for s, d in ((panel[0], a), (panel[1], a), (panel[1], a + 0.012), (panel[0], a + 0.012))
        ]
        for up, a in ((0.285, deep - 0.005), (0.345, deep - 0.035))
    ]
    out = [
        rounded.slab(f, -h, h, 0.0, deep - 0.01, z + 0.008, z + 0.20, *white, r=0.015),
        rounded.slab(f, -h, h, 0.0, 0.16, z + 0.20, z + 0.265, *white, r=0.015),
        f.box(-h, -h + 0.035, 0.16, deep - 0.03, z + 0.20, z + 0.265, *white),
        f.box(h - 0.06, h, 0.16, deep - 0.03, z + 0.20, z + 0.265, *white),
        f.box(-h + 0.035, h - 0.06, 0.16, deep - 0.05, z + 0.20, z + 0.204, *dark),
        f.box(-0.11, 0.10, 0.17, deep - 0.09, z + 0.204, z + 0.209, "paper", "paint", "#e9e7df"),
        rounded.slab(f, -h, h, 0.0, deep - 0.03, z + 0.265, z + 0.325, *white, r=0.015),
        rounded.slab(
            f, -h + 0.008, h - 0.008, 0.0, deep - 0.04, z + 0.33, z + 0.365, *grey, r=0.015
        ),
        rounded.loft(f, face, *dark, smooth=False),
    ]
    for z0 in (0.02, 0.105):
        out.append(
            rounded.board(
                f, -h + 0.01, h - 0.01, deep - 0.012, deep, z + z0, z + z0 + 0.08, *white, r=0.006
            )
        )
        out.append(
            f.box(-0.05, 0.05, deep - 0.002, deep + 0.002, z + z0 + 0.055, z + z0 + 0.07, *dark)
        )
    for s in (-h + 0.04, h - 0.04):
        for d in (0.04, deep - 0.05):
            out.append(f.box(s - 0.015, s + 0.015, d - 0.015, d + 0.015, z, z + 0.01, *dark))
    return out


def laptop(f, e):
    """An open laptop, `base` over the floor, its user looking along `face`; the screen leans.
    `shows`: the picture on it, none for a dark one."""
    z, shows = e.get("base", 0.73), e.get("shows")
    grey, lid = ("laptop", "metal", "#5a5d61"), ("screens", "paint", "#1a2333")

    def leaning(s, low, high, ahead, thick):
        """A plate of half width `s` from `low` to `high` up the lid, `ahead` before its front."""
        at = lambda up: 0.108 + 0.32 * up - ahead  # noqa: E731
        return [
            [
                (-s, at(u), z + 0.016 + u),
                (s, at(u), z + 0.016 + u),
                (s, at(u) + thick, z + 0.016 + u),
                (-s, at(u) + thick, z + 0.016 + u),
            ]
            for u in (low, high)
        ]

    return [
        rounded.slab(f, -0.16, 0.16, -0.11, 0.11, z, z + 0.016, *grey, r=0.012),
        f.box(-0.14, 0.14, -0.02, 0.085, z + 0.016, z + 0.018, "keys", "plastic", "#2f3235"),
        f.box(-0.05, 0.05, -0.095, -0.03, z + 0.016, z + 0.0165, "pad", "plastic", "#6a6d71"),
        rounded.loft(f, leaning(0.16, 0.0, 0.21, 0.0, 0.007), *grey, smooth=False),
        rounded.loft(f, leaning(0.15, 0.012, 0.20, 0.0015, 0.003), *lid, smooth=False),
        *(_shown(f, shows, 0.29, lambda u: (0.1404 + 0.32 * u, z + 0.122 + u)) if shows else ()),
    ]


def keyboard(f, e):
    """A keyboard with five rows of keys, `base` over the floor, its user looking ahead."""
    z, w = e.get("base", 0.73), e.get("width", 0.43)
    keys = ("keys", "plastic", "#2f3235")
    out = [
        rounded.slab(f, -w / 2, w / 2, -0.07, 0.07, z, z + 0.014, "black", "plastic", BLACK, r=0.01)
    ]
    for k in range(5):
        d = -0.06 + 0.0225 * k
        for s0, s1 in ((-w / 2 + 0.01, w / 2 - 0.125), (w / 2 - 0.105, w / 2 - 0.01)):
            out.append(f.box(s0, s1, d, d + 0.018, z + 0.014, z + 0.018, *keys))
    return out


def mouse(f, e):
    """A mouse, `base` over the floor."""
    z = e.get("base", 0.73)
    loops = [
        [
            (
                0.03 * r * math.cos(a),
                0.05 * r * math.sin(a),
                z + up + 0.006 * (1 - math.sin(a)) * r * (up > 0.01),
            )
            for a in (2 * math.pi * k / 10 for k in range(10))
        ]
        for up, r in ((0.0, 0.92), (0.01, 1.0), (0.02, 0.85), (0.027, 0.45))
    ]
    return [rounded.loft(f, loops, "black", "plastic", BLACK)]


def paper(f, e):
    """A loose stack of blank sheets, `base` over the floor, `sheets` turned a little each."""
    z, out = e.get("base", 0.73), []
    for k in range(e.get("sheets", 4)):
        g = f.moved(0.0, 0.0, (k * 37 % 11) - 5.0)
        out.append(
            g.box(
                -0.108,
                0.108,
                -0.14,
                0.14,
                z + 0.003 * k,
                z + 0.003 * k + 0.0025,
                "paper",
                "paint",
                "#e9e7df",
            )
        )
    return out


def mug(f, e):
    """A plain mug, half full, `base` over the floor."""
    z, colour = e.get("base", 0.73), e.get("colour", "#d8d5cc")
    side = [(0.0, 0.034), (0.004, 0.038), (0.095, 0.04), (0.095, 0.036), (0.06, 0.035)]
    ear = [
        (0.036, 0.0, z + 0.075),
        (0.062, 0.0, z + 0.07),
        (0.064, 0.0, z + 0.035),
        (0.037, 0.0, z + 0.025),
    ]
    return [
        rounded.turned(f, (0, 0, z), side, "mug_" + colour[1:], "plastic", colour, n=14),
        rounded.turned(
            f,
            (0, 0, z + 0.06),
            [(0.0, 0.0345), (0.001, 0.0345)],
            "coffee",
            "plastic",
            "#3a271b",
            n=14,
        ),
        rounded.pipe(f, ear, 0.005, "mug_" + colour[1:], "plastic", colour),
    ]


def lamp(f, e):
    """A desk lamp: a foot, two arms with a joint and a shade that looks down and ahead."""
    z, black = e.get("base", 0.73), ("lamp", "metal", "#2b2d31")
    arm = [(0.0, 0.0, z + 0.015), (0.0, -0.10, z + 0.24), (0.0, 0.10, z + 0.42)]
    shade = [(0.0, 0.022), (0.03, 0.03), (0.11, 0.07), (0.11, 0.066)]
    # the shade hangs from the arm's end with its wide side down
    loops = [
        [
            (r * math.cos(a), 0.12 + 0.35 * up + r * math.sin(a), z + 0.43 - up)
            for a in (2 * math.pi * k / 12 for k in range(12))
        ]
        for up, r in shade
    ]
    return [
        rounded.turned(f, (0, 0, z), [(0.0, 0.075), (0.012, 0.075), (0.018, 0.06)], *black, n=16),
        rounded.pipe(f, arm, 0.007, *black),
        rounded.turned(
            f, (0, -0.10, z + 0.24), [(-0.012, 0.012), (0.012, 0.012)], *black, axis="s", n=8
        ),
        rounded.loft(f, loops, *black),
    ]


def plant(f, e):
    """A plant in a pot, `height` over its foot: long narrow leaves that rise and bend over. With
    `base` it stands that high over the floor (on a partition). `reach`: how far they bend
    out, as a part of the height. With `broad` its leaves are ovals of that length, as a fig's."""
    z, h, n = e.get("base", 0.0), e.get("height", 1.0), e.get("leaves", 9)
    colour, leaf = e.get("colour", "#4d6b3a"), e.get("leaf", 0.035)
    r, pot = min(0.14, 0.2 * h + 0.02), 0.28 * h
    earth = ("earth", "plastic", "#3b2f26")
    side = [(0.0, 0.78 * r), (pot - 0.012, 0.97 * r), (pot - 0.012, 1.04 * r), (pot, 1.04 * r)]
    out = [
        rounded.turned(f, (0, 0, z), side, "pot", "plastic", POT, n=14),
        rounded.turned(f, (0, 0, z + pot), [(0.0, 0.92 * r), (0.002, 0.92 * r)], *earth, n=14),
    ]
    if e.get("broad"):
        return out + _broad(f, e["broad"], z + pot, z + h, e.get("leaves", 22), colour)
    dark = _darker(colour)
    for i in range(n):
        g, tall = f.moved(0.0, 0.0, GOLDEN * i), h * (1.0 - 0.3 * (i * 5 % n) / n)
        reach, tint = (
            e.get("reach", 0.34) * h * (0.7 + 0.3 * (i * 7 % n) / n),
            (colour, dark)[i % 3 == 0],
        )
        loops = []
        for k in range(LEAF + 1):  # up from the earth and over, a quarter turn and a little more
            a, t = 0.62 * math.pi * k / LEAF, k / LEAF
            d, up = reach * (1.0 - math.cos(a)) / 1.4, pot + (tall - pot) * math.sin(a)
            half = leaf * max(0.12, math.sin(math.pi * (0.22 + 0.76 * t)))
            loops.append(_across(half, d, z + up, a, 0.3 * half))
        out.append(rounded.loft(g, loops, "leaves_" + tint[1:], "plastic", tint))
    return out


def _darker(colour):
    return "#" + "".join(f"{int(colour[k : k + 2], 16) * 7 // 10:02x}" for k in (1, 3, 5))


def _across(half, d, z, lean, fold):
    """One outline across a leaf of half width `half` at (d, z), folded a little along its middle;
    `lean`: how far the leaf has bent over there, 0 when it stands upright."""
    back, up = math.cos(lean), math.sin(lean)  # the way out of the leaf's upper side
    thin = 0.0012
    return [
        (-half, d - fold * back, z + fold * up),
        (0.0, d - thin * back, z + thin * up),
        (half, d - fold * back, z + fold * up),
        (0.0, d + thin * back, z - thin * up),
    ]


def _broad(f, long, z0, z1, n, colour):
    """Broad oval leaves of length `long` on stalks round a stem from z0 to z1 and every third one
    darker: the lower ones lean far out, the upper ones stand steep, and the crown is widest over
    its middle. Each leaf is folded along its middle and its tip bends down."""
    wood, dark = ("stem", "plastic", "#6a5a42"), _darker(colour)
    top = z1 - 0.8 * long
    stem = [(0, 0, z0), (0.012, 0.01, (z0 + top) / 2), (0, 0, top)]
    out = [rounded.pipe(f, stem, 0.011, *wood)]
    for i in range(n):
        up, tint = (i + 0.5) / n, dark if i % 3 == 0 else colour
        lean = math.radians(15 + 60 * up)
        g, foot = f.moved(0.0, 0.0, GOLDEN * i), z0 + (z1 - z0 - long * math.sin(lean)) * up
        start = 0.45 * long * math.sin(math.pi * (0.15 + 0.75 * up))
        low = min(foot, top) - 0.02
        out.append(rounded.pipe(g, [(0, 0, low), (0, start, foot)], 0.004, *wood, n=4))
        loops, d, z = [], start, foot
        for k in range(STEPS + 1):
            t, bend = k / STEPS, lean - 0.5 * (k / STEPS) ** 2
            half = 0.36 * long * max(0.05, math.sin(math.pi * min(1.0, 0.06 + 0.94 * t) ** 0.8))
            loops.append(_across(half, d, z, math.pi / 2 - bend, 0.28 * half))
            d, z = d + long / STEPS * math.cos(bend), z + long / STEPS * math.sin(bend)
        out.append(rounded.loft(g, loops, "leaves_" + tint[1:], "plastic", tint))
    return out
