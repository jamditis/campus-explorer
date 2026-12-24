"""What hangs on the walls of Schmitt Hall: the brackets under the eaves, the square downpipes with
their straps, floodlights in the crowns of the arches, uplights at the feet of the piers, and what
the fire department needs. Pure: a part is (label, [(material key, faces), ...], rods); a face is a
ring of (s, u, z) that looks out."""

import math

from facade import blocks, lowroof, masonry
from facade.lines import Line

from . import letters


class Face:
    """A wall that runs with one of the frame's axes, and places on it by the frame's numbers."""

    def __init__(self, axis, degrees, at):
        self.line = Line((0.0, at) if axis == "s" else (at, 0.0), degrees)
        self.sign = 1 if degrees < 180 else -1

    def a(self, place):
        return self.sign * place


def curved(reach, z, foot):
    """The side of a bracket as an anticlockwise ring of (out, height): a stepped foot on the wall,
    a hollow curve and a short upright end under the eave."""
    z0, z1 = z
    tail, start = z1 - 0.2, z0 + 0.2
    ring = [
        (-0.02, z0),
        (foot - 0.05, z0),
        (foot - 0.05, z0 + 0.07),
        (foot, z0 + 0.1),
        (foot, start),
    ]
    for k in range(1, 8):
        t = math.radians(90 * k / 8)
        ring.append((foot + (reach - 0.06 - foot) * (1 - math.cos(t)),
                     start + (tail - start) * math.sin(t)))  # fmt: skip
    return [*ring, (reach - 0.06, tail), (reach, tail), (reach, z1), (-0.02, z1)]


def brackets(plan, places="at"):
    """The brackets at the `places` of each row: "at", or "inferred" where no photograph helps."""
    out, b = [], plan["bracket"]
    for row in plan["brackets"]:
        face, ring = Face(*row["face"]), curved(row["reach"], row["z"], b["foot"])
        for at in row.get(places, []):
            out += lowroof.bracket(face.line, face.a(at), b["wide"], ring)
    return out


def pipes(plan, places="at"):
    """The downpipes at the `places` of each row, as for the brackets: (red faces, white ones)."""
    p, red, white = plan["pipe"], [], []
    h = p["wide"] / 2
    for row in plan["pipes"]:
        face, o, cap = Face(*row["face"]), row["reach"], row.get("cap", p["cap"])
        slant = row["soffit"] - (148.73 - p["bend"])
        way = [(o, row["gutter"]), (o, row["soffit"] + 0.02), (p["off"], slant),
               (p["off"], cap + 0.12), (p["out"], cap - 0.02),
               (p["out"], row["foot"] + p["clean"])]  # fmt: skip
        for at in row.get(places, []):
            a = face.a(at)
            across = tuple(q - r for q, r in zip(face.line.at(1), face.line.at(0), strict=True))
            points = [(*face.line.at(a, -d), z) for d, z in way]
            red += lowroof.square_pipe(points, p["wide"], across)
            t, (w, leaf) = p["strap"], (p["strap"]["wide"] / 2, p["strap"]["leaf"] / 2)
            for z in [slant - 0.12, *row["straps"]]:
                red += masonry.block(face.line, (a - w, a + w), (-0.02, 0.01),
                                     (z - t["tall"] / 2, z + t["tall"] / 2))  # fmt: skip
                front = -p["off"] - h - 0.02
                red += masonry.block(face.line, (a - h - 0.02, a + h + 0.02), (front, -0.008),
                                     (z - 0.035, z + 0.035))  # fmt: skip
                for e in (a - w, a + w):
                    ring = [(e, z - leaf), (e + leaf, z), (e, z + leaf), (e - leaf, z)]
                    red += slab(face.line, ring, (-0.038, 0.028))
            foot = face.line.at(a, -p["out"])
            skin, ends = blocks.turned(
                foot,
                [(h + 0.01, row["foot"] - 0.35), (h + 0.01, row["foot"] + p["clean"] + 0.03)],
                12,
            )
            white += [*skin, *ends]
    return red, white


def slab(line, ring, d):
    """A closed slab with the anticlockwise elevation `ring` of (a, z) between two depths."""
    front, back = ([(*line.at(a, v), z) for a, z in ring] for v in d)
    n = len(ring)
    rim = [[front[i], back[i], back[(i + 1) % n], front[(i + 1) % n]] for i in range(n)]
    return [front, back[::-1], *rim]


def uplight(face, at, v):
    """A flat lamp on a stem beside a pier's foot: its box leans toward the pier's middle, and its
    lens looks at the wall."""
    a, (wide, deep, tall), (z0, z1) = face.a(at), v["size"], v["z"]
    d, h, (off, stem) = (-v["out"] - deep / 2, -v["out"] + deep / 2), wide / 2, v["stem"]

    dx, dy = (v["lean"] * (q - p) for p, q in zip(face.line.at(0), face.line.at(1), strict=True))

    def leaning(faces):
        return [
            [(x + dx, y + dy, z) if z > z1 + 0.1 else (x, y, z) for x, y, z in f] for f in faces
        ]

    lamp = leaning(masonry.block(face.line, (a - h, a + h), d, (z1, z1 + tall)))
    lens = leaning(
        masonry.block(
            face.line,
            (a - h + 0.02, a + h - 0.02),
            (d[1] - 0.05, d[1] + 0.02),
            (z1 + 0.02, z1 + tall - 0.02),
        )
    )
    s = stem / 2
    post = masonry.block(face.line, (a + off - 2 * s, a + off), (-v["out"] - s, -v["out"] + s),
                         (z0, z1 + 0.06))  # fmt: skip
    return lamp + post, lens


def lamps(plan):
    out = {"white": [], "lamp_glass": [], "black": [], "uplight": []}
    f, v = plan["floods"], plan["uplights"]
    walls = {"east": Face("s", 0, 2.18), "west": Face("s", 180, 26.17)}
    for side, face in walls.items():
        for at in f[side]:
            a, (wide, deep, tall) = face.a(at), f["size"]
            d = f["d"] - deep / 2, f["d"] + deep / 2
            top = f["z"] + 0.01
            out["white"] += masonry.block(
                face.line, (a - wide / 2, a + wide / 2), d, (top - tall, top)
            )
            e = 0.02
            out["lamp_glass"] += masonry.block(
                face.line, (a - wide / 2 + e, a + wide / 2 - e), (d[0] + e, d[1] - e),
                (top - tall - 0.015, top - 0.05),
            )  # fmt: skip
        for at in v[side]:
            lamp, lens = uplight(face, at, v)
            out["black"] += lamp
            out["uplight"] += lens
    return out


def alarms(plan):
    """The red bell and the strobe on the corner's pier and beside the entrance, and the fire
    department's sign."""
    v, out = plan["alarms"], []
    face = Face("s", 0, v["wall"])
    for at, z, (wide, tall, deep) in v["bells"]:
        a = face.a(at)
        out += masonry.block(
            face.line, (a - wide / 2, a + wide / 2), (-deep, 0.01), (z - tall / 2, z + tall / 2)
        )
    s, d = v["sign"], v["back"]
    sign = masonry.block(face.line, s["s"], (d - 0.02, d + 0.01), s["z"])
    off = (0.015 - d, 0.035 - d)
    white = letters.word(face.line, s["letters"], s["tall"], off, "FDC", 0.15)
    white += masonry.block(face.line, s["line"][0], (d - 0.035, d - 0.015), s["line"][1])
    return {"red": out, "sign": sign, "white": white}


def fire_connection(plan):
    """The fire department's connection: an upright pipe with a flat head that leans to the
    street, and a hose tap beside it."""
    v, rods = plan["fire_connection"], []
    (s, u), (z0, z1) = v["at"], v["z"]
    out = v["head"]["way"]
    head = [(s + e * out[0], u + e * out[1], z1 + e * out[2]) for e in (0.0, *v["head"]["at"])]
    r0, r1 = v["head"]["radius"]
    rods.append(("galvanised", v["radius"], (s, u, z0), (s, u, z1)))
    rods.append(("galvanised", v["radius"], head[0], head[1]))
    rods.append(("sign", r0, head[1], head[2]))
    rods.append(("black", r1, head[2], head[3]))
    (s, u), (z0, z1), r = v["tap"]["at"], v["tap"]["z"], v["tap"]["radius"]
    rods.append(("tap", r, (s, u, z0), (s, u, z1)))
    rods.append(("tap", 1.3 * r, (s, u + 0.03, z1), (s, u - 0.12, z1)))
    return rods


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...]"""
    out = []
    for places, mark in (("at", ""), ("inferred", "_UNVERIFIED")):
        red, white = pipes(plan, places)
        out.append(("_brackets" + mark, [("red", brackets(plan, places))], []))
        out.append(("_downpipes" + mark, [("red", red), ("white", white)], []))
    out.append(("_lamps", list(lamps(plan).items()), []))
    out.append(("_alarms", list(alarms(plan).items()), fire_connection(plan)))
    return out
