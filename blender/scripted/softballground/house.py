"""The house behind home plate: below, the rooms with the serving counter toward the forecourt under
one long sloping roof; above, the press box with windows to the field under a hipped roof.

Pure: a part is (label, [(material key, faces), ...], rods); a face is a ring of (s, u, z) that
looks out. s runs along the house, u from the field to the forecourt.
"""

from facade import blocks, mass
from facade.lines import Line

from .shapes import arch, pierced, solid

PROUD = (-0.015, 0.03)  # a pane or a plate on a wall: from before it to inside it


def _plate(line, a, z):
    ring = [(a[0], z[0]), (a[1], z[0]), (a[1], z[1]), (a[0], z[1])]
    return mass.upright(line, ring, PROUD)


def _moved(faces, u):
    return [[(s, v + u, z) for s, v, z in ring] for ring in faces]


def lower(p):
    """The rooms, their long roof and the counter in the part that stands forward."""
    half, u, bay, r = p["half"], p["u"], p["bay"], p["roof"]

    def under(_s, v):  # the roof is one plane, from the stand down to the forecourt
        return r["level"] - r["fall"] * v

    foot, t = p["foot"], r["thick"]
    out = {"wall": [], "roof": []}
    ring = [(-half, u[0]), (half, u[0]), (half, u[1]), (-half, u[1])]
    out["wall"] += solid(ring, foot, lambda s, v: under(s, v) - t / 2)
    c = p["counter"]
    inner = [(-bay["half"], u[1] - 0.1), (bay["half"], u[1] - 0.1)]
    back = bay["u"] - c["deep"]
    ring = [*inner, (bay["half"], back), (-bay["half"], back)]
    out["wall"] += solid(ring, foot, lambda s, v: under(s, v) - t / 2)
    out["shutter"] = _plate(Line((c["a"][1], back), 180.0), (0, c["a"][1] - c["a"][0]), c["shut"])
    top = under(0, bay["u"]) - t / 2
    front = pierced((-bay["half"], bay["half"]), (foot, top), c, (0.0, c["deep"]))
    out["wall"] += _moved(front, back)
    out["wall"] += blocks.box(c["a"], (back, bay["u"]), (foot, c["sill"]))
    out["ledge"] = blocks.box(
        (c["a"][0] - 0.1, c["a"][1] + 0.1), (back, bay["u"] + 0.25), (c["sill"], c["sill"] + 0.07)
    )
    for s0, s1, v0, v1 in r["pieces"]:  # beside the press box it runs on to the seats
        section = [(v0, under(0, v0) - t), (v1, under(0, v1) - t), (v1, under(0, v1)),
                   (v0, under(0, v0))]  # fmt: skip
        sides, ends = mass.extruded(section, (s0, s1))
        out["roof"] += [*sides, *ends]
    o = p["eyes"]  # the small round openings under the eave
    line = Line((0.0, u[1]), 180.0)
    out["eye"] = []
    for s in o["s"]:
        for side in (-s, s):
            ring = arch((side - o["r"], side + o["r"]), o["z"], o["z"] + o["r"], 6)
            low = [(2 * side - a, 2 * o["z"] - z) for a, z in ring[1:-1]]
            out["eye"] += mass.upright(line, [*ring, *low], PROUD)
    return out


def upper(p):
    """The press box: walls, the windows to the field with a dark opening beside them, the hatch
    over the lower roof."""
    q, w = p["press"], p["press"]["windows"]
    (u0, u1), (z0, z1), half = q["u"], q["z"], q["half"]
    out = {"wall": blocks.box((-half, half), (u0, u1), (z0, z1)), "glass": []}
    mid = q["middle"]
    out["wall"] += blocks.box((-mid["half"], mid["half"]), (u1 - 0.05, mid["u"]), (z0, z1))
    field = Line((0.0, u0), 0.0)
    for a in w["field"]:
        out["glass"] += _plate(field, a, w["z"])
    out["dark"] = _plate(field, q["opening"]["s"], q["opening"]["z"])
    d = mid["door"]
    out["shutter"] = _plate(Line((d["s"][1], mid["u"]), 180.0), (0, d["s"][1] - d["s"][0]), d["z"])
    return out


def _wing(r, side):
    """The lower hipped roof over one end of the press box; `side` is +1 or -1."""
    (v0, v1), eave, low = r["wing_u"], r["eave"], r["eave"] - r["thick"]
    ridge, inner, outer = (v0 + v1) / 2, r["half"] - 0.05, r["wing"]
    run = (v1 - v0) / 2
    top = eave + run * r["pitch"]
    a, b = (inner, v0, eave), (outer, v0, eave)
    c, d = (outer, v1, eave), (inner, v1, eave)
    e, f = (outer - run, ridge, top), (inner, ridge, top)
    faces = [[a, b, e, f], [b, c, e], [c, d, f, e]]
    ring = [a, b, c, d]
    faces += [[(*p[:2], low), (*q[:2], low), q, p] for p, q in zip(ring, ring[1:], strict=False)]
    faces.append([(*q[:2], low) for q in ring[::-1]])
    if side > 0:
        return faces
    return [[(-s, u, z) for s, u, z in ring][::-1] for ring in faces]


def hat(p):
    r = p["press"]["roof"]
    (a, b), eave, low = r["u"], r["eave"], r["eave"] - r["thick"]
    ridge = eave + (b - a) / 2 * r["pitch"]
    section = [(a, low), (b, low), (b, eave), ((a + b) / 2, ridge), (a, eave)]
    sides, ends = mass.extruded(section, (-r["half"], r["half"]))
    return {"roof": [*sides, *ends, *_wing(r, 1), *_wing(r, -1)]}


def parts(p):
    out = {}
    for made in (lower(p), upper(p), hat(p)):
        for key, faces in made.items():
            out[key] = out.get(key, []) + faces
    return [("", list(out.items()), [])]
