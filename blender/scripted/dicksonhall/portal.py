"""The south-east portal: a slab of brown blocks before the low wing with one large window and the
bronze letters, on two piers that stand back behind the brick beside them, and between those a deep
recess with the glass front of the west entrance."""

import math

from coleexterior.wingwall import layers
from facade import corners, masonry
from facade.patchwork import Piece, box

from . import storefront
from .lettering import plates
from .panes import SASH, columns, flip, rows, wedge
from .walls import sill, slab


def _window(w):
    """One large window with a heavy cross of ribbed bars, over a sill that slopes."""
    a, (z0, z1), d, e = w["s"], (w["sill"][1], w["head"]), w["back"], SASH["edge"]
    (m0, m1), (t0, t1), rib = w["post"], w["transom"], SASH["rib"]
    wide = columns(a, e, [(m0, m1)])
    stack = [("sash", w["slope"] + 0.03, t0, None, True), ("sash", t1, z1 - e, None, True)]
    out = rows(a, (z0, z1), d, wide, stack)
    boards = [(m0 + rib, m1 - rib, w["slope"] + 0.03, z1 - e)]
    boards += [(c0, c1, t0 + rib, t1 - rib) for c0, c1 in wide]
    return out, boards


def _boards(frame, boards):
    """The frame's strips with the green boards let into them: a strip that a board crosses is cut
    round it."""
    out = []
    for p in frame:
        xs, zs = [q[0] for q in p.ring], [q[1] for q in p.ring]
        a, z = (min(xs), max(xs)), (min(zs), max(zs))
        inside = [
            (max(b[0], a[0]), min(b[1], a[1]), max(b[2], z[0]), min(b[3], z[1])) for b in boards
        ]
        inside = [b for b in inside if b[1] - b[0] > 1e-6 and b[3] - b[2] > 1e-6]
        out += layers(a, z, inside, p.d, p.what) if inside else [p]
        out += [Piece(box(*b), p.d + SASH["board"], "panel") for b in inside]
    return out


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...] in the hall's own frame (s, u, z)."""
    s0, s1 = plan["s"]
    wall = corners.Cornered((s1, plan["u"][1]), 180, s1 - s0, (False, False))
    w, r = plan["window"], plan["recess"]
    frame, boards = _window(w)
    bars = [p for p in frame if p.what == "frame" and p.d == w["back"]]
    pieces = [p for p in frame if p not in bars] + _boards(bars, boards)
    pieces.append(sill(*w["s"], w["sill"]))
    hole = (*w["s"], w["sill"][0], w["head"])
    pieces += layers((s0, s1), (plan["lintel"], plan["top"]), [hole], 0.0, "brown")
    back = plan["piers"]["back"]
    for a0, a1 in plan["piers"]["s"]:
        pieces.append(Piece(box(a0, a1, plan["foot"], plan["lintel"]), back, "brown"))
    pieces.append(Piece(box(*r["s"], plan["foot"], r["floor"]), back, "brown"))
    pieces.append(Piece(box(*r["s"], r["floor"], r["head"]), r["deep"] + 0.1, "brown"))
    pieces = [Piece([(x - s0, z) for x, z in p.ring], p.d, p.what, p.side) for p in pieces]
    skins = slab(wall, flip(pieces, wall.long), thick=r["deep"] + 0.2)
    a = [wall.reach((v, plan["u"][1]))[0] for v in r["s"]][::-1]
    floor = masonry.block(wall, a, (back + 0.02, r["deep"] + 0.02), (r["floor"] - 0.05, r["cover"]))
    b = [wall.reach((v, plan["u"][1]))[0] for v in w["s"]][::-1]
    slope = wedge(wall, *b, (0.0, w["sill"][1]), (w["back"], w["slope"]))
    box_a = [wall.reach((v, plan["u"][1]))[0] for v in r["operator"]["s"]][::-1]
    unit = masonry.block(wall, box_a, (r["deep"] - 0.15, r["deep"] + 0.01), r["operator"]["z"])
    north, south = _doors(plan)
    return [
        ("_doors_north", north, []),
        ("_doors_south_UNVERIFIED", south, []),
        ("", [*skins, ("step", floor), ("sill", slope), ("frame", unit)], []),
        ("_letters", [("bronze", plates(wall, _sign(wall, plan)))], []),
        ("_lamp", _lamp(wall, plan), []),
    ]


def _doors(plan):
    """The glass front as two closed slabs that meet on the middle post, the north one first:
    [[(material key, faces), ...], ...]. The jamb hides the south one in every photograph."""
    r, (x0, x1), mid = plan["recess"], plan["recess"]["s"], plan["recess"]["middle"]
    halves = []
    for a0, a1 in ((x0, mid), (mid, x1)):
        pieces = []
        for p in storefront.pieces({**r, "deep": 0.05}):
            xs = [x for x, _ in p.ring]
            if min(xs) >= a1 - 1e-6 or max(xs) <= a0 + 1e-6:
                continue
            ring = [(min(max(x, a0), a1) - a0, z) for x, z in p.ring]
            pieces.append(Piece(ring, p.d, p.what, p.side))
        wall = corners.Cornered((a1, plan["u"][1] - r["deep"] + 0.05), 180, a1 - a0, (False, False))
        halves.append(slab(wall, flip(pieces, wall.long), thick=0.16))
    return halves


def _sign(wall, plan):
    letters = plan["letters"]
    at = [
        (name, *(wall.reach((v, plan["u"][1]))[0] for v in ends)) for name, *ends in letters["at"]
    ]
    return {**letters, "at": at}


def _lamp(wall, plan):
    """A small white lamp on the south pier: half a cone that hangs on the wall over its light."""
    lamp, back = plan["lamp"], plan["piers"]["back"]
    a, _ = wall.reach((lamp["s"], plan["u"][1]))
    r, (z0, z1), n = lamp["radius"], lamp["z"], 8

    def ring(k, z):
        turn = [math.pi * i / n for i in range(n + 1)]
        front = [(a - k * math.cos(t), back - k * math.sin(t)) for t in turn]
        return [(*wall.at(*p), z) for p in [*front, (a + k, back + 0.01), (a - k, back + 0.01)]]

    low, top = ring(r, z0), ring(0.02, z1)
    m = len(low)
    hood = [[low[i], low[(i + 1) % m], top[(i + 1) % m], top[i]] for i in range(m)]
    deep, z = (back - 0.08, back + 0.005), (z0 - 0.015, z0 + 0.01)
    glow = masonry.block(wall, (a - 0.07, a + 0.07), deep, z)
    return [("lamp", [*hood, low[::-1], top]), ("lamp_glass", glow)]
