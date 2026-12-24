"""The two small porches in the corners of the south and the north front: one storey of stucco on
the building's stone base and under a stone cornice, open to the west and to their front, round a
side door. Pure; the plan tells the south one, the north one is its mirror image."""

from facade import blocks, masonry
from facade.lines import Line

from .design import DESIGN


def surround(line, o, n):
    """The jointed stones round an opening, and the stone it stands on."""
    (a0, a1), (z0, z1), lap = o["a"], o["z"], n["lap"]  # they stand a little into the opening
    a0, a1, z1 = a0 + lap, a1 - lap, z1 - lap
    w, d, gap = n["wide"], (-n["out"], 0.06), n["joint"] / 2
    out, step = [], (z1 - z0) / n["stones"]
    for k in range(n["stones"]):
        for a, b in ((a0 - w, a0), (a1, a1 + w)):
            out += masonry.block(line, (a, b), d, (z0 + k * step + gap, z0 + (k + 1) * step - gap))
    for a, b in ((a0 - w, a0 - gap), (a0 + gap, a1 - gap), (a1 + gap, a1 + w)):
        out += masonry.block(line, (a, b), d, (z1 + gap, z1 + w))
    return out


def base(n):
    """The base round the porch, from the building's own up to the stones of its open front:
    {material key: faces}."""
    s0, u1, (s, u) = n["s"][0], n["u"][1], n["meets"]
    (a0, a1), wide = n["front"]["a"], n["surround"]["wide"]
    out = {}
    for path in ([(s, u1), (s0, u1), (s0, u1 - a0 + wide)], [(s0, u1 - a1 - wide), (s0, u)]):
        for key, what in (("base", "base"), ("cap", "stone"), ("rim", "pale")):
            out.setdefault(what, []).extend(blocks.strip(path, DESIGN[key]))
    return out


def porch(n):
    (s0, s1), (u0, u1), (z0, z1), t = n["s"], n["u"], n["z"], n["thick"]
    west, front = Line((s1, u1), 180), Line((s0, u1), 270)
    wall, pale = [], []
    for line, span, o in ((west, (0.0, s1 - s0), n["west"]), (front, (t, u1 - u0), n["front"])):
        hole = masonry.flat(*o["a"], o["z"][1], None if o.get("door") else o["z"][0])
        wall += masonry.wall(line, span, (z0, z1), t, [hole])
        pale += surround(line, o, n["surround"])
    inner = [(s0 + t - 0.05, u0), (s1, u0), (s1, u1 - t + 0.05), (s0 + t - 0.05, u1 - t + 0.05)]
    wall += masonry.prism(inner, n["ceiling"], z1 - 0.02)
    path = [(s1, u1), (s0, u1), (s0, u0)]
    stone = blocks.strip(path, n["cornice"])
    lid = [(s0 + 0.1, u0), (s1, u0), (s1, u1 - 0.1), (s0 + 0.1, u1 - 0.1)]
    deck = masonry.prism(lid, z1 - 0.1, n["roof"])
    floor = masonry.prism(
        [(s0 + 0.02, u0 + 0.05), (s1, u0 + 0.05), (s1, u1 - 0.02), (s0 + 0.02, u1 - 0.02)],
        z0 + 0.1,
        n["floor"],
    )
    made = base(n)
    made["pale"] += pale
    made["stone"] += stone
    return {"wall": wall, "deck": deck, **made}, floor


def mirrored(faces, at):
    return [[(at - s, u, z) for s, u, z in reversed(ring)] for ring in faces]


def parts(plan):
    out = []
    for name, more in plan["porches"].items():
        made, floor = porch({**plan["porch"], **more})
        if "mirror" in more:
            made = {k: mirrored(f, more["mirror"]) for k, f in made.items()}
            floor = mirrored(floor, more["mirror"])
        out.append(("_" + name, list(made.items()), []))
        out.append((f"_{name}_floor_UNVERIFIED", [("floor", floor)], []))
    return out
