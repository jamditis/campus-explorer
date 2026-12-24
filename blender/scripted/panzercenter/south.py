"""The south building: white stucco walls under a low gable of dark red sheet metal with a raised
ridge. Pure; `parts` as in front.py, the numbers are in south.json."""

from facade import seams
from facade.masonry import block
from facade.mass import Mass, extruded


def _roof(p):
    r, m, g = p["roof"], p["monitor"], p["seams"]
    (u0, u1), (a, b), z, t = r["u"], m["u"], r["z"], r["thick"]
    middle = (a + b) / 2

    def h(u):
        return z + r["slope"] * min(u - u0, u1 - u)

    section = [(u0, z - t), (middle, h(a) - t), (u1, z - t), (u1, z), (b, h(b)), (a, h(a)), (u0, z)]
    sides, ends = extruded(section, r["s"])
    s0, s1 = r["s"]
    slopes = [
        [(s1, u0, z), (s0, u0, z), (s0, a, h(a)), (s1, a, h(a))][::-1],
        [(s0, u1, z), (s1, u1, z), (s1, b, h(b)), (s0, b, h(b))][::-1],
    ]
    ribs = [f for t in slopes for f in seams.ribs(t, g["pitch"], g["wide"], g["high"], g["short"])]
    return [
        ("soffit", sides[:2]), ("fascia", [sides[2], sides[6], *ends]),
        ("sheet", [*sides[3:6], *ribs]),
    ]  # fmt: skip


def _monitor(p):
    """The raised ridge: sheet metal walls and a small roof of its own, the south end white."""
    m, c = p["monitor"], p["monitor"]["cover"]
    (a, b), (s0, s1) = m["u"], m["s"]
    middle, e, t = (a + b) / 2, c["out"], c["thick"]
    body = [
        (a, m["foot"]),
        (b, m["foot"]),
        (b, m["eave"] - 0.03),
        (middle, m["ridge"] - 0.03),
        (a, m["eave"] - 0.03),
    ]
    walls, (south, north) = extruded(body, (s0, s1))
    top = [(b + e, m["eave"]), (middle, m["ridge"]), (a - e, m["eave"])]
    sides, ends = extruded([*((u, z - t) for u, z in reversed(top)), *top], (s0 - e, s1))
    return [
        ("sheet", [*walls, *sides[3:5], north]),
        ("white_wall", [south]),
        ("fascia", [*sides[:3], sides[5], *ends]),
    ]


def _walls(p):
    w, r, n, g = p["walls"], p["roof"], p["windows"], p["g"]
    m, sills = Mass(w["s"], w["u"], w["z"]), []
    for s in n["s"]:
        ends, sill = (s - n["wide"] / 2, s + n["wide"] / 2), n["sill"]
        m.window("east", ends, n["z"], g, (s,))
        a = m.a("east", ends[0] - sill["wider"], ends[1] + sill["wider"])
        z = n["z"][0]
        sills += block(
            m.line("east"), a, (-sill["out"], g["back"] + 0.02), (z - sill["high"], z + 0.017)
        )
    (u0, u1), foot = w["u"], w["z"][1]
    top = [
        (u, r["z"] + r["slope"] * min(u - r["u"][0], r["u"][1] - u) - 0.1)
        for u in (u1, *p["monitor"]["u"][::-1], u0)
    ]
    sides, ends = extruded([(u0, foot), (u1, foot), *top], w["s"])
    pieces = m.faces("white_wall", "white_wall")
    return [*pieces.items(), ("white_wall", [*sides, *ends, *sills])]


def parts(p):
    return [
        ("_roof", _roof(p), []),
        ("_ridge_monitor", _monitor(p), []),
        ("_walls_UNVERIFIED", _walls(p), []),
    ]
