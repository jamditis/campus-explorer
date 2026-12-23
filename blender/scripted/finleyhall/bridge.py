"""The closed bridge from Finley Hall to Schmitt Hall: a tube with bands of dark red panels, dark
and clear glass between white beams, a dark red coping round its white roof, and eight posts.
Pure: a part is (label, [(material key, faces), ...], rods); a face is a ring of (s, u, z) that
looks out."""

from facade import blocks, lowroof
from facade.carved import Side, shell


def sides(plan):
    """The west and the east face."""
    return Side(plan["s"][1], 90), Side(plan["s"][0], 270)


def tube(plan):
    """The beams and what lies between them, the same on both sides."""
    s, u, bar, back = plan["s"], plan["u"], plan["rail"], 0.3
    low, high = plan["beams"]
    out = [(s, u, (low[0], high[1]), "red")]
    out += [(s, u, tuple(z), "pale") for z in (low, high)]
    lines = [*plan["mullions"], *plan["post_ends"]]
    half = plan["width"] / 2
    stops = [u[0], *(c for m in sorted(lines) for c in (m - half, m + half)), u[1] - 0.1]
    fields = list(zip(stops[::2], stops[1::2], strict=True))
    for side in sides(plan):
        for name, deep, key in (("red", plan["panel"], "red"), ("dark", plan["pane"], "glass"),
                                ("clear", plan["pane"], "glass")):  # fmt: skip
            z = list(plan[name])
            if name == "red":
                z = [z[0] + bar, z[1]]
            for a in fields:
                out.append(side.box(a, (0, deep), z, None))
                out.append(side.box(a, (deep, back), z, key))
        # the beams stand a little before the frames
        out += [side.box(u, (-plan["beam"], 0.1), z, "pale") for z in (low, high)]
    c = plan["coping"]
    (z0, z1), rim, roof = c["z"], c["rim"], c["roof"]
    out.append((c["s"], u, (z0, z1), "red"))
    inner = (c["s"][0] + rim, c["s"][1] - rim), (u[0] - 0.1, u[1] + 0.1)
    within = inner[0], u
    out += [(*within, (roof - 0.08, roof), "white_roof"), (*within, (roof, z1), None)]
    # the posts, which reach from the glass out beyond the coping
    p = plan["posts"]
    for s, places in (p["west"], p["east"]):
        out += [(s, a, tuple(p["z"]), "concrete") for a in places]
    return out


def lights(plan):
    """Round lamps in the soffit, each a disc in a thin ring."""
    v, z = plan["lights"], plan["soffit"]
    out = {"round white": [], "white": [], "round lamp_glass": [], "lamp_glass": []}
    for at in v["at"]:
        r = v["radius"]
        for key, ring in (
            ("white", [(r, z - 0.014), (r, z + 0.02)]),
            ("lamp_glass", [(0.75 * r, z - 0.03), (0.75 * r, z + 0.05)]),
        ):
            skin, ends = blocks.turned(tuple(at), ring, 16)
            out["round " + key] += skin
            out[key] += ends
    return out


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...]"""
    made = {**shell(tube(plan))}
    p, small = plan["pipes"], lights(plan)
    for at in p["at"]:
        skin, ends = lowroof.pipe([(*at, z) for z in p["z"]], p["radius"], 8)
        small.setdefault("round red", []).extend(skin)
        small.setdefault("red", []).extend(ends)
    return [("_bridge", list(made.items()), []), ("_lamps_and_pipe", list(small.items()), [])]
