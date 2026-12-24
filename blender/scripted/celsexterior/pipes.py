"""The square downpipes: a box on the eave, a slanting piece back to the wall, a jog out round the
cornice, a hopper head under it, and small jogs over the string course and the base. Pure."""

from facade import lowroof, masonry


def pipe(body, v, n):
    """One pipe at a place on a front, down to `foot`; without a `cornice` it runs straight past the
    attic, `string` and `base` say which courses it steps over, and with a `shoe` it goes on over
    the skirting and ends in a bend."""
    line = body.line(v["front"])
    (a, _), near = body.a(v["front"], v["at"], v["at"]), n["near"]
    eave, (half, low, high) = n["eave"][v["front"]], n["box"]
    way = [(eave, low + 0.02), (near, n["back"])]
    if v.get("cornice", True):
        far, (z0, z1, z2) = n["far"], n["cornice"]
        way += [(near, z2), (far, z1), (far, z1 - 0.45), (near, z0)]
    for name in ("string", "base"):
        if v.get(name, True):
            out, z0, z1 = n[name]
            way += [(near, z1), (out, z1 - 0.07), (out, z0 + 0.07), (near, z0)]
    way = [p for p in way if p[1] > v["foot"] + 0.1]
    way.append((way[-1][0], v["foot"]))
    if v.get("shoe"):
        way += [tuple(p) for p in n["shoe"]]
    x, y = line.into
    points = [(*line.at(a, -o), z) for o, z in way]
    # the first piece slants, so its section is given across the wall
    faces = lowroof.square_pipe(points, n["wide"], (y, -x))
    box = (-eave - half, -eave + half), (low, high)
    faces += masonry.block(line, (a - half, a + half), *box)
    if v.get("cornice", True):
        faces += hopper(line, a, n)
    return faces


def hopper(line, a, n):
    """The head: a flange over a piece that narrows to the pipe."""
    z0, z1, z2 = n["hopper"]
    w, slim, near = n["flange"], n["wide"] / 2 + 0.012, n["near"]
    faces = masonry.block(line, (a - w, a + w), (-near - w, -near + min(w, near + 0.02)), (z1, z2))
    top = [
        (-w + 0.03, -near - w + 0.03),
        (w - 0.03, -near - w + 0.03),
        (w - 0.03, 0.01),
        (-w + 0.03, 0.01),
    ]
    low = [(-slim, -near - slim), (slim, -near - slim), (slim, -near + slim), (-slim, -near + slim)]
    up, down = (
        [(*line.at(a + x, d), z) for x, d in ring] for ring, z in ((top, z1 + 0.01), (low, z0))
    )
    return [*faces, *lowroof.tube([down[::-1], up[::-1]])]


def parts(plan, body):
    faces = [f for v in plan["pipes"]["at"] for f in pipe(body, v, plan["pipes"])]
    return [("_downpipes", [("frame", faces)], [])]
