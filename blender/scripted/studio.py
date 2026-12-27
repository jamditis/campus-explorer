"""What stands and hangs in a television or film studio: cameras, curtains, the pipe grid with its
lamps, platforms, a news desk, kitchen counters, a corner sofa. Boxes for `fitout.py`, in the frame
of a set (`f`: s to the right of someone who looks ahead, d ahead, z up). Sizes by eye from the
university's photographs of its studios (UNVERIFIED). Pure, tested."""

import math

BLACK, IRON, GLOW = "#17181a", "#2b2d30", "#f3efe2"


def _round(f, s, d, r, z0, z1, part, n=16):
    turns = [2 * math.pi * (k + 0.5) / n for k in range(n)]
    ring = f.ring([(s + r * math.cos(t), d + r * math.sin(t)) for t in turns])
    return (*part, ring, f.z + z0, f.z + z1)


def camera(f, _e):
    """A studio camera on a pedestal, its lens ahead."""
    iron, black = ("iron", "metal", IRON), ("camera", "plastic", BLACK)
    out = [_round(f, 0.0, 0.0, 0.07, 0.12, 1.1, iron, 8)]
    for k in range(3):
        g = f.moved(0.0, 0.0, 120.0 * k)
        out.append(g.box(-0.04, 0.04, 0.0, 0.5, 0.07, 0.14, *iron))
        out.append(g.box(-0.05, 0.05, 0.42, 0.52, 0.0, 0.09, *black))
    out.append(_round(f, 0.0, 0.0, 0.26, 0.86, 0.89, iron, 14))  # the ring one steers with
    out.append(f.box(-0.11, 0.11, -0.16, 0.16, 1.1, 1.18, *iron))
    out.append(f.box(-0.09, 0.09, -0.3, 0.24, 1.18, 1.42, *black))
    out.append(f.box(-0.08, 0.08, 0.24, 0.56, 1.22, 1.38, "lens", "plastic", "#22252b"))
    out.append(f.box(-0.12, 0.12, 0.56, 0.6, 1.18, 1.42, *black))
    out.append(f.box(-0.15, 0.15, -0.16, -0.12, 1.44, 1.63, *black))
    out.append(f.box(-0.13, 0.13, -0.165, -0.16, 1.46, 1.61, "screen", "glass", "#1a2333"))
    for s in (-0.17, 0.15):
        out.append(f.box(s, s + 0.02, -0.62, -0.1, 1.12, 1.14, *iron))
    return out


def curtain(f, e):
    """A curtain in folds along the wall behind `at`; `parts`: other colours as [from, to, colour]
    along it."""
    w, z, h = e.get("width", 4.0), e.get("base", 0.03), e.get("height", 2.9)
    fold, out = 0.24, []
    n = max(1, round(w / (4 * fold)))
    long = w / n
    for i in range(n):
        s0 = -w / 2 + i * long
        mid = s0 + long / 2
        colour = next(
            (c for a, b, c in e.get("parts", []) if a <= mid <= b), e.get("colour", BLACK)
        )
        front = [
            (s0 + long * k / 8, 0.13 + (0.05 if k % 2 else -0.05) * (0 < k < 8)) for k in range(9)
        ]
        ring = f.ring([(s0, 0.04), *front, (s0 + long, 0.04)])
        out.append(("curtain_" + colour[1:], "rubber", colour, ring, f.z + z, f.z + h))
    return out


def grid(f, e):
    """Pipes in both directions `height` over the floor, `width` by `depth` round `at`, with lamps
    that hang from every second crossing."""
    w, deep, z = e.get("width", 6.0), e.get("depth", 5.0), e.get("height", 2.9)
    pitch, iron, out = e.get("pitch", 1.5), ("iron", "metal", BLACK), []
    n, m = max(1, round(w / pitch)), max(1, round(deep / pitch))
    ss = [-w / 2 + w * i / n for i in range(n + 1)]
    ds = [-deep / 2 + deep * i / m for i in range(m + 1)]
    out += [f.box(s - 0.025, s + 0.025, -deep / 2, deep / 2, z - 0.05, z, *iron) for s in ss]
    out += [f.box(-w / 2, w / 2, d - 0.025, d + 0.025, z - 0.1, z - 0.05, *iron) for d in ds]
    for i, s in enumerate(ss[1:-1]):
        for k, d in enumerate(ds[1:-1]):
            if (i + k) % 2:
                continue
            g = f.moved(s, d, 45.0 * ((3 * i + 5 * k) % 8))
            out.append(g.box(-0.015, 0.015, -0.015, 0.015, z - 0.3, z - 0.1, *iron))
            out.append(g.box(-0.13, 0.13, -0.12, 0.12, z - 0.56, z - 0.3, *iron))
            out.append(g.box(-0.1, 0.1, 0.12, 0.125, z - 0.53, z - 0.33, "glow", "plastic", GLOW))
    return out


def platform(f, e):
    """A stage with `sides` corners of `radius`, its rim lit when `glow` names a colour."""
    r, h, n = e.get("radius", 1.8), e.get("height", 0.3), e.get("sides", 24)
    top = (
        "stage_" + e.get("colour", "#8a6a4c")[1:],
        e.get("finish", "wood"),
        e.get("colour", "#8a6a4c"),
    )
    z = e.get("base", 0.0)
    if not e.get("glow"):
        return [_round(f, 0.0, 0.0, r, z, z + h, top, n)]
    rim = ("rim_" + e["glow"][1:], "plastic", e["glow"])
    edge = ("steel", "metal", "#a9abad")
    return [
        _round(f, 0.0, 0.0, r - 0.02, 0.0, 0.05, edge, n),
        _round(f, 0.0, 0.0, r - 0.01, 0.05, h - 0.04, rim, n),
        _round(f, 0.0, 0.0, r, h - 0.04, h, top, n),
    ]


def news_desk(f, e):
    """A desk whose lit front bends round the people behind it, on a platform of height `base`."""
    r, z, half = e.get("radius", 1.7), e.get("base", 0.0), math.radians(e.get("bend", 45.0))
    n, out = 10, []

    def arc(r0, r1, z0, z1, part):
        a = [-half + 2 * half * k / n for k in range(n + 1)]
        pts = [(r1 * math.sin(t), r1 * math.cos(t) - r) for t in a]
        pts += [(r0 * math.sin(t), r0 * math.cos(t) - r) for t in reversed(a)]
        out.append((*part, f.ring(pts), f.z + z + z0, f.z + z + z1))

    arc(r - 0.03, r, 0.12, 0.66, ("front", "plastic", e.get("colour", "#2456c8")))
    arc(r - 0.06, r - 0.03, 0.04, 0.72, ("gold", "metal", "#b8a376"))
    arc(r - 0.65, r + 0.03, 0.72, 0.77, ("desk_top", "plastic", BLACK))
    return out


def kitchen(f, e):
    """Counters with a sink, a cooker and a fridge along the wall behind `at`."""
    w = e.get("width", 3.6)
    wood, top, steel = (
        ("maple", "wood", "#d2b183"),
        ("worktop", "stone", "#34363a"),
        ("steel", "metal", "#b9bcbf"),
    )
    a, b = -w / 2, w / 2
    out = [
        f.box(a, b - 0.8, 0.06, 0.6, 0.1, 0.88, *wood),
        f.box(a, b - 0.8, 0.1, 0.54, 0.0, 0.1, "plinth", "plastic", BLACK),
        f.box(a, b - 0.8, 0.0, 0.63, 0.88, 0.92, *top),
        f.box(b - 0.78, b, 0.0, 0.7, 0.02, 1.8, *steel),
        f.box(b - 0.785, b - 0.77, 0.7, 0.74, 0.7, 1.5, *steel),
        f.box(a + 0.5, a + 1.05, 0.12, 0.5, 0.91, 0.925, *steel),
        f.box(a + 0.76, a + 0.79, 0.05, 0.08, 0.92, 1.2, *steel),
        f.box(a + 0.76, a + 0.79, 0.05, 0.25, 1.18, 1.2, *steel),
        f.box(b - 1.55, b - 0.95, 0.03, 0.62, 0.9, 0.935, "cooker", "plastic", BLACK),
        f.box(b - 1.52, b - 0.98, 0.6, 0.615, 0.2, 0.8, "cooker", "plastic", BLACK),
    ]
    for i in range(1, int((w - 0.8) / 0.6)):
        s = a + 0.6 * i
        out.append(
            f.box(s - 0.005, s + 0.005, 0.6, 0.603, 0.12, 0.86, "joint", "plastic", "#6d5a3c")
        )
    return out


KINDS = {
    "camera": camera,
    "curtain": curtain,
    "light_grid": grid,
    "platform": platform,
    "news_desk": news_desk,
    "kitchen": kitchen,
}
