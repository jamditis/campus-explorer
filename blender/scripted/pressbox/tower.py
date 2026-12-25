"""The press box on Sprague Field's west stand: a red ribbed tower of three bays with two rows of
windows, a ledge with three half round panels between them, a flat roof that leans to the back.

Pure; a part is (label, [(material key, faces), ...], rods), in the field's own frame: s runs north
and u west, so the front looks toward -u.
"""

import math
from functools import partial

from facade import blocks, panes, sheeting
from facade.lines import Line
from facade.masonry import block
from facade.relief import Patch, merged, skin


def lines(plan):
    """The four walls, each from its left end as seen from outside: {name: (line, length)}."""
    (s0, s1), (u0, u1) = plan["walls"]["s"], plan["walls"]["u"]
    return {
        "front": (Line((s0, u0), 0), s1 - s0),
        "north": (Line((s1, u0), 90), u1 - u0),
        "back": (Line((s1, u1), 180), s1 - s0),
        "south": (Line((s0, u1), 270), u1 - u0),
    }


def _sash(plan, a, z, lights):
    """A window: its frame a little behind the wall, its bars, the middle one thick."""
    n = plan["sash"]
    (a0, a1), (z0, z1), b = a, z, n["bar"]
    inside = a0 + b, a1 - b, z0 + b, z1 - b
    out = [Patch(*a, *z, n["back"], "housing"), Patch(*inside, n["back"] + n["pane"], "glass")]
    for i in range(1, lights):
        at, half = a0 + (a1 - a0) * i / lights, (n["thick"] if 2 * i == lights else b) / 2
        out.append(Patch(at - half, at + half, *inside[2:], n["back"], "housing"))
    return out


def front(plan):
    """(the front's skin, its ribs), which stop at whatever stands in their way."""
    line, long = lines(plan)["front"]
    (z0, z1), s0 = (plan["walls"]["foot"], plan["walls"]["head"]), plan["walls"]["s"][0]
    ledge, low, high = plan["ledge"]["z"], plan["lower"], plan["upper"]
    bays = [tuple(v - s0 for v in b) for b in plan["bays"]]
    wins = [tuple(v - s0 for v in w) for w in plan["windows"]]
    patches = [Patch(*b, z0 + 0.03, sum(ledge) / 2, 0.02, "grey") for b in bays]
    for w in wins:
        patches += _sash(plan, w, low, 4) + _sash(plan, w, high, 4)
    out = skin(line, (0, long), (z0, z1), patches, face="red")
    r, n = plan["rib"], plan["arch"]

    def rib(a, z, d=0.0):
        return sheeting.ribs(line, a, z, r["pitch"], r["wide"], r["out"], d)

    def over(a):  # where the red begins over an arch and beside it
        off = min(abs(a - sum(w) / 2) for w in wins)
        bow = math.sqrt(max(0.0, (n["radius"] + 0.03) ** 2 - off**2))
        return ledge[1] + 0.02 + bow, high[0] - 0.03

    red, grey = [], []
    for b in bays:  # the piers between the bays are smooth
        red += rib(b, over) + rib(b, lambda _a: (high[1] + 0.03, z1 - 0.02))
        grey += rib(b, lambda _a: (z0 + 0.22, low[0] - 0.04), 0.02)
    return out, {"red": red, "grey": grey}


def arches(plan):
    """The half round panels on the ledge: a rim, a field in it, level ribs on the field."""
    line, _ = lines(plan)["front"]
    s0, foot, n = plan["walls"]["s"][0], plan["ledge"]["z"][1] - 0.01, plan["arch"]
    turn = [math.pi * i / n["parts"] for i in range(n["parts"] + 1)]
    r, inner = n["radius"], n["radius"] - n["rim"]
    out = []
    for a0, a1 in plan["windows"]:
        mid = (a0 + a1) / 2 - s0
        bow, low = (
            [(mid + q * math.cos(t), foot + q * math.sin(t)) for t in turn] for q in (r, inner)
        )
        out += panes.prism(line, low, (-n["out"][0], 0.065))
        for k in range(n["parts"]):  # the rim as one closed hoop, cut square at the ledge
            ring = [low[k], bow[k], bow[k + 1], low[k + 1]]
            front, back = ([(*line.at(a, d), z) for a, z in ring] for d in (-n["out"][1], 0.085))
            out += [front, back[::-1], [front[2], front[1], back[1], back[2]]]
            out += [[front[0], front[3], back[3], back[0]]]
            if k == 0:
                out.append([front[1], front[0], back[0], back[1]])
            if k == n["parts"] - 1:
                out.append([front[3], front[2], back[2], back[3]])
        z = foot + n["ribs"]
        while z < foot + inner - 0.12:
            half = math.sqrt(inner**2 - (z + 0.02 - foot) ** 2) - 0.01
            rows = [
                [
                    (*line.at(a, d), h)
                    for d, h in ((0.0, z - 0.02), (-n["out"][0] - 0.014, z), (0.0, z + 0.02))
                ]
                for a in (mid - half, mid + half)
            ]
            out += [rows[0], rows[1][::-1]]
            out += [
                [rows[0][j], rows[0][(j + 1) % 3], rows[1][(j + 1) % 3], rows[1][j]][::-1]
                for j in range(3)
            ]
            z += n["ribs"]
    return out


def side(plan, name):
    """(the skin, the ribs) of the north, the south or the back wall."""
    line, long = lines(plan)[name]
    z0, z1 = plan["walls"]["foot"], plan["walls"]["head"]
    r, patches, gaps = plan["rib"], [], []
    if name == "north":
        n = plan["north"]
        for a in n["windows"]:
            patches += _sash(plan, a, plan["lower"], 1) + _sash(plan, a, plan["upper"], 1)
            gaps += [(*a, *plan["lower"]), (*a, *plan["upper"])]
        doors = [(n["door"], n["door"]["light"])]
    else:
        doors = [(plan["back_door"], None)] if name == "back" else []
    for d, light in doors:
        patches.append(Patch(*d["at"], *d["z"], 0.04, "door"))
        gaps.append((*d["at"], *d["z"]))
        if light:
            patches.append(Patch(*light[0], *light[1], 0.055, "glass"))
    out = skin(line, (0, long), (z0, z1), patches, face="red")
    faces, n = [], max(1, math.ceil(long / r["pitch"] - 1e-9))
    for i in range(n):  # each rib runs from the foot to the head but for the openings in its way
        a = (i + 0.5) * long / n
        levels = [z0 + 0.03]
        for a0, a1, h0, h1 in sorted(gaps, key=lambda g: g[2]):
            if a0 - 0.04 < a < a1 + 0.04:
                levels += [h0 - 0.06, h1 + 0.03]
        levels.append(z1 - 0.02)
        for p, q in zip(levels[::2], levels[1::2], strict=True):
            half = long / n / 2
            faces += sheeting.ribs(
                line, (a - half, a + half), partial(_span, (p, q)), long, r["wide"], r["out"]
            )
    return out, {"red": faces}


def _span(z, _a):
    return z


def roof(plan):
    """The roof as one closed slab, higher over the front, its sheet grey, its edge red."""
    n = plan["roof"]
    (s0, s1), (u0, u1), (front_, back) = n["s"], n["u"], n["top"]
    ring = [((s0, u0), front_), ((s1, u0), front_), ((s1, u1), back), ((s0, u1), back)]
    top = [(*p, z) for p, z in ring]
    low = [(*p, z - n["deep"]) for p, z in ring]
    edge = [[low[i], low[(i + 1) % 4], top[(i + 1) % 4], top[i]] for i in range(4)]
    return {"red": [*edge, low[::-1]], "steel": [top]}


def parts(plan):
    walls = plan["walls"]
    (s0, s1), (u0, u1) = walls["s"], walls["u"]
    ring = [(s0, u0), (s1, u0), (s1, u1), (s0, u1)]
    sides = [front(plan), *(side(plan, name) for name in ("north", "back", "south"))]
    shell = blocks.shell(ring, walls["foot"], walls["head"], {k: v[0] for k, v in enumerate(sides)})
    body = merged(shell, *(ribs for _, ribs in sides))
    body["red"] += body.pop("wall") + body.pop("dark")
    line, long = lines(plan)["front"]
    ledge = plan["ledge"]
    body["grey"] += block(line, (-0.02, long + 0.02), (-ledge["out"], 0.11), ledge["z"])
    body["grey"] += arches(plan)
    white = []
    for n in plan["boxes"]:  # at the heads of the inner posts and under the northern window
        white += block(line, [s - s0 for s in n["s"]], (-n["out"], 0.02), n["z"])
    a, z = plan["north"]["lamp"]
    white += block(lines(plan)["north"][0], (a - 0.1, a + 0.1), (-0.2, 0.02), (z - 0.08, z + 0.08))
    out = merged(body, roof(plan), {"white": white})
    return [("", list(out.items()), [])]
