"""The hawk's coat: scale-like feathers on the body, the ragged feathers in which the thighs end and
the folded stems behind the shanks. The long feathers of head and neck are in mane.py."""

import functools

import numpy as np
from redhawk import body, head, mesh, picture, plumage, thin, wings

SKULL_MIDDLE = (0.86, head.MID, 1.66)
MANE = (
    (1.48, 1.55, 1.62, 1.75),
    (0.88, 0.80, 0.68, 0.59),
)  # heights, and x where the neck's locks begin
LEGS = (body.LEG_RIGHT, body.LEG_LEFT)
THIGH = 1.21  # from here down the feathers lie in rings round each leg


def bird(x, y, z):
    """Body and head in one."""
    return np.minimum(body.field(x, y, z), head.field(x, y, z))


@functools.cache
def skin():
    """The fine skin of body and head on which the rows of feathers are drawn."""
    return mesh.skin(bird, mesh.grid((-0.5, -0.5, 0.45), (1.12, 0.5, 2.1), 0.018))


def core(count=460):
    """The skin under the feathers in few triangles, for they hide it; the face has its own. Where
    a flat triangle spans a fold, as between the thighs, it is sunk, or it would bury them."""
    cut, steps = 0.84, 4  # the stems of the legs carry on below

    def field(x, y, z):
        under = np.interp(x, (0.52, 0.58), (0.0, 0.010))  # the mane has a skin of its own
        return np.maximum(np.maximum(bird(x, y, z) + under, x - 0.87), cut - z)

    fine = mesh.skin(field, mesh.grid((-0.5, -0.4, 0.8), (0.9, 0.4, 2.1), 0.05))
    verts, faces = thin.thinned(*fine, count)
    share = np.array([(a, b, steps - a - b) for a in range(5) for b in range(5 - a)]) / steps
    for _ in range(3):
        spread = np.einsum("wk,tkc->twc", share, verts[faces])
        high = field(*spread.reshape(-1, 3).T).reshape(spread.shape[:2]).max(axis=1)
        sink = np.zeros(len(verts))
        np.maximum.at(sink, faces, np.maximum(high - 0.002, 0)[:, None])
        verts = verts - sink[:, None] * mesh.probe(field, verts)[1]
    return verts, faces


def away(x, y, z):
    """Grows the way the body's feathers point: away from the head."""
    a, b, c = SKULL_MIDDLE
    return np.sqrt((x - a) ** 2 + (y - b) ** 2 + (z - c) ** 2)


def seeded(n, seed):
    """`n` even random numbers from -1 to 1, the same at every build."""
    return np.random.default_rng(seed).uniform(-1, 1, n)


def turned(along, out, by):
    """Directions swung about the outward ones by angles in radians."""
    by = np.asarray(by)[:, None]
    return along * np.cos(by) + np.cross(out, along) * np.sin(by)


def _broad(far):
    """How much broader the feathers are near the head, by their way from it: 5.5 cm on the
    shoulders, 4.5 cm on the belly, measured in the photograph from the right."""
    return np.interp(far, (0.45, 0.70), (1.20, 1.0))


def _scales(at, value, seed):
    """Rounded feathers at root points, pointing the way `value` grows."""
    _, out = mesh.probe(bird, at)
    n = len(at)
    along = turned(plumage.heading(value, at, out), out, 0.17 * seeded(n, seed))
    grow = (1.04 + 0.17 * seeded(n, seed + 1)) * _broad(away(*at.T))
    lift = 0.013 + 0.002 * seeded(n, seed + 2)
    return plumage.lay(plumage.SCALE, at, along, out, 0.068 * grow, 0.056 * grow, lift, bird)


def scales():
    """Rounded feathers in rows over neck, breast and back, away from the head."""
    verts, faces = skin()
    levels = np.r_[np.arange(0.20, 0.60, 0.037), np.arange(0.60, 0.80, 0.031)]
    levels = np.r_[levels, np.arange(0.80, 1.42, 0.035)]
    at, _ = plumage.rows(verts, faces, away(*verts.T), levels, 0.046 * _broad(levels))
    leg = (at[:, 2] < THIGH) & (body.legs(*at.T) < 0.012)
    keep = (at[:, 2] > 0.97) & ~leg & (at[:, 0] < np.interp(at[:, 2], *MANE))
    # none on the rump's narrow sides, where the tail's outer feathers come out
    keep &= (at[:, 0] > -0.27) | (np.abs(at[:, 1] + 0.03) < 0.17)
    for side in body.SHOULDERS:  # nor on the arms, whose own feathers begin in the shoulders
        keep &= wings.oval(*at.T, wings.arm(side)) > 0.004
    return _scales(at[keep], away, 1)


def _rings(levels, wide):
    """Root points in level rings round both legs."""
    verts, faces = skin()
    at, _ = plumage.rows(verts, faces, -verts[:, 2], -np.asarray(levels), wide)
    return at[body.legs(*at.T) < 0.012]


def thighs():
    """The same scales in level rings down both thighs."""
    return _scales(_rings(np.arange(THIGH, 0.93, -0.030), 0.045), lambda x, y, z: -z, 4)


def tufts():
    """The ragged longer feathers in which the thighs end behind, over the folds of the stems."""
    at = _rings((0.950, 0.905), 0.045)
    middle = [np.interp(at[:, 2], *np.array(rows)[:, [0, 1]].T) for rows in LEGS]
    at = at[at[:, 0] < np.where(at[:, 1] < 0, *middle) - 0.02]
    _, out = mesh.probe(body.legs, at)
    n = len(at)
    along = plumage.heading(lambda x, y, z: -z, at, out)
    along = turned(along, out, 0.16 * seeded(n, 7))
    long = 0.105 * (1 + 0.2 * seeded(n, 8))
    return plumage.lay(plumage.STRAND, at, along, out, long, 0.038, 0.010, body.legs)


# the folded stems behind the shanks: section rows of the leg, folds, how deep they are, twist
STEMS = ((body.LEG_RIGHT, 17, 0.0075, 0.9), (body.LEG_LEFT, 16, 0.0085, -0.5))
HEIGHTS = (0.50, 0.545, 0.59, 0.64, 0.70, 0.76, 0.82, 0.88, 0.955)  # their stations
FOLD = 0.70  # where the bottom of a fold lies between two ridges: one side steep and dark


def stems():
    """What the legs stand on behind the bare shanks: stems of long wavy folds like bark, from
    under the thighs' scales down into the rock. Gives the mesh, which of its triangles lie in
    the folds, how the shading leans, where the corners lie in the feathers' picture, and golden
    slivers on some of the ridges."""
    rng = np.random.default_rng(17)
    parts, dark, lean, spots, slivers = [], [], [], [], []
    z = np.array(HEIGHTS)[:, None]
    rows_z = len(z)
    for rows, folds, deep, twist in STEMS:
        rows = np.array(rows)
        x, y = (np.interp(z, rows[:, 0], rows[:, k]) for k in (1, 2))
        # each ridge wanders to and fro on its way down
        k = np.arange(folds)
        wave = 0.42 * np.sin(z * rng.uniform(16, 30, folds) + rng.uniform(0, 6.3, folds))
        ridge = k + wave + rng.uniform(-0.12, 0.12, (rows_z, folds))
        low = ridge + FOLD * (np.roll(ridge, -1, axis=1) + folds * (k == folds - 1) - ridge)
        turn = np.stack([ridge, low], -1).reshape(rows_z, -1) * 2 * np.pi / folds
        turn = turn + twist * (z - 0.7)
        near, far = np.zeros(turn.shape), np.full(turn.shape, 0.30)
        for _ in range(14):  # out to the leg's surface
            r = 0.5 * (near + far)
            inside = body.legs(x + r * np.cos(turn), y + r * np.sin(turn), z + 0 * turn) < 0
            near, far = np.where(inside, r, near), np.where(inside, far, r)
        high = deep * rng.uniform(0.6, 1.3, (rows_z, folds))
        r = near + np.stack([high, np.full(high.shape, -0.003)], -1).reshape(rows_z, -1)
        way = np.stack([np.cos(turn), np.sin(turn), 0 * turn], -1)
        rings = np.stack([x + 0 * turn, y + 0 * turn, z + 0 * turn], -1) + r[..., None] * way
        *shape, arch = mesh.arched(rings)
        parts.append(shape)
        lean.append(arch)
        spots.append(picture.place("bark", 0, *mesh.wrapped(rows_z, 2 * folds)))
        steep = np.tile(np.arange(2 * folds) % 2 == 1, 2 * (rows_z - 1))
        dark.append(np.r_[steep, np.zeros(4 * folds, bool)])
        for i in range(1, rows_z - 1):
            for k in np.nonzero(rng.random(folds) < 0.11)[0] * 2:
                wide = rng.uniform(0.002, 0.0035)
                ends = rings[i, k], rings[i + 1, k]
                slivers.append(plumage.glint(*ends, way[i, k], wide, 0.012))
    parts, slivers = mesh.gather(parts), mesh.gather(slivers)
    return parts, *(np.concatenate(v) for v in (dark, lean, spots)), slivers
