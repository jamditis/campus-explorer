"""The gold letters LIFE HALL over the doors: plain, rather narrow capitals one unit high, after the
photographs of 2023 and 2026. Pure."""

from facade.patchwork import area
from kassertheater.letters import plate

PEN = 0.165  # a stroke
SPACE = 0.36  # between the words


def _bars(w, rows):
    """An upright with arms: `rows` are (foot, length), the lowest first."""
    right = [(PEN, 0.0)] if rows[0][0] > 0 else []
    for z, long in rows:
        right += [(PEN, z)] if z > 0 else []
        right += [(long, z), (long, z + PEN)]
        right += [(PEN, z + PEN)] if z + PEN < 1 else []
    ring = [(0.0, 0.0), *right, (0.0, 1.0)]
    assert area(ring) > 0
    return [ring]


def _h(w=0.56):
    low, high = 0.44, 0.44 + PEN
    ring = [(0, 0), (PEN, 0), (PEN, low), (w - PEN, low), (w - PEN, 0), (w, 0), (w, 1)]
    return [[*ring, (w - PEN, 1), (w - PEN, high), (PEN, high), (PEN, 1), (0, 1)]]


def _a(w=0.62, p=0.18, low=0.2, high=0.34):
    """Two halves that meet in the middle, so that the opening needs no hole."""
    mid, lean = w / 2, (w / 2 - 0.09)
    x = lambda z: lean * z  # noqa: E731  the outer edge at a height
    top = (mid - p) / lean  # where the two inner edges meet
    half = [(0, 0), (p, 0), (p + x(low), low), (mid, low), (mid, high)]
    half += [(p + x(high), high), (mid, top), (mid, 1), (x(1), 1)]
    return [half, [(w - a, z) for a, z in reversed(half)]]


GLYPHS = {
    "A": _a(),
    "E": _bars(0.44, [(0, 0.44), (0.42, 0.4), (1 - PEN, 0.44)]),
    "F": _bars(0.43, [(0.42, 0.39), (1 - PEN, 0.43)]),
    "H": _h(),
    "I": [[(0, 0), (PEN, 0), (PEN, 1), (0, 1)]],
    "L": _bars(0.42, [(0, 0.42)]),
}


def width(letter):
    return max(x for ring in GLYPHS[letter] for x, _ in ring)


def line_of(line, ends, z, text, off):
    """The faces of a line of letters between two places `ends` of the wall and two levels."""
    tall = z[1] - z[0]
    whole = sum(SPACE if c == " " else width(c) for c in text)
    gap = ((ends[1] - ends[0]) / tall - whole) / (len(text) - 1)
    a, faces = ends[0], []
    for c in text:
        if c != " ":
            faces += plate(line, a, z, GLYPHS[c], off)
        a += tall * ((SPACE if c == " " else width(c)) + gap)
    return faces
