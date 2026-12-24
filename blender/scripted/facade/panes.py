"""A window as closed bodies: one pane and before and behind it the bars of its frame, under a level
or a curved head. Pure; places are the wall line's own `a`, heights are z, and `d` goes in."""

from .patchwork import area


def prism(line, ring, d):
    """A closed body between two depths over a ring that is anticlockwise in (a, z)."""
    ring = ring if area(ring) > 0 else ring[::-1]
    front, back = ([(*line.at(a, e), z) for a, z in ring] for e in d)
    sides = zip(range(len(ring)), [*range(1, len(ring)), 0], strict=True)
    return [front, back[::-1], *([front[j], front[i], back[i], back[j]] for i, j in sides)]


def _head(o, a):
    """The height of the opening's head at a place."""
    for (a0, z0), (a1, z1) in zip(o["head"], o["head"][1:], strict=False):
        if a <= a1 + 1e-9:
            return z0 + (z1 - z0) * (a - a0) / (a1 - a0)
    return o["head"][-1][1]


def _under(o, a0, a1, z0, drop=0.0):
    """The ring from the height z0 up to `drop` under the head between two places."""
    top = [(a, _head(o, a) - drop) for a in (a0, *(a for a, _ in o["head"] if a0 < a < a1), a1)]
    return [(a0, z0), (a1, z0), *top[::-1]]


def window(line, o, n, mullions=(), transoms=(), foot=None):
    """{"frame", "glass"}: the window in the opening `o` of panelled.py. `n` has the bars' width
    `bar`, their two depths `d` and the pane's two depths `pane`, and where the mullions differ from
    the other bars their `post`: how wide they are and how deep their front lies. `foot` ends the
    window over the opening's own foot, where a door stands under it."""
    (a0, a1), z0 = o["a"], o["foot"] if foot is None else foot
    w, d = n["bar"], n["d"]
    post, front = n.get("post", (w, d[0]))
    stops = [a0, *sorted(m for m in mullions), a1]
    frame = []
    for k, a in enumerate(stops):
        if 0 < k < len(stops) - 1:
            frame += prism(line, _under(o, a - post / 2, a + post / 2, z0), (front, d[1]))
        else:
            frame += prism(line, _under(o, *((a, a + w) if k == 0 else (a - w, a)), z0), d)
    for k, (p, q) in enumerate(zip(stops, stops[1:], strict=False)):
        p, q = p + (w if k == 0 else post / 2), q - (w if q == a1 else post / 2)
        low = min(_head(o, p), _head(o, q)) - w
        frame += prism(line, [(p, z0), (q, z0), (q, z0 + w), (p, z0 + w)], d)
        rail = _under(o, p, q, 0.0)[2:]  # along the head, from right to left
        frame += prism(line, [*((a, z - w) for a, z in reversed(rail)), *rail], d)
        for z in transoms:
            if z0 + 2 * w < z < low - w:
                frame += prism(
                    line, [(p, z - w / 2), (q, z - w / 2), (q, z + w / 2), (p, z + w / 2)], d
                )
    glass = prism(line, _under(o, a0 + w / 2, a1 - w / 2, z0 + w / 2, w / 2), n["pane"])
    return {"frame": frame, "glass": glass}
