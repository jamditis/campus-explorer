"""The cream pylons on both sides of the gate, the globes and the empty rails on them, and the black
picket gates and fences between them.

Pure: a part is (label, [(material key, faces), ...], rods); a face is a ring of (s, u, z) that
looks out.
"""

import math

from facade import blocks, masonry, mass, pickets
from facade.drawn import drawn
from facade.lines import Line

from .shapes import LOW, ball, post, slab


def wall(ring, foot, grey, top):
    """A pylon: the grey strip at its foot lies a little back."""
    ring = [tuple(q) for q in ring]
    low = masonry.prism(blocks.drawn_in(ring, [0.03] * len(ring)), foot, grey + LOW)
    return masonry.prism(ring, grey, top), low


def globe(at, out, n):
    """An opal globe on its arm: `at` is where the arm's plate sits on the wall, `out` the way from
    the wall, a unit vector in plan. Its arm turns to the globe's side by `n["side"]`."""
    (s, u), z = at, n["z"]
    line = Line(at, math.degrees(math.atan2(out[0], -out[1])))  # d runs into the wall
    black = slab(line, (-0.055, 0.055), (z - 0.4, z - 0.2), (-0.022, LOW))
    black += slab(line, (-0.025, 0.025), (z - 0.33, z - 0.27), (-n["reach"], LOW))
    c = (s + out[0] * n["reach"], u + out[1] * n["reach"])
    black += post(c, 0.04, (z - n["drop"], z - n["r"]))
    skin, ends = blocks.turned(c, [(0.05, z - 0.235), (0.13, z - 0.185), (0.13, z - 0.17)], 12)
    return ball((*c, z), n["r"]), [*black, *skin, *ends]


def leaf(line, a, tops, n, mid):
    """A gate leaf from a[0] to a[1]. `tops(a)` is the pickets' height, which sinks toward the
    gate's middle `mid`; the pickets leave the badge there open."""
    badge = n["emblem"]
    out, half = [], n["bar"] / 2
    for z in n["rails"]:
        out += slab(line, a, (z - 0.019, z + 0.019), (-0.019, 0.019))
    count = round((a[1] - a[0]) / n["step"])
    for i in range(count + 1):
        x = a[0] + (a[1] - a[0]) * i / count
        end = i in (0, count)
        k = n["post"] / 2 if end else half
        x += k if i == 0 else -k if end else 0
        spans, r, off = (
            [(n["foot"], tops(x) + (0.03 if end else 0))],
            badge["r"] - 0.01,
            abs(x - mid),
        )
        if off < r:
            tall = math.sqrt(r * r - off * off)
            spans = [(n["foot"], badge["z"] - tall), (badge["z"] + tall, spans[0][1])]
        for z in spans:
            out += slab(line, (x - k, x + k), z, (-k, k))
    return out


def emblem(line, a, n, figure):
    """The round badge over the meeting of two leaves: a hoop and the player in it."""
    r, w, z = n["r"], n["hoop"], n["z"]
    turn = [2 * math.pi * i / 28 for i in range(28)]
    out = []
    for i, t in enumerate(turn):
        v = turn[(i + 1) % 28]
        ring = [(a + q * math.cos(x), z + q * math.sin(x))
                for q, x in ((r, t), (r, v), (r - w, v), (r - w, t))]  # fmt: skip
        out += mass.upright(line, ring, (-0.03, 0.03))[:2]
        for q, (x, y) in ((r, (t, v)), (r - w, (v, t))):
            rim = [(a + q * math.cos(e), z + q * math.sin(e)) for e in (x, y)]
            (p0, z0), (p1, z1) = rim
            out.append([(*line.at(p0, -0.03), z0), (*line.at(p0, 0.03), z0),
                        (*line.at(p1, 0.03), z1), (*line.at(p1, -0.03), z1)])  # fmt: skip
    return out, drawn(line, [[figure]], (-0.012, 0.012), (a, z))


def double(p, n, figure):
    """A double gate between two points in plan: two leaves whose tops sink to the middle, the
    second with the badge."""
    a, b = p["from"], p["to"]
    line = Line(a, math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])))
    long = math.dist(a, b)
    mid = p["middle"] * long

    def tops(x):
        t = abs(x - mid) / max(mid, long - mid)
        return n["low"] + (n["high"] - n["low"]) * t**1.7

    gap = n["gap"] / 2
    one, two = (leaf(line, x, tops, n, mid) for x in ((0.0, mid - gap), (mid + gap, long)))
    hoop, man = emblem(line, mid, n["emblem"], figure)
    return one, two + hoop + man


def doors(p):
    """The two leaves of the middle gate, which open for a walker: {name: (hinge, free edge)}."""
    g = p["gates"][0]
    a, b = g["from"], g["to"]
    middle = [a[i] + (b[i] - a[i]) * g["middle"] for i in (0, 1)]
    return {"DOOR_yogi_stadium_gate_W": (a, middle), "DOOR_yogi_stadium_gate_E": (b, middle)}


def lamps(p):
    glass, black = [], []
    for at, out in p["at"]:
        n = math.hypot(*out)
        g, b = globe(tuple(at), (out[0] / n, out[1] / n), p)
        glass, black = glass + g, black + b
    return glass, black


def rails(p):
    """The empty steel rails for banners: each a flat strip on a face from one point to another."""
    out = []
    for a, b in p["faces"]:
        line = Line(a, math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])))
        for z in p["z"]:
            out += slab(line, (0.0, math.dist(a, b)), (z - 0.03, z + 0.03), (-0.03, LOW))
    return out


def boards(p):
    """The framed boards on the back; their posters are left blank."""
    black, red = [], []
    for a, b in p["faces"]:
        line = Line(a, math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])))
        long, (z0, z1), w = math.dist(a, b), p["z"], p["bar"]
        red += slab(line, (0.0, long), (z0, z1), (-0.03, LOW))
        whole = (z0 - w, z1 + w)
        for x, z in (((0, long), (z0 - w, z0)), ((0, long), (z1, z1 + w)),
                     ((-w, 0), whole), ((long, long + w), whole)):  # fmt: skip
            black += slab(line, x, z, (-0.05, LOW))
    return black, red


def parts(p):
    cream, grey, steel, curb = [], [], [], []
    for w in p["walls"]:
        c, g = wall(w["ring"], w.get("foot", p["foot"]), p["grey"], w["top"])
        cream, grey = cream + c, grey + g
    glass, black = lamps(p["lamps"])
    frame, red = boards(p["boards"])
    figure = [tuple(q) for q in p["figure"]]
    ways = [
        (name, [(key, faces)], [])
        for name, key, faces in zip(
            doors(p), ("leaf_w", "leaf_e"), double(p["gates"][0], p["gate"], figure), strict=True
        )
    ]
    for g in p["gates"][1:]:
        steel += sum(double(g, p["gate"], figure), [])
    for f in p["fences"]:
        z = p["curb"]["top"]
        steel += pickets.rail([(*q, z) for q in f], p["fence"])
        curb += blocks.strip(
            [tuple(q) for q in f], [(-0.1, p["foot"]), (0.1, p["foot"]), (0.1, z), (-0.1, z)]
        )
    hinge = []
    for s, u, z in p["hinges"]:
        hinge += blocks.box((s - 0.06, s + 0.06), (u - 0.05, u + 0.05), (z - 0.08, z + 0.08))
    pylons = [
        ("cream", cream),
        ("strip", grey),
        ("rail", rails(p["rails"])),
        ("black", frame),
        ("board", red),
    ]
    return [
        ("_pylons", pylons, []),
        ("_lamps", [("round globe", glass), ("black", black)], []),
        ("_picket_gates", [("black", steel + hinge), ("curb", curb)], []),
        *ways,
    ]
