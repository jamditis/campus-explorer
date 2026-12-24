"""The two halls: stucco boxes on a tan base under hipped tile roofs, with framed windows over
round-headed ones, a string between them, and to the north a lower bay over which the main slope
runs on. Pure; both plans have the frame's middle in the middle of the ridge, u along it."""

from facade import blocks, cuteave, relief
from facade.lowroof import square_pipe
from facade.masonry import block, frame, prism
from facade.outline import Outline, course
from facade.relief import Patch

from . import arches, cover

SIDES = {"south": 0, "east": 1, "north": 2, "west": 3}


def parts(plan):
    guessed = [("_windows_UNVERIFIED", _guessed(plan), [])] if "guessed" in plan else []
    return [
        *guessed,
        ("_walls", _walls(plan), []),
        ("_north_bay", _bay(plan), []),
        ("_roof", _roof(plan), []),
        ("_brackets", [("frame", _brackets(plan))], []),
        ("_downpipes", [("frame", _pipes(plan))], []),
    ]


def ring(plan, e=0.0):
    a, b = (h + e for h in plan["half"])
    return [(-a, -b), (a, -b), (a, b), (-a, b)]


def _bay_ring(plan, e=0.0):
    n = plan["bay"]
    s0, s1 = n["s"][0] - e, n["s"][1] + e
    u0, u1 = plan["half"][1] - 0.3, n["u"] + e
    return [(s0, u0), (s1, u0), (s1, u1), (s0, u1)]


def _walls(plan):
    body = Outline(ring(plan), (plan["walls_from"], plan["top"]), SIDES)
    w, gaps = plan["windows"], []
    for side, places, back in w["at"]:
        for at in places:
            (m,) = body.a(side, at)
            body.patches.setdefault(side, []).extend(_window(m, w, back))
            gaps.append((SIDES[side], m - w["surround"][0][0], m + w["surround"][0][0]))
    for side, spans in w.get("small", ()):
        for span in spans:
            a0, a1 = body.a(side, *span)
            body.patches.setdefault(side, []).extend(_small(a0, a1, w))
            gaps.append((SIDES[side], a0 - 0.3, a1 + 0.3))
    if "guessed" in plan:
        n, h = plan["guessed"], w["surround"][0][0]
        middles = [body.a(n["side"], at)[0] for at in n["at"]]
        gaps += [(SIDES[n["side"]], m - h + 0.02, m + h - 0.02) for m in middles]
    for side, places, back in plan["arches"]["at"]:
        for at in places:
            (m,) = body.a(side, at)
            body.inlay(side, *arches.window(m, plan["arches"], back), 0.03)
    _joints(plan, body)
    out, (z0, z1) = plan["string"]["out"], plan["string"]["z"]
    string = course(ring(plan), [(-0.03, z0), (out, z0), (out, z1), (-0.03, z1)], gaps)
    return cover.merged(
        body.faces("wall", "wall", 0),
        {"trim": string},
        _base(plan).faces("base", "base", 0),
        _boxes(plan),
    )


def _joints(plan, body):
    """The grooves between the panels of the stucco: upright ones that stop at the string, and on
    the sides that show it a level one between the two rows of windows."""
    n, h, deep = plan["joints"], 0.009, 0.016
    z0, z1 = plan["string"]["z"]
    for side, places in n["upright"].items():
        todo = body.patches.setdefault(side, [])
        for at in places:
            (m,) = body.a(side, at)
            for z in ((plan["base"]["top"] + 0.1, z0 - 0.05), (z1 + 0.05, plan["top"] - 0.2)):
                todo.append(Patch(m - h, m + h, *z, deep, "wall"))
    for side in n["level"]["sides"]:
        long, z = blocks.side(body.ring, SIDES[side])[1], n["level"]["z"]
        body.patches[side].append(Patch(0.02, long - 0.02, z - h, z + h, deep, "wall"))


def _base(plan):
    """The tan base with the louvre in it: blades that stand by turns in front and behind."""
    b, n = plan["base"], plan.get("louvre")
    base = Outline(ring(plan, b["out"]), (plan["foot"], b["top"]), SIDES)
    if n:
        a0, a1 = base.a(n["side"], *n["s"])
        (z0, z1), long = n["z"], (a1 - a0) / n["panels"]
        todo = base.patches.setdefault(n["side"], [])
        todo.append(Patch(a0, a1, z0, z1, n["back"], "louvre"))
        rows = round((z1 - z0) / n["pitch"])
        for k in range(n["panels"]):
            x = a0 + k * long + n["post"], a0 + (k + 1) * long - n["post"]
            for i in range(rows):
                h = z0 + (z1 - z0) * (i + 0.55) / rows, z0 + (z1 - z0) * (i + 0.95) / rows
                todo.append(Patch(*x, *h, n["back"] + n["deep"], "louvre"))
    return base


def _boxes(plan):
    """Lamps and cabinets on the base."""
    out, e = {}, plan["base"]["out"]
    for side, at, wide, z, deep, what in plan.get("wall_boxes", ()):
        line = blocks.side(ring(plan), SIDES[side])[0]
        a = line.reach((at, plan["half"][1]))[0]
        faces = block(line, (a - wide / 2, a + wide / 2), (-e - deep, -e + 0.02), z)
        out.setdefault(what, []).extend(faces)
    return out


def _vent(plan):
    """The pipe on the roof beside the ridge's end, with a flange at its foot and a cap."""
    n, r = plan.get("vent"), plan["roof"]
    if not n:
        return {}
    s, u = n["at"]
    z = r["crest"] - r["eave"]["fall"] * max(abs(s), abs(u) - r["ridge"])
    (f, up), (c, top), p = n["flange"], n["cap"], n["radius"]
    rows = [(p, -0.3), (p, up - 0.05), (f, up - 0.05), (f, up), (p, up), (p, top - 0.1)]
    rows += [(c, top - 0.1), (c, top)]
    skin, ends = blocks.turned((s, u), [(w, z + h) for w, h in rows], 12)
    return {"machine": [*skin, *ends]}


def _bars(spans, w, stops, back):
    """The panes of a window as patches: between the `spans` across and the pairs of `stops` up."""
    deep = back + w["deep"]
    return [Patch(*a, z0, z1, deep, "glass") for a in spans for z0, z1 in stops]


def _halves(m, inner, w):
    """The spans of the panes about `m`: two on each side of the broad post."""
    p, h = w["post"] / 2, w["bar"] / 2
    mid = (p + inner) / 2
    return [(m + a, m + b) for a, b in
            ((-inner, -mid - h), (-mid + h, -p), (p, mid - h), (mid + h, inner))]  # fmt: skip


def _rows(z0, z1, rails):
    """The heights of the panes between rails (middle, width) that lie between z0 and z1."""
    cuts = [z0, *(v for z, t in sorted(rails) for v in (z - t / 2, z + t / 2)), z1]
    return list(zip(cuts[::2], cuts[1::2], strict=True))


def _window(m, w, back):
    """A framed window `back` behind the wall, in a trim that steps out twice."""
    out = [Patch(m - h, m + h, z0, z1, d, "trim") for h, z0, z1, d in w["surround"]]
    (z0, z1), r, e = w["z"], w["half"], w["rim"]
    if back > 0.5:  # a deep opening's sides are stucco, as the wall
        out.append(Patch(m - r, m + r, z0, z1, 0.02, "wall"))
        r, e, z0, z1 = r - 0.012, e - 0.012, z0 + 0.012, z1 - 0.012
    out.append(Patch(m - r, m + r, z0, z1, back, "frame"))
    return out + _bars(_halves(m, r - e, w), w, _rows(z0 + e, z1 - e, w["rails"]), back)


def _guessed(plan):
    """Windows that stand on the wall as solids of their own, frame and pane before its face."""
    n, w, out = plan["guessed"], plan["windows"], {}
    wall = Outline(ring(plan), (plan["walls_from"], plan["top"]), SIDES)
    (h, z0, z1, _), r, (y0, y1), e = w["surround"][0], w["half"], w["z"], w["rim"]
    for at in n["at"]:
        (m,) = wall.a(n["side"], at)
        line = wall.line(n["side"])
        plate = [
            line.at(m + a, d) for a, d in ((-h, -n["out"]), (h, -n["out"]), (h, 0.1), (-h, 0.1))
        ]
        front, long = blocks.side(plate, 0)
        w_ = {**w, "deep": n["deep"]}
        todo = [Patch(long / 2 - r, long / 2 + r, y0, y1, n["back"], "frame")]
        rows = _rows(y0 + e, y1 - e, w["rails"])
        todo += _bars(_halves(long / 2, r - e, w), w_, rows, n["back"])
        skin = relief.skin(front, (0.0, long), (z0, z1), todo, face="trim")
        made = blocks.shell(plate, z0, z1, {0: skin})
        for key, faces in made.items():
            out.setdefault({"wall": "trim", "dark": "trim"}.get(key, key), []).extend(faces)
    return list(out.items())


def _small(a0, a1, w):
    """A window without the broad post."""
    (z0, z1), e, h, mid = w["z"], w["rim"], w["bar"] / 2, (a0 + a1) / 2
    out = [Patch(a0 - 0.3, a1 + 0.3, z0 - 0.3, z1 + 0.3, -0.04, "trim")]
    out.append(Patch(a0, a1, z0, z1, 0.12, "frame"))
    spans = [(a0 + e, mid - h), (mid + h, a1 - e)]
    return out + _bars(spans, w, _rows(z0 + e, z1 - e, w["rails"]), 0.12)


def _bay(plan):
    n = plan["bay"]
    fall, top = plan["roof"]["eave"]["fall"], n["top"]
    u0, u1 = plan["half"][1] - 0.3, n["u"]
    over = (u1 - u0) * fall
    wedge = [
        [(s, u0, top), (s, u1, top), (s, u0, top + over)][::way]
        for s, way in ((n["s"][0], -1), (n["s"][1], 1))
    ]
    low, high = wedge[0][::-1], list(wedge[1])
    wedge += [[low[i], low[(i + 1) % 3], high[(i + 1) % 3], high[i]] for i in range(3)]
    make = _columns if n["kind"] == "columns" else _groups
    return cover.merged({"wall": wedge}, *make(plan, n))


def _groups(plan, n):
    """Tall groups of windows in the bay's stucco, on the base that runs round it."""
    body = Outline(_bay_ring(plan), (plan["walls_from"], n["top"]), {"bay": 2})
    todo, gaps = body.patches.setdefault("bay", []), []
    for span in n["columns"]:
        a0, a1 = body.a("bay", *span)
        (z0, z1), e = n["glass"], n["rim"]
        todo.append(Patch(a0, a1, z0, z1, n["back"], "frame"))
        rails = [(z, n["bar"]) for z in n["rails"]]
        rails += [((a + b) / 2, b - a) for a, b in n["bands"]]
        spans = _halves((a0 + a1) / 2, (a1 - a0) / 2 - e, n)
        todo += _bars(spans, n, _rows(z0 + e, z1 - e, rails), n["back"])
        gaps.append((2, a0, a1))
    out, (z0, z1) = plan["string"]["out"], plan["string"]["z"]
    line = body.line("bay")
    left, right = sorted(g[1:] for g in gaps)
    string = block(line, (left[1] + 0.02, right[0] - 0.02), (-out, 0.03), (z0, z1))
    base = blocks.shell(_bay_ring(plan, plan["base"]["out"]), plan["foot"], plan["base"]["top"])
    return body.faces("wall", "wall", 0), {
        "trim": string,
        "base": [*base["wall"], *base["dark"]],
    }


def _columns(plan, n):
    """Columns of glass from the court to the eave between piers, stucco over the base: a core with
    the piers, the sill and the head before it, and the frames between them."""
    out = {"wall": [], "base": [], "frame": [], "glass": []}
    line = blocks.side(_bay_ring(plan), 2)[0]
    s0, s1 = n["s"]
    foot, joint, e = plan["foot"], plan["base"]["top"], plan["base"]["out"]
    (g0, g1), back = n["glass"], n["back"]
    ring_ = _bay_ring(plan)
    core = [(s, min(u, n["u"] - back - n["frame"] - 0.02)) for s, u in ring_]
    core = [(s + (0.05 if s == s0 else -0.05), u) for s, u in core]
    out["wall"] += prism(core, foot + 0.05, n["top"] - 0.05)

    def a(*places):
        return tuple(sorted(s1 - s for s in places))

    cuts = [s0, *(s for c in n["columns"] for s in c), s1]
    depth = (0.0, back + n["frame"] + 0.1)
    for s, t in zip(cuts[::2], cuts[1::2], strict=True):
        x0, x1 = a(s, t)
        ends = (e if x0 == 0 else 0.0), (e if t == s0 or s == s0 else 0.0)
        far = depth[1] if s0 < s < s1 and s0 < t < s1 else n["u"] - ring_[0][1]
        out["wall"] += block(line, (x0, x1), (0.0, far), (joint, n["top"]))
        base = (x0 - ends[0], x1 + ends[1])
        out["base"] += block(line, base, (-e, far), (foot, joint))
    for s, t in n["columns"]:
        x0, x1 = a(s, t)
        out["wall"] += block(line, (x0 - 0.02, x1 + 0.02), (0.003, depth[1]), (g1, n["top"] - 0.02))
        out["base"] += block(line, (x0 - 0.02, x1 + 0.02), (0.003 - e, depth[1]), (foot + 0.02, g0))
        d = (back, back + n["frame"])
        h, m = n["bar"] / 2, (x0 + x1) / 2
        out["glass"] += block(
            line, (x0 - 0.01, x1 + 0.01), (d[0] + 0.035, d[1] + 0.05), (g0 - 0.01, g1 + 0.01)
        )
        inner, p = (x1 - x0) / 2 - n["rim"], n["post"] / 2
        thin = [m - (p + inner) / 2, m + (p + inner) / 2]
        for bar in frame(line, (x0, x1, g0, g1), d, n["rim"]):
            out["frame"] += bar
        out["frame"] += block(
            line, (m - p, m + p), (d[0] - 0.02, d[1] - 0.01), (g0 + 0.01, g1 - 0.01)
        )
        for x in thin:
            out["frame"] += block(
                line, (x - h, x + h), (d[0] + 0.012, d[1]), (g0 + 0.02, g1 - 0.02)
            )
        for z in n["rails"]:
            out["frame"] += block(
                line, (x0 + 0.02, x1 - 0.02), (d[0] + 0.018, d[1]), (z - h, z + h)
            )
        for z0, z1 in n["bands"]:
            out["frame"] += block(
                line, (x0 + 0.03, x1 - 0.03), (d[0] - 0.035, d[1] - 0.02), (z0, z1)
            )
    return [out]


def _roof(plan):
    """The four slopes, the north one with the strip that runs on over the bay."""
    r, n = plan["roof"], plan["bay"]
    e, t, k = r["eave"], r["tiles"], r["ridge"]
    fall, h = e["fall"], r["half"]
    z, end = r["crest"] - fall * h, k + h
    low = r["crest"] - fall * (n["edge"] - k)
    v0, v1 = n["verge"]
    south, north = (0.0, -k, r["crest"]), (0.0, k, r["crest"])
    sw, se, ne, nw = ((s, u, z) for s, u in ((-h, -end), (h, -end), (h, end), (-h, end)))
    bay = [(v1, end, z), (v1, n["edge"], low), (v0, n["edge"], low), (v0, end, z)]
    tops = [[sw, se, south], [se, ne, north, south], [ne, *bay, nw, north], [nw, sw, south, north]]
    eave = cuteave.along([(v0 + 0.05, end), nw[:2], sw[:2], se[:2], ne[:2], (v1 - 0.05, end)], z, e)
    deep = {**e, "inner": n["edge"] - end + 1.6, "foot": [e["foot"][0], e["foot"][1] + 0.02]}
    lower = cuteave.along([(v1 - 0.02, n["edge"]), (v0 + 0.02, n["edge"])], low, deep)
    both = (True, True)
    edges = [
        (sw, se, both),
        (se, ne, both),
        (ne, bay[0], (True, False)),
        (bay[3], nw, (False, True)),
    ]
    edges += [(nw, sw, both), (bay[1], bay[2], (False, False))]
    lines = [(sw, south), (se, south), (ne, north), (nw, north), (south, north)]
    lines += [(tuple(bay[1]), tuple(bay[0])), (tuple(bay[2]), tuple(bay[3]))]
    return cover.merged(
        cover.laid(tops, r["thick"]), eave, lower, _vent(plan), _snow_guards(plan),
        cover.eave_tiles(edges, fall, t), cover.caps(lines, t),
    )  # fmt: skip


def _snow_guards(plan):
    """The row of small plates on the east slope that holds the snow over the sheds."""
    n, r = plan.get("snow_guards"), plan["roof"]
    if not n:
        return {}
    z = r["crest"] - r["eave"]["fall"] * n["s"]
    (u0, u1), (wide, high), faces = n["u"], n["size"], []
    for i in range(n["count"]):
        u = u0 + (u1 - u0) * i / (n["count"] - 1)
        faces += blocks.box(
            (n["s"] - 0.015, n["s"] + 0.015), (u - wide / 2, u + wide / 2), (z - 0.05, z + high)
        )
    return {"machine": faces}


def _brackets(plan):
    r, n, b = plan["roof"], plan["bay"], plan["roof"]["brackets"]
    e, fall, out = r["eave"], r["eave"]["fall"], []
    z = r["crest"] - fall * r["half"]
    for side, runs in b["at"].items():
        if side == "bay":
            continue
        line, _ = blocks.side(ring(plan), SIDES[side])
        ways = {"west": 0, "east": 0, "south": 1, "north": 1}
        far = (r["half"], r["half"] + r["ridge"])[ways[side]] - plan["half"][ways[side]]
        places = _along(line, runs)
        if side == "north":  # the bay stands in their way
            v0, v1 = (plan["half"][0] - v for v in reversed(n["verge"]))
            places = [a for a in places if not v0 - 0.2 < a < v1 + 0.2]
        out += cuteave.brackets(line, places, far, z, e, b)
    line, _ = blocks.side(_bay_ring(plan), 2)
    low = r["crest"] - fall * (n["edge"] - r["ridge"])
    places = _along(line, b["at"]["bay"])
    return out + cuteave.brackets(line, places, n["edge"] - n["u"], low, e, b)


def _along(line, runs):
    """Distances along a wall of rows of brackets, each told by its first and last place in the
    hall's frame and their number."""
    k = max((0, 1), key=lambda i: abs(line.w[i]))
    return [
        ((p + (q - p) * i / max(1, n - 1)) - line.start[k]) * line.w[k]
        for p, q, n in runs
        for i in range(n)
    ]


def _pipes(plan):
    """Square downpipes from the soffit to the ground, on straps."""
    n, out = plan["pipes"], []
    for side, at, foot in n["at"]:
        line = blocks.side(_bay_ring(plan), 2)[0] if side == "bay" else None
        line = line or blocks.side(ring(plan), SIDES[side])[0]
        along = 0 if side in ("south", "north", "bay") else 1
        a = (at - line.start[along]) * line.w[along]
        top = plan["bay"]["top"] if side == "bay" else plan["top"] - 0.1
        d = -n["off"] - n["wide"] / 2
        s, u = line.at(a, d)
        out += square_pipe([(s, u, foot), (s, u, top + 0.05)], n["wide"], line.w)
        z = top - 0.6
        while z > foot + 0.5:
            wide = n["wide"] / 2 + 0.03
            out += block(
                line, (a - wide, a + wide), (d - n["wide"] / 2 - 0.018, 0.02), (z, z + 0.05)
            )
            z -= 3.0
    return out
