"""Low-poly plaza models of the seven Street Crossing figures and their distinct poses."""

import math
from dataclasses import dataclass

import kit
from mathutils import Vector


@dataclass(frozen=True)
class Pose:
    shoulders: float
    hip: float
    hem: float
    stride: tuple[float, float]
    # Hand centres (from right to left in the local frame, +y toward the face).
    hands: tuple[tuple[float, float, float], tuple[float, float, float]]
    lean: float = 0.0
    hair: float = 0.0
    bag: str = ""
    skirt: bool = False


POSES = {
    "long_stride": Pose(
        0.130, 0.095, 0.51, (0.17, -0.15), ((0.151, -0.027, 0.46), (-0.147, 0.05, 0.46)), lean=0.025
    ),
    "backpack": Pose(
        0.126,
        0.102,
        0.47,
        (0.09, -0.047),
        ((0.163, 0.035, 0.45), (-0.148, -0.02, 0.48)),
        bag="backpack",
    ),
    "satchel": Pose(
        0.110,
        0.103,
        0.505,
        (0.026, -0.028),
        ((-0.020, 0.125, 0.56), (0.083, 0.131, 0.61)),
        hair=0.005,
        bag="satchel",
        skirt=True,
    ),
    "short_jacket": Pose(
        0.114,
        0.096,
        0.49,
        (0.045, -0.029),
        ((0.141, 0.011, 0.48), (-0.137, 0.051, 0.49)),
        lean=0.019,
    ),
    "shoulder_bag": Pose(
        0.122,
        0.105,
        0.485,
        (0.102, -0.059),
        ((0.157, -0.005, 0.45), (-0.113, 0.06, 0.485)),
        hair=0.013,
        bag="hip",
    ),
    "shirt": Pose(
        0.134,
        0.100,
        0.493,
        (0.083, -0.058),
        ((0.149, 0.014, 0.46), (-0.144, 0.02, 0.46)),
        lean=0.040,
    ),
    "coat": Pose(
        0.113,
        0.111,
        0.415,
        (0.036, -0.043),
        ((0.145, 0.035, 0.435), (-0.152, -0.019, 0.425)),
        hair=0.008,
    ),
}


def _shell(builder, rings, material):
    """Join profile rings into a smooth, capped mesh."""
    size = len(rings[0])
    vertices = [v for ring in rings for v in ring]
    faces = [
        (i + j, i + (j + 1) % size, i + (j + 1) % size + size, i + j + size)
        for i in range(0, len(vertices) - size, size)
        for j in range(size)
    ]
    faces.extend((tuple(reversed(range(size))), tuple(range(len(vertices) - size, len(vertices)))))
    builder.faces(vertices, faces, material, smooth=True)


def _profile(builder, sections, material, sides=12, folds=0.0):
    """Horizontal elliptical sections (x, y, z, width radius, depth radius)."""
    rings = []
    for i, (x, y, z, rx, ry) in enumerate(sections):
        ring = []
        for j in range(sides):
            a = math.tau * j / sides
            r = 1 + folds * math.sin(5 * a + i * 1.7) + folds * 0.35 * math.cos(3 * a - i)
            ring.append((x + rx * r * math.cos(a), y + ry * r * math.sin(a), z))
        rings.append(ring)
    _shell(builder, rings, material)


def _limb(builder, sections, material, sides=9):
    """A flexed sleeve or trouser leg with sections perpendicular to its local tangent."""
    rings = []
    points = [Vector(section[:3]) for section in sections]
    for i, (centre, (_, _, _, rx, ry)) in enumerate(zip(points, sections, strict=True)):
        tangent = (points[min(i + 1, len(points) - 1)] - points[max(i - 1, 0)]).normalized()
        across = Vector((1, 0, 0))
        across = (across - tangent * tangent.dot(across)).normalized()
        depth = tangent.cross(across)
        ring = []
        for j in range(sides):
            a = math.tau * j / sides
            r = 1 + 0.045 * math.sin(4 * a + i * 1.45)
            ring.append(centre + r * (across * (rx * math.cos(a)) + depth * (ry * math.sin(a))))
        rings.append(ring)
    _shell(builder, rings, material)


def _legs(builder, pose, bronze):
    for sign, y in zip((1, -1), pose.stride, strict=True):
        foot_x = 0.058 * sign
        ankle = y - 0.020
        knee_y = 0.56 * y + 0.009
        start = 0.35 if pose.skirt else 0.546
        shin, knee, thigh = (0.027, 0.032, 0.040) if pose.skirt else (0.043, 0.047, 0.052)
        _limb(
            builder,
            [
                (foot_x, ankle, 0.047, shin * 0.77, shin),
                (foot_x, ankle, 0.085, shin, shin),
                (foot_x * 0.99, y * 0.78, 0.158, shin * 1.06, shin * 1.08),
                (foot_x * 0.93, knee_y, 0.267, knee, knee * 0.94),
                (foot_x * 0.88, y * 0.33, 0.33, knee * 1.03, knee),
                (foot_x * 0.91, y * 0.10, start, thigh, thigh * 1.11),
            ],
            bronze,
        )
        _profile(
            builder,
            [
                (foot_x, y + 0.015, 0.0, 0.039, 0.073),
                (foot_x, y + 0.016, 0.015, 0.041, 0.074),
                (foot_x, y + 0.014, 0.027, 0.037, 0.067),
                (foot_x, y - 0.003, 0.036, 0.031, 0.046),
                (foot_x, ankle, 0.058, 0.029, 0.033),
            ],
            bronze,
            sides=10,
        )
    if pose.skirt:
        _profile(
            builder,
            [
                (0.002, 0.006, 0.292, 0.094, 0.068),
                (0, 0.005, 0.321, 0.090, 0.067),
                (0, 0, 0.423, 0.103, 0.071),
                (0, 0.004, 0.54, 0.095, 0.065),
            ],
            bronze,
            folds=0.028,
        )


def _body(builder, pose, bronze):
    lean = pose.lean
    _profile(
        builder,
        [
            (0, 0, pose.hem, pose.hip, 0.073),
            (0, 0, pose.hem + 0.025, pose.hip * 1.04, 0.077),
            (0, lean * 0.26, 0.58, pose.hip * 0.94, 0.066),
            (0, lean * 0.55, 0.65, pose.shoulders * 0.83, 0.076),
            (0, lean * 0.69, 0.715, pose.shoulders, 0.074),
            (0, lean * 0.80, 0.758, pose.shoulders, 0.058),
            (-0.003, lean * 0.84, 0.786, pose.shoulders * 0.76, 0.048),
            (-0.005, lean * 0.95, 0.810, 0.041, 0.036),
        ],
        bronze,
        sides=14,
        folds=0.041,
    )
    for sign, (x, y, z) in zip((1, -1), pose.hands, strict=True):
        shoulder = pose.shoulders * sign
        elbow_y = 0.035 if pose.bag == "satchel" else y * 0.35 - 0.012
        _limb(
            builder,
            [
                (shoulder * 0.91, lean * 0.80, 0.748, 0.041, 0.046),
                (shoulder * 1.06, lean * 0.65, 0.711, 0.041, 0.042),
                (shoulder * 1.19, elbow_y, (z + 0.74) / 2, 0.033, 0.034),
                (0.39 * shoulder + 0.61 * x, 0.77 * y, z + 0.056, 0.029, 0.028),
                (x, y, z + 0.024, 0.022, 0.023),
            ],
            bronze,
        )
        _profile(
            builder,
            [
                (x, y, z - 0.026, 0.011, 0.013),
                (x, y, z - 0.010, 0.019, 0.016),
                (x, y, z + 0.014, 0.019, 0.019),
                (x, y, z + 0.032, 0.016, 0.016),
            ],
            bronze,
            sides=8,
        )


def _head(builder, pose, bronze):
    y = pose.lean
    hair = pose.hair
    _profile(
        builder,
        [
            (0, y, 0.781, 0.035, 0.032),
            (0, y, 0.838, 0.034, 0.032),
            (0, y + 0.010, 0.853, 0.027, 0.031),
            (0, y + 0.006, 0.870, 0.041, 0.042),
            (0, y + 0.002, 0.897, 0.047, 0.045),
            (0, y, 0.926, 0.048 + hair * 0.35, 0.043),
            (0, y - 0.005, 0.95, 0.049 + hair, 0.045 + hair * 0.5),
            (0, y - 0.009, 0.977, 0.036 + hair * 0.75, 0.036 + hair * 0.5),
            (0, y - 0.011, 0.992, 0.020, 0.019),
            (0, y - 0.012, 1.0, 0.008, 0.009),
        ],
        bronze,
        sides=14,
        folds=0.018,
    )
    _profile(
        builder,
        [
            (0, y + 0.046, 0.895, 0.010, 0.008),
            (0, y + 0.047, 0.907, 0.012, 0.015),
            (0, y + 0.043, 0.921, 0.008, 0.008),
            (0, y + 0.036, 0.935, 0.006, 0.006),
        ],
        bronze,
        sides=8,
    )
    for side in (1, -1):
        _profile(
            builder,
            [
                (side * 0.044, y, 0.889, 0.005, 0.008),
                (side * 0.048, y, 0.901, 0.010, 0.010),
                (side * 0.046, y, 0.914, 0.007, 0.009),
            ],
            bronze,
            sides=8,
        )


def _accessory(builder, pose, bronze):
    if pose.bag == "backpack":
        _profile(
            builder,
            [
                (0, -0.090, 0.51, 0.069, 0.042),
                (0, -0.107, 0.55, 0.100, 0.057),
                (0, -0.109, 0.673, 0.093, 0.055),
                (0, -0.085, 0.718, 0.074, 0.038),
                (0, -0.068, 0.734, 0.036, 0.025),
            ],
            bronze,
            folds=0.035,
        )
        straps = ((-0.071, -0.067), (0.071, 0.067))
    elif pose.bag:
        x, y, z = (0.035, 0.093, 0.493) if pose.bag == "satchel" else (-0.108, -0.024, 0.446)
        _profile(
            builder,
            [
                (x, y, z - 0.059, 0.066, 0.030),
                (x, y, z - 0.040, 0.080, 0.036),
                (x, y, z + 0.033, 0.074, 0.032),
                (x, y, z + 0.055, 0.064, 0.023),
            ],
            bronze,
            sides=10,
            folds=0.034,
        )
        straps = ((0.071, x),)
    else:
        return
    for a, b in straps:
        joints = ((a, -0.067, 0.734), (a, 0.016, 0.775), (a, 0.071, 0.713), (b, 0.080, 0.548))
        for c, d in zip(joints, joints[1:], strict=False):
            builder.beam(c, d, 0.016, 0.007, bronze)


def build(plan, name):
    bronze = kit.mat("paint", "street_crossing_white_bronze", kit.srgb("#e6e3db"), 0.91)
    objects = []
    for figure in plan["figures"]:
        pose = POSES[figure["pose"]]
        label = name.removesuffix("_UNVERIFIED") + "_" + figure["pose"] + "_UNVERIFIED"
        builder = kit.Builder(label)
        _legs(builder, pose, bronze)
        _body(builder, pose, bronze)
        _head(builder, pose, bronze)
        _accessory(builder, pose, bronze)
        obj = builder.finish(weld=0)
        obj.location = (figure["at"][0], figure["at"][1], figure["at"][2] - 0.014)
        obj.rotation_euler.z = math.radians(figure["angle"])
        obj.scale = (figure["height"],) * 3
        obj["tile"] = "streetcrossing"
        objects.append(obj)
    return objects
