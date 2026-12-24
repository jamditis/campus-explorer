"""The wall system that all of Bohn Hall is drawn in: rows of openings one storey apart, each with a
window that lies back in the white grid over a white panel, and ribbed panels in the same rows.
Pure; places are the frame's own numbers, as in facade/outline.py."""

from facade.outline import Outline
from facade.relief import Patch


def tops(rows):
    """The upper edges of the openings of `rows`: {"top", "count", "step"}."""
    return [rows["top"] - k * rows["step"] for k in range(rows["count"])]


def window(m, side, places, z, g, mullions, shares=None):
    """A framed window that fills an opening `g["back"]` behind the wall. `mullions` are the widths
    of the posts between its lights, from left to right; `shares` say how wide the lights are. The
    rails at the `head` and the `foot` of the frame are higher than its `bar` is wide."""
    (a0, a1), (z0, z1), bar, back = m.a(side, *places), z, g["bar"], g["back"]
    shares = shares or [1] * (len(mullions) + 1)
    free = (a1 - a0 - 2 * bar - sum(mullions)) / sum(shares)
    row = m.patches.setdefault(side, [])
    row.append(Patch(a0, a1, z0, z1, back, g["frame"]))
    a = a0 + bar
    for share, post in zip(shares, [*mullions, bar], strict=True):
        b = a + share * free
        row.append(Patch(a, b, z0 + g["foot"], z1 - g["head"], back + g["deep"], "glass"))
        a = b + post


def opening(m, side, places, top, g, mullions, shares=None):
    """An opening of the grid: the window under its upper edge, the sill and the panel below."""
    foot, sill = top - g["window"], m.a(side, *places)
    window(m, side, places, (foot, top), g, mullions, shares)
    row, back = m.patches[side], g["back"]
    row.append(Patch(*sill, top - g["high"], foot, back + 0.02, "white"))
    row.append(Patch(*sill, foot - g["sill"], foot, back - 0.035, "white"))


def panel(m, side, places, top, g, ribs):
    """A panel of the plain bays: a rim, upright grooves `ribs` apart (0: none), and a deep joint
    along its foot."""
    a0, a1 = m.a(side, *places)
    row, z0 = m.patches.setdefault(side, []), top - g["high"]
    row.append(Patch(a0, a1, z0, top, 0.016, "white"))
    count = round((a1 - a0) / ribs) if ribs else 0
    for k in range(1, count):
        a = a0 + (a1 - a0) * k / count
        row.append(Patch(a - 0.0125, a + 0.0125, z0 + 0.035, top, 0.034, "white"))
    row.append(Patch(a0, a1, z0, z0 + 0.035, 0.055, "joint"))


def groove(m, side, z, high=0.028):
    """The level joint that runs along a wall under its top."""
    k = m.names[side]
    p, q = m.ring[k], m.ring[(k + 1) % len(m.ring)]
    long = abs(q[0] - p[0]) + abs(q[1] - p[1])
    row = m.patches.setdefault(side, [])
    row.append(Patch(0.04, long - 0.04, z - high / 2, z + high / 2, 0.022, "joint"))


def shell(q, p):
    """The faces of one body of a plan: `q` has its `ring`, its heights `z`, the `names` of its
    sides, its `roof` with the parapet's `inset`, and what its walls show."""
    m, g = Outline(q["ring"], q["z"], q.get("names", {})), p["g"]
    low, high = q["z"]
    for w in q.get("windows", ()):
        size = g | w.get("g", {})
        for top in tops(p["rows"][w["rows"]]):
            if low < top - size["high"] and top < high:
                for at in w["at"]:
                    opening(m, w["side"], at, top, size, w["mullions"], w.get("shares"))
    for w in q.get("panels", ()):
        for top in tops(p["rows"][w["rows"]]):
            if low < top - g["high"] and top < high:
                panel(m, w["side"], w["at"], top, g, w["ribs"])
    for w in q.get("glazing", ()):
        size = g | w.get("g", {})
        for at in w["at"]:
            window(m, w["side"], at, w["z"], size, w["mullions"], w.get("shares"))
    for w in q.get("patches", ()):
        a = m.a(w["side"], *w["at"])
        m.patches.setdefault(w["side"], []).append(Patch(*a, *w["z"], w["d"], w["what"]))
    for side, z in q.get("grooves", ()):
        groove(m, side, z)
    return [*m.faces(q.get("wall", "white"), "roof", q.get("inset", 0.3), q.get("roof")).items()]


def shells(p):
    """All bodies of a plan: [(label, pieces, rods)]."""
    return [(q["label"], shell(q, p), []) for q in p["shells"]]
