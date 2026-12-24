"""What the walls of Stone Hall have in common: blocks over an outline that are told their windows,
the white sills under them, brick vents and the red edge of a flat roof. Pure; s runs south along
the west front, u east into the building, faces are rings of (s, u, z) that look out."""

from facade import blocks
from facade.domelight import dome
from facade.masonry import block
from facade.outline import Outline


def opening(m, side, places, kind, g):
    """A window of one of the plan's kinds in the wall `side`: its frame, a post for each share of
    the breadth in `posts` and its rails."""
    p0, p1 = places
    posts = [p0 + share * (p1 - p0) for share in kind.get("posts", [0.5])]
    m.window(side, places, kind["z"], g, posts, kind.get("rails", ()))


def panes(m, side, w, g):
    """A window whose bars differ in breadth: glass where its `columns` and `rows` cross."""
    m.patch(side, w["u"], w["z"], g["back"], g["frame"])
    for column in w["columns"]:
        for z in w["rows"]:
            m.patch(side, column, z, g["back"] + g["deep"], g["pane"])


def sill(m, side, places, top, g):
    """The white sill under an opening: a slab that runs from outside the wall into the frame."""
    (a0, a1), t = m.a(side, *places), g["sill"]
    span = (a0 - t["over"], a1 + t["over"])
    return block(m.line(side), span, (-t["out"], g["back"] + 0.02), (top - t["high"], top + 0.02))


def row(start, pitch, wide, count):
    """The places of `count` windows of one breadth, `pitch` apart."""
    return [[start + k * pitch, start + k * pitch + wide] for k in range(count)]


def slots(m, side, start, z, n):
    """A brick vent: a course left open in `count` slots."""
    for k in range(n["count"]):
        a = start + k * n["pitch"]
        m.patch(side, (a, a + n["wide"]), z, n["deep"], "slot")


def walls(entry, g):
    """An entry of the plan with a `ring`, its heights `z` and the `sides` that have openings:
    (the block, its sills)."""
    m, sills = Outline(entry["ring"], entry["z"], entry["names"]), []
    for side, things in entry.get("sides", {}).items():
        for band in things.get("bands", ()):
            kind, places = g["kinds"][band["kind"]], row(*band["row"])
            whole = (places[0][0], places[-1][1])
            m.patch(side, whole, kind["z"], g["back"] - 0.015, "frame")
            for p in places:
                opening(m, side, p, kind, g)
            sills += sill(m, side, whole, kind["z"][0], g)
        for w in things.get("windows", ()):
            kind = g["kinds"][w["kind"]]
            opening(m, side, w["at"], kind, g)
            sills += sill(m, side, w["at"], kind["z"][0], g)
        for v in things.get("vents", ()):
            slots(m, side, v["start"], v["z"], g["slots"])
    return m, sills


def lights(m, things):
    """Round lights on the walls, white above and glass below: [(material key, faces)]."""
    made = {"round vent": [], "round globe": [], "vent": []}
    for n in things:
        (a,) = m.a(n["on"], n["at"])
        parts = dome(m.line(n["on"]), a, n["z"], n["radius"], n["deep"], n["drum"])
        for key, faces in zip(made, parts, strict=True):
            made[key] += faces
    return list(made.items())


def grille(line, span, z, d):
    """A white louvre `d` before (-) or behind (+) the wall with three dark slots: (its body, its
    slots)."""
    (a0, a1), (z0, z1) = span, z
    body, dark = block(line, span, (d - 0.03, d + 0.03), z), []
    pitch = (z1 - z0) / 4
    for k in range(3):
        h = z0 + (k + 1) * pitch
        dark += block(line, (a0 + 0.05, a1 - 0.05), (d - 0.045, d), (h - 0.018, h + 0.018))
    return body, dark


def roof(ring, r):
    """A flat roof with a red edge round a sunk white sheet, and the white soffit board that shows
    as a strip under it: [(material key, faces)]. The board stands `back` from the edge, by one way
    or by one for every side: where that is more than the eaves it does not show. `flush` names the
    sides that lie in another block."""
    inset = [0 if k in r.get("flush", ()) else r["rim"] for k in range(len(ring))]
    edge = blocks.shell(ring, *r["z"], None, inset, r["sheet"])
    back = r["back"] if isinstance(r["back"], list) else [r["back"]] * len(ring)
    board = blocks.shell(blocks.drawn_in(ring, back), *r["board"])
    return [
        ("fascia", edge["wall"]),
        (r.get("what", "membrane"), edge["dark"]),
        ("white", [*board["wall"], *board["dark"]]),
    ]
