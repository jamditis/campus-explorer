"""The sign walls with what belongs to them: raised letters and the floodlights that stand before
them. Pure; see copings.py for the walls."""

import math

from facade import blocks, lowroof
from facade.lines import Line

from . import capitals, copings


def facet(w, k):
    """The front of a wall between its corners k and k + 1 as a line."""
    p, q = w["front"][k], w["front"][k + 1]
    return Line(p, math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])))


def letters(w):
    n, faces = w["letters"], []
    for r in n["rows"]:
        faces += capitals.row(facet(w, n["facet"]), r["z"], n["off"], r["at"])
    return faces


def floodlight(at, n):
    """A long round-ended lamp on a stem: its case, tilted back, with the glass toward the wall.
    `at` is its place on the ground and the way it looks. Returns (round, black, glass, foot)."""
    (s, u, z), turn = at["at"], math.radians(at["looks"])
    (long, tall, deep), tilt = n["case"], math.radians(n["tilt"])
    ahead, side = (math.cos(turn), math.sin(turn)), (-math.sin(turn), math.cos(turn))
    c, d = math.cos(tilt), math.sin(tilt)

    def place(x, y, h):  # x to the left of the way it looks, y ahead, h up, before the tilt
        y, h = y * c - h * d, y * d + h * c
        return (s + x * side[0] + y * ahead[0], u + x * side[1] + y * ahead[1], z + n["high"] + h)

    r, flat, parts = tall / 2, long / 2 - tall / 2, n["parts"]
    half = [math.pi * i / parts - math.pi / 2 for i in range(parts + 1)]
    ring = [(flat + r * math.cos(t), r * math.sin(t)) for t in half]
    ring += [(-x, -h) for x, h in ring]
    back = -deep / 2
    depths = ((back, 0.72), (back + 0.035, 0.93), (back + 0.08, 1.0), (deep / 2, 1.0))
    rows = [[place(x * k, y, h * k) for x, h in ring] for y, k in depths]
    skin, count = [], len(ring)
    for a, b in zip(rows, rows[1:], strict=False):
        skin += [[a[i], a[(i + 1) % count], b[(i + 1) % count], b[i]] for i in range(count)]
    black = [rows[0][::-1]]
    rim = [place(x * 0.86, deep / 2, h * 0.86) for x, h in ring]
    inner = [place(x * 0.86, deep / 2 - 0.02, h * 0.86) for x, h in ring]
    for i in range(count):
        j = (i + 1) % count
        black.append([rows[-1][i], rows[-1][j], rim[j], rim[i]])
        black.append([rim[i], rim[j], inner[j], inner[i]])
    stem, ends = lowroof.pipe([(s, u, z), (s, u, z + n["high"] - 0.3 * tall)], n["stem"], 8)
    foot = blocks.box((s - 0.045, s + 0.045), (u - 0.045, u + 0.045), (z - n["sunk"], z + 0.05))
    return skin + stem, black + ends, [inner], foot


def _coping(c, w):
    """The common coping with what the wall's own `tile` says otherwise."""
    return {**c, "tile": {**c["tile"], **w.get("tile", {})}}


def parts(plan):
    made = []
    for w in plan["walls"]:
        c = _coping(plan["coping"], w)
        plaster, footing, skin, clay = copings.wall(w, c)
        name, mark = w["name"], w.get("mark", "")
        stone = [("wall", plaster)] + ([("footing", footing)] if footing else [])
        made.append((f"{name}_wall{mark}", stone, []))
        made.append((f"{name}_coping{mark}", [("round tile", skin), ("tile", clay)], []))
        if w.get("ends_unseen"):
            skin, clay = copings.ends(w, c)
            pieces = [("round tile", skin), ("tile", clay)]
            made.append((f"{name}_coping_ends_UNVERIFIED", pieces, []))
        if "letters" in w:
            made.append((f"{name}_letters{w['letters']['mark']}", [("letter", letters(w))], []))
        for k, at in enumerate(w.get("floodlights", ())):
            skin, black, glass, foot = floodlight(at, plan["floodlight"])
            pieces = [("round case", skin), ("case", black), ("beam", glass), ("footing", foot)]
            made.append((f"{name}_floodlight_{k + 1}{at['mark']}", pieces, []))
    return made
