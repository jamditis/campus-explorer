"""The gate's steel frame: two posts with silver poles, the truss between them and the sign on it.

Pure: a part is (label, [(material key, faces), ...], rods); a face is a ring of (s, u, z) that
looks out. s runs along the front, u into the stadium.
"""

from facade import blocks, mass
from facade.drawn import drawn
from facade.lines import Line

from .shapes import LOW, ball, post, slab, tie


def posts(p):
    steel, silver = [], []
    for side in (-1, 1):
        s, half = side * p["at"], p["wide"] / 2
        steel += blocks.box((s - half, s + half), tuple(p["u"]), (p["foot"] - LOW, p["top"]))
        for v in p["fins"]:  # the thin plates at its foot
            line = Line((s + v, 0.0), 90)
            ring = [(p["u"][0] - 0.1, p["foot"] - LOW), (p["u"][1] + 0.1, p["foot"] - LOW)]
            ring += [(p["u"][1], p["foot"] + 0.16), (p["u"][0], p["foot"] + 0.16)]
            steel += mass.upright(line, ring, (-0.005, 0.005))
        at = (s, sum(p["u"]) / 2)
        silver += post(at, 0.05, (p["top"] - LOW, p["top"] + p["sleeve"]))
        silver += post(at, (0.036, 0.028), (p["top"] + p["sleeve"] - LOW, p["pole"] - 0.05))
        steel += ball((*at, p["pole"]), p["ball"], 12, 8)
    return steel, silver


def truss(p, at):
    line = Line((0.0, 0.0), 0)
    out = []
    d = tuple(p["d"])
    end = at["at"] - at["wide"] / 2 + 0.005  # the chords run into the posts
    for z in p["chords"]:
        out += slab(line, (-end, end), z, d)
    low, high = p["chords"][1][1], p["chords"][0][0]
    spots = p["uprights"]
    k = p["bar"] / 2
    for a in spots[1:-1]:
        out += slab(line, (a - k, a + k), (low - 0.005, high + 0.005), (d[0] + 0.02, d[1] - 0.02))
    mid = sum(d) / 2
    for a, b in zip(spots, spots[1:], strict=False):
        c = p["brace"]
        out += tie(line, (a, low), (b, high), c, (mid - 0.03, mid - 0.002))
        out += tie(line, (a, high), (b, low), c, (mid + 0.002, mid + 0.03))
    return out


def sign(p):
    """The board as a box whose outline follows the ball and the banner, and the picture on it as
    thin plates in steps: white, and on that the blue and the red."""
    line = Line((0.0, p["u"]), 0)
    body = mass.upright(line, [tuple(q) for q in p["body"]], (0.0, p["deep"]))
    out = [("steel", body)]
    for key, off in (("white", (-LOW, 0.016)), ("blue", (-LOW, 0.032)), ("red", (-LOW, 0.032))):
        shapes = [[[tuple(q) for q in ring] for ring in shape] for shape in p[key]]
        out.append(("sign_" + key, drawn(line, shapes, off)))
    for a in p["hangers"]:  # what holds the board on the truss
        for z in p["levels"]:
            box = ((a - 0.05, a + 0.05), (p["u"] + p["deep"] - LOW, p["truss"]), (z, z + 0.08))
            out.append(("steel", blocks.box(*box)))
    return out


def parts(p):
    steel, silver = posts(p["posts"])
    steel += truss(p["truss"], p["posts"])
    return [("_frame", [("steel", steel), ("silver", silver)], []), ("_sign", sign(p["sign"]), [])]
