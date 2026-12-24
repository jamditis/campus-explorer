"""The clubhouse of the Village at Little Falls, the Abbott and Costello Center: a hipped house with
a tower on the front, a balcony, and the entrance from the pool behind it. Pure; faces are rings of
(s, u, z) in its own frame."""

from facade import blocks, capitals, lowroof, masonry, mass, metalroof, transoms
from facade.lines import Line
from facade.relief import Patch, merged

from . import entrances, roofs, tower
from .numbers import design

SIDES = {"front": "east", "right": "north", "back": "west", "left": "south"}  # as mass.py says


def storeys(m, n, foot, top):
    """A block as its base storey and what stands over it."""
    return [mass.Mass(m["s"], m["u"], z) for z in ((foot, n["split"]), (n["split"], top))]


def window(body, w, g):
    side = SIDES[w["side"]]
    panes = [("blind", w.get("sash", "screened"))] * w["lights"]
    made = transoms.patches(body.a(side, *w["at"]), w["z"], g, w["lights"], panes=panes)
    body.patches.setdefault(side, []).extend(made)


def leaf(body, d):
    """A glazed door leaf in a dark frame."""
    side, (z0, z1) = SIDES[d["side"]], d["z"]
    a0, a1 = body.a(side, *d["at"])
    wall = body.patches.setdefault(side, [])
    wall.append(Patch(a0, a1, z0, z1, 0.1, "bronze"))
    wall.append(Patch(a0 + 0.1, a1 - 0.1, z0 + 0.25, z1 - 0.1, 0.13, "glass"))


def main(n, foot):
    """The house: (its base storey, all over it)."""
    m = n["main"]
    low, high = storeys(m, n, foot, m["soffit"] + 0.07)
    for w in n["windows"]:
        window(low if w["z"][1] < n["split"] else high, w, n["window"])
    for d in n["leaves"]:
        leaf(high, d)
    e = n["glazed"]
    look = {"back": 0.12, "bar": 0.09, "deep": 0.03, "frame": "bronze", "pane": "glass"}
    high.window("west", e["at"], e["z"], look, e["posts"], e["rails"])
    made = merged(
        high.faces("wall", "wall"),
        roofs.hipped(m["rect"], m["lip"], m["slope"], m["soffit"], n["eave"], m["cut"]),
    )
    black, front = leader(n, foot), (foot + 0.3, m["soffit"])
    for side, places in m["pipes"].items():
        for v in places:
            black += roofs.pipe(side, v, m["s"], m["u"], front, m["rect"], n)
    c, b = m["chimney"], n["band"]
    middle = (m["rect"][0] + m["rect"][1]) / 2
    made = merged(made, roofs.scoop(m["scoop"], lambda s: -m["slope"] * abs(s - middle)))
    for s, u in m["vents"]:
        made = merged(made, roofs.stack(s, u, -m["slope"] * abs(s - middle)))
    stack = blocks.box(c["s"], c["u"], (foot + 0.03, c["top"]))
    ring = roofs.corners((*c["s"], *c["u"]))
    cap = [(-0.05, c["top"] - 0.02), (0.08, c["top"] - 0.02), (0.08, c["top"] + 0.1)]
    stack += blocks.loop(ring, [*cap, (-0.05, c["top"] + 0.1)])
    stack.append([(*p, c["top"] + 0.05) for p in blocks.drawn_in(ring, [0.02] * 4)])
    stack.append([(*p, c["top"] + 0.02) for p in reversed(blocks.drawn_in(ring, [0.02] * 4))])
    stack += _rim(blocks.drawn_in(ring, [0.02] * 4), c["top"] + 0.02, c["top"] + 0.05)
    mouth = [(v[0] + 0.14, v[1] - 0.14) for v in (c["s"], c["u"])]
    made = merged(made, {"void": blocks.box(*mouth, (c["top"], c["top"] + 0.14))})
    ball = [(0.05, 0.0), (0.05, 0.2), (0.13, 0.27), (0.15, 0.38), (0.08, 0.5)]
    at = c["s"][1] - 0.07, c["u"][0] + 0.09
    skin, ends = blocks.turned(at, [(r, c["top"] + z) for r, z in ball], 10)
    made = merged(made, {"round white": skin, "white": ends})
    (s0, s1), (_, u1) = m["s"], m["u"]
    profile = [(-0.03, b["z"][0]), (b["out"], b["z"][0]), (b["out"], b["z"][1]), (-0.03, b["z"][1])]
    e0, e1 = n["glazed"]["at"]
    left = [(e0 - 0.05, u1), (s0, u1), (s0, m["u"][0] + 0.02)]  # round the corner by the pool
    band = blocks.strip(left, profile) + blocks.strip([(s1 - 0.02, u1), (e1 + 0.05, u1)], profile)
    board = blocks.box(n["board"]["at"], (u1 - 0.03, u1 + 0.04), n["board"]["z"])
    made = merged(made, {"bronze": black, "wall": [*stack, *band], "tan": board})
    return low.faces("wall", "wall"), made


def leader(n, foot):
    """The downpipe of the front: from the gutter to the wall, aslant along it to the corner of the
    house and there straight down, as the aerial photograph shows it."""
    p, m = n["main"]["leader"], n["main"]
    wall, gutter = m["u"][0] - 0.09, m["rect"][2] + 0.09
    way = [
        (p["to"], wall, foot + 0.3),
        (p["to"], wall, p["z"][1]),
        (p["from"], wall, p["z"][0]),
        (p["from"], gutter, m["soffit"] - 0.1),
        (p["from"], gutter, m["soffit"] + 0.12),
    ]
    return lowroof.square_pipe(way, n["pipe"], (0.0, 1.0))


def _rim(ring, low, high):
    return [
        [(*p, low), (*q, low), (*q, high), (*p, high)]
        for p, q in zip(ring, [*ring[1:], ring[0]], strict=True)
    ]


def turret(n, foot):
    """The tower: (its base with the arched entrance, all over it)."""
    t = n["tower"]
    low, high = storeys(t, n, foot - 0.03, t["soffit"] + 0.07)
    w, g = n["slot"], n["window"]
    a = high.a("east", *w["at"])
    slot = transoms.patches(a, w["z"], {**g, "transom": w["transom"]}, panes=[("blind", "glass")])
    high.patches["east"] = slot
    line = high.line("east")
    deep = g["back"] + 0.02
    corners = transoms.arched(line, a, w["z"][1], w["rise"], deep)
    o = t["openings"]
    for side, places in ((k, v) for k in SIDES for v in o.get(k, o["side"])):
        if side == "back":
            places = t["s"][0] + t["s"][1] - places[1], t["s"][0] + t["s"][1] - places[0]
        tower.louvre(high, SIDES[side], places, o["z"])
    p = n["porch"]
    half = (p["at"][1] - p["at"][0]) / 2
    a = low.a("east", *p["at"])
    door = low.a("east", *p["door"])
    wall = low.patches.setdefault("east", [])
    wall.append(Patch(*a, foot + 0.1, p["crown"], p["back"], "wall"))
    wall.append(Patch(*door, p["sill"], p["head"], p["back"] + 0.04, "bronze"))
    middle = sum(door) / 2
    for a0, a1 in ((door[0] + 0.1, middle - 0.05), (middle + 0.05, door[1] - 0.1)):
        wall.append(Patch(a0, a1, p["sill"] + 0.3, p["head"] - 0.12, p["back"] + 0.07, "glass"))
    arch = transoms.arched(line, a, p["crown"], half, p["back"], 10)
    band = t["band"]
    ring = roofs.corners((*t["s"], *t["u"]))
    course = blocks.loop(
        ring, [(-0.03, band[0]), (0.05, band[0]), (0.05, band[1]), (-0.03, band[1])]
    )
    b = {**t, "brackets": {**t["brackets"], "back": t["brackets"]["front"]}}
    made = merged(
        high.faces("wall", "wall"),
        roofs.hipped(t["rect"], t["lip"], t["slope"], t["soffit"], n["eave"]),
        {"wall": [*corners, *course], "bronze": tower.trimmed(b, t["s"], t["u"], t["soffit"])},
    )
    return merged(low.faces("wall", "wall"), {"wall": arch}), made


def balcony(n):
    """The balcony on the front: a slab on arms with a picket rail on three sides."""
    b, wall = n["balcony"], n["main"]["u"][0]
    (s0, s1), (u0, _), (z0, z1) = b["at"], b["u"], b["floor"]
    slab = blocks.box((s0, s1), (u0, wall + 0.05), (z0, z1 - 0.05))
    boards = blocks.box((s0 + 0.02, s1 - 0.02), (u0 + 0.02, wall + 0.03), (z1 - 0.07, z1))
    line, black = Line((0.0, wall), 0), []
    for s in b["arms"]:
        black += metalroof.arm(line, (s, z0 + 0.02), 0.16, 0.5, 0.75)
    e = b["inset"]  # the rail stands back from the edge of the boards
    path = [(s0 + e, wall), (s0 + e, u0 + e), (s1 - e, u0 + e), (s1 - e, wall)]
    for low, high, half in ((b["rail"] - 0.05, b["rail"], 0.03), (z1 + 0.08, z1 + 0.12, 0.02)):
        black += blocks.strip(path, [(-half, low), (half, low), (half, high), (-half, high)])
    bars = []
    for p, q in zip(path, path[1:], strict=False):
        long = max(abs(q[0] - p[0]), abs(q[1] - p[1]))
        count = round(long / b["step"])
        for k in range(1, count):
            s, u = (a + (c - a) * k / count for a, c in zip(p, q, strict=True))
            bars.append(("bronze", 0.012, (s, u, z1 + 0.1), (s, u, b["rail"] - 0.02)))
    return {"deck": boards, "bronze": [*slab, *black]}, bars


def fittings(n):
    """Both canopies, one on brackets and one with its downpipe, the globe lamps, and the plate
    beside the arch."""
    c, g, p = n["canopies"], n["globes"], n["plate"]
    front, tall = Line((0.0, n["main"]["u"][0]), 0), Line((0.0, n["tower"]["u"][0]), 0)
    made = [entrances.canopy(c[side], c[side]["u"][0]) for side in ("front", "back")]
    for s in n["arms"]:
        made[0]["bronze"] += metalroof.arm(tall, (s, c["front"]["z"][0] + 0.02), 0.12, 0.8, 0.85)
    made[0]["bronze"] += masonry.block(tall, p[:2], (-0.03, 0.03), p[2:])
    made[1]["bronze"] += entrances.spout(c["back"], n["spout"], n["glazed"]["z"][0], n)
    back = Line((0.0, n["main"]["u"][1]), 180)
    made.append(entrances.globes(tall, g["tower"], g["z"]["tower"]))
    made.append(entrances.globes(front, g["front"], g["z"]["front"]))
    made.append(entrances.globes(back, [-s for s in g["back"]], g["z"]["back"]))
    return merged(*made)


def parts(plan):
    """[(label, [(material key, faces), ...], rods)] at the clubhouse's height."""
    n, up = design(plan["design"]), plan["ridge"]
    base, house = main(n, plan["foot"])
    porch, high = turret(n, plan["foot"])
    slab, bars = balcony(n)
    sign = n["letters"]
    line = Line((0.0, n["tower"]["u"][0]), 0)
    text = capitals.word(line, plan["name_text"], sign["at"], sign["z"], (0.005, 0.03))
    made = [
        ("_base_UNVERIFIED", merged(base, porch), []),
        ("_house", house, []),
        ("_tower", high, []),
        ("_balcony", slab, bars),
        ("_entrances", fittings(n), []),
        ("_name_UNVERIFIED", {"letter": text}, []),
    ]

    def lift(p):
        return (p[0], p[1], p[2] + up)

    return [
        (
            label,
            [(key, [[lift(p) for p in ring] for ring in rings]) for key, rings in faces.items()],
            [(key, r, lift(p), lift(q)) for key, r, p, q in rods],
        )
        for label, faces, rods in made
    ]
