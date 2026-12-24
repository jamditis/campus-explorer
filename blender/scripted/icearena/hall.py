"""The big hall over the ice: split-face block below, white ribbed sheet above, a low gable roof of
standing seams with machines, and in the north wall two pairs of louvres, a big door, and a small
lean-to with a red roof before a second one.

Pure: a part is (label, [(material key, faces), ...], rods); a face is a ring of (s, u, z) that
looks out. What no photograph shows is a part of its own.
"""

from facade import blocks, blockwork, moulding, relief, seams, sheeting
from facade.lines import Line
from facade.mass import extruded, upright
from facade.relief import Patch

from .wings import machines

LOW = 0.02  # m: how far a solid reaches into its neighbour


def roof_height(plan, s):
    r = plan["roof"]
    return r["ridge"][1] - r["slope"] * abs(s - r["ridge"][0])


def base(plan):
    """The block wall round the hall, with what stands in it on the north side."""
    (s1, u1), z = plan["size"], (plan["foot"], plan["block_top"])
    ring, skins = [(0.0, 0.0), (s1, 0.0), (s1, u1), (0.0, u1)], {}
    for k, long in enumerate((s1, u1, s1, u1)):
        line, _ = blocks.side(ring, k)
        patches = blockwork.joints((0.0, long), z, plan["bond"])
        if k == 2:  # the north wall runs west: a = s1 - s
            for d in plan["north_doors"]:
                a = sorted(s1 - s for s in d["s"])
                patches.append(Patch(*a, *d["z"], d["deep"], d["leaf"]))
                n = d["leaves"]
                for i in range(1, n):  # the gaps between leaves
                    x = a[0] + (a[1] - a[0]) * i / n
                    patches.append(Patch(x - 0.01, x + 0.01, *d["z"], d["deep"] + 0.015, "black"))
            d = plan["big_door"]
            a = sorted(s1 - s for s in d["s"])
            patches.append(Patch(*a, *d["z"], d["deep"] + 0.1, "black"))
        skins[k] = relief.skin(line, (0.0, long), z, patches, face="block")
    made = blocks.shell(ring, *z, skins)
    made["block"] += made.pop("wall") + made.pop("dark")
    return made


def upper(plan):
    """The wall of sheet over the blocks up to the roof, as one solid."""
    (s1, u1), e = plan["size"], plan["sheet_out"]
    low, r = plan["block_top"] - LOW, plan["roof"]
    ring = [(-e, low), (s1 + e, low)]
    ring += [(s, roof_height(plan, s) - 0.06) for s in (s1 + e, r["ridge"][0], -e)]
    return upright(Line((0.0, -e), 0), ring, (0.0, u1 + 2 * e))


def big_door(plan):
    """What closes the big opening in the north wall: two grey leaves."""
    d, u, out = plan["big_door"], plan["size"][1], []
    (s0, s1), mid = d["s"], sum(d["s"]) / 2
    for s in ((s0, mid - 0.01), (mid + 0.01, s1)):
        out += blocks.box(s, (u - d["deep"] - 0.12, u - d["deep"]), d["z"])
    return {"grey": out}


def cladding(plan, side, between=(-1.0, 1000.0)):
    """The ribs on one side of the hall, on the long sides only `between` two values of s."""
    (s1, u1), e, p = plan["size"], plan["sheet_out"], plan["ribs"]
    foot = plan["block_top"] + 0.05
    lines = {
        "south": (Line((0.0, -e), 0), s1, lambda a: a),
        "north": (Line((s1, u1 + e), 180), s1, lambda a: s1 - a),
        "east": (Line((s1 + e, 0.0), 90), u1, lambda _a: 0.0),
        "west": (Line((-e, u1), 270), u1, lambda _a: 0.0),
    }
    line, long, place = lines[side]
    gone = plan["south_hidden"] if side == "south" else []

    def z(a):
        s = place(a)
        for (a0, a1), top, fall in gone:
            if a0 < s < a1:
                return top - fall * abs(s - plan["porch_ridge"]), roof_height(plan, s) - 0.3
        return foot, roof_height(plan, s) - 0.3

    def keep(a):
        s = place(a)
        holes = plan["louvres"]["s"] if side == "north" else []
        clear = between[0] < s < between[1] and not any(p0 < s < p1 for p0, p1 in holes)
        return clear and z(a)[1] - z(a)[0] > 0.2

    return sheeting.ribs(line, (0.1, long - 0.1), z, p["pitch"], p["wide"], p["out"], keep=keep)


def roof(plan):
    """Both slopes with their seams, and the stepped white trim along the two gables."""
    (s1, u1), r, e = plan["size"], plan["roof"], plan["roof"]["over"]
    ridge, u = r["ridge"], (-e, u1 + e)
    out = {"sheet": [], "trim": []}
    for end in (-e, s1 + e):
        z = roof_height(plan, end)
        t = r["thick"]
        ring = [(end, z - t), (ridge[0], ridge[1] - t), ridge, (end, z)]
        ring = ring if end < 0 else ring[::-1]
        out["sheet"] += upright(Line((0.0, u[0]), 0), ring, (0.0, u[1] - u[0]))
        top = [(end, u[0], z), (*ridge[:1], u[0], ridge[1]), (*ridge[:1], u[1], ridge[1]),
               (end, u[1], z)]  # fmt: skip
        out["sheet"] += seams.ribs(
            top if end < 0 else top[::-1], r["pitch"], 0.05, 0.045, short=0.03
        )
    cap = [(ridge[0] - 0.22, ridge[1] - 0.004), (ridge[0] + 0.22, ridge[1] - 0.004)]
    cap += [(ridge[0] + 0.22, ridge[1] + 0.03), (ridge[0], ridge[1] + 0.05)]
    cap += [(ridge[0] - 0.22, ridge[1] + 0.03)]
    out["trim"] += upright(Line((0.0, u[0] - 0.004), 0), cap, (0.0, u[1] - u[0] + 0.008))
    profile = [tuple(p) for p in plan["rake"]]
    for line, long in ((Line((0.0, 0.0), 0), s1), (Line((s1, u1), 180), s1)):
        path = [(a, roof_height(plan, a)) for a in (-e, ridge[0], long + e)]
        if line.w[0] < 0:
            path = [(s1 - a, z) for a, z in reversed(path)]
        out["trim"] += moulding.along(line, path, profile)
    return out


def eaves(plan):
    """The gutters along the two long eaves with their downspouts."""
    (s1, u1), g = plan["size"], plan["gutter"]
    z = roof_height(plan, 0.0)
    profile = [tuple(p) for p in g["profile"]]
    out = []
    for line in (Line((s1, 0.0), 90), Line((0.0, u1), 270)):
        ends = [line.at(a) for a in (-0.1, u1 + 0.1)]
        out += blocks.strip(ends, [(o, z + h) for o, h in profile])
    return out


def north(plan):
    """What stands on the north wall: louvres, the lean-to, the pipes, the lamps."""
    s1, u1 = plan["size"]
    line, e = Line((s1, u1 + plan["sheet_out"]), 180), plan["sheet_out"]
    out, v = {"slats": [], "black": [], "trim": []}, plan["louvres"]
    for s in v["s"]:
        a0, a1 = sorted(s1 - x for x in s)
        mid = (a0 + a1) / 2
        for p, q in ((a0, mid - 0.06), (mid + 0.06, a1)):
            for z0, z1 in v["z"]:
                patches = [Patch(p + 0.06, q - 0.06, z0 + 0.06, z1 - 0.06, 0.034, "black")]
                n = round((z1 - z0 - 0.12) / v["pitch"])
                h = (z1 - z0 - 0.12) / n
                for i in range(n):
                    low = z0 + 0.06 + i * h
                    patches.append(Patch(p + 0.06, q - 0.06, low, low + 0.6 * h, 0.01, "slats"))
                made = slab(line, (p, q), (z0, z1), 0.05, patches, "slats")
                for key, faces in made.items():
                    out[key] += faces
    y = u1 + e
    for p in plan["pipes"]:
        s, w = p["s"], p["wide"] / 2
        out[p["what"]] += blocks.box((s - w, s + w), (y - LOW, y + 2 * w), p["z"])
        if "cap" in p:
            o, top = p["cap"], p["z"][1]
            wide, deep = (s - w - o, s + w + o), (y - LOW - o, y + 2 * w + o)
            out["black"] += blocks.box(wide, deep, (top - 0.03, top + 0.12))
    return relief.merged(out, lean_to(plan))


def lean_to(plan):
    """The small porch before the north door: a red roof that falls from the wall, white under it,
    open to the west and closed by a pier of blocks toward the east."""
    w, (_, u1) = plan["lean_to"], plan["size"]
    (s0, s1), foot, top, eave = w["s"], w["foot"], w["top"], w["eave"]
    far = u1 + w["out"]
    out = {}
    for key, s, ring in (
        ("coping", (s0 - 0.05, s1 + 0.05),
         [(u1, top - 0.08), (far + 0.06, eave - 0.08), (far + 0.06, eave), (u1, top)]),
        ("white", (s0, s1), [(u1, foot), (far, foot), (far, eave - 0.06), (u1, top - 0.06)]),
    ):  # fmt: skip
        sides, ends = extruded(ring, s)
        out[key] = [*sides, *ends]
    p = w["pier"]
    line = Line((p["s"][1], u1), 180)
    long, z = p["s"][1] - p["s"][0], (plan["foot"] + 0.05, foot + LOW)
    more = slab(
        line, (0.0, long), z, p["out"], blockwork.joints((0.0, long), z, plan["bond"]), "block"
    )
    return relief.merged(out, more)


def slab(line, a, z, out, patches, face, into=LOW):
    """A flat box on the wall with patches on its front: `out` is how far it stands off,
    `into` how far it reaches behind the line."""
    front = Line(line.at(a[0], -out), 0)
    front.w, front.into = line.w, line.into
    long = a[1] - a[0]
    moved = [Patch(p.a[0] - a[0], p.a[1] - a[0], *p.z, p.d, p.what) for p in patches]
    made = relief.skin(front, (0.0, long), z, moved, face=face)
    back = out + into
    ring = [front.at(0.0), front.at(long), front.at(long, back), front.at(0.0, back)]
    whole = blocks.shell(ring, *z, {0: made})
    side = whole.pop("wall") + whole.pop("dark")
    if "dark" in made:
        whole["dark"] = made["dark"]
    whole[face] = whole.get(face, []) + side
    return whole


def parts(plan):
    front, top, seen = base(plan), roof(plan), plan["seen"]
    front["sheet"] = upper(plan) + cladding(plan, "south", (0.0, seen)) + cladding(plan, "north")
    front["sheet"] += top["sheet"]
    front["trim"] = top["trim"]
    sides = {
        "sheet": cladding(plan, "south", (seen, 1000.0))
        + cladding(plan, "east")
        + cladding(plan, "west"),
        "gutter": eaves(plan),
    }
    return [
        ("", list(relief.merged(front, north(plan)).items()), []),
        ("_unseen_sides_UNVERIFIED", list(sides.items()), []),
        ("_big_door_UNVERIFIED", list(big_door(plan).items()), []),
        ("_roof_machines_UNVERIFIED", list(machines(plan).items()), []),
    ]
