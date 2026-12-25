"""The storey under the green terrace, with its three tall arched bays to the patio, and the low
block before it. Pure: a part is (label, [(material key, faces), ...], rods); places are the
frame's own s and u."""

from itertools import pairwise

from facade import blocks, fittings, panes, steelwork
from facade.outline import Outline
from facade.patchwork import Piece, arc, arched, box

from . import arches, lamps, walls, windows
from .design import DESIGN


def block(n):
    return Outline(n["ring"], n["z"], n["sides"])


def bay(n, body, at):
    """One of the tall bays: a moulded edge round a recess with glass above and below a panel."""
    (mid, _), d = body.a("east", at, at), n["deep"]
    r, w, crown = n["half"], n["half"] + n["edge"][0], n["crown"]
    centre, foot = (mid, crown - r), n["foot"]
    z0, z1 = n["panel"]
    left = [box(mid - w, mid - r, foot, centre[1]), box(mid + r, mid + w, foot, centre[1])]
    ring = arc(centre, w, 0, 180, arches.ROUND) + arc(centre, r, 180, 0, arches.ROUND)
    pieces = [Piece(v, -n["edge"][1], "wall") for v in (*left, ring)]
    pieces += [
        Piece(box(mid - r, mid + r, foot, z0), d + 0.08, "glass", "wall"),
        Piece(box(mid - r, mid + r, z0, z1), d, "wall"),
        Piece(arched(mid - r, mid + r, z1, crown, arches.ROUND), d + 0.08, "glass", "wall"),
    ]
    body.inlay("east", pieces, arched(mid - w, mid + w, foot, crown + n["edge"][0], arches.ROUND))


def bay_bars(n, body, at):
    """The red bars before its glass."""
    line, (mid, _) = body.line("east"), body.a("east", at, at)
    d, r, crown = n["deep"] + 0.08, n["half"], n["crown"]
    z0, z1 = n["panel"]
    bars = {"bar": n["bar"], "d": (d - 0.07, d + 0.02), "pane": (d + 0.03, d + 0.04)}
    bars["post"] = (n["post"], d - 0.15)
    head = [(a, z) for a, z in reversed(arc((mid, crown - r), r + 0.005, 0, 180, arches.ROUND))]
    span, posts = (mid - r - 0.005, mid + r + 0.005), [mid + a for a in n["posts"]]
    top = {"a": span, "foot": z1, "head": head}
    low = {"a": span, "foot": n["foot"], "head": [(a, z0) for a in span]}
    return [
        *panes.window(line, top, bars, posts, n["levels"])["frame"],
        *panes.window(line, low, bars, posts, n["levels"])["frame"],
    ]


def openings(n, body):
    """Windows, doors and blind arches in the skin of a block; what stands in them."""
    g, bars = DESIGN["window"], []
    for v in n.get("windows", []):
        half = v["wide"] / 2
        spans = sorted(body.a(v["side"], a - half, a + half) for a in v["at"])
        patches = windows.group(spans, v["z"], g, joined=v.get("joined", False))
        walls.add(body, v["side"], patches)
    for v in n.get("doors", []):
        a = body.a(v["front"], v["at"] - v["wide"] / 2, v["at"] + v["wide"] / 2)
        if v.get("surround"):
            walls.add(body, v["front"], windows.surround(a, v["z"], g))
        walls.add(body, v["front"], walls.leaf(a, v, n["door"]))
    for v in n.get("arches", []):
        (mid, _) = body.a(v["side"], v["at"], v["at"])
        body.inlay(v["side"], *arches.opening(DESIGN["arch"], mid, v.get("blind")))
        if "blind" not in v:
            bars += arches.glazing(DESIGN["arch"], body.line(v["side"]), mid)
    return bars


def runs(n):
    """The courses along the paths of the plan: {material key: faces}."""
    out = {}
    for v in n["courses"]:
        ring = v.get("ring") or DESIGN[v["like"]]
        out.setdefault(v["what"], []).extend(blocks.strip([tuple(p) for p in v["path"]], ring))
    return out


def rail(n):
    points = [(*p, n["z"]) for p in n["path"]]
    return [
        r
        for p, q in pairwise(points)
        for r in steelwork.guard([p, q], n["levels"], n["step"], "rail", n["r"])
    ]


def parts(plan):
    n, low, out = plan["upper"], plan["low"], []
    body = block(n)
    bars = openings(n, body)
    for at in n["bays"]["at"]:
        bay(n["bays"], body, at)
        bars += bay_bars(n["bays"], body, at)
    out += lamps.parts(n, body)
    faces = body.faces(top="deck", inset=n["inset"], roof=n["roof"])
    out.append(("", list(faces.items()), []))
    out.append(("_windows", [("frame", bars)], []))
    out.append(("_courses", list(runs(n).items()), []))
    out.append(("_rail", [], rail(n["rail"])))
    body = block(low)
    out.append(("_low_windows", [("frame", openings(low, body))], []))
    faces = body.faces(top="deck", inset=low["inset"], roof=low["roof"])
    out.append(("_low_block", list(faces.items()), []))
    out.append(("_low_courses", list(runs(low).items()), []))
    out += fittings.parts(plan)
    return out
