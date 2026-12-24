"""The Student Center's two grooved pylons in four tiers with an open top over a roof light, and the
twelve piers with a channel that carry the upper block. Pure; `parts` as in panzercenter/front.py,
the numbers are in pylons.json."""

from facade import blocks
from facade.mass import Mass

from .shapes import NORTH, SIDES, SOUTH, mirrored, ribs


def _rect(s, u):
    return [(s[0], u[0]), (s[1], u[0]), (s[1], u[1]), (s[0], u[1])]


def _light(s, u, n):
    """The dark gabled roof light that lies in a pylon's open top, its bars across the slopes."""
    (s0, s1), (u0, u1) = ((a + n["in"], b - n["in"]) for a, b in (s, u))
    x, low, high, foot = (s0 + s1) / 2, n["eave"], n["ridge"], n["foot"]
    hip = [(x, u0 + 0.9, high), (x, u1 - 0.9, high)]
    ring = [(s0, u0), (s1, u0), (s1, u1), (s0, u1)]
    a, b, c, d = ((*p, low) for p in ring)
    e, f, g, h = ((*p, foot) for p in ring)
    roof = [[a, b, hip[0]], [b, c, hip[1], hip[0]], [c, d, hip[1]], [d, a, hip[0], hip[1]]]
    side = [[e, f, b, a], [f, g, c, b], [g, h, d, c], [h, e, a, d], [h, g, f, e]]
    rods, count = [], round((u1 - u0 - 1.8) / n["bars"])
    for i in range(count + 1):
        v = u0 + 0.9 + (u1 - u0 - 1.8) * i / count
        rods += [("iron", n["bar"] / 2, (q, v, low + 0.01), (x, v, high + 0.01)) for q in (s0, s1)]
    rods.append(("iron", n["bar"] / 2, hip[0], hip[1]))
    return [("frame", [*roof, *side])], rods


def _pylon(p, way, slot):
    t, ms = p["pylons"], p["middle"][0]
    s = sorted(ms + way * v for v in t["s"])
    m = Mass(s, t["u"], (t["foot"], t["top"]))
    g, centre = t["ribs"], (ms + way * t["ribs"]["centre"][0], t["ribs"]["centre"][1])
    high = t["lip"][-1][1]
    levels = [t["foot"] + 0.05, *t["tiers"], t["top"] - 0.05]
    for k, (a, b) in enumerate(zip(levels, levels[1:], strict=False)):
        z = (a + (high - 0.05 if k else 0), b)
        for side in SIDES:
            across = side in (SOUTH, NORTH)
            ribs(m, side, s if across else t["u"], z, g, centre[0 if across else 1])
    m.patch(NORTH, slot, t["slot"]["z"], t["slot"]["deep"], "frame")
    faces = m.faces("white", "dark_roof", t["wall"], t["deck"])
    ring = _rect(s, t["u"])
    faces["white"] += blocks.loop(ring, t["coping"])
    for z in t["tiers"]:
        faces["white"] += blocks.loop(ring, [(o, z + h) for o, h in t["lip"]])
    light, rods = _light(s, t["u"], t["light"])
    return [*faces.items(), *light], rods


def _stacked(ring, foot, top, joints, g):
    """An upright solid over an outline, with a level notch round it at every joint:
    (its faces, the faces in the notches)."""
    half, deep = g["wide"] / 2, g["deep"]
    rows = [(0, foot)]
    for h in sorted(joints):
        rows += [(0, h - half), (-deep, h), (0, h + half)]
    rows.append((0, top))
    skin = blocks.loop(ring, rows)
    n = len(rows)
    skin = [f for i, f in enumerate(skin) if i % n != n - 1]  # not the band's own inner side
    sunk = [f for i, f in enumerate(skin) if i % (n - 1) % 3]
    wall = [f for i, f in enumerate(skin) if i % (n - 1) % 3 == 0]
    return [*wall, [(*q, top) for q in ring], [(*q, foot) for q in reversed(ring)]], sunk


def _pier(p, s, foot):
    """A pier with an upright channel in its south side that is open at the top, under a cap of
    metal that follows its outline."""
    q, c = p["piers"], p["piers"]["channel"]
    u0, u1 = q["u"]
    a, b, v = s[0] + c["edge"], s[1] - c["edge"], u0 + c["deep"]
    ring = [(s[0], u0), (a, u0), (a, v), (b, v), (b, u0), (s[1], u0), (s[1], u1), (s[0], u1)]
    joints = [h for h in q["joints"] if h > foot + 1]
    white, sunk = _stacked(ring, foot, q["top"], joints, q["g"])
    return [("white", [*white, *blocks.loop(ring, q["cap"])]), ("joint", sunk)]


def parts(p):
    ms, mu = p["middle"]
    pylons, rods, piers = [], [], []
    for way, slot in zip((-1, 1), p["pylons"]["slots"], strict=True):
        made, bars = _pylon(p, way, slot)
        pylons += made
        rods += bars
    for way in (-1, 1):
        for a, b, foot in p["piers"]["at"]:
            piers += _pier(p, sorted((ms + way * a, ms + way * b)), foot)
    return [
        ("", pylons, rods),
        ("_piers_south", piers, []),
        ("_piers_north", mirrored(piers, mu), []),
    ]
