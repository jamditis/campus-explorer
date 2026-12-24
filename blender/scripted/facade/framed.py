"""A window in a flat raised surround, for walls that have many of the same: its patches on a
wall of mass.py or outline.py. Pure; the numbers `n` are those of one window for the whole
building: how wide (`side`), high (`head`, `sill`) and `proud` the surround is, how far `back` the
frame lies behind the wall, the `bar`, the way `deep` from the frame to the pane, and the materials
`trim`, `frame` and `pane`; a `post` makes the uprights between two sashes wider than the bars."""


def surround(body, side, places, z, n, foot=None):
    """The flat band round an opening; `foot` in place of `sill` is how far it reaches down."""
    (p0, p1), (z0, z1) = places, z
    low = n["sill"] if foot is None else foot
    around = (p0 - n["side"], p1 + n["side"]), (z0 - low, z1 + n["head"])
    body.patch(side, *around, -n["proud"], n["trim"])


def window(body, side, places, z, n, lites=(2, 3), foot=None):
    """A window between two `places` and two heights, `lites` panes across and up in equal parts,
    in its surround."""
    surround(body, side, places, z, n, foot)
    (p0, p1), (z0, z1), (across, up) = places, z, lites
    posts = [p0 + (p1 - p0) * i / across for i in range(1, across)]
    rails = [z0 + (z1 - z0) * i / up for i in range(1, up)]
    body.window(side, places, z, n, posts, rails)
    if "post" in n:
        for p in posts:
            upright = p - n["post"] / 2, p + n["post"] / 2
            body.patch(side, upright, (z0 + n["bar"], z1 - n["bar"]), n["back"], n["frame"])


def louvre(body, side, places, z, n, blades, foot=None):
    """A louvre in the same surround: `blades` = how many slats lie one over the other."""
    surround(body, side, places, z, n, foot)
    body.patch(side, places, z, n["back"], n["frame"])
    (p0, p1), (z0, z1), b = places, z, n["bar"]
    pitch = (z1 - z0 - 2 * b) / blades
    for i in range(blades):
        low = z0 + b + i * pitch
        body.patch(side, (p0 + b, p1 - b), (low, low + 0.45 * pitch), n["back"] + n["deep"],
                   n["pane"])  # fmt: skip
