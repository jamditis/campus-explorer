"""The iron balcony over Russ Hall's portal, bowed out in a flat bell curve, and the two stone
shrines with shells beside it. Pure; the numbers are in bay.json.
"""

import math

from facade import blocks
from facade.lines import steps
from facade.masonry import block

from . import carving


def _out(y, a):
    """How far the balcony stands out from the wall at `a`: a bell that is flat at its ends."""
    t = min(abs(a) / y["reach"], 1.0)
    return y["near"] + (y["far"] - y["near"]) * (1 + math.cos(math.pi * t)) / 2


def railing(y, line):
    """Turned bars between a rail at the foot, a thin one in the middle and one on top."""
    (z0, z1), half, rods, iron = y["z"], y["half"], [], []
    way = [line.at(a, -_out(y, a)) for a in steps(-half, half, 0.12)]
    for low, high, e in (
        (z0, z0 + 0.03, 0.02),
        (z1 - 0.022, z1, 0.02),
        (y["middle"] - 0.006, y["middle"] + 0.006, 0.007),
    ):
        iron += blocks.strip(way, [(-e, low), (e, low), (e, high), (-e, high)])
    n = y["bars"]
    for k in range(n):
        a = -y["reach"] + 2 * y["reach"] * k / (n - 1)
        p = line.at(a, -_out(y, a))
        rods.append(("iron", 0.011, (*p, z0 + 0.02), (*p, z1 - 0.01)))
        for low, high, r in (
            (z0 + 0.1, y["middle"] - 0.03, 0.02),
            (y["middle"] + 0.03, z1 - 0.12, 0.02),
        ):
            middle = (low + high) / 2
            skin, ends = blocks.turned(p, [(0.009, low), (r, middle), (0.009, high)], 4)
            iron += skin + ends
    for e in (-1, 1):
        p = line.at(e * (half - 0.012), -y["near"])
        rods.append(("iron", 0.013, (*p, z0 + 0.02), (*p, z1 + 0.01)))
    return iron, rods


def shrine(u, line, e):
    """A pedestal with a carved front, a cap, and on it a shell under an arch of small leaves."""
    a, half, out, (z0, z1), white, relief = e * u["at"], u["half"], u["out"], u["z"], [], []
    white += block(line, (a - half, a + half), (-out, -0.01), (z0, z1 + 0.01))
    way = [line.at(a + x, -o) for x, o in ((-half, 0.0), (-half, out), (half, out), (half, 0.0))]
    k = u["skirt"]
    white += blocks.strip(way, [(-0.03, z0), (k, z0), (k, z0 + 0.05), (0.6 * k, z0 + 0.1),
                                (0.012, z0 + 0.17),
                                (-0.03, z0 + 0.175)])  # fmt: skip
    c = u["cap"]
    (c0, c1), o = c["z"], c["out"] - out
    white += blocks.strip(way, [(-0.03, c0 - 0.012), (0.012, c0 - 0.012), (0.02, c0 + 0.012),
                                (o - 0.012, c0 + 0.022),
                                (o, c0 + 0.032), (o, c1), (-0.03, c1 + 0.004)])  # fmt: skip
    white += block(
        line, (a - half + 0.02, a + half - 0.02), (-out + 0.02, -0.01), (c1 - 0.03, c1 + 0.003)
    )
    sheet = carving.on(line, out)
    top = z1 - 0.03
    shapes = [carving.dome((a, z0 + 0.24), [(0.075, carving.SUNK), (0.06, 0.035), (0.02, 0.05)], 8)]
    shapes += carving.fan((a, z0 + 0.22), 0.14, 15, 165, 7, 0.045, 0.03)
    shapes.append(carving.vase((a, z0 + 0.36), top - z0 - 0.4, 0.16, 0.025)[0])
    for w in (-1, 1):
        shapes.append(carving.scroll((a + w * 0.1, top - 0.06), 0.055, 90, -1.1 * w, 0.035, 0.025))
        shapes.append(carving.leaf((a + w * 0.12, z0 + 0.4), (a + w * 0.13, z0 + 0.58), 0.06, 0.02))
        shapes.append(
            carving.leaf((a + w * 0.08, z0 + 0.16), (a + w * 0.18, z0 + 0.28), 0.06, 0.03)
        )
    relief += carving.laid(shapes, sheet)
    r = u["shell"]
    # the half disc of the shell, closed, with its ribs and the leaves that stand round it
    arc = [
        (a + r * math.cos(t), c1 - 0.01 + (r + 0.01) * math.sin(t))
        for t in (math.pi * k / 12 for k in range(13))
    ]
    front, back = ([(*line.at(x, -d), z) for x, z in arc] for d in (0.09, 0.0))
    white += [front, back[::-1]]
    white += [[front[i], back[i], back[(i + 1) % 13], front[(i + 1) % 13]] for i in range(13)]
    sheet = carving.on(line, 0.09)
    relief += carving.laid(carving.fan((a, c1), r - 0.05, 12, 168, 7, 0.06, 0.03), sheet)
    rim = [
        (a + (r - 0.02) * math.cos(t), c1 + (r - 0.02) * math.sin(t))
        for t in (math.pi * k / 10 for k in range(11))
    ]
    relief += carving.laid([carving.ribbon(rim, 0.045, 0.035)], sheet)
    sheet, tall = carving.on(line, 0.05), u["top"] - c1
    for k in range(7):
        t = math.radians(12 + 26 * k)
        inner, outer = r - 0.01, r + (tall - r) * (0.55 + 0.45 * math.sin(t) ** 2)
        p, q = ((a + d * math.cos(t), c1 + d * math.sin(t)) for d in (inner, outer))
        relief += carving.laid([carving.leaf(p, q, 0.1, 0.035)], sheet)
    return white, relief


def parts(p, line):
    iron, rods = railing(p["balcony"], line)
    (a, b), (c, d) = (shrine(p["urns"], line, e) for e in (-1, 1))
    return [
        ("_balcony", [("iron", iron)], rods),
        ("_shrines", [("carving", a + c), ("round carving", b + d)], []),
    ]
