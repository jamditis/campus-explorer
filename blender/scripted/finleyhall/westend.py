"""Finley Hall's west end: the brick wall with its blank white panel, and the low block before it.
Pure: boxes for facade/carved.py."""

from facade.carved import Side


def wall(plan):
    """What is set into the end wall and stands out of it."""
    v, side = plan["west"], Side(plan["ends"]["west"][1], 90)
    foot, out = plan["foot"], []
    u0, u1, z1 = v["base"]
    out.append(side.box((u0, u1), (-0.02, 0.2), (foot, z1), "concrete"))
    a, b, z1 = v["stub"]
    out.append(side.box((a, b), (-0.05, 0.2), (foot, z1), "terrazzo"))
    a, b, z0, z1 = v["panel"]
    out.append(side.box((a, b), (0.0, 0.03), (z0, z1), None))
    out.append(side.box((a, b), (0.03, 0.2), (z0, z1), "white_panel"))
    out.append(side.box((a - 0.02, b + 0.02), (-0.03, 0.2), (z0 - 0.05, z0), "edge"))
    return out


def block(plan):
    """The low block with its own flat roof: brick, a concrete pier in the corner and a tall
    white panel that looks north."""
    v, foot = plan["block"], plan["foot"]
    (s0, s1), (u0, u1), (w0, w1), rim = v["s"], v["u"], v["wall"], v["rim"]
    n0, n1 = v["wall_u"]
    low = v["slab"][0]
    out = [((s0, w1), (n0, n1), (foot, low), "brick")]
    for z0, z1, i in (*v["edge"], v["slab"]):
        key = "concrete" if [z0, z1, i] == v["slab"] else "edge"
        out.append(((s0, s1 - i), (u0 + i, u1 - i), (z0, z1), key))
    top = v["edge"][0][1]
    inner = (s0, s1 - rim), (u0 + rim, u1 - rim)
    out += [(*inner, (v["roof"] - 0.12, v["roof"]), "roof"), (*inner, (v["roof"], top), None)]
    # the north side
    p0, p1 = v["pier"]
    out.append(((s0, p1), (n0 - 0.02, n0 + 0.3), (foot, low), "concrete"))
    z0, z1 = v["panel"]
    out.append(((p1, w0), (n0, n0 + v["set_back"]), (z0, low), None))
    out.append(((p1, w0), (n0 + v["set_back"], n0 + 0.4), (z0, z1), "white_panel"))
    out.append(((p1, w0), (n0 - 0.03, n0 + 0.4), (z0 - 0.05, z0), "edge"))
    # the feet in washed concrete
    out.append(((w1 - 0.1, w1 + 0.02), (n0, v["foot_to"]), (foot, v["foot_top"]), "concrete"))
    a, b, z1 = v["stub"]
    out.append(((a, b), (n0 - 0.04, n0 + 0.2), (foot, z1), "terrazzo"))
    return out
