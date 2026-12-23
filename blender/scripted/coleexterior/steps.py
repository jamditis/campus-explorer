"""The main door's eleven steps between sloping side walls, with what stands on them: two lamps, two
pots and the handrails. Pure: `line` runs along the gable's face, so a point out in front of it has
a negative depth; faces are rings of (s, u, z) that look out."""

import math

from facade import blocks, lowroof, masonry
from facade.patchwork import arc, area


def _along(line, a, ring):
    """A closed body between two values of `a` over a ring of (depth, z)."""
    ring = ring if area(ring) > 0 else ring[::-1]
    left, right = ([(*line.at(v, d), z) for d, z in ring] for v in a)
    n = len(ring)
    sides = [[right[(i + 1) % n], right[i], left[i], left[(i + 1) % n]] for i in range(n)]
    return [left[::-1], right, *sides]


def _stone(d, z, deep, rise, f):
    """One step's outline: a slab whose worn edge stands out a little over the riser, (depth, z)."""
    lip, thick = f["nosing"]
    return [(d + deep, z - rise), (d + lip, z - rise), (d + lip, z - thick), (d, z - thick), (d, z)]


def flight(line, f):
    """The steps as one body and the lowest one, which runs on before the side walls, with the
    threshold: the faces to walk on and the others. Then the mat before the door."""
    n, rise = f["risers"], (f["top"] - f["ground"]) / f["risers"]
    first = -f["edge"] - (n - 1) * f["tread"]
    ring = [(0.2, f["top"]), (0.2, f["foot"])]
    for k in range(n - 2, -1, -1):
        d, z = -f["edge"] - k * f["tread"], f["top"] - k * rise
        low = f["foot"] if k == n - 2 else z - rise
        ring += _stone(d, z, f["tread"], z - low, f)[1:]
    wide, last, t, m = f["half"], f["lowest"], f["threshold"], f["mat"]
    out = _along(line, (-wide, wide), ring)
    z = f["ground"] + rise
    stone = [*_stone(first, z, 0.6, z - f["foot"], f), (first + 0.6, z)]
    out += _along(line, (-last, last), stone)
    out += masonry.block(line, (-t["half"], t["half"]), t["d"], (f["top"] - 0.03, t["z"]))
    treads = [r for r in out if max(p[2] for p in r) - min(p[2] for p in r) < 1e-6 and _up(r)]
    mat = masonry.block(line, (-m["half"], m["half"]), m["d"], (f["top"] - 0.01, f["top"] + 0.016))
    return treads, [r for r in out if r not in treads], mat


def _up(ring):
    return area([(s, u) for s, u, _ in ring]) > 0


def cheeks(line, c, foot):
    """The two side walls: a block with a slab on it, a slope down from it and a pier with a cap."""
    block, slope, pier, v = c["block"], c["slope"], c["pier"], c["tall"]
    (d0, d1), (z0, z1), top = slope["d"], slope["z"], block["z"] - v
    ring = [(0.1, foot), (0.1, top), (-d0, top), (-d0, z1), (-d1, z0), (-d1, foot)]
    near, far = pier["d"]
    out = []
    for s in (-1, 1):

        def side(a, s=s):
            return sorted((s * a[0], s * a[1]))

        out += _along(line, side(c["a"]), ring)
        slab = (-block["front"], 0.05)
        out += masonry.block(line, side(block["cap"]), slab, (block["z"] - v, block["z"]))
        out += masonry.block(line, side(pier["a"]), (-far, -near), (foot, pier["z"] - v / 2))
        cap = (-far - 0.035, 0.035 - near)
        out += masonry.block(line, side(pier["cap"]), cap, (pier["z"] - v, pier["z"]))
    return out


def lamps(line, m):
    """A fluted post with an opal ball on each pier: [(key, faces), ...]."""
    iron, caps, ball, ends = [], [], [], []
    for s in (-1, 1):
        at = line.at(s * m["a"], -m["d"])
        skin, closed = blocks.turned(at, [(r, m["z"] + z) for r, z in m["post"]], 12)
        iron, caps = iron + skin, caps + closed
        r, z = m["ball"]["radius"], m["z"] + m["ball"]["z"]
        turn = [math.pi * (i / 8 - 0.5) for i in range(1, 8)]
        skin, closed = blocks.turned(at, [(r * math.cos(t), z + r * math.sin(t)) for t in turn], 14)
        ball, ends = ball + skin, ends + closed
    return [("round iron", iron), ("iron", caps), ("round opal", ball), ("opal", ends)]


def pots(line, p):
    """The two pots on the upper blocks with their plants."""
    clay, ends, green = [], [], []
    for s in (-1, 1):
        at = line.at(s * p["a"], -p["d"])
        skin, closed = blocks.turned(at, [(r, p["z"] + z) for r, z in p["profile"]], 16)
        clay, ends = clay + skin, ends + closed
        for k, (x, y, r, tall) in enumerate(p["plant"]):
            q = at[0] + s * x, at[1] + y
            rows = [
                (
                    r * w * (1 + 0.12 * math.sin(5 * k + 3 * i)),
                    p["z"] + p["profile"][-1][1] - 0.03 + tall * h,
                )
                for i, (w, h) in enumerate(p["bush"])
            ]
            made, shut = blocks.turned(q, rows, 9)
            green += made + shut
    return [("round pot", clay), ("pot", ends), ("green", green)]


def rails(line, r):
    """A round black rail on each side: down along the side wall, then forward into a level loop
    before the pier, which a post carries."""
    out, loop, (d1, z1) = [], r["loop"], r["way"][-1]
    for s in (-1, 1):
        way = [(*line.at(s * r["a"], -d), z) for d, z in r["way"]]
        for a, d in arc((r["a"] + loop, d1), loop, 180, -180, 14)[1:]:
            way.append((*line.at(s * a, -d), z1))
        skin, ends = lowroof.pipe(way, r["radius"], 6)
        out += skin + ends
    return out


def posts(line, r):
    """The posts under the loops and what holds the rails to the side walls, as rods."""
    out, a, d = [], r["a"] + r["loop"], r["way"][-1][0] - r["loop"]
    for s in (-1, 1):
        at = line.at(s * a, -d)
        out.append(("iron", 0.017, (*at, r["post"][0]), (*at, r["post"][1])))
        for d1, z in r["brackets"]:
            ends = ((*line.at(s * r["a"], -d1), z), (*line.at(s * (r["a"] + 0.1), -d1), z - 0.05))
            out.append(("iron", 0.012, *ends))
    return out
