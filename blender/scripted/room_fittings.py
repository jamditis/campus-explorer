"""What is fixed to a room's ceiling and walls: lay-in tiles in their grid with light panels, air
vents and sprinklers, a light switch and a wall socket. Pieces for `fitout.py` in
the frame of a set (`f`: s to the right, d ahead, z up), round ones from `rounded.py`.

The sizes are those that are common in the United States: a module of 2 feet, a tee with a face of
15/16 inch, a wall plate of 2.75 by 4.5 inches. Pure, tested."""

import rounded

MODULE, TEE = 0.6096, 0.024  # metres
WHITE, SHADE, STEEL = "#f1f0ec", "#5d5e5f", "#b9bcbf"
TRIM = ("ceiling_trim", "paint", WHITE)
TEES = ("ceiling_tees", "paint", "#d9d8d3")
DROP = 0.004  # a tee's face under the tiles: so flat that its sides do not flicker from afar
PLATE = ("wall_plate", "plastic", "#f4f3ee")


def modules(size):
    """How many whole modules a ceiling of `size` has, with cut tiles of a fair width at the
    walls."""
    n = int(size / MODULE)
    return n if size - n * MODULE >= MODULE / 2 or n < 2 else n - 1


def _supply(f, s, d, h):
    """A square air vent: white steps that go down to its middle, a dark gap round each."""
    out = []
    for i, half in enumerate((0.2, 0.135, 0.07)):
        z, gap = h - 0.006 - 0.02 * i, half + 0.022
        out.append(f.box(s - gap, s + gap, d - gap, d + gap, z, h, "vent_dark", "paint", SHADE))
        foot, lip = half - 0.025, z - 0.012
        ring = [
            (a * r, b * r) for r in (half, foot) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))
        ]
        loops = [
            [(s + x, d + y, z) for x, y in ring[:4]],
            [(s + x, d + y, z - 0.004) for x, y in ring[:4]],
            [(s + x, d + y, lip) for x, y in ring[4:]],
        ]
        out.append(rounded.loft(f, loops, *TRIM, smooth=False))
    return out


def _return(f, s, d, h):
    """A square grille: white bars before a dark opening."""
    half, n = MODULE / 2 - 0.05, 12
    out = [f.box(s - half, s + half, d - half, d + half, h - 0.004, h, "vent_dark", "paint", SHADE)]
    step = 2 * half / n
    for i in range(n + 1):
        x = s - half + i * step
        out.append(f.box(x - 0.008, x + 0.008, d - half, d + half, h - 0.009, h, *TRIM))
    return out


def _sprinkler(f, s, d, h):
    """A head that hangs from its round plate."""
    profile = [(0.0, 0.036), (-0.006, 0.034), (-0.009, 0.014), (-0.03, 0.008), (-0.044, 0.005)]
    profile += [(-0.045, 0.016), (-0.048, 0.016)]
    return [rounded.turned(f, (s, d, h), profile, "sprinkler", "metal", STEEL, n=10)]


def ceiling(f, e):
    """The ceiling of a room of `width` by `depth` round `at`, `height` over the floor: tiles of 2
    by 4 feet, their length along `face`. `lights`, `supply`, `returns` and `sprinklers` are places
    [i, j] in modules, from the left and from the near end; a sprinkler may have halves, and hangs
    in the middle of a module at a whole number."""
    w, deep, h = e.get("width", 3.0), e.get("depth", 3.0), e.get("height", 2.9)
    n, m, t = modules(w), modules(deep), TEE / 2
    at_s = lambda i: (i - n / 2) * MODULE  # noqa: E731
    at_d = lambda j: (j - m / 2) * MODULE  # noqa: E731
    low = h - DROP
    out = [
        f.box(at_s(i) - t, at_s(i) + t, -deep / 2, deep / 2, low, h, *TEES) for i in range(n + 1)
    ]
    rows = sorted({*range(0, m + 1, 2), m})
    out += [f.box(-w / 2, w / 2, at_d(j) - t, at_d(j) + t, low, h, *TEES) for j in rows]
    for s in (-w / 2, w / 2 - TEE):  # the angle along the walls
        out.append(f.box(s, s + TEE, -deep / 2, deep / 2, low, h, *TEES))
    for d in (-deep / 2, deep / 2 - TEE):
        out.append(f.box(-w / 2, w / 2, d, d + TEE, low, h, *TEES))
    half, cut = MODULE / 2 - t - 0.008, set()
    for name, made in (("lights", None), ("supply", _supply), ("returns", _return)):
        for i, j in e.get(name, []):
            s, d = at_s(i + 0.5), at_d(j + 0.5)
            cut |= {(i, k) for k in (j, j + 1) if k not in rows}
            if made:
                out += made(f, s, d, h)
            else:
                lens = (s - half, s + half, d - half, d + half, low, h)
                out.append(f.box(*lens, "light", "paint", "#f6f7fb"))
    for i, j in sorted(cut):  # a tile that gives half its length to one of them
        out.append(f.box(at_s(i), at_s(i + 1), at_d(j) - t, at_d(j) + t, low, h, *TEES))
    for i, j in e.get("sprinklers", []):
        out += _sprinkler(f, at_s(i + 0.5), at_d(j + 0.5), h)
    return out


def switch(f, e):
    """A light switch on the wall behind `at`, its middle `base` over the floor."""
    z = e.get("base", 1.2)
    return [
        rounded.board(f, -0.035, 0.035, 0.0, 0.006, z - 0.057, z + 0.057, *PLATE, r=0.004),
        f.box(-0.018, 0.018, 0.0, 0.0075, z - 0.035, z + 0.035, "plate_gap", "paint", SHADE),
        rounded.loft(  # the half that is pressed in and the half that stands out
            f,
            [
                [(s, 0.004, z - 0.033), (s, 0.0135, z - 0.033), (s, 0.0095, z + 0.033)]
                + [(s, 0.004, z + 0.033)]
                for s in (-0.0165, 0.0165)
            ],
            *PLATE,
            smooth=False,
        ),
    ]


def socket(f, e):
    """A double wall socket on the wall behind `at`, its middle `base` over the floor."""
    z = e.get("base", 0.46)
    out = [rounded.board(f, -0.035, 0.035, 0.0, 0.006, z - 0.057, z + 0.057, *PLATE, r=0.004)]
    for c in (z - 0.0195, z + 0.0195):
        out.append(rounded.board(f, -0.017, 0.017, 0.0, 0.009, c - 0.0145, c + 0.0145, *PLATE))
        for s, high in ((-0.0063, 0.009), (0.0063, 0.007)):
            slit = (
                s - 0.0015,
                s + 0.0015,
                0.004,
                0.0105,
                c + 0.003 - high / 2,
                c + 0.003 + high / 2,
            )
            out.append(f.box(*slit, "plate_gap", "paint", SHADE))
        out.append(
            f.box(
                -0.0025, 0.0025, 0.004, 0.0105, c - 0.0105, c - 0.0055, "plate_gap", "paint", SHADE
            )
        )
    return out


KINDS = {"ceiling": ceiling, "switch": switch, "socket": socket}
