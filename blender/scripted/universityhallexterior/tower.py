"""The clock tower up to its cornice: stuccoed storeys with a tall recess in three faces, windows
in deep splays, a sunk panel for each clock (the clocks themselves belong to `clocks/`) and a
cornice of stones with a ball at each corner. Its base is one with that of the pavilion beside it
(entrance.json). Pure."""

import math
from itertools import pairwise

from facade import blocks, moulding, outline
from facade.lines import grown
from recreationexterior.cover import merged
from sinatrahall.common import ball

from . import walls


def parts(plan):
    return [
        ("_shaft", _shaft(plan), []),
        ("_clock_storey", _head(plan), []),
        ("_cornice", _cornice(plan), []),
        ("_balls", _balls(plan), []),
    ]


def square(plan, half=None):
    (s, u), h = plan["centre"], plan["half"] if half is None else half
    return [(s - h, u - h), (s + h, u - h), (s + h, u + h), (s - h, u + h)]


def notched(plan):
    """The shaft's outline: on the south, east and north a recess between two quarter rounds. The
    names of the sides that hold windows, by their place in the ring."""
    (s, u), h, r, n = plan["centre"], plan["half"], plan["recess"], 5
    turn = [math.pi / 2 * i / n for i in range(n + 1)]

    def face(way):
        """From its left corner, as (along, into): out of the wall's plane round into the recess."""
        half, inner = r[way]
        left = [(-half + (half - inner) * math.sin(t), r["deep"] * (1 - math.cos(t)))
                for t in turn]  # fmt: skip
        return [(-h, 0.0), *left, *[(-a, d) for a, d in reversed(left)]]

    ring = [(s + a, u - h + d) for a, d in face("south")]
    ring += [(s + h - d, u + a) for a, d in face("east")]
    ring += [(s - a, u + h - d) for a, d in face("north")]
    ring.append((s - h, u + h))
    k = 2 * n + 3
    floor = n + 1  # the side of a face that is the recess's floor
    names = {"south_left": 0, "south": floor, "south_right": k - 1, "east_left": k,
             "east": k + floor, "east_right": 2 * k - 1, "north_left": 2 * k,
             "north": 2 * k + floor, "north_right": 3 * k - 1}  # fmt: skip
    return ring, names


def _shaft(plan):
    ring, names = notched(plan)
    s, u = plan["centre"]
    low, high = plan["z"][0], plan["z"][1]
    rows = []
    for way, middle in (("south", s), ("east", u), ("north", s)):
        w = plan["windows"][way]
        for a in w["at"]:
            side = way
            if abs(a - middle) > plan["recess"][way][0]:
                # as seen from outside the north face's left is toward +s
                right = (a > middle) != (way == "north")
                side = f"{way}_{'right' if right else 'left'}"
            rows.append({"side": side, "kind": "slit", "at": [a], "z": w["z"]})
    g = plan["grooves"]  # they begin and end behind the bands
    lines = []
    for way, middle in (("south", s), ("east", u), ("north", s)):
        ends = (middle + g, middle - g) if way == "north" else (middle - g, middle + g)
        for a, hand in zip(ends, ("left", "right"), strict=True):
            lines.append({"side": f"{way}_{hand}", "at": [a], "z": [low, high]})
        if way != "east":
            lines.append({"side": way, "at": [middle], "z": [low, high]})
    made = walls.block(
        {"ring": ring, "z": [low, high], "joints": plan["joints"], "sides": names, "windows": rows,
         "lines": lines}, plan["kinds"])  # fmt: skip
    turned = [_slant(f) for f in made["wall"]]  # the quarter rounds beside the recesses
    made["round wall"] = [f for f, round_ in zip(made["wall"], turned, strict=True) if round_]
    made["wall"] = [f for f, round_ in zip(made["wall"], turned, strict=True) if not round_]
    core = blocks.shell(grown(_plinth(plan), -0.05), plan["foot"], low + 0.05)
    return merged(made, {"wall": [*core["wall"], *core["dark"]]})


def _slant(ring):
    """Whether an upright face looks along neither axis of the building."""
    (s0, s1), (u0, u1), (z0, z1) = ((min(v), max(v)) for v in zip(*ring, strict=True))
    slim = min(s1 - s0, u1 - u0) / max(s1 - s0, u1 - u0, 1e-9)
    return z1 - z0 > 3 and slim > 0.02


def _plinth(plan):
    """The shaft's outline behind the base, whose cap hides where the round edges of the recesses
    end: there the recesses have square corners."""
    (s, u), h, ring = plan["centre"], plan["half"], []
    for way, (x, y) in (("south", (1, 0)), ("east", (0, 1)), ("north", (-1, 0))):
        half, deep = plan["recess"][way][0], plan["recess"]["deep"]
        for a, d in ((-h, 0), (-half, 0), (-half, deep), (half, deep), (half, 0)):
            out = h - d
            ring.append((s + a * x + out * y, u + a * y - out * x))
    return [*ring, (s - h, u + h)]


def _head(plan):
    """The storey of the clocks, over the band."""
    c, ring = plan["clock"], square(plan)
    names, middle = {"south": 0, "east": 1, "north": 2}, plan["centre"]
    body, more = outline.Outline(ring, (plan["z"][1] + 0.02, plan["z"][2]), names), []
    for side, k in names.items():
        m = middle[k % 2]
        body.patch(side, (m - c["outer"], m + c["outer"]), c["z"], c["deep"], "wall")
        t = c["studs"]
        for a in (-t["at"], t["at"]):
            for z in t["z"]:
                h = t["wide"] / 2
                body.patch(
                    side, (m + a - h, m + a + h), (z - h, z + h), c["deep"] - t["out"], "wall"
                )
        for a in (-plan["grooves"], plan["grooves"]):
            z = c["z"][0] - 0.06, plan["cornice"]["profile"][0][1] + 0.1
            body.patch(
                side, (m + a - walls.SLIT[0], m + a + walls.SLIT[0]), z, walls.SLIT[1], "joint"
            )
        more += _panel(body.line(side), body.a(side, m)[0], c)
    b, (low, high) = plan["band"], plan["band"]["z"]
    out = b["out"]
    profile = [(-0.1, low), (0.05, low), (0.05, low + 0.1), (0.08, low + 0.12), (0.08, low + 0.2),
               (out, low + 0.24), (out, high - 0.03), (-0.1, high + 0.01)]  # fmt: skip
    band = blocks.loop(ring, profile)
    return merged(body.faces("wall", "wall", 0), {"wall": [*more, *band]})


def _panel(line, a, c):
    """The round jambs and head of a clock's panel and its sloping ledge."""
    w, d, (low, high) = c["outer"] - c["inner"], c["deep"] + 0.01, c["z"]
    roll = [(d, 0.0), (0.0, 0.0), (-0.03, -0.12 * w), (-0.045, -0.34 * w), (-0.03, -0.58 * w),
            (0.03, -0.8 * w), (0.12, -0.95 * w), (d, -w)]  # fmt: skip
    x = c["outer"]
    path = [(a - x, low), (a - x, high), (a + x, high), (a + x, low)]
    out = moulding.along(line, path, roll)
    ledge = [(-d, c["ledge"]), (-d, low - 0.02), (0.03, low - 0.02), (0.03, low + 0.005)]
    n = c["inner"] + 0.03

    def side(b):
        return [(*line.at(b, -o), z) for o, z in ledge]

    left, right = side(a - n), side(a + n)
    k = len(ledge)
    out += [[left[j], right[j], right[(j + 1) % k], left[(j + 1) % k]] for j in range(k)]
    return [*out, left, right[::-1]]


def stones(ring, profile, long, gap, sunk=0.03):
    """A course round an outline cut into stones about `long` metres long, with thin dark joints:
    {material: faces}. No joint falls on a corner."""
    gaps = []
    for k, (p, q) in enumerate(pairwise([*ring, ring[0]])):
        whole = math.dist(p, q)
        n = max(1, round(whole / long))
        gaps += [(k, (i + 0.5) * whole / n - gap / 2, (i + 0.5) * whole / n + gap / 2)
                 for i in range(n)]  # fmt: skip
    # the joints' floor: the same course a little smaller
    low, high = min(z for _, z in profile), max(z for _, z in profile)
    squeeze = 1 - 2.4 * sunk / (high - low)
    core = [(o - sunk, low + sunk + squeeze * (z - low)) for o, z in profile]
    return {"trim": outline.course(ring, profile, gaps), "joint": blocks.loop(ring, core)}


def _cornice(plan):
    c, ring = plan["cornice"], square(plan)
    made = stones(ring, [tuple(p) for p in c["profile"]], c["stone"], c["joint"])
    top = c["profile"][-1][1] + 0.013  # the coping behind the moulded stones
    made["trim"] += blocks.loop(ring, [(c["inner"], top - 0.3), (-0.4, top - 0.3), (-0.4, top),
                                       (c["inner"], top)])  # fmt: skip
    deck = blocks.shell(grown(ring, -0.9), plan["z"][2] - 0.2, plan["deck"])
    return merged(made, {"roof": [*deck["wall"], *deck["dark"]]})


def _balls(plan):
    b, (s, u) = plan["balls"], plan["centre"]
    foot, skin, ends = [tuple(p) for p in b["foot"]], [], []
    for x in (-b["at"], b["at"]):
        for y in (-b["at"], b["at"]):
            made, shut = ball((s + x, u + y), b["z"], b["radius"], foot, 7, 14)
            skin, ends = skin + made, ends + shut
    return [("round trim", skin), ("trim", ends)]
