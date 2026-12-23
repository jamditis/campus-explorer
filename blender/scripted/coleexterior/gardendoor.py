"""The two plain doors from the main bar to the garden: a flat raised surround, two glazed leaves,
low walls beside the step, a lamp on each side and the red fire horn. Pure."""

from facade import blocks, lowroof, masonry
from facade.patchwork import Piece, around, box


def door(line, c, p, out, east=True):
    """(pieces of the wall's skin, the hole they need, what stands before it) for the door whose
    middle is at `c`; the wall round it stands `out` before the wall's face."""
    h, (z0, z1), s, leaf = p["half"], p["z"], p["surround"], p["leaf"]
    a0, a1 = c - h, c + h
    b0, b1, top = a0 - s["wide"], a1 + s["wide"], p["join"]
    d, back = -out - s["out"], -out + p["front"]
    pieces = [
        Piece(box(b0, a0, z0, top), d, "wall"),
        Piece(box(a1, b1, z0, top), d, "wall"),
        Piece(box(a0, a1, z1, top), d, "wall"),
    ]
    e, gap = p["casing"], 0.006
    lights = []
    for x0, x1 in ((a0 + e, c - gap), (c + gap, a1 - e)):
        light = box(
            x0 + leaf["stile"], x1 - leaf["stile"], z0 + leaf["foot"], z1 - e - leaf["head"]
        )
        lights.append(light)
        whole = box(x0, x1, z0 + 0.01, z1 - e)
        pieces += [Piece(r, back + 0.03, "door") for r in around(whole, [light])]
        pieces.append(Piece(light, back + 0.045, "glass"))
    leaves = [box(a0 + e, c - gap, z0 + 0.01, z1 - e), box(c + gap, a1 - e, z0 + 0.01, z1 - e)]
    pieces += [Piece(r, back, "door") for r in around(box(a0, a1, z0, z1), leaves)]
    made = [("wall", _walls(line, c, p)), ("door", _handles(line, c, p, back + 0.03))]
    v = p["horn"]
    a, z, h = c + v["east" if east else "west"], v["z"], v["half"]
    horn = masonry.block(line, (a - h, a + h), (-out - v["out"], 0.02 - out), (z - h, z + h))
    return pieces, [(b0, b1, z0, top)], [*made, *_lamps(line, c, p["lamp"], out), ("horn", horn)]


def _walls(line, c, p):
    """The low walls beside the step, each sloping down to its front, and the step."""
    w, out = p["cheek"], []
    for x0, x1 in ((c - w["at"] - w["wide"], c - w["at"]), (c + w["at"], c + w["at"] + w["wide"])):
        ring = [
            (-0.05, w["foot"]),
            (w["out"], w["foot"]),
            (w["out"], w["z"][0]),
            (-0.05, w["z"][1]),
        ]
        out += blocks.strip([line.at(x0), line.at(x1)], ring)
    z, reach = p["step"]
    ring = [(-0.05, w["foot"]), (reach, w["foot"]), (reach, z), (-0.05, z)]
    return out + blocks.strip([line.at(c - w["at"] - 0.02), line.at(c + w["at"] + 0.02)], ring)


def _handles(line, c, p, d):
    out = []
    for x in (c - 0.10, c + 0.10):
        z = p["z"][0] + 1.0
        rows = [
            [(*line.at(x - 0.014, d + 0.01), z), (*line.at(x + 0.014, d + 0.01), z),
             (*line.at(x + 0.014, d - 0.05), z), (*line.at(x - 0.014, d - 0.05), z)]
            for z in (z - 0.15, z + 0.15)
        ]  # fmt: skip
        out += lowroof.tube(rows)
    return out


def _lamps(line, c, p, out):
    """A lantern with a pointed lid on an arm at each side of the door."""
    iron, glow = [], []
    for x in (c - p["at"], c + p["at"]):
        s, u = line.at(x, -out - p["out"])
        z = p["z"]
        for rows, into in (
            ([(0.02, 0.0), (0.05, 0.05), (0.055, 0.07)], iron),
            ([(0.05, 0.07), (0.085, 0.27)], glow),
            ([(0.11, 0.27), (0.03, 0.36), (0.012, 0.395)], iron),
        ):
            skin, ends = blocks.turned((s, u), [(r, z + h) for r, h in rows], 6)
            into += [*skin, *ends]
        arm = [(*line.at(x, -out - 0.005), z + 0.14), (*line.at(x, -out - p["out"]), z + 0.33)]
        iron += lowroof.square_pipe(
            [(*arm[0][:2], z - 0.02), (*arm[0][:2], z + 0.40), (*arm[1][:2], z + 0.40)],
            0.025,
            line.w,
        )
    return [("iron", iron), ("lantern", glow)]
