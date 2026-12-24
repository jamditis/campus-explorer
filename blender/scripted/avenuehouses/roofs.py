"""Shingle roofs with white bargeboards, boxed eaves, gutters and downspouts. Pure: what is made is
{material key: faces}; a face is a ring of (s, u, z) that looks out."""

import math

from facade import blocks
from facade.beams import beam, box
from facade.eaves import gutter
from facade.lapped import lapped, upright

from .planes import SLAB, add

LIP, WIDE = 0.105, 0.14  # m: how far a gutter reaches out from the shingles, and its width
INSIDE = 0.05  # m: how far a board ends inside what it runs into, a wall or the next slope's board
FASCIA = 0.035  # m: the board behind the gutter stands back from the shingles


def shingles(shed, g):
    """The slope itself, course over course, white underneath where it hangs over a wall."""
    if shed.n.get("flat"):  # one sheet without courses
        faces = lapped(shed.slope.at, shed.outline(), 1e3, 0.0, SLAB)
        return {"flat": faces["face"] + faces["side"], "trim": faces["back"]}
    faces = lapped(shed.slope.at, shed.outline(), g["course"], g["butt"], SLAB)
    return {"roof": faces["face"] + faces["side"], "trim": faces["back"]}


def ridge(front, back, g):
    """The cap of bent shingles over the ridge between two slopes."""
    r, wide, thick = front.run[1], g["cap"], 0.036
    top = front.z + front.pitch * r
    left, right = -wide * front.pitch, -wide * back.pitch
    ring = [(r - wide, left - 0.03), (r, -0.12), (r + wide, right - 0.03)]
    ring += [(r + wide, right + thick), (r, thick), (r - wide, left + thick)]
    a0, a1 = front.a
    return beam(upright(front.face.line), [(d, top + h) for d, h in ring], a0 - 0.022, a1 + 0.022)


def boards(shed, g):
    """The bargeboards along the ends of a slope, the boxed eave and the gutter on it."""
    out, at = [], upright(shed.face.line)
    (a0, a1), (r0, r1) = shed.a, shed.run
    low = SLAB * math.hypot(1, shed.pitch) - 0.01
    high, reach = (shed.n.get(key, g[key]) for key in ("barge", "reach"))
    section = [(r0, -low - high), (r1, -low - high), (r1, -low), (r0, -low)]
    section = [(d, h + shed.z + shed.pitch * d) for d, h in section]
    if shed.verge[0]:
        out += beam(at, section, a0 + 0.02, a0 + 0.02 + reach)
    if shed.verge[1]:
        out += beam(at, section, a1 - 0.02 - reach, a1 - 0.02)
    if "rim" in shed.n:  # a flat board on the shingles along one end
        end = shed.a[0] if (shed.n["rim"] == "west") == (shed.face.sign < 0) else shed.a[1]
        lid = [(r0 - 0.01, 0.04), (r1 - 0.14, 0.04), (r1 - 0.14, -0.03), (r0 - 0.01, -0.03)][::-1]
        lid = [(d, h + shed.z + shed.pitch * d) for d, h in lid]
        way = 1 if end == a0 else -1
        out += beam(at, lid, *sorted((end - 0.03 * way, end + 0.085 * way)))
    if shed.n.get("wall") is not None:
        inner = shed.face.line.reach(_across(shed))[1] + 0.045
        foot, head = shed.z - low - high + 0.012, shed.z - low + shed.pitch * FASCIA
        ring = [(FASCIA, foot), (inner, foot), (inner, head + shed.pitch * (inner - FASCIA))]
        inset = [0.035 if v else INSIDE for v in shed.verge]
        out += beam(at, [*ring, (FASCIA, head)], a0 + inset[0], a1 - inset[1])
    return out


def _across(shed):
    """A point of the wall under the eave."""
    wall = shed.n["wall"]
    return (0.0, wall) if shed.n["side"] in ("north", "south") else (wall, 0.0)


def gutters(shed):
    """A white gutter with closed ends along the eave."""
    if not shed.n.get("gutter"):
        return []
    at, (a0, a1) = upright(shed.face.line), shed.a
    a0, a1 = (
        a + 0.016 * way * (1 if v else -1)
        for a, way, v in zip(shed.a, (-1, 1), shed.verge, strict=True)
    )
    z1 = shed.z - 0.012
    ring = [(-o, z) for o, z in gutter(LIP, z1 - 0.105, z1, WIDE)]
    solid = [*ring[:5], (WIDE - LIP, z1)][::-1]  # the profile filled in, for the ends
    ring = ring[::-1]
    out = beam(at, ring, a0 + 0.032, a1 - 0.032)
    return [*out, *beam(at, solid, a0, a0 + 0.032), *beam(at, solid, a1 - 0.032, a1)]


def round_gutter(n):
    """A gutter round the corners of a hipped roof: `path` runs along the eaves, to the right as
    seen from outside."""
    top = n["z"] - 0.012
    return blocks.strip(n["path"], gutter(LIP, top - 0.105, top, WIDE))


def downspout(shed, corner, foot):
    """A flat pipe from the gutter back to the wall and down the corner of the house. `corner` is
    (which end, how far from it, how far in the wall lies, how low the pipe ends)."""
    at, (end, away) = upright(shed.face.line), corner
    a = shed.a[0] + away if end == 0 else shed.a[1] - away
    wall = shed.face.line.reach(_across(shed))[1]
    span, z = (a - 0.04, a + 0.04), shed.z - 0.11
    slant = [(-0.055, z - 0.10), (wall - 0.105, z - 0.40), (wall - 0.045, z - 0.40)]
    out = beam(at, [*slant, (0.005, z - 0.10), (0.005, z + 0.05), (-0.055, z + 0.05)], *span)
    return out + box(at, span, (wall - 0.105, wall - 0.045), (foot, z - 0.40))


def made(plan, roofs, g):
    """All slopes of a house: (what the scan measured, the pipes nobody has seen)."""
    out, pipes = {}, []
    for name, parts in roofs.items():
        n = plan["roofs"][name]
        for shed in parts:
            for key, faces in shingles(shed, g).items():
                add(out, key, faces)
            add(out, "trim", boards(shed, g))
            add(out, "trim", gutters(shed))
        if len(parts) == 2:
            add(out, "roof", ridge(*parts, g))
        for k, end, away, foot in n.get("pipes", ()):
            pipes += downspout(parts[k], (end, away), foot)
    for n in plan.get("gutters", ()):
        add(out, "trim", round_gutter(n))
    return out, pipes
