"""The two baroque portals of Morehead Hall: a bay with a doorcase between fluted pilasters, a tall
round-headed window over it, a cornice, and a small gable with an oval window before a tiled roof.

Pure. One portal is drawn as seen from outside, `a` to the right from its middle and `d` into the
bay from its face, and built twice; faces are rings of (s, u, z) that look out.
"""

import math

from facade import blocks, lowroof, masonry, patchwork
from facade.lines import Line
from facade.patchwork import Piece, arc, arched, around, box
from facade.relief import merged

from . import carving, forms, serifs, sign


def path(line, points):
    return [line.at(*p) for p in points]


def band(i, o, foot, spring):
    """What lies between two round-headed outlines of the half widths i and o."""
    return [(i, foot), (o, foot), *arc((0, spring), o, 0, 180, 28), (-o, foot), (-i, foot),
            *arc((0, spring), i, 180, 0, 28)]  # fmt: skip


def doorway(i, o, foot, top, head):
    """What lies between two square-headed outlines: half widths, foot, both heads."""
    return [
        (-o, foot),
        (-i, foot),
        (-i, head),
        (i, head),
        (i, foot),
        (o, foot),
        (o, top),
        (-o, top),
    ]


def fan(v, spring, d):
    """The half round over the window: rays from a hub, and one ring across them."""
    r, f = v["half"], v["fan"]
    e, hub, mid, n = r - f["rim"], f["hub"], f["ring"], f["rays"]
    rows, out = {q: [] for q in (hub, mid - 0.011, mid + 0.011, e)}, []
    turn = [(180 * i / n + (1.0 if i else 2.5), 180 * (i + 1) / n - (1.0 if i < n - 1 else 2.5))
            for i in range(n)]  # fmt: skip
    for q, points in rows.items():
        for a, b in turn:
            points += arc((0, spring), q, a, b, 3)
    levels = list(rows.values())
    for k in (0, 2):
        low, high = levels[k], levels[k + 1]
        for i in range(n):
            j = 4 * i
            out.append(Piece([*low[j : j + 4][::-1], *high[j : j + 4]], d + 0.02, "glass"))
            if i:
                bar = [low[j], low[j - 1], high[j - 1], high[j]]
                out.append(Piece(bar[::-1] if patchwork.area(bar) < 0 else bar, d, "frame"))
    left, right = (-hub, spring), (hub, spring)
    out.append(Piece([*levels[1][::-1], *levels[2]], d, "frame"))
    out.append(Piece([left, right, *levels[0]], d, "frame"))
    inner = [q[-1] for q in levels] + levels[3][-2:0:-1] + [q[0] for q in levels[::-1]]
    edge = [*arc((0, spring), e + 0.012, 0, 180, 28), left, *inner, right]
    rim = [*arc((0, spring), r, 0, 180, 28), *arc((0, spring), e + 0.012, 180, 0, 28)]
    return [*out, Piece(edge, d, "frame"), Piece(rim, v["deep"] - 0.01, "frame")]


def window(v, sash):
    """The round-headed opening and what fills it, up from its foot."""
    h, spring, d = v["half"], v["crown"] - v["half"], v["deep"]
    s = {**sash, "front": d, "sash": d + 0.09, "sill": 0.07, "panes": [2, 2]}
    (z0, z1), (p0, p1), (y0, y1) = v["lower"], v["panel"], v["upper"]
    out = forms.pair(0, h, (z0, z1), v["meet"], {**s, "sill": 0.19})
    out += [
        Piece(r, d, "frame")
        for r in around(box(-h, h, p0 + 0.045, p1), [box(-0.72, 0.72, p0 + 0.06, p1 - 0.05)])
    ]
    out.append(Piece(box(-h, h, p0, p0 + 0.045), d - 0.03, "frame"))  # the ledge under it
    y, r = (p0 + p1) / 2 + 0.01, 0.085  # two long fields and a round one in the carved border
    long = [
        (0.13 + r, y - r),
        (0.62, y - r),
        (0.62, y + r),
        *arc((0.13 + r, y), r, 90, 270, 10)[:-1],
    ]
    sunk = [arc((0, y), r - 0.01, 0, 345, 23), long, [(-a, w) for a, w in reversed(long)]]
    board = box(-0.72, 0.72, p0 + 0.06, p1 - 0.05)
    out += [Piece(q, d + 0.025, "carved") for q in around(board, sunk)]
    out += [Piece(q, d + 0.055, "carved") for q in sunk]
    out += forms.pair(0, h, (y0, y1), (y0 + y1) / 2, s)
    out.append(Piece(box(-h, h, y1, spring), d - 0.03, "frame"))
    return out + fan(v, spring, v["fan"]["deep"])


def door(v, z, foot):
    """The glazed door between two glazed side lights, under a carved panel; `z` is its sill."""
    h, d, f, s = v["half"], v["deep"], v["leaf"], v["side"]
    (p0, p1), (y, r), q = v["panel"]["z"], v["panel"]["ring"], v["panel"]["slots"]
    e, k = h - 0.09, f["half"]
    panel, leaf = box(-e, e, p0, p1), box(-k, k, z + 0.012, f["head"])
    lights = [box(-s["a"][1], -s["a"][0], z + s["foot"], f["head"] - 0.08),
              box(*s["a"], z + s["foot"], f["head"] - 0.08)]  # fmt: skip
    glass = box(-k + f["stile"], k - f["stile"], z + f["foot"], f["head"] - f["stile"])
    out = [Piece(box(-h, h, foot, z), 0, "step"), Piece(glass, d + 0.135, "glass")]
    inner = box(-e, e, z + 0.006, p0 - 0.03)  # the dark frame of the door stands behind the other
    out += [Piece(p, d, "frame") for p in around(box(-h, h, z, v["head"]), [panel, inner])]
    out += [Piece(p, d + 0.06, "door") for p in around(inner, [leaf, *lights])]
    out += [Piece(p, d + 0.1, "door") for p in around(leaf, [glass])]
    out += [Piece(p, d + 0.1, "glass") for p in lights]
    # the panel: a round field in the middle, half ones at both ends, flutes between them
    turn = math.degrees(math.acos(-0.02 / r))
    sunk = [arc((0, y), r, 0, 360 * 23 / 24, 23), arc((e + 0.014, y), r, turn, 360 - turn, 14)]
    sunk.append([(-a, w) for a, w in reversed(sunk[1])])
    for i in range(int((q["to"] - q["from"]) / q["pitch"] + 0.01)):
        a = q["from"] + i * q["pitch"]
        sunk += [box(a, a + q["wide"], *q["z"]), box(-a - q["wide"], -a, *q["z"])]
    out += [Piece(p, d + 0.02, "carved") for p in around(panel, sunk)]
    return out + [Piece(p, d + 0.05, "carved") for p in sunk]


def fittings(line, v, z):
    """The leads on the door's glass, thin strips that stand clear of it, and the lever handle."""
    f, d, out = v["leaf"], v["deep"] + 0.06, []
    k, w, (n, m) = f["half"] - f["stile"], f["lead"] / 2, f["panes"]
    z0, z1 = z + f["foot"], f["head"] - f["stile"]
    for i in range(1, n):
        a = -k + 2 * k * i / n
        out += masonry.block(line, (a - w, a + w), (d + 0.056, d + 0.08), (z0 - 0.01, z1 + 0.01))
    for j in range(1, m):
        y = z0 + (z1 - z0) * j / m
        out += masonry.block(line, (-k - 0.01, k + 0.01), (d + 0.06, d + 0.08), (y - w, y + w))
    a, (z0, z1) = f["half"] - f["stile"] / 2, f["handle"]
    out += masonry.block(line, (a - 0.028, a + 0.028), (d + 0.025, d + 0.05), (z0, z1))
    y = z0 + 0.4 * (z1 - z0)
    out += masonry.block(line, (a - 0.012, a + 0.012), (d - 0.02, d + 0.03), (y - 0.012, y + 0.012))
    return out + masonry.block(
        line, (a - 0.012, a + 0.12), (d - 0.04, d - 0.02), (y - 0.01, y + 0.01)
    )


def front(line, plan):
    """The bay's face with its openings and the flat bands round them."""
    b, w, v, hood = plan["bay"], plan["window"], plan["door"], plan["surround"]
    h, foot, top, spring = b["half"], b["foot"], b["top"], w["crown"] - w["half"]
    (o, head, out0), (i, inner, out1) = v["surround"]
    low = foot + 0.1  # under the ground the face is plain, so that the shell closes
    pieces = [
        *window(w, plan["sash"]),
        *door(v, plan["step"]["top"] + plan["step"]["threshold"], low),
        Piece(box(-h, h, foot, low), 0, "wall"),
    ]
    pieces += [
        Piece(doorway(i, o, low, head, inner), -out0, "trim"),
        Piece(doorway(v["half"], i, low, inner, v["head"]), -out1, "trim"),
        Piece(box(-h, -o, low, head), 0, "wall"),
        Piece(box(o, h, low, head), 0, "wall"),
    ]
    halves = [*(s[0] for s in hood["steps"]), w["half"]]
    for (q, out), r in zip(hood["steps"], halves[1:], strict=True):
        pieces.append(Piece(band(r, q, w["foot"], spring), -out, "trim"))
    ring = arched(-halves[0], halves[0], w["foot"], hood["crown"])
    pieces += [Piece(r, 0, "wall") for r in around(box(-h, h, head, top), [ring])]
    moved = Line(line.at(0), 0)
    return patchwork.skin(moved, pieces)


def bay(line, plan):
    b, h = plan["bay"], plan["bay"]["half"]
    ring = [line.at(-h), line.at(h), line.at(h, b["back"]), line.at(-h, b["back"])]
    out = blocks.shell(ring, b["foot"], b["top"], {0: front(line, plan)})
    out["wall"] += out.pop("dark")
    round_ = [(-h, 2.4), (-h, 0), (h, 0), (h, 2.4)]
    out["trim"] += blocks.strip(path(line, round_), [tuple(p) for p in plan["cornice"]])
    out["trim"] += blocks.strip(path(line, round_), [tuple(p) for p in plan["frieze"]["string"]])
    low, x = [tuple(p) for p in b["plinth"]], plan["door"]["surround"][0][0] + 0.02
    for side in ([(-h, 0.8), (-h, 0), (-x, 0)], [(x, 0), (h, 0), (h, 0.8)]):
        out["wall"] += blocks.strip(path(line, side), low)
    return out


def step(line, v):
    """The slab before the door."""
    return masonry.block(line, (-v["half"], v["half"]), (-v["out"], 0.02), (v["foot"], v["top"]))


def seams(line, plan):
    """The metal where roofs meet at a portal: a valley down each side of the cross roof, and a
    strip up the bay's sides where the main roof runs against them."""
    r, b, h = plan["roof"], plan["back"], plan["bay"]["half"]
    fall, w = (b["ridge"] - b["foot"] - 0.05) / b["half"], r["valley"]

    # in plan the valley runs along (1, -fall / slope); (da, du) is square to it, up the main roof
    long = math.hypot(fall, r["slope"])
    da, du = fall / long, r["slope"] / long

    def main(p):
        return r["eave"] + r["slope"] * (p[1] - r["edge"])

    def section(a, more):
        """The valley's cross section, square to its run, where it is `a` from the ridge."""
        z = b["ridge"] - fall * a
        u = (z - r["eave"]) / r["slope"] + r["edge"]
        ring = []
        for dz in (0.02, -0.03):
            row = [(a - w * da, u - w * du, z + fall * w * da), (a, u, z),
                   (a + w * da, u + w * du, z + r["slope"] * w * du)]  # fmt: skip
            ring.append([(*line.at(more * x, y - plan["face"]), v + dz) for x, y, v in row])
        return [*ring[0], *reversed(ring[1])]

    out = []
    for s in (-1, 1):
        out += forms.outward(lowroof.tube([section(b["half"] - 0.02, s), section(0.35, s)]))
    z0, z1, o = r["flash"]
    deep = (plan["cornice"][0][1] - r["eave"]) / r["slope"] + r["edge"] - plan["face"]
    for run in ((Line(line.at(h), 90), 0.02, deep), (Line(line.at(-h, deep), 270), 0, deep - 0.02)):
        out += lowroof.flash([run], main, z0, z1, o)
    return out


def upright(line, ring, z):
    """An outline in (a, d) carried up from one height to another."""
    return forms.outward(lowroof.tube([[(*line.at(*p), y) for p in ring] for y in z]))


def order(line, v):
    """The doorcase's columns and what they carry: (trim, letters)."""
    p, c, o, out = v["pilaster"], v["capital"], v["order"], []
    for x in (-p["at"], p["at"]):
        n, h, f = p["flutes"], p["half"], -p["out"]
        ring, w = [(x - h, 0.02), (x - h, f)], 2 * h / (n + 0.4)
        for i in range(n):
            a = x - h + (i + 0.35) * w
            ring += [(a, f), (a + 0.15 * w, f + 0.8 * p["deep"]), (a + 0.35 * w, f + p["deep"]),
                     (a + 0.55 * w, f + 0.8 * p["deep"]), (a + 0.7 * w, f)]  # fmt: skip
        ring += [(x + h, f), (x + h, 0.02)]
        out += upright(line, ring, p["shaft"])
        (z0, z1), g = p["base"], h + 0.055
        out += masonry.block(line, (x - g, x + g), (f - 0.055, 0.02), (z0, z1 - 0.12))
        for k, y0, y1 in ((0.04, z1 - 0.12, z1 - 0.05), (0.02, z1 - 0.05, z1)):
            out += masonry.block(line, (x - h - k, x + h + k), (f - k, 0.02), (y0, y1))
        q = c["half"]
        out += masonry.block(line, (x - h, x + h), (f - 0.035, 0.02), c["echinus"])
        out += masonry.block(line, (x - q, x + q), (f - 0.05, 0.02), c["abacus"])
        at, y, r = c["volute"]
        for s in (-1, 1):
            out += forms.coil(line, (x + s * at, y), r, -f + 0.052, s, 1.7, 90, 0.26, 0.014, 7)
        for i in range(5):
            out += forms.boss(line, (x + (i - 2) * 0.05, 138.03), (0.018, 0.036), -f + 0.055, 8)
        m = o["out"] + o["break"]
        outer, inner = (
            box(x - 0.24, x + 0.24, 138.45, 138.64),
            box(x - 0.19, x + 0.19, 138.49, 138.6),
        )
        for part in around(outer, [inner]):
            out += forms.plate(line, part, m + 0.016, -m + 0.01)
    h, m, k = o["half"], -o["out"], o["from"]
    n = m - o["break"]
    way = [(-h, 0.04), (-h, n), (-k, n), (-k, m), (k, m), (k, n), (h, n), (h, 0.04)]
    out += blocks.strip(path(line, way), [tuple(q) for q in v["course"]])
    out += teeth(line, way, v["dentil"])
    t = v["letters"]
    word = serifs.word(
        line, "MOREHEAD HALL", t["a"], t["z"], (o["out"] - 0.01, o["out"] + t["thick"])
    )
    return out, word


def teeth(line, way, v):
    """The dentils along the front runs of the doorcase's cornice."""
    out, w = [], v["wide"]
    for (a0, d), (a1, e) in zip(way, way[1:], strict=False):
        if d != e:
            continue
        n = round((a1 - a0) / v["pitch"])
        for i in range(n):
            a = a0 + (i + 0.5) * (a1 - a0) / n
            out += masonry.block(line, (a - w / 2, a + w / 2), (d - 0.045 - v["out"], d - 0.03),
                                 v["tall"])  # fmt: skip
    return out


def sill(line, v):
    """The sill of the tall window on its attic, with a carved console at each end."""
    (z0, z1, out), h, (at, half) = v["attic"], v["half"], v["console"]
    made = masonry.block(line, (-h + 0.06, h - 0.06), (-out, 0.02), (z0, z1 + 0.04))
    made += masonry.block(line, (-h, h), (-v["out"], 0.02), v["z"])
    for x in (-at, at):
        made += masonry.block(line, (x - half - 0.04, x + half + 0.04), (-v["out"] - 0.05, -0.02),
                              (v["z"][0] + 0.015, v["z"][1] + 0.015))  # fmt: skip
        made += forms.loft(line, [
            (box(x - half, x + half, z0 - 0.02, z1), -out - 0.03),
            (box(x - half, x + half, z0 - 0.02, z1), 0.0),
        ])  # fmt: skip
        for i in (-1, 0, 1):
            made += forms.leaf(line, (x + i * 0.05, z1), math.radians(-90 + 6 * i), 0.17, 0.09,
                               out + 0.055, -out)  # fmt: skip
    return made


def hood(line, plan):
    """The stepped keystone and ears of the window's moulding."""
    out, v = [], plan["hood"]
    for half, z0, z1, d in v["keys"]:
        out += masonry.block(line, (-half, half), (-d, 0.02), (z0, z1))
    for a0, a1, z0, z1, d in v["ears"]:
        for s in (-1, 1):
            out += masonry.block(line, tuple(sorted((s * a0, s * a1))), (-d, 0.02), (z0, z1))
    return out


def cross_roof(line, v, cap):
    """The tiled roof behind the gable, the caps on its ridge, and the plastered edge before it."""
    h, z, r, (u0, u1) = v["half"], v["foot"], v["ridge"], v["u"]
    ring = [(-h, z), (h, z), (h, z + 0.05), (0, r), (-h, z + 0.05)]
    ends = [(*line.at(0, u - v["face"]), r) for u in (u0 + v["verge"]["deep"], u1)]
    round_, rest = [], []
    for skin_, more, low in lowroof.ridge(ends, cap["length"], cap["radius"], cap["high"],
                                          parts=cap["parts"]):  # fmt: skip
        round_ += skin_
        rest += [*more, low]
    w, proud = (
        v["verge"]["half"],
        v["verge"]["proud"],
    )  # the plaster ends behind the gable's shoulders
    side = r + proud - (r - z - 0.05) * w / h
    wide = [(-w, z), (w, z), (w, side), (0, r + proud), (-w, side)]
    verge = forms.loft(line, [(wide, u0 - v["face"]), (wide, u0 + v["verge"]["deep"] - v["face"])])
    body = forms.loft(line, [(ring, u0 + 0.1 - v["face"]), (ring, u1 - v["face"])])
    return body, round_, rest, verge


def lamp(line, x, v):
    """A globe in a half cage on a short arm: (iron, opal, rods)."""
    o, z, r = v["out"], v["z"], v["radius"]
    at = line.at(x, -o)
    skin_, ends = forms.globe((*at, z), r)
    z0, z1 = v["stem"]
    iron = masonry.block(line, (x - 0.035, x + 0.035), (-o - 0.035, -o + 0.035), (z0 - 0.06, z1))
    iron += forms.boss(line, (x, z0 + 0.04), (0.075, 0.075), 0.05)
    rods = [("iron", 0.022, (*line.at(x, 0), z0 + 0.04), (*at, z0 + 0.04))]
    k, n = r + 0.012, 10
    for i in range(n):
        p, q = ((at[0] + k * math.cos(t), at[1] + k * math.sin(t), z)
                for t in (2 * math.pi * i / n, 2 * math.pi * (i + 1) / n))  # fmt: skip
        rods.append(("iron", 0.011, p, q))
    for i in range(6):
        c, s = math.cos(math.pi * i / 3), math.sin(math.pi * i / 3)
        bend = [(k * math.cos(t), z - k * math.sin(t)) for t in (0, 0.75, 1.45)]
        rods += [("iron", 0.009, (at[0] + p[0] * c, at[1] + p[0] * s, p[1]),
                  (at[0] + q[0] * c, at[1] + q[0] * s, q[1]))
                 for p, q in zip(bend, bend[1:], strict=False)]  # fmt: skip
    return iron, [*skin_, *ends], rods


def phone(v):
    """The emergency phone: the sign that stands out from the hall's wall, and the box with its red
    front on the portal below it: {what: faces}."""
    s, (o0, o1), (z0, z1), b = v["at"], v["sign"]["o"], v["sign"]["z"], v["box"]
    out = sign.board(s, (o0, o1), (z0, z1), 0.032)
    out["box"] += blocks.box((s - 0.03, s + 0.03), (-o0 - 0.02, 0.02), (z0 + 0.05, z1 - 0.05))
    (s0, s1), (y0, y1), face = b["s"], b["z"], b["face"] - b["out"]
    out["box"] += blocks.box((s0, s1), (face, b["face"] + 0.02), (y0, y1))
    out["phone"] = blocks.box(
        (s0 + 0.02, s1 - 0.02), (face - 0.02, face + 0.01), (y0 + 0.02, y1 - 0.02)
    )
    return out


def parts(plan):
    """[(label, [(material key, faces), ...], rods), ...]"""
    bays, trim, letters, tile, caps, ends = [], [], [], [], [], []
    iron, opal, lines, bars, wood, gable, work = [], [], [], [], [], [], carving.Work()
    steps, metal, leads, feet = [], [], [], []
    w = plan["window"]
    foot, d, spring = w["fan"]["foot"], w["fan"]["deep"], w["crown"] - w["half"]
    for c, top in zip(plan["at"], plan["step"]["tops"], strict=True):
        line = Line((c, plan["face"]), 0)
        here = {**plan, "step": {**plan["step"], "top": top}}
        bays.append(bay(line, here))
        steps += step(line, here["step"])
        metal += seams(line, plan)
        feet += masonry.block(line, (-foot[0], foot[0]), (d - 0.04, d + 0.025),
                              (spring - 0.01, spring + foot[1]))  # fmt: skip
        leads.append(fittings(line, plan["door"], top + plan["step"]["threshold"]))
        doorcase, word = order(line, plan["door"])
        trim += doorcase + sill(line, plan["sill"]) + hood(line, plan)
        letters += word
        roof = cross_roof(line, {**plan["back"], "face": plan["face"]}, plan["cap"])
        for keep, more in zip((tile, caps, ends, trim), roof, strict=True):
            keep += more
        for x in (-plan["lamp"]["at"], plan["lamp"]["at"]):
            for keep, more in zip((iron, opal, lines), lamp(line, x, plan["lamp"]), strict=True):
                keep += more
        carving.scrolls(work, line, plan["scroll"], plan["urn"])
        carving.consoles(work, line, plan["console"])
        body, rods = carving.gable(work, line, {**plan["gable"], "face": plan["face"]})
        gable.append(body)
        bars += rods
        wood += carving.panels(line, plan)
    v = plan["access"]  # the small dark sign beside the north door, against the bay's face
    access = masonry.block(Line((plan["at"][0], plan["face"]), 0), v["a"], (-0.012, 0.01), v["z"])
    sign_ = phone({**plan["phone"], "box": {**plan["phone"]["box"], "face": plan["face"]}})
    return [
        ("_bays", list(merged(*bays).items()), []),
        ("_steps_UNVERIFIED", [("step", steps)], []),
        ("_north_door", [("lead", leads[0])], []),
        ("_south_door_UNVERIFIED", [("lead", leads[1])], []),
        ("_doorcases", [("trim", trim), ("frame", feet), ("letter", letters)], []),
        ("_roofs", [("tile", tile), ("round clay", caps), ("clay", ends), ("seam", metal)], []),
        ("_gables", list(merged(*gable).items()), bars),
        (
            "_carving_UNVERIFIED",
            [("trim", work.flat), ("round trim", work.soft), ("carved", wood)],
            [],
        ),
        ("_lamps", [("iron", iron), ("round opal", opal)], lines),
        ("_phone", list(sign_.items()), []),
        ("_access_sign", [("iron", access)], []),
    ]
