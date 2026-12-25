"""The quatrefoil window over the south doors of the Feliciano School of Business: a lattice of
slanted bars in its square, small panes in the corners and two panes in every lobe. Pure."""

from facade import clip
from facade.patchwork import arc, box


def panes(q):
    """The panes as rings of (a, z). `q` has the outline of chapinhall/quatrefoil.py (`at`, `lobe`,
    `off`, `corner`), the width of the `bar` at its edge and of the bars between the panes, `thin`,
    and the size of the `small` panes."""
    c, t, out = q["corner"] - q["bar"], q["thin"] / 2, []
    lobe = [(q["off"] + x, z) for x, z in arc((0, 0), q["lobe"] - q["bar"], 0, 360, 48)[:-1]]
    k, slant = c - q["small"] - 2 * t, t * 2**0.5
    square = box(-c, c, -c, c)

    def rising(p):
        return p[0] + p[1]

    def falling(p):
        return p[0] - p[1]

    def field(plus, minus):
        """The part of the square between two values each of a + z and of a - z."""
        ring = square
        for way, (low, high) in ((rising, plus), (falling, minus)):
            ring = clip.half(ring, way, low + slant)
            ring = clip.half(ring, lambda p, way=way: -way(p), slant - high)
        return ring

    far = 3 * c
    quarter = [  # what lies to the right; the other three sides are the same, turned
        clip.between(lobe, (c + 2 * t, far), (t, far)),
        clip.between(lobe, (c + 2 * t, far), (-far, -t)),
        field((0, c), (0, c)),
        clip.between(field((c, far), (0, c)), z=(-far, k)),
        clip.between(field((0, c), (c, far)), z=(-k, far)),
        box(k + 2 * t, c, k + 2 * t, c),
    ]
    a, z = q["at"]
    for co, si in ((1, 0), (0, 1), (-1, 0), (0, -1)):
        out += [[(a + x * co - y * si, z + x * si + y * co) for x, y in ring] for ring in quarter]
    return out
