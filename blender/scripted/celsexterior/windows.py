"""The building's window as patches for relief.py: a red-brown frame in a reveal, two lights beside
a wide post, thin glazing bars, a flat raised surround with a drip line over it, a cast stone sill.
Pure; places are the wall's own `a` and `z`.

`g` holds the unit once for the whole building: how far the frame lies `back`, how wide its `bar`,
the middle `post` and the glazing `bead` are, how far the panes lie behind it (`deep`), the
`surround` as (width at the sides, over the head, out), the `drip` as (height, out, how much longer
at each end) and the `sill` as its tiers from the top down, each like the drip. `panel` is how deep
the sunk panels between two storeys lie and how wide the bevel at their edge is.
"""

from facade import moulding
from facade.relief import Patch


def lights(a, z, g, across, rows, near=False):
    """The frame of one window with `across` lights and `rows` panes over each other in each. The
    glazing bars stand before the glass only where a visitor comes `near`; higher up they lie in
    it."""
    (a0, a1), (z0, z1), bar, back = a, z, g["bar"], g["back"]
    out = [Patch(a0, a1, z0, z1, back, "frame")]
    step, half, deep = (a1 - a0) / across, g["bead"] / 2, back + g["deep"]
    high = (z1 - z0 - 2 * bar + g["bead"]) / rows
    for i in range(across):
        left = a0 + i * step + (g["post"] / 2 if i else bar)
        right = a0 + (i + 1) * step - (g["post"] / 2 if i < across - 1 else bar)
        out.append(Patch(left, right, z0 + bar, z1 - bar, deep, "glass"))
        for j in range(1, rows):
            mid = z0 + bar - half + j * high
            out.append(Patch(left, right, mid - half, mid + half, back if near else deep, "frame"))
    return out


def surround(a, z, g):
    """The raised field round an opening and the drip line over it."""
    (a0, a1), (z0, z1) = a, z
    side, over, out = g["surround"]
    tall, proud, longer = g["drip"]
    top = z1 + over
    return [
        Patch(a0 - side, a1 + side, z0, top, -out, "wall"),
        Patch(a0 - side - longer, a1 + side + longer, top - tall, top, -proud, "wall"),
    ]


def sill(a, z, g):
    """The sill under a window or under several that share it."""
    out = []
    for tall, proud, longer in g["sill"]:
        out.append(Patch(a[0] - longer, a[1] + longer, z - tall, z, -proud, "pale"))
        z -= tall
    return out


def panels(spans, under):
    """The panels under the windows of a group: one as wide as each, or one across them all."""
    return [(spans[0][0], spans[-1][1])] if under.get("whole") else spans


def bevels(line, spans, under, g):
    """The slanting edges of those panels, from the raised field down to the sunk one."""
    n, (z0, z1), out = g["panel"], under["panel"], []
    front, back = 0.004 - g["surround"][2], n["deep"] + 0.006
    section = [(front, 0.004), (back, -n["bevel"]), (back, 0.004)]
    for a0, a1 in panels(spans, under):
        path = [(a0, z0), (a0, z1), (a1, z1), (a1, z0)]
        out += moulding.along(line, path, section, closed=True)
    return out


def group(spans, z, g, across=2, rows=4, joined=False, sills=True, near=False, under=None):
    """Neighbouring windows at the same height, given as their spans along the wall, over one sill.
    With `joined` one surround holds them all. `near` is that of `lights`. With `under` the raised
    field runs on below the windows down to its `foot`, round the sunk panels of `panels`."""
    out, whole = [], (spans[0][0], spans[-1][1])
    for a in [whole] if joined else spans:
        out += surround(a, (under["foot"] if under else z[0], z[1]), g)
    for a in panels(spans, under) if under else ():
        out.append(Patch(*a, *under["panel"], g["panel"]["deep"], "wall"))
    if sills:
        out += sill(whole, z[0], g)
    for a in spans:
        out += lights(a, z, g, across, rows, near)
    return out
