"""The low block in the north-west: smooth white panels under a roof that sags between its ends, so
its red edge follows the sag. Pure; `parts` as in slab.py, the numbers are in northwest.json."""

from itertools import pairwise

from facade.mass import Mass

from . import walls


def across(section, u):
    """A closed bar along u over stations (s, low, high) from north to south: (top, underside, the
    four sides)."""
    (u0, u1), top, under, sides = u, [], [], []
    for (s0, b0, t0), (s1, b1, t1) in pairwise(section):
        top.append([(s0, u0, t0), (s1, u0, t1), (s1, u1, t1), (s0, u1, t0)])
        under.append([(s0, u0, b0), (s0, u1, b0), (s1, u1, b1), (s1, u0, b1)])
        sides.append([(s0, u0, b0), (s1, u0, b1), (s1, u0, t1), (s0, u0, t0)])
        sides.append([(s1, u1, b1), (s0, u1, b0), (s0, u1, t0), (s1, u1, t1)])
    (s, b, t), (r, c, h) = section[0], section[-1]
    sides.append([(s, u1, b), (s, u0, b), (s, u0, t), (s, u1, t)])
    sides.append([(r, u0, c), (r, u1, c), (r, u1, h), (r, u0, h)])
    return top, under, sides


def _joints(m, end, joints):
    """The seams between the panels: shallow grooves in the wall."""
    for j in joints:
        (p0, p1), (z0, z1) = j["at"], j["z"]
        body = end if z0 >= end.z[0] else m
        body.patch(j["side"], (p0, p1), (z0, z1), 0.02, "joint")


def parts(p):
    g, (s0, s1), (u0, u1) = p["g"], p["s"], p["u"]
    seen = (p["west"], u1)  # what lies west of it shows in no photograph
    m = Mass(p["s"], seen, p["z"])  # for places along its sides
    d = p["door"]
    d0, d1 = d["at"]
    # the door goes down past the panels' lower edge, so the wall stands in two halves beside it
    # and a piece over it; the sides are named by the frame: "south" looks north
    halves = [Mass(s, seen, p["z"]) for s in ((s0, d0), (d1, s1))]
    over_door = Mass((d0, d1), seen, (d["z"][1], p["z"][1]))

    def half(q):
        return halves[q["side"] == "north" or (q["side"] == "west" and q["at"][0] >= d1)]

    # the wall over the panels: its north end is upright and has a seam, the rest follows the sag
    end = Mass((s0, p["head"]["s"]), seen, (p["z"][1], p["head"]["z"]))
    for j in p["joints"]:
        _joints(half(j), end, [j])
    for w in p["windows"]:
        half(w).window(w["side"], w["at"], w["z"], g, w["posts"], w["rails"])
    # its frame lies 5 cm back in the wall, the leaf 3 cm before the frame
    deep = Mass((d0, d1), (u1 - 0.6, u1 - 0.05), d["z"])
    deep.patch(
        d["side"], (d0 + 0.05, d1 - 0.05), (d["z"][0] + 0.02, d["z"][1] - 0.05), -0.03, "door"
    )

    def body_in(inset, z, spans):
        """The block's outline `inset` within its walls, from z0 to z1, for the lengths `spans`."""
        bodies = [Mass(s, (u0 + inset, u1 - inset), z).faces("x", "x") for s in spans]
        return [f for body in bodies for faces in body.values() for f in faces]

    def beside(inset):
        return (s0 + inset, d0 - inset), (d1 + inset, s1 - inset)

    strip = body_in(0.03, (p["strip"], p["z"][0] + 0.02), beside(0.03))
    foundation = body_in(0.05, (p["foot"], p["strip"] + 0.02), beside(0.05))
    foundation += body_in(0.05, (p["foot"], d["z"][0]), [(d0, d1)])
    e = p["edge"]
    line = [(s, z) for s, z in e["top"]]

    def over(rows, ends, down):
        """The stations of the sagging line between `ends`, from `down` under it."""
        first, *rest = rows
        rows = [(ends[0], first[1]), *rest[:-1], (ends[1], rest[-1][1])]
        return [(s, z - down[0], z - down[1]) for s, z in rows]

    crown = [(s, p["z"][1], z - e["high"] + 0.03) for s, z in line]
    crown = [(p["head"]["s"], *crown[0][1:]), *crown[1:-1], (s1, *crown[-1][1:])]
    head = across(crown, seen)
    far = across([(s0, *crown[0][1:]), *crown[1:]], (u0, p["west"]))
    west = Mass(p["s"], (u0, p["west"]), p["z"]).faces("panel", "panel")
    top, under, sides = across(over(line, e["s"], (e["high"], 0)), e["u"])
    r = e["rim"]
    sheet = across(
        over(line, (e["s"][0] + r, e["s"][1] - r), (0.05, -0.02)), (e["u"][0] + r, e["u"][1] - r)
    )
    vent = p["vent"]
    v = m.a(vent["side"], *vent["at"])

    body, dark = walls.grille(m.line(vent["side"]), v, vent["z"], 0.0)
    skin = [q for b in (*halves, over_door) for q in b.faces("panel", "membrane").items()]
    skin += deep.faces("frame", "frame").items()
    top_end = end.faces("panel", "panel").items()
    return [
        ("", [*skin, *top_end, ("panel", [f for faces in head for f in faces])], []),
        (
            "_west_wall_UNVERIFIED",
            [*west.items(), ("panel", [f for faces in far for f in faces])],
            [],
        ),
        ("_base", [("frame", strip), ("stoop", foundation)], []),
        (
            "_roof",
            [("fascia", [*top, *under, *sides]), ("gravel", [f for x in sheet for f in x])],
            [],
        ),
        ("_fittings", [("vent", body), ("slot", dark), *walls.lights(m, p["lights"])], []),
    ]
