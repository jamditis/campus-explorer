"""Calcia Hall's brick body: the two-storey hall, its north end, the lower south body with its two
glazed corners and the north-west part, one closed shell with every window, door and coping.

What trees hide in every photograph is a part of its own that fills a gap left in the shell.
Pure: a part is (label, [(material key, faces), ...], rods); a face is a ring of (s, u, z) that
looks out.
"""

from facade import blocks, lowroof
from facade.carved import Side, shell

from . import louvres, slots

FAR = 100.0


def side_of(v):
    return Side(v["face"], v["heading"])


def windows(plan):
    """[(wall, window, its level), ...]"""
    out = []
    for wall in plan["walls"]:
        for storey in ("upper", "lower"):
            level, held = wall[storey]
            out += [(side_of(wall), w, plan["levels"][level]) for w in held]
    return out


def bodies(plan):
    """The blocks with their copings and roofs. A later group stands before an earlier one."""
    out, held = [], plan["masses"]
    for v in plan["copings"].values():
        (z0, z1), grow, wide, roof = v["z"], v["out"], v["wide"], v["roof"]
        rings = [held[name] for name in v["of"]]
        out += [(*r, (plan["foot"], z0), v["brick"]) for r in rings]
        for s, u in rings:
            out.append(
                ((s[0] - grow, s[1] + grow), (u[0] - grow, u[1] + grow), (z0, z1), v["what"])
            )
        near = [held[name] for name in v.get("against", ())]
        for z, what in (((roof - 0.12, roof), "roof"), ((roof, z1), None)):
            out += [(*r, z, what) for r in inner(rings, wide, near)]
    return out


def inner(rings, wide, near):
    """The blocks drawn in by `wide`, but where two of them touch, or one touches a higher block
    `near`: there the roof runs on. A pier too thin for a roof is coping all over."""
    rings = [r for r in rings if min(c[1] - c[0] for c in r) > 4 * wide]
    out = [tuple((c[0] + wide, c[1] - wide) for c in r) for r in rings]
    for i, p in enumerate(rings):
        for q in [*rings[i + 1 :], *near]:
            both = [(max(a[0], b[0]), min(a[1], b[1])) for a, b in zip(p, q, strict=True)]
            for k in (0, 1):
                m, n = both[k], both[1 - k]
                if abs(m[0] - m[1]) < 1e-6 and n[1] - n[0] > 2 * wide:
                    joint = [(m[0] - wide, m[0] + wide), (n[0] + wide, n[1] - wide)]
                    out.append(tuple(joint if k == 0 else joint[::-1]))
    return out


def stack(plan):
    """The brick stack over the north-west part, with the walls beside it that carry slopes."""
    v = plan["stack"]
    out = [(b["s"], b["u"], b["z"], b["what"]) for b in v["boxes"]]
    north = Side(*v["north"]["side"])
    for a in v["north"]["at"]:
        out.append(north.box(a, (0, v["north"]["deep"]), v["north"]["z"], None))
        out.append(
            north.box(a, (v["north"]["deep"], v["north"]["deep"] + 0.1), v["north"]["z"], "dark")
        )
    return out


def slopes(plan):
    """The parapets that fall from the stack, each a wedge of brick under a pale cap."""
    out = {"orange": [], "pale_coping": []}
    for v in plan["stack"]["slopes"]:
        side, (x0, z0), (x1, z1), foot, cap = Side(*v["side"]), *v["top"], v["foot"], v["cap"]
        face, turn = v["side"][0], 1 if v["side"][1] in (90, 180) else -1
        a = side.a(v["wide"])
        path = [side.line.at(a[0]), side.line.at(a[1])]
        ring = [
            ((x - face) * turn, z)
            for x, z in ((x0, foot), (x1, foot), (x1, z1 - cap), (x0, z0 - cap))
        ]
        out["orange"] += blocks.strip(path, ring if x1 * turn > x0 * turn else ring[::-1])
        b = side.a((v["wide"][0] - v["over"][0], v["wide"][1] + v["over"][1]))
        ring = [
            ((x - face) * turn, z) for x, z in ((x0, z0 - cap), (x1, z1 - cap), (x1, z1), (x0, z0))
        ]
        path = [side.line.at(b[0]), side.line.at(b[1])]
        out["pale_coping"] += blocks.strip(path, ring if x1 * turn > x0 * turn else ring[::-1])
    return out


def art(plan):
    """The column of twisted white shapes with dark backs on the stack's south side, and the white
    pieces round its corner."""
    v, out = plan["art"], {"white": [], "dark": []}
    side, (z0, z1), n = Side(*v["side"]), v["z"], v["count"]
    a0, a1 = side.a(v["at"])
    high, c = (z1 - z0) / n, (a0 + a1) / 2
    for k in range(n):
        low, way = z0 + k * high, 1 if k % 2 else -1
        for key, turn, half, d, gap in (
            ("white", way, 0.12, 0.06, 0.04),
            ("dark", -way, 0.15, 0.03, 0.06),
        ):
            lean = turn * ((a1 - a0) / 2 - half)
            ring = [
                (c - lean - half, low + gap),
                (c - lean + half, low + gap),
                (c + lean + half, low + high - gap),
                (c + lean - half, low + high - gap),
            ]
            front = [(*side.line.at(a, -d), z) for a, z in ring]
            back = [(*side.line.at(a, 0.01), z) for a, z in ring]
            rim = [[back[j - 1], back[j], front[j], front[j - 1]] for j in range(4)]
            out[key] += [front, back[::-1], *rim]
    return out


def bays(plan):
    """The two glazed corners: sheets of glass between beige panels, a step behind their posts."""
    v, out = plan["bay"], []
    south = Side(v["face"], 270)
    for b in plan["bays"]:
        flank = Side(*b["side"])
        outer = b["side"][0]  # the free corner
        way = 1 if outer < sum(b["u"]) / 2 else -1
        for what, z0, z1 in v["levels"]:
            out.append((b["s"], b["u"], (z0, z1), what))
            if what != "glass":
                continue
            for side, a in ((south, b["u"]), (flank, b["s"])):
                out.append(side.box(a, (0, v["deep"]), (z0, z1), None))
        for what, z0, z1 in v["levels"]:
            if what != "glass":
                continue
            p, d = v["post"], v["deep"] - 0.016
            posts = [((v["face"], v["face"] + p), sorted((outer, outer + way * p)))]
            joint = b["u"][1] if way > 0 else b["u"][0]
            posts.append(
                ((v["face"] + 0.016, v["face"] + v["deep"]), sorted((joint, joint - way * p)))
            )
            posts.append(
                ((b["s"][1] - p, b["s"][1]), sorted((outer + 0.016 * way, outer + way * v["deep"])))
            )
            out += [(*q, (z0, z1), "frame") for q in posts]
            for z in ((z0, z0 + v["rail"]), (z1 - v["rail"], z1)):
                out.append(
                    south.box((b["u"][0], b["u"][1]), (v["deep"] - d, v["deep"]), z, "frame")
                )
                out.append(flank.box(b["s"], (v["deep"] - d, v["deep"]), z, "frame"))
    return out


def north_door(plan):
    """The glazed stair front beside the north end: panels, dark glass, and the aluminium door."""
    v = plan["north_door"]
    side, a, d, e = side_of(v), v["at"], v["deep"], v["edge"]
    top, (g0, g1), (z0, z1) = plan["copings"]["main"]["z"][0], v["glass"], v["door"]
    out = [side.box(a, (0, d), (z0, top), None), side.box(a, (0.03, d + 0.1), (z1, top), "cream")]
    out.append(side.box(a, (0.03, d), (g0, g1), None))
    out.append(side.box(a, (d, d + 0.1), (g0, g1), "glass"))
    for z in ((g0, g0 + e), (g1 - e, g1)):
        out.append(side.box(a, (d - 0.04, d + 0.1), z, "frame"))
    middle = (a[0] + a[1]) / 2
    for x in ((a[0], a[0] + e), (middle - e / 2, middle + e / 2), (a[1] - e, a[1])):
        out.append(side.box(x, (d - 0.04, d + 0.1), (g0, g1), "frame"))
    out.append(side.box(a, (d - 0.04, d + 0.1), (z0, z1), "alloy"))
    stops = [a[0], a[0] + v["side"], a[0] + v["side"] + v["leaf"], a[0] + v["side"] + 2 * v["leaf"]]
    for x0, x1 in zip(stops, stops[1:], strict=False):
        for low, high in ((z0 + 0.12, v["bar"] - e), (v["bar"] + e, z1 - e)):
            hole = (x0 + e, x1 - e)
            out.append(side.box(hole, (d - 0.04, d), (low, high), None))
            out.append(side.box(hole, (d, d + 0.1), (low, high), "glass"))
    return out


def openings(plan):
    """Everything that is cut into the walls, and what is flush with them."""
    size, out = plan["window"], []
    for side, w, level in windows(plan):
        out += slots.opening(side, w, level, size)
    for w in plan["doors"]["at"]:
        out += slots.door(side_of(w), w, plan["doors"])
    for at in plan["sash"]["at"]:
        out += slots.sash(side_of(plan["sash"]), at, plan["sash"])
    return [*out, *strips(plan)]


def strips(plan):
    """The thin white line at the heads of the ground floor's windows, on the fins between them."""
    v, wall = plan["head_strips"], plan["walls"][0]
    side, out = side_of(wall), []
    taken = [w["at"] for w in [*wall["lower"][1], *plan["doors"]["at"][:3]]]
    for a0, a1 in v["runs"]:
        x = a0
        for b0, b1 in [*sorted(t for t in taken if a0 < t[1] and t[0] < a1), (a1, a1)]:
            if b0 - x > 0.02:
                out.append(side.box((x, b0), (0, 0.02), (v["z"] - v["high"], v["z"]), "seal"))
            x = max(x, b1)
    return out


def zone_box(z):
    return z["s"], z["u"], z["z"]


def zone_door(v):
    """A plain steel door, where one must be though no photograph shows it."""
    side, a, z = side_of(v), v["at"], v["z"]
    lined = (a[0] + 0.05, a[1] - 0.05), (z[0], z[1] - 0.05)
    return [side.box(a, (0, 0.05), z, None), side.box(a, (0.05, 0.15), z, "frame"),
            side.box(lined[0], (0.05, 0.09), lined[1], None),
            side.box(lined[0], (0.09, 0.15), lined[1], "door"),
            side.box(a, (0, 0.15), (z[0] - 0.05, z[0]), "sill")]  # fmt: skip


def outside(z):
    """Air round a zone: what is left of any boxes is only what lies in it."""
    out, whole = [], [(-FAR, FAR), (-FAR, FAR), (0.0, 3 * FAR)]
    for k, (low, high) in enumerate(zone_box(z)):
        for span in ((whole[k][0], low), (high, whole[k][1])):
            out.append((*whole[:k], span, *whole[k + 1 :], None))
    return out


def carved(plan):
    """The boxes of everything, and of each hidden zone's door."""
    return [*bodies(plan), *stack(plan), *bays(plan), *north_door(plan), *openings(plan)]


def solids(plan):
    """What stands in the openings and on the walls."""
    size, v = plan["window"], plan["grille"]
    out = [slots.sill(side, w, level, size) for side, w, level in windows(plan)]
    out += [
        slots.louvre(side, w, level, size, v) for side, w, level in windows(plan) if w.get("louvre")
    ]
    out += [louvres.on_wall(side_of(g), g, v) for g in plan["grilles"]]
    out += [{b["what"]: slots.fitting(side_of(b), b)} for b in plan["boxes"]]
    out.append(
        {"roof": blocks.loop(plan["cant"]["ring"], [tuple(p) for p in plan["cant"]["profile"]])}
    )
    out += [slopes(plan), art(plan)]
    for p in plan["pipes"]:
        skin, ends = lowroof.pipe([tuple(q) for q in p["points"]], p["radius"], 12)
        out.append({"round white": skin, "white": ends})
    return louvres.merged(*out)


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...]"""
    boxes = carved(plan)
    gaps = [(*zone_box(z), None) for z in plan["zones"]]
    whole = louvres.merged(shell([*boxes, *gaps]), solids(plan))
    out = [("_walls", list(whole.items()), [])]
    for z in plan["zones"]:
        door = zone_door(z["door"]) if "door" in z else []
        made = shell([*boxes, *door, *outside(z)])
        out.append((f"_{z['name']}_UNVERIFIED", list(made.items()), []))
    return out
