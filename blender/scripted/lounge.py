"""The seats of the lounge on floor 2 of the college, for `fitout.py`: a chair in an angular shell
on a turning star foot, a low sofa with an orange back, a round table on a chrome trumpet foot.
After Joe's photographs of 30 Nov. 2026 (not in the repository); the sizes are by eye. In the frame
of a set (`f`: s to the right, d ahead, z up), pure, tested."""

import math

import rounded

ORANGE, PALE, GREY, CHROME = "#cf5a30", "#c9c5bb", "#a6a8ab", "#c9ccd0"
METAL = ("chrome", "metal", CHROME)


def _cloth(colour):
    return ("cloth_" + colour[1:], "rubber", colour)


def shell_chair(f, e):
    """The sitter looks ahead. `colour`: the cushion; `shell`: the outside, whose arms run from the
    high back down to the front edge of the seat."""
    cushion, shell = _cloth(e.get("colour", ORANGE)), _cloth(e.get("shell", PALE))
    t, hull = 0.035, []
    # height, half the width, the front end of the arms, the back: a shell that opens to the front
    for z, w, front, back in (
        (0.34, 0.27, 0.27, -0.24),
        (0.56, 0.39, 0.2, -0.31),
        (0.74, 0.37, -0.08, -0.36),
        (1.12, 0.27, -0.33, -0.44),
    ):
        side, inner = w * 0.8, max(front - 0.02, back + t + 0.02)
        outer = [(w, front), (side, back), (-side, back), (-w, front)]
        hull.append(
            [(s, d, z) for s, d in outer]
            + [(-w + t, inner, z), (-side + t, back + t, z)]
            + [(side - t, back + t, z), (w - t, inner, z)]
        )
    lean = [
        [
            (w * k, d + ahead, z)
            for k, ahead in ((-0.8, 0.0), (0.8, 0.0), (0.72, 0.05), (-0.72, 0.05))
        ]
        for z, w, d in ((0.44, 0.34, -0.25), (0.74, 0.34, -0.315), (1.09, 0.25, -0.395))
    ]
    out = [
        rounded.loft(f, hull, *shell, smooth=False),
        rounded.slab(f, -0.27, 0.27, -0.24, 0.3, 0.3, 0.37, *shell, r=0.06, edge=0.02),
        rounded.slab(f, -0.29, 0.29, -0.24, 0.32, 0.37, 0.46, *cushion, r=0.06, edge=0.025),
        rounded.loft(f, lean, *cushion, smooth=False),
        rounded.turned(f, (0, 0, 0), [(0.06, 0.032), (0.3, 0.028)], *METAL, n=10),
    ]
    for k in range(4):
        a = math.radians(45 + 90 * k)
        way = [(r * math.cos(a), r * math.sin(a), z) for r, z in ((0.02, 0.075), (0.33, 0.02))]
        out.append(rounded.pipe(f, way, 0.016, *METAL, n=6))
    return out


def lounge_sofa(f, e):
    """`width` wide, with a back and one arm (`arm`: "left" or "right" of the sitter) in `colour`
    round a pale seat, on four chrome legs."""
    w, side = e.get("width", 1.35) / 2, -1 if e.get("arm", "left") == "left" else 1
    cover, seat = _cloth(e.get("colour", ORANGE)), _cloth(e.get("seat", PALE))
    soft = dict(r=0.035, edge=0.02)
    arm = sorted((side * w, side * (w - 0.17)))
    sit = sorted((-side * w, side * (w - 0.18)))
    out = [
        rounded.slab(f, -w, w, -0.4, -0.21, 0.15, 0.82, *cover, **soft),
        rounded.slab(f, *arm, -0.2, 0.36, 0.15, 0.64, *cover, **soft),
        rounded.slab(f, *sit, -0.2, 0.38, 0.15, 0.31, *seat, **soft),
        rounded.slab(f, *sit, -0.2, 0.39, 0.315, 0.45, *seat, **soft),
    ]
    for s in (-w + 0.06, w - 0.06):
        for d in (-0.34, 0.3):
            out.append(f.box(s - 0.015, s + 0.015, d - 0.015, d + 0.015, 0.0, 0.15, *METAL))
    return out


def pedestal_table(f, e):
    """A round white top, `width` across and `height` high, on a chrome foot like a trumpet."""
    r, h = e.get("width", 0.75) / 2, e.get("height", 0.7)
    foot = [
        (0.0, 0.25),
        (0.012, 0.25),
        (0.035, 0.16),
        (0.08, 0.07),
        (0.16, 0.036),
        (h - 0.03, 0.03),
    ]
    top = [(h - 0.03, r - 0.006), (h - 0.024, r), (h - 0.005, r), (h, r - 0.005)]
    return [
        rounded.turned(f, (0, 0, 0), foot, *METAL, n=18),
        rounded.turned(f, (0, 0, 0), top, "top", "plastic", "#efeeea", n=24),
    ]


KINDS = {
    "shell_chair": shell_chair,
    "lounge_sofa": lounge_sofa,
    "pedestal_table": pedestal_table,
}
