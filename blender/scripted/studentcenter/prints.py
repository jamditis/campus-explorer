"""What is printed on the Student Center: words and a hawk on the banners at the pylons and on
the glass of the box's middle bay, and the sign over the emergency phone. Thin plates that stand a
little off their cloth or pane. Pure; `parts` as in panzercenter/front.py, the numbers are in
prints.json."""

import math

from facade import blocks
from facade.lines import Line
from facade.patchwork import around
from facade.plainletters import SHAPES as PLAIN
from facade.words import word
from kassertheater.letters import plate

from .letters import SHAPES

# m off the cloth or the pane: closer than 12 mm, two faces flicker from afar
UNDER = (-0.002, 0.013)  # what has other print on it, the print on glass and sign
OVER = (0.005, 0.026)


def _drawn(line, at, shapes, off):
    """Shapes [outline, hole, ...] in (a, z) from the point `at`, as plates."""
    faces, unit = [], (at[1], at[1] + 1)
    for outline, *holes in shapes:
        left = at[0] + min(x for x, _ in outline)
        faces += plate(line, left, unit, around(outline, holes), off)
    return faces


def _banner(p, left, lines):
    line, z = Line((0.0, p["face"]), 0), p["z"]

    def text(shapes, w, gap):
        a, high = ([o + v for v in w[k]] for o, k in ((left, "a"), (z, "z")))
        return word(shapes, line, a, high, OVER, w["text"], gap)

    d = p["disc"]
    (x0, x1), (y0, y1) = d["within"]
    turn = [math.radians(7.5 * i) for i in range(48)]
    ring = [(d["middle"][0] + d["radius"] * math.cos(t), d["middle"][1] + d["radius"] * math.sin(t))
            for t in turn]  # fmt: skip
    disc = [(min(max(x, x0), x1), min(max(y, y0), y1)) for x, y in ring]
    white = [f for w in p["head"] for f in text(SHAPES, w, 0.12)]
    white += [f for w in lines for f in text(PLAIN, w, 0.08)]
    hawk = {k: _drawn(line, (left, z), p["hawk"][k], OVER) for k in ("white", "grey")}
    return {
        "print_white": white + hawk["white"],
        "print_grey": hawk["grey"],
        "banner_light": _drawn(line, (left, z), [[disc], *p["hawk"]["light"]], UNDER),
    }


def _glass(p):
    line = Line((p["face"], 0.0), 90)
    words = [word(SHAPES, line, w["a"], w["z"], UNDER, w["text"], 0.12) for w in p["words"]]
    return [
        ("frame", [f for faces in words for f in faces]),
        ("print_pale", _drawn(line, (0.0, 0.0), p["hawk"], UNDER)),
    ]


def _phone(p):
    """The red sign that stands out from the east pylon over the emergency phone."""
    line = Line((0.0, p["u"][0]), 0)
    words = [word(PLAIN, line, w["a"], w["z"], UNDER, w["text"], 0.1) for w in p["words"]]
    white = [f for faces in words for f in faces]
    white += _drawn(line, (0.0, 0.0), [[p["handset"]]], UNDER)
    return [("banner", blocks.box(p["s"], p["u"], p["z"])), ("print_white", white)]


def parts(p):
    b, out = p["banners"], []
    for side, left, lines in zip(("west", "east"), b["left"], b["lines"], strict=True):
        out.append((f"_{side}_banner", list(_banner(b, left, lines).items()), []))
    out.append(("_phone_sign", _phone(p["phone"]), []))
    return [*out, ("_glass", _glass(p["glass"]), [])]
