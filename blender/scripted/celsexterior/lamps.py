"""The black wall lanterns: an arm on a plate, a foot, six panes behind upright bars and a cap.
Pure."""

import math

from facade import blocks, masonry


def lamp(body, v, n):
    line = body.line(v["front"])
    a, _ = body.a(v["front"], v["at"], v["at"])
    z, r, out = v["z"], n["r"], n["out"]
    at = line.at(a, -out)
    iron = masonry.block(line, (a - 0.05, a + 0.05), (-0.02, 0.01), (z - 0.26, z + 0.18))
    iron += masonry.block(line, (a - 0.02, a + 0.02), (-out, -0.01), (z - 0.22, z - 0.18))
    solids = [
        (at, [(0.4 * r, z - 0.3), (r, z - 0.24), (r, z - 0.15)], 6),
        (at, [(r, z + 0.11), (1.15 * r, z + 0.13), (1.1 * r, z + 0.17), (0.2 * r, z + 0.3)], 6),
    ]
    for k in range(6):
        t = math.pi / 3 * k
        corner = (at[0] + 0.88 * r * math.cos(t), at[1] + 0.88 * r * math.sin(t))
        solids.append((corner, [(0.2 * r, z - 0.16), (0.2 * r, z + 0.12)], 3))
    for solid in solids:
        skin, lids = blocks.turned(*solid)
        iron += [*skin, *lids]
    skin, lids = blocks.turned(at, [(0.84 * r, z - 0.155), (0.84 * r, z + 0.115)], 6)
    return iron, [*skin, *lids]


def parts(plan, body):
    made = [lamp(body, v, plan["lamps"]) for v in plan["lamps"]["at"]]
    iron, opal = ([f for part in made for f in part[k]] for k in (0, 1))
    return [("_lanterns", [("iron", iron), ("opal", opal)], [])]
