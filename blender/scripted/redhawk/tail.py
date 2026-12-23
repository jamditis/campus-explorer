"""The hawk's tail: a stiff fan of twelve feathers, flat, open to about 60 degrees, its outer
feathers bowed outward."""

import numpy as np
from redhawk import fans, shapes

COUNT = 12
# the line on which the feathers end, from the right corner to the left one
ENDS = (
    *((-0.915, -0.726, 0.843), (-0.977, -0.605, 0.782), (-1.034, -0.446, 0.733)),
    *((-1.068, -0.336, 0.703), (-1.062, -0.185, 0.706), (-1.067, 0.000, 0.700)),
    *((-1.058, 0.185, 0.704), (-1.058, 0.335, 0.703), (-1.040, 0.476, 0.716)),
    (-0.930, 0.588, 0.815),
)
# the fan's edges from the rump to those corners, each read in several photographs
RIGHT = (
    *((-0.290, -0.190, 1.315), (-0.416, -0.385, 1.180), (-0.517, -0.478, 1.111)),
    *((-0.671, -0.580, 1.018), (-0.833, -0.658, 0.920), ENDS[0]),
)
LEFT = (
    *((-0.270, 0.150, 1.345), (-0.555, 0.328, 1.121), (-0.648, 0.430, 1.035)),
    *((-0.755, 0.525, 0.940), (-0.830, 0.563, 0.883), ENDS[-1]),
)
# along a feather: places v and how much of its width it has there
ALONG = (0.14, 0.36, 0.58, 0.78, 0.96, 1.0)
ROUND = (1, 1, 1, 1, 1, 0.94)  # their ends close up to one edge
TILT, THICK = 0.06, 0.009
COVERTS = (fans.Row(((0, 0.06),), ((0, 0.36),), 1.36, 0.018),)  # one row on the back


def _line(points):
    return fans.even(shapes.path(points, 8), fans.FINE)


class Tail(fans.Sheet):
    """The fan from its right edge to its left."""

    # the wedge reaches nearly to the ends, so that no light falls between the feathers seen along
    # the fan; past the coverts, and on the underside, it is thinner than they are and lies hidden
    thick = ((0, 0.040, 0.014), (0.15, 0.024, 0.008), (0.30, 0.012, 0.004))
    thick += ((0.40, 0.002, 0.002), (0.68, 0.002, 0.002))
    ends, edge = ((0, 1), (0.92, 0.92)), 0.002
    full = ((0, 1.5, 9.5, 11), (0.2, 1.0, 1.0, 0.2))  # thin at the fan's edges, which lie bare
    rest = ((0.0, 0.030, 0), (0.20, 0.026, 0), (0.40, 0.022, 0))

    def __init__(self):
        ends = fans.even(np.array(ENDS), 2 * COUNT + 1)[1::2]
        share = ((np.arange(COUNT) + 0.5) / COUNT)[:, None, None]
        right, left = _line(RIGHT), _line(LEFT)
        t = np.linspace(0, 1, fans.FINE)[:, None]
        straight = [edge[:1] + t * (edge[-1:] - edge[:1]) for edge in (right, left)]
        roots = right[:1] + share * (left[:1] - right[:1])
        lines = roots * (1 - t) + ends[:, None] * t
        # the bow of each edge runs out toward the middle
        lines = lines + (right - straight[0]) * np.maximum(1 - 2 * share, 0)
        super().__init__(lines + (left - straight[1]) * np.maximum(2 * share - 1, 0), -1)

    def vanes(self, i, v):
        """Widths of a feather's vanes at places v: they cover each other, so no light falls
        through."""
        last, following = self.spacing(v)[i].T
        return 0.66 * following, 0.54 * last

    def places(self, i):
        """The places v along a feather at which it is shaped: the same for all."""
        return ALONG

    def feather(self, i):
        """One tail feather, broad and blunt."""
        inner, outer = (w * np.array(ROUND) for w in self.vanes(i, ALONG))
        return self.blade(i, ALONG, inner, outer, TILT, THICK)
