"""A low side platform: its slab with the domed strip and the yellow line at the edge, and the
raised end from which one rolls into the train, with its ramps and rails. Pure; faces are rings of
(s, u, z) that look out."""

from itertools import pairwise

from facade import pickets
from facade.relief import merged
from msustation import assembly
from msustation.gallery import level


def slab(plan):
    """One closed body along the track; its top runs from the `edge` to the `back`."""
    n, lines = plan["across"], [plan["edge"], plan["back"], plan["top"]]
    first, last = plan["top"][0][0], plan["top"][-1][0]
    rows = []
    for s in sorted({p[0] for line in lines for p in line if first <= p[0] <= last}):
        e, b, z = (level(line, s) for line in lines)
        way, middle = (1 if b > e else -1), (e + b) / 2
        across = [e, e + way * n["domes"], e + way * (n["domes"] + n["line"]),
                  middle - way * n["joint"] / 2, middle + way * n["joint"] / 2, b]  # fmt: skip
        low = z - plan["deep"]
        rows.append([*((s, u, z) for u in across), (s, b, low), (s, e, low)])
    out = {"concrete": [rows[0], rows[-1][::-1]]}
    kinds = ["domes", "line", "concrete", "joint", *["concrete"] * 4]
    for a, b in pairwise(rows):
        for k, what in enumerate(kinds):
            out.setdefault(what, []).append([a[k], b[k], b[(k + 1) % 8], a[(k + 1) % 8]])
    mirrored = plan["back"][0][1] < plan["edge"][0][1]
    return {w: [r[::-1] for r in f] if mirrored else f for w, f in out.items()}


def slope(what, tops, u, low):
    """A body whose top runs through the points `tops` (s, z) between two values of u."""
    ring = [*tops, (tops[-1][0], low), (tops[0][0], low)]
    return assembly.slope(what, ring, u)


def parts(plan):
    raised = merged(*(slope(*body) for body in plan["raised"]))
    raised["bar"] = [
        ring
        for line in plan["rails"]
        for ring in pickets.rail([tuple(p) for p in line], plan["rail"])
    ]
    apron = merged(*(slope(*body) for body in plan["apron"]))
    return [
        ("", list(slab(plan).items()), []),
        ("_raised_end", list(raised.items()), []),
        ("_apron_UNVERIFIED", list(apron.items()), []),
    ]
