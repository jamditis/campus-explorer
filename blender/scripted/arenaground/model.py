"""Things round the Ice Arena, from a photograph of the front: the red ring bench at a column, the
red picnic tables (two eight-sided ones on black frames, a long one), the ash urn, the black litter
bins with their grey domed lids, the edging blocks of a bed; and the flagpole with a gold ball
behind the roof."""

import math

import kit

from .shapes import BACK, OUTER, SEAT, TOP, blocks, octagon, picnic, ring_slats

RED = "#7d2a28"  # the slats, weathered dark red
BLACK = "#1d1d1f"


def _lathe(b, at, profile, material, sides=20):
    x, y, z = at
    for (r0, h0), (r1, h1) in zip(profile, profile[1:], strict=False):
        b.tube((x, y, z + h0), (x, y, z + h1), r0, material, sides=sides, radius1=r1)


def _place(plan):
    return kit.placer((*plan["at"], plan["foot"]), plan["angle"])


def build_ring_bench(plan, name):
    red = kit.mat("metal", "ring_bench_red", kit.srgb(plan.get("colour", RED)), 0.55)
    place, b = _place(plan), kit.Builder(name)
    for strip in ring_slats():
        verts = []
        for a, r, z, wide in strip:
            c, s = math.cos(a), math.sin(a)
            for off in (-wide / 2, wide / 2):
                verts.append(place(r * c - off * s, r * s + off * c, z))
        n = len(strip)
        up = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(n - 1)]
        b.faces(verts, up, red)
        b.faces(verts, [f[::-1] for f in up], red)
    ring = [math.tau * k / 24 for k in range(24)]
    for r, z in ((OUTER - 0.05, SEAT - 0.04), (BACK, TOP - 0.02), (0.56, SEAT - 0.03)):
        for a, c in zip(ring, ring[1:] + ring[:1], strict=True):
            p, q = (place(r * math.cos(t), r * math.sin(t), z) for t in (a, c))
            b.beam(p, q, 0.035, 0.035, red)
    for k in range(6):
        a = math.tau * (k + 0.5) / 6
        c, s = math.cos(a), math.sin(a)
        for r in (0.6, OUTER - 0.07):
            b.beam(place(r * c, r * s, -0.03), place(r * c, r * s, SEAT - 0.03), 0.04, 0.04, red)
        b.beam(place(0.6 * c, 0.6 * s, SEAT - 0.05), place((OUTER - 0.07) * c, (OUTER - 0.07) * s,
               SEAT - 0.05), 0.04, 0.04, red)  # fmt: skip
    return [b.finish(weld=0.0, recalc=False)]


def build_picnic(plan, name):
    mats = {
        "red": kit.mat("wood", "arena_table_red", kit.srgb(plan.get("colour", RED)), 0.75),
        "black": kit.mat("wood", "arena_table_black", kit.srgb(BLACK), 0.7),
    }
    place, b = _place(plan), kit.Builder(name)
    if plan.get("form") == "long":
        for kind, p, q, wide, deep in picnic():
            b.beam(place(*p), place(*q), wide, deep, mats[kind])
        return [b.finish(weld=0.0)]
    boards, beams = octagon()
    for ring, low, high in boards:
        n = len(ring)
        v = [place(x, y, z) for z in (low, high) for x, y in ring]
        sides = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        b.faces(v, [*sides, tuple(range(n, 2 * n)), tuple(range(n - 1, -1, -1))], mats["red"])
    for p, q, wide, deep in beams:
        b.beam(place(*p), place(*q), wide, deep, mats["black"])
    return [b.finish(weld=0.0)]


def build_blocks(plan, name):
    """A row of flat wall blocks laid as the edging of a bed, in three tones of red and grey."""
    b, z = kit.Builder(name), plan["foot"]
    tones = [
        kit.mat("stone", f"edging_block_{k}", kit.srgb(c), 0.9)
        for k, c in enumerate(("#a07a72", "#8f7570", "#a88d84"))
    ]
    for i, (at, turn, long) in enumerate(blocks(plan["path"])):
        b.box((*at, z - 0.02), (long, 0.2, 0.16), tones[(i * 2 + i // 3) % 3], angle=turn)
    return [b.finish(weld=0.0)]


def build_urn(plan, name):
    b, black = kit.Builder(name), kit.mat("plastic", "ash_urn", kit.srgb(BLACK), 0.6)
    at = (*plan["at"], plan["foot"])
    _lathe(b, at, [(0.22, 0.0), (0.22, 0.19), (0.14, 0.32), (0.045, 0.37), (0.045, 0.8),
                   (0.075, 0.84), (0.075, 0.96), (0.0, 1.0)], black, 14)  # fmt: skip
    return [b.finish(weld=0.0)]


def build_bin(plan, name):
    """A round bin of flat black bars, 0.86 m high, with a grey domed lid on three thin legs."""
    b = kit.Builder(name)
    black = kit.mat("metal", "slat_bin_black", kit.srgb(BLACK), 0.5)
    grey = kit.mat("metal", "slat_bin_lid", kit.srgb("#6f7173"), 0.4)
    at, place = (*plan["at"], plan["foot"]), _place(plan)
    b.tube(place(0, 0, 0.03), place(0, 0, 0.82), 0.27, black, sides=20)
    for k in range(32):
        a = math.tau * k / 32
        x, y = 0.3 * math.cos(a), 0.3 * math.sin(a)
        b.beam(place(x, y, 0.0), place(x, y, 0.86), 0.035, 0.012, black)
    _lathe(b, at, [(0.33, 0.83), (0.33, 0.88), (0.28, 0.9)], black)
    for k in range(3):
        a = math.tau * k / 3
        x, y = 0.2 * math.cos(a), 0.2 * math.sin(a)
        b.beam(place(x, y, 0.85), place(x, y, 1.03), 0.02, 0.02, grey)
    _lathe(b, at, [(0.26, 1.0), (0.25, 1.03), (0.16, 1.08), (0.05, 1.1), (0.0, 1.11)], grey)
    return [b.finish(weld=0.0)]


def build_pole(plan, name):
    """A dark flagpole without a flag, `height` high, with a gold ball."""
    b, h = kit.Builder(name), plan["height"]
    bronze = kit.mat("metal", "arena_flagpole", kit.srgb("#5a4a40"), 0.45, metal=0.4)
    gold = kit.mat("metal", "arena_flagpole_ball", kit.srgb("#c79a3a"), 0.3, metal=0.7)
    at = (*plan["at"], plan["foot"])
    _lathe(b, at, [(0.17, -0.05), (0.17, 0.05), (0.09, 0.1), (0.05, h - 0.2)], bronze, 12)
    _lathe(b, at, [(0.1, h - 0.42), (0.1, h - 0.3)], bronze, 12)
    r = 0.11
    turn = [math.pi * k / 6 - math.pi / 2 for k in range(7)]
    _lathe(b, at, [(r * math.cos(t), h - r + r * math.sin(t)) for t in turn], gold, 12)
    return [b.finish(weld=0.0)]
