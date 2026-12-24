"""The joinery that Bond House repeats: windows with their casing, hood and sashes, shutters, corner
boards and the boxed cornice. Pure; places are (a, z) on a wall as in facade/lines.py.
"""

import math

from facade import timbersash
from facade.clapboards import courses
from facade.lines import Line
from facade.relief import Patch

BEAT = {"from": 122.4, "high": 0.125, "out": 0.018}  # the boards' courses, read on the front
CASE = 0.09  # m: a casing's boards
EDGE = 0.115  # m: a corner board, without the edge of the one round the corner
PROUD = 0.03  # m that casings and corner boards stand out

# rings of (out, z) under the height that the cornice's top has: the tower's with a bed
# moulding in the corner under its soffit, the house's with a shallow one, as the photographs of
# 1978 show them
_CROWN = [
    (0.46, -0.27), (0.46, -0.20), (0.48, -0.18), (0.49, -0.13), (0.53, -0.09), (0.545, -0.04),
    (0.56, -0.035),
    (0.56, 0.0), (-0.06, 0.0),
]  # fmt: skip
TOWER = [
    (-0.06, -0.32), (0.07, -0.32), (0.08, -0.30), (0.11, -0.295), (0.125, -0.28), (0.165, -0.27),
    *_CROWN,
]  # fmt: skip
CORNICE = [(-0.06, -0.34), (0.05, -0.34), (0.08, -0.31), (0.11, -0.27), *_CROWN]
HOOD = [
    (-0.024, 0.0),
    (0.045, 0.0),
    (0.05, 0.03),
    (0.085, 0.07),
    (0.11, 0.105),
    (0.11, 0.13),
    (-0.024, 0.15),
]
SILL = [
    (-0.024, -0.06),
    (0.05, -0.06),
    (0.05, -0.045),
    (0.075, -0.045),
    (0.075, 0.0),
    (-0.024, 0.012),
]


def pane(block, side, a, z, deep=0.09):
    """The glass of a window in the block's wall."""
    block.patches.setdefault(side, []).append(Patch(*a, *z, deep, "glass"))


def window(line, w):
    """A window's wood: {material: faces}. `w` has the opening `a` and `z`, where its sashes `meet`
    their lights `upper` and `lower`, and with `rail` the head of a third sash under them."""
    a, z, meet = w["a"], w["z"], w["meet"]
    rail = w.get("rail", z[0])
    wood = [
        *timbersash.casing(line, a, z, CASE, PROUD),
        *timbersash.ledge(line, (a[0] - CASE - 0.02, a[1] + CASE + 0.02), z[0], SILL),
        *timbersash.sash(line, a, (meet - 0.02, z[1]), (0.02, 0.05), w["upper"], 0.05, 0.022),
        *timbersash.sash(line, a, (rail, meet + 0.02), (0.055, 0.085), w["lower"], 0.05, 0.022),
    ]
    if rail > z[0]:  # a third sash down to the floor
        wood += timbersash.sash(line, a, (z[0], rail), (0.055, 0.085), w["lower"], 0.05, 0.022)
    if w.get("hood", True):
        over = z[1] + CASE
        wood += timbersash.ledge(line, (a[0] - CASE - 0.09, a[1] + CASE + 0.09), over, HOOD)
    return {"trim": wood}


def clear(w):
    """The opening in the boards round a window: they end behind the casing."""
    e = CASE - 0.02
    return w["a"][0] - e, w["a"][1] + e, w["z"][0] - 0.03, w["z"][1] + e


def boards(line, outline, windows=()):
    return courses(line, outline, [clear(w) for w in windows], BEAT)


def corner(line, long, z, ends=("near", "far"), over=True):
    """The boards at the corners of a wall `long` metres long. With `over` they cover the edges of
    the boards on the next walls, which stop at the corner themselves."""
    past = PROUD if over else 0.0
    d = (-PROUD, 0.0 if over else 0.01)
    faces = []
    if "near" in ends:
        faces += timbersash.bar(line, (-past, EDGE), z, d)
    if "far" in ends:
        faces += timbersash.bar(line, (long - EDGE, long + past), z, d)
    return faces


def girdle(line, long, z, out, ends, over, deep=0.01):
    """A flat band along a wall that runs over its corner boards: `out` proud, and past the corners
    in `ends` as far as the band of the next wall stands out, where it lies `over` that one."""
    past, back = (out, 0.0) if over else (0.0, deep)
    a0 = -past if "near" in ends else 0.0
    a1 = long + past if "far" in ends else long
    return timbersash.bar(line, (a0, a1), z, (-out, back))


def shutter(line, a, z):
    """An open shutter flat on the wall: a frame with a middle rail, and louvres in it."""
    (a0, a1), (z0, z1) = a, z
    d, rail = (-0.062, -0.021), 0.055
    mid = 0.5 * (z0 + z1)
    faces = [
        *timbersash.bar(line, (a0, a0 + rail), z, d),
        *timbersash.bar(line, (a1 - rail, a1), z, d),
    ]
    for lo, hi in ((z0, z0 + 0.08), (mid - 0.035, mid + 0.035), (z1 - 0.07, z1)):
        faces += timbersash.bar(line, (a0 + rail, a1 - rail), (lo, hi), d)
    field = (a0 + rail, a1 - rail)
    # the field behind the louvres runs into the stiles
    faces += timbersash.bar(line, (a0 + 0.02, a1 - 0.02), (z0 + 0.02, z1 - 0.02), (-0.034, -0.004))
    bed = Line(line.at(0, -0.034), math.degrees(math.atan2(line.w[1], line.w[0])))
    for lo, hi in ((z0 + 0.08, mid - 0.035), (mid + 0.035, z1 - 0.07)):
        n = round((hi - lo) / 0.062)
        ring = [(field[0], lo), (field[1], lo), (field[1], hi), (field[0], hi)]
        faces += courses(bed, ring, [], {"from": lo, "high": (hi - lo) / n, "out": 0.02})
    return faces


def merge(*made):
    out = {}
    for part in made:
        for key, faces in part.items():
            out.setdefault(key, []).extend(faces)
    return out
