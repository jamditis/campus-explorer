"""The theatre's front wall between the tower and the hall's north side: its curved top with the
coping, eight windows, the band and the letters over them, the round recess. Pure: a part is a list
of (material key, faces); a face is a ring of (s, u, z) that looks out.

The wall is straight, so `a` on it is u and `d` goes into it, toward -s. Its top is a crown with a
flare on each side, three circles that touch.
"""

import math

from facade import lowroof
from facade.lines import Line, steps
from facade.relief import Patch, rim, skin, walk, window

from . import letters, tower

STEP = 0.4  # the longest piece of the curve


def curve(f, u, drop=0.0):
    """The height of the wall's top line at u, `drop` under it and parallel to it."""
    t = f["top"]
    (high, big), (off, low, small) = t["crown"], t["flare"]
    x, turn = abs(u - t["middle"]), off / (big + small)
    if x <= (big - drop) * turn:
        return high - big + math.sqrt((big - drop) ** 2 - x * x)
    return low + small - math.sqrt((small + drop) ** 2 - (x - off) ** 2)


def stations(f, u0, u1, more=()):
    """The places u along the curve that get points: even steps on every circle, both ends, where
    the circles touch, and `more`."""
    t = f["top"]
    joint = t["crown"][1] * t["flare"][0] / (t["crown"][1] + t["flare"][2])
    fixed = sorted({u0, u1, *more, *(t["middle"] + k * joint for k in (-1, 1))})
    fixed = [v for v in fixed if u0 <= v <= u1]
    out = [u0]
    for a, b in zip(fixed, fixed[1:], strict=False):
        out += steps(a, b, STEP)[1:]
    return out


def patches(f):
    """What does not lie in the wall's plane, below the round recess."""
    w, (_, u1), out = f["windows"], f["ends"], []
    for group in w["groups"]:
        for a, b, post in group:
            out.append(Patch(a, b, f["sill"]["z"][0] + 0.03, w["z"][0], w["back"], "maroon"))
            out += window((a, b), w["z"], w["back"], w["bar"], [post], [w["rail"]])
    band = f["band"]["z"]
    out += tower.grooves([(u, (band[1] - 0.02, u1 + 200)) for u in f["joints"]["over"]])
    out += tower.grooves([(u, (0, band[0] + 0.02)) for u in f["joints"]["under"]])
    return [*out, Patch(f["ends"][0], f["free"], 0, f["over_porch"], 0.0, None)]


def walls(f):
    """The wall as one closed shell. South of `free` it ends over the arcade's ceiling; its south
    end lies in the tower."""
    line, (u0, u1), thick = Line((f["face"], 0), 90), f["ends"], f["thick"]
    (u, z, r, deep), level = f["disc"], f["disc"][1] - f["disc"][2] - 0.4
    under = f["coping"]["high"] + f["coping"]["gap"]
    out = skin(line, (u0, u1), (f["foot"], level), patches(f))
    wall, edge, half = out["wall"], rim(out), tower.WIDE / 2

    def at(a, d, h):
        return (*line.at(a, d), h)

    def top(a, d=0.0):
        return at(a, d, curve(f, a, under))

    # over the windows: pieces between the joints and on both sides of the recess
    cuts = f["joints"]["over"]
    sides = sorted([u0, u1, u, *(c + e * half for c in cuts for e in (-1, 1))])
    ups = stations(f, u0, u1, sides)
    line_ = []  # the wall's top edge from south to north, in and out of the joints
    for a, b in zip(sides, sides[1:], strict=False):
        d = 0.01 if any(a < c < b for c in cuts) else 0.0
        crest = [top(v, d) for v in ups if a <= v <= b]
        low = (
            [at(a, d, level), at(b, d, level)]
            if d
            else walk(edge, at(b, d, level), at(a, d, level))[::-1]
        )
        way = [at(u, 0, z - r), at(u, 0, z + r)]
        ring = [math.radians(90 - 180 * i / 24) for i in range(1, 24)]
        if b == u:  # its left half, from below
            mid = [
                way[0],
                *(at(u - r * math.cos(t), 0, z + r * math.sin(t)) for t in ring[::-1]),
                way[1],
            ]
            wall.append([*low, *mid, *crest[::-1]])
        elif a == u:
            mid = [way[1], *(at(u + r * math.cos(t), 0, z + r * math.sin(t)) for t in ring), way[0]]
            wall.append([*low, *crest[::-1], *mid])
        else:
            wall.append([*low, *crest[::-1]])
        if d:
            wall.append([at(a, 0, level), at(a, d, level), crest[0], top(a)])
            wall.append([at(b, d, level), at(b, 0, level), top(b), crest[-1]])
        line_ += crest
    round_ = [math.radians(7.5 * i) for i in range(48)]
    disc = [[at(u + r * math.cos(t), d, z + r * math.sin(t)) for t in round_] for d in (0, deep)]
    wall.append(disc[1])
    wall += [[disc[0][k - 1], disc[0][k], disc[1][k], disc[1][k - 1]] for k in range(48)]

    # the top under the coping, the back, both ends and the undersides
    back = [top(v, thick) for v in ups]
    for p, q in zip(line_, line_[1:], strict=False):
        inner = [top(v, thick) for v in ([q[1]] if p[1] == q[1] else [q[1], p[1]])]
        wall.append([p, q, *inner])
    foot, over, free = f["foot"], f["over_porch"], f["free"]
    corner = [
        at(u0, thick, over),
        at(free, thick, over),
        at(free, thick, foot),
        at(u1, thick, foot),
    ]
    wall.append([*back, *corner[::-1]])
    ends = [at(u0, 0, over), at(free, 0, over), at(free, 0, foot), at(u1, 0, foot)]
    wall.append([corner[0], *walk(edge, at(u0, 0, level), ends[0])[::-1], top(u0), back[0]])
    wall.append([*walk(edge, ends[3], at(u1, 0, level))[::-1], corner[3], back[-1], top(u1)])
    for k in range(3):
        wall.append([*walk(edge, ends[k], ends[k + 1])[::-1], corner[k], corner[k + 1]])
    return list(out.items())


def _slab(f, us, profile, ends):
    """A piece that lies along the curve; `profile` is an anticlockwise ring of (out, drop, fall),
    `ends` the shift of each of its points along u at both ends."""
    rows = []
    for k, v in enumerate(us):
        shift = ends[0] if k == 0 else ends[1] if k == len(us) - 1 else [0.0] * len(profile)
        rows.append(
            [
                (f["face"] + o, v + e, curve(f, v + e, drop) - fall)
                for (o, drop, fall), e in zip(profile, shift, strict=True)
            ]
        )
    n = len(profile)
    faces = [
        [p[j], q[j], q[(j + 1) % n], p[(j + 1) % n]]
        for p, q in zip(rows, rows[1:], strict=False)
        for j in range(n)
    ]
    south, north = rows[0], rows[-1][::-1]
    return [*faces, *([south[0], south[i], south[i + 1]] for i in range(1, n - 1)), north]


def coping(f):
    """The coping in its pieces and, a little behind their faces, the dark bed that shows between
    them and under them."""
    c, thick = f["coping"], f["thick"]
    first, last = c["ends"]
    lip, high, gap = c["lip"], c["high"], c["gap"]
    ring = [
        (-thick - lip, high, 0.0),
        (lip, high, 0.0),
        (lip, 0.0, 0.0),
        (-thick - lip, 0.0, c["fall"]),
    ]
    starts, square = [], [0.0] * 4
    v = c["joints"][0]
    while v < last - 0.3:
        starts.append(v)
        v += c["joints"][1]
    half, pieces = c["joint"] / 2, []
    cut = [0.0, 0.0, -c["cut"], -c["cut"]]
    for a, b in zip([first, *starts], [*starts, None], strict=True):
        lo = a if a == first else a + half
        hi = last if b is None else b - half
        way = stations(f, lo, hi, (first + 0.1,))
        pieces += _slab(f, way, ring, (cut if a == first else square, square))
    in_ = 0.025
    bed = [(-thick + in_, high + gap + 0.01, 0.0), (-in_, high + gap + 0.01, 0.0)]
    bed += [(-in_, 0.03, 0.0), (-thick + in_, 0.03, c["fall"])]
    core = _slab(f, stations(f, first + 0.06, last - 0.04), bed, (square, square))
    return [("wall", pieces), ("shade", core)]


def fittings(f):
    """What stands proud of the wall: the sills, the band with the letters over it, a small lamp."""
    line, s, b, t = Line((f["face"], 0), 90), f["sill"], f["band"], f["letters"]
    back, sills, signs = -f["windows"]["back"] - 0.01, [], []
    low, lip = s["z"]
    top = f["windows"]["z"][0]
    for group in f["windows"]["groups"]:
        ring = [(back, low), (s["out"], low), (s["out"], lip), (back, top)]
        sills += tower.bar(line, group[0][0] - s["ear"], group[-1][1] + s["ear"], ring)
    ring = [(-0.02, b["z"][0]), (b["out"], b["z"][0]), (b["out"], b["z"][1]), (-0.02, b["z"][1])]
    strip = tower.bar(line, *b["u"], ring)
    (z0, z1), (near, far) = t["z"], t["off"]
    for name, a in t["at"]:
        rings = letters.glyph(name)
        signs += letters.plate(line, a, t["z"], rings, t["off"])
        # two pins from the wall into every plate, behind its strokes
        for x, y in PINS[name]:
            x, y = a + x * (z1 - z0), z0 + y * (z1 - z0)
            pin = [(-0.02, y - 0.006), ((near + far) / 2, y - 0.006)]
            pin += [(o, h + 0.012) for o, h in reversed(pin)]
            signs += tower.bar(line, x - 0.006, x + 0.006, pin)
    flat = [("silver", sills), ("wall", strip), ("letter", signs), ("panel", lamp(f, line))]
    return [*flat, *handrail(f, line)]


PINS = {  # where a stroke passes, on the letter's own field
    "A": [(0.24, 0.35), (0.64, 0.35)],
    "D": [(0.0775, 0.2), (0.0775, 0.8)],
    "E": [(0.0775, 0.2), (0.0775, 0.8)],
    "H": [(0.0775, 0.2), (0.6775, 0.8)],
    "K": [(0.0775, 0.2), (0.0775, 0.8)],
    "L": [(0.0775, 0.2), (0.0775, 0.8)],
    "N": [(0.0775, 0.2), (0.7825, 0.8)],
    "R": [(0.0775, 0.2), (0.0775, 0.8)],
    "S": [(0.285, 0.0775), (0.285, 0.9225)],
    "T": [(0.34, 0.2), (0.34, 0.8)],
    "X": [(0.355, 0.5), (0.18, 0.12)],
}


def lamp(f, line):
    """The small fixture under the last window: a narrow box on two arms."""
    p = f["lamp"]
    (a, b), (z0, z1), (near, far) = p["u"], p["z"], p["off"]
    box = tower.bar(line, a, b, [(near, z0), (far, z0), (far, z1), (near, z1)])
    y = (z0 + z1) / 2
    arm = [
        (-0.02, y - 0.012),
        (near + 0.01, y - 0.012),
        (near + 0.01, y + 0.012),
        (-0.02, y + 0.012),
    ]
    return [*box, *(q for x in p["arms"] for q in tower.bar(line, x - 0.012, x + 0.012, arm))]


def handrail(f, line):
    """The short handrail over the two steps at the wall's north end, and the outlets under it."""
    p, out = f["handrail"], []
    rail = [(*line.at(a, -p["off"]), z) for a, z in p["path"]]
    ways = [(lowroof.rounded(rail, 0.05), p["radius"])]
    for a in p["holders"]:
        z = next(
            z0 + (z1 - z0) * (a - a0) / (a1 - a0)
            for (a0, z0), (a1, z1) in zip(p["path"], p["path"][1:], strict=False)
            if a0 <= a <= a1
        )
        foot, knee = (*line.at(a, 0.02), z - 0.07), (*line.at(a, -p["off"]), z - 0.07)
        ways.append(([foot, knee, (*line.at(a, -p["off"]), z)], 0.011))
        plate = [(*line.at(a, d), z - 0.07) for d in (0.03, -0.016)]
        ways.append((plate, p["plate"]))
    for way, radius in ways:
        skin_, ends = lowroof.pipe(way, radius, 8)
        out += [("round maroon", skin_), ("maroon", ends)]
    (a, b), (z0, z1), far = f["outlets"]["box"]
    out.append(("zinc", tower.bar(line, a, b, [(-0.02, z0), (far, z0), (far, z1), (-0.02, z1)])))
    a, z, radius, far = f["outlets"]["round"]
    skin_, ends = lowroof.pipe([(*line.at(a, 0.02), z), (*line.at(a, -far), z)], radius, 14)
    return [*out, ("round zinc", skin_), ("zinc", ends)]


def rods(f):
    """The lightning rods on the middle of the coping as (foot, head)."""
    s, out = f["face"] - f["thick"] / 2, []
    for u in f["rods"]["u"]:
        z = curve(f, u) - f["coping"]["fall"] / 2
        out.append(((s, u, z - 0.02), (s, u, z + f["rods"]["high"])))
    return out
