"""What the hawk stands on: a heap of worn bronze boulders on a round granite block."""

import itertools

import numpy as np
from redhawk import feet, mesh, picture, shapes, thin

MIDDLE = (0.038, 0.035)  # of the block, in the hawk's frame
TOP, WIDE = 0.344, 0.693  # the block's upper face: height and radius
FOOT_EDGE = 0.031  # it lies on a dark bed so high, which stands back under it
# the rock's foot on it: radius by the way round from the front to the left, in degrees; read off
# five photographs that agree to 2 cm. Behind (past 115 and -102) it is inferred
FOOT = (
    (-180, -102, -80, -60, -37, -12, 30, 50, 70, 82, 100, 115, 180),
    (0.62, 0.637, 0.63, 0.618, 0.595, 0.58, 0.586, 0.604, 0.624, 0.61, 0.585, 0.575, 0.62),
)
CLEFT = (0.022, 0.015)  # between the boulders: how deep, and how far to either side
SILL = (0.065, 2.2)  # the heap stands on it with a steep edge at least so high, so steep
SHAPE, ROUND_IT = 4.0, 0.012  # how much more the rock's own shape counts in its shading than
# its triangles, and how far round their corners it is read
WEAR = 0.022  # how round its edges are worn
# how far the hollows between the boulders are filled, for they are one cast: more behind (by x),
# where their shapes are inferred
HEAP = ((-0.25, 0.10), (0.045, 0.012))
NEAR = 30  # degrees: facets of a boulder that turn by less make one face
# the claws of the left foot end on the rock: it keeps its shape there
STAND = [v for k, v in feet.MARKS.items() if k.startswith("left") and k.endswith("talon_tip")]
# the boulders by their corners (x, y, z), traced in the photographs from the front; the corner
# under the inner claw is set where that claw touches it. The last seven, those behind and the one
# that fills the middle, are inferred from the outline from there
BOULDERS = {
    "big": (
        *((0.252, 0.122, 0.500), (0.216, 0.120, 0.545), (0.153, 0.145, 0.570)),
        *((0.055, 0.183, 0.585), (-0.008, 0.286, 0.575), (0.025, 0.377, 0.545)),
        *((0.222, 0.352, 0.540), (0.298, 0.259, 0.545), (0.344, 0.211, 0.520)),
        *((0.318, 0.165, 0.410), (0.305, 0.260, 0.385), (0.240, 0.360, 0.385)),
        *((-0.050, 0.340, 0.400), (0.050, 0.100, 0.400)),
    ),
    "under the toes": (
        *((0.573, -0.034, 0.540), (0.527, -0.055, 0.555), (0.457, 0.007, 0.575)),
        *((0.408, 0.058, 0.575), (0.402, 0.127, 0.550), (0.493, 0.189, 0.470)),
        *((0.563, 0.085, 0.530), (0.460, -0.020, 0.420), (0.500, 0.090, 0.410)),
        *((0.420, 0.190, 0.400), (0.280, 0.020, 0.420)),
        *((0.584, 0.066, 0.543), (0.506, 0.222, 0.522)),  # the tips of two claws stand here
    ),
    "under the inner claw": (
        *((0.548, -0.050, 0.594), (0.545, -0.100, 0.570), (0.500, -0.180, 0.545)),
        *((0.380, -0.110, 0.598), (0.400, -0.190, 0.562), (0.500, -0.030, 0.592)),
        *((0.562, -0.075, 0.480), (0.530, -0.180, 0.470), (0.470, -0.020, 0.500)),
        *((0.370, -0.180, 0.500), (0.400, -0.080, 0.500)),
    ),
    "sill": (
        *((0.551, 0.027, 0.368), (0.413, 0.079, 0.385), (0.340, 0.171, 0.392)),
        *((0.306, 0.378, 0.385), (0.335, 0.513, 0.362), (0.638, 0.037, 0.345)),
        *((0.620, 0.195, 0.345), (0.568, 0.338, 0.345), (0.499, 0.475, 0.345)),
        *((0.394, 0.544, 0.345), (0.300, 0.120, 0.410), (0.220, 0.360, 0.410)),
        *((0.320, 0.100, 0.345), (0.200, 0.380, 0.345)),
    ),
    "front": (
        *((0.568, 0.008, 0.495), (0.599, -0.030, 0.485), (0.551, -0.116, 0.410)),
        *((0.603, -0.148, 0.345), (0.629, 0.060, 0.345), (0.471, 0.089, 0.440)),
        *((0.317, 0.172, 0.392), (0.470, 0.089, 0.375), (0.420, -0.060, 0.470)),
        *((0.420, 0.100, 0.450), (0.380, 0.150, 0.345), (0.596, 0.205, 0.345)),
    ),
    "front right": (
        *((0.494, -0.251, 0.465), (0.465, -0.158, 0.475), (0.541, -0.052, 0.452)),
        *((0.570, -0.108, 0.410), (0.364, -0.474, 0.380), (0.313, -0.511, 0.345)),
        *((0.474, -0.386, 0.345), (0.603, -0.148, 0.345), (0.597, -0.075, 0.345)),
        *((0.360, -0.300, 0.485), (0.400, -0.140, 0.490), (0.250, -0.420, 0.440)),
        (0.220, -0.400, 0.345),
    ),
    "right": (
        *((0.076, -0.487, 0.515), (0.138, -0.514, 0.497), (0.165, -0.532, 0.462)),
        *((0.274, -0.531, 0.415), (0.295, -0.528, 0.345), (0.283, -0.310, 0.485)),
        *((0.349, -0.258, 0.440), (0.071, -0.490, 0.515), (0.216, -0.431, 0.505)),
        *((-0.100, -0.500, 0.470), (-0.130, -0.560, 0.345), (0.020, -0.340, 0.530)),
    ),
    "right plate": (
        *((0.183, -0.356, 0.545), (0.129, -0.306, 0.568), (0.133, -0.215, 0.585)),
        *((0.313, -0.282, 0.480), (0.366, -0.128, 0.512), (0.321, -0.221, 0.565)),
        *((0.495, -0.092, 0.545), (0.376, -0.305, 0.500), (0.537, -0.161, 0.470)),
        *((-0.050, -0.360, 0.565), (0.050, -0.200, 0.590), (0.360, -0.050, 0.560)),
        *((0.100, -0.300, 0.420), (0.450, -0.050, 0.450)),
    ),
    "left front": (
        *((0.207, 0.339, 0.490), (0.190, 0.409, 0.510), (0.113, 0.469, 0.497)),
        *((0.060, 0.507, 0.460), (0.055, 0.545, 0.400), (0.267, 0.612, 0.345)),
        *((0.368, 0.561, 0.345), (0.282, 0.370, 0.375), (0.294, 0.493, 0.355)),
        *((0.020, 0.420, 0.520), (0.120, 0.340, 0.500), (0.503, 0.463, 0.345)),
    ),
    "left": (
        *((-0.133, 0.396, 0.475), (-0.284, 0.404, 0.485), (-0.402, 0.420, 0.462)),
        *((-0.404, 0.459, 0.425), (-0.343, 0.505, 0.400), (0.064, 0.637, 0.345)),
        *((0.250, 0.601, 0.345), (-0.120, 0.400, 0.510), (-0.200, 0.500, 0.440)),
        *((-0.220, 0.540, 0.345), (-0.100, 0.360, 0.345)),
    ),
    "left plate": (
        *((0.009, 0.191, 0.592), (-0.066, 0.258, 0.582), (-0.079, 0.322, 0.566)),
        *((-0.052, 0.388, 0.530), (-0.150, 0.245, 0.572), (-0.184, 0.363, 0.532)),
        *((-0.190, 0.429, 0.500), (-0.200, 0.120, 0.580), (-0.230, 0.300, 0.545)),
        *((-0.180, 0.420, 0.500), (0.000, 0.150, 0.440), (-0.100, 0.400, 0.420)),
    ),
    "back left": (
        *((-0.240, 0.240, 0.545), (-0.220, 0.400, 0.500), (-0.350, 0.330, 0.470)),
        *((-0.340, 0.160, 0.520), (-0.440, 0.220, 0.420), (-0.400, 0.380, 0.410)),
        *((-0.470, 0.250, 0.345), (-0.360, 0.460, 0.345), (-0.200, 0.500, 0.345)),
        (-0.200, 0.200, 0.345),
    ),
    "back": (
        *((-0.220, 0.120, 0.565), (-0.240, -0.100, 0.565), (-0.380, -0.060, 0.515)),
        *((-0.360, 0.100, 0.510), (-0.490, 0.120, 0.445), (-0.505, -0.100, 0.462)),
        *((-0.560, 0.100, 0.345), (-0.570, -0.080, 0.345), (-0.200, 0.000, 0.345)),
    ),
    "back right": (
        *((-0.200, -0.130, 0.565), (-0.140, -0.330, 0.545), (-0.330, -0.300, 0.500)),
        *((-0.380, -0.150, 0.495), (-0.455, -0.250, 0.462), (-0.385, -0.385, 0.468)),
        *((-0.520, -0.300, 0.345), (-0.420, -0.480, 0.345), (-0.200, -0.200, 0.345)),
    ),
    "right back": (
        *((-0.100, -0.360, 0.530), (-0.050, -0.450, 0.490), (-0.250, -0.420, 0.470)),
        *((-0.270, -0.510, 0.400), (-0.100, -0.550, 0.410), (-0.300, -0.500, 0.345)),
        *((-0.100, -0.585, 0.345), (-0.100, -0.300, 0.345)),
    ),
    "middle": (  # the hind claw stands on it
        *((0.300, 0.050, 0.582), (0.160, 0.200, 0.595), (-0.080, 0.260, 0.585)),
        *((-0.220, 0.060, 0.588), (-0.160, -0.220, 0.588), (0.080, -0.280, 0.588)),
        *((0.270, -0.200, 0.575), (0.470, 0.000, 0.345), (0.320, 0.350, 0.345)),
        *((0.000, 0.450, 0.345), (-0.360, 0.300, 0.345), (-0.440, -0.050, 0.345)),
        *((-0.300, -0.360, 0.345), (0.050, -0.440, 0.345), (0.360, -0.330, 0.345)),
    ),
}


def hull(points):
    """The convex hull of a few points in general position: its triangles, seen from outside."""
    n = len(points)
    trio = np.array(list(itertools.combinations(range(n), 3)))
    a, b, c = points[trio].transpose(1, 0, 2)
    out = np.cross(b - a, c - a)
    side = points @ out.T - (a * out).sum(1)
    side[trio.T, np.arange(len(trio))] = 0
    above, below = (side <= 0).all(0), (side >= 0).all(0)
    return np.concatenate([trio[above], trio[below][:, [0, 2, 1]]])


def broad(corners):
    """The few broad faces of a boulder as planes (way out, distance): the facets of the hull round
    its corners, those that turn by less than NEAR degrees taken as one."""
    points = np.array(corners, float)
    far = points[:, :2] - MIDDLE
    low = points[:, 2] < TOP + 0.005
    points[:, 2] -= 0.05 * low  # down into the block; at the foot out past its line, see `field`
    points[:, :2] += 0.10 * (low & (np.hypot(*far.T) > 0.5))[:, None] * far
    a, b, c = points[hull(points)].transpose(1, 0, 2)
    way = np.cross(b - a, c - a)
    size = np.linalg.norm(way, axis=1)
    unit, middle = way / size[:, None], (a + b + c) / 3
    left, out = np.argsort(-size), []
    while len(left):
        mean = unit[left[0]]
        for _ in range(3):
            one = left[unit[left] @ mean > np.cos(np.radians(NEAR))]
            mean = way[one].sum(axis=0)
            mean /= np.linalg.norm(mean)
        at = size[one] @ middle[one] / size[one].sum()
        out.append((*mean, -mean @ at))
        left = np.setdiff1d(left, one, assume_unique=True)[:]
        left = left[np.argsort(-size[left])]
    # where it has no face, it ends a little outside its corners: no two faces run on into a horn
    ways = np.array([w for w in itertools.product((-1, 0, 1), repeat=3) if any(w)], float)
    ways /= np.linalg.norm(ways, axis=1)[:, None]
    bare = (ways @ np.array(out)[:, :3].T).max(axis=1) < 0.8
    return out + [(*w, -(points @ w).max() - 0.01) for w in ways[bare]]


FACES = {name: broad(corners) for name, corners in BOULDERS.items()}


def foot(x, y):
    """How far a place lies inside the line of the foot."""
    x, y = x - MIDDLE[0], y - MIDDLE[1]
    return np.interp(np.degrees(np.arctan2(y, x)), *FOOT) - np.hypot(x, y)


def _boulder(name, x, y, z):
    """One boulder as a distance shape: its two nearest faces meet in a worn edge."""
    second = first = -np.inf
    for a, b, c, d in FACES[name]:
        away = a * x + b * y + c * z + d
        second, first = np.maximum(second, np.minimum(first, away)), np.maximum(first, away)
    return shapes.both(second, first, WEAR)


def _nearest(x, y, z):
    """The distances from the nearest and the second nearest of the boulders and the sill."""
    high, steep = SILL
    behind = np.interp(x, HEAP[0], (1, 0))
    edge = (z - TOP - steep * foot(x, y)) / np.hypot(1, steep)
    first, second = shapes.both(edge, z - TOP - high, 0.010), np.inf
    for name in BOULDERS:
        if name != "middle":
            one = _boulder(name, x, y, z)
            second = np.minimum(np.maximum(first, one), second)
            near, filled = (shapes.join(first, one, k) for k in HEAP[1][::-1])
            first = near + behind * (filled - near)
    return first, second


def field(x, y, z):
    """The heap as a distance shape: boulders with worn edges, uneven faces and thin ledges, and
    clefts where they meet."""
    first, second = _nearest(x, y, z)
    deep, wide = CLEFT
    out = first + deep * np.exp(-(((second - first) / wide) ** 2))
    out = np.minimum(out, _boulder("middle", x, y, z) + 0.012)
    ledge = z + 0.25 * x - 0.15 * y  # they dip a little to the front
    rough = 0.008 * shapes.lumps(x, y, ledge, (0.16, 0.16, 0.055), 5)
    rough = rough + 0.003 * shapes.lumps(x, y, z, 0.09, 6)
    out = shapes.both(out, 0.1 * (z - TOP) - foot(x, y), 0.012) + rough
    return np.maximum(out, TOP - 0.012 - z)


def rock(step=0.022, count=5000):
    """The heap as one mesh of about `count` triangles with crisp edges, which of them lie in the
    clefts, how their shading leans, and where their corners lie in the rock's picture."""
    low, high = (np.array([*MIDDLE, 0]) + s * (max(FOOT[1]) + 0.05) for s in (-1, 1))
    low[2], high[2] = TOP - 0.03, 0.66
    verts, faces = mesh.skin(field, mesh.grid(low, high, step))
    verts = mesh.crisp(field, verts, 0.4 * step)
    away = [np.linalg.norm(verts - tip, axis=1) for tip in STAND]
    verts, faces = thin.thinned(verts, faces, count, np.min(away, axis=0) < 1.2 * step)
    corners = verts[faces]
    a, b, c = corners.transpose(1, 0, 2)
    way = np.cross(b - a, c - a)
    way /= np.maximum(np.linalg.norm(way, axis=1), 1e-12)[:, None]
    middle = corners.mean(axis=1)
    first, second = _nearest(*middle.T)
    # it is shaded as the worn rock itself turns at each corner, not as its triangles do
    _, turn = mesh.probe(field, verts, ROUND_IT)
    turn = SHAPE * turn[faces]
    # the picture lies on each triangle from the side it faces most
    seen = np.array([(1, 2), (0, 2), (0, 1)])[np.abs(way).argmax(axis=1)]
    spot = np.take_along_axis(corners, seen[:, None].repeat(3, axis=1), axis=2) / picture.REPEAT
    return (verts, faces), second - first < 0.6 * CLEFT[1], turn, spot


def block(sides=48):
    """The granite block, flat on top, its side split rough. Gives the mesh, a name for each of its
    triangles (the bed it lies on is dark) and the places of their corners in the side's picture."""
    column = 2 * np.pi * np.arange(sides) / sides
    c, s = np.cos(column), np.sin(column)

    def line(z, out, rough=0.0):
        """The points at one height, `out` from the middle, moved by `rough` times the bulges."""
        x, y = WIDE * c, WIDE * s
        bulge = 0.012 * shapes.lumps(x, y, z, 0.24, 21) + 0.007 * shapes.lumps(x, y, z, 0.10, 22)
        r = out + rough * bulge
        return np.stack([MIDDLE[0] + r * c, MIDDLE[1] + r * s, np.full(sides, z)], 1)

    rows = [(FOOT_EDGE, 0.703), (0.080, 0.716, 1), (0.130, 0.720, 1), (0.185, 0.722, 1)]
    rows += [(0.240, 0.718, 1), (0.295, 0.708, 1), (TOP, WIDE)]
    stone = mesh.tube([line(*row) for row in rows])
    bed = mesh.tube([line(z, 0.655)[::2] for z in (0.0, FOOT_EDGE + 0.004)])
    kind = np.full(len(stone[1]) + len(bed[1]), "stone")
    kind[: 2 * sides * (len(rows) - 1)] = "split"
    kind[len(stone[1]) :] = "bed"
    strip, side, ring = mesh.strips(len(rows), sides)
    up = (np.array([z for z, *_ in rows])[ring] - FOOT_EDGE) / (TOP - FOOT_EDGE)
    spot = np.zeros((len(kind), 3, 2))
    spot[: len(strip)] = np.stack([(strip + side) / sides * picture.ROUND, 0.02 + 0.96 * up], -1)
    return mesh.gather([stone, bed]), kind, spot
