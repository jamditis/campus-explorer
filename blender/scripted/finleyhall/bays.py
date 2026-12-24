"""The window bays between Finley Hall's concrete piers: three lights of five rows over a brick
foot, on both long fronts, with the doors in the foot of the south front. Pure: boxes for
facade/carved.py."""

from facade.carved import Side

# what fills a light's row: {letter in the plan: (material key, whether it lies as deep as glass)}
FILL = {
    "g": ("glass", True),
    "p": ("spandrel", False),
    "v": ("spandrel", False),
    "l": ("white", False),
    "w": ("white", False),
    "b": ("board", False),
    "s": ("stained", False),
}


def places(v, k):
    """The ends of bay `k`; the last one of the north front stops at the end wall."""
    a, b = (c + v["pitch"] * k for c in v["bay"])
    return a, min(b, v.get("end", b))


def lights(v, bar, k):
    """The three lights of a bay as spans between its mullions, in rising s."""
    a, b = places(v, k)
    m, half = [a + c for c in v["lights"]], bar["mullion"] / 2
    stops = [a + bar["end"], m[0] - half, m[0] + half, m[1] - half, m[1] + half, b - bar["end"]]
    return list(zip(stops[::2], stops[1::2], strict=True))


def rows(v, bar):
    """The five panes of a light between the bars, from below."""
    z, half = v["z"], bar["rail"] / 2
    stops = [z["foot"] + bar["rail"]]
    for r in z["rails"]:
        stops += [r - half, r + half]
    stops.append(z["head"] - bar["rail"])
    return list(zip(stops[::2], stops[1::2], strict=True))


def bay(side, v, bar, k, kinds, foot, top, brick):
    """One bay from the foot of its wall to the soffit. `kinds` are its lights in rising s."""
    a, z, d = places(v, k), v["z"], v["d"]
    back = d["glass"] + 0.3
    out = [side.box(a, (-0.5, back), (foot, top), None)]
    out.append(side.box(a, (d["base"], back), (foot, z["sill"]), brick))
    out.append(side.box(a, (d["sill"], back), (z["sill"], z["foot"]), "concrete"))
    out.append(side.box(a, (d["frame"], back), (z["foot"], z["head"]), "frame"))
    out.append(side.box(a, (d["frame"] - 0.02, back), (z["head"], top), "pale"))
    held = lights(v, bar, k)
    for left, right in zip(held, held[1:], strict=False):
        span = left[1], right[0]
        out.append(side.box(span, (d["mullion"], back), (z["foot"], z["head"]), "frame"))
    for span, kind in zip(held, kinds, strict=True):
        for row, letter in zip(rows(v, bar), kind, strict=True):
            key, glazed = FILL[letter]
            deep = d["glass"] if glazed else d["panel"]
            out.append(side.box(span, (d["frame"], deep), row, None))
            out.append(side.box(span, (deep, back), row, key))
    return out


def north(plan):
    v, side, foot = plan["north"], Side(plan["high"]["u"][0], 0), plan["foot"]
    top, out = plan["high"]["slab"][0], []
    for k in range(v["bays"]):
        out += bay(side, v, plan["bar"], k, v["kinds"][k], foot, top, "rose")
    for k in range(v["bays"]):
        a = tuple(c + v["pitch"] * k for c in v["pier"])
        out.append(side.box(a, (v["d"]["pier"], 0.8), (foot, top), "concrete"))
    return out


def south(plan):
    v, side, foot = plan["south"], Side(plan["low"]["u"][1], 180), plan["foot"]
    top, out = plan["low"]["slab"][0], []
    for k in range(v["bays"]):
        out += bay(side, v, plan["bar"], k, v["kinds"][k][::-1], foot, top, "tile")
    for k in range(v["bays"] - 1):
        a = tuple(c + v["pitch"] * k for c in v["pier"])
        out.append(side.box(a, (v["d"]["pier"], 1.1), (foot, top), "concrete"))
    return [*out, *roll_up(side, plan["roll_up"]), *white(side, plan["white_door"]),
            *blue(side, plan["blue_door"])]  # fmt: skip


def framed(side, v, key):
    """A door's leaf in its frame, `d` behind the edge of the roof: (boxes, the leaf's span)."""
    a, (z0, z1), d, f = v["s"], v["z"], v["d"], v["frame"]
    leaf = (a[0] + f, a[1] - f), (z0, z1 - f)
    out = [side.box(a, (-0.5, d - 0.05), (z0, z1), None)]
    out.append(side.box(a, (d - 0.05, d + 0.3), (z0, z1), "dark" if key == "shutter" else "frame"))
    out += [side.box(leaf[0], (d - 0.05, d), leaf[1], None),
            side.box(leaf[0], (d, d + 0.3), leaf[1], key)]  # fmt: skip
    return out, leaf


def roll_up(side, v):
    """The tan roll-up door at the terrace, a rib to every slat."""
    out, (a, (z0, z1)) = framed(side, v, "shutter")
    n = round((z1 - z0) / v["pitch"])
    step = (z1 - z0) / n
    for k in range(n):
        z = z0 + k * step
        out.append(side.box(a, (v["d"], v["d"] + 0.014), (z, z + 0.4 * step), None))
    return out


def white(side, v):
    """The white door in sections, with a groove between them."""
    out, (a, (z0, z1)) = framed(side, v, "white")
    for k in range(1, v["panels"]):
        z = z0 + k * (z1 - z0) / v["panels"]
        out.append(side.box(a, (v["d"], v["d"] + 0.014), (z - 0.01, z + 0.01), None))
    return out


def blue(side, v):
    return framed(side, v, "blue_door")[0]
