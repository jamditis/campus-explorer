"""The wrought iron of the old hall's gable: the balcony before the arched windows and the grilles
of the two small windows. Pure; `line` has its origin at the middle of each, x runs to the right.
"""

import math

from facade import blocks, lowroof
from facade.masonry import block
from facade.patchwork import around
from kassertheater.letters import plate
from russhall import carving
from russhall.carving import ribbon, scroll

from . import reliefs


def _open(line, at, ring, thin, out):
    """A flat bar bent to the closed `ring` round the point `at`, `out` from the wall."""
    (x, z), (m, n) = at, ((min(v) + max(v)) / 2 for v in zip(*ring, strict=True))
    inner = [(a + thin * (m - a), b + thin * (n - b)) for a, b in ring]
    left, low = min(a for a, _ in ring), 0.0
    return plate(line, x + left, (z + low, z + low + 1.0), around(ring, [inner]), out)


def _diamond(half, tall):
    """A star with four points and hollow sides."""
    h = 0.3
    return [(0, -tall), (h * half, -h * tall), (half, 0), (h * half, h * tall), (0, tall),
            (-h * half, h * tall), (-half, 0), (-h * half, -h * tall)]  # fmt: skip


def _bars(line, spots, z, star, radius):
    """Upright bars at the places `spots` (x, out), every second one with a star in it."""
    rods, iron = [], []
    (z0, z1), (at, half, tall) = z, star
    for k, (x, o) in enumerate(spots):
        p = line.at(x, -o)
        ends = [(z0, z1)] if k % 2 else [(z0, at - tall + 0.006), (at + tall - 0.006, z1)]
        rods += [("iron_worn", radius, (*p, low), (*p, high)) for low, high in ends]
        if k % 2 == 0:
            iron += _open(line, (x, at), _diamond(half, tall), 0.3, (o - 0.006, o + 0.006))
    return iron, rods


def balcony(b, line):
    """The floor of flat bars on two braces, and the weathered railing with stars in every second
    bar: (the floor, the railing, its rods)."""
    half, out, (z0, z1), top = b["half"], b["out"], b["floor"], b["rail"]
    way = [line.at(x, -o) for x, o in ((-half, -0.03), (-half, out), (half, out), (half, -0.03))]
    iron = blocks.strip(way, [(-0.04, z0), (0.02, z0), (0.02, z1), (-0.04, z1)])
    n = b["slats"]
    step = 2 * (half - 0.04) / n
    for k in range(n):
        x = -half + 0.04 + (k + 0.5) * step
        depth, height = (-out + 0.03, 0.03), (z0 + 0.03, z1 - 0.012)
        iron += block(line, (x - 0.3 * step, x + 0.3 * step), depth, height)
    e, front = b["inset"], out - b["inset"]
    way = [
        line.at(x, -o)
        for x, o in ((e - half, -0.03), (e - half, front), (half - e, front), (half - e, -0.03))
    ]
    worn = blocks.strip(way, [(-0.02, top - 0.022), (0.02, top - 0.022), (0.02, top), (-0.02, top)])
    n, long = b["bars"] - 1, 2 * (half - e)
    spots = [(-half + e + long * k / n, front) for k in range(n + 1)]
    more, rods = _bars(line, spots, (z1 - 0.01, top - 0.01), b["star"], 0.009)
    worn += more
    n = b["side_bars"]
    for x in (e - half, half - e):
        rods += [
            (
                "iron_worn",
                0.009,
                (*line.at(x, -front * k / n), z1 - 0.01),
                (*line.at(x, -front * k / n), top - 0.01),
            )
            for k in range(1, n)
        ]
    for x, o in spots:
        for z in b["collars"]:
            worn += block(line, (x - 0.015, x + 0.015), (-o - 0.015, -o + 0.015), (z, z + 0.022))
    for x in (-b["brace"]["x"], b["brace"]["x"]):
        iron += _curved(line, x, b["brace"]["way"])
    return iron, worn, rods


def _curved(line, x, way):
    """A round bar in the plane square to the wall, through points (out, z)."""
    points = [(*line.at(x, -o), z) for o, z in way]
    return [face for faces in lowroof.pipe(points, 0.016, 6) for face in faces]


def _heart(e):
    """One of the two hollow hearts, point to point, in a bar's middle; `e` turns it over."""
    side = [(0.0, 0.075), (0.024, 0.05), (0.047, 0.03), (0.047, 0.012), (0.03, 0.0), (0.0, 0.002)]
    ring = [*side, *((-x, z) for x, z in reversed(side[1:-1]))]
    return [(x, z * e) for x, z in (ring[::-1] if e > 0 else ring)]


def grille(g, line):
    """The grille before a small window: a frame on studs with seven bars and four rails, stars and
    hollow hearts, and scrolls with three spear heads on top."""
    out, half, (z0, z1), rods, iron = g["out"], g["half"], g["z"], [], []
    depth = -out - 0.012, -out + 0.012
    for x in (-half, half):
        iron += block(line, (x - 0.014, x + 0.014), depth, (z0, z1 + 0.01))
        for z in g["studs"]:
            a = sorted((x, x + math.copysign(0.05, x)))
            iron += block(line, a, (-out + 0.004, 0.03), (z - 0.016, z + 0.016))
    for low, high in ((z0, z0 + 0.024), (z1 - 0.028, z1)):
        iron += block(line, (0.01 - half, half - 0.01), (-out - 0.018, -out + 0.018), (low, high))
    for z in g["rails"]:
        rods.append(("iron_worn", 0.009, (*line.at(-half, -out), z), (*line.at(half, -out), z)))
    n, thick = g["bars"], (out - 0.006, out + 0.006)
    for k in range(n):
        x = (k - (n - 1) / 2) * g["pitch"]
        p, gaps = line.at(x, -out), g["stars"] if k % 2 else [g["hearts"]]
        long = 0.028 if k % 2 else 0.074
        cuts = [z0 + 0.01, *(v for z in gaps for v in (z - long, z + long)), z1 - 0.01]
        rods += [
            ("iron_worn", 0.0095, (*p, a), (*p, b))
            for a, b in zip(cuts[::2], cuts[1::2], strict=True)
        ]
        iron += block(
            line, (x - 0.018, x + 0.018), (-out - 0.016, -out + 0.016), (z0 + 0.02, z0 + 0.08)
        )
        for z in gaps:
            rings = [_diamond(0.045, 0.035)] if k % 2 else [_heart(1), _heart(-1)]
            for ring in rings:
                iron += _open(line, (x, z), ring, 0.28, thick)
    sheet = carving.on(line, out - 0.006)
    iron += carving.laid(_crest(g["crest"]), sheet)
    return iron, rods


def _crest(c):
    """The scrolls and spear heads on a grille."""
    x, z, top, high = c["reach"], c["foot"], c["top"], 0.012
    way = [(x, z), (0.84 * x, z + 0.04), (0.69 * x, z + 0.085), (0.55 * x, z + 0.135),
           (0.38 * x, z + 0.166), (0.22 * x, z + 0.17), (0.08 * x, z + 0.142),
           (0.0, z + 0.115)]  # fmt: skip
    half = [
        ribbon(way, 0.014, high),
        scroll((0.075, z + 0.1), 0.04, 170, -1.2, 0.012, high),
        scroll((0.05, z + 0.045), 0.025, 170, 1.0, 0.011, high),
        scroll((0.178, z + 0.117), 0.022, 270, 0.8, 0.011, high),
        scroll((0.3, z + 0.02), 0.02, 90, 0.8, 0.011, high),
        *_spear(c["side"], z, z + 0.14),
    ]
    shapes = [*reliefs.both(half), *_spear(0.0, z, top)]
    return [_leaned(shape, k) for k, shape in enumerate(shapes)]


def _leaned(shape, k):
    """The shape tilted a little in a way of its own, so that the backs of two that cross do not
    lie in one plane."""
    x, z = (sum(p[i] for r in shape for p in r) / sum(map(len, shape)) for i in (0, 1))
    turn = 2.4 * k
    a, b = 0.055 * math.cos(turn), 0.055 * math.sin(turn)
    return [[(p, q, h + a * (p - x) + b * (q - z)) for p, q, h in ring] for ring in shape]


def _spear(x, z, top):
    """A spear head with a petal to each side on a stem."""
    head = [(0, 0.0), (0.022, 0.045), (0, 0.08), (-0.022, 0.045)]
    cross = [(0, -0.036), (0.034, -0.022), (0.042, 0.014), (0.014, -0.004),
             (-0.014, -0.004), (-0.042, 0.014), (-0.034, -0.022)]  # fmt: skip
    parts = [reliefs.tablet([(x + a, top - 0.08 + b) for a, b in r], 0.028) for r in (head, cross)]
    return [ribbon([(x, z - 0.01), (x, top - 0.05)], 0.018, 0.012), *parts]
