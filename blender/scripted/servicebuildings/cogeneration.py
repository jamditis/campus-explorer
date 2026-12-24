"""The Cogeneration plant: a white box under a roof plate with a sloping red edge. The end walls
stand back under the plate, which rests there on pairs of white piers. Pure; faces are rings of
(s, u, z) that look out."""

import math

from facade import blocks, flatroof
from facade.lines import grown
from facade.lowroof import pipe, tube
from facade.outline import Outline
from facade.relief import merged

NAMES = {"south": 0, "east": 1, "north": 2, "west": 3}


def rectangle(s, u):
    return [(s[0], u[0]), (s[1], u[0]), (s[1], u[1]), (s[0], u[1])]


def walls(plan):
    """The walls up to their ledge with the dark slots, the band that stands back over the ledge,
    and the annex."""
    w, a = plan["walls"], plan["annex"]
    body = Outline(rectangle(w["s"], w["u"]), (w["foot"], w["ledge"]), NAMES)
    for side, p0, p1, z0, z1 in w["slots"]:
        body.patch(side, (p0, p1), (z0, z1), w["deep"], "slot")
    band = grown(rectangle(w["s"], w["u"]), -w["back"])
    upper = blocks.shell(band, w["ledge"] - 0.03, w["top"])
    low = Outline(rectangle(a["s"], a["u"]), (a["foot"], a["rim"]), NAMES)
    widths = [0.0, a["wide"], a["wide"], a["wide"]]
    return merged(
        body.faces("wall", "wall"),
        {"wall": [*upper["wall"], *upper["dark"]]},
        low.faces("wall", "annex_deck", widths, a["deck"]),
    )


def plate(plan):
    """The roof plate: level on top, its edge falls to a red band."""
    n = plan["plate"]
    ring, inner = (
        rectangle(n["s"], n["u"]),
        blocks.drawn_in(rectangle(n["s"], n["u"]), [n["in"]] * 4),
    )
    low, mid, top = n["z"]
    rows = [[(*p, low) for p in ring], [(*p, mid) for p in ring], [(*p, top) for p in inner]]
    red = [
        [a[i], a[(i + 1) % 4], b[(i + 1) % 4], b[i]]
        for a, b in zip(rows, rows[1:], strict=False)
        for i in range(4)
    ]
    return {"red": red, "wall": [rows[0][::-1]], "plant_deck": [rows[2]]}


def piers(plan):
    """The piers in pairs before both end walls, and the slab round each pair, whose top falls
    outward and which stops short of the wall."""
    n, tie = plan["piers"], plan["piers"]["tie"]
    out, half, (low, outer, inner) = [], n["wide"] / 2, tie["z"]
    for face, way, places in zip(n["face"], (1, -1), n["u"], strict=True):
        s = sorted((face, face + way * n["deep"]))
        for u in places:
            out += blocks.box(s, (u - half, u + half), (n["foot"], n["top"]))
        front = face - way * tie["out"]
        back = front + way * tie["deep"]
        section = [(front, low), (back, low), (back, inner), (front, outer)][::way]
        for a, b in zip(places[::2], places[1::2], strict=True):
            ends = a - half - tie["beside"], b + half + tie["beside"]
            out += tube([[(s, u, z) for s, z in section] for u in ends])
    b = n["beam"]
    out += blocks.box(b["s"], b["u"], b["z"])
    return {"wall": out}


def things(plan):
    """The annex's coping and what stands on the two roofs."""
    a, deck = plan["annex"], plan["plate"]["z"][2]
    c = plan["coping"]
    (s0, s1), (_, u1) = a["s"], a["u"]
    path = [(s1, plan["walls"]["u"][1]), (s1, u1), (s0, u1), (s0, plan["walls"]["u"][1])]
    z = a["rim"] - c["high"], a["rim"] + 0.03
    out = {"coping": flatroof.coping(None, c["wide"], c["out"], z, path), "white": [], "dark": []}
    for s, u, top in plan["units"]:
        for key, faces in flatroof.unit(s, u, (deck, top), 0.08).items():
            out.setdefault(key, []).extend(faces)
    for s, u, top in plan["hatches"]:
        out["white"] += blocks.box(s, u, (deck - 0.03, top))
    for s, u, top in plan["shafts"]:
        out["dark"] += blocks.box(s, u, (deck - 0.03, top))
    for s, u in plan["pads"]:
        out["white"] += blocks.box(s, u, (deck - 0.03, deck + 0.03))
    for s, u, foot, top, radius in plan["flues"]:
        skin, ends = pipe([(s, u, foot - 0.03), (s, u, top)], radius, 12)
        out["white"] += [*skin, *ends]
    return out


def dish(plan):
    """The dish antenna on its stand: a shallow bowl that looks `rise` degrees up and `toward` a
    direction from s, with the arm that holds its eye."""
    n = plan["dish"]
    (s, u, z), r, d, t = n["at"], n["radius"], n["deep"], 0.03
    up, turn = math.radians(n["rise"]), math.radians(n["toward"])
    axis = math.cos(up) * math.cos(turn), math.cos(up) * math.sin(turn), math.sin(up)
    level = -math.sin(turn), math.cos(turn), 0.0
    steep = -math.sin(up) * math.cos(turn), -math.sin(up) * math.sin(turn), math.cos(up)

    def place(a, b, c):
        """From the bowl's own directions (level, up its slope, out of it) to the building's."""
        ways = zip((s, u, z), level, steep, axis, strict=True)
        return tuple(o + a * i + b * j + c * k for o, i, j, k in ways)

    bowl = [(0.1, -d - t), (0.6 * r, -0.64 * d - t), (r, -t / 2), (r, t / 2), (0.6 * r, -0.64 * d)]
    skin, ends = blocks.turned((0.0, 0.0), [*bowl, (0.1, -d)], 20)
    out = [[place(*p) for p in ring] for ring in (*skin, *ends)]
    back = place(0.0, 0.0, -d - t / 2)
    for path, radius in (
        (
            [(back[0] - 0.3 * axis[0], u, n["foot"] - 0.03), (back[0] - 0.3 * axis[0], u, back[2])],
            0.07,
        ),
        ([place(0.0, -0.97 * r, 0.0), place(0.0, 0.0, 0.75 * r)], 0.03),
    ):
        skin, ends = pipe(path, radius, 8)
        out += [*skin, *ends]
    return {"white": out}


def fittings(plan):
    """The low pipes on the annex and the small dark thing on its east wall."""
    out = []
    for points in plan["annex_pipes"]:
        skin, ends = pipe([tuple(p) for p in points], 0.06, 6)
        out += [*skin, *ends]
    return {"white": out, "dark": blocks.box(*plan["annex_lamp"])}


def parts(plan):
    """[(name suffix, [(material key, faces), ...], rods), ...]"""
    made = [
        ("_walls_UNVERIFIED", walls(plan)),
        ("_roof_plate", plate(plan)),
        ("_piers", piers(plan)),
        ("_roof_things", things(plan)),
        ("_dish_UNVERIFIED", dish(plan)),
        ("_annex_fittings_UNVERIFIED", fittings(plan)),
    ]
    return [(label, list(faces.items()), []) for label, faces in made]
