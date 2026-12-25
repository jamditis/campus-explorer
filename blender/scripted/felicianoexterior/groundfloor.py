"""The arcades that stand before the ground floor on the south and north sides of the Feliciano
School of Business: a wall with round arches on stone piers, and in the depth of every arch an
arched window over a white panel and a wide window. Pure; the numbers are in groundfloor.json."""

from facade.lines import Line
from facade.masonry import block
from facade.patchwork import Piece, arc, around, box, skin

from . import arches, windows


def parts(plan):
    out = []
    for n in plan["arcades"]:
        out.append(("_" + n["name"], wall(plan, n), []))
        for label, mids in n["windows"].items():
            out.append(("_" + label, [p for m in mids for p in filling(plan, n, m)], []))
    return out


def place(n):
    """An arcade's line, and how a place in plan reads on it."""
    line = Line(n["line"][0], n["line"][1])
    k = 0 if abs(line.w[0]) > 0.5 else 1
    return line, lambda v: (v - line.start[k]) * line.w[k]


def wall(plan, n):
    """The slab with its arches cut out, the stone feet of the piers and their caps."""
    line, on = place(n)
    r, spring, (z0, z1), low = plan["r"], plan["crown"] - plan["r"], plan["z"], sum(plan["cap"]) / 2
    mids = sorted(on(m) for m in n["mids"])
    ends = sorted(on(v) for v in n["ends"])
    feet = [ends[0], *(m + k * r for m in mids for k in (-1, 1)), ends[1]]
    ring = [(ends[0], low)]
    for m in mids:
        ring += [(m - r, low), *arc((m, spring), r, 180, 0, 32), (m + r, low)]
    ring += [(ends[1], low), (ends[1], z1), (ends[0], z1)]
    piers = list(zip(feet[::2], feet[1::2], strict=True))
    seams = [cross(on(a), piers, plan["joint"]) for a in n.get("joints", ())]
    pieces = [Piece(p, 0.0, "wall") for p in around(ring, seams)]
    pieces += [Piece(p, plan["joint"]["deep"], "wall") for p in seams]
    pieces += [Piece(box(*p, z0, low), 0.0, "stone") for p in piers]
    e, caps = plan["cap_out"], []
    for a, b in piers:
        caps += block(line, (a - e, b + e), (-e, plan["thick"] - 0.02), plan["cap"])
    return [*skin(line, pieces, plan["thick"]).items(), ("cap", caps)]


def cross(a, piers, n):
    """The joints in the stucco of the pier at `a`: one up its middle, one across it."""
    (p, q), h = min(piers, key=lambda pier: abs(sum(pier) / 2 - a)), n["wide"] / 2
    (z0, z1), z, (p, q) = n["z"], n["level"], (p + 0.03, q - 0.03)
    return [(a - h, z0), (a + h, z0), (a + h, z - h), (q, z - h), (q, z + h), (a + h, z + h),
            (a + h, z1), (a - h, z1), (a - h, z + h), (p, z + h), (p, z - h),
            (a - h, z - h)]  # fmt: skip


def filling(plan, n, mid):
    """What stands in the depth of an arch, as a closed body of its own."""
    line, on = place(n)
    r, d, w = plan["r"], plan["back"], plan["windows"]
    arch = windows.Arch(on(mid), r, plan["foot"], plan["crown"])
    pieces, bars = windows.round_head(line, arch, w, d)
    more, others = arches.under(arch, w, plan["bay"], d, line)
    made = skin(line, [*pieces, *more], plan["deep"], "stone")
    return [*made.items(), ("frame", bars + others)]
