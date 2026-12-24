"""Low houses with a flat roof behind a rim: the porch of the School of Business. A house can have a
base of its own colour, blind arches and lamps on its south wall, and a screen and units on the roof
(the field house of Pittser Field had them until its measured model, the area `redbulls`). The plan
holds measured numbers only, in the house's own frame: s along its south side to the east, u to the
north, from its middle. Pure geometry (tests/py/test_lowhouse.py); `build` writes the mesh."""

import math

try:
    import kit
except ImportError:  # outside Blender: the tests use the pure part
    kit = None

PROUD = 0.04  # how far the base stands out from the wall
RIM = 0.2  # width of the roof's rim
EDGE = (0.16, 0.02, 0.05)  # the red-brown edge: from this far under the top, to this far; its depth
SCREEN = 0.15  # thickness of the roof screen's walls
BAND = (0.07, 0.025)  # an arch's raised band: its width, how far it stands out from the wall
STEPS = 12  # straight pieces of an arch's head


def outline(plan):
    """The house's ring in model coordinates."""
    c, k = math.cos(math.radians(plan["angle"])), math.sin(math.radians(plan["angle"]))
    a, d, (x, y) = plan["length"] / 2, plan["depth"] / 2, plan["at"]
    corners = ((-a, -d), (a, -d), (a, d), (-a, d))
    return [(x + s * c - u * k, y + s * k + u * c) for s, u in corners]


def frame(s0, s1, u0, u1, z0, z1, thick):
    """Four boxes round a rectangle, `thick` inward from its sides."""
    return [
        (s0, s1, u0, u0 + thick, z0, z1),
        (s0, s1, u1 - thick, u1, z0, z1),
        (s0, s0 + thick, u0 + thick, u1 - thick, z0, z1),
        (s1 - thick, s1, u0 + thick, u1 - thick, z0, z1),
    ]


def boxes(plan):
    """The straight parts as (kind, s0, s1, u0, u1, z0, z1)."""
    a, d, top = plan["length"] / 2, plan["depth"] / 2, plan["top"]
    deck, out = top - plan["rim"], []
    p = PROUD
    out.append(("base", -a - p, a + p, -d - p, d + p, plan["foot"] - 0.3, plan["base"]))
    out.append(("wall", -a, a, -d, d, plan["base"], deck - 0.02))
    out.append(("roof", -a, a, -d, d, deck - 0.02, deck))
    out += [("rim", *b) for b in frame(-a, a, -d, d, deck, top, RIM)]
    low, high, e = EDGE
    out += [("edge", *b) for b in frame(-a - e, a + e, -d - e, d + e, top - low, top - high, e)]
    if "screen" in plan:
        s0, s1, u0, u1, z = plan["screen"]
        out += [("screen", *b) for b in frame(s0, s1, u0, u1, deck, z, SCREEN)]
    out += [("unit", *u[:4], deck, u[4]) for u in plan.get("units", ())]
    lamps = plan.get("lamps", {"at": (), "level": 0})
    for s in lamps["at"]:
        z = lamps["level"]
        out.append(("lamp", s - 0.08, s + 0.08, -d - 0.16, -d, z - 0.15, z + 0.15))
    for door in plan["doors"]:
        m, w, z1 = door["at"], door["width"] / 2, door["head"]
        z0 = door.get("sill", plan["foot"] - 0.05)  # with a sill it is a window
        for kind, more, stand in (("edge", 0.08, 0.06), ("door", 0.0, 0.09)):
            lo, hi, h = m - w - more, m + w + more, z1 + more
            out.append(
                {
                    "east": (kind, a - 0.02, a + stand, lo, hi, z0, h),
                    "west": (kind, -a - stand, -a + 0.02, lo, hi, z0, h),
                    "north": (kind, lo, hi, d - 0.02, d + stand, z0, h),
                    "south": (kind, lo, hi, -d - stand, -d + 0.02, z0, h),
                }[door["side"]]
            )
    return out


def spans(arches):
    """Left and right jamb of each blind arch along the south wall."""
    first, pitch, width = arches["first"], arches["pitch"], arches["width"]
    return [(first + k * pitch, first + k * pitch + width) for k in range(arches["count"])]


def band(plan, left, right):
    """One blind arch: a raised band up its left jamb, over its flat round head and down its right
    jamb, as a closed body. Points (s, u, z) and faces, wound outward."""
    arch, wide, proud = plan["arches"], *BAND
    mid, half, rise = (left + right) / 2, (right - left) / 2, arch["crown"] - arch["spring"]
    turn = [math.pi * k / STEPS for k in range(STEPS + 1)]
    lines = []
    for r, h in ((half, rise), (half - wide, rise - wide)):
        head = [(mid - r * math.cos(t), arch["spring"] + h * math.sin(t)) for t in turn]
        lines.append([(mid - r, plan["base"]), *head, (mid + r, plan["base"])])
    wall = -plan["depth"] / 2
    n = len(lines[0])
    verts = [(s, u, z) for u in (wall - proud, wall + 0.01) for line in lines for s, z in line]
    faces = [(0, n, 3 * n, 2 * n), (n - 1, 3 * n - 1, 4 * n - 1, 2 * n - 1)]  # the two feet
    for i in range(n - 1):
        o, j = i + n, i + 1  # outer line in front: 0…; inner n…; behind the wall's face 2n…, 3n…
        faces.append((i, i + 1, o + 1, o))
        faces.append((2 * n + i, 3 * n + i, 3 * n + j, 2 * n + j))
        faces.append((i, 2 * n + i, 2 * n + j, j))
        faces.append((o, o + 1, 3 * n + j, 3 * n + i))
    return verts, faces


def build(plan, name):
    hexes = plan["colours"]
    looks = {
        "base": ("concrete", 0.9),
        "wall": ("plaster", 0.9),
        "roof": ("concrete", 0.8),
        "edge": ("metal", 0.5),
        "screen": ("paint", 0.6),
        "unit": ("paint", 0.6),
        "lamp": ("metal", 0.5),
        "door": ("metal", 0.5),
    }
    mats = {
        k: kit.mat(word, f"lowhouse_{k}_{hexes[k][1:]}", kit.srgb(hexes[k]), rough)
        for k, (word, rough) in looks.items()
        if k in hexes
    }
    mats["rim"] = mats["roof"]
    turn = plan["angle"]
    b, place = kit.Builder(name), kit.placer((*plan["at"], 0.0), turn)
    for kind, s0, s1, u0, u1, z0, z1 in boxes(plan):
        mid = place((s0 + s1) / 2, (u0 + u1) / 2, (z0 + z1) / 2)
        b.box(mid, (s1 - s0, u1 - u0, z1 - z0), mats[kind], angle=turn)
    for left, right in spans(plan["arches"]) if "arches" in plan else ():
        verts, faces = band(plan, left, right)
        b.faces([place(*v) for v in verts], faces, mats["wall"])
    return [b.finish(weld=0.0)]
