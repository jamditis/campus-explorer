"""Windows with double-hung sashes as patches for relief.py: a frame in a recess, an upper and a
lower pane in each light, the white grille on them, and round the opening a flat raised surround on
a sill that stands further out. Pure; places are the wall's own `a` and `z`.

`g` gives the unit once for a whole building: how far the frame lies `back` from the wall, how wide
its `bar` is, how far the panes lie behind it (`deep`), the `surround` as (width, out), the `sill`
as (height, out, how much longer at each end) and the `grille` as (width, lights across, lights up).
"""

from .masonry import block
from .relief import Patch


def lights(kind, middle, kinds):
    """The openings of a window about `middle`, each as (its span, the spans of its sashes).
    `kinds` lists a kind's own openings: a pair of single windows has two that share one surround
    and one sill."""
    return [
        ((middle + a, middle + b), [(middle + v, middle + w) for v, w in sashes])
        for (a, b), sashes in kinds[kind]
    ]


def patches(openings, z, g, face=0.0, near=False, trim=True, sill=True, what="wall"):
    """The patches of one window in the height `z` of a wall that stands `face` behind the drawn
    one. `near` is for a window that people walk past: its panes lie behind the frame and carry the
    grille. Later patches lie over earlier ones, so these go in after the wall's own."""
    (z0, z1), out = z, []
    a0, a1 = openings[0][0][0], openings[-1][0][1]
    if trim:
        wide, proud = g["surround"]
        out.append(Patch(a0 - wide, a1 + wide, z0, z1 + wide, face - proud, what))
    if trim and sill:
        tall, proud, longer = g["sill"]
        out.append(Patch(a0 - longer, a1 + longer, z0 - tall, z0, face - proud, what))
    back, bar, half = face + g["back"], g["bar"], g["bar"] / 2
    deep, middle = g["deep"] if near else 0.0, z0 + g.get("rail", 0.5) * (z1 - z0)
    for span, sashes in openings:
        out.append(Patch(*span, z0, z1, back, g["frame"]))
        for a in sashes:
            for h in ((z0 + bar, middle - half), (middle + half, z1 - bar)):
                out.append(Patch(*a, *h, back + deep, g["pane"]))
                out += _grille(a, h, back + deep, g["grille"]) if near else []
    return out


def _grille(a, z, d, n):
    """Thin white bars in the plane of a pane: they part it into lights across and up."""
    wide, across, up = n
    h, bars = wide / 2, []
    for k in range(1, across):
        v = a[0] + k * (a[1] - a[0]) / across
        bars.append(Patch(v - h, v + h, *z, d, "grille"))
    for k in range(1, up):
        v = z[0] + k * (z[1] - z[0]) / up
        bars.append(Patch(*a, v - h, v + h, d, "grille"))
    return bars


def proud(line, openings, z, g):
    """The same window as closed bodies on a wall that has no opening for it, for a front that no
    photograph shows: {what: faces}. Frame and panes stand a little out."""
    out = {g["frame"]: [], g["pane"]: []}
    for span, sashes in openings:
        out[g["frame"]] += block(line, span, (-0.035, 0.05), z)
        for a in sashes:
            out[g["pane"]] += block(line, a, (-0.055, -0.01), (z[0] + g["bar"], z[1] - g["bar"]))
    return out
