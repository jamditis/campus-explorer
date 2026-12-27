"""What a row of stalls, washbasins or urinals is made of. Boxes for `fitout.py`, in the frame of a
set (`f`: s to the right, d ahead of the wall behind `at`, z up). Sizes are common ones, by eye
(UNVERIFIED). Pure, tested."""

import math

PANEL, WARE, STEEL = "#8d9296", "#f3f4f2", "#b9bcbf"
STALL, WASH, URINAL = 0.92, 0.85, 0.75  # metres from one to the next
LOW, HIGH = 0.25, 1.95  # the foot and the head of a partition


def _oval(f, s, d, a, b, z0, z1, part):
    """An upright oval body, `a` by `b` round (s, d)."""
    turns = [math.radians(30 * k) for k in range(12)]
    ring = f.ring([(s + a * math.cos(t), d + b * math.sin(t)) for t in turns])
    return (*part, ring, f.z + z0, f.z + z1)


def _toilet(f, s):
    ware, seat, steel = (
        ("ware", "paint", WARE),
        ("seat", "plastic", "#e4e4e0"),
        ("steel", "metal", STEEL),
    )
    return [
        f.box(s - 0.17, s + 0.17, 0.0, 0.16, 0.14, 0.4, *ware),
        _oval(f, s, 0.36, 0.15, 0.24, 0.14, 0.33, ware),
        _oval(f, s, 0.38, 0.19, 0.28, 0.33, 0.4, ware),
        _oval(f, s, 0.38, 0.195, 0.285, 0.4, 0.43, seat),
        f.box(s - 0.04, s + 0.04, 0.0, 0.1, 0.62, 0.74, *steel),
        f.box(s - 0.015, s + 0.015, 0.03, 0.06, 0.4, 0.62, *steel),
    ]


def stalls(f, e):
    """`stalls` toilets side by side against the wall behind `at`, each behind its own shut door."""
    n, pitch, deep = e.get("stalls", 3), e.get("pitch", STALL), e.get("depth", 1.5)
    panel, steel = ("partition", "metal", e.get("colour", PANEL)), ("steel", "metal", STEEL)
    left, out = -n * pitch / 2, []
    for i in range(n + 1):
        s = left + i * pitch
        s0 = s if i == 0 else s - 0.0125 if i < n else s - 0.025
        out.append(f.box(s0, s0 + 0.025, 0.0, deep, LOW, HIGH, *panel))
        p0 = min(max(s - 0.09, left), left + n * pitch - 0.18)  # the post that carries the door
        out.append(f.box(p0, p0 + 0.18, deep, deep + 0.03, 0.05, HIGH + 0.05, *panel))
        out.append(f.box(p0, p0 + 0.18, deep - 0.005, deep + 0.035, 0.0, 0.05, *steel))
    for i in range(n):
        s = left + (i + 0.5) * pitch
        a = left + 0.18 if i == 0 else s - pitch / 2 + 0.09
        b = left + n * pitch - 0.18 if i == n - 1 else s + pitch / 2 - 0.09
        out.append(f.box(a + 0.008, b - 0.008, deep, deep + 0.025, LOW, HIGH - 0.1, *panel))
        out.append(f.box(b - 0.09, b - 0.05, deep + 0.025, deep + 0.05, 1.0, 1.1, *steel))
        out += _toilet(f, s)
    out.append(f.box(left, -left, deep + 0.002, deep + 0.028, HIGH + 0.05, HIGH + 0.09, *steel))
    return out


def basins(f, e):
    """`basins` washbasins in one counter on the wall behind `at`, under one mirror."""
    n, deep = e.get("basins", 3), 0.55
    w = e.get("width", n * WASH)
    top, front = ("counter", "stone", "#d9d7d1"), ("apron", "stone", "#bfbcb5")
    bowl, drain, steel = (
        ("ware", "paint", WARE),
        ("drain", "paint", "#c3c8ca"),
        ("steel", "metal", STEEL),
    )
    out = [
        f.box(-w / 2, w / 2, 0.0, deep, 0.8, 0.84, *top),
        f.box(-w / 2, w / 2, 0.0, 0.02, 0.84, 0.94, *top),
        f.box(-w / 2, w / 2, deep - 0.03, deep - 0.01, 0.62, 0.8, *front),
        f.box(-w / 2, w / 2, 0.0, 0.012, 1.05, 2.0, "mirror", "metal", "#cdd8dc"),
    ]
    for i in range(n):
        s = (i + 0.5) * w / n - w / 2
        out.append(_oval(f, s, 0.31, 0.22, 0.16, 0.66, 0.846, bowl))
        out.append(_oval(f, s, 0.31, 0.185, 0.125, 0.7, 0.85, drain))
        out.append(f.box(s - 0.018, s + 0.018, 0.07, 0.1, 0.84, 0.99, *steel))
        out.append(f.box(s - 0.014, s + 0.014, 0.07, 0.22, 0.97, 0.99, *steel))
    for i in range(1, n):  # soap between two basins
        s = i * w / n - w / 2
        out.append(f.box(s - 0.05, s + 0.05, 0.012, 0.09, 0.98, 1.04, *steel))
    return out


def urinals(f, e):
    """`urinals` urinals on the wall behind `at`, with a screen between two."""
    n, out = e.get("urinals", 3), []
    ware, bowl = ("ware", "paint", WARE), ("drain", "paint", "#c3c8ca")
    panel, steel = ("partition", "metal", e.get("colour", PANEL)), ("steel", "metal", STEEL)
    for i in range(n):
        s = (i - (n - 1) / 2) * URINAL
        out.append(f.box(s - 0.19, s + 0.19, 0.0, 0.14, 0.45, 1.15, *ware))
        out.append(f.box(s - 0.12, s + 0.12, 0.14, 0.145, 0.62, 1.05, *bowl))
        out.append(_oval(f, s, 0.17, 0.18, 0.17, 0.42, 0.6, ware))
        out.append(f.box(s - 0.035, s + 0.035, 0.0, 0.09, 1.22, 1.34, *steel))
        if i < n - 1:
            m = s + URINAL / 2
            out.append(f.box(m - 0.0125, m + 0.0125, 0.0, 0.45, 0.45, 1.4, *panel))
    return out


KINDS = {"stalls": stalls, "basins": basins, "urinals": urinals}
