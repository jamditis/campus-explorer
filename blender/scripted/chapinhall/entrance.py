"""The entrance of the music school on College Avenue: a dark red frame with two double glass doors
and lights over them, the sign with its letters under a grey canopy with a low round vault, and the
small terrace behind the ledge over it.

Pure: `parts` gives [(label, [(material key, faces), ...], rods), ...]; faces are rings of (s, u, z)
in the building's frame that look out, rods are thin round bars (material key, radius, foot, head).
The numbers are in entrance.json.
"""

import math

from facade import blocks, lowroof
from facade.lines import Line
from facade.masonry import block

from . import letters
from .school import Body, gather

FACE, LEAF, GLASS = 0.03, 0.07, 0.1  # how far behind the wall frame, door leaves and panes lie


def _front(p):
    """The wall with its frame, the doors and the row of lights, up to the terrace's floor."""
    s, wall = p["frame_s"], p["wall_u"]
    body = Body((-4.6, 0.9), (p["terrace"]["u"][0], wall), (p["foot"], p["terrace"]["floor"]))
    d, t, post = p["doors"], p["transoms"], p["post_wide"]
    sill, head = p["landing"], t["z"][1] + 0.08
    body.put("west", s, (sill, head), 0.0, "maroon")
    body.put("west", (s[0] + post, s[1] - post), (sill, head), FACE, "maroon")
    half = t["bar"] / 2
    for a, b in zip(t["stops"], t["stops"][1:], strict=False):
        body.put("west", (a - half, b + half), t["z"], GLASS, "glass")
    side, mid = d["panes"]["in_from_the_side"], d["panes"]["in_from_the_middle"]
    low, high = d["mid_rail"]
    for s0, s1 in d["pairs"]:
        body.put("west", (s0, s1), d["z"], LEAF, "maroon")
        middle = (s0 + s1) / 2
        body.put("west", (middle - 0.006, middle + 0.006), d["z"], LEAF + 0.03, "gutter")
        for leaf in ((s0 + side, middle - mid), (middle + mid, s1 - side)):
            body.put("west", leaf, (d["panes"]["z"][0], low), GLASS, "glass")
            body.put("west", leaf, (high, d["panes"]["z"][1]), GLASS, "glass")
        for way in (-1, 1):
            _pull(body, d["pull"], middle + way * d["pull"]["from_the_middle"], way)
    _lamps(body, p["wall_lights"])
    return body.shell(roof=None, names={"dark": "terrace"})


def _pull(body, h, s, way):
    """A bow handle: a round steel bar bent over to the meeting stile at both ends."""
    line, a = body.line("west"), body.a("west", (s,))[0]
    (z0, z1), front = h["z"], LEAF - h["out"]
    back, foot = a + way * h["bow"], LEAF + 0.015
    corner = [(0.0, 0.03), (0.01, 0.01), (0.03, 0.0)]  # (toward the stile, from the end)
    path = [(a + way * x, front, z0 + z) for x, z in corner]
    path = [(back, foot, z0), (back, front, z0), *path[::-1]]
    path += [(x, d, z0 + z1 - z) for x, d, z in reversed(path)]
    round_, ends = lowroof.pipe([(*line.at(x, d), z) for x, d, z in path], 0.011, 8)
    body.add("round zinc", round_)
    body.add("zinc", ends)


def _lamps(body, w):
    """A slim wall lamp on each post: white glass between two black caps."""
    line, (z0, z1), (l0, l1) = body.line("west"), w["z"], w["lens"]
    for s in w["s"]:
        a = body.a("west", (s,))[0]
        for z in ((z0, l0), (l1, z1)):
            body.add("gutter", block(line, (a - 0.05, a + 0.05), (-0.1, 0.01), z))
        body.add(
            "lens", block(line, (a - 0.036, a + 0.036), (-0.085, -0.006), (l0 - 0.01, l1 + 0.01))
        )


def _sign(p):
    """The sign that carries the name: a front under the canopy's edge and a side back to the wall
    in the north, open below, with a ledge at their foot."""
    f, t = p["fascia"], p["letters"]
    (s0, s1), (z0, z1), more = f["s"], f["z"], f["wider"]
    thick, back = f["thick"], f["u"] - f["thick"]
    body = Body((s0, s1), (back, f["u"]), (z0, z1))
    for s in f["joints"]:
        body.upright("west", s, (z0, z1))
    foot = f["ledge"], z0 + 0.02
    sides = blocks.box((s0 - more, s1 + more), (back - 0.02, f["u"] + more), foot)
    sides += blocks.box((s1 - thick, s1), (f["back"], back), (z0, z1))
    ledge = s1 - thick - 0.02, s1 + more
    sides += blocks.box(ledge, (f["back"] - 0.03, back - 0.02), foot)
    line, out = body.line("west"), []
    for text, (north, south), z in zip(t["lines"], t["s"], t["z"], strict=True):
        out += letters.words(
            line, (s1 - north, s1 - south), z, (0.004, 0.022), text, 0.2, wide=1.16
        )
    return gather(body.shell(names={"dark": "wall_new"}), [("wall_new", sides)]), out


def _arc(c, sheet, n=24):
    """(the vault's outer curve, the inner one) as points (a, z) from its left foot to the right:
    the outer one runs from tip to tip of the slab, the inner one `sheet` under it."""
    half, foot = (c["s"][1] - c["s"][0]) / 2, c["edge"][1]
    rise = c["crown"] - foot
    r = (half**2 + rise**2) / (2 * rise)
    out = []
    for radius in (r, r - sheet):
        centre = foot + rise - r
        turn = math.acos((foot - centre) / radius)
        steps = (turn - 2 * turn * k / n for k in range(n + 1))
        out.append([(half - radius * math.sin(t), centre + radius * math.cos(t)) for t in steps])
    return out


def _canopy(p):
    """The grey metal canopy: a flat slab and on it a low vault, open to the front as far as the
    wall that closes it, with thin ribs under its sheet."""
    c = p["canopy"]
    (u0, u1), (s0, s1), (z0, z1) = c["u"], c["s"], c["edge"]
    slab = blocks.box((s0, s1), (u0 - 0.5, u1), (z0, z1))
    outer, inner = _arc(c, c["sheet"])
    front, back = Line((s1, u1), 180), Line((s1, u0 - 0.5), 180)
    ends, round_ = [], []
    n = len(outer)

    def at(line, q):
        return (*line.at(q[0]), q[1])

    for k in range(n - 1):
        o, i = (outer[k], outer[k + 1]), (inner[k], inner[k + 1])
        ends.append([at(front, i[0]), at(front, i[1]), at(front, o[1]), at(front, o[0])])
        ends.append([at(back, o[0]), at(back, o[1]), at(back, i[1]), at(back, i[0])])
        round_.append([at(front, o[0]), at(front, o[1]), at(back, o[1]), at(back, o[0])])
        round_.append([at(front, i[1]), at(front, i[0]), at(back, i[0]), at(back, i[1])])
    for line_ in ((outer[0], inner[0]), (inner[-1], outer[-1])):
        x, y = line_
        ends.append([at(front, x), at(front, y), at(back, y), at(back, x)][::-1])
    # the wall that closes the vault runs up into the middle of its sheet
    middle = [((a + b) / 2, (y + z) / 2) for (a, y), (b, z) in zip(outer, inner, strict=True)]
    ring = [(s1 - a, z) for a, z in middle[::-1] if z > z1 + 0.02]
    ring = [(ring[0][0], z1 - 0.02), *ring, (ring[-1][0], z1 - 0.02)]
    face, rear = c["tympanum"], u0 - 0.4
    shut = [[(s, face, z) for s, z in ring[::-1]], [(s, rear, z) for s, z in ring]]
    for q, w in zip(ring, [*ring[1:], ring[0]], strict=True):
        shut.append(
            [(q[0], face, q[1]), (w[0], face, w[1]), (w[0], rear, w[1]), (q[0], rear, q[1])]
        )
    ribs = []
    for k in range(c["ribs"]):
        s = (s0 + s1) / 2 + (k - (c["ribs"] - 1) / 2) * c["rib_step"]
        a = s1 - s
        z = next(
            y + (z_ - y) * (a - x) / (b - x)
            for (x, y), (b, z_) in zip(inner, inner[1:], strict=False)
            if x <= a <= b
        )
        ribs += _rib(s, (face - 0.05, u1 - 0.05), z)
    flat = slab + ends + [f[::-1] for f in shut]
    return [("canopy", flat), ("round canopy", round_), ("gutter", ribs)]


def _rib(s, u, z, half=(0.012, 0.06), deep=0.03):
    """A flat rib under the vault's sheet, narrow at the wall and broad in front."""
    (u0, u1), (back, front) = u, half
    plan = [(s - back, u0), (s + back, u0), (s + front, u1), (s - front, u1)]
    low, high = ([(*q, h) for q in plan] for h in (z - deep, z + 0.09))
    sides = [[low[k - 1], low[k], high[k], high[k - 1]] for k in range(4)]
    return [*sides, high, low[::-1]]


def _over(p):
    """The wall between the canopy and the ledge, and the rail behind the ledge."""
    w, rail = p["upper_wall"], p["terrace"]["rail"]
    wall = blocks.box(w["s"], w["u"], w["z"])
    top, stops = rail["z"], rail["s"]
    foot = p["terrace"]["ledge"]["z"] - 0.05
    rods = [("zinc", 0.02, (stops[0], rail["u"], top), (stops[-1] - 0.3, rail["u"], top))]
    rods += [("zinc", 0.014, (s, rail["u"], foot), (s, rail["u"], top)) for s in stops]
    return [("wall_new", wall)], rods


def parts(p):
    sign, name = _sign(p)
    over, rods = _over(p)
    return [
        ("_front", _front(p), []),
        ("_sign", sign, []),
        ("_letters", [("letter", name)], []),
        ("_canopy", _canopy(p), []),
        ("_terrace_wall", over, rods),
    ]
