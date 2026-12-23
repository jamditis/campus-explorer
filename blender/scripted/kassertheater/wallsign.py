"""The theatre's name on the terrace's wall toward the court: two lines of letters, and the two
light bars on brackets that shine on them. Pure, like street.py; the numbers are in arcades.json
under `sign`, with `a` along the wall as the terrace's s."""

from facade.lines import Line
from facade.masonry import block

from . import letters


def places(text, middle, wide, tall, space):
    """The left edge of every letter of a line `wide` from end to end: each as broad as it is, even
    gaps between them, and a word's gap `space` times the letters' height wider."""
    glyphs = [None if c == " " else letters.glyph(c) for c in text]
    broad = [0.0 if g is None else max(x for ring in g for x, _ in ring) * tall for g in glyphs]
    words = glyphs.count(None)
    gap = (wide - sum(broad) - words * space * tall) / (len(text) - 1 - words)
    out, a = [], middle - wide / 2
    for g, b in zip(glyphs, broad, strict=True):
        if g is None:
            a += space * tall
        else:
            out.append((g, a))
            a += b + gap
    return out


def sign(plan):
    """The letters, the bars with their lit undersides, and the brackets that hold them."""
    p = plan["sign"]
    line, near, far, text = Line((0.0, p["face"]), 0.0), *p["off"], []
    for words, wide, (z0, z1) in p["lines"]:
        for rings, a in places(words, p["middle"], wide, z1 - z0, p["space"]):
            text += letters.plate(line, a, (z0, z1), rings, (near, far))
    lights, body, lens, dark = p["lights"], [], [], []
    (o0, o1), (z0, z1) = lights["out"], lights["z"]
    for a, b in lights["bars"]:
        body += block(line, (a, b), (-o1, -o0), (z0, z1))
        lens += block(line, (a + 0.03, b - 0.03), (0.02 - o1, -0.02 - o0), (z0 - 0.012, z0 + 0.01))
    for a in lights["arms"]:
        dark += block(line, (a - 0.02, a + 0.02), (0.02 - o1, 0.01), (z1 - 0.01, z1 + 0.025))
        dark += block(line, (a - 0.045, a + 0.045), (-0.015, 0.02), (z0 - 0.02, z1 + 0.04))
    return [("letter", text), ("silver", body), ("lens", lens), ("bronze", dark)]
