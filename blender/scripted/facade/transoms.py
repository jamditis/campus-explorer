"""Metal windows with a transom lite over the sash, as patches for relief.py: one light or several
between posts, a sill that stands out, and round the opening a flat raised surround that ends at
the sill. Pure; places are the wall's own `a` and `z`.

`g` gives the unit once for a whole building: how far the frame lies `back` from the wall, how wide
its `bar`, its `post` and its `rail` are, how far the rail's middle lies under the head
(`transom`), how far the panes lie behind the frame (`deep`), how wide the lower sash's own frame
shows beside its pane (`sash`; the `bar` where it is not given), the `sill` as (height, out, how
much longer at each end) and the `surround` as (width, out).
"""

from .mass import upright
from .relief import Patch


def patches(a, z, g, lights=1, surround=False, what="trim", face=0.0, panes=None):
    """The patches of one window between two values of `a`; `z` are the sill's foot and the head.
    `face` is how far behind the drawn wall the wall stands there. `panes` says for each light
    what shows in its transom and in its sash, where a blind hangs behind the glass. Later patches
    lie over earlier ones, so these go in after the wall's own."""
    (a0, a1), (z0, z1), out = a, z, []
    tall, proud, longer = g["sill"]
    back, bar, half, low = face + g["back"], g["bar"], g["rail"] / 2, z0 + tall
    if surround:
        wide, stands = g["surround"]
        out.append(Patch(a0 - wide, a1 + wide, low, z1 + wide, face - stands, what))
    out.append(Patch(a0, a1, low, z1, back, "bronze"))
    out.append(Patch(a0 - longer, a1 + longer, z0, low, face - proud, "bronze"))
    middle, step, sash = z1 - g["transom"], (a1 - a0) / lights, g.get("sash", bar)
    for k in range(lights):
        left = a0 + k * step + (g["post"] / 2 if k else bar)
        right = a0 + (k + 1) * step - (g["post"] / 2 if k < lights - 1 else bar)
        more = sash - bar
        over, under = panes[k] if panes else ("glass", "glass")
        lower = Patch(left + more, right - more, low + sash, middle - half, back, under)
        out += [lower, Patch(left, right, middle + half, z1 - bar, back, over)]
        for pane in out[-2:]:
            pane.d += g["deep"]
    return out


def arched(line, a, head, rise, deep, parts=5):
    """What makes the square head of an opening a flat arch: two closed corners of wall that fill
    it `deep` from the wall's face; the arch falls by `rise` from its crown to the jambs."""
    (a0, a1), half = a, (a[1] - a[0]) / 2
    radius = (half * half + rise * rise) / (2 * rise)
    middle, out = (a0 + a1) / 2, []

    def level(x):
        return head - radius + (radius * radius - (x - middle) ** 2) ** 0.5

    for side in (a0, a1):
        curve = [side + (middle - side) * k / parts for k in range(parts + 1)]
        ring = [(x, level(x)) for x in curve] + [(side, head)]
        out += upright(line, ring if side == a0 else ring[::-1], (0.0, deep))
    return out
