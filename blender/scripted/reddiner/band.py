"""The red band over the windows with its round barrel, chrome strip, ribs and coping, and the
mirrored frieze with its neon tubes under it, which runs on round the canopy.

Pure: a face is a ring of (s, u, z) that looks out.
"""

import math

from facade import blocks

from . import shapes


def parts(p):
    made = []
    for path in p["paths"]:
        made += _barrel(path, p["barrel"])
    made += _ribs(p) + _frieze(p["frieze"])
    return [("", made, _diamonds(p["frieze"]))]


def _barrel(path, b):
    """The upright red band and the quarter round over it, in one closed section, the chrome strip
    between them and the coping behind."""
    (z0, z1), o, r, (co, cz) = b["band"], b["o"], b["radius"], b["centre"]
    turn = [math.radians(10.6 + 79.4 * i / 10) for i in range(11)]
    arc = [(co + r * math.cos(t), cz + r * math.sin(t)) for t in turn]
    rounds = blocks.strip(path, [(co, z1 + 0.005), (arc[0][0], z1 + 0.005), *arc])
    section = [(co - 0.05, z0), (o, z0), (o, z1), (co - 0.05, z1)]
    (c0, c1), (h0, h1), (t0, t1) = b["coping"]["o"], b["coping"]["z"], b["strip"]
    return [
        ("enamel", blocks.strip(path, section)),
        ("round enamel", rounds),
        ("chrome", shapes.band(shapes.longer(path), (t0, t1), (co - 0.021, o + 0.02))),
        ("chrome", shapes.band(shapes.longer(path, 0.04), (h0, h1), (c1, c0))),
    ]


def _ribs(p):
    """Chrome ribs over the barrel."""
    b, out = p["barrel"], []
    (co, cz), r, wide = b["centre"], b["radius"], b["rib"]
    turn = [math.radians(10.8 + 79 * i / 8) for i in range(9)]
    outer = [(co + (r + 0.017) * math.cos(t), cz + (r + 0.017) * math.sin(t)) for t in turn]
    inner = [(co + (r - 0.05) * math.cos(t), cz + (r - 0.05) * math.sin(t)) for t in turn[::-1]]
    line = shapes.walls([(0, p["front"]), (1, p["front"])])[0][0]
    for s in p["ribs"]:
        out += shapes.across(line, (s - wide / 2, s + wide / 2), [*outer, *inner])
    return [("chrome", out)]


def _frieze(f):
    """The mirrored box round front, west end and canopy: a lip over and under, pressed diamonds
    between them, a blue tube over these and a red one under them."""
    path, (z0, z1), n = f["path"], f["z"], f
    low, high, deep = n["low"], n["high"], n["deep"]
    section = [
        (-0.25, z0),
        (0, z0),
        (0, low),
        (-deep, low + 0.02),
        (-deep, high - 0.02),
        (0, high),
        (0, z1),
        (-0.1, z1),
        (-0.1, n["trough"]),
        (-0.25, n["trough"]),
    ]
    out = [("steel", blocks.strip(path, section))]
    for key, z in (("blue", n["blue"]), ("red", n["red"])):
        out.append(("round " + key, shapes.tube(path, z, n["tube_o"], n["tube"])))
    pressed, plates = [], []
    for (line, _), stretch in zip(shapes.walls(path), n["panels"], strict=True):
        for a0, a1 in zip(stretch, stretch[1:], strict=False):
            pressed += shapes.pyramid(
                line, (a0 + 0.03, a1 - 0.03), n["diamond"], -deep - 0.004, 0.05
            )
        for a in stretch[1:-1]:
            plates += shapes.box(
                line, (a - 0.025, a + 0.025), (low, high), (-deep - 0.01, -deep + 0.03)
            )
    for line, a0, a1 in ((shapes.walls(path)[k][0], a0, a1) for k, a0, a1 in n["plates"]):
        plates += shapes.box(
            line, (a0, a1), (low + 0.012, high - 0.012), (-deep - 0.01, -deep + 0.045)
        )
    posts, w = [], n["post"] / 2
    for s, u in n["posts"]:
        ring = [(s - w, u - w), (s + w, u - w), (s + w, u + w), (s - w, u + w)]
        posts += shapes.solid(ring, z0 - 0.02, z1 + 0.02)
    return [*out, ("chrome", pressed), ("steel", plates), ("chrome", posts)]


def _diamonds(f):
    """The orange tubes in a diamond on the two slanted corners of the canopy."""
    rods, (z0, z1) = [], f["orange"]["z"]
    walls = shapes.walls(f["path"])
    for k in f["orange"]["walls"]:
        line, long = walls[k]
        a0, a1, m, h = 0.05, long - 0.05, long / 2, (z0 + z1) / 2
        ring = [(m, z0), (a1, h), (m, z1), (a0, h)]
        at = [(*line.at(a, -f["orange"]["o"]), z) for a, z in ring]
        rods += [("orange", 0.018, at[i], at[(i + 1) % 4]) for i in range(4)]
    return rods
