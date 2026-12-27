"""What stands in an office beside its desks: file cabinets, a small fridge with a microwave, a
printer, a laptop, plants, a table on black pipes and the star under a chair. Boxes for `fitout.py`,
in the frame of a set (`f`: s to the right, d ahead, z up). Pure, tested."""

import math

BLACK, DARK, STEEL = "#1c1d1f", "#26282b", "#b9bcbf"
WALNUT, POT = "#59402f", "#7d8084"
LEAF, STEPS = 7, 6  # pieces in a plant's narrow leaf and in a broad one
GOLDEN = 137.5  # degrees from one leaf of a broad-leaved plant to the next


def star(f):
    """Five arms on castors and the column over them, for a chair."""
    out = [f.box(-0.03, 0.03, -0.03, 0.03, 0.08, 0.43, "column", "plastic", BLACK)]
    for i in range(5):
        g = f.moved(0.0, 0.0, 72.0 * i)
        out.append(g.box(-0.022, 0.022, 0.0, 0.31, 0.03, 0.08, "star", "plastic", BLACK))
    return out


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
    """Lateral file cabinets side by side, their backs at `at`: `units` of `drawers` each."""
    w, deep, h = e.get("width", 0.9), e.get("depth", 0.49), e.get("height", 1.37)
    n, rows, colour = e.get("units", 2), e.get("drawers", 4), e.get("colour", "#7d8083")
    out = [f.box(-w / 2, w / 2, 0.0, deep, 0.0, h, "files_" + colour[1:], "metal", colour)]
    dark, grip = ("dark", "metal", DARK), ("grip", "metal", STEEL)
    face, tall = deep + 0.004, (h - 0.08) / rows
    for i in range(1, n):
        s = -w / 2 + i * w / n
        out.append(f.box(s - 0.005, s + 0.005, deep, face, 0.02, h - 0.02, *dark))
    for k in range(rows):
        z = h - 0.05 - k * tall
        out.append(f.box(-w / 2 + 0.01, w / 2 - 0.01, deep, face, z - 0.004, z + 0.004, *dark))
        for i in range(n):
            s = -w / 2 + (i + 0.5) * w / n
            out.append(f.box(s - 0.09, s + 0.09, deep, deep + 0.03, z - 0.06, z - 0.045, *grip))
    return out


def fridge(f, e):
    """A small fridge with its back at `at` and a microwave on it."""
    w, deep = e.get("width", 0.46), e.get("depth", 0.5)
    black, front = ("black", "plastic", BLACK), ("fridge", "metal", "#5f6265")
    return [
        f.box(-w / 2, w / 2, 0.0, deep - 0.04, 0.02, 0.88, *black),
        f.box(-w / 2, w / 2, deep - 0.03, deep, 0.05, 0.84, *front),
        f.box(-w / 2, w / 2, 0.06, deep - 0.08, 0.89, 1.16, *black),
        f.box(-w / 2, w / 2, deep - 0.08, deep - 0.07, 0.89, 1.16, *front),
        f.box(-w / 2 + 0.03, w / 2 - 0.12, deep - 0.07, deep - 0.066, 0.92, 1.13, *black),
    ]


def printer(f, e):
    """An office printer with its back at `at`, `base` over the floor."""
    z, w, deep = e.get("base", 0.0), e.get("width", 0.42), e.get("depth", 0.39)
    white, dark = ("printer", "plastic", "#e3e4e4"), ("dark", "metal", DARK)
    return [
        f.box(-w / 2, w / 2, 0.0, deep, z, z + 0.24, *white),
        f.box(-w / 2 + 0.05, w / 2 - 0.05, deep - 0.2, deep - 0.02, z + 0.24, z + 0.26, *dark),
        f.box(-w / 2, w / 2, 0.0, deep - 0.05, z + 0.26, z + 0.37, *white),
        f.box(-w / 2 + 0.02, -0.02, deep - 0.05, deep - 0.045, z + 0.28, z + 0.35, *dark),
    ]


def laptop(f, e):
    """An open laptop, its user looking along `face`, `base` over the floor."""
    z = e.get("base", 0.73)
    grey = ("laptop", "metal", "#5a5d61")
    return [
        f.box(-0.16, 0.16, -0.11, 0.11, z, z + 0.016, *grey),
        f.box(-0.16, 0.16, 0.11, 0.122, z + 0.016, z + 0.23, *grey),
        f.box(-0.15, 0.15, 0.107, 0.11, z + 0.03, z + 0.22, "screens", "paint", "#1a2333"),
    ]


def plant(f, e):
    """A plant in a pot, `height` over its foot: long narrow leaves that rise and bend over. With
    `base` it stands that high over the floor (on a partition). `reach`: how far they bend
    out, as a part of the height. With `broad` its leaves are ovals of that length, as a fig's."""
    z, h, n = e.get("base", 0.0), e.get("height", 1.0), e.get("leaves", 9)
    colour, leaf = e.get("colour", "#4d6b3a"), e.get("leaf", 0.035)
    r, pot = min(0.14, 0.2 * h + 0.02), 0.28 * h
    turn = [math.radians(30 * i) for i in range(12)]
    ring = f.ring([(r * math.cos(a), r * math.sin(a)) for a in turn])
    out = [("pot", "plastic", POT, ring, f.z + z, f.z + z + pot)]
    if e.get("broad"):
        return out + _broad(f, e["broad"], z + pot, z + h, e.get("leaves", 22), colour)
    for i in range(n):
        g, tall = f.moved(0.0, 0.0, 360.0 * i / n), h * (1.0 - 0.3 * (i * 5 % n) / n)
        reach, thick = e.get("reach", 0.34) * h * (0.7 + 0.3 * (i * 7 % n) / n), 0.012 * h
        for k in range(LEAF):  # up from the pot and over, a quarter turn and a little more
            a0, a1 = (0.62 * math.pi * j / LEAF for j in (k, k + 1))
            d0, d1 = (reach * (1.0 - math.cos(a)) / 1.4 for a in (a0, a1))
            z0, z1 = sorted(pot + (tall - pot) * math.sin(a) for a in (a0, a1))
            at = (-leaf / 2, leaf / 2, d0, d1 + thick, z + z0, z + max(z1, z0 + thick))
            out.append(g.box(*at, "leaves_" + colour[1:], "plastic", colour))
    return out


def _broad(f, long, z0, z1, n, colour):
    """Broad oval leaves of length `long` on stalks round a stem from z0 to z1, each in STEPS
    pieces and every third one darker: the lower ones lean far out, the upper ones stand steep, and
    the crown is widest over its middle."""
    out = [f.box(-0.012, 0.012, -0.012, 0.012, z0, z1 - 0.8 * long, "stem", "plastic", "#6a5a42")]
    dark = "#" + "".join(f"{int(colour[k : k + 2], 16) * 7 // 10:02x}" for k in (1, 3, 5))
    for i in range(n):
        up, tint = (i + 0.5) / n, dark if i % 3 == 0 else colour
        lean = math.radians(15 + 60 * up)
        g, foot = f.moved(0.0, 0.0, GOLDEN * i), z0 + (z1 - z0 - long * math.sin(lean)) * up
        run, rise = long / STEPS * math.cos(lean), long / STEPS * math.sin(lean)
        start = 0.45 * long * math.sin(math.pi * (0.15 + 0.75 * up))
        stalk = (-0.006, 0.006, 0.0, start + 0.01, foot - 0.01, foot)
        out.append(g.box(*stalk, "stem", "plastic", "#6a5a42"))
        for k in range(STEPS):
            half = 0.4 * long * math.sin(math.pi * (k + 0.7) / (STEPS + 0.4))
            d, z = start + k * run, foot + k * rise
            box = (-half, half, d, d + run + 0.006, z, z + rise + 0.006)
            out.append(g.box(*box, "leaves_" + tint[1:], "plastic", tint))
    return out
