"""The way from the theatre's south arcade into Red Hawk Deck: the frame of the glass door with its
sidelight in the stair tower's east wall, the name over it, and what stands in the lobby behind it.
The door's leaf is in the plan's `doors`, made by building.door_leaves; the lobby itself is cut out
of the tower in towers.py. Pure; places along a wall are the frame's own s or u.
"""

from facade import blocks, carved

from . import signs
from .windows import panes


def frame(d):
    """The door's white frame and its sidelight as one closed shell; the metal sill."""
    side, (u0, u1), (z0, z1) = carved.Side(d["face"], 90), d["at"], d["z"]
    bar, half, deep = d["frame"], d["mullion"] / 2, d["deep"]
    boxes = [side.box((u0, u1), deep, (z0, z1), "pale")]
    light, door = (u0 + bar, d["split"] - half), (d["split"] + half, u1 - bar)
    boxes.append(side.box(door, deep, (z0, z1 - bar), None))
    low, high = (z0 + v for v in d["rail"])
    middle = sum(deep) / 2
    for z in ((z0 + d["sill"], low), (high, z1 - bar)):
        boxes.append(side.box(light, deep, z, None))
        boxes.append(side.box(light, (middle - 0.01, middle + 0.01), z, "glass"))
    step = blocks.box(
        (d["face"] - 0.3, d["face"] + 0.02), (u0 + 0.01, u1 - 0.01), (z0 - 0.05, z0 + 0.004)
    )
    return [*carved.shell(boxes).items(), ("steel", step)]


def letters(d):
    """The name over the door and the fine joint over that."""
    line, t, top = carved.Side(d["face"], 90).line, d["letters"], d["z"][1]
    z = top + t["over"], top + t["over"] + t["high"]
    middle = sum(d["at"]) / 2 + t["right"]
    return signs.sign(line, t["text"], middle, z, t["wide"], (0.0, 0.016))


def windows(plan):
    """The tower's windows as the lobby shows them: pale panes between red bars. The dark glass of
    the outside is for people in the street, and nobody looks in here through a wall."""
    out = {}
    for w in plan["windows"]:
        side = carved.Side(plan["window"]["face"], 180)
        thick, pane = plan["window"]["thick"], plan["window"]["pane"]
        boxes = [side.box(w["at"], (0.0, thick), w["z"], "maroon")]
        for a, b, *z, _ in panes(w, plan):
            boxes.append(side.box((a, b), (0.0, pane), z, None))
            boxes.append(side.box((a, b), (pane, thick), z, "daylight"))
        for key, faces in carved.shell(boxes).items():
            out.setdefault(key, []).extend(faces)
    return list(out.items())


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...]"""
    d = plan["door"]
    things = {}
    for what, s, u, z in plan["things"]:
        things.setdefault(what, []).extend(blocks.box(s, u, z))
    return [
        ("_door", [*frame(d), ("shade", letters(d))], []),
        ("_lobby_UNVERIFIED", [*windows(plan), *things.items()], []),
    ]
