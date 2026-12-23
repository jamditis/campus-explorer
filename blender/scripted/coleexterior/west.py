"""The west side of Cole Hall: the west wing's outer wall and the low block before it with its two
tiled porches.

Pure: a part is (label, [(material key, faces), ...], rods); a face is a ring of (s, u, z) that
looks out.
"""

from . import east, lowblock, outerwall

GREAT = 1.36  # m: half a great window and a little of the wall beside it


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...]"""
    p = plan["wall"]
    part, hall = outerwall.hall(p["hall"], plan, 1, p["foot"])
    _, rooms = outerwall.rooms(p["rooms"], plan, 1, p["foot"])
    north, step = p["hall"]["start"], p["rooms"]["start"]
    great, first = p["hall"]["great"][-1], p["rooms"]["groups"][0]["at"]

    def wing(c):
        """The places on the wing's wall where a porch roof with its middle at u = c meets plain
        wall and not a window: [(the wall's face, from, to), ...]."""
        half, r = plan["porch"]["roof"]["half"], plan["rooms"]["half"]
        if c > step[1]:
            u = north[1] - great
            return [(north[0], c + half, u + GREAT), (north[0], u - GREAT, c - half)]
        u = step[1] - first[0] + r, step[1] - first[2] - r
        return [(step[0], step[1], u[0]), (step[0], u[1], c - half)]

    return [
        *lowblock.parts(plan, wing),
        ("_wall_hall", [*hall, outerwall.letters(part, plan["letters"])], []),
        ("_wall_rooms", rooms, []),
        *((f"_east{label}", *rest) for label, *rest in east.parts(plan["east"], plan)),
    ]
