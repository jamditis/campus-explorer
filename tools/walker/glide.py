"""The hawks on open wings: the glide, a beat of the wings, and the flare that brakes before the
ground (run inside Blender). Drawn here, after photographs of gliding red-tailed hawks: the library
has no wings.
"""

from math import cos, radians, sin, tau

from mathutils import Euler, Quaternion, Vector
from rig import BONES


def deg(x=0.0, y=0.0, z=0.0):
    """x: forward (+), y: over to the left side (+), z: to the left (+), degrees."""
    return Euler((radians(x), radians(y), radians(z)), "XYZ").to_quaternion()


def smooth(a, b, v):
    t = min(1.0, max(0.0, (v - a) / (b - a)))
    return t * t * (3 - 2 * t)


def pose(hips, middle, sides, open_=1.0, tail=0.0, fanned=1.0, tips=0.0):
    """Each bone's turn in the world from `middle` (degrees about x) and, for the left side, `sides`
    (x, y, z); the right one is its mirror. Then the feathers, each in its parent's axes, with how
    far it is drawn out (metres): `open_` is how far the long ones are, `tail` how far the tail is
    raised (+, degrees), `fanned` how wide it is, `tips` how far the fingers are bent up (degrees).
    """
    turn = {b: deg(x) for b, x in middle.items()}
    for b, (x, y, z) in sides.items():
        turn |= {f"{b}.L": deg(x, y, z), f"{b}.R": deg(x, -y, -z)}
    feathers = {"tail": (deg(tail), (0, 0.02 * open_, -0.17 * open_))}  # out behind the trunk
    flat = Vector((0, 0.85, 0.53))  # the way up from the tail's own plane
    for s, k in (("L", 1), ("R", -1)):
        feathers |= {
            f"fan.{s}": (Quaternion(flat, radians(-34 * k * fanned)), (0, 0, 0)),
            f"quill.{s}": (Quaternion(), (-0.05 * k * open_, 0.17 * open_, 0)),
            f"tip.{s}": (deg(0, -tips * k), (0.05 * k * open_, 0.06 * open_, 0)),
            f"fore.{s}": (deg(0, 0, -12 * k * open_), (0.02 * k * open_, -0.03 * open_, 0)),
            f"aft.{s}": (deg(0, 0, 16 * k * open_), (0, 0.05 * open_, 0)),
        }
    return {b: turn[b] for b in BONES}, Vector(hips), feathers


def flying(up, late, press=0.0, bob=0.0, tail=0.0):
    """Level on the air, the legs folded under the tail. `up`: how high the wings are over the
    glide's shallow V, `late` the same for the hand, which comes after the arm (degrees). `press`:
    how hard they push down, which turns their front edge down."""
    return pose(
        (0, 0.3, 0.02 + bob),
        {"hips": 82, "spine1": 80, "spine2": 76, "spine3": 70, "neck": 42, "head": 8},
        {
            "shoulder": (40, -4 - 0.2 * up, -6),
            "arm": (-5 + press, -15 - up, -20),
            "forearm": (-7 + press, -9 - 0.9 * up - 0.1 * late, 2),
            "hand": (-9 + press, -14 - 0.8 * late, 26),
            "thigh": (-58, 0, 3),
            "shin": (112, 0, 0),
            "foot": (150, 0, 0),
            "toe": (190, 0, 0),
        },
        tail=-52 + tail,
        tips=20 - 0.5 * (late - up),
    )


def glide(t):
    """Still wings; only the tips and the tail feel the air."""
    a, b = sin(tau * t), cos(tau * t)
    return flying(1.2 * a, 4 * b, bob=0.012 * a, tail=2.5 * b)


def beat(t):
    """One beat: up, down with the hands after the arms, and back into the glide it began in."""

    def height(t):
        t = max(0.0, t)
        return 34 * smooth(0, 0.3, t) - 84 * smooth(0.3, 0.68, t) + 50 * smooth(0.68, 1, t)

    down = smooth(0.28, 0.45, t) - smooth(0.52, 0.7, t)
    return flying(
        height(t),
        height(t - 0.1) * (1 - smooth(0.85, 1, t))
        + 4 * smooth(0.85, 1, t)
        + 4 * (1 - smooth(0, 0.15, t)),
        press=12 * down - 8 * smooth(0, 0.15, t) * (1 - smooth(0.2, 0.3, t)),
        bob=0.05 * (smooth(0.35, 0.68, t) - smooth(0.7, 1, t)),
        tail=2.5,
    )


def flare(t):
    """Reared up before the ground: the wings high and wide against the air, the tail spread and
    down, the feet ahead."""
    a = sin(tau * t)
    return pose(
        (0, 0.1, 0.02),
        {"hips": 18, "spine1": 16, "spine2": 14, "spine3": 12, "neck": 14, "head": 14},
        {
            "shoulder": (0, -12, 0),
            "arm": (-38, -30 - 4 * a, -6),
            "forearm": (-44, -22 - 6 * a, 2),
            "hand": (-50, -34 - 9 * a, 14),
            "thigh": (-58, 0, 4),
            "shin": (-16, 0, 0),
            "foot": (-28, 0, 0),
            "toe": (-34, 0, 0),
        },
        tail=10,
        tips=14,
    )


def loop(f, n=8):
    return [f(i / n) for i in range(n + 1)]
