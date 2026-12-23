"""The two low wings beside the inner yard: the tiled passage in the west and the one with the roof
terrace in the east.

Pure: `parts` gives [(label, [(material key, faces), ...], rods), ...]; faces are rings of (s, u, z)
in the building's frame that look out, rods are thin round bars (material key, radius, foot, head).
The numbers are in lowwings.json; tiles, caps and gutters are the ones of roofs.json.
"""

import math

from facade import blocks, inlay, lowroof, relief
from facade.lines import Line
from facade.patchwork import Piece, arc, arched, around
from kassertheater.letters import plate
from russhall.slopes import clay, slab, tile_ends

from . import seats
from .sashes import ROUND
from .towers import ROOFS, ring

SOUTH = -90.0  # the way of a wall that faces south, whose places run to the right, east


def short(s, by):
    """The length `s` drawn in at both ends, so that no two ends of a wing lie in one plane."""
    return s[0] + by, s[1] - by


def _passage(s, w, r):
    """The narrow house with a tiled saddle roof between the glass box and the half-round wing."""
    g, (u0, u1), (e0, e1), foot = w["ridge"], w["walls_u"], w["eaves_u"], w["foot"]

    def roof(u):
        return g["z"] - w["slope"] * abs(u - g["u"])

    low = w["thick"] + 0.02
    outline = [(-u1, foot), (-u0, foot)]
    outline += [(-u, roof(u) - low) for u in (u0, g["u"], u1)]
    south = Line((s[0], 0.0), SOUTH)
    s0, s1 = short(s, 0.02)
    house = plate(south, -u1, (0.0, 1.0), [outline], (s[0] - s[1], 0.0))
    b = w["base"]
    z = foot + 0.05
    profile = [(-0.03, z), (b["out"], z), (b["out"], b["top"]), (-0.03, b["top"] + 0.02)]
    base = blocks.strip([(s0, u0), (s1, u0)], profile)

    up = [(a, g["u"], g["z"]) for a in (s0, s1)]
    tops = [
        [(s0, e0, roof(e0)), (s1, e0, roof(e0)), up[1], up[0]],
        [(s1, e1, roof(e1)), (s0, e1, roof(e1)), up[0], up[1]],
    ]
    under, edges = slab(tops, w["thick"])
    ends, gutters = [], []
    a, b = short(s, 0.04)
    for u, run in ((e0, [(a, e0), (b, e0)]), (e1, [(b, e1), (a, e1)])):
        line, long = blocks.side(run, 0)
        ends += tile_ends(line, 0.0, long, roof(u), w["slope"], r["tile"])
        gutters += blocks.strip(run, [(o, roof(u) + h) for o, h in r["small_gutter"]])
    c, f = r["cap"], w["flashing"]
    caps = lowroof.ridge(
        [(v, *up[0][1:]) for v in (a, b)], c["length"], c["radius"], c["high"], parts=4
    )
    e, m, z = f["end"], g["u"], f["s"][1]
    metal = [
        [(-p, roof(p) - f["deep"]), (-q, roof(q) - f["deep"]), (-q, roof(q) + f["high"]),
         (-p, roof(p) + f["high"])]
        for p, q in ((e1 - e, m), (m, e0 + e))
    ]  # fmt: skip
    flashing = plate(Line((z, 0.0), SOUTH), e - e1, (0.0, 1.0), metal, (0.0, z - f["s"][0]))
    return [
        ("tile", tops), ("soffit", [*under, *edges]), *clay(ends), *clay(caps, "tile"),
        ("zinc", gutters), ("flashing", flashing), ("wall", house), ("base", base),
    ]  # fmt: skip


def _arched_window(a0, a1, w):
    """A round-headed window of two leaves: (its pieces, its outline)."""
    (foot, crown), back, bar = w["z"], w["back"], w["bar"]
    shape, r, m = arched(a0, a1, foot, crown, ROUND), (a1 - a0) / 2 - bar, (a0 + a1) / 2
    spring, turn = crown - (a1 - a0) / 2, math.degrees(math.acos(bar / 2 / r))
    centre, sill = (m, spring), foot + bar
    leaves = [
        [(m - r, sill), (m - bar / 2, sill), *arc(centre, r, 180 - turn, 180, ROUND // 2)],
        [(m + bar / 2, sill), (m + r, sill), *arc(centre, r, 0, turn, ROUND // 2)],
    ]
    pieces = [Piece(part, back, "frame", "wall") for part in around(shape, leaves)]
    return [*pieces, *(Piece(leaf, back + 0.04, "glass", "frame") for leaf in leaves)], shape


def _terrace(s, e):
    """The wing on the hall's west wall whose flat roof is a terrace."""
    d, w, (u0, u1) = e["deck"], e["windows"], e["u"]
    outline, z = ring(s, (u0, u1)), (e["foot"], e["edge"]["z"][0] + 0.02)
    line, long = blocks.side(outline, 2)
    inlays = [_arched_window(s[1] - b, s[1] - a, w) for a, b in w["s"]]
    holes = [inlay.hole(shape) for _, shape in inlays]
    west = relief.skin(line, (0.0, long), z, holes, (True, True))
    for cut, (pieces, shape) in zip(holes, inlays, strict=True):
        west = inlay.fill(line, west, cut, pieces, shape)
    body = blocks.shell(outline, *z, {2: west})
    walls = [("terrace" if key == "dark" else key, faces) for key, faces in body.items()]

    lip, up = e["edge"], e["upstand"]
    n, h, low = up["north"], up["hall"], d["top"] - 0.1
    edge = blocks.box(short(s, 0.02), (d["edge"] - 0.06, lip["u"]), lip["z"])
    metal = [
        *edge,
        *blocks.box(n["s"], n["u"], (low, n["top"])),
        *blocks.box((s[0] + 0.045, n["s"][0] + 0.02), h["u"], (low, h["top"])),
    ]
    p = e["spout"]
    at = u1 + 0.02 + p["wide"] / 2
    pipe = [(p["s"], at, p["z"][1] + 0.05), (p["s"], at, p["z"][0])]
    floor = blocks.box(short(s, 0.075), (u0 - 0.02, d["edge"]), (d["under"], d["top"]))
    iron, rods = _rail(e["rail"], d["top"])
    return [
        *walls, ("terrace", floor),
        ("gutter", metal), ("spout", lowroof.square_pipe(pipe, p["wide"], (1.0, 0.0))),
        ("iron", iron),
    ], rods  # fmt: skip


def _rail(r, floor):
    """The guard at the terrace's edge: posts, two rails and thin upright bars."""
    (s0, s1), u, half = r["s"], r["u"], r["post"] / 2
    n = r["posts"] - 1
    posts = [s0 + k * (s1 - s0) / n for k in range(n + 1)]
    iron = blocks.box(
        (s0 - 0.045, s1 + 0.045), (u - 0.042, u + 0.042), (r["top"] - 0.035, r["top"])
    )
    iron += blocks.box((s0, s1), (u - 0.009, u + 0.009), (r["foot"] - 0.03, r["foot"]))
    for s in posts:
        ends = floor - 0.03, r["top"] - 0.018
        iron += blocks.box((s - half, s + half), (u - half, u + half), ends)
    count = round((s1 - s0) / n / r["pitch"])
    step, ends = (s1 - s0) / n / count, (r["foot"] - 0.01, r["top"] - 0.02)
    bars = [s + k * step for s in posts[:-1] for k in range(1, count)]
    return iron, [("iron", r["picket"], *((s, u, z) for z in ends)) for s in bars]


def _yard_foot(y):
    """The stone foot of the half-round wing's wall between the two low wings."""
    (z0, z1), o = y["z"], y["out"]
    profile = [(-0.03, z0), (o, z0), (o, z1), (-0.03, z1 + 0.03)]
    return blocks.strip([(y["wall"], u) for u in reversed(y["u"])], profile)


def parts(p, r=ROOFS):
    terrace, rods = _terrace(p["s"], p["east"])
    chairs, legs = seats.seats(p["seats"], p["east"]["deck"]["top"])
    return [
        ("_passage_UNVERIFIED", _passage(p["s"], p["west"], r), []),
        ("_terrace", terrace, rods),
        ("_terrace_seats_UNVERIFIED", chairs, legs),
        ("_yard_foot", [("base", _yard_foot(p["yard"]))], []),
    ]
