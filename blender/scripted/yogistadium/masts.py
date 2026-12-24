"""The field's light masts: a tapered galvanised pole with a head of round lamps in rows, those of
the lowest row under a cross arm and those above it on bent rods.

Pure: a part is (label, [(material key, faces), ...], rods); a face is a ring of (s, u, z) that
looks out. s runs along the cross arm and u away from the field.
"""

import json
import math
from pathlib import Path

from facade import blocks

from .shapes import LOW, bent

LAMP = json.loads((Path(__file__).parent / "masts.json").read_text())["lamp"]


def _aimed(faces, at, turn, dip):
    """Faces round an axis that points up, turned to look `turn` degrees aside and `dip` degrees
    down from level toward the field, their origin moved to `at`."""
    lean, t = math.radians(90 + dip), math.radians(turn)
    c, k, ct, kt = math.cos(lean), math.sin(lean), math.cos(t), math.sin(t)

    def place(x, y, z):
        y, z = y * c - z * k, y * k + z * c  # tilt about s: up turns toward the field and down
        return at[0] + x * ct - y * kt, at[1] + x * kt + y * ct, at[2] + z

    return [[place(*p) for p in ring] for ring in faces]


def lamp(at, turn, dip):
    """{material: faces} of a lamp: a bowl with an opal face, its ballast box behind."""
    r = LAMP["r"]
    deep = LAMP["deep"]
    bowl, ends = blocks.turned((0, 0), [(0.3 * r, -deep), (0.8 * r, -0.45 * deep), (r, 0)], 8)
    face, lids = blocks.turned((0, 0), [(0.86 * r, -LOW), (0.86 * r, 0.02)], 8)
    box = blocks.box((-0.11, 0.11), (-0.11, 0.11), (-deep - 0.2, -deep + LOW))
    return {
        "lamp_bowl": _aimed([*bowl, *ends, *box], at, turn, dip),
        "flood": _aimed([*face, *lids], at, turn, dip),
    }


def head(rows, out, rods):
    """One head: `rows` from the lowest up, each {"z", "s": places of its lamps}."""
    arm = rows[0]
    s0, s1 = arm["s"][0] - 0.1, arm["s"][-1] + 0.1
    z = arm["z"] + 0.3
    out["pole"] += blocks.box((s0, s1), (-0.07, 0.07), (z - 0.07, z + 0.07))
    for k, row in enumerate(rows):
        for i, s in enumerate(row["s"]):
            side = (i - (len(row["s"]) - 1) / 2) / len(row["s"])
            turn, dip = LAMP["fan"] * side, LAMP["dip"] + LAMP["more"] * (len(rows) - 1 - k)
            for key, faces in lamp((s, -0.42, row["z"]), turn, dip).items():
                out[key] += faces
            if k:
                foot = (s + 0.16, 0.0, z)
                path = [foot, (s + 0.16, 0.0, row["z"] - 0.1), (s, -0.14, row["z"] + 0.02)]
                rods += bent("pole", 0.028, path)
            else:
                rods.append(("pole", 0.028, (s, 0.0, z), (s, -0.16, row["z"] + 0.04)))


def parts(p):
    out, rods = {"pole": [], "lamp_bowl": [], "flood": [], "concrete": []}, []
    foot, top = p["foot"], p["heads"][-1][0]["z"] + 0.42
    shaft, ends = blocks.turned((0, 0), [(p["r"][0], foot), (p["r"][1], top)], 12)
    out["pole"] += [*shaft, *ends]
    out["concrete"] = blocks.box((-0.55, 0.55), (-0.55, 0.55), (foot - 0.6, foot + 0.35))
    for rows in p["heads"]:
        head(rows, out, rods)
    return [("", list(out.items()), rods)]
