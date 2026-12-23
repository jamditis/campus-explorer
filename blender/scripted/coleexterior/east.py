"""The east wing's outer wall: the west one turned round, with the door COLE HALL in it.

Pure: a part is (label, [(material key, faces), ...], rods).
"""

from . import capitals, outerwall, sidedoor


def parts(p, plan):
    """`p` are the numbers of this wall, `plan` those that both outer walls share."""
    foot, v = p["foot"], p["door"]
    part, hall = outerwall.hall(p["hall"], plan, -1, foot, v)
    south, rooms = outerwall.rooms({**p["rooms"]}, plan, -1, foot)
    c = part.a(v["at"])
    more, rods = sidedoor.fittings(part.line, c, v)
    sidedoor.boxes(more, part.line, 0.0, [[k, part.a(a), *w] for k, a, *w in p["hall"]["boxes"]])
    sidedoor.boxes(more, south.line, 0.0, [[k, south.a(a), *w] for k, a, *w in p["rooms"]["boxes"]])
    sign = p["sign"]
    a, h = part.a(sign["at"]), sign["half"]
    word = capitals.word(part.line, sign["text"], (a - h, a + h), sign["z"], sign["out"])
    return [
        ("_wall_hall", [*hall, outerwall.letters(part, {**plan["letters"], **p["letters"]})], []),
        ("_wall_rooms", rooms, []),
        ("_door", [*more.items(), ("wall", word)], rods),
    ]
