"""The plainer halls behind the front: blocks with flat roofs, each a closed shell over its outline,
with bands of windows between thin white posts, and the columns under the east strips. Pure."""

import math

from facade import blocks, relief
from facade.masonry import prism


def outline(block):
    """The block's ring; an {"arc"} between two of its corners becomes a run of points."""
    out = []
    for p in block["ring"]:
        if "arc" not in p:
            out.append(tuple(p))
            continue
        (s, u), r = p["arc"], p["radius"]
        n, (a0, a1) = p["parts"], p["bearings"]
        turns = [math.radians(a0 + (a1 - a0) * i / n) for i in range(n + 1)]
        out += [(s + r * math.cos(t), u + r * math.sin(t)) for t in turns]
    return out


def _bands(ring, block, g):
    """{side: skin} for the sides of a block that have a band of windows."""
    sides, skins = {}, {}
    for w in block.get("windows", ()):
        sides.setdefault(w["side"], []).append(w)
    for k, windows in sides.items():
        line, long = blocks.side(ring, k)
        patches = []
        for w in windows:
            a0, a1 = sorted(line.reach(p)[0] for p in w["at"])
            n = max(1, round((a1 - a0 - g["bar"]) / w["pitch"]))
            step = (a1 - a0 - g["bar"]) / n
            posts = [a0 + g["bar"] / 2 + step * i for i in range(1, n)]
            patches += relief.window(
                (a0, a1), w["z"], g["back"], g["bar"], posts, w.get("rails", ()), g["deep"]
            )
        skin = relief.skin(line, (0.0, long), block["z"], patches)
        skins[k] = {{"maroon": "white"}.get(key, key): faces for key, faces in skin.items()}
    return skins


def shell(block, skins):
    """A block's faces: [(material key, faces)]. `skins` are its sides with openings."""
    ring = outline(block)
    made = blocks.shell(ring, *block["z"], skins, block.get("inset", 0.3), block.get("roof"))
    names = {"wall": block.get("wall", "wall"), "dark": block.get("top", "deck")}
    return [(names.get(key, key), faces) for key, faces in made.items()]


def edges(block):
    """The thin metal edge along the open sides of a flat roof."""
    n, faces = block.get("edge"), []
    if not n:
        return []
    top = block["z"][1]
    ring = [(-n["in"], top - 0.04), (-0.02, top - 0.04), (-0.02, top - n["high"])]
    ring += [(0.025, top - n["high"]), (0.025, top + 0.02), (-n["in"], top + 0.02)]
    for path in n["paths"]:
        faces += blocks.strip([tuple(p) for p in path], ring)
    return [(n["what"], faces)]


def columns(n):
    h, faces = n["half"], []
    for s, u in n["at"]:
        faces += prism([(s - h, u - h), (s + h, u - h), (s + h, u + h), (s - h, u + h)], *n["z"])
    return [("white", faces)]


def parts(plan):
    out = []
    for block in plan["blocks"]:
        faces = [*shell(block, _bands(outline(block), block, plan["windows"])), *edges(block)]
        if "brick" in block:
            n = block["brick"]
            path, z = [tuple(p) for p in n["path"]], n["z"]
            ring = [(-0.05, z[0]), (n["out"], z[0]), (n["out"], z[1]), (-0.05, z[1])]
            faces.append(("brick", blocks.strip(path, ring)))
        for n in block.get("seams", ()):  # tarred joints between the parts of the roof
            faces.append(
                ("patch", blocks.box(n["s"], n["u"], (block["roof"] - 0.03, block["roof"] + 0.02)))
            )
        if "columns" in block:
            faces += columns(block["columns"])
        out.append((block["label"], faces, []))
    return out
