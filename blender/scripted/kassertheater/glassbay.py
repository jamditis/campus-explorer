"""The two glass bays in which the theatre's lobby stands out into its arcades, each in a corner by
the tower: one under the front porch, one in the south arcade beside the way to Red Hawk Deck. Metal
frames, dark glass and a pair of doors. Pure, like porch.py: a part is a list of (material key,
faces)."""

from facade import masonry
from facade.lines import Line

from .porch import inset

DEEP = 0.08  # of the frames


def leaves(line, door, z, bar, stiles, low):
    """A pair of glazed doors between two posts with their middles at `door`: broad stiles where
    they meet and at the hinges, and a rail `low` high at the foot. Also gives the panes' two
    ends."""
    middle, bars, panes = sum(door) / 2, [], []
    for side in (-1, 1):
        far = door[0 if side < 0 else 1] - side * bar / 2
        meet = sorted((middle + side * 0.005, middle + side * (0.005 + stiles[0])))
        hinge = sorted((far, far - side * stiles[1]))
        bars += [masonry.block(line, x, (0.01, DEEP - 0.01), z) for x in (meet, hinge)]
        pane = sorted((meet[0 if side < 0 else 1], hinge[1 if side < 0 else 0]))
        bars.append(masonry.block(line, pane, (0.01, DEEP - 0.01), (z[0], z[0] + low)))
        panes.append(pane)
    return bars, panes


def uprights(places, bar):
    """Pairs of `a` for the bars with their middles at `places`."""
    return [(a - bar / 2, a + bar / 2) for a in places]


def bars(line, ups, z, v, doors=None, over=None):
    """The frame along one side: upright bars at `ups`, pairs of `a`, and between them the head, a
    low sill and at the height `over` a transom. A pair without width stands for a wall or for the
    next side's bar at a corner; between the uprights number `doors` and the next there is no
    sill."""
    half = v["bar"] / 2
    out = [masonry.block(line, a, (0, DEEP), z) for a in ups if a[1] > a[0]]
    for i, (left, right) in enumerate(zip(ups, ups[1:], strict=False)):
        level = [(z[1] - v["bar"], z[1])] + ([(over - half, over + half)] if over else [])
        level += [] if i == doors else [(z[0], z[0] + v["sill"])]
        out += [masonry.block(line, (left[1], right[0]), (0, DEEP), h) for h in level]
    return out


def front(sh):
    """Under the porch, between the tower and the lobby's wall, all glass from the floor to the
    ceiling. The side toward the plaza has a post in it and one at the corner; the doors are in the
    long side, which looks north along the porch, and have two upright pulls."""
    p, v = sh.plan, sh.plan["vestibule"]
    z, bar, half = (p["floor"], p["ceiling"] + 0.02), v["bar"], DEEP / 2
    face, long = Line((v["front"], 0.0), 90), Line((v["front"], v["side"]), 180)
    nook, wide = face.cross(sh.tower["north"]), v["front"] - p["wall"]
    door = [v["front"] - s for s in reversed(v["door"])]
    corner = v["side"] - bar, v["side"]
    out = bars(face, [(nook, nook), *uprights(v["posts"], bar), corner], z, v)
    ups = [(DEEP, DEEP), *uprights(door, bar), (wide - bar, wide)]
    out += bars(long, ups, z, v, doors=1)
    out += leaves(long, door, (z[0] + 0.012, z[1] - bar), bar, v["stiles"], v["low"])[0]
    for side in (-1, 1):
        x = sum(door) / 2 + side * 0.04
        out.append(masonry.block(long, (x - 0.015, x + 0.015), (-0.07, -0.04), (132.55, 133.25)))
        for h in (132.6, 133.2):
            ends = (x - 0.01, x + 0.01), (-0.045, 0.02), (h - 0.01, h + 0.01)
            out.append(masonry.block(long, *ends))
    # the glass goes on into the tower's wall and the lobby's
    edge = [
        inset(sh.wall, 0.05),
        inset(sh.tower["north"], 0.1),
        inset(face, half),
        inset(long, half),
    ]
    ring = [meet(m, n) for m, n in zip(edge, [*edge[1:], edge[0]], strict=True)]
    return [
        ("glass", masonry.prism(ring, p["foot"], z[1])),
        ("silver", [f for b in out for f in b]),
    ]


def meet(m, n):
    """Where two straight walls' faces cross in plan."""
    return m.at(m.cross(n))


def south(g):
    """In the south arcade, between the hall's end and the tower. The doors, each with a push bar,
    stand in a box before the line of the glass: by the hall a pane stands back from them, and the
    side that looks to the terrace ends in a narrow pane at the pier beside the way in."""
    p, v, bar, half = g.plan, g.plan["bay"], g.plan["bay"]["bar"], DEEP / 2
    level, west, pier = p["floor"]["level"], inset(g.hall, 0.1), inset(g.end, g.thick - 0.1)
    z, push, tower = (level, p["ceiling"] + 0.02), v["push"], inset(g.tower, 0.2)
    back, front, nook = (inset(g.outer, v[k]) for k in ("back", "front", "nook"))
    step, side = Line((v["step"], 0.0), 270), Line((v["side"], 0.0), 90)

    def ends(line, m, n):
        """The bars at both ends of a side, the last one's far edge on the wall `n`."""
        a, b = line.cross(m), line.cross(n)
        return (a, a + bar), (b - bar, b)

    first, last = ends(back, inset(g.hall, 0.02), step)
    posts, over = uprights(v["posts"], bar), v["transom"]
    out = bars(back, [first, posts[0], last], z, v, over=over)
    turn = step.cross(back), step.cross(front) - DEEP
    out += bars(step, [(a, a) for a in turn], z, v, over=over)
    first, last = ends(front, step, side)
    out += bars(front, [first, *uprights(v["door"], bar), last], z, v, doors=1, over=over)
    first, last = side.cross(front) + DEEP, ends(side, front, nook)[1]
    out += bars(side, [(first, first), posts[1], last], z, v, over=over)
    out += bars(nook, ends(nook, side, inset(g.end, g.thick - 0.02)), z, v, over=over)

    made, panes = leaves(
        front, v["door"], (level + 0.012, v["transom"] - bar / 2), bar, v["stiles"], v["low"]
    )
    h = level + push["over"] - push["high"] / 2, level + push["over"] + push["high"] / 2
    out += [*made, *(masonry.block(front, pane, (-0.05, DEEP - 0.02), h) for pane in panes)]
    sides = [inset(e, half) for e in (back, step, front, side, nook)]
    edge = [west, *sides, pier, tower]
    ring = [meet(m, n) for m, n in zip(edge, [*edge[1:], west], strict=True)]
    return [
        ("glass", masonry.prism(ring, level - 0.05, z[1])),
        ("pale", [f for b in out for f in b]),
    ]
