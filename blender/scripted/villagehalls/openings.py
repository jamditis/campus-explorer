"""The one window unit of the halls and the doors, as patches on the walls of an Outline."""

import zlib

from facade import transoms
from facade.relief import Patch


def drawn(lights, *place):
    """What shows behind the glass of a window's lights, (transom, sash) each: in the photographs
    most blinds hang down behind the transom and many go on behind the sash, where the insect
    screen darkens them. Which ones is chosen by the window's place, always the same way."""
    out = []
    for k in range(lights):
        dice = zlib.crc32(repr((*place, k)).encode()) % 100
        out.append(("blind" if dice < 88 else "glass", "screened" if dice < 55 else "glass"))
    return out


def window(body, side, middle, head, g, kind="single", surround=False, tall=None, panes=None):
    """A window round its middle: `single`, `small`, `wide` (two lights), or
    without a transom a `slit` or the `narrow` one of the base storey."""
    if kind in ("slit", "narrow"):
        wide = g[kind] if tall else g[kind][0]
        tall = tall or g[kind][1]
        places, z = body.a(side, middle - wide / 2, middle + wide / 2), (head - tall, head)
        sill, bar, back = g["sill"], g["bar"], g["back"]
        (a0, a1), low = places, z[0] + sill[0]
        made = [
            Patch(a0, a1, low, head, back, "bronze"),
            Patch(a0 - sill[2], a1 + sill[2], z[0], low, -sill[1], "bronze"),
            Patch(a0 + bar, a1 - bar, low + bar, head - bar, back + g["deep"], "glass"),
        ]
    else:
        places = body.a(side, middle - g[kind] / 2, middle + g[kind] / 2)
        lights = 2 if kind == "wide" else 1
        made = transoms.patches(
            places, (head - (tall or g["tall"]), head), g, lights, surround, panes=panes
        )
    body.patches.setdefault(side, []).extend(made)


def rows(body, n, plan, column, storeys):
    """The windows of a column entry in those of its rows that `storeys` has; the plan's
    `moved` are the hall's own exceptions: [side, middle, row, where it is]."""
    moved, side = plan.get("moved", ()), column["side"]
    for kind in ("single", "small", "wide", "narrow"):
        for middle in column.get(kind, ()):
            for row in storeys:
                if row not in column.get("rows", (0, 1, 2, 3, 4)):
                    continue
                at = [m[3] for m in moved if m[:3] == [side, middle, row]]
                framed = kind == "wide" and row < 4 or row in column.get("surround", ())
                place = at[0] if at else middle
                arch = column.get("arch", {})
                head = arch.get("head", n["heads"][row])
                panes = drawn(2 if kind == "wide" else 1, plan["name"], side, middle, row)
                g, tall = n["window"], arch.get("tall")
                window(body, side, place, head, g, kind, framed, tall, panes)


def arches(body, n):
    """The flat arches in the heads of some windows of the base storey: closed corners of wall."""
    out, deep = [], n["window"]["back"] + 0.02
    for column in n["columns"]:
        for kind in ("single", "wide", "narrow") if "arch" in column else ():
            for middle in column.get(kind, ()):
                half, arch = n["window"][kind] / 2, column["arch"]
                a = body.a(column["side"], middle - half, middle + half)
                line = body.line(column["side"])
                out += transoms.arched(line, a, arch["head"], arch["rise"], deep)
    return out


def doorway(body, side, n, floor, d=0.0):
    """The entrance: a deep recess, and in its back a pair of glazed doors in a black frame."""
    w, wall = n["doorway"], body.patches.setdefault(side, [])
    back = d + w["back"]
    wall.append(Patch(*body.a(side, *w["at"]), floor, w["head"], back, "wall"))
    a0, a1 = body.a(side, *w["door"])
    wall.append(Patch(a0, a1, floor, w["door_head"], back + 0.05, "bronze"))
    b, middle = w["bar"], (a0 + a1) / 2
    for left, right in ((a0 + b, middle - b / 2), (middle + b / 2, a1 - b)):
        for z in ((floor + w["kick"], w["push"] - 0.05), (w["push"] + 0.05, w["door_head"] - 0.2)):
            wall.append(Patch(left, right, *z, back + 0.08, "glass"))


def service(body, side, places, floor, head):
    """White metal doors, one leaf to a metre, in a frame a little behind the wall."""
    a0, a1 = body.a(side, *places)
    wall = body.patches.setdefault(side, [])
    wall.append(Patch(a0, a1, floor, head, 0.04, "door"))
    leaves = max(1, round(a1 - a0))
    for k in range(leaves):
        x0, x1 = (a0 + (a1 - a0) * j / leaves for j in (k, k + 1))
        wall.append(Patch(x0 + 0.05, x1 - 0.05, floor + 0.02, head - 0.05, 0.07, "door"))
