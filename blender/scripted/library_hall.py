"""What stands in the entrance hall, at the front desk and in the Reference Room of Sprague
Library, for `fitout.py`: the lit display case, rows of computers, tall tables, racks of books that show their
covers, benches, a bust and a globe. After the library's own tour (2026), which is for study only:
no cover, poster or notice of it is copied. Sizes by eye. Pure Python (no bpy)."""

import math

import office
import rounded

OAK = ("oak", "wood", "#c2925a")
DARK, WHITE = ("dark", "metal", "#2b2d31"), ("white", "plastic", "#e9e8e4")
GREY = ("desk_top_grey", "plastic", "#b9bab8")
COVERS = ("#8e2f2b", "#2f5f86", "#d8d2c2", "#c9953c", "#3c4a45")
PANE = ("pod_glass", "glass", "#9fb3bd")


def covers(f, s0, s1, d, z, seed=0, high=0.24):
    """Books side by side that show their covers, from `s0` to `s1`, their backs at `d`, on `z`."""
    out, s, k = [], s0, seed
    while True:
        wide = 0.13 + 0.012 * (k * 7 % 5)
        if s + wide > s1:
            return out
        tint = COVERS[(k * 3 + k // 5) % len(COVERS)]
        tall = high * (0.8 + 0.05 * (k * 3 % 5))
        out.append(f.box(s, s + wide, d, d + 0.02, z, z + tall, "cover_" + tint[1:], "paint", tint))
        s, k = s + wide + 0.05 + 0.02 * (k % 3), k + 1


def showcase(f, e):
    """A lit display case let into the wall, `width` by `height` from `base` up, `depth` deep behind
    `at`: glass boards with books in three groups, dark posters, an oak frame and a pane."""
    w, z0, deep = e.get("width", 4.0) / 2, e.get("base", 0.8), e.get("depth", 0.45)
    z1 = z0 + e.get("height", 1.5)
    back, blue = ("case_back", "paint", "#8a98a2"), ("case_cloth", "rubber", "#33708f")
    out = [
        f.box(-w, w, -deep, -deep + 0.02, z0, z1, *back),
        f.box(-w, w, -deep, 0.0, z0, z0 + 0.03, *blue),
        f.box(-w, w, -deep, 0.0, z1 - 0.03, z1, *WHITE),
        f.box(-w + 0.1, w - 0.1, -0.14, -0.06, z1 - 0.05, z1 - 0.03, "light", "paint", "#f6f7fb"),
        f.box(-w + 0.02, w - 0.02, -0.03, -0.02, z0 + 0.02, z1 - 0.02, *PANE),
    ]
    for s in (-w, w - 0.02):
        out.append(f.box(s, s + 0.02, -deep, 0.0, z0, z1, *WHITE))
    for s0, s1, a, b in (
        (-w - 0.07, w + 0.07, z0 - 0.07, z0),
        (-w - 0.07, w + 0.07, z1, z1 + 0.07),
        (-w - 0.07, -w, z0, z1),
        (w, w + 0.07, z0, z1),
    ):
        out.append(f.box(s0, s1, -0.01, 0.03, a, b, *OAK))
    high = (z1 - z0 - 0.1) / 3
    for k in range(3):  # a group at each end and one in the middle
        mid = (k - 1) * (w - 0.55)
        for row in range(3):
            z = z0 + 0.03 + row * high
            if row:
                out.append(f.box(mid - 0.45, mid + 0.45, -deep + 0.02, -0.12, z - 0.01, z, *PANE))
            out += covers(f, mid - 0.43, mid + 0.43, -deep + 0.12, z, k * 5 + row * 2, 0.27)
    for s in (-w / 2 + 0.1, w / 2 - 0.1):  # a dark poster between two groups, with plain fields
        g = f.moved(s, -deep + 0.02)
        out.append(g.box(-0.3, 0.3, 0.0, 0.01, z0 + 0.45, z1 - 0.2, "poster", "paint", "#2c2a2e"))
        out += covers(g, -0.25, 0.27, 0.0, z0 + 0.85, 3, 0.2)
    return out


def task_chair(f, e=None):
    """A chair of blue plastic with a grey seat on five white arms with castors, its sitter looking
    ahead; `lift` raises its seat for a high desk."""
    e = e or {}
    up, g = e.get("lift", 0.0), f.moved(0.0, 0.0)
    g.z = f.z + up
    white = ("chair_base", "plastic", "#dedbd4")
    parts = office.side_chair(g, e.get("colour", "#8d8c8a"), e.get("back", "#2f7396"))[:2]
    post = [(0.1, 0.03), (0.3, 0.03), (0.3, 0.018), (0.44 + up, 0.018)]
    out = [
        *parts,
        rounded.turned(f, (0, 0, 0), post, *white, n=8),
        g.box(-0.02, 0.02, -0.24, -0.02, 0.41, 0.435, *white),
        g.box(-0.02, 0.02, -0.25, -0.225, 0.41, 0.66, *white),
    ]
    for i in range(5):
        h = f.moved(0.0, 0.0, 72.0 * i)
        out.append(h.box(-0.018, 0.018, 0.02, 0.29, 0.07, 0.1, *white))
        out.append(h.box(-0.022, 0.022, 0.25, 0.3, 0.0, 0.07, "castor", "plastic", "#4b4d50"))
    return out


def computers(f, e):
    """Oak desks side by side, each with a screen on a flat computer, keys and a chair, `seats` in a
    row, their sitters looking along `face`; behind them a grey-blue screen of cloth, and beyond it
    the same again (`single`: not). `at` is the middle, of a single row its far edge. `height` is
    the height of the top."""
    n, pitch, deep = e.get("seats", 3), e.get("pitch", 1.2), 0.74
    w, h = n * pitch / 2, e.get("height", 0.75)
    cloth = ("screen_cloth", "carpet", "#4b5d66")
    out = [f.box(-w, w, -0.025, 0.0 if e.get("single") else 0.025, 0.12, h + 0.36, *cloth)]
    for g in (f,) if e.get("single") else (f, f.moved(0.0, 0.0, 180.0)):
        out.append(g.box(-w, w, -deep, -0.025, h - 0.035, h, *OAK))
        for k in range(n + 1):
            s = min(max(-w + k * pitch - 0.0175, -w), w - 0.035)
            out.append(g.box(s, s + 0.035, -deep + 0.03, -0.025, 0.0, h - 0.035, *OAK))
        for k in range(n):
            q = g.moved(-w + (k + 0.5) * pitch, 0.0)
            out.append(q.box(-0.19, 0.19, -0.42, -0.06, h, h + 0.08, *DARK))
            out += office.monitor(q.moved(0.0, -0.3), h + 0.08)
            out.append(q.box(-0.22, 0.22, -0.66, -0.53, h, h + 0.018, *DARK))
            turn = (k * 37 % 5 - 2) * 9.0  # no two of them stand alike
            out += task_chair(q.moved(0.04 * (k % 3 - 1), -deep - 0.12, turn), {"lift": h - 0.75})
    return out


def bar_table(f, e):
    """A tall white table against the wall behind `at` on two leaning oak legs, with `seats` oak
    stools on white legs before it."""
    w, n, h = e.get("width", 2.4) / 2, e.get("seats", 3), 1.05
    out = [rounded.slab(f, -w, w, 0.0, 0.6, h - 0.035, h, *WHITE, r=0.05)]
    for s in (-w + 0.12, w - 0.2):
        foot = [(s, 0.5, 0.0), (s + 0.07, 0.5, 0.0), (s + 0.07, 0.57, 0.0), (s, 0.57, 0.0)]
        head = [(a, b - 0.08, h - 0.035) for a, b, _ in foot]
        out.append(rounded.loft(f, [foot, head], *OAK, smooth=False))
    for i in range(n):
        g = f.moved((i - (n - 1) / 2) * 2 * w / n, 0.78, 180.0)
        out.append(rounded.slab(g, -0.2, 0.2, -0.2, 0.2, 0.72, 0.745, *OAK, r=0.06))
        out.append(rounded.slab(g, -0.19, 0.19, -0.22, -0.2, 0.80, 1.02, *OAK, r=0.008))
        for a in (-0.19, 0.17):
            out.append(g.box(a, a + 0.02, -0.2, -0.18, 0.0, 0.95, *WHITE))
            out.append(g.box(a, a + 0.02, 0.16, 0.18, 0.0, 0.72, *WHITE))
        out.append(g.box(-0.17, 0.17, 0.16, 0.18, 0.26, 0.28, *WHITE))
    return out


def rack(f, e):
    """An oak rack on the wall behind `at` with `shelves` boards of books that show their covers."""
    w, n = e.get("width", 1.8) / 2, e.get("shelves", 4)
    h, wood = 0.12 + n * 0.36, OAK
    out = [f.box(-w, w, 0.0, 0.03, 0.0, h, *wood)]
    bays = max(1, round(2 * w / 0.95))
    for k in range(bays + 1):
        s = min(max(-w + 2 * w * k / bays - 0.0125, -w), w - 0.025)
        out.append(f.box(s, s + 0.025, 0.03, 0.3, 0.0, h, *wood))
    for row in range(n + 1):
        z = 0.1 + row * 0.36
        out.append(f.box(-w, w, 0.03, 0.3 if row < n else 0.32, z, z + 0.02, *wood))
        for k in range(bays if row < n else 0):
            s = -w + 2 * w * k / bays
            span = (s + 0.06, s + 2 * w / bays - 0.05)
            out += covers(f, *span, 0.16 + 0.03 * (k % 2), z + 0.02, row * 4 + k * 3, 0.25)
    return out


def book_ark(f, e):
    """A stand between two pointed oak boards, as the bows of two boats, with four dark boards of
    books that show their covers to `face`."""
    del e
    half = [(0.30, 0.0), (0.27, 0.5), (0.2, 1.0), (0.1, 1.35), (0.0, 1.5)]
    shape = half + [(-d, z) for d, z in reversed(half[:-1])]
    out = []
    for s in (-0.5, 0.46):
        loops = [[(a, d, z) for d, z in shape] for a in (s, s + 0.04)]
        out.append(rounded.loft(f, loops, *OAK, smooth=False))
    for k, z in enumerate((0.2, 0.52, 0.84, 1.13)):
        d = 0.24 - 0.045 * k
        out.append(f.box(-0.46, 0.46, -d, d, z, z + 0.02, *DARK))
        for g in (f, f.moved(0.0, 0.0, 180.0)):
            out += covers(g, -0.44, 0.45, d - 0.07, z + 0.02, 2 * k, 0.24)
    return out


def bench_seat(f, e):
    """An oak bench with a blue cushion, its sitters looking along `face`."""
    w = e.get("width", 1.5) / 2
    out = [
        f.box(-w, w, -0.2, 0.2, 0.36, 0.41, *OAK),
        rounded.slab(
            f, -w + 0.02, w - 0.02, -0.19, 0.19, 0.41, 0.47, "cushion", "rubber", "#2c456f", r=0.03
        ),
    ]
    for s in (-w + 0.04, w - 0.1):
        for d in (-0.19, 0.13):
            out.append(f.box(s, s + 0.06, d, d + 0.06, 0.0, 0.36, *OAK))
    out.append(f.box(-w + 0.1, w - 0.1, -0.015, 0.015, 0.14, 0.18, *OAK))
    return out


def curved_desk(f, e):
    """A low desk whose front bends toward `face`, with a grey top on oak; met from ahead."""
    w, h, out = e.get("width", 2.0) / 2, 0.76, []

    def bow(bulge, inner):
        arc = [(w * math.sin(t), bulge * math.cos(t) - 0.02) for t in _half()]
        return f.ring([*arc, (w, inner), (-w, inner)][::-1])

    out.append(("oak", "wood", OAK[2], bow(0.42, -0.5), f.z + h - 0.06, f.z + h - 0.01))
    out.append((*GREY, bow(0.41, -0.49), f.z + h - 0.01, f.z + h))
    for s in (-w, w - 0.04):
        out.append(f.box(s, s + 0.04, -0.5, -0.03, 0.0, h - 0.06, *OAK))
    out.append(f.box(-w + 0.04, w - 0.04, -0.12, -0.09, 0.3, h - 0.06, *OAK))
    return (
        out
        + office.monitor(f.moved(-0.3, -0.2, 180.0), h)
        + office.chair(f.moved(0.0, -0.8), "#3a3d42")
    )


def _half():
    return [-math.pi / 2 + math.pi * k / 12 for k in range(13)]


def bust(f, e):
    """A dark bust of nobody in particular on a pale stone pedestal."""
    del e
    stone, bronze = ("pedestal", "stone", "#cfc6b4"), ("bust", "metal", "#3a322b")
    body = [(0.0, 0.09), (0.05, 0.09), (0.08, 0.06), (0.11, 0.17), (0.2, 0.2), (0.27, 0.07)]
    head = [(0.30, 0.06), (0.36, 0.085), (0.43, 0.1), (0.5, 0.085), (0.55, 0.03)]
    return [
        f.box(-0.19, 0.19, -0.19, 0.19, 0.0, 1.15, *stone),
        f.box(-0.22, 0.22, -0.22, 0.22, 1.15, 1.2, *stone),
        rounded.turned(f, (0, 0, 1.2), body + head, *bronze, n=14),
    ]


def globe(f, e):
    """A globe in an oak ring on a low stand."""
    del e
    ball = [(0.5 - 0.19 * math.cos(a), max(0.19 * math.sin(a), 0.004)) for a in _turn()]
    out = [
        rounded.turned(f, (0, 0, 0.28), ball, "globe", "plastic", "#3f7d97", n=16),
        rounded.turned(f, (0, 0, 0), [(0.77, 0.25), (0.8, 0.25)], *OAK, n=16),
        rounded.turned(f, (0, 0, 0), [(0.0, 0.2), (0.03, 0.2), (0.06, 0.04), (0.6, 0.03)], *OAK),
    ]
    for i in range(3):
        out.append(f.moved(0, 0, 120.0 * i).box(0.2, 0.24, -0.02, 0.02, 0.0, 0.78, *OAK))
    return out


def _turn():
    return [math.pi * k / 10 for k in range(11)]


KINDS = {
    "showcase": showcase,
    "task_chair": task_chair,
    "computers": computers,
    "bar_table": bar_table,
    "rack": rack,
    "book_ark": book_ark,
    "bench_seat": bench_seat,
    "curved_desk": curved_desk,
    "bust": bust,
    "globe": globe,
}
