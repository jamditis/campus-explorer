"""The solid parts of the railway's bridge over Clove Road as plain boxes in the bridge's own frame:
`u` along the abutments (east), `v` along the tracks (north). Pure geometry, no Blender; tested."""

LEAF = 0.03  # metres: a girder's web and flanges, thick enough to be seen from the street


def boxes(p):
    """The plain boxes of the bridge as (part, u0, u1, v0, v1, z0, z1), `part` `concrete`,
    `gravel` or `steel`."""
    u0, u1 = p["deck_u"]
    v0, v1 = p["deck_v"]
    top, slab, seat = p["top"], p["slab"], p["seat"]
    out = [("concrete", u0, u1, v0, v1, top - slab, top)]
    e0, e1, etop = p["ledge"]
    out.append(("concrete", e0, e1, v0, v1, etop - 0.25, etop))
    for k0, k1, ktop in p["kerbs"]:
        out.append(("concrete", k0, k1, v0, v1, top, ktop))
    g0, g1, gtop = p["gravel"]  # between the kerb and the bed of the tracks
    out.append(("gravel", g0, g1, v0, v1, top - 0.05, gtop))
    n, wide = p["girders"], p["flange"]
    for i in range(n):  # an I-beam: web and lower flange, the upper one lies in the slab
        u = u0 + wide + (u1 - u0 - 2 * wide) * i / (n - 1)
        out.append(("steel", u - LEAF / 2, u + LEAF / 2, v0, v1, seat, top - slab))
        out.append(("steel", u - wide / 2, u + wide / 2, v0, v1, seat, seat + LEAF))
    for face, back, end in p["abutments"]:  # from the street's side to the earth's
        a0, a1 = p["abutment_u"]
        lo, hi = sorted((face, end))
        out.append(("concrete", a0, a1, lo, hi, p["foot"], seat))
        lo, hi = sorted((back, end))
        out.append(("concrete", a0, a1, lo, hi, seat, top - 0.02))
    for a0, a1, lo, hi, high in p["cheeks"]:  # beside an abutment, where the wing wall begins
        out.append(("concrete", a0, a1, lo, hi, p["foot"], high))
    return out
