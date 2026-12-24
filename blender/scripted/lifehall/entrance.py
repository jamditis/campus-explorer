"""The entrance in the tower's west wall: the cast stone surround that steps back to the dark red
glazing, the red panel with the gold letters, two pairs of doors, lamps and what else hangs beside
them. Pure. The surround and the glazing fill a hole in the tower's wall (facade/inlay.py)."""

import math

from ccom import glazing
from ccom.fittings import wedge_lamps
from facade import doorleaf, surround
from facade.lines import Line
from facade.masonry import block
from facade.patchwork import Piece, around, box

from . import letters


def _arch(plan, s0):
    return dict(plan["arch"], at=plan["arch"]["at"] - s0)


def inlay(plan, s0):
    """(pieces, the outline they fill) on the west wall whose line starts at `s0`."""
    a, g = _arch(plan, s0), plan["glazing"]
    at, half, front = a["at"], a["hole"], g["front"]
    bar, m, (p0, p1) = g["bar"] / 2, g["mullions"], g["panel"]["z"]
    o = {"at": at, "half": half, "spring": a["spring"], "foot": p1 - g["edge"] + bar}
    lights = glazing.lights(o, dict(g, foot=o["foot"]), m, [g["transom"]])
    ups = [-half + g["edge"] - bar, *m, half - g["edge"] + bar]
    red = [(at + ups[0] + bar, at + m[0] - bar), (at + m[0] + bar, at + m[-1] - bar)]
    red.append((at + m[-1] + bar, at + ups[-1] - bar))
    red = [box(x, y, p0, p1 - 2 * bar) for x, y in red]
    h, foot = g["head"], a["foot"]
    post, jamb = g["post"] / 2, g["jamb"]
    ways = [(at - half + jamb, at - post), (at + post, at + half - jamb)]
    whole = surround.hoop(a, half)
    low = [(at - half, foot)]
    for x, y in ways:
        low += [(x, foot), (x, h), (y, h), (y, foot)]
    frame = [Piece(r, front, "frame") for r in around([*low, *whole[1:]], [*lights, *red])]
    pieces = surround.steps(a, a["orders"], a["out"]) + frame
    pieces += [Piece(r, front + g["deep"], "glass", "frame") for r in lights]
    pieces += [Piece(r, front + g["panel"]["deep"], "frame") for r in red]
    pieces += [Piece(box(x, y, foot, h), front + g["behind"], "glass", "frame") for x, y in ways]
    return pieces, surround.hoop(a, a["outer"])


def _bars(plan, line):
    """The fin over the lower row of panes and the flat caps that run down the frame."""
    a, g, fin, faces = plan["arch"], plan["glazing"], plan["glazing"]["fin"], []
    at, half, front = a["at"], a["hole"], g["front"]
    r = math.sqrt(half**2 - max(g["transom"] - a["spring"], 0.0) ** 2) + fin["over"]
    z, d = g["transom"] - 0.008, (front - fin["out"], front + 0.02)
    faces += block(line, (at - r, at + r), d, (z - fin["thick"], z))
    p0, p1 = g["panel"]["z"]
    d = (front - g["cap"], front + 0.02)
    for x in g["mullions"]:
        top = a["spring"] + math.sqrt(half**2 - x**2) - 0.03
        faces += block(line, (at + x - 0.02, at + x + 0.02), d, (z + 0.004, top))
        faces += block(
            line, (at + x - 0.02, at + x + 0.02), d, (p1 - 0.05, z - fin["thick"] - 0.004)
        )
    return [("frame", faces)]


def _doors(plan, line):
    """Two pairs of glazed leaves, closed: frames, panes, bars, bows, hinges and the stops at
    their feet."""
    a, g, n = plan["arch"], plan["glazing"], plan["doors"]
    out, back = {"frame": [], "glass": [], "steel": []}, g["front"] + n["back"]
    z0, z1, half = n["z"][0], g["head"] - 0.006, a["hole"]
    for hinge, way in ((a["at"] - half + g["jamb"], 1), (a["at"] - g["post"] / 2, -1),
                       (a["at"] + g["post"] / 2, 1), (a["at"] + half - g["jamb"], -1)):  # fmt: skip
        wide = (half - g["jamb"] - g["post"] / 2) / 2 - 0.004
        for key, faces in doorleaf.leaf(wide, z0, z1, back, n["leaf"]).items():
            for ring in faces:
                q = [(*line.at(hinge + way * (x + 0.002), d), z) for x, d, z in ring]
                out[key].append(q if way > 0 else q[::-1])
        h, d = n["hinges"], (back - n["leaf"]["thick"] / 2 - 0.016, back)
        for z in h["z"]:
            at = hinge + way * h["off"]
            ends, up = (at - h["half"], at + h["half"]), (z - h["high"], z + h["high"])
            out["steel"] += block(line, ends, d, up)
        at, stop = hinge + way * n["stop"][0], n["stop"][1]
        out["steel"] += block(line, (at - 0.018, at + 0.018), d, (stop - 0.04, stop + 0.04))
    ends = (a["at"] - half + 0.01, a["at"] + half - 0.01)
    plate = (g["front"] - 0.05, g["front"] + g["behind"] - 0.01)
    out["steel"] += block(line, ends, plate, (z0 - 0.25, z0 - 0.008))
    return list(out.items())


def _fittings(plan, line):
    """The two wedge lamps, the fire alarm and the two dark readers in the reveal."""
    n, a = plan["fittings"], plan["arch"]
    m, r = n["alarm"], n["reader"]
    red = block(
        line,
        (m["s"] - m["half"], m["s"] + m["half"]),
        (-m["out"], 0.02),
        (m["z"] - m["half"], m["z"] + m["half"]),
    )
    dark = []
    for side in (-1, 1):
        x = sorted((a["at"] + side * (a["hole"] - 0.015), a["at"] + side * (a["hole"] + 0.04)))
        d = (plan["glazing"]["front"] - r["out"], plan["glazing"]["front"] + 0.02)
        dark += block(line, x, d, (r["z"] - 0.075, r["z"] + 0.075))
    return [*wedge_lamps(line, n["lamps"]["at"], n["lamps"]), ("alarm", red), ("flashing", dark)]


def parts(plan):
    line, t = Line((0.0, plan["u"]), 0), plan["letters"]
    front = plan["glazing"]["front"] + plan["glazing"]["panel"]["deep"]
    gold = letters.line_of(line, t["s"], t["z"], t["text"], (-front - 0.01, t["out"] - front))
    return [
        ("_entrance_bars", _bars(plan, line), []),
        ("_doors", _doors(plan, line), []),
        ("_letters", [("gold", gold)], []),
        ("_entrance_fittings", _fittings(plan, line), []),
    ]
