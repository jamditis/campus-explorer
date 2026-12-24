"""The glass between the tower and the two halls: one low flat-roofed volume with walls of glass to
the west, the south and the east, and to the north a link that stands on a tan base. Pure; the
frame is the tower's."""

from facade import blocks, curtain
from facade.masonry import block

from . import cover


def parts(plan):
    return [
        ("_glass", _glass(plan), []),
        ("_lamp", _lamp(plan), []),
        ("_link_base", _base(plan), []),
        ("_roof_pads_UNVERIFIED", _pads(plan), []),
    ]


def outline(plan):
    return [tuple(p) for p in plan["ring"]]


def _glass(plan):
    """One shell; the sides inside the halls and behind the tower stay plain."""
    ring, skins = outline(plan), {}
    for g in plan["glass"].values():
        line, long = blocks.side(ring, g["side"])
        ups = curtain.ups(long, g["at"], plan["bar"], plan["ends"])
        grid = (ups, [tuple(v) for v in plan["levels"]], plan["rows"])
        skins[g["side"]] = curtain.skin(line, long, plan["z"], grid, plan["deep"])
    made = blocks.shell(ring, *plan["z"], skins, plan["edge"], plan["roof"])
    return cover.merged({"frame": made.pop("wall")}, {"white": made.pop("dark")}, made)


def _base(plan):
    n = plan["link_base"]
    line, long = blocks.side(outline(plan), n["side"])
    return [("base", block(line, (0.0, long), (-n["out"], n["deep"]), n["z"]))]


def _pads(plan):
    """The dark pads that lie in rows on the white roof."""
    n, faces = plan["pads"], []
    (a, b), z = (v / 2 for v in n["size"]), (plan["roof"] - 0.03, plan["roof"] + n["high"])
    for s, u in n["at"]:
        faces += blocks.box((s - a, s + a), (u - b, u + b), z)
    return [("lamp", faces)]


def _lamp(plan):
    n = plan["lamp"]
    line, _ = blocks.side(outline(plan), 7)
    a = n["at"] - line.start[0]
    return [
        ("white", block(line, (a - n["wide"] / 2, a + n["wide"] / 2), (-n["out"], 0.04), n["z"]))
    ]
