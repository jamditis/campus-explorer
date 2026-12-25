"""The glazed top storey of the upper block: a core behind the wall's plane, in it wide bays of
glass or of blank panels, and between them piers whose front corners are cut off above their feet.
Pure.

A storey of the plan has the `ring` of its core, its heights `z` and the names of its `sides`. A bay
lies on a `side` between two places `at`, in the building's own frame; it has as many `units`,
parted by mullions, each `lites` panes wide, or as many blank `panels` between battens. A pier has
its rectangle `at` (s0, s1, u0, u1) and the corners that are `cut`, counted against the clock from
the one with the least s and u. The style `glazing` holds the sizes that all of them share.
"""

from facade.outline import Outline
from facade.relief import merged

from .walls import bars, spans


def storey(v, plan):
    """{material: faces}."""
    k, made = plan["glazing"], []
    body = Outline(v["ring"], v["z"], v["sides"])
    for b in v["bays"]:
        made.append(blank(body, b, k) if "panels" in b else glazed(body, b, k))
    made += [pier(p["at"], p["cut"], k["pier"]) for p in v["piers"]]
    return merged(body.faces("wall", "wall", 0), *made)


def glazed(body, b, k):
    """A bay of glass: one frame, a sheet of glass to each unit, posts and cross bars before it."""
    side, z, back, deep = b["side"], k["z"], k["back"], k["deep"]
    body.patch(side, b["at"], z, back, "frame")
    a = body.a(side, *b["at"])
    line = body.line(side)
    along = max((0, 1), key=lambda i: abs(line.w[i]))
    made = []
    for low, high in spans(*a, k["edge"], b["units"], k["mullion"]):
        places = [line.at(v)[along] for v in (low, high)]
        body.patch(side, places, k["glass"], back + deep, "glass")
        gaps = spans(low, high, 0.0, b["lites"], k["post"])
        posts = [(p, q) for (_, p), (q, _) in zip(gaps, gaps[1:], strict=False)]
        cross = [(c - k["cross"] / 2, c + k["cross"] / 2) for c in k["bars"]]
        made += bars(line, (low, high), k["glass"], posts, cross, (back, deep))
    return {"frame": made}


def blank(body, b, k):
    """A bay of plaster: a border, and in it equal panels, a little deeper, between battens."""
    side, z, n = b["side"], k["z"], k["blank"]
    body.patch(side, b["at"], z, n["back"], "wall")
    low, high = sorted(b["at"])
    for places in spans(low, high, n["border"], b["panels"], n["batten"]):
        inner = z[0] + n["border"], z[1] - n["border"]
        body.patch(side, places, inner, n["back"] + n["deep"], "wall")
    return {}


def pier(at, cut, k):
    """A square pier whose corners `cut` are bevelled from its stop up to its top."""
    s0, s1, u0, u1 = at
    corners = [(s0, u0), (s1, u0), (s1, u1), (s0, u1)]
    foot, begin, whole, top = k["z"]

    def ring(z, c):
        out = []
        for i, (s, u) in enumerate(corners):
            by = c if i in cut else 0.0
            x, y = (1 if s == s0 else -1), (1 if u == u0 else -1)
            pair = [(s, u + y * by, z), (s + x * by, u, z)]
            out += pair if i in (0, 2) else pair[::-1]
        return out

    rows = [ring(foot, 0.0), ring(begin, 0.0), ring(whole, k["cut"]), ring(top, k["cut"])]
    skin = [
        _whole([p[i], p[(i + 1) % 8], q[(i + 1) % 8], q[i]])
        for p, q in zip(rows, rows[1:], strict=False)
        for i in range(8)
    ]
    ends = _whole(rows[0][::-1]), _whole(rows[-1])
    return {"wall": [f for f in (*skin, *ends) if len(f) > 2]}


def _whole(ring):
    """A ring without the points that fall together."""
    return [p for p, q in zip(ring, [*ring[1:], ring[0]], strict=True) if p != q]
