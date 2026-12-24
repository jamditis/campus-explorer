"""What stands on Finley Hall's roofs: two cooling machines, cases, a curb, hoods and a vent pipe.
Pure: a part is (label, [(material key, faces), ...], rods); a face is a ring of (s, u, z) that
looks out."""

import math

from calciahall.louvres import merged
from facade import blocks
from facade.carved import shell

SUNK = 0.03  # m: how far a foot stands in the roof's sheet


def machine(v, deck):
    """A cooling machine: a case of sheets with seams and dark grilles on low rails."""
    (s0, s1), (u0, u1), (z0, z1) = v["s"], v["u"], v["z"]
    boxes = [((s0, s1), (u0, u1), (z0, z1), "galvanised")]
    n = max(2, round((u1 - u0) / 0.85))
    step = (u1 - u0) / n
    for k in range(1, n):
        u = u0 + k * step
        for s in ((s0, s0 + 0.02), (s1 - 0.02, s1)):
            boxes.append((s, (u - 0.015, u + 0.015), (z0, z1), None))
    grille = (u0 + 0.12, u0 + step - 0.12), (z0 + 0.25, z1 - 0.2)
    ends = ((s0, s0 + 0.04), (s0 + 0.04, s0 + 0.1)), ((s1 - 0.04, s1), (s1 - 0.1, s1 - 0.04))
    for s, back in ends:
        boxes += [(s, *grille, None), (back, *grille, "dark")]
    boxes.append(((s0 - 0.02, s1 + 0.02), (u0 - 0.02, u1 + 0.02), (z1 - 0.05, z1), "galvanised"))
    out = [shell(boxes)]
    for u in (u0 + 0.15, u1 - 0.3):
        rail = (s0 + 0.05, s1 - 0.05), (u, u + 0.15), (deck - SUNK, z0 + 0.02)
        out.append({"dark": blocks.box(*rail)})
    for k in range(2):
        at = s0 + (0.3 + 0.4 * k) * (s1 - s0), u1 - 0.3 * (u1 - u0)
        r = 0.17 * (s1 - s0)
        skin, ends = blocks.turned(at, [(r, z1 - 0.01), (r, z1 + 0.05)], 16)
        out.append({"round galvanised": skin, "galvanised": [ends[0]], "dark": [ends[1]]})
    return merged(*out)


def case(v):
    """A closed case with a lid that stands out all round."""
    (s0, s1), (u0, u1), (z0, z1), o = v["s"], v["u"], v["z"], 0.04
    return {
        "galvanised": [
            *blocks.box((s0, s1), (u0, u1), (z0 - SUNK, z1 - 0.06)),
            *blocks.box((s0 - o, s1 + o), (u0 - o, u1 + o), (z1 - 0.08, z1)),
        ]
    }


def curb(v):
    """A square curb round a sunk lid."""
    s, u, (z0, z1), w = v["s"], v["u"], v["z"], v["wide"]
    inner = (s[0] + w, s[1] - w), (u[0] + w, u[1] - w)
    return shell(
        [
            (s, u, (z0 - SUNK, z1), "galvanised"),
            (*inner, (z1 - 0.2, z1 - 0.1), "roof"),
            (*inner, (z1 - 0.1, z1), None),
        ]
    )


def hood(s, u, deck, high, wide):
    """A fan hood of bent sheet on a square curb: a flared skirt under a round back that runs
    along the hall. A low one is only a flat cap on its curb."""
    half, foot, r = 0.36 * wide, deck + 0.35 * high, wide / 2
    out = {
        "dark": blocks.box((s - half, s + half), (u - half, u + half), (deck - SUNK, foot + 0.02))
    }
    if high < 0.6:
        cap = (s - r, s + r), (u - 0.8 * r, u + 0.8 * r), (foot, deck + high)
        return {**out, "galvanised": blocks.box(*cap)}
    top, turn = deck + high, [math.radians(a) for a in range(15, 166, 25)]
    rise = top - foot - 0.3 * high
    ring = [(-r, foot), (r, foot), (0.9 * r, foot + 0.22 * high)]
    ring += [(0.8 * r * math.cos(t), top - rise + rise * math.sin(t)) for t in turn]
    ring.append((-0.9 * r, foot + 0.22 * high))
    made = blocks.strip([(s - 0.85 * r, u), (s + 0.85 * r, u)], ring)
    return {**out, "galvanised": made}


def vent(s, u, deck, high):
    """A thin pipe with a collar at its foot."""
    skin, ends = blocks.turned(
        (s, u), [(0.14, deck - SUNK), (0.14, deck + 0.06), (0.06, deck + 0.12), (0.06, deck + high)]
    )
    return {"round dark": skin, "dark": ends}


def bracket(s, face, z):
    """The pale foot of a post in the strip of glass, over the low roof."""
    return {"white": blocks.box((s - 0.2, s + 0.2), (face - 0.02, face + 0.16), (z, z + 0.07))}


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...]"""
    made = [machine(v, plan["high"]) for v in plan["machines"]]
    made += [case(v) for v in plan["cases"]] + [curb(v) for v in plan["curbs"]]
    made += [hood(*v) for v in plan["hoods"]] + [vent(*v) for v in plan["vents"]]
    made += [bracket(s, 13.3, 145.53) for s in plan["brackets"]]
    return [("_machines_and_vents", list(merged(*made).items()), [])]
