"""The hawks' two poses on open wings: the glide, and the flare that brakes before the ground (run
inside Blender). Drawn here: the library has no wings.
"""

from math import cos, pi, sin, tau

from mathutils import Euler, Vector
from rig import BONES


def deg(x=0.0, y=0.0, z=0.0):
    """x: forward (+), y: over to the left side (+), z: to the left (+), degrees."""
    return Euler((x * pi / 180, y * pi / 180, z * pi / 180), "XYZ").to_quaternion()


def pose(hips, middle, sides):
    """Each bone's turn in the world from `middle` (degrees about x) and, for the left side, `sides`
    (x, y, z); the right one is its mirror.
    """
    turn = {b: deg(x) for b, x in middle.items()}
    for b, (x, y, z) in sides.items():
        turn |= {f"{b}.L": deg(x, y, z), f"{b}.R": deg(x, -y, -z)}
    return {b: turn[b] for b in BONES}, Vector(hips)


def glide(t):
    """Flat on the air, the wings up a little, their back edges down; the tips and the legs give."""
    a, b = sin(tau * t), cos(tau * t)
    return pose(
        (0, 0.34, -0.1 + 0.012 * a),
        {"hips": 66, "spine1": 64, "spine2": 60, "spine3": 54, "neck": 30, "head": 6},
        {
            "shoulder": (30, -4, 2),
            "arm": (-3, -14 - a, 4),
            "forearm": (-8, -12 - 2 * b, 12),
            "hand": (-14, -22 - 4 * b, 20),
            "thigh": (80, 0, 1),
            "shin": (92 + 2 * a, 0, 0),
            "foot": (140, 0, 0),
            "toe": (150, 0, 0),
        },
    )


def flare(t):
    """Upright, the wings high and wide against the air, the feet ahead for the ground."""
    a = sin(tau * t)
    return pose(
        (0, 0.06, 0.02),
        {"hips": -12, "spine1": -8, "spine2": -4, "spine3": 0, "neck": 6, "head": 10},
        {
            "shoulder": (-10, -12, 0),
            "arm": (-48, -26 - 3 * a, 0),
            "forearm": (-54, -20 - 4 * a, -8),
            "hand": (-58, -30 - 6 * a, -4),
            "thigh": (-38, 0, 3),
            "shin": (8, 0, 0),
            "foot": (-14, 0, 0),
            "toe": (-20, 0, 0),
        },
    )


def loop(f, n=8):
    return [f(i / n) for i in range(n + 1)]
