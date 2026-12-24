"""The tower's strips of windows: aluminium mullions from the foot to the eave with a double-hung
window and a red panel in every light and storey. Pure: boxes for facade/carved.py, where a later
box takes the place of an earlier one. `side` is a wall (carved.Side) and `d` counts into it. A
strip is a solid of its own that runs `LAP` into the brick round it.

A letter in `kinds` says what a window looks like: `.` dark glass, `b` a blind before its upper
half, `f` a blind all the way down, `v` a blind and, under the lower sash, a
panel with three exhaust vents, `c` a cooler in the lower half. A capital stands for a newer
window with a white frame.
"""

from facade import blocks

LAP = 0.05  # m


def centres(v):
    """The middles of the mullions, the outer two included."""
    n, step = v["lights"], v["module"]
    first = v.get("first", sum(v["wall"]) / 2 - n * step / 2)
    return [first + k * step for k in range(n + 1)]


def lights(v):
    """The clear widths between the mullions."""
    at, half = centres(v), v["mullion"] / 2
    return [(a + half, b - half) for a, b in zip(at, at[1:], strict=False)]


def storeys(v, rows):
    """[(window span, panel span or None), ...] from above, for every storey of the strip."""
    heads, out = [rows["soffit"], *(z - rows["head"] for z in rows["panels"])], []
    for head, low in zip(heads, [*rows["panels"], None], strict=True):
        if low is not None:
            up = low + rows["panel"]
            out.append(((up + rows["rail"], head), (low, up)))
        elif v.get("last_panel"):
            up = v["last_panel"]
            out.append(((up + rows["rail"], head), (v["foot"] + rows["rail"], up)))
        else:
            out.append(((v["foot"] + rows["rail"], head), None))
    return out


def span(v, rows):
    """The storeys a part of a strip has, and its two ends."""
    first, last = v.get("part", [0, len(rows["panels"]) + 1])
    top = rows["panels"][first - 1] if first else rows["soffit"]
    foot = rows["panels"][last - 1] if last <= len(rows["panels"]) else v["foot"]
    return first, last, foot, top


def window(side, a, z, d, kind):
    """One light's window: a frame, an upper sash and, further in, a lower one."""
    e, s, back = d["edge"], d["stile"], d["core"]
    (z0, z1), meet = z, z[1] - d["upper"] * (z[1] - z[0])
    frame, kind = ("white_frame" if kind.isupper() else "frame"), kind.lower()
    out = [side.box(a, (d["window"], back), z, frame)] if frame != "frame" else []
    x, half = (a[0] + e, a[1] - e), d["meeting"] / 2
    up, low = (meet + half, z1 - e), (z0 + e, meet - half)
    out.append(side.box(x, (d["window"], d["pane"]), up, None))
    out.append(
        side.box(
            x,
            (d["pane"], back),
            up,
            {"b": "blind", "f": "blind", "v": "blind", "g": "band"}.get(kind, "glass"),
        )
    )
    if kind == "v":
        out += vents(side, x, low[0], d)
        low = (low[0] + 0.28, low[1])
    out.append(side.box(x, (d["window"], d["sash"]), low, None))
    x, low = (x[0] + s, x[1] - s), (low[0] + s, low[1])
    out.append(side.box(x, (d["sash"], d["sash"] + 0.025), low, None))
    out.append(side.box(x, (d["sash"] + 0.025, back), low, "blind" if kind == "f" else "glass"))
    return out + (cooler(side, x, z0 + e, d) if kind == "c" else [])


def vents(side, x, foot, d):
    """A panel with three small exhaust vents side by side."""
    step, face = (x[1] - x[0]) / 3, d["window"]
    out = [side.box(x, (face, d["core"]), (foot, foot + 0.28), "white_frame")]
    for k in range(3):
        a = x[0] + (k + 0.2) * step, x[0] + (k + 0.8) * step
        out.append(side.box(a, (face - 0.04, face), (foot + 0.05, foot + 0.23), "white_frame"))
        low = a[0] + 0.025, a[1] - 0.025
        out.append(side.box(low, (face - 0.04, face - 0.02), (foot + 0.07, foot + 0.19), "dark"))
    return out


def cooler(side, x, foot, d):
    """A window cooler: a white case that stands out before the lower sash."""
    face, z = d["window"] - d["cooler"], (foot, foot + 0.4)
    out = [side.box((x[0] + 0.06, x[1] - 0.06), (face, d["core"]), z, "white")]
    for k in range(4):
        h = foot + 0.07 + 0.075 * k
        a = x[0] + 0.12, x[1] - 0.12
        out.append(side.box(a, (face, face + 0.02), (h, h + 0.035), "dark"))
    return out


def niche(v, rows, d):
    """The hole that a strip fills in the brick: (span along the wall, depth, heights)."""
    _, _, foot, top = span(v, rows)
    foot -= v.get("rail", 0)
    return tuple(v["wall"]), (0.0, d["back"]), (foot, top + (0.2 if top == rows["soffit"] else 0))


def base(v, d):
    """The wall under a strip stands back too: (span along the wall, depth, heights) of that."""
    return tuple(v["base"]), (0.0, d["base"]), (v["foot"] - d["under"], v["foot"])


def strip(side, v, rows, d):
    """A strip, or some storeys of it: `v` has its span `wall` between the brick edges, its
    `lights`, its `foot` and the `kinds` of its windows, one word for each storey from above."""
    first, last, foot, top = span(v, rows)
    a, half, core = v["wall"], v["mullion"] / 2, d["core"]
    under = v.get("rail", 0)  # a rail of its own under a strip that ends with a panel
    low = foot - under - (LAP if last > len(rows["panels"]) or under else 0)
    high = top + (LAP if top == rows["soffit"] else 0)
    deep = d["window"], d["back"] + LAP
    out = [side.box((a[0] - LAP, a[1] + LAP), deep, (low, high), "frame")]
    spans = lights(v)
    for (z, panel), word in zip(storeys(v, rows)[first:last], v["kinds"], strict=True):
        for x, kind in zip(spans, word, strict=True):
            out += window(side, x, z, d, kind)
            if panel:
                out.append(side.box(x, (d["window"], d["panel"]), panel, None))
                out.append(side.box(x, (d["panel"], core), panel, "panel"))
        if panel:  # the sill rail stands out over the panel
            rail = panel[1], panel[1] + rows["rail"]
            out.append(side.box((spans[0][0], spans[-1][1]), (d["sill"], core), rail, "frame"))
    for c in centres(v):
        b = max(c - half, a[0]), min(c + half, a[1])
        out.append(side.box(b, (d["mullion"], core), (foot, high), "frame"))
    if under:
        out.append(side.box(a, (d["sill"], core), (foot - under, foot), "frame"))
    if last > len(rows["panels"]):
        rail = foot, foot + rows["rail"]
        out.append(side.box(a, (d["sill"], core), rail, "frame"))
    return out


def stair(side, v, rows, d):
    """The stair's glass at the north end: wide lights, a rail in every storey, over it a small
    window in the middle light, and behind the glass the storey's floor and the stair's handrail."""
    a, foot, top, core = v["wall"], v["foot"], rows["soffit"], d["core"]
    half, stops, m = v["mullion"] / 2, v["mullions"], v["face"]
    glass, z = m + v["glass"], (foot, top + LAP)
    out = [side.box((a[0] - LAP, a[1] + LAP), (m + 0.02, d["back"] + LAP), z, "frame")]
    clear = [(p + half, q - half) for p, q in zip(stops, stops[1:], strict=False)]
    for x in clear:
        out.append(side.box(x, (m + 0.02, glass), z, None))
        out.append(side.box(x, (glass, core), (foot, top), "glass"))
        for r in v["rails"]:
            floor = r - v["slab"][1], r - v["slab"][0]
            out.append(side.box(x, (glass, core), floor, "silver"))
            hand = r - v["handrail"] - 0.02, r - v["handrail"] + 0.02
            out.append(side.box(x, (glass, core), hand, "silver"))
    for r in v["rails"]:
        out.append(
            side.box((stops[0], stops[-1]), (m + 0.01, core), (r - 0.045, r + 0.045), "frame")
        )
        vent = r + v["vent"] - 0.03, r + v["vent"] + 0.03
        out.append(side.box(clear[1], (m + 0.02, core), vent, "frame"))
    for c in stops:
        b = max(c - half, a[0]), min(c + half, a[1])
        out.append(side.box(b, (m, core), z, "frame"))
    return out


def awnings(v):
    """The stair's small windows that stand open, hung at their heads: {material key: faces}. For
    the west front, where s runs along the wall and u into it."""
    out, half, (_, a, b, _) = {}, v["mullion"] / 2, v["mullions"]
    s0, s1, w = a + half + 0.01, b - half - 0.01, 0.045
    for r in v["open"]:
        z0, z1 = r + 0.05, r + v["vent"] - 0.035
        for s, z, u, key in (
            ((s0, s0 + w), (z0, z1), (0.0, 0.04), "frame"),
            ((s1 - w, s1), (z0, z1), (0.0, 0.04), "frame"),
            ((s0 + w, s1 - w), (z0, z0 + w), (0.0, 0.04), "frame"),
            ((s0 + w, s1 - w), (z1 - w, z1), (0.0, 0.04), "frame"),
            ((s0 + w, s1 - w), (z0 + w, z1 - w), (0.015, 0.025), "glass"),
        ):
            for face in blocks.box(s, u, z):
                lean = [(p, v["face"] - 0.03 + q - 0.4 * (z1 - h), h) for p, q, h in face]
                out.setdefault(key, []).append(lean)
    return out
