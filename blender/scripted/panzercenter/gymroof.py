"""What lies on the gymnasium's white roof: the dark seams along it, the gutter behind each eave,
two raised wedges on the west slope, small vents and the platform with yellow rails behind the front
pavilion. Pure; `parts` as in front.py, the numbers are in gym.json."""

from facade import blocks
from facade.mass import extruded


def blades(line, a, z, b):
    """Slanted blades that fill an opening, as closed bars."""
    n = round((z[1] - z[0]) / b["pitch"])
    step, (d0, d1), out = (z[1] - z[0]) / n, b["d"], []
    for k in range(n):
        h = z[0] + k * step
        section = [(d0, h), (d1, h + step), (d1, h + step + b["thick"]), (d0, h + b["thick"])]
        left, right = ([(*line.at(x, d), v) for d, v in section] for x in a)
        out += [[left[i], right[i], right[i - 3], left[i - 3]] for i in range(4)]
        out += [left, right[::-1]]
    return [ring[::-1] for ring in out]


def trim(p, height):
    """(pieces, rods): strips along the slopes, each a thin bar on the sheet; `height` is the roof's
    face. A curb closes the gutter toward the eave."""
    r, t, out = p["roof"], p["trim"], {}
    s0, s1 = r["s"]
    for name in ("seams", "gutter", "curb"):
        q = t[name]
        half, up = q["wide"] / 2, q["high"]
        for u in q["u"]:
            low, high = u - half, u + half
            h0, h1 = height(p, low), height(p, high)
            section = [(low, h0 - 0.05), (high, h1 - 0.05), (high, h1 + up), (low, h0 + up)]
            sides, ends = extruded(section, (s0 + q["short"], s1 - q["short"]))
            out.setdefault(q["key"], []).extend([*sides, *ends])
    v = t["vents"]
    rods = [
        (key, radius, (s, u, height(p, u) + a), (s, u, height(p, u) + b))
        for s, u in v["at"]
        for key, radius, a, b in v["pipe"]
    ]
    return [*out.items()], rods


def wedges(p):
    """The raised wedges: level with the ridge, white at both ends, with a dark red face that
    leans out in the west."""
    w, out = p["wedges"], {"membrane": [], "fascia": []}
    for s in w["s"]:
        sides, ends = extruded(w["section"], s)
        for k, face in enumerate(sides):
            out["fascia" if k in w["red"] else "membrane"].append(face)
        out["membrane"] += ends
    return [*out.items()]


def platform(p):
    """(pieces, rods): two gratings on short legs with their rails."""
    q, plates, rods = p["platform"], [], []
    for g in q["gratings"]:
        (s0, s1), (u0, u1), (z0, z1) = g["s"], g["u"], g["z"]
        plates += blocks.box(g["s"], g["u"], g["z"])
        legs = [(s, u) for s in (s0 + 0.08, s1 - 0.08) for u in (u0 + 0.08, u1 - 0.08)]
        rods += [("iron", 0.03, (*at, g["foot"]), (*at, (z0 + z1) / 2)) for at in legs]
    for a, b, foot in q["rails"]:
        rods += [("rail", 0.022, (*at, foot), (*at, foot + q["high"])) for at in (a, b)]
        rods += [("rail", 0.02, (*a, foot + h), (*b, foot + h)) for h in (q["high"] / 2, q["high"])]
    return [("grating", plates)], rods
