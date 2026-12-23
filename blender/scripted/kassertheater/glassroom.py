"""The glass room on the tower and its hipped roof on brackets. Pure, like tower.py."""

from facade import lowroof
from facade.lines import Line
from facade.relief import Patch, merged, rim, skin, walk, window

from .tower import SIDES, Square, band, bar


def patches(g):
    """One side: white piers at the corners and in the middle that run up to the soffit, a metal
    window on each side of the middle one, white panels over them; all on a grey metal strip that
    stands out over a black curb."""
    (z0, z1), back, half, mid = g["window"]["z"], g["back"], g["half"], g["middle"] / 2
    a, b, (low, high) = mid, half - g["pier"], g["strip"]["z"]
    w, out = g["window"], [Patch(-half, half, g["foot"], low, 0.0, "bronze")]
    for sign in (-1, 1):
        lo, hi = sorted((sign * a, sign * b))
        out.append(Patch(lo, hi, z1, g["top"], g["over"], "panel"))
        out += window((lo, hi), (z0, z1), back, w["bar"], [sign * w["post"]], [w["rail"]])
    return [*out, Patch(-half, half, low, high, -g["strip"]["out"], "silver")]


def walls(g, t):
    """The four glass sides as one closed shell, from inside the flat roof up into the soffit."""
    square, half = Square(t, g["half"]), g["half"]
    marks = [(e * half, z) for e in (-1, 1) for z in (*g["strip"]["z"], *g["window"]["z"])]
    ends, z = (-half, half), (g["foot"], g["top"])
    skins = [
        skin(square.face[s], ends, z, patches(g), (True, True), marks, face="panel") for s in SIDES
    ]
    out = merged(*skins)
    edge = rim(out)
    for z, up in ((g["foot"], False), (g["top"], True)):
        corners, ring = square.ring(0, z), []
        for k in range(4):
            ends = (corners[k], corners[k - 1]) if up else (corners[k - 1], corners[k])
            ring.append(walk(edge, *ends))
        whole = [p for part in (ring[::-1] if up else ring) for p in part[:-1]]
        out["panel"].append(whole[::-1])
    return list(out.items())


def brackets(g, t):
    """Flat curved arms from the piers out to the soffit: two at each corner pier, one for each
    side, and one at each middle pier, with the small plate each is fixed by."""
    square, p, faces = Square(t, g["half"]), g["bracket"], []
    corner = g["half"] - g["pier"] / 2
    low, high = p["plate"]
    plate = [(-0.02, low), (0.015, low), (0.015, high), (-0.02, high)]
    for side in SIDES:
        for a in (-corner, 0.0, corner):
            line, half = square.face[side], p["wide"] / 2
            faces += bar(line, a - half, a + half, [tuple(q) for q in p["arm"]])
            faces += bar(line, a - half - 0.03, a + half + 0.03, plate)
    return [("maroon", faces)]


def roof(g, t):
    """The tiled roof, its row of tile ends and hip caps, the fascia and the level soffit."""
    r, square = g["roof"], Square(t, g["roof"]["edge"])
    fall, edge, (z0, z1) = r["fall"], r["edge"], r["fascia"]["z"]
    eave = r["apex"] - fall * edge
    top = (*t["centre"], r["apex"])
    rim_, low = square.ring(0, eave), square.ring(0, r["under"])
    tiled = [[rim_[k - 1], rim_[k], top] for k in range(4)]
    sides = [[low[k - 1], low[k], rim_[k], rim_[k - 1]] for k in range(4)]
    skin_, shut, dark, tile = [], [], [], r["tile"]
    ends = []
    for side in SIDES:
        line = square.face[side]
        n = round(2 * edge / tile["pitch"])
        at = [-edge + (k + 0.5) * 2 * edge / n for k in range(n)]
        points = [(*line.at(a, -0.02), eave - tile["low"]) for a in at]
        ends += lowroof.row(points, [line.outward(0)] * n, fall, 0.42, tile["radius"])
    for k in range(4):
        first, *more = lowroof.ridge([rim_[k], top], 0.4, 0.125, 0.135)
        skin_, shut = skin_ + first[0], [*shut, *first[1], first[2]]
        ends += more
    for a, b, c in ends:
        skin_, shut, dark = skin_ + a, shut + b, [*dark, c]
    f = r["fascia"]
    joints = {side: f["joints"] for side in SIDES}
    board = band(t, f["half"], f["half"] - 0.05, (z0, z1), (z0, z1), joints, "maroon")
    slab = Square(t, f["half"] - 0.03)
    lid, floor = slab.ring(0, r["under"] + 0.02), slab.ring(0, r["soffit"])
    soffit = [[floor[k - 1], floor[k], lid[k], lid[k - 1]] for k in range(4)]
    return [
        ("tile", [*tiled, *sides]), ("shade", [low[::-1]]), ("round tile", skin_), ("tile", shut),
        ("shade", dark), *board, ("maroon", [*soffit, lid, floor[::-1]]),
    ]  # fmt: skip


def rods(g, t):
    """The lightning rods on the roof as (foot, head), each at its (q, r) in the tower's frame."""
    r, frame, out = g["roof"], Line(t["centre"], t["turn"]), []
    for q, across in r["rods"]:
        z = r["apex"] - r["fall"] * max(abs(q), abs(across))
        at = frame.at(q, across)
        out.append(((*at, z - 0.02), (*at, z + r["rod"])))
    return out
