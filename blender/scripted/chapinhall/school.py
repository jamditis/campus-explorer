"""What the parts of the music school and of the recital hall share: rectangular blocks whose walls
are told their windows by the building's own numbers, the dark red window frames, louvres, joints
in the stucco and the flared cornices.

Pure: faces are rings of (s, u, z) that look out; a part is a list of (material key, faces).
"""

import math
from itertools import pairwise

from facade import blocks, inlay, lowroof, relief
from facade.masonry import block
from facade.patchwork import Piece, arched, around, box
from facade.relief import Patch

from .sashes import band

SIDES = ("east", "north", "west", "south")  # anticlockwise as seen from above
BACK, BAR, PANE = 0.06, 0.065, 0.06  # a window's frame behind the wall, its width, its pane
JOINT = 0.016  # a joint in the stucco, as wide as deep


class Body:
    """A block between two values each of s, u and z while its walls are put together. Places along
    a wall are the frame's own: s on its east and west sides, u on the others."""

    def __init__(self, s, u, z):
        (self.s0, self.s1), (self.u0, self.u1), self.z = sorted(s), sorted(u), tuple(z)
        self.ring = [
            (self.s0, self.u0), (self.s1, self.u0), (self.s1, self.u1), (self.s0, self.u1),
        ]  # fmt: skip
        self.patches, self.inlays, self.extra = {}, {}, {}

    def line(self, side):
        return blocks.side(self.ring, SIDES.index(side))[0]

    def long(self, side):
        return blocks.side(self.ring, SIDES.index(side))[1]

    def a(self, side, places):
        """Places as the wall's `a`, from left to right as seen from outside."""
        start, way = {
            "east": (self.s0, 1), "north": (self.u0, 1),
            "west": (self.s1, -1), "south": (self.u1, -1),
        }[side]  # fmt: skip
        return tuple(sorted(way * (p - start) for p in places))

    def lay(self, side, patches):
        self.patches.setdefault(side, []).extend(patches)

    def put(self, side, places, z, d, what="wall"):
        """A rectangle of the wall at the depth `d`."""
        self.lay(side, [Patch(*self.a(side, places), *z, d, what)])

    def add(self, key, faces):
        self.extra.setdefault(key, []).extend(faces)

    def upright(self, side, place, z):
        a = self.a(side, (place,))[0]
        self.lay(side, [Patch(a - JOINT / 2, a + JOINT / 2, *z, JOINT, "wall")])

    def level(self, side, places, z):
        self.put(side, places, (z - JOINT / 2, z + JOINT / 2), JOINT)

    def window(self, side, places, z, transom=None, sill=0.04):
        self.lay(side, window(self.a(side, places), z, transom, sill))

    def arch(self, side, places, z, transom, wide, out):
        """A round-arched window with a raised band round it, in two panes."""
        (a0, a1), (z0, z1) = self.a(side, places), z
        whole = arched(a0 - wide, a1 + wide, z0, z1 + wide, 24)
        field = arched(a0, a1, z0, z1, 24)
        light = arched(a0 + BAR, a1 - BAR, transom + BAR / 2, z1 - BAR, 24)
        low = box(a0 + BAR, a1 - BAR, z0 + BAR, transom - BAR / 2)
        pieces = [Piece(r, -out, "wall") for r in band(whole, field, foot=False)]
        pieces += [Piece(r, BACK, "maroon") for r in around(field, [light, low])]
        pieces += [Piece(r, BACK + PANE, "glass") for r in (light, low)]
        self.inlays.setdefault(side, []).append((pieces, whole))

    def louvre(self, side, places, z, pitch=0.11):
        """A dark red louvre: its frame in the wall and slanted blades before the dark."""
        a, bar = self.a(side, places), 0.045
        self.lay(side, [Patch(*a, *z, 0.025, "maroon")])
        inside = a[0] + bar, a[1] - bar, z[0] + bar, z[1] - bar
        self.lay(side, [Patch(*inside, 0.13, "gutter")])
        self.add("maroon", blades(self.line(side), inside, (0.035, 0.12), pitch))

    def door(self, side, places, z, hinge):
        """A flush white steel door; its lever stands away from the end where `hinge` lies."""
        (a0, a1), bar = self.a(side, places), 0.05
        leaf = a0 + bar, a1 - bar
        self.lay(side, [Patch(a0, a1, *z, 0.03, "white")])
        self.lay(side, [Patch(*leaf, z[0], z[1] - bar, 0.045, "white")])
        near = self.a(side, (hinge,))[0] < (a0 + a1) / 2
        at = leaf[1] - 0.1 if near else leaf[0] + 0.1
        lever = (at - 0.11, at + 0.02) if near else (at - 0.02, at + 0.11)
        line, h = self.line(side), z[0] + 1.0
        self.add("zinc", block(line, (at - 0.03, at + 0.03), (0.032, 0.055), (h - 0.1, h + 0.08)))
        self.add("zinc", block(line, lever, (-0.02, 0.005), (h - 0.022, h + 0.022)))
        self.add("zinc", block(line, (at - 0.006, at + 0.006), (0.0, 0.04), (h - 0.008, h + 0.008)))

    def skin(self, side):
        line, laid = self.line(side), self.inlays.get(side, ())
        holes = [inlay.hole(ring, 0.05) for _, ring in laid]
        patches = [*self.patches.get(side, ()), *holes]
        made = relief.skin(line, (0.0, self.long(side)), self.z, patches, (True, True))
        for cut, (pieces, outline) in zip(holes, laid, strict=True):
            made = inlay.fill(line, made, cut, pieces, outline)
        return made

    def shell(self, roof=None, inset=0.3, names=None):
        """The block as one closed shell, with what stands on its walls. `names` tells what its
        walls and its flat top are made of."""
        skins = {SIDES.index(side): self.skin(side) for side in {*self.patches, *self.inlays}}
        names = {"wall": "wall_new", "dark": "roofing", **(names or {})}
        made = blocks.shell(self.ring, *self.z, skins, inset, roof)

        def key(old):
            *smooth, what = old.split()
            return " ".join([*smooth, names.get(what, what)])

        return gather([(key(k), f) for k, f in made.items()], self.extra.items())


def window(a, z, transom=None, sill=0.04):
    """The patches of a dark red window. Under the `transom` sits a sash with a frame of its own;
    `sill` is how far the ledge under the window stands out, 0 where a cornice takes its place."""
    out = [Patch(a[0], a[1], z[0] - 0.045, z[0], -sill, "wall")] if sill else []
    out += relief.window(a, z, BACK, BAR, (), () if transom is None else (transom,), PANE)
    if transom is not None:
        x0, x1, z0, z1 = a[0] + BAR, a[1] - BAR, z[0] + BAR, transom - BAR / 2
        out.append(Patch(x0, x1, z0, z1, BACK + 0.018, "maroon"))
        e = 0.05
        out.append(Patch(x0 + e, x1 - e, z0 + e, z1 - e, BACK + PANE, "glass"))
    return out


def blades(line, inside, d, pitch=0.1):
    """The slanted blades of a louvre in the opening (a0, a1, z0, z1) between two depths. Their
    ends lie in the frame, and the back edge is the higher one, so that rain runs off."""
    a0, a1, z0, z1 = inside
    n = max(1, round((z1 - z0) / pitch))
    step, out = (z1 - z0) / n, []
    for k in range(n):
        low, high = z0 + (k + 0.08) * step, z0 + (k + 0.72) * step
        out += along(line, (a0 - 0.004, a1 + 0.004), [
            (d[0], low), (d[0], low + 0.022), (d[1], high + 0.022), (d[1], high),
        ])  # fmt: skip
    return out


def along(line, a, ring):
    """A closed bar along a wall between two places; `ring` is its section of (d, z), clockwise as
    seen from the bar's right end: up the front and back over the top."""
    left, right = ([(*line.at(x, d), z) for d, z in ring] for x in a)
    n = len(ring)
    sides = [[left[k], right[k], right[(k + 1) % n], left[(k + 1) % n]] for k in range(n)]
    return [*sides, left, right[::-1]]


def flare(out, foot, edge, thick=0.06, back=0.3, top=None):
    """The section of a flared cornice for blocks.strip and blocks.loop: from the wall at the
    height `foot` it leans out to an edge `out` proud of the wall that ends at `edge`."""
    top = edge if top is None else top
    return [(-back, foot), (0.0, foot), (out, edge - thick), (out, edge), (-back, top)]


def metal(out, z0, z1, back):
    """The section of the thin metal on such an edge: down its front and `back` over its top."""
    return [(out - 0.02, z0), (out + 0.012, z0), (out + 0.012, z1), (out - back, z1),
            (out - back, z1 - 0.02), (out - 0.02, z1 - 0.02)]  # fmt: skip


def outward(points):
    """The path through points that run to the right as seen from outside."""
    ways = []
    for (s0, u0), (s1, u1) in pairwise(points):
        n = math.dist((s0, u0), (s1, u1))
        ways.append(((u1 - u0) / n, (s0 - s1) / n))
    return lowroof.bend(points, ways)


def swept(path, profile, keys):
    """The profile along the path, each of its sides with a key of its own."""
    faces, n, out = lowroof.sweep(path, profile), len(profile), {}
    for k, f in enumerate(faces[:-2]):
        out.setdefault(keys[k % n], []).append(f)
    out.setdefault(keys[0], []).extend(faces[-2:])
    return list(out.items())


def stack(rows):
    """A closed solid from rings of (s, u, z) that follow one another upward, each anticlockwise as
    seen from above: (its sides, its underside, its top)."""
    n = len(rows[0])
    sides = [
        [a[j], a[(j + 1) % n], b[(j + 1) % n], b[j]]
        for a, b in zip(rows, rows[1:], strict=False)
        for j in range(n)
    ]
    return sides, [rows[0][::-1]], [rows[-1]]


def square(s, u, z, more=0.0):
    """The ring of a rectangle at one height, `more` larger on every side."""
    (s0, s1), (u0, u1) = (min(s) - more, max(s) + more), (min(u) - more, max(u) + more)
    return [(s0, u0, z), (s1, u0, z), (s1, u1, z), (s0, u1, z)]


def gather(*parts):
    """Lists of (material key, faces) as one with each key once."""
    return [
        (key, faces)
        for key, faces in relief.merged(
            *({key: list(faces)} for part in parts for key, faces in part)
        ).items()
        if faces
    ]
