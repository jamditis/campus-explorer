"""The plainer halls behind the front: blocks with flat roofs, each a closed shell over its outline,
with bands of windows between thin white posts, and the columns under the east strips. A block with
rooms in it is hollow at their storey: a base, a lid and thin walls. Pure."""

import math

from facade import blocks, masonry, relief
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


def _reach(line, at):
    """Where along a wall two points lie."""
    return tuple(sorted(line.reach(p)[0] for p in at))


def _posts(a, pitch, bar):
    """The middles of the posts between a window's sides, about `pitch` apart."""
    n = max(1, round((a[1] - a[0] - bar) / pitch))
    return [a[0] + bar / 2 + (a[1] - a[0] - bar) / n * i for i in range(1, n)]


def _bands(ring, block, g):
    """{side: skin} for the sides of a block that have a band of windows. Those one sees through
    (`open`) stand in the walls of a hollow."""
    sides, skins = {}, {}
    for w in block.get("windows", ()):
        if w.get("open"):
            continue
        sides.setdefault(w["side"], []).append(w)
    for k, windows in sides.items():
        line, long = blocks.side(ring, k)
        patches = []
        for w in windows:
            a0, a1 = _reach(line, w["at"])
            posts = _posts((a0, a1), w["pitch"], g["bar"])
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


def hollow(block, g):
    """A block with rooms at one storey, `hollow`: solid under and over it, and at it only walls,
    `wall` thick, along `sides` (a side, or {"side", "at": two points on it, "z": from and to}); the
    other sides lead into the next block's rooms. `openings` go through the walls: {"side", "at",
    "z"}."""
    h, ring = block["hollow"], outline(block)
    (z0, z1), (foot, top), d = h["z"], block["z"], (0.0, h["wall"])
    made = shell({"ring": ring, "z": [foot, z0], "top": block.get("top", "deck")}, {})
    lid = block | {"ring": ring, "z": [z1, top]}
    made += shell(lid, _bands(ring, lid, g))
    holes = [*h.get("openings", ()), *(w for w in block.get("windows", ()) if w.get("open"))]
    for one in h["sides"]:
        one = one if isinstance(one, dict) else {"side": one}
        line, long = blocks.side(ring, one["side"])
        start, end = _reach(line, one["at"]) if "at" in one else (0.0, long)
        low, high = one.get("z", (z0, z1))
        for n in sorted(
            (n for n in holes if n["side"] == one["side"]), key=lambda n: _reach(line, n["at"])
        ):
            a, z = _reach(line, n["at"]), n["z"]
            if a[0] > start:
                made.append(("wall", masonry.block(line, (start, a[0]), d, (low, high))))
            made += [
                ("wall", masonry.block(line, a, d, s))
                for s in ((low, z[0]), (z[1], high))
                if s[1] > s[0]
            ]
            if "pitch" in n:
                posts = _posts(a, n["pitch"], g["bar"])
                back = g["back"], g["back"] + g["deep"]
                bars = masonry.frame(line, (*a, *z), back, g["bar"], posts, n.get("rails", ()))
                made += [("white", bar) for bar in bars]
            start = a[1]
        made.append(("wall", masonry.block(line, (start, end), d, (low, high))))
    return made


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
        if "hollow" in block:
            faces = hollow(block, plan["windows"])
        else:
            faces = shell(block, _bands(outline(block), block, plan["windows"]))
        faces += edges(block)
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
