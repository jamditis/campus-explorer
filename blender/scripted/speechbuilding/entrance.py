"""The two lines of raised letters on the panel over the west entrance. Pure; a part is (label,
[(material key, faces), ...], rods)."""

from facade.lines import Line

from . import letters


def parts(plan):
    wall, faces = Line((plan["face"], 0.0), 270), []
    for v in plan["lines"]:
        faces += letters.word(wall, v["text"], [-u for u in v["u"]], v["z"], plan["off"])
    return [("_name", [("letter", faces)], [])]
