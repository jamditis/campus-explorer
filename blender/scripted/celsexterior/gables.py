"""The four bays with curved gables: a block that stands out from the wall with its windows, the
gable's wall over the eave with a stone coping, the arched slot, and on the west front the cove
under the bay and the tiled hood over the top windows. Pure: a part is (label, [(material key,
faces), ...], rods); places on a bay are measured from its middle, to the right as seen from
outside."""

import math

from facade import blocks, lowroof, masonry, mass, moulding, panes
from facade.lines import Line, grown
from facade.outline import Outline
from facade.patchwork import Piece, arc, arched, box
from russhall import slopes

from . import arches, windows
from .design import DESIGN

ROUND = 24  # pieces of a half circle


def line_of(bay):
    """The bay's front as a line whose `a` is 0 at the bay's middle."""
    return Line(tuple(bay["at"]), bay["way"])


def block(plan, bay):
    """The bay below the eave's height with its windows, the slot and, where it reaches the ground,
    the arched window."""
    line, half, deep = line_of(bay), bay["half"], bay["deep"]
    ring = [line.at(-half), line.at(half), line.at(half, deep), line.at(-half, deep)]
    ring = [tuple(round(c, 5) for c in p) for p in ring]
    body = Outline(ring, bay["z"], {"front": 0})
    g, patches = DESIGN["window"], []
    for row in bay["rows"]:
        spans = [(half + c - row["wide"] / 2, half + c + row["wide"] / 2) for c in row["at"]]
        for some in [spans] if row.get("joined") else [[s] for s in spans]:
            patches += windows.group(some, row["z"], g, joined=True, sills=row.get("sill", True))
        for foot, head in row.get("blank", []):
            for some in [spans] if row.get("joined") else [[s] for s in spans]:
                patches += windows.blank(some, (foot, head), g)
    body.patches["front"] = patches
    pieces, outline = slot(plan["slot"], half)
    body.inlay("front", pieces, outline, 0.03)
    if "arch" in bay:
        pieces, outline = arches.opening(DESIGN["arch"], half + bay["arch"]["at"])
        body.inlay("front", pieces, outline)
    return body.faces(top="wall")


def slot(n, mid):
    """The deep narrow opening in the gable: a raised arched band round a reveal with dark glass."""
    r, w, (foot, crown), out = n["half"], n["half"] + n["band"], n["z"], []
    outer = arched(mid - w, mid + w, foot, crown + n["band"], ROUND)
    centre = (mid, crown - r)
    for side in (-1, 1):
        a0, a1 = sorted((mid + side * r, mid + side * w))
        out.append(Piece(box(a0, a1, foot, centre[1]), -n["out"], "wall"))
    ring = arc(centre, w, 0, 180, ROUND) + arc(centre, r, 180, 0, ROUND)
    out.append(Piece(ring, -n["out"], "wall"))
    out.append(Piece(arched(mid - r, mid + r, foot, crown, ROUND), n["deep"], "glass"))
    return out, outer


def slot_trim(n, line):
    """The slot's sill, the sloping metal in it, the blocks where its arch begins, and the bars of
    its window: {material key: faces}."""
    r, w, (foot, crown), d = n["half"], n["half"] + n["band"], n["z"], n["deep"]
    out = {"stone": masonry.block(line, (-w - 0.09, w + 0.09), (-0.1, 0.05), (foot - 0.16, foot))}
    ramp = [
        (0.0, foot - 0.02),
        (0.0, foot + 0.03),
        (d - 0.05, foot + n["ramp"]),
        (d - 0.05, foot - 0.02),
    ]
    near, far = ([(*line.at(a, e), z) for e, z in ramp] for a in (-r - 0.01, r + 0.01))
    out["frame"] = [
        near,
        far[::-1],
        *([near[i], near[i - 1], far[i - 1], far[i]] for i in range(4)),
    ]
    z = crown - r
    out["wall"] = [
        f
        for a in (-r - n["band"] / 2, r + n["band"] / 2)
        for f in masonry.block(line, (a - n["band"] / 2 - 0.03, a + n["band"] / 2 + 0.03),
                               (-n["out"] - 0.04, 0.02), (z - 0.06, z + 0.04))
    ]  # fmt: skip
    head = [(a, h) for a, h in reversed(arc((0.0, z), r + 0.005, 0, 180, ROUND))]
    opening_ = {"a": (-r - 0.005, r + 0.005), "foot": foot, "head": head}
    bars = {"bar": 0.045, "d": (d - 0.045, d + 0.02), "pane": (d + 0.03, d + 0.04)}
    levels = [foot + (crown - foot) * k / n["rows"] for k in range(1, n["rows"])]
    out["frame"] += panes.window(line, opening_, bars, (0.0,), levels)["frame"]
    return out


def gable(plan, bay):
    """The wall over the eave with its coping, and the lead at the coping's feet."""
    n, line, base = plan["gable"], line_of(bay), bay["z"][1]
    half, (out, tall) = n[bay["gable"]], n["cope"]
    path = [(-a, z) for a, z in half] + [(a, z) for a, z in reversed(half[:-1])]
    low = base - tall / 2
    # the coping covers the wall's edge, so the wall ends inside it
    ring = grown([(path[0][0], low), (path[-1][0], low), *path[::-1]], -tall / 2)
    cope = [(-out, -tall), (n["thick"] + out, -tall), (n["thick"] + out, 0.0), (-out, 0.0)]
    lead = []
    for a, way in ((path[0][0], 1), (path[-1][0], -1)):
        span = sorted((a - 0.05 * way, a + 0.28 * way))
        lead += masonry.block(
            line, span, (-0.04, n["thick"] + 0.12), (base - 0.08, path[0][1] + 0.01)
        )
    return {
        "wall": mass.upright(line, ring, (0.0, n["thick"])),
        "stone": moulding.along(line, path, cope),
        "lead": lead,
    }


def cove(plan, bay):
    """The curved underside of a bay that hangs on the wall, and the stone at its edge."""
    n, line, half, z = plan["cove"], line_of(bay), bay["half"], bay["z"][0]
    d, h = bay["stands"], n["high"]
    turn = [math.pi / 2 * k / 8 for k in range(9)]
    curve = [(0.03 + d * math.sin(t), z - h + h * math.cos(t)) for t in turn]
    ring = [*curve, (d + 0.12, z - h), (d + 0.12, z + 0.02), (0.03, z + 0.02)]
    near, far = ([(*line.at(a, e), y) for e, y in ring] for a in (-half + 0.02, half - 0.02))
    sides = [[near[i - 1], near[i], far[i], far[i - 1]] for i in range(len(ring))]
    out, tall = n["edge"]
    a = half + out
    stone = [line.at(x, y) for x, y in ((-a, -out), (a, -out), (a, d + 0.05), (-a, d + 0.05))]
    return {
        "wall": [near[::-1], far, *(sides[:1] + sides[9:])],
        "round wall": sides[1:9],
        "stone": masonry.prism(stone, z - tall, z + 0.012),
    }


def hood(plan, bay):
    """The tiled hood on two curved brackets."""
    n, line = plan["hood"], line_of(bay)
    half, out, (z0, z1) = n["half"], n["out"], n["z"]
    top = [[(*line.at(-half, -out), z0), (*line.at(half, -out), z0), (*line.at(half, 0.05), z1),
            (*line.at(-half, 0.05), z1)]]  # fmt: skip
    sides, under = lowroof.body(top, z0 - 0.05)
    fall = (z1 - z0) / (out + 0.05)
    eave = Line(line.at(-half, -out), bay["way"])
    ends = slopes.clay(slopes.tile_ends(eave, 0.0, 2 * half, z0, fall, plan["tiles"]))
    made = {"tile": top, "frame": [*sides, *under]}
    for key, faces in ends:
        made.setdefault(key, []).extend(faces)
    trim = made["frame"]
    path = [line.at(-half, 0.0), line.at(-half, -out), line.at(half, -out), line.at(half, 0.0)]
    trim += blocks.strip(
        path,
        [
            (-0.09, z0 - 0.17),
            (0.0, z0 - 0.17),
            (0.07, z0 - 0.12),
            (0.08, z0 - 0.01),
            (-0.09, z0 - 0.01),
        ],
    )
    trim += blocks.strip(
        path, [(-0.12, z0 - 0.3), (-0.03, z0 - 0.3), (-0.03, z0 - 0.16), (-0.12, z0 - 0.16)]
    )
    trim += masonry.block(
        line, (-half + 0.1, half - 0.1), (-out + 0.1, 0.02), (z0 - 0.22, z0 - 0.1)
    )
    for a in n["arms"]:
        trim += lowroof.bracket(line, a, n["wide"], arm(n))
    return made


def arm(n):
    """The outline of a bracket as (out, z): upright at the wall, level at the top, and between them
    a quarter circle that sweeps out."""
    foot, top, reach, thick = n["arm"]
    turn = [math.pi / 2 * k / 7 for k in range(8)]
    curve = [
        (
            thick + (reach - thick) * (1 - math.cos(t)),
            foot + 0.1 + (top - thick - foot - 0.1) * math.sin(t),
        )
        for t in turn
    ]
    return [(-0.05, foot), (thick, foot), *curve, (reach, top), (-0.05, top)]


def merge(*made):
    out = {}
    for some in made:
        for key, faces in some.items():
            out.setdefault(key, []).extend(faces)
    return list(out.items())


def parts(plan):
    out = []
    for bay in plan["bays"]:
        line, more = line_of(bay), []
        if "arch" in bay:
            glazing = arches.glazing(DESIGN["arch"], line, bay["arch"]["at"])
            more = [{"frame": glazing}]
        else:
            more = [cove(plan, bay), hood(plan, bay)]
        out.append(("_" + bay["name"], merge(block(plan, bay)), []))
        out.append(
            (
                f"_{bay['name']}_trim",
                merge(gable(plan, bay), slot_trim(plan["slot"], line), *more),
                [],
            )
        )
    return out
