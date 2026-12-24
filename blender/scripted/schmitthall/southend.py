"""The block at the south end of Schmitt Hall, where the bridge to Finley Hall arrives, with the
door under that bridge. Its roof is in roof.py. Pure: a part is (label, [(material key, faces),
...], rods); a face is a ring of (s, u, z) that looks out."""

from facade import blocks, masonry, patchwork
from facade.patchwork import Piece, box

from . import bays, letters, walls


def niche(d):
    """The door, and the bare niche in the wall that it stands in."""
    return d, [Piece(box(-d["half"], d["half"], *d["z"]), d["niche"], "wall")]


def door(front, d):
    """The door as a block of its own: its frame, its leaves and a threshold."""
    (z0, z1), h, low = d["z"], d["half"], d["z"][0] + 0.02
    made = walls.leaves(d | {"z": [low, z1], "back": 0.0})
    made.append(Piece(box(-h, h, z0, low), 0.0, "black"))
    a, b = d["at"] - h, d["at"] + h
    ring = [front.at(a, d["back"]), front.at(b, d["back"])]
    ring += [front.at(b, d["niche"]), front.at(a, d["niche"])]
    line, _ = blocks.side(ring, 0)
    leaves = walls.stitched({0: patchwork.skin(line, bays.moved(made, h))}, ring)
    block = blocks.shell(ring, z0, z1, leaves)
    block["black"] += [*block.pop("wall"), *block.pop("dark")]
    return block


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...]"""
    ring, v, d = [tuple(p) for p in plan["ring"]], plan["heights"], plan["door"]
    front, _ = blocks.side(ring, 0)
    skins = {}
    for k in plan["jointed"]:
        line, long = blocks.side(ring, k)
        made = walls.jointed(v, long, plan["levels"], *([] if k else niche(d)))
        skins[k] = patchwork.skin(line, made)
    body = blocks.shell(ring, v["foot"], v["top"], walls.stitched(skins, ring))
    body["wall"] += body.pop("dark")
    a, b = (front.at(d["at"] + e * (d["half"] + walls.SHY)) for e in (-1, 1))
    stone, cap = [], []
    for path in ([(-1.03, ring[0][1]), ring[0], a], [b, ring[1], (0.3, ring[1][1])]):
        one, two = walls.stones(path, plan["base"])
        stone, cap = stone + one, cap + two
    t, c, name, lamps = plan["letters"], plan["sconces"], [], {"red": [], "lamp_glass": []}
    for text, u in zip(t["text"], t["u"], strict=True):
        at = tuple(ring[0][1] - x for x in u)
        name += letters.word(front, at, t["z"], t["off"], text, t["gap"])
    for u in c["u"]:
        m, h, (z0, z1) = ring[0][1] - u, c["wide"] / 2, c["z"]
        glass = (m - h + 0.012, m + h - 0.012), (0.01 - c["out"], 0.01), (z0 + 0.03, z1 - 0.03)
        lamps["lamp_glass"] += masonry.block(front, *glass)
        for z in ((z0, z0 + 0.03), (z1 - 0.03, z1)):
            lamps["red"] += masonry.block(front, (m - h, m + h), (-c["out"], 0.01), z)
    return [
        ("", list(body.items()), []),
        ("_base", [("stone", stone), ("cap", cap)], []),
        ("_door_UNVERIFIED", list(door(front, d).items()), []),
        ("_letters_UNVERIFIED", [("black", name), *lamps.items()], []),
    ]
