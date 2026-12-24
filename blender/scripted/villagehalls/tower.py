"""The middle of a hall over its flat roof: the hipped block, the square tower with its louvred
openings, and what stands on the flat roof. Pure; the hall's shared frame."""

from facade import blocks, lowroof, mass
from facade.outline import Outline
from facade.relief import Patch, merged

from . import openings, roofs


def louvre(body, side, places, z, back=0.12, post=0.0):
    """A dark opening with blades: strips of the wall's skin at two depths by turns; `post` is the
    width of a post in its middle."""
    a = body.a(side, *places)
    wall = body.patches.setdefault(side, [])
    wall.append(Patch(*a, *z, back, "void"))
    count = max(2, round((z[1] - z[0]) / 0.19))
    step = (z[1] - z[0]) / count
    for k in range(count):
        low = z[0] + k * step
        wall.append(Patch(*a, low + 0.45 * step, low + 0.9 * step, back - 0.07, "bronze"))
    if post:
        middle = sum(a) / 2
        wall.append(Patch(middle - post / 2, middle + post / 2, *z, back - 0.09, "bronze"))


def trimmed(p, s, u, soffit):
    """The brackets of a block by the sides its numbers name; `side` stands for left and right."""
    b, black = p["brackets"], []
    for side in ("front", "right", "back", "left"):
        both = b.get("side", ()) if side in ("left", "right") else b.get("front", ())
        places = b.get(side, both)
        if places:
            black += roofs.brackets(side, places, s, u, soffit, b["size"])
    return black


def penthouse(n):
    """The hipped block behind the tower, whose corner it leaves out."""
    p = n["penthouse"]
    soffit = p["lip"] - 0.25
    (s0, s1), (u0, u1), (_, _, u) = p["s"], p["u"], p["cut"]
    s = 32.0  # inside the tower
    ring = [(s, u0), (s1, u0), (s1, u1), (s0, u1), (s0, u + 0.1), (s, u + 0.1)]
    body = Outline(ring, (n["roof"], soffit + 0.07), {"north": 1})
    for u0, u1, z0, z1 in p["openings"]:
        if u1 - u0 > 1:
            louvre(body, "north", (u0, u1), (z0, z1))
        else:
            body.patch("north", (u0, u1), (z0, z1), 0.08, "void")
    made = merged(
        body.faces("wall", "wall"),
        roofs.hipped(p["rect"], p["lip"], p["slope"], soffit, n["eave"], p["cut"]),
    )
    black = trimmed(p, p["s"], p["u"], soffit)
    for side, places in p["pipes"].items():
        for v in places:
            black += roofs.pipe(side, v, p["s"], p["u"], (n["roof"] + 0.02, soffit), p["rect"], n)
    made = merged(made, {"bronze": black})
    for s, u in p["stubs"]:  # short pipes in the roof's own red
        z = p["lip"] + p["slope"] * min(
            u - p["rect"][2], p["rect"][3] - u, s - p["rect"][0], p["rect"][1] - s
        )
        skin, caps = blocks.turned((s, u), [(0.05, z - 0.1), (0.05, z + 0.38)], 8)
        made = merged(made, {"round red": skin, "red": caps})
    s, u = p["cowl"]
    z = p["lip"] + p["slope"] * min(u - p["rect"][2], p["rect"][1] - s)
    skin, caps = blocks.turned(
        (s, u),
        [(0.24, z - 0.3), (0.24, z + 1.2), (0.34, z + 1.25), (0.34, z + 1.65), (0.2, z + 1.75)],
        12,
    )
    return merged(
        made,
        {
            "round steel": skin,
            "steel": caps,
            "unit": blocks.box((s - 0.4, s + 0.4), (u - 0.4, u + 0.4), (z - 0.4, z + 0.2)),
        },
    )


def tower(n, plan):
    """The square tower: stair windows in its front, two louvred openings on each side."""
    t = n["tower"]
    soffit = t["lip"] - 0.4
    s, u = t["s"], t["u"]
    body = mass.Mass(s, u, (n["split"], soffit + 0.07))
    slits, g = n["slits"], n["window"]
    top = plan.get("tower_slits", slits["tower"])
    for at, heads in ((slits["at"], slits["heads"]), *((v, [slits["head"]]) for v in top)):
        for head in heads:
            openings.window(body, "east", at, head, g, "slit")
    o = t["openings"]
    for sides, key in ((("east", "west"), "front"), (("north", "south"), "side")):
        for side in sides:
            for places in o[key]:
                louvre(body, side, places, o["z"], post=o["post"])
    made = merged(
        body.faces("wall", "wall"), roofs.hipped(t["rect"], t["lip"], t["slope"], soffit, n["eave"])
    )
    b = {**t, "brackets": {**t["brackets"], "back": t["brackets"]["front"]}}
    black = trimmed(b, s, u, soffit)
    black += roofs.pipe("left", t["pipe"], s, u, (n["roof"] + 0.02, soffit), t["rect"], n)
    ring, (rim, thin) = roofs.corners((*s, *u)), t["mouldings"]
    bands = blocks.loop(ring, [(-0.03, rim[0]), (0.05, rim[0]), (0.05, rim[1]), (-0.03, rim[1])])
    bands += blocks.loop(
        ring, [(-0.03, thin[0]), (0.03, thin[0]), (0.03, thin[1]), (-0.03, thin[1])]
    )
    return merged(made, {"bronze": black, "wall": bands})


def rooftop(n, plan):
    """The white box beside the hipped block, the chiller and the exhaust fans on the flat roof."""
    r, z = n["rooftop"], n["roof"]
    b = r["box"]
    body = mass.Mass(b["s"], b["u"], (z, b["top"]))
    u0, u1, z0, z1 = b["opening"]
    louvre(body, "south", (u0, u1), (z0, z1), 0.1)
    u0, u1, z0, z1 = b["louvre"]
    louvre(body, "south", (u0, u1), (z0, z1), 0.1)
    made = body.faces("wall", "roof", 0.25, b["top"] - 0.12)
    ring = roofs.corners((*b["s"], *b["u"]))
    low = b["top"] - b["band"]
    made["coping"] = blocks.loop(
        ring,
        [
            (-0.03, low),
            (0.05, low),
            (0.05, b["top"] + 0.03),
            (-0.1, b["top"] + 0.03),
            (-0.1, b["top"] - 0.02),
            (-0.03, b["top"] - 0.02),
        ],
    )
    skins, ends = [], []
    for u in b["hoods"]:  # white exhaust elbows on its side
        s = b["s"][0]
        skin, end = lowroof.pipe(
            lowroof.rounded([(s + 0.05, u, -4.35), (s - 0.4, u, -4.35), (s - 0.4, u, -4.95)], 0.15),
            0.16,
            10,
        )
        skins, ends = skins + skin, ends + end
    made = merged(made, {"round white": skins, "white": ends})
    for s, u in b["flues"]:
        top = b["top"]
        skin, end = blocks.turned(
            (s, u),
            [(0.13, top - 0.2), (0.13, top + 0.85), (0.2, top + 0.88), (0.2, top + 1.05)],
            10,
        )
        made = merged(made, {"round steel": skin, "steel": end})
    made = merged(made, chiller(r["chiller"], z, plan["mirrored"]))
    for ring in r["pads"]:
        ring = [tuple(p) for p in ring]
        slab = blocks.shell(ring, z - 0.03, z + 0.02)["wall"]
        made = merged(made, {"pad": [*slab, [(*p, z + 0.02) for p in ring]]})
    for s, u in r["fans"]:
        shape = [
            (0.45, z - 0.05),
            (0.45, z + 0.5),
            (0.52, z + 0.52),
            (0.52, z + 0.7),
            (0.3, z + 0.8),
        ]
        skin, end = blocks.turned((s, u), shape, 12)
        made = merged(made, {"round white": skin, "white": end})
    s, u = r["case"]
    made["steel"] += blocks.box((s - 0.25, s + 0.25), (u - 0.3, u + 0.3), (z - 0.05, z + 1.15))
    return made


def chiller(c, floor, mirrored):
    """The chiller on its steel frame: a case with dark coils in its long sides and a row of seven
    fans beside one of six. The same machine stands on every hall, so the longer row changes sides
    in the frame of the mirrored ones."""
    (s0, s1), (u0, u1), (z0, z1) = c["s"], c["u"], c["z"]
    body, step = mass.Mass(c["s"], c["u"], c["z"]), (u1 - u0) / c["coils"]
    for k in range(c["coils"]):
        coil = (u0 + k * step + 0.18, u0 + (k + 1) * step - 0.18)
        for side in ("north", "south"):
            body.patch(side, coil, (z0 + 0.12, z1 - 0.35), 0.04, "void")
    made = body.faces("unit", "unit")
    frame = [blocks.box((s0, s1), (u0 + 0.05, u1 - 0.05), (floor + 0.1, floor + 0.22))]
    for k in range(c["coils"] + 1):
        u = u0 + 0.08 + k * (u1 - u0 - 0.16) / c["coils"]
        for s in (s0 + 0.08, s1 - 0.08):
            post = (s - 0.05, s + 0.05), (u - 0.05, u + 0.05), (floor - 0.05, z0 + 0.03)
            frame.append(blocks.box(*post))
    made["unit"] += [f for part in frame for f in part]
    columns = (s0 + 0.54, 7), (s1 - 0.54, 6)
    if mirrored:
        columns = (s0 + 0.54, 6), (s1 - 0.54, 7)
    for s, count in columns:
        for k in range(count):
            u = u1 - 0.5 - k * c["pitch"]
            skin, end = blocks.turned((s, u), [(0.42, z1 - 0.02), (0.42, z1 + 0.12)], 12)
            made = merged(made, {"round unit": skin, "void": end})
    return made


def antennas(n, boxes):
    """Panel antennas and their cabinets on the tower's left side, each a box with a bracket:
    [[u0, u1, z0, z1, how far out], ...]."""
    s, made = n["tower"]["s"][0], {"unit": [], "bronze": []}
    for u0, u1, z0, z1, out in boxes:
        made["unit"] += blocks.box((s - out - 0.14, s - out), (u0, u1), (z0, z1))
        middle = (u0 + u1) / 2
        for z in (z0 + 0.15, z1 - 0.2):
            made["bronze"] += blocks.box(
                (s - out - 0.02, s + 0.03), (middle - 0.03, middle + 0.03), (z, z + 0.06)
            )
    return made
