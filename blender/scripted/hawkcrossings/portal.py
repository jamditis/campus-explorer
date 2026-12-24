"""The entrances of Hawk Crossings: a red portal that stands before the wall with a stepped cornice,
a shallow arch over a recess and one or two doors in it, a lantern beside it; and the hood over the
doors in the inner corners between two sections. Pure; heights count from a group's level."""

import math

from facade import masonry
from facade.blocks import box
from facade.mass import upright
from facade.outline import Outline
from facade.patchwork import Piece, arc, around
from facade.relief import Patch

from . import shape


def _place(plan, k):
    """(the level of a section, u of its lower wall)."""
    group, sec, _ = shape.sections(plan)[k]
    over = 0.0 if group.get("plain") else plan["design"]["overhang"]
    return group, shape.level(group), sec["u"][0] + over


def _arch(a0, a1, foot, spring, rise, parts=10):
    """An opening whose head is a shallow arc, `rise` higher in its middle."""
    half = (a1 - a0) / 2
    r = (half * half + rise * rise) / (2 * rise)
    turn = math.degrees(math.asin(half / r))
    middle = ((a0 + a1) / 2, spring + rise - r)
    return [(a0, foot), (a1, foot), *arc(middle, r, 90 - turn, 90 + turn, parts)]


def _rect(a0, a1, z0, z1):
    return [(a0, z0), (a1, z0), (a1, z1), (a0, z1)]


def portal(plan, p):
    """{material: faces} of one portal."""
    n = plan["design"]["portal"]
    group, top, low = _place(plan, p["section"])
    (s0, s1), front, back = p["s"], low - n["out"], low + n["back"]
    ring = [(s0, front), (s1, front), (s1, back), (s0, back)]
    body = Outline(ring, (group["foot"], top + n["cornice"][0]["z"][0]), {"front": 0})
    spring, step, sill = top + n["spring"], top + n["landing"], top + n["sill"]
    wide = s1 - s0
    a0, a1 = n["margin"], wide - n["margin"]
    hole = _arch(a0, a1, step, spring, n["rise"])
    edge = _rect(0.05, wide - 0.05, step - 0.1, body.z[1] - 0.03)
    pieces = [Piece(r, 0.0, "portal") for r in around(edge, [hole])]
    pieces.append(Piece(_rect(a0, a1, step, sill), n["step"], "step"))
    pieces += _doors(n, p, (a0, a1), sill, top, _arch(a0, a1, sill, spring, n["rise"])[2:])
    body.panel("front", (s0 + 0.05, s1 - 0.05), (edge[0][1], edge[2][1]), pieces)
    out = body.faces("portal", "portal")
    out.setdefault("cornice", []).extend(_cornice(n, top, (s0, s1), (front, back)))
    line = body.line("front")
    out["steel"] = _levers(n, p, line, (a0, a1), sill)
    return out


def _bays(n, p, a0, a1):
    """The middles of the doors, and the post between two."""
    m = (a0 + a1) / 2
    if p["doors"] == 1:
        return [m], None
    half = n["post"] / 2
    return [(a0 + m - half) / 2, (a1 + m + half) / 2], (m - half, m + half)


def _leaf(n, p):
    """How far the doors of a portal and their panes lie behind its front."""
    deep = p.get("leaf_back", n["leaf_back"])
    return n["recess"] + deep, n["recess"] + deep + min(0.02, deep / 2)


def _doors(n, p, ends, sill, top, arch):
    """What fills the recess over its step: the back, the frames, the leaves with their panes."""
    (a0, a1), head, f = ends, top + n["head"], n["frame"]
    bays, post = _bays(n, p, a0, a1)
    pieces, notches = [], []
    for m in bays:
        d0, d1 = m - n["leaf"] / 2, m + n["leaf"] / 2
        notches.append((d0 - f, d1 + f, head + f))
        jamb = [(d0 - f, sill), (d0, sill), (d0, head), (d1, head), (d1, sill), (d1 + f, sill),
                (d1 + f, head + f), (d0 - f, head + f)]  # fmt: skip
        pieces.append(Piece(jamb, n["recess"] - 0.02, "frame"))
        lites, panels = ([_rect(d1 - x1, d1 - x0, top + z0, top + z1)
                          for (x0, x1), (z0, z1) in n[what][p["door"]]]
                         for what in ("lites", "panels"))  # fmt: skip
        leaf, pane = _leaf(n, p)
        key = p.get("leaf", "door")
        pieces += [
            Piece(r, leaf, key, "frame") for r in around(_rect(d0, d1, sill, head), lites + panels)
        ]
        pieces += [Piece(r, leaf + n["panel"], key, key) for r in panels]
        pieces += [Piece(r, pane, "glass", key) for r in lites]
    if post:
        notches.insert(1, (*post, head + f))
        pieces.append(Piece(_rect(*post, sill, head + f), 0.03, "portal"))
    foot = [(a0, sill)]
    for x0, x1, h in notches:
        foot += [(x0, sill), (x0, h), (x1, h), (x1, sill)]
    pieces.append(Piece([*foot, (a1, sill), *arch], n["recess"], "portal"))
    return pieces


def _levers(n, p, line, ends, sill):
    """The lever of each door, on the side of its lock."""
    out, d = [], _leaf(n, p)[0]
    for m in _bays(n, p, *ends)[0]:
        a = m + n["leaf"] / 2 - 0.07
        out += masonry.block(line, (a - 0.11, a), (d - 0.05, d - 0.028), (sill + 0.8, sill + 0.82))
        out += masonry.block(
            line, (a - 0.025, a), (d - 0.028, d + 0.01), (sill + 0.74, sill + 0.88)
        )
    return out


def _cornice(n, top, s, u):
    """The bands of the cornice, each standing out over the one below; the last one flares."""
    faces = []
    for band in n["cornice"]:
        (z0, z1), (o0, o1) = band["z"], band["out"]
        rear = u[1] - band.get("short", 0.0)
        low, high = (
            [
                (s[0] - o, u[0] - o, top + z),
                (s[1] + o, u[0] - o, top + z),
                (s[1] + o, rear, top + z),
                (s[0] - o, rear, top + z),
            ]
            for o, z in ((o0, z0), (o1, z1))
        )
        faces += [[low[i], low[(i + 1) % 4], high[(i + 1) % 4], high[i]] for i in range(4)]
        faces += [low[::-1], high]
    return faces


def lantern(plan, p, side):
    """The lantern beside a portal's arch: {material: faces}."""
    n, m = plan["design"]["portal"], plan["design"]["lantern"]
    _, top, low = _place(plan, p["section"])
    s = p["s"][1] - m["in"] if side == "right" else p["s"][0] + m["in"]
    front, z, w = low - n["out"], top + m["z"], m["wide"] / 2
    u1 = front - m["gap"]
    u0 = u1 - m["wide"]
    lamp = box((s - 0.055, s + 0.055), (front - m["gap"] - 0.01, front + 0.01), (z, z + 0.22))
    lamp += box((s - w - 0.012, s + w + 0.012), (u0 - 0.012, u1 + 0.012), (z - 0.02, z))
    lamp += _hat((s, (u0 + u1) / 2), w + 0.03, 0.03, z + m["tall"], z + m["tall"] + 0.06)
    bar = 0.012
    for x in (s - w, s + w - bar):
        for y in (u0, u1 - bar):
            lamp += box((x, x + bar), (y, y + bar), (z, z + m["tall"]))
    e = 0.015
    glass = box((s - w + e, s + w - e), (u0 + e, u1 - e), (z + 0.002, z + m["tall"] - 0.002))
    return {"lamp": lamp, "lamp_glass": glass}


def _hat(at, wide, tip, z0, z1):
    low, high = (
        [(at[0] - w, at[1] - w, z), (at[0] + w, at[1] - w, z), (at[0] + w, at[1] + w, z),
         (at[0] - w, at[1] + w, z)]
        for w, z in ((wide, z0), (tip, z1))
    )  # fmt: skip
    sides = [[low[i], low[(i + 1) % 4], high[(i + 1) % 4], high[i]] for i in range(4)]
    return [*sides, low[::-1], high]


def hood(plan, p):
    """The hood in an inner corner: the portal's cornice on a short head that ends below in an arc,
    and under it a door in a flat red frame on the wall."""
    n, h = plan["design"]["portal"], plan["design"]["hood"]
    group, top, low = _place(plan, p["section"])
    s0, s1 = p["s"]
    line = shape.body(plan, group, (0, 1), plan["design"]["overhang"]).line(f"front{p['section']}")
    a0, a1 = (s - line.start[0] for s in (s0, s1))
    z1, spring = top + n["cornice"][0]["z"][0], top + n["spring"]
    under = _arch(a0, a1, 0, spring, n["rise"])[2:]
    p1 = a1 + h["pier"]  # the arc ends short of the corner side, on a pier that stops there too
    head = [*reversed(under), (p1, spring), (p1, z1), (a0, z1)]
    out = {"portal": upright(line, head, (-n["out"], 0.02))}
    out["cornice"] = _cornice(n, top, (s0, s1), (low - n["out"], low + 0.16))
    m, f = (a0 + a1) / 2 + h["shift"], n["frame"]
    d0, d1 = m - n["leaf"] / 2, m + n["leaf"] / 2
    sill = top + n["sill"]
    z = (sill - 0.03, top + n["head"] + f)
    ring = [line.at(a, d) for a, d in ((d0 - f, -h["out"]), (d1 + f, -h["out"]),
                                       (d1 + f, 0.02), (d0 - f, 0.02))]  # fmt: skip
    slab = Outline(ring, z, {"face": 0})
    t0, t1 = f, f + n["leaf"]
    slab.patches["face"] = [Patch(t0, t1, sill, top + n["head"], h["leaf_back"], "door")]
    for (x0, x1), (y0, y1) in n["lites"][p["door"]]:
        cut = Patch(t1 - x1, t1 - x0, top + y0, top + y1, h["leaf_back"] + 0.015, "glass")
        slab.patches["face"].append(cut)
    for key, faces in slab.faces("frame", "frame").items():
        out.setdefault(key, []).extend(faces)
    out["step"] = masonry.block(line, (d0 - f - 0.1, d1 + f + 0.1), (-0.34, 0.02),
                                (group["foot"], sill - 0.012))  # fmt: skip
    return out
