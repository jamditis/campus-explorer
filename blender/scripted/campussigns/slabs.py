"""The university's signs of 2021: a grey slab on a black base with the colour of its zone down
the left edge of both faces. The tall ones lead walkers, the low ones name a hall."""

import math

from .shapes import CLEAR

WIDE, DEEP, EDGE, BASE, PROUD = 0.66, 0.102, 0.051, 0.229, 0.006
ARROWS = {"up": 90, "up left": 135, "up right": 45, "right": 0, "left": 180}


def arrow(stand, way, x, z, high, y):
    """An arrow with its tail in the square that begins at `x` and `z`: a shaft and two barbs."""
    t, r, out = math.radians(ARROWS[way]), high / 2, []
    c, d = math.cos(t), math.sin(t)
    for ring in (
        [(-1, -0.1), (0.8, -0.1), (0.8, 0.1), (-1, 0.1)],
        [(1, 0), (0.2, 0.8), (0.05, 0.65), (0.72, -0.02)],
        [(0.72, 0.02), (0.05, -0.65), (0.2, -0.8), (1, 0)],
    ):
        out.append([stand.p(x + r + r * (a * c - b * d), y + CLEAR, z + r + r * (a * d + b * c))
                    for a, b in ring])  # fmt: skip
    return out


def header(stand, text, x, z, high, y):
    """Capitals set wide apart, as the name of the zone is."""
    out, gap = [], 0.3 * high
    for c in text:
        if c == " ":
            x += 2.2 * gap
            continue
        faces = stand.words(c, x, z, high, y)
        out += faces
        r = stand.right
        x = max((p[0] - stand.at[0]) * r[0] + (p[1] - stand.at[1]) * r[1]
                for ring in faces for p in ring) + gap  # fmt: skip
    return out


def face(stand, high, bands, white):
    """One side: `bands` from the top down, each {high, colour, lines}. A line is {text, size, at:
    how far its feet are below the band's top}, or has an `arrow` or is a `header`. Returns the
    coloured edge as {colour: faces} and the joints between the panels."""
    left, y, top = -WIDE / 2, DEEP / 2, high
    edge, joints = {}, []
    for band in bands:
        foot = top - band["high"]
        faces = edge.setdefault(band.get("colour", "panel"), [])
        faces.append(stand.front((left, left + EDGE), (foot, top), y))
        corner = ((y, foot), (y, top), (y - EDGE, top), (y - EDGE, foot))
        faces.append([stand.p(left, b, c) for b, c in corner])
        if foot > BASE + 0.01:
            joints.append(stand.front((left, -left), (foot - 0.002, foot + 0.002), y + 0.001))
        for row in band.get("lines", ()):
            x, z = left + EDGE + 0.038, top - row["at"]
            if "arrow" in row:
                white += arrow(stand, row["arrow"], x, z, row["size"], y)
            elif row.get("header"):
                white += header(stand, row["text"], x, z, row["size"], y)
            else:
                white += stand.words(row["text"], x, z, row["size"], y, -left - 0.03 - x)
        top = foot
    return edge, joints


def slab(stand, high, sides):
    """The whole sign: `sides` are the bands of its front and of its back."""
    half, y = WIDE / 2, DEEP / 2
    made = {"panel": [], "joint": [], "white": []}
    for s, bands in ((stand, sides[0]), (stand.back(), sides[1])):
        rest = high - BASE - sum(b["high"] for b in bands)
        edge, joints = face(s, high, [*bands, {"high": rest}], made["white"])
        for colour, faces in edge.items():
            made.setdefault(colour, []).extend(faces)
        made["joint"] += joints
        made["panel"].append(s.front((-half + EDGE, half), (BASE, high), y))
        corner = ((-y, BASE), (y - EDGE, BASE), (y - EDGE, high), (-y, high))
        made["panel"].append([s.p(-half, b, c) for b, c in corner[::-1]])
    made["panel"].append(
        [stand.p(a, b, high) for a, b in ((-half, y), (-half, -y), (half, -y), (half, y))][::1]
    )
    made["base"] = stand.box((-half - PROUD, half + PROUD), (-y - PROUD, y + PROUD), (-0.1, BASE))
    return made


SIZE, PITCH = 0.032, 0.066  # a name's capitals, and from one line to the next


def zone(name, colour, groups):
    """The bands of a walkers' sign: the zone's name, then the places under their arrows."""
    lines, down = [], 0.06
    for way, *places in groups:
        lines.append({"arrow": way, "size": 0.034, "at": down + 0.02})
        down += PITCH
        for text in places:
            lines.append({"text": text, "size": SIZE, "at": down + 0.02})
            down += PITCH
        down += 0.03
    top = [{"header": True, "text": name, "size": 0.026, "at": 0.09}]
    return [{"high": 0.152, "colour": colour, "lines": top},
            {"high": round(max(down, 0.6), 3), "colour": colour, "lines": lines}]  # fmt: skip


def other(name, colour, way):
    """The panel that leads to another zone."""
    lines = [{"arrow": way, "size": 0.034, "at": 0.058},
             {"header": True, "text": name, "size": 0.026, "at": 0.122}]  # fmt: skip
    return {"high": 0.152, "colour": colour, "lines": lines}


def hall(names, rooms):
    """The bands of a low sign: the hall's name, and under it who is in the hall."""
    top = [{"text": n, "size": 0.07, "at": 0.12 + 0.102 * k} for k, n in enumerate(names)]
    bands = [{"high": 0.152 * len(names), "colour": "red", "lines": top}]
    if rooms:
        rows = [{"text": r, "size": 0.038, "at": 0.076 + 0.098 * k} for k, r in enumerate(rooms)]
        bands.append({"high": 0.457, "colour": "red", "lines": rows})
    return bands


def faces(v):
    def side(w):
        if "hall" in w:
            return hall(w["hall"], w.get("rooms", ()))
        return zone(w["zone"], w["colour"], w["groups"]) + [other(*o) for o in w.get("others", ())]

    return side(v["front"]), side(v["back"])  # fmt: skip
