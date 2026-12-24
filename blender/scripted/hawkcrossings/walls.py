"""The walls of a row with their mouldings: red round strings, the board under the eaves with its
blocks and vents, the plinth, the red coping and the dark roof. Pure."""

import math

from facade import masonry
from facade.relief import Patch, merged

from . import shape, windows


def every(plan):
    """All windows of a row: [(group, unit)]."""
    return [(g, w) for g, sec, k in shape.sections(plan) for w in windows.units(plan, g, sec, k)]


def blocks_of(plan, group):
    """The two blocks of a group, the top storey and what stands under it, with the holes for its
    windows; the low block has one. [(block, whether it is the upper one)]"""
    n, z = plan["design"], shape.level(group) - plan["design"]["soffit"]
    high = group["top"] - n["roof"]["wall"]
    if group.get("plain"):
        out = [(shape.body(plan, group, (group["foot"], high)), None)]
    else:
        low = shape.body(plan, group, (group["foot"], z), n["overhang"])
        out = [(shape.body(plan, group, (z, high)), True), (low, False)]
    for g, unit in every(plan):
        if g is not group:
            continue
        for block, upper in out:
            if upper in (None, unit["upper"]):
                places, heights, deep = windows.niche(n, unit)
                a = block.a(unit["side"], *places)
                cut = Patch(*a, *heights, deep, "wall")
                block.patches.setdefault(unit["side"], []).append(cut)
    for p in plan["portals"]:
        g, sec, _ = shape.sections(plan)[p["section"]]
        if g is group:
            _doorway(n, out[-1][0], group, sec, p)
    return out


def _doorway(n, block, group, sec, p):
    """The notch that lets the doors of a portal lie behind the wall's face. It stays a little off
    the corner of the wall, where the portal's recess hides what is left."""
    q, top = n["portal"], shape.level(group)
    z, e = (top + q["sill"] - 0.05, top + q["cornice"][0]["z"][0] - 0.1), 0.1
    s = max(p["s"][0] + e, sec["s"][0] + 0.04), min(p["s"][1] - e, sec["s"][1] - 0.04)
    side = f"front{p['section']}"
    cut = Patch(*block.a(side, *s), *z, q["notch"], "wall")
    block.patches.setdefault(side, []).append(cut)


def _past(group, sec, p):
    """The sides round whose corner a portal reaches."""
    k, first = p["section"], group["sections"].index(sec) == 0
    south, north = p["s"][0] < sec["s"][0], p["s"][1] > sec["s"][1]
    return ["south" if first else f"step{k}"] * south + ["north"] * north


def _portal_spans(plan, mine):
    """What the portals and hoods cover of the lower walls of a group: [(side, two places)]."""
    q, out = plan["design"]["portal"], []
    for p in plan["portals"]:
        group, sec, k = shape.sections(plan)[p["section"]]
        if group is not mine:
            continue
        u = sec["u"][0] + (0 if group.get("plain") else plan["design"]["overhang"])
        out.append((f"front{k}", p["s"][0] + 0.05, p["s"][1] - 0.05))
        out += [(side, u - 0.1, u + q["back"] - 0.05) for side in _past(group, sec, p)]
    return out + [(f"front{p['section']}", *p["s"]) for p in plan["hoods"]]


def walls(plan):
    n, out = plan["design"], {}
    for group in plan["groups"]:
        for block, upper in blocks_of(plan, group):
            if upper is False:
                made = block.faces("wall", "wall")
            else:
                made = block.faces("wall", "roof", 0.2, group["top"] - n["roof"]["deck"])
            if upper:  # the underside shows where the storey stands out
                under = [f for f in made["wall"] if max(p[2] for p in f) < block.z[0] + 1e-6]
                made["wall"] = [f for f in made["wall"] if f not in under]
                made["soffit"] = under
            out = merged(out, made)
    return out


def _at(profile, z):
    return [(o, z + h) for o, h in profile]


def mouldings(plan):
    n, out = plan["design"], {}
    holes = {}
    for group, unit in every(plan):
        span = (unit["side"], *windows.reach(n, unit))
        holes.setdefault((id(group), unit["what"]), []).append(span)
    for group in plan["groups"]:
        top, plain = shape.level(group), group.get("plain")
        doors = _portal_spans(plan, group)
        wide = [(side, a - 0.22, b + 0.22) for side, a, b in doors]  # as far as cornices reach
        middle, ground = (holes.get((id(group), what), []) for what in ("middle", "ground"))
        over = 0.0 if plain else n["overhang"]
        add = [
            ("string", over, _at(n["string"], top + n["strings"][1]), middle),
            ("wall", over, _at(n["roll"]["profile"], top + n["roll"]["z"]), ground + doors),
            (
                "plinth",
                over,
                _plinth(n, top + n["roll"]["z"] - 0.02, top + n["plinth"][1]),
                ground + doors,
            ),
            ("plinth", over, _plinth(n, top + n["plinth"][1], group["foot"] + 0.01), doors),
            ("joint", over, _at(n["joint"], top + n["joints"]), wide),
            ("coping", 0.0, _at(n["coping"], group["top"]), []),
            ("roof", 0.0, _at(n["roof"]["slope"], group["top"]), []),
        ]
        if not plain:
            add.append(("string", 0.0, _at(n["string"], top + n["strings"][0]), []))
        add.append(("wall", 0.0, _at(n["board"], group["top"]), []))
        for key, back, profile, gaps in add:
            out.setdefault(key, []).extend(shape.run(plan, group, back, profile, gaps))
    out = merged(out, _dentils(plan), {"joint": _upright_joints(plan)})
    return out


def _plinth(n, z1, z0):
    out = n["plinth"][0]
    return [(-0.03, z0), (out, z0), (out, z1), (-0.03, z1)]


def _dentils(plan):
    """The small blocks under the coping of the fronts and a round vent on each side of them."""
    n, out = plan["design"]["dentil"], {"wall": [], "vent": []}
    for group, sec, k in shape.sections(plan):
        line, (s0, s1) = shape.body(plan, group, (0, 1)).line(f"front{k}"), sec["s"]
        z, count = group["top"], int((s1 - s0 - 0.1 - n["first"]) / n["pitch"]) + 1
        face = plan["design"]["board"][1][0]
        for i in range(count):
            a = n["first"] + i * n["pitch"]
            wide = (a - n["wide"] / 2, a + n["wide"] / 2)
            out["wall"] += masonry.block(line, wide, (-face - n["out"], -0.02),
                                         (z + n["z"][0], z + n["z"][1]))  # fmt: skip
            for x in (a - n["vent"], a + n["vent"]):
                if 0.08 < x < s1 - s0 - 0.08:
                    out["vent"] += _disc(line, x, z + n["vent_z"], n["radius"], face)
    return out


def _disc(line, a, z, r, out):
    """A flat five-sided disc on the board; behind it the solid runs to a point."""
    turns = [math.radians(90 + 72 * k) for k in range(5)]
    near = [(*line.at(a - r * math.cos(t), -out - 0.016), z + r * math.sin(t)) for t in turns]
    point = (*line.at(a, 0.02 - out), z)
    return [near[::-1], *([near[i], point, near[i - 1]] for i in range(5))]


def _upright_joints(plan):
    """The upright joint in the stucco of a long front that has one."""
    n, out = plan["design"], []
    for group, sec, k in shape.sections(plan):
        for s in sec.get("joints", []):
            top, soffit = shape.level(group), shape.level(group) - n["soffit"]
            spans = ((0.0, (soffit, top + n["strings"][0] - 0.05)),
                     (0.0, (top + n["strings"][0] + 0.05, group["top"] + n["board"][0][1])),
                     (n["overhang"], (top + n["strings"][1] + 0.05, soffit)),
                     (n["overhang"], (top + n["roll"]["z"] + 0.05,
                                      top + n["strings"][1] - 0.05)))  # fmt: skip
            for back, z in spans:
                line = shape.body(plan, group, (0, 1), back).line(f"front{k}")
                a = s - sec["s"][0]
                out += masonry.block(line, (a - 0.006, a + 0.006), (-0.016, 0.02), z)
    return out


def glazing(plan, side):
    """{material: faces} of all windows of the fronts or of the rears."""
    n, out = plan["design"], {}
    for group, unit in every(plan):
        if not unit["side"].startswith(side):
            continue
        for block, upper in blocks_lines(plan, group):
            if upper in (None, unit["upper"]):
                out = merged(out, windows.made(n, block.line(unit["side"]), unit))
    return out


def blocks_lines(plan, group):
    over = plan["design"]["overhang"]
    if group.get("plain"):
        return [(shape.body(plan, group, (0, 1)), None)]
    return [(shape.body(plan, group, (0, 1)), True), (shape.body(plan, group, (0, 1), over), False)]
