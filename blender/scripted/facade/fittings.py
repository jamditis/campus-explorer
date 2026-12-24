"""What stands on, before and beside a plain hall, told by lists in a plan file: boxes, bars of a
constant section, stairs, turned things, pipes, sloping beams, rails and rods. Pure.

A part of the plan is {what kind: [entry, ...]}; an entry names its material in `what` and may say
`times`: [count, step in s, step in u, step in z], for a row of the same thing. Faces are rings of
(s, u, z) that look out.
"""

from collections import defaultdict
from itertools import pairwise

from . import blocks, lowroof, masonry, pickets, plates


def area(ring):
    pairs = zip(ring, [*ring[1:], ring[0]], strict=True)
    return sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in pairs) / 2


def prism(ring, span, axis):
    """A closed bar with the section `ring`, drawn along an axis: (u, z) along s, (s, z) along u,
    (s, u) along z, in either sense."""
    if axis == "z":
        return masonry.prism(ring if area(ring) > 0 else ring[::-1], *span)
    turn = area(ring) if axis == "s" else -area(ring)
    ring = ring if turn > 0 else ring[::-1]

    def at(x, y, v):
        return (v, x, y) if axis == "s" else (x, v, y)

    low, high = ([at(*p, v) for p in ring] for v in span)
    n = len(ring)
    skin = [[low[i], low[i - n + 1], high[i - n + 1], high[i]] for i in range(n)]
    return [*skin, low[::-1], high]


def stair(v):
    """Solid steps from `at` [a, z] over `foot`, each `going` long and `rise` high, along s or u."""
    (a, z), going, rise = v["at"], v["going"], v["rise"]
    ring = [(a, v["foot"])]
    for i in range(v["steps"]):
        ring += [(a + i * going, z + i * rise), (a + i * going, z + (i + 1) * rise)]
    end = a + v["steps"] * going + v.get("top", 0.0)
    ring += [(end, z + v["steps"] * rise), (end, v["foot"])]
    return prism(ring, v["wide"], "u" if v["along"] == "s" else "s")


def moved(faces, by):
    return [[tuple(c + d for c, d in zip(p, by, strict=True)) for p in ring] for ring in faces]


def made(kind, v):
    """{key: faces} of an entry."""
    key = v["what"]
    if kind == "boxes":
        return {key: blocks.box(*v["at"])}
    if kind == "prisms":
        return {key: prism(v["ring"], v["span"], v["along"])}
    if kind == "stairs":
        return {key: stair(v)}
    if kind == "turned":
        skin, lids = blocks.turned(v["at"], v["profile"], v.get("sides", 14))
        return {"round " + key: skin, key: lids}
    if kind == "pipes":
        ways = lowroof.rounded(v["at"], v["bend"]) if "bend" in v else v["at"]
        skin, ends = lowroof.pipe(ways, v["r"], v.get("sides", 8))
        return {"round " + key: skin, v.get("end", key): ends}
    if kind == "beams":
        return {key: plates.bar(v["at"], *v["size"])}
    if kind == "rails":
        return {key: pickets.rail(v["at"], v["like"])}
    raise KeyError(kind)


def part(plan):
    """([(material key, faces), ...], rods) of one part of the plan."""
    out, rods = defaultdict(list), []
    for kind, entries in plan.items():
        for v in entries:
            count, *step = v.get("times", [1, 0, 0, 0])
            shifts = [[i * c for c in step] for i in range(count)]
            if kind == "rods":
                for ends in (moved([v["at"]], by)[0] for by in shifts):
                    rods += [(v["what"], v["r"], p, q) for p, q in pairwise(ends)]
                continue
            for key, faces in made(kind, v).items():
                for by in shifts:
                    out[key] += moved(faces, by)
    return list(out.items()), rods


def parts(plan):
    """[(label, pieces, rods)] of all the `parts` in a plan."""
    return [(label, *part(v)) for label, v in plan["parts"].items()]
