"""The thin bars on the window panes of Dinallo Heights: each a closed three-sided bar whose base
lies behind the pane. Cut into the pane, bars would take three times as many triangles. Pure."""

import math

from facade.patchwork import Piece, arc, arched, around

NARROW = 0.5  # m: a pane narrower than this has no upright bar
IN, OUT = 0.006, 0.01  # m: how far a bar reaches behind the pane and stands before it


def muntins(line, rows, g):
    """The bars that part each sash of the double-hung windows in a wall into two panes across and
    two up. `rows` gives the storeys from above: [(z, [(openings, face), ...]), ...]. A bar runs on
    from window to window inside the wall, so that a whole row or column takes one; in a raised
    bay, whose panes lie before the wall, each window has its own."""
    level_at, upright_at = {}, []
    for k, (z, windows) in enumerate(rows):
        ends, middle = (z[0] + g["bar"], z[1] - g["bar"]), sum(z) / 2
        for openings, face in windows:
            d = round(face + g["back"] + g["deep"], 4)
            panes = [p for _, sashes in openings for p in sashes]
            alone = None if d > 2 * OUT else panes[0][0]
            for h in ((z[0] + middle) / 2, (z[1] + middle) / 2):
                level_at.setdefault((h, d, alone), []).extend((panes[0][0], panes[-1][1]))
            for a0, a1 in panes:
                if a1 - a0 > NARROW:
                    upright_at.append((round((a0 + a1) / 2, 4), d, k, ends))
    half, out = g["muntin"] / 2, []
    for (h, d, _), places in level_at.items():
        out += level(line, (min(places), max(places)), h, half, d)
    runs = []
    for a, d, k, z in sorted(upright_at):
        if runs and runs[-1][:2] == [a, d] and d > 2 * OUT and runs[-1][2] == k - 1:
            runs[-1][2:] = [k, (z[0], runs[-1][3][1])]
        else:
            runs.append([a, d, k, z])
    for a, d, _, z in runs:
        out += upright(line, a, half, z, d)
    return out


def segment(centre, r, x, foot):
    """The outline under an arc of radius `r` between two values of `x` from the centre."""
    c, z = centre
    turn = [math.degrees(math.acos(max(-1.0, min(1.0, v / r)))) for v in x]
    parts = max(2, round(abs(turn[0] - turn[1]) / 8))
    head = arc(centre, r, turn[1], turn[0], parts)
    ring = [(c + x[0], z + foot), (c + x[1], z + foot), *head]
    return [p for p, q in zip(ring, [ring[-1], *ring[:-1]], strict=True) if math.dist(p, q) > 1e-4]


def half_round(outline, side, one, g):
    """A half-round window in the wall `side` of an outline: a frame with two uprights and its
    three panes. Gives the bars of the middle pane."""
    c, foot, r = outline.a(side, one["at"])[0], one["z"], one["radius"]
    bar, m = one["bar"], one["mullion"]
    spans = (
        (-(r - bar) + 0.003, -m - bar / 2),
        (-m + bar / 2, m - bar / 2),
        (m + bar / 2, r - bar - 0.003),
    )
    holes = [segment((c, foot), r - bar, x, bar) for x in spans]
    whole = arched(c - r, c + r, foot, foot + r, one["parts"])
    whole = whole[:1] + whole[1:2] + [p for p in whole[2:] if p[1] > foot + 1e-6]
    pieces = [Piece(ring, g["back"], g["frame"], "wall") for ring in around(whole, holes)]
    pieces += [Piece(ring, g["back"], g["pane"]) for ring in holes]
    outline.inlay(side, pieces, whole)
    line, half, d = outline.line(side), g["muntin"] / 2, g["back"]
    out = level(line, (c - m + bar / 2, c + m - bar / 2), foot + r / 2, half, d)
    return out + upright(line, c, half, (foot + bar, foot + r - bar - 0.01), d)


def upright(line, a, half, z, d, out=OUT):
    section = [(a - half, d + IN), (a, d - out), (a + half, d + IN)]
    low, high = ([(*line.at(*p), h) for p in section] for h in z)
    return prism(low, high)


def level(line, a, z, half, d, out=OUT):
    section = [(z - half, d + IN), (z + half, d + IN), (z, d - out)]
    left, right = ([(*line.at(v, e), h) for h, e in section] for v in a)
    return prism(left, right)


def prism(low, high):
    """A closed bar between two triangles of which `low` is clockwise as seen from its own end's
    outside turned about, so that its sides look out."""
    sides = [[low[i - 1], low[i], high[i], high[i - 1]] for i in range(3)]
    return [low[::-1], high, *sides]
