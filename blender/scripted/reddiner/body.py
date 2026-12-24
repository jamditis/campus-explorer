"""The railway-car body of the diner: its walls with the steel and enamel stripes, the row of
windows between fluted pilasters, the round-ended windows, the pressed sunray panels and the two
end walls. The vestibule belongs to the same walls, so the stripes run on round it.

Pure: a face is a ring of (s, u, z) that looks out.
"""

import math

from facade.lines import Line
from facade.steelwork import solid

from . import shapes


def parts(p):
    front = Line((0, p["front"]), 0)
    return [
        ("", _walls(p) + _stripes(p) + _windows(front, p, p["windows"]) + _rays(front, p), []),
        ("_west_windows_UNVERIFIED", _west(p), []),
        ("_east_end", _panels(p["east"], p["panel_rows"]), []),
        ("_north_wall_UNVERIFIED", _panels(p["north"], p["panel_rows"]), []),
    ]


def ring(p, o=0.0):
    """The outline of body and vestibule, moved in by `o`."""
    (s0, s1), u0, u1 = p["s"], p["front"], p["back"]
    (v0, v1), v = p["vestibule"]["s"], p["vestibule"]["u"]
    return [
        *[(s0 + o, u0 + o), (v0 + o, u0 + o), (v0 + o, v + o), (v1 - o, v + o)],
        *[(v1 - o, u0 + o), (s1 - o, u0 + o), (s1 - o, u1 - o), (s0 + o, u1 - o)],
    ]


def _walls(p):
    foot, plinth, top = p["foot"], p["plinth"], p["wall_top"]
    return [
        ("concrete", solid(ring(p), foot, plinth + 0.06)),
        ("steel", solid(ring(p, 0.02), plinth - 0.04, top)),
    ]


def paths(p):
    """The foot lines of the walls from the northwest corner round to the southeast one, broken off
    at the two doors of the vestibule."""
    (s0, s1), u0, u1 = p["s"], p["front"], p["back"]
    (v0, v1), v, (d0, d1) = p["vestibule"]["s"], p["vestibule"]["u"], p["vestibule"]["door"]
    return [
        [(s0, u1), (s0, u0), (v0, u0), (v0, d1)],
        [(v0, d0), (v0, v), (v1, v), (v1, d0)],
        [(v1, d1), (v1, u0), (s1, u0)],
    ]


def _stripes(p):
    out = []
    for path in paths(p):
        for z0, z1 in p["stripes"]["red"]:
            out.append(("enamel", shapes.band(path, (z0, z1), (-0.04, 0.012))))
        for z0, z1 in p["stripes"]["beads"]:
            for k in range(3):
                h = (z1 - z0) / 3
                bead = shapes.bead(path, (z0 + k * h, z0 + (k + 1) * h), 0.045)
                out.append(("round chrome", bead))
        (z0, z1), sill = p["stripes"]["plinth"], p["sill"]
        out.append(("steel", shapes.band(path, (z0, z1), (-0.043, 0.03))))
        out.append(("chrome", shapes.band(path, sill, (-0.04, 0.075))))
    return out


def _windows(line, p, w):
    """The panes with their blinds, and the pilasters between them."""
    out, (z0, z1) = [], w["z"]
    for a0, a1 in w["panes"]:
        out += _pane(line, [(a0, z0), (a1, z0), (a1, z1), (a0, z1)], (a0, a1), p["blind"])
    for a0, a1, side in w["round"]:
        half = (z1 - z0) / 2  # the blind hangs clear of the round end
        span = (a0 + half, a1) if side == "left" else (a0, a1 - half)
        out += _pane(line, _rounded(a0, a1, z0, z1, side), span, p["blind"])
    for a0, a1, n in w["fluted"]:
        skin, ends = shapes.fluted(line, (a0, a1), (p["sill"][1] - 0.02, p["soffit"]), n, 0.05)
        out += [("round steel", skin), ("steel", ends)]
    return out


def _rounded(a0, a1, z0, z1, side):
    """An outline with one straight side and a half circle for the other."""
    r, turn = (z1 - z0) / 2, [math.pi * i / 16 for i in range(17)]
    if side == "left":
        curve = [(a0 + r - r * math.sin(t), z0 + r + r * math.cos(t)) for t in turn]
        return [*curve, (a1, z0), (a1, z1)]
    curve = [(a1 - r + r * math.sin(t), z0 + r - r * math.cos(t)) for t in turn]
    return [(a0, z1), (a0, z0), *curve]


def _pane(line, outline, span, n):
    """A dark pane with its blind: thin slats over `span` of it with three tapes."""
    out = [("glass", shapes.plate(line, outline, (-0.05, 0.004)))]
    (a0, a1), z = span, n["z"][0]
    slats = []
    while z < n["z"][1]:
        slats += shapes.box(line, (a0 + 0.05, a1 - 0.05), (z, z + n["high"]), (-0.02, 0.02))
        z += n["step"]
    out.append(("slat", slats))
    tapes = [a0 + (a1 - a0) * t for t in n["tapes" if a1 - a0 > 1 else "tapes_of_half"]]
    top = (n["z"][0] - 0.02, n["z"][1] + 0.01)
    out += [("blind", shapes.box(line, (a - 0.02, a + 0.02), top, (-0.02, 0.036))) for a in tapes]
    return out


def _rays(line, p):
    """Panels pressed into sunrays that rise from the middle of their foot, and the narrow windows
    of glass blocks between them."""
    out, z = [], p["rays"]["z"]
    for a0, a1 in p["rays"]["panels"]:
        out += _fan(line, (a0, a1), z, p["rays"]["count"])
    for a0, a1 in p["rays"]["windows"]:
        out.append(("chrome", shapes.box(line, (a0, a1), z, (-0.05, 0.03))))
        inner = (a0 + 0.04, a1 - 0.04), (z[0] + 0.05, z[1] - 0.12)
        out.append(("glass", shapes.box(line, *inner, (-0.05, 0.046))))
    return out


def _fan(line, a, z, n):
    middle, points = (a[0] + a[1]) / 2, []
    for i in range(n + 1):
        t = math.pi * i / n
        x, y = math.cos(t), math.sin(t)
        long = min((a[1] - middle) / max(abs(x), 1e-9), (z[1] - z[0]) / max(y, 1e-9))
        points.append((middle + long * x, z[0] + long * y))
        # the corner of the panel lies between two rays: it keeps the outline a rectangle
        after = math.pi * (i + 1) / n
        for corner in ((a[1], z[1]), (a[0], z[1])):
            if t < math.atan2(corner[1] - z[0], corner[0] - middle) < after:
                points.append(corner)
    at = [(*line.at(x, -(0.05 if i % 2 else 0.022)), y) for i, (x, y) in enumerate(points)]
    foot = [(*line.at(x, 0.05), y) for x, y in points]
    centre = (*line.at(middle, -0.022), z[0])
    out = {"chrome": [], "shade": []}
    for i, (p, q) in enumerate(zip(at, at[1:], strict=False)):
        out["shade" if i % 2 else "chrome"].append([centre, p, q])
        out["chrome"].append([p, foot[i], foot[i + 1], q])
    out["chrome"] += [[at[-1], foot[-1], foot[0], at[0], centre], foot[::-1]]
    return list(out.items())


def _west(p):
    line = Line((p["s"][0], p["back"]), 270)
    return _windows(line, p, p["west"])


def _panels(e, rows):
    """An end wall of steel panels, with dark joints between them."""
    line, out = Line(tuple(e["from"]), e["degrees"]), []
    for (a0, a1), top in zip(
        zip(e["joints"], e["joints"][1:], strict=False), e["tops"], strict=True
    ):
        levels = [rows[0], *(z for z in rows[1:] if z < top - 0.1), top]
        out.append(("joint", _backing(line, e["joints"], a0, a1, (rows[0] + 0.03, top - 0.03))))
        for z0, z1 in zip(levels, levels[1:], strict=False):
            out.append(
                (
                    "panel",
                    shapes.box(line, (a0 + 0.01, a1 - 0.01), (z0 + 0.01, z1 - 0.01), (-0.05, 0.03)),
                )
            )
    return out


def _backing(line, joints, a0, a1, z):
    """The dark behind a column of panels, drawn back further at the ends of the wall."""
    low, high = (0.12 if a in (joints[0], joints[-1]) else 0.03 for a in (a0, a1))
    return shapes.box(line, (a0 + low, a1 - high), z, (-0.17, 0.012))
