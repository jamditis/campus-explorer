"""One side of the stadium, on the left or the right of the house: the high white wall with its
arched way in, the wheelchair ramp in two runs behind it, the way through to the walk before the
seats, and the dugout with its rooms.

Pure: a part is (label, [(material key, faces), ...], rods); a face is a ring of (s, u, z) that
looks out. s runs along the wall away from the house, u away from the field.
"""

from facade import blocks, mass
from facade.lines import Line

from .field import sheet
from .shapes import pierced, sloped, solid


def _box(s, u):
    return [(s[0], u[0]), (s[1], u[0]), (s[1], u[1]), (s[0], u[1])]


def _rail(points, high, posts):
    """A handrail at two heights over a line of (s, u, z) with posts no further apart than
    `posts`."""
    out = []
    for p, q in zip(points, points[1:], strict=False):
        for h in (high, high * 0.52):
            out.append(("rail", 0.021, (*p[:2], p[2] + h), (*q[:2], q[2] + h)))
        long = ((q[0] - p[0]) ** 2 + (q[1] - p[1]) ** 2) ** 0.5
        n = max(1, round(long / posts))
        for i in range(n + 1):
            v = [a + (b - a) * i / n for a, b in zip(p, q, strict=True)]
            out.append(("rail", 0.021, (*v[:2], v[2] - 0.02), (*v[:2], v[2] + high)))
    return out


def wall(p):
    w = p["wall"]
    out = {"wall": pierced(w["s"], (p["foot"], w["top"]), w["way"], w["u"])}
    lamp = w["lamp"]
    out["dark"] = blocks.box(
        (lamp["s"] - 0.1, lamp["s"] + 0.1), (w["u"][1] - 0.02, w["u"][1] + 0.2), lamp["z"]
    )
    return out


def ramp(p):
    """Two runs with a landing between them, and the slope on through the arch to the walk."""
    r, foot = p["ramp"], p["foot"]
    (u0, u1), (v0, v1) = r["upper_u"], r["lower_u"]
    a, b, c, d = r["door"], r["turn"], r["end"], r["toe"]  # s: landing's far edge, then the runs
    top, mid, low = r["z"]
    way = p["wall"]["way"]["a"]
    out = solid(_box((a, way[1]), (u0, u1)), foot, top)
    out += solid(_box((way[1], b), (u0, u1)), foot, lambda s, _u: top + (mid - top) * (s - way[1])
                 / (b - way[1]))  # fmt: skip
    out += solid(_box((b, c), (u0, v1)), foot, mid)
    fall = (mid - low) / (b - d)
    # the toe goes on down into the paving, so that no edge stands up there
    out += solid(_box((d - 0.4, b), (v0, v1)), foot, lambda s, _u: mid - (b - s) * fall)
    e, z = p["passage"], p["deck"]
    out += solid(_box(way, (e["u"], u0)), foot, sloped((e["u"], u0), (z, top)))
    rods, h, n = [], r["rail"], r["posts"]
    k = 0.06
    rods += _rail([(way[1] + 0.1, u1 - k, top), (b, u1 - k, mid)], h, n)
    rods += _rail([(a + k, u0 + k, top), (a + k, u1 - k, top), (way[1] + 0.1, u1 - k, top)], h, n)
    rods += _rail([(way[1] + 0.1, u0 + k, top), (b, u0 + k, mid), (c - k, u0 + k, mid)], h, n)
    turn = [(c - k, u0 + k, mid), (c - k, v1 - k, mid), (b, v1 - k, mid), (d, v1 - k, low)]
    rods += _rail(turn, h, n)
    rods += _rail([(b, v0 + k, mid), (d, v0 + k, low)], h, n)
    return {"concrete": out}, rods


def dugout(p):
    d, foot = p["dugout"], p["foot"]
    (s0, s1), s2, t = d["s"], d["room_end"], 0.2
    (v0, v1), ridge, room = d["u"], d["ridge"], d["room_u"]
    front, back, top, thick = d["eave"][0], d["eave"][1], d["top"], 0.12
    out = {"wall": [], "roof": [], "dark": []}

    def under(v):
        far, eave = (v0, front) if v < ridge else (v1, back)
        return top + (eave - top) * (v - ridge) / (far - ridge)

    whole = [(v0, front - thick), (ridge, top - thick), (v1, back - thick), (v1, back),
             (ridge, top), (v0, front)]  # fmt: skip
    cut = d["short_u"]
    short = [(cut, under(cut) - thick), (ridge, top - thick), (v1, back - thick), (v1, back),
             (ridge, top), (cut, under(cut))]  # fmt: skip
    for section, s in ((whole, (s0, s1)), (short, (s1, s2)))[: 1 + (s2 > s1)]:
        sides, ends = mass.extruded(section, s)
        out["roof"] += [*sides, *ends]
    # the rooms behind the bench, closed, under the same roof
    house = [(room[0], foot), (room[1], foot), (room[1], under(room[1]) - 0.04),
             (ridge, top - 0.04), (room[0], under(room[0]) - 0.04)]  # fmt: skip
    sides, ends = mass.extruded(house, (s0 + 0.2, s2 - 0.3))
    out["wall"] += [*sides, *ends]
    for s in (s0 + 0.2, s1 - 0.2 - t):  # the walls at both ends of the bench
        end = [(v0 + 0.35, foot), (room[0] + 0.02, foot), (room[0] + 0.02, under(room[0]) - 0.04),
               (v0 + 0.35, under(v0 + 0.35) - 0.04)]  # fmt: skip
        sides, ends = mass.extruded(end, (s, s + t))
        out["wall"] += [*sides, *ends]
    line = Line((s2, room[1]), 180.0)
    for a, b in d["doors"]:
        ring = [(s2 - b, p["ground"]), (s2 - a, p["ground"]), (s2 - a, d["door_top"]),
                (s2 - b, d["door_top"])]  # fmt: skip
        out.setdefault("door", []).extend(mass.upright(line, ring, (-0.03, 0.02)))
    for a, b in d["slots"]["s"]:  # low windows under the eave
        low, high = d["slots"]["z"]
        ring = [(s2 - b, low), (s2 - a, low), (s2 - a, high), (s2 - b, high)]
        out["dark"] += mass.upright(line, ring, (-0.03, 0.02))
    b = d["bench"]
    seat = (s0 + 0.6, s1 - 0.6), (room[0] - b["deep"], room[0] + 0.02)
    out["bench"] = blocks.box(*seat, (b["z"] - 0.06, b["z"]))
    n = b["legs"]
    for i in range(n):
        s = seat[0][0] + 0.3 + (seat[0][1] - seat[0][0] - 0.6) * i / (n - 1)
        out["bench"] += blocks.box((s - 0.04, s + 0.04), seat[1], (foot, b["z"] - 0.05))
    for s in d["posts"]:
        out["dark"] += blocks.box(
            (s - 0.05, s + 0.05), (v0 + 0.4, v0 + 0.5), (foot, under(v0 + 0.45) - 0.04)
        )
    v = d["vent"]
    out["vent"] = blocks.box(
        (v["s"] - 0.3, v["s"] + 0.3), (ridge + 0.2, ridge + 0.8), (top - 0.4, top + v["high"])
    )
    return out


def gate(p):
    """The two white posts before the ramp's landing, and the dark panels that close the gap between
    them and the one to the house."""
    g = p["gate"]
    out = []
    for s, u in g["at"]:
        h = g["wide"] / 2
        out += blocks.box((s - h, s + h), (u - h, u + h), (p["foot"], g["top"]))
    dark = []
    for a, b in g["panels"]:
        dark += sheet((*a, *g["panel_z"]), (*b, *g["panel_z"]), 0.05)
    return {"wall": out, "dark": dark}


def parts(p):
    walk, rods = ramp(p)
    out = {}
    for made in (wall(p), dugout(p), gate(p)):
        for key, faces in made.items():
            out[key] = out.get(key, []) + faces
    return [("", list(out.items()), []), ("_ramp", list(walk.items()), rods)]
