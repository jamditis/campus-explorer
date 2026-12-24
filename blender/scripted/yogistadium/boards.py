"""The boards behind the outfield wall: the scoreboard on its four posts, the long board beside it
and the batter's eye.

Pure: a part is (label, [(material key, faces), ...], rods); a face is a ring of (s, u, z) that
looks out. s runs to the right seen from the field, u away from it; the faces lie at u = 0.
"""

from facade import blocks
from facade.lines import Line
from facade.words import word

from .figures import SHAPES
from .hawk import head
from .shapes import LOW, slab

FACE = Line((0.0, 0.0), 0.0)
PLATE = (-0.01, 0.02)  # how a letter stands on its board: from inside it to before it


def _add(out, key, faces):
    out[key] = out.get(key, []) + faces


def _text(text, a, z, gap=0.16):
    """A line of words; the shares of their widths go by their letters."""
    words, out, at = text.split(), [], a[0]
    size = [sum(max(x for x, _ in SHAPES[c][0]) + gap for c in w) - gap for w in words]
    unit = (a[1] - a[0]) / (sum(size) + 0.45 * (len(words) - 1))
    for w, n in zip(words, size, strict=True):
        out += word(SHAPES, FACE, (at, at + n * unit), z, PLATE, w, gap)
        at += (n + 0.45) * unit
    return out


def _panel(p):
    """The numbers' panel: its frame of white lines, the words over dark windows for the lamps."""
    out, (a0, top) = {}, p["corner"]
    wide, tall = p["size"]
    _add(out, "panel_grey", slab(FACE, (a0, a0 + wide), (top - tall, top), (0.0, 0.3)))
    for x0, x1, y0, y1 in p["lines"]:
        box = (a0 + x0, a0 + x1), (top - y1, top - y0)
        _add(out, "white", slab(FACE, *box, (-0.015, LOW)))
    for x0, x1, y0, y1 in p["windows"]:
        box = (a0 + x0, a0 + x1), (top - y1, top - y0)
        _add(out, "screen", slab(FACE, *box, (-0.02, LOW)))
    for text, x0, x1, y0, y1 in p["words"]:
        letters = _text(text, (a0 + x0, a0 + x1), (top - y1, top - y0))
        _add(out, "digit", letters)
    return out


def _down(faces, a, top):
    """Faces drawn on a wall, turned a quarter so that the word reads downward from `top`."""
    return [[(a + z, d, top - s) for s, d, z in ring] for ring in faces]


def scoreboard(p):
    out = _panel(p["panel"])
    b = p["screen"]
    _add(out, "screen", slab(FACE, b["a"], b["z"], (0.0, 0.3)))
    for c in p["columns"]:
        _add(out, "red_post", slab(FACE, c["a"], c["z"], (-0.12, 0.34)))
        if "word" in c:
            w = c["word"]
            letters = _text(w["text"], (0.0, w["z"][1] - w["z"][0]), (0.0, w["tall"]))
            middle = (c["a"][0] + c["a"][1] - w["tall"]) / 2
            letters = [[(s, d - 0.12, z) for s, d, z in ring] for ring in letters]
            _add(out, "white", _down(letters, middle, w["z"][1]))
    q = p["posts"]
    for a in q["a"]:
        h = q["wide"] / 2
        _add(out, "rust", blocks.box((a - h, a + h), (0.32, 0.32 + 2 * h), tuple(q["z"])))
        _add(out, "concrete", blocks.box((a - 0.4, a + 0.4), (0.05, 0.95), tuple(q["footing"])))
    for z in q["rails"]:
        a0, a1 = q["a"][0], q["a"][-1]
        _add(out, "rust", blocks.box((a0, a1), (0.28, 0.4), (z - 0.08, z + 0.08)))
    return out


def long_board(p, hawk):
    (a0, a1), z, out = p["a"], p["z"], {}
    _add(out, "screen", slab(FACE, (p["red"], a1), z, (0.0, 0.12)))
    _add(out, "red_post", slab(FACE, (a0, p["red"]), z, (0.0, 0.12)))
    h = p["hawk"]
    for key, faces in head(Line((0.0, 0.004), 0.0), hawk, tuple(h["at"]), h["wide"]).items():
        _add(out, key, faces)
    for w in p["words"]:
        _add(out, "white", _text(w["text"], w["a"], w["z"]))
    for a in p["trophies"]["a"]:  # three cups as they show from the seats: a stand, an arch, a head
        for key, x0, x1, z0, z1 in p["trophies"]["plates"]:
            _add(out, key, slab(FACE, (a + x0, a + x1), (z0, z1), (-0.02, LOW)))
    n = p["ribs"]  # the sheet metal at the back
    for i in range(n):
        a = a0 + (a1 - a0) * (i + 0.5) / n
        _add(
            out,
            "rail",
            slab(FACE, (a - 0.05, a + 0.05), (z[0] + 0.03, z[1] - 0.03), (0.12 - LOW, 0.16)),
        )
    for a in p["posts"]["a"]:
        box = (a - 0.06, a + 0.06), (0.155, 0.275), tuple(p["posts"]["z"])
        _add(out, "vent", blocks.box(*box))
    return out


def eye(p):
    """The dark board behind the pitcher in the batter's view, with the posts at its back."""
    out = {"eye": slab(FACE, (0.0, p["long"]), p["z"], (0.0, p["thick"]))}
    for i in range(p["posts"]):
        a = 0.3 + (p["long"] - 0.6) * i / (p["posts"] - 1)
        box = (a - 0.07, a + 0.07), (p["thick"] - LOW, p["thick"] + 0.14)
        _add(out, "black", blocks.box(*box, (p["z"][0], p["z"][1] - 0.1)))
    return out


def parts(p):
    if "screen" in p:
        return [("", list(scoreboard(p).items()), [])]
    if "red" in p:
        return [("", list(long_board(p, p["hawkhead"]).items()), [])]
    return [("", list(eye(p).items()), [])]
