"""The entrance tower of Dinallo Heights: a shaft like the other blocks, and on it the belvedere,
four walls with two openings each, red rails and a flat roof, red below and at the rim. Pure."""

from facade import blocks
from facade.masonry import block, flat, wall
from facade.relief import merged

from .panes import prism
from .wing import Wing, toned


def parts(plan):
    top = plan["belvedere"]
    shaft = Wing({"runs": [], **plan})
    for run in plan["loops"]:
        (shaft.tan if run.get("tan") else shaft.trim).extend(
            blocks.loop(plan["ring"], run["profile"])
        )
    faces = merged(shaft.body.faces("wall", "roof"), {plan["window"]["frame"]: shaft.bars})
    made = [
        ("_shaft", [*faces.items()], []),
        ("_mouldings", [("wall", shaft.trim), ("tan", shaft.tan)], []),
        ("_belvedere", belvedere(plan["ring"], plan["top"], top), []),
        ("_roof", roof(plan["ring"], top["roof"], top["thick"]), []),
    ]
    return toned(plan, made)


def belvedere(ring, foot, b):
    """The walls round the open room, the sills in their openings and the rails on them."""
    walls, sills, rails = [], [], []
    (z0, z1), thick = b["z"], b["thick"]
    for k in range(4):
        line, long = blocks.side(ring, k)
        # the openings keep their places from the left corner and widen the last pier
        spans = [(a0, a1) for a0, a1 in b["openings"]]
        shift = (long - spans[-1][1] - spans[0][0]) / 2
        spans = [(a0 + shift, a1 + shift) for a0, a1 in spans]
        holes = [flat(*span, z1, z0) for span in spans]
        skew = (thick, -thick)
        walls += wall(line, (0.0, long), (foot, b["top"]), thick, holes, 9.0, skew, (False, False))
        for a0, a1 in spans:
            s = b["sill"]
            sills += block(
                line,
                (a0 + 0.01, a1 - 0.01),
                (-s["out"], thick + s["out"]),
                (z0 - s["tall"], z0 + 0.02),
            )
            rails += rail(line, (a0, a1), b["rail"])
    return [("wall", walls), ("coping", sills), ("rail", rails)]


def rail(line, a, r):
    """A frame of two flat bars and two posts with balusters between, clear of the wall at both
    ends, under a handrail: the foot bar and the handrail run on to plates on the wall."""
    (wide, tall), d, post, foot = r["bar"], r["back"], r["post"] / 2, r["foot"]
    out = []

    def bar(ends, z, w=wide / 2):
        out.extend(block(line, ends, (d - w, d + w), z))

    ends, inner = (a[0] - 0.01, a[1] + 0.01), (a[0] + r["clear"], a[1] - r["clear"])
    bar(ends, (r["top"] - tall, r["top"]))
    bar(ends, (foot, foot + tall))
    bar((inner[0] - 0.03, inner[1] + 0.03), (r["second"] - tall, r["second"]))
    for at in ((a[0] - 0.03, a[0] + 0.025), (a[1] - 0.025, a[1] + 0.03)):
        for z in ((r["top"] - 0.1, r["top"] + 0.015), (foot - 0.015, foot + 0.06)):
            bar(at, z, wide / 2 + 0.015)
    count, low = r["balusters"] + 1, foot + tall - 0.004
    for k in range(count + 1):
        at = inner[0] + k * (inner[1] - inner[0]) / count
        half = post if k in (0, count) else r["baluster"] / 2
        bar((at - half, at + half), (low, r["second"] - tall + 0.004), half)
        if k in (1, count - 1):  # over these two a short post carries the handrail
            up = r["second"] - 0.004, r["top"] - tall + 0.004
            bar((at - post, at + post), up, post)
    return out


def roof(ring, r, thick):
    """The two steps of the red rim, whose underside is the soffit, the seams of its boards, the
    pale boarded ceiling with gaps between the boards, and the membrane on top."""

    def slab(out, z0, z1):
        ends = blocks.drawn_in(ring, [-out] * len(ring))
        return [*blocks.shell(ends, z0, z1)["wall"], [(*p, z1) for p in ends]]

    out, z = r["ceiling"]
    n, under = r["seams"], r["steps"][0][1]
    seams, w = [], n["wide"] / 2
    for o in n["soffit"]:
        path = blocks.drawn_in(ring, [-o] * len(ring))
        section = [(-w, under + 0.02), (0.0, under - 0.004), (w, under + 0.02)]
        seams += blocks.loop(path, section)
    (s0, u0), (s1, u1) = blocks.drawn_in(ring, [thick - 0.02] * len(ring))[::2]
    count, gaps = round((s1 - s0) / n["ceiling"]), []
    for k in range(1, count):
        s = s0 + k * (s1 - s0) / count
        ends = ([(s - w, u, z + 0.02), (s, u, z - 0.004), (s + w, u, z + 0.02)] for u in (u0, u1))
        gaps += prism(*list(ends)[::-1])
    return [
        ("board", slab(out, z, under + 0.05)),
        ("gap", gaps),
        ("seam", seams),
        ("red", [face for step in r["steps"] for face in slab(*step)]),
        ("roof", slab(r["top"][0], r["steps"][-1][2] - 0.02, r["top"][1])),
    ]
