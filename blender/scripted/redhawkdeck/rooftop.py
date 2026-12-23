"""What stands on Red Hawk Deck's roof: the chain-link fences, the lamp posts on the ramp walls, the
air unit in its enclosure, signs, bollards, cabinets and vents.

Pure: a part is (label, [(material key, faces), ...], rods); a rod is (material key, radius, foot,
head); a face is a ring of (s, u, z) that looks out.
"""

import json
import math
from itertools import pairwise
from pathlib import Path

from facade import blocks, grilles, masonry
from facade.lines import Line, steps

from . import structure

PROUD = 0.016  # m that flat things stand out from the wall behind them


def read():
    """The numbers: rooftop.json, which has no building of its own."""
    return json.loads((Path(__file__).parent / "rooftop.json").read_text())["rooftop"]


def netting(points, z):
    """Wire net between the points of a path in plan, each piece the same from both sides."""
    out = []
    for p, q in pairwise(points):
        line = Line(p, math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])))
        out += grilles.net(line, 0.0, math.dist(p, q), 0.0, z)
    return out


def corners(points):
    """The points of a path where it turns, and its ends."""
    out = [points[0]]
    for p, q, r in zip(points, points[1:], points[2:], strict=False):
        if abs((q[0] - p[0]) * (r[1] - q[1]) - (q[1] - p[1]) * (r[0] - q[0])) > 1e-9:
            out.append(q)
    return [*out, points[-1]]


def fence(f, key, points, posts, foot, rails):
    """Posts, rails and the net between the lowest and the highest rail along a path: (net faces,
    rods). `foot` gives a post's lower end at its place in plan."""
    points = corners(points)
    rods = [(key, f["post"], (*p, foot(*p)), (*p, rails[-1] + 0.03)) for p in posts]
    rods += [(key, f["rail"], (*p, z), (*q, z)) for z in rails for p, q in pairwise(points)]
    return netting(points, (rails[0], rails[-1])), rods


def fences(d, plan):
    """The black fences: behind the south cap and on the north parapet as the photographs show
    them, and those that go on where no photograph reaches."""
    f, top, nets, rods = plan["fences"], len(d["levels"]) - 1, ([], []), ([], [])

    def deck(s, u):
        return structure.surface(d, top, s, u) - 0.03

    def add(seen, *what):
        net, more = fence(f, *what)
        nets[seen].extend(net)
        rods[seen].extend(more)

    for seen, name in ((1, "south"), (0, "south_west")):
        r = f[name]
        ends, posts = ([(s, r["u"]) for s in r[k]] for k in ("from", "posts"))
        add(seen, r["key"], ends, posts, deck, r["rails"])
    r = f["ends"]
    for p, q in r["runs"]:
        n = len(steps(0.0, math.dist(p, q), r["pitch"])) - 1
        posts = [
            tuple(a + (b - a) * k / n for a, b in zip(p, q, strict=True)) for k in range(n + 1)
        ]
        add(0, r["key"], [p, q], posts[1:], deck, r["rails"])
    r = f["north"]
    posts = [(b + s, u) for b in r["blocks"] for s, u in r["posts"] if b + s < r["to"]]
    posts.append((r["to"], posts[-1][1]))
    split = next(k for k, p in enumerate(posts) if p[0] > r["seen_from"])
    for seen, some in ((0, posts[: split + 1]), (1, posts[split:])):
        own = some[:-1] if seen == 0 else some
        add(seen, r["key"], some, own, lambda _s, _u: r["foot"], r["rails"])
    return [
        ("_fences", [("wire", nets[1])], rods[1]),
        ("_fences_west_UNVERIFIED", [("wire", nets[0])], rods[0]),
    ]


def enclosure(d, plan):
    """The galvanised fence round the air unit: its south side is a part of the long fence."""
    f = plan["fences"]
    e, top, nets, rods = f["enclosure"], len(d["levels"]) - 1, [], []
    for u, places, high, end in zip(e["u"], e["posts"], e["tops"], e["ends"], strict=True):
        points = [(places[0], end), *((s, u) for s in places), (places[-1], end)]
        posts = [(s, u) for s in places]
        rails = sorted({145.54, e["rail"], high})

        def foot(s, u):
            return structure.surface(d, top, s, u) - 0.03

        net, more = fence(f, e["key"], points, posts, foot, rails)
        nets, rods = nets + net, rods + more
    return [("wire_zinc", nets)], rods


def lamps(d, plan, tops):
    """The lamp posts on the ramp walls: a square pole with two round heads across the wall."""
    p, out = plan["lamps"], {"lamp": [], "round lamp_head": [], "round lamp_dark": [], "lens": []}
    half = p["pole"] / 2
    for k, (side, s) in enumerate(p["at"]):
        u = sum(d["ramp_walls"][side]) / 2
        foot = structure.between(tops[side], s)
        z, line = foot + p["high"], Line((s, u), 0)
        wide, thick = p["plate"]
        out["lamp"] += masonry.block(line, (-half, half), (-half, half), (foot - 0.02, z + 0.02))
        ring = (-wide / 2, wide / 2)
        out["lamp"] += masonry.block(line, ring, ring, (foot - 0.02, foot + thick))
        long, high = p["arm"]
        way = (-long, long)
        out["lamp"] += masonry.block(line, (-high / 2, high / 2), way, (z - 0.02, z + high - 0.02))
        key = "round lamp_dark" if k in p["dark"] else "round lamp_head"
        for v in (-p["out"], p["out"]):
            shape = [(r, z - 0.04 + h) for r, h in p["head"]]
            skin, ends = blocks.turned((s, u + v), shape, p["sides"])
            out[key] += skin
            out[key.split()[1]] = out.get(key.split()[1], []) + ends
            r, deep = p["lens"]
            glass = [(r, z - 0.04 - deep), (r, z - 0.03)]
            skin, ends = blocks.turned((s, u + v), glass, p["sides"])
            out["lens"] += skin + ends
    return list(out.items())


def unit(plan):
    """The air unit: a grey case under a pale roof with standing seams, two coolers at its west end,
    a door and dark panels in its south face."""
    p, out = plan["unit"], {"unit": [], "unit_roof": [], "case_dark": [], "dark": [], "sign": []}

    def add(key, b, z=None):
        out[key] += blocks.box(b["s"], b["u"], z or b["z"])

    add("unit", p["body"])
    add("unit_roof", p["roof"])
    add("case_dark", p["coolers"])
    add("case_dark", p["coolers_back"])
    r, m = p["roof"], p["seams"]
    s = m["first"]
    while s < r["s"][1] - 0.1:
        ends = (s - m["wide"] / 2, s + m["wide"] / 2)
        u = (r["u"][0] + 0.02, r["u"][1] - 0.02)
        out["unit_roof"] += blocks.box(ends, u, (r["z"][1] - 0.02, r["z"][1] + m["high"]))
        s += m["pitch"]
    face = p["body"]["u"][0]
    flat = (face - PROUD, face + 0.02)
    out["dark"] += blocks.box(p["door"]["s"], flat, p["door"]["z"])
    for ends in p["panels"]:
        out["case_dark"] += blocks.box(ends, flat, p["panel_z"])
    east = p["body"]["s"][1]
    out["sign"] += blocks.box((east - 0.02, east + PROUD), p["sign"]["u"], p["sign"]["z"])
    return list(out.items())


def on_walls(d, plan):
    """What hangs on the ramp walls: signs, the white joints between the wall's panels, the box and
    pipes under a lamp, a bell, and the post with a box."""
    south, north = d["ramp_walls"]["south"][0], d["ramp_walls"]["north"][0]
    signs = [
        ring
        for s0, s1, z0, z1 in plan["signs"]["north"]
        for ring in blocks.box((s0, s1), (north - PROUD - 0.004, north + 0.02), (z0, z1))
    ]
    j, white = plan["joints"], []
    for face, places in ((south, j["south"]), (north, j["north"])):
        for s in places:
            ends = (s - j["wide"] / 2, s + j["wide"] / 2)
            white += blocks.box(ends, (face - PROUD, face + 0.02), j["z"])
    b = plan["wall_box"]
    case = blocks.box(b["s"], (north - b["deep"], north + 0.02), b["z"])
    s, z = b["camera"]
    camera = blocks.box((s - 0.09, s + 0.09), (north - 0.28, north + 0.02), (z - 0.06, z + 0.06))
    s, z, r = b["bell"]
    turn = [2 * math.pi * k / 12 for k in range(12)]
    front, back = (
        [(s + r * math.cos(t), u, z + r * math.sin(t)) for t in turn]
        for u in (north - 0.09, north + 0.02)
    )
    bell = [front, back[::-1]]
    bell += [[front[k - 1], back[k - 1], back[k], front[k]] for k in range(12)]
    g = plan["guard_post"]
    h = g["wide"] / 2
    post = blocks.box((g["s"] - h, g["s"] + h), (south - 2 * h, south + 0.02), g["z"])
    box = blocks.box(g["box"]["s"], (south - g["box"]["deep"], south + 0.02), g["box"]["z"])
    lo, hi = b["pipes_z"]
    pipes = [("conduit", 0.013, (s, north - 0.015, lo), (s, north - 0.015, hi)) for s in b["pipes"]]
    pieces = [("sign", signs + camera), ("joint", white), ("case", case), ("red_case", bell)]
    return [*pieces, ("lamp", post), ("case_dark", box)], pipes


def small(plan):
    """Bollards, cabinets, vents and single poles."""
    out, b = {}, plan["bollards"]
    for s, u, z in b["at"]:
        skin, ends = blocks.turned((s, u), [(b["radius"], 144.0), (b["radius"], z)], 10)
        out.setdefault("round bollard", []).extend(skin)
        out.setdefault("bollard", []).extend(ends)
    for c in plan["cabinets"]:
        out.setdefault(c["key"], []).extend(blocks.box(c["s"], c["u"], c["z"]))
    for v in plan["vents"]:
        (s, u), (w, z0, z1) = v["at"], v["curb"]
        out.setdefault("case", []).extend(blocks.box((s - w, s + w), (u - w, u + w), (z0, z1)))
        skin, ends = blocks.turned((s, u), v["shape"], 16)
        out.setdefault("round vent", []).extend(skin)
        out.setdefault("vent", []).extend(ends)
    rods = [(p["key"], p["radius"], *((*p["at"], z) for z in p["z"])) for p in plan["poles"]]
    return list(out.items()), rods


def parts(d, tops):
    """[(label, [(material key, faces), ...], rods), ...]; `tops` are the ramp walls' tops."""
    plan = read()
    hung, pipes = on_walls(d, plan)
    things, poles = small(plan)
    fenced, rods = enclosure(d, plan)
    return [
        *fences(d, plan),
        ("_lamps", lamps(d, plan, tops), []),
        ("_unit", unit(plan) + fenced, rods),
        ("_things", hung + things, pipes + poles),
    ]
