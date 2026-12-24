"""The low building before the west wall of the Feliciano School of Business and the two annexes at
its ends: plain white walls on a stone foot, flat roofs behind a parapet with a dark red coping, a
service door and an arched opening. Its tiled roof is in roofs.json. Pure; the numbers are in
lowbuilding.json."""

from facade import blocks, courses, unseen
from facade.outline import Outline
from facade.patchwork import Piece, around, box

from . import windows


def parts(plan):
    return unseen.apart(whole(plan), plan["unseen"])


def whole(plan):
    """The parts before what no photograph shows is taken out of them."""
    out = []
    for b in plan["blocks"]:
        body = Outline(b["ring"], b["z"], b["names"])
        for side, places in b.get("joints", {}).items():
            wide, deep = plan["joint"]
            for v in places:
                z = b["z"][0] + 0.3, b["z"][1] - 0.25
                body.patch(side, (v - wide / 2, v + wide / 2), z, deep, "wall")
        gaps = {}
        for d in b.get("doors", ()):
            windows.door(body, d, {"back": plan["door_back"]})
            gaps.setdefault(body.names[d["side"]], []).append(body.a(d["side"], *d["at"]))
        for a in b.get("arches", ()):
            arched(plan, body, a)
        pieces = body.faces("wall", b["top"], b.get("inset", 0.0), b.get("roof"))
        if "coping" in b:
            for key in ("wall", "red"):
                more = courses.course(body.ring, b["coping"], plan["coping"][key])
                pieces[key] = pieces.get(key, []) + more
        for key in ("stone", "cap") if "foot" in b else ():
            pieces[key] = courses.course(body.ring, b["foot"], plan["foot"][key], gaps=gaps)
        out.append(("_" + b["name"], [*pieces.items()], []))
    n = plan["wing_foot"]
    foot = [(k, [f for p in n["paths"] for f in blocks.strip(p, n[k])]) for k in ("stone", "cap")]
    return [*out, ("_wing_foot_UNVERIFIED", foot, [])]


def arched(plan, body, a):
    """A round-headed opening with a frame and dark glass in its depth."""
    n, line = plan["arch"], body.line(a["side"])
    (mid,), r = body.a(a["side"], a["mid"]), a["r"]
    arch, z = windows.Arch(mid, r, a["foot"], a["crown"]), (a["foot"] - 0.1, a["crown"] + 0.1)
    outer = arch.ring()
    inner = arch.ring(-n["frame"], a["foot"] + n["frame"])
    wide = mid - r - 0.05, mid + r + 0.05
    pieces = [Piece(p, 0.0, "wall") for p in around(box(*wide, *z), [outer])]
    pieces += [Piece(p, n["back"], "frame", "wall") for p in around(outer, [inner])]
    pieces.append(Piece(inner, n["back"] + 0.05, "glass"))
    k = 0 if abs(line.w[0]) > 0.5 else 1
    body.panel(a["side"], sorted(line.at(x)[k] for x in wide), z, pieces)
