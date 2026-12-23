"""The theatre's hall: its walls, the tiled gable roof between the fly tower and the front wall, the
eaves with fascia, gutter and curved brackets, the metal valley beside the tower. Pure: a part is a
list of (material key, faces); a face is a ring of (s, u, z) that looks out.
"""

from facade import blocks, lowroof
from facade.lines import Line

from . import tower

# the shape of a bracket: from the wall to the soffit, as parts of its reach and its height
ARM = [
    (0.0, 0.0), (0.06, 0.01), (0.14, 0.045), (0.21, 0.095), (0.28, 0.155), (0.36, 0.24),
    (0.43, 0.35), (0.51, 0.47), (0.58, 0.61), (0.66, 0.72), (0.73, 0.82), (0.81, 0.89),
    (0.88, 0.94), (1.0, 0.96),
]  # fmt: skip


def arm(line, a, reach, foot, top, wide=0.1):
    """A flat curved arm from the wall at the height `foot` out to the soffit at `top`."""
    high = top - foot
    under = [(x * reach, foot + y * high) for x, y in ARM]
    ring = [(-0.02, foot), *under[1:], (reach, top + 0.02), (0.55 * reach, top + 0.02)]
    ring += [(0.58 * reach, top - 0.06 * high), (-0.02, foot + 0.38 * high)]
    return tower.bar(line, a - wide / 2, a + wide / 2, ring)


def slope(h, u):
    """The height of the tiles at u."""
    r = h["roof"]
    return min(a + b * u for a, b in (r["south"], r["north"]))


def ridge(h):
    (a, b), (c, d) = h["roof"]["south"], h["roof"]["north"]
    return (c - a) / (b - d)


def walls(h):
    """The hall itself, up into the roof."""
    w = h["walls"]
    return [("wall", blocks.box(w["s"], w["u"], w["z"]))]


def roof(h):
    """The roof as one solid from the soffits to the tiles, with a row of tile ends on both eaves,
    cap tiles on the ridge and along the verges."""
    r, top = h["roof"], ridge(h)
    (w, e), (south, north), (low, high) = r["ends"], r["eaves"], r["soffit"]
    inside = h["walls"]["u"][0] + 1.0  # where the soffit changes its level, unseen in the walls

    def on(s, u):
        return (s, u, slope(h, u))

    valley = [on(*p) for p in h["valley"]]
    tiles = [
        [on(w, south), on(e, south), *valley[::-1], on(e, top), on(w, top)],
        [on(w, top), on(e, top), on(e, north), on(w, north)],
    ]
    section = [(south, low), (inside, low), (inside, high), (north, high)]
    ends = [
        [(s, *p) for p in section]
        + [on(s, north), on(s, top), *(valley[:1] + valley[3:] if s == e else []), on(s, south)]
        for s in (w, e)
    ]
    under = [
        [(w, *q), (e, *q), (e, *p), (w, *p)] for p, q in zip(section, section[1:], strict=False)
    ]
    sides = [
        [(w, south, low), (e, south, low), on(e, south), on(w, south)],
        [(e, north, high), (w, north, high), on(w, north), on(e, north)],
    ]
    t, round_, shut, dark = r["tile"], [], [], []
    pieces = []
    for u, way, (_, fall) in ((south, -1, r["south"]), (north, 1, r["north"])):
        n = round((e - w) / t["pitch"])
        edge = u + way * t["reach"]
        at = [(w + (k + 0.5) * (e - w) / n, edge, slope(h, edge) - t["low"]) for k in range(n)]
        pieces += lowroof.row(at, [(0, way)] * n, abs(fall), 0.42, t["radius"])
    c = r["ridge"]
    caps = [[(s, top, slope(h, top)) for s in c["s"]]]
    for v in h["verges"]:
        us = v["u"] if v["u"][0] < top - 1 else v["u"][::-1]
        s = v["s"] + (0.06 if v["s"] < 40 else -0.06)
        caps.append([(s, u, slope(h, u) + v["caps"]) for u in us])
    for k, line in enumerate(caps):
        radius, tall = (c["radius"], c["high"]) if k == 0 else (0.1, 0.09)
        pieces += lowroof.ridge(line, c["length"], radius, tall)
    for a, b, mouth in pieces:
        round_, shut, dark = round_ + a, shut + b, [*dark, mouth]
    return [
        ("tile", tiles), ("zinc", [valley]), ("wall", [ends[0][::-1], ends[1]]),
        ("maroon", [*under, *sides]), ("round tile", round_), ("tile", shut),
        ("shade", dark),
    ]  # fmt: skip


def eaves(h):
    """What hangs on the roof's edges: a gutter over each fascia, the bigger one on the north, the
    boards at the verges, the brackets, and the flashing at the south wall's foot."""
    south, north = h["roof"]["eaves"]
    low, high = h["roof"]["soffit"]
    (u0, u1), out = h["walls"]["u"], {"maroon": [], "gutter": [], "sill": []}

    def band(what, u, ends, p, back=0.05, slim=0.0):
        way = ends if u < 30 else ends[::-1]
        (z0, z1), o = p["z"], p["out"]
        face = [(o - slim, z0), (o - 0.02, z1 - 0.04), (o, z1 - 0.02)] if slim else [(o, z0)]
        ring = [(-back, z0), *face, (o, z1), (-back, z1)]
        out[what] += blocks.strip([(s, u) for s in way], ring)

    a, b = h["south_eave"], h["north_eave"]
    band("gutter", south, a["s"], a["gutter"], slim=0.04)
    band("maroon", south, a["s"], a["fascia"])
    band("gutter", north, b["s"], b["gutter"], slim=0.08)
    band("maroon", north, b["s"], b["fascia"])
    band("sill", u0, h["flashing"]["s"], h["flashing"])
    for eave, line, level in ((a, Line((0, u0), 0), low), (b, Line((0, u1), 180), high)):
        way = 1 if line.w[0] > 0 else -1
        for s in eave["brackets"]:
            out["maroon"] += arm(line, way * s, eave["reach"], eave["foot"], level)
    for v in h["verges"]:
        (over, under), (p, q), s = v["board"], v["u"], v["s"]
        faces = [(s - 0.03, s + 0.05), (s - 0.05, s + 0.03)][s > 40]
        foot = [high - 0.03] * 2 if under is None else [slope(h, u) - under for u in (p, q)]
        ring = [(p, foot[0]), (q, foot[1]), (q, slope(h, q) - over), (p, slope(h, p) - over)]
        near, far = ([(x, *c) for c in ring] for x in faces)
        out["maroon"] += [
            far, near[::-1],
            *([near[k - 1], near[k], far[k], far[k - 1]] for k in range(4)),
        ]  # fmt: skip
    return list(out.items())
