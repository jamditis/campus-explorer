"""The pergola before the entrance of Dinallo Heights: white piers on tan bases with lanterns, red
posts and beams on them, and red rafters across the beams with ends cut aslant. Pure.

Beams and piers run along s, rafters along u; the street is toward -u.
"""

from facade import blocks

from . import lamps

EAST = 0  # the side of a box that faces the street


def parts(plan):
    piers = {"wall": [], "tan": [], "beam": []}
    lights = {}
    for one in plan["piers"]:
        for key, faces in pier(one, plan["pier"]).items():
            piers[key] += faces
        if one.get("lantern"):
            line, long = blocks.side(square(one), EAST)
            for key, faces in lamps.lantern(line, long / 2, plan["lantern"]):
                lights.setdefault(key, []).extend(faces)
    wood = [f for beam in plan["beams"] for f in bar(*beam, plan["beam"], along="s")]
    r = plan["rafters"]
    for k in range(r["count"]):
        s = r["first"] + k * r["step"]
        u = r["u"] if s < r["tower"]["from"] else (r["u"][0], r["tower"]["u"])
        wood += bar(u, s, r, along="u", square_end=s >= r["tower"]["from"])
    return [
        ("_piers", [*piers.items()], []),
        ("_beams", [("beam", wood)], []),
        ("_lanterns", [*lights.items()], []),
    ]


def square(one, wider=0.0):
    (s0, s1), (u0, u1), e = one["s"], one["u"], wider
    return [(s0 - e, u0 - e), (s1 + e, u0 - e), (s1 + e, u1 + e), (s0 - e, u1 + e)]


def pier(one, n):
    """A square shaft with its base, its cap and the post on it."""
    foot, base, cap, top, beam = n["z"]
    post = n["post"] / 2
    s, u = (sum(one[k]) / 2 for k in "su")

    def solid(ring, z0, z1):
        return [*blocks.shell(ring, z0, z1)["wall"], [(*p, z1) for p in ring]]

    return {
        "tan": solid(square(one, n["base_wider"]), foot, base),
        "wall": [
            *solid(square(one), base - 0.02, cap + 0.02),
            *solid(square(one, n["cap_wider"]), cap, top),
        ],
        "beam": blocks.box((s - post, s + post), (u - post, u + post), (top - 0.01, beam + 0.02)),
    }


def bar(span, middle, n, along, square_end=False):
    """A beam between two ends whose undersides are cut back by `slant`."""
    (a, b), (z0, z1), half = span, n["z"], n["wide"] / 2
    cut = 0.0 if square_end else n["slant"]
    section = [(a, z1), (a + n["slant"], z0), (b - cut, z0), (b, z1)]
    near, far = ([(v, middle + e, z) for v, z in section] for e in (-half, half))
    faces = [near, far[::-1]]
    faces += [[near[i], far[i], far[(i + 1) % 4], near[(i + 1) % 4]] for i in range(4)]
    if along == "u":  # s and u change places, which turns every face about
        faces = [[(y, x, z) for x, y, z in reversed(ring)] for ring in faces]
    return faces
