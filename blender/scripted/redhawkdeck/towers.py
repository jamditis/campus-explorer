"""Red Hawk Deck's two stair towers: closed bodies with dark windows in red frames, under tiled hip
roofs. The south-east one has a lobby at the level of the theatre's arcade, open to the deck; its
door is in way_in.py. Pure: faces are rings of (s, u, z) that look out; places along a wall are the
frame's own numbers, as in fronts.py.
"""

from facade import carved

from . import tiles
from .windows import window

LOOKS = {"south": 0, "east": 90, "north": 180, "west": 270}


def wall(t, name):
    """One side of a tower: its line, and between which two places it runs."""
    (s0, s1), (u0, u1) = t["s"], t["u"]
    face = {"south": u0, "east": s1, "north": u1, "west": s0}[name]
    return carved.Side(face, LOOKS[name]), (t["s"] if name in ("south", "north") else t["u"])


def body(t, g):
    """A tower's walls with its windows, doors and joints, the rooms cut into it and the doors in
    their walls: faces by material. Where the walls look into the deck they are bare concrete."""
    boxes = [(*b, "inside") for b in t["inside"]]
    boxes += [(t["s"], t["u"], t["z"], "wall"), *(tuple(b) for b in t["more"])]
    half, deep = g["joint"][0] / 2, g["joint"][1]
    for name in LOOKS:
        side, ends = wall(t, name)
        for z in t["joints"].get(name, []):
            boxes.append(side.box(ends, (0.0, deep), (z - half, z + half), None))
        for a, *z in t["seams"].get(name, []):
            boxes.append(side.box((a - half, a + half), (0.0, deep), z, None))
        for w in t["windows"].get(name, []):
            for z in w.get("levels", [w.get("z")]):
                boxes += window(side, {**w, "z": z}, g)
    boxes += [tuple(b) for b in t["rooms"]]
    for w in t["core"]:
        boxes += window(carved.Side(w["face"], LOOKS[w["looks"]]), w, g)
    made = carved.shell(boxes, {"inside": "inner", "lobby": "lobby"})
    floors, ceilings, walls = carved.parted(made.pop("lobby", []))
    return [*made.items(), ("slab", floors), ("lobby", [*ceilings, *walls])]


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...]"""
    out = []
    for t in plan["towers"]:
        rods = [("steel", r, foot, head) for r, foot, head in t["bars"]]
        out.append((t["name"], body(t, plan), rods))
        out.append((t["name"] + "_roof", tiles.roof(t["roof"], plan), []))
    return out
