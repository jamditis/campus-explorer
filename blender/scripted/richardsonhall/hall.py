"""The body of Richardson Hall: brick storeys in a cross with slit windows, the ribbon window of the
second storey, the smooth light band round the roof, and the ground floor that stands back behind
piers.

The plan is the same on both sides of its two middle lines, so each front is told once and turned.
Pure; a part is (label, [(material key, faces), ...], rods).
"""

from facade.carved import Side, shell


def sides(plan):
    """The two long fronts and the two of the cross: (which, side, its middle)."""
    (s0, s1), (u0, u1), (m, n) = plan["long"]["s"], plan["cross"]["u"], plan["middle"]
    return [
        ("east", Side(s1, 90), n),
        ("west", Side(s0, 270), n),
        ("south", Side(u0, 0), m),
        ("north", Side(u1, 180), m),
    ]


def grown(span, by):
    return span[0] - by, span[1] + by


def masses(plan):
    z, long, cross, core = plan["z"], plan["long"], plan["cross"], plan["core"]
    foot, (up, brow), (low, top) = plan["foot"], z["upper"], z["band"]
    ledge, neck, wall = plan["ledge"], plan["neck"], plan["base"]["wall"]
    ends = [z["roof"], top]
    porch = grown(core["u"], -(plan["porch"]["back"] - core["u"][0]))
    out = [
        # the ground floor, back from the storeys over it, on a pale concrete base
        (grown(long["s"], -wall), long["low"], (foot, z["soffit"]), "brick"),
        (grown(long["s"], -wall), long["low"], (foot, plan["base"]["pale"]), "white"),
        (core["s"], porch, (foot, z["soffit"]), "brick"),
        # the second storey, with a brick ledge under the third
        (long["s"], long["low"], (z["soffit"], z["low_ledge"]), "brick"),
        (grown(long["s"], -ledge), long["low"], (z["low_ledge"], up), "brick"),
        (core["s"], core["u"], (z["soffit"], low), "brick"),
        (cross["s"], cross["u"], (z["soffit"], z["spandrel"]), "brick"),
        (cross["s"], grown(cross["u"], -ledge), (z["spandrel"], up), "brick"),
        (long["s"], long["u"], (up, brow), "brick"),
        (cross["s"], cross["u"], (up, brow), "brick"),
        (grown(long["s"], -neck), grown(long["u"], -neck), (brow, low), "brick"),
        (grown(cross["s"], -neck), grown(cross["u"], -neck), (brow, low), "brick"),
    ]
    outline = [(long["s"], long["u"]), (cross["s"], cross["u"]), (core["s"], core["band"])]
    out += [(s, u, (low, top), "white") for s, u in outline]
    p = plan["parapet"]
    out += [(grown(s, -p), grown(u, -p), ends, None) for s, u in outline]
    out += [(grown(s, -p), grown(u, -p), (low + 0.1, z["roof"]), "membrane") for s, u in outline]
    # the level ceiling of the south porch
    back, z0 = plan["porch"]["back"], z["soffit"]
    ceiling = [
        (core["s"], (core["u"][0] + 0.05, back)),
        (grown(cross["s"], -0.35), (0.35, core["u"][0])),
    ]
    return [*out, *((s, u, (z0, z0 + 0.05), "white") for s, u in ceiling)]


def slit(side, a, z, v):
    """A tall narrow window: a deep reveal lined with bronze, a frame, its pane, a pale sill."""
    w, d, f, e = v["wide"] / 2, v["deep"], v["frame"], v["lining"]
    high, wide, out = v["sill"]
    return [
        side.box((a - wide, a + wide), (-out, d), (z[0] - high, z[0]), "sill"),
        side.box((a - w, a + w), (0, d + 0.1), z, "bronze"),
        side.box((a - w + e, a + w - e), (0, d), (z[0], z[1] - e), None),
        side.box((a - w + f, a + w - f), (d, d + 0.05), (z[0] + f, z[1] - f), None),
        side.box((a - w + f, a + w - f), (d + 0.05, d + 0.1), (z[0] + f, z[1] - f), "glass"),
    ]


def slits(plan):
    v, out = plan["slit"], []
    for which, side, mid in sides(plan):
        rows = [("upper", "long"), ("lower", "long_low")]
        if which in ("south", "north"):
            rows = [("upper", "cross")]
        for row, count in rows:
            for k in range(-v[count], v[count] + 1):
                out += slit(side, mid + k * plan["bay"], v[row], v)
    for end in (Side(plan["long"]["u"][0], 0), Side(plan["long"]["u"][1], 180)):
        for a in v["ends"]:  # one in each end of the third storey, beside the towers
            out += slit(end, a, v["upper"], v)
    return out


def ribbon(plan):
    """The dark band of glass over the porch, between two brick jambs."""
    v, out = plan["ribbon"], []
    d, z = plan["ledge"], (plan["z"]["spandrel"], plan["z"]["upper"][0])
    s0, s1 = plan["cross"]["s"]
    at, half, r = (s0 + v["jamb"], s1 - v["jamb"]), v["mullion"] / 2, v["rail"]
    for side, mid in (
        (side, mid) for which, side, mid in sides(plan) if which in ("south", "north")
    ):
        out += [
            side.box((s0, at[0]), (0, d), z, "brick"),
            side.box((at[1], s1), (0, d), z, "brick"),
        ]
        out.append(side.box(at, (d, d + 0.1), z, "glass"))
        t = v["transom"]
        for zz in ((z[0], z[0] + r), (z[1] - r, z[1]), (t - r / 2, t + r / 2)):
            out.append(side.box(at, (d - 0.06, d), zz, "maroon"))
        for k in range(-v["bars"], v["bars"] + 1):
            a = mid + k * plan["bay"] / 2
            out.append(side.box((a - half, a + half), (d - 0.08, d), z, "maroon"))
    return out


def strips(plan):
    """The bays between the cross and the corner towers: two bands of glass in the brick."""
    v, core, cross, out = plan["strip"], plan["core"], plan["cross"], []
    w, transom = v["bar"]
    for side in (Side(core["u"][0], 0), Side(core["u"][1], 180)):
        for at in ((core["s"][0], cross["s"][0]), (cross["s"][1], core["s"][1])):
            mid = sum(at) / 2
            for z in v["glass"]:
                out.append(side.box(at, (0.1, 0.2), z, "glass"))
                out.append(side.box(at, (0, 0.1), z, None))
                bars = [(z[0], z[0] + w), (z[1] - w, z[1])]
                if z[0] < transom < z[1]:
                    bars.append((transom - w / 2, transom + w / 2))
                out += [side.box(at, (0.04, 0.1), b, "maroon") for b in bars]
                out.append(side.box((mid - w / 2, mid + w / 2), (0.04, 0.1), z, "maroon"))
    return out


def piers(plan):
    """The brick piers in front of the ground floor on all four fronts."""
    v, out = plan["base"], []
    z = (plan["foot"], plan["z"]["soffit"])
    for _, side, mid in sides(plan):
        for x in (*v["piers"], *(-x for x in v["piers"])):
            at = (mid + x - v["wide"] / 2, mid + x + v["wide"] / 2)
            out.append(side.box(at, (v["pier"], v["pier"] + v["thick"]), z, "brick"))
    return out


def opening(side, at, z, d=0.12):
    """A plain window or glass door in a wall: a frame of dark bronze round one pane."""
    f = 0.06
    inner, tall = (at[0] + f, at[1] - f), (z[0] + f, z[1] - f)
    return [
        side.box(at, (0, d), z, None),
        side.box(at, (d, d + 0.08), z, "bronze"),
        side.box(inner, (d, d + 0.04), tall, None),
        side.box(inner, (d + 0.04, d + 0.08), tall, "glass"),
    ]


def porch(plan):
    """What stands at the back of the south porch: three windows and the red glass front."""
    v, f, mid, out = plan["porch"], plan["front"], plan["middle"][0], []
    side = Side(v["back"], 0)
    for light in v["lights"]:
        out += opening(side, light["s"], light["z"])
    b, (z0, z1), head = f["bar"], f["z"], f["head"]
    at = (mid - f["half"], mid + f["half"])
    out += [side.box(at, (0, 0.15), (z0, z1), None), side.box(at, (0.15, 0.25), (z0, z1), "glass")]
    out.append(side.box(at, (0.05, 0.15), (head, head + 2 * b), "red"))
    out.append(side.box(at, (0.07, 0.15), (z1 - b, z1), "bronze"))
    for x in (*f["bars"], *(-x for x in f["bars"])):
        a = (mid + x - b / 2, mid + x + b / 2)
        out.append(side.box(a, (0.07, 0.15), (head + 2 * b, z1 - b), "bronze"))
        out.append(side.box(a, (0.05, 0.15), (z0, head), "red"))
    for way in (-1, 1):  # the leaves of the two pairs of doors, and the low rail between them
        x0, x1 = f["door"]
        for a0, a1 in ((x0, (x0 + x1) / 2), ((x0 + x1) / 2, x1)):
            ends = sorted((mid + way * (a0 + b / 2), mid + way * (a1 - b / 2)))
            for a, z in (
                ((ends[0], ends[0] + 0.09), (z0, head)),
                ((ends[1] - 0.09, ends[1]), (z0, head)),
                (ends, (z0, z0 + 0.28)),
                (ends, (head - 0.12, head)),
            ):
                out.append(side.box(a, (0.09, 0.15), z, "red"))
    out.append(
        side.box((mid - f["door"][0], mid + f["door"][0]), (0.07, 0.15), (z0, z0 + 0.15), "red")
    )
    return out


def dock(plan):
    """The openings of the loading dock in the east front: a roller door and a glass door."""
    v = plan["dock"]
    side = Side(plan["long"]["s"][1] - plan["base"]["wall"], 90)
    out = [side.box(v["roller"], (0, 0.12), v["z"], None)]
    step = (v["z"][1] - v["z"][0]) / v["ribs"]
    for i in range(v["ribs"]):
        z = v["z"][0] + i * step
        out.append(side.box(v["roller"], (0.1, 0.2), (z, z + step), "roller"))
        out.append(side.box(v["roller"], (0.08, 0.1), (z + 0.02, z + step - 0.02), "roller"))
    return out + opening(side, v["door"], v["z"])


def boxes(plan):
    return [
        *masses(plan),
        *ribbon(plan),
        *strips(plan),
        *slits(plan),
        *piers(plan),
        *porch(plan),
        *dock(plan),
    ]


def within(box, zone):
    """The part of a box that lies in a zone, or None."""
    cut = [(max(a[0], b[0]), min(a[1], b[1])) for a, b in zip(box, zone, strict=False)]
    return None if any(b - a < 1e-6 for a, b in cut) else (*cut, box[3])


def zoned(made, zones):
    """The boxes as closed shells: the whole without its zones, then what lies in each zone."""
    spans = {k: (v["s"], v["u"], v["z"]) for k, v in zones.items()}
    out = {"": shell([*made, *((*z, None) for z in spans.values())])}
    for name, zone in spans.items():
        out[name] = shell([b for b in (within(b, zone) for b in made) if b])
    return out


def parts(plan):
    made = zoned(boxes(plan), plan["zones"])
    return [(label, list(faces.items()), []) for label, faces in made.items()]
