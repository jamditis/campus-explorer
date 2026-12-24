"""Round glass lights on a wall: a bowl on a drum, and a half bowl over a flat lens that looks down.
Pure; faces are rings of (s, u, z) that look out of the light."""

import math

ROWS, SIDES = 4, 16


def _at(line, a, z, x, y, out):
    """The point `x` along the wall and `y` up from the light's middle, `out` before the wall."""
    return (*line.at(a + x, -out), z + y)


def dome(line, a, z, radius, deep, drum=0.0):
    """A round light at the place `a` of the wall `line`, its middle at the height `z`: it stands
    out `deep`, the first `drum` of it with straight sides. (The skin's upper half, its lower half,
    its flat back.)"""

    def rim(r, out):
        turn = [2 * math.pi * i / SIDES for i in range(SIDES)]
        return [_at(line, a, z, r * math.cos(t), r * math.sin(t), out) for t in turn]

    rims = [rim(radius, 0.0)] if drum else []
    for k in range(ROWS):
        t = math.pi / 2 * k / ROWS
        rims.append(rim(radius * math.cos(t), drum + (deep - drum) * math.sin(t)))
    tip, halves = _at(line, a, z, 0, 0, deep), ([], [])
    for i in range(SIDES):
        half, j = halves[i >= SIDES // 2], (i + 1) % SIDES
        for low, high in zip(rims, rims[1:], strict=False):
            half.append([low[i], low[j], high[j], high[i]])
        half.append([rims[-1][i], rims[-1][j], tip])
    return *halves, [rims[0][::-1]]


def hood(line, a, z, wide, high, deep):
    """Half a bowl over a flat lens at the height `z`: (the bowl with its back, the lens)."""

    def rim(k):
        t = math.pi / 2 * k / ROWS
        r, out = math.cos(t), deep * math.sin(t)
        turn = [math.pi * i / SIDES for i in range(SIDES + 1)]
        return [
            _at(line, a, z, r * wide / 2 * math.cos(v), r * high * math.sin(v), out) for v in turn
        ]

    rims, tip = [rim(k) for k in range(ROWS)], _at(line, a, z, 0, 0, deep)
    skin = [
        [low[i], low[i + 1], high[i + 1], high[i]]
        for low, high in zip(rims, rims[1:], strict=False)
        for i in range(SIDES)
    ]
    skin += [[rims[-1][i], rims[-1][i + 1], tip] for i in range(SIDES)]
    lens = [[*(r[0] for r in rims), tip, *(r[-1] for r in reversed(rims))]]
    return [*skin, rims[0][::-1]], lens
