"""The hawk's feet: shanks, toes with a fat pad under each end, golden talons. The right foot is
lifted, the left one spread on the rock."""

import numpy as np
from redhawk import mesh, picture, shapes
from redhawk.wings import MEASURED

MARKS = {k: np.array(v[:3]) for k, v in MEASURED["landmarks"].items()}
# middle lines: x, y, z, half-width, half-height
SHANKS = {
    "right": (
        (0.200, -0.155, 0.925, 0.030, 0.032),
        (0.346, -0.151, 0.940, 0.029, 0.031),
        (0.430, -0.136, 0.960, 0.034, 0.031),
        (0.505, -0.120, 0.985, 0.044, 0.029),
        (0.560, -0.110, 0.995, 0.030, 0.020),
    ),
    "left": (
        (0.110, 0.090, 0.915, 0.030, 0.034),
        (0.182, 0.088, 0.860, 0.031, 0.034),
        (0.269, 0.088, 0.795, 0.035, 0.033),
        (0.372, 0.100, 0.738, 0.050, 0.032),
        (0.430, 0.106, 0.712, 0.036, 0.022),
    ),
}
# each toe from the palm to the root of its talon
TOES = {
    "right_outer": ((0.500, -0.130, 0.986), (0.600, -0.190, 1.004), (0.708, -0.243, 0.988)),
    "right_middle": ((0.510, -0.118, 0.990), (0.625, -0.107, 1.013), (0.746, -0.099, 1.014)),
    "right_inner": ((0.505, -0.105, 0.990), (0.575, -0.048, 0.997), (0.651, 0.007, 0.989)),
    "right_hind": ((0.495, -0.120, 0.965), (0.496, -0.116, 0.878), (0.527, -0.066, 0.784)),
    "left_inner": ((0.375, 0.090, 0.735), (0.440, 0.042, 0.712), (0.502, -0.022, 0.659)),
    "left_middle": ((0.385, 0.100, 0.733), (0.462, 0.113, 0.706), (0.532, 0.091, 0.638)),
    "left_outer": ((0.375, 0.112, 0.733), (0.424, 0.166, 0.694), (0.482, 0.213, 0.622)),
    "left_hind": ((0.355, 0.085, 0.722), (0.280, -0.014, 0.686), (0.146, -0.043, 0.634)),
}
# along a toe: where, its half-width, how high its back lies over the middle line and how far under
# it the sole, whose fat pad hangs before the talon
TOE = (
    *((0.00, 0.0215, 0.0205, 0.019), (0.30, 0.0230, 0.0215, 0.020), (0.55, 0.0235, 0.0215, 0.026)),
    *((0.74, 0.0240, 0.0215, 0.039), (0.90, 0.0230, 0.0205, 0.034), (1.00, 0.0185, 0.0180, 0.019)),
)
# the pads of the lifted front toes hang round and free, as two photographs show them
FREE = (
    *((0.00, 0.0215, 0.0205, 0.019), (0.28, 0.0225, 0.0210, 0.023), (0.42, 0.0230, 0.0210, 0.031)),
    *((0.55, 0.0225, 0.0205, 0.027), (0.68, 0.0250, 0.0205, 0.046), (0.80, 0.0270, 0.0205, 0.056)),
    *((0.91, 0.0250, 0.0200, 0.048), (1.00, 0.0185, 0.0180, 0.022)),
)
TALON = (0.0200, 0.0192, 0.0174, 0.0146, 0.0109, 0.0065, 0.0016)  # half thickness from root to tip
STEP, FINE = 0.019, 0.0145  # from one section of a limb to the next, and on the lifted toes; the
# rings are drawn (picture.py)
BACK = np.radians([4, 47, 90, 133, 176])  # where the points of a ring lie there
SOLE = ((-0.72, 0, 0.72), (-0.80, -1.0, -0.80))  # and below: across, down


def bow(points, n):
    """A soft curve through a few points, cut into n even steps."""
    p = np.asarray(points, float)
    line = shapes.path(np.c_[p, np.ones(len(p))], 12)[:, :3]
    way = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
    q = np.linspace(0, way[-1], n)
    return np.stack([np.interp(q, way, line[:, k]) for k in range(3)], 1)


def up_of(name):
    """Which way the back of a toe looks: up, but for the hind toe that hangs from the lifted
    foot with its pad to the front."""
    return (-0.80, 0.55, 0.10) if name == "right_hind" else (0, 0, 1)


def limb(line, up, across, high, low, step=STEP):
    """A limb as one closed tube: half-width, height of its back over the line and depth of its
    sole under it at each point. Gives verts, faces and their places in the feathers' picture."""
    way = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
    q = np.linspace(0, way[-1], round(way[-1] / step) + 1)
    c, left, out = (
        np.stack([np.interp(q, way, v[:, k]) for k in range(3)], 1)[:, None]
        for v in (line, *mesh.frames(line, up)[1:])
    )
    wide, high, low = (np.interp(q, way, v)[:, None, None] for v in (across, high, low))
    x = np.r_[np.cos(BACK), SOLE[0]][None, :, None]
    y = np.concatenate(
        [high * np.sin(BACK)[None, :, None], low * np.array(SOLE[1])[None, :, None]], axis=1
    )
    round_it, along = mesh.wrapped(len(q), x.size, 2 / 8)
    spot = picture.place("toe", 0, round_it, along * way[-1] / picture.CELLS["toe"][-1])
    return *mesh.tube(c + wide * x * left + y * out), spot


def shank(side):
    """The bare leg from under the thigh's feathers into the palm."""
    rows = np.array(SHANKS[side])
    line = bow(rows[:, :3], 60)
    near = np.linalg.norm(line[:, None] - rows[None, :, :3], axis=2).argmin(axis=0)
    across, high = (np.interp(np.arange(60), near, rows[:, k]) for k in (3, 4))
    return limb(line, (0, 0, 1), across, high, 0.95 * high)


def toe(name):
    """One toe with its pad."""
    free = name.startswith("right") and name != "right_hind"
    rows, step = (FREE, FINE) if free else (TOE, STEP)
    at, *sizes = np.array(rows).T
    t = np.linspace(0, 1, 60)
    return limb(bow(TOES[name], 60), up_of(name), *(np.interp(t, at, v) for v in sizes), step)


def limbs():
    """Both shanks and all toes as one mesh, and its places in the feathers' picture."""
    parts = [shank(side) for side in SHANKS] + [toe(name) for name in TOES]
    return mesh.gather(p[:2] for p in parts), np.concatenate([p[2] for p in parts])


def talons():
    """All talons as one mesh, and its places in the feathers' picture."""
    parts = [talon(name) for name in TOES]
    spot = picture.place("horn", 0, *mesh.wrapped(len(TALON), 8))
    return mesh.gather(parts), np.tile(spot, (len(parts), 1, 1))


def talon(name):
    """One curved talon from its measured root to its measured tip."""
    root, tip = MARKS[f"{name}_talon_root"], MARKS[f"{name}_talon_tip"]
    way = bow(TOES[name], 9)
    way = way[-1] - way[-3]
    way /= np.linalg.norm(way)
    up = np.array([0.0, 0.0, 1.0])
    p = [root - 0.012 * way, root + 0.036 * way + 0.010 * up, tip + 0.034 * up + 0.012 * way, tip]
    t = np.linspace(0, 1, len(TALON))[:, None]
    line = (1 - t) ** 3 * p[0] + 3 * t * (1 - t) ** 2 * p[1]
    line = line + 3 * t * t * (1 - t) * p[2] + t**3 * p[3]
    side = np.cross(way, tip - root)
    return mesh.limb(line, 0.80 * np.array(TALON), TALON, 8, up=np.cross(side, tip - root))
