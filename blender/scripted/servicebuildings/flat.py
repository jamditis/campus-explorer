"""The buildings that are flat-roofed blocks: University Police, Maintenance and the Field House at
Lot 28. Pure: the plan says where the walls, roofs, canopies and machines are; faces are rings of
(s, u, z) that look out, in the building's own frame."""

import math

from facade import blocks, flatroof
from facade.lines import grown
from facade.lowroof import pipe, tube
from facade.outline import Outline
from facade.patchwork import arc
from facade.relief import merged


def outline(block):
    """The block's ring; a point may be a round bay: its `centre`, `radius`, and two angles."""
    ring = []
    for p in block["ring"]:
        if isinstance(p, dict):
            ring += arc(p["centre"], p["radius"], *p["turn"], p["parts"])
        else:
            ring.append(tuple(p))
    return ring


def door(body, d):
    """A steel door in its frame: `at` from side to side, `z` from the sill to the head."""
    (p0, p1), (z0, z1), n = d["at"], d["z"], d["leaves"]
    body.patch(d["side"], (p0, p1), (z0, z1), 0.07, "frame")
    wide = (p1 - p0 - 0.1) / n
    for i in range(n):
        low = p0 + 0.05 + i * wide
        body.patch(d["side"], (low + 0.01, low + wide - 0.01), (z0 + 0.01, z1 - 0.05), 0.1, "door")


def in_bay(face):
    """Whether an upright face stands askew, as only those of a round bay do."""
    wide, deep, high = (max(v) - min(v) for v in zip(*face, strict=True))
    return wide > 0.001 and deep > 0.001 and high > 1


def walls(plan):
    """All blocks with their doors as closed shells; a block's roof lies in its rim."""
    made = []
    for b in plan["blocks"]:
        body = Outline(outline(b), (b["foot"], b["rim"]), b.get("names", {}))
        for d in b.get("doors", []):
            door(body, d)
        faces = body.faces("wall", b["deck"][1], b["widths"], b["deck"][0])
        faces["round wall"] = [f for f in faces["wall"] if in_bay(f)]
        faces["wall"] = [f for f in faces["wall"] if not in_bay(f)]
        made.append(faces)
    return merged(*made)


def roof(plan):
    """The copings, the raised seams, the canopies and all that stands on the roofs."""
    c = plan["coping"]
    out = {"coping": [], "seam": [], "white": [], "unit": [], "dark": []}
    for b in plan["blocks"]:
        ring = outline(b)
        z = b["rim"] - c["high"], b["rim"] + 0.03
        path = [tuple(p) for p in b["open"]] if "open" in b else None
        out["coping"] += flatroof.coping(ring, c["wide"], c["out"], z, path)
    n = plan.get("seams", {})
    for s0, u0, s1, u1 in n.get("lines", []):
        out["seam"] += flatroof.seam((s0, u0), (s1, u1), n["wide"], n["deck"], n["high"])
    for s, u, z in plan.get("slabs", []):
        out["white"] += blocks.box(s, u, z)
    for s, u, z in plan.get("units", []):
        for key, faces in flatroof.unit(s, u, z).items():
            out[key] += faces
    for s, u, deck, top, radius in plan.get("vents", []):
        out["white"] += flatroof.vent((s, u), deck, top, radius)
    for s, u, deck, top, radius in plan.get("pipes", []):
        skin, ends = pipe([(s, u, deck - 0.03), (s, u, top)], radius, 8)
        out["white"] += [*skin, *ends]
    return {key: faces for key, faces in out.items() if faces}


def awnings(plan):
    """Round canopies: a thin shell that rises from both sides to its crown and runs out from the
    wall along u."""
    out = []
    for n in plan["awnings"]:
        (s0, s1), (low, crown), t = n["s"], n["z"], n["thick"]
        half, rise = (s1 - s0) / 2, crown - low
        r = (half * half + rise * rise) / (2 * rise)
        turn, z = math.asin(half / r), crown - r
        angles = [turn * (1 - i / 5) for i in range(11)]
        rows = [
            [((s0 + s1) / 2 + q * math.sin(a), z + q * math.cos(a)) for a in angles]
            for q in (r, r - t)
        ]
        section = [*rows[0], *rows[1][::-1]]
        out += tube([[(s, u, z) for s, z in section] for u in n["u"]])
    return {"awning": out}


def lean(plan):
    """A low building against the wall whose roof falls away from it, and level stores."""
    n = plan["lean_to"]
    (s0, s1), (u0, u1), (low, high) = n["s"], n["u"], n["z"]
    foot, e, t = n["foot"], n["eave"], n["thick"]
    fall = (high - low) / (u1 - u0)
    under = high - t - fall * (u1 - u0 - e)

    def slab(s, u, top, deep):
        """A closed board that falls toward -u."""
        ring = [(s[0], u[0]), (s[1], u[0]), (s[1], u[1]), (s[0], u[1])]
        up = [(*p, top(p[1])) for p in ring]
        down = [(*p, top(p[1]) - deep) for p in ring]
        rim = [[down[i], down[(i + 1) % 4], up[(i + 1) % 4], up[i]] for i in range(4)]
        return [up], [down[::-1], *rim]

    def level(u):
        return high - fall * (u1 - u)

    body = blocks.box((s0 + e, s1 - e), (u0 + e, u1), (foot, under))
    # the body's walls end inside the board: its top follows the roof
    body = [[(s, u, level(u) - t / 2 if z > foot else z) for s, u, z in f] for f in body]
    top, rest = slab((s0, s1), (u0, u1), level, t)
    out = {"wall": body, "lean_deck": top, "coping": rest, "white": blocks.box(*n["box"])}
    for i, (s, u, z) in enumerate(n["stores"], 1):
        out["wall"] += blocks.box(s, u, (foot - 0.03 * i, z - 0.1))
        ring = grown([(s[0], u[0]), (s[1], u[0]), (s[1], u[1]), (s[0], u[1])], 0.06)
        made = blocks.shell(ring, z - 0.12, z)
        out["coping"] += made["wall"]
        out["lean_deck"] += made["dark"]
    return out


def sheds(plan):
    """Garden sheds side by side with one gable each to the front; one that has `gone` is on record
    in the plan and not built."""
    out = {"wall": [], "brown": []}
    for n in (n for n in plan.get("sheds", []) if "gone" not in n):
        (s0, s1), (u0, u1), (foot, eave, crest) = n["s"], n["u"], n["z"]
        middle = (s0 + s1) / 2
        ring = [(s0, foot), (s1, foot), (s1, eave), (middle, crest), (s0, eave)]
        front, back = ([(s, u, z) for s, z in ring] for u in (u0, u1))
        out["wall"] += [front, back[::-1]]
        for i in range(5):
            j = (i + 1) % 5
            out["brown" if i in (2, 3) else "wall"].append([front[j], front[i], back[i], back[j]])
    return {key: faces for key, faces in out.items() if faces}


def parts(plan):
    """[(name suffix, [(material key, faces), ...], rods), ...]"""
    made = [("_walls_UNVERIFIED", walls(plan)), ("_roof", roof(plan))]
    if "awnings" in plan:
        made.append(("_awning_UNVERIFIED", awnings(plan)))
    if "lean_to" in plan:
        made.append(("_lean_to_UNVERIFIED", lean(plan)))
    if found := sheds(plan):
        made.append(("_sheds", found))
    return [(label, list(faces.items()), []) for label, faces in made]
