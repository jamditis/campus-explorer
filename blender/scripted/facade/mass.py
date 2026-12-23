"""A plain block that is told its windows by the frame's own numbers: s on the walls that look east
and west, u on the others. Pure; faces are rings of (s, u, z) that look out."""

from . import blocks, inlay, relief
from .relief import Patch

SIDES = {"east": 0, "north": 1, "west": 2, "south": 3}


class Mass:
    """A closed block between two values each of s, u and z, with patches on its walls. A patch
    stays clear of the wall's ends; depths count from the wall's face, a minus stands out."""

    def __init__(self, s, u, z):
        (s0, s1), (u0, u1) = s, u
        self.ring, self.z = [(s0, u0), (s1, u0), (s1, u1), (s0, u1)], tuple(z)
        self.starts = {"east": (s0, 1), "north": (u0, 1), "west": (s1, -1), "south": (u1, -1)}
        self.patches, self.inlays = {}, {}

    def line(self, side):
        return blocks.side(self.ring, SIDES[side])[0]

    def a(self, side, *places):
        """Places on a wall as values of the line's `a`, from left to right."""
        start, sign = self.starts[side]
        return tuple(sorted(sign * (v - start) for v in places))

    def patch(self, side, places, z, d, what):
        self.patches.setdefault(side, []).append(Patch(*self.a(side, *places), *z, d, what))

    def window(self, side, places, z, g, posts=(), rails=(), fill=None):
        """A window: `g` has its `back` and `bar`, the pane's way behind the bars `deep`, and the
        materials `frame` and `pane`. `fill` gives panes, counted from the left and from below,
        another material."""
        half, bar, fill = g["bar"] / 2, g["bar"], fill or {}
        (a0, a1), (z0, z1) = self.a(side, *places), z
        self.patches.setdefault(side, []).append(Patch(a0, a1, z0, z1, g["back"], g["frame"]))
        across = [a0 + bar - half, *self.a(side, *posts), a1 - bar + half]
        up = [z0 + bar - half, *sorted(rails), z1 - bar + half]
        for i, (x, y) in enumerate(zip(across, across[1:], strict=False)):
            for j, (h, k) in enumerate(zip(up, up[1:], strict=False)):
                what = fill.get((i, j), g["pane"])
                pane = Patch(x + half, y - half, h + half, k - half, g["back"] + g["deep"], what)
                self.patches[side].append(pane)

    def leaf(self, side, places, z, g, lights):
        """A door leaf in an opening: a stile round `lights`, pairs of heights with glass."""
        (a0, a1), back = self.a(side, *places), g["back"] + g["step"]
        self.patches.setdefault(side, []).append(Patch(a0, a1, *z, back, g["leaf"]))
        for h in lights:
            pane = Patch(a0 + g["stile"], a1 - g["stile"], *h, back + g["deep"], g["pane"])
            self.patches[side].append(pane)

    def inlay(self, side, pieces, outline, edge=0.05):
        """Pieces of any outline that fill `outline`; both in (a, z) of the wall's line."""
        self.inlays.setdefault(side, []).append((pieces, outline, edge))

    def faces(self, wall="wall", top="roof", inset=0.4, roof=None):
        """{material key: faces}; `roof` and `inset` as in blocks.shell."""
        skins = {}
        for side in {*self.patches, *self.inlays}:
            k, inlays = SIDES[side], self.inlays.get(side, ())
            line, long = blocks.side(self.ring, k)
            holes = [inlay.hole(outline, edge) for _, outline, edge in inlays]
            made = relief.skin(line, (0.0, long), self.z, [*self.patches.get(side, ()), *holes])
            for cut, (pieces, outline, _) in zip(holes, inlays, strict=True):
                made = inlay.fill(line, made, cut, pieces, outline)
            skins[k] = made
        names = {"wall": wall, "round wall": "round " + wall, "dark": top}
        made = blocks.shell(self.ring, *self.z, skins, inset, roof)
        return relief.merged(*({names.get(k, k): faces} for k, faces in made.items()))


def upright(line, ring, d):
    """A closed slab with the elevation `ring`, anticlockwise points (a, z), between two depths
    `d` of the wall `line`."""
    front, back = ([(*line.at(a, v), z) for a, z in ring] for v in d)
    n = len(ring)
    rim = [[front[i], back[i], back[(i + 1) % n], front[(i + 1) % n]] for i in range(n)]
    return [front, back[::-1], *rim]


def extruded(section, s):
    """A closed bar along s whose cross-section is an anticlockwise ring of (u, z): (its sides, one
    for each edge of the section, and its two ends)."""
    low, high = ([(v, u, z) for u, z in section] for v in s)
    n = len(section)
    sides = [[low[i], low[(i + 1) % n], high[(i + 1) % n], high[i]] for i in range(n)]
    return sides, [low[::-1], high]
