"""What the library's modules share: walls told in the building's own numbers, the boxes that make
a part, and the parts cut off where no photograph shows them. Pure.

The frame: s runs north along the east front, u west into the building, z is NAVD88. A box is
(s, u, z, material key), as in facade/carved.py.
"""

from facade.carved import Side, shell

FAR = 200.0
LINED = {"inside": "lining"}  # the air of a room, and what its walls show to it
HEADING = {"east": 0, "north": 90, "west": 180, "south": 270}


class Front:
    """A wall that looks `way`, its face at `face`: u for an east or west wall, s for the others.
    Places along it are the frame's own (s or u); `right` is the way that grows to the right as
    seen from outside."""

    def __init__(self, way, face):
        self.way, self.face = way, face
        self.side = Side(face, HEADING[way])
        self.right = 1 if way in ("east", "north") else -1

    def box(self, places, d, z, what):
        return self.side.box(places, d, z, what)

    def off(self, left, a, d, z, what):
        """A box between two distances to the right of `left`."""
        return self.box([left + self.right * v for v in a], d, z, what)


def rooms(plan):
    """The rooms of the first level, cut out of the solid block (`rooms`: boxes of s, u and z): the
    windows show from inside too. blender/scripted/libraryinside/ has what stands in them."""
    return [(*(tuple(r[k]) for k in "suz"), "inside") for r in plan.get("rooms", [])]


def outside(zone):
    """Air round a zone: what is left of any boxes is only what lies in it."""
    out, whole = [], [(-FAR, FAR)] * 3
    for k, axis in enumerate("suz"):
        low, high = zone[axis]
        for span in ((whole[k][0], low), (high, whole[k][1])):
            out.append((*whole[:k], span, *whole[k + 1 :], None))
    return out


def split(boxes, zones, label, extra=()):
    """The boxes as one closed part, and each zone that no photograph shows as a part of its own:
    [(label, [(key, faces), ...], rods), ...]. `extra` are closed (key, faces) of the first part."""
    gaps = [(tuple(z["s"]), tuple(z["u"]), tuple(z["z"]), None) for z in zones]
    out = [(label, [*shell([*boxes, *gaps], LINED).items(), *extra], [])]
    for z in zones:
        held = shell([*boxes, *outside({k: z.get(k, (-FAR, FAR)) for k in "suz"})], LINED)
        out.append((f"_{z['name']}_UNVERIFIED", list(held.items()), []))
    return out
