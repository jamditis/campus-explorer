"""The main door under its arch: frame, fanlight, leaded lights and two panelled leaves as pieces of
the wall's skin, and what lies on them as closed bodies. Pure."""

import math

from facade import masonry
from facade.patchwork import Piece, arc, arched, around, box

from .sashes import ROUND


def _spring(d):
    return d["crown"] - d["half"]


def _fan(d):
    """The panes over the transom: the half disc inside the ring and the two beside its bar."""
    z, foot, (r0, r1), m = _spring(d), d["transom"][1], d["ring"], d["bar"] / 2
    outer = d["half"] - d["jamb"]

    def low(r):
        return math.degrees(math.asin((foot - z) / r))

    def high(r):
        return math.degrees(math.acos(m / r))

    disc = arc((0, z), r0, low(r0), 180 - low(r0), 16)
    right = [
        *arc((0, z), outer, low(outer), high(outer), 14),
        *arc((0, z), r1, high(r1), low(r1), 10),
    ]
    return [disc, right, [(-a, h) for a, h in reversed(right)]]


def _lights(d):
    """The three leaded lights under the transom."""
    (m0, m1), z = d["mullion"], d["lights"]
    side = box(m1, d["half"] - d["jamb"], *z)
    return [box(-m0, m0, *z), side, [(-a, h) for a, h in reversed(side)]]


def pieces(d, deep):
    """Everything in the opening; `deep` is how far the wall round it lies behind the gable."""
    front, half, inner = deep + d["reveal"], d["half"], d["half"] - d["jamb"]
    head, foot = d["leaves"]["z"][1], d["foot"]
    panes = [*_fan(d), *_lights(d)]
    whole = arched(-half, half, head, d["crown"], ROUND)
    out = [Piece(r, front, "oak") for r in around(whole, panes)]
    out += [Piece(r, front + d["pane"], "glass") for r in panes]
    for s in (-1, 1):
        a = sorted((s * inner, s * half))
        out.append(Piece(box(*a, foot, head), front, "oak"))
        out += _leaf(d["leaves"], s, inner, front + d["leaves"]["back"])
    return out


def _leaf(v, s, wide, d):
    """A leaf: rails across it, stiles between them, three rows of panels or lights."""
    foot, head = v["z"]
    edges = [0.0, *(e for c in v["columns"] for e in (c - v["wide"] / 2, c + v["wide"] / 2)), wide]
    levels = [foot, *(z for r in v["rows"] for z in r["z"]), head]
    out = []

    def add(a0, a1, z0, z1, back, what):
        out.append(Piece(box(*sorted((s * a0, s * a1)), z0, z1), d + back, what))

    for z0, z1 in zip(levels[::2], levels[1::2], strict=True):
        add(0.0, wide, z0, z1, 0.0, "oak")
    for r in v["rows"]:
        for a0, a1 in zip(edges[::2], edges[1::2], strict=True):
            add(a0, a1, *r["z"], 0.0, "oak")
        for a0, a1 in zip(edges[1:-1:2], edges[2::2], strict=True):
            if r["what"] == "glass":
                add(a0, a1, *r["z"], r["back"], "glass")
                continue
            z0, z1, e, hole = *r["z"], v["bevel"], box(*sorted((s * a0, s * a1)), *r["z"])
            field = box(*sorted((s * (a0 + e), s * (a1 - e))), z0 + e, z1 - e)
            out.extend(Piece(q, d + r["back"], "oak") for q in around(hole, [field]))
            out.append(Piece(field, d + 0.004, "oak"))
    return out


def fittings(d, deep, line):
    """What stands out from the leaves and lights: the transom's moulding, the leads with their
    diamonds, the plates and levers: [(key, faces), ...]."""
    front, v, spring = deep + d["reveal"], d["leaves"], _spring(d)
    glass, on = front + d["pane"], d["lead"]["out"]
    t0, t1 = d["transom"]
    wide = d["half"] - 0.01
    oak = masonry.block(line, (-wide, wide), (front - 0.045, front + 0.02), (t1 - 0.05, t1 - 0.015))
    oak += masonry.block(line, (-wide, wide), (front - 0.025, front + 0.02), (t0 + 0.02, t1 - 0.05))
    leaf = front + v["back"]
    oak += masonry.block(line, (-0.022, 0.022), (leaf - 0.018, leaf + 0.01), (v["z"][0], v["z"][1]))
    brass = []
    for s in (-1, 1):
        h = v["handle"]
        a = s * h["a"]
        brass += masonry.block(
            line, (a - 0.022, a + 0.022), (leaf - 0.014, leaf + 0.01), h["plate"]
        )
        far = sorted((a, a + s * h["lever"]))
        brass += masonry.block(
            line, (a - 0.01, a + 0.01), (leaf - 0.06, leaf), (h["z"] - 0.01, h["z"] + 0.01)
        )
        brass += masonry.block(
            line, far, (leaf - 0.065, leaf - 0.045), (h["z"] - 0.011, h["z"] + 0.011)
        )
    lead = []

    def bar(p, q, half=d["lead"]["half"]):
        lead.extend(_strip(line, p, q, half, glass - on, glass + 0.01))

    def diamond(p, r=d["lead"]["diamond"]):
        ring = [(p[0], p[1] - r), (p[0] + r, p[1]), (p[0], p[1] + r), (p[0] - r, p[1])]
        lead.extend(_plate(line, ring, glass - on - 0.004, glass + 0.01))

    z0, z1 = d["lights"]
    rows = d["lead"]["rows"]
    side = (d["mullion"][1] + d["half"] - d["jamb"]) / 2
    for a in (-side, -d["lead"]["column"], d["lead"]["column"], side):
        bar((a, z0), (a, z1))
        for z in rows:
            diamond((a, z))
    inner = d["half"] - d["jamb"]
    seal = d["lead"]["seal"]
    for z in rows:
        reach = math.sqrt(max(0.0, seal["radius"] ** 2 - (z - seal["z"]) ** 2))
        for a0, a1 in (
            (-inner, -d["mullion"][1]),
            (-d["mullion"][0], -reach),
            (reach, d["mullion"][0]),
            (d["mullion"][1], inner),
        ):
            bar((a0, z), (a1, z))
    r = (d["ring"][1] + inner) / 2
    for t in (45, 135):
        x, y = math.cos(math.radians(t)), math.sin(math.radians(t))
        bar((d["ring"][1] * x, spring + d["ring"][1] * y), (inner * x, spring + inner * y))
        way = arc((0, spring), r, t - 38, t + 38, 8)
        for p, q in zip(way, way[1:], strict=False):
            bar(p, q)
        diamond((r * x, spring + r * y))
    ring = arc((0, seal["z"]), seal["radius"], 0, 360, 28)[:-1]
    crest = _plate(line, ring, glass - on - 0.004, glass + 0.01)
    x, y = seal["shield"]
    half = [(0, -y), (0.6 * x, -0.5 * y), (x, 0.1 * y), (x, y)]
    ring = [(a, seal["z"] + z) for a, z in [*half, *((-a, z) for a, z in half[:0:-1])]]
    shield = _plate(line, ring, glass - on - 0.02, glass)
    return [
        ("oak", oak), ("brass", brass), ("lead", lead), ("seal", crest), ("shield", shield)
    ]  # fmt: skip


def _strip(line, p, q, half, d0, d1):
    """A flat bar along the way from p to q in the wall's plane."""
    n = math.dist(p, q)
    x, y = half * (p[1] - q[1]) / n, half * (q[0] - p[0]) / n
    ring = [(p[0] - x, p[1] - y), (q[0] - x, q[1] - y), (q[0] + x, q[1] + y), (p[0] + x, p[1] + y)]
    return _plate(line, ring, d0, d1)


def _plate(line, ring, d0, d1):
    """A closed plate of an outline in (a, z), anticlockwise, between two depths."""
    front, back = ([(*line.at(a, d), z) for a, z in ring] for d in (d0, d1))
    n = len(ring)
    sides = [[front[i], back[i], back[(i + 1) % n], front[(i + 1) % n]] for i in range(n)]
    return [front, back[::-1], *sides]
