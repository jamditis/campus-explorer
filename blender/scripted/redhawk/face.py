"""Beak, cere, mouth and eyes of the hawk as closed meshes, and the shadow round them."""

import numpy as np
from redhawk import head, mesh, picture
from redhawk.head import EYE, LOOK, MID, TILT, sided

# the upper beak from the face to the tip of the hook, fitted to its outline in six photographs: a
# point of its ridge and one of its edge (x, z), half-width. The cere ends in a step that runs from
# the ridge to the corner of the mouth; the horn begins behind it.
BEAK = (
    *((0.987, 1.578, 0.922, 1.530, 0.0745), (1.011, 1.571, 0.932, 1.518, 0.0720)),
    *((1.030, 1.556, 0.944, 1.506, 0.0680), (1.041, 1.539, 0.949, 1.498, 0.0625)),
    *((1.044, 1.529, 0.952, 1.494, 0.0590), (1.038, 1.524, 0.956, 1.491, 0.0550)),
    *((1.046, 1.501, 0.972, 1.476, 0.0468), (1.051, 1.470, 0.992, 1.461, 0.0381)),
    *((1.053, 1.446, 1.009, 1.448, 0.0305), (1.050, 1.429, 1.016, 1.426, 0.0253)),
    *((1.037, 1.397, 1.014, 1.405, 0.0215), (1.014, 1.377, 1.012, 1.391, 0.0170)),
)
TIP = (1.002, 1.365)
# round the section: share of the half-width, share of the way from the edge to the ridge
ROUND = (
    *((0.55, -0.06), (0.99, 0.05), (0.83, 0.42), (0.50, 0.78), (0.20, 0.96), (0.0, 1.0)),
    *((-0.20, 0.96), (-0.50, 0.78), (-0.83, 0.42), (-0.99, 0.05), (-0.55, -0.06)),
)
# the mouth's edge from under the eye into the beak, from two photographs of each side: x, distance
# from the middle plane, z, half-width, half-height
GAPE = (
    *((0.842, 0.1235, 1.5865, 0.0030, 0.0055), (0.858, 0.1148, 1.5770, 0.0030, 0.0070)),
    *((0.874, 0.1060, 1.5650, 0.0030, 0.0070), (0.896, 0.0947, 1.5510, 0.0030, 0.0040)),
    *((0.917, 0.0830, 1.5370, 0.0065, 0.0065), (0.938, 0.0700, 1.5240, 0.0080, 0.0110)),
    *((0.957, 0.0585, 1.5110, 0.0080, 0.0155), (0.978, 0.0440, 1.4990, 0.0060, 0.0165)),
    *((0.994, 0.0300, 1.4900, 0.0020, 0.0080),),  # and runs out inside it
)
GOLD = 3  # from this point on it belongs to the golden beak
JAW = ((0.800, 1.545), (0.850, 1.530), (0.900, 1.512), (0.940, 1.496))
# the two ends of a nostril: x, distance from the middle plane, z
NOSTRIL = ((1.0035, 0.0400, 1.5280), (1.0250, 0.0205, 1.5410))


def beak():
    """The hooked upper beak with its cere, one closed piece, and its places in the feathers'
    picture."""
    rings = []
    for x, z, a, b, wide in BEAK:
        ring = [(a + (x - a) * v, wide * u, b + (z - b) * v - TILT * wide * u) for u, v in ROUND]
        rings.append(np.array(ring) + [0, MID, 0])
    x, z = TIP
    end = rings[-1]
    rings.append((end - end.mean(axis=0)) * 0.3 + [x, MID + 0.002, z])
    ridge = ROUND.index((0.0, 1.0)) / len(ROUND)
    spot = picture.place("beak", 0, *mesh.wrapped(len(rings), len(ROUND), ridge))
    return mesh.tube(rings), spot


def lips():
    """The edge of the mouth on both sides: the golden folds at the beak with their places in the
    feathers' picture, the thin dark lips behind them and the slit between these."""
    golden, dark, slit = [], [], []
    for way in (1, -1):
        line = np.array(GAPE)
        at, wide, high = sided(line[:, :3], way), line[:, 3], line[:, 4]
        golden.append(mesh.limb(at[GOLD:], wide[GOLD:], high[GOLD:], 6))
        back = slice(0, GOLD + 1)
        away, out = mesh.probe(head.field, at[back])
        at = at[back] - away[:, None] * out
        along, _, up = mesh.frames(at, (0, 0, 1))
        lift = high[back, None] * up
        lip = np.concatenate(
            [(at + lift)[:0:-1], at[:1] - 0.004 * along[:1], (at - lift)[1:]], axis=0
        )
        dark.append(mesh.limb(lip, [0.0034] * len(lip), [0.0034] * len(lip), 5, up=(0, way, 0)))
        slit.append(mesh.limb(at, [0.0022] * len(at), 0.8 * high[back], 4))
    spot = picture.place("horn", 0, *mesh.wrapped(len(GAPE) - GOLD, 6))
    return (mesh.gather(golden), np.tile(spot, (2, 1, 1))), mesh.gather(dark), mesh.gather(slit)


def jaw():
    """The lower beak, shut under the upper one."""
    line = [(x, MID, z) for x, z in JAW]
    return mesh.limb(line, (0.080, 0.078, 0.058, 0.030), (0.016, 0.016, 0.012, 0.006), 8)


def eyes():
    """Both eyes: the rims of the sockets and the balls with the raised rings of the irises, the
    drilled pupils, and the wedge left in each pupil that catches the light."""
    rings, holes, lights = [], [], []
    for way in (1, -1):
        out = np.array(LOOK) * [1, way, 1]
        at = sided([EYE], way)[0]
        rings.append(mesh.ring(at - 0.001 * out, out, 0.0345, 0.0052, 16, 4))
        rings.append(mesh.ball(at - 0.018 * out, out, 0.031, 0.027, 14, 4))
        rings.append(mesh.ring(at + 0.0055 * out, out, 0.0145, 0.0024, 14, 4))
        disc = [at + 0.004 * out, at + 0.0095 * out]
        holes.append(mesh.limb(disc, [0.0128] * 2, [0.0128] * 2, 12))
        front = at + 0.0098 * out + [0.002, 0, 0.001]
        wedge = [front + [0.003, 0, 0.0125], front]
        lights.append(mesh.limb(wedge, (0.0040, 0.0015), (0.003, 0.002), 4, up=out))
    return mesh.gather(rings), mesh.gather(holes), mesh.gather(lights)


def nostrils():
    """The two slanting holes in the cere, as dark ovals let into its round sides."""
    t = np.linspace(-1, 1, 5)
    swell = np.sqrt(1 - 0.94 * t**2)
    bulge = 0.0045 * (1 - t**2)
    out = []
    for way in (1, -1):
        a, b = sided(NOSTRIL, way)
        line = 0.5 * (a + b) + 0.5 * t[:, None] * (b - a)
        line = line + bulge[:, None] * [0.35, 0.75 * way, 0.55]
        out.append(mesh.limb(line, 0.0042 * swell, 0.0062 * swell, 6))
    return mesh.gather(out)


def shadow(verts, faces):
    """Which triangles of the face's skin lie in the dark under the brow and round the eyes."""
    x, y, z = verts[faces].mean(axis=1).T
    side = np.abs(y - MID)
    z = z + TILT * (y - MID)
    brow = np.interp(x, *np.array([(a, c) for a, _, c in head.EDGE]).T)
    a, b, c = EYE
    eye = np.sqrt((x - a) ** 2 + (side - b) ** 2 + (z - c) ** 2) < 0.036
    return eye, (brow - z < 0.034) & (x > 0.90)


def strokes(verts, faces):
    """Where the corners of the face's skin lie in the locks' picture: short feathers that run out
    from the eye on either side."""
    x, y, z = np.moveaxis(verts[faces], 2, 0)
    a, b, c = EYE
    up = z + TILT * (y - MID) - c
    turn = np.arctan2(up, x - a - 0.4 * (np.abs(y - MID) - b))
    turn -= 2 * np.pi * np.round((turn - turn[:, :1]) / (2 * np.pi))  # no triangle spans the seam
    far = np.sqrt((x - a) ** 2 + (np.abs(y - MID) - b) ** 2 + up**2)
    return np.stack([0.18 * turn / np.pi, 0.03 + 2.6 * far.clip(0, 0.3)], -1)
