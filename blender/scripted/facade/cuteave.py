"""The eave of a tiled roof whose fascia is cut square to the slope, so that it leans in under the
tiles, with a soffit that rises beside the slope to the wall and a drip along the fascia's top.
Pure; faces are rings of (s, u, z) that look out.

An eave is a dict: `fall` is the roof's slope, `foot` and `top` the two edges of the fascia as (out,
z) from the edge of the tiles, both below and behind it, and `inner`, how far in the soffit ends.
"""

import math

from . import blocks, lowroof


def soffit(e, out):
    """The soffit's height at `out` from the roof's edge, counted from the height of that edge."""
    return e["foot"][1] + (e["foot"][0] - out) * e["fall"]


def profile(e):
    """The ring of the eave's body; its first side is the soffit, its second the fascia."""
    (a, z0), (b, z1), inner = e["foot"], e["top"], -e["inner"]
    over = 0.03  # the body ends inside the tiles' board
    return [(inner, soffit(e, inner)), (a, z0), (b, z1), (b, -b * e["fall"] - over),
            (inner, -inner * e["fall"] - over)]  # fmt: skip


def drip(e, high=0.06, out=0.015):
    """The strip along the top of the fascia."""
    (a, z0), (b, z1) = e["foot"], e["top"]
    n = math.dist((a, z0), (b, z1))
    x, y = (b - a) / n, (z1 - z0) / n
    return [(b - r * x + q * y, z1 - r * y - q * x) for r, q in
            ((high, -0.01), (high, out), (-0.005, out), (-0.005, -0.01))]  # fmt: skip


def _told(faces, n):
    """The faces of a band by material; those that close its ends look like the fascia."""
    keys = ["soffit", "frame", "soffit", "soffit", "soffit"]
    out = {"frame": [], "soffit": []}
    around = len(faces) - len(faces) % n if len(faces) % n else len(faces)
    for i, ring in enumerate(faces):
        out[keys[i % n] if i < around else "frame"].append(ring)
    return out


def _raised(ring, z):
    return [(o, h + z) for o, h in ring]


def round_all(ring, z, e):
    """The eave round a whole roof whose edge is the outline `ring` at the height `z`."""
    out = _told(blocks.loop(ring, _raised(profile(e), z)), 5)
    out["frame"] += blocks.loop(ring, _raised(drip(e), z))
    return out


def along(points, z, e):
    """The eave along a path that runs to the right as seen from outside, closed at its ends."""
    out = _told(blocks.strip(points, _raised(profile(e), z)), 5)
    out["frame"] += blocks.strip(points, _raised(drip(e), z))
    return out


def brackets(line, places, out, z, e, n):
    """The ends of the beams that carry the eave: boxes under the soffit from the wall `line`, whose
    face lies `out` behind the roof's edge, at their places along it. `n` has how `wide` and `deep`
    they are and how far behind the roof's edge they stop (`stop`)."""
    faces = []
    for a in places:
        far, near = out - n["stop"], -0.05
        top = [z + soffit(e, o - out) for o in (near, far)]
        ring = [(near, top[0] - n["deep"]), (far, top[1] - n["deep"]), (far, top[1] + 0.02),
                (near, top[0] + 0.02)]  # fmt: skip
        faces += lowroof.bracket(line, a, n["wide"], ring)
    return faces
