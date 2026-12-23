"""The George Segal Gallery on the deck's south front: a band of glass between light metal panels,
under a low tiled roof that follows the wide bays into the wall. Pure: faces are rings of (s, u, z)
that look out; on the band's front `a` counts from its west end.
"""

from facade import blocks, lowroof
from facade.lines import Line, steps
from facade.relief import Patch, skin, window

from . import signs

SILL = 0.03  # how far the edge under the glass stands out
INSET = 0.02  # how far the gables and the strip on the wall end before the tiles do


def _panes(b, a, lights, blinds=()):
    """The glass between two posts: dark red bars with a wider one at the foot. The lights
    with the numbers `blinds` have their pale green blinds down."""
    (z0, z1), back, bar = b["glass"], b["back"], b["bar"]
    stops = steps(*a, (a[1] - a[0]) / lights)
    out = window(a, (z0, z1), back, bar, stops[1:-1])
    out.append(Patch(*a, z0, z0 + b["foot"], back, "maroon"))
    for x, y in (stops[i : i + 2] for i in blinds):
        out.append(Patch(x + bar, y - bar, z0 + b["foot"], z1 - bar, back + 0.035, "blind"))
    return out


def band(g):
    """The band as one closed body; its back stands inside the deck's wall."""
    b = g["band"]
    (s0, s1), u, deep = b["s"], b["face"], b["deep"]
    ring = [(s0, u + deep), (s0, u), (s1, u), (s1, u + deep)]
    z, half, joint = b["z"], b["post"] / 2, b["joint"]

    def trim(length):  # the edge under the glass, all round
        return [Patch(0, length, *b["sill"], -SILL, "wall")]

    front, posts = trim(s1 - s0), b["posts"]
    for i, (p, q) in enumerate(zip(posts, posts[1:], strict=False)):
        glass = p + half - s0, q - half - s0
        front += _panes(b, glass, b["lights"][i], b["blinds"][i])
    for c in b["joints"]:
        front.append(Patch(c - s0 - 0.006, c - s0 + 0.006, z[0], b["sill"][0], joint, "wall"))
    skins = {}
    for k, side in enumerate(("west", "front", "east")):
        line, length = blocks.side(ring, k)
        corner = 2 * half + 0.02
        ends = {"west": (0.05, length - corner), "east": (corner, length - 0.05)}
        patches = front if side == "front" else trim(length) + _panes(b, ends[side], 1)
        skins[k] = skin(line, (0, length), z, patches, (k > 0, k < 2))
    out = blocks.shell(ring, *z, skins)
    out["trim"] = out.pop("wall") + out.pop("dark")
    return list(out.items())


def level(g):
    """The tiles' height at a point."""
    r = g["roof"]
    return lambda p: r["eave"][1] + r["fall"] * (p[1] - r["eave"][0])


def tiles(g):
    """The tiled slope: deeper where a wide bay of the wall stands back, and the tile ends."""
    r, height = g["roof"], level(g)
    (s0, s1), front = r["s"], r["eave"][0]
    cuts, back = [s0], []
    for a, b in r["wides"]:
        cuts += [a - 0.02, b + 0.02]
        back += [r["back"][0], r["back"][1]]
    if cuts[-1] > s1:
        cuts[-1] = s1
    else:
        cuts.append(s1)
        back.append(r["back"][0])
    shallow = r["back"][0]
    tops = []
    for k, (a, b, deep) in enumerate(zip(cuts, cuts[1:], back, strict=False)):
        ring = [(a, front), (b, front)]
        ring += [(b, shallow)] if deep > shallow and k + 1 < len(back) else []
        ring += [(b, deep), (a, deep)]
        ring += [(a, shallow)] if deep > shallow and k else []
        tops.append([(*p, height(p)) for p in ring])
    sides, under = lowroof.body(tops, r["soffit"] + 0.1)
    t = r["tile"]
    count = round((s1 - s0) / t["pitch"])
    ends = []
    for k in range(count):
        s = s0 + (k + 0.5) * (s1 - s0) / count
        low = (s, front - t["out"], r["eave"][1] - t["low"])
        high = (s, front + 0.3, height((s, front + 0.3)) - t["low"])
        round_, shut, end = lowroof.barrel(low, high, t["radius"], 0.9 * t["radius"], 3)
        ends += [*round_, *shut, end]
    return [("tile", [*tops, *sides, *under, *ends])]


def eave(g):
    """What carries the tiles: the white body with its soffit and gables, and the gutter."""
    r = g["roof"]
    front, (s0, s1) = r["eave"][0], r["s"]

    def path(past):  # along the tiles' edge, ending `past` their ends
        return lowroof.bend([(s0 - past, front), (s1 + past, front)], [(0.0, -1.0)])

    deep, z = front - r["back"][0], r["soffit"]
    top = r["eave"][1] - r["under"]
    body = [(o, y) for o in (deep, -INSET) for y in (z, top - o * r["fall"])]
    body = [body[0], body[2], body[3], body[1]]
    o, (g0, g1) = r["gutter"]["out"], r["gutter"]["z"]
    skin_ = 0.015
    channel = [
        (-0.03, g0),
        (o, g0),
        (o, g1),
        (o - skin_, g1),
        (o - skin_, g0 + 0.03),
        (-0.03, g0 + 0.03),
    ]
    return [("trim", [*lowroof.sweep(path(-INSET), body), *lowroof.sweep(path(INSET), channel)])]


def flashing(g):
    """The red metal strip on the wall over the tiles, round the corners of the wide bays."""
    r = g["roof"]
    near, far = r["walls"]
    pair, wide = Line((0.0, near), 0), Line((0.0, far), 0)
    at, end = r["s"][0] + INSET, r["s"][1] - INSET
    runs = []
    for a, b in r["wides"]:
        runs += [(pair, at, a), (Line((a, 0.0), 90), near, far), (wide, a, min(b, end))]
        if b < end:
            runs.append((Line((b, 0.0), -90), -far, -near))
        at = b
    if at < end:
        runs.append((pair, at, end))
    low, high = r["flashing"]["z"]
    return [("flashing", lowroof.flash(runs, level(g), low, high, r["flashing"]["out"], 60.0))]


def letters(g):
    """The gallery's name on the panel under the last bays."""
    t, b = g["letters"], g["band"]
    line = Line((0.0, b["face"]), 0)
    return [
        ("letter", signs.sign(line, t["text"], t["middle"], t["z"], t["wide"], (-0.005, t["off"])))
    ]


def parts(g):
    """[(label, [(material key, faces), ...], rods), ...]"""
    return [
        ("_band", [*band(g), *letters(g)], []),
        ("_roof", [*tiles(g), *eave(g), *flashing(g)], []),
    ]
