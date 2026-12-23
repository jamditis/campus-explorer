"""The long feathers of the hawk's head and neck: one combed skin in relief from the face to the
neck, the big free locks on it, the fringe over the brow and the bristles before the eyes.

The strands follow a comb of lines on the skin (`comb`). A place on it is `k`, the number of the
line (once round, from the middle of the brow down the left side and up the right one), and `f`,
how far it is from the face (0) to the border on the neck (1).
"""

import functools

import numpy as np
from redhawk import coat, combed, fans, head, mesh, picture, plumage, shapes
from redhawk.coat import seeded, turned
from redhawk.wings import MEASURED

# where the strands begin round the face, on one side (see head.sided): from the brow's front over
# its rear end and down behind the eye and the corner of the mouth to the chin
FACE = (
    *((1.051, 0.000, 1.587), (1.040, 0.020, 1.588), (1.013, 0.049, 1.603), (0.982, 0.075, 1.619)),
    *((0.947, 0.099, 1.642), (0.916, 0.114, 1.665), (0.875, 0.123, 1.690), (0.858, 0.127, 1.665)),
    *((0.853, 0.129, 1.637), (0.846, 0.129, 1.610), (0.824, 0.128, 1.586), (0.808, 0.122, 1.558)),
    *((0.838, 0.106, 1.535), (0.880, 0.080, 1.514), (0.912, 0.040, 1.500), (0.918, 0.000, 1.496)),
)
# from one line of the comb to the next there, by the pieces of FACE: close over the beak, few over
# the eye, for there the strands run back along the brow; and how far apart they should lie later
APART = (*[0.0043] * 3, *[0.0165] * 3, *[0.0098] * 5, *[0.0195] * 4)
WISH = (*[0.0055] * 3, *[0.0045] * 3, *[0.0100] * 5, *[0.0160] * 4)
SQUARE = ((0.868, 0.885, 0.965, 1.010), (1.0, 0.0, 0.0, 1.0))  # by x, which leave it squarely
AXIS = np.array([(1.000, head.MID, 1.550), (0.505, -0.030, 1.700)])  # inside head and neck
TOP, THROAT = (-0.08, 0.0, 1.0), (0.55, 0.0, -0.85)  # ways from its end to the border on the neck
STEPS = 12  # points along a line of the comb
EVEN = 0.8  # how evenly its lines are spaced: 1 is as evenly as may be
FIRST = 0.022  # its first step, where it leaves the face squarely
ROUNDS = 60  # steps in which the net settles
# the rows of the combed skin along the comb; how high its locks stand, flatter toward the brow
ALONG = (0.0, 0.03, *np.linspace(0.08, 1.0, 13))
RELIEF, CALM = 0.013, ((0.60, 0.80, 0.97), (1.0, 0.8, 0.45))
TIPS = (0.001, 0.007)  # how far its front edge hangs down over the cere
# the big locks: places from root to tip, their width there, how high their edges lie over the
# skin, and how much of their free tip's height they have there
WAY = (0.0, 0.10, 0.35, 0.60, 0.82, 0.95, 1.0)
SLIM = (0.0, 0.55, 0.92, 1.0, 0.86, 0.50, 0.0)
BROAD = 1.35  # its width against the one read off between two shadows: its sides lie in them
EDGE = (-0.010, -0.005, -0.003, -0.002, 0.000, 0.002, 0.002)
FREE = (0.0, 0.0, 0.05, 0.20, 0.55, 0.92, 1.0)
CREST = (0.002, 0.30)  # how high the ridges stand over the edges, and more by half its width
TWIN = 0.020  # locks wider than this have two ridges
YIELD = (0.9, 1.5)  # the combed skin lies low under a big lock and beside it, in half-widths
# the bristles before the eye fan out from it: distances from its middle, and the angles between
# which they stand, from straight ahead (0) to the mouth (90)
FAN = ((0.041, 0.057, 0.073, 0.090, 0.107), (-12, 88))
# and the line under the brow from which short tufts hang before the eye and over the cere (see
# head.sided)
UNDER = (
    *((0.915, 0.108, 1.648), (0.945, 0.092, 1.624), (0.985, 0.066, 1.600)),
    *((1.015, 0.036, 1.583), (1.030, 0.006, 1.576)),
)


def _ring():
    """The first point of every line, round the face, and how far each should lie from the next."""
    line = shapes.path(head.sided(FACE, 1), 6)
    step = np.linalg.norm(np.diff(line, axis=0), axis=1)
    count, wish = (np.r_[0, np.cumsum(v)] for v in (step / np.repeat(APART, 6), np.repeat(WISH, 6)))
    half = int(round(count[-1]))
    row = np.linspace(0, count[-1], half + 1)
    left = np.stack([np.interp(row, count, line[:, i]) for i in range(3)], 1)
    right = left[-2:0:-1] * [1, -1, 1] + [0, 2 * head.MID, 0]
    middle = np.interp(0.5 * (row[1:] + row[:-1]), count[1:], np.repeat(WISH, 6))
    return np.concatenate([left, right]), np.concatenate([middle, middle[::-1]])


def _out(root, way):
    """Where rays from inside head and neck leave the skin."""
    low, high = np.zeros(len(way)), np.full(len(way), 0.36)
    for r in np.linspace(0.03, 0.36, 12):
        outside = coat.bird(*(root + r * way).T) > 0
        high = np.where(outside & (r < high), r, high)
    low = np.maximum(high - 0.03, 0)
    for _ in range(9):
        r = 0.5 * (low + high)
        inside = coat.bird(*(root + r[:, None] * way).T) < 0
        low, high = np.where(inside, r, low), np.where(inside, high, r)
    return root + high[:, None] * way


def _border(n):
    """The last point of every line, evenly round the neck."""
    turn = 0.5 * np.pi - 2 * np.pi * np.arange(181) / 180
    high = np.sin(turn)[:, None]
    way = np.cos(turn)[:, None] * [0, 1, 0] + np.where(high > 0, high * [TOP], -high * [THROAT])
    line = _out(AXIS[1], way / np.linalg.norm(way, axis=1)[:, None])
    long = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
    at = np.arange(n) / n * long[-1]
    return np.stack([np.interp(at, long, line[:, i]) for i in range(3)], 1)


def _onto(points, most=0.05):
    """Points brought onto the skin, and the ways out of it there."""
    flat = points.reshape(-1, 3)
    away, out = mesh.probe(coat.bird, flat)
    flat = flat - np.clip(away, -most, most)[:, None] * out
    return flat.reshape(points.shape), out.reshape(points.shape)


def _spaced(net, wish):
    """The same net with its lines about as far apart round each of its rings as they should be,
    each half between the middle of the brow and the throat for itself."""
    n, last = len(net), net.shape[1] - 1
    out = net.copy()
    apart = np.linalg.norm(np.roll(net, -1, axis=0) - net, axis=2)
    for half, gaps in (
        (np.arange(n // 2 + 1), np.arange(n // 2)),
        (np.r_[n : n // 2 - 1 : -1] % n, np.arange(n - 1, n // 2 - 1, -1)),
    ):
        for j in range(1, last):
            now = np.r_[0, np.cumsum(apart[gaps, j])]
            share = j / last
            goal = (1 - share) * wish[gaps] / wish[gaps].sum() + share / len(gaps)
            goal = np.r_[0, np.cumsum(goal)] * now[-1]
            pull = EVEN * min(1, share / 0.25)
            q = (1 - pull) * now + pull * goal
            line = net[half, j]
            out[half, j] = np.stack([np.interp(q, now, line[:, i]) for i in range(3)], 1)
    return out


@functools.cache
def comb():
    """The lines of the comb on the skin (line, step, xyz): they leave the face squarely, but over
    the eyes run back along the brow, and lie between it and the border on the neck as a
    stretched net does."""
    ring, wish = _ring()
    border = _border(len(ring))
    _, out = _onto(ring)
    square = np.cross(out, np.roll(ring, -1, axis=0) - np.roll(ring, 1, axis=0))
    square = sum(np.roll(square, i, axis=0) for i in range(-3, 4))  # a fan where the ring turns
    first = _onto(ring + FIRST * fans.unit(square))[0]
    held = np.where(_brow(ring) > 0, np.interp(ring[:, 0], *SQUARE), 1.0)[:, None]
    share = np.linspace(0, 1, STEPS - 1)[None, :, None]
    net = first[:, None] * (1 - share) + border[:, None] * share
    root = AXIS[0] + np.clip((net - AXIS[0]) @ (AXIS[1] - AXIS[0]), 0, None)[..., None] * (
        AXIS[1] - AXIS[0]
    ) / np.sum((AXIS[1] - AXIS[0]) ** 2)
    way = fans.unit((net - root).reshape(-1, 3))
    net = _out(root.reshape(-1, 3), way).reshape(net.shape)
    net = np.concatenate([ring[:, None], net], axis=1)
    after = 1 / wish[:, None, None]
    before = np.roll(after, 1, axis=0)
    for i in range(ROUNDS):
        if i in (0, 10, 20):
            net = _spaced(net, wish)
        beside = np.roll(net, 1, axis=0) * before + np.roll(net, -1, axis=0) * after
        beside = (beside / (before + after))[:, 1:-1]
        behind = 0.5 * (net[:, 2:] + net[:, :-2])
        net[:, 1:-1], _ = _onto(0.2 * net[:, 1:-1] + 0.45 * beside + 0.35 * behind)
        net[:, 1] = held * first + (1 - held) * net[:, 1]
    return net


def number():
    """How many lines there are, once round."""
    return len(comb())


@functools.cache
def _long():
    """How long each line is as a share of the longest: hair waves less where it is short."""
    long = np.linalg.norm(np.diff(comb(), axis=1), axis=2).sum(axis=1)
    return long / long.max()


def place(k, f):
    """Points of the skin at lines k and shares f, and the ways out of it there."""
    k, f = np.broadcast_arrays(np.asarray(k, float), np.asarray(f, float))
    net = comb()
    n, last = len(net), net.shape[1] - 1
    turn = 2 * np.pi * k / n
    wave, curl = (np.interp(f, (0.05, 0.5, 1.0), v) for v in ((0.3, 1.2, 1.8), (0.2, 0.9, 1.3)))
    long = _long()[np.round(k).astype(int) % n] ** 1.5
    k = k + long * wave * np.sin(9 * f + 1.6 * np.sin(2 * turn + 0.6) + 0.5 * np.cos(5 * turn))
    k = k + long * curl * np.sin(19 * f + 2.4 * np.sin(3 * turn + 1.1) + 1.2 * np.cos(7 * turn))
    i, j = np.floor(k).astype(int), np.clip(np.floor(f * last).astype(int), 0, last - 1)
    s, t = (k - i)[..., None], (f * last - j)[..., None]
    a, b = net[i % n], net[(i + 1) % n]
    own = np.arange(k.size).reshape(k.shape)
    a, b = (v.reshape(-1, last + 1, 3) for v in (a, b))
    flat = j.ravel()
    low = (1 - s) * a[own, flat[own]] + s * b[own, flat[own]]
    high = (1 - s) * a[own, flat[own] + 1] + s * b[own, flat[own] + 1]
    p, _ = _onto(low + t * (high - low))
    return _onto(p)


def _brow(first):
    """1 for the lines that begin on the brow, where the strands end thick and free over eye and
    beak, 0 for those that come out of the skin round the cheeks: from their first points."""
    x, y, z = first.T
    z = z + head.TILT * (y - head.MID)
    return np.clip((x - 0.868) / 0.02, 0, 1) * np.clip((z - 1.56) / 0.02, 0, 1)


def pelt():
    """The combed skin: a sleeve round head and neck in relief, its waving locks the same ones that
    are drawn on it (combed.py). With it a name for each triangle, and where the corners lie in the
    locks' picture."""
    rng = np.random.default_rng(61)
    n = number()
    first = comb()[:, 0]
    brow = _brow(first)
    k, f = np.arange(n)[:, None], np.array(ALONG)
    p, out = place(k, f)
    near = np.interp(p[..., 0], *CALM)
    clear = _clear(p.reshape(-1, 3)).reshape(p.shape[:2])
    high = 0.002 + near * RELIEF * combed.heights(np.broadcast_to(k, p.shape[:2]), f)
    high = high * (0.3 + 0.7 * clear) - 0.004 * (1 - clear)
    high[:, 0] = 0.3 * high[:, 0] - 0.004 * (1 - brow)
    high[:, -2:] = [0.4, 0] * high[:, -2:] - [0, 0.004]  # it ends under the neck's scales
    step = high[..., None] * out
    step[..., 2] += _brow(p.reshape(-1, 3)).reshape(p.shape[:2]) * np.clip(-step[..., 2], 0, None)
    skin = p + step  # which never lowers the brow's edge over the eye
    # on the brow it ends in ragged tips that hang down over the eye and the cere
    tip = first - comb()[:, 1]
    long = np.interp(first[:, 0], (0.95, 1.0), (0.1, 1.0)) * rng.uniform(*TIPS, n)
    tip *= (brow * long)[:, None] / np.linalg.norm(tip, axis=1)[:, None]
    root, end = p[:, 0] + tip - 0.009 * out[:, 0], p[:, -1] - 0.012 * out[:, -1]
    rings = np.concatenate([root[:, None], skin, end[:, None]], axis=1).transpose(1, 0, 2)
    verts, faces = mesh.tube(rings)
    kind = np.full((len(rings) - 1, 2, n), "locks")
    kind[0, :, brow > 0] = "deep"  # the brow's underside
    kind = np.r_[kind.ravel(), ["deep"] * 2 * n]
    strip, side, ring = mesh.strips(len(rings), n)
    up = np.array([0, *ALONG, 1]).clip(0.004, 0.996)[ring]
    return (verts, faces), kind, np.stack([(strip + side) / n, up], -1)


@functools.cache
def _big():
    """The big locks of the mane where the photographs show them: for each its line on the skin at
    even steps, its width and how high its tip stands."""
    out = []
    for wide, lift, *line in MEASURED["locks"]["left"] + MEASURED["locks"]["right"]:
        line = shapes.path(np.reshape(line, (-1, 3)), 8)
        long = np.linalg.norm(np.diff(line, axis=0), axis=1).sum()
        out.append((fans.even(line, int(long / 0.005) + 2), wide, lift, long))
    return out


def _clear(points):
    """How free the skin is of big locks: 0 under them, 1 away from them."""
    near = np.full(len(points), np.inf)
    for line, wide, _, _ in _big():
        half = 0.5 * BROAD * wide * np.interp(np.linspace(0, 1, len(line)), WAY, SLIM)
        away = np.linalg.norm(points[:, None] - line[None, 1:-1], axis=2)
        near = np.minimum(near, (away / np.maximum(half[1:-1], 0.004)).min(axis=1))
    return np.clip((near - YIELD[0]) / (YIELD[1] - YIELD[0]), 0, 1)


def tufts():
    """The big locks: the crown's cap ends in them, some curl over the nape, others sweep down
    behind the cheeks or run out on the neck's scales. Each comes out of the combed skin as a fold
    with one ridge or two and ends blunt and free over a dark hollow. Gives the mesh, a name for
    each triangle, how the shading leans and the places in the feathers' picture."""
    rng = np.random.default_rng(83)
    parts, kinds, leans, spots = [], [], [], []
    for line, wide, lift, long in _big():
        rows = int(np.clip(round(long / 0.038), 4, 12))
        t = np.r_[0, np.linspace(0.08, 0.95, rows), 1]
        at = np.linspace(0, 1, len(line))
        p, out = _onto(np.stack([np.interp(t, at, line[:, i]) for i in range(3)], 1))
        left = fans.unit(np.cross(out, np.gradient(p, axis=0)))
        half = 0.5 * BROAD * wide * np.interp(t, WAY, SLIM)
        edge = np.interp(t, WAY, EDGE) + lift * np.interp(t, WAY, FREE)
        ridge = edge + CREST[0] + CREST[1] * half
        if wide > TWIN:
            a = (1, rng.uniform(0.4, 0.6), rng.uniform(-0.1, 0.1), rng.uniform(-0.6, -0.4), -1)
            b = (edge, ridge, edge + 0.45 * (ridge - edge), ridge * rng.uniform(0.8, 1), edge)
        else:
            a, b = (1, rng.uniform(-0.3, 0.3), -1), (edge, ridge, edge)
        ring = [
            p + (s * half)[:, None] * left + h[:, None] * out for s, h in zip(a, b, strict=True)
        ]
        verts, faces, lean = mesh.arched(np.stack(ring, 1)[1:-1], 0.45)
        verts[-2:] = (p + (edge + 0.3 * (ridge - edge))[:, None] * out)[[0, -1]]
        kind = np.full(len(faces), "plume")
        kind[np.arange(len(faces)) % len(a) == len(a) - 1] = "deep"  # its underside
        parts.append((verts, faces))
        kinds.append(kind)
        leans.append(lean)
        strip, side, ring = mesh.strips(rows, len(a))
        across = np.r_[a, a[0]][(strip + side).astype(int)] * np.ones(ring.shape)
        way = long * ring / (rows - 1) / picture.CELLS["hair"][-1]  # to and fro on a long one
        way = np.interp(way, (0, 1, 1.7, 2.4, 3.1), (0, 1, 0.3, 1, 0.3))
        spots.append(picture.place("hair", len(parts), across, way))
    return mesh.gather(parts), *(np.concatenate(v) for v in (kinds, leans, spots))


def along(line, way, step, first=0.5):
    """Points every `step` along a line of the head on one side (see head.sided)."""
    line = shapes.path(head.sided(line, way), 6)
    long = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
    q = np.arange(first * step, long[-1], step)
    return np.stack([np.interp(q, long, line[:, k]) for k in range(3)], 1)


def bristles():
    """The fine short feathers before each eye, fanned out from it down to the mouth and forward to
    the beak, and the tufts that hang from the brow over the cere."""
    eye, out = np.array(head.EYE), np.array(head.LOOK)
    ahead = np.cross((0, 0, 1), out) * [-1, -1, 1]
    ahead /= np.linalg.norm(ahead)
    down = np.cross(ahead, out)
    down *= -np.sign(down[2]) / np.linalg.norm(down)
    rows, (low, high) = FAN
    at, way = [], []
    for i, r in enumerate(rows):
        n = int(np.radians(high - low) * r / 0.0095)
        turn = np.radians(low + (high - low) * (np.arange(n) + 0.25 + 0.5 * (i % 2)) / n)
        fan = np.cos(turn)[:, None] * ahead + np.sin(turn)[:, None] * down
        at.append(eye + r * fan)
        way.append(fan + 0.35 * down)
    at, way = np.concatenate(at), np.concatenate(way)
    tufts = along(UNDER, 1, 0.0095) - [0, head.MID, 0]
    at = np.concatenate([at, tufts])
    way = np.concatenate([way, np.tile([0.15, -0.35, -1.0], (len(tufts), 1))])
    at = np.concatenate([head.sided(at, side) for side in (1, -1)])
    way = np.concatenate([way, way * [1, -1, 1]])
    n = len(at)

    def flow(p, out):
        ahead = way - (way * out).sum(axis=1)[:, None] * out
        ahead /= np.linalg.norm(ahead, axis=1)[:, None]
        return turned(ahead, out, 0.30 * seeded(n, 71))

    long = 0.034 * (1 + 0.25 * seeded(n, 72))
    return plumage.comb(plumage.BRISTLE, at, flow, long, 0.0062, 0.0035, head.field, steps=4)
