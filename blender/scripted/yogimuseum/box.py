"""The cream block between the glass front and the clubhouse: flat roof with machines behind a dark
red coping, red-framed panes in its south wall, and three glazed bays under a thin red awning on
the terrace by the field.

Pure: a part is (label, [(material key, faces), ...], rods); a face is a ring of (s, u, z) that
looks out.
"""

from facade import blocks, relief
from facade.mass import extruded
from facade.relief import Patch

LOW = 0.02  # m: how far a solid reaches into its neighbour


def glazed(a, z, deep, posts, rails, bar, key):
    """An opening filled with panes between bars, `deep` behind the wall."""
    half, (a0, a1) = bar / 2, a
    out = [Patch(a0, a1, *z, deep, key)]
    xs, zs = [a0 + half, *posts, a1 - half], [z[0] + half, *rails, z[1] - half]
    for p, q in zip(xs, xs[1:], strict=False):
        for low, high in zip(zs, zs[1:], strict=False):
            pane = (p + half, q - half, low + half, high - half)
            out.append(Patch(*pane, deep + 0.03, "glass"))
    return out


def entrance(b, deep, bar):
    """The bay with the double door under its fanlight."""
    d, z = b["door"], b["z"]
    out = [Patch(*b["a"], *z, deep, "frame")]
    a, k = b["a"], bar / 2
    out.append(Patch(a[0] + bar, a[1] - bar, d["head"] + bar, z[1] - bar, deep + 0.03, "glass"))
    for side in ((a[0] + bar, d["a"][0] - k), (d["a"][1] + k, a[1] - bar)):
        out.append(Patch(*side, z[0] + bar, d["head"], deep + 0.03, "glass"))
    out.append(Patch(*d["a"], z[0], d["head"], deep - 0.02, "door"))
    mid = sum(d["a"]) / 2
    out.append(Patch(mid - 0.006, mid + 0.006, z[0] + 0.01, d["head"] - 0.05, deep, "black"))
    for p, q in ((d["a"][0], mid), (mid, d["a"][1])):
        for low, high in d["lights"]:
            out.append(Patch(p + 0.12, q - 0.12, low, high, deep + 0.01, "glass"))
    return out


def joints(tier):
    """The upright joints of one row of stucco panels."""
    return [Patch(a - 0.008, a + 0.008, *tier["z"], 0.015, "joint") for a in tier["a"]]


def body(p):
    ring, z = [tuple(q) for q in p["ring"]], (p["foot"], p["top"])
    skins, bar = {}, p["bar"]
    line, long = blocks.side(ring, 4)  # the field side, `a` runs south
    patches = []
    for b in p["bays"]:
        if "door" in b:
            patches += entrance(b, p["deep"], bar)
        else:
            patches += glazed(b["a"], b["z"], p["deep"], b["posts"], b["rails"], bar, "frame")
    j = p["joints"]["4"]
    patches += [
        Patch(j["from"], long - 0.03, h - 0.008, h + 0.008, 0.015, "joint") for h in j["levels"]
    ]
    patches += [q for tier in j["tiers"] for q in joints(tier)]
    skins[4] = relief.skin(line, (0.0, long), z, patches, face="cream")
    line, long = blocks.side(ring, 5)  # the south end, `a` runs from the field to the road
    w = p["south"]
    patches = glazed(w["a"], w["z"], 0.08, w["posts"], w["rails"], w["bar"], "coping")
    a = w["panel"]
    patches.append(Patch(*a, *w["z"], 0.06, "coping"))
    patches.append(Patch(a[0] + 0.08, a[1] - 0.08, w["z"][0], w["z"][1] - 0.08, 0.09, "red"))
    patches += joints(p["joints"]["5"])
    skins[5] = relief.skin(line, (0.0, long), z, patches, face="cream")
    line, long = blocks.side(ring, 0)  # over the pavilion's roof
    skins[0] = relief.skin(line, (0.0, long), z, joints(p["joints"]["0"]), face="cream")
    made = blocks.shell(ring, *z, skins, inset=0.25, roof=p["roof"])
    made["cream"] += made.pop("wall")
    made["deck"] = made.pop("dark")
    return made


def trim(p):
    """The coping, the awning over the bays, the scuppers on the road side."""
    ring, out = [tuple(q) for q in p["ring"]], {"coping": [], "awning": [], "black": []}
    s1 = p["clear"]
    path = [(s1[0], ring[4][1]), ring[5], ring[0], ring[1], ring[2], (s1[1], ring[2][1])]
    o0, o1, z0, z1 = p["coping"]
    out["coping"] += blocks.strip(path, [(o0, z0), (o1, z0), (o1, z1), (o0, z1)])
    w = p["awning"]
    u = ring[4][1]
    section = [
        (u - LOW, w["low"]),
        (u + w["out"], w["low"]),
        (u + w["out"], w["edge"]),
        (u - LOW, w["high"]),
    ]
    sides, ends = extruded(section, tuple(w["s"]))
    out["awning"] += [*sides, *ends]
    for s in p["scuppers"]["s"]:
        z, u = p["scuppers"]["z"], ring[0][1]
        out["coping"] += blocks.box((s - 0.13, s + 0.13), (u - 0.12, u + LOW), z)
        out["black"] += blocks.box(
            (s - 0.09, s + 0.09), (u - 0.136, u - 0.1), (z[0] + 0.05, z[1] - 0.05)
        )
    for s, z in p["lamps"]:
        out["black"] += blocks.box(
            (s - 0.12, s + 0.12), (ring[4][1] - LOW, ring[4][1] + 0.16), (z, z + 0.14)
        )
    w = p["box"]  # the small white machine on the south wall
    a = ring[4][1] - w["a"][1], ring[4][1] - w["a"][0]
    out["unit"] = blocks.box((ring[5][0] - w["out"], ring[5][0] + LOW), a, w["z"])
    return out


def drains(at, floor):
    """The drains of a flat roof, each in the dark square that the standing water leaves."""
    out = {"drain": [], "sump": []}
    for s, u in at:
        out["sump"] += blocks.box(
            (s - 0.45, s + 0.45), (u - 0.45, u + 0.45), (floor - LOW, floor + 0.016)
        )
        skin, ends = blocks.turned((s, u), [(0.16, floor - LOW), (0.14, floor + 0.05)], 12)
        out["drain"] += [*skin, *ends]
    return out


def hoods(m, floor):
    """The two rain hoods on the south end of a machine, each a wedge: the upper one opens
    downward, the lower one upward."""
    s, top, out = m["s"][0], m["z"], []
    tall = (top - floor - 0.3) / 2
    for a, b, tip in (
        (top - 0.02, top - tall, top - 0.15),
        (top - tall - 0.02, floor + 0.3, floor + 0.45),
    ):
        near, far = (
            [(s + LOW, u, a), (s + LOW, u, b), (s - m["hood"], u, tip)]
            for u in (m["u"][0] + 0.1, m["u"][1] - 0.1)
        )
        out += [near[::-1], far]
        out += [[near[i], near[(i + 1) % 3], far[(i + 1) % 3], far[i]] for i in range(3)]
    return out


def rooftop(p):
    """The machines, the vent and the rail in front of them."""
    out, floor = {"unit": [], "black": [], "white": [], **drains(p["drains"], p["roof"])}, p["roof"]
    for m in p["units"]:
        (s0, s1), (u0, u1), z = m["s"], m["u"], m["z"]
        out["white"] += blocks.box(
            (s0 + 0.05, s1 - 0.05), (u0 + 0.05, u1 - 0.05), (floor - LOW, floor + 0.27)
        )
        out["unit"] += blocks.box((s0, s1), (u0, u1), (floor + 0.25, z))
        if "hood" in m:
            out["unit"] += hoods(m, floor)
        for s, u in m["fans"]:
            skin, ends = blocks.turned((s, u), [(0.34, z - LOW), (0.34, z + 0.05)], 14)
            out["black"] += [*skin, *ends]
        g = (s0 + 0.2, s1 - 0.2), (u0 - 0.016, u0 + LOW), (floor + 0.45, z - 0.2)
        out["black"] += blocks.box(*g)
    (s, u), r, z = p["vent"]["at"], p["vent"]["radius"], p["vent"]["z"]
    skin, ends = blocks.turned(
        (s, u), [(r, floor - LOW), (r, z - 0.2), (1.5 * r, z - 0.18), (1.5 * r, z)], 12
    )
    out["unit"] += [*skin, *ends]
    rods, (s0, s1), u = [], p["rail"]["s"], p["rail"]["u"]
    n = round((s1 - s0) / 1.5)
    for h in p["rail"]["z"]:
        rods.append(("rail", 0.02, (s0, u, floor + h), (s1, u, floor + h)))
    for i in range(n + 1):
        s = s0 + (s1 - s0) * i / n
        rods.append(("rail", 0.02, (s, u, floor - LOW), (s, u, floor + p["rail"]["z"][-1])))
    return out, rods


def parts(plan):
    tops, rods = rooftop(plan)
    return [("", list(relief.merged(body(plan), trim(plan), tops).items()), rods)]
