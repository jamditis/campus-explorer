"""The sign of the emergency phone beside the north door: white letters and a handset on red, with a
thin white border. Pure; a letter is an outline on a field four or five units wide and six high."""

from facade import patchwork
from facade.lines import Line
from facade.patchwork import Piece, around, box

LETTERS = {
    "E": (4, [(0, 0), (4, 0), (4, 1), (1, 1), (1, 2.5), (3.5, 2.5), (3.5, 3.5), (1, 3.5), (1, 5),
              (4, 5), (4, 6), (0, 6)]),
    "M": (5, [(0, 0), (1, 0), (1, 4), (2.5, 1.5), (4, 4), (4, 0), (5, 0), (5, 6), (4, 6),
              (2.5, 3.3), (1, 6), (0, 6)]),
    "R": (4.2, [(0, 0), (1, 0), (1, 2.2), (2, 2.2), (3, 0), (4.2, 0), (3.1, 2.4), (4, 3), (4, 5.2),
                (3.2, 6), (0, 6)]),
    "G": (4, [(0, 1), (1, 0), (4, 0), (4, 3.2), (2.2, 3.2), (2.2, 2.3), (3, 2.3), (3, 1), (1, 1),
              (1, 5), (4, 5), (4, 6), (1, 6), (0, 5)]),
    "N": (4, [(0, 0), (1, 0), (1, 4), (3, 0), (4, 0), (4, 6), (3, 6), (3, 2), (1, 6), (0, 6)]),
    "C": (4, [(0, 1), (1, 0), (4, 0), (4, 1), (1, 1), (1, 5), (4, 5), (4, 6), (1, 6), (0, 5)]),
    "Y": (4, [(1.5, 0), (2.5, 0), (2.5, 2.6), (4, 6), (2.9, 6), (2, 3.8), (1.1, 6), (0, 6),
              (1.5, 2.6)]),
    "P": (4, [(0, 0), (1, 0), (1, 2.2), (3.2, 2.2), (4, 3), (4, 5.2), (3.2, 6), (0, 6)]),
    "H": (4, [(0, 0), (1, 0), (1, 2.5), (3, 2.5), (3, 0), (4, 0), (4, 6), (3, 6), (3, 3.5),
              (1, 3.5), (1, 6), (0, 6)]),
    "O": (4, [(0, 1), (1, 0), (3, 0), (4, 1), (4, 5), (3, 6), (1, 6), (0, 5)]),
}  # fmt: skip
COUNTERS = {"R": box(1, 3, 3.2, 5), "P": box(1, 3, 3.2, 5), "O": box(1, 3, 1, 5)}
HANDSET = [(0.3, 0), (1, 0.25), (0.85, 1.1), (0.55, 1.1), (0.45, 2), (0.45, 3), (0.55, 3.9),
           (0.85, 3.9), (1, 4.75), (0.3, 5), (0, 4), (0, 1)]  # fmt: skip


def word(text, middle, foot, unit):
    """[(outline, its counter or None), ...] of a word set round `middle`."""
    wide = sum(LETTERS[c][0] + 1 for c in text) - 1
    x, out = middle - wide * unit / 2, []
    for c in text:
        placed = [[(x + a * unit, foot + z * unit) for a, z in ring]
                  for ring in (LETTERS[c][1], COUNTERS.get(c)) if ring]  # fmt: skip
        out.append((placed[0], placed[1] if len(placed) > 1 else None))
        x += (LETTERS[c][0] + 1) * unit
    return out


def board(s, reach, z, thick):
    """The sign's closed body, square to the wall at `s`: {what: faces}. Both faces read alike."""
    long, (z0, z1), edge = reach[1] - reach[0], z, 0.012
    k = z1 - z0
    outer, field = box(0, long, z0, z1), box(edge, long - edge, z0 + edge, z1 - edge)
    white = [([(0.05 * long + 0.17 * long * a, z0 + k * (0.1 + 0.16 * y)) for a, y in HANDSET],
              None)]  # fmt: skip
    white += word("EMERGENCY", 0.62 * long, z0 + 0.5 * k, 0.0085)
    white += word("PHONE", 0.62 * long, z0 + 0.3 * k, 0.0085)
    pieces = [Piece(r, 0, "box") for r in around(outer, [field])]
    pieces += [Piece(r, 0, "red") for r in around(field, [ring for ring, _ in white])]
    for ring, counter in white:
        pieces += [Piece(r, 0, "box") for r in around(ring, [counter] if counter else [])]
        pieces += [Piece(counter, 0, "red")] if counter else []
    # one half looks north and one south; they meet in the middle, so neither needs a back
    looks = Line((s - thick / 2, -reach[0]), 270), Line((s + thick / 2, -reach[1]), 90)
    halves = [patchwork.skin(line, pieces, thick / 2, "back") for line in looks]
    return {what: halves[0][what] + halves[1][what] for what in ("red", "box")}
