"""A swinging glass door leaf as a body with two faces: a frame of stiles and rails round its pane,
a bar to push across it and a bow to pull on the outside. Pure; places are (a, d, z), `a` from the
hinge to the free edge and `d` into the building from the wall line of the leaf."""


def _box(a, d, z):
    (a0, a1), (d0, d1), (z0, z1) = a, d, z
    c = [(x, y, h) for h in (z0, z1) for x, y in ((a0, d0), (a1, d0), (a1, d1), (a0, d1))]
    rings = (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7), (3, 2, 1, 0)
    return [[c[i] for i in r] for r in rings]


def leaf(wide, z0, z1, back, n):
    """{"frame", "glass", "steel": faces} of a leaf `wide` across whose pane lies `back` behind
    the wall line. `n` has the widths of the stiles (`stile`), of the rail at the head (`top`) and
    at the floor (`foot`), the thickness, and over the leaf's lower edge the height of the bar
    (`bar`) and the two ends of the bow (`pull`)."""
    e, d = n["stile"], (back - n["thick"] / 2, back + n["thick"] / 2)
    frame = [*_box((0, e), d, (z0, z1)), *_box((wide - e, wide), d, (z0, z1))]
    frame += _box((e, wide - e), d, (z1 - n["top"], z1))
    frame += _box((e, wide - e), d, (z0, z0 + n["foot"]))
    low, high = z0 + n["foot"], z1 - n["top"]
    glass = [[(e, back, low), (wide - e, back, low), (wide - e, back, high), (e, back, high)]]
    bar, (p0, p1) = z0 + n["bar"], (z0 + h for h in n["pull"])
    a = wide - 0.55 * e
    steel = _box(
        (e - 0.02, wide - e + 0.02), (back + 0.045, back + 0.075), (bar - 0.03, bar + 0.03)
    )
    steel += _box((e, wide - e), (d[0] - 0.006, d[0] + 0.008), (bar - 0.03, bar + 0.03))
    steel += _box((a - 0.04, a + 0.04), (d[0] - 0.006, d[0] + 0.01), (p0 + 0.02, p1 - 0.02))
    for h in (p0, p1):
        steel += _box((a - 0.012, a + 0.012), (d[0] - 0.09, d[0] + 0.01), (h - 0.012, h + 0.012))
    steel += _box((a - 0.012, a + 0.012), (d[0] - 0.114, d[0] - 0.09), (p0 - 0.012, p1 + 0.012))
    return {"frame": frame, "glass": glass, "steel": steel}
