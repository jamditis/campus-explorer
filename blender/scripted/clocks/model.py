"""Clocks on the campus's towers (`style` "tower_clock"): a fixed dial and two hands that turn.

A plan entry is one clock (footprint.json). Its dial is one mesh, `SW_clock_<name>_dial_UNVERIFIED`.
Each hand is an object of its own, `CLOCK_<name>_hour` and `CLOCK_<name>_minute`, modelled standing
at twelve with its origin on the axis of the dial. Its `clock` property tells the viewer
(viewer/clocks.js) which hand it is and what it turns about: `centre` and `axis` (out of the wall)
in Blender world coordinates. The hands stay nodes of their own through the export: a material of
its own keeps each out of the export's join (told apart by a `clock_hand` extra, since the export's
dedup ignores names), and export_web.py keeps the property.
"""

import kit
from clocks import dial

BLACK, WHITE = "#232427", "#dcdfe0"
MATT = 0.8  # roughness, UNVERIFIED: at 0.5 a dial that faces a low sun shone brown


def _slab(builder, sheet, place, material, front=True):
    """The sheet as a body: its face, if it shows, and the sides that go back from its edges. The
    sides have corners of their own, so the flat face keeps one normal and few vertices."""
    if front:
        corners = [place(x, y, sheet["front"]) for x, y in sheet["verts"]]
        builder.faces(corners, sheet["faces"], material, smooth=True)
    verts = []
    for edge in dial.rim(sheet):
        back = dial.side_back(sheet, edge)
        if back is not None:
            a, b = (sheet["verts"][i] for i in edge)
            front_a, front_b = place(*a, sheet["front"]), place(*b, sheet["front"])
            verts += [front_a, place(*a, back), place(*b, back), front_b]
    sides = [tuple(range(k, k + 4)) for k in range(0, len(verts), 4)]
    builder.faces(verts, sides, material)


def build(plan, _name):
    """The dial and the two hands of one clock, under the names that the viewer looks for."""
    style, radius = plan["dial"], plan["radius"]
    at = dial.placer(plan["centre"], plan["facing"])
    paint = {
        "black": kit.mat("paint", "clock_black", kit.srgb(BLACK), MATT),
        "white": kit.mat("paint", "clock_white", kit.srgb(WHITE), MATT),
    }
    b = kit.Builder(f"SW_{plan['zone']}_{plan['name']}_dial_UNVERIFIED")
    for sheet in dial.dial(style, radius):
        _slab(b, sheet, at, paint[sheet["colour"]])
    _slab(b, dial.arbor(style, radius), at, paint["black"], front=False)
    out = [b.finish(weld=0, recalc=False)]

    centre, tip = at(0, 0), at(0, 0, 1)
    axis = [round(q - p, 6) for p, q in zip(centre, tip, strict=True)]

    def from_centre(x, y, off):
        return tuple(q - p for p, q in zip(centre, at(x, y, off), strict=True))

    for which in ("hour", "minute"):
        node = f"CLOCK_{plan['name']}_{which}"
        black = kit.mat("paint", node.lower(), kit.srgb(BLACK), MATT)
        black["clock_hand"] = node
        b = kit.Builder("SW_" + node)  # renamed below, as a door leaf is
        _slab(b, dial.hand(style, which, radius), from_centre, black)
        ob = b.finish(weld=0, recalc=False)
        ob.name, ob.location = node, centre
        ob["clock"] = {
            "id": plan["name"],
            "hand": which,
            "centre": [round(c, 4) for c in centre],
            "axis": axis,
        }
        out.append(ob)
    return out
