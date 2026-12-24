"""What one walks on to reach the diner's doors: the ramp along the front from the west, the two
landings beside the vestibule with their steps to the south, all with black rails of upright bars,
and the platform before the service door at the east end.

Pure: a face is a ring of (s, u, z) that looks out.
"""

import math
from itertools import pairwise

from facade import blocks
from facade.lines import Line
from facade.mass import extruded
from facade.steelwork import solid

from . import shapes


def parts(p):
    rails = [f for r in p["rails"] for f in railing(r, p["rail"])]
    made = _ramp(p) + [f for n in p["flights"] for f in flight(n)]
    fittings = [("vent", shapes.box(Line((0, p["ramp"]["u"][0]), 0), *b)) for b in p["boxes"]]
    board = shapes.box(
        Line((0, p["board"]["u"]), 0), p["board"]["s"], p["board"]["z"], (-0.03, 0.0)
    )
    return [
        ("", [("concrete", made), ("rail", rails + board), *fittings], []),
        ("_east_platform_UNVERIFIED", _east(p["east"], p), []),
    ]


def _ramp(p):
    """The ramp and the west landing on it in one closed solid; the ramp's side is a wall down
    into the bed before it."""
    r = p["ramp"]
    section = [(s, z) for s, z in r["top"]]
    (s0, s1), foot = (section[0][0], section[-1][0]), p["foot"] + 0.02
    ring = [(s0, foot), (s1, foot), *section[::-1]]
    return shapes.plate(Line((0, r["u"][0]), 0), ring, (r["u"][0] - r["u"][1], 0.0))


def railing(points, n):
    """A rail of thin upright bars between a level bar at the floor and one for the hand, on posts
    at every point it is given by and between them where these lie far apart."""
    walk, z = [tuple(v[:2]) for v in points], [v[2] for v in points]
    out = []
    (low0, low1), (top0, top1) = n["low"], n["top"]
    for wide, z0, z1 in ((n["low_wide"], low0, low1), (n["wide"], top0, top1)):
        ring = [(-wide / 2, z0), (wide / 2, z0), (wide / 2, z1), (-wide / 2, z1)]
        out += blocks.strip(walk, ring, z)
    for p, q in pairwise(points):
        stretch = math.dist(p[:2], q[:2])
        posts = math.ceil(stretch / n["posts"])
        bars = max(1, round(stretch / posts / n["step"]))
        lift = abs(q[2] - p[2]) / stretch * n["bar"] / 2  # a bar stands on a sloping rail
        for k in range(posts * bars + 1):
            t = k / (posts * bars)
            at = [a + (b - a) * t for a, b in zip(p, q, strict=True)]
            if k % bars:
                out += _upright(at, n["bar"], low1 + lift, top0)
            elif k or p == points[0]:
                out += _upright(at, n["post"], -0.05, top0)
    return out


def _upright(at, wide, z0, z1):
    s, u, z = at
    w = wide / 2
    return blocks.box((s - w, s + w), (u - w, u + w), (z + z0, z + z1))


def flight(n):
    """A landing with the steps that go down from it to the south, as one solid: `edges` are the
    places u of the noses from the landing down, `levels` the heights of landing and treads, `foot`
    the underside."""
    foot = n["foot"]
    section = [(n["back"], foot), (n["back"], n["levels"][0])]
    for k, u in enumerate(n["edges"]):
        section.append((u, n["levels"][k]))
        if k + 1 < len(n["levels"]):
            section.append((u, n["levels"][k + 1]))
    section.append((n["edges"][-1], foot))
    sides, ends = extruded(section[::-1], n["s"])
    return [f[::-1] for f in (*sides, *ends)]


def _east(e, p):
    """The platform before the service door, its steps, the door and the yellow bollards."""
    s, u, z = e["platform"]
    out = [("concrete", blocks.box(s, u, z) + flight(e["flight"]))]
    rails = [f for r in e["rails"] for f in railing(r, p["rail"])]
    line, d = Line((e["door"]["s"], 0), 90), e["door"]
    (a0, a1), (z0, z1) = d["u"], d["z"]
    out.append(
        ("steel", shapes.box(line, (a0 - 0.06, a1 + 0.06), (z0 - 0.01, z1 + 0.06), (-0.02, 0.05)))
    )
    out.append(("panel", shapes.box(line, (a0, a1), (z0 + 0.01, z1), (0.0, 0.07))))
    out.append(
        ("chrome", shapes.box(line, (a0 + 0.06, a0 + 0.1), (z0 + 0.95, z0 + 1.15), (0.05, 0.12)))
    )
    for at in e["bollards"]:
        ring, lid = blocks.turned(
            tuple(at[:2]), [(0.08, at[2] - 0.4), (0.08, at[2] + 0.95), (0.05, at[2] + 1.0)], 10
        )
        out += [("round yellow", ring), ("yellow", lid)]
    return [
        *out,
        ("rail", rails),
        ("concrete", solid([(a, b) for a, b in e["wall"]["ring"]], *e["wall"]["z"])),
    ]
