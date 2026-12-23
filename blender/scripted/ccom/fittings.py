"""Small things that stand on more than one wall of the College: the wedge lamps and the capped
hose couplings. Pure."""

import math

from facade.masonry import block


def wedge_lamps(line, places, n):
    """Lamps at the `places` along a wall whose foot stands out further than their top: the metal
    and the lens under each. `n` gives the heights `z`, the `half` widths at the foot and at the
    top, and how far they stand `out`."""
    (z0, z1), (h0, h1), d = n["z"], n["half"], n["out"]
    lamps, lens, near = [], [], 0.54 * d
    for a in places:
        low = [(*line.at(a + x, y), z0) for x, y in ((-h0, 0.0), (-h0, -d), (h0, -d), (h0, 0.0))]
        top = [
            (*line.at(a + x, y), z1) for x, y in ((-h1, 0.0), (-h1, -near), (h1, -near), (h1, 0.0))
        ]
        lamps += [top, low[::-1]]
        lamps += [[low[i], low[(i + 1) % 4], top[(i + 1) % 4], top[i]] for i in range(4)]
        lens += block(line, (a - 0.12, a + 0.12), (-d + 0.05, -0.07), (z0 - 0.014, z0 + 0.01))
    return [("lamp", lamps), ("lens", lens)]


def couplings(line, places, out=0.15, sides=10):
    """Capped hose couplings that stand `out` from a wall at the `places` (a, z)."""
    turn, faces = [2 * math.pi * i / sides for i in range(sides)], []
    steps = ((0.048, 0.02), (0.048, -0.6 * out), (0.057, -0.63 * out), (0.057, -out))
    for a, z in places:
        rows = [
            [(*line.at(a + r * math.cos(t), d), z + r * math.sin(t)) for t in turn]
            for r, d in steps
        ]
        faces += [rows[0][::-1], rows[-1]]
        faces += [
            [p[i - 1], p[i], q[i], q[i - 1]]
            for p, q in zip(rows, rows[1:], strict=False)
            for i in range(sides)
        ]
    return [("zinc", faces)]
