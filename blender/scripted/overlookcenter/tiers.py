"""The three stepped tiers south of the tower: ribbon windows between buff bands, a skirt of
standing seam metal round each flat roof. The north and north-east sides, which no photograph
shows, are blocks of their own. Pure."""

from facade import blocks, ribbons, skirt
from facade.relief import merged

INSIDE = (14.0, 4.0)  # where the cut between the two blocks of a tier ends inside the building


def outline(t, wall=True):
    """The outline of a tier at its wall, or at the lip of its skirt."""
    ring = ribbons.corners([tuple(line) for line in t["lip"]])
    return blocks.drawn_in(ring, t["inset"]) if wall else ring


def halves(t):
    """[(label, ring, the sides that show)]: the south block and, where there is one, the north
    block, which meet inside the building."""
    ring, k = outline(t), t["south"]
    if k + 1 >= len(ring):
        return [("", ring, list(range(k)))]
    cut, top = INSIDE, (INSIDE[0], ring[0][1])
    north = [cut, *ring[k:], top]
    return [
        ("", [*ring[: k + 1], cut, top], list(range(k))),
        ("_north_UNVERIFIED", north, list(range(1, len(north) - 2))),
    ]


def storeys(ring, sides, sills, heights, n, whole=None):
    """Bands, glass and frames over each other: [(material, faces)]. `heights` are the foot of the
    lowest band, the level of the soffit and of the roof; `whole` has the bends of the outline
    that `ring` is cut from. On the sides `n["bare"]` metal rises to the lowest windows instead of a
    band."""
    foot, soffit, top = heights
    out, skins, known = [], [], whole or ribbons.bends(ring)
    bare = n.get("bare", {})
    for i, sill in enumerate(sills):
        if i == 0:
            low = blocks.drawn_in(ring, [bare.get(k, 0.0) for k in range(len(ring))])
            shown = [k for k in sides if k not in bare]
            skins.append(ribbons.band(low, (foot, sill), shown, n))
        else:
            skins.append(ribbons.band(ring, (sill - n["band"], sill), sides, n))
        head = sills[i + 1] - n["band"] if i + 1 < len(sills) else soffit
        for k in sides:
            use = n | n.get("last", {}) if i + 1 == len(sills) else n
            out += ribbons.frames(ring, k, (sill, head), use, None, known)
    vents, behind = [], []
    for k, a, z in n.get("vents", ()):
        vents += vent(ring, k, a, z)
        behind += ribbons.bar(
            ribbons.side(ring, k)[0],
            (a[0] + 0.05, a[1] - 0.05),
            (-0.013, 0.05),
            (z[0] + 0.05, z[1] - 0.05),
        )
    glass = ribbons.core(ring, (sills[0] - 0.4, soffit + 0.3), n["back"], sides)
    lid = blocks.shell(ring, soffit - 0.03, top)
    deck = [("wall", lid["wall"]), (n["roof"], lid["dark"])]
    made = merged(*skins)
    return [
        *made.items(),
        ("glass", [f for faces in glass.values() for f in faces]),
        ("frame", out),
        ("louvre", vents),
        ("dark", behind),
        *deck,
    ]


def vent(ring, k, a, z):
    """A small framed grille of level slats on a band."""
    line, _ = ribbons.side(ring, k)
    (a0, a1), (z0, z1), w = a, z, 0.09
    out = ribbons.bar(line, a, (-0.03, 0.05), (z0, z0 + w))
    out += ribbons.bar(line, a, (-0.03, 0.05), (z1 - w, z1))
    for x in (a0, a1 - w):
        out += ribbons.bar(line, (x, x + w), (-0.03, 0.05), (z0 + w, z1 - w))
    for i in range(4):
        h = z0 + w + (i + 0.5) * (z1 - z0 - 2 * w) / 4
        out += ribbons.bar(line, (a0 + 0.05, a1 - 0.05), (-0.028, 0.05), (h - 0.022, h + 0.022))
    return out


def parts(plan):
    made = []
    for t in plan["tiers"]:
        n = plan["window"] | {"roof": "deck"}
        label = "_tier_" + t["name"]
        ring = outline(t)
        bends = ribbons.bends(ring) | dict.fromkeys(  # both ends run on into a slab of the tower
            tuple(round(c, 4) for c in ring[k]) for k in (0, -1)
        )
        for more, ring, sides in halves(t):
            n["vents"] = [] if more else t.get("vents", [])
            n["bare"] = dict.fromkeys((0, 1), plan["foot"]["sunk"]) if t["on"] and not more else {}
            made.append(
                (
                    label + more,
                    storeys(ring, sides, t["sills"], t["heights"], n, bends),
                    [],
                )
            )
        lip = outline(t, wall=False)
        ends = lip[:-1] if len(lip) > 6 else lip
        ends = [*ends[:-1], (ends[-1][0] - (1.6 if len(lip) > 6 else 0.0), ends[-1][1])]
        roof = skirt.skirt(ends, t["z"], plan["skirt"])
        roof["wall"] = roof.pop("rim")
        made.append((label + "_skirt", list(roof.items()), []))
        if t["on"]:
            made.append((label + "_ledge", [("fascia", ledge(t, plan))], []))
    return made


def ledge(t, plan):
    """The trim under the lowest windows on the two sides where the wall stands over the wall of
    the tier below: there the skirt below rises up to the glass."""
    d, (low, high) = plan["foot"]["ledge"]
    ring, foot, out = outline(t), t["sills"][0], []
    for k in (0, 1):
        line, long = ribbons.side(ring, k)
        cut = (ribbons.turn(ring, k) if k else 0.0, ribbons.turn(ring, k + 1))
        out += ribbons.bar(line, (0.0 if k else 0.04, long), d, (foot + low, foot + high), cut)
    return out
