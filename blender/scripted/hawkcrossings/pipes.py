"""The downspouts of Hawk Crossings: square pipes under a head of sheet metal at the coping, red on
the fronts and mostly white on the rears. Behind each head the coping has a gap lined with the dark
roof. Pure; the plan gives each pipe its points (s, u, height under the level)."""

from facade import lowroof
from facade.blocks import box

from . import shape


def spout(plan, p):
    """{material: faces} of a pipe, and of its head if it has one."""
    n, what = plan["design"]["spout"], p.get("what", "pipe")
    group = plan["groups"][p["group"]]
    top = shape.level(group)
    points = [(s, u, group["foot"] + 0.05 if z is None else top + z) for s, u, z in p["points"]]
    first = [b - a for a, b in zip(points[0], points[1], strict=True)]
    if abs(first[2]) < 0.5 * max(abs(c) for c in first):  # `square_pipe` starts upright
        points.insert(0, (*points[0][:2], points[0][2] + 0.03))
    out = {what: lowroof.square_pipe(points, n["wide"], (1.0, 0.0))}
    if p.get("head"):
        z0, z1 = (group["top"] + h for h in n["head_z"])
        if what == "white":  # these stand up over the coping
            z1 = group["top"] + n["white_top"]
        half, near, far, lid = n["head"] / 2, n["off"] + 0.02, n["head_out"] - n["off"], 0.025
        out[what] += _across(p, half, (-near, far), (z0, z1 - 0.045))
        out[what] += _across(p, half + lid, (-near, far + lid), (z1 - 0.045, z1))
        gap = n["gap"]
        ways = (-n["off"] - gap["in"], -n["off"] - 0.01)
        out["lining"] = _across(p, gap["wide"] / 2, ways, [group["top"] + h for h in gap["z"]])
    return out


def _across(p, half, ways, z):
    """A block at the head of a pipe, `ways` the two places on the way out from the wall."""
    s, u = p["points"][0][:2]
    ds, du = p["head"]
    if ds:
        return box(sorted(s + ds * w for w in ways), (u - half, u + half), z)
    return box((s - half, s + half), sorted(u + du * w for w in ways), z)
