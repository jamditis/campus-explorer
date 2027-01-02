"""What is fixed to a room's ceiling and walls: lay-in tiles in their grid with light panels, air
vents, sprinklers, loudspeakers and smoke detectors, a light switch and a wall socket. Pieces for
`fitout.py` in the frame of a set (`f`: s to the right, d ahead, z up), round ones from
`rounded.py`.

The sizes are those that are common in the United States: a module of 2 feet, a tee with a face of
15/16 inch, a wall plate of 2.75 by 4.5 inches. `tiles` is a floor. Pure, tested."""

import math

import rounded

MODULE, TEE = 0.6096, 0.024  # metres
WHITE, SHADE, STEEL = "#f1f0ec", "#5d5e5f", "#b9bcbf"
TRIM = ("ceiling_trim", "paint", WHITE)
TEES = ("ceiling_tees", "paint", "#d9d8d3")
DROP = 0.004  # a tee's face under the tiles: so flat that its sides do not flicker from afar
LENS, RIB = ("light", "paint", "#f6f7fb"), "#8d9092"
LINE = 0.1  # the width of a line of light
SPEAKER = ("speaker", "paint", "#e4e3de")
PLATE = ("wall_plate", "plastic", "#f4f3ee")


def modules(size):
    """How many whole modules a ceiling of `size` has, with cut tiles of a fair width at the
    walls."""
    n = int(size / MODULE)
    return n if size - n * MODULE >= MODULE / 2 or n < 2 else n - 1


def _under(f, s0, s1, d0, d1, z0, z1, part, kind, colour):
    """A flat part under the ceiling: only its face that looks down, as its sides are a few
    millimetres high and nobody sees its top."""
    box = f.box(s0, s1, d0, d1, z0, z1, part, kind, colour)
    down = [(x, y, box[4]) for x, y in box[3]]
    (ax, ay, _), (bx, by, _), (cx, cy, _) = down[:3]
    turns_left = (bx - ax) * (cy - by) - (by - ay) * (cx - bx) > 0
    return (*box, (down, [], [(3, 2, 1, 0) if turns_left else (0, 1, 2, 3)]))


def _supply(f, s, d, h):
    """A square air vent: a flat white plate that hangs a little under a dark opening."""
    hole, plate = MODULE / 2 - 0.035, MODULE / 2 - 0.095
    return [
        _under(
            f, s - hole, s + hole, d - hole, d + hole, h - 0.003, h, "vent_dark", "paint", SHADE
        ),
        rounded.slab(f, s - plate, s + plate, d - plate, d + plate, h - 0.02, h - 0.006, *TRIM),
    ]


def _return(f, s, d, h):
    """A square grille: white bars before a dark opening."""
    half, n = MODULE / 2 - 0.05, 12
    out = [
        _under(f, s - half, s + half, d - half, d + half, h - 0.004, h, "vent_dark", "paint", SHADE)
    ]
    step = 2 * half / n
    for i in range(n + 1):
        x = s - half + i * step
        out.append(_under(f, x - 0.008, x + 0.008, d - half, d + half, h - 0.009, h, *TRIM))
    return out


def _sprinkler(f, s, d, h):
    """A head that hangs from its round plate."""
    profile = [(0.0, 0.036), (-0.006, 0.034), (-0.009, 0.014), (-0.03, 0.008), (-0.044, 0.005)]
    profile += [(-0.045, 0.016), (-0.048, 0.016)]
    return [rounded.turned(f, (s, d, h), profile, "sprinkler", "metal", STEEL, n=10)]


def _speaker(f, s, d, h):
    """A flat round loudspeaker."""
    profile = [(0.0, 0.125), (-0.006, 0.122), (-0.008, 0.112)]
    return [rounded.turned(f, (s, d, h), profile, *SPEAKER, n=16)]


def _downlight(f, s, d, h):
    """A round lamp let into a tile: its lens in a white ring."""
    ring = [(0.0, 0.11), (-0.008, 0.105), (-0.01, 0.085)]
    out = [rounded.turned(f, (s, d, h), ring, *TRIM, n=14)]
    lens = [(-0.01, 0.083), (-0.012, 0.08)]
    return [*out, rounded.turned(f, (s, d, h), lens, *LENS, n=14)]


def _detector(f, s, d, h):
    """A smoke detector: a round box on its plate."""
    profile = [(0.0, 0.06), (-0.012, 0.06), (-0.016, 0.05), (-0.04, 0.046), (-0.048, 0.03)]
    return [rounded.turned(f, (s, d, h), profile, *TRIM, n=12)]


def _troffer(f, s, d, h):
    """A light panel that fills a tile of 2 by 4 feet: three bands with two dark lines."""
    half, long = MODULE / 2 - TEE / 2 - 0.008, MODULE - TEE / 2 - 0.008
    out = [_under(f, s - half, s + half, d - long, d + long, h - DROP, h, *LENS)]
    for x in (s - 0.085, s + 0.085):
        z = h - DROP
        out.append(
            _under(f, x - 0.007, x + 0.007, d - long, d + long, z - 0.002, z, "rib", "paint", RIB)
        )
    return out


def _spread(size, count):
    """`count` whole places in a row of `size`, as evenly as they go and alike from both ends."""
    if count > 1 and count % 2 == 1 and size % 2 == 0:  # no middle for the odd one
        count += 1 if size // (count + 1) >= 3 else -1
    half = [int((k + 0.5) * size / count) for k in range(count // 2)]
    return half + [(size - 1) // 2] * (count % 2) + [size - 1 - i for i in reversed(half)]


def _between(places, size):
    """The places in the middle between each two, or beside the only one."""
    pairs = [(a + b) // 2 for a, b in zip(places, places[1:], strict=False)]
    return pairs or [i for i in (places[0] + 1, places[0] - 1) if 0 <= i < size]


def layout(w, deep):
    """Where a ceiling of `w` by `deep` has its parts when no photograph says so: light panels of a
    whole tile about 2.4 m apart across and 3 m along; vents and loudspeakers by turns between two
    panels of a row; sprinklers, and now and then a grille or a smoke detector, between the rows."""
    n, rows = modules(w), max(modules(deep) // 2, 1)
    across = _spread(n, max(1, round(w / 2.6)))
    along = _spread(rows, max(1, min(round(deep / 3.0), (rows + 1) // 2)))
    out = {"troffers": [[i, 2 * r] for r in along for i in across]}
    aisles = _between(across, n)[: max(1, len(across) - 1)]
    for lines, turns, shift in (
        (along, ("supply", "speakers"), {"speakers": 0.5}),
        (
            _between(along, rows),
            ("sprinklers", "returns", "sprinklers", "detectors"),
            {"sprinklers": 0.5, "detectors": 0.5},
        ),
    ):
        for a, r in enumerate(lines):
            for b, i in enumerate(aisles):
                name = turns[(a + b) % len(turns)]
                out.setdefault(name, []).append([i, 2 * r + shift.get(name, 0)])
    return out


ROUND = {
    "downlights": _downlight,
    "sprinklers": _sprinkler,
    "speakers": _speaker,
    "detectors": _detector,
}
PARTS = ("lights", "troffers", "supply", "returns", "lines", *ROUND)


def ceiling(f, e):
    """The ceiling of a room of `width` by `depth` round `at`, `height` over the floor: tiles of 2
    by 4 feet, their length along `face`. `lights` (2 by 2 feet), `troffers` (2 by 4, named by their
    near half), `supply`, `returns`, `sprinklers`, `speakers`, `detectors` and `downlights` are
    places [i, j] in modules, from the left and from the near end; the round ones may have halves,
    and hang in the middle of a module at a whole number. `lines` are the joints, counted from the
    left, that are a line of light from wall to wall. With `bond` each second row of tiles is moved
    by half a tile.
    A ceiling that names none of these gets those of `layout`."""
    w, deep, h = e.get("width", 3.0), e.get("depth", 3.0), e.get("height", 2.9)
    if not any(name in e for name in PARTS):
        e = {**e, **layout(w, deep)}
    n, m, t = modules(w), modules(deep), TEE / 2
    at_s = lambda i: (i - n / 2) * MODULE  # noqa: E731
    at_d = lambda j: (j - m / 2) * MODULE  # noqa: E731
    low, out = h - DROP, []
    for i in range(n + 1):
        if i in e.get("lines", []):
            half = deep / 2 - MODULE
            for side in (-1, 1):  # a narrow frame on both sides of the lens
                a, b = sorted((at_s(i) + side * LINE / 2, at_s(i) + side * (LINE / 2 + 0.01)))
                out.append(_under(f, a, b, -half, half, low, h, *TEES))
            at = (at_s(i) - LINE / 2, at_s(i) + LINE / 2)
            out.append(_under(f, *at, -half, half, low, h, *LENS))
            for d0, d1 in ((-deep / 2, -half), (half, deep / 2)):
                out.append(_under(f, at_s(i) - t, at_s(i) + t, d0, d1, low, h, *TEES))
        else:
            out.append(_under(f, at_s(i) - t, at_s(i) + t, -deep / 2, deep / 2, low, h, *TEES))
    rows = sorted({*range(0, m + 1, 2), m})
    if e.get("bond"):
        edges = [-w / 2, *(at_s(i) for i in range(n + 1)), w / 2]
        lit = {at_s(i) for i in e.get("lines", [])}
        for k, (a, b) in enumerate(zip(edges, edges[1:], strict=False)):
            a, b = a + (LINE / 2 if a in lit else t), b - (LINE / 2 if b in lit else t)
            out += [
                _under(f, a, b, at_d(j) - t, at_d(j) + t, low, h, *TEES)
                for j in range(k % 2, m + 1, 2)
            ]
    else:
        out += [_under(f, -w / 2, w / 2, at_d(j) - t, at_d(j) + t, low, h, *TEES) for j in rows]
    for s in (-w / 2, w / 2 - TEE):  # the angle along the walls
        out.append(_under(f, s, s + TEE, -deep / 2, deep / 2, low, h, *TEES))
    for d in (-deep / 2, deep / 2 - TEE):
        out.append(_under(f, -w / 2, w / 2, d, d + TEE, low, h, *TEES))
    half, cut = MODULE / 2 - t - 0.008, set()
    for name, made in (("lights", None), ("supply", _supply), ("returns", _return)):
        for i, j in e.get(name, []):
            s, d = at_s(i + 0.5), at_d(j + 0.5)
            cut |= {(i, k) for k in (j, j + 1) if k not in rows}
            if made:
                out += made(f, s, d, h)
            else:
                out.append(_under(f, s - half, s + half, d - half, d + half, low, h, *LENS))
    for i, j in sorted(cut):  # a tile that gives half its length to one of them
        out.append(_under(f, at_s(i), at_s(i + 1), at_d(j) - t, at_d(j) + t, low, h, *TEES))
    for i, j in e.get("troffers", []):
        out += _troffer(f, at_s(i + 0.5), at_d(j + 1), h)
    for name, made in ROUND.items():
        for i, j in e.get(name, []):
            out += made(f, at_s(i + 0.5), at_d(j + 0.5), h)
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


TILE, JOINT = (0.45, 0.3), 0.004  # a dark floor tile, after the photograph of the way in


def tiles(f, e):
    """A floor of dark tiles in straight rows over the plan's rectangle `ring`, or `width` by
    `depth` round `at`: `tile` is a tile's length along the ring's first side and its width,
    `colour` and `joint` are their colours. Only the faces that look up: the floor is a centimetre
    thick, as a `rug` is."""
    w, deep = e.get("width", 1.8) / 2, e.get("depth", 1.8) / 2
    ring = e.get("ring") or f.box(-w, w, -deep, deep, 0.0, 0.01, "", "", "")[3]
    (ax, ay), (bx, by), (cx, cy) = (p[:2] for p in ring[:3])
    size = math.dist(ring[0], ring[1]), math.dist(ring[1], ring[2])
    ux, uy, vx, vy = bx - ax, by - ay, cx - bx, cy - by
    z = f.z + 0.01

    def flat(s0, s1, d0, d1, top, part, colour):
        """A flat part between shares of the two sides."""
        own = [
            (ax + s * ux + d * vx, ay + s * uy + d * vy)
            for s, d in ((s0, d0), (s1, d0), (s1, d1), (s0, d1))
        ]
        up = [(x, y, top) for x, y in own]
        order = (0, 1, 2, 3) if ux * vy - uy * vx > 0 else (3, 2, 1, 0)
        return (part, "paint", colour, own, f.z, top, (up, [], [order]))

    out = [flat(0, 1, 0, 1, z, "floor_tiles", e.get("colour", "#3f3d3a"))]
    joint = ("floor_joints", e.get("joint", "#8d8a84"))
    for axis, (long, step) in enumerate(zip(size, e.get("tile", TILE), strict=True)):
        half = JOINT / 2 / long
        for i in range(1, math.ceil(long / step - 1e-6)):
            s = i * step / long
            ends = (s - half, s + half, 0, 1) if axis == 0 else (0, 1, s - half, s + half)
            out.append(flat(*ends, z + 0.002, *joint))
    return out


KINDS = {"ceiling": ceiling, "switch": switch, "socket": socket, "tiles": tiles}
