"""The sign walls at the way into the Village, the names on walls that stand already, and the red
marquee over the doors of Memorial Auditorium."""

import math

from facade import capitals, serifs, typed
from facade.lines import Line

from .shapes import CLEAR


def _line(stand, x, y):
    """The wall through (x, y) of the stand, as the letters of serifs.py want it."""
    return Line(stand.p(x, y, 0)[:2], stand.looks + 90)


def wall(stand, v):
    """A plastered wall under a red sheet roof with standing seams: `rows` of (text, how long, its
    feet over the ground, its capitals)."""
    half, deep, high, over = v["wide"] / 2, v["deep"] / 2, v["high"], 0.11
    made = {"stucco": stand.box((-half, half), (-deep, deep), (-0.3, high))}
    eave, ridge, x = high - 0.02, high + 0.2, half + over
    y = deep + over
    roof = []
    for s in (stand, stand.back()):
        roof.append([s.p(-x, y, eave), s.p(x, y, eave), s.p(x, 0, ridge), s.p(-x, 0, ridge)])
        roof.append(
            [s.p(-x, y, eave - 0.05), s.p(x, y, eave - 0.05), s.p(x, y, eave), s.p(-x, y, eave)]
        )
        roof.append(
            [
                s.p(x, y, eave - 0.05),
                s.p(x, -y, eave - 0.05),
                s.p(x, -y, eave),
                s.p(x, 0, ridge),
                s.p(x, y, eave),
            ]
        )
        n = 7
        for k in range(n + 1):
            a = -x + 0.02 + (2 * x - 0.04) * k / n
            low, top = (
                [(a + d, y, eave) for d in (-0.015, 0.015)],
                [(a + d, 0, ridge) for d in (0.015, -0.015)],
            )
            roof.append([s.p(p, q, r + 0.03) for p, q, r in (*low, *top)])
    roof.append([stand.p(a, b, eave - 0.05) for a, b in ((-x, -y), (x, -y), (x, y), (-x, y))][::-1])
    made["cap"], made["dark"] = roof, []
    for text, long, z, size in v["rows"]:
        span = (z + stand.at[2], z + stand.at[2] + size)
        if text[0] == "-":  # between two dashes
            dash = long / 2 - 0.16
            for a in (-long / 2, dash):
                made["dark"].append(
                    stand.front((a, a + 0.16), (z + 0.45 * size, z + 0.57 * size), deep + CLEAR)
                )
            text, long = text.strip("- "), long - 0.4
        made["dark"] += serifs.word(
            _line(stand, -long / 2, deep), text, (0, long), span, (0, 0.015)
        )
    return made


def names(stand, v):
    """A name of metal letters on a wall that another area has: `rows` of (text, where it begins,
    how long, its feet, its capitals), with `serifs` or plain."""
    made = {"dark": []}
    for text, x, long, z, size in v["rows"]:
        if v["serifs"]:
            span = (stand.at[2] + z, stand.at[2] + z + size)
            made["dark"] += capitals.word(_line(stand, x, 0), text, (0, long), span, (0.0, 0.03))
        else:
            at = stand.p(x + long / 2, 0.02, z)
            made["dark"] += typed.word(text, at, stand.looks + 90, size, long)
    return made


def marquee(stand, v):
    """Three white boards in a red frame, the middle one under an arch with the hall's name."""
    half, mid, side, rise, deep = v["wide"] / 2, v["middle"] / 2, v["side"], v["rise"], v["deep"]
    r = (mid**2 + rise**2) / (2 * rise)
    centre, n = side + rise - r, 16
    reach = math.asin(mid / r)
    turns = [reach - 2 * reach * k / n for k in range(n + 1)]
    arch = [(r * math.sin(t), centre + r * math.cos(t)) for t in turns]
    ring = [(-half, 0), (half, 0), (half, side), *arch, (-half, side)]
    red = [[stand.p(x, y, z) for x, z in way] for y, way in ((deep, ring), (0, ring[::-1]))]
    for (x0, z0), (x1, z1) in zip(ring, [*ring[1:], ring[0]], strict=True):
        red.append(
            [stand.p(x0, deep, z0), stand.p(x0, 0, z0), stand.p(x1, 0, z1), stand.p(x1, deep, z1)]
        )
    up = (0.14, side - 0.12)
    boards = [
        ((-mid + 0.06, mid - 0.06), (0.14, 0.7)),
        ((-half + 0.1, -mid - 0.1), up),
        ((mid + 0.1, half - 0.1), up),
    ]
    made = {"marquee": red, "screen": [stand.front(x, z, deep + 0.004) for x, z in boards]}
    made["white"] = _bent(stand, v["text"], centre, r - 0.41, v["size"], deep)
    return made


def _bent(stand, text, centre, r, size, y):
    """A line of letters round a circle about (0, `centre`): their feet on the radius `r`."""
    places, x = [], 0.0
    for c in text:
        if c == " ":
            x += 2 * serifs.SPACE
            continue
        rings, _ = serifs.LETTERS[c]()
        left, right = (f(px for ring in rings for px, _ in ring) for f in (min, max))
        places.append((x - left, rings, x + (right - left) / 2))
        x += right - left + 1.6 * serifs.GAP
    whole, out = x - 1.6 * serifs.GAP, []
    for x0, rings, middle in places:
        t = (middle - whole / 2) * size / r
        for ring in rings:
            flat = []
            for px, pz in ring:
                a, b = (px + x0 - middle) * size, r + pz * size
                flat.append(stand.p(a * math.cos(t) + b * math.sin(t), y + CLEAR,
                                    centre + b * math.cos(t) - a * math.sin(t)))  # fmt: skip
            out.append(flat)
    return out
