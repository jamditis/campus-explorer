"""The Great Notch Yard House: one storey of brick with a pale band under a hipped sheet metal roof
whose ridge ends in small gablets, and a cross gable toward the yard. Pure; s runs along the
south-west wall, u into the building, z is NAVD88; a side is `front` (toward -u), `right` (+s),
`back` (+u) or `left` (-s)."""

from facade import blocks, flatroof, gabled, lowroof, metalroof, relief, seams
from facade.mass import Mass

SIDES = {"front": "east", "right": "north", "back": "west", "left": "south"}


def planes(r):
    """The faces of the main roof: {"slopes": front, back, left hip, right hip; "gablets": the two
    upright triangles}. `lip` is the outline of the eaves (s0, s1, u0, u1) at `eave`; the ridge
    lies at `u` and `top`; the gablets stand at `ends`, each with the height of its foot."""
    (s0, s1, u0, u1), e, u, top = r["lip"], r["eave"], r["ridge"], r["top"]
    (a, ha), (b, hb) = r["ends"]

    def on(h):
        """The u of the front and of the back slope at a height."""
        t = (h - e) / (top - e)
        return u0 + t * (u - u0), u1 - t * (u1 - u)

    (fa, ba), (fb, bb) = on(ha), on(hb)
    front = [(s0, u0, e), (s1, u0, e), (b, fb, hb), (b, u, top), (a, u, top), (a, fa, ha)]
    back = [(s1, u1, e), (s0, u1, e), (a, ba, ha), (a, u, top), (b, u, top), (b, bb, hb)]
    left = [(s0, u1, e), (s0, u0, e), (a, fa, ha), (a, ba, ha)]
    right = [(s1, u0, e), (s1, u1, e), (b, bb, hb), (b, fb, hb)]
    gablets = [[(a, ba, ha), (a, fa, ha), (a, u, top)], [(b, fb, hb), (b, bb, hb), (b, u, top)]]
    return {"slopes": [front, back, left, right], "gablets": gablets}


def main_roof(r):
    made = planes(r)
    slopes, gablets = made["slopes"], made["gablets"]
    z = r["eave"] - r["deep"]
    sides, _ = lowroof.body([*slopes, *gablets], z)
    s0, s1, u0, u1 = r["lip"]
    floor = [[(s0, u0, z), (s0, u1, z), (s1, u1, z), (s1, u0, z)]]  # in one piece, not a face each
    n = r["sheet"]
    ribs = [f for p in slopes for f in seams.ribs(p, n["pitch"], n["rib"], n["high"], 0.03)]
    # the caps on the hips, on the ridge and the raked edges before the gablets
    lines = []
    for k, i in ((2, 1), (2, 0), (3, 0), (3, 1)):
        ring = slopes[k]
        lines.append((ring[1], ring[2]) if i else (ring[0], ring[3]))
    caps = [f for p, q in lines for f in metalroof.cap(p, q, 0.22, 0.05, past=(-0.05, 0.05))]
    (a, _), (b, _) = r["ends"]
    ridge = (a - 0.2, r["ridge"], r["top"]), (b + 0.2, r["ridge"], r["top"])
    caps += metalroof.cap(*ridge, 0.26, 0.06)
    rakes = []
    for (s, foot), way in zip(r["ends"], (-1, 1), strict=True):
        rakes += rake(r, sorted((s - way * 0.12, s + way * 0.3)), foot - 0.35)
    red = [*slopes, *ribs, *caps, *rakes]
    return {"red": red, "trim": sides, "soffit": floor, "brick": gablets}


def rake(r, s, foot):
    """The roof's edge that stands out before a gablet: an inverted V on both slopes."""
    (_, _, u0, u1), e, u, top = r["lip"], r["eave"], r["ridge"], r["top"]
    t = (foot - e) / (top - e)
    line = [(u0 + t * (u - u0), foot), (u, top), (u1 - t * (u1 - u), foot)]
    section = [*[(p, z - 0.14) for p, z in line], *[(p, z + 0.03) for p, z in line[::-1]]]
    sides, ends = gabled.bar(section, s)
    return [*sides, *ends]


def cross_roof(r, c):
    """The gable toward the yard: a sheet in two slopes on a solid with an upright face at `wall`,
    over the bay's walls. It runs into the main roof under the ridge."""
    (a, b), m, e, top = c["lip"], c["ridge"], r["eave"], r["top"]
    deep, n, line = 0.16, r["sheet"], [(a, e), (m, top), (b, e)]
    solid = [(a + 0.35, e - 0.1), (b - 0.35, e - 0.1), (m, top - 0.12 - 0.35 * 0.65)]
    face = [[(s, u, z) for s, z in solid] for u in (r["ridge"] + 0.3, c["wall"])]
    core = [face[0], face[1][::-1]]
    core += [[face[0][i], face[1][i], face[1][i - 2], face[0][i - 2]] for i in range(3)]
    ring = [*[(s, z - deep) for s, z in line], *[(s, z) for s, z in line[::-1]]]
    ends = [[(s, u, z) for s, z in ring] for u in (r["ridge"] + 0.1, c["front"])]
    count = len(ring)
    skin = [
        [ends[0][i], ends[0][(i + 1) % count], ends[1][(i + 1) % count], ends[1][i]]
        for i in range(count)
    ]
    skin = metalroof._oriented([*skin, ends[0][::-1], ends[1]])
    slopes = [f for f in skin if _slope(f) and min(p[2] for p in f) > e - 0.01]
    seen = [_seen(p, r) for p in slopes]
    ribs = [f for p in seen for f in seams.ribs(p, n["pitch"], n["rib"], n["high"], 0.03)]
    head = metalroof.cap((m, r["ridge"] + 0.2, top), (m, c["front"] + 0.02, top), 0.26, 0.05)
    return {"red": [*skin, *ribs, *head], "brick": metalroof._oriented(core)}


def _slope(ring):
    return len({round(p[2], 3) for p in ring}) == 2 and len({round(p[0], 3) for p in ring}) == 2


def _seen(ring, r):
    """A slope of the cross gable without what lies under the main roof: cut along the valley."""
    (_, _, _, u1), e, u, top = r["lip"], r["eave"], r["ridge"], r["top"]
    far = max(p[1] for p in ring)
    low, high = min(ring, key=lambda p: p[2]), max(ring, key=lambda p: p[2])
    valley = (low[0], u1, e), (high[0], u + 0.05, top)
    out = [valley[0], (low[0], far, e), (high[0], far, top), valley[1]]
    return out if low[0] < high[0] else out[::-1]


def walls(b, kinds):
    """One block of brick with its openings and the band, which stands out by a centimetre."""
    body = Mass(b["s"], b["u"], b["z"])
    for side in b.get("band", []):
        along = b["s"] if side in ("front", "back") else b["u"]
        body.patch(SIDES[side], (along[0] + 0.02, along[1] - 0.02), b["bands"], -0.012, "band")
    for side, along, z in b.get("lintels", []):
        body.patch(SIDES[side], along, z, -0.012, "band")
    for o in b.get("openings", []):
        g = kinds[o["kind"]]
        for at in o["at"]:
            if g["what"] == "door":
                door(body, SIDES[o["side"]], at, g)
            else:
                posts = [at[0] + (at[1] - at[0]) * i / g["n"] for i in range(1, g["n"])]
                body.window(SIDES[o["side"]], at, g["z"], g, posts, ())
    return body.faces("brick", "soffit")


def door(body, side, at, g):
    (a0, a1), (z0, z1) = at, g["z"]
    body.patch(side, at, (z0, z1), g["back"], "frame")
    wide = (a1 - a0 - 0.12) / g["count"]
    for i in range(g["count"]):
        low = a0 + 0.06 + i * wide
        leaf, light = (low + 0.006, low + wide - 0.006), (low + 0.2, low + wide - 0.2)
        body.patch(side, leaf, (z0 + 0.01, z1 - 0.06), g["back"] + 0.04, "door")
        body.patch(side, light, (z0 + 1.0, z1 - 0.3), g["back"] + 0.07, "glass")


def parts(plan):
    """[(label, [(material, faces)], rods)]"""
    made = {}
    for b in plan["walls"]:
        made.setdefault(b["label"], []).append(walls(b, plan["kinds"]))
    made["_roof"] = [main_roof(plan["roof"]), cross_roof(plan["roof"], plan["cross"])]
    fittings = {"trim": []}
    for g in plan["gutters"]:
        fittings["trim"] += gabled.gutter(g["u"], g["s"], g["z"], g["wide"], g["way"])
    for what, s, u, z in plan["boxes"]:
        fittings.setdefault(what, []).extend(blocks.box(s, u, z))
    for s, u, deck, top, radius in plan["vents"]:
        fittings.setdefault("vent", []).extend(flatroof.vent((s, u), deck, top, radius))
    made["_fittings"] = [fittings]
    for label, what, s, u, z in plan["pieces"]:
        made.setdefault(label, []).append({what: blocks.box(s, u, z)})
    made["_foot"] = [{"concrete": [f for n in plan["foot"] for f in blocks.box(*n)]}]
    merged = ((label, relief.merged(*several)) for label, several in made.items())
    return [(label, [(k, f) for k, f in faces.items() if f], []) for label, faces in merged]
