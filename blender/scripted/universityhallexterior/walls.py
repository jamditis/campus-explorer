"""Stuccoed blocks that a plan file tells by lists: an outline, the thin dark joints that part its
storeys, and its windows in rows, each kind with a raised surround and a sill. Pure.

A block of the plan has its `ring`, anticlockwise, its heights `z`, the heights of its `joints` and
the names of its `sides`, by their place in the ring. Along a side everything has its place in the
building's own frame, s or u. Faces are rings of (s, u, z) that look out, gathered by material.
"""

from facade import blocks
from facade.lines import grown
from facade.outline import Outline
from facade.relief import merged

from . import fronts, openings

GAP = 0.02  # m: how high a joint between two storeys is
SUNK = 0.05  # m: how deep a joint is


def storeys(b):
    """The heights between which the block is whole: [(foot, top), ...]."""
    cuts = [b["z"][0], *(v for z in b.get("joints", ()) for v in (z - GAP / 2, z + GAP / 2))]
    cuts.append(b["z"][1])
    return list(zip(cuts[::2], cuts[1::2], strict=True))


def block(b, kinds, more=None):
    """{material: faces} of a block. `more` may lay further patches or panels on a storey: it is
    called with the storey's Outline."""
    made = []
    for z in storeys(b):
        body, loose = Outline(b["ring"], z, b["sides"]), []
        for v in b.get("windows", ()):
            for sill in v["z"]:
                if z[0] < sill < z[1]:
                    loose += row(body, v, sill, kinds)
        for side, places, (z0, z1), d, what in b.get("patches", ()):
            if z[0] < (z0 + z1) / 2 < z[1]:
                body.patch(side, places, (z0, z1), d, what)
        for v in b.get("openings", ()):
            made += pierce(body, v, z, kinds)
        for v in b.get("lines", ()):
            upright(body, v, z)
        if more:
            more(body)
        made += [body.faces("wall", b.get("top", "wall"), 0), {"wall": loose}]
    for z in b.get("joints", ()):  # the dark floor of each joint, held in both storeys
        core = blocks.shell(grown(b["ring"], -SUNK), z - 0.05, z + 0.05)
        made.append({"joint": [*core["wall"], *core["dark"]]})
    return merged(*made)


def pierce(body, v, z, kinds):
    """The curved openings (openings.py) of a side whose middle lies between the heights `z`.
    Returns the splayed windows in them, for which they leave only a hole."""
    k, side, loose = kinds[v["kind"]], v["side"], []
    line = body.line(side)
    for h in [k["spring"]] if k["shape"] == "arch" else v["z"]:
        for a in (body.a(side, place)[0] for place in v["at"] if z[0] < h < z[1]):
            if "splay" in k:
                body.inlay(side, [], fronts.hole(a, k), 0.03)
                loose.append(fronts.window(fronts.Straight(line.at(0), line.at(1)), a, k))
            else:
                body.inlay(side, *openings.opening(k, (a, h)), 0.03)
    return loose


def upright(body, v, z):
    """Thin upright joints on a side at the places `at`, inside the heights `z` of the plan."""
    low, high = max(z[0] + 0.004, v["z"][0]), min(z[1] - 0.004, v["z"][1])
    if high - low > 0.1:
        for a in v["at"]:
            body.patch(v["side"], (a - 0.008, a + 0.008), (low, high), 0.03, "joint")


def row(body, v, z, kinds):
    """The windows of one row whose glass begins at the height `z`: their surrounds, a sill under
    each or under each group, the frames and the panes. Returns the sides of splayed windows."""
    k = kinds[v["kind"]]
    high = v.get("high", k["high"])
    groups = v["at"] if isinstance(v["at"][0], list) else [[a] for a in v["at"]]
    half, side, splays = k["wide"] / 2, v["side"], []
    for a in (a for g in groups for a in g):
        if "surround" in k:
            w, top, out = k["surround"]
            body.patch(side, (a - half - w, a + half + w), (z, z + high + top), -out, "wall")
        if "splay" in k:
            w, top, foot = k["splay"]
            outer = (a - half - w, a + half + w), (z - foot, z + high + top)
            floor = k["back"] + k["set"] + k["deep"] + 0.01  # under the splays, out of sight
            body.patch(side, *outer, floor, "wall")
            inner = body.a(side, a - half, a + half), (z, z + high)
            corners = [(*r[0], *r[1]) for r in ((body.a(side, *outer[0]), outer[1]), inner)]
            splays += frustum(body.line(side), *corners, (0.0, k["back"]))
    if "sill" in k:
        over, (low, up), out = k["sill"]
        for g in groups:
            places = g[0] - half - over, g[-1] + half + over
            body.patch(side, places, (z + low, z + up), -out, "wall")
    for a in (a for g in groups for a in g):
        pane(body, side, (a - half, a + half), (z, z + high), k)
    return splays


def pane(body, side, places, z, k):
    """A frame with `lites` panes across and up. Its outer `bar` may differ from the `post` between
    two panes and from the thinner `cross` bars."""
    back, bar = k["back"] + k.get("set", 0.0), k["bar"]
    body.patch(side, places, z, back, "frame")
    for a in spans(*places, bar, k["lites"][0], k.get("post", bar)):
        for h in spans(*z, bar, k["lites"][1], k.get("cross", bar)):
            body.patch(side, a, h, back + k["deep"], k.get("pane", "glass"))


def spans(low, high, edge, count, bar):
    """`count` equal openings between two ends with an `edge` at both and `bar`s between them."""
    wide = (high - low - 2 * edge - (count - 1) * bar) / count
    starts = [low + edge + i * (wide + bar) for i in range(count)]
    return [(v, v + wide) for v in starts]


def frustum(line, outer, inner, d):
    """A closed ring of four sloping sides between two rectangles (a0, a1, z0, z1) on a wall: the
    splayed sides of a deep window. The outer one lies at the depth d[0], the inner one at d[1]; the
    ring's back reaches a little further in, past the front of the window's frame."""

    def ring(r, depth):
        a0, a1, z0, z1 = r
        return [(*line.at(a, depth), z) for a, z in ((a0, z0), (a1, z0), (a1, z1), (a0, z1))]

    rows = ring(outer, d[0]), ring(inner, d[1]), ring(inner, d[1] + 0.03), ring(outer, d[1] + 0.03)
    return [
        [p[i], p[(i + 1) % 4], q[(i + 1) % 4], q[i]]
        for p, q in zip(rows, [*rows[1:], rows[0]], strict=True)
        for i in range(4)
    ]
