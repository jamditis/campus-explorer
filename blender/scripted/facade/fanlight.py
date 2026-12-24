"""Half-round windows with rays, as pieces for patchwork.skin. Pure; points are (a, z)."""

import math

from .patchwork import Piece, around


def hole(centre, radius, parts=32):
    """The half circle over a level foot."""
    (a, z), turn = centre, [math.pi * i / parts for i in range(parts + 1)]
    return [(a + radius * math.cos(t), z + radius * math.sin(t)) for t in turn]


def _edge(radius, turn, half):
    """The angle at which a line `half` beside the ray `turn` meets the circle."""
    return turn + math.asin(half / radius)


def lights(centre, radius, n, parts=32):
    """The panes between the bars. `n` has the width of the `frame`, of the `bar`s, the middle line
    of the `inner` ring and the `rays` in degrees, from the right to the left."""
    (a, z), half = centre, n["bar"] / 2
    rays = [math.radians(r) for r in n["rays"]]
    rings = [(0.0, n["inner"] - half), (n["inner"] + half, radius - n["frame"])]
    out = []

    def spot(r, t):
        return a + r * math.cos(t), z + r * math.sin(t)

    for r0, r1 in rings:
        for k, (t0, t1) in enumerate(zip([0.0, *rays], [*rays, math.pi], strict=True)):
            low = n["frame"] if k == 0 else half  # the foot rail is as wide as the frame
            high = n["frame"] if k == len(rays) else half
            p, q = _edge(r1, t0, low), 2 * t1 - _edge(r1, t1, high)
            m = max(2, round(parts * (q - p) / math.pi))
            ring = [spot(r1, p + (q - p) * i / m) for i in range(m + 1)]
            if r0:
                p, q = _edge(r0, t0, low), 2 * t1 - _edge(r0, t1, high)
                m = max(2, round(parts * r0 / r1 * (q - p) / math.pi))
                ring += [spot(r0, q + (p - q) * i / m) for i in range(m + 1)]
            else:  # the corner where the two bars meet: (x, y) lies `low` over one, `high` off both
                w = t1 - t0
                along = (high + low * math.cos(w)) / math.sin(w)
                ring.append(
                    (
                        a + along * math.cos(t0) - low * math.sin(t0),
                        z + along * math.sin(t0) + low * math.cos(t0),
                    )
                )
            out.append(ring)
    return out


def pieces(centre, radius, n, d, frame, pane, parts=32):
    """The window as pieces that fill its half circle: bars at depth `d`, panes `deep` behind."""
    panes = lights(centre, radius, n, parts)
    made = [Piece(r, d, frame) for r in around(hole(centre, radius, parts), panes)]
    return made + [Piece(r, d + n["deep"], pane, frame) for r in panes]
