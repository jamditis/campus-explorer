"""The two towers of the station's parking deck, one plan for both: scored precast walls, windows
of many panes whose upper row ends under one wide arc, a belt between the topmost windows, a red
hip roof, downpipes, and the frames round the doors.

Pure: a part is (label, [(material key, faces), ...], rods); a face is a ring of (s, u, z) that
looks out. Places are s on the sides that look south or north, u on the others.
"""

from itertools import pairwise

from facade import blocks, hiproof, lowroof, panelled, panes, patchwork
from facade.carved import Side

JOINT = (0.03, 0.02, "joint")  # the width and depth of a score, and its key


def opening(plan, side, w):
    """The hole of a window: under a level head or under the arc it shares with others."""
    a = side.a(w["at"])
    if "arc" not in w:
        return panelled.flat(a, *w["z"])
    arc = plan["arcs"][w["arc"]]
    x, y = arc["centre"]
    return panelled.under(a, w["z"][0], (side.sign * x, y), arc["radius"])


def wall(plan, f):
    """One side as a closed body, and the windows in it."""
    side = Side(f["face"], f["heading"])
    ends, z = side.a(f["span"]), (plan["foot"], plan["top"])
    holes = [opening(plan, side, w) for w in f["windows"]]
    gaps = [panelled.flat(side.a(o["at"]), *o["z"]) for o in f["open"]]
    belt = plan.get("belt")
    bands = [(*ends, *belt["z"], -belt["out"])] if belt else []
    if "belt_gap" in f:  # the clock hangs there
        a0, a1 = side.a(f["belt_gap"])
        bands = [(p, q, *bands[0][2:]) for p, q in ((ends[0], a0), (a1, ends[1]))]
    lines = [(h, *ends) for h in f["joints"]]
    posts = []
    for at in {tuple(w["at"]) for w in f["windows"]}:  # upright joints between a column's windows
        tiers = sorted(w["z"] for w in f["windows"] if tuple(w["at"]) == at)
        for under, over in pairwise(tiers):
            posts += [
                (c, under[1], over[0]) for c in (side.a(at)[0] - 0.015, side.a(at)[1] + 0.015)
            ]
    inlays = []
    for name, *run in f.get("arc_lines", []):
        x, y = plan["arcs"][name]["centre"]
        centre, radius = (side.sign * x, y), plan["arcs"][name]["radius"]
        inlays.append((panelled.arc_line(side.a(run), centre, radius, JOINT[0]), *JOINT[1:]))
    made = panelled.layout(ends, z, [*holes, *gaps], lines, posts, bands, inlays, JOINT)
    skin = patchwork.skin(side.line, made, plan["thick"], "inner")
    skin = panelled.mitred(side.line, skin, [(ends[0], -1), (ends[1], 1)])
    out = {"frame": [], "glass": []}
    for w, hole in zip(f["windows"], holes, strict=True):
        middle = [sum(hole["a"]) / 2]
        glazed = panes.window(side.line, hole, plan["window"], middle, w["transoms"], w.get("door"))
        for key, faces in glazed.items():
            out[key] += faces
    return skin, out


def corners(plan):
    """What closes the belt at the tower's four corners."""
    b = plan["belt"]
    s = [f["face"] for f in plan["walls"] if f["heading"] % 180 == 90]
    u = [f["face"] for f in plan["walls"] if f["heading"] % 180 == 0]
    out = []
    for c, x in ((min(s), -1), (max(s), 1)):
        for e, y in ((min(u), -1), (max(u), 1)):
            out += blocks.box(sorted((c, c + x * b["out"])), sorted((e, e + y * b["out"])), b["z"])
    return out


def bay(line, side, b, n):
    """The frame round a doorway and the still panes beside the leaves; the light over the doors
    is a window of its own."""
    a, (z0, z1), w = side.a(b["at"]), b["z"], 0.05
    frame, glass = [], []

    def bar(a0, a1, y0, y1, into=frame, d=n["d"]):
        into.extend(panes.prism(line, patchwork.box(a0, a1, y0, y1), d))

    bar(a[0], a[0] + w, z0, z1)
    bar(a[1] - w, a[1], z0, z1)
    bar(a[0] + w, a[1] - w, z1 - 0.04, z1)
    if "leaves" in b:
        first, last = side.a(b["leaves"])
        for p, q, inner in ((a[0] + w, first, first), (last, a[1] - w, last)):
            bar(*((q - w, q) if inner == first else (p, p + w)), z0, z1 - 0.04)
            p, q = (p, q - w) if inner == first else (p + w, q)
            bar(p, q, z0, z0 + 0.1)
            bar(p, q, z0 + 0.1, z1 - 0.04, glass, n["pane"])
    if "head" in b:  # the light over a pair of doors
        light = panes.window(line, panelled.flat(a, z1, b["head"]), n, [sum(a) / 2])
        frame += light["frame"]
        glass += light["glass"]
    return frame, glass


def body(plan):
    """The walls with their windows, the roof, the floors inside, the pipes and the fittings."""
    out, inner = [], [sorted(v) for v in zip(*_inside(plan), strict=True)]
    for f in plan["walls"]:
        skin, made = wall(plan, f)
        out.append((f"_{f['name']}", list(skin.items()), []))
        if made["frame"]:
            out.append((f"_{f['name']}_windows", list(made.items()), []))
    if "belt" in plan:
        out.append(("_belt_corners", [("wall", corners(plan))], []))
    roof = hiproof.roof(plan["roof"]["place"], plan["roof"]["n"])
    out.append(("_roof", list(roof.items()), []))
    floors = [ring for z in plan["floors"] for ring in blocks.box(*inner, z)]
    out.append(("_floors_UNVERIFIED", [("slab", floors)], []))
    pipes = []
    for way in plan["pipes"]:
        skin, ends = lowroof.pipe(lowroof.rounded(way, 0.12), 0.05, 8)
        pipes += [("round pipe", skin), ("pipe", ends)]
    out.append(("_downpipes", pipes, []))
    for b in plan["boxes"]:
        side, faces = Side(b["face"], b["heading"]), []
        for c0, c1, z0, z1 in b["at"]:
            ring = patchwork.box(*side.a((c0, c1)), z0, z1)
            faces += panes.prism(side.line, ring, b["d"])
        out.append((f"_{b['name']}", [(b["what"], faces)], []))
    return out


def _inside(plan):
    """Two opposite corners of the room between the walls."""
    t, s, u = plan["thick"], [], []
    for f in plan["walls"]:
        inward = f["face"] + (t if f["heading"] in (0, 270) else -t)
        (u if f["heading"] % 180 == 0 else s).append(inward)
    return list(zip(sorted(s), sorted(u), strict=True))


def parts(plan):
    out = body(plan) if "walls" in plan else []
    frame, glass = [], []
    for b in plan["bays"]:
        side = Side(b["face"], b["heading"])
        made = bay(side.line, side, b, plan["window"])
        frame, glass = frame + made[0], glass + made[1]
    pieces = [("frame", frame), ("glass", glass)] if glass else [("frame", frame)]
    label = "_door_frames" if "walls" in plan else ""
    return [*out, (label, pieces, [])]
