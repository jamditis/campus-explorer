"""The roof of Sam's Place: slopes of round clay tiles that end at a crest under a dark red cap, the
flat gravel roof behind them, the higher parapet at the south-east, the gutter with its pipes, the
small snow guards and the snow rails, the units and vents. Pure; s runs north and u west."""

from facade import blocks, lowroof, tiled
from machugaheights import rooftop


def parts(plan):
    e, c = plan["eave"], plan["crest"]
    eave = [(*p, e["z"]) for p in e["line"]]
    crest = [(*p, c["z"]) for p in c["line"]]
    slopes = tiled.roof(eave, crest, plan["tiles"], e["hips"], e["thick"], e["bare"])
    trim = [
        (what, blocks.strip([tuple(p) for p in plan[path]["line"]], [tuple(p) for p in profile]))
        for path, what, profile in plan["trim"]
    ]
    flat = [
        ("gravel", rooftop.closed([tuple(p) for p in plan["flat"]["ring"]], *plan["flat"]["z"]))
    ]
    flat += [(b["what"], blocks.box(b["s"], b["u"], b["z"])) for b in plan["boxes"]]
    return [
        ("_tiled_roof", slopes, []),
        ("_roof_edges", trim, []),
        ("_flat_roof", flat, []),
        ("_downpipes", _pipes(plan), []),
        ("_snow_guards", _guards(plan), []),
        *((label, made, rods) for label, made, rods in rooftop.parts(plan["plant"])),
    ]


def _pipes(plan):
    """Square pipes from the gutter over to the wall and down it, with their straps."""
    n, skin = plan["pipes"], []
    w = n["wide"] / 2
    for p in n["at"]:
        (s, u), (x, y) = p["wall"], p["out"]  # the pipe's place at the wall, the way out from it
        z0, z1, z2 = p["foot"], n["bend"], n["top"]
        far = (s + n["over"] * x, u + n["over"] * y)
        run = [(*far, z2 + 0.02), (*far, z2 - 0.12), (s, u, z1), (s, u, z0)]
        skin += lowroof.square_pipe(run, 2 * w, (y, -x))
        for z in p["straps"]:
            reach = 1.6 * w
            box = [sorted((v - reach, v + reach)) for v in (s, u)]
            skin += blocks.box(*box, (z, z + 0.05))
    return [("rail", skin)]


def _on_slope(plan, s, u):
    """The height of the west, north or south slope over a place: the lowest of the three."""
    e, c = plan["eave"], plan["crest"]
    n, w, low = plan["guards"]["edges"]
    fall = (c["z"] - e["z"]) / plan["guards"]["run"]
    return e["z"] + fall * min(n - s, w - u, s - low)


def _guards(plan):
    n, out = plan["guards"], []
    h, w = n["high"], n["wide"] / 2
    for axis, fixed, (a, b), first in n["rows"]:
        count = int((b - a - first) / n["step"])
        for k in range(count + 1):
            v = a + first + k * n["step"]
            s, u = (v, fixed) if axis == "s" else (fixed, v)
            z = _on_slope(plan, s, u)
            out += blocks.box((s - w, s + w), (u - w, u + w), (z - 0.03, z + h))
    rails, r = [], n["rail"]
    for u, (a, b) in r["rows"]:
        z = _on_slope(plan, (a + b) / 2, u)
        for d, up in r["bars"]:
            rails += blocks.box(
                (a, b), (u + d - 0.02, u + d + 0.02), (z + up - 0.02, z + up + 0.02)
            )
        count = round((b - a) / r["step"])
        for k in range(count + 1):
            s = a + 0.05 + k * (b - a - 0.1) / count
            wide = [v for d, _ in r["bars"] for v in (u + d - 0.03, u + d + 0.03)]
            rails += blocks.box(
                (s - 0.02, s + 0.02), (min(wide), max(wide)), (z - 0.2, z + r["foot"])
            )
    return [("coping", out), ("louvre", rails)]
