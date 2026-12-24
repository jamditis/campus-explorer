"""The entrance: a wall with a curved gable that stands free before the tower, its coping, balls,
quatrefoil, letters and lanterns, and the glazed passage behind it with the doors and two round
columns. Pure; every number stands in portal.json."""

import math
from itertools import pairwise

from facade import blocks, lowroof, masonry, moulding, patchwork
from facade.lines import Line
from facade.mass import Mass
from facade.patchwork import Piece, around

from .common import ball, stacked
from .letters import line_of


def parts(p):
    line = Line((0.0, p["front"]), 0)
    sign, lamps, rods = p["letters"], *_lanterns(line, p)
    names = line_of(line, sign["text"], sign["a"], sign["z"], (0.0, sign["out"]))
    alarm = p["alarm"]
    box = blocks.box(alarm["s"], (p["front"] - alarm["out"], p["front"] + 0.03), alarm["z"])
    return [
        ("_wall", _wall(line, p), []),
        ("_mouldings", _mouldings(line, p), []),
        ("_letters", [("letter", names)], []),
        ("_lanterns", [*lamps, ("alarm", box)], rods),
        ("_passage", _passage(p), []),
        ("_columns", _columns(p), []),
    ]


def gable(p):
    """The top of the wall from left to right, points (s, z) under its coping."""
    c, half = p["axis"], p["gable"]
    return [(c - x, z) for x, z in half] + [(c + x, z) for x, z in reversed(half[:-1])]


def quatrefoil(at, n):
    """A square with a round lobe on each side: `n` has the lobes' reach, half the square, half a
    lobe's foot and how far it bulges."""
    _, half, foot, _ = n
    reach = n[3] + half
    r = (foot * foot + n[3] ** 2) / (2 * n[3])
    out, turn = [], math.degrees(math.asin(min(1.0, foot / r)))
    quarter = [(half, -half), (half, -foot)]
    centre = reach - r
    for k in range(1, 12):
        t = math.radians(-turn + 2 * turn * k / 12)
        quarter.append((centre + r * math.cos(t), r * math.sin(t)))
    quarter.append((half, foot))
    for k in range(4):
        c, s = (1, 0, -1, 0)[k], (0, 1, 0, -1)[k]
        out += [(at[0] + x * c - y * s, at[1] + x * s + y * c) for x, y in quarter]
    return out


def _wall(line, p):
    c, h, o = p["axis"], p["half"], p["opening"]
    a, b, head, foot = c - o["half"], c + o["half"], o["head"], p["foot"]
    top = gable(p)
    top[0], top[-1] = (c - h, top[0][1]), (c + h, top[-1][1])
    edge = [(c - h, foot), (a, foot), (a, head), (b, head), (b, foot), (c + h, foot), *top[::-1]]
    r = p["rose"]
    outer, inner = quatrefoil(r["at"], r["outer"]), quatrefoil(r["at"], r["inner"])
    j, x = p["joint"], r["at"][0]
    slits = [patchwork.box(x - j["wide"] / 2, x + j["wide"] / 2, *z) for z in j["z"]]
    pieces = [Piece(v, 0.0, "grey") for v in around(edge, [outer, *slits])]
    pieces += [Piece(v, j["deep"], "grey", "grey") for v in slits]
    pieces += [Piece(v, -r["out"], "trim") for v in around(outer, [inner])]
    return [*patchwork.skin(line, pieces, p["thick"], "grey").items()]


def _mouldings(line, p):
    n, c, back = p["coping"], p["axis"], p["thick"]
    steps, x = n["steps"], n["end"]
    top = gable(p)
    low = top[0][1]
    path = [(c - x, low), *(v for v in top if abs(v[0] - c) < x - 0.01), (c + x, low)]
    shape = [(-o, e) for o, e in reversed(steps)] + [(back + o, e) for o, e in steps]
    trim = moulding.along(line, path, shape[::-1] if _area(shape) < 0 else shape)
    u, h = (p["front"], p["front"] + back), p["half"]
    for s, inner in (((c - h, c - x), (0, 1, 0, 0)), ((c + x, c + h), (1, 0, 0, 0))):
        trim += stacked(s, u, [(o, low + e) for o, e in steps], inner)
    b, smooth = p["ball"], []
    for s in (c - b["at"], c + b["at"]):
        at = s, p["front"] + b["back"]
        skin, ends = ball(at, b["z"], b["radius"], [tuple(v) for v in b["rows"]])
        smooth, trim = smooth + skin, trim + ends
    o, v = p["opening"]["half"], p["plinth"]
    bands = []
    for s0, s1 in ((c - h, c - o), (c + o, c + h)):
        bands += stacked((s0, s1), u, [(v["out"], z) for z in v["z"]])
    t = p["lintel"]
    s = c - o - t["over"], c + o + t["over"]
    bands += blocks.box(s, (p["front"] - t["out"], p["front"] + 0.05), t["z"])
    return [("white", trim), ("round white", smooth), ("trim", bands)]


def _area(ring):
    return sum(a * d - c * b for (a, b), (c, d) in zip(ring, [*ring[1:], ring[0]], strict=True))


def _passage(p):
    """The low link between the entrance and the tower: glass to the front and to both sides."""
    n, g, d = p["passage"], {}, p["door"]
    c, h, f = n["axis"], n["half"], n["foot"]
    m = Mass((c - h, c + h), n["u"], n["z"])
    m.patch("east", (c - h, c + h), (n["z"][0], n["foot"]), 0.0, "bronze")
    m.patch("east", (c - h, c + h), (n["foot"], n["z"][1]), 0.0, "grey")
    for side, places in (("north", n["u"]), ("south", n["u"])):
        m.patch(side, places, (n["z"][0], n["footing"]), 0.0, "footing")
        m.patch(side, places, (n["footing"], n["z"][1]), 0.0, "grey")
        _lights(m, side, n["glass"], (f, n["head"]), [], n["rails"], n)
    a, b = p["axis"] - p["opening"]["half"], p["axis"] + p["opening"]["half"]
    posts = [d["posts"][0], *d["at"], d["posts"][1]]
    _lights(m, "east", (a - 0.02, b + 0.02), (f, n["head"] + 0.02), posts, n["rails"], n)
    _doors(m, p)
    k = n["coping"]
    top = n["z"][1]
    shape = [(o, top + z) for o, z in k["ring"]]
    ends = n["u"][0] + 0.02, n["u"][1]
    g["white"] = blocks.strip([(c - h, ends[1]), (c - h, ends[0])], shape)
    g["white"] += blocks.strip([(c + h, ends[0]), (c + h, ends[1])], shape)
    return [*m.faces("grey", "roof").items(), *g.items()]


def _lights(m, side, places, z, posts, rails, n):
    """A glazed front: a dark frame with panes between its posts and rails."""
    half, front = n["bar"] / 2, 0.02
    m.patch(side, places, z, front, "bronze")
    across = [places[0] + half, *posts, places[1] - half]
    up = [z[0] + half, *rails, z[1] - half]
    for a, b in zip(across, across[1:], strict=False):
        for low, high in zip(up, up[1:], strict=False):
            pane = (a + half, b - half), (low + 0.03, high - 0.03)
            m.patch(side, *pane, front + n["deep"], "glass")


def _doors(m, p):
    """The two leaves with their panes, under a deep bar."""
    d, foot = p["door"], p["passage"]["foot"]
    (a, b), head = d["at"], d["head"]
    m.patch("east", (a - 0.035, b + 0.035), (foot, head + 0.14), 0.02, "bronze")
    middle = (a + b) / 2
    m.patch(
        "east",
        (middle - 0.035, middle + 0.035),
        (head + 0.1, p["passage"]["head"] + 0.02),
        0.02,
        "bronze",
    )
    for s0, s1 in ((a + 0.04, middle - 0.004), (middle + 0.004, b - 0.04)):
        m.patch("east", (s0, s1), (foot + 0.015, head - 0.03), 0.005, "bronze")
        edges = [foot + 0.24, *d["lites"], head - 0.16]
        for low, high in zip(edges, edges[1:], strict=False):
            pane = (s0 + d["stile"], s1 - d["stile"]), (low + 0.03, high - 0.03)
            m.patch("east", *pane, 0.03, "glass")


def _columns(p):
    n, c = p["columns"], p["axis"]
    r, (z0, z1), j = n["radius"], n["z"], n["joint"]
    rows = [(r, z0), (r, j - 0.012), (r - 0.015, j - 0.01), (r - 0.015, j + 0.01), (r, j + 0.012),
            (r, z1)]  # fmt: skip
    smooth, flat = [], []
    for s in (c - n["off"], c + n["off"]):
        skin, ends = blocks.turned((s, n["u"]), rows, 32)
        smooth, flat = smooth + skin, flat + ends
    pulls = []  # the bows on the two door leaves
    d = p["door"]
    middle, u = sum(d["at"]) / 2, p["passage"]["u"][0]
    for s in (middle - 0.075, middle + 0.075):
        low, high = d["pulls"]
        path = [(s, u + 0.02, low), (s, u - 0.09, low), (s, u - 0.09, high), (s, u + 0.02, high)]
        skin, ends = lowroof.pipe(lowroof.rounded(path, 0.03), 0.013, 6)
        pulls += [*skin, *ends]
    return [("round column", smooth), ("column", flat), ("steel", pulls)]


def _lanterns(line, p):
    """The two lanterns on arms beside the opening: eight panes that lean out upward in an iron
    cage, a lid with small horns and a spike, and a scroll under the arm."""
    n, iron, glass, rods = p["lantern"], [], [], []
    (r0, z0), (r1, z1) = n["glass"]
    for s in (p["axis"] - n["off"], p["axis"] + n["off"]):
        at = line.at(s, -n["out"])
        for rows, into in ((n["low"], iron), (n["high"], iron), (n["glass"], glass)):
            skin, ends = blocks.turned(at, rows, 8)
            into += [*skin, *ends]
        for i in range(8):
            t = 2 * math.pi * i / 8
            cage = [(r0 + 0.02, z0 - 0.1), (r0 + 0.005, z0), (r1 + 0.005, z1),
                    (r1 + 0.03, z1 + 0.07), (r1 + 0.055, z1 + 0.13)]  # fmt: skip
            post = [(at[0] + r * math.cos(t), at[1] + r * math.sin(t), z) for r, z in cage]
            rods += [("bronze", 0.011, a, b) for a, b in pairwise(post)]
        iron += masonry.block(line, (s - 0.05, s + 0.05), (-0.045, 0.03), n["plate"])
        arm = [(*line.at(s, -o), 116.03) for o in (0.0, n["out"] - 0.03)]
        skin, ends = lowroof.pipe(arm, 0.022, 8)
        iron += [*skin, *ends]
        for curl in n["scroll"]:
            points = [(*line.at(s, -o), z) for o, z in curl]
            rods += [("bronze", 0.012, a, b) for a, b in pairwise(points)]
    return [("bronze", iron), ("opal", glass)], rods
