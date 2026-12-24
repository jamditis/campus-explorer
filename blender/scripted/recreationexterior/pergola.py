"""The pergola along the south glass: white square piers with caps and plinths, on each a stub
post between two cross beams, rafters along the wall and boards across them. Pure; the frame is the
tower's."""

from facade import blocks


def parts(plan):
    return [
        ("_piers", _piers(plan), []),
        ("_frame", _frame(plan), []),
        ("_boards", [("board", _boards(plan))], []),
    ]


def _square(s, u, x, y, z):
    return blocks.box((s - x, s + x), (u - y, u + y), z)


def _piers(plan):
    n, wall, trim = plan["piers"], [], []
    (p, top), h, (c, z0, z1) = n["plinth"], n["shaft"], n["cap"]
    for u in n["u"]:
        trim += _square(n["s"], u, p, p, (n["foot"], top))
        wall += _square(n["s"], u, h, h, (top - 0.05, z0 + 0.05))
        trim += _square(n["s"], u, c, c, (z0, z1))
    return [("wall", wall), ("trim", trim)]


def beam(foot, top, across, z, along_s):
    """A beam whose ends slope from the length `foot` below to the length `top` above."""
    (c0, c1), (z0, z1) = across, z
    low = [(foot[0], c0, z0), (foot[1], c0, z0), (foot[1], c1, z0), (foot[0], c1, z0)]
    high = [(top[0], c0, z1), (top[1], c0, z1), (top[1], c1, z1), (top[0], c1, z1)]
    sides = [[low[i], low[(i + 1) % 4], high[(i + 1) % 4], high[i]] for i in range(4)]
    faces = [*sides, low[::-1], high]
    return faces if along_s else [[(b, a, h) for a, b, h in reversed(ring)] for ring in faces]


def _frame(plan):
    n, p, b, r = plan["piers"], plan["post"], plan["beam"], plan["rafters"]
    posts, beams = [], []
    for u in n["u"]:
        posts += _square(n["s"], u, *p["half"], p["z"])
        for near, far in (b["off"], [-v for v in reversed(b["off"])]):
            posts += beam(b["foot"], b["top"], (u + near, u + far), b["z"], True)
    (s0, s1), h = r["s"], r["wide"] / 2
    for k in range(r["count"]):
        s = s0 + (s1 - s0) * k / (r["count"] - 1)
        beams += beam(r["foot"], r["top"], (s - h, s + h), r["z"], False)
    return [("trim", posts), ("rafter", beams)]


def _boards(plan):
    n, out = plan["boards"], []
    (u0, u1), count = n["u"], round((n["u"][1] - n["u"][0]) / n["pitch"])
    for k in range(count + 1):
        u = u0 + (u1 - u0) * k / count
        out += blocks.box(n["s"], (u - n["wide"] / 2, u + n["wide"] / 2), n["z"])
    return out
