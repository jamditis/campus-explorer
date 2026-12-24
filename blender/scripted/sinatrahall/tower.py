"""The tower in the middle: its windows and glazed strip, the white cornice, the stage with arched
windows between scrolled corner pieces, its hip roof and the lantern; and behind it the core with a
flat roof. Pure; every number stands in tower.json."""

import math
from itertools import pairwise

from facade import blocks, framed, lowroof, metalroof
from facade.mass import Mass
from facade.patchwork import Piece, arched, around, box

from .common import ball, stacked


def parts(plan):
    core, rear = _core(plan)
    return [
        ("", _body(plan), []),
        ("_stage", _stage(plan), []),
        ("_roof", _roof(plan), _rods(plan)),
        ("_lantern", *_lantern(plan)),
        ("_core", core, []),
        ("_core_rear_UNVERIFIED", rear, []),
    ]


def _bars(rows, t):
    out = [z + k * t for z in rows for k in (-1, -1 / 3, 1 / 3, 1)]
    rows = sorted(rows)
    return sorted(out + [(a + b) / 2 for a, b in zip(rows, rows[1:], strict=False)])


def _body(p):
    c, h, w = p["axis"], p["half"], p["window"]
    m = Mass((c - h, c + h), (p["front"], p["back"]), p["z"])
    m.patch("east", (c - h, c + h), (p["z"][0], p["grey"]), 0.0, "grey")
    for side in ("north", "south"):
        m.patch(side, (p["front"], p["back"]), (p["z"][0], p["grey"]), 0.0, "grey")
    rows, t = p["rows"], w["tall"]
    spans = [p["side"]["top"], *((z - t, z + t) for z in rows[1:])]
    for z in spans:  # the band round the top windows runs over the belt
        n = {**w, "proud": 0.04} if z is spans[0] else w
        for off in (-p["side"]["off"], p["side"]["off"]):
            places = c + off - p["side"]["half"], c + off + p["side"]["half"]
            framed.window(m, "east", places, z, n, (1, 3))
    n = p["north"]
    for z in rows:
        places = n["at"] - n["half"], n["at"] + n["half"]
        framed.window(m, "north", places, (z - t, z + t), w, (1, 3))
    _strip(m, p)
    belts, g = [], p["middle"]["half"] + w["side"]
    b = p["belt"]
    z = b["z"]
    shape = [(-0.05, z), (b["out"], z), (b["out"], z + b["tall"]), (-0.05, z + b["tall"])]
    belts += blocks.strip([(c - h + 0.02, 0), (c - g, 0)], shape)
    belts += blocks.strip([(c + g, 0), (c + h, 0), (c + h, 3.32)], shape)
    j = p["joint"]
    t = j["wide"] / 2
    for z in j["z"]:
        for side, places in (("east", (c - h + 0.03, c - g)), ("east", (c + g, c + h - 0.03)),
                             ("north", (0.03, 3.3))):  # fmt: skip
            m.patch(side, places, (z - t, z + t), j["deep"], "wall")
    m.patch("east", (c - t, c + t), j["over"], j["deep"], "wall")
    # the sheet of the wing's roof turned up against the tower, under the cornice
    m.patch("south", p["flashing"]["u"], p["flashing"]["z"], 0.0, "red")
    n = p["cornice"]
    path = [(c - h, n["south"]), (c - h, 0), (c + h, 0), (c + h, n["north"])]
    cornice = blocks.strip(path, [tuple(v) for v in n["ring"]])
    n = p["outlet"]
    outlet = blocks.box(n["s"], n["u"], n["z"])
    return [*m.faces("wall", "roof").items(), ("wall", belts), ("white", cornice + outlet),
            ("roof", _deck(p))]  # fmt: skip


def _strip(m, p):
    """The window over the glazed strip, and the strip with its thick post, down to the roof of
    the passage."""
    c, n, w = p["axis"], p["middle"], p["window"]
    half, post = n["half"], n["post"] / 2
    bars = _bars(p["rows"], w["tall"])
    for z, rails in ((n["top"], None), (n["z"], bars)):
        framed.surround(m, "east", (c - half, c + half), z, w)
        if rails is None:
            rails = [z[0] + (z[1] - z[0]) * k / 3 for k in (1, 2)]
        rails = [r for r in rails if z[0] + 0.15 < r < z[1] - 0.15]
        m.patch("east", (c - half, c + half), z, w["back"], "bronze")
        for a, b in ((c - half + 0.045, c - post), (c + post, c + half - 0.045)):
            edges = [z[0] + 0.0225, *rails, z[1] - 0.0225]
            for low, high in zip(edges, edges[1:], strict=False):
                pane = (low + 0.0275, high - 0.0275)
                m.patch("east", (a, b), pane, w["back"] + w["deep"], "glass")


def _deck(p):
    """The low dark roof between the cornice and the stage."""
    c, h, o, (z0, z1) = p["axis"], p["half"], p["deck"]["out"], p["deck"]["z"]
    (s0, s1), (u0, _) = p["stage"]["s"], p["stage"]["u"]
    end = p["stage"]["u"][1]
    k = p["deck"]["in"]
    low = [(c - h - o, -o, z0), (c + h + o, -o, z0), (c + h + o, end, z0), (c - h - o, end, z0)]
    high = [(s0 - k, u0 - k, z1), (s1 + k, u0 - k, z1), (s1 + k, end, z1), (s0 - k, end, z1)]
    tops = [[low[i], low[(i + 1) % 4], high[(i + 1) % 4], high[i]] for i in (0, 1, 3)]
    sides, under = lowroof.body([*tops, high], z0 - 0.02)
    return [*tops, high, *sides, *under]


def _stage(p):
    n = p["stage"]
    m = Mass(n["s"], n["u"], n["z"])
    middle = sum(n["s"]) / 2
    for off in (-n["off"], n["off"]):
        _arch(m, "east", middle + off, n["foot"], n)
    for u, foot in n["side"]:
        _arch(m, "south", u, foot, n)
        _arch(m, "north", u, foot, n)
    walls = [*_scrolls(p), *_belts(n)]
    return [*m.faces("wall", "wall").items(), ("wall", walls), ("bronze", _sills(p))]


def _belts(n):
    """The two flat bands that tie the bands round the windows together and turn the corners, so
    that the plaster between them lies in panels. The lower one ends at the sides' first window."""
    k = n["half"] + n["ring"] - 0.02
    (s0, s1), (u0, u1) = n["s"], n["u"]
    left, right = ((s0 + s1) / 2 + v for v in (-n["off"], n["off"]))
    (near, _), (far, _) = n["side"]
    faces = []
    for low, high in n["belts"]:
        shape = [(-0.05, low), (0.022, low), (0.022, high), (-0.05, high)]
        faces += blocks.strip([(s0, near - k), (s0, u0), (left - k, u0)], shape)
        faces += blocks.strip([(left + k, u0), (right - k, u0)], shape)
        faces += blocks.strip([(right + k, u0), (s1, u0), (s1, near - k)], shape)
        if low > max(foot for _, foot in n["side"]):
            for a, b in ((near + k, far - k), (far + k, u1 - 0.1)):
                faces += blocks.strip([(s0, b), (s0, a)], shape)
                faces += blocks.strip([(s1, a), (s1, b)], shape)
    return faces


def _openings(n):
    """The arched windows of the stage: (side, middle, foot)."""
    middle = sum(n["s"]) / 2
    out = [("east", middle + off, n["foot"]) for off in (-n["off"], n["off"])]
    return out + [(side, u, foot) for side in ("south", "north") for u, foot in n["side"]]


def _arch(m, side, c, foot, n):
    """One round-headed window: a raised band down to the sill, a frame, two bars, three panes."""
    h, b, r, w = n["half"], n["bar"], n["ring"], 0.09
    a0, a1 = m.a(side, c - h, c + h)
    crown = n["crown"]
    band = arched(a0 - r, a1 + r, foot, crown + r)
    hole = arched(a0, a1, foot, crown)
    # the lowest light is a sash of its own with a stouter frame
    edges, panes = [(foot, foot + n["sash"])], []
    edges += [(z - t / 2, z + t / 2) for z, t in n["bars"] if z > foot + 0.2]
    for (_, low), (high, _) in pairwise(edges):
        panes.append(box(a0 + b, a1 - b, low, high))
    panes.append(arched(a0 + b, a1 - b, edges[-1][1], crown - b))
    pieces = [Piece(_ring_piece(band, hole), -0.04, "wall")]
    pieces += [Piece(f, w, "bronze", "bronze") for f in around(hole, panes)]
    pieces += [Piece(f, w + 0.025, "glass", "bronze") for f in panes]
    m.inlay(side, pieces, band, 0.04)


def _ring_piece(band, hole):
    """The band between two round-headed outlines that share their foot, as one ring."""
    return [band[0], hole[0], *hole[:1:-1], hole[1], *band[1:]]


def _sills(p):
    """The dark sheet on the sill of each arched window."""
    n = p["stage"]
    m, faces = Mass(n["s"], n["u"], n["z"]), []
    for side, c, foot in _openings(n):
        a0, a1 = m.a(side, c - n["half"] - 0.04, c + n["half"] + 0.04)
        shape = [(-0.08, foot - 0.05), (0.06, foot - 0.05), (0.06, foot - 0.02),
                 (-0.08, foot + 0.02)]  # fmt: skip
        line = m.line(side)
        faces += blocks.strip([line.at(a0), line.at(a1)], shape)
    return faces


def _scrolls(p):
    """The curved buttresses that stand across the stage's two front corners."""
    n, (s0, s1), u0 = p["scroll"], p["stage"]["s"], p["stage"]["u"][0]
    faces, h, k = [], n["half"], math.sqrt(0.5)
    for s, way in ((s0, -1), (s1, 1)):
        out, across = (way * k, -k), (k, way * k)
        rows = [
            [(s + r * out[0] + e * across[0], u0 + r * out[1] + e * across[1], z)
             for r, z in n["ring"]]
            for e in (-h, h)
        ]  # fmt: skip
        made = lowroof.tube(rows)
        faces += made
    return faces


def _roof(p):
    n = p["roof"]
    c, m, h = p["axis"], n["middle"], n["half"]
    edge = h - 0.03
    rect = (c - edge, c + edge, m - edge, m + edge)
    planes = metalroof.hip(rect, n["lip"] + 0.03 * n["rise"], n["rise"])
    made = metalroof.sheet(planes, n["sheet"])
    red, clamps = made["red"] + metalroof.caps(planes, n["caps"]), []
    ring = [(c - h, m - h), (c + h, m - h), (c + h, m + h), (c - h, m + h)]
    for p0, p1 in zip(planes[0][:1] + planes[1][:1] + planes[2][:1] + planes[3][:1],
                      planes[1][:1] + planes[2][:1] + planes[3][:1] + planes[0][:1],
                      strict=True):  # fmt: skip
        bars, held = metalroof.rail_apart(p0, p1, n["rise"], n["rail"], 0.5)
        red, clamps = red + bars, clamps + held
    eave = metalroof.eave(ring, n["lip"], n["eave"], closed=True)
    arms, shape = [], [(o, n["lip"] + z) for o, z in p["bracket"]["ring"]]
    stage = Mass(p["stage"]["s"], p["stage"]["u"], p["stage"]["z"])
    for side in ("east", "north", "west", "south"):
        middle = sum(p["stage"]["s" if side in ("east", "west") else "u"]) / 2
        for off in n["bracket"]:
            (a,) = stage.a(side, middle + off)
            arms += lowroof.bracket(stage.line(side), a, p["bracket"]["wide"], shape)
    return [("red", red), ("clamp", clamps), ("soffit", made["soffit"] + eave["soffit"]),
            ("bronze", eave["bronze"] + arms)]  # fmt: skip


def _rods(p):
    """The lightning rods at the eave's corners."""
    n, c = p["roof"], p["axis"]
    z = n["lip"] + (n["half"] - max(abs(v) for v in n["rods"][0])) * n["rise"]
    feet = [(c + s, n["middle"] + u) for s, u in n["rods"]]
    return [("steel", 0.008, (*at, z), (*at, z + 0.55)) for at in feet]


def _lantern(p):
    """The white lantern on the roof's point with a niche in each side, its stepped cap, and a
    ball and a spike on it: (parts, rods)."""
    n, c, m = p["lantern"], p["axis"], p["roof"]["middle"]
    h = n["half"]
    z0, z1, w = n["foot"]
    foot = stacked((c - w, c + w), (m - w, m + w), [(0, z0), (0, z1)])
    body = Mass((c - h, c + h), (m - h, m + h), n["z"])
    v = n["niche"]
    for side, middle in (("east", c), ("west", c), ("north", m), ("south", m)):
        a0, a1 = body.a(side, middle - v["half"], middle + v["half"])
        hole = arched(a0, a1, *v["z"], 16)
        body.inlay(side, [Piece(hole, v["deep"], "white", "white")], hole)
    cap = stacked((c, c), (m, m), n["cap"])
    z, r = n["ball"]
    skin, ends = ball((c, m), z, r, [(0.08, n["cap"][-1][1] - 0.02), (0.08, z - 0.13)], 8, 16)
    spike, tips = blocks.turned((c, m), [tuple(v) for v in n["cone"]], 14)
    made = [("red", foot), *body.faces("white", "white").items(), ("white", cap)]
    made += [("round white", skin + spike), ("white", ends + tips)]
    top = n["cone"][-1][1]
    return made, [("steel", 0.008, (c, m, top - 0.02), (c, m, n["rod"]))]


def _core(p):
    """The core behind the tower with its parapet, and its rear wall as a part of its own."""
    n, c, h = p["core"], p["axis"], p["half"]
    s, (u0, u1), split = (c - h, c + h), n["u"], n["u"][1] - n["rear"]
    ways = [n["inset"], n["inset"], 0, n["inset"]]
    z = p["z"][0] - 0.02, n["top"]
    core, rear = Mass(s, (u0, split), z), Mass(s, (split, u1), z)
    for m in (core, rear):
        for side in ("north", "south", *(("west",) if m is rear else ())):
            places = s if side == "west" else (m.ring[0][1], m.ring[2][1])
            m.patch(side, places, (z[0], p["grey"]), 0.0, "grey")
    k, t = n["coping"]["out"], n["coping"]["tall"]
    shape = [(-n["inset"] - k, z[1]), (k, z[1]), (k, z[1] + t), (-n["inset"] - k, z[1] + t)]
    ring = [(s[0], u0), (s[1], u0), (s[1], u1), (s[0], u1)]
    parts = [*core.faces("wall", "roof", ways, n["roof"]).items(),
             ("white", blocks.loop(ring, shape)), *_plant(n)]  # fmt: skip
    pipes = []
    for side, (u, low, high) in n["pipes"].items():
        out, x = (-1, s[0]) if side == "south" else (1, s[1])
        path = [(x - 0.1 * out, u, high), (x + 0.11 * out, u, high), (x + 0.11 * out, u, low)]
        skin, ends = lowroof.pipe(lowroof.rounded(path, 0.07), 0.055, 8)
        pipes += [*skin, *ends]
        a, b = sorted((x - 0.03 * out, x + 0.2 * out))
        pipes += blocks.box((a, b), (u - 0.14, u + 0.14), (high - 0.12, high + 0.12))
    parts.append(("bronze", pipes))
    band = [(-0.05, n["band"][0]), (0.03, n["band"][0]), (0.03, n["band"][1]),
            (-0.05, n["band"][1])]  # fmt: skip
    bands = blocks.strip([(s[1], 19.6), (s[1], u1), (s[0], u1), (s[0], 16.25)], band)
    # a core behind the upright seams between the two parts of the side walls
    seams = blocks.box((s[0] + 0.02, s[1] - 0.02), (split - 0.1, split + 0.1),
                       (z[0] + 0.05, n["roof"] - 0.1))  # fmt: skip
    return parts, [*rear.faces("wall", "wall").items(), ("wall", seams), ("trim", bands)]


def _plant(n):
    """What stands on the core's roof: a hatch, two round ventilators and a pipe."""
    foot = n["roof"] - 0.03
    (s, u, top) = n["hatch"]
    steel = blocks.box(s, u, (foot, top - 0.08))
    steel += stacked(s, u, [(0.05, top - 0.08), (0.05, top - 0.02), (0.0, top)])
    rounds = []
    for at in n["domes"]:
        shape = [(0.26, foot), (0.26, foot + 0.2), (0.45, foot + 0.22), (0.45, foot + 0.3),
                 (0.36, foot + 0.38), (0.16, foot + 0.43), (0.16, foot + 0.5)]  # fmt: skip
        skin, ends = blocks.turned(at, shape, 16)
        rounds, steel = rounds + skin, steel + ends
    skin, ends = blocks.turned(n["stack"], [(0.06, foot), (0.06, foot + 0.5)], 10)
    return [("steel", steel), ("round steel", rounds), ("vent", [*skin, *ends])]
