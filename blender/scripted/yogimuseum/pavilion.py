"""The glass front of the museum on the road: twenty-one full-height panes with dark steel mullions
under a thin dark roof edge, pale blinds, slim white columns, the white signature with the museum's
name, and in the south end the glazed double door beside the white player. The number 8 in its ring
stands on the glass of the field side and shows through the front.

The panes are closed: what stands behind them (blinds, columns) is drawn in them where the
photographs from the pavement show it, and the number a second time. Pure: a part is (label,
[(material key, faces), ...], rods); a face is a ring of (s, u, z) that looks out.
"""

from facade import blocks, relief
from facade.drawn import drawn
from facade.lines import Line
from facade.relief import Patch

from .box import drains

LOW = 0.02  # m: how far a solid reaches into its neighbour


def panes(p, posts, long, seen=(), blind=True):
    """The panes between the mullions at `posts`, with the blind behind their heads and the
    columns `seen` through them, all as patches of the wall."""
    half, (z0, z1), d = p["mullion"] / 2, p["glass"], p["glass_deep"]
    out, ends = [], [-half + p["end"], *posts, long + half - p["end"]]
    for a, b in zip(ends, ends[1:], strict=False):
        a, b = a + half, b - half
        out.append(Patch(a, b, z0, z1, d, "glass"))
        if blind:
            out.append(Patch(a, b, *p["blind"], d + 0.016, "blind"))
        for c in seen:
            c0, c1 = max(a, c - p["column"] / 2), min(b, c + p["column"] / 2)
            if c1 - c0 > 0.02:
                out.append(Patch(c0, c1, z0, p["blind"][0], d + 0.016, "column"))
    return out


def door(p):
    """The patches of the south end's double door and of the panes round it; `a` runs north from
    the field side to the road."""
    e, d = p["south"], p["glass_deep"]
    out = panes(p, e["posts"], e["door"][0], blind=False)
    out.append(Patch(*e["door"], p["sill"], e["head"], -0.012, "light"))
    out += [Patch(*a, *e["leaf_z"], 0.03, "glass") for a in e["leaves"]]
    out.append(
        Patch(e["gap"] - 0.006, e["gap"] + 0.006, p["sill"] + 0.01, e["leaf_top"], 0.02, "frame")
    )
    out += [Patch(*a, *e["bar"], -0.012, "light") for a in e["leaves"]]
    out.append(Patch(*e["over"], e["head"] + 0.06, p["glass"][1], d, "blind"))
    last = e["last"]
    out.append(Patch(*last["a"], *p["glass"], d, "glass"))
    out.append(Patch(*last["column"], *p["glass"], d + 0.016, "column"))
    return out


def body(p):
    """The glazed block over its outline and the curb it stands on."""
    ring, z, skins = [tuple(q) for q in p["ring"]], (p["foot"], p["top"]), {}
    for k in range(len(ring)):
        line, long = blocks.side(ring, k)
        if k == 0:
            posts = [p["first"] + p["pitch"] * n - ring[0][0] for n in range(1, p["posts"] + 1)]
            patches = panes(p, posts, long, [c - ring[0][0] for c in p["columns"]])
        elif k == 1:
            patches = panes(p, p["north_posts"], p["north_long"])
        elif k == 4:
            patches = panes(p, p["back_posts"], long, blind=False)
        elif k == 5:
            patches = door(p)
        else:
            continue
        patches.append(Patch(0.03, long - 0.03, *p["gap"], 0.03, "black"))
        if k == 5:
            patches.append(Patch(*p["south"]["door"], p["sill"], p["glass"][0], -0.012, "light"))
        skins[k] = relief.skin(line, (0.0, long), z, patches, face="frame")
    made = blocks.shell(ring, *z, skins)
    made["frame"] += made.pop("wall")
    made["gravel"] = made.pop("dark")
    return made


def edge(p):
    """The curb round the foot, on the field side the cream wall in its place, the dark fascia of
    the roof and the light lip over it."""
    ring = [tuple(q) for q in p["ring"]]
    path = [(ring[4][0] + LOW, ring[4][1]), *ring[5:], ring[0], ring[1], (ring[2][0], ring[2][1])]
    path[-1] = (path[-1][0], path[-1][1] - 0.1)
    out = {}
    for key, (o0, o1, z0, z1) in p["edge"].items():
        way = {"curb": path[1:], "cream": path[:2]}.get(key, path)
        out[key] = blocks.strip(way, [(o0, z0), (o1, z0), (o1, z1), (o0, z1)])
    s = p["south"]["door"]
    a = ring[4][1] - s[1] + 0.1, ring[4][1] - s[0] - 0.1
    face = ring[5][0]
    out["curb"] += blocks.box((face - 0.3, face - 0.02), a, (p["sill"] - 0.3, p["sill"]))
    return out


def signs(p):
    """The white film on the panes, which the mullions cross: the signature and the name on the
    road, the player on the south end, the number on the field side and, seen through, in front."""
    road = Line((0.0, p["ring"][0][1] + p["glass_deep"]), 0)
    end = Line((p["ring"][5][0] + p["glass_deep"], p["ring"][4][1]), 270)
    back = Line((p["ring"][4][0], p["ring"][4][1] - p["glass_deep"]), 180)
    film = -0.004, 0.0145  # one side in the pane, the other still behind the mullions' faces
    made = drawn(road, [*p["signature"], *p["name_"]], film)
    s, z, r = p["number"]["field"]
    made += drawn(back, eight(p, p["ring"][4][0] - s, z, r), film)
    seen = drawn(road, eight(p, *p["number"]["road"]), film)
    return {"letter": made, "player": drawn(end, p["player"], film), "number": seen}


def eight(p, a, z, r):
    """The number in its ring of the radius `r` round (a, z)."""
    return [[[(a + r * x, z + r * y) for x, y in ring] for ring in shape] for shape in p["eight"]]


def parts(plan):
    wet = drains(plan["drains"], plan["top"])
    made = relief.merged(body(plan), edge(plan), signs(plan), wet)
    return [("", list(made.items()), [])]
