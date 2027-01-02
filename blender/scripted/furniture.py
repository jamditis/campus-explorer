"""Campus furniture: the walk lamps, bollards, festoon lights, strap benches, directories, emergency
phones, flagpoles, café tables and stone game tables of the campus core.

Every builder makes ONE object through `kit.Builder` and returns it. `at` is the point on the
ground, `angle` is degrees anticlockwise from east: the way the thing faces, the way a flag blows,
the side a banner hangs on. Shapes are read off photographs of the things themselves (the campus
lamp, the festoon walks of the Alumni Green and the blue phones stand in drone pictures of 2020 to
2024); heights are from the 2023 scan where it caught a top. What a plan does not know it marks
`unverified`.

The glass of every light has a material of its own (`lamp_globe`, `lamp_slot`, `lamp_bulb`,
`lamp_blue`): the viewer finds the lights of the campus by these names after dark
(`viewer/lamp-math.js`).
"""

import math

import kit
from fixtures import _m, _name, _sweep

LIGHTS = {
    "globe": ("lamp_globe", "#eef0ee", 0.25),
    "slot": ("lamp_slot", "#f4efe2", 0.25),
    "bulb": ("lamp_bulb", "#fff0d0", 0.3),
    "blue": ("lamp_blue", "#2f5cff", 0.3),
}
FLAG = {
    "red": "#b22234",
    "white": "#f4f4f1",
    "blue": "#3c3b6e",
    "msu": "#8f1d2c",
    "grey": "#6d6a68",
    "buff": "#e4d3ab",
    "crimson": "#c4273f",
    "sky": "#5f83bd",
    "steel": "#a9b2bd",
    "gold": "#c79a3a",
}
RINGS = {"seal": ((0.17, 0.19), (0.28, 0.31))}
CLOTH = {"nj": "buff", "seal": "crimson"}  # the colour of a plain flag; else white


def _light(kind):
    name, rgb, rough = LIGHTS[kind]
    return kit.mat("glass", name, kit.srgb(rgb), rough=rough)


def _lathe(b, at, profile, material, sides=12, turn=0.0, smooth=True):
    """A turned shape: `profile` [(radius, height over `at`), ...] from the foot up."""
    x, y, z = at
    ring = [math.tau * i / sides + math.radians(turn) for i in range(sides)]
    v, rows = [], []
    for r, h in profile:
        if r < 1e-6:
            rows.append([len(v)])
            v.append((x, y, z + h))
        else:
            rows.append([len(v) + i for i in range(sides)])
            v += [(x + r * math.cos(a), y + r * math.sin(a), z + h) for a in ring]
    f = []
    for lo, hi in zip(rows, rows[1:], strict=False):
        for i in range(sides):
            j = (i + 1) % sides
            if len(lo) == 1 and len(hi) == 1:
                continue
            if len(hi) == 1:
                f.append((lo[i], lo[j], hi[0]))
            elif len(lo) == 1:
                f.append((lo[0], hi[j], hi[i]))
            else:
                f.append((lo[i], lo[j], hi[j], hi[i]))
    b.faces(v, f, material, smooth=smooth)


def _box(b, at, angle, u, v, w, material):
    """A box over the local ranges `u` (forward), `v` (left) and `w` (up)."""
    P = kit.placer(at, angle)
    mid = P(sum(u) / 2, sum(v) / 2, sum(w) / 2)
    b.box(mid, (u[1] - u[0], v[1] - v[0], w[1] - w[0]), material, angle=angle)


def post_lamp(name, at, angle, height=4.6, *, banner=False, footing=0.0, unverified=True):
    """The campus walk lamp: a black post with a round pedestal 1.2 m high and a slim shaft, and a
    white acorn globe 0.55 m high in a black cup. `banner`: the red cloth banner with a black
    head that hangs beside the shaft on the side `angle` looks to: two plain fields, for the words
    and marks on it are the university's. `footing`: the height of the round concrete base, 0.6 m
    wide, that carries the post where it stands in a lawn or a bank; the whole lamp stands on it."""
    b, H = kit.Builder(_name(name, unverified)), height
    blk = _m("black")
    if footing:
        base = ((0.3, -0.15), (0.3, footing - 0.02), (0.28, footing), (0.0, footing))
        grey = kit.mat("concrete", "wall_b5b2a9", kit.srgb("#b5b2a9"), rough=0.85)
        _lathe(b, at, base, grey, sides=16)
        at = (at[0], at[1], at[2] + footing)
    post = (
        (0.23, -0.05), (0.23, 0.05), (0.17, 0.10), (0.13, 0.24), (0.11, 0.36), (0.11, 1.12),
        (0.135, 1.15), (0.135, 1.22), (0.08, 1.3), (0.055, 1.42), (0.042, H - 0.92),
        (0.07, H - 0.9), (0.07, H - 0.85), (0.05, H - 0.8), (0.08, H - 0.7), (0.13, H - 0.58),
        (0.13, H - 0.54), (0.0, H - 0.54),
    )  # fmt: skip
    _lathe(b, at, post, blk, sides=10)
    globe = (
        (0.12, H - 0.56), (0.165, H - 0.5), (0.195, H - 0.36), (0.185, H - 0.25),
        (0.14, H - 0.14), (0.06, H - 0.06), (0.0, H - 0.05),
    )  # fmt: skip
    _lathe(b, at, globe, _light("globe"), sides=12)
    _lathe(b, at, ((0.035, H - 0.075), (0.025, H - 0.03), (0.0, H)), blk, sides=6)
    if banner:
        P, red = (
            kit.placer(at, angle),
            kit.mat("paint", "banner_red", kit.srgb("#c5102e"), rough=0.8),
        )
        lo, hi = H - 2.65, H - 1.2
        for w in (lo, hi):
            b.beam(P(0.0, 0, w), P(0.72, 0, w), 0.025, 0.025, blk)
        for side in (1, -1):  # both faces of the cloth, wound to look outward
            s = 0.004 * side
            face = [(0, 1, 2, 3)] if side < 0 else [(3, 2, 1, 0)]
            cloth = [P(0.09, s, lo), P(0.7, s, lo), P(0.7, s, hi - 0.27), P(0.09, s, hi - 0.27)]
            b.faces(cloth, face, red)
            head = [P(0.09, s, hi - 0.27), P(0.7, s, hi - 0.27), P(0.7, s, hi), P(0.09, s, hi)]
            b.faces(head, face, _m("station"))
    return b.finish(weld=0, recalc=False)


def bollard(name, at, angle, height=1.0, *, unverified=True):
    """Round bronze-black bollard, 0.17 m thick, with a lit slot of three rings under its cap (the
    amphitheatre's steps)."""
    b, H = kit.Builder(_name(name, unverified)), height
    skin = kit.mat("metal", "bollard_bronze", kit.srgb("#2f2b28"), rough=0.5, metal=0.4)
    _lathe(b, at, ((0.085, -0.05), (0.085, H - 0.2), (0.07, H - 0.2)), skin, sides=12)
    _lathe(b, at, ((0.07, H - 0.2), (0.07, H - 0.06)), _light("slot"), sides=12)
    for h in (H - 0.155, H - 0.105):
        _lathe(
            b, at, ((0.07, h), (0.085, h), (0.085, h + 0.012), (0.07, h + 0.012)), skin, sides=12
        )
    cap = ((0.07, H - 0.06), (0.085, H - 0.06), (0.085, H - 0.01), (0.075, H), (0.0, H))
    _lathe(b, at, cap, skin, sides=12)
    return b.finish(weld=0, recalc=False)


def string_lights(
    name, poles, wires, ground, *, height=3.15, sag=0.3, step=0.6, posts=True, unverified=True
):
    """Festoon lights over a walk: light grey round `poles` [(x, y), ...] on round concrete feet,
    and `wires` [(i, j), ...] between their tops, each hanging `sag` metres low in its middle with a
    round bulb every `step` metres. `ground(x, y)` gives the height under a pole. With `posts`
    false the wires hang from things that stand there already (flagpoles): no pole is built."""
    b = kit.Builder(_name(name, unverified))
    pole = kit.mat("metal", "festoon_pole", kit.srgb("#c9cccd"), rough=0.4, metal=0.5)
    wire, bulb = _m("lamp"), _light("bulb")
    top = []
    for x, y in poles:
        z = ground(x, y)
        top.append((x, y, z + height - 0.06))
        if not posts:
            continue
        _lathe(b, (x, y, z), ((0.24, -0.1), (0.24, 0.1), (0.22, 0.12), (0.0, 0.12)), _m("footing"))
        foot = ((0.09, 0.1), (0.09, 0.15), (0.055, 0.17), (0.055, height), (0.0, height + 0.01))
        _lathe(b, (x, y, z), foot, pole, sides=10)
    for i, j in wires:
        p, q = top[i], top[j]
        span = math.dist(p, q)
        hang = lambda t, p=p, q=q: tuple(  # noqa: E731
            a + (c - a) * t - (4 * sag * t * (1 - t) if k == 2 else 0)
            for k, (a, c) in enumerate(zip(p, q, strict=True))
        )
        n = max(4, round(span / 0.9))
        side = (q[1] - p[1], p[0] - q[0], 0.0)
        _sweep(b, [hang(k / n) for k in range(n + 1)], 0.009, side, wire, sides=3)
        m = max(1, int((span - 0.3) / step))
        for k in range(m + 1):
            x, y, z = hang((k + 0.5) / (m + 1))
            _lathe(b, (x, y, z - 0.03), ((0.022, -0.02), (0.022, 0.03)), wire, sides=4)
            ball = ((0.0, -0.1), (0.021, -0.093), (0.034, -0.075), (0.036, -0.045), (0.018, -0.012))
            _lathe(b, (x, y, z - 0.03), ball, bulb, sides=9)
    return b.finish(weld=0, recalc=False)


def strap_bench(name, at, angle, length=1.8, *, unverified=True):
    """The campus bench: black steel straps bent from the front lip over the seat to the rolled top
    of the back, on two leg frames whose arms loop forward. People look the way of `angle`."""
    b, P, blk = kit.Builder(_name(name, unverified)), kit.placer(at, angle), _m("black")
    side = (
        (0.27, 0.36), (0.3, 0.42), (0.25, 0.455), (0.05, 0.43), (-0.13, 0.43), (-0.2, 0.49),
        (-0.27, 0.68), (-0.33, 0.84), (-0.37, 0.86), (-0.4, 0.83),
    )  # fmt: skip
    n = max(4, round((length - 0.06) / 0.083))
    for i in range(n + 1):
        v0 = (i / n - 0.5) * (length - 0.1)
        v = [P(u, v0 + s * 0.022, w) for u, w in side for s in (-1, 1)]
        f = [(2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2) for k in range(len(side) - 1)]
        b.faces([*v, *v], f + [tuple(j + len(v) for j in q[::-1]) for q in f], blk)
    for u, w in ((0.24, 0.42), (-0.1, 0.4), (-0.32, 0.79)):
        b.beam(P(u, -length / 2, w), P(u, length / 2, w), 0.035, 0.025, blk)
    across = [c - a for c, a in zip(P(0, 1), P(0, 0), strict=True)]
    for v in (-length / 2, length / 2):
        frame = [(0.27, -0.03), (0.24, 0.4), (-0.12, 0.38), (-0.22, -0.03)]
        _sweep(b, [P(u, v, w) for u, w in frame], 0.022, across, blk, sides=6)
        arm = [(-0.27, 0.66), (0.1, 0.66), (0.26, 0.62), (0.29, 0.53), (0.24, 0.42)]
        _sweep(b, [P(u, v, w) for u, w in arm], 0.018, across, blk, sides=6)
        b.beam(P(-0.12, v, 0.39), P(-0.33, v, 0.82), 0.03, 0.03, blk)
    return b.finish(weld=0, recalc=False)


DIRECTORY = (
    (0.32,),
    (),
    (0.3, 0.44, 0.34),
    (),
    (0.34, 0.24, 0.46, 0.36, 0.3, 0.44, 0.4, 0.28, 0.42),
)


def directory(name, at, angle, height=2.3, *, width=0.75, unverified=True):
    """Campus directory: a dark grey slab with a red band down its left edge, a yellow piece at the
    band's foot and white lines of text on its face (drawn as bars, not as words)."""
    b, P, H = kit.Builder(_name(name, unverified)), kit.placer(at, angle), height
    left = -width / 2  # as the reader in front of it sees it
    slab = kit.mat("metal", "directory_grey", kit.srgb("#3b3a3e"), rough=0.5, metal=0.2)
    _box(b, at, angle, (-0.05, 0.05), (left, -left), (-0.05, H), slab)
    band = (left - 0.006, left + 0.1)
    _box(b, at, angle, (-0.054, 0.056), band, (0.55, H + 0.004), _m("red"))
    _box(b, at, angle, (-0.054, 0.056), band, (0.3, 0.55), _m("yellow"))
    z = H - 0.16
    for group in DIRECTORY:
        for long in group:
            if z < 0.62:
                break
            v0, v1 = left + 0.15, left + 0.15 + long * width / 0.75
            line = [
                P(0.053, v0, z - 0.028),
                P(0.053, v1, z - 0.028),
                P(0.053, v1, z),
                P(0.053, v0, z),
            ]
            b.faces(line, [(0, 1, 2, 3)], _m("xbuck"))
            z -= 0.075
        z -= 0.07
    return b.finish(weld=0, recalc=False)


def blue_light(name, at, angle, height=2.4, *, unverified=True):
    """Emergency phone: a slim blue tower on a concrete pad, a lit blue lamp on top, the phone's
    steel panel at chest height on the side `angle` looks to."""
    b, H = kit.Builder(_name(name, unverified)), height
    blue, white = kit.mat("paint", "phone_blue", kit.srgb("#0f4fc4"), rough=0.45), _m("xbuck")
    for u, v, w, material in (
        ((-0.55, 0.65), (-0.6, 0.6), (-0.1, 0.03), _m("footing")),
        ((-0.1, 0.1), (-0.17, 0.17), (0.0, H - 0.3), blue),
        ((0.09, 0.112), (-0.12, 0.12), (1.12, 1.5), _m("galv")),
        ((0.09, 0.15), (-0.14, 0.14), (1.07, 1.11), blue),
        ((0.09, 0.106), (-0.12, 0.12), (H - 0.45, H - 0.39), white),
        ((-0.035, 0.035), (-0.174, 0.174), (H - 1.25, H - 0.5), white),  # the word, one bar a side
    ):
        _box(b, at, angle, u, v, w, material)
    lens = ((0.12, H - 0.3), (0.13, H - 0.27), (0.13, H - 0.07), (0.1, H - 0.02), (0.0, H))
    _lathe(b, at, lens, _light("blue"), sides=10)
    return b.finish(weld=0, recalc=False)


def flag_cloth(length, drop, columns=15):
    """The waving cloth of a flag as columns: [(u, v, droop)] along the fly, 0 at the pole. The wave
    grows toward the free end, which hangs a little."""
    out = []
    for i in range(columns + 1):
        t = i / columns
        wave = 0.1 * length * t * math.sin(2.4 * math.pi * t)
        out.append((length * t * 0.96, wave, 0.16 * drop * t * t))
    return out


# what stands on a plain flag: (from, to) along the fly and (from, to) down, in shares of each
MARKS = {
    "us": (),
    "nj": (  # the blue shield between its two figures, the helmet over it, the ribbon under it
        ((0.44, 0.56), (0.36, 0.64), "sky"),
        ((0.455, 0.545), (0.26, 0.35), "steel"),
        ((0.38, 0.425), (0.36, 0.66), "red"),
        ((0.575, 0.62), (0.36, 0.66), "gold"),
        ((0.36, 0.64), (0.68, 0.73), "steel"),
    ),
    "seal": (  # the university's bell and the two lines under it, inside RINGS
        ((0.47, 0.53), (0.4, 0.45), "white"),
        ((0.455, 0.545), (0.45, 0.55), "white"),
        ((0.44, 0.56), (0.55, 0.58), "white"),
    ),
    "msu": (  # the shield and the two lines of the university's name, as bars
        ((0.17, 0.3), (0.34, 0.5), "msu"),
        ((0.185, 0.285), (0.5, 0.57), "msu"),
        ((0.21, 0.26), (0.57, 0.63), "msu"),
        ((0.34, 0.86), (0.36, 0.45), "msu"),
        ((0.34, 0.86), (0.5, 0.515), "grey"),
        ((0.5, 0.86), (0.55, 0.63), "grey"),
    ),
}


def _flag(b, P, top, kind, length):
    """One flag, seen from both sides, its upper corner at height `top` on the pole."""
    m = {k: kit.mat("paint", f"flag_{k}", kit.srgb(v), rough=0.85) for k, v in FLAG.items()}
    drop = length / 1.7
    cols = flag_cloth(length, drop)
    n = len(cols) - 1

    def on(u, v, off):
        """The place `u` along and `v` down the cloth (shares), `off` metres before it."""
        k = min(int(u * n), n - 1)
        x, y, d = (p + (q - p) * (u * n - k) for p, q in zip(cols[k], cols[k + 1], strict=True))
        return P(0.05 + x, y + off, top - d - drop * v)

    def piece(ring, colour, off=0.0):
        """One four-cornered piece of the picture, on both sides of the cloth."""
        for side, f in ((1, (3, 2, 1, 0)), (-1, (0, 1, 2, 3))):
            b.faces([on(u, v, off * side) for u, v in ring], [f], m[colour])

    def patch(u, v, colour, off=0.0):
        """The part `u` along and `v` down the cloth, split where the cloth bends."""
        cuts = [u[0], *(k / n for k in range(1, n) if u[0] < k / n < u[1]), u[1]]
        for u0, u1 in zip(cuts, cuts[1:], strict=False):
            piece([(u0, v[1]), (u1, v[1]), (u1, v[0]), (u0, v[0])], colour, off)

    if kind == "us":
        for j in range(13):  # the stripes, the upper seven beside the canton
            colour = "red" if j % 2 == 0 else "white"
            patch((0.4 if j < 7 else 0.0, 1.0), (j / 13, (j + 1) / 13), colour)
        patch((0.0, 0.4), (0.0, 7 / 13), "blue")
        for r in range(9):  # nine rows of six and five stars, each a white fleck
            for c in range(6 - r % 2):
                u, v = 0.022 + (c + 0.5 * (r % 2)) * 0.068, 0.034 + r * 0.056
                patch((u, u + 0.013), (v, v + 0.022), "white", 0.005)
        return
    patch((0.0, 1.0), (0.0, 1.0), CLOTH.get(kind, "white"))
    for u, v, colour in MARKS[kind]:
        patch(u, v, colour, 0.005)
    for r0, r1 in RINGS.get(kind, ()):  # white rings about the middle, in shares of the drop
        turn = [2 * math.pi * k / 28 for k in range(29)]
        rim = [
            [(0.5 + r / 1.7 * math.cos(a), 0.5 + r * math.sin(a)) for a in turn] for r in (r0, r1)
        ]
        for k in range(28):
            piece([rim[1][k], rim[1][k + 1], rim[0][k + 1], rim[0][k]], "white", 0.005)


def flagpole(name, at, angle, height=10.0, *, flags=("us",), colour=None, unverified=True):
    """A tapered flagpole, dark or in its own `colour`, with a ball on top and its `flags` one under
    the other, all blowing the way of `angle`: `us`, `nj` (New Jersey), `msu` (the university's
    white flag) or `seal` (its red one with the round seal)."""
    b, P, H = kit.Builder(_name(name, unverified)), kit.placer(at, angle), height
    pole = kit.mat("metal", "flagpole_bronze", kit.srgb("#3a322c"), rough=0.4, metal=0.5)
    if colour:
        pole = kit.mat("metal", f"flagpole_{colour[1:]}", kit.srgb(colour), rough=0.45)
    shaft = ((0.16, -0.05), (0.16, 0.05), (0.085, 0.12), (0.08, H * 0.4), (0.045, H - 0.1))
    _lathe(b, at, shaft, pole, sides=10)
    ball = (
        (0.03, H - 0.12),
        (0.07, H - 0.07),
        (0.075, H - 0.03),
        (0.04, H + 0.02),
        (0.0, H + 0.03),
    )
    _lathe(b, at, ball, kit.mat("metal", "flag_ball", kit.srgb("#b08d3c"), rough=0.3, metal=0.8))
    top, length = H - 0.25, max(1.2, 0.19 * H)
    for kind in flags:
        _flag(b, P, top, kind, length)
        top -= length / 1.7 + 0.25
    return b.finish(weld=0, recalc=False)


def _chair(b, P, blk):
    """A strap armchair of the metal `blk` at the local frame `P`, its sitter looking along +u."""
    side = ((0.22, 0.42), (0.2, 0.45), (-0.17, 0.44), (-0.22, 0.5), (-0.3, 0.86))
    for i in range(6):
        v0 = (i / 5 - 0.5) * 0.4
        v = [P(u, v0 + s * 0.025, w) for u, w in side for s in (-1, 1)]
        f = [(2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2) for k in range(len(side) - 1)]
        b.faces([*v, *v], f + [tuple(j + len(v) for j in q[::-1]) for q in f], blk)
    for v in (-0.25, 0.25):
        b.beam(P(0.22, v, -0.01), P(0.2, v, 0.66), 0.025, 0.025, blk)
        b.beam(P(-0.27, v, -0.01), P(-0.24, v, 0.5), 0.025, 0.025, blk)
        b.beam(P(-0.24, v, 0.48), P(-0.3, v, 0.87), 0.025, 0.025, blk)
        b.beam(P(0.21, v, 0.66), P(-0.26, v, 0.64), 0.035, 0.02, blk)
        b.beam(P(0.21, v, 0.42), P(-0.24, v, 0.42), 0.02, 0.025, blk)
    b.beam(P(-0.3, -0.25, 0.86), P(-0.3, 0.25, 0.86), 0.025, 0.03, blk)


def _umbrella(b, P, colour):
    """An open market umbrella, 2.4 m wide, on a black pole. Eight ribs carry the cloth: it domes
    from the crown to them, sinks a little between them, and its edge hangs in a shallow arc from
    tip to tip. Shape read off the university's photograph of the library's terrace (2019)."""
    # matt: on shining metal the lamps over the cloth drew white strokes under it at night
    blk = kit.mat("rubber", "umbrella_frame", kit.srgb("#1b1c1e"), rough=0.9)
    cloth = kit.mat("paint", "umbrella_" + colour.lstrip("#"), kit.srgb(colour), rough=0.9)

    def at(k, r, w):  # k: sixteenths of the turn, a rib at each even one
        a = math.tau * k / 16
        return P(r * math.cos(a), r * math.sin(a), w)

    _lathe(b, P(0, 0, 0), ((0.022, 0.7), (0.022, 2.58), (0.0, 2.64)), blk, sides=6)
    _lathe(b, P(0, 0, 0), ((0.022, 1.98), (0.05, 2.0), (0.022, 2.03)), blk, sides=6)
    n = 16
    for up in (1, -1):  # from above and from below, wound to look outward
        off = 0.005 * up
        rim = [at(k, *((1.2, 2.05) if k % 2 == 0 else (1.07, 2.105))) for k in range(n)]
        mid = [at(k, *((0.64, 2.4) if k % 2 == 0 else (0.6, 2.385))) for k in range(n)]
        v = [(x, y, z + off) for x, y, z in [*rim, *mid, P(0, 0, 2.56)]]
        f = []
        for k in range(n):
            j = (k + 1) % n
            f += [(k, j, n + j), (k, n + j, n + k)] if k % 2 else [(k, j, n + k), (j, n + j, n + k)]
            f.append((n + k, n + j, 2 * n))
        b.faces(v, [q[::up] for q in f], cloth)
    for k in range(0, n, 2):  # the struts from the slide on the pole to the ribs
        b.beam(at(k, 0.04, 2.0), at(k, 0.62, 2.385), 0.018, 0.018, blk)


def table_chairs(name, at, angle, chairs=4, *, umbrella=None, colour=None, unverified=True):
    """A round café table, 1.1 m wide, with `chairs` loose strap armchairs drawn up to it, black or
    in the `colour` of their paint. `umbrella`: the colour of an open umbrella's cloth."""
    b, blk = kit.Builder(_name(name, unverified)), _m("black")
    if colour:
        rgb = kit.srgb(colour)
        blk = kit.mat("metal", "terrace_" + colour.lstrip("#"), rgb, rough=0.7)
    top = ((0.0, 0.7), (0.55, 0.7), (0.55, 0.74), (0.0, 0.74))
    _lathe(b, at, top, blk, sides=16, smooth=False)
    _lathe(b, at, ((0.05, -0.01), (0.04, 0.1), (0.035, 0.71)), blk, sides=8)
    P = kit.placer(at, angle)
    for k in range(4):
        a = math.radians(90 * k + 45)
        c, s = math.cos(a), math.sin(a)
        b.beam(P(0, 0, 0.14), P(0.36 * c, 0.36 * s, 0.015), 0.04, 0.03, blk)
    for k in range(chairs):
        a = angle + 360 / chairs * k + 9 * math.sin(2.1 * k + angle)  # nobody sets them straight
        r = 0.82 + 0.07 * math.sin(3.7 * k + angle)
        x, y = at[0] + r * math.cos(math.radians(a)), at[1] + r * math.sin(math.radians(a))
        _chair(b, kit.placer((x, y, at[2]), a + 180 + 8 * math.sin(5.3 * k)), blk)
    if umbrella:
        _umbrella(b, P, umbrella)
    return b.finish(weld=0, recalc=False)


def _bucket(b, at, angle, material):
    """A seat moulded in one piece, whose back is away from the table: the shell rises from a low
    lip at the front to a round back, 5 cm thick, on a square post."""
    n, rows = 16, []
    turn = [math.tau * i / n for i in range(n)]
    back = [(0.5 + 0.5 * math.cos(t)) ** 1.5 for t in turn]
    P = kit.placer(at, angle)
    for r, z, up, lean in (
        (0.1, 0.28, 0.0, 0.0),
        (0.2, 0.33, 0.0, 0.0),
        (0.245, 0.4, 0.06, 0.02),
        (0.255, 0.44, 0.32, 0.07),
        (0.215, 0.45, 0.32, 0.07),
        (0.19, 0.415, 0.05, 0.02),
        (0.1, 0.395, 0.0, 0.0),
    ):
        rows.append(
            [
                P((r + lean * h) * math.cos(t), (r + lean * h) * math.sin(t), z + up * h)
                for t, h in zip(turn, back, strict=True)
            ]
        )
    f = [
        (k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i)
        for k in range(len(rows) - 1)
        for i in range(n)
    ]
    f += [tuple(range(n))[::-1], tuple(range((len(rows) - 1) * n, len(rows) * n))]
    b.faces([p for row in rows for p in row], f, material, smooth=True)
    b.box(P(0, 0, 0.13), (0.15, 0.15, 0.32), material, angle=angle)


def game_table(name, at, angle, *, seats="slab", unverified=True):
    """A stone game table: a pale terrazzo top 0.9 m wide with cut corners and a chess board, on a
    pedestal, and four fixed grey-green concrete seats round it: `seats` is `slab` (a square seat
    with an open back) or `shell` (moulded in one piece). `angle` is the way one side looks."""
    b, P = kit.Builder(_name(name, unverified)), kit.placer(at, angle)
    stone = kit.mat("concrete", "game_table_terrazzo", kit.srgb("#cbc6ba"), rough=0.5)
    seat = kit.mat("concrete", "game_table_seat", kit.srgb("#8d968a"), rough=0.85)
    dark = kit.mat("paint", "game_table_board", kit.srgb("#3d3f3e"), rough=0.5)
    r, c, n = 0.45, 0.07, 8
    rim = [(r, -r + c), (r, r - c), (r - c, r), (c - r, r)]
    rim += [(-u, -v) for u, v in rim]
    around = [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
    v = [P(u, w, z) for z in (0.65, 0.73) for u, w in rim]
    b.faces(v, [*around, tuple(range(n, 2 * n)), tuple(range(n))[::-1]], stone)
    _lathe(b, at, ((0.24, -0.02), (0.22, 0.06), (0.13, 0.14), (0.13, 0.56), (0.24, 0.65)), stone)
    s = 0.055  # a field of the board
    for i in range(8):
        for j in range(i % 2, 8, 2):
            u, w = (i - 4) * s, (j - 4) * s
            quad = [P(u, w, 0.733), P(u + s, w, 0.733), P(u + s, w + s, 0.733), P(u, w + s, 0.733)]
            b.faces(quad, [(0, 1, 2, 3)], dark)
    for k in range(4):
        a = math.radians(angle + 90 * k)
        Q = kit.placer(
            (at[0] + 0.85 * math.cos(a), at[1] + 0.85 * math.sin(a), at[2]), angle + 90 * k
        )
        if seats == "shell":
            _bucket(b, Q(0, 0, 0), angle + 90 * k, seat)
            continue
        _lathe(b, Q(0, 0, 0), ((0.16, -0.02), (0.11, 0.08), (0.11, 0.3), (0.2, 0.4)), seat, sides=8)
        b.box(Q(0, 0, 0.42), (0.42, 0.42, 0.06), seat, angle=angle + 90 * k)
        for side in (-0.18, 0.18):  # the back stands away from the table, open in its middle
            b.beam(Q(0.19, side, 0.42), Q(0.25, side, 0.72), 0.06, 0.06, seat)
        b.beam(Q(0.25, -0.21, 0.72), Q(0.25, 0.21, 0.72), 0.06, 0.09, seat)
    return b.finish(weld=0, recalc=False)


# point kind of a plan -> its builder and the plan fields it takes
KINDS = {
    "post_lamp": (post_lamp, ("height", "banner", "footing")),
    "bollard": (bollard, ("height",)),
    "strap_bench": (strap_bench, ("length",)),
    "directory": (directory, ("height", "width")),
    "blue_light": (blue_light, ("height",)),
    "flagpole": (flagpole, ("height", "flags", "colour")),
    "table_chairs": (table_chairs, ("chairs", "umbrella", "colour")),
    "game_table": (game_table, ("seats",)),
    "string_lights": (string_lights, ("height", "sag", "step", "posts")),
}


def make(p, name, at, angle, ground):
    """The object of the plan point `p`; `ground(x, y)` is the terrain's height."""
    build, fields = KINDS[p["kind"]]
    opt = {k: p[k] for k in fields if k in p}
    opt["unverified"] = bool(p.get("unverified"))
    if p["kind"] == "string_lights":
        return build(name, p["poles"], p["wires"], ground, **opt)
    return build(name, at, angle, **opt)
