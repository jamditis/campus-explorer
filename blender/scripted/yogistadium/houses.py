"""The two cream buildings west of the gate: the ticket building at the street and the low wing that
follows the concourse. Flat roofs behind parapets with a red coping, windows and doors as recesses.

Pure: a part is (label, [(material key, faces), ...], rods); a face is a ring of (s, u, z) that
looks out. A wall is the side of the outline by its number; `a` runs along it to the right as seen
from outside.
"""

import math

from facade import blocks, relief
from facade.lines import Line
from facade.mass import extruded
from facade.relief import Patch
from facade.words import word

from .letters import SHAPES
from .shapes import LOW, post, slab


def window(w):
    """One pane in a grey frame, with a sloping sill's worth of depth before it."""
    made = relief.window(tuple(w["a"]), tuple(w["z"]), w["back"], w["bar"])
    for patch, key in zip(made, ("frame", "glass"), strict=True):
        patch.what = key
    return made


def leaf(d):
    """A plain door leaf in its frame, `back` behind the wall; `lite` is a small pane in it."""
    (a0, a1), z, back, bar = d["a"], d["z"], d["back"], 0.05
    out = [Patch(a0, a1, *z, back, d["frame"])]
    out.append(Patch(a0 + bar, a1 - bar, z[0], z[1] - bar, back + 0.02, d["leaf"]))
    for (b0, b1, y0, y1), key in d.get("marks", []):
        out.append(Patch(a0 + b0, a0 + b1, y0, y1, back + 0.005, key))
    return out


def shutter(d):
    """A roll-up door between its guides under the box of its roll."""
    (a0, a1), (z0, z1), g = d["a"], d["z"], 0.07
    out = [Patch(a0, a1, z0, z1, 0.03, "shutter")]
    out.append(Patch(a0 + g, a1 - g, z0, d["roll"], 0.12, "shutter"))
    for k in range(1, d["slats"]):
        z = z0 + (d["roll"] - z0) * k / d["slats"]
        out.append(Patch(a0 + g, a1 - g, z - 0.008, z + 0.008, 0.135, "groove"))
    return out


def shopfront(d):
    """The glass entrance: a side light, a double door and the panes over it."""
    a, z, bar, back = d["a"], d["z"], d["bar"], d["back"]
    out = [Patch(*a, *z, back, "frame")]
    edges = [a[0], *d["posts"], a[1]]
    for p, q in zip(edges, edges[1:], strict=False):
        p, q = (
            p + bar / 2 + (bar / 2 if p == a[0] else 0),
            q - bar / 2 - (bar / 2 if q == a[1] else 0),
        )
        rails = [z[0], d["transom"], z[1]] if (p + q) / 2 < d["posts"][0] else [d["transom"], z[1]]
        for low, high in zip(rails, rails[1:], strict=False):
            if q - p > bar:
                out.append(Patch(p, q, low + bar / 2, high - bar, back + 0.035, "glass"))
    for p, q in d["leaves"]:
        out.append(
            Patch(p + 0.09, q - 0.09, z[0] + 0.22, d["transom"] - bar - 0.06, back + 0.035, "glass")
        )
        out.append(
            Patch(p - 0.006, p + 0.006, z[0] + 0.01, d["transom"] - bar / 2, back + 0.012, "black")
        )
    return out


KINDS = {"window": window, "door": leaf, "shutter": shutter, "shopfront": shopfront}


def joints(w, long):
    """The stucco's joints: level ones over the whole wall and upright ones between two levels."""
    out = [
        Patch(0.03, long - 0.03, h - 0.01, h + 0.01, 0.015, "joint") for h in w.get("levels", [])
    ]
    out += [
        Patch(a - 0.01, a + 0.01, z0, z1, 0.015, "joint") for a, z0, z1 in w.get("uprights", [])
    ]
    return out


def body(b):
    ring, z, skins = [tuple(q) for q in b["ring"]], (b["foot"], b["top"]), {}
    for k, w in b["walls"].items():
        line, long = blocks.side(ring, int(k))
        patches = joints(w, long)
        if "strip" in w:  # the red line at the foot of the walls by the street
            patches.append(Patch(*w["strip"], -0.012, "coping"))
        for o in w.get("openings", []):
            patches += KINDS[o["kind"]](o)
        skins[int(k)] = relief.skin(line, (0.0, long), z, patches, face="cream")
    made = blocks.shell(ring, *z, skins, inset=b["inset"], roof=b["roof"])
    made["cream"] = made.get("cream", []) + made.pop("wall")
    made["deck"] = made.pop("dark")
    return made


def coping(b):
    c = b["coping"]
    z0, z1 = b["top"] - c["down"], b["top"] + c["up"]
    path, wide, out = [tuple(q) for q in b["ring"]], c["wide"], c["out"]
    section = [
        (out - wide, b["top"] - LOW),
        (0.0, b["top"] - LOW),
        (0.0, z0),
        (out, z0),
        (out, z1),
        (out - wide, z1),
    ]
    if c.get("round", True):
        return blocks.loop(path, section)
    k = c["from"]  # an open run, from one corner to another
    walk = [path[(k + i) % len(path)] for i in range(c["sides"] + 1)]
    return blocks.strip(walk, section)


def awning(a, line):
    """A quarter-round awning over the windows, open below: its cloth is a thin shell."""
    n, (low, high), out = 8, a["z"], a["out"]
    turn = [math.pi / 2 * i / n for i in range(n + 1)]
    over = [
        (-out * math.cos(t), low + a["skirt"] + (high - low - a["skirt"]) * math.sin(t))
        for t in turn
    ]
    over = [(-out, low), *over[:-1], (LOW, high)]
    d = 0.03
    under = [(LOW, high - d)] + [(x + d, y - d) for x, y in over[-2:1:-1]] + [(-out + d, low)]
    ring = [*over, *under][::-1]
    sides, ends = extruded(ring, tuple(a["a"]))
    cheeks = []
    for s in (a["a"][0], a["a"][1] - d):  # the closed ends
        front = [
            (LOW, high - d / 2),
            *[(x + d / 2, y - d / 2) for x, y in over[-2::-1]],
            (LOW, low),
        ]
        skin, caps = extruded(front, (s + 0.002, s + d - 0.002))
        cheeks += [*skin, *caps]
    return [[(*line.at(s, u), z) for s, u, z in ring] for ring in (*sides, *ends, *cheeks)]


def lamp(line, a, z):
    """A wall light: a dark hood with its opal front turned down."""
    hood = slab(line, (a - 0.17, a + 0.17), (z, z + 0.2), (-0.16, LOW))
    lens = slab(line, (a - 0.13, a + 0.13), (z - 0.05, z + LOW), (-0.13, -0.01))
    return hood, lens


def machines(roof):
    """What stands on the roof: boxes on low feet, round vents in rings."""
    unit, dark, white = [], [], []
    for m in roof.get("boxes", []):
        (s, u), (w, d), t = m["at"], m["size"], math.radians(m.get("turn", 0))
        c, k = math.cos(t), math.sin(t)
        corners = ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))
        ring = [(s + x * c - y * k, u + x * k + y * c) for x, y in corners]
        body = [(*p, m["z"][0]) for p in ring], [(*p, m["z"][1]) for p in ring]
        faces = [
            [body[0][i], body[0][(i + 1) % 4], body[1][(i + 1) % 4], body[1][i]] for i in range(4)
        ]
        unit += [*faces, body[0][::-1], body[1]]
        if m.get("fan"):
            x, y, r = m["fan"]
            dark += post((s + x, u + y), r, (m["z"][1] - LOW, m["z"][1] + 0.03), 16)
    for v in roof.get("vents", []):
        skin, ends = blocks.turned(tuple(v["at"]), [tuple(q) for q in v["profile"]], 14)
        white += [*skin, *ends]
    for s, u, r, z0, z1 in roof.get("pipes", []):
        dark += post((s, u), r, (z0, z1))
    return unit, white, dark


def parts(p):
    out = []
    for b in p["bodies"]:
        made = body(b)
        ring = [tuple(q) for q in b["ring"]]
        cloth, hoods, lenses, letters = [], [], [], []
        for k, a in b.get("awnings", []):
            cloth += awning(a, blocks.side(ring, k)[0])
        for k, a, z in b.get("lamps", []):
            hood, lens = lamp(blocks.side(ring, k)[0], a, z)
            hoods, lenses = hoods + hood, lenses + lens
        if "word" in b:
            w = b["word"]
            line = blocks.side(ring, 0)[0]
            letters = word(
                SHAPES,
                Line(line.at(0, -w["out"]), 0),
                w["a"],
                w["z"],
                (-0.05, 0.02),
                w["text"],
                w["gap"],
            )
        unit, white, dark = machines(b)
        pieces = [*made.items(), ("coping", coping(b)), ("awning", cloth),
                  ("black", hoods + dark), ("lens", lenses), ("unit", unit), ("vent", white),
                  ("notice", letters)]  # fmt: skip
        rods = [(key, r, tuple(q), tuple(t)) for key, r, q, t in b.get("rods", [])]
        out.append((b["label"], [(k, f) for k, f in pieces if f], rods))
    return out
