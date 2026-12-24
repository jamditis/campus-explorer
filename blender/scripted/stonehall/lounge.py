"""The low rooms west of the slab under one flat roof: the lounge with its glazed north front, eight
low windows under red panels in the south, the entrance in the corner and the blank wall with the
hall's name. Pure; `parts` as in slab.py, the numbers are in lounge.json."""

from facade import blocks
from facade.domelight import hood
from facade.masonry import block

from . import letters, walls


def _band(m, b, g):
    """The south wall's band: a red post and a red panel for each low window."""
    (u0, u1), (z0, z1), n = b["u"], b["z"], b["count"]
    step, half = (u1 - u0) / n, b["post"] / 2
    m.patch("south", b["u"], b["z"], g["back"] - 0.03, "frame")
    for k in range(n):
        inside = (u0 + k * step + half, u0 + (k + 1) * step - half)
        m.patch("south", inside, (b["panel"] + 0.03, z1 - 0.02), g["back"] + 0.02, "frame")
        m.patch("south", inside, (z0 + 0.07, b["panel"] - 0.03), g["back"] + g["deep"], "glass")


def _entrance(m, e, g):
    """The glazed doors in the corner: two leaves, a light beside them and three over them."""
    m.window("entrance", e["s"], e["z"], g, e["posts"], [e["rail"]])
    for leaf in e["leaves"]:
        m.leaf("entrance", leaf, (e["z"][0] + 0.02, e["rail"] - g["bar"] / 2), g, e["lights"])


def parts(p):
    g = p["g"]
    m = walls.Outline(p["ring"], p["z"], p["names"])
    _band(m, p["band"], g)
    south, front = m.line("south"), m.line("front")
    body, dark = [], []
    v = p["band"]["vents"]
    for u in v["at"]:
        span = m.a("south", u - v["wide"] / 2, u + v["wide"] / 2)
        made = walls.grille(south, span, v["z"], g["back"] + 0.02)
        body, dark = body + made[0], dark + made[1]
    door = g | p["entrance"]["g"]
    _entrance(m, p["entrance"], door)
    w = p["south_window"]
    walls.panes(m, "window", w, g)
    n = p["north"]
    m.window("north", n["wall"]["u"], n["wall"]["z"], g, n["wall"]["posts"], n["wall"]["rails"])
    m.window("north", n["doors"]["u"], n["doors"]["z"], g, n["doors"]["posts"], n["doors"]["rails"])
    m.leaf(
        "north",
        n["doors"]["leaf"],
        (n["doors"]["z"][0] + 0.02, n["doors"]["rails"][0] - 0.05),
        g,
        n["doors"]["lights"],
    )
    side = p["side_door"]
    m.patch("west", side["s"], side["z"], g["back"], "dark_door")
    c = p["slits"]
    for z in c["z"]:
        m.patch("front", c["s"], (z - c["high"] / 2, z + c["high"] / 2), c["deep"], "slot")
    sills = walls.sill(m, "south", p["band"]["u"], p["band"]["z"][0], g)
    sills += walls.sill(m, "window", w["u"], w["z"][0], g)
    sills += walls.sill(m, "north", n["wall"]["u"], n["wall"]["z"][0], g)

    rods, bar, e, line = [], [], p["entrance"], m.line("entrance")
    for s in (*e["pulls"]["s"], e["pulls"]["third"]):
        into = bar if s == e["pulls"]["third"] else rods
        (a,) = m.a("entrance", s)
        at = line.at(a, door["back"] - e["pulls"]["out"])
        foot = line.at(a, door["back"] + 0.02)
        low, high = e["pulls"]["z"]
        into.append(("pull", 0.014, (*at, low), (*at, high)))
        into += [("pull", 0.011, (*at, z), (*foot, z)) for z in (low + 0.1, high - 0.1)]
    h, hoods, lenses = e["hoods"], [], []
    for s in h["s"]:
        (a,) = m.a("entrance", s)
        skin, lens = hood(line, a, h["z"], h["wide"], h["high"], h["deep"])
        hoods, lenses = hoods + skin, lenses + lens
    c = p["meter"]
    meter = block(south, m.a("south", *c["u"]), (-c["out"], 0.02), c["z"])
    meter += block(south, m.a("south", *c["outlet"]["u"]), (-0.06, 0.02), c["outlet"]["z"])
    pipe = (sum(c["outlet"]["u"]) / 2, p["ring"][1][0] + 0.03)
    rods.append(
        ("box", 0.014, (pipe[1], pipe[0], c["outlet"]["z"][1]), (pipe[1], pipe[0], c["top"]))
    )
    t = p["letters"]
    a = m.a("front", *t["s"])
    text = letters.words(front, a, t["z"], t)
    s = p["screen"]
    screen = blocks.box(s["s"], s["u"], s["z"])
    cap = blocks.box(
        *((v[0] - 0.03, v[1] + 0.03) for v in (s["s"], s["u"])),
        (s["z"][1] - 0.02, s["z"][1] + 0.05),
    )
    # the band's last post turns the corner to the entrance
    c = p["band"]["corner"]
    post = blocks.box(c["s"], c["u"], c["z"])
    fittings = [
        ("vent", body),
        ("slot", dark),
        ("box", meter),
        ("frame", post),
        *walls.lights(m, p["lights"]),
    ]
    fittings += [("round vent", hoods), ("globe", lenses)]
    return [
        ("", [*m.faces("brick", "membrane").items(), ("white", sills)], []),
        ("_roof", walls.roof(p["roof"]["ring"], p["roof"]), []),
        ("_screen_wall", [("brick", screen), ("fascia", cap)], []),
        ("_fittings", fittings, rods),
        ("_third_bar_UNVERIFIED", [], bar),
        ("_letters", [("letter", text)], []),
    ]
