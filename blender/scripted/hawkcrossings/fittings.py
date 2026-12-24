"""What hangs on the walls of Hawk Crossings: the names of the rows, cabinets, conduits, and the
low wing on the south side of the low block. Pure."""

from facade import lowroof, serifs
from facade.blocks import box, strip, turned
from facade.mass import extruded
from kassertheater.letters import plate
from moreheadhall.serifs import FINE, FOOT, STEM, THICK

from . import shape


def _f():
    """The letter F, which the shared type lacks."""
    s, t, f, long = FOOT, THICK, FINE, 0.5
    ring = [(-s, 0), (STEM + s, 0), (STEM + s, t), (STEM, t), (STEM, 0.45), (0.33, 0.45),
            (0.33, 0.38), (0.38, 0.38), (0.38, 0.45 + f + 0.07), (0.33, 0.45 + f + 0.07),
            (0.33, 0.45 + f), (STEM, 0.45 + f), (STEM, 1 - f), (long - 0.1, 1 - f),
            (long - 0.05, 0.78), (long, 0.78), (long, 1), (-s, 1), (-s, 1 - t), (0, 1 - t),
            (0, t), (-s, t)]  # fmt: skip
    return [ring]


def name(plan):
    """The raised letters of the row's name over the upper string."""
    n = plan["letters"]
    group, sec, k = shape.sections(plan)[n["section"]]
    line, top = shape.body(plan, group, (0, 1)).line(f"front{k}"), shape.level(group)
    a0, a1 = (s - sec["s"][0] for s in n["s"])
    z, text = tuple(top + h for h in n["z"]), n["text"]
    if text[0] != "F":
        return {"letter": serifs.word(line, text, (a0, a1), z, n["off"])}
    high = z[1] - z[0]
    letter = plate(line, a0, z, _f(), n["off"])
    return {"letter": letter + serifs.word(line, text[1:], (a0 + 0.62 * high, a1), z, n["off"])}


def boxes(plan):
    """Cabinets, meters and boxes, and the pipes of the electricity."""
    out = {}
    for b in plan.get("boxes", []):
        out.setdefault(b["what"], []).extend(box(b["s"], b["u"], b["z"]))
    for c in plan.get("conduits", []):
        skin, ends = lowroof.pipe([tuple(p) for p in c["points"]], c["radius"], 6)
        out.setdefault("round " + c["what"], []).extend(skin)
        out.setdefault(c["what"], []).extend(ends)
    for d in plan.get("discs", []):
        skin, ends = turned(d["at"], d["profile"], 8)
        out.setdefault(d["what"], []).extend([*skin, *ends])
    return out


def wing(plan):
    """The low wing: a block whose roof falls in one slope to a lower part at the back, the coping
    with its board along the slope as on the level."""
    w, n = plan["wing"], plan["design"]
    sides, ends = extruded(w["section"], w["s"])
    top = max(z for _, z in w["section"])
    out = {"wall": [*ends], "roof": []}
    for face, p, q in zip(sides, w["section"], [*w["section"][1:], w["section"][0]], strict=True):
        out["roof" if q[0] < p[0] and min(p[1], q[1]) > w["section"][0][1] else "wall"].append(face)
    out["wall"] += box(*w["rear"])
    out["coping"] = []
    low = min(z for _, z in w["section"][2:])
    for path, z in ((w["coping"], top + 0.08), (w["rear_coping"], low + 0.08)):
        path = [tuple(p) for p in path]
        out["coping"] += strip(path, [(o, z + h) for o, h in n["coping"]])
        out["wall"] += strip(path, [(o, z + h) for o, h in n["board"]])
    for key, (a, b), (out0, in1) in (("coping", (0.0, -0.35), (0.1, 0.23)),
                                     ("wall", (-0.3, -0.76), (0.042, 0.02))):  # fmt: skip
        (u0, z0), (u1, z1) = w["rake"]
        ring = [(u0, z0 + b), (u1, z1 + b), (u1, z1 + a), (u0, z0 + a)]
        sides, ends = extruded(ring, (w["s"][0] - out0, w["s"][0] + in1))
        out[key] += [*sides, *ends]
    return out
