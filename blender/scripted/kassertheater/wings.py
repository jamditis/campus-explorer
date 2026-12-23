"""The theatre's flat-roofed wings: the south walls over the arcade with their windows and the
quatrefoil, the low part behind the parking deck, the block on the north side, and the wide maroon
lids on their edges. Pure: a part is a list of (material key, faces); a face is a ring of (s, u, z)
that looks out.
"""

import copy
import math

from facade import blocks
from facade.relief import Patch, merged, rim, skin, walk, window

from . import tower
from .hall import arm

SEAM = (-0.0125, 0.0125)  # a joint between two sheets of a lid


def quatrefoil(q, parts=9):
    """The outline of a quatrefoil round (0, 0), anticlockwise from its right tip: a pair of lobes
    above and below, a smaller pair at the sides, each given as (its middle, its radius)."""
    (v, r), (h, p) = q["tall"], q["wide"]
    # where the right lobe meets the upper one: on the line both circles share
    c = (r * r - p * p + h * h - v * v) / 2  # h * x - v * z = c
    a, b, d = (v / h) ** 2 + 1, 2 * v * (c / h - h) / h, (c / h - h) ** 2 - p * p
    z = (-b + math.sqrt(b * b - 4 * a * d)) / (2 * a)
    x = (c + v * z) / h
    side, up = math.atan2(z, x - h), math.atan2(z - v, x)
    first = [(h + p * math.cos(t), p * math.sin(t)) for t in _turn(0, side, parts)]
    top = [(r * math.cos(t), v + r * math.sin(t)) for t in _turn(up, math.pi / 2, parts)]
    quarter = [*first[:-1], *top]
    half = quarter + [(-x, z) for x, z in quarter[-2::-1]]
    return half + [(x, -z) for x, z in half[-2:0:-1]]


def _turn(a, b, parts):
    return [a + (b - a) * i / parts for i in range(parts + 1)]


def openings(line, w):
    """The patches of a row of windows and where they lie along the wall, [(a0, a1), ...]."""
    out, spans = [], []
    for s0, s1 in w["s"]:
        a, b = ((s - line.start[0]) / line.w[0] for s in (s0, s1))
        spans.append((a, b))
        foot = w["z"][0] - w["sill"]["tall"] + 0.03
        out.append(Patch(a, b, foot, w["z"][0], w["back"], "maroon"))
        out += window((a, b), w["z"], w["back"], w["bar"])
    return out, spans


def south_wall(wing):
    """The faces of a wing's south wall between its underside and its top."""
    line, long = blocks.side(wing["ring"], 0)
    cuts, _ = openings(line, wing["windows"])
    q = wing.get("quatrefoil")
    if not q:
        return skin(line, (0, long), wing["z"], cuts)
    middle, (low, high) = (q["at"][0] - line.start[0]) / line.w[0], wing["z"]
    end = middle - 1.3
    out = skin(line, (0, end), wing["z"], cuts)
    outline = [(middle + x, q["at"][1] + z) for x, z in quatrefoil(q)]

    def at(a, d, z):
        return (*line.at(a, d), z)

    n = len(outline)
    k = n // 4  # the top; the outline starts at the right tip
    ring = [at(a, 0, z) for a, z in outline]
    left = ring[k : 3 * k + 1]  # over the left tip to the foot
    right = [*ring[3 * k :], *ring[: k + 1]]
    edge = walk(rim(out), at(end, 0, low), at(end, 0, high))  # upwards, as the skin runs it
    foot, crown = at(middle, 0, low), at(middle, 0, high)
    out["wall"] += [
        [*edge[::-1], foot, *left[::-1], crown],
        [foot, at(long, 0, low), at(long, 0, high), crown, *right[::-1]],
    ]
    # the metal lining from the wall's face in, the frame, and the pane behind it
    front, bar = q["frame"]
    slim = {"tall": (q["tall"][0], q["tall"][1] - bar), "wide": (q["wide"][0], q["wide"][1] - bar)}
    inner = [(middle + x, q["at"][1] + z) for x, z in quatrefoil(slim)]
    rows = [ring, [at(a, front, z) for a, z in outline]]
    rows += [[at(a, d, z) for a, z in inner] for d in (front, q["deep"])]
    for a, b in zip(rows, rows[1:], strict=False):
        out["maroon"] += [[a[i - 1], a[i], b[i], b[i - 1]] for i in range(n)]
    out["glass"].append(rows[-1])
    return out


def walls(wings):
    """Every wing as a closed shell with its roof behind the parapet."""
    out = []
    for wing in wings.values():
        skins = {0: south_wall(wing)} if "windows" in wing else None
        out.append(blocks.shell(wing["ring"], *wing["z"], skins, wing["inset"], wing["roof"]))
    return list(merged(*out).items())


def lids(entries):
    """The wide metal lids on the walls' edges with the grey lines of their joints. `z` is the
    soffit, the top at the front and the top at the back; `joints` are the first place along the
    lid's first side, the step and the number."""
    out, lines = [], []
    for e in entries:
        (back, front), (under, top, behind) = e["o"], e["z"]
        ring = [(back, under), (front, under), (front, top), (back, behind)]
        first, *rest = e["path"]
        line, (start, step, n) = blocks.side(e["path"], 0)[0], e.get("joints", (0, 0, 0))
        at = [start + k * step + o for k in range(n) for o in SEAM]
        faces = blocks.strip([first, *(line.at(a, 0) for a in at), *rest], ring)
        for k in range(1, len(at), 2):  # between a joint's two edges: its face and its top
            lines += [faces[4 * k + 1], faces[4 * k + 2]]
            faces[4 * k + 1] = faces[4 * k + 2] = None
        out += [f for f in faces if f]
    return [("maroon", out), ("gutter", lines)]


def brackets(entries, inferred):
    """The curved arms under the lids: those that a photograph or the scan shows, or those that the
    plan marks as `unverified`. `wall` is how far the wall they stand on lies outside the lid's
    path."""
    out = []
    for e in entries:
        front, under = e["o"][1], e["z"][0]
        for arms in e.get("arms", []):
            if arms.get("unverified", False) != inferred:
                continue
            line, wall = copy.copy(blocks.side(e["path"], arms["side"])[0]), arms.get("wall", 0)
            line.start = line.at(0, -wall)
            for a in arms["at"]:
                out += arm(line, a, front - 0.06 - wall, under - 0.33, under)
    return [("maroon", out)]


def bases(entries):
    """The base courses along the feet of the walls: plain ones with a splayed upper edge, or
    panels with open joints under a cap that stands a little further out."""
    out = []
    for e in entries:
        (z0, z1), o, path, joint = e["z"], e["out"], e["path"], 0.004
        if "panels" not in e:
            edge = [(o, z1 - e["splay"]), (0, z1)]
            out += blocks.strip(path, [(-0.05, z0), (o, z0), *edge, (-0.05, z1)])
            continue
        (s, u0), (_, u1) = path  # a wall that looks east
        cap, long = z1 - e["cap"], (u1 - u0) / e["panels"]
        end = u1 + (o + 0.015 if e.get("corner") else 0)  # round the corner's edge
        ring = [(-0.03, cap), (o + 0.015, cap), (o + 0.015, z1), (-0.03, z1)]
        out += blocks.strip([(s, u0), (s, end)], ring)
        ring = [(-0.05, z0), (o, z0), (o, cap + 0.05), (-0.05, cap + 0.05)]
        for k in range(e["panels"]):
            a = u0 + k * long + joint if k else u0 + 0.015
            b = u0 + (k + 1) * long - joint if k < e["panels"] - 1 else end - 0.015
            out += blocks.strip([(s, a), (s, b)], ring)
    return [("wall", out)]


def fittings(wings, flashings):
    """The windows' sills, and the metal strips where a wall rises from a roof."""
    sills, strips = [], []
    for wing in wings.values():
        if "windows" in wing:
            line, w = blocks.side(wing["ring"], 0)[0], wing["windows"]
            for a, b in openings(line, w)[1]:
                sills += tower.sill(line, w, a, b)
    for f in flashings:
        low, high = f["z"]
        ring = [(-0.05, low), (0.02, low), (0.02, high), (-0.05, high)]
        strips += blocks.strip(f["path"], ring)
    return [("silver", sills), ("sill", strips)]
