"""The low wing beside the entrance: four windows under round medallions and one in its end, a white
coping round a sunk roof, and piers with white balls. Pure; every number stands in lowwing.json."""

from facade import blocks, framed
from facade.lines import Line
from facade.mass import Mass
from facade.outline import course
from facade.patchwork import Piece, arc, around

from .common import ball, stacked


def parts(p):
    (s0, s1), (u0, u1), (z0, top) = p["s"], p["u"], p["z"]
    m = Mass(p["s"], p["u"], p["z"])
    for side, places in (("east", p["s"]), ("north", p["u"])):
        m.patch(side, places, (z0, p["footing"]), 0.0, "footing")
        m.patch(side, places, (p["footing"], p["grey"]), 0.0, "grey")
    w, gaps = p["window"], []
    for c in p["middles"]:
        framed.window(m, "east", (c - w["half"], c + w["half"]), p["light"], w, (2, 4))
        gaps.append((0, c - w["half"] - w["side"] - s0, c + w["half"] + w["side"] - s0))
        _medallion(m, c, p["medallion"])
    c, k = p["end_window"], w["half"] + w["side"]
    framed.window(m, "north", (c - w["half"], c + w["half"]), p["light"], w, (2, 4))
    ring = [(s0, u0), (s1, u0), (s1, u1), (s0, u1)]
    shut = [(0, 0.0, 0.03), (2, 0.0, s1 - s0), (3, 0.0, u1 - u0)]
    band, joint = p["band"], p["joint"]
    for at in p["piers"]["at"][:-1]:  # an upright joint in the plaster under each pier
        places = at - joint["wide"] / 2, at + joint["wide"] / 2
        m.patch("east", places, (band["z"][1] + 0.02, top - 0.05), joint["deep"], "grey")
    trim = course(
        ring, _plate(*band["z"], band["out"]), [*gaps, (1, c - k - u0, c + k - u0), *shut]
    )
    c = p["coping"]
    shape = [(o, top + z) for o, z in c["ring"]]
    white = blocks.strip([(s0 + 0.09, u0), (s1, u0), (s1, u1)], shape)
    grey, balls = _piers(p)
    r, n = p["roof"], c["wide"]
    walls = m.faces("grey", "roof", [n, n, 0, 0], r["z"])
    # the roofing turned up against the north wing and the tower
    up = [(-0.05, r["z"] - 0.05), (0.03, r["z"] - 0.05), (0.03, r["up"]), (-0.05, r["up"])]
    turned = blocks.strip([(s1 - n, u1), (s0, u1), (s0, n)], up)
    return [
        ("", [*walls.items(), ("grey", grey), ("roof", turned)], []),
        ("_mouldings", [("trim", trim), ("white", white + balls[1]), ("round white", balls[0])],
         []),
    ]  # fmt: skip


def _plate(z0, z1, out):
    return [(-0.05, z0), (out, z0), (out, z1), (-0.05, z1)]


def _medallion(m, c, n):
    """A round plate with a sunk middle."""
    rim, middle = (arc((m.a("east", c)[0], n["z"]), r, 0, 360, 36)[:-1]
                   for r in (n["outer"], n["inner"]))  # fmt: skip
    pieces = [Piece(r, -n["out"], "trim") for r in around(rim, [middle])]
    m.inlay("east", [*pieces, Piece(middle, n["deep"], "trim")], rim)


def _piers(p):
    """The piers that rise over the coping, each with a spreading cap and a ball: (their shafts,
    (round faces, flat faces))."""
    n, top = p["piers"], p["z"][1]
    h, grey, smooth, flat = n["half"], [], [], []
    face = p["u"][0]
    for c in n["at"]:
        s, u = (c - h, c + h), (face - 0.075, face - 0.075 + 2 * h)
        grey += stacked(s, u, [(0.0, top - 0.02), (0.0, n["top"])])
        flat += stacked(s, u, n["cap"])
        skin, ends = ball((c, sum(u) / 2), n["z"], n["radius"], [tuple(v) for v in n["neck"]])
        smooth, flat = smooth + skin, flat + ends
    return grey, (smooth, flat)


def front(p):
    """The wall's face as a line, for the tests."""
    return Line((p["s"][0], p["u"][0]), 0)
