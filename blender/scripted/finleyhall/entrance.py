"""The pale wall at the east end of Finley Hall's north front, under and beside the bridge: panels
with their joints on a foot of blocks, two tall slots with dark red frames, and the double door.
Pure: boxes for facade/carved.py."""

from facade.blocks import strip
from facade.carved import Side


def wall(plan):
    v, side, foot = plan["entrance_wall"], Side(plan["high"]["u"][0], 0), plan["foot"]
    a, d, top = v["s"], v["d"], plan["high"]["slab"][0]
    (h0, h1, h), j, b = v["header"], v["joints"], v["block"]
    out = [side.box(a, (-0.5, d + 0.4), (foot, top), None)]
    out.append(side.box(a, (d, d + 0.4), (foot, top), "pale"))
    half = j["wide"] / 2
    for z in j["z"]:
        out.append(side.box(a, (d, d + j["deep"]), (z - half, z + half), None))
    for s in j["s"]:
        out.append(side.box((s - half, s + half), (d, d + j["deep"]), (b["top"], h0), None))
    out.append(side.box(a, (h, d + 0.4), (h0, h1), "red"))
    out += blocks(side, a, foot, b, d + 0.4)
    for s in plan["slots"]:
        out += slot(side, s, plan["slot"])
    for p in v["piers"]:
        out.append(side.box(p, (plan["north"]["d"]["pier"], d + 0.4), (foot, top), "concrete"))
    return out


def bevels(plan):
    """The slanted top of the blocks, between the piers and the slots."""
    v, b = plan["entrance_wall"], plan["entrance_wall"]["block"]
    side, z, o = Side(plan["high"]["u"][0], 0), b["top"], v["d"] - b["d"]
    held = sorted([*v["piers"], *(s["s"] for s in plan["slots"]), plan["door"]["s"]])
    out = []

    def lap(s):  # into a pier, but short of the door's free corner
        return -0.015 if s in plan["door"]["s"] else 0.01

    for (_, s0), (s1, _) in zip(held, held[1:], strict=False):
        if s1 - s0 > 0.1:
            path = [side.line.at(s, v["d"]) for s in (s0 - lap(s0), s1 + lap(s1))]
            top = z + b["bevel"]
            profile = [(-0.03, z - 0.03), (o, z), (0.0, top), (-0.03, top)]
            out += strip(path, profile)
    return out


def blocks(side, a, foot, b, back):
    """The foot of concrete blocks: its courses from the top down to under the ground."""
    top, d, half = b["top"], b["d"], b["joint"] / 2
    out = [side.box(a, (d, back), (foot, top), "block")]
    groove, z, long = (d, d + b["deep"]), top, b["long"]
    for k, low in enumerate(b["courses"]):
        out.append(side.box(a, groove, (low - half, low + half), None))
        s = b["from"] - 60 * long + (long / 2 if k % 2 else 0)
        while (s := s + long) < a[1] - 0.05:
            if s > a[0] + 0.05:
                out.append(side.box((s - half, s + half), groove, (low, z), None))
        z = low
    return out


def slot(side, s, v):
    """A tall window in a dark red frame, with rails across and the posts of its plan."""
    a, d, glass, (z0, z1), b = s["s"], v["d"], v["glass"], v["z"], v["bar"]
    back = glass + 0.3
    out = [side.box(a, (-0.2, back), (z0, z1), None), side.box(a, (glass, back), (z0, z1), "glass")]
    for z in ((z0, z0 + b), (z1 - b, z1), *v["rails"]):
        out.append(side.box(a, (d + 0.012, back), z, "red"))
    for x in (a[0], *(p - b / 2 for p in s["posts"]), a[1] - b):
        out.append(side.box((x, x + b), (d, back), (z0, z1), "red"))
    return out


def door(plan):
    """The double door under the bridge: two leaves of three lights, and the white board over
    them that carries the hall's name."""
    v, side = plan["door"], Side(plan["high"]["u"][0], 0)
    a, (z0, z1), d, st, half = v["s"], v["z"], v["d"], v["stile"], v["rail"] / 2
    back, foot = d + 0.3, plan["foot"]
    out = [side.box(a, (-0.2, back), (z0, z1), None)]
    out.append(side.box(a, (d - 0.06, back), (foot, z0), "concrete"))
    out.append(side.box(a, (d - 0.03, back), (z0, z1), "alloy"))
    for x0, x1 in v["leaves"]:
        leaf = z0 + 0.012, z1 - 0.028
        out.append(side.box((x0, x1), (d - 0.03, back), leaf, None))
        out.append(side.box((x0, x1), (d, back), leaf, "alloy"))
        stops = [leaf[0] + v["foot"]]
        for r in v["rails"]:
            stops += [r - half, r + half]
        stops.append(leaf[1] - st)
        for z in zip(stops[::2], stops[1::2], strict=True):
            out.append(side.box((x0 + st, x1 - st), (d, d + 0.02), z, None))
            out.append(side.box((x0 + st, x1 - st), (d + 0.02, back), z, "glass"))
    s0, s1, h = v["sign"]
    out.append(side.box((a[0] - 0.02, a[1] + 0.02), (h, back), (s0, s1), "white"))
    return out
