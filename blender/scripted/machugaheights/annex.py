"""What stands between and beside the halls: closed blocks over any outline, with rows of windows,
courses along some of their sides and a coping. A plan entry lists the blocks; a side is named by
its place in the block's ring, and `a` runs along it to the right as seen from outside. Pure."""

from facade import blocks, sashes
from facade.courses import course
from facade.outline import Outline
from facade.relief import Patch

from . import portal


def parts(plan):
    return [(b["label"], block(b, plan), []) for b in plan["blocks"]]


def block(b, plan):
    """[(material key, faces), ...] of one block."""
    ring = [tuple(p) for p in b["ring"]]
    body = Outline(ring, (b["foot"], b["top"]), {k: k for k in range(len(ring))})
    for k, top in b.get("tan", []):
        _, long = blocks.side(ring, k)
        body.patches.setdefault(k, []).append(Patch(0.0, long, b["foot"], top, 0.0, "tan"))
    for k, a, z, d, what in b.get("patches", ()):
        body.patches.setdefault(k, []).append(Patch(*a, *z, d, what))
    for w in b.get("windows", ()):
        look = {n: w[n] for n in ("face", "near", "trim", "sill", "what") if n in w}
        openings = sashes.lights(w["kind"], w["at"], plan["window"]["kinds"])
        for low in w["rows"]:
            z = (low, low + w.get("tall", plan["window"]["tall"]))
            body.patches.setdefault(w["side"], []).extend(
                sashes.patches(openings, z, plan["window"], **look)
            )
    out = []
    if "portal" in b:
        p = b["portal"]
        body.panels[p["side"]] = [portal.panel(p)]
        out += portal.lamps(body.line(p["side"]), p["lamps"])
    if "door" in b:
        d = b["door"]
        body.patches.setdefault(d["side"], []).extend(door(d))
    skins = body.faces("wall", b.get("cover", "roof"), b.get("parapet", 0.4), b.get("roof"))
    out = [*skins.items(), *out]
    for c in b.get("courses", ()):
        for z in c["z"]:
            out.append(
                (c.get("what", "wall"), course(ring, c["on"], plan["profiles"][c["form"]], z))
            )
    for c in b.get("bands", ()):  # a moulding between two places on one side
        line = body.line(c["side"])
        points = [line.at(a) for a in c["a"]]
        for z in c["z"]:
            profile = [(o, z + h) for o, h in plan["profiles"][c["form"]]]
            out.append((c.get("what", "wall"), blocks.strip(points, profile)))
    if "door" in b:
        out += portal.lamps(body.line(b["door"]["side"]), b["door"]["lamps"])
    if "coping" in b:
        rim = [(o, b["top"] + h) for o, h in plan["profiles"][b["coping"]]]
        out.append(("coping", blocks.loop(ring, rim)))
    for form, z in b.get("loops", ()):
        out.append(("wall", blocks.loop(ring, [(o, z + h) for o, h in plan["profiles"][form]])))
    return out


def door(d):
    """A plain white door of one or two leaves in a dark frame."""
    (a0, a1), (z0, z1), e, n = d["a"], d["z"], d["frame"], d.get("leaves", 1)
    out, wide = [Patch(a0 - e, a1 + e, z0, z1 + e, d["back"], "bronze")], (a1 - a0) / n
    for i in range(n):
        gap = 0.012 if i else 0.0
        a = a0 + i * wide + gap, a0 + (i + 1) * wide
        out.append(Patch(*a, z0 + 0.02, z1, d["back"] + 0.03, "door"))
    return out
