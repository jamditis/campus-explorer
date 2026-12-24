"""The entrance tower of the diner: red walls over the canopy, the four-square fluted pillars with
their caps, the canopy, and the vestibule under it with walls of glass blocks and a door on either
side.

Pure: a face is a ring of (s, u, z) that looks out.
"""

import math

from facade.lines import Line
from facade.steelwork import solid

from . import shapes


def parts(p):
    west, east = _sides(p)
    return [
        ("", _tower(p) + _pillars(p) + _canopy(p) + _front(p), []),
        ("_west_door", _door(west, p["door"], p, mirrored=False), []),
        ("_east_door_UNVERIFIED", _door(east, p["door"], p, mirrored=True), []),
    ]


def _sides(p):
    """The two side walls of the vestibule as wall lines whose `a` runs from the body's front to
    the south on the west side, and the other way on the east side."""
    (s0, s1), u = p["s"], p["front"]
    return Line((s0, u), 270), Line((s1, u), 90)


def _tower(p):
    """Red panels on three sides with chrome seams and a chrome coping, open at the back."""
    (s0, s1), (u0, u1), (z0, z1), t = p["s"], p["u"], p["wall"], p["thick"]
    path = [(s0, u1), (s0, u0), (s1, u0), (s1, u1)]
    seams = []
    for u in p["seams"]:
        for line, a in ((Line((s0, u1), 270), u1 - u), (Line((s1, u0), 90), u - u0)):
            seams += shapes.box(line, (a - 0.023, a + 0.023), (z0, z1), (-0.03, 0.017))
    return [
        ("enamel", shapes.band(path, (z0, z1), (-t, 0.0))),
        ("chrome", shapes.band(shapes.longer(path), (z1 - 0.02, p["cap"]), (-t - 0.03, 0.03))),
        ("chrome", seams),
    ]


def _pillars(p):
    n, out = p["pillar"], []
    half = n["wide"] / 2
    for s in n["s"]:
        u = n["front"] + half
        w = half - 0.05
        core = [(s - w, u - w), (s + w, u - w), (s + w, u + w), (s - w, u + w)]
        out.append(("steel", solid(core, n["z"][0] - 0.03, n["z"][1] - 0.02)))
        for degrees in (0, 90, 180, 270):
            t = math.radians(degrees)
            c, d = math.cos(t), math.sin(t)
            line = Line((s - w * c + w * d, u - w * d - w * c), degrees)
            skin, ends = shapes.fluted(line, (0.016, 2 * w - 0.016), n["z"], n["flutes"], 0.05)
            out += [("round steel", skin), ("steel", ends)]
        for key, (wide, z0, z1) in (("concrete", n["base"]), *(("chrome", c) for c in n["cap"])):
            v = wide / 2
            ring = [(s - v, u - v), (s + v, u - v), (s + v, u + v), (s - v, u + v)]
            out.append((key, solid(ring, z0, z1)))
    return out


def _canopy(p):
    n = p["canopy"]
    ring = [tuple(v) for v in n["ring"]]
    faces = solid(ring, *n["z"])
    out = [("steel", faces[:-2]), ("soffit", [faces[-2]]), ("roof", [faces[-1]])]
    turn = [2 * math.pi * i / 16 for i in range(16)]
    for s, u in n["lights"]:
        disc = [(s + 0.09 * math.cos(t), u + 0.09 * math.sin(t)) for t in turn]
        out.append(("lens", solid(disc, n["z"][0] - 0.018, n["z"][0] + 0.05)))
    return out


def _front(p):
    """The wall between the pillars: two fields of glass blocks and a dark pane between steel
    posts, under a flood lamp."""
    n, line = p["screen"], Line((p["s"][0], p["u"][0]), 0)
    s0, out = p["s"][0], []
    for a0, a1 in n["blocks"]:
        out += blocks_of(line, (a0 - s0, a1 - s0), n["z"], n["grid"])
    (a0, a1), (z0, z1) = n["pane"], n["z"]
    out.append(("glass", shapes.box(line, (a0 - s0, a1 - s0), (z0, z1), (-0.05, 0.004))))
    for a in n["posts"]:
        out.append(
            (
                "steel",
                shapes.box(
                    line, (a - s0 - 0.04, a - s0 + 0.04), (z0 - 0.02, z1 + 0.04), (-0.05, 0.05)
                ),
            )
        )
    s, (l0, l1) = n["lamp"], n["lamp_z"]
    out.append(("lamp", shapes.box(line, (s - s0 - 0.15, s - s0 + 0.15), (l0, l1), (0.12, 0.2))))
    out.append(
        (
            "joint",
            shapes.box(line, (s - s0 - 0.03, s - s0 + 0.03), (l1 - 0.03, l1 + 0.06), (0.14, 0.18)),
        )
    )
    return out


def blocks_of(line, a, z, grid):
    """A field of glass blocks: pale joints, and in each block a raised rim round a darker middle
    that comes forward to a flat point, as the ripples in the glass make it look."""
    out = [("block", shapes.box(line, a, z, (-0.05, 0.02)))]
    (n, m), glass, middle = grid, [], []
    w, h = (a[1] - a[0]) / n, (z[1] - z[0]) / m
    for i in range(n):
        for j in range(m):
            x, y = (a[0] + i * w, a[0] + (i + 1) * w), (z[0] + j * h, z[0] + (j + 1) * h)
            glass += shapes.box(line, _in(x, 0.016), _in(y, 0.016), (0.0, 0.037))
            middle += shapes.pyramid(line, _in(x, 0.03), _in(y, 0.03), 0.034, 0.025)
    return [*out, ("block", glass), ("ripple", middle)]


def _in(span, e):
    return span[0] + e, span[1] - e


def _door(line, d, p, mirrored):
    """The door in a vestibule wall: a steel frame round a mirrored leaf with a long pane, three
    slanted steel bars, and glass blocks on either side. On the east side all is mirrored."""
    turn = (lambda a: (-a[1], -a[0])) if mirrored else tuple
    (a0, a1), (z0, z1), w = turn(d["frame"]), d["z"], d["stile"]
    out = []
    jambs = [(a0, z0), (a0 + w, z0), (a0 + w, z1 - w), (a1 - w, z1 - w), (a1 - w, z0), (a1, z0)]
    out.append(("steel", shapes.plate(line, [*jambs, (a1, z1), (a0, z1)], (-0.06, 0.06))))
    sill = (a0 + 0.02, a1 - 0.02), (z0 - 0.02, z0 + 0.02), (-0.06, 0.08)
    out.append(("concrete", shapes.box(line, *sill)))
    leaf = (a0 + w - 0.01, a1 - w + 0.01)
    out.append(("steel", shapes.box(line, leaf, (z0 + 0.02, z1 - w + 0.01), (-0.06, 0.02))))
    # the wall's stripes run on over the leaf
    inner = (leaf[0] + 0.02, leaf[1] - 0.02)
    for y0, y1 in d["stripes"]:
        out.append(("enamel", shapes.box(line, inner, (y0, y1), (0.0, 0.036))))
    for y0, y1 in d["beads"]:
        out.append(("chrome", shapes.box(line, inner, (y0, y1), (0.0, 0.036))))
    pane = turn(d["pane"])
    out.append(("glass", shapes.box(line, inner, d["upper"], (0.0, 0.034))))
    rim = (pane[0] - 0.018, pane[1] + 0.018), (d["pane_z"][0] - 0.018, d["pane_z"][1] + 0.018)
    out.append(("chrome", shapes.plate(line, _oblong(*rim), (0.0, 0.052))))
    out.append(("glass", shapes.plate(line, _oblong(pane, d["pane_z"]), (0.0, 0.066))))
    for k in range(3):
        y = d["bars"]["z"] + k * d["bars"]["step"]
        rise = -d["bars"]["rise"] if mirrored else d["bars"]["rise"]
        b0, b1 = leaf[0] + 0.02, leaf[1] - 0.02
        foot, head = (y, y + rise) if rise > 0 else (y - rise, y)
        bar = [(b0, foot), (b1, head), (b1, head + 0.03), (b0, foot + 0.03)]
        out.append(("chrome", shapes.plate(line, bar, (0.03, 0.086))))
    for span, grid in zip(d["sidelights"], d["grids"], strict=True):
        out += blocks_of(line, turn(span), p["screen"]["z"], grid)
    return out


def _oblong(a, z):
    """An upright pane with round ends."""
    r, m = (a[1] - a[0]) / 2, (a[0] + a[1]) / 2
    turn = [math.pi * i / 16 for i in range(17)]
    top = [(m + r * math.cos(t), z[1] - r + r * math.sin(t)) for t in turn]
    return [*top, *((m - r * math.cos(t), z[0] + r - r * math.sin(t)) for t in turn)]
