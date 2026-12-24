"""The two lines of raised letters in the arcade: upright capitals with even strokes. The shapes
come from coleexterior/capitals.py, the G from finleyhall/letters.py. Pure."""

from coleexterior.capitals import GAP, OTHER, WIDE, rings
from finleyhall.letters import OWN
from kassertheater.letters import plate


def _glyph(name, wide):
    if name != "G":
        return rings(name, wide)
    k = wide / max(x for ring in OWN[name] for x, _ in ring)
    return [[(x * k, y) for x, y in ring] for ring in OWN[name]]


def line_of(line, text, a, z, off):
    """The letters of `text` as closed plates between two values each of `a` and of `z`, and between
    the two distances `off` before the wall."""
    tall, x, places = z[1] - z[0], 0.0, []
    for c in text:
        wide = WIDE.get(c, OTHER)
        places.append((c, x, wide))
        x += wide + (0 if c == " " else GAP)
    k = (a[1] - a[0]) / ((x - GAP) * tall)
    return [
        face
        for c, at, wide in places
        if c != " "
        for face in plate(line, a[0] + at * k * tall, z, _glyph(c, wide * k), off)
    ]
